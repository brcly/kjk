//! Interpolate the original hand in its neutral pose. Coincident vertices
//! keep separate UVs and bone weights but move together across texture seams.
use super::{MeshIr, PointKey, Vec3, key_of, sculpt};
use std::collections::HashMap;

#[derive(Clone, Copy)]
pub(super) enum Hand {
    Glove,
    Bare,
}

pub(super) fn identify(model: &str, node: &str, count: usize) -> Option<Hand> {
    match (model, node, count) {
        ("pmbil", "larm", 271) | ("pmbil", "rarm", 275) => Some(Hand::Glove),
        ("p_carthba", "larm" | "rarm", 248) => Some(Hand::Bare),
        _ => None,
    }
}

fn ramp(t: f32) -> f32 {
    let s = t.clamp(0., 1.);
    s * s * (3. - 2. * s)
}

impl Hand {
    fn mask(self, p: Vec3) -> f32 {
        let top = match self {
            Self::Glove => 1.018,
            Self::Bare => 1.004,
        };
        ramp((top - p.z) / 0.034) * ramp((p.x.abs() - 0.478) / 0.039)
    }

    // Back of the hand and first finger bends, in bind-space millimetres.
    fn landmarks(self) -> [[f32; 3]; 8] {
        match self {
            Self::Glove => [
                [605., 12., 981.],
                [595., -14., 977.],
                [581., -40., 971.],
                [565., -68., 962.],
                [619., 17., 941.],
                [614., -13., 931.],
                [596., -40., 923.],
                [578., -67., 929.],
            ],
            Self::Bare => [
                [595., -113., 960.],
                [597., -141., 953.],
                [586., -167., 950.],
                [565., -192., 946.],
                [611., -110., 924.],
                [605., -148., 914.],
                [592., -173., 913.],
                [569., -198., 922.],
            ],
        }
    }

    fn relief(self, p: Vec3) -> (f32, f32) {
        let q = Vec3::new(p.x.abs(), p.y, p.z) * 1000.;
        let mut ridge = 0_f32;
        let mut hollow = 0_f32;
        let points = self.landmarks();
        for (i, centre) in points.into_iter().enumerate() {
            let d = q - Vec3::from(centre);
            let (width, length) = if i < 4 { (10.4, 10.8) } else { (8.6, 7.) };
            let r = (d.x / 15.).powi(2) + (d.y / width).powi(2);
            ridge = ridge.max((-r - (d.z / length).powi(2)).exp());
            hollow = hollow.max((-r - ((d.z + length * 0.96) / 2.25).powi(2)).exp());
            if i < 4 {
                let tendon = (d.y - (d.z * 0.14) * (i as f32 - 1.45)) / 4.3;
                ridge += 0.35
                    * (-tendon * tendon
                        - ((d.z - 19.) / 20.).powi(2)
                        - ((d.x + d.z * 0.77) / 13.).powi(2))
                    .exp();
            }
        }
        (ridge, hollow)
    }

