//! The small life of an open area: seeds that drift in the wind, swarms of
//! midges, butterflies, flocks of birds, and glowing insects at night
//! (`docs/SMALL-LIFE.md`).
//!
//! The `[small_life]` table of an area's look file switches it on, under
//! Enhanced lighting. An area without the table draws nothing and holds
//! nothing.
//!
//! While the area loads, each creature gets a home on the ground that the
//! table names. The homes are parted into square fields, and each field is
//! one draw of small quads, which the vertex shader moves (`small_life.wesl`).
//! Far fields are hidden.

use std::any::Any;
use std::collections::{HashMap, HashSet};
use std::sync::Arc;

use bevy::asset::RenderAssetUsages;
use bevy::camera::primitives::Aabb;
use bevy::light::{NotShadowCaster, NotShadowReceiver};
use bevy::mesh::{Indices, MeshVertexBufferLayoutRef, PrimitiveTopology};
use bevy::pbr::{MaterialPipeline, MaterialPipelineKey};
use bevy::prelude::*;
use bevy::render::render_resource::{
    AsBindGroup, RenderPipelineDescriptor, ShaderType, SpecializedMeshPipelineError,
};
use bevy::shader::ShaderRef;
use distance::area::Room;
use kjk_game::area_builds::AreaBuilder;
use kjk_game::area_wind::AreaWind;
use kjk_game::lifecycle_view::SceneCamera;
use kjk_game::look_file::{number, vec3};
use kjk_game::rolloff::{LightingMode, linear_main_active};
use kjk_game::scene::{PrimaryScene, SceneSpawn, animation_seconds, game_to_bevy};
use kjk_game::sky_now::{Reader, SkyNow, SkySet};
use kjk_game::viewer::LoadedScene;

pub const SHADERS: &[kjk_game::shader_checks::SystemShader] =
    &[kjk_game::system_shader!("small_life.wesl")];

pub const SYSTEM: kjk_game::systems::SystemCrate = kjk_game::systems::SystemCrate {
    name: "small life",
    plugin: |app| {
        app.add_plugins(SmallLifePlugin);
    },
    shaders: SHADERS,
    area_builders: &[AreaBuilder {
        name: "small life",
        after: &[],
        build,
    }],
    vertex_attributes: &[],
    probes: &[],
};

/// The side of a field in metres.
const FIELD_M: f32 = 20.0;
/// How far a creature may be from its home, in metres.
const ROAM_M: f32 = 9.0;
/// A field that is farther from the camera than this is hidden.
const FAR_M: f32 = 75.0;
/// Creatures live on the ground of the players and this far beyond it.
const BESIDE_M: f32 = 24.0;
/// The most creatures of an area.
const MOST: usize = 60_000;
/// Ground steeper than this is a wall, and nothing lives on it.
const LEAST_UP: f32 = 0.75;

/// The kind of the flocks. They have no home on the ground.
const FLOCK: usize = 4;
const BIRDS: usize = 26;
/// How far a flock's birds fly from its middle, and how far away they are
/// hidden, in metres.
const FLOCK_ROAM_M: f32 = 140.0;
const FLOCK_FAR_M: f32 = 700.0;

/// The kinds, as `small_life.wesl` numbers them. Each has the key of its
/// number per square metre, the usual number, and how many quads one takes.
const KINDS: [(&str, f32, usize); 6] = [
    ("seeds", 0.12, 1),
    ("midges", 0.003, 36),
    ("butterflies", 0.012, 2),
    ("glow", 0.05, 1),
    ("", 0.0, 2 * BIRDS),
    ("leaves", 0.0, 1),
];

/// The kind of the dead leaves. They blow only where a mood of the sky file
/// lies over the place.
const LEAF: usize = 5;

/// The kind of the warm-up's stand-in, which compiles the pipeline early.
const WARMUP_KIND: &str = "small_life";

fn stand_in(_words: &[&str], entity: Entity, world: &mut World) {
    let material = (world.resource_mut::<Assets<LifeMaterial>>()).add(LifeMaterial::default());
    world.entity_mut(entity).insert(MeshMaterial3d(material));
}

struct SmallLifePlugin;

impl Plugin for SmallLifePlugin {
    fn build(&self, app: &mut App) {
        game_render::extract_gates::gate_material::<LifeMaterial>(app);
        game_render::warmup::register_stand_ins(app, WARMUP_KIND, 0, stand_in);
        app.add_plugins(MaterialPlugin::<LifeMaterial>::default())
            .add_systems(
                Update,
                (
                    spawn
                        .after(SceneSpawn)
                        .before(kjk_game::pipelines::WarmupStart),
                    live.after(spawn).after(SkySet),
                ),
            );
    }
}

