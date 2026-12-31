//! The day of a sky file (`game::sky_file::day`): the sky turns once in 24
//! hours, the file's own sky stands at `drawn_at`, the colours follow the
//! height of the sun without a jump, the moon lights the night, a wrong day
//! is refused, the setting and the console command read, and a sun that has
//! set takes no share of a split bake.
//!
//! Proposed 2026-12-30, awaiting approval. Built only with `--features rig`,
//! as it reads the game's library.

use std::sync::Arc;

use bevy::math::{DVec3, Vec3};
use console::{Command, parse};
use kjk_game::sky_file::Sky;
use kjk_game::sky_now::{SceneSky, SkyNow, TimeOfDay};
use kjk_game::split_light::Index;

const SKY: &str = r#"
draw = "calculated"
soft_light = [0.4, 0.4, 0.4]
[[sun]]
toward = [1.0, 0.0, 0.0]
colour = [1.0, 0.9, 0.8]
[[body]]
toward = [-1.0, 0.0, 0.0]
size_deg = 4.0
[day]
drawn_at = 18.0
start = 18.0
minutes_per_hour = 2.0
pole = [0.0, 1.0, 0.0]
[day.moon]
body = 1
colour = [0.2, 0.2, 0.3]
[[day.look]]
sun_deg = -10
sun = [0.0, 0.0, 0.0]
soft_light = [0.1, 0.1, 0.1]
moon = 1.0
[[day.look]]
sun_deg = 10
sun = [1.0, 0.9, 0.8]
soft_light = [0.5, 0.5, 0.5]
moon = 0.0
"#;

fn sky() -> Sky {
    Sky::parse(SKY, None).unwrap()
}

fn height(sky: &Sky) -> f64 {
    sky.lights[0].toward[2].asin().to_degrees()
}

#[test]
fn the_sky_turns_once_in_a_day_and_stands_as_drawn_at_its_own_hour() {
    let sky = sky();
    let (drawn, _) = sky.at(18.0).unwrap();
    let own = DVec3::from_array(sky.lights[0].toward);
    assert!(DVec3::from_array(drawn.lights[0].toward).abs_diff_eq(own, 1e-9));
    assert!((height(&sky.at(12.0).unwrap().0).abs() - 90.0).abs() < 1e-3);
    let (first, last) = (sky.at(0.0).unwrap().0, sky.at(24.0).unwrap().0);
    assert!((height(&first) - height(&last)).abs() < 1e-6);
    // The moon stays opposite the sun, because the whole sky turns.
    for hour in 0..24 {
        let now = sky.at(f64::from(hour)).unwrap().0;
        let sun = DVec3::from_array(now.lights[0].toward);
        assert!(sun.abs_diff_eq(-DVec3::from_array(now.bodies[0].toward), 1e-9));
    }
    let plain = Sky::parse("soft_light = [1, 1, 1]", None).unwrap();
    assert!(plain.at(12.0).is_none());
}

#[test]
fn the_stars_turn_with_the_sun() {
    let sky = sky();
    let own = DVec3::from_array(sky.lights[0].toward);
    assert_eq!(sky.stars.turned, [0.0, 0.0, 0.0, 1.0]);
    for hour in [0.0, 6.0, 13.5, 18.0, 23.0] {
        let (now, _) = sky.at(hour).unwrap();
        let turn = bevy::math::DQuat::from_array(now.stars.turned);
        let sun = DVec3::from_array(now.lights[0].toward);
        assert!((turn * own).abs_diff_eq(sun, 1e-9), "{hour}: {turn} {sun}");
    }
}

#[test]
fn the_colours_follow_the_sun_without_a_jump() {
    let sky = sky();
    let mut before = sky.at(0.0).unwrap().0;
    for step in 1..=2400 {
        let now = sky.at(f64::from(step) / 100.0).unwrap().0;
        for part in 0..3 {
            let soft = |sky: &Sky| sky.soft_light.unwrap()[part];
            assert!((soft(&now) - soft(&before)).abs() < 0.01, "at {step}");
            let sun = |sky: &Sky| sky.lights[0].colour[part];
            assert!((sun(&now) - sun(&before)).abs() < 0.02, "at {step}");
        }
        before = now;
    }
    // The moon is the second light. It is brightest at night and dark by day.
    let mut heights = [sky.at(6.0).unwrap().0, sky.at(12.0).unwrap().0];
    heights.sort_by(|a, b| height(a).total_cmp(&height(b)));
    let moons = [sky.at(0.0).unwrap().0, sky.at(12.0).unwrap().0].map(|sky| sky.lights[1].clone());
    assert!(moons.iter().all(|moon| moon.moon));
    let level = |i: usize| moons[i].colour.iter().sum::<f64>();
    assert!((level(0) - level(1)).abs() > 0.5);
}

