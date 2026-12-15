//! One interpolating subdivision pass in bind space. Pin open edges
//! (including split UV seams) and creases. Only render geometry changes.
#[path = "hands.rs"]
mod hands;
use asset_odyssey::model::{MeshIr, SkinIr};
use bevy::prelude::{Vec2, Vec3};
use std::collections::HashMap;

fn blend(s: &mut SkinIr, a: usize, b: usize) {
    let mut slots = [(0u16, 0.0f32); 8];
    let mut used = 0;
    for i in [a, b] {
        for (id, w) in s.vertex_joints[i].into_iter().zip(s.vertex_weights[i]) {
            if w <= 0. {
                continue;
            }
            if let Some(pair) = slots[..used].iter_mut().find(|p| p.0 == id) {
                pair.1 += w;
            } else {
                slots[used] = (id, w);
                used += 1;
            }
        }
    }
    slots.sort_unstable_by(|a, b| b.1.total_cmp(&a.1).then(a.0.cmp(&b.0)));
    let sum = slots[..4].iter().map(|v| v.1).sum::<f32>().max(1e-8);
    s.vertex_joints.push(std::array::from_fn(|i| slots[i].0));
    s.vertex_weights
        .push(std::array::from_fn(|i| slots[i].1 / sum));
}
pub(super) fn refine(src: &MeshIr) -> Option<MeshIr> {
    let count = src.positions.len();
    if !(12..=16000).contains(&count)
        || src.normals.len() != count
        || src.uv1.len() != count
        || !(src.uv2.is_empty() || src.uv2.len() == count)
        || src.dangly.is_some()
        || src
            .skin
            .as_ref()
            .is_some_and(|s| s.vertex_weights.len() != count || s.vertex_joints.len() != count)
        || src.skinned != src.skin.is_some()
        || src.alpha < 0.95
        || src.texture.is_none()
        || src.indices.is_empty()
        || !src.indices.len().is_multiple_of(3)
        || src.indices.iter().any(|&i| i as usize >= count)
    {
        return None;
    }
    let mut edges = HashMap::with_capacity(src.indices.len());
    let key = |a: u32, b: u32| (a.min(b), b.max(a));
    for t in src.indices.as_chunks::<3>().0 {
        for i in 0..3 {
            edges
                .entry(key(t[i], t[(i + 1) % 3]))
                .or_insert((0usize, None))
                .0 += 1;
        }
    }
    let mut out = src.clone();
    out.indices.clear();
    out.indices.reserve(src.indices.len() * 4);
    let mut midpoint = |i: u32, j: u32| {
        let (degree, slot) = edges.get_mut(&key(i, j)).unwrap();
        *slot.get_or_insert_with(|| {
            let (a, b) = (i as usize, j as usize);
            let p = Vec3::from(src.positions[a]);
            let q = Vec3::from(src.positions[b]);
            let n = Vec3::from(src.normals[a]).normalize_or_zero();
            let m = Vec3::from(src.normals[b]).normalize_or_zero();
            let v = q - p;
            let bend = if *degree == 2 && n.dot(m) > 0.30 {
                ((m * m.dot(v) - n * n.dot(v)) * 0.125)
                    .clamp_length_max((0.10 * v.length()).min(0.009))
            } else {
                Vec3::ZERO
            };
            let id = out.positions.len() as u32;
            out.positions.push(((p + q) * 0.5 + bend).to_array());
            out.normals
                .push((n + m).try_normalize().unwrap_or(n).to_array());
            for uv in [&mut out.uv1, &mut out.uv2] {
                if !uv.is_empty() {
                    uv.push(((Vec2::from(uv[a]) + Vec2::from(uv[b])) * 0.5).to_array());
                }
            }
            if let Some(s) = out.skin.as_mut() {
                blend(s, a, b)
            }
            id
        })
    };
    for t in src.indices.as_chunks::<3>().0 {
        let (a, b, c) = (t[0], t[1], t[2]);
        let ab = midpoint(a, b);
        let bc = midpoint(b, c);
        let ca = midpoint(c, a);
        out.indices
            .extend([a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca]);
    }
    Some(out)
}

