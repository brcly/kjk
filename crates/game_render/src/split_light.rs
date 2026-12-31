//! Shows a split bake's light for the light the area has now
//! (`kjk_game::split_light`). When a sun, the sky's light, the lamps or the
//! clouds have changed by more than nobody sees, the sets are added up again
//! beside the game. The new lightmaps then go to the graphics card over
//! several frames. The light of the vertices and the light probes follow in
//! the frame of the last one.

use bevy::prelude::*;
use bevy::tasks::{AsyncComputeTaskPool, Task, block_on, poll_once};
use kjk_game::light_probes::{AreaProbes, ProbesSwapped};
use kjk_game::scene::{ActiveScenes, CellSceneEntry};
use kjk_game::sky_now::{SkyNow, SkySet};
use kjk_game::split_light::{Share, still_shows};
use kjk_game::viewer::NewLight;
use rules::task_budget::{TaskBudget, WorkerSemaphore};

use crate::bake_swap::{RoomCornerLight, room_corners};
use crate::spawn::BakedLightMeshes;

/// The most bytes of lightmaps that go to the graphics card in one frame,
/// but for a single larger one.
const BYTES_A_FRAME: usize = 4 << 20;

/// What of the shown area's split light is shown and what is on its way.
#[derive(Resource, Default)]
struct Shown {
    /// The scene it is about (`PrimaryScene::rev`).
    scene: Option<u64>,
    shares: Vec<Share>,
    coming: Option<(Vec<Share>, Coming)>,
}

/// The new light, the rooms' light per corner, and the area's new probes.
/// The probes are made beside the game too, which took 16 ms on danm14ab.
type Made = (NewLight, RoomCornerLight, std::sync::Arc<AreaProbes>);

enum Coming {
    Made(Task<Made>),
    /// The new light, and its lightmaps that are not shown yet.
    Uploading(Box<Made>, Vec<String>),
    /// The light of the vertices, and the first mesh that does not show it.
    /// Every change of a mesh makes its ray tracing shape again, so each
    /// frame changes one mesh.
    Vertices(crate::bake_swap::NewLight, usize),
}

/// How many threads add the light up, a third of the computer's.
fn mixers() -> usize {
    std::thread::available_parallelism().map_or(1, |all| (all.get() / 3).max(1))
}

pub struct SplitLightPlugin;

impl Plugin for SplitLightPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<Shown>().add_systems(
            Update,
            (follow, show)
                .chain()
                .after(SkySet)
                .after(kjk_game::scene::SceneSpawn),
        );
    }
}

/// Starts to add the light up again when it no longer stands for the light the
/// area has now.
fn follow(
    primary: kjk_game::scene::PrimaryScene,
    sky: Option<Res<SkyNow>>,
    meshes: Res<BakedLightMeshes>,
    mut shown: ResMut<Shown>,
) {
    let scene = primary.get().and_then(|scene| {
        Some((
            scene.sky.parts.as_ref()?,
            scene.relight.as_ref()?,
            &scene.sky,
            (&scene.probes, &scene.rooms),
        ))
    });
    let (Some((parts, relight, loaded, (probes, names))), Some(sky)) = (scene, sky) else {
        if shown.scene.is_some() {
            *shown = Shown::default();
        }
        return;
    };
    if shown.scene != Some(primary.rev()) {
        // The light was added up for the area's own sky as it loaded.
        let first = SkyNow::of(loaded).baked_light();
        *shown = Shown {
            scene: Some(primary.rev()),
            shares: first.map(|light| parts.shares(&light)).unwrap_or(Vec::new()),
            coming: None,
        };
    }
    let Some(light) = sky.baked_light().filter(|_| shown.coming.is_none()) else {
        return;
    };
    let shares = parts.shares(&light);
    if still_shows(&shown.shares, &shares) {
        return;
    }
    let relight = std::sync::Arc::clone(relight);
    let rooms = meshes.rooms.clone();
    let probes = std::sync::Arc::clone(probes);
    let names: Vec<String> = names.iter().map(|room| room.name.clone()).collect();
    let task = AsyncComputeTaskPool::get().spawn(async move {
        // On every core this work took the time of the frames beside it.
        let budget = TaskBudget::background(Default::default(), WorkerSemaphore::new(mixers()));
        let _few = budget.enter();
        let clock = std::time::Instant::now();
        let mut made = relight.made(&light);
        let corners = room_corners(&rooms, &made.lightmaps);
        let lit = std::mem::take(&mut made.probes);
        let probes = std::sync::Arc::new(probes.relit(&names, lit, made.placeables.clone()));
        debug!("split light: added up in {} ms", clock.elapsed().as_millis());
        (made, corners, probes)
    });
    shown.coming = Some((shares, Coming::Made(task)));
}

/// Puts new light in place of the shown one.
fn show(world: &mut World) {
    let Some((shares, coming)) = world.resource_mut::<Shown>().coming.take() else {
        return;
    };
    let (new, mut left) = match coming {
        Coming::Made(mut task) => match block_on(poll_once(&mut task)) {
            Some(new) => {
                let names = new.0.lightmaps.keys().cloned().collect();
                (Box::new(new), names)
            }
            None => {
                world.resource_mut::<Shown>().coming = Some((shares, Coming::Made(task)));
                return;
            }
        },
        Coming::Uploading(new, left) => (new, left),
        Coming::Vertices(light, mesh) => {
            let mut shown = match crate::bake_swap::write_mesh(world, &light, mesh) {
                true => Some(Coming::Vertices(light, mesh + 1)),
                false => None,
            };
            let mut state = world.resource_mut::<Shown>();
            match shown.take() {
                Some(next) => state.coming = Some((shares, next)),
                None => state.shares = shares,
            }
            return;
        }
    };
    world.resource_scope(|world, mut images: Mut<Assets<Image>>| {
        let Some(shown) = world.resource::<ActiveScenes>().primary() else {
            return;
        };
        let mut bytes = 0;
        while let Some(texture) = left.last().and_then(|name| new.0.lightmaps.get(name)) {
            bytes += texture.mips.iter().map(Vec::len).sum::<usize>();
            if bytes > BYTES_A_FRAME && bytes > texture.mips.iter().map(Vec::len).sum() {
                break;
            }
            if let Some(name) = left.pop() {
                let put = shown.images.replace(&name, texture, &mut images);
                debug!("split light: {name} {}", if put { "replaced" } else { "has no image" });
            }
        }
    });
    if !left.is_empty() {
        world.resource_mut::<Shown>().coming = Some((shares, Coming::Uploading(new, left)));
        return;
    }
    let clock = std::time::Instant::now();
    let light = crate::bake_swap::vertex_light(world, &new.0, &new.1);
    let corners = clock.elapsed();
    let (old, _, probes) = *new;
    let mut scenes = world.resource_mut::<ActiveScenes>();
    // No system spawns the scene again for its new probes.
    let entry = scenes.bypass_change_detection().primary_entry_mut();
    if let Some(shown) = entry.and_then(CellSceneEntry::scene_mut) {
        let before = std::mem::replace(&mut shown.probes, probes);
        world.resource_mut::<ProbesSwapped>().0 += 1;
        // Letting go of an area's probes and lightmaps takes a while too.
        (AsyncComputeTaskPool::get().spawn(async move { drop((before, old)) })).detach();
    }
    world.resource_mut::<Shown>().coming = Some((shares, Coming::Vertices(light, 0)));
    debug!("split light: corners {} ms, probes {} ms", corners.as_millis(), (clock.elapsed() - corners).as_millis());
}
