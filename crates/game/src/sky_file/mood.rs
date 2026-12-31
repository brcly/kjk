//! The mood of a place (`[mood]`): the light, the sky and the air change
//! together as the camera comes near, such as at a grove that the dark side
//! has taken.
//!
//! A mood is one more set of the day's colours ([`Look`]) and a denser air.
//! It changes the light itself and not the finished picture, so a lightsaber
//! keeps its own colour and lights the haze around it.

use super::day::Look;
use super::{Keys, Pull, Sky, number, numbers};

/// A place whose light and air change as the camera comes near.
#[derive(Clone, Debug, PartialEq)]
pub struct Mood {
    /// The middle of the place, in module coordinates.
    pub at: [f64; 3],
    /// The mood is whole within `inner` metres of the middle, and gone past
    /// `outer` metres.
    pub inner: f64,
    pub outer: f64,
    /// The tag of a creature. The mood lasts only while that creature lives
    /// and stands in the area.
    pub creature: Option<String>,
    /// How many seconds the mood takes to go when its creature is gone.
    pub fade_s: f64,
    /// The hour at which the area's sky stands still while the mood lasts.
    pub hour: Option<f64>,
    /// The colours in the middle of the place.
    pub look: Look,
    pub air: MoodAir,
}

/// The air in the middle of the place, for the fog grid.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct MoodAir {
    /// How dense the air is, per metre.
    pub density: f64,
    /// The height (the game's z) under which it is densest, and the metres in
    /// which it halves above that.
    pub floor: f64,
    pub halves_m: f64,
    /// How much the wind makes it waver, from 0 to 1.
    pub wisps: f64,
    /// How much of the sun's light it scatters.
    pub sun: f64,
    /// How far the sun's light spreads in the air, in degrees to each side.
    /// The edges of the shadows in the air are that soft.
    pub soft_deg: f64,
    /// The linear light that the air has without the sun.
    pub glow: [f64; 3],
    /// How much of what lies behind it the air hides, from 0 to 1.
    pub hides: f64,
}

impl Mood {
    pub(super) fn of(table: &super::Table, sky: &Sky) -> Result<Option<Mood>, String> {
        let Some(keys) = Keys::of(table, "mood")? else {
            return Ok(None);
        };
        if sky.day.is_none() {
            return Err("[mood] needs a [day]".into());
        }
        let at = (keys.get("at").and_then(numbers)).ok_or("[mood] has no `at` with three numbers")?;
        let (mut inner, mut outer, mut fade_s) = (30.0, 80.0, 15.0);
        keys.number("inner", &mut inner, 0.0..=1000.0)?;
        keys.number("outer", &mut outer, 1.0..=2000.0)?;
        if outer <= inner {
            return Err("[mood] `outer` is not over `inner`".into());
        }
        keys.number("fade_s", &mut fade_s, 0.1..=300.0)?;
        let creature = match keys.get("creature") {
            None => None,
            Some(item) => Some(
                (item.as_str().filter(|tag| !tag.is_empty()))
                    .ok_or("[mood] `creature` is not the tag of a creature")?
                    .to_owned(),
            ),
        };
        let hour = match keys.get("hour") {
            None => None,
            Some(item) => Some(
                (number(item).filter(|hour| (0.0..=super::day::HOURS).contains(hour)))
                    .ok_or("[mood] `hour` is not a number from 0 to 24")?,
            ),
        };
        let mut look = Look::of_file(sky);
        if let Some(own) = Keys::of(keys.table, "look")? {
            look.read(&own)?;
            own.done()?;
        }
        keys.get("look");
        let mut air = MoodAir {
            density: 0.01,
            floor: at[2],
            halves_m: 6.0,
            wisps: 0.6,
            sun: 1.0,
            soft_deg: 0.0,
            glow: [0.0; 3],
            hides: 1.0,
        };
        keys.get("air");
        if let Some(own) = Keys::of(keys.table, "air")? {
            own.number("density", &mut air.density, 0.0..=1.0)?;
            own.number("floor", &mut air.floor, -10_000.0..=10_000.0)?;
            own.number("halves_m", &mut air.halves_m, 0.1..=1000.0)?;
            own.number("wisps", &mut air.wisps, 0.0..=1.0)?;
            own.number("sun", &mut air.sun, 0.0..=50.0)?;
            own.number("soft_deg", &mut air.soft_deg, 0.0..=20.0)?;
            own.colour("glow", &mut air.glow)?;
            own.number("hides", &mut air.hides, 0.0..=1.0)?;
            own.done()?;
        }
        keys.done()?;
        Ok(Some(Mood {
            at,
            inner,
            outer,
            creature,
            fade_s,
            hour,
            look,
            air,
        }))
    }

    /// How much of the mood is felt `metres` from its middle, from 0 to 1.
    pub fn share(&self, metres: f64) -> f64 {
        let t = ((self.outer - metres) / (self.outer - self.inner)).clamp(0.0, 1.0);
        t * t * (3.0 - 2.0 * t)
    }
}

impl Look {
    /// The colours that the file has outside its `[day]`.
    pub(super) fn of_file(sky: &Sky) -> Look {
        Look {
            sun_deg: f64::NAN,
            sun: sky.lights.first().map_or([0.0; 3], |light| light.colour),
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
        }
    }

    /// Takes the colours that `keys` names.
    pub(super) fn read(&mut self, keys: &Keys) -> Result<(), String> {
        keys.colour("sun", &mut self.sun)?;
        keys.colour("soft_light", &mut self.soft_light)?;
        keys.colour("fog_colour", &mut self.fog_colour)?;
        let pull = |name: &str, own: &mut Pull| {
            keys.colour(name, &mut own.colour)?;
            keys.number(&format!("{name}_strength"), &mut own.strength, 0.0..=1.0)
        };
        pull("top", &mut self.top)?;
        pull("zenith", &mut self.zenith)?;
        pull("horizon", &mut self.horizon)?;
        keys.colour("clouds", &mut self.clouds)?;
        keys.number("stars", &mut self.stars, 0.0..=20.0)?;
        keys.number("dust", &mut self.dust, 0.0..=200.0)?;
        keys.number("moon", &mut self.moon, 0.0..=1.0)?;
        keys.number("lamps", &mut self.lamps, 0.0..=1.0)
    }
}
