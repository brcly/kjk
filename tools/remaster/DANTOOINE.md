# Dantooine · The grassland outside the Enclave

This is the working brief for the area `danm14aa`. The original game decides what Dantooine looks like. The KOTOR Remake pictures only guide the mood and the level of detail.

## What the game says

These lines come from the game's own text (`dialog.tlk`). The number is the line's place in the file.

- "Dantooine is a peaceful and pastoral planet. There are few large communities." (1923)
- "It's all plains and herders and small settlements." (2805)
- "majestic fields, rolling plains, wide open terra firma" (6501)
- "Climate: Temperate grassland. Native Species: none native, now settled." (38691, shortened)
- "I couldn't see it that well, mind you, cause the damn sun was in my eyes." (8634) A quest in this area depends on a low sun near the bridge.
- Kath hounds and iriaz live on the plains. Settlers carry weapons there (8471, 8472).

## What the original shows

- The painted sky holds a sun close to the horizon. It stands at a yaw of 268.8 degrees and 7.9 degrees above the horizon, measured from three views.
- The sky also holds two moons, thin evening clouds, a pink horizon and flat-topped mountains.
- The grass is gold and brown with a few pink flowers. Classic lighting is the reference, because Enhanced lighting makes the grass redder.
- The Enclave has pale walls with a slight purple tint, tapered towers and pink stone terraces with grass on their roofs.
- Cliffs with a lip of hanging grass, standing stones with moss, and a few broad trees with thick pale trunks stand far apart in open ground.

## What to protect

1. The wide, open and quiet ground. Extra plants must not fill it.
2. The outline of the Enclave towers, the standing stones and the cliff edges.
3. The gold and brown grass, the two moons and the sun's place in the sky.
4. The small number of buildings and people.

Other Star Wars sources describe lavender grass. Search summaries of Wookieepedia say that this is a seasonal tint after spring rain. The original game shows gold grass, so the grass stays gold.

## Light and air

A room file may bring only a sun (`sun` without `surfaces` and `cuts`). `danm14aa/m14aa_01b` brings the sun of this area. The sun lights the rooms, the characters, the air and the grass, and it goes out when the original graphics are shown.

The grass finds out once, while the area loads, which tufts the sun reaches (`sun_shade.rs`). Its shader then adds the sunlight, the light that passes through the blades, and darker roots.

### Light textures

The original's light textures are 16 to 256 pixels wide, and the low sun is painted into them. With the remaster's real sun on top, sunny places were lit twice and turned a flat orange.

`dantooine_light.py` and `skylight.cpp` make new light textures at four to eight times the size. They hold the light of the painted sky and the sunlight that bounces off the ground and the walls. They leave out the direct sun, because the renderer adds it with real shadows. Run the bake again after any change to a shape, to the sun or to the sky.

A room's `finishes` in the pack can name a light texture as well as a surface texture. Classic lighting has no real sun, so an area that loads under Classic keeps the original's light textures. The engine makes this choice while the area loads.

## Grass

The remaster draws separate curved blades in place of the original's flat cards (`crates/game_grass/src/blades.rs`). Each of the area's 125,211 original clumps grows its own blades, so grass stands only where the original game has it. A clump keeps the kind that the game gave it, which is short, russet, gold or with flowers.

- A clump has up to 40 blades within 5 metres of the camera. The number falls with distance, and the last blades shrink into the ground between 135 and 165 metres.
- The original's cards were gone at 30 metres.
- Gusts of wind roll over the whole field.
- The flowers are the original's closed lilac buds. A few clumps near the original's flowers also become flowers, so that they stand in small drifts.
- `KJK_GRASS_BLADES=off` keeps the original's cards in a remastered area. Classic lighting always keeps them.

## Cliffs, stones and ground

`dantooine_paint.py` paints four materials from scratch: `dr_cliff`, `dr_stone`, `dr_ground` and `dr_gravel`. The average colours of the original textures set their tones. The cliff keeps the original's pointed clay buttresses, dark lip and broken stone along the foot. The stones keep their green and yellow lichen on pinkish grey rock.

