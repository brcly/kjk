# Endar Spire crew quarters

For a complete cabin, command module and escape deck build from local surveys, see [the Endar Spire guide](SHIP.md). It includes an isolated texture bundle, a shared review camera list and an offline comparison gallery.

For the next environment, start with the [production workflow](PRODUCTION.md), [gameplay findings](REVIEW.md) and [KJK environment art skill](skills/kjk-environment-art/SKILL.md). The cabin is the specialist reference build. Shared static collections use `rooms.py`, `blender_republic.py` and `styles/republic.toml`. To install the skill elsewhere, copy its directory with symlinks dereferenced so its research reference travels with it.

See [the art direction study](ART-DIRECTION.md) for visual references and the review cameras. For this pass regenerate the forward wall, seats and leather, lining, structure and openings together in a fresh staging directory. Keep any edited Blender sources separately. The air lines in `Lining` terminate beside the fuses in `Headwall`. The guarded lamp and service socket belong to `Collar`. Export both stationary opening collections before rebuilding the full room with the moving and story groups.

This is the first environment study in the [graphics roadmap](../../docs/KOTOR-REMASTER.md). The preview replaces the opaque crew quarters from deck to vaulted ceiling, including the beds, curved seats, workstations and hatch surround. The optional moving parts use the original hatch and footlocker animations. The window glass, walkmesh and scripted opening stay in the game.

For a playable build, follow [the optimization pass](OPTIMIZATION.md) after baking. It produces a separate packed copy so the full bake remains available for artistic review.

## Build an isolated preview

Use a local, disposable game view with an empty, writable override directory and read-only links to the original data. Keep that view outside the installation. Use the same game data, profile, lighting and resolution for both runs. Point `KJK_KOTOR1` at that view. Never write to an installation or a shared override.

The offline tool uses Python 3.11+, NumPy, Pillow, a C++17 compiler and Embree 4. OpenMP parallelizes the bake and can be omitted. From the repository root with the KJK build environment loaded, run

```sh
cargo build --release -p launcher
mkdir -p target/berth
c++ -std=c++17 -O3 -fopenmp tools/remaster/occlusion.cpp -lembree4 -o target/berth/occlusion
python3 -B tools/remaster/berth.py target/berth/art target/berth/occlusion
```

Stage all generated `rs_*.tga`, `rs_*.txi` and `rs_*.tpc` files from `target/berth/art` in the disposable view's override. They include the surface maps, irradiance lookup, scattering grid and reflection maps. Use a clean staging directory to avoid stale material bindings. The scene file can stay in the build directory. Run the following to inspect the opening with the section enabled.

```sh
export KJK_ROOM_ART="$PWD/target/berth/art/m01aa_01a.json"
KJK_AA=taa KJK_SSR=full KJK_PBR=1 target/release/kjk play --lighting enhanced --stage end_m01aa
```

For independent reference captures, record **Original (Remaster off)** with `KJK_ROOM_ART` unset, then **Remaster on** with the current manifest. Relaunch for each capture. Keep the same camera, lens, exposure, resolution and frame timing. Show the original first or on the left. Use the following camera for a fixed comparison.

```sh
KJK_AA=taa KJK_SSR=full KJK_PBR=1 target/release/kjk module k1 end_m01aa \
  --lighting enhanced --headless --size 1600x900 \
  --cmds 'camera 15.33 23.8 0.27 -95 4; wait 60f; screenshot berth; dump berth; quit'
```

## Live room preview

With the same manifest and staged files, launch the viewer and press **F10** to switch between the original and replacement meshes. The room starts remastered. Both sets of meshes and textures stay resident and share the same animation nodes, lighting settings and scene data. Use the independent captures above to check for differences caused by shared data.

```sh
KJK_ROOM_ART_LIVE=1 KJK_AA=taa KJK_SSR=full KJK_PBR=1 \
  target/release/kjk module k1 end_m01aa --lighting enhanced
```

For a repeatable recording, also set `KJK_ROOM_ART_CUES=0,2,4,5` and use the console's `film` command. Each cue switches the room at an increasing time in seconds on the film clock. This example starts with the original, enables the remaster after two seconds, returns to the original at four and enables the remaster again at five. Check the recorded frames for the exact label boundaries.

The film clock can continue after capture. Use `path off` to stop it when no rain ramp is active. The projected cabin light follows the visible layer. Both layers still use the scene's fitted lighting and probes. Compare two independent launches for the full original versus remaster review.

To check switching in gameplay, choose a stationary save in an isolated profile with a stable camera and no dialogue. Use the [ship bundle](SHIP.md). The test makes two launches and writes captures to their reported run folders.

```sh
python3 -B tools/remaster/live.py --binary target/release/kjk \
    --bundle target/ship/preview --save "$idle_save" --out target/ship/switch-test
```

