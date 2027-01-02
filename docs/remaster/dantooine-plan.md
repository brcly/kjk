# Dantooine plan

The user asked on 30 December 2026 for the whole explorable area of Dantooine to become a showcase. Dantooine is the first planet after Taris. The player becomes a Jedi here, meets Juhani and finds the first Star Map. This page holds the plan for all areas. The page [Dantooine in the original game](dantooine.md) holds the research, and it decides what the planet looks like.

## The areas

The user decided on 30 December 2026 to start outside the Enclave, with the grass and the river. The round garden of the Enclave was begun before that and waits until the Enclave's turn.

| Order | Area | Module | What the player remembers |
| --- | --- | --- | --- |
| 1 | The grassland outside, which the game calls the Courtyard | `danm14aa` | Gold grass, the river, the bridge and the standing stones |
| 2 | The Jedi Enclave | `danm13` | The Ebon Hawk on its landing pad, the great trees, the Council and the training room |
| 3 | The Matale Grounds | `danm14ab` | The Matale estate and the river that leaves the land |
| 4 | The Grove | `danm14ac` | Juhani in the ruins |
| 5 | The Sandral Grounds | `danm14ad` | The Sandral estate with the freighter on its roof |
| 6 | The Crystal Cave | `danm14ae` | Lightsaber crystals and the kinrath |
| 7 | The ruins | `danm15` | The ancient droid and the Star Map |
| 8 | The Sandral estate | `danm16` | The feud between the two families |

## The kjk team's work

The kjk team builds its own remaster of the Courtyard at the moment. Its newest commits of 28 and 29 December 2026 name the Courtyard's evening sky, its river, its far land and its hanging plants. The engine parts are public, and this project uses them. The files of the area itself are not public. The user knows this and wants our own version of the Courtyard first.

## What makes a showcase

The first version of Dantooine from December 2026 was compared with the trailer of the KOTOR Remake. Its faults decide the main work now.

| Fault of the first version | Answer in this version | System of the engine |
| --- | --- | --- |
| Trees had thin crowns with separate leaves. | Full crowns on the original's trunks and arms | `crowns/<module>.toml`, `grow-crown` |
| Ivy was a flat band on the wall. | Thick ivy that hangs over the roof edges and grows down the walls | `flora/<module>.hanging.toml` |
| The sky was a painted picture. | A calculated evening sky with real clouds, a low sun and both moons | `sky/<module>.toml` |
| The land had few layers of distance. | Hills, rivers, cliffs and mist beyond the edge of the area | `distance/<module>.toml` |
| Everything was equally bright. | One strong warm sun, cool shade, and light that has an order | A split bake (`docs/SPLIT-LIGHT.md`) |
| Paving, pebbles and grass had strong grain at every distance. | Quiet materials with large soft changes in tone | `ground/<module>.toml`, `[[built]]` materials |
| Things met the ground without a trace. | Fallen leaves, moss and dust in corners and along edges | Cover layers of the ground |

## Rules for all areas

- The sun stands low in the same place in all outdoor areas. Two moons stand opposite the sun.
- The grass is gold and brown with a few pink flowers. The trees have pale swollen trunks and few thick arms.
- Buildings have pale concrete, red slatted wood, tapered towers and green growth on their roofs.
- All areas share one set of materials, plants, trees, lamps and doors. A shared part is improved once and shows everywhere.
- The layout and the collision do not change. Characters are out of scope.
- The user sees one finished room before the rest of an area is built.

## Juhani's ruins in the Grove

Juhani calls the Grove the place of their dark power. While Juhani is there, the light around the ruins turns crimson and thick haze lies between the pillars. The look follows the Grove in the KOTOR Remake trailer.

- `tools/remaster/dantooine/moods/danm14ac.toml` holds the colours, the haze and the hour. `shared.py` adds it to the sky file of the Grove.
- `tools/remaster/dantooine/moods/danm14ac.hanging.toml` lets moss hang from the old trees.
- `tools/remaster/dantooine/grove.py` makes 15 old trees on the ridges and hills around the ruins. The original has only the great tree there. The new trees stand where the player cannot walk.

The pillars, the paving, the great tree and the ground keep their places.

These points were tested on 31 December 2026:

- The red fades to the normal hour over 14 seconds after Juhani dies. It also fades after Juhani is spared, once they have walked out of the Grove.
- A saved game from after Juhani's death loads with the normal light.
- A player cannot walk to any of the 15 new trees. The lowest branch over the ground that a player can walk on hangs 2.31 metres above it.

