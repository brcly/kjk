# Endar Spire · Crew access and continuity review

**Verdict.** The two decks read as one Republic ship. The most useful family resemblance is at hand height. Pale access panels, wine-coloured framing, white light bands and short dark handles recur around the player even where the sizes of the rooms change. The tall hoops frame working bays. The smaller curved ribs guide movement through the passages. Each returns to the same illuminated hatch, recessed sill and perforated deck edge.

The cabin still has the most personal detail. That fits a place where someone has just been woken up. The ship would lose useful distinctions if every station got the cabin's furniture, colour temperature or level of clutter. The two places with the strongest resemblance at a distance are the transfer station and stores. The original also repeats their long table. Keep the silhouette and let the work on it explain the difference. The aft bridge and pod aisle are brighter than the original, which gives up some of the oppressive mood. Revisit their light spill during a continuous campaign review before changing the palette.

## Walk the ship before the attack

The roles below are interpretations of the spaces and equipment. Room IDs and station counts are the references for subsequent work. Use [the main tour](reviews/endar-spire.toml), [crew views](reviews/on-duty.toml), [joins](reviews/thresholds.toml) and [refit checks](reviews/refit.toml) together. Check from a worker's position, the other side of the aisle and low along the contact surfaces.

| Room | Ordinary use and the visual evidence | Check on the next pass |
| --- | --- | --- |
| 01a · Quarters | A clear route connects the bunks, footlocker, desk and exit. Cushions and the interrupted game give the room a private life. | Open the footlocker and look along **both** runs of grating into the supports. |
| 02a · Repair passage | The droid works at the edge of the lane. The broken covers follow the intact hull curve and expose the service runs behind it. | Sight along the breach from each hatch. Keep the alarm centred and the droid's reach clear. |
| 03a · Junction | A worker can face the inset panel off the main lane. The blocked spur reads as damage, with light continuing around the viable turn. | Stand in front of the instrument panel, then look back at the approach. |
| 04a · Transfer | The dispatch tray, reader and strapped loads use the island and wall bays. A second worker can pass either side. | Keep tall framework between consoles. Check crate lids and prone crew at the edges. |
| 10 · East bend | The passage turns towards the crossing. A ceiling service run, drains and strips follow the radius. | Check rail tangents and the pace of the perforations from above. |
| 05a · Crossing | The overhead hub and access cover mark a decision point. Four approaches stay open. | Follow each centre seam across the hub and into the incline. |
| 09 · Viewport gallery | The windows interrupt the lining along a second bend. Their dark reveals and the sill use the cabin's window details. | Follow the panes at a shallow angle past the ribs and around the turn. |
| 06b · Incline | The changing deck height and failed lighting announce the climb to command. | The crossing now fades into the darker run. Slight contact between the original prone poses and the slope remains on both settings. |
| 06a · Upper passage | Open floor accommodates the duel and a branch ends at a visibly failed hatch. | Hold the fight sightline and keep the route to the live door unambiguous. |
| 07a · Bridge | Chart desks face the projections. Side stations and repeaters look out through the windows. The central recess has two opposing seats. | Check every chair, both paths around the chart station, the recessed controls and access from above. |
| 08c · Forward link | A short pressure compartment links bridge and relay. The repeated white bands give a visual bearing between doors. | Stand inside the link and check both sills and the full hatch swing or slide. |
| 08a · Relay | A low instrument desk leaves a view of the four amber shutters. Wall controls and both side doors remain visible and reachable. | Keep the native signal above the controls and the routes around the desk clear. |
| 08b · Aft link | The short aft passage repeats the opposite link's frame spacing and lighting. | Leave the centre clear and check the lining into the end hatch. |
| 09a · Starboard | A local outage, cradles and amber shoulder lights mark the evacuation route. The markers stop ahead of the junction. | Check the transfer, two bends and the open crossing in reverse. |
| 10a · Stores | Load pads and canisters distinguish the weighing table from dispatch. Freight, the locker and the blue computer keep separate approaches. | Look down the side aisle behind the boxes and open the locker. |
| 11a · Crew seating | Two banks of five jump seats face the side aisles. The wall conduit remains separate from the seating. | Sit on both sides. Check legs, the space to stand and the second exit past the crew. |
| 12a · Escape pods | Four sloping approaches lead to the sleeves. The docked iris and adjacent blue console are the priority over the spent tubes. | Look from a sleeve back to the deck and along the fitted hull returns at both ends. |

The orbital backdrop is visible through the cabin, gallery, bridge and starboard glazing. Keep the live displays, orbital motion and dark window reveals consistent when switching. The exterior, empty survey entry and unchanged 09b door are outside the count of 17 interiors.

## Repairs from this pass

### Crossing and ramp

An abrupt band crossed the whole deck at the boundary between 05a and 06b. The colour, normal and roughness resources for the walking plates already matched. Different baked light profiles caused the break. Start 06b with the crossing's `pearl` profile. The optional `light_falloff` in [the room recipe](approach.py) contains a start, an end and the terminal diffuse multiplier, in local XY metres. Apply smoothstep along the projected span before tone mapping. The first 31% of the 18.87 m run fades to 0.32 and the middle stays dim. This adds no per-frame lighting pass.