The first launch switches rapidly and holds each layer for 41 samples. The control stays remastered. The test checks player position, camera position, exclusive layer visibility, window light binding and simulation hashes at common ticks. It requires at least one common tick. A switch triggered on the film clock follows the F10 visibility path but does not test keyboard input. Draw counts are layer membership before camera culling.

For a remastered area with opaque walls in both layers, add `--check-rays` on a GPU that supports ray queries. The test uses TAA and enables hardware rays. It checks that the room structures stay built and that each layer consistently traces a subset of the resident triangles. Compare `room_traced_triangles` against separate OFF and ON launches to verify the exact counts. See [performance measurements](PERFORMANCE.md).

## Optional Blender study

The spare berth can take a Blender blanket and pillow. The occupied berth stays aligned with the opening animation. Blender runs offline. The game uses the same section manifest, texture set and static light bake as the rest of the room.

With Blender 5.3.1 and the baker above, create a new source scene once.

```sh
blender --factory-startup -b -t 5 --python-exit-code 1 \
  -P tools/remaster/blender_bunk.py -- target/berth/spare.blend
```

The script settles the blanket over two collision guides, then applies the cloth simulation. Save artist edits in the resulting file. Sculpt the base mesh or adjust the live smoothing, subdivision and thickness modifiers. The visible mattress and frame are placement guides. Only renderable meshes in the `Bedding` collection are exported. Work in metres with +Z up, the origin at the mattress surface and the pillow toward -Y. The active UV map uses one repeat per metre. Keep material slot names `rs_linen`, `rs_duvet` and optionally `rs_band`. KJK supplies the finishes. Blender shader nodes and lights stay in Blender.

After saving edits, rerun just the export and bake.

```sh
blender --factory-startup -b target/berth/spare.blend --python-exit-code 1 \
  -P tools/remaster/blender_export.py -- target/berth/bedding.npz
python3 -B tools/remaster/berth.py target/berth/art-blender target/berth/occlusion \
  --bedding target/berth/bedding.npz
```

Stage this output as above in its own disposable view. Use `camera 14.71 18.7 .04 -121 -24 48` to inspect the fold, pillow and stripe. Inspect both sides for clipping, especially after a new simulation. Omit `--bedding` for the standalone procedural build. Keep the editable scene and generated files outside the game installation.

## Optional Blender headwall

Create an editable forward bulkhead once. The Blender source contains the two light banks, locker fronts, reading lights, console and central column. The beds and the surrounding hull stay in the room assembly.

```sh
blender --factory-startup -b -t 5 --python-exit-code 1 \
  -P tools/remaster/blender_headwall.py -- target/berth/forward.blend
```

Work in the `Headwall` collection. Its origin is the centerline of the forward wall at room height zero. +Y faces the aisle. The exporter evaluates visible geometry modifiers, preserves the active UV map and uses the material names to select KJK finishes. The viewport colors are placement guides. The fluted lamps and instrument screen use a full UV square. The diagnostic trace is static. Save changes in Blender before exporting.

```sh
blender --factory-startup -b target/berth/forward.blend --python-exit-code 1 \
  -P tools/remaster/blender_export.py -- target/berth/forward.npz Headwall
python3 -B tools/remaster/berth.py target/berth/art-forward target/berth/occlusion \
  --headwall target/berth/forward.npz --bedding target/berth/bedding.npz
```

The two options are independent. Omit `--bedding` to keep both procedural beds. With `--headwall`, the Blender assembly replaces both original procedural light banks, the head rails, cabinets and center console before baking. The exporter adds lighting samples on the broad planar faces. Check `camera 15.43 22.42 .11 -90 1 49` for alignment, `camera 15.39 18.54 .18 -90 -24 42` for controls and `camera 17.98 17.11 -.07 -134 5 58` for the bedside clearance. Check the scripted wake-up separately.

## Blender workstations and Cycles finishes

The rear workstations use an editable Blender source with two scenes. **Crew stations** contains the port and starboard desks, pedestals, monitor housings, keyboards, rotary controls, sliders and lamp hoods. **Worktop tooling** contains the detailed machining model, the Principled materials and a separate flat bake receiver. Both worktops share a finish. Keep the centre aisle and the three existing chair positions clear.

Create the source once. The generator refuses to replace an existing file.

```sh
blender --factory-startup -b -t 6 --python-exit-code 1 \
  -P tools/remaster/blender_stations.py -- target/berth/Stations.blend
```

Edit the source in Blender. The `Stations` collection uses metres, with the origin at the forward edge of the work surface on the room centerline. +Y points toward the monitors. The visible worktop spans 2.74 × 1.032 m per side. The room builder places this collection at local coordinates (-0.28, 6.478, -0.519). The room still supplies the background light banks, wall liners, loose tabletop props, chairs and instrument graphics.

