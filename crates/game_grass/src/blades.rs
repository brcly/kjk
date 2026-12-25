//! The remaster's grass: separate blades in place of the original's flat
//! cards. They grow from the original game's clumps, so grass stands exactly
//! where it stood, and each clump keeps the kind that the game chose for it
//! (short, russet, gold or with flowers). Only an area with a remastered sun
//! (`room_art::RoomSun`) has them, and they go when the original graphics
//! are shown.
//!
//! Clumps near each other are put in groups of `GROUP`. A group is drawn as
//! one entity at each of three levels of detail. All groups share one mesh
//! per level, and the entity's `MeshTag` says which clumps it draws. The
//! number of blades falls with distance in the shader, so no level pops.

use bevy::asset::RenderAssetUsages;
use bevy::camera::primitives::Aabb;
use bevy::camera::visibility::{NoAutoAabb, VisibilityRange};
use bevy::mesh::{Indices, MeshTag, MeshVertexBufferLayoutRef, PrimitiveTopology};
use bevy::pbr::{MaterialPipeline, MaterialPipelineKey};
use bevy::prelude::*;
use bevy::render::render_resource::{
    AsBindGroup, RenderPipelineDescriptor, ShaderType, SpecializedMeshPipelineError,
};
use bevy::render::storage::ShaderBuffer;
use bevy::shader::ShaderRef;

use asset_odyssey::grass::Tuft;
use kjk_game::scene::{Culling, DormantCell, PrimaryScene};
use kjk_game::sun_shade::{Ground, Stand};
use kjk_game::viewer::room_art::Plants;
use kjk_game::viewer::{LoadedScene, SceneGrass};

/// The clumps in a group (`GROUP` in `blades.wesl`).
const GROUP: usize = 64;
/// The numbers a clump has for its blades (`BLADES` in `blades.wesl`).
const BLADES: usize = 256;
/// Each level's blades per clump, its segments per blade, and the distance
/// in metres where it gives way to the next. `wanted` in `blades.wesl` never
/// asks a level for more blades than it has.
const LEVELS: [(usize, usize, f32); 3] = [(40, 4, 14.0), (14, 3, 42.0), (5, 1, 165.0)];
/// How far a blade stands out from its clump's foot, in metres.
const REACH: f32 = 1.4;
/// The kind that hangs down (`HANGING` in `blades.wesl`). The kinds below it
/// are the original's (`Tuft::variant`).
const HANGING: u8 = 4;
/// The leaves at the end of a tree's twig (`LEAVES` in `blades.wesl`).
const LEAVES: u8 = 5;
/// Where the levels of the leaves give way to each other, in metres. There are
/// far fewer leaves than blades of grass, and a bare tree shows from far away.
/// `wanted_leaves` in `blades.wesl` keeps to them.
const LEAVES_M: [f32; 3] = [45.0, 150.0, 900.0];
/// Flowers also grow round the original's own flowers, in drifts this many
/// metres wide.
const DRIFT_M: f32 = 3.2;

/// A group of blades in this room.
#[derive(Component)]
pub struct Blades {
    room: usize,
    /// The group is a tree's leaves and no grass.
    pub leaves: bool,
}

#[derive(Clone, Copy, Debug, Default, ShaderType)]
pub struct BladeParams {
    pub fog_color: Vec4,
    pub fog_range: Vec4,
    /// The way towards the low sun in Bevy space, and 1 while it shows.
    pub sun_way: Vec4,
    pub sun_colour: Vec4,
    /// xy: the wind along Bevy's x and z. w: the flags of `params`.
    pub wind: Vec4,
}

/// One clump as the shader reads it (`Clump` in `blades.wesl`).
#[derive(Clone, Copy, Debug, Default, ShaderType)]
struct Clump {
    foot: Vec4,
    light: Vec4,
    ground: Vec4,
}

#[derive(ShaderType)]
struct Clumps {
    #[shader(size(runtime))]
    list: Vec<Clump>,
}