`dantooine_land.py` reads the rooms that `kjk export-room` writes. It divides the original's 17 cliff meshes and 63 stone meshes finely, rounds them and moves their surface along its normals. Every piece keeps its place, and collision does not change. The ground keeps its original shape and only gets the new material. So does the gravel, apart from the bed of the river.

The original paints long grass on the cliff lips, at the foot of the cliffs, round the stones and on the far hills. The modeller plants clumps there (`plants` in the room file), and `blades.rs` draws them like the rest of the grass.

```
kjk export-room --game k1 danm14aa --out rooms
python3 tools/remaster/dantooine_paint.py paint
python3 tools/remaster/dantooine_walls_paint.py art paint
python3 tools/remaster/dantooine_speeders_paint.py paint
python3 tools/remaster/dantooine_fittings_paint.py art paint
python3 tools/remaster/dantooine_props_paint.py art paint
python3 tools/remaster/dantooine_sky.py rooms art paint
kjk export-model --game k1 --out props/plc_rubble.glb plc_rubble
kjk texture k1 lda_leaf02 --out leaf
g++ -O3 -march=native -fopenmp -std=c++20 -o skylight tools/remaster/skylight.cpp -lembree4
g++ -O2 -std=c++17 -I$MESHOPT/src -o reduce tools/remaster/reduce.cpp $MESHOPT/src/*.cpp
python3 tools/remaster/dantooine_land.py rooms paint leaf/lda_leaf02.png art skylight reduce props stage
```

`art` is a folder of PNG files that `kjk texture` writes. It holds the original's wall, floor and sky textures and every `m14aa_01*_lm*` light texture, `plc_chair1` and `plc_rubble`. Take them from a game folder without texture mods.

`MESHOPT` is the source folder of the meshoptimizer library, version 0.22 or later.

The last command needs the Python packages `blake3` and `lz4`. It also needs Blender, which bevels the walls of the Enclave. `KJK_ROOM_ART=stage` loads the result.

## Trees

The area has 18 trees. Each has a swollen pale trunk, a few thick bare arms and a thin crown. This outline marks a tree as Dantooine's, so it must stay.

- `dantooine_paint.py` paints two barks, `dr_bark` for the larger trees and `dr_bark2` for the smaller ones. Both keep the original's golden skin above and its pale, folded roots below.
- `dantooine_land.py` divides the original trunks into smaller triangles and adds a little depth. The trunks do not move.
- The original hangs 395 flat pictures of a small tree on the arms. `dantooine_trees.py` replaces each picture with a real branch. The twigs end where the picture has leaves.
- The leaves are separate shapes that `blades.wesl` draws and moves in the wind. They are dark olive with a few yellow ones, as in the original picture.
- The leaves show under Classic lighting too, and they stay when the player turns the grass off.
- The leaves cast no shadows of their own. The trunks and branches do.

## The Enclave

`dantooine_walls.py` rebuilds the walls, floors, towers and dome from the original's own meshes. The outline and the collision do not change.

- Round parts, such as the ends of the wings, get more sides. The four towers stay flat.
- `blender_dantooine_bevel.py` rounds every hard edge by 1.5 to 10 centimetres.
- The original only paints its joints, ribs, niches and louvres. The modeller cuts the meshes along those lines and moves the surface, so that they become real shapes and cast real shadows.
- The niches in the two walls beside the doors are only 1.2 centimetres deep, because the doors stand close behind those walls.
- `dantooine_walls_paint.py` paints 11 materials. The average colours of the original textures set their tones.
- The ivy on the wings has painted leaves on the wall and real leaves in front of it. The real leaves use the same system as the trees.
- The light is baked on the shapes before the ribs and joints are cut. This keeps the light textures free of noise.

### Doors, lamps and blast marks

`dantooine_fittings.py` builds these parts, and `dantooine_fittings_paint.py` paints them.

