# The first corridor of the Endar Spire

This is the brief for the room `m01aa_02a` in the area `end_m01aa`. It lies outside the round door of the crew quarters. It was written on 28 December 2026 from the original game without mods, before anything was built.

## Place and moment

The player and Trask leave the crew quarters and see for the first time what the attack has done to the ship. The corridor is in good order at both ends. In the middle a section of the wall has burst, and a droid stands beside it.

## What the original shows

The corridor is about 19 metres long and 10 metres wide, from the hollow of one side wall to the other. The walkable deck in the middle is 4.4 metres wide. The room has 3,913 triangles in 48 meshes.

These things must survive.

1. **The long curved walls.** Pale locker panels run along both sides, above and below. They bend out to the side and frame the view towards the door like a tube.
2. **The band at the middle of the wall.** A thin line of cool lamps runs over a dark red strip, all along the corridor.
3. **The ribs.** Four ribs divide each wall, 4.7 metres apart. Each has a tall lamp with six sides in a red frame, dark slots above it and a red stripe below it.
4. **The dark channel overhead.** A line of light follows each of its edges. Red plates and deep openings with pipes take turns between them.
5. **The round doors at both ends.** They are cream and dark red, with a ring of lamps.
6. **The damage.** It is on the left side when the player comes out of the quarters. Panels hang from the wall, others lie on the deck, and the lamps of this bay are out.

These smaller things are easy to lose.

- Each upper panel has a raised outline with round corners and five slats. A joint divides the upper wall at half its height.
- Narrow grates lie between the deck and the walls.
- Four dark red plates lie in the deck before each door.
- The right wall is whole. The panels on the deck in front of it came from somewhere else.
- The undamaged bays have dark shadows close to the ribs and under the channel.

## The first version of this corridor

The first version is on the branch `kotor-remaster`. Its curves are smooth, its panels and pipes have real depth, and the lamps look right. These parts differ from the original.

| Difference | Correction |
| --- | --- |
| The right wall has a dark bay and an open hole. The original's right wall is whole. | Close the wall and light the bay. |
| The panels that hang from the left wall are missing. | Build them again, with the holes in their backs. |
| The upper panels have two or three wide slots and no outline. | Give them the outline and the five slats of the original. The wall doors of the crew quarters already have them. |
| The red plates overhead are larger and carry a black cross. The openings with pipes are small. | Use the sizes of the original, without the cross. |
| Shadows are weak. Looking up, 9% of the picture is dark, and in the original it is 29%. Towards the damage it is 15%, and in the original it is 28%. | Let the visible lamps do the work, and keep the channel and the damaged bay dark. |
| The arch of pipes beside the droid is white with red bands. In the original it is grey and violet. | Give it the original's colours. |

## What makes the original look old

| Fault | View that shows it | Change |
| --- | --- | --- |
| The curved walls and the round doors have straight segments. | Along the corridor | Build smooth curves. |
| The outlines, slats and joints are only painted. | Square to the right wall | Build the large ones with real depth and soft shadows, as in the crew quarters. |
| The pipes overhead are a flat, blurred picture. | Looking up | Build pipes in a deep opening. |
| The panels on the deck are thin bent sheets. | At the damage | Give them a frame, a thickness and torn edges. |
| The line of lamps is a flat picture. | Square to the right wall | Set glass and tubes into a channel. |

## What must keep working

- The floor that the player can walk on does not change. The droid and Trask keep their places and their paths.
- Both round doors keep their movements. The ring of lamps in the first door must fit the wall of the crew quarters on its other side.
- The smoke at the damaged section stays.

## How to judge it

The corridor is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The walls no longer read as one long curve.
- The damage looks like the normal state of the ship, or it appears on both sides.
- The corridor looks blue like the crew quarters. It is pale and slightly green.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| Out of the quarters | `22.0 20.3 .3 0 -3 75` |
| Back towards the quarters | `40.0 20.3 .3 180 -3 75` |
| The damaged side | `30.5 20.3 .2 90 0 80` |
| The whole side | `30.5 20.3 .2 -90 0 80` |
| The deck | `27.0 20.3 .3 0 -35 80` |
| Overhead | `27.0 20.3 .0 0 45 90` |