#[derive(Asset, TypePath, AsBindGroup, Clone, Debug)]
pub struct BladeMaterial {
    #[uniform(0)]
    pub params: BladeParams,
    #[texture(1)]
    #[sampler(2)]
    pub lightmap: Option<Handle<Image>>,
    #[storage(3, read_only)]
    pub clumps: Handle<ShaderBuffer>,
    /// The sway's clock (`super::CLOCK`).
    #[storage(4, read_only)]
    pub clock: Handle<ShaderBuffer>,
}

impl game_render::vram_pressure::SamplesImages for BladeMaterial {
    fn samples_any(&self, ids: &[AssetId<Image>]) -> bool {
        self.lightmap
            .as_ref()
            .is_some_and(|image| ids.contains(&image.id()))
    }
}

impl Material for BladeMaterial {
    fn vertex_shader() -> ShaderRef {
        ShaderRef::Handle(super::SHADERS[1].handle())
    }

    fn fragment_shader() -> ShaderRef {
        ShaderRef::Handle(super::SHADERS[1].handle())
    }

    fn prepass_vertex_shader() -> ShaderRef {
        ShaderRef::Handle(super::SHADERS[1].handle())
    }

    fn prepass_fragment_shader() -> ShaderRef {
        ShaderRef::Handle(super::SHADERS[1].handle())
    }

    fn enable_shadows() -> bool {
        false
    }

    fn specialize(
        _pipeline: &MaterialPipeline,
        descriptor: &mut RenderPipelineDescriptor,
        layout: &MeshVertexBufferLayoutRef,
        _key: MaterialPipelineKey<Self>,
    ) -> Result<(), SpecializedMeshPipelineError> {
        descriptor.vertex.buffers = vec![
            layout
                .0
                .get_layout(&[Mesh::ATTRIBUTE_POSITION.at_shader_location(0)])?,
        ];
        descriptor.primitive.cull_mode = None;
        Ok(())
    }
}

/// The meshes that all groups share, one for each level.
#[derive(Resource)]
pub struct BladeMeshes([Handle<Mesh>; 3]);

impl FromWorld for BladeMeshes {
    fn from_world(world: &mut World) -> BladeMeshes {
        let mut meshes = world.resource_mut::<Assets<Mesh>>();
        BladeMeshes(LEVELS.map(|(blades, segments, _)| meshes.add(level_mesh(blades, segments))))
    }
}

/// `blades` blades for each clump of a group. Each narrows to one point.
fn level_mesh(blades: usize, segments: usize) -> Mesh {
    let mut positions = Vec::new();
    let mut indices: Vec<u32> = Vec::new();
    for clump in 0..GROUP {
        for blade in 0..blades {
            let name = (clump * BLADES + blade) as f32;
            let first = positions.len() as u32;
            for step in 0..segments {
                let height = step as f32 / segments as f32;
                positions.extend([[name, height, -1.0], [name, height, 1.0]]);
            }
            positions.push([name, 1.0, 0.0]);
            for step in 0..segments as u32 - 1 {
                let at = first + step * 2;
                indices.extend([at, at + 1, at + 2, at + 1, at + 3, at + 2]);
            }
            let last = first + (segments as u32 - 1) * 2;
            indices.extend([last, last + 1, last + 2]);
        }
    }
    Mesh::new(
        PrimitiveTopology::TriangleList,
        RenderAssetUsages::RENDER_WORLD,
    )
    .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, positions)
    .with_inserted_indices(Indices::U32(indices))
}

/// Splits `tufts` into groups of at most `GROUP` that lie close together, by
/// halving them across their longer side.
fn groups(feet: &[Vec3]) -> Vec<Vec<usize>> {
    let mut done = Vec::new();
    let mut open = vec![(0..feet.len()).collect::<Vec<_>>()];
    while let Some(mut group) = open.pop() {
        if group.len() <= GROUP {
            if !group.is_empty() {
                done.push(group);
            }
            continue;
        }
        let (low, high) = group
            .iter()
            .fold((Vec2::MAX, Vec2::MIN), |(low, high), &i| {
                let at = feet[i].truncate();
                (low.min(at), high.max(at))
            });
        let axis = usize::from((high - low).y > (high - low).x);
        // Whole groups on one side leave few of them half empty.
        let half = (group.len().div_ceil(GROUP) / 2) * GROUP;
        group.select_nth_unstable_by(half, |&a, &b| feet[a][axis].total_cmp(&feet[b][axis]));
        let rest = group.split_off(half);
        open.extend([group, rest]);
    }
    done
}

