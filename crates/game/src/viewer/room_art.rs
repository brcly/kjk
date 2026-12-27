//! Opt-in development preview of an authored room section. Work on the
//! viewer's model only. Collision and gameplay use the untouched resources.
use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};

use asset_odyssey::anim::{AnimationIr, NodeTrack};
use asset_odyssey::model::{MeshIr, ModelIr, NodeIr, invert_rigid, matrix};
use asset_odyssey::texture::TextureIr;
use bevy::math::{Vec3, Vec4};
use serde::Deserialize;
use vfs::resolver::Resolver;

mod bundle;
mod finishes;
mod packed;
pub(crate) mod pixels;
pub(crate) use packed::unpack;

pub(super) use bundle::Library;

/// Optional local planning data. Bounds use the same model frame as the
/// cut test below. No mesh or texture payload goes into the report.
pub fn survey(scene: &super::LoadedScene, selection: &str) -> serde_json::Value {
    let rooms = scene
        .rooms
        .iter()
        .filter_map(|room| {
            if selection != "*" && !selection.eq_ignore_ascii_case(&room.name) {
                return None;
            }
            let index = room.model?;
            let placed = scene
                .original_art
                .get(&index)
                .or_else(|| scene.models.get(index))?;
            let model = &placed.ir;
            // An animatable node can still be stationary. Check actual
            // bindings, including a parent's motion and script-driven clips.
            let mut keyed = BTreeSet::new();
            for fx in scene.own_fx.iter().filter(|f| f.model == index) {
                for clip in fx.plays.clips() {
                    for (i, track) in clip.bind(model).into_iter().enumerate() {
                        let Some(t) = track else { continue };
                        // Some room loops key the root at rest. Translation
                        // keys are offsets and q and -q describe the same turn.
                        let keys = &clip.tracks[t];
                        let rest = model.nodes[i].rotation;
                        let moved = keys
                            .positions
                            .iter()
                            .any(|(_, p)| p.iter().any(|x| x.abs() > 1e-5));
                        let turned = keys.orientations.iter().any(|(_, q)| {
                            [1.0, -1.0]
                                .iter()
                                .all(|sign| (0..4).any(|j| (q[j] - sign * rest[j]).abs() > 1e-5))
                        });
                        if moved || turned {
                            keyed.insert(i);
                        }
                    }
                }
            }
            let meshes = model
                .meshes
                .iter()
                .filter(|mesh| !mesh.indices.is_empty())
                .map(|mesh| survey_mesh(model, mesh, &keyed))
                .collect::<Vec<_>>();
            Some(
                serde_json::json!({"room": room.name, "position": placed.offset, "meshes": meshes}),
            )
        })
        .collect::<Vec<_>>();
    serde_json::json!({"module": scene.name, "rooms": rooms})
}

fn survey_mesh(model: &ModelIr, mesh: &MeshIr, keyed: &BTreeSet<usize>) -> serde_json::Value {
    let node = &model.nodes[mesh.node];
    let moving = std::iter::successors(Some(mesh.node), |&i| model.nodes[i].parent)
        .take(model.nodes.len())
        .any(|i| keyed.contains(&i));
    let mut low = [f32::INFINITY; 3];
    let mut high = [f32::NEG_INFINITY; 3];
    for &i in &mesh.indices {
        let [x, y, z] = mesh.positions[i as usize];
        for axis in 0..3 {
            let [a, b, c, d] = node.world[axis];
            let v = a * x + b * y + c * z + d;
            low[axis] = low[axis].min(v);
            high[axis] = high[axis].max(v);
        }
    }
    serde_json::json!({
        "node": node.name, "texture": mesh.texture, "low": low, "high": high,
        "triangles": mesh.indices.len() / 3,
        "static_candidate": !moving && !mesh.skinned && mesh.dangly.is_none(),
    })
}

/// Keep single-section previews working alongside module-scoped packs.
pub(super) fn manifest(root: &Path, module: &str, model: &str) -> Option<PathBuf> {
    if !root.is_dir() {
        return (root.file_stem()? == model).then(|| root.to_owned());
    }
    let safe = |s: &str| !s.is_empty() && s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_');
    if !safe(module) || !safe(model) {
        return None;
    }
    let file = root.join(module).join(format!("{model}.json"));
    if file.is_file() {
        return Some(file);
    }
    let packed = file.with_extension("kjroom");
    packed.is_file().then_some(packed)
}

