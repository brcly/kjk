//! DLSS Frame Generation. kjk's own addition (third_party/README.md).
//!
//! NVIDIA's helper header for it is C++ only, so the values are set here by
//! the names that `nvsdk_ngx_defs_dlssg.h` gives them.

use crate::{DlssSdk, nvsdk_ngx::*};
use std::{
    collections::VecDeque,
    ffi::CStr,
    iter, ptr,
    sync::{Arc, Mutex},
};
use wgpu::{
    Adapter, BufferDescriptor, BufferUsages, CommandBuffer, CommandEncoderDescriptor, Device,
    Extent3d, PollType, Queue, TexelCopyBufferInfo, TexelCopyBufferLayout, Texture, TextureFormat,
    TextureTransition, TextureUses, TextureView, TextureViewDescriptor, hal::api::Vulkan,
};

/// Frames whose texture views are kept, because the graphics card may still
/// read them.
const KEPT_FRAMES: usize = 8;

/// How many frames the card can make between two drawn ones: 0 without DLSS
/// Frame Generation, 1 on an RTX 40 card, more on an RTX 50 card.
pub fn most_generated_frames(sdk: &Mutex<DlssSdk>) -> u32 {
    let sdk = sdk.lock().unwrap();
    let (mut available, mut most) = (0, 0);
    unsafe {
        let asked = NVSDK_NGX_Parameter_GetI(
            sdk.parameters,
            c"FrameGeneration.Available".as_ptr(),
            &mut available,
        );
        if check_ngx_result(asked).is_err() || available == 0 {
            return 0;
        }
        let asked = NVSDK_NGX_Parameter_GetUI(
            sdk.parameters,
            c"DLSSG.MultiFrameCountMax".as_ptr(),
            &mut most,
        );
        if check_ngx_result(asked).is_err() {
            return 1;
        }
    }
    most.max(1)
}

/// Makes frames between the drawn frames of one window.
pub struct DlssFrameGeneration {
    device: Device,
    adapter: Adapter,
    sdk: Arc<Mutex<DlssSdk>>,
    parameters: *mut NVSDK_NGX_Parameter,
    feature: *mut NVSDK_NGX_Handle,
    kept: VecDeque<[TextureView; 4]>,
    /// The outputs that wgpu knows to hold a picture.
    cleared: VecDeque<Texture>,
}

/// What one generated frame is made from. The matrices are without jitter, one
/// column after another, as `glam` keeps them.
pub struct DlssFrameGenerationParameters<'a> {
    /// The finished picture without the interface.
    pub color: &'a Texture,
    /// The reversed depth, at the size the scene was drawn at.
    pub depth: &'a Texture,
    pub motion_vectors: &'a Texture,
    /// Turns the motion vectors into pixels from this frame to the last one.
    pub motion_vector_scale: [f32; 2],
    /// Where the generated frame goes: the size and format of `color`.
    pub output: &'a Texture,
    pub render_size: [u32; 2],
    pub jitter_offset: [f32; 2],
    pub view_to_clip: [f32; 16],
    pub clip_to_view: [f32; 16],
    pub clip_to_previous_clip: [f32; 16],
    pub previous_clip_to_clip: [f32; 16],
    pub camera_position: [f32; 3],
    pub camera_up: [f32; 3],
    pub camera_right: [f32; 3],
    pub camera_forward: [f32; 3],
    pub camera_near: f32,
    pub camera_far: f32,
    /// Radians, from the bottom to the top.
    pub field_of_view: f32,
    pub reset: bool,
}

impl DlssFrameGeneration {
    pub fn new(
        size: [u32; 2],
        format: TextureFormat,
        sdk: Arc<Mutex<DlssSdk>>,
        adapter: &Adapter,
        device: &Device,
        queue: &Queue,
    ) -> Result<Self, DlssError> {
        let locked = sdk.lock().unwrap();
        let mut parameters = ptr::null_mut();
        check_ngx_result(unsafe { NVSDK_NGX_VULKAN_GetCapabilityParameters(&mut parameters) })?;
        let mut encoder = device.create_command_encoder(&CommandEncoderDescriptor {
            label: Some("dlss_frame_generation_context_creation"),
        });
        let mut feature = ptr::null_mut();
        let made = unsafe {
            let format = adapter
                .as_hal::<Vulkan>()
                .unwrap()
                .texture_format_as_raw(format);
            for (name, value) in [
                (c"CreationNodeMask", 1),
                (c"VisibilityNodeMask", 1),
                (c"DLSSG.Width", size[0]),
                (c"DLSSG.Height", size[1]),
                (c"DLSSG.BackbufferFormat", format.as_raw() as u32),
                // The size of the depth may then change from frame to frame.
                (c"DLSSG.DynamicResolution", 1),
            ] {
                set_uint(parameters, name, value);
            }
            encoder.as_hal_mut::<Vulkan, _, _>(|encoder| {
                check_ngx_result(NVSDK_NGX_VULKAN_CreateFeature(
                    encoder.unwrap().raw_handle(),
                    NVSDK_NGX_Feature_NVSDK_NGX_Feature_FrameGeneration,
                    parameters,
                    &mut feature,
                ))
            })
        };
        if let Err(error) = made {
            unsafe { NVSDK_NGX_VULKAN_DestroyParameters(parameters) };
            return Err(error);
        }
        queue.submit([encoder.finish()]);
        drop(locked);
        Ok(Self {
            device: device.clone(),
            adapter: adapter.clone(),
            sdk,
            parameters,
            feature,
            kept: VecDeque::new(),
            cleared: VecDeque::new(),
        })
    }

