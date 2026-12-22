//! Build the ray data for a streamed surface only when tracing needs it.
use std::sync::{Arc, OnceLock};

use bevy::prelude::*;
use kjk_game::scene::{ActiveScenes, RenderCell};
use kjk_game::vram_pool::StreamSlot;

use crate::ray_structures::RayTriLocal;

/// Ray hits are indexed by triangle number. Keep the base and its matching
/// surface data together when a camera swaps in a fine draw. The base handle
/// is held by the streamed piece for the lifetime of the entity.
#[derive(Component)]
pub(crate) struct RaySurface {
    pub base: AssetId<Mesh>,
    slot: Option<StreamSlot>,
    model: usize,
    part: usize,
    /// Taken at spawn. The scene drops its pictures' pixels soon after.
    small: Option<Arc<super::SmallTex>>,
    /// The room's grime map, held here for the same reason.
    grime: Option<super::RoomGrime>,
    glow: [f32; 3],
    lamp_texels: bool,
    triangles: OnceLock<Arc<Vec<RayTriLocal>>>,
}

impl RaySurface {
    pub(super) fn new(
        base: AssetId<Mesh>,
        (slot, model, part): (Option<StreamSlot>, usize, usize),
        (small, grime): (Option<Arc<super::SmallTex>>, Option<super::RoomGrime>),
        glow: [f32; 3],
        lamp_texels: bool,
    ) -> Self {
        Self {
            base,
            slot,
            model,
            part,
            small,
            grime,
            glow,
            lamp_texels,
            triangles: OnceLock::new(),
        }
    }

    /// No extra triangle records on a device or setting that never traces.
    /// `None` when the surface's scene is gone.
    pub(crate) fn triangles(&self, scenes: &ActiveScenes) -> Option<&Arc<Vec<RayTriLocal>>> {
        if let Some(made) = self.triangles.get() {
            return Some(made);
        }
        let scene = match self.slot {
            Some(slot) => scenes.get(RenderCell(slot)),
            None => scenes.primary(),
        }?;
        let part = scene.models.get(self.model)?.ir.meshes.get(self.part)?;
        Some(self.triangles.get_or_init(|| {
            Arc::new(super::build_ray_tris(
                &part.positions,
                &part.uv1,
                &part.indices,
                Mat4::IDENTITY,
                self.small.as_deref(),
                self.glow,
                part.diffuse,
                self.lamp_texels,
                self.grime.as_ref().map(|(g, map, at)| (g, map, *at)),
            ))
        }))
    }
}
