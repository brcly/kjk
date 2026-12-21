// Screen-Space Reflections pass (`ssr.rs`), running in linear HDR after
// `main_opaque_pass_3d` and restoring `ViewTarget.a = 1.0`.
//
// Opaque smooth/metallic/env-mapped surfaces encode `(r_bin << 4 | s_bin) + 2.0`
// into `ViewTarget.a` in `odyssey.wesl`, so matte stone, sand, and skin take zero
// SSR cost and get zero unwanted shine.

import bevy_core_pipeline::fullscreen_vertex_shader::FullscreenVertexOutput;
import bevy_render::view::View;
@if(RAIN_RINGS) import kjk::rain_ripples;
@if(RAY_QUERIES) import kjk::rt_surface::lookup_hit_surface;

@if(RAY_QUERIES) enable wgpu_ray_query;

struct SsrParams {
    // [vp_min_x, vp_min_y, vp_max_x, vp_max_y] in pixels.
    bounds: vec4<u32>,
    // x: frame_count, y: debug_mode (1 = isolated SSR contribution), zw: unused.
    frame_debug: vec4<u32>,
    // x: elapsed_secs for ocean SSR wave ripples, y: the reflections'
    // strength, z: 1 when the view blends its frames (TAA or DLSS), so a
    // glossy reflection may change from frame to frame. w: how much rain
    // falls now (`rain::RainIntensity`), which bends the puddles'
    // reflections under `RAIN_RINGS`.
    wave_time: vec4<f32>,
    // x: the share of the area's surroundings a missed reflection takes
    // (`surroundings.rs`). y: usable reflection history. zw: unused.
    surroundings: vec4<f32>,
    // xyz: where the surroundings were shot, w: the radius of the sphere a
    // missed reflection is read on (0 for infinitely far).
    surroundings_sphere: vec4<f32>,
}

fn sanitize_hdr(c: vec3<f32>) -> vec3<f32> {
    let valid = (c >= vec3<f32>(0.0)) & (c < vec3<f32>(1e20));
    return select(vec3<f32>(0.0), clamp(c, vec3<f32>(0.0), vec3<f32>(60000.0)), valid);
}

