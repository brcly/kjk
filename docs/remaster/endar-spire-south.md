# The corridor south of the last stand on the Endar Spire

This is the brief and the result for the room `m01aa_08b` in the area `end_m01aa`. The corridor lies south of the room of Trask's last stand, `m01aa_08a`. The original was measured first, from the game without mods. This file was written on 29 December 2026.

## Place and moment

Darth Bandon waits in this corridor. The player sees it only through the north door, during the scene in which Trask runs in. The damaged door in the south never opens.

## What the original shows

The corridor has the same walls, ribs and lamps as the corridor `m01aa_08c` beside the bridge, moved by 5 centimetres to the east and 22 centimetres to the south. The room has 1,744 triangles in 18 meshes.

These things must survive.

1. **The two fallen red plates.** They lie bent on the deck. One corner of each stands up.
2. **The perforated ceiling plates.** Two pale plates with large black holes take the place of the openings with pipes.
3. **The damaged south door.** Its red part is torn away.
4. **The grey beams.** The long beams beside the ceiling are grey here, and not nearly white as in `m01aa_08c`.
5. **The plain walls beside the doors.** The lower red fields and the dark mats of the other corridors are missing.

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| The holes in the ceiling plates are only painted. | A ceiling plate | Cut real holes. |
| The fallen plates are sheets without thickness, and their bends are sharp. | The northern fallen plate | Plates 18 millimetres thick with smooth bends. |
| Outlines, pipes and grates are flat pictures. | The east wall and the grate | The parts of `east.py`, which have real depth. |

## What must keep working

- The floor that the player can walk on does not change. The scene keeps its places.
- The north door opens.
- The room meets the room of the last stand without a hole.

## How to judge it

The corridor is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The fallen plates look like cloth, or cut through the deck.
- The doors look blue.
- The sky or black shows at a join.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| From the north door | `42.28 108.2 1.6 -90 -3 75` |
| From the south door | `42.28 101.6 1.6 90 -3 75` |
| The east wall | `40.7 104.3 1.6 0 0 80` |
| The west wall | `43.8 104.3 1.6 180 0 80` |
| Overhead | `42.28 104.3 .3 90 60 95` |
| The deck | `42.28 102.4 2.7 90 -55 95` |
| The south door | `42.28 102.2 1.6 -90 0 70` |
| The north door | `42.28 106.4 1.6 90 0 70` |
| The south-east corner | `43.7 101.8 1.4 -20 5 80` |
| The north-west corner | `40.7 106.8 1.4 160 5 80` |
| The grate and a fallen plate | `43.2 104.3 1.2 25 -25 70` |
| A ceiling plate | `42.28 104.3 1.4 -60 20 80` |
| The southern fallen plate | `42.28 103.2 2.4 -90 -50 80` |
| The northern fallen plate | `42.28 106.6 2.4 -90 -60 80` |
| The deck in front of the south door | `42.28 104.6 1.2 -90 -25 60` |
| A ceiling plate from below | `42.28 104.3 1.0 90 75 80` |

## How it is built

`south.py` takes the walls, lamps, pipes and grates of `east.py` and moves them by `SHIFT`. It adds the ceiling plates and the fallen plates. The room has its own paints for the walls, the beams, the ceiling plates, the fallen plates and the deck.

The bake never makes lamps weaker than half of what the builder gives. The lamps of `east.py` reach that limit here, and then `LEVEL` has no effect. `south.py` halves them first, so that `LEVEL` works.

A plate under the north doorway closes a slit between the halves of the two rooms. Stars were visible through it while the door was open.

## Changes outside this room

Two blue lamps of the original were still on in the frame of each door of `m01aa_08c`. `DARKENED` in `east.py` has two more circles, which switch them off. The brightness of its 12 views changed by at most 3 points.

Three amber lamps in the south of `m01aa_08a` coloured the north-west corner of this corridor through the wall, but only with ray tracing on. `laststand.py` gives them a cone now, which cuts the light behind them to a third. The wall behind the screens there also became greyer, as in the original.

## Result

This table compares the pictures from the fixed cameras. The first number in each pair is the new corridor, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| From the north door | 96 and 100 | 26% and 21% |
| From the south door | 91 and 99 | 33% and 25% |
| The east wall | 93 and 92 | 34% and 24% |
| The west wall | 94 and 92 | 34% and 25% |
| Overhead | 93 and 97 | 41% and 31% |
| The deck | 109 and 105 | 19% and 18% |
| The south door | 94 and 103 | 35% and 21% |
| The north door | 86 and 98 | 33% and 22% |
| The south-east corner | 118 and 107 | 20% and 19% |
| The north-west corner | 118 and 104 | 21% and 23% |
| The grate and a fallen plate | 101 and 93 | 29% and 26% |
| A ceiling plate | 92 and 90 | 40% and 31% |
| The southern fallen plate | 108 and 94 | 16% and 17% |
| The northern fallen plate | 109 and 100 | 13% and 12% |
| The deck in front of the south door | 106 and 94 | 15% and 14% |
| A ceiling plate from below | 66 and 75 | 65% and 52% |

The room changed again on 30 December 2026. [The pass through the whole ship](endar-spire-pass.md) describes the changes, and the table above has the numbers after them.

These checks were made on 29 December 2026.

- The corridor was searched with 546,000 test rays while its doors were closed. No ray leaves the new room. In the original, 1,456 of 588,000 rays leave.
- `kjk playthrough` played the story of the Endar Spire from the crew quarters to Taris with the mod. All 55 goals were met.
- Pictures were taken through the open north door from both sides. No hole shows.
- The player was walked in three directions. The player stops at the same places as in the original. After the last change only the walk to the south was repeated.
- Enhanced lighting shows the room correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 2805 MiB of video memory.
- `kjk mod check` reports no warnings.

No second person has reviewed the room.

## Differences that are left

- The north-west corner, the southern fallen plate and the deck in front of the south door are 13% or 14% brighter than the original's. The south-east corner is 10% brighter.
- The north door is 12% darker, and the ceiling plate from below is 13% darker.
- The fallen plates have dark, cloudy stains. The original shows small chips in the paint.
- The holes in the ceiling plates look dark grey and not black.
- A weak amber tint is left in the north-west corner while ray tracing is on.
