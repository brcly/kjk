//! The day of a calculated sky (`[day]`): the sky turns around a pole, and
//! its colours follow the height of the first sun.
//!
//! The rest of the sky file is the sky at one hour, `drawn_at`. A day without
//! any `[[day.look]]` only moves the lights of that sky.

use bevy::math::{DQuat, DVec3};

use super::{Keys, Light, Pull, Sky, number, numbers, tables};

/// The hours of a day.
pub const HOURS: f64 = 24.0;

/// How the sky changes over a day.
#[derive(Clone, Debug, PartialEq)]
pub struct Day {
    /// The hour at which the sky stands as the file has it.
    pub drawn_at: f64,
    /// The hour at which a new game begins. Every area of a planet has the
    /// same one, so that the hour does not change at a border.
    pub start: f64,
    /// How many real minutes an hour lasts.
    pub minutes_per_hour: f64,
    /// The way (game space) that the sky turns around, counterclockwise for
    /// someone who looks along it, as the sky of the Earth does around north.
    pub pole: [f64; 3],
    /// The light of the night, which comes from one of the file's bodies.
    pub moon: Option<Moon>,
    /// The colours by the height of the sun, the lowest sun first.
    pub looks: Vec<Look>,
}

/// The moon that lights the night.
#[derive(Clone, Debug, PartialEq)]
pub struct Moon {
    /// The place of its `[[body]]` in the file, from 0.
    pub body: usize,
    /// The level a surface that faces it squarely shows of it at night.
    pub colour: [f64; 3],
}

/// The colours of the sky with the sun at one height. What a look leaves out
/// is as the rest of the file has it.
#[derive(Clone, Debug, PartialEq)]
pub struct Look {
    /// The height of the sun over the horizon, in degrees.
    pub sun_deg: f64,
    pub sun: [f64; 3],
    pub soft_light: [f64; 3],
    pub fog_colour: [f64; 3],
    pub top: Pull,
    pub zenith: Pull,
    pub horizon: Pull,
    /// The hue of the sun's light on the clouds.
    pub clouds: [f64; 3],
    pub stars: f64,
    /// How much dust the air holds (`[air] dust`).
    pub dust: f64,
    /// The share of its light that the moon gives, from 0 to 1.
    pub moon: f64,
    /// The share of their light that the area's lamps give.
    pub lamps: f64,
}

impl Day {
    pub(super) fn of(table: &super::Table, sky: &Sky) -> Result<Option<Day>, String> {
        let Some(keys) = Keys::of(table, "day")? else {
            return Ok(None);
        };
        if !sky.calculated {
            return Err("[day] needs `draw = \"calculated\"`".into());
        }
        if sky.lights.len() != 1 || sky.lights[0].moon {
            return Err("[day] needs one [[sun]] and no [[moon]]".into());
        }
        let mut day = Day {
            drawn_at: 12.0,
            start: 12.0,
            minutes_per_hour: 2.0,
            pole: [0.0; 3],
            moon: None,
            looks: Vec::new(),
        };
        keys.number("drawn_at", &mut day.drawn_at, 0.0..=HOURS)?;
        keys.number("start", &mut day.start, 0.0..=HOURS)?;
        keys.number("minutes_per_hour", &mut day.minutes_per_hour, 0.05..=60.0)?;
        day.pole = (keys.get("pole").and_then(numbers))
            .filter(|pole| DVec3::from_array(*pole).length_squared() > 1e-6)
            .ok_or("[day] has no `pole` with three numbers")?;
        if keys.get("moon").is_some() {
            let own = Keys::of(keys.table, "moon")?.ok_or("[day.moon] is empty")?;
            let mut moon = Moon {
                body: 0,
                colour: [0.2; 3],
            };
            let body = own.get("body").and_then(number).unwrap_or(1.0);
            if body < 1.0 || body as usize > sky.bodies.len() || body.fract() != 0.0 {
                return Err("[day.moon] `body` is not the number of a [[body]]".into());
            }
            moon.body = body as usize - 1;
            own.colour("colour", &mut moon.colour)?;
            own.done()?;
            day.moon = Some(moon);
        }
        keys.get("look");
        keys.done()?;
        for entry in tables(keys.table, "look")? {
            day.looks.push(look(entry, sky)?);
        }
        if !day.looks.is_sorted_by(|a, b| a.sun_deg < b.sun_deg) {
            return Err("the [[day.look]] entries do not go from a low sun to a high one".into());
        }
        Ok(Some(day))
    }

    /// The hour after `seconds` of the game's clock.
    pub fn hour(&self, seconds: f64) -> f64 {
        (self.start + seconds / (60.0 * self.minutes_per_hour)).rem_euclid(HOURS)
    }

    /// How far the sky has turned at `hour` (game space).
    fn turn(&self, hour: f64) -> DQuat {
        let angle = (hour - self.drawn_at) / HOURS * std::f64::consts::TAU;
        DQuat::from_axis_angle(DVec3::from_array(self.pole).normalize(), -angle)
    }

    /// Where the sky has turned `toward` (game space) at `hour`.
    fn turned(&self, toward: [f64; 3], hour: f64) -> [f64; 3] {
        (self.turn(hour) * DVec3::from_array(toward).normalize()).to_array()
    }

