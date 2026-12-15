//! Optional render geometry in room coordinates. Keep collision, scripted
//! nodes, original vertices and the resource resolver intact.
use asset_odyssey::model::{MeshIr, ModelIr};
use bevy::prelude::{Mat4, Vec3};
use std::{io::Read, path::PathBuf};

fn word(data: &[u8]) -> usize {
    u32::from_le_bytes(data.try_into().unwrap()) as usize
}
// South 03a is a transition to the hideout. Only the other nine units
// have full interiors, with one stable floor mesh per room.
fn residence(room: &str) -> Option<&'static str> {
    match room {
        "m02aa_01a" | "m02ad_01a" => Some("mesh472"),
        "m02aa_02a" | "m02ad_02a" => Some("mesh517"),
        "m02ad_03a" => Some("mesh543"),
        "m02aa_04a" | "m02ad_04a" => Some("mesh19"),
        "m02aa_05a" | "m02ad_05a" => Some("mesh427"),
        _ => None,
    }
}

// Only swap static scenery after its replacement has been validated.
// The interior hall and landing meshes, triggers and animated traffic remain.
fn replacement_anchor(room: &str) -> Option<&'static str> {
    match room {
        "m02af_01a" => Some("mesh543"),
        "m02af_02a" => Some("mrg_blds128"),
        "m02ac_02q" => Some("hbuild438"),
        "m02ac_02n" => Some("object63"),
        "m02ac_02f" => Some("object73"),
        "m02ac_02t" => Some("hbuild84"),
        _ => residence(room),
    }
}
pub(super) fn replaced(room: &str, name: &str) -> bool {
    let id = name.to_ascii_lowercase();
    let room = room.to_ascii_lowercase();
    if let Some(anchor) = residence(&room) {
        // Preserve the airlock lining and the number signs on the hall side.
        if id == anchor || id.starts_with("ljo_signs") {
            return false;
        }
        return !matches!(
            id.as_str(),
            "mesh458"
                | "line180"
                | "object337"
                | "object333"
                | "object334"
                | "mesh461"
                | "line183"
                | "mesh234"
                | "mesh394"
                | "object303"
                | "line166"
                | "object299"
                | "line164"
                | "line181"
                | "line182"
                | "line201"
                | "line202"
                | "line153"
                | "object400"
                | "mesh270"
                | "mesh395"
                | "line203"
                | "mesh581"
                | "object402"
                | "object406"
                | "line93"
                | "object03"
                | "object45"
                | "object44"
                | "mesh17"
                | "line199"
                | "object394"
                | "line200"
                | "mesh126"
                | "object73"
                | "object274"
                | "line152"
                | "line151"
                | "mesh391"
                | "object275"
                | "line154"
                | "plane91"
                | "plane02"
                | "plane87"
                | "mesh01"
                | "mesh587"
                | "mesh588"
                | "mesh590"
                | "mesh594"
                | "mesh595"
                | "mesh596"
                | "mesh585"
                | "box249"
                | "box250"
                | "box252"
                | "box253"
        );
    }
    match room.as_str() {
        // The remastered counter includes its own plinth and work area.
        // The original three rings would pass through the attendant.
        "m02ae_09a" => matches!(id.as_str(), "mesh24" | "ngon54" | "ngon55"),
        // Only the apron and rim. Keep the walkable deck, walls and rig.
        "m02ae_02a" => matches!(
            id.as_str(),
            "mesh04" | "mesh483" | "line197" | "line201" | "line196" | "line207" | "mesh482"
        ),
        // Leave the airlock, door controls, live placeables and characters intact.
        "m02af_01a" => !matches!(
            id.as_str(),
            "mesh543"
                | "object133"
                | "object135"
                | "object306"
                | "line170"
                | "object386"
                | "line199"
                | "mesh579"
                | "object387"
                | "object01"
                | "mesh02"
                | "object02"
        ),
        "m02af_02a" => id != "mrg_blds128",
        "m02ac_02t" => matches!(
            id.as_str(),
            "line1732"
                | "line1735"
                | "object109"
                | "mesh344"
                | "mesh345"
                | "object108"
                | "box34"
                | "object103"
                | "hbuild278"
                | "mesh328"
                | "mesh331"
        ),
        "m02ac_02k" => matches!(id.as_str(), "mesh327" | "mesh336"),
        "m02ac_02b" => matches!(id.as_str(), "object06" | "mesh43" | "object01" | "mesh40"),
        "m02ac_02e" => matches!(id.as_str(), "object07" | "mesh78" | "object08" | "mesh79"),
        "m02ac_02n" => matches!(
            id.as_str(),
            "hbuild49"
                | "hbuild45"
                | "mesh218"
                | "mesh47"
                | "mesh216"
                | "mesh42"
                | "line12"
                | "object44"
                | "box14"
                | "line1710"
                | "object65"
                | "mesh294"
        ),
        "m02ac_02f" => matches!(
            id.as_str(),
            "object77"
                | "object75"
                | "mesh301"
                | "mesh304"
                | "line1720"
                | "hbuild76"
                | "mesh317"
                | "object88"
                | "line1725"
                | "box28"
                | "mesh323"
                | "mesh324"
        ),
        "m02ac_02q" => {
            (id.starts_with("hbuild") && id != "hbuild438")
                || matches!(
                    id.as_str(),
                    "mesh562"
                        | "mesh70"
                        | "cylinder05"
                        | "cylinder160"
                        | "cylinder161"
                        | "cylinder162"
                )
        }
        _ => false,
    }
}

