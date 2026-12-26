//! The mood of a place (`mood.wesl`): light and air that change as the
//! camera comes near, such as the red haze of Juhani's grove.
//!
//! A remastered room brings it (`room_art::Mood`). The pass reads the
//! finished frame and writes it back before the temporal resolve. It darkens
//! the light on surfaces, recolours the sky and adds a haze that glows
//! towards the sun. Far from the place it is not run at all.
//!
//! A mood can hang on a creature, by its tag. It fades away over `FADE`
//! seconds when that creature dies or leaves the area.
//!
//! It runs under Enhanced lighting with Volumetrics on. `KJK_MOOD=off` turns
//! it off, for a benchmark that measures what it costs. Never read by `sim`.

use std::collections::HashMap;
use std::sync::OnceLock;

use bevy::camera::{MainPassResolutionOverride, Viewport};
use bevy::core_pipeline::prepass::ViewPrepassTextures;
use bevy::core_pipeline::{Core3d, Core3dSystems, FullscreenShader};
use bevy::diagnostic::FrameCount;
use bevy::prelude::*;
use bevy::render::camera::ExtractedCamera;
use bevy::render::diagnostic::RecordDiagnostics;
use bevy::render::extract_resource::{ExtractResource, ExtractResourcePlugin};
use bevy::render::render_resource::binding_types::{
    texture_2d, texture_depth_2d, uniform_buffer, uniform_buffer_sized,
};
use bevy::render::render_resource::{
    BindGroupEntries, BindGroupLayoutDescriptor, BindGroupLayoutEntries, Buffer, BufferDescriptor,
    BufferUsages, CachedRenderPipelineId, ColorTargetState, ColorWrites, FragmentState, Operations,
    PipelineCache, RenderPassColorAttachment, RenderPassDescriptor, RenderPipelineDescriptor,
    ShaderStages, TextureFormat, TextureSampleType,
};
use bevy::render::renderer::{RenderContext, RenderDevice, RenderQueue, ViewQuery};
use bevy::render::view::{
    ExtractedView, RetainedViewEntity, ViewTarget, ViewUniform, ViewUniformOffset, ViewUniforms,
};
use bevy::render::{Render, RenderApp, RenderStartup, RenderSystems};

use kjk_game::lifecycle_view::SceneCamera;
use kjk_game::passes::{VolumetricsEnabled, VolumetricsPass};
use kjk_game::scene::room_switch::Preview;
use kjk_game::scene::{PrimaryScene, game_to_bevy};
use kjk_game::sim_host::{PresentedSnapshot, SceneSwap};

const SHADER: Handle<Shader> = crate::shaders::MOOD.handle();
/// The vectors of `mood.wesl`'s `Mood` after its `bounds`.
const VECTORS: usize = 10;
const UNIFORM_BYTES: u64 = 16 * (VECTORS as u64 + 1);
/// How many seconds the mood takes to go when its creature is gone.
const FADE: f32 = 8.0;
/// How far from the place's edge its haze still shows, in metres.
const SEEN: f32 = 150.0;

fn off() -> bool {
    static OFF: OnceLock<bool> = OnceLock::new();
    *OFF.get_or_init(|| std::env::var("KJK_MOOD").is_ok_and(|value| value.trim() == "off"))
}

/// The mood for this frame, as the shader reads it. `None` draws nothing.
#[derive(Resource, ExtractResource, Clone, Default)]
#[extract_app(bevy::render::RenderApp)]
struct MoodNow(Option<[Vec4; VECTORS]>);

pub struct MoodPlugin;

impl Plugin for MoodPlugin {
    fn build(&self, app: &mut App) {
        crate::shaders::MOOD.load(app);
        app.init_resource::<MoodNow>()
            .add_plugins(ExtractResourcePlugin::<MoodNow>::default())
            .add_systems(Last, follow);
        let Some(render_app) = app.get_sub_app_mut(RenderApp) else {
            return;
        };
        render_app
            .add_systems(RenderStartup, init)
            .add_systems(Render, prepare.in_set(RenderSystems::PrepareResources))
            .add_systems(
                Core3d,
                pass.after(VolumetricsPass)
                    .after(Core3dSystems::MainPass)
                    .before(Core3dSystems::EarlyPostProcess),
            );
    }
}

