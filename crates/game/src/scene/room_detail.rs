//! Stream the fine geometry of opt-in room packs. A complete base mesh
//! remains on every draw. Neither visibility nor game state owns the LOD.
use super::{Culling, FlyCamera, SceneContent, SharedImages, game_to_bevy};
use crate::viewer::room_art::{Assets as RoomAssets, Detail};
use asset_odyssey::texture::TextureIr;
use bevy::asset::RenderAssetUsages;
use bevy::camera::primitives::Aabb;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::prelude::*;
use bevy::tasks::{AsyncComputeTaskPool, Task, block_on, poll_once};
use console::DumpFacts;
use std::collections::BTreeMap;

impl SharedImages {
    /// Alias only immutable room pixels. TXI, probe, light and material
    /// bindings still use their own names. No global cross-area cache.
    pub(crate) fn for_rooms(room_art: RoomAssets, textures: &BTreeMap<String, TextureIr>) -> Self {
        let mut shared_mip_bytes = 0;
        let mut aliases = BTreeMap::new();
        let mut known = BTreeMap::new();
        if !room_art.textures.is_empty() {
            // Use the final mip identity after any copy-on-write changes. All
            // the Arcs remain alive in textures until this local map goes away.
            for (name, tex) in textures {
                if !crate::viewer::room_art::pixels::eligible(&room_art.textures, name, tex) {
                    continue;
                }
                let key = (
                    tex.width,
                    tex.height,
                    tex.encoding as u8,
                    std::sync::Arc::as_ptr(&tex.mips),
                );
                let source = *known.entry(key).or_insert(name);
                if source != name {
                    shared_mip_bytes += tex.mips_byte_size();
                    aliases.insert(name.clone(), source.clone());
                }
            }
        }
        Self {
            room_art,
            room_aliases: aliases,
            shared_mip_bytes,
            ..Default::default()
        }
    }
}

const NEAR: f32 = 5.0;
const FAR: f32 = 6.0;
const PREFETCH: f32 = 7.0;
const RELEASE: f32 = 9.0;
const MAX_IN_FLIGHT: usize = 3;

#[derive(Component)]
pub struct Piece {
    room: usize,
    source: Detail,
    low: Vec3,
    high: Vec3,
    base: Handle<Mesh>,
    state: State,
    idle: f32,
}

enum State {
    Base,
    Reading(Task<Result<Mesh, String>>),
    Ready(Handle<Mesh>, u8),
    Failed,
}

pub fn attach(
    commands: &mut Commands,
    entity: Entity,
    room: usize,
    offset: [f32; 3],
    base: Handle<Mesh>,
    source: &Detail,
) {
    let min = Vec3::from_array(source.low);
    let max = Vec3::from_array(source.high);
    let origin = Vec3::from_array(offset);
    commands.entity(entity).insert((
        Aabb::from_min_max(min, max),
        Piece {
            room,
            source: source.clone(),
            low: origin + min,
            high: origin + max,
            base,
            state: State::Base,
            idle: 0.0,
        },
    ));
}

/// A validated streamed surface is static and lightmapped. It has no
/// skin, tint, alpha or vertex lighting. Omitting the constant white colour
/// saves 16 bytes per vertex and the material already treats it as white.
pub fn base_mesh(part: &asset_odyssey::model::MeshIr, usage: RenderAssetUsages) -> Mesh {
    let mut mesh = Mesh::new(PrimitiveTopology::TriangleList, usage);
    mesh.insert_attribute(Mesh::ATTRIBUTE_POSITION, part.positions.clone());
    mesh.insert_attribute(Mesh::ATTRIBUTE_NORMAL, part.normals.clone());
    mesh.insert_attribute(Mesh::ATTRIBUTE_UV_0, part.uv1.clone());
    mesh.insert_attribute(Mesh::ATTRIBUTE_UV_1, part.uv2.clone());
    mesh.insert_indices(index_buffer(
        part.positions.len(),
        part.indices.iter().copied(),
    ));
    mesh
}

/// Both input formats check every index against the vertex count before
/// narrowing it. Larger pieces still draw with the original 32-bit indices.
fn index_buffer(count: usize, indices: impl Iterator<Item = u32>) -> Indices {
    if count <= u16::MAX as usize + 1 {
        Indices::U16(indices.map(|i| i as u16).collect())
    } else {
        Indices::U32(indices.collect())
    }
}

