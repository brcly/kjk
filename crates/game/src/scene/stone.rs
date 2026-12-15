//! Fit relief to the existing Upper City surfaces, in room coordinates.
//! Each new vertex stays on its own triangle's texture and lightmap charts.
//! Only the geometry sent to the renderer is changed.
use asset_odyssey::model::{MeshIr, ModelIr};
use bevy::prelude::{Mat4, Quat, Vec2, Vec3};

#[derive(Clone, Copy)]
enum Area {
    Towers,
    Canopy,
    Forum,
}
struct Plan {
    area: Area,
    origin: Vec3,
    cuts: [Vec<f32>; 3],
}

type Section = &'static [(f32, f32, f32)];
// Height, projection in metres, contact shadow in the reveal.
// The window strip on each tower shares exactly the hull transformation.
const HULL: Section = &[
    (-3., 0.0, 0.),
    (0., 0.21, 0.),
    (7.4, 0.39, 0.),
    (7.85, 0.32, 0.03),
    (8.08, -0.16, 0.46),
    (8.48, -0.12, 0.34),
    (8.8, 0.29, 0.04),
    (9.38, 0.34, 0.),
    (13., 0.43, 0.),
    (17., 0.32, 0.),
    (19., 0.17, 0.),
    (21.15, 0.38, 0.),
    (21.56, 0.28, 0.06),
    (21.91, -0.08, 0.36),
    (22.32, -0.13, 0.43),
    (22.68, 0.26, 0.08),
    (23.11, 0.49, 0.),
    (24., 0.56, 0.),
    (27., 0.43, 0.),
    (29., 0.12, 0.),
    (29.65, -0.05, 0.),
    (31., 0.02, 0.),
    (36., 0.54, 0.),
    (40.1, 0.45, 0.),
    (40.52, 0.29, 0.06),
    (40.82, -0.14, 0.42),
    (41.05, -0.13, 0.37),
    (41.44, 0.31, 0.04),
    (42., 0.38, 0.),
    (43.5, 0.22, 0.),
    (47., 0.68, 0.),
    (51., 0.81, 0.),
    (53.9, 0.48, 0.),
    (56., 0.48, 0.),
    (57.4, 0.16, 0.),
    (59., 0.88, 0.),
    (61., 1.09, 0.),
    (62.8, 0.22, 0.),
    (63.75, 0., 0.),
];
const EAVE: Section = &[
    (2.99, 0., 0.),
    (3.03, 0.06, 0.),
    (3.09, 0.107, 0.),
    (3.17, 0.13, 0.),
    (3.21, 0.128, 0.),
    (3.25, 0.115, 0.),
    (3.29, 0.04, 0.27),
    (3.31, -0.024, 0.54),
    (3.39, -0.018, 0.41),
    (3.425, 0.075, 0.05),
    (3.47, 0.124, 0.),
    (3.54, 0.135, 0.),
    (3.6, 0.107, 0.),
    (3.65, 0.05, 0.01),
    (3.73, -0.032, 0.32),
    (3.8, -0.09, 0.39),
    (3.87, -0.099, 0.15),
    (4.05, -0.07, 0.),
    (4.5, -0.055, 0.),
    (5.02, -0.07, 0.),
    (5.13, -0.103, 0.01),
    (5.17, -0.137, 0.35),
    (5.22, -0.126, 0.4),
    (5.27, -0.025, 0.09),
    (5.36, 0.045, 0.),
    (5.45, 0.089, 0.),
    (5.58, 0.114, 0.),
    (5.91, 0.098, 0.),
    (6.4, 0., 0.),
    (7.78, 0., 0.),
];
const DRUM: Section = &[
    (1.6, 0., 0.),
    (2.01, 0.02, 0.),
    (2.2, 0.055, 0.),
    (2.27, -0.028, 0.32),
    (2.32, -0.052, 0.44),
    (2.39, 0.019, 0.07),
    (2.47, 0.04, 0.),
    (2.67, 0.0, 0.),
    (3.4, -0.028, 0.),
    (4.05, 0., 0.),
    (4.21, 0.062, 0.),
    (4.28, 0.02, 0.08),
    (4.335, -0.059, 0.52),
    (4.43, -0.05, 0.43),
    (4.51, 0.093, 0.),
    (4.64, 0.155, 0.),
    (4.77, 0.177, 0.),
    (4.91, 0.139, 0.),
    (5.06, 0.056, 0.),
    (5.3, 0., 0.),
    (6., 0.05, 0.),
    (7., 0.091, 0.),
    (8., 0.038, 0.),
    (8.62, 0., 0.),
    (8.85, 0.135, 0.),
    (9., 0.184, 0.),
    (9.33, 0.082, 0.05),
    (9.68, -0.22, 0.22),
    (9.75, -0.26, 0.),
    (11.25, -0.28, 0.),
    (11.43, 0.09, 0.19),
    (11.63, 0.25, 0.),
    (11.9, 0.27, 0.),
    (12.1, 0.21, 0.),
    (12.28, 0.13, 0.),
    (12.4, -0.01, 0.23),
    (12.47, -0.042, 0.42),
    (12.54, 0.0, 0.31),
    (12.65, 0.16, 0.),
    (12.85, 0.235, 0.),
    (13.29, 0.26, 0.),
    (14.28, 0.05, 0.),
    (14.8, 0., 0.),
    (15.75, 0., 0.),
    (19., 0.195, 0.),
    (22., 0.21, 0.),
    (24., 0.13, 0.),
    (24.2, 0.075, 0.11),
    (24.32, -0.082, 0.35),
    (24.51, -0.073, 0.29),
    (24.68, 0.089, 0.),
    (25., 0.131, 0.),
    (30., 0., 0.),
];
fn section(table: Section, z: f32) -> (f32, f32) {
    let k = table.partition_point(|v| v.0 < z);
    if k == 0 || k == table.len() {
        return (0., 0.);
    }
    let (lo, a, b) = table[k - 1];
    let (hi, c, d) = table[k];
    let t = (z - lo) / (hi - lo);
    (a + t * (c - a), b + t * (d - b))
}
fn ramp(a: f32, b: f32, x: f32) -> f32 {
    let t = ((x - a) / (b - a)).clamp(0., 1.);
    t * t * (3. - 2. * t)
}