/// A creature or a swarm: its home, the way the ground faces there, its kind
/// and its own number.
#[derive(Clone, Copy, Debug)]
struct Home {
    at: Vec3,
    up: Vec3,
    kind: usize,
    number: u32,
}

/// The small life of an area, in game space.
struct AreaLife {
    fields: Vec<Vec<Home>>,
    wind: AreaWind,
    look: LifeLook,
}

/// The numbers of the shader (`Life` in `small_life.wesl`).
#[derive(Clone, Copy, Debug, Default, PartialEq, ShaderType)]
struct LifeLook {
    /// Linear. w how opaque the seeds are.
    seed: Vec4,
    midge: Vec4,
    /// Two colours of wings.
    wing1: Vec4,
    wing2: Vec4,
    /// w how bright the glow is.
    glow: Vec4,
    /// The colour of the dead leaves.
    leaf: Vec4,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, ShaderType)]
struct LifeParams {
    /// The way the wind blows in Bevy's space, and w the clock in seconds.
    wind: Vec4,
    way1: Vec4,
    sun1: Vec4,
    way2: Vec4,
    sun2: Vec4,
    /// rgb the soft light, w 1 when the main pass is linear.
    soft: Vec4,
    /// x how much it is day, y how much it is night, z how low the sun stands
    /// from 0 to 1, w the length of the gusts in metres.
    hour: Vec4,
    /// x how much a mood of the sky file lies over the place.
    mood: Vec4,
    look: LifeLook,
}

#[derive(Asset, TypePath, AsBindGroup, Clone, Debug, Default)]
struct LifeMaterial {
    #[uniform(0)]
    params: LifeParams,
}

impl Material for LifeMaterial {
    fn vertex_shader() -> ShaderRef {
        ShaderRef::Handle(SHADERS[0].handle())
    }

    fn fragment_shader() -> ShaderRef {
        ShaderRef::Handle(SHADERS[0].handle())
    }

    fn alpha_mode(&self) -> AlphaMode {
        AlphaMode::Premultiplied
    }

    fn enable_prepass() -> bool {
        false
    }

    fn enable_shadows() -> bool {
        false
    }

    fn specialize(
        _: &MaterialPipeline,
        descriptor: &mut RenderPipelineDescriptor,
        layout: &MeshVertexBufferLayoutRef,
        _: MaterialPipelineKey<Self>,
    ) -> Result<(), SpecializedMeshPipelineError> {
        descriptor.vertex.buffers = vec![layout.0.get_layout(&[
            Mesh::ATTRIBUTE_POSITION.at_shader_location(0),
            Mesh::ATTRIBUTE_NORMAL.at_shader_location(1),
            Mesh::ATTRIBUTE_UV_0.at_shader_location(2),
            Mesh::ATTRIBUTE_UV_1.at_shader_location(3),
        ])?];
        descriptor.primitive.cull_mode = None;
        Ok(())
    }
}

/// Random numbers from 0 to 1.
pub struct Dice(pub u64);

impl Dice {
    pub fn roll(&mut self) -> f32 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((z ^ (z >> 31)) >> 40) as f32 / 16_777_216.0
    }
}

/// The squares of 4 m that hold ground of the players or lie near it.
fn near_players(rooms: &[Room]) -> HashSet<IVec2> {
    const SQUARE_M: f32 = 4.0;
    let square = |at: Vec3| (at.truncate() / SQUARE_M).floor().as_ivec2();
    let mut own = HashSet::new();
    for floor in rooms.iter().flat_map(|room| &room.floor) {
        let [a, b, c] = *floor;
        let steps = ((a.distance(b).max(a.distance(c)) / SQUARE_M).ceil() as i32).clamp(1, 64);
        for i in 0..=steps {
            for j in 0..=steps - i {
                let (s, t) = (i as f32 / steps as f32, j as f32 / steps as f32);
                own.insert(square(a + (b - a) * s + (c - a) * t));
            }
        }
    }
    let reach = (BESIDE_M / SQUARE_M) as i32;
    let around: Vec<IVec2> = (-reach..=reach)
        .flat_map(|x| (-reach..=reach).map(move |y| IVec2::new(x, y)))
        .filter(|step| step.length_squared() <= reach * reach)
        .collect();
    let edge = |cell: &IVec2| {
        [IVec2::X, IVec2::Y, -IVec2::X, -IVec2::Y].iter().any(|step| !own.contains(&(*cell + *step)))
    };
    let mut near = own.clone();
    for cell in own.iter().filter(|cell| edge(cell)) {
        near.extend(around.iter().map(|step| *cell + *step));
    }
    near
}