For a repeatable check, use `profile` from the crew plan. In a 1600 × 900 capture, sample rows 345–416 and columns 704–764 and 835–895 on the two sides of the join. Median display luma (0.2126 R + 0.7152 G + 0.0722 B on 8-bit values) was about 127 and 138 with the remaster off, 67 and 108 in the previous preview, 102 and 108 after the bake. This measures the change across a join in one view. The grazing and walking views check the moving highlights.

### Bridge

- The middle port chair faced vent slats. Group the wheel, keys and trim controls at each seat. Keep the original live amber scopes between groups and use the same desk on the opposite side. The original asymmetric seating stays in place.
- The underside of a desk can look clear from the aisle while intersecting a seated operator. Thin the chart and side casings, raise the front edge of the working surfaces and move supports clear of boots. In [the bridge recipe](bridge.py), five volumes per seat protect the head, knees, both shins and feet across 18 positions. These are conservative geometry checks using a seated proxy. They do not test animation or model every body size.
- Fit two single-foot steps, a grab bar and a landing between the native displays in the 0.98 m recess. The aft operator gets a keypad and the forward operator gets switches. Preserve the opening, the shoulder pocket opposite the steps and space to grip and step. The twelve fixed display faces on `object100` need independent clearance from trim and controls. The recess stays scenery on the original non-walkable part of the player mesh.
- The old desk failed the new knee check and the displaced selector failed the display check. A separate triangle intersection test of the desk and leg volumes found 16 former knee conflicts and none on the revised desks. Look at `wingtwo`, `wingover`, `well_landing`, `well_steps`, `well_side`, `well_aft` and `well_bow` before approving another change.

## Repeating the review

