# The pass through the whole Endar Spire

This file describes the pass from one end of the Endar Spire to the other on 30 December 2026. All rooms of the areas `end_m01aa` and `end_m01ab` were remade before it. The pass looked for parts that cut through each other, for gaps, and for anything that does not fit the original.

## How it was done

- Pictures were taken in five directions from places along the whole way through the ship.
- 215 fixed views were photographed in the original and in the new rooms. Their brightness was compared.
- Test rays were sent from many points in each room, with the neighbouring rooms loaded. A ray that leaves the new ship but not the original one shows a hole.
- The new crossing was searched for parts that lie more than 12 centimetres from every surface of the original.

## Faults that were found and fixed

| Place | Fault | Change |
| --- | --- | --- |
| The crossing, the junction, the hall and the starboard corridor | A pale band under the ceiling hid the curved line of light at each round corner. The original has no such band. | The light hangs in a narrow box of its own, and the pipes beside it run as high as in the original. |
| All round corners | The beams and the dark channel beside the ceiling were brighter than the straight parts. | They have the same soft shadows as the straight parts. |
| The starboard corridor | The pale beams showed brown, copper-like smears. | The beams have a dull paint and light of their own. |
| The gallery | A dark sheet behind the curved wall cut ragged edges into the upper panels. | A new sheet follows the curve 11 centimetres behind the wall. |
| The gallery | The strips with pipes stopped at a box in the middle and were too dark. The lamps at the feet of the poles did not shine. | The pipes run from the deck to the ceiling, and the lamps shine white. |
| The bridge | The poles on the desks had torn collars and the wrong colours. | Ten new poles have a dark core and a pale shell, which covers one side above the foot. |
| The crossing | A dark box stood on the deck. The original has none. | The box is gone. |
| The hall | Space was visible through hairlines beside the damaged door of the alcove. | A closed box lies behind the wall. |
| The curved corridor | Stars were visible through dark slots over the door. | A plate closes them. |
| The frames of the round doors | The edges were ragged and covered up to 4% of the lamps. Loose blocks stood at the upper corners. | The edges follow the curve of the lamps, and the corners are closed. |
| The arches in four rooms | The pale band beside the upright lamps ended before the edge. | The band goes on to the edge, as in the original. |
| The corridor south of the last stand | The southern half of the deck was up to 50% too bright. | A soft shadow lies on it. |
| Several rooms | The pipes under the ceiling were too blue, and the walls round the doors had no shadow. | The pipes have neutral colours, and the walls have soft shadows. |

## The second round

The user asked for the differences that were left after the pass. These changes were made on the same day.

| Place | Difference | Change |
| --- | --- | --- |
| The red ceilings of all corridors and of the gallery | The red had dark blotches and hardly any lines. | A new red paint has low plates with thin shadows, small slots and fine chips. |
| The arches in the four halls | The red had the same blotches. | The arches have the new red paint. |
| The fallen plates south of the last stand | The red had cloudy stains. | The plates have the red paint with small chips and without lines. |
| The gallery | The strips with pipes had no end plates, the upper panels had one row and wide joints, and the small desk screens were black. | Each strip has a red plate at its foot and a brown one under the ceiling. The panels have two rows and narrow joints. The screens are a dim amber. |
| The gallery | The desks had a dark box and two small blocks in front. | Each desk has a sloped front with a groove and a brown pad, as in the original. |
| The gallery | The hatch of the closed pod had long brown wedges. | It has a hub, six brown fields, pale plates and six pale spokes, as in the original. |
| The room of the last stand | The round screens looked too large. | They are 20% smaller. |
| The room of the last stand | Test rays left the room at the sill of the east door. | A plate closes the sill. |
| The three halls with consoles | The long lamps had small green marks. | The lamps are plain white. |
| The corridors beside the bridge and south of the last stand | The recess round the small lamps on the ribs was pale, and the channels beside the ceiling were black. | The recess is dark, and the pipes in the channels are grey. |

## The third round

The user asked for the things that were still wrong. These changes were made on the same day.

| Place | Difference | Change |
| --- | --- | --- |
| All areas with ray tracing | Ceilings were nearly black for 2 to 3 seconds after the game had loaded. | The engine now waits until the rooms are ready before it traces the bounced light. The red ceiling of the curved corridor has a brightness of 44 in the first picture after loading. It was 11 before. |
| All rooms | The brightness of many views differed from the original. | The strength of each lamp was worked out from the pictures of all views. The factors are in `balance.json`. Seven doors that were too dark have a soft lamp in front of them. |
| The grates of all corridors except the first | The bars were even. | They have wide pale plates and pairs of dark slots every 60 centimetres, as in the original. |
| The damaged round doors | The holes showed straight pipes. | The holes have torn metal, bright shot holes and torn pipes. |
| All corridors | The joints between the wall panels were too wide. | They are 30 millimetres wide instead of 45. |
| The hall and the gallery | The closed doorway had smooth conduits and a shutter with nine even fields. | It has 18 lanes of pipes with cross pipes and small boxes, and a smooth red shutter with pressed plates. |
| The junction | The deck was even. | A soft dark ring lies round a pale spot in the middle. |
| The junction | Some pipes under the ceiling were too pale. | They are greyer. |
| The curved corridor and the starboard corridor | Thin plates under the red ceiling caught the light and showed bright pink lines. | The plates are gone. The red paint shows such plates already. |
| The starboard corridor | Thin pipes were missing beside the thick pipes. | Three thin pipes run between the thick pipe and the line of light. |
| The three halls with consoles | The poles were pale all round, too thin or in the wrong place. | They have a dark core and a grey half shell, and they stand where the original's stand. |
| The power hall | Two short pipes hung from the ceiling and held nothing. | They are gone. |
| The power hall | The slats under the windows were too black, and the long console had plain blocks. | The slats are grey, and the blocks have pressed plates. |
| The bridge | The walls beside the star charts had small panels and were not green enough. | The panels are larger, and the paint is darker and greener. |
| The room of the last stand | The frames of the round screens were grey. | They are nearly black. |
| Several rooms | Stars were visible through thin gaps, for example over the south door of the curved corridor. | Dark plates lie behind the gaps. Their places are in `stoppers.json`. |

## Result

- The brightness of the 215 views differs from the original by 2.9% on average. 207 views are within 10%, and the largest difference is 14%. The crew quarters are not counted here.
- `kjk playthrough` met all 55 goals from the crew quarters to Taris.
- The game holds 60 frames per second at 1600 by 900 with ray tracing on.
- The game did not crash during the last runs.
- 26 of about 2.6 million test rays still leave the ship through hairlines. Before the dark plates were added, it was 69 of about 4.4 million.

## What is left

- With ray tracing on, the light on the ceiling still changes a little during the first 3 seconds after loading. In the junction the brightness falls from 69 to 55.
- The door to the escape pods was photographed only while it was closed, because the game keeps it locked while enemies are near. The playthrough walks through it.
- The brief of each room lists its own differences.
- No second person has reviewed the ship.