@if(SSR_HALF_COMPOSITE) {
@group(0) @binding(0) var scene_tex: texture_2d<f32>;
@group(0) @binding(1) var reflection_tex: texture_2d<f32>;
@group(0) @binding(2) var linear_sampler: sampler;
@group(0) @binding(3) var<uniform> ssr: SsrParams;
@group(0) @binding(4) var composite_depth: texture_depth_2d;

@if(SSR_HISTORY) {
@group(1) @binding(0) var history_tex: texture_2d<u32>;
@group(1) @binding(1) var motion_tex: texture_2d<f32>;

// Two words per pixel: 10 bits per HDR channel with more precision near
// black, then reverse depth, the exact material tag and base attenuation.
fn pack_history(s: vec4<f32>, tag: u32, z: f32) -> vec2<u32> {
    let c = sanitize_hdr(s.rgb);
    let q = vec3<u32>(round(sqrt(c / (1.0 + c)) * 1023.0));
    let rgb = q.x | (q.y << 10u) | (q.z << 20u);
    let depth = pack2x16float(vec2<f32>(z, 0.0));
    let a = u32(round(sqrt(clamp(s.a, 0.0, 1.0)) * 255.0));
    return vec2<u32>(rgb, depth | (tag << 16u) | (a << 24u));
}

fn unpack_reflection(h: vec2<u32>) -> vec4<f32> {
    let q = vec3<f32>(vec3<u32>(h.x, h.x >> 10u, h.x >> 20u) & vec3<u32>(1023u)) / 1023.0;
    let a = f32(h.y >> 24u) / 255.0;
    return vec4<f32>(q*q / max(vec3<f32>(1.0) - q*q, vec3<f32>(1e-5)), a*a);
}

// The motion prepass follows the receiving surface, not the reflected
// object. Keep a short history and confine it to this frame's local range.
fn temporal_gloss(pixel: vec2<i32>, viewport: vec2<f32>, tag: f32, z: f32, current: vec4<f32>, sigma: vec4<f32>) -> vec4<f32> {
    let motion = textureLoad(motion_tex, pixel, 0i).xy * viewport;
    let speed = length(motion);
    if ssr.surroundings.y < 0.5 || z <= 1e-6 || !(speed < 14.0) { return current; }
    let p = vec2<f32>(pixel) - motion;
    let base = vec2<i32>(floor(p));
    let fraction = fract(p);
    var weight = 0.0;
    var accum = vec4<f32>(0.0);
    for (var y = 0; y < 2; y++) {
        for (var x = 0; x < 2; x++) {
            let tap = base + vec2<i32>(x, y);
            let bilinear = select(1.0 - fraction.x, fraction.x, x == 1)
                * select(1.0 - fraction.y, fraction.y, y == 1);
            if bilinear < 0.001 || any(tap < vec2<i32>(ssr.bounds.xy)) || any(tap >= vec2<i32>(ssr.bounds.zw)) { continue; }
            let h = textureLoad(history_tex, tap, 0i).xy;
            if ((h.y >> 16u) & 255u) != u32(tag - 2.0) { continue; }
            let prev_z = unpack2x16float(h.y & 65535u).x;
            let w = bilinear * (1.0 - smoothstep(0.004, 0.022, abs(prev_z - z) / z));
            accum += unpack_reflection(h) * w;
            weight += w;
        }
    }
    if weight < 0.05 { return current; }
    let radius = sigma * 1.4 + vec4<f32>(0.0008);
    let prev = clamp(accum / weight, current - radius, current + radius);
    return mix(current, prev, weight * 0.82 * (1.0 - smoothstep(0.0, 14.0, speed)));
}
}

struct CompositeOutput {
    @location(0) colour: vec4<f32>,
    @if(SSR_HISTORY) @location(1) history: vec2<u32>,
}

// Limit the influence of isolated hot samples. Normalising by the sum of
// weights preserves a broad highlight where neighbouring rays agree.
fn gloss_weight(c: vec3<f32>) -> f32 {
    return 1.0 / (1.0 + 6.0 * max(c.r, max(c.g, c.b)));
}

// Average the reflection and its matching attenuation, keeping the base
// colour sharp. Reject neighbours across depth and material boundaries.
fn resolve_gloss(pixel: vec2<i32>, uv: vec2<f32>, tag: f32, center: vec4<f32>, viewport: vec2<f32>) -> vec4<f32> {
    let bin = floor((tag - 2.0) / 16.0);
    if bin < 1.0 || ssr.frame_debug.z == 0u || ssr.wave_time.z == 0.0 {
        return center;
    }
    let depth = textureLoad(composite_depth, pixel, 0i);
    let texel = 1.0 / vec2<f32>(textureDimensions(reflection_tex));
    // Cover two screen pixels in either trace mode, one for polished metal.
    let radius = select(1, 2, bin >= 3.0 && texel.x * viewport.x < 1.5);
    var weights = gloss_weight(center.rgb);
    var sum = center * weights;
    @if(SSR_HISTORY) var second = center * center * weights;
    for (var y = -radius; y <= radius; y++) {
        for (var x = -radius; x <= radius; x++) {
            if x == 0 && y == 0 { continue; }
            let offset = vec2<f32>(f32(x), f32(y)) * texel;
            let p = pixel + vec2<i32>(round(offset * viewport));
            if any(p < vec2<i32>(ssr.bounds.xy)) || any(p >= vec2<i32>(ssr.bounds.zw)) { continue; }
            let other_tag = textureLoad(scene_tex, p, 0i).a;
            if floor((other_tag - 2.0) / 16.0) != bin { continue; }
            let dz = abs(textureLoad(composite_depth, p, 0i) - depth);
            let sample = textureSampleLevel(reflection_tex, linear_sampler, uv + offset, 0.0);
            let w = gloss_weight(sample.rgb) * (1.0 - 0.06 * f32(x*x + y*y))
                * (1.0 - smoothstep(0.005, 0.025, dz / max(depth, 1e-6)))
                * (1.0 - smoothstep(1.0, 4.0, abs(other_tag - tag)));
            sum += sample * w;
            @if(SSR_HISTORY) { second += sample * sample * w; }
            weights += w;
        }
    }
    let mean = sum / weights;
@if(SSR_HISTORY) {
    let sigma = sqrt(max(second / weights - mean * mean, vec4<f32>(0.0)));
    return temporal_gloss(pixel, viewport, tag, depth, mean, sigma);
} @else {
    return mean;
}
}

// Bilinear sampling also upsamples the half-resolution trace. A
// half-size pixel that traced nothing holds zero, so it adds no reflection
// and takes no light away.
@fragment
fn composite_half(in: FullscreenVertexOutput) -> CompositeOutput {
    var output: CompositeOutput;
    let pixel_u = vec2<u32>(in.position.xy);
    let tex_size_i = vec2<i32>(textureDimensions(scene_tex));
    let pixel_i = clamp(vec2<i32>(pixel_u), vec2<i32>(0), tex_size_i - vec2<i32>(1));
    let src = textureLoad(scene_tex, pixel_i, 0i);
    if any(pixel_u < ssr.bounds.xy) || any(pixel_u >= ssr.bounds.zw) {
        output.colour = vec4<f32>(sanitize_hdr(src.rgb), 1.0);
        return output;
    }
    let debug_isolated = ssr.frame_debug.y != 0u || ssr.frame_debug.w != 0u;
    if src.a < 2.5 {
        if debug_isolated {
            output.colour = vec4<f32>(0.0, 0.0, 0.0, 1.0);
            return output;
        }
        output.colour = vec4<f32>(sanitize_hdr(src.rgb), 1.0);
        return output;
    }

    let vp_origin = vec2<f32>(ssr.bounds.xy);
    let vp_size = max(vec2<f32>(ssr.bounds.zw - ssr.bounds.xy), vec2<f32>(1.0));
    let trace_uv = clamp((in.position.xy - vp_origin) / vp_size, vec2<f32>(0.0), vec2<f32>(1.0));
    let center = textureSampleLevel(reflection_tex, linear_sampler, trace_uv, 0.0);
    let s = resolve_gloss(pixel_i, trace_uv, src.a, center, vp_size);
@if(SSR_HISTORY) {
    output.history = pack_history(s, u32(src.a - 2.0), textureLoad(composite_depth, pixel_i, 0i));
}
    if debug_isolated {
        output.colour = vec4<f32>(sanitize_hdr(s.rgb), 1.0);
        return output;
    }
    let out_col = src.rgb * (1.0 - clamp(s.a, 0.0, 1.0)) + s.rgb;
    output.colour = vec4<f32>(sanitize_hdr(out_col), 1.0);
    return output;
}
} @else {
@group(0) @binding(0) var scene_tex: texture_2d<f32>;
@group(0) @binding(1) var depth_tex: texture_depth_2d;
@group(0) @binding(2) var normal_tex: texture_2d<f32>;
@group(0) @binding(3) var linear_sampler: sampler;
@group(0) @binding(4) var<uniform> view: View;
@group(0) @binding(5) var<uniform> ssr: SsrParams;
@group(0) @binding(6) var water_spectrum_tex: texture_2d<f32>;
@group(0) @binding(7) var water_spectrum_sampler: sampler;
fn view_distance(depth: f32) -> f32 {
    let projection = view.clip_from_view;
    if projection[3][3] < 0.5 {
        return projection[3][2] / max(depth, 1e-9);
    }
    return (projection[3][2] - depth) / projection[2][2];
}

// The normal each surface was shaded with, after its normal map
// (`detail_normals.rs`), folded onto an octahedron around the up axis.
// Outside the -1 to 1 square where nothing wrote it.
@group(1) @binding(0) var detail_normal_tex: texture_2d<f32>;
@if(SSR_SURROUNDINGS) {
// The area's surroundings (`surroundings.rs`): six square 90-degree views
// stacked top to bottom, Bevy's +X, -X, +Z, -Z, +Y and -Y, each lightly
// blurred on the left half and broadly on the right half.
@group(1) @binding(1) var surroundings_tex: texture_2d<f32>;
}

fn decode_detail_normal(e: vec2<f32>) -> vec3<f32> {
    var n = vec3<f32>(e.x, 1.0 - abs(e.x) - abs(e.y), e.y);
    let fold = max(-n.y, 0.0);
    n.x = n.x + select(fold, -fold, n.x >= 0.0);
    n.z = n.z + select(fold, -fold, n.z >= 0.0);
    return normalize(n);
}

// Whether a surface wrote `e`. A value that is not a number counts as
// unwritten.
fn detail_normal_written(e: vec2<f32>) -> bool {
    return all(abs(e) <= vec2<f32>(1.0));
}

fn detail_normal(pixel: vec2<i32>, fallback: vec3<f32>) -> vec3<f32> {
    let e = textureLoad(detail_normal_tex, pixel, 0i).rg;
    if !detail_normal_written(e) {
        return fallback;
    }
    return decode_detail_normal(e);
}
@if(RAY_QUERIES) {
const DDGI_NEAR_DIM_X: u32 = 16u;
const DDGI_NEAR_DIM_Y: u32 = 8u;
const DDGI_NEAR_DIM_Z: u32 = 16u;
const DDGI_FAR_DIM_X: u32 = 16u;
const DDGI_FAR_DIM_Y: u32 = 16u;
const DDGI_FAR_DIM_Z: u32 = 16u;
const DDGI_NEAR_COUNT: u32 = 2048u;
const DDGI_FAR_BASE: u32 = 2048u;
const DDGI_TOTAL_COUNT: u32 = 6144u;
const MAX_LIGHTS: u32 = 32u;
const LIGHT_COMBAT: u32 = 1u;
const RAY_WALLS: u32 = 3u;

struct DdgiHeader {
    near_origin_flags: vec4<i32>,
    near_spacing_frame: vec4<f32>,
    far_origin_unused: vec4<i32>,
    far_spacing_maxd: vec4<f32>,
    cam_center: vec4<f32>,
    sky_ambient: vec4<f32>,
    bounce_params: vec4<f32>,
    far_params: vec4<f32>,
    origin_blocks: vec4<i32>,
}

struct DdgiProbe {
    cell_state: vec4<i32>,
    reloc: vec4<f32>,
    vis: array<vec2<f32>, 6>,
    irrad: array<vec2<u32>, 6>,
}

struct DdgiDyn {
    faces: array<vec2<u32>, 6>,
}

struct DdgiVolume {
    header: DdgiHeader,
    probes: array<DdgiProbe, 6144>,
    dyn_irrad: array<DdgiDyn, 2048>,
}

fn ddgi_unpack_rgb(p: vec2<u32>) -> vec3<f32> {
    let rg = unpack2x16float(p.x);
    let ba = unpack2x16float(p.y);
    return vec3<f32>(rg.x, rg.y, ba.x);
}

struct GpuLight {
    position_radius: vec4<f32>,
    color_multiplier: vec4<f32>,
    kind: vec4<u32>,
    way: vec4<f32>,
    unseen: vec4<u32>,
    aim: vec4<f32>,
}

struct LightList {
    flash_at: vec4<f32>,
    flash_colour: vec4<f32>,
    sun_pos_valid: vec4<f32>,
    sun_color: vec4<f32>,
    count: u32,
    enhanced: u32,
    combat_count: u32,
    visual_scales: u32,
    lights: array<GpuLight, 32>,
}

@group(0) @binding(8) var scene_rays: acceleration_structure;
@group(0) @binding(9) var<storage, read> ddgi: DdgiVolume;
@group(0) @binding(10) var<storage, read> lights: LightList;

fn rt_ddgi_sample_cascade(is_far: bool, world_pos: vec3<f32>, n: vec3<f32>, dynamic_only: bool) -> vec4<f32> {
    let origin = select(ddgi.header.near_origin_flags.xyz, ddgi.header.far_origin_unused.xyz, is_far);
    let spacing = max(
        select(ddgi.header.near_spacing_frame.xyz, ddgi.header.far_spacing_maxd.xyz, is_far),
        vec3<f32>(0.1),
    );
    let dims = select(
        vec3<i32>(i32(DDGI_NEAR_DIM_X), i32(DDGI_NEAR_DIM_Y), i32(DDGI_NEAR_DIM_Z)),
        vec3<i32>(i32(DDGI_FAR_DIM_X), i32(DDGI_FAR_DIM_Y), i32(DDGI_FAR_DIM_Z)),
        is_far,
    );
    let p_bias = world_pos + n * select(0.14, 0.24, is_far);
    var edge_fade = 1.0;
    if is_far {
        let fade_end_cells = vec3<f32>(5.75, 5.75, 5.75);
        let d_rel = abs(p_bias - ddgi.header.cam_center.xyz) / (fade_end_cells * spacing);
        let r = max(length(d_rel.xz), d_rel.y);
        if r >= 1.0 {
            return vec4<f32>(0.0);
        }
        edge_fade = 1.0 - smoothstep(0.65, 1.0, r);
    }
    let nw = n * n;
    let cell_bias = ddgi.header.origin_blocks.xyz * select(
        vec3<i32>(32, 12, 32),
        vec3<i32>(9, 6, 9),
        is_far,
    );
    let ax = select(1u, 0u, n.x > 0.0);
    let ay = select(3u, 2u, n.y > 0.0);
    let az = select(5u, 4u, n.z > 0.0);
    let grid_f = p_bias / spacing - vec3<f32>(0.5);
    let base_cell = vec3<i32>(floor(grid_f));
    let frac = grid_f - vec3<f32>(base_cell);
    var acc = vec3<f32>(0.0);
    var w_sum = 0.0;
    for (var dz = 0; dz <= 1; dz++) {
        for (var dy = 0; dy <= 1; dy++) {
            for (var dx = 0; dx <= 1; dx++) {
                let cell = base_cell + vec3<i32>(dx, dy, dz);
                if cell.x < origin.x || cell.x >= origin.x + dims.x
                    || cell.y < origin.y || cell.y >= origin.y + dims.y
                    || cell.z < origin.z || cell.z >= origin.z + dims.z
                {
                    continue;
                }
                let tri = select(1.0 - frac.x, frac.x, dx == 1)
                    * select(1.0 - frac.y, frac.y, dy == 1)
                    * select(1.0 - frac.z, frac.z, dz == 1);
                if tri <= 1e-4 {
                    continue;
                }
                let abs_cell = cell + cell_bias;
                let sx = u32(abs_cell.x) & 15u;
                let sz = u32(abs_cell.z) & 15u;
                let slot = select(
                    sx | ((u32(abs_cell.y) & 7u) << 4u) | (sz << 7u),
                    DDGI_FAR_BASE + (sx | ((u32(abs_cell.y) & 15u) << 4u) | (sz << 8u)),
                    is_far,
                );
                let cs = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].cell_state;
                if cs.w <= 0 || any(cs.xyz != abs_cell) {
                    continue;
                }
                let back_r = unpack2x16float(ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].irrad[0].y).y;
                let valid_w = 1.0 - smoothstep(0.25, 0.45, back_r);
                if valid_w <= 1e-4 {
                    continue;
                }
                let w = tri * valid_w;
                if dynamic_only {
                    let x = ddgi_unpack_rgb(ddgi.dyn_irrad[min(slot, DDGI_NEAR_COUNT - 1u)].faces[ax]);
                    let y = ddgi_unpack_rgb(ddgi.dyn_irrad[min(slot, DDGI_NEAR_COUNT - 1u)].faces[ay]);
                    let z = ddgi_unpack_rgb(ddgi.dyn_irrad[min(slot, DDGI_NEAR_COUNT - 1u)].faces[az]);
                    acc = acc + (x * nw.x + y * nw.y + z * nw.z) * w;
                } else {
                    let x = ddgi_unpack_rgb(ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].irrad[ax]);
                    let y = ddgi_unpack_rgb(ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].irrad[ay]);
                    let z = ddgi_unpack_rgb(ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].irrad[az]);
                    acc = acc + (x * nw.x + y * nw.y + z * nw.z) * w;
                }
                w_sum = w_sum + w;
            }
        }
    }
    let irr = select(vec3<f32>(0.0), (acc / max(w_sum, 1e-4)) * ddgi.header.bounce_params.z, w_sum > 1e-4);
    let cov = edge_fade * smoothstep(0.0, 0.25, w_sum);
    return vec4<f32>(irr, cov);
}

