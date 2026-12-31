//! A new bake of the scene that is shown, put in place without spawning the
//! scene again: kjk Studio's Bake lighting. The new scene is drawn as usual
//! (`viewer::module_scene_with`). Its lightmaps then replace the shown
//! images, its placeables' light replaces the colours of the meshes that
//! carry it (`spawn::BakedLightMeshes`), and its probes replace the shown
//! ones (`light_probes::ProbesSwapped`). The new scene then takes the shown
//! scene's place, unseen by the systems that spawn a changed scene again.
//!
//! The light per corner of a room's meshes without a lightmap is read from
//! the new lightmaps again (`room_flat_light`).
//!
//! The swap is refused, and the scene is spawned again, when the new scene
//! differs from the shown one in more than its light: another area, other
//! models or textures, other lightmaps, lightmaps of another size or format,
//! another treatment of the surfaces with no lightmap (`dark_unlit`), other
//! placeables or room meshes lit by the bake, or a changed lightmap that is
//! not one of the area's stored lightmaps, such as a baked prop's or panel's.

use asset_odyssey::texture::{Encoding, TextureIr};
use bevy::mesh::VertexAttributeValues;
use bevy::prelude::*;
use kjk_game::scene::{ActiveScenes, CellSceneEntry};
use kjk_game::viewer::{DIR_LIGHTMAP_SUFFIX, LoadedScene};

use std::collections::BTreeMap;

use crate::spawn::{BakedLightMeshes, LitRange};

/// The new light of each part that carries the bake's light in its
/// vertices, by the model's number and the part's.
pub(crate) type NewLight = BTreeMap<(usize, usize), Vec<[f32; 3]>>;

/// Puts the light of `new`, a new bake of the shown scene, in place of the
/// shown light. Gives `new` back with the reason when it cannot, and the
/// caller then spawns it as a new scene.
pub fn swap_baked_light(
    world: &mut World,
    new: LoadedScene,
) -> Result<(), (String, Box<LoadedScene>)> {
    let started = std::time::Instant::now();
    let light = match check(world, &new) {
        Ok(light) => light,
        Err(why) => return Err((why, Box::new(new))),
    };
    let mut new = new;
    // The lightmaps and their direction maps, in the shown images.
    let lightmaps: Vec<&String> = (new.textures.keys())
        .filter(|name| is_lightmap(&new, name))
        .collect();
    let replaced = world.resource_scope(|world, mut images: Mut<Assets<Image>>| {
        let Some(shown) = world.resource::<ActiveScenes>().primary() else {
            return 0;
        };
        lightmaps
            .iter()
            .filter(|name| {
                shown
                    .images
                    .replace(name, &new.textures[name.as_str()], &mut images)
            })
            .count()
    });
    if replaced != lightmaps.len() {
        return Err((
            format!(
                "only {replaced} of the {} lightmaps are shown as images of their own",
                lightmaps.len()
            ),
            Box::new(new),
        ));
    }
    let meshes = write_vertices(world, &light);
    // The new scene in the shown one's place, with the shown images, which
    // the spawned materials use. Neither the primary scene's revision nor its
    // content's moves, so no system spawns it again.
    let mut scenes = world.resource_mut::<ActiveScenes>();
    let entry = scenes.bypass_change_detection().primary_entry_mut();
    let Some(shown) = entry.and_then(CellSceneEntry::scene_mut) else {
        return Err(("no scene is shown".into(), Box::new(new)));
    };
    std::mem::swap(&mut shown.images, &mut new.images);
    *shown = new;
    world
        .resource_mut::<kjk_game::light_probes::ProbesSwapped>()
        .0 += 1;
    info!(
        "the new bake is shown in place: {replaced} lightmaps and {} meshes of placeables in {:.0} ms",
        meshes,
        started.elapsed().as_secs_f64() * 1000.0
    );
    Ok(())
}

/// Puts `light` in the colours of the shown scene's meshes, and gives the
/// number of meshes that carry the bake's light.
fn write_vertices(world: &mut World, light: &NewLight) -> usize {
    let lit = world.resource::<BakedLightMeshes>().meshes.clone();
    write_meshes(world, &lit, light);
    lit.len()
}

/// Puts `light` in the colours of the meshes `lit`.
/// How far apart two stored lights are at most that count as the same. One
/// step of a picture's 256 is 0.004.
const SAME_LIGHT: f32 = 0.006;

