//! The random numbers that place the small life of an area
//! (`game_small_life::Dice`).
//!
//! Proposed 2026-12-31, awaiting approval. Built only with `--features
//! rig`, as it reads the game's library.

use game_small_life::Dice;

#[test]
fn dice_stay_between_zero_and_one() {
    let mut dice = Dice(7);
    let rolls: Vec<f32> = (0..10_000).map(|_| dice.roll()).collect();
    assert!(rolls.iter().all(|roll| (0.0..1.0).contains(roll)));
    let mean = rolls.iter().sum::<f32>() / rolls.len() as f32;
    assert!((mean - 0.5).abs() < 0.02);
}