pub(super) fn unique_prop<'a>(
    rooms: &'a [([f32; 3], Vec<Furniture>)],
    template: &str,
    position: [f32; 3],
) -> Option<&'a Furniture> {
    let mut matches = rooms.iter().flat_map(|(origin, props)| {
        let local = std::array::from_fn(|i| position[i] - origin[i]);
        props.iter().filter(move |p| p.matches(template, local))
    });
    let only = matches.next()?;
    if matches.next().is_some() {
        bevy::log::warn!("Ambiguous room art for {template} at {position:?}, keeping original");
        return None;
    }
    Some(only)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Section {
    version: u32,
    module: String,
    room: String,
    // Room-local bounds. A shared mesh may also cover unrelated walls.
    low: [f32; 3],
    high: [f32; 3],
    // Expected number of triangles wholly inside the section per node.
    cuts: BTreeMap<String, usize>,
    surfaces: Vec<Surface>,
    #[serde(default)]
    window_light: Option<WindowLight>,
    #[serde(default)]
    sun: Option<RoomSun>,
    #[serde(default)]
    mood: Option<Mood>,
    #[serde(default)]
    bounce: Vec<Bounce>,
    #[serde(default)]
    furniture: Vec<Furniture>,
    #[serde(default)]
    traffic: Option<Traffic>,
    #[serde(default)]
    plants: Vec<Plants>,
    /// Whether the room blocks light although it has no floor, such as a
    /// house that the player only sees from outside.
    #[serde(default)]
    solid: bool,
}

/// Clumps of grass that the room file adds to the original's, such as the
/// grass that hangs from a cliff's lip.
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Plants {
    /// The lightmap that `Plant::lightmap_uv` reads.
    pub lightmap: Option<String>,
    /// Whether they only fill ground that the original left without grass.
    /// A clump close to one of the original's is then left out.
    #[serde(default)]
    pub fill: bool,
    pub clumps: Vec<Plant>,
}

/// One clump: its foot, the ground's normal, its size, its kind (the
/// grass's own numbers, `game_grass`) and its place in the lightmap.
#[derive(Clone, Copy, Debug, Deserialize)]
pub struct Plant {
    pub foot: [f32; 3],
    pub normal: [f32; 3],
    pub size: f32,
    pub kind: u8,
    pub lightmap_uv: [f32; 2],
}

impl Plant {
    fn valid(&self) -> bool {
        self.foot.iter().all(|v| v.abs() < 10_000.0)
            && (Vec3::from_array(self.normal).length() - 1.0).abs() < 0.02
            && (0.05..=4.0).contains(&self.size)
            && self.kind < 8
            && self.lightmap_uv.iter().all(|v| v.is_finite())
    }
}

/// Distant vehicles that repeat one timetable for as long as the room is
/// loaded. They are scenery only, without collision or game objects.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Traffic {
    /// The length of the timetable. It starts again at the first key.
    seconds: f32,
    movers: Vec<Mover>,
}

/// One vehicle. Its surfaces are modelled around their own origin.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Mover {
    surfaces: Vec<Surface>,
    keys: Vec<MoverKey>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct MoverKey {
    /// Seconds into the timetable.
    at: f32,
    /// Room-local position.
    place: [f32; 3],
    /// Unit rotation as x, y, z, w.
    turn: [f32; 4],
}

impl Traffic {
    fn valid(&self) -> bool {
        (1.0..=3600.0).contains(&self.seconds)
            && (1..=64).contains(&self.movers.len())
            && self.movers.iter().all(|mover| {
                !mover.surfaces.is_empty()
                    && mover.surfaces.iter().all(|s| s.detail.is_none())
                    && (1..=512).contains(&mover.keys.len())
                    && mover.keys.is_sorted_by(|a, b| a.at < b.at)
                    && mover.keys.iter().all(|key| {
                        (0.0..=self.seconds).contains(&key.at)
                            && key.place.iter().all(|v| v.abs() < 10_000.0)
                            && (0.98..1.02).contains(&key.turn.iter().map(|v| v * v).sum::<f32>())
                    })
            })
    }