Re-export the geometry and rebake the finish after editing. Keep the material names and the active UV layers in the room collection. The tooling scene uses a mesh named `Bake receiver` and source materials with linked Base Color and Roughness inputs on a Principled BSDF, a numeric Metallic input and a `cavity` custom property. The exporter reads the Cycles results before any display transform and leaves the saved material nodes intact.

```sh
blender -b target/berth/Stations.blend -t 6 --python-exit-code 1 \
  -P tools/remaster/blender_export.py -- target/berth/stations.npz Stations
blender -b target/berth/Stations.blend -t 8 --python-exit-code 1 \
  -P tools/remaster/blender_worktop.py -- target/berth/worktop.npz
python3 -B tools/remaster/berth.py target/berth/art-stations target/berth/occlusion \
  --bedding target/berth/bedding.npz --headwall target/berth/forward.npz \
  --stations target/berth/stations.npz --worktop target/berth/worktop.npz
```

Supply `--stations` and `--worktop` together. Omit both to keep the procedural desks. The other Blender options remain independent. The high-detail plates, fasteners and grip ribs contribute to 2048 × 768 color, tangent normal and packed roughness/metalness/cavity maps through a selected-to-active bake. KJK uses the exported maps on the low-poly tops. Other desk parts use the shared cabin finishes. The usual Embree lighting pass runs over the complete assembly after import.

Check both stations from `15.44 24.7 .32 90 -6 53`, the rotary controls from `13.42 28.35 .15 80 -39 42` and the work surface from `16.3 28.23 -.01 94 -29 47`.

## Blender seating

Create the editable source once in a new directory. The generator refuses to overwrite an existing file.

```sh
d=target/berth/seating
mkdir -p "$d"
blender -b --factory-startup -t 6 --python-exit-code 1 \
  -P tools/remaster/blender_seats.py -- "$d/Seats.blend"
```

Edit both curved seats in the `Cabin seats` scene. Keep the `Banquettes` collection centered on the aisle. Its room offset is (-0.269, 1.686, 0) metres. The importer checks the entire triangle span against the 0.998 m opening. Edit the single `Swivel` in the `Desk chair` scene at the original prop origin. All three instances reuse the existing positions and orientations.

The cushions have fixed compression, folds and raised piping. The `Leather sample` scene supplies grain, recessed seams and thread for the shared 1536 × 1536 color, tangent normal and packed roughness/metalness/cavity maps. Save the edited file and run the following from the repository root to export both collections, bake the material and assemble the room with the previous Blender assets.

```sh
d=target/berth/seating
for mesh in Banquettes Swivel
do
  blender -b "$d/Seats.blend" -t 6 --python-exit-code 1 \
    -P tools/remaster/blender_export.py -- "$d/$mesh.npz" "$mesh"
done
blender -b "$d/Seats.blend" -t 8 --python-exit-code 1 \
  -P tools/remaster/blender_leather.py -- "$d/hide.npz"
python3 -B tools/remaster/berth.py target/berth/art-seats target/berth/occlusion \
  --bedding target/berth/bedding.npz --headwall target/berth/forward.npz \
  --stations target/berth/stations.npz --worktop target/berth/worktop.npz \
  --seating "$d"
```

Omit `--seating` to keep the procedural seats. Check the end lights from `17.45 22.38 -.52 92 -7 48`, upholstery from `16.68 24.5 -.23 45 -38 38` and chair clearance from `15.44 26.08 .15 90 -9 55`.


## Blender ceiling and wall liners

Generate the source once. Edit the `Lining` collection in room coordinates. The locker banks and port cabinets follow the section in `hull.py`. The four cabinet fronts behind the interactive footlocker share a vertical plane. The backing turns into the hull at the ends of the bank and under the sill. Regenerate the lining after changing this profile so the grips and doors stay aligned with the backing. The pressure frames, window reveals, hatch and end wall backing still come from the room builder.

```sh
d=target/berth
blender -b --factory-startup -t 8 --python-exit-code 1 \
  -P tools/remaster/blender_lining.py -- "$d/Lining.blend"
```

After edits, export the mesh and rebuild the room. Omit `--lining` for the procedural ceiling and wall panels. Each option can be used independently of the seating.

```sh
d=target/berth
blender -b "$d/Lining.blend" -t 8 --python-exit-code 1 \
  -P tools/remaster/blender_export.py -- "$d/Lining.npz" Lining
python3 -B tools/remaster/berth.py "$d/art-lining" "$d/occlusion" \
  --bedding "$d/bedding.npz" --headwall "$d/forward.npz" \
  --stations "$d/stations.npz" --worktop "$d/worktop.npz" \
  --seating "$d/seating" --lining "$d/Lining.npz"
```