    pub(super) fn refine(self, mesh: &mut MeshIr) {
        let original = mesh.positions.clone();
        let keys: Vec<_> = original.iter().copied().map(key_of).collect();
        let mut links = HashMap::<PointKey, Vec<usize>>::new();
        for t in mesh.indices.as_chunks::<3>().0 {
            for k in 0..3 {
                let i = t[k] as usize;
                if self.mask(Vec3::from(original[i])) > 0. {
                    links
                        .entry(keys[i])
                        .or_default()
                        .push(t[(k + 1) % 3] as usize);
                }
            }
        }
        // A short smoothing pass rounds the square cross sections. Use
        // inverse edge lengths so the longer palm edges don't pull tips
        // back towards the wrist. Limit the total movement of any point.
        let mut a: Vec<_> = original.iter().copied().map(Vec3::from).collect();
        let mut b = a.clone();
        for _ in 0..10 {
            for (i, dst) in b.iter_mut().enumerate() {
                let Some(ring) = links.get(&keys[i]) else {
                    continue;
                };
                let p = Vec3::from(original[i]);
                let mut total = 0.;
                let mut delta = Vec3::ZERO;
                for &j in ring {
                    let q = a[j] - a[i];
                    let weight = 1. / q.length().max(0.00025);
                    total += weight;
                    delta += q * weight;
                }
                *dst =
                    p + (a[i] - p + delta * (0.54 * self.mask(p) / total)).clamp_length_max(0.0037);
            }
            std::mem::swap(&mut a, &mut b);
        }
        // Keep volume on the fingertips and on the pad of the thumb.
        let normals = surface_normals(&a, &keys, &mesh.indices);
        for (i, &src) in original.iter().enumerate() {
            let p = Vec3::from(src);
            let mask = self.mask(p);
            if mask <= 0. {
                continue;
            }
            let Some(n) = normals.get(&keys[i]) else {
                continue;
            };
            let normal = n.normalize_or_zero();
            let inflation = 0.00042 + 0.00067 * ramp((0.958 - p.z) / 0.031);
            let delta = a[i] - p + normal * inflation * mask;
            mesh.positions[i] = (p + delta).to_array();
        }
        // Reduce the local displacement at narrow triangles until the
        // original winding is retained, including on duplicate vertices.
        for _ in 0..14 {
            let mut affected = std::collections::HashSet::new();
            for t in mesh.indices.as_chunks::<3>().0 {
                let area = |points: &[[f32; 3]]| {
                    let [a, b, c] = std::array::from_fn(|k| Vec3::from(points[t[k] as usize]));
                    (b - a).cross(c - a)
                };
                let old = area(&original);
                if old.dot(area(&mesh.positions)) < 0.24 * old.length_squared() {
                    affected.extend(t.iter().map(|&i| keys[i as usize]));
                }
            }
            if affected.is_empty() {
                break;
            }
            for (i, q) in mesh.positions.iter_mut().enumerate() {
                if affected.contains(&keys[i]) {
                    *q = Vec3::from(*q)
                        .lerp(Vec3::from(original[i]), 0.52)
                        .to_array();
                }
            }
        }
        sculpt(mesh, 0.00225, |p| {
            let mask = self.mask(p);
            if mask == 0. {
                return (Vec3::ZERO, 0.);
            }
            let (rise, crease) = self.relief(p);
            let height = (rise * 0.00192 - crease * 0.00048) * mask;
            (Vec3::new(p.x.signum(), 0., 0.25) * height, mask * 0.82)
        });
    }

    pub(super) fn normals(self, mesh: &mut MeshIr) {
        let keys: Vec<_> = mesh.positions.iter().copied().map(key_of).collect();
        let p: Vec<_> = mesh.positions.iter().copied().map(Vec3::from).collect();
        let normals = surface_normals(&p, &keys, &mesh.indices);
        for (i, n) in mesh.normals.iter_mut().enumerate() {
            let mask = self.mask(p[i]);
            if mask == 0. {
                continue;
            }
            let authored = Vec3::from(*n);
            let Some(surface) = normals.get(&keys[i]).and_then(|v| v.try_normalize()) else {
                continue;
            };
            *n = authored
                .lerp(surface, mask * 0.965)
                .try_normalize()
                .unwrap_or(authored)
                .to_array();
        }
    }

    pub(super) fn tag(self, p: Vec3, cavity: f32, previous: [f32; 4]) -> [f32; 4] {
        let influence = self.mask(p);
        let code = match self {
            Self::Glove => -32.,
            Self::Bare => -34.,
        };
        let mut tag = previous;
        tag[1] = code - 0.25 * influence;
        if influence > 0. {
            let (ridge, crease) = self.relief(p);
            tag[0] = cavity;
            tag[2] = 1. + 0.32 * ridge - 0.56 * crease;
        }
        tag
    }
}

fn surface_normals(p: &[Vec3], keys: &[PointKey], indices: &[u32]) -> HashMap<PointKey, Vec3> {
    let mut normals = HashMap::new();
    for t in indices.as_chunks::<3>().0 {
        let [a, b, c] = std::array::from_fn(|i| p[t[i] as usize]);
        let g = (b - a).cross(c - a).normalize_or_zero();
        for &id in t {
            *normals.entry(keys[id as usize]).or_insert(Vec3::ZERO) += g;
        }
    }
    normals
}