- All four doors use the game's model `dor_lda03`. Its 13 visible sliding parts get new shapes of the same size, so the game's own animation still moves them. The slats, the lock with its two blue lights and the bolts at the foot are real shapes.
- The lamps are glowing tubes in metal frames. They stand where the original paints them.
- The pockets with pipes beside two of the doors hold real pipes.
- The blast marks on the floors keep the outline of the original's picture. They lie 6 millimetres above the paving instead of 5 centimetres.
- Grass no longer grows through the bridge, the walls or the two speeders. The modeller removes every added clump that has a floor, a wall or a speeder less than 1.1 metres above it.

## The sky

`dantooine_sky.py` paints the five sky pictures again at four times the size. The top picture is twice the size.

- The original's pictures, slightly blurred, set the colours and the place of every cloud bank, the sun, the two moons and the hills.
- The fine structure of the clouds, the surface of the moons, the flat-topped hills and the plain are new.
- The painter follows the real shape of the sky mesh, which bulges outwards. This makes the pictures join without a visible seam.
- The light bake still reads the original's sky, because its broad colours are the same.

## The speeders

Two landspeeders stand near the start. One is red and tan, and the other is blue. `dantooine_speeders.py` builds both of them new, and `dantooine_speeders_paint.py` paints their materials. `hardware.py` holds the shapes that any vehicle or machine can use, such as hull plates, louvres, pipes and seats.

- Both keep the original's outline, size, place and paint colours. Their collision does not change.
- The hull plates, seams, louvres, seats, instruments, pipes and engine nozzles are real shapes. The original paints them on 698 triangles for the red speeder and 892 for the blue one. The new models have about 78,000 and 64,000.
- The windscreen and the two canopies are glass that the player can see through.
- The game's own model stays underneath, so its animations and effects still work. Each part of it that shows gets the new shape (`rig` in the room file).

## Benches, rubble and the river

`dantooine_props.py` builds these parts, and `dantooine_props_paint.py` paints them.

- The four benches keep their size, pale green stone and sunk panels. The frames, gaps and steel brackets are real shapes.
- The nine piles of rubble keep the original's five stones each. The stones are divided finely and get cracks and uneven faces.
- The original's river bed lies about half a metre below the water. The engine's own water draws foam wherever the water is shallow, so foam covered most of the river. The new bed is up to 1.1 metres lower so that the water has visible depth.
- 1,500 loose stones lie along the edge of the water. They have no collision.

### The water

The engine's own water mirrors a fixed picture and covers shallow water with foam. The river has its own shader instead (`river` in `odyssey_water.wesl`).

- The setting `riverflow` in a water texture's TXI file turns it on, and gives the speed of the current in metres each second. No other water in the game changes.
- The water mirrors what is on the screen. Where the mirrored ray leaves the screen, it mirrors a cube map of the painted sky (`dr_watersky`, which `dantooine_sky.py` makes).
- The bed shows through the water, bent by the ripples. Deeper water is darker and bluer.
- The ripples move downstream, which is south. That is the way the original's picture moves.
- Foam appears only in thin water along the banks and around rocks.
- `dantooine_props.py` makes the river's surface with smooth bends. Its texture coordinates are metres divided by 4, across the river and downstream. The shader needs them in that form.
- Classic lighting keeps the game's own way of drawing water, but reflects the painted sky.

## Inside the Enclave

The area `danm13` is the inside of the Enclave. A line in the game calls the Academy "a place of mental and spiritual healing" (9632). `dantooine_enclave.py` has rebuilt the landing courtyard, the round garden, the Ebon Hawk, the Council chamber, the training room, the corridors, the three bedrooms and the workshop.

These things must stay recognizable:

- the layout, and the sloped concrete walls with ivy on the roof edge
- the tapered towers on the skyline
- the red slatted doors and wall panels
- the pale square paving with pebbled borders
- the old trees in red stone planters with blue-white lamps
- the low sun and the two moons

The courtyard and the garden use the same builders as the grassland for walls, trees, stones, grass, lamps, doors, sky and light. These points are different:

