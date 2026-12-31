// The small life of an open area (`lib.rs`): seeds in the wind, swarms of
// midges, butterflies, and glowing insects at night. Each quad knows its home
// on the ground, its kind and its number. The vertex shader works out where
// it is from them and the clock.

import bevy_pbr::render::mesh_functions::{get_world_from_local, mesh_position_local_to_world};
import bevy_pbr::render::mesh_view_bindings::view;
import bevy_pbr::render::view_transformations::position_world_to_clip;
import kjk::tone::encode_22;

struct Life {
    // xyz the way the wind blows, w the clock in seconds.
    wind_clock: vec4<f32>,
    way1: vec4<f32>,
    sun1: vec4<f32>,
    way2: vec4<f32>,
    sun2: vec4<f32>,
    // w 1 when the main pass is linear.
    soft: vec4<f32>,
    // x how much it is day, y how much it is night, z how low the sun stands,
    // w the length of the gusts in metres.
    hour: vec4<f32>,
    // x how much a mood of the sky file lies over the place.
    mood: vec4<f32>,
    seed: vec4<f32>,
    midge: vec4<f32>,
    wing1: vec4<f32>,
    wing2: vec4<f32>,
    // w how bright the glow is.
    glow: vec4<f32>,
    leaf: vec4<f32>,
}

@group(constants::MATERIAL_BIND_GROUP) @binding(0) var<uniform> life: Life;

const SEED: u32 = 0u;
const MIDGE: u32 = 1u;
const WING: u32 = 2u;
const GLOW: u32 = 3u;
const BIRD: u32 = 4u;
const LEAF: u32 = 5u;
const TAU: f32 = 6.2831853;
// The size of each kind in metres: half a seed, half a midge, a wing, and the
// halo of a glowing insect.
const SEED_M: f32 = 0.017;
const MIDGE_M: f32 = 0.0045;
const WING_M: f32 = 0.048;
const HALO_M: f32 = 0.13;
const BIRD_M: f32 = 0.42;
// Half the length of a leaf.
const LEAF_M: f32 = 0.060;
// A glow is never drawn smaller than this many pixels across.
const GLOW_PX: f32 = 9.0;
// Nothing is drawn smaller than this many pixels across. It gets clearer instead.
const LEAST_PX: f32 = 1.3;
// From the first distance to the second each kind fades out, in metres.
const FADE_SEED: vec2<f32> = vec2<f32>(28.0, 48.0);
const FADE_MIDGE: vec2<f32> = vec2<f32>(18.0, 34.0);
const FADE_WING: vec2<f32> = vec2<f32>(38.0, 60.0);
const FADE_GLOW: vec2<f32> = vec2<f32>(50.0, 75.0);
const FADE_BIRD: vec2<f32> = vec2<f32>(420.0, 700.0);

struct Varyings {
    @builtin(position) position: vec4<f32>,
    @location(0) corner: vec2<f32>,
    // Its light, and its opacity in w.
    @location(1) light: vec4<f32>,
    @location(2) @interpolate(flat) kind: u32,
    @location(3) @interpolate(flat) own: f32,
}

fn pcg(v: u32) -> u32 {
    let state = v * 747796405u + 2891336453u;
    let word = ((state >> ((state >> 28u) + 4u)) ^ state) * 277803737u;
    return (word >> 22u) ^ word;
}

fn random4(n: u32) -> vec4<f32> {
    let a = pcg(n);
    let b = pcg(a);
    let c = pcg(b);
    let d = pcg(c);
    return vec4<f32>(f32(a), f32(b), f32(c), f32(d)) * (1.0 / 4294967295.0);
}

// Soft wandering from -1 to 1 along each axis.
fn wander(t: f32, r: vec4<f32>) -> vec3<f32> {
    let p = r.xyz * TAU;
    return vec3<f32>(
        0.6 * sin(t * 0.71 + p.x) + 0.4 * sin(t * 1.63 + p.y * 3.0),
        0.6 * sin(t * 0.93 + p.y) + 0.4 * sin(t * 2.11 + p.z * 3.0),
        0.6 * sin(t * 0.83 + p.z) + 0.4 * sin(t * 1.37 + p.x * 3.0),
    );
}

