// Water and the shore. It is split out of the main surface shader,
// `odyssey.wesl`, which imports it.

import bevy_pbr::render::forward_io::VertexOutput;
import bevy_pbr::render::mesh_view_bindings::{view, globals};
import kjk::lighting::{flash, fog};
import kjk::tone::{decode, encode, decode_22, encode_22};
@if(DEPTH_PREPASS) import bevy_pbr::render::mesh_view_bindings::depth_prepass_texture;
@if(MODERN_WATER && VIEW_TRANSMISSION_TEXTURE) import bevy_pbr::render::mesh_view_bindings::{view_transmission_texture, view_transmission_sampler};
import kjk::odyssey_bindings::{
    ENVMAP, HAS_BUMPMAP, LUMA, SHORE_WATER, WATER_BUMP, base_sampler, base_texture,
    bump_normal_texture, envmap_sampler, envmap_texture, lights, params, probe_list,
    water_foam_texture, water_sdf_params, water_sdf_sampler, water_sdf_texture,
    water_spectrum_sampler, water_spectrum_texture
};
import kjk::odyssey_helpers::{safe_normalize, view_distance};
import kjk::odyssey_light_list::{mesh_room};
import kjk::odyssey_shadows::{no_casters};
import kjk::odyssey_fight_lights::{fight_highlights_pbr};
@if(FITTED_LIGHTS) import kjk::odyssey_fitted_lights::{fitted_lights};
import kjk::odyssey_brdf::{ggx_spec};

// Water's colour and alpha (`WATER`): the env map reflected about the
// surface as the bump map's heights turn it, at full light. The bump's
// slopes are taken along the directions in which the texture's U and V grow
// on the surface.
fn water_shine(in: VertexOutput, uv: vec2<f32>) -> vec4<f32> {
    let step = 1.0 / vec2<f32>(textureDimensions(base_texture, 0));
    let height = textureSampleLevel(base_texture, base_sampler, uv, 0.0).r;
    let along_u = textureSampleLevel(base_texture, base_sampler, uv + vec2<f32>(step.x, 0.0), 0.0).r - height;
    let along_v = textureSampleLevel(base_texture, base_sampler, uv + vec2<f32>(0.0, step.y), 0.0).r - height;
    let normal = normalize(in.world_normal);
    let dp1 = dpdx(in.world_position.xyz);
    let dp2 = dpdy(in.world_position.xyz);
    let duv1 = dpdx(uv);
    let duv2 = dpdy(uv);
    let dp2perp = cross(dp2, normal);
    let dp1perp = cross(normal, dp1);
    let tangent = dp2perp * duv1.x + dp1perp * duv2.x;
    let bitangent = dp2perp * duv1.y + dp1perp * duv2.y;
    let scale = inverseSqrt(max(max(dot(tangent, tangent), dot(bitangent, bitangent)), 1e-20));
    let bumped = normalize(normal - WATER_BUMP * (along_u * tangent + along_v * bitangent) * scale);
    let incident = normalize(in.world_position.xyz - view.world_position);
    let mirrored = reflect(incident, bumped);
    // Bevy's world (y up) back to the game's (z up), as the env map below.
    let lookup = vec3<f32>(mirrored.x, -mirrored.z, mirrored.y);
    return textureSampleLevel(envmap_texture, envmap_sampler, lookup, 0.0);
}

@if(WATER_SURFACE) {
struct WaterSample {
    slope: vec2<f32>,
    height: f32,
    crest: f32,
    wind: f32,
}

const CASCADE1_CS: vec2<f32> = vec2<f32>(0.9703779, 0.2415921);
const CASCADE2_CS: vec2<f32> = vec2<f32>(-0.2927307, 0.9561950);
const CASCADE3_CS: vec2<f32> = vec2<f32>(-0.7549257, -0.6558103);

fn sample_water_cascade(
    world_xz: vec2<f32>,
    tile_m: f32,
    cs: vec2<f32>,
    drift: vec2<f32>,
    t: f32,
    lod: f32,
) -> vec4<f32> {
    let ca = cs.x;
    let sa = cs.y;
    let rot_pos = vec2<f32>(
        world_xz.x * ca - world_xz.y * sa,
        world_xz.x * sa + world_xz.y * ca,
    );
    let uv = rot_pos / tile_m + drift * t;
    let s = textureSampleLevel(water_spectrum_texture, water_spectrum_sampler, uv, lod);
    let local_slope = s.rg * 2.0 - vec2<f32>(1.0);
    // Rotate slope gradient back into world XZ.
    let world_slope = vec2<f32>(
        local_slope.x * ca + local_slope.y * sa,
        -local_slope.x * sa + local_slope.y * ca,
    );
    return vec4<f32>(world_slope, s.b, s.a);
}

// Non-repeating 3-cascade Phillips ocean spectrum + macro wind-gust variation patches.
fn sample_water_spectrum(
    world_xz: vec2<f32>,
    t: f32,
    cam_dist: f32,
    is_opaque_water: bool,
) -> WaterSample {
    let phased_xz = world_xz + lights.world_phase_xz.xz;
    let coord = select(phased_xz * 1.85, phased_xz, is_opaque_water);

    // Macro wind-gust / calm-slick patches (~88 m & ~173 m non-harmonic scales).
    let w1 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        coord / 88.0 + vec2<f32>(0.004, 0.002) * t,
        3.0,
    );
    let w2 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        coord / 173.0 + vec2<f32>(-0.002, 0.003) * t,
        3.5,
    );
    let wind_raw = clamp(0.5 * (w1.b + w2.b), 0.0, 1.0);
    let wind_patch = mix(0.38, 1.38, smoothstep(0.18, 0.82, wind_raw));

    // Cascade 1: Macro swells (~32 m tile, 14 deg, calm speed)
    let lod1 = clamp(log2(max(cam_dist / 38.0, 1.0)), 0.0, 5.5);
    let c1 = sample_water_cascade(coord, 32.0, CASCADE1_CS, vec2<f32>(0.022, 0.011), t, lod1);

    // Cascade 2: Mid-scale wind chop (~12.7 m tile, 107 deg)
    let lod2 = clamp(log2(max(cam_dist / 16.0, 1.0)), 0.0, 6.0);
    let c2 = sample_water_cascade(coord, 12.7, CASCADE2_CS, vec2<f32>(0.032, -0.015), t, lod2);

    // Cascade 3: Fine sparkle ripples (~4.1 m tile, 221 deg, skipped at distance)
    let fine_fade = 1.0 - smoothstep(18.0, 140.0, cam_dist);
    var c3 = vec4<f32>(0.0, 0.0, 0.5, 0.25);
    if fine_fade > 0.002 {
        let lod3 = clamp(log2(max(cam_dist / 5.5, 1.0)), 0.0, 6.5);
        c3 = sample_water_cascade(coord, 4.1, CASCADE3_CS, vec2<f32>(-0.044, 0.019), t, lod3);
    }

    let slope = c1.xy * (0.24 * mix(0.65, 1.15, wind_raw))
        + c2.xy * (0.26 * wind_patch)
        + c3.xy * (0.19 * wind_patch * fine_fade);
    let height = clamp(c1.z * 0.50 + c2.z * 0.34 + c3.z * 0.16, 0.0, 1.0);
    let crest = clamp(c1.w * 0.45 + c2.w * 0.40 + c3.w * 0.15, 0.0, 1.0);
    return WaterSample(slope, height, crest, wind_patch);
}

