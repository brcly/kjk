//! Local materials and fitted trim for the apartment. All geometry is
//! authored in the wearer's bind space and follows the existing rig.
use asset_odyssey::{
    model::{MeshIr, SkinIr},
    texture::{Encoding, TextureIr, made_mips},
};
use bevy::prelude::Vec3;
use std::f32::consts::PI;

pub(super) fn face_source(name: &str, t: &TextureIr) -> bool {
    matches!(name, "pmha01" | "p_carthh01")
        && t.width == t.height
        && matches!(t.width, 512 | 1024)
        && !t.cube
        && t.frame_mips.is_empty()
        && !t.mips.is_empty()
        && !matches!(t.encoding, Encoding::Rgba16Float)
}
fn hash(mut n: u32) -> f32 {
    n = (n ^ (n >> 16)).wrapping_mul(0x7feb352d);
    n = (n ^ (n >> 15)).wrapping_mul(0x846ca68b);
    (n ^ (n >> 16)) as f32 / u32::MAX as f32
}
fn grain(x: usize, y: usize, pitch: usize) -> f32 {
    let id = (x / pitch + y / pitch * 4096) as u32;
    let fx = (x % pitch) as f32 / pitch as f32;
    let fy = (y % pitch) as f32 / pitch as f32;
    let row = |i| hash(i) * (1. - fx) + hash(i + 1) * fx;
    row(id) * (1. - fy) + row(id + 4096) * fy - 0.5
}
fn sample(x: usize, size: usize) -> ([usize; 4], [f32; 4]) {
    let q = (x as f32 + 0.5) * (size as f32 / 2048.) - 0.5;
    let t = q - q.floor();
    let d = t * t;
    let c = t * d;
    let indices = std::array::from_fn(|i| {
        (q.floor() as i32 + i as i32 - 1).clamp(0, size as i32 - 1) as usize
    });
    (
        indices,
        [
            -0.5 * t + d - 0.5 * c,
            1. - 2.5 * d + 1.5 * c,
            0.5 * t + 2. * d - 1.5 * c,
            0.5 * c - 0.5 * d,
        ],
    )
}
// Reconstruct colour at texel centres and layer fine pore and pigment
// variation only on warm midtones. Leave iris borders, whites and alpha alone.
pub(super) fn face_map(src: &TextureIr) -> TextureIr {
    let mut out = src.decoded();
    let w = src.width as usize;
    let base = &out.mips[0];
    let axis: Vec<_> = (0..2048).map(|i| sample(i, w)).collect();
    let mut line = vec![[0f32; 4]; w * 2048];
    for (y, row) in line.as_chunks_mut::<2048>().0.iter_mut().enumerate() {
        for (dst, &(ix, k)) in row.iter_mut().zip(&axis) {
            for i in 0..4 {
                let b = (y * w + ix[i]) * 4;
                for j in 0..4 {
                    dst[j] += k[i] * base[b + j] as f32;
                }
            }
        }
    }
    let mut buf = Vec::with_capacity(2048 * 2048 * 4);
    for (y, &(iy, k)) in axis.iter().enumerate() {
        for x in 0..2048 {
            let mut pixel = [0f32; 4];
            for i in 0..4 {
                let s = line[iy[i] * 2048 + x];
                for j in 0..4 {
                    pixel[j] += s[j] * k[i];
                }
            }
            let [r, g, b, a] = pixel;
            let skin = ((r - b - 10.) / 37.).clamp(0., 1.) * ((r - 42.) / 65.).clamp(0., 1.);
            let pore = grain(x, y, 3);
            let tone = grain(x + 1024, y, 17);
            let speckle = grain(x, y, 6);
            let tiny = grain(x, y, 1);
            let variation = skin
                * (8. * pore + 6. * tiny + 4. * tone + 4. * speckle
                    - 14. * (-pore * 3. - 0.89).max(0.));
            let chroma = skin * 5. * tone;
            for f in [
                r + variation + chroma,
                g + variation,
                b + variation - chroma,
                a,
            ] {
                buf.push(f.round().clamp(0., 255.) as u8);
            }
        }
    }
    out.width = 2048;
    out.height = 2048;
    out.mips = made_mips(buf, 2048, 2048);
    out
}

