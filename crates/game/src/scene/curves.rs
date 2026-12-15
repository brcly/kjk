//! Optional render-only refinement of static room surfaces. Work in the
//! room's coordinates so a cap and its rim agree even across material,
//! smoothing-group, UV and lightmap seams. Never change the source IR.
use asset_odyssey::model::MeshIr;
use bevy::prelude::{Mat4, Vec2, Vec3};
use std::collections::{HashMap, HashSet};

pub(super) fn enabled(name: &str) -> bool {
    let lower = name.to_ascii_lowercase();
    matches!(
        lower.get(..3),
        Some("m01" | "m02" | "m03" | "m04" | "m05" | "m08" | "m09" | "m10" | "m11")
    ) && lower.as_bytes().get(5) == Some(&b'_')
        && std::env::var("KJK_GEOMETRY").as_deref() == Ok("taris")
}

type Point = [i32; 3];
type Edge = [Point; 2];
type Bends = HashMap<Edge, Vec3>;

fn key(p: Vec3) -> Point {
    (p * 2000.).round().as_ivec3().to_array()
}
fn edge(a: Point, b: Point) -> Edge {
    [a.min(b), a.max(b)]
}

struct Part {
    world: Mat4,
    points: Vec<Vec3>,
    keys: Vec<Point>,
    normals: Vec<Vec3>,
}

impl Part {
    fn new(m: &MeshIr, world: Mat4) -> Option<Self> {
        let n = m.positions.len();
        if n == 0
            || m.normals.len() != n
            || m.skin.is_some()
            || m.skinned
            || m.dangly.is_some()
            || m.referenced
            || m.alpha < 0.999
            || m.uv_scroll.is_some()
            || m.indices.iter().any(|&i| i as usize >= n)
            || [m.uv1.len(), m.uv2.len()]
                .into_iter()
                .any(|len| len != 0 && len != n)
        {
            return None;
        }
        let points: Vec<_> = m
            .positions
            .iter()
            .map(|&p| world.transform_point3(Vec3::from_array(p)))
            .collect();
        let keys = points.iter().copied().map(key).collect();
        let normals = m
            .normals
            .iter()
            .map(|&p| {
                world
                    .transform_vector3(Vec3::from_array(p))
                    .normalize_or_zero()
            })
            .collect();
        Some(Self {
            world,
            points,
            keys,
            normals,
        })
    }

    fn edges(&self, [a, b, c]: [usize; 3]) -> [Edge; 3] {
        let [x, y, z] = [a, b, c].map(|i| self.keys[i]);
        [edge(x, y), edge(y, z), edge(z, x)]
    }

    // A curved strip has tangent planes tilting in opposite directions
    // at its two ends. A flat panel or a hard corner lacks this evidence.
    fn bend(&self, a: usize, b: usize) -> Option<Vec3> {
        let chord = self.points[b] - self.points[a];
        let length = chord.length();
        if !(0.035..=3.2).contains(&length) {
            return None;
        }
        let dir = chord / length;
        let [u, v] = [a, b].map(|i| self.normals[i]);
        let cos = u.dot(v);
        if !(0.48..0.996).contains(&cos) {
            return None;
        }
        let (l, r) = (-u.dot(dir), v.dot(dir));
        if l * r <= 0.0 || l.abs().min(r.abs()) < 0.30 * l.abs().max(r.abs()) {
            return None;
        }
        let normal = (u + v).reject_from_normalized(dir).try_normalize()?;
        // Sagitta of the circular arc, projected along the chord.
        let half_cos = ((1. + cos) * 0.5).sqrt();
        let sag = length * (l + r) / (4. * (1. + half_cos));
        (sag.abs() > 0.001 && sag.abs() < 0.085).then_some(normal * sag)
    }
}

fn faces(m: &MeshIr) -> impl Iterator<Item = [usize; 3]> + '_ {
    m.indices
        .as_chunks::<3>()
        .0
        .iter()
        .map(|f| [f[0] as usize, f[1] as usize, f[2] as usize])
}