    /// Records one generated frame. Submit both command buffers, in order,
    /// after the one that draws the scene.
    pub fn render(
        &mut self,
        frame: &DlssFrameGenerationParameters,
    ) -> Result<[CommandBuffer; 2], DlssError> {
        let textures = [frame.color, frame.depth, frame.motion_vectors, frame.output];
        let views = textures.map(|texture| texture.create_view(&TextureViewDescriptor::default()));
        let mut before = self
            .device
            .create_command_encoder(&CommandEncoderDescriptor {
                label: Some("dlss_frame_generation_barriers"),
            });
        // wgpu does not see NGX write. It would take a new output for empty, and
        // clear it when it is read for the first time. Reading one pixel here
        // makes that happen before NGX writes. `clear_texture` does not.
        if !self.cleared.contains(frame.output) {
            let pixel = self.device.create_buffer(&BufferDescriptor {
                label: Some("dlss_frame_generation_first_read"),
                size: 16,
                usage: BufferUsages::COPY_DST,
                mapped_at_creation: false,
            });
            before.copy_texture_to_buffer(
                frame.output.as_image_copy(),
                TexelCopyBufferInfo {
                    buffer: &pixel,
                    layout: TexelCopyBufferLayout::default(),
                },
                Extent3d {
                    width: 1,
                    height: 1,
                    depth_or_array_layers: 1,
                },
            );
            self.cleared.push_back(frame.output.clone());
            if self.cleared.len() > KEPT_FRAMES {
                self.cleared.pop_front();
            }
        }
        before.transition_resources(
            iter::empty(),
            textures
                .into_iter()
                .enumerate()
                .map(|(at, texture)| TextureTransition {
                    texture,
                    selector: None,
                    state: if at == 3 {
                        TextureUses::STORAGE_READ_WRITE
                    } else {
                        TextureUses::RESOURCE
                    },
                }),
        );
        let mut encoder = self
            .device
            .create_command_encoder(&CommandEncoderDescriptor {
                label: Some("dlss_frame_generation"),
            });

        let sdk = self.sdk.lock().unwrap();
        // NGX reads the resources and the matrices through these pointers
        // while it records, so they live until the call below returns.
        let mut resources = [0, 1, 2, 3].map(|at| texture_to_ngx(&views[at], &self.adapter));
        let mut matrices = [
            frame.view_to_clip,
            frame.clip_to_view,
            frame.clip_to_previous_clip,
            frame.previous_clip_to_clip,
            IDENTITY,
        ];
        let [width, height] = frame.render_size;
        let whole = [frame.color.width(), frame.color.height()];
        unsafe {
            let parameters = self.parameters;
            for (name, at) in [
                (c"DLSSG.Backbuffer", 0),
                (c"DLSSG.HUDLess", 0),
                (c"DLSSG.Depth", 1),
                (c"DLSSG.MVecs", 2),
                (c"DLSSG.OutputInterpolated", 3),
            ] {
                set_pointer(parameters, name, ptr::from_mut(&mut resources[at]).cast());
            }
            for name in [
                c"DLSSG.UI",
                c"DLSSG.UIAlpha",
                c"DLSSG.BidirectionalDistortionField",
                c"DLSSG.OutputReal",
                c"DLSSG.OutputDisableInterpolation",
            ] {
                set_pointer(parameters, name, ptr::null_mut());
            }
            for (name, at) in [
                (c"DLSSG.CameraViewToClip", 0),
                (c"DLSSG.ClipToCameraView", 1),
                (c"DLSSG.ClipToPrevClip", 2),
                (c"DLSSG.PrevClipToClip", 3),
                (c"DLSSG.ClipToLensClip", 4),
            ] {
                set_pointer(parameters, name, matrices[at].as_mut_ptr().cast());
            }
            for (name, value) in [
                (c"DLSSG.JitterOffsetX", frame.jitter_offset[0]),
                (c"DLSSG.JitterOffsetY", frame.jitter_offset[1]),
                (c"DLSSG.MvecScaleX", frame.motion_vector_scale[0]),
                (c"DLSSG.MvecScaleY", frame.motion_vector_scale[1]),
                (c"DLSSG.CameraPinholeOffsetX", 0.0),
                (c"DLSSG.CameraPinholeOffsetY", 0.0),
                (c"DLSSG.CameraPosX", frame.camera_position[0]),
                (c"DLSSG.CameraPosY", frame.camera_position[1]),
                (c"DLSSG.CameraPosZ", frame.camera_position[2]),
                (c"DLSSG.CameraUpX", frame.camera_up[0]),
                (c"DLSSG.CameraUpY", frame.camera_up[1]),
                (c"DLSSG.CameraUpZ", frame.camera_up[2]),
                (c"DLSSG.CameraRightX", frame.camera_right[0]),
                (c"DLSSG.CameraRightY", frame.camera_right[1]),
                (c"DLSSG.CameraRightZ", frame.camera_right[2]),
                (c"DLSSG.CameraFwdX", frame.camera_forward[0]),
                (c"DLSSG.CameraFwdY", frame.camera_forward[1]),
                (c"DLSSG.CameraFwdZ", frame.camera_forward[2]),
                (c"DLSSG.CameraNear", frame.camera_near),
                (c"DLSSG.CameraFar", frame.camera_far),
                (c"DLSSG.CameraFOV", frame.field_of_view),
                (
                    c"DLSSG.CameraAspectRatio",
                    whole[0] as f32 / whole[1] as f32,
                ),
                (c"DLSSG.MvecInvalidValue", f32::MAX),
            ] {
                NVSDK_NGX_Parameter_SetF(parameters, name.as_ptr(), value);
            }
            for (name, value) in [
                (c"DLSSG.MultiFrameCount", 1),
                (c"DLSSG.MultiFrameIndex", 1),
                (c"DLSSG.ColorBuffersHDR", 0),
                (c"DLSSG.DepthInverted", 1),
                (c"DLSSG.CameraMotionIncluded", 1),
                (c"DLSSG.Reset", u32::from(frame.reset)),
                (c"DLSSG.AutomodeOverrideReset", 0),
                (c"DLSSG.NotRenderingGameFrames", 0),
                (c"DLSSG.OrthoProjection", 0),
                (c"DLSSG.MvecDilated", 0),
                (c"DLSSG.MenuDetectionEnabled", 0),
                (c"DLSSG.MVecsSubrectBaseX", 0),
                (c"DLSSG.MVecsSubrectBaseY", 0),
                (c"DLSSG.MVecsSubrectWidth", width),
                (c"DLSSG.MVecsSubrectHeight", height),
                (c"DLSSG.DepthSubrectBaseX", 0),
                (c"DLSSG.DepthSubrectBaseY", 0),
                (c"DLSSG.DepthSubrectWidth", width),
                (c"DLSSG.DepthSubrectHeight", height),
                (c"DLSSG.HUDLessSubrectBaseX", 0),
                (c"DLSSG.HUDLessSubrectBaseY", 0),
                (c"DLSSG.HUDLessSubrectWidth", whole[0]),
                (c"DLSSG.HUDLessSubrectHeight", whole[1]),
            ] {
                set_uint(parameters, name, value);
            }
            encoder.as_hal_mut::<Vulkan, _, _>(|encoder| {
                check_ngx_result(NVSDK_NGX_VULKAN_EvaluateFeature_C(
                    encoder.unwrap().raw_handle(),
                    self.feature,
                    parameters,
                    None,
                ))
            })?;
        }
        drop(sdk);

        self.kept.push_back(views);
        if self.kept.len() > KEPT_FRAMES {
            self.kept.pop_front();
        }
        Ok([before.finish(), encoder.finish()])
    }
}

const IDENTITY: [f32; 16] = [
    1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0,
];

unsafe fn set_uint(parameters: *mut NVSDK_NGX_Parameter, name: &CStr, value: u32) {
    unsafe { NVSDK_NGX_Parameter_SetUI(parameters, name.as_ptr(), value) };
}

unsafe fn set_pointer(
    parameters: *mut NVSDK_NGX_Parameter,
    name: &CStr,
    value: *mut std::ffi::c_void,
) {
    unsafe { NVSDK_NGX_Parameter_SetVoidPointer(parameters, name.as_ptr(), value) };
}

impl Drop for DlssFrameGeneration {
    fn drop(&mut self) {
        // This may run beside the thread that submits, so it waits through wgpu
        // and not with `vkDeviceWaitIdle`.
        let _ = self.device.poll(PollType::wait_indefinitely());
        // Nothing else may use NGX meanwhile.
        let _sdk = self.sdk.lock();
        unsafe {
            let _ = check_ngx_result(NVSDK_NGX_VULKAN_ReleaseFeature(self.feature));
            let _ = check_ngx_result(NVSDK_NGX_VULKAN_DestroyParameters(self.parameters));
        }
    }
}

unsafe impl Send for DlssFrameGeneration {}