    /// Add the vehicles as nodes and their timetable as a looping room clip,
    /// so that they move exactly as a room's original animated pieces do.
    fn apply(self, model: &mut ModelIr) {
        let scale = if model.animation_scale.abs() > 1e-6 {
            model.animation_scale
        } else {
            1.0
        };
        let mut tracks = Vec::new();
        for (index, mover) in self.movers.into_iter().enumerate() {
            let (rest, turn) = (mover.keys[0].place, mover.keys[0].turn);
            let name = format!("room_traffic_{index}");
            let node = model.nodes.len();
            model.nodes.push(NodeIr {
                name: name.clone(),
                parent: None,
                translation: rest,
                rotation: turn,
                world: matrix(rest, turn),
                animated: true,
            });
            model
                .meshes
                .extend(mover.surfaces.into_iter().map(|s| s.mesh(node)));
            tracks.push(NodeTrack {
                node: name,
                // Clips hold offsets from the rest position.
                positions: (mover.keys.iter())
                    .map(|key| {
                        let offset =
                            std::array::from_fn(|axis| (key.place[axis] - rest[axis]) / scale);
                        (key.at, offset)
                    })
                    .collect(),
                orientations: mover.keys.iter().map(|key| (key.at, key.turn)).collect(),
            });
        }
        model.animations.push(AnimationIr {
            name: "animloop_traffic".into(),
            length: self.seconds,
            transition: 0.0,
            root: None,
            tracks,
            settings: Vec::new(),
            events: Vec::new(),
        });
    }
}

/// Diffuse return from a nearby fitting, sampled by moving models only.
/// Positions are local to the room until its entire section is accepted.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Bounce {
    pub at: [f32; 3],
    pub radius: f32,
    pub rgb: [f32; 3],
}

/// Low sunlight for an indoor module that has windows but no sun of its own.
/// The room's own walls and the city outside cast its shadows.
#[derive(Clone, Copy, Debug, PartialEq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RoomSun {
    /// The way towards the sun, in module coordinates.
    pub way: [f32; 3],
    /// Linear colour, including its strength.
    pub rgb: [f32; 3],
    /// The share of the usual sun haze it raises in the air, from 0 to 16.
    #[serde(default = "RoomSun::usual_air")]
    pub air: f32,
    /// How far from the camera that haze reaches, in metres. A short reach
    /// keeps the shafts indoors and leaves the view outside clear. Zero
    /// keeps the usual reach.
    #[serde(default)]
    pub reach: f32,
    /// The plane of the glass: its outward normal in module coordinates and
    /// its distance along that normal, in metres. Haze stops there, so the
    /// view outside stays clear, and the shafts also show from the side.
    /// Zeros leave it out.
    #[serde(default)]
    pub glass: [f32; 4],
}

impl RoomSun {
    fn usual_air() -> f32 {
        1.0
    }

    fn valid(&self) -> bool {
        self.way.iter().chain(&self.rgb).all(|v| v.is_finite())
            && self.way.iter().map(|v| v * v).sum::<f32>() > 1e-4
            && self.rgb.iter().all(|v| (0.0..=16.0).contains(v))
            && (0.0..=16.0).contains(&self.air)
            && (self.reach == 0.0 || (4.0..=200.0).contains(&self.reach))
            && self.glass.iter().all(|v| v.is_finite())
            && (self.glass == [0.0; 4] || {
                let [x, y, z, _] = self.glass;
                (Vec3::new(x, y, z).length() - 1.0).abs() < 1e-3
            })
    }

    /// The glass as a plane in Bevy's space: its normal and its distance.
    #[must_use]
    pub fn glass_plane(&self) -> Vec4 {
        let [x, y, z, at] = self.glass;
        Vec4::new(x, z, -y, at)
    }

    /// The direction in Bevy's space, and the colour.
    #[must_use]
    pub fn light(&self) -> (Vec3, Vec3) {
        let [x, y, z] = self.way;
        (
            Vec3::new(x, z, -y).normalize_or_zero(),
            Vec3::from_array(self.rgb),
        )
    }
}

