// Lighting and reflections for rooms with authored companion maps.
import bevy_pbr::render::mesh_view_bindings::{globals};
import kjk::odyssey_bindings::{lights};
import kjk::odyssey_helpers::{safe_normalize};
@if(MATERIAL_MAPS) import kjk::odyssey_bindings::{maps};
@if(HAS_AIR_GRID) import kjk::odyssey_bindings::{base_sampler, emissive_texture};

@if(MATERIAL_MAPS) {
// Exterior illumination enters through the closest pair of openings.
// The broad term represents bounce from the reveals, the narrow term
// projects the center bar and the sill, softening away from the hull.
fn window_light(point: vec3<f32>, n: vec3<f32>, eye: vec3<f32>,
                albedo: vec3<f32>, rough: f32, cavity: f32) -> vec3<f32> {
    let bank = lights.port_center;
    let p = vec3<f32>(point.x, -point.z, point.y) - bank.xyz;
    let along = p.y / max(bank.w, 1.0);
    let y = p.y - clamp(round(along), -1.0, 1.0) * bank.w;
    let x = max(0.0, p.x);
    let offset = abs(abs(y) - 0.86);
    let peaks = lights.port_energy.xyz;
    let red = vec3<f32>(1.0, 0.036, 0.065);
    let amber = vec3<f32>(1.0, 0.40, 0.115) * lights.port_energy.w;
    let soft = 0.12 + 0.11*x;
    let beam = (1.0 - smoothstep(0.60-soft, 0.72+soft, offset))
             * (1.0 - smoothstep(0.38-soft, 0.48+soft, abs(p.z+0.48*x)));
    // Interpolate across the ribs. Never flip the specular lobe at the
    // halfway point between two bays.
    let weights = max(vec3<f32>(0.0), vec3<f32>(1.0)-abs(vec3<f32>(along) + vec3<f32>(1.0,0.0,-1.0)));
    let spill = red*dot(peaks, weights) + amber*(1.26-0.37*clamp(along,-1.0,1.0));
    let l = safe_normalize(vec3<f32>(-x-0.38, -p.z, 0.72*sin(6.2831853*along)), n);
    let facing = max(dot(n,l),0.0);
    let h = safe_normalize(eye+l,n);
    let spread = max(0.21, rough*rough);
    let glint = pow(max(dot(n,h),0.0), 2.0/(spread*spread)) / spread;
    let fade = (1.0-smoothstep(6.0,10.0,x))/(1.0+0.07*x*x);
    let diffuse = albedo * (0.08+0.36*facing + beam*(0.12+1.28*facing));
    let specular = 0.038*glint*facing*(0.55+1.5*beam);
    let edge = 1.0-smoothstep(0.2,1.25,x);
    let scatter = (0.004+0.012*edge) + (0.026 + 0.014*edge)*beam;
    return maps.glow.z * fade * spill * (cavity*(diffuse+specular)+scatter);
}

// Integrate the diffuse cosine over the length of a straight strip. Its
// finite width bounds the response as a moving surface passes the lamp.
fn strip_response(d: vec3<f32>, n: vec3<f32>, eye: vec3<f32>, albedo: vec3<f32>,
                  rough: f32) -> vec3<f32> {
    let half_length = maps.strip_a.w;
    let width = maps.strip_b.w;
    let reach = maps.strip_light.w;
    let axis = maps.strip_axis.xyz;
    let along = dot(axis,d);
    let radial = d - along*axis;
    let ends = along + vec2<f32>(-half_length, half_length);
    let lateral = dot(radial,radial);
    let gap = max(abs(along) - half_length, 0.0);
    let falloff = max(0.0, 1.0 - (lateral + gap*gap)/(reach*reach));
    if falloff <= 0.0 {
        return vec3<f32>(0.0);
    }
    let r2 = lateral + width*width;
    let inv = inverseSqrt(ends*ends + vec2<f32>(r2));
    let arc = ends * inv;
    let diffuse = max(0.0, dot(radial,n)*(arc.y-arc.x)/r2 + dot(axis,n)*(inv.x-inv.y));
    // Stop a recessed horizontal lamp from lighting the deck behind it.
    let face = cross(vec3<f32>(0.0,1.0,0.0), axis);
    let emission = select(smoothstep(0.0, 2.0*width, -dot(face,d)), 1.0, axis.y > 0.5);

    // Reflect the view towards the closest point along the luminous span.
    let ray = reflect(-eye, n);
    let slope = dot(ray,axis);
    let t = dot(radial,ray)/max(1.0-slope*slope, 0.0001);
    let nearest = clamp(t*slope, ends.x, ends.y);
    let l = safe_normalize(radial + axis*nearest, n);
    let spread = max(rough*rough, 0.12) + width*inverseSqrt(r2);
    let glint = pow(max(dot(ray,l),0.0), 1.0/(spread*spread)) / spread;
    let response = albedo*maps.strip_axis.w + vec3<f32>(0.085*glint);
    return falloff*falloff*emission*diffuse*response;
}

fn strip_pair(point: vec3<f32>, n: vec3<f32>, eye: vec3<f32>, albedo: vec3<f32>,
              rough: f32, cavity: f32) -> vec3<f32> {
    let a = strip_response(maps.strip_a.xyz-point, n, eye, albedo, rough);
    let b = strip_response(maps.strip_b.xyz-point, n, eye, albedo, rough);
    return maps.strip_light.rgb * cavity * (a+b);
}

// A local lamp shared by the lens, nearby surfaces and any rigid panels.
// All materials sample the same clock, including after a live art switch.
fn practical_pulse(surface: vec3<f32>, point: vec3<f32>, n: vec3<f32>, eye: vec3<f32>,
                   albedo: vec3<f32>, rough: f32, cavity: f32, lens: bool) -> vec3<f32> {
    let origin = vec3<f32>(maps.pulse_origin.x, maps.pulse_origin.z, -maps.pulse_origin.y);
    let delta = origin - point;
    let d2 = dot(delta, delta);
    let radius = maps.pulse_origin.w;
    let wave = 0.5 - 0.5*cos(6.2831853 * globals.time / maps.pulse_light.w);
    let power = wave * wave;
    if lens {
        return surface * (0.26 + 1.08 * power);
    }
    if d2 >= radius * radius {
        return surface;
    }
    let l = delta * inverseSqrt(max(d2, 0.0001));
    let facing = max(dot(n, l), 0.0);
    let h = safe_normalize(eye + l, n);
    let spread = max(0.14, rough * rough);
    let gloss = pow(max(0.0, dot(n, h)), 2.0 / (spread * spread)) / spread;
    let cutoff = 1.0 - d2 / (radius * radius);
    let energy = maps.pulse_light.rgb * ((0.055 + power) * cutoff * cutoff / (d2 + 0.24));
    let response = albedo * (0.045 + facing) + vec3<f32>(0.095 * gloss * facing);
    return surface + energy * response * cavity;
}
}

