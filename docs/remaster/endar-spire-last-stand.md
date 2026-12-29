# The room of Trask's last stand on the Endar Spire

This is the brief and the result for the room `m01aa_08a` in the area `end_m01aa`. It lies south of the short corridor beside the bridge. The original was measured first, from the game without mods. This file was written on 29 December 2026.

## Place and moment

Trask opens the north door, and Darth Bandon stands in this room. Trask runs in to hold him back. A dead crew member lies beside the table. A broken droid and a dead soldier lie among the red slats in the south-west.

## What the original shows

The room is 15 metres long. Its deck, arches, ceiling and lockers have the same shapes as in the transfer station `m01aa_04a`, moved by 0.34, -0.82 and 1.27 metres. The room has 5,890 triangles in 35 meshes.

These things must survive.

1. **The three red arches.** The middle one ends at the box over the east door.
2. **The long table.** A grey top with a round end leads into a long box and a console with six panels. Three thin poles rise to the ceiling. An amber screen with a turning emblem stands on the table.
3. **The eight screens.** Four amber screens in eight-sided orange frames hang beside the north door, and four beside the south door.
4. **The amber glow.** The arch, the grate and the lockers beside the screens are amber. The rest of the room is grey and cool.
5. **The three round doors.** The east door has a pale border with four red plates and a control strip above it.

## The first version of this room

The first version is on the branch `kotor-remaster`. Its consoles, table, frames, grates, doorways and ceiling boxes are smooth and have real depth, so they were kept. These parts differ from the original.

| Difference | Correction |
| --- | --- |
| The room is blue and dark, and the reds are strong. | New lamps and new paints from the colours of this room. |
| The arches have wobbly edges. | The approved arches of the crew quarters. |
| The consoles are white with red plates. | Grey consoles with dark brown plates. |
| The sides of the long box on the table end above its foot, and the table has two extra legs. | The original's faces for the box and its foot. The legs are gone. |
| The screens show other pictures and have dark frames. | The screens of the bridge, with the picture that the original has in each place, and orange frames. |
| Black slabs lie over the upper walls. | Seven round pipes over a dark ground. |
| Grates lie in both south bays. | Red slats and a pale ledge. |
| The lobby behind the east door has lamps and a bright deck. | A dim lobby with brown faces. |

## What must keep working

- The floor that the player can walk on does not change. The scene keeps its places.
- The three round doors keep their movements.
- The room meets the corridor in the north and the original room in the south without a hole.

## How to judge it

The room is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The amber light covers the wall behind the screens or reaches the middle of the room.
- The deck has one even brightness.
- The sky or black shows at a join.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| From the north door | `39.56 124.2 1.6 -80 -5 80` |
| From the south door | `42 111 1.6 100 -5 80` |
| From the west wall | `36.6 118 1.6 0 -5 80` |
| From the east door | `47 119 1.6 180 -5 80` |
| Overhead | `38.5 118 .4 90 50 95` |
| The table from above | `40.5 121.6 2.7 -90 -45 90` |
| The screens in the north and the east door | `43.5 121 1.6 45 0 80` |
| The south-east corner | `44 113 1.6 -45 0 80` |
| The screens and the lockers in the south-west | `38.4 112.5 1.6 215 0 80` |
| The middle arch | `38.2 119 1.5 180 -10 75` |
| The console | `43.6 118 1.6 -120 -15 75` |
| The north door | `41 122 1.4 90 0 70` |
| The south door | `41 111.8 1.4 -90 0 70` |
| The east door | `44.5 120.1 1.4 0 0 70` |
| Along the table | `38 121.5 1.5 -60 -20 80` |
| Across the room | `44.5 115.5 1.5 160 -20 80` |

## How it is built

`laststand.py` makes the room. It takes the arches, the closing walls, the red strips, the lockers, the soft shadows and the deck layer from `station.py` and moves them by `SHIFT`. The parts from the first version are in `carried/laststand.npz`.

The function `deck_light` says how bright each place on the deck is. Six lamps make the pale pools at the feet of the arches. The amber lamps stand close to the end walls and shine into the room, so the walls behind the screens stay grey.

The original's own emblem still turns on the screen of the table.

The south doorway meets `m01aa_08b`, which is still the original's. That room looks blue and bright beside this one.

## Changes outside this room

- The corridor `m01aa_08c` builds only its own half of the south doorway now. Its 12 views did not change by more than 2 points.
- `station.arches()`, `station.groups()`, `station.shades()` and `station.deck_shade()` can serve a second room. The station itself is the same as before.

## Result

This table compares the pictures from the fixed cameras. The first number in each pair is the new room, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| From the north door | 77 and 89 | 44% and 28% |
| From the south door | 85 and 92 | 30% and 24% |
| From the west wall | 91 and 86 | 29% and 27% |
| From the east door | 95 and 89 | 23% and 23% |
| Overhead | 104 and 103 | 20% and 16% |
| The table from above | 89 and 90 | 27% and 25% |
| The screens in the north and the east door | 97 and 86 | 26% and 25% |
| The south-east corner | 97 and 88 | 24% and 36% |
| The screens and the lockers in the south-west | 101 and 91 | 17% and 22% |
| The middle arch | 93 and 111 | 31% and 19% |
| The console | 83 and 85 | 33% and 30% |
| The north door | 105 and 93 | 22% and 21% |
| The south door | 89 and 95 | 32% and 20% |
| The east door | 98 and 92 | 22% and 27% |
| Along the table | 80 and 93 | 36% and 22% |
| Across the room | 89 and 92 | 21% and 16% |

The deck was also measured from above in 1354 squares of 25 cm. Half of the squares are darker than 90% of the original's brightness, and half are brighter. 90% of the squares are within 25% of the original.

These checks were made on 29 December 2026.

- The room was searched with about 730,000 test rays while its doors were closed. No ray leaves the new room. In the original, 18 rays leave.
- `kjk playthrough` played the story of the Endar Spire from the crew quarters to Taris with the mod. All 55 goals were met.
- Pictures were taken through the open north door from both sides. No hole shows.
- The player was walked from three places. The player stops at the same places as in the original.
- Enhanced lighting shows the room correctly with and without ray tracing. Classic lighting still shows the original room.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on. It uses 2799 MiB of video memory.
- `kjk mod check` reports no warnings.

The south door and the east door stay locked outside the story, so nobody has looked through them while they are open. The lobby behind the east door was compared with the original from inside. No second person has reviewed the room.

## Differences that are left

- The view of the middle arch is 16% darker than the original's, and the views from the north door and along the table are 13% and 14% darker.
- Four views are 10% to 13% brighter than the original's. They show the screens in the north, the south-east corner, the lockers in the south-west and the north door.
- The upper and lower lockers in the south-west are less amber than the original's.
- The pale bands on the arches are narrower than the original's and have dark outlines.
- The new screens are a little larger and more orange than the original's.
- The ceiling over both end arches is lighter and redder. The original has nearly black strips there.