/// A place whose light and air change as the camera comes near, such as the
/// red haze of Juhani's grove. The sky, the sunlight and the haze all change
/// together (`game_render::mood`). Only the drawn view changes.
#[derive(Clone, Debug, PartialEq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Mood {
    /// The middle of the place on the ground, in module coordinates.
    pub at: [f32; 3],
    /// The mood is whole within `inner` metres of the middle and gone past
    /// `outer` metres.
    pub inner: f32,
    pub outer: f32,
    /// How far above the ground the haze thins to a third, in metres.
    pub height: f32,
    /// How dense the haze is in the place, per metre.
    pub density: f32,
    /// How dense the haze of the land outside is while the camera is in the
    /// place, per metre.
    pub distance: f32,
    /// The linear colour of the haze away from the sun, and towards it.
    pub haze: [f32; 3],
    pub glow: [f32; 3],
    /// What the light on every surface is multiplied by.
    pub shade: [f32; 3],
    /// The linear colours that the sky's dark, middle and bright parts take.
    pub sky: [[f32; 3]; 3],
    /// The tag of a creature. The mood lasts only while that creature lives
    /// and stands in the area.
    #[serde(default)]
    pub creature: Option<String>,
}

impl Mood {
    fn valid(&self) -> bool {
        self.at.iter().all(|v| v.abs() < 10_000.0)
            && self.inner >= 0.0
            && self.inner < self.outer
            && self.outer <= 500.0
            && (0.5..=200.0).contains(&self.height)
            && [self.density, self.distance]
                .iter()
                .all(|v| (0.0..=1.0).contains(v))
            && [self.haze, self.glow, self.shade]
                .iter()
                .chain(&self.sky)
                .flatten()
                .all(|v| (0.0..=16.0).contains(v))
    }
}

/// The middle of three paired ports along Y, in module coordinates.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct WindowLight {
    pub model: String,
    pub nodes: [String; 3],
    pub center: [f32; 3],
    pub pitch: f32,
}

