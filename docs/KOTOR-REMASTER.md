# KOTOR Remastered Graphics

The remaster began again on the branch `kotor-remaster-v2` on 27 December 2026. The branch starts from the kjk team's remaster branch, `remaster/main`, and every place is an ordinary mod. The [remaster skill](../skills/kjk-graphics-remaster/SKILL.md) holds the current rules and the order of the work. The records of finished rooms on this page describe the first version on the branch `kotor-remaster`.

**Goal** — Install KJK alongside an owned copy of Knights of the Old Republic, select **Remastered Graphics** in the game and play through either ending. Switch back in the same frame of a conversation or the same stride through a doorway. One launcher, one installation, one set of saves.

The original game sets the art direction for each scene. Preserve the specific character of KOTOR 1 and KOTOR 2, including differences between places that appear in both. Pursue modern fidelity through physical construction, light, materials and motion. Keep original story, timing, camera work and game rules intact.

## Art direction · A familiar place at a new level of detail

Before changing the art, follow the [location research and review procedure](../skills/kjk-graphics-remaster/references/original-first.md). Establish what happens here, what makes this space recognisable and why each change is needed. Record what the original leaves quiet or unusual. Protect those choices through the entire pass.

- **At a distance**, preserve the skyline, proportions, dominant colors and rhythm of light. The two halves of Upper City should look like districts built by the same civilization. Keep Dantooine's open stretches of gold grass and distinctive trees visible beyond the new ground cover.
- **At player height**, build the depth the original art suggested. Recess a window into its hull, seat the panes in seals and let the frame cast a shadow across the sill. Concentrate detail where systems meet, people work or water collects. Give the eye broad, quiet shapes between these clusters.
- **Up close**, show how each place is used. Fingers polish a latch, boots scuff a threshold, a replacement panel has fresher paint. A maintained Republic ship, a wealthy apartment and a wet service tunnel deserve equal care and different histories.
- **In motion**, make light and movement explain the space. Let a hatch cut a pool of light as it closes and let a gust pass through grass in waves. Preserve readable faces, usable objects, clear paths and a steady idle camera. Keep effects consistent with the current story beat.

For every comparison image, show **Original (Remaster off)** first or on the left and **Remaster on** second or on the right. Always use the original game as the baseline. Match camera position, lens, exposure, resolution and scene timing across both captures.

Ask which details could only belong here. If a space could pass for any futuristic setting, revisit its architecture and materials before adding props.

[Campaign review checklist](remaster/K1-COVERAGE.csv) · [KJK development guides](INDEX.md)

### Environment review standard

The Endar Spire production record (`tools/remaster/SHIP.md` on `kotor-remaster`) covers 17 room previews across two connected modules, clearance checks, costs and a reproducible original/remaster gallery. The opt-in renderer can load a local indexed art bundle without modifying game files. Campaign packaging, the player setting, hardware budgets and final art approval remain open.

Use the Endar Spire crew quarters (`tools/remaster/README.md` on `kotor-remaster`) for examples of construction and verification. Reassess their appearance against [the original ship](remaster/endar-spire.md) before extending a treatment. Follow the environment production guide (`tools/remaster/PRODUCTION.md` on `kotor-remaster`) for family kits, room recipes and handoff. Consult the gameplay record (`tools/remaster/REVIEW.md` on `kotor-remaster`) before estimating cost. Review from the entry, at arm’s reach and on the way out. Record unresolved issues with the captures.

| Check | What to look for |
| --- | --- |
| Identity and route | Recognize the original landmarks in a thumbnail. From the first playable camera, find the next usable object and the exit without extra signage. |
| Construction | Inspect the shell and its joins in raking light. Model thickness, returns, fasteners and moving parts where a player can see them. Keep editable Blender sources for close-up work. |
| Evidence of use | Name the last routine activity here and what interrupted it. Place a few connected details on real supports. Leave enough quiet space for gameplay and give each location its own history. |
| Materials and light | Check that cloth compresses, metal catches highlights, and small objects cast shadows where they touch. Inspect reflections, seams and wear at walking distance and close range. |
| Motion and interactions | Orbit at a grazing angle, stop the camera, then move again. Check for duplicate faces, shimmer and floating edges. Test the full travel of moving parts, scripted poses, companion paths and interaction reach. |
| Comparison and cost | Capture matching original-off and remaster-on stills and a moving pass. Record geometry, memory, load time and frame cost on the target hardware. Flag missing measurements before approving a room for release. |

In the cabin, the kit bag and headset carry the same watch markings. The unfinished hand and spilled drink suggest a sudden departure. In the corridor, carry the same hull construction through the hatch and let damage to that structure explain what happened next. Choose fresh evidence in each space.

