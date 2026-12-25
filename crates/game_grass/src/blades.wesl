// The remaster's grass (`blades.rs`): separate blades that grow from the
// original game's clumps. Every entity draws the same mesh. A vertex holds
// only its clump's place in the group, its blade's number and its height in
// the blade. The clump itself comes from the `clumps` buffer.
//
// The prepass moves the same blades the same way, so that anti-aliasing
// knows how far each blade swayed since the last frame.

import bevy_pbr::render::mesh_functions;
import bevy_pbr::render::mesh_view_bindings::view;
import bevy_pbr::render::view_transformations::position_world_to_clip;
@if(MOTION_VECTOR_PREPASS) import bevy_pbr::prepass::bindings::previous_view_uniforms;
@if(!PREPASS_PIPELINE) import kjk::lighting::fog;
@if(!PREPASS_PIPELINE) import kjk::tone::decode_22;

struct BladeParams {
    fog_color: vec4<f32>,
    fog_range: vec4<f32>,
    // The way towards the low sun, and 1 while it shows. Then its colour.
    sun_way: vec4<f32>,
    sun_colour: vec4<f32>,
    // xy: the wind along the ground in Bevy's x and z. w: the flags.
    wind: vec4<f32>,
}

// The flags of `blades.rs`.
const FOGGED: u32 = 1u;
const LIGHTMAPPED: u32 = 2u;
const BAKED: u32 = 4u;
const LINEAR_LIGHTMAP: u32 = 8u;
const BAKED_GAIN: f32 = 2.0;
// The original's gold grass would turn orange under the low sun. These bring
// it back to gold, and `STRAW` makes it as pale as dry straw.
const STRAW: f32 = 0.30;
const GOLD_SHADE: vec3<f32> = vec3<f32>(1.20, 1.20, 1.14);
const GOLD_SUN: vec3<f32> = vec3<f32>(0.92, 1.0, 0.95);
// A flower clump's first blades are its stalks. The next ones are petals,
// `PETALS` for each stalk.
const STALKS: u32 = 2u;
const PETALS: u32 = 6u;

// Clumps in a group, and the numbers a clump has for its blades.
const GROUP: u32 = 64u;
const BLADES: u32 = 256u;
// The kinds of clump, by the quarter of the original picture they came from.
const FLOWERS: u32 = 0u;
const RUSSET: u32 = 1u;
const GOLD: u32 = 2u;
const SHORT: u32 = 3u;
const HANGING: u32 = 4u;
const LEAVES: u32 = 5u;

struct Clump {
    // The foot in game space, and the clump's size.
    foot: vec4<f32>,
    // xy: the lightmap's coordinates. z, w: the sun at the foot and the tip.
    light: vec4<f32>,
    // The ground's normal in game space, and the kind.
    ground: vec4<f32>,
}

@group(constants::MATERIAL_BIND_GROUP) @binding(0) var<uniform> blades: BladeParams;
@group(constants::MATERIAL_BIND_GROUP) @binding(1) var lightmap_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(2) var lightmap_sampler: sampler;
@group(constants::MATERIAL_BIND_GROUP) @binding(3) var<storage, read> clumps: array<Clump>;
// The sway's clock: x now, y the frame before, z 1 for linear output.
@group(constants::MATERIAL_BIND_GROUP) @binding(4) var<storage, read> clock: vec4<f32>;

struct Vertex {
    @builtin(instance_index) instance_index: u32,
    // x: the clump in its group times `BLADES`, plus the blade. y: the height
    // from 0 to 1. z: the side of the blade, -1 or 1, and 0 at the tip.
    @location(0) position: vec3<f32>,
}

struct Varyings {
    @invariant @builtin(position) position: vec4<f32>,
    @location(0) world_position: vec3<f32>,
    @location(1) normal: vec3<f32>,
    @if(PREPASS_PIPELINE) @location(2) previous_world_position: vec3<f32>,
    // The colour in the area's own light, stored values.
    @if(!PREPASS_PIPELINE) @location(2) shaded: vec3<f32>,
    // The blade's own colour, linear, and the sun's share.
    @if(!PREPASS_PIPELINE) @location(3) blade: vec4<f32>,
    // The height in the blade.
    @if(!PREPASS_PIPELINE) @location(4) height: f32,
}