Inspect the ceiling from `15.64 20.23 .48 96 45 63`, the hatch from `15.5 20.24 -.04 5 4 58` and the locker fronts from `17.31 27.81 .05 -19 6 61`. The importer rejects triangle bounds crossing the hatch. For seating edits, check the tray ends at a grazing angle beside the horizontal lamps. The red return sits 8.8 mm behind the upright at a radius of 2 m on all four ends.


## Blender deck and transverse arches

Create the source once in the same directory as the lining. The generator refuses to overwrite an existing project.

```sh
d=target/berth
mkdir -p "$d/structure"
blender -b --factory-startup -t 8 --python-exit-code 1 \
  -P tools/remaster/blender_structure.py -- "$d/structure/Structure.blend"
```

Edit the `Deck` and `Arches` collections in room coordinates. Each center plate has its own collection. Keep its upper surface at -1.317 m and leave the tread fittings below -1.310 m. The side walks and the hatch grating reach -1.275 m. The higher platform under the lockers ends before the door. The short starboard arch lands above the hatch collar. These meshes only affect rendering. The game supplies the walkmesh and moving hatch.

Re-export both collections after editing and assemble the room with the other Blender assets. Omit `--structure` for the original procedural floor and frames.

```sh
d=target/berth
for mesh in Deck Arches
do
  blender -b "$d/structure/Structure.blend" -t 8 --python-exit-code 1 \
    -P tools/remaster/blender_export.py -- "$d/structure/$mesh.npz" "$mesh"
done
python3 -B tools/remaster/berth.py "$d/art-structure" "$d/occlusion" \
  --bedding "$d/bedding.npz" --headwall "$d/forward.npz" \
  --stations "$d/stations.npz" --worktop "$d/worktop.npz" \
  --seating "$d/seating" --lining "$d/Lining.npz" --structure "$d/structure"
```

Check the service cover from `15.48 21.77 -.46 91 -40 47`, the door track from `17.36 20.67 -.46 -2 -12 58` and the arch joint from `13.79 23.47 .34 151 29 58`. Keep several rings of vertices across the service panel for contact shadows. The importer checks triangle extents against the central aisle and hatch opening.


## Blender hatch and windows

Generate the editable source once. The `Collar` collection contains the curved returns, pressure seals, lamps and sill rails. The `Windows` collection holds three paired recesses with separate mullions, louvers and illuminated sills. The first pair reaches 1.165 m back to the glazing and the other two reach 0.315 m. The original door leaves, glass and interactive locker remain in the game.

```sh
d=target/berth
mkdir -p "$d/openings"
blender -b --factory-startup -t 8 --python-exit-code 1 \
  -P tools/remaster/blender_openings.py -- "$d/openings/Openings.blend"
```

Keep the collection origins in room coordinates. After editing, export both collections and bake the assembled room.

```sh
d=target/berth
for mesh in Collar Windows
do
  blender -b "$d/openings/Openings.blend" -t 8 --python-exit-code 1 \
    -P tools/remaster/blender_export.py -- "$d/openings/$mesh.npz" "$mesh"
done
python3 -B tools/remaster/berth.py "$d/art-cabin" "$d/occlusion" \
  --bedding "$d/bedding.npz" --headwall "$d/forward.npz" \
  --stations "$d/stations.npz" --worktop "$d/worktop.npz" \
  --seating "$d/seating" --lining "$d/Lining.npz" --structure "$d/structure" \
  --openings "$d/openings" --polish
```

Omit `--openings` for procedural surrounds. The independent `--polish` bake option adds localized fill near the lamps, changes the cabin palette and refines the roughness and clear coat maps. The importer checks projected triangle bounds against the curved passage above the rails and the central viewing area of each pane. Inspect the arch over the door from `18.96 19.32 .21 -19 47 60`, the deep window pair from `13.41 18.14 .34 203 12 59` and the central sill from `11.89 22.32 .58 163 -13 49`.


## Animated hatch and footlocker

The optional `--moving` directory supplies rigid meshes in KOTOR model space, in metres with +Z up. Use the current `Openings.blend` generator above for the stationary surround. Its curved throat and lintel stop at room X = 5.28 m so the moving panels can pass behind them.

Generate the editable source once. Blender keeps the hatch and footlocker in separate scenes. Each top-level collection is named for its target model node. Keep the origins and the closed pose intact when editing.

```sh
d=target/berth
mkdir -p "$d/moving"
blender -b --factory-startup -t 8 --python-exit-code 1 \
  -P tools/remaster/blender_props.py -- "$d/moving/Interactive.blend"
```

Export all eight collections after editing, then bake the preview with the same options used for the stationary surround.