type Tag = [f32; 4];
struct Triangle {
    index: [usize; 3],
    a: Vec3,
    b: Vec3,
    c: Vec3,
}
struct Sample {
    scalp_uv: [f32; 2],
    p: Vec3,
    n: Vec3,
    joints: [u16; 4],
    weights: [f32; 4],
}
struct Fit<'a> {
    src: &'a MeshIr,
    skin: &'a SkinIr,
    tris: Vec<Triangle>,
    out: MeshIr,
    tags: Vec<Tag>,
}
impl Fit<'_> {
    // Cast onto the installed surface. Interpolate the same joint palette
    // at each hit, retaining the four strongest influences.
    fn hit(&self, o: Vec3, d: Vec3) -> Option<Sample> {
        let mut best = 1.0;
        let mut found = None;
        for tr in &self.tris {
            let h = d.cross(tr.c);
            let det = tr.b.dot(h);
            if det.abs() < 1e-10 {
                continue;
            }
            let s = o - tr.a;
            let u = s.dot(h) / det;
            if !(0.0..=1.0).contains(&u) {
                continue;
            }
            let q = s.cross(tr.b);
            let v = d.dot(q) / det;
            if v < 0. || u + v > 1. {
                continue;
            }
            let dist = tr.c.dot(q) / det;
            if dist > 0. && dist < best {
                found = Some((tr.index, [1. - u - v, u, v]));
                best = dist;
            }
        }
        let (ids, bary) = found?;
        let mut normal = Vec3::ZERO;
        let mut scalp_uv = [0.; 2];
        let mut pool = [(0u16, 0f32); 12];
        let mut count = 0;
        for (idx, weight) in ids.into_iter().zip(bary) {
            normal += Vec3::from(self.src.normals[idx]) * weight;
            for (dst, coord) in scalp_uv.iter_mut().zip(self.src.uv1[idx]) {
                *dst += coord * weight;
            }
            for (j, w) in self.skin.vertex_joints[idx]
                .into_iter()
                .zip(self.skin.vertex_weights[idx])
            {
                if w <= 0. {
                    continue;
                }
                if let Some(pair) = pool[..count].iter_mut().find(|v| v.0 == j) {
                    pair.1 += weight * w
                } else {
                    pool[count] = (j, weight * w);
                    count += 1;
                }
            }
        }
        pool.sort_unstable_by(|a, b| b.1.total_cmp(&a.1));
        let total = pool[..4].iter().map(|p| p.1).sum::<f32>();
        if total <= 0. {
            return None;
        }
        let mut n = normal.try_normalize()?;
        if n.dot(d) > 0. {
            n = -n;
        }
        Some(Sample {
            scalp_uv,
            p: o + best * d,
            n,
            joints: std::array::from_fn(|i| pool[i].0),
            weights: std::array::from_fn(|i| pool[i].1 / total),
        })
    }
    fn vertex(&mut self, base: &Sample, p: Vec3, n: Vec3, uv: [f32; 2], tag: Tag) {
        self.out.positions.push(p.to_array());
        self.out.normals.push(n.normalize_or_zero().to_array());
        self.out.uv1.push(uv);
        if !self.out.uv2.is_empty() {
            self.out.uv2.push([0., 0.]);
        }
        if let Some(s) = &mut self.out.skin {
            s.vertex_joints.push(base.joints);
            s.vertex_weights.push(base.weights);
        }
        self.tags.push(tag);
    }
    // A rounded strip. Cross sections taper at the ends of a hair lock.
    fn ribbon(&mut self, points: &[Sample], w: f32, h: f32, id: f32, tone: f32, lift: f32) {
        let hair = id == 16.;
        let count = points.len();
        if count < 3 {
            return;
        }
        // Smooth the supporting surface frame over adjacent hits at
        // discontinuities in the base model's split normals.
        let mut path: Vec<_> = points.iter().map(|p| (p.p, p.n)).collect();
        for _ in 0..if hair { 3 } else { 1 } {
            let old = path.clone();
            for j in 1..count - 1 {
                let (a, an) = old[j - 1];
                let (b, bn) = old[j + 1];
                let (p, n) = old[j];
                let mid = (a + b) * 0.5;
                let step = (mid - p) * if hair { 0.49 } else { 0.24 };
                path[j] = (
                    p + step.clamp_length_max(if hair { 0.0016 } else { 0.0005 }),
                    (an + bn + n * 2.).try_normalize().unwrap_or(n),
                );
            }
        }
        let first = self.out.positions.len() as u32;
        let mut length = 0.;
        for (i, pt) in points.iter().enumerate() {
            let t = i as f32 / (count - 1) as f32;
            let (centre, normal) = path[i];
            let prev = path[i.saturating_sub(1)].0;
            let next = path[(i + 1).min(count - 1)].0;
            let dir = (next - prev).normalize_or_zero();
            let cross = dir.cross(normal).normalize_or_zero();
            let up = cross.cross(dir).normalize_or_zero();
            let delta = prev.distance(centre);
            length += delta;
            let taper = if hair {
                (0.06 + 0.94 * (1. - t.powi(3))) * (0.07 + 0.93 * (t * 2.9).min(1.))
            } else {
                1.
            };
            let arch = if hair {
                (PI * t).sin().max(0.).powf(0.78)
            } else {
                1.
            };
            // Do not interpolate across a UV seam into other parts of the face.
            let connected = !hair || i == 0 || {
                let [u, v] = pt.scalp_uv;
                let [x, y] = points[i - 1].scalp_uv;
                (u - x).hypot(v - y) <= 0.075
            };
            for j in 0..5 {
                let b = j as f32 * 0.5 - 1.;
                let crown = (1. - b * b).max(0.);
                let sink = if hair {
                    0.0041 * (1. - arch).powi(2) + 0.00084 * b.powi(4)
                } else {
                    0.0016 * b.powi(4)
                };
                let p =
                    centre + up * (lift * arch + h * crown * taper - sink) + cross * b * w * taper;
                let normal = if hair {
                    pt.n.lerp(up + cross * (b * 0.21), arch * (0.26 + 0.61 * crown))
                } else {
                    up + cross * (b * 0.42)
                };
                let width = j as f32 * 0.25;
                if hair {
                    // Sample the same diffuse map as the head. Keep the strip's
                    // own fibre coordinates in the unused material channels.
                    let tag = [width, -id, length + tone, 1.];
                    self.vertex(pt, p, normal, pt.scalp_uv, tag);
                } else {
                    self.vertex(pt, p, normal, [width, length], [tone, -id, arch, 1.]);
                }
                if i > 0 && j > 0 && delta < 0.035 && connected {
                    let a = first + 5 * i as u32 + j;
                    for [u, v, w] in [[a - 6, a - 5, a], [a - 6, a, a - 1]] {
                        let [p0, p1, p2] =
                            [u, v, w].map(|k| Vec3::from(self.out.positions[k as usize]));
                        let area = (p1 - p0).cross(p2 - p0);
                        if area.length_squared() < 1e-20 {
                            continue;
                        }
                        let side = area.dot(Vec3::from(self.out.normals[u as usize]));
                        self.out
                            .indices
                            .extend(if side >= 0. { [u, v, w] } else { [u, w, v] });
                    }
                }
            }
        }
    }

    fn hair(&mut self, short: bool) {
        let center = Vec3::new(0., 0.004, -1.561);
        for i in 0..104 {
            let seed = i * 13 + 227;
            let band = (i % 52) as f32 / 51. * 2. - 1.;
            let second = i >= 52;
            let side = band.abs();
            let x = band * if short { 1.251 } else { 1.312 };
            let front = if short {
                0.81
            } else {
                0.865 + 0.25 * side * side
            };
            let start = if second {
                1.39 + 0.53 * hash(seed)
            } else {
                front - 0.091 * side + 0.092 * hash(seed)
            };
            let end = if second {
                3.22 + 0.27 * hash(seed + 2)
            } else {
                1.93 + 0.51 * hash(seed + 2)
            };
            let bend = if short { 0.10 } else { 0.26 };
            let sweep = bend * (1. - 0.49 * side) * (0.63 + 0.49 * hash(seed + 5));
            let mut points = Vec::with_capacity(18);
            for j in 0..18 {
                let t = j as f32 / 17.;
                let a = start + (end - start) * t;
                let longitude = x + sweep * (PI * t).sin() + 0.019 * (t * 7. + x * 11.).sin();
                let d = Vec3::new(
                    longitude.sin() * 0.80,
                    longitude.cos() * a.cos(),
                    longitude.cos() * a.sin(),
                )
                .normalize();
                if let Some(p) = self.hit(center + d * 0.19, -d) {
                    points.push(p);
                }
            }
            let volume = if short { 0.00185 } else { 0.0032 };
            let lift = volume
                * (1.28 - 0.55 * side)
                * if second {
                    0.35
                } else {
                    0.76 + hash(seed + 1) * 0.58
                };
            self.ribbon(
                &points,
                0.00235 + hash(seed + 7) * 0.00115,
                0.00112,
                16.,
                0.55 + hash(seed + 6) * 0.58,
                lift,
            );
        }
        // Finer tapered wisps near the part. Move a strand back into
        // the crown across its length, clear of brows and eyelids.
        for i in 0..42 {
            let s = 917 + i * 7;
            let x = hash(s) * 2.25 - 1.125;
            let mut path = Vec::new();
            for j in 0..16 {
                let t = j as f32 / 15.;
                let u = x + 0.19 * (t * PI).sin() + t * 0.115;
                let start = if short {
                    0.73 - 0.05 * x.abs()
                } else {
                    0.85 + 0.2 * x * x
                };
                let a = start + (2.09 - start) * t + 0.1 * hash(s + 2);
                let d = Vec3::new(0.8 * u.sin(), u.cos() * a.cos(), u.cos() * a.sin()).normalize();
                if let Some(p) = self.hit(center + d * 0.19, -d) {
                    path.push(p);
                }
            }
            self.ribbon(
                &path,
                0.00093,
                0.00087,
                16.,
                0.87 + 0.44 * hash(s + 4),
                if short { 0.0031 } else { 0.0036 } + 0.0019 * hash(s + 1),
            );
        }
    }
    fn trim(&mut self, path: &[(f32, f32)], w: f32, h: f32, kind: f32, tone: f32) {
        let mut hits = Vec::new();
        for segment in path.windows(2) {
            let [(a, b), (c, d)] = [segment[0], segment[1]];
            let n = (((a - c).hypot(b - d) / 0.005).ceil() as usize).max(2);
            for j in 0..n + usize::from(segment[1] == path[path.len() - 1]) {
                let f = j as f32 / n as f32;
                let orig = Vec3::new(a + f * (c - a), 0.4, b + f * (d - b));
                if let Some(ray) = self.hit(orig, -Vec3::Y)
                    && ray.p.y > -0.18
                    && ray.n.y > 0.12
                {
                    hits.push(ray);
                }
            }
        }
        self.ribbon(&hits, w, h, kind, tone, 0.0012);
    }
    // Project a shaped piece onto the animated shirt. The outside rows
    // turn under the fabric. Skinning is sampled at each contact point.
    fn facing(&mut self, vest: bool, sign: f32, pocket: bool) {
        let mut prev = [None; 11];
        let count = if pocket { 22 } else { 30 };
        let kind = if vest { -20. } else { -21. };
        for k in 0..=count {
            let t = k as f32 / count as f32;
            let mut row = [None; 11];
            for (j, v) in [
                0., 0.032, 0.09, 0.16, 0.28, 0.44, 0.61, 0.79, 0.91, 0.976, 1.,
            ]
            .into_iter()
            .enumerate()
            {
                let (x, z, lift) = if pocket {
                    // Slightly pointed envelope over the existing pocket welt.
                    let width = if vest { 76. } else { 92. };
                    let x = if vest { 54. } else { 19. };
                    let seam = if vest {
                        1313. + 17. * t
                    } else {
                        1340. + 12. * t
                    };
                    let base = seam + 3. + 6. * (2. * t - 1.).abs();
                    (
                        x + width * t,
                        base + v * (seam + 30. - base),
                        4.9 + 2.3 * (1. - v),
                    )
                } else {
                    // A low round facing for the vest and a double stand for the jacket.
                    let (r, h, span) = if vest {
                        (78., 1425., 18.)
                    } else {
                        (75., 1446., 29.)
                    };
                    let arch = if vest {
                        77. * t.powf(2.2)
                    } else {
                        72. * t.powf(1.45)
                    };
                    (
                        2. + r * t - v * t * 6.,
                        h + arch + v * span,
                        if vest { 6. + v * 3. } else { 7. + v * 7. },
                    )
                };
                let origin = Vec3::new(sign * x * 0.001, 0.32, z * 0.001);
                let Some(pt) = self.hit(origin, -Vec3::Y) else {
                    continue;
                };
                if pt.n.y < 0.07 || pt.p.y < -0.168 {
                    continue;
                }
                let rim = (v.min(1. - v) * 10.).min(1.) * (t.min(1. - t) * 14.).min(1.);
                let rise = (lift * rim - 1.3 * (1. - rim)) * 0.001;
                let p = pt.p + Vec3::Y * rise;
                let n = pt.n.lerp(Vec3::Y, 0.18).normalize_or_zero();
                let index = self.out.positions.len() as u32;
                self.vertex(
                    &pt,
                    p,
                    n,
                    pt.scalp_uv,
                    [t + if pocket { 2. } else { 0. }, kind, v, 1.],
                );
                row[j] = Some(index);
                if j > 0
                    && let (Some(a), Some(b), Some(c)) = (prev[j - 1], prev[j], row[j - 1])
                {
                    for [u, v, w] in [[a, c, index], [a, index, b]] {
                        let [q, r, s] =
                            [u, v, w].map(|i| Vec3::from(self.out.positions[i as usize]));
                        let area = (r - q).cross(s - q);
                        if area.length_squared() < 1e-20
                            || q.distance(r).max(q.distance(s)).max(r.distance(s)) > 0.024
                        {
                            continue;
                        }
                        let normal = Vec3::from(self.out.normals[u as usize]);
                        self.out.indices.extend(if area.dot(normal) > 0. {
                            [u, v, w]
                        } else {
                            [u, w, v]
                        });
                    }
                }
            }
            prev = row;
        }
    }
    fn garment(&mut self, vest: bool) {
        // Fit the edging within the textile panels, keeping the bare
        // shoulder clear, and intersect the zipper with its end stop.
        for sign in [-1., 1.] {
            self.facing(vest, sign, false);
            self.facing(vest, sign, true);
            let mut line = |path: &[(f32, f32)], w, h, kind, tone| {
                let reflected: Vec<_> = path.iter().map(|&(x, z)| (x * sign, z)).collect();
                self.trim(&reflected, w, h, kind, tone);
            };
            if vest {
                line(
                    &[
                        (0., 1.425),
                        (0.033, 1.433),
                        (0.058, 1.452),
                        (0.074, 1.477),
                        (0.079, 1.518),
                    ],
                    0.0077,
                    0.0029,
                    17.,
                    0.98,
                );
                line(
                    &[
                        (0., 1.414),
                        (0.039, 1.425),
                        (0.066, 1.447),
                        (0.082, 1.479),
                        (0.088, 1.518),
                    ],
                    0.0018,
                    0.0018,
                    18.,
                    0.94,
                );
                line(
                    &[(0.081, 1.484), (0.115, 1.477), (0.132, 1.471)],
                    0.0052,
                    0.0024,
                    18.,
                    1.06,
                );
                line(
                    &[
                        (0.086, 1.483),
                        (0.101, 1.437),
                        (0.118, 1.397),
                        (0.132, 1.334),
                        (0.126, 1.298),
                        (0.109, 1.20),
                        (0.116, 1.014),
                    ],
                    0.0043,
                    0.0023,
                    17.,
                    1.08,
                );
                line(
                    &[(0., 1.349), (0.057, 1.356), (0.122, 1.382)],
                    0.0035,
                    0.0021,
                    17.,
                    1.17,
                );
                line(&[(0.054, 1.315), (0.132, 1.332)], 0.0049, 0.0021, 18., 0.74);
                line(&[(0.054, 1.309), (0.131, 1.326)], 0.0017, 0.0024, 17., 1.12);
            } else {
                line(
                    &[(0., 1.448), (0.027, 1.463), (0.059, 1.496), (0.073, 1.52)],
                    0.004,
                    0.0019,
                    18.,
                    0.91,
                );
                line(
                    &[(0.079, 1.505), (0.117, 1.49), (0.147, 1.475), (0.186, 1.47)],
                    0.003,
                    0.0021,
                    18.,
                    0.96,
                );
                line(
                    &[
                        (0.084, 1.502),
                        (0.102, 1.472),
                        (0.122, 1.431),
                        (0.131, 1.389),
                        (0.114, 1.299),
                        (0.103, 1.20),
                        (0.106, 1.015),
                    ],
                    0.0038,
                    0.0023,
                    17.,
                    1.37,
                );
                line(
                    &[(0., 1.39), (0.07, 1.399), (0.129, 1.411)],
                    0.0026,
                    0.0018,
                    18.,
                    0.86,
                );
                line(&[(0.018, 1.342), (0.117, 1.354)], 0.0052, 0.0022, 18., 1.01);
                line(&[(0.018, 1.336), (0.117, 1.348)], 0.0017, 0.0016, 17., 1.36);
                line(&[(0.026, 1.336), (0.036, 1.337)], 0.0039, 0.0031, 19., 1.);
                for j in 0..3 {
                    let z = 1.128 + 0.021 * j as f32;
                    line(&[(0.105, z), (0.141, z + 0.016)], 0.0027, 0.0017, 17., 1.41);
                }
            }
            line(
                &[(0.0, 1.009), (0.087, 1.012), (0.137, 1.023)],
                0.009,
                0.0039,
                17.,
                1.01,
            );
        }
        let top = if vest { 1.349 } else { 1.39 };
        self.trim(&[(0., 1.007), (0., top)], 0.0041, 0.0019, 17., 1.19);
        self.trim(&[(0., top - 0.029), (0., top)], 0.0051, 0.0034, 19., 1.08);
        self.trim(&[(-0.025, 1.009), (0.025, 1.009)], 0.012, 0.0051, 19., 0.89);
    }
}