fn rt_ddgi_sample(world_pos: vec3<f32>, surf_n: vec3<f32>) -> vec3<f32> {
    let flags = ddgi.header.near_origin_flags.w;
    if (flags & 1) == 0 {
        return vec3<f32>(0.0);
    }
    let n = select(vec3<f32>(0.0, 1.0, 0.0), normalize(surf_n), dot(surf_n, surf_n) > 1e-8);
    // C1 contains static light only. Baked rooms can also have local combat
    // bounce in C0, but only while the near grid is updating (including decay).
    let far_only = (flags & 64) != 0;
    let baked_dynamic = (flags & 128) != 0;
    let combat_active = (flags & 32) != 0;
    var bounce = vec3<f32>(0.0);
    if !far_only && (!baked_dynamic || combat_active) {
        let spacing0 = max(ddgi.header.near_spacing_frame.xyz, vec3<f32>(0.1));
        let p_bias0 = world_pos + n * 0.14;
        let d_rel0 = abs(p_bias0 - ddgi.header.cam_center.xyz) / (vec3<f32>(5.75, 2.15, 5.75) * spacing0);
        let edge = max(length(d_rel0.xz), d_rel0.y);
        if edge < select(0.80, 1.0, baked_dynamic) {
            let c0 = rt_ddgi_sample_cascade(false, world_pos, n, baked_dynamic);
            if !baked_dynamic {
                // Full C0 already includes static and combat lighting.
                return c0.rgb * c0.w;
            }
            bounce = c0.rgb * c0.w * (1.0 - smoothstep(0.68, 1.0, edge));
        }
    }
    let c1 = rt_ddgi_sample_cascade(true, world_pos, n, false);
    return c1.rgb * c1.w + bounce;
}

