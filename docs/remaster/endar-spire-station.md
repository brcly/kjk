# The transfer station of the Endar Spire

This is the brief for the room `m01aa_04a` in the area `end_m01aa`. It lies behind the north door of the crossing. The original game was studied without mods on 28 December 2026.

## Place and moment

The player and Trask come out of the long corridor into a wide room. Two Sith soldiers stand beside a long table. Boxes and drums are piled along the west wall, and a dead crew member lies beside the south door. The way on is the round door at the north end.

## What the original shows

The room is 16 metres long and has the same outline as the crew quarters. These things must survive.

1. **The three red arches.** They run over the ceiling and down both walls. A white line of lamps lies overhead in each arch, and an upright lamp stands on each side.
2. **The long table.** Two grey tops with round ends hang on a dark brown drum with white rings. Two thin poles hold the drum from the ceiling.
3. **The console bays.** Dark brown consoles stand between the arches on both sides. A band of white lamps runs above them, and an open grate lies in front of them.
4. **The two ends.** Each round door stands in a red wall. Two tall white lockers stand beside each door.
5. **The deck.** Dark red pads lie in groups of four on a grey deck.

## The first version of this room

The first version is on the branch `kotor-remaster`. Its table, consoles, grates, panels and ceiling boxes are smooth and have real depth, so they were kept. These parts differ from the original.

| Difference | Correction |
| --- | --- |
| The arches have wobbly edges and pale rims. | Use the approved arches of the crew quarters, with red rims and with all lamps lit. |
| The deck, the ceiling and the reds have the colours of another room. | Mix the paints again from the colours of this room. |
| A dark plate closes the far side of the north doorway. | Remove it and build the ring of lamps on that side too. |
| The walls are as bright beside the arches as between them. | Paint soft shadows beside the arches, as the original does. |
| The bays beside the south door have the parts of the other bays. | Build the original's lockers, red strip and red slats there. |
| The deck has one even brightness. | Darken the deck and leave the original's pale pools of light on it. |
| The six crates are white with bright red, and they have the wrong shape. | Build them again from the original's shape, pattern and colours. |
| The footlocker is dark blue. | Paint it nearly white with a slight violet tone, as in the original. |
| The pads lie so close to the deck that both flicker. | Raise the pads by 6 mm. |

## What must keep working

- The floor that the player can walk on does not change. The soldiers, the boxes and the body keep their places.
- Both round doors keep their movements.

## How to judge it

The room is wrong if one of these things happens.

- A person who knows the game does not name the place at once from a small picture.
- The arches show straight segments, or a gap shows between an arch and the wall behind it.
- The table does not stand out dark against the pale room.

These are the fixed cameras. The numbers are x, y, z, the direction, the tilt and the width of the view.

| View | Camera |
| --- | --- |
| Towards the north door | `46.5 52 .3 100 -4 75` |
| Back from the north door | `43.9 65.9 .3 -80 -4 75` |
| Along the east side | `48.2 55 .3 90 -4 75` |
| The boxes | `43.4 59 .2 180 -8 75` |
| The consoles | `46.9 59 .2 0 -8 75` |
| The table | `47.4 55.4 .5 120 -25 70` |
| Overhead | `46.8 57 0 90 50 90` |
| Across the room | `48 63 .3 -110 -18 75` |
| The south end | `47.5 57.5 .3 -105 -3 75` |
| From the south-west corner | `43 53.5 .2 55 -5 75` |

## What was built

The command `tools/remaster/endar_spire/build.sh <folder>` builds this room together with the three rooms before it. The shapes are in `station.py`. The parts that came from the first version are in `carried/station.npz`.

The arches come from `deskwall.py`, which also builds them for the crew quarters. The red faces above the arches, the pale faces beside them, the walls over both doors and the soft shadows are new.

The crates are in `crate.py`. Each crate has a grey frame, a sunken olive panel, dark red plates, slats on both ends and three red stripes on the top. All of these are real shapes. The crates stand in the places of the original's crates. The first version had one of them 31 cm too far to the side, and the new one stands in the right place.

The function `deck_light` in `station.py` says how bright each place on the deck is. A dark see-through layer on the deck uses these numbers. The pools of light are the places where the layer is clear.

The places in `DARKENED` turn off the original's own lamps. They must not reach beyond the north door. The next corridor is still the original's, and it turns dark and blue without those lamps.

## Results

This table compares the pictures from the fixed cameras. The first number in each pair is the new room, and the second is the original in Classic lighting. A pixel counts as dark if its brightness is below 60 of 255.

| View | Mean brightness | Dark share of the picture |
| --- | --- | --- |
| Towards the north door | 96 and 101 | 28% and 21% |
| Back from the north door | 87 and 95 | 32% and 20% |
| Along the east side | 97 and 96 | 34% and 29% |
| The boxes | 104 and 114 | 25% and 20% |
| The consoles | 98 and 103 | 27% and 23% |
| The table | 84 and 94 | 33% and 29% |
| Overhead | 134 and 131 | 13% and 10% |
| Across the room | 88 and 99 | 28% and 20% |
| The south end | 85 and 80 | 33% and 34% |
| From the south-west corner | 92 and 93 | 28% and 26% |

The deck was also measured from above in 1305 squares of 25 cm. Half of the squares are darker than 97% of the original's brightness, and half are brighter. 83% of the squares are within 25% of the original.

These checks were made with ray tracing on at 1600 by 900.

- The game holds 60 frames per second in three measured places. The render passes that can be timed took 3.2 to 5.0 milliseconds of graphics time in an earlier build. They take 1.8 to 2.4 milliseconds in the original.
- The game uses 2080 MiB of video memory in this area with all four new rooms. The original uses 464 MiB.
- 21 of about 3.6 million test rays leave the room through hairline slits.
- The player walks north along the table and west across the room to the same places as in the original.
- Both doors were opened with a local test layer, because the story keeps them locked. They look right from both sides.
- The room looks right with Enhanced lighting, with Enhanced Lightmaps and without ray tracing. Classic lighting shows the original room.
- `kjk mod check` finds no fault in the mod.

The fight in this room and an independent review have not been done.

These differences are left.

- The pale pools of light on the deck are weaker than the original's. The pool behind the drum is 25% darker, and the one beside the table is 14% darker. The original's pools also have sharper edges.
- The south door is 16% darker than the original's, and the white lockers beside it are 13% brighter.
- The pale curved walls beside the arches are up to 24% brighter than the original's.
- The room is 8% to 11% darker than the original in three views. These are the view back from the north door, the view of the table and the view across the room.
- The inner faces of the arches are 9% darker than the original's.

An earlier list said that the sides of the consoles were 72% too bright. The measured spot was on the low lockers in the south bays and not on a console. Those lockers are now within 3% of the original. The same list said that the dark pad on the table was 73% too dark. That spot lay across the edge of the pad. The top of the pad is within 1%.
