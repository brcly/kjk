//! Which points of an area the low sun of a remastered room
//! (`room_art::RoomSun`) reaches. The grass asks once, when it is made. The
//! sun and the rooms stand still, so the answer holds until the area unloads.

use bevy::prelude::*;

use crate::light_probes::{Level, Surface};
use crate::viewer::LoadedScene;

/// How far a room's surface can throw its shadow, in metres. A sun 8 degrees
/// high then finds everything up to 12 metres taller than the point.
const REACH: f32 = 90.0;
/// How far a ray starts from its point, so that the ground does not stop it.
const START: f32 = 0.05;
/// How far the drawn ground may lie from the walkmesh, in metres.
const GROUND: f32 = 0.6;
/// How low a cover may lie over the ground and still keep grass away.
const COVER: f32 = 1.8;
/// The rays spread over this much of the sun's height, which softens the
/// edge of a long shadow.
const SPREAD: [f32; 3] = [-0.012, 0.0, 0.012];

/// The solid triangles of an area, gathered once for all of its grass.
pub struct Ground<'a> {
    scene: &'a LoadedScene,
    surfaces: Vec<Surface>,
}

impl<'a> Ground<'a> {
    #[must_use]
    pub fn new(scene: &'a LoadedScene) -> Ground<'a> {
        Ground {
            scene,
            surfaces: surfaces(scene),
        }
    }

    /// Whether nothing lies just above each of `feet`, such as the paving of
    /// a path over a lawn.
    #[must_use]
    pub fn open(&self, feet: &[Vec3]) -> Vec<bool> {
        let (least, most) = feet
            .iter()
            .fold((Vec3::MAX, Vec3::MIN), |(low, high), &at| {
                (low.min(at), high.max(at))
            });
        let level = Level::new(&self.surfaces, (least - 2.0, most + 2.0));
        feet.iter()
            .map(|&at| {
                level
                    .first_hit(at + Vec3::Z * COVER, Vec3::NEG_Z, COVER - 0.04)
                    .is_none()
            })
            .collect()
    }
}

/// The share of the sun that reaches each of `points` (game space), from 0 to
/// 1. All of them are 0 in an area without a sun of its own.
#[must_use]
pub fn shares(ground: &Ground, points: &[Vec3]) -> Vec<f32> {
    let Ground { scene, surfaces } = ground;
    let Some(sun) = scene.images.room_art.sun.as_ref() else {
        return vec![0.0; points.len()];
    };
    if points.is_empty() {
        return Vec::new();
    }
    let way = Vec3::from_array(sun.way).normalize_or_zero();
    let (least, most) = points
        .iter()
        .flat_map(|&at| [at, at + way * REACH])
        .fold((Vec3::MAX, Vec3::MIN), |(low, high), at| {
            (low.min(at), high.max(at))
        });
    let level = Level::new(surfaces, (least - 1.0, most + 1.0));
    let ways = SPREAD.map(|rise| (way + Vec3::Z * rise).normalize());
    let share = |&at: &Vec3| {
        let clear = ways
            .iter()
            .filter(|&&way| level.first_hit(at + way * START, way, REACH).is_none())
            .count();
        clear as f32 / ways.len() as f32
    };
    let started = std::time::Instant::now();
    let workers = std::thread::available_parallelism().map_or(1, usize::from);
    let size = points.len().div_ceil(workers);
    let shares: Vec<f32> = std::thread::scope(|scope| {
        let work: Vec<_> = points
            .chunks(size)
            .map(|chunk| scope.spawn(move || chunk.iter().map(share).collect::<Vec<_>>()))
            .collect();
        work.into_iter()
            .flat_map(|part| part.join().expect("a sun ray worker"))
            .collect()
    });
    info!(
        "low sun: {} points against {} triangles in {:.0} ms, {:.0}% in the sun",
        points.len(),
        surfaces.len(),
        started.elapsed().as_secs_f32() * 1000.0,
        100.0 * shares.iter().sum::<f32>() / points.len() as f32
    );
    shares
}

/// Where a clump of grass stands on the drawn ground.
#[derive(Clone, Copy, Debug)]
pub struct Stand {
    /// Its foot on the ground, in game space.
    pub foot: Vec3,
    /// The ground's normal there.
    pub normal: Vec3,
    /// The share of the low sun at its foot and at its tip.
    pub sun: [f32; 2],
}

/// Puts each of `feet` on the drawn ground under it. The game places its
/// grass on the walkmesh, which lies a little above or below that ground.
/// `tips` are the heights at which the sun is asked for a second time.
#[must_use]
pub fn stands(ground: &Ground, feet: &[Vec3], tips: &[f32]) -> Vec<Stand> {
    let surfaces = &ground.surfaces;
    let (least, most) = feet
        .iter()
        .fold((Vec3::MAX, Vec3::MIN), |(low, high), &at| {
            (low.min(at), high.max(at))
        });
    let level = Level::new(surfaces, (least - 2.0, most + 2.0));
    let grounded: Vec<(Vec3, Vec3)> = feet
        .iter()
        .map(|&at| {
            // The nearest surface, so that a clump inside a stone does not
            // climb on top of it.
            let hit = [Vec3::NEG_Z, Vec3::Z]
                .into_iter()
                .filter_map(|way| {
                    let (surface, distance) = level.first_hit(at, way, GROUND)?;
                    Some((surface, distance, way))
                })
                .min_by(|a, b| a.1.total_cmp(&b.1));
            match hit {
                Some((surface, distance, way)) => {
                    let [a, b, c] = surfaces[surface].corners;
                    let normal = (b - a).cross(c - a).normalize_or(Vec3::Z);
                    (at + way * distance, normal * normal.z.signum())
                }
                None => (at, Vec3::Z),
            }
        })
        .collect();
    lit(ground, grounded, tips)
}

/// The sun at each foot and at its tip, for feet whose ground is known.
#[must_use]
pub fn lit(ground: &Ground, grounded: Vec<(Vec3, Vec3)>, tips: &[f32]) -> Vec<Stand> {
    let points: Vec<Vec3> = grounded
        .iter()
        .zip(tips)
        .flat_map(|(&(foot, normal), &tip)| {
            let clear = foot + (normal + Vec3::Z) * 0.08;
            [clear, clear + Vec3::Z * tip]
        })
        .collect();
    let sun = shares(ground, &points);
    grounded
        .into_iter()
        .zip(sun.as_chunks::<2>().0)
        .map(|((foot, normal), &sun)| Stand { foot, normal, sun })
        .collect()
}

/// The solid triangles of the area's rooms, in game space.
fn surfaces(scene: &LoadedScene) -> Vec<Surface> {
    let mut surfaces = Vec::new();
    for room in &scene.rooms {
        let Some(placed) = room.model.and_then(|model| scene.models.get(model)) else {
            continue;
        };
        let frame = crate::scene::placement(placed);
        for mesh in placed.ir.meshes.iter().filter(|mesh| mesh.skin.is_none()) {
            let Some(texture) = (mesh.texture.as_ref()).and_then(|name| scene.textures.get(name))
            else {
                continue;
            };
            let drawn = crate::surface::surface(
                (mesh.transparency_hint, false),
                mesh.alpha,
                (Some(&texture.facts), &[&texture.facts]),
            );
            if !drawn.is_opaque() {
                continue;
            }
            let node = frame * crate::scene::to_mat4(&placed.ir.nodes[mesh.node].world);
            let corner = |index: u32| {
                let at = mesh.positions.get(index as usize)?;
                Some(node.transform_point3(Vec3::from_array(*at)))
            };
            surfaces.extend(
                mesh.indices
                    .as_chunks::<3>()
                    .0
                    .iter()
                    .filter_map(|&[a, b, c]| {
                        Some(Surface {
                            corners: [corner(a)?, corner(b)?, corner(c)?],
                            uv: [Vec2::ZERO; 3],
                            lightmap: None,
                            texture: None,
                            texture_uv: [Vec2::ZERO; 3],
                            glow: Vec3::ZERO,
                        })
                    }),
            );
        }
    }
    surfaces
}