// The two heads have different mouth and orbital landmarks. Distances
// below are in millimetres in each head's own undeformed coordinates.
fn contours(p: Vec3, first: bool) -> f32 {
    let x = p.x.abs() * 1000.;
    let z = -p.z * 1000.;
    if p.y < 0.061 || x > 65. || !(1522.0..1679.0).contains(&z) {
        return 0.;
    }
    let roll = |t: f32| {
        let t = t.clamp(0., 1.);
        t * t * (3. - 2. * t)
    };
    let falloff = roll((p.y - 0.061) / 0.023)
        * roll((65. - x) / 13.)
        * roll((z - 1522.) / 17.)
        * roll((1679. - z) / 19.);
    let mound =
        |u: f32, v: f32, w: f32, h: f32| (-((x - u) / w).powi(2) - ((z - v) / h).powi(2)).exp();
    let lip = if first { 1628.5 } else { 1620. };
    let corner = if first { 28.0 } else { 31.0 };
    let cheek = 1.38 * mound(39., 1582., 18., 13.) - 0.68 * mound(41., 1609., 12., 19.);
    let orbital = 0.78 * mound(27., 1541., 17., 5.7) - 0.53 * mound(25., 1569., 12., 3.8);
    let lips = 0.84 * mound(6., lip - 4.6, 10.8, 3.5) + 1.08 * mound(1., lip + 5., 15., 3.7)
        - 0.54 * mound(corner, lip + 0.5, 5., 5.)
        - 0.41 * mound(0., lip + 13., 14., 4.);
    let nose = 0.61 * mound(9., 1598., 4., 4.) - 0.32 * mound(0., lip - 13., 2.6, 5.);
    let jaw = 0.86 * mound(0., lip + 26., 18., 9.);
    (falloff * (cheek + orbital + lips + nose + jaw)).clamp(-1.3, 1.6) * 0.001
}

