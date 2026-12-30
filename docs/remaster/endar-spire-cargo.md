# The cargo hall of the Endar Spire

This is the brief and the result for the room `m01ab_10a` in the area `end_m01ab`. The original was measured first, from the game without mods. This file was written on 30 December 2026.

## Place and moment

The hall lies between the arm of the starboard corridor and the power hall. Sith soldiers wait behind the crates.

## What the original shows

The hall is a copy of the transfer station `m01aa_04a`. It has three windows in the east wall and seven crates in other places. The original has 7,008 triangles in 43 meshes.

These things must survive.

1. **The three red arches.** They divide the hall into bays.
2. **The three windows.** Lamps stand under each window, and stars show behind the glass.
3. **The seven crates.** They are cover in the fight and keep their places.
4. **The lockers in the west wall.** They have a line of lamps above them.

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| The arches have corners. | In from the north door | Smooth curves. |
| The crates are boxes with painted edges. | From above in the north | The crates of the transfer station, which have real edges and fields. |
| The frames of the windows are flat. | The windows from near | Deep frames with a round edge. |

## What must keep working

- The floor that the player can walk on does not change.
- Both doors open.
- The footlocker in the south-west stays where it is.

## How to judge it

The room is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The sky or black shows at a join.
- A crate stands inside a wall or another crate.
- The windows look like screens.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| In from the north door | `77 79.5 1.6 -80 -5 85` |
| Back from the south door | `79.6 66.5 1.6 95 -5 85` |
| The windows | `74 73 1.7 0 -8 85` |
| The west side | `82.6 73 1.7 180 -8 85` |
| Overhead | `76.6 70 1.2 80 45 95` |
| From above in the north | `76 76.5 2.6 -50 -40 90` |
| To the south-west | `80.6 77.5 1.6 -130 -8 80` |
| To the north-east | `76 68 1.6 50 -8 80` |
| The south end | `78.1 76.6 1.6 -90 0 70` |
| The north end | `78.1 69 1.6 90 0 70` |
| The west wall | `76.5 72 1.2 160 -10 70` |
| The windows from near | `80 74 1.2 0 -10 70` |
| The deck | `78.2 73 2.4 -90 -70 80` |
| The ceiling of the middle | `78.2 73 1.2 90 70 85` |
| The north door | `76.9 78.5 1.6 100 0 80` |
| The south door | `79.6 67.5 1.6 -90 0 80` |

## How it is built

`cargo.py` takes the arches, the ceiling, the lockers and both ends from `station.py`. The windows and their lamps come from the first version of the remaster and lie in `carried/cargo.npz`. The crates come from `crate.py`.

## Changes outside this room

`station.py` has a new part for this hall and the power hall. Red faces close the holes behind the upper corners of the bays.

## Result

This table compares the pictures from the fixed cameras. The first number in each pair is the new room, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| In from the north door | 95 and 95 | 30% and 22% |
| Back from the south door | 101 and 97 | 20% and 23% |
| The windows | 103 and 97 | 26% and 24% |
| The west side | 102 and 97 | 24% and 22% |
| Overhead | 121 and 117 | 16% and 11% |
| From above in the north | 84 and 87 | 32% and 29% |
| To the south-west | 99 and 95 | 29% and 27% |
| To the north-east | 98 and 93 | 28% and 30% |
| The south end | 102 and 105 | 31% and 26% |
| The north end | 105 and 108 | 30% and 23% |
| The west wall | 93 and 106 | 34% and 26% |
| The windows from near | 79 and 85 | 47% and 42% |
| The deck | 86 and 82 | 39% and 45% |
| The ceiling of the middle | 146 and 144 | 11% and 8% |
| The north door | 97 and 99 | 28% and 20% |
| The south door | 86 and 88 | 40% and 32% |

These checks were made on 30 December 2026.

- The room was searched with 248,500 test rays while its doors were closed. No ray leaves the room.
- `kjk playthrough` played the story of the Endar Spire from the crew quarters to Taris with the mod. All 55 goals were met. The route goes through all doors of this part of the ship that open.
- Both doors were photographed from both sides, closed and open. The view through them shows no gap.
- The player was walked against the walls in eleven places of the area `end_m01ab`. The player stops within 12 centimetres of the place where the original stops.
- Enhanced lighting shows the room correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 1824 MiB of video memory.
- `kjk mod check` reports no warnings.

No second person has reviewed the room.

## Differences that are left

- The west wall is 12% darker than the original's.
- The lines of lamps have small green marks.
- The picture in the ceiling over the windows shows larger plates than the original's.
