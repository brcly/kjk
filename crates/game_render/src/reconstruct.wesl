// The pictures DLSS Ray Reconstruction reads beside the frame
// (`reconstruct.rs`, `kjk_game::ray_reconstruction`).

import bevy_render::view::View;

enable wgpu_ray_query;

// Bevy's `PreviousViewData`.
struct PreviousView {
    view_from_world: mat4x4<f32>,
    clip_from_world: mat4x4<f32>,
    unjittered_clip_from_world: mat4x4<f32>,
    clip_from_view: mat4x4<f32>,
    world_from_clip: mat4x4<f32>,
    view_from_clip: mat4x4<f32>,
}

@group(0) @binding(0) var<uniform> view: View;
@group(0) @binding(1) var<uniform> before: PreviousView;
@group(0) @binding(2) var depth_tex: texture_depth_2d;
@group(0) @binding(3) var motion_tex: texture_2d<f32>;
@group(0) @binding(4) var normal_tex: texture_2d<f32>;
@group(0) @binding(5) var detail_normal_tex: texture_2d<f32>;
@group(0) @binding(6) var colour_tex: texture_2d<f32>;
@group(0) @binding(7) var shine_tex: texture_2d<f32>;
@group(0) @binding(8) var scene_rays: acceleration_structure;
@group(0) @binding(9) var diffuse_out: texture_storage_2d<rgba8unorm, write>;
@group(0) @binding(10) var specular_out: texture_storage_2d<rgba8unorm, write>;
@group(0) @binding(11) var normal_out: texture_storage_2d<rgba16float, write>;
@group(0) @binding(12) var specular_motion_out: texture_storage_2d<rgba16float, write>;

// Characters, rooms, placeables and doors (`odyssey_ray_shadows.wesl`).
const RAY_WALLS: u32 = 3u;
// How far a mirror ray looks, and how far away a miss is taken to be.
const REACH: f32 = 60.0;
const FAR: f32 = 10000.0;
// A rougher surface's reflection has no shape that could be followed.
const MIRROR_ROUGHNESS: f32 = 0.36;

fn unfold(e: vec2<f32>) -> vec3<f32> {
    let up = 1.0 - abs(e.x) - abs(e.y);
    var side = e;
    if up < 0.0 {
        side = (vec2<f32>(1.0) - abs(e.yx)) * select(vec2<f32>(-1.0), vec2<f32>(1.0), e >= vec2<f32>(0.0));
    }
    return normalize(vec3<f32>(side.x, up, side.y));
}

// The normal the main pass shaded with, or the prepass's where none was
// written. Zero where there is no surface.
fn surface_normal(pixel: vec2<i32>) -> vec3<f32> {
    let folded = textureLoad(detail_normal_tex, pixel, 0i).rg;
    if all(abs(folded) <= vec2<f32>(1.001)) {
        return unfold(folded);
    }
    let raw = textureLoad(normal_tex, pixel, 0i).rgb * 2.0 - vec3<f32>(1.0);
    let len = dot(raw, raw);
    return select(vec3<f32>(0.0), raw / sqrt(max(len, 1e-8)), len > 1e-6);
}

// The average reflectance towards the eye, as NVIDIA's guide works it out
// (the fit by Hable and others that its appendix gives).
fn average_reflectance(f0: vec3<f32>, alpha: f32, n_dot_v: f32) -> vec3<f32> {
    let x = vec4<f32>(1.0, n_dot_v, n_dot_v * n_dot_v, n_dot_v * n_dot_v * n_dot_v);
    let y = vec4<f32>(1.0, alpha, alpha * alpha, alpha * alpha * alpha);
    let m1 = mat2x2<f32>(0.99044, 1.29678, -1.28514, -0.755907);
    let m2 = mat3x3<f32>(1.0, 20.3225, 121.563, 2.92338, -27.0302, 626.13, 59.4188, 222.592, 316.627);
    let m3 = mat2x2<f32>(0.0365463, 9.0632, 3.32707, -9.04756);
    let m4 = mat3x3<f32>(1.0, 9.04401, 5.56589, 3.59685, -16.3174, 19.7886, -1.36772, 9.22949, -20.2123);
    let bias = dot(m1 * x.xy, y.xy) / dot(m2 * x.xyw, y.xyw) * clamp(f0.g * 50.0, 0.0, 1.0);
    let scale = dot(m3 * x.xy, y.xy) / dot(m4 * x.xzw, y.xyw);
    return f0 * max(0.0, scale) + vec3<f32>(max(0.0, bias));
}