// Refine only the party and the actors in the apartment. The first pass
// already interpolates skin weights. A second pass rounds the silhouette
// without replacing the head nodes used by speech and eye animation.
pub(super) fn portrait(src: &MeshIr, name: &str, model: &str) -> Option<MeshIr> {
    let first = refine(src)?;
    if first.indices.len() > 36_000 || name.starts_with("teeth") || name == "tongue" {
        return Some(first);
    }
    let Some(mut out) = refine(&first) else {
        return Some(first);
    };
    let face = name == "head";
    let profile = match (name, src.texture.as_deref(), src.positions.len()) {
        ("head", Some("pmha01"), 623) => Some(true),
        ("head", Some("p_carthh01"), 565) => Some(false),
        _ => None,
    };
    let cut = garment(src, name, model);
    let suit = matches!(cut, Some(Cut::Vest));
    let shirt = matches!(cut, Some(Cut::Vest | Cut::Jacket));
    // Keep the exported creases, the limits of the UV islands, and all
    // articulation boundaries fixed. Fit the interior to its one-ring.
    let mut links = vec![Vec::new(); out.positions.len()];
    for tri in out.indices.as_chunks::<3>().0 {
        for i in 0..3 {
            links[tri[i] as usize].push(tri[(i + 1) % 3] as usize);
        }
    }
    let pos = &out.positions;
    let smooth: Vec<_> = links
        .iter()
        .enumerate()
        .map(|(i, ring)| {
            let n = Vec3::from(out.normals[i]).normalize_or_zero();
            let p = Vec3::from(pos[i]);
            if ring.len() < 3
                || ring
                    .iter()
                    .any(|&j| !links[j].contains(&i) || n.dot(Vec3::from(out.normals[j])) < 0.57)
            {
                return p.to_array();
            }
            let lap =
                ring.iter().map(|&j| Vec3::from(pos[j]) - p).sum::<Vec3>() / ring.len() as f32;
            let delta = (lap.dot(n) * 0.48).clamp(-0.0014, 0.0014);
            let mut height = delta;
            if shirt && p.z > 0.85 && p.z < 1.56 && p.x.abs() < 0.235 {
                let waist = if suit { 0.988 } else { 0.937 };
                let line = |d: f32, w: f32| (-(d / w).powi(2)).exp();
                let hem = (p.z - waist + 0.011 * (p.x * 15.).cos()).abs();
                let ribs = line(hem - 0.022, 0.012) + line(hem - 0.037, 0.006);
                let wrinkle = (38. * p.z + 7. * (p.x * 8. + p.y * 2.).sin()).sin()
                    * line(p.z - waist - 0.139, 0.116);
                height += (0.0042 * ribs + 0.0036 * wrinkle) * (1. - (p.x / 0.235).abs().powi(4));
            }
            // Open and split edges already returned above. Retain the
            // same UVs and skinning for every displaced interior vertex.
            let mut pos = p + n * height;
            if let Some(first) = profile {
                pos.y += contours(p, first);
            }
            pos.to_array()
        })
        .collect();
    out.positions = smooth;
    if let Some(first) = profile {
        sculpt(&mut out, 0.0026, |p| sculpt_offset(p, first));
    } else if let Some(style) = cut {
        sculpt(&mut out, 0.010, |p| drape(p, style));
    }
    let hand = hands::identify(model, name, src.positions.len());
    if let Some(style) = hand {
        style.refine(&mut out);
    }
    // Recalculate angle-consistent normals on curved surfaces. Limit
    // deviation from the authored normals to keep fine facial landmarks.
    let mut normals = vec![Vec3::ZERO; out.positions.len()];
    for tri in out.indices.as_chunks::<3>().0 {
        let [a, b, c] = std::array::from_fn(|i| Vec3::from(out.positions[tri[i] as usize]));
        let g = (b - a).cross(c - a).normalize_or_zero();
        for &i in tri {
            let j = i as usize;
            if g.dot(Vec3::from(out.normals[j])) > 0.42 {
                normals[j] += g;
            }
        }
    }
    for (n, v) in out.normals.iter_mut().zip(normals) {
        let original = Vec3::from(*n);
        if let Some(unit) = v.try_normalize() {
            *n = original
                .lerp(
                    unit,
                    if profile.is_some() {
                        0.58
                    } else if cut.is_some() {
                        0.78
                    } else if face {
                        0.21
                    } else {
                        0.35
                    },
                )
                .normalize_or_zero()
                .to_array();
        }
    }
    if let Some(style) = hand {
        style.normals(&mut out);
    }
    Some(out)
}
// Anatomical offsets are in millimetres in the neutral head pose.
// Treat the left and right sides alike, including where the UVs split.
fn sculpt_offset(p: Vec3, first: bool) -> (Vec3, f32) {
    let x = p.x.abs() * 1000.;
    let y = p.y * 1000.;
    let z = -p.z * 1000.;
    let side = p.x.signum();
    let fade = |a: f32, b: f32, t: f32| {
        let f = ((t - a) / (b - a)).clamp(0., 1.);
        f * f * (3. - 2. * f)
    };
    let bell = |u: f32, v: f32| (-(u * u + v * v)).exp();
    let spot = |u: f32, v: f32, w: f32, h: f32| bell((x - u) / w, (z - v) / h);
    let lip = if first { 1628.5 } else { 1620. };
    let mut delta = Vec3::ZERO;
    let mut round = 0_f32;
    if (1530.0..1611.).contains(&z) && x > 64. && y < 25. {
        // The helix curves towards the face below the bowl. The ear on
        // the first head is further behind the jaw and slightly larger.
        let (cy, cz, w, h) = if first {
            (-26., 1570., 16.8, 27.)
        } else {
            (0.2, 1566., 15., 24.)
        };
        let v = (z - cz) / h;
        let u = (y - cy - 4.2 * v) / w;
        let radius = u.hypot(v);
        let mask = fade(1.28, 0.95, radius) * fade(64., 73., x);
        let rim = 1.75 * bell((radius - 0.81) / 0.16, 0.);
        let fold = 1.02 * bell((u + 0.24 + 0.27 * v) / 0.20, (v + 0.17) / 0.56);
        let bowl = 1.48 * bell((u - 0.13) / 0.37, (v - 0.01) / 0.39);
        let lobe = bell((u - 0.08) / 0.51, (v - 0.74) / 0.29);
        delta += Vec3::new(
            side * (rim + fold - bowl + 0.52 * lobe),
            0.35 * u,
            -0.84 * lobe,
        ) * mask;
        round = mask;
    }
    if y > 8. && z > 1540. && z < 1686. {
        let eyes = fade(9., 17., (z - 1557.).abs()).max(fade(18., 25., (x - 28.).abs()));
        let mouth = fade(8.5, 17., (z - lip).abs()).max(fade(32., 42., x));
        let free = eyes * mouth * fade(8., 40., y) * fade(1540., 1557., z) * fade(1686., 1667., z);
        let mid = fade(69., 94., y);
        let tip = if first { 1591. } else { 1588. };
        let bridge = spot(0., tip - 14., 7.4, 16.);
        let apex = spot(0., tip, 8.8, 6.7);
        let ala = spot(12., tip + 6., 5.8, 5.7);
        let crease = spot(16.6, tip + 7.5, 3.2, 6.4);
        let nostril = spot(7.1, tip + 9., 3.1, 2.5);
        let nose = Vec3::new(
            side * (0.97 * ala - 0.52 * crease + 0.38 * apex * fade(0., 5., x)),
            0.92 * bridge + 2.34 * apex + 1.21 * ala - 0.82 * crease - 1.07 * nostril,
            0.57 * apex - 0.36 * ala,
        ) * mid;
        let high = spot(42., 1584., 19., 13.);
        let hollow = spot(46., 1611., 15., 16.);
        let cheek = Vec3::new(
            side * (1.33 * high - 1.31 * hollow),
            1.87 * high - 1.16 * hollow,
            0.45 * high,
        );
        let along = fade(18., 98., y);
        let edge = spot(46., lip + 10. + along * 18., 19., 16.);
        let chin = spot(0., lip + 31., 22., 14.) * mid;
        let jaw = Vec3::new(
            side * (-1.98 * edge + 0.89 * spot(21., lip + 34., 11., 12.)),
            1.84 * chin - 0.61 * spot(0., lip + 17., 17., 5.) * mid,
            -1.27 * chin + 0.79 * edge,
        );
        delta += (nose + cheek + jaw) * free;
        round = round.max(free * fade(1546., 1582., z));
    }
    (delta.clamp_length_max(3.) * 0.001, round)
}

