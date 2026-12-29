# The north corridor of the Endar Spire

This is the brief and the result for the room `m01aa_06b` in the area `end_m01aa`, and for the damaged door `dor_lhr02`. The corridor leads north from the junction `m01aa_05a`. The original was measured first, from the game without mods. This file was written on 29 December 2026.

## Place and moment

The player leaves the junction and walks up a slope. Many lamps have failed in the south half, and a Republic soldier fights a Sith trooper there with swords. Bodies lie on the deck. The north half is bright, and a round door closes its end.

## What the original shows

The corridor is 18.9 metres long. Its floor and its ceiling climb by 1.24 metres on the way. The original is a level corridor whose points were pushed up, so the ribs and lamps stay upright. The section of the walls is the same as in the first corridor. The room has 2,573 triangles in 20 meshes.

These things must survive.

1. **The climb.** The bright door stands higher than the player who enters.
2. **The dark south half.** Its deck is nearly black. Its wall lamps and four small rib lamps are a dull yellow.
3. **The black lamp housings.** They stand where the light has failed. The two tall lamps of the second rib still glow in black frames.
4. **The bright north end.** The round door stands between pale walls with red fields, and four dark plates lie on the deck in front of it.
5. **The four openings in the ceiling.** Dark pipes run past them on both sides.

The damaged door has these marks. The lower half of its red band has fallen, and the upper half has slipped. Two dark columns with sunken fields show behind it. Shots have torn a large hole into the lower left field and a smaller one into the upper right field. Soot surrounds the orange screen.

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| Outlines, slats and joints are only painted. | The walls beside a rib | Build them with real depth. |
| The pipes are a flat, blurred picture. | Overhead | Build pipes with real depth. |
| The grates are a stretched picture of slats. | The deck | Give them real bars and openings. |
| The holes in the damaged door are a flat picture. | The damaged door | Build holes with torn edges and pipes behind them. |

## What must keep working

- The floor that the player can walk on does not change. The fighters and the bodies keep their places.
- The north door opens. The damaged door stays shut.
- The room meets the junction and the room behind the door without a hole.

## How to judge it

The corridor is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The south half is as bright as the north half.
- A part floats over the sloping deck or sinks into it.
- The sky or black shows at a join.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| Out of the junction | `28.64 88 .3 90 -3 75` |
| Towards the north door | `28.64 97 .3 90 -3 75` |
| From the north door | `28.64 104 .3 -90 -3 75` |
| Back to the junction | `28.64 94 .3 -90 -3 75` |
| East wall in the south | `28.64 93.5 .4 0 0 75` |
| West wall in the south | `28.64 93.5 .4 180 0 75` |
| East wall in the north | `28.64 100.5 .4 0 0 75` |
| West wall in the north | `28.64 100.5 .4 180 0 75` |
| Overhead | `28.64 96 0 90 50 90` |
| The deck | `28.64 95 1.4 90 -55 95` |
| The north door | `28.64 103.6 .3 90 0 70` |
| Beside the north door | `27 103 .3 60 -5 75` |
| The damaged door | `29.2 70.2 .1 -90 0 60` |

## What was built

The command `tools/remaster/endar_spire/build.sh <folder>` builds the corridor together with the other finished rooms. Its own shapes are in `north.py`. The damaged door is in `broken.py`. The parts that all straight corridors share are in the new file `straight.py`, and the junction uses them too.

The first version of the remaster had no parts for this room. The builder makes a level corridor from the walls, ribs, lamps and ceiling of the first corridor. At the end it pushes every point up along the slope, as the original does. The round door and the wall round it stay level. The four dark plates in front of the door follow the slope.

The lamps that are out have dull yellow glass with a weak glow. Soft dark layers lie over the deck and over the walls of the south half. Their strength was measured on the original.

The damaged door is the new round door, turned round. The two halves of its red band were moved to the places that they have in the original. The two dark columns, the holes, the pipes behind the holes and the soot are new shapes and paints. A black plate in the middle of the door closes every gap.

## Checks

This table compares the pictures from the first ten cameras. The first number in each pair is the new corridor, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| Out of the junction | 45 and 50 | 81% and 71% |
| Towards the north door | 113 and 111 | 22% and 16% |
| From the north door | 110 and 105 | 27% and 23% |
| Back to the junction | 64 and 65 | 62% and 54% |
| East wall in the south | 70 and 73 | 59% and 50% |
| West wall in the south | 52 and 58 | 73% and 61% |
| East wall in the north | 114 and 112 | 26% and 20% |
| West wall in the north | 102 and 103 | 39% and 28% |
| Overhead | 103 and 101 | 35% and 27% |
| The deck | 79 and 93 | 33% and 17% |

These checks were made on 29 December 2026.

- The corridor was searched with 5.1 million test rays, together with its neighbours. 59 rays that start above the deck leave through hairline slits. In the original, 275 rays leave.
- `kjk playthrough` played the story of the Endar Spire from the crew quarters to Taris with the mod. All 55 goals were met, which includes the fights and the north door. The game without the mod gave the same result.
- The player walks up the slope and stops at the same places as in the original.
- Enhanced lighting shows the new room correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 2439 MiB of video memory in this area with all seven new rooms.
- `kjk mod check` reports no warnings. The files of the five finished rooms before the junction did not change. The junction was built again from the shared parts, and its brightness changed by 3 of 255 at most.

The playthrough runs without pictures, so nobody has looked at a fight in this room yet. No second person has reviewed the room.

## Changes made later

These three changes were made on 29 December 2026, together with the west corridor.

- The round doors had ragged patches of light near their top edge when Shadows was set to Ultra. The engine traces the shadows of three lamps for each pixel. It chose them by the fine relief of the surface, so neighbouring pixels chose different lamps. It now chooses them by the smooth surface. The shadow of a lamp also fades in as the lamp comes near to being chosen.
- The paints of the damaged door are lighter, because the door was about 37% too dark.
- The wall round the north door now has the ring of lamps in its doorway.

## Differences that are left

- The soldier and the trooper in the dark half are much darker than in the original. The original lights people there with lamps that do not light the room. Switching those lamps on again made the walls blue and did not make the people brighter.
- The view of the deck is 15% darker than the original's.
- The holes in the damaged door show straight pipes. The original's picture has more broken pieces.

The room behind the north door was the original room when these pictures were taken. It is remade now, and `endar-spire-hall.md` describes it. The doorway between the two rooms changed with it.