/// Whether a living creature tagged `tag` stands in the area. Before the
/// first snapshot, and in the model viewer, it counts as there.
fn stands(tag: &str, presented: Option<&PresentedSnapshot>, swap: Option<&SceneSwap>) -> bool {
    let (Some(presented), Some(swap)) = (presented, swap) else {
        return true;
    };
    let snapshot = presented.0.current();
    let objects = sim::Instances::in_snapshot(&swap.level, snapshot);
    snapshot.entities.iter().any(|entity| {
        objects
            .of_entity(entity)
            .is_some_and(|facts| facts.tag.eq_ignore_ascii_case(tag))
            && entity.object.as_ref().is_none_or(|object| !object.hidden)
            && entity
                .fighter
                .as_ref()
                .is_none_or(|fighter| fighter.alive())
    })
}

#[allow(clippy::too_many_arguments)]
fn follow(
    primary: PrimaryScene,
    preview: Option<Res<Preview>>,
    presented: Option<Res<PresentedSnapshot>>,
    swap: Option<Res<SceneSwap>>,
    cameras: Query<(&GlobalTransform, Has<VolumetricsEnabled>), SceneCamera>,
    time: Res<Time>,
    mut held: Local<Option<([f32; 3], f32)>>,
    mut now: ResMut<MoodNow>,
) {
    let clear = |now: &mut ResMut<MoodNow>| {
        if now.0.is_some() {
            now.0 = None;
        }
    };
    let Some((scene, mood)) = primary
        .get()
        .and_then(|scene| Some((scene, scene.images.room_art.mood.as_ref()?)))
    else {
        *held = None;
        return clear(&mut now);
    };
    let wanted = mood
        .creature
        .as_deref()
        .is_none_or(|tag| stands(tag, presented.as_deref(), swap.as_deref()));
    let wanted = f32::from(u8::from(wanted));
    // A new area starts with its mood as it is. Later changes fade.
    let strength = match *held {
        Some((at, strength)) if at == mood.at => {
            let most = time.delta_secs().min(0.25) / FADE;
            strength + (wanted - strength).clamp(-most, most)
        }
        _ => wanted,
    };
    *held = Some((mood.at, strength));
    let shown = preview.as_deref().is_none_or(Preview::remastered);
    let eye = cameras.iter().find(|(_, enabled)| *enabled);
    let (Some((eye, _)), true) = (eye, shown && strength > 0.0 && !off()) else {
        return clear(&mut now);
    };
    let place = game_to_bevy() * Vec3::from_array(mood.at);
    if eye.translation().xz().distance(place.xz()) > mood.outer + SEEN {
        return clear(&mut now);
    }
    let sun =
        kjk_game::light_probes::room_sun(scene, preview.as_deref()).map_or(Vec3::Y, |(way, _)| way);
    let rgb = |colour: [f32; 3]| Vec3::from_array(colour).extend(0.0);
    let [dark, middle, bright] = mood.sky;
    now.0 = Some([
        place.extend(strength),
        // The wisps drift with the clock, which wraps to keep its precision.
        Vec4::new(
            mood.inner,
            mood.outer,
            mood.height,
            time.elapsed_secs_wrapped(),
        ),
        Vec4::new(mood.density, mood.distance, 0.0, 0.0),
        sun.extend(0.0),
        rgb(mood.haze),
        rgb(mood.glow),
        rgb(mood.shade),
        rgb(dark),
        rgb(middle),
        rgb(bright),
    ]);
}

#[derive(Resource)]
struct Pipeline {
    layout: BindGroupLayoutDescriptor,
    fullscreen: FullscreenShader,
    ids: HashMap<TextureFormat, CachedRenderPipelineId>,
}

#[derive(Component)]
struct PipelineId(CachedRenderPipelineId);

fn init(mut commands: Commands, fullscreen: Res<FullscreenShader>) {
    commands.insert_resource(Pipeline {
        layout: BindGroupLayoutDescriptor::new(
            "mood",
            &BindGroupLayoutEntries::sequential(
                ShaderStages::FRAGMENT,
                (
                    texture_2d(TextureSampleType::Float { filterable: false }),
                    texture_depth_2d(),
                    uniform_buffer::<ViewUniform>(true),
                    uniform_buffer_sized(false, std::num::NonZeroU64::new(UNIFORM_BYTES)),
                ),
            ),
        ),
        fullscreen: fullscreen.clone(),
        ids: HashMap::new(),
    });
}

