# Dantooine plan

The user asked on 30 December 2026 for the whole explorable area of Dantooine to become a showcase. Dantooine is the first planet after Taris. The player becomes a Jedi here, meets Juhani and finds the first Star Map. This page holds the plan for all areas. The page [Dantooine in the original game](dantooine.md) holds the research, and it decides what the planet looks like.

## The areas

The user decided on 30 December 2026 to start outside the Enclave, with the grass and the river. The round garden of the Enclave was begun before that and waits until the Enclave's turn.

| Order | Area | Module | What the player remembers |
| --- | --- | --- | --- |
| 1 | The grassland outside, which the game calls the Courtyard | `danm14aa` | Gold grass, the river, the bridge and the standing stones |
| 2 | The Jedi Enclave | `danm13` | The Ebon Hawk on its landing pad, the great trees, the Council and the training room |
| 3 | The Matale Grounds | `danm14ab` | The Matale estate and the waterfall |
| 4 | The Grove | `danm14ac` | Juhani in the ruins |
| 5 | The Sandral Grounds | `danm14ad` | The Sandral estate with the freighter on its roof |
| 6 | The Crystal Cave | `danm14ae` | Lightsaber crystals and the kinrath |
| 7 | The ruins | `danm15` | The ancient droid and the Star Map |
| 8 | The Sandral estate | `danm16` | The feud between the two families |

## The kjk team's work

The kjk team builds its own remaster of the Courtyard at the moment. Its newest commits of 28 and 29 December 2026 name the Courtyard's evening sky, its river, its far land and its hanging plants. The engine parts are public, and this project uses them. The files of the area itself are not public. The user knows this and wants our own version of the Courtyard first.

## What makes a showcase

The first version of Dantooine from December 2026 was compared with the trailer of the KOTOR Remake. Its faults decide the main work now.

| Fault of the first version | Answer in this version | System of the engine |
| --- | --- | --- |
| Trees had thin crowns with separate leaves. | Full crowns on the original's trunks and arms | `crowns/<module>.toml`, `grow-crown` |
| Ivy was a flat band on the wall. | Thick ivy that hangs over the roof edges and grows down the walls | `flora/<module>.hanging.toml` |
| The sky was a painted picture. | A calculated evening sky with real clouds, a low sun and both moons | `sky/<module>.toml` |
| The land had few layers of distance. | Hills, rivers, cliffs and mist beyond the edge of the area | `distance/<module>.toml` |
| Everything was equally bright. | One strong warm sun, cool shade, and light that has an order | A split bake (`docs/SPLIT-LIGHT.md`) |
| Paving, pebbles and grass had strong grain at every distance. | Quiet materials with large soft changes in tone | `ground/<module>.toml`, `[[built]]` materials |
| Things met the ground without a trace. | Fallen leaves, moss and dust in corners and along edges | Cover layers of the ground |

## Rules for all areas

- The sun stands low in the same place in all outdoor areas. Two moons stand opposite the sun.
- The grass is gold and brown with a few pink flowers. The trees have pale swollen trunks and few thick arms.
- Buildings have pale concrete, red slatted wood, tapered towers and green growth on their roofs.
- All areas share one set of materials, plants, trees, lamps and doors. A shared part is improved once and shows everywhere.
- The layout and the collision do not change. Characters are out of scope.
- The user sees one finished room before the rest of an area is built.

## Juhani's ruins in the Grove

Juhani calls the Grove the place of their dark power. While Juhani is there, the light around the ruins turns crimson and thick haze lies between the pillars. The look follows the Grove in the KOTOR Remake trailer.

- `tools/remaster/dantooine/moods/danm14ac.toml` holds the colours, the haze and the hour. `shared.py` adds it to the sky file of the Grove.
- `tools/remaster/dantooine/moods/danm14ac.hanging.toml` lets moss hang from the old trees.
- `tools/remaster/dantooine/grove.py` makes 15 old trees on the ridges and hills around the ruins. The original has only the great tree there. The new trees stand where the player cannot walk.

The pillars, the paving, the great tree and the ground keep their places.

These points were tested on 31 December 2026:

- The red fades to the normal hour over 14 seconds after Juhani dies. It also fades after Juhani is spared, once they have walked out of the Grove.
- A saved game from after Juhani's death loads with the normal light.
- A player cannot walk to any of the 15 new trees. The lowest branch over the ground that a player can walk on hangs 2.31 metres above it.