impl Plan {
    fn for_room(room: &str) -> Option<Self> {
        let (area, x, y, table) = match room {
            "m02ac_02q" => (Area::Towers, 0., -60., HULL),
            "m02ac_02s" => (Area::Canopy, -37.5, -15., EAVE),
            "m02ac_02f" => (Area::Forum, -45., -24., DRUM),
            "m02ac_02n" => (Area::Forum, 15., 3., DRUM),
            _ => return None,
        };
        let mut cuts = [Vec::new(), Vec::new(), table.iter().map(|v| v.0).collect()];
        match area {
            Area::Canopy => {
                // The existing three bays have different widths.
                for (lo, hi) in [(-11.25, -2.94), (-2.06, 5.81), (6.69, 15.)] {
                    for i in 0..=12 {
                        cuts[0].push(lo + (hi - lo) * i as f32 / 12.);
                    }
                }
                cuts[1].extend([0., 0.58, 1.3, 2.1, 2.74, 3.1]);
            }
            Area::Forum => {
                for s in [-1., 1.] {
                    for v in [
                        1.5, 3., 4., 4.8, 5.25, 5.85, 6.25, 8., 9.5, 11.25, 13.75, 16.25, 18.75,
                        21.25, 23.75, 26.25,
                    ] {
                        cuts[0].push(v * s);
                    }
                }
                cuts[1].extend([0.18, 0.48, 0.85, 1.45, 2.25, 3.25]);
                cuts[2].extend([6.38, 6.75, 7.5, 8.25, 9.5, 10.25, 10.75, 11., 12., 13.5]);
            }
            Area::Towers => {}
        }
        for c in &mut cuts {
            c.sort_by(f32::total_cmp);
            c.dedup();
        }
        Some(Self {
            area,
            origin: Vec3::new(x, y, 0.),
            cuts,
        })
    }
    fn field(&self, p: Vec3) -> (Vec3, f32) {
        let Vec3 { x, y, z } = p;
        match self.area {
            Area::Towers => {
                let centers = [
                    (304.02, 53.27),
                    (334.02, 98.27),
                    (291.02, 135.18),
                    (0., 33.75),
                    (7.5, 161.25),
                    (-67.23, 72.),
                    (-7.5, 101.25),
                    (157.5, 191.25),
                ];
                let Some((cx, cy)) = centers
                    .into_iter()
                    .find(|&(a, b)| (x - a).abs() < 30. && (y - b).abs() < 20.8)
                else {
                    return (p, 0.);
                };
                let (d, shade) = section(HULL, z);
                let delta = Vec3::new(x - cx, y - cy, 0.);
                // Recess the flanks while keeping the original centre strip
                // and the rooftop antenna attached to the same envelope.
                let radius = delta.length();
                let scale = ramp(1., 6., radius);
                let flute = 0.28
                    * delta.y
                    * ramp(11., 4., delta.y.abs())
                    * ramp(6., 18., delta.x.abs())
                    * ramp(-3., 0., z);
                (
                    p + delta.normalize_or_zero() * d * scale + Vec3::Y * flute,
                    shade * scale,
                )
            }
            Area::Canopy => {
                let band =
                    ramp(-11.25, -8., x) * ramp(15., 11., x) * ramp(0., 2.1, y) * ramp(5., 4., y);
                let (d, shade) = section(EAVE, z);
                let bay = 1. - ((x - 1.875) / 13.125).powi(2);
                let bow = 0.58 * bay.max(0.).powi(2) * ramp(2.62, 3.0, z) * ramp(7.52, 3.58, z);
                (p + Vec3::Y * ((d + bow) * band), shade * band)
            }
            Area::Forum => {
                let u = x.abs();
                let (d, shade) = section(DRUM, z);
                let drum = ramp(9., 11.25, u) * ramp(20., 10., y);
                let v = (u - 26.25).max(0.);
                let dir = Vec3::new(x.signum() * v, -(19.5 - y).max(0.01), 0.).normalize();
                let arc = 1. - ((u - 18.75) / 7.5).clamp(-1., 1.).powi(2);
                let swell = 0.29 * arc.powi(2) * ramp(1.65, 4., z) * ramp(17., 12., z);
                // Deepen the soffit at the original jambs. Keep the foot
                // and the rear door plane fixed.
                let r = Vec2::new(u, (z - 6.65).max(0.) * 0.85).length();
                let a =
                    ramp(2.6, 5.9, z) * ramp(3.25, 0., y) * ramp(4.35, 5.2, r) * ramp(6.4, 5.6, r);
                let relief = 0.22
                    * ramp(2.6, 5.9, z)
                    * ramp(15., 12., z)
                    * ramp(8., 5., u)
                    * ramp(3.25, 0., y);
                let shadow = 0.27 * a * ramp(0.1, 0.8, y);
                (
                    p + dir * ((d + swell) * drum) - Vec3::Y * relief,
                    shade * drum + shadow,
                )
            }
        }
    }
}