fn on_screen(clip: vec4<f32>) -> vec2<f32> {
    return clip.xy / max(clip.w, 1e-5) * vec2<f32>(0.5, -0.5);
}

// How far a point that stands still moved on the screen since the last frame.
fn still_motion(at: vec3<f32>) -> vec2<f32> {
    let now = view.unjittered_clip_from_world * vec4<f32>(at, 1.0);
    let past = before.unjittered_clip_from_world * vec4<f32>(at, 1.0);
    return on_screen(now) - on_screen(past);
}

@compute @workgroup_size(8, 8, 1)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let size = vec2<u32>(view.main_pass_viewport.zw);
    if any(id.xy >= size) {
        return;
    }
    // The pictures start at the corner of the part that is drawn, as the
    // frame handed to NVIDIA does.
    let pixel = vec2<i32>(id.xy);
    let depth = textureLoad(depth_tex, pixel, 0i);
    let motion = textureLoad(motion_tex, pixel, 0i).xy;
    let normal = surface_normal(pixel);
    if depth <= 0.0 || dot(normal, normal) < 0.5 {
        textureStore(diffuse_out, pixel, vec4<f32>(0.5, 0.5, 0.5, 1.0));
        textureStore(specular_out, pixel, vec4<f32>(0.0));
        textureStore(normal_out, pixel, vec4<f32>(0.0));
        textureStore(specular_motion_out, pixel, vec4<f32>(motion, 0.0, 0.0));
        return;
    }
    let colour = textureLoad(colour_tex, pixel, 0i);
    let shine = textureLoad(shine_tex, pixel, 0i);
    let uv = (vec2<f32>(id.xy) + vec2<f32>(0.5)) / vec2<f32>(size);
    let lifted = view.world_from_clip * vec4<f32>(uv.x * 2.0 - 1.0, 1.0 - uv.y * 2.0, depth, 1.0);
    let at = lifted.xyz / lifted.w;
    let to_eye = view.world_position - at;
    let away = length(to_eye);
    let eye_dir = to_eye / max(away, 1e-4);
    let n_dot_v = clamp(abs(dot(normal, eye_dir)), 0.0, 1.0);

    textureStore(diffuse_out, pixel, vec4<f32>(colour.rgb, 1.0));
    textureStore(specular_out, pixel, vec4<f32>(average_reflectance(shine.rgb, colour.a * colour.a, n_dot_v), 1.0));
    textureStore(normal_out, pixel, vec4<f32>(normal, colour.a));

    // What a flat mirror shows seems to stand as far behind it as the thing
    // stands in front of it. The motion of that point is the reflection's.
    // A surface that moves by itself keeps its own motion.
    var mirrored = motion;
    let itself = length((motion - still_motion(at)) * vec2<f32>(size));
    if shine.a > 0.03 && colour.a <= MIRROR_ROUGHNESS && itself < 0.5 {
        var q: ray_query;
        rayQueryInitialize(&q, scene_rays, RayDesc(
            RAY_FLAG_FORCE_OPAQUE,
            RAY_WALLS,
            0.0,
            REACH,
            at + normal * (0.025 + away * 0.002),
            reflect(-eye_dir, normal),
        ));
        _ = rayQueryProceed(&q);
        let hit = rayQueryGetCommittedIntersection(&q);
        let behind = select(hit.t, FAR, hit.kind == RAY_QUERY_INTERSECTION_NONE);
        mirrored = still_motion(at - eye_dir * behind);
    }
    textureStore(specular_motion_out, pixel, vec4<f32>(mirrored, 0.0, 0.0));
}
