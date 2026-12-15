//! Rooted Undercity vegetation. Reuse the area's walkmesh samples, including
//! their lightmap coordinates. Curvature is built in game space, before wind.
use super::{BASE, Indices, Mesh, PrimitiveTopology, RenderAssetUsages, SWAY, Tuft, Vec2, Vec3};

// Walkmesh samples in a single room can straddle the diagonal gate.
// Match the ground mask in district_surface using each root's game XYZ.
pub(super) fn exterior(tuft: &Tuft) -> bool {
    let [x, y, z] = tuft.position;
    x > 258.0 || y > 210.0 || (x < 180.0 && y > 186.0) || (x + y > 453.0 && z > 2.98)
}

// Same metre-scale basins as marsh_level in odyssey.wesl. Smaller ripples in
// the shoreline are shading detail and don't affect the position of roots.
fn moisture(p: Vec2) -> f32 {
    let x = p.x - 250.0;
    let y = p.y - 200.0;
    0.48 * (0.68 * x + 0.32 * y).sin()
        + 0.31 * (0.46 * y - 0.23 * x).sin()
        + 0.21 * (1.17 * y + 0.92 * x).sin()
}

fn on_terrace(z: f32) -> bool {
    [1.5, 3.0, 3.375].iter().any(|h| (z - h).abs() < 0.003)
}

struct Blades {
    positions: Vec<[f32; 3]>,
    uv: Vec<[f32; 2]>,
    lightmap: Vec<[f32; 2]>,
    roots: Vec<[f32; 3]>,
    sway: Vec<f32>,
    indices: Vec<u32>,
}

impl Blades {
    fn new(count: usize) -> Self {
        let vertices = count * 96;
        Self {
            positions: Vec::with_capacity(vertices),
            uv: Vec::with_capacity(vertices),
            lightmap: Vec::with_capacity(vertices),
            roots: Vec::with_capacity(vertices),
            sway: Vec::with_capacity(vertices),
            indices: Vec::with_capacity(vertices * 2),
        }
    }

    // A strip of paired vertices. The whole strip stays within a single band
    // of the procedural leaf palette, with a spare unit between bands.
    fn strip<const N: usize>(&mut self, root: &Tuft, tone: u8, points: [(Vec3, Vec3, f32); N]) {
        for (i, (p, half_width, height)) in points.into_iter().enumerate() {
            let first = self.positions.len() as u32;
            self.positions
                .extend([(p - half_width).to_array(), (p + half_width).to_array()]);
            let u = f32::from(tone) * 2.0;
            self.uv.extend([[u, height], [u + 1.0, height]]);
            self.roots.extend([root.position; 2]);
            self.lightmap.extend([root.lightmap_uv; 2]);
            let rise = (p.z - root.position[2]).max(0.0);
            self.sway.extend([rise * rise; 2]);
            if i > 0 {
                self.indices
                    .extend([first - 2, first - 1, first, first - 1, first + 1, first]);
            }
        }
    }