- `dantooine_enclave_paint.py` paints seven materials that only this area has. They are `dr_cast`, `dr_frieze`, `dr_frame`, `dr_rib`, `dr_board`, `dr_pebbles` and `dr_flags`.
- The slots and raised blocks of the seats, the steps of the metal frames and the gaps between the wooden slats are real shapes.
- The painted sun stands in slightly different directions from the courtyard and the garden. The real sun uses the way between them.
- The high walls hide much of the sky. The light bake makes the sky 1.6 times as bright here, so that the shade does not turn black.
- Plain walls that the player never sees stand behind the walls on the sun's side. They stop sunlight from shining on the edges of the louvres.
- The ramps and basins (`LEDGES`) keep their exact original shape, because their thin ledges tear when they are rounded.

```
kjk export-room --game k1 danm13 --out inside/rooms
kjk show k1 m13aa.git --module danm13 > inside/git.txt
python3 tools/remaster/dantooine_enclave_paint.py inside/art paint
python3 tools/remaster/ebon_hawk_paint.py paint
python3 tools/remaster/dantooine_enclave.py inside/rooms paint inside/art inside/git.txt skylight reduce inside/pack
python3 tools/remaster/dantooine_enclave.py inside/rooms paint inside/art inside/git.txt skylight reduce inside/halls --halls
python3 tools/remaster/dantooine_enclave.py inside/rooms paint inside/art inside/git.txt skylight reduce inside/corridors --corridors
python3 tools/remaster/join_packs.py stage inside/pack inside/halls inside/corridors both
```

`inside/art` holds the original's textures of this area and every `m13aa_*_lm*` light texture. It also holds `lda_flr01`, the five sky textures and `lda_leaf02`. Run the other painters first, because this area shares their materials. `KJK_ROOM_ART=both` loads both areas.

### The Council chamber and the training room

The two rooms are `m13aa_04a` and `m13aa_03a`. The option `--halls` builds them without the courtyard and the garden. `dantooine_halls.py` makes their furniture and their extra light.

- The 37 seats keep the original's bent shape, bright rims and the light on their backs. Each one stands where the original's stands and faces the same way.
- The nine benches, the five lit shelves and the four panels of the red mat are real shapes. The mat has padded edges.
- `dantooine_enclave_paint.py` paints six more materials for these rooms. They are `dr_beam`, `dr_mat`, `dr_seat`, `dr_seatrim`, `dr_shutter` and `dr_shaft`.
- The plain concrete is `dr_shutter`, which shows the joints, boards and bolt holes of its wooden forms. `metres` maps it in metres, because the original's texture is stretched on the tall walls.
- `beam` is the shaft of daylight under the Council chamber's skylight. It is 14 see-through sheets around one axis. It ends 2 metres above the floor, because a player inside it would see only white.
- `relight` gives every new part the light of the original part that it replaces.
- The outer walls and the ceiling of the Council chamber (`PANELS`) stay flat, because rounding them opens gaps to the sky. `backing` puts a second wall 5 centimetres behind every wall, which closes the thin gaps at the joints.

The original lights these rooms far more than the sky above them could. The bake makes up for it in four ways:

- `daylight` puts soft lights under each skylight. A dark tube gathers the Council chamber's light into a pool on the floor. Two more lights reach the red walls of the training room. The game never shows any of them.
- Light bounces six times indoors, and the lamps are four times as strong.
- `shell` puts dark sheets around the rooms, so that the sky does not shine in behind the boards.
- `LIFT` brightens the shade and leaves the bright spots alone.

The baker also smooths the light over neighbouring texels of one flat surface. It does this only indoors.

### The corridors, bedrooms and workshop

The option `--corridors` builds 11 corridor rooms, 3 bedrooms and the workshop (`m13aa_06a`). `dantooine_corridors.py` makes their skylights, lamps, pipes, seats, beds and light.

- The original paints windows and pipes on one texture (`lda_window01`). `windows` finds every flat part that uses it. Windows become ribbed glass in a steel frame, and pipes become real pipes.
- The corridors have more daylight than the original's. The ceilings above the louvres at three corners (`CEILINGS`) are now glass. The original has plain concrete there.
- `daylight` puts sheets of light under the skylights for the bake. `LAMPLIGHT` gives the lamps on the walls their warm colour.
- `shell` shows dark sheets around every room. The original has such a box but does not show it, so the sky was visible through gaps between the wall panels.
- `shelves` finds the lamps on trays. `without` removes the original tray, and it drops the points that no face uses. The game refuses a room that has points without a direction.
- The workshop's grabbers (`clamp1` and `clamp2`) stay the original's.
- `dantooine_enclave_paint.py` paints five more materials for these rooms. They are `dr_daylight`, `dr_haze`, `dr_sheet`, `dr_blanket` and `dr_rail`.