fn phase(cosine: f32, g: f32) -> f32 {
    let g2 = g * g;
    return (1.0 - g2) / pow(max(1.0 + g2 - 2.0 * g * cosine, 1e-4), 1.5);
}

struct Bug {
    at: vec3<f32>,
    // How much of it is there, from 0 to 1.
    there: f32,
}

// The ground's height beside the home, on its slope.
fn slope(up: vec3<f32>, off: vec2<f32>) -> f32 {
    return -(up.x * off.x + up.z * off.y) / max(up.y, 0.5);
}

fn seed_at(home: vec3<f32>, up: vec3<f32>, r: vec4<f32>, number: u32, t: f32) -> Bug {
    let lasts = mix(9.0, 17.0, r.x);
    let turn = t / lasts + r.y;
    let age = fract(turn);
    let q = random4(pcg(number * 31u + 7u) ^ pcg(u32(i32(floor(turn)))));
    let way = life.wind_clock.xyz;
    let side = vec3<f32>(-way.z, 0.0, way.x);
    let far = (age - 0.5) * lasts * mix(0.35, 0.95, q.x);
    let w = wander(t * 0.8, q);
    var at = way * far + side * (w.x * 0.8 + (q.y - 0.5) * 3.0);
    let high = mix(0.75, 3.2, q.z * q.z) + 0.30 * w.y + 0.5 * sin(age * TAU * 0.5) * q.w;
    at.y = max(slope(up, at.xz), -1.5) + max(high, 0.12);
    // Seeds fly in shreds. Between two gusts only a few are in the air.
    let wave = sin((dot(home, way) - t * 1.4) * TAU / (2.0 * life.hour.w) + 0.9 * sin(dot(home, side) * 0.13));
    let gives = smoothstep(0.0, 0.25, 0.30 + 0.70 * smoothstep(-0.3, 0.9, wave) - q.w);
    return Bug(home + at, gives * smoothstep(0.0, 0.12, age) * smoothstep(1.0, 0.85, age) * mix(0.15, 1.0, life.hour.x));
}

fn midge_at(home: vec3<f32>, r: vec4<f32>, part: u32, number: u32, t: f32) -> Bug {
    let q = random4(number * 977u + part * 13u);
    let s = random4(number * 311u + part * 7u + 5u);
    // The swarm hangs in one place and sways. Each midge circles in it.
    let sway = wander(t * 0.35, r) * vec3<f32>(0.5, 0.18, 0.5);
    let fast = mix(1.6, 3.4, q.x) * t + q.y * TAU;
    let round = vec3<f32>(sin(fast) + 0.4 * sin(fast * 2.7 + s.x * 9.0), 0.9 * sin(fast * 1.31 + s.y * 9.0) + 0.35 * sin(fast * 3.1), cos(fast * 0.93 + s.z * 9.0));
    let wide = mix(0.16, 0.50, s.w) * mix(0.7, 1.3, r.w);
    let high = mix(1.1, 2.3, r.x);
    return Bug(home + vec3<f32>(0.0, high, 0.0) + sway + round * vec3<f32>(wide, wide * 1.15, wide), life.hour.x * mix(0.35, 1.0, life.hour.z));
}

fn butterfly_at(home: vec3<f32>, up: vec3<f32>, r: vec4<f32>, t: f32) -> Bug {
    let w = wander(t * 0.55, r);
    let v = wander(t * 1.9, r.wzyx);
    var at = vec3<f32>(w.x * 3.4 + v.x * 0.45, 0.0, w.z * 3.4 + v.z * 0.45);
    at.y = slope(up, at.xz) + mix(1.05, 1.75, r.y) + 0.35 * w.y + 0.16 * v.y;
    return Bug(home + at, step(0.5, life.hour.x) * smoothstep(0.5, 0.8, life.hour.x));
}

