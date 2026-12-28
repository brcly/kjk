//! The compute pass that makes the pictures DLSS Ray Reconstruction reads
//! (`kjk_game::ray_reconstruction`, `reconstruct.wesl`). It runs just before
//! DLSS, and only while Ray Reconstruction runs.

use bevy::core_pipeline::prepass::{
    PreviousViewData, PreviousViewUniformOffset, PreviousViewUniforms, ViewPrepassTextures,
};
use bevy::core_pipeline::{Core3d, Core3dSystems};
use bevy::prelude::*;
use bevy::render::diagnostic::RecordDiagnostics;
use bevy::render::render_resource::binding_types::{
    acceleration_structure, texture_2d, texture_depth_2d, texture_storage_2d, uniform_buffer,
};
use bevy::render::render_resource::{
    BindGroupEntries, BindGroupLayoutDescriptor, BindGroupLayoutEntries, CachedComputePipelineId,
    ComputePassDescriptor, ComputePipelineDescriptor, PipelineCache, ShaderStages,
    StorageTextureAccess, TextureSampleType,
};
use bevy::render::renderer::{RenderContext, RenderDevice, ViewQuery};
use bevy::render::view::{ExtractedView, ViewUniform, ViewUniformOffset, ViewUniforms};
use bevy::render::{Render, RenderApp, RenderStartup, RenderSystems};

use crate::ray_structures::RayStructures;
use kjk_game::detail_normals::ViewDetailNormals;
use kjk_game::ray_reconstruction::{
    ALBEDO_FORMAT, ViewGuides, ViewSurfaces, WIDE_FORMAT, set_guides_ready,
};

const SHADER: Handle<Shader> = crate::shaders::RECONSTRUCT.handle();

#[derive(Resource)]
struct GuidePass {
    layout: BindGroupLayoutDescriptor,
    pipeline: CachedComputePipelineId,
}

pub struct ReconstructPlugin;

impl Plugin for ReconstructPlugin {
    fn build(&self, _app: &mut App) {}

    fn finish(&self, app: &mut App) {
        // Only a build with DLSS has a use for the pictures, and only a card
        // that traces rays can compile the shader.
        if !cfg!(feature = "dlss") || !kjk_game::render_options::available() {
            return;
        }
        crate::shaders::RECONSTRUCT.load(app);
        let Some(render_app) = app.get_sub_app_mut(RenderApp) else {
            return;
        };
        render_app
            .add_systems(RenderStartup, init)
            .add_systems(Render, note_ready.in_set(RenderSystems::Prepare))
            .add_systems(
                Core3d,
                pass.after(Core3dSystems::MainPass)
                    .before(Core3dSystems::EarlyPostProcess),
            );
    }
}

fn init(mut commands: Commands, cache: Res<PipelineCache>) {
    let plain = || texture_2d(TextureSampleType::Float { filterable: false });
    let write = StorageTextureAccess::WriteOnly;
    let layout = BindGroupLayoutDescriptor::new(
        "reconstruct",
        &BindGroupLayoutEntries::sequential(
            ShaderStages::COMPUTE,
            (
                uniform_buffer::<ViewUniform>(true),
                uniform_buffer::<PreviousViewData>(true),
                texture_depth_2d(),
                plain(),
                plain(),
                plain(),
                plain(),
                plain(),
                acceleration_structure(),
                texture_storage_2d(ALBEDO_FORMAT, write),
                texture_storage_2d(ALBEDO_FORMAT, write),
                texture_storage_2d(WIDE_FORMAT, write),
                texture_storage_2d(WIDE_FORMAT, write),
            ),
        ),
    );
    let pipeline = cache.queue_compute_pipeline(ComputePipelineDescriptor {
        label: Some("reconstruct_guides".into()),
        layout: vec![layout.clone()],
        shader: SHADER,
        entry_point: Some("main".into()),
        ..default()
    });
    commands.insert_resource(GuidePass { layout, pipeline });
}

/// Says once that the pass can run (`ray_reconstruction::choose`).
fn note_ready(pass: Res<GuidePass>, cache: Res<PipelineCache>, mut said: Local<bool>) {
    if !*said && cache.get_compute_pipeline(pass.pipeline).is_some() {
        set_guides_ready();
        *said = true;
    }
}

type GuideView = (
    &'static ExtractedView,
    &'static ViewUniformOffset,
    &'static PreviousViewUniformOffset,
    &'static ViewPrepassTextures,
    &'static ViewDetailNormals,
    &'static ViewSurfaces,
    &'static ViewGuides,
    Option<&'static bevy::camera::MainPassResolutionOverride>,
);

#[allow(clippy::too_many_arguments)]
fn pass(
    view: Option<ViewQuery<GuideView>>,
    guide_pass: Res<GuidePass>,
    structures: Option<Res<RayStructures>>,
    views: Res<ViewUniforms>,
    past: Res<PreviousViewUniforms>,
    cache: Res<PipelineCache>,
    device: Res<RenderDevice>,
    mut ctx: RenderContext,
) {
    let (Some(view), Some(structures), Some(pipeline)) = (
        view,
        structures,
        cache.get_compute_pipeline(guide_pass.pipeline),
    ) else {
        return;
    };
    let (extracted, offset, past_offset, prepass, normals, surfaces, guides, resolution) =
        view.into_inner();
    let (Some(depth), Some(motion), Some(normal), Some(view_binding), Some(past_binding)) = (
        &prepass.depth,
        &prepass.motion_vectors,
        &prepass.normal,
        views.uniforms.binding(),
        past.uniforms.binding(),
    ) else {
        return;
    };
    let size = resolution.map_or(extracted.viewport.zw(), |size| size.0);
    let bind_group = device.create_bind_group(
        "reconstruct",
        &cache.get_bind_group_layout(&guide_pass.layout),
        &BindGroupEntries::sequential((
            view_binding,
            past_binding,
            &depth.texture.default_view,
            &motion.texture.default_view,
            &normal.texture.default_view,
            &normals.0.default_view,
            &surfaces.colour.default_view,
            &surfaces.shine.default_view,
            structures.tlas().as_binding(),
            &guides.diffuse_albedo.default_view,
            &guides.specular_albedo.default_view,
            &guides.normal_roughness.default_view,
            &guides.specular_motion.default_view,
        )),
    );
    let diagnostics = ctx.diagnostic_recorder();
    let diagnostics = diagnostics.as_deref();
    let mut compute = ctx
        .command_encoder()
        .begin_compute_pass(&ComputePassDescriptor {
            label: Some("reconstruct_guides"),
            timestamp_writes: None,
        });
    let span = diagnostics.pass_span(&mut compute, "reconstruct_guides");
    compute.set_pipeline(pipeline);
    compute.set_bind_group(0, &bind_group, &[offset.offset, past_offset.offset]);
    compute.dispatch_workgroups(size.x.div_ceil(8), size.y.div_ceil(8), 1);
    span.end(&mut compute);
}
