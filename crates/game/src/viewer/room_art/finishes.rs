//! Replace a room's surface finishes without changing any geometry or animation.
use std::collections::BTreeMap;
use std::num::NonZeroU8;

use asset_odyssey::model::MeshIr;
use glam::Vec3;
use serde::Deserialize;
use vfs::resolver::Resolver;

use super::Assets;

#[derive(Deserialize)]
pub(in crate::viewer) struct Finishes(BTreeMap<String, Finish>);

#[derive(Deserialize)]
#[serde(untagged, deny_unknown_fields)]
enum Finish {
    Texture(String),
    /// One cell per connected upright panel, in mesh and first-vertex order.
    Panels {
        texture: String,
        panels: [NonZeroU8; 2],
    },
}

impl Finish {
    fn name(&self) -> &str {
        match self {
            Self::Texture(name) | Self::Panels { texture: name, .. } => name,
        }
    }
}

impl Finishes {
    pub(super) fn names(&self) -> impl Iterator<Item = (&str, &str)> {
        self.0.iter().map(|(from, to)| (from.as_str(), to.name()))
    }

    /// The light texture that takes the place of `name`.
    pub(in crate::viewer) fn relit(&self, name: &str) -> Option<String> {
        match self.0.get(name)? {
            Finish::Texture(new) => Some(new.clone()),
            Finish::Panels { .. } => None,
        }
    }

    /// Give a room back the game's own light textures. Classic lighting has no
    /// real sun, and the remaster's light textures leave the sun out.
    pub(in crate::viewer) fn unlight(
        &self,
        meshes: &mut [MeshIr],
        (room, assets): (usize, &mut Assets),
    ) {
        let plants = assets.plants.iter_mut().filter(|(owner, _)| *owner == room);
        let lightmaps = (meshes.iter_mut().map(|mesh| &mut mesh.lightmap))
            .chain(plants.map(|(_, plants)| &mut plants.lightmap));
        for lightmap in lightmaps.flatten() {
            let old = self.names().find(|(_, new)| new == lightmap);
            if let Some((old, _)) = old {
                assets.textures.insert(old.to_owned());
                old.clone_into(lightmap);
            }
        }
    }

    /// Stage all changes first. A different model layout must never show a
    /// partial atlas, or leave both versions of a transparent surface visible.
    pub(in crate::viewer) fn apply(
        &self,
        meshes: &mut [MeshIr],
        resolver: &Resolver,
        assets: &mut Assets,
    ) -> Result<bool, String> {
        let mut pending = Vec::new();
        let mut relit = Vec::new();
        for (from, finish) in &self.0 {
            let name = finish.name();
            if super::super::texture(resolver, name).is_none() {
                return Err(format!("missing texture {name}"));
            }
            // A light texture takes only a plain replacement.
            if let Finish::Texture(_) = finish {
                relit.extend(meshes.iter().enumerate().filter_map(|(i, mesh)| {
                    (mesh.lightmap.as_deref() == Some(from)).then_some((i, name))
                }));
            }
            let mut next = 0;
            for (i, mesh) in meshes.iter().enumerate() {
                if mesh.texture.as_deref() != Some(from) {
                    continue;
                }
                let uv = match finish {
                    Finish::Texture(_) => None,
                    Finish::Panels { panels, .. } => Some(
                        panel_uv(mesh, panels.map(|n| usize::from(n.get())), &mut next)
                            .ok_or_else(|| format!("invalid panel layout for {from}"))?,
                    ),
                };
                pending.push((i, name, uv));
            }
            if let Finish::Panels {
                panels: [cols, rows],
                ..
            } = finish
                && next != usize::from(cols.get()) * usize::from(rows.get())
            {
                return Err(format!("panel count mismatch for {from}: found {next}"));
            }
        }
        let changed = !pending.is_empty() || !relit.is_empty();
        for (i, name) in relit {
            assets.textures.insert(name.to_owned());
            meshes[i].lightmap = Some(name.to_owned());
        }
        for (i, name, uv) in pending {
            if let Some(uv) = uv {
                meshes[i].uv1 = uv;
            }
            assets.textures.insert(name.to_owned());
            meshes[i].texture = Some(name.to_owned());
        }
        Ok(changed)
    }
}

/// Unfold mirrored UVs across each physical opening. Only the primary UV
/// channel changes, once on load. The original model stays available for F10.
fn panel_uv(mesh: &MeshIr, [cols, rows]: [usize; 2], next: &mut usize) -> Option<Vec<[f32; 2]>> {
    // Leave room for filtering between cells at oblique angles.
    const BORDER: f32 = 1.0 / 64.0;
    let inset = |t: f32| BORDER + t * (1.0 - 2.0 * BORDER);
    let (triangles, []) = mesh.indices.as_chunks::<3>() else {
        return None;
    };
    // A UV seam can duplicate vertices at the exact same position. Join
    // their edges for this traversal without welding the actual mesh.
    let points = &mesh.positions;
    let mut edges = vec![Vec::new(); points.len()];
    let mut aliases = BTreeMap::new();
    for (i, point) in points.iter().enumerate() {
        if !Vec3::from_array(*point).is_finite() {
            return None;
        }
        // Treat positive and negative zero as the same position.
        let key = point.map(|v| if v == 0.0 { 0 } else { v.to_bits() });
        if let Some(j) = aliases.insert(key, i) {
            edges[i].push(j);
            edges[j].push(i);
        }
    }
    for &[a, b, c] in triangles {
        for (a, b) in [(a as usize, b as usize), (b as usize, c as usize)] {
            edges.get_mut(a)?.push(b);
            edges.get_mut(b)?.push(a);
        }
    }
    let mut uv = vec![[0.0; 2]; points.len()];
    let mut seen = vec![false; points.len()];
    let mut stack = Vec::new();
    let mut panel = Vec::new();
    for first in 0..points.len() {
        if seen[first] {
            continue;
        }
        let mut low = Vec3::from_array(points[first]);
        let mut high = low;
        let mut normal = Vec3::ZERO;
        stack.push(first);
        while let Some(i) = stack.pop() {
            if std::mem::replace(&mut seen[i], true) {
                continue;
            }
            let p = Vec3::from_array(points[i]);
            low = low.min(p);
            high = high.max(p);
            normal += Vec3::from_array(*mesh.normals.get(i)?).abs();
            panel.push(i);
            stack.extend(&edges[i]);
        }
        let span = high - low;
        // A steeply raked pane can be deeper than it is wide. Project
        // along its facing axis so the two sides never collapse together.
        let axis = usize::from(normal.x > normal.y);
        if !normal.is_finite()
            || normal.x.max(normal.y) == 0.0
            || !span.is_finite()
            || span[axis] <= 0.0
            || span.z <= 0.0
            || *next >= cols * rows
        {
            return None;
        }
        let col = (*next % cols) as f32;
        let row = (rows - 1 - *next / cols) as f32;
        for i in panel.drain(..) {
            let p = Vec3::from_array(points[i]) - low;
            uv[i] = [
                (col + inset(p[axis] / span[axis])) / cols as f32,
                (row + inset(p.z / span.z)) / rows as f32,
            ];
        }
        *next += 1;
    }
    Some(uv)
}
