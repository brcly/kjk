// Each quad has one room-local anchor. Use the same ship clock as the
// practical lamps, so a switch between views never resets the draft.
import bevy_pbr::render::mesh_functions;
import bevy_pbr::render::mesh_view_bindings::{view, globals};
import bevy_pbr::render::view_transformations::position_world_to_clip;
import bevy_pbr::render::forward_io::{Vertex, VertexOutput};

@vertex
fn vertex(vertex: Vertex) -> VertexOutput {
    var out: VertexOutput;
@if(VERTEX_UVS_A && VERTEX_UVS_B) {
    let model = mesh_functions::get_world_from_local(vertex.instance_index);
    let anchor = mesh_functions::mesh_position_local_to_world(model, vec4<f32>(vertex.position, 1.0));
    let seed = vertex.uv_b.x;
    let size = vertex.uv_b.y;
    let phase = 6.2831853 * seed;
    let t = globals.time * (0.23 + 0.16 * size);
    let drift = vec3<f32>(
        0.085 * sin(t + phase) + 0.024 * sin(t * 2.4 + 7.0 * phase),
        0.115 * sin(t * 0.62 + 3.0 * phase) + 0.018 * cos(t * 1.75 + phase),
        0.145 * cos(t * 0.83 + phase)
    );
    let center = anchor.xyz + drift;
    let distance_m = length(center - view.world_position);
    let visibility = smoothstep(0.55, 1.45, distance_m) * (1.0 - smoothstep(5.0, 10.0, distance_m));
    // Keep the footprint wide enough for subpixel coverage and dim it
    // as it shrinks. Never let a near-camera fleck fill the view.
    let clip = position_world_to_clip(center);
    let scale = view.viewport.w * abs(view.clip_from_view[1][1]) / max(0.1, 2.0 * clip.w);
    let projected = scale * (0.003 + 0.008 * size * size);
    let radius = clamp(projected, 1.6, 4.2);
    let coverage = min(1.0, projected / radius);
    let corner = vertex.uv * 2.0 - 1.0;
    out.position = vec4<f32>(clip.xy + corner * (2.0 * radius * clip.w) / view.viewport.zw, clip.zw);
    out.world_position = vec4<f32>(center, 1.0);
    out.uv = corner;
    out.uv_b = vec2<f32>(visibility * coverage * coverage, size);
}
@if(VERTEX_OUTPUT_INSTANCE_INDEX) {
    out.instance_index = vertex.instance_index;
}
    return out;
}