## What was built

The command `tools/remaster/endar_spire/build.sh <folder>` builds the corridor together with the crew quarters. The shapes of the corridor are in `corridor.py`. The parts that came from the first version are in `carried/corridor.npz` and `carried/corridor-models.npz`.

The deck, the grates, the lamps, the red edge above the grates and the walls round the doors came from the first version. The locker panels, the faces of the ribs, the red strip under the lamps, the ceiling, the pipes, the damaged pieces and the covers on the deck are new. They follow the corner points of the original.

All six corrections were made. This table compares the pictures from the fixed cameras. The first number in each pair is the new corridor, and the second is the original.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| Out of the quarters | 100 and 99 | 35% and 28% |
| Back towards the quarters | 103 and 103 | 30% and 25% |
| The damaged side | 99 and 101 | 33% and 31% |
| The whole side | 126 and 123 | 16% and 13% |
| The deck | 101 and 97 | 20% and 20% |
| Overhead | 84 and 89 | 47% and 41% |

The room changed again on 30 December 2026. [The pass through the whole ship](endar-spire-pass.md) describes the changes, and the table above has the numbers after them.

These differences are left.

- The original paints soft dark shadows on the wall panels in the middle of the damaged bay. The new light is more even there.
- The tall lamps on the ribs stand in wide grey hoods in the original. The hoods of the first version, which stayed, are narrower.
- One red ceiling plate over the damage is dented in the original. The new one is flat.
- The lower panel to the right of the damage is twisted in the original. The new one is straight.
- The covers on the deck have clean edges. The brief asked for torn ones.
- The deck close to the player is a little lighter than the original's. It is (101, 124, 131), and the original has (90, 117, 121).
- The round door is darker than the original's. Its pale face is (105, 108, 102), and the original has (148, 152, 150).

## Changes after the crossing was built

The red paint is warmer and brighter now, because it was darker and more purple than the original's. The red wall round the far door was (48, 25, 35) and is (70, 35, 43). The original has (100, 44, 50). The round doors are grey instead of cream. The table above has the numbers of the newest build.

The ring of lamps round the hatch now also stands on the side of the crew quarters. In the original both rings belong to this corridor. Before, a dark band was visible there. The ring is a mirror image of the one on the corridor's side, and its shape follows the straight edges of the opening. `hatch` in `corridor.py` builds it.

The tall lamps stand in pale housings with the original's flat faces instead of dark boxes. The builder reads the faces from the player's own game. Two lamps on the left wall lean, as in the original. The slats of the ribs stop at the housings.

## The shadow over the lamps

The original paints a soft shadow on the upper wall, right above the line of lamps. The new wall was too bright there. On the whole side it had a brightness of 161 to 184, and the original has 74 to 94. The builder now lays a soft dark layer over that part of the wall, and the brightness is 86 to 135. `over_lamps` in `fittings.py` builds it for both corridors.

## The light after the station was built

The light of both corridors was corrected together with the light of the transfer station.

- The original's own ship lamps were still on. The mod colours these lamps blue for the crew quarters, so they made the corridors blue. `SHIP_LAMPS` in `corridor.py` names them, and they are off now in both corridors and in the station. The new lamps have a light blue-white colour instead.
- The amber display on each round door counted as a lamp and made the wall beside it yellow. It gives no light now.
- The lamps overhead and in the walls looked light grey under ray tracing. Their glass has a map of its glow now (`shining` in `corridor.py`), and it looks white, as in the original.
- `LEVEL` sets the brightness of a room. The bake makes all lamps of the room stronger or weaker until the room reaches it.
- The deck of this corridor is 13% darker than that of the crossing. The sunk fields in both decks are a little paler than the rest of the deck, as in the original.
- The soft shadow over the lamps left dark spots between the wall panels when ray tracing was off. The bake took the shadow for a solid sheet. `layer` in `build.py` prevents this in all rooms.
