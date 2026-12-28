//! DLSS Frame Generation (`display.frame_gen = "dlss"`), in builds with DLSS.
//!
//! It takes the place of FidelityFX in the worker (`worker.rs`). The
//! presenter, the interface and the pacing are the same for both.

use std::sync::{Arc, Mutex};

use bevy::log::info;
use bevy::math::DMat4;
use dlss_wgpu::DlssSdk;
use dlss_wgpu::frame_generation::{
    DlssFrameGeneration, DlssFrameGenerationParameters, most_generated_frames,
};

use super::FrameGenStatus;
use super::worker::{ContextKey, DispatchReply, FgDispatch, forced_failure};

/// How far DLSS is told the world goes. The game's depth has no far end.
const FAR: f32 = 10_000.0;

/// What DLSS Frame Generation is made with.
pub(super) struct Gear {
    sdk: Arc<Mutex<DlssSdk>>,
    adapter: wgpu::Adapter,
}

impl Gear {
    /// None when the graphics card has no DLSS Frame Generation.
    pub(super) fn new(sdk: Arc<Mutex<DlssSdk>>, adapter: wgpu::Adapter) -> Option<Self> {
        let most = most_generated_frames(&sdk);
        info!(
            "DLSS Frame Generation: the graphics card makes up to {most} frames for each drawn one"
        );
        (most > 0).then_some(Self { sdk, adapter })
    }
}

/// DLSS Frame Generation for one window size.
pub(super) struct Live {
    pub(super) key: ContextKey,
    feature: DlssFrameGeneration,
    /// The camera of the frame before: from the world to the picture.
    last_camera: Option<DMat4>,
}

pub(super) fn create(
    device: &wgpu::Device,
    queue: &wgpu::Queue,
    status: &FrameGenStatus,
    key: ContextKey,
) -> Result<Live, String> {
    if forced_failure() {
        return Err("KJK_FG_FAIL=1 makes every frame-generation context fail".into());
    }
    let gear = status
        .dlss_gear()
        .ok_or("this graphics card has no DLSS Frame Generation")?;
    let feature = DlssFrameGeneration::new(
        key.display_size.to_array(),
        key.backbuffer_format.remove_srgb_suffix(),
        Arc::clone(&gear.sdk),
        &gear.adapter,
        device,
        queue,
    )
    .map_err(|error| format!("DLSS Frame Generation could not be made: {error}"))?;
    info!(
        "DLSS Frame Generation is ready at {}x{}",
        key.display_size.x, key.display_size.y
    );
    Ok(Live {
        key,
        feature,
        last_camera: None,
    })
}

pub(super) fn dispatch(live: &mut Live, frame: &FgDispatch) -> DispatchReply {
    let clip_from_view = frame.clip_from_view.as_dmat4();
    let camera = clip_from_view * frame.world_from_view.as_dmat4().inverse();
    let last = live.last_camera.replace(camera).unwrap_or(camera);
    let last_from_this = last * camera.inverse();
    live.feature
        .render(&DlssFrameGenerationParameters {
            color: &frame.hudless_color,
            depth: &frame.depth,
            motion_vectors: &frame.motion_vectors,
            motion_vector_scale: frame.motion_scale.to_array(),
            output: &frame.output,
            render_size: frame.render_size.to_array(),
            jitter_offset: frame.jitter.to_array(),
            view_to_clip: frame.clip_from_view.to_cols_array(),
            clip_to_view: clip_from_view.inverse().as_mat4().to_cols_array(),
            clip_to_previous_clip: last_from_this.as_mat4().to_cols_array(),
            previous_clip_to_clip: last_from_this.inverse().as_mat4().to_cols_array(),
            camera_position: frame.camera.position.to_array(),
            camera_up: frame.camera.up.to_array(),
            camera_right: frame.camera.right.to_array(),
            camera_forward: frame.camera.forward.to_array(),
            // An infinite reversed projection keeps its near plane here.
            camera_near: frame.clip_from_view.w_axis.z,
            camera_far: FAR,
            field_of_view: frame.fov_vertical,
            reset: frame.reset,
        })
        .map(|commands| (commands.into(), 0))
        .map_err(|error| format!("DLSS Frame Generation refused a frame: {error}"))
}