fn write_meshes(world: &mut World, lit: &[crate::spawn::VertexLitMesh], light: &NewLight) {
    let mut meshes = world.resource_mut::<Assets<Mesh>>();
    for lit in lit {
        // A changed mesh goes to the graphics card whole, and its ray tracing
        // shape is made again. One that shows this light already is left.
        let differs = (meshes.get(lit.mesh))
            .and_then(|mesh| mesh.attribute(Mesh::ATTRIBUTE_COLOR))
            .is_some_and(|colours| {
                let VertexAttributeValues::Float32x4(colours) = colours else {
                    return false;
                };
                (lit.parts.iter())
                    .filter_map(|range| Some((range, light.get(&(lit.model, range.part))?)))
                    .any(|(range, light)| shows_other(&colours[range.first..], range, light))
            });
        if !differs {
            continue;
        }
        let clock = std::time::Instant::now();
        let Some(mut mesh) = meshes.get_mut(lit.mesh) else {
            continue;
        };
        let Some(VertexAttributeValues::Float32x4(colours)) =
            mesh.attribute_mut(Mesh::ATTRIBUTE_COLOR)
        else {
            continue;
        };
        for range in &lit.parts {
            let Some(light) = light.get(&(lit.model, range.part)) else {
                continue;
            };
            write(colours, range, light);
        }
        debug!(
            "new light in {} vertices of model {} in {:?}",
            colours.len(),
            lit.model,
            clock.elapsed()
        );
    }
}

/// Puts the shown scene's own bake, added up for another light, in place of
/// the light it shows. The lightmaps' images are the caller's to replace.
pub(crate) fn vertex_light(
    world: &World,
    new: &kjk_game::viewer::NewLight,
    corners: &RoomCornerLight,
) -> NewLight {
    {
        let meshes = world.resource::<BakedLightMeshes>();
        let mut light = NewLight::new();
        for lit in &meshes.meshes {
            for range in &lit.parts {
                let part = match range.room {
                    false => (new.placeables.get(&lit.model))
                        .and_then(|of| of.meshes.get(range.part)?.as_ref()),
                    true => (corners.get(&lit.model))
                        .and_then(|parts| parts.get(range.part)?.as_ref()),
                };
                if let Some(part) = part.filter(|part| fits(range, part).is_some()) {
                    light.insert((lit.model, range.part), part.clone());
                }
            }
        }
        light
    }
}

/// Puts `light` in the colours of the shown scene's mesh number `mesh` that
/// carries the bake's light. False when there is no such mesh.
pub(crate) fn write_mesh(world: &mut World, light: &NewLight, mesh: usize) -> bool {
    let lit = world.resource::<BakedLightMeshes>().meshes.get(mesh).cloned();
    write_meshes(world, lit.as_slice(), light);
    lit.is_some()
}

/// The rooms' light per corner, by the room's model's number and the mesh's.
pub type RoomCornerLight = BTreeMap<usize, Vec<Option<Vec<[f32; 3]>>>>;

/// The light per corner of the rooms' meshes, read from the lightmaps
/// `textures`, one room on each thread. Each room decodes its lightmaps,
/// which took 82 ms a room on tat_m18aa, so a split bake works it out beside
/// the game.
pub fn room_corners(
    rooms: &BTreeMap<usize, std::sync::Arc<crate::spawn::RoomCorners>>,
    textures: &BTreeMap<String, TextureIr>,
) -> RoomCornerLight {
    let rooms: Vec<_> = rooms.iter().collect();
    let light = kjk_game::viewer::par_map(&rooms, |(_, room)| {
        let trunks = room.trunks.as_deref().map(Vec::as_slice);
        crate::room_flat_light::light(&room.ir, &room.draw, trunks, textures)
    });
    rooms.iter().map(|(model, _)| **model).zip(light).collect()
}

/// Whether the texture `name` of `scene` is a lightmap the bake made, or the
/// direction map of one.
fn is_lightmap(scene: &LoadedScene, name: &str) -> bool {
    let lower = name.to_ascii_lowercase();
    let base = lower.strip_suffix(DIR_LIGHTMAP_SUFFIX).unwrap_or(&lower);
    scene.stored_lightmaps.contains_key(base) || scene.unlit_lightmaps.contains(base)
}