// What a ray-traced reflection gives: `found` is false when the surface is
// too rough to trace or the ray hit nothing, and the reflection then falls
// back to the next source (`trace_ssr`).
struct RtReflection {
    found: bool,
    colour: vec4<f32>,
}

fn rt_reflection_fallback(
    origin: vec3<f32>,
    refl_dir: vec3<f32>,
    roughness: f32,
    refl_str: f32,
    surf_n: vec3<f32>,
    view_dir: vec3<f32>,
    src_rgb: vec3<f32>,
    is_water_ssr: bool,
    cam_dist: f32,
    separate: bool,
) -> RtReflection {
    let debug_isolated = ssr.frame_debug.y != 0u || ssr.frame_debug.w != 0u;
    if !is_water_ssr && roughness > 0.36 {
        return RtReflection(false, vec4<f32>(0.0));
    }
    var q: ray_query;
    rayQueryInitialize(&q, scene_rays, RayDesc(RAY_FLAG_FORCE_OPAQUE, RAY_WALLS, 0.04, 36.0, origin, refl_dir));
    _ = rayQueryProceed(&q);
    let hit = rayQueryGetCommittedIntersection(&q);

    // A ray that hits nothing within 36 m fades out entirely by its
    // distance, so it counts as a miss.
    if hit.kind == RAY_QUERY_INTERSECTION_NONE {
        return RtReflection(false, vec4<f32>(0.0));
    }
    var hit_col = vec3<f32>(0.0);
    var hit_t = 36.0;
    {
        hit_t = hit.t;
        let hit_pos = origin + refl_dir * hit.t;
        let surface = lookup_hit_surface(hit.instance_custom_data, hit.geometry_index, hit.primitive_index, refl_dir);
        let hit_n = surface.normal;
        var rad = rt_ddgi_sample(hit_pos, hit_n);
        if (ddgi.header.near_origin_flags.w & 2) == 0 && ddgi.header.sky_ambient.w > 0.01 {
            rad = rad + ddgi.header.sky_ambient.rgb * 0.20;
        }
        let n_lights = min(lights.count, MAX_LIGHTS);
        for (var i = 0u; i < n_lights; i++) {
            let lgt = lights.lights[min(i, MAX_LIGHTS - 1u)];
            let r = lgt.position_radius.w;
            if r <= 1e-4 {
                continue;
            }
            let at = lgt.position_radius.xyz;
            let half = lgt.way.w;
            var l_pos = at;
            if half > 0.0 {
                l_pos = at + lgt.way.xyz * clamp(dot(hit_pos - at, lgt.way.xyz), -half, half);
            }
            let to_l = l_pos - hit_pos;
            let d2 = dot(to_l, to_l);
            if d2 < r * r {
                let d = sqrt(d2);
                let fall = clamp(1.0 - d / r, 0.0, 1.0);
                let c = max(lgt.color_multiplier.rgb, vec3<f32>(0.0));
                let lcol = c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878);
                let lscale = select(0.30, 0.45, lgt.kind.z == LIGHT_COMBAT);
                // Only room triangles carry a geometric normal. Retain the
                // omnidirectional approximation for untagged instances.
                let facing = select(1.0, max(dot(hit_n, to_l) / max(d, 1e-4), 0.0), surface.has_normal);
                rad = rad + lcol * (lgt.color_multiplier.w * fall * fall * lscale * facing);
            }
        }
        // Emission is outgoing radiance, independent of the incident light.
        // A whole triangle represents a lamp texel. Roll off that estimate
        // by its peak channel so a single bright sample keeps its hue and
        // cannot dominate the glossy footprint.
        let peak = max(surface.emissive.r, max(surface.emissive.g, surface.emissive.b));
        let lamp = surface.emissive / (1.0 + peak);
        hit_col = min(rad * surface.albedo + lamp, vec3<f32>(4.0));
    }

    let hit_luma = dot(hit_col, vec3<f32>(0.299, 0.587, 0.114));
    let lit_conf = smoothstep(0.003, 0.035, hit_luma);
    let dist_fade = 1.0 - smoothstep(18.0, 36.0, hit_t);
    let cam_fade = select(1.0, 1.0 - smoothstep(85.0, 145.0, cam_dist), is_water_ssr);
    let rough_fade = 1.0 - smoothstep(0.06, 0.36, roughness);
    let ndotv = max(dot(surf_n, view_dir), 0.0);
    let f0 = select(mix(0.04, 0.72, refl_str), 0.07, is_water_ssr);
    let fresnel = f0 + (1.0 - f0) * pow(max(1.0 - ndotv, 0.0), select(5.0, 4.0, is_water_ssr));
    let weight = clamp(
        fresnel * refl_str * rough_fade * dist_fade * cam_fade * 0.65 * select(ssr.wave_time.y, 1.0, ssr.wave_time.y <= 0.0),
        0.0,
        0.85,
    ) * lit_conf;
    let atten_base = select(0.35, 0.55, is_water_ssr);
    let refl = sanitize_hdr(hit_col * weight);
    if separate {
        let atten = select(clamp(weight * atten_base, 0.0, 1.0), 1.0, debug_isolated);
        return RtReflection(true, vec4<f32>(refl, atten));
    }
    if debug_isolated {
        return RtReflection(true, vec4<f32>(refl, 1.0));
    }
    let out_col = src_rgb * (1.0 - weight * atten_base) + refl;
    return RtReflection(true, vec4<f32>(sanitize_hdr(out_col), 1.0));
}
}

const SSR_C1_CS: vec2<f32> = vec2<f32>(0.9703779, 0.2415921);
const SSR_C2_CS: vec2<f32> = vec2<f32>(-0.2927307, 0.9561950);

fn sample_ssr_water_cascade(
    world_xz: vec2<f32>,
    tile_m: f32,
    cs: vec2<f32>,
    drift: vec2<f32>,
    t: f32,
    lod: f32,
) -> vec2<f32> {
    let ca = cs.x;
    let sa = cs.y;
    let rot_pos = vec2<f32>(
        world_xz.x * ca - world_xz.y * sa,
        world_xz.x * sa + world_xz.y * ca,
    );
    let uv = rot_pos / tile_m + drift * t;
    let s = textureSampleLevel(water_spectrum_tex, water_spectrum_sampler, uv, lod);
    let local_slope = s.rg * 2.0 - vec2<f32>(1.0);
    return vec2<f32>(
        local_slope.x * ca + local_slope.y * sa,
        -local_slope.x * sa + local_slope.y * ca,
    );
}