Two environment variables make it faster to try new settings. `KJK_BAKE_RAYS=48` gives a quick and noisy bake. `KJK_BAKE_CACHE` names a folder that keeps the raw results, so that a new `LIFT` does not need a new bake.

### The Ebon Hawk

`ebon_hawk.py` builds the ship from the original's own mesh. The outline, the place, the open ramp, the landing legs and the collision stay the same. The cockpit window keeps the original's shape.

- Every flat face is cut into hull plates with gaps. The plates of the round hull lie like the slices of a cake, with seams along the same circles. Sharp edges of the hull are rounded.
- The original's texture decides where the ship is red, ochre and white. The builder cuts the plates along the same borders.
- `ebon_hawk_paint.py` paints two sets of maps for each colour. The plain set has fine panel lines, slots and rivets. The set that ends in `_rim` runs along the border of a plate, with dirt in the seam and bare metal on the rounded edges.
- `dress` spreads raised panels, vents, hatches, pipes and small boxes over every flat face without overlaps. The belly gets half as many.
- `machinery` builds pipes, valves, ribs and boxes where the original only paints them. A larger `scale` gives fewer parts, which saves triangles in places that a player on the ground cannot see.
- The KOTOR Remake's Ebon Hawk is the model for the engine housings with rings, the glass dome on the turret, the rounded nose and mandibles, the fittings on top of the nose, the silver plates at its corners, the rows of six lamps, the rails and collars on the round hull, and the angular gun muzzles.
- The original has no surfaces where a player on the ground cannot see them. These places are open from above. `caps` finds every open edge loop and closes it with hull plates or machinery. `tops` covers the nose and the mandibles by hand. Only the ramp's doorway and the cockpit window have no cover.
- One dark core lies 4 centimetres under the whole hull and shows from both sides. It has no gaps, so a slit between two parts never shows the sky behind the ship. The core leaves out the floor over the ramp, so that a player below can look up into the shaft.
- The dark parts of the original's slots and of the ramp's shaft are bare metal plates. `trim` puts metal rails along the edges of the mandibles' slots. `backed` gives thin parts a back side.
- `cockpit` replaces the dark box behind the window with the cockpit from the game's own ship interior, room `m12aa_01p` of the area `ebo_m12aa`. The windows of the two match, so `inside` places every part behind the right pane. The interior is about twice as large as the hull allows, so it is made smaller. The seats keep their proportions. The room file names the interior's textures and does not contain them, so the window shows the same cockpit that the player walks through, also with a texture mod. `daylight` paints its light map. Export the room with `kjk export-room --game k1 ebo_m12aa m12aa_01p` into the folder of the exported rooms. The light bake only reads rooms whose names start with `m13aa_`, because the cockpit's own coordinates lie inside the Council chamber.
- `frames` adds seals around the panes and brackets on the red struts.
- The light bake and the grass still use the original hull. Its outline is close enough for both.
- The other areas have their own models of the ship. This builder has only been used for `danm13`. The freighter in the Sandral Grounds uses its hull plates and fittings.

## Memory

- `dantooine_land.py` merges triangles where the surface moves by less than 3 millimetres. The limit is 6 millimetres for bark and standing stones and 10 millimetres for cliffs.
- The roughness maps have half the width and height of the colour maps.
- On Linux, the game gives the memory that a load freed back to the system when the loading screen lifts (`lifecycle_view.rs`).

## The Matale Grounds

The area `danm14ab` lies next to `danm14aa`, and two paths join them. `dantooine_land.py --area danm14ab` builds it with the same cliffs, stones, trees, grass and sky.