fn glower_at(home: vec3<f32>, up: vec3<f32>, r: vec4<f32>, t: f32) -> Bug {
    let w = wander(t * 0.33, r);
    let v = wander(t * 0.9, r.zwxy);
    var at = vec3<f32>(w.x * 2.2 + v.x * 0.4, 0.0, w.z * 2.2 + v.z * 0.4);
    at.y = slope(up, at.xz) + mix(0.95, 2.5, r.y * r.y) + 0.30 * w.y + 0.12 * v.y;
    // It lights up slowly, holds its light and lets it go.
    let lasts = mix(4.0, 9.0, r.z);
    let turn = fract(t / lasts + r.w);
    let lit = smoothstep(0.0, 0.14, turn) * (1.0 - smoothstep(0.34, 0.66, turn));
    return Bug(home + at, life.hour.y * lit);
}

// Dead leaves blow through the air, sink, and are caught by the next gust.
fn leaf_at(home: vec3<f32>, up: vec3<f32>, r: vec4<f32>, number: u32, t: f32) -> Bug {
    let lasts = mix(5.0, 9.0, r.x);
    let turn = t / lasts + r.y;
    let age = fract(turn);
    let q = random4(pcg(number * 43u + 11u) ^ pcg(u32(i32(floor(turn)))));
    let way = life.wind_clock.xyz;
    let side = vec3<f32>(-way.z, 0.0, way.x);
    let w = wander(t * 1.3, q);
    var at = way * ((age - 0.5) * lasts * mix(0.8, 1.7, q.x)) + side * (w.x * 0.7 + (q.y - 0.5) * 3.0);
    let from_m = mix(0.8, 8.5, q.z);
    let high = from_m * (1.0 - 0.75 * age) + 0.35 * w.y + 0.9 * sin(age * TAU * 0.5) * q.w;
    at.y = max(slope(up, at.xz), -1.5) + max(high, 0.10);
    return Bug(home + at, life.mood.x * smoothstep(0.0, 0.10, age) * smoothstep(1.0, 0.88, age));
}

// A flock circles high over the plain. Its birds keep their places in a loose
// crowd that stretches and closes up again.
fn bird_at(home: vec3<f32>, r: vec4<f32>, part: u32, number: u32, t: f32) -> Bug {
    let q = random4(number * 613u + part * 29u);
    let late = t - (q.x - 0.5) * 2.2;
    let round = late * mix(0.055, 0.085, r.x) * select(-1.0, 1.0, r.y > 0.5) + r.z * TAU;
    let wide = mix(55.0, 95.0, r.w) * (1.0 + 0.25 * sin(late * 0.037 + r.x * TAU));
    var at = vec3<f32>(cos(round), 0.0, sin(round) * mix(0.55, 0.9, r.y)) * wide;
    at.y = 5.0 * sin(late * 0.11 + r.z * TAU);
    let loose = 1.0 + 0.45 * sin(t * 0.21 + r.y * TAU);
    at += (q.yzw - 0.5) * vec3<f32>(13.0, 4.5, 13.0) * loose + wander(t * 0.8, q) * vec3<f32>(0.7, 0.4, 0.7);
    return Bug(home + at, life.hour.x);
}