#[derive(Clone, Copy)]
struct Vertex {
    p: Vec3,
    n: Vec3,
    uv: Vec2,
    lm: Vec2,
}
impl Vertex {
    fn between(self, b: Self, t: f32) -> Self {
        Self {
            p: self.p.lerp(b.p, t),
            n: self.n.lerp(b.n, t),
            uv: self.uv.lerp(b.uv, t),
            lm: self.lm.lerp(b.lm, t),
        }
    }
}
fn divide(polys: &mut Vec<Vec<Vertex>>, axis: usize, at: f32) {
    for i in 0..polys.len() {
        let ring = &polys[i];
        let pos = |v: &Vertex| v.p[axis] - at;
        if !ring.iter().any(|v| pos(v) < -0.0001) || !ring.iter().any(|v| pos(v) > 0.0001) {
            continue;
        }
        let (mut lo, mut hi) = (Vec::with_capacity(5), Vec::with_capacity(5));
        let mut prev = ring[ring.len() - 1];
        for &v in ring {
            let (a, b) = (pos(&prev), pos(&v));
            if (a < 0. && b > 0.) || (a > 0. && b < 0.) {
                let mut pt = if a < 0. {
                    prev.between(v, a / (a - b))
                } else {
                    v.between(prev, b / (b - a))
                };
                pt.p[axis] = at;
                lo.push(pt);
                hi.push(pt);
            }
            if b <= 0. {
                lo.push(v);
            }
            if b >= 0. {
                hi.push(v);
            }
            prev = v;
        }
        polys[i] = lo;
        polys.push(hi);
    }
}
fn active(area: Area, lo: Vec3, hi: Vec3) -> bool {
    match area {
        Area::Canopy => {
            lo.x < 15. && hi.x > -11.25 && lo.y < 5. && hi.y > 0. && lo.z < 7.79 && hi.z >= 2.62
        }
        Area::Forum => lo.z < 30. && hi.z > 1.6 && lo.y < 20.,
        Area::Towers => lo.z < 63.76 && hi.z > -3.,
    }
}
fn refine(plan: &Plan, m: &MeshIr, transform: Mat4) -> Option<MeshIr> {
    let len = m.positions.len();
    if m.skin.is_some()
        || m.skinned
        || m.dangly.is_some()
        || m.referenced
        || m.uv_scroll.is_some()
        || m.normals.len() != len
        || m.uv1.len() != len
        || (!m.uv2.is_empty() && m.uv2.len() != len)
        || m.indices.iter().any(|&i| i as usize >= len)
        || m.indices.len() > 500_000
    {
        return None;
    }
    let inv = transform.inverse();
    if !inv.is_finite() {
        return None;
    }
    let mut dst = m.clone();
    dst.positions.clear();
    dst.normals.clear();
    dst.indices.clear();
    dst.uv1.clear();
    dst.uv2.clear();

    let mut changed = false;
    let vertex = |i: u32| {
        let i = i as usize;
        Vertex {
            p: transform.transform_point3(m.positions[i].into()) - plan.origin,
            n: transform.transform_vector3(m.normals[i].into()),
            uv: m.uv1[i].into(),
            lm: m.uv2.get(i).copied().unwrap_or([0.; 2]).into(),
        }
    };
    let mut pieces = Vec::new();
    for ids in m.indices.as_chunks::<3>().0 {
        let [a, b, c] = [ids[0], ids[1], ids[2]].map(vertex);
        let lo = a.p.min(b.p).min(c.p);
        let hi = a.p.max(b.p).max(c.p);
        let enabled = active(plan.area, lo, hi);
        pieces.push(vec![a, b, c]);
        if enabled {
            for axis in [2, 0, 1] {
                let cuts = &plan.cuts[axis];
                let first = cuts.partition_point(|&v| v <= lo[axis]);
                for &at in cuts[first..].iter().take_while(|&&v| v < hi[axis]) {
                    divide(&mut pieces, axis, at);
                }
            }
        }
        let original = (b.p - a.p).cross(c.p - a.p).normalize_or_zero();
        for poly in pieces.drain(..) {
            for k in 2..poly.len() {
                let corners = [poly[0], poly[k - 1], poly[k]];
                let result = corners.map(|v| if enabled { plan.field(v.p) } else { (v.p, 0.) });
                let [p, q, r] = result.map(|(p, _)| p);
                let cross = (q - p).cross(r - p);
                // Clipping close to an existing edge can make a zero-area sliver.
                // Preserve collapsed original faces that carry lightmap area.
                if cross.length_squared() < 1e-14 {
                    let [s, t, u] = corners;
                    if (s.lm - t.lm).perp_dot(s.lm - u.lm).abs() < 1e-11
                        && (s.uv - t.uv).perp_dot(s.uv - u.uv).abs() < 1e-11
                    {
                        continue;
                    }
                }
                let normal = cross.normalize_or_zero();
                let rot = if normal.dot(original) > 0.01 {
                    Quat::from_rotation_arc(original, normal)
                } else {
                    Quat::IDENTITY
                };
                for (v, (point, _)) in corners.into_iter().zip(result) {
                    changed |= point.distance_squared(v.p) > 1e-8;
                    let n = inv.transform_vector3(rot * v.n).try_normalize()?;
                    dst.indices.push(dst.positions.len() as u32);
                    dst.positions
                        .push(inv.transform_point3(point + plan.origin).to_array());
                    dst.normals.push(n.to_array());
                    dst.uv1.push(v.uv.to_array());
                    if !m.uv2.is_empty() {
                        dst.uv2.push(v.lm.to_array());
                    }
                }
            }
            if dst.indices.len() > 600_000 {
                return None;
            }
        }
    }
    (changed && dst.indices.len() >= m.indices.len()).then_some(dst)
}