fn sample_ssr_water_slope(world_xz: vec2<f32>, t: f32, cam_dist: f32) -> vec2<f32> {
    let lod1 = clamp(log2(max(cam_dist / 38.0, 1.0)), 0.0, 5.5);
    let c1 = sample_ssr_water_cascade(world_xz, 32.0, SSR_C1_CS, vec2<f32>(0.022, 0.011), t, lod1);

    let lod2 = clamp(log2(max(cam_dist / 16.0, 1.0)), 0.0, 6.0);
    let c2 = sample_ssr_water_cascade(world_xz, 12.7, SSR_C2_CS, vec2<f32>(0.032, -0.015), t, lod2);

    return (c1 * 0.24 + c2 * 0.26) * 0.62;
}

fn ign_noise(pixel_xy: vec2<f32>, phase: f32) -> f32 {
    let shifted = pixel_xy + vec2<f32>(phase * 5.588238, phase * 5.588238);
    return fract(52.9829189 * fract(dot(shifted, vec2<f32>(0.06711056, 0.00583715))));
}

fn world_from_screen(frame_uv: vec2<f32>, depth_val: f32) -> vec3<f32> {
    let ndc = vec4<f32>(frame_uv.x * 2.0 - 1.0, 1.0 - frame_uv.y * 2.0, depth_val, 1.0);
    let world_h = view.world_from_clip * ndc;
    let w_sign = select(-1.0, 1.0, world_h.w >= 0.0);
    return world_h.xyz / (max(abs(world_h.w), 1e-6) * w_sign);
}

@if(SSR_SURROUNDINGS) {
// The surroundings seen along `dir`: the lightly blurred copy for glossy
// surfaces, the broadly blurred one past `roughness` 0.22, and a mix of
// the two between 0.04 and 0.22.
fn surroundings_sample(dir: vec3<f32>, roughness: f32) -> vec3<f32> {
    let a = abs(dir);
    var face: u32;
    var depth: f32;
    var u_num: f32;
    var v_num: f32;
    if a.y >= a.x && a.y >= a.z {
        let pos = dir.y >= 0.0;
        face = select(5u, 4u, pos);
        depth = a.y;
        u_num = dir.z;
        v_num = select(dir.x, -dir.x, pos);
    } else if a.z >= a.x {
        let pos = dir.z >= 0.0;
        face = select(3u, 2u, pos);
        depth = a.z;
        u_num = select(dir.x, -dir.x, pos);
        v_num = dir.y;
    } else {
        let pos = dir.x >= 0.0;
        face = select(1u, 0u, pos);
        depth = a.x;
        u_num = select(-dir.z, dir.z, pos);
        v_num = dir.y;
    }
    let inv_depth = 0.5 / max(depth, 1e-4);
    let half_px = 0.5 / f32(textureDimensions(surroundings_tex).y / 6u);
    let uv = clamp(
        vec2<f32>(0.5 + u_num * inv_depth, 0.5 - v_num * inv_depth),
        vec2<f32>(half_px),
        vec2<f32>(1.0 - half_px),
    );
    let v = (f32(face) + uv.y) / 6.0;
    if roughness <= 0.04 {
        return textureSampleLevel(surroundings_tex, linear_sampler, vec2<f32>(uv.x * 0.5, v), 0.0).rgb;
    }
    if roughness >= 0.22 {
        return textureSampleLevel(surroundings_tex, linear_sampler, vec2<f32>(0.5 + uv.x * 0.5, v), 0.0).rgb;
    }
    let sharp = textureSampleLevel(surroundings_tex, linear_sampler, vec2<f32>(uv.x * 0.5, v), 0.0).rgb;
    let broad = textureSampleLevel(surroundings_tex, linear_sampler, vec2<f32>(0.5 + uv.x * 0.5, v), 0.0).rgb;
    return mix(sharp, broad, smoothstep(0.04, 0.22, roughness));
}

// How much of the surroundings a surface reflects, from its Fresnel
// reflectance `f0`, roughness and view angle (Karis's fit of the split-sum
// lookup, "Physically Based Shading on Mobile"). A rough surface seen at a
// grazing angle reflects far less than Schlick's term says.
fn surroundings_brdf(f0: f32, roughness: f32, ndotv: f32) -> f32 {
    let c0 = vec4<f32>(-1.0, -0.0275, -0.572, 0.022);
    let c1 = vec4<f32>(1.0, 0.0425, 1.04, -0.04);
    let r = roughness * c0 + c1;
    let a004 = min(r.x * r.x, exp2(-9.28 * ndotv)) * r.x + r.y;
    let ab = vec2<f32>(-1.04, 1.04) * a004 + r.zw;
    return f0 * ab.x + ab.y;
}

// A reflection that found nothing on screen takes the area's surroundings,
// weighted as a screen hit would be, times their share. The ray from
// `origin` is read where it leaves the sphere around the point the picture
// was shot from, so nearby lights land where they stand.
fn surroundings_reflection(src: vec4<f32>, origin: vec3<f32>, refl_dir: vec3<f32>, base_weight: f32, weight_cap: f32, atten_base: f32, roughness: f32, separate: bool) -> vec4<f32> {
    // Below the horizon the surroundings are the ground, which is on screen
    // or seen from the wrong place in the picture: a surface facing down
    // would mirror the lit floor in stripes.
    let above = smoothstep(-0.05, 0.15, refl_dir.y);
    let weight = clamp(base_weight * ssr.surroundings.x * above, 0.0, weight_cap);
    if weight <= 1e-4 {
        return ssr_miss(src, separate);
    }
    // A ray that never leaves the sphere ahead of it, from a surface
    // outside the sphere, reads the picture as infinitely far.
    var dir = refl_dir;
    let radius = ssr.surroundings_sphere.w;
    if radius > 0.0 {
        let oc = origin - ssr.surroundings_sphere.xyz;
        let b = dot(oc, refl_dir);
        let disc = b * b - dot(oc, oc) + radius * radius;
        if disc > 0.0 {
            let t = -b + sqrt(disc);
            let exit = oc + refl_dir * t;
            if t > 0.0 && dot(exit, exit) > 1e-6 {
                dir = normalize(exit);
            }
        }
    }
    let refl = sanitize_hdr(surroundings_sample(dir, roughness) * weight);
    if separate {
        let debug_isolated = ssr.frame_debug.y != 0u || ssr.frame_debug.w != 0u;
        return vec4<f32>(refl, select(clamp(weight * atten_base, 0.0, 1.0), 1.0, debug_isolated));
    }
    if ssr.frame_debug.y != 0u || ssr.frame_debug.w != 0u {
        return vec4<f32>(refl, 1.0);
    }
    return vec4<f32>(sanitize_hdr(src.rgb * (1.0 - weight * atten_base) + refl), 1.0);
}
}

