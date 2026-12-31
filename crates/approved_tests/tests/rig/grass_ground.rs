//! The light of the grass on its ground (`game::grass_load::ground_light`):
//! a tuft over a mesh without a lightmap takes that mesh's glow, and every
//! other tuft takes the glow of the nearest such tuft, however far it is.
//!
//! Proposed 2026-12-30, awaiting approval. Built only with `--features
//! rig`, as it reads the game's library.

use asset_odyssey::grass::Tuft;
use asset_odyssey::model::{IDENTITY, MeshIr, ModelIr, NodeIr};
use kjk_game::grass_load::{ground_light, under_tufts};

/// A triangle about `at` with sides of about a metre.
fn patch(at: [f32; 3], self_illum: [f32; 3], lightmap: Option<&str>) -> MeshIr {
    let [x, y, z] = at;
    MeshIr {
        node: 0,
        positions: vec![[x - 0.5, y - 0.5, z], [x + 0.7, y - 0.5, z], [x - 0.5, y + 0.7, z]],
        normals: vec![[0.0, 0.0, 1.0]; 3],
        uv1: vec![[0.0; 2]; 3],
        uv2: vec![[0.0; 2]; 3],
        indices: vec![0, 1, 2],
        texture: Some("soil".into()),
        lightmap: lightmap.map(Into::into),
        transparency_hint: 0,
        skinned: false,
        shadow: false,
        self_illum,
        alpha: 1.0,
        ambient: [1.0; 3],
        diffuse: [1.0; 3],
        uv_scroll: None,
        dangly: None,
        referenced: false,
        skin: None,
    }
}

fn room(meshes: Vec<MeshIr>) -> ModelIr {
    ModelIr {
        id: 0,
        name: "room".into(),
        supermodel: None,
        nodes: vec![NodeIr {
            name: "room".into(),
            parent: None,
            translation: [0.0; 3],
            rotation: [0.0, 0.0, 0.0, 1.0],
            world: IDENTITY,
            animated: false,
        }],
        meshes,
        lights: Vec::new(),
        emitters: Vec::new(),
        animations: Vec::new(),
        animation_scale: 1.0,
        affected_by_fog: false,
        refusals: Vec::new(),
        folded: Vec::new(),
    }
}

fn tuft(position: [f32; 3]) -> Tuft {
    Tuft {
        position,
        yaw: 0.0,
        variant: 0,
        size: 1.0,
        lightmap_uv: [0.0; 2],
        up: 1.0,
        normal: [0.0, 0.0, 1.0],
    }
}

/// Numbers from 0 to 1 that look random and are the same on every run.
fn drawn(seed: &mut u32) -> f32 {
    *seed = seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
    (*seed >> 8) as f32 / (1 << 24) as f32
}

#[test]
fn a_tuft_takes_the_light_of_the_nearest_unlit_ground() {
    let mut seed = 7;
    // Unlit patches, each with its own glow: some spread over the room, some
    // crowded in a corner, and two at the same distance from the last tuft.
    let mut places: Vec<[f32; 3]> = (0..400)
        .map(|i| {
            let wide = if i % 2 == 0 { 400.0 } else { 9.0 };
            [0, 1, 2].map(|axis| drawn(&mut seed) * if axis == 2 { 8.0 } else { wide })
        })
        .collect();
    places.extend([[900.0, 0.0, 0.0], [920.0, 0.0, 0.0]]);
    let mut meshes: Vec<MeshIr> = (places.iter().enumerate())
        .map(|(i, at)| patch(*at, [i as f32 / 1000.0, 0.0, 0.5], None))
        .collect();
    let lit = [910.0, 0.0, 0.0];
    meshes.push(patch(lit, [0.9; 3], Some("room_lm0")));

    let mut tufts: Vec<Tuft> = places.iter().map(|at| tuft(*at)).collect();
    let owners = tufts.len();
    // Tufts over no ground at all, far above the patches.
    tufts.extend((0..2000).map(|_| {
        tuft([drawn(&mut seed) * 500.0 - 50.0, drawn(&mut seed) * 500.0 - 50.0, 40.0])
    }));
    tufts.push(tuft(lit));

    let ir = room(meshes);
    let under = under_tufts(&ir, &ir.meshes, [0.0; 3], &tufts);
    let light = ground_light(&ir.meshes, &tufts, &under);
    assert_eq!(light.len(), tufts.len());
    let apart = |a: [f32; 3], b: [f32; 3]| glam::Vec3::from(a).distance_squared(b.into());
    for (i, own) in light.iter().enumerate().skip(owners) {
        let at = tufts[i].position;
        // The first of those as near.
        let nearest = (0..owners)
            .min_by(|&a, &b| {
                apart(at, tufts[a].position).total_cmp(&apart(at, tufts[b].position)).then(a.cmp(&b))
            })
            .unwrap();
        assert_eq!(*own, light[nearest], "tuft {i} at {at:?}");
    }
    assert_eq!(light[tufts.len() - 1], [0.4, 0.0, 0.5]);
}

#[test]
fn without_unlit_ground_the_light_is_full() {
    let ir = room(vec![patch([0.0; 3], [0.2; 3], Some("room_lm0"))]);
    let tufts = [tuft([0.0; 3]), tuft([50.0, 0.0, 0.0])];
    let under = under_tufts(&ir, &ir.meshes, [0.0; 3], &tufts);
    assert_eq!(ground_light(&ir.meshes, &tufts, &under), [[1.0; 3]; 2]);
}
