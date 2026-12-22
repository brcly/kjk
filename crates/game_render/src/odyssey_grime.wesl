// Grime over a whole room (`material_maps::Grime`): dust on the floor, thick
// at the walls and in the corners and worn away where people walk, dark dirt
// at the feet of the walls, and dirt run down the walls under a ledge. A
// top-down map over the room says where each one lies. The noise here only
// breaks its edges up. The ray-traced lighting's surface colours take the
// same grime without the noise (`Grime::tint`).
import kjk::odyssey_bindings::{base_sampler};
@if(MATERIAL_MAPS) import kjk::odyssey_bindings::{grime_texture, maps};

@if(MATERIAL_MAPS) {
// What the grime makes of a surface: its colour, as stored, and how much of
// the way to a matte, rough surface it goes, from 0 to 1.
struct Grime {
    colour: vec3<f32>,
    rough: f32,
}

// How far up, in metres, the grime at a wall's foot reaches at most
// (`material_maps::GRIME_FOOT`).
const GRIME_FOOT: f32 = 0.16;
// How far below its ledge, in metres, a streak of dirt fades out
// (`material_maps::GRIME_RUN`).
const GRIME_RUN: f32 = 0.9;
// The ledge's height above the floor at an alpha of 1
// (`material_maps::GRIME_LEDGE_SCALE`).
const GRIME_LEDGE_SCALE: f32 = 4.0;

fn grime_hash(i: vec2<i32>) -> f32 {
    var x = u32(i.x + 32768) * 1973u + u32(i.y + 32768) * 9277u;
    x = (x ^ (x >> 15u)) * 2246822519u;
    x = (x ^ (x >> 13u)) * 3266489917u;
    x = x ^ (x >> 16u);
    return f32(x & 65535u) / 65535.0;
}

// Value noise from 0 to 1.
fn grime_noise(p: vec2<f32>) -> f32 {
    let i_f = floor(p);
    let i = vec2<i32>(i_f);
    let f = p - i_f;
    let u = f * f * (vec2<f32>(3.0) - 2.0 * f);
    let a = grime_hash(i);
    let b = grime_hash(i + vec2<i32>(1, 0));
    let c = grime_hash(i + vec2<i32>(0, 1));
    let d = grime_hash(i + vec2<i32>(1, 1));
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

// Three octaves of `grime_noise`, from 0 to 1 and 0.5 on average.
fn grime_fbm(p_in: vec2<f32>) -> f32 {
    let rot = mat2x2<f32>(0.80, -0.60, 0.60, 0.80);
    var p = p_in;
    var sum = grime_noise(p) * 0.57;
    p = rot * p * 2.07 + vec2<f32>(11.3, 5.7);
    sum += grime_noise(p) * 0.29;
    p = rot * p * 2.13 + vec2<f32>(4.1, 17.9);
    sum += grime_noise(p) * 0.14;
    return sum;
}

// How much dust (x) and how much dark grime (y) cover a surface `height`
// metres above the floor whose normal's Z is `up`, where the map reads `t`,
// and in z how much rougher they make it. `edge`, `streak` and `reach_noise`
// are noises, whose means are `material_maps::GRIME_MEAN_NOISE`. `edge`
// breaks up the dust and the grime's top edge.
// `streak` is how dark a run of dirt is there, and `reach_noise` how far
// down it reaches. `material_maps::grime_amount` works it the same way.
fn grime_amount(t: vec4<f32>, height: f32, up: f32, edge: f32, streak: f32, reach_noise: f32) -> vec3<f32> {
    // Dust settles on the floor alone, not on a bench or a mattress.
    let floor = smoothstep(0.75, 0.92, up) * (1.0 - smoothstep(0.02, 0.05, height));
    let dust = clamp(t.x * floor * (0.8 + 0.9 * (edge - 0.5)), 0.0, 1.0);
    // The feet of the walls, where the mop never reached.
    let wall = 1.0 - smoothstep(0.35, 0.65, abs(up));
    let reach = GRIME_FOOT * (0.6 + 0.8 * edge);
    let foot = t.y * wall * (1.0 - smoothstep(0.0, reach, height));
    // Dirt run down from a ledge, densest just under it.
    let below = t.w * GRIME_LEDGE_SCALE - height;
    var run = 0.0;
    if below > 0.0 && t.z > 0.0 {
        let reach = GRIME_RUN * (0.4 + 1.2 * reach_noise);
        run = t.z * wall * (1.0 - smoothstep(0.0, reach, below)) * smoothstep(0.0, 0.03, below);
    }
    let dark = clamp(foot * 0.85 + run * 0.7 * streak, 0.0, 1.0);
    return vec3<f32>(dust, dark, min(dust * 0.8 + dark * 0.5, 1.0));
}

// The grime on a surface of colour `albedo` (as stored) at `world` (Bevy's
// space, Y up) whose geometric normal is `n`.
fn grime_at(world: vec3<f32>, n: vec3<f32>, albedo: vec3<f32>) -> Grime {
    var out = Grime(albedo, 0.0);
    if maps.grime_frame.z <= 0.0 {
        return out;
    }
    // The map lies in the module's metres, Z up.
    let p = vec3<f32>(world.x, -world.z, world.y);
    let uv = (p.xy - maps.grime_frame.xy) * maps.grime_frame.zw;
    if any(uv < vec2<f32>(0.0)) || any(uv > vec2<f32>(1.0)) {
        return out;
    }
    let half = vec2<f32>(0.5) / vec2<f32>(textureDimensions(grime_texture));
    let t = textureSampleLevel(grime_texture, base_sampler, clamp(uv, half, vec2<f32>(1.0) - half), 0.0);
    if max(max(t.x, t.y), t.z) < 0.002 {
        return out;
    }
    let height = p.z - maps.grime_dust.w;
    // On the floor the dust gathers in patches of about 30 cm, with grain
    // of about 3 cm. On a wall the grime's top edge rises and falls over
    // about 40 cm, and the runs of dirt are narrow lines down the wall.
    var edge = 0.7 * grime_fbm(p.xy * 3.3) + 0.3 * grime_noise(p.xy * 31.0);
    var streak = 0.5;
    var run_length = 0.5;
    if abs(n.y) < 0.65 {
        let across_raw = vec2<f32>(-n.z, n.x);
        let across = select(vec2<f32>(1.0, 0.0), normalize(across_raw), dot(across_raw, across_raw) > 1e-6);
        let h = dot(world.xz, across);
        edge = grime_fbm(vec2<f32>(h * 2.5, 3.7));
        // The runs come in clumps about 80 cm apart, where the housing
        // above leaks most. Each run is a thin line a few centimetres wide
        // that wanders a little, and each stops at its own length.
        let wobble = (grime_noise(vec2<f32>(h * 1.3, world.y * 0.9)) - 0.5) * 0.25;
        let clump = smoothstep(0.38, 0.70, grime_fbm(vec2<f32>(h * 1.25, 7.1)));
        let lines = smoothstep(0.48, 0.72, grime_fbm(vec2<f32>((h + wobble) * 14.0, world.y * 0.5)));
        streak = clump * lines * 2.6;
        run_length = grime_noise(vec2<f32>((h + wobble) * 14.0, 2.9));
    }
    let amount = grime_amount(t, height, n.y, edge, streak, run_length) * maps.grime_soot.w;
    let dusted = mix(albedo, maps.grime_dust.rgb, amount.x);
    out.colour = mix(dusted, maps.grime_soot.rgb, amount.y);
    out.rough = amount.z;
    return out;
}
}