#[test]
fn the_clock_gives_the_hour() {
    let day = sky().day.unwrap();
    assert_eq!(day.hour(0.0), 18.0);
    assert!((day.hour(120.0) - 19.0).abs() < 1e-9);
    assert!((day.hour(24.0 * 120.0) - 18.0).abs() < 1e-9);
    assert!((day.hour(7.0 * 120.0) - 1.0).abs() < 1e-9);
}

#[test]
fn a_wrong_day_is_refused_with_what_is_wrong() {
    for (from, to, says) in [
        ("pole = [0.0, 1.0, 0.0]", "", "pole"),
        ("pole = [0.0, 1.0, 0.0]", "pole = [0, 0, 0]", "pole"),
        ("draw = \"calculated\"", "", "calculated"),
        ("body = 1", "body = 2", "body"),
        ("sun_deg = 10", "sun_deg = -20", "low sun"),
        ("sun_deg = 10", "", "sun_deg"),
        ("start = 18.0", "begin = 18.0", "begin"),
    ] {
        assert!(SKY.contains(from));
        let refused = Sky::parse(&SKY.replacen(from, to, 1), None).unwrap_err();
        assert!(refused.contains(says), "{refused}");
    }
}

#[test]
fn the_owner_of_the_sky_turns_it_and_its_light() {
    let scene = SceneSky {
        file: Some(Arc::new(sky())),
        ..Default::default()
    };
    let mut now = SkyNow::of(&scene);
    assert_eq!(now.hour(), None);
    now.set_hour(12.0);
    assert_eq!(now.hour(), Some(12.0));
    let file = now.file().cloned().unwrap();
    assert!((height(&file).abs() - 90.0).abs() < 1e-3);
    // Every hour is worked out from the sky as it was loaded.
    now.set_hour(18.0);
    now.set_hour(12.0);
    assert_eq!(now.file().cloned().unwrap(), file);
}

#[test]
fn the_setting_and_the_command_read() {
    assert_eq!(TimeOfDay::from_setting(None), TimeOfDay::Passing);
    assert_eq!(TimeOfDay::from_setting(Some("original")), TimeOfDay::Original);
    for value in &TimeOfDay::VALUES[2..] {
        let hour = TimeOfDay::from_setting(Some(value));
        assert!(matches!(hour, TimeOfDay::Hour(0..24)), "{value}");
    }
    let one = |text: &str| parse(text).map(|all| all[0].clone());
    assert_eq!(one("hour run").unwrap(), Command::Hour(None));
    assert_eq!(one("hour 21.5").unwrap(), Command::Hour(Some((21.5, 0.0))));
    let moving = one("hour 21.5 600").unwrap();
    assert_eq!(moving, Command::Hour(Some((21.5, 600.0))));
    assert_eq!(one(&moving.to_string()).unwrap(), moving);
    for wrong in ["hour", "hour 25", "hour noon", "hour 3 -1", "hour 3 4 5"] {
        assert!(parse(wrong).is_err(), "{wrong}");
    }
}

#[test]
fn a_sun_that_has_set_takes_no_share_of_the_bake() {
    let sets = r#"
[[set]]
name = "sun"
kind = "suns"
[[set.sun]]
toward = [1.0, 0.0, 0.2]
colour = [1.0, 0.8, 0.6]
[[set]]
name = "moon"
kind = "suns"
[[set.sun]]
toward = [-0.5, 0.0, 0.8]
colour = [0.2, 0.2, 0.3]
"#;
    let sets = Index::parse(sets).unwrap();
    let mut light = sets.made_for();
    let of = |light, set| {
        let shares = sets.shares(light);
        shares.iter().find(|share| share.set == set).map_or(0.0, |share| share.sunlit)
    };
    light.suns.second = light.suns.first.map(|mut moon| {
        moon.way = Vec3::new(-0.5, 0.0, 0.8).normalize();
        moon
    });
    if let Some(sun) = &mut light.suns.first {
        sun.colour = Vec3::ZERO;
    }
    assert_eq!(of(&light, 0), 0.0);
    assert!(of(&light, 1) > 0.9);
}