// Bevy binds the transmission texture only for a camera with
// `ScreenSpaceTransmission` (`VIEW_TRANSMISSION_TEXTURE`). On a camera without
// it, modern water is drawn without refraction, as where there is no depth
// prepass.
@if(MODERN_WATER && VIEW_TRANSMISSION_TEXTURE) {
fn water_frame_uv(pixel_xy: vec2<f32>) -> vec2<f32> {
    return (pixel_xy - view.main_pass_viewport.xy) / max(view.main_pass_viewport.zw, vec2<f32>(1.0));
}

fn water_screen_at(at: vec2<f32>) -> vec4<f32> {
    let corner = view.main_pass_viewport.xy;
    let size = max(view.main_pass_viewport.zw, vec2<f32>(1.0));
    let texel = clamp(corner + at * size, corner + 0.5, corner + size - 0.5);
    let whole = max(vec2<f32>(textureDimensions(view_transmission_texture)), vec2<f32>(1.0));
    return textureSampleLevel(view_transmission_texture, view_transmission_sampler, texel / whole, 0.0);
}
}

// Multi-scale cellular Voronoi seafoam (`WATER_FOAM`), physically advected along `advect_dir`.
fn sample_cellular_foam(
    world_xz: vec2<f32>,
    advect_dir: vec2<f32>,
    flow_speed: f32,
    t: f32,
    cam_dist: f32,
) -> vec3<f32> {
    let p_xz = world_xz + lights.world_phase_xz.xz;
    let lod1 = clamp(log2(max(cam_dist / 8.0, 1.0)), 0.0, 4.5);
    let lod2 = clamp(log2(max(cam_dist / 4.5, 1.0)), 0.0, 5.0);
    let adv1 = advect_dir * (t * flow_speed);
    let uv1 = (p_xz - adv1) / 3.1;
    let rot_xz = vec2<f32>(
        p_xz.x * 0.78 - p_xz.y * 0.62,
        p_xz.x * 0.62 + p_xz.y * 0.78,
    );
    let rot_adv = vec2<f32>(
        adv1.x * 0.78 - adv1.y * 0.62,
        adv1.x * 0.62 + adv1.y * 0.78,
    );
    let uv2 = (rot_xz - rot_adv * 0.72) / 1.35;
    let s1 = textureSampleLevel(water_foam_texture, water_spectrum_sampler, uv1, lod1);
    let s2 = textureSampleLevel(water_foam_texture, water_spectrum_sampler, uv2, lod2);
    let fine = clamp(s1.r * 0.55 + s2.r * 0.45, 0.0, 1.0);
    let med = clamp(s1.g * 0.60 + s2.g * 0.40, 0.0, 1.0);
    let clump = clamp(s1.b * 0.65 + s2.a * 0.35, 0.0, 1.0);
    return vec3<f32>(fine, med, clump);
}

// Dual-scrolled shallow underwater caustic filaments.
fn water_caustics(world_xz: vec2<f32>, t: f32) -> f32 {
    let p_xz = world_xz + lights.world_phase_xz.xz;
    let c1 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        p_xz / 2.9 + vec2<f32>(0.028, 0.017) * t,
        0.5,
    );
    let rot_xz = vec2<f32>(
        p_xz.x * 0.83 + p_xz.y * 0.55,
        -p_xz.x * 0.55 + p_xz.y * 0.83,
    );
    let c2 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        rot_xz / 1.85 + vec2<f32>(-0.022, 0.026) * t,
        0.5,
    );
    let ridge1 = clamp(1.0 - abs(c1.b * 2.0 - 1.0), 0.0, 1.0);
    let ridge1_sq = ridge1 * ridge1;
    let ridge2 = clamp(1.0 - abs(c2.a * 2.0 - 1.0), 0.0, 1.0);
    let ridge2_sq = ridge2 * ridge2;
    return clamp(ridge1_sq * ridge1_sq * 0.72 + ridge2_sq * ridge2_sq * sqrt(ridge2) * 0.68, 0.0, 1.35);
}

struct WaterSdfSample {
    shore_dist: f32,
    cliff_dist: f32,
    shore_dir: vec2<f32>,
    cliff_away: vec2<f32>,
    water_y: f32,
    valid: bool,
}

// Samples the area's baked 2D world-space shoreline & cliff SDF (`WATER_SDF`).
fn sample_water_sdf(world_xz: vec2<f32>) -> WaterSdfSample {
    let max_shore = water_sdf_params.info.z;
    let land_range = water_sdf_params.info.w;
    let max_cliff = water_sdf_params.extra.x;
    if water_sdf_params.info.y < 0.5 {
        return WaterSdfSample(max_shore, max_cliff, vec2<f32>(0.0, 1.0), vec2<f32>(0.0, 1.0), 0.0, false);
    }
    let uv = (world_xz - water_sdf_params.bounds.xy) * water_sdf_params.bounds.zw;
    if any(uv < vec2<f32>(0.0)) || any(uv > vec2<f32>(1.0)) {
        return WaterSdfSample(max_shore, max_cliff, vec2<f32>(0.0, 1.0), vec2<f32>(0.0, 1.0), water_sdf_params.info.x, true);
    }
    let texel = textureSampleLevel(water_sdf_texture, water_sdf_sampler, uv, 0.0);
    let shore_dist = texel.r * (max_shore + land_range) - land_range;
    let cliff_dist = texel.g * max_cliff;
    let raw_dir = texel.ba * 2.0 - vec2<f32>(1.0);
    let dlen2 = dot(raw_dir, raw_dir);
    let shore_dir = select(vec2<f32>(0.0, 1.0), raw_dir * inverseSqrt(dlen2), dlen2 > 1e-5);

    var cliff_away = -shore_dir;
    if cliff_dist < 5.2 {
        let step_uv = 1.0 / max(vec2<f32>(textureDimensions(water_sdf_texture, 0)), vec2<f32>(1.0));
        let gx = textureSampleLevel(water_sdf_texture, water_sdf_sampler, uv + vec2<f32>(step_uv.x, 0.0), 0.0).g - texel.g;
        let gz = textureSampleLevel(water_sdf_texture, water_sdf_sampler, uv + vec2<f32>(0.0, step_uv.y), 0.0).g - texel.g;
        let g = vec2<f32>(gx, gz);
        let gl2 = dot(g, g);
        if gl2 > 1e-8 {
            cliff_away = g * inverseSqrt(gl2);
        }
    }
    return WaterSdfSample(shore_dist, cliff_dist, shore_dir, cliff_away, water_sdf_params.info.x, true);
}

fn shore_coast_warp_m(world_xz: vec2<f32>, t: f32) -> f32 {
    let p_xz = world_xz + lights.world_phase_xz.xz;
    let w1 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        p_xz / 32.0 + vec2<f32>(0.0025, -0.0015) * t,
        2.5,
    ).b;
    let w2 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        p_xz / 14.0 + vec2<f32>(-0.0035, 0.0025) * t,
        1.5,
    ).a;
    return (w1 * 0.65 + w2 * 0.35 - 0.5) * 2.8;
}

struct WaterShade {
    rgb: vec3<f32>,
    alpha: f32,
    foam: f32,
    foam_col: vec3<f32>,
}