## The rivers and the waterfall

`tools/remaster/dantooine/mod/water/materials.toml` holds the settings that every area shares. A file named after one area, such as `danm14ac.toml`, adds what only that area has. Such a file may hold the tables `[texture]` and `[fall]`. A `[liquid]` table in it is an error, and the engine then draws its own bright blue water. Every liquid therefore belongs in `materials.toml`.

These settings need the engine branch `dantooine-engine`:

| Setting | What it does |
| --- | --- |
| `streams` in `[fall]` | It parts the sheet of the waterfall into thick and thin streams. The value 0 gives one even sheet, and 1 gives the strongest streams. |
| `[[fall.stone]]` | It names a stone that stands in the water at the foot of a waterfall. `at` is the place where the stone meets the water, and `radius_m` is its radius in metres. White water and mist rise around it. |
| `[[fall.brink]]` | It names an edge over which a river leaves the area. `from` and `to` are the two ends of the edge. The water falls to the right of the way from the first end to the second. Froth and mist take the place of the original's white puffs there. |
| `vents` in `[fall]` | It lists the names of the original's smoke emitters that are vents of a house. Soft steam drifts from them in place of the white puffs. |

The rivers no longer mirror their own bed or the low banks. That mirror image made them look dry.

Grass and sedge grow in clumps on the pebbles between the meadow and the water. The layers `bank-carpet` and `bank-sedge` in `mod/flora/danm14aa.toml` make them. The engine grows no plants under the water.

## Clay and stone close up

One picture covers 24 metres of a clay wall, so a single metre of it holds few details. The script `near.py` paints two small pictures, one of clay and one of stone. The file `mod/surface/materials.toml` lays them over the large pictures. They repeat every 1.6 metres on clay and every 1.1 metres on stone. They only make the large picture lighter and darker, so every wall keeps its colours. They need no new light bake.

- The stones within 14 metres of the waterfall in the Grove wear thick moss, as in the original. The paint is `spraymoss` in `wild.py`, and `SPRAY` in `land.py` names the place. The name `dan_moss` already belongs to the ivy beds of the Enclave.
- The pillars at the ruins are pale grey stone that is baked together from broken lumps, as in the original. The paint is `ruin` in `materials.py`. It must stay different from the pebbles of the river bed.

## The Crystal Cave

The first version of the cave was too bright. This one starts from darkness, as the original does.

| Anchor of the original | What we built |
| --- | --- |
| The daylight at the mouth is gold, and it lights only the first bend. | Two lamps in the colour of the original's own lamp light the bend. |
| A faint grey light shows the way through the first passage. | Soft lamps without a visible source stand every 8.5 metres under the roof. |
| The crystals stand in clusters of blue, green, red, yellow and violet. | Every crystal keeps its place, its size and its colour. Each group of crystals has a lamp of its own. |
| The crystals are pale, and each of their faces has its own tone. | The paint has a dark half and a bright half, and the faces of a crystal take them in turn. The pattern lies 10 centimetres under the surface. |
| Mist lies on the floor. | The fog grid is dense at the floor and thin above it. |
| Pale lichen grows on the walls. | The rock material draws the lichen. |
| The kinrath eggs are olive domes with ring marks, and a ribbed red-brown collar holds each one. | `egg.py` builds and paints them with the same size and outline. Every kinrath egg in the game shares this model. |

`cave.py` builds the rooms and the lamps, and `cave_paint.py` paints the rock, the mud and the crystals. The settings are in `surface/danm14ae.materials.toml`, `looks/danm14ae.toml` and `water/danm14ae.toml`. The collision of the original stays.

Three things to know before changing it:

- The look file sets `wet_highlight` to 0.3. At the default of 4 the shine of the crystals on the mud turns white.
- The tiling by hexagons is off. It cut straight lines through the layers of the rock.
- The bake needs no sky, so `bake.sh` of the grassland does not fit. `KJK_BAKE_TEXEL=0.05` gives the shadows their shape.

## The ancient ruins

The ruins are a temple of the Builders, and the first Star Map stands in them. Five halls form a cross. An open, dark hall with many columns lies round them. The layout, the sizes and the collision are those of the original.

