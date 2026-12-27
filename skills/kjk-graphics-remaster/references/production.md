# KJK environment production practice

This page was written for the first version of the Endar Spire. The guides, build jobs and scripts in `tools/remaster/` that it names are on the branch `kotor-remaster`. `KJK_ROOM_ART` and `rooms.py pack` belong to the old room packs, which this branch does not have. [Remaster mods](remaster-mods.md) explains the current method. The advice about design, materials and light still applies.

Before authoring, complete the [location brief](original-first.md) and check the sources for this game and scene. Use the current checkout for commands, job fields and measurements. Reuse fittings only when the source supports them.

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

### Lessons from the ship

Read `tools/remaster/SHIP.md` before extending a family. Start from the room survey. Reuse a measured bay pitch and the same material library. Preserve silhouettes, glazing, animated screens, door motors, exterior effects and recognizable light patterns. Change damage, work surfaces and signs of occupation by purpose. Keep the halo of a task light attached to a physical fixture.

- Draw the empty space too. Protect aisles, hatch sweeps, gear, cargo and recesses with named clearance boxes. Test sloped passages in short intervals. Run `rooms.py check` before baking. Connect both edges of curved profiles at every station to avoid a face spanning the aisle.
- Check real interaction positions. Load a gameplay save, capture `dump terminal` and run `rooms.py check <job> --pose <run>/terminal.json`. Repeat the flag for more positions. If a sample catches an obstruction, add a named clearance volume to the room recipe so the next build checks it without a save. Verify the route in motion with companions.
- Add `--map <fresh-path>.html` to a room check for a local plan of the actual fitted meshes. Inspect slices at ankle, waist and head height. A red face marks the first obstruction. Recheck after each repair. Sampled slices can miss thin surfaces, so keep the full triangle check and the in-game walk.
- Measure a recess at the deck lip and at the lower compartment. Protect them separately. A broad clearance check can pass while a strip of sky remains visible. Include a steep overhead pose and a reverse view in the comparison plan.
- Keep animated readouts and their surrounding solid parts in separate lists. After replacing a console or seat, check each preserved lit face for a backing, bezel clearance and visible controls. Match each surface angle individually. Check the lower edges from below eye level.
- Give the outside of a bend more panels. Check both ends from standing, low and reverse views. Inspect corner returns for light leaks and seat backs against adjacent paths. A clearance test covers only the volumes provided.
- Preserve the difference between a cargo bay, a maintenance station and a bridge. Let the same wall kit carry recessed restraints, a tethered cell on a test stand or instruments according to function. Match the deck to shallow threshold drops and leave moving sleeves and door signs intact.
- Rebuild every consumer of a changed Blender collection. Review a complete staged module, including the original off first, then on, then a live switch. Benchmark outside the recording pass and keep the room set fixed. Distinguish load time, file footprint, resident process memory and GPU cost.

## Technical choices

- Inspect the module with `KJK_ROOM_SURVEY` before authoring. Keep extracted data and footage local. Plan only confirmed stationary surfaces. Validate the cut and a failed count. The bounds are a fit check, not a pathfinding test.
- Store a family palette and emitter power separately from local placement. Use one Blender collection per fitting with an attachment pivot. Export positions, normals and UVs in metres, Z up. Rotate a reusable collection around its pivot before translating. Preserve artist edits and split normals. Check an actual second placement.
- Group the shell, trims and furniture for contact light. Align wear between color, normals and roughness. Bake occlusion, direct lamp visibility and diffuse bounce again when geometry, color or emitters change. Place the reflection probe inside the occupied volume. Check its enclosure. Compare moving highlights against the broad static reflection. Limit local haze and transients to plausible sources and confirm timing in game.
- Reuse the shared static path first. Specialist jobs currently handle keyed rigs, shaped probes, cabin deck sampling and narrative effects. Keep special cases isolated. Document a family-wide constraint only when it generalizes.
- Package the rooms with separate resource prefixes and `rooms.py pack --bundle`. Mount only the generated root in `KJK_ROOM_ART`. Test with a disposable profile and a clean game view. A texture collision should keep the module original. A damaged room should leave its neighbours usable.
- Record camera poses once per family in a review TOML. Use `tools/remaster/review.py` for original-left and remastered-right pairs. Check warnings, detail failures and original views with no replacement groups. Retest at gameplay height and in script-driven cameras after the still review.
- Measure idle and moving views separately. Separate the first lighting build from warm cache runs. Record the module, build, GPU, resolution, renderer options, memory, p95 and hitches. Track unique image data separately from local material settings. Avoid multiplying high-detail resident geometry before measuring the cost.
- Check that a walk actually moved. Use the warm, measure and finish dumps in `tools/remaster/walk.py`, then check the screenshots. Discard fades, conversations, stationary samples and failed or unloaded art. An area entry bypass may still leave a trigger or radio call in the way. Document any test fixture and check the scripted route separately with ordinary game resources.

### Budget check

Use `tools/remaster/OPTIMIZATION.md` after baking. Keep the full source pack. Compress material sets and reduce lightmapped static surfaces in a separate output tree. Inspect the pillow, leather, bevels, contact shadows, reflection edges and controls at gameplay distance and at a grazing angle. Check the whole colour, normal and roughness set together, including TXI sidecars. Lower the geometric error or omit reduction if a seam opens. Compare independent process and GPU memory readings over repeated matched runs. Keep warm-up separate from walking performance. Only claim performance for measured hardware and scenes.

For dense rooms, follow `tools/remaster/STREAMING.md`. Protect the silhouette, attachment seams and baked lighting at both distances. Keep the complete optimized pack for measurement. Check cold entry, a slow approach, a quick reversal, a distant room, a cut back and the live switch in playable third person. Verify `room_detail` in both module and play dumps. Compare memory inside and outside the room and record the cost of keeping both mesh levels nearby. Share identical pixels while preserving local light and material bindings.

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