/// Gives each creature a home on the triangles of the named ground.
fn homes(rooms: &[Room], ground: &dyn Fn(&str) -> bool, share: [f32; KINDS.len()]) -> Vec<Home> {
    let near = near_players(rooms);
    let mut dice = Dice(0x5EED);
    let mut out = Vec::new();
    // What is left over from one triangle counts for the next one.
    let mut owed = [0.0f32; KINDS.len()];
    let meshes = (rooms.iter().flat_map(|room| &room.meshes))
        .filter(|mesh| mesh.texture.as_deref().is_some_and(ground));
    for [a, b, c] in meshes.flat_map(|mesh| &mesh.triangles).copied() {
        let across = (b - a).cross(c - a);
        let area = across.length() / 2.0;
        let up = across.normalize_or_zero();
        let up = if up.z < 0.0 { -up } else { up };
        let middle = (a + b + c) / 3.0;
        if up.z < LEAST_UP || !near.contains(&(middle.truncate() / 4.0).floor().as_ivec2()) {
            continue;
        }
        for kind in 0..KINDS.len() {
            // An area without leaves keeps every other home where it was.
            if kind == LEAF && share[LEAF] == 0.0 {
                continue;
            }
            owed[kind] += area * share[kind];
            while owed[kind] >= dice.roll() && owed[kind] > 0.0 {
                owed[kind] -= 1.0;
                let (mut s, mut t) = (dice.roll(), dice.roll());
                if s + t > 1.0 {
                    (s, t) = (1.0 - s, 1.0 - t);
                }
                out.push(Home {
                    at: a + (b - a) * s + (c - a) * t,
                    up,
                    kind,
                    number: (dice.roll() * 1_000_000.0) as u32,
                });
            }
        }
    }
    out
}

/// The middles of the flocks' circles, over and beside the ground of the
/// players.
fn flocks(rooms: &[Room], count: usize) -> Vec<Home> {
    let corners = || (rooms.iter().flat_map(|room| &room.floor)).flatten().copied();
    let (low, high) = (corners().fold(Vec3::MAX, Vec3::min), corners().fold(Vec3::MIN, Vec3::max));
    if low.x > high.x {
        return Vec::new();
    }
    let mut dice = Dice(0xB12D);
    (0..count)
        .map(|_| {
            let (x, y) = (dice.roll() * 1.3 - 0.15, dice.roll() * 1.3 - 0.15);
            Home {
                at: Vec3::new(
                    low.x + (high.x - low.x) * x,
                    low.y + (high.y - low.y) * y,
                    low.z + 34.0 + 34.0 * dice.roll(),
                ),
                up: Vec3::Z,
                kind: FLOCK,
                number: (dice.roll() * 1_000_000.0) as u32,
            }
        })
        .collect()
}

