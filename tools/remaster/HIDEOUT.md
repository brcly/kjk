# Taris · Abandoned apartment

K1 PC, `tar_m02af`, room `m02af_01a`. The study covers the [sleeping bay](reviews/taris-hideout.toml),
[workbench wall](reviews/taris-workshop.toml), [round tables](reviews/taris-tables.toml),
[four armchairs](reviews/taris-chairs.toml), [coved walls](reviews/taris-coves.toml),
[entrance](reviews/taris-entrance.toml), [upper walls and ceiling](reviews/taris-upper.toml),
[floor](reviews/taris-floor.toml), [room lighting](reviews/taris-lighting.toml)
and [apartment review](reviews/taris-apartment.toml).
Keep the other room and South Apartments unchanged.

## What to preserve

In `tar02_carth022.dlg` (40558, 21505–6 and 21534), Carth describes taking shelter here after the crash. The apartment becomes a base for the party. Leave the central lane, Carth's position, the companions' later positions and the route from the beds to the workbench and exit clear. The original shows a tall, spare room with a low circular table, a cool blue doorway and pools of warm light either side of the workbench pier. Furniture alone cannot establish the former occupants' history.

The first Terra review identified two low mirrored beds, the diagonal supports under the lit heads, the grooves in the edge and the open central foot gap. It left the deep rectangular wall openings unresolved. The local models settle the distinction.

- `m02af.git` places two non-usable `plc_bed1` military cots (UTP appearance 5). Each still uses the game's own position and bearing. The bright violet-edged face belongs to Mesh10. Preserve its slope and avoid adding controls. Check the narrow rail into the support from below.
- `mesh507` and `mesh580` are separate 19-triangle built-in mats using `lmi_bed01`. Both raised ends point towards the window. Fit their front edges to the two 2.326 m openings in `line195`, retaining its sloped soffit and the pier. Avoid mirroring the second mat with the freestanding cot.
- Reuse the shared cloth weave and enamel response. The apartment has its own palette. Let the nearby scene lights reach the cots. The distant fixture probe made the upper surfaces too dark.

## Workbench and windows