type PointKey = [i32; 3];
fn key_of(p: [f32; 3]) -> PointKey {
    p.map(|a| (a * 1e6).round() as i32)
}

#[derive(Clone, Copy)]
enum Cut {
    Vest,
    Jacket,
    Cuff,
}

// Equipped textures can differ from the mesh's default diffuse map.
fn garment(m: &MeshIr, node: &str, model: &str) -> Option<Cut> {
    match (model, node, m.positions.len()) {
        ("p_carthba", "torso", 710) => Some(Cut::Vest),
        ("pmbil", "torso", 1020) => Some(Cut::Jacket),
        ("pmbil", "larm", 271) | ("pmbil", "rarm", 275) => Some(Cut::Cuff),
        _ => None,
    }
}

// Distances are millimetres in each outfit's bind pose. A ridge has
// a rounded crest and a smaller opposing hollow where the fabric turns.
fn drape(p: Vec3, cut: Cut) -> (Vec3, f32) {
    let x = p.x.abs() * 1000.;
    let side = p.x.signum();
    let y = p.y * 1000.;
    let z = p.z * 1000.;
    let fade = |a: f32, b: f32, t: f32| {
        let t = ((t - a) / (b - a)).clamp(0., 1.);
        t * t * (3. - 2. * t)
    };
    let bell = |t: f32| (-t * t).exp();
    let roll = |d: f32, w: f32| bell(d / w) - 0.64 * bell((d + w * 1.16) / (w * 0.84));
    let vest = matches!(cut, Cut::Vest);
    let cuff = matches!(cut, Cut::Cuff);
    if cuff || (!vest && x > 243. && z > 1070.) {
        let (axis, across, center, mask) = if cuff {
            // Fade before the glove and the upper sleeve seam.
            let a = (x - 435.) * 0.55 + (1154. - z) * 0.835;
            (
                a,
                (x - 435.) * 0.835 + (z - 1154.) * 0.55,
                -44. + 0.075 * a,
                fade(0., 55., a) * fade(175., 123., a) * fade(987., 1030., z),
            )
        } else {
            let a = (x - 292.) * 0.59 + (1370. - z) * 0.808;
            (
                a,
                (x - 292.) * 0.808 + (z - 1370.) * 0.59,
                -48.,
                fade(243., 296., x)
                    * fade(1137., 1181., z)
                    * fade(273., 210., a)
                    * fade(-81., 8., a),
            )
        };
        if mask <= 0. {
            return (Vec3::ZERO, 0.);
        }
        let r = Vec3::new(side * across * 0.83, y - center, across * 0.56).normalize_or_zero();
        let bias = 0.26 * (y - center) + 0.13 * across;
        let h = if cuff {
            5.4 * roll(axis - 53. + bias, 13.)
                + 3.9 * roll(axis - 99. - bias * 0.7, 12.)
                + 3.6 * roll(axis - 125., 9.)
        } else {
            3.4 * roll(axis - 41. + bias, 18.)
                + 4.6 * roll(axis - 127. - bias, 17.)
                + 7.5 * roll(axis - 176. + bias * 0.82, 15.)
                + 5.2 * roll(axis - 206. + bias * 0.56, 12.)
        };
        return (r * (h * mask * 0.001), mask * 0.43);
    }
    let center = if vest { -149. } else { -22. };
    let depth = y - center;
    let width = if vest {
        fade(188., 143., x)
    } else {
        fade(227., 163., x)
    };
    let part = fade(986., 1032., z) * fade(1494., 1405., z) * width;
    if part <= 0. {
        return (Vec3::ZERO, 0.);
    }
    let outward = Vec3::new(p.x * 1000. * 0.56, depth, 0.).normalize_or_zero();
    let front = fade(-46., 64., depth);
    let flank = fade(12., 124., x);
    let lower = if vest { 1076. } else { 1104. };
    let phase = side * fade(0., 75., x);
    // The fly holds the centre taut. Compression at the waistband
    // and tension from the armholes have different directions.
    let waist = 5.8 * roll(z - lower + 0.16 * x + phase * 10., 16.)
        + 4.3 * roll(z - lower - 43. - x * 0.18 + phase * 16., 17.)
        + 3.5 * roll(z - lower - 94. + 0.31 * x - phase * 8., 13.);
    let draw = 6.2 * roll(z - 1226. - x * 0.56 + phase * 9., 19.)
        + 3.5 * roll(z - 1276. - x * 0.49 - phase * 7., 13.);
    let back = 4.8 * roll(z - 1316. + 0.44 * x, 22.) + 3.4 * roll(z - 1126. - 0.22 * x, 18.);
    let panels = 2.1 * roll(x - 113. - 0.07 * (z - 1280.), 10.) * fade(1428., 1320., z);
    let h = (waist * (0.53 + 0.47 * flank) + draw * flank + panels) * front
        + (back + waist * 0.87) * (1. - front);
    let cinch = 1. - 0.9 * front * fade(48., 6., x);
    let scale = if vest { 0.86 } else { 1.14 };
    (
        outward * (h.clamp(-7.8, 9.) * scale * cinch * part * 0.001),
        part * 0.48,
    )
}

