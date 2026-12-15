//! Round a shared convex ridge without cutting across a UV chart. Each
//! incident face owns half of a circular fillet. The two halves share a
//! centre line, with the original endpoints pinned to keep junctions closed.
use asset_odyssey::model::MeshIr;
use bevy::prelude::{Mat4, Vec2, Vec3};
use std::collections::HashMap;

type Point = [i32; 3];
type Key = [Point; 2];

fn key(a: Vec3, b: Vec3) -> Key {
    let [x, y] = [a, b].map(|v| (v * 4000.).round().as_ivec3().to_array());
    [x.min(y), x.max(y)]
}

#[derive(Clone, Copy)]
struct Side {
    normal: Vec3,
    interior: Vec3,
    radius: f32,
    length: f32,
    hard: bool,
}

#[derive(Clone, Copy)]
struct Fillet {
    normal: Vec3,
    width: f32,
    radius: f32,
    shift: Vec3,
    trim: f32,
}

impl Fillet {
    fn between(a: Side, b: Side) -> Option<Self> {
        let cos = a.normal.dot(b.normal);
        // Reject smooth transitions, back-to-back sheets and inside corners.
        if !a.hard
            || !b.hard
            || !(-0.42..0.79).contains(&cos)
            || a.normal.dot(b.interior) > -0.35
            || b.normal.dot(a.interior) > -0.35
        {
            return None;
        }
        let len = a.length.min(b.length);
        let room = a.radius.min(b.radius);
        let width = (len * 0.065).min(0.055).min(0.22 * room);
        if width < 0.004 || len > 18.0 {
            return None;
        }
        let normal = (a.normal + b.normal).try_normalize()?;
        let radius = width * ((1. + cos) / (1. - cos)).sqrt();
        let shift = normal * (radius - ((radius * radius + width * width).sqrt()));
        // For either face, the incenter's projection is inside the side.
        // Trim beyond that triangle's two offset boundary intersections.
        let trim = width / room + 0.012;
        Some(Self {
            normal,
            width,
            radius,
            shift,
            trim,
        })
    }
}

#[derive(Clone, Copy)]
struct Face {
    ids: [usize; 3],
    pos: [Vec3; 3],
    normal: Vec3,
    weights: Vec3,
    radius: f32,
}

impl Face {
    fn at(m: &MeshIr, world: Mat4, ids: [usize; 3]) -> Option<Self> {
        let pos = ids.map(|i| world.transform_point3(Vec3::from_array(m.positions[i])));
        let [a, b, c] = pos;
        let lengths = Vec3::new(b.distance(c), c.distance(a), a.distance(b));
        let perimeter = lengths.element_sum();
        let area = (b - a).cross(c - a);
        let radius = area.length() / perimeter;
        if !radius.is_finite() || radius < 0.0001 {
            return None;
        }
        let mut normal = area.try_normalize()?;
        if normal.dot(world.transform_vector3(Vec3::from_array(m.normals[ids[0]]))) < 0. {
            normal = -normal;
        }
        Some(Self {
            ids,
            pos,
            normal,
            weights: lengths / perimeter,
            radius,
        })
    }
    fn sides(&self) -> [Key; 3] {
        [0, 1, 2].map(|i| key(self.pos[i], self.pos[(i + 1) % 3]))
    }
    fn side(&self, i: usize, m: &MeshIr, world: Mat4) -> Side {
        let j = (i + 1) % 3;
        let a = self.pos[i];
        let along = self.pos[j] - a;
        let interior = (self.pos[(i + 2) % 3] - a)
            .reject_from_normalized(along.normalize())
            .normalize_or_zero();
        let hard = [i, j].into_iter().all(|k| {
            let n = world.transform_vector3(Vec3::from_array(m.normals[self.ids[k]]));
            self.normal.dot(n) > 0.94
        });
        Side {
            normal: self.normal,
            interior,
            radius: self.radius,
            length: along.length(),
            hard,
        }
    }
}

fn eligible(m: &MeshIr, rest: &[Mat4], dynamic: &[bool]) -> Option<Mat4> {
    let n = m.positions.len();
    if *dynamic.get(m.node)?
        || m.skin.is_some()
        || m.skinned
        || m.dangly.is_some()
        || m.referenced
        || m.alpha < 0.999
        || m.uv_scroll.is_some()
        || m.transparency_hint != 0
        || m.texture.is_none()
        || m.normals.len() != n
        || m.indices.iter().any(|&i| i as usize >= n)
        || [m.uv1.len(), m.uv2.len()]
            .into_iter()
            .any(|s| s != 0 && s != n)
    {
        return None;
    }
    rest.get(m.node).copied()
}

fn triangles(m: &MeshIr) -> impl Iterator<Item = [usize; 3]> + '_ {
    m.indices
        .as_chunks::<3>()
        .0
        .iter()
        .map(|t| [t[0] as usize, t[1] as usize, t[2] as usize])
}

enum Joint {
    Once(Side),
    Pair(Fillet),
    Skip,
}

