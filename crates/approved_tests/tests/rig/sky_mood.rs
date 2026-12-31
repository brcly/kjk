//! The mood of a sky file (`game::sky_file::mood`): it is full near its
//! place and gone far from it, it changes the colours without a jump and
//! gives them back, and a wrong mood is refused.
//!
//! Proposed 2026-12-31, awaiting approval. Built only with `--features rig`,
//! as it reads the game's library.

use std::sync::Arc;

use kjk_game::sky_file::Sky;
use kjk_game::sky_now::{SceneSky, SkyNow};

const SKY: &str = r#"
draw = "calculated"
soft_light = [0.4, 0.4, 0.4]
[[sun]]
toward = [1.0, 0.0, 0.0]
colour = [1.0, 0.9, 0.8]
[day]
drawn_at = 18.0
start = 18.0
minutes_per_hour = 2.0
pole = [0.0, 1.0, 0.0]
[[day.look]]
sun_deg = -10
sun = [0.0, 0.0, 0.0]
soft_light = [0.1, 0.1, 0.1]
[[day.look]]
sun_deg = 10
sun = [1.0, 0.9, 0.8]
soft_light = [0.5, 0.5, 0.5]
[mood]
at = [10.0, 20.0, 0.0]
inner = 40.0
outer = 100.0
creature = "somebody"
hour = 17.5
[mood.look]
sun = [0.9, 0.2, 0.2]
soft_light = [0.3, 0.1, 0.1]
"#;

fn now() -> SkyNow {
    SkyNow::of(&SceneSky {
        file: Some(Arc::new(Sky::parse(SKY, None).unwrap())),
        ..Default::default()
    })
}

fn sun(now: &SkyNow) -> [f64; 3] {
    now.file().unwrap().lights[0].colour
}

#[test]
fn a_mood_is_full_near_its_place_and_gone_far_from_it() {
    let sky = Sky::parse(SKY, None).unwrap();
    let mood = sky.mood.as_ref().unwrap();
    assert_eq!(mood.share(0.0), 1.0);
    assert_eq!(mood.share(40.0), 1.0);
    assert_eq!(mood.share(100.0), 0.0);
    assert_eq!(mood.share(5000.0), 0.0);
    let shares: Vec<f64> = (40..=100).map(|metres| mood.share(f64::from(metres))).collect();
    assert!(shares.windows(2).all(|two| two[0] >= two[1] && two[0] - two[1] < 0.03));
}

#[test]
fn a_mood_takes_the_colours_over_and_gives_them_back() {
    let mut now = now();
    now.set_hour_and_mood(17.5, 0.0);
    let own = sun(&now);
    now.set_hour_and_mood(17.5, 1.0);
    for (is, wanted) in sun(&now).into_iter().zip([0.9, 0.2, 0.2]) {
        assert!((is - wanted).abs() < 1e-6);
    }
    let [high, _] = now.sky_share();
    assert!(high.x > high.y * 2.0, "the light of the sky turns red too");
    now.set_hour_and_mood(17.5, 0.5);
    let half = sun(&now)[1];
    assert!(own[1].min(0.2) < half && half < own[1].max(0.2));
    now.set_hour_and_mood(17.5, 0.0);
    assert_eq!(sun(&now), own);
}

#[test]
fn a_wrong_mood_is_refused_with_what_is_wrong() {
    for (from, to, says) in [
        ("at = [10.0, 20.0, 0.0]", "", "at"),
        ("outer = 100.0", "outer = 30.0", "outer"),
        ("hour = 17.5", "hour = 25", "hour"),
        ("creature = \"somebody\"", "creature = 4", "creature"),
        ("inner = 40.0", "within = 40.0", "within"),
    ] {
        assert!(SKY.contains(from));
        let refused = Sky::parse(&SKY.replacen(from, to, 1), None).unwrap_err();
        assert!(refused.contains(says), "{refused}");
    }
}