pub(super) fn fit(src: &MeshIr, model: &str, node: &str) -> Option<(MeshIr, Vec<Tag>)> {
    let hair = match (model, node, src.positions.len()) {
        // Leave room for the additional facial edges before fitting hair.
        ("pmha01" | "p_carthh", "head", 500..=16000) => true,
        ("pmbil" | "p_carthba", "torso", 600..=30000) => false,
        _ => return None,
    };
    let skin = src.skin.as_ref()?;
    let nv = src.positions.len();
    if src.normals.len() != nv
        || src.uv1.len() != nv
        || skin.vertex_joints.len() != nv
        || skin.vertex_weights.len() != nv
        || src.indices.len() > if hair { 105000 } else { 150000 }
    {
        return None;
    }
    let mut tris = Vec::new();
    for t in src.indices.as_chunks::<3>().0 {
        let ids = [t[0] as usize, t[1] as usize, t[2] as usize];
        if ids.iter().any(|&i| i >= nv) {
            return None;
        }
        let [a, b, c] = ids.map(|i| Vec3::from(src.positions[i]));
        if hair && a.z < -1.64 || !hair && (a.z < 0.95 || a.y < -0.21) {
            continue;
        }
        tris.push(Triangle {
            index: ids,
            a,
            b: b - a,
            c: c - a,
        });
    }
    let mut f = Fit {
        src,
        skin,
        tris,
        out: src.clone(),
        tags: vec![],
    };
    if hair {
        f.hair(model == "p_carthh")
    } else {
        f.garment(model == "p_carthba")
    }
    if f.tags.is_empty() || f.out.positions.len() > 65534 {
        return None;
    }
    Some((f.out, f.tags))
}