@vertex
fn vertex(
    @builtin(instance_index) instance: u32,
    @location(0) place: vec3<f32>,
    @location(1) up: vec3<f32>,
    @location(2) corner: vec2<f32>,
    @location(3) which: vec2<f32>,
) -> Varyings {
    var out: Varyings;
    out.position = vec4<f32>(2.0, 2.0, 2.0, 1.0);
    let code = u32(which.x + 0.5);
    let kind = code / 1000u;
    let part = code % 1000u;
    let number = u32(which.y + 0.5);
    let r = random4(number * 92821u + kind * 131u + 17u);
    let t = life.wind_clock.w;
    let home = mesh_position_local_to_world(get_world_from_local(instance), vec4<f32>(place, 1.0)).xyz;
    var fades = select(select(FADE_SEED, FADE_MIDGE, kind == MIDGE), select(FADE_WING, FADE_GLOW, kind == GLOW), kind >= WING);
    if kind == BIRD {
        fades = FADE_BIRD;
    }
    if distance(home, view.world_position) > fades.y + 9.0 {
        return out;
    }
    var bug: Bug;
    var next: vec3<f32>;
    switch kind {
        case SEED: { bug = seed_at(home, up, r, number, t); }
        case MIDGE: { bug = midge_at(home, r, part, number, t); }
        case BIRD: {
            bug = bird_at(home, r, part / 2u, number, t);
            next = bird_at(home, r, part / 2u, number, t + 0.05).at;
        }
        case WING: {
            bug = butterfly_at(home, up, r, t);
            next = butterfly_at(home, up, r, t + 0.05).at;
        }
        case LEAF: { bug = leaf_at(home, up, r, number, t); }
        default: { bug = glower_at(home, up, r, t); }
    }
    let to_eye = view.world_position - bug.at;
    let far = max(length(to_eye), 0.05);
    let eye = to_eye / far;
    var opacity = bug.there * (1.0 - smoothstep(fades.x, fades.y, far)) * smoothstep(0.25, 0.9, far);
    if opacity < 0.004 {
        return out;
    }
    let pixel = 2.0 * far / (view.clip_from_view[1][1] * view.viewport.w);
    let right = normalize(cross(vec3<f32>(0.0, 1.0, 0.0), eye) + vec3<f32>(1e-5, 0.0, 0.0));
    let above = cross(eye, right);
    let cos1 = dot(-eye, life.way1.xyz);
    let sun1 = life.sun1.rgb * step(0.5, life.way1.w);
    let sun2 = life.sun2.rgb * step(0.5, life.way2.w);
    let plain = (sun1 * 0.55 + sun2 * 0.5 + life.soft.rgb);
    var world: vec3<f32>;
    var colour: vec3<f32>;
    if kind == BIRD {
        let q = random4(number * 131u + part / 2u);
        let ahead = normalize(next - bug.at + vec3<f32>(1e-5, 0.0, 0.0));
        let out_way = normalize(cross(ahead, vec3<f32>(0.0, 1.0, 0.0)));
        let glide = smoothstep(0.1, 0.6, sin(t * mix(0.5, 0.9, q.x) + q.y * TAU));
        let lift = mix(0.15 + 0.75 * sin(t * mix(15.0, 20.0, q.z) + q.w * TAU), 0.18, glide);
        let mine = select(-1.0, 1.0, part % 2u == 1u);
        let wing = out_way * (mine * cos(lift)) + vec3<f32>(0.0, 1.0, 0.0) * sin(lift);
        // The body is never thinner than about a pixel.
        let size = max(BIRD_M * mix(0.85, 1.15, q.z), 1.6 * pixel);
        world = bug.at + wing * ((corner.x * 0.5 + 0.5) * size) + ahead * (corner.y * size * 0.42);
        colour = vec3<f32>(0.075, 0.066, 0.058) * (sun1 * 0.4 + life.soft.rgb * 0.8);
    } else if kind == WING {
        // Two wings on one body. They beat fast, and rest open for a moment while it glides.
        let ahead = normalize(vec3<f32>(next.x - bug.at.x, 0.35 * (next.y - bug.at.y), next.z - bug.at.z) + vec3<f32>(1e-5, 0.0, 0.0));
        let out_way = normalize(cross(ahead, vec3<f32>(0.0, 1.0, 0.0)));
        let glide = smoothstep(0.35, 0.8, sin(t * mix(0.8, 1.5, r.x) + r.z * TAU));
        let beat = sin(t * mix(46.0, 62.0, r.w) + r.y * TAU);
        let lift = mix(0.35 + 0.95 * beat, 0.35, glide);
        let mine = select(-1.0, 1.0, part == 1u);
        let wing = out_way * (mine * cos(lift)) + vec3<f32>(0.0, 1.0, 0.0) * sin(lift);
        let size = WING_M * mix(0.75, 1.25, r.x);
        world = bug.at + wing * ((corner.x * 0.5 + 0.5) * size) + ahead * (corner.y * size * 0.62);
        let n = normalize(cross(wing, ahead));
        let through = 0.35 * max(-dot(n, eye) * sign(dot(n, life.way1.xyz)), 0.0);
        let own = mix(life.wing1.rgb, life.wing2.rgb, step(0.62, r.z)) * mix(0.75, 1.1, r.w);
        // One that comes close to the eye fades, as a plant there does.
        opacity *= smoothstep(0.5, 1.1, distance(bug.at, view.world_position));
        // Nothing here tells sun from shade, so the light lies between the two.
        colour = own * (sun1 * (abs(dot(n, life.way1.xyz)) * 0.10 + 0.2 * through) + sun2 * 0.1 + life.soft.rgb * 0.25);
    } else if kind == LEAF {
        // It tumbles about an axis that turns slowly itself.
        let turning = t * mix(1.6, 4.2, r.z) + r.w * TAU;
        let slow = t * mix(0.4, 0.9, r.x) + r.y * TAU;
        let axis = normalize(vec3<f32>(cos(slow), 0.45 * sin(slow * 1.7), sin(slow)));
        let flat_way = normalize(cross(axis, vec3<f32>(0.0, 1.0, 0.0)));
        let across = flat_way * cos(turning) + cross(flat_way, axis) * sin(turning);
        let size = max(LEAF_M * mix(0.6, 1.3, r.y), 0.8 * pixel);
        world = bug.at + axis * (corner.y * size) + across * (corner.x * size * 0.42);
        // One that comes close to the eye fades, as a plant there does.
        opacity *= smoothstep(0.5, 1.1, far);
        // The sun shines through a thin leaf.
        let n = normalize(cross(axis, across));
        let through = abs(dot(n, life.way1.xyz)) * smoothstep(0.2, 0.95, cos1);
        colour = life.leaf.rgb * mix(0.6, 1.3, r.z) * (sun1 * (0.12 + 0.5 * through) + life.soft.rgb * 0.7);
    } else {
        var half_size = SEED_M * mix(0.7, 1.35, r.z);
        if kind == MIDGE {
            half_size = MIDGE_M;
        } else if kind == GLOW {
            half_size = HALO_M * mix(0.7, 1.2, r.x);
        }
        // A glow keeps its share of a picture higher than 900 pixels.
        let glow_px = GLOW_PX * max(view.viewport.w / 900.0, 1.0);
        let drawn = max(half_size, 0.5 * select(LEAST_PX, glow_px, kind == GLOW) * pixel);
        opacity *= clamp(pow(half_size / drawn, select(1.5, 0.6, kind == GLOW)), 0.0, 1.0);
        world = bug.at + (right * corner.x + above * corner.y) * drawn;
        if kind == SEED {
            // The hairs of a seed scatter light onward, so it shines before the sun.
            let shine = min(phase(cos1, 0.72) * 0.22, 3.2);
            colour = life.seed.rgb * (plain * 0.75 + sun1 * shine);
            opacity *= 0.75;
        } else if kind == MIDGE {
            let shine = min(phase(cos1, 0.6) * 0.30, 2.6);
            colour = life.midge.rgb * plain + sun1 * vec3<f32>(0.32, 0.27, 0.19) * shine;
            opacity *= 0.85;
        } else {
            colour = life.glow.rgb * life.glow.w;
        }
    }
    out.corner = corner;
    out.light = vec4<f32>(colour, opacity);
    out.kind = kind;
    out.own = r.y;
    out.position = position_world_to_clip(world);
    return out;
}

