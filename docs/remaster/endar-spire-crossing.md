# The crossing of the Endar Spire

This is the brief for the room `m01aa_03a` in the area `end_m01aa`. It lies behind the far door of the first corridor. It was written on 28 December 2026 from the original game without mods, before anything was built.

## Place and moment

The player and Trask step out of the first corridor into a longer one and meet the first Sith soldiers. A fight is going on. Two ways are blocked by wreckage and smoke, and the only way on is the round door at the north end.

## What the original shows

The main corridor runs from south to north and is about 45 metres long. A branch leaves it to the east and is 9 metres long. Both have the same section as the first corridor, with a deck 4.4 metres wide between curved walls. The room has 11,078 triangles in 67 meshes.

These things must survive.

1. **The view along the main corridor.** Nine ribs divide its west wall. The band of lamps and the dark channel overhead run towards the north door.
2. **The two round corners.** The curved wall turns round its own back edge where the branch begins. The red edge, the grate, the cornice, the line of light and the dark channel turn with it.
3. **The two wrecked ends.** The south end and the east branch are dark and full of smoke. Loose panels, torn frames and covers on the deck stand out against the dark.
4. **The entry from the first corridor.** It is a deep opening with straight pale sides, a red frame, bright plates in its floor and slots in its ceiling.
5. **The deck.** Pale fields, round pads and pressed lines run along the middle. Black scorch marks from the fight lie on it.

These smaller things are easy to lose.

- The wall between the second and the third rib north of the entry has a dark upright strip of fins in its middle. Its line of lamps is out.
- The upper panel beside the southern corner is missing, and the perforated metal behind it shows.
- Eight covers have fallen off the walls. Two lie beside the southern corner, three lie in the south end and three lie in the branch.
- The large curved surfaces of the corners have no panels.

## The first version of this room

The first version is on the branch `kotor-remaster`. Its deck, its grates, its lamps and its round corners are smooth and have real depth. These parts differ from the original.

| Difference | Correction |
| --- | --- |
| A large instrument stands on the west wall, where the original has the strip of fins. | Build the strip of fins. |
| The wrecked ends are empty. Most of the original's loose panels are missing. | Build all panels of the original in their places. |
| Black holes show in the ceiling where the branch begins. | Close the ceiling with the red plates of the original. |
| The upper panels have wide slots and no outline. | Use the panels of the first corridor. |
| The covers that lie on the deck are missing. | Build all eight. |
| The corners have panels. | Leave the corners smooth. |

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| The round corners, the walls and the door ring have straight segments. | At the branch | Build smooth curves. |
| Outlines, slats, fins and joints are only painted. | The strip of fins | Build them with real depth and soft shadows. |
| The dark channel round the corner is a flat, blurred picture of pipes. | At the branch | Build pipes that follow the corner. |
| The grates are a stretched picture of slats. | The deck | Give them real openings. |
| The torn panels in the wrecked ends are flat sheets without a thickness. | The south end | Give them a frame and a thickness. |

## What must keep working

- The floor that the player can walk on does not change. The soldiers, the droids and the bodies keep their places and their paths.
- Both round doors keep their movements.
- The smoke at both wrecked ends stays, and so do the scorch marks.

## How to judge it

The crossing is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The wrecked ends are as bright as the rest, or they are so dark that the torn panels do not show.
- The corners show segments, seams or a step in the line of light.
- The way on is not clear. The north door must be the brightest goal.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| Out of the first corridor | `42 20.7 .3 0 -3 75` |
| Towards the north door | `46.5 14 .3 90 -3 75` |
| Back from the north door | `46.5 47 .3 -90 -3 75` |
| The branch | `47 36 .2 0 -5 75` |
| The southern corner | `46.5 31 .3 -35 0 80` |
| The south end | `46.5 16 .2 -90 -5 75` |
| The strip of fins | `46.5 36 .3 180 0 70` |
| The deck | `46.5 38 0 90 -35 90` |
| Overhead | `46.5 20.7 0 0 50 95` |
| The entry | `46.5 20.7 .2 180 -10 80` |

## What was built

The command `tools/remaster/endar_spire/build.sh <folder>` builds the crossing together with the crew quarters and the first corridor. The shapes of the crossing are in `crossing.py`, which uses the wall, rib, pipe and ceiling parts of `corridor.py`. The parts that came from the first version are in `carried/crossing.npz`.

The grates and the walls and lamp rings round both doors came from the first version. The deck uses the original's flat faces and the paint of the first corridor's deck. The housings of the tall lamps use the original's flat faces too. The builder reads them from the player's own game. The lamps are copies of the first corridor's lamps and stand where the original has them. Two lamps in the branch lean, as in the original, and three lamps in the east wall have grey frames instead of red ones. The walls, the ribs, the strip of fins, the round corners, the ceiling, the pipes, the floor, sides and ceiling of the entry, the torn panels and the pieces on the deck are new. They follow the corner points of the original.

## The light of the original

Compare this room with the original in Classic lighting only. Classic lighting uses the light textures of the game. In Enhanced lighting and with baked light, the unchanged room has no light that fits it, and it looks flat and white. The first colours of this room were matched to that flat picture by mistake, and it was 40% to 60% too bright. They were corrected on 28 December 2026.

