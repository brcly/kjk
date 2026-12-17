//! Opt-in live review of a room pack. Visibility is per draw, so switching
//! never replaces a scene, restarts a clip or changes the simulation.
use bevy::prelude::*;

#[derive(Component, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Layer {
    Original,
    Remastered,
}

#[derive(Resource)]
pub struct Preview {
    pub shown: Layer,
    // Absolute switch times on the console's film clock, in seconds.
    cues: Vec<f64>,
    previous: usize,
}

impl Preview {
    pub(crate) fn remastered(&self) -> bool {
        self.shown == Layer::Remastered
    }
}

#[derive(SystemSet, Clone, Debug, PartialEq, Eq, Hash)]
pub(crate) struct Switched;

pub fn install(app: &mut App) {
    if !std::env::var_os("KJK_ROOM_ART_LIVE").is_some_and(|s| s == "1") {
        return;
    }
    let mut cues = Vec::new();
    if let Ok(spec) = std::env::var("KJK_ROOM_ART_CUES") {
        for field in spec.split(',') {
            match field.trim().parse::<f64>() {
                Ok(t) if t.is_finite() && t >= 0.0 && cues.last().is_none_or(|last| t > *last) => {
                    cues.push(t);
                }
                _ => {
                    warn!("Ignoring invalid KJK_ROOM_ART_CUES {spec:?}");
                    cues.clear();
                    break;
                }
            }
        }
    }
    app.insert_resource(Preview {
        shown: Layer::Remastered,
        cues,
        previous: 0,
    })
    .add_systems(
        PostUpdate,
        switch
            .in_set(Switched)
            .before(super::window_light::update)
            .before(bevy::camera::visibility::VisibilitySystems::VisibilityPropagate),
    );
}

fn switch(
    mut preview: ResMut<Preview>,
    keys: Option<Res<ButtonInput<KeyCode>>>,
    timeline: Option<Res<console::Timeline>>,
    mut cut: Option<ResMut<crate::temporal::TemporalCut>>,
    mut draws: Query<(Ref<Layer>, &mut Visibility)>,
    mut facts: ResMut<console::DumpFacts>,
) {
    if draws.is_empty() {
        facts.0.remove("room_switch");
        return;
    }
    let time = timeline.and_then(|clock| clock.0);
    let last = preview.shown;
    if let Some(t) = time {
        let n = preview.cues.partition_point(|at| *at <= t + 1e-6);
        if n != preview.previous {
            preview.previous = n;
            preview.shown = if n % 2 == 1 {
                Layer::Original
            } else {
                Layer::Remastered
            };
        }
    }
    if keys.is_some_and(|k| k.just_pressed(KeyCode::F10)) {
        preview.shown = match preview.shown {
            Layer::Original => Layer::Remastered,
            Layer::Remastered => Layer::Original,
        };
    }
    let changed = last != preview.shown;
    if changed {
        if let Some(cut) = cut.as_mut() {
            cut.0 = true;
        }
        let mode = if preview.shown == Layer::Remastered {
            "on"
        } else {
            "off"
        };
        info!("Room art {mode} at {time:?} ({} draws)", draws.iter().len());
    }
    for (layer, mut visibility) in &mut draws {
        if changed || layer.is_added() {
            *visibility = if *layer == preview.shown {
                Visibility::Inherited
            } else {
                Visibility::Hidden
            };
        }
    }
    if facts.wanted() {
        let mut original = 0;
        let mut remastered = 0;
        for (layer, visibility) in &draws {
            if *visibility != Visibility::Hidden {
                match *layer {
                    Layer::Original => original += 1,
                    Layer::Remastered => remastered += 1,
                }
            }
        }
        facts.0.insert(
            "room_switch".into(),
            serde_json::json!({
                "enabled": preview.shown == Layer::Remastered,
                "original": original,
                "remastered": remastered,
            }),
        );
    }
}
