# The junction of the Endar Spire

This is the brief and the result for the room `m01aa_05a` in the area `end_m01aa`. It lies behind the curved corridor `m01aa_10`. The original was measured first, from the game without mods. This file was written on 29 December 2026.

## Place and moment

The player comes out of the curved corridor into a wide crossroads. Republic soldiers and Sith troopers face each other here, and the next fight begins. The way on leads north. The door in the south is damaged and stays shut.

## What the original shows

Four corridors meet in a square of about 10 by 10 metres. The south arm is 9.4 metres longer and ends at the damaged door. The rooms to the west, the north and the east begin where the round corners end. The section of all arms is the same as in the first corridor. The room has 4,677 triangles in 24 meshes.

These things must survive.

1. **The four round corners.** They are smooth and plain, and the red edge and the grate run round them.
2. **The four round lines of light.** They frame the ceiling and lead into each corridor.
3. **The red square in the middle of the ceiling.** Four framed openings with pipes surround it, one towards each corridor.
4. **The south arm.** It has two ribs with tall lamps on each side.
5. **The damaged door.** A piece of its red band is missing, and it has two burnt holes.

The scorch marks on the deck and on the walls of the south arm are easy to lose.

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| The corners have straight segments. | The south-east corner | Build smooth curves. |
| The pipes over the junction are a flat, blurred picture. | Overhead | Build pipes with real depth. |
| Outlines, slats and joints are only painted. | The walls of the south arm | Build them with real depth. |
| The grates are a stretched picture of slats. | The deck | Give them real bars and openings. |

## What must keep working

- The floor that the player can walk on does not change. The soldiers, the troopers, the bodies and the metal drum keep their places.
- The south door stays shut.
- The room meets the curved corridor and the two original rooms beside it without a hole.

## How to judge it

The junction is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The corners show segments, or a line of light has a step.
- The ceiling openings are so dark that the pipes do not show.
- The sky or black shows at a join.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| Out of the curved corridor | `36 81.75 .3 180 -3 75` |
| From the south door | `29.2 69 .3 90 -3 75` |
| Towards the south door | `29.2 78 .3 -90 -3 75` |
| From the west | `22.5 81.75 .3 0 -3 75` |
| From the north | `29.2 88.5 .3 -90 -3 75` |
| The south-west corner | `31 83.5 .4 -135 0 80` |
| The north-east corner | `27.5 80 .4 45 0 80` |
| East wall of the south arm | `29.2 73 .4 0 0 75` |
| West wall of the south arm | `29.2 73 .4 180 0 75` |
| Overhead | `29.2 81.75 0 90 60 95` |
| The deck | `29.2 80.5 1.4 90 -55 95` |
| Over the south arm | `29.2 76 0 -90 45 90` |

## What was built

The command `tools/remaster/endar_spire/build.sh <folder>` builds the junction together with the other finished rooms. Its shapes are in `junction.py`.

The branch has no parts of the first version for this room, so the first version is not its base. The south arm uses the walls, ribs, lamps and ceiling of the first corridor. All four corners are the round corner of the crossing, turned by 90 degrees each time. The grates come from the curved corridor, and the wall and the lamps round the south door come from the crossing. The deck uses the original's flat faces. The scorch marks are the original's too. Those on the walls were moved 26 mm forward, because the new panels would cover them.

The pipes over the junction have a paler paint than those of the first corridor. The curved corridor uses it too, and its pipes are now 8% darker than the original's instead of 42%. Lamps near the deck throw a weak light up into the ceiling openings. The original has light there that comes from no lamp.

A dark plate stands behind the damaged door. The door never opens, so the player does not see the plate.

## Checks

This table compares the pictures from the fixed cameras. The first number in each pair is the new junction, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| Out of the curved corridor | 89 and 88 | 35% and 32% |
| From the south door | 74 and 83 | 42% and 31% |
| Towards the south door | 106 and 104 | 29% and 22% |
| From the west | 87 and 88 | 36% and 32% |
| From the north | 92 and 92 | 31% and 28% |
| The south-west corner | 84 and 87 | 36% and 33% |
| The north-east corner | 79 and 81 | 40% and 38% |
| East wall of the south arm | 116 and 114 | 22% and 14% |
| West wall of the south arm | 120 and 113 | 24% and 18% |
| Overhead | 67 and 78 | 59% and 48% |
| The deck | 89 and 85 | 18% and 20% |
| Over the south arm | 98 and 95 | 37% and 32% |

The room changed again on 30 December 2026. [The pass through the whole ship](endar-spire-pass.md) describes the changes, and the table above has the numbers after them.

These checks were made on 29 December 2026.

- The room was searched with 4.2 million test rays, together with its three neighbours. 124 rays leave at the junction, through hairline slits. In the original, 5,952 of 4.3 million rays leave there.
- The player walks in all four directions and stops at the same places as in the original, within 10 cm.
- Enhanced lighting shows the new room correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 2413 MiB of video memory in this area with all six new rooms.
- `kjk mod check` reports no warnings. The files of the first four rooms did not change.

The fight was not played, and no second person has reviewed the room.

## Differences that are left

- The view overhead is 14% darker than the original's, and the view from the south door is 11% darker.
- Some pipes in the ceiling are paler than the original's.
- The grates have even bars. The original paints wide pale plates and groups of dark slots there.
- The original has soft dark and pale patches on the deck. The new deck is more even.
