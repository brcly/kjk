# The power hall of the Endar Spire

This is the brief and the result for the room `m01ab_11a` in the area `end_m01ab`. The original was measured first, from the game without mods. This file was written on 30 December 2026.

## Place and moment

The hall lies between the cargo hall and the escape pods. A group of Sith soldiers waits here. The player can overload a power conduit or repair a droid to fight them.

## What the original shows

The hall has the outline of the transfer station. A long console with chairs stands in the middle. The original has 7,095 triangles in 36 meshes.

These things must survive.

1. **The long console.** It has a round lamp at each end, a red foot, chairs on both sides and poles up to the ceiling.
2. **The windows over the consoles.** They stand in the slopes of the bays beside the arches.
3. **The dead lamps.** The lamps under some arches are out, and their covers hang down.
4. **The closed panels in the south-west bay.** They cover the window there.

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| The ends of the console have twelve flat sides. | In from the north door | Round ends. |
| The chairs are boxes. | Across to the east | Chairs with soft edges. |
| The slats under the windows are a flat picture. | The west wall | Slats with real depth. |

## What must keep working

- The floor that the player can walk on does not change.
- Both doors open.
- The computer and the power conduit stay where they are.

## How to judge it

The room is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The sky or black shows at a join.
- The lamps of the console hide the red foot in glare.
- The dead lamps burn.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| In from the north door | `79.4 64 1.6 -85 -5 85` |
| Back from the south door | `82.3 50.5 1.6 95 -5 85` |
| Across to the east | `76.8 57.6 1.7 0 -8 85` |
| Across to the west | `85.4 57.6 1.7 180 -8 85` |
| Overhead | `78.4 54 1.2 75 45 95` |
| From above in the north-west | `78.6 61.5 2.6 -50 -40 90` |
| To the south-west | `83.6 62 1.6 -130 -8 80` |
| To the north-east | `78 52 1.6 50 -8 80` |
| The south end | `80.9 62.6 1.6 -90 -5 70` |
| The north end | `80.9 51 1.6 90 -5 70` |
| The west wall | `78.5 57 1.2 160 -10 70` |
| The east wall | `83 57 1.2 0 -10 70` |
| The deck | `81 57.6 2.4 -90 -60 80` |
| The ceiling of the middle | `82 57.6 1.2 90 70 85` |
| The north door | `79.6 62.5 1.6 90 0 80` |
| The south door | `82.3 52 1.6 -90 0 80` |

## How it is built

`power.py` takes the arches, the ceiling and both ends from `station.py`. The console, the chairs, the windows and the slats come from the first version and lie in `carried/power.npz`. The lamps at both ends of the console have glass with fine lines.

## Result

This table compares the pictures from the fixed cameras. The first number in each pair is the new room, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| In from the north door | 109 and 95 | 27% and 27% |
| Back from the south door | 95 and 91 | 29% and 24% |
| Across to the east | 93 and 98 | 35% and 24% |
| Across to the west | 97 and 100 | 32% and 21% |
| Overhead | 116 and 107 | 17% and 17% |
| From above in the north-west | 87 and 89 | 38% and 29% |
| To the south-west | 99 and 94 | 32% and 28% |
| To the north-east | 96 and 86 | 34% and 33% |
| The south end | 96 and 101 | 31% and 22% |
| The north end | 98 and 96 | 32% and 30% |
| The west wall | 91 and 100 | 41% and 23% |
| The east wall | 77 and 87 | 52% and 28% |
| The deck | 98 and 105 | 32% and 27% |
| The ceiling of the middle | 106 and 101 | 27% and 13% |
| The north door | 83 and 91 | 44% and 28% |
| The south door | 79 and 87 | 41% and 23% |

These checks were made on 30 December 2026.

- The room was searched with 154,000 test rays while its doors were closed. No ray leaves the room.
- `kjk playthrough` played the story of the Endar Spire from the crew quarters to Taris with the mod. All 55 goals were met. The route goes through all doors of this part of the ship that open.
- The door to the cargo hall was photographed from both sides, closed and open. The view through it shows no gap. The door to the escape pods was photographed only while it was closed, because the game keeps it locked while enemies are near. The playthrough walks through it.
- The player was walked against the walls in eleven places of the area `end_m01ab`. The player stops within 12 centimetres of the place where the original stops.
- Enhanced lighting shows the room correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 1824 MiB of video memory.
- `kjk mod check` reports no warnings.

No second person has reviewed the room.

## Differences that are left

- The view from the north door is 15% brighter than the original's, because the ceiling there gets more light. The view to the north-east is 12% brighter.
- The east wall is 12% darker.
- The slats under the windows end with dark gaps on their left side.