## Starting point

The initial code baseline is upstream KJK `9686306e`. At this checkpoint only this plan, the checklist and its index entry differ from upstream. The fork's earlier Taris experiment stays archived. Start every graphics system and every piece of remaster art from the stock KJK baseline. Do not port its switch, generators, shaders, meshes, materials, configuration, scene placements or packs. The previous experiment has no production credit. All 117 modules await art, play and performance review.

The new work starts with visual design. The implementation proposals below are subject to the results of the first two playable scenes. A checkbox, successful import, higher pixel count or color grade alone cannot pass an art review.

## Stage 0 · Establish the reference

1. Run the upstream build against an isolated view of an owned K1 installation. Exclude loose overrides, third-party modules, external packs, launcher presets and previous caches. Keep install folders read-only. Record build, module, camera, presentation settings, GPU, resolution and time of capture. Keep game-derived files, dumps and images local.
2. Capture the opening cabin in `end_m01aa` and the courtyard in `danm14aa`. Plan a locked view, a slow lateral move, an idle hold, a reverse angle, a door crossing and a dialogue cut. Repeat from the same saves and inputs when a candidate exists. Preserve lens and exposure settings during comparisons.
3. Survey room bounds, floor and ceiling heights, walkable edges, door travel, interactive objects, paths, character sockets, camera frusta and scripted transforms. Use these constraints to author original visuals. Keep simulation geometry under KJK's control.
4. Inventory shared assets separately from room placements. Track each kit, garment, species, ship exterior, animation set, effect and cinematic variant against its dependencies and owner. A module count alone cannot predict the art budget.

## Stage 1 · Build the first playable scene

**Endar Spire, wake-up berth to the damaged corridor.** Preserve the paired bunks, pale hull, deep red ribs and offset stripe across the oval hatch. The opening shot should tell a player how this ship is built, how someone lives here and what just went wrong. Start with a new scale model of the entire space. Test the silhouette and depth under a plain matte material before spending time on textures.

| View | New art to author | Acceptance test |
| --- | --- | --- |
| From the berth | Keep both low bunks flanking the center console. Give the red frames rolled edges, inset bedding and a recessed service panel. Set the bright horizontal lights behind real louvers. | Move sideways. The frame, fabric, luminous slats and hull should separate in depth. Keep the route to the locker clear. |
| Across the cabin | Carry the red arch around the pale shell. Rebuild both workstations with shaped cowls, amber screens and recessed controls. Sink the four window panes into a deep sill above the locker. | Turn from the beds to the desks and locker. Match the original balance of cool light and amber screens. Keep the locker easy to find and the ceiling seams continuous. |
| Through the first hatch | Follow the original oval opening and red crescent. Model nested seals, a recessed track, a slotted threshold and a mechanism aligned with the existing door motion. | Open and close from either side. The stripe must travel with its panel. Walk through with a companion and inspect the silhouette and shadows from behind. |
| Into the corridor | A broken run of the same construction, buckled outer panels, exposed inner structure and a localized failure of light and airflow | Light, dust and shadow react to the moving door. Keep the route readable during a fast turn. Check the view back into the cabin. |

First deliver a complete, newly authored cabin and hatch in a development build. Replace the visible shell as a unit, including its shadows and indirect lighting. Review a silhouette pass, a finished material pass and a moving sequence beside the clean reference. Reject decorative overlays that leave the original flat profiles intact. Only extend into adjacent rooms after this holds up in motion.

## Stage 2 · Integrate new art and live switching

- **Asset contract.** Design a versioned scene manifest keyed by module, room instance and stable object identity. Declare replacement scope, local transforms, animation bindings, bounds, dependencies, level-of-detail meshes and lighting data. Keep material, geometry and lighting versions together. Validate missing anchors, double ownership, invalid bounds and broken dependencies when authoring and loading.
- **Authoring.** Build a local preview that draws door sweeps, floor clearance, interaction reach and scripted camera frusta. Export a single kit from the art tool, update each placement and check alignment. Give contributors diagnostics that point to the offending object. Add original synthetic fixtures for these checks.
- **Runtime.** Preserve KJK's entities, scripts, collision, triggers, inventory, party, audio and save state. Bind render instances to those entities. Prepare replacement resources asynchronously, synchronize the current pose and door state, then swap the entire visible set at a frame boundary. Retire stale lights, shadow casters and reflections together. Invalidate temporal history once on the swap. The camera transform must stay fixed at rest.
- **One control.** Expose a new persisted Graphics setting when both presentations work. Keep the current view live during preparation, show progress for a cold load and cancel superseded requests. On an invalid pack, leave the last complete view active and show a precise diagnostic. Switching must never require travel, a new game or a save reload.
- **Delivery.** Install compatible, independently distributable original content with KJK. Version the manifest, check integrity and keep rollback possible. Index local game data in a private cache. Preserve mod priority and detect incompatible replacements. Include no extracted game data in source control or distribution.
- **Proof.** Compare gameplay state at matched simulation steps with switching disabled and enabled. Test rapid reversals, mid-dialogue cuts, combat, opening doors, streaming boundaries, save/load and returning to the menu. Check for duplicate render objects, stale frames, resource growth and input hitches.

