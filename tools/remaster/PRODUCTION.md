# Environment production in KJK

Before authoring, complete the [location brief](../../skills/kjk-graphics-remaster/references/original-first.md). The crew quarters demonstrate construction and testing techniques. Each family of environments takes its design from its own game, location and moment. Survey neighbouring rooms together, then build shared parts where the evidence supports them. Keep room-specific decisions in recipes and capture plans.

Read [the art study](ART-DIRECTION.md) for period references, [the cabin build](README.md) for the full specialist recipe and [the gameplay record](REVIEW.md) for measurements and open issues.

## Work through one room at a time

For the Endar Spire, keep one room under review until the player has seen it and its open issues have been addressed. Compare with the opening quarters and corridors for craft quality. Use the room's own original views for shape, colour, equipment and atmosphere. Inspect adjacent thresholds from both sides. Check the scope of a shared edit against the staged package before replacing the preview.

Record each landmark's verdict separately. Mark the hull, ceiling, deck, working fixtures, lighting and gameplay checks still outstanding. An overview tour can help find issues but cannot clear a room.

## Decide what to carry forward

| Layer | Reuse | Author per location |
| --- | --- | --- |
| KJK | Original simulation, additive viewer mesh changes, material companions, validation, comparisons | Which original nodes can safely change and which must keep moving |
| Design family | Construction method, dimensions, hardware, finish slots, source colors and lamp power | Maintenance, occupation, damage and local lighting balance |
| Blender assembly | A fitting with a physical pivot, documented bounds and material slots | Placement, mounting surface, access space and variation |
| Room | TOML format, collection export, bake, pack and review procedure | A surveyed shell, protected volumes, probe, silhouettes, interaction paths and story beat |
| Exceptional feature | Reuse the technique once a second example needs it | Curved hull profile, a particular animated object, local window choreography |

For a new district, record three landmarks from stock KOTOR first. Group spaces by who built and maintains them. Build a representative bay in two settings before detailing the whole route. Inspect both sides of every transition and check what the next area looks like through the doorway. If a second placement needs a source fork, identify the missing pivot, size parameter or attachment first. Keep a small set of deliberate variants. Avoid a decoration pass that randomly populates free floor space.

### Lessons from the berth

1. **Start with the wall.** Pick up the original cross section, major paint masses, band heights and seams. Form deep liners and returns before adding equipment. Match ribs through the ceiling, deck, door and sill. Bending a backing panel is credible. Keep drawers, latches, covers and their travel rigid. Remove the old face behind a replacement and inspect the joint at a shallow angle.
2. **Build from a mounting point.** Use editable Blender collections for close work. Give objects thickness, a readable bevel, an intentional UV scale and a back that meets something. One connected hose run can explain a space better than ten isolated details. Leave broad surfaces quiet. The repeated red ribs, paired lamps and radiused hatch carry this ship even when the props disappear.
3. **Separate finishes by response.** Give enamel a broad return, worn alloy a tighter one and bedding soft folds and compression. Use one physical wear mask across color, roughness and normals. Inspect the same material under different lamps. High contrast outlines, uniformly brilliant edges and identical dirt across dissimilar parts made early passes feel toy-like.
4. **Design the exposure for a moving player.** Establish fill, shadow and readable faces first. Add justified task light and test contacts under furniture. Then tune roughness, the local probe and screen-space reflections. Put haze and motivated transient light last. Disable each effect in a disposable view when diagnosing. Protect silhouettes against bright panels and dark thresholds.
5. **Place evidence after circulation works.** Two issued stations can differ through repairs and possessions. The linked headset and kit bag establish ownership, the interrupted Pazaak hand establishes an activity. Verify card faces and game state against KOTOR. Leave inferred crew history as inference. Give the next space its own event. Never duplicate these clues as a generic scatter set.

Carry the care into other cultures. A maintained Republic hatch shows redundant seals and reachable service points. A wealthy residence might hide services behind quiet fitted panels. A worn utility junction earns rust around drains, patchwork repairs at leaks and clean paths where people pass. Derive each palette and trim profile from its own original views.

## Build a family library

