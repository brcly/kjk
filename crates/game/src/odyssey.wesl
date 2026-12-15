// Odyssey static geometry as the games' fixed-function path draws it: the
// diffuse texture modulated by the lightmap on the second UV set (the
// games multiply the two).
//
// Textures are bound as plain UNORM, so the multiply happens on the stored
// (gamma-encoded) values as on the original hardware, and the result is
// output as it is: the target keeps encoded values and blends them as the
// games' framebuffers did (`scene::encoded_view`).

import bevy_pbr::render::forward_io::VertexOutput;
import bevy_pbr::render::mesh_view_bindings::{view, globals};
import bevy_pbr::render::mesh_functions::{get_world_from_local, get_tag};
import kjk::lighting::{flash, fog, decode, encode, decode_22, encode_22};
@if(AO_DEBUG_NORMALS) import bevy_pbr::render::mesh_view_bindings::normal_prepass_texture;
@if(OCCLUDED) import bevy_pbr::render::mesh_view_bindings::screen_space_ambient_occlusion_texture;
@if(OCCLUDED) import bevy_pbr::ssao::utils::ssao_multibounce;
@if(DEPTH_PREPASS) import bevy_pbr::render::mesh_view_bindings::depth_prepass_texture;
@if(MODERN_WATER && VIEW_TRANSMISSION_TEXTURE) import bevy_pbr::render::mesh_view_bindings::{view_transmission_texture, view_transmission_sampler};
@if(MATERIAL_WEATHER) import kjk::rain_map;
@if(MATERIAL_WEATHER) import kjk::rain_ripples;

@if(RAY_QUERIES) enable wgpu_ray_query;

struct GpuLight {
    position_radius: vec4<f32>,
    color_multiplier: vec4<f32>,
    kind: vec4<u32>,
    // A fight's light that lights from a line. The xyz part is the line's
    // direction, and w is half its length. A point light has 0 here.
    way: vec4<f32>,
    // Bit r: room r takes none of this fight's light (`material.rs`).
    unseen: vec4<u32>,
    // The way a light fitting's trial light shines, and in w how narrow its
    // cone is (0: all ways).
    aim: vec4<f32>,
}

struct OdysseyParams {
    tint: vec4<f32>,
    // w: `ROOM_GLOW` on a prop whose glow stands in for the room's light.
    self_illum: vec4<f32>,
    ambient: vec4<f32>,
    diffuse: vec4<f32>,
    world_ambient: vec4<f32>,
    fog_color: vec4<f32>,
    fog_range: vec4<f32>,
    uv_offset: vec2<f32>,
    flags: u32,
    // Its slot of `animated` (`material::Animated`); 0 for none.
    slot: u32,
    // x: what its colour is multiplied by under Enhanced lighting. It is 1
    // on everything but the effects that glow (`material::OdysseyParams`).
    // y: how strongly a bump map bends the light. z: 1 when the particles'
    // vertex colours hold the room's light (`particle_light.rs`), else 0.
    glow: vec4<f32>,
}

// What changes every frame, over a material's own values
// (`material::GpuAnimated`): rgb the self-illumination keyed (where uv.z
// is 1), or the colour that multiplies the tint (`SLOT_TINT`), a times the
// tint's alpha; uv.xy added to the UVs. sides.x multiplies the front faces'
// alpha, and sides.y the back faces' alpha.
struct Animated {
    illum_alpha: vec4<f32>,
    uv: vec4<f32>,
    sides: vec4<f32>,
}

struct LightList {
    // The lightning's light (`weather::Flash`): xyz where, w its radius
    // (0: none); its colour.
    flash_at: vec4<f32>,
    flash_colour: vec4<f32>,
    // Dominant non-combat outdoor lamp: xyz world pos, w = 1.0 if valid.
    sun_pos_valid: vec4<f32>,
    // Dominant outdoor lamp linear color (`decode_22(rgb) * mult * 1.15`).
    sun_color: vec4<f32>,
    count: u32,
    // 1 under the options' Enhanced lighting (`rolloff.rs`), else 0.
    enhanced: u32,
    // Upper bound index of leading LIGHT_COMBAT slots (0 out of combat).
    combat_count: u32,
    visual_scales: u32,
    lights: array<GpuLight, 32>,
    // Precomputed bitmasks: x=combat, y=non-combat, z=dynamic_all, w=non_ambient.
    light_masks: vec4<u32>,
    // Main-camera physical viewport [min_x, min_y, width, height] for tile lookup.
    tile_viewport: vec4<f32>,
    // 32x18 screen-space tile bitmasks of overlapping combat lights (4 tiles/vec4).
    tile_masks: array<vec4<u32>, 144>,
}

// A character casting shadows (`shadows.rs`'s `GpuCaster`).
struct GpuCaster {
    // The sphere holding its capsules. The xyz part is its centre, and w
    // its radius.
    sphere: vec4<f32>,
    // Bit i of x is set when light i of the list casts its shadow. The y
    // part is its first capsule, and z how many capsules it has. The w part
    // is the model of its body (`OWNER_TAG`).
    lights: vec4<u32>,
    // Bit r is set when its shadow does not fall on room r.
    unseen: vec4<u32>,
    // Its shadow tiles. The x part is its first tile in `tiles`. Bit i of y
    // is set when light i of the list has a tile of it. Its tiles follow
    // one another in the order of their lights.
    tiles: vec4<u32>,
}

// A shadow tile (`shadows.rs`'s `GpuTile`): a depth picture of one caster
// seen from one light, in the tile atlas.
struct GpuTile {
    // The light's view and projection, fitted to the caster's sphere.
    view_proj: mat4x4<f32>,
    // The tile's place in the atlas: xy its corner and zw its size.
    rect: vec4<f32>,
    // The x part is how wide the tile is at the caster's centre (metres).
    // The y part is how wide a texel is in the atlas. The z part is the
    // atlas's layer: 0 for the characters', 1 for the placeables' kept
    // tiles.
    span: vec4<f32>,
    // The depth range's near and far ends (metres from the light), 1 for
    // the sun's flat projection or 0 for a lamp's, and the light's maximum
    // reach along the tile view axis (1e9 for suns).
    depth: vec4<f32>,
}

// One of a character's capsules. It is the segment from `a` to `b`, and
// `a.w` is its radius.
struct GpuCapsule {
    a: vec4<f32>,
    b: vec4<f32>,
}

struct ShadowList {
    // 1: the rooms' shadows alone are drawn (`KJK_SHADOW_DEBUG`).
    debug: u32,
    // How many of `casters` cast.
    count: u32,
    // How many of `near_boxes` are traced.
    box_count: u32,
    // How many of `tiles` are drawn.
    tile_count: u32,
    // 1 with Shadows at Low. A tile lookup then reads one depth comparison
    // (`tile_visibility`), and the room's light from overhead is not shaded
    // (`room_shadow`).
    low: u32,
    // 1 under Shadows at Ultra: each light's shadow is one ray toward it
    // (`ray_visibility`).
    rays: u32,
    // A sphere holding every caster's reach, and one holding every near
    // box's reach. A point outside both traces nothing.
    reach: vec4<f32>,
    box_reach: vec4<f32>,
    casters: array<GpuCaster, 32>,
    capsules: array<GpuCapsule, 512>,
    // The placeables' boxes nearest the camera. The x part is a box's place
    // in `boxes`. Bit i of y is set when light i of the list casts its
    // shadow. The z part is its placeable's model (`OWNER_TAG`). The w part
    // holds, 6 bits each, the light of each of its kept tiles: its place in
    // the list plus 1, or 0 when that light is not in the list now.
    near_boxes: array<vec4<u32>, 64>,
    tiles: array<GpuTile, 64>,
}

// A placeable's box (`shadows.rs`'s `GpuBox`). The centre's w is the
// radius of the sphere holding it. Each axis's xyz is one of the box's
// axes, and its w is half the box's size along it.
struct GpuBox {
    centre: vec4<f32>,
    x: vec4<f32>,
    y: vec4<f32>,
    z: vec4<f32>,
    // Bit r is set when its shadow does not fall on room r.
    unseen: vec4<u32>,
    // Its kept tiles: x the first in `BoxList::tiles`, y how many. The z
    // part is `BOX_CASTS` when the box itself casts. A placeable too sparse
    // for its box casts from its tiles alone.
    tiles: vec4<u32>,
}

struct BoxList {
    count: u32,
    tile_count: u32,
    boxes: array<GpuBox, 256>,
    // The placeables' kept tiles, in the atlas's layer 1.
    tiles: array<GpuTile, 256>,
}

// A placed model's light from the light probes (`light_probes.rs`'s
// `GpuProbe`): the light arriving on a surface facing east, west, up, down,
// south and north (Bevy's +x, -x, +y, -y, +z, -z). The w part of the first
// is 1 when the entry holds light.
struct GpuProbe {
    light: array<vec4<f32>, 6>,
}

struct ProbeList {
    // 1 under `KJK_PROBES=only`: a probed model shows its probe light alone.
    mode: u32,
    // 1 under `KJK_MODEL_LAMPS=off`: under the baked trial a model that the
    // bake lights takes none of the game's own lamps
    // (`light_probes::lamps_off`).
    lamps_off: u32,
    // The live sun (`light_probes::ProbeSun`): the way toward it with w 1
    // when there is one, its linear colour, and the bake's curve (its gamma,
    // its knee and the most it lets over the knee). The probes then hold
    // linear light without the sun, and the second colour's w holds a
    // model's share of the sun.
    sun_way: vec4<f32>,
    sun_colour: vec4<f32>,
    sun_curve: vec4<f32>,
    // Secondary live sun (way with w 1 when present, and linear colour).
    sun2_way: vec4<f32>,
    sun2_colour: vec4<f32>,
    entries: array<GpuProbe, 1024>,
    // The source of the room's light each model's shadow takes
    // (`light_probes.rs`'s `room_light`). The xyz part is the direction
    // toward it, and w how many radians it spans across its half. The w
    // part is 0 for a model with none (`room_light_of`).
    room_lights: array<vec4<f32>, 1024>,
}

// `probe_list.mode` under `KJK_MODEL_LIGHT` (`light_probes::Term`): every
// surface shows one part of its light alone, with no texture. A room shows
// its whole light in each of them, so a model's part can be measured
// against the floor beside it.
const TERM_WHOLE: u32 = 2u;
const TERM_PROBES: u32 = 3u;
const TERM_ABOVE: u32 = 4u;
const TERM_SIDES: u32 = 5u;
const TERM_LAMPS: u32 = 6u;
const TERM_FITTED: u32 = 7u;
const TERM_GLOW: u32 = 8u;
const TERM_FLOOR: u32 = 9u;
// Every probed model in magenta, to find its pixels in a picture.
const TERM_MASK: u32 = 10u;
// How many models `probe_list` has an entry for (`light_probes::PROBE_SLOTS`).
const PROBE_SLOTS: u32 = 1024u;
// The probe light never goes below this share of the area's flat ambient,
// so a model in a dark spot is never black. Tuned with captures.
const PROBE_FLOOR: f32 = 0.35;

// `GpuBox::tiles.z` when the box itself casts.
const BOX_CASTS: u32 = 1u;
// Set in `GpuBox::tiles.z` when the box casts as the rounded shape that
// fits in it: a standing droid, whose box's corners stand well beyond it
// (`shadows.rs`'s `BOXY_FILL`).
const BOX_ROUND: u32 = 2u;
// No kept tile.
const NO_TILE: u32 = 0xffffffffu;

// Flags: see `material.rs`.
const DISCARD_ZERO_ALPHA: u32 = 1u;
const OPAQUE_ALPHA: u32 = 2u;
const ENVMAP: u32 = 4u;
const HAS_LIGHTMAP: u32 = 8u;
const STATIC: u32 = 16u;
const UNLIT: u32 = 32u;
const VERTEX_ALPHA: u32 = 64u;
const FOG: u32 = 128u;
const OPAQUE_TEXTURE: u32 = 256u;
const ADD_FADE: u32 = 512u;
const SHADOWED: u32 = 1024u;
const ROOM: u32 = 2048u;
const RECOLOUR: u32 = 4096u;
const SPHERE_ENVMAP: u32 = 8192u;
// Lit evenly (a mine's dome): the area's ambient whatever the mesh's
// ambient colour, and every lamp's light whichever way the surface faces.
const EVEN_LIGHT: u32 = 16384u;
// A model of an area, lit by the light probes under Enhanced lighting.
const PROBED: u32 = 32768u;
// A room's lamp that the files do not set to glow: its glow shows only on
// its texture's bright texels.
const LAMP_TEXELS: u32 = 65536u;
// A room's surface with no lightmap in an area whose bake asks for it to be
// dark (`material.rs`'s `DARK_UNLIT`).
const DARK_UNLIT: u32 = 131072u;
// A room's surface with a lightmap, opaque or not (`material.rs`).
const ROOM_LIGHTMAP: u32 = 262144u;
// A placeable's mesh whose vertex colours hold its baked light
// (`material.rs`, `placeable_light.rs`).
const VERTEX_LIGHT: u32 = 524288u;
// Such a mesh takes none of the game's own lamps (`material.rs`).
const VERTEX_LIGHT_ALONE: u32 = 1048576u;
// What such a surface keeps under the baked trial, in place of half of full
// light. The fitted lights add to it.
const BAKED_UNLIT_LIGHT: f32 = 0.12;
// What `params.self_illum.w` holds on a prop whose glow stands in for the
// room's light (`material::ROOM_GLOW`). Every other material holds 1.
const ROOM_GLOW: f32 = 2.0;
// Under the baked trial a door's or a placeable's dull glow is at most this
// many times the light the probes hold where it stands.
const GLOW_BY_ROOM: f32 = 2.0;
// A punch-through surface: alpha not above `PUNCH_THROUGH_CUT` is left out
// (`material::PUNCH_THROUGH_CUT`, the same number).
const PUNCH_THROUGH: u32 = 2097152u;
const PUNCH_THROUGH_CUT: f32 = 0.35;
// Water (`material::OdysseyMaterial::water`): the base texture is its bump
// map's frame of heights, and the env map alone is drawn.
const WATER: u32 = 4194304u;
// Drawn on an overlay/fade layer (`material::ON_TOP`), keeping stored
// gamma-encoded values.
const ON_TOP: u32 = 8388608u;
// The lightmap holds true linear HDR radiance (`.klm`), skipping gamma decode and `BAKED_GAIN`.
const LINEAR_LIGHTMAP: u32 = 16777216u;
// Phase 4 PBR flags (`material.rs`).
const HAS_BUMPMAP: u32 = 33554432u;
const HAS_NORMAL_MAP: u32 = 67108864u;
const HAS_PBR_RM: u32 = 134217728u;
const HAS_DIR_LIGHTMAP: u32 = 268435456u;
const OPAQUE_SURFACE: u32 = 536870912u;
const OPAQUE_WATER: u32 = 1073741824u;
const SHORE_WATER: u32 = 2147483648u;
// Bits of `LightList::enhanced` (`material.rs`).
const ENHANCED_BIT: u32 = 1u;
const LINEAR_MAIN_BIT: u32 = 2u;
const PBR_BIT: u32 = 4u;
const CONTACT_SHADOWS_BIT: u32 = 8u;
const MODERN_WATER_BIT: u32 = 16u;
const SSR_BIT: u32 = 32u;
const SOFT_PARTICLES_BIT: u32 = 64u;
const RT_DIRECT_BIT: u32 = 128u;
const RT_GI_BIT: u32 = 256u;
const RT_REFLECTIONS_BIT: u32 = 512u;
const RADIANCE_BIT: u32 = 1024u;
const HORIZON_BIT: u32 = 2048u;
const CANTINA_BIT: u32 = 4096u;
const LOWER_CITY_BIT: u32 = 8192u;
const JAVYAR_BIT: u32 = 16384u;
const FLATS_BIT: u32 = 32768u;
const RESIDENCE_BIT: u32 = 65536u;
const NORTH_BIT: u32 = 131072u;
const DDGI_NEAR_DIM_X: u32 = 16u;
const DDGI_NEAR_DIM_Y: u32 = 8u;
const DDGI_NEAR_DIM_Z: u32 = 16u;
const DDGI_NEAR_COUNT: u32 = 2048u;
const DDGI_FAR_DIM_X: u32 = 16u;
const DDGI_FAR_DIM_Y: u32 = 16u;
const DDGI_FAR_DIM_Z: u32 = 16u;
const DDGI_FAR_BASE: u32 = 2048u;
const DDGI_TOTAL_COUNT: u32 = 6144u;
const RT_DI_W: u32 = 960u;
const RT_DI_H: u32 = 540u;
const RT_DI_PIXELS: u32 = 518400u;
const PI: f32 = 3.14159265;
const BUMP_STRENGTH: f32 = 1.25;
const PBR_SPEC_CAP: f32 = 12.0;
// How far a bump of one texel's height step turns water's reflection. The
// games turn a bump map's heights into normals when they load it, and that
// step was not read. This number was chosen by eye on Dantooine's river:
// at 2 the ripples showed as dark blotches.
const WATER_BUMP: f32 = 1.0;
const LIGHT_DYNAMIC_TYPE_ALL: u32 = 1u;
// `GpuLight::kind.z` of a fight's light (`material::LIGHT_COMBAT`).
const LIGHT_COMBAT: u32 = 1u;
// `GpuLight::kind.w` of an animated room or placeable lamp (`material::LIGHT_SOURCE_ROOM_ANIMATED`).
const LIGHT_SOURCE_ROOM_ANIMATED: u32 = 1u;
// How much of a fight's light a surface turned away from it still takes.
// That is light thrown about a corridor.
// The share of a fight's light's radius within which it is at least half
// as strong as at the light.
// How strong a fight's light is on what it lights. Rooms and characters
// take the same strength.
const COMBAT_WRAP: f32 = 0.3;
const FIGHT_CORE: f32 = 0.45;
const FIGHT_GAIN: f32 = 1.5;
// The same under Enhanced lighting. It is lower, because the bolt, the
// blade or the flash is itself bright there.
const FIGHT_GAIN_ENHANCED: f32 = 1.0;
// A lightmap baked from the fitted lights is stored at 1 / `BAKED_GAIN`
// of its level (`kjk detail-bake --lights`, `GAIN` in `detail_bake.rs`).
const BAKED_GAIN: f32 = 2.0;
// What a character takes of the probes' light under the baked trial. The
// probes read the baked lightmaps, which are stored at 1 / `BAKED_GAIN`.
const BAKED_GAIN_PROBES: f32 = 2.0;
// How tight the highlight is that a fight's light leaves on a shiny
// surface, and how strong.
const HIGHLIGHT_POWER: f32 = 60.0;
const HIGHLIGHT_GAIN: f32 = 6.0;
// A fight's light lighting a point less than this is not traced for
// shadows there, nor added. It would not show.
const FAINT: f32 = 0.002;
// One area lamp lights a model with at most twice its colour. A room's
// mesh keeps its lamps uncapped. `light_probes::LAMP_MOST` must match.
const LAMP_MOST: f32 = 2.0;

fn lamp_strength(strength: f32, room: bool) -> f32 {
    return select(min(strength, LAMP_MOST), strength, room);
}
// How many rooms a fight's light can be kept from (`material::VIS_ROOMS`).
const VIS_ROOMS: u32 = 128u;
// Rec. 601 luma: how bright a baked light reads.
const LUMA: vec3<f32> = vec3<f32>(0.299, 0.587, 0.114);

@group(constants::MATERIAL_BIND_GROUP) @binding(0) var<uniform> params: OdysseyParams;
@group(constants::MATERIAL_BIND_GROUP) @binding(1) var base_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(2) var base_sampler: sampler;
@group(constants::MATERIAL_BIND_GROUP) @binding(3) var lightmap_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(4) var lightmap_sampler: sampler;
@group(constants::MATERIAL_BIND_GROUP) @binding(5) var envmap_texture: texture_cube<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(6) var envmap_sampler: sampler;
@group(constants::MATERIAL_BIND_GROUP) @binding(7) var<storage, read> lights: LightList;
@group(constants::MATERIAL_BIND_GROUP) @binding(8) var<storage, read> shadows: ShadowList;
@group(constants::MATERIAL_BIND_GROUP) @binding(13) var<storage, read> boxes: BoxList;
@group(constants::MATERIAL_BIND_GROUP) @binding(9) var<storage, read> animated: array<Animated, 1024>;
@group(constants::MATERIAL_BIND_GROUP) @binding(11) var sphere_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(12) var sphere_sampler: sampler;
@group(constants::MATERIAL_BIND_GROUP) @binding(14) var tile_atlas: texture_depth_2d_array;
@group(constants::MATERIAL_BIND_GROUP) @binding(15) var tile_sampler: sampler_comparison;
@group(constants::MATERIAL_BIND_GROUP) @binding(16) var<storage, read> probe_list: ProbeList;
@group(constants::MATERIAL_BIND_GROUP) @binding(21) var bump_normal_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(22) var pbr_rm_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(23) var dir_lightmap_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(24) var water_spectrum_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(25) var water_spectrum_sampler: sampler;
struct WaterSdfParams {
    bounds: vec4<f32>,
    info: vec4<f32>,
    extra: vec4<f32>,
}
@group(constants::MATERIAL_BIND_GROUP) @binding(26) var water_foam_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(27) var water_sdf_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(28) var water_sdf_sampler: sampler;
@group(constants::MATERIAL_BIND_GROUP) @binding(29) var<storage, read> water_sdf_params: WaterSdfParams;
// A material's glow map, height map and paint coat (`material_maps.rs`),
// bound only for a material that has one of them (`material::MapsBound`).
@if(MATERIAL_MAPS) {
// `material_maps::MapParams`: glow x how bright the glow map is, y the
// height map's relief in metres. parallax x how deep the height map's black
// lies in metres, y how dark its self-shadowing is, z and w where it starts
// to fade and where it is gone. height_light x how much its recesses darken,
// y how dark its lamp shadows are, z how far the darkening reaches in
// metres, w how much of it dims highlights and reflections. paint x the
// clear coat's strength, y its roughness, z what is added to the roughness
// under it, w how bright the lights' highlights on it are. height_bounds x
// and y the least and the most depth of the height map, z the prepared
// map's mip shift, w unused (`HAS_PACKED_HEIGHT` says it is bound).
struct MapParams {
    glow: vec4<f32>,
    parallax: vec4<f32>,
    height_light: vec4<f32>,
    paint: vec4<f32>,
    height_bounds: vec4<f32>,
}
@group(constants::MATERIAL_BIND_GROUP) @binding(32) var<uniform> maps: MapParams;
@group(constants::MATERIAL_BIND_GROUP) @binding(33) var emissive_texture: texture_2d<f32>;
// The height map (`<diffuse>_h`): 128 is the surface, darker lies under it,
// down to `maps.parallax.x` metres at 0, and lighter above it.
@group(constants::MATERIAL_BIND_GROUP) @binding(34) var height_texture: texture_2d<f32>;
// The height map's prepared companion (`material_maps::prepare_height_aux`):
// R the occlusion of the whole reach, G the near occlusion, B the 3x3
// dilated highest height of each mip, A the 3x3 dilated lowest.
@group(constants::MATERIAL_BIND_GROUP) @binding(35) var height_aux_texture: texture_2d<f32>;
}
// The area's weather (`material::WeatherBound`), bound only for a material
// of an area whose look file sets its fog or its rain.
@if(MATERIAL_WEATHER) {
// `material::WeatherParams`: area x how much of the floor the puddles
// cover, y the least roughness of a dry floor, z how dense the fog of low
// ground is, w the height where it starts. wet x how wet the surface is, y the share of its colour a porous
// surface keeps, z how bright the highlights on the water film are, w how
// strongly water runs down in streaks. rain x the rain amount, 1 in heavy
// rain and 2.5 in a downpour, y 1 where the look file has rain. sky xyz
// where the low fog thins over the far sky and the most fog it keeps there,
// w how far from the floor's height puddles form.
struct WeatherParams {
    area: vec4<f32>,
    wet: vec4<f32>,
    rain: vec4<f32>,
    sky: vec4<f32>,
}
@group(constants::MATERIAL_BIND_GROUP) @binding(36) var<uniform> weather: WeatherParams;
// The area's rain occlusion map (`kjk::rain_map`).
@group(constants::MATERIAL_BIND_GROUP) @binding(37) var rain_map_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(38) var<storage, read> rain_map_params: rain_map::RainMapParams;
// The rain map's sampler, which does not filter, for its gathers.
@group(constants::MATERIAL_BIND_GROUP) @binding(39) var rain_map_sampler: sampler;
// The puddles' field over the rain map's cells (`rain::PuddleField`).
@group(constants::MATERIAL_BIND_GROUP) @binding(40) var puddle_map: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(41) var puddle_sampler: sampler;
// The share of the sky's rain that reaches `world_pos` (`rain.rs`): 0 under
// a roof or a parked ship, 1 under open sky.
fn rain_exposure(world_pos: vec3<f32>) -> f32 {
    return rain_map::exposure_gathered(rain_map_texture, rain_map_sampler, rain_map_params, world_pos);
}
// The fog's near and far distances now: the material's, as the weather
// (`weather_air.rs`) moves them.
fn fog_range_now() -> vec2<f32> {
    return rain_map::fog_range_now(rain_map_params, params.fog_range.xy);
}
// The fog's colour now, as the weather shifts it.
fn fog_colour_now() -> vec3<f32> {
    return params.fog_color.rgb + select(vec3<f32>(0.0), rain_map_params.fog_shift.rgb, rain_map_params.weather.w > 0.5);
}
}
@if(HAS_EMISSIVE_MAP) {
// The light the glow map (`<diffuse>_e`) adds at `uv`, linear.
fn glow_map(uv: vec2<f32>) -> vec3<f32> {
    let glow = textureSampleBias(emissive_texture, base_sampler, uv, view.mip_bias).rgb;
    return decode_22(glow) * maps.glow.x;
}

// `colour` with the glow map's light at `uv` added, under Enhanced lighting
// alone. `colour` is linear where `linear_output` says so, and else gamma
// encoded, as it is with MSAA and on blended surfaces.
fn add_glow(colour: vec3<f32>, uv: vec2<f32>, linear_output: bool, enhanced: bool) -> vec3<f32> {
    if linear_output {
        return colour + glow_map(uv);
    }
    if enhanced && (params.flags & ON_TOP) == 0u {
        return encode(decode(colour) + glow_map(uv));
    }
    return colour;
}
}
// The fitted lights' grid (`fitted_lights::grid`, `GRID_WORDS` / 4 long),
// or one `vec4` of zeros where no area has had fitted lights yet
// (`fitted_lights::NO_GRID`). A grid whose first word is 0 holds no light,
// and nothing past it is read. Only a run that may show the fitted lights
// reads it (`FITTED_LIGHTS`, `fitted_lights::in_shaders`).
@if(FITTED_LIGHTS) {
@group(constants::MATERIAL_BIND_GROUP) @binding(20) var<storage, read> fitted: array<vec4<u32>>;
}
@if(RAY_QUERIES) {
// The scene's acceleration structure: the casting characters, placeables
// and doors with the mask 1, and the rooms with the mask 2
// (`ray_structures.rs`). Bound only when the structures are available, and
// read only by a view that blends its frames, when the material loads this
// file with `enable wgpu_ray_query;` in front.
@group(constants::MATERIAL_BIND_GROUP) @binding(17) var scene_rays: acceleration_structure;
// The number of each geometry of the placeables' and the doors' merged
// structures, as the mesh's own instance would carry it
// (`ray_structures.rs`'s `numbers`).
@group(constants::MATERIAL_BIND_GROUP) @binding(18) var<storage, read> ray_numbers: array<u32>;

struct DdgiHeader {
    near_origin_flags: vec4<i32>,
    near_spacing_frame: vec4<f32>,
    far_origin_unused: vec4<i32>,
    far_spacing_maxd: vec4<f32>,
    cam_center: vec4<f32>,
    sky_ambient: vec4<f32>,
    bounce_params: vec4<f32>,
    far_params: vec4<f32>,
}

struct DdgiProbe {
    irrad: array<vec4<f32>, 6>,
    dyn_irrad: array<vec4<f32>, 6>,
    vis: array<vec4<f32>, 6>,
    cell_state: vec4<i32>,
    reloc: vec4<f32>,
}

struct DdgiVolume {
    header: DdgiHeader,
    probes: array<DdgiProbe, 6144>,
}

struct RtDirectHeader {
    dims_flags: vec4<u32>,
    vp_bounds: vec4<f32>,
    sun1_dir_on: vec4<f32>,
    sun1_col_sun2: vec4<f32>,
}

struct RtDirectTexel {
    irrad_depth: vec4<f32>,
    dom_sun: vec4<f32>,
    normal_sun2: vec4<f32>,
}

struct RtDirectGrid {
    header: RtDirectHeader,
    texels: array<RtDirectTexel, 518400>,
}

@group(constants::MATERIAL_BIND_GROUP) @binding(30) var<storage, read> ddgi: DdgiVolume;
@group(constants::MATERIAL_BIND_GROUP) @binding(31) var<storage, read> rt_direct: RtDirectGrid;

fn ddgi_near_slot_of(cell: vec3<i32>) -> u32 {
    let sx = u32(cell.x) & 15u;
    let sy = u32(cell.y) & 7u;
    let sz = u32(cell.z) & 15u;
    return sx | (sy << 4u) | (sz << 7u);
}

fn ddgi_far_slot_of(cell: vec3<i32>) -> u32 {
    let sx = u32(cell.x) & 15u;
    let sy = u32(cell.y) & 15u;
    let sz = u32(cell.z) & 15u;
    return DDGI_FAR_BASE + (sx | (sy << 4u) | (sz << 8u));
}

fn ddgi_chebyshev(dist: f32, mean: f32, mean_sq: f32, var_floor: f32) -> f32 {
    if dist <= mean {
        return 1.0;
    }
    let variance = max(mean_sq - mean * mean, var_floor);
    let diff = dist - mean;
    let cheb = variance / (variance + diff * diff);
    return clamp(cheb * cheb, 0.0, 1.0);
}

struct DdgiCascadeSample {
    irr: vec3<f32>,
    fade: f32,
    valid: f32,
}

fn ddgi_sample_cascade(
    is_far: bool,
    world_pos: vec3<f32>,
    n: vec3<f32>,
    view_dir: vec3<f32>,
    dynamic_only: bool,
) -> DdgiCascadeSample {
    let origin = select(ddgi.header.near_origin_flags.xyz, ddgi.header.far_origin_unused.xyz, is_far);
    let spacing = max(
        select(ddgi.header.near_spacing_frame.xyz, ddgi.header.far_spacing_maxd.xyz, is_far),
        vec3<f32>(0.1),
    );
    let dims = select(
        vec3<i32>(i32(DDGI_NEAR_DIM_X), i32(DDGI_NEAR_DIM_Y), i32(DDGI_NEAR_DIM_Z)),
        vec3<i32>(i32(DDGI_FAR_DIM_X), i32(DDGI_FAR_DIM_Y), i32(DDGI_FAR_DIM_Z)),
        is_far,
    );
    let cam_center = ddgi.header.cam_center.xyz;
    let n_bias = select(0.12, 0.24, is_far);
    let v_bias = select(0.06, 0.10, is_far);
    let p_bias = world_pos + n * n_bias + view_dir * v_bias;

    // Continuous cylindrical fade strictly inside the guaranteed scrolled margin
    // (dim/2 - 1.25 cells with 0.25-cell origin hysteresis), keeping an outer warm-up ring
    // so newly scrolled probes trace, relocate, and converge before contributing to pixels.
    let fade_end_cells = select(vec3<f32>(5.75, 2.15, 5.75), vec3<f32>(5.75, 5.75, 5.75), is_far);
    let d_rel = abs(p_bias - cam_center) / (fade_end_cells * spacing);
    let r = max(length(d_rel.xz), d_rel.y);
    if r >= 1.0 {
        return DdgiCascadeSample(vec3<f32>(0.0), 0.0, 0.0);
    }
    let fade_start = select(0.68, 0.65, is_far);
    let edge_fade = 1.0 - smoothstep(fade_start, 1.0, r);

    let strength = ddgi.header.bounce_params.z;
    let var_floor = select(0.05, 0.50, is_far);
    let nw = n * n;
    let ax = select(1u, 0u, n.x > 0.0);
    let ay = select(3u, 2u, n.y > 0.0);
    let az = select(5u, 4u, n.z > 0.0);
    let grid_f = p_bias / spacing - vec3<f32>(0.5);
    let base_cell = vec3<i32>(floor(grid_f));
    let frac = grid_f - vec3<f32>(base_cell);

    var sum_irr = vec3<f32>(0.0);
    var sum_w = 0.0;
    var cov_w = 0.0;

    for (var dz = 0; dz <= 1; dz++) {
        for (var dy = 0; dy <= 1; dy++) {
            for (var dx = 0; dx <= 1; dx++) {
                let cell = base_cell + vec3<i32>(dx, dy, dz);
                if cell.x < origin.x || cell.x >= origin.x + dims.x
                    || cell.y < origin.y || cell.y >= origin.y + dims.y
                    || cell.z < origin.z || cell.z >= origin.z + dims.z
                {
                    continue;
                }
                let tri = select(1.0 - frac.x, frac.x, dx == 1)
                    * select(1.0 - frac.y, frac.y, dy == 1)
                    * select(1.0 - frac.z, frac.z, dz == 1);
                if tri <= 1e-4 {
                    continue;
                }
                let slot = select(ddgi_near_slot_of(cell), ddgi_far_slot_of(cell), is_far);
                let cs = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].cell_state;
                if cs.w <= 0 || any(cs.xyz != cell) {
                    continue;
                }
                let back_r = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].vis[0].w;
                let valid_w = 1.0 - smoothstep(0.25, 0.45, back_r);
                if valid_w <= 1e-4 {
                    continue;
                }
                cov_w = cov_w + tri * valid_w;
                let reloc = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].reloc.xyz;
                let probe_pos = (vec3<f32>(cell) + vec3<f32>(0.5)) * spacing + reloc;
                let to_p = probe_pos - p_bias;
                let dist = length(to_p);
                let dir_p = to_p / max(dist, 1e-4);
                let wrap_w = smoothstep(-0.15, 0.35, dot(dir_p, n));

                let dir_out = -dir_p;
                let dw = dir_out * dir_out;
                let vx_i = select(1u, 0u, dir_out.x > 0.0);
                let vy_i = select(3u, 2u, dir_out.y > 0.0);
                let vz_i = select(5u, 4u, dir_out.z > 0.0);
                let vx = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].vis[vx_i].xy;
                let vy = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].vis[vy_i].xy;
                let vz = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].vis[vz_i].xy;
                let vm = vx * dw.x + vy * dw.y + vz * dw.z;
                let cheb_w = max(ddgi_chebyshev(dist, vm.x, vm.y, var_floor), 0.05);

                let w = tri * valid_w * max(wrap_w, 0.04) * cheb_w;
                var irr: vec3<f32>;
                if dynamic_only {
                    let x = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].dyn_irrad[ax].rgb;
                    let y = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].dyn_irrad[ay].rgb;
                    let z = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].dyn_irrad[az].rgb;
                    irr = x * nw.x + y * nw.y + z * nw.z;
                } else {
                    let x = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].irrad[ax].rgb;
                    let y = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].irrad[ay].rgb;
                    let z = ddgi.probes[min(slot, DDGI_TOTAL_COUNT - 1u)].irrad[az].rgb;
                    irr = x * nw.x + y * nw.y + z * nw.z;
                }
                sum_irr = sum_irr + irr * w;
                sum_w = sum_w + w;
            }
        }
    }
    let out_irr = select(vec3<f32>(0.0), (sum_irr / max(sum_w, 1e-4)) * strength, sum_w > 1e-4);
    let valid_cov = smoothstep(0.0, 0.25, cov_w);
    return DdgiCascadeSample(out_irr, edge_fade, valid_cov);
}

fn ddgi_sample(world_pos: vec3<f32>, surf_n: vec3<f32>, view_dir: vec3<f32>, dynamic_only: bool) -> vec4<f32> {
    let flags = ddgi.header.near_origin_flags.w;
    if (flags & 1) == 0 {
        return vec4<f32>(0.0);
    }
    let n = safe_normalize(surf_n, vec3<f32>(0.0, 1.0, 0.0));
    if (flags & 64) != 0 {
        if dynamic_only {
            return vec4<f32>(0.0);
        }
        let c1 = ddgi_sample_cascade(true, world_pos, n, view_dir, false);
        return vec4<f32>(c1.irr, clamp(c1.fade * c1.valid, 0.0, 1.0));
    }
    let c0 = ddgi_sample_cascade(false, world_pos, n, view_dir, dynamic_only);
    // Dynamic combat bounce is near-cascade only, and pixels strictly inside C0's core
    // skip C1 completely so near-field cost is unchanged and C1 never leaks into C0 wall gaps.
    if dynamic_only || c0.fade >= 0.999 {
        return vec4<f32>(c0.irr, clamp(c0.fade * c0.valid, 0.0, 1.0));
    }
    let c1 = ddgi_sample_cascade(true, world_pos, n, view_dir, false);
    let w0 = c0.fade * c0.valid;
    let w1 = (1.0 - c0.fade) * c1.fade * c1.valid;
    let w_tot = w0 + w1;
    let out_irr = select(vec3<f32>(0.0), (c0.irr * w0 + c1.irr * w1) / max(w_tot, 1e-4), w_tot > 1e-4);
    return vec4<f32>(out_irr, clamp(w_tot, 0.0, 1.0));
}

struct RtDirectSample {
    irrad: vec3<f32>,
    dom_packed: vec3<f32>,
    sun1_vis: f32,
    sun2_vis: f32,
    weight: f32,
}

fn rt_direct_sample(pixel_xy: vec2<f32>, view_dist: f32, geom_n: vec3<f32>, has_n: bool) -> RtDirectSample {
    let dims = max(min(rt_direct.header.dims_flags.xy, vec2<u32>(RT_DI_W, RT_DI_H)), vec2<u32>(1u));
    let vp_origin = rt_direct.header.vp_bounds.xy;
    let vp_size = max(rt_direct.header.vp_bounds.zw, vec2<f32>(1.0));
    let uv = clamp((pixel_xy - vp_origin) / vp_size, vec2<f32>(0.0), vec2<f32>(0.9999));
    let coord = uv * vec2<f32>(dims) - vec2<f32>(0.5);
    let base = vec2<i32>(round(coord));

    var acc_irr = vec3<f32>(0.0);
    var acc_dom = vec3<f32>(0.0);
    var acc_sun1 = 0.0;
    var acc_sun2 = 0.0;
    var acc_w = 0.0;
    let d_scale = max(view_dist * 0.07, 0.10);

    for (var dy = -1; dy <= 1; dy++) {
        for (var dx = -1; dx <= 1; dx++) {
            let p = clamp(base + vec2<i32>(dx, dy), vec2<i32>(0), vec2<i32>(dims) - vec2<i32>(1));
            let idx = u32(p.y) * dims.x + u32(p.x);
            let texel = rt_direct.texels[min(idx, RT_DI_PIXELS - 1u)];
            if texel.irrad_depth.w <= 1e-4 {
                continue;
            }
            let off = vec2<f32>(base + vec2<i32>(dx, dy)) - coord;
            let spatial = exp(-dot(off, off) * 1.15);
            let dw = exp(-abs(texel.irrad_depth.w - view_dist) / d_scale);
            let tap_n = texel.normal_sun2.xyz;
            let nw = select(
                1.0,
                pow(max(dot(tap_n, geom_n), 0.0), 4.0) + 0.02,
                has_n && dot(tap_n, tap_n) > 0.25,
            );
            let w = spatial * dw * nw;
            acc_irr = acc_irr + texel.irrad_depth.rgb * w;
            acc_dom = acc_dom + texel.dom_sun.xyz * w;
            acc_sun1 = acc_sun1 + texel.dom_sun.w * w;
            acc_sun2 = acc_sun2 + texel.normal_sun2.w * w;
            acc_w = acc_w + w;
        }
    }
    if acc_w <= 1e-4 {
        return RtDirectSample(vec3<f32>(0.0), vec3<f32>(0.0), 1.0, 1.0, 0.0);
    }
    let inv = 1.0 / acc_w;
    return RtDirectSample(acc_irr * inv, acc_dom * inv, acc_sun1 * inv, acc_sun2 * inv, acc_w);
}

// Bits of an instance's number (`ray_structures.rs`). The low 10 bits are
// its owner's model. The next 6 are a character's place among the casters.
// `RAY_PROP` marks a placeable or a door, `RAY_DOOR` a door, and `RAY_ROOM`
// a merged structure of room meshes. `RAY_MERGED` marks a merged structure
// of placeables' or doors' meshes. Its low 16 bits (`RAY_BASE`) are then
// where its geometries' numbers start in `ray_numbers`.
const RAY_MODEL: u32 = 0x3ffu;
const RAY_PROP: u32 = 0x10000u;
const RAY_DOOR: u32 = 0x20000u;
const RAY_ROOM: u32 = 0x40000u;
const RAY_MERGED: u32 = 0x80000u;
const RAY_BASE: u32 = 0xffffu;

// The number of the mesh a hit is on, from the hit's instance's number
// `custom` and the hit's geometry `geometry`. A merged structure of
// placeables or doors holds many meshes, and each geometry's number is in
// `ray_numbers`. Every other instance's number is the mesh's own. A merged
// structure of rooms keeps `RAY_ROOM`, which is all a room's hit needs.
fn ray_number(custom: u32, geometry: u32) -> u32 {
    if (custom & RAY_MERGED) != 0u {
        return ray_numbers[min((custom & RAY_BASE) + geometry, max(arrayLength(&ray_numbers), 1u) - 1u)];
    }
    return custom;
}

// `KJK_SHADOW_DEBUG=5` and 6 under Ultra: a ray from the camera to the
// fragment, and a bit past it, against the instances of the mask `mask`.
// Where it meets a structure, the fragment takes a colour from the mesh's
// number (`ray_number`), a little lighter or darker for each triangle.
// Elsewhere it is grey. With the mask 1 the characters, placeables and
// doors show in colour where their structures stand with them. With the
// mask 2 the rooms' meshes do, each in its own colour.
fn ray_debug(position: vec3<f32>, base: vec3<f32>, mask: u32) -> vec4<f32> {
    let to_fragment = position - view.world_position;
    let distance = length(to_fragment);
    var query: ray_query;
    // A mesh cut by a texture is not opaque, and its hits come as
    // candidates. Each is taken, so such a mesh shows whole.
    rayQueryInitialize(&query, scene_rays, RayDesc(0u, mask, 0.01, distance + 0.05, view.world_position, to_fragment / max(distance, 1e-4)));
    while rayQueryProceed(&query) {
        rayQueryConfirmIntersection(&query);
    }
    let hit = rayQueryGetCommittedIntersection(&query);
    if hit.kind == RAY_QUERY_INTERSECTION_NONE {
        return vec4<f32>(vec3<f32>(0.15 + 0.35 * dot(base, LUMA)), 1.0);
    }
    // The rooms' meshes are geometries of a few merged structures, so the
    // rooms' view takes the colour from the instance's place and the
    // geometry's, one for each mesh.
    let number = select(ray_number(hit.instance_custom_data, hit.geometry_index), (hit.instance_index << 12u) + hit.geometry_index, mask == 2u);
    let hue = fract(f32((number * 2654435761u) >> 8u) / 16777216.0);
    let colour = clamp(abs(fract(vec3<f32>(hue) + vec3<f32>(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0, vec3<f32>(0.0), vec3<f32>(1.0));
    let shade = 0.7 + 0.3 * fract(f32(hit.primitive_index) * 0.618034);
    return vec4<f32>(colour * shade, 1.0);
}
}

fn sanitize_hdr(c: vec3<f32>) -> vec3<f32> {
    let valid = (c >= vec3<f32>(0.0)) & (c < vec3<f32>(1e20));
    return select(vec3<f32>(0.0), clamp(c, vec3<f32>(0.0), vec3<f32>(60000.0)), valid);
}

fn safe_normalize(v: vec3<f32>, fallback: vec3<f32>) -> vec3<f32> {
    return select(fallback, normalize(v), dot(v, v) > 1e-8);
}

fn max3(v: vec3<f32>) -> f32 {
    return max(v.x, max(v.y, v.z));
}

// `shadows.rs`'s limits. At most `CASTERS` characters cast at once. At
// most `NEAR_CASTERS` of them are traced at one fragment, the ones whose
// reach holds it.
const CASTERS: u32 = 32u;
const NEAR_CASTERS: u32 = 6u;
const NEAR_BOXES: u32 = 64u;
// The lengths of the other lists, as `shadows.rs` and `material.rs` have
// them. Every index into a list read from a buffer is clamped to its
// length here. Every loop whose count is read from a buffer is clamped
// too. A wrong index or count then draws a wrong shadow for a frame, and
// never reads past a list or runs away. On a GPU that does not check
// (NVIDIA under Vulkan with the shaders unchecked) that would lose the
// render device.
const CAPSULES: u32 = 512u;
const TILES: u32 = 64u;
const BOXES: u32 = 256u;
const KEPT_TILES: u32 = 256u;
const MAX_LIGHTS: u32 = 32u;
const TILE_MASK_WORDS: u32 = 144u;
const ANIMATED_SLOTS: u32 = 1024u;

fn caster_at(slot: u32) -> GpuCaster {
    return shadows.casters[min(slot, CASTERS - 1u)];
}

fn capsule_at(slot: u32) -> GpuCapsule {
    return shadows.capsules[min(slot, CAPSULES - 1u)];
}

fn tile_at(slot: u32) -> GpuTile {
    return shadows.tiles[min(slot, TILES - 1u)];
}

fn near_box_at(slot: u32) -> vec4<u32> {
    return shadows.near_boxes[min(slot, NEAR_BOXES - 1u)];
}

fn box_at(slot: u32) -> GpuBox {
    return boxes.boxes[min(slot, BOXES - 1u)];
}

fn kept_tile_at(slot: u32) -> GpuTile {
    return boxes.tiles[min(slot, KEPT_TILES - 1u)];
}

fn light_at(slot: u32) -> GpuLight {
    return lights.lights[min(slot, MAX_LIGHTS - 1u)];
}

// How many lights the list holds, at most its length.
fn light_count() -> u32 {
    return min(lights.count, MAX_LIGHTS);
}

// How many leading combat lights the list holds, at most its length.
fn combat_light_count() -> u32 {
    return min(lights.combat_count, MAX_LIGHTS);
}

// The fight's lights that may reach the pixel at `frag_xy`, as a bitmask.
// The main camera's picture is cut into 32 by 18 tiles, and each tile lists
// the fight's lights whose reach covers it. A view of another size is not
// the main camera, so it takes every fight's light.
fn tile_combat_mask(frag_xy: vec2<f32>) -> u32 {
    let full = lights.light_masks.x;
    if full == 0u || lights.tile_viewport.z <= 0.0 || lights.tile_viewport.w <= 0.0 {
        return full;
    }
    if abs(view.viewport.z - lights.tile_viewport.z) > 1.5
        || abs(view.viewport.w - lights.tile_viewport.w) > 1.5
    {
        return full;
    }
    // Under DLSS, or TAA with a render scale below 100%, the main pass draws a
    // smaller picture into the top left corner of the window
    // (`view.main_pass_viewport`). The tiles cut up the whole picture, so the
    // pixel is placed within the picture as drawn.
    let drawn = view.main_pass_viewport;
    let rel = (frag_xy - drawn.xy) / max(drawn.zw, vec2<f32>(1.0));
    let tx = u32(clamp(floor(rel.x * 32.0), 0.0, 31.0));
    let ty = u32(clamp(floor(rel.y * 18.0), 0.0, 17.0));
    let idx = ty * 32u + tx;
    let word = lights.tile_masks[min(idx >> 2u, TILE_MASK_WORDS - 1u)];
    let lane = idx & 3u;
    var mask = word.x;
    if lane == 1u {
        mask = word.y;
    } else if lane == 2u {
        mask = word.z;
    } else if lane == 3u {
        mask = word.w;
    }
    return mask & full;
}

// Where a caster's capsules end in `shadows.capsules`: its first capsule
// plus its count, at most the list's length. The sum is clamped after it
// is added, so even a sum that wraps around ends the loop.
fn capsules_end(first: u32, count: u32) -> u32 {
    return min(first + min(count, CAPSULES), CAPSULES);
}
// How far a character's shadow is traced past its bounding sphere
// (metres). Over the last `SHADOW_EASE` of that it eases away, so no edge
// shows where the trace stops. A shadow that far is faint already.
const SHADOW_REACH: f32 = 6.0;
const SHADOW_EASE: f32 = 2.0;
// How wide a light's source is, which sets how soft its shadows are. A
// lamp stands for a lamp or a light panel, not a point. Its source is
// `LAMP_SOURCE` metres across its half. The sun's source is an angle,
// `SUN_SOURCE` radians across its half. That is wider than the sun's own,
// for a shadow as soft as the games' lightmapped light. A fight's light is
// at least `FIGHT_SOURCE` metres across its half, and a bolt in flight is
// wider by half its line. No source is narrower than `LEAST_SOURCE`
// radians across its half. A lamp hung far above a ceiling lights the room
// through panels near it, and its shadow is as soft as theirs.
const LAMP_SOURCE: f32 = 0.35;
const LEAST_SOURCE: f32 = 0.08;
const SUN_SOURCE: f32 = 0.03;
// The sun's source for a shadow ray, in radians across its half. It is the
// sun's own width. A ray then keeps the shadow of a thin thing, such as a
// hilt or a hand, which `SUN_SOURCE` spreads until it cannot be seen.
const SUN_RAY_SOURCE: f32 = 0.005;
const FIGHT_SOURCE: f32 = 0.15;
// A light this wide (metres) is the area's sun (`shadows.rs`'s
// `SUN_RADIUS`).
const SUN_RADIUS: f32 = 100.0;
// Where a character's body nearly meets a surface, the body keeps the light
// bounced about the room off it. The darkening reaches `CONTACT_REACH`
// metres past a capsule's surface. It takes at most `CONTACT_DARKNESS` of
// the light.
const CONTACT_REACH: f32 = 0.35;
const CONTACT_DARKNESS: f32 = 0.7;
// A room keeps at least this share of its baked light under a shadow.
const ROOM_KEPT: f32 = 0.2;
fn baked_sun_visibility(position: vec3<f32>, normal: vec3<f32>, direction: vec3<f32>, near: Near) -> f32 {
    if near.count == 0u {
        return 1.0;
    }
@if(RAY_QUERIES) {
    if shadows.rays != 0u {
        return ray_visibility(position, normal, direction, RAY_REACH, SUN_RAY_SOURCE, near, 0u, false);
    }
}
    return cone_visibility(position, direction, 100.0, SUN_SOURCE, near, 0u, false);
}

// A room's baked light is shared out among the lights that put it there
// (`room_shadow`). Each light weighs as much as it would light the point by
// fixed-function lighting. Light bounced about the room weighs
// `FILL_WEIGHT`, and no character blocks it.
const FILL_WEIGHT: f32 = 0.05;
// Outdoors, the sky lights a spot the sun does not reach. The sky weighs
// `SKY_FILL` times the sun. Tatooine's lightmaps have their shaded sand at
// some 56% of their sunlit sand, which this matches.
const SKY_FILL: f32 = 1.25;
// A room's baked light comes from its lamps and light panels, and many of
// those are not in the light list. So a character or a placeable also
// keeps part of the room's light off the floor under it. That light weighs
// `OVERHEAD_WEIGHT` on a floor. It comes from the strongest direction of
// the caster's probe light (`room_light_of`). A caster with no probe light
// keeps a source straight above, which spans `OVERHEAD_SOURCE` radians
// across its half.
const OVERHEAD_WEIGHT: f32 = 0.05;
const OVERHEAD_SOURCE: f32 = 0.45;
// How far away the room's light is traced (metres): far past any caster.
const ROOM_LIGHT_DISTANCE: f32 = 1e4;

// A mesh's `MeshTag` with this bit set carries the model it is part of
// (`shadows.rs`'s `OWNER_TAG`). `NO_OWNER` stands for none.
const OWNER_TAG: u32 = 0x80000000u;
const NO_OWNER: u32 = 0xffffffffu;
// A mesh's `MeshTag` with this bit set is part of the own body that the
// first-person view looks from (`first_person::NEAR_CUT_TAG`). It is no part
// of the model's number. What of the mesh stands near the eye is cut away
// (`near_cut`).
const NEAR_CUT_TAG: u32 = 0x40000000u;
// Everything of the own body within this many metres of the eye is cut
// away. Within `NEAR_CUT_SIDE` metres, everything that stands more than 55°
// off the way the eye looks is cut away as well (`NEAR_CUT_CONE` is the
// cosine of 55°). That reaches the edges of a wide view.
const NEAR_CUT_ALL: f32 = 0.13;
const NEAR_CUT_SIDE: f32 = 0.22;
const NEAR_CUT_CONE: f32 = 0.5736;
const NEAR_CUT_ALL_SQ: f32 = NEAR_CUT_ALL * NEAR_CUT_ALL;
const NEAR_CUT_SIDE_SQ: f32 = NEAR_CUT_SIDE * NEAR_CUT_SIDE;
const NEAR_CUT_CONE_SQ: f32 = NEAR_CUT_CONE * NEAR_CUT_CONE;
// A caster whose lowest point stands more than this above a surface
// (metres) is on another floor, and its shadow does not fall there.
const STOREY: f32 = 2.0;
// A mesh without an owner in its tag (a weapon re-armed, a cut limb) is
// part of the character whose sphere holds its origin, within this many
// metres of the sphere's edge.
const UNTAGGED_REACH: f32 = 0.3;

// The characters near a fragment whose shadows are traced there, by their
// place in `shadows.casters`. The placeables' boxes near it, by their place
// in `shadows.near_boxes`. The model the fragment is part of (`NO_OWNER`
// for a room), which a ray never stops at (`ray_blocks`).
struct Near {
    count: u32,
    at: array<u32, 6>,
    boxes: u32,
    box_at: array<u32, 4>,
    owner: u32,
}

// At most this many placeables' boxes are traced at one fragment.
const NEAR_BOX_SLOTS: u32 = 4u;
// At most this many kept tiles of one placeable (`shadows.rs`'s
// `KEPT_LIGHTS`). Each has 6 bits of `near_boxes`' w.
const KEPT_LIGHTS: u32 = 3u;
// A placeable's shadow is traced no farther than this past its sphere
// (metres). Placeables stand on the floor, and their shadows are short.
const BOX_REACH: f32 = 3.0;
// A box is traced at the points where the ray toward the light enters it,
// passes its middle and leaves it.
const BOX_STEPS: u32 = 3u;
// Contact darkening beside a box is this much of a capsule's.
const BOX_CONTACT: f32 = 0.6;
// A placeable's base often sinks a little into the floor, so its box
// reaches below the floor. A point inside the box no higher than this above
// the box's lowest point (metres) is that floor, under the placeable.
const BOX_SINK: f32 = 0.15;

// How many of `near.at` and of `near.box_at` are held, at most their
// lengths.
fn near_count(near: Near) -> u32 {
    return min(near.count, NEAR_CASTERS);
}

fn near_box_count(near: Near) -> u32 {
    return min(near.boxes, NEAR_BOX_SLOTS);
}

fn no_casters() -> Near {
    return Near(0u, array<u32, 6>(0u, 0u, 0u, 0u, 0u, 0u), 0u, array<u32, 4>(0u, 0u, 0u, 0u), NO_OWNER);
}

// Keep only character casters, dropping static placeable boxes when a baked
// room's lightmap already holds those placeables' static shadows.
fn characters_only(near: Near) -> Near {
    return Near(near.count, near.at, 0u, near.box_at, near.owner);
}

// How far `position` lies outside a box (metres). It is less than 0 inside.
fn box_distance(position: vec3<f32>, b: GpuBox) -> f32 {
    let d = position - b.centre.xyz;
    let local = vec3<f32>(dot(d, b.x.xyz), dot(d, b.y.xyz), dot(d, b.z.xyz));
    let half = vec3<f32>(b.x.w, b.y.w, b.z.w);
    if (b.tiles.z & BOX_ROUND) != 0u {
        // The rounded shape that fits in the box, to the first order.
        let k0 = length(local / half);
        let k1 = length(local / (half * half));
        if k1 < 1e-6 {
            return -min(half.x, min(half.y, half.z));
        }
        return k0 * (k0 - 1.0) / k1;
    }
    let out = abs(local) - half;
    return length(max(out, vec3<f32>(0.0))) + min(max3(out), 0.0);
}

// Whether box `b` leaves `position` unshaded because the point is inside
// it. Such a point is part of something set in the box, such as a
// character standing at a table. A point in the box's lowest `BOX_SINK`
// metres is the floor under the placeable, and the box shades it as it
// shades the floor beside it. Leaving that floor unshaded showed a light
// square at the foot of the placeable, where its box's corners stand
// beyond its model (issue 460).
fn inside_box(position: vec3<f32>, b: GpuBox) -> bool {
    if box_distance(position, b) > 0.0 {
        return false;
    }
    let lowest = b.centre.y - abs(b.x.y) * b.x.w - abs(b.y.y) * b.y.w - abs(b.z.y) * b.z.w;
    return position.y - lowest > BOX_SINK;
}

// Where the ray from `position` along `direction` enters and leaves box
// `b`, along it (metres). When it misses the box, the two are where it
// passes nearest, and the first is past the second.
fn box_span(position: vec3<f32>, direction: vec3<f32>, b: GpuBox) -> vec2<f32> {
    let d = position - b.centre.xyz;
    let start = vec3<f32>(dot(d, b.x.xyz), dot(d, b.y.xyz), dot(d, b.z.xyz));
    let way = vec3<f32>(dot(direction, b.x.xyz), dot(direction, b.y.xyz), dot(direction, b.z.xyz));
    let half = vec3<f32>(b.x.w, b.y.w, b.z.w);
    let inverse = vec3<f32>(1.0) / select(vec3<f32>(1e-6), way, abs(way) > vec3<f32>(1e-6));
    let a = (-half - start) * inverse;
    let c = (half - start) * inverse;
    let enter = max3(min(a, c));
    let leave = min(max(a.x, c.x), min(max(a.y, c.y), max(a.z, c.z)));
    return vec2<f32>(enter, leave);
}

// How much of a light's source a box hides from `position`. The light lies
// along `direction`, `distance` away, and its source spans `source`
// radians across its half. The ray is clipped against the box's three
// slabs. It is tested where it enters the box, at the middle and where it
// leaves, or around where it passes nearest when it misses. At each point,
// the box's distance from the ray, over the width of the light's cone
// there, says how much of the source shows. A thin box cannot fall between
// two tests.
fn box_occlusion(position: vec3<f32>, direction: vec3<f32>, distance: f32, source: f32, b: GpuBox) -> f32 {
    let span = box_span(position, direction, b);
    let first = clamp(min(span.x, span.y), 0.02, distance);
    let last = clamp(max(span.x, span.y), 0.02, distance);
    if max(span.x, span.y) <= 0.02 || min(span.x, span.y) >= distance {
        return 0.0;
    }
    var lit = 1.0;
    for (var k = 0u; k < BOX_STEPS; k++) {
        let t = mix(first, last, f32(k) / f32(BOX_STEPS - 1u));
        let clear = box_distance(position + direction * t, b);
        lit = min(lit, saturate(0.5 + clear / (2.0 * t * source)));
    }
    return smoothstep(0.0, 1.0, 1.0 - lit);
}

// The model a mesh is part of, from its tag (`scene::owner_tag`).
// `NO_OWNER` for a room's mesh or a mesh with no tag.
fn mesh_owner(instance_index: u32) -> u32 {
    let tag = get_tag(instance_index);
    return select(NO_OWNER, tag & ~(OWNER_TAG | NEAR_CUT_TAG), (tag & OWNER_TAG) != 0u);
}

// Whether the fragment at `position` of the mesh drawn as `instance_index`
// is cut away: it is part of the own body that the first-person view looks
// from (`NEAR_CUT_TAG`), and it stands near the eye. The eye is the view's
// own place, and only a view with a perspective cuts. The shadow maps are
// drawn from the lights, so the shadow keeps the whole body
// (`first_person::NEAR_CUT_TAG`). `odyssey_prepass.wesl` cuts the same.
fn near_cut(instance_index: u32, position: vec3<f32>) -> bool {
    if (get_tag(instance_index) & NEAR_CUT_TAG) == 0u || view.clip_from_view[3][3] != 0.0 {
        return false;
    }
    let offset = position - view.world_position;
    let dist_sq = dot(offset, offset);
    if dist_sq >= NEAR_CUT_SIDE_SQ {
        return false;
    }
    if dist_sq < NEAR_CUT_ALL_SQ {
        return true;
    }
    let ahead = dot(offset, -view.world_from_view[2].xyz);
    return ahead < 0.0 || ahead * ahead < NEAR_CUT_CONE_SQ * dist_sq;
}

// The trial of the fitted lights that this fragment is drawn under: 7 for
// the light kinds' trial, 8 for the baked one (Enhanced Lightmaps), 9 for
// the fitted lights alone (the level editor's Lamps only), and 0 for none. A run that can show neither compiles the trials out of its
// shaders (`FITTED_LIGHTS`, `fitted_lights::in_shaders`). Their code cost
// GPU time under Classic and Enhanced lighting too, where none of it runs.
fn light_trial() -> u32 {
@if(FITTED_LIGHTS) {
    return select(0u, shadows.debug, shadows.debug >= 7u && shadows.debug <= 9u);
} @else {
    return 0u;
}
}

// Whether the light probes hold their light without the live sun, which the
// shader adds (`light_probes::ProbeSun`). Only a bake of Enhanced
// Lightmaps stores them so.
fn probe_sun() -> bool {
@if(FITTED_LIGHTS) {
    return probe_list.sun_way.w > 0.5 && probe_list.sun_curve.x > 0.01;
} @else {
    return false;
}
}

// Whether the light probes light model `owner`: the model has an entry,
// and the entry has light. `probe_light` answers the same in its w part, but
// it also works out the light, which this check does not need.
fn probe_has_light(owner: u32) -> bool {
    return owner < PROBE_SLOTS && probe_list.entries[min(owner, PROBE_SLOTS - 1u)].light[0].w >= 0.5;
}

// The light probes' light of model `owner` on a surface facing `normal`:
// the six colours weighed by the normal's squared parts. A zero normal
// takes the mean of the six. The w part is 0 when the model has no entry
// with light, and the area's flat ambient then lights it.
fn probe_light(owner: u32, normal: vec3<f32>) -> vec4<f32> {
    if owner >= PROBE_SLOTS {
        return vec4<f32>(0.0);
    }
    let light = probe_list.entries[min(owner, PROBE_SLOTS - 1u)].light;
    if light[0].w < 0.5 {
        return vec4<f32>(0.0);
    }
    let use_sun_curve = probe_sun() && !(probe_list.sun_colour.w > 0.5 && light[5].w < 0.5);
    if dot(normal, normal) < 1e-8 {
        let mean = (light[0].rgb + light[1].rgb + light[2].rgb + light[3].rgb + light[4].rgb + light[5].rgb) / 6.0;
        if use_sun_curve {
            // The mean of how squarely the six sides face the sun.
            let facing = dot(abs(probe_list.sun_way.xyz), vec3<f32>(1.0)) / 6.0;
            return vec4<f32>(probe_sun_curve(mean + probe_list.sun_colour.rgb * facing * light[1].w), 1.0);
        }
        return vec4<f32>(mean, 1.0);
    }
    let n = normalize(normal);
    let w = n * n;
    let x = select(light[1].rgb, light[0].rgb, n.x > 0.0);
    let y = select(light[3].rgb, light[2].rgb, n.y > 0.0);
    let z = select(light[5].rgb, light[4].rgb, n.z > 0.0);
    let blended = x * w.x + y * w.y + z * w.z;
    if use_sun_curve {
        let facing = max(0.0, dot(n, probe_list.sun_way.xyz));
        return vec4<f32>(probe_sun_curve(blended + probe_list.sun_colour.rgb * facing * light[1].w), 1.0);
    }
    return vec4<f32>(blended, 1.0);
}

// The bake's curve (`eased_level` in `crates/launcher/src/detail_bake/gpu.rs`)
// on linear light with the live sun added, at the level the lightmaps store
// (half, `GAIN` there). The bake puts each probe's side through it, and the
// shader puts the blend of the sides through it, which is the same for a
// surface that faces one of the six ways and close to it for the rest.
fn probe_sun_curve(light: vec3<f32>) -> vec3<f32> {
    let curve = probe_list.sun_curve.xyz;
    let level = pow(max(light, vec3<f32>(0.0)), vec3<f32>(1.0 / max(curve.x, 1e-4)));
    let brightness = dot(level, vec3<f32>(0.2126, 0.7152, 0.0722));
    var eased = level;
    if brightness > curve.y && brightness > 1e-5 {
        let over = brightness - curve.y;
        eased = level * ((curve.y + over * curve.z / max(curve.z + over, 1e-5)) / brightness);
    }
    return eased * 0.5;
}

// Whether model `owner` uses Phase 3 hybrid lighting (indirect-only 3D probe
// irradiance + live direct fitted lights & twin suns).
fn probe_is_hybrid(owner: u32) -> bool {
    if owner >= PROBE_SLOTS || probe_list.sun_colour.w < 0.5 {
        return false;
    }
    let light = probe_list.entries[min(owner, PROBE_SLOTS - 1u)].light;
    return light[0].w > 0.5 && light[5].w > 0.5;
}

// Phase 3 linear HDR indirect probe irradiance of model `owner` along `normal`
// (without tone-curve compression; no live direct sun baked in).
fn probe_indirect_linear(owner: u32, normal: vec3<f32>) -> vec3<f32> {
    let light = probe_list.entries[min(owner, PROBE_SLOTS - 1u)].light;
    if dot(normal, normal) < 1e-8 {
        let mean = (light[0].rgb + light[1].rgb + light[2].rgb + light[3].rgb + light[4].rgb + light[5].rgb) / 6.0;
        return max(mean, vec3<f32>(0.0));
    }
    let n = normalize(normal);
    let w = n * n;
    let x = select(light[1].rgb, light[0].rgb, n.x > 0.0);
    let y = select(light[3].rgb, light[2].rgb, n.y > 0.0);
    let z = select(light[5].rgb, light[4].rgb, n.z > 0.0);
    return max(x * w.x + y * w.y + z * w.z, vec3<f32>(0.0));
}

// Per-model hybrid metadata: x = direct_scale, y = sun1_vis, z = sun2_vis, w = room.
fn probe_hybrid_meta(owner: u32) -> vec4<f32> {
    let light = probe_list.entries[min(owner, PROBE_SLOTS - 1u)].light;
    return vec4<f32>(light[2].w, light[1].w, light[3].w, light[4].w);
}

// The part of `probe_light` that comes from the probe's light from above:
// the up colour weighed by how much the normal faces up. The rest of
// `probe_light` is the probe's sides.
fn probe_light_above(owner: u32, normal: vec3<f32>) -> vec3<f32> {
    if owner >= PROBE_SLOTS {
        return vec3<f32>(0.0);
    }
    let light = probe_list.entries[min(owner, PROBE_SLOTS - 1u)].light;
    if light[0].w < 0.5 {
        return vec3<f32>(0.0);
    }
    var up = light[2].rgb;
    if probe_sun() && !(probe_list.sun_colour.w > 0.5 && light[5].w < 0.5) {
        // Under the live sun the up colour is linear and without the sun.
        up = probe_sun_curve(up + probe_list.sun_colour.rgb * max(0.0, probe_list.sun_way.y) * light[1].w);
    }
    if dot(normal, normal) < 1e-8 {
        return up / 6.0;
    }
    let n = normalize(normal);
    return select(vec3<f32>(0.0), up * n.y * n.y, n.y > 0.0);
}

// The model of the character whose sphere holds `origin`, nearest its
// centre in metres. `NO_OWNER` when there is none. Only a mesh with no tag
// asks this.
fn untagged_owner(origin: vec3<f32>) -> u32 {
    var owner = NO_OWNER;
    var best = 1e9;
    for (var c = 0u; c < min(shadows.count, CASTERS); c++) {
        let caster = caster_at(c);
        let apart = length(origin - caster.sphere.xyz);
        if apart < caster.sphere.w + UNTAGGED_REACH && apart < best {
            best = apart;
            owner = caster.lights.w;
        }
    }
    return owner;
}

// A caster's reach beyond its sphere: `SHADOW_REACH` on the ground, extended
// proportionally when airborne above its supporting `floor_y` (`tiles.z`).
fn caster_reach(caster: GpuCaster) -> f32 {
    let floor_y = bitcast<f32>(caster.tiles.z);
    let aloft = max((caster.sphere.y - caster.sphere.w) - floor_y, 0.0);
    return SHADOW_REACH + min(aloft * 2.5, 14.0);
}

// Whether a caster in sphere `sphere`, kept from the rooms in `unseen`, may
// shade a surface at `position` of room `room` facing `normal`. Its room
// must be linked with the surface's. It must not stand a storey above the
// surface. It must not stand behind the surface. A zero normal faces every
// way.
fn may_shade(sphere: vec4<f32>, unseen: vec4<u32>, position: vec3<f32>, normal: vec3<f32>, room: u32) -> bool {
    if room < VIS_ROOMS && (unseen[room / 32u] & (1u << (room % 32u))) != 0u {
        return false;
    }
    if sphere.y - sphere.w - position.y > STOREY {
        return false;
    }
    return dot(normal, sphere.xyz - position) >= -sphere.w;
}

// Character-caster variant of `may_shade`: tests `STOREY` against the caster's
// supporting floor height (`tiles.z`) rather than its airborne feet, so jumping
// over outdoor dunes keeps its shadow while upper-storey balconies stay blocked.
fn may_shade_caster(caster: GpuCaster, position: vec3<f32>, normal: vec3<f32>, room: u32) -> bool {
    if room < VIS_ROOMS && (caster.unseen[room / 32u] & (1u << (room % 32u))) != 0u {
        return false;
    }
    let floor_y = bitcast<f32>(caster.tiles.z);
    if floor_y - position.y > STOREY + 0.5 {
        return false;
    }
    return dot(normal, caster.sphere.xyz - position) >= -caster.sphere.w;
}

// Puts caster `c`, `apart2` from the point (squared), among the nearest
// held in `at` and `far`, of which `count` are held and `slots` fit. When
// all are taken, it replaces the farthest if it is nearer.
fn hold_nearest(count: ptr<function, u32>, at: ptr<function, array<u32, 6>>, far: ptr<function, array<f32, 6>>, slots: u32, c: u32, apart2: f32) {
    let fit = min(slots, NEAR_CASTERS);
    if *count < fit {
        (*at)[min(*count, NEAR_CASTERS - 1u)] = c;
        (*far)[min(*count, NEAR_CASTERS - 1u)] = apart2;
        *count += 1u;
        return;
    }
    var worst = 0u;
    for (var k = 1u; k < fit; k++) {
        if (*far)[k] > (*far)[worst] {
            worst = k;
        }
    }
    if apart2 < (*far)[worst] {
        (*at)[worst] = c;
        (*far)[worst] = apart2;
    }
}

// Whether `position` falls inside one of `caster`'s tiles, seen from its
// light, and within the light's reach (`tile.depth.w`) in front of its
// near plane (`clip.z > 0.0`). A point past the tile's far end still
// counts while inside the light's reach (`tile_visibility`).
fn in_tiles(position: vec3<f32>, caster: GpuCaster) -> bool {
    let count = min(countOneBits(caster.tiles.y), TILES);
    for (var t = 0u; t < count; t++) {
        let tile = tile_at(caster.tiles.x + t);
        let clip = tile.view_proj * vec4<f32>(position, 1.0);
        if clip.w > 1e-4 && clip.w < tile.depth.w && clip.z > 0.0
            && abs(clip.x) < clip.w && abs(clip.y) < clip.w {
            return true;
        }
    }
    return false;
}

// The characters whose shadows may fall on `position`, the nearest
// `NEAR_CASTERS` of those within `SHADOW_REACH` of it. Also the placeables'
// boxes, the nearest `NEAR_BOX_SLOTS` of those within `BOX_REACH`. The
// mesh's own model `owner`, and any caster `may_shade` turns away, are left
// out.
fn near_casters(position: vec3<f32>, normal: vec3<f32>, room: u32, owner: u32) -> Near {
    var near = no_casters();
    near.owner = owner;
    var far = array<f32, 6>(0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    let all = position - shadows.reach.xyz;
    if dot(all, all) < shadows.reach.w * shadows.reach.w {
        var at = array<u32, 6>(0u, 0u, 0u, 0u, 0u, 0u);
        var count = 0u;
        for (var c = 0u; c < min(shadows.count, CASTERS); c++) {
            let sphere = shadows.casters[min(c, CASTERS - 1u)].sphere;
            let off = position - sphere.xyz;
            let apart2 = dot(off, off);
            let tiles_z = shadows.casters[min(c, CASTERS - 1u)].tiles.z;
            let floor_y = bitcast<f32>(tiles_z);
            let aloft = max((sphere.y - sphere.w) - floor_y, 0.0);
            let reach = sphere.w + SHADOW_REACH + min(aloft * 2.5, 14.0);
            if apart2 >= reach * reach
                || floor_y - position.y > STOREY + 0.5
                || dot(normal, sphere.xyz - position) < -sphere.w
            {
                continue;
            }
            if shadows.casters[min(c, CASTERS - 1u)].lights.w == owner {
                continue;
            }
            if room < VIS_ROOMS
                && (shadows.casters[min(c, CASTERS - 1u)].unseen[room / 32u] & (1u << (room % 32u))) != 0u
            {
                continue;
            }
            // With Shadows at Low a caster casts only inside its tiles,
            // and darkens surfaces within `CONTACT_REACH` of its sphere.
            // A point outside both leaves the caster out.
            let contact_reach = sphere.w + CONTACT_REACH;
            if shadows.low != 0u && apart2 >= contact_reach * contact_reach && !in_tiles(position, caster_at(c)) {
                continue;
            }
            hold_nearest(&count, &at, &far, NEAR_CASTERS, c, apart2);
        }
        near.count = count;
        near.at = at;
    }
    let all_boxes = position - shadows.box_reach.xyz;
    if dot(all_boxes, all_boxes) < shadows.box_reach.w * shadows.box_reach.w {
        var at = array<u32, 6>(0u, 0u, 0u, 0u, 0u, 0u);
        var count = 0u;
        for (var k = 0u; k < min(shadows.box_count, NEAR_BOXES); k++) {
            let near_box = near_box_at(k);
            if near_box.z == owner {
                continue;
            }
            let box_idx = near_box.x;
            let centre = boxes.boxes[min(box_idx, BOXES - 1u)].centre;
            let reach = centre.w + BOX_REACH;
            let off = position - centre.xyz;
            let apart2 = dot(off, off);
            if apart2 >= reach * reach
                || centre.y - centre.w - position.y > STOREY
                || dot(normal, centre.xyz - position) < -centre.w
            {
                continue;
            }
            if room < VIS_ROOMS
                && (boxes.boxes[min(box_idx, BOXES - 1u)].unseen[room / 32u] & (1u << (room % 32u))) != 0u
            {
                continue;
            }
            hold_nearest(&count, &at, &far, NEAR_BOX_SLOTS, k, apart2);
        }
        near.boxes = count;
        for (var k = 0u; k < NEAR_BOX_SLOTS; k++) {
            near.box_at[k] = at[k];
        }
    }
    return near;
}

// How much of a light's source a capsule hides from `position`. The light
// lies along `direction`, `distance` away. Its source spans `source`
// radians across its half (`cos_s = cos(source)`, `sin_s = sin(source)`).
// The capsule's point nearest the ray to the light stands for the capsule,
// as a sphere. The share hidden is how much of the source's disc that
// sphere's disc covers, as seen from the point.
fn capsule_occlusion(position: vec3<f32>, direction: vec3<f32>, distance: f32, source: f32, cos_s: f32, sin_s: f32, capsule: GpuCapsule) -> f32 {
    let a = capsule.a.xyz - position;
    let ba = capsule.b.xyz - capsule.a.xyz;
    let radius = capsule.a.w;
    let along = dot(ba, direction);
    let span = dot(ba, ba);
    let across = span - along * along;
    var s = 0.0;
    if across > 1e-6 {
        s = clamp((along * dot(a, direction) - dot(a, ba)) / across, 0.0, 1.0);
    } else if span > 1e-8 {
        s = clamp(-dot(a, ba) / span, 0.0, 1.0);
    }
    let centre = a + ba * s;
    let ahead = dot(centre, direction);
    if ahead <= 0.0 || ahead >= distance {
        return 0.0;
    }
    let gap2 = dot(centre, centre);
    let inv_gap = inverseSqrt(max(gap2, 1e-8));
    let sin_b = min(radius * inv_gap, 1.0);
    let cos_a = clamp(ahead * inv_gap, -1.0, 1.0);
    let cos_b = sqrt(max(1.0 - sin_b * sin_b, 0.0));
    // Exact angular cull: `apart >= blocker + source` iff `cos(apart) <= cos(blocker + source)`.
    if cos_a <= cos_b * cos_s - sin_b * sin_s {
        return 0.0;
    }
    let blocker = asin(sin_b);
    let apart = acos(cos_a);
    let overlap = saturate((blocker + source - apart) / max(2.0 * min(blocker, source), 1e-6));
    let covered = min(1.0, (blocker * blocker) / max(source * source, 1e-6));
    // A capsule only just in front of the surface, toward the light, hides
    // little, so it does not end at a hard line where it passes behind.
    let in_front = smoothstep(0.0, radius, ahead);
    return smoothstep(0.0, 1.0, overlap) * covered * in_front;
}

// A surface this much nearer the light than a tile's depth (in the tile's
// depth range) is not shaded by it.
const TILE_BIAS: f32 = 0.002;

// 1: a tile lookup first searches for what casts there (`tile_visibility`).
// 0 spreads the edge by the caster's centre, for measuring the search.
const TILE_SEARCH: u32 = 1u;

// Where a tile lookup reads around its point, as shares of how far the
// edge spreads. No two of the eight share a column or a row, so the widest
// gap between them across either axis is a quarter of the spread. A limb
// thinner than the spread (a leg under a low lamp) then always meets some
// of them. Four reads at the corners stepped over such a limb, and its
// shadow was dark along its edges and lit down its middle.
const TILE_TAPS: u32 = 8u;
const TILE_SPREAD: array<vec2<f32>, 8> = array<vec2<f32>, 8>(
    vec2<f32>(0.125, -0.375),
    vec2<f32>(-0.125, 0.375),
    vec2<f32>(0.625, 0.125),
    vec2<f32>(-0.375, -0.625),
    vec2<f32>(-0.625, 0.625),
    vec2<f32>(-0.875, -0.125),
    vec2<f32>(0.375, 0.875),
    vec2<f32>(0.875, -0.875),
);

// A depth of `tile` as a distance from its light (metres).
fn tile_metres(tile: GpuTile, depth: f32) -> f32 {
    let near = tile.depth.x;
    let far = tile.depth.y;
    if tile.depth.z > 0.5 {
        return near + depth * (far - near);
    }
    return far * near / max(far - depth * (far - near), 1e-4);
}

// How much of a light reaches `position` past the caster in `tile`. The
// caster's centre lies `ahead` metres from `position` toward the light,
// whose source spans `source` radians across its half. First the depths
// around the point's place in the tile are read, as far apart as the
// light's source would spread the edge from the caster's centre. Those
// nearer the light than the point are what casts there, and their mean
// distance in front of the point sets how far the edge spreads. So a
// shadow is sharp where it meets what casts it (a foot, a plank on the
// sand) and softer farther away. Then depth comparisons are read that far
// apart, each filtered over 2 by 2 texels. Both readings are spread as
// `TILE_SPREAD` says.
fn tile_visibility(position: vec3<f32>, ahead: f32, tan_s: f32, tile: GpuTile) -> f32 {
    let clip = tile.view_proj * vec4<f32>(position, 1.0);
    if clip.w <= 1e-4 || clip.z <= 0.0 {
        return 1.0;
    }
    let inv_w = 1.0 / clip.w;
    let ndc = clip.xyz * inv_w;
    if abs(ndc.x) >= 1.0 || abs(ndc.y) >= 1.0 {
        return 1.0;
    }
    let uv = tile.rect.xy + vec2<f32>(ndc.x + 1.0, 1.0 - ndc.y) * 0.5 * tile.rect.zw;
    let depth = min(ndc.z, 1.0) - TILE_BIAS;
    let texel = tile.span.y;
    let low = tile.rect.xy + vec2<f32>(texel);
    let high = tile.rect.xy + tile.rect.zw - vec2<f32>(texel);
    let layer = i32(tile.span.z);
    // With Shadows at Low, one depth comparison at the point, filtered over
    // 2 by 2 texels, gives a hard edge.
    if shadows.low != 0u {
        return textureSampleCompareLevel(tile_atlas, tile_sampler, clamp(uv, low, high), layer, depth);
    }
    // How far the edge spreads behind a gap of `metres`, as a share of the
    // atlas.
    let widest = tile.rect.z * 0.125;
    let tan_over_span = tan_s / tile.span.x * tile.rect.z;
    let search = clamp(tan_over_span * max(ahead, 0.0), texel, widest);
    let point = tile_metres(tile, depth);
    var reach = search;
    let last = vec2<i32>(textureDimensions(tile_atlas)) - 1;
    let clamped_layer = clamp(layer, 0, i32(textureNumLayers(tile_atlas)) - 1);
    let inv_texel = 1.0 / texel;
    var blockers = 0.0;
    var gap = 0.0;
    for (var k = 0u; k < TILE_TAPS * TILE_SEARCH; k++) {
        let at = clamp(uv + TILE_SPREAD[k] * search, low, high);
        let found = textureLoad(tile_atlas, clamp(vec2<i32>(at * inv_texel), vec2<i32>(0), last), clamped_layer, 0);
        if found < depth {
            blockers += 1.0;
            gap += point - tile_metres(tile, found);
        }
    }
    if TILE_SEARCH == 1u {
        if blockers == 0.0 {
            return 1.0;
        }
        reach = clamp(tan_over_span * (gap / blockers), texel, widest);
    }
    var lit = 0.0;
    for (var k = 0u; k < TILE_TAPS; k++) {
        lit += textureSampleCompareLevel(tile_atlas, tile_sampler, clamp(uv + TILE_SPREAD[k] * reach, low, high), layer, depth);
    }
    return smoothstep(0.0, 1.0, lit * (1.0 / f32(TILE_TAPS)));
}

// The kept tile of `near_box`'s placeable under the light whose bit is
// `lights`, or `NO_TILE`.
fn kept_tile(near_box: vec4<u32>, b: GpuBox, lights: u32) -> u32 {
    let wanted = firstTrailingBit(lights) + 1u;
    let slots = b.tiles.y;
    for (var slot = 0u; slot < min(slots, KEPT_LIGHTS); slot++) {
        if ((near_box.w >> (6u * slot)) & 63u) == wanted {
            return b.tiles.x + slot;
        }
    }
    return NO_TILE;
}

fn near_lights_mask(near: Near) -> u32 {
    var mask = 0u;
    var casters = near.at;
    for (var k = 0u; k < near_count(near); k++) {
        mask |= shadows.casters[min(casters[k], CASTERS - 1u)].lights.x;
    }
    var placeables = near.box_at;
    for (var k = 0u; k < near_box_count(near); k++) {
        mask |= near_box_at(placeables[k]).y;
    }
    return mask;
}

// How much of light `index` of the list reaches `position` past the
// characters near it. It is 1 when all of it does and 0 when none does.
// Only the characters the light casts from are traced
// (`GpuCaster::lights`). Under Shadows at Ultra it is one ray toward the
// light (`ray_visibility`) in the place of the capsules, boxes and tiles.
// A fight's light's ray is then traced against the rooms too, so it runs
// with no caster near. The surface faces `normal`, which is 0 for a mesh
// without normals. Only a fight's ray reads it.
fn light_visibility(index: u32, light: GpuLight, position: vec3<f32>, normal: vec3<f32>, near: Near) -> f32 {
    let fight = light.kind.z == LIGHT_COMBAT;
    var walls = false;
@if(RAY_QUERIES) {
    walls = fight && shadows.rays != 0u;
}
    if !walls && near.count == 0u && near.boxes == 0u {
        return 1.0;
    }
    let to_light = fight_point(light, position) - position;
    let distance = length(to_light);
    if distance < 1e-3 {
        return 1.0;
    }
    var source = max(atan(LAMP_SOURCE / distance), LEAST_SOURCE);
    let sun = light.position_radius.w >= SUN_RADIUS;
    if sun {
        source = SUN_SOURCE;
    } else if fight {
        source = max(atan((FIGHT_SOURCE + 0.5 * light.way.w) / distance), LEAST_SOURCE);
    }
@if(RAY_QUERIES) {
    if shadows.rays != 0u {
        return ray_visibility(position, normal, to_light / distance, select(distance, RAY_REACH, sun), select(source, SUN_RAY_SOURCE, sun), near, 1u << index, fight);
    }
}
    return cone_visibility(position, to_light / distance, distance, source, near, 1u << index, fight);
}

@if(RAY_QUERIES) {
// The fragment's place on the screen, in pixels, for the noise that moves
// a shadow ray across a light's source each frame (`ray_noise`). The
// fragment shader sets it first.
var<private> ray_pixel: vec2<f32>;

// A sun's ray ends this far from the fragment (metres). No caster whose
// shadow falls on a fragment stands farther from it than that.
const RAY_REACH: f32 = 40.0;
// A ray starts this far from the fragment (metres).
const RAY_START: f32 = 0.002;
// A fight's light's ray starts this far off the surface along its normal,
// and ends this far short of the light (metres). The surface's own room
// mesh then does not stop it.
const RAY_LIFT: f32 = 0.03;
// The instances' masks. Characters carry bit 4 (`16u`) in addition to bit 0,
// rooms carry bit 1 (`2u`), placeables carry bits 0|2 (`5u`), and doors carry
// bits 0|2|3 (`13u`). Narrowing masks lets hardware BVH traversal skip
// irrelevant geometry classes without waking candidate intersection shaders.
const RAY_CASTERS: u32 = 1u;
const RAY_WALLS: u32 = 3u;
const RAY_PROPS: u32 = 4u;
const RAY_ROOM_DOORS: u32 = 10u;
const RAY_CHARS: u32 = 16u;
const RAY_WALLS_CHARS: u32 = 26u;

// Conservative sphere-vs-cone test against `near` characters and placeables.
// Returns bit 0 when any eligible character's padded sphere intersects the
// shadow cone from `position` along `direction` up to `distance`, and bit 1
// when any eligible placeable's padded sphere does. `tan_s` is `tan(source)`.
fn near_cone_hits(
    position: vec3<f32>,
    direction: vec3<f32>,
    distance: f32,
    tan_s: f32,
    near: Near,
    lights: u32,
) -> u32 {
    var hits = 0u;
    let sec_s = sqrt(1.0 + tan_s * tan_s);
    var casters = near.at;
    for (var k = 0u; k < near_count(near); k++) {
        let caster = caster_at(casters[k]);
        if lights != 0u && (caster.lights.x & lights) == 0u {
            continue;
        }
        let centre = caster.sphere.xyz - position;
        let ahead = dot(centre, direction);
        let r_sph = caster.sphere.w + 0.15;
        if ahead <= -r_sph || ahead >= distance + r_sph {
            continue;
        }
        let perp = centre - direction * clamp(ahead, 0.0, distance);
        let r_cone = r_sph * sec_s + max(ahead, 0.0) * tan_s;
        if dot(perp, perp) <= r_cone * r_cone {
            hits = hits | 1u;
            break;
        }
    }
    var placeables = near.box_at;
    for (var k = 0u; k < near_box_count(near); k++) {
        let near_box = near_box_at(placeables[k]);
        if lights != 0u && (near_box.y & lights) == 0u {
            continue;
        }
        let b = boxes.boxes[min(near_box.x, BOXES - 1u)].centre;
        let centre = b.xyz - position;
        let ahead = dot(centre, direction);
        let r_sph = b.w + 0.15;
        if ahead <= -r_sph || ahead >= distance + r_sph {
            continue;
        }
        let perp = centre - direction * clamp(ahead, 0.0, distance);
        let r_cone = r_sph * sec_s + max(ahead, 0.0) * tan_s;
        if dot(perp, perp) <= r_cone * r_cone {
            hits = hits | 2u;
            break;
        }
    }
    return hits;
}

// Interleaved gradient noise of `pixel`: a number from 0 to 1 that changes
// from one pixel to the next in a pattern the temporal resolve blends well.
fn gradient_noise(pixel: vec2<f32>) -> f32 {
    return fract(52.9829189 * fract(dot(pixel, vec2<f32>(0.06711056, 0.00583715))));
}

// A number from 0 to 1 for the pixel `pixel`, with no pattern across the
// screen.
fn pixel_hash(pixel: vec2<f32>) -> f32 {
    let p = vec2<u32>(max(pixel, vec2<f32>(0.0)));
    var h = p.x * 1664525u + p.y * 1013904223u;
    h = (h ^ (h >> 16u)) * 0x7feb352du;
    h = (h ^ (h >> 15u)) * 0x846ca68bu;
    h = h ^ (h >> 16u);
    return f32(h >> 8u) / 16777216.0;
}

// Three numbers from 0 to 1 for this fragment and this frame. The first is
// how far from the middle of a light's source a shadow ray goes, the second
// in which direction. The third eases a far caster's shadow (`ray_blocks`).
// The first two are gradient noises, the second over the pixel's place
// with its two sides swapped, so the two do not follow each other. Each
// moves with the frame's number, so the frames a pixel blends cover the
// source, and TAA or DLSS blends the rays into a soft edge.
fn ray_noise() -> vec3<f32> {
    let frame = globals.frame_count % 1024u;
    let moved = vec2<f32>(5.588238 * f32(frame % 64u));
    return vec3<f32>(
        gradient_noise(ray_pixel + moved),
        gradient_noise(ray_pixel.yx + vec2<f32>(31.0, 7.0) + moved),
        fract(pixel_hash(ray_pixel) + 0.618034 * f32(frame)),
    );
}

// Whether a candidate hit on the mesh numbered `number` (`ray_number`)
// stops a ray from `position` toward the light whose bit is `lights`. This
// keeps step 2's rules. A hit on the fragment's own model is rejected. A
// character must be among the casters `near` the fragment. That leaves out
// the fragment's own character, a character whose shadow does not fall on
// the fragment's room, one a storey above it and one behind it. The light
// must cast from the character (`GpuCaster::lights`), which leaves out the
// lights that do not see it and a light within 0.4 m of its body. A
// placeable must be among the boxes near the fragment by the same rules,
// and the light must cast from its box. A caster's shadow eases away over
// the last of its reach, as `ease` against a noise of the frame. A room's
// mesh, and a door that is not the fragment's own, stop a fight's light
// (`fight`). A door stops no other light. Only a fight's ray meets a room.
fn ray_blocks(number: u32, position: vec3<f32>, near: Near, lights: u32, fight: bool) -> f32 {
    if (number & RAY_ROOM) != 0u {
        return select(0.0, 1.0, fight);
    }
    let model = number & RAY_MODEL;
    if (number & RAY_PROP) == 0u {
        let slot = (number >> 10u) & 63u;
        var casters = near.at;
        for (var k = 0u; k < near_count(near); k++) {
            if casters[k] != slot {
                continue;
            }
            let caster = caster_at(slot);
            if lights != 0u && (caster.lights.x & lights) == 0u {
                return 0.0;
            }
            let gap = max(length(caster.sphere.xyz - position) - caster.sphere.w, 0.0);
            let reach = caster_reach(caster);
            return 1.0 - smoothstep(reach - SHADOW_EASE, reach, gap);
        }
        return 0.0;
    }
    // A model number of 1,024 or more keeps only its low 10 bits in the
    // instance's number. A placeable whose low bits are the fragment's own
    // is left out, so a body never shades itself, at the cost of a missing
    // shadow in the rare case of two such models side by side.
    if near.owner != NO_OWNER && model == (near.owner & RAY_MODEL) {
        return 0.0;
    }
    if (number & RAY_DOOR) != 0u {
        return select(0.0, 1.0, fight);
    }
    var placeables = near.box_at;
    for (var k = 0u; k < near_box_count(near); k++) {
        let near_box = near_box_at(placeables[k]);
        if (near_box.z & RAY_MODEL) != model {
            continue;
        }
        if lights != 0u && (near_box.y & lights) == 0u {
            return 0.0;
        }
        let b = box_at(near_box.x);
        let gap = max(length(b.centre.xyz - position) - b.centre.w, 0.0);
        return 1.0 - smoothstep(BOX_REACH - 1.0, BOX_REACH, gap);
    }
    return 0.0;
}

// How much of a light along `direction`, `distance` away and `source`
// radians across its half, reaches `position` past the casters `near`
// it, using 2 opposed stratified rays and analytical distance fade.
fn ray_visibility(position: vec3<f32>, normal: vec3<f32>, direction: vec3<f32>, distance: f32, source: f32, near: Near, lights: u32, fight: bool) -> f32 {
    // Declared here, not in the loop: naga's Metal output fails on a ray
    // query declared in a nested block.
    var query: ray_query;
    let tan_s = tan(source);
    let cone_hits = near_cone_hits(position, direction, distance, tan_s, near, lights);
    if !fight && cone_hits == 0u {
        return 1.0;
    }
    let room_doors_only = fight && cone_hits == 0u;
    let opaque_room_doors = room_doors_only && near.owner == NO_OWNER;
    let base_mask = select(0u, RAY_CHARS, (cone_hits & 1u) != 0u)
        | select(0u, RAY_PROPS, (cone_hits & 2u) != 0u)
        | select(0u, RAY_ROOM_DOORS, fight);
    let noise = ray_noise();
    let side = normalize(select(vec3<f32>(1.0, 0.0, 0.0), vec3<f32>(0.0, 1.0, 0.0), abs(direction.x) > 0.9));
    let across = normalize(cross(direction, side));
    let up = cross(across, direction);
    var vis_sum = 0.0;
    for (var s = 0u; s < 2u; s++) {
        let r = select(vec2<f32>(noise.x, noise.y), vec2<f32>(1.0 - noise.x, fract(noise.y + 0.5)), s == 1u);
        let turn = 6.2831853 * r.y;
        let offset = (across * cos(turn) + up * sin(turn)) * (sqrt(r.x) * tan_s);
        let way = direction + offset;
        let length_of_way = max(length(way), 1e-6);
        var toward = way / length_of_way;
        var reach = min(distance * length_of_way, RAY_REACH);
        var origin = position;
        var start = RAY_START;
        let mask = base_mask;
        if fight {
            // The point of the source this sample's ray goes to, seen from the
            // lifted start.
            let lift = normal * (RAY_LIFT * select(-1.0, 1.0, dot(normal, toward) >= 0.0));
            let light_at = position + toward * reach;
            origin = position + lift;
            let path = light_at - origin;
            let path_length = length(path);
            toward = path / max(path_length, 1e-4);
            reach = path_length - RAY_LIFT;
            start = select(RAY_START, RAY_LIFT, dot(normal, normal) < 1e-8);
            if reach <= start {
                vis_sum = vis_sum + 1.0;
                continue;
            }
        }
        if opaque_room_doors {
            rayQueryInitialize(&query, scene_rays, RayDesc(RAY_FLAG_FORCE_OPAQUE | RAY_FLAG_TERMINATE_ON_FIRST_HIT, RAY_ROOM_DOORS, start, reach, origin, toward));
            _ = rayQueryProceed(&query);
            let hit = rayQueryGetCommittedIntersection(&query);
            vis_sum = vis_sum + select(1.0, 0.0, hit.kind != RAY_QUERY_INTERSECTION_NONE);
            continue;
        }
        var soft_block = 0.0;
        rayQueryInitialize(&query, scene_rays, RayDesc(RAY_FLAG_FORCE_NO_OPAQUE | RAY_FLAG_TERMINATE_ON_FIRST_HIT, mask, start, reach, origin, toward));
        while rayQueryProceed(&query) {
            let hit = rayQueryGetCandidateIntersection(&query);
            let block = ray_blocks(ray_number(hit.instance_custom_data, hit.geometry_index), position, near, lights, fight);
            if block >= 0.99 {
                soft_block = 1.0;
                rayQueryConfirmIntersection(&query);
            } else {
                soft_block = max(soft_block, block);
            }
        }
        let hit = rayQueryGetCommittedIntersection(&query);
        vis_sum = vis_sum + select(1.0 - soft_block, 0.0, hit.kind != RAY_QUERY_INTERSECTION_NONE);
    }
    return vis_sum * 0.5;
}
}

// How much of a source along `direction`, `distance` away and `source`
// radians across its half, reaches `position` past the characters `near`
// it. Only the characters with a bit of `lights` set in their
// `GpuCaster::lights` are traced. A fight's light (`fight`) reads no
// placeable's kept tile.
fn cone_visibility(position: vec3<f32>, direction: vec3<f32>, distance: f32, source: f32, near: Near, lights: u32, fight: bool) -> f32 {
    let cos_s = cos(source);
    let sin_s = sin(source);
    let tan_s = sin_s / max(cos_s, 1e-6);
    var kept = 1.0;
    var casters = near.at;
    for (var k = 0u; k < near_count(near); k++) {
        let caster = caster_at(casters[k]);
        if lights != 0u && (caster.lights.x & lights) == 0u {
            continue;
        }
        // The cone toward the light must pass through the caster's sphere.
        let centre = caster.sphere.xyz - position;
        let ahead = dot(centre, direction);
        let perp = centre - direction * clamp(ahead, 0.0, distance);
        let r_cone = caster.sphere.w + max(ahead, 0.0) * source;
        if ahead <= -caster.sphere.w || dot(perp, perp) > r_cone * r_cone {
            continue;
        }
        var lit = 1.0;
        if lights != 0u && (caster.tiles.y & lights) != 0u {
            // The light has a tile of this caster. The tiles of the lights
            // before it in the list come first. A fight's light has one only
            // with Shadows at Low.
            let tile = caster.tiles.x + countOneBits(caster.tiles.y & (lights - 1u));
            lit = tile_visibility(position, ahead, tan_s, tile_at(tile));
        } else {
            let first = caster.lights.y;
            let end = capsules_end(first, caster.lights.z);
            for (var j = first; j < end; j++) {
                lit *= 1.0 - capsule_occlusion(position, direction, distance, source, cos_s, sin_s, capsule_at(j));
                if lit <= 0.002 {
                    break;
                }
            }
        }
        if lit < 0.999 {
            let gap = max(length(centre) - caster.sphere.w, 0.0);
            let reach = caster_reach(caster);
            let ease = 1.0 - smoothstep(reach - SHADOW_EASE, reach, gap);
            kept *= 1.0 - (1.0 - lit) * ease;
            if kept <= 0.002 {
                return 0.0;
            }
        }
    }
    var placeables = near.box_at;
    for (var k = 0u; k < near_box_count(near); k++) {
        let near_box = near_box_at(placeables[k]);
        if lights != 0u && (near_box.y & lights) == 0u {
            continue;
        }
        let box_idx = near_box.x;
        let box_sphere = boxes.boxes[min(box_idx, BOXES - 1u)].centre;
        let centre = box_sphere.xyz - position;
        let ahead = dot(centre, direction);
        let perp = centre - direction * clamp(ahead, 0.0, distance);
        let r_cone = box_sphere.w + max(ahead, 0.0) * source;
        if ahead <= -box_sphere.w || dot(perp, perp) > r_cone * r_cone {
            continue;
        }
        let b = box_at(box_idx);
        // A box does not shadow a light inside it: a kolto tank's or a Star
        // Map's own light. Its box shaded a wide ring of floor round it from
        // that light, which the owner saw on Manaan (21 November 2026).
        if box_distance(position + direction * distance, b) <= 0.0 {
            continue;
        }
        // A light with a kept tile of the placeable reads the tile. The
        // rest trace its box, unless it casts from its tiles alone.
        var tile = NO_TILE;
        if !fight {
            tile = kept_tile(near_box, b, lights);
        }
        // A point inside a box above its sunken base is not shaded by it
        // (`inside_box`).
        if tile == NO_TILE && ((b.tiles.z & BOX_CASTS) == 0u || inside_box(position, b)) {
            continue;
        }
        let gap = max(length(centre) - b.centre.w, 0.0);
        let ease = 1.0 - smoothstep(BOX_REACH - 1.0, BOX_REACH, gap);
        if tile != NO_TILE {
            let lit = tile_visibility(position, ahead, tan_s, kept_tile_at(tile));
            kept *= 1.0 - (1.0 - lit) * ease;
        } else {
            kept *= 1.0 - box_occlusion(position, direction, distance, source, b) * ease;
        }
        if kept <= 0.002 {
            return 0.0;
        }
    }
    return kept;
}

// How open the fragment at `pixel` is to the room's light: 1 in the open,
// less where something stands close to it (`ambient_occlusion`). It is 1
// on a surface the occlusion is not worked out for: under Classic lighting,
// under multisampling, and on what is truly see-through.
//
// The occlusion at a pixel is worked out for the surface whose depth the
// prepass holds there. A blended opaque surface (a bush, a bantha's hair)
// is in the prepass only where it is solid (`material.rs`'s
// `PROXY_SOLID`). Where it is less solid, the prepass holds what lies
// behind it, and the occlusion there is that surface's. Where a wall stands
// behind a bush, that occlusion is dark, and it drew a dark outline along
// the bush's edges and dark patches through its leaves. So a fragment that
// stands more than `OWN_GAP` metres in front of the surface in the prepass
// takes no occlusion, as a see-through surface takes none. A fragment the
// prepass drew stands where the prepass's surface is, and keeps its
// occlusion. So does a blended patch laid on the ground, such as a pile of
// sand, which takes the occlusion of the ground under it.
const OWN_GAP: f32 = 0.1;

// How far in front of the camera (metres) a point of depth `depth` stands.
// A perspective view's depths are reversed, with no far plane, so the
// distance is the near plane's over the depth. An orthographic view's
// depth falls evenly with the distance.
fn view_distance(depth: f32) -> f32 {
    let projection = view.clip_from_view;
    if projection[3][3] < 0.5 {
        return projection[3][2] / max(depth, 1e-9);
    }
    return (projection[3][2] - depth) / projection[2][2];
}

fn ambient_open(pixel: vec4<f32>) -> f32 {
@if(OCCLUDED) {
@if(!ROOM_SURFACE) {
@if(DEPTH_PREPASS) {
@if(!MULTISAMPLED) {
    let at = clamp(vec2<i32>(pixel.xy), vec2<i32>(0), vec2<i32>(textureDimensions(depth_prepass_texture)) - 1);
    let drawn = textureLoad(depth_prepass_texture, at, 0i);
    if drawn != pixel.z && view_distance(drawn) - view_distance(pixel.z) > OWN_GAP {
        return 1.0;
    }
}
}
}
    let ssao_at = clamp(vec2<i32>(pixel.xy), vec2<i32>(0), vec2<i32>(textureDimensions(screen_space_ambient_occlusion_texture)) - 1);
    return textureLoad(screen_space_ambient_occlusion_texture, ssao_at, 0i).r;
} @else {
    return 1.0;
}
}

// What the room's light is multiplied by on a surface of colour `base`
// that is `open` to it. The occlusion is a share of light, so it is taken
// on linear light and brought back to the stored values the lighting is
// worked out on. Light bounces between bright surfaces, so a bright surface
// darkens less than a dark one (Bevy's `ssao_multibounce`).
fn pbr_specular_scale() -> f32 {
    let raw = lights.visual_scales & 0xffffu;
    return select(f32(raw - 1u) * 0.001, 1.0, raw == 0u);
}

fn ao_strength_scale() -> f32 {
    let raw = (lights.visual_scales >> 16u) & 0xffffu;
    return select(f32(raw - 1u) * 0.001, 1.0, raw == 0u);
}

fn dark_room_light() -> f32 {
    return max(lights.sun_color.w, 0.0);
}

// Smoothly lifts very dark and unlit indirect lighting in linear space when the
// player raises `display.dark_room_light` (`0.0` = off, `1.0` = 100%). Bright
// lit areas are untouched, and subtle hemisphere + AO modulation preserves 3D
// form inside otherwise pitch-black rooms.
fn apply_dark_room_lift(
    lin: vec3<f32>,
    normal: vec3<f32>,
    has_normal: bool,
    ao_lin: vec3<f32>,
) -> vec3<f32> {
    let lift = dark_room_light();
    if lift <= 0.001 {
        return lin;
    }
    let hemi = select(0.84, 0.72 + 0.28 * clamp(normal.y * 0.5 + 0.5, 0.0, 1.0), has_normal);
    let ao_mod = mix(vec3<f32>(1.0), clamp(ao_lin, vec3<f32>(0.25), vec3<f32>(1.0)), 0.65);
    let amb_lin = decode_22(params.world_ambient.rgb);
    let amb_luma = dot(amb_lin, LUMA);
    let tint = select(
        vec3<f32>(1.0),
        mix(vec3<f32>(1.0), clamp(amb_lin / max(amb_luma, 0.02), vec3<f32>(0.75), vec3<f32>(1.25)), 0.30),
        amb_luma > 0.008,
    );
    let fill = vec3<f32>(0.10 * lift) * tint * hemi * ao_mod;
    let cur_luma = dot(lin, LUMA);
    let target_luma = dot(fill, LUMA);
    let dark_w = 1.0 - smoothstep(0.0, max(target_luma * 3.0, 0.08), cur_luma);
    return lin + fill * dark_w;
}

fn room_light_kept(open: f32, base: vec3<f32>) -> vec3<f32> {
@if(OCCLUDED) {
    let eff_open = clamp(1.0 - (1.0 - open) * ao_strength_scale(), 0.0, 1.0);
    if eff_open >= 0.999 {
        return vec3<f32>(1.0);
    }
    return pow(max(ssao_multibounce(eff_open, decode(base)), vec3<f32>(0.0)), vec3<f32>(1.0 / 2.2));
} @else {
    return vec3<f32>(1.0);
}
}

// The share of the occlusion a lightmapped surface takes, and the share of
// the contact darkening (`contact_shade`) kept beside the occlusion.
// Without the occlusion all of the contact darkening is kept.
@if(OCCLUDED) {
const LIGHTMAP_OCCLUDED: f32 = f32(constants::AO_LIGHTMAP_PERMILLE) / 1000.0;
const CONTACT_KEPT: f32 = f32(constants::AO_CONTACT_PERMILLE) / 1000.0;
} @else {
const LIGHTMAP_OCCLUDED: f32 = 0.0;
const CONTACT_KEPT: f32 = 1.0;
}

// The source of the room's light that model `model` keeps off the floor
// (`ProbeList::room_lights`): xyz the direction toward it, w how many
// radians it spans across its half. A model with no entry takes a source
// straight above, `OVERHEAD_SOURCE` wide. So does every model in Classic
// lighting, in an area without probes, and under `KJK_ROOM_SHADOW=up`.
fn room_light_of(model: u32) -> vec4<f32> {
    if model < PROBE_SLOTS {
        let room = probe_list.room_lights[min(model, PROBE_SLOTS - 1u)];
        if room.w > 0.0 {
            return room;
        }
    }
    return vec4<f32>(0.0, 1.0, 0.0, OVERHEAD_SOURCE);
}

// How much of the room's light reaches `position` past the characters and
// placeables `near` it. Each one blocks the source of its own room light
// (`room_light_of`), so each throws its shadow its own way. It is traced as
// `cone_visibility` traces a lamp, from every caster's capsules and every
// placeable's box. No tile is read.
fn room_light_visibility(position: vec3<f32>, near: Near) -> f32 {
    var casters = near.at;
    var kept = 1.0;
    for (var k = 0u; k < near_count(near); k++) {
        let caster = caster_at(casters[k]);
        let room = room_light_of(caster.lights.w);
        let direction = room.xyz;
        let centre = caster.sphere.xyz - position;
        let ahead = dot(centre, direction);
        let perp = centre - direction * clamp(ahead, 0.0, ROOM_LIGHT_DISTANCE);
        let r_cone = caster.sphere.w + max(ahead, 0.0) * room.w;
        if ahead <= -caster.sphere.w || dot(perp, perp) > r_cone * r_cone {
            continue;
        }
        let cos_s = cos(room.w);
        let sin_s = sin(room.w);
        var lit = 1.0;
        let first = caster.lights.y;
        let end = capsules_end(first, caster.lights.z);
        for (var j = first; j < end; j++) {
            lit *= 1.0 - capsule_occlusion(position, direction, ROOM_LIGHT_DISTANCE, room.w, cos_s, sin_s, capsule_at(j));
            if lit <= 0.002 {
                break;
            }
        }
        if lit < 0.999 {
            let gap = max(length(centre) - caster.sphere.w, 0.0);
            let reach = caster_reach(caster);
            let ease = 1.0 - smoothstep(reach - SHADOW_EASE, reach, gap);
            kept *= 1.0 - (1.0 - lit) * ease;
            if kept <= 0.002 {
                return 0.0;
            }
        }
    }
    var placeables = near.box_at;
    for (var k = 0u; k < near_box_count(near); k++) {
        let near_box = near_box_at(placeables[k]);
        let box_idx = near_box.x;
        let box_sphere = boxes.boxes[min(box_idx, BOXES - 1u)].centre;
        let room = room_light_of(near_box.z);
        let direction = room.xyz;
        // Under the fitted lights' trials a placeable's source is at least
        // `FITTED_BOX_SOURCE` wide, so its shadow is soft away from its foot.
        var source = room.w;
        if light_trial() != 0u {
            source = max(source, FITTED_BOX_SOURCE);
        }
        let centre = box_sphere.xyz - position;
        let ahead = dot(centre, direction);
        let perp = centre - direction * clamp(ahead, 0.0, ROOM_LIGHT_DISTANCE);
        let r_cone = box_sphere.w + max(ahead, 0.0) * source;
        if ahead <= -box_sphere.w || dot(perp, perp) > r_cone * r_cone {
            continue;
        }
        let b = box_at(box_idx);
        if (b.tiles.z & BOX_CASTS) == 0u || inside_box(position, b) {
            continue;
        }
        let gap = max(length(centre) - b.centre.w, 0.0);
        let ease = 1.0 - smoothstep(BOX_REACH - 1.0, BOX_REACH, gap);
        kept *= 1.0 - box_occlusion(position, direction, ROOM_LIGHT_DISTANCE, source, b) * ease;
        if kept <= 0.002 {
            return 0.0;
        }
    }
    return kept;
}

// What a surface keeps of the light bounced about the room where a
// character's body nearly meets it. That is under the feet, beside a body
// lying on the floor, and behind a back against a wall.
fn contact_shade(position: vec3<f32>, normal: vec3<f32>, near: Near) -> f32 {
    var casters = near.at;
    var kept = 1.0;
    for (var k = 0u; k < near_count(near); k++) {
        let ci = casters[k];
        let sphere = shadows.casters[min(ci, CASTERS - 1u)].sphere;
        let reach = sphere.w + CONTACT_REACH;
        let off = position - sphere.xyz;
        if dot(off, off) >= reach * reach {
            continue;
        }
        let c_lights = shadows.casters[min(ci, CASTERS - 1u)].lights;
        let first = c_lights.y;
        let end = capsules_end(first, c_lights.z);
        for (var j = first; j < end; j++) {
            let capsule = capsule_at(j);
            let a = capsule.a.xyz;
            let ba = capsule.b.xyz - a;
            let s = saturate(dot(position - a, ba) / max(dot(ba, ba), 1e-8));
            let to_body = a + ba * s - position;
            let facing_raw = dot(normal, to_body);
            if facing_raw <= 0.0 {
                continue;
            }
            let radius = capsule.a.w;
            let max_d = radius + CONTACT_REACH;
            let gap2 = dot(to_body, to_body);
            if gap2 >= max_d * max_d {
                continue;
            }
            let inv_gap = inverseSqrt(max(gap2, 1e-8));
            let gap = gap2 * inv_gap;
            let clearance = gap - radius;
            let facing = min(facing_raw * inv_gap, 1.0);
            let near_body = 1.0 - smoothstep(0.0, CONTACT_REACH, clearance);
            let seen = min(1.0, (radius * radius) / max(gap2, 1e-8));
            kept *= 1.0 - CONTACT_DARKNESS * facing * near_body * seen;
        }
    }
    var placeables = near.box_at;
    for (var k = 0u; k < near_box_count(near); k++) {
        let box_idx = near_box_at(placeables[k]).x;
        let centre = boxes.boxes[min(box_idx, BOXES - 1u)].centre;
        let reach = centre.w + CONTACT_REACH;
        let to_box = centre.xyz - position;
        if dot(to_box, to_box) >= reach * reach {
            continue;
        }
        let facing_raw = dot(normal, to_box);
        if facing_raw <= 0.0 {
            continue;
        }
        let b = box_at(box_idx);
        if (b.tiles.z & BOX_CASTS) == 0u {
            continue;
        }
        let clearance = box_distance(position, b);
        // The floor under a placeable, inside the box's sunken base, is as
        // dark as the floor at the box's side (`inside_box`).
        if clearance >= CONTACT_REACH || inside_box(position, b) {
            continue;
        }
        let facing = min(facing_raw * inverseSqrt(max(dot(to_box, to_box), 1e-8)), 1.0);
        let near_box = 1.0 - smoothstep(0.0, CONTACT_REACH, clearance);
        kept *= 1.0 - CONTACT_DARKNESS * BOX_CONTACT * facing * near_box;
    }
    return kept;
}

// What `light` weighs in `room_shadow` at `position` of `room` facing
// `normal`, or zero when it does not light the point.
fn room_light_weight(light: GpuLight, position: vec3<f32>, normal: vec3<f32>, room: u32) -> vec3<f32> {
    if light.kind.x != 0u
        || light.kind.z == LIGHT_COMBAT
        || light.kind.w == LIGHT_SOURCE_ROOM_ANIMATED
        || !reaches_room(light, room)
    {
        return vec3<f32>(0.0);
    }
    let radius = light.position_radius.w;
    let to_light = light.position_radius.xyz - position;
    let dist2 = dot(to_light, to_light);
    if dist2 >= radius * radius {
        return vec3<f32>(0.0);
    }
    let inv_dist = inverseSqrt(max(dist2, 1e-8));
    let facing = max(0.0, dot(normal, to_light * inv_dist));
    if facing <= 0.0 {
        return vec3<f32>(0.0);
    }
    let distance = dist2 * inv_dist;
    let falloff = (radius * radius) / ((radius + distance) * (radius + distance));
    let reach = 1.0 - smoothstep(0.9 * radius, radius, distance);
    let weight = light.color_multiplier.rgb * (light.color_multiplier.w * falloff * reach * facing);
    if max3(weight) < 1e-3 {
        return vec3<f32>(0.0);
    }
    return weight;
}

// A room's baked light `lighting` at `position` of room `room`, with the
// characters' shadows on it. The lightmap is taken to hold the light of
// each light of the list that lights the point, and light bounced about
// the room. Each light's share of the lightmap is its weight over all the
// weights. A light's weight is how much it would light the point by
// fixed-function lighting, from its colour, falloff and facing. A shadow
// takes the share of each light it blocks, so it never takes more than the
// lightmap holds. It always leaves `ROOM_KEPT` of the baked light. A
// fight's light is not in the lightmap, so its shadow is taken where its
// light is added (`combat_lights`).
//
// `sunlit` is the share of the suns that reaches the point, where the
// lightmap knows it, and 1 elsewhere. A sun's shadow takes that share of the
// sun's light alone: in the shade of a house the sun gives nothing, so a
// character there blocks nothing of it.
fn room_shadow(position: vec3<f32>, normal: vec3<f32>, room: u32, lighting: vec3<f32>, near: Near, sunlit: f32, baked_room: bool) -> vec3<f32> {
    var cast_near = near;
    if baked_room {
        cast_near = characters_only(near);
    }
    if cast_near.count == 0u && cast_near.boxes == 0u {
        return lighting;
    }
    var weights = vec3<f32>(FILL_WEIGHT);
    var blocked = vec3<f32>(0.0);
@if(FITTED_LIGHTS) {
    // Baked outdoor areas store their exact directional suns in `probe_list.sun_way`
    // (`sun_curve.w < 0.5`); trace character shadows directly along those directions
    // rather than relying on legacy AreaLights that may sit at a different angle or be evicted.
    let use_probe_suns = baked_room && probe_list.sun_way.w > 0.5 && probe_list.sun_curve.w < 0.5;
    if use_probe_suns {
        let facing1 = max(0.0, dot(normal, probe_list.sun_way.xyz));
        let weight1 = probe_list.sun_colour.rgb * facing1;
        if max3(weight1) >= 1e-3 {
            weights = weights + weight1 * (1.0 + SKY_FILL);
            if sunlit > 1e-3 {
                let vis1 = baked_sun_visibility(position, normal, probe_list.sun_way.xyz, cast_near);
                blocked = blocked + weight1 * sunlit * (1.0 - vis1);
            }
        }
        if probe_list.sun2_way.w > 0.5 {
            let facing2 = max(0.0, dot(normal, probe_list.sun2_way.xyz));
            let weight2 = probe_list.sun2_colour.rgb * facing2;
            if max3(weight2) >= 1e-3 {
                weights = weights + weight2 * (1.0 + SKY_FILL);
                if sunlit > 1e-3 {
                    let vis2 = baked_sun_visibility(position, normal, probe_list.sun2_way.xyz, cast_near);
                    blocked = blocked + weight2 * sunlit * (1.0 - vis2);
                }
            }
        }
    }
}
    var cast_mask = 0u;
    if !baked_room {
        cast_mask = near_lights_mask(cast_near);
        let n_lights = light_count();
        var mask = cast_mask;
        for (var step = 0u; step < MAX_LIGHTS; step++) {
            if mask == 0u {
                break;
            }
            let i = firstTrailingBit(mask);
            mask = mask & (mask - 1u);
            if i >= n_lights {
                break;
            }
            let light = light_at(i);
            let weight = room_light_weight(light, position, normal, room);
            if max3(weight) == 0.0 {
                continue;
            }
            let radius = light.position_radius.w;
            weights = weights + weight;
            if radius >= SUN_RADIUS {
                weights = weights + weight * SKY_FILL;
            }
            // Only the baked trial knows a share below 1 (`FITTED_LIGHTS`).
@if(FITTED_LIGHTS) {
            let reaches = select(1.0, sunlit, radius >= SUN_RADIUS);
} @else {
            let reaches = 1.0;
}
            blocked = blocked + weight * reaches * (1.0 - light_visibility(i, light, position, normal, cast_near));
        }
    }
    // The room's light, kept off a surface that faces up. Its weight is
    // the same whichever way each caster's source lies. It traces every
    // capsule and box near, so Shadows at Low leaves it out.
    let up = OVERHEAD_WEIGHT * saturate(normal.y);
@if(FITTED_LIGHTS) {
    let do_overhead = !baked_room && up > 0.0 && shadows.low == 0u;
} @else {
    let do_overhead = up > 0.0 && shadows.low == 0u;
}
    if do_overhead {
        let overhead = room_light_visibility(position, cast_near);
        weights = weights + vec3<f32>(up);
        blocked = blocked + vec3<f32>(up * (1.0 - overhead));
    }
    // Non-casting lights only normalize `taken` when something is actually
    // blocked (or debug mode 2 asks for total weights).
    if !baked_room && (max3(blocked) > 0.0 || shadows.debug == 2u) {
        let n_lights = light_count();
        for (var i = 0u; i < n_lights; i++) {
            if (cast_mask & (1u << i)) != 0u {
                continue;
            }
            let light = light_at(i);
            let weight = room_light_weight(light, position, normal, room);
            if max3(weight) == 0.0 {
                continue;
            }
            weights = weights + weight;
            if light.position_radius.w >= SUN_RADIUS {
                weights = weights + weight * SKY_FILL;
            }
        }
    }
    let taken = lighting * blocked / weights;
    // `KJK_SHADOW_DEBUG=2`: red is the share of the light blocked, green
    // the weight of all the lights, blue how many characters are near.
    if shadows.debug == 2u {
        return vec3<f32>(max3(blocked / weights), max3(weights), f32(cast_near.count) / 6.0);
    }
    let contact = mix(1.0, contact_shade(position, normal, cast_near), CONTACT_KEPT);
    return max(lighting - taken, lighting * ROOM_KEPT) * contact;
}

// The point of a fight's light nearest `position`. For a light on a line
// (a flying bolt), it is the nearest point of the line. For any other light
// it is the light itself.
fn fight_point(light: GpuLight, position: vec3<f32>) -> vec3<f32> {
    let at = light.position_radius.xyz;
    let half = light.way.w;
    if half <= 0.0 {
        return at;
    }
    let along = clamp(dot(position - at, light.way.xyz), -half, half);
    return at + light.way.xyz * along;
}

// How strong a fight's light is at `distance` from it. It falls off as an
// inverse square around a core whose size is `FIGHT_CORE` of its `radius`.
// It is at full strength at the light and at half strength at the core's
// edge. Its long tail eases to nothing at the radius. The light is strong
// close by and never makes a flat disc.
fn fight_falloff(distance: f32, radius: f32) -> f32 {
    let x = distance / max(FIGHT_CORE * radius, 1e-4);
    let edge = distance / max(radius, 1e-4);
    let window = saturate(1.0 - edge * edge * edge * edge);
    return window * window / (1.0 + x * x);
}

// What one fight's light gives a surface at `position`, measured from the
// fragment itself. A surface turned away from the light keeps
// `COMBAT_WRAP` of it. A light that only brightens the ambient lights from
// all sides. So does any light on a mesh without normals.
fn fight_light(light: GpuLight, position: vec3<f32>, normal: vec3<f32>, has_normal: bool) -> vec3<f32> {
    let radius = light.position_radius.w;
    let to_light = fight_point(light, position) - position;
    let distance = length(to_light);
    if distance >= radius {
        return vec3<f32>(0.0);
    }
    var facing = 1.0;
    if has_normal && light.kind.x == 0u {
        let lambert = max(0.0, dot(normal, to_light / max(1e-4, distance)));
        facing = COMBAT_WRAP + (1.0 - COMBAT_WRAP) * lambert;
    }
    // A light fitting's trial light shines mostly out of its fitting. Only
    // `KJK_FOUND_LIGHTS` gives a light a cone (`FITTED_LIGHTS`).
    var cone = 1.0;
@if(FITTED_LIGHTS) {
    if light.aim.w > 0.0 {
        let out = dot(light.aim.xyz, -to_light / max(1e-4, distance));
        // What is beside or behind it keeps a third, so the panel a lamp
        // sits in does not go black.
        cone = 0.33 + 0.67 * smoothstep(light.aim.w - 0.5, light.aim.w + 0.1, out);
    }
}
    return light.color_multiplier.rgb * (light.color_multiplier.w * fight_falloff(distance, radius) * facing * cone);
}

// Where each room's set `b` direct-light receiving scale starts (`fitted_lights::SCALES_AT`),
// where the grid's cells start (`fitted_lights::CELLS_AT`), and the strongest colour a list holds.
const FITTED_SCALES: u32 = 520u;
const FITTED_CELLS: u32 = 648u;
const FITTED_COLOUR_MOST: f32 = 4.0;

@if(FITTED_LIGHTS) {
// A word of the fitted lights' grid.
fn fitted_word(at: u32) -> u32 {
    return fitted[at / 4u][at % 4u];
}

// The receiving room's calibrated set `b` direct-light scale (`0.5..=6.0`, default 1.0).
fn fitted_room_scale(room: u32) -> f32 {
    if room >= VIS_ROOMS || arrayLength(&fitted) <= (FITTED_SCALES + VIS_ROOMS) / 4u {
        return 1.0;
    }
    let s = bitcast<f32>(fitted_word(FITTED_SCALES + room));
    return select(1.0, s, s > 1e-4 && s < 64.0);
}
}

// What the area's light fittings give a surface: with the shadows of the
// characters and placeables near it, without them, and GGX specular.
struct Fitted {
    lit: vec3<f32>,
    whole: vec3<f32>,
    spec: vec3<f32>,
}

struct PbrProps {
    roughness: f32,
    metalness: f32,
    f0: vec3<f32>,
    cavity: f32,
    shiny: f32,
}

fn derive_pbr(base_rgb: vec3<f32>, texel_a: f32, rm_texel: vec4<f32>) -> PbrProps {
    let has_env = (params.flags & ENVMAP) != 0u;
    let shiny = select(0.0, clamp(1.0 - texel_a, 0.0, 1.0), has_env);
    var roughness = 0.82;
    var metalness = 0.0;
    var cavity = 1.0;
    if (params.flags & HAS_PBR_RM) != 0u {
        roughness = clamp(rm_texel.r, 0.05, 1.0);
        metalness = clamp(rm_texel.g, 0.0, 1.0);
        // A blue of 0 is a fully closed recess. A map with no cavity at all
        // has its blue set to 255 at load (`material_maps::settle_rm_maps`).
        cavity = clamp(rm_texel.b, 0.1, 1.0);
    } else if has_env && shiny > 0.04 {
        let gloss = smoothstep(0.08, 0.92, shiny);
        roughness = mix(0.76, 0.18, gloss * gloss);
        metalness = smoothstep(0.25, 0.90, shiny) * 0.80;
    }
    var f0 = vec3<f32>(0.04);
    if metalness > 0.001 {
        f0 = mix(vec3<f32>(0.04), decode_22(base_rgb), metalness);
    }
    return PbrProps(roughness, metalness, f0, cavity, shiny);
}

// Cook-Torrance GGX microfacet specular term including NdotL cosine factor.
fn ggx_spec(n: vec3<f32>, v: vec3<f32>, l: vec3<f32>, roughness: f32, f0: vec3<f32>) -> vec3<f32> {
    let ndotl = max(dot(n, l), 0.0);
    if ndotl <= 1e-4 {
        return vec3<f32>(0.0);
    }
    let ndotv = max(dot(n, v), 1e-4);
    let h_raw = v + l;
    let h_len2 = dot(h_raw, h_raw);
    if h_len2 <= 1e-8 {
        return vec3<f32>(0.0);
    }
    let h = h_raw * inverseSqrt(h_len2);
    let ndoth = max(dot(n, h), 0.0);
    let vdoth = max(dot(v, h), 0.0);
    let a = roughness * roughness;
    let a2 = max(a * a, 1e-4);
    let denom = ndoth * ndoth * (a2 - 1.0) + 1.0;
    let d = a2 / (PI * denom * denom);
    let k = (roughness + 1.0) * (roughness + 1.0) * 0.125;
    let omk = 1.0 - k;
    // Algebraically cancel `ndotv * ndotl` between Smith G and `4 * ndotv * ndotl`.
    let vis = 0.25 / max((ndotv * omk + k) * (ndotl * omk + k), 1e-4);
    let omv = max(1.0 - vdoth, 0.0);
    let omv2 = omv * omv;
    let fresnel = f0 + (vec3<f32>(1.0) - f0) * (omv2 * omv2 * omv);
    let spec = min((d * vis * ndotl) * fresnel, vec3<f32>(PBR_SPEC_CAP));
@if(HAS_PAINT_COAT || WET_SURFACE) {
    if coat.x > 0.0 {
        return coat_spec(spec, ndotv, ndotl, ndoth, omv2 * omv2 * omv);
    }
}
    return spec;
}

@if(DETAIL_NORMAL) {
// The normal the surface is shaded with, for the reflections
// (`detail_normals.rs`). Zero where the surface has none.
var<private> detail_normal: vec3<f32>;
}

@if(HAS_PAINT_COAT || WET_SURFACE) {
// A painted texel's clear coat (`maps.paint`), or rain's film of water
// (`wet_surface`): x its share, y its roughness, z how bright the lights'
// highlights on it are. Zero off the paint and where it is dry.
var<private> coat: vec3<f32>;

const COAT_F0: f32 = 0.04;
// The light fittings are lamps, not points: on a coat smoother than this
// their highlight would shrink under a pixel.
const COAT_LIGHT_ROUGH: f32 = 0.16;
// How strongly a full coat asks the reflections to reflect (`ssr.wesl`).
const COAT_SSR: f32 = 0.55;

// The paint's specular `spec` under its clear coat, from `ggx_spec`'s dot
// products and its Fresnel term `omh5` ((1 - v.h)^5). The coat lets through
// what its own reflection leaves, and adds its own highlight.
fn coat_spec(spec: vec3<f32>, ndotv: f32, ndotl: f32, ndoth: f32, omh5: f32) -> vec3<f32> {
    let omv = 1.0 - ndotv;
    let omv2 = omv * omv;
    let coat_f = COAT_F0 + (1.0 - COAT_F0) * (omv2 * omv2 * omv);
    let cr = max(coat.y, COAT_LIGHT_ROUGH);
    let ca = cr * cr;
    let ca2 = max(ca * ca, 1e-4);
    let cdenom = ndoth * ndoth * (ca2 - 1.0) + 1.0;
    let cd = ca2 / (PI * cdenom * cdenom);
    let ck = (cr + 1.0) * (cr + 1.0) * 0.125;
    let comk = 1.0 - ck;
    let cvis = 0.25 / max((ndotv * comk + ck) * (ndotl * comk + ck), 1e-4);
    let cfres = COAT_F0 + (1.0 - COAT_F0) * omh5;
    let lobe = min(vec3<f32>((cd * cvis * ndotl) * cfres), vec3<f32>(PBR_SPEC_CAP));
    return spec * (1.0 - coat.x * coat_f) + lobe * (coat.x * coat.z);
}
}

@if(WET_SURFACE) {
// Rain's film of water between the puddles (`wet_surface`): x its share,
// y its roughness, z the paint's own coat under it. Zero where it is dry.
var<private> wet_film: vec3<f32>;
}

@if(HAS_HEIGHT_MAP) {
// A deep map crossed over many texels takes up to PARALLAX_DEEP_STEPS, so
// that no step passes over a rim's corner (one step per this many texels).
const PARALLAX_TEXELS_PER_STEP: f32 = 1.5;
const PARALLAX_DEEP_STEPS: f32 = 96.0;
// Under this cosine between the view and the surface the effect fades out,
// where the ray would cross the texture too far to stay put.
const PARALLAX_GRAZE_LOW: f32 = 0.08;
const PARALLAX_GRAZE_HIGH: f32 = 0.3;
const PARALLAX_SURFACE: f32 = 128.0 / 255.0;
// How far above the surface the march begins, as a share of the depth:
// the height of a raised plate up to 160 of 255.
const PARALLAX_RAISE: f32 = 0.25;
// What `parallax_steepness` counts as a wall. A wall shows the texture
// blurred by this many mips and darkened from its top to its foot.
const PARALLAX_WALL_MIP: f32 = 1.0;
const PARALLAX_WALL_AREA_MIP: f32 = 3.0;
const PARALLAX_WALL_DEEP: f32 = 0.03;
const PARALLAX_WALL_LOW: f32 = 1.0;
const PARALLAX_WALL_HIGH: f32 = 3.0;
const PARALLAX_WALL_BLUR: f32 = 4.0;
const PARALLAX_WALL_TOP: f32 = 0.55;
const PARALLAX_WALL_FLOOR: f32 = 0.2;
// How far inside a recess, from the foot of its far wall, the wall reads
// its colour when the bottom of the range lies past that wall.
const PARALLAX_WALL_FOOT_TEXELS: f32 = 3.0;
// Secant steps between the last layer above the height map and the first
// under it, so that a deep map does not show the layers as terraces.
const PARALLAX_REFINE: u32 = 3u;

// The self-shadow's march toward the light, and how steeply a raised edge
// must stand over the ray to shade it fully. An edge lower than the bias or
// nearer than the near limit (metres) casts nothing, so that the texture's
// grain does not speckle flat plates. A light this close to grazing casts
// nothing either: its march would cross the texture too far.
const PARALLAX_SHADOW_STEPS: f32 = 12.0;
const PARALLAX_SHADOW_SOFT: f32 = 6.0;
const PARALLAX_SHADOW_BIAS: f32 = 0.002;
const PARALLAX_SHADOW_NEAR: f32 = 0.015;
const PARALLAX_SHADOW_GRAZE_LOW: f32 = 0.15;
const PARALLAX_SHADOW_GRAZE_HIGH: f32 = 0.35;
// On a wall the march reads the height map this many times coarser, so
// that the rim's texel steps do not cut the shadow into teeth.
const PARALLAX_SHADOW_WALL_BLUR: f32 = 4.0;

// The depth under the surface of a height map's texel `h`, as a share of
// `maps.parallax.x`: 0 at grey 128, 1 at black, and at least -PARALLAX_RAISE.
fn height_to_depth(h: f32) -> f32 {
    return clamp((PARALLAX_SURFACE - h) / PARALLAX_SURFACE, -PARALLAX_RAISE, 1.0);
}

// Where `parallax_uv` met the height map: its UVs, its depth as a share of
// `maps.parallax.x` and the fade (in w), and the surface's UV gradients,
// normal and mip level for `parallax_shadow`. A fade of 0 marks no hit.
var<private> parallax_hit: vec4<f32>;
var<private> parallax_grad_u: vec3<f32>;
var<private> parallax_grad_v: vec3<f32>;
var<private> parallax_normal: vec3<f32>;
var<private> parallax_mip: f32;
// How much the hit lies on a steep wall of the height map (0 to 1), whose
// colour is the rim's texels stretched down it.
var<private> parallax_wall: f32;

// Where the view ray, entering the surface at `uv`, meets the height map.
// The UVs' gradients along the surface turn the ray's slant into a shift
// of UVs, so the depth is in metres whatever the texture's scale.
fn parallax_uv(
    uv: vec2<f32>,
    world: vec3<f32>,
    dp1: vec3<f32>,
    dp2: vec3<f32>,
    duv1: vec2<f32>,
    duv2: vec2<f32>,
) -> vec2<f32> {
    if (lights.enhanced & ENHANCED_BIT) == 0u || (params.flags & ON_TOP) != 0u {
        return uv;
    }
    let to_eye = view.world_position - world;
    let dist = length(to_eye);
    let face = cross(dp1, dp2);
    let face_len2 = dot(face, face);
    if face_len2 <= 1e-20 || dist <= 1e-4 {
        return uv;
    }
    let v = to_eye / dist;
    var n = face * inverseSqrt(face_len2);
    n = select(n, -n, dot(n, v) < 0.0);
    let ndotv = dot(n, v);
    let fade = (1.0 - smoothstep(maps.parallax.z, maps.parallax.w, dist))
        * smoothstep(PARALLAX_GRAZE_LOW, PARALLAX_GRAZE_HIGH, ndotv);
    if fade <= 0.001 {
        return uv;
    }
    let dp2perp = cross(n, dp2);
    let dp1perp = cross(dp1, n);
    let det = dot(dp1, dp2perp);
    if abs(det) <= 1e-20 {
        return uv;
    }
    let grad_u = (dp2perp * duv1.x + dp1perp * duv2.x) / det;
    let grad_v = (dp2perp * duv1.y + dp1perp * duv2.y) / det;
    let dims = vec2<f32>(textureDimensions(height_texture));
    // Explicit mip level from UV gradients (minor axis clamped within 2 mips of
    // major axis), avoiding 16x anisotropic fetches on every step of the height
    // and shadow marches while keeping grazing floors and walls sharp.
    let dx = duv1 * dims;
    let dy = duv2 * dims;
    let d2_max = max(dot(dx, dx), dot(dy, dy));
    let d2_min = min(dot(dx, dx), dot(dy, dy));
    let mip = max(0.5 * log2(max(max(d2_min, d2_max * 0.0625), 1e-12)), 0.0);
    let shift = -(maps.parallax.x * fade / ndotv) * vec2<f32>(dot(grad_u, v), dot(grad_v, v));
    parallax_grad_u = grad_u;
    parallax_grad_v = grad_v;
    parallax_normal = n;
    parallax_mip = mip;
@if(HAS_PACKED_HEIGHT) {
    var min_d = maps.height_bounds.x;
    var max_d = maps.height_bounds.y;
    // Conservative local [min, max] depth bracket from the 3x3 dilated extrema
    // mip pyramid (`height_aux_texture.ba`): skips empty air above recesses and
    // collapses flat plates to a single fetch without ever missing a hit.
    let half_d = 0.5 * (max_d - min_d);
    let mid_uv = uv + shift * (min_d + half_d);
    let aux_dims = vec2<f32>(textureDimensions(height_aux_texture));
    let rad_aux = abs(shift * aux_dims) * half_d;
    let mip_aux = ceil(log2(max(2.0 * max(rad_aux.x, rad_aux.y), 1.0)));
    let aux_ba = textureSampleLevel(height_aux_texture, base_sampler, mid_uv, mip_aux).ba;
    let local_min_d = height_to_depth(aux_ba.x);
    let local_max_d = height_to_depth(aux_ba.y);
    min_d = clamp(local_min_d, min_d, max_d);
    max_d = clamp(local_max_d, min_d, max_d);
} @else {
    let min_d = -PARALLAX_RAISE;
    let max_d = 1.0;
}
    let span = max(max_d - min_d, 0.0);
    let crossed = length(shift * dims) * span * exp2(-mip);
    if crossed < 0.25 {
        let hit = parallax_depth_level(uv + shift * min_d, mip);
        parallax_hit = vec4<f32>(uv + shift * hit, hit, fade);
        return parallax_hit.xy;
    }
    var ray = min_d;
    var gap = parallax_depth_level(uv + shift * ray, mip) - ray;
    if gap <= 0.0 {
        parallax_hit = vec4<f32>(uv + shift * ray, ray, fade);
        return parallax_hit.xy;
    }
    let count = u32(clamp(
        ceil(crossed / PARALLAX_TEXELS_PER_STEP),
        4.0,
        PARALLAX_DEEP_STEPS,
    ));
    let layer = span / f32(count);
    for (var i = 0u; i < count; i = i + 1u) {
        let next_ray = ray + layer;
        let next_gap = parallax_depth_level(uv + shift * next_ray, mip) - next_ray;
        if next_gap <= 0.0 {
            var above = ray;
            var above_gap = gap;
            var below = next_ray;
            var below_gap = next_gap;
            for (var k = 0u; k < PARALLAX_REFINE; k = k + 1u) {
                let mid = above + (below - above) * above_gap / max(above_gap - below_gap, 1e-5);
                let mid_gap = parallax_depth_level(uv + shift * mid, mip) - mid;
                if mid_gap > 0.0 {
                    above = mid;
                    above_gap = mid_gap;
                } else {
                    below = mid;
                    below_gap = mid_gap;
                }
            }
            let hit = above + (below - above) * above_gap / max(above_gap - below_gap, 1e-5);
            parallax_hit = vec4<f32>(uv + shift * hit, hit, fade);
            if max_d * maps.parallax.x <= PARALLAX_WALL_DEEP {
                return parallax_hit.xy;
            }
            parallax_wall = parallax_steepness(parallax_hit.xy, grad_u, grad_v, dims) * fade;
            if parallax_wall <= 0.001 {
                return parallax_hit.xy;
            }
            // A wall hit reads every texture where the ray reaches the
            // bottom of the range, which moves with each pixel, instead of
            // the rim's few texels stretched down the wall. In a recess
            // shallower than the range, that point lies past the far wall on
            // the plate beyond, so there the wall reads the recess just short
            // of its foot instead.
            let far = uv + shift;
            let toward = shift * dims;
            let back = toward * inverseSqrt(max(dot(toward, toward), 1e-8)) / dims;
            let foot = parallax_hit.xy - back * PARALLAX_WALL_FOOT_TEXELS;
            let past = smoothstep(0.0, 0.1, hit - parallax_depth_level(far, PARALLAX_WALL_MIP));
            return mix(parallax_hit.xy, mix(far, foot, past), parallax_wall);
        }
        ray = next_ray;
        gap = next_gap;
    }
    parallax_hit = vec4<f32>(uv + shift * max_d, max_d, fade);
    return parallax_hit.xy;
}

// How much `uv` lies on a wall of the height map, from 0 to 1: a slope
// steeper than PARALLAX_WALL_LOW to PARALLAX_WALL_HIGH (metres of drop per
// metre along the surface) on the map's mip PARALLAX_WALL_MIP, where the map
// averaged over PARALLAX_WALL_AREA_MIP lies deeper than PARALLAX_WALL_DEEP.
// A seam or a greeble is too narrow to sink that average, so it stays
// plate. Both read mips, which change smoothly as `uv` slides along an edge.
fn parallax_steepness(uv: vec2<f32>, grad_u: vec3<f32>, grad_v: vec3<f32>, dims: vec2<f32>) -> f32 {
    let area = parallax_depth_level(uv, PARALLAX_WALL_AREA_MIP) * maps.parallax.x;
    if area <= PARALLAX_WALL_DEEP {
        return 0.0;
    }
    let step = exp2(PARALLAX_WALL_MIP) / dims;
    let east = parallax_depth_level(uv + vec2<f32>(step.x, 0.0), PARALLAX_WALL_MIP);
    let west = parallax_depth_level(uv - vec2<f32>(step.x, 0.0), PARALLAX_WALL_MIP);
    let north = parallax_depth_level(uv + vec2<f32>(0.0, step.y), PARALLAX_WALL_MIP);
    let south = parallax_depth_level(uv - vec2<f32>(0.0, step.y), PARALLAX_WALL_MIP);
    let metres = 2.0 * step / max(vec2<f32>(length(grad_u), length(grad_v)), vec2<f32>(1e-6));
    let slope = length(vec2<f32>(east - west, north - south) * maps.parallax.x / metres);
    return smoothstep(PARALLAX_WALL_LOW, PARALLAX_WALL_HIGH, slope)
        * smoothstep(PARALLAX_WALL_DEEP, PARALLAX_WALL_DEEP + 0.02, area);
}

fn parallax_depth_level(uv: vec2<f32>, level: f32) -> f32 {
    let h = textureSampleLevel(height_texture, base_sampler, uv, level).r;
    return height_to_depth(h);
}

// The mip level of a texture of `dims` texels at the hit, blurred over
// PARALLAX_WALL_BLUR more mips. It is chosen from `parallax_uv`'s own level
// and not from the screen's derivatives, so a wall may read it in a branch
// that only some pixels of a 2x2 quad take.
fn parallax_wall_level(dims: vec2<u32>) -> f32 {
    let scale = log2(f32(max(dims.x, 1u)) / f32(max(textureDimensions(height_texture).x, 1u)));
    return max(parallax_mip + scale + view.mip_bias + PARALLAX_WALL_BLUR, 0.0);
}

// The colour of a wall hit: the texture blurred over PARALLAX_WALL_BLUR
// mips, so the rim's texels do not streak, and darker the deeper it lies.
fn parallax_wall_colour(colour: vec3<f32>, uv: vec2<f32>) -> vec3<f32> {
    let blurred = textureSampleLevel(base_texture, base_sampler, uv, parallax_wall_level(textureDimensions(base_texture))).rgb;
    let lit = mix(PARALLAX_WALL_TOP, PARALLAX_WALL_FLOOR, clamp(parallax_hit.z, 0.0, 1.0));
    return mix(colour, blurred * lit, parallax_wall);
}

// How much of the light from `light` reaches the point `parallax_uv` found,
// past the raised parts of the height map between it and the light: 1 in
// the open, darker where an edge stands over the ray, softer the farther
// the edge is.
fn parallax_shadow(light: vec3<f32>) -> f32 {
    return parallax_shadow_from(light, maps.parallax.y, PARALLAX_SHADOW_GRAZE_LOW, PARALLAX_SHADOW_GRAZE_HIGH, 0.0);
}

// `parallax_shadow` with its own strength, and the light's cosines to the
// surface between which the shadow fades in. A lamp just above a wall
// lights it at a slant, where its shadows are longest, so the lamps'
// shadows fade in at a lower slant than the main light's. The march's
// slant stops at PARALLAX_LAMP_RISE, so it never crosses the texture
// farther than a light at that slant would. Its darkness is figured at a
// slant of at least `soft_rise`.
// Whether any raised part of the height map can possibly shadow `parallax_hit`.
fn parallax_can_shadow() -> bool {
    if parallax_hit.w <= 0.001 || parallax_wall >= 0.999 {
        return false;
    }
@if(HAS_PACKED_HEIGHT) {
    let bias = PARALLAX_SHADOW_BIAS / maps.parallax.x;
    let layer = (parallax_hit.z + PARALLAX_RAISE) / PARALLAX_SHADOW_STEPS;
    let global_stop = parallax_hit.z - (maps.height_bounds.x + bias);
    if global_stop < layer {
        return false;
    }
    // Conservative omnidirectional local check from `height_aux_texture.b`
    // before scanning the fitted lights grid: skips flat plates on deep maps
    // (such as the Ebon Hawk hull) whose global max lies elsewhere.
    let per_metre = vec2<f32>(length(parallax_grad_u), length(parallax_grad_v));
    let aux_dims = vec2<f32>(textureDimensions(height_aux_texture));
    let max_shift_m = (maps.parallax.x * parallax_hit.w / PARALLAX_LAMP_RISE) * global_stop;
    let rad_aux = per_metre * aux_dims * max_shift_m;
    let mip_aux = ceil(log2(max(2.0 * max(rad_aux.x, rad_aux.y), 1.0)));
    let local_max_h = textureSampleLevel(height_aux_texture, base_sampler, parallax_hit.xy, mip_aux).b;
    let local_min_d = max(
        maps.height_bounds.x,
        height_to_depth(local_max_h),
    );
    if parallax_hit.z - (local_min_d + bias) < layer {
        return false;
    }
}
    return true;
}

fn parallax_shadow_from(light: vec3<f32>, power: f32, graze_low: f32, graze_high: f32, soft_rise: f32) -> f32 {
    let fade = parallax_hit.w;
    let ndotl = dot(parallax_normal, light);
    let strength = power * fade * (1.0 - parallax_wall)
        * smoothstep(graze_low, graze_high, ndotl);
    if strength <= 0.001 {
        return 1.0;
    }
    let rise = max(ndotl, PARALLAX_LAMP_RISE);
    let bias = PARALLAX_SHADOW_BIAS / maps.parallax.x;
    let near = PARALLAX_SHADOW_NEAR / maps.parallax.x;
    let reach = parallax_hit.z + PARALLAX_RAISE;
    let layer = reach / PARALLAX_SHADOW_STEPS;
    var stop_up = reach;
    let shift = (maps.parallax.x * fade / rise)
        * vec2<f32>(dot(parallax_grad_u, light), dot(parallax_grad_v, light));
@if(HAS_PACKED_HEIGHT) {
    let global_stop = parallax_hit.z - (maps.height_bounds.x + bias);
    if global_stop < layer {
        return 1.0;
    }
    stop_up = min(stop_up, global_stop);
    let aux_dims = vec2<f32>(textureDimensions(height_aux_texture));
    let half_span = shift * (0.5 * stop_up);
    let rad_aux = abs(half_span * aux_dims);
    let mip_aux = ceil(log2(max(2.0 * max(rad_aux.x, rad_aux.y), 1.0)));
    let local_max_h = textureSampleLevel(height_aux_texture, base_sampler, parallax_hit.xy + half_span, mip_aux).b;
    let local_min_d = max(
        maps.height_bounds.x,
        height_to_depth(local_max_h),
    );
    let local_stop = parallax_hit.z - (local_min_d + bias);
    if local_stop < layer {
        return 1.0;
    }
    stop_up = min(stop_up, local_stop);
}
    let shadow_mip = parallax_mip + log2(PARALLAX_SHADOW_WALL_BLUR) * parallax_wall;
    let soft = PARALLAX_SHADOW_SOFT * max(rise, soft_rise);
    let full = 1.0 / soft;
    var blocked = 0.0;
    for (var i = 1.0; i <= PARALLAX_SHADOW_STEPS; i = i + 1.0) {
        let up = layer * i;
        if up > stop_up {
            break;
        }
        let over = parallax_hit.z - up - parallax_depth_level(parallax_hit.xy + shift * up, shadow_mip);
        blocked = max(blocked, (over - bias) / max(up, near));
        if blocked >= full {
            return 1.0 - strength;
        }
    }
    let lit = 1.0 - clamp(blocked * soft, 0.0, 1.0);
    return mix(1.0, lit, strength);
}

// The lamps' shadows: the slant at which they start and are whole, and
// the least slant of their march (`parallax_shadow_from`). At most
// PARALLAX_LAMP_CAST of the lamps that give the most march; the others
// lose as much as those lose on average.
const PARALLAX_LAMP_GRAZE_LOW: f32 = 0.0;
const PARALLAX_LAMP_GRAZE_HIGH: f32 = 0.03;
const PARALLAX_LAMP_RISE: f32 = 0.12;
// A lamp's shadow darkens as a light at this slant's would, however low
// the lamp: the march's slant would make a slanting lamp's shadow faint.
const PARALLAX_LAMP_SOFT_RISE: f32 = 0.5;
const PARALLAX_LAMP_CAST: u32 = 4u;

// The share of the area's light fittings' direct light that reaches the
// point `parallax_uv` found past the height map's raised parts, from 0 to
// 1, in x; and in y 1 when any fitting reaches the point, else 0.
fn parallax_lamp_share(position: vec3<f32>, normal: vec3<f32>, room: u32) -> vec2<f32> {
@if(FITTED_LIGHTS) {
    let head = fitted[0];
    if head.x == 0u || parallax_hit.w <= 0.001 {
        return vec2<f32>(1.0, 0.0);
    }
    let frame = bitcast<vec4<f32>>(fitted[1]);
    let cell = floor((position.xz - frame.xy) * frame.z);
    if cell.x < 0.0 || cell.y < 0.0 || cell.x >= f32(head.x) || cell.y >= f32(head.y) {
        return vec2<f32>(1.0, 0.0);
    }
    let listed = fitted_word(FITTED_CELLS + u32(cell.y) * head.x + u32(cell.x));
    let count = listed & 0xfffu;
    let first = head.z + 2u * (listed >> 12u);
    var linked = vec4<u32>(0xffffffffu);
    if room < VIS_ROOMS {
        linked = fitted[2u + room];
    }
    var ways: array<vec3<f32>, 4>;
    var gives: array<f32, 4>;
    var sum = 0.0;
    for (var i = 0u; i < count; i++) {
        let place = bitcast<vec4<f32>>(fitted[first + 2u * i]);
        let away = place.xyz - position;
        if dot(away, away) >= place.w * place.w {
            continue;
        }
        let rest = fitted[first + 2u * i + 1u];
        let own = rest.w >> 24u;
        if own < VIS_ROOMS && (linked[own / 32u] & (1u << (own % 32u))) == 0u {
            continue;
        }
        let radius = bitcast<f32>(rest.y);
        if radius >= SUN_RADIUS {
            continue;
        }
        let way = unpack4x8snorm(rest.z);
        let half = place.w - radius;
        let to_light = away + way.xyz * clamp(-dot(away, way.xyz), -half, half);
        let square = dot(to_light, to_light);
        let edge = square / max(radius * radius, 1e-8);
        if edge >= 1.0 {
            continue;
        }
        let toward = to_light * inverseSqrt(max(square, 1e-8));
        let facing = max(0.0, dot(normal, toward));
        if facing <= 0.0 {
            continue;
        }
        var cone = 1.0;
        if way.w > 0.0 {
            let out = -dot(unpack4x8snorm(rest.w).xyz, toward);
            cone = 0.33 + 0.67 * smoothstep(way.w - 0.5, way.w + 0.1, out);
        }
        let window = 1.0 - edge * edge;
        let falloff = window * window / (1.0 + edge / (FIGHT_CORE * FIGHT_CORE));
        let colour = vec3<f32>(vec3<u32>(rest.x, rest.x >> 10u, rest.x >> 20u) & vec3<u32>(1023u));
        let weight = dot(colour, LUMA) * falloff * facing * cone;
        sum = sum + weight;
        var weakest = 0u;
        for (var k = 1u; k < PARALLAX_LAMP_CAST; k++) {
            if gives[k] < gives[weakest] {
                weakest = k;
            }
        }
        if weight > gives[weakest] {
            gives[weakest] = weight;
            ways[weakest] = toward;
        }
    }
    if sum <= 1e-4 {
        return vec2<f32>(1.0, 0.0);
    }
    var traced = 0.0;
    var kept = 0.0;
    for (var k = 0u; k < PARALLAX_LAMP_CAST; k++) {
        if gives[k] <= 0.0 {
            continue;
        }
        kept = kept + gives[k] * parallax_shadow_from(ways[k], maps.height_light.y, PARALLAX_LAMP_GRAZE_LOW, PARALLAX_LAMP_GRAZE_HIGH, PARALLAX_LAMP_SOFT_RISE);
        traced = traced + gives[k];
    }
    return vec2<f32>(saturate(kept / max(traced, 1e-6)), 1.0);
} @else {
    return vec2<f32>(1.0, 0.0);
}
}

// The occlusion's march: this many ways around the point, this many
// steps along each, out to `maps.height_light.z` metres.
const PARALLAX_AO_WAYS: u32 = 8u;
const PARALLAX_AO_STEPS: u32 = 4u;
// A rise lower than this share of the map's relief (`maps.glow.y`),
// and at least PARALLAX_AO_GRAIN_LEAST metres, closes nothing, so that the
// grain of a flat plate does not darken it.
const PARALLAX_AO_GRAIN: f32 = 0.2;
const PARALLAX_AO_GRAIN_LEAST: f32 = 0.001;
// The share of the reach the highlights' occlusion looks out to.
const PARALLAX_AO_NEAR: f32 = 0.25;

// How much of the sky above the point `parallax_uv` found the height map
// leaves open, from 0 to 1: 1 on an open plate, less at the foot of a
// raised edge, in a corner and at the floor of a recess. Along each way
// the steepest rise of the map within the reach closes part of the sky,
// and a rise counts less the farther it stands. In x over the whole reach,
// which darkens a recess's whole floor; in y over its nearest
// PARALLAX_AO_NEAR, which darkens only the foot of the edges and the
// corners, for the highlights and reflections.
fn parallax_occlusion() -> vec2<f32> {
    let fade = parallax_hit.w;
    let power = maps.height_light.x * fade;
    if power <= 0.001 {
        return vec2<f32>(1.0);
    }
@if(HAS_PACKED_HEIGHT) {
    let aux_mip = max(parallax_mip - maps.height_bounds.z, 0.0);
    let baked = textureSampleLevel(height_aux_texture, base_sampler, parallax_hit.xy, aux_mip).rg;
    return mix(vec2<f32>(1.0), baked, power);
} @else {
    let reach = maps.height_light.z;
    let depth = maps.parallax.x;
    // UVs per metre along u and v.
    let per_metre = vec2<f32>(length(parallax_grad_u), length(parallax_grad_v));
    let dims = vec2<f32>(textureDimensions(height_texture));
    let here = parallax_hit.z;
    let grain = max(maps.glow.y * PARALLAX_AO_GRAIN, PARALLAX_AO_GRAIN_LEAST);
    var open = 0.0;
    var open_near = 0.0;
    for (var w = 0u; w < PARALLAX_AO_WAYS; w++) {
        let angle = (f32(w) + 0.5) * (6.2831853 / f32(PARALLAX_AO_WAYS));
        let dir = vec2<f32>(cos(angle), sin(angle)) * per_metre;
        var closed = 0.0;
        var closed_near = 0.0;
        for (var k = 1u; k <= PARALLAX_AO_STEPS; k++) {
            let t = f32(k) / f32(PARALLAX_AO_STEPS);
            let dist = reach * t * t;
            let gap = reach * 2.0 * t / f32(PARALLAX_AO_STEPS);
            let texels = max(length(dir * dims) * gap, 1.0);
            let level = max(log2(texels) - 1.0, 0.0);
            let there = parallax_depth_level(parallax_hit.xy + dir * dist, level);
            let rise = (here - there) * depth - grain;
            if rise > 0.0 {
                let slope = rise / dist;
                let sine = slope * inverseSqrt(1.0 + slope * slope);
                closed = max(closed, sine * (1.0 - t * t * 0.5));
                if t * t <= PARALLAX_AO_NEAR {
                    closed_near = max(closed_near, sine);
                }
            }
        }
        open = open + (1.0 - closed);
        open_near = open_near + (1.0 - closed_near);
    }
    let sky = open / f32(PARALLAX_AO_WAYS);
    let sky_near = open_near / f32(PARALLAX_AO_WAYS);
    return mix(vec2<f32>(1.0), vec2<f32>(sky * sky * sky, sky_near * sky_near * sky_near), power);
}
}
}

fn compute_shading_normal(
    geom_n: vec3<f32>,
    uv: vec2<f32>,
    bump_texel: vec4<f32>,
    dp1: vec3<f32>,
    dp2: vec3<f32>,
    duv1: vec2<f32>,
    duv2: vec2<f32>,
) -> vec3<f32> {
    if (params.flags & (HAS_BUMPMAP | HAS_NORMAL_MAP)) == 0u {
        return geom_n;
    }
    // WGSL `dpdy` increases downward, so `(dp1 x dp2) . geom_n < 0` on front faces;
    // reverse both cross products so `tangent` and `bitangent` follow `+u` and `+v`.
    let dp2perp = cross(geom_n, dp2);
    let dp1perp = cross(dp1, geom_n);
    let tangent = dp2perp * duv1.x + dp1perp * duv2.x;
    let bitangent = dp2perp * duv1.y + dp1perp * duv2.y;
    let max_len2 = max(dot(tangent, tangent), dot(bitangent, bitangent));
    if max_len2 <= 1e-12 {
        return geom_n;
    }
    let inv_max = inverseSqrt(max_len2);
    var perturbed = geom_n;
    if (params.flags & HAS_NORMAL_MAP) != 0u {
        let tn = bump_texel.xyz * 2.0 - vec3<f32>(1.0);
        let xy = tn.xy * params.glow.y;
        let nz = max(tn.z, 0.05);
        perturbed = safe_normalize((tangent * xy.x + bitangent * xy.y) * inv_max + geom_n * nz, geom_n);
    } else {
        let dims = max(textureDimensions(bump_normal_texture, 0), vec2<u32>(1u));
        let tex_size = vec2<f32>(dims);
        let dx = duv1 * tex_size;
        let dy = duv2 * tex_size;
        let fp2 = max(dot(dx, dx), dot(dy, dy));
        if fp2 >= 12.25 {
            return geom_n;
        }
        let footprint = sqrt(fp2);
        let mip_fade = 1.0 - smoothstep(1.2, 3.5, footprint);
        if mip_fade <= 0.001 {
            return geom_n;
        }
        let step_uv = 1.0 / tex_size;
        let lod = max(0.0, 0.5 * log2(max(fp2, 1e-6)));
        let hx_p = textureSampleLevel(bump_normal_texture, base_sampler, uv + vec2<f32>(step_uv.x, 0.0), lod).r;
        let hx_n = textureSampleLevel(bump_normal_texture, base_sampler, uv - vec2<f32>(step_uv.x, 0.0), lod).r;
        let hy_p = textureSampleLevel(bump_normal_texture, base_sampler, uv + vec2<f32>(0.0, step_uv.y), lod).r;
        let hy_n = textureSampleLevel(bump_normal_texture, base_sampler, uv - vec2<f32>(0.0, step_uv.y), lod).r;
        let hu = clamp((hx_p - hx_n) * 0.5, -0.35, 0.35);
        let hv = clamp((hy_p - hy_n) * 0.5, -0.35, 0.35);
        let strength = params.glow.y * BUMP_STRENGTH * mip_fade;
        perturbed = safe_normalize(geom_n - strength * (hu * tangent + hv * bitangent) * inv_max, geom_n);
    }
    if dot(perturbed, geom_n) < 0.15 {
        return safe_normalize(mix(geom_n, perturbed, 0.5), geom_n);
    }
    return perturbed;
}

// At most this many fitted lights cast shadows at one fragment: the ones
// that give it the most.
const FITTED_CAST: u32 = 4u;
// At `Shadows = Low`, trace at most two fitted lights per fragment while keeping
// the real capsule occlusion loops.
const FITTED_CAST_LOW: u32 = 2u;
// A fitted light's source is this wide across its half (metres).
const FITTED_SOURCE: f32 = 0.16;
// The traced lights' shadows count for at most this many times their own
// light, in the place of the lights not traced.
const FITTED_REST: f32 = 2.0;
// Under a shadow a baked room keeps this share of its light: the light
// bounced about the room, which no character blocks.
const FITTED_BOUNCE: f32 = 0.3;
// Under a fitted light, and under the room's light in the fitted lights'
// trials, a placeable's source is at least this wide across its half
// (radians). Its shadow is then soft away from its foot. A cart's
// shadow lay on the floor as a black block with a sharp edge, and the
// owner said of it on 18 November 2026: "this has a square shadow".
const FITTED_BOX_SOURCE: f32 = 0.25;

@if(RAY_QUERIES) {
// Whether a candidate ray hit against `scene_rays` stops a fitted light's
// ray from reaching `position`. When `block_rooms` is true (hybrid characters
// and dynamic objects), walls/rooms and other closed doors also block rays.
fn ray_blocks_fitted(number: u32, position: vec3<f32>, direction: vec3<f32>, distance: f32, near: Near, block_rooms: bool) -> f32 {
    if (number & RAY_ROOM) != 0u {
        return select(0.0, 1.0, block_rooms);
    }
    let model = number & RAY_MODEL;
    if (number & RAY_PROP) == 0u {
        let slot = (number >> 10u) & 63u;
        var casters = near.at;
        for (var k = 0u; k < near_count(near); k++) {
            if casters[k] != slot {
                continue;
            }
            let caster = caster_at(slot);
            let gap = max(length(caster.sphere.xyz - position) - caster.sphere.w, 0.0);
            let reach = caster_reach(caster);
            return 1.0 - smoothstep(reach - SHADOW_EASE, reach, gap);
        }
        return 0.0;
    }
    if near.owner != NO_OWNER && model == (near.owner & RAY_MODEL) {
        return 0.0;
    }
    if (number & RAY_DOOR) != 0u {
        return select(0.0, 1.0, block_rooms);
    }
    var placeables = near.box_at;
    for (var k = 0u; k < near_box_count(near); k++) {
        let near_box = near_box_at(placeables[k]);
        if (near_box.z & RAY_MODEL) != model {
            continue;
        }
        let b = box_at(near_box.x);
        if (b.tiles.z & BOX_CASTS) == 0u || inside_box(position, b)
            || box_distance(position + direction * distance, b) <= 0.0 {
            continue;
        }
        let gap = max(length(b.centre.xyz - position) - b.centre.w, 0.0);
        return 1.0 - smoothstep(BOX_REACH - 1.0, BOX_REACH, gap);
    }
    return 0.0;
}
}

@if(FITTED_LIGHTS) {
// How much of a fitted light along `direction`, `distance` away and `source`
// radians across its half, reaches `position` past the characters, placeables,
// and (when `block_rooms`) room walls/doors via `scene_rays`.
fn fitted_visibility(position: vec3<f32>, surface_normal: vec3<f32>, direction: vec3<f32>, distance: f32, source: f32, near: Near, block_rooms: bool) -> f32 {
@if(RAY_QUERIES) {
    // Declared here, not in the loop: naga's Metal output fails on a ray
    // query declared in a nested block.
    var query: ray_query;
    if shadows.rays != 0u {
        let tan_s = tan(source);
        let cone_hits = near_cone_hits(position, direction, distance, tan_s, near, 0u);
        if !block_rooms && cone_hits == 0u {
            return 1.0;
        }
        let noise = ray_noise();
        let side = normalize(select(vec3<f32>(1.0, 0.0, 0.0), vec3<f32>(0.0, 1.0, 0.0), abs(direction.x) > 0.9));
        let across = normalize(cross(direction, side));
        let up = cross(across, direction);
        let origin = select(position, position + surface_normal * 0.04, block_rooms);
        let trimmed = select(distance, max(distance - 0.25, 0.0), block_rooms);
        if block_rooms && trimmed * 1.05 <= RAY_START {
            return 1.0;
        }
        let room_doors_only = block_rooms && cone_hits == 0u;
        let opaque_room_doors = room_doors_only && near.owner == NO_OWNER;
        let mask = select(0u, RAY_CHARS, (cone_hits & 1u) != 0u)
            | select(0u, RAY_PROPS, (cone_hits & 2u) != 0u)
            | select(0u, RAY_ROOM_DOORS, block_rooms);
        var vis_sum = 0.0;
        for (var s = 0u; s < 2u; s++) {
            let r = select(vec2<f32>(noise.x, noise.y), vec2<f32>(1.0 - noise.x, fract(noise.y + 0.5)), s == 1u);
            let turn = 6.2831853 * r.y;
            let offset = (across * cos(turn) + up * sin(turn)) * (sqrt(r.x) * tan_s);
            let way = direction + offset;
            let length_of_way = max(length(way), 1e-6);
            let toward = way / length_of_way;
            let reach = min(trimmed * length_of_way, RAY_REACH);
            if block_rooms && reach <= RAY_START {
                vis_sum = vis_sum + 1.0;
                continue;
            }
            if opaque_room_doors {
                rayQueryInitialize(&query, scene_rays, RayDesc(RAY_FLAG_FORCE_OPAQUE | RAY_FLAG_TERMINATE_ON_FIRST_HIT, RAY_ROOM_DOORS, RAY_START, reach, origin, toward));
                _ = rayQueryProceed(&query);
                let hit = rayQueryGetCommittedIntersection(&query);
                vis_sum = vis_sum + select(1.0, 0.0, hit.kind != RAY_QUERY_INTERSECTION_NONE);
                continue;
            }
            var soft_block = 0.0;
            rayQueryInitialize(&query, scene_rays, RayDesc(RAY_FLAG_FORCE_NO_OPAQUE | RAY_FLAG_TERMINATE_ON_FIRST_HIT, mask, RAY_START, reach, origin, toward));
            while rayQueryProceed(&query) {
                let hit = rayQueryGetCandidateIntersection(&query);
                let block = ray_blocks_fitted(ray_number(hit.instance_custom_data, hit.geometry_index), position, direction, distance, near, block_rooms);
                if block >= 0.99 {
                    soft_block = 1.0;
                    rayQueryConfirmIntersection(&query);
                } else {
                    soft_block = max(soft_block, block);
                }
            }
            let hit = rayQueryGetCommittedIntersection(&query);
            vis_sum = vis_sum + select(1.0 - soft_block, 0.0, hit.kind != RAY_QUERY_INTERSECTION_NONE);
        }
        return vis_sum * 0.5;
    }
}
    let cos_s = cos(source);
    let sin_s = sin(source);
    var casters = near.at;
    var kept = 1.0;
    for (var k = 0u; k < near_count(near); k++) {
        let caster = caster_at(casters[k]);
        let centre = caster.sphere.xyz - position;
        let ahead = dot(centre, direction);
        let perp = centre - direction * clamp(ahead, 0.0, distance);
        let r_cone = caster.sphere.w + max(ahead, 0.0) * source;
        if ahead <= -caster.sphere.w || dot(perp, perp) > r_cone * r_cone {
            continue;
        }
        var lit = 1.0;
        let first = caster.lights.y;
        let end = capsules_end(first, caster.lights.z);
        for (var j = first; j < end; j++) {
            lit *= 1.0 - capsule_occlusion(position, direction, distance, source, cos_s, sin_s, capsule_at(j));
            if lit <= 0.002 {
                break;
            }
        }
        if lit < 0.999 {
            let gap = max(length(centre) - caster.sphere.w, 0.0);
            let reach = caster_reach(caster);
            let ease = 1.0 - smoothstep(reach - SHADOW_EASE, reach, gap);
            kept *= 1.0 - (1.0 - lit) * ease;
            if kept <= 0.002 {
                return 0.0;
            }
        }
    }
    var placeables = near.box_at;
    for (var k = 0u; k < near_box_count(near); k++) {
        let b = box_at(near_box_at(placeables[k]).x);
        if (b.tiles.z & BOX_CASTS) == 0u {
            continue;
        }
        let centre = b.centre.xyz - position;
        let ahead = dot(centre, direction);
        let perp = centre - direction * clamp(ahead, 0.0, distance);
        let r_cone = b.centre.w + max(ahead, 0.0) * source;
        if ahead <= -b.centre.w || dot(perp, perp) > r_cone * r_cone {
            continue;
        }
        // A box does not shadow a light inside it (`cone_visibility`).
        if inside_box(position, b) || box_distance(position + direction * distance, b) <= 0.0 {
            continue;
        }
        let gap = max(length(centre) - b.centre.w, 0.0);
        let ease = 1.0 - smoothstep(BOX_REACH - 1.0, BOX_REACH, gap);
        kept *= 1.0 - box_occlusion(position, direction, distance, max(source, FITTED_BOX_SOURCE), b) * ease;
        if kept <= 0.002 {
            return 0.0;
        }
    }
    return kept;
}

// What the area's light fittings give the surface at `position` of room
// `room`. When `block_rooms` is true on HW RT, room walls & doors also shadow
// fitted lights (`RAY_WALLS`).
fn fitted_lights(
    position: vec3<f32>,
    normal: vec3<f32>,
    spec_normal: vec3<f32>,
    surface_normal: vec3<f32>,
    has_normal: bool,
    room: u32,
    near: Near,
    shadow_sunlit: f32,
    spec_sunlit: f32,
    wrap: f32,
    block_rooms: bool,
    do_spec: bool,
    scale_spec_by_vis: bool,
    view_dir: vec3<f32>,
    roughness: f32,
    f0: vec3<f32>,
) -> Fitted {
    let none = Fitted(vec3<f32>(0.0), vec3<f32>(0.0), vec3<f32>(0.0));
    let head = fitted[0];
    if head.x == 0u {
        return none;
    }
    let frame = bitcast<vec4<f32>>(fitted[1]);
    let cell = floor((position.xz - frame.xy) * frame.z);
    if cell.x < 0.0 || cell.y < 0.0 || cell.x >= f32(head.x) || cell.y >= f32(head.y) {
        return none;
    }
    let listed = fitted_word(FITTED_CELLS + u32(cell.y) * head.x + u32(cell.x));
    let count = listed & 0xfffu;
    if count == 0u {
        return none;
    }
    var trace_rooms = false;
@if(RAY_QUERIES) {
    trace_rooms = block_rooms && shadows.rays != 0u;
}
    let casts = near.count != 0u || near.boxes != 0u || trace_rooms;
    let cast_limit = select(FITTED_CAST, FITTED_CAST_LOW, shadows.low != 0u);
    // The lights that give the most: the way to each with how far it is,
    // and what it gives with how much that weighs.
    var ways: array<vec4<f32>, 4>;
    var gives: array<vec4<f32>, 4>;
    let first = head.z + 2u * (listed >> 12u);
    // The rooms whose lights reach this one. A mesh in no room takes all.
    var linked = vec4<u32>(0xffffffffu);
    if room < VIS_ROOMS {
        linked = fitted[2u + room];
    }
    var sum = vec3<f32>(0.0);
    var spec_sum = vec3<f32>(0.0);
    for (var i = 0u; i < count; i++) {
        let place = bitcast<vec4<f32>>(fitted[first + 2u * i]);
        let away = place.xyz - position;
        if dot(away, away) >= place.w * place.w {
            continue;
        }
        let rest = fitted[first + 2u * i + 1u];
        let own = rest.w >> 24u;
        if own < VIS_ROOMS && (linked[own / 32u] & (1u << (own % 32u))) == 0u {
            continue;
        }
        let radius = bitcast<f32>(rest.y);
        // The light's nearest point: on a strip, the nearest of its line.
        let way = unpack4x8snorm(rest.z);
        let half = place.w - radius;
        let to_light = away + way.xyz * clamp(-dot(away, way.xyz), -half, half);
        let square = dot(to_light, to_light);
        let edge = square / max(radius * radius, 1e-8);
        if edge >= 1.0 {
            continue;
        }
        let toward = to_light * inverseSqrt(max(square, 1e-8));
        var facing = 1.0;
        if has_normal {
            facing = wrap + (1.0 - wrap) * max(0.0, dot(normal, toward));
        }
        // A fitting's light shines mostly out of its fitting. What is
        // beside or behind it keeps a third, so the panel a lamp sits in
        // does not go black.
        var cone = 1.0;
        if way.w > 0.0 {
            let out = -dot(unpack4x8snorm(rest.w).xyz, toward);
            cone = 0.33 + 0.67 * smoothstep(way.w - 0.5, way.w + 0.1, out);
        }
        // `fight_falloff`, from the squares.
        let window = 1.0 - edge * edge;
        let falloff = window * window / (1.0 + edge / (FIGHT_CORE * FIGHT_CORE));
        let colour = vec3<f32>(vec3<u32>(rest.x, rest.x >> 10u, rest.x >> 20u) & vec3<u32>(1023u));
        let sun_mask = select(1.0, shadow_sunlit, radius >= SUN_RADIUS);
        let given = colour * (falloff * facing * cone * sun_mask);
        sum = sum + given;
        if do_spec && has_normal {
            let spec_sun_mask = select(1.0, spec_sunlit, radius >= SUN_RADIUS);
            spec_sum = spec_sum + colour * (falloff * cone * spec_sun_mask) * ggx_spec(spec_normal, view_dir, toward, roughness, f0);
        }
        if casts {
            // It takes the place of the weakest of the lights kept.
            var weakest = 0u;
            for (var k = 1u; k < cast_limit; k++) {
                if gives[k].w < gives[weakest].w {
                    weakest = k;
                }
            }
            let weight = dot(given, LUMA);
            if weight > gives[weakest].w {
                gives[weakest] = vec4<f32>(given, weight);
                ways[weakest] = vec4<f32>(toward, sqrt(square));
            }
        }
    }
    var lit = sum;
    if casts {
        var taken = vec3<f32>(0.0);
        var traced = 0.0;
        for (var k = 0u; k < cast_limit; k++) {
            if gives[k].w <= 0.0 {
                continue;
            }
            let source = max(atan(FITTED_SOURCE / max(ways[k].w, 1e-3)), LEAST_SOURCE);
            let kept = fitted_visibility(position, surface_normal, ways[k].xyz, ways[k].w, source, near, block_rooms);
            taken = taken + gives[k].xyz * (1.0 - kept);
            traced = traced + gives[k].w;
        }
        // The lights not traced lose part of what the traced ones lose, so
        // a room of many lamps still shows a shadow.
        let more = min(FITTED_REST, dot(sum, LUMA) / max(traced, 1e-4));
        lit = sum - taken * more;
    }
    let scale = FITTED_COLOUR_MOST / 1023.0;
    let vis_ratio = select(1.0, saturate(dot(lit, LUMA) / max(dot(sum, LUMA), 1e-4)), casts && scale_spec_by_vis);
    return Fitted(max(lit, vec3<f32>(0.0)) * scale, sum * scale, max(spec_sum, vec3<f32>(0.0)) * (scale * vis_ratio));
}
}

// The room a mesh instance is part of. The mesh's `MeshTag` is the room's
// index plus 1 (`scene::room_tag`). A mesh with no tag is in no room, and
// every fight's light reaches it.
fn mesh_room(instance_index: u32) -> u32 {
    let tag = get_tag(instance_index) & ~NEAR_CUT_TAG;
    return select(VIS_ROOMS, tag - 1u, tag != 0u && (tag & OWNER_TAG) == 0u);
}

// Whether a fight's light reaches the surfaces of room `room`. It reaches
// only the rooms linked with its own (`GpuLight::unseen`), so it stops at
// a wall.
fn reaches_room(light: GpuLight, room: u32) -> bool {
    if room >= VIS_ROOMS {
        return true;
    }
    return (light.unseen[room / 32u] & (1u << (room % 32u))) == 0u;
}

// Whether a fight's light reaches a room's surfaces in room `room`. Under
// Ultra each surface traces a ray toward the light, and the walls stop it
// there (`ray_visibility`). Step 1's rooms linked by VIS are then not used.
// Every other setting keeps them (`reaches_room`).
fn fight_reaches(light: GpuLight, room: u32) -> bool {
@if(RAY_QUERIES) {
    if shadows.rays != 0u {
        return true;
    }
}
    return reaches_room(light, room);
}

// At most this many combat lights trace shadows at a single pixel. Any weaker
// combat lights beyond the brightest six still contribute unshadowed so
// heavy firefights keep a bounded shadow-ray budget.
const MAX_COMBAT_SHADOW_LIGHTS: u32 = 6u;

// Fused diffuse and specular combat lighting evaluated with one visibility
// query per light.
struct CombatResult {
    lit: vec3<f32>,
    spec: vec3<f32>,
}

// Selects up to `MAX_COMBAT_SHADOW_LIGHTS` highest-contribution combat lights
// from `mask` at `position`. When `mask` already has at most six bits set, it
// returns `mask` directly with no extra pass.
fn combat_shadow_mask(
    mask: u32,
    position: vec3<f32>,
    room: u32,
    is_room: bool,
    static_only: bool,
) -> u32 {
    if countOneBits(mask) <= MAX_COMBAT_SHADOW_LIGHTS {
        return mask;
    }
    var top_idx = array<u32, 6>(0u, 0u, 0u, 0u, 0u, 0u);
    var top_score = array<f32, 6>(0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    var count = 0u;
    var rem = mask;
    while rem != 0u {
        let i = countTrailingZeros(rem);
        rem = rem & (rem - 1u);
        let light = light_at(i);
        if is_room && !fight_reaches(light, room) {
            continue;
        }
        if static_only && light.kind.y != LIGHT_DYNAMIC_TYPE_ALL {
            continue;
        }
        let radius = light.position_radius.w;
        let to_light = fight_point(light, position) - position;
        let dist2 = dot(to_light, to_light);
        if dist2 >= radius * radius {
            continue;
        }
        let score = max3(light.color_multiplier.rgb) * light.color_multiplier.w * fight_falloff(sqrt(dist2), radius);
        if score <= FAINT {
            continue;
        }
        if count < MAX_COMBAT_SHADOW_LIGHTS {
            top_idx[count] = i;
            top_score[count] = score;
            count = count + 1u;
        } else {
            var min_k = 0u;
            var min_s = top_score[0];
            for (var k = 1u; k < MAX_COMBAT_SHADOW_LIGHTS; k++) {
                if top_score[k] < min_s {
                    min_s = top_score[k];
                    min_k = k;
                }
            }
            if score > min_s {
                top_idx[min_k] = i;
                top_score[min_k] = score;
            }
        }
    }
    var chosen = 0u;
    for (var k = 0u; k < count; k++) {
        chosen = chosen | (1u << top_idx[k]);
    }
    return chosen;
}

// Evaluates combat diffuse and specular highlights together in one pass over
// the active combat lights, sharing one shadow visibility query per light and
// lifting shadow rays along `geom_normal`.
fn combat_lights_fused(
    position: vec3<f32>,
    diff_normal: vec3<f32>,
    geom_normal: vec3<f32>,
    shade_normal: vec3<f32>,
    has_normal: bool,
    view_dir: vec3<f32>,
    pbr_on: bool,
    roughness: f32,
    f0: vec3<f32>,
    legacy_shiny: f32,
    want_spec: bool,
    room: u32,
    is_room: bool,
    static_only: bool,
    near: Near,
    frag_xy: vec2<f32>,
) -> CombatResult {
    var mask = 0u;
@if(TILED_LIGHTS) {
    mask = tile_combat_mask(frag_xy);
} @else {
    let cc = combat_light_count();
    for (var i = 0u; i < cc; i++) {
        if light_at(i).kind.z == LIGHT_COMBAT {
            mask = mask | (1u << i);
        }
    }
}
    if mask == 0u {
        return CombatResult(vec3<f32>(0.0), vec3<f32>(0.0));
    }
    let surface_normal = select(vec3<f32>(0.0), geom_normal, has_normal);
    let spec_n = select(geom_normal, shade_normal, pbr_on);
    let mirrored = select(vec3<f32>(0.0, 1.0, 0.0), reflect(-view_dir, spec_n), want_spec);
    let shadow_mask = combat_shadow_mask(mask, position, room, is_room, static_only);
    var lit_sum = vec3<f32>(0.0);
    var spec_sum = vec3<f32>(0.0);
    while mask != 0u {
        let i = countTrailingZeros(mask);
        mask = mask & (mask - 1u);
        let light = light_at(i);
        if is_room && !fight_reaches(light, room) {
            continue;
        }
        if static_only && light.kind.y != LIGHT_DYNAMIC_TYPE_ALL {
            continue;
        }
        let lit_raw = fight_light(light, position, diff_normal, has_normal);
        let has_diff = max3(lit_raw) > FAINT;
        var spec_add = vec3<f32>(0.0);
        var has_spec = false;
        if want_spec {
            let radius = light.position_radius.w;
            let to_hl = highlight_point(light, position, mirrored) - position;
            let dist2 = dot(to_hl, to_hl);
            if dist2 < radius * radius {
                if pbr_on {
                    if dot(shade_normal, to_hl) > 0.0 {
                        let inv_d = inverseSqrt(max(dist2, 1e-8));
                        let dist = dist2 * inv_d;
                        let spec = ggx_spec(shade_normal, view_dir, to_hl * inv_d, roughness, f0);
                        let strength = light.color_multiplier.w * fight_falloff(dist, radius);
                        if max3(spec) * strength > FAINT {
                            spec_add = decode(light.color_multiplier.rgb) * spec * (strength * 2.2);
                            has_spec = true;
                        }
                    }
                } else {
                    let dist = sqrt(dist2);
                    let halfway = safe_normalize(to_hl / max(dist, 1e-4) + view_dir, geom_normal);
                    let shine = pow(max(dot(geom_normal, halfway), 0.0), HIGHLIGHT_POWER);
                    let strength = light.color_multiplier.w * fight_falloff(dist, radius) * shine;
                    if strength > FAINT {
                        spec_add = decode(light.color_multiplier.rgb) * (strength * HIGHLIGHT_GAIN * legacy_shiny);
                        has_spec = true;
                    }
                }
            }
        }
        if !has_diff && !has_spec {
            continue;
        }
        var vis = 1.0;
@if(!TRANSPARENT_SURFACE) {
        if (shadow_mask & (1u << i)) != 0u {
            vis = light_visibility(i, light, position, surface_normal, near);
        }
}
        if has_diff {
            let colour = select(
                select(params.diffuse.rgb, params.ambient.rgb, light.kind.x != 0u),
                vec3<f32>(1.0),
                is_room,
            );
            lit_sum = lit_sum + lit_raw * colour * vis;
        }
        if has_spec {
            spec_sum = spec_sum + spec_add * vis;
        }
    }
    return CombatResult(lit_sum, spec_sum);
}

// What a fight's lights add to the surface at `position` of room `room`,
// past the shadows of the characters `near` it. Under Ultra the walls,
// pillars and closed doors stop them too.
fn combat_lights(position: vec3<f32>, raw_normal: vec3<f32>, room: u32, near: Near, frag_xy: vec2<f32>) -> vec3<f32> {
@if(TILED_LIGHTS) {
    var mask = tile_combat_mask(frag_xy);
    if mask == 0u {
        return vec3<f32>(0.0);
    }
    let has_normal = dot(raw_normal, raw_normal) > 1e-8;
    let normal = normalize(select(vec3<f32>(0.0, 0.0, 1.0), raw_normal, has_normal));
    let surface_normal = select(vec3<f32>(0.0), normal, has_normal);
    var sum = vec3<f32>(0.0);
    while mask != 0u {
        let i = countTrailingZeros(mask);
        mask = mask & (mask - 1u);
        let light = light_at(i);
        if !fight_reaches(light, room) {
            continue;
        }
        let lit = fight_light(light, position, normal, has_normal);
        if max3(lit) > FAINT {
            sum = sum + lit * light_visibility(i, light, position, surface_normal, near);
        }
    }
    return sum;
} @else {
    let cc = combat_light_count();
    if cc == 0u {
        return vec3<f32>(0.0);
    }
    let has_normal = dot(raw_normal, raw_normal) > 1e-8;
    let normal = normalize(select(vec3<f32>(0.0, 0.0, 1.0), raw_normal, has_normal));
    let surface_normal = select(vec3<f32>(0.0), normal, has_normal);
    var sum = vec3<f32>(0.0);
    for (var i = 0u; i < cc; i++) {
        let light = light_at(i);
        if light.kind.z != LIGHT_COMBAT || !fight_reaches(light, room) {
            continue;
        }
        // A light too faint here to show is not traced.
        let lit = fight_light(light, position, normal, has_normal);
        if max3(lit) > FAINT {
            sum = sum + lit * light_visibility(i, light, position, surface_normal, near);
        }
    }
    return sum;
}
}

// The point of a fight's light that a shiny surface at `position` mirrors
// toward the eye. `mirrored` is the eye's line of sight mirrored about the
// surface. A bolt lights from a line, and the point is where that line
// passes nearest the mirrored line of sight. So a bolt's highlight is a
// streak along the way it flies. Any other light is a point.
fn highlight_point(light: GpuLight, position: vec3<f32>, mirrored: vec3<f32>) -> vec3<f32> {
    let at = light.position_radius.xyz;
    let half = light.way.w;
    if half <= 0.0 {
        return at;
    }
    let way = light.way.xyz;
    let to_middle = at - position;
    let together = dot(mirrored, way);
    let apart = 1.0 - together * together;
    var along = 0.0;
    if apart > 1e-4 {
        along = (together * dot(mirrored, to_middle) - dot(way, to_middle)) / apart;
    }
    return at + way * clamp(along, -half, half);
}

// GGX microfacet highlights a fight's lights leave on a surface at `position`
// using `shade_normal` and `geom_normal` for shadow ray lifting.
fn fight_highlights_pbr(
    position: vec3<f32>,
    shade_normal: vec3<f32>,
    geom_normal: vec3<f32>,
    view_dir: vec3<f32>,
    roughness: f32,
    f0: vec3<f32>,
    room: u32,
    near: Near,
    frag_xy: vec2<f32>,
) -> vec3<f32> {
@if(TILED_LIGHTS) {
    var mask = tile_combat_mask(frag_xy);
    if mask == 0u {
        return vec3<f32>(0.0);
    }
    let mirrored = reflect(-view_dir, shade_normal);
    var sum = vec3<f32>(0.0);
    while mask != 0u {
        let i = countTrailingZeros(mask);
        mask = mask & (mask - 1u);
        let light = light_at(i);
        if !fight_reaches(light, room) {
            continue;
        }
        let radius = light.position_radius.w;
        let to_light = highlight_point(light, position, mirrored) - position;
        let dist2 = dot(to_light, to_light);
        if dist2 >= radius * radius || dot(shade_normal, to_light) <= 0.0 {
            continue;
        }
        let inv_d = inverseSqrt(max(dist2, 1e-8));
        let distance = dist2 * inv_d;
        let spec = ggx_spec(shade_normal, view_dir, to_light * inv_d, roughness, f0);
        let strength = light.color_multiplier.w * fight_falloff(distance, radius);
        if max3(spec) * strength > FAINT {
            sum = sum + decode(light.color_multiplier.rgb) * spec * (strength * light_visibility(i, light, position, geom_normal, near));
        }
    }
    return sum * 2.2;
} @else {
    let cc = combat_light_count();
    if cc == 0u {
        return vec3<f32>(0.0);
    }
    let mirrored = reflect(-view_dir, shade_normal);
    var sum = vec3<f32>(0.0);
    for (var i = 0u; i < cc; i++) {
        let light = light_at(i);
        if light.kind.z != LIGHT_COMBAT || !fight_reaches(light, room) {
            continue;
        }
        let radius = light.position_radius.w;
        let to_light = highlight_point(light, position, mirrored) - position;
        let dist2 = dot(to_light, to_light);
        if dist2 >= radius * radius || dot(shade_normal, to_light) <= 0.0 {
            continue;
        }
        let inv_d = inverseSqrt(max(dist2, 1e-8));
        let distance = dist2 * inv_d;
        let spec = ggx_spec(shade_normal, view_dir, to_light * inv_d, roughness, f0);
        let strength = light.color_multiplier.w * fight_falloff(distance, radius);
        if max3(spec) * strength > FAINT {
            sum = sum + decode(light.color_multiplier.rgb) * spec * (strength * light_visibility(i, light, position, geom_normal, near));
        }
    }
    return sum * 2.2;
}
}

// The highlights a fight's lights leave on a shiny surface at `position`
// of room `room`, as linear light. A surface without normals has none.
fn fight_highlights(position: vec3<f32>, raw_normal: vec3<f32>, room: u32, near: Near, frag_xy: vec2<f32>) -> vec3<f32> {
@if(TILED_LIGHTS) {
    var mask = tile_combat_mask(frag_xy);
    if mask == 0u || dot(raw_normal, raw_normal) <= 1e-8 {
        return vec3<f32>(0.0);
    }
    let normal = normalize(raw_normal);
    let to_eye = safe_normalize(view.world_position - position, vec3<f32>(0.0, 0.0, 1.0));
    let mirrored = reflect(-to_eye, normal);
    var sum = vec3<f32>(0.0);
    while mask != 0u {
        let i = countTrailingZeros(mask);
        mask = mask & (mask - 1u);
        let light = light_at(i);
        if !fight_reaches(light, room) {
            continue;
        }
        let radius = light.position_radius.w;
        let to_light = highlight_point(light, position, mirrored) - position;
        let distance = length(to_light);
        if distance >= radius {
            continue;
        }
        let halfway = safe_normalize(to_light / max(distance, 1e-4) + to_eye, normal);
        let shine = pow(max(dot(normal, halfway), 0.0), HIGHLIGHT_POWER);
        let strength = light.color_multiplier.w * fight_falloff(distance, radius) * shine;
        if strength > FAINT {
            sum = sum + decode(light.color_multiplier.rgb) * (strength * light_visibility(i, light, position, normal, near));
        }
    }
    return sum * HIGHLIGHT_GAIN;
} @else {
    let cc = combat_light_count();
    if cc == 0u || dot(raw_normal, raw_normal) <= 1e-8 {
        return vec3<f32>(0.0);
    }
    let normal = normalize(raw_normal);
    let to_eye = safe_normalize(view.world_position - position, vec3<f32>(0.0, 0.0, 1.0));
    let mirrored = reflect(-to_eye, normal);
    var sum = vec3<f32>(0.0);
    for (var i = 0u; i < cc; i++) {
        let light = light_at(i);
        if light.kind.z != LIGHT_COMBAT || !fight_reaches(light, room) {
            continue;
        }
        let radius = light.position_radius.w;
        let to_light = highlight_point(light, position, mirrored) - position;
        let distance = length(to_light);
        if distance >= radius {
            continue;
        }
        let halfway = safe_normalize(to_light / max(distance, 1e-4) + to_eye, normal);
        let shine = pow(max(dot(normal, halfway), 0.0), HIGHLIGHT_POWER);
        let strength = light.color_multiplier.w * fight_falloff(distance, radius) * shine;
        if strength > FAINT {
            sum = sum + decode(light.color_multiplier.rgb) * (strength * light_visibility(i, light, position, normal, near));
        }
    }
    return sum * HIGHLIGHT_GAIN;
}
}

// The light `lighting` with a fight's light `added` on it. The fight's
// light fills what is left below full through a soft shoulder. Each
// channel becomes 1 − (1 − l)·e^(−a/(1 − l)). The middle of a pool keeps
// rising toward full and never goes flat, as it did under a clamp.
fn add_fight_light(lighting: vec3<f32>, added: vec3<f32>) -> vec3<f32> {
    let room = max(vec3<f32>(1.0) - lighting, vec3<f32>(1e-4));
    return vec3<f32>(1.0) - room * exp(-max(added, vec3<f32>(0.0)) / room);
}

// Water's colour and alpha (`WATER`): the env map reflected about the
// surface as the bump map's heights turn it, at full light. The bump's
// slopes are taken along the directions in which the texture's U and V grow
// on the surface.
fn water_shine(in: VertexOutput, uv: vec2<f32>) -> vec4<f32> {
    let step = 1.0 / vec2<f32>(textureDimensions(base_texture, 0));
    let height = textureSampleLevel(base_texture, base_sampler, uv, 0.0).r;
    let along_u = textureSampleLevel(base_texture, base_sampler, uv + vec2<f32>(step.x, 0.0), 0.0).r - height;
    let along_v = textureSampleLevel(base_texture, base_sampler, uv + vec2<f32>(0.0, step.y), 0.0).r - height;
    let normal = normalize(in.world_normal);
    let dp1 = dpdx(in.world_position.xyz);
    let dp2 = dpdy(in.world_position.xyz);
    let duv1 = dpdx(uv);
    let duv2 = dpdy(uv);
    let dp2perp = cross(dp2, normal);
    let dp1perp = cross(normal, dp1);
    let tangent = dp2perp * duv1.x + dp1perp * duv2.x;
    let bitangent = dp2perp * duv1.y + dp1perp * duv2.y;
    let scale = inverseSqrt(max(max(dot(tangent, tangent), dot(bitangent, bitangent)), 1e-20));
    let bumped = normalize(normal - WATER_BUMP * (along_u * tangent + along_v * bitangent) * scale);
    let incident = normalize(in.world_position.xyz - view.world_position);
    let mirrored = reflect(incident, bumped);
    // Bevy's world (y up) back to the game's (z up), as the env map below.
    let lookup = vec3<f32>(mirrored.x, -mirrored.z, mirrored.y);
    return textureSampleLevel(envmap_texture, envmap_sampler, lookup, 0.0);
}

// Interleaved gradient noise for temporally jittered screen-space raymarching.
fn ign_noise(pixel_xy: vec2<f32>, phase: f32) -> f32 {
    let shifted = pixel_xy + vec2<f32>(phase * 5.588238, phase * 5.588238);
    return fract(52.9829189 * fract(dot(shifted, vec2<f32>(0.06711056, 0.00583715))));
}

// Fast 6-step temporally jittered screen-space contact shadow raymarch using
// linear clip-space stepping (single matmul outside the loop).
fn screen_contact_shadow(
    world_pos: vec3<f32>,
    surf_normal: vec3<f32>,
    light_dir: vec3<f32>,
    pixel_xy: vec2<f32>,
) -> f32 {
@if(DEPTH_PREPASS) {
    let cam_vec = view.world_position - world_pos;
    let cam_dist_sq = dot(cam_vec, cam_vec);
    if cam_dist_sq > 484.0 || dot(surf_normal, light_dir) <= 0.05 {
        return 1.0;
    }
    let cam_dist = sqrt(cam_dist_sq);
    let dist_fade = 1.0 - smoothstep(12.0, 22.0, cam_dist);
    let origin = world_pos + surf_normal * (0.015 + cam_dist * 0.0012);
    let max_len = clamp(0.32 + cam_dist * 0.012, 0.32, 0.65);
@if(SS_OPT) {
    // The march takes 6 steps up to about 12 metres, 4 up to about 16 and 3
    // beyond. The shadow fades out from 12 metres, so the fewer steps fall
    // where it is already fading. Each switch is spread over 4 metres by a
    // second noise, so no band shows where the count changes.
    let step_lod = cam_dist + (ign_noise(pixel_xy, 3.0) - 0.5) * 4.0;
    let base_steps: u32 = select(select(6u, 4u, step_lod > 12.0), 3u, step_lod > 16.0);
    let cs_steps: u32 = select(base_steps, 3u, shadows.low != 0u);
} @else {
    let cs_steps: u32 = select(6u, 3u, shadows.low != 0u);
}
    let step_len = max_len / f32(cs_steps);
    let jitter = ign_noise(pixel_xy, 0.0);
    let min_thick = 0.012 + cam_dist * 0.0015;
    let max_thick = 0.14 + cam_dist * 0.012;
    let vp_origin = view.main_pass_viewport.xy;
    let vp_size = max(view.main_pass_viewport.zw, vec2<f32>(1.0));
    let tex_max = vec2<i32>(textureDimensions(depth_prepass_texture)) - vec2<i32>(1);
    let vp_min_i = clamp(vec2<i32>(vp_origin), vec2<i32>(0), tex_max);
    let vp_max_i = clamp(vec2<i32>(vp_origin + vp_size) - vec2<i32>(1), vp_min_i, tex_max);
    let clip_origin = view.clip_from_world * vec4<f32>(origin, 1.0);
    let clip_dir = view.clip_from_world * vec4<f32>(light_dir, 0.0);
    var occluded = 0.0;
@if(SS_OPT) {
    let is_persp = view.clip_from_view[3][3] < 0.5;
    let inv_max_len = 1.0 / max_len;
    let clip_step = clip_dir * step_len;
    var march_t = (0.35 + 0.65 * jitter) * step_len;
    var clip_pos = clip_origin + clip_dir * march_t;
    for (var i = 0u; i < cs_steps; i++) {
        if clip_pos.w <= 1e-4 {
            break;
        }
        let inv_w = 1.0 / clip_pos.w;
        let ndc_xy = clip_pos.xy * inv_w;
        if abs(ndc_xy.x) > 1.0 || abs(ndc_xy.y) > 1.0 {
            break;
        }
        let frame_uv = vec2<f32>(ndc_xy.x * 0.5 + 0.5, 0.5 - ndc_xy.y * 0.5);
        let tap = clamp(vec2<i32>(vp_origin + frame_uv * vp_size), vp_min_i, vp_max_i);
        let occ_depth = textureLoad(depth_prepass_texture, tap, 0i);
        let ray_depth = clip_pos.z * inv_w;
        if occ_depth > 1e-6 && !(is_persp && occ_depth <= ray_depth) {
            let delta = view_distance(ray_depth) - view_distance(occ_depth);
            if delta > min_thick && delta < max_thick {
                let edge_fade = smoothstep(0.0, 0.08, min(frame_uv.x, 1.0 - frame_uv.x))
                    * smoothstep(0.0, 0.08, min(frame_uv.y, 1.0 - frame_uv.y));
                let weight = (1.0 - march_t * inv_max_len) * (1.0 - smoothstep(min_thick, max_thick, delta)) * edge_fade;
                occluded = max(occluded, weight);
                if occluded > 0.85 || occluded >= 1.0 - (march_t + step_len) * inv_max_len {
                    break;
                }
            }
        }
        march_t += step_len;
        clip_pos += clip_step;
    }
} @else {
    for (var i = 0u; i < cs_steps; i++) {
        let march_t = (f32(i) + 0.35 + 0.65 * jitter) * step_len;
        let clip_pos = clip_origin + clip_dir * march_t;
        if clip_pos.w <= 1e-4 {
            break;
        }
        let ndc_xy = clip_pos.xy / clip_pos.w;
        if abs(ndc_xy.x) > 1.0 || abs(ndc_xy.y) > 1.0 {
            break;
        }
        let frame_uv = vec2<f32>(ndc_xy.x * 0.5 + 0.5, 0.5 - ndc_xy.y * 0.5);
        let tap = clamp(vec2<i32>(vp_origin + frame_uv * vp_size), vp_min_i, vp_max_i);
        let occ_depth = textureLoad(depth_prepass_texture, tap, 0i);
        if occ_depth <= 1e-6 {
            continue;
        }
        let ray_dist = view_distance(clip_pos.z / clip_pos.w);
        let occ_dist = view_distance(occ_depth);
        let delta = ray_dist - occ_dist;
        if delta > min_thick && delta < max_thick {
            let edge_fade = smoothstep(0.0, 0.08, min(frame_uv.x, 1.0 - frame_uv.x))
                * smoothstep(0.0, 0.08, min(frame_uv.y, 1.0 - frame_uv.y));
            let weight = (1.0 - march_t / max_len) * (1.0 - smoothstep(min_thick, max_thick, delta)) * edge_fade;
            occluded = max(occluded, weight);
            if occluded > 0.85 {
                break;
            }
        }
    }
}
    return 1.0 - occluded * 0.36 * dist_fade;
} @else {
    return 1.0;
}
}

@if(WATER_SURFACE) {
struct WaterSample {
    slope: vec2<f32>,
    height: f32,
    crest: f32,
    wind: f32,
}

const CASCADE1_CS: vec2<f32> = vec2<f32>(0.9703779, 0.2415921);
const CASCADE2_CS: vec2<f32> = vec2<f32>(-0.2927307, 0.9561950);
const CASCADE3_CS: vec2<f32> = vec2<f32>(-0.7549257, -0.6558103);

fn sample_water_cascade(
    world_xz: vec2<f32>,
    tile_m: f32,
    cs: vec2<f32>,
    drift: vec2<f32>,
    t: f32,
    lod: f32,
) -> vec4<f32> {
    let ca = cs.x;
    let sa = cs.y;
    let rot_pos = vec2<f32>(
        world_xz.x * ca - world_xz.y * sa,
        world_xz.x * sa + world_xz.y * ca,
    );
    let uv = rot_pos / tile_m + drift * t;
    let s = textureSampleLevel(water_spectrum_texture, water_spectrum_sampler, uv, lod);
    let local_slope = s.rg * 2.0 - vec2<f32>(1.0);
    // Rotate slope gradient back into world XZ.
    let world_slope = vec2<f32>(
        local_slope.x * ca + local_slope.y * sa,
        -local_slope.x * sa + local_slope.y * ca,
    );
    return vec4<f32>(world_slope, s.b, s.a);
}

// Non-repeating 3-cascade Phillips ocean spectrum + macro wind-gust variation patches.
fn sample_water_spectrum(
    world_xz: vec2<f32>,
    t: f32,
    cam_dist: f32,
    is_opaque_water: bool,
) -> WaterSample {
    let coord = select(world_xz * 1.85, world_xz, is_opaque_water);

    // Macro wind-gust / calm-slick patches (~88 m & ~173 m non-harmonic scales).
    let w1 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        coord / 88.0 + vec2<f32>(0.004, 0.002) * t,
        3.0,
    );
    let w2 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        coord / 173.0 + vec2<f32>(-0.002, 0.003) * t,
        3.5,
    );
    let wind_raw = clamp(0.5 * (w1.b + w2.b), 0.0, 1.0);
    let wind_patch = mix(0.38, 1.38, smoothstep(0.18, 0.82, wind_raw));

    // Cascade 1: Macro swells (~32 m tile, 14 deg, calm speed)
    let lod1 = clamp(log2(max(cam_dist / 38.0, 1.0)), 0.0, 5.5);
    let c1 = sample_water_cascade(coord, 32.0, CASCADE1_CS, vec2<f32>(0.022, 0.011), t, lod1);

    // Cascade 2: Mid-scale wind chop (~12.7 m tile, 107 deg)
    let lod2 = clamp(log2(max(cam_dist / 16.0, 1.0)), 0.0, 6.0);
    let c2 = sample_water_cascade(coord, 12.7, CASCADE2_CS, vec2<f32>(0.032, -0.015), t, lod2);

    // Cascade 3: Fine sparkle ripples (~4.1 m tile, 221 deg, skipped at distance)
    let fine_fade = 1.0 - smoothstep(18.0, 140.0, cam_dist);
    var c3 = vec4<f32>(0.0, 0.0, 0.5, 0.25);
    if fine_fade > 0.002 {
        let lod3 = clamp(log2(max(cam_dist / 5.5, 1.0)), 0.0, 6.5);
        c3 = sample_water_cascade(coord, 4.1, CASCADE3_CS, vec2<f32>(-0.044, 0.019), t, lod3);
    }

    let slope = c1.xy * (0.24 * mix(0.65, 1.15, wind_raw))
        + c2.xy * (0.26 * wind_patch)
        + c3.xy * (0.19 * wind_patch * fine_fade);
    let height = clamp(c1.z * 0.50 + c2.z * 0.34 + c3.z * 0.16, 0.0, 1.0);
    let crest = clamp(c1.w * 0.45 + c2.w * 0.40 + c3.w * 0.15, 0.0, 1.0);
    return WaterSample(slope, height, crest, wind_patch);
}

// Bevy binds the transmission texture only for a camera with
// `ScreenSpaceTransmission` (`VIEW_TRANSMISSION_TEXTURE`). On a camera without
// it, modern water is drawn without refraction, as where there is no depth
// prepass.
@if(MODERN_WATER && VIEW_TRANSMISSION_TEXTURE) {
fn water_frame_uv(pixel_xy: vec2<f32>) -> vec2<f32> {
    return (pixel_xy - view.main_pass_viewport.xy) / max(view.main_pass_viewport.zw, vec2<f32>(1.0));
}

fn water_screen_at(at: vec2<f32>) -> vec4<f32> {
    let corner = view.main_pass_viewport.xy;
    let size = max(view.main_pass_viewport.zw, vec2<f32>(1.0));
    let texel = clamp(corner + at * size, corner + 0.5, corner + size - 0.5);
    let whole = max(vec2<f32>(textureDimensions(view_transmission_texture)), vec2<f32>(1.0));
    return textureSampleLevel(view_transmission_texture, view_transmission_sampler, texel / whole, 0.0);
}
}

// Multi-scale cellular Voronoi seafoam (`WATER_FOAM`), physically advected along `advect_dir`.
fn sample_cellular_foam(
    world_xz: vec2<f32>,
    advect_dir: vec2<f32>,
    flow_speed: f32,
    t: f32,
    cam_dist: f32,
) -> vec3<f32> {
    let lod1 = clamp(log2(max(cam_dist / 8.0, 1.0)), 0.0, 4.5);
    let lod2 = clamp(log2(max(cam_dist / 4.5, 1.0)), 0.0, 5.0);
    let adv1 = advect_dir * (t * flow_speed);
    let uv1 = (world_xz - adv1) / 3.1;
    let rot_xz = vec2<f32>(
        world_xz.x * 0.78 - world_xz.y * 0.62,
        world_xz.x * 0.62 + world_xz.y * 0.78,
    );
    let rot_adv = vec2<f32>(
        adv1.x * 0.78 - adv1.y * 0.62,
        adv1.x * 0.62 + adv1.y * 0.78,
    );
    let uv2 = (rot_xz - rot_adv * 0.72) / 1.35;
    let s1 = textureSampleLevel(water_foam_texture, water_spectrum_sampler, uv1, lod1);
    let s2 = textureSampleLevel(water_foam_texture, water_spectrum_sampler, uv2, lod2);
    let fine = clamp(s1.r * 0.55 + s2.r * 0.45, 0.0, 1.0);
    let med = clamp(s1.g * 0.60 + s2.g * 0.40, 0.0, 1.0);
    let clump = clamp(s1.b * 0.65 + s2.a * 0.35, 0.0, 1.0);
    return vec3<f32>(fine, med, clump);
}

// Dual-scrolled shallow underwater caustic filaments.
fn water_caustics(world_xz: vec2<f32>, t: f32) -> f32 {
    let c1 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        world_xz / 2.9 + vec2<f32>(0.028, 0.017) * t,
        0.5,
    );
    let rot_xz = vec2<f32>(
        world_xz.x * 0.83 + world_xz.y * 0.55,
        -world_xz.x * 0.55 + world_xz.y * 0.83,
    );
    let c2 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        rot_xz / 1.85 + vec2<f32>(-0.022, 0.026) * t,
        0.5,
    );
    let ridge1 = clamp(1.0 - abs(c1.b * 2.0 - 1.0), 0.0, 1.0);
    let ridge1_sq = ridge1 * ridge1;
    let ridge2 = clamp(1.0 - abs(c2.a * 2.0 - 1.0), 0.0, 1.0);
    let ridge2_sq = ridge2 * ridge2;
    return clamp(ridge1_sq * ridge1_sq * 0.72 + ridge2_sq * ridge2_sq * sqrt(ridge2) * 0.68, 0.0, 1.35);
}

struct WaterSdfSample {
    shore_dist: f32,
    cliff_dist: f32,
    shore_dir: vec2<f32>,
    cliff_away: vec2<f32>,
    water_y: f32,
    valid: bool,
}

// Samples the area's baked 2D world-space shoreline & cliff SDF (`WATER_SDF`).
fn sample_water_sdf(world_xz: vec2<f32>) -> WaterSdfSample {
    let max_shore = water_sdf_params.info.z;
    let land_range = water_sdf_params.info.w;
    let max_cliff = water_sdf_params.extra.x;
    if water_sdf_params.info.y < 0.5 {
        return WaterSdfSample(max_shore, max_cliff, vec2<f32>(0.0, 1.0), vec2<f32>(0.0, 1.0), 0.0, false);
    }
    let uv = (world_xz - water_sdf_params.bounds.xy) * water_sdf_params.bounds.zw;
    if any(uv < vec2<f32>(0.0)) || any(uv > vec2<f32>(1.0)) {
        return WaterSdfSample(max_shore, max_cliff, vec2<f32>(0.0, 1.0), vec2<f32>(0.0, 1.0), water_sdf_params.info.x, true);
    }
    let texel = textureSampleLevel(water_sdf_texture, water_sdf_sampler, uv, 0.0);
    let shore_dist = texel.r * (max_shore + land_range) - land_range;
    let cliff_dist = texel.g * max_cliff;
    let raw_dir = texel.ba * 2.0 - vec2<f32>(1.0);
    let dlen2 = dot(raw_dir, raw_dir);
    let shore_dir = select(vec2<f32>(0.0, 1.0), raw_dir * inverseSqrt(dlen2), dlen2 > 1e-5);

    var cliff_away = -shore_dir;
    if cliff_dist < 5.2 {
        let step_uv = 1.0 / max(vec2<f32>(textureDimensions(water_sdf_texture, 0)), vec2<f32>(1.0));
        let gx = textureSampleLevel(water_sdf_texture, water_sdf_sampler, uv + vec2<f32>(step_uv.x, 0.0), 0.0).g - texel.g;
        let gz = textureSampleLevel(water_sdf_texture, water_sdf_sampler, uv + vec2<f32>(0.0, step_uv.y), 0.0).g - texel.g;
        let g = vec2<f32>(gx, gz);
        let gl2 = dot(g, g);
        if gl2 > 1e-8 {
            cliff_away = g * inverseSqrt(gl2);
        }
    }
    return WaterSdfSample(shore_dist, cliff_dist, shore_dir, cliff_away, water_sdf_params.info.x, true);
}

fn shore_coast_warp_m(world_xz: vec2<f32>, t: f32) -> f32 {
    let w1 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        world_xz / 32.0 + vec2<f32>(0.0025, -0.0015) * t,
        2.5,
    ).b;
    let w2 = textureSampleLevel(
        water_spectrum_texture,
        water_spectrum_sampler,
        world_xz / 14.0 + vec2<f32>(-0.0035, 0.0025) * t,
        1.5,
    ).a;
    return (w1 * 0.65 + w2 * 0.35 - 0.5) * 2.8;
}

struct WaterShade {
    rgb: vec3<f32>,
    alpha: f32,
    foam: f32,
    foam_col: vec3<f32>,
}

// Phase 5 Modern Water shader: supports translucent refractive pools/rivers (`WATER`),
// opaque ocean water with SDF rolling shoaling waves & cliff/hull impact foam (`OPAQUE_WATER`),
// and seamless shoreline swash (`SHORE_WATER`).
fn water_modern_core(
    in: VertexOutput,
    uv: vec2<f32>,
    dp1: vec3<f32>,
    dp2: vec3<f32>,
    duv1: vec2<f32>,
    duv2: vec2<f32>,
    linear_output: bool,
    base_rgb: vec3<f32>,
    is_opaque_water: bool,
    has_pre_sdf: bool,
    pre_sdf: WaterSdfSample,
    has_pre_warp: bool,
    pre_warp_m: f32,
) -> WaterShade {
    let raw_has_n = dot(in.world_normal, in.world_normal) > 1e-8;
    let geom_n = select(vec3<f32>(0.0, 1.0, 0.0), normalize(in.world_normal), raw_has_n);
    let is_shore_mat = (params.flags & SHORE_WATER) != 0u;
    let normal = select(geom_n, vec3<f32>(0.0, 1.0, 0.0), is_shore_mat);
    // Vertical falling-water sheets (e.g. Manaan fountain waterfall) need
    // downward aerated cascades instead of horizontal XZ wave stripes or sharp
    // cubemap mirror reflections.
    let waterfall_t = select(0.0, 1.0 - smoothstep(0.35, 0.65, abs(normal.y)), !is_opaque_water);

    var bump_offset = vec3<f32>(0.0);
    if !is_opaque_water || (params.flags & HAS_BUMPMAP) != 0u {
        let uv2 = vec2<f32>(uv.x * 0.8 - uv.y * 0.6, uv.x * 0.6 + uv.y * 0.8) * 1.65
            + vec2<f32>(-globals.time * 0.006, globals.time * 0.005);
        var h1_u = 0.0;
        var h1_v = 0.0;
        var h2_u = 0.0;
        var h2_v = 0.0;
        if !is_opaque_water {
            let tex_step = 1.0 / max(vec2<f32>(textureDimensions(base_texture, 0)), vec2<f32>(1.0));
            let h1 = textureSampleLevel(base_texture, base_sampler, uv, 0.0).r;
            h1_u = textureSampleLevel(base_texture, base_sampler, uv + vec2<f32>(tex_step.x, 0.0), 0.0).r - h1;
            h1_v = textureSampleLevel(base_texture, base_sampler, uv + vec2<f32>(0.0, tex_step.y), 0.0).r - h1;
            let h2 = textureSampleLevel(base_texture, base_sampler, uv2, 0.0).r;
            h2_u = textureSampleLevel(base_texture, base_sampler, uv2 + vec2<f32>(tex_step.x, 0.0), 0.0).r - h2;
            h2_v = textureSampleLevel(base_texture, base_sampler, uv2 + vec2<f32>(0.0, tex_step.y), 0.0).r - h2;
        } else {
            let tex_step = 1.0 / max(vec2<f32>(textureDimensions(bump_normal_texture, 0)), vec2<f32>(1.0));
            let uv_b = uv + vec2<f32>(globals.time * 0.005, -globals.time * 0.003);
            let h1 = textureSampleLevel(bump_normal_texture, base_sampler, uv_b, 0.0).r;
            h1_u = textureSampleLevel(bump_normal_texture, base_sampler, uv_b + vec2<f32>(tex_step.x, 0.0), 0.0).r - h1;
            h1_v = textureSampleLevel(bump_normal_texture, base_sampler, uv_b + vec2<f32>(0.0, tex_step.y), 0.0).r - h1;
            let h2 = textureSampleLevel(bump_normal_texture, base_sampler, uv2, 0.0).r;
            h2_u = textureSampleLevel(bump_normal_texture, base_sampler, uv2 + vec2<f32>(tex_step.x, 0.0), 0.0).r - h2;
            h2_v = textureSampleLevel(bump_normal_texture, base_sampler, uv2 + vec2<f32>(0.0, tex_step.y), 0.0).r - h2;
        }
        let dp2perp = cross(normal, dp2);
        let dp1perp = cross(dp1, normal);
        let tangent = dp2perp * duv1.x + dp1perp * duv2.x;
        let bitangent = dp2perp * duv1.y + dp1perp * duv2.y;
        let scale = inverseSqrt(max(max(dot(tangent, tangent), dot(bitangent, bitangent)), 1e-20));
        let along_u = h1_u * 0.65 + (h2_u * 0.8 + h2_v * 0.6) * 0.45;
        let along_v = h1_v * 0.65 + (-h2_u * 0.6 + h2_v * 0.8) * 0.45;
        bump_offset = WATER_BUMP * 0.85 * (along_u * tangent + along_v * bitangent) * scale;
    }

    let view_vec = view.world_position - in.world_position.xyz;
    let cam_dist = length(view_vec);
    let v_dir = view_vec / max(cam_dist, 1e-4);
    let ws = sample_water_spectrum(in.world_position.xz, globals.time, cam_dist, is_opaque_water);

    var shore_slope = vec2<f32>(0.0);
    var cliff_slope = vec2<f32>(0.0);
    var shallow_t = 0.0;
    var foam = 0.0;
    var foam_crest_lift = 0.0;
    var water_depth = 2.5;
    var shore_alpha = 1.0;

    if is_opaque_water {
        var sdf = pre_sdf;
        if !has_pre_sdf {
            sdf = sample_water_sdf(in.world_position.xz);
        }
        if sdf.valid && abs(in.world_position.y - sdf.water_y) < 2.2 {
            let near_shore = sdf.shore_dist < 17.5 && sdf.shore_dist > -2.5;
            let near_cliff = sdf.cliff_dist < 5.2;
            if near_shore || near_cliff {
                var warp_m = pre_warp_m;
                if !has_pre_warp {
                    warp_m = shore_coast_warp_m(in.world_position.xz, globals.time);
                }

                // 1. Shoaling 3D shore waves rolling steadily from the bay onto the beach (`~9.0 s` period).
                if near_shore {
                    let d_shoal = sdf.shore_dist + warp_m + 1.55 * sqrt(max(sdf.shore_dist + 0.5, 0.0));
                    let wave_u = fract(d_shoal * 0.135 + globals.time * 0.111);
                    let front_tilt = smoothstep(0.0, 0.16, wave_u) * (1.0 - smoothstep(0.16, 0.34, wave_u));
                    let back_tilt = smoothstep(0.28, 0.55, wave_u) * (1.0 - smoothstep(0.55, 0.96, wave_u));
                    let shoal_amp = (1.0 - smoothstep(2.4, 17.5, sdf.shore_dist)) * smoothstep(-1.8, 0.4, sdf.shore_dist);
                    shore_slope = sdf.shore_dir * ((front_tilt * 0.48 - back_tilt * 0.20) * shoal_amp);
                    foam_crest_lift = front_tilt * shoal_amp;

                    // Coherent breaking whitewater bore with physically advected cellular foam webbing.
                    if sdf.shore_dist < 6.5 {
                        let bore_env = smoothstep(0.07, 0.18, wave_u)
                            * (1.0 - smoothstep(0.20, 0.68, wave_u))
                            * (1.0 - smoothstep(1.5, 6.5, sdf.shore_dist))
                            * smoothstep(-1.8, -0.1, sdf.shore_dist);
                        if bore_env > 0.005 {
                            let cf = sample_cellular_foam(in.world_position.xz, sdf.shore_dir, 0.95, globals.time, cam_dist);
                            let bore_core = smoothstep(0.35, 0.82, bore_env)
                                * smoothstep(0.12, 0.52, cf.z + bore_env * 0.52);
                            let bore_lace = smoothstep(0.05, 0.50, bore_env)
                                * smoothstep(0.24, 0.68, cf.x * 0.64 + cf.y * 0.52) * 0.85;
                            foam = max(foam, max(bore_core, bore_lace));
                        }
                    }
                }

                // 2. Cliff, boulder, seawall, and crashed starship hull impact waves & waterline collar.
                if near_cliff {
                    let cliff_near = 1.0 - smoothstep(0.15, 4.8, sdf.cliff_dist);
                    let lap_phase = sdf.cliff_dist * 2.1 - globals.time * 0.92 + warp_m * 0.65;
                    cliff_slope = sdf.cliff_away * (cos(lap_phase) * 0.24 * cliff_near);

                    let cf_c = sample_cellular_foam(in.world_position.xz, sdf.cliff_away, 0.52, globals.time, cam_dist);
                    let collar = (1.0 - smoothstep(0.08, 1.15, sdf.cliff_dist))
                        * smoothstep(0.15, 0.54, cf_c.z + 0.36 * (1.0 - smoothstep(0.0, 0.55, sdf.cliff_dist)));
                    let c_u = fract(globals.time * 0.133 - sdf.cliff_dist * 0.24 + warp_m * 0.18);
                    let c_wave = smoothstep(0.0, 0.15, c_u) * (1.0 - smoothstep(0.18, 0.62, c_u));
                    let c_ring = c_wave * (1.0 - smoothstep(0.25, 4.2, sdf.cliff_dist))
                        * smoothstep(0.24, 0.66, cf_c.x * 0.62 + cf_c.y * 0.52) * 0.88;
                    foam = clamp(max(foam, max(collar * 0.96, c_ring)), 0.0, 0.96);
                }

                shallow_t = clamp(
                    max(1.0 - smoothstep(0.2, 7.8, sdf.shore_dist), 1.0 - smoothstep(0.25, 4.4, sdf.cliff_dist)),
                    0.0,
                    1.0,
                );
            }
        }
    }

    if !is_opaque_water && waterfall_t > 0.001 {
        let wf_coord = vec2<f32>(in.world_position.x + in.world_position.z, in.world_position.y) * 1.65;
        let cf_wf = sample_cellular_foam(wf_coord, vec2<f32>(0.0, -1.0), 1.85, globals.time, cam_dist);
        let streaks = clamp(cf_wf.x * 0.52 + cf_wf.y * 0.48 + cf_wf.z * 0.35, 0.0, 1.0);
        let wf_foam = waterfall_t * clamp(0.16 + smoothstep(0.28, 0.80, streaks) * 0.58, 0.0, 0.78);
        foam = max(foam, wf_foam);
    }

    let total_slope_xz = ws.slope * (1.0 - waterfall_t) + shore_slope + cliff_slope;
    let wave_slope = vec3<f32>(-total_slope_xz.x, 0.0, -total_slope_xz.y);
    let raw_water_n = normal - bump_offset + wave_slope;
    let w_normal = safe_normalize(mix(normal, safe_normalize(raw_water_n, normal), 0.96), normal);

    let ndotv = max(dot(w_normal, v_dir), 0.0);
    let oma = 1.0 - ndotv;
    let oma2 = oma * oma;
    let fresnel = 0.02 + 0.98 * (oma2 * oma2 * oma);

    let water_amb = clamp(
        dot(decode_22(params.world_ambient.rgb), LUMA) * 1.8 + select(0.24, 0.65, probe_list.sun_way.w > 0.5),
        0.22,
        1.15,
    );

    let mirrored = reflect(-v_dir, w_normal);
    var env_lin = vec3<f32>(0.0);
    var env_a = 1.0;
    if (params.flags & ENVMAP) != 0u {
        let lookup = vec3<f32>(mirrored.x, -mirrored.z, mirrored.y);
        let slope_mag = length(total_slope_xz);
        // Soften pre-baked room cubemap sampling on translucent pools/waterfalls
        // so static cubemap walls blend naturally with ripples rather than projecting
        // sharp mismatched architectural features; opaque ocean stays crisp.
        let env_lod = select(
            mix(1.4, 2.8, clamp(slope_mag * 2.0 + waterfall_t, 0.0, 1.0)),
            mix(0.0, 0.8, clamp(slope_mag * 1.2, 0.0, 1.0)),
            is_opaque_water,
        );
        let env_sample = textureSampleLevel(envmap_texture, envmap_sampler, lookup, env_lod);
        env_lin = decode_22(env_sample.rgb) * water_amb;
        env_a = clamp(env_sample.a, 0.35, 1.0);
    } else {
        // Synthesize a rich cerulean sky reflection gradient when an opaque sea mesh
        // (such as Lehon's lightmapped `LUN_sea01`) ships without an envmap texture.
        let fog_lin = decode_22(params.fog_color.rgb);
        let sky_lum = clamp(
            dot(fog_lin, LUMA) * 0.85 + dot(decode_22(params.world_ambient.rgb), LUMA) * 0.45,
            0.16,
            0.72,
        );
        let sky_horizon = mix(fog_lin * 0.88, vec3<f32>(0.48, 0.64, 0.82) * max(sky_lum, 0.32), 0.40);
        let sky_zenith = vec3<f32>(0.04, 0.14, 0.38) * (sky_lum * 1.45);
        let sky_t = pow(clamp(max(mirrored.y, 0.0), 0.0, 1.0), 0.55);
        env_lin = mix(sky_horizon, sky_zenith, sky_t);
    }

    var refr_body = vec3<f32>(0.0);
    var has_refraction = false;
    if !is_opaque_water {
@if(DEPTH_PREPASS) {
        let tex_max = vec2<i32>(textureDimensions(depth_prepass_texture)) - vec2<i32>(1);
        let tap = clamp(vec2<i32>(in.position.xy), vec2<i32>(0), tex_max);
        let bg_depth = textureLoad(depth_prepass_texture, tap, 0i);
        if bg_depth > 1e-6 {
            let surf_dist = view_distance(in.position.z);
            water_depth = max(view_distance(bg_depth) - surf_dist, 0.0);
            shore_alpha = mix(smoothstep(0.0, 0.16, water_depth), 1.0, waterfall_t);
            let edge_band = (1.0 - smoothstep(0.04, 0.58, water_depth))
                * smoothstep(0.0, 0.04, water_depth)
                * (1.0 - waterfall_t);
            if edge_band > 0.005 {
                let cf_pool = sample_cellular_foam(in.world_position.xz, vec2<f32>(0.6, 0.8), 0.35, globals.time, cam_dist);
                foam = clamp(max(foam, edge_band * smoothstep(0.24, 0.68, cf_pool.x * 0.65 + cf_pool.y * 0.55) * 0.82), 0.0, 0.90);
            }

@if(MODERN_WATER && VIEW_TRANSMISSION_TEXTURE) {
            let base_frame_uv = water_frame_uv(in.position.xy);
            let refr_strength = 0.022
                * mix(1.0, 0.25, waterfall_t)
                * smoothstep(0.0, 0.35, water_depth)
                / max(cam_dist * 0.16, 1.0);
            let slope_for_refr = mix(ws.slope, bump_offset.xz * 2.5, waterfall_t);
            let refr_uv = clamp(base_frame_uv + vec2<f32>(slope_for_refr.x, -slope_for_refr.y) * refr_strength, vec2<f32>(0.001), vec2<f32>(0.999));
            let vp_origin = view.main_pass_viewport.xy;
            let vp_size = max(view.main_pass_viewport.zw, vec2<f32>(1.0));
            let vp_min_i = clamp(vec2<i32>(vp_origin), vec2<i32>(0), tex_max);
            let vp_max_i = clamp(vec2<i32>(vp_origin + vp_size) - vec2<i32>(1), vp_min_i, tex_max);
            let refr_tap = clamp(vec2<i32>(vp_origin + refr_uv * vp_size), vp_min_i, vp_max_i);
            let refr_depth = textureLoad(depth_prepass_texture, refr_tap, 0i);
            var use_uv = base_frame_uv;
            var use_depth = water_depth;
            if refr_depth > 1e-6 {
                let refr_dist = view_distance(refr_depth);
                if refr_dist > surf_dist + 0.015 {
                    use_uv = refr_uv;
                    use_depth = max(refr_dist - surf_dist, 0.0);
                }
            }
            let raw_under = water_screen_at(use_uv).rgb;
            var under_lin = select(decode_22(max(raw_under, vec3<f32>(0.0))), raw_under, linear_output);
            let caus_mask = smoothstep(0.02, 0.16, use_depth) * exp(-use_depth * 0.50) * (1.0 - waterfall_t);
            if caus_mask > 0.005 && cam_dist < 48.0 {
                let caus = water_caustics(in.world_position.xz + ws.slope * 0.32, globals.time);
                under_lin = under_lin + vec3<f32>(0.72, 0.94, 1.00) * (caus * caus_mask * 0.24 * max(water_amb, 0.45));
            }
            // A vertical waterfall is a thin curtain rather than a deep basin, so
            // horizontal distance to the room wall behind it must not trigger deep
            // Beer-Lambert darkening.
            let absorb_depth = mix(use_depth, min(use_depth, 0.10), waterfall_t);
            let transmittance = exp(-absorb_depth * vec3<f32>(0.55, 0.17, 0.075));
            let deep_scatter = mix(
                vec3<f32>(0.014, 0.062, 0.088) * max(water_amb, 0.45),
                env_lin * 0.22 + vec3<f32>(0.012, 0.045, 0.062),
                0.35,
            );
            refr_body = under_lin * transmittance + deep_scatter * (vec3<f32>(1.0) - transmittance);
            has_refraction = true;
}
        }
}
    }

    let wind_t = clamp(ws.wind - 0.35, 0.0, 1.0);
    let rough1 = mix(0.018, 0.042, wind_t);
    let rough2 = mix(0.10, 0.19, wind_t);
    var spec = vec3<f32>(0.0);
    let f0 = vec3<f32>(0.04);
    var best_dir = normalize(vec3<f32>(-0.32, 0.52, 0.79));
    var best_col = vec3<f32>(1.15, 1.12, 1.02) * max(water_amb, 0.55);
    if probe_list.sun_way.w > 0.5 {
        best_dir = probe_list.sun_way.xyz;
        best_col = probe_list.sun_colour.rgb;
        let glint = ggx_spec(w_normal, v_dir, best_dir, rough1, f0) * 4.5
            + ggx_spec(w_normal, v_dir, best_dir, rough2, f0) * 0.85;
        spec = spec + best_col * glint;
        if probe_list.sun2_way.w > 0.5 {
            let s2_dir = probe_list.sun2_way.xyz;
            let glint2 = ggx_spec(w_normal, v_dir, s2_dir, rough1, f0) * 4.5
                + ggx_spec(w_normal, v_dir, s2_dir, rough2, f0) * 0.85;
            spec = spec + probe_list.sun2_colour.rgb * glint2;
        }
    } else {
        if lights.sun_pos_valid.w > 0.5 {
            let to_l = lights.sun_pos_valid.xyz - in.world_position.xyz;
            let dist = length(to_l);
            if dist > 1.0 && to_l.y > 0.0 {
                best_dir = to_l / dist;
                best_col = lights.sun_color.rgb;
            }
        }
        let glint = ggx_spec(w_normal, v_dir, best_dir, rough1, f0) * 4.5
            + ggx_spec(w_normal, v_dir, best_dir, rough2, f0) * 0.85;
        spec = spec + best_col * glint;
    }
    let room = mesh_room(in.instance_index);
    spec = spec + fight_highlights_pbr(in.world_position.xyz, w_normal, normal, v_dir, 0.10, f0, room, no_casters(), in.position.xy);
@if(FITTED_LIGHTS) {
    if !is_opaque_water || cam_dist < 55.0 {
        let water_fitted = fitted_lights(in.world_position.xyz, w_normal, w_normal, normal, true, room, no_casters(), 0.0, 0.0, 0.0, false, true, true, v_dir, 0.12, f0);
        spec = spec + water_fitted.spec * 0.75;
    }
}
    spec = min(spec, vec3<f32>(5.5));

    let deep = 1.0 - exp(-water_depth * 0.55);
    let trough_tint = vec3<f32>(0.54, 0.70, 0.89);
    let crest_tint = vec3<f32>(1.16, 1.28, 1.22);
    let wave_shade = 0.80 + 0.40 * clamp(dot(w_normal, best_dir), 0.0, 1.0);
    let sss_view = pow(clamp(dot(v_dir, safe_normalize(-best_dir + w_normal * 0.5, w_normal)), 0.0, 1.0), 3.0);
    let sss_crest = max(
        smoothstep(0.45, 0.90, ws.crest) * smoothstep(0.40, 0.85, ws.height),
        foam_crest_lift * 0.85,
    );
    let sss_col = vec3<f32>(0.035, 0.27, 0.28) * (sss_crest * (0.28 + 0.72 * sss_view) * max(water_amb, 0.45));
    var ocean_body = decode_22(base_rgb) * mix(trough_tint, crest_tint, ws.height) * wave_shade + sss_col;
    if shallow_t > 0.001 {
        let shelf_turq = vec3<f32>(0.055, 0.30, 0.32) * max(water_amb, 0.48);
        var obs_caus = 0.0;
        let caus_fade = 1.0 - smoothstep(24.0, 48.0, cam_dist);
        if caus_fade > 0.005 {
            obs_caus = water_caustics(in.world_position.xz, globals.time) * shallow_t * 0.14 * max(water_amb, 0.45) * caus_fade;
        }
        ocean_body = mix(ocean_body, shelf_turq, shallow_t * 0.45) + vec3<f32>(0.72, 0.96, 1.00) * obs_caus;
    }
    let legacy_body = mix(vec3<f32>(0.015, 0.045, 0.055), env_lin * 0.22 + vec3<f32>(0.01, 0.035, 0.045), 0.55);
    let non_opaque_body = select(legacy_body, refr_body + sss_col * (0.5 * (1.0 - waterfall_t)), has_refraction);
    let body_tint = select(non_opaque_body, ocean_body, is_opaque_water);

    let pool_env_mix = clamp(fresnel * 0.78 + 0.04, 0.04, 0.72);
    let wf_env_mix = clamp(fresnel * 0.18 + 0.02, 0.02, 0.20);
    let env_mix = select(
        mix(pool_env_mix, wf_env_mix, waterfall_t),
        clamp(fresnel * 0.85 + 0.04, 0.04, 0.78),
        is_opaque_water,
    ) * (1.0 - foam * 0.82);

    // Sunlit foam shading: white crests catch the sun & sky fill, thin edges tint tropical aqua.
    let foam_sun = min(best_col * (0.48 + 0.52 * max(dot(w_normal, best_dir), 0.0)), vec3<f32>(1.45)) * 0.72;
    let foam_fill = env_lin * 0.32 + vec3<f32>(0.24, 0.30, 0.33) * max(water_amb, 0.45);
    let foam_albedo = mix(vec3<f32>(0.62, 0.89, 0.93), vec3<f32>(1.00, 0.99, 0.96), smoothstep(0.18, 0.65, foam));
    let foam_lit = clamp(foam_albedo * (foam_sun + foam_fill), vec3<f32>(0.0), vec3<f32>(1.75));

    let surf_lin = mix(body_tint, env_lin, env_mix) + spec * (1.0 - foam * 0.78);
    var out_lin = mix(surf_lin, foam_lit, foam);
    if !linear_output {
        out_lin = encode_22(clamp(out_lin, vec3<f32>(0.0), vec3<f32>(1.0)));
    }
    if is_opaque_water {
        return WaterShade(out_lin, 1.0, foam, foam_lit);
    }
    if has_refraction {
        let pool_alpha = clamp(max(shore_alpha, foam * 0.88), 0.0, 1.0);
        let wf_alpha = clamp(mix(params.tint.a * 0.85, 0.88, foam), 0.28, 0.90);
        let final_alpha = mix(pool_alpha, wf_alpha, waterfall_t);
        return WaterShade(out_lin, final_alpha, foam, foam_lit);
    }
    let base_alpha = clamp(max(params.tint.a * 0.75, mix(0.28, 0.90, deep)), 0.0, 0.96);
    let pool_legacy_alpha = clamp(max(base_alpha * env_a, fresnel * 0.92) + foam * 0.6, 0.0, 0.98) * shore_alpha;
    let wf_legacy_alpha = clamp(mix(params.tint.a * 0.82, 0.86, foam), 0.25, 0.88);
    let final_alpha = mix(pool_legacy_alpha, wf_legacy_alpha, waterfall_t);
    return WaterShade(out_lin, final_alpha, foam, foam_lit);
}

fn water_modern(
    in: VertexOutput,
    uv: vec2<f32>,
    dp1: vec3<f32>,
    dp2: vec3<f32>,
    duv1: vec2<f32>,
    duv2: vec2<f32>,
    linear_output: bool,
    base_rgb: vec3<f32>,
    is_opaque_water: bool,
) -> WaterShade {
    let empty_sdf = WaterSdfSample(0.0, 0.0, vec2<f32>(0.0, 1.0), vec2<f32>(0.0, 1.0), 0.0, false);
    return water_modern_core(
        in, uv, dp1, dp2, duv1, duv2, linear_output, base_rgb, is_opaque_water,
        false, empty_sdf, false, 0.0,
    );
}
}

fn bicubic_tap_weight(
    c: vec3<f32>,
    center: vec3<f32>,
    c_lum: f32,
    inv_edge: f32,
    lit_center: bool,
    center_is_green: bool,
    green_thresh: f32,
) -> f32 {
    let c_rb = max(c.r, c.b);
    let green_gutter = !center_is_green
        && (c.g - c_rb > green_thresh || c.g > c_rb * 1.25 + 0.02);
    let bad_gutter = (lit_center && max3(c) < 0.001) || green_gutter;
    let diff = max(abs(dot(c, LUMA) - c_lum), max3(abs(c - center)) * 1.35);
    return exp2(diff * inv_edge) * select(1.0, 0.0, bad_gutter);
}

fn sample_lightmap_bicubic(
    uv: vec2<f32>,
    dux: vec2<f32>,
    duy: vec2<f32>,
    center: vec4<f32>,
) -> vec4<f32> {
    let tex_size = vec2<f32>(textureDimensions(lightmap_texture));
    if tex_size.x < 16.0 || tex_size.y < 16.0 {
        return center;
    }
    let dx = dux * tex_size;
    let dy = duy * tex_size;
    let fp2 = max(dot(dx, dx), dot(dy, dy));
    if fp2 > 1.5625 {
        return center;
    }
    let footprint = sqrt(fp2);
    let inv_size = vec2<f32>(1.0) / tex_size;
    let tc = uv * tex_size - vec2<f32>(0.5);
    let i = floor(tc);
    let f = tc - i;
    let f2 = f * f;
    let f3 = f2 * f;
    let w1 = (1.0 / 6.0) * (3.0 * f3 - 6.0 * f2 + vec2<f32>(4.0));
    let w3 = (1.0 / 6.0) * f3;
    let s0 = (1.0 / 6.0) * (2.0 * f3 - 3.0 * f2 - 3.0 * f + vec2<f32>(5.0));
    let s1 = vec2<f32>(1.0) - s0;
    let f0 = w1 / max(s0, vec2<f32>(1e-6));
    let f1 = w3 / max(s1, vec2<f32>(1e-6));
    let t0 = (i - vec2<f32>(0.5) + f0) * inv_size;
    let t1 = (i + vec2<f32>(1.5) + f1) * inv_size;
    // Edge-stopping bilateral corner weights suppress unused black or chroma-key
    // green UV gutters and sharp seam ringing across tile boundaries. Accumulate
    // one tap at a time with isotropic LOD to avoid holding four vec4 samples live.
    let lod = select(0.0, 0.5 * log2(fp2), fp2 > 1.0);
    let c_lum = dot(center.rgb, LUMA);
    let inv_edge = -1.44269504 / max(c_lum * 0.45, 0.08);
    let lit_center = max3(center.rgb) > 0.02;
    let center_rb = max(center.r, center.b);
    let center_g_dom = center.g - center_rb;
    let center_g_keep = max(center_g_dom, 0.0);
    let green_thresh = center_g_keep + 0.025;
    let center_is_green = center_g_dom > 0.06 && center.g > center_rb * 1.35;
    var acc = vec4<f32>(0.0);
    var w_sum = 0.0;
    {
        let c = textureSampleLevel(lightmap_texture, lightmap_sampler, vec2<f32>(t0.x, t0.y), lod);
        let w = s0.x * s0.y * bicubic_tap_weight(c.rgb, center.rgb, c_lum, inv_edge, lit_center, center_is_green, green_thresh);
        acc = acc + c * w;
        w_sum = w_sum + w;
    }
    {
        let c = textureSampleLevel(lightmap_texture, lightmap_sampler, vec2<f32>(t1.x, t0.y), lod);
        let w = s1.x * s0.y * bicubic_tap_weight(c.rgb, center.rgb, c_lum, inv_edge, lit_center, center_is_green, green_thresh);
        acc = acc + c * w;
        w_sum = w_sum + w;
    }
    {
        let c = textureSampleLevel(lightmap_texture, lightmap_sampler, vec2<f32>(t0.x, t1.y), lod);
        let w = s0.x * s1.y * bicubic_tap_weight(c.rgb, center.rgb, c_lum, inv_edge, lit_center, center_is_green, green_thresh);
        acc = acc + c * w;
        w_sum = w_sum + w;
    }
    {
        let c = textureSampleLevel(lightmap_texture, lightmap_sampler, vec2<f32>(t1.x, t1.y), lod);
        let w = s1.x * s1.y * bicubic_tap_weight(c.rgb, center.rgb, c_lum, inv_edge, lit_center, center_is_green, green_thresh);
        acc = acc + c * w;
        w_sum = w_sum + w;
    }
    var cubic = select(center, acc / max(w_sum, 1e-5), w_sum > 1e-4);
    if !center_is_green {
        cubic.g = min(cubic.g, max(cubic.r, cubic.b) + center_g_keep);
    }
    let blend = 1.0 - smoothstep(0.85, 1.25, footprint);
    return mix(center, cubic, blend);
}

@if(OVERDRAW_DEBUG) {
fn overdraw_colour() -> vec4<f32> {
@if(OVERDRAW_TRANSPARENT_ONLY) {
@if(OVERDRAW_CH_OPAQUE) {
    return vec4<f32>(0.0, 0.0, 0.0, 1.0);
}
}
@if(OVERDRAW_CH_OPAQUE) {
    return vec4<f32>(1.0 / f32(constants::OVERDRAW_SCALE), 0.0, 0.0, 1.0);
} @else {
@if(OVERDRAW_CH_CUTOUT) {
    return vec4<f32>(0.0, 1.0 / f32(constants::OVERDRAW_SCALE), 0.0, 1.0);
} @else {
    return vec4<f32>(0.0, 0.0, 1.0 / f32(constants::OVERDRAW_SCALE), 1.0);
}
}
}
}

@if(PARTICLE_SURFACE) {
fn shade(in: VertexOutput, is_front: bool) -> vec4<f32> {
@if(OVERDRAW_PRE_DISCARD) {
    return overdraw_colour();
}
    let moving = animated[min(params.slot, ANIMATED_SLOTS - 1u)];
@if(SLOT_TINT) {
    // A material tinted through its slot (`material::Animated::tint`).
    let tint = vec4<f32>(params.tint.rgb * moving.illum_alpha.rgb, params.tint.a * moving.illum_alpha.a);
} @else {
    let tint = vec4<f32>(params.tint.rgb, params.tint.a * moving.illum_alpha.a);
}
@if(VERTEX_UVS_A) {
    let uv = in.uv + params.uv_offset + moving.uv.xy;
} @else {
    let uv = vec2<f32>(0.0);
}
    var texel = textureSampleBias(base_texture, base_sampler, uv, view.mip_bias);
    if (params.flags & OPAQUE_TEXTURE) != 0u {
        texel.a = 1.0;
    }
    var shade_tint = tint;
    if (params.flags & RECOLOUR) != 0u {
        let high = max(texel.r, max(texel.g, texel.b));
        let low = min(texel.r, min(texel.g, texel.b));
        texel = vec4<f32>(vec3<f32>(low) + (high - low) * tint.rgb, texel.a);
        shade_tint = vec4<f32>(1.0, 1.0, 1.0, tint.a);
    }
    let base = texel * shade_tint;
    var alpha = select(base.a, 1.0, (params.flags & OPAQUE_ALPHA) != 0u);
@if(VERTEX_COLORS) {
    if (params.flags & VERTEX_ALPHA) != 0u {
        alpha = alpha * in.color.a;
    }
}
@if(NEAR_CUT) {
    if near_cut(in.instance_index, in.world_position.xyz) {
        discard;
    }
}
@if(ALPHA_TEST) {
    if (params.flags & DISCARD_ZERO_ALPHA) != 0u && alpha == 0.0 {
        discard;
    }
    if (params.flags & PUNCH_THROUGH) != 0u && alpha <= PUNCH_THROUGH_CUT {
        discard;
    }
}
@if(SRC_ALPHA_BLEND) {
    if alpha <= 0.001 {
        discard;
    }
}
    var colour = base.rgb;
@if(VERTEX_COLORS) {
    colour = colour * in.color.rgb;
}
@if(ADDITIVE_BLEND) {
    if (params.flags & FOG) == 0u && max3(colour) <= 0.001 {
        discard;
    }
}
@if(OVERDRAW_DEBUG) {
    return overdraw_colour();
}
@if(ENHANCED_LIGHTING) {
    let enhanced = (lights.enhanced & ENHANCED_BIT) != 0u;
@if(LEGACY_BLEND) {
    let linear_output = false;
} @else {
@if(MULTISAMPLED) {
    let linear_output = false;
} @else {
    let linear_output = (lights.enhanced & LINEAR_MAIN_BIT) != 0u && (params.flags & ON_TOP) == 0u;
}
}
    if linear_output {
        colour = decode_22(colour);
    }
} @else {
    let enhanced = false;
    let linear_output = false;
}
@if(VERTEX_COLORS) {
    if (params.flags & VERTEX_ALPHA) == 0u {
        colour = colour * in.color.a;
    }
}
    if (params.flags & FOG) != 0u
        && (enhanced || (params.flags & (OPAQUE_SURFACE | DISCARD_ZERO_ALPHA)) != 0u)
    {
@if(MATERIAL_WEATHER) {
        let fog_dist = length(in.world_position.xyz - view.world_position);
        let fog_range = fog_range_now();
        let fog_amount = 1.0 - clamp((fog_range.y - fog_dist) / max(fog_range.y - fog_range.x, 1e-4), 0.0, 1.0);
        if fog_amount > 0.0 {
            if linear_output {
                let base_lin = clamp(colour, vec3<f32>(0.0), vec3<f32>(1.0));
                let over_lin = max(colour - vec3<f32>(1.0), vec3<f32>(0.0));
                let fogged_gamma = mix(encode_22(base_lin), fog_colour_now(), fog_amount);
                colour = decode_22(fogged_gamma) + over_lin * (1.0 - fog_amount);
            } else {
                colour = mix(colour, fog_colour_now(), fog_amount);
            }
        }
} @else {
        let fog_dist = length(in.world_position.xyz - view.world_position);
        let fog_amount = 1.0 - clamp((params.fog_range.y - fog_dist) / max(params.fog_range.y - params.fog_range.x, 1e-4), 0.0, 1.0);
        if fog_amount > 0.0 {
            if linear_output {
                let base_lin = clamp(colour, vec3<f32>(0.0), vec3<f32>(1.0));
                let over_lin = max(colour - vec3<f32>(1.0), vec3<f32>(0.0));
                let fogged_gamma = mix(encode_22(base_lin), params.fog_color.rgb, fog_amount);
                colour = decode_22(fogged_gamma) + over_lin * (1.0 - fog_amount);
            } else {
                colour = mix(colour, params.fog_color.rgb, fog_amount);
            }
        }
}
    }
    if (params.flags & ADD_FADE) != 0u {
        colour = colour * clamp(tint.a, 0.0, 1.0);
    }
@if(ENHANCED_LIGHTING) {
    if enhanced && (lights.enhanced & SOFT_PARTICLES_BIT) != 0u
        && (params.flags & (OPAQUE_SURFACE | DISCARD_ZERO_ALPHA | PUNCH_THROUGH | OPAQUE_ALPHA)) == 0u
        && (params.flags & ON_TOP) == 0u
    {
@if(DEPTH_PREPASS) {
        if params.glow.w <= 0.5 {
            let sp_min = vec2<i32>(view.viewport.xy);
            let sp_max = max(
                min(
                    vec2<i32>(view.viewport.xy + view.viewport.zw),
                    vec2<i32>(textureDimensions(depth_prepass_texture)),
                ) - vec2<i32>(1),
                sp_min,
            );
@if(HALF_SIZE_PARTICLES) {
            // A particle drawn into the half-size texture (`effects_quality`)
            // covers two by two pixels of the full-size depth prepass. Take
            // the nearest (max in reversed-Z) of all four pixels so soft fade
            // matches `effects_quality.wesl`'s `downsample` depth test.
            let sp_base = vec2<i32>(floor(in.position.xy) * 2.0);
            let bg_depth = max(
                max(
                    textureLoad(depth_prepass_texture, clamp(sp_base, sp_min, sp_max), 0i),
                    textureLoad(depth_prepass_texture, clamp(sp_base + vec2<i32>(1, 0), sp_min, sp_max), 0i),
                ),
                max(
                    textureLoad(depth_prepass_texture, clamp(sp_base + vec2<i32>(0, 1), sp_min, sp_max), 0i),
                    textureLoad(depth_prepass_texture, clamp(sp_base + vec2<i32>(1, 1), sp_min, sp_max), 0i),
                ),
            );
} @else {
            let sp_tap = clamp(vec2<i32>(in.position.xy), sp_min, sp_max);
            let bg_depth = textureLoad(depth_prepass_texture, sp_tap, 0i);
}
            if bg_depth > 1e-6 {
                let depth_diff = view_distance(bg_depth) - view_distance(in.position.z);
                let soft = smoothstep(0.0, 0.42, max(depth_diff, 0.0));
                alpha = alpha * soft;
            }
        }
}
        // Particles whose vertex colours hold the room's light already
        // (`particle_light.rs`) skip the area's flat ambient. The numbers
        // of this tint are copied in `particle_light::old_tint`.
        if (params.flags & VERTEX_ALPHA) != 0u && (params.flags & UNLIT) != 0u && params.glow.x <= 1.0
            && params.glow.z < 0.5 && params.glow.w <= 0.5
        {
            var amb_src = params.world_ambient.rgb;
            if linear_output {
                amb_src = decode_22(amb_src);
            }
            let amb_tint = clamp(amb_src * 1.45 + vec3<f32>(0.22), vec3<f32>(0.24), vec3<f32>(1.0));
            colour = colour * mix(vec3<f32>(1.0), amb_tint, 0.45);
        }
    }
    if enhanced && params.glow.x != 1.0 {
        var glow_scale = params.glow.x;
        if linear_output {
            glow_scale = pow(max(params.glow.x, 0.0), 2.2);
        }
        colour = colour * glow_scale;
    }
    if linear_output {
        colour = sanitize_hdr(colour);
    }
}
    return vec4<f32>(colour, alpha);
}
} @else {
// The flags of a surface that `shade` draws from its texture, tint and
// vertex colour alone: it is unlit and blended, and none of the other
// flags here is set.
const PLAIN_UNLIT_MASK: u32 = UNLIT | ROOM | ENVMAP | HAS_LIGHTMAP | WATER | OPAQUE_WATER
    | SHORE_WATER | SHADOWED | HAS_PBR_RM | OPAQUE_SURFACE;

// Rain on the surfaces of an area whose look file has rain: puddles on the
// floors and a film of water on everything under open sky.
@if(WET_SURFACE) {
// Smooth rotated, domain-warped noise for the shapes of rain puddles. The
// corners' gradients come from an integer hash (`wet_hash22`): a hash of
// `sin` loses its precision on many cards at the corners' size, some
// hundred thousand a few hundred metres from the origin.
fn puddle_hash22(p: vec2<f32>) -> vec2<f32> {
    return wet_hash22(vec2<i32>(p));
}

// 2D gradient noise (Perlin-style with quintic C2 curve -> zero grid/square artifacts).
fn puddle_gnoise2(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let f = fract(p);
    let u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    let a = dot(puddle_hash22(i + vec2<f32>(0.0, 0.0)), f - vec2<f32>(0.0, 0.0));
    let b = dot(puddle_hash22(i + vec2<f32>(1.0, 0.0)), f - vec2<f32>(1.0, 0.0));
    let c = dot(puddle_hash22(i + vec2<f32>(0.0, 1.0)), f - vec2<f32>(0.0, 1.0));
    let d = dot(puddle_hash22(i + vec2<f32>(1.0, 1.0)), f - vec2<f32>(1.0, 1.0));
    return 0.5 + 0.5 * mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

fn puddle_fbm(p_in: vec2<f32>) -> f32 {
    // Non-orthogonal octave rotations eliminate all axis-aligned square shapes.
    let rot = mat2x2<f32>(0.80, -0.60, 0.60, 0.80);
    var p = p_in;
    var sum = 0.0;
    var amp = 0.52;
    sum = sum + puddle_gnoise2(p) * amp;
    p = rot * p * 2.07 + vec2<f32>(11.3, 5.7);
    amp = 0.28;
    sum = sum + puddle_gnoise2(p) * amp;
    p = rot * p * 2.13 + vec2<f32>(4.1, 17.9);
    amp = 0.14;
    sum = sum + puddle_gnoise2(p) * amp;
    p = rot * p * 2.05 + vec2<f32>(19.2, 2.4);
    amp = 0.06;
    sum = sum + puddle_gnoise2(p) * amp;
    return sum;
}

// The pools' field at `world_xz` and the noise that breaks their edges,
// worked out here (`rain::PuddleField` makes the same on the CPU).
fn puddle_field(world_xz: vec2<f32>) -> vec2<f32> {
    // Rotate base world coordinates by 37 deg so nothing aligns with architectural X/Z axes.
    let base_rot = mat2x2<f32>(0.7986, -0.6018, 0.6018, 0.7986);
    let q = base_rot * world_xz * 0.30;
    // Domain warp curves puddle contours into flowing irregular pools, bays, and islands.
    let warp = vec2<f32>(
        puddle_fbm(q * 0.95 + vec2<f32>(5.2, 1.3)) - 0.5,
        puddle_fbm(q * 0.95 + vec2<f32>(1.7, 9.2)) - 0.5,
    ) * 1.45;
    let pool = puddle_fbm(q + warp);
    let rim = (puddle_gnoise2(q * 2.9 + warp * 1.6 + vec2<f32>(8.4, 3.1)) - 0.5) * 0.11;
    return vec2<f32>(pool, rim);
}

// Returns vec2(puddle_mask, damp_rim) with organic curving rainwater pools that naturally
// break around raised ribs, grate bars, and plate ridges instead of floating over them.
// Over the rain map the field comes from the field the loader made
// (`puddle_map`); elsewhere it is worked out here.
fn puddle_at(world_xz: vec2<f32>, relief: f32, water_amount: f32) -> vec2<f32> {
    var pool_rim = vec2<f32>(0.0);
    let uv = (world_xz - rain_map_params.bounds.xy) * rain_map_params.bounds.z / rain_map_params.info.xy;
    if rain_map_params.info.w > 0.5 && all(uv >= vec2<f32>(0.0)) && all(uv <= vec2<f32>(1.0)) {
        let texel = textureSampleLevel(puddle_map, puddle_sampler, uv, 0.0).rg;
        pool_rim = vec2<f32>(texel.r, (texel.g - 0.5) * 0.11);
    } else {
        pool_rim = puddle_field(world_xz);
    }
    // Relief (0 = recessed depression/grate hollow, 1 = raised rib/strip) lets raised metal
    // ribs and texture transitions poke naturally out of the water instead of being plastered over.
    let base_field = pool_rim.x + (0.5 - relief) * 0.14;
    let thresh = mix(0.68, 0.36, clamp(water_amount, 0.0, 1.0));
    // The rim's noise, at most 0.055 either way, changes nothing far
    // outside or deep inside a pool.
    let field = base_field + pool_rim.y;
    let puddle = smoothstep(thresh - 0.032, thresh + 0.032, field);
    let damp = smoothstep(thresh - 0.15, thresh - 0.01, field);
    return vec2<f32>(puddle, damp);
}

// Rain on a surface (`weather.wet`), after Lagarde's "Water drop" articles.
// A porous surface (rough, not metal, not painted) soaks the water up and
// turns darker and a little more saturated. Every wet surface also carries a
// thin smooth film of water, lit like a clear coat. On walls and hulls the
// film is thin except in streaks where water runs down, and drops slide down
// those streaks. On the ground, drops land on the film in small rings.
struct WetSurface {
    // What the colour (as stored, gamma 2.2) is multiplied by.
    colour: vec3<f32>,
    roughness: f32,
    // The film's share and its roughness.
    film: f32,
    film_rough: f32,
    normal: vec3<f32>,
}

// Inside this distance, in metres, the drops sliding down and landing show.
const WET_DROPS_FAR: f32 = 14.0;
// How strongly a film asks the SSR pass to reflect off a wall or hull.
const WET_SSR: f32 = 0.30;
// How blurred the reflection in the film between the puddles is. The SSR
// pass blurs a reflection by its roughness, so this stays low enough for
// the deck to mirror the ship and the lights.
const WET_DECK_SSR_ROUGH: f32 = 0.10;
// What a puddle adds to its roughness bin in the SSR tag. Every other
// surface asks for a bin of 10 or less (roughness under 0.34), so bins 11
// to 15 mean a puddle with bin 1 to 5 (`ssr.wesl`, `rain_splashes.wesl`).
const PUDDLE_TAG: u32 = 10u;

fn wet_u32_hash(v: u32) -> u32 {
    var x = v;
    x = (x ^ (x >> 15u)) * 2246822519u;
    x = (x ^ (x >> 13u)) * 3266489917u;
    return x ^ (x >> 16u);
}

fn wet_hash22(i: vec2<i32>) -> vec2<f32> {
    let iu = vec2<u32>(i + vec2<i32>(65536));
    let h = wet_u32_hash(iu.x * 1973u + iu.y * 9277u);
    return vec2<f32>(f32(h & 65535u), f32(h >> 16u)) * (2.0 / 65535.0) - vec2<f32>(1.0);
}

fn wet_gnoise2(p: vec2<f32>) -> f32 {
    let i_f = floor(p);
    let i = vec2<i32>(i_f);
    let f = p - i_f;
    let u = f * f * (vec2<f32>(3.0) - 2.0 * f);
    let a = dot(wet_hash22(i), f);
    let b = dot(wet_hash22(i + vec2<i32>(1, 0)), f - vec2<f32>(1.0, 0.0));
    let c = dot(wet_hash22(i + vec2<i32>(0, 1)), f - vec2<f32>(0.0, 1.0));
    let d = dot(wet_hash22(i + vec2<i32>(1, 1)), f - vec2<f32>(1.0, 1.0));
    return 0.5 + 0.5 * mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

fn wet_fbm(p_in: vec2<f32>) -> f32 {
    let rot = mat2x2<f32>(0.80, -0.60, 0.60, 0.80);
    var p = p_in;
    var sum = wet_gnoise2(p) * 0.52;
    p = rot * p * 2.07 + vec2<f32>(11.3, 5.7);
    sum += wet_gnoise2(p) * 0.28;
    p = rot * p * 2.13 + vec2<f32>(4.1, 17.9);
    sum += wet_gnoise2(p) * 0.14;
    p = rot * p * 2.05 + vec2<f32>(19.2, 2.4);
    sum += wet_gnoise2(p) * 0.06;
    return sum;
}

fn wet_hash(p: vec2<f32>) -> f32 {
    let iu = vec2<u32>(vec2<i32>(floor(p)) + vec2<i32>(65536));
    let h = wet_u32_hash(iu.x * 1973u + iu.y * 9277u);
    return f32(h & 65535u) * (1.0 / 65535.0);
}

// Drops sliding down a wall along `h` (across, metres) and `y` (up, metres):
// x how much of a drop or its trail covers the point, y how the drop's
// surface bends along y, z how much of the drop's bead covers it.
fn wet_drips(h: f32, y: f32, t: f32) -> vec3<f32> {
    let lane_w = 0.11;
    let lane = floor(h / lane_w);
    let across = fract(h / lane_w) - 0.5;
    let r1 = wet_hash(vec2<f32>(lane, 3.7));
    let r2 = wet_hash(vec2<f32>(lane, 9.1));
    // A third of the lanes carry a drop; it falls 0.6 to 1.4 m/s and comes
    // back every 1.5 to 3.5 m.
    if r1 > 0.34 {
        return vec3<f32>(0.0);
    }
    let period = 1.5 + 2.0 * r2;
    let speed = 0.6 + 0.8 * r1 / 0.34;
    let along = fract((y + t * speed) / period + r2 * 7.3) * period;
    let width = 0.012 + 0.008 * r2;
    let off = across * lane_w + (r2 - 0.5) * 0.05;
    // The head is a round bead, its trail a thin line above it.
    let head = along - 0.02;
    let bead = 1.0 - smoothstep(0.6, 1.0, length(vec2<f32>(off / width, head / (width * 1.6))));
    let trail = (1.0 - smoothstep(0.25, 0.55, abs(off) / width)) * smoothstep(0.02, 0.06, along) * (1.0 - smoothstep(0.06, 0.45, along));
    let cover = max(bead, trail * 0.6);
    return vec3<f32>(cover, bead * clamp(head / width, -1.0, 1.0), bead);
}

fn wet_surface(
    world_pos: vec3<f32>,
    base_rgb: vec3<f32>,
    geom_normal: vec3<f32>,
    shade_normal: vec3<f32>,
    pbr: PbrProps,
    coat_share: f32,
    cam_d: f32,
    normal_px: f32,
    wet: f32,
) -> WetSurface {
    var out = WetSurface(vec3<f32>(1.0), pbr.roughness, 0.0, 0.3, shade_normal);
    if wet < 0.002 {
        return out;
    }
    let up = geom_normal.y;
    let top = smoothstep(0.55, 0.85, up);
    let side = 1.0 - top;
    // An underside only gets the water that creeps round its edges.
    let reach = mix(0.22, 1.0, smoothstep(-0.65, -0.15, up));

    // Streaks where water runs down a wall: thin wavy lines, long down the
    // wall and narrow across it. Fade out once 11 cm streaks shrink below a
    // pixel on distant skyline walls (avoids subpixel shimmer and distant SSR).
    var streak = 0.0;
    var drip = vec3<f32>(0.0);
    if side > 0.01 && weather.wet.w > 0.0 && cam_d < 55.0 {
        let streak_near = 1.0 - smoothstep(35.0, 55.0, cam_d);
        let across_raw = vec2<f32>(-geom_normal.z, geom_normal.x);
        let across_dir = select(vec2<f32>(1.0, 0.0), normalize(across_raw), dot(across_raw, across_raw) > 1e-6);
        let h = dot(world_pos.xz, across_dir);
        let wobble = (wet_gnoise2(vec2<f32>(h * 1.3, world_pos.y * 0.9)) - 0.5) * 0.35;
        let s = wet_fbm(vec2<f32>((h + wobble) * 9.0, world_pos.y * 0.45));
        streak = smoothstep(0.52, 0.62, s) * side * min(weather.wet.w, 1.0) * streak_near;
        let drops_near = 1.0 - smoothstep(WET_DROPS_FAR * 0.6, WET_DROPS_FAR, cam_d);
        if drops_near > 0.01 {
            drip = wet_drips(h + wobble, world_pos.y, globals.time) * (drops_near * side);
        }
    }

    // Porosity from the `_rm` map: rough, not metal and not under paint.
    // A strongly coloured texel is most likely paint too.
    let porous_base = (1.0 - smoothstep(0.25, 0.75, pbr.metalness))
        * smoothstep(0.15, 0.50, pbr.roughness)
        * (1.0 - coat_share);
    let soak = wet * reach * mix(mix(0.35, 1.0, streak), 1.0, top);
    var porous = 0.0;
    if porous_base <= 0.001 {
        let keep = mix(1.0, 0.88, soak) * mix(1.0, 0.78, streak * wet * 0.3);
        out.colour = vec3<f32>(pow(keep, 1.0 / 2.2));
    } else {
        let col = decode_22(base_rgb);
        let luma = dot(col, LUMA);
        let cmax = max3(col);
        let sat = (cmax - min(min(col.r, col.g), col.b)) / max(cmax, 1e-3);
        porous = porous_base * (1.0 - 0.5 * smoothstep(0.25, 0.6, sat));
        // A streak stands out from the damp wall around it, most on a porous one.
        let keep = mix(1.0, mix(0.88, weather.wet.y, porous), soak)
            * mix(1.0, 0.78, streak * wet * (0.3 + 0.7 * porous));
        // Water fills the pores, so the colour also saturates a little.
        let saturate = 1.0 + 0.3 * porous * soak;
        let wet_col = max(mix(vec3<f32>(luma), col, saturate), vec3<f32>(0.0)) * keep;
        let col_pos = col > vec3<f32>(1e-4);
        let safe_num = select(vec3<f32>(keep), wet_col, col_pos);
        let safe_den = select(vec3<f32>(1.0), col, col_pos);
        out.colour = pow(safe_num / safe_den, vec3<f32>(1.0 / 2.2));
    }
    // A drop's trail is wetter than the wall; its bead gathers the light
    // around it and shows as a small bright point.
    out.colour = out.colour * mix(1.0, 0.8, drip.x - drip.z) * (1.0 + 0.7 * drip.z);

    // The surface under the film turns a little smoother as it soaks.
    out.roughness = pbr.roughness * mix(1.0, 0.82, soak * porous);

    // The film: whole on top, thin on a wall, whole in a streak or a drop.
    let film_cov = mix(mix(0.25, 0.95, streak), 1.0, top);
    out.film = clamp(wet * reach * max(film_cov, drip.x), 0.0, 1.0);
    // On the ground the film only fills the pores, so it reflects a soft
    // sheen; only standing water (the puddles) mirrors.
    out.film_rough = mix(mix(0.16, 0.09, streak), 0.24, top);
    out.film_rough = mix(out.film_rough, 0.05, drip.x);
    // Bumps smaller than a pixel widen the film's mirror, or its highlights
    // break into single bright pixels.
    out.film_rough = min(sqrt(out.film_rough * out.film_rough + 0.5 * normal_px * normal_px), 0.6);

    // Water levels the small bumps under it, more on top than on a wall.
    var n = normalize(mix(shade_normal, geom_normal, wet * mix(0.45 + 0.3 * streak, 0.6, top)));
    // A drop bulges out of the wall.
    if drip.x > 0.01 {
        n = normalize(n + vec3<f32>(0.0, drip.y * 0.6, 0.0));
    }
    // Drops landing on the ground's film make small rings.
    let ring_near = (1.0 - smoothstep(WET_DROPS_FAR * 0.5, WET_DROPS_FAR, cam_d)) * top * wet;
    if ring_near > 0.01 {
        let drops = rain_map::drops_now(rain_map_params, weather.rain.xy);
        let r1 = rain_ripples::ring_layer(world_pos.xz * 5.5, globals.time * 1.7, 2.3, drops);
        let r2 = rain_ripples::ring_layer(world_pos.xz * 7.9 + vec2<f32>(3.1, 7.7), globals.time * 1.9, 8.1, drops);
        let rip = (r1 + r2 * 0.8) * ring_near;
        n = normalize(n + vec3<f32>(rip.x, 0.0, rip.y) * 0.09);
        // The ring's crest catches less of the room's light than the flat
        // film, so it also shows where no light shines in it.
        out.colour = out.colour * (1.0 - 0.22 * min(length(rip), 1.0));
    }
    out.normal = n;
    return out;
}
}

@if(WET_SURFACE) {
// How strongly a surface asks the reflections pass to reflect, from its
// `_rm` map or its roughness alone.
fn plain_reflection(pbr: PbrProps) -> f32 {
    if (params.flags & HAS_PBR_RM) != 0u || pbr.shiny > 0.22 || pbr.metalness > 0.25 {
        return clamp(max(pbr.shiny, pbr.metalness * 0.85), 0.0, 1.0);
    } else if pbr.roughness < 0.34 {
        return clamp((0.34 - pbr.roughness) * 1.45, 0.0, 0.36);
    }
    return 0.0;
}
}

// A small floor contact for the fixed patrons. Moving actors use the
// engine's regular lighting. Group by frontage to bound per-pixel work.
fn stall_contact(xy:vec2<f32>) -> f32 {
    var d2=9.0;
    if xy.x>68.0 && xy.x<85.0 && xy.y>107.0 && xy.y<112.0 {
        {let v=xy-vec2<f32>(75.2200,108.8200); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(76.1500,108.5100); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(72.5800,108.3500); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(73.3200,109.1000); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(78.4300,109.3600); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(81.2700,110.4520); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(82.6757,110.4539); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(82.1000,109.5700); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(70.1100,109.3500); d2=min(d2,dot(v,v));}
    }
    if xy.x>75.0 && xy.x<84.0 && xy.y>83.0 && xy.y<88.0 {
        {let v=xy-vec2<f32>(77.8800,84.7480); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(79.2081,84.7442); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(78.3600,86.5700); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(81.8700,85.3100); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(82.8000,86.1300); d2=min(d2,dot(v,v));}
    }
    if xy.x>100.0 && xy.x<115.0 && xy.y>107.0 && xy.y<112.0 {
        {let v=xy-vec2<f32>(109.4500,108.9700); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(108.4300,108.4700); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(112.7000,109.4800); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(113.2300,109.7800); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(102.4943,110.4539); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(103.6400,109.6100); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(104.6700,109.8100); d2=min(d2,dot(v,v));}
    }
    if xy.x>102.0 && xy.x<108.0 && xy.y>83.0 && xy.y<87.0 {
        {let v=xy-vec2<f32>(105.6946,84.7268); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(105.0300,85.5900); d2=min(d2,dot(v,v));}
    }
    if xy.x>179.0 && xy.x<195.0 && xy.y>77.0 && xy.y<80.0 {
        {let v=xy-vec2<f32>(182.1200,78.0500); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(181.3700,78.2300); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(193.5300,78.1200); d2=min(d2,dot(v,v));}
        {let v=xy-vec2<f32>(192.4000,78.6200); d2=min(d2,dot(v,v));}
    }
    return 1.0-0.50*exp(-10.0*d2)-0.16*exp(-2.5*d2);
}

// Apartment lighting in metres. Local Y points toward the window and
// local Z points up. Ray queries and DDGI both take world coordinates.
fn bay_world(d: vec3<f32>) -> vec3<f32> {
    return vec3<f32>((d.x-d.y)*.70710678, d.z, -(d.x+d.y)*.70710678);
}

fn bay_enabled() -> bool {
    return (lights.enhanced & RADIANCE_BIT) != 0u;
}

fn bay_traced() -> bool {
@if(RAY_QUERIES) {
    return shadows.rays != 0u;
}
@if(!RAY_QUERIES) {
    return false;
}
}

// First opaque surface along the ray, in metres. Ray starts are lifted
// off the receiving surface by the caller. No stochastic input without RT.
fn bay_hit(p: vec3<f32>, dir: vec3<f32>, reach: f32, actors: bool) -> f32 {
    return surface_hit(p,bay_world(dir),reach,actors);
}

fn surface_hit(p: vec3<f32>, dir: vec3<f32>, reach: f32, actors: bool) -> f32 {
@if(RAY_QUERIES) {
    var query: ray_query;
    if shadows.rays != 0u && reach > .01 {
        let mask = RAY_ROOM_DOORS | RAY_PROPS | select(0u, RAY_CHARS, actors);
        rayQueryInitialize(&query, scene_rays, RayDesc(RAY_FLAG_FORCE_OPAQUE, mask, .006, reach, p, dir));
        _ = rayQueryProceed(&query);
        let hit = rayQueryGetCommittedIntersection(&query);
        if hit.kind != RAY_QUERY_INTERSECTION_NONE { return hit.t; }
    }
}
    return reach;
}

fn bay_bounce(p: vec3<f32>, n: vec3<f32>, eye: vec3<f32>) -> vec3<f32> {
@if(RAY_QUERIES) {
    if (lights.enhanced & RT_GI_BIT) != 0u {
        let gi = ddgi_sample(p, bay_world(n), bay_world(eye), false);
        // Faded probe coverage near a cascade edge must not erase the fill.
        return clamp(gi.rgb, vec3<f32>(0.), vec3<f32>(.75))*gi.w;
    }
}
    return vec3<f32>(0.);
}

fn bay_jitter() -> vec2<f32> {
@if(RAY_QUERIES) {
    if shadows.rays != 0u { return ray_noise().xy; }
}
    return vec2<f32>(.5);
}

fn bay_reflections() -> bool {
    return (lights.enhanced & RT_REFLECTIONS_BIT) != 0u;
}


fn concourse_noise(q: vec2<f32>) -> f32 {
    let cell = floor(q);
    let w = smoothstep(vec2<f32>(0.0),vec2<f32>(1.0),fract(q));
    let x = cell.x + vec4<f32>(0.0,1.0,0.0,1.0);
    let y = cell.y + vec4<f32>(0.0,0.0,1.0,1.0);
    let a = fract(x*0.1031+y*0.1379);
    let h = fract(a*(a+33.33)*(a+7.01));
    return mix(mix(h.x,h.y,w.x),mix(h.z,h.w,w.x),w.y);
}


// Local coordinates in metres, with +Y towards the bay window.
fn haven_vector(v:vec3<f32>) -> vec3<f32> {
    return vec3<f32>((v.x-v.z)*0.70710678,(-v.x-v.z)*0.70710678,v.y);
}
// Distances to a projected animated capsule on the apartment floor.
// Project onto the inside edge of the rounded opening. Both the room and
// the character pass use the same sill, mullions and apparent sun radius.
fn bay_pane(at: vec2<f32>, blur: f32) -> f32 {
    let d = abs(at-vec2<f32>(0.,2.31))-vec2<f32>(4.75,.68);
    let edge = length(max(d,vec2<f32>(0.)))+min(max(d.x,d.y),0.)-.8;
    let bar = abs(abs(at.x)-4.);
    return (1.-smoothstep(-blur,blur,edge))*smoothstep(.038-blur,.038+blur,bar);
}

fn bay_sun(p: vec3<f32>, q: vec3<f32>, normal: vec3<f32>, actors: bool) -> f32 {
    let depth = 14.27-q.y;
    if depth <= .01 { return 0.; }
    let direction = vec3<f32>(-.232,1.,.128);
    let pane = bay_pane(q.xz+direction.xz*depth,.025+.009*depth);
    if pane <= .001 || !bay_traced() { return pane; }
    // Sample a pair of opposite points on the solar disc. Leave the frame
    // itself to bay_pane so that its edge remains stable at a distance.
    let r = bay_jitter();
    let angle = 6.2831853*r.x;
    let delta = vec3<f32>(cos(angle),0.,sin(angle))*sqrt(r.y)*.013;
    let origin = p+bay_world(normal)*.013;
    let reach = max(.012,(depth-.18)*length(direction));
    let a = bay_hit(origin,normalize(direction+delta),reach,actors);
    let b = bay_hit(origin,normalize(direction-delta),reach,actors);
    return pane*(select(0.,.5,a>=reach)+select(0.,.5,b>=reach));
}

fn bay_contact(p: vec3<f32>, n: vec3<f32>) -> f32 {
    if !bay_traced() { return 1.; }
    let axis = select(vec3<f32>(0.,0.,1.),vec3<f32>(1.,0.,0.),abs(n.z)>.9);
    let t = normalize(cross(n,axis));
    let b = cross(n,t);
    let angle = bay_jitter().y*1.5707963;
    let u = t*cos(angle)+b*sin(angle);
    let v = b*cos(angle)-t*sin(angle);
    let origin = p+bay_world(n)*.012;
    var blocked = 0.;
    for (var i=0u; i<4u; i++) {
        let side = select(u,v,i>=2u)*select(-1.,1.,(i&1u)==0u);
        let hit = bay_hit(origin,.64*n+.768375*side,.83,true);
        blocked += 1.-smoothstep(.015,.83,hit);
    }
    return 1.-.133*blocked;
}

// The nearest point on each continuous rail gives a line highlight.
// The small lamps fade by squared distance, with a finite source radius.
fn bay_fixtures(q: vec3<f32>, n: vec3<f32>, refl: vec3<f32>, polish: f32) -> vec3<f32> {
    var sum = vec3<f32>(0.);
    // Only the work lamp and the occupied bunk still have power.
    for (var i=0u; i<2u; i++) {
        let source = select(vec3<f32>(-.27,12.5,1.33),vec3<f32>(10.61,5.33,1.65),i==1u);
        let power = select(vec3<f32>(.42,.69,.87),vec3<f32>(.63,.275,.09),i==1u);
        let delta = source-q;
        let d2 = dot(delta,delta);
        let dir = delta*inverseSqrt(max(.0001,d2));
        let angular = .12+.88*max(0.,dot(n,dir));
        let highlight = pow(clamp(dot(dir,refl),0.,1.),mix(12.,72.,polish));
        sum += (angular+polish*highlight*1.6)*power/(.29+d2);
    }
    return sum;
}

// Integrate through the lit portion of the view segment, clipped to the
// apartment. Only the projected opening shapes the scattering volume.
fn bay_air(q: vec3<f32>, ray: vec3<f32>, distance: f32) -> vec3<f32> {
    let along = max(0.,dot(ray,normalize(vec3<f32>(-.232,1.,.128))));
    let reach = min(19.,distance);
    var weight = 0.;
    for (var i=0u;i<10u;i++) {
        let at = q-ray*((f32(i)+.5)*reach*.1);
        let depth = 14.27-at.y;
        let beam = bay_pane(at.xz+vec2<f32>(-.232,.128)*depth,.12+.01*max(0.,depth));
        weight += beam*smoothstep(.6,1.2,at.y)*smoothstep(0.,.6,depth);
    }
    return vec3<f32>(1.,.525,.25)*(.0019+.011*pow(along,9.))*weight*reach*.1;
}

// The skyline is a backdrop, outside the room shadow structure. Approximate
// the nearest tapered towers in haven.py with their rounded profiles. The
// footprint widens with distance to the reflected object.
fn bay_skyline(q: vec3<f32>, r: vec3<f32>) -> f32 {
    let towers = array<vec4<f32>,6>(
        vec4<f32>(-11.,29.,2.05,5.92),vec4<f32>(7.,34.,2.29,3.71),
        vec4<f32>(-1.4,44.,1.77,6.69),vec4<f32>(16.,31.,1.92,4.),
        vec4<f32>(-15.,39.,1.88,6.65),vec4<f32>(-2.1,29.,.90,3.7));
    var silhouette = 0.;
    for (var i=0u; i<6u; i++) {
        let tower = towers[i];
        let depth = (tower.y-q.y)/max(.01,r.y);
        let point = q.xz+depth*r.xz;
        let offset = (point.x-tower.x)/tower.z;
        let height = max(0.,point.y/tower.w);
        let shape = offset*offset+height*height*height;
        let blur = .033*depth/tower.z;
        silhouette = max(silhouette,1.-smoothstep(1.-blur,1.+blur,shape));
    }
    return silhouette;
}

// A glossy ray sees the window only if it reaches the pane. Projected
// trim and luminaires give the reflection a stable shape below pixel size.
fn bay_gloss(p: vec3<f32>, q: vec3<f32>, r: vec3<f32>, sun: vec3<f32>, grazing: f32) -> vec3<f32> {
    if r.z<=.01 { return vec3<f32>(0.); }
    let forward = max(.001,r.y);
    let depth = (14.27-q.y)/forward;
    let pane = q.xz+r.xz*depth;
    let reveal = bay_pane(pane,.083+.034*abs(depth))*smoothstep(.01,.35,r.y);
    let plane = (2.94-q.z)/r.z;
    let rail = q.xy+r.xy*plane;
    let width = .083+.019*plane;
    let path = abs(abs(rail.x)-5.73)/width;
    let line = exp(-path*path)*smoothstep(.3,1.,rail.y)*(1.-smoothstep(13.5,14.3,rail.y));
    var transmission = 1.;
    if bay_traced() && bay_reflections() {
        let blur = (bay_jitter()-.5)*.042;
        let reflected = normalize(r+vec3<f32>(blur.x,0.,blur.y));
        let reach = clamp(min(depth,plane),.02,24.);
        let hit = bay_hit(p+vec3<f32>(0.,.018,0.),reflected,reach,true);
        transmission = .08+.92*smoothstep(.84,1.,hit/reach);
    }
    let highlight = pow(max(0.,dot(r,sun)),155.);
    var sky = mix(vec3<f32>(1.,.501,.31),vec3<f32>(.48,.393,.90),smoothstep(.65,3.8,pane.y));
    if reveal>0. { sky = mix(sky,vec3<f32>(.14,.105,.18),bay_skyline(q,r)*.86); }
    return transmission*(.04+.22*grazing)*(reveal*(sky+vec3<f32>(2.15,1.08,.46)*highlight)
        +vec3<f32>(1.,.55,.24)*line*.08);
}

fn lumen_distance(a:vec2<f32>, b:vec2<f32>) -> f32 {
    let ab=b-a;
    return length(a + ab*clamp(-dot(a,ab)/max(1.0e-6,dot(ab,ab)),0.,1.));
}
fn lumen_floor(p:vec3<f32>, refl:vec3<f32>, direct:f32) -> f32 {
    var shade = 0.;
    let sun=vec2<f32>(-.232,1.)/.128;
    let mirror=refl.xy/max(.22,refl.z);
    for(var i=0u;i<min(shadows.count,CASTERS);i++) {
        let actor=caster_at(i);
        let c=haven_vector(actor.sphere.xyz-p);
        let r=actor.sphere.w;
        if abs(c.x) > r+3.6 || c.y < -r-3. || c.y>r+9. {continue;}
        let stop=capsules_end(actor.lights.y,actor.lights.z);
        for(var j=actor.lights.y;j<stop;j++) {
            let limb=capsule_at(j);
            let a=haven_vector(limb.a.xyz-p);
            let b=haven_vector(limb.b.xyz-p);
            let height=max(0.,min(a.z,b.z)-limb.a.w);
            let d=lumen_distance(a.xy,b.xy)-limb.a.w;
            let contact=(1.-smoothstep(-.023,.34,d))*exp(-height*4.8);
            let penumbra=.074+height*.31;
            let ds=lumen_distance(a.xy-sun*a.z,b.xy-sun*b.z)-limb.a.w;
            let cast_shadow=(1.-smoothstep(-.065,penumbra,ds))*direct;
            let dm=lumen_distance(a.xy-mirror*a.z,b.xy-mirror*b.z)-limb.a.w;
            let shadow_image=1.-smoothstep(-.05,.161+height*.29,dm);
            shade=max(shade,.56*contact+.41*cast_shadow+.22*shadow_image);
        }
    }
    return 1.-min(shade,.78);
}

// A dielectric lobe with Schlick Fresnel and a height-correlated
// visibility approximation. Inputs and output are linear radiance.
fn lumen_spec(n:vec3<f32>,v:vec3<f32>,l:vec3<f32>,rough:f32,f0:f32)->f32 {
    let h=safe_normalize(l+v,n);
    let nv=clamp(dot(n,v),.04,1.);
    let nl=clamp(dot(n,l),.0,1.);
    let nh=clamp(dot(n,h),0.,1.);
    let a=rough*rough;
    let d=1.+nh*nh*(a*a-1.);
    let f=f0+(1.-f0)*pow(1.-clamp(dot(v,h),0.,1.),5.);
    let vis=.5/max(.001,mix(2.*nv*nl,nv+nl,a));
    return min(2.3,f*vis*nl*a*a/(3.14159*d*d));
}

// Pixel footprint in texture space and gradients on the animated surface.
// Taken before fragment divergence. These also work for mirrored UV islands.
struct PortraitGradients {
    dx: vec3<f32>,
    dy: vec3<f32>,
    uv_dx: vec2<f32>,
    uv_dy: vec2<f32>,
    across: vec2<f32>,
}

fn essence_normal(g:PortraitGradients,n:vec3<f32>,slope:vec2<f32>)->vec3<f32> {
    let a=cross(g.dy,n);
    let b=cross(n,g.dx);
    let u=a*g.uv_dx.x+b*g.uv_dy.x;
    let v=a*g.uv_dx.y+b*g.uv_dy.y;
    let scale=inverseSqrt(max(1e-20,max(dot(u,u),dot(v,v))));
    return safe_normalize(n-(u*slope.x+v*slope.y)*scale,n);
}


fn lumen_portrait(pos:vec3<f32>,normal:vec3<f32>,eye:vec3<f32>,uv:vec2<f32>,
                    pigment:vec3<f32>,tag:vec3<f32>,old:vec3<f32>,lod:f32,g:PortraitGradients)->vec3<f32> {
    // Essence uses a second range of the same per-vertex material codes.
    let essence=tag.g < -40.;
    let material_tag=tag+vec3<f32>(0.,select(0.,32.,essence),0.);
    let q=haven_vector(pos-vec3<f32>(90.75,0.,-134.25));
    if q.y<.56 || q.y>14.6 || abs(q.x)>11.6 || q.z>4.9 || q.z<-.15 { return old; }
    let v=haven_vector(eye);
    let reference=haven_vector(normal);
    let head_a=abs(material_tag.g+22.)<.58;
    let head_b=abs(material_tag.g+24.)<.58;
    let head=head_a || head_b;
    let iris_a=abs(material_tag.g+26.)<.25;
    let iris_b=abs(material_tag.g+28.)<.25;
    let cornea=iris_a || iris_b;
    let face=head || abs(material_tag.g+11.)<.4;
    let eye_surface=cornea || abs(material_tag.g+12.)<.4;
    let hair=abs(material_tag.g+13.)<.4;
    let facing=abs(material_tag.g+20.)<.4 || abs(material_tag.g+21.)<.4;
    let vest_body=abs(material_tag.g+29.)<.4;
    let gloved=abs(material_tag.g+32.)<.4;
    let bare=abs(material_tag.g+34.)<.4;
    let hand_weight=select(0.,clamp((-material_tag.g-select(32.,34.,bare))*4.,0.,1.),gloved || bare);
    let tailored=vest_body || abs(material_tag.g+30.)<.4 || gloved;
    let cloth=abs(material_tag.g+14.)<.4 || tailored || bare || facing;
    // Hair uses head UVs. Its fibre coordinates are carried in red and blue.
    let lock=abs(material_tag.g+16.)<.4;
    let piping=abs(material_tag.g+17.)<.4;
    let welt=abs(material_tag.g+18.)<.4;
    let fitting=abs(material_tag.g+19.)<.4;
    let layered=material_tag.g< -15.5 && material_tag.g> -19.5;
    // Keep the masks in the moving mesh, including during a turn or blink.
    let x=select(0.,abs(material_tag.g+select(24.,22.,head_a))*200.,head);
    let z=select(0.,material_tag.b*1000.,head);
    let front=select(0.,smoothstep(.376,.422,material_tag.r),head);
    let mouth_z=select(1620.,1628.5,head_a);
    let mouth_w=select(30.,27.,head_a);
    let mouth_x=x/mouth_w;
    let lip_y=z-mouth_z-select(-.88,1.16,head_a)*mouth_x*mouth_x;
    let corners=(1.-smoothstep(.58,1.05,mouth_x))*front;
    let lip_line=corners*exp(-lip_y*lip_y*.43);
    let lip=corners*(1.-smoothstep(3.,9.4,abs(lip_y-.5)));
    let lower_lip=corners*exp(-.081*(lip_y-4.5)*(lip_y-4.5));
    let lid_z=select(1556.,1558.,head_a);
    let socket_dist=vec2<f32>((x-28.)/18.,(z-lid_z)/10.8);
    let socket=front*exp(-dot(socket_dist,socket_dist));
    let cheek_delta=vec2<f32>((x-37.)/17.,(z-1584.)/14.);
    let cheek=front*exp(-dot(cheek_delta,cheek_delta));
    let brow_delta=vec2<f32>((x-28.)/20.,(z-1541.)/4.6);
    let brow=front*exp(-dot(brow_delta,brow_delta));
    let strip=select(uv,material_tag.rb,lock);
    let ridge=max(0.,4.*strip.x*(1.-strip.x));
    let thread=abs(fract(uv.y*173.)-.5);
    let stitch=(1.-smoothstep(.24,.401,thread))*(1.-smoothstep(.025,.091,abs(abs(uv.x-.5)-.286)));
    let lock_uv=vec2<f32>(strip.x*10.+sin(strip.y*51.+strip.x*7.)*.23,strip.y*5.2);
    let strand=concourse_noise(lock_uv)*.6+concourse_noise(lock_uv*vec2<f32>(2.1,1.31))*.4;
    var colour=max(pigment,vec3<f32>(0.));
    if piping || welt {
        let thread_colour=select(vec3<f32>(.207,.175,.155),vec3<f32>(.534,.252,.093),welt);
        colour=thread_colour*material_tag.r*(.53+.49*ridge)+vec3<f32>(.224,.179,.127)*stitch;
    } else if fitting {
        colour=vec3<f32>(.477,.364,.259)*material_tag.r*(.57+.56*ridge);
    }
    let value=dot(colour,LUMA);
    let skin_tone=smoothstep(.031,.122,colour.r-colour.b)*smoothstep(.099,.31,value);
    let flesh=skin_tone*(1.-smoothstep(.18,.39,colour.r-colour.g));
    var skin=mix(select(select(0.,flesh,cloth),smoothstep(.052,.186,value),face),
        select(0.,1.,bare),hand_weight);
    if essence && cloth {
        // Carth's upper arm and hand share a mesh. The jacket's warm
        // leather panels can otherwise be mistaken for skin.
        skin=select(0.,1.,bare);
    }
    let fibre=select(0.,1.-skin,cloth);
    let dark_hair=1.-smoothstep(.085,.265,value);
    let hairline=select(0.,max(1.-smoothstep(1495.,1529.,z),1.-smoothstep(.206,.342,material_tag.r)),head);
    let crown=select(0.,1.-smoothstep(1481.,1508.,z),head);
    let scalp=select(max(crown,select(0.,dark_hair*hairline,head)),1.,hair || lock);
    let resolved=1.-smoothstep(.5,3.4,lod);
    let fine=concourse_noise(uv*1560.)-.5;
    let medium=concourse_noise(uv*489.)-.5;
    let twill=sin(uv.x*2406.+sin(uv.y*2511.)*1.4)*cos(uv.y*2650.);
    let fibres=concourse_noise(uv*vec2<f32>(750.,57.))-.5;
    let detail=(.041*fine+.025*medium+fibre*(.09*twill+.074*medium)+scalp*.173*fibres)*resolved;
    // A small texture-locked slope breaks up broad highlights on cloth.
    let up=select(vec3<f32>(0.,0.,1.),vec3<f32>(1.,0.,0.),abs(reference.z)>.96);
    let u_dir=normalize(cross(up,reference));
    let v_dir=cross(reference,u_dir);
    let bump=(u_dir*(fine+.41*fibres)+v_dir*(medium+.38*twill))*resolved;
    var n=normalize(reference+bump*select(.088*skin+.162*fibre+.109*scalp,0.,eye_surface || layered));
    // Low-pass the painted highlights under raised strands. The fine
    // variation on the strand follows its length instead of crossing it.
    let mip=select(clamp(lod+1.28,1.28,5.),clamp(lod+1.,4.6,6.),lock);
    let soft=textureSampleLevel(base_texture,base_sampler,uv,mip).rgb;
    let warmth=vec3<f32>(1.,.938,.935);
    let tone=mix(colour,vec3<f32>(value),.062+.062*skin);
    let tinted=mix(tone,tone*warmth,cheek);
    let lip_tone=mix(tinted,tinted*vec3<f32>(1.02,.867,.904),lip);
    let woven=lip_tone*(1.-.24*lip_line-.084*brow-.085*socket);
    let surface=max(vec3<f32>(0.),woven+select((colour-soft)*.225,vec3<f32>(0.),layered && !lock))*(1.+detail);
    var albedo=decode_22(surface);
    let matte=mix(.617-.119*skin-.077*lower_lip,.815,scalp);
    var rough=select(clamp(matte+.073*medium*resolved,.365,.9),.305,eye_surface);
    var specular=select(mix(.031+.012*fibre,.014,scalp),.027,eye_surface);
    var base_light=old;
    let footprint=max(length(g.uv_dx),length(g.uv_dy));
    if essence && !eye_surface && !lock {
        // Keep the broad dye and grain after individual fibres fall
        // below a pixel. Filter by UV density even on lower-res mods.
        let pores=1.-smoothstep(.31,.82,footprint*980.);
        let weave=1.-smoothstep(.22,.49,footprint*296.);
        let grain=1.-smoothstep(.4,1.12,footprint*318.);
        let fleck=concourse_noise(uv*980.)-.5;
        let grain_uv=uv*vec2<f32>(318.,242.);
        let pebble=concourse_noise(grain_uv+medium*.42)-.5;
        let pigment_shift=concourse_noise(uv*62.)-.5;
        var relief=vec2<f32>(0.);
        var dye=vec3<f32>(1.);
        if face || bare {
            let pore=(fleck-.76*max(0.,-fleck-.23))*pores;
            let flush=cheek*.045+pigment_shift*.047*grain;
            dye+=skin*(vec3<f32>(flush,-flush*.34,-flush*.54)+.115*pore+.047*pebble*grain);
            // A broader lobe on cheeks, a narrower one on lips and nose.
            let nose=front*(1.-smoothstep(6.,19.,x))*exp(-abs(z-1582.)*.039);
            rough=clamp(.552+.058*cheek-.105*nose-.16*lip+.095*pore,.36,.72);
            relief=vec2<f32>(pore,medium*grain)*skin*.125;
            if bare {
                let crease=max(0.,1.-material_tag.b)*hand_weight;
                dye*=1.-.42*crease;
                rough+=.035;
            }
        } else if cloth {
            // The warm jacket panels and glove are leather. Keep the
            // blue-grey sleeves and the dark vest matte.
            let leather=max(hand_weight,select(smoothstep(.038,.17,colour.r-colour.b),0.,vest_body));
            let yarn=uv*vec2<f32>(296.,263.)*6.2831853;
            let warp=sin(yarn.x+.4*sin(yarn.y));
            let weft=cos(yarn.y);
            let rib=sin((yarn.x-yarn.y)*.33);
            let nap=(.094*warp*weft+.048*rib)*weave;
            let hide=(pebble*.156+medium*.053)*grain;
            dye+=mix(nap,hide,leather)+.051*pigment_shift*grain;
            relief=mix(vec2<f32>(warp,weft)*weave*.118,vec2<f32>(pebble,medium)*grain*.23,leather);
            rough=mix(.754,.444,leather)+hide*.61;
            specular=mix(.026,.048,leather);
        } else if fitting || piping || welt {
            rough=select(.64,.34,fitting);
            specular=select(.031,.16,fitting);
        }
        // Most of the original painted shading is in old, so apply the
        // same modulation to both diffuse contributions, never to glints.
        n=essence_normal(g,reference,relief);
        albedo=decode_22(surface/(1.+detail))*dye;
        base_light*=dye;
    }
    let sun=normalize(vec3<f32>(-.232,1.,.128));
    let dz=14.27-q.y;
    let pane=q.x-.232*dz;
    let window_height=q.z+.128*dz;
    let open=(1.-smoothstep(5.05,5.65,abs(pane)))*smoothstep(.7,.92,window_height)*
        (1.-smoothstep(3.46,3.92,window_height))*smoothstep(.02,.19,abs(abs(pane)-4.));
    var sunset=vec3<f32>(3.1,1.67,.96)*open;
    if bay_enabled() {
        sunset=vec3<f32>(3.62,1.86,.85)*bay_sun(pos,q,reference,false);
    }
    let sky=safe_normalize(vec3<f32>(-q.x,dz,1.34),sun);
    let ceiling=safe_normalize(vec3<f32>(.0,8.1,4.62)-q,vec3<f32>(0.,0.,1.));
    let warm=vec3<f32>(1.,.765,.61);
    let window=vec3<f32>(.42,.405,.72);
    let violet=vec3<f32>(.19,.197,.33);
    let bounced=vec3<f32>(.174,.105,.092);
    let underside=mix(bounced,violet,.5+.5*n.z);
    // A wider red wrap approximates the warm diffuse terminator on skin.
    let scatter=select(vec3<f32>(.21,.094,.047),vec3<f32>(.36,.17,.098),essence)*skin;
    let radiance=underside+sunset*max(vec3<f32>(0.),(dot(n,sun)+scatter)/(1.+scatter))
        +window*(.18+.55*max(0.,dot(n,sky)))+warm*(.136+.49*max(0.,dot(n,ceiling)));
    var glint=sunset*lumen_spec(n,v,sun,rough,specular)
        +warm*lumen_spec(n,v,ceiling,rough,specular)*.76;
    var local=vec3<f32>(0.);
    // The two long luminous strips and two opposing bedside lamps.
    for(var i=0u;i<4u;i++){
        let rail=i<2u;
        let source=select(vec3<f32>(9.4,select(4.43,9.76,i==3u),1.23),
            vec3<f32>(select(-5.42,5.42,i==1u),clamp(q.y,1.,13.),2.903),rail);
        let d=source-q;
        let l=safe_normalize(d,ceiling);
        let energy=warm*select(1.24,1.915,rail)/(1.+dot(d,d)*.53);
        local+=energy*max(0.,(dot(n,l)+.16)/1.16);
        glint+=energy*lumen_spec(n,v,l,rough,specular);
    }
    if bay_enabled() {
        let indirect=bay_bounce(pos,reference,v);
        let fixtures=bay_fixtures(q,n,reflect(-v,n),.17);
        local+=indirect*.83+fixtures*.55+vec3<f32>(.141,.17,.28)*max(0.,dot(n,sky));
        base_light*=vec3<f32>(.935,.962,1.02);
    }
    let rim=pow(1.-abs(clamp(dot(n,v),-1.,1.)),3.);
    let cloth_sheen=vec3<f32>(.072,.054,.048)*rim*(fibre+.083*scalp);
    let chin=select(1.,1.-.53*smoothstep(1.455,1.56,q.z)*(1.-smoothstep(1.57,1.61,q.z)),
        cloth && skin>.31);
    let occlusion=select(material_tag.r,1.,layered || head || cornea)*mix(.25,1.,smoothstep(0.,.37,q.z))*chin;
    let key=safe_normalize(vec3<f32>(-.71,-.58,.39),ceiling);
    let bounce=vec3<f32>(.37,.316,.382)*smoothstep(-.18,.85,dot(n,key));
    let spill=vec3<f32>(1.,.531,.376)*rim*pow(max(0.,dot(n,sun)),.7)*(.037+.165*skin);
    let diffuse=albedo*(radiance+local+bounce);
    let spec=glint*select(.35,.71,eye_surface)+cloth_sheen;
    if facing {
        // Follow the underlying textile, with a folded binding, darker
        // edge turns and a row of short contrasting stitches.
        let pocket=material_tag.r>1.5;
        let u=material_tag.r-select(0.,2.,pocket);
        let h=material_tag.b;
        let edge=min(1.-u,u);
        let turn=smoothstep(.01,.11,min(h,1.-h))*smoothstep(.0,.078,edge);
        let roll=exp(-abs(h-.83)*19.)+.54*exp(-abs(h-.17)*22.);
        let shade=.43+.55*turn+.18*roll;
        let thread_x=abs(fract(u*select(24.,20.,pocket))-.5);
        let thread_y=abs(h-select(.81,.19,pocket));
        let seam=(1.-smoothstep(.24,.44,thread_x))*(1.-smoothstep(.018,.052,thread_y))*smoothstep(.048,.093,edge);
        let yarn=select(vec3<f32>(.61,.49,.34),vec3<f32>(.49,.32,.21),material_tag.g> -20.5);
        let flap=mix(old*.77+diffuse*.29,vec3<f32>(.054,.036,.028),select(.21,.094,pocket));
        let cord=vec3<f32>(.012,.008,.006)*roll;
        return (flap+cord+.052*glint+seam*yarn*.116)*shade*(.96+.062*fine+.054*twill);
    }
    if piping || welt || fitting {
        let steel=select(.099,.77,fitting);
        return diffuse*.252+glint*steel+.019*ridge*ridge*warm;
    }
    var skin_light=vec3<f32>(0.);
    if face {
        let edge_light=pow(max(0.,dot(-v,sun)),3.)*rim;
        skin_light=skin*(vec3<f32>(.33,.094,.043)*edge_light+
            vec3<f32>(.026,.021,.023)*smoothstep(-.21,.94,dot(n,key)));
    }
    if cornea {
        // A local iris on the moving eyeball keeps the original gaze.
        let radial=vec2<f32>(material_tag.r,material_tag.b-.5)*50.;
        let radius=length(radial);
        let angle=atan2(radial.y,radial.x+.00001);
        let iris_width=select(5.68,5.91,iris_a);
        let pupil=1.-smoothstep(2.08,2.61,radius);
        let iris=1.-smoothstep(iris_width-.28,iris_width+.24,radius);
        let ring=1.-smoothstep(.17,.88,abs(radius-iris_width+.56));
        let spokes=concourse_noise(normalize(radial+vec2<f32>(.0001,.0))*29.+radius*.31);
        let iris_base=select(vec3<f32>(.172,.107,.046),vec3<f32>(.121,.058,.032),iris_a);
        let stroma=iris_base*(.56+.61*spokes+.13*sin(69.*angle+radius))*(1.-ring*.74);
        let pigment_eye=mix(stroma,vec3<f32>(.009,.006,.006),pupil);
        let sclera=mix(albedo,vec3<f32>(.507,.456,.42),.49);
        let iris_diffuse=mix(sclera,pigment_eye,iris);
        let key_glint=pow(clamp(dot(n,safe_normalize(v+vec3<f32>(-.32,.035,.271),v)),0.,1.),462.);
        let ambient_eye=clamp(.74+.18*dot(n,sky)+.09*n.z,.44,1.);
        if essence {
            // Rounded tear film over the iris. The catchlight moves with
            // the view, and falls away as the eye turns from the window.
            // The original eye mesh is almost flat. Approximate the curved
            // lens over the moving iris in its own millimetre coordinates.
            let offset=vec2<f32>(1.48+1.2*dot(v,key),1.64+1.7*v.z);
            let spot=(radial-offset)/vec2<f32>(.79,.61);
            let wet=exp(-dot(spot,spot))*(.57+.43*max(0.,dot(n,sky)));
            let strip_light=pow(clamp(dot(n,safe_normalize(v+ceiling,v)),0.,1.),260.);
            let film=vec3<f32>(.58,.61,.72)*wet+warm*.19*strip_light;
            let inner=iris*(1.-pupil)*(1.-ring)*smoothstep(-3.,4.,-radial.y);
            let iris_light=iris_diffuse*(1.18+inner*1.32);
            return iris_light*ambient_eye*(.219*(radiance+.49*local+bounce)+.154)
                +glint*.039+film+vec3<f32>(.35,.33,.31)*key_glint;
        }
        return iris_diffuse*ambient_eye*(.198*(radiance+.49*local+bounce)+.136)
            +glint*.027+vec3<f32>(.61,.608,.599)*key_glint;
    }
    if eye_surface {
        skin_light=glint*.02;
    }
    // Bind-space creases track the sculpted ear bowl and sides of the nose.
    let ear_v=(z-select(1566.,1570.,head_a))/select(24.,27.,head_a);
    let ear_u=((material_tag.r-.25)*500.+select(-.2,26.,head_a)-4.2*ear_v)/select(15.,16.8,head_a);
    let ear_p=vec2<f32>(ear_u,ear_v);
    let ear_mask=smoothstep(64.,73.,x)*(1.-smoothstep(.91,1.14,length(ear_p)));
    let hollow=(ear_p-vec2<f32>(.13,.01))/vec2<f32>(.39,.41);
    let bowl=ear_mask*exp(-dot(hollow,hollow));
    let tip_z=select(1588.,1591.,head_a);
    let alar=vec2<f32>((x-16.6)/3.5,(z-tip_z-7.5)/6.4);
    let nostril=vec2<f32>((x-7.1)/3.2,(z-tip_z-9.)/2.7);
    let crease=front*(.14*exp(-dot(alar,alar))+.32*exp(-dot(nostril,nostril)));
    let face_shadow=1.-.24*socket-.108*brow-.18*lip_line-.22*bowl-crease;
    let lips=lower_lip*vec3<f32>(.010,.006,.005)*max(0.,dot(n,key));
    let shaped=(base_light*.861+(diffuse*.268+spec)*occlusion+spill+skin_light+lips)*face_shadow;
    if hand_weight>0. {
        // Keep the painted glove panels and skin tones. Joint relief travels
        // with the bones, including the shadow under each knuckle.
        let joint=clamp(material_tag.b-1.,-.56,.41);
        let grazing=pow(1.-abs(clamp(dot(n,v),-1.,1.)),2.);
        let hand_rim=select(vec3<f32>(.019,.017,.014),vec3<f32>(.029,.013,.008),bare)
            *grazing*(.18+.82*max(0.,dot(n,ceiling)));
        let finger_light=(base_light*.614+(diffuse*.436+spec*.61)*occlusion+hand_rim)
            *(1.+joint*.54);
        return mix(shaped,finger_light,hand_weight);
    }
    if tailored {
        // Cloth folds are measured on the rig. The troughs receive less
        // fill light, while the ridges pick up the ceiling and window.
        let amount=clamp(abs(material_tag.b-1.)*5.,0.,1.);
        let fold=clamp(material_tag.b-1.,-.8,.8);
        let nap=select(.018,.032,vest_body);
        let edge=pow(1.-abs(clamp(dot(n,v),-1.,1.)),2.0);
        let velvet=vec3<f32>(1.,.854,.733)*nap*edge*(.22+.78*max(0.,dot(n,ceiling)));
        let hem_light=.92+.20*max(0.,dot(n,ceiling))+.17*fold;
        let bounce_light=select(vec3<f32>(.004,.003,.003),vec3<f32>(.009,.007,.006),vest_body);
        let finished=(base_light*.64+(diffuse*.425+spec*.79)*occlusion+velvet+bounce_light*max(0.,dot(n,key)))*hem_light;
        return mix(shaped,finished,amount);
    }
    var hair_colour=albedo;
    var hair_fill=old*.254;
    if lock {
        let tint=soft*min(1.,.114/max(.001,dot(soft,LUMA)));
        hair_colour=decode_22(mix(tint,vec3<f32>(dot(tint,LUMA)),.12));
        hair_fill=.037*old+hair_colour*.109;
    }
    var raw_hair=hair_fill+hair_colour*(.164*radiance+.083*local+.143)+glint*.016+spill*.041;
    if essence && lock {
        // Follow a line of constant ribbon width along the hair. A soft,
        // tinted sheen leaves the roots and outer edges close to the scalp.
        let axis=safe_normalize(g.dx*g.across.y-g.dy*g.across.x,v_dir);
        let along=dot(axis,safe_normalize(ceiling+v,n));
        let band=exp(-22.*along*along)*max(0.,dot(n,ceiling));
        raw_hair+=warm*.009*band*ridge*(.52+.88*strand);
    }
    // Same absorption and lighting on both layers. Narrow strands
    // modulate luminance gently, fading to the root colour at the edges.
    let visible=select(1.,1.-smoothstep(.018,.066,length(g.across)),essence);
    let filament=select(1.,1.+ridge*(.028+visible*1.01*(strand-.5)),lock);
    let base_hair=raw_hair*filament/(1.+raw_hair*9.);
    return max(vec3<f32>(0.),mix(shaped,base_hair,scalp));
}
// The rear of each residence meets a different part of the old exterior
// shell. Intersect the view ray with three ranks of tapering towers beyond
// the glass, without placing geometry through an adjacent room.
fn residence_sky(q:vec3<f32>, ray:vec3<f32>, sun:vec3<f32>, seed:f32) -> vec3<f32> {
    let amber = vec3<f32>(1.,.61,.31);
    let a = max(0.,dot(ray,sun));
    let plane = vec2<f32>(atan2(ray.x,ray.y)*4.6+seed,ray.z*13.);
    let noise = concourse_noise(plane)*.48+concourse_noise(plane*2.3)*.29+
                concourse_noise(plane*5.2)*.14+concourse_noise(plane*14.)*.09;
    let cloud = smoothstep(.24,.70,noise);
    let air = mix(vec3<f32>(.97,.54,.38),vec3<f32>(.32,.24,.53),smoothstep(-.06,.33,ray.z));
    var sky = air*(1.12-.54*cloud)+vec3<f32>(.14,.086,.185)*cloud;
    sky += amber*(.18*exp(-abs(noise-.39)*24.)+3.5*pow(a,6900.));
    for (var i=0u; i<3u; i++) {
        let j = f32(i);
        let spacing = 6.8-.95*j;
        let depth = 78.-24.*j;
        let t = (depth-q.y)/max(.015,ray.y);
        let hit = q.xz+ray.xz*t;
        let col = hit.x/spacing+seed+j*.43;
        let id = vec2<f32>(floor(col),7.*j+seed);
        let rnd = concourse_noise(id*17.913);
        let h = (depth-13.)*(.063+.223*rnd)+1.24;
        let width = spacing*(.266+.156*concourse_noise(id*5.1));
        let u = (fract(col)-.5)*spacing/width;
        let z = max(0.,hit.y/h);
        let r = 1.-z*z*z;
        let shape = r-u*u;
        if shape>0. && (i!=2u || abs(hit.x+3.9)>3.) {
            let front = sqrt(shape);
            let theta = atan2(u,front)+z*z*1.76+5.*rnd;
            let wrap = fract(theta*.31831);
            let normal = normalize(vec3<f32>(u,-front,1.5*z*z*width/h));
            let rim = pow(1.-abs(clamp(dot(normal,ray),-1.,1.)),2.);
            let rv = reflect(ray,normal);
            let gloss = pow(max(0.,dot(rv,sun)),26.);
            let uv = vec2<f32>(theta*width,hit.y-front*.25);
            let seam = abs(fract(uv*vec2<f32>(1.,.59)+.5)-.5);
            let tile = smoothstep(.003,.029,min(seam.x,seam.y));
            let lit = step(.62,concourse_noise(floor(uv*vec2<f32>(3.1,2.1))*6.21));
            let glass = .5+.5*cos(uv.y*14.);
            var body = vec3<f32>(.27,.20,.29)*(.71+.41*rnd)*(.75+.25*tile);
            body += vec3<f32>(.44,.40,.70)*rim+amber*(.21*exp(-abs(rv.z-.08)*6.)+.89*gloss);
            if wrap<.17 { body = vec3<f32>(.094,.07,.134)+amber*(.12*gloss+glass*lit*.77); }
            if abs(wrap-.17)<.007 { body += amber*.57; }
            let haze = .12+.18*(2.-j);
            sky = mix(sky,mix(body,air,haze),smoothstep(0.,.019,shape));
        }
    }
    return sky + amber*(.25*pow(a,38.)+.49*pow(a,395.));
}

// Work in the same right, forward, up coordinates as the hideout. The
// normal and the shadow ray rotate with the flat around the hallway.
fn residence_light(p:vec3<f32>, n:vec3<f32>, ray:vec3<f32>, packed:vec3<f32>, dist:f32) -> vec3<f32> {
    let xy = vec2<f32>(p.x,-p.z)-112.5;
    let sector = round(atan2(xy.y,xy.x)*1.273239545);
    let a = sector*.7853981634;
    let forward = vec3<f32>(cos(a),0.,-sin(a));
    let right = vec3<f32>(sin(a),0.,cos(a));
    let axes = mat3x3<f32>(right,forward,vec3<f32>(0.,1.,0.));
    let q = vec3<f32>(dot(xy,vec2<f32>(sin(a),-cos(a))),dot(xy,vec2<f32>(cos(a),sin(a)))-30.76,p.y);
    let v = ray*axes;
    let m = n*axes;
    let r = reflect(v,m);
    let code = -packed.x-1.;
    let kind = floor((code+.3)*.5);
    let base = vec3<f32>(code-2.*kind,packed.yz);
    let sun = normalize(vec3<f32>(-.232,1.,.128));
    if kind>15.5 { return residence_sky(q,v,sun,base.x*17.); }
    if kind>13.5 && kind<14.5 { return base*1.48; }
    let floor_mat = kind>12.5 && kind<13.5;
    let cloth = kind>11.5 && kind<12.5;
    let depth = 14.27-q.y;
    let aperture = q.xz+vec2<f32>(-.232,.128)*depth;
    let blur = .025+.01*max(0.,depth);
    var beam = bay_pane(aperture,blur)*(1.-smoothstep(4.61,4.85,abs(aperture.x)));
    if beam>.001 && bay_traced() {
        let jitter = (bay_jitter()-.5)*.024;
        let dir = normalize(sun+vec3<f32>(jitter.x,0.,jitter.y));
        let reach = max(.02,(depth-.24)*1.034);
        let t = surface_hit(p+.014*n,axes*dir,reach,true);
        beam *= step(reach,t);
    }
    let ao = bay_contact(p,haven_vector(n));
    let indirect = bay_bounce(p,haven_vector(n),haven_vector(-ray));
    let uv = select(vec2<f32>(q.x+.787*q.y,q.z+.13*q.y),q.xy,abs(m.z)>.94);
    let coarse = concourse_noise(uv*3.6);
    let fine = concourse_noise(uv*vec2<f32>(59.,87.));
    let brush = concourse_noise(uv*vec2<f32>(4.1,147.));
    let grain = .90+.086*coarse+.052*fine+.062*brush;
    let grazing = pow(1.-abs(clamp(dot(m,v),-1.,1.)),3.);
    let amber = vec3<f32>(1.,.52,.22);
    let plum = vec3<f32>(.46,.36,.69);
    let facing = max(0.,dot(m,sun));
    let sky = max(0.,dot(m,normalize(vec3<f32>(-q.x,depth,2.31-q.z))));
    let task = vec3<f32>(0.,6.8,4.13)-q;
    let pool = (.19+.81*max(0.,dot(m,normalize(task))))/(1.+.14*dot(task,task));
    let cove = exp(-abs(abs(q.x)-3.88)*.91-abs(q.z-2.91)*1.28);
    let edge = smoothstep(3.9,5.91,abs(q.x))*exp(-abs(q.z-1.65)*.9);
    let reflected = vec3<f32>(.067,.066,.105)+indirect*.48+
        vec3<f32>(.39,.33,.54)*(.21+.79*sky)/(1.+.022*depth*depth);
    let fill = reflected + amber*(.60*pool+.44*cove+.173*edge+.043);
    let dye = decode_22(base);
    let direct = vec3<f32>(2.73,1.26,.52)*beam*facing;
    var result = dye*(fill*ao+direct)*grain;
    if floor_mat {
        let hit = q.xz+r.xz*(depth/max(.02,r.y));
        let reveal = bay_pane(hit,.085+.031*depth)*smoothstep(.03,.33,r.y);
        let rail = q.xy+r.xy*(2.91/max(.03,r.z));
        let line = exp(-abs(abs(rail.x)-3.88)*4.)*smoothstep(.7,1.1,rail.y)*(1.-smoothstep(13.,14.,rail.y));
        var image = mix(vec3<f32>(.94,.48,.34),plum,smoothstep(.63,3.8,hit.y));
        image *= 1.-.64*bay_skyline(q,r);
        let path = pow(max(0.,dot(r,sun)),129.);
        result += (.05+.27*grazing)*(reveal*(image+amber*1.97*path)+amber*line*.94)*ao;
        result += beam*amber*.118;
    } else if cloth {
        result *= .91+.18*fine;
        result += .032*plum*grazing;
    } else {
        let shine = select(.38,1.,kind>10.5);
        let highlight = pow(max(0.,dot(r,sun)),34.);
        result += shine*(amber*(.012+.13*highlight+.056*exp(-abs(r.z-.46)*9.))+
                  plum*(.042+.23*grazing))*ao;
    }
    return encode_22(max(result*vec3<f32>(.89,.965,.93)+bay_air(q,v,dist)*.84,vec3<f32>(0.)));
}

fn haven_light(p:vec3<f32>, n:vec3<f32>, eye:vec3<f32>, packed:vec3<f32>, distance:f32) -> vec3<f32> {
    if (lights.enhanced & RESIDENCE_BIT)!=0u {
        return residence_light(p,n,eye,packed,distance);
    }
    let q = haven_vector(p-vec3<f32>(90.75,0.,-134.25));
    let v = haven_vector(eye);
    let normal = haven_vector(n);
    let refl = reflect(v,normal);
    let code = -packed.x-1.;
    let kind = floor((code+.3)*.5);
    let base = vec3<f32>(code-2.*kind,packed.yz);
    let sun = normalize(vec3<f32>(-.232,1.,.128));
    let amber = vec3<f32>(1.,.59,.28);
    let violet = vec3<f32>(.37,.31,.56);
    let brass = vec3<f32>(1.,.79,.54);
    let alignment = clamp(dot(v,sun),0.,1.);
    let flare = pow(alignment,43.);
    let glow = pow(alignment,340.);
    if kind > 15.5 {
        let atmospheric = mix(vec3<f32>(.96,.54,.37),vec3<f32>(.36,.29,.56),smoothstep(-.05,.36,v.z));
        if kind < 16.5 {
            let plane = vec2<f32>(atan2(v.x,v.y)*4.6,v.z*13.);
            let noise = concourse_noise(plane)*.48+concourse_noise(plane*2.3)*.29+
                  concourse_noise(plane*5.2)*.14+concourse_noise(plane*14.)*.09;
            let clouds = smoothstep(.24,.70,noise);
            let lining = exp(-abs(noise-.39)*24.);
            return atmospheric*(1.12-.54*clouds)+vec3<f32>(.14,.086,.185)*clouds+
                amber*(.18*lining+.26*flare+.51*glow+3.5*pow(alignment,6900.));
        }
        let uv = packed.yz;
        let belt = exp(-abs(refl.z-.08)*5.);
        let rim = pow(1.-abs(clamp(dot(v,normal),-1.,1.)),3.);
        let polished = pow(max(0.,dot(refl,sun)),19.);
        let surface = concourse_noise(uv*vec2<f32>(4.,1.3));
        let edge = min(abs(fract(uv.x+.5)-.5),abs(fract(uv.y*.55+.5)-.5));
        var colour = (vec3<f32>(.215,.174,.27)+base.x*.128+violet*rim*.4
                 +amber*(.17*belt+.8*polished+.24*max(0.,dot(normal,sun))))*
                 (.84+.17*surface)*(.74+.26*smoothstep(.002,.018,edge));
        if kind>17.5 {
            let grid = uv*vec2<f32>(2.15,1.22);
            let f = abs(fract(grid)-.5);
            let pane = 1.-smoothstep(.25,.45,max(f.x,f.y*1.6));
            let lit = smoothstep(.47,.99,concourse_noise(floor(grid)*13.992));
            colour = vec3<f32>(.079,.061,.104)+amber*(.19*polished+.07*belt)+brass*pane*lit;
        }
        return mix(colour,atmospheric,.65*smoothstep(20.,108.,q.y)) + amber*(.13*flare+.36*glow);
    }
    if kind>13.5 && kind<14.5 {return base*select(1.29,1.56,bay_enabled());}
    let wall = vec2<f32>(q.x+q.y*.787,q.z+q.y*.18-q.x*.062);
    let floor_mat = kind>12.5 && kind<13.5;
    let cloth = kind>11.5 && kind<12.5;
    let ceramic = kind<10.5;
    let uv = select(wall,q.xy,floor_mat || (ceramic && abs(normal.z)>.965));
    let coarse = concourse_noise(uv*1.94)+concourse_noise(uv*4.4)*.4;
    let pit = concourse_noise(uv*9.7+coarse*.7);
    let grain = concourse_noise(uv*vec2<f32>(66.,84.));
    let scrape = concourse_noise(uv*vec2<f32>(4.6,146.));
    // Dust settles on horizontal faces and collects at the foot of the walls.
    let variation = select(1.,.78,ceramic);
    let stain = concourse_noise(uv*.58+pit*.12);
    let residue = smoothstep(.53,1.12,stain*.78+coarse*.34+grain*.12);
    let dirt = residue*(.28+.35*exp(-abs(q.z)*3.));
    let dust = max(0.,normal.z)*(.046+.18*residue);
    let relief = .5 + (pit-.5)*variation;
    let rough = .85+grain*.045+relief*.084+(.7+(coarse-.7)*variation)*.102+.047*scrape;
    let fresnel = pow(1.-abs(clamp(dot(normal,v),-1.,1.)),3.);
    let side = abs(q.x);
    let lamp = max(0.,normal.z);
    let facing = max(0.,dot(normal,sun));
    let offset = 14.27-q.y;
    let aperture = q.x-.232*offset;
    let high = q.z+.128*offset;
    let sunbeam = (1.-smoothstep(4.93,5.41,abs(aperture)))*smoothstep(.763,.828,high)*(1.-smoothstep(3.53,3.84,high));
    let bars = min(abs(aperture-3.99),abs(aperture+3.99));
    var light = sunbeam*smoothstep(.043,.16,bars);
    if bay_enabled() { light = bay_sun(p,q,normal,true); }
    let distance_to_table = length(q.xy-vec2<f32>(.01,8.10));
    let near_table = min(distance_to_table,length(q.xy-vec2<f32>(-6.015,3.837)));
    let pool = exp(-abs(side-8.7)*.94)*(1.-smoothstep(2.3,3.32,q.z));
    let recess = exp(-abs(q.z-2.38)*1.9)*smoothstep(6.,9.,side);
    let sconce = exp(-abs(side-5.58)*1.45)*exp(-abs(q.z-1.9)*.95);
    let cove = exp(-abs(side-5.1)*1.4)*exp(-abs(q.z-3.12)*2.4);
    let reading = exp(-1.12*length(q-vec3<f32>(10.61,5.33,1.65)));
    let slant = max(0.,dot(normal,normalize(vec3<f32>(-q.x*.12,1.,.37))));
    let horizon = smoothstep(4.,13.5,q.y)*(.18+slant*.65);
    let ledge = exp(-abs(q.z-.20)*4.)*exp(-abs(side-7.69)*1.55);
    let wash = .03*pool+.12*recess+.04*sconce+.07*cove+.53*reading+.12*ledge;
    var ambient = vec3<f32>(.357,.32,.388)+violet*(.19*lamp+.14*horizon)+amber*wash;
    let plate = abs(fract(uv*vec2<f32>(.751,1.21)+.5)-.5);
    let seam = min(plate.x,plate.y);
    if ceramic {
        ambient *= (.74+.26*smoothstep(.001,.007,seam))*(.94+.06*concourse_noise(floor(uv*vec2<f32>(.751,1.21))));
    }
    let sparkle = pow(max(0.,dot(refl,sun)),36.);
    let overhead = exp(-abs(refl.z-.53)*8.);
    let softbox = abs(dot(refl,vec3<f32>(0.,.94,.341)));
    let reflection = mix(violet,brass,.51+.40*sin(q.z*2.83));
    let intensity = select(select(1.,.41,ceramic),.14,cloth);
    var paint = base*(ambient + amber*(.6*light*facing+.085*horizon))*rough;
    paint += intensity*(reflection*(.079+.15*overhead+.31*fresnel+.13*pow(softbox,8.))+
        amber*(.44*sparkle+.13*wash))*(.63+.49*relief);
    if cloth {
        let weave = .91+.075*sin(uv.x*610.)*sin(uv.y*570.)+.13*grain;
        paint = paint*weave+violet*.13*fresnel;
    }
    if floor_mat && !bay_enabled() {
        // Match actual slab boundaries. Keep the mean finish independent
        // of the small differences in polish that break up reflected light.
        let slab = (q.xy-vec2<f32>(.68,.75))/vec2<f32>(1.36,1.24);
        let tile = floor(slab);
        let wear = .555+.039*(grain-.5)+.022*(pit-.5)+.026*(coarse-.7)+.028*(scrape-.5);
        let sun_path = pow(max(0.,dot(refl,sun)),86.);
        let projected = q.xy+refl.xy*1.75/max(.025,refl.z);
        let pane = 1.-smoothstep(4.,5.6,abs(projected.x));
        let line = exp(-abs(abs(projected.x)-5.54)*2.);
        let sheen = smoothstep(.05,.7,refl.y)*(.071+fresnel*.57)*pane;
        let table_shade = .37+.63*smoothstep(.42,1.47,near_table);
        let bench = length((q.xy-vec2<f32>(-.27,13.22))*vec2<f32>(.55,1.));
        let shade = min(min(bench,14.3-q.y),min(q.y-.72,7.9-side));
        let seat = min(length(q.xy-vec2<f32>(-6.6,1.76)),length(q.xy-vec2<f32>(-8.26,4.55)));
        let seating = min(seat,min(length(q.xy-vec2<f32>(5.91,1.76)),length(q.xy-vec2<f32>(6.31,12.68))));
        let footprint = length((q.xy-vec2<f32>(.41,6.54))*vec2<f32>(1.,.48));
        let occl = table_shade*(.54+.46*smoothstep(.87,1.5,footprint))*
             (.38+.62*smoothstep(.0,1.19,shade))*(.38+.62*smoothstep(.48,1.,seating));
        let gloss = .604+.084*(grain-.5)+.032*(pit-.5)+.029*(coarse-.7)+.064*(scrape-.5);
        let streak = (sun_path*(.13+.63*light)+.36*light+line*.11)*amber + sheen*vec3<f32>(.78,.52,.68);
        paint = (base*(ambient+.075*lamp)*(.50+.45*wear+.03*concourse_noise(tile))+
            streak*gloss+brass*(.10*reading+.19*pool+.04*recess))*occl;
        let joints=abs(fract(slab+.5)-.5);
        let grout=min(joints.x,joints.y);
        paint *= .32+.68*smoothstep(.001,.009,grout);
        paint += brass*.085*exp(-abs(grout-.009)*340.)*(.26+light);
        paint *= lumen_floor(p,refl,light);
    }
    paint = mix(paint*(1.-.58*dirt),vec3<f32>(.50,.45,.41),dust);
    if bay_enabled() {
        // Compute the new response in linear light. The rest of the Haven
        // path returns display colours to finish_surface, so encode once.
        let ao = bay_contact(p,normal);
        let indirect = bay_bounce(p,normal,-v);
        let window_dir = safe_normalize(vec3<f32>(-q.x,offset,2.31-q.z),sun);
        let broad = (.16+.84*max(0.,dot(normal,window_dir)))/(1.+offset*offset*.018+side*side*.014);
        let polish = select(select(.78,.24,ceramic),.06,cloth);
        let fixtures = bay_fixtures(q,normal,refl,polish);
        let fill = vec3<f32>(.074,.071,.122)+vec3<f32>(.36,.33,.57)*broad+indirect*.52;
        let direct = vec3<f32>(2.76,1.28,.53)*light*facing;
        let dye = decode_22(max(base,vec3<f32>(0.)));
        let environment = fill+fixtures*.49+vec3<f32>(.56,.285,.15)*wash;
        var result = dye*(environment*ao+direct)*rough;
        if floor_mat {
            let grid = (q.xy-vec2<f32>(.68,.75))/vec2<f32>(1.36,1.24);
            let groove = abs(fract(grid+.5)-.5);
            let joint = min(groove.x,groove.y);
            let occluded = lumen_floor(p,refl,select(light,0.,bay_traced()));
            let polish_mask = .94+.10*(grain-.5)+.04*(pit-.5);
            let image = bay_gloss(p,q,refl,sun,fresnel)*(.48-.33*residue);
            let diffuse = dye*(environment*.72*ao+direct*.86);
            let beam = vec3<f32>(.176,.071,.035)*light*polish_mask;
            result = ((diffuse+beam)*occluded+image*ao)*polish_mask;
            result *= .27+.73*smoothstep(.001,.009,joint);
            result += vec3<f32>(.036,.022,.016)*exp(-abs(joint-.009)*326.)*(.13+light);
        } else {
            let spec = lumen_spec(normal,-v,sun,mix(.72,.36,polish),.042);
            result += vec3<f32>(2.04,1.19,.6)*light*spec;
            result += (.012+.081*fresnel)*polish*(fixtures+fill)*ao;
            // Retain the fine surface finish and existing furnishing colours.
            result = mix(decode_22(max(paint,vec3<f32>(0.)))*ao,result,select(.66,.51,cloth));
        }
        result = mix(result*(1.-dirt),vec3<f32>(.24,.19,.15)*(environment+direct)*ao,dust);
        result += bay_air(q,v,distance);
        return encode_22(max(result,vec3<f32>(0.)));
    }
    return paint + amber*(.052*flare+.039*glow);
}

// Upper City South. All directions here are in world space (+Y up).
// Attenuate daylight in linear space as the sky cools and the sun reddens.
// Counters, windows and basin lights keep their own exposure at dusk.
const HORIZON_SKYLIGHT = vec3<f32>(.61,.53,.73);
const HORIZON_SUNLIGHT = vec3<f32>(.58,.46,.44);

fn horizon_sun() -> vec3<f32> {
    return normalize(vec3<f32>(-1.,.165,.068));
}

fn horizon_direct(p:vec3<f32>, n:vec3<f32>, actors:bool) -> f32 {
    let sun=horizon_sun();
    if dot(n,sun)<=0. { return 0.; }
    if !bay_traced() { return .72; }
    let r=(bay_jitter()-.5)*.022;
    let offset=vec3<f32>(0.,r.x,r.y);
    let origin=p+n*.018;
    // Limit the query to the nearby district. The distant silhouettes
    // and sky dome are a backdrop and must not eclipse the whole street.
    let a=surface_hit(origin,normalize(sun+offset),48.,actors);
    let b=surface_hit(origin,normalize(sun-offset),48.,actors);
    return .5*(smoothstep(39.,48.,a)+smoothstep(39.,48.,b));
}

fn horizon_pool(xy:vec2<f32>) -> f32 {
    return length(vec2<f32>(min(abs(xy.x-90.),abs(xy.x-187.5)),xy.y-97.5));
}

// Finite strips following the stall fronts, gallery and the two basins.
// Light customers and merchandise from the same fixtures.
fn horizon_lamps(p:vec3<f32>, n:vec3<f32>) -> vec3<f32> {
    let xy=vec2<f32>(p.x,-p.z);
    if (lights.enhanced & NORTH_BIT)!=0u {
        // The market runs east-west. The two cross streets have their own
        // paired openings, with a lower amber wash at the showroom.
        let span=abs(xy.y-97.5);
        let market=smoothstep(122.,131.,xy.x)*(1.-smoothstep(207.,216.,xy.x));
        let awning=market*exp(-.7*abs(span-6.7)-.44*abs(p.y-3.18));
        let rib=abs(fract((xy.x-133.125)/18.75+.5)-.5)*18.75;
        let arch=market*exp(-1.2*rib-.54*abs(p.y-5.7))*(1.-smoothstep(5.,8.,span));
        let west=abs(xy.x-112.5);
        let east=abs(xy.x-221.25);
        let bay=exp(-.58*abs(span-21.7)-.6*abs(p.y-3.25))*(1.-smoothstep(12.,14.,west));
        let port=exp(-.36*abs(span-29.2)-.61*abs(east-4.8)-.3*abs(p.y-2.2));
        return vec3<f32>(1.,.49,.21)*(.62*awning+.69*arch+.57*bay)
            +mix(vec3<f32>(1.,.47,.21),vec3<f32>(.16,.64,.82),step(97.5,xy.y))*.86*port;
    }
    let x=select(75.,109.,xy.x>92.);
    let north=vec2<f32>(clamp(xy.x,x-2.1,x+2.1),109.65);
    let e=select(182.,193.,xy.x>187.5);
    let east=vec2<f32>(clamp(xy.x,e-1.43,e+1.43),76.7);
    let counter=select(north,east,xy.x>147.);
    let d=vec3<f32>(counter.x,2.52,-counter.y)-p;
    let facing=max(0.,.18+.82*dot(n,safe_normalize(d,n)));
    let strip=length(vec3<f32>(max(0.,abs(xy.x-141.)-19.),xy.y-83.9,p.y-3.1));
    let amber=4.3*facing/(1.34+dot(d,d))+.45*exp(-.65*strip);
    let pool=exp(-.96*abs(horizon_pool(xy)-4.49)-.86*abs(p.y-.31));
    return vec3<f32>(1.,.47,.19)*amber+vec3<f32>(.075,.74,1.)*pool;
}

// Rough reflection. Use the first hit for visibility and parallax. Estimate
// its radiance from the height of the windows and the nearby luminous bands.
fn horizon_image(p:vec3<f32>, r:vec3<f32>, noise:vec2<f32>) -> vec3<f32> {
    let dir=normalize(r+vec3<f32>(noise.x,noise.y,-noise.x)*.052);
    let sky=mix(vec3<f32>(.79,.48,.46),vec3<f32>(.19,.32,.57),smoothstep(.01,.44,dir.y));
    var reach=48.;
    if bay_traced() && bay_reflections() {
        reach=surface_hit(p+vec3<f32>(0.,.021,0.),dir,48.,true);
    } else {
        // Gallery and fountain planes for the raster path.
        var z=select(-108.7,-86.2,dir.z>0.);
        if (lights.enhanced & NORTH_BIT)!=0u {
            let width=select(21.,29.,p.x>179.);
            z=select(-97.5-width,-97.5+width,dir.z>0.);
            if p.x>126. && p.x<210. && abs(p.z+97.5)<6.8 {
                z=select(-104.3,-90.7,dir.z>0.);
            }
        }
        let t=(z-p.z)*sign(dir.z)/max(.0001,abs(dir.z));
        if t>0. && t<48. && t*dir.y<8. { reach=t; }
    }
    let hit=p+dir*reach;
    let xy=vec2<f32>(hit.x,-hit.z);
    let radius=horizon_pool(xy);
    let blur=.12+.038*reach;
    if (lights.enhanced & NORTH_BIT)!=0u {
        let eave=exp(-abs(hit.y-3.46)/blur);
        let pane=exp(-abs(hit.y-5.11)/(blur+.71))*concourse_noise(floor(xy*.8));
        let city=vec3<f32>(.041,.047,.095)+horizon_lamps(hit,vec3<f32>(0.,1.,0.))
            +vec3<f32>(.8,1.1,1.24)*eave+vec3<f32>(.69,.35,.2)*pane;
        return mix(city,sky*HORIZON_SKYLIGHT,smoothstep(31.,48.,reach));
    }
    let pool=1.-smoothstep(4.5,4.95,radius);
    let ring=exp(-abs(hit.y-.3)/blur);
    let rail=exp(-abs(hit.y-3.39)/blur)*smoothstep(5.,7.,radius);
    let gallery=smoothstep(4.,5.,hit.y)*(.25+.75*concourse_noise(floor(xy*.65)));
    let reflected=horizon_lamps(hit,vec3<f32>(0.,1.,0.));
    let trim=mix(vec3<f32>(.02,.62,1.25)*ring,vec3<f32>(1.15,.48,.12),smoothstep(.46,.91,hit.y));
    let city=vec3<f32>(.042,.053,.095)+pool*trim+reflected*.9+
        vec3<f32>(1.12,1.46,1.55)*rail+vec3<f32>(.63,.26,.115)*gallery;
    return mix(city,sky*HORIZON_SKYLIGHT,smoothstep(31.,48.,reach));
}

// The fallback shadow uses the live body bounds. The hardware path sees
// the skinned triangles, including the moving feet and gaps between limbs.
fn horizon_feet(p:vec3<f32>) -> f32 {
    var occlusion=0.;
    let sun=horizon_sun();
    for(var i=0u;i<min(shadows.count,CASTERS);i++) {
        let actor=caster_at(i);
        let c=actor.sphere.xyz-p;
        if abs(c.z)>1.5 || c.x>1.2 || c.x< -10. || abs(c.y)>2. { continue; }
        let contact=.59*(1.-smoothstep(.08,.58,length(c.xz)));
        let shadow=lumen_distance(c.xz,c.xz-sun.xz*clamp(2.*c.y/sun.y,0.,9.));
        occlusion=max(occlusion,contact+.31*(1.-smoothstep(.07,.46,shadow)));
    }
    return 1.-min(.8,occlusion);
}

// Inlaid limestone. Sweep the centre lane round each fountain, with
// radial cuts on the apron and the same paired brass border on the bridge.
fn horizon_paving(p:vec3<f32>, ray:vec3<f32>, dist:f32) -> vec3<f32> {
    let xy=vec2<f32>(p.x,-p.z);
    let n=vec3<f32>(0.,1.,0.);
    let north=(lights.enhanced & NORTH_BIT)!=0u;
    // North has straight crossing lanes and no fountain aprons.
    let radius=select(horizon_pool(xy),100.,north);
    let center=select(select(90.,187.5,xy.x>138.75),select(112.5,221.25,xy.x>166.875),north);
    let lane=min(abs(xy.x-center),abs(xy.y-97.5));
    let side=max(lane-3.45,6.45-radius);
    let border=min(abs(side),abs(radius-6.45));
    let aa=clamp(dist*.00086,.003,.065);
    var slab=(xy-vec2<f32>(select(90.,112.5,north),97.5))/vec2<f32>(1.875,1.25);
    if radius<6.45 {
        slab=vec2<f32>(atan2(xy.y-97.5,xy.x-center)*5.092958,(radius-4.45)*1.5);
    }
    let tile=concourse_noise(floor(slab)*12.3);
    let edge=abs(fract(slab+.5)-.5);
    let joint=min(edge.x,edge.y);
    let bevel=1.-smoothstep(.002,.009+aa,joint);
    let groove=1.-smoothstep(.001,.004+aa,joint);
    let grain=concourse_noise(xy*vec2<f32>(32.,39.))-.5;
    let cut=concourse_noise(xy*vec2<f32>(4.,7.))-.5;
    let cloud=concourse_noise(xy*.86+cut*.14)-.5;
    let finish=1.+.171*(tile-.5)+.142*cut+.14*grain+.135*cloud;
    let inlay=1.-smoothstep(.21-aa,.21+aa,border);
    let brass=1.-smoothstep(.016,.021+aa,abs(border-.136));
    var base=mix(vec3<f32>(.159,.159,.18),vec3<f32>(.085,.101,.135),smoothstep(-.2,.2,side));
    base=mix(base,vec3<f32>(.045,.057,.094),inlay);
    base=mix(base,vec3<f32>(.47,.235,.079),brass);
    let drainage=abs(abs(xy.y-97.5)-9.62);
    if drainage<.132 && xy.x>67.5 && xy.x<select(116.,210.,north) {
        let grate=smoothstep(.12,.27,abs(fract(xy.x*16.)-.5));
        base*=select(.081+.205*grate,.57,drainage>.104);
    }
    let r=reflect(ray,n);
    let sun=horizon_sun();
    let facing=max(dot(r,sun),0.);
    let light=horizon_direct(p,n,true);
    let bounce=bay_bounce(p,haven_vector(n),haven_vector(-ray));
    let lamps=horizon_lamps(p,n);
    let fill=(vec3<f32>(.298,.36,.512)+.28*bounce)*HORIZON_SKYLIGHT+lamps;
    let gold=vec3<f32>(1.,.506,.208)*HORIZON_SUNLIGHT;
    let diffuse=base*finish*(fill+gold*.82*light);
    let grazing=pow(1.-clamp(r.y,0.,1.),4.);
    let reflected=horizon_image(p,r,vec2<f32>(grain,cut));
    let gloss=(.041+.158*grazing+.031*inlay)*(.91+grain*.33+cut*.22);
    let glitter=pow(facing,87.)*.31+pow(facing,581.)*1.78;
    let spec=gold*glitter*(.019+.77*light)*(.94+.43*cut+.4*grain);
    let contact=bay_contact(p,haven_vector(n));
    let seam=1.+(.19*bevel-.79*groove)*min(1.,.012/aa);
    var occlusion=contact*contact*(1.-.64*exp(-3.8*max(0.,radius-4.46)));
    if !bay_traced() { occlusion*=horizon_feet(p); }
    return (diffuse+reflected*gloss+spec+.061*lamps)*seam*occlusion;
}

// Keep the authored cloud shapes and distant towers, cooling the upper
// sky while concentrating the warm scatter along the western sightline.
fn horizon_air(linear:vec3<f32>, ray:vec3<f32>, dist:f32) -> vec3<f32> {
    let west=pow(max(0.,dot(ray,horizon_sun())),8.);
    let gold=vec3<f32>(1.,.42,.156)*HORIZON_SUNLIGHT;
    let mist=mix(vec3<f32>(.353,.326,.505)*HORIZON_SKYLIGHT,gold,.72*west);
    let depth=1.-exp(-max(0.,dist-16.)*.0036);
    let scatter=(.068*west+.31*pow(west,31.))*(1.-exp(-.027*dist));
    return mix(linear,mist,depth*.49)+gold*scatter;
}

fn horizon_surface(p:vec3<f32>, n:vec3<f32>, ray:vec3<f32>, dist:f32,
                   tag:vec3<f32>, paint:vec3<f32>) -> vec3<f32> {
    let sun=horizon_sun();
    let gold=vec3<f32>(1.,.526,.24)*HORIZON_SUNLIGHT;
    let kind=select(-1.,floor((-.7-tag.r)*.5),tag.r<-.5);
    let linear=decode_22(max(paint,vec3<f32>(0.)));
    if kind<0. && tag.b< -1.5 {
        let cosine=clamp(dot(ray,sun),0.,1.);
        let zenith=smoothstep(.04,.62,ray.y);
        let clouds=linear*mix(vec3<f32>(1.19,1.08,.97),vec3<f32>(.47,.84,1.27),zenith);
        return (clouds+vec3<f32>(.008,.019,.052)*zenith)*HORIZON_SKYLIGHT+
            gold*(.11*pow(cosine,10.)+.46*pow(cosine,166.)+3.8*pow(cosine,4300.));
    }
    if kind<0. && n.y>.93 && abs(p.y)<.32 {
        return horizon_air(horizon_paving(p,ray,dist),ray,dist);
    }
    if kind==2. || kind==4. || kind==6. || tag.r < -20.2 {
        // Emission survives the fall of shadow across the window reveals.
        return horizon_air(linear*vec3<f32>(1.16,1.29,1.56),ray,dist);
    }
    let r=reflect(ray,n);
    let nl=max(0.,dot(n,sun));
    var direct=1.;
    var ao=1.;
    var fill=vec3<f32>(0.);
    if dist<52. {
        let near=1.-smoothstep(33.,52.,dist);
        direct=mix(1.,horizon_direct(p,n,true),near);
        if dist<24. {
            let weight=1.-smoothstep(16.,24.,dist);
            ao=mix(1.,bay_contact(p,haven_vector(n)),weight);
            fill=bay_bounce(p,haven_vector(n),haven_vector(-ray))*.31*weight;
        }
    }
    let fixture=horizon_lamps(p,n);
    let back=pow(1.-clamp(abs(dot(n,ray)),0.,1.),3.);
    let strip=exp(-abs(r.y-.135)*8.);
    let sky_color=mix(vec3<f32>(.12,.25,.48)*HORIZON_SKYLIGHT,gold,pow(max(0.,-r.x),4.));
    let metal=kind==1. || kind==3. || kind==5. || kind==9.;
    let rough=select(.61,.39,metal);
    let spec=lumen_spec(n,-ray,sun,rough,.048);
    let trim=select(.026,.145,metal);
    let shine=sky_color*(strip+.55*back)*trim+gold*direct*spec*.76;
    var material=linear;
    if kind==0. || kind==1. {
        let base=decode_22(max(vec3<f32>(0.),vec3<f32>(-tag.r-1.-2.*kind,tag.gb)));
        material=mix(linear,base,.48);
    }
    if kind==7. || kind==8. {
        let foam=pow(clamp(paint.g,0.,1.),4.);
        return horizon_air(linear*vec3<f32>(.65,1.14,1.19)+foam*vec3<f32>(.33,.19,.11)+shine,ray,dist);
    }
    let ambient=vec3<f32>(.59,.74,1.04)+.21*n.y;
    let reflected=material*((ambient+fill)*HORIZON_SKYLIGHT+fixture+gold*nl*direct*1.44);
    let result=reflected+shine+.055*fixture;
    return horizon_air(result*ao*ao,ray,dist);
}

// Keep the engine's fitted lights, tint and animation on pedestrians.
// Add broad skylight to shaded faces and directional light to backlit coats.
fn horizon_actor(p:vec3<f32>, n:vec3<f32>, v:vec3<f32>, dist:f32,
                 albedo:vec3<f32>, old:vec3<f32>) -> vec3<f32> {
    let sun=horizon_sun();
    let direct=horizon_direct(p,n,false);
    let gold=vec3<f32>(1.,.54,.265)*HORIZON_SUNLIGHT;
    let sky=vec3<f32>(.236,.306,.48)*(.78+.33*n.y);
    let fill=sky*HORIZON_SKYLIGHT+.71*horizon_lamps(p,n);
    let light=gold*direct*(.81*max(0.,dot(n,sun))+.31*lumen_spec(n,v,sun,.5,.035));
    let edge=pow(1.-clamp(dot(n,v),0.,1.),4.)*smoothstep(-.42,.61,n.y);
    return horizon_air(.79*old+decode_22(albedo)*(fill+light)+
        edge*(vec3<f32>(.026,.049,.084)*HORIZON_SKYLIGHT+.135*light),-v,dist);
}

// Sample the same local light grid as the room. On glossy floors use
// the scene hit for parallax and visibility, then gather the light there.
fn district_image(p:vec3<f32>, n:vec3<f32>, ray:vec3<f32>, grain:f32) -> vec3<f32> {
@if(FITTED_LIGHTS) {
    if bay_traced() && bay_reflections() {
        let dir = normalize(reflect(ray,n)+vec3<f32>(grain,.0,-grain)*.034);
        let start = p+n*.024;
        let reach = surface_hit(start,dir,17.,true);
        if reach<16.99 {
            let q = start+dir*max(.0,reach-.058);
            let lit = fitted_lights(q,-dir,-dir,-dir,true,VIS_ROOMS,no_casters(),
                1.,1.,.32,false,false,false,-dir,.6,vec3<f32>(.04));
            return min(vec3<f32>(1.3),sqrt(max(vec3<f32>(0.),lit.lit)))*exp(-.075*reach);
        }
    }
}
    return vec3<f32>(0.);
}

// Sewer fittings use the water finish's low red codes as flow directions.
// XY here is the module plan. Keep the current anchored to the machinery.
fn sewer_water(p:vec3<f32>, n:vec3<f32>, ray:vec3<f32>, mode:f32) -> vec3<f32> {
    let xy = vec2<f32>(p.x,-p.z);
    let time = globals.time;
    if mode==8. {
        // Faulty ballast with a short double dip, never a total blackout.
        let phase = fract(.22*time+floor(xy.x*.23+xy.y*.31)*.37);
        let pulse = exp(-abs(phase-.12)*97.)+.67*exp(-abs(phase-.194)*116.);
        return vec3<f32>(.82,.49,.245)*(.91-.54*pulse);
    }
    let fall = mode==3.;
    let well = mode==0.;
    let cross = mode==1.;
    var flow = select(xy.yx,xy,cross);
    var froth = 0.;
    var scum = 0.;
    if well {
        var centre = select(vec2<f32>(178.856,202.796),vec2<f32>(254.99,112.51),xy.x>220.);
        let tower = xy.y>155. && xy.y<188.;
        if tower { centre = vec2<f32>(209.527,172.15); }
        if xy.y>300. {
            centre = select(vec2<f32>(95.066,369.84),vec2<f32>(194.816,390.468),xy.x>150.);
        }
        let v = xy-centre;
        let r = length(v);
        // Two overlapping eddies avoid a reset when the river turns.
        let theta = .153*r + .164*time;
        let spin = mat2x2<f32>(cos(theta),sin(theta),-sin(theta),cos(theta));
        flow = spin*v + .23*vec2<f32>(sin(1.74*v.x+.65*time),cos(2.16*v.y-.49*time));
        froth = .84*exp(-abs(r-2.37)*6.)+.54*exp(-abs(r-7.24)*4.);
        if tower {
            let near_pipe = length(abs(v)-vec2<f32>(6.144,2.545));
            froth = .71*exp(-near_pipe*1.6);
        }
        for(var j=0; j<4; j++) {
            let a = f32(j)*1.570796+.785398;
            let dist = length(v-vec2<f32>(cos(a),sin(a))*5.69);
            froth += .95*(1.-smoothstep(.29,1.28,dist))
                + .24*exp(-dist)*sin(dist*19.-time*6.);
        }
        scum = smoothstep(6.2,7.45,r);
    }
    if fall {
        flow = vec2<f32>(p.y,p.x-.68*p.z);
    }
    let rate = select(.73,2.42,fall);
    let drift = select(-rate,rate,fall || !cross);
    let uv = flow + vec2<f32>(time*drift,0.);
    let large = concourse_noise(uv*vec2<f32>(.96,3.6));
    let wave = concourse_noise((uv+vec2<f32>(.26*time,.17*large))*vec2<f32>(3.1,11.3));
    let fine = concourse_noise(uv*vec2<f32>(8.4,34.)+large*2.);
    let chop = concourse_noise(xy*5.3+vec2<f32>(time*.51,.34*time)+wave*.78);
    let ripple = (wave-.5)*.54+(fine-.5)*.28+(large-.5)*.32+(chop-.5)*.55;
    let foam = smoothstep(.694,.978,.26*large+.22*wave+.12*fine+.4*chop+froth*(.29+.33*chop));
    let grazing = pow(1.-clamp(abs(dot(n,ray)),0.,1.),3.);
    let body = mix(vec3<f32>(.065,.104,.129),vec3<f32>(.175,.203,.136),clamp(large*.74+scum,0.,1.));
    var color = body*(.83+.63*ripple);
    color += vec3<f32>(.19,.286,.318)*(.09+.59*grazing+.26*ripple);
    if fall {
        let strand = concourse_noise(vec2<f32>(flow.y*33.,uv.x*1.46));
        let broken = smoothstep(.35,.84,.33*fine+.41*wave+.26*strand);
        color += vec3<f32>(.49,.54,.52)*(.051+.29*strand+.36*broken+.17*ripple);
    } else if n.y>.7 && distance(p,view.world_position)<19. {
        let bent = normalize(n+vec3<f32>(.093*ripple,0.,.12*(large-.5)));
        let reflection = district_image(p,bent,ray,ripple);
        color += min(vec3<f32>(.56),reflection)*(.29+.36*grazing)*(.77+.46*ripple);
        let line = pow(max(.0,1.-abs(reflect(ray,bent).y-.28)),23.);
        color += mix(vec3<f32>(.15,.38,.37),vec3<f32>(.74,.38,.14),large)*line*(.27+wave*.43);
    }
    return mix(color,vec3<f32>(.55,.63,.57)*(.68+.48*fine),foam);
}

// Integrate short jets of vapour along the viewing ray. Clip to the visible
// surface, including actors, so mist stays behind a foreground silhouette.
fn vent_cloud(eye:vec3<f32>, ray:vec3<f32>, d:f32, at:vec3<f32>, size:f32) -> f32 {
    let to = vec3<f32>(at.x,at.z+size,-at.y)-eye;
    let along = dot(to,ray);
    let across = to-ray*along;
    let reach = size*1.41;
    let chord = reach*reach-dot(across,across);
    if chord<=0. || along < -reach || along>d+reach { return 0.; }
    let radius = sqrt(chord);
    let lo = max(0.,along-radius);
    let hi = min(d,along+radius);
    if lo>=hi { return 0.; }
    var fog = 0.;
    let t = globals.time;
    for(var i=0; i<5; i++) {
        let u = mix(lo,hi,(f32(i)+.5)*.2);
        let p = (ray*u-to)/size;
        let h = p.y+1.;
        let width = .09+.33*h;
        let curl = vec2<f32>(.21*sin(t*1.4+h*3.),.18*cos(t*1.63+h*2.))*h;
        let rad = length(p.xz-curl);
        let puff = concourse_noise(vec2<f32>(p.x+p.z*.73,h-t*.84)*3.2);
        let edge = smoothstep(0.,.12,h)*(1.-smoothstep(.27,2.19,h));
        fog += edge*(1.-smoothstep(0.,width*(.51+puff),rad))*(.37+puff);
    }
    return (hi-lo)*fog*.19/size;
}

fn sewer_air(ray:vec3<f32>, d:f32, body:vec3<f32>) -> vec3<f32> {
    let eye = view.world_position;
    let x = eye.x;
    let y = -eye.z;
    var mist = 0.;
    var hue = vec3<f32>(.56,.735,.69);
    if y<265. {
        if y<109. {
            mist += vent_cloud(eye,ray,d,vec3<f32>(274.61,64.54,21.2),1.34);
            mist += vent_cloud(eye,ray,d,vec3<f32>(292.04,91.5,22.21),.91);
            mist += vent_cloud(eye,ray,d,vec3<f32>(287.1,81.16,22.),1.3);
        }
        if y>90. && y<159. {
            mist += vent_cloud(eye,ray,d,vec3<f32>(249.6,107.12,25.2),2.17);
            mist += vent_cloud(eye,ray,d,vec3<f32>(281.45,148.46,27.8),1.36);
            mist += vent_cloud(eye,ray,d,vec3<f32>(224.52,124.44,27.92),.94);
        }
        if y>145. && x<227. {
            mist += vent_cloud(eye,ray,d,vec3<f32>(177.24,194.45,29.44),1.4);
            mist += vent_cloud(eye,ray,d,vec3<f32>(203.62,174.88,29.73),1.62);
            mist += vent_cloud(eye,ray,d,vec3<f32>(215.42,169.42,29.73),1.62);
        }
        if y>149. && x>213. {
            mist += vent_cloud(eye,ray,d,vec3<f32>(235.,170.62,30.18),1.16);
            mist += vent_cloud(eye,ray,d,vec3<f32>(225.17,207.1,30.14),.93);
            mist += vent_cloud(eye,ray,d,vec3<f32>(241.73,186.66,29.37),1.61);
            mist += vent_cloud(eye,ray,d,vec3<f32>(239.23,223.2,29.66),1.37);
        }
    } else if y>352. {
        mist += vent_cloud(eye,ray,d,vec3<f32>(89.7,375.23,29.16),2.3);
        mist += vent_cloud(eye,ray,d,vec3<f32>(189.46,385.08,29.15),2.31);
        mist += vent_cloud(eye,ray,d,vec3<f32>(140.5,388.94,30.16),1.06);
        mist += vent_cloud(eye,ray,d,vec3<f32>(166.7,392.02,30.16),1.21);
    } else {
        hue = vec3<f32>(.58,.67,.64);
        mist += vent_cloud(eye,ray,d,vec3<f32>(213.94,344.4,27.79),1.07);
        mist += vent_cloud(eye,ray,d,vec3<f32>(229.2,317.84,24.),2.73);
        mist += vent_cloud(eye,ray,d,vec3<f32>(244.2,303.41,24.),2.56);
        mist += vent_cloud(eye,ray,d,vec3<f32>(254.6,317.68,24.),3.42);
        mist += vent_cloud(eye,ray,d,vec3<f32>(263.7,307.22,23.93),1.85);
    }
    return mix(body,hue,1.-exp(-1.78*mist));
}

// Additive garage details carry a local radius and face centre. The fan
// blades turn behind a stationary hub, safety cage and stepped housing.
fn pit_instrument(p:vec3<f32>, n:vec3<f32>, code:vec3<f32>, grain:f32) -> vec3<f32> {
    let time = globals.time;
    if code.x>.81 {
        // Test stand readout. Smoked phosphor with several independent traces.
        let uv = vec2<f32>(p.x-.83*p.z,p.y);
        let row = floor(uv.y*7.);
        let bar = step(.32,fract(uv.y*7.))*step(.14,fract(uv.x*12.));
        let level = .48+.33*sin(row*71.4+time*.85)+.11*cos(time*3.7+row*7.);
        let light = bar*(1.-smoothstep(level,level+.02,fract(uv.x*.76)));
        let trace = smoothstep(.94,.993,cos(uv.x*4.8-time*1.3));
        let ink = select(vec3<f32>(.23,.72,.76),vec3<f32>(.99,.58,.21),code.y>.5);
        return vec3<f32>(.033,.063,.071)+ink*(.071+light*.77+trace*.18+grain*.06);
    }
    let side = select(p.x,-p.z,abs(n.x)>.7);
    let uv = (vec2<f32>(side,p.y)-code.yz*vec2<f32>(256.,16.))/max(.1,code.x*2.);
    let r = length(uv);
    let a = atan2(uv.y,uv.x+.00001);
    let phase = a+time*(.82+.18*sin(.72*time))+r*.54;
    let blade = fract(phase*2.069);
    let fin = smoothstep(.09,.14,blade)*(1.-smoothstep(.67,.74,blade));
    let rim = exp(-abs(blade-.62)*43.);
    let light = .56+.27*cos(a-1.1)+.11*cos(phase*3.);
    let alloy = vec3<f32>(.47,.5,.48)*(fin*(.44+.44*blade)+.64*rim)*light;
    return vec3<f32>(.057,.061,.059)+alloy*(.73+.39*r)+grain*.045;
}

fn exhaust_air(ray:vec3<f32>, d:f32, body:vec3<f32>) -> vec3<f32> {
    let eye = view.world_position;
    // The annex shares this district but is a storey lower.
    if eye.y<2.3 || length(eye.xz-vec2<f32>(153.,-86.))>25. { return body; }
    let fog = vent_cloud(eye,ray,d,vec3<f32>(150.31,85.54,3.17),.74)
            + vent_cloud(eye,ray,d,vec3<f32>(156.15,85.54,3.17),.53);
    return mix(body,vec3<f32>(.63,.54,.43),min(.41,fog*.84));
}

// One automated repair head in the main workshop. Cull the whole effect
// beyond the bay and clip the individual incandescent chips against depth.
fn pit_air(ray:vec3<f32>, d:f32, body:vec3<f32>) -> vec3<f32> {
    let eye = view.world_position;
    let source = vec3<f32>(83.25,5.85,-90.45);
    let delta = source-eye;
    let t = dot(delta,ray);
    if t< -3. || t>d+3. || dot(delta,delta)>740. { return body; }
    let miss = length(delta-t*ray);
    if miss>3.25 { return body; }
    let time = globals.time;
    let pulse = smoothstep(-.4,.36,sin(time*2.87)+.39*sin(time*5.73));
    let arc = pulse*(.72+.24*sin(49.*time));
    let fog = vent_cloud(eye,ray,d,vec3<f32>(83.25,90.45,5.86),.87);
    var out = mix(body,vec3<f32>(.52,.58,.62),min(.42,fog*(.72+arc)));
    if miss>2.88 { return out; }
    if t>0. && t<d+.065 {
        out += vec3<f32>(.53,.82,1.1)*arc*(1.7*exp(-miss*36.)+.24*exp(-miss*4.4));
    }
    let hit = delta-ray*d;
    out += vec3<f32>(.35,.56,.77)*arc*exp(-dot(hit,hit)*1.65);
    for (var i=0;i<18;i++) {
        let tick = time*1.48+f32(i)*.618;
        let age = fract(tick)/1.48;
        let birth = time-age;
        if sin(birth*2.87)+.39*sin(birth*5.73)<.02 { continue; }
        let seed = f32(i)*19.17+floor(tick)*5.2;
        let v = vec3<f32>(3.04*sin(seed),.92+1.5*cos(seed*2.9),1.+1.73*sin(seed*1.73));
        let rel = delta+age*(v-vec3<f32>(0.,4.91*age,0.));
        let z = dot(rel,ray);
        if z<0. || z>d || rel.y+eye.y<3.77 { continue; }
        let vel = v-vec3<f32>(0.,9.82*age,0.);
        let tangent = vel-ray*dot(vel,ray);
        let tail = clamp(-dot(rel,tangent)/max(.001,dot(tangent,tangent)),-.035,0.);
        let gap = length(rel-z*ray+tangent*tail);
        let size = .008+z*.00056;
        let glow = (1.-smoothstep(size*.18,size*1.48,gap))+.32*exp(-gap*39.);
        out += vec3<f32>(1.54,.81,.29)*glow*(1.-age*1.36);
    }
    return out;
}

// The base uses finish 5 for the operations globe and inset glass displays.
// Projecting onto the sphere in world space keeps the map fixed as the camera moves.
fn command_glass(p:vec3<f32>, n:vec3<f32>, ray:vec3<f32>, code:vec3<f32>) -> vec3<f32> {
    let t = globals.time;
    if code.x<.2 {
        let v = normalize(p-vec3<f32>(-58.77,1.7,-18.03));
        let a = atan2(v.z,v.x+.000001)+t*.23;
        let lon = vec2<f32>(sin(a),cos(a))*length(v.xz);
        let q = lon+vec2<f32>(1.9,.74)*v.y;
        let land = concourse_noise(q*4.)+.42*concourse_noise(q*11.)+.18*concourse_noise(q*26.);
        let coast = smoothstep(.78,.83,land);
        let lat = asin(clamp(v.y,-1.,1.));
        let grid = smoothstep(.979,.998,max(cos(24.*a),cos(lat*24.)));
        let scan = exp(-abs(v.y-.78*sin(t*.81))*66.);
        let rim = pow(1.-clamp(abs(dot(v,ray)),0.,1.),2.);
        let lights = smoothstep(.73,.92,concourse_noise(floor(q*118.)))*coast;
        let ink = vec3<f32>(.19,.72,1.)*(.12+.48*coast+.29*grid+rim+.55*scan);
        return ink*(.88+.12*sin(p.y*206.))+vec3<f32>(1.1,.56,.18)*lights;
    }
    let uv = vec2<f32>(select(p.x,-p.z,abs(n.x)>.68),p.y)*code.z;
    let ink = mix(vec3<f32>(.18,.77,.96),vec3<f32>(1.,.18,.08),code.y);
    let fine = fract(uv*vec2<f32>(11.,16.));
    let grid = step(.95,max(fine.x,fine.y));
    let glass = vec3<f32>(.012,.026,.047)+ink*(.049+.098*grid);
    if code.x<.54 {
        let line = floor(uv.y*10.);
        let bar = step(.34,fract(uv.y*10.))*step(.21,fract(uv.x*19.));
        let width = .38+.24*sin(line*9.6+t)+.12*cos(t*2.3);
        let lit = step(fract(uv.x*1.24+.31*line),width);
        return glass+ink*(.63*bar*lit+.08*sin(t+uv.x*3.));
    }
    if code.x<.83 {
        let x = fract(.75*uv.x-t*.31);
        let a = .32*exp(-290.*(x-.41)*(x-.41))*sin(57.*x)+.036*sin(x*13.);
        let d = abs(fract(1.55*uv.y+.5)-.5-a);
        return glass+ink*(1.-smoothstep(.014,.048,d))*(.82+.18*x);
    }
    // Recessed sector plots. The grid continues through the mullions.
    let cell = floor(uv*2.);
    let site = fract(uv*2.)-.5;
    let sweep = smoothstep(.89,1.,cos(uv.x*2.8-t*.93));
    let active_cell = smoothstep(.58,.87,concourse_noise(cell*4.));
    let arc = exp(-abs(length(site)-.22)*48.);
    let path = abs(sin(uv.x*1.6+uv.y*3.2+.51*sin(uv.y*6.)));
    return glass+ink*(.15*sweep+.42*exp(-path*25.)+.18*grid)
           +vec3<f32>(.94,.54,.28)*active_cell*(arc+.73*exp(-length(site)*19.));
}

// Glass and inlaid stone for the Exchange residence. The final two channels
// on the skyline panels hold the centre of the sun in the plane of the wall.
fn estate_glass(p:vec3<f32>, n:vec3<f32>, ray:vec3<f32>, code:vec3<f32>) -> vec3<f32> {
    let t = globals.time;
    let side = select(p.x,-p.z,abs(n.x)>.72);
    let rim = 1.-abs(dot(ray,n));
    if code.x<.22 {
        let q = vec2<f32>(side,p.y+t*1.46);
        let rain = concourse_noise(q*vec2<f32>(31.,1.49));
        let foam = concourse_noise(q*vec2<f32>(91.,5.2));
        let fall = .58*rain+.42*foam;
        let crest = smoothstep(.57,.84,fall);
        let mist = 1.-smoothstep(.59,.92,p.y+.19*foam);
        return mix(vec3<f32>(.024,.097,.13),vec3<f32>(.32,.78,.78),fall*fall)
            + vec3<f32>(.61,.75,.79)*(.67*crest+.24*rim+.34*mist);
    }
    if code.x<.4 {
        let q = p.xz*vec2<f32>(7.,13.);
        let a = concourse_noise(q+vec2<f32>(t*.4,-t));
        let b = concourse_noise(q*1.6+vec2<f32>(a*2.,.72*t));
        let ripple = sin(p.z*22.+t*3.+a*5.);
        let gleam = smoothstep(.61,.94,b+.115*ripple);
        let reflection = pow(rim,3.)*(.75+.25*ripple);
        return vec3<f32>(.027,.148,.18)*(.70+.68*b)+vec3<f32>(.56,.93,.87)*gleam*.29
            + vec3<f32>(.59,.32,.17)*reflection*reflection;
    }
    if code.x<.58 {
        // Flush inset chase lights along the service lanes.
        let phase = fract(-p.z/16.+t*.37);
        let pulse = exp(-phase*9.);
        return mix(vec3<f32>(.15,.33,.33),vec3<f32>(.44,.94,.96),pulse);
    }
    if code.x<.78 {
        let uv = vec2<f32>(side,p.y)*vec2<f32>(1.34,1.);
        let row = floor(uv.y*11.);
        let dots = step(.35,fract(uv.y*11.))*step(.13,fract(uv.x*16.));
        let w = .45+.31*sin(27.*row+t*.93);
        let bar = 1.-smoothstep(w,w+.022,fract(uv.x+.31*row));
        let ink = mix(vec3<f32>(.23,.85,.93),vec3<f32>(.99,.53,.14),code.y);
        return vec3<f32>(.014,.03,.05)+ink*(.072+.74*bar*dots);
    }
    // Lacquer triptych with three layers of brass rooftops and a beaten gold sun.
    let uv = vec2<f32>(side-code.y*128.,p.y-code.z*8.);
    let r = length(uv);
    let grain = concourse_noise(uv*117.);
    var c = mix(vec3<f32>(.21,.066,.074),vec3<f32>(.041,.029,.075),smoothstep(-.69,1.15,uv.y));
    let gold = vec3<f32>(.92,.57,.23)*(.78+.28*grain);
    c += gold*(.13*exp(-r*1.38)+.52*(1.-smoothstep(.64,.65,r)));
    c += gold*(.66*exp(-abs(r-.775)*116.)+.54*exp(-abs(r-1.13)*146.));
    for (var j=0; j<3; j++) {
        let k = f32(j);
        let x = uv.x*(4.-k*1.24)+13.6*k;
        let id = floor(x);
        let seed = concourse_noise(vec2<f32>(id*16.7,3.93*k));
        let w = abs(fract(x)-.5);
        let h = uv.y+.73+.39*k-1.18*seed+.25*exp(-abs(uv.x));
        let roof = max(h+.8*pow(w*2.,4.),w-.45);
        let trim = exp(-abs(roof)*143.);
        let lamp = step(.85,fract(uv.y*13.))*step(.51,fract(x*5.));
        let stone = vec3<f32>(.035,.067,.085)*(1.5-.48*k);
        c = mix(c,stone+gold*lamp*.51,1.-smoothstep(-.008,.003,roof))+gold*trim*.7;
    }
    return c+gold*.11*rim;
}

// Shipboard finishes. The originals retain their lightmaps, bolts and paint.
// Use metres on the dominant face so wear and seams stay fixed to the hull.
fn spire_orbit(ray:vec3<f32>, old:vec3<f32>, second:bool) -> vec3<f32> {
    let t=globals.time;
    let port=select(vec3<f32>(-.94,-.42,-.17),vec3<f32>(1.,-.34,.16),second);
    // All panes on the bridge see the same horizon, including the side glass.
    // Switch projections inside the windowless companionway between compartments.
    let bow=view.world_position.z < -105. && !second;
    let axis=normalize(select(port,vec3<f32>(-.22,-.31,-1.),bow));
    let tangent=normalize(cross(axis,vec3<f32>(0.,1.,0.)));
    let uv=vec2<f32>(dot(ray,tangent),dot(ray,cross(tangent,axis)));
    let u=ray.xz*4.+ray.y*vec2<f32>(.87,2.);
    let dust=concourse_noise(u)*.52+concourse_noise(u*3.1)*.31+concourse_noise(u*9.7)*.17;
    let band=exp(-abs(ray.y+.16*ray.z-.09)*5.);
    var sky=vec3<f32>(.018,.031,.068)+old*vec3<f32>(.91,1.06,1.2);
    sky+=band*pow(dust,2.)*vec3<f32>(.36,.18,.37);
    let mu=dot(ray,axis);
    let edge=mu-select(.817,.905,bow);
    if edge>0. {
        let land=uv/(.57+sqrt(max(.0,edge))*.52);
        let wind=land*vec2<f32>(5.,15.)+vec2<f32>(t*.002,0.);
        let cloud=.48*concourse_noise(wind)+.26*concourse_noise(wind*2.9)+
            .17*concourse_noise(wind*7.8)+.09*concourse_noise(wind*18.);
        let day=smoothstep(-.2,.51,uv.x+.48*uv.y+.18);
        let haze=smoothstep(.33,.67,cloud);
        let cities=pow(concourse_noise(floor(land*389.)),12.)*smoothstep(.28,.6,cloud);
        let night=vec3<f32>(.018,.036,.104)+vec3<f32>(.92,.42,.12)*cities;
        sky=mix(night,mix(vec3<f32>(.08,.22,.39),vec3<f32>(.83,.77,.65),haze),day);
        sky+=vec3<f32>(.09,.17,.22)*exp(-edge*22.);
    }
    sky+=vec3<f32>(.35,.69,1.)*(.61*exp(-abs(edge)*174.)+.26*exp(-abs(edge)*24.));
    let sun=normalize(axis+select(vec3<f32>(0.,.67,-.23),vec3<f32>(-.24,.409,.03),bow));
    let sunward=max(0.,dot(ray,sun));
    return sky+vec3<f32>(1.,.55,.26)*(.44*pow(sunward,47.)+2.8*pow(sunward,1694.));
}

// Recessed displays use panel-local coordinates, independent of the wall angle.
fn spire_display(uv:vec2<f32>, mode:f32) -> vec3<f32> {
    let t=globals.time;
    let q=uv*2.-1.;
    let grid=abs(fract(uv*vec2<f32>(24.,14.)+.5)-.5);
    let reticle=length((q-vec2<f32>(-.28,0.))*vec2<f32>(1.45,1.));
    let sweep=vec2<f32>(cos(t*.68),sin(t*.68));
    let accent=select(vec3<f32>(.18,.86,1.),vec3<f32>(1.,.49,.13),mode>.48);
    let cell=floor(uv*vec2<f32>(9.,16.));
    let data=concourse_noise(cell+floor(t*1.7));
    var lines=.17*(1.-smoothstep(.012,.067,min(grid.x,grid.y)));
    if q.x<.34 && mode<.7 {
        let radial=abs(fract(reticle*5.+.5)-.5);
        lines+=.53*(1.-smoothstep(.02,.076,radial))*(1.-step(.82,reticle));
        let dotp=dot(sweep,vec2<f32>((q.x+.28)*1.45,q.y));
        lines+=.55*exp(-abs(reticle-dotp)*32.)*(1.-step(.8,reticle));
        lines+=.3*exp(-abs(q.y)*104.);
    } else {
        let stripe=abs(fract(uv.y*16.)-.5);
        lines+=step(.35,data)*(1.-smoothstep(.09,.2,stripe))*.76;
    }
    lines+=.79*step(.90,abs(q.y));
    let tube=.88+.12*cos(uv.y*491.);
    return vec3<f32>(.016,.036,.071)+accent*(lines+.075)*tube;
}

fn spire_finish(p:vec3<f32>, n:vec3<f32>, ray:vec3<f32>, raw:vec3<f32>, code:vec3<f32>, second:bool) -> vec3<f32> {
    let id=select(-code.r,round(-code.r),code.r < -63.);
    if id==70. || id==72. {
        return spire_orbit(ray,select(raw,vec3<f32>(0.),id==72.),second);
    }
    let t=globals.time;
    let xy=vec2<f32>(p.x,-p.z);
    let dist=length(p-view.world_position);
    let v= -ray;
    let r=reflect(ray,n);
    let facing=1.-clamp(abs(dot(n,v)),0.,1.);
    let along=select(vec2<f32>(p.x,p.y),vec2<f32>(-p.z,p.y),abs(n.x)>abs(n.z));
    let uv=select(along,xy,abs(n.y)>.73);
    let grain=concourse_noise(uv*vec2<f32>(97.,172.))-.5;
    let patina=concourse_noise(uv*4.63)-.5;
    let scuff=concourse_noise(uv*vec2<f32>(13.,71.))-.5;
    let deck=id==66. && abs(n.y)>.8;
    let repair=select(length(xy-vec2<f32>(50.1,34.)),length(xy-vec2<f32>(62.3,100.4)),second);
    let heat=exp(-.27*repair);
    let amber=vec3<f32>(1.,.29,.075);
    let blue=vec3<f32>(.46,.79,1.);
    let flash=smoothstep(.4,.97,sin(t*2.18+.13*p.x-.09*p.z));
    let light=clamp(dot(raw,vec3<f32>(.29,.6,.11)),.0,1.);
    let fixture=id<63.;
    let family=floor((id-49.+.25)*.5);
    var base=vec3<f32>(id-49.-2.*family,code.gb);
    if fixture && family==5. { return spire_display(code.gb,base.r); }
    if fixture && family==1. {
        let alarm=base.r>.94 && base.g<.24;
        return base*(select(1.18,.48+.97*flash,alarm)+.05*grain-.12*facing);
    }
    var gloss=.42;
    let grey=vec3<f32>(.57,.63,.68);
    if !fixture {
        base=mix(grey,clamp(raw,vec3<f32>(.02),vec3<f32>(1.)),.34)*(.18+.57*light);
        if id==65. { base=vec3<f32>(.68,.086,.05)*(.55+.96*light); }
        if id==69. { base=vec3<f32>(.24,.30,.36)*(.62+.73*light); gloss=.76; }
        if id==68. { base=vec3<f32>(.24,.29,.33)*(.55+.89*light); gloss=.07; }
        if id==71. { base=raw*.87; }
        if id==67. {
            let lens=select(.87,.53,p.y < select(-.16,1.1,second || xy.y>105.));
            return mix(raw,blue,.26)*(.14+lens*light);
        }
        if id==66. {
            base=vec3<f32>(.13,.175,.226)*(.71+.8*light);
            gloss=.86;
        }
    } else {
        gloss=select(.72,.13,family==6.);
    }
    var seam=1.;
    if !fixture && (deck || id==64. || id==65.) {
        let tile=uv/select(vec2<f32>(1.58,.81),vec2<f32>(.84,1.19),deck);
        let local=abs(fract(tile)-.5);
        let edge=.5-max(local.x,local.y);
        let aa=clamp(.00094*dist,.002,.032);
        let join=1.-smoothstep(.002,.006+aa,edge);
        let roll=1.-smoothstep(.001,.004+aa,abs(edge-.013));
        let screw=1.-smoothstep(.004,.009+aa,length(local-.46));
        seam=1.+(.18*roll-.68*join-.44*screw)*min(1.,.012/aa);
        base*=.9+.15*concourse_noise(floor(tile)*7.85);
    }
    let overhead=max(0.,n.y+.27);
    let key=normalize(vec3<f32>(.46,.86,-.32));
    let edge=pow(facing,3.);
    let streak=exp(-abs(r.y-.22)*11.);
    let metal=(.135*edge+.102*streak+.51*lumen_spec(n,v,key,.41,.052))*gloss;
    let scratch=.98+.079*grain+.105*patina+.063*scuff;
    let keylight=vec3<f32>(.083,.104,.138)+blue*(.045+.085*overhead+.18*max(0.,dot(n,key)));
    var spill=vec3<f32>(0.);
@if(FITTED_LIGHTS) {
    if dist<30. {
        let lit=fitted_lights(p,n,n,n,true,VIS_ROOMS,no_casters(),1.,1.,.48,false,true,false,v,.53,vec3<f32>(.04));
        spill=min(vec3<f32>(.74),sqrt(max(vec3<f32>(0.),lit.lit)));
    }
}
    let hot=heat*(.72+.18*sin(t*4.)+.074*sin(t*7.));
    let station=select(xy.y,xy.x,(!second && abs(xy.y-20.71)<4.4 && xy.x>20.7) ||
        (second && xy.y>115.) || (!second && xy.y>116. && xy.y<125. && xy.x<25.));
    let pool=.5+.5*cos(1.342*station-1.);
    let warning=pow(.5+.5*cos(.52*station+.3),4.);
    let tint=mix(vec3<f32>(.66,.92,1.),vec3<f32>(1.,.178,.06),warning);
    let ambient=keylight+spill*.24+tint*(.084+.28*pool+.63*warning*flash)+amber*(hot+.056*flash);
    var colour=base*ambient*scratch+blue*metal+spill*.019;
    if deck {
        let reflected=district_image(p,n,ray,grain+.41*patina);
        let floor_z=select(-1.275,0.,second || xy.y>105.);
        let hit=xy+vec2<f32>(r.x,-r.z)*((floor_z+2.86-p.y)/max(.06,r.y));
        let parallel=select(hit.yx,hit,(!second && abs(xy.y-20.71)<4.4 && xy.x>20.7) ||
            (second && xy.y>115.) || (!second && xy.y>116. && xy.y<125. && xy.x<25.));
        let row=abs(fract(parallel.x/4.68-.034)-.5)*4.68;
        let shine=exp(-3.4*max(0.,row-.46))*(.39+.17*scuff+.3*patina);
        colour+=reflected*(.139+.23*edge)+tint*shine*(.19+.41*edge);
        colour+=amber*(hot*.27+flash*.087*warning);
    }
    var ao=1.;
    if dist<14. && (!fixture || deck) {
        ao=mix(1.,bay_contact(p,haven_vector(n)),1.-smoothstep(7.,14.,dist));
    }
    let smoke=.012+.035*heat;
    let air=mix(vec3<f32>(.125,.195,.27),vec3<f32>(.61,.24,.105),heat);
    return mix(colour*ao*seam,air,1.-exp(-smoke*dist));
}


fn district_kind(red:f32) -> f32 {
    return floor((-red-49.+.25)*.5);
}


// Aged metal, opal glass, oxidised iron, wet pipework, spun gold,
// running water and scavenged canvas. Coordinates stay fixed to the room.
fn district_finish(p:vec3<f32>, n:vec3<f32>, ray:vec3<f32>, code:vec3<f32>) -> vec3<f32> {
    let tag = -code.x-49.;
    let kind = district_kind(code.x);
    let district = (lights.enhanced >> 18u) & 15u;
    let sewer = district==1u;
    let club = district==3u || district==4u || district==8u;
    let base = vec3<f32>(tag-2.*kind,code.yz);
    let q = vec2<f32>(p.x+.67*p.z,p.y+.31*p.x-.5*p.z);
    let rough = concourse_noise(q*6.);
    let grain = concourse_noise(q*114.)-.5;
    let fres = pow(1.-clamp(abs(dot(n,ray)),0.,1.),3.);
    if kind==1. {
        if district==6u {
            return base*(.84+.14*rough+.089*grain-.07*fres);
        }
        if club {
            let lens = mix(base,vec3<f32>(.8,.78,.67),.19);
            var flicker = 1.;
            if district!=3u && base.r>.94 && base.r<.98 && base.g<.21 {
                let t = globals.time+floor(p.x*.2-p.z*.11);
                flicker -= .58*smoothstep(1.13,1.48,sin(t*3.1)+.52*sin(t*22.7));
            }
            return lens*(.89+.12*rough+.09*grain-.14*fres)*flicker;
        }
        if sewer {
            // Dirt collecting on the protective glass dulls the coloured tubes.
            let soot = concourse_noise(q*vec2<f32>(19.,3.));
            let lens = mix(base,vec3<f32>(.69,.70,.53),.35);
            return lens*(.82+.23*soot+.115*grain-.19*fres);
        }
        return base*(1.17+.07*grain-.15*fres);
    }
    if kind==5. {
        if district==6u { return estate_glass(p,n,ray,base); }
        if district==5u { return command_glass(p,n,ray,base); }
        if club { return pit_instrument(p,n,base,grain); }
        if base.r < .04 {
            return sewer_water(p,n,ray,round(base.r*255.));
        }
        let flow = vec2<f32>(q.x*31.,p.y*1.8+globals.time*4.6);
        return base*(.34+.68*concourse_noise(flow)+fres*.5);
    }
    let r = reflect(ray,n);
    let lap = concourse_noise(q*1.8);
    let stripe = concourse_noise(vec2<f32>(q.x*12.,p.y*.76));
    let pit = smoothstep(.57,.79,.56*lap+.23*rough+.21*stripe+.18*grain);
    let key = max(0.,dot(n,normalize(vec3<f32>(.55,.86,-.27))));
    let bounce = bay_bounce(p,haven_vector(n),haven_vector(-ray));
    let lighting = .41+.24*key+.11*n.y+.22*(rough-.5)+grain*.14;
    let contact = bay_contact(p,haven_vector(n));
    if kind==6. {
        if district==6u {
            let weave = .046*sin(144.*q.x)*cos(143.*q.y);
            let pile = .058*cos(24.*q.x+2.*lap)*sin(17.*q.y);
            return base*(lighting+.23*lap+weave+pile+.35*fres)*contact+.24*bounce;
        }
        let thread = sin(q.x*115.)*sin(q.y*98.);
        return base*(lighting+.09*thread-.3*pit+.28*fres)*contact+bounce*.24;
    }
    if district==6u && (kind==4. || kind==0.) {
        let line = exp(-abs(r.y-.44+.07*grain)*12.);
        let glint = .045+.16*line+.24*fres;
        let brass = kind==4.;
        let sheen = select(vec3<f32>(.66,.59,.66),vec3<f32>(1.,.64,.29),brass);
        return (base*(lighting+.18*lap)+sheen*glint*(.7+.41*rough))*contact+.38*bounce;
    }
    if district==5u && kind==0. {
        let brushed = concourse_noise(vec2<f32>(q.x*5.,p.y*261.+p.z*.4));
        let glint = exp(-abs(r.y-.42+.04*grain)*15.);
        let alloy = base*(lighting+.13*(brushed-.5)+.22*stripe);
        let shine = vec3<f32>(.7,.83,1.)*(.031+.15*fres+.13*glint);
        return (alloy+shine*(.49+.59*rough))*contact+.46*bounce;
    }
    let oxide = select(.28, .93, kind==2. || kind==3.)*pit;
    let albedo = mix(base,vec3<f32>(.40,.17,.082)*(.7+stripe),oxide);
    let cut = abs(r.y-.49+.04*grain);
    let strip = exp(-cut*21.)+.28*exp(-cut*5.);
    let glint = (.08+.36*fres+strip*.25)*(1.-oxide);
    let env = mix(vec3<f32>(.38,.74,.90),vec3<f32>(1.,.62,.3),.5+.49*r.x);
    let gloss = select(.75,1.35,kind==3. || kind==4.);
    var direct = vec3<f32>(.08);
    var detail = vec3<f32>(0.);
@if(FITTED_LIGHTS) {
    let lit = fitted_lights(p,n,n,n,true,VIS_ROOMS,no_casters(),1.,1.,.13,
        false,true,true,-ray,select(clamp(.46-.15*gloss+.21*oxide,.22,.7),.48+.24*oxide,sewer),vec3<f32>(.095));
    direct = .34*min(vec3<f32>(1.55),sqrt(max(vec3<f32>(0.),lit.lit)));
    detail = .18*min(vec3<f32>(1.5),sqrt(max(vec3<f32>(0.),lit.spec)));
}
    if sewer || club {
        // Temper the exposed alloy with the same olive-grey iron as the
        // original rails. Rust dulls the reflected lamps, especially at joints.
        let luma = dot(base,vec3<f32>(.30,.59,.11));
        let iron = mix(base,luma*vec3<f32>(1.,.97,.88),select(.38,.21,club));
        let scale = vec3<f32>(.32,.178,.097)*(.55+.86*stripe);
        let alloy = mix(iron,scale,oxide);
        let soot = .76+.18*stripe+.20*lap;
        let lit_metal = alloy*(lighting+direct)*soot;
        let sheen = (1.-oxide)*(.061+.19*fres+.116*strip)*(.59+.44*rough);
        let fill = vec3<f32>(.48,.48,.415)+direct*.82;
        return (lit_metal+detail*.86+sheen*fill)*contact+bounce*.3;
    }
    if n.y>.95 && kind==0. && p.y<.03 {
        detail += (.16+.26*fres)*district_image(p,n,ray,grain);
    }
    return (albedo*(lighting+direct)+detail+glint*gloss*mix(env,albedo,select(.23,.77,kind==4.)))*contact+bounce*.32;
}

// Keep the baked shadows, add deposits that bridge UV seams and a broken
// grazing sheen on the deck. The wet line follows the actual waterworks.
// Matched by grass/wetland.rs in game XY. Shorter wavelengths only
// perturb the margin so the reeds stay on the banks at every distance.
fn marsh_level(xy:vec2<f32>) -> f32 {
    let q = xy-vec2<f32>(250.,200.);
    return .48*sin(.68*q.x+.32*q.y) + .31*sin(.46*q.y-.23*q.x) + .21*sin(1.17*q.y+.92*q.x);
}

// Displaced, flattened pebbles with an occluded foot and a wet bevel.
// Each ellipse and its shadow fit inside their jittered cell.
fn scree_layer(xy:vec2<f32>, noise:f32, light:vec2<f32>) -> vec2<f32> {
    let cell = floor(xy);
    var h = fract(vec3<f32>(cell.xyx)*vec3<f32>(.1031,.11369,.13787));
    h += dot(h,h.yzx+19.19);
    h = fract((h.xxy+h.yzz)*h.zyx);
    let point = fract(xy)-(.5+(h.xy-.5)*.34);
    let local = vec2<f32>(point.x+point.y*(h.z-.5)*.9,point.y*(1.05+.83*h.y));
    let radius = .093+.148*h.z;
    let edge = mix(length(local),max(abs(local.x),abs(local.y)),.54*h.x)/radius+.24*noise;
    let occlusion = 1.-smoothstep(.77,1.44,edge);
    let cover = 1.-smoothstep(.81,1.02,edge);
    let dome = sqrt(max(0.,1.-edge*edge));
    let side = dot(local/radius,light);
    let shine = smoothstep(.41,.88,side)*smoothstep(.29,.59,edge);
    let facet = (.57*dome+.34*side+.39*h.x+.18*noise+.47*shine);
    return vec2<f32>(cover*facet,occlusion);
}

fn district_surface(p:vec3<f32>, n:vec3<f32>, old:vec3<f32>, room:bool, id:u32, kind:f32) -> vec3<f32> {
    let delta = p-view.world_position;
    let d = length(delta);
    let ray = delta/max(.001,d);
    let cool = vec3<f32>(.35,.72,.78);
    let warm = vec3<f32>(1.,.54,.24);
    var air = vec3<f32>(.17,.22,.29);
    var dye = vec3<f32>(.96,1.,1.06);
    var density = .004;
    var grime = .28;
    if id==1u {
        air=vec3<f32>(.12,.32,.34);
        dye=vec3<f32>(.82,1.04,1.09);
        density=.018;
        grime=1.;
    } else if id==2u {
        air=vec3<f32>(.39,.35,.34);
        dye=vec3<f32>(1.08,.94,.89);
        density=.009;
        grime=.93;
    } else if id==3u {
        dye=vec3<f32>(.85,.99,1.12);
        grime=.62;
    } else if id==4u || id==8u {
        dye=vec3<f32>(1.09,.91,.90);
        air=vec3<f32>(.33,.21,.21);
        grime=.81;
    } else if id==5u {
        dye=vec3<f32>(.88,.96,1.11);
        grime=.11;
    } else if id==6u {
        dye=vec3<f32>(1.09,.96,.90);
        air=vec3<f32>(.42,.26,.28);
        grime=.055;
    }
    let fog = min(.74,1.-exp(-density*max(0.,d-2.)));
    // Carry the masonry's lime deposits, runoff and damp line across fitted
    // metal. Leave water and illuminated glass on their own shading paths.
    let fitting = kind>=0.;
    let club = id==3u || id==4u || id==8u;
    let hardware = fitting && (id==1u || club) && kind!=1. && kind!=5.;
    if !hardware && (!room || fitting) {
        let faded = mix(old,air,fog*.83);
        if id==1u { return sewer_air(ray,d,faded); }
        if id==4u { return exhaust_air(ray,d,faded); }
        if id==8u { return pit_air(ray,d,faded); }
        return faded;
    }
    let flat = smoothstep(.78,.98,n.y);
    let q = mix(vec2<f32>(p.x+.84*p.z,p.y),p.xz,flat);
    let blotch = concourse_noise(q*.68);
    let scale = concourse_noise(q*5.4);
    let streak = concourse_noise(q*vec2<f32>(24.,1.1));
    let speckle = concourse_noise(q*94.)-.5;
    let crust = smoothstep(.54,.79,.49*blotch+.28*scale+.23*streak+.11*speckle);
    var wet = smoothstep(.38,.56,blotch+.17*(scale-.5)+.035*speckle);
    // Ground beyond the Outcast settlement. Mud islands follow the runoff
    // between columns. The crash furrow exposes a lower, charred stratum.
    let outskirts = id==2u && (p.x>258. || -p.z>210. || (p.x<180. && -p.z>186.)
                              || (p.x-p.z>453. && p.y>2.98));
    let soil = outskirts && flat>.86 && p.y<3.43 && p.y>0.;
    var growth = 0.;
    var shore = 0.;
    var scorch = 0.;
    var ripple = 0.;
    if soil {
        let xy = vec2<f32>(p.x,-p.z);
        let level = marsh_level(xy);
        let relief = level+.28*(blotch-.5)+.14*(scale-.5)+.031*speckle;
        growth = smoothstep(-.26,.19,level+.5*(blotch-.5));
        scorch = (1.-smoothstep(2.1,4.4,abs(dot(xy-vec2<f32>(312.,245.),vec2<f32>(.67,-.74)))))
                 * (1.-smoothstep(7.,12.,length(xy-vec2<f32>(312.,245.))));
        wet = smoothstep(.385,.43,relief)*(1.-scorch);
        shore = smoothstep(.21,.39,relief)*(1.-smoothstep(.41,.5,relief));
        let cell = floor(xy*.87);
        let salt = concourse_noise(cell*13.1);
        let centre = fract(xy*.87)-vec2<f32>(.38+.23*salt,.61-.21*salt);
        let phase = fract(globals.time*.59+salt*9.);
        let ring = length(centre)-phase*.34;
        ripple = cos(ring*159.)*exp(-abs(ring)*30.)*(1.-phase)*smoothstep(.02,.12,phase);
    }
    let grazing = pow(1.-clamp(abs(dot(ray,n)),0.,1.),3.);
    let fresnel = (.04+.19*grazing)*flat;
    let corrosion = mix(vec3<f32>(.16,.072,.041),vec3<f32>(.065,.11,.087),flat);
    let flecks = (.15*speckle+.19*(scale-.5)+.15*(streak-.5))*(1.-smoothstep(8.,30.,d));
    let tint = select(dye,vec3<f32>(1.04,.99,1.),hardware && !club);
    var body = old*tint*(1.+flecks*(.47+grime));
    body = mix(body,corrosion,crust*grime*.46);
    let pool = mix(cool,warm,smoothstep(.25,.77,concourse_noise(q*vec2<f32>(.24,.1))));
    if id==1u {
        // Sludge on the tread, carbonate streaks down the walls. Match the
        // distinct waterlines at the step down to the lair and the lower sumps.
        let y = -p.z;
        var level = 29.86;
        if y<101. { level=21.87; }
        else if y<154. { level=select(25.51,27.9,p.x>272.); }
        else if y>265. && y<328. { level=23.95; }
        else if y>=328. && y<358. && p.x>208. { level=23.95+.2*(y-328.); }
        let h = p.y-level;
        let tide = (1.-smoothstep(.07,.74,h+.21*blotch)) * (1.-flat);
        let scale_line = exp(-abs(h-.47-.085*blotch-.054*scale)*23.) * (1.-flat);
        let film = smoothstep(.34,.67,.53*blotch+.29*scale+.18*streak+.12*speckle);
        let seep = smoothstep(.48,.74,.52*streak+.31*blotch+.17*scale)*(1.-flat);
        let algae = (.23+.63*tide)*film;
        let lime = vec3<f32>(.52,.58,.42)*(.55+.56*scale);
        body = mix(body,body*vec3<f32>(.66,.89,.53)+vec3<f32>(.06,.091,.037),algae);
        body *= 1.-.33*seep-.27*tide;
        body += lime*(scale_line*(.13+.34*film)+.123*seep);
        if flat>.81 && h<.32 {
            let runoff = concourse_noise(p.xz*vec2<f32>(.72,1.27)+.14*scale);
            wet = smoothstep(.46,.54,.58*runoff+.31*blotch+.11*scale+.03*speckle);
            let bubbles = smoothstep(.72,.93,scale+.16*speckle);
            let oil = mix(vec3<f32>(.026,.084,.069),vec3<f32>(.142,.096,.044),blotch);
            body = mix(body,.48*body+oil*(.51+.5*bubbles),wet);
            let sparkle = pow(max(0.,1.-abs(reflect(ray,n).y-.32+.046*speckle)),21.);
            body += pool*wet*sparkle*(.075+.13*scale);
        }
    }
    if soil {
        let xy = vec2<f32>(p.x,-p.z);
        let near = 1.-smoothstep(6.,17.,d);
        let grit = concourse_noise(xy*48.)-.5;
        let tuft = concourse_noise(xy*2.2+.31*blotch);
        let moss = smoothstep(.37,.72,tuft+.26*(scale-.5)+.17*grit)*(.24+.76*growth)*(1.-scorch);
        let ridges = concourse_noise(xy*vec2<f32>(8.,13.)+blotch*.73);
        let clods = smoothstep(.24,.73,ridges*.63+scale*.37+.19*grit);
        let loam = mix(vec3<f32>(.125,.097,.087),vec3<f32>(.31,.236,.159),.22+.45*blotch+.33*clods);
        let peat = mix(loam,vec3<f32>(.169,.228,.119)*(.84+.56*clods),moss);
        let earth = mix(peat,vec3<f32>(.075,.061,.062),scorch);
        // Preserve direct light and shadow while suppressing repeated seams
        // in the old floor. Remove most of its relief under standing water.
        let lamp = max(vec3<f32>(0.),old-.25);
        body = body*.29 + earth*.67 + lamp*.43;
        body *= (1.-.41*shore-.17*scorch)*(1.+near*(.25*grit+.14*speckle));
        if d<17. && wet<.99 {
            let turning = mat2x2<f32>(.8,.6,-.6,.8);
            let stones = scree_layer(turning*(xy*5.91)+.12*scale,grit,vec2<f32>(-.53,.77));
            let gravel = scree_layer(xy*15.6+.17*ridges,speckle,vec2<f32>(-.15,.91));
            let bed = smoothstep(.36,.74,tuft+.19*scale-.28*moss);
            let chips = (stones*bed+gravel*.59)*near*(1.-wet);
            body = body*(1.-.49*chips.y) + vec3<f32>(.186,.178,.164)*chips.x;
        }
        let bottom = vec3<f32>(.039,.061,.061)+.017*scale+lamp*.47;
        body = mix(body,bottom,wet);
    }
    if id==8u && flat>.81 && !fitting && (abs(p.y-3.75)<.12 || abs(p.y-.79)<.12) {
        // Lube tracked out of the pit. Pool it beneath the strip-down rig
        // and the two bike cradles. Keep the floor grates visible through it.
        let xy=vec2<f32>(p.x,-p.z);
        let rig=length((xy-vec2<f32>(82.23,89.4))*vec2<f32>(.27,.5));
        let bay=length(vec2<f32>(abs(xy.x-65.85)-5.625,xy.y-54.)*vec2<f32>(.62,.25));
        let oil=1.-smoothstep(.91,1.13,min(rig,bay)+.86*(blotch-.5)+.25*(scale-.5)+.05*speckle);
        let trail=abs(abs(xy.y-86.3+.16*sin(xy.x*.6))-.73);
        let tread=(1.-smoothstep(.05,.15,trail))*smoothstep(.3,.73,scale);
        body *= 1.-.31*tread;
        body = mix(body,body*vec3<f32>(.4,.45,.5)+vec3<f32>(.022,.03,.033),oil);
        wet=max(wet*.77,oil);
    }

    if flat>.9 && d<19. && (wet>.22 || grime<.3) && !hardware {
        let reflection = district_image(p,n,ray,select(speckle,.25*speckle+2.*ripple,soil));
        let amount = select(.12+.24*grazing,.24+.47*grazing,soil);
        body += reflection*amount*mix(.93,wet,grime)*(1.-smoothstep(12.,19.,d));
    }
    if soil {
        let sky = mix(vec3<f32>(.26,.40,.46),pool,.16);
        let glint = smoothstep(.55,.9,streak)*smoothstep(.47,.71,scale);
        body += sky*wet*(.10+.43*grazing+.23*ripple+.07*glint);
    } else {
        body = body*(1.-.16*flat*wet*grime)+fresnel*pool*mix(.27+wet,1.1,1.-grime);
    }
    body += .025*dye*(.55+.45*n.y);
    if id==5u {
        // Brushed panels and a darker tread below the cool overhead strips.
        let seam = concourse_noise(vec2<f32>(q.x*3.,q.y*207.));
        let edge = exp(-abs(p.y-.16)*6.)*(1.-flat);
        let steel = dot(body,vec3<f32>(.28,.6,.12));
        body = mix(body,steel*vec3<f32>(.83,.92,1.),.24);
        body *= .83+.14*(seam-.5)-.19*edge;
        let strip = exp(-abs(abs(p.x-.67)-1.73)*4.)*smoothstep(-4.,-2.,-p.z)*(1.-smoothstep(27.,29.,-p.z));
        let rim = exp(-abs(length(p.xz-vec2<f32>(66.57,-4.68))-4.49)*3.);
        body += flat*vec3<f32>(.37,.039,.023)*(strip+rim)*(.46+grazing);
    }
    if id==6u {
        let hangar = -p.z<76.84 && p.x>37.2;
        let high = smoothstep(.3,2.2,p.y);
        let vein = abs(sin(q.x*2.7+q.y*3.9+blotch*12.+scale*1.2));
        let marble = exp(-vein*19.)*(.08+.14*scale);
        if hangar {
            let luma = dot(body,vec3<f32>(.27,.62,.11));
            body = mix(body,luma*vec3<f32>(.69,.78,.91),.29+.21*flat)*(.83-.17*flat);
            let guide = abs(abs(p.x-61.86)-18.78);
            body += vec3<f32>(.061,.24,.29)*flat*exp(-guide*2.3);
        } else {
            let sheen = vec3<f32>(.23,.134,.079)*marble;
            body *= .82-.09*high+.049*scale;
            body += flat*(sheen-.21*body*marble);
            let r = length(p.xz-vec2<f32>(59.237,-109.754));
            let glint = exp(-abs(r-5.86+.13*(blotch-.5))*1.71);
            body += flat*vec3<f32>(.21,.114,.034)*glint;
        }
    }
    let aged = mix(body,air,fog);
    if id==1u { return sewer_air(ray,d,aged); }
    if id==4u { return exhaust_air(ray,d,aged); }
    if id==8u { return pit_air(ray,d,aged); }
    return aged;
}

// The two residential rings share their centre and lamp pitch. Reflect
// the local section of the ceiling in the polished stone below it.
fn upper_city(p:vec3<f32>, n:vec3<f32>, old:vec3<f32>, room:bool) -> vec3<f32> {
    let ray = p-view.world_position;
    let dist = length(ray);
    let v = -ray/max(.001,dist);
    let floor_mask = smoothstep(.84,.98,n.y)*(1.-smoothstep(.04,.28,abs(p.y)));
    let warm = vec3<f32>(1.,.62,.31);
    let cool = vec3<f32>(.28,.60,1.);
    if (lights.enhanced & NORTH_BIT)!=0u {
        // Exterior room meshes already received the full Horizon lighting.
        if (lights.enhanced & HORIZON_BIT)!=0u { return old; }
        // Leave the backdrop and characters alone. The bridge opens to
        // the sunset, with a cool shadow under the covered approaches.
        if !room || p.y>48. { return old; }
        let open = smoothstep(69.,84.,-p.z)*(1.-smoothstep(110.,121.,-p.z));
        let sky = max(0.,dot(n,normalize(vec3<f32>(.7,.28,-.38))));
        let edge = pow(1.-abs(clamp(dot(n,v),-1.,1.)),3.);
        let haze = 1.-exp(-.002*dist*open);
        let tint = mix(vec3<f32>(.88,.94,1.05),vec3<f32>(1.02,.89,.97),open);
        var sheen = (.053*cool+.081*warm*open)*floor_mask*edge;
        if floor_mask>.5 && p.x>121. && p.x<222. && abs(p.z+97.5)<9. {
            // Project the paired ribs and market lights onto the polished
            // deck. The ribs start at the west abutment, 18.75 m apart.
            let xy = vec2<f32>(p.x,-p.z-97.5);
            let hit = xy+vec2<f32>(-v.x,v.z)*(4.86/max(.045,v.y));
            let arc = abs(fract((hit.x-133.125)/18.75+.5)-.5)*18.75;
            let streak = exp(-arc*1.64)*(1.-smoothstep(5.,8.,abs(hit.y)));
            let side = exp(-abs(abs(hit.y)-6.68)*1.8);
            let grit = concourse_noise(xy*vec2<f32>(19.1,28.5));
            let zone = smoothstep(121.,130.,hit.x)*(1.-smoothstep(210.,221.,hit.x));
            let image = (.21*warm*streak+.13*cool*side)*zone;
            let ao = bay_contact(p,haven_vector(n));
            let shade = clamp(.46+.54*ao,.55,1.);
            let gloss = (.72+.47*grit)*edge;
            let slab = xy/vec2<f32>(1.875,1.25);
            let joint = abs(fract(slab+.5)-.5);
            let bevel = 1.-smoothstep(.003,.008+min(.064,dist*.00091),min(joint.x,joint.y));
            let stone = .73+.094*concourse_noise(floor(slab)*7.3)+.113*grit-.27*bevel;
            let brass = exp(-abs(abs(xy.y)-3.18)*67.);
            let pool = exp(-abs(abs(xy.y)-5.55)*1.84);
            let tinting = mix(vec3<f32>(.97,.88,.99),vec3<f32>(.67,.71,.91),smoothstep(3.24,3.43,abs(xy.y)));
            let deck = old*stone*tinting+warm*(.32*brass+.086*pool)+sheen;
            return mix(deck*shade+image*gloss,vec3<f32>(.59,.38,.45),haze);
        }
        return mix(old*tint+sheen+.053*warm*sky*open,vec3<f32>(.59,.38,.45),haze);
    }
    if !room {
        let fill = .025+.039*max(0.,dot(n,vec3<f32>(.35,.86,.37)));
        return old*vec3<f32>(1.04,.97,.97)+fill*vec3<f32>(1.,.83,.71);
    }
    let xy = vec2<f32>(p.x,-p.z)-112.5;
    let radius = length(xy);
    // Custom interiors already include their window and fixture response.
    // Keep the corridor grade on the south lobby and the east lift.
    if radius>31.3 && (xy.x<0. || abs(xy.y)>10.) && abs(xy.x)>10. {
        return old;
    }
    let hall = 1.-smoothstep(29.5,32.,radius);
    let grit = concourse_noise(p.xz*4.6+vec2<f32>(p.y*2.,p.y*5.));
    let grey = dot(old,vec3<f32>(.28,.55,.17));
    var col = mix(old,vec3<f32>(grey),.37)*vec3<f32>(1.08,.91,.98);
    let strip = exp(-abs(radius-26.25)*.74);
    col += warm*(.033+.075*strip)*hall + cool*.028*(1.-hall);
    if floor_mask>.01 {
        let angle = atan2(xy.y,xy.x);
        let a = round(angle*5.092958)*.19634954;
        let lamp = vec2<f32>(cos(a),sin(a))*26.25;
        let ray_xy = vec2<f32>(-v.x,v.z);
        let hit = xy+ray_xy*(2.94/max(.09,v.y));
        let shine = exp(-abs(length(hit)-26.25)*1.7);
        let fade = smoothstep(.04,.22,v.y);
        let edge = pow(1.-clamp(v.y,0.,1.),2.);
        let pool = exp(-.35*length(xy-lamp));
        let gleam = warm*(.14*pool+.28*shine*fade)+cool*.076*edge;
        col += floor_mask*(.84+.22*grit)*mix((warm*.068+cool*.08)*edge,gleam,hall);
    }
    return col*(.978+.043*grit);
}

// Keep the street dark between fittings. On the deck, reflect each local
// lamp about the floor plane and broaden the image along the sightline.
fn lower_city(p:vec3<f32>, n:vec3<f32>, old:vec3<f32>, room:bool) -> vec3<f32> {
    let flats = (lights.enhanced & FLATS_BIT)!=0u;
    let local = vec2<f32>(p.x-112.5,-p.z-112.5);
    let interior = select(0.,smoothstep(29.8,32.6,length(local)),flats);
    let ray = p-view.world_position;
    let dist = length(ray);
    let v = -ray/max(.001,dist);
    let teal = vec3<f32>(.13,.45,.58);
    var result = old*vec3<f32>(.85,.89,1.02);
    if room {
        let level = p.y-select(8.25,0.,flats);
        let up = smoothstep(.74,.98,n.y);
        let grit = concourse_noise(p.xz*2.75+vec2<f32>(p.y*.72,p.y*1.7));
        let cool = .035+.033*grit;
        result += teal*cool*max(0.,1.-max3(old));
        if flats {
            // Warm the wall bays. The broken surface is much drier inside.
            let stain = concourse_noise(p.xz*.54+vec2<f32>(p.y*.31,p.y*.16));
            let wear = (.81+.14*grit+.13*stain);
            let warm = vec3<f32>(1.04,.93,.86);
            result = mix(result,old*warm+vec3<f32>(.045,.029,.028)*max(0.,1.-max3(old)),interior);
            result *= mix(1.,wear,smoothstep(.05,.52,level));
        }
        let deck = up*(1.-smoothstep(.025,.135,abs(level)));
        if deck>.001 && dist<35. {
            let moisture = concourse_noise(p.xz*.71)+.39*grit;
            let wet = smoothstep(.36,.99,moisture);
            let fine = concourse_noise(p.xz*37.)-.5;
            let r = reflect(-v,vec3<f32>(0.,1.,0.));
            var sheen = vec3<f32>(0.);
            let count = min(combat_light_count(),16u);
            for (var i = 0u; i<count; i++) {
                let lamp = light_at(i);
                let d = lamp.position_radius.xyz-p;
                let t = dot(d,r);
                if t>0. && t<lamp.position_radius.w*1.7 && d.y>.1 {
                    let delta = d-r*t;
                    let width = .23+.065*t+.19*grit;
                    let fall = max(0.,1.-t/(lamp.position_radius.w*1.7));
                    let spec = exp(-dot(delta,delta)/(width*width));
                    sheen += lamp.color_multiplier.rgb*fall*spec;
                }
            }
            let amount = deck*(1.-smoothstep(19.,35.,dist))*(1.-.74*interior);
            result *= 1.-amount*wet*.16;
            result += amount*(.16+.39*wet+.14*fine)*min(sheen,vec3<f32>(1.));
        }
    } else {
        result += teal*.12*pow(1.-clamp(dot(n,v),0.,1.),3.);
    }
    if flats {
        // Only the two service lamps opposite one another at 67.5 and
        // 247.5 degrees falter. Localise the dimming to the glass and spill.
        let side = select(-1.,1.,local.y>0.);
        let d = local-side*vec2<f32>(10.046,24.252);
        let range2 = dot(d,d);
        if range2<16. {
            let beat = fract(globals.time*.152+side*.217);
            let dip = 1.-smoothstep(.004,.028,abs(beat-.28));
            let after = 1.-smoothstep(.001,.012,abs(beat-.328));
            let fade = 1.-smoothstep(1.,16.,range2);
            let lens = smoothstep(2.26,2.82,p.y);
            result *= 1.-fade*(.18+.44*lens)*(dip+.47*after);
        }
        return result;
    }
    // Thin blue-grey air in the shafts, with clear silhouettes up close.
    let haze = smoothstep(6.,52.,dist);
    return mix(result,vec3<f32>(.116,.194,.247),.43*haze);
}

// Bar-centred coordinates in metres, with +Z pointing towards the stage.
// A softened image of the panel bands on the cylindrical bar. Intersect
// the reflected ray with the near side so the colours follow the camera.
fn cantina_image(q:vec3<f32>, r:vec3<f32>, rough:f32) -> vec3<f32> {
    let d = safe_normalize(vec3<f32>(r.x,0.,r.z),vec3<f32>(1.,0.,0.)).xz;
    let b = dot(d,q.xz);
    let disc = b*b-dot(q.xz,q.xz)+10.05;
    let reach = -b-sqrt(max(disc,0.));
    if disc<=0. || reach<=0. || r.y<=0. { return vec3<f32>(0.); }
    let hit = q.xz + reach*d;
    let band = atan2(hit.y,hit.x)*1.90986;
    let edge = smoothstep(0.,1.8,disc);
    let pink = vec3<f32>(1.,.15,.37);
    let cyan = vec3<f32>(.16,.56,1.);
    let gold = vec3<f32>(1.,.49,.13);
    let neon = mix(mix(pink,cyan,smoothstep(-.5,.5,cos(band*2.0944))),
                   gold,smoothstep(.16,.87,sin(band*1.5708+.65)));
    let grain = concourse_noise(q.xz*vec2<f32>(31.,47.))-.5;
    let ripple = concourse_noise(q.xz*5.2)-.5;
    let h = q.y+reach*r.y/max(length(r.xz),.025) + rough*(.32*grain+.26*ripple);
    let panel = exp(-abs(h-1.53)*mix(4.,1.9,rough));
    let letters = .45+.55*smoothstep(.03,.31,abs(fract(band+grain*.11)-.5));
    let trim = exp(-abs(h-2.13)*6.)+.64*exp(-abs(h-1.04)*9.)+.4*exp(-abs(h-3.15)*6.);
    return edge*(neon*letters*panel+gold*trim*.63)*(.94+.23*grain+.18*ripple);
}

// A soft cone in a thin layer of stage haze. Measure the distance to
// the sloped beam along only the visible segment from camera to surface.
fn stage_beam(q:vec3<f32>, eye:vec3<f32>, lens:vec2<f32>, slope:vec2<f32>) -> f32 {
    let ray = q-eye;
    let a = eye.xz-lens-slope*(3.52-eye.y);
    let v = ray.xz+slope*ray.y;
    let t = clamp(-dot(a,v)/max(dot(v,v),.0001),0.,1.);
    let h = 3.52-eye.y-t*ray.y;
    let width = .135+.26*clamp(h,0.,3.05);
    let delta = (a+t*v)/width;
    let fade = smoothstep(-.06,.07,h)*(1.-smoothstep(2.78,3.12,h));
    let path = min(1.,min(t,1.-t)*length(ray)/width+.42);
    return path*fade*exp(-1.65*dot(delta,delta))/(1.+.56*max(h,0.));
}

// The arena is detached from the lounges. Its four lamps hang 5.69 m
// above the mat on a six-metre radius. Express the haze in stage-beam
// coordinates so its width and reach scale with the height of the rig.
fn arena_surface(q:vec3<f32>, eye:vec3<f32>, n:vec3<f32>, old:vec3<f32>, room:bool) -> vec3<f32> {
    let warm = vec3<f32>(1.,.43,.12);
    let blue = vec3<f32>(.12,.57,1.);
    let white = vec3<f32>(.88,.92,1.);
    let team = mix(blue,warm,smoothstep(-3.7,3.7,q.x));
    let radius = length(q.xz);
    let view_dir = safe_normalize(eye-q,vec3<f32>(0.,1.,0.));
    let edge = pow(1.-clamp(abs(dot(n,view_dir)),0.,1.),3.);
    let gallery = smoothstep(12.,14.,radius)*exp(-1.06*abs(q.y-3.72));
    var result = old;
    if room {
        // Bounce off the front of the tiers and silhouette the spectators
        // against the original light strips at the back of each bay.
        let apron = exp(-.61*abs(radius-14.8)-1.18*abs(q.y-2.05));
        result += team*(.24*gallery+.12*apron)+white*.064*gallery;
        if q.y<.06 && n.y>.65 {
            let ray = reflect(-view_dir,n);
            let grain = concourse_noise(q.xz*48.);
            let brush = concourse_noise(q.xz*vec2<f32>(7.,22.));
            let spread = .4*grain+.6*brush;
            let hit = q.xz+ray.xz*(5.69/max(.04,ray.y));
            let nearest = length(vec2<f32>(min(abs(hit.x),abs(hit.y)),max(abs(hit.x),abs(hit.y))-6.));
            let highlight = exp(-.72*nearest)*(.45+.72*spread);
            let band = exp(-.73*abs(length(hit)-10.4))*(.42+.69*spread);
            let spill = exp(-.54*abs(radius-6.64))+.43*exp(-.66*abs(radius-13.5));
            let wash = mix(blue,warm,smoothstep(-3.5,3.5,hit.x));
            result *= (.9+.18*spread)*vec3<f32>(.98,.98,1.04);
            result += team*.15*spill+wash*band*.11+mix(white,wash,.47)*highlight*.34;
            result += white*.066*exp(-.027*radius*radius);
        }
        if q.y>4.7 {
            result += team*(.058+.073*edge)*exp(-.38*abs(radius-10.));
        }
    } else {
        // Let the moving performers pick up the same two colours at their edges.
        result += team*(.042+.22*edge)+white*.048*clamp(n.y+.38,0.,1.);
    }
    let scale = 3.52/5.69;
    let a = q*scale;
    let b = eye*scale;
    let w = stage_beam(a,b,vec2<f32>(-6.*scale,0.),vec2<f32>(.64,0.));
    let e = stage_beam(a,b,vec2<f32>(6.*scale,0.),vec2<f32>(-.64,0.));
    let s = stage_beam(a,b,vec2<f32>(0.,-6.*scale),vec2<f32>(0.,.58));
    let north = stage_beam(a,b,vec2<f32>(0.,6.*scale),vec2<f32>(0.,-.58));
    return result+.34*(blue*w+warm*e)+.22*white*(s+north);
}

// Javyar's has the same central axis as the Upper City club, but the
// original displays and performers are still in place. Follow those surfaces.
fn javyar_surface(p:vec3<f32>, n:vec3<f32>, old:vec3<f32>, room:bool) -> vec3<f32> {
    let q = vec3<f32>(p.x-110.,p.y,-p.z-110.);
    let cam = view.world_position;
    let eye = vec3<f32>(cam.x-110.,cam.y,-cam.z-110.);
    let v = safe_normalize(eye-q,vec3<f32>(0.,1.,0.));
    let normal = vec3<f32>(n.x,n.y,-n.z);
    let rim = pow(1.-clamp(abs(dot(v,normal)),0.,1.),3.);
    let up = smoothstep(.7,.98,n.y);
    let radius = length(q.xz);
    let rose = vec3<f32>(1.,.095,.34);
    let ice = vec3<f32>(.055,.76,.94);
    let copper = vec3<f32>(1.,.4,.13);
    let dark = max(0.,1.-max3(old));
    var c = old*vec3<f32>(.94,.86,1.02)+vec3<f32>(.018,.031,.058)*dark;
    if room {
        let grit = concourse_noise(q.xz*2.7+q.y*vec2<f32>(1.6,4.2));
        let grime = concourse_noise(q.xz*.73+q.y);
        c *= .935+.076*grit+.052*grime;
        let deck = up*(1.-smoothstep(.08,.18,abs(q.y)));
        c += ice*(.032+.037*grime)*deck;
        if radius<13.6 && up>0. && q.y<1.15 {
            let image = cantina_image(q,reflect(-v,normal),.24+.76*deck);
            c += image*(.16+.18*grit)*up;
            let groove = exp(-61.*abs(radius-4.57))+.4*exp(-72.*abs(radius-4.72));
            c += rose*.24*groove*deck;
        }
    }
    if radius<13.6 {
        let a = atan2(q.z,q.x);
        let glow = mix(ice,rose,smoothstep(-.47,.47,cos(a*4.)));
        let spill = exp(-.41*abs(radius-3.77)-.58*abs(q.y-1.32));
        let wall = exp(-.52*abs(radius-11.)-.43*abs(q.y-3.5));
        c += glow*(.09+.26*rim)*(spill+wall);
        // A slow chase along the slotted crown and the metal below it.
        let chase = pow(.5+.5*sin(a*6.-globals.time*1.95),4.);
        let band = exp(-6.*abs(radius-3.67)-3.*abs(q.y-2.66));
        c += rose*chase*band*.48;
    } else if q.z>18. && abs(q.x)<6.6 {
        let clock = globals.time*.71;
        let l = vec2<f32>(-2.35,25.61);
        let r = vec2<f32>(2.35,25.61);
        let ls = vec2<f32>(.51+.42*sin(clock),.36+.2*cos(clock));
        let rs = vec2<f32>(-.51+.42*sin(clock+.8),.36-.2*cos(clock));
        let dl = q.xz-l-ls*max(3.52-q.y,0.);
        let dr = q.xz-r-rs*max(3.52-q.y,0.);
        let fade = smoothstep(18.,23.,q.z);
        let pool = ice*exp(-dot(dl,dl)) + rose*exp(-dot(dr,dr));
        c += fade*(ice*stage_beam(q,eye,l,ls)+rose*stage_beam(q,eye,r,rs))*.46;
        c += fade*pool*(.15+.13*rim+.11*up);
    } else if q.z < -14. {
        let line = abs(abs(q.x)-4.07)+max(0.,abs(q.z+23.66)-5.1);
        c += copper*.16*exp(-1.43*line-1.17*abs(q.y));
    } else if q.x>14. && q.x<31. {
        let rail = abs(abs(q.z)-1.)+max(0.,abs(q.x-22.25)-4.);
        c += ice*.18*exp(-1.37*rail-.94*abs(q.y-.75));
    }
    return c;
}


fn cantina_surface(p:vec3<f32>, n:vec3<f32>, old:vec3<f32>, room:bool) -> vec3<f32> {
    let q = vec3<f32>(p.x-110.,p.y,-p.z-110.);
    let cam = view.world_position;
    let eye = vec3<f32>(cam.x-110.,cam.y,-cam.z-110.);
    let v = safe_normalize(eye-q,vec3<f32>(0.,1.,0.));
    let normal = vec3<f32>(n.x,n.y,-n.z);
    if p.x>174. {
        let centre = vec3<f32>(90.,0.,-10.);
        return arena_surface(q-centre,eye-centre,normal,old,room);
    }
    let rim = pow(1.-clamp(abs(dot(normal,v)),0.,1.),3.);
    let up = smoothstep(.73,.98,normal.y);
    let radius = length(q.xz);
    // Ease across the connecting thresholds and stop at the east lounge.
    // The adjoining entry shares this module.
    let edge = (1.-smoothstep(29.9,30.65,q.x))*smoothstep(.02,.78,abs(radius-13.45));
    if edge<=0. { return old; }
    let floor_weight = up*(1.-smoothstep(.01,.11,abs(q.y)));
    let cool = vec3<f32>(.16,.51,1.);
    let plum = vec3<f32>(.83,.18,.56);
    let honey = vec3<f32>(1.,.49,.19);
    var result = old;
    if radius<13.45 {
        let radial = q.xz/max(.1,radius);
        let angle = atan2(q.z,q.x);
        let sign = mix(cool,plum,smoothstep(-.7,.7,sin(angle*5.+.75)));
        let wall = exp(-.64*abs(radius-10.9)-.63*abs(q.y-3.4));
        let spill = exp(-.59*abs(radius-3.57)-.45*abs(q.y-1.71));
        let facing = .55-.45*dot(normal.xz,radial);
        let sheen = sign*(wall*.19+spill*(.11+.26*facing))*mix(.51,1.,rim);
        result = old*vec3<f32>(.96,.94,1.01)+sheen;
        if room && up>.0 && q.y<1.14 {
            let polish = cantina_image(q,reflect(-v,normal),.34+.66*floor_weight);
            let contact = smoothstep(4.16,4.74,radius);
            let mosaic = concourse_noise(q.xz*3.8);
            let inlay = exp(-68.*abs(radius-4.83))+.48*exp(-90.*abs(radius-4.96));
            let light = (.6+.4*contact)*(.94+.12*mosaic);
            result = mix(result,result*vec3<f32>(.69,.8,1.12)*light+honey*inlay*.25,floor_weight);
            result += polish*up*mix(.34,.23,floor_weight)*(.75+.25*rim);
        }
        if !room {
            result += (.03+.13*rim)*(sign*wall+honey*spill);
        }
    } else if q.z>13.45 && abs(q.x)<6.7 {
        // The two moving heads pivot at the existing housings. Project the
        // same axes through the haze and onto the stage and performers.
        let beat = globals.time*.64;
        let left_axis = vec2<f32>(.43+.29*sin(beat),.46+.12*cos(beat));
        let right_axis = vec2<f32>(-.43+.29*sin(beat+.83),.51+.14*cos(beat+.83));
        let rear_axis = vec2<f32>(.33*sin(.69*beat),-.24);
        let left_lens = vec2<f32>(-1.46,24.44);
        let right_lens = vec2<f32>(1.46,24.44);
        let rear_lens = vec2<f32>(0.,28.32);
        let left = stage_beam(q,eye,left_lens,left_axis);
        let right = stage_beam(q,eye,right_lens,right_axis);
        let rear = stage_beam(q,eye,rear_lens,rear_axis);
        let reach = clamp(3.52-q.y,0.,3.18);
        let dl = q.xz-left_lens-reach*left_axis;
        let dr = q.xz-right_lens-reach*right_axis;
        let db = q.xz-rear_lens-reach*rear_axis;
        let spots = cool*exp(-1.4*dot(dl,dl))+plum*exp(-1.4*dot(dr,dr))
            +honey*.73*exp(-1.3*dot(db,db));
        let stage = smoothstep(22.3,24.7,q.z);
        let back = smoothstep(28.8,30.42,q.z);
        let wash = mix(plum,cool,smoothstep(-2.,2.,q.x));
        let stripes = pow(abs(cos(q.x*1.35)),5.)*exp(-.78*abs(q.y-.56));
        let front = exp(-.42*abs(q.z-25.92)-.29*abs(q.x));
        if room {
            result *= mix(vec3<f32>(1.),vec3<f32>(.69,.74,.91),stage);
            result += wash*(back*(.07+.32*stripes)+.17*up*front);
            result += cool*.1*exp(-abs(q.x)*.65)*floor_weight;
        } else {
            result += stage*(wash*(.035+.26*rim)+honey*.037*front);
        }
        result += (.14+.10*up)*spots*smoothstep(.15,1.35,reach);
        result += .41*(cool*left+plum*right)+vec3<f32>(.23,.16,.075)*rear;
        let table = vec2<f32>(abs(q.x)-3.4,q.z-21.6);
        let bounce = exp(-.32*dot(table,table))*(.82+.18*sin(beat+q.x));
        result += mix(cool,plum,smoothstep(-1.,1.,q.x))*bounce*(.048+.068*up);
    } else if (abs(q.x)>13.45 && abs(q.z)<6.6) || (q.z< -13.45 && abs(q.x)<10.3) {
        let along = select(q.x,q.z,q.z< -13.45);
        let side = select(q.z,q.x,q.z< -13.45);
        let rail = select(select(3.54,4.3,q.x>0.),7.18,q.z< -13.45);
        let line = exp(-.78*abs(abs(side)-rail));
        let pool = pow(.5+.5*cos(along*1.36),2.);
        result *= vec3<f32>(.93,.91,1.);
        result += honey*line*pool*(.077+.17*rim+.14*up);
        if q.z < -14. {
            // The duelling club's long suspended fixture is split into warm
            // and cool banks. Each forms a broad reflection on the inset.
            let apron = smoothstep(14.,16.,-q.z);
            let host = exp(-.22*abs(q.z+34.4)-.21*abs(q.x));
            let bank = mix(honey,cool,smoothstep(-26.,-21.,q.z));
            if room {
                let stone = up*(1.-smoothstep(.08,.14,abs(q.y)));
                let r = reflect(-v,normal);
                let hit = q.xz+r.xz*(3.91/max(.12,r.y));
                let grain = concourse_noise(q.xz*16.7);
                let beam = exp(-.88*max(abs(hit.x)-.74,0.)-.89*max(abs(hit.y+23.665)-4.69,0.));
                let bands = .63+.37*cos(hit.y*5.77+grain*.54);
                let gloss = beam*bands*(.7+.41*grain);
                result += mix(honey,cool,smoothstep(-25.,-22.,hit.y))*gloss*stone*.18*apron;
                result += honey*host*(.12*stone+.052);
                let wall = smoothstep(6.2,7.14,abs(q.x))*smoothstep(3.65,4.59,q.y);
                result += bank*wall*apron*(.055+.064*pool)*exp(-.43*abs(q.y-4.93));
            } else {
                // Keep the club's organiser and contenders readable against the display.
                let fill = .046+.18*host;
                result += apron*(vec3<f32>(1.,.8,.59)*fill*(.52+.48*normal.z)
                    +bank*(.051+.132*rim));
            }
        }
        result += cool*exp(-.77*abs(side))*(.042+.061*rim);
        if room && floor_weight>0. {
            let r = reflect(-v,normal);
            let hit = q.xz+r.xz*(2.86/max(.1,r.y));
            let cross_rail = select(hit.y,hit.x,q.z< -13.45);
            let shine = exp(-1.8*abs(abs(cross_rail)-rail));
            result += honey*shine*.13*floor_weight*(.64+.45*concourse_noise(q.xz*18.));
        }
    }
    return mix(old,result,edge);
}

// The last steps of a surface's colour and alpha, after its light: the
// vertex colour, fog, the cut-outs, a clip's fade, the soft particles and
// an effect's glow. `lit` is the lit colour and `coverage` the alpha so
// far.
@if(WOUND_CAP) {
fn wound_hash2(p: vec2<f32>) -> vec2<f32> {
    let q = vec2<f32>(
        dot(p, vec2<f32>(127.1, 311.7)),
        dot(p, vec2<f32>(269.5, 183.3)),
    );
    return fract(sin(q) * 43758.5453);
}

fn wound_noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let f = fract(p);
    let u = f * f * (3.0 - 2.0 * f);
    let a = wound_hash2(i).x;
    let b = wound_hash2(i + vec2<f32>(1.0, 0.0)).x;
    let c = wound_hash2(i + vec2<f32>(0.0, 1.0)).x;
    let d = wound_hash2(i + vec2<f32>(1.0, 1.0)).x;
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

fn wound_fbm(p: vec2<f32>) -> f32 {
    return wound_noise(p) * 0.65 + wound_noise(p * 2.13 + vec2<f32>(11.7, 5.3)) * 0.35;
}

// Distance to nearest Voronoi cell border (0 right on a magma fissure, ~0.5 inside a crust island).
fn wound_voronoi_edge(p: vec2<f32>) -> f32 {
    let n = floor(p);
    let f = fract(p);
    var md1 = 8.0;
    var md2 = 8.0;
    for (var y = -1; y <= 1; y = y + 1) {
        for (var x = -1; x <= 1; x = x + 1) {
            let g = vec2<f32>(f32(x), f32(y));
            let o = wound_hash2(n + g);
            let r = g + o - f;
            let d = dot(r, r);
            if d < md1 {
                md2 = md1;
                md1 = d;
            } else if d < md2 {
                md2 = d;
            }
        }
    }
    return sqrt(md2) - sqrt(md1);
}

// Physically styled incandescent plasma-lava blackbody ramp in linear light:
// matte black -> dark ember red -> cherry red -> fiery lava orange -> molten solar gold -> blazing white-gold.
fn wound_blackbody(t_in: f32) -> vec3<f32> {
    let t = clamp(t_in, 0.0, 1.0);
    let dark_red    = vec3<f32>(0.42, 0.012, 0.001);
    let cherry_red  = vec3<f32>(0.92, 0.055, 0.003);
    let lava_orange = vec3<f32>(1.00, 0.34,  0.018);
    let solar_gold  = vec3<f32>(1.00, 0.76,  0.16);
    let white_gold  = vec3<f32>(1.00, 0.98,  0.86);
    if t < 0.28 {
        return mix(vec3<f32>(0.0), dark_red, t / 0.28);
    } else if t < 0.54 {
        return mix(dark_red, cherry_red, (t - 0.28) / 0.26);
    } else if t < 0.74 {
        return mix(cherry_red, lava_orange, (t - 0.54) / 0.20);
    } else if t < 0.89 {
        return mix(lava_orange, solar_gold, (t - 0.74) / 0.15);
    }
    return mix(solar_gold, white_gold, (t - 0.89) / 0.11);
}

struct WoundSample {
    albedo: vec3<f32>,
    emissive: vec3<f32>,
}

fn eval_wound_cap(raw_uv: vec2<f32>, rim_dist: f32, cut_seed: f32, heat: f32, kind: f32) -> WoundSample {
    let seed_off = vec2<f32>(cut_seed * 17.3, cut_seed * 29.1);
    let h = clamp(heat, 0.0, 1.0);
    // Fast cooled / raw path: skip Voronoi loops, fBM warp, sparkle, and blackbody
    // once a wound has finished cooling (~12x fewer fragment ALU ops on resting corpses!).
    if h <= 0.001 || kind >= 1.5 {
        let grain = wound_noise(raw_uv * 52.0 + seed_off);
        if kind < 0.5 {
            let crust = vec3<f32>(0.036, 0.030, 0.028) + vec3<f32>(0.044, 0.034, 0.030) * grain;
            return WoundSample(crust, vec3<f32>(0.0));
        } else if kind < 1.5 {
            let metal = vec3<f32>(0.14, 0.15, 0.17) + vec3<f32>(0.10, 0.11, 0.13) * grain;
            return WoundSample(metal, vec3<f32>(0.0));
        } else if kind < 2.5 {
            let flesh = vec3<f32>(0.36, 0.09, 0.085) + vec3<f32>(0.18, 0.055, 0.05) * grain;
            return WoundSample(mix(flesh * 1.25, flesh, rim_dist), vec3<f32>(0.0));
        }
        let steel = vec3<f32>(0.46, 0.48, 0.52) + vec3<f32>(0.18, 0.19, 0.20) * grain;
        return WoundSample(steel, vec3<f32>(0.0));
    }
    let grain = wound_fbm(raw_uv * 52.0 + seed_off);
    let warp = vec2<f32>(
        wound_fbm(raw_uv * 16.0 + seed_off),
        wound_fbm(raw_uv * 16.0 + seed_off + vec2<f32>(7.3, 13.1)),
    ) - vec2<f32>(0.5);
    let flicker = 0.93 + 0.07 * sin(globals.time * 18.0 + grain * 12.0 + cut_seed * 6.283185);
    let hot_mask = smoothstep(0.0, 0.04, h);
    // 0 = SaberFlesh, 1 = SaberMetal
    if kind < 0.5 {
        // Next-gen cauterized volcanic molten lava: blazing white-gold/orange on impact,
        // cooling rapidly through deep cherry-red embers into solid matte charred black.
        let vor1 = wound_voronoi_edge(raw_uv * 22.0 + warp * 0.45 + seed_off);
        let vor2 = wound_voronoi_edge(raw_uv * 48.0 - warp * 0.30 + seed_off * 1.7);
        let crack_d = min(vor1, vor2 * 1.35 + 0.05);
        let lava_open = pow(h, 1.25);
        let fissure_w = mix(0.04, 0.32, lava_open);
        let fissure = 1.0 - smoothstep(0.015, fissure_w, crack_d);
        let rim = 1.0 - smoothstep(0.0, 0.42 + 0.16 * grain, rim_dist);
        let crust_island = smoothstep(0.10, 0.34, crack_d) * smoothstep(0.08, 0.36, rim_dist);
        let core_lava = (1.0 - crust_island * 0.88) * (0.28 + 0.62 * grain) * pow(h, 1.75);
        let spark_n = wound_noise(raw_uv * 115.0 + vec2<f32>(globals.time * 2.4, -globals.time * 1.9) + seed_off);
        let sparkle = smoothstep(0.80, 0.97, spark_n) * pow(h, 1.8) * max(fissure, rim);
        let rim_t = rim * pow(h, 1.28);
        let vein_t = fissure * pow(h, 1.48);
        let temp = clamp(max(max(rim_t, vein_t), core_lava * 0.72) + sparkle * 0.32, 0.0, 1.0);
        let hot = temp * flicker * hot_mask;
        let char_shade = 0.55 + 0.45 * smoothstep(0.0, 0.22, crack_d);
        let crust = (vec3<f32>(0.036, 0.030, 0.028) + vec3<f32>(0.046, 0.036, 0.032) * grain) * char_shade;
        let albedo = mix(crust, vec3<f32>(0.15, 0.055, 0.025), rim * 0.35 * hot);
        let emissive = wound_blackbody(hot) * (pow(hot, 1.25) * (0.85 + 0.95 * rim + 0.95 * sparkle));
        return WoundSample(albedo, emissive);
    }
    // Droid / metal cut: blazing white-gold molten edge + hot slag veins over
    // dark sheared durasteel core, cooling rapidly through red coals to charred steel.
    let vor_m = wound_voronoi_edge(raw_uv * 24.0 + warp * 0.32 + seed_off);
    let lava_open = pow(h, 1.25);
    let molten_rim = 1.0 - smoothstep(0.0, 0.44 + 0.14 * grain, rim_dist);
    let slag_veins = (1.0 - smoothstep(0.015, mix(0.04, 0.28, lava_open), vor_m)) * pow(h, 1.50);
    let spark_n = wound_noise(raw_uv * 105.0 - vec2<f32>(globals.time * 2.1, globals.time * 1.7) + seed_off);
    let sparkle = smoothstep(0.82, 0.98, spark_n) * pow(h, 1.8) * max(molten_rim, slag_veins);
    let core_glow = (0.22 + 0.48 * grain) * pow(h, 1.75) * (1.0 - 0.55 * rim_dist);
    let temp = clamp(max(max(molten_rim * pow(h, 1.25), slag_veins * 0.92), core_glow) + sparkle * 0.30, 0.0, 1.0);
    let hot = temp * flicker * hot_mask;
    let metal = vec3<f32>(0.14, 0.15, 0.17) + vec3<f32>(0.10, 0.11, 0.13) * grain;
    let emissive = wound_blackbody(hot) * (pow(hot, 1.20) * (0.90 + 1.05 * molten_rim + 0.85 * sparkle));
    return WoundSample(metal, emissive);
}
}

fn finish_surface(
    in: VertexOutput,
    lit: vec3<f32>,
    coverage: f32,
    tint: vec4<f32>,
    linear_output: bool,
    enhanced: bool,
    water: bool,
) -> vec4<f32> {
    var colour = lit;
    var alpha = coverage;
@if(!WOUND_CAP) {
@if(VERTEX_COLORS) {
    // Effect primitives carry a colour and fading alpha per vertex (the
    // saber trail); on additive surfaces the alpha scales what is added,
    // on vertex-alpha ones it fades the blend. A placeable's baked light is
    // no colour of its surface (`VERTEX_LIGHT`).
    if (params.flags & VERTEX_LIGHT) != 0u {
    } else if (params.flags & VERTEX_ALPHA) != 0u {
        var vcol = in.color.rgb;
        if linear_output {
            vcol = decode_22(vcol);
        }
        colour = colour * vcol;
        alpha = alpha * in.color.a;
    } else {
        var vcol = in.color.rgb;
        if vcol.g < -10.5 { vcol=vec3<f32>(1.); }
        if vcol.b < -0.5 || vcol.r < -0.5 { vcol = vec3<f32>(max(vcol.r,1.0),1.0,1.0); }
        // Static room bevels encode their coverage above white. A lightmap
        // has no directional response to a newly curved edge. Approximate
        // broad reflected sky and ceiling light using the view and normal,
        // keeping the reflection proportional to local surface lighting.
        if (params.flags & ROOM) != 0u && vcol.r > 1.0 {
            let band = clamp(vcol.r - 1.0, 0.0, 1.0);
            vcol.r = 1.0;
            let n = normalize(in.world_normal);
            let eye = normalize(view.world_position - in.world_position.xyz);
            let reflected = reflect(-eye, n);
            let horizon = 0.5 + 0.5 * reflected.y;
            let grazing = 1.0 - clamp(abs(dot(eye, n)), 0.0, 1.0);
            let response = (0.035 + 0.105 * horizon * horizon + 0.16 * grazing * grazing) * band;
            let energy = max(colour, vec3<f32>(0.0));
            if linear_output {
                colour = colour + response * sqrt(energy);
            } else {
                colour = colour + response * 0.5 * smoothstep(0.0, 0.16, max(energy.r, max(energy.g, energy.b)));
            }
        }
        if linear_output {
            vcol = decode_22(vcol);
        }
        colour = colour * vcol * in.color.a;
        // Market surfaces carry a negative red material code. Negative
        // blue identifies the original exterior and its sky dome.
        if in.color.r < -0.5 || in.color.b < -0.5 {
            let p = in.world_position.xyz;
            let n = normalize(in.world_normal);
            let delta = p - view.world_position;
            let ray = normalize(delta);
            let rv = reflect(ray,n);
            let rim = pow(1.0-clamp(abs(dot(ray,n)),0.0,1.0),3.0);
            let sunset = normalize(vec3<f32>(-1.0,0.086,0.068));
            let gold = vec3<f32>(1.0,0.56,0.28);
            let mauve = vec3<f32>(0.78,0.49,0.51);
            let stone = vec3<f32>(0.43,0.38,0.54);
            let haze = mix(mauve,stone,smoothstep(0.0,0.63,ray.y));
            let raw = select(colour,encode_22(max(colour,vec3<f32>(0.0))),linear_output);
            let near_sun = pow(max(0.0,dot(ray,sunset)),9.0);
            var paint = raw;
            let section = (lights.enhanced >> 18u) & 15u;
            if (section==9u || section==10u) && in.color.r < -48.5 {
                paint = spire_finish(p,n,ray,raw,in.color.rgb,section==10u);
            } else if in.color.r < -48.5 {
                paint = district_finish(p,n,ray,in.color.rgb);
            } else if in.color.r < -38.5 {
                // Cantina fittings. Brushed metal catches the long strips of
                // the old neon drum, leather has a soft grazing highlight.
                let tag = -in.color.r-39.;
                let family = floor((tag+.25)*.5);
                let base = vec3<f32>(tag-2.*family,in.color.gb);
                let u = vec2<f32>(p.x+.68*p.z, p.y+.41*p.x-.27*p.z);
                let fine = 1.-smoothstep(3.,13.,length(delta));
                let grain = concourse_noise(u*143.)-.5;
                let wear = concourse_noise(u*5.3)-.5;
                let light = clamp(.68+.19*n.y+.08*n.x+.09*n.z+.18*wear+.12*grain*fine,.28,1.);
                let strip = exp(-abs(rv.y-.23)*12.)+.46*exp(-abs(rv.y+.37)*21.);
                let along = abs(dot(rv.xz,vec2<f32>(.83,.558)));
                let glint = pow(clamp(along,0.,1.),15.);
                let glow = mix(vec3<f32>(.36,.70,.93),vec3<f32>(1.,.62,.32),smoothstep(-.62,.73,rv.x));
                paint = base*light + glow*(.05*strip+.08*rim);
                if family == 1. {
                    let brush = concourse_noise(vec2<f32>(u.x*7.,p.y*180.+u.y*4.))-.5;
                    paint = base*(light+.17*brush*fine)+glow*(.29*strip+.23*glint+.18*rim);
                } else if family == 2. {
                    paint = base*(.81+.18*light+.09*grain*fine)+vec3<f32>(.14,.079,.06)*rim;
                } else if family == 3. {
                    paint = base*.94;
                } else if family == 4. {
                    let vein = concourse_noise(u*1.6+wear*.09);
                    paint = base*(light+.24*vein)+glow*(.12*strip+.18*rim);
                }
                if family != 3. {
                    paint *= .71;
                }
            } else if in.color.r < -20.5 {
                paint = haven_light(p,n,ray,in.color.rgb,length(delta));
            } else if in.color.r < -20.2 {
                // Projected trade signs occupy the gap after the sculpture
                // tags. Fade the fine bands before they become subpixel.
                let ink = vec3<f32>((-in.color.r-20.25)*5.,in.color.gb);
                let phase = p.x*.27+p.z*.19;
                let sweep = fract(p.y*.71 - globals.time*.32 + phase);
                let line = cos(p.y*119. + globals.time*2.6);
                let scan = .13*line*(1.-smoothstep(6.,16.,length(delta)));
                let crest = smoothstep(.31,.49,.5-abs(sweep-.5));
                paint = ink*(1.04+scan+.28*crest);
            } else if in.color.b < -1.5 && in.color.r > -0.5 {
                let sun = clamp(dot(ray,sunset),0.,1.);
                let gleam = pow(sun,60.0)*0.22 + pow(sun,480.0)*0.64 + pow(sun,6500.0)*3.2;
                let clouds = sqrt(max(raw,vec3<f32>(0.0)));
                let bank = concourse_noise(ray.xz*vec2<f32>(43.,31.)+ray.y*vec2<f32>(60.,12.));
                let body = mix(vec3<f32>(0.83,0.40,0.30),vec3<f32>(0.24,0.19,0.39),smoothstep(-0.06,0.56,ray.y));
                paint = clouds*vec3<f32>(0.74,0.63,0.73) + body*(0.56-0.21*clouds.g)
                    + gold*(gleam+0.09*near_sun+(bank-0.5)*0.12) - 0.045;
            } else if in.color.r < -0.5 {
                let code = -in.color.r - 1.0;
                let kind = floor((code + 0.3) * 0.5);
                let albedo = vec3<f32>(code-kind*2.0,in.color.gb);
                let up = smoothstep(-0.12,0.8,n.y);
                let side = max(0.0,dot(n,sunset));
                let sky = mix(stone,gold,0.35+0.32*rv.x);
                let rough = clamp(raw.r*1.3,0.0,0.55);
                let q = vec2<f32>(p.x + p.z*0.72, p.y + (p.z-p.x)*0.124);
                let grain = concourse_noise(q * vec2<f32>(63.,78.));
                let stain = concourse_noise(q * vec2<f32>(8.6,4.5));
                let streak = concourse_noise(q * vec2<f32>(39.0,1.25));
                let patina = 0.59 + 0.43*rough + 0.24*stain + 0.17*grain + 0.11*streak;
                let strip = exp(-abs(rv.y-0.24)*8.5);
                let soft = vec3<f32>(0.51,0.48,0.53)+up*0.28+gold*side*0.42;
                paint = (albedo*soft + sky*(0.05+0.13*strip+rim*0.21))*patina;
                let ceiling = exp(-abs(p.y-3.15)*4.3);
                let front = min(abs(p.z+109.21),abs(p.z+85.72));
                paint += gold*(0.21*ceiling*exp(-front*1.8)+0.091*exp(-abs(p.y-2.53)*5.2))*patina;
                paint += vec3<f32>(0.07,0.12,0.11)*exp(-abs(p.y-2.92)*7.1);
                if kind > 2.5 {
                    // Parametric ribbons use unwrapped metres and height.
                    let uv = in.color.gb;
                    let tinting = albedo.r;
                    let specular = pow(clamp(dot(rv,sunset),0.,1.),56.0);
                    let edge_light = pow(max(0.,1.-abs(dot(ray,n))),4.);
                    let plates = uv/vec2<f32>(2.6,1.65);
                    let line = abs(fract(plates+0.5)-0.5);
                    let seam = min(line.x,line.y);
                    let brushed = concourse_noise(uv*vec2<f32>(7.,12.));
                    let cut = concourse_noise(floor(plates)*7.32);
                    let cloud = concourse_noise(uv*vec2<f32>(0.94,0.37));
                    let alloy = mix(vec3<f32>(0.29,0.26,0.36),vec3<f32>(0.66,0.54,0.53),tinting);
                    let sky_band = exp(-abs(rv.y-0.08)*4.7);
                    let sunlit = gold*(0.41*side+0.85*specular+0.13*sky_band);
                    let bounce = mix(stone,vec3<f32>(0.23,0.16,0.26),smoothstep(-0.1,0.3,-rv.y));
                    let metal_light = vec3<f32>(0.44,0.42,0.51) + sunlit + 0.22*up;
                    let weather = 0.77 + 0.12*cut + 0.13*cloud + 0.12*brushed + 0.1*streak;
                    paint = (alloy*metal_light + bounce*(0.06+edge_light*0.27) + gold*0.32*specular)*weather;
                    let sun_line = pow(max(0.,dot(normalize(vec3<f32>(rv.x,0.04,rv.z)),sunset)),24.);
                    paint += gold*(sun_line*(0.18+0.11*cloud)+0.23*edge_light*near_sun);
                    paint *= 0.70+0.30*smoothstep(0.002,0.014,seam);
                    if kind < 3.5 {
                        paint *= 0.81+0.20*smoothstep(-6.,51.,p.y);
                        paint += vec3<f32>(0.09,0.09,0.14)*sky_band;
                    }
                    if kind > 3.5 && kind < 4.5 {
                        let window = uv/vec2<f32>(0.81,1.63);
                        let cell = floor(window);
                        let f = abs(fract(window)-0.5);
                        let pane = 1.-smoothstep(0.26,0.42,max(f.x,f.y*1.68));
                        let light = concourse_noise(cell*13.11);
                        let lit_pane = smoothstep(0.59,0.94,light);
                        let warm_light = mix(vec3<f32>(1.0,0.58,0.24),vec3<f32>(1.,0.92,0.68),cloud);
                        paint = vec3<f32>(0.074,0.055,0.107)+bounce*(0.14*sky_band+0.08*cloud)
                           + gold*(0.12*side+0.48*specular)+pane*warm_light*(0.042+1.32*lit_pane);
                    }
                    if kind > 4.5 {
                        paint *= 0.67 + 0.24*smoothstep(2.7,5.3,p.y);
                        paint += gold*(0.18*exp(-abs(p.y-3.32)*4.) + 0.13*strip)*weather;
                    }
                    if kind > 5.5 && kind < 6.5 {
                        // A second, recessed plane behind the curved glazing.
                        // The view-dependent offset stops at the nearest jamb.
                        let lateral = dot(ray,vec3<f32>(n.z,0.,-n.x));
                        let aperture = uv / vec2<f32>(1.33,2.84);
                        let unit = fract(aperture);
                        let zone = floor(aperture);
                        let farwall = unit+vec2<f32>(lateral,ray.y)*0.38/(0.36+abs(dot(n,ray)));
                        let border = abs(unit-0.5);
                        let visible = 1.-smoothstep(0.421,0.456,max(border.x,border.y*1.28));
                        let on = concourse_noise(floor(zone*vec2<f32>(0.5,1.))*17.21);
                        let glow = mix(vec3<f32>(1.0,0.56,0.23),vec3<f32>(0.61,0.91,1.),smoothstep(0.64,0.85,on));
                        let soffit = exp(-abs(farwall.y-0.787)*10.0);
                        let lamps = exp(-abs(farwall.y-0.79)*64.0);
                        let jamb = smoothstep(0.38,0.56,abs(farwall.x-0.5));
                        let inside = (0.33+soffit*0.43+lamps*0.48-0.19*jamb)*smoothstep(0.28,0.73,on);
                        let lower = smoothstep(0.14,0.33,farwall.y);
                        let dusk = mix(vec3<f32>(0.14,0.09,0.19),vec3<f32>(0.55,0.33,0.31),sky_band);
                        paint = vec3<f32>(0.07,0.054,0.092)+dusk*(0.085+0.39*visible+edge_light*0.31)
                             + gold*(0.52*specular+0.15*sun_line)+glow*visible*inside*lower;
                    }
                    if kind > 6.5 && kind < 8.5 {
                        // Pool surface and spillways. The annular disturbances line up
                        // with the drops from the upper bowl and outer ring of jets.
                        let time = globals.time;
                        let origin = vec2<f32>(select(90.0,187.5,p.x>145.0),-97.5);
                        let pos = p.xz-origin;
                        let radius = length(pos);
                        let waves = concourse_noise(pos*11.0 + time*vec2<f32>(-0.28,0.43));
                        let caustic = concourse_noise(pos*vec2<f32>(18.,29.)-time*0.61);
                        let r = radius+waves*0.018;
                        let ring = cos(r*31.-time*6.5)+0.56*sin(r*55.-5.21*time);
                        let height = ring*0.05+(caustic+waves-1.)*.32;
                        let incidence = clamp(1.-abs(dot(ray,n))+height,0.,1.);
                        let reflected_sky = mix(vec3<f32>(0.17,0.26,0.41),vec3<f32>(0.84,0.52,0.42),pow(max(0.,-ray.x),6.));
                        let bluegreen = vec3<f32>(0.043,0.22,0.25);
                        let seafoam = vec3<f32>(0.67,0.82,0.88);
                        let breaker = exp(-abs(r-1.33)*8.)+exp(-abs(r-2.91)*7.);
                        let spray = max(0.,waves+caustic-0.46);
                        paint = mix(bluegreen,reflected_sky,incidence*incidence)*(.88+height)
                            + seafoam*(breaker*.64*spray+0.44*smoothstep(1.46,1.86,waves+caustic));
                        paint += gold*pow(clamp(dot(rv,sunset)+height*.36,0.,1.),65.)*.65;
                        if kind > 7.5 {
                            let flow = concourse_noise(vec2<f32>(uv.x*53.,uv.y*4.+time*6.));
                            let glimmer = concourse_noise(vec2<f32>(uv.x*84.,uv.y*9.+time*13.));
                            let sparkle = smoothstep(.52,.92,flow+.14*glimmer);
                            let spill = vec3<f32>(0.084,0.23,0.26)+0.16*reflected_sky;
                            paint = spill + seafoam*(.08+.21*rim+.29*flow*glimmer+.38*sparkle)
                               + vec3<f32>(.58,.41,.22)*pow(max(0.,dot(rv,sunset)),15.);
                        }
                    }
                    if kind > 8.5 {
                        // Draw the native kinetic sculpture in satin electrum.
                        let sheen = smoothstep(-.32,.31,rv.y);
                        let band = exp(-abs(rv.y-0.12)*13.);
                        let glimmer = pow(max(0.,dot(rv,sunset)),12.);
                        let axis = atan2(rv.z,rv.x)*6.;
                        let turning = concourse_noise(vec2<f32>(axis*0.62,0.34));
                        let silhouettes = smoothstep(0.03,0.14,rv.y-.52*turning+.042);
                        let sky_tone = mix(vec3<f32>(0.34,0.27,0.33),vec3<f32>(0.88,0.65,0.41),band);
                        let edge_band = exp(-abs(fract(axis)-.52)*7.);
                        let highrise = vec3<f32>(0.11,0.095,0.15)+vec3<f32>(.17,.11,.086)*edge_band;
                        let facade = mix(highrise,sky_tone,silhouettes);
                        let reflection = mix(vec3<f32>(.165,.14,.158),facade,sheen);
                        let spec_colour = vec3<f32>(1.,.79,.55);
                        paint = (reflection + spec_colour*(.20*band+glimmer*.76+side*.26+rim*.27)
                            + vec3<f32>(.045,.18,.23)*pow(max(0.,-rv.y),2.))*(.54+.45*patina);
                    }
                    let aerial = 1.-exp(-0.0023*max(0.,length(delta)-34.));
                    let flare = pow(max(0.,dot(ray,sunset)),130.);
                    paint = mix(paint,haze+gold*near_sun*0.17,aerial)+gold*(0.18*flare+0.05*near_sun);
                } else if kind > 1.5 {
                    paint = albedo*1.17;
                } else if kind > 0.5 {
                    paint = albedo*(0.84+up*0.19)*vec3<f32>(1.16,0.91,0.75)*patina
                        + gold*(0.038+0.15*strip+rim*0.15);
                }
            } else {
                let side = max(0.0,dot(n,sunset));
                let up = smoothstep(0.35,0.96,n.y);
                let air = min(0.52,1.0-exp(-0.0022*length(delta)));
                let reflective = exp(-abs(rv.y-0.17)*6.1);
                let glint = pow(max(0.0,dot(rv,sunset)),24.0);
                let amb = vec3<f32>(0.049,0.037,0.062) + 0.075*side*gold;
                paint = raw*vec3<f32>(1.055,0.98,1.02)+amb*(0.70+raw);
                paint += (0.042*reflective + 0.096*rim + 0.24*glint)*mix(haze,gold,0.52)*(0.3+1.7*raw.r);
                paint = mix(paint,haze+gold*near_sun*0.3,air);
                if (lights.enhanced & HORIZON_BIT)==0u && up>0.0 && abs(p.y)<0.32 {
                    let xy = vec2<f32>(p.x,-p.z);
                    let dx = min(abs(xy.x-75.0),abs(xy.x-109.0));
                    let entrance = min(abs(xy.x-182.0),abs(xy.x-193.0));
                    let d = min(length(vec2<f32>(max(0.,dx-1.56),xy.y-109.1)),
                        length(vec2<f32>(max(0.,entrance-0.9),xy.y-76.65)));
                    let spec = max(dot(rv,normalize(vec3<f32>(0.,0.48,-1.))),0.0);
                    let shine = exp(-0.46*d)*(0.28+0.15*pow(spec,4.0));
                    let shop = min(length(max(abs(xy-vec2<f32>(75.,110.86))-vec2<f32>(2.49,1.05),vec2<f32>(0.))),
                        length(max(abs(xy-vec2<f32>(109.,110.87))-vec2<f32>(2.27,1.05),vec2<f32>(0.))));
                    let bench_x = min(abs(xy.x-81.62),abs(xy.x-102.83));
                    let low_x = min(abs(xy.x-78.25),abs(xy.x-105.37));
                    let seat = min(length(vec2<f32>(max(0.,bench_x-1.48),xy.y-111.)),
                        length(vec2<f32>(max(0.,low_x-1.48),xy.y-84.18)));
                    let opening = length(vec2<f32>(max(0.,entrance-1.53),max(0.,abs(xy.y-76.22)-1.05)));
                    let contact = min(min(shop,opening),max(0.,seat-0.31));
                    paint *= stall_contact(xy);
                    let break_up = concourse_noise(xy*vec2<f32>(8.4,3.4));
                    let streaks = concourse_noise(xy*vec2<f32>(4.0,0.67));
                    let reflection = 0.72+0.4*break_up+0.36*streaks;
                    paint += up*reflection*(gold*shine*(0.34+1.4*raw.r)+mauve*0.061*reflective);
                    let slab = xy/vec2<f32>(1.57,1.15);
                    let edge = abs(fract(slab+0.5)-0.5);
                    let joint = min(edge.x,edge.y);
                    let tile = concourse_noise(floor(slab)*9.1);
                    let polish = concourse_noise(xy*vec2<f32>(14.0,4.3));
                    let glitter = concourse_noise(xy*vec2<f32>(37.0,17.0));
                    let roughness = 0.17*tile+0.26*break_up+0.23*polish+0.16*glitter+0.18*streaks;
                    let horizon = clamp(dot(rv,sunset),0.,1.);
                    let gold_path = pow(horizon,76.)*0.33+pow(horizon,470.)*0.62;
                    let skylight = vec3<f32>(0.37,0.37,0.58)*(0.063+0.18*rim);
                    let highlight = gold*gold_path*(0.35+1.3*roughness)+skylight;
                    let grooved = 0.55+0.45*smoothstep(0.001,0.007,joint);
                    let base = paint*vec3<f32>(0.69,0.71,0.82)*(0.69+0.56*roughness);
                    let reflection_mask = max(0.,roughness*1.85-0.32);
                    let drainage = abs(abs(xy.y-97.5)-9.62);
                    var finish = (base+highlight*reflection_mask)*grooved;
                    if drainage<0.132 && xy.x>67.5 && xy.x<116. {
                        let grille = smoothstep(0.12,0.27,abs(fract(xy.x*16.)-0.5));
                        finish *= select(0.31+0.42*grille,1.25,drainage>0.104);
                    }
                    // Trace a rough floor reflection to the nearest gallery fascia.
                    let north = rv.z<0.;
                    let y_edge = select(86.23,108.72,north);
                    let travel = (xy.y-y_edge)*sign(rv.z)/max(0.001,abs(rv.z));
                    let hit = p+rv*travel;
                    let across = select(min(abs(hit.x-78.25),abs(hit.x-105.37))-3.17,
                                        min(abs(hit.x-77.81)-7.38,abs(hit.x-107.36)-7.84),north);
                    let falloff = 1.-smoothstep(-0.4,0.8,across);
                    let blur = abs(hit.y-3.47+0.39*(glitter-0.5));
                    let line_light = 0.17*exp(-blur*1.6)+0.14*exp(-blur*6.);
                    let sunbeam = vec3<f32>(0.78,0.95,0.79)*line_light;
                    let counter_x = min(abs(hit.x-75.),abs(hit.x-109.));
                    let window_light = exp(-0.76*abs(hit.y-1.72))*exp(-max(0.,counter_x-1.75));
                    let warm_spill = gold*window_light*select(0.,0.28,north);
                    finish += (sunbeam+warm_spill)*falloff*reflection_mask*grooved*smoothstep(0.,0.75,travel);
                    let shade_d = min(max(min(abs(xy.x-77.81)-7.4,abs(xy.x-107.36)-7.85),108.6-xy.y),
                                      max(min(abs(xy.x-78.25),abs(xy.x-105.37))-3.17,xy.y-86.21));
                    finish *= 0.65+0.35*smoothstep(-1.15,0.71,shade_d);
                    let pool_dist = min(distance(xy,vec2<f32>(90.,97.5)),distance(xy,vec2<f32>(187.5,97.5)));
                    finish *= 1.-0.58*exp(-max(0.,pool_dist-4.44)*2.75);
                    finish += vec3<f32>(0.15,0.34,0.38)*exp(-abs(pool_dist-4.65)*3.2)*reflection_mask;
                    paint = mix(paint,finish,up);
                    paint *= 1.0-0.59*exp(-3.4*contact);
                }
            }
            if (lights.enhanced & HORIZON_BIT)!=0u && in.color.r>= -20.5 {
                let city=horizon_surface(p,n,ray,length(delta),in.color.rgb,paint);
                colour=select(encode_22(city),city,linear_output);
            } else {
                colour = select(paint,decode_22(max(paint,vec3<f32>(0.0))),linear_output);
            }
        }
    }
}
}
    let district = (lights.enhanced >> 18u) & 15u;
    if (district!=0u || (lights.enhanced & (CANTINA_BIT | LOWER_CITY_BIT | JAVYAR_BIT | FLATS_BIT | RESIDENCE_BIT | NORTH_BIT))!=0u) && (params.flags & ON_TOP)==0u &&
        (params.flags & (ROOM | OPAQUE_SURFACE))!=0u && !water {
        let normal = safe_normalize(in.world_normal,vec3<f32>(0.,1.,0.));
        let raw = select(colour,encode_22(max(colour,vec3<f32>(0.))),linear_output);
        let room = (params.flags & ROOM)!=0u;
        var tinted = raw;
        if district!=0u {
            var kind = -1.;
@if(VERTEX_COLORS) {
            if in.color.r < -48.5 { kind = district_kind(in.color.r); }
}
            if district!=9u && district!=10u {
                tinted = district_surface(in.world_position.xyz,normal,raw,room,district,kind);
            }
        } else if (lights.enhanced & (RESIDENCE_BIT | NORTH_BIT))!=0u {
            tinted = upper_city(in.world_position.xyz,normal,raw,room);
        } else if (lights.enhanced & (LOWER_CITY_BIT | FLATS_BIT))!=0u {
            tinted = lower_city(in.world_position.xyz,normal,raw,room);
        } else if (lights.enhanced & JAVYAR_BIT)!=0u {
            tinted = javyar_surface(in.world_position.xyz,normal,raw,room);
        } else {
            tinted = cantina_surface(in.world_position.xyz,normal,raw,room);
        }
        colour = select(tinted,decode_22(max(tinted,vec3<f32>(0.))),linear_output);
    }
    let fog_active = (params.flags & FOG) != 0u
        && (enhanced || (params.flags & (OPAQUE_SURFACE | DISCARD_ZERO_ALPHA)) != 0u);
    if fog_active {
@if(MATERIAL_WEATHER) {
        let fog_dist = length(in.world_position.xyz - view.world_position);
        let fog_range = fog_range_now();
        var fog_amount = 1.0 - clamp((fog_range.y - fog_dist) / max(fog_range.y - fog_range.x, 1e-4), 0.0, 1.0);
        // How much of the light over 1 the fog keeps: a look file's fog of
        // low ground leaves the far sky's lamps brighter.
        var hdr_keep = 1.0 - fog_amount;
        // The fog that fills low ground, such as a pit, under the look
        // file's `height_fog_density`.
        if linear_output && weather.area.z > 0.001 {
            // A look file can thin the fog over the far sky
            // (`look_file::AreaLook::sky_fog`).
            let sky_t = select(0.0, smoothstep(weather.sky.x, weather.sky.y, fog_dist), weather.sky.y > 0.0);
            let pit_depth = max(weather.area.w - in.world_position.y, 0.0);
            let pit_t = clamp(pit_depth / 14.0, 0.0, 1.0);
            let dist_t = smoothstep(24.0, 160.0, fog_dist);
            let density = weather.area.z * select(1.0, rain_map_params.fog.z, rain_map_params.weather.w > 0.5);
            let hf = 1.0 - exp(-density * (pit_t * pit_t * 2.6 + dist_t * 0.52));
            let near_fog = max(fog_amount, clamp(hf, 0.0, 0.82));
            let sky_fog = min(fog_amount, weather.sky.z);
            fog_amount = mix(near_fog, sky_fog, sky_t);
            hdr_keep = mix(1.0 - fog_amount * 0.35, 1.0, sky_t);
        }
        if fog_amount > 0.0 {
            if linear_output {
                // Blend [0, 1] perceptually so distant fog matches Classic contrast
                // instead of washing out shadow detail in linear light.
                let base_lin = clamp(colour, vec3<f32>(0.0), vec3<f32>(1.0));
                let over_lin = max(colour - vec3<f32>(1.0), vec3<f32>(0.0));
                let fogged_gamma = mix(encode_22(base_lin), fog_colour_now(), fog_amount);
                colour = decode_22(fogged_gamma) + over_lin * hdr_keep;
            } else {
                colour = mix(colour, fog_colour_now(), fog_amount);
            }
        }
} @else {
        let fog_dist = length(in.world_position.xyz - view.world_position);
        var fog_amount = 1.0 - clamp((params.fog_range.y - fog_dist) / max(params.fog_range.y - params.fog_range.x, 1e-4), 0.0, 1.0);
        if (lights.enhanced & CANTINA_BIT)!=0u && abs(in.world_position.x-110.)<10.3 {
            // The club is twice as deep as the bar. Keep its lit end wall
            // visible from the door without changing haze in the arena.
            fog_amount *= 1.-.76*smoothstep(-96.,-90.,in.world_position.z);
        } else if (lights.enhanced & CANTINA_BIT)!=0u && in.world_position.x>174. {
            // Preserve the opposite gallery across the width of the arena.
            fog_amount *= .24;
        }
        if fog_amount > 0.0 {
            if linear_output {
                // Blend [0, 1] perceptually so distant fog matches Classic contrast
                // instead of washing out shadow detail in linear light.
                let base_lin = clamp(colour, vec3<f32>(0.0), vec3<f32>(1.0));
                let over_lin = max(colour - vec3<f32>(1.0), vec3<f32>(0.0));
                let fogged_gamma = mix(encode_22(base_lin), params.fog_color.rgb, fog_amount);
                colour = decode_22(fogged_gamma) + over_lin * (1.0 - fog_amount);
            } else {
                colour = mix(colour, params.fog_color.rgb, fog_amount);
            }
        }
}
    }
    // The own body near the first-person eye is cut away (`near_cut`), gated
    // behind `NEAR_CUT` so every other opaque mesh compiles without `discard`
    // and keeps hardware Early-Z.
@if(NEAR_CUT) {
    if near_cut(in.instance_index, in.world_position.xyz) {
        discard;
    }
}
    // Alpha 0 (the vertex's included: a punch-through particle faded out)
    // hides nothing behind it.
@if(ALPHA_TEST) {
@if(!ALPHA_TO_COVERAGE) {
    if (params.flags & DISCARD_ZERO_ALPHA) != 0u && alpha == 0.0 {
        discard;
    }
    if (params.flags & PUNCH_THROUGH) != 0u && alpha <= PUNCH_THROUGH_CUT {
        discard;
    }
}
}
    // An added surface a clip fades (the swoop's thruster cards, its start
    // lights' flares) adds by the alpha it keys (`faded_additive`).
    if (params.flags & ADD_FADE) != 0u {
        colour = colour * clamp(tint.a, 0.0, 1.0);
    }
@if(ENHANCED_LIGHTING) {
    if enhanced && (lights.enhanced & SOFT_PARTICLES_BIT) != 0u && !water
        && (params.flags & (OPAQUE_SURFACE | DISCARD_ZERO_ALPHA | PUNCH_THROUGH | OPAQUE_ALPHA)) == 0u
        && (params.flags & ON_TOP) == 0u
    {
        // Particles whose vertex colours hold the room's light already
        // (`particle_light.rs`) skip the area's flat ambient. The numbers
        // of this tint are copied in `particle_light::old_tint`.
        if (params.flags & VERTEX_ALPHA) != 0u && (params.flags & UNLIT) != 0u && params.glow.x <= 1.0
            && params.glow.z < 0.5 && params.glow.w <= 0.5
        {
            var amb_src = params.world_ambient.rgb;
            if linear_output {
                amb_src = decode_22(amb_src);
            }
            let amb_tint = clamp(amb_src * 1.45 + vec3<f32>(0.22), vec3<f32>(0.24), vec3<f32>(1.0));
            colour = colour * mix(vec3<f32>(1.0), amb_tint, 0.45);
        }
    }
    // An effect that glows is brighter than white under Enhanced lighting,
    // and bloom spreads what is above white (`rolloff.rs`).
    if enhanced && params.glow.x != 1.0 {
        var glow_scale = params.glow.x;
        if linear_output {
            glow_scale = pow(max(params.glow.x, 0.0), 2.2);
        }
        colour = colour * glow_scale;
    }
}
    return vec4<f32>(colour, alpha);
}

fn shade(in: VertexOutput, is_front: bool) -> vec4<f32> {
@if(OVERDRAW_PRE_DISCARD) {
    return overdraw_colour();
}
@if(RAY_QUERIES) {
    ray_pixel = floor(in.position.xy);
}
    // Its slot's values over its own (slot 0, none, leaves them).
    let moving = animated[min(params.slot, ANIMATED_SLOTS - 1u)];
@if(TWO_SIDED) {
    let side = select(moving.sides.y, moving.sides.x, is_front);
    if side <= 0.0 {
        discard;
    }
} @else {
    let side = 1.0;
}
@if(SLOT_TINT) {
    // A material tinted through its slot (`material::Animated::tint`).
    let tint = vec4<f32>(params.tint.rgb * moving.illum_alpha.rgb, params.tint.a * moving.illum_alpha.a * side);
} @else {
    let tint = vec4<f32>(params.tint.rgb, params.tint.a * moving.illum_alpha.a * side);
}
    // `uv_surface` is where the fragment lies on the surface, and `uv` where
    // the view ray meets the height map under it (`parallax_uv`).
@if(VERTEX_UVS_A) {
@if(HAS_HEIGHT_MAP) {
    let uv_surface = in.uv + params.uv_offset + moving.uv.xy;
    let uv = parallax_uv(
        uv_surface,
        in.world_position.xyz,
        dpdx(in.world_position.xyz),
        dpdy(in.world_position.xyz),
        dpdx(uv_surface),
        dpdy(uv_surface),
    );
} @else {
    let uv = in.uv + params.uv_offset + moving.uv.xy;
    let uv_surface = uv;
}
} @else {
    let uv = vec2<f32>(0.0);
    let uv_surface = uv;
}
@if(VERTEX_UVS_B) {
    let uv2 = in.uv_b;
} @else {
    let uv2 = vec2<f32>(0.0);
}
    // The view's mip bias (none but under TAA or DLSS, which draw fewer
    // pixels a frame than they show) keeps the texture as sharp as the
    // frame shown. The lightmap and the env map take none: they are soft
    // light, not the surface's detail.
    var texel = textureSampleBias(base_texture, base_sampler, uv, view.mip_bias);
@if(HAS_HEIGHT_MAP) {
    if parallax_wall > 0.001 {
        texel = vec4<f32>(parallax_wall_colour(texel.rgb, uv), texel.a);
    }
}
@if(VERTEX_COLORS) {
    let texsize=vec2<f32>(textureDimensions(base_texture));
    let portrait_grad=PortraitGradients(haven_vector(dpdx(in.world_position.xyz)),
        haven_vector(dpdy(in.world_position.xyz)),dpdx(uv),dpdy(uv),
        vec2<f32>(dpdx(in.color.r),dpdy(in.color.r)));
    let lumen_lod=log2(max(1.,max(length(portrait_grad.uv_dx*texsize),length(portrait_grad.uv_dy*texsize))));
}
    // A texture without alpha (DXT1 kept in blocks): its transparent texel
    // is opaque black, as the games drew DXT1.
    if (params.flags & OPAQUE_TEXTURE) != 0u {
        texel.a = 1.0;
    }
    var shade = tint;
    // A recoloured texture: its whitest part stays white, the rest of its
    // brightness takes the tint's colour.
    if (params.flags & RECOLOUR) != 0u {
        let high = max(texel.r, max(texel.g, texel.b));
        let low = min(texel.r, min(texel.g, texel.b));
        texel = vec4<f32>(vec3<f32>(low) + (high - low) * tint.rgb, texel.a);
        shade = vec4<f32>(1.0, 1.0, 1.0, tint.a);
    }
    var base = texel * shade;
@if(!WOUND_CAP) {
    // Sliced two-sided body pieces (`OdysseyMaterial::sliced_body`): darken
    // interior backfaces into a solid charred carbon lining so hollow armor
    // plates and open robes are never see-through.
    if !is_front && (params.flags & OPAQUE_SURFACE) != 0u && params.glow.w > 0.5 {
        base = vec4<f32>(base.rgb * 0.14 + vec3<f32>(0.025), base.a);
    }
}
@if(WOUND_CAP) {
@if(VERTEX_UVS_A) {
    let wound_uv = in.uv;
} @else {
    let wound_uv = vec2<f32>(0.0);
}
@if(VERTEX_COLORS) {
    let wound_rim = in.color.r;
    let wound_seed = in.color.g;
} @else {
    let wound_rim = 0.0;
    let wound_seed = 0.0;
}
    let wound = eval_wound_cap(wound_uv, wound_rim, wound_seed, params.uv_offset.x, params.uv_offset.y);
    base = vec4<f32>(wound.albedo * shade.rgb, shade.a);
    let wound_emissive = wound.emissive;
}
@if(ALPHA_TO_COVERAGE) {
    var a2c_alpha = select(base.a, tint.a, (params.flags & ENVMAP) != 0u);
    a2c_alpha = select(a2c_alpha, 1.0, (params.flags & OPAQUE_ALPHA) != 0u);
@if(VERTEX_COLORS) {
    if (params.flags & VERTEX_LIGHT) == 0u && (params.flags & VERTEX_ALPHA) != 0u {
        a2c_alpha = a2c_alpha * in.color.a;
    }
}
    let a2c_sharpened = clamp(
        (a2c_alpha - PUNCH_THROUGH_CUT) / max(fwidth(a2c_alpha), 1e-4) + 0.5,
        0.0,
        1.0,
    );
}
@if(ENHANCED_LIGHTING) {
    let enhanced = (lights.enhanced & ENHANCED_BIT) != 0u;
@if(LEGACY_BLEND) {
    let linear_output = false;
} @else {
@if(MULTISAMPLED) {
    let linear_output = false;
} @else {
    let linear_output = (lights.enhanced & LINEAR_MAIN_BIT) != 0u && (params.flags & ON_TOP) == 0u;
}
}
    let pbr_on = enhanced && (lights.enhanced & PBR_BIT) != 0u && (params.flags & WATER) == 0u && (params.flags & ON_TOP) == 0u;
} @else {
    let enhanced = false;
    let linear_output = false;
    let pbr_on = false;
}
    // An unlit, blended surface without a room's light, an env map, a
    // lightmap, water or a shadow takes its colour from here alone.
@if(PLAIN_UNLIT_SURFACE) {
@if(!AO_DEBUG) {
@if(!AO_DEBUG_NORMALS) {
@if(!RAY_QUERIES) {
    var plain_col = base.rgb;
    if linear_output {
        plain_col = decode_22(plain_col);
    }
@if(HAS_EMISSIVE_MAP) {
    plain_col = add_glow(plain_col, uv, linear_output, enhanced);
}
    let plain = finish_surface(
        in,
        plain_col,
        select(base.a, 1.0, (params.flags & OPAQUE_ALPHA) != 0u),
        tint,
        linear_output,
        enhanced,
        false,
    );
    var plain_rgb = plain.rgb;
    if linear_output {
        plain_rgb = sanitize_hdr(plain_rgb);
    }
@if(OVERDRAW_DEBUG) {
    return overdraw_colour();
}
    return vec4<f32>(plain_rgb, plain.a);
}
}
}
}
@if(!PLAIN_UNLIT_SURFACE || AO_DEBUG || AO_DEBUG_NORMALS || RAY_QUERIES) {
@if(!AO_DEBUG) {
@if(!AO_DEBUG_NORMALS) {
    var plain_unlit = (params.flags & PLAIN_UNLIT_MASK) == UNLIT;
@if(RAY_QUERIES) {
    plain_unlit = plain_unlit && shadows.debug != 5u && shadows.debug != 6u;
}
    if plain_unlit {
        var plain_col = base.rgb;
        if linear_output {
            plain_col = decode_22(plain_col);
        }
@if(HAS_EMISSIVE_MAP) {
        plain_col = add_glow(plain_col, uv, linear_output, enhanced);
}
        let plain = finish_surface(
            in,
            plain_col,
            select(base.a, 1.0, (params.flags & OPAQUE_ALPHA) != 0u),
            tint,
            linear_output,
            enhanced,
            false,
        );
        var plain_rgb = plain.rgb;
        if linear_output {
            plain_rgb = sanitize_hdr(plain_rgb);
        }
        var plain_a = plain.a;
@if(ALPHA_TO_COVERAGE) {
        if (params.flags & PUNCH_THROUGH) != 0u {
            plain_a = a2c_sharpened;
        }
}
@if(OVERDRAW_DEBUG) {
        return overdraw_colour();
}
        return vec4<f32>(plain_rgb, plain_a);
    }
}
}
@if(HAS_LIGHTMAP_TEX) {
    var lightmap_texel = vec4<f32>(1.0);
    if (params.flags & HAS_LIGHTMAP) != 0u {
        lightmap_texel = textureSample(lightmap_texture, lightmap_sampler, uv2);
    }
} @else {
    let lightmap_texel = vec4<f32>(1.0);
}
@if(HAS_DIR_LIGHTMAP_TEX) {
    var dir_lm_texel = vec4<f32>(0.5, 0.5, 1.0, 0.0);
}
    var bump_texel = vec4<f32>(0.5, 0.5, 1.0, 1.0);
@if(HAS_PBR_RM_TEX) {
    var rm_texel = vec4<f32>(0.82, 0.0, 1.0, 1.0);
} @else {
    let rm_texel = vec4<f32>(0.82, 0.0, 1.0, 1.0);
}
@if(ENHANCED_LIGHTING) {
    if pbr_on {
@if(HAS_DIR_LIGHTMAP_TEX) {
        if (params.flags & HAS_DIR_LIGHTMAP) != 0u {
            dir_lm_texel = textureSample(dir_lightmap_texture, lightmap_sampler, uv2);
        }
}
        if (params.flags & HAS_NORMAL_MAP) != 0u {
            bump_texel = textureSampleBias(bump_normal_texture, base_sampler, uv, view.mip_bias);
@if(HAS_HEIGHT_MAP) {
            // A wall's normals are the rim's stretched like its colour.
            bump_texel = mix(bump_texel, vec4<f32>(0.5, 0.5, 1.0, 1.0), parallax_wall);
}
        }
@if(HAS_PBR_RM_TEX) {
        if (params.flags & HAS_PBR_RM) != 0u {
            rm_texel = textureSampleBias(pbr_rm_texture, base_sampler, uv, view.mip_bias);
@if(HAS_HEIGHT_MAP) {
            if parallax_wall > 0.001 {
                let wall_rm = textureSampleLevel(pbr_rm_texture, base_sampler, uv, parallax_wall_level(textureDimensions(pbr_rm_texture)));
                rm_texel = mix(rm_texel, wall_rm, parallax_wall);
            }
}
        }
}
    }
@if(HAS_LIGHTMAP_TEX) {
    var dlm_x = vec2<f32>(0.0);
    var dlm_y = vec2<f32>(0.0);
    if enhanced && (params.flags & HAS_LIGHTMAP) != 0u {
        dlm_x = dpdx(uv2);
        dlm_y = dpdy(uv2);
    }
}
}
@if(ENHANCED_LIGHTING || WATER_SURFACE) {
    var dp1 = vec3<f32>(0.0);
    var dp2 = vec3<f32>(0.0);
    var duv1 = vec2<f32>(0.0);
    var duv2 = vec2<f32>(0.0);
    if (params.flags & (HAS_BUMPMAP | HAS_NORMAL_MAP | WATER | OPAQUE_WATER | SHORE_WATER)) != 0u {
        dp1 = dpdx(in.world_position.xyz);
        dp2 = dpdy(in.world_position.xyz);
        duv1 = dpdx(uv_surface);
        duv2 = dpdy(uv_surface);
    }
}
@if(TRANSPARENT_SURFACE) {
@if(SRC_ALPHA_BLEND) {
    if (params.flags & (OPAQUE_ALPHA | ENVMAP | WATER | OPAQUE_WATER | SHORE_WATER)) == 0u {
        var early_a = base.a;
@if(VERTEX_COLORS) {
        if (params.flags & VERTEX_LIGHT) == 0u && (params.flags & VERTEX_ALPHA) != 0u {
            early_a = early_a * in.color.a;
        }
}
        if early_a <= 0.001 {
            discard;
        }
    }
}
}
@if(ALPHA_TEST) {
@if(!ALPHA_TO_COVERAGE) {
    if (params.flags & (DISCARD_ZERO_ALPHA | PUNCH_THROUGH)) != 0u
        && (params.flags & (OPAQUE_ALPHA | ENVMAP | WATER | OPAQUE_WATER | SHORE_WATER)) == 0u
    {
        var early_a = base.a;
@if(VERTEX_COLORS) {
        if (params.flags & VERTEX_LIGHT) == 0u && (params.flags & VERTEX_ALPHA) != 0u {
            early_a = early_a * in.color.a;
        }
}
        if ((params.flags & DISCARD_ZERO_ALPHA) != 0u && early_a == 0.0)
            || ((params.flags & PUNCH_THROUGH) != 0u && early_a <= PUNCH_THROUGH_CUT)
        {
            discard;
        }
    }
}
}
@if(OVERDRAW_DEBUG) {
    return overdraw_colour();
}
@if(ENHANCED_LIGHTING) {
@if(HAS_LIGHTMAP_TEX) {
    if enhanced && (params.flags & HAS_LIGHTMAP) != 0u {
        lightmap_texel = sample_lightmap_bicubic(uv2, dlm_x, dlm_y, lightmap_texel);
    }
}
}
    let lightmap = lightmap_texel.rgb;
    let raw_has_normal = dot(in.world_normal, in.world_normal) > 1e-8;
    let geom_normal = select(vec3<f32>(0.0, 1.0, 0.0), normalize(in.world_normal), raw_has_normal);
    var shade_normal = geom_normal;
@if(ENHANCED_LIGHTING) {
    if pbr_on && raw_has_normal && (params.flags & (HAS_BUMPMAP | HAS_NORMAL_MAP)) != 0u {
        shade_normal = compute_shading_normal(geom_normal, uv, bump_texel, dp1, dp2, duv1, duv2);
    }
    let view_dir = safe_normalize(view.world_position - in.world_position.xyz, vec3<f32>(0.0, 0.0, 1.0));
} @else {
    let view_dir = vec3<f32>(0.0, 0.0, 1.0);
}
    var pbr = PbrProps(0.82, 0.0, vec3<f32>(0.04), 1.0, 0.0);
@if(WET_SURFACE) {
    // How much of a floor a puddle covers here, and whether the floor lies
    // where puddles may form (`wet_surface`).
    var puddle_mask = 0.0;
    var puddle_deck = 0.0;
}
@if(ENHANCED_LIGHTING) {
    if pbr_on {
        pbr = derive_pbr(base.rgb, texel.a, rm_texel);
@if(HAS_PAINT_COAT) {
        // Where the `_rm` map's alpha is under 1 the surface is painted: the
        // paint under the coat turns rougher, and a clear coat lies over it.
        // Taken outside the branch on the texel's own alpha, so every pixel of
        // a 2x2 quad takes part in the derivative.
        let normal_px = length(fwidth(shade_normal));
        let coat_share = 1.0 - rm_texel.a;
        if maps.paint.x > 0.0 && (params.flags & HAS_PBR_RM) != 0u && coat_share > 0.004 {
            pbr.roughness = min(pbr.roughness + maps.paint.z * coat_share, 1.0);
            // A bumpy patch smaller than a pixel widens the coat's mirror.
            let coat_rough = min(sqrt(maps.paint.y * maps.paint.y + 0.5 * normal_px * normal_px), 0.6);
            coat = vec3<f32>(maps.paint.x * coat_share, coat_rough, maps.paint.w);
        }
}
@if(WET_SURFACE) {
        var cached_rain_exp = -1.0;
        let cam_d_rain = length(view.world_position - in.world_position.xyz);
        if weather.area.x > 0.001 && (params.flags & ROOM) != 0u && geom_normal.y > 0.85 {
            // A look file can keep puddles near the walkable floor's
            // height (`look_file::AreaLook::puddle_band`), so none forms
            // down in a pit of low-ground fog.
            let band = weather.sky.w;
            let deck_band = select(1.0, 1.0 - smoothstep(0.45 * band, band, abs(in.world_position.y - weather.area.w)), band > 0.0);
            puddle_deck = deck_band;
            if deck_band > 0.001 {
                let exp_rain = rain_exposure(in.world_position.xyz);
                cached_rain_exp = exp_rain;
                if exp_rain > 0.001 {
                    // The cavity and the bright raised ribs break the
                    // puddles' edges, so the water does not lie over them.
                    let surf_luma = dot(base.rgb, LUMA);
                    let relief = clamp(pbr.cavity * 0.60 + smoothstep(0.28, 0.72, surf_luma) * 0.40, 0.0, 1.0);
                    let pd = puddle_at(in.world_position.xz, relief, rain_map::puddles_now(rain_map_params, weather.area.x)) * deck_band * exp_rain;
                    // Rain fills the joints, slots and pits (low cavity)
                    // first, even between the pools.
                    let groove = (1.0 - smoothstep(0.38, 0.55, pbr.cavity)) * deck_band;
                    puddle_mask = max(pd.x, groove * mix(0.7, 1.0, pd.y)) * exp_rain;
                    let damp = pd.y;
                    // Water darkens what lies under it a little. Its look
                    // comes from what it reflects.
                    let wet_darken = mix(1.0, 0.66, puddle_mask) * mix(1.0, 0.88, damp * (1.0 - puddle_mask));
                    base = vec4<f32>(base.rgb * wet_darken, base.a);
                    // A pool is flat but for 12% of the texture's bumps and
                    // the rings of the drops landing in it.
                    var pool_n = normalize(mix(shade_normal, geom_normal, puddle_mask * 0.88));
                    let ripple_fade = (1.0 - smoothstep(9.0, 22.0, cam_d_rain)) * puddle_mask * smoothstep(0.15, 0.55, puddle_mask);
                    if ripple_fade > 0.005 {
                        let drops = rain_map::drops_now(rain_map_params, weather.rain.xy);
                        let rip = rain_ripples::rings_lod(in.world_position.xz, globals.time, drops, cam_d_rain) * ripple_fade;
                        pool_n = normalize(pool_n + vec3<f32>(rip.x, 0.0, rip.y));
                    }
                    shade_normal = pool_n;
                    // The floor between the puddles can stay rough enough
                    // that its tiles never ask for reflections
                    // (`look_file::AreaLook::dry_floor_roughness`), and a
                    // puddle is smooth (0.045) but never as smooth as water.
                    let dry_rough = max(pbr.roughness * mix(1.0, 0.76, damp), weather.area.y);
                    pbr.roughness = mix(dry_rough, 0.045, puddle_mask);
                    pbr.f0 = mix(pbr.f0, vec3<f32>(0.04), puddle_mask * 0.75);
                    pbr.shiny = select(pbr.shiny, puddle_mask * 0.78, deck_band > 0.1);
                } else if weather.area.y > 0.0 {
                    pbr.roughness = max(pbr.roughness, weather.area.y);
                    pbr.shiny = select(pbr.shiny, 0.0, deck_band > 0.1);
                }
            } else {
                pbr.roughness = max(pbr.roughness, weather.area.y);
            }
        }
        // Rain wets everything under it. The puddles keep their own look.
        if weather.wet.x > 0.0 && (params.flags & LAMP_TEXELS) == 0u {
            let normal_px = length(fwidth(shade_normal));
            let wet_base = rain_map::wet_now(rain_map_params, weather.wet.x);
            if wet_base >= 0.002 && puddle_mask < 0.999 {
                var exp_rain = cached_rain_exp;
                if exp_rain < 0.0 {
                    exp_rain = rain_exposure(in.world_position.xyz);
                }
                let wet = wet_base * exp_rain;
                if wet >= 0.002 {
                    var paint_share = 0.0;
@if(HAS_PAINT_COAT) {
                    paint_share = select(0.0, coat.x / maps.paint.x, maps.paint.x > 0.0);
}
                    let ws = wet_surface(in.world_position.xyz, base.rgb, geom_normal, shade_normal, pbr, paint_share, cam_d_rain, normal_px, wet);
                    let dry = 1.0 - puddle_mask;
                    base = vec4<f32>(base.rgb * mix(vec3<f32>(1.0), ws.colour, dry), base.a);
                    pbr.roughness = mix(ws.roughness, pbr.roughness, puddle_mask);
                    shade_normal = normalize(mix(ws.normal, shade_normal, puddle_mask));
                    let film = ws.film * dry;
                    wet_film = vec3<f32>(film, ws.film_rough, coat.x);
                    // Paint already has its clear coat: the water on it
                    // keeps that coat rather than adding a second mirror.
                    if film > coat.x {
                        let painted = coat.x > 0.0;
                        coat = vec3<f32>(
                            film,
                            select(ws.film_rough, min(coat.y, ws.film_rough), painted),
                            select(weather.wet.z, max(coat.z, weather.wet.z), painted),
                        );
                    }
                }
            }
        }
}
    }
}
@if(DETAIL_NORMAL) {
    detail_normal = select(vec3<f32>(0.0), shade_normal, raw_has_normal);
}
    var pbr_spec = vec3<f32>(0.0);
@if(HAS_DIR_LIGHTMAP_TEX) {
    var dir_mod = 1.0;
    var dom_dir = geom_normal;
    var dir_str = 0.0;
@if(ENHANCED_LIGHTING) {
    if pbr_on && (params.flags & HAS_DIR_LIGHTMAP) != 0u && raw_has_normal {
        let diff_dir = dir_lm_texel.rgb - vec3<f32>(0.5);
        dir_str = dir_lm_texel.a;
        if dir_str > 0.01 && dot(diff_dir, diff_dir) > 1e-4 {
            dom_dir = normalize(dir_lm_texel.rgb * 2.0 - vec3<f32>(1.0));
            let ndotl_geom = max(dot(geom_normal, dom_dir), 0.15);
            let ndotl_shade = max(dot(shade_normal, dom_dir), 0.0);
            dir_mod = mix(1.0, clamp(ndotl_shade / ndotl_geom, 0.35, 1.85), dir_str * 0.85);
        }
    }
}
} @else {
    let dir_mod = 1.0;
    let dom_dir = geom_normal;
    let dir_str = 0.0;
}
@if(RAY_QUERIES) {
    if (shadows.debug == 5u || shadows.debug == 6u) && shadows.rays != 0u {
        return ray_debug(in.world_position.xyz, base.rgb, select(1u, 2u, shadows.debug == 6u));
    }
}
    let raw_self_lit = select(params.self_illum.rgb, moving.illum_alpha.rgb, moving.uv.z > 0.5);
    // A room's light fitting or display screen carries `LAMP_TEXELS` or `self_illum`
    // and often has its own fitted-light proxy placed inches in front of its face.
    let is_room_emissive = (params.flags & ROOM) != 0u
        && ((params.flags & LAMP_TEXELS) != 0u || max3(raw_self_lit) > 0.05);
    var self_lit = raw_self_lit;
    if light_trial() != 0u && (params.flags & LAMP_TEXELS) != 0u {
        self_lit = self_lit * smoothstep(0.8, 1.0, max3(texel.rgb));
    }
    // A Jedi Academy prop's glow is the room's light where it stands
    // (`ROOM_GLOW`). Where the light probes light it, under Enhanced
    // lighting, it glows not at all, so the room's light is not counted
    // twice.
    // A prop whose lightmap stands in for the room's light (under a bake)
    // keeps that lightmap: the probes do not light a lightmapped surface,
    // so it is the prop's only light under Enhanced lighting too. Left
    // out, such a prop was black.
    // A room is never such a prop, and without Enhanced lighting no probe
    // lights it, so both shaders leave the check out.
@if(ENHANCED_LIGHTING && !ROOM_SURFACE) {
    if params.self_illum.w >= ROOM_GLOW && lights.enhanced != 0u && (params.flags & PROBED) != 0u
        && probe_has_light(mesh_owner(in.instance_index)) {
        self_lit = vec3<f32>(0.0);
    }
}
    // Ambient occlusion (`ambient_occlusion`) darkens the room's light: the
    // area's flat ambient, the light probes' light and, at a lower share,
    // the lightmap. Under Classic lighting there is none.
    let open = ambient_open(in.position);
@if(AO_DEBUG) {
    // `KJK_AO_DEBUG=1`: the occlusion alone, white in the open.
    return vec4<f32>(vec3<f32>(open), 1.0);
}
@if(AO_DEBUG_NORMALS) {
    // `KJK_AO_DEBUG=2`: the normal the prepass wrote, as Bevy stores it
    // (each axis from -1 to 1 as 0 to 1).
    return vec4<f32>(textureLoad(normal_prepass_texture, vec2<i32>(in.position.xy), 0i).rgb, 1.0);
}
    let room_kept = room_light_kept(open, base.rgb);
    // `KJK_SHADOW_DEBUG=7`: the rooms keep half of their baked light (the
    // light kinds' trial). 8 is the same trial with the fitted lights baked
    // into the rooms' lightmaps (`fitted_lights::baked`). 9 keeps none of
    // it, so only the fitted lights show (`fitted_lights::Mode::LampsOnly`).
    let trial = light_trial() != 0u;
    let baked_trial = light_trial() == 8u;
    let dimmed = select(select(1.0, 0.5, trial), 0.0, light_trial() == 9u);
    // Under 8 a room's lightmap is the bake. It is shown whole, and it is
    // stored at 1 / `BAKED_GAIN` of its level so a level above 1 fits.
@if(HAS_LIGHTMAP_TEX) {
    let baked_room = baked_trial && (params.flags & ROOM_LIGHTMAP) != 0u
        && (params.flags & HAS_LIGHTMAP) != 0u;
    let is_linear_lm = (params.flags & HAS_LIGHTMAP) != 0u && (params.flags & LINEAR_LIGHTMAP) != 0u;
    var baked = vec3<f32>(0.0);
    var baked_linear_hdr = vec3<f32>(0.0);
    if is_linear_lm {
        // `.klm` stores true linear HDR radiance; apply AO linearly and keep HDR > 1.0 in `baked_linear_hdr`.
        let ao_lin = mix(vec3<f32>(1.0), decode_22(room_kept), LIGHTMAP_OCCLUDED);
        var lin = max(lightmap, vec3<f32>(0.0)) * ao_lin * select(dimmed, 1.0, baked_room) * dir_mod;
        if enhanced && (params.flags & (OPAQUE_WATER | WATER | SHORE_WATER | ON_TOP)) == 0u {
            lin = apply_dark_room_lift(lin, geom_normal, raw_has_normal, ao_lin);
        }
        baked_linear_hdr = max(lin - vec3<f32>(1.0), vec3<f32>(0.0));
        baked = encode_22(min(lin, vec3<f32>(1.0)));
    } else {
        var lm_rgb = lightmap;
@if(ENHANCED_LIGHTING) {
@if(HAS_DIR_LIGHTMAP_TEX) {
        if pbr_on && dir_mod != 1.0 {
            lm_rgb = encode_22(decode_22(lightmap) * dir_mod);
        }
}
        if enhanced && !baked_room && (params.flags & ROOM) != 0u
            && (params.flags & HAS_LIGHTMAP) != 0u
            && (params.flags & OPAQUE_WATER) == 0u
        {
            let sky_lum = dot(params.fog_color.rgb, LUMA);
            let outdoor = select(0.0, smoothstep(0.24, 0.54, sky_lum), (params.flags & FOG) != 0u);
            if outdoor > 0.001 {
                let lm_luma = dot(lm_rgb, LUMA);
                let shadow_t = 1.0 - smoothstep(0.02, 0.22, lm_luma);
                let hemi = select(0.75, 0.55 + 0.45 * clamp(geom_normal.y * 0.5 + 0.5, 0.0, 1.0), raw_has_normal);
                let sky_fill = mix(params.world_ambient.rgb, params.fog_color.rgb, 0.50) * (0.18 * outdoor * hemi);
                lm_rgb = min(lm_rgb + sky_fill * shadow_t, vec3<f32>(1.0));
            }
        }
}
        baked = lm_rgb * mix(vec3<f32>(1.0), room_kept, LIGHTMAP_OCCLUDED)
            * select(dimmed, BAKED_GAIN, baked_room);
        if enhanced && (params.flags & (OPAQUE_WATER | WATER | SHORE_WATER | ON_TOP)) == 0u && dark_room_light() > 0.001 {
            let ao_lin = mix(vec3<f32>(1.0), decode_22(room_kept), LIGHTMAP_OCCLUDED);
            let lifted = apply_dark_room_lift(decode_22(baked), geom_normal, raw_has_normal, ao_lin);
            baked = encode_22(min(lifted, vec3<f32>(1.0)));
        }
    }
} @else {
    let baked_room = false;
    let is_linear_lm = false;
    let baked = vec3<f32>(0.0);
    let baked_linear_hdr = vec3<f32>(0.0);
}
    // Under the trial a surface without a lightmap keeps half of its own
    // glow where its texture is dull. Many doors glow at full white in place
    // of baked light, and they darken with the room. A bright texel, such as
    // a lamp's tube or a screen, keeps all of its glow.
    // Under the baked trial a door glows no more than the room around it
    // is lit: the probes hold the baked lightmaps' light where it stands. A
    // door kept half of its glow in a room that the bake left dark, and the
    // owner said of it on 18 November 2026: "the doors are too bright
    // compared to the surrounding door frame and wall".
    var dull = dimmed;
@if(!ROOM_SURFACE) {
    if baked_trial && (params.flags & PROBED) != 0u && (params.flags & ROOM) == 0u {
        let around = probe_light(mesh_owner(in.instance_index), vec3<f32>(0.0));
        if around.w > 0.5 {
            dull = min(dimmed, max(GLOW_BY_ROOM * BAKED_GAIN * dot(around.rgb, LUMA), 0.22));
        }
    }
}
    let dull_glow = self_lit * mix(dull, 1.0, smoothstep(0.6, 0.9, max3(texel.rgb)));
    // A lightmapped surface starts from its baked light plus its own glow;
    // anything else from full light. An unlit surface keeps this as it is.
    var lighting = vec3<f32>(1.0);
    if (params.flags & HAS_LIGHTMAP) != 0u {
        lighting = min(vec3<f32>(1.0), self_lit + baked);
    } else if (params.flags & ROOM) != 0u && trial {
        // Under the trial a room's surface with no lightmap keeps half of
        // its light too, as a lightmapped one does. Under the baked trial
        // one that `DARK_UNLIT` marks keeps `BAKED_UNLIT_LIGHT`.
        // Its bright texels, a strip's tubes, keep full light.
        let dark_kept = mix(BAKED_UNLIT_LIGHT, 1.0, smoothstep(0.6, 0.9, max3(texel.rgb)));
        var unlit_kept = vec3<f32>(select(dimmed, dark_kept,
            baked_trial && (params.flags & DARK_UNLIT) != 0u));
        if enhanced && (params.flags & (OPAQUE_WATER | WATER | SHORE_WATER | ON_TOP)) == 0u && dark_room_light() > 0.001 {
            let ao_lin = mix(vec3<f32>(1.0), decode_22(room_kept), LIGHTMAP_OCCLUDED);
            let lifted = apply_dark_room_lift(decode_22(unlit_kept), geom_normal, raw_has_normal, ao_lin);
            unlit_kept = encode_22(min(lifted, vec3<f32>(1.0)));
        }
        lighting = min(vec3<f32>(1.0), dull_glow + unlit_kept);
    }
    // The characters whose shadows may fall on this fragment.
@if(SHADOWED_SURFACE) {
    var near = no_casters();
} @else {
    let near = no_casters();
}
    // Under Enhanced lighting, what a fight's lights give this fragment.
    // It is added to the finished colour as linear light (below). Under
    // Classic lighting it stays at nothing.
    var fight_added = vec3<f32>(0.0);
    var fused_fight_spec = vec3<f32>(0.0);
    let legacy_fight_shiny = select(0.0, 1.0 - texel.a, !pbr_on && (params.flags & ENVMAP) != 0u);
    let want_fight_spec = enhanced
        && (params.flags & (WATER | OPAQUE_WATER)) == 0u
        && raw_has_normal
        && (pbr_on || legacy_fight_shiny > 0.0);
    var baked_over = vec3<f32>(0.0);
    var hybrid_over = vec3<f32>(0.0);
    // How much of a room's baked light the characters' and placeables'
    // shadows leave at this surface.
    var unshadowed = 1.0;
    var fitted_kept = 1.0;
@if(SHADOWED_SURFACE) {
    var run_room_shadow = (params.flags & SHADOWED) != 0u;
} @else {
    var run_room_shadow = false;
}
@if(!ROOM_SURFACE) {
    // Under `KJK_PROBES=only`, a probed model's probe light, shown alone in
    // place of the colour (its w then 1).
    var probe_only = vec4<f32>(0.0);
    // Under `KJK_MODEL_LIGHT` the parts of a model's light, as the baked
    // trial adds them (below): its own glow, the probes' light (from above
    // and from the sides) and the lamps'. `term_floor` is the least probe
    // light (`PROBE_FLOOR`).
    var term_glow = vec3<f32>(0.0);
    var term_above = vec3<f32>(0.0);
    var term_sides = vec3<f32>(0.0);
    var term_lamps = vec3<f32>(0.0);
    var term_floor = vec3<f32>(0.0);
    var term_fitted = vec3<f32>(0.0);
    var has_term_fitted = false;
    if (params.flags & UNLIT) == 0u {
        run_room_shadow = false;
        // Fixed-function lighting, per fragment: an ambient sum, which the
        // material's ambient colour scales, and a diffuse sum, which its
        // diffuse colour scales, starting from the surface's own glow.
        let is_static = (params.flags & STATIC) != 0u;
        let enhanced_room_foliage = enhanced
            && (params.flags & ROOM) != 0u
            && (params.flags & PUNCH_THROUGH) != 0u
            && (params.flags & HAS_LIGHTMAP) == 0u
            && (params.flags & DARK_UNLIT) == 0u;
        let even = (params.flags & EVEN_LIGHT) != 0u;
        // What scales the ambient sum: the material's ambient colour, or
        // nothing on a surface lit evenly.
        let ambient_colour = select(params.ambient.rgb, vec3<f32>(1.0), even);
        var ambient_sum = vec3<f32>(0.0);
        var diffuse_sum = self_lit;
        // Whether the light probes gave this mesh the room's light.
        var from_probes = false;
        let normal = shade_normal;
        let has_normal = raw_has_normal;
        // Under the baked trial a placeable's mesh that the bake lit takes the light
        // the bake gave each of its vertices, in place of the probes' light
        // (`placeable_light.rs`). It is stored as the lightmaps are, and it
        // takes the same share of the occlusion. The material's ambient
        // colour does not scale it, as it does not scale a lightmap.
        var vertex_lit = false;
@if(VERTEX_COLORS) {
        vertex_lit = enhanced && baked_trial && (params.flags & VERTEX_LIGHT) != 0u;
}
        let owner = mesh_owner(in.instance_index);
        let hybrid_probe = enhanced && baked_trial && !vertex_lit
            && (params.flags & HAS_LIGHTMAP) == 0u
            && (params.flags & PROBED) != 0u
            && probe_is_hybrid(owner);
        var indirect_lin = vec3<f32>(0.0);
        var indirect_raw = vec3<f32>(0.0);
        var hybrid_ao = vec3<f32>(1.0);
        if (params.flags & HAS_LIGHTMAP) != 0u {
            diffuse_sum = self_lit + baked;
        } else if vertex_lit {
@if(VERTEX_COLORS) {
            ambient_sum = in.color.rgb * mix(vec3<f32>(1.0), room_kept, LIGHTMAP_OCCLUDED);
            if enhanced && dark_room_light() > 0.001 {
                let ao_lin = mix(vec3<f32>(1.0), decode_22(room_kept), LIGHTMAP_OCCLUDED);
                let lifted = apply_dark_room_lift(decode_22(ambient_sum), normal, has_normal, ao_lin);
                ambient_sum = encode_22(min(lifted, vec3<f32>(1.0)));
            }
}
            from_probes = true;
        } else if hybrid_probe {
            let probe_n = select(vec3<f32>(0.0), normal, has_normal);
            indirect_raw = probe_indirect_linear(owner, probe_n);
@if(RAY_QUERIES) {
            if linear_output
                && (lights.enhanced & RT_DIRECT_BIT) != 0u
                && (lights.enhanced & RT_GI_BIT) != 0u
                && (ddgi.header.near_origin_flags.w & 1) != 0
            {
                let char_ddgi = ddgi_sample(in.world_position.xyz, select(vec3<f32>(0.0, 1.0, 0.0), normal, has_normal), view_dir, false);
                let gi_strength = ddgi.header.bounce_params.z;
                indirect_raw = mix(indirect_raw * gi_strength, char_ddgi.rgb, char_ddgi.w);
            }
}
            if probe_list.sun_way.w > 0.5 {
                let hemi = select(0.75, 0.55 + 0.45 * clamp(normal.y * 0.5 + 0.5, 0.0, 1.0), has_normal);
                let sky_floor = max(decode_22(params.world_ambient.rgb), decode_22(params.fog_color.rgb) * 0.35);
                indirect_raw = max(indirect_raw, sky_floor * (0.45 * hemi));
            }
            hybrid_ao = mix(vec3<f32>(1.0), decode_22(room_kept), LIGHTMAP_OCCLUDED);
            if dark_room_light() > 0.001 {
                indirect_raw = apply_dark_room_lift(indirect_raw, normal, has_normal, hybrid_ao);
            }
            indirect_lin = indirect_raw * ambient_colour * hybrid_ao;
            from_probes = true;
            if probe_list.mode == 1u {
                probe_only = vec4<f32>(encode_22(min(indirect_raw, vec3<f32>(1.0))), 1.0);
            }
        } else if !is_static || enhanced_room_foliage {
            // The area's ambient lights a moving mesh (a creature, a
            // placeable) that has no baked light of its own. Under Enhanced
            // lighting a model of an area takes the light probes' light of
            // where it stands instead, which the lightmaps hold without its
            // lamps (`light_probes.rs`), never below `PROBE_FLOOR` of the
            // flat ambient.
            var area_ambient = params.world_ambient.rgb;
            if enhanced && (params.flags & PROBED) != 0u {
                let probed = probe_light(owner, select(vec3<f32>(0.0), normal, has_normal));
                if probed.w > 0.5 {
                    // Under the baked trial the probes' light is doubled
                    // (below), and the least light is meant after it.
                    let least = select(PROBE_FLOOR, PROBE_FLOOR / BAKED_GAIN_PROBES, baked_trial);
                    area_ambient = max(probed.rgb, params.world_ambient.rgb * least);
                    from_probes = true;
                    if probe_list.mode == 1u {
                        probe_only = vec4<f32>(probed.rgb, 1.0);
                    }
                }
            }
@if(RAY_QUERIES) {
            if linear_output
                && (lights.enhanced & RT_DIRECT_BIT) != 0u
                && (lights.enhanced & RT_GI_BIT) != 0u
                && (ddgi.header.near_origin_flags.w & 1) != 0
            {
                let char_ddgi = ddgi_sample(in.world_position.xyz, select(vec3<f32>(0.0, 1.0, 0.0), normal, has_normal), view_dir, false);
                let gi_strength = ddgi.header.bounce_params.z;
                let amb_lin = mix(decode_22(area_ambient) * gi_strength, char_ddgi.rgb, char_ddgi.w);
                area_ambient = encode_22(min(amb_lin, vec3<f32>(1.0)));
            }
}
            if enhanced && dark_room_light() > 0.001 {
                let ao_lin = mix(vec3<f32>(1.0), decode_22(room_kept), LIGHTMAP_OCCLUDED);
                let lifted = apply_dark_room_lift(decode_22(area_ambient), normal, has_normal, ao_lin);
                area_ambient = encode_22(min(lifted, vec3<f32>(1.0)));
            }
            ambient_sum = ambient_sum + ambient_colour * area_ambient * room_kept;
        }
        let fight_normal = select(vec3<f32>(0.0, 1.0, 0.0), shade_normal, has_normal);
        // The normal a shadow ray starts off along: geometric normal on a mesh with
        // normals, none on a mesh without normals.
        let surface_normal = select(vec3<f32>(0.0), geom_normal, has_normal);
        let position = in.world_position.xyz;
        // The fight's lights are summed apart and added the way a room adds
        // them (below).
        var fight = vec3<f32>(0.0);
        // Under the baked trial a model that the probes light takes the
        // bake's light from them: the fitted lights, the sun and the sky.
        // The game's ambient-only lamps stand for that light, so they are
        // left out, and so are the fitted lights. In unk_m44ac a lamp with a
        // reach of 5000 metres lit every model alike, in sun and in shade,
        // and the fitted lights lit the corner's cylinders a second time.
        // The owner said on 21 November 2026: "plasteel cylinders a bit too
        // evenly illuminated by corner light".
        let probed_bake = baked_trial && from_probes;
        // A prop whose lightmap stands in for the room's light, as a room's
        // lightmap does (`project_props`: a Jedi Academy prop lit by its
        // level's light grid, or by the bake). It takes the light a room's
        // surface takes, and no more. The lamps of the list and the area's
        // sun are in that lightmap already, or are not in the room's, so
        // they are left out. Under a bake the fitted lights are in it too.
        // A fight's lights (a blade, a bolt) still light it. The owner saw
        // the rocks' faces toward a lamp lit twice under a bake (24 November
        // 2026).
        let stands_in = (params.flags & HAS_LIGHTMAP) != 0u && (params.flags & ROOM_LIGHTMAP) != 0u
            && (params.flags & ROOM) == 0u;
        // Whether a light reaches a mesh is judged once for the whole mesh,
        // from its origin, so a creature is lit or not as one piece. The
        // light then fades out over the last tenth of its radius. (The
        // Endar Spire's storage box: the owner's screenshot reads (61, 71,
        // 98), this rule (56, 65, 89), a cut-off at the radius from each
        // fragment (143, 148, 171).)
        let origin = get_world_from_local(in.instance_index)[3].xyz;
        // The characters whose shadows fall here, leaving out the mesh's
        // own character.
@if(!TRANSPARENT_SURFACE) {
@if(SHADOWED_SURFACE) {
        if (params.flags & SHADOWED) != 0u {
            var near_owner = owner;
            if near_owner == NO_OWNER {
                near_owner = untagged_owner(origin);
            }
            near = near_casters(position, select(vec3<f32>(0.0), normal, has_normal), VIS_ROOMS, near_owner);
        }
}
}
        // A room's mesh without a lightmap is lit here too, and takes a
        // fight's lights the way the rest of its room does (below).
        let room = (params.flags & ROOM) != 0u;
        if !room {
            let res = combat_lights_fused(
                position,
                fight_normal,
                geom_normal,
                shade_normal,
                has_normal,
                view_dir,
                pbr_on,
                pbr.roughness,
                pbr.f0,
                legacy_fight_shiny,
                want_fight_spec,
                VIS_ROOMS,
                false,
                is_static && !enhanced_room_foliage,
                near,
                in.position.xy,
            );
            fight = res.lit;
            fused_fight_spec = res.spec;
        }
@if(TILED_LIGHTS) {
        let skip_non_combat = hybrid_probe
            || (vertex_lit && (params.flags & VERTEX_LIGHT_ALONE) != 0u)
            || (probed_bake && probe_list.lamps_off != 0u);
        if !skip_non_combat {
            var nmask = lights.light_masks.y;
            if is_static && !enhanced_room_foliage {
                nmask = nmask & lights.light_masks.z;
            }
            if probed_bake {
                nmask = nmask & lights.light_masks.w;
            }
            while nmask != 0u {
                let i = countTrailingZeros(nmask);
                nmask = nmask & (nmask - 1u);
                let light = light_at(i);
                let at = light.position_radius.xyz;
                let radius = light.position_radius.w;
                let to_origin = at - origin;
                let origin_d2 = dot(to_origin, to_origin);
                if origin_d2 >= radius * radius {
                    continue;
                }
                let reach = 1.0 - smoothstep(0.9 * radius, radius, sqrt(origin_d2));
                if reach <= 0.0 {
                    continue;
                }
                let to_light = at - position;
                let distance = length(to_light);
                let direction = to_light / max(1e-4, distance);
                let facing = select(max(0.0, dot(normal, direction)), 1.0, even);
                let falloff = (radius * radius) / ((radius + distance) * (radius + distance));
                let strength = lamp_strength(reach * light.color_multiplier.w * falloff, room) * light.color_multiplier.rgb;
                if light.kind.x != 0u {
                    ambient_sum = ambient_sum + strength * ambient_colour;
                } else {
                    var kept = 1.0;
@if(!TRANSPARENT_SURFACE) {
                    if facing > 0.0 {
                        kept = light_visibility(i, light, position, surface_normal, near);
                    }
}
                    diffuse_sum = diffuse_sum + ((strength * facing) * kept) * params.diffuse.rgb;
                }
            }
        }
} @else {
        for (var i = 0u; i < light_count(); i++) {
            let light = light_at(i);
            if light.kind.z == LIGHT_COMBAT {
                continue;
            }
            // A static mesh takes only the lights meant for everything,
            // except un-lightmapped outdoor room foliage under Enhanced lighting.
            if is_static && !enhanced_room_foliage && light.kind.y != LIGHT_DYNAMIC_TYPE_ALL {
                continue;
            }
            if hybrid_probe {
                continue;
            }
            if (probed_bake && light.kind.x != 0u) || stands_in {
                continue;
            }
            if vertex_lit && (params.flags & VERTEX_LIGHT_ALONE) != 0u {
                continue;
            }
            if probed_bake && probe_list.lamps_off != 0u {
                continue;
            }
            let at = light.position_radius.xyz;
            let radius = light.position_radius.w;
            let to_light = at - position;
            let distance = length(to_light);
            let reach = 1.0 - smoothstep(0.9 * radius, radius, length(at - origin));
            if reach <= 0.0 {
                continue;
            }
            // The fragment's own distance sets only the falloff and the
            // direction: there is no cut-off but the reach above.
            let direction = to_light / max(1e-4, distance);
            let facing = select(max(0.0, dot(normal, direction)), 1.0, even);
            let falloff = (radius * radius) / ((radius + distance) * (radius + distance));
            let strength = lamp_strength(reach * light.color_multiplier.w * falloff, room) * light.color_multiplier.rgb;
            if light.kind.x != 0u {
                // A light that only brightens the ambient: no direction.
                ambient_sum = ambient_sum + strength * ambient_colour;
            } else {
                // Another character's shadow keeps this light off the side
                // that faces it.
                var kept = 1.0;
@if(!TRANSPARENT_SURFACE) {
                if facing > 0.0 {
                    kept = light_visibility(i, light, position, surface_normal, near);
                }
}
                diffuse_sum = diffuse_sum + ((strength * facing) * kept) * params.diffuse.rgb;
            }
        }
}
@if(FITTED_LIGHTS) {
        // The area's light fittings light it as they light the rooms (only under fitted-light trials).
        if trial && !probed_bake && !(stands_in && baked_trial) {
            var char_gain = 1.0;
            if (lights.enhanced & RT_DIRECT_BIT) != 0u {
                let char_room = select(
                    mesh_room(in.instance_index),
                    min(u32(probe_hybrid_meta(owner).w + 0.5), VIS_ROOMS),
                    (params.flags & PROBED) != 0u,
                );
                char_gain = fitted_room_scale(char_room);
            }
            let fitted_res = fitted_lights(position, fight_normal, fight_normal, surface_normal, has_normal, VIS_ROOMS, no_casters(), 1.0, 1.0, COMBAT_WRAP, false, pbr_on && has_normal, true, view_dir, pbr.roughness, pbr.f0);
            fight = fight + fitted_res.lit * (params.diffuse.rgb * char_gain);
            if pbr_on {
                pbr_spec = pbr_spec + fitted_res.spec * char_gain;
            }
        }
}
        if hybrid_probe {
            // Phase 3 Hybrid Character Lighting: linear indirect 3D probes +
            // live direct fitted lights & twin suns with zero wraparound.
            let hybrid_meta = probe_hybrid_meta(owner);
            let direct_scale = hybrid_meta.x;
            let sun1_vis = hybrid_meta.y;
            let sun2_vis = hybrid_meta.z;
            let model_room = min(u32(hybrid_meta.w + 0.5), VIS_ROOMS);
            var direct_lin = vec3<f32>(0.0);
            var incident_direct = vec3<f32>(0.0);
@if(FITTED_LIGHTS) {
            let s_lit = select(1.0, 0.0, probe_list.sun_way.w > 0.5 && probe_list.sun_curve.w < 0.5);
            let fitted_res = fitted_lights(
                position,
                fight_normal,
                fight_normal,
                surface_normal,
                has_normal,
                model_room,
                near,
                s_lit,
                s_lit,
                0.0,
                true,
                pbr_on && has_normal,
                true,
                view_dir,
                pbr.roughness,
                pbr.f0,
            );
            let fitted_direct = fitted_res.lit * direct_scale;
            if pbr_on {
                pbr_spec = pbr_spec + fitted_res.spec * direct_scale;
            }
            var sun_direct = vec3<f32>(0.0);
            if probe_list.sun_way.w > 0.5 && sun1_vis > 0.0 {
                let s1_face = select(1.0, max(0.0, dot(normal, probe_list.sun_way.xyz)), has_normal);
                var s1_shadow = 1.0;
                if near.count != 0u && s1_face > 0.0 {
                    s1_shadow = fitted_visibility(position, surface_normal, probe_list.sun_way.xyz, 20.0, SUN_RAY_SOURCE, characters_only(near), false);
                }
                sun_direct = sun_direct + probe_list.sun_colour.rgb * (s1_face * sun1_vis * s1_shadow);
                if pbr_on && has_normal {
                    pbr_spec = pbr_spec + probe_list.sun_colour.rgb * ggx_spec(shade_normal, view_dir, probe_list.sun_way.xyz, pbr.roughness, pbr.f0) * (sun1_vis * s1_shadow);
                }
            }
            if probe_list.sun2_way.w > 0.5 && sun2_vis > 0.0 {
                let s2_face = select(1.0, max(0.0, dot(normal, probe_list.sun2_way.xyz)), has_normal);
                var s2_shadow = 1.0;
                if near.count != 0u && s2_face > 0.0 {
                    s2_shadow = fitted_visibility(position, surface_normal, probe_list.sun2_way.xyz, 20.0, SUN_RAY_SOURCE, characters_only(near), false);
                }
                sun_direct = sun_direct + probe_list.sun2_colour.rgb * (s2_face * sun2_vis * s2_shadow);
                if pbr_on && has_normal {
                    pbr_spec = pbr_spec + probe_list.sun2_colour.rgb * ggx_spec(shade_normal, view_dir, probe_list.sun2_way.xyz, pbr.roughness, pbr.f0) * (sun2_vis * s2_shadow);
                }
            }
            incident_direct = fitted_direct + sun_direct;
            direct_lin = incident_direct * params.diffuse.rgb;
}
            let local_luma = dot(indirect_raw * hybrid_ao + incident_direct, LUMA);
            let hybrid_dull = min(1.0, pow(max(local_luma, 0.0), 1.0 / 2.2) * 1.25);
            let hybrid_self = self_lit * mix(hybrid_dull, 1.0, smoothstep(0.6, 0.9, max3(texel.rgb)));
            let hybrid_lin = decode_22(hybrid_self) + indirect_lin + direct_lin;
            lighting = encode_22(min(hybrid_lin, vec3<f32>(1.0)));
            hybrid_over = max(hybrid_lin - vec3<f32>(1.0), vec3<f32>(0.0));
            if probe_list.mode >= TERM_WHOLE {
                has_term_fitted = true;
                term_glow = hybrid_self;
                term_above = encode_22(min(indirect_lin, vec3<f32>(1.0)));
                term_fitted = encode_22(min(direct_lin, vec3<f32>(1.0)));
            }
        } else {
            // The diffuse sum never goes below black; the total stops at full.
            lighting = min(vec3<f32>(1.0), ambient_sum + max(vec3<f32>(0.0), diffuse_sum));
            if trial {
                // Under the trial a placeable, a door or a creature keeps half of
                // the light that the area's ambient and lamps give it, as a
                // room keeps half of its baked light. A lightmapped surface keeps
                // its own glow, and its baked light is halved already. Any other
                // surface keeps half of its own glow where its texture is dull
                // (`dull_glow`).
                var own = self_lit;
                var kept = dull_glow;
                if (params.flags & HAS_LIGHTMAP) != 0u {
                    own = self_lit + baked;
                    kept = own;
                }
                let lamps = min(vec3<f32>(1.0), ambient_sum + max(vec3<f32>(0.0), diffuse_sum - own));
                lighting = min(vec3<f32>(1.0), kept + lamps * dimmed);
                if baked_trial && from_probes {
                    // Under the baked trial the probes hold the baked lightmaps'
                    // light, the sun's and the sky's with it, so a character
                    // keeps all of it. Only the lamps' light is halved. The
                    // owner walked the Dantooine enclave's bake on 18 November
                    // 2026 and said: "all npcs are very dark".
                    lighting = min(vec3<f32>(1.0), kept + ambient_sum * BAKED_GAIN_PROBES
                        + max(vec3<f32>(0.0), diffuse_sum - own) * dimmed);
                    if probe_list.mode >= TERM_WHOLE {
                        let towards = select(vec3<f32>(0.0), normal, has_normal);
                        let scale = ambient_colour * room_kept * BAKED_GAIN_PROBES;
                        let probed = probe_light(owner, towards).rgb;
                        let above = probe_light_above(owner, towards);
                        term_glow = kept;
                        term_above = above * scale;
                        term_sides = (probed - above) * scale;
                        if vertex_lit {
                            // The baked light counts as the probes' light, all
                            // of it on the sides.
                            term_above = vec3<f32>(0.0);
                            term_sides = ambient_sum * BAKED_GAIN_PROBES;
                        }
                        term_lamps = max(vec3<f32>(0.0), diffuse_sum - own) * dimmed;
                        term_floor = params.world_ambient.rgb * (PROBE_FLOOR / BAKED_GAIN_PROBES) * scale;
                    }
                } else if baked_trial && (params.flags & PROBED) != 0u {
                    // A model that no probe is near keeps all of the area's
                    // ambient and lamps, as it does today. The rooms show
                    // their bake whole, so nothing is left to match by halving
                    // it. A race track has no walkable floor and so no probe
                    // near its swoop bike. The owner said on 20 November 2026:
                    // "the swoop vehicle in the racing minigames is very dark".
                    lighting = min(vec3<f32>(1.0), kept + lamps);
                }
            }
        }
        if enhanced {
            fight_added = fight * FIGHT_GAIN_ENHANCED;
        } else {
            let headroom = 1.0 - dot(lighting, LUMA);
            lighting = add_fight_light(lighting, fight * FIGHT_GAIN * headroom);
        }
    }
}
@if(!TRANSPARENT_SURFACE) {
@if(SHADOWED_SURFACE) {
    if run_room_shadow {
        // A room's light is baked, so a shadow takes the blocked lights'
        // share of it. A mesh without normals (some rooms' walls) takes no
        // shadow. A fight's light is shadowed where it is added (below).
        let normal = select(vec3<f32>(0.0), geom_normal, raw_has_normal);
        near = near_casters(in.world_position.xyz, normal, mesh_room(in.instance_index), NO_OWNER);
        var shaded = lighting;
        if raw_has_normal {
            let room = mesh_room(in.instance_index);
            // Under the baked trial a room's lightmap holds, as its alpha,
            // the share of the area's suns that reaches the texel
            // (`detail_bake`'s `write_sets`).
            let sunlit = select(1.0, lightmap_texel.a, baked_room);
            shaded = room_shadow(in.world_position.xyz, geom_normal, room, lighting, near, sunlit, baked_room);
        }
        if shadows.debug == 2u {
            return vec4<f32>(shaded, 1.0);
        }
        // `KJK_SHADOW_DEBUG=3` and 4: the rooms show the tile atlas's
        // characters' layer or its placeables' over the screen, black where
        // a tile holds a caster.
        if shadows.debug == 3u || shadows.debug == 4u {
            let uv = in.position.xy / view.viewport.zw;
            let layer = i32(shadows.debug - 3u);
            return vec4<f32>(vec3<f32>(textureSampleCompareLevel(tile_atlas, tile_sampler, uv, layer, 0.9999)), 1.0);
        }
        if shadows.debug != 0u && !trial {
            return vec4<f32>(vec3<f32>(dot(shaded, LUMA) / max(dot(lighting, LUMA), 1e-4)), 1.0);
        }
        // The area's light fittings lose as much to these shadows as the
        // baked light does (below). With none of the baked light kept
        // (`KJK_SHADOW_DEBUG=9`, the level editor's Lamps only) there is no
        // share to take, and the fittings keep all of theirs.
        unshadowed = select(
            saturate(dot(shaded, LUMA) / max(dot(lighting, LUMA), 1e-4)),
            1.0,
            shadows.debug == 9u,
        );
        lighting = shaded;
    }
}
}
    // A fight's lights on a room's baked light: a bolt's pool on the floor,
    // a blade's glow on the walls, a deflection's flash.
    // They add as much as the baked light leaves room for: a pool shows in
    // a dark corridor, a lit hall only warms, never washes out to white.
@if(!TRANSPARENT_SURFACE) {
    if (params.flags & ROOM) != 0u {
        let room = mesh_room(in.instance_index);
        let has_normal = raw_has_normal;
        let combat_n = select(vec3<f32>(0.0, 0.0, 1.0), select(geom_normal, shade_normal, pbr_on), has_normal);
        let combat_res = combat_lights_fused(
            in.world_position.xyz,
            combat_n,
            geom_normal,
            shade_normal,
            has_normal,
            view_dir,
            pbr_on,
            pbr.roughness,
            pbr.f0,
            legacy_fight_shiny,
            want_fight_spec,
            room,
            true,
            false,
            near,
            in.position.xy,
        );
        var fight = combat_res.lit;
        fused_fight_spec = combat_res.spec;
        let fitted_normal = select(vec3<f32>(0.0, 0.0, 1.0), geom_normal, has_normal);
        let spec_normal = select(fitted_normal, shade_normal, pbr_on && has_normal);
        // A room's surface with a baked lightmap holds the fitted lights'
        // light already.
        // The fittings' own shadows of the characters and placeables near.
@if(FITTED_LIGHTS) {
        let surf_normal = select(vec3<f32>(0.0), fitted_normal, has_normal);
        if trial && !baked_room {
            let fitted_res = fitted_lights(in.world_position.xyz, spec_normal, spec_normal, surf_normal, has_normal, room, near, 1.0, 1.0, COMBAT_WRAP, false, pbr_on && has_normal, true, view_dir, pbr.roughness, pbr.f0);
            fight = fight + fitted_res.lit * unshadowed;
            if pbr_on && !is_room_emissive {
                pbr_spec = pbr_spec + fitted_res.spec * unshadowed;
            }
        } else if baked_room {
            let do_shadow = near.count != 0u;
            let base_baked_lin = decode_22(min(baked, vec3<f32>(1.0)) * unshadowed)
                + baked_linear_hdr * unshadowed;
            let want_spec = pbr_on && has_normal && !is_room_emissive
                && dot(base_baked_lin, LUMA) * 1.6 > 0.01;
            if do_shadow || want_spec {
                // The bake holds the fittings' light and static placeables' shadows,
                // so only dynamic character casters shadow the fitted lights here.
                let room_sunlit = select(0.0, lightmap_texel.a, do_shadow && probe_list.sun_way.w > 0.5 && probe_list.sun_curve.w < 0.5);
                var room_near = no_casters();
                if do_shadow {
                    room_near = characters_only(near);
                }
                let given = fitted_lights(in.world_position.xyz, fitted_normal, spec_normal, surf_normal, has_normal, room, room_near, room_sunlit, 0.0, COMBAT_WRAP, false, want_spec, false, view_dir, pbr.roughness, pbr.f0);
                if do_shadow {
                    // Where no fitting reaches, nothing is blocked.
                    let whole = dot(given.whole, LUMA);
                    if whole > 1e-4 {
                        let share = saturate(dot(given.lit, LUMA) / whole);
                        fitted_kept = mix(FITTED_BOUNCE, 1.0, share);
                    }
                    lighting = lighting * fitted_kept;
                }
                if want_spec {
                    let baked_ext_lin = decode_22(min(baked, vec3<f32>(1.0)) * (unshadowed * fitted_kept))
                        + baked_linear_hdr * (unshadowed * fitted_kept);
                    let room_spec_vis = clamp(dot(baked_ext_lin, LUMA) * 1.6, 0.0, 1.35);
                    if room_spec_vis > 0.01 {
                        pbr_spec = pbr_spec + given.spec * room_spec_vis;
                    }
                }
            }
        }
}
        if baked_room && pbr_on && has_normal {
            let sun_vis = lightmap_texel.a * unshadowed * fitted_kept;
            if sun_vis > 0.01 && probe_list.sun_way.w > 0.5 && probe_list.sun_curve.w < 0.5 {
                pbr_spec = pbr_spec + probe_list.sun_colour.rgb * ggx_spec(shade_normal, view_dir, probe_list.sun_way.xyz, pbr.roughness, pbr.f0) * sun_vis;
            }
            if sun_vis > 0.01 && probe_list.sun2_way.w > 0.5 && probe_list.sun_curve.w < 0.5 {
                pbr_spec = pbr_spec + probe_list.sun2_colour.rgb * ggx_spec(shade_normal, view_dir, probe_list.sun2_way.xyz, pbr.roughness, pbr.f0) * sun_vis;
            }
            if !is_room_emissive && (params.flags & HAS_DIR_LIGHTMAP) != 0u && dir_str > 0.01 {
                let dir_baked = (decode_22(baked) + baked_linear_hdr) * (dir_str * 0.35 * unshadowed * fitted_kept);
                pbr_spec = pbr_spec + ggx_spec(shade_normal, view_dir, dom_dir, max(pbr.roughness, 0.28), pbr.f0) * dir_baked;
            }
        }
        if enhanced {
            fight_added = fight * FIGHT_GAIN_ENHANCED;
            // The baked level above 1 is added as linear light, as the
            // live fitted lights add theirs. The level up to 1 is in
            // `lighting`, which stops at 1.
            if baked_room {
                // A glowing surface's own glow is not part of it: a lamp's
                // tube shows as bright as it does under the live lights.
                if linear_output {
                    if is_linear_lm {
                        if max3(baked_linear_hdr) > 0.0 {
                            let over_unshadowed = select(pow(max(unshadowed, 0.0), 2.2), 1.0, unshadowed >= 0.9999);
                            baked_over = baked_linear_hdr * (over_unshadowed * fitted_kept);
                        }
                    } else if max3(baked) > 1.0 {
                        let over_lin = decode_22(max(baked, vec3<f32>(1.0))) - vec3<f32>(1.0);
                        baked_over = over_lin * (unshadowed * fitted_kept);
                    }
                } else {
                    var over = vec3<f32>(0.0);
                    if is_linear_lm {
                        over = baked_linear_hdr * (unshadowed * fitted_kept);
                    } else if max3(baked) > 1.0 {
                        over = (decode(max(baked, vec3<f32>(1.0))) - vec3<f32>(1.0)) * (unshadowed * fitted_kept);
                    }
                    if max3(over) > 0.0 {
                        fight_added = encode(decode(fight_added) + over);
                    }
                }
            }
        } else {
            let headroom = 1.0 - dot(lighting, LUMA);
            lighting = add_fight_light(lighting, fight * FIGHT_GAIN * headroom);
        }
    }
}
@if(ENHANCED_LIGHTING) {
@if(TRANSPARENT_SURFACE) {
    // Transparent room surfaces skip the opaque combat loop above, so compute
    // their combat specular here before `near` goes out of scope.
    var pre_fight_spec = fused_fight_spec;
    if (params.flags & ROOM) != 0u && want_fight_spec && lights.combat_count != 0u {
        let room = mesh_room(in.instance_index);
        if pbr_on {
            pre_fight_spec = fight_highlights_pbr(in.world_position.xyz, shade_normal, geom_normal, view_dir, pbr.roughness, pbr.f0, room, near, in.position.xy);
        } else {
            pre_fight_spec = fight_highlights(in.world_position.xyz, in.world_normal, room, near, in.position.xy) * legacy_fight_shiny;
        }
    }
}
}
    // A lightning flash lights everything near it, rooms too, which the
    // light list leaves to their lightmaps (EXE-NOTES `LIGHTNING_LIGHT`).
    // Fixed function's light sum stops at full: the flash's light (colour
    // keys up to 1 × multiplier 100) shows a surface's own texture, not
    // white.
    // Without a flash nothing here runs: the look is as it was.
    if lights.flash_at.w > 0.0 {
        lighting = min(
            vec3<f32>(1.0),
            lighting + flash(in.world_position.xyz, lights.flash_at, lights.flash_colour.rgb)
        );
    }
    let diffuse_scale = select(1.0, (1.0 - pbr.metalness * 0.72) * pbr.cavity, pbr_on);
    var colour = lighting * base.rgb;
    var env_shine = vec3<f32>(0.0);
    var has_env_shine = false;
    if (params.flags & ENVMAP) != 0u {
        // Reflection mapping as KOTOR sets it up, done per fragment: the
        // direction from the eye to the point, mirrored about the surface
        // normal, picks the cube map's texel in the game's world (z up), not
        // the eye's: its executable turns the eye-space reflection by the
        // camera's orientation (a texture matrix). So a floor mirrors the
        // part of its cube map above the horizon, as high as the eye looks
        // down. The base texture's alpha masks the shine (one minus it
        // weighs the cube's colour, added to the lit texel): an opaque
        // texel has none.
        let incident = safe_normalize(in.world_position.xyz - view.world_position, vec3<f32>(0.0, 0.0, -1.0));
        let reflect_n = select(geom_normal, shade_normal, pbr_on && raw_has_normal);
        let mirrored = reflect(incident, reflect_n);
        // Bevy's world (y up) back to the game's (z up).
        let lookup = vec3<f32>(mirrored.x, -mirrored.z, mirrored.y);
        var shine = textureSample(envmap_texture, envmap_sampler, lookup).rgb;
        if (params.flags & SPHERE_ENVMAP) != 0u {
            // A flat env map, sphere-mapped as fixed function does it: the
            // eye-space reflection r picks (r.x, r.y) / m + 1/2, m being
            // 2 |r + (0, 0, 1)|.
            let eye = mat3x3<f32>(
                view.view_from_world[0].xyz,
                view.view_from_world[1].xyz,
                view.view_from_world[2].xyz
            );
            let r = eye * mirrored;
            let m = 2.0 * length(r + vec3<f32>(0.0, 0.0, 1.0));
            let at = r.xy / max(m, 1e-4) + vec2<f32>(0.5);
            shine = textureSample(sphere_texture, sphere_sampler, at).rgb;
        }
        env_shine = shine;
        has_env_shine = true;
        if !pbr_on {
            colour = min(colour + shine * (1.0 - texel.a), vec3<f32>(1.0));
        }
    }
@if(WATER_SURFACE) {
    let water = (params.flags & WATER) != 0u;
    let opaque_water = (params.flags & OPAQUE_WATER) != 0u && enhanced && (lights.enhanced & MODERN_WATER_BIT) != 0u;
    let modern_water = (water && enhanced && (lights.enhanced & MODERN_WATER_BIT) != 0u) || opaque_water;
    var water_alpha = 1.0;
    var water_foam = 0.0;
    if water || opaque_water {
        if modern_water {
            let lit_base = select(base.rgb, lighting * base.rgb, opaque_water && (params.flags & HAS_LIGHTMAP) != 0u);
            let w_res = water_modern(in, uv, dp1, dp2, duv1, duv2, linear_output, lit_base, opaque_water);
            colour = w_res.rgb;
            water_alpha = w_res.alpha;
            water_foam = w_res.foam;
        } else {
            let shine = water_shine(in, uv);
            colour = shine.rgb;
            water_alpha = shine.a;
        }
    }
} @else {
    let water = false;
    let opaque_water = false;
    let modern_water = false;
    let water_alpha = 1.0;
    let water_foam = 0.0;
}
    var contact_vis = 1.0;
@if(ENHANCED_LIGHTING) {
@if(SHADOWED_SURFACE) {
    if enhanced && (lights.enhanced & CONTACT_SHADOWS_BIT) != 0u && !water && !opaque_water
        && probe_list.mode == 0u
        && (params.flags & SHADOWED) != 0u && (params.flags & ON_TOP) == 0u
        && raw_has_normal && !is_room_emissive
    {
@if(SS_OPT) {
        let cs_cam_vec = view.world_position - in.world_position.xyz;
        let tex_glow_keep = 1.0 - smoothstep(0.05, 0.5, max3(self_lit));
        if dot(cs_cam_vec, cs_cam_vec) < 484.0 && tex_glow_keep > 0.01 {
            var cs_dir = vec3<f32>(0.0, 1.0, 0.0);
            var cs_weight = 0.0;
            let is_room = (params.flags & ROOM) != 0u;
            var room_cs_dir = vec3<f32>(0.0, 1.0, 0.0);
            var room_cs_weight = 0.0;
            if baked_room && (params.flags & HAS_DIR_LIGHTMAP) != 0u && dir_str > 0.12 {
                room_cs_dir = dom_dir;
                room_cs_weight = clamp(dir_str * 0.85, 0.32, 0.80);
            } else if is_room {
                room_cs_weight = 0.38;
            }
            let has_baked_sun = probe_list.sun_way.w > 0.5 && (!baked_room || probe_list.sun_curve.w < 0.5);
            if has_baked_sun {
                let sun_t = select(1.0, smoothstep(0.02, 0.28, lightmap_texel.a), baked_room);
                cs_dir = safe_normalize(mix(room_cs_dir, probe_list.sun_way.xyz, sun_t), probe_list.sun_way.xyz);
                cs_weight = mix(room_cs_weight, 0.85, sun_t);
            } else if room_cs_weight > 0.0 {
                cs_dir = room_cs_dir;
                cs_weight = room_cs_weight;
            } else if (params.flags & PROBED) != 0u && !is_room {
                let rl = probe_list.room_lights[min(mesh_owner(in.instance_index), PROBE_SLOTS - 1u)];
                if rl.w > 0.0 && dot(rl.xyz, rl.xyz) > 1e-4 {
                    cs_dir = normalize(rl.xyz);
                    cs_weight = 0.65;
                } else {
                    cs_weight = 0.45;
                }
            }
            let eff_weight = cs_weight * tex_glow_keep;
            if eff_weight > 0.01 && dot(geom_normal, cs_dir) > 0.05 {
                let raw_cs = screen_contact_shadow(in.world_position.xyz, geom_normal, cs_dir, in.position.xy);
                contact_vis = mix(1.0, raw_cs, eff_weight);
            }
        }
} @else {
        var cs_dir = vec3<f32>(0.0, 1.0, 0.0);
        var cs_weight = 0.0;
        let is_room = (params.flags & ROOM) != 0u;
        var room_cs_dir = vec3<f32>(0.0, 1.0, 0.0);
        var room_cs_weight = 0.0;
        if baked_room && (params.flags & HAS_DIR_LIGHTMAP) != 0u && dir_str > 0.12 {
            room_cs_dir = dom_dir;
            room_cs_weight = clamp(dir_str * 0.85, 0.32, 0.80);
        } else if is_room {
            room_cs_weight = 0.38;
        }
        let has_baked_sun = probe_list.sun_way.w > 0.5 && (!baked_room || probe_list.sun_curve.w < 0.5);
        if has_baked_sun {
            let sun_t = select(1.0, smoothstep(0.02, 0.28, lightmap_texel.a), baked_room);
            cs_dir = safe_normalize(mix(room_cs_dir, probe_list.sun_way.xyz, sun_t), probe_list.sun_way.xyz);
            cs_weight = mix(room_cs_weight, 0.85, sun_t);
        } else if room_cs_weight > 0.0 {
            cs_dir = room_cs_dir;
            cs_weight = room_cs_weight;
        } else {
@if(!ROOM_SURFACE) {
            if (params.flags & PROBED) != 0u && !is_room {
                let rl = probe_list.room_lights[min(mesh_owner(in.instance_index), PROBE_SLOTS - 1u)];
                if rl.w > 0.0 && dot(rl.xyz, rl.xyz) > 1e-4 {
                    cs_dir = normalize(rl.xyz);
                    cs_weight = 0.65;
                } else {
                    cs_weight = 0.45;
                }
            }
}
        }
        if cs_weight > 0.01 {
            let raw_cs = screen_contact_shadow(in.world_position.xyz, geom_normal, cs_dir, in.position.xy);
            let tex_glow_keep = 1.0 - smoothstep(0.05, 0.5, max3(self_lit));
            contact_vis = mix(1.0, raw_cs, cs_weight * tex_glow_keep);
        }
}
    }
}
@if(HAS_HEIGHT_MAP) {
    // Ultra's ray-traced direct light draws this surface (`rt_direct_sample`).
    var rt_direct_on = false;
@if(RAY_QUERIES) {
    rt_direct_on = enhanced && !water && !opaque_water && linear_output
        && (lights.enhanced & RT_DIRECT_BIT) != 0u
        && (rt_direct.header.dims_flags.z & 1u) != 0u
        && !is_room_emissive
        && (params.flags & ON_TOP) == 0u
        && (params.flags & ROOM) != 0u
        && (params.flags & PROBED) == 0u;
}
    // The height map's raised parts shade the baked light from its main
    // direction: the sun where it reaches, else the directional lightmap's.
    // Under ray-traced direct light, they shade that light's own main
    // direction instead, further down.
    var parallax_vis = 1.0;
    // The height map's own occlusion: its recesses and corners see less of
    // the light around them (`parallax_occlusion`), and less of what they
    // mirror.
    var height_occ = 1.0;
    var height_spec_occ = 1.0;
@if(HAS_HEIGHT_MAP) {
    if enhanced && raw_has_normal && !water && parallax_hit.w > 0.001 {
        let occlusion = parallax_occlusion();
        height_occ = occlusion.x;
        height_spec_occ = mix(1.0, occlusion.y, maps.height_light.w);
        if parallax_can_shadow() && !rt_direct_on {
            var light_dir = dom_dir;
            var light_weight = select(0.0, clamp(dir_str * 1.2, 0.0, 1.0), dir_str > 0.12);
            // The lamps near cast the height map's shadows each from where it
            // hangs. Where they reach, they stand for the baked light's main
            // direction. What they light comes back from the walls around in
            // part (FITTED_BOUNCE), and that part is not shadowed.
            if maps.height_light.y > 0.001 {
                let lamps = parallax_lamp_share(in.world_position.xyz, geom_normal, mesh_room(in.instance_index));
                if lamps.y > 0.5 {
                    light_weight = 0.0;
                    parallax_vis = mix(FITTED_BOUNCE, 1.0, lamps.x);
                }
            }
            if probe_list.sun_way.w > 0.5 {
                let sun_t = select(1.0, smoothstep(0.02, 0.28, lightmap_texel.a), (params.flags & HAS_LIGHTMAP) != 0u);
                light_dir = safe_normalize(mix(light_dir, probe_list.sun_way.xyz, sun_t), probe_list.sun_way.xyz);
                light_weight = mix(light_weight, 1.0, sun_t);
            }
            if light_weight > 0.01 {
                parallax_vis = parallax_vis * mix(1.0, parallax_shadow(light_dir), light_weight);
            }
        }
    }
}
}
    if enhanced && !water && !opaque_water {
        // The colour so far is the games' own, worked out on stored values
        // and stopped at 1. A fight's lights are added to it as linear
        // light, and the sum may pass 1. Their sum is read as a stored
        // level of light. So on a dark surface a pool looks as it does
        // under Classic lighting, and on a lit one it adds as one more
        // light would. A fragment that no fight's light reaches keeps its
        // stored colour bit for bit.
        var extra = vec3<f32>(0.0);
@if(HAS_HEIGHT_MAP) {
        let surface_vis = contact_vis * parallax_vis * height_occ;
        let hdr_over = (baked_over + hybrid_over) * surface_vis;
        pbr_spec = pbr_spec * (contact_vis * parallax_vis * height_spec_occ);
} @else {
        let surface_vis = contact_vis;
        let hdr_over = (baked_over + hybrid_over) * contact_vis;
        pbr_spec = pbr_spec * contact_vis;
}
        if surface_vis < 0.999 {
            let keep_glow = min(self_lit, colour);
            let cs_gamma = pow(max(surface_vis, 1e-4), 1.0 / 2.2);
            colour = keep_glow + (colour - keep_glow) * mix(1.0, cs_gamma, 0.78);
        }
        let combat_diffuse = select(1.0, (1.0 - pbr.metalness * 0.35) * pbr.cavity, pbr_on);
        if linear_output {
            if max3(fight_added) > 0.0 || max3(hdr_over) > 0.0 {
                extra = decode_22(base.rgb) * (combat_diffuse * decode_22(fight_added) + diffuse_scale * hdr_over);
            }
        } else if max3(fight_added) > 0.0 || max3(hybrid_over) > 0.0 {
            extra = decode(base.rgb) * (combat_diffuse * decode(fight_added) + diffuse_scale * hybrid_over);
        }
        if pbr_on && has_env_shine {
            let ndotv = max(dot(shade_normal, view_dir), 0.0);
            let oma = max(1.0 - ndotv, 0.0);
            let oma2 = oma * oma;
            let f_ibl = pbr.f0 + (max(vec3<f32>(1.0 - pbr.roughness), pbr.f0) - pbr.f0) * (oma2 * oma2 * oma);
            var ext_luma = 0.0;
            if baked_room {
                ext_luma = dot(decode_22(min(baked, vec3<f32>(1.0)) * (unshadowed * fitted_kept)) + baked_over, LUMA);
            } else {
                ext_luma = dot(decode_22(lighting) + hdr_over, LUMA);
            }
            let local_luma = ext_luma;
            let env_vis = clamp(local_luma * 1.15 + 0.015, 0.015, 1.15);
            let ibl_mask = select(pbr.shiny, max(pbr.shiny, pbr.metalness), (params.flags & HAS_PBR_RM) != 0u);
@if(HAS_HEIGHT_MAP) {
            extra = extra + decode_22(env_shine) * f_ibl * (env_vis * ibl_mask * 0.65 * height_spec_occ);
} @else {
            extra = extra + decode_22(env_shine) * f_ibl * (env_vis * ibl_mask * 0.65);
}
        }
        // A shiny surface also mirrors the light itself. The texture's
        // alpha masks that as it masks the env map.
        let lit = (params.flags & ROOM) != 0u || (params.flags & UNLIT) == 0u;
        var rt_handled = false;
@if(RAY_QUERIES) {
        if lit && linear_output && (lights.enhanced & RT_GI_BIT) != 0u && (ddgi.header.near_origin_flags.w & 8) != 0 {
            let dbg_gi = ddgi_sample(in.world_position.xyz, shade_normal, view_dir, false);
            return vec4<f32>(sanitize_hdr(dbg_gi.rgb * dbg_gi.w), 1.0);
        }
        if lit && linear_output && (lights.enhanced & RT_GI_BIT) != 0u && (ddgi.header.near_origin_flags.w & 16) != 0 {
            let dbg_dyn = ddgi_sample(in.world_position.xyz, shade_normal, view_dir, true);
            return vec4<f32>(sanitize_hdr(dbg_dyn.rgb * dbg_dyn.w), 1.0);
        }
@if(!HAS_HEIGHT_MAP) {
        let rt_direct_on = lit && linear_output
            && (lights.enhanced & RT_DIRECT_BIT) != 0u
            && (rt_direct.header.dims_flags.z & 1u) != 0u
            && !is_room_emissive
            && (params.flags & ON_TOP) == 0u
            && (params.flags & ROOM) != 0u
            && (params.flags & PROBED) == 0u;
}
        if rt_direct_on {
            rt_handled = true;
            let room = mesh_room(in.instance_index);
            var room_gain = 1.0;
@if(FITTED_LIGHTS) {
            room_gain = fitted_room_scale(room);
}
            let rt_di = rt_direct_sample(in.position.xy, view_distance(in.position.z), geom_normal, raw_has_normal);
            var rt_fitted = rt_di.irrad * room_gain;
            var rt_dom = rt_di.dom_packed * room_gain;
            var rt_sun1_vis = rt_di.sun1_vis;
            var rt_sun2_vis = rt_di.sun2_vis;
            var c1_vis = 1.0;
            var c2_vis = 1.0;
            if rt_di.weight < 0.05 {
                rt_fitted = vec3<f32>(0.0);
                rt_dom = vec3<f32>(0.0);
@if(FITTED_LIGHTS) {
                let fb_res = fitted_lights(in.world_position.xyz, geom_normal, geom_normal, geom_normal, raw_has_normal, room, near, 1.0, 1.0, 0.0, true, false, true, view_dir, pbr.roughness, pbr.f0);
                rt_fitted = fb_res.lit * room_gain;
}
                rt_sun1_vis = 1.0;
                rt_sun2_vis = 1.0;
            }
            var rt_sun_irrad = vec3<f32>(0.0);
            if probe_list.sun_way.w > 0.5 && raw_has_normal {
                let s1_face = max(0.0, dot(geom_normal, probe_list.sun_way.xyz));
                if s1_face > 0.0 && rt_sun1_vis > 0.01 {
@if(FITTED_LIGHTS) {
                    if near.count != 0u {
                        c1_vis = fitted_visibility(in.world_position.xyz, geom_normal, probe_list.sun_way.xyz, 20.0, SUN_RAY_SOURCE, characters_only(near), false);
                    }
}
                    rt_sun1_vis = rt_sun1_vis * c1_vis;
                    let s1_col = probe_list.sun_colour.rgb * (s1_face * rt_sun1_vis);
                    rt_sun_irrad = rt_sun_irrad + s1_col;
                    rt_dom = rt_dom + probe_list.sun_way.xyz * dot(s1_col, LUMA);
                } else {
                    rt_sun1_vis = 0.0;
                }
            }
            if probe_list.sun2_way.w > 0.5 && raw_has_normal {
                let s2_face = max(0.0, dot(geom_normal, probe_list.sun2_way.xyz));
                if s2_face > 0.0 && rt_sun2_vis > 0.01 {
@if(FITTED_LIGHTS) {
                    if near.count != 0u {
                        c2_vis = fitted_visibility(in.world_position.xyz, geom_normal, probe_list.sun2_way.xyz, 20.0, SUN_RAY_SOURCE, characters_only(near), false);
                    }
}
                    rt_sun2_vis = rt_sun2_vis * c2_vis;
                    let s2_col = probe_list.sun2_colour.rgb * (s2_face * rt_sun2_vis);
                    rt_sun_irrad = rt_sun_irrad + s2_col;
                    rt_dom = rt_dom + probe_list.sun2_way.xyz * dot(s2_col, LUMA);
                } else {
                    rt_sun2_vis = 0.0;
                }
            }
            let rt_irrad = rt_fitted + rt_sun_irrad;
            let rt_dbg = (rt_direct.header.dims_flags.z >> 2u) & 7u;
            if rt_dbg == 1u {
                return vec4<f32>(sanitize_hdr(rt_irrad), 1.0);
            }
            var rt_dir_mod = 1.0;
@if(HAS_HEIGHT_MAP) {
            var rt_vis = contact_vis;
} @else {
            let rt_vis = contact_vis;
}
            let rt_dom_len = length(rt_dom);
            if pbr_on && raw_has_normal && rt_dom_len > 0.01 {
                let d_dir = rt_dom / rt_dom_len;
                let g_ndotl = max(dot(geom_normal, d_dir), 0.15);
                let s_ndotl = max(dot(shade_normal, d_dir), 0.0);
                rt_dir_mod = clamp(s_ndotl / g_ndotl, 0.35, 1.85);
@if(HAS_HEIGHT_MAP) {
                rt_vis = rt_vis * parallax_shadow(d_dir);
}
            }
            let rt_gi_on = (lights.enhanced & RT_GI_BIT) != 0u && (ddgi.header.near_origin_flags.w & 1) != 0;
            var ddgi_res = vec4<f32>(0.0);
            if rt_gi_on {
                ddgi_res = ddgi_sample(in.world_position.xyz, shade_normal, view_dir, false);
            }
            let gi_cov = ddgi_res.w;
            let ao_full = decode_22(room_kept);
            let base_indirect = decode_22(lighting) * 0.48;
            var gi_lin: vec3<f32>;
            if rt_gi_on {
                let gi_strength = ddgi.header.bounce_params.z;
                let fallback_indirect = base_indirect * gi_strength;
                let ddgi_lit = ddgi_res.rgb * ao_full;
                gi_lin = mix(fallback_indirect, ddgi_lit, gi_cov);
            } else {
                gi_lin = base_indirect;
            }
            let base_lin = decode_22(base.rgb) * diffuse_scale;
            if rt_dbg == 2u {
                return vec4<f32>(sanitize_hdr(base_lin * (rt_irrad * rt_dir_mod * contact_vis)), 1.0);
            }
            if rt_dbg == 3u {
                return vec4<f32>(sanitize_hdr(base_lin * gi_lin), 1.0);
            }
            if rt_dbg == 4u {
                return vec4<f32>(sanitize_hdr(base_lin * decode_22(self_lit)), 1.0);
            }

            var rt_spec = vec3<f32>(0.0);
            if pbr_on && raw_has_normal {
                rt_spec = fused_fight_spec;
                if rt_dom_len > 0.01 {
                    let d_dir = rt_dom / rt_dom_len;
                    rt_spec = rt_spec + ggx_spec(shade_normal, view_dir, d_dir, pbr.roughness, pbr.f0) * (min(rt_dom_len, 4.0) * 0.45 * rt_vis);
                }
                if probe_list.sun_way.w > 0.5 && rt_sun1_vis > 0.01 {
                    rt_spec = rt_spec + probe_list.sun_colour.rgb * ggx_spec(shade_normal, view_dir, probe_list.sun_way.xyz, pbr.roughness, pbr.f0) * (rt_sun1_vis * rt_vis);
                }
                if probe_list.sun2_way.w > 0.5 && rt_sun2_vis > 0.01 {
                    rt_spec = rt_spec + probe_list.sun2_colour.rgb * ggx_spec(shade_normal, view_dir, probe_list.sun2_way.xyz, pbr.roughness, pbr.f0) * (rt_sun2_vis * rt_vis);
                }
            }
            var rt_ibl = vec3<f32>(0.0);
            if pbr_on && has_env_shine {
                let ndotv = max(dot(shade_normal, view_dir), 0.0);
                let f_ibl = pbr.f0 + (max(vec3<f32>(1.0 - pbr.roughness), pbr.f0) - pbr.f0) * pow(max(1.0 - ndotv, 0.0), 5.0);
                let local_luma = dot(rt_irrad + gi_lin, LUMA);
                let env_vis = clamp(local_luma * 1.15 + 0.015, 0.015, 1.15);
                let ibl_mask = select(pbr.shiny, max(pbr.shiny, pbr.metalness), (params.flags & HAS_PBR_RM) != 0u);
@if(HAS_HEIGHT_MAP) {
                rt_ibl = decode_22(env_shine) * f_ibl * (env_vis * ibl_mask * 0.65 * height_spec_occ);
} @else {
                rt_ibl = decode_22(env_shine) * f_ibl * (env_vis * ibl_mask * 0.65);
}
            }
@if(HAS_HEIGHT_MAP) {
            rt_spec = rt_spec * height_spec_occ;
            var rt_lit = (rt_irrad * rt_dir_mod * rt_vis + gi_lin) * height_occ;
} @else {
            var rt_lit = rt_irrad * rt_dir_mod * rt_vis + gi_lin;
}
            if dark_room_light() > 0.001 {
                let ao_lin = mix(vec3<f32>(1.0), decode_22(room_kept), LIGHTMAP_OCCLUDED);
                rt_lit = apply_dark_room_lift(rt_lit, geom_normal, raw_has_normal, ao_lin);
            }
            let rt_total_light = decode_22(self_lit) + rt_lit + decode_22(fight_added);
            colour = base_lin * rt_total_light + rt_spec * pbr_specular_scale() + rt_ibl;
        } else if lit && linear_output && (lights.enhanced & RT_GI_BIT) != 0u && (ddgi.header.near_origin_flags.w & 33) == 33 {
            let dyn_gi = ddgi_sample(in.world_position.xyz, shade_normal, view_dir, true);
            if max3(dyn_gi.rgb) > 1e-4 && dyn_gi.w > 1e-4 {
                extra = extra + decode_22(base.rgb) * diffuse_scale * dyn_gi.rgb * dyn_gi.w * decode_22(room_kept);
            }
        }
}
        if !rt_handled {
            if lit {
@if(TRANSPARENT_SURFACE) {
                let fight_spec = pre_fight_spec;
} @else {
                let fight_spec = fused_fight_spec;
}
                if pbr_on {
                    extra = extra + (fight_spec + pbr_spec) * pbr_specular_scale();
                } else {
                    extra = extra + fight_spec;
                }
            }
            if linear_output {
                colour = decode_22(colour) * diffuse_scale + extra;
            } else if max3(extra) > 0.0 || diffuse_scale < 0.999 {
                colour = encode(decode(colour) * diffuse_scale + extra);
            }
        }
    } else if linear_output && !modern_water {
        colour = decode_22(colour);
    }
@if(HAS_EMISSIVE_MAP) {
    colour = add_glow(colour, uv, linear_output, enhanced);
}
}
    var shore_foam = 0.0;
    var shore_edge_fade = 1.0;
@if(WATER_SURFACE) {
    let shore_water = (params.flags & SHORE_WATER) != 0u && enhanced && (lights.enhanced & MODERN_WATER_BIT) != 0u;
    if shore_water {
        let shore_active = smoothstep(0.01, 0.14, base.a);
        if shore_active > 0.001 {
            let sdf = sample_water_sdf(in.world_position.xz);
            let water_chroma = (base.b + base.g) * 0.5 - base.r;
            let sea_tex_blend = smoothstep(0.02, 0.16, water_chroma);
            let sea_col_enc = vec3<f32>(0.18, 0.41, 0.45) * clamp(dot(lighting, LUMA) * 1.15, 0.65, 1.05);
            let lit_shore = mix(sea_col_enc, lighting * base.rgb, sea_tex_blend);

            if !sdf.valid || abs(in.world_position.y - sdf.water_y) > 2.2 {
                let fallback_mask = sea_tex_blend * smoothstep(0.15, 0.65, base.a);
                if fallback_mask > 0.001 {
                    let shore_w = water_modern_core(in, uv, dp1, dp2, duv1, duv2, true, lit_shore, true, true, sdf, false, 0.0);
                    let out_f = select(encode_22(clamp(shore_w.rgb, vec3<f32>(0.0), vec3<f32>(1.0))), shore_w.rgb, linear_output);
                    colour = mix(colour, out_f, fallback_mask);
                }
            } else {
                // Feather smoothly into LUN_sea01 right at sea elevation so LUN_sand02's
                // submerged mesh boundary never shows a hard polygonal seam line.
                shore_edge_fade = smoothstep(0.01, 0.16, in.world_position.y - sdf.water_y);
                // Dry-sand early-out: above wet sand rim (`high_water_m - 0.35 = -2.35`), skip all wave/foam/caustics work.
                if sdf.shore_dist >= -2.45 {
                    let warp_m = shore_coast_warp_m(in.world_position.xz, globals.time);
                    let phase_0 = fract(warp_m * 0.135 + globals.time * 0.111);
                    let swash_up = smoothstep(0.04, 0.36, phase_0);
                    let swash_back = 1.0 - smoothstep(0.38, 0.94, phase_0);
                    let swash_prog = pow(max(swash_up * swash_back, 0.0), 0.80);
                    let high_water_m = -2.0;
                    let swash_reach_m = mix(0.65, high_water_m, swash_prog);

                    // Glossy wet sand rim left behind the receding swash wave.
                    let wet_zone = smoothstep(high_water_m - 0.35, high_water_m + 0.25, sdf.shore_dist);
                    let dry_progress = smoothstep(0.38, 0.96, phase_0);
                    let submerged_wet = smoothstep(swash_reach_m - 0.25, swash_reach_m + 0.10, sdf.shore_dist);
                    let wetness = max(wet_zone * mix(1.0, 0.30, dry_progress), submerged_wet) * shore_active;

                    let sand_lin = select(decode_22(colour), colour, linear_output);
                    let shore_amb = clamp(
                        dot(decode_22(params.world_ambient.rgb), LUMA) * 1.8 + select(0.24, 0.65, probe_list.sun_way.w > 0.5),
                        0.26,
                        1.15,
                    );
                    var wet_sand_lin = sand_lin * mix(1.0, 0.54, wetness);
                    let sand_n = normalize(mix(geom_normal, vec3<f32>(0.0, 1.0, 0.0), 0.55));
                    let ndotv_s = max(dot(sand_n, view_dir), 0.0);
                    let oma_s = 1.0 - ndotv_s;
                    let oma_s2 = oma_s * oma_s;
                    let wet_fresnel = (0.02 + 0.98 * (oma_s2 * oma_s2 * oma_s)) * wetness * 0.65;
                    let sand_mirr = reflect(-view_dir, sand_n);
                    let sky_t_s = pow(clamp(max(sand_mirr.y, 0.0), 0.0, 1.0), 0.55);
                    let wet_sky = mix(vec3<f32>(0.36, 0.52, 0.70), vec3<f32>(0.06, 0.18, 0.42), sky_t_s) * shore_amb;
                    wet_sand_lin = mix(wet_sand_lin, wet_sky, clamp(wet_fresnel, 0.0, 0.55));

                    var sand_sun_dir = normalize(vec3<f32>(-0.32, 0.52, 0.79));
                    var sand_sun_col = vec3<f32>(1.15, 1.12, 1.02) * shore_amb;
                    if probe_list.sun_way.w > 0.5 {
                        sand_sun_dir = probe_list.sun_way.xyz;
                        sand_sun_col = probe_list.sun_colour.rgb;
                    } else if lights.sun_pos_valid.w > 0.5 {
                        let to_l = lights.sun_pos_valid.xyz - in.world_position.xyz;
                        let ld = length(to_l);
                        if ld > 1.0 && to_l.y > 0.0 {
                            sand_sun_dir = to_l / ld;
                            sand_sun_col = lights.sun_color.rgb / 1.15;
                        }
                    }
                    let wet_glint = ggx_spec(sand_n, view_dir, sand_sun_dir, mix(0.32, 0.11, wetness), vec3<f32>(0.04));
                    wet_sand_lin = wet_sand_lin + sand_sun_col * (wet_glint * wetness * 0.85);

                    let swash_depth = max(sdf.shore_dist - swash_reach_m, 0.0);
                    let water_cover = smoothstep(swash_reach_m - 0.18, swash_reach_m + 0.24, sdf.shore_dist) * shore_active;
                    let lip_band = (1.0 - smoothstep(0.02, 0.34, swash_depth)) * smoothstep(-0.14, 0.02, sdf.shore_dist - swash_reach_m);

                    var shore_out_lin = wet_sand_lin;
                    var swash_lip_foam = 0.0;
                    if water_cover > 0.002 || lip_band > 0.002 {
                        let shore_w = water_modern_core(in, uv, dp1, dp2, duv1, duv2, true, lit_shore, true, true, sdf, true, warp_m);
                        let cam_dist_s = length(view.world_position - in.world_position.xyz);
                        if water_cover > 0.002 {
                            let beach_trans = exp(-swash_depth * vec3<f32>(1.15, 0.42, 0.20));
                            let caus_vis = smoothstep(0.02, 0.18, swash_depth) * exp(-swash_depth * 0.95);
                            var lit_wet_sand = wet_sand_lin;
                            if caus_vis > 0.005 && cam_dist_s < 48.0 {
                                let caus_s = water_caustics(in.world_position.xz, globals.time);
                                lit_wet_sand = lit_wet_sand + vec3<f32>(0.72, 0.96, 1.00) * (caus_s * caus_vis * 0.18 * shore_amb);
                            }
                            let shallow_water_col = mix(
                                lit_wet_sand * beach_trans + shore_w.rgb * (vec3<f32>(1.0) - beach_trans),
                                shore_w.rgb,
                                smoothstep(0.45, 0.95, swash_depth),
                            );
                            let water_col = mix(shallow_water_col, shore_w.rgb, sea_tex_blend);
                            shore_out_lin = mix(wet_sand_lin, water_col, water_cover);
                            shore_out_lin = mix(shore_out_lin, shore_w.rgb, sea_tex_blend * smoothstep(0.0, 0.15, water_cover));
                        }
                        if lip_band > 0.002 {
                            let cf_swash = sample_cellular_foam(in.world_position.xz, sdf.shore_dir, 0.80, globals.time, cam_dist_s);
                            swash_lip_foam = lip_band * smoothstep(0.18, 0.62, cf_swash.x * 0.68 + cf_swash.z * 0.45) * (0.55 + 0.45 * swash_up) * shore_active;
                            shore_out_lin = mix(shore_out_lin, shore_w.foam_col, swash_lip_foam);
                        }
                        shore_foam = max(shore_w.foam * water_cover, swash_lip_foam);
                    }
                    shore_edge_fade = shore_edge_fade * mix(1.0, max(water_cover, swash_lip_foam), sea_tex_blend);
                    colour = select(encode_22(clamp(shore_out_lin, vec3<f32>(0.0), vec3<f32>(1.0))), shore_out_lin, linear_output);
                } else {
                    // Pure-water shore overlays (e.g. Telos `TEL_sand02`) fade out inland over dry sand,
                    // while Lehon's `LUN_sand02` sand pixels (`sea_tex_blend == 0`) remain untouched.
                    shore_edge_fade = shore_edge_fade * (1.0 - sea_tex_blend);
                }
            }
        }
    }
}
@if(!ROOM_SURFACE) {
    // `KJK_PROBES=only`: the probe light alone, no lamps and no texture.
    if probe_only.w > 0.0 {
        return probe_only;
    }
}
    // `KJK_MODEL_LIGHT`: one part of the light alone, with no texture. A
    // room's surface and any mesh that is not a probed model show their
    // whole light.
@if(FITTED_LIGHTS) {
    let term = probe_list.mode;
} @else {
    let term = 0u;
}
    if term >= TERM_WHOLE && ((params.flags & UNLIT) == 0u || (params.flags & ROOM) != 0u) {
        let whole = encode(decode(lighting) + decode(fight_added) + baked_over + hybrid_over);
        var shown = whole;
@if(!ROOM_SURFACE) {
        let model = (params.flags & PROBED) != 0u && (params.flags & ROOM) == 0u;
        if model && term != TERM_WHOLE {
            shown = select(shown, term_above + term_sides, term == TERM_PROBES);
            shown = select(shown, term_above, term == TERM_ABOVE);
            shown = select(shown, term_sides, term == TERM_SIDES);
            shown = select(shown, term_lamps, term == TERM_LAMPS);
            shown = select(shown, select(fight_added, term_fitted, has_term_fitted), term == TERM_FITTED);
            shown = select(shown, term_glow, term == TERM_GLOW);
            shown = select(shown, term_floor, term == TERM_FLOOR);
            shown = select(shown, vec3<f32>(1.0, 0.0, 1.0), term == TERM_MASK);
        }
}
        return vec4<f32>(shown, 1.0);
    }
    // An env-mapped texture's alpha is the shine's mask, not coverage: a
    // see-through mesh takes only its own alpha (reone's OIT model does the
    // same), so Dantooine's crystals (alpha 0.9, DXT5 masks) stay solid.
    let coverage = select(
        select(base.a, tint.a, (params.flags & ENVMAP) != 0u) * water_alpha,
        water_alpha,
        modern_water,
    );
@if(WOUND_CAP) {
    if max3(wound_emissive) > 0.0 {
        if linear_output {
            colour = colour + wound_emissive * 6.5;
        } else if enhanced {
            colour = encode_22(decode_22(colour) + wound_emissive * 6.5);
        } else {
            colour = min(colour + encode_22(wound_emissive * 2.0), vec3<f32>(1.0));
        }
    }
}
@if(VERTEX_COLORS) {
    if in.color.g < -10.5 && (params.flags & ROOM) == 0u && raw_has_normal {
        let old=select(decode_22(max(vec3<f32>(0.),colour)),colour,linear_output);
        let result=lumen_portrait(in.world_position.xyz, geom_normal,
            safe_normalize(view.world_position-in.world_position.xyz,geom_normal),uv,base.rgb,in.color.rgb,old,lumen_lod,portrait_grad);
        colour=select(encode_22(result),result,linear_output);
    }
}
    if (lights.enhanced & HORIZON_BIT)!=0u && raw_has_normal &&
        (params.flags & (ROOM | OPAQUE_SURFACE))==OPAQUE_SURFACE {
        let to_eye=view.world_position-in.world_position.xyz;
        let prior=select(decode_22(max(vec3<f32>(0.),colour)),colour,linear_output);
        let city=horizon_actor(in.world_position.xyz,geom_normal,safe_normalize(to_eye,geom_normal),
            length(to_eye),max(base.rgb,vec3<f32>(0.)),prior);
        colour=select(encode_22(city),city,linear_output);
    }
    let finished = finish_surface(
        in,
        colour,
        select(coverage, 1.0, (params.flags & OPAQUE_ALPHA) != 0u) * shore_edge_fade,
        tint,
        linear_output,
        enhanced,
        water,
    );
    colour = finished.rgb;
    var alpha = finished.a;
@if(ALPHA_TO_COVERAGE) {
    if (params.flags & PUNCH_THROUGH) != 0u {
        alpha = a2c_sharpened;
    }
}
@if(ENHANCED_LIGHTING) {
@if(!TRANSPARENT_SURFACE) {
    if linear_output && (lights.enhanced & SSR_BIT) != 0u && !water
        && (params.flags & OPAQUE_SURFACE) != 0u && (params.flags & ON_TOP) == 0u
    {
        if opaque_water {
            alpha = select(17.0, 1.0, water_foam > 0.48 || shore_foam > 0.48);
        } else if pbr_on && !is_room_emissive {
            var ssr_refl = 0.0;
@if(WET_SURFACE) {
            var ssr_rough = pbr.roughness;
            // The least roughness bin and the most strength bin a reflection
            // asks for. A puddle keeps out of bin 0 and bin 15, which the
            // sea's reflections use.
            var r_min = 0.0;
            var s_max = 15.0;
            // What a puddle asks the reflections for, while it is what this
            // pixel reflects through.
            var puddle_refl = 0.0;
            if puddle_deck > 0.1 {
                r_min = 1.0;
                s_max = 14.0;
                // A floor where puddles form reflects through its puddles
                // and their Fresnel term alone, so the reflections follow
                // the puddles' curves and never a tile's square edge.
                if puddle_mask > 0.15 {
                    let pd_ndotv = max(dot(geom_normal, view_dir), 0.0);
                    // Above water's true 0.02, so a puddle seen from above
                    // still mirrors the lights.
                    let pd_fresnel = 0.20 + 0.80 * pow(1.0 - pd_ndotv, 3.4);
                    // Rain roughens the water, which scatters part of what
                    // it mirrors.
                    let unrest = 1.0 - 0.3 * min(select(0.0, rain_map::drops_now(rain_map_params, weather.rain.xy), weather.rain.y > 0.5), 1.0);
                    ssr_refl = clamp(puddle_mask * pd_fresnel * 0.86 * unrest, 0.0, 0.84);
                    puddle_refl = ssr_refl;
                }
                // The film between the puddles gives a dimmer, blurred
                // reflection, strongest at a grazing view.
                if wet_film.x > 0.0 {
                    let film_ndotv = max(dot(geom_normal, view_dir), 0.0);
                    let film_refl = wet_film.x * (0.16 + 0.45 * pow(1.0 - film_ndotv, 3.0));
                    if film_refl > ssr_refl {
                        ssr_refl = film_refl;
                        ssr_rough = WET_DECK_SSR_ROUGH;
                    }
                }
            } else {
                ssr_refl = plain_reflection(pbr);
            }
            // A coat mirrors what is around it, however rough the paint under
            // it is. Its reflection grows with its share, with no edge where
            // a soft paint mask crosses a threshold. On rain's film, the
            // paint's own coat counts.
            let paint_coat = select(coat.x, wet_film.z, wet_film.x > 0.0);
            ssr_refl = max(ssr_refl, paint_coat * COAT_SSR);
            ssr_rough = mix(ssr_rough, min(ssr_rough, coat.y), smoothstep(0.05, 0.4, paint_coat));
            if paint_coat <= 0.4 && wet_film.x > 0.0 && puddle_deck <= 0.1 {
                // A rough surface reflects only through its film, however
                // metal its `_rm` map says it is.
                let film_refl = wet_film.x * WET_SSR;
                if ssr_rough >= 0.34 {
                    ssr_refl = film_refl;
                } else {
                    ssr_refl = max(ssr_refl, film_refl);
                }
                ssr_rough = min(ssr_rough, wet_film.y + 0.06);
            }
            if ssr_rough < 0.34 && ssr_refl > 0.14 {
                var r_bin = u32(clamp(round((ssr_rough / 0.52) * 15.0), r_min, 15.0));
                // A puddle is tagged with its bin plus `PUDDLE_TAG`, which
                // no other surface reaches, so the rain's rings in the
                // reflections (`ssr.wesl`) and the splashes
                // (`rain_splashes.wesl`) find puddles alone. Only an area
                // with a rain map (`info.z`) tags them: without one, the
                // reflections are drawn without `RAIN_RINGS` and would read
                // a tagged puddle as a rough surface.
                if puddle_refl > 0.0 && ssr_refl == puddle_refl && r_bin <= 5u
                    && rain_map_params.info.z > 0.5 {
                    r_bin += PUDDLE_TAG;
                }
                let s_bin = u32(clamp(round(ssr_refl * 15.0), 1.0, s_max));
                alpha = 2.0 + f32(r_bin * 16u + s_bin);
            } else {
                alpha = 1.0;
            }
} @else {
            if (params.flags & HAS_PBR_RM) != 0u || pbr.shiny > 0.22 || pbr.metalness > 0.25 {
                ssr_refl = clamp(max(pbr.shiny, pbr.metalness * 0.85), 0.0, 1.0);
            } else if pbr.roughness < 0.34 {
                ssr_refl = clamp((0.34 - pbr.roughness) * 1.45, 0.0, 0.36);
            }
@if(HAS_PAINT_COAT) {
            var ssr_rough = pbr.roughness;
            // A coat mirrors what is around it, however rough the paint under
            // it is. Its reflection grows with its share, with no edge where
            // a soft paint mask crosses a threshold.
            ssr_refl = max(ssr_refl, coat.x * COAT_SSR);
            ssr_rough = mix(ssr_rough, min(ssr_rough, coat.y), smoothstep(0.05, 0.4, coat.x));
} @else {
            let ssr_rough = pbr.roughness;
}
            if ssr_rough < 0.34 && ssr_refl > 0.14 {
                let r_bin = u32(clamp(round((ssr_rough / 0.52) * 15.0), 0.0, 15.0));
                let s_bin = u32(clamp(round(ssr_refl * 15.0), 1.0, 15.0));
                alpha = 2.0 + f32(r_bin * 16u + s_bin);
            } else {
                alpha = 1.0;
            }
}
        }
    }
}
    if linear_output {
        colour = sanitize_hdr(colour);
    }
}
    return vec4<f32>(colour, alpha);
}
}
}

@if(LEGACY_BLEND) {
@if(HALF_SIZE_PARTICLES) {
@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> @location(0) vec4<f32> {
    return shade(in, is_front);
}
} @else {
struct FragmentOut {
    @location(0) accum: vec4<f32>,
    @location(1) trans: vec4<f32>,
}

@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> FragmentOut {
    let value = shade(in, is_front);
@if(LEGACY_MODULATE) {
    let modulated = vec4<f32>(value.rgb * 2.0, 1.0);
    return FragmentOut(modulated, modulated);
} @else {
    return FragmentOut(value, value);
}
}
}
} @else {
@if(DETAIL_NORMAL) {
struct FragmentOut {
    @location(0) colour: vec4<f32>,
    @location(1) normal: vec2<f32>,
}

// `detail_normal` folded onto an octahedron around the up axis, or
// `UNWRITTEN` (`detail_normals.rs`) without one.
fn encode_detail_normal() -> vec2<f32> {
    let n = detail_normal;
    let sum = abs(n.x) + abs(n.y) + abs(n.z);
    // A normal that is zero or not a number is not written.
    if !(sum >= 1e-4 && sum < 1e10) {
        return vec2<f32>(4.0);
    }
    let p = n.xz / sum;
    if n.y >= 0.0 {
        return p;
    }
    let side = select(vec2<f32>(-1.0), vec2<f32>(1.0), p >= vec2<f32>(0.0));
    return (vec2<f32>(1.0) - abs(p.yx)) * side;
}

@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> FragmentOut {
    let value = shade(in, is_front);
    return FragmentOut(value, encode_detail_normal());
}
} @else {
@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> @location(0) vec4<f32> {
    return shade(in, is_front);
}
}
}