fn build(scene: &LoadedScene, _: vfs::Game) -> Option<Arc<dyn Any + Send + Sync>> {
    let table = (scene.look.as_deref()?.table.get("small_life")?).as_table()?;
    let started = std::time::Instant::now();
    let named: Vec<String> = (table.get("ground").and_then(|item| item.as_array()))
        .into_iter()
        .flatten()
        .filter_map(|name| Some(name.as_str()?.to_ascii_lowercase()))
        .collect();
    if named.is_empty() {
        warn!("small life: `ground` names no texture");
        return None;
    }
    let rooms = distance::area::rooms(&scene.rooms, &scene.models, &scene.area_data, &|_| None);
    let rooms = match rooms {
        Ok(rooms) => rooms,
        Err(why) => {
            warn!("small life: {why}");
            return None;
        }
    };
    let share = KINDS.map(|(key, usual, _)| number(table, key).unwrap_or(usual).clamp(0.0, if key == "leaves" { 8.0 } else { 1.0 }));
    let mood = scene.sky.file.as_ref().and_then(|sky| sky.mood.as_ref());
    let mut homes = homes(&rooms, &|name| named.iter().any(|n| n.eq_ignore_ascii_case(name)), share);
    // Leaves blow only inside the mood, so the others would never show.
    homes.retain(|home| {
        home.kind != LEAF
            || mood.is_some_and(|mood| {
                let (x, y) = (f64::from(home.at.x), f64::from(home.at.y));
                mood.share((x - mood.at[0]).hypot(y - mood.at[1])) > 0.05
            })
    });
    if homes.len() > MOST {
        warn!("small life: {} creatures are more than {MOST}", homes.len());
        // Every kind loses the same share.
        let keep = MOST as f32 / homes.len() as f32;
        homes.retain(|home| (home.number % 1000) as f32 / 1000.0 < keep);
    }
    if homes.is_empty() {
        return None;
    }
    let mut fields: HashMap<IVec2, Vec<Home>> = HashMap::new();
    for home in &homes {
        let field = (home.at.truncate() / FIELD_M).floor().as_ivec2();
        fields.entry(field).or_default().push(*home);
    }
    let mut fields: Vec<_> = fields.into_iter().collect();
    fields.sort_by_key(|(at, _)| (at.x, at.y));
    let flocks = flocks(&rooms, number(table, "flocks").unwrap_or(2.0).clamp(0.0, 12.0) as usize);
    let count = |kind| homes.iter().filter(|home| home.kind == kind).count();
    info!(
        "small life: {} seeds, {} swarms, {} butterflies, {} lights, {} leaves and {} flocks in {} fields, {} ms",
        count(0),
        count(1),
        count(2),
        count(3),
        count(LEAF),
        flocks.len(),
        fields.len(),
        started.elapsed().as_millis()
    );
    let colour = |key: &str, usual: [f32; 3], w: f32| {
        Vec3::from_array(vec3(table, key).unwrap_or(usual))
            .max(Vec3::ZERO)
            .powf(kjk_game::stored_fill::GAMMA)
            .extend(w)
    };
    let strength = number(table, "glow_strength").unwrap_or(1.0).clamp(0.0, 10.0);
    Some(Arc::new(AreaLife {
        fields: (fields.into_iter().map(|(_, homes)| homes))
            .chain(flocks.into_iter().map(|flock| vec![flock]))
            .collect(),
        wind: AreaWind::of(scene),
        look: LifeLook {
            seed: colour("seed_colour", [0.92, 0.90, 0.84], 1.0),
            midge: colour("midge_colour", [0.22, 0.18, 0.14], 1.0),
            wing1: colour("wing_colour", [0.86, 0.70, 0.34], 1.0),
            wing2: colour("wing_colour_2", [0.60, 0.50, 0.64], 1.0),
            glow: colour("glow_colour", [0.90, 1.0, 0.50], strength),
            leaf: colour("leaf_colour", [0.30, 0.20, 0.14], 1.0),
        },
    }))
}

/// A field of small life, and how far away it is hidden.
#[derive(Component)]
struct FieldOf(f32);

/// The quads of a field. UV_0 is the corner, and UV_1 the kind with the
/// quad's number within its creature, and the creature's own number.
fn quads(homes: &[Home], middle: Vec3) -> Mesh {
    let turn = game_to_bevy();
    let (mut at, mut up, mut corner, mut which) = (vec![], vec![], vec![], vec![]);
    for home in homes {
        for part in 0..KINDS[home.kind].2 {
            for (x, y) in [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)] {
                at.push((turn * (home.at - middle)).to_array());
                up.push((turn * home.up).to_array());
                corner.push([x, y]);
                which.push([(home.kind * 1000 + part) as f32, home.number as f32]);
            }
        }
    }
    let count = (at.len() / 4) as u32;
    let indices = (0..count).flat_map(|n| [0, 1, 2, 0, 2, 3].map(|corner| n * 4 + corner));
    Mesh::new(
        PrimitiveTopology::TriangleList,
        RenderAssetUsages::RENDER_WORLD,
    )
    .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, at)
    .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, up)
    .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, corner)
    .with_inserted_attribute(Mesh::ATTRIBUTE_UV_1, which)
    .with_inserted_indices(Indices::U32(indices.collect()))
}

