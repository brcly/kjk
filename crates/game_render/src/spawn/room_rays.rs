//! Build the ray data for a streamed surface only when tracing needs it.
use std::sync::{Arc, OnceLock};

use bevy::prelude::*;
use kjk_game::scene::SceneContent;

use crate::ray_structures::RayTriLocal;

/// Ray hits are indexed by triangle number. Keep the base and its matching
/// surface data together when a camera swaps in a fine draw. The base handle
/// is held by the streamed piece for the lifetime of the entity.
#[derive(Component)]
pub(crate) struct RaySurface {
    pub base: AssetId<Mesh>,
    model: usize,
    part: usize,
    glow: [f32; 3],
    lamp_texels: bool,
    triangles: OnceLock<Arc<Vec<RayTriLocal>>>,
}

impl RaySurface {
    pub(super) fn new(
        base: AssetId<Mesh>,
        model: usize,
        part: usize,
        glow: [f32; 3],
        lamp_texels: bool,
    ) -> Self {
        Self {
            base,
            model,
            part,
            glow,
            lamp_texels,
            triangles: OnceLock::new(),
        }
    }

    /// No extra triangle records on a device or setting that never traces.
    pub(crate) fn triangles(&self, scene: &SceneContent) -> &Arc<Vec<RayTriLocal>> {
        self.triangles.get_or_init(|| {
            let part = &scene.0.models[self.model].ir.meshes[self.part];
            let small = part
                .texture
                .as_ref()
                .and_then(|name| scene.0.textures.get(name))
                .and_then(super::SmallTex::from_ir);
            Arc::new(super::build_ray_tris(
                &part.positions,
                &part.uv1,
                &part.indices,
                Mat4::IDENTITY,
                small.as_ref(),
                self.glow,
                part.diffuse,
                self.lamp_texels,
            ))
        })
    }
}
