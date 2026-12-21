# Endar Spire environment preview

The command module uses the [crew quarters](README.md), twelve other room recipes and an animated orbital backdrop. Its last survey entry is empty. Four more recipes cover the escape deck. The 09b door is unchanged. Both modules use the original walkmeshes, events, actors, doors and camera tracks. The bridge seats the live displays and glazing in new console bodies and pressure walls. This is a local art preview. Campaign installation and the player-facing option remain open.

See the [room-by-room ship review](SHIP-REVIEW.md) for crew access, the transition up to the bridge, the matched inspection cameras and their limitations.

## Build the shared library

Run from the checkout root in the [isolated game view](PRODUCTION.md). Use full original module surveys, including all rooms. The authoring tools require Python 3.11+, NumPy, Pillow, blake3, Blender, the [Embree baker](README.md#build-an-isolated-preview) and the [mesh reducer](OPTIMIZATION.md). Point KJK at the original game view and a separate profile. Keep both survey files in local scratch space.

```sh
unset KJK_ROOM_ART KJK_ROOM_ART_LIVE KJK_ROOM_ART_CUES
for module in end_m01aa end_m01ab; do
    KJK_ROOM_SURVEY='*' target/release/kjk module k1 "$module" \
        --lighting enhanced --headless --cmds 'wait 35f; dump survey; quit'
done

# Set command_run and escape_run to the two reported run folders.
d=target/berth
python3 -B tools/remaster/ship.py "$command_run/survey.json" "$escape_run/survey.json" \
    --cabin --bundle --out target/ship --baker "$d/occlusion" --reducer "$d/reduce"

# Check with the original game resources. The pack never goes in override.
KJK_ROOM_ART="$PWD/target/ship/preview" KJK_ROOM_ART_LIVE=1 \
    target/release/kjk module k1 end_m01aa --lighting enhanced
```

Use fresh output paths. The cabin has its own animation, prop and window rig. Omit `--cabin` and use `--include "$d/streamed"` to reuse a previously built [cabin](STREAMING.md). Repeat `--include` for each additional prebuilt room. A failed bake leaves completed siblings for inspection. Combine known-good rooms with `rooms.py pack --bundle` after a repair.

For a smaller pack, install the Python `lz4` package in the authoring environment. Add `--lz4` to the ship command or repack existing streamed outputs.

```sh
python3 -B tools/remaster/rooms.py pack --bundle --lz4 target/ship/*/streamed --out target/ship-lz4
python3 -B tools/remaster/orbit.py target/ship-lz4
```

For faster iteration, omit `--cabin` and use `--check-only` to validate the selected fitted rooms without baking. Repeat `--room 03a --room 06a` to select a subset. Use `--library target/ship/library` on the next job to reuse Blender exports. Re-export an edited library with its Blender script and `--export-only` in a working copy. Keep the source available while using its linked exports.

## Matched review

```sh
python3 -B tools/remaster/review.py --binary target/release/kjk \
    --bundle target/ship/preview --out target/ship-review
```

Open `target/ship-review/index.html` locally. [The shot list](reviews/endar-spire.toml) drives both launches per module. To review a different area, pass `--plan` with its own sections and six-number camera poses. The tool expects streamed groups in the second launch. It checks component failures, warnings and the module name in every dump. A stock fallback fails the review. Check shots manually for unloaded detail, changing effects, clipping and visible art errors. For gameplay use the developer F10 switch with `KJK_ROOM_ART_LIVE=1`. Leave live switching off for cost measurements.

The review also flags detail reads still pending at the time of the dump. Increase `--settle` from the default 60 frames on slower storage and repeat both launches.

### Republic colour check

Run the matched review with `--plan tools/remaster/reviews/palette.toml` after changing [Republic finishes](styles/republic.toml) or their lighting. Use the original OFF frame on the left as the colour reference. Compare large areas of paint away from highlights and instrument spill. Check the pale liners and burgundy ribs in `wall`, the wine stripe under different lighting in `hatch` and `door`, and the lighter maroon arches in `cargo`. Keep the white strips distinct from their pale housings and the amber instruments readable.

Republic rooms default to the `pearl` light profile. The bridge and escape passage use `light_profile='low_light'` to preserve shadow under the same paint. The ramp starts at the crossing's light level and fades to 32% of the incoming diffuse light over its first 5.85 m. Keep this fade in local floor coordinates. Compare both ends and the dark middle before accepting a palette change. The quarters keep their cool ambient light and separate floor map. Rebuild the textures, emitter lighting and reflection probes together.

### First corridor outside crew quarters

Use `--plan tools/remaster/reviews/duty.toml --settle 115` for the close views, reverse views, operator positions and shared fittings on both decks. Keep the red belt, hatch and original steam. The inferred maintenance crew can isolate the return lines from the access plates before removing a whole pressing.

Build the failed bay from `pocket(opened=True)`. Leave the neighbouring panels, seams, catches and edge strips in place. The two central pressings uncover a recessed service channel. Use `lifted` to pivot the inspection plate and its hardware together. The lower break in `torn` starts on the same rolled profile. Check that the intact 55 mm cover could close over the line, ferrules and work strip. Follow the lines into the next panel from both ends. Keep the overhead rails and panels clear through the approach.

Run `rooms.py check` with `--pose` from a corridor gameplay dump after moving either liner. The recipe reserves the central aisle, both hatch approaches, the conductor and its approach, and the droid. Inspect the left leg from above. The bent panel's backing projects farther than the painted face.

### Junction beyond the second hatch

Build `03a` with fresh Passage and Junction exports. The Junction library includes the assemblies from `blender_casualty.py`. Use `--plan tools/remaster/reviews/junction.toml --settle 122` for 19 matched original OFF and remastered ON views. Check the two dead ends through the original smoke. A fallen illuminated beam marks the south machinery bay. The shutter and its guarded side lamps close the east branch. Preserve the working light belt and cool hatch reveals along the route. Only the dead ends lose overhead power. Keep the original floor scars, effects and droids. The static debris from `box108` is replaced by flakes beside the failed panels.

The repeater board takes one bay opposite the turn. The field case is scenery and sits outside the main aisle. Check the case and the exposed liner from a low angle. Keep both conductor approaches clear. The south conductor in the branch stands 120 mm higher than the other one. Its shoe follows the original placement. Leave the status lenses animated. The room builder groups identical model and template pairs into one rig with multiple anchors. Check both instances after changes to that binding.

For a local walking check use `--at 46.57,36.05,-1.27,0` with the same movement sequence as the first corridor. A 602-frame paced 1080p sample on the RTX 4070 Ti SUPER gave p95 frame times of 17.46 ms OFF and 17.44 ms ON. Both recorded zero hitches. Sampled GPU memory rose from 817 to 1635 MiB. These runs exclude startup and use slightly different movement timings. They do not establish a minimum GPU.

At the turn, an ON → OFF → ON test kept the same scene generation and player position. With the exit unlocked in a separate test view, sighting the next enemy paused both modes. With those enemies neutral in the test view, the player crossed from Y 49.70 to 52.65 m and returned to 49.34 m in both modes. This tests clearance only. Verify normal tutorial progression in a story save. A deliberate triangle count mismatch on `object2753` restored the original junction while leaving the other rooms loaded.

### Transfer station

The Republic load crew work around a suspended table between two offset hatches. Keep the red arches with their inset opal strips, the asymmetric cargo stack and the two free aisles. The scale, scanner, missing cell and tripped bank beside the damaged droid suggest an interrupted inspection. These are visual inferences. The original game owns both usable containers, story triggers, droid and crew.

Rebuild `04a` from fresh Passage, Doorway and Watch exports. Use `--plan tools/remaster/reviews/transfer.toml --settle 115` for the load and container views. Two full-height illuminated frames now bear on the deck at the bay seams. Keep the working faces in the clear spans between these posts and use restraints at the stowage positions. Both offset doors must stay usable. Only the forward door belongs to this room.

Check the normal shift before the attack. The operator leaves the main aisle, stands on the grating, reads the load and works the shelf while a second crew member can pass behind. The original walkmesh dictates the height of the grating and the depth of the shelf. Measure the stopping point at each station. From the room centreline, the aft pair stop at 4.89 m, dispatch at 5.28 m and the forward port station near 4.15 m. The forward port station stays on the flat deck. Keep the four approach volumes in `watch.py` clear and check the live locker independently.

In the isolated transfer profile at 1440 × 810, start at `47.56,56.98,-1.27,0` in third person. Idle 1.8 s, walk forward 1.64 s, pause 1.15 s, then walk back 1.64 s. Both modes reached x = 50.49 m, z = −1.10 m and returned to x = 47.52 m with a steady idle camera. The station-only test on a 4070 Ti SUPER recorded final p95/p99 samples of 18.33/22.34 ms OFF and 18.55/19.55 ms ON, with zero reported hitches in those samples. The isolated station had 20 nearby groups and 649,402 nearby triangles. These capped samples cover the visual access check. Use a separate run for budgeting. A deliberately mismatched room digest preserved the original station.

The two static cargo nodes become six instances of the same deck cassette on opposite sides. The rear row stands on a raised bed. Keep the adjacent restraints recessed. The live loads use `blender_freight.py` and `fixtures.py`. Group moving blades under their original node names and keep the blade steps thin enough to nest. Four drums use the same binding. A separate usable template and two background containers share the metal trunk design. The footlocker uses the cabin assembly. Keep all of these in model rest coordinates and verify each placement after changes to a mesh.

In the isolated test profile, the entry was unlocked, the opening sequence bypassed and nearby enemies neutral. Both containers entered the same open state with one user in either mode. The forward door started the same event beyond the threshold in both modes. The event took over the camera. Ordinary campaign progression still needs a separate check. The live switch at the entry kept the camera and scene generation fixed. A deliberate mismatch in the triangle count of `box107` kept the original room.

Check open lids with a camera above the rim after Use. The closed metal lid concealed a swapped pair of leaf bindings. The corrected shallow pair sits next to the fixed leaves and all four layers stack at each side. One headless run terminated with SIGSEGV after saving the screenshots and completing the quit command. No core was retained. Two identical repeats exited normally. The cause is unresolved.

Short third-person walks before the leaf binding correction at 1920 × 1080 on an RTX 4070 Ti SUPER used enhanced lighting, TAA and full SSR. Start east at `47.01,53.54,-1.27,90` or west at `43.02,54.02,-1.27,90`. Idle 1.6 s, alternate walking forward and backward for 3.2 s each twice, then idle 3.5 s. Each paced sample covers 602 frames with switching disabled. The captures exclude initial loading and differ slightly in position. The west ON run overlapped another capture. These samples cannot establish minimum hardware.

| Aisle and mode | p95 / p99 ms | Hitches | Opaque ms | Mean draws | Process / sampled GPU MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| East OFF | 18.18 / 20.62 | 0 | 1.13 | 146 | 1603 / 811 |
| East ON | 17.44 / 18.14 | 0 | 2.91 | 182 | 4569 / 1671 |
| West OFF | 17.41 / 18.22 | 0 | 1.28 | 186 | 1628 / 811 |
| West ON | 17.62 / 18.20 | 0 | 2.50 | 208 | 4202 / 1701 |

### Crossing and scripted battle

For the [29 ceiling views](reviews/approach-ceilings.toml), rebuild the Crossing library and all four connected rooms together. Use `approach.passage` for the eight runs. Straight spans take a framed pipe well per section. The two bends carry uninterrupted burgundy covers. Both use the same light and conduit positions. Follow the grade on the ramp and keep the return light inside each well. Check `eastjoin`, `westjoin`, `southjoin` and `rampjoin` from below, then `slope` at a grazing angle. The rail shoe divides the diffusers and a recessed seal backs the surveying offset at the ramp. Leave the deck and hatch positions fixed.

Treat the east bend (`10`), crossing (`05a`), west gallery (`09`) and ramp (`06b`) as one camera sequence. Build all four from the command survey. The [crossing review](reviews/crossing.toml) has 20 matched cameras. Use `--settle 115` and inspect the original OFF view first. Check the event separately in third person.

- Use the [34 wall views](reviews/approach-hull.toml) with the same four rooms. Rebuild the Passage, Liner, Crossing and Junction libraries together. The straight walls use `approach.wall`. Reserve a 420 mm rib, then fit the two pairs of pressings to the remaining space. Only the lower straps continue around the outside bends. The inside toe falls towards the deck to clear the party's route. Check `inner`, `bend` and `curve` at grazing angles.
- At the crossing, `CrossHull` owns all four raised toes. `CrossDeck` ends at the drain. Check the eight ends of the belt and both rolls against the straight approaches. Use `heel` to check the corner and `cold` to check the low step beside the canister. Keep all four original protection volumes in the crossing, including the blast camera.
- The damaged pressings carry local strikes. The original script supplies explosions, smoke and actor movement. Keep the upright white lamps legible in the dim section of the ramp. Check the spill in `unlit` and `down`.
- Keep the quiet square of burgundy enamel above the open crossing. Four framed pipe banks meet it at right angles. The lights follow the corners into the straight runs. `CrossCeiling` owns this full span, so omit the straight keel and landing pieces underneath it. Keep the exit seal upright at the top of the grade.
- Preserve `win_side01` and the action behind the twelve panes. Set each divider from the glazing pitch. The shorter floor panels accumulate visible error if used as a spacing guide.
- Reuse the Watch drum on the live `end_explosion` instance. Only the tie-down belongs to the deck. Verify the closed drum, its death animation and the empty seat. Bind the damaged leaves to the original rig and preserve its effects. The illuminated surround is stationary.

Use [the ceiling views](reviews/crossing-ceiling.toml) to check the four approaches, the central panel and the curved returns. The Blender export checks eight diffuser ends against the straight track and both ends of each line in the four bays. Use the fixed `rs_canopy` enamel here. The shutter texture carries circular wear marks that repeat across a square cover.

To check the script, start facing the forward hatch at `43.82,65.71,-1.27,90` in the isolated transfer profile. Use the hatch. The review bypasses the opening, unlocks the earlier hatch and neutralizes the transfer station enemies. It leaves the crossing event active. Verify the fade, first skirmish, blast, uphill duel, crossfire, second blast and return of control. The two runs ended with the same camera and player state apart from render timing. A separate post-event free camera confirmed the empty seat. Normal campaign progression remains unverified.

The four recipes passed 50 clearance checks. A deliberate triangle count mismatch on `object230` retained the original crossing. In a live toggle test at the east bend, the camera remained fixed and the nearby detail count went from 37 to zero and back to 37. Those two tests preceded the final window dividers.

For a short walking sample, start at `43.85,69.14,-1.27,90`, idle 1.6 s, walk forward and backward for 3 s each twice, then idle 3.6 s. One run per mode on an RTX 4070 Ti SUPER, 1920 × 1080, enhanced lighting, TAA and full SSR. The 602-frame samples exclude loading and start at slightly different positions. They measure the approach with live switching disabled. The cutscene recordings use a fixed timestep and cannot establish performance during combat.

| Mode | p95 / p99 ms | Hitches | Opaque ms | Mean draws | Process / sampled GPU MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| OFF | 17.88 / 19.83 | 0 | 1.31 | 132 | 1573 / 811 |
| ON | 17.40 / 17.74 | 0 | 2.38 | 243 | 4278 / 1713 |

### Upper ramp and bridge approach

The duel in `06a` takes place between the ramp hatch, the uninterrupted light belt opposite the side passage and the damaged transverse door. The bridge seal is visible down the long axis. The game controls combat, smoke and the blast. The marks on the curved wall are static and visible before the explosion.

Rebuild with `--room 06a` and fresh Passage, Liner, Crossing, Doorway and Command exports. The three-way junction uses the crossing's swept corners on the west and an uninterrupted gallery on the east. Keep the sliding doors on their original instances. The transverse assembly owns the damaged hatch lighting. Its apron occupies the break in the south drain of `DuelSpur`. Check the illuminated rib faces on both sides of that opening from a low angle.

Use the [33-view duel plan](reviews/duel.toml) with `--settle 210` for matched stills. Check the ceiling strip in `bend_high` and `bend_reverse`, then follow both edges along the pipes in `bend_plan` and `bend_opposite`. Keep cameras 10–13 and 41, the reinforcement route, the blast origin and all three walking lanes clear. The [command review](reviews/command.toml) also covers the neighbouring rooms.

For the scripted review use an isolated transfer profile with the ramp hatch unlocked. Preserve its OnOpen script. This profile skips the opening, unlocks earlier doors and neutralizes transfer station enemies. Start at `29.18,104.63,-0.07,90`, idle 1.8 s and use the door for 0.32 s. Check the duel from the side, the explosion, arrival of reinforcements and the return to third person. The bridge hatch remains subject to the stock progression check. Normal campaign progression through both doors still needs testing.

In the paired replay the final camera and player state matched. The game paused after the duel. For a separate threshold test, clear only the ramp door's OnOpen field in a second scratch copy. Open the door and walk forward and back for 4.1 s each with a 1.8 s stop. Both runs crossed the threshold twice and returned to y = 104.64 m. The separate stationary switch check at `29.17,109.81,0,90` kept the same camera through idle and both switches. Nearby groups went from 68 to zero to 68.

For the performance walk, start at `29.18,108.52,0,90`, idle 1.6 s, alternate forward and backward for 3 s each twice, then idle 3.6 s. One independent 602-frame sample per mode, 1920 × 1080, RTX 4070 Ti SUPER, enhanced lighting, TAA, full SSR and live switching disabled. The samples exclude initial loading and differ slightly in position. OFF overlapped a pack build. Timing differences at the frame cap do not imply a speedup. The increased draws and memory warrant another look on smaller cards.

| Mode | p95 / p99 ms | Hitches | Opaque ms | Mean draws | Process / sampled GPU MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| OFF | 18.29 / 20.46 | 0 | 1.80 | 167 | 1747 / 821 |
| ON | 17.41 / 17.97 | 0 | 2.75 | 394 | 4310 / 1715 |

#### Duel effects with only KOTOR installed

Check the duel with the Jedi Academy files absent. The shared play renderer supplies missing colour profiles and a fading trail in `crates/game/src/blade_textures.rs`. The optional second trail pass stays off unless supplied. A missing `saberblur#2` alone is expected in this setup. Check both room modes for a narrow white centre, coloured falloff and no solid rectangles during swings. The light reflected on the floor can have the correct colour even when the visible effect is broken. Compare the default tube renderer with `KJK_SABER_BLADE=sprites` when changing the profiles.

### Relay banks and bridge partitions

Use `--plan tools/remaster/reviews/fittings.toml` to compare the relay banks, the aft chart station and the two corners of the forward glazing. Look down each wall from both directions. A rib can hide a meter even when every walking route is clear.

In `08a`, fit the controls between the frame shoes after reserving the thermal shutters and lateral hatch. The backing and light strip follow the hull pitch. Only the toe rail stretches to fill a bay. Check the full face of the meter in `slot` and all three breaker modules on each side of the dispatch plot in `west`. Keep the small returns beside the hatch empty.

In `07a`, the illuminated divider continues the offset chart island back to the hatch wall. The original deck routes pass around the island on either side. Check both approaches and the loose pack at the foot of the wall. The louvres at the two forward corners direct air up the glass. Check that both banks clear the angled sill, pilot lamps and trim wheels.

### Command bridge

The current `07a` recipe covers the glazing, bulkhead faces, ceiling, supports,
deck, grilles, command well surround, watch seating and control banks.
Start with an independent stock launch and `reviews/bridge.toml`. Follow
`entry`, `rear`, `through`, `helm`, `glass`, then `reverse`. The amber charts
lead into a long watch floor. Keep the clear sightline through the single
transverse frame to the bow and the original console height along both sides.
Keep the original desk carcasses, lamp faces, live amber imagery and charts.
The physical controls on the sloping faces are static.

Use `watch_faces` in `bridge_aperture.py` to register the fourteen clear
covers and their frames with object100. The wing task lamps meet the
screens at 0.927 m. Keep their common edge open. Compare `wing_glass`
with `pilot_orbit` and `pilot_crest` to check the different housings.
Check `flight_plan` against `switch_eye` for mirrored indicator strips.
Follow the dark compression bed through `wing_clamp`, `bank_clamp`,
`bow_clamp` and `seal_skim` without changing the luminous glass outline.

Generate `Bridge.blend` with `blender_bridge.py` in a clean library. Keep
the six fixed assemblies and the six `bridge_*.npz` hatch parts together.
Both the approach (`06a`) and bridge (`07a`) need the moving parts. Rebuild
the rooms together and check `reviews/bridge-hatches.toml` from both sides.
The approach owns the landing door and the bridge owns the exit. Keep the
opposite local Y signs so the pale faces look into the same gallery.
Generate `BridgeRoof.blend` and the four overhead collections
with `blender_bridge_roof.py` in the same library. Generate `BridgeDeck.blend`
and the four deck collections there with `blender_bridge_deck.py`. Add
`BridgeWatch.blend` and its seven exports with `blender_bridge_watch.py`.
Generate `BridgeFittings.blend` and its five exports with
`blender_bridge_fittings.py` in that library. Use the same destination
argument as for the watch furniture. Regenerate `BridgeJamb` with the
fittings when checking the lower track.
Run `bridge.py SURVEY 07a.toml` alongside those exports and check with
`rooms.py check 07a.toml`. Replace `object174` for the window reveals,
`object158` and `mesh43` for the deck, and `object152` for the inserts. Keep
`object77` intact because it carries overhead faces and parents the live
glass. The glass edge in `orbit.py` and the metal surround share the
shoulder measurements in `bridge_aperture.py`. Rebuild the three window
pressings, both frame cheeks, `BridgeLinings` and the `orb_helm` map together
when changing an opening. Keep the passage kit for the moving `end_door15` fixture.

Use `section_curves.fair_profile` for a rolled surface. Survey the long
straights, tangent directions and extreme points first. The original
polygon corners guide the bend. The default sampling limits the nominal
curve's chord error to 0.35 mm and tangent change to 3 degrees per step
before optimisation. Use normal offsets from those same samples for each
skin. Use `fitted_profile` to anchor a run at both ends and `height_band`
to cut it at measured joints. Keep actual folded seams sharp. Check the
streamed silhouette and the lighting along it again at each viewing distance.

Only cut `object84` when replacing the eight upper chart desk supports.
Their sockets are part of `object164`. The wing and bow worktops change
angle at the transverse frame. Fit their lower skins to the edge of each
station and the footwell behind it. Check `island_foot`, `wing_lip` and
`wing_to_bow` for daylight through the underside. The amber chart spans
must stay clear between the deck and ceiling slots. A 55 mm lateral
shift of GalleryReturns should fail a chart clearance. Check both hatch
recesses because their pipe bays and inboard returns differ in width.

Build `GalleryCheek` and `BridgeLinings` together. Use the lamp positions
of object105 and the two distinct outlines of object162. The chart
entrance has a wider opening than the next arch. Check `gallery_lamp`,
`gallery_lamp_r` and `gallery_foot` from both aisles. Behind each chart,
follow the stepped wall faces of object163 into the channels of object532.
Check both `chart_recess` views for old paint showing on the curved lip.
Keep the raised sector at the landing end and the three burgundy covers
at the other. The forward trough already has pipes in cylinder07. Only
the painted wing trough on object176 needs replacements.

Check `wing_end`, `wing_return` and `bank_end` for exposed wall strips
at the desks. Follow the flight console wrist edge around the end tray.
Use `bank_corner`, `bank_corner_port`, `bow_shelf` and `bow_crown` to
check the tapered jamb from the operator side. A 160 mm X shift of
`BridgeLinings` in a disposable job should fail the bow clearance.

Rebuild the adjoining ramp (`upper_deck.py`, 06a) alongside 07a. The ramp
owns `end_door08`, whose bridge face uses the same pale enamel as the bridge
exit. The two models face opposite ways. Check the reverse faces from both
passages. Seat the fixed `BridgeJamb` lamps inside the reveals and keep the
leaf tracks clear through the full travel. Measure the retained instrument
faces again if the desk or chart layout changes. Their average light is
baked into the receiving surfaces while the original displays keep playing.

Compare the window section of the plan. Look along the jambs from both
wings, at the lamp recess on each side and across the bow from pilot height.
The glass should fade softly near the seal. Check the long straight runs,
smooth jambs, narrow metal strips and fine cracks. Watch for a second bright
rim, a straight strip across the sill or any clipping into the amber displays.
Moving ships, display frames and the planet can differ between launches.

Use the ceiling section to inspect the transverse frame from both directions.
From `lamp_row` and `rear`, count two groups of three live light faces. Check
`beam_port` and `beam_starboard` for the returns under the red beam. At
`fore_joint` the second pole meets the centre rib below the ceiling skin.
Use the visible contact heights in `bridge_roof.py`. The pole continues
inside the rib to the roof. At `tray` and `bows` keep both amber displays visible
between the pale rails. The crown slopes down 275 mm over 9.56 m, while the
glass stays level. The seven knees on each side get progressively shorter.
Check the last pair at `vent_end`. Keep the two slots in each housing running
fore and aft and the transverse beam the dominant burgundy surface.

Check `chart_canopy` and `starboard_canopy` from below, then `chart_skim`
along the chart rail. Keep the casing heights of objects 171 and 687.
The inner rows have different widths and offsets. Only the outer three
rows mirror across X = 0.2436 m. Keep the channels between them open.
In a disposable copy of the recipe, lowering `CommandGallery` by 40 mm
should trip a gallery clearance. Inspect the access lids in `chart_louvre`
for competing painted seams.

Use `wing_shell`, `flight_shell`, `opposite_shell` and `bow_shell` to
check the equipment from behind. The wing vents end before the luminous
sill. The eight longer receivers have service lids on the rising desk
behind them. Keep their side caps close to object553. Compare `bow_over`
and `pilot_edge` to check the top and front edges against the live glass.

Follow `aftdeck`, `middeck`, `landing`, `welldeck` and `bowdeck` to check
the asymmetric chart lanes, the angled gap by the transverse station,
the split grille and the seven pads on the approach to the forward glass.
The metal and rubber use the same outlines for bake sampling. Check the
exposed metal between pads from `pads` and `return_walk` for dark smears.
Keep the mixed grille and light mesh `object172` in place.

Inspect the mitres and the narrow retaining strip from both `well_port`
and `well_starboard`. A trial set of steps hid the controls. Keep the
lower screens, shoulder pockets and boot space clear. Inspect
`ladder_side`, `lower_aft` and `lower_fore` after any
change to this station. Preserve the opening and the original walkmesh.

Build the two lower stations in `WatchHelm` in `blender_bridge_watch.py`.
Leave the amber banks in `object100` visible, including the blank tubes.
Follow the aft slope of 139.6 mm over 300.8 mm. Look for the two pairs of
orange index marks and the three central slots at `aft_keys` and check
the leading edge over the operator's knees at `aft_below`. Use
`fore_port`, `fore_starboard` and `toe_plates` to check the return of
the cream boards into the corners. The keys closest to the forward seat
need less projection. Verify the thickness of the folded edges and the
light across the enamel at both seat heights.

Follow the opening in `object03` down to the ledge at z = −0.245 m.
Check the wider shoulder pockets separately below the ledge, stopping
at the step at y = 11.302 m. Keep the boot space clear of the
kick plates. A 25 mm shift of `WatchHelm` towards positive X must fail
the well clearance check.

The watch seats use the original centres and headings. The well chairs have
shorter pedestals. Only replace the isolated chair groups in `bridge.py`,
including the separate first wing chair. The seat skins in `object11`
share the roof and jambs. Keep them enclosed by the new cushions. The thin
sloping displays below the cushions belong to `object100`. Check the mount
under the leading edge before changing the seat height or lean.

Use the watch section of the plan to compare the chair from front and side,
then sit at both chart stations, both wings and the pilots. Keep the pale
control plates flush at the edges of the maroon desk, with the original
three-lamp strips clear. Check `pilot_edge` and `wing_lamp` at grazing
angles. The two observers in the well need clear views beneath the lip.
An upward shift of 90 mm on `WatchFlight` must fail a sightline check.

Build the upper controls in `WatchGallery`, `WatchWings` and `WatchFlight`.
Inspect `chart_face`, `transfer_keys`, `wing_hand`, `watch_eye` and
`bow_levers` with the remaster off first. Follow the black registers,
pale switch banks and ochre marks on each face of `object87`. Mind the
reversed pilot controls and the different banks at opposite windows.
Keep the animated images and status lamps on the original glass.
Check the new housing height along `course_skim`, `wing_rail` and
`bow_lip`. Compare both monitor shoulders at `receiver` and `receiver_r`.

On the central island, read each bank from its own seat. Only the port
panel nearest the hatch uses `chart_board`. The other three share
`chart_course` with the aft face of the return. Check `command_port_high`
and `command_star_high` for the stagger, then both `command_return` views
for the orientation of the short bank. Keep the elbow of the desk clear.

The four chart light trays replace the eight triangles of `object397`.
Measure the two ends of each opening independently. Use `desk_lamps`
for the glass, the light samples and the stepped clearances. Check the
first and last lens on each side along both rails. An 18 mm lift of
`WatchGallery` must fail a `chart_tray` clearance. Deleting a single
lens must fail export even when the empty channel passes clearance.

Use `reserve` for each separate control group on an insert. This checks
the footprint and 2 mm of separation before applying the desk rake and
mirror. Include the carrier and travel, with one reservation for nested
parts. Check the final castings and joins separately. The common pilot
insert sits between x = 0.031 and 0.456 m. Keep its palm rail behind
y = 16.276 m. Moving `WatchFlight` 25 mm towards the aisle must fail
the fore clearance check.

Judge the result from `entry`, `through` and the opposite aisle as well
as the inspection cameras. Compare the mass, light falloff and material
separation of the whole assembly against the opening quarters. Record
what still looks flat at walking distance before choosing the next pass.

#### Archived bridge passes

The notes and measurements below, up to “Articulated fixtures”, describe
superseded builds. Their extra fittings and cuts are inactive in this recipe.

For the window returns and chart desk, use `--plan tools/remaster/reviews/cockpit.toml`. Inspect the full grille from above and along each bank, including the service hatch below the shelf. The sloping desk and handrail stop at `RETURN_START`. The return follows the side desk angle and meets the forward plinth. Protect the open space above both grilles when changing the slope or window trim.

The four chart chairs retain their original positions to keep the live seat indicators attached. Each keys-and-display assembly shares the chair's centreline. Inspect all four seated views for a clear keyboard, readable local display and a sightline over the hood to the shared projection. The small course and load displays use static instrument artwork.

Run the `07a` recipe with both the bridge and passage libraries. The new fittings in `blender_flight.py` share the deck, seat and instrument library in `blender_bridge.py`. The ramp owns `end_door08`. The bridge owns the moving leaves of `end_door15` and the inboard light rings at both thresholds.

The crew quarters set the construction standard. Carry their deep painted ribs, pale removable liners, metal lips and recessed lighting across the ship. At eye height the forward glass should draw the player through the watch stations. A suspended monitor on the two posts crowded that view in the first bridge review. The course trace now sits on the port side of a low console between the posts. It is static artwork. The original amber displays, chart projections, exterior ships, rotating planet and transparent glass keep their original behaviour.

The original has one broad transverse frame between the wing stations and the helm. Its pale curved legs land behind the two sloped aisle lights. Keep the view ahead of this frame open to the forward glass. The window assemblies use open stepped rebates with a soft rubber return behind the metal lip. Follow the hull angle between banks. The wing has almost no space behind its instruments. Leave the deeper bank's cable trough off that variant. Keep the two pilot ledges separate so the route between the chairs stays open.

The bridge belongs to a Republic crew working a watch under attack. The game supplies the battle outside and casualties on the deck. The earlier hanging service cover, loose cables and red pulse invented a second point of damage. Keep the overhead intact here. Show the watch through the worn working positions, grouped instruments and the circuit from the chart station through the two signal risers to the helm.

Use `reviews/bridge.toml` for the 54 paired views. Inspect the seated line of sight at both wing keyboards, along the glazed edge of the forward stations, below the raised helm display and back toward the two hatch seals. Match camera transforms between modes. Motion outside the windows varies between launches. The three bright slats on each wing are lights. Seat the wheel and faders on opposing sides. Keep the lamps clear from both seated and standing heights.

The first bridge build checked 66 placements, 25 stationary cuts and ten clearance volumes. It streamed 77 groups with 508,006 base triangles and 996,656 at full detail. Deliberately changing the expected triangle count of `object158` in a scratch pack dropped the command deck from 635 to 558 groups. The unmodified bridge switched from 51 nearby groups to zero and back to 51 with identical camera transforms at `34.38,149.16,0,90`.

For the threshold test, unlock the ramp exit in an isolated copy. Enemies in view can cause a combat pause. In a separate walking profile make the nearby soldiers neutral. Start at `29.185,134.24,0,90`, idle 1.8 s, use for 0.32 s, wait 1.4 s, walk forward 4.1 s, wait 1.5 s and walk back 4.1 s. Both modes reached y = 141.68 m and returned to y = 134.24 m. Campaign progression through the escape hatch still needs a normal playthrough.

For the bridge performance walk, request `34.38,147.3,0,90`. The game placed the player at x = 33.38 m and y = 148.30 m. Repeat the ramp walk timings with the neutral profile. These are independent 602-frame samples on an RTX 4070 Ti SUPER at 1920 × 1080 with enhanced lighting, TAA and full SSR. They exclude initial loading and live switching. Frame times are near the cap. Allow for the higher memory usage when testing smaller cards.

| Mode | p95 / p99 ms | Hitches | Opaque ms | Mean draws | Process / sampled GPU MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| OFF | 17.33 / 17.70 | 0 | 1.25 | 83 | 1595 / 813 |
| ON | 17.35 / 17.80 | 0 | 2.26 | 142 | 4390 / 1713 |

#### Revised bridge with pressure arches

The revised job checked 74 placements, the same 25 cuts and ten clearance volumes. There are 91 streamed groups with 605,010 base triangles and 1,202,882 at full detail. Only the bridge bundle changed. The mismatch test left 558 of 649 groups. Both hatch crossings returned to y = 134.24 m. The stationary switch held the camera steady with 62 nearby groups, then zero, then 62. The first entrance capture had three pending reads. A recapture after 250 frames passed the streaming check.

The same walk and hardware gave these results against the OFF sample above. One 98.86 ms frame occurred in the first run. Its cause is unknown. The second run did not reproduce it. Keep testing memory and streaming on smaller GPUs.

| Mode | p95 / p99 ms | Hitches | Opaque ms | Mean draws | Process / sampled GPU MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| ON | 17.38 / 18.39 | 1 | 2.12 | 153 | 4432 / 1653 |
| ON repeat | 17.40 / 18.05 | 0 | 2.25 | 153 | 4238 / 1697 |

#### Bridge interior rebuild

Build the enclosing surfaces first. In `blender_bridge_shell.py` the aft bays connect both hatch seals to the chart stations. The five rolled openings share one section. The wing glass is set 68 mm farther out from the desk datum and omits the bottom rail to clear the original amber screens. Inspect those screens seated and standing. Sight across the tops of the apertures to catch any canopy ribs that protrude into space.

The chart desks and recessed helm are independent assemblies. The transverse desk closes part of the starboard lane. Check the turn on its inboard side and the crossing beyond it as well as the straight run to the foredeck. Keep the step down into the well, the opening between the pilot seats and the two crew positions clear. The opaque surfaces carry the detail all the way down to the deck, including the sides that are only seen from the lower camera.

The rebuild checked 79 placements, 60 static mesh cuts and 12 clearance volumes. The 101 streamed groups contain 763,390 base triangles and 1,574,838 at full detail. The other 16 room hashes stayed unchanged. The `object158` mismatch test removed all 101 bridge groups and retained the other 558. All 38 pairs used matching camera commands and the ON captures had zero failed or pending reads.

In the isolated play profile the stationary switch kept the same camera transform at 77 nearby groups, zero and 77 again. With the ramp hatch unlocked, both walks went from y = 134.24 m to 141.68 m and back. Verify the campaign door conditions separately. The same 602-frame walk benchmark on the 4070 Ti SUPER gave the following results. Sampled GPU usage includes shared resources.

| Mode | p95 / p99 ms | Hitches | Opaque ms | Mean draws | Process / sampled GPU MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| OFF | 17.33 / 17.70 | 0 | 1.25 | 83 | 1595 / 813 |
| ON | 17.50 / 17.94 | 0 | 1.36 | 127 | 4334 / 1759 |

#### Main frame and overhead

In `blender_bridge.py`, the forward and aft girders stop at the same frame. The wider wing stations get four bays and the narrowing forward stations get six. The centre lamps sit above the well. In `blender_watch_bay.py`, the red girder receives both pairs of spars. Its lower shoe picks up the risers. The ivory castings in `blender_flight.py` carry this frame down to the deck behind the sloped filter housings. Check the curve from both sides in the through, mast and reverse views. Keep the original bridge silhouette legible at thumbnail size.

The canopy ends return into each window reveal. Keep their full span separate from the length of the illuminated working area. The underdesk lights are shielded so the observer sees the footing. The oxblood inserts are interpreted as pressed anti-slip rubber with smoother raised pads. Use `rs_matting` for this surface. Preserve the exposed metal at the helm rim, cross grilles and marked lanes.

This version checked 76 placements, 60 cuts and 12 clearance volumes. It streams 92 groups with 748,038 base triangles and 1,591,620 at full detail. The mismatch test retained 558 of 650 groups. Only 07a changed in the preview pack. The 38 paired cameras matched with zero pending or failed reads at capture. The stationary switch held the camera at 67, zero and 67 nearby groups. Both isolated hatch walks reached y = 141.68 m and returned to 134.24 m. Campaign progression remains unverified.

On the same 602-frame walk, p95 and p99 were 17.35 and 17.96 ms with zero hitches. Mean draws were 127 and opaque time was 2.98 ms. Process and sampled GPU memory were 4,215 and 1,697 MiB. The opaque time was higher than the earlier sample despite a similar frame time at the cap. Check the cost on slower hardware before drawing conclusions about scalability.

#### Fitting the lights and shading the crew

Use `blender_diffuser.fit_lens` on each individual light before beveling. Pass local length and width axes. An emitter with metre-based UVs repeats its dark sockets across adjacent surfaces. The arch follows the same five points as the casting. Both sizes of sloping light use `ramp_light` with a continuous extruded seat. Inspect legside, foot and nose at grazing angles.

The optional job field `bounce` lists room-local XYZ, radius in metres and RGB light levels per source. The pack accepts up to 64 per room. The engine adds their directional return to the six sides of each moving model's light probe when the model or lighting changes. Use short ranges as these approximate diffuse return without a visibility ray. Check both sides of a door. Keep lights inside the space that returns the light and avoid spill through adjoining walls. OFF disables the added return. Use an independent stock launch for comparisons as the live switch retains the area's base probe bake.

Set material gain and blur in the optional `[reflections]` table. Keep the probe bounds over the jamb throughout the door sweep. The earlier volume ended about 67 cm before the closed leaf. This lost the broad indirect reflection on that surface. The ramp owns the entry door and the bridge owns the exit.

The 54 camera pairs matched. The live switch restored the original ON light readings at both doors and the helm after switching OFF. The camera stayed fixed with 66, zero and 66 nearby groups. The isolated hatch walks reached y = 141.68 m and returned to 134.24 m. The negative pack dropped all 92 bridge groups and kept the other 558. The other 16 room hashes stayed unchanged. Campaign progression remains unverified.

Independent 602-frame walks on the RTX 4070 Ti SUPER at 1920 × 1080 with enhanced lighting, TAA and full SSR gave the following capped results.

| Mode | p95 / p99 ms | Hitches | Opaque ms | Mean draws | Process / sampled GPU MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| OFF | 17.32 / 17.82 | 0 | 1.08 | 83 | 1547 / 813 |
| ON | 17.37 / 18.15 | 0 | 2.64 | 127 | 4090 / 1761 |

### Articulated fixtures

The cabin owns the first hatch. The corridor owns the one at the junction. The junction owns the forward hatch `end_door05`. All three use `blender_props.hatch` and the same six node bindings in `fixtures.py`. The stationary ring, track pocket, returns and sill go into the room bake. Each `[[fixtures]]` entry identifies a model, template and room-local anchor. Keep the meshes in model rest space. KJK supplies the bearing, pivot and animation. The anchor can be outside the static cut box at a shared doorway.

Use `runs.tracks` once per door. Place the pocket at the surveyed door pivot. Measure each return from that pivot to the back of its light ring along the door normal, including the neighbour’s side at a room boundary. Leave 130 mm on either side of the pivot for the moving parts. Keep the inner arch and threshold size fixed while scaling the depth. Remove the original exposed trim only after checking both rooms. For `dor_lhr02` use the mirrored, damaged leaves in `blender_doorway.py` and preserve the original indicator and effects.

Run the review above with `--plan tools/remaster/reviews/fit.toml --settle 122` for 37 matched close views across both modules. Inspect the cabin corners, locker bases, hatch lips and thresholds at grazing angles. Use `reviews/spire-ceilings.toml` to check the clear overhead runs on both decks. Look for stray mounts, red spill and gaps around the crossing’s centre cap. The bridge rail lamps sit between the sockets defined by `CHART_DROPS`. Also open a working hatch and walk through in both modes. Static views cannot verify shutter travel.

Use `passage_bulkhead` for the recessed passage frames. The crossing has tread pads, the transfer rooms have a narrower burgundy field beside the lockers and `PodSeal` fits the lower ceiling and wider boarding aisle. All use `reveal_lights` with three central and two diagonal panes on each side. The cabin's `Collar` has a different radius and spacing. Keep the `rs_lens` glass facing across the opening, clear of the moving door. Export the passage and escape collections together when changing their shared profile. Run the [surround review](reviews/hatch-surrounds.toml) from both sides and check the three additional passage placements in `02a`, `06b` and `08a` before baking.

The `PressureHatch` binding projects the moving enamel onto a 5.7 × 3 m plane in the closed pose. The standard finish uses `rs_leaf` and `rs_wine`. Keep their registration in sync with the lock curve in `blender_props.py`. The cabin and bridge use their own finishes. Leave the warning reflection free to change through its 2.85 s cycle. Compare the corridor, reverse and cabin views before tuning either finish.

Regenerate the Passage library in a fresh directory for the two additional collections, `PassageHatch` and `PassageConductor`. When editing their child collections, keep the original node names. Only the casing and downleads of `plc_pwrcond` change. The game still controls both overlapping display meshes. Check the original blue lens at a grazing angle. The insulated elbows and amber witness lights are an interpretation of the original power fitting.

The corridor review used an isolated test view with the entry sequence and door scripts disabled and doors unlocked. After two seconds, use the hatch for 0.3 s, wait 1.5 s, walk forward for 1.6 s and back for 1.7 s. Both hatches cleared in both modes. Check the scripted unlock separately in normal play. The unmodified corridor save held position and camera through eight rapid switches with 51 matching simulation ticks. A separate pack with an incorrect cut count reverted the corridor to the original.

For the 1080p Vulkan third-person walk on an RTX 4070 Ti SUPER, start at `33.2,20.72,-1.267,180`, idle 1.6 s, then walk W, S, A, D for 1.6 s each, twice. Each sample covers 602 frames with live switching disabled. Startup timing changed the sampled positions. These are short paced runs with the ship pack, so they cannot isolate the cost of an individual fixture.

| Run | p95 / p99 ms | Hitches | Mean opaque pass ms | Process / sampled GPU MiB |
| --- | --- | --- | --- | --- |
| Original | 17.35 / 18.11 | 0 | 1.60 | 1641 / 815 |
| Remaster | 17.40 / 17.99 | 1 (79.83 ms) | 2.52 | 3967 / 1635 |
| Remaster repeat | 17.37 / 18.15 | 0 | 2.48 | 4137 / 1721 |
| Revised guide lights and hatch enamel | 17.34 / 18.07 | 0 | 2.41 | 4194 / 1721 |

With the revised lights, both walks through the unlocked hatches matched the original crossing and return positions to the nearest centimetre. The live switch test matched all 59 shared simulation ticks. The six additional shared images cost 8 MiB of texture mips on this route.

## Where to work

| Survey suffix | Library and recipe | Preserve and inspect |
| --- | --- | --- |
| 01a | Cabin toolchain | Opening animation, footlocker, window light, sightline through the hatch |
| 02a | Passage, passage.py | Ruptured liner, exposed services, steam and both thresholds |
| 03a | Passage + Junction, junction.py | Isolator board, collapsed beam, east shutter, two conductors and forward hatch |
| 04a | Passage + Watch, watch.py | Both aisles, animated cargo, load table and offset doors |
| 10, 05a, 09, 06b | Passage + Junction, approach.py | Opposed bends, crossing, sightline through the original portlights, 1.234 m rise |
| 06a | Passage + Liner + Crossing + Doorway + Command, upper_deck.py | Jedi duel, damaged hatch and sealed spur |
| 07a | Bridge, bridge.py | Aft bays, chart desks and projections, recessed helm, banked consoles, deck grilles, ribbed vault, five pressure windows, course repeater and escape hatch |
| 08b, 08c | Passage + Evacuation, upper_deck.py | Short galleries, centre webs and both faces of the hatch seals |
| 08a | Watch + Junction + Passage, upper_deck.py | Live signal between the selector trays, four amber shutters and paired side doors |
| 09a | Passage + Junction + Evacuation, escape.py | Both bends, lighting outage, occupied and empty air cradles, east turn and cargo hatch |
| 10a, 11a | Watch + Escape, escape.py | Cargo, starfield and glass. Inspect both banks of jump seats, the side aisles, conduit and door offsets |
| 12a | Passage + Escape, escape.py | Four shallow ramps, pod sleeves, original iris, terminal, signs and boarding scene |

### Crossing hatches

Review [both sides of each opening](reviews/approach-hatches.toml) with
04a, 10, 05a, 09, 06b and 06a loaded together. The transfer station owns
the moving hatch into the bend. The command passage owns the moving hatch
at the top of the ramp. The two failed doors belong to the crossing and
window gallery. Keep the track and the leaf in the owning room.

`PassageBulkhead` shares the cabin passage's curved jamb and five inward
lights per side. Place the wall upright and lay the pads separately on the
deck grade. `PassageTransferSeal` fits the narrower opening beside the
lockers and leaves the room's own header in place. The canister end has
only 325 mm to the shutter axis. Its 183 mm return leaves 12 mm before
the 130 mm shutter allowance. Scale along the passage only.

Use `shutter_slot` in both rooms' local coordinates to protect each leaf.
The Blender export checks glass radius, depth and projected area. Check
`jamb`, `iron`, `rail` and `lip` for exposed edges, then open the transfer
hatch in play to inspect the moving seam.

### Deck junctions

For the four approaches to the battle, rebuild Liner, Passage and Crossing
together. Use the [deck cameras](reviews/approach-deck.toml) to check the
four-way and both quarter turns. The Crossing library now owns `CrossDeck`
and `BendDeck`. Remove the previous Junction export from the library before
rebuilding. The centre stays level across both foot tracks. Keep the large
circles as shallow pressings and leave the original impact mesh in place.

Use `LinerTrack` on the straights and grade. Pair its drain slots with
`drain_strips` on the curves. Count pairs at the middle of each channel.
The inner and outer banks of a bend have different lengths. Reversing
the entrance of a complete turn preserves their spacing. Check `elbow`,
`inner`, `bend` and `foot` for gaps and crushed slots. The north and south
arms change stamping direction at narrow expansion joints. Check `plan`
for a continuous field of colour across the east and west room boundaries.

Use `Run.branch_deck` at level T-junctions. This fits the two straight
approaches and leaves the side arm to its room recipe. The landing carries
overhead services. The junction deck carries the load strip, drain and
lower wall on one ellipse. The elbow starts above the inspection strip.
Use the runner profile, bar dimensions and pitch from `blender_passage.py`
for both straight and curved drains. Check the perforations and wall seams
at both ends of each bend from overhead. Rebuild Junction and Command together for the damaged
return in 06a. Regenerate the room jobs when changing library versions.

Each `deck_paths` entry gives start XY, end XY and the finished tread Z
in room metres. An optional sixth number gives the end Z on a slope.
Before baking, the checker slices the walk plates 61 cm
either side of each centreline. It allows 2 mm of height tolerance and
35 mm for joints. Split checks around service covers and intentional
thresholds. The check detected the former interrupted tread in 03a, 05a,
06a and 09a. It cannot verify edge trim or reflected light. Inspect
`reviews/decks.toml` from both directions after packing adjacent rooms.

### Flush deck fasteners

At the crossing a 2 mm catch can bury a tread light sample. Its shadow
then spreads over the adjoining triangles. Before simplifying the deck,
`kit.filter_deck_light` replaces isolated low samples using connected
upward faces of the same plate. It leaves the metal catches, surface maps
and walls alone. Check the paired locks in `reviews/decks.toml` at walking
height and overhead. A broad dark patch around each pin indicates a bake
problem. Inspect authored damage separately.

### Port gallery inspection

Room 09 keeps the original curved glass. Its first pane starts in the bend.
Each 4.708 m bay has two pairs of panes separated by a wider pressure rib.
Keep the deck scale independent. Regenerate both the Passage and Crossing
libraries when changing the frames or the glazing bars.

The room job checks twelve clear openings and three lamp faces against
the assembled triangles before baking. The former liner failed at the
first pane and the continuous sill failed at the middle lamp. The last
pane allows for the hatch return. These checks cover obstructions inside
the measured volumes. Use the five port views in `reviews/crossing.toml`
to inspect the perimeter seals, exposed ends and reflections from both
directions. Repeat this check whenever the shared wall profile changes.

### Starboard passage

Use both module surveys with `ship.py --room 08a --room 08b --room 08c --room 09a` and the normal build options. Use `reviews/starboard.toml` for 24 matched views. The exterior of the pressure web follows the liner ellipse. Its tighter inside edge carries the lamps back to the shoe and transverse spar. Place one web across a **straight** run and omit the usual two half frames there. The reserve locker includes its own unlit wall bay. Leave a blank space in the frame sequence for it. The two empty cradles face the turn. Deck markers continue towards cargo and stop on the route to the damaged hatch.

Each intact moving door has one owner. The bridge already carries door 15. The short galleries carry 19 and 07, the relay carries 011 and 013, and the escape deck has its own 07 and 002. Anchors are local to the owner. Keep the two damaged 06 doors on their native models. Inspect both sides of the relay threshold with the door open. For an isolated walk test, bypass its scripted event only in the test profile. Avoid starting inside the Carth or explosion triggers when measuring camera stability. Check the actual story scenes separately.

The four rooms passed 43 clearance checks. A deliberate triangle mismatch on object94 left 08c original and the other rooms loaded. At the first starboard arch, switching off and back on took near detail groups from 40 to zero and back to 40 with the same camera coordinates. On the RTX 4070 Ti SUPER, one earlier 602-frame 1080p walking sample per mode measured 16.93 / 16.97 ms p95 frame time and 813 / 1,117 MiB sampled GPU memory (off / on). Neither sample logged a hitch. This measures the opening stretch with the scripted introduction disabled.

For the final inspection, use the 24 views in [starboard](reviews/starboard.toml). In the isolated escape profile walk the first bend from `51.16,120.14,0,0` and the long approach from `62.2,105.15,0,-90`. At `76.89,82.5,0,-90`, use the hatch and walk through to stores. Check for a continuous floor, clear opening and reachable side stations. These are separate gameplay checks. They leave the continuous story route for the campaign review.

### Escape deck fittings

Rebuild Passage, Watch and Escape before regenerating 10a, 11a and 12a.
Use [the paired fitting views](reviews/escape-fittings.toml) to inspect
the freight consoles, both ends of the pod gallery and the terminal
bases. In 10a, object71 and object1729 share the seven cases
and the old table support. Keep the aisle and space above the live
footlocker clear. Use `--at 75.76,72.89,0,180` and `--moves '2.5s;0.1s use;4s'`
for the isolated inventory check.

Use [the 31 matched views](reviews/refit.toml) to check these rooms
alongside the fallen crew on both decks. Compare original first, with
the same camera and lighting. Keep both halves of a floor lamp outside
the branch opening in 09a. In 10a, leave standing room between the
cargo and the controls. In 11a, preserve the two rows of five outward
facing jump seats on 0.935 m centres. Walk both aisles from
`78.38,60.15,0,-90` and `83.28,60.15,0,-90` with
`--moves '2.5s;3.5s w;2s'`. In 12a, follow both curved end liners down
to the deck and check the pod dialogue from `84.08,41.12,0,0`.

Inspect the original prone poses from deck height before fitting a
rib, shutter, desk foot or projector. Preserve the raised treads below
the casualties in 04a and 08a. Check the two soldiers on the 06b ramp
in both modes to distinguish existing contact with the slope from
intersections introduced by new fittings.

The cargo and pod terminals share a fitted cabinet. Both retain object55
and object56 for the central display. The cargo terminal uses the original
raised datum and takes the place of the decorative hatch control on the
adjacent wall. The port terminal sits beside two removable cooling grilles.
Keep the liner openings, cable duct and grilles registered when moving it.
Inspect at a low angle with the terminal casting its own shadow.

### Escape pod gallery

Rebuild Escape.blend and regenerate 12a together. `blender_lifeboats.py`
supplies the boarding hardware through `blender_escape.py`. The four ramps
start at X 1.629 m and descend 133 mm per metre. Set the cuffs 42 mm
toward the aft end from the ramp centres to follow the original tube axes.
Each handhold returns into the liner at both ends. Check the shoes at
deck height and look back up the slope at the console mounts.

Keep mesh08 and mesh10 on the entry stand. Their original panel needs
clearance above the bearing. Three replacement desks occupy the remaining
dividers. The five cyan lights mark the remaining pod, with a single amber
light above each empty tube. These are static cues for the scene. KOTOR
owns the actual escape interaction.

The four fitted sleeves replace the stationary low-poly shutters. Keep
the entry stand, ramp datum and interaction volume. The three vacant
sleeves seat their shutters 2.10 m behind the coupling. The occupied
shutter sits 0.38 m behind it. Compare the guide rails and stop rings from
each approach. Use the pod from `84.08,41.12,0,0` to check the dialogue.

Use [the nine paired views](reviews/lifeboats.toml) with the full bundle.
For an isolated walk, start at `--at 82.72,41.15,0,0` in end_m01ab.
Both modes reached the Escape Pod prompt and returned to the same aisle
position. The boarding sequence still needs a story save. One headless
process faulted in libnvidia-gpucomp after quit. The repeat completed.


### Stores, crew seating and orbit

Use [the orbit review](reviews/orbit.toml) for the 23 paired views of
both decks. Rebuild Escape after editing the shared Watch table because
`FreightTable` incorporates the weighing head, reader and load tray. The
weigh cells bear on the floor under each leaf. Keep the weighing controls
legible as scenery. In 11a the original seating sets the function of the
island. Keep the two rows facing out and leave the passage along each row
clear. Test the original cargo computer from `81.87,67.43,0,-43` and the
conduit from `78.32,53.42,0,180`.

`ship.py --bundle` runs `orbit.py` automatically. After a manual repack,
run it on the new bundle as in the example above. The optional `finishes`
map in each module of pack.json binds original material names to private
images by room. A partial build selects only its window rooms plus their
shared sky. The sky keeps the original scene hierarchy, planet movement,
close flybys and distant formations. Keep the two halves of the distant
fighter sheet aligned with the cutout and effects UVs.

The [Taris study](TARIS.md#taris-through-the-bridge-windows) records the
orbital palette, sightlines and matching animation times. The planet is
a single private RGB plate on the original animated sky. For a planet-only
revision, compare the two pack indices after baking. Only the digest of
`end_m01aa` → `textures` → `orb_taris.tga` should change.

Check the glass with [the 24 paired views](reviews/glazing.toml). The
35 panes comprise five bridge openings, six bunk ports, twelve raked
passage ports and twelve over the starboard workstations. Inspect the
hairline forks against both the stars and the planet. Leave a clear area
between the two main breaks at the helm. The inner branches taper out.
The fractures stay on the glass as the ships move behind it.

A plain finish name keeps the model's UVs. For upright openings the
optional object `{"texture":"orb_helm","panels":[1,5]}` assigns a column
and row grid to that material. Each connected panel uses one cell, in
mesh and first-vertex order, starting at the top left. Use an independent
pattern per opening. Leave the outer 1/64 of each cell for filtering.
UV seams with coincident vertices belong to the same panel. Check the
curve in particular, where the rake is deeper than the opening is wide.
A layout mismatch leaves the room's original finishes in place and
reports a warning.

Capture an independent original launch first. In live mode, look at
the forward pane from an angle and switch twice with F10. Only one set
of cracks should be visible at a time. Check the frame edges, moving
reflections and layer counts. Transparent surfaces can split into several
draws, and each piece must follow its owner.

## Fit and safety checks

Work in local metres. The Blender run points along +X with +Z up. Give `runs.Run` the deck centre, heading in degrees, length and optional rise or signed bend radius. A positive radius turns left. The transform shortens the inside wall and lengthens the outside. Give the outer wall more panels. Only long longitudinal edges need extra samples. The 0.032 radian chord limit kept the tested bend within about 1.4 mm of its intended radius and reduced the full-detail count from 1,397,674 to 1,087,684. Grade keeps the door jambs vertical. `alignment.py` transforms normals with the local inverse transpose before yaw.

Survey each new model. `room_job.Job` checks the module, unique stationary nodes and full cut bounds. Keep light effects, window glass, animated elements and interaction targets out of the cut list. Write named low/high boxes under `[clearance]` for walking lanes, swept door areas, cargo and other protected spaces. Test slopes in short steps. Run the job before baking.

```sh
python3 -B tools/remaster/rooms.py check target/ship/library/04a.toml
```

The triangle/box test catches faces spanning a lane even if every vertex lies outside it. An early arch had just such a face. Connect corresponding profile stations explicitly and check the foot of each frame in both directions. Volumes only guard the chosen spaces against replacement triangles. Inspect other contacts, view-dependent occlusion, native effects, actors and the off state in the engine. Exercise the actual gameplay route too.

## Pack and runtime

- With `--bundle`, the viewer reads the versioned `pack.json` index at the root of `KJK_ROOM_ART`. Each module lists its room digests and maps resource names to BLAKE3 keys under `textures/`. The renderer mounts only that module's verified images and TXIs, sharing identical payloads. Existing TPC, TGA or TXI bindings take precedence. A collision, invalid index or damaged texture keeps the area original. A bad room header or digest keeps that room original. Check `facts.room_art_warnings` and the log for reasons. Hashes detect corruption. Use only trusted local builds.
- For legacy jobs, `rooms.py pack` writes JSON by default. `ship.py` defaults to compact rooms. Both loose modes require the generated override in an isolated view and `KJK_ROOM_ART` pointing to the rooms directory. The packer links identical TPCs inside its output when possible. Treat all packed output as immutable.
- Optional compression wraps each KJR1 or KJD1 file in KJZ1 followed by a little-endian u32 uncompressed length and an LZ4 block. The loader bounds the decoded size by 256 MiB per room and the existing triangle budget per detail group. It then applies the original format and digest validation. Texture bindings, digests and filenames are unchanged. Files stay raw if compression would increase their size.
- A .kjroom starts with KJR1 and a 32-byte BLAKE3 digest of the remaining bytes. These contain a little-endian u32 JSON length, the original JSON metadata with empty static arrays, and one block per surface. Each block has two u32 counts (vertices, indices), then contiguous f32 position, normal, UV and optional lightmap UV arrays followed by u32 indices. Rigged furniture stays in the header. The reader checks byte lengths and digest, then uses the regular section validator before any cut. Keep only one representation per room. An adjacent JSON file takes precedence.
- Fine detail stays in the same hashed files in both packs. Long runs in 03a, 06a, 07a and 09a use `stream.py --span 11` to keep dense groups local. This is a splitting target. Small groups and surfaces that cannot be usefully simplified can still span a longer distance.

## Bridge and clearance review

The earlier instrument pass had 593 command deck groups and 286 escape deck groups in a 773.3 MiB pack. It included 12 open display surrounds and six banks of controls. Retain the original screen surfaces, keyed lights, transparent window layer and exterior. Measure the pitch of the keyboard separately from the rake of the display above it. A housing fitted to a seat pivot can intersect its panel.

Follow the lip of the helm aperture. The cockpit widens below deck. A rectangular opening based on its widest point used to expose space from above. The current job has separate clearance checks above and below that lip. Inspect the shape looking down and in reverse, including the clipped corners at the rear. Also inspect the illuminated strips along the seat fronts. Keep the native strip clear of the raised sill with a continuous backing behind it.

The review plan includes seven close and overhead views for these checks in addition to the original 57. In future rooms, include a low-angle test of illuminated surfaces that survive after their supporting geometry is replaced.

The command and escape decks share support frames. Fit the feet to a narrowing in the original aisle and leave both walking lanes open. The four rooms using these frames have 46 named clearance volumes between them. The test near the cargo terminal came from a real save where a character stood inside a frame. For each new interaction, load the save, wait for gameplay and issue `dump terminal` in the capture commands. Pass the resulting file to the room checker.

```sh
python3 -B tools/remaster/rooms.py check target/ship/library/10a.toml --pose "$play_run/terminal.json"
```

To see the fit, add `--map target/ship/terminal.html` with a fresh filename. Open the local page and select a protected space. Move the height slider to inspect the shoulder line, low trim and overhead supports. White lines show horizontal sections through the fitted replacement triangles. Teal marks protected volumes at that height. Pointer coordinates include the room offset for comparison with captures.

The checker tests whole triangles against the full boxes. On a collision it still fails the command and marks the first offending face and volume in red. Fix that contact, then repeat with a fresh path. The diagram rounds section endpoints to millimetres and omits faces parallel to the slice. It cannot show the original scene, animated doors or unmeasured parts of a route. Keep the plots in local scratch space.

Repeat `--pose` for more positions. Each sample protects a 0.56 m square from 8 cm above the soles to 1.90 m above them. The checker rejects samples from another module or outside the room bounds. The terminal sample fails on the old frame and passes on the new one. These samples cannot check the path between saves or a second actor.

A longer scripted pass reached all 64 goals through the pod gallery and into Taris with the revised bundle. It used `--skill security=2 --god --mighty` in an isolated profile to exercise the route. It still reported the single missing script seen in the original run. Check ordinary play and the boarding sequence separately.

## Local validation before the bridge instrument pass

The command module and escape deck were reviewed at 30 and 27 matched 1600 × 900 angles respectively with enhanced lighting, TAA, PBR and full SSR. The original launch had no room detail. The preview registered 585 groups in the command module and 286 in the escape deck with zero failed detail loads. A saved game at the open cabin hatch switched off, on, off and on at 0, 2, 4 and 6 seconds without a level reload.

The combined preview passed 25/25 opening and return goals and 55/55 full Endar Spire goals. An extended route in an isolated profile reached all 62 goals with the bundle, including seven additional save points. Both original and preview runs reported one missing script. Simulation checks cannot detect a purely visual obstruction. Review the pod threshold from both ends, from the terminal, and in the boarding cut before release.

### Full ship build and first load

The clean Blender build produced 17 rooms and 871 streamed groups. The two modules together bind 2,165 image and TXI names to 369 unique files. The pack measured 1,438.5 MiB before geometry compression and 768.9 MiB after it. Textures accounted for 220.0 MiB in both. Decoding all 888 geometry files reproduced every original byte.

Rebuilding after signed-zero normalization changed mesh digests. Across all 57 matched cameras the average absolute channel differences between the two preview builds were 1.57/255 on the command deck and 1.16/255 on starboard. Repeated original launches measured 1.56 and 1.41 respectively. Effects and temporal filtering vary between launches.

The viewer now checks the fitted-light grid cache when it discovers ray support after loading the scene. The initial light fitting and direct-scale sampling can process separate rooms in parallel. Retain the original order of sums inside each room and the final area sum. A changed reduction order can alter the exposure on a large deck.

In separate empty stores, single 1280 × 720 viewer launches on the same 16-thread machine gave the following scene-spawn times (images, meshes and materials, including initial light fitting). Keep the pack fixed when measuring. Use a fresh `KJK_STORE` for each cold run and compare the resulting fitted-light cache payloads.

| Module | Serial | Parallel | Cache output |
| --- | ---: | ---: | --- |
| Command | 22.48 s | 6.29 s | Byte-identical |
| Escape | 7.38 s | 3.25 s | Byte-identical |

An earlier 1600 × 900 launch with the same command-deck pack measured 22.43 s cold and 2.28 s with a populated cache. These figures cover a single viewer phase. Measure gameplay transitions separately.

### Checked walking runs

Use the release launcher in isolated profiles with a fresh process per sample. The cabin needs the [opening review fixture](REVIEW.md) with area entry bypassed. Starboard uses the standard area with no override. Keep live switching disabled. A conversation can take over even in a test fixture. Verify the screenshots alongside the measurements.

```sh
# Run this once with the art variables unset and once with the bundle.
unset KJK_ROOM_ART_LIVE KJK_ROOM_ART_CUES KJK_ROOM_SURVEY
export KJK_GPU_TIMES=1 KJK_LIGHTING=enhanced KJK_AA=taa KJK_SSR=full KJK_PBR=1
moves='1.6s;1.6s w walk;1.6s s walk;1.6s a walk;1.6s d walk;1.6s w walk;1.6s s walk;1.6s a walk;1.6s d walk;3s'
measure='dump warm;wait 600f;dump measure;wait 70f;dump finish;screenshot end;quit'
target/release/kjk play --stage end_m01aa --at 15.5,21.1,-1.27,180 --camera third \
    --headless --size 1920x1080 --moves "$moves" --cmds "wait world;dump start;wait 153f;$measure"

# In the standard view, advance the opening radio lines before the walk.
intro='0.6s;'
for i in $(seq 1 14); do intro="${intro}0.1s skip;0.2s;"; done
target/release/kjk play --stage end_m01ab --at 49.88,120.26,0,0 --camera third \
    --headless --size 1920x1080 --moves "$intro$moves" --cmds "wait world;dump start;wait 438f;$measure"

# Supply each module's reported run directories separately.
python3 -B tools/remaster/walk.py --off "$original1" "$original2" --on "$preview1" "$preview2"
```

The checker requires a displacement of at least 30 cm between warm and measure and a walking animation in the samples. It checks for fades, dialogue, failed pipelines, missing detail, changes of scene and mismatched adapters or output sizes. Sampling cannot rule out interruptions between dumps. Check the settings and inputs match and inspect the final shot.

In the command module, share matching mip chains as workers finish decoding. Compare dimensions, format, mip lengths and BLAKE3 digests. Drop the temporary lookup before any material adjustments. Only share GPU images for chains that still have the same storage after copy-on-write edits. Use the same room pack for both builds.

Release Vulkan on one RTX 4070 Ti SUPER. Each timed sample contained 602 frames at a paced 60 fps. Process figures are the medians of the per-run Linux peak RSS and KJK footprint respectively. GPU figures span the per-run medians of the last seven NVIDIA pmon framebuffer samples. Frame and opaque pass times are per-run ranges. Hitches are totals.

| Walk | Runs | Peak MiB | Process MiB | GPU MiB | Opaque ms | Frame p95 ms | Hitches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cabin, off | 2 | 1,648 | 1,622 | 813–817 | 1.10–1.48 | 17.31–17.38 | 1 |
| Cabin, on, late sharing | 3 | 4,337 | 4,298 | 1,521 | 2.22–2.63 | 17.34–17.36 | 0 |
| Cabin, on, sharing during decode | 3 | 4,072 | 4,039 | 1,503–1,525 | 2.17–2.44 | 17.34–17.35 | 0 |
| Starboard, off | 2 | 1,359 | 1,332 | 813 | 0.96–1.57 | 17.05–17.07 | 0 |
| Starboard, on, sharing during decode | 2 | 2,141 | 2,120 | 1,117–1,181 | 2.14–2.49 | 17.01–17.03 | 0 |

The command module saved 265 MiB of median peak RSS with early sharing. Both builds drew 52 near groups with 1,533,022 triangles at the cabin measurement point. The sample size and single GPU limit the conclusions. Check lower-tier hardware and real campaign transitions before setting defaults.

### Thirteen-room command-deck dialogue sample

The earlier twelve-room and thirteen-room corridor measurements used movement inputs but stopped in the opening conversation. Both the warm and measured dumps show the same player position and dialogue. Treat these as load and static scene costs only.

Use the same settings and route as the twelve-room test below. Texture clones share immutable mip data and copy on write. Identical room images can share their pixel data even when material settings differ. The command module shared 593 MiB across 695 image aliases and the escape deck 141 MiB across 169. These are logical byte counts, separate from the sampled process and GPU memory.

| Mode | Process MiB | GPU MiB | Opaque ms | p95 ms | p99 ms | Hitches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original, one control per build | 1,563–1,827 | 815 | 1.09–1.75 | 17.29–17.46 | 17.73–18.12 | 0 |
| Loose compact, before sharing | 4,852–4,953 | 1,585–1,587 | 2.16–2.17 | 17.46–17.62 | 18.86–19.38 | 3 |
| Loose compact, shared | 4,209–4,449 | 1,651 | 2.20–2.61 | 17.38–17.43 | 17.96–17.98 | 0 |
| Indexed bundle, shared | 4,272–4,341 | 1,585–1,631 | 2.14–2.22 | 17.35–17.37 | 17.86–18.10 | 0 |

The two compact runs per build averaged 574 MiB less process memory after sharing. GPU use increased slightly in that sample. The indexed bundle ran in a game view with only the walk fixture in override. Repeat on a lower-tier GPU and through a module change before selecting defaults.

To isolate LZ4, repack the same clean build both ways. In four additional launches (raw, LZ4, LZ4, raw), the room-loading phase took 478–502 ms raw and 549–578 ms compressed. Frame p95 was 17.36–17.44 ms raw and 17.57–17.73 ms compressed. All four recorded zero hitches. This small sample included background authoring work. Use uncompressed rooms for fast iteration and test compressed delivery on the target machine.

### Twelve-room dialogue sample before adding the bridge

RTX 4070 Ti SUPER, Vulkan, 1920 × 1080, third person, enhanced lighting, TAA, full SSR, two runs per mode. These samples used the [walk fixture](STREAMING.md#playable-walk) with `--at 28.3,20.72,-1.267,0`. Wait 155 frames and measure 600 frames with live switching disabled. Room time is the scene loader's rooms phase. GPU memory is the median of the last seven per-process samples. The frame cap and the single adapter limit the conclusion.

| Build | Room load ms | RSS MiB | GPU MiB | Opaque ms | p95 ms | p99 ms | Worst ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Original | 6–8 | 1635–1760 | 815–817 | 1.08–1.17 | 17.25–17.26 | 17.78–17.99 | 18.70 |
| JSON | 1082–1363 | 4521–4621 | 1523–1587 | 2.35–2.56 | 17.35–17.38 | 18.10–18.28 | 69.17 |
| Compact | 336–346 | 4436–4468 | 1511 | 2.08–2.32 | 17.30–17.38 | 18.02–18.11 | 27.60 |

The twelve-room compact pack occupied about 1.02 GiB on a hard-link-capable volume, down from about 1.80 GiB. An independent decode matched all 659 static surfaces at f32/u32 precision and all texture bytes. The 23 camera pairs showed small pixel differences between launches. Investigate frame spikes, resident CPU copies and lower-tier GPU performance before choosing defaults.