@if(HAS_AIR_GRID) {
// The lightmap companion occupies the unused glow slot. Clamp to the
// centers of the outer texels so bilinear filtering stays in one slice.
fn air_slice(xy: vec2<f32>, layer: f32) -> vec3<f32> {
    let row = floor(layer / 6.0);
    let tile = vec2<f32>(layer - row * 6.0, row);
    let grid = vec2<f32>(64.0, 96.0);
    let uv = (tile * grid + clamp(xy * grid, vec2<f32>(0.5), grid - 0.5)) / 384.0;
    let light = textureSampleLevel(emissive_texture, base_sampler, uv, 0.0).rgb;
    return vec3<f32>(light.rg * light.rg, light.b);
}

fn air_at(pos: vec3<f32>) -> vec3<f32> {
    let z = clamp(pos.z * 24.0 - 0.5, 0.0, 23.0);
    let lower = floor(z);
    return mix(air_slice(pos.xy, lower), air_slice(pos.xy, min(lower + 1.0, 23.0)), fract(z));
}

// Integrate single scattering between the camera and the visible fragment.
// Clip against the room box so the effect stops at the doorway. Fixed
// midpoints avoid introducing noise or a dependence on temporal filtering.
fn room_air(surface: vec3<f32>, eye: vec3<f32>, point: vec3<f32>) -> vec3<f32> {
    let start = vec3<f32>(eye.x, -eye.z, eye.y);
    let end = vec3<f32>(point.x, -point.z, point.y);
    let ray = end - start;
    let lo = maps.air_min.xyz;
    let hi = maps.air_max.xyz;
    let inv = select(vec3<f32>(-1.0), vec3<f32>(1.0), ray >= vec3<f32>(0.0)) / max(abs(ray), vec3<f32>(1e-6));
    let a = (lo - start) * inv;
    let b = (hi - start) * inv;
    let first = max(min(a, b), vec3<f32>(0.0));
    let last = min(max(a, b), vec3<f32>(1.0));
    let enter = max(first.x, max(first.y, first.z));
    let leave = min(last.x, min(last.y, last.z));
    if leave <= enter {
        return surface;
    }
    let span = ray * (leave - enter);
    let extent = hi - lo;
    // Each midpoint fetches two bilinear slices. Keep optical depth tied
    // to physical distance when changing the quadrature resolution.
    const samples = 8;
    let step = span / (f32(samples) * extent);
    let origin = (start + enter * ray - lo) / extent;
    let optical_depth = maps.air_min.w * length(span) / f32(samples);
    var scatter = vec2<f32>(0.0);
    var weight = 1.0;
    for (var i = 0; i < samples; i++) {
        let pos = origin + (f32(i) + 0.5) * step;
        let voxel = air_at(pos);
        // Blue carries excess density. Older grids have zero throughout.
        let transmission = exp(-optical_depth * (1.0 + 3.0 * voxel.b));
        scatter += voxel.rg * (weight * (1.0 - transmission));
        weight *= transmission;
    }
    let light = scatter.x * vec3<f32>(0.54, 0.76, 1.0) + scatter.y * vec3<f32>(1.0, 0.56, 0.24);
    return surface * weight + light * maps.air_max.w;
}
}

@if(MATERIAL_MAPS)
fn probe_side_exit(p: vec2<f32>, ray: vec2<f32>) -> f32 {
    // Four optional planes through the rounded side of an extruded room.
    // Inactive pairs and rays parallel to a plane have no forward exit.
    let speed = maps.probe_side_x * ray.x + maps.probe_side_z * ray.y;
    let margin = vec4<f32>(1.0) - maps.probe_side_x * p.x - maps.probe_side_z * p.y;
    let eps = vec4<f32>(1e-6);
    let t = select(vec4<f32>(1e8), max(margin, vec4<f32>(0.0)) / max(speed, eps), speed > eps);
    return min(min(t.x, t.y), min(t.z, t.w));
}