/// Each replacement stays attached to an existing prop. Resolve by
/// template and room-local anchor, never by the order of the game's objects.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Furniture {
    template: String,
    anchors: Vec<[f32; 3]>,
    /// Keep the complete local probe on a fixture visible from a long way off.
    #[serde(default)]
    pub(super) probe_lit: bool,
    #[serde(default)]
    surfaces: Vec<Surface>,
    rig: Option<Rig>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Rig {
    model: String,
    parts: BTreeMap<String, RigidPart>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct RigidPart {
    triangles: usize,
    surfaces: Vec<Surface>,
}

impl Furniture {
    pub(super) fn matches(&self, template: &str, position: [f32; 3]) -> bool {
        self.template.eq_ignore_ascii_case(template)
            && self.anchors.iter().any(|anchor| {
                anchor
                    .iter()
                    .zip(position)
                    .all(|(a, b)| (a - b).abs() < 0.025)
            })
    }

    fn surfaces(&self) -> impl Iterator<Item = &Surface> {
        self.surfaces.iter().chain(
            self.rig
                .iter()
                .flat_map(|rig| rig.parts.values().flat_map(|part| &part.surfaces)),
        )
    }

    pub(super) fn replace(&self, model: &mut ModelIr, allow_static: bool) -> bool {
        if let Some(rig) = &self.rig {
            if !rig.apply(model) {
                bevy::log::warn!("Skipping incompatible room art for {}", self.template);
                return false;
            }
            bevy::log::info!("Attached room art to {} on {}", self.template, model.name);
        } else if allow_static {
            let node = static_node(model);
            model.meshes = self
                .surfaces
                .iter()
                .cloned()
                .map(|s| s.mesh(node))
                .collect();
        } else {
            return false;
        }
        true
    }
}

impl Rig {
    fn apply(&self, model: &mut ModelIr) -> bool {
        if !self.model.eq_ignore_ascii_case(&model.name) {
            return false;
        }
        // Validate every binding before editing the placed copy. Retain
        // unrelated meshes (including the door's transition plane).
        let mut bindings = BTreeMap::new();
        for (name, part) in &self.parts {
            let Some(node) = model.node_index(name) else {
                return false;
            };
            let mut count = 0;
            for mesh in model.meshes.iter().filter(|m| m.node == node) {
                if mesh.skinned || mesh.dangly.is_some() || mesh.referenced {
                    return false;
                }
                count += mesh.indices.len() / 3;
            }
            if count != part.triangles || bindings.insert(node, part).is_some() {
                return false;
            }
        }
        model.meshes.retain(|m| !bindings.contains_key(&m.node));
        for (node, part) in bindings {
            // Blender exports a closed assembly in model space. Undo the
            // entire rest hierarchy once so parent and child clips both work.
            let inverse = invert_rigid(&model.nodes[node].world);
            let local = |[x, y, z]: [f32; 3], w: f32| {
                std::array::from_fn(|i| {
                    let [a, b, c, d] = inverse[i];
                    a * x + b * y + c * z + d * w
                })
            };
            for surface in &part.surfaces {
                let mut mesh = surface.clone().mesh(node);
                for p in &mut mesh.positions {
                    *p = local(*p, 1.0);
                }
                for n in &mut mesh.normals {
                    *n = local(*n, 0.0);
                }
                model.meshes.push(mesh);
            }
        }
        true
    }
}

/// Model and mesh indices are local to one loaded scene.
#[derive(Default)]
pub struct Assets {
    pub sun: Option<RoomSun>,
    /// In game space.
    pub mood: Option<Mood>,
    pub(crate) bounce: Vec<Bounce>,
    /// The added grass by the number of its room's model, in game space.
    pub plants: Vec<(usize, Plants)>,
    pub(crate) probe_lit: BTreeSet<usize>,
    /// The numbers of the models of rooms that block light without a floor.
    pub solid: BTreeSet<usize>,
    pub detail: BTreeMap<usize, BTreeMap<usize, Detail>>,
    pub textures: BTreeSet<String>,
    /// The headless viewer can load before logging starts. Report failures
    /// at scene spawn as well as in the scene facts.
    pub warnings: Vec<String>,
}

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Detail {
    pub key: String,
    pub low: [f32; 3],
    pub high: [f32; 3],
    pub triangles: usize,
    #[serde(skip)]
    pub file: PathBuf,
}

#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
struct Surface {
    #[serde(default)]
    detail: Option<Detail>,
    texture: String,
    lightmap: Option<String>,
    #[serde(default)]
    glow: [f32; 3],
    positions: Vec<[f32; 3]>,
    normals: Vec<[f32; 3]>,
    uv: Vec<[f32; 2]>,
    #[serde(default)]
    uv2: Vec<[f32; 2]>,
    indices: Vec<u32>,
}

impl Surface {
    fn valid(&self) -> bool {
        let count = self.positions.len();
        count > 0
            && self.normals.len() == count
            && self.uv.len() == count
            && self.uv2.len() == if self.lightmap.is_some() { count } else { 0 }
            && !self.indices.is_empty()
            && self.indices.len().is_multiple_of(3)
            && self.indices.iter().all(|&i| (i as usize) < count)
            && self.positions.iter().flatten().all(|x| x.abs() < 10_000.0)
            && self
                .normals
                .iter()
                .all(|n| (0.98..1.02).contains(&n.iter().map(|x| x * x).sum::<f32>()))
            && self
                .uv
                .iter()
                .chain(&self.uv2)
                .flatten()
                .all(|x| x.is_finite())
            && self.glow.iter().all(|v| (0.0..=16.0).contains(v))
    }

    fn mesh(self, node: usize) -> MeshIr {
        MeshIr {
            node,
            positions: self.positions,
            normals: self.normals,
            uv1: self.uv,
            uv2: self.uv2,
            indices: self.indices,
            texture: Some(self.texture),
            lightmap: self.lightmap,
            transparency_hint: 0,
            skinned: false,
            shadow: self.glow == [0.0; 3],
            self_illum: self.glow,
            alpha: 1.0,
            ambient: [1.0; 3],
            diffuse: [1.0; 3],
            uv_scroll: None,
            skin: None,
            dangly: None,
            referenced: false,
        }
    }
}

/// Independent work for one room, prepared on its existing loader thread.
/// The scene still assigns model indices and commits the edits in area order.
pub(super) struct Prepared {
    path: PathBuf,
    section: Section,
    edits: Vec<(usize, Vec<u32>)>,
    images: BTreeMap<String, TextureIr>,
}

impl Prepared {
    /// Whether the room gains a looping clip of its own.
    pub(super) fn moves(&self) -> bool {
        self.section.traffic.is_some()
    }
}

pub(super) fn prepare(
    manifest: bundle::Manifest,
    module: &str,
    resolver: &Resolver,
    model: &ModelIr,
    pixels: &pixels::Pixels,
) -> Result<Prepared, String> {
    let path = manifest.path;
    let mut section: Section = {
        let data = std::fs::read(&path).map_err(|e| e.to_string())?;
        if path.extension().is_some_and(|ext| ext == "kjroom") {
            let data = unpack(data, 256 * 1024 * 1024)?;
            packed::decode(&data, manifest.digest)?
        } else {
            serde_json::from_slice(&data).map_err(|e| e.to_string())?
        }
    };
    if section.version != 1
        || section.module != module
        || section.room != model.name
        // A section may bring only a sun and keep all of the original room.
        || section.surfaces.is_empty() != section.cuts.is_empty()
        || (section.surfaces.is_empty() && section.sun.is_none() && section.plants.is_empty())
        || section.plants.iter().flat_map(|p| &p.clumps).any(|plant| !plant.valid())
        || section.bounce.len() > 64
        || section.bounce.iter().any(|b| {
            !(0.05..=12.0).contains(&b.radius)
                || !b.rgb.iter().all(|v| (0.0..=1.0).contains(v))
                || !(0..3).all(|i| (section.low[i]..=section.high[i]).contains(&b.at[i]))
        })
        || section.window_light.as_ref().is_some_and(|w| {
            !(1.0..=30.0).contains(&w.pitch) || !w.center.iter().all(|v| v.abs() < 10_000.0)
        })
        || section.sun.as_ref().is_some_and(|sun| !sun.valid())
        || section.mood.as_ref().is_some_and(|mood| !mood.valid())
        || section.traffic.as_ref().is_some_and(|t| !t.valid())
        || !(0..3).all(|i| section.low[i] < section.high[i])
    {
        return Err("incompatible room art manifest".into());
    }
    let mut pending = std::mem::take(&mut section.cuts);
    let mut edits = Vec::new();
    for (index, mesh) in model.meshes.iter().enumerate() {
        let node = &model.nodes[mesh.node];
        let Some(expected) = pending.remove(&node.name) else {
            continue;
        };
        let inside = |&i: &u32| {
            let [x, y, z] = mesh.positions[i as usize];
            (0..3).all(|axis| {
                let [a, b, c, d] = node.world[axis];
                (section.low[axis]..=section.high[axis]).contains(&(a * x + b * y + c * z + d))
            })
        };
        let mut kept = Vec::new();
        for face in mesh.indices.as_chunks::<3>().0 {
            if !face.iter().all(inside) {
                kept.extend_from_slice(face);
            }
        }
        let removed = (mesh.indices.len() - kept.len()) / 3;
        // A mesh that sways can only go as a whole.
        let sways = mesh.dangly.is_some() && !kept.is_empty();
        if removed != expected || removed == 0 || mesh.skinned || sways {
            return Err(format!(
                "{} does not match the section layout ({removed} triangles)",
                node.name
            ));
        }
        edits.push((index, kept));
    }
    if !pending.is_empty() {
        return Err(format!("missing room nodes {pending:?}"));
    }
    let mut checked = BTreeSet::new();
    for prop in &section.furniture {
        if prop.surfaces.is_empty() != prop.rig.is_some()
            || prop.rig.as_ref().is_some_and(|rig| {
                rig.parts.is_empty()
                    || rig
                        .parts
                        .values()
                        .any(|p| p.triangles == 0 || p.surfaces.is_empty())
            })
            || prop.anchors.is_empty()
            || prop.surfaces().any(|s| s.lightmap.is_some())
        {
            return Err(format!("invalid furniture for {}", prop.template));
        }
    }
    let props = section.furniture.iter().flat_map(Furniture::surfaces);
    let movers = section.traffic.iter().flat_map(|t| &t.movers);
    let vehicles = movers.flat_map(|mover| &mover.surfaces);
    for part in section.surfaces.iter().chain(props).chain(vehicles) {
        if !part.valid() {
            return Err(format!("invalid surface {}", part.texture));
        }
        checked.insert(part.texture.clone());
        checked.extend(part.lightmap.iter().cloned());
    }
    let mut images = BTreeMap::new();
    for name in &checked {
        let tex =
            super::texture(resolver, name).ok_or_else(|| format!("missing room texture {name}"))?;
        images.insert(name.clone(), pixels.share(&checked, name, tex));
    }
    Ok(Prepared {
        path,
        section,
        edits,
        images,
    })
}

pub(super) fn apply(
    prepared: Prepared,
    model: &mut ModelIr,
    window_available: bool,
    validated: &mut pixels::Validated,
    (assets, index, origin): (&mut Assets, usize, [f32; 3]),
) -> Result<(Vec<Furniture>, Option<WindowLight>), String> {
    let Prepared {
        path,
        section,
        edits,
        images,
    } = prepared;
    if !window_available && section.window_light.is_some() {
        return Err("only one exterior window rig is supported per module".into());
    }
    if assets.sun.is_some() && section.sun.is_some() {
        return Err("only one sun is supported per module".into());
    }
    assets.sun = assets.sun.or(section.sun);
    if assets.mood.is_some() && section.mood.is_some() {
        return Err("only one mood is supported per module".into());
    }
    if let Some(mut mood) = section.mood {
        mood.at = std::array::from_fn(|i| mood.at[i] + origin[i]);
        assets.mood = Some(mood);
    }
    // Commit only after every cut and replacement has been validated.
    for mut b in section.bounce {
        b.at = std::array::from_fn(|i| b.at[i] + origin[i]);
        assets.bounce.push(b);
    }
    for mut plants in section.plants {
        for plant in &mut plants.clumps {
            plant.foot = std::array::from_fn(|i| plant.foot[i] + origin[i]);
        }
        assets.plants.push((index, plants));
    }
    if section.solid {
        assets.solid.insert(index);
    }
    assets.textures.extend(images.keys().cloned());
    validated.images.extend(images);
    for (i, kept) in edits {
        model.meshes[i].indices = kept;
    }
    model.meshes.retain(|m| !m.indices.is_empty());
    let node = static_node(model);
    for mut surface in section.surfaces {
        if let Some(mut detail) = surface.detail.take()
            && surface.lightmap.is_some()
            && surface.glow == [0.0; 3]
            && detail.key.len() == 64
            && detail.key.bytes().all(|c| c.is_ascii_hexdigit())
            && (1..=100_000).contains(&detail.triangles)
            && (0..3).all(|i| {
                detail.low[i] <= detail.high[i]
                    && detail.low[i].abs() < 10000.0
                    && detail.high[i].abs() < 10000.0
            })
        {
            detail.file = path
                .with_file_name("detail")
                .join(format!("{}.bin", detail.key));
            assets
                .detail
                .entry(index)
                .or_default()
                .insert(model.meshes.len(), detail);
        }
        model.meshes.push(surface.mesh(node));
    }
    if let Some(traffic) = section.traffic {
        traffic.apply(model);
    }
    bevy::log::info!("Loaded room art for {}/{}", section.module, model.name);
    Ok((section.furniture, section.window_light))
}

/// Adds the main directions of the light that a pack holds beside its light
/// textures. The picture `<light texture>_dir` stores a direction in the
/// engine's axes as colour, and how much of the light comes from there as
/// alpha.
pub(super) fn add_directions(
    resolver: &Resolver,
    models: &[super::Placed],
    assets: &Assets,
    textures: &mut BTreeMap<String, TextureIr>,
) {
    let lightmaps: BTreeSet<&String> = (models.iter())
        .flat_map(|placed| &placed.ir.meshes)
        .filter_map(|mesh| mesh.lightmap.as_ref())
        .filter(|name| assets.textures.contains(*name))
        .collect();
    for name in lightmaps {
        if let Some(mut ways) = super::texture(resolver, &format!("{name}_dir")) {
            ways.facts.clamp = true;
            textures.insert(format!("{name}{}", super::DIR_LIGHTMAP_SUFFIX), ways);
        }
    }
}

fn static_node(model: &mut ModelIr) -> usize {
    let node = model.nodes.len();
    let rotation = [0.0, 0.0, 0.0, 1.0];
    model.nodes.push(NodeIr {
        name: "room_art".into(),
        parent: None,
        translation: [0.0; 3],
        rotation,
        world: matrix([0.0; 3], rotation),
        animated: false,
    });
    node
}
