// The mood of a place (`mood.rs`), such as the red haze of Juhani's grove.
//
// It reads the finished frame before the temporal resolve and writes it
// back. Three things change together:
// 1. The light on surfaces is multiplied by `shade`, so trees and stones go
//    dark. A lightsaber, and the light it throws, keep their own colour.
// 2. The sky's brightness picks a colour between the three sky colours.
// 3. A haze is added along the ray. It lies low in the place, drifts in
//    wisps, and glows towards the sun.

import bevy_core_pipeline::fullscreen_vertex_shader::FullscreenVertexOutput;
import bevy_render::view::View;

struct Mood {
    // The drawn part of the frame, in pixels: its first and its last corner.
    bounds: vec4<u32>,
    // xyz: the middle of the place, w: how strong the mood is, from 0 to 1.
    place: vec4<f32>,
    // x: inner radius, y: outer radius, z: the haze's height, w: seconds.
    shape: vec4<f32>,
    // x: density in the place, y: density outside it, z: frame number.
    air: vec4<f32>,
    // xyz: the way to the sun.
    sun: vec4<f32>,
    haze: vec4<f32>,
    glow: vec4<f32>,
    shade: vec4<f32>,
    sky_dark: vec4<f32>,
    sky_middle: vec4<f32>,
    sky_bright: vec4<f32>,
}

@group(0) @binding(0) var frame: texture_2d<f32>;
@group(0) @binding(1) var depth_tex: texture_depth_2d;
@group(0) @binding(2) var<uniform> view: View;
@group(0) @binding(3) var<uniform> mood: Mood;

const STEPS: u32 = 10u;
const REACH: f32 = 150.0;
// Where the painted land and sky begin, in metres.
const SKY_NEAR: f32 = 260.0;
const SKY_FAR: f32 = 420.0;

fn hash3(p: vec3<f32>) -> f32 {
    var q = fract(p * 0.1031);
    q += dot(q, q.zyx + 31.32);
    return fract((q.x + q.y) * q.z);
}

fn noise3(p: vec3<f32>) -> f32 {
    let i = floor(p);
    let f = p - i;
    let u = f * f * (3.0 - 2.0 * f);
    let a = mix(hash3(i), hash3(i + vec3<f32>(1.0, 0.0, 0.0)), u.x);
    let b = mix(hash3(i + vec3<f32>(0.0, 1.0, 0.0)), hash3(i + vec3<f32>(1.0, 1.0, 0.0)), u.x);
    let c = mix(hash3(i + vec3<f32>(0.0, 0.0, 1.0)), hash3(i + vec3<f32>(1.0, 0.0, 1.0)), u.x);
    let d = mix(hash3(i + vec3<f32>(0.0, 1.0, 1.0)), hash3(i + vec3<f32>(1.0, 1.0, 1.0)), u.x);
    return mix(mix(a, b, u.y), mix(c, d, u.y), u.z);
}

// How much `p` lies in the place, from 0 to 1.
fn within(p: vec3<f32>) -> f32 {
    return (1.0 - smoothstep(mood.shape.x, mood.shape.y, distance(p.xz, mood.place.xz))) * mood.place.w;
}

@fragment
fn fragment(in: FullscreenVertexOutput) -> @location(0) vec4<f32> {
    let pixel = vec2<i32>(in.position.xy);
    let source = textureLoad(frame, pixel, 0);
    if any(vec2<u32>(pixel) < mood.bounds.xy) || any(vec2<u32>(pixel) >= mood.bounds.zw) {
        return source;
    }
    let depth = max(textureLoad(depth_tex, pixel, 0i), 1e-7);
    let uv = (in.position.xy - vec2<f32>(mood.bounds.xy)) / vec2<f32>(mood.bounds.zw - mood.bounds.xy);
    let clip = vec4<f32>(uv.x * 2.0 - 1.0, 1.0 - uv.y * 2.0, depth, 1.0);
    let hit = view.world_from_clip * clip;
    let eye = view.world_position;
    let ray = hit.xyz / hit.w - eye;
    let far = length(ray);
    let way = ray / max(far, 1e-4);

    let here = within(eye);
    let sky = smoothstep(SKY_NEAR, SKY_FAR, far);
    let there = max(here, within(eye + ray) * (1.0 - sky));

    var colour = max(source.rgb, vec3<f32>(0.0));
    let luma = dot(colour, vec3<f32>(0.2126, 0.7152, 0.0722));
    // Very bright things are lightsabers and bolts. The light that they
    // throw is a much purer blue or green than any cloth or stone.
    let high = max(colour.r, max(colour.g, colour.b));
    let own = smoothstep(0.62, 0.88, 1.0 - colour.r / max(high, 1e-3)) * smoothstep(0.06, 0.35, high);
    let keep = max(own, smoothstep(3.0, 6.0, luma)) * (1.0 - sky);
    // A little of the colour goes first, so green and gold turn to red.
    let lit = mix(colour, vec3<f32>(luma), 0.45) * mood.shade.rgb;
    let light = min(luma / (0.35 + luma) * 1.35, 1.0);
    let painted = mix(
        mix(mood.sky_dark.rgb, mood.sky_middle.rgb, smoothstep(0.22, 0.72, light)),
        mood.sky_bright.rgb,
        smoothstep(0.66, 1.0, light),
    );
    colour = mix(colour, mix(lit, painted, sky), there * (1.0 - keep));

    // The haze along the ray, a little of it in every step.
    let end = min(far, REACH);
    let step = end / f32(STEPS);
    let start = fract(52.9829189 * fract(dot(in.position.xy + 5.588238 * (mood.air.z % 64.0), vec2<f32>(0.06711056, 0.00583715))));
    var thick = 0.0;
    for (var i = 0u; i < STEPS; i++) {
        let p = eye + way * (step * (f32(i) + start));
        let up = exp(-max(p.y - mood.place.y, 0.0) / mood.shape.z);
        var dense = mood.air.y * here;
        let inside = within(p);
        // High above the place the wisps are too thin to see.
        if inside * up > 0.02 {
            let drift = p - vec3<f32>(0.55, 0.06, 0.25) * mood.shape.w;
            var wisp = noise3(drift * 0.13);
            // Small wisps are lost in the distance.
            if step * f32(i) < 45.0 {
                wisp = wisp * 0.65 + noise3(drift * 0.41) * 0.35;
            }
            dense += mood.air.x * inside * smoothstep(0.15, 0.8, wisp) * 1.6;
        }
        thick += dense * up * step;
    }
    // Past the last step only the land outside the place is left.
    let level = max(way.y, 0.0);
    thick += mood.air.y * here * max(min(far, 600.0) - REACH, 0.0) * exp(-level * 14.0);
    let cover = 1.0 - exp(-thick);
    let toward = saturate(dot(way, mood.sun.xyz) * 0.5 + 0.5);
    let shine = pow(toward, 9.0) * 0.45 + pow(toward, 60.0) * 0.55;
    // Low haze lies in the shade of the ground, and high haze takes the sky.
    let lift = smoothstep(-0.10, 0.22, way.y);
    let air = mix(mood.haze.rgb, mood.glow.rgb, shine * (0.22 + 0.78 * lift));
    return vec4<f32>(mix(colour, air, cover), source.a);
}
