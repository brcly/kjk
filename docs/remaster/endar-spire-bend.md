# The curved corridor of the Endar Spire

This is the brief and the result for the room `m01aa_10` in the area `end_m01aa`. It lies behind the north door of the transfer station and leads to the junction `m01aa_05a`. The original was measured first, from the game without mods. This file was written on 29 December 2026.

## Place and moment

The player leaves the transfer station and sees a quiet, bright corridor that turns left out of sight. Two Republic soldiers stand in the turn beside their dead. The junction with the next fight lies behind the turn.

## What the original shows

The corridor is about 22 metres long. It runs 9.4 metres north, turns 90 degrees to the west and runs 4.7 metres further. The middle of the turn has a radius of 4.975 metres. The section is the same as in the first corridor. The room has 3,639 triangles in 23 meshes.

These things must survive.

1. **The turn.** The deck, the red edges, the lamps and the ceiling all follow it, and the way on shows only after a few steps.
2. **The smooth inner wall.** It has no panels and no wall lamps in the turn.
3. **The panels of the outer wall.** They run through the whole turn. Two red stripes divide the lower wall.
4. **The two round lines of light.** They frame a plain red ceiling.
5. **The round door in the south.** It has pale walls with red fields beside it.

The scorch marks on the walls and on the deck are easy to lose.

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| The turn has straight segments. | Along the outer wall | Build smooth curves. |
| Outlines, slats, fins and joints are only painted. | Outer wall, close | Build them with real depth. |
| The pipes over the turn are a flat, blurred picture. | Overhead | Build pipes that follow the turn. |
| The grates are a stretched picture of slats. | The deck | Give them real bars and openings. |

## What must keep working

- The floor that the player can walk on does not change. The soldiers and the bodies keep their places.
- The door to the transfer station keeps its movement.
- The corridor meets the junction without a hole. The junction is still the original room.

## How to judge it

The corridor is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The turn shows segments, or a line of lamps has a step.
- The inner wall has panels, or the outer wall has none.
- The sky or black shows at the door or at the junction.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| From the south door | `43.86 68.6 .3 90 -3 75` |
| Back to the south door | `43.8 74.8 .3 -90 -3 75` |
| Into the turn | `43.6 75 .3 115 -4 75` |
| From the junction | `35.2 81.7 .3 0 -3 75` |
| Back out of the turn | `38.6 81.6 .3 -20 -4 75` |
| Along the outer wall | `42.6 80.4 .4 -45 2 80` |
| Outer wall | `41 78.5 .3 45 -5 80` |
| East wall | `43.8 72 .4 0 0 75` |
| West wall | `43.8 72 .4 180 0 75` |
| Overhead | `41.5 80 0 60 55 90` |
| The deck | `41.5 80 1.3 60 -55 90` |
| Into the junction | `37 81.7 .3 180 -3 75` |

## What was built

The command `tools/remaster/endar_spire/build.sh <folder>` builds this corridor together with the other finished rooms. Its shapes are in `bend.py`.

The branch has no parts of the first version for this room, so the first version is not its base. The walls, ribs, lamps, pipes and ceiling use the parts of the first corridor and the crossing. `bend.py` builds everything along a straight line and then bends it. It cuts long faces into 48 steps over the turn, so that they follow the curve. The panels of the outer wall are made in their true width, because that wall is longer than the middle line.

The wall round the south door and the bars of the grates are copies from the crossing. The deck uses the original's flat faces. The scorch marks are the original's too. They were moved 26 mm off the wall, because the new panels would cover them. The builder reads all original parts from the player's own game.

The lower wall in the turn has 3, 4 and 3 panels between its red stripes. The upper row has 16 panels and the row below it has 11.

## Checks

This table compares the pictures from the fixed cameras. The first number in each pair is the new corridor, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| From the south door | 113 and 115 | 28% and 22% |
| Back to the south door | 116 and 111 | 30% and 25% |
| Into the turn | 91 and 94 | 34% and 28% |
| From the junction | 88 and 89 | 37% and 34% |
| Back out of the turn | 83 and 90 | 39% and 30% |
| Along the outer wall | 88 and 89 | 41% and 34% |
| Outer wall | 79 and 86 | 39% and 31% |
| East wall | 128 and 127 | 22% and 13% |
| West wall | 131 and 127 | 21% and 14% |
| Overhead | 56 and 64 | 78% and 72% |
| The deck | 78 and 82 | 28% and 23% |
| Into the junction | 90 and 88 | 36% and 32% |

The room changed again on 30 December 2026. [The pass through the whole ship](endar-spire-pass.md) describes the changes, and the table above has the numbers after them.

These checks were made on 29 December 2026.

- The room was searched with 2.4 million test rays, together with the station and the original junction. In the west part, 181 of 666,000 rays leave through hairline slits where the outer wall meets the original junction. The original corridor has the same slits, and 184 rays leave there. Another 8 rays leave through the west part of the new corridor itself, and 155 do so in the original.
- The search found a real hole. The original's red ceiling reaches 1.10 metres into the junction, and the first build stopped at the end of the corridor. A slit of 7 mm over the south door was closed too.
- The south door opens, and the view through it is complete in both directions.
- The player walks through the whole turn into the junction. The end points are the same as in the original.
- Enhanced lighting shows the new room correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 2352 MiB of video memory in this area with all five new rooms.
- `kjk mod check` reports no warnings. The files of the other four rooms did not change.

The fight in the junction was not played, and no second person has reviewed the room.

## After the junction was built

The pipes got a paler paint together with the pipes of the junction, and the light was baked again. The mean brightness of the views changed by at most 3 of 255. The notes of the junction explain the pipes.

## Differences that are left

- The view overhead is 13% darker than the original's.
- The grates are darker than the original's.
- The round door is brighter than the original's. All rooms share this door.
- The red ceiling has only a few low plates. The original paints more lines there.