/// Each clump's kind (`Tuft::variant`). Some clumps near one of the
/// original's flowers become flowers too, so that flowers stand in drifts.
fn kinds(tufts: &[Tuft]) -> Vec<u8> {
    let cell = |at: [f32; 3]| {
        (
            (at[0] / DRIFT_M).floor() as i32,
            (at[1] / DRIFT_M).floor() as i32,
        )
    };
    let mut flowers = std::collections::HashMap::<(i32, i32), Vec<Vec2>>::new();
    // One flower in five starts a drift. The others stay alone.
    let own = tufts.iter().filter(|tuft| tuft.variant == 0);
    for tuft in own.step_by(5) {
        flowers
            .entry(cell(tuft.position))
            .or_default()
            .push(Vec2::new(tuft.position[0], tuft.position[1]));
    }
    tufts
        .iter()
        .enumerate()
        .map(|(index, tuft)| {
            let (x, y) = cell(tuft.position);
            let at = Vec2::new(tuft.position[0], tuft.position[1]);
            let near = (-1..=1)
                .flat_map(|dx| (-1..=1).map(move |dy| (x + dx, y + dy)))
                .filter_map(|cell| flowers.get(&cell))
                .flatten()
                .map(|flower| flower.distance(at))
                .fold(f32::MAX, f32::min);
            let chance = 0.30 * (1.0 - near / DRIFT_M).max(0.0);
            let draw = (index as u32).wrapping_mul(2_654_435_769) >> 8;
            if (draw as f32) < chance * 16_777_216.0 {
                0
            } else {
                tuft.variant
            }
        })
        .collect()
}

/// Clumps to draw, whichever way they came to be.
struct Field {
    stands: Vec<Stand>,
    sizes: Vec<f32>,
    kinds: Vec<u8>,
    lightmap_uvs: Vec<[f32; 2]>,
}

/// The clumps of the original's patch.
pub fn spawn(
    commands: &mut Commands,
    assets: (
        &mut Assets<BladeMaterial>,
        &mut Assets<ShaderBuffer>,
        &BladeMeshes,
    ),
    (scene, grass, ground): (&LoadedScene, &SceneGrass, &Ground),
    (room, tufts): (usize, &[Tuft]),
    lightmap: (Option<Handle<Image>>, bool),
    dress: impl Fn(&mut EntityCommands),
) {
    let feet: Vec<Vec3> = tufts
        .iter()
        .map(|tuft| Vec3::from_array(tuft.position))
        .collect();
    let mut sizes: Vec<f32> = tufts.iter().map(|t| grass.quad_size * t.size).collect();
    let tips: Vec<f32> = sizes.iter().map(|size| 0.5 * size).collect();
    let stands = kjk_game::sun_shade::stands(ground, &feet, &tips);
    // Inside a stone there is nothing to draw. The blades would come out of it.
    let clear: Vec<Vec3> = stands.iter().map(|s| s.foot + s.normal * 0.05).collect();
    for (size, open) in sizes.iter_mut().zip(ground.open(&clear)) {
        if !open {
            *size = 0.0;
        }
    }
    let field = Field {
        stands,
        sizes,
        kinds: kinds(tufts),
        lightmap_uvs: tufts.iter().map(|tuft| tuft.lightmap_uv).collect(),
    };
    draw(
        commands,
        assets,
        (scene, grass),
        (room, &field),
        lightmap,
        dress,
    );
}

/// How close a filling clump may stand to one of the original's, in metres.
const FILL_GAP: f32 = 0.9;