pub(super) fn apply(
    ir: &ModelIr,
    meshes: &mut [Option<MeshIr>],
    masks: &mut Vec<Option<Vec<[f32; 4]>>>,
    rest: &[Mat4],
    dynamic: &[bool],
) -> Option<usize> {
    let root = PathBuf::from(std::env::var_os("KJK_MARKET")?);
    let room = ir.name.to_ascii_lowercase();
    let fittings = crate::viewer::taris_district(&room).is_some()
        || matches!(
            room.strip_prefix("m03ab_")
                .or_else(|| room.strip_prefix("m02aa_"))
                .or_else(|| room.strip_prefix("m02ad_"))
                .or_else(|| room.strip_prefix("m03ad_")),
            Some(
                "01a"
                    | "02a"
                    | "03a"
                    | "04a"
                    | "05a"
                    | "06a"
                    | "09a"
                    | "09b"
                    | "09c"
                    | "09d"
                    | "09e"
                    | "09f"
                    | "09g"
                    | "09h"
            )
        )
        || matches!(
            room.as_str(),
            "m02ab_01a" | "m02ab_01b" | "m02ab_02d" | "m02ab_02g" | "m02ab_02e" | "m02ab_03a"
        )
        || matches!(room.as_str(), "m02ac_02g" | "m02ac_02h" | "m02ac_02j")
        || matches!(
            room.as_str(),
            "m02ae_09a"
                | "m02ae_01a"
                | "m02ae_02a"
                | "m02ae_03a"
                | "m02ae_04a"
                | "m02ae_05a"
                | "m02ae_07a"
        )
        || matches!(
            room.as_str(),
            "m03ae_09a" | "m03ae_01a" | "m03ae_02a" | "m03ae_03a" | "m03ae_04a" | "m03ae_05a"
        )
        || matches!(
            room.as_str(),
            "m03aa_01a"
                | "m03aa_02a"
                | "m03aa_04a"
                | "m03aa_05a"
                | "m03aa_06a"
                | "m03aa_07a"
                | "m03aa_08a"
                | "m03aa_09a"
                | "m03aa_10a"
                | "m03aa_13a"
        );
    // Keep the recessed showroom and the covered passage on interior lighting.
    let north = room.starts_with("m02ab_")
        && !matches!(room.as_str(), "m02ab_01b" | "m02ab_03a")
        && std::env::var("KJK_HORIZON").as_deref() == Ok("1");
    let street = room.starts_with("m02ac_") || north;
    if !street && !fittings && !matches!(room.as_str(), "m02af_01a" | "m02af_02a") {
        return None;
    }
    // Flag only static room surfaces for the Upper City dusk treatment.
    masks.resize_with(meshes.len(), || None);
    // The two ship decks keep their original animation and walkmeshes. Classify
    // the shell before appending fittings, whose material codes occupy -49..-62.
    if room.starts_with("m01aa_") || room.starts_with("m01ab_") {
        for (i, src) in ir.meshes.iter().enumerate() {
            let m = meshes[i].as_ref().unwrap_or(src);
            if m.alpha < 0.999 || m.skin.is_some() {
                continue;
            }
            let Some(texture) = m.texture.as_deref() else {
                continue;
            };
            let tag = match texture {
                "lsp_stars02" => -70.,
                "lhr_planet" => -72.,
                "lhr_red01" | "lhr_red02" => -65.,
                "lhr_flr01" | "lhr_flr02" => -66.,
                "lhr_lit01" | "lhr_lit02" => -67.,
                "lmi_bed01" => -68.,
                t if t.starts_with("lhr_wall") => -64.,
                t if t.starts_with("lhr_trim") || t.starts_with("lhr_pipe") => -69.,
                t if t.starts_with("lhr_tech") || t.starts_with("lhr_panl") => -71.,
                _ => continue,
            };
            let colors = masks[i].get_or_insert_with(|| vec![[1.; 4]; m.positions.len()]);
            for v in colors {
                v[1] = v[0].clamp(0., 2.);
                v[0] = tag;
            }
        }
    }
    if street {
        for (i, src) in ir.meshes.iter().enumerate() {
            let m = meshes[i].as_ref().unwrap_or(src);
            // Retain the sculpture controllers while sharing the polished finish.
            if matches!(room.as_str(), "m02ac_02b" | "m02ac_02e" | "m02ab_02e")
                && m.texture.as_deref() == Some("lts_sculpt01")
            {
                masks[i] = Some(vec![[-19.52, 0., 0., 1.]; m.positions.len()]);
                continue;
            }
            if dynamic[src.node] || m.alpha < 0.999 || m.skin.is_some() {
                continue;
            }
            let marker = if room.ends_with("_sky") { -2.0 } else { -1.0 };
            let colors = masks[i].get_or_insert_with(|| vec![[1.; 4]; m.positions.len()]);
            for v in colors {
                v[2] = marker;
            }
        }
    }
    if !fittings
        && !matches!(
            room.as_str(),
            "m02ac_02b"
                | "m02ac_02c"
                | "m02ac_02e"
                | "m02ac_02q"
                | "m02ac_02n"
                | "m02ac_02f"
                | "m02ac_02t"
                | "m02ac_02k"
                | "m02ac_02d"
                | "m02af_01a"
                | "m02af_02a"
        )
    {
        return None;
    }
    let mut bytes = Vec::new();
    std::fs::File::open(root.join(format!("{room}.bin")))
        .ok()?
        .take(24 * 1024 * 1024)
        .read_to_end(&mut bytes)
        .ok()?;
    let header = bytes.get(..64)?;
    let payload = &bytes[64..];
    let tris = word(&header[60..64]);
    // The older additive pack used the very same floor anchors. Never
    // remove a shell for a pack that contains only its furnishings.
    let interior = residence(&room).is_some();
    let signature = if interior { b"ARC2" } else { b"ARC1" };
    if &header[..4] != signature || !(1..=200_000).contains(&tris) || payload.len() != tris * 108 {
        return None;
    }
    let node = std::str::from_utf8(&header[4..36])
        .ok()?
        .trim_end_matches('\0');
    let texture = std::str::from_utf8(&header[36..52])
        .ok()?
        .trim_end_matches('\0');
    let (i, original) = ir.meshes.iter().enumerate().find(|(_, m)| {
        ir.nodes[m.node].name.eq_ignore_ascii_case(node)
            && m.texture
                .as_deref()
                .is_some_and(|t| t.eq_ignore_ascii_case(texture))
            && m.positions.len() == word(&header[52..56])
            && m.indices.len() == word(&header[56..60])
            && !dynamic[m.node]
    })?;
    let frame = rest[original.node];
    let inv = frame.inverse();
    if !inv.is_finite() {
        return None;
    }
    let values: Vec<f32> = payload
        .as_chunks::<4>()
        .0
        .iter()
        .map(|v| f32::from_le_bytes(*v))
        .collect();
    let tags = if interior {
        -34.1..=-21.
    } else if matches!(
        room.as_str(),
        "m02ab_02d" | "m02ab_02e" | "m02ab_02g" | "m02ab_03a" | "m02ab_01a"
    ) {
        // The north façades and arcade share South's glazing and roof finishes.
        -48.1..=-1.
    } else if fittings {
        -62.1..=-39.
    } else {
        -38.1..=-1.
    };
    // The entire 4.5 km race course belongs to a single room.
    let extent = if room == "m03mg_01a" { 4608. } else { 1024. };
    if values.iter().any(|v| !v.is_finite() || v.abs() > extent)
        || values.as_chunks::<9>().0.iter().any(|v| {
            !(0.98..1.02).contains(&Vec3::from_slice(&v[3..]).length_squared())
                || !tags.contains(&v[6])
        })
    {
        return None;
    }
    let slots = meshes.len();
    let m = meshes[i].get_or_insert_with(|| original.clone());
    let first = m.positions.len();
    if first != m.normals.len() || first != m.uv1.len() || first == 0 {
        return None;
    }
    masks.resize_with(slots, || None);
    let colors = masks[i].get_or_insert_with(|| vec![[1.; 4]; first]);
    if colors.len() != first {
        return None;
    }
    if let Some(anchor) = replacement_anchor(&room) {
        if !node.eq_ignore_ascii_case(anchor) {
            return None;
        }
        m.indices.clear();
    }
    let light = m.uv2.first().copied();
    let normal_to_local = frame.transpose();
    for v in values.as_chunks::<9>().0 {
        let p = Vec3::from_slice(v);
        let n = Vec3::from_slice(&v[3..]);
        m.indices.push(m.positions.len() as u32);
        m.positions.push(inv.transform_point3(p).to_array());
        m.normals
            .push(normal_to_local.transform_vector3(n).normalize().to_array());
        m.uv1.push([(p.x + p.y * 0.63) * 0.21, p.z * 0.21]);
        if let Some(uv) = light {
            m.uv2.push(uv);
        }
        colors.push([v[6], v[7], v[8], 1.]);
    }
    Some(tris)
}