fn ssr_miss(src: vec4<f32>, separate: bool) -> vec4<f32> {
    if separate {
        return vec4<f32>(0.0, 0.0, 0.0, select(0.0, 1.0, ssr.frame_debug.y != 0u || ssr.frame_debug.w != 0u));
    }
    if ssr.frame_debug.y != 0u || ssr.frame_debug.w != 0u {
        return vec4<f32>(0.0, 0.0, 0.0, 1.0);
    }
    return vec4<f32>(sanitize_hdr(src.rgb), 1.0);
}

fn trace_ssr(pixel_u: vec2<u32>, pixel_f: vec2<f32>, ign_xy: vec2<f32>, separate: bool, reduced: bool) -> vec4<f32> {
    let tex_size_i = vec2<i32>(textureDimensions(scene_tex));
    let pixel_i = clamp(vec2<i32>(pixel_u), vec2<i32>(0), tex_size_i - vec2<i32>(1));
    let src = textureLoad(scene_tex, pixel_i, 0i);
    if any(pixel_u < ssr.bounds.xy) || any(pixel_u >= ssr.bounds.zw) {
        if separate {
            return vec4<f32>(0.0);
        }
        return vec4<f32>(sanitize_hdr(src.rgb), 1.0);
    }
    if src.a < 2.5 {
        if separate {
            return vec4<f32>(0.0);
        }
        if ssr.frame_debug.y != 0u {
            return vec4<f32>(0.0, 0.0, 0.0, 1.0);
        }
        return vec4<f32>(sanitize_hdr(src.rgb), 1.0);
    }
    let depth_size_i = vec2<i32>(textureDimensions(depth_tex));
    let depth_i = clamp(vec2<i32>(pixel_u), vec2<i32>(0), depth_size_i - vec2<i32>(1));
    let depth_val = textureLoad(depth_tex, depth_i, 0i);
    if depth_val <= 1e-6 {
        if separate {
            return vec4<f32>(0.0);
        }
        return vec4<f32>(sanitize_hdr(src.rgb), 1.0);
    }
    let packed = u32(max(round(src.a - 2.0), 0.0));
    // In an area with rain, a puddle's roughness bin comes tagged
    // (`odyssey.wesl`'s `PUDDLE_TAG`): bins 11 to 15 are a puddle's 1 to 5.
    @if(RAIN_RINGS) let tagged_r = min(packed >> 4u, 15u);
    @if(RAIN_RINGS) let puddle_tag = tagged_r >= 11u;
    @if(RAIN_RINGS) let r_bin = select(tagged_r, tagged_r - 10u, puddle_tag);
    @else let r_bin = min(packed >> 4u, 15u);
    let s_bin = min(packed & 15u, 15u);
    if s_bin == 0u {
        return ssr_miss(src, separate);
    }
    let roughness = (f32(r_bin) / 15.0) * 0.52;
    let refl_str = f32(s_bin) / 15.0;

    let vp_origin = vec2<f32>(ssr.bounds.xy);
    let vp_size = max(vec2<f32>(ssr.bounds.zw - ssr.bounds.xy), vec2<f32>(1.0));
    let frame_uv = (pixel_f - vp_origin) / vp_size;
    let world_pos = world_from_screen(frame_uv, depth_val);

    // A surface that is not water reads the normal the main pass shaded
    // it with, and the prepass only where none was written. Water is told
    // apart by its tag and its prepass normal.
    let maybe_water = r_bin == 0u && s_bin == 15u;
    var shaded = vec2<f32>(4.0);
    if !maybe_water {
        shaded = textureLoad(detail_normal_tex, pixel_i, 0i).rg;
    }
    var surf_n = vec3<f32>(0.0, 1.0, 0.0);
    var is_water_ssr = false;
    if detail_normal_written(shaded) {
        surf_n = decode_detail_normal(shaded);
    } else {
        let norm_size_i = vec2<i32>(textureDimensions(normal_tex));
        let norm_i = clamp(vec2<i32>(pixel_u), vec2<i32>(0), norm_size_i - vec2<i32>(1));
        let raw_n = textureLoad(normal_tex, norm_i, 0i).rgb * 2.0 - vec3<f32>(1.0);
        if dot(raw_n, raw_n) <= 1e-6 {
            if separate {
                return vec4<f32>(0.0);
            }
            return vec4<f32>(sanitize_hdr(src.rgb), 1.0);
        }
        surf_n = normalize(raw_n);
        is_water_ssr = maybe_water && surf_n.y > 0.85;
        if maybe_water && !is_water_ssr {
            surf_n = detail_normal(pixel_i, surf_n);
        }
    }
    let view_vec = view.world_position - world_pos;
    let cam_dist = length(view_vec);
    let view_dir = view_vec / max(cam_dist, 1e-4);
    if is_water_ssr {
        if cam_dist > 145.0 {
            if separate {
                return vec4<f32>(0.0);
            }
            if ssr.frame_debug.y != 0u {
                return vec4<f32>(0.0, 0.0, 0.0, 1.0);
            }
            return vec4<f32>(sanitize_hdr(src.rgb), 1.0);
        }
        let dw = sample_ssr_water_slope(world_pos.xz, ssr.wave_time.x, cam_dist);
        let rip_n = vec3<f32>(surf_n.x - dw.x, surf_n.y, surf_n.z - dw.y);
        surf_n = select(surf_n, normalize(rip_n), dot(rip_n, rip_n) > 1e-8);
    }
@if(RAIN_RINGS) {
    // A rain puddle (tagged by `odyssey.wesl`) has its rings in its normal
    // already. The rain's broad unrest also bends its
    // reflection, so it never holds a still mirror at any distance. In a
    // view that blends its frames, a fine scatter of many small drops, new
    // every frame, also blurs it.
    let puddle = select(0.0, smoothstep(2.0, 6.0, f32(s_bin)), puddle_tag && !is_water_ssr && surf_n.y > 0.85);
    if puddle > 0.0 && ssr.wave_time.w > 0.0 {
        var rip = rain_ripples::unrest(world_pos.xz, ssr.wave_time.x, ssr.wave_time.w);
        if ssr.wave_time.z > 0.5 {
            rip += rain_ripples::scatter(world_pos.xz, ssr.frame_debug.x, ssr.wave_time.w);
        }
        rip *= puddle;
        surf_n = normalize(surf_n + vec3<f32>(rip.x, 0.0, rip.y));
    }
}
    // A glossy but not mirror-smooth surface reflects a cone, not a line.
    // In a view that blends its frames, a new random tilt of its normal
    // every frame, as wide as its roughness makes the microfacets, averages
    // into a blur as wide as that cone. A view that does not blend its
    // frames would show the tilts as noise, so it keeps a sharp reflection.
    // The tilt is a point of a disk in the surface's tangent plane, so the
    // blur is round whichever way the surface faces. A tilt that would
    // send the ray into the surface is turned the other way. The Fresnel
    // term and the ray's start keep the untilted normal `base_n`.
    let base_n = surf_n;
    var refl_dir = reflect(-view_dir, surf_n);
    if !is_water_ssr && ssr.wave_time.z > 0.5 && roughness > 0.001 {
        let alpha = roughness * roughness;
        var h = pixel_u.x * 1973u + pixel_u.y * 9277u + ssr.frame_debug.x * 26699u;
        h = (h ^ (h >> 15u)) * 2246822519u;
        h = (h ^ (h >> 13u)) * 3266489917u;
        h = h ^ (h >> 16u);
        var disk = vec2<f32>(f32(h & 65535u), f32(h >> 16u)) / 65536.0;
@if(RAY_QUERIES) {
        // One sample per sector of the disk in each 3x3 resolve footprint.
        // Use trace pixels so the half-resolution pass also covers all nine.
        let p = vec2<u32>(ign_xy);
        // Cycle the radial stratum too, since edge rejection can leave a
        // pixel without the full set of neighbours.
        let sector = (p.x % 3u + (p.y % 3u) * 3u + ssr.frame_debug.x % 9u) % 9u;
        let spin = f32(ssr.frame_debug.x % 256u) * (159.0 / 256.0);
        disk = fract((vec2<f32>(f32(sector), f32(sector * 4u)) + disk) / 9.0 + vec2<f32>(0.0, spin));
}
        let radius = sqrt(disk.x);
        let angle = disk.y * 6.2831853;
        let up = select(vec3<f32>(1.0, 0.0, 0.0), vec3<f32>(0.0, 1.0, 0.0), abs(base_n.y) < 0.99);
        let tangent = normalize(cross(up, base_n));
        let bitangent = cross(base_n, tangent);
        let tilt = (tangent * cos(angle) + bitangent * sin(angle)) * (radius * alpha * 1.6);
        var tilted = reflect(-view_dir, normalize(base_n + tilt));
        if dot(tilted, base_n) <= 0.02 {
            tilted = reflect(-view_dir, normalize(base_n - tilt));
        }
        if dot(tilted, base_n) > 0.02 {
            refl_dir = tilted;
        }
    }
    if is_water_ssr {
        refl_dir.y = max(refl_dir.y, 0.012);
        refl_dir = select(vec3<f32>(0.0, 1.0, 0.0), normalize(refl_dir), dot(refl_dir, refl_dir) > 1e-8);
    }

    let cam_fade = select(1.0, 1.0 - smoothstep(85.0, 145.0, cam_dist), is_water_ssr);
    let rough_fade = 1.0 - smoothstep(0.06, 0.58, roughness);
    let ndotv = max(dot(base_n, view_dir), 0.0);
    let f0 = select(mix(0.04, 0.72, refl_str), 0.07, is_water_ssr);
    let fresnel = f0 + (1.0 - f0) * pow(max(1.0 - ndotv, 0.0), select(5.0, 4.0, is_water_ssr));
    let str_scale = clamp(select(ssr.wave_time.y, 1.0, ssr.wave_time.y <= 0.0), 0.0, 2.0);
    let max_weight = fresnel * refl_str * rough_fade * cam_fade * str_scale;
    let weight_fade = select(smoothstep(0.010, 0.025, max_weight), 1.0, is_water_ssr);
    if !is_water_ssr && max_weight < 0.010 {
        return ssr_miss(src, separate);
    }

    // Reject reflections pointing predominantly back into the camera off grazing walls cleanly,
    // while keeping grazing floor/wall reflections sharp.
    let origin = select(
        world_pos + base_n * (0.025 + cam_dist * 0.002),
        world_pos + vec3<f32>(0.0, 0.12 + cam_dist * 0.004, 0.0),
        is_water_ssr,
    );
    let jitter = ign_noise(ign_xy, f32(ssr.frame_debug.x & 63u));
    var cur_step = select(0.10, 0.24, is_water_ssr);
    var ray_t = cur_step * (0.35 + 0.65 * jitter);
    var prev_t = 0.0;
    var found = false;
    var hit_uv = vec2<f32>(0.0);
    var hit_t = 0.0;
    var best_delta = 0.0;
    var best_thick = 1.0;
@if(SSR_SURROUNDINGS) {
    // The ray passed behind something drawn in front of it, so it cannot
    // see the area's surroundings either.
    var blocked = false;
}
    let max_steps = select(select(18u, 10u, reduced), select(22u, 14u, reduced), is_water_ssr);
    let max_dist = select(select(18.0, 12.0, reduced), 140.0, is_water_ssr);
    let step_mult = select(select(1.20, 1.32, reduced), select(1.24, 1.32, reduced), is_water_ssr);
    let min_depth_val = select(1e-6, 1e-4, is_water_ssr);
    let clip_origin = view.clip_from_world * vec4<f32>(origin, 1.0);
    let clip_dir = view.clip_from_world * vec4<f32>(refl_dir, 0.0);

    for (var i = 0u; i < max_steps; i++) {
        if ray_t > max_dist {
            break;
        }
        let clip_pos = clip_origin + clip_dir * ray_t;
        if clip_pos.w <= 1e-4 {
            break;
        }
        let inv_w = 1.0 / clip_pos.w;
        let ndc_xy = clip_pos.xy * inv_w;
        if abs(ndc_xy.x) > 1.0 || abs(ndc_xy.y) > 1.0 {
            break;
        }
        let uv = vec2<f32>(ndc_xy.x * 0.5 + 0.5, 0.5 - ndc_xy.y * 0.5);
        let tap = clamp(vec2<i32>(vp_origin + uv * vp_size), vec2<i32>(ssr.bounds.xy), vec2<i32>(ssr.bounds.zw) - vec2<i32>(1));
        let tap_depth = textureLoad(depth_tex, tap, 0i);
        let ray_depth = clip_pos.z * inv_w;
        if tap_depth > min_depth_val
            && (!is_water_ssr || ray_t >= 0.8)
            && !(view.clip_from_view[3][3] < 0.5 && tap_depth <= ray_depth)
        {
            let ray_dist = view_distance(ray_depth);
            let occ_dist = view_distance(tap_depth);
            let delta = ray_dist - occ_dist;
            let thickness = select(
                clamp(0.18 + cur_step * 0.85, 0.18, 1.35),
                clamp(0.32 + cur_step * 1.15, 0.32, 4.0),
                is_water_ssr,
            );
@if(SSR_SURROUNDINGS) {
            if delta >= thickness && occ_dist > 0.5 {
                blocked = true;
            }
}
            if delta > 0.015 && delta < thickness && !(is_water_ssr && abs(textureLoad(scene_tex, tap, 0i).a - 17.0) < 0.6) {
                found = true;
                hit_uv = uv;
                hit_t = ray_t;
                best_delta = delta;
                best_thick = thickness;
                break;
            }
        }
        prev_t = ray_t;
        cur_step = cur_step * step_mult;
        ray_t = ray_t + cur_step;
    }

    if !found {
@if(RAY_QUERIES) {
        if ssr.frame_debug.z != 0u {
            let traced = rt_reflection_fallback(
                origin,
                refl_dir,
                roughness,
                refl_str,
                base_n,
                view_dir,
                src.rgb,
                is_water_ssr,
                cam_dist,
                separate,
            );
            if traced.found {
                return traced.colour;
            }
        }
}
@if(SSR_SURROUNDINGS) {
        if !blocked {
            let surroundings_weight = select(
                surroundings_brdf(f0, roughness, ndotv) * refl_str * cam_fade * str_scale,
                max_weight,
                is_water_ssr,
            );
            return surroundings_reflection(
                src,
                origin,
                refl_dir,
                surroundings_weight * weight_fade,
                select(0.78, 0.82, is_water_ssr) * max(str_scale, 1.0),
                select(0.42, 0.65, is_water_ssr),
                roughness,
                separate,
            );
        }
}
        return ssr_miss(src, separate);
    }

    // Binary refinement steps for sub-step contact accuracy.
    var lo_t = prev_t;
    var hi_t = hit_t;
    let binary_thick = select(1.35, 4.0, is_water_ssr);
    let bin_steps = select(3u, 2u, reduced);
    let is_persp_ssr = view.clip_from_view[3][3] < 0.5;
    for (var j = 0u; j < bin_steps; j++) {
        let mid_t = 0.5 * (lo_t + hi_t);
        let clip_pos = clip_origin + clip_dir * mid_t;
        if clip_pos.w <= 1e-4 {
            break;
        }
        let inv_w = 1.0 / clip_pos.w;
        let ndc_xy = clip_pos.xy * inv_w;
        if abs(ndc_xy.x) > 1.0 || abs(ndc_xy.y) > 1.0 {
            break;
        }
        let uv = vec2<f32>(ndc_xy.x * 0.5 + 0.5, 0.5 - ndc_xy.y * 0.5);
        let tap = clamp(vec2<i32>(vp_origin + uv * vp_size), vec2<i32>(ssr.bounds.xy), vec2<i32>(ssr.bounds.zw) - vec2<i32>(1));
        let tap_depth = textureLoad(depth_tex, tap, 0i);
        var hit_mid = false;
        var mid_delta = 0.0;
        let ray_depth = clip_pos.z * inv_w;
        if tap_depth > min_depth_val && !(is_persp_ssr && tap_depth <= ray_depth) {
            let ray_dist = view_distance(ray_depth);
            let occ_dist = view_distance(tap_depth);
            let delta = ray_dist - occ_dist;
            if delta > 0.01 && delta < binary_thick && !(is_water_ssr && abs(textureLoad(scene_tex, tap, 0i).a - 17.0) < 0.6) {
                hit_mid = true;
                mid_delta = delta;
            }
        }
        if hit_mid {
            hi_t = mid_t;
            hit_uv = uv;
            best_delta = mid_delta;
        } else {
            lo_t = mid_t;
        }
    }

    // Read scene radiance at hit point (clamped inside main_pass_viewport).
    let whole_size = max(vec2<f32>(tex_size_i), vec2<f32>(1.0));
    let sample_texel = clamp(vp_origin + hit_uv * vp_size, vp_origin + 0.5, vp_origin + vp_size - 0.5);
    let norm_size_i = vec2<i32>(textureDimensions(normal_tex));
    let hit_i = clamp(vec2<i32>(sample_texel), vec2<i32>(0), norm_size_i - vec2<i32>(1));
    if is_water_ssr && abs(textureLoad(scene_tex, hit_i, 0i).a - 17.0) < 0.6 {
        if separate {
            return vec4<f32>(0.0, 0.0, 0.0, select(0.0, 1.0, ssr.frame_debug.y != 0u));
        }
        if ssr.frame_debug.y != 0u {
            return vec4<f32>(0.0, 0.0, 0.0, 1.0);
        }
        return vec4<f32>(sanitize_hdr(src.rgb), 1.0);
    }
    let max_refl = mix(4.0, 1.4, smoothstep(0.05, 0.52, roughness));
    let hit_col = sanitize_hdr(min(
        textureSampleLevel(scene_tex, linear_sampler, sample_texel / whole_size, 0.0).rgb,
        vec3<f32>(max_refl),
    ));

    // Reject hits whose surface faces away from our incoming reflection vector slightly.
    let hit_raw_n = textureLoad(normal_tex, hit_i, 0i).rgb * 2.0 - vec3<f32>(1.0);
    var back_fade = 1.0;
    if dot(hit_raw_n, hit_raw_n) > 1e-6 {
        let hit_n = normalize(hit_raw_n);
        back_fade = smoothstep(-0.25, 0.25, -dot(hit_n, refl_dir));
    }

    let edge_u = smoothstep(0.0, 0.10, min(hit_uv.x, 1.0 - hit_uv.x));
    let edge_v = smoothstep(0.0, 0.12, min(hit_uv.y, 1.0 - hit_uv.y));
    let dist_fade = 1.0 - smoothstep(max_dist * 0.55, max_dist, hi_t);
    let thick_fade = 1.0 - smoothstep(best_thick * 0.45, best_thick, best_delta);
    let max_w = select(0.78, 0.82, is_water_ssr);
    let weight = clamp(
        max_weight * edge_u * edge_v * dist_fade * back_fade * thick_fade * weight_fade,
        0.0,
        max_w * max(str_scale, 1.0),
    );

    let refl = sanitize_hdr(hit_col * weight);
    let atten_base = select(0.42, 0.65, is_water_ssr);
    if separate {
        return vec4<f32>(refl, clamp(weight * atten_base, 0.0, 1.0));
    }
    if ssr.frame_debug.y != 0u {
        return vec4<f32>(refl, 1.0);
    }
    let out_col = src.rgb * (1.0 - weight * atten_base) + refl;
    return vec4<f32>(sanitize_hdr(out_col), 1.0);
}