/// The clumps that a room file adds (`room_art::Plants`).
pub fn spawn_added(
    commands: &mut Commands,
    assets: (
        &mut Assets<BladeMaterial>,
        &mut Assets<ShaderBuffer>,
        &BladeMeshes,
    ),
    (scene, grass, ground): (&LoadedScene, &SceneGrass, &Ground),
    (room, plants): (usize, &Plants),
    lightmap: (Option<Handle<Image>>, bool),
    dress: impl Fn(&mut EntityCommands),
) {
    let cell = |x: f32, y: f32| ((x / FILL_GAP).floor() as i32, (y / FILL_GAP).floor() as i32);
    let taken: std::collections::HashSet<(i32, i32)> = if plants.fill {
        grass
            .patches
            .iter()
            .flat_map(|patch| &patch.tufts)
            .map(|tuft| cell(tuft.position[0], tuft.position[1]))
            .collect()
    } else {
        default()
    };
    // A clump may lie under a path, or its foot under the lawn round a stone.
    let feet: Vec<Vec3> = plants
        .clumps
        .iter()
        .map(|p| Vec3::from_array(p.foot) + Vec3::from_array(p.normal) * 0.05)
        .collect();
    let open = ground.open(&feet);
    let clumps: Vec<_> = plants
        .clumps
        .iter()
        .zip(open)
        .filter_map(|(plant, open)| (open || plant.kind >= HANGING).then_some(plant))
        .filter(|plant| {
            let (x, y) = cell(plant.foot[0], plant.foot[1]);
            !(-1..=1).any(|dx| (-1..=1).any(|dy| taken.contains(&(x + dx, y + dy))))
        })
        .collect();
    if clumps.is_empty() {
        return;
    }
    let grounded = clumps
        .iter()
        .map(|p| (Vec3::from_array(p.foot), Vec3::from_array(p.normal)))
        .collect();
    // Hanging grass gets the light of its foot from end to end.
    let tips: Vec<f32> = clumps
        .iter()
        .map(|p| if p.kind >= HANGING { 0.0 } else { 0.5 * p.size })
        .collect();
    let field = Field {
        stands: kjk_game::sun_shade::lit(ground, grounded, &tips),
        sizes: clumps.iter().map(|plant| plant.size).collect(),
        kinds: clumps.iter().map(|plant| plant.kind).collect(),
        lightmap_uvs: clumps.iter().map(|plant| plant.lightmap_uv).collect(),
    };
    draw(
        commands,
        assets,
        (scene, grass),
        (room, &field),
        lightmap,
        dress,
    );
}

/// One room's clumps as children of the cell's root.
fn draw(
    commands: &mut Commands,
    (materials, buffers, meshes): (
        &mut Assets<BladeMaterial>,
        &mut Assets<ShaderBuffer>,
        &BladeMeshes,
    ),
    (scene, grass): (&LoadedScene, &SceneGrass),
    (room, field): (usize, &Field),
    (lightmap, linear_lightmap): (Option<Handle<Image>>, bool),
    dress: impl Fn(&mut EntityCommands),
) {
    let feet: Vec<Vec3> = field.stands.iter().map(|stand| stand.foot).collect();
    let groups = groups(&feet);
    let mut list = vec![Clump::default(); groups.len() * GROUP];
    let mut boxes = Vec::with_capacity(groups.len());
    for (group, slots) in groups.iter().zip(list.as_chunks_mut::<GROUP>().0) {
        let (mut low, mut high) = (Vec3::MAX, Vec3::MIN);
        for (&index, slot) in group.iter().zip(slots) {
            let stand = &field.stands[index];
            let [u, v] = field.lightmap_uvs[index];
            *slot = Clump {
                foot: stand.foot.extend(field.sizes[index]),
                light: Vec4::new(u, v, stand.sun[0], stand.sun[1]),
                ground: stand.normal.extend(f32::from(field.kinds[index])),
            };
            low = low.min(stand.foot);
            high = high.max(stand.foot);
        }
        boxes.push(Aabb::from_min_max(low - REACH, high + REACH));
    }
    let material = materials.add(BladeMaterial {
        params: params(grass, scene, lightmap.is_some(), linear_lightmap),
        lightmap,
        clumps: buffers.add(kjk_game::shader_data::buffer_of(&Clumps { list })),
        clock: super::CLOCK,
    });
    for (index, bounds) in boxes.iter().enumerate() {
        let radius = Vec3::from(bounds.half_extents).length();
        let leafy = groups[index].iter().any(|&i| field.kinds[i] == LEAVES);
        let mut from = 0.0;
        for (level, (mesh, (_, _, until))) in meshes.0.iter().zip(LEVELS).enumerate() {
            let until = if leafy { LEAVES_M[level] } else { until } + radius;
            let mut group = commands.spawn((
                Blades {
                    room,
                    leaves: leafy,
                },
                Mesh3d(mesh.clone()),
                MeshMaterial3d(material.clone()),
                MeshTag::new(index as u32),
                *bounds,
                NoAutoAabb,
                VisibilityRange {
                    start_margin: from..from,
                    end_margin: until..until,
                    use_aabb: true,
                },
                Transform::IDENTITY,
                Visibility::Hidden,
            ));
            dress(&mut group);
            from = until;
        }
    }
    info!(
        "grass blades: room {room} has {} clumps in {} groups",
        feet.len(),
        groups.len()
    );
}