```sh
d=target/berth
for node in object01 object02 object03 object04 mesh01 mesh02 box18 mesh03
do
  blender -b "$d/moving/Interactive.blend" -t 8 --python-exit-code 1 \
    -P tools/remaster/blender_export.py -- "$d/moving/$node.npz" "$node"
done
python3 -B tools/remaster/berth.py "$d/art-cabin" "$d/occlusion" \
  --bedding "$d/bedding.npz" --headwall "$d/forward.npz" \
  --stations "$d/stations.npz" --worktop "$d/worktop.npz" \
  --seating "$d/seating" --lining "$d/Lining.npz" --structure "$d/structure" \
  --openings "$d/openings" --moving "$d/moving" --polish
```

The loader matches the template and room-local anchor, then checks the model name, rigid nodes and source triangle counts before changing that instance. A binding mismatch leaves the original prop in place. The inverse rest transform puts the new geometry in each node's local coordinates. The original animation hierarchy, door transition plane, inventory and interactions stay intact. Surfaces with a local reflection probe take indirect light from its coarsest mip along their current normals. No lightmap is attached to moving geometry.

Check `end_door01` from `16.32 20.83 .08 -1 1 53` and `end_locker01` from `12.22 22.39 -.21 199 -19 48`. Watch the shutter clear the lintel, the tongues slide between the two skins of each wing, and the lid catches clear the latch shoes. Compare each pose against the original with `KJK_ROOM_ART` unset.

## Interrupted watch