## Stage 3 · Raise the rendering standard

| Work | Implementation in KJK | Prove it on screen |
| --- | --- | --- |
| Architecture | Author full replacements, openings, curved profiles and layered ceilings around measured anchors. Preserve doors, light nodes and scripted parts. Build a Studio overlay for swept doors, camera frusta, navigation clearance and interaction reach. | Check the first hatch and a courtyard entrance with followers. No floating braces, false doors, obstructed faces or overlapping surfaces. |
| Scale and streaming | Start with authored mesh levels of detail (LODs) selected by projected size, shared instances, texture mips, room visibility and grouped distant meshes. Stream adjacent rooms and tag skyline proxies separately. Profile before adding GPU-driven cluster selection. | Move from the near shop counter to the far skyline. Window rhythm and sunlit edges persist. A fast turn reveals no empty scenery. |
| Surface response | Standardize real-world texture scale, trim sheets, bevels, layered detail normals, curvature masks and decals. Use [KJK companion maps](TEXTURE-MAPS.md) for normal, roughness/metalness, glow and height. Separate painted metal, exposed alloy, ceramic, stone, skin and fabric under neutral light. | The same panel reads differently dry, dusty and wet. Wear follows handles, traffic, water and heat. Avoid a common wet gloss on every floor. |
| Light and shadow | Rebuild bakes, probe placement, reflection captures and contact occlusion against the replacement geometry. Use dynamic local lights and shadows for actors and moving fixtures. Add optional ray-traced enhancements with probe and screen-space fallbacks. | Doorways lose light leaks. Companions cast grounded shadows. Neon and sunset remain localized. Faces retain detail looking toward a bright window. |
| Atmosphere, terrain and water | Drive sky gradients, distant haze, localized fog, wetness, flow, steam and particles from [area looks](WEATHER-AND-FOG.md). Build terrain layers, rooted foliage, bent grass and wind at multiple distances. Match water planes to banks and ceilings. | Compare Undercity runoff, a dry plain and the Manaan coast. Foam meets the shore. Fog respects interior boundaries. Water never hides a path marker. |
| Image stability | Supply motion vectors for skinning, foliage and animated surfaces. Handle disocclusion, transparency, particles, reactive masks and cuts. Compare native, TAA, FSR and DLSS with frame generation off first. | Test a static skyline, slow pan, sudden turn, dialogue cut and menu return. Check thin rails, hair, sparks and text for crawl, trails or double images. |

Build on the existing KJK renderer. Keep world-specific decisions in authored data. Compare techniques against the same reference views before taking on a new renderer feature. Keep the [lighting](LIGHTING-PLAN.md), [texture](TEXTURE-MAPS.md) and [weather](WEATHER-AND-FOG.md) guides close to the implementation.

## Stage 4 · Prove the approach outdoors and in close-up

**Dantooine courtyard to the open fields.** Author a second architectural kit with deep reveals, sheltered walkways and sunlit masonry. Shape the terrain down to the edges of steps. Build grass clumps, varied ground cover, wind response and a horizon with distinct depth layers. Walk from shade into sun with a full party and turn back. Review shadow stability, distant silhouettes, hair against the sky, ground contact and exposure through the doorway. Use the same import and switching code as the ship. Measure authoring time, rework, texture residency and frame cost before scheduling the planet.

**Faces and bodies.** Test a head, eyes, hair, teeth and complete costume in both scenes early. Retain identity, expression timing, speech synchronization and eyelines. Bind new render rigs to existing action events and attachment points. Test material response on skin, woven cloth and hard surfaces. Audit neck seams, gaze, hands, seated poses and footsteps. Expand to player choices, party members, species, crowds, disguises, alignment, portraits and cutscene doubles.

**Droids, creatures and vehicles.** Build articulated shells, living anatomy, deformation, surface wear and secondary motion around the existing gameplay and event timing. Review close-ups, locomotion, contact and distance transitions. Match ship exteriors, boarding ramps, cockpits, interiors and flight shots across modules. Treat takeoff, landing, transitions and pre-rendered sequences as separate review items.

