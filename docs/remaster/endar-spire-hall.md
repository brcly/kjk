# The hall north of the slope on the Endar Spire

This is the brief and the result for the room `m01aa_06a` in the area `end_m01aa`. The hall lies behind the round door at the top of the north corridor `m01aa_06b`. The original was measured first, from the game without mods. This file was written on 29 December 2026.

## Place and moment

The player opens the door and sees a Jedi and a Dark Jedi fight with lightsabers in the middle of the hall. The Dark Jedi loses, and an explosion kills the Jedi. Republic soldiers, a trooper and wrecked droids lie on the deck. The way on is the round door at the north end.

## What the original shows

A corridor of 28.8 metres runs from south to north. A second corridor of 11.3 metres leaves it to the west in the middle. The section of both is the same as in the first corridor. The room has 8,082 triangles in 30 meshes.

These things must survive.

1. **The long view.** The player sees the north door from the south door, 29 metres away.
2. **The two round corners.** Smooth pale walls and round lines of light lead into the west arm.
3. **The closed west end.** A red stepped frame stands in the wall. Inside it lie a dark band, a ring of pale conduits between two pale strips, and a pale field. A bent red shutter hangs in front, from the top down to the middle.
4. **The alcove with the damaged door.** It is in the south wall of the west arm. Bright plates lie on its deck, and red stripes run along its ceiling.
5. **The dark strip in the east wall.** It stands opposite the west arm. Scorch marks surround the lamps on both sides of it.

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| The conduits of the west end are a flat, blurred picture. | Close to the west end | Build conduits, clamps and strips with real depth. |
| The red frame of the west end has straight segments and painted steps. | The west end | Build a smooth outline and real steps. |
| The corners have straight segments. | The north-west corner | Build smooth curves. |
| Outlines, slats, pipes and grates are only painted. | The east wall and the ceiling | Build them with real depth. |

## What must keep working

- The floor that the player can walk on does not change. The fighters, the bodies and the droids keep their places.
- The south door and the north door open. The damaged door stays shut.
- The room meets the north corridor and the room behind the north door without a hole.

## How to judge it

The hall is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The west end looks like a door or a window, and not like a closed hatch with conduits round it.
- The corners show segments, or a line of light has a step.
- The sky or black shows at a join.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| From the south door | `29.18 108 1.6 90 -3 75` |
| From the north door | `29.18 133.5 1.6 -90 -3 75` |
| Along the west arm | `28 120.84 1.6 180 -3 75` |
| Out of the west arm | `14 120.84 1.6 0 -3 75` |
| The west end | `16 120.84 1.4 180 0 50` |
| Close to the west end | `14.4 122.2 1.6 200 -10 70` |
| The alcove | `18.6 121.6 1.5 -90 -3 75` |
| The ceiling of the alcove | `18.6 119.5 1.4 -90 20 90` |
| The dark strip in the east wall | `28 121 1.6 0 0 60` |
| The north-west corner | `28 120 1.6 135 0 80` |
| The south-west corner | `28 122 1.6 225 0 80` |
| Overhead | `29.18 121 .2 90 60 90` |
| The deck | `29.18 119.5 2.7 90 -55 95` |
| The north door | `29.18 131.5 1.6 90 0 70` |

## What was built

The builder is `tools/remaster/endar_spire/hall.py`. The walls, ribs, lamps, pipes and grates come from the same parts as in the other corridors. The two round corners come from the junction, and the alcove comes from the crossing.

The west end is new. Three red steps and a dark band run round it in one smooth outline. A channel between two pale strips holds 13 conduits with sleeves and 12 clamps. The bent red shutter has nine raised fields with a dark line round each of them.

Both corridors and the hall used to bring the whole doorway between them. The far half of each doorway covered the wall of the other room with a dark plate. Now a remade room brings only its own half if the room behind the door is also remade.

Dark plates close the slits under the deck, under the two corners and round the west end.

The crossing `m01aa_03a` changed too. Its alcove no longer has a red kerb across the deck, because the original has none there. A pale border now runs round the door in its alcove, as in the original.

## Checks

This table compares the pictures from the fixed cameras. The first number in each pair is the new hall, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| From the south door | 114 and 117 | 30% and 22% |
| From the north door | 114 and 105 | 31% and 27% |
| Along the west arm | 106 and 108 | 30% and 22% |
| Out of the west arm | 107 and 104 | 31% and 26% |
| The west end | 84 and 82 | 40% and 35% |
| Close to the west end | 93 and 91 | 34% and 28% |
| The alcove | 106 and 108 | 33% and 26% |
| The ceiling of the alcove | 110 and 110 | 30% and 22% |
| The dark strip in the east wall | 127 and 119 | 27% and 19% |
| The north-west corner | 89 and 95 | 37% and 28% |
| The south-west corner | 86 and 96 | 39% and 28% |
| Overhead | 86 and 93 | 53% and 38% |
| The deck | 105 and 93 | 21% and 18% |
| The north door | 89 and 87 | 39% and 32% |

The room changed again on 30 December 2026. [The pass through the whole ship](endar-spire-pass.md) describes the changes, and the table above has the numbers after them.

These checks were made on 29 December 2026.

- The hall was searched with 5.9 million test rays, together with its neighbours. 75 rays leave through hairline slits in or at the hall. In the original, 471 rays leave.
- `kjk playthrough` played the story of the Endar Spire from the crew quarters to Taris with the mod. All 55 goals were met.
- The player was walked from the south door and from the west arm. The player stops at the same places as in the original.
- Enhanced lighting shows the hall correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 2395 MiB of video memory.
- `kjk mod check` reports no warnings. The files of the rooms `m01aa_01a`, `m01aa_02a`, `m01aa_04a`, `m01aa_05a`, `m01aa_09` and `m01aa_10` did not change.
- The crossing and the north corridor changed. They were photographed from their fixed cameras before and after the change. Only the alcove of the crossing looks different.

The playthrough runs without pictures, so nobody has looked at the fight in this room yet. No second person has reviewed the room.

## Differences that are left

- The view of the deck is 12% brighter than the original's, and the south-west corner is 10% darker.
- The conduits of the west end lie in smooth lines. The original's picture shows a denser tangle with small boxes.
- The shutter has nine even fields. The original's picture has more and smaller lines.

## Doors and props in Classic lighting

Classic lighting shows the original rooms, but the engine used to keep the mod's doors, footlocker, chair, lamps beside the doors and stars there. Their paint was made for the new light, so the doors were far too bright. This was fixed on 29 December 2026.

A model file can now carry the mark `kjk_baked`. The engine then uses the file only when the area has loaded with its new light, and shows the original model otherwise. All five models of this mod and the room with the stars carry the mark. Six views in Classic lighting were compared with the original, and they look the same. The doors under Enhanced lighting did not change.

An area keeps the lighting that it loaded with. A player who changes the Lighting option to or from Enhanced Lightmaps sees the other doors and rooms when the next area loads.