- `tools/remaster/dantooine/ruin.py` builds both rooms and writes the lamps. It turns every upright column round and carves the bands of the original into the stone. The description of the bands is in `SHEETS`.
- `tools/remaster/dantooine/ruin_paint.py` paints the stone. It reads the same description, so the paint fits the carving.
- `tools/remaster/dantooine/ruin_props.py` builds the sliding doors, the pillars, the obelisks, the war flags, the two computers and the Star Map. Many of these models also stand in other areas, such as the tombs on Korriban, Lehon and the Star Forge. The game keeps its own models there, because the new ones only appear in an area with our baked light. This was checked in five areas.
- The original has no lamps in the halls. Cool violet light now falls through 13 narrow wells in the ceiling. The well at (190.5, 135.3) lights the east computer, because beams block the light of the next well there. The ceiling lies at 27.9 m, and a lamp must stand below it.
- The engine gives each part of the Star Map its own lamp. These 28 lamps hid the map in white haze, so one soft blue lamp and one faint spot take their place.
- The user found the first version hard to read, because its dark joints, streaks and engraved lines were stronger than the shapes of the temple. Joints must stay faint here. Wear belongs in the shape of the stone and not in dark paint.
- The Star Map keeps the shape and the animations of the original. Its carvings follow the original's picture, with signs along the edges, framed panels and 14 gold stars on the ball. The light picture that appears when the map opens is still the original's. Every Star Map in the game shares this model.
- The user wants the ruins to feel like an old, run-down Sith temple with echoes of Korriban, and with carvings on the walls. `tools/remaster/dantooine/ruin_carving.py` draws them. The square spirals, the U-shaped holes and the diamonds follow the walls and floors of the original tombs on Korriban. The masks follow the original panels of these ruins. The signs are made up.
- The great columns show the Builders, the workers who carry stones, and the ball of stars. Their picture `rui_tall` repeats every 9.4 m. Small signs cannot be read on a wall that is 20 m high.
- `lost` in the same file decides where the stone has broken off and the carving is gone. About a fifth of the walls is lost.
- Carvings need light that runs along the wall. 20 lamps without haze shine down the great columns for that. They are listed in `RAKES`.
- A frieze of round, squatting Builders runs under the lattice, in the place of the original's round figures. The sunk ground behind figures is dark, because light alone does not show them from the floor.
- Sloped stones never take a part of a wall carving, because it would be cut off. The slopes beside the doors have their own picture `rui_rib`, which fits one slope exactly. Other slopes and the sides of these stones use `rui_plain`.
- The pictures of the walls, the great columns and the mask beams each have a second version with other scenes and other wear. `hash_place` shares them out, so that neighbouring columns differ.
- The teeth of the masks are only in the normal map. As real shapes they made the room file larger than the limit of 32 MiB.
- To see the Star Map open, run `module danm15 wp_player` in a script. The player then arrives inside the trigger.
- Columns that lean keep the original's exact shape. A builder that turned them round an upright line left a hole to the outside of the level.
- Neighbouring rows of carved blocks must share the corners on their common edge. Otherwise one can look through between them.
- The names of two models are swapped in the game. `plc_rnepillr` is the tall obelisk, and `plc_rneoblsk` is the pillar of blocks.
- The obelisks have a darker stone than the pillars. A pale obelisk behind the Star Map drew the eye away from it.
- The screens of the computers are invisible until a script switches the computer on. The signs on them are made up.
- The ruins use only one kind of door, `dor_lrk04`.
- After a change to the rooms, bake the light again. Without a matching bake the game shows the original props.
- The party screen opens when the player enters. A script must press `BTN_ACCEPT` and then `BTN_DONE` before it takes a picture.

## The inside of the Sandral estate

The estate is the home of Nurik Sandral. A ring of corridors with open skylights runs round a hall, six bedrooms, three storage rooms, a control room and a cell. These things must survive: the red-brown slatted wood, the grey concrete with its rows of raised blocks, the large white lamps in pairs, the two old trees in the hall, and the pale floor tiles between river pebbles.

The original draws the slats, the blocks and the ivy as flat pictures. Its light comes from painted beams below the skylights.

- `tools/remaster/dantooine/estate.py` builds all 20 rooms. Slats, louvres, mouldings and raised blocks become real shapes. It also builds new lamps and beds, rounds the two trees and writes the lamps below the skylights.
- `tools/remaster/dantooine/estate_paint.py` paints the wood, the concrete, the stone, the tiles, the pebbles, the metal, the cloth, the pipes and the crates.
- `tools/remaster/dantooine/estate_doors.py` builds the round door, the front door, the footlocker, the computer panel, the large locker and the two power units. The front door also stands outside the Matale and Sandral estates. The footlocker also stands on the Sandral grounds.
- `tools/remaster/dantooine/levels/danm16.txt` holds the brightness of each room for the bake.