## Stage 5 · Produce and review the campaign

The [checklist](remaster/K1-COVERAGE.csv) is an inventory of 117 modules with 1,293 room entries, 724 doors, 3,214 placeable placements, 1,619 creature placements and 1,137 cameras. Counts include repeats. Each row suggests a future review shot. Finish shared kits before producing variants. Review scripted scenes with their parent location.

| Wave | Modules | Room entries | Art direction and the scene that tests it |
| --- | ---: | ---: | --- |
| A · Endar Spire and Taris | 25 | 328 | Build the ship, skyline and city districts from original designs. Compare north and south on foot, return through residences, clinics and apartments, then descend through clubs, industrial bases, shafts and sewers. Finish the estate and boarding sequence. Race at full speed. |
| B · Ebon Hawk family, turret and Yavin Station | 7 | 72 | Give the ship patched hull plates, identifiable rooms and lived-in crew stations. Match its silhouette in hangars and flight. Review all five `ebo_` modules separately, including the prison scene. Check turret visibility and repeat station visits. |
| C · Dantooine | 8 | 78 | Extend the courtyard study to estates, caves, fields and ruins. Use wind, grass height and eroded paths to express distance. Contrast domestic and ancient interiors. |
| D · Tatooine | 12 | 94 | Sun-bleached plaster over thick walls, deep awning shade, sand accumulating against foundations and heat haze at distance. Make the shops, enclave, desert and race course read at different speeds. |
| E · Kashyyyk | 8 | 66 | Giant trunks carry real structural loads. Layer canopy, suspended paths and the village above a dark humid forest floor. Differentiate both homes and preserve visibility through undergrowth. |
| F · Manaan | 11 | 186 | Pale sea-facing architecture, salt deposits, restrained specular response and rolling ocean swells. Contrast the city and race course with sealed research corridors and particulate-filled water. Test pressure doors and underwater silhouettes. |
| G · Korriban | 9 | 99 | Wind-carved stone, burial scale, hard shadows and dust. Give each tomb its own stonework, light sources and damage history. Protect puzzle readability without painting hints onto props. |
| H · Leviathan | 4 | 97 | Strict repetition and cool directional light distinguish military spaces from the Republic ship. Review cells, command, bridge and hangar across party changes. |
| I · Unknown World and Star Forge | 13 | 174 | Shoreline foam, stranded wrecks, humid settlements and ancient masonry give way to immense moving machinery. Stage the temple summit and final platform for both endings. Keep characters legible against the brightest effects. |
| J · Scripted scene modules | 20 | 99 | Review every `stunt_` set with its parent wave. Check cutscene doubles, alternate outfits, bespoke backgrounds, reflections, lens framing, fades and the hand-off back to gameplay. |

Set the artistic direction within each world. On Taris carry the same skyline, masonry proportions and dusky light between Upper City North and South. Let individual homes tell different stories, from the abandoned hideout to an occupied, affluent flat. Below the city, carry the same level of detail into damp concrete, patched infrastructure, rust and runoff. Check every threshold from both sides.

## Stage 6 · Qualify a release

| Profile | Proposed target | Reduce first if over budget |
| --- | --- | --- |
| Scalable | 1080p output, 6 GB card, 30 fps, p95 ≤ 33.3 ms | Reflection resolution, distant shadow updates, volumetric samples, optional crowd density |
| High | 1440p output, 12 GB card, 60 fps, p95 ≤ 16.7 ms | Distant material detail and secondary lights. Keep close-up heads and authored silhouettes. |
| Showcase | 4K output, 16 GB card, 60 fps with quality upscaling, p95 ≤ 16.7 ms | Ray tracing distance and secondary bounces before touching geometry or legibility |

These are proposed budgets. Name the test hardware and record native and internal resolution, drivers, cold and warm runs, frame-time percentiles, peak GPU memory, loading and switch latency. Measure without frame generation. Track idle drift and motion artifacts separately from speed. Test at least one machine without vendor-specific acceleration.

For each module, record a build and evidence for three independent decisions.

- **Art** — Matched views and continuous footage show new silhouettes, consistent materials, correct light transport and believable motion through ordinary spaces as well as key shots.
- **Play** — Walk and interact in both modes. Verify doors, sightlines, dialogue, scripted movement, camera cuts, idle stability, switching and saves. Test relevant quest outcomes and transitions.
- **Performance** — Meet the selected profile through the worst view, fast traversal and repeated switching. Check for leaks and document any fallback.

Keep a row pending until the corresponding evidence exists. Reopen affected reviews when a shared asset changes. Before release, install from scratch, update and roll back, test mod conflicts, and play through both endings. A player must be able to return to the original presentation at any point.