pub(super) fn apply(
    original: &[MeshIr],
    parts: &mut [Option<MeshIr>],
    rest: &[Mat4],
    dynamic: &[bool],
) -> (usize, Vec<Option<Vec<[f32; 4]>>>) {
    let mut edges = HashMap::<Key, Joint>::new();
    for (base, part) in original.iter().zip(parts.iter()) {
        let m = part.as_ref().unwrap_or(base);
        let Some(world) = eligible(m, rest, dynamic) else {
            continue;
        };
        for ids in triangles(m) {
            let Some(f) = Face::at(m, world, ids) else {
                continue;
            };
            for (i, k) in f.sides().into_iter().enumerate() {
                let side = f.side(i, m, world);
                edges
                    .entry(k)
                    .and_modify(|j| {
                        *j = match *j {
                            Joint::Once(first) => {
                                Fillet::between(first, side).map_or(Joint::Skip, Joint::Pair)
                            }
                            _ => Joint::Skip,
                        }
                    })
                    .or_insert(Joint::Once(side));
            }
        }
    }
    let mut count = 0;
    let mut masks = vec![None; original.len()];
    for (index, (base, part)) in original.iter().zip(parts.iter_mut()).enumerate() {
        let m = part.as_ref().unwrap_or(base);
        let Some(world) = eligible(m, rest, dynamic) else {
            continue;
        };
        let mut marks = Vec::new();
        let mut out = None;
        for (index, ids) in triangles(m).enumerate() {
            let f = Face::at(m, world, ids);
            let bands = f
                .map(|face| {
                    face.sides().map(|k| match edges.get(&k) {
                        Some(Joint::Pair(profile)) => Some(*profile),
                        _ => None,
                    })
                })
                .unwrap_or([None; 3]);
            let n = bands.iter().flatten().count();
            if let Some(face) = f
                && n != 0
            {
                let dst = out.get_or_insert_with(|| {
                    let mut copy = m.clone();
                    copy.indices.truncate(index * 3);
                    copy
                });
                let mut patch = Patch {
                    marks: &mut marks,
                    src: m,
                    dst,
                    world,
                    inv: world.inverse(),
                    face,
                };
                patch.emit(bands);
                count += n;
            } else if let Some(dst) = &mut out {
                dst.indices.extend(ids.map(|v| v as u32));
            }
        }
        if let Some(ref surface) = out {
            // Only new bevel vertices carry a red component above white.
            // The room shader reads the excess as a reflection mask.
            let mut colors = vec![[1.0; 4]; surface.positions.len()];
            for (id, weight) in marks {
                colors[id as usize][0] += weight;
            }
            masks[index] = Some(colors);
        }
        if out.is_some() {
            *part = out;
        }
    }
    (count / 2, masks)
}

struct Patch<'a> {
    marks: &'a mut Vec<(u32, f32)>,
    src: &'a MeshIr,
    dst: &'a mut MeshIr,
    world: Mat4,
    inv: Mat4,
    face: Face,
}

impl Patch<'_> {
    fn vertex(&mut self, weights: Vec3, offset: Vec3, normal: Vec3) -> u32 {
        let id = self.dst.positions.len() as u32;
        let [a, b, c] = self
            .face
            .ids
            .map(|i| Vec3::from_array(self.src.positions[i]));
        let [x, y, z] = weights.to_array();
        self.dst
            .positions
            .push((a * x + b * y + c * z + self.inv.transform_vector3(offset)).to_array());
        self.dst.normals.push(
            self.inv
                .transform_vector3(normal)
                .normalize_or_zero()
                .to_array(),
        );
        for (src, dst) in [
            (&self.src.uv1, &mut self.dst.uv1),
            (&self.src.uv2, &mut self.dst.uv2),
        ] {
            if !src.is_empty() {
                let [a, b, c] = self.face.ids.map(|i| Vec2::from_array(src[i]));
                dst.push((a * x + b * y + c * z).to_array());
            }
        }
        id
    }

    fn emit(&mut self, bands: [Option<Fillet>; 3]) {
        let f = self.face;
        let ns = f.ids.map(|i| {
            self.world
                .transform_vector3(Vec3::from_array(self.src.normals[i]))
        });
        let center = self.vertex(
            f.weights,
            Vec3::ZERO,
            (ns[0] * f.weights.x + ns[1] * f.weights.y + ns[2] * f.weights.z).normalize_or_zero(),
        );
        // Partition at the incenter. Each inset stays strictly in its own
        // sector, even when two or three sides of the same triangle qualify.
        for (i, band) in bands.into_iter().enumerate() {
            let j = (i + 1) % 3;
            let [a, b] = [i, j].map(|k| f.ids[k] as u32);
            let Some(profile) = band else {
                self.dst.indices.extend([a, b, center]);
                continue;
            };
            let side = f.side(i, self.src, self.world);
            let basis = [Vec3::X, Vec3::Y, Vec3::Z];
            let projected =
                (f.pos[(i + 2) % 3] - f.pos[i]).dot(f.pos[j] - f.pos[i]) / side.length.powi(2);
            let height = (f.pos[(i + 2) % 3] - f.pos[i]).dot(side.interior);
            let cross = (basis[(i + 2) % 3] - basis[i].lerp(basis[j], projected)) / height;
            let tangent = side.interior * profile.width;
            let halfway = (f.normal + profile.normal).normalize();
            let mid = tangent + profile.radius * (halfway - f.normal);
            let mut rows = [[0; 2]; 3];
            for (end, t) in [profile.trim, 1. - profile.trim].into_iter().enumerate() {
                let edge = basis[i].lerp(basis[j], t);
                let inner = edge + cross * profile.width;
                // UVs stay on their own side of a material seam. Sample the
                // edge, then half the original band, then its contact point.
                rows[0][end] = self.vertex(edge, profile.shift, profile.normal);
                rows[1][end] = self.vertex(edge.lerp(inner, 0.5), mid - 0.5 * tangent, halfway);
                rows[2][end] = self.vertex(inner, Vec3::ZERO, f.normal);
                self.marks.push((rows[0][end], 1.0));
                self.marks.push((rows[1][end], 0.65));
            }
            for pair in rows.windows(2) {
                let [l, r] = pair[0];
                let [u, v] = pair[1];
                self.dst
                    .indices
                    .extend([a, l, u, l, r, v, l, v, u, r, b, v]);
            }
            let [l, r] = rows[2];
            self.dst
                .indices
                .extend([a, l, center, l, r, center, r, b, center]);
        }
    }
}