// The outline of a wing. The body lies at x = -1, and y = 1 is ahead.
fn wing_shape(p: vec2<f32>) -> vec2<f32> {
    let x = p.x * 0.5 + 0.5;
    let fore = 1.0 - length((vec2<f32>(x, p.y) - vec2<f32>(0.50, 0.42)) * vec2<f32>(1.0, 1.75) / 0.55 * mat2x2<f32>(0.90, 0.44, -0.44, 0.90));
    let hind = 1.0 - length((vec2<f32>(x, p.y) - vec2<f32>(0.36, -0.42)) / vec2<f32>(0.40, 0.46));
    let body = min(0.075 - x, 0.5 - abs(p.y - 0.05)) * 6.0;
    return vec2<f32>(max(max(fore, hind), body), x);
}

@fragment
fn fragment(in: Varyings) -> @location(0) vec4<f32> {
    let far = length(in.corner);
    var colour = in.light.rgb;
    var cover = in.light.a;
    var hides = 1.0;
    if in.kind == WING {
        let shape = wing_shape(in.corner);
        let soft = max(fwidth(shape.x), 0.02);
        cover *= smoothstep(0.0, soft, shape.x);
        // A broad dark rim with pale dots, veins that fan out from the body,
        // a few spots, and dust that is paler toward the body.
        let reach = shape.y;
        let turn = atan2(in.corner.y - 0.02, reach + 0.03);
        let vein = smoothstep(0.90, 0.99, abs(cos(turn * 7.0))) * smoothstep(0.10, 0.30, reach);
        let rim = 1.0 - smoothstep(0.10, 0.20 + 0.05 * cos(turn * 14.0), shape.x);
        let dots = (1.0 - smoothstep(0.02, 0.05, abs(shape.x - 0.075))) * smoothstep(0.55, 0.9, cos(turn * 14.0));
        let spot = 1.0 - smoothstep(0.06, 0.10, distance(in.corner, vec2<f32>(0.18, 0.42)));
        let eye = 1.0 - smoothstep(0.05, 0.09, distance(in.corner, vec2<f32>(-0.05, -0.50)));
        let pattern = vec3<f32>(1.0) - (vec3<f32>(1.0) - vec3<f32>(0.10, 0.075, 0.06)) * saturate(rim * (1.0 - 0.85 * dots) + 0.45 * vein + 0.75 * spot * step(0.4, in.own) + 0.7 * eye);
        let base = mix(0.72, 1.0, smoothstep(0.05, 0.45, reach));
        let body = smoothstep(0.03, 0.09, reach);
        colour *= mix(vec3<f32>(0.16, 0.12, 0.09), pattern * base, body);
    } else if in.kind == BIRD {
        // A long bent wing with a sharp tip, and a slim body.
        let x = in.corner.x * 0.5 + 0.5;
        let bend = 0.55 * sin(x * 2.4) - 0.55 * x * x;
        let wing = mix(0.40, 0.05, x) - abs(in.corner.y - bend + 0.10);
        let body = min(0.10 - x, 0.85 - abs(in.corner.y));
        let shape = max(wing, body * 2.0);
        cover *= smoothstep(0.0, max(fwidth(shape), 0.03), shape);
    } else if in.kind == LEAF {
        // A narrow leaf with a point at each end and a pale middle vein.
        let shape = (1.0 - in.corner.y * in.corner.y) * (0.95 - 0.25 * in.corner.y) - abs(in.corner.x);
        cover *= smoothstep(0.0, max(fwidth(shape), 0.04), shape);
        colour *= 1.0 + 0.5 * smoothstep(0.12, 0.03, abs(in.corner.x));
    } else if in.kind == SEED {
        // A bright core and thin hairs around it.
        let turn = atan2(in.corner.y, in.corner.x);
        let hairs = 0.55 + 0.45 * cos(turn * 9.0 + in.own * 20.0);
        cover *= saturate(exp(-far * far * 14.0) + 0.42 * hairs * smoothstep(1.0, 0.55, far) * smoothstep(0.10, 0.45, far));
        hides = 0.6;
    } else if in.kind == MIDGE {
        cover *= smoothstep(1.0, 0.4, far);
    } else {
        let core = exp(-far * far * 90.0) * 4.5;
        let halo = exp(-far * far * 8.0) * 0.22 * smoothstep(1.0, 0.7, far);
        colour = mix(colour, vec3<f32>(max(colour.r, max(colour.g, colour.b))), saturate(core * 0.12)) * (core + halo);
        hides = 0.0;
    }
    if cover < 0.002 {
        discard;
    }
    if life.soft.w < 0.5 {
        colour = encode_22(min(colour, vec3<f32>(1.0)));
    }
    return vec4<f32>(colour * cover, cover * hides);
}