fn hash(seed: u32) -> u32 {
    var v = seed * 747796405u + 2891336453u;
    v = ((v >> ((v >> 28u) + 4u)) ^ v) * 277803737u;
    return (v >> 22u) ^ v;
}

fn random(seed: u32) -> f32 {
    return f32(hash(seed) >> 8u) / 16777216.0;
}

fn cell_seed(cell: vec2<i32>) -> u32 {
    return (bitcast<u32>(cell.x) * 73856093u) ^ (bitcast<u32>(cell.y) * 19349663u);
}

// Smooth noise over the ground from 0 to 1.
fn noise(at: vec2<f32>) -> f32 {
    let cell = floor(at);
    let f = fract(at);
    let u = f * f * (vec2<f32>(3.0) - 2.0 * f);
    let i = vec2<i32>(cell);
    let corner = vec4<f32>(
        random(cell_seed(i)),
        random(cell_seed(i + vec2<i32>(1, 0))),
        random(cell_seed(i + vec2<i32>(0, 1))),
        random(cell_seed(i + vec2<i32>(1, 1))),
    );
    return mix(mix(corner.x, corner.y, u.x), mix(corner.z, corner.w, u.x), u.y);
}

// How many blades a clump draws `far` metres from the camera. The levels of
// detail in `blades.rs` hold at least this many at their nearest.
fn wanted(far: f32) -> f32 {
    let near = mix(40.0, 14.0, saturate((far - 5.0) / 9.0));
    let middle = mix(near, 5.0, saturate((far - 14.0) / 28.0));
    return mix(middle, 2.2, saturate((far - 42.0) / 90.0));
}

// The same for a bunch of leaves.
fn wanted_leaves(far: f32) -> f32 {
    let near = mix(40.0, 14.0, saturate((far - 18.0) / 27.0));
    return mix(near, 5.0, saturate((far - 60.0) / 90.0));
}

// The wind's push at `at`, `seconds` into the clock. Broad gusts roll over
// the field, and each blade trembles a little of its own.
fn gust(at: vec2<f32>, seconds: f32, own: f32) -> vec2<f32> {
    let strength = length(blades.wind.xy);
    if strength < 1e-3 {
        return vec2<f32>(0.0);
    }
    let way = blades.wind.xy / strength;
    let across = vec2<f32>(-way.y, way.x);
    let along = vec2<f32>(dot(at, way), dot(at, across));
    let wave = noise(vec2<f32>(along.x * 0.085 - seconds * 0.42, along.y * 0.035 + seconds * 0.03));
    let ripple = noise(vec2<f32>(along.x * 0.36 - seconds * 1.15, along.y * 0.22));
    let tremble = sin(seconds * (2.3 + own * 1.9) + own * 40.0);
    let push = 0.10 + 0.62 * smoothstep(0.25, 0.85, wave) + 0.16 * ripple + 0.035 * tremble;
    return (way * push + across * (0.05 * tremble)) * min(strength, 1.6);
}

struct Blade {
    foot: vec3<f32>,
    // The middle of the curve that the blade follows, and its tip.
    bend: vec3<f32>,
    tip: vec3<f32>,
}

// The height along the curve, so that a flower stalk has points enough at
// its blossom.
fn step_of(t: f32, flower: bool) -> f32 {
    return select(t, 1.0 - (1.0 - t) * (1.0 - t), flower);
}

fn at_curve(blade: Blade, t: f32) -> vec3<f32> {
    let a = mix(blade.foot, blade.bend, t);
    let b = mix(blade.bend, blade.tip, t);
    return mix(a, b, t);
}