/// The pipeline for each view's frame format. An area without a mood never
/// compiles one.
fn prepare(
    mut commands: Commands,
    now: Res<MoodNow>,
    cache: Res<PipelineCache>,
    mut pipeline: ResMut<Pipeline>,
    views: Query<(Entity, &ExtractedView), With<VolumetricsEnabled>>,
) {
    if now.0.is_none() {
        return;
    }
    let Pipeline {
        layout,
        fullscreen,
        ids,
    } = &mut *pipeline;
    for (entity, view) in &views {
        let format = view.target_format;
        let id = *ids.entry(format).or_insert_with(|| {
            cache.queue_render_pipeline(RenderPipelineDescriptor {
                label: Some("mood".into()),
                layout: vec![layout.clone()],
                vertex: fullscreen.to_vertex_state(),
                fragment: Some(FragmentState {
                    shader: SHADER,
                    entry_point: Some("fragment".into()),
                    targets: vec![Some(ColorTargetState {
                        format,
                        blend: None,
                        write_mask: ColorWrites::ALL,
                    })],
                    ..default()
                }),
                ..default()
            })
        });
        commands.entity(entity).insert(PipelineId(id));
    }
}

type MoodView = (
    &'static ExtractedView,
    &'static ExtractedCamera,
    &'static ViewTarget,
    &'static ViewUniformOffset,
    &'static ViewPrepassTextures,
    Option<&'static MainPassResolutionOverride>,
    &'static PipelineId,
);

#[allow(clippy::too_many_arguments)]
fn pass(
    view: ViewQuery<MoodView, With<VolumetricsEnabled>>,
    pipeline: Option<Res<Pipeline>>,
    now: Res<MoodNow>,
    view_uniforms: Res<ViewUniforms>,
    frame: Res<FrameCount>,
    compiled: Res<kjk_game::pipelines::Compiled>,
    cache: Res<PipelineCache>,
    device: Res<RenderDevice>,
    queue: Res<RenderQueue>,
    (live_views, mut buffers): (
        Option<Res<kjk_game::view_cache::LiveViews>>,
        Local<HashMap<RetainedViewEntity, Buffer>>,
    ),
    mut ctx: RenderContext,
) {
    kjk_game::view_cache::prune(&mut buffers, live_views.as_deref());
    let (extracted, camera, target, offset, prepass, resolution, id) = view.into_inner();
    let (Some(mood), 0) = (now.0, kjk_game::render_options::overdraw_debug()) else {
        return;
    };
    let (Some(pipeline), Some(render), Some(view_binding), Some(depth)) = (
        pipeline,
        compiled.render(&cache, id.0),
        view_uniforms.uniforms.binding(),
        &prepass.depth,
    ) else {
        return;
    };
    let size = target.main_texture().size();
    let bounds = match Viewport::from_viewport_and_override(camera.viewport.as_ref(), resolution) {
        Some(vp) => {
            let end = vp.physical_position + vp.physical_size;
            [vp.physical_position.x, vp.physical_position.y, end.x, end.y]
        }
        None => [0, 0, size.width, size.height],
    };
    let mut bytes = Vec::with_capacity(UNIFORM_BYTES as usize);
    bytes.extend(bounds.iter().flat_map(|v| v.to_le_bytes()));
    for (index, mut vector) in mood.into_iter().enumerate() {
        if index == 2 {
            vector.z = (frame.0 % 64) as f32;
        }
        bytes.extend(vector.to_array().iter().flat_map(|v| v.to_le_bytes()));
    }
    let buffer = buffers
        .entry(extracted.retained_view_entity)
        .or_insert_with(|| {
            device.create_buffer(&BufferDescriptor {
                label: Some("mood"),
                size: UNIFORM_BYTES,
                usage: BufferUsages::UNIFORM | BufferUsages::COPY_DST,
                mapped_at_creation: false,
            })
        });
    queue.write_buffer(buffer, 0, &bytes);
    let post = target.post_process_write();
    let bindings = device.create_bind_group(
        "mood",
        &cache.get_bind_group_layout(&pipeline.layout),
        &BindGroupEntries::sequential((
            post.source,
            &depth.texture.default_view,
            view_binding,
            buffer.as_entire_binding(),
        )),
    );
    let diagnostics = ctx.diagnostic_recorder();
    let diagnostics = diagnostics.as_deref();
    let time_span = diagnostics.time_span(ctx.command_encoder(), "mood");
    {
        let mut pass = ctx
            .command_encoder()
            .begin_render_pass(&RenderPassDescriptor {
                label: Some("mood"),
                color_attachments: &[Some(RenderPassColorAttachment {
                    view: post.destination,
                    depth_slice: None,
                    resolve_target: None,
                    ops: Operations::default(),
                })],
                depth_stencil_attachment: None,
                timestamp_writes: None,
                occlusion_query_set: None,
                multiview_mask: None,
            });
        pass.set_pipeline(render);
        pass.set_bind_group(0, &bindings, &[offset.offset]);
        pass.draw(0..3, 0..1);
    }
    time_span.end(ctx.command_encoder());
}