/// Whether the synthesized unlit room mesh overrides in `shown` and `new` have
/// identical mesh topology and lightmap assignments, allowing an in-place
/// texture swap without rebuilding GPU vertex buffers.
fn same_unlit_meshes(shown: &LoadedScene, new: &LoadedScene) -> bool {
    if shown.unlit_lightmaps != new.unlit_lightmaps
        || shown.unlit_room_meshes.len() != new.unlit_room_meshes.len()
    {
        return false;
    }
    shown.unlit_room_meshes.iter().all(|(model, before)| {
        let Some(after) = new.unlit_room_meshes.get(model) else {
            return false;
        };
        before.len() == after.len()
            && before.iter().zip(after.iter()).all(|(a, b)| {
                a.lightmap == b.lightmap
                    && a.positions == b.positions
                    && a.uv2 == b.uv2
                    && a.indices == b.indices
            })
    })
}

/// What a texture must have in common with the one whose place it takes: its
/// width and height, its encoding, its number of mips and frames, and whether
/// it is a cube map.
fn kind(texture: &TextureIr) -> (u32, u32, Encoding, usize, usize, bool) {
    (
        texture.width,
        texture.height,
        texture.encoding,
        texture.mips.len(),
        texture.frames,
        texture.cube,
    )
}

/// The bake's light of part `part` of placeable `model` in `scene`.
fn part_light(scene: &LoadedScene, model: usize, part: usize) -> Option<&Vec<[f32; 3]>> {
    scene
        .probes
        .placeables
        .get(&model)?
        .meshes
        .get(part)?
        .as_ref()
}

/// Whether the vertices of `range`, whose colours are the first of `colours`,
/// show a light that anybody could tell from `light`.
fn shows_other(colours: &[[f32; 4]], range: &LitRange, light: &[[f32; 3]]) -> bool {
    let other = |shown: &[f32; 4], light: &[f32; 3]| {
        (shown.iter().zip(light)).any(|(a, b)| (a - b).abs() > SAME_LIGHT)
    };
    match &range.corners {
        None => colours.iter().zip(light).any(|(at, light)| other(at, light)),
        Some(corners) => (colours.iter().zip(corners))
            .any(|(at, corner)| light.get(*corner as usize).is_some_and(|light| other(at, light))),
    }
}

/// Puts `light` in the colours of the vertices of `range`.
fn write(colours: &mut [[f32; 4]], range: &LitRange, light: &[[f32; 3]]) {
    let colour = |[r, g, b]: [f32; 3]| [r, g, b, 1.0];
    match &range.corners {
        None => {
            for (at, light) in colours[range.first..].iter_mut().zip(light) {
                *at = colour(*light);
            }
        }
        Some(corners) => {
            for (at, corner) in colours[range.first..].iter_mut().zip(corners) {
                *at = colour(light[*corner as usize]);
            }
        }
    }
}

/// The number of vertices of the mesh that `range` covers, when `light`
/// has a light for each of them.
fn fits(range: &LitRange, light: &[[f32; 3]]) -> Option<usize> {
    match &range.corners {
        None => Some(light.len()),
        Some(corners) => corners
            .iter()
            .all(|&c| (c as usize) < light.len())
            .then_some(corners.len()),
    }
}