- The original `box238` glazing holds back about 96% of the light from the city. Two clear panes replace it, set by `instrument_glass` in `hideout.py`. See [the skyline](#the-skyline) for the view outside. The two splayed reveals are 2.132 m deep. Preserve the two warm inclined plates, narrow central spine, angled foot seams and shadowed edges on each sill. Follow the tall pier's converging seams up from the hood.
- `reptab002` is the upgrade station. Check `k_ptar_workbench.dlg` entries 40532–5. Preserve its offset 0.277 m left of the pier, three unequal intake openings, white rim, elbow arm and small amber instrument. The hood belongs to the room. The tools and lamp belong to the bench. Their exact functions remain interpretations.
- The bench is painted steel. The original sheet `PLC_RepTab2` shows grey-green paint worn through to blue primer, ragged chips down to dark steel, thin cracks and a torn square of paler paint under the hand tool. `chipped_paint` in `finishes.py` makes all of this for `rs_verdigris`, `rs_worktop` and `rs_louvre`. Soft clouds and round spots make the bench look like marble. The grilles and the arm have the same paint as the cabinet.
- The top carries a pressed border with two clips at the front and two rows of rivets. They are mapped in metres on the bench. The guard hides the front 30 mm of the plate, so the front border sits further in.
- The screen is amber with red lines, as in the original. Leave the light strips plain. Every edge against the white glass flickers by one pixel, and small clips on the glass added more edges.
- The hood over the bench is `hood` in `blender_workshop.py`. It is one closed casing on the exact corners of the original `mesh540`, in plain warm grey like the original sheet `lts_nwall04i`. An older version had open pockets behind the cheeks and was too tan. The air intake, the clamp, the service plate and the soot above the lower lip are our own additions.
- `footlker001` is a separate usable container. Keep its original two animated nodes and the same case assembly as the Spire. Check the open locker from the side and the approach to both objects in third person.

## The skyline

The city outside is a second room, `m02af_02a`, with its own art. `taris_city.py` builds it.

- Windows belong only in the dark vertical strips. Each Taris tower has smooth, unlit walls and one recessed channel that runs down from the crown. The top of the channel is bare metal, and dense rows of small lights fill the rest. The original skyline texture `lts_bsky01`, the nearby towers here and the towers outside the Upper City (`tar_m02aa`) all follow this rule. Never put windows on the walls.
- The upper shell of a tower overhangs the lower one with a crisp lip. Smaller half towers lean on its sides. Most towers carry one red marker light at the crown.
- The nearby towers and walkways are the original meshes. `refine` splits each triangle into 16 and curves it along the original smooth shading, so the outlines are round and flat walls stay flat. Meshes that touch share one curve on each edge, which keeps the joints closed. The window strips keep the original coordinates.
- The crowns of the nearby towers are raised plates over an inner shell, `lts_pwall01i`. The shell shows between the plates as a Y and must stay darker than they are. So must the rib above the light strip. Both use `tc_rib`.
- The original painted the distant towers on eight flat cards. They are now 51 solid towers between 95 m and 520 m away, in the same three shapes: spire, bullet and dome. Their lights are blue, cyan and white, as in the original painting. Haze begins 75 m away and hides their feet. It is gold towards the sun and violet away from it. Towers more than 175 m away use the plainer sheets `tc_far` and `tc_strip_far`.
- One painted sky surrounds the view. The original sky stopped short and left a black block beside the large tower. The colours follow the sunset over the Upper City (`tar_m02aa`): gold low down, slate above, and one layer of broken clouds lit from the side. A glowing disc marks the sun.
- The cladding has thin joints and a ledge on every fourth course. The vertical joints line up from course to course. Joints that step sideways look like brickwork and make the towers look small. No plate may be dark enough to pass for a window.
- The sun stands behind the towers, so the sides that face the apartment are in violet shade. The baked light in `dusk` holds only the light of the sky, because the engine traces the sun. An older version added warm light from the side, and it turned the whole city terracotta.
- Raised ribs run over the crowns, and some crowns carry aerials, like the towers over the Upper City. Only low domes may stand in front of the sun.
- `DUSK` sets the brightness of the sky and the buildings. `LAMPS` sets the brightness of the windows. Keep the city darker than the apartment. The room's own baked light does not come from the city.

- Speeders and air buses fly between the towers. The original Upper City areas `tar_m02ab` and `tar_m02ac` play a sound named "Air Traffic", but the original view had no vehicles. The vehicles are our own simple shapes. `LANES` sets five lanes with 29 vehicles, between 56 m and 292 m away. The whole timetable repeats after 120 seconds.
- `lane` searches for the smoothest course that stays at least 3 m clear of every tower. Between flights a vehicle waits 600 m below the city. Vehicles more than 190 m away are only lamps.
- The `traffic` field of a room manifest holds the vehicles. The engine turns it into a looping clip on the room model, so the vehicles move like an original animated room part. They have no collision.

Unpack the original model once, then build the skyline and pack it with the apartment. `$kjk` is the game binary, `$survey` the room survey and `$apartment` the streamed apartment folder.

```sh
$kjk extract k1 m02af_02a.mdl --out "$d/citysrc"
$kjk extract k1 m02af_02a.mdx --out "$d/citysrc"
$kjk mdl unpack --out "$d/citysrc" "$d/citysrc/m02af_02a.mdl"
python3 -B tools/remaster/taris_city.py "$survey" "$d/citysrc/m02af_02a.glb" "$d/city"
python3 -B tools/remaster/rooms.py pack --bundle --lz4 --out "$d/stage" "$apartment" "$d/city"
```

## Round furniture

The central drum and the one beside the two brown chairs share a section. Both are static. Their height and placement suggest tables, though the game assigns no interaction. Terra identified the key features as the quiet dark top, shallow slanted cuts at the shoulder and small pale pedestal. Preserve the open lane towards the workbench.

- The original `mesh589` and `mesh570` wrap `lts_pwall04` four times. Follow the twelve panel divisions in the artwork. Smooth the sixteen-sided silhouette and retain the 50 mm shoulders. Keep the plain `ngon21` and `ngon20` tops clear, at 0.749 m.
- Carry the underside back to the narrow supports at `cylinder13` and `cylinder12`. Check the return in `under`, the pale sleeve in `base` and the tight chair gap in `over`. The nearer chair already sits within 9 cm of the rim.
- The matched review kept the shape and called out the blue edge and vertical streaks at the foot. Compare the optimized pack against the unreduced bake in `base`. Preserving the close pedestal mesh prevents uneven shading under the overhang while allowing the distant mesh to simplify.

## Armchairs

- The original room has four static chairs with 158 triangles each. Preserve the two parallel chairs beside the table, the angle at the entry and the one near the workshop. All four are 1.317 m across, 1.147 m deep and 0.798 m high. The seat in `box227` rises to 0.467 m. The other three sit at 0.399 m.
- Terra identified the solid apron, flat back, rising shoulders and olive-gold lines on the outer sides and foot. The wrap on `lts_rwall01` confirms the lines. Soft upholstery and a bound edge are interpretations of the matte, mottled finish. Preserve the shallow set in the seat, slight taper and subdued red-brown colour.
- Check `near` and `trim` for the continuous roll into the apron, `side` and `returning` for the outer edge, `fit` for clearance and `entryseat` for the raised front. The bake samples two retained strips on `mesh567`. Check the cool reflection at the edge of the table when changing them.

## Long walls

Use the doorway to orient the room. On the left, four lit recesses step back two metres in the middle. On the right, the same turn frames the cots and two quieter end bays. The first divider sits 170 mm farther from the doorway on the right. Keep the original floor datum and light nodes. Fit the upper walls, window reveals and beds to the same survey.

- The original-only Terra review identified the warm curve, cut lines in the fascia, fine cyan strip, green-grey backing and repeated rectangular slots. A ventilation path and ribbed glass are interpretations. Preserve the flat ledges and open floor.
- Keep the 22.6° tilt of `mesh567` and `mesh578`. Their replacement glass supplies the bake across all four bays. Adding the temporary chair-study lights here doubles the contribution. The right side has two concealed low strips at `object380` and `object381`.
- Replace the whole of `line195`, including the short faces hidden inside the sleeping recesses. Check `rim`, `head` and `endbed` for daylight through the inner corners. Inspect `leftseal`, `rightseal`, `leftcap` and `rightcap` where new curves meet the original end walls. Check the bottom of each divider in `low` and `skirt`. The deck ends at the wall so the rolled edge must finish below it.

## Entrance

The original-only Terra review picked out the low blue opening beneath the narrow pointed spine, the pale segmented threshold and the two olive arcs. Preserve the long flat head and unequal corner radii. The glass flutes, retaining clips and small metal links are interpretations of the marks in the original. Leave the surrounding wall quiet.

- The aperture is 4.50 m wide and 2.396 m high. Follow the profile of `object306` through both bends. The surround rolls into `plane74`. Cutting `mesh547` also removes the two dark floor inlays and their turns at the workshop. Check `lane` and `turn` when the floor changes.
- Both `tar02_aptdoor` and the second `sw_door_taris004` use `dor_lts02`. Keep the two 240-triangle hub bindings, original animation, transparent transition plane, use points and collision. Each leaf slides 3 m sideways and 200 mm into the room. The first pivot is 8 mm forward of the room datum. Check `reveal` for daylight past the leaf, `frame` for the continuous strip and `sill` for a flush track.
- `tar02_doordlg` entries 40560–61 explain party selection on departure. Check the open doorway during that conversation and continue to `tar02_sw02af` in `tar_m02aa`. The other module has its own doorway. Its room art remains original.

## Upper walls and ceiling

Terra identified the shaded perimeter, pale uninterrupted ceiling, tall blue-grey sides and green end fields. The apparent inclination in the floor views comes from perspective. The original wall faces are vertical. Keep the air above the party empty and the two long spines distinct.

- Follow `object376` and `mesh557` from the cove lip at 3.15 m to the narrow joint at 4.80 m. Check all eight bays against the web positions in `hideout_bays.py`. The upper window faces share the mineral finish over the door.
- Preserve the field on `mesh561` behind the pointed spine. Removing `plane74` also removes the toe strips and the ends of the coves beside both armchairs. Inspect `hem`, `crest`, `soffit` and `foot` after any changes.
- The original lights each green field with a soft upright band and leaves its edges darker. Three groups of `light_pockets` in `hideout.py` do the same for the window wall, the wall over the door and the blue bays. The plaster on these tall fields has only a fine upright grain. Broader patches repeat every metre and show from across the room.
- The pillar follows `lts_pwall04`. It has two upright rails, a raised lip along the taper, a dark transverse joint at 6.11 m, stamped bars and three banks of vent slots. All of the new relief starts above 2 m, because the workbench stands only a few millimetres from the wall.
- The pillar has its own paint, `pier_plates` in `finishes.py`. The original sheet shows brushed blue-grey plate with thin horizontal score lines and a bright edge beside each dark seam. The dust in the seams, the runs under the vents and the worn edges are our own additions. `pier_layout.py` holds the seams, bars and vents. The model and the paint both read it, so change positions there. One sheet covers the wall up to 6.11 m and another covers the rest.
- Extract original sheets with `KJK_KOTOR1` pointing at an install without mods. A modded `override` folder supplies its own `lts_pwall04`, which is 2048 pixels wide. The original is 256 pixels wide.
- The pillar's tall panels taper. `blender_hideout.py` exports the pillar with `tapers=True`, so that these panels get their own light samples. Without them a panel is lit from its four corners only and turns dark. A stamped bar must sit between two rows of samples, or it leaves a dark smudge. `bars` in `pier_layout.py` places them that way. Inspect `entry` and `station` after any change.
- Keep the main face of `plane01` at 10.906 m. The shallow roll into the perimeter is an interpretation of the dark edge in the original. Check `junction` and `curtain` at the two different setbacks. Inspect the broad reflected light in `ceiling` and `edge`.

## Apartment floor

The original-only Terra review identified two muted green fields, a wide central lane, square turns at the windows and very faint transverse joints. Preserve the open route around the low table. The original uses the same neutral finish on the cool aisle, the warm window landings, the outer bays and the short passage between the two sliding doors.

- Use the local survey of `lts_nwall04i`, `lts_gwall01` and `lts_pwall01i` for the three material relationships. The mineral grain, polish and 1.2 mm eased joints are interpretations. The top stays at the original walk height. Keep the step in the side bays, 4.508 m clear lane, 450.5 mm inner and 500 mm outer bands and 426.2 mm returns. The floor now owns the inlays removed with `mesh547`.
- `Floor` shares edges across all finishes. Keep the narrow lips through optimisation. The reducer can invert thin triangles even within the normal positional tolerance. Check the footprint, winding, border turns, depth and perimeter in `hideout.py`. Inspect `seam`, `turn`, `passback`, `near` and `skirt` in the staged room.
- The common lightmap covers both the room and the short passage. `floor_frame` gives the centre, yaw, dimensions and samples per metre. `floor_finishes` selects the static surfaces. Each `floor_fill` entry gives a local XY centre, two radii and RGB for broad reflected light. The bake adds light from the fittings and traces contact against the room. Recheck the cooler pool under the table and the two warm sill returns from both directions under final lighting.

## Room lighting

Keep the blue doorway readable across the room. The four strips on the seating side cast light down onto the plaster. The two concealed channels on the opposite side sit low in the end bays. The cot heads are brighter than the deep recesses behind them. Keep the strongest warmth on the two window slopes. The high ceiling receives soft reflected light. Its source in the original is uncertain.

- The two window returns use separate broad sky and narrow warm lights. The workbench rim and inclined cot lenses supply their own light. Adding another area light over the bench would count the rim twice.
- For fixed equipment, pair `bake_nodes` with the surveyed `bake_yaw` in degrees for each placement. The anchor is in room coordinates. Use both cot bearings from `m02af.git` and only the locker base `box18`. The lid and both sliding doors move. Keep them out of the bake. The game still owns all the placeables.
- Inspect `straight` and `strip` together because the doorway and seating share the same glass. Check the contact below each cot, the two ends of the table, the case and the three workbench intakes. Compare the colour of the aisle from both directions.
- Check the campaign wake-up and Carth's first spoken close-up in `tar02_carth022` (entry 12, string 21501). Full ray-traced global illumination can replace the moving model's light probes. Judge skin, eyes and clothing in the actual conversation. A brighter probe reading alone does not establish a brighter face.

## Rebuild the local study

Use the isolated game view and survey from [production](PRODUCTION.md), the [geometry reducer](OPTIMIZATION.md), Blender, Embree 4, OpenMP and Python with NumPy, Pillow, blake3 and lz4. Run the survey on `tar_m02af` with `KJK_ROOM_SURVEY=m02af_01a`. Set `survey` to that dump, `reducer` to the geometry helper and `bin` to the KJK executable. Keep generated art, surveys and captures local.

```sh
d=$(mktemp -d "$PWD/target/hideout.XXXXXX")
r=tools/remaster
# Sample the distant reflected light from the small, warm window sills.
baker="$d/occlusion"
g++ -std=c++17 -O3 -fopenmp -DKJK_BOUNCE_DIRECTIONS=1536 "$r/occlusion.cpp" -lembree4 -o "$baker"
blender -b --python-exit-code 1 -P "$r/blender_hideout.py" -- "$d"
python3 -B "$r/hideout.py" "$survey" "$d"
python3 -B "$r/rooms.py" check "$d/hideout.toml"
python3 -B "$r/rooms.py" build "$d/hideout.toml" --baker "$baker" --out "$d/bake"
python3 -B "$r/optimize.py" "$d/bake" --reducer "$reducer" --error-mm 0.45 \
  --preserve-material ta_plinth --preserve-material ta_flag \
  --preserve-material ta_sage --preserve-material ta_ink --out "$d/opt"
python3 -B "$r/stream.py" "$d/opt" --reducer "$reducer" --out "$d/stream"
python3 -B "$r/rooms.py" pack --bundle --lz4 --out "$d/stage" "$d/stream"
KJK_PREVIEW_RT=full python3 -B "$r/review.py" --binary "$bin" --bundle "$d/stage" \
  --plan "$r/reviews/taris-hideout.toml" --settle 45 --out "$d/review"
KJK_PREVIEW_RT=full python3 -B "$r/review.py" --binary "$bin" --bundle "$d/stage" \
  --plan "$r/reviews/taris-workshop.toml" --settle 45 --out "$d/workshop"
KJK_PREVIEW_RT=full python3 -B "$r/review.py" --binary "$bin" --bundle "$d/stage" \
  --plan "$r/reviews/taris-tables.toml" --settle 45 --out "$d/tables"
KJK_PREVIEW_RT=full python3 -B "$r/review.py" --binary "$bin" --bundle "$d/stage" \
  --plan "$r/reviews/taris-chairs.toml" --settle 45 --out "$d/chairs"
KJK_PREVIEW_RT=full python3 -B "$r/review.py" --binary "$bin" --bundle "$d/stage" \
  --plan "$r/reviews/taris-coves.toml" --settle 45 --out "$d/coves"
KJK_PREVIEW_RT=full python3 -B "$r/review.py" --binary "$bin" --bundle "$d/stage" \
  --plan "$r/reviews/taris-entrance.toml" --settle 45 --out "$d/entrance"
KJK_PREVIEW_RT=full python3 -B "$r/review.py" --binary "$bin" --bundle "$d/stage" \
  --plan "$r/reviews/taris-upper.toml" --settle 45 --out "$d/upper"
KJK_PREVIEW_RT=full python3 -B "$r/review.py" --binary "$bin" --bundle "$d/stage" \
  --plan "$r/reviews/taris-floor.toml" --settle 45 --out "$d/floor"
KJK_PREVIEW_RT=full python3 -B "$r/review.py" --binary "$bin" --bundle "$d/stage" \
  --plan "$r/reviews/taris-lighting.toml" --settle 45 --out "$d/lighting"
KJK_PREVIEW_RT=full python3 -B "$r/review.py" --binary "$bin" --bundle "$d/stage" \
  --plan "$r/reviews/taris-apartment.toml" --settle 45 --out "$d/apartment"
```

For an edited Blender file, open it in place of `-b` alone and pass a fresh destination followed by `--export-only`. Run the plan, bake and review again.

## First review

Terra recommended flatter fabric, less uniform glass and a continuous rail at the heel. After those revisions the second review recommended keeping the bay. At close range the folded strip still reads thick. The low angle shows a thin dark return at the inner feet. Check both again when the wall lighting changes.

Terra's initial workshop comparison retained the silhouette and identified oversaturated sills, green reveals, an overlarge graphic and faint pier seams. The revised comparison favoured keeping the wall. Revisit the even lamp strip, cleaner green worktop, angular shadow under the hood and cool pool near the case during the room lighting pass.

Terra's matched chair review flagged deep apron joints, abrupt trim ends and a cool cast on the table rim. The final comparison favoured keeping the tighter front roll, tapered binding and lower strip power. Check the dark seat by the entrance again when lighting the doorway.

Terra's first wall comparison flagged heavy clips, flat trim and a simplified base. The second review favoured keeping the lighter clips, warmer fascia and recessed foot slots. The light reads continuously from the doorway. Up close the joins still look more regular and darker than in the original. Recheck them and the simpler foot slots under the final lighting.

Terra flagged a dark casing and threshold on the first entrance pass. The final review kept the stepped blue return, brighter tracks and sealed door pockets. The lamp still appears more uniform and the blue panels a little brighter than the source. Check both under final room lighting. The 23 matched views and live switch used full ray tracing. A scripted third-person start with Carth passed party selection and reached the South Apartments raid. The 612-frame paced approach on an RTX 4070 Ti SUPER at 1600×900 averaged 59.81 fps in both modes. Opaque GPU time went from 1.565 to 2.056 ms for the whole study.

Terra flagged the first ceiling's heavy trim and dark walls. The revised ceiling turns down to meet each wall in a continuous sheet. The diffuse bake uses 1,536 directions per bounce to resolve the small warm sills seen from ten metres overhead. The default remains 96. The final review kept the soft ceiling light and the clear silhouette of the spines. The dark seams remain sharper, the plaster smoother and the overhead glow more uniform. Check them again with the room lighting.

The upper-wall pass includes 36 matched views with ray tracing, live switching and a scripted exit with Carth. On the 612-frame paced approach at 1600×900, RTX 4070 Ti SUPER, the original and full apartment averaged 59.60 and 59.81 fps. Opaque GPU time rose from 1.538 to 2.029 ms. These numbers cover the complete apartment.

Terra flagged a green cast in the first floor bake and lost joints at eye level. The revised floor keeps the cool central pool and returns warm light to the two sill bays. Terra recommended keeping it after comparing 13 of the 36 paired views. The grain is crisper and the joints are finer and darker up close. Check those edges, the bright area beside the locker and the table shadow under final room lighting.

The staged floor has 5,568 upward-facing triangles covering 230.802 m² including the vestibule. Its perimeter and shared material edges survived packing. Rejected tests included a split joint, swapped finishes, missing faces, a step, a flat joint, invalid lightmap bounds and a corrupted room digest. All 36 pairs used full ray tracing. The live switch restored both layers in turn. A direct start with Carth reached party selection and the South Apartments encounter.

The third-person walk beside the low table alternated forward and back for four cycles of 1.6 seconds each way, then stopped for three seconds. Separate paced 616-frame captures at 1600×900 on an RTX 4070 Ti SUPER compared the original and the full apartment. The 95th and 99th percentile frame times were 17.31 and 20.85 ms in the original, 17.19 and 18.42 ms in the remaster. The runs recorded three and zero hitches respectively. Mean opaque draws rose from 76.1 to 102.4, opaque GPU time from 1.845 to 2.961 ms and process memory from 1,461 to 1,572 MiB. These measurements include all changes to the room and do not establish uncapped performance.

## Lighting review

Terra flagged a dark face in the first dialogue comparison. Adjusting the model probes alone made little visible difference under full ray tracing. Raising the output of the low strips and making the light behind the cyan glass closer to white brought Carth's lit cheek back towards the original. The shadow side is still darker. A second independent review recommended keeping the result. The largest remaining difference is the brighter, cooler wall behind the cots. The alcoves still read as sheltered, and the workbench and locker now cast shadows across the warm floor.

All 34 matched views and six paired campaign captures used full ray tracing. The campaign captures cover the arrival through entry 12. Separate third-person checks reached the upgrade tutorial, locker inventory, party selection and the South Apartments encounter with Carth. Live switching restored both layers. Bad bake nodes, a missing bearing, a misplaced fixture and a damaged room digest were rejected.

On the same 616-frame paced walk at 1600×900 on an RTX 4070 Ti SUPER, both builds averaged 59.81 fps with zero recorded hitches. The 99th percentile frame time was 20.33 ms in the original and 19.00 ms in the full apartment. Mean opaque GPU time rose from 1.905 to 3.485 ms and process memory from 1,452 to 1,562 MiB. This compares the entire room at a fixed pace. It cannot isolate the cost of this pass or establish uncapped performance.

## Apartment review and later visits

**Keep.** The original-only Terra review singled out the open floor around the drum table, the two lit cot heads, the deep sleeping recesses and the worn green bench with its small amber instrument. Leave the tables empty. The signs of use belong on the bedding and tools. The exact purpose of the display remains an interpretation.

The first comparison showed an overly clean display. After softening the edge indicators, varying the glass and wearing the plate around the tools, the final Terra review recommended keeping the room and the three visits. The broad fold on the near cot is fuller than the original. Check it from the side with `turnback` as well as from above with `heads`.

- All 30 camera pairs ran with full ray tracing at 1600×900. Check the 95 clearances, including five companion positions and three arrivals. A test with Zaalbar's clearance moved into the table failed as intended. The bench check also rejects a flipped wear map.
- Compare a copy of the campaign arrival through entries 10–12 of `tar02_carth022`. Test the workbench tutorial, locker inventory, party picker, exit with Carth and F10 separately.
- For the later visits, use a separate game view and save directory. Make the stock `k_cht_n_*` scripts available to that view only. Set `K_CURRENT_PLANET=10` and `TAR_STARTED=1`. Make Carth, Mission, Zaalbar and Bastila available with the `carth`, `mission`, `zaalbar` and `bast` scripts. Stage `tar_m02af` at `tar02_wpcarbascs`, then run `k_pebn_pophawk` after 65 frames. Check Carth and Bastila in entries 0–1 of `tar02_carbast`.
- For the five-companion return add `k_cht_n_t3m4`. Stage `tar_m02aa` with `--arrive wp_03_01 --at 91.3,133.7,0,135 --moves '0.35s;0.2s use;4s'`. Use the actual door and allow the module script to place the party. All five companions and the player landed within 7 mm of their markers. Cameras and positions matched inside the apartment. These two setups skip recruitment, the raid and intervening quests.

On an RTX 4070 Ti SUPER at 1600×900 with full ray tracing, start the third-person view at `88.54,139.62,0,135`. Idle for 1.6 s, alternate 1.6 s walking forwards and backwards four times, then idle for 3 s. The 616-frame samples averaged 59.81 fps with no recorded hitches. Original and remaster p95 times were 17.57 and 18.09 ms, p99 times were 20.33 and 19.90 ms. Mean opaque draws rose from 76.1 to 103.6, opaque GPU time from 1.905 to 3.072 ms and process memory from 1,452 to 1,581 MiB. This paced comparison covers the whole apartment. Uncapped performance remains unmeasured.

## Neglect

The owner asked for the apartment to feel more run-down and abandoned, while staying recognisably K1. The original gives no history for the room, so every sign of neglect is an interpretation. The open lane, the lights, the clear centre table, the cot heads, the workbench and the companion positions stay as they were.

- Dust sheets cover the two spare armchairs, `box228` beside the side table and `box234` beside the workbench. The party uses the open seat between them. The cloth is greyed by dust so it stays inside the room's palette. Check `drape`, `hem`, `workchair` and `workside`.
- The floor finishes carry a dust film that dulls the polish, a little grit in the joints, faint dried spills, specks and short heel marks. One texture covers four slabs, so every mark stays small. Keep the joints faint. A first try with dark joints turned the floor into a visible grid.
- The tall plaster fields carry soft grime and sparse mould specks. These textures repeat every metre, so they hold no large stains. The warm coves above the strips stay clean, because grime there read as a blotchy pattern.
- The side table and the ledges below the strips hold settled dust. Two irregular cobwebs hang in the near recess and behind one lamp return. Check `thread` and `silk`.

- One section of the light strip in the third seating bay has died. Its lens is the same milky glass, unlit and blackened at both ends. It gives no light in the bake or in the live lighting. Check `deadlens`.
- Ten small pieces of litter lie at the edges of the room. Seven are sheets of printed flimsiplast, some flat, some curled and some folded. Two are crumpled balls of it, and one is an empty canister. `hideout.py` checks that each piece stays off the open lane and away from the companion positions, chairs, tables, cots, workbench and footlocker. Check `litterfloor`, `curlcorner`, `entrylitter`, `cotlitter` and `canister`.
- A grime map covers the whole room. Dust lies on the floor and gathers along the walls and in the corners. It is worn away from the door to the centre table, around the table, on to the workbench, and to the cots and the companion positions. The feet of the walls are dirty, and dirt has run down the plaster under the light strips, most of all under the dead section.

### The grime map

`grime.py` bakes the map after the lighting, from `grime_frame`, `grime_look`, `grime_paths` and `grime_ledges` in the room job. `grime_plan` in `hideout.py` writes those settings. The map looks straight down on the room at 25 texels per metre. Red is the floor's dust, green the dirt at the feet of the walls, blue the dirt running down a wall, and alpha the height of the ledge it runs from. The map is saved beside each lightmap as `<lightmap>_dirt`, because a resource name holds at most 16 characters.

The map is read by position in the room. The lightmap coordinates could not be used, because on every surface but the floor they look up a light level and not a place. The main shader draws the grime in `odyssey_grime.wesl`. The ray-traced lighting puts the same grime on each triangle's colour, without the fine noise (`Grime::tint` in `material_maps.rs`). Keep the two in step. The probe "a room's grime map darkens a wall's foot and dusts the floor in the ray records" checks the ray-traced side.

## The sunset

The original game treats this module as an indoor area with no sun. The skyline room now declares one, in the `sun` field of its manifest. `SUN` in `taris_city.py` holds its bearing (152 degrees), its height (11 degrees), its colour, the share of haze it raises in the air and how far from the camera that haze reaches. `GLASS` holds the plane of the window glass, and the haze stops there. The view of the city therefore stays clear while beams of light cross the room. Behind a glass plane the dust also scatters light to the side, so the beams show from every angle. This needs ray tracing. A haze share of 9 tinted the left window yellow-green from the entry, so the share is 6.5.

- The engine traces the sunlight through the two windows. The walls, the furniture, the characters and the nearby towers cast its shadows.
- The sun is added in full on top of the room's baked light, because the baked light does not contain it. It goes out when the remaster is switched off.
- A room's own sun takes priority over the area's lights. This module has a very wide lamp that the engine would otherwise mistake for a sun almost overhead.
- The bearing matters. The gap between the nearby towers is open from about 150 to 168 degrees. At other bearings the towers block the light.
- The floor carries a clear coat, which gives it traced reflections. A surface with a baked reflection keeps only 28% of its traced reflection once its roughness passes 0.24, so the pale and dark floor finishes stay below 0.10 metal and get no baked reflection.
- The floor's normal map is exactly flat. The map is compressed, and its smallest step already breaks the reflection of a light strip into specks. The joints are modelled.
- `SATIN` in `finishes.py` lists the paints that carry a softer coat: the drum, both table tops, the ribs, the channels and the pillar.
- The traced shadow has half the screen's resolution. A thin edge that finds no matching shadow sample stays in shade under a room's own sun. Treating it as sunlit left orange dots along the wall seams.

## Upper wall panels

`blender_hideout_panels.py` lays raised panels over the tall fields above the windows and the bays. The original fields were plain. The seams follow the hourglass on the original sheets `lts_bwall02i` and `lts_pwall04`, and the small dark bars follow their stampings. In the bays, the level band of the pattern covers the original change of plane at 4.80 m. Each bar sits between two rows of light samples, because a bar over a row leaves a dark smudge.

## End walls, ribs and ceiling panels

`blender_hideout_ends.py` builds these parts.

- The four low niches replace the original `mesh563`, `mesh565` and `mesh581` to `mesh584`. They keep the original outlines. The upper corner is now a smooth curve.
- The flat wall on each side of the door carries one hourglass seam. Level seams from edge to edge look like drawers there, especially with dark bars on them.
- The dark sheets above the niches and on the deep ribs follow the rails, taper and vents of `lts_pwall04`, like the pillar.
- The ceiling has a border 115 mm deep around a pale centre. The original ceiling was plain, with its brightest light in the same rectangle.
- The low sun stands behind the window wall. Two solid blocks behind each window niche stop sunlight from leaking through the joints. Inspect `workside` and `workchair` after any change.
- A solid `Ceiling block` lies above the ceiling panels. Without it, low sun lights their joints as orange lines one pixel tall, and the lines flicker.
- The cot lamps light the walls beside the cots and the recesses behind them. The original is darker here.

## Bedding and dust sheets

`blender_hideout_cloth.py` shapes the bedding and the dust sheets with Blender's cloth solver. Earlier versions drew the folds with sine waves, which showed up as stripes on the beds.

- Each bed has a fitted sheet, a blanket, a turned-down sheet and a pillow. The order and the full width of the pillow follow the original bed texture. The covers start 3 to 5% too large, and their edges are then tucked in. The spare cloth wrinkles from the tucks.
- The pillow is a closed case under air pressure. Its seams are drawn in by about 5%.
- The dust sheet drops onto the real armchair shape. Two small patches are pressed into the seat. Without them the sheet hangs across the arm and the back, and the clearance check on the seat fails.
- Settled shapes are kept in `kjk-cloth` in the system's temporary folder. The first build takes about two minutes longer than a build that finds them. Changing any input settles the cloth again.
- The original pillow and turned-down sheet are the brightest cloth in the room. Keep `rs_percale` lighter than `rs_drape`.
- Solid blocks stand outside both sleeping recesses. Low sun used to shine through the joint between the end wall and the back.

## Seating wall

- `backrest` in `blender_hideout_wall.py` divides the wall between each bench and its light strip into four panels. The original wall is one plain field, so these seams are an interpretation. The middle pair closes towards a throat, like the panels in the corner niches.
- The panel joints, the joints in the bench top and the outer clips of the light strip share one line. The benches stay flat and bare.
- The seams are 13 mm wide here and 22 mm on the tall walls, because the player stands closer to them. `bar` needs the same `sample` and `gap` as the panel behind it. Otherwise a dark smudge appears around it.
- The curved plaster on this side has the same two joints as the sleeping side.
- Tall solid blocks stand behind the bays and touch the backs of the ribs. Sunlight used to reach the edges of the ribs through the hollow behind the plaster.
- The ledge behind each sloped window panel sits at 0.679 m, below the top of the slope. At 0.750 m its sunlit top showed from the entry as a strip about one pixel tall, and it flickered. A dark skirt closes the wall between the ledge and the window frame.