pub(super) fn refine(meshes: &[MeshIr], rest: &[Mat4], dynamic: &[bool]) -> Vec<Option<MeshIr>> {
    let mut adjacent = HashMap::<Point, Vec<Vec3>>::new();
    let mut parts: Vec<_> = meshes
        .iter()
        .map(|m| {
            if *dynamic.get(m.node)? {
                return None;
            }
            let p = Part::new(m, *rest.get(m.node)?)?;
            for tri in faces(m) {
                let [a, b, c] = tri.map(|i| p.points[i]);
                let Some(n) = (b - a).cross(c - a).try_normalize() else {
                    continue;
                };
                for i in tri {
                    let oriented = if n.dot(p.normals[i]) < 0. { -n } else { n };
                    let entry = adjacent.entry(p.keys[i]).or_default();
                    if entry.len() < 24 && !entry.iter().any(|v| v.dot(oriented) > 0.99998) {
                        entry.push(oriented);
                    }
                }
            }
            Some(p)
        })
        .collect();
    let mut bends = Bends::new();
    for (m, part) in meshes.iter().zip(&mut parts) {
        let Some(p) = part else { continue };
        // One vote per incident plane. Repeated triangles on one side of
        // a quad otherwise tilt the normal, making round columns ripple.
        for (k, n) in p.keys.iter().zip(&mut p.normals) {
            let Some(planes) = adjacent.get(k) else {
                continue;
            };
            let mut candidates = planes.iter().copied().filter(|v| v.dot(*n) > 0.82);
            if let (Some(first), Some(second)) = (candidates.next(), candidates.next()) {
                let smooth = candidates
                    .fold(first + second, |acc, v| acc + v)
                    .normalize_or_zero();
                if smooth.dot(*n) > 0.95 {
                    *n = smooth;
                }
            }
        }
        for [a, b, c] in faces(m) {
            for (i, j) in [(a, b), (b, c), (c, a)] {
                if let Some(bend) = p.bend(i, j) {
                    let offset = bends.entry(edge(p.keys[i], p.keys[j])).or_default();
                    if offset.length_squared() < bend.length_squared() {
                        *offset = bend;
                    }
                }
            }
        }
    }
    // If a thin cap would fold over, withdraw the offending bends from
    // every incident mesh, including those on the other side of a seam.
    for _ in 0..6 {
        let mut bad = HashSet::new();
        let out = meshes
            .iter()
            .zip(&parts)
            .map(|(m, p)| tessellate(m, p.as_ref()?, &bends, &mut bad))
            .collect();
        if bad.is_empty() {
            return out;
        }
        bends.retain(|k, _| !bad.contains(k));
    }
    vec![None; meshes.len()]
}

fn tessellate(m: &MeshIr, p: &Part, bends: &Bends, bad: &mut HashSet<Edge>) -> Option<MeshIr> {
    if !faces(m).any(|t| p.edges(t).iter().any(|e| bends.contains_key(e))) {
        return None;
    }
    let mut out = m.clone();
    out.indices.clear();
    let inv = p.world.transpose();
    for mut tri in faces(m) {
        let edges = p.edges(tri);
        let mut offsets =
            edges.map(|e| inv.transform_vector3(bends.get(&e).copied().unwrap_or(Vec3::ZERO)));
        let count = offsets.iter().filter(|&&v| v != Vec3::ZERO).count();
        if count == 0 {
            out.indices.extend(tri.map(|x| x as u32));
            continue;
        }
        // With one bend, place it on AB. With two, leave BC straight.
        while offsets[0] == Vec3::ZERO || (count == 2 && offsets[1] != Vec3::ZERO) {
            tri.rotate_left(1);
            offsets.rotate_left(1);
        }
        let [a, b, c] = tri.map(|i| Vec3::from_array(m.positions[i]));
        let original = (b - a).cross(c - a);
        for i in tri {
            out.normals[i] = inv
                .transform_vector3(p.normals[i])
                .normalize_or_zero()
                .to_array();
        }
        let start = out.indices.len();
        let mut grid = [[0u32; 5]; 5];
        for (i, row) in grid.iter_mut().enumerate() {
            for (j, cell) in row.iter_mut().take(5 - i).enumerate() {
                if count < 3 && i * j != 0 || count == 1 && j != 0 && j != 4 {
                    continue;
                }
                let ijk = [4 - i - j, i, j];
                if let Some(k) = ijk.iter().position(|&s| s == 4) {
                    *cell = tri[k] as u32;
                    continue;
                }
                let [x, y, z] = ijk.map(|s| s as f32 / 4.);
                let [u, v, w] = offsets;
                let at = a * x + b * y + c * z + 4. * (x * y * u + y * z * v + z * x * w);
                *cell = out.positions.len() as u32;
                out.positions.push(at.to_array());
                let [na, nb, nc] = tri.map(|k| p.normals[k]);
                out.normals.push(
                    inv.transform_vector3(na * x + nb * y + nc * z)
                        .normalize_or_zero()
                        .to_array(),
                );
                for (src, dst) in [(&m.uv1, &mut out.uv1), (&m.uv2, &mut out.uv2)] {
                    if !src.is_empty() {
                        let [s, t, r] = tri.map(|k| Vec2::from_array(src[k]));
                        dst.push((s * x + t * y + r * z).to_array());
                    }
                }
            }
        }
        let mut emit = |a, b, c| out.indices.extend([a, b, c]);
        for i in 0..4 {
            match count {
                1 => emit(grid[i][0], grid[i + 1][0], grid[0][4]),
                2 => {
                    emit(grid[i][0], grid[i + 1][0], grid[0][i + 1]);
                    if i != 0 {
                        emit(grid[i][0], grid[0][i + 1], grid[0][i]);
                    }
                }
                _ => {
                    for j in 0..4 - i {
                        emit(grid[i][j], grid[i + 1][j], grid[i][j + 1]);
                        if i + j < 3 {
                            emit(grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]);
                        }
                    }
                }
            }
        }
        for face in out.indices[start..].as_chunks::<3>().0 {
            let [u, v, w] = [0, 1, 2].map(|k| Vec3::from_array(out.positions[face[k] as usize]));
            if (v - u).cross(w - u).dot(original) <= original.length_squared() * 0.002 {
                bad.extend(edges);
                break;
            }
        }
    }
    Some(out)
}
