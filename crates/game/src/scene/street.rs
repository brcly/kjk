//! Ambient movement in the Upper City. Only bodies listed by the market
//! pack get a routine. Every pose is a function of the scene clock, so
//! stepping, pausing and seeking keep both sides of a conversation together.

use std::f32::consts::{FRAC_PI_2, PI};
use std::sync::Arc;

use asset_odyssey::anim::AnimationIr;
use bevy::prelude::*;

use super::{Animator, Placed, Transforms, unbound};

#[derive(Clone, Copy)]
enum Activity {
    Idle,
    Walk { start: f32, bridge: bool },
    Seated(f32),
    Chat(f32),
    Browse(f32),
    Serve,
}

pub struct Routine {
    phase: f32,
    activity: Activity,
    overlay: Option<Arc<AnimationIr>>,
}

impl Routine {
    pub(crate) fn new(
        action: &str,
        angle: f32,
        cue: f32,
        index: usize,
        mut load: impl FnMut(&str) -> Option<Arc<AnimationIr>>,
    ) -> Self {
        let (activity, overlay) = match action {
            "walk" | "cross" => (
                Activity::Walk {
                    start: angle,
                    bridge: action == "cross",
                },
                None,
            ),
            "browse" if (0.5..=3.).contains(&cue) => (Activity::Browse(cue), load("walk")),
            "serve" => (Activity::Serve, load("usecomplp")),
            "animloop01" => (Activity::Seated(cue), None),
            "listen" if cue != 0. => (Activity::Chat(cue), load("tlknorm")),
            _ => (Activity::Idle, None),
        };
        Self {
            phase: (index as f32 * 0.618_034).fract(),
            activity,
            overlay,
        }
    }

    pub(super) fn bind(&self, placed: &Placed, nodes: &[Entity]) -> Motion {
        let overlay = self.overlay.as_ref().and_then(|clip| {
            let mut tracks = unbound(&placed.ir, clip)?;
            if matches!(self.activity, Activity::Chat(_)) {
                // Keep the standing listener's footing as the arms gesture.
                let skeleton = &placed.ir.nodes;
                let chest = skeleton.iter().position(|n| n.name == "torsoupr_g")?;
                tracks.tracks.retain(|&(index, ..)| {
                    std::iter::successors(Some(index), |&i| skeleton[i].parent)
                        .take(skeleton.len())
                        .any(|i| i == chest)
                });
            }
            tracks.bind(nodes)
        });
        Motion {
            phase: self.phase,
            activity: self.activity,
            origin: Transform::from_translation(placed.offset.into())
                .with_rotation(Quat::from_rotation_z(placed.facing)),
            head: match self.activity {
                Activity::Seated(_) | Activity::Browse(_) | Activity::Serve => {
                    Joint::bind(placed, nodes, "headhook")
                }
                _ => None,
            },
            elbow: match self.activity {
                Activity::Seated(cue) if cue != 0. => Joint::bind(placed, nodes, "rforearm_g"),
                _ => None,
            },
            overlay,
        }
    }
}

#[derive(Component)]
pub(super) struct Motion {
    phase: f32,
    activity: Activity,
    origin: Transform,
    head: Option<Joint>,
    elbow: Option<Joint>,
    overlay: Option<Animator>,
}

// Resolve the parent chain once. Rotate in body space so the same nod or
// elbow lift works with different joint axes. Always start from this frame's
// clip (or the rest orientation for unkeyed joints), even when time is held.
struct Joint {
    node: Entity,
    parents: Vec<Entity>,
    rest: Quat,
}

impl Joint {
    fn bind(placed: &Placed, nodes: &[Entity], name: &str) -> Option<Self> {
        let skeleton = &placed.ir.nodes;
        let index = skeleton.iter().position(|n| n.name == name)?;
        let parents = std::iter::successors(skeleton[index].parent, |&i| skeleton[i].parent)
            .take(skeleton.len())
            .map(|i| nodes[i])
            .collect();
        Some(Self {
            node: nodes[index],
            parents,
            rest: Quat::from_array(skeleton[index].rotation),
        })
    }

    fn turn(&self, rotation: Quat, base: &Animator, transforms: &mut impl Transforms) {
        let mut frame = Quat::IDENTITY;
        for &parent in self.parents.iter().rev() {
            let Some(transform) = transforms.read(parent) else {
                return;
            };
            frame *= transform.rotation;
        }
        let keyed = base.bindings.iter().any(|&(node, ..)| node == self.node);
        transforms.set(self.node, |pose| Transform {
            rotation: frame.inverse()
                * rotation
                * frame
                * if keyed { pose.rotation } else { self.rest },
            ..*pose
        });
    }
}

fn ease(x: f32) -> f32 {
    let t = x.clamp(0., 1.);
    t * t * (3. - 2. * t)
}

// A pair shares a clock, with different lengths of speech and a quiet
// interval between turns. The local gesture clip keeps advancing.
fn speaking(cue: f32, seconds: f32) -> f32 {
    let group = cue.abs();
    let cycle = 13. + (group * 2.7) % 6.;
    let t = (seconds + group * 4.37).rem_euclid(cycle);
    let (start, end) = if cue > 0. {
        (0., cycle * 0.41)
    } else {
        (cycle * 0.45, cycle * 0.87)
    };
    ease((t - start) / 0.65) * ease((end - t) / 0.55)
}