#[allow(clippy::too_many_arguments)]
fn spawn(
    mut commands: Commands,
    primary: PrimaryScene,
    lighting: Option<Res<LightingMode>>,
    old: Query<Entity, With<FieldOf>>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<LifeMaterial>>,
    mut spawned: Local<Option<bool>>,
) {
    let Some(scene) = primary.get() else { return };
    let enhanced = lighting.is_some_and(|lighting| lighting.enhanced());
    if !primary.is_changed() && *spawned == Some(enhanced) {
        return;
    }
    *spawned = Some(enhanced);
    for entity in &old {
        commands.entity(entity).try_despawn();
    }
    let (Some(life), Some(root), true) = (scene.builds.get::<AreaLife>(), primary.root(), enhanced)
    else {
        return;
    };
    let material = materials.add(LifeMaterial {
        params: LifeParams {
            look: life.look,
            ..default()
        },
    });
    for homes in &life.fields {
        let low = homes.iter().fold(Vec3::MAX, |low, home| low.min(home.at));
        let high = homes.iter().fold(Vec3::MIN, |high, home| high.max(home.at));
        let middle = low.midpoint(high);
        // The mesh is in Bevy's axes, and the scene's root turns game space
        // into them, so the field turns back.
        let flock = homes[0].kind == FLOCK;
        let half = (high - low) / 2.0 + if flock { FLOCK_ROAM_M } else { ROAM_M };
        let part = commands
            .spawn((
                FieldOf(if flock { FLOCK_FAR_M } else { FAR_M }),
                game_render::warmup::WarmupMesh(&[WARMUP_KIND]),
                Mesh3d(meshes.add(quads(homes, middle))),
                MeshMaterial3d(material.clone()),
                Transform::from_translation(middle)
                    .with_rotation(Quat::from_mat3(&Mat3::from_quat(game_to_bevy()).transpose())),
                Aabb::from_min_max(
                    -Vec3::new(half.x, half.z, half.y),
                    Vec3::new(half.x, half.z, half.y),
                ),
                Visibility::Hidden,
                NotShadowCaster,
                NotShadowReceiver,
                Name::new("small life"),
            ))
            .id();
        commands.entity(root).add_child(part);
    }
}

fn smooth(low: f32, high: f32, x: f32) -> f32 {
    let t = ((x - low) / (high - low)).clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

/// Hands the clock and the light to the shader, and hides the far fields.
/// `KJK_SMALL_LIFE=off` hides them all.
#[allow(clippy::too_many_arguments)]
fn live(
    now: Res<SkyNow>,
    primary: PrimaryScene,
    lighting: Option<Res<LightingMode>>,
    cameras: Query<(&Msaa, &GlobalTransform), SceneCamera>,
    msaa: Query<&Msaa, SceneCamera>,
    (time, held): (Res<Time>, Res<console::AnimationTime>),
    mut fields: Query<(
        &FieldOf,
        &GlobalTransform,
        &Aabb,
        &MeshMaterial3d<LifeMaterial>,
        &mut Visibility,
    )>,
    mut materials: ResMut<Assets<LifeMaterial>>,
) {
    let Some(scene) = primary.get().filter(|_| !fields.is_empty()) else {
        return;
    };
    let Some(life) = scene.builds.get::<AreaLife>() else {
        return;
    };
    let off = kjk_game::live_env::var("KJK_SMALL_LIFE").as_deref() == Some("off");
    let eye = cameras.iter().next().map(|(_, at)| at.translation());
    let mut used = None;
    for (FieldOf(far), at, aabb, material, mut visibility) in &mut fields {
        let near = eye.is_some_and(|eye| {
            let away = (eye - at.transform_point(aabb.center.into())).abs()
                - Vec3::from(aabb.half_extents);
            away.max(Vec3::ZERO).length() < *far
        });
        visibility.set_if_neq(if near && !off {
            Visibility::Inherited
        } else {
            Visibility::Hidden
        });
        used = used.or_else(|| Some(material.0.clone()));
    }
    let Some(mut material) = used.and_then(|used| materials.get_mut(&used)) else {
        return;
    };
    let seconds = animation_seconds(&time, &held);
    let [(way1, sun1), (way2, sun2)] = now.suns(Reader::SmallLife).packed();
    let [high, low] = now.sky_share();
    let soft = scene.sky.file.as_ref().and_then(|sky| sky.soft_light);
    let soft = soft
        .map_or(Vec3::from_array(scene.ambient), |soft| {
            Vec3::from_array(soft.map(|v| v as f32))
        })
        .powf(kjk_game::stored_fill::GAMMA)
        * (high.truncate() + low.truncate())
        / 2.0;
    let lit = ((high + low) / 2.0).truncate().dot(Vec3::new(0.2126, 0.7152, 0.0722));
    let day = smooth(0.12, 0.55, lit);
    // No insect glows where a mood of the sky file lies over the place.
    let mood = now.mood().map_or(0.0, |(_, share)| share as f32);
    let linear = linear_main_active(lighting.as_deref(), &msaa);
    let wind = game_to_bevy() * life.wind.wind.normalize_or(Vec2::ONE.normalize()).extend(0.0);
    material.params = LifeParams {
        wind: wind.extend(seconds),
        way1,
        sun1,
        way2,
        sun2,
        soft: soft.extend(if linear { 1.0 } else { 0.0 }),
        hour: Vec4::new(
            day,
            (1.0 - smooth(0.03, 0.30, lit)) * (1.0 - mood),
            1.0 - smooth(0.25, 0.70, way1.y),
            life.wind.gust_length_m,
        ),
        mood: Vec4::new(mood, 0.0, 0.0, 0.0),
        look: life.look,
    };
}