@vertex
fn vertex(vertex: Vertex) -> Varyings {
    var out: Varyings;
    let packed = u32(vertex.position.x + 0.5);
    let number = packed % BLADES;
    let slot = mesh_functions::get_tag(vertex.instance_index) * GROUP + packed / BLADES;
    let clump = clumps[min(slot, arrayLength(&clumps) - 1u)];
    let world_from_local = mesh_functions::get_world_from_local(vertex.instance_index);
    let middle = (world_from_local * vec4<f32>(clump.foot.xyz, 1.0)).xyz;
    let far = distance(middle, view.world_position);
    // A blade past the wanted number shrinks into the ground instead of
    // vanishing at once.
    let leafy = u32(clump.ground.w + 0.5) == LEAVES;
    let near = select(1.0 - smoothstep(135.0, 165.0, far), 1.0, leafy);
    let kept = saturate(select(wanted(far), wanted_leaves(far), leafy) - f32(number)) * near;
    if clump.foot.w <= 0.0 || kept <= 0.0 {
        out.position = vec4<f32>(0.0, 0.0, 0.0, 1.0);
        return out;
    }

    if leafy {
        return leaf_of(vertex, clump, slot, number, middle, far, kept, world_from_local);
    }
    let seed = slot * BLADES + number;
    let r = four(seed);
    let kind = u32(clump.ground.w + 0.5);
    let flower = kind == FLOWERS && number < STALKS;
    let petal = kind == FLOWERS && number >= STALKS && number < STALKS * (1u + PETALS);
    if petal {
        return petal_of(vertex, clump, slot, number, middle, far, kept, world_from_local);
    }

    let ground = normalize((world_from_local * vec4<f32>(clump.ground.xyz, 0.0)).xyz);
    let foot = middle + place_of(r, ground);

    // Its length. Broad patches grow a little taller than others.
    var tall = 0.40;
    if kind == GOLD { tall = 0.57; }
    if kind == RUSSET { tall = 0.52; }
    if kind == FLOWERS { tall = 0.42; }
    let patch_height = mix(0.72, 1.22, noise(middle.xz * 0.11));
    var tallness = tall * clump.foot.w * mix(0.55, 1.12, r.z) * patch_height;
    if flower { tallness = stalk_height(clump.foot.w, r.z); }
    tallness = tallness * mix(0.35, 1.0, kept);

    // It leans out of its clump, and the wind pushes it over.
    let lean = lean_of(r);
    let own = r.z;
    let hangs = kind == HANGING;
    if hangs { tallness = clump.foot.w * mix(0.25, 1.05, r.z * r.z) * mix(0.35, 1.0, kept); }
    let now = grown_blade(hangs, foot, tallness, ground, lean, gust(foot.xz, clock.x, own));

    let t = step_of(vertex.position.y, flower);
    let on = at_curve(now, t);
    let along = normalize(at_curve(now, min(t + 0.05, 1.0)) - at_curve(now, max(t - 0.05, 0.0)));
    // The blade turns part of the way to the camera, so that none is seen
    // only by its edge.
    let to_eye = normalize(view.world_position - on);
    let face = random(seed + 0x7f4a7c15u) * 6.2831853;
    let own_side = vec3<f32>(cos(face), 0.0, sin(face));
    var seen_side = cross(along, to_eye);
    seen_side = seen_side / max(length(seen_side), 1e-3);
    let turned = select(-own_side, own_side, dot(own_side, seen_side) >= 0.0);
    let side = normalize(mix(turned, seen_side, mix(0.45, 0.9, saturate(far / 30.0))));

    // Fewer blades are drawn far away, so each is wider there.
    let spread = 40.0 / max(wanted(far), 1.0);
    var wide = mix(0.0045, 0.0085, r.y) * mix(1.0, spread, 0.62);
    if kind == SHORT { wide = wide * 0.9; }
    wide = max(wide * (1.0 - pow(t, 1.7) * 0.92), far * 0.00042);
    // Where the petals are gone, the stalk's own tip stands for them.
    let bare = 1.0 - saturate((wanted(far) - f32(STALKS)) / f32(STALKS * PETALS));
    if flower {
        wide = max(0.0026 + 0.010 * bare * smoothstep(0.86, 0.95, t) * (1.0 - smoothstep(0.97, 1.0, t)),
            far * 0.00035);
    }
    let push = side * (vertex.position.z * wide * kept);
    out.world_position = on + push;
    out.position = position_world_to_clip(out.world_position);
    // Rounded across, so that light changes over the blade's width.
    let flat_normal = normalize(cross(side, along));
    let toward = select(-flat_normal, flat_normal, dot(flat_normal, to_eye) >= 0.0);
    out.normal = normalize(toward + side * (vertex.position.z * 0.55));
@if(PREPASS_PIPELINE) {
    let then = grown_blade(hangs, foot, tallness, ground, lean, gust(foot.xz, clock.y, own));
    out.previous_world_position = at_curve(then, t) + push;
} @else {
    var root = vec3<f32>(0.290, 0.192, 0.045);
    var tip = vec3<f32>(0.545, 0.430, 0.200);
    if kind == GOLD {
        root = vec3<f32>(0.400, 0.294, 0.070);
        tip = vec3<f32>(0.640, 0.520, 0.215);
    } else if hangs {
        root = vec3<f32>(0.270, 0.190, 0.070);
        tip = vec3<f32>(0.520, 0.395, 0.170);
    } else if kind == RUSSET {
        root = vec3<f32>(0.340, 0.200, 0.080);
        tip = vec3<f32>(0.500, 0.325, 0.135);
    } else if kind == FLOWERS {
        root = vec3<f32>(0.400, 0.250, 0.105);
        tip = vec3<f32>(0.600, 0.450, 0.230);
    }
    var colour = mix(root, tip, pow(t, 0.8));
    // Some blades are paler, and some patches of the field are drier.
    colour = colour * mix(0.78, 1.22, r.w) * mix(0.88, 1.12, noise(middle.xz * 0.06 + vec2<f32>(37.0)));
    if flower {
        colour = mix(colour, vec3<f32>(0.80, 0.60, 0.74), bare * smoothstep(0.88, 0.93, t));
    }
    colour = mix(colour, vec3<f32>(dot(colour, vec3<f32>(0.35, 0.55, 0.10))), select(STRAW, 0.0, flower && t > 0.88));
    out.shaded = colour * area_light(clump) * select(GOLD_SHADE, vec3<f32>(1.0), flower && t > 0.88);
    out.blade = vec4<f32>(decode_22(colour), mix(clump.light.z, clump.light.w, t));
    out.height = t;
}
    return out;
}