fn params(
    grass: &SceneGrass,
    scene: &LoadedScene,
    lightmapped: bool,
    linear_lightmap: bool,
) -> BladeParams {
    let flags = [
        (scene.fog.is_some(), super::FOGGED),
        (lightmapped, super::LIGHTMAPPED),
        (scene.baked, super::BAKED),
        (linear_lightmap, super::LINEAR_LIGHTMAP),
    ];
    let flags = flags.iter().filter(|(on, _)| *on).map(|(_, bit)| bit);
    let wind = Vec2::ONE.normalize() * grass.wind;
    BladeParams {
        fog_color: scene
            .fog
            .map_or(Vec4::ZERO, |fog| Vec3::from_array(fog.color).extend(1.0)),
        fog_range: scene
            .fog
            .map_or(Vec4::ZERO, |fog| Vec4::new(fog.near, fog.far, 0.0, 0.0)),
        wind: Vec4::new(wind.x, -wind.y, 0.0, flags.sum::<u32>() as f32),
        ..default()
    }
}

/// Whether these plants are a tree's leaves. A remastered tree has no other
/// leaves, so they show in every lighting mode and with the grass turned off.
pub fn leaves(plants: &Plants) -> bool {
    plants.clumps.iter().all(|plant| plant.kind == LEAVES)
}

/// Shows the groups of the rooms on screen while the remastered graphics are
/// on. Grass also needs the grass option.
pub fn show(
    primary: PrimaryScene,
    preview: Option<Res<kjk_game::scene::room_switch::Preview>>,
    culling: Res<Culling>,
    display: Option<Res<kjk_game::display::Display>>,
    mut groups: Query<(&Blades, &mut Visibility), Without<DormantCell>>,
) {
    let remastered = remastered(&primary, preview.as_deref());
    let grass = display.is_none_or(|display| display.grass) && blades_wanted();
    for (group, mut visibility) in &mut groups {
        let on = remastered && (grass || group.leaves);
        visibility.set_if_neq(if on && culling.shows(group.room) {
            Visibility::Inherited
        } else {
            Visibility::Hidden
        });
    }
}

/// Whether the player's area shows blades in place of the original's cards.
pub fn grown(
    primary: &PrimaryScene,
    preview: Option<&kjk_game::scene::room_switch::Preview>,
) -> bool {
    blades_wanted() && remastered(primary, preview)
}

fn remastered(
    primary: &PrimaryScene,
    preview: Option<&kjk_game::scene::room_switch::Preview>,
) -> bool {
    primary
        .get()
        .is_some_and(|scene| kjk_game::light_probes::room_sun(scene, preview).is_some())
}

/// `KJK_GRASS_BLADES=off` keeps the original's cards in a remastered area.
pub fn blades_wanted() -> bool {
    static WANTED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *WANTED.get_or_init(|| std::env::var("KJK_GRASS_BLADES").as_deref() != Ok("off"))
}

/// Puts the low sun into the blades' materials when it changes.
pub fn sun(way: Vec4, colour: Vec4, blades: &mut Assets<BladeMaterial>) {
    let stale: Vec<_> = blades
        .iter()
        .filter(|(_, m)| m.params.sun_way != way || m.params.sun_colour != colour)
        .map(|(id, _)| id)
        .collect();
    for id in stale {
        if let Some(mut material) = blades.get_mut(id) {
            material.params.sun_way = way;
            material.params.sun_colour = colour;
        }
    }
}