@if(SSR_HALF_TRACE) {
@fragment
fn trace_half(in: FullscreenVertexOutput) -> @location(0) vec4<f32> {
    let max_px = max(ssr.bounds.zw, ssr.bounds.xy + vec2<u32>(1u)) - vec2<u32>(1u);
@if(SS_OPT) {
    let vp_origin = vec2<f32>(ssr.bounds.xy);
    let vp_size = max(vec2<f32>(ssr.bounds.zw - ssr.bounds.xy), vec2<f32>(1.0));
    let frame_uv = clamp(in.uv, vec2<f32>(0.0), vec2<f32>(1.0));
    let full_px = clamp(vec2<u32>(vp_origin + frame_uv * vp_size), ssr.bounds.xy, max_px);
} @else {
    let half_u = vec2<u32>(in.position.xy);
    let full_px = clamp(ssr.bounds.xy + half_u * 2u, ssr.bounds.xy, max_px);
}
    let pixel_f = vec2<f32>(full_px) + vec2<f32>(0.5);
    return trace_ssr(full_px, pixel_f, in.position.xy, true, true);
}
} @else {
@fragment
fn fragment(in: FullscreenVertexOutput) -> @location(0) vec4<f32> {
    let pixel_u = vec2<u32>(in.position.xy);
@if(SSR_FULL_TRACE_RT) {
    let origin = ssr.bounds.xy;
    return trace_ssr(pixel_u + origin, in.position.xy + vec2<f32>(origin), in.position.xy, true, false);
} @else {
    return trace_ssr(pixel_u, in.position.xy, in.position.xy, false, false);
}
}
}
}
