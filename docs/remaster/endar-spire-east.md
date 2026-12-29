# The corridor east of the bridge on the Endar Spire

This is the brief and the result for the room `m01aa_08c` in the area `end_m01aa`. The corridor leads south from the east door of the bridge `m01aa_07a` to the room of Trask's last stand, `m01aa_08a`. The original was measured first, from the game without mods. This file was written on 29 December 2026.

## Place and moment

The bridge is lost, and Trask wants to reach the escape pods. The player and Trask walk through this corridor. In front of the south door the game stops them and starts a scene. The door opens, and Darth Bandon stands behind it. Trask runs in and locks the door. The corridor itself is empty.

## What the original shows

The corridor is straight and 9.4 metres long. It has the same section as the first corridor, with two ribs and two openings in the ceiling. The room has 2,178 triangles in 19 meshes.

These things must survive.

1. **The short, bright view.** The player sees the south door at once. Every lamp burns, and nothing is damaged.
2. **The large pale signs on the deck.** A pale strip with two circles leads to the door.
3. **The dull red.** The red fields beside the doors, the stripes on the walls and the kerbs are duller than in the first corridor.
4. **The dark pipes.** The pipes over the ceiling are nearly black, between bright pale edges.
5. **The amber glow.** A warm light lies on the east wall beside the south door. It is the only colour that differs between the two sides.

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| Outlines, vents and joints are only painted. | The east wall | Build them with real depth. |
| The pipes and grates are flat, blurred pictures. | Overhead and on the deck | Build them with real depth. |
| The doorways have straight segments. | The south door | Build a smooth, round doorway with separate lamps. |

## What must keep working

- The floor that the player can walk on does not change. The scene with Trask keeps its places.
- Both round doors open.
- The room meets the bridge and the room in the south without a hole.

## How to judge it

The corridor is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The deck shows no pale signs, or the signs look stronger than the walls.
- The pipes look blue.
- The sky or black shows at a join.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| From the north door | `39.56 134.6 1.6 -90 -3 75` |
| From the south door | `39.56 126.4 1.6 90 -3 75` |
| The east wall | `38 130.5 1.6 0 0 80` |
| The west wall | `41 130.5 1.6 180 0 80` |
| Overhead | `39.56 130.5 .3 90 60 95` |
| The deck | `39.56 128.6 2.7 90 -55 95` |
| The south door | `39.56 128.4 1.6 -90 0 70` |
| The north door | `39.56 132.6 1.6 90 0 70` |
| The amber corner | `41 128 1.4 -20 5 80` |
| The north-west corner | `38 133 1.4 160 5 80` |
| The grate | `40.5 130.5 1.2 25 -25 70` |
| An opening in the ceiling | `39.56 130.5 1.4 -60 20 80` |

## How it is built

`east.py` makes the room from the parts of `straight.py`. The walls, ribs, lamps, pipes and grates are the same as in the other corridors. The room has its own red, its own deck paint and two dark pipe paints.

The amber glow comes from a hidden lamp of the original, which stands behind the south wall. Two weak amber lights beside the door replace it.

`DARKENED` in `east.py` has 24 small circles. Larger circles would also turn off the lamps of the next room, which is still the original's. The far half of the south doorway ends inside the wall of that room for the same reason. When `m01aa_08a` is remade, `straight.door_end()` must be called with `both=False` there and here, and the change to the far half can go.

## Changes outside this room

- The red of all round doors is duller. It was (119, 44, 48) on the south door of this corridor and is about (108, 54, 62) now. The original has (125, 77, 87). The doors of six rooms were photographed again.
- A slit two to three centimetres wide lay under both doors of the bridge, where the two halves of a doorway meet. It would have shown black or the sky with the door open. Dark plates in `bridge.py` and `east.py` close it.

## Result

This table compares the pictures from the fixed cameras. The first number in each pair is the new corridor, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| From the north door | 106 and 111 | 25% and 19% |
| From the south door | 111 and 111 | 24% and 20% |
| The east wall | 117 and 115 | 25% and 19% |
| The west wall | 116 and 110 | 26% and 22% |
| Overhead | 115 and 109 | 33% and 25% |
| The deck | 115 and 116 | 20% and 16% |
| The south door | 104 and 102 | 23% and 21% |
| The north door | 101 and 100 | 24% and 21% |
| The amber corner | 122 and 111 | 25% and 24% |
| The north-west corner | 118 and 99 | 26% and 28% |
| The grate | 106 and 104 | 29% and 22% |
| An opening in the ceiling | 109 and 106 | 31% and 24% |

These checks were made on 29 December 2026.

- The corridor was searched with 810,000 test rays, together with the bridge and the original room in the south. 157 rays leave through slits at the corridor. In the original, 168 rays leave.
- `kjk playthrough` played the story of the Endar Spire from the crew quarters to Taris with the mod. All 55 goals were met. Both doors of the corridor opened.
- Pictures were taken through the open south door from both sides. No hole shows.
- The player was walked from the north door to the south door and against the east wall. The player stops at the same places as in the original.
- Enhanced lighting shows the corridor correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 2769 MiB of video memory.
- `kjk mod check` reports no warnings.
- The 16 views of the bridge did not change by more than 1 point.

The north door is locked outside the story, so nobody has looked through it while it is open. No second person has reviewed the room.

## Differences that are left

- The north-west corner is 19% brighter than the original's, and the amber corner is 10% brighter. The original has darker shadows on the walls beside the doors.
- The lower walls are about 11% brighter than the original's.
- The joints between the panels are darker and wider than the original's.
- The red of the doors is still a little stronger than the original's.
- The next room in the south is still the original's. It looks blue beside this corridor. The ring of lamps round the door is missing on its side.