// Reuse a midpoint on both incident triangles. Decide by position so
// duplicated UV edges always get the same number of segments.
fn sculpt(mesh: &mut MeshIr, step: f32, shape_at: impl Fn(Vec3) -> (Vec3, f32)) {
    use std::collections::HashSet;
    let mut incidence = HashMap::new();
    let mut splits = HashMap::new();
    let mut open = HashSet::new();
    let source = std::mem::take(&mut mesh.indices);
    let mut ord = Vec::with_capacity(source.len() * 2);
    let mut boundary_mid = Vec::new();
    let pair = |a: PointKey, b: PointKey| (a.min(b), a.max(b));
    for tri in source.as_chunks::<3>().0 {
        let mut mid = [None; 3];
        for k in 0..3 {
            let i = tri[k].min(tri[(k + 1) % 3]);
            let j = tri[k].max(tri[(k + 1) % 3]);
            let (a, b) = (i as usize, j as usize);
            let (p, q) = (mesh.positions[a], mesh.positions[b]);
            let edge = pair(key_of(p), key_of(q));
            *incidence.entry(edge).or_insert(0usize) += 1;
            mid[k] = *splits.entry((i, j)).or_insert_with(|| {
                let p = Vec3::from(p);
                let q = Vec3::from(q);
                let m = (p + q) * 0.5;
                let (offset, round) = shape_at(m);
                if (offset.length_squared() < 1e-10 && round < 0.05)
                    || p.distance_squared(q) < step.powi(2)
                {
                    return None;
                }
                let id = mesh.positions.len() as u32;
                mesh.positions.push(m.to_array());
                boundary_mid.push((edge, key_of(m.to_array())));
                let n = Vec3::from(mesh.normals[a]);
                mesh.normals.push(
                    (n + Vec3::from(mesh.normals[b]))
                        .try_normalize()
                        .unwrap_or(n)
                        .to_array(),
                );
                for uv in [&mut mesh.uv1, &mut mesh.uv2] {
                    if !uv.is_empty() {
                        uv.push(((Vec2::from(uv[a]) + Vec2::from(uv[b])) * 0.5).to_array());
                    }
                }
                if let Some(s) = &mut mesh.skin {
                    blend(s, a, b);
                }
                Some(id)
            });
        }
        let [a, b, c] = [tri[0], tri[1], tri[2]];
        match mid {
            [None, None, None] => ord.extend([a, b, c]),
            [Some(d), Some(e), Some(f)] => ord.extend([a, d, f, d, b, e, f, e, c, d, e, f]),
            _ => {
                // Rotate until the first edge is split and the last is whole.
                let k = (0..3)
                    .find(|&k| mid[k].is_some() && mid[(k + 2) % 3].is_none())
                    .unwrap();
                let (a, b, c) = (tri[k], tri[(k + 1) % 3], tri[(k + 2) % 3]);
                let d = mid[k].unwrap();
                if let Some(e) = mid[(k + 1) % 3] {
                    ord.extend([a, d, c, d, b, e, d, e, c]);
                } else {
                    ord.extend([a, d, c, d, b, c]);
                }
            }
        }
    }
    mesh.indices = ord;
    for (edge, key) in boundary_mid {
        if incidence[&edge] == 1 {
            open.insert(key);
        }
    }
    for ((a, b), n) in incidence {
        if n == 1 {
            open.extend([a, b]);
        }
    }
    let before = mesh.positions.clone();
    let mut links = HashMap::<PointKey, Vec<usize>>::new();
    for t in mesh.indices.as_chunks::<3>().0 {
        for k in 0..3 {
            links
                .entry(key_of(before[t[k] as usize]))
                .or_default()
                .push(t[(k + 1) % 3] as usize);
        }
    }
    for (i, v) in mesh.positions.iter_mut().enumerate() {
        let key = key_of(before[i]);
        if open.contains(&key) {
            continue;
        }
        let p = Vec3::from(before[i]);
        let (shape, weight) = shape_at(p);
        if weight == 0. {
            continue;
        }
        let Some(ring) = links.get(&key) else {
            continue;
        };
        let mut avg = Vec3::ZERO;
        let mut shortest = f32::INFINITY;
        let mut sum = 0.;
        for &j in ring {
            let d = Vec3::from(before[j]) - p;
            shortest = shortest.min(d.length());
            let w = 1. / d.length().max(0.0005);
            avg += w * d;
            sum += w;
        }
        let smooth = (avg / sum.max(1.) * 0.48).clamp_length_max((0.18 * shortest).min(0.001));
        *v = (p + shape + weight * smooth).to_array();
    }
    // Reject a local edit if it folds a triangle. Roll its coincident
    // vertices back together so UV borders remain watertight.
    for _ in 0..6 {
        let mut reset = HashSet::new();
        for tri in mesh.indices.as_chunks::<3>().0 {
            let area = |points: &[[f32; 3]]| {
                let [a, b, c] = std::array::from_fn(|k| Vec3::from(points[tri[k] as usize]));
                (b - a).cross(c - a)
            };
            let old = area(&before);
            let new = area(&mesh.positions);
            if old.dot(new) < 0.28 * old.length_squared() {
                reset.extend(tri.iter().map(|&i| key_of(before[i as usize])));
            }
        }
        if reset.is_empty() {
            return;
        }
        for (p, &v) in mesh.positions.iter_mut().zip(&before) {
            if reset.contains(&key_of(v)) {
                *p = v;
            }
        }
    }
    mesh.positions = before;
}

