# The corridors of the Starboard Section of the Endar Spire

This is the brief and the result for the rooms `m01ab_09a` and `m01ab_09b` in the area `end_m01ab`. The original was measured first, from the game without mods. This file was written on 30 December 2026.

## Place and moment

The player enters this part of the ship through the door behind the bridge, after the last stand of Trask Ulgo. Carth Onasi speaks to the player over the communicator. The long corridor runs south to a damaged door that never opens. An arm leads east and south to the cargo hall.

## What the original shows

The corridors join copies of the curved corridor `m01aa_10` and of the round corners of the junction. The original room has 19,008 triangles in 68 meshes. The room `m01ab_09b` is only the frame of the west door. It has 40 triangles.

These things must survive.

1. **The dark stretch.** The lamps on the west side of the long corridor are out, and the walls and the deck there are nearly black.
2. **The large pale pipes.** Pairs of thick pipes run beside the ceiling and round every bend.
3. **The curved red ribs.** They cross the lower walls and carry a tall lamp.
4. **The burnt places.** Black marks of fire cover the deck.
5. **The damaged door.** It closes the south end.

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| The bends of the walls and pipes have corners. | Into the first bend | Smooth curves. |
| Pipes over the ceiling openings and outlines of panels are flat pictures. | Overhead in the dark part | Parts with real depth. |
| The marks of fire have square edges. | The deck from above | Soft edges. |

## What must keep working

- The floor that the player can walk on does not change.
- The west door and the door to the cargo hall open.
- The talk of Carth over the communicator keeps its places.

## How to judge it

The room is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The sky or black shows at a join.
- The dark stretch is as bright as the rest of the corridor.
- The doors look blue.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| In from the west door | `49 120.2 1.6 0 -3 80` |
| Into the first bend | `56.5 120.2 1.6 -10 -3 80` |
| Out of the long corridor to the north | `62.2 113 1.6 90 -3 80` |
| Down the long corridor | `62.2 112 1.6 -90 -3 80` |
| North in the dark part | `62.2 103 1.6 90 -3 80` |
| South in the dark part | `62.2 103 1.6 -90 -3 80` |
| Into the arm | `61.6 99.5 1.6 -45 -3 85` |
| North from the damaged door | `62.2 84 1.6 90 -3 80` |
| The damaged door | `62.2 86 1.6 -90 -3 80` |
| Into the arm from the west | `64 95.8 1.6 0 -3 80` |
| The bend of the arm | `71.5 95.8 1.6 -20 -3 80` |
| The south door of the arm | `76.9 91 1.6 -90 -3 80` |
| Back from the south door | `76.9 83.5 1.6 90 -3 80` |
| Overhead in the dark part | `62.2 100 .3 90 60 95` |
| Back to the long corridor | `66 95.8 1.6 180 -3 80` |
| The deck from above | `62.2 100 2.7 -90 -50 95` |

## How it is built

`starboard.py` builds the long corridor in the space of `bend.py`. The arm is the whole curved corridor of `bend.py`, and the two round corners between them come from the junction. Tables in `starboard.py` hold how dark each place of the lower walls, the deck and the ceiling is in the original. Layers of soft shadow follow these tables.

The game leaves out every room file with more than 2,000,000 triangles and draws the original room without a visible warning. The first version of this room was larger. Smaller parts now get fewer triangles.

`doorframe.py` builds the frame of the west door as one smooth sleeve with two grooves. The original frame has no baked light of its own. The builder names a new light picture after the room, because the bake finds the room by that name.

The two thick pipes beside the ceiling hang in clamps. The pale beams beside them have a dull paint of their own, because glossy paint showed brown reflections of the red ceiling.

## Changes outside this room

`lamps.py` writes a light file for each area. The area `end_m01ab` has no entry in `data/lights/bake.toml`, so its light file holds a table named `bake`.

## Result

This table compares the pictures from the fixed cameras. The first number in each pair is the new room, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| In from the west door | 104 and 109 | 24% and 20% |
| Into the first bend | 69 and 76 | 48% and 40% |
| Out of the long corridor to the north | 71 and 75 | 45% and 43% |
| Down the long corridor | 64 and 62 | 53% and 49% |
| North in the dark part | 63 and 59 | 53% and 51% |
| South in the dark part | 95 and 89 | 29% and 35% |
| Into the arm | 96 and 89 | 24% and 33% |
| North from the damaged door | 106 and 108 | 27% and 25% |
| The damaged door | 108 and 100 | 31% and 25% |
| Into the arm from the west | 97 and 102 | 27% and 26% |
| The bend of the arm | 90 and 92 | 34% and 29% |
| The south door of the arm | 112 and 113 | 23% and 18% |
| Back from the south door | 109 and 111 | 27% and 23% |
| Overhead in the dark part | 91 and 87 | 32% and 38% |
| Back to the long corridor | 103 and 92 | 22% and 32% |
| The deck from above | 98 and 90 | 23% and 24% |

These checks were made on 30 December 2026.

- The room was searched with 1,722,000 test rays while its doors were closed. Five rays leave the room through hairlines.
- `kjk playthrough` played the story of the Endar Spire from the crew quarters to Taris with the mod. All 55 goals were met. The route goes through all doors of this part of the ship that open.
- The player was walked against the walls in eleven places of the area `end_m01ab`. The player stops within 12 centimetres of the place where the original stops.
- Enhanced lighting shows the room correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 1824 MiB of video memory.
- `kjk mod check` reports no warnings.

No second person has reviewed the room.

## Differences that are left

- The view back to the long corridor is 12% brighter than the original's.
- The red plates of the ceiling have light scratches that the original does not have.
- The thick pipes have fewer thin pipes beside them than in the original.