// A blade's foot from the middle of its clump, on the slope of the ground.
fn place_of(r: vec4<f32>, ground: vec3<f32>) -> vec3<f32> {
    let turn = r.x * 6.2831853;
    let reach = sqrt(r.y) * 0.46;
    let aside = vec2<f32>(cos(turn), sin(turn)) * reach;
    return vec3<f32>(aside.x, -dot(aside, ground.xz) / max(ground.y, 0.35) - 0.02, aside.y);
}

// How far a blade leans in still air.
fn lean_of(r: vec4<f32>) -> vec2<f32> {
    let turn = r.x * 6.2831853 + (r.w - 0.5) * 2.4;
    return vec2<f32>(cos(turn), sin(turn)) * mix(0.12, 0.62, r.w * r.w);
}

fn stalk_height(size: f32, own: f32) -> f32 {
    return size * mix(0.55, 0.80, own);
}

fn four(seed: u32) -> vec4<f32> {
    return vec4<f32>(random(seed), random(seed + 0x51ed270bu), random(seed + 0x2545f491u), random(seed + 0x9e3779b9u));
}

@if(!PREPASS_PIPELINE)
// The area's own light at the clump, stored values.
fn area_light(clump: Clump) -> vec3<f32> {
    let flags = u32(blades.wind.w);
    if (flags & LIGHTMAPPED) == 0u {
        return vec3<f32>(1.0);
    }
    let mapped = max(textureSampleLevel(lightmap_texture, lightmap_sampler, clump.light.xy, 0.0).rgb, vec3<f32>(0.0));
    if (flags & LINEAR_LIGHTMAP) != 0u {
        return pow(mapped, vec3<f32>(1.0 / 2.2));
    }
    return min(mapped * select(1.0, BAKED_GAIN, (flags & BAKED) != 0u), vec3<f32>(1.0));
}