- The sky mesh of this area is turned by 1.5 degrees. The builder finds the way to the sun from the painted sky. The drawn sun stands within 0.2 degrees of that place.
- `dantooine_estate.py` builds the parts that only the estates have, and `dantooine_estate_paint.py` paints them. These are the two doors (`dor_lda01`), the chimneys, the long windows and the beacons.
- The water keeps the original's course. Its surface is evened out above the waterfall. The bed below it was lawn, so a sheet of gravel lies on the lawn wherever it is under water.
- The blocks of stone along the river have broken edges.
- The far hills have no light texture. Their added grass takes the light of an open place on the nearest lawn.
- The blue speeder in the camp has the same shape as the red one in `danm14aa`.
- `dantooine_swoop.py` builds the red swoop bike in the camp (`plc_swpbike1`). It keeps the original's outline, size and paint colours. The plates, the seat, the engine and the controls are real shapes. The original has 1,744 triangles, and the new model has about 65,000. One side plate on each pod has broken away, where the original paints rust.
- The two braces between the chimneys are still the original's, because the game's own animation turns them.

```
kjk export-room --game k1 danm14ab --out rooms
python3 tools/remaster/dantooine_estate_paint.py art paint
python3 tools/remaster/dantooine_land.py rooms paint leaf/lda_leaf02.png art skylight reduce props pack --area danm14ab
python3 tools/remaster/join_packs.py stage pack joined
```

Here `art` holds the original textures and light textures of `danm14ab`.

## The Grove

The area `danm14ac` lies next to the Matale Grounds. The player meets Juhani in the ruins there. `dantooine_land.py --area danm14ac` builds it with the same cliffs, stones, trees, grass, sky and speeder.

- Juhani says "this is my grove. This is the place of my dark power." The Council calls the Grove tainted. The original shows none of this. Its light in the Grove is the same as in the rest of the area.
- The KOTOR Remake trailer shows a grove with a red sky, black trees and red haze. The remaster takes its mood from that picture.
- The mood is whole within 34 metres of a point 10 metres from Juhani, and it is gone past 74 metres. The rest of the area keeps the usual light of Dantooine.
- The mood lasts only while Juhani lives and stands in the Grove. After that it fades within 8 seconds, and the usual light comes back.
- `dantooine_grove.py` builds the ruins and holds the mood's colours. `dantooine_grove_paint.py` paints the stone. Each block keeps its place and gets worn, chipped edges.
- The painted bushes are now clumps of tall grass.
- 13 dead trees stand on the cliffs around the ruins, within 34 metres. The great tree behind the ruins has 9 new dead arms. Vines hang from the branches and over the edges of the cliffs. The original has none of these. The trailer shows them.
- The new trees and vines have no collision. The trees stand on cliffs that nobody can walk on. Every vine ends at least 2 metres above the ground.
- The waterfall has its own shader (`fall` in `odyssey_water.wesl`). The setting `fallflow` in a water texture's TXI file turns it on, and gives the speed of the water at the lip in metres each second. The water speeds up as it falls, and it turns white.
- The original's waterfall is two flat sheets. The new one has three sheets, one in front of the other, that follow the rock wall. A fourth sheet draws the foam on the pool. The mist is still the original's.
- A river is drawn before everything else that is see-through. The foam and the mist would vanish behind it otherwise.

A room file brings the mood in its `mood` field (`room_art::Mood`), beside its `sun`. A module can have one. `game_render::mood` draws it after the haze of the sun and before anti-aliasing. It darkens the light on surfaces, recolours the sky and adds a drifting haze that glows towards the sun. Lightsabers and bolts keep their colours. It runs only under Enhanced lighting with Volumetrics on. F10 and `KJK_ROOM_ART_LIVE` switch it together with the rooms. `KJK_MOOD=off` turns it off.

```
kjk export-room --game k1 danm14ac --out rooms
python3 tools/remaster/dantooine_estate_paint.py art paint
python3 tools/remaster/dantooine_grove_paint.py paint
python3 tools/remaster/dantooine_land.py rooms paint leaf/lda_leaf02.png art skylight reduce props pack --area danm14ac
python3 tools/remaster/join_packs.py stage pack joined
```

## The Sandral Grounds