This table compares the pictures from the fixed cameras. The first number in each pair is the new crossing, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| Out of the first corridor | 84 and 81 | 39% and 41% |
| Towards the north door | 92 and 91 | 34% and 29% |
| Back from the north door | 96 and 96 | 33% and 27% |
| The branch | 67 and 73 | 41% and 37% |
| The southern corner | 88 and 88 | 36% and 32% |
| The south end | 53 and 44 | 64% and 71% |
| The strip of fins | 81 and 81 | 45% and 33% |
| The deck | 89 and 89 | 20% and 19% |
| Overhead | 67 and 67 | 62% and 58% |
| The entry | 87 and 87 | 34% and 32% |

The room changed again on 30 December 2026. [The pass through the whole ship](endar-spire-pass.md) describes the changes, and the table above has the numbers after them.

This table compares the middle colour of the same spots. The three numbers are red, green and blue from 0 to 255.

| Spot | New crossing | Original |
| --- | --- | --- |
| Red strip | 31, 16, 19 | 44, 29, 29 |
| Red ceiling plate | 43, 25, 27 | 42, 27, 29 |
| Deck | 84, 104, 107 | 86, 98, 98 |
| Grate | 40, 51, 53 | 58, 66, 67 |
| Door | 107, 111, 99 | 115, 116, 112 |
| Lower wall south of the strip of fins | 60, 71, 67 | 59, 66, 65 |
| Lower wall north of the strip of fins | 77, 89, 85 | 81, 89, 84 |

These checks were made at 1600 by 900 with ray tracing on.

- The game holds 60 frames per second in the measured places.
- The game uses 2080 MiB of video memory in this area with all four new rooms.
- 6 of about 5.4 million test rays leave the main corridor through hairline slits at the round corners.
- The player walks to the same places as in the original.
- The door to the first corridor opens. The scene with the Sith troopers plays in the new room. Both were checked before the last change of the light and the lamps.
- The north door is locked until that fight is won. It was not checked open.

The room file has 38 MB and 1.40 million triangles. It holds 16-bit numbers, and `lightmap.slim` may move a surface by up to 1 mm. A `.kjkmod` package takes no file above 32 MB, so the mod has to be shared as a folder or as a .zip file.

## After the merge with the newest remaster branch

The newest work of the kjk team was merged on 28 December 2026, and the light was baked again. The light textures of the three rooms are now 1024 pixels wide instead of 512, because the new bake needs less memory on the graphics card. The mean brightness of all ten views changed by at most 3 of 255. The sizes in this file are from before the merge, and `skills/kjk-graphics-remaster/references/remaster-mods.md` has the size of the mod.

These differences are left.

- The south end is 20% brighter than the original, so that the heap can be seen. The branch is 8% darker and the view "Overhead" 6% darker. All other views are within 3%.
- The big smooth panels at the round corners are plain, as in the original. They look empty beside the detailed panels.

## The shadow over the lamps

The upper walls now have the soft shadow above the line of lamps that the first corridor has. The notes of that corridor explain it. The opening of the first corridor has no lamps and no shadow.

## The light after the station was built

The light of this room was corrected again. The south end had a mean brightness of 61 and has 37 now. The original has 41. The notes of the first corridor explain what changed. The entry and the north door have a light of their own, because both became too dark. The red walls round both doors have a darker red.

The bay with the strip of fins has no lamps that burn, but its walls were as bright as the others. A soft dark layer now lies over its upper and lower walls. It is darkest beside the fins. The brightness of these walls is within 7% of the original's.

## The alcove after the hall was built

The alcove with the round door in the west wall was compared with the original again. It had a red kerb across its deck that the original does not have, so the kerb is gone. The original has a pale border round the door, and the alcove has one now too.

## The heaps of wreckage

The user asked for a real pile of wreckage at both broken ends. The original closes them with a flat black sheet behind the smoke, and a player could see that nothing blocks the way. Both ends now have a heap of ship parts that reaches from the deck almost to the ceiling.

Each heap has these parts.

- Covers from the walls, with their perforated backs
- Torn and crumpled plates in the white, red and grey paint of the ship
- Girders and beams, some of which hang from the ceiling
- Broken pipes and loose cables
- A broken piece of the ceiling's line of light, which still burns in its upper half

The shapes are in `wreckage.py`. The script `wreckage_sim.py` drops 100 loose parts at each end in Blender and saves where they come to rest in `wreckage.json`. The normal build reads that file and does not need Blender. Run these commands from `tools/remaster/endar_spire` after a change to the shapes. The last command also has to run for `east`. Then write both lists into `wreckage.json` under the names `south` and `east`.

```sh
python3 wreckage.py /tmp/colliders.json
blender -b --factory-startup -P wreckage_sim.py -- /tmp/colliders.json south /tmp/south.json
```

The heaps lie behind the edge of the floor that the player can walk on, so the player's way does not change. The smoke, the bodies, the eight covers on the deck and the bent red plate stay where they were.

The lines of light in the ceiling of the east branch are out now, as in the original. They burned by mistake before, and the branch was up to 50% too bright.

The dark insides of the heaps lower the average brightness of the room. The bake then makes all lamps stronger, so `LEVEL` in `crossing.py` had to go down from 0.357 to 0.287. Check `LEVEL` again after every change to the heaps.

These checks were made on 30 December 2026. A frame takes 16.72 ms in front of both heaps at 1600 by 900 with ray tracing on. The playthrough reaches all 55 goals. 74 of 5.8 million test rays leave the room, and 68 did before the heaps were built.