impl Motion {
    pub(super) fn pose(
        &self,
        entity: Entity,
        base: &Animator,
        seconds: f32,
        transforms: &mut impl Transforms,
    ) {
        let phase = self.phase;
        if let Activity::Walk { start, bridge } = self.activity {
            // A bounded change of pace keeps neighbours in order even
            // after many laps. Drive footfalls by distance travelled.
            let beat = phase * 17.;
            let travel = seconds * 1.38 + 0.52 * (seconds * 0.38 + beat).sin();
            let drift = 0.17 * (seconds * 0.53 + beat).sin();
            let root = promenade(start, travel, drift, bridge);
            transforms.set(entity, |_| root);
            base.pose(
                (travel / 1.38 + phase * base.length()).rem_euclid(base.length()),
                transforms,
            );
            return;
        }

        let t = seconds * (0.90 + phase * 0.2);
        base.pose((t + phase * base.length()) % base.length(), transforms);
        match self.activity {
            Activity::Seated(cue) => {
                // A standing talk clip drops the hands through the bench.
                // Lift one forearm from the seated pose, keeping the hips,
                // legs and other hand planted throughout the exchange.
                let beat = t + phase * 12.;
                if let Some(elbow) = &self.elbow {
                    let lift = speaking(cue, seconds) * (0.74 + 0.24 * (beat * 3.4).sin());
                    elbow.turn(Quat::from_rotation_x(lift), base, transforms);
                }
                if let Some(head) = &self.head {
                    let nod = 0.13 + 0.055 * (beat * 3.).sin();
                    let glance = 0.14 * (beat * 0.9).sin();
                    head.turn(
                        Quat::from_rotation_z(glance) * Quat::from_rotation_x(nod),
                        base,
                        transforms,
                    );
                }
            }
            Activity::Chat(cue) => {
                let Some(overlay) = &self.overlay else { return };
                let at = (t + phase * overlay.length()) % overlay.length();
                overlay.pose_over(at, speaking(cue, seconds), transforms);
            }
            Activity::Serve => {
                // Alternate between greeting guests and working the register.
                // All offsets are local to the starting mark behind the bar.
                let beat = seconds.rem_euclid(14.);
                let till = ease((beat - 2.) / 1.2) * ease((9. - beat) / 1.2);
                let guest = ease((beat - 9.) / 1.3) * ease((14. - beat) / 1.3);
                let mut root = self.origin;
                root.translation += root.rotation * Vec3::X * (0.26 * guest - 0.24 * till);
                root.rotate_local_z(0.28 * till - 0.38 * guest);
                transforms.set(entity, |_| root);
                let reach = ease((beat - 3.) / 0.7) * ease((8. - beat) / 0.7);
                if let Some(overlay) = &self.overlay {
                    overlay.pose_over(t % overlay.length(), reach, transforms);
                }
                if let Some(head) = &self.head {
                    let glance = 0.23 * (1. - till) * (beat * 1.3).sin();
                    let tilt = -0.22 * reach + 0.05 * guest * (beat * 4.).sin();
                    head.turn(
                        Quat::from_rotation_z(glance) * Quat::from_rotation_x(tilt),
                        base,
                        transforms,
                    );
                }
            }
            Activity::Browse(distance) => {
                let Some(overlay) = &self.overlay else { return };
                let (root, stride, weight) = self.browse(distance, seconds);
                transforms.set(entity, |_| root);
                overlay.pose_over(stride * overlay.length(), weight, transforms);
                if let Some(head) = &self.head {
                    let glance = 0.32 * (t * 1.06).sin() * (1. - weight);
                    let tilt = -0.18 * (1. - weight);
                    head.turn(
                        Quat::from_rotation_z(glance) * Quat::from_rotation_x(tilt),
                        base,
                        transforms,
                    );
                }
            }
            _ => {}
        }
    }

    // Turn away from the display, take two steps, turn back and linger.
    // Mirror the trip on the way back. Local +Y faces the counter.
    fn browse(&self, distance: f32, seconds: f32) -> (Transform, f32, f32) {
        let leg = 7. + 3. * self.phase;
        let time = (seconds + 2. * leg * self.phase).rem_euclid(2. * leg);
        let outward = time < leg;
        let t = if outward { time } else { time - leg };
        let turn = ease(t / 0.52) * ease((2.24 - t) / 0.52);
        let stride = ((t - 0.42) / 1.40).clamp(0., 1.);
        let u = 0.5 * (stride + ease(stride));
        let position = if outward { u } else { 1. - u };
        let heading = if outward { -FRAC_PI_2 } else { FRAC_PI_2 };
        let mut root = self.origin;
        root.translation += root.rotation * Vec3::X * (position * distance);
        root.rotate_local_z(heading * turn);
        let weight = ease(t / 0.36) * ease((2.24 - t) / 0.36);
        (root, stride, weight)
    }
}

// Two counter-circulating lanes on the straightaways and semicircles.
// The signed start is measured in metres along the corresponding lane.
fn promenade(start: f32, travel: f32, drift: f32, bridge: bool) -> Transform {
    let direction = start.signum();
    // North loops between the deck lamps, inside the kiosk queues.
    let (center, straight, radius) = if bridge {
        (173.5, 75., 2.13 + 0.46 * direction)
    } else {
        (82., 22., 6.21 + 0.69 * direction)
    };
    let half = straight + radius * PI;
    let s = (start.abs() + direction * travel).rem_euclid(2. * half);
    let (v, k) = if s < half { (s, 1.0) } else { (s - half, -1.0) };
    let phi = ((v - straight) / radius).max(0.);
    let u = v.min(straight) - 0.5 * straight + (radius + drift) * phi.sin();
    let yaw = phi - k * direction * FRAC_PI_2;
    Transform::from_xyz(center + k * u, 97.5 - k * (radius + drift) * phi.cos(), 0.)
        .with_rotation(Quat::from_rotation_z(yaw))
}