Use Python 3.11+ with NumPy and Pillow, Blender with Python 3.11+ and the Embree 4 baker described in [the preview setup](README.md#build-an-isolated-preview). Keep game files read-only. Use a fresh local build tree and a disposable game view with its own profile. Run commands from the checkout root. For example, make two editable Republic fittings with their pivots at the attachment point.

```sh
d=target/kit
mkdir -p "$d"
blender -b --factory-startup --python-exit-code 1 -P tools/remaster/blender_republic.py -- "$d/fittings.blend"
for part in ServicePort AirReturn
do
  blender -b "$d/fittings.blend" --python-exit-code 1 -P tools/remaster/blender_export.py -- "$d/$part.npz" "$part"
done
```

`ServicePort` is a standalone kit example. Leave it off the Endar Spire hatch walls. It faces +Y and needs ±0.171 m across, ±0.438 m vertically, 0.016 m into the panel and 0.29 m forward before hand clearance. `AirReturn` fits below the ceiling, spans 1.26 m and drops 0.172 m. Preserve edited sources. Regenerate into a fresh path, compare and re-export only the affected collections.

Each NPZ key is a material slot. Each triangle has three corners of XYZ metres, normal XYZ and UV. The importer preserves different normals or UVs at a common position. Pack each reusable piece around its own local origin. Apply scale before export. `styles/republic.toml` gives base sRGB bytes, roughness, metalness and glow per slot, then cool and warm power per square metre for actual lights. A new family can supply a relative TOML path with its own values. Keep internal `rs_` slot names for the finish generators. Screen artwork, animated rigs and hand-painted finish sources still use specialist builds.

## Survey, plan, bake and pack

1. Run the stock module in the isolated view with `KJK_ROOM_ART` unset. Replace the example identifiers for another module. Dump one room or quote `'*'` for the whole module.

```sh
env -u KJK_ROOM_ART KJK_ROOM_SURVEY='*' target/release/kjk module k1 end_m01aa \
  --lighting enhanced --headless --size 1600x900 --cmds 'wait 35f; dump survey; quit'
```

2. Use `survey.json` in the reported run folder. Inspect `facts.room_survey` for room positions and meshes with local bounds, names, textures, triangle counts and static candidates. KJK excludes skinned, dangling and transformed animation tracks including ancestor motion. A static candidate can still have important effects, visibility or material animation. Inspect the original in motion. Mark triggers, route widths, character poses, opening arcs and glass as protected. A dump is local evidence, never an asset source for distribution.

```sh
python3 -B tools/remaster/rooms.py plan "$run/survey.json" m01aa_02a \
  --node object261 --prefix q2 --out "$d/bay.toml"
```

3. This example selects one four-section light strip for a technical check. Replace the placeholder in the generated TOML with art fitted to the selected surfaces. Repeat `--node` for whole static meshes. Use one job per room. The planner seeds a padded cut box and a rough probe from bounds. A ceiling void can put that probe outside the visible space. Set the centre manually inside the playable enclosure. Check every cut and avoid widening a cut just to make an unrelated prop fit.

- `origin` is the stock module translation. All other geometric values are room-local, in metres, Z up. The baker adds the origin once for shader coordinates.
- `low` and `high` constrain replacements and cuts. `cuts` records expected triangle counts by name. The runtime counts faces with all three corners in the box. Split nodes, partial replacements and animated parts need individual review. Never lower validation to silence a mismatch.
- `probe` contains centre, lower corner, upper corner. `fill` gives broad illumination and cool fraction. Inspect indirect color, reflections and contacts in game. Only submitted geometry participates in this bake. A single strip cannot reproduce shadows or reflection coverage of an entire hall.
- Use `light_panels` for retained luminous faces missing from the bake geometry. Each entry is `[x, y, z, yaw, tilt, width, height, cool, warm]` in room metres and degrees. Start facing +Z, tilt about X, then rotate about Z. Cool and warm power are per square metre. The bake divides each face into cells at most 180 mm across, conserving total power. It adds no visible surface or occluder. Use a steady average for animated displays, avoid double counting emissive meshes and check for spill through missing geometry in game.
- Use `instrument_glass` for rectangular cover plates over existing live screens. Each entry gives `[x, y, z, yaw, tilt, width, height]` with the same axes as `light_panels`. Measure the glass plane independently of the lit area. Allow for animated overlays and tuck the edge into the trim. The covers share one additive surface outside the shadow and reflection bake. Set `pane = [gain, blur]` under `[reflections]` to control their response. Compare the darkest and brightest phases head-on and at an angle. Verify every light along the edges remains visible.
- For an intact moving hatch, `pearl_side` selects the local Y face (+1 or -1) for pale enamel. Leave it out to retain the normal finish. Verify both approaches and the open track whenever a room shares its fixture with a neighbour.
- Use `model = "bridge_hatch"` for the two dished bridge doors. This keeps the `dor_lhr01` rig and requires `pearl_side`. Use +1 for `end_door08` in 06a and −1 for `end_door15` in 07a. Both use the same six Blender collections. Keep the 47 mm well bottoms and 59 mm vent bed in sync with the contact projection in `fixtures.py`. Check the upper arch, lower web and four vents from ordinary camera height as well as along the moving edge.
- Each `[[parts]]` has a `file` relative to the job, an `offset` and optional `yaw` in degrees about +Z, applied before translation. Repeat the table for repeated placements. These are baked copies. The renderer does not instance them. Use a unique two-character lowercase prefix beginning with a letter. `rs` belongs to the original cabin.

For example, the following placement is for a wall with a compatible cut volume and clearance. It will not fit the narrow strip example.

```toml
[[parts]]
file = "ServicePort.npz"
offset = [1.2, 0.0, 0.3]
yaw = 90
```

4. Build in a new folder. Combine with other generated room directories, including the full cabin build if desired.

```sh
python3 -B tools/remaster/rooms.py build "$d/bay.toml" \
  --baker target/berth/occlusion --out "$d/bay"
python3 -B tools/remaster/rooms.py pack "$d/bay" target/berth/art --out "$d/preview"
```

Stage the contents of `preview/override` in the isolated view's empty override. Set `KJK_ROOM_ART="$PWD/$d/preview/rooms"`. The K1 loader looks up `<module>/<room>.json`. It still accepts a single file. Missing sections stay original. Duplicate prefixes, duplicate rooms and multiple window rigs in one module are rejected by the packer. Check resource names against other mods separately. The runtime validates each section before applying cuts. Test a bad count in a **copy**. Check for stale companions and verify the other rooms still load. Re-run the bake when geometry, emitters, colors or probe settings change.

The static path shares materials, contact and bounce, probe filtering and air scattering. The cabin's curved projection, floor sampling, keyed furniture, instrument artwork, localized haze, motes and battle light need separate authoring. Keep these out of the default room recipe. A second use is the signal to extract the relevant parameterized feature. This preview still needs memory budgets, shared resident resources, levels of detail, streaming and settings integration before campaign rollout.

## Prepare the gameplay build

Use the [Endar Spire kit](SHIP.md) as a worked example of survey-driven placement, curved runs, clearance checks and compact multi-room packing.

For dense rooms, try [distance-based detail](STREAMING.md) between optimization and packing. Keep a fixed-detail control build. Record the cost inside the room, in the next room and on the return trip.

Run the [optimization pass](OPTIMIZATION.md) on each complete bake before packing the gameplay preview. Use the original bake for visual QA. Check both sides of an area transition at the same settings. Record vertex count, texture size, per-process graphics memory and resident memory separately.

## Review at play speed

Capture **Original (Remaster off)** first, then **Remaster on** in separate processes. Hold lens, lighting, AA, exposure, resolution, starting state and input script constant. Confirm the baseline has no active manifest. Use the same profiles or fresh identical copies. Repeat once with the live development switch for visibility and material state. The switch retains both variants, so measure steady-state cost separately.

- Check the original scripted camera. Walk the route under normal third-person control, turn, reverse and stop. Inspect the nearest wall, trim, shoulder, character feet, usable target and shadows. Check a grazing angle in the viewer. Check idle shimmer and a moving highlight. Activate moving objects through their full travel. Verify companion clearance and script progression separately. Label bypassed scripts, free cameras, blocked checks and assumptions.
- For matched stills compare `facts.camera_frame`, player position and capture timing. A player can stop in the same position while the camera is still catching up. For video, record the same `film 7s walk 60fps` console command in each process. Check the motion visually. Matching timestamp files do not guarantee identical simulation paths.
- Use the following with FFmpeg (libx264 and drawtext) and the two run folders. Repeat `--shot` to append more routes. The tool verifies 16:9 sizes, frame counts and timestamps. It trims equal lead-in and keeps the gameplay frame visible.

```sh
python3 -B tools/remaster/compare.py --fps 60 --skip 45 \
  --shot 'Bunk aisle' "$off/walk.rgb" "$on/walk.rgb" --out "$d/route.mp4"
```

- For measurements disable film and screenshot capture during the timed interval. Use `KJK_GPU_TIMES=1`, allow pipelines to settle and take a fresh interval with `wait 155f; dump warm; wait 600f; dump measure; quit`. Record adapter, settings, frame counts, median, p95, p99, worst frame, hitches, opaque GPU time, draws and process memory. Measure load and peak separately. Repeat both modes and report variation. A paced frame rate can hide higher render cost.
- Run the relevant route from the project instructions. A successful sim route does not check image quality. A successful render does not check the quest.

### Handoff for each new area

Copy these fields into the area's working notes. Keep source data, images, runs and machine paths local. Add durable design decisions and exceptions to project docs.

| Record | Required detail |
| --- | --- |
| Research | Game, build, scene state, sources and open questions. Separate observation, script evidence and inference. |
| Identity | Module and rooms, operators, purpose, emotional beat, three original landmarks, colour and light relationships, intentional quiet space and a local quirk |
| Changes | For each proposed edit, record the source, visible limitation, purpose, what stays intact and a comparison that could disprove it |
| Constraints | Entry, exit, protected geometry, animations, actor paths and camera positions |
| Reuse | Family, palette, shared parts, dimensions, pivots, variants and reason for bespoke work |
| Build | Source revision, Blender collections, job, cut expectations, probe and local outputs |
| Evidence | Matched stills, walking comparison, interactions, route, negative test and remaining gaps |
| Budget | Geometry, resources, frame time, memory and load versus original, with hardware and conditions |
| Decision | Keep, revise or unverified for visual fidelity. Record technical readiness separately, with the smallest next test and missing evidence. |