// One petal of the closed bud on a stalk's tip. The petals stand round the
// stalk, swell in the middle and meet again at the top.
fn petal_of(
    vertex: Vertex,
    clump: Clump,
    slot: u32,
    number: u32,
    middle: vec3<f32>,
    far: f32,
    kept: f32,
    world_from_local: mat4x4<f32>,
) -> Varyings {
    var out: Varyings;
    let stalk = (number - STALKS) % STALKS;
    let place = (number - STALKS) / STALKS;
    let r = four(slot * BLADES + stalk);
    let own = four(slot * BLADES + number);
    let ground = normalize((world_from_local * vec4<f32>(clump.ground.xyz, 0.0)).xyz);
    let foot = middle + place_of(r, ground);
    let tallness = stalk_height(clump.foot.w, r.z);
    let now = blade_of(foot, tallness, lean_of(r) + gust(foot.xz, clock.x, r.z));

    let t = vertex.position.y;
    let up = normalize(now.tip - now.bend);
    let first = normalize(cross(up, vec3<f32>(0.31, 0.17, 0.93)));
    let second = cross(up, first);
    let turn = (f32(place) + own.x * 0.5) * 6.2831853 / f32(PETALS);
    let outward = first * cos(turn) + second * sin(turn);
    let across = second * cos(turn) - first * sin(turn);
    let long = mix(0.052, 0.074, own.y) * kept;
    let swell = 0.0035 + 0.0125 * sin(min(t * 1.25, 1.0) * 2.5) * mix(0.8, 1.25, own.z);
    let wide = 0.0105 * sin(clamp(t * 0.86 + 0.14, 0.0, 1.0) * 3.0) + 0.001;
    let shape = up * (long * t) + outward * (swell * kept) + across * (vertex.position.z * wide * kept);
    out.world_position = now.tip - up * 0.006 + shape;
    out.position = position_world_to_clip(out.world_position);
    out.normal = normalize(outward + across * (vertex.position.z * 0.5) + up * (t - 0.4) * 0.5);
@if(PREPASS_PIPELINE) {
    let then = blade_of(foot, tallness, lean_of(r) + gust(foot.xz, clock.y, r.z));
    out.previous_world_position = then.tip - up * 0.006 + shape;
} @else {
    // The original's pale lilac pink, deeper at the foot of the bud.
    let colour = mix(vec3<f32>(0.50, 0.33, 0.40), vec3<f32>(0.80, 0.62, 0.76), smoothstep(0.0, 0.55, t))
        * mix(0.82, 1.08, own.w) * (1.0 - 0.12 * abs(vertex.position.z));
    out.shaded = colour * area_light(clump);
    out.blade = vec4<f32>(decode_22(colour), clump.light.w);
    out.height = 0.55 + 0.45 * t;
}
    return out;
}