What we learned:

- The skylights show the sky of the hour. The area is turned by 180 degrees against the grounds outside, so its sky is turned too.
- 39 soft lamps below the skylights take the place of the painted beams. The lamps of the hall must hang above the trees. Farther forward they are above the ceiling and light nothing.
- The pools have the water role `river` without a current. The role `pool` always draws foam and nets of light, and it ignores most numbers of its liquid.
- The lamps need a glow map. Without one they look grey in Enhanced lighting.
- Ivy takes its light from the wall 70 centimetres below its root. The wall right under the ceiling is almost black.
- After a change to the rooms, bake the ivy and then the light again.
- The player meets Nurik Sandral in the hall. The conversation starts by itself when a character stands there.

What is left:

- The baked light of this area takes 589 MB, which is more than any other area.
- On the Sandral grounds, tall grass hides the lower part of the footlocker beside the crashed swoop bikes.

## The rooms inside the Enclave

The Enclave is where the player becomes a Jedi. Corridors lead from the round garden to the training room, the chamber of the Jedi Council, three bedrooms and a droid workshop. These things must survive: the brick red mat under the wide shaft of the training room, the hanging wooden ring and the pool of light in the Council, the two trees behind glass, the grey concrete walls with their small lamps, and the red-brown slatted wood.

- `tools/remaster/dantooine/enclave.py` builds 18 rooms, which are the 17 inner rooms and the courtyard. The Enclave uses the same pictures as the Sandral estate, so `estate.py` does the work. The script also writes the 74 soft lamps of the area. Run it with `lamps` at the end to write only the lamps.
- `tools/remaster/dantooine/estate_doors.py` also builds the sliding door, the chairs and the repair table. The sliding door also stands 3 times on the grassland outside the Enclave.
- `tools/remaster/dantooine/courtyard.py` adds the trees, the rocks, the lawns, the ivy and the Ebon Hawk of the courtyard. It also shapes the two trees of the Council.
- `tools/remaster/dantooine/hawk.py` builds the Ebon Hawk, `hull_kit.py` holds the shapes it uses, and `hawk_paint.py` paints it. They come from the first version on the branch `kotor-remaster`. That ship was approved there, and it passed the checks again here. Its white and its red are lighter now, because the new evening light is darker.
- The ship needs two more files in the folder of the exported rooms. `m12aa_01p.glb` with its `.json` is the cockpit, which `kjk export-room ebo_m12aa --game k1` writes. `lda_ehawk01.png` is the original picture of the hull, which `kjk texture k1 lda_ehawk01` writes.
- `tools/remaster/dantooine/split_trees.py` splits a mesh that holds two trees. Without it, the crown of one tree grows across to the other one.
- `tools/remaster/dantooine/levels/danm13.txt` holds the brightness of each room for the bake.

What we learned:

- The original corridors are almost black, and their light comes from no lamp. Soft lamps stand for it. Compare the brightness with the original after each change, because lamps that looked modest on paper made the corridors 30 times as bright.
- Our rooms are between 1.1 and 3.7 times as bright as the original. The darkest corridors are raised the most.
- Rounded edges leave slits of about a millimetre where two parts meet at a T, and the sky shines through them. The old faces now stand 1 to 2 centimetres behind the new ones and close the slits. The search for holes does not see such slits, because it only counts patches of 10 centimetres.
- The search for holes must also load the original meshes that the room file does not hide.
- The sun used to shine through the walls for up to 6 seconds after loading, because the engine showed the area before its ray tracing structures held the rooms. The engine now waits for them. The branch `dantooine-engine` has this change.
- The shadow map of the grass knows no walls. The lawns of the courtyard lie higher than the inner rooms, so their shadow darkened every inner room to less than half. The grass of this area has no shadow map now.
- A file of a room can have 32 MB at most. The Ebon Hawk therefore has its own file, `rooms/m13aa_01a/hawk.glb`.

What is left:

- The stone benches in the round garden are redder than in the original.
- The paving of the courtyard is darker and redder in the evening than in the original.
- The ivy in the courtyard covers less of the wall than the painted ivy of the original.