// Phase 5 Modern Water shader: supports translucent refractive pools/rivers (`WATER`),
// opaque ocean water with SDF rolling shoaling waves & cliff/hull impact foam (`OPAQUE_WATER`),
// and seamless shoreline swash (`SHORE_WATER`).
fn water_modern_core(
    in: VertexOutput,
    uv: vec2<f32>,
    dp1: vec3<f32>,
    dp2: vec3<f32>,
    duv1: vec2<f32>,
    duv2: vec2<f32>,
    linear_output: bool,
    base_rgb: vec3<f32>,
    is_opaque_water: bool,
    has_pre_sdf: bool,
    pre_sdf: WaterSdfSample,
    has_pre_warp: bool,
    pre_warp_m: f32,
) -> WaterShade {
    let raw_has_n = dot(in.world_normal, in.world_normal) > 1e-8;
    let geom_n = select(vec3<f32>(0.0, 1.0, 0.0), normalize(in.world_normal), raw_has_n);
    let is_shore_mat = (params.flags & SHORE_WATER) != 0u;
    let normal = select(geom_n, vec3<f32>(0.0, 1.0, 0.0), is_shore_mat);
    // Vertical falling-water sheets (e.g. Manaan fountain waterfall) need
    // downward aerated cascades instead of horizontal XZ wave stripes or sharp
    // cubemap mirror reflections.
    let waterfall_t = select(0.0, 1.0 - smoothstep(0.35, 0.65, abs(normal.y)), !is_opaque_water);

    var bump_offset = vec3<f32>(0.0);
    if !is_opaque_water || (params.flags & HAS_BUMPMAP) != 0u {
        let uv2 = vec2<f32>(uv.x * 0.8 - uv.y * 0.6, uv.x * 0.6 + uv.y * 0.8) * 1.65
            + vec2<f32>(-globals.time * 0.006, globals.time * 0.005);
        var h1_u = 0.0;
        var h1_v = 0.0;
        var h2_u = 0.0;
        var h2_v = 0.0;
        if !is_opaque_water {
            let tex_step = 1.0 / max(vec2<f32>(textureDimensions(base_texture, 0)), vec2<f32>(1.0));
            let h1 = textureSampleLevel(base_texture, base_sampler, uv, 0.0).r;
            h1_u = textureSampleLevel(base_texture, base_sampler, uv + vec2<f32>(tex_step.x, 0.0), 0.0).r - h1;
            h1_v = textureSampleLevel(base_texture, base_sampler, uv + vec2<f32>(0.0, tex_step.y), 0.0).r - h1;
            let h2 = textureSampleLevel(base_texture, base_sampler, uv2, 0.0).r;
            h2_u = textureSampleLevel(base_texture, base_sampler, uv2 + vec2<f32>(tex_step.x, 0.0), 0.0).r - h2;
            h2_v = textureSampleLevel(base_texture, base_sampler, uv2 + vec2<f32>(0.0, tex_step.y), 0.0).r - h2;
        } else {
            let tex_step = 1.0 / max(vec2<f32>(textureDimensions(bump_normal_texture, 0)), vec2<f32>(1.0));
            let uv_b = uv + vec2<f32>(globals.time * 0.005, -globals.time * 0.003);
            let h1 = textureSampleLevel(bump_normal_texture, base_sampler, uv_b, 0.0).r;
            h1_u = textureSampleLevel(bump_normal_texture, base_sampler, uv_b + vec2<f32>(tex_step.x, 0.0), 0.0).r - h1;
            h1_v = textureSampleLevel(bump_normal_texture, base_sampler, uv_b + vec2<f32>(0.0, tex_step.y), 0.0).r - h1;
            let h2 = textureSampleLevel(bump_normal_texture, base_sampler, uv2, 0.0).r;
            h2_u = textureSampleLevel(bump_normal_texture, base_sampler, uv2 + vec2<f32>(tex_step.x, 0.0), 0.0).r - h2;
            h2_v = textureSampleLevel(bump_normal_texture, base_sampler, uv2 + vec2<f32>(0.0, tex_step.y), 0.0).r - h2;
        }
        let dp2perp = cross(normal, dp2);
        let dp1perp = cross(dp1, normal);
        let tangent = dp2perp * duv1.x + dp1perp * duv2.x;
        let bitangent = dp2perp * duv1.y + dp1perp * duv2.y;
        let scale = inverseSqrt(max(max(dot(tangent, tangent), dot(bitangent, bitangent)), 1e-20));
        let along_u = h1_u * 0.65 + (h2_u * 0.8 + h2_v * 0.6) * 0.45;
        let along_v = h1_v * 0.65 + (-h2_u * 0.6 + h2_v * 0.8) * 0.45;
        bump_offset = WATER_BUMP * 0.85 * (along_u * tangent + along_v * bitangent) * scale;
    }

    let view_vec = view.world_position - in.world_position.xyz;
    let cam_dist = length(view_vec);
    let v_dir = view_vec / max(cam_dist, 1e-4);
    let ws = sample_water_spectrum(in.world_position.xz, globals.time, cam_dist, is_opaque_water);

    var shore_slope = vec2<f32>(0.0);
    var cliff_slope = vec2<f32>(0.0);
    var shallow_t = 0.0;
    var foam = 0.0;
    var foam_crest_lift = 0.0;
    var water_depth = 2.5;
    var shore_alpha = 1.0;

    if is_opaque_water {
        var sdf = pre_sdf;
        if !has_pre_sdf {
            sdf = sample_water_sdf(in.world_position.xz);
        }
        if sdf.valid && abs(in.world_position.y - sdf.water_y) < 2.2 {
            let near_shore = sdf.shore_dist < 17.5 && sdf.shore_dist > -2.5;
            let near_cliff = sdf.cliff_dist < 5.2;
            if near_shore || near_cliff {
                var warp_m = pre_warp_m;
                if !has_pre_warp {
                    warp_m = shore_coast_warp_m(in.world_position.xz, globals.time);
                }

                // 1. Shoaling 3D shore waves rolling steadily from the bay onto the beach (`~9.0 s` period).
                if near_shore {
                    let d_shoal = sdf.shore_dist + warp_m + 1.55 * sqrt(max(sdf.shore_dist + 0.5, 0.0));
                    let wave_u = fract(d_shoal * 0.135 + globals.time * 0.111);
                    let front_tilt = smoothstep(0.0, 0.16, wave_u) * (1.0 - smoothstep(0.16, 0.34, wave_u));
                    let back_tilt = smoothstep(0.28, 0.55, wave_u) * (1.0 - smoothstep(0.55, 0.96, wave_u));
                    let shoal_amp = (1.0 - smoothstep(2.4, 17.5, sdf.shore_dist)) * smoothstep(-1.8, 0.4, sdf.shore_dist);
                    shore_slope = sdf.shore_dir * ((front_tilt * 0.48 - back_tilt * 0.20) * shoal_amp);
                    foam_crest_lift = front_tilt * shoal_amp;

                    // Coherent breaking whitewater bore with physically advected cellular foam webbing.
                    if sdf.shore_dist < 6.5 {
                        let bore_env = smoothstep(0.07, 0.18, wave_u)
                            * (1.0 - smoothstep(0.20, 0.68, wave_u))
                            * (1.0 - smoothstep(1.5, 6.5, sdf.shore_dist))
                            * smoothstep(-1.8, -0.1, sdf.shore_dist);
                        if bore_env > 0.005 {
                            let cf = sample_cellular_foam(in.world_position.xz, sdf.shore_dir, 0.95, globals.time, cam_dist);
                            let bore_core = smoothstep(0.35, 0.82, bore_env)
                                * smoothstep(0.12, 0.52, cf.z + bore_env * 0.52);
                            let bore_lace = smoothstep(0.05, 0.50, bore_env)
                                * smoothstep(0.24, 0.68, cf.x * 0.64 + cf.y * 0.52) * 0.85;
                            foam = max(foam, max(bore_core, bore_lace));
                        }
                    }
                }

                // 2. Cliff, boulder, seawall, and crashed starship hull impact waves & waterline collar.
                if near_cliff {
                    let cliff_near = 1.0 - smoothstep(0.15, 4.8, sdf.cliff_dist);
                    let lap_phase = sdf.cliff_dist * 2.1 - globals.time * 0.92 + warp_m * 0.65;
                    cliff_slope = sdf.cliff_away * (cos(lap_phase) * 0.24 * cliff_near);

                    let cf_c = sample_cellular_foam(in.world_position.xz, sdf.cliff_away, 0.52, globals.time, cam_dist);
                    let collar = (1.0 - smoothstep(0.08, 1.15, sdf.cliff_dist))
                        * smoothstep(0.15, 0.54, cf_c.z + 0.36 * (1.0 - smoothstep(0.0, 0.55, sdf.cliff_dist)));
                    let c_u = fract(globals.time * 0.133 - sdf.cliff_dist * 0.24 + warp_m * 0.18);
                    let c_wave = smoothstep(0.0, 0.15, c_u) * (1.0 - smoothstep(0.18, 0.62, c_u));
                    let c_ring = c_wave * (1.0 - smoothstep(0.25, 4.2, sdf.cliff_dist))
                        * smoothstep(0.24, 0.66, cf_c.x * 0.62 + cf_c.y * 0.52) * 0.88;
                    foam = clamp(max(foam, max(collar * 0.96, c_ring)), 0.0, 0.96);
                }

                shallow_t = clamp(
                    max(1.0 - smoothstep(0.2, 7.8, sdf.shore_dist), 1.0 - smoothstep(0.25, 4.4, sdf.cliff_dist)),
                    0.0,
                    1.0,
                );
            }
        }
    }

    if !is_opaque_water && waterfall_t > 0.001 {
        let wf_coord = vec2<f32>(in.world_position.x + in.world_position.z, in.world_position.y) * 1.65;
        let cf_wf = sample_cellular_foam(wf_coord, vec2<f32>(0.0, -1.0), 1.85, globals.time, cam_dist);
        let streaks = clamp(cf_wf.x * 0.52 + cf_wf.y * 0.48 + cf_wf.z * 0.35, 0.0, 1.0);
        let wf_foam = waterfall_t * clamp(0.16 + smoothstep(0.28, 0.80, streaks) * 0.58, 0.0, 0.78);
        foam = max(foam, wf_foam);
    }

    let total_slope_xz = ws.slope * (1.0 - waterfall_t) + shore_slope + cliff_slope;
    let wave_slope = vec3<f32>(-total_slope_xz.x, 0.0, -total_slope_xz.y);
    let raw_water_n = normal - bump_offset + wave_slope;
    let w_normal = safe_normalize(mix(normal, safe_normalize(raw_water_n, normal), 0.96), normal);

    let ndotv = max(dot(w_normal, v_dir), 0.0);
    let oma = 1.0 - ndotv;
    let oma2 = oma * oma;
    let fresnel = 0.02 + 0.98 * (oma2 * oma2 * oma);

    let water_amb = clamp(
        dot(decode_22(params.world_ambient.rgb), LUMA) * 1.8 + select(0.24, 0.65, probe_list.sun_way.w > 0.5),
        0.22,
        1.15,
    );

    let mirrored = reflect(-v_dir, w_normal);
    var env_lin = vec3<f32>(0.0);
    var env_a = 1.0;
    if (params.flags & ENVMAP) != 0u {
        let lookup = vec3<f32>(mirrored.x, -mirrored.z, mirrored.y);
        let slope_mag = length(total_slope_xz);
        // Soften pre-baked room cubemap sampling on translucent pools/waterfalls
        // so static cubemap walls blend naturally with ripples rather than projecting
        // sharp mismatched architectural features; opaque ocean stays crisp.
        let env_lod = select(
            mix(1.4, 2.8, clamp(slope_mag * 2.0 + waterfall_t, 0.0, 1.0)),
            mix(0.0, 0.8, clamp(slope_mag * 1.2, 0.0, 1.0)),
            is_opaque_water,
        );
        let env_sample = textureSampleLevel(envmap_texture, envmap_sampler, lookup, env_lod);
        env_lin = decode_22(env_sample.rgb) * water_amb;
        env_a = clamp(env_sample.a, 0.35, 1.0);
    } else {
        // Synthesize a rich cerulean sky reflection gradient when an opaque sea mesh
        // (such as Lehon's lightmapped `LUN_sea01`) ships without an envmap texture.
        let fog_lin = decode_22(params.fog_color.rgb);
        let sky_lum = clamp(
            dot(fog_lin, LUMA) * 0.85 + dot(decode_22(params.world_ambient.rgb), LUMA) * 0.45,
            0.16,
            0.72,
        );
        let sky_horizon = mix(fog_lin * 0.88, vec3<f32>(0.48, 0.64, 0.82) * max(sky_lum, 0.32), 0.40);
        let sky_zenith = vec3<f32>(0.04, 0.14, 0.38) * (sky_lum * 1.45);
        let sky_t = pow(clamp(max(mirrored.y, 0.0), 0.0, 1.0), 0.55);
        env_lin = mix(sky_horizon, sky_zenith, sky_t);
    }

    var refr_body = vec3<f32>(0.0);
    var has_refraction = false;
    if !is_opaque_water {
@if(DEPTH_PREPASS) {
        let tex_max = vec2<i32>(textureDimensions(depth_prepass_texture)) - vec2<i32>(1);
        let tap = clamp(vec2<i32>(in.position.xy), vec2<i32>(0), tex_max);
        let bg_depth = textureLoad(depth_prepass_texture, tap, 0i);
        if bg_depth > 1e-6 {
            let surf_dist = view_distance(in.position.z);
            water_depth = max(view_distance(bg_depth) - surf_dist, 0.0);
            shore_alpha = mix(smoothstep(0.0, 0.16, water_depth), 1.0, waterfall_t);
            let edge_band = (1.0 - smoothstep(0.04, 0.58, water_depth))
                * smoothstep(0.0, 0.04, water_depth)
                * (1.0 - waterfall_t);
            if edge_band > 0.005 {
                let cf_pool = sample_cellular_foam(in.world_position.xz, vec2<f32>(0.6, 0.8), 0.35, globals.time, cam_dist);
                foam = clamp(max(foam, edge_band * smoothstep(0.24, 0.68, cf_pool.x * 0.65 + cf_pool.y * 0.55) * 0.82), 0.0, 0.90);
            }

@if(MODERN_WATER && VIEW_TRANSMISSION_TEXTURE) {
            let base_frame_uv = water_frame_uv(in.position.xy);
            let refr_strength = 0.022
                * mix(1.0, 0.25, waterfall_t)
                * smoothstep(0.0, 0.35, water_depth)
                / max(cam_dist * 0.16, 1.0);
            let slope_for_refr = mix(ws.slope, bump_offset.xz * 2.5, waterfall_t);
            let refr_uv = clamp(base_frame_uv + vec2<f32>(slope_for_refr.x, -slope_for_refr.y) * refr_strength, vec2<f32>(0.001), vec2<f32>(0.999));
            let vp_origin = view.main_pass_viewport.xy;
            let vp_size = max(view.main_pass_viewport.zw, vec2<f32>(1.0));
            let vp_min_i = clamp(vec2<i32>(vp_origin), vec2<i32>(0), tex_max);
            let vp_max_i = clamp(vec2<i32>(vp_origin + vp_size) - vec2<i32>(1), vp_min_i, tex_max);
            let refr_tap = clamp(vec2<i32>(vp_origin + refr_uv * vp_size), vp_min_i, vp_max_i);
            let refr_depth = textureLoad(depth_prepass_texture, refr_tap, 0i);
            var use_uv = base_frame_uv;
            var use_depth = water_depth;
            if refr_depth > 1e-6 {
                let refr_dist = view_distance(refr_depth);
                if refr_dist > surf_dist + 0.015 {
                    use_uv = refr_uv;
                    use_depth = max(refr_dist - surf_dist, 0.0);
                }
            }
            let raw_under = water_screen_at(use_uv).rgb;
            var under_lin = select(decode_22(max(raw_under, vec3<f32>(0.0))), raw_under, linear_output);
            let caus_mask = smoothstep(0.02, 0.16, use_depth) * exp(-use_depth * 0.50) * (1.0 - waterfall_t);
            if caus_mask > 0.005 && cam_dist < 48.0 {
                let caus = water_caustics(in.world_position.xz + ws.slope * 0.32, globals.time);
                under_lin = under_lin + vec3<f32>(0.72, 0.94, 1.00) * (caus * caus_mask * 0.24 * max(water_amb, 0.45));
            }
            // A vertical waterfall is a thin curtain rather than a deep basin, so
            // horizontal distance to the room wall behind it must not trigger deep
            // Beer-Lambert darkening.
            let absorb_depth = mix(use_depth, min(use_depth, 0.10), waterfall_t);
            let transmittance = exp(-absorb_depth * vec3<f32>(0.55, 0.17, 0.075));
            let deep_scatter = mix(
                vec3<f32>(0.014, 0.062, 0.088) * max(water_amb, 0.45),
                env_lin * 0.22 + vec3<f32>(0.012, 0.045, 0.062),
                0.35,
            );
            refr_body = under_lin * transmittance + deep_scatter * (vec3<f32>(1.0) - transmittance);
            has_refraction = true;
}
        }
}
    }

    let wind_t = clamp(ws.wind - 0.35, 0.0, 1.0);
    let rough1 = mix(0.018, 0.042, wind_t);
    let rough2 = mix(0.10, 0.19, wind_t);
    var spec = vec3<f32>(0.0);
    let f0 = vec3<f32>(0.04);
    var best_dir = normalize(vec3<f32>(-0.32, 0.52, 0.79));
    var best_col = vec3<f32>(1.15, 1.12, 1.02) * max(water_amb, 0.55);
    if probe_list.sun_way.w > 0.5 {
        best_dir = probe_list.sun_way.xyz;
        best_col = probe_list.sun_colour.rgb;
        let glint = ggx_spec(w_normal, v_dir, best_dir, rough1, f0) * 4.5
            + ggx_spec(w_normal, v_dir, best_dir, rough2, f0) * 0.85;
        spec = spec + best_col * glint;
        if probe_list.sun2_way.w > 0.5 {
            let s2_dir = probe_list.sun2_way.xyz;
            let glint2 = ggx_spec(w_normal, v_dir, s2_dir, rough1, f0) * 4.5
                + ggx_spec(w_normal, v_dir, s2_dir, rough2, f0) * 0.85;
            spec = spec + probe_list.sun2_colour.rgb * glint2;
        }
    } else {
        if lights.sun_pos_valid.w > 0.5 {
            let to_l = lights.sun_pos_valid.xyz - in.world_position.xyz;
            let dist = length(to_l);
            if dist > 1.0 && to_l.y > 0.0 {
                best_dir = to_l / dist;
                best_col = lights.sun_color.rgb;
            }
        }
        let glint = ggx_spec(w_normal, v_dir, best_dir, rough1, f0) * 4.5
            + ggx_spec(w_normal, v_dir, best_dir, rough2, f0) * 0.85;
        spec = spec + best_col * glint;
    }
    let room = mesh_room(in.instance_index);
    spec = spec + fight_highlights_pbr(in.world_position.xyz, w_normal, normal, v_dir, 0.10, f0, room, no_casters(), in.position.xy);
@if(FITTED_LIGHTS) {
    if !is_opaque_water || cam_dist < 55.0 {
        let water_fitted = fitted_lights(in.world_position.xyz, w_normal, w_normal, normal, true, room, no_casters(), 0.0, 0.0, 0.0, false, true, true, v_dir, 0.12, f0);
        spec = spec + water_fitted.spec * 0.75;
    }
}
    spec = min(spec, vec3<f32>(5.5));

    let deep = 1.0 - exp(-water_depth * 0.55);
    let trough_tint = vec3<f32>(0.54, 0.70, 0.89);
    let crest_tint = vec3<f32>(1.16, 1.28, 1.22);
    let wave_shade = 0.80 + 0.40 * clamp(dot(w_normal, best_dir), 0.0, 1.0);
    let sss_view = pow(clamp(dot(v_dir, safe_normalize(-best_dir + w_normal * 0.5, w_normal)), 0.0, 1.0), 3.0);
    let sss_crest = max(
        smoothstep(0.45, 0.90, ws.crest) * smoothstep(0.40, 0.85, ws.height),
        foam_crest_lift * 0.85,
    );
    let sss_col = vec3<f32>(0.035, 0.27, 0.28) * (sss_crest * (0.28 + 0.72 * sss_view) * max(water_amb, 0.45));
    var ocean_body = decode_22(base_rgb) * mix(trough_tint, crest_tint, ws.height) * wave_shade + sss_col;
    if shallow_t > 0.001 {
        let shelf_turq = vec3<f32>(0.055, 0.30, 0.32) * max(water_amb, 0.48);
        var obs_caus = 0.0;
        let caus_fade = 1.0 - smoothstep(24.0, 48.0, cam_dist);
        if caus_fade > 0.005 {
            obs_caus = water_caustics(in.world_position.xz, globals.time) * shallow_t * 0.14 * max(water_amb, 0.45) * caus_fade;
        }
        ocean_body = mix(ocean_body, shelf_turq, shallow_t * 0.45) + vec3<f32>(0.72, 0.96, 1.00) * obs_caus;
    }
    let legacy_body = mix(vec3<f32>(0.015, 0.045, 0.055), env_lin * 0.22 + vec3<f32>(0.01, 0.035, 0.045), 0.55);
    let non_opaque_body = select(legacy_body, refr_body + sss_col * (0.5 * (1.0 - waterfall_t)), has_refraction);
    let body_tint = select(non_opaque_body, ocean_body, is_opaque_water);

    let pool_env_mix = clamp(fresnel * 0.78 + 0.04, 0.04, 0.72);
    let wf_env_mix = clamp(fresnel * 0.18 + 0.02, 0.02, 0.20);
    let env_mix = select(
        mix(pool_env_mix, wf_env_mix, waterfall_t),
        clamp(fresnel * 0.85 + 0.04, 0.04, 0.78),
        is_opaque_water,
    ) * (1.0 - foam * 0.82);

    // Sunlit foam shading: white crests catch the sun & sky fill, thin edges tint tropical aqua.
    let foam_sun = min(best_col * (0.48 + 0.52 * max(dot(w_normal, best_dir), 0.0)), vec3<f32>(1.45)) * 0.72;
    let foam_fill = env_lin * 0.32 + vec3<f32>(0.24, 0.30, 0.33) * max(water_amb, 0.45);
    let foam_albedo = mix(vec3<f32>(0.62, 0.89, 0.93), vec3<f32>(1.00, 0.99, 0.96), smoothstep(0.18, 0.65, foam));
    let foam_lit = clamp(foam_albedo * (foam_sun + foam_fill), vec3<f32>(0.0), vec3<f32>(1.75));

    let surf_lin = mix(body_tint, env_lin, env_mix) + spec * (1.0 - foam * 0.78);
    var out_lin = mix(surf_lin, foam_lit, foam);
    if !linear_output {
        out_lin = encode_22(clamp(out_lin, vec3<f32>(0.0), vec3<f32>(1.0)));
    }
    if is_opaque_water {
        return WaterShade(out_lin, 1.0, foam, foam_lit);
    }
    if has_refraction {
        let pool_alpha = clamp(max(shore_alpha, foam * 0.88), 0.0, 1.0);
        let wf_alpha = clamp(mix(params.tint.a * 0.85, 0.88, foam), 0.28, 0.90);
        let final_alpha = mix(pool_alpha, wf_alpha, waterfall_t);
        return WaterShade(out_lin, final_alpha, foam, foam_lit);
    }
    let base_alpha = clamp(max(params.tint.a * 0.75, mix(0.28, 0.90, deep)), 0.0, 0.96);
    let pool_legacy_alpha = clamp(max(base_alpha * env_a, fresnel * 0.92) + foam * 0.6, 0.0, 0.98) * shore_alpha;
    let wf_legacy_alpha = clamp(mix(params.tint.a * 0.82, 0.86, foam), 0.25, 0.88);
    let final_alpha = mix(pool_legacy_alpha, wf_legacy_alpha, waterfall_t);
    return WaterShade(out_lin, final_alpha, foam, foam_lit);
}

