# The gallery of the escape pods on the Endar Spire

This is the brief and the result for the room `m01ab_12a` in the area `end_m01ab`. The original was measured first, from the game without mods. This file was written on 30 December 2026.

## Place and moment

This is the last room of the ship. Carth Onasi stands at a console beside the west wall and talks to the player. Then both leave in the last escape pod.

## What the original shows

A long deck runs from the north door to a closed oval door in the south. Five bays with escape pods lie on its east side. The original has 7,432 triangles in 67 meshes.

These things must survive.

1. **The round pods.** Rings of lamps light the open ones, and a hatch closes one of them.
2. **The desks at the ribs.** Each has a white keyboard and orange screens.
3. **The curved wall in the west.** It has pale panels, a red band and dark strips with pipes.
4. **The closed door in the south.** Rings of pipes surround it.

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| The pods and their rings have corners. | A pod with its rings of lamps | Round rings with separate lamps. |
| The pipes in the dark strips are a flat picture. | The west wall | Bars with real depth. |
| The panels of the west wall are painted on a few flat faces. | Across to the west wall | A smooth wall with pressed panels. |

## What must keep working

- The floor that the player can walk on does not change.
- Carth, the console and the open pod stay where they are.
- The north door opens.

## How to judge it

The room is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The sky or black shows at a join.
- The deck of the bays shows a gap at its edge.
- The closed pod looks open.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| In from the north door | `82.3 47.5 1.6 -90 -5 85` |
| Back from the south | `82.3 33 1.6 90 -5 85` |
| Across to the pods | `79.8 40 1.6 0 -5 85` |
| Across to the west wall | `85 40 1.6 180 -5 85` |
| The south bays | `84 45.5 1.6 -40 -5 80` |
| The north bays | `83.5 34 1.6 40 -5 80` |
| A pod with its rings of lamps | `84.2 41 1.7 0 -10 75` |
| The closed pod | `84.2 43.5 1.7 20 -10 75` |
| The south pods | `84.2 37 1.7 -10 -10 75` |
| Overhead | `82.3 40 .5 90 60 95` |
| The deck from above | `80 47 2.4 -60 -30 85` |
| The west wall | `81.5 44.5 1.6 180 -5 80` |
| The north door | `82.3 46 1.6 90 0 80` |
| The south end | `82.3 35 1.6 -90 0 80` |
| The desks | `83 40 2.6 -10 -40 80` |
| From the south-west corner | `80 36 2.2 60 -20 85` |

## How it is built

The strips with pipes in the west wall are new. The pipes run from the deck to the ceiling without a stop. A dark sheet follows the curve of the wall 11 centimetres behind it.

`gallery.py` builds the west wall with the tools of `corridor.py` and lights the rings of the pods. The bays, the ribs, the desks and both ends come from the first version and lie in `carried/gallery.npz`. The deck of the original stays between the bays, and two pale plates close the floor beyond the first bay and the last one.

## Result

This table compares the pictures from the fixed cameras. The first number in each pair is the new room, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| In from the north door | 76 and 80 | 42% and 31% |
| Back from the south | 80 and 78 | 37% and 39% |
| Across to the pods | 80 and 87 | 41% and 33% |
| Across to the west wall | 83 and 96 | 37% and 15% |
| The south bays | 76 and 77 | 53% and 54% |
| The north bays | 83 and 79 | 43% and 48% |
| A pod with its rings of lamps | 71 and 75 | 57% and 51% |
| The closed pod | 72 and 67 | 58% and 61% |
| The south pods | 75 and 72 | 54% and 59% |
| Overhead | 99 and 102 | 30% and 26% |
| The deck from above | 85 and 80 | 33% and 33% |
| The west wall | 77 and 67 | 39% and 36% |
| The north door | 84 and 86 | 37% and 29% |
| The south end | 51 and 58 | 73% and 59% |
| The desks | 67 and 79 | 57% and 47% |
| From the south-west corner | 86 and 82 | 34% and 30% |

These checks were made on 30 December 2026.

- The room was searched with 119,000 test rays while its doors were closed. Two rays leave the room through hairlines under the ceiling.
- `kjk playthrough` played the story of the Endar Spire from the crew quarters to Taris with the mod. All 55 goals were met. The route goes through all doors of this part of the ship that open.
- The door to the escape pods was photographed only while it was closed, because the game keeps it locked while enemies are near. The playthrough walks through it.
- The player was walked against the walls in eleven places of the area `end_m01ab`. The player stops within 12 centimetres of the place where the original stops.
- Enhanced lighting shows the room correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 1824 MiB of video memory.
- `kjk mod check` reports no warnings.

No second person has reviewed the room.

## Differences that are left

- The view of the desks is 15% darker than the original's, and the view across to the west wall is 14% darker. The view of the west wall is 15% brighter.
- The closed doorway in the south has plain dark rings. The original shows pipes there.
- The small screens on the desks are black. The original's are a dark amber.
- The hatch of the closed pod has thinner brown parts than the original's.
