//! DLSS Ray Reconstruction: when it runs, and the pictures it reads.
//!
//! Ray Reconstruction is a mode of NVIDIA's DLSS. It takes the place of the
//! upscaling (`dlss_pass`), and also removes the noise of the ray-traced
//! light, shadows and reflections. For that it needs to know what each
//! surface is like, not only its final colour.
//!
//! - The main opaque pass writes two more colour targets while it runs
//!   (`ViewSurfaces`): the surface's colour with its roughness, and its
//!   reflectance with the strength of its reflection. `detail_normals` adds
//!   the targets to the pass and to its pipelines.
//! - A compute pass (`game_render::reconstruct`) turns them into the
//!   pictures NVIDIA asks for (`ViewGuides`).
//! - `dlss_pass` hands them to NVIDIA's library.
//!
//! The view's pipelines must change when the targets come and go. Bevy makes
//! them anew when the view's key changes, so the scene camera carries
//! `ShadowFilteringMethod::Temporal` while Ray Reconstruction runs. That
//! setting is part of the key and changes no binding. Only Bevy's own
//! shadow maps read it, and kjk draws its shadows without them.

use std::sync::atomic::{AtomicBool, Ordering};

use bevy::light::ShadowFilteringMethod;
use bevy::prelude::*;
use bevy::render::extract_resource::{ExtractResource, ExtractResourcePlugin};
use bevy::render::render_resource::{
    Extent3d, TextureDescriptor, TextureDimension, TextureFormat, TextureUsages,
};
use bevy::render::renderer::RenderDevice;
use bevy::render::texture::{CachedTexture, TextureCache};
use bevy::render::view::{ExtractedView, ViewTarget};
use bevy::render::{Render, RenderApp, RenderSystems};
use bevy::shader::ShaderDefVal;

use crate::lifecycle_view::SceneCamera;
use crate::prepasses::{DeclarePrepassNeeds, DepthCoverage, Need, PrepassNeeds};
use crate::render_options::RayQueries;
use crate::rolloff::LightingMode;
use crate::temporal::{Antialias, Temporal, Upscaler};
use crate::visual_settings::VisualSettings;

/// The format of both surface targets. The colours are kept on the sRGB
/// curve, which gives dark colours enough steps.
pub const SURFACE_FORMAT: TextureFormat = TextureFormat::Rgba8UnormSrgb;
/// The format of the two colour guides. NVIDIA does not take sRGB ones.
pub const ALBEDO_FORMAT: TextureFormat = TextureFormat::Rgba8Unorm;
/// The format of the normals with the roughness, and of the reflections'
/// motion.
pub const WIDE_FORMAT: TextureFormat = TextureFormat::Rgba16Float;

/// The shader definition Bevy gives every mesh pipeline of a view that
/// carries `ShadowFilteringMethod::Temporal`.
const VIEW_DEF: &str = "SHADOW_FILTER_METHOD_TEMPORAL";

/// Whether the guide pass's shader is compiled (`game_render::reconstruct`).
/// Until then DLSS upscales as usual, since a frame without guides could
/// not be drawn.
static GUIDES_READY: AtomicBool = AtomicBool::new(false);

pub fn set_guides_ready() {
    GUIDES_READY.store(true, Ordering::Release);
}

/// Whether Ray Reconstruction can run here, and whether it runs.
#[derive(Resource, ExtractResource, Clone, Copy, Debug, Default, PartialEq, Eq)]
#[extract_app(bevy::render::RenderApp)]
pub struct RayReconstruction {
    /// The card, its driver and this build have it, and it has not failed.
    pub available: bool,
    pub on: bool,
}

/// Whether Ray Reconstruction runs: the player wants it, DLSS or DLAA draws
/// the frame, and rays are traced under Enhanced lighting.
pub fn wanted(available: bool, asked: bool, used: Antialias, traced: bool, enhanced: bool) -> bool {
    available
        && asked
        && traced
        && enhanced
        && matches!(used, Antialias::Upscale(Upscaler::Dlss, _))
}

/// Whether the mesh pipeline draws in a view with the surface targets.
pub fn in_view(defs: &[ShaderDefVal]) -> bool {
    defs.iter()
        .any(|def| matches!(def, ShaderDefVal::Bool(name, true) if name == VIEW_DEF))
}

/// The filter a scene camera carries while Ray Reconstruction runs or not.
/// Bevy never takes the component off a camera's render side, so it is
/// changed and not removed. `Gaussian` is what a camera without one has.
pub fn view_filter(on: bool) -> ShadowFilteringMethod {
    if on {
        ShadowFilteringMethod::Temporal
    } else {
        ShadowFilteringMethod::Gaussian
    }
}

/// The surface targets of a view, while Ray Reconstruction runs.
#[derive(Component)]
pub struct ViewSurfaces {
    /// The surface's own colour, and its roughness in the alpha.
    pub colour: CachedTexture,
    /// How it reflects seen from straight above, and in the alpha how much
    /// of a reflection it is drawn with (0 for none).
    pub shine: CachedTexture,
}