    fn plant(&mut self, tuft: &Tuft) {
        let p = Vec3::from_array(tuft.position);
        let level = moisture(p.truncate());
        if level > 0.51 {
            return;
        }
        let mut seed =
            tuft.yaw.to_bits() ^ p.x.to_bits().rotate_left(13) ^ p.y.to_bits().rotate_left(23);
        let mut unit = || {
            seed = seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            (seed >> 8) as f32 / 16_777_216.0
        };
        // Leave the deep pools clear. Keep the crash furrow sparse.
        let delta = p.truncate() - Vec2::new(312.0, 245.0);
        let charred =
            delta.length_squared() < 110.0 && (delta.x * 0.67 - delta.y * 0.74).abs() < 4.1;
        let rush = level > 0.11;
        let lily = !charred && unit() < 0.19;
        let scale = tuft.size * (0.64 + unit() * 0.56) * if charred { 0.45 } else { 1.0 };
        let count = if charred {
            3
        } else if rush {
            25
        } else {
            17
        };
        let origin = p - Vec3::Z * 0.033;
        if on_terrace(p.z) && !charred {
            // Soft footprint across the root ball, just above the flat floor.
            let radius = 0.44 * scale;
            let foot = p + Vec3::Z * 0.009;
            self.strip(
                tuft,
                6,
                [
                    (foot - Vec3::Y * radius, Vec3::X * radius, 0.0),
                    (foot + Vec3::Y * radius, Vec3::X * radius, 1.0),
                ],
            );
        }
        for i in 0..count {
            let angle = tuft.yaw + i as f32 * 2.39996 + unit() * 0.46;
            let dir = Vec2::from_angle(angle).extend(0.0);
            let span = Vec3::Z.cross(dir);
            let broad = lily && i % 2 == 0;
            let outer = unit();
            let height = if rush { 0.52 } else { 0.32 };
            let h = height * scale * (0.6 + unit() * 0.66) * (1.0 - 0.42 * outer);
            let spread = scale * (0.08 + 0.28 * outer);
            let at = origin + dir * outer * 0.118 * scale;
            let bend = spread * dir + span * (unit() - 0.5) * 0.16;
            let w = scale
                * if broad {
                    0.034 + unit() * 0.058
                } else {
                    0.007 + unit() * 0.013
                };
            let twist = dir * (unit() - 0.5);
            let tone = if charred || unit() < 0.14 {
                2
            } else if broad {
                3 + u8::from(tuft.variant == 2)
            } else {
                u8::from(rush || unit() < 0.42)
            };
            let section = |t: f32, width: f32| {
                let lift = if broad {
                    t * (2.4 - 1.76 * t)
                } else {
                    t * (1.86 - 0.94 * t)
                };
                let mid = at + bend * t * t + Vec3::Z * (h * lift);
                (mid, (span + twist * t) * width * w, t)
            };
            if broad {
                self.strip(
                    tuft,
                    tone,
                    [
                        section(0.0, 0.09),
                        section(0.32, 0.61),
                        section(0.61, 1.0),
                        section(0.85, 0.64),
                        section(1.0, 0.018),
                    ],
                );
            } else {
                self.strip(
                    tuft,
                    tone,
                    [
                        section(0.0, 0.72),
                        section(0.36, 1.0),
                        section(0.73, 0.62),
                        section(1.0, 0.016),
                    ],
                );
            }
        }
        // Break up isolated crowns with a fringe of shorter, finer grass.
        // Only fan out on the level terrace floors, away from the trench.
        if !charred && level < 0.46 && on_terrace(p.z) {
            for _ in 0..if level < -0.37 { 1 } else { 3 } {
                let angle = unit() * std::f32::consts::TAU;
                let foot = origin + Vec2::from_angle(angle).extend(0.0) * (0.19 + 0.37 * unit());
                if moisture(foot.truncate()) > 0.43 {
                    continue;
                }
                let height = (0.095 + unit() * 0.17) * scale;
                for j in 0..8 {
                    let dir = Vec2::from_angle(angle + j as f32 * 2.39996).extend(0.0);
                    let width = Vec3::Z.cross(dir) * (0.007 + 0.009 * unit());
                    let a = foot + dir * (0.061 * unit());
                    let h = height * (0.65 + 0.53 * unit());
                    let tip = a + dir * (0.045 + 0.16 * unit()) + Vec3::Z * h;
                    let mid = a.lerp(tip, 0.41) + Vec3::Z * (0.29 * h);
                    self.strip(
                        tuft,
                        if unit() < 0.17 { 2 } else { 0 },
                        [
                            (a, width * 0.61, 0.0),
                            (mid, width, 0.51),
                            (tip, width * 0.015, 1.0),
                        ],
                    );
                }
            }
        }
        if rush && !charred && unit() < 0.38 {
            // Paired, nodding seed spikes above the reeds.
            for i in 0..2 {
                let dir = Vec2::from_angle(tuft.yaw + i as f32 * 2.4).extend(0.0);
                let span = Vec3::Z.cross(dir);
                let h = scale * (0.51 + unit() * 0.29);
                let ear = origin + dir * 0.13 + Vec3::Z * h;
                self.strip(
                    tuft,
                    1,
                    [
                        (origin, span * 0.009, 0.0),
                        (
                            origin + dir * 0.025 + Vec3::Z * h * 0.57,
                            span * 0.008,
                            0.52,
                        ),
                        (ear, span * 0.006, 1.0),
                    ],
                );
                for axis in [dir, span] {
                    let point =
                        |t: f32, w: f32| (ear + (dir * 0.05 + Vec3::Z * 0.135) * t, axis * w, t);
                    self.strip(
                        tuft,
                        5,
                        [
                            point(0.0, 0.007),
                            point(0.37, 0.024),
                            point(0.8, 0.016),
                            point(1.0, 0.002),
                        ],
                    );
                }
            }
        }
    }
}

pub(super) fn mesh(tufts: &[Tuft], colors: Option<&[[f32; 4]]>) -> Mesh {
    let mut blades = Blades::new(tufts.len());
    let mut shading = colors.map(|_| Vec::with_capacity(tufts.len() * 96));
    for (i, tuft) in tufts.iter().enumerate() {
        blades.plant(tuft);
        if let (Some(shading), Some(colors)) = (&mut shading, colors) {
            shading.resize(blades.positions.len(), colors[i]);
        }
    }
    let mut mesh = Mesh::new(
        PrimitiveTopology::TriangleList,
        RenderAssetUsages::RENDER_WORLD,
    )
    .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, blades.positions)
    .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, blades.uv)
    .with_inserted_attribute(Mesh::ATTRIBUTE_UV_1, blades.lightmap)
    .with_inserted_attribute(SWAY, blades.sway)
    .with_inserted_attribute(BASE, blades.roots)
    .with_inserted_indices(Indices::U32(blades.indices));
    if let Some(shading) = shading {
        mesh.insert_attribute(Mesh::ATTRIBUTE_COLOR, shading);
    }
    mesh
}