// One leaf of the bunch at a twig's end, or one of the twig's own tips.
fn leaf_of(
    vertex: Vertex,
    clump: Clump,
    slot: u32,
    number: u32,
    middle: vec3<f32>,
    far: f32,
    kept: f32,
    world_from_local: mat4x4<f32>,
) -> Varyings {
    var out: Varyings;
    let r = four(slot * BLADES + number);
    let q = four((slot * BLADES + number) ^ 0x5bd1e995u);
    let onward = normalize((world_from_local * vec4<f32>(clump.ground.xyz, 0.0)).xyz);
    let high = r.x * 2.0 - 1.0;
    let round_ = r.y * 6.2831853;
    let flat_ = sqrt(1.0 - high * high);
    let ball = vec3<f32>(flat_ * cos(round_), high, flat_ * sin(round_));
    let size = clump.foot.w;
    let t = vertex.position.y;
    let twig = number % 8u == 7u;
    let spread = pow(40.0 / wanted_leaves(far), 0.42);

    var start = middle + (ball * pow(r.z, 0.45) + onward * 0.25) * size;
    var axis = normalize(ball + onward * 0.5 + (q.xyz - vec3<f32>(0.5)) * 1.3);
    var long = mix(0.050, 0.092, r.w) * spread;
    var wide = long * 0.27 * sin(clamp(t * 0.90 + 0.07, 0.0, 1.0) * 3.1415927);
    if twig {
        start = middle - onward * 0.05;
        axis = normalize(ball * 0.8 + onward);
        long = size * mix(0.7, 1.1, r.w);
        wide = max(0.0032 * (1.0 - 0.7 * t), far * 0.0002);
    }
    long = long * mix(0.4, 1.0, kept);
    let to_eye = normalize(view.world_position - start);
    var side = normalize(cross(axis, normalize(q.wzy - vec3<f32>(0.5)) + vec3<f32>(0.01, 0.0, 0.02)));
    var seen = cross(axis, to_eye);
    seen = seen / max(length(seen), 1e-3);
    side = normalize(mix(select(-side, side, dot(side, seen) >= 0.0), seen, select(0.25, 0.9, twig)));
    let shape = axis * (long * t) + vec3<f32>(0.0, -0.28 * long * t * t, 0.0) + side * (vertex.position.z * wide * kept);
    // The whole bunch swings a little, and each leaf flutters.
    let swing = leaf_swing(middle, clock.x, r.w, t, size, twig);
    out.world_position = start + shape + swing;
    out.position = position_world_to_clip(out.world_position);
    let flat_normal = normalize(cross(side, axis));
    let toward = select(-flat_normal, flat_normal, dot(flat_normal, to_eye) >= 0.0);
    out.normal = normalize(toward + ball * 0.7 + side * (vertex.position.z * 0.3));
@if(PREPASS_PIPELINE) {
    out.previous_world_position = start + shape + leaf_swing(middle, clock.y, r.w, t, size, twig);
} @else {
    // The original's dark olive leaves with a few yellow ones between them.
    var colour = mix(vec3<f32>(0.200, 0.200, 0.085), vec3<f32>(0.340, 0.325, 0.125), q.x);
    colour = mix(colour, vec3<f32>(0.560, 0.480, 0.180), smoothstep(0.86, 0.97, q.y));
    if twig {
        colour = vec3<f32>(0.34, 0.25, 0.15);
    }
    out.shaded = colour * area_light(clump) * GOLD_SHADE;
    out.blade = vec4<f32>(decode_22(colour), clump.light.w);
    // The outer leaves shade the inner ones.
    out.height = mix(0.30, 0.95, pow(r.z, 0.45) * (0.75 + 0.25 * high));
}
    return out;
}

fn leaf_swing(middle: vec3<f32>, seconds: f32, own: f32, t: f32, size: f32, twig: bool) -> vec3<f32> {
    let wind = gust(middle.xz, seconds, 0.5);
    let flutter = sin(seconds * (5.0 + own * 4.0) + own * 50.0) * length(wind);
    let loose = select(0.6 + 0.4 * t, t, twig);
    return vec3<f32>(wind.x, -0.25 * length(wind), wind.y) * (0.16 * size * loose)
        + vec3<f32>(0.0, 0.010, 0.006) * (flutter * loose);
}

// A blade that stands, or one that falls over a cliff's lip.
fn grown_blade(hangs: bool, foot: vec3<f32>, tallness: f32, ground: vec3<f32>, lean: vec2<f32>, wind: vec2<f32>) -> Blade {
    if !hangs {
        return blade_of(foot, tallness, lean + wind);
    }
    let out_ = normalize(vec2<f32>(ground.x, ground.z) + vec2<f32>(1e-4, 0.0));
    let aside = vec2<f32>(-out_.y, out_.x) * dot(lean, vec2<f32>(-out_.y, out_.x));
    // The rock is behind it, so the wind only lifts it away from there.
    let lift = out_ * max(dot(wind, out_), -0.05) + (wind - out_ * dot(wind, out_)) * 0.5;
    var blade: Blade;
    blade.foot = foot + vec3<f32>(out_.x, 0.0, out_.y) * 0.03;
    let far = out_ * 0.34 + aside * 0.5;
    blade.bend = blade.foot + vec3<f32>(far.x, 0.06, far.y) * tallness;
    let tip = far * 0.92 + aside * 0.4 + lift * 0.45;
    blade.tip = blade.foot + vec3<f32>(tip.x, -0.94, tip.y) * tallness;
    return blade;
}