The environment review standard is in [the graphics plan](../../docs/KOTOR-REMASTER.md#environment-review-standard). The spare bunk, one seat and the navigation desk carry the story in this room. The player berth, aisle and interactive objects stay clear. The cards, headset, kit bag and spilled drink are static scenery.

The travel board depicts the deciding set of a K1 Pazaak match. Two gold markers on each rail show two sets won apiece. The near player drew 9 and 8, played +2 and stood on 19. The far player drew 10, 5 and 8, then used −4 to return to 19. Read each row from its own side. The face-down stack is the main deck.

For card changes, check the K1 bindings in `crates/game/src/pazaak_view.rs`. The yellow-green main cards have unsigned values. The blue and red side cards show the sign in both the central window and the corner badge. The Blender model builds these details from geometry and the built-in font. Check the deal from `16.593 25.196 -.075 65.36 -73.2 40` and the far player's view from `16.79 25.632 -.201 245.36 -61 43`.

Generate the source once and save any artist edits in the Blender file. The three collections share the room origin. The bag straps follow the same cross sections as the canvas. The felt under the board settles into one cushion. The cup rests on the two rolled rims. Keep the contact points when moving a prop.

```sh
d=target/berth
mkdir -p "$d/story"
blender -b --factory-startup -t 8 --python-exit-code 1 \
  -P tools/remaster/blender_story.py -- "$d/story/Watch.blend"
```

Export after editing. Use the Blender bedding, seats and workstations as the supporting geometry. Include the opening and moving collections from the preceding steps for the full cabin.

```sh
d=target/berth
for group in BerthKit Cards Watch
do
  blender -b "$d/story/Watch.blend" -t 8 --python-exit-code 1 \
    -P tools/remaster/blender_export.py -- "$d/story/$group.npz" "$group"
done
python3 -B tools/remaster/berth.py "$d/art-cabin" "$d/occlusion" \
  --bedding "$d/bedding.npz" --headwall "$d/forward.npz" \
  --stations "$d/stations.npz" --worktop "$d/worktop.npz" \
  --seating "$d/seating" --lining "$d/Lining.npz" --structure "$d/structure" \
  --openings "$d/openings" --moving "$d/moving" --story "$d/story" --polish
```

The importer checks each group against a room-local box. The worktop uses denser lighting samples under the headset and drink. If either moves, check the sampling regions in `desk_contacts` in station coordinates before rebaking. Inspect the bag from `13.83 18.46 -.072 -104 -24 41`, the board from `16.19 24.7 .052 55 -51 39`, and the spill from `18.38 28.68 -.316 135 -19 42`. Inspect the whole room from the occupied berth and both sides of the hatch. Render the same shots again without `KJK_ROOM_ART` for the original.


## Deck lighting and furniture contact

Rebuild the Blender seat collection before the full bake. The recessed rubber foot ends at the top of the center deck, −1.317 m. Export the seat meshes and use the complete room command above with `--polish` and `--structure`. Keep the existing artist edits to the cushions and leather when adjusting the foot.

`deck_light.py` adds a 768 × 1024 lightmap for the flat tops of the plates, landings and grilles. Ray origins are spaced 1/64 m apart. The floor, raised walkways and locker platforms are filtered separately to keep light from leaking across steps. Bevels and vertical panels keep their vertex lighting. The extra bake samples and stationary prop copies are discarded before export. Stage `rs_floorlit.tga` and the matching `rs_floorlit_air` files alongside the rest of the bake.

The bake uses the module transforms for the three fixed chairs and the locker base. The lid, moving hatch panels and actors stay out of it. Recheck the placements and bearings when changing the layout. The lightmap cannot follow a relocated chair or a removed locker. For a changed Blender deck, check the three receiver heights and the footprint in `deck_light.py` against `blender_structure.py`.

Inspect both sides of the live switch. At `16.53 20.02 -.91 -65 -9 51`, look for a dark join against the plinth and a continuous strip of light beyond it. At `15.96 22.67 -.88 58 -11 56`, follow the curved seat base around the access cover. At `13.07 22.29 -.51 194 -14 51`, check for contact on the grille and a single band of light along the step. Compare `15.16 26.35 -.61 82 -12 56` for the warm reflected light behind the chair.

## Reviewing the materials

Use a fresh export of the Blender structure with the full room command above. The deck now uses three staggered plate finishes, two traffic directions and a separate finish under the raised grips by the hatch. Keep the UVs of the lift sockets and quarter-turn fasteners aligned with the hardware. The bake supplies abrasion and contact shadows around those parts. The visible shapes come from the Blender mesh.

The `--polish` pass gives the occupied bunk a dedicated blanket surface, a fitted vinyl pad and a painted rail. Keep the animation clearance down the center of the blanket when adjusting the folds in `tucked`. The spare bunk still uses the Blender cloth simulation. Both blankets use the same twill pattern. Regenerate all maps and the lighting bake together when changing either bed.

Compare off then on at `17.04 18.95 -.34 -66 -23 46` for the binding and pad. Check the deck at `14.13 23.68 -.57 -69 -14 54` and the cabinet paint at `12.71 21.26 -.36 155 -8 40`. Also view the scripted opening with `play --stage end_m01aa` to check the sleeper against the blanket. The module viewer cannot show that pose.

## First watch

Regenerate the Blender structure and re-export the deck and arches together. The center aisle and the turn toward the hatch have separate finishes. Their roughness maps follow the direction of foot traffic. Rebuild the complete room with the interrupted watch command above, including `--polish`. Replacing only the deck leaves the reflections and lamp bake out of date.

With Enhanced lighting, the guarded warning light above the hatch pulses every 2.85 seconds. The glass, moving panels and nearby deck share one renderer clock. This is an art preview independent of mission events. The light uses distance, surface orientation, cavity and gloss. It casts no dynamic shadows and does not relight the baked air or actors.

The **base** TXI for the lens and each receiving material carries eight finite values. Set `pulse_x`, `pulse_y`, `pulse_z` in Odyssey world metres, `pulse_range` between 0.05 and 32 metres, `pulse_r`, `pulse_g`, `pulse_b` between 0 and 16 in linear light with at least one positive channel, and `pulse_seconds` between 1 and 120. An incomplete or out-of-range set disables the pulse. Only the emissive room lens should use this setting among the light sources.

Hold the camera at `15.5 20.76 -.06 0 1 56` for two cycles. Check the lens and its reflection on the red door band. Watch the white rim and adjacent lockers for unwanted flashes. Compare the original first, then switch on the preview without moving the camera.

## Viewports and instrument glass

Recompile `occlusion.cpp` before rebuilding the polished cabin. The full bake samples 256 × 256 texels per cube face. The narrow filter preserves the profile of the strip lights on glass and polished trim. The wider filter softens them on brushed panels. Both use the same static room and mip chains. Moving the camera changes the projected reflection. Actors and the battle outside are absent from this capture.

`inner_glazing` seats six sloped additive panes inside the window reveals. Keep them out of the bake so they do not shadow the room or reflect themselves. The exterior and original dust layer stay visible behind them. The navigation, radar and bedside displays use the same reflection calculation on their existing opaque faces.

On a valid local probe, `probe_blur` in the companion `_rm.txi` overrides the roughness-derived filter width as a fraction of face size (0.001 to 0.5). A positive `probe_fresnel` up to 0.16 supplies normal-incidence reflectance for a glass cover. This replaces the regular environment highlight and adds the angle-dependent reflection in linear light, including over dark pixels of a lit display. Omit both for ordinary materials.

Review the original with the preview off first. Switch on during a pan from `13.04 18.22 .38 164 14 56` to `13.41 18.14 .34 207 12 55`. Look for the reflected light bank inside the seals and check visibility of the starfield. Cross the bedside monitor from `16.09 18.30 -.01 -118 -22 42` to `14.61 18.12 -.09 -55 -21 49` and check that the trace stays legible.

## Air in the crew quarters

With `--polish` and the window set, `kit.py` adds one additive room surface after the lighting bake. `cabin_motes` places its anchors inside the bunks' light pools, over the watch desk and in smaller groups by the ports and ceiling returns. The anchors never enter the bake or cast shadows. Keep both the anchor and its drift clear of solids when changing the furniture. The maximum travel on each side is 11 cm across the cabin, 15 cm along it and 14 cm vertically.

The diffuse TXI needs `air_motes 1` and `blending additive`. Supply the room lightmap with its valid air companion. Each quad has four coincident positions, corners in UV1 and a common phase seed and size in UV2. Under Enhanced lighting, `motes.wesl` expands these anchors in screen space after moving them in world space. The fragment shader samples cool and warm light from the grid at the displaced center. The opaque depth buffer hides occluded specks. The motion is a looping draft approximation, independent of characters and game events.

Hold at `13.34 20.53 .03 -82 5 46` for several seconds to see the specks against the gaps in the light bank. Check the watch desk at `18.2 25.97 .23 116 2 48`. From the aisle at `15.52 22.95 -.13 90 3 58`, check that the air between the seats stays clear and the two work lights remain distinct. Switch off during the hold to check that no particles remain.

## Light from the exterior battle

The full window set adds an optional `window_light` record to the room manifest. Its `center` is the middle pair of ports in module coordinates and `pitch` is their spacing along Y. The exterior model and three animated node names come from the installed module. The renderer samples their world transforms after animation, including when the camera faces away from the glass. A missing model or node leaves the window light off.

The diffuse TXI setting `window_gain` opts cabin finishes into this light under Enhanced lighting. Zero disables it. The three overlapping passes produce one sweep across the bays. An authored amber afterglow follows the trailing streak downrange and varies in strength across passes. It represents a distant impact. The scene has no separate explosion event here. The paired openings and the softened light on the deck are analytic approximations. Furniture and actors cast no additional shadows, and the static reflection capture and air grid do not change.

Test the original first, then the preview. At `camera 15.5 22.42 -.08 184 11 75`, compare `anim 2.36`, `anim 2.50`, `anim 2.64`, `anim 2.98` and `anim 3.80`. Inspect the three intensities and afterglow under `facts.window_light.energy` in a dump. The strongest bay should move from aft to forward. At the last pose all four values should be zero. Check the floor from `14.55 23.1 -.62 -108 -9 57` and look back across the cabin from `17.58 16.73 -.025 149 -11 60`. For a moving comparison, repeat the camera path after 280 frames at 60 fps and change the preview layer at the repeat.

## Implementation and checks

- `berth.py` defines the section, materials, center deck and sleeping area. `quarters.py` builds the workstations, display artwork, seats, window liners and pressure collar. `hull.py` sweeps a shared cross section along the cabin to form the walls, ribs and ceiling. It also builds both end walls, the hatch recess, side decks and locker bays.
- `finishes.py` generates matching color, normal, roughness, metalness, cavity and clear coat maps. The deck plates and locker covers use a full UV square per part. The pale ceiling uses less clear coat than the enamel ribs. Use Enhanced lighting and a single-sample camera such as TAA to check screen-space reflections.
- The baker measures contact occlusion over 22 cm using the same rays as the broad 65 cm visibility pass. It darkens only the fill and indirect terms. Direct lighting already tests visibility to each lamp.
- Rebuild the C++ baker for the RBK3 protocol. It samples visible lamp patches on a 64 × 96 × 24 grid in room space. The lightmap companion `rs_ambient_air.tga` stores 24 horizontal slices in six columns and four rows starting at the bottom left. Red and green store the square roots of cool and warm irradiance divided by four before encoding. The companion TXI specifies `air_min_x` through `air_max_z` in world metres, `air_extinction` per metre and a linear `air_intensity` multiplier on the decoded channels.
- Blue controls local air density. Zero preserves the original extinction and one multiplies it by four. The polished bake concentrates haze near the overhead returns, bunk lights and desk. Both lightmaps use the same density field.
- Enhanced lighting integrates eight samples along the camera ray up to the visible room surface inside the grid. This approximates single scattering from fixed lamps. Moving props and actors do not cast shadows into the grid. A material with its own glow map keeps that binding. Missing or invalid grids leave the surface lighting intact. To isolate the effect in a disposable view, set `air_extinction` to zero in the companion TXI and reload. Check the long view from `15.56 29.9 .26 -90 -4` and the near view from `14.53 19.9 -.91 -130 -10 52`.
- `kit.py` builds indexed surfaces and groups nearby emitting faces by orientation and area. For the deck bake it subdivides the long step and marker lights before grouping. `occlusion.cpp` casts rays against the assembled room for contact shading and visibility to each light patch. Two additional passes gather diffuse light reflected by the surface colors. The bake approximates color transfer using a cool and a warm channel, with an authored fill for the cabin. The versioned input to the baker includes palette reflectance. Recompile the helper when upgrading from the direct-only bake. Rebake after changes to geometry, lights or material colors.
- The baker samples one static reflection probe near the center of the cabin. It filters the six faces at two widths for polished and brushed finishes. The base TXI files bind those cubes to the cabin materials. The companion `_rm.txi` files opt into local projection. The renderer projects each reflected ray onto the room boundary and looks up the hit from the probe. It picks the cube mip from the material roughness, so tiny scratches no longer drive mip selection. The probe supplies broad reflections while screen-space reflections contribute most on polished patches. Moving objects and furniture silhouettes still rely on the screen-space pass.
- Set the probe position with `probe_x`, `probe_y`, `probe_z` and the corresponding `probe_min_*` and `probe_max_*` bounds in module coordinates (metres, Z up). The generator adds the room placement to the local bake coordinates. Optional `probe_gain` scales reflected light in linear space, defaults to 1 and is capped at 8. Missing bounds, an origin outside or on a face of the box, or a nonpositive gain leave the default reflection lookup intact. Projection applies only inside the box on room surfaces with PBR and a cube map. For a motion check, move the camera from `14.69 20.83 -.53 74 -17 56` to `16.28 22.14 -.6 112 -13 53` over six seconds.
- For a curved profile along Y, optionally supply up to four pairs `probe_side_x0` and `probe_side_z0` through `probe_side_x3` and `probe_side_z3`. Each pair (a, b) clips both sides of the box at `a * abs(x) + b * z <= 1`, using metres relative to the box center. The loader ignores incomplete pairs, nonpositive a, and planes that exclude the probe. With no pairs the original box applies. The cabin exporter fits these planes to the outermost hull stations with 5 cm clearance. This approximates the long curves and misses small recesses.
- Check temporal stability by holding the camera at `14.13 23.68 -.45 -69 -13 56` in the viewer at 1600 × 900 with TAA, Enhanced PBR and full screen-space reflections. Wait 165 frames and film 120 frames at 60 fps. For the deck, average the absolute difference in display luma between consecutive frames over rows 460 through 899, using RGB weights (0.2126, 0.7152, 0.0722). Check the plate recesses and fasteners in motion as well.
- Furniture meshes are local to their object. The viewer checks the template and the anchor relative to the room, preserving the original position, bearing and gameplay state. Props with emitters or clips beyond a default pose keep their original appearance. Replacement furniture uses the area probes because the original baked vertex buffers use different geometry.
- The K1 viewer checks the file stem, module, model, section version, mesh arrays, base textures and lightmaps. A cut selects whole triangles on named nodes inside room-local bounds. Each cut must remove the expected number of triangles. If a check fails, the original room remains intact. The count check detects layout differences but cannot guarantee compatibility with arbitrary mods.
- The manifest is a trusted local authoring format. Shipping still needs packaging, load-time and memory budgets, levels of detail and integration with the graphics settings. All generated data, shots and dumps stay local.
- Compare a front view, a sideways move and a close-up. Play the opening from the fade through sitting up. Check the character's head, shoulders and feet against the occupied berth. Inspect all three chair placements. Walk through the bench aisle, open the footlocker and check the hatch from both directions. Repeat with a deliberately wrong triangle count in a separate copy of the manifest and verify that the room reverts as a unit.

## Additional reference cameras

Use these with the same module command and lens as the berth capture.

| View | Console command |
| --- | --- |
| Workstations | `camera 17.7 26.65 0.39 117 -9` |
| Curved seating | `camera 15.6 18.9 0.83 90 -9` |
| Windows | `camera 14.55 24.87 0.17 215 -1` |
| Hatch | `camera 16.22 20.7 0.18 0 0` |
| Aisle from the desks | `camera 15.56 29.9 0.26 -90 -4` |
| Ceiling | `camera 14.62 21.08 0.03 76 23` |
| Locker doors | `camera 14.53 26.32 0.08 1 2` |
| Hatch track | `camera 18.08 18.72 0.02 34 -8` |
| Deck plates | `camera 15.57 22.48 -0.09 49 -29` |
| Locker finish | `camera 17.70 26.84 -0.2 -8 9` |
| Forward corner by the bunks | `camera 19.2 19.1 0.13 -66 3` |
| Recess behind the window liner | `camera 11.94 19.3 0.28 -128 20` |
| Upper hatch surround | `camera 18.4 20.94 0.19 -17 37` |
| Along the locker faces | `camera 19.46 23.3 0.23 79 8` |
| Rib at the deck | `camera 19.19 23.24 -0.55 63 1` |

Inspect the corners at an angle after changing any trim. The forward window pair has a deeper recess than the other two pairs. Check the rightmost grip from `camera 11.61 22.84 -.56 163 -11 42` and the row from `camera 11.41 24.42 -.54 245 -7 50`. Keep the footlocker lid clear throughout its travel and check the opening scene for intersections with the bunks and light banks.
