# The west corridor of the Endar Spire

This is the brief and the result for the room `m01aa_09` in the area `end_m01aa`. The corridor leads west from the junction `m01aa_05a`, bends to the north and ends at a damaged door. The original was measured first, from the game without mods. This file was written on 29 December 2026.

## Place and moment

The player leaves the junction and meets three Sith soldiers in silver armour. A dead Republic soldier lies in the bend. Two wrecked droids lie in front of the door at the north end, and that door never opens. The windows of the west wall show the battle outside.

## What the original shows

The corridor has the same bend as the curved corridor `m01aa_10`, turned round by 180 degrees. The straight part north of the bend is 14.1 metres long, and the part towards the junction is 4.7 metres long. The section of the walls is the same as in the first corridor. The room has 4,868 triangles in 26 meshes.

These things must survive.

1. **The windows.** Twelve tall windows stand in the upper west wall, between the bend and the door. They follow the curve of the wall and show the stars.
2. **The long bend.** Its outer wall is one smooth, pale curve with a line of light, a red strip and two red stripes.
3. **The even, bright light.** Every lamp burns, and the walls have no burn marks.
4. **The damaged door.** It stands at the end of the corridor between pale walls with red fields. Four dark plates lie on the deck in front of it.
5. **The four openings in the ceiling.** Three of them lie in the long straight part, and one lies near the junction.

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| The window frames have hard corners and no seal. | Close to a window | Build frames with a rounded edge and a dark seal, and set the glass deep into them. |
| The outer wall of the bend is made of flat pieces. | Into the bend | Build a smooth curve. |
| Outlines, slats and joints are only painted. | The walls beside a rib | Build them with real depth. |
| The pipes and grates are flat, blurred pictures. | Overhead and on the deck | Build them with real depth. |

## What must keep working

- The floor that the player can walk on does not change. The soldiers, the body and the droids keep their places.
- The windows still show the stars and the shots of the battle.
- The damaged door stays shut.
- The room meets the junction without a hole.

## How to judge it

The corridor is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- A window shows black sheets, the back of a wall or a hole beside its frame.
- The bend shows corners or steps.
- The sky or black shows at a join.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| Out of the junction | `24 81.76 .3 180 -3 75` |
| Into the bend | `18.5 81.76 .3 165 -3 75` |
| Out of the bend to the north | `14.51 84 .3 90 -3 75` |
| Towards the damaged door | `14.51 93 .3 90 -3 75` |
| From the damaged door | `14.51 100 .3 -90 -3 75` |
| The windows | `14.51 93.7 .4 180 0 75` |
| The east wall | `14.51 93.7 .4 0 0 75` |
| The outer wall of the bend | `17 84.2 .4 225 0 75` |
| The inner wall of the bend | `14 80.5 .4 45 0 75` |
| Back to the junction | `18 81.76 .3 0 -3 75` |
| Overhead | `14.51 92 0 90 50 90` |
| The deck | `14.51 95 1.4 90 -55 95` |
| The damaged door | `14.51 99 .3 90 0 70` |
| Close to a window | `12.6 93.7 .7 180 5 60` |

## What was built

The command `tools/remaster/endar_spire/build.sh <folder>` builds the corridor together with the other finished rooms. Its own shapes are in `west.py`. The walls, ribs, lamps, pipes and grates come from `bend.py`, which builds the curved corridor `m01aa_10`. The builder turns them round by 180 degrees and gives them the lengths of this corridor.

The twelve windows have a rounded pale frame, a dark seal and a deep dark reveal. The glass and the dark hull outside the windows are the original's.

The stars are in the room `m01aa_07b`, which surrounds the whole ship. The original's picture of the stars was too soft to survive the smoothing of edges over time. The file `stars.py` paints a new picture with 11,400 small round stars that glow. The planet, the fighters and the clouds stay the original's. The new stars also show in the windows of the crew quarters.

The paints of the damaged door are now lighter, because the door was about 37% too dark in both of its places.

The engine had a fault that made the damaged door in this corridor too bright. The middle of the door stands 2 cm past the end of the original room. The engine therefore placed the door outside the ship, where it found no light for it, and used the flat light of the whole area. A model that stands up to 5 cm past the end of a room now belongs to that room.

## Checks

This table compares the pictures from the fixed cameras. The first number in each pair is the new corridor, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| Out of the junction | 97 and 104 | 28% and 22% |
| Into the bend | 95 and 93 | 26% and 24% |
| Out of the bend to the north | 114 and 105 | 24% and 21% |
| Towards the damaged door | 109 and 110 | 27% and 22% |
| From the damaged door | 119 and 114 | 24% and 21% |
| The windows | 114 and 111 | 32% and 26% |
| The east wall | 133 and 132 | 19% and 14% |
| The outer wall of the bend | 104 and 95 | 24% and 21% |
| The inner wall of the bend | 94 and 90 | 33% and 32% |
| Back to the junction | 103 and 106 | 32% and 22% |
| Overhead | 116 and 98 | 27% and 32% |
| The deck | 115 and 119 | 22% and 16% |
| The damaged door | 105 and 106 | 26% and 16% |
| Close to a window | 94 and 91 | 54% and 46% |

These checks were made on 29 December 2026.

- The corridor was searched with 3.9 million test rays, together with its neighbours. 105 rays leave through hairline slits in or at the corridor. In the original, 1,251 rays leave.
- `kjk playthrough` played the story of the Endar Spire from the crew quarters to Taris with the mod. All 55 goals were met.
- The player was walked through the long straight part and towards the bend. The player stops at the same places as in the original.
- Enhanced lighting shows the new room correctly with and without ray tracing. Classic lighting still shows the original room, but the damaged door was far too bright there. This was fixed later, and `endar-spire-hall.md` explains how.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 2257 MiB of video memory.
- The stars drift slowly in the original. Between two pictures the new stars change by about as much as the original's.
- `kjk mod check` reports no warnings. The files of the rooms `m01aa_01a`, `m01aa_02a`, `m01aa_03a`, `m01aa_04a`, `m01aa_05a` and `m01aa_10` did not change.

The playthrough runs without pictures, so nobody has looked at a fight in this room yet. No second person has reviewed the room.

## Differences that are left

- The view overhead is 18% brighter than the original's. The pale edge under the ceiling causes most of this.
- The pipes overhead look bluer than the original's.
- The damaged door is still 15% darker than in the original here, and 24% darker in the junction.
- The holes in the damaged door show straight pipes. The original's picture has more broken pieces.