pub(super) fn apply(
    ir: &ModelIr,
    parts: &mut [Option<MeshIr>],
    rest: &[Mat4],
    dynamic: &[bool],
) -> Vec<usize> {
    let mut changed = Vec::new();
    let Some(plan) = Plan::for_room(&ir.name.to_ascii_lowercase()) else {
        return changed;
    };
    for (i, src) in ir.meshes.iter().enumerate() {
        let node = &ir.nodes[src.node].name;
        if dynamic[src.node] || node.starts_with("ship") {
            continue;
        }
        let m = parts[i].as_ref().unwrap_or(src);
        if let Some(mesh) = refine(&plan, m, rest[m.node]) {
            changed.push(i);
            parts[i] = Some(mesh);
        }
    }
    changed
}

// Bevels introduce new vertices. Evaluate the shallow contact shadow on
// that final topology. Do not tint the light strips or the window texture.
pub(super) fn shade(
    ir: &ModelIr,
    parts: &[Option<MeshIr>],
    masks: &mut Vec<Option<Vec<[f32; 4]>>>,
    rest: &[Mat4],
    changed: &[usize],
) {
    let Some(plan) = Plan::for_room(&ir.name.to_ascii_lowercase()) else {
        return;
    };
    masks.resize_with(parts.len(), || None);
    for &i in changed {
        let Some(mesh) = &parts[i] else { continue };
        if matches!(mesh.texture.as_deref(), Some("lmi_lite04" | "lts_wind01")) {
            continue;
        }
        let colors = masks[i].get_or_insert_with(|| vec![[1.; 4]; mesh.positions.len()]);
        for (p, color) in mesh.positions.iter().zip(colors) {
            let pos = rest[mesh.node].transform_point3((*p).into()) - plan.origin;
            if active(plan.area, pos, pos) {
                color[3] *= 1. - plan.field(pos).1;
            }
        }
    }
}