    /// The colours with the sun at `sun_deg`.
    fn look(&self, sun_deg: f64) -> Option<Look> {
        let after = self.looks.partition_point(|look| look.sun_deg < sun_deg);
        let (Some(low), Some(high)) = (
            self.looks.get(after.saturating_sub(1)),
            self.looks.get(after).or(self.looks.last()),
        ) else {
            return None;
        };
        let wide = high.sun_deg - low.sun_deg;
        let t = if wide > 0.0 {
            ((sun_deg - low.sun_deg) / wide).clamp(0.0, 1.0)
        } else {
            0.0
        };
        Some(low.toward(high, t))
    }
}

fn look(table: &super::Table, sky: &Sky) -> Result<Look, String> {
    let keys = Keys::over(table, "[[day.look]]".into());
    let mut look = Look {
        sun_deg: f64::NAN,
        sun: sky.lights[0].colour,
        soft_light: sky.soft_light.unwrap_or([0.0; 3]),
        fog_colour: sky.fog_colour.unwrap_or([0.0; 3]),
        top: sky.top.clone(),
        zenith: sky.zenith.clone(),
        horizon: sky.horizon.clone(),
        clouds: (sky.clouds.as_ref())
            .and_then(|clouds| clouds.sun_colour)
            .unwrap_or([1.0; 3]),
        stars: sky.stars.brightness,
        dust: sky.air.dust,
        moon: 0.0,
        lamps: 1.0,
    };
    keys.number("sun_deg", &mut look.sun_deg, -90.0..=90.0)?;
    if look.sun_deg.is_nan() {
        return Err("a [[day.look]] has no `sun_deg`".into());
    }
    keys.colour("sun", &mut look.sun)?;
    keys.colour("soft_light", &mut look.soft_light)?;
    keys.colour("fog_colour", &mut look.fog_colour)?;
    keys.colour("top", &mut look.top.colour)?;
    keys.number("top_strength", &mut look.top.strength, 0.0..=1.0)?;
    keys.colour("zenith", &mut look.zenith.colour)?;
    keys.number("zenith_strength", &mut look.zenith.strength, 0.0..=1.0)?;
    keys.colour("horizon", &mut look.horizon.colour)?;
    keys.number("horizon_strength", &mut look.horizon.strength, 0.0..=1.0)?;
    keys.colour("clouds", &mut look.clouds)?;
    keys.number("stars", &mut look.stars, 0.0..=20.0)?;
    keys.number("dust", &mut look.dust, 0.0..=200.0)?;
    keys.number("moon", &mut look.moon, 0.0..=1.0)?;
    keys.number("lamps", &mut look.lamps, 0.0..=1.0)?;
    keys.done()?;
    Ok(look)
}

impl Look {
    fn toward(&self, other: &Look, t: f64) -> Look {
        let mix = |a: f64, b: f64| a + (b - a) * t;
        let colour = |a: [f64; 3], b: [f64; 3]| std::array::from_fn(|i| mix(a[i], b[i]));
        let pull = |a: &Pull, b: &Pull| Pull {
            colour: colour(a.colour, b.colour),
            strength: mix(a.strength, b.strength),
        };
        Look {
            sun_deg: mix(self.sun_deg, other.sun_deg),
            sun: colour(self.sun, other.sun),
            soft_light: colour(self.soft_light, other.soft_light),
            fog_colour: colour(self.fog_colour, other.fog_colour),
            top: pull(&self.top, &other.top),
            zenith: pull(&self.zenith, &other.zenith),
            horizon: pull(&self.horizon, &other.horizon),
            clouds: colour(self.clouds, other.clouds),
            stars: mix(self.stars, other.stars),
            dust: mix(self.dust, other.dust),
            moon: mix(self.moon, other.moon),
            lamps: mix(self.lamps, other.lamps),
        }
    }
}

impl Sky {
    /// The sky at `hour`, and the share of their light that the lamps then
    /// give. None for a sky without a day.
    pub fn at(&self, hour: f64) -> Option<(Sky, f64)> {
        let day = self.day.as_ref()?;
        let mut sky = self.clone();
        for body in &mut sky.bodies {
            body.toward = day.turned(body.toward, hour);
            body.lit_from = body.lit_from.map(|from| day.turned(from, hour));
        }
        sky.stars.turned = day.turn(hour).to_array();
        let sun = &mut sky.lights[0];
        sun.toward = day.turned(sun.toward, hour);
        let look = day.look(sun.toward[2].clamp(-1.0, 1.0).asin().to_degrees());
        if let Some(look) = &look {
            sun.colour = look.sun;
            sky.soft_light = sky.soft_light.map(|_| look.soft_light);
            sky.fog_colour = sky.fog_colour.map(|_| look.fog_colour);
            sky.top = look.top.clone();
            sky.zenith = look.zenith.clone();
            sky.horizon = look.horizon.clone();
            sky.stars.brightness = look.stars;
            sky.air.dust = look.dust;
            if let Some(clouds) = &mut sky.clouds {
                clouds.sun_colour = clouds.sun_colour.map(|_| look.clouds);
            }
        }
        if let Some(moon) = &day.moon {
            // The body draws the disc, so the light has none of its own.
            let share = look.as_ref().map_or(0.0, |look| look.moon);
            sky.lights.push(Light {
                toward: sky.bodies[moon.body].toward,
                // The colours are levels, so a share of the light is this
                // share of the level.
                colour: moon.colour.map(|part| part * share.powf(1.0 / 2.2)),
                moon: true,
                size_deg: 0.0,
                brightness: 0.0,
                disc_colour: None,
                halo: 0.0,
                halo_widths: 1.0,
                glow: 0.0,
                glow_widths: 1.0,
                stencil: None,
            });
        }
        Some((sky, look.map_or(1.0, |look| look.lamps)))
    }
}