// How fast falling water gains speed, in metres each second squared. It is
// below the true 9.8, because spray and rock hold the water back.
const FALL_PULL: f32 = 6.5;

// Smooth noise from 0 to 1, with one value for each whole number.
fn fall_noise(p: vec2<f32>) -> f32 {
    let cell = floor(p);
    let f = p - cell;
    let w = f * f * (3.0 - 2.0 * f);
    let k = vec4<u32>(bitcast<vec2<u32>>(vec2<i32>(cell)), bitcast<vec2<u32>>(vec2<i32>(cell) + vec2<i32>(1)));
    let v = vec4<f32>(fall_hash(k.xy), fall_hash(k.zy), fall_hash(k.xw), fall_hash(k.zw));
    return mix(mix(v.x, v.y, w.x), mix(v.z, v.w, w.x), w.y);
}

fn fall_hash(cell: vec2<u32>) -> f32 {
    var h = (cell.x * 0x9E3779B1u) ^ (cell.y * 0x85EBCA77u);
    h = (h ^ (h >> 15u)) * 0xC2B2AE3Du;
    h ^= h >> 13u;
    return f32(h & 0xFFFFu) / 65535.0;
}

// Falling water (`TextureFacts::fall_flow`). The mesh is a stack of sheets,
// and each sheet's U starts at 16 times its number.
//   0  the body of the water, which is clear at the lip and turns white
//   1  strands of white water in front of it
//   2  loose spray in front of the strands
//   3  the foam on the pool, whose V runs away from the foot of the fall
fn fall(in: VertexOutput, light: vec3<f32>, sunny: bool, linear_output: bool) -> WaterShade {
    let sheet = u32(clamp(floor(in.uv.x / 16.0 + 0.001), 0.0, 3.0));
    let across = fract(in.uv.x / 16.0 + 0.001) * 64.0 + f32(sheet) * 7.3;
    let fallen = max(in.uv.y * 4.0, 0.0);
    let start = -params.glow.w;
    // How long this water has been on its way. The pattern moves with that
    // time, so it speeds up and stretches as it falls.
    let speed = sqrt(start * start + 2.0 * FALL_PULL * fallen);
    var way = (speed - start) / FALL_PULL;
    if sheet == 3u {
        // The foam slows down as it spreads.
        way = fallen * (0.55 + fallen * 0.05);
    }
    let run = way - globals.time * select(1.0, 0.72, sheet == 1u) * select(1.0, 0.55, sheet == 3u);
    let cam_dist = length(view.world_position - in.world_position.xyz);
    let lod = clamp(log2(max(cam_dist / 9.0, 1.0)), 0.0, 5.0);
    var thick = 0.0;
    var relief = 0.0;
    var fine = 0.0;
    if sheet == 3u {
        let web = textureSampleLevel(water_foam_texture, water_spectrum_sampler, vec2<f32>(across / 1.7, run * 1.2), lod).rgb;
        let at = vec2<f32>(across, run * 1.8);
        let lump = fall_noise(at * 1.1) * 0.5 + fall_noise(at * 2.7 + 3.0) * 0.3 + fall_noise(at * 7.0) * 0.2;
        thick = lump * 0.75 + web.r * 0.25;
        relief = (fall_noise((at + vec2<f32>(0.0, 0.12)) * 2.7 + 3.0) - fall_noise(at * 2.7 + 3.0)) * 0.6;
    } else {
        // The strands sway a little.
        let x = across + (fall_noise(vec2<f32>(across * 0.7, run * 0.9)) - 0.5) * 0.35;
        // Strands thinner than a pixel become an even grey.
        let width = cam_dist * 0.0011;
        let keep = vec2<f32>(1.0) - smoothstep(vec2<f32>(0.10, 0.04), vec2<f32>(0.30, 0.12), vec2<f32>(width));
        let broad = fall_noise(vec2<f32>(x / 1.9, run * 1.3));
        let strand = fall_noise(vec2<f32>(x / 0.42 + 11.0, run * 5.0));
        let beside = fall_noise(vec2<f32>((x + 0.10) / 0.42 + 11.0, run * 5.0));
        let thread = mix(0.5, fall_noise(vec2<f32>(x / 0.15 + 5.0, run * 8.0)), keep.x);
        fine = mix(0.5, fall_noise(vec2<f32>(x / 0.055, run * 14.0)), keep.y);
        thick = broad * 0.34 + strand * 0.30 + thread * 0.22 + fine * 0.14;
        relief = clamp((strand - beside) * 0.7 + (thread - 0.5) * 0.35, -0.35, 0.35);
    }

    // The sheet's own edges are ragged, and it ends softly at rock.
    let side = min(in.uv_b.x, 1.0 - in.uv_b.x);
    var edge = smoothstep(0.0, 0.10, side - (1.0 - thick) * 0.09);
@if(DEPTH_PREPASS) {
    let last = vec2<i32>(textureDimensions(depth_prepass_texture)) - vec2<i32>(1);
    let behind = textureLoad(depth_prepass_texture, clamp(vec2<i32>(in.position.xy), vec2<i32>(0), last), 0i);
    edge *= smoothstep(0.0, 0.22, view_distance(behind) - view_distance(in.position.z));
}
    let down = in.uv_b.y;
    // White water is full of air, and it gains air as it falls.
    let air = smoothstep(0.0, 0.34, down);
    var white = 0.0;
    var alpha = 0.0;
    if sheet == 0u {
        white = clamp(air * 0.42 + smoothstep(0.34, 0.60, thick) * (0.35 + air * 0.45), 0.0, 1.0);
        alpha = mix(0.55, 0.98, clamp(white * 1.25 + smoothstep(0.30, 0.55, thick) * 0.35, 0.0, 1.0)) * smoothstep(0.30, 0.80, fallen);
    } else if sheet == 1u {
        white = 1.0;
        alpha = smoothstep(0.43, 0.66, thick) * smoothstep(0.0, 0.16, down) * 0.92;
    } else if sheet == 2u {
        white = 1.0;
        alpha = smoothstep(0.50, 0.74, fine * 0.35 + thick * 0.65) * smoothstep(0.15, 0.70, down) * 0.60;
    } else {
        white = 1.0;
        let left = 1.0 - smoothstep(0.05, 1.0, down);
        alpha = smoothstep(0.78 - left * 0.75, 0.98 - left * 0.70, thick) * smoothstep(0.0, 0.25, left) * 0.92;
    }

    var shine = light;
    if sunny && probe_list.sun_way.w > 0.5 {
        let n = safe_normalize(in.world_normal, vec3<f32>(0.0, 1.0, 0.0));
        // White water spreads the light, so its shaded side is bright too.
        let turned = select(abs(dot(n, probe_list.sun_way.xyz)), 0.75, sheet == 3u);
        let facing = clamp(turned * 0.7 + 0.3 + relief, 0.0, 1.0);
        // The gaps between the strands lie in shade.
        shine += probe_list.sun_colour.rgb * facing * (0.25 + 0.75 * smoothstep(0.32, 0.66, thick)) * 0.25;
    }
    let deep = vec3<f32>(0.085, 0.150, 0.150);
    let foam = vec3<f32>(0.80, 0.82, 0.81) * (0.62 + 0.38 * smoothstep(0.30, 0.68, thick) + relief * 0.5);
    var rgb = mix(deep, foam, white) * shine;
    if !linear_output {
        rgb = encode_22(clamp(rgb, vec3<f32>(0.0), vec3<f32>(1.0)));
    }
    return WaterShade(rgb, clamp(alpha * edge, 0.0, 1.0), white, rgb);
}