// A blade of length `tallness` whose tip hangs `lean` of its length aside.
fn blade_of(foot: vec3<f32>, tallness: f32, lean: vec2<f32>) -> Blade {
    let aside = lean * min(1.0, 0.92 / max(length(lean), 1e-4));
    let rise = sqrt(max(1.0 - dot(aside, aside), 0.05));
    var blade: Blade;
    blade.foot = foot;
    blade.bend = foot + vec3<f32>(aside.x * 0.18, rise * 0.72, aside.y * 0.18) * tallness;
    blade.tip = foot + vec3<f32>(aside.x, rise, aside.y) * tallness;
    return blade;
}

@if(PREPASS_PIPELINE) {
@if(PREPASS_FRAGMENT) {
struct Seen {
    @if(NORMAL_PREPASS) @location(0) normal: vec4<f32>,
    @if(MOTION_VECTOR_PREPASS) @location(1) motion_vector: vec2<f32>,
}

@fragment
fn fragment(in: Varyings) -> Seen {
    var out: Seen;
@if(NORMAL_PREPASS) {
    out.normal = vec4<f32>(normalize(in.normal) * 0.5 + vec3<f32>(0.5), 1.0);
}
@if(MOTION_VECTOR_PREPASS) {
    let now = view.unjittered_clip_from_world * vec4<f32>(in.world_position, 1.0);
    let then = previous_view_uniforms.unjittered_clip_from_world * vec4<f32>(in.previous_world_position, 1.0);
    out.motion_vector = (now.xy / now.w - then.xy / then.w) * vec2<f32>(0.5, -0.5);
}
    return out;
}
} @else {
@fragment
fn fragment(in: Varyings) {}
}
} @else {
@fragment
fn fragment(in: Varyings) -> @location(0) vec4<f32> {
    let normal = normalize(in.normal);
    let toward = normalize(in.world_position - view.world_position);
    let sun = blades.sun_way.xyz;
    // Neighbouring blades keep light from the roots.
    let depth = mix(0.22, 1.0, smoothstep(0.0, 0.85, in.height));
    let sky = mix(0.80, 1.15, saturate(normal.y * 0.5 + 0.5));
    var colour = decode_22(in.shaded) * (depth * sky);
    if blades.sun_way.w > 0.5 {
        let facing = dot(toward, sun);
        let front = 0.35 + 0.75 * max(dot(normal, sun), 0.0);
        // Light comes through a thin blade that stands before the sun.
        let through = (0.30 + 1.9 * pow(max(facing, 0.0), 4.0)) * max(dot(-normal, sun), 0.0)
            + 0.55 * pow(max(facing, 0.0), 8.0);
        let gleam = 0.10 * pow(max(dot(reflect(toward, normal), sun), 0.0), 18.0);
        colour = colour + blades.sun_colour.rgb * GOLD_SUN * (in.blade.a * depth)
            * (in.blade.rgb * (front + through * smoothstep(0.05, 0.8, in.height)) + vec3<f32>(gleam));
    }
    let linear_main = clock.z > 0.5;
    if !linear_main {
        colour = pow(max(colour, vec3<f32>(0.0)), vec3<f32>(1.0 / 2.2));
    }
    if (u32(blades.wind.w) & FOGGED) != 0u {
        colour = fog(colour, in.world_position, blades.fog_range,
            select(blades.fog_color.rgb, decode_22(blades.fog_color.rgb), linear_main));
    }
    return vec4<f32>(colour, 1.0);
}
}
