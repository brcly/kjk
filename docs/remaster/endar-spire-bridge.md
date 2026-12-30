# The bridge of the Endar Spire

This is the brief for the room `m01aa_07a` in the area `end_m01aa`. The room is the bridge of the ship. It lies behind the north door of the hall `m01aa_06a`. The original was measured first, from the game without mods. This file was written on 29 December 2026.

## Place and moment

The player and Trask fight their way onto the bridge. Dead crew members lie between the desks, and Republic soldiers fight the Sith. Trask says that Bastila is not here, and that she must have left for the escape pods. The way on is the second round door, on the east side of the south wall. A turbolift shaft in the middle of the south end separates the two doors.

## What the original shows

The room is 29 metres long from the doors in the south to the front window in the north. It is 20 metres wide at the doors and 11 metres wide at the front. It has 17,464 triangles in 74 meshes, and it is much darker than the corridors.

These things must survive.

1. **The view to the front window.** The player looks past two pale round frames, between two rows of desks, at the planet Taris and the stars.
2. **The star charts.** A large amber drawing of circles and lines floats in front of the wall on each side of the south end.
3. **The desks with amber screens.** They run along both sides under long round windows. Bright white strips lie between the control panels.
4. **The middle line.** A long desk with four posts stands behind a low step. In front of it, two pits with amber screens are sunk into the deck.
5. **The dark pads on the deck.** Dark brown plates with cut corners lie on the blue-grey deck.
6. **The ribbed ceiling.** Bent ribs, pipes and slotted boxes run to the front. Red beams mark the two round frames.

## The first version of this room

The first version is on the branch `kotor-remaster`. Its desks, chairs, pits, round frames, windows and ceiling follow the original closely and have real depth, so they are the base. These parts have faults.

| Fault | Change |
| --- | --- |
| Black glass covers the amber screens of the desks along both sides. | Make the glass clear. |
| The lamps in the round frames are dark. | Let them shine again. |
| A sixth of the visible surfaces are still the original's, with its pictures of 256 dots. | Keep the shapes and give them the new paints. |
| The deck, the beams and the ribs are too brown. | Mix the paints again from the colours of this room. |
| The light is much darker than the original's. | Place a light for every visible lamp and measure against the original. |
| Shadows have edges of 10 centimetres. | Share the light between several light textures. |

## What must keep working

- The floor that the player can walk on does not change. The fighters and the bodies keep their places.
- Both round doors open. Their doorways join the hall and the room `m01aa_08c` without a hole.
- The planet, the stars and the fighters outside stay visible through all windows.

## How to judge it

The bridge is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The room is as bright as the corridors. The amber screens and the white strips must stand out.
- A round frame or a window shows straight segments.
- The deck looks brown or black, and not blue-grey.
- Black or the sky shows at a join.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| Over the middle desk | `34.1 144 1.6 90 -5 80` |
| To the front window | `34.1 151 1.6 90 -3 80` |
| Back from the front | `34.1 163 1.6 -90 -5 80` |
| Back to the doors | `34.1 152 2.4 -90 -15 80` |
| To the east side | `30 151 1.6 0 -5 80` |
| To the west side | `38.5 151 1.6 180 -5 80` |
| The east star chart | `36.5 140 1.6 0 -3 80` |
| The west star chart | `32 140 1.6 180 -3 80` |
| The ceiling of the middle | `36.3 146 1.6 90 40 95` |
| The ceiling of the front | `34.1 157 .3 90 50 95` |
| A pit and the east desks | `34.1 156 1.6 45 -20 80` |
| The west door | `31 142.5 1.6 -70 -3 80` |
| The front desks | `34.1 158 1.6 90 0 70` |
| Across from the west | `30.5 148 1.6 60 -10 80` |
| In from the west door | `29.6 138.5 1.6 60 -3 80` |
| The deck of the front | `36.4 154 2.2 110 -40 80` |

## How it is built

`bridge.py` makes the room. The desks, the chairs, the pits, the round frames, the windows and the ribs come from the first version. They are stored in `carried/bridge.npz`. Flat faces that the first version had left alone keep the original's shape and get new paints. The four amber screens and the tubes of the tall lamps are drawn by a program.

The room has three light textures. They meet at the two round frames.

## Result

This table compares the pictures from the fixed cameras. The first number in each pair is the new bridge, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| Over the middle desk | 49 and 54 | 74% and 67% |
| To the front window | 58 and 66 | 64% and 54% |
| Back from the front | 52 and 55 | 70% and 62% |
| Back to the doors | 50 and 48 | 74% and 76% |
| To the east side | 51 and 52 | 73% and 66% |
| To the west side | 52 and 55 | 71% and 62% |
| The east star chart | 56 and 53 | 67% and 71% |
| The west star chart | 57 and 55 | 67% and 68% |
| The ceiling of the middle | 50 and 43 | 71% and 77% |
| The ceiling of the front | 50 and 57 | 68% and 60% |
| A pit and the east desks | 52 and 44 | 69% and 72% |
| The west door | 52 and 51 | 70% and 71% |
| The front desks | 47 and 49 | 75% and 69% |
| Across from the west | 48 and 57 | 76% and 59% |
| In from the west door | 37 and 39 | 90% and 79% |
| The deck of the front | 54 and 51 | 69% and 68% |

The room changed again on 30 December 2026. [The pass through the whole ship](endar-spire-pass.md) describes the changes, and the table above has the numbers after them.

These checks were made on 29 December 2026.

- The bridge was searched with 3.2 million test rays, together with the hall and the original room behind the east door. 580 rays leave through slits in or at the bridge. In the original, 2,977 rays leave. Rays that start inside a round frame or a desk do not count.
- `kjk playthrough` played the story of the Endar Spire from the crew quarters to Taris with the mod. All 55 goals were met. Both doors of the bridge opened.
- The player was walked from the west door and from the middle. The player stops at the same places as in the original.
- Enhanced lighting shows the bridge correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 2753 MiB of video memory.
- `kjk mod check` reports no warnings.
- The hall now leaves the far half of its north doorway to the bridge. It was photographed again from its 14 fixed cameras, and its brightness did not change by more than 3 points.

The playthrough runs without pictures. Nobody has looked through the open doors or at the fight yet, because the door to the hall stays locked outside the story. No second person has reviewed the room.

## Corrections after the first look

- The ceiling beside each star chart glowed orange. The bake gives every glowing surface without a rule a light of its own colour, and the charts are such surfaces. `DARKENED` in `bridge.py` now switches that light off.
- The round doors were too beige. Their paint is neutral grey now. All rooms use the same doors, so the doors of six rooms were photographed again and compared with the original.
- The backs of the chairs are olive grey now.
- The lamps were balanced again. The view to the front window was 13% darker than the original, and is 8% darker now. The view back to the doors was 23% brighter, and is 13% brighter now.
- The deck shows its signs as broad pale shapes. They lie where the original has them. The original makes them pale by reflecting more light there.

## Differences that are left

- The view of the pit and the east desks is 19% brighter than the original's, because the deck there gets more light. The ceiling of the middle is 16% brighter.
- The view across from the west is 15% darker, the ceiling of the front is 13% darker, and the view to the front window is 12% darker.
- The walls beside the star charts are grey green. The original's are a stronger green.
- The pressed panels on those walls are smaller than the original's.