@if(MODERN_WATER) {
// How much of the bed's light a metre of the river's water lets through, as
// the exponent for red, green and blue, and the colour of its own haze.
const RIVER_ABSORB: vec3<f32> = vec3<f32>(0.62, 0.25, 0.24);
const RIVER_HAZE: vec3<f32> = vec3<f32>(0.030, 0.066, 0.062);

// The slope of one layer of ripples, along (across, downstream). `at` is in
// metres, and the layer is stretched along the current.
fn river_layer(at: vec2<f32>, tile: f32, turn: vec2<f32>, speed: f32, footprint: f32) -> vec2<f32> {
    let p = vec2<f32>(at.x, (at.y - globals.time * speed) * 0.55);
    let q = vec2<f32>(p.x * turn.x - p.y * turn.y, p.x * turn.y + p.y * turn.x) / tile;
    let size = f32(textureDimensions(water_spectrum_texture, 0).x);
    let lod = clamp(log2(max(footprint * size / tile, 1.0)), 0.0, 8.0);
    let s = textureSampleLevel(water_spectrum_texture, water_spectrum_sampler, q, lod).rg * 2.0 - vec2<f32>(1.0);
    let back = vec2<f32>(s.x * turn.x + s.y * turn.y, -s.x * turn.y + s.y * turn.x);
    return vec2<f32>(back.x, back.y * 0.55);
}

struct RiverTrace {
    rgb: vec3<f32>,
    // 1 where the ray met something on the screen.
    hit: f32,
}

// Follows a reflected ray over the frame behind the water.
fn river_trace(origin: vec3<f32>, way: vec3<f32>, pixel: vec2<f32>) -> RiverTrace {
@if(DEPTH_PREPASS && VIEW_TRANSMISSION_TEXTURE) {
    let clip_origin = view.clip_from_world * vec4<f32>(origin, 1.0);
    let clip_way = view.clip_from_world * vec4<f32>(way, 0.0);
    let corner = view.main_pass_viewport.xy;
    let size = max(view.main_pass_viewport.zw, vec2<f32>(1.0));
    let noise = fract(52.9829189 * fract(dot(pixel + 5.588238 * f32(globals.frame_count % 64u), vec2<f32>(0.06711056, 0.00583715))));
    var step = 0.16;
    var before = 0.0;
    var along = step * (0.4 + 0.6 * noise);
    for (var i = 0u; i < 30u; i++) {
        let clip = clip_origin + clip_way * along;
        if clip.w <= 1e-4 {
            break;
        }
        let ndc = clip.xy / clip.w;
        if abs(ndc.x) > 1.0 || abs(ndc.y) > 1.0 {
            break;
        }
        let at = vec2<f32>(ndc.x * 0.5 + 0.5, 0.5 - ndc.y * 0.5);
        let depth = textureLoad(depth_prepass_texture, vec2<i32>(corner + at * size), 0i);
        let gap = clip.w - view_distance(depth);
        if depth > 1e-6 && gap > 0.0 && gap < 0.35 + step * 1.3 {
            // Halve the last step until it ends on the surface.
            var low = before;
            var high = along;
            for (var j = 0u; j < 5u; j++) {
                let middle = 0.5 * (low + high);
                let c = clip_origin + clip_way * middle;
                let n = c.xy / c.w;
                let m = vec2<f32>(n.x * 0.5 + 0.5, 0.5 - n.y * 0.5);
                let d = textureLoad(depth_prepass_texture, vec2<i32>(corner + m * size), 0i);
                if c.w > view_distance(d) {
                    high = middle;
                } else {
                    low = middle;
                }
            }
            let c = clip_origin + clip_way * high;
            let n = c.xy / c.w;
            let edge = max(abs(n.x), abs(n.y));
            let raw = max(water_screen_at(vec2<f32>(n.x * 0.5 + 0.5, 0.5 - n.y * 0.5)).rgb, vec3<f32>(0.0));
            return RiverTrace(min(raw, vec3<f32>(8.0)), 1.0 - smoothstep(0.88, 1.0, edge));
        }
        before = along;
        step *= 1.22;
        along += step;
    }
}
    return RiverTrace(vec3<f32>(0.0), 0.0);
}

// A clear stream (`TextureFacts::river_flow`). The bed shows through water
// that takes away red light first, ripples run with the current, and the
// surface mirrors the frame and then the env map, which holds the area's sky.
fn river(in: VertexOutput, dp1: vec3<f32>, dp2: vec3<f32>, light: vec3<f32>, linear_output: bool) -> WaterShade {
    let flow = params.glow.w;
    let spot = in.uv * 4.0;
    // The directions across the river and downstream, from the UVs.
    let du = dpdx(in.uv);
    let dv = dpdy(in.uv);
    let turn = du.x * dv.y - dv.x * du.y;
    let safe = select(turn, 1e-9, abs(turn) < 1e-9);
    let down = safe_normalize((dp2 * du.x - dp1 * dv.x) / safe, vec3<f32>(0.0, 0.0, 1.0));
    let across = safe_normalize((dp1 * dv.y - dp2 * du.y) / safe, vec3<f32>(1.0, 0.0, 0.0));

    let to_eye = view.world_position - in.world_position.xyz;
    let cam_dist = length(to_eye);
    let v = to_eye / max(cam_dist, 1e-4);
    let up = max(v.y, 0.02);

    // How deep the water is under the point that the eye sees through it.
    var deep = 1.0;
    var surface_distance = 1.0;
@if(DEPTH_PREPASS) {
    let last = vec2<i32>(textureDimensions(depth_prepass_texture)) - vec2<i32>(1);
    let here = clamp(vec2<i32>(in.position.xy), vec2<i32>(0), last);
    surface_distance = view_distance(in.position.z);
    let bed = textureLoad(depth_prepass_texture, here, 0i);
    deep = max(view_distance(bed) / max(surface_distance, 1e-4) - 1.0, 0.0) * to_eye.y;
}

    let footprint = cam_dist * 0.0011 / sqrt(up);
    let swirl = textureSampleLevel(water_spectrum_texture, water_spectrum_sampler,
        (spot - vec2<f32>(0.0, globals.time * flow * 0.35)) / vec2<f32>(23.0, 41.0), 3.0).rg - vec2<f32>(0.5);
    let bent = spot + swirl * vec2<f32>(2.2, 1.2);
    // Shallow water runs rougher over its stones.
    let rough_run = mix(1.5, 0.85, smoothstep(0.08, 0.80, deep));
    let slope = (river_layer(bent, 11.0, vec2<f32>(0.970, 0.242), flow * 0.8, footprint) * 0.075
        + river_layer(bent, 4.3, vec2<f32>(-0.292, 0.956), flow * 1.05, footprint) * 0.120
        + river_layer(bent, 1.7, vec2<f32>(-0.755, -0.656), flow * 1.25, footprint) * 0.105) * rough_run;
    let n = normalize(vec3<f32>(0.0, 1.0, 0.0) - across * slope.x - down * slope.y);
    let ndotv = max(dot(n, v), 0.02);
    let fresnel = 0.035 + 0.90 * pow(1.0 - ndotv, 4.6);

    // The bed, bent by the ripples.
    var body = RIVER_HAZE * light;
@if(DEPTH_PREPASS && VIEW_TRANSMISSION_TEXTURE) {
    let corner = view.main_pass_viewport.xy;
    let size = max(view.main_pass_viewport.zw, vec2<f32>(1.0));
    let bend = -n.xz * min(deep, 1.0) * 0.28 / max(surface_distance, 0.5);
    let right = vec2<f32>(view.world_from_view[0].x, view.world_from_view[0].z);
    let ahead = vec2<f32>(view.world_from_view[1].x, view.world_from_view[1].z);
    let straight = water_frame_uv(in.position.xy);
    var at = clamp(straight + vec2<f32>(dot(bend, right), -dot(bend, ahead)) * view.clip_from_view[1][1] * 0.5,
        vec2<f32>(0.001), vec2<f32>(0.999));
    let bent_depth = textureLoad(depth_prepass_texture, vec2<i32>(corner + at * size), 0i);
    var under = max(view_distance(bent_depth) / max(surface_distance, 1e-4) - 1.0, 0.0) * to_eye.y;
    // Do not take the colour of a stone that stands in front of the water.
    if under < 0.01 {
        at = straight;
        under = deep;
    }
    let raw = max(water_screen_at(at).rgb, vec3<f32>(0.0));
    var seen = select(decode_22(raw), raw, linear_output);
    let caustic = water_caustics(in.world_position.xz + slope * 0.6, globals.time * 1.6);
    seen *= 1.0 + (caustic * 1.1 - 0.16) * smoothstep(0.02, 0.25, under) * exp(-under * 0.9) * (1.0 - smoothstep(18.0, 40.0, cam_dist));
    // The light comes down through the water, and back up at the angle that
    // it bends to.
    let path = under * (1.15 + 1.0 / sqrt(1.0 - (1.0 - up * up) / 1.777));
    let through = exp(-path * RIVER_ABSORB);
    body = seen * through + RIVER_HAZE * light * (vec3<f32>(1.0) - exp(-vec3<f32>(path * 0.8)));
}

    // The mirror: the frame where the ray meets it, else the sky.
    var way = reflect(-v, n);
    way = normalize(vec3<f32>(way.x, max(way.y, 0.015), way.z));
    let blur = clamp(log2(max(footprint * 40.0, 1.0)), 0.0, 3.0);
    let sky = decode_22(textureSampleLevel(envmap_texture, envmap_sampler, vec3<f32>(way.x, -way.z, way.y), blur).rgb);
    let traced = river_trace(in.world_position.xyz + vec3<f32>(0.0, 0.01, 0.0), way, in.position.xy);
    let mirrored = mix(sky, select(decode_22(traced.rgb), traced.rgb, linear_output), traced.hit);

    var glint = vec3<f32>(0.0);
    if probe_list.sun_way.w > 0.5 {
        glint = probe_list.sun_colour.rgb * ggx_spec(n, v, probe_list.sun_way.xyz, 0.11, vec3<f32>(0.02)) * (1.0 - traced.hit);
    }

    // A little broken foam where the water runs thin over stones.
    let lace = sample_cellular_foam(vec2<f32>(bent.x, bent.y * 0.6) * 1.5, vec2<f32>(0.0, 1.0), flow * 0.9, globals.time, cam_dist);
    let thin = (1.0 - smoothstep(0.03, 0.16, deep)) * 0.62 + (1.0 - smoothstep(0.10, 0.60, deep)) * 0.24;
    // Patches of the river are broken, and others run smooth.
    let patch_ = smoothstep(-0.16, 0.14, swirl.x + swirl.y);
    let broken = lace.z * 0.50 + lace.x * 0.35 + lace.y * 0.15 + thin * 0.42 + patch_ * 0.10;
    let foam = smoothstep(0.68, 1.02, broken) * smoothstep(0.02, 0.30, thin) * 0.72;
    let foam_colour = light * vec3<f32>(0.66, 0.62, 0.55);

    var rgb = mix(body * (1.0 - fresnel) + mirrored * fresnel, foam_colour, foam) + min(glint, vec3<f32>(8.0)) * (1.0 - foam);
    if !linear_output {
        rgb = encode_22(clamp(rgb, vec3<f32>(0.0), vec3<f32>(1.0)));
    }
    return WaterShade(rgb, smoothstep(0.0, 0.035, deep), foam, foam_colour);
}
}

fn water_modern(
    in: VertexOutput,
    uv: vec2<f32>,
    dp1: vec3<f32>,
    dp2: vec3<f32>,
    duv1: vec2<f32>,
    duv2: vec2<f32>,
    linear_output: bool,
    base_rgb: vec3<f32>,
    is_opaque_water: bool,
) -> WaterShade {
    let empty_sdf = WaterSdfSample(0.0, 0.0, vec2<f32>(0.0, 1.0), vec2<f32>(0.0, 1.0), 0.0, false);
    return water_modern_core(
        in, uv, dp1, dp2, duv1, duv2, linear_output, base_rgb, is_opaque_water,
        false, empty_sdf, false, 0.0,
    );
}
}
