# The grassland outside the Enclave

This is the brief for the area `danm14aa`, which the game calls the Courtyard. It is the first area of the second Dantooine. The original game decides what the place looks like. The pictures of the KOTOR Remake only guide the mood and the level of detail.

## What must survive

1. The ground is wide, open and quiet. The grass is gold and brown, and a few pink flowers stand in it.
2. The Enclave lies low in the land. It has a flat dome, tapered towers, two long round wings with grass on their roofs, and terraces of pink stone.
3. Pale walls of folded clay stand along the paths, and long grass hangs over their upper edge.
4. Tall standing stones with green and yellow lichen lean in the grass. Dark stacked pillars mark the way to the ruins.
5. The sun stands low in the south at the direction 270 degrees. Two moons stand in the northwest. The horizon is pink, and flat-topped hills lie on it.

## What the game says

- "Dantooine is a peaceful and pastoral planet. There are few large communities."
- "Majestic fields, rolling plains, wide open terra firma."
- A quest near the bridge depends on a low sun that shines in the eyes of a witness.

## What looks old

| Fault of the original | Change |
| --- | --- |
| The grass is a carpet of flat cards that end at 30 metres. | Real blades in layers of short grass, long grass, ripe ears and flowers, out to the horizon |
| The clay walls are 11 to 40 flat faces with one stretched picture. | Folded walls with real depth, broken clay at the foot and grass that hangs over the edge |
| The standing stones have 60 to 160 triangles. | Finely divided stones with cracks and lichen that keep their outline |
| The drawn land ends 30 to 100 metres past the paths, and a painted wall stands behind it. | Rolling hills with grass, rivers and mist out to the horizon |
| The river is a dark flat strip. | Flowing water that mirrors the sky, with stones, foam and wet banks |
| The trees carry flat pictures of twigs. | Full crowns on the original trunks and arms |
| The Enclave's joints, ribs and niches are painted on flat walls. | Real shapes in the same stone and concrete as the round garden |

## Fixed cameras

The list is `context/dantooine2/views14.txt`. It has 14 views. The most important are `front` (the first look at the Enclave), `bridge`, `river-n`, `stones`, `cliff` and `hollow`.

## What would make it wrong

- The grass looks red, green or lavender instead of gold.
- Plants or stones fill the open ground or hide a creature, an item or a path.
- The far hills are higher than the Enclave's towers in the picture.
- The mist hides the towers from the bridge.

## Day and night

The user asked for a day and night cycle on 30 December 2026, as the kjk team's Tatooine has one.

- The sky turns once in 24 hours. A day lasts 48 real minutes. The hour comes from the game's clock, which a save keeps.
- The original evening is the hour 17.06. A new game starts its clock at this hour. The hour of the first arrival on Dantooine depends on how long the player has played before.
- The sun stands 65 degrees high at noon. It rises at about 5:30 and sets at about 18:30.
- The larger moon never sets. It stands highest at about midnight and lights the ground then.
- The low sun in the eyes of the witness is a part of that person's story. The game does not check the hour.
- The light on the ground is baked for eight moments, which are six places of the sun and two places of the moon. The game mixes them. `tools/remaster/dantooine/day.py` writes the list of moments.
- The Enclave, the Matale grounds, the Grove and the Sandral grounds have the same cycle. `tools/remaster/dantooine/shared.py` writes their sky files from the sky of the grassland. The original paints its sun at the direction 270 degrees in the grassland and the three grounds. The Enclave has another north, so its sky is turned by 137.5 degrees.
- The same script gives the three grounds the grass, the soil and the far hills of the grassland. Their rooms are still those of the original.
- The original's leaves shine by themselves. The game took each branch for a lamp, so the trunks glowed at night. `mod/lighting/kinds.toml` says that leaves are no lamps.

## What makes the land feel alive

The original already has some life of its own. Its grass moves, brith fly over the land, and kath hounds roam. The additions below keep to that. None of them stands in the player's way, and Classic lighting shows none of them.

| What | When | Where it is set |
|---|---|---|
| Seeds, midges and butterflies | By day | `[small_life]` in `mod/looks/danm14aa.toml` |
| Glowing insects | At night | The same table |
| Flocks of small birds | By day | The key `flocks` in the same table |
| Mist over the low ground | From about 4 to 9 in the morning | `[weather]` and `[fog_grid]` in the same file |
| Gusts that run through the grass | Always | The keys `wind` and `gust_length` in `[weather]` |

`shared.py` copies the file to the other three areas and sets the height of the mist for each.

## The rooms of the four outdoor areas

`land.py` builds the ground, the clay walls, the stones and the trunks. `building.py` builds what people built. `works.py` builds the silver tanks and paints the freighter. `falls.py` paints the two detail pictures of the waterfall.

- The original towers have 18 sides. They are cut finer and made round, and the corners of the original keep their places.
- The soil under arches, paving and bridges has a paint of its own, on which no plants grow. Otherwise the grass pokes through. The top of the river's clay bank follows the same rule under the bridge.
- Plants are drawn up to 150 metres away. The table `[far_grass]` in `mod/ground/danm14aa.toml` gives the ground beyond the look of grass.
- `mod/lighting/kinds.toml` lists what the engine must not take for a lamp. The leaves and the waterfall are on it, because both shine by themselves in the original.
- The table `[wet]` in `mod/water/materials.toml` keeps wet clay rough. The engine's own value makes it a mirror, and then every bump shows either the bright sky or the dark ground.
- The hills far from the walkable ground have a coarser shape, so that a room stays below 2,000,000 triangles.

## Size of the mod

The mod takes about 1.3 GB as it lies on the disk, and packing makes it only slightly smaller. The baked light takes 937 MB of it. The grassland has 284 MB, the Sandral grounds 211 MB, the Matale grounds 167 MB, the Enclave 162 MB and the Grove 115 MB. The textures take 250 MB. One `.kjkmod` package holds 256 MB, so the mod has to be shared as a folder or as a .zip file.

## Order of work

1. The land with its plants, its ground and its far hills
2. The clay walls and the standing stones
3. The river and its banks
4. The trees
5. The Enclave, the bridge and the terraces
6. The two speeders, the benches and the pillars