// R holds local cavity visibility. Negative G encodes a material category,
// blue is the bind-space height used for the tailoring. Alpha stays opaque.
pub(super) fn channels(m: &MeshIr, name: &str, model: &str) -> Vec<[f32; 4]> {
    // Pack the neutral head coordinates before animation. The shader
    // can then move the lip, socket and hairline masks with the face.
    if let Some(texture @ ("pmha01" | "p_carthh01")) = m.texture.as_deref() {
        let first = texture == "pmha01";
        if name == "head"
            && m.positions
                .iter()
                .all(|p| p[0].abs() < 0.11 && p[1].abs() < 0.16 && (-1.8..-1.36).contains(&p[2]))
        {
            return m
                .positions
                .iter()
                .map(|p| {
                    let code = if first { -22. } else { -24. };
                    [0.25 + p[1] * 2., code + p[0] * 5., -p[2], 1.]
                })
                .collect();
        }
        if matches!(name, "eyela" | "eyera")
            && m.positions
                .iter()
                .all(|p| p.iter().all(|x| x.abs() < 0.022))
        {
            let center = if first { 0.0015 } else { 0. };
            let code = if first { -26. } else { -28. };
            return m
                .positions
                .iter()
                .map(|p| {
                    [
                        20. * p[0],
                        code + 10. * p[1],
                        0.5 + 20. * (p[2] - center),
                        1.,
                    ]
                })
                .collect();
        }
    }
    let kind = match name {
        "head" => 1.,
        "eyela" | "eyera" => 2.,
        "hair" => 3.,
        "torso" | "rarm" | "larm" | "feet" => 4.,
        _ if name.starts_with("eye") => 1.,
        _ => 5.,
    };
    let material = match (model, name) {
        ("p_carthba", "torso") => Some(Cut::Vest),
        ("pmbil", "torso") => Some(Cut::Jacket),
        ("pmbil", "larm" | "rarm") => Some(Cut::Cuff),
        _ => None,
    };
    let material_code = if matches!(material, Some(Cut::Vest)) {
        -29.
    } else {
        -30.
    };
    let hand = match (model, name) {
        ("pmbil", "larm" | "rarm") => Some(hands::Hand::Glove),
        ("p_carthba", "larm" | "rarm") => Some(hands::Hand::Bare),
        _ => None,
    };
    let mut sum = vec![(0f32, 0u32); m.positions.len()];
    for tri in m.indices.as_chunks::<3>().0 {
        for k in 0..3 {
            let a = tri[k] as usize;
            let b = tri[(k + 1) % 3] as usize;
            let Some(&n) = m.normals.get(a) else { continue };
            let d = Vec3::from(m.positions[b]) - Vec3::from(m.positions[a]);
            sum[a].0 += Vec3::from(n).dot(d.normalize_or_zero()).clamp(-0.47, 0.47);
            sum[a].1 += 1;
        }
    }
    sum.into_iter()
        .zip(&m.positions)
        .map(|((v, n), p)| {
            let cavity = (1. - 1.48 * v / (n.max(1) as f32)).clamp(0.58, 1.04);
            let tagged = |base| hand.map_or(base, |style| style.tag(Vec3::from(*p), cavity, base));
            if let Some(style) = material {
                let point = Vec3::from(*p);
                let (offset, watermark) = drape(point, style);
                if watermark > 0. {
                    let radial = match style {
                        Cut::Cuff => Vec3::new(0., point.y + 0.04, 0.),
                        Cut::Jacket if point.x.abs() > 0.243 => Vec3::new(0., point.y + 0.048, 0.),
                        _ => Vec3::new(
                            point.x,
                            point.y
                                + if matches!(style, Cut::Vest) {
                                    0.149
                                } else {
                                    0.022
                                },
                            0.,
                        ),
                    };
                    let height = offset.dot(radial.normalize_or_zero()) * 100.;
                    return tagged([cavity, material_code, 1. + height, 1.]);
                }
                return tagged([cavity, material_code, 1., 1.]);
            }
            tagged([cavity, -10. - kind, p[2].abs(), 1.])
        })
        .collect()
}
