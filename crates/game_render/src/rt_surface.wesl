// Ray hit attributes packed by ray_structures. GI and the off-screen
// reflection pass share the same room geometry, with different bind layouts.
const RAY_ROOM: u32 = 0x40000u;
const NO_ROOM: u32 = 255u;

struct RayTri {
    w0: u32,
    w1: u32,
    w2: u32,
}

@if(RAY_QUERIES) @group(0) @binding(11) var<storage, read> ray_geoms: array<vec2<u32>>;
@if(RAY_QUERIES) @group(0) @binding(12) var<storage, read> ray_tris: array<RayTri>;
@if(!RAY_QUERIES) @group(0) @binding(5) var<storage, read> ray_geoms: array<vec2<u32>>;
@if(!RAY_QUERIES) @group(0) @binding(6) var<storage, read> ray_tris: array<RayTri>;

fn decode_22(c: vec3<f32>) -> vec3<f32> {
    return pow(max(c, vec3<f32>(0.0)), vec3<f32>(2.2));
}

fn unpack_rgb9e5(v: u32) -> vec3<f32> {
    if v == 0u {
        return vec3<f32>(0.0);
    }
    let exp_i = i32((v >> 27u) & 31u) - 24;
    let scale = exp2(f32(exp_i));
    return vec3<f32>(
        f32(v & 511u),
        f32((v >> 9u) & 511u),
        f32((v >> 18u) & 511u),
    ) * scale;
}

fn oct_decode_n(packed: u32) -> vec3<f32> {
    let e = unpack2x16snorm(packed);
    var v = vec3<f32>(e.x, e.y, 1.0 - abs(e.x) - abs(e.y));
    if v.z < 0.0 {
        let sx = select(-1.0, 1.0, v.x >= 0.0);
        let sy = select(-1.0, 1.0, v.y >= 0.0);
        let vx = (1.0 - abs(v.y)) * sx;
        let vy = (1.0 - abs(v.x)) * sy;
        v.x = vx;
        v.y = vy;
    }
    return select(vec3<f32>(0.0, 1.0, 0.0), normalize(v), dot(v, v) > 1e-8);
}

struct HitSurface {
    albedo: vec3<f32>,
    emissive: vec3<f32>,
    normal: vec3<f32>,
    room: u32,
    has_emissive: bool,
    has_normal: bool,
}

fn lookup_hit_surface(custom_data: u32, geom_idx: u32, prim_idx: u32, ray_dir: vec3<f32>) -> HitSurface {
    let fallback_raw = -ray_dir + vec3<f32>(0.0, 0.2, 0.0);
    let fallback_n = select(vec3<f32>(0.0, 1.0, 0.0), normalize(fallback_raw), dot(fallback_raw, fallback_raw) > 1e-8);
    if (custom_data & RAY_ROOM) == 0u {
        return HitSurface(vec3<f32>(0.42), vec3<f32>(0.0), fallback_n, NO_ROOM, false, false);
    }
    let n_geoms = arrayLength(&ray_geoms);
    let n_tris = arrayLength(&ray_tris);
    if n_geoms == 0u || n_tris == 0u {
        return HitSurface(vec3<f32>(0.42), vec3<f32>(0.0), fallback_n, NO_ROOM, false, false);
    }
    let geom_slot = (custom_data & 0xffffu) + geom_idx;
    if geom_slot >= n_geoms {
        return HitSurface(vec3<f32>(0.42), vec3<f32>(0.0), fallback_n, NO_ROOM, false, false);
    }
    let gm = ray_geoms[min(geom_slot, n_geoms - 1u)];
    let room = gm.y & 0xffu;
    let tri_count = gm.y >> 8u;
    if prim_idx >= tri_count || gm.x >= n_tris || prim_idx >= n_tris - gm.x {
        return HitSurface(vec3<f32>(0.42), vec3<f32>(0.0), fallback_n, room, false, false);
    }
    let tri_idx = gm.x + prim_idx;
    let tri = ray_tris[min(tri_idx, n_tris - 1u)];
    let srgb = vec3<f32>(
        f32(tri.w0 & 0xffu),
        f32((tri.w0 >> 8u) & 0xffu),
        f32((tri.w0 >> 16u) & 0xffu),
    ) / 255.0;
    let albedo = decode_22(srgb);
    let has_emissive = ((tri.w0 >> 24u) & 1u) != 0u;
    let emissive = select(vec3<f32>(0.0), unpack_rgb9e5(tri.w1), has_emissive);
    var wn = oct_decode_n(tri.w2);
    if dot(wn, -ray_dir) < 0.0 {
        wn = -wn;
    }
    return HitSurface(albedo, emissive, wn, room, has_emissive, true);
}