/// Only the background task opens the fine mesh. All retained vertices
/// must be within the box used for both visibility and distance.
fn read(source: Detail) -> Result<Mesh, String> {
    let file = std::fs::File::open(&source.file).map_err(|e| e.to_string())?;
    let corners = source.triangles * 3;
    let mut bytes = Vec::new();
    use std::io::Read;
    file.take((13 + corners * 44) as u64)
        .read_to_end(&mut bytes)
        .map_err(|e| e.to_string())?;
    let bytes = crate::viewer::room_art::unpack(bytes, 12 + corners * 44)?;
    if bytes.len() < 12
        || &bytes[..4] != b"KJD1"
        || blake3::hash(&bytes).to_hex().as_str() != source.key
    {
        return Err("invalid detail header or content hash".into());
    }
    let uint = |s: &[u8]| u32::from_le_bytes([s[0], s[1], s[2], s[3]]);
    let count = uint(&bytes[4..]) as usize;
    if count == 0
        || count > corners
        || uint(&bytes[8..]) as usize != corners
        || bytes.len() != 12 + 40 * count + 4 * corners
    {
        return Err("invalid detail buffer lengths".into());
    }
    let (vertices, indices) = bytes[12..].split_at(40 * count);
    let mut p = Vec::with_capacity(count);
    let mut n = Vec::with_capacity(count);
    let mut uv = Vec::with_capacity(count);
    let mut light = Vec::with_capacity(count);
    for vertex in vertices.as_chunks::<40>().0 {
        let v: [f32; 10] = std::array::from_fn(|i| f32::from_bits(uint(&vertex[4 * i..])));
        let len = v[3] * v[3] + v[4] * v[4] + v[5] * v[5];
        if !v.iter().all(|v| v.is_finite())
            || !(0.98..1.02).contains(&len)
            || !(0..3).all(|i| (source.low[i]..=source.high[i]).contains(&v[i]))
        {
            return Err("invalid detail vertex".into());
        }
        p.push([v[0], v[1], v[2]]);
        n.push([v[3], v[4], v[5]]);
        uv.push([v[6], v[7]]);
        light.push([v[8], v[9]]);
    }
    let indices = indices.as_chunks::<4>().0.iter().map(|v| uint(v));
    if indices.clone().any(|i| i as usize >= count) {
        return Err("invalid detail index".into());
    }
    let mut mesh = Mesh::new(
        PrimitiveTopology::TriangleList,
        RenderAssetUsages::RENDER_WORLD,
    );
    mesh.insert_attribute(Mesh::ATTRIBUTE_POSITION, p);
    mesh.insert_attribute(Mesh::ATTRIBUTE_NORMAL, n);
    mesh.insert_attribute(Mesh::ATTRIBUTE_UV_0, uv);
    mesh.insert_attribute(Mesh::ATTRIBUTE_UV_1, light);
    mesh.insert_indices(index_buffer(count, indices));
    Ok(mesh)
}

pub fn update(
    camera: Query<&Transform, With<FlyCamera>>,
    scene: Option<Res<SceneContent>>,
    culling: Res<Culling>,
    time: Res<Time<Real>>,
    mut pieces: Query<(Entity, &mut Piece, &mut Mesh3d, &Visibility)>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut facts: ResMut<DumpFacts>,
) {
    let (Ok(camera), Some(scene)) = (camera.single(), scene) else {
        return;
    };
    let aliases = scene.0.images.room_aliases.len();
    if pieces.is_empty() && aliases == 0 {
        if facts.wanted() {
            facts.0.remove("room_detail");
        }
        return;
    }
    let eye = game_to_bevy().inverse() * camera.translation;
    let mut pending = Vec::new();
    let dump = facts.wanted();
    let mut reading = 0;
    let mut resident = 0;
    let mut drawn = 0;
    let mut failed = 0;
    let mut triangles = 0;
    let mut uploads = 0;
    for (entity, mut piece, mut draw, visibility) in &mut pieces {
        let distance = eye.distance(eye.clamp(piece.low, piece.high));
        let wanted = *visibility != Visibility::Hidden
            && culling.picked.get(piece.room).copied().unwrap_or(true);
        if wanted && distance <= RELEASE {
            piece.idle = 0.0;
        } else {
            piece.idle += time.delta_secs().min(0.1);
        }
        // Delay eviction across a quick reversal or graphics toggle.
        if piece.idle >= 1.5 && !matches!(piece.state, State::Base | State::Failed) {
            draw.0 = piece.base.clone();
            piece.state = State::Base;
        }
        if let State::Reading(task) = &mut piece.state
            && uploads < 2
            && let Some(result) = block_on(poll_once(task))
        {
            piece.state = match result {
                Ok(mesh) => {
                    uploads += 1;
                    State::Ready(meshes.add(mesh), 2)
                }
                Err(why) => {
                    warn!(
                        "Keeping base mesh for {}: {why}",
                        piece.source.file.display()
                    );
                    State::Failed
                }
            };
        }
        let piece = &mut *piece;
        match &mut piece.state {
            State::Base if wanted && distance <= PREFETCH => pending.push((distance, entity)),
            State::Reading(_) => reading += 1,
            State::Failed => failed += 1,
            State::Ready(handle, warm) => {
                resident += 1;
                if *warm != 0 {
                    *warm -= 1;
                } else if distance <= NEAR && wanted && draw.0 != *handle {
                    draw.0 = handle.clone();
                } else if distance > FAR && draw.0 != piece.base {
                    draw.0 = piece.base.clone();
                }
                if dump && draw.0 == *handle && wanted {
                    drawn += 1;
                    triangles += piece.source.triangles;
                }
            }
            _ => {}
        }
    }
    pending.sort_unstable_by(|a, b| a.0.total_cmp(&b.0));
    for (_, entity) in pending.iter().take(MAX_IN_FLIGHT.saturating_sub(reading)) {
        if let Ok((_, mut piece, ..)) = pieces.get_mut(*entity) {
            let source = piece.source.clone();
            piece.state =
                State::Reading(AsyncComputeTaskPool::get().spawn(async move { read(source) }));
            reading += 1;
        }
    }
    if !dump {
        return;
    }
    facts.0.insert(
        "room_detail".into(),
        serde_json::json!({
            "groups": pieces.iter().len(), "reading": reading, "resident": resident,
            "near": drawn, "near_triangles": triangles, "failed": failed, "shared_images": aliases,
            "shared_mip_bytes": scene.0.images.shared_mip_bytes,
        }),
    );
}
