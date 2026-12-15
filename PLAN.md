# Taris remaster plan

Build an optional visual overhaul for KJK. Keep Taris recognisable from a normal gameplay camera. Preserve its skyline, rounded doorways, warm interiors and clear routes through the city. Judge each change by what the player sees in motion and in conversation.

## Starting point

The local `brcly/taris-remaster` branch starts at KJK `v0.25.0` (`75afccd0`). Hands is the visual baseline. Drape is the previous comparison build. The [fork](https://github.com/brcly/kjk) and [upstream](https://github.com/kjk-engine/kjk) have separate remotes. The fork's main branch was 44 commits beyond the preview base at setup. Keep the first review on the tested base. Evaluate newer upstream changes separately.

| Area | In the preview | What to check next |
| --- | --- | --- |
| Upper City South | Redesigned facades, shopfronts, plaza furniture, ambient people and light sources | Check sightlines and how people use the space. Keep doors and travel routes clear. |
| Starting hideout | In `tar_m02af` the suite is vacant. The covered table, empty tool racks, stripped second bed and dusty surfaces catch the sunset. Only the bench and one bunk have task lights. | Check Carth's opening conversation and the locker, bench and exit on a fresh save. |
| Upper City apartments | Nine occupied flats use full replacement interiors with vaulted ceilings, picture windows, sunset lighting and individual furniture plans. The separate hideout and the two residential rings keep their own designs. | Check Dia, the north party, door access and lift routes. Preserve original room signs, usable containers, residents and quest objects. |
| Upper City North | Shares South’s dusk lighting, reflective paving, metal vaults, recessed glazing and distant spires. Its own light positions follow the market and cross streets. Tower entrances, the showroom and the viaduct retain their original openings. | Check the lift and both viaduct approaches. The shop displays and distant buildings are visual only. |
| Smaller Upper City interiors | Stocked droid workshop, display bays, service counter, monitor banks and treatment lights at the clinic, hanging brass and drawers in the south shop, foyer trim. | Check Janice and T3, the frightened patients, tank cutscene, vendors and clinic conversations. |
| Upper City Cantina | Circular bar with four order pads, an animated bartender, illuminated bottles and neon reflections. The north lounge has a five-person show with moving spotlights. Fourteen seated patrons across the cantina. | Check the duelling club, clearance at the north chairs, conversations and original card tables. The order pads, extra bartender and seated patrons are visual only. |
| Lower City street | Suspended work lights, service pipes, illuminated wayfinding, damp deck reflections and a cooler street grade in `tar_m03aa`. | Check the lift, first encounter and both bends at player height. Interiors are separate. |
| Javyar’s Cantina | Wraparound counter, coloured table lighting, Pazaak rails, the west bar, moving stage lights and brass fittings in Zax’s hall. | Check conversations, entry and seated views. Keep the original cast, stage and card props in place. |
| Lower City apartments | Both blocks have fitted pipework, dimming service lamps, lit door markers and individually dressed bunk and table layouts. | Check doors, conversations, storage and the hologram puzzle in both blocks. Keep new fittings off the walking surface. |
| Duel arena | Championship floor, overhead lamps, illuminated galleries and two club crests | Check the scripted entrances, duels and victory cameras. Keep sightlines across the ring clear. |
| Swoop platform and track | Both platforms have gantries, scoreboards and lighting. Overhead gates and lane markers run down the course. | Play a timed run, check acceleration pads and finish, and check spectators on the restored platform. |
| Undercity | Salvaged awnings, rain tanks, Igear’s stall, suspended lanterns and braziers in the settlement. Beyond the gate, broken spillway machinery, pier galleries, collectors and a scorched impact trench with a damaged pod casing. The exterior grass uses curved blades, broad leaves and reeds along the edges of shallow pools. | Play the rescue and patrol encounters. Check the survivor dialogue, both sewer approaches, quarantine, lift crowd and trader. Check movement against the visual additions at ground level and grass performance on lower settings. |
| Lower and Upper Sewers | All 36 room models. Animated currents, wet masonry, steam, pump galleries, holding pens and a nest. Slatted intakes and broken lifting rig in the Rancor chamber. Fittings share the original walls’ damp lines and mineral streaks. Checked 38 door placements and six junctions. | Play through the force field, rescue, ladder transitions, bait interaction and creature encounter with a full party. Check frame times during combat. |
| Hidden Bek and Black Vulkar bases | The Beks have team insignia, track maps and trophy cases. The Vulkars have a vented lift core, a stocked bar, card tables and parts stores. The garage has suspended drives, a working test stand, a welding arm and a lit accelerator cradle. Checked 65 door approaches and static character and object positions across five modules. | Play both quest branches. Check bodyguards, the lift, moving patrols, storage and accelerator pickup. Secondary corridors still share rails and lights. |
| Sith Base | Fitted reception counter, detention pod collars, ward bunks, lab and barracks displays, a rotating projection in operations and a fluted backdrop in the governor’s office. Checked all 20 door approaches and static placements across both floors. | Play the prisoner puzzle, test the terminals and footlockers, and check moving companions and dialogue framing at the lift and in the governor’s office. |
| Davik’s Estate | Sunburst fountain, skyline panels, furnished suites, baths, banquet tables, service lighting and a refitted hangar with gantries, service bays and guide lights. Checked 20 door approaches, placed objects, ship bounds and boarding ramp. | Play the guided tour, test guest storage and the cage release, then check the hangar encounter through boarding. |
| Characters | Fitted hair, face and eye details, clothing folds and reshaped fingers on selected models | Check skin, hair roots, gloves and cloth under the same light. Try dialogue and movement. |
| Runtime | Opt-in geometry, material and lighting changes on top of the DLSS build | Compare with all preview options off. Check both the default renderer and DLSS. |

Coverage is limited to selected assets and scenes. The last hands comparison sampled 18 camera positions and 58 frames per build in the apartment. It did not exercise the campaign.

## First review

- [x] Recover the Hands source against the release tag and keep the installed builds working.
- [x] Rebuild the Upper City and apartment pack and procedural surface maps from source. Compare all files against Hands and check route clearance.
- [x] Set up a public upstream fork and a local feature branch. Leave the changes local for review.
- [ ] Review the engine diff, generation scripts and this plan together. Check provenance of hand-fitted coordinates, model identifiers, material assumptions and comments. Keep game assets, extracted data, mod content, SDKs, captures and personal paths out of Git.
- [ ] Review the opt-in furniture collision separately. Verify that original navigation, triggers and progression still work with the pack present and absent.
- [ ] Run the full [contribution checks](CONTRIBUTING.md) and review the exact proposed commit contents. Get approval before committing or pushing. Keep the fork's main branch clean.

## Essence preview — character materials

Set `KJK_ESSENCE=1` alongside the apartment preview switches to enable
the material pass. Leave it unset or set it to `0` for Hands. The local
Essence launcher defaults to on. The stock game path needs no flags.

The preview uses the existing face maps and costume textures. Material
response comes from the fitted vertex tags and texture coordinates on
the two apartment heads and outfits. Skin uses wrapped diffuse lighting,
with roughness varying across the face. The moving iris carries an
approximate corneal highlight. Hair ribbons pick up directional sheen.
Fabric and leather use different grain, relief and highlights. The UV
footprint controls the fade of fine detail. Jacket panel classification
assumes the warm leather and cool cloth palette of the preview outfit.
Check recoloured mods separately.

Hands and Essence were captured from 18 matching cameras with 48 frames
per build, including bursts during idle animation. Both used the same
apartment lights and meshes at 1920 × 1080 with DLSS Quality. Camera
scripts match, but blinks and poses can differ. The median frame interval
over the paced camera waits was about 16.7 ms for both. An uncapped
measurement is still needed to compare GPU cost.

### Review before expanding coverage

1. Capture matching reference views of the two apartment outfits at conversation distance and at gameplay distance. Log camera, pose, illumination, resolution, upscaling and frame time. Keep the existing lighting and mesh fixed during this pass.
2. Begin with one face and its hairline. Inspect the active texture replacement and UV seams. Give skin, lips and hair separate roughness responses. Keep roots close to scalp colour under both ceiling and window light.
3. Separate cloth, leather and trim on the jacket. Compare glove seams with the bare hand and check the cuff from both sides. Fade fine texture at distance to prevent shimmer.
4. Check faces in dialogue, eyes and mouth in motion, and fingers in relaxed and curled poses. Compare with Hands side by side. Reject waxy skin, oily highlights, hard hair boundaries or details that only work in a still close-up.
5. Record the visual result and performance difference. Preserve a switch back to Hands before expanding coverage.

## Radiance preview — apartment lighting

Start with the apartment pack and Essence. Enable `KJK_RADIANCE=1` with
Baked or Enhanced lighting. Set it to `0` to compare against the previous
pass. The Radiance launcher uses its own copied profile. The game data,
geometry pack and material maps are unchanged.

The room and the two portraits project sunlight through the same rounded
opening. With hardware ray queries active, the renderer checks the sun
against nearby geometry, traces short contact rays, and tests visibility
along the reflected direction on floor tiles. Dynamic diffuse probes add
indirect light where the engine supplies coverage. The floor combines
that visibility with a projected window, ceiling strips and simplified
profiles of the nearest towers. The scattering calculation samples the
window opening along the view direction. It does not trace the full volume.

Without ray queries, the projected window, fixture lighting and existing
character contact approximation still work. Local ray effects and dynamic
probe lighting depend on the graphics settings. The city, normal game
renderer and Classic lighting retain their existing paths.

Verify both directions from the entrance and window, the table shadow,
bedside light, low views across the floor and characters near the window.
Compare GPU timing with identical camera order and settings. Revisit
shadow noise in motion, moving dialogue cameras and replacement room
meshes before extending the technique to another interior.

## Horizon preview — Upper City South

Start with the Taris market pack (`KJK_MARKET`) in Baked or Enhanced
lighting. Set `KJK_HORIZON=1` before loading the area. Set it to `0`
and restart for the previous exterior. The apartment still uses its
own Radiance switch. No changes to the pack or the installed game are
required for this pass.

The Dusk revision uses the same switch and geometry. It reduces direct
sun and sky fill separately in linear light, including their reflections
and the haze between towers. The emissive windows, strips and local lamps
retain their strengths. Compare the westward bridge, counter and fountain
against the original Horizon build when tuning the evening light.

The two fountains anchor the radial stonework and the borders of the
pedestrian lanes. The paving, buildings and characters share a western
sun, skylight and local spill from the counters and basins. The market
extras join the normal shadow casters with their animated roots. The
renderer still selects a limited number of nearby casters.

With ray queries, two samples test the solar disc against nearby geometry.
Short rays give contact shadows. Dynamic diffuse probes add bounce where
available. With traced reflections, a ray finds the nearest surface for
the floor reflection. The reflected colours approximate the nearby bands
of light, windows and sky. Without tracing, gallery planes and projected
caster bounds supply simpler reflections and shadows. Distant haze is
analytic. The positions of the lights and inlays assume the supplied layout.

Check across both plazas, along the bridge into the sun, under the
canopies and at the tunnel approaches. Check the crowd in motion and
compare with the switch off. Use the same camera script for GPU timings.

## Crest preview — Upper City South architecture

Crest uses the Dusk executable with a regenerated market pack. The new
geometry in `tools/taris/crest.py` follows the roof profiles at the two
fountains and the south bridge. The fanlights share the market awnings'
spring line. The higher windows use the existing glass material. The
lighting, residents, collision fixtures and apartment do not change.

Check the roof shoulders at both ends of the bridge and the east plaza,
then inspect each canopy from both directions. Verify the four extended
room meshes and compare the other pack files against Dusk.

## Street life in Upper City South

The market pack places 47 ambient residents. Its optional final column in
`people.txt` pairs speakers by number. Positive and negative numbers take
opposite turns. For a shopper using `browse`, the column gives the distance
to the next display in metres. Six-column packs still load.

The scene clock drives gestures, pauses and footsteps. Seated speakers
keep the original lower-body pose. Only bodies from the market list run
these routines. They add no dialogue, quest state or collision to a save.

Check both counters from the plaza, the north bench and the south table.
Watch a full exchange and both turns at the displays. Check the two
walking lanes where they round the fountain. Compare against Remastered
Graphics Off after loading the area again.

## Street-level detail in Upper City South

`tools/taris/frontage.py` builds four shop signs, terminal projections,
stock cabinets, display windows and entrance liners. `projection` encodes
the animated ink in the gap between the sculpture and apartment tags in
`odyssey.wesl`. Ship the renderer and regenerated pack together.

Check the signs from the fountain and under the awnings. Compare the
projectors from the front and side, then walk the entrance approaches
in both directions. Keep the original door animations, collision and
crowd routes clear. The entrance liners are decorative and the cabinet
doors stay closed.

## Coverage and limits

The base game has 23 Taris modules. All now have generated scenery, with
different levels of coverage. The restored `tar_m03ac` uses the same room
models as `tar_m03af`. The upper residential replacements and South market
remain the visual benchmarks. Much of the later city retains its original
shell, including secondary passages with only added lighting and fixtures.

The generators use measured positions and mesh signatures from the local
installation. `foundry.py` builds new triangles in local frames, and
`sockets.py` selects the corresponding static meshes. Geometry stays
visual only. The new lights and surface treatment follow the existing
Remastered setting. Bits 18–21 in the renderer select the district. The garage
uses district 8 for its oil patches, weld arc and sparks. The club models use
finish family 5 for rotating intakes and timing displays. The Sith base uses the same family for the projected globe, sector plots and readouts.
Material families 5–11 use the same packed colour format as the cantina.
The long course needs a larger coordinate bound for its single static room.
No extracted game models or generated binary packs belong in source control.

The next quality check is an uninterrupted playthrough at character height.
Compare door clearance, companion paths, clickable objects, dialogue and
cutscenes against the original. Record frame times and VRAM along the same
route. Fixed views can verify framing and loading but cannot cover these cases.

## Taris consistency review

Compared player-height views across the 23 modules in the optional pack. Six received additional geometry.

- The two Upper City residential rings now have bronze skyline panels, planters, winged medallions and mailboxes. The north ring leaves a gap at the original power conduit. The Upper City cantina entrance has a soundwave relief on each side.
- Both Lower City apartment blocks use guarded fans, heat exchangers and cylinder racks. Their service lights follow the building colours. The three street hubs have a salvage counter, a food stall and a parcel depot. All are decorative.
- The added triangles cleared 42 door approaches and 215 static placements in those six modules. Each street hub retains a clear 6.3 m centre lane. The ring fittings stay within 22.87 m of the block centre.
- Check moving actors and conversation cameras in the residential rings, the street encounters and the approach to Javyar’s. Also revisit the dark Hidden Bek quarters and the sightlines in the clinic. The review used fixed cameras and did not play these encounters.


## Endar Spire

The Remastered switch covers both tutorial modules. The ship uses the same
optional pack as Taris. Run `sh tools/taris/generate.sh` to build it.
`endardeck.py` describes 13 command module rooms and 4 starboard rooms in
deck coordinates. The other meshes carry the sky or join adjacent rooms.
Keep the anchors in sync with the room meshes. The fittings use existing room
visibility and leave the original doors, placeables, walkmeshes and scripts
in charge of interactions.

- Check the bunks and the footlocker from the wake-up camera. Compare the
  portholes and the light on the deck on both sides of the cabin.
- Follow the damaged conduit bays through the hold and up the ramp. Verify
  the branch hatches from both directions with party members present.
- On the bridge, check that the wire globe sits over the command table and
  the planet stays continuous across the forward windows.
- On starboard, check the droid and computer interactions. The green cradle
  and chevrons indicate the usable pod. The original pod starts the transfer.
- A headless route with combat assists reached Taris in 55 goals. It logged
  one missing script, `k_pend_carth11`. Review the opening dialogue, combat
  cameras and performance in a normal playthrough as a separate check.


## Next areas

- **Architecture.** Add depth to door reveals, rounded wall joins, recessed windows and roof transitions. Build detail into the structures. Match the local palette and avoid exterior scaffolding.
- **Street life.** Check the new groups in motion around quest actors and at conversation distance.
- **Interiors.** Check the cantina's lighting in motion. The bar reflects a softened projection of its sign colours. Three moving beams cast pools of light through local haze on the north stage. Check the five performers' idle loops, the deck edge and sightlines from the booths. Confirm the original cast can still respond to scripts and that the graphics toggle restores the original room.
- **Scale.** Measure frame time, memory, loading and distant detail on a fixed route. Expand to another area only after checking gameplay, mod compatibility and the unmodified rendering path.

## Working from this checkout

Read [AGENT.md](AGENT.md), [CONTRIBUTING.md](CONTRIBUTING.md) and [the build guide](docs/BUILD.md). Keep game installations read-only. Use a copied profile for preview runs.

- The renderer lives in `crates/game/src/scene.rs`, `scene/`, `viewer.rs`, `material.rs` and `odyssey.wesl`. Furniture collision is in `crates/collision_odyssey/src/lib.rs`.
- Run `sh tools/taris/generate.sh` with Python 3, NumPy and the pinned Rust toolchain. Each run creates a fresh directory under `target/taris/`. The script needs no game assets. The printed `pack` path is the value for `KJK_MARKET`. The separate `maps` directory contains optional surface maps.
- For the existing local setup, the ignored `.env` holds machine paths. Local probes and launch notes are in `context/taris/`. They depend on local resources and are excluded from the public source.
- Keep one KJK desktop entry. Update its build and pack in place for future previews. Use the same profile for both modes.
- With the pack installed (`KJK_MARKET`), use **Options → Graphics → Quality → Remastered Graphics**. It defaults to On. Load a save or enter another area to switch the scene and furniture collision together. Lighting quality, upscaling and other mods remain independent.
- When using the linked material view, set `KJK_TARIS_MAPS` to the absolute path of the generated maps so Off skips only the pack's companion textures. Leave preview variables unset to run without the pack. Compare on the same game data with the same camera and quality settings.
- Use `git diff` for tracked changes and `git status -uall` for new files. Run `cargo xtask publish-check` on the proposed index. Review its contents manually as well.