/// The new light of every part that carries the bake's light in its
/// vertices, or why the light of `new` cannot be put in place of the shown
/// scene's.
fn check(world: &World, new: &LoadedScene) -> Result<NewLight, String> {
    let Some(shown) = world
        .get_resource::<ActiveScenes>()
        .and_then(|scenes| scenes.primary())
    else {
        return Err("no scene is shown".into());
    };
    if shown.name != new.name || shown.models.len() != new.models.len() {
        return Err("the shown scene is of another area or has other models".into());
    }
    if !shown.baked || !new.baked {
        return Err("the shown scene or the new one shows no bake".into());
    }
    if shown.indirect_bake != new.indirect_bake {
        return Err("one bake leaves the suns' direct light out and the other does not".into());
    }
    if shown.dark_unlit != new.dark_unlit {
        return Err(
            "the new bake treats the surfaces with no lightmap otherwise (unlit.txt)".into(),
        );
    }
    if !same_unlit_meshes(shown, new) {
        return Err(
            "the new bake changes the set or layout of synthesized unlit room lightmaps (unlit_maps.txt)"
                .into(),
        );
    }
    let model =
        |placed: &kjk_game::viewer::Placed| (placed.ir.name.clone(), placed.ir.meshes.len());
    if !(shown.models.iter().map(model)).eq(new.models.iter().map(model)) {
        return Err("the new scene has other models".into());
    }
    if !shown.textures.keys().eq(new.textures.keys()) {
        return Err("the new scene has other textures".into());
    }
    // A lightmap of a model that is not one of the area's stored lightmaps,
    // such as a baked prop's or panel's (`project_props`), keeps its shown
    // image. It must not have changed.
    let others: std::collections::BTreeSet<&str> = (new.models.iter())
        .flat_map(|placed| placed.ir.meshes.iter())
        .filter_map(|mesh| mesh.lightmap.as_deref())
        .filter(|name| !is_lightmap(new, name))
        .collect();
    let others_changed = (others.into_iter())
        .flat_map(|name| [name.to_string(), format!("{name}{DIR_LIGHTMAP_SUFFIX}")])
        .any(|name| {
            let (before, after) = (shown.textures.get(&name), new.textures.get(&name));
            before.map(|texture| &texture.mips) != after.map(|texture| &texture.mips)
        });
    if others_changed {
        return Err("a lightmap that is not one of the area's stored lightmaps changed, such as a baked prop's".into());
    }
    let names = |scene: &LoadedScene| -> Vec<String> {
        (scene.textures.keys())
            .filter(|name| is_lightmap(scene, name))
            .cloned()
            .collect()
    };
    let lightmaps = names(new);
    if names(shown) != lightmaps {
        return Err("the new bake has other lightmaps".into());
    }
    // The spawned meshes and materials were made for the shown lightmaps'
    // size and format, so only a picture of the same kind can take a
    // lightmap's place.
    if let Some(name) = (lightmaps.iter())
        .find(|name| kind(&shown.textures[name.as_str()]) != kind(&new.textures[name.as_str()]))
    {
        return Err(format!(
            "the lightmap {name} has another size or format in the new bake"
        ));
    }
    let lit = |scene: &LoadedScene| -> Vec<(usize, Vec<Option<usize>>)> {
        (scene.probes.placeables.iter())
            .map(|(model, light)| {
                (
                    *model,
                    light
                        .meshes
                        .iter()
                        .map(|mesh| mesh.as_ref().map(Vec::len))
                        .collect(),
                )
            })
            .collect()
    };
    if lit(shown) != lit(new) {
        return Err("the bake lights other placeables, or other parts of them".into());
    }
    let meshes = world.resource::<BakedLightMeshes>();
    if meshes.rooms.keys().any(|model| *model >= new.models.len()) {
        return Err("a room with a light per corner is gone".into());
    }
    let corners = room_corners(&meshes.rooms, &new.textures);
    // A room's mesh that takes a light per corner from the new lightmaps and
    // took none from the old, or the other way round, is drawn otherwise.
    let shown_corners: std::collections::BTreeSet<(usize, usize)> = (meshes.meshes.iter())
        .flat_map(|lit| {
            lit.parts
                .iter()
                .filter(|range| range.room)
                .map(|range| (lit.model, range.part))
        })
        .collect();
    let new_corners: std::collections::BTreeSet<(usize, usize)> = (corners.iter())
        .flat_map(|(model, parts)| {
            (parts.iter().enumerate())
                .filter(|(_, light)| light.is_some())
                .map(|(part, _)| (*model, part))
        })
        .filter(|at| !meshes.refused.contains(at))
        .collect();
    if shown_corners != new_corners {
        return Err("other room meshes take a light per corner from the new lightmaps".into());
    }
    let assets = world.resource::<Assets<Mesh>>();
    let mut light = NewLight::new();
    for lit in &meshes.meshes {
        let Some(VertexAttributeValues::Float32x4(colours)) = assets
            .get(lit.mesh)
            .and_then(|mesh| mesh.attribute(Mesh::ATTRIBUTE_COLOR))
        else {
            return Err("a mesh lit by the bake keeps no colours in main memory".into());
        };
        for range in &lit.parts {
            let part = match range.room {
                false => part_light(new, lit.model, range.part),
                true => corners
                    .get(&lit.model)
                    .and_then(|parts| parts.get(range.part)?.as_ref()),
            };
            let Some(part) = part else {
                return Err("a part lit by the shown bake has no light in the new one".into());
            };
            if fits(range, part).is_none_or(|count| range.first + count > colours.len()) {
                return Err("a lit part has another number of vertices in the new bake".into());
            }
            light.insert((lit.model, range.part), part.clone());
        }
    }
    Ok(light)
}