The area `danm14ad` holds the Sandral family's estate. `dantooine_land.py --area danm14ad` builds it with the same cliffs, stones, trees, grass, river and sky as the grassland. The estate gets the same walls, windows, chimneys and doors as the Matale estate.

- `dantooine_freighter.py` builds the freighter on the estate's roof. It starts from the original's mesh, so the outline, the size and the place stay the same. The hull plates, the fittings and the machinery come from `ebon_hawk.py`.
- The original's texture decides what each part of the ship shows. Yellow texels become yellow paint. Dark faces become machinery. Black faces become the cockpit windows and the engine mouths.
- The original only paints black faces in the two engine mouths. Each mouth now holds a turbine with 24 blades.
- `ebon_hawk_paint.py` paints the freighter's yellow (`fr_gold`). A texture name can have 16 characters at most, and that includes endings such as `_edge_rm`.
- The original has 1,526 triangles in the hull of the freighter. The new ship has about 472,000 triangles.
- The two turquoise swoop bikes in the camp (`plc_swpbike2`) have the same shape as the red bike in the Matale Grounds. `dantooine_swoop.py` builds both models. The turquoise paint is `ds_aqua`.
- The wrecked swoop bike between them (`plc_jnkswpb2`) is still the original's model.
- The house, the chimneys and the freighter stand in the room `m14ad_05f`, which has no floor. The engine takes such a room for a backdrop, and its surfaces throw no shadow. The builder therefore writes `solid` into this room's file, and the engine then lets the room block light. The room `m14ac_10f` in the Grove has no floor either. It is not solid, because its shadow would hide the ruins and Juhani.

## The Crystal Cave

The area `danm14ae` holds the cave with the lightsaber crystals and the kinrath. `dantooine_cave_paint.py` paints its materials and `dantooine_cave.py` builds it. The layout and the collision do not change.

- The original's tunnel is almost black, and the crystals light the hall. The remaster keeps this contrast. The light far from the crystals (`LEAST`) is only just strong enough to show the walls and the floor. A first version had about five times as much of it. That version looked flat and old, because nothing lay in shadow.
- The rock and the floor start from the original's meshes. Both rooms are divided together, so that the border between them stays closed. The rock can move back by up to 47 centimetres, but it comes into the cave by 14 centimetres at most. More than that would take headroom from the player's camera.
- The original has 72 meshes of crystals. Some hold single crystals, and others hold clusters in one piece. The builder grows one six-sided crystal towards each sharp point of a cluster. Every crystal keeps its place and its colour, which is blue, green, red, yellow or violet.
- Smaller crystals stand around the large ones. Loose splinters lie where the original paints coloured flecks on the ground.
- The crystals are the lamps of the new light textures. Strong light would turn white or yellow in a light texture. `dantooine_light.py` therefore has the setting `soft`, which dims strong light evenly in all its colours.
- New stalactites hang from the roof. They end at least 2.35 metres above the floor.
- Loose stones and small stalagmites lie at the foot of the walls. They have no collision, so the large ones stay close to the walls. They and the stalactites throw shadows in the light bake.
- `dantooine_light.py` has the setting `directed`. The bake then also writes the main direction of the light into a second picture, `<light texture>_dir`. The engine loads this picture with the room and uses it for the fine relief of the rock and for the shine on wet stone. A light texture without such a picture works as before.
- `facets` paints the rock as flat broken faces that meet in ridges. Painted cracks looked like the joints of a stone wall.
- The pool uses the river's water with a very slow flow. Its mirror picture `ca_dark` shows a dark cave with soft coloured glows. Classic lighting shows this picture directly, so its six sides must meet without a visible border.
- The kinrath and their eggs are still the original's.

## The ruins

The area `danm15` is the Rakatan temple with the Star Map and the ancient droid. `dantooine_ruins.py` builds it, and `dantooine_ruins_paint.py` paints its stone.

