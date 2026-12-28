# The crew quarters of the Endar Spire

This is the brief for the room `m01aa_01a` in the area `end_m01aa`. It is the first room that the player sees. It was written on 27 December 2026 from the original game without mods, before anything was built.

## Place and moment

The Endar Spire is a Republic warship under attack above Taris. The player wakes up here, and Trask Ulgo runs in. He sleeps in the same room and works the opposite shift. The player then opens the footlocker, puts on clothes and leaves through the round door.

The room is a cabin for a crew that takes turns. It has two beds, two curved sofas, two work desks with screens, lockers along the walls and windows to space.

## What the original shows

The room is about 11.7 metres wide, 15.3 metres long and 3.8 metres high. The whole room has 4,802 triangles in 61 meshes. Its largest wall texture runs over a width of 15.8 metres.

These things must survive.

1. **The dark red arches.** Three arches cross the room and turn down into the walls. Each has a pale band and a tall lamp at shoulder height.
2. **The two low beds.** They stand on both sides of a pale column with a narrow lamp and a small control panel. A strip of light runs around the foot of each bed. A wide window of horizontal light tubes is behind each one.
3. **The two curved blue sofas.** They have bright ends and stand with a gap between them. The gap leads the eye to the desks and their two orange screens.
4. **The round door.** It is cream with a curved red stripe that is not in the middle. White lamps follow its edge, and the wall has dark red corners.
5. **The colours and the quiet floor.** The room is cool blue, pale grey and dark red. Orange appears only on small screens. The floor is wide, dark and empty.

These smaller things are easy to lose.

- There are four control panels in the ceiling.
- There are paired windows on one side only. The other side has lockers and the door.
- A narrow band of pipes runs along the wall.
- Pale plates lie in the floor along the window side.

## What makes it look old

| Fault in the original | View that shows it | Change |
| --- | --- | --- |
| The light is almost the same everywhere. Only 4 to 6% of the picture is really dark. In the two closest trailer pictures it is 26% and 36%. | All views | Let the lamps that the room already has do the work. The areas between them, under the ceiling and beside the beds become much darker. |
| The arches, the door frame and the sofas have straight segments where they should be round. | From the beds towards the desks | Build smooth curves with thick, rounded edges. |
| The joints and covers of the ceiling and the walls are only painted. | Looking up from the middle | Build the large covers with real depth. Leave out the small painted lines, because they make the ceiling restless. |
| The front of the bed console and the floor plates are plain white areas. | Between the beds | Give them a material, an edge and a purpose. They must not glow. |
| The lamps are flat pictures. | Close to an arch | Build glass, a frame and tubes behind it. |
| The windows are flat pictures of a frame. | Along the window wall | Set the glass deep into the wall, with a seal and a sill. |
| The blankets, the sofas and the metal all answer the light in the same way. | The beds and the sofas | Use cloth, leather, painted metal and bare metal that look different. |

## Benchmark

The closest trailer pictures are `ship-interior.jpg` and `corridor-sith.jpg`. They show deep frames, rounded corners, a few strong lamps and large dark areas. Their warm and green colours do not belong here. The quarters stay cool and blue.

## What must keep working

- The footlocker, the round door and the wake-up scene keep their original places, movements and names.
- The floor that the player can walk on does not change. New parts must not stand in the way of the player or Trask.
- The view through the windows stays the original's.
- Faces must stay easy to read, because the first conversation of the game happens here.

## How to judge it

The room is wrong if one of these things happens.

- A person who knows the game does not name the room at once from a small picture.
- The ceiling or the floor draws the eye before the beds, the sofas or the door.
- The player cannot find the footlocker or the door in the darker light.
- The room looks warm, grey or red, and no longer blue.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| Beds | `15.56 24.81 .26 -90 -5 65` |
| Sofas and desks | `15.36 18.29 .23 89 1 65` |
| Along the windows | `18.52 20.9 .1 158 1 76` |
| Door | `15.5 20.76 -.06 0 1 65` |
| Footlocker and arches | `17.58 16.73 -.025 149 -11 65` |
| Across to the door | `12.5 20.9 .2 0 -3 75` |
| Ceiling | `15.4 20.9 .1 90 55 90` |
| Floor and beds from above | `15.4 20.9 1.2 -90 -60 90` |

## Order of the work

1. Build the shell, which is the arches, walls, ceiling, floor and windows. Judge its shapes and light with plain materials.
2. Build the lamps and bake the light.
3. Build the beds, the column, the sofas and the desks.
4. Build the door and the footlocker with their original movements.
5. Paint the final materials and signs of use.
6. Do all checks and the independent review.

## How to build it

One command makes the whole mod. It exports the original room from the player's own game, builds the new shapes, paints the pictures, bakes the light and checks that the game loads the result. It needs a release build of kjk, and Python with NumPy, Pillow and meshoptimizer.

```sh
tools/remaster/endar_spire/build.sh <folder>
kjk --profile=<folder>/profile.toml play --stage end_m01aa --walk --lighting baked
```

`KJK_KOTOR1` names the folder of the game. Add `nobake` to the first command to look at a changed shape without waiting for the light.

| File in `tools/remaster/endar_spire/` | What it makes |
| --- | --- |
| `build.py` | Puts all parts together and writes the mod. |
| `quarters.py` | The measurements of the room, the shape of an arch, the lockers and the wall doors. |
| `bays.py` | The windows, the shelves, the floor beside the walls and the joints of the ceiling. |
| `fittings.py` | The doors of the lockers with their slats, boxes and soft shadows, and the red strips under the shelves. |
| `bedwall.py`, `deskwall.py` | The walls at both ends of the room. `deskwall.py` also places the arches. |
| `furnishings.py` | The beds, the bedding and the sofas. `bedding_sim.py` drapes the cloth in Blender. |
| `door.py` | The round door. |
| `trims.py` | Small blocks that close joints, and three paints. |
| `lamps.py`, `kinds.toml` | The lamps of the room, and the lamps of the rest of the ship. |
| `carried.py`, `carried/` | The parts of the first version that this room keeps. |

These parts in `carried/` come from the first version on the branch `kotor-remaster`. They are the floor, the covers of the ceiling, the frames of the beds, the desks, the control panels, the pipes, the chair, the footlocker and the lamps of the door. The user preferred that version of the room, and these parts passed the later checks. They were all made for the remaster, and none of them comes from the game's files. The folder holds 12 MB. The scripts that first made them are on the old branch.

## Checks

These are the results of 28 December 2026.

| Check | Result |
| --- | --- |
| Size | 695,761 triangles in 138 meshes. The room file has 30.6 MB, and the game accepts up to 33.5 MB. |
| Rays through gaps, from places where the player can look | 0 of 3,807,000 |
| Rays through gaps, from places close to the walls | 4 of 3,888,000 |
| Loading, with and without ray tracing | The game starts, and it draws the room, the door, the footlocker and the chair from the mod. |
| Playing | The player can talk to Trask, open the footlocker and reach the door. The round door opens. |

These differences from the original are left.

- The upper lockers beside the round door are 13% darker.
- The view of the left bed is 10% darker, and the view towards the round door is 6% brighter.
- The middle of the ceiling over the beds is bluer and darker.
- The original's shadow on the ceiling before the bed wall has a harder edge.

The independent review has not been done yet.
