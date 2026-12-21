//! Project an animated exterior pass through three paired cabin ports.
use bevy::prelude::*;
use bevy::render::storage::ShaderBuffer;
use console::{AnimationTime, DumpFacts};

use super::room_switch::{Layer, Preview};
use super::{PrimaryScene, SceneModel, animation_seconds};
use crate::lights::AreaLights;

#[derive(Default)]
pub struct Binding {
    nodes: Option<[Entity; 3]>,
}

pub fn update(
    (shown, preview): (PrimaryScene, Option<Res<Preview>>),
    (models, transforms): (Query<&SceneModel>, Query<&GlobalTransform>),
    mut binding: Local<Binding>,
    (time, held): (Res<Time>, Res<AnimationTime>),
    area: Option<ResMut<AreaLights>>,
    mut buffers: ResMut<Assets<ShaderBuffer>>,
    mut facts: ResMut<DumpFacts>,
) {
    facts.0.remove("window_light");
    let Some(mut area) = area else { return };
    let mut center = Vec4::ZERO;
    let mut energy = Vec4::ZERO;
    if let Some(scene) = shown.get() {
        if shown.is_changed() {
            binding.nodes = None;
        }
        // Keep the exterior animation in phase while the original layer
        // is visible, but clear its projected light in this same frame.
        if preview.is_none_or(|p| p.shown == Layer::Remastered)
            && let Some(bank) = &scene.window_light
        {
            if binding.nodes.is_none() {
                let cell = shown.cell();
                binding.nodes = models.iter().find_map(|model| {
                    if Some(model.cell) != cell {
                        return None;
                    }
                    let ir = &scene.models.get(model.index)?.ir;
                    if !ir.name.eq_ignore_ascii_case(&bank.model) {
                        return None;
                    }
                    let [a, b, c] = bank.nodes.each_ref().map(|name| {
                        let index = ir
                            .nodes
                            .iter()
                            .position(|n| n.name.eq_ignore_ascii_case(name))?;
                        model.nodes.get(index).copied()
                    });
                    Some([a?, b?, c?])
                });
            }
            if let Some(nodes) = binding.nodes {
                let points =
                    nodes.map(|id| transforms.get(id).ok().map(GlobalTransform::translation));
                if let [Some(a), Some(b), Some(c)] = points {
                    center = Vec3::from_array(bank.center).extend(bank.pitch);
                    let seconds = animation_seconds(&time, &held);
                    let streaks = [a, b, c].map(|p| Vec3::new(p.x, -p.z, p.y));
                    energy = illumination(center, streaks, seconds);
                    if facts.wanted() {
                        facts.0.insert(
                            "window_light".into(),
                            serde_json::json!({
                                "sources": streaks.map(|p| p.to_array()),
                                "energy": energy.to_array(),
                            }),
                        );
                    }
                } else {
                    binding.nodes = None;
                }
            }
        }
    }
    if area.0.port_center != center || area.0.port_energy != energy {
        area.0.port_center = center;
        area.0.port_energy = energy;
        area.upload(&mut buffers);
    }
}

fn illumination(center: Vec4, streaks: [Vec3; 3], seconds: f32) -> Vec4 {
    let mut energy = Vec4::ZERO;
    for (i, p) in streaks.into_iter().enumerate() {
        // Integrate over the width of a pass. Neighbouring streaks overlap
        // in the cabin, even when a pillar briefly hides one from the eye.
        let along = p.y - center.y;
        let across = center.x - p.x;
        if !(-1.0..22.0).contains(&across) || along.abs() > 100.0 {
            continue;
        }
        let near = (1.0 - (across - 4.0).abs() / 18.0).clamp(0.0, 1.0);
        for bay in 0..3 {
            let dy = along - (bay as f32 - 1.0) * center.w;
            let falloff = (1.0 - (dy / 16.0).powi(2)).max(0.0);
            energy[bay] += near * falloff * falloff * [0.50, 0.36, 0.29][i];
        }
        // A warm response downrange of the last passing streak. Its
        // position, including on a paused frame, determines the envelope.
        if i == 0 {
            let tail = (-along - 28.0) / 56.0;
            if (0.0..1.0).contains(&tail) {
                let rise = (tail * 5.0).min(1.0);
                let variation = 0.62 + 0.38 * (seconds * 0.71).sin();
                energy.w = variation * rise * rise * (3.0 - 2.0 * rise) * (1.0 - tail).powi(2);
            }
        }
    }
    energy
}