- Every wall, column and beam keeps its place, and collision does not change.
- The original's two trim textures hold bands of mouldings, niches and carved figures. The new pictures keep every band at the same height, because all the pieces take their share from them.
- The carvings show Rakatan heads with an eye at each side, round shields and signs. The original shows birds and figures that cannot be made out.
- The painter stores each carving as a height in metres. The builder divides the pieces near the player's path finely and presses these heights into them. Pieces that start more than 5 metres above the floor only get the new pictures.
- About 1,270 broken stones lie along the walls and round the fallen beams. They have no collision.
- A lamp hangs above each bay (`INSIDE`), and 13 more light the great hall outside (`OUTSIDE`). The brightest ones hang where the original's floor is brightest. `dantooine_light.py` passes them to the bake as `spots`. The ceiling is at 27.9 metres, so the lamps must hang lower.
- The engine allows 16 characters for the name of a texture. Light textures with a long name therefore lose the letters `lm`.
- `dantooine_ruins_props.py` rebuilds the 7 doors, the Star Map, the 10 obelisks, the 3 pillars, the 16 banners and the 2 computers in the same way. Every part keeps its node, so the game's own animations still move it.
- The dark patches on the floor were see-through pictures. A room file cannot hold those, so they are now heaps of earth up to 8 centimetres high.
- The computers' screens, the Star Map's lights, the sills under the doors and the droids are still the original's.

```
kjk export-room --game k1 danm15 --out rooms
python3 tools/remaster/dantooine_ruins_paint.py paint
kjk export-model --game k1 --module danm15 --out models dor_lrk04 plc_rnepillr plc_rneoblsk plc_rakatcom plc_rakatflg plc_starmap
python3 tools/remaster/dantooine_ruins.py rooms models paint art skylight reduce stage
```

`art` holds every `m15aa_*_lm*` light texture as a PNG file.

## Inside the Sandral estate

The area `danm16` is the inside of the Sandral estate. The game has no area for the inside of the Matale estate. `dantooine_manor.py` builds the rooms, `dantooine_manor_props.py` makes the lanterns, canisters and doors, and `dantooine_manor_paint.py` paints the materials.

- The estate uses the same materials as the Enclave under other names. `SAME` pairs those names, so the builders of the Enclave make the walls, beds, windows, trees and lawn.
- The estate's wood is more orange than the Enclave's. `SKINS` names the recoloured copies, and the painter makes them from the Enclave's pictures. Run it after the other painters.
- The lanterns light the corridors and the sky lights the rooms below the open skylights. Far corners and store rooms stay dark, as in the original.
- Leaves take their light from the trunk. The undersides of the thick branches are dark, so `grown` only offers the upper sides.
- The engine draws added plants only in an area with a sun. The courtyard's room file therefore brings one. It is almost dark, because a bright one would shine through the gaps between the original's walls.
- The original paints all of a canister on one texture. `canister` builds the shell, the yellow ends and the windows as real shapes. There are 123 canisters.
- The 19 oval doors keep the original's six moving parts, so the game's own animation opens them. The 3 outer doors are the ones from the Sandral Grounds.
- The original's flat sheets of light, its falling leaves and the droids stay as they are. The painted shadows of the trees are gone, because the bake makes real ones.
- `dantooine_furniture.py` builds the 10 footlockers, the tall locker, the computer panel and the 2 power conductors. The movable parts keep their nodes, so the lids and the door still open. The engine makes a lamp of every glowing part, so the locks (`UNLIT`) only have painted lights. The panel's screen and the conductor's lens are animated pictures, and they stay the original's. The Enclave's 3 footlockers and its computer panel use the same models. `dantooine_enclave.py` adds them to the courtyard's room file.
- `displays` in the painter draws the small pictures of lights again, with every light at the original's place. `display` puts each of them behind glass in a frame. There are 102 on the desks and the canisters.
- The 5 desks (`DESK`) skip the walls' builder, because it would carve louvres into their tops. `drawers` adds drawers and a vent to their fronts.

```
kjk export-room --game k1 danm16 --out rooms
python3 tools/remaster/dantooine_manor_paint.py paint
python3 tools/remaster/dantooine_manor.py rooms paint art git.txt skylight reduce stage
```

`art` holds the area's original textures as PNG files. `git.txt` is the text that `kjk show k1 m16aa.git --module danm16` prints.
