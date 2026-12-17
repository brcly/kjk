//! Small batches keep triangle order for equal hits and for laying marks.
//! The bounds only reject whole runs, the triangles still decide every hit.

use bevy::math::Vec3;

pub const RUN: usize = 32;

#[derive(Clone, Copy)]
pub struct Bounds {
    pub low: Vec3,
    pub high: Vec3,
}

impl Bounds {
    pub const EMPTY: Self = Self {
        low: Vec3::splat(f32::INFINITY),
        high: Vec3::splat(f32::NEG_INFINITY),
    };

    pub fn of([a, b, c]: [Vec3; 3]) -> Self {
        Self {
            low: a.min(b).min(c),
            high: a.max(b).max(c),
        }
    }

    pub fn include(&mut self, other: Self) {
        self.low = self.low.min(other.low);
        self.high = self.high.max(other.high);
    }

    pub fn overlaps(&self, least: Vec3, most: Vec3) -> bool {
        self.low.cmple(most).all() && self.high.cmpge(least).all()
    }
}