/// The pictures NVIDIA's library reads beside the frame, its depth and its
/// motion.
#[derive(Component)]
pub struct ViewGuides {
    pub diffuse_albedo: CachedTexture,
    pub specular_albedo: CachedTexture,
    pub normal_roughness: CachedTexture,
    /// How far what a surface mirrors moved on the screen.
    pub specular_motion: CachedTexture,
}

pub struct RayReconstructionPlugin;

impl Plugin for RayReconstructionPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<RayReconstruction>()
            .add_plugins(ExtractResourcePlugin::<RayReconstruction>::default())
            .add_systems(
                Last,
                choose
                    .in_set(DeclarePrepassNeeds)
                    .after(crate::temporal::Applied),
            );
        if let Some(render_app) = app.get_sub_app_mut(RenderApp) {
            render_app.add_systems(Render, prepare.in_set(RenderSystems::PrepareResources));
        }
    }
}

#[cfg(dlss)]
fn supported(world: &World) -> bool {
    world.contains_resource::<bevy::anti_alias::dlss::DlssRayReconstructionSupported>()
        && !world
            .get_resource::<crate::dlss_pass::DlssStatus>()
            .is_some_and(crate::dlss_pass::DlssStatus::reconstruction_failed)
}

#[cfg(not(dlss))]
fn supported(_world: &World) -> bool {
    false
}

fn choose(
    world: &mut World,
    cameras: &mut QueryState<(Entity, Option<&ShadowFilteringMethod>), SceneCamera>,
) {
    let available = supported(world);
    let on = GUIDES_READY.load(Ordering::Acquire)
        && wanted(
            available,
            crate::visual_settings::active(world.get_resource::<VisualSettings>())
                .ray_reconstruction,
            world.resource::<Temporal>().used,
            world.get_resource::<RayQueries>().is_some_and(|q| q.traced),
            world
                .get_resource::<LightingMode>()
                .is_some_and(|mode| mode.enhanced()),
        );
    let now = RayReconstruction { available, on };
    let mut state = world.resource_mut::<RayReconstruction>();
    if *state != now {
        info!(target: "display", available, on, "DLSS Ray Reconstruction");
        *state = now;
    }
    if on {
        world.resource_mut::<PrepassNeeds>().declare(
            "ray reconstruction",
            Need {
                depth: DepthCoverage::Full,
                normals: true,
                motion: true,
            },
        );
    }
    let filter = view_filter(on);
    let stale: Vec<Entity> = cameras
        .iter(world)
        // A camera that never had it is left alone.
        .filter(|(_, had)| had.is_some_and(|had| *had != filter) || (on && had.is_none()))
        .map(|(entity, _)| entity)
        .collect();
    for entity in stale {
        world.entity_mut(entity).insert(filter);
    }
}

type ReconstructedView = (
    Entity,
    &'static ViewTarget,
    Option<&'static ShadowFilteringMethod>,
    Has<ViewSurfaces>,
);

fn prepare(
    mut commands: Commands,
    mut textures: ResMut<TextureCache>,
    device: Res<RenderDevice>,
    views: Query<ReconstructedView, With<ExtractedView>>,
) {
    for (entity, target, filter, had) in &views {
        if filter != Some(&ShadowFilteringMethod::Temporal) {
            if had {
                commands
                    .entity(entity)
                    .remove::<(ViewSurfaces, ViewGuides)>();
            }
            continue;
        }
        let size = target.main_texture().size();
        let mut make = |label, format, usage| {
            textures.get(
                &device,
                TextureDescriptor {
                    label: Some(label),
                    size: Extent3d {
                        width: size.width,
                        height: size.height,
                        depth_or_array_layers: 1,
                    },
                    mip_level_count: 1,
                    sample_count: 1,
                    dimension: TextureDimension::D2,
                    format,
                    usage: usage | TextureUsages::TEXTURE_BINDING,
                    view_formats: &[],
                },
            )
        };
        let drawn = TextureUsages::RENDER_ATTACHMENT;
        let stored = TextureUsages::STORAGE_BINDING;
        let surfaces = ViewSurfaces {
            colour: make("surface_colour", SURFACE_FORMAT, drawn),
            shine: make("surface_shine", SURFACE_FORMAT, drawn),
        };
        let guides = ViewGuides {
            diffuse_albedo: make("guide_diffuse_albedo", ALBEDO_FORMAT, stored),
            specular_albedo: make("guide_specular_albedo", ALBEDO_FORMAT, stored),
            normal_roughness: make("guide_normal_roughness", WIDE_FORMAT, stored),
            specular_motion: make("guide_specular_motion", WIDE_FORMAT, stored),
        };
        commands.entity(entity).insert((surfaces, guides));
    }
}