Start with the [isolated build and original surveys](SHIP.md#build-the-shared-library). The first frame gets at least 180 frames to settle because cold streaming sometimes outlasts 90 frames on the second deck. Check original OFF first, then ON with the same camera, FOV and renderer.

```sh
python3 -B tools/remaster/ship.py "$command_run/survey.json" "$escape_run/survey.json" \
    --check-only --out target/ship-clearance
for plan in endar-spire on-duty thresholds refit
do
    python3 -B tools/remaster/review.py --binary target/release/kjk \
        --bundle target/ship/preview --settle 94 \
        --plan "tools/remaster/reviews/$plan.toml" --out "target/review/$plan"
done
```

### Repeat the camera moves

Use the native KJK paths for [command](reviews/end_m01aa.path) and [starboard](reviews/end_m01ab.path). The 21 shots follow all 17 interiors in 117 seconds. The controls on the port wing, the lower seats, the forward windows and the turn into the evacuation junction each have a dedicated move. The view into the lower seats descends into a recess that the player cannot walk into. The room viewer shows the module's initial cast. The normal game moves people and selects its own cameras.

The following runs in the same isolated environment as the stills. At 640 × 360 and 20 fps, the four raw RGB recordings take about 3 GiB in total. The run folders also contain the frame times. Compare equal frame indices in each pair. Smoke and other effects can evolve independently.

```sh
(
    unset KJK_ROOM_ART KJK_ROOM_ART_LIVE KJK_ROOM_ART_CUES KJK_ROOM_SURVEY
    export KJK_AA=taa KJK_SSR=full KJK_PBR=1
    for module in end_m01aa end_m01ab; do
        case "$module" in
            end_m01aa) duration=86s ;;
            end_m01ab) duration=31s ;;
        esac
        for mode in off on; do
            unset KJK_ROOM_ART
            if [ "$mode" = on ]; then export KJK_ROOM_ART="$PWD/target/ship/preview"; fi
            target/release/kjk module k1 "$module" --lighting enhanced --headless --size 640x360 \
                --cmds "wait 210f;path tools/remaster/reviews/$module.path;film $duration sequence 20fps;dump done;quit"
        done
    done
)
```

For a finished film, capture each four-key shot separately at 1600 × 900 and 60 fps, settling at its first pose before recording. Subtract the shot start time from its keys, omit the first `cut` marker and round its last time up to the next whole second. This lets temporal effects settle before a cut. Compare the two raw frame counts and timestamp files before assembly.

### Evidence and limits · 17 December 2026

- **Geometry.** The 16 shared room jobs passed 329 named clearance checks across 751 placements and 550 original mesh cuts. These include 130 bridge checks. The separately authored cabin is in the visual and gameplay tests. The staged pack changed only 06b and 07a from the previous preview. No edits to the original install, navigation, actors, scripts, UI or player collision.
- **Staged files.** The final local pack contains 950 referenced detail files and 429 distinct texture and material files. An integrity check verified the hashes after removing 420.9 MiB of obsolete detail links inherited from earlier builds. Both modes rendered all 17 interiors and four close views again. This reduced the size of the staged directory. It has no bearing on the live memory measurements.
- **Matched captures.** 64 tour, 100 crew, 35 threshold and 31 refit pairs with 215 distinct poses in all. Both modes used enhanced lighting, TAA, full SSR and PBR at 1600 × 900. All 460 files passed checks for dimensions, pose commands, scene, expected art state, pending or failed detail loads, art warnings and failed pipelines. These checks cannot rule out a visual fault elsewhere.
- **Motion.** The 21 paired moves used matching camera keys and identical frame times, with the original on the left. Both cuts of the 117 s comparison decoded end to end, with 7,020 frames at 60 fps and 3,510 at 30 fps. The two combined paths were checked independently in KJK at 640 × 360 and 20 fps. All 19 camera cuts landed on the same frames in both modes. These moves inspect surface continuity and framing. Use the play checks below for access and interactions.
- **Third person.** At 1600 × 900, the forward and reverse movement scripts used a 2.5 s lead, 3 s forward, 0.7 s pause, 3 s back and 2.3 s idle. Check the crossing and incline both ways, the bridge entries, helm aisle, port windows, transfer, relay, both jump-seat aisles and the shorter boarding ramps. Test the doors separately. Dialogue can take the camera at the hatch. The cabin footlocker and stores locker opened in both modes. The cargo computer and pod triggered dialogue. Starts on the active combat deck used a separate test view with neutral actors and some unlocked doors for access. Those shortcuts are outside the preview pack.
- **Idle.** After a 1.5 s forward and backward move with a 0.6 s stop, two samples 76 frames apart agreed on feet, camera position, target, look and camera frame at the cabin, ramp and helm, in both modes.
- **Switching.** One isolated X11 ramp preview terminated with SIGSEGV after switching back on. The cause remains unknown. A repeat, four further fresh launches with arrow look, and a separate F10 exercise with 38 changes on the first deck, 8 on the second and 20 more at the ramp passed. The latter 66 checks confirmed mutually exclusive original and replacement draws. This does not establish long-session stability.
- **Story.** The K1 `data/routes/k1/endar_spire.route` simulation reached `tar_m02af` in both configurations, with 55 of 55 goals and zero blocked goals or faults. Both reported missing `k_pend_carth11`. The simulation used `--god --mighty --skill security=2`. This tests progression separately from rendering. A normal uninterrupted campaign playthrough with active encounters remains outstanding.
- **Rendered story.** KJK replayed the recorded inputs twice, at 1600 × 900 in third person. All 70 sampled ticks had matching simulation hashes through both modules and the exit cutscene. At tick 30437 both runs had entered `tar_m02af` with the same state. This is evidence for this particular route and build. Of 67 samples aboard, 31 had some camera interpolation difference. The local gameplay gallery uses 16 pairs with identical camera frames, player positions and simulation states, without a fade. The stock view of the first transmission after transfer was partly blocked by scenery at tick 20925. The new lining clears the shot.

### Walk cost

Release KJK on an RTX 4070 Ti SUPER, Vulkan 620.85.02. Independent applications, live switching disabled, enhanced lighting, full SSR, PBR, TAA, third person at 1920 × 1080. Spawn at `34.38,149.16,0,90` or `29.18,86.11,-1.27,90`. Use 1.6 s idle, then forward, backward, left and right walks of 1.6 s each, twice, and 3 s idle. Record dumps after waits of 50, 103, 600 and 70 frames, then capture the final frame. [walk.py](walk.py) accepted all eight 602-frame measurement intervals. Matching input timings can yield slightly different travel distances as the scene starts.

| Walk | Mode | p95 ms | p99 ms | Max ms | Hitches | Opaque GPU mean ms | Opaque draws mean | Process MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bridge 1 | OFF | 17.37 | 17.75 | 18.09 | 0 | 1.41 | 84.6 | 1,587 |
| Bridge 1 | ON | 17.28 | 17.73 | 21.92 | 0 | 2.82 | 131.3 | 5,059 |
| Bridge 2 | OFF | 17.26 | 17.66 | 67.46 | 1 | 1.55 | 84.6 | 1,671 |
| Bridge 2 | ON | 17.32 | 17.74 | 21.12 | 0 | 3.17 | 131.4 | 5,000 |
| Ramp 1 | OFF | 17.31 | 17.84 | 19.22 | 0 | 1.72 | 214.2 | 1,687 |
| Ramp 1 | ON | 17.32 | 17.74 | 18.68 | 0 | 3.10 | 445.1 | 4,951 |
| Ramp 2 | OFF | 17.41 | 17.85 | 20.56 | 0 | 1.77 | 212.1 | 1,714 |
| Ramp 2 | ON | 17.52 | 19.18 | 24.13 | 0 | 3.06 | 445.3 | 5,008 |

The runs are capped near 60 Hz. These figures describe the cost of the whole enabled preview against the original, including its other loaded rooms. The additional process footprint of roughly 3.2–3.4 GiB and the draw count on the approach deserve attention before scaling this treatment to larger environments. Check a lower-end GPU and a full route with streaming before setting a hardware target.
