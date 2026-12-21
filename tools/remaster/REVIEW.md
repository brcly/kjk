# Endar Spire gameplay review

## Clear hatch walls · 21 December 2026

**Keep.** In the K1 PC hatch study below, Terra found inset indicators
on the leaves and quiet painted walls beside the opening. The added
round socket suggested a second interaction. Leave the stripe uninterrupted
at both ends of the transfer station and at the stores and power entrances.
Keep the standalone service port available for future use.

- Terra compared all four placements and found no holes or residual
  socket shadows. Use the [hatch cameras](reviews/hatch-surrounds.toml)
  to inspect the wall stripe from the aisle and at close range.
  The raised stripe and soft jamb shading remain. Checked eight cameras in
  three states with rays and AO. The exported faces outside each fitting
  matched, including the wing behind the mounting shoe.
- Checked 151 clearances and repeated the station and power walks below
  in isolation. F10 restored the detail groups. A bad object354 count
  in a separate pack correctly fell back to the stock power room.
- At the 1600 × 900 inside camera on the RTX 4070 Ti SUPER, prior and
  revised launches measured p95 3.80 → 3.61 ms, p99 4.39 → 3.81 ms,
  427 → 426 median opaque draws, 1650 → 1687 MiB and four hitches each
  including startup. These short captures include loading.

## Hatch surrounds · both decks · 21 December 2026

**Ready for player review.** Follow the K1 PC route from stores through
power to Carth and the pods. The boarding tubes and the last capsule
have their own round fittings. The ship's pressure doors have two curved
jambs joined by straight tracks. The same assembly links the crossing
and transfer station on the first deck.

- The original views, room survey and `data/routes/k1/endar_spire.route`
  establish the two wall treatments, door travel and approach. Terra's
  original-only review identified three central panes and a diagonal at
  either end of each jamb, facing into the opening. Keep the pale wall
  and wine quadrants at the crossing and pod entrance, the solid wine
  fields against the cupboards, and the quiet deck at the sill. The
  shallow slots are interpreted as wear plates. In 12a replace the old
  end face (object385) where it showed through the return.
- Terra's comparisons caught subdued diagonal glass and a dark wedge at
  the foot. Keep the smooth shoulders, move the diagonals out, lengthen
  the centre group, and carry the pressed corner into the thinner sill.
  Keep the pod aisle clear and use a longer straight header in the first
  casualty passage to clear its upper corners.
- Compared original, prior and revised states with [24 cameras](reviews/hatch-surrounds.toml)
  at 1600 × 900 with rays and AO.
  Checked 178 clearances in 03a, 04a, 10a, 11a and 12a. Also checked the
  shared pieces in 02a, 06b and 08a without replacing those rooms in the
  preview. The pack comparison retained the moving doors and props.
  Negative tests covered misplaced or missing lenses and fallback to
  stock geometry on a mismatched object370. F10 restored the same detail
  groups after switching back.
- Open, cross and return from 82.32/50.72/−90° and 79.92/66.54/−90°
  on end_m01ab and 46.57/49.28/90° on end_m01aa. Wait 2.55 s, use for
  0.14 s, wait 2.52 s, walk forward 3 s, pause 1.12 s and back up 3 s.
  Isolate the walk from Carth's greeting, then verify end_carth001 in
  a separate scripted run. These checks do not cover a full playthrough.
- One short warmed 1080p pod view on an RTX 4070 Ti SUPER with rays
  during background builds measured p95 7.22 → 7.25 ms and p99 8.07 →
  8.03 ms, 262 → 264 median opaque draws and 1703 → 1716 MiB resident.
  Treat this as a spot check.

## Pressure hatches · both decks · 21 December 2026

**Keep for player review.** The K1 ship route in
`data/routes/k1/endar_spire.route` relies on the distinction between
usable, locked and destroyed doors. Terra's original-only review found
the same asymmetric assembly in the cabin, passages, bridge and pod
chamber. View it from the opposite side and the sweep reverses.

- Match the pale pressed wells, four vents, low grille, four pads opposite
  a broad strike plate, small indicators and divided wine shutter. Keep
  the lights inside the existing hatchways. The original opening at the
  bridge shows the shutters separating vertically before the leaves
  withdraw sideways. Keep all six controllers and their travel clearances.
- Terra's comparison found weak relief under bright lamps and too much
  soot around the lower tear. Shade the well bottoms in the moving
  enamel's own UVs. Fold the torn edges back to reveal the ribs. Keep the
  live lens on each failed door. The final review found the new finish
  cleaner and the blast marks simpler than the original.
- The preview comparison found only door surface edits to the room
  meshes across 13 rooms, covering 15 working and five damaged hatches.
  Checked [42 cameras](reviews/hatch-leaves.toml) in original, previous
  and revised graphics with ray tracing and AO. Checked the graphics
  switch in the pod room. Opened and crossed the bridge and power room
  thresholds in isolated gameplay profiles with neutral encounters.
  These two crossings do not verify every campaign lock or trigger.

Review the [hatch cameras](reviews/hatch-leaves.toml) alongside the
two opening sequences.

## Escape pod chamber · 12a · 21 December 2026

**Keep for player review.** K1 PC, end_m01ab. Follow Carth through the
power room hatch, find the one remaining capsule and board. The route
in `data/routes/k1/endar_spire.route`, the room model and the original
views establish the layout. The purpose of individual amber readouts
is uncertain. They remain displays with no new use prompts.

- Terra's original study identified the quiet blue-grey aisle, four
  sloping lanes, transverse ceiling lamps, slim illuminated posts and
  the unusual solid red tongue at the blind end. Preserve the contrast
  between the six-part pale shutter and the three dark, ringed tubes.
- Measured the ramp pitch separately from the curved wall bays.
  Rebuilt the lining, pipe runs, deck, lights, partitions, consoles,
  coupling and sleeves. Preserved the animated mesh08/10 assembly,
  hatch, boarding trigger and walkmesh. Only 12a and its ec_ resources
  changed in the preview pack.
- Terra flagged bright empty tubes, metallic cheeks and a broken
  reflection down the divider. Shortened the overlapping trim, used
  pale rolled panels, darkened the sleeves and quieted the treads.
  The next comparison prompted a softer shutter and support arms
  under the controls. Final verdict was keep. The angled posts still
  cross the displays from some oblique angles, as in the source.
- [35 matched views](reviews/lifeboats.toml) in original, previous and
  revised builds with full RT, plus ten paired third-person frames.
  All 16 clearance checks passed. Tested the live graphics switch in
  both directions and fallback on a deliberately mismatched room.
- Walked the aisle and approached the docked pod in both versions.
  The ramp stops matched. From power, the revised hatch triggered
  end_carth001. The isolated boarding test did not launch the escape
  in either version. Separately, the campaign simulation met 55/55
  goals including end_pod and the transition to tar_m02af, reporting
  one missing script, k_pend_carth11. The full rendered conversation
  through launch remains unverified.
- RTX 4070 Ti SUPER, Vulkan, 1600 × 900, neutral encounters, full RT.
  Original and revised aisle walks measured 3.39/4.09 and 5.61/6.06 ms
  p95/p99, with no hitches. This measures the whole visible scene.
  See the [escape pod cameras](reviews/lifeboats.toml).

## Power room · 11a · 21 December 2026

**Keep for review.** K1 end_m01ab. The route links the stores computer
to the power conduit and the far hatch to Carth. Terra’s original-only
study identified the long, low seating bank, four luminous dividers,
rounded ends and two pairs of narrow overhead feeds. The exact purpose
of the seating is uncertain. Leave the sightline above it clear.

- Rebuilt the ten seat shells and end lamps from the room measurements.
  Retained both offset hatches, three striped frames, eight ceiling
  instruments, six original panes and the live conduit. The last pair
  of panes sits 850 mm farther out. Shortened the other two ceiling
  bays after the seated camera caught lining across the glazing.
- Terra flagged the dark upper lockers, a seam through the end lamp,
  missing blue crosspieces and a boot intersecting the window tread.
  Formed the flutes in the lockers, wrapped a single lens around each
  end and restored the joints. The lower locker recesses and window
  gaskets still read darker than K1. Kept the conductor finish shared
  with the corridors.
- Restored the standard rib at the artist's request. Terra found that
  the red base runs continuously past the boots in K1. The matching
  low and overhead views confirm the straight leg clips into that base
  again. Preserve this overlap and the original pose in this bay.
- [35 matched cameras](reviews/power.toml) cover the original, previous
  and revised room at full RT with ambient occlusion. All 45 clearances
  passed after removing only the separate boot exclusion.
  Terra’s final verdict was keep. Compare the visible knee braces and
  rail with the simpler original seat bases in the low view.
- Walked alongside the seats and back, and through the stores hatch in
  both directions. The pod hatch reached end_carth001 at the same spot
  in both versions. Stopped at the conversation. The overload, combat,
  subsequent passage into the pod room and full campaign remain untested.
- Neutral encounters, third person, Vulkan, RTX 4070 Ti SUPER, full RT,
  1600 × 900. Paired original and revised p95/p99 frame times were
  3.39/3.84 and 4.99/5.58 ms along the bench, 3.42/3.79 and 5.06/5.59 ms
  through the stores hatch. No measured hitches. Process memory reached
  2,180 MiB in the revised sample. These compare the entire visible
  remaster with original art. Only 11a changed from the previous pack.
- Live switching restored all 517 remastered entries. A deliberately
  mismatched object354 count kept the original room visible.

## Standing computer · 10a and 12a · 21 December 2026

**Keep for review.** The original-only Terra study identified the wide,
tapered head, paired blue strips, mirrored elbows and two sockets in
the narrow pedestal. Measured K1 plc_comppnl in the closed rest pose.
The screen is 73 mm off the centre of the casting, leaving space for the
key column. Preserve both animated displays, including the lower amber
strip. The meaning of the repeated wing symbols remains unknown.

- [Twelve matched cameras](reviews/standing-computer.toml) cover the
  security computer and the same fixture beside the pod room feeder.
  Compared original, previous and revised with full RT. After Terra
  flagged bright borders and chunky keys, darkened the metal and set the
  keys below their guards. Final review favoured keeping the wing shape
  and control layout. The grey still leans slightly violet.
- All 53 room clearances passed. Deliberate obstructions at each live
  display failed export. Verified both anchors, live art switching and
  fallback on an altered object297 triangle count. First-person use
  entered end_securitycomp. Pod placement inspected visually only.
- Repeated the 10a window aisle walk through the power room hatch and
  back in third person with neutral encounters. At 1600 × 900 on the
  RTX 4070 Ti SUPER, Vulkan, full RT, sampled p95/p99 were 4.99/5.33 ms
  before and 4.94/5.31 ms after, with no hitches. Mean opaque draws
  were 95.3 and 91.5, process memory 2,180 and 2,142 MiB. The fixture
  increased from 10,128 to 27,512 triangles. These short samples do
  not establish a performance gain. Full campaign remains untested.

## Cargo and stores · 10a · 21 December 2026

**Keep for review.** K1 end_m01ab. The Endar Spire route places parts
and spikes in the footlocker and the security computer beside the hatch
to the power room. Cargo handling at the split table is an inference.
Keep the view between the offset hatches open above its two illuminated
drums. The original-only Terra review identified that silhouette, the
twin feeds, the broad striped arches and the blue terminal as landmarks.

- The measured 04a shell fits the translated 10a layout. Keep the flat
  entry crown, six live panes, four recessed banks of three controls,
  eight ceiling instruments and seven cases. Keep the casualty clear of
  the window-side load. The locker and terminal retain their game anchors.
- Terra requested a revision after the first comparison. Returned the
  terminal to a solid tread, rolled the wing into the last reveal,
  removed competing hatch downlights and softened the illumination.
  The final comparison favoured keeping the open sightline and split
  surface. The worktop still reads brighter and the arches pinker than
  stock. Check the leaf finish and burgundy at the entrance before
  adjusting local reflectance.
- [38 matched cameras](reviews/stores.toml) in original, previous and
  revised modes, plus 18 paired third-person frames. All 45 clearances
  passed. A header intrusion failed the last pane check during fitting.
  Changing the expected triangle count of object297 restored the original
  room. Timed live toggles hid and restored the art. Only 10a and its
  texture entries changed in the combined preview.
- Walked the locker aisle from 09a for 7.37 seconds and back. From
  beside the table walked 3.18 seconds to the 11a hatch, opened it,
  walked 2.55 seconds through and retraced the path. Both tests started
  with 4.5 seconds idle. Separate use tests opened container 16 and
  started end_securitycomp. Isolated profile, neutral encounters.
  Combat, inventory transfer and the campaign outcome remain untested.
- Independent launches, RTX 4070 Ti SUPER, Vulkan, full RT, 1600 × 900.
  Worst sampled post-load p95 and p99 rose from 3.57 and 4.25 ms to
  5.11 and 5.50 ms. Peak sampled process memory rose from 1,379 to
  2,183 MiB. Mean opaque draws rose from 69.0–69.9 to 95.1–95.4.
  No hitches in the sampled intervals. The baseline disables the
  whole art pack, so these figures include adjacent rooms.
- Free camera via `context/remaster/passage/preview.sh fly cargo`.

## Starboard passage · 09a · 21 December 2026

**Keep for review.** K1 end_m01ab. From the relay entrance, the route
passes the communicator encounter and turns towards stores at the branch.
The straight run ends at the damaged shutter. Preserve the open sightline
and elbow room for both encounters. On a normal watch this passage
connects pressure compartments. The cause of the light failure is inferred.

Terra's original review picked out the pale rolled walls, wine band, bright
upright lamps, grouped overhead pipes and asymmetric amber stretch. The
source mesh has 22 upright lamps on object1340. Object10 loses the east
overhead light and the two side strips stop at different ribs. Keep the
uprights lit there. Retain object11's impacts. Remove the extra cabinets
and yellow route lights. In two comparisons the deck still looked too
evenly lit. Reduce the bounce beneath the failed rail. Terra's last review
favoured keeping the new sweep. The overhead tubes still read darker than
the original. Check them at the bend and looking up at the junction.

- [38 matched cameras](reviews/starboard-passage.toml) across original,
  previous and revised, full RT at 1600 × 900. All 114 views traced.
  The same views report 2,143,228 traced room triangles, down from
  2,390,498 in the previous preview. Only 09a and 57 of its texture
  entries changed in the combined preview.
- All 61 clearance checks passed. The fallen soldiers stay in their
  original poses. Ease the curb, grate and liner together. The arm on the
  inside turn lies over the grate clear of the lip. Removing the easing
  reproduced the boot obstruction. The sentry, three shutter openings
  and 22 lamp sightlines have separate checks.
- Verified the live switch in both directions with timed cues. An altered
  source triangle count for object1340 triggered the original room fallback.
  Walked the bend, dim stretch and stores threshold in an isolated profile
  with hostile encounters disabled. Compared 18 third-person frames.
  Campaign scripting and combat remain untested.
- RTX 4070 Ti SUPER, Vulkan, full RT, 1600 × 900. Worst sampled post-load
  p95 and p99 rose from 2.76 and 3.04 ms in the original to 4.38 and
  4.85 ms in the remaster. Peak sampled process memory rose from 1,351
  to 2,171 MiB. No hitches in the three measured intervals.
- Free camera via `context/remaster/passage/preview.sh fly starboard`.
  The view through the working hatch still shows the previous stores pass.

## Aft pressure passage · 08b · 21 December 2026

**Keep for review.** K1 end_m01aa. The passage leads from the relay room
to a damaged, sealed hatch. Keep the crew route legible from both ends.
Terra's original views show two recessed lamps on each wall, pale panels
beneath the light strip, two exposed ceiling grilles and two skewed red
sheets on the deck. The sheets fit the openings, so we treated them as
fallen service covers. Their creases follow the original walkmesh.

The first comparison revealed two controls at the damaged hatch. The new
bezel now seats the original live amber indicator on both faces. Terra
confirmed the single light at an angle. Look again at the near sheet's
bright folded edge and the cooler, more even light in the final views.
The shared damaged hatch authoring fix will carry through on later
rebuilds. This preview changes only 08b and twelve texture entries.

- [24 matched cameras](reviews/aft-link.toml) across original, previous
  and current at 1600 × 900 with full ray tracing. All 72 views traced.
  The new passage adds 25,478 visible triangles over the previous pass.
- All ten clearance checks passed. Across 726 samples on sloping walkmesh
  faces the sheet tops sit 3.57–6.96 mm above the walking surface.
  Moving a rib into a light failed the clearance check. A mismatched
  source mesh triggered the original room fallback.
- Walked from the relay side over the sheets and back in a neutral test
  profile with the normally fixed door07 unlocked for this test only.
  Compared 13 timed views. Campaign progression remains untested.
- RTX 4070 Ti SUPER, Vulkan, full RT, 1600 × 900. Worst sampled post-load
  frame times rose from 3.74/4.68 ms to 5.91/7.03 ms at p95/p99 from
  original to remastered. Peak sampled memory for the whole preview rose
  from 1,895 to 3,960 MB. No post-load hitches recorded.
- Local free camera via `context/remaster/passage/preview.sh fly aft`.
  F10 switches between the original and remastered room.

## Relay room · 08a · 21 December 2026

**Keep for review.** K1 end_m01aa. During evacuation, the offset hatches
lead around the low island and the short bay opens onto the side passage.
On a normal watch, two operators can read the end repeaters across the
desk and reach the angled controls from either aisle. The precise signals
and traces are inferred. The animated centre signal stays on object81.

- **Original.** Terra identified the rounded split end, narrow spine,
  octagonal amber bank and fallen crew beside a lit grate. The reverse
  camera and source mesh confirm a second bank of four. Preserve all
  three feeds, six operator panels, four overhead registers, the missing
  arch leg at the side hatch and the interruptions in object1187's pads.
- **Comparison.** The first paired review found the side passage too
  square and the live display hard to read. Follow object303 around the
  sloped cabinet end and pick out the signal with an amber bezel. Close
  both returns behind the repeaters. Terra's final review found no
  blocking intersections. The display graphics, hatch trim and contrast
  of the live signal still differ. Compare the brighter wall lighting and
  lighter wear with the original before carrying those choices forward.
- **Verification.** [28 cameras](reviews/relay.toml), original, prior and
  revised at 1600 × 900 with full RT. Fresh Blender export passed nine
  clearance tests. Moving the desk 36 cm east failed the aisle check.
  Changing object82 to 17 triangles in a separate test pack kept stock
  08a and loaded the other rooms. The live toggle at 960 × 540 took 17
  near groups to zero and back. Only 08a and its h8_ maps changed.
- **Walk.** Neutral profile with entrance unlocked, third person, Vulkan,
  RTX 4070 Ti SUPER, 1600 × 900 enhanced full RT. Walk from 08c past the
  desk to the far bank and back. Largest sampled position delta 12.2 cm,
  same endpoint. Worst sampled post-load p95 went from 4.63 to 6.64 ms,
  peak footprint from 2061 to 3906 MB with the whole preview enabled.
  No recorded post-load hitches. Story locks, combat, and the side and
  far exits in campaign remain unverified.

## Forward pressure passage · 08c · 21 December 2026

**Keep for review.** K1, end_m01aa, between the bridge and relay during
the evacuation. Treat this as a crew transit space with overhead maintenance
access. Its precise pressure function is inferred. Keep the centre empty
and the next shutter visible. The bridge retains door 15. Door 19 stays
interactive on the relay side. No change to either story lock.

- **Hull and light.** Terra's original-only review found two red ribs
  and white lozenges per side. Object1155 confirms the lamp span. The
  previous single frame bisected the compartment. Each new pair follows
  the curved pressed liners down to the drain. The cool waist lights run
  between ribs without interrupting the burgundy belt.
- **Ceiling.** Replace the old red field on plane08 with the shared
  canopy. Keep the quiet central panel between two recessed pipe wells
  and the divided white runners. The deck uses the approach grates and
  continuous roundel stamping.
- **Hatches.** Keep the handed door faces and segmented lights within
  the throat. The overhead views resolve object3180's 42 triangles as
  four clipped treads at the bridge and three at the relay. The missing
  near left pad stays absent. Terra's independent comparison found both
  thresholds seated and the silhouettes intact. The revised light bands
  are stronger and the rims darker than the original. Keep for now.
- **Verification.** [24 matched cameras](reviews/forward-link.toml),
  original, previous and revised, full RT. Clean Blender export and all
  seven clearances passed. Moving a frame 49 cm into the east light
  failed the guard. Changing object94 to 425 triangles in an isolated
  pack retained the original 08c and loaded the other rooms. Timed
  visibility cues at 960 × 540 returned 32 near groups to zero and back
  to 32. Full room RT geometry increased by 8,128 triangles over the
  previous preview. Only the 08c room and its hc_ maps changed.
- **Gameplay.** Separate uncapped third-person launches on a 4070 Ti
  SUPER, Vulkan, 1600 × 900, enhanced full RT. The neutral test profile
  opened the relay hatch and returned through it. A further isolated
  fixture unlocked door 15 for a continuous bridge to relay round trip.
  Both versions reached y=122.25 m and returned to (39.55, 137.24).
  Intermediate samples differed by up to 0.35 m. No campaign or combat
  check. Highest sampled post-load p95/p99 on the continuous walk were
  5.55/6.24 ms original and 6.78/8.05 ms revised, zero recorded post-load
  hitches. Peak sampled median opaque draws 149/320, residency 2058/3934 MB,
  initial maximum frame 1085/2159 ms. These compare the full preview
  against the original, covering much more than the cost of this room.
- **Evidence.** Local `context/artifacts/2026-12-21-starboard-link/`
  contains `final/passage.html`, the captures, logs and `inputs.json`.

## Bridge walkthrough · 06a to 07a · 21 December 2026

**Keep the current art.** Terra's source review identified the amber chart
opposite the command desk, the arch framing the sunken helm and the paired
seats against dark glass as the key reads. The independent comparison kept
that composition and found the controls and panel depth clearer. The fine
lines across the pilot view are the intended glazing fractures. The quiet
blue quarters and the busier bridge share recessed lamps, pale ribs and
burgundy trim. The bridge window highlights are more uniform and the
centre ceiling still has less surface variation than the quarters. Keep
these as polish candidates. No obvious new gaps or clipping in this pass.
The room retains 50 of 74 surveyed mesh entries, including shared surfaces
and the chart and glass rigs. This is a visual review, not a full rebuild.

- Compared 62 bridge and approach views and five quarters references at
  matched poses with room art off/on, enhanced lighting and ray tracing
  at 1600×900. Checked both aisles in third person with another 23 and 16
  timed pairs. The landing hatch opened, both routes reached the bow and
  each route ended at the same position in both builds. Intermediate
  samples differ by up to 0.46 m. Starting at x=37.58 hit the transverse
  desk in both builds. The clear lane starts at x=38.21 in the tested run.
- All 307 placement clearances passed. A temporary chair across the bow
  sightline failed as expected. No post-load hitches in sampled windows.
  On the landing route the highest sampled post-load p95 rose from 5.91
  to 7.53 ms and peak reported residency from 1950 to 3932 MB. The first
  window's maximum frame rose from 436 to 2219 ms on the RTX 4070 Ti SUPER.
- Staged play only. The onward hatch was locked in the staged checks.
  Campaign progression and live combat remain unverified.
- Local evidence in `context/artifacts/2026-12-21-bridge-walkthrough/`
  includes `final/walkthrough.html`, `cameras.toml` and `inputs.json`.

## Bridge hatches · 06a and 07a · 21 December 2026

**Keep for review.** The approach owns end_door08 and the bridge owns
end_door15. In K1 the pair frames the command gallery during the attack.
Terra's original-only inventory identified mirrored burgundy shutters,
pale recessed fields with shaded returns, small amber indicators, dark
grilles and segmented cool lamps. The chamber is dim enough to read the
rim at a distance. Preserve the control height and unequal leaves.

The previous bridge finish put plain pearl on the flatter passage kit.
Reuse the quarters' pressed leaves, including the unequal lower web,
arched upper field, recessed vent bank and sliding tongue. Keep all six
original moving nodes and both local face orientations. Project contact
from the actual well bottoms onto the enamel in rest space. The bevel
drops 22 mm. The contact follows each moving leaf. Leave the existing
jamb lights, probes, surrounding walls and gameplay alone.

Terra's first comparison flagged the smooth metal, missing small hardware,
dark grille and bright reverse side. Narrowed the contact shading, softened
the reverse finish, widened the lone strike, restored catches and pale
grille vanes, then reduced the mottling after an arm's-length check.
Terra's final comparison kept both silhouettes and found no obvious gaps.
The rim and sill are heavier than K1. The shallow relief relies on shading
when viewed along the leaf. The upper crown and shutter still read darker
than the original. Check these in the campaign, especially the exit.

Use [the camera plan](reviews/bridge-hatches.toml) for 28 views. Checked
84 full RT captures at 1600 × 900 across original, previous and revised
in context/artifacts/2026-12-21-bridge-hatch-depth/final/hatches.html.
For landing_close, mean 8-bit Rec.709 luma over the lower inner field
(466,592)–(595,716) was 136 / 127 / 129. At the outer edge
(127,604)–(211,691) it was 53 / 107 / 66. The shutter patch
(934,575)–(1010,646) read 100 / 25 / 48. The stronger separation
from the edge is intentional.

Both rooms passed 307 combined clearance checks. Reopened Bridge.blend
and compared all 12 exports within 0.000002 per component. Rejected a
conflicting binding. Only 06a and 07a and their hatch materials changed
in the pack. Moving geometry per door went from 94,544 to 73,488
triangles, with 32 to 38 surface groups before packing. Static bridge
detail remains 667,371 base and 902,017 full triangles.

RTX 4070 Ti SUPER, Vulkan, full RT, 1920 × 1080. Single three-second
warm samples in separate launches. No sampled hitches. Peak sampled
footprint and residency 3,228 → 3,264 MB. Variance limits conclusions
about speed. Timing dumps preceded render readback warnings at shutdown.

| View | Previous p95 / p99 ms | Revised p95 / p99 ms | Median opaque draws |
| --- | --- | --- | --- |
| entry | 7.61 / 7.95 | 7.49 / 8.11 | 141 → 141 |
| landing_wall | 7.20 / 7.40 | 7.23 / 8.03 | 346 → 365 |
| far_wall | 6.60 / 7.06 | 6.26 / 6.63 | 359 → 365 |
| sill | 7.54 / 7.72 | 6.98 / 7.37 | 336 → 355 |
| approach | 6.49 / 6.69 | 6.03 / 6.33 | 218 → 224 |
| return_walk | 9.41 / 9.87 | 8.89 / 9.18 | 470 → 495 |

In staged third person at 1600 × 900 the landing door opened, the player
crossed and returned, and the exit stayed closed for both art states.
Tested the exit from the bridge on the geometry pass and the opposite
side on the final finish. The two builds share identical room geometry.
Exit motion remains unverified. Both final routes matched original player
positions at every sample, with no idle drift. Peak sampled footprint
3,990 MB, load spikes up to 2.10 s and no sampled post-load hitches on
the two final routes. During the earlier concurrent bake the helm and
exit runs each had a post-load hitch. Two live off/on cycles at the
landing restored 1,434 remastered surfaces without streaming failures.

## Command bridge · 07a · lighting and atmosphere · 21 December 2026

**Keep for review.** K1 end_m01aa under attack. Extended the bridge survey,
the 20 December light study and the helm walkthrough. This is a Republic
watch crew's working deck. From the landing hatch the amber chart draws
the eye before the arch frames the crew and the flight stations. Preserve
the uneven light at the desks, the dark tread paths, the overhead orange
pair and warm cream recess below a cool upper deck. Terra's original-only
review also identified near-silhouettes at the bow, a muted olive return
beside the chart, pale window edges and very little spill from many displays.
The source images establish the appearance. How much light each instrument
contributes is an interpretation.

The quarters' bunk shadows and recessed arch lights are the benchmark for
local contrast. Keep the bridge's own cool daylight and sharper chart
contrast. Reduced orange spill at the gallery, shaded the transverse desk,
and shaped the return along both sets of arch lamps, the underside of the
burgundy beam and the deck. Narrowed the scattering above the chart and
kept the view down the centre clear. Adjusted the reflected light sampled
by moving models near the glazing and jambs. No changes to the geometry,
animation, interactions, Taris, or the deck outside the bridge.

The first independent comparison kept the chart and command axis but
flagged a bright line competing with the planet and crew. The pale sleeve
and additive reflection overlapped. Reduced the reflection at the seal
and let it spread farther into the five panes. Rebuilt just orb_helm.
The existing fractures remain. Central 956 × 96 pixel patches matched
exactly on all five panels. The projected daylight is a fixed estimate
and the animated exterior differs between captures.

Rec.709 luma of matching 1600 × 900 screenshot patches, 8-bit RGB. Sampled
the top rim in pilot_light every two pixels from y=126 to 184 across x=550
to 679. Its peak fell from 238 to 224 against 206 in K1. At y=154 it
rose from 28 to 75 against 50. Check the edge in motion.

| View and crop | Original | Previous | Revised |
| --- | ---: | ---: | ---: |
| entry ceiling (630,15)–(830,165) | 53 | 63 | 55 |
| wing_light desk (891,562)–(1097,775) | 38 | 66 | 50 |
| lights beam (298,89)–(1090,275) | 56 | 35 | 41 |
| return_walk aisle (710,701)–(1120,867) | 34 | 29 | 34 |

Terra's final comparison kept the revised rim and chart hierarchy. The
window edge remains defined in pilot_light, and the crew, work surfaces
and well remain legible. The end hatches remain legible. The moving leaves still lack the broad
white central reflection of the original on the bridge side. The lit
passage is brighter in the reverse view. Treat this as a separate material
and probe issue. Avoid lifting the whole gallery to compensate.

Checked 50 matched cameras in KJK with room art off, the previous pack
and the revision, including greyscale and the reverse journey. See
context/artifacts/2026-12-21-bridge-atmosphere/final/lighting.html.
All 295 clearances passed and a deliberately oversized air pocket failed.
59 emitting areas, 18 bounce samples and 7 local air volumes. Mesh inputs
unchanged. Optimized triangles 667,099 → 667,371 base and 901,675 → 902,017
full with 56 streamed groups. Pack changes limited to 07a, h7 gloss, satin,
ambient air and the bridge pane atlas.

Full RT on RTX 4070 Ti SUPER at 1920 × 1080, one warm sample per view
in independent launches. Frame p95 / p99 in ms. Peak sampled footprint
and residency 3,181 → 3,125 MB. No sampled hitches. Render statistics
readback warnings at shutdown followed the dumps.

| View | Previous | Revised | Median opaque draws |
| --- | --- | --- | --- |
| entry | 7.72 / 8.02 | 7.96 / 8.56 | 141 → 141 |
| chart_light | 7.81 / 8.03 | 8.00 / 8.54 | 142 → 142 |
| wing_light | 7.63 / 7.83 | 7.65 / 7.89 | 130 → 130 |
| through | 8.26 / 8.47 | 8.43 / 8.60 | 110 → 110 |
| helm | 8.04 / 8.18 | 8.50 / 9.35 | 108 → 109 |
| return_walk | 9.21 / 9.42 | 9.50 / 9.64 | 470 → 470 |

Staged third person, full RT at 1600 × 900. Used the landing hatch and
walked three seconds each way, seven each way through the chart gallery
and four each way at the helm. Same endpoints as original on all three
routes. Mid-walk samples differed by up to 18 cm in the gallery. No idle
camera drift in the revised runs. Peak sampled footprint and residency
4,010 MB, peak median opaque draws 235. Load spikes to 2.12 s. No sampled
hitches after loading, worst subsequent p95 / p99 7.44 / 7.83 ms. Two
off/on cycles at 960 × 540 restored 1,422 parts and traced geometry. These
checks did not cover a full campaign run.

## Command bridge · 07a · recessed command well · 21 December 2026

**Keep for review.** K1 end_m01aa during the boarding. Terra's original
review identified two in-line chairs facing opposite ends, a flush open
rim, continuous side banks, pale controls and stacked amber displays
above the projecting aft desk. No clear access fitting is visible in the
original. Preserve the positions and the narrow opening between the
chairs. Screen functions remain uncertain.

Two tread plates with grip strips and a low handhold sit on a separate
frame behind the aft seat. This is an inferred crew fitting. No use action,
collision or walkmesh edits. The lower console keys now use plain enamel
so hull seams no longer run across the switches. Added finger ridges to
the ten long aft keys and separate dark spindles and caps to the dials.
The existing screens, lights and two control layouts remain in place.

Terra's comparison found the arrangement intact and the steps grounded.
The chair and steps obscure some of the side banks from inside the gap.
The aft tray still hides the lowest end displays when seated. The new
frame alone cleared 29 test rays per seat to the end and side banks.
This checks added obstruction only. Entry, turning, reach and animated
use in the confined space remain unverified. See landing_port, step_grip,
step_side, watch_clear, aft_eye, bow_eye, watch_table and watch_below.
New views are in reviews/bridge-well.toml. Local comparison gallery in
context/artifacts/2026-12-21-bridge-well-access/final/well.html.

Lowered the grip after the hand check caught the seat. Shortened both
lower brackets after a triangle test found contact with the flared back.
The revised frame clears the aft chair. Added five protected spaces.
The former bracket fails bracket_port and lifting the assembly 20 mm
fails well_lower_step. All 295 checks passed, 46 placements and 24 cuts.
All 30 access parts closed with positive volume. Reopened both Blender
files and repeated 11 exports within 0.000002. Only CommandWell and
WatchHelm differed from the previous assets. Pack changes confined to
07a and its gloss, satin and ambient air maps. Checked 48 matched views
in each of original, previous and revised at 1600 × 900 with full RT.

Base triangles 661,443 → 667,099, full 895,267 → 901,675, streamed groups
57 → 56. Full RT, 1920 × 1080, RTX 4070 Ti SUPER, one warm sample per
view in separate runs. Frame p95 / p99 in ms, no sampled hitches. Peak
sampled footprint and residency 3,194 → 3,144 MB.

| View | Previous | Revised | Median opaque draws |
| --- | --- | --- | --- |
| watch_clear | 7.67 / 8.21 | 7.52 / 8.10 | 67 → 66 |
| down_port | 8.02 / 8.38 | 8.13 / 8.40 | 83 → 82 |
| aft_eye | 7.46 / 7.64 | 7.61 / 7.82 | 321 → 321 |
| bow_eye | 6.67 / 6.87 | 6.98 / 7.18 | 67 → 67 |
| helm | 8.06 / 8.21 | 8.14 / 8.49 | 109 → 108 |
| return_walk | 9.35 / 9.57 | 9.31 / 9.59 | 471 → 470 |

Staged third person at 1600 × 900 against previous original-game walks.
Matching hatch and helm endpoints, 38 mm difference mid-walk at the helm,
idle camera drift below .001 units. Load spikes up to 2.06 s, no sampled
hitches after load. Worst post-load p95 / p99 6.90 / 7.79 ms. Two off/on
cycles at 960 × 540 restored 1,422 parts and traced geometry. No campaign run.

## Command bridge · 07a · watch chairs and instruments · 21 December 2026

**Keep for review.** K1 end_m01aa during the boarding. Continue the
Republic watch station study above Taris. The player passes the amber
chart and the well on the way to the pilots. Keep the paired sightlines,
clear aisles and pale resting space between the slide banks. Terra's
original-only review picked out the slim dark shell with two ivory back
fields, divided seat, blue front strip, mirrored pilot boards, tiny grouped
signals and the narrow shared register. See seat_skin, seat_helm, helm_tabs,
bank_port_keys and watch_stern. The little markings are too small to read
as labels. Interpreting them as latches, switches and travel stops is an
art decision. The original screens, seat indicators and interactions remain.

Formed shallow rolled recesses, four ribs under each latch, two tabs on
the front cover and a broad pressed step on the rear. Carried them onto
both low chairs with the dark forward insert retained. Split the signal
tracks, restored three upright slots and the two uneven sets of transverse
keys, and separated the small switches beside the port register. Moved
the slide stops clear of the canted housing after a rejected fit. Changed
the upper desk keys from panel stock to plain enamel after bank_port_keys
showed seams across individual switches. Ended the guide above the paired
signals on the narrow course boards. No changes to the lower control tray.

Terra's independent comparison kept the silhouettes, split covers, dominant
amber displays and leg space. The pressings read softer, the pedestal is
lighter and the physical sliders look larger than the original painted
marks. Recheck their scale before further changes. The measured camera
poses match despite lighting differences. Compared 43 views per build at
1600 × 900 across original, previous and revised, with RT and AO. Tested
24 selected views on both baselines and the split slider in Chromium at
`context/artifacts/2026-12-21-bridge-instruments/final/stations.html`.

46 placements, 24 cuts and 290 clearances. Raising a chart chair by 55 mm
failed the status strip check. Reopened BridgeWatch, verified 138 sealed
insert, rib and fixing meshes and re-exported all seven collections within
2e-6. WatchHelm matched the previous library. The pilot head volume centres
had clear paths to a 5 × 5 grid across each tube opening against WatchFlight,
WatchRails and BridgeLinings. The trim handles sit 481–518 mm forward of
those centres and within 300 mm laterally. These are static measurements.
Animated hand reach, entry into the lower well and a campaign run remain
unverified. Only the bridge and h7 gloss, satin and ambient air changed.

Base triangles 582,071 → 661,443, full detail 865,407 → 895,267, streamed
groups 69 → 57. Full RT at 1920 × 1080 on RTX 4070 Ti SUPER, separate
launches, one warm sample per view. Frame p95 / p99 in ms. No sampled
hitches. Peak footprint and residency 3,232 → 3,173 MB. Statistics readback
warnings at shutdown followed the timing dumps.

| View | Previous | Revised | Median opaque draws |
| --- | --- | --- | --- |
| seat_skin | 6.67 / 6.85 | 6.63 / 7.01 | 305 → 300 |
| helm_tabs | 5.27 / 5.51 | 5.24 / 5.56 | 56 → 54 |
| helm_left | 4.79 / 5.00 | 4.83 / 5.13 | 57 → 55 |
| bank_port_keys | 4.78 / 4.98 | 4.92 / 5.12 | 75 → 73 |
| helm | 7.35 / 7.70 | 7.37 / 7.71 | 113 → 109 |
| return_walk | 8.35 / 8.74 | 8.45 / 8.70 | 482 → 471 |

Staged third person at 1600 × 900 against the original-game runs. Walk
four seconds each way at the helm and three each way after using the
landing hatch. Positions agreed at the endpoints, within 5 mm mid-walk.
Idle camera drift below .001 units. Load spikes to 2.05 s, no subsequent
sampled hitches. Worst post-load p95 / p99 6.35 / 7.01 ms. Two off/on
cycles at 960 × 540 restored 1,423 parts and the RT geometry.

## Command bridge · 07a · aft hatch linings · 21 December 2026

K1 end_m01aa during the boarding. Terra's original-only read identified
a continuous cool pale strip, fine vertical seams, shallow rounded fields,
alternating slots and stepped joints. The dark upper corners could be
shadows. Kept the finish intact and left the light falloff to the room.
The interpretation of the small slots as captive tabs is tentative.

Rebuilt the sixteen header and fifteen return plates in GalleryReturns.
Kept the unequal sides, pipe recesses and red casting around the moving
hatches. The stepped joint is 5 mm deep and the curved pressings drop
13 mm. The first build filled the reflected joint over the split fields.
Corrected its winding and added a mesh generation check for filled cuts.
All 31 plates reopened in Blender as closed, consistently wound solids
with positive volume and no zero-area triangles. Re-export agreed within
2e-6. The four other assemblies matched the previous library to the same
tolerance. 46 placements, 24 cuts, 290 clearances. Only 07a and its satin
and gloss resources changed in the preview.

Terra's paired review found the alternating details and silhouette intact
and no obvious gaps in the four views. Relief reads shallow and the landing
return is lighter and more mottled than in K1. Dark corners limit comparison.
Matched 24 views in each of original, previous and revised at 1600 × 900
with RT and AO. Tested both comparisons and the slider in Chromium on
all 13 selected views in
`context/artifacts/2026-12-21-bridge-jambs/final/hatches.html`.

Base triangles 571,863 → 582,071 and full detail 856,011 → 865,407.
68 → 69 streamed groups. RTX 4070 Ti SUPER at 1920 × 1080 with full RT,
one warm sample per view. Frame p95 / p99 in ms. No sampled hitches.
Peak footprint and residency 3,178 → 3,202 MB. The revised benchmark
logged a statistics readback warning at shutdown after collecting timings.

| View | Previous | Revised | Median opaque draws |
| --- | --- | --- | --- |
| entry | 6.72 / 7.10 | 6.99 / 7.46 | 152 → 153 |
| sill | 6.36 / 6.57 | 6.77 / 7.56 | 336 → 337 |
| hatch | 5.55 / 5.72 | 5.65 / 5.95 | 360 → 360 |
| lintel | 5.52 / 5.72 | 5.46 / 5.66 | 345 → 346 |
| exit | 5.11 / 5.34 | 5.19 / 5.45 | 385 → 387 |
| far_wall | 5.41 / 5.60 | 5.46 / 5.57 | 360 → 361 |

Staged third-person tests against the previous original-game baselines
at 1600 × 900. Landing hatch opened, crossed and returned with matching
positions. The helm route differed by 34 mm mid-walk and matched at the
stop and return. Initial loads hit 2.09 s on the helm and 2.01 s at the
hatch. No subsequent sampled hitches. Two live off/on cycles at 960 × 540
restored all 1,434 remastered parts and the RT geometry.
Checked the landing hatch from the bridge with the door open. The exit
remained closed on use in the staged scene, so its open state and the
full campaign transition are unverified.

## Command bridge · 07a · whole-room review against quarters · 21 December 2026

**Revise the hatch surrounds first.** Reviewed the active lighting build
during the K1 boarding. Terra's original-only inspection identified the
off-centre amber chart at entry, continuous side desks under the glass,
sunken watch stations and long cool service runs. The crew need clear
routes between the hatches, screens and helm. The separate paired review
found the most visible drift at the aft wall. The bridge and sleeping
quarters can share the same construction quality while preserving the
different lighting, duties and proportions in K1.

- Compare landing_wall, far_wall, lintel and far_lintel against the cabin
  exit. Both headers still have eight panels. In gallery() in
  blender_bridge_fittings.py the 79 mm clipped corners, individual catches
  and exposed backing break the band into blocks. The original has fine
  pressed outlines on a continuous return. Preserve the panel rhythm,
  unequal jambs and pipe bays. Check the upper corners separately for
  missing shading or damage before interpreting the dark marks.
- Keep the curved windows, inset rib lights, ceiling service channels,
  split tread runs and chart lighting. See bank_corner, rib_pair,
  roof_under, return_walk and entry. The asymmetry and the quiet deck
  give the bridge its own identity.
- Compare helm_tabs and bank_port_keys for the loss of fine instrument
  divisions. Keep the physical switches. At seat_skin preserve the slim
  cream inserts and front indicators. A subtle edge between surfaces
  could help at close range. The casualty beside the pilot base appears
  clear in seat_return. This is a visual check of one pose.
- The aft controls visible in watch_stern are hidden by the solid tray
  from well_under. Check this from the operator's eye before adding
  anything underneath. Access down into the well remains unverified.

Screened the 335 existing remastered views at thumbnail size. Added 16
[close views](reviews/bridge-audit.toml) and recaptured 35 [quarters
views](reviews/quarters-overview.toml) off then on. Matched all 386
camera pairs at 1600 × 900 with RT and AO. Tested the 15 comparisons in
`context/artifacts/2026-12-21-bridge-review/review.html` in Chromium.
The local pack matches the lighting pass below. Its staged movement and
performance results still apply. This review changed no runtime art.

## Command bridge · 07a · lighting after the rebuild · 20 December 2026

K1 end_m01aa during the boarding. Reused the shipped room survey, bridge
study, previous deck captures and staged hatch and helm routes. The
Republic watch crew need to be able to cross from either hatch, read a
chart, consult the lower station and look out past the pilot displays.
The light should preserve the urgency of the encounter and the view of
the crew between the banks. Terra's original-only review picked out the
asymmetric amber chart and white desk at entry, the colder paired wings
beyond the illuminated ribs and the warm recess below the sightline.
Protect the dark burgundy pads and the negative space between the lamps.

The old fill left an even blue cast over the forward machinery. Added a
pair of narrow light samples to each of the five window reveals and a
broad return inside the forward and port bank glazing. The latter is a
fixed estimate of the bright limb over a sweep of the exterior. The lit
part of the glass moves with the sky, so the match is approximate. Each
sample faces into the room and sits inside the clear sleeve. The bake
casts against the frames, chairs and desk tops. Rebalanced the amber
screen return, reduced the overhead wash and confined scattering to the
chart optics, arches and side instruments. Preserved the clear centreline.
No new runtime lights, changes to the exterior, gameplay or animations.

**Keep for player review.** Terra flagged yellow spill above and below the
charts in the first bake. Reduced its power and falloff locally. At entry,
mean luma on the ceiling patch (630,15)–(830,165) measured 53 original,
81 previous, 86 first bake and 61 final. The adjacent deck patch
(420,700)–(650,890) measured 23, 27, 29 and 24. Values are Rec.709
weights on 8-bit screenshot RGB, useful for comparing the same crop.
The final independent comparison kept the chart-led approach and the
cool arches framing the amber controls. The gallery ceiling remains a
little warmer than K1. The hairline on port_bank matches the existing
crack in the prior glass. Checked the route and reverse in greyscale.

59 emitting areas, 46 placements, 24 cuts and 290 clearance checks.
Checked the 12 new areas against both ends of the exported sleeves and
rejected an emitter outside the room. Only 07a and h7 gloss, satin and
ambient air resources changed in the packed preview. Base triangles
572,107 → 571,863 and full detail 855,649 → 856,011 after reduction,
still 68 groups. Verified 335 matched views at 1600 × 900 with RT and AO
in separate launches, reusing the original and previous deck captures.
Exercised all 28 views with both baselines and the split control in
Chromium at `context/artifacts/2026-12-20-bridge-light/final/light.html`.

Full RT at 1920 × 1080, RTX 4070 Ti SUPER, one warm sample per view.
Frame p95 / p99 in ms. No sampled hitches. Peak footprint and resident
memory 3,147 → 3,193 MB. Both launches reported a render statistics
readback warning after quit. Timing dumps completed before shutdown.

| View | Previous | Revised | Median opaque draws, both |
| --- | --- | --- | --- |
| entry | 6.94 / 7.41 | 6.95 / 7.19 | 152 |
| chart_light | 7.04 / 7.23 | 7.08 / 7.44 | 153 |
| wing_light | 6.80 / 7.00 | 6.86 / 7.07 | 140 |
| through | 7.54 / 7.89 | 7.53 / 7.70 | 115 |
| helm | 7.27 / 7.65 | 7.28 / 7.48 | 112 |
| return_walk | 8.22 / 8.63 | 8.23 / 8.63 | 481 |

In staged third-person play with full RT at 1600 × 900, opened the
landing hatch and walked three seconds each way through it. Walked four
seconds each way beside the well. Aisle midpoint differed by 8 mm from
the previous original capture, turnaround and stop positions matched
and idle drift stayed below .001 camera units. Post-load p95 / p99
peaked at 6.71 / 8.27 ms at the hatch and 6.06 / 6.73 ms along the
aisle, with no recorded hitches after load. Initial frames reached
2.09 s remastered and .49 s original. Peak footprint and resident memory
were 3,936 MB and 1,857 MB respectively, peak median opaque draws 247
and 131. Two live graphics cycles at 960 × 540 restored 1,433 remastered
draws with no failed groups. These staged tests do not verify the full
campaign, companion behaviour or the scripted departure.

## Command bridge · 07a · deck and treads · 20 December 2026

K1 end_m01aa during the boarding. Terra's original-only inspection
picked out the staggered burgundy islands, clipped corners, diagonal
course at the chart desk, two transverse crossings and seven short pads
towards the bow. Keep the pale pressed metal quiet around the amber
displays and the routes clear between the hatches, command well and helm.
The function of the dark inserts as non-slip rubber and the paired slots
as panel lifts is an interpretation.

Kept the layout and lowered the inserts from 6 to 4 mm. Built a flexible
edge, smooth wear strip and finely moulded centre. The first comparison
showed a strong outline and conspicuous studs. Softened both. Cut 375
pockets into the metal, registered to the shared ship pressing. Lift bars
sit inside the folds. Omitted incomplete or covered catches, using a
conservative rectangular clearance even at diagonal mats. Removed the
printed catch marks on this surface. Checked coverage at 296 original
deck triangle centres across both levels and all 62 original mat centres
after welding duplicate vertices. All bar centres checked against the
die and tread map.

**Keep for player review.** Six rows each side at the chart desk and
four each side at the mast. The 9 mm crowns replace the 13 mm grilles.
Narrowed the ribs and lifted the backing clear of the original paint
showing through in sole_cross. Terra's last comparison found a continuous
crossing and no visible gap at the arch foot. Grilles still look more
regular and cleaner than K1. Check the crisp lip in sole_mast and
sole_return in motion. The console hides part of sole_cross.

46 placements, 24 cuts and 290 clearance checks. Deliberate 8 mm upward
shifts failed independently for treads and grilles. Reopened BridgeDeck
and checked all four exports within 2e-6. Only 07a and its h7 texture
resources changed in the preview. Base triangles 556,063 → 572,107,
full detail 856,333 → 855,649 and streamed groups 71 → 68.

Verified 335 matched pairs at 1600 × 900 with RT and AO active, including
18 new views. Checked the walking route in greyscale and exercised both
baselines, all 18 cameras and split view in Chromium. See
`context/artifacts/2026-12-20-bridge-treads/final/deck.html`.

Full RT, 1920 × 1080, RTX 4070 Ti SUPER, one warm sample per view.
Frame p95 / p99 in ms. Peak measured footprint 3,200 → 3,166 MB, peak
median opaque draws 481 in both and no sampled hitches. Small differences
between runs should be treated cautiously.

| View | Previous deck | Revised deck |
| --- | --- | --- |
| entry | 6.78 / 7.08 | 7.14 / 7.49 |
| sole_aft | 7.09 / 7.29 | 7.38 / 8.05 |
| sole_diagonal | 4.53 / 4.69 | 4.50 / 4.67 |
| sole_mast | 6.39 / 6.62 | 6.08 / 6.31 |
| sole_bow | 6.25 / 6.50 | 6.06 / 6.49 |
| return_walk | 8.44 / 8.85 | 8.34 / 8.53 |

In staged third-person play with full RT at 1600 × 900, walked four
seconds each way across the mast grille beside the well. Opened the
hatch and walked three seconds each way, reusing the original hatch
walk as baseline. Aisle midpoint differed by 64 mm, turnaround and
stop positions matched and stationary camera drift stayed below .001
camera units. Worst sampled post-load p95 / p99 was 6.30 / 6.90 ms
in the aisle and 6.40 / 7.17 ms at the hatch. No post-load hitches
sampled. Initial frames reached 2.00 s remastered and .49 s original.
Peak footprint and resident memory were 3,765 MB remastered and 1,857 MB
original. Peak median opaque draws were 246 and 131. Two live visibility
cycles at 960 × 540 restored all 1,433 remastered draws without failed
groups. Full campaign progression remains unverified.

## Command bridge · 07a · recessed command stations · 20 December 2026

K1 end_m01aa during the boarding. These two watch positions sit below the
main deck. Preserve the long opening, both chair axes, dark pads, plain
brown rim and sightlines from the aisle. Terra's original-only review
picked out the projecting sloped keyboard aft and the cream band below
four amber panels forward. The panels wrap around the seats and follow
the angled corners. The controls suggest two different duties. Their
functions and travel are interpretations. No gameplay interaction added.

Rebuilt the controls on the instrument trays around the existing live
displays. Watch the three cyan points beneath each shade, the narrow
double tracks, paired ruby indicators, ochre indices and the two rows on
the bow returns. The upper plates stay grey. The first comparison showed
a brown forward cushion dominating watch_bow_low. Terra flagged it and
the final pass restored the dark insert without moving the seat. Corrected
the ordering on the stern and upper side plates. Dropped small bevels from
the telltales and recessed paddles to save 18,353 full-detail triangles
against the first bake.

**Keep for player review.** The final independent comparison found the
original two-seat composition and display hierarchy intact. The corners
look continuous in watch_corner and watch_stern_port. The raised controls
cast stronger shadows and the paired lamps read brighter in watch_table.
Check the amber indices and ruby glass here before adjusting their
brightness. How the crew climb down is unclear in K1. The script checks
the deck alongside the station. Seated reach and access inside the well
remain unverified.

46 placements, 24 cuts and 285 clearance checks. Added tray footprint
checks for overlapping controls and edge margins. Lowered the switches
beside the shoulder and forward boot clearances after both tests caught
intrusions. A deliberate 25 mm aft shift failed at fore_rail. Checked
the mitred corners on both sides and the forward panel ends. Reopening
the Blender library reproduced all seven exports within 2e-6. The five
other exports matched the previous build and the forward chair retained
its vertex positions. Only 07a and its three h7 maps changed in the pack.
Base triangles 538,738 → 556,063, full detail 838,502 → 856,333 and
70 → 71 streamed groups.

Verified full RT, AO and camera poses across 317 pairs at 1600 × 900.
Reused 297 original captures and added 20. Tested both comparison modes
and both baselines in Chromium with all 20 new cameras in
`context/artifacts/2026-12-20-bridge-lower/final/well.html`.

Scripted third-person tests at 1600 × 900 with full RT. Walked four
seconds each way alongside the well and three each way through the
hatch after use. Reused the original hatch walk. The moving midpoint
along the well differed by 42 mm across runs. Turnaround and stop
positions matched. Camera drift after stopping was less than .001 camera
units. Worst sampled p95 / p99 after loading was 6.36 / 6.68 ms along
the well and 6.28 / 7.18 ms at the hatch. No post-load hitches sampled.
Initial frames reached 2.01 s remastered and .49 s original. Peak sampled
footprint and resident memory were 3,922 MB remastered and 1,857 MB
original. Peak median opaque draws were 247 and 131 respectively. Two
live visibility cycles at 960 × 540 restored all 1,433 remastered draws
with no failed groups. Full campaign progression remains unverified.

RTX 4070 Ti SUPER, uncapped Vulkan and full RT at 1920 × 1080.
Two independent warm runs per build, previous then revised and reversed
for the repeat. Restarted one interrupted previous-build run. The table
gives p95 / p99 in ms for each run and median opaque draws for the first
pair. Both builds logged async statistics buffer warnings after quit.

| View | Previous 1 | Revised 1 | Previous 2 | Revised 2 | Draws |
| --- | ---: | ---: | ---: | ---: | ---: |
| entry | 6.69 / 6.91 | 6.90 / 7.16 | 6.71 / 7.05 | 6.91 / 7.18 | 151 → 152 |
| station_aft | 6.53 / 6.65 | 7.39 / 8.60 | 6.65 / 6.80 | 6.99 / 7.41 | 72 → 73 |
| watch_table | 5.38 / 5.48 | 5.69 / 5.82 | 5.42 / 5.54 | 5.68 / 5.86 | 140 → 139 |
| watch_bow_low | 4.54 / 4.66 | 4.70 / 4.82 | 4.51 / 4.70 | 4.73 / 4.99 | 64 → 65 |
| watch_corner | 5.54 / 5.66 | 5.93 / 6.07 | 5.55 / 5.76 | 5.87 / 6.03 | 165 → 166 |
| station_fore | 8.37 / 8.52 | 8.90 / 9.10 | 8.36 / 8.82 | 8.97 / 9.07 | 443 → 444 |

Both comparisons show a small cost at each camera. The worst repeatable
difference was at station_fore, up .53 and .61 ms at p95. No sampled
warm hitches. Peak sampled process footprint and resident memory across
the six views rose from 3,175 to 3,206 MB.

## Command bridge · 07a · central chart island · 20 December 2026

K1 end_m01aa during the boarding. The long Republic watch desk divides
the approach from the two amber wall charts. At a normal watch the four
seated operators need to see their own indicators and the projection
across the aisle. Preserve the stagger between the opposing stations,
cream plates in burgundy, bare elbow at the short return, pale supports,
live screen images, foot space and approach from the hatch. Leave the
separate sunken station for its own review.

Terra's original-only review distinguished the upright transparent
charts from the small sloping displays. In chart_face, chart_left and
chart_right the dark recesses, thin bars and red and blue signals carry
the panel pattern. In command_port_high and command_star_high only the
port control plate nearest the hatch has the split lower bank with an
ochre key. The front of the short return echoes the starboard end board
in reverse. Keep that asymmetry. Switch types and their travel are visual
interpretations. These fittings add no gameplay interactions.

Terra flagged the first bake for heavy sliders, overly rounded lights
and the loss of indicator detail. Lowered the fittings, restored the
paired red indicators and fine toggle banks and flattened the glass.
Measured the four slopes of object397 separately and replaced the eight
old triangles. The other six watch furniture exports matched the
previous build within 2e-6.

**Keep for player review.** Terra found the revised layout recognizable.
The strongest match is the run of amber screens, pale controls and light
bands in both directions. The dark lines between lenses remain stronger
than in the original, and the sliders stand higher. Check command_port_first,
command_star_rail and command_return before reducing either further.

46 placements, 24 cuts and 285 clearances including 32 stepped volumes
above the four trays. An 18 mm lift failed at chart_tray_0_0. Removing
each lens in turn failed export. Regenerating and reopening the library
reproduced all seven exports within 2e-6. Only 07a and its three h7 maps
changed in the pack. Base triangles 534,201 → 538,738, full detail
833,265 → 838,502, 70 streamed groups.

Verified full RT, AO and camera poses across 297 pairs at 1600 × 900.
Reused 279 original captures and added 18. An early preview entry frame
still had a group loading. The final run allowed a longer warmup.
Completed the 297 revised captures in two batches after an interrupted
process. All 18 views in the focused gallery also have previous remaster
comparisons in `context/artifacts/2026-12-20-bridge-command/final/command.html`.

RTX 4070 Ti SUPER, uncapped Vulkan and full RT at 1920 × 1080. One
warm run per build. No sampled hitches. Peak sampled process footprint
and resident memory rose from 3,188 to 3,209 MB. Differences this small
can reflect launch and streaming variation.

| View | Previous p95 / p99 (ms) | Revised p95 / p99 (ms) | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 6.89 / 7.06 | 6.70 / 6.91 | 151 → 151 |
| chart_face | 6.04 / 6.18 | 5.67 / 5.86 | 151 → 152 |
| command_port_first | 4.78 / 4.95 | 4.58 / 4.88 | 140 → 140 |
| command_star_rail | 7.18 / 7.43 | 6.78 / 6.98 | 150 → 150 |
| command_reverse | 7.83 / 7.96 | 7.50 / 7.70 | 427 → 427 |
| command_return | 6.24 / 6.45 | 6.24 / 6.43 | 129 → 129 |

Scripted third-person tests at 1600 × 900 with full RT. Walked four
seconds each way beside the port stations and three each way through the
hatch after use. Reused the earlier original hatch walk. The midpoint at
the desk differed by 2.2 mm. Turnaround and stop positions matched across
builds and camera movement after stopping was below .001 camera units.
Worst sampled p95 / p99 after loading was 6.65 / 6.99 ms at the desks and
6.22 / 7.11 ms at the door. No post-load hitches in the samples. Initial
loads still had frames up to 2.06 s remastered and 0.49 s original.
Peak sampled footprint and resident memory were 3,775 MB remastered and
1,857 MB original. Peak median opaque draws were 245 and 131 respectively.
Two live visibility cycles at 960 × 540 restored all 1,432 remastered
draws without failed groups. Full campaign progression remains unverified.

## Command bridge · 07a · side desks and task lights · 20 December 2026

K1 end_m01aa during the boarding. At each long viewport the seated
operator needs to see the sky, the amber repeater and the sloping controls
together. Keep the aisle, return around the arch, window height, crew
seats and original moving graphics. The two sides have different inserts.

Terra identified the raised amber screens, three white strips against each
sill and shallow pale inserts in the original. The overhead shots show
the paired flat charts and the different banks of keys more clearly.
Use the shallow pilot panel construction for these controls. Follow the
staggered slots on the starboard return. Give the dividers their pressed
detail. Keep the eight light trays separate from the other emitters on
object105. Seat three fluted lenses per tray and sample their light from
just above the glass.

The first trial put the ochre key over the lower readout in aft_star_fold.
Terra flagged the overlap. The close side_register view also revealed a
diagonal cut through the long readout. Applying the tilt in physical
space keeps the glass parallel to the wedge when Blender stores the
transform. This also applies to the shared part at the helm and chart
desks. Reject sheared parts before export.

**Keep for player review.** Terra confirmed the revised joins. The
strongest match is the run of triple lights into the amber displays.
The key travel and dial fittings are interpretations. The burgundy
stamps and ochre key are darker than in the original. Check bank_port_keys
and aft_star_fold before lifting those finishes. The moving red marks in
bank_port_run also appear at different positions in the previous build.

46 placements, 23 cuts and 253 clearance checks. Removing each of the
24 side lenses and four pilot lenses in turn failed validation. An 18 mm
shift towards the seats failed at fore. Reopening BridgeWatch.blend
reproduced all seven exports within 2e-6. Only 07a and three h7 maps
changed. Base triangles 527,540 → 534,201, full detail 830,226 → 833,265,
74 → 70 streamed groups.

Verified 279 matched camera pairs at 1600 × 900 with full RT and AO.
Reused 257 original captures and added 22. Focused gallery in
`context/artifacts/2026-12-20-bridge-wings/final/wings.html` with the
original and previous remaster for each of 18 angles.

RTX 4070 Ti SUPER, uncapped Vulkan, full RT at 1920 × 1080. One warm
run per build. No sampled hitches. Peak sampled process footprint and
resident memory measured 3,201 MB and 3,141 MB respectively for the two
builds. Streaming varies between runs.

| View | Previous p95 / p99 (ms) | Revised p95 / p99 (ms) | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 6.98 / 7.33 | 6.79 / 7.08 | 154 → 151 |
| wing_first | 4.38 / 4.71 | 4.43 / 4.62 | 71 → 70 |
| wing_hand | 4.14 / 4.31 | 4.06 / 4.30 | 68 → 66 |
| wing_rail | 5.89 / 6.09 | 5.97 / 6.22 | 122 → 119 |
| port_bank | 6.35 / 6.53 | 6.32 / 6.66 | 86 → 84 |
| starboard_bank | 7.91 / 8.38 | 7.99 / 8.30 | 473 → 470 |

Scripted third-person full RT at 1600 × 900. Walked four seconds each
way beside the port desks and three each way through the landing hatch
after use. Reused the earlier original hatch walk. Both turnaround and
return positions matched, with 48 mm difference at the moving midpoint
beside the desks. No idle camera drift. Worst sampled p95 / p99 after
load was 6.17 / 6.61 ms at the desks and 6.30 / 6.72 ms at the door.
No hitches after load in these samples. The initial samples include
four hitches beside the desks and three at the hatch, up to 2.01 s
remastered and 0.49 s original. Peak sampled process footprint and
resident memory were both 3,830 MB with art and 1,857 MB without it.
The maximum sampled median opaque draw count rose from 131 to 246.
Two live visibility cycles at 960 × 540 restored all 1,432 remastered
draws with no failed groups. Full campaign traversal remains unverified.

## Command bridge · 07a · pilot controls and task lights · 20 December 2026

K1 end_m01aa during the boarding. Extend the bridge watch study. The
forward aisle leads between two thin pedestal seats to the orbital plot
and the crest. Keep the sky visible above both, the quiet brown return to
each side window, the casualties and the gap under the desk. The seats
and viewport already fit those constraints in helm_to_deck, pilot_eye
and helm_back. Leave their geometry intact.

Terra's original-only review found a low cream console, dark inset fields,
burgundy dividers, paired cyan-white lamps and very different amber faces.
Overhead in helm_tabs the prior remaster repeated the slide banks and
split each hand rest. K1 shows three dark fields and a long outside bay.
Follow the visible arrangement. The mechanisms, dial and switch travel
are interpretations. Retain the original screen animations and indicators.

BridgeWatch.blend now forms each pilot panel in one piece, including the
inboard pair and the outboard bay. Restore the three dark slots above four
pale keys at the shared register. Rebuild both burgundy dividers over
object541. The five corners of each lamp on object398 record a rise of
39 mm across the front and almost none at the back. Replace the six
triangles with four fluted lenses on tapering channels. Sample the light
at each crown.

Terra and the close helm_joint comparison showed a step at the sill in
the first trial. Lowered the controls and glass, carried one folded edge
across all three panels and seated the register between the hand rests.
**Keep for player review.** Terra found the revised join continuous. The
switches still stand a little prouder than the painted source. The wider
bridge and a full campaign playthrough remain open.

46 placements, 23 cuts, 253 clearances. Follow both formed rests in eight
steps above the desk and retain the knee, sightline and approach volumes.
An 18 mm shift towards the seats failed at fore. Removing each lens in
turn failed export validation. Reopening the library reproduced all seven
exports within 2e-6. Only 07a and three h7 maps changed in the pack.
Base triangles 526,634 → 527,540, full detail 828,100 → 830,226,
74 streamed groups.

Verified camera poses, full RT and AO across 257 pairs at 1600 × 900.
Reused 243 original captures and added 14. The focused gallery includes
the previous remaster for each of 18 views. The moving sky and the crest
can differ between frames.

RTX 4070 Ti SUPER, uncapped Vulkan with full RT at 1920 × 1080. One warm
run per build. No hitches in these samples. Peak sampled process footprint
and resident memory rose from 3,111 to 3,205 MB. The room and number of
streaming groups match. Loaded triangles vary with streaming timing.

| View | Previous p95 / p99 (ms) | Revised p95 / p99 (ms) | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 7.03 / 7.24 | 7.23 / 7.57 | 154 → 154 |
| pilot_pair | 5.70 / 5.88 | 5.85 / 6.39 | 66 → 67 |
| pilot_eye | 4.99 / 5.24 | 5.07 / 5.74 | 58 → 58 |
| pilot_edge | 5.68 / 5.97 | 5.70 / 6.08 | 63 → 64 |
| bow_wrap | 5.59 / 5.94 | 5.58 / 5.83 | 62 → 62 |
| seat_helm | 7.29 / 7.56 | 7.45 / 7.61 | 353 → 353 |

Third-person full RT at 1600 × 900. Walked four seconds each way to the
port chair and three each way through the landing hatch after use. Reused
the prior hatch OFF walk. Turnaround and return positions matched, with
53 mm difference at the pilot mid-walk sample. Both idle cameras settled.
Peak sampled p95 / p99 after loading was 6.22 / 6.88 ms near the helm and
8.75 / 10.26 ms at the hatch, with no sampled hitches after load. Initial
samples include frames up to 2.11 s on and 0.49 s off. Two live visibility
cycles restored all 1,435 remastered draws with no failed groups.

## Command bridge · 07a · window channels, middle roof and chart gallery · 20 December 2026

At the helm the upper pipe falls about 85 mm towards the bow while the
lower one stays level. Aft of the arch the same strip carries finer runs
with staggered supports. Terra's original-only read separated these from
the quiet burgundy pressing above the pilot window. Line count, the use
of the slotted housings and the access catches are interpretations.

Replace cylinder03, cylinder07 and object176 with fitted runs and returns.
At the middle roof the old ribs and the sides of six slotted boxes were
still visible between newer parts. Rebuild the ribs, boxes and the full
well together. At the chart use both original triplets, with turned
barrels, fins, lips and glass. Keep the projections and slender supports
in place. Retain shared meshes behind the new covers and instruments.

Terra's first comparison caught a view of space above the windows.
Object170 also supplied the recess walls. The export now checks coverage
of all four returns at three heights and 101 stations per side. It rejects
the open draft and missing glass on any lamp. A separate 18 mm offset
failed chart_optic_0. A pale tab in wing_right came from a curve running
past its endpoint. Constrain it locally and check both wings and the
corner from below. Terra confirmed closure at the final review angles.

**Keep for player review.** The ceiling reads cooler and the outlets have
stronger contrast than the original. Judge them in context from the
aisles as well as overhead. Whole-room recognition remains untested.

46 placements, 22 cuts, 239 clearances. Reopening the Blender files
reproduced all nine exports within 2e-6. Only 07a and nine h7 resources
changed in the pack. Base triangles 501,334 → 526,634, full detail
775,294 → 828,100, streamed groups 62 → 74.

Verified matching cameras, full RT and AO for 243 pairs at 1600 × 900.
Reused 227 originals and captured 16 additional angles. The focused
viewer also offers the previous remaster at all 18 cameras. Moving sky
and instrument timing can differ.

RTX 4070 Ti SUPER, Vulkan, uncapped full RT at 1920 × 1080. Warm static
views, one run per build. Frame times in ms. No reported hitches. Peak
reported resident memory across the samples was 3,191 → 3,145 MB.
Draw counts rose. Single runs do not establish a speedup.

| View | Previous p95 / p99 | Revised p95 / p99 | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 8.07 / 8.66 | 7.55 / 7.88 | 149 → 154 |
| chart_left | 7.18 / 7.58 | 6.99 / 7.53 | 156 → 161 |
| wing_second | 5.00 / 5.37 | 4.27 / 4.44 | 70 → 75 |
| pilot_edge | 6.40 / 6.74 | 5.54 / 5.89 | 61 → 63 |
| through | 8.49 / 8.87 | 7.70 / 8.16 | 112 → 116 |
| watch_eye | 5.50 / 6.15 | 5.05 / 5.30 | 68 → 75 |

Third-person at 1600 × 900, full RT, original vs revised. Walked both
ways in the chart aisle, towards the helm and through the opening hatch.
Matching turnaround and end positions, up to 89 mm between mid-walk
samples. Two live off/on cycles restored the RT set and detail with no
failed groups. No full campaign run.

After loading, peak sampled p95 / p99 in ms was 5.95 / 6.34 in the chart
aisle, 5.83 / 6.57 forward and 5.82 / 6.66 at the hatch, with no hitches
in these samples. Startup is heavier. Worst frames at startup ranged from
1.94 to 2.04 s on the revised build, 2.01 to 2.10 s on the previous
remaster and 0.33 to 0.49 s with room art off.

## Command bridge · 07a · forward ceiling and upright lights · 20 December 2026

The earlier lighting review tested light spill. Its four upright openings
still showed the original faces on object105. At roof_approach, new fittings
left large stretches of the old ceiling exposed. Use the quarters as the
standard for construction, checking the skin between fittings as closely
as the fittings themselves.

Terra's original-only review identified a curved, pale pressed upright,
paired white tubes with a cyan edge, and quiet ceiling bays between paired
slots, darker runs and ribs. The original grille pattern leaves the contents
of the dark bays uncertain. The fittings, catches and service paths are
interpretations. Preserve the crew's view past the jamb, the main overhead
spacing and both active amber instruments.

Bridge.blend now supplies two sizes of curved frame, each with twin fluted
diffusers, end shoes, divider and recessed pan. The original luminous face
sits behind the pan on shared geometry. BridgeRoof.blend replaces the side
ribs and outer jackets on objects 101, 155 and 156. Both banks of eight
bays, rolled ribs, central access leaves, lines and paired outlets share
the measured rake of the forward ceiling. Retain mixed meshes carrying the
helm, instrument faces and other equipment. Enclose the shared hose cores
and fit the new returns to the existing display openings.

Terra flagged the first revision's lost stampings and repeated panels.
Restored the paired stamps, openings beside the screens and unequal lengths
of the large covers. A display clearance failure shortened the panel above
the screens. The port_lamp close-up then exposed a triangular contact shadow.
Returning the pressing to a constant lip cleared it in port_lamp and
rib_return. Terra agreed on both close-ups.

**Keep for review at these angles.** The cyan edge is quieter at rib_watch
and through. The cover finish is cooler and cleaner than the source.
Check the remaining window headers and the aft ceiling independently.
The bridge as a whole still needs player review. Recognition untested.

46 placements, 17 cuts, 239 clearances. A deliberate 116 mm offset failed
arch_lens_-1. Export tests rejected both empty wells, a missing tube and
a flattened pair on each size of frame. Reopening both Blender files
reproduced all ten exports within 2e-6. Only 07a and four h7 resources
changed in the pack. Base triangles 461,183 → 501,334, full detail
731,063 → 775,294, streamed groups 60 → 62.

Verified matching cameras, full RT and AO at 1600 × 900 for 227 pairs.
Reused 214 originals and captured 13 additional angles. The focused viewer
also offers the preceding remaster for all 18 views. The sky and live
instruments can differ in time.

RTX 4070 Ti SUPER, Vulkan, uncapped full RT at 1920 × 1080. Warm static
views, one run per build. Frame times in ms. No reported hitches.

| View | Previous p95 / p99 | Revised p95 / p99 | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 7.40 / 7.86 | 7.55 / 8.31 | 150 → 149 |
| chart_left | 6.62 / 7.23 | 6.82 / 7.55 | 152 → 156 |
| wing_second | 4.69 / 5.11 | 4.69 / 5.07 | 68 → 70 |
| pilot_edge | 5.81 / 6.20 | 5.83 / 6.25 | 60 → 61 |
| through | 7.50 / 8.02 | 7.60 / 8.28 | 115 → 112 |
| watch_eye | 5.05 / 5.53 | 5.03 / 5.72 | 68 → 68 |

Third-person landing hatch, gallery and centre walk tests reached the
same stops with both graphics modes. Moving samples differed by up to
50 mm. Both live switches returned to 1,430 remastered draws and
5,175,469 traced room triangles. The complete campaign remains untested.

## Command bridge · 07a · chairs and lighting · 20 December 2026

Reused the K1 end_m01aa bridge study above. From the landing hatch the
crew and chart traces should lead the eye to the opening between the
workstations. Preserve the uninterrupted sightline to the bow, space for
a seated operator at each live screen and the dark aisle between stations.

Terra's original-only review found a slim armless L, pale inserts, dark
frame and faceted stem. The degree of padding and hardware are uncertain.
The pilot seat on object60 spans 510 mm at its widest and reaches about
1.27 m. The close view from seat_helm shows two pale panels with four
shallow ribs apiece. Retain the sloped signal strip on object100 and
enclose the surviving surface on object11. The mounting socket and catches
are inferred. BridgeWatch.blend supplies three variants for 18 locations,
including the shorter stems in the well. Eased the crown forward by about
7 cm at the top after the original rake intruded into the left aisle.

Terra flagged the first candidate's extra pale split, bright rear plates,
large shoe and cool aisle in seat_skin, pilot_light, seat_shoe and entry.
Gave both front panels physical relief, darkened the backs, shortened the
plates and reduced the broad deck fill. Sampled the two transparent chart
displays as dim area sources in the offline bake. The fractional power
approximates the sparse luminous traces. Adjusted the return below the
two banks of chart lamps and at the window stations. Tuned reflections
on deck metal, ivory and iron locally. Preserved all live chart artwork.

**Keep the chairs and local light changes for player review.** Terra's
second comparison agreed on the two inset panels and the warmer edge by
the charts. The near arch and deck remain cooler and brighter than stock.
The chart spill looks more amber than the original yellow-green. The new mounting
plates are still more visible from low angles. Recheck the relation of the
figures to the brightest window from the landing hatch before signing off
the room.

46 placements, 14 cuts, 239 clearances. A 58 mm upward test move failed
at the chart operator's knees. Reopening the Blender project reproduced
all seven exports within 2e-7. The four desk exports also matched their
pre-chair versions within 2e-7. 451,079 → 461,183 base triangles and
720,191 → 731,063 at full detail. Still 60 groups. Only 07a and its
materials changed. Verified 214 pairs with full RT and AO at 1600 × 900.
Reused 204 original views, recorded ten new pairs and rerendered every
remastered frame. Sky motion and instrument animation can differ.

Third-person test at 1600 × 900. Entered through the opened landing
hatch, walked the chart aisle and approached the well. All three start,
turn and return positions matched. Timed mid-stride samples differed by
up to 63 mm. Idle drift below 0.001 camera unit. In the 960 × 540 live
switch test each film resets its clock. A single cue left every clip off.
With cues at 0.40 and 1.52 s, the 1.45 s and 1.80 s clips alternated
correctly twice. All 1,431 remastered draws and 5,135,586 traced room
triangles returned. Near detail groups settled at 49 after an initial 50,
with 54 resident and no load failures. No full campaign run.

RTX 4070 Ti SUPER, Vulkan, 1920 × 1080, uncapped full RT. Six warm
static views in both launch orders. Cells give p95 / p99 in ms.

| Camera | Desks | Chairs | Chairs repeat | Desks repeat | Median opaque draws, desks → chairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| entry | 7.96 / 8.41 | 7.26 / 7.61 | 7.29 / 7.97 | 7.26 / 7.59 | 150 → 150 |
| chart_left | 7.30 / 7.72 | 6.55 / 7.08 | 6.74 / 7.43 | 6.51 / 7.06 | 151 → 152 |
| wing_second | 4.92 / 5.43 | 4.57 / 5.04 | 4.63 / 5.16 | 4.80 / 5.41 | 66 → 68 |
| pilot_edge | 6.24 / 6.78 | 5.83 / 6.26 | 5.83 / 6.26 | 5.21 / 5.97 | 60 → 60 |
| through | 8.17 / 8.44 | 7.43 / 7.78 | 7.48 / 7.82 | 6.89 / 7.39 | 113 → 115 |
| watch_eye | 5.34 / 5.75 | 5.04 / 5.46 | 5.04 / 5.68 | 5.01 / 5.33 | 67 → 68 |

Zero reported hitches. Process footprint ranged from 2,880 to 3,164 MB
before and 2,888 to 3,240 MB after. Order matters here. The repeat pass
at pilot_edge took 0.62 ms longer at p95, while the first run was faster.
Do not infer a speedup from the first run alone.

## Command bridge · 07a · desk bodies and window shelves · 20 December 2026

K1 end_m01aa, Republic watch stations during the boarding. Players pass
the amber charts and walk towards the paired pilot seats. Preserve both
the long view out of the ship and the route between the desks. Keep the
odd angled return on the island and the uninterrupted brown work surface
where the windows meet. The exact service access is inferred.

Terra's original-only review identified low burgundy bands, pale panels
below the side consoles, narrow light strips and a pale dogleg on the
quiet corner ledge. Low views confirmed a line of sight under the pilot
monitors straight into space. Measured object114 up to 685 mm, the front
fold of object553 from 685 to 714 mm, the side strips of object541, the
rake of object87, the one-sided top of object03 and the inset of object166.

Built continuous undersides, pressed covers, supports and a turned plinth
in BridgeFittings.blend. Kept the original live surfaces. Terra's paired
review flagged the heavy edge at bow_wrap, projecting braces at flight_legs,
busy panels at plot_bend and blue stripe at pilot_sill_r. Slimmed the
flanges and lips, spaced the locker bays farther apart, kept the lid
neutral and returned some light from the chart to the recessed fronts.
The final base uses common mitres on both sides of the bend. **Keep the
desk construction, revise the room.** From the hatch, the dark chairs
and uneven visibility of the controls still warrant a separate review.

46 placements, 14 cuts, 239 clearances. Keep the knee volume and both
sides of the register clear above the original folded edge. A 10 mm
shift into the aisle and a 190 mm drop failed at fore and bow_knees.
Reopening the Blender file reproduced all five exports within 2e-6.
Base triangles 437,205 → 451,079, full detail 711,313 → 720,191,
64 → 60 groups. Only 07a and three derived maps changed. Verified 204
matched 1600 × 900 views with full RT and AO. Added 12 pairs and reused
192 original frames at identical poses. Waited 900 frames for the first
remastered shot because shorter waits sometimes left three groups loading.

Third-person harness, 1600 × 900. Two 4 s walks with 4 s returns. At the
unlocked landing hatch, waited 2.5 s after use and walked 3 s each way.
Start, far and return positions matched. Two timed mid-stride samples
differed by 41 and 96 mm. Idle drift below 0.001 camera unit. No campaign
playthrough. Two live off/on cycles at 960 × 540 in the forward aisle
returned all 5,125,482 traced triangles and 50 near groups each time.
At the second camera nearer the gallery, the first cycle changed near
groups from 47 to 45 and the second held at 45. All traced triangles
returned with no failed reads there too. The cause remains unresolved.

RTX 4070 Ti SUPER, Vulkan, 1920 × 1080, uncapped full RT, warm static views
from independent launches in both orders. Each cell gives p95 / p99 in ms.

| Camera | Stations | Desks | Desks repeat | Stations repeat | Median opaque draws, stations → desks |
| --- | ---: | ---: | ---: | ---: | ---: |
| entry | 7.33 / 7.78 | 8.07 / 8.94 | 7.94 / 8.50 | 6.68 / 7.26 | 152 → 150 |
| chart_left | 6.48 / 6.93 | 7.39 / 8.01 | 7.13 / 7.51 | 6.05 / 6.81 | 153 → 151 |
| wing_second | 4.74 / 5.18 | 5.01 / 5.43 | 5.07 / 5.60 | 4.19 / 4.72 | 67 → 66 |
| pilot_edge | 5.67 / 5.95 | 6.31 / 6.64 | 6.31 / 6.80 | 5.10 / 6.11 | 62 → 60 |
| through | 7.44 / 7.80 | 8.13 / 8.52 | 8.26 / 8.58 | 7.67 / 8.08 | 113 → 113 |
| watch_eye | 4.97 / 5.45 | 5.39 / 5.86 | 5.40 / 5.75 | 4.81 / 5.25 | 68 → 67 |

No hitches recorded. Process footprint and resident memory spanned
2,886–3,175 MB before and 2,879–3,202 MB after. Budget an additional
0.27–1.26 ms at p95 here. Draw counts alone do not explain the cost.

## Command bridge · 07a · upper watch stations · 20 December 2026

K1 end_m01aa, Republic personnel at the watch desks during the boarding.
Keep the route from the projection gallery to the forward well open, the
animated amber charts legible over the controls and the original pairing
of the pilot seats beneath the windows. The exact tasks of the individual
switches are inferred. They are visual fittings. The operators, navigation,
hatch rigs and active displays keep their original behaviour.

Terra’s original-only review identified pale sloping banks, alternating
white lamp strips and burgundy dividers, a substantial chart island,
small upright tubes with side blocks and much larger flush amber pictures.
Keep quiet space above the panels and clear sightlines to the battle.
The control surfaces looked painted at seat height. The opening quarters
resolve edges, recesses and fixtures together, right out to the walls.

Checked local K1 geometry and UV orientation in object87, the sloped end
strips of object114, the lamps of object397 and the glass of object100.
The independent paired review of the first bake confirmed physical depth
at wing_hand and course_skim. It also found the same four sliders on too
many boards and a high instrument strip crowding the pilot screens.
Lowered the strip, gave the island, wing, forward and pilot stations
different key groups, mirrored the pilots, and fitted the shared centre
register and four-slot vent plates. The amber displays remain separate.
The small red digits and paired ochre indices are static approximations.

**Keep the controls, revise the room.** The sloped controls, switch wells
and monitor shoulders show their depth at both seat heights. The passage
from the gallery still reads quite close to the original. The dark shelf
under the windows, flat desk fronts, pale chair backs and uniform overhead
lighting need a review from walking distance against the quarters. Judge
the next pass at entry, through and pilot_pair before close-ups.

46 placements, 14 cuts, 237 clearance volumes. The original centre plate
extends into the previous aisle box. Split the guard at the measured edge
and check knees, sightline and side margins separately. A 25 mm shift
towards the approach and a 90 mm lift both failed. The new insert check
also rejected a trial dial touching the adjacent rocker bank. Reopening
BridgeWatch.blend and exporting all seven collections reproduced the
arrays to within 1.2e-7. Base geometry rose from 409,286 to 437,205
triangles, full detail from 677,718 to 711,313 and groups from 61 to 64.

Third-person test profile, 1600 × 900. Repeated the two 4 s walks and
4 s returns against the original runs. The unlocked landing hatch test
waited 2.5 s after use, then walked 3 s each way. All sampled positions
matched. Idle camera drift stayed below 0.001 camera unit. No campaign
test. At 960 × 540 the first live toggle still changed near group counts
from 50 to 49 and 52 to 51. The repeat held at 51. All 5,111,608 traced
room triangles returned without failed reads. The counters alone cannot
identify the specific difference.

Only 07a and three derived textures changed. Verified all 192 pairs
at 1600 × 900 with full RT and AO. Reused 182 original captures with
identical poses and added ten new matched pairs.

RTX 4070 Ti SUPER, Vulkan, 1920 × 1080, uncapped full RT. Six static
cameras with warm-up. First measured bridge-well before and the new
stations after the art pass, then ran stations and bridge-well in
immediate succession. Times in ms. Each cell gives p95 / p99.

| Camera | Previous | Stations | Stations repeat | Previous repeat | Median opaque draws, previous → stations |
| --- | ---: | ---: | ---: | ---: | ---: |
| entry | 6.96 / 7.30 | 8.01 / 8.38 | 8.11 / 8.54 | 7.05 / 7.47 | 151 → 152 |
| chart_left | 6.17 / 6.57 | 7.21 / 7.71 | 7.22 / 7.86 | 6.19 / 6.69 | 149 → 153 |
| wing_second | 4.32 / 4.62 | 5.08 / 5.40 | 5.22 / 5.51 | 4.48 / 4.98 | 63 → 67 |
| pilot_edge | 5.11 / 5.29 | 6.30 / 6.63 | 6.20 / 6.49 | 4.73 / 5.45 | 59 → 62 |
| through | 7.24 / 7.48 | 8.06 / 8.39 | 8.26 / 8.74 | 6.51 / 6.82 | 112 → 113 |
| watch_eye | 4.64 / 5.10 | 5.34 / 5.77 | 5.01 / 5.31 | 4.38 / 4.97 | 64 → 68 |

No recorded hitches. Process footprint and resident memory were
2,877–3,198 MB previously and 2,875–3,183 MB with the new stations.
The p95 cost persisted in reverse order (+0.63–1.75 ms). Budget for
this when reviewing the desk bodies, especially at through and pilot_edge.
These timings cover stationary views on a single GPU.

## Command bridge · 07a · recessed watch stations · 19 December 2026

K1 end_m01aa, Republic bridge during the attack. Preserve the open well,
the two back-to-back chairs and the unequal desks below the deck edge.
The operators can read the amber displays and reach different banks of
switches. Their precise duties are unknown. Keep the hatches, sightlines,
aisles and original walkmesh intact.

Terra's original-only review picked out the mix of diagrams and blank
amber tubes, broad brown gaps, tiny blue and red indicators, cream keys
and the sloped desk with three slots and paired orange markings. Most of
the controls between the screens were flat at seat height. Build the
switches, dials and slots on folded enamel plates in Blender. Follow the
measured 24.9° rake and the wider wall below the ledge. Preserve the live
surfaces. The new controls are visual only.

Terra's paired review kept the seating, opening, screen spacing and desk
silhouette. It flagged the lost orange marks and overly large black fields
at `aft_keys`, `lower_aft`, `ladder_side` and `fore_port`. Split the
side banks into smaller scales and selector rows, narrow the lever tracks
and restore the paired indices. **Keep** the two distinct stations and their open
sightlines. The aft marks now read brighter yellow than the original
ochre. The upper selectors look cooler and lighter. Reassess their colour
in the context of the upper consoles.

46 placements, 14 cuts, 233 clearances. A deliberate +25 mm X offset
failed at the edge of the well. The bridge went from 58 to 61 streamed
groups, 375,286 to 409,286 base triangles and 633,888 to 677,718 at full
detail. Only 07a and four associated textures changed. Verified all
182 pairs at 1600 × 900 with ray tracing and AO, including nine new
camera pairs. Reused 173 original frames with identical poses.

Third-person test profile at 1600 × 900. Two 4 s walks with 4 s returns.
The unlocked landing hatch test waited 2.5 s after use then walked 3 s
in each direction. Sampled positions matched the original and idle camera
drift stayed under 0.001 camera unit. No full campaign test.

At 960 × 540, both live switches restored all 5,083,689 traced room
triangles with no failed detail reads. The first off/on cycle changed the
near group counts from 47 to 46 and 49 to 47. The second cycle at the
closer position held at 47. No obvious gap in the sampled frames. The
first cycle still needs investigation.

Full RT at 1920 × 1080 on RTX 4070 Ti SUPER. Warm stationary views,
independent launches. Repeated the comparison in reverse order. Times
are p95 / p99 frame times in ms. Draws are median opaque calls.

| Camera | Curves | Well | Curves repeat | Well repeat | Draws, first pair |
| --- | ---: | ---: | ---: | ---: | ---: |
| entry | 7.77 / 8.13 | 6.33 / 6.69 | 6.90 / 7.33 | 6.35 / 6.63 | 146 → 151 |
| well | 7.23 / 7.63 | 6.90 / 7.17 | 6.35 / 6.79 | 6.89 / 7.16 | 92 → 97 |
| lower_fore | 5.29 / 5.54 | 5.02 / 5.25 | 4.59 / 4.97 | 5.48 / 6.01 | 58 → 60 |
| lower_aft | 5.67 / 6.03 | 5.66 / 5.92 | 5.03 / 5.26 | 6.16 / 6.41 | 169 → 174 |

First pair resident memory 2,849–3,089 MB before and 2,848–3,023 MB after.
Repeat 2,878–3,046 MB before and 2,881–3,073 MB after. Zero recorded
hitches. The second pair cost up to 1.13 ms more at the aft seat at p95.
The first pair did not reproduce this cost. Draw counts increased by two
to five in both runs. Check lower-tier hardware before extrapolating.

## Command bridge · 07a · window and frame curvature · 19 December 2026

K1 end_m01aa, Republic bridge under attack. Keep the officer's clear
view across the low instruments and out through five separate windows.
Terra's original-only inspection identified the long level head and sill,
rounded ends, dark stepped seals, white lip, small olive patches and the
solid pale pier. Read the short straight chords as a modelling limit.
The owner requested smooth curves. Keep real folds and division lines.

**Keep** the aperture proportions and the two distinct banks. The original
32 mm rounding left most of each chord straight. The new nominal profile
uses 73 or 74 samples per end. The glass scatter, pressure layers, pier
skins and adjacent arch returns follow the bends. Terra's paired review
confirmed the silhouettes and flagged the rectangular keepers, strong
white edge, banding and a line by the wing. Fit a narrow curved bronze strip
in the seal, reduce the scatter gain and keep lighting samples continuous
across the sleeve. Checked the covered joint at wing_return and the grazing
views at bank_clamp and seal_skim. The white lip still reads crisper than
the softer original. The six angled quarters windows use separate tooling
in blender_openings.py and need their own review.

46 placements, 14 cuts, 229 clearance checks. Only 07a and four associated
maps changed. Blender re-export matched vertex positions and normals.
The export check rejected the old polygon and a 1 mm shift in each window
type. Base triangles fell from 386,412 to 375,286 and full detail rose
from 592,750 to 633,888 across 58 groups. Verified the ray tracing,
AO, detail reads and pipeline state for all 173 matched 1600 × 900 pairs.
Reused the original captures from the previous run with identical cameras.

Third-person test profile at 1600 × 900. Repeat the two 4 s walks below
and return for 4 s. The unlocked landing hatch test waited 2.5 s after
use and walked 3 s in each direction. Sampled positions matched off/on and
both idle cameras held with the remaster on. No campaign script test.
At 960 × 540 the first live toggle still changes near groups from 45 to 44
and 47 to 45. The repeat held at 45. Tracing restored all 5,049,689
triangles with no failed reads. The group count alone does not establish
which details differ.

Full RT, 1920 × 1080 on RTX 4070 Ti SUPER. The initial p95 frame times
rose 0.55–0.69 ms. Repeated both builds back to back to check run variation.
The first pair reported 2,827–3,016 and 2,871–3,108 MB resident.

| Camera | Optics p95 / p99 ms | Curves p95 / p99 ms | Repeat optics | Repeat curves | Repeat median opaque draws |
| --- | ---: | ---: | ---: | ---: | ---: |
| entry | 6.95 / 7.30 | 7.58 / 7.99 | 7.18 / 7.62 | 7.65 / 8.06 | 144 → 146 |
| ports | 6.77 / 7.30 | 7.43 / 7.94 | 7.58 / 7.86 | 7.60 / 7.84 | 124 → 124 |
| helm | 6.77 / 7.13 | 7.46 / 7.68 | 7.57 / 7.77 | 7.36 / 7.64 | 108 → 107 |
| lights | 5.88 / 6.17 | 6.43 / 6.81 | 6.49 / 6.99 | 6.67 / 7.19 | 81 → 81 |

No recorded hitches. Repeat resident memory was 2,866–3,080 MB before
and 2,859–3,096 MB after. Entry remained slower in both pairs.

## Command bridge · 07a · instrument glass and window seals · 19 December 2026

K1, end_m01aa during the boarding. Extend the gallery brief below. Keep
the Republic watch stations low under their windows so an operator can
read the indicators and look up to the battle over Taris. Preserve the
hatch approach, broad burgundy sill and the solid pier between windows.
The status lamps and amber graphics are evidence for the fittings.
Switch functions and the construction inside the pressure wall are inferred.

Terra’s original-only review identified the nearly unframed wing screens,
orbital plots, rotating emblem, white rim and dark recess at the pier.
Measured the fourteen face quads of object100 at the wings, flight banks
and pilot desk. Leave the moving overlays and translucent exterior in
place. The covers add 28 triangles in one additive surface. The measured
stand-off is 7.15–8.45 mm above the backing and at least 4.19 mm above
the five emblem planes at their surveyed poses. The 43 panel emitters
still produce identical samples. The opening profile is unchanged.

**Keep** the low horizon and illuminated amber faces. Terra's paired
review flagged the heavy outlines, light crossing the wing display,
large controls, broad highlights and cleaner window returns. Reduced
key sizes, mirrored the instrument strips to follow the source UVs,
opened the wing frame at the common lamp edge and reduced reflection
gain. The shared edge is at 927 mm. Four new clearance boxes guard
the pilot indicators. The earlier lower rail failed pilot_orbit_amber
when reintroduced in isolation. **Review** the cooler, cleaner corner
pier and the density of markings around the physical switches. Compare
the same animation phase before judging emblem colour.

46 placements, 14 unchanged cuts and 229 clearance checks. 56 streamed
groups, 386,412 triangles at base and 592,750 at full detail, up from
578,568. Only 07a and its associated maps changed in the preview.
Discarded an intermediate capture after moving its streaming folder
during the run. The [review plan](reviews/bridge.toml) has 173 matched
1600 × 900 views including eleven new views at the glass and seals.

The engine logged quit after the last image. The capture wrapper returned
143. Verified all 346 images and dumps separately with tracing and AO
and no unfinished detail reads. The 11 Ruff findings in rooms.py and
kit.py also occur on their input snapshots. The bridge files pass Ruff.

Full RT at 1920 × 1080 on RTX 4070 Ti SUPER. Independent launches,
one warm sample per view and no recorded hitches. Reported footprint
and resident memory rose from 2,859–3,065 to 2,900–3,104 MB.

| Camera | Linings p95 / p99 ms | Optics p95 / p99 ms | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 5.42 / 5.61 | 5.69 / 5.93 | 144 → 144 |
| ports | 5.62 / 5.74 | 5.83 / 6.25 | 124 → 124 |
| helm | 5.33 / 5.61 | 5.71 / 6.07 | 106 → 108 |
| lights | 4.61 / 4.94 | 4.96 / 5.26 | 79 → 81 |

Repeated both third-person routes below. Player positions matched
at the start, turn, stop and idle. At the unlocked landing hatch the
opening sample differed by 0.213 m during motion. Waiting 2.5 s after
use instead of 1.7 s before walking put the sample before motion.
All six positions matched in the repeat. Campaign scripts remain untested.

**Revise** first-toggle detail selection. At 960 × 540, tracing restored
5,060,815 triangles from 77,282 and no reads failed. Nearby detail
changed from 44 to 43 groups at (34.38, 149.16) and 46 to 44 at
(33.13, 151.75). The second cycle at the latter position held at 44.
The covers are in the base mesh. The counts do not identify which
streamed parts changed.

## Command bridge · 07a · gallery walls and bank ends · 19 December 2026

K1 Endar Spire, Republic watch during the boarding above Taris. Extend
the bridge brief below. The player comes through the chart gallery to
a fight among the watch stations. Keep the exit, the two lamp pairs,
the split windows and the landing behind the free-standing amber plots
legible. Terra's original-only review found the quiet grey-olive wall
behind each plot, the three inset burgundy plates, low red-brown desks
with pale instrument faces and the dark shelf under the white glass rim.
Leave space for a watch officer to work, turn and see the other stations.

The [frames](blender_bridge.py) use separate profiles at the chart
entrance and the transverse desk. The [wall fittings](blender_bridge_fittings.py)
follow the taper of the two cable runs on each side. Keep the standing
sector of object03, the forward pipe mesh and the lit equipment.
The cable retainers, tray construction and service fasteners are inferred
from the shapes in the original. No additional stock nodes were removed.

**Keep** the chart silhouette, clear lamp wells and unobstructed windows.
Terra's first paired review flagged old painted surfaces beside the pipes
and at the end of the wing desk. The second review confirmed the new
stepped panels and found a thin exposed lip and a prominent tray edge.
Wrapped the lip down to the plinth and lowered the tray. **Review** the
balance between the warmer light on the original walls and the new
cooler metal. The retained reveals and original moving displays still
show some of the source finish.


The isolated pack changed only 07a and three rebaked maps. 46 placements,
14 cuts and 225 clearance checks. A 160 mm offset to the lining correctly
failed the bow corner check. 57 streamed groups, 375,528 triangles at
base and 578,568 at full detail (previously 528,530). The [review plan](reviews/bridge.toml)
now has 162 matched pairs at 1600 × 900 with tracing and AO. A 27-view
draft crashed after logging quit. The full capture exited cleanly.

Full RT at 1920 × 1080 on RTX 4070 Ti SUPER, one warm sample per camera
in independent launches. Zero recorded hitches. Reported process
footprint and resident memory were 3,890–3,907 MB before and 2,864–3,083 MB
after. These single runs do not establish a memory saving.

| Camera | Casings p95 / p99 ms | Linings p95 / p99 ms | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 5.53 / 5.63 | 5.40 / 5.59 | 138 → 144 |
| ports | 5.00 / 5.22 | 5.61 / 5.81 | 121 → 124 |
| helm | 5.14 / 5.29 | 5.34 / 6.12 | 101 → 106 |
| lights | 4.51 / 4.62 | 4.63 / 4.74 | 75 → 79 |

Third person at 1600 × 900, facing 90° from (29.10, 136.92) and
(33.13, 148.91). Walk 4 s, stop 1.1 s, reverse 4 s and idle 1.8 s.
All sampled positions matched the OFF runs, including the 0.94 m crew
deflection on the second return. The unlocked landing hatch at
(29.18, 134.24) allowed a 3 s walk both ways. Positions matched within
38 mm during opening and exactly at the turn and return. This harness
leaves campaign scripting unverified.

Live visibility at 960 × 540 restored 5,049,959 traced triangles from
77,282 with no failed reads. At (33.13, 151.75) both cycles restored 45
near groups. **Revise** first-toggle parity at (34.38, 149.16). Independent
runs dropped from 45 to 44 groups there (364,685 → 359,716 triangles).
Two h7_footing groups each match the 4,969 difference. Counts alone
cannot identify the affected instance. The previous casings pack also
dropped one group (39 → 38, 4,963 triangles). The second toggle was
stable in both packs. Trace the first visibility transition before
adjusting the floor.

## Command bridge · 07a · chart ceiling and window receivers · 19 December 2026

Expand the Republic bridge brief below. Terra's original-only review
found shallow, stepped grey equipment bays with a few service lines,
black vents, a burgundy beam, two lamp triplets and warm chart edges.
Keep the low tilted receivers on the continuous desks beneath the glass.
Preserve sight of the instruments and the horizon from the seats.

Measured 38 flat faces on objects 171 and 687 at 3.627 and 3.797 m.
The [gallery covers](blender_bridge_roof.py) use those individual spans,
with the existing vents and pipes in the gaps. The [receiver backs](blender_bridge_watch.py)
follow three profiles. The short wing wedges only have space for a vent
at the foot. The forward and pilot housings have longer covers and
access to the leads through the sloping shelf. The lid hardware,
vents, end plugs and cable routing are inferred.

**Keep** the stagger, lamp rhythm and clearance at the sill. Paired
Terra review caught the repeated rounded-square pattern on the first
finish and a cable plate across the wing sill. Changed to plain enamel
with local seams and removed the wing plate. **Review** the cooler,
cleaner ceiling and the mass of the end caps. In the revised pairs the
caps still look substantial. Object553 already projects from the sides.
The new outer collars add 16–20 mm per end. At six sample points per
plate the eight tray bases bed into the sloping desks by 7–9 mm.

All 219 placement clearances passed. A 40 mm drop of CommandGallery
failed the headroom check. All eleven roof and watch collections
re-exported with matching vertex positions. The [camera plan](reviews/bridge.toml)
now has 147 pairs at 1600 × 900 with tracing and AO. Only 07a and
its texture set changed. The room has 50 streamed groups, 348,032
base triangles and 528,530 at full detail, up from 464,098.

One warm 1920 × 1080 full RT run per build on the RTX 4070 Ti SUPER.
No recorded hitches. Process footprint was 3,712–3,842 MB before
and 2,870–3,071 MB after. Launch variation limits the comparison.

| Camera | Joinery p95 / p99 ms | Casings p95 / p99 ms | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 5.25 / 5.61 | 5.13 / 5.58 | 133 → 138 |
| ports | 5.31 / 5.62 | 5.34 / 5.56 | 118 → 121 |
| helm | 5.44 / 5.82 | 5.23 / 5.53 | 100 → 101 |
| lights | 4.79 / 5.08 | 4.63 / 4.79 | 75 → 75 |

Both 1600 × 900 third-person walks matched the existing OFF positions
at the start, turn, stop and idle. The crew still deflect the forward
return equally in both modes. **Unverified** campaign play and exact
near-detail restoration after the live switch. At 960 × 540 the traced
triangle count returned from 77,282 to 5,022,463 with no read failures.
The near group count fell from 39 to 38 at (34.38, 149.16) and from 41
to 40 at (33.13, 151.75). The second cycle there stayed at 40.

## Command bridge · 07a · chart gallery and console shells · 19 December 2026

K1 command module, Republic watch during the boarding above Taris. Extend
the bridge brief below. Terra's original-only review identified the wide
warm chart planes, low sloping consoles, cool window rhythm and dark pads
leading into the well. Keep the quiet walls, broad empty corner of the
chart desk and the asymmetric turn in the island. The hinged skins,
housing behind the lamp and pipe clamps are inferred construction.
The plots, lamp faces, controls, glazing, seats and moving doors retain
their existing positions. The only new cut is the eight shafts of object84.

The [Blender fittings](blender_bridge_fittings.py) follow the original
cabinet faces and rolls, including different tapers forward and aft.
The new low view revealed daylight under the plot controls. Folded pans
now close the underside of all three desk runs. In the export, 2,745
vertical samples across nine sections hit the underside. A 55 mm offset
of the projector rails correctly failed the chart deck check. The actual
placement passes 213 clearances. The rear corner of the left aisle and
the turn now follow the measured edge of the island. These volumes check
art placement only. Re-exporting the Blender libraries reproduced all
vertex positions. The [review plan](reviews/bridge.toml) adds 11 views
for 138 matched pairs at 1600 × 900 with tracing and AO.

**Keep** the continuous sill and pale divider. Paired Terra review caught
an abrupt end on the lower track and too much red around the inset.
The revised build retains two upper burgundy panels and a pale return
to the lamp. **Revise** the remaining soft ceiling surfaces over the charts
and the wing console backs on a separate pass. The original overhead
shells still share geometry with other fittings. Keep the live imagery.

Only 07a and three of its maps changed. The new build has 46 streamed
groups, 301,706 base and 464,098 full-detail triangles. One warm run per
camera on the RTX 4070 Ti SUPER with full RT at 1920 × 1080. No recorded
hitches. Process footprint was 3,783–3,843 MB before and 2,889–3,092 MB
after. Those launch measurements do not establish a memory saving.

| Camera | Lighting p95 / p99 ms | Fittings p95 / p99 ms | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 5.10 / 5.25 | 5.52 / 5.82 | 132 → 133 |
| ports | 5.05 / 5.25 | 5.71 / 6.24 | 118 → 118 |
| helm | 5.23 / 5.56 | 5.76 / 6.14 | 106 → 100 |
| lights | 4.67 / 4.85 | 5.24 / 5.49 | 78 → 75 |

Third-person play at 1600 × 900 against the previous OFF recordings.
After 1.7 s idle, walk 4 s forward, pause 1.1 s, back up 4 s and stop.
Both aisles matched at the turn, stop and idle. The crew still deflect
the forward return by 0.94 m in both modes. Both hatches passed the same
3 s forward and reverse walks using unlocked test profiles. The exit
used a temporary copy of end_door15 with Locked and KeyRequired cleared.

**Unverified** campaign handoff and exact detail restoration after a
stationary toggle. Both 960 × 540 tests restored all 4,976,137 traced
triangles from 77,282 with no read failures. At (34.38, 149.16) the near
count went 36 → 0 → 34. At (33.13, 151.75) it went 37 → 0 → 36 and
stayed at 36 on the second cycle.

## Command bridge · 07a · lighting and atmosphere · 19 December 2026

During the K1 boarding above Taris, a crew member entering from the ramp
should see the amber charts, the cool lit rib and the route to the helm.
Terra's original-only review put the darkest values on the walking pads
and the strongest local warmth inside the sunken station. Keep the quiet
deck between them. The screens and exterior change in real time.

The [room plan](bridge.py) places 43 rectangular emitters on retained
instrument and lamp faces. The [baker](kit.py) distributes their power
over 301 samples. Display spill uses a fixed average. The air brightens
locally at the chart stations and arch recesses. No extra runtime lights,
changes to character materials, UI or gameplay. The lamps sit inside the
hatch reveals. Both bridge-facing leaves use pale enamel. The ramp owns
one of them. A comparison of positions, normals, UVs and anchors confirmed
unchanged moving geometry and reverse finishes. Only rooms 06a and 07a
and 11 bridge maps changed in the preview pack.

**Keep** the cool ribs, warmer well, quiet aisles and clearer thresholds.
**Revise** if the flatter lighting of the two hatch faces distracts on
approach. Paired review found both legible after raising the enamel value.
They still read darker than the originals. The remastered floor reads
slightly cooler and lighter. Compare [127 camera pairs](reviews/bridge.toml)
at 1600 × 900 with tracing and AO. Allow for planet motion and blinking
screens between runs. The bridge has 263,462 base triangles, 393,238 at
full detail across 43 groups. Moving the jamb 257 mm into the track
failed the clearance check as intended.

One warm run per camera on RTX 4070 Ti SUPER, 1920 × 1080, full RT.
Zero recorded hitches. Small differences need repeated runs to establish
a trend.

| Camera | Workstations p95 / p99 ms | Lighting p95 / p99 ms | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 4.79 / 4.94 | 4.84 / 5.25 | 128 → 132 |
| ports | 5.83 / 5.93 | 5.37 / 5.68 | 118 → 118 |
| helm | 5.31 / 5.49 | 5.31 / 5.64 | 103 → 106 |
| lights | 4.69 / 4.95 | 4.67 / 4.97 | 76 → 78 |

Both third-person aisle walks matched OFF and ON at the turn, stop and
idle. Crew displaced one return by 0.94 m in both modes. Both hatches
opened and allowed the same round trip in the unlocked test profiles.
The normal exit stayed locked from both approaches. Only the disposable
exit test cleared Locked and KeyRequired on end_door15.

**Unverified** campaign handoff and exact stationary detail restoration.
At 960 × 540 both live toggles restored 4,938,117 traced triangles from
77,282 without read failures. At (33.13, 151.75) all 34 drawn groups
returned twice. At (34.38, 149.16) 34 → 0 → 30 repeated, leaving 205,720
of 225,148 detailed triangles drawn with 34 groups resident. Walking
forward and returning within 14 mm restored all 34. Check selection at
the render eye before changing distance thresholds.

## Command bridge · 07a · seats and workstations · 19 December 2026

K1 `end_m01aa` during the boarding. A seated crew has to read the amber
instruments, reach the sloping controls and leave the aisles clear. Keep
the plots dominant from the hatches and the view of Taris above the low
pilot desks. Preserve the different desk angles, the asymmetry along the
windows and the two lower stations in the well. The labels and duties of
individual operators are uncertain. The small marks suggest control
groupings without inventing legible text or game functions.

Terra's original-only study and the mesh survey identified 18 seats.
Four serve the chart console, ten follow the wings, two face forward and
two sit below deck. Paired review caught heavy backs, broad blank seat
inserts and sparse controls. The apparently open chair support resolves
to eight solid faces in the original mesh. Alternating finishes keep
that profile readable. Raised selector plates, switches and trim follow
the existing desk slopes. The illuminated faces, dynamic displays and
mixed desk shells remain in place.

The [Blender source](blender_bridge_watch.py) builds two seat variants
and four console assemblies. The [room plan](bridge.py) now checks 205
clearances. A trial 90 mm shift of the pilot assembly correctly failed
the screen check. A separate 19 × 19 sample across the inner 89% of each
tested face found no new geometry in front of 50 indicator quads or the
nine display quads. Inspect the perimeter separately for bezel contact.

The preview changed only `m01aa_07a` and 27 of its maps. The 39 streamed
groups bring the room from 246,968 base triangles to 362,490 at full
detail. The [review plan](reviews/bridge.toml) now has 127 matched pairs
at 1600 × 900 with tracing and AO, including 22 new views. Final review
found the controls seated within the desk borders. The rear seat inserts
look brighter and the switch groups are larger and less densely marked
than the printed original.

Full RT, 1920 × 1080 on RTX 4070 Ti SUPER. One run per camera per build,
zero recorded hitches. Compare the deck build to the new workstations.

| Camera | Deck p95 / p99 ms | Workstations p95 / p99 ms | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 4.26 / 4.61 | 4.67 / 4.84 | 114 → 128 |
| ports | 4.71 / 4.88 | 5.30 / 5.48 | 102 → 118 |
| helm | 4.75 / 5.87 | 5.37 / 5.62 | 90 → 103 |
| lights | 4.48 / 5.23 | 4.71 / 5.05 | 67 → 76 |

Both 1600 × 900 third-person walks matched OFF and ON at the start,
turn, stop and idle. The crew still deflect the second return by 0.94 m
in both modes. These routes check the bridge aisles only.

Live toggle, 960 × 540. Both positions restored 4,921,623 traced triangles
from 77,282 with no detail read failures. At (33.13, 151.75) both cycles
restored all 30 drawn groups. At (34.38, 149.16) the near-count check
failed again, 29 → 0 → 25 (202,629 → 0 → 172,975 detailed triangles).
The difference matches the combined counts for two iron groups, bone
and footing. The cause remains open. The stored gameplay camera position
alone puts all four within 5 m. Check the actual render eye and group
selection at this spot before attributing this to the 5–6 m thresholds.

## Command bridge · 07a · deck and recessed station · 19 December 2026

In K1 `end_m01aa` during the boarding, the bridge watch has to move between
the charts, cross the illuminated frame and work at the instruments below
the surrounding deck. Preserve the two hatch approaches, the turn around
the transverse console, the crew positions and the seven short pads towards
the bow. The low blue-gray steel and dark burgundy inserts leave the amber
charts and the view forward dominant. The inserts read as traction surfaces.
Their exact composition and the means of entering the well are uncertain.

Terra's original-only review identified clipped corners, mismatched pad
lengths, the grille split at the mast and two aligned seats. A close camera
in the well resolves the back-to-back arrangement. The first paired review
flagged a trial grab and steps over the port controls. Removed them, protected
the recess and reduced the cool floor fill. The second review accepted the
clear controls and pad contrast. The new floor still reads slightly more
neutral than the original. Seats, working faces, lamp feet and poles remain
original here. Keep the display and projection surfaces live.

`BridgeDeck.blend` adds four collections. The common deck pressing crosses
the tapered plates in world coordinates. Sample outside the rubber edges
so buried vertices cannot shade across the exposed seams. The well floor
is 979 mm below the walk and the 62 inserts have 6 mm lips. The generator
checks area and winding on each pressed course. Re-exporting gave identical
vertex positions and normals, with UV drift below 0.000002. Checked all 296
source floor triangle centres and all 62 pad centres against the new surfaces.
A 50 mm sampling grid inside the opening found no cover. The 175 clearance
checks include a continuous port recess in place of three step and grip
volumes. Moving the surround 40 mm across the opening failed as expected.

The recipe has 15 placements, four cuts and 25 streamed groups. It uses
138,510 base triangles and 234,380 at full detail. The preview changed
only `m01aa_07a` and 14 of its maps. The [camera plan](reviews/bridge.toml)
has 105 matched pairs at 1600 × 900 with tracing and AO, including 16 new
deck views. One preliminary stock launch aborted on shutdown and the
first draft loaded detail late. The independent final launches completed
with no pending pipelines or detail reads in the captures.

Full RT, 1920 × 1080 on RTX 4070 Ti SUPER. Compare the accepted ceiling
build to the new deck. No benchmark hitches in these four samples. These
are individual camera runs, not a full campaign measurement.

| Camera | Ceiling p95 / p99 ms | Deck p95 / p99 ms | Median opaque draws |
| --- | ---: | ---: | ---: |
| entry | 3.86 / 4.24 | 4.68 / 4.89 | 111 → 114 |
| ports | 4.12 / 4.47 | 4.78 / 4.92 | 99 → 102 |
| helm | 4.46 / 4.86 | 4.81 / 5.12 | 88 → 90 |
| lights | 4.55 / 5.09 | 4.50 / 5.05 | 66 → 67 |

Repeated the two third-person walks from the ceiling review below. Start,
turn, stop and idle positions matched between OFF and ON. The original
deflection near the crew remains. These tests check the surrounding routes.
They do not establish a playable route into the well.

At (34.38, 149.16), 960 × 540, the first live switch restored the traced
module from 77,282 to 4,817,157 triangles. All 17 nearby groups remained
resident. The drawn count fell from 17 to 15 (134,384 to 122,541 detailed
triangles) and stayed at 15 after a second switch. No read failures.
Closer to the well at (33.13, 151.75), both live cycles restored 17 drawn
groups and all 134,384 detailed triangles. Track the viewpoint-dependent
change in detail separately. Its cause is unresolved.

## Command bridge · 07a · ceiling and supports · 19 December 2026

Continue the K1 `end_m01aa` bridge study during the boarding. From the chart
gallery, the Republic watch looks past the narrow uprights to the glass.
Keep the pale frame, muted burgundy beam and two amber overhead displays
readable in that order. Leave clear room above the instruments. Specific
functions for the slotted blocks and risers are unknown. Retain their
positions and the original asymmetry instead of inventing new equipment.

Terra's stock-only review identified the paired poles, two lamp triplets,
gray ribs, slotted blocks, quiet panels and exposed pipe runs. The room
measurements resolve the foreshortening in the approach view. The first pole
lands in the beam. The second reaches a higher rail 648 mm farther forward.
Seven supports per side shorten toward the bow. Keep the chart groups
off-centre and the extra gap after the first forward pair of slotted blocks.

The paired reviews flagged the colour of the duct covers, pipe thickness,
repeated relief on quiet panels and heavy contrast on the rib ends. Refined
the sleeves, returned the covers to dark metal, replaced patterned panels
with plain enamel and softened the rib finish. The initial build had the
slots turned across the pipes. After correction one review still questioned
their direction. In `slot_pair`, `port_bays` and `tray` both versions run
parallel to the pipes. The physical apertures run along local Y.

The four overhead collections in `BridgeRoof.blend` use the measured profiles
of the original ceiling. No further cuts. Mixed meshes carry the window
returns, lamp faces, poles and displays. All 177 clearance tests passed.
A displaced lamp failed at `chart_optic_0`. Exported collars seat 18 mm
into the beam or rail and each lower lamp rim stops 15 mm above the optic.
The recipe now streams 21 groups with 127,225 base and 209,323 full triangles.
The 89 [camera pairs](reviews/bridge.toml) include 20 overhead views at
1600 × 900. Independent launches can show different ship and planet motion.

The final visual verdict is **keep for structure**. Terra confirmed the
revised rib weight in `through` and `crossbar`. The forward view through
the pale arch still leads to the amber instruments. At `beam_port` the
paint reads darker and the returns have sharper edges. Recheck their
contrast during the lighting pass before changing the shape.

All 89 completed camera commands matched between launches with tracing
and AO enabled. An intermediate live switch restored the ray mesh but had
one fewer nearby group. On the final build at (34.38, 149.16), 960 × 540,
the near count went 12 → 0 → 12, with 107,198 nearby triangles restored
at 1.6 and 5.6 seconds. Module traced triangles went from 4,806,537 to
77,282 and back. This check covers visibility after the change.

Independent 1920 × 1080 full RT runs, RTX 4070 Ti SUPER. Baseline is the
approved hull and window build. Its entry sample had one hitch. The ceiling
run had none. Memory is process footprint, not an estimate of VRAM.

| Camera | Hull p95 / p99 ms | Ceiling p95 / p99 ms | Median opaque draws, hull → ceiling | Ceiling process MiB |
| --- | ---: | ---: | ---: | ---: |
| entry | 3.60 / 3.99 | 3.83 / 4.24 | 97 → 111 | 2785 |
| ports | 3.68 / 4.61 | 3.99 / 4.40 | 85 → 99 | 2800 |
| helm | 4.22 / 5.04 | 4.32 / 4.90 | 77 → 88 | 2908 |
| lights | 3.74 / 4.64 | 4.77 / 5.39 | 54 → 66 | 2977 |

In the isolated third-person profile at 1600 × 900, face 90 degrees at
(29.10, 136.92) and (33.13, 148.91). Idle 1.7 s, walk forward 4 s, wait
1.1 s, walk back 4 s and idle 1.8 s. OFF and ON matched at each start,
turn, stop and idle. The chart route covered 7.23 m before reversing.
The forward route passed under the beam and reached the crew at 6.52 m.
Both runs deflected left and finished 0.94 m from the start on that route.
Idle camera drift stayed below 0.001 game units. Story progression,
combat and companion motion still need a campaign check.

## Command bridge · 07a · restart at the windows · 19 December 2026

This review supersedes the earlier bridge decision below. Retire the full
interior from the active preview. Keep this stage at the windows and the
two adjoining pale faces until the owner has seen the results. The local
archive is in `context/artifacts/2026-12-19-bridge-hull/archive`, with
checksums, source, exports, the previous recipe and a pointer to the old pack.

Terra's original-only study and the installed K1 room agree on the long
straight openings, short angled ends, white edge haze and narrow paired tubes
in the pale transverse frame. During the boarding the crew still need a clear
view over the amber instruments to the battle. Check the sightline both from
the chart room and at seated height. The small metal pieces at the jambs read
as retainers. Their function and the construction behind the glass are inferred.
The wing, long bank and bow spans measure 6.912, 9.537 and 5.714 m respectively.

Seven placements, one cut, ten streamed groups, 37,706 base triangles and
60,724 at full detail. All 167 clearances passed. Raising the forward frame
300 mm in a disposable recipe failed at `bow_glazing`. The pack comparison
limited the changes to the bridge room, its h7 resources and the helm glass.

The first paired review found a heavy seal and bright outline. Narrowed the
seal, shortened the corner rounding and reduced scatter and crack intensity.
Fresh Terra review passed the revised silhouettes and sightlines. In
`bow_starboard` and `pilot_eye` the edge still reads brighter and more uniform
than the original. The arch pressing is cleaner at `port_lamp`. Keep these
differences in view during the lighting pass. All 69 [camera pairs](reviews/bridge.toml)
rendered at 1600 × 900 with RT and AO active. Battle, chart and planet motion
are independent between launches.

The isolated walk from (29.10, 136.92) went 7.23 m into the chart area
and back. OFF and ON positions matched at the start, turn, stop and idle.
Switching ON → OFF → ON in place restored 5 → 0 → 5 nearby groups and
4,717,018 → 77,282 → 4,717,018 traced room triangles across the module.
This test does not cover a campaign playthrough.

RTX 4070 Ti SUPER, 1080p, full RT. The baseline is the archived bridge
with its replacement interior active. Both runs recorded zero hitches.
The figures below describe this partial build only.

| View | Archived p95 / p99 ms | Restart p95 / p99 ms | Restart median opaque draws | Process footprint MiB |
| --- | ---: | ---: | ---: | ---: |
| entry | 6.09 / 6.28 | 3.51 / 3.92 | 97 | 2775 |
| ports | 5.96 / 6.70 | 3.91 / 4.25 | 85 | 2815 |
| helm | 6.18 / 6.79 | 3.83 / 4.73 | 77 | 2888 |
| lights | 4.78 / 5.49 | 3.47 / 3.88 | 54 | 3043 |

## Command bridge · 07a · frame, windows and deck · 19 December 2026

K1 `end_m01aa` during the boarding. Study the [bridge views](reviews/bridge.toml)
from the approach hatch to the glass, then back to the chart room and the
starboard exit. The watch would need sightlines to the instruments and
routes around both sides of the open well. Specific crew duties are inferred.
Keep the moving displays, crew positions, door sweeps, exterior returns and
access to the ladder. This pass covers the room structure.

Terra's original-only review identified the two amber chart walls, a single
transverse frame on pale curved legs and the recessed helm. In `through` the
two low ramp lights stand apart from the legs. In `lights` and `beam` the
grey rails fold across the red girder and the pipes run fore and aft. In
`wing` the red exterior return is visible beyond the port glass. Preserve
it. The paired slits above each bay suggest intakes. Their function is
inferred from their shape and placement.

The first paired review kept the frame, the split aisles and the deck
layout. It flagged the heavy brow above the stations. Lift and narrow the
pipe trough, extend the pale knees and carry the window seal around almost
semicircular ends. Check `port`, `legside`, `bank` and the reverse view.
Use the five overhead views to catch runners merging across the landing,
grip pads covering chair feet or raised trim crossing the ladder. Pad sizes
are fitted to the new furniture. The starboard cross desk still has a
squarer end than the original and affects the diagonal cut in `middeck`.

**Keep the structural pass.** On the revised bake the fresh paired review
found the pale frame and forward sightline strongest. The upper pipes and
crossbeam still read heavier than stock. Reassess their values against the
pale outer ribs when lighting the bridge. Review chair backs, desk profiles
and clearance beside the fallen crew separately before signing off the room.

All 130 clearance volumes passed. The staged delta was confined to
`m01aa_07a` and three h7 maps. All 59 pairs at 1600×900 had AO and ray
tracing active, with zero pending reads or pipeline failures at capture.
No clear structural clipping was visible. The 1600×900 third-person test
used the isolated play harness with scripted events suppressed. Start at
(29.10, 136.92, 0), yaw 90°. Idle 1.7 s, walk forward 4 s, pause 1.1 s,
walk back 4 s, idle 1.8 s. Both modes reached the same 7.23 m turnaround
and stop positions. The remastered idle camera stayed fixed. Campaign
combat and door scripting remain untested.

**Open streaming check.** At (34.38, 149.16, 0) in the 960×540 live test,
the bridge returned with the same traced triangle count (5,346,518) and
no failed or pending reads. The near-detail group count went 69 → 0 → 66,
including after a longer wait. The prior build also differed (69 → 0 → 68).
No visible loss was identified. Exact detail residency remains unverified.

Full RT, TAA and full SSR at 1920×1080 on an RTX 4070 Ti SUPER.
Independent uncapped launches of the previous remaster and this pass,
one three-second sample per camera after warmup. No recorded hitches.
Opaque draws are medians and memory is the reported resident MB.

| Camera | p95 ms old → new | p99 ms old → new | Draws | MB |
| --- | --- | --- | --- | --- |
| entry | 6.18 → 5.76 | 6.65 → 6.32 | 148 → 149 | 2935 → 2932 |
| ports | 6.76 → 6.16 | 7.19 → 6.63 | 122 → 125 | 3069 → 2946 |
| helm | 5.86 → 5.88 | 6.63 → 6.58 | 109 → 107 | 3117 → 3071 |
| lights | 4.88 → 4.76 | 5.60 → 5.22 | 78 → 78 | 3160 → 3159 |

These short stationary samples cannot predict battle or campaign costs.

## Jedi duel corridor · 06a · ceiling light bends · 19 December 2026

The player spotted a kink at each shoulder in `bend_high`. Terra's
original-only inspection found a faceted, segmented white band around
the outside of the pipe channel. The dark breaks continue into the
straight runs. The earlier export met both endpoints but changed height
by 58 mm and shifted sideways by 206 mm near each joint.

Keep the endpoints and carry the offset smoothly over the whole turn,
with the lens bed level. A constant-radius trial put the crown too high
in the original camera. The revised arc brings the crown back into view.
Terra's paired check found that the empty joints disappeared at oblique
angles. Fit flush metal dividers to the seven curved lenses and their
adjoining straight runs in this room. The remaster retains a smoother
curve and less blue fringe than the original.

Use the [duel plan](reviews/duel.toml) to compare `bend_high` and
`bend_reverse` with both near-overhead views. Check both long legs for
uninterrupted strips. The export test now samples both edges along each
turn and rejects the previous mesh. Terra kept the final curve and
confirmed the visible seams on both legs. Verified 33 RT and AO pairs,
retaking `duel_ramp` after streaming settled. All 12 clearances passed. The room
gained 4,090 base triangles and 8,348 at full detail, with the same 129
streamed groups. The previous gameplay timings predate this ceiling pass.

## Jedi duel corridor · 06a · 19 December 2026

**Keep for player review.** In the [matched views](reviews/duel.toml),
start at `duel_entry` and follow the sightline through the duel to the
bridge door. The incoming ramp, the long straight wall and the light
channel bending down the side passage make this junction identifiable.
Leave space for the choreographed fight, blasts and reinforcements.

Terra's original-only review identified the lozenge lamps, alternating
pipe wells and burgundy covers, local damage on the curved pressing,
paired luminous treads, three overhead stripes and the pale U under the
sealed wall's red tongue. The purpose of the blind end is uncertain.
Keep it closed. The independent comparison flagged a dark centre, crowded
hatch feet, missing lamp faces and heavier service channels. Recheck
`duel_side`, `duel_throat` and `cap` after replacing the second ring with
the recessed jamb, fitting the drain between the ribs and giving the
centre plate interior lighting samples. Terra kept the revision. The
seal still reads smoother than stock. If refining it, sharpen the light
and dark ridges within the existing rim. The gallery is darker and the
hatch scars more compact than the originals.

The bake checked 12 volumes including all five camera positions. The
initial apron obstructed the blast. Lowering the local sweep cleared it
without changing either tangent. A deliberately misplaced strainer failed
the new export check. Only 06a and its local texture bindings changed.
Verified 30 pairs at 1600 × 900 with RT and AO active. The isolated ramp
replay showed both blasts, reinforcement arrivals and the return to third
person in both modes. The separate walk covered 7.25 m each way. Campaign
progression through the bridge remains unverified.

At (29.18, 115.24), toggling twice in separate runs reproduced a change
from 56 nearby high-detail groups to 55 after restoration. Two metres
farther along, all 61 returned. Both locations restored 5,379,302 traced
room triangles with no failed loads. No visible hole was found. Moving
actors and saber light complicate a pixel comparison. The cause of the
group change remains open.

Full RT at 1920 × 1080 on an RTX 4070 Ti SUPER, one stationary run per
build. The baseline here is the previous remaster.

| Camera | Previous fps | Revised fps | Previous p95 ms | Revised p95 ms |
| --- | ---: | ---: | ---: | ---: |
| duel_entry | 176.2 | 178.3 | 6.20 | 6.17 |
| duel_action | 154.6 | 149.3 | 7.20 | 6.98 |
| duel_fire | 176.9 | 176.6 | 5.96 | 6.01 |
| duel_throat | 193.4 | 193.2 | 5.52 | 5.49 |

## Transfer station · 04a · worktop and loose equipment · 19 December 2026

**Supersedes the tabletop decision below.** The player preferred the
cleaner metal. The repeated stampings competed with the shape of the
island. Use the earlier brushed plates and restrained edge fasteners.
For physical clutter, show a task someone left unfinished and keep a
usable area free beside it.

In K1 `end_m01aa`, Terra found a low, clear split surface, pale leaves,
a raised plum spine and paired lamps in the original `entry`, `rim` and
`table` views. The exact duty of the station is ambiguous. Freight along
the walls suggested a crew member checking a load when the attack began.
The reader uses the ship's existing meter artwork. Two cartridges remain
in the rack, with the third beside the reader. These are scenery. Keep
the gear within reach of the east aisle and below the top of the spine.
Leave the opposite surface and the far end available to another worker.

In the [paired views](reviews/transfer.toml), inspect `reader`, `edge`,
`handover` and `worktop`. The independent Terra review found the objects
grounded and the exit silhouette intact. The brushed plates are brighter
and the rolled edge is more saturated than stock. All 61 room clearances
passed. Lowering the height limit to 85 mm in a test job correctly caught
the loaded rack. Only 04a and its texture bindings changed.

Checked 90 matched pairs at 1600 × 900 with RT and AO active. Retook
`high` after streaming settled. The isolated third-person walk covered
7.25 m and returned to its start in both modes. Toggling restored all
45 nearby groups and 5,427,556 traced room triangles.

## Transfer station · 04a · arch returns, island and footlockers · 19 December 2026

**Keep for player review.** In the [matched views](reviews/transfer.toml),
trace the burgundy from the curved legs up the sides of the beam to the
overhead panels in `red_shoulder`, `return` and `crown`. The light stripe
stays inset. The pale lining continues across the entrance bulkhead.

The original overhead view shows angular stamped panels and pairs of slots
on the split tabletop. Its use as a freight work surface is an inference.
Keep both halves clear. Terra found the first stamping too faint at an
angle. Compare the alternating widths and fine returns in `pressings` and
`rim`. The pattern read more regularly than the original and was
subsequently removed. The overhead camera is now named `worktop`.

Compare `cabin_case`, `transfer_case` and `stores_case`. All three use the
same Blender locker and closed-pose mapping for `box18` and `mesh03`.
Re-export Watch and regenerate the 04a job when upgrading an older library.
After removing room texture prefixes the three packed rigs match exactly.
Case colour, normal, response and keypad maps have identical hashes. Keep
the quarters' visible lid seal and subdued blue keys throughout the ship.
The original lock is brighter. The sole change on 10a is the locker.

All 87 pairs passed the RT, AO and streaming checks at 1600 × 900. The
first entry frame had three groups still loading and was taken again.
Both changed lockers opened with Use in either mode. The 04a walk reached
7.25 m and returned to the starting position in both modes. A live toggle
restored all 45 nearby groups and 5,424,371 traced room triangles. One
four-view 1080p full RT sample on the RTX 4070 Ti SUPER averaged 161.8
FPS before this pass and 165.0 after it. Treat that spread as run variation.
These isolated checks leave campaign combat and progression untested.

## Transfer station · 04a · deck and lighting · 19 December 2026

**Keep for player review.** Compare the [80 pairs](reviews/transfer.toml)
in K1 `end_m01aa` with the original on the left. The player comes in from
03a during the attack, passes the illuminated split island and turns to
reach the offset hatch. Keep the two routes readable. The empty bays by
the entrance matter as much as the freight further in. The crew could
stand on the raised grating to reach a sloped panel. Cargo and casualties
now interrupt that routine. The pads look like loading surfaces. Their
specific purpose and material are inferred.

Terra's original review picked out uneven pairs of russet pads, worn
blue-grey steel and pools of light below the white strips. In `mesh323`
there are two rows per loaded bay on each side with a 49 mm gap between
the narrow and wide pads. The forward row is 159 mm shorter. Compare
`eastplan`, `westplan`, `rackplan` and `loadplan`. The continuous
`WatchFloor` mat and its narrow filler plates erased those breaks.
Keep the standard steel pressing across the new plate seams, with a row
of dies aligned to the gap beside the centre lamps. Preserve the moulded
edge but let the finish read as worn flat at `padtoe`.

The first paired review caught overly even light, near-black studded
pads and missing grilles. The second pass restored the two inset sheets
from `object2366` and the steel returns from `object2369`, opposite the
offset hatch at each end. The pad surface stands 5 mm above the deck,
3 mm lower than the original mesh. The perforated tops sit 1.5 mm below
the walking plane. Inspect `exitdeck` and the reverse view through the
entrance. Leave the existing walkmesh, door tracks and usable cargo alone.

The cooler shadow follows the ends of the island, with a short return
from the four drum lenses and light scattering around the side lamps.
The first revision went too dark at the far end. Check `entry`,
`reverse`, `nearwalk`, `farwalk` and `drumlight` after softening it.
In the final comparison Terra found a closer match in the pads and
the darker falloff. The centre pool is still cooler, the grooves and
pad edges are sharper, and less red primer shows through the steel.
The foreground deck in `entry` (22–85% across, 73–98% down) averages
RGB 48/59/63 off and 48/59/64 on. That checks only this view.

All 58 clearances and four paired deck paths passed. Removing the two
drain sheets or shifting the deck by 580 mm failed the track check in
separate test jobs. Only 04a and its texture bindings changed.
All 160 images at 1600 × 900 had active RT and AO. In isolated
third-person play the character covered 7.25 m each way in four
seconds per leg. After Use at the entrance hatch, a two-second walk
covered 3.63 m into 03a and the return reached the same spot in
both modes. The idle camera held steady. Both loot containers opened.
Live switching restored 45 nearby groups and 5,425,903 traced room
triangles. The corridor side of the entrance still lacks its two
dark transverse pads. Track that in 03a. Scripted combat and the far
door still need a campaign check.

Three independent full-RT launches per build at 1080p on the RTX
4070 Ti SUPER averaged 156.6, 157.3 and 144.7 FPS before and 159.2,
141.2 and 146.1 after over `entry`, `padtoe`, `nearwalk` and `farwalk`.
Worst view p95/p99 went from 8.42/8.81 ms to 8.44/8.83 ms. The first
baseline reported two hitches. None recurred. Peak opaque draws held
at 254. Sampled resident memory peaked at 3641 MB before and 3252 MB
after. Full detail dropped from 592,352 to 542,586 triangles. The
variation between short launches exceeds the difference in means.

## Transfer station · 04a · cargo and wall equipment · 19 December 2026

**Keep for player review.** Use the [68 matched views](reviews/transfer.toml)
in K1 `end_m01aa`. Look along both aisles before inspecting the small
fittings. Keep the pale load against the burgundy structure, the quiet
aft bays and the sightline past the island to the offset hatch. This
looks like a Republic crew station being used to stage freight. Neither
the cargo contents nor the specific functions of the instruments are
established. Leave the casualties, attacks and usable objects to K1.

Terra identified the uneven load, cream cases, muted drum bands, white
labels and dark three-part switchboards from the originals. Check
`rackplan`, `loadplan` and `stripe` against `box107` and `object5018`.
Six fixed cases have parallel tracks, paired curved stampings and vented
ends. Keep three on each side. On the right, two belong just beyond the
locker. The last one sits 32 cm inboard of the original to protect the
soldier's boot. The raised row stands on the wall grating. The previous
second platform overlapped it. Leave standing room in front of the
instruments and an approach from the aisle before accounting for the
attack and the load temporarily occupying one bay.

Keep the three live metal cases, four drums and blue-lock footlocker
on their own model anchors. Only one metal case and the locker respond
to Use. The new drum and locker reuse the rig checks via prefixed part
names, so the explosive drum and escape deck locker keep their skins.
The cargo uses the room probe to avoid washing out the pale paint.
Inspect the dark movable shutter ends against the lighter tray after
opening. All four leaves on the drums carry their own cross markings.

`object08`, `object2401`, `object2402` and `object2403` define the
sloping banks. The two upright panels face opposite ways. The middle
plate has a readout above a square access cover. Inspect `bank`,
`selector`, `meter`, `return_panel` and `bearings`. The first paired
review caught missing diagonal metal corners, round lid markings,
washed-out cases and overly dark interiors. The revised build uses
the actual folded edges, cooler scuffed enamel and pale inner linings.
Terra's second comparison found the case paint still cooler and more
evenly mottled than the patchy ivory original. Check the proportions
of the middle control legends too. The split deck pads and room
lighting still need their own passes.

All 58 clearance tests passed. In throwaway jobs, moving the first right
case 82 mm toward the locker failed `locker`. Placing the last case at the
original X failed `fallen`. Only 04a and its textures changed in the pack.
All 136 captures at 1600 × 900 had active RT and AO. In isolated
third-person play, both containers opened and the player walked 7.25 m
in four seconds and back in another four in both modes. The camera
held steady after stopping. Switching the preview off and on restored
all 46 nearby groups and 5,457,851 traced room triangles. Scripted
combat and hatch traversal still need campaign play.

Full room detail rose from 562,890 to 592,352 triangles. At 1080p
with full RT on the RTX 4070 Ti SUPER, the four-view mean across
`station`, `crate`, `bank` and `box` was 155.4 and 155.8 FPS on the
ceiling build. The first new run averaged 158.6 FPS with three hitches
in `station` (118 ms maximum, 12.41 ms p99). Two fresh repeats averaged
161.5 and 161.3 FPS with no hitches, worst p95/p99 of 7.62/8.05 ms.
Peak opaque draws went from 179 to 177. Peak reported resident memory
was 3113 MB before, 3251 MB on first run and 3137 MB across repeats.
These short fixed-camera tests do not measure campaign performance.

## Transfer station · 04a · ceiling equipment · 19 December 2026

**Keep for player review.** In K1 `end_m01aa`, compare the
[56 matched views](reviews/transfer.toml) with the original on the left.
Read `ceiling_run` and `ceiling_back` first. The burgundy arches frame
three groups of four grey housings. Follow both feeds from the split
island to their sockets between the middle pair of lids. These high
panels could be service indicators. The specific function is unconfirmed.

Terra's original-only review located six instrument faces in the roof
views. The installed room's `object2372` and `object2378` resolve the
occlusion. Four faces point down and four are set into inclined ends.
Check `mid_inner` and `fore_inner` for the two hidden by their neighbours.
Preserve the unequal gaps along the centre and the direction change at
the forward bank. Keep the 2.55 m local ceiling datum, the 2.21 m lids
and the folds of `object2374`. Use the quarters' pressing dies with
the cooler metal finish of the transfer station.

The first paired review found dark, sparse controls. The trim also
cast an oversized shadow on the lid. Seat the surround inside the cut
edge and bring back two fine rows of pale backlit legends. Terra
accepted the revised fit and readability. Individual markings are
simpler and the indicators differ in colour. The middle bay still
receives less light than in the original. Revisit the falloff during
the lighting pass. Cargo and deck finishes remain open.

All 54 clearances passed. Lowering a wedge 70 mm or pushing it inward
412 mm failed the corresponding overhead or feed clearance. All 112
captures at 1600 × 900 had active RT and AO. Only `m01aa_04a` and its
material bindings changed in the preview.
In the isolated third-person harness the player walked 7.25 m in
four seconds and returned to the starting point in four seconds
in both modes. No camera drift was visible after stopping. Live
switching restored all 46 near groups and the initial RT triangle
count. Scripted combat and hatch traversal still need campaign play.

Fresh 1080p full-RT launches on the RTX 4070 Ti SUPER averaged 188.6 FPS
before and 183.7 FPS after across `ceiling_run`, `roof_mid`, `roof_fore`
and `ceiling_back`. Worst view p95/p99 moved from 7.20/7.78 ms to
7.72/7.98 ms with no reported warm hitches. Peak opaque draws rose
from 258 to 260 and sampled resident memory peaked at 3167 and 3154 MB
respectively. Full detail rose from 544,168 to 562,890 triangles.
These are short, fixed-camera samples.

## Transfer station · 04a · arches and side hull · 19 December 2026

**Room open for review.** Use the [40 matched views](reviews/transfer.toml)
in K1 `end_m01aa`. Check `east` and `west` for spacing, `aftleg` and
`foreleg` for the horizontal stripe at the light wells, and `run`, `foot`
and `soffit` for the returns at each end. Follow the two aisles around
the split island. The Republic crew would have stood on the raised grates.
The cargo and casualties obstruct some stations during the attack.
The instruments' specific duties remain unknown.

Terra identified the faceted burgundy structure, luminous inner crown,
short vertical lights, pale waist stripe, shadow above the horizontal
lights and deep wall bays in the original alone. Measurements from the
installed room model show **three** transverse ribs. The two-frame layout
in the previous preview followed the floor divisions. Use the inner shell
of `object2398` and the lights of `object2352` and `object2371` instead.
The centres along local Y are −3.492, 1.608 and 6.708 m. The .114–.481 m
stripe continues across the legs at the height of the wall tubes.
Keep the leg lamps behind the cheeks. The first pair of bays has plain
lower panels (`object2389`). The next two pairs have sloped three-part
instrument banks (`object2401`, `object2403`). The shared floor and the
other rooms' arch library keep their own spacing.

The paired review retained the rhythm but flagged the smooth piers,
weak console silhouettes, lamp ends and a sharp edge at the tread.
Recess the light between two stops, press the cheek as one sheet, and
carry the pale return down to a metal shoe. The forward starboard shoe
turns back above the tread to clear the fallen soldier's boot. The
crates, actors, collision, doors and table keep their previous locations.

**Keep for player review.** Terra's final still-image check retained the
dark upper recess, panelled piers and metal feet. The shot beside the
soldier exposed a triangular fold. Splitting the facing and its backing
at the top of the console resolved it. The ceiling equipment, cargo
finishes, floor pads and brighter ambient light still warrant review.

All 45 clearances passed. Negative checks rejected the older arch in
`crown_0` and the straight shoe at `fallen`. Full and isolated Blender
exports agreed on positions and normals. UV deviations were below 1e-6.
All 40 pairs at 1600 × 900 had active RT and AO. In the isolated
third-person harness, four seconds walking forward and four back
covered 7.25 m each way in both modes. The player returned to the start.
Live switching restored all 45 near groups. Combat, door travel and trunk
use still need scripted play.

On an RTX 4070 Ti SUPER, fresh 1080p full-RT runs across `entry`, `aftleg`,
`controls` and `reverse` averaged 174.2 FPS in the island build and 179.6
here. Worst view p95/p99 went from 8.01/8.54 ms to 7.47/7.83 ms, with
zero reported hitches in the warm samples. Maximum opaque draws went
from 261 to 257 and peak sampled resident memory from 3190 to 3179 MB.
04a at full detail went from 632,264 to 544,168 triangles.

## Transfer station · 04a · centre island · 19 December 2026

**Room open for review.** Use the [28 matched cameras](reviews/transfer.toml)
in K1 `end_m01aa`, room `m01aa_04a`. Compare the original at left with
the remaster at right. Use the quarters and first crossing to judge surface
depth, paint and light falloff. Keep 04a's own layout and visual priorities.

The original-only Terra review identified a low, split island with two
ceiling feeds, striped red arches, and three-part sloping control banks.
The hatch should remain visible beyond the island. Crew could work along
either side and reach the cargo. The exact job of the island is unknown.
The casualties belong to the attack and the clear aisles matter in combat.

**Island.** The original room survey puts the two rounded tops about 8.56 m
end to end, 2.06 m across and 0.78 m above the deck. The previous overhead
screen obscured the view and its stand closed the slot between the drums.
Restore the narrow longitudinal split, paired wraparound lights and slim
feeds in line with the split. Inspect `plan`, `ends`, `north`, `drums`,
`posts` and `undercut`. The edge returns, sockets and captive pulls are
inferred construction details. The separate freight assembly stays in 10a.

Terra's first paired review kept the silhouette and flagged the looping
marks on the top and flat, bright light bands. The hatch material carried
door stampings onto the worktop. Plain hull enamel then read too warm.
The revised leaves use blue-grey pressed metal and the narrower lights
sit in metal surrounds. Terra's recheck kept both changes. The bands are
still more uniformly bright than in the original. Revisit their falloff
when matching the rest of this room's lighting.

**Checks.** All 26 clearance volumes passed. Substituting the previous
table in a disposable build failed `drum_gap`. The 28 pairs at 1600 × 900
had active ray tracing and AO, with no failed or pending pipelines. In the
isolated test module the player walked 7.25 m along the right aisle and
returned to the start in both modes. A live off/on cycle restored all 43
near groups. The four static full-RT views (`desk`, `table`, `profile`,
`reverse`) averaged 142.1 FPS on an RTX 4070 Ti SUPER, previously 142.5.
These measurements cover the island pass only.

**Still open in 04a.** Check arch spacing and the white waist stripes
against the original from both doors, then the ceiling blocks, hull and
console recesses. Terra found the cargo and controls too repetitive and
bright. Review access to the trunk, the deck at both thresholds, lighting,
combat and both moving doors before signing off this room.

## Command and evacuation · 19 December 2026

**Keep for player review.** Use the [88 matched views](reviews/command-evacuation.toml)
in K1 `end_m01aa` and `end_m01ab`. Start with `quarters` and `cross` for
the pressed hull, recessed lights and continuity of the deck at a bend.
Use the original on the left throughout. The earlier remaster is only the
performance baseline. The surveys, shipped actors, doors, signals and
walkable volumes locate the action. The exact duties of the secondary
consoles are inferred.

| Space | Landmark and use | Check in the paired views |
| --- | --- | --- |
| Transfer and relay rooms, 04a and 08a | Keep the cargo off the console treads. The live island signal and four amber indicators must lead the eye across the power room. | `transfer`, `relay`, `signal`, `airlock` |
| Duel and connecting halls, 06a, 08b and 08c | Leave the floor clear for the confrontation and the blast. The side hatch is damaged. The far end is a sealed pale curve with a red tongue. | `duel_entry`, `duel_branch`, `duel_throat`, `duel_end`, `exit` |
| Bridge, 07a | Preserve the long axis, side windows, amber scopes, sunken helm and twin banks of seats. Split the tread pads at the well. | `bridge`, `seats`, `helm`, `cockpit_seated`, `pit` |
| Stores and crew stations, 10a and 11a | Keep the freight island and accessible loads distinct from the two outward-facing rows of five crew seats. | `table`, `side`, `repairdesk`, `work` |
| Launch gallery, 12a | One occupied iris against three deep tubes. Keep the blue console separate, the sloped approaches clear and the release free to move. | `berths`, `pod`, `lifeboats_boarding`, `lifeboats_hinge` |

Terra's original-only reading identified the quiet cool deck and continuous
light belt, the bridge window silhouette, the two distinct islands and the
four sleeves. The duel location needed confirmation from the room survey
and actors. The independent paired review first requested revisions. It
flagged a second jamb hiding the damaged hatch, the missing bright window
edge and overly uniform service rooms. After removing the jamb, restoring
the recessed rim, rolling the shoulders into the ceiling and reducing deck
glare, Terra judged the result worth keeping. The darker divisions in the
duel light strip, warmer freight bay and heavier pod dividers remain the
main differences. If the pods feel enclosed, narrow the divider cheeks
first and retain the release travel check.

The four equipment rooms share the same ceiling bay registration and
reject indicators across a frame. The nine recipes passed 372 placements
and 220 clearance checks. An isolated widened duel aisle correctly failed
on the frame. All 176 stills settled at 1600×900 with tracing and AO active.
The staged third-person walk reached 7.25 m down the duel hall in each mode
and returned to its start. Toggling in place restored all 63 nearby groups.
These are staged checks. The full campaign, companion routing, actual
boarding transition and scripted hatch travel still need playthrough review.

The launch gallery walk covered 7.25 m each way too. Both walks used
1600×900, 1.7 s idle, 4 s forward, 1.1 s stopped, 4 s back and 1.8 s idle.
Return error was below 0.02 mm. Neither remastered camera moved more than
0.001 engine units between the two final samples.

Separate uncapped launches on an RTX 4070 Ti SUPER, Vulkan, 1920×1080,
enhanced lighting, full RT and full SSR. Each stationary sample ran for
three seconds after settling. The seven-view mean was 171.0 FPS in the
previous preview and 174.7 here. Short runs vary. Two hitches in
`duel_fire` did not recur on a fresh launch (6.03/6.26 ms p95/p99).
The previous preview had five hitches in `repair`.

| View | Previous FPS | Current FPS | Current p95/p99 ms | Opaque draws | Resident MB |
| --- | ---: | ---: | ---: | ---: | ---: |
| duel_entry | 171.0 | 164.5 | 6.96 / 7.38 | 425 | 2922 |
| duel_fire | 162.7 | 161.9 | 6.64 / 8.22 | 293 | 3099 |
| bridge | 171.7 | 176.5 | 6.32 / 6.92 | 122 | 3211 |
| signal | 177.4 | 183.5 | 6.14 / 6.49 | 150 | 3248 |
| table | 172.6 | 175.9 | 6.28 / 6.46 | 215 | 1726 |
| repair | 155.6 | 176.5 | 6.41 / 8.36 | 162 | 1922 |
| pod | 185.9 | 184.4 | 6.15 / 6.54 | 61 | 1980 |

## Light across the ambush route · 18 December 2026

Use [22 matched views](reviews/crossing-light.toml) in K1 `end_m01aa`.
The original-only Terra inventory found a bright continuous lamp belt,
burgundy ribs and cool, softly shaded deck plates. In `end_room5`, follow
the six beats from the hatch through the ambush. Keep the orange figures,
live drum and the exit beyond the two silhouettes on the ramp readable.
Leave the flash to the battle script. The stills give no clear evidence
of a continuous steam jet.

Terra's first paired review found a dark blue pool in `cross` and `plan`
and a weak return at the uphill hatch. Check for a lighter centre under
the ring with four soft lobes extending into the aisles. Compare `rise`
and `down` for the staggered standby lamps, then `crown` and `returning`
for the transition to full light. Keep the deck reflections broad. A
second bake recovered the centre but gave the enamel a green cast.

The thin suspended residue near the scorched bend and jammed shutters is
an interpretation. Each optional `air_pockets` row contains a room-local
centre and three radii in metres, followed by the peak relative density
in (0, 1]. Leave half a voxel clear inside every probe face. Check the
blue channel of the air volume for zero added density at the six borders.
The existing irradiance grid supplies the light. Keep the ramp clear.

The final paired Terra review found the strips, burgundy belt and route
consistent. Some upper curves are brighter and flatter than K1, and the
stars are fainter in the gallery. Keep these differences on the review
list. All 69 clearances passed. The baked volumes had zero extra density
on all six faces and throughout the ramp. The build rejected a volume
that reached into the outermost cell. Check the failed shutter from both
sides of the crossing before making its surroundings any hazier.

## Battle damage around the crossing · 18 December 2026

Use [22 matched views](reviews/battle-wear.toml) on the K1 command deck
during the ambush. Preserve the continuous lamp belt, the circular failed
hatch and the dry stretch around the live canister. Keep the original
pair flanking the central floor stamping. The broad patch under the
distributor reads as shadow and stays in the lighting pass.

The original-only Terra inventory found scattered groups of small pits
and radial soot with quiet enamel between them. In the shipped models,
`m01aa_05a` has 19 floor quads on `object5046`. Its footprint crosses
both room boundaries. This supersedes the earlier instruction to keep
that mesh. Put 11 marks on the crossing, five on the forward approach
and three beside the gallery. Nudge the outermost hits clear of the drain
and plate joints. Follow `plane21` for the upper strike above the drum
and `m01aa_10` objects 188 and 201 for the bend. Scuffed primer, heat
staining and the depth suggested by the normal maps are interpretations.
The canister explosion and the characters remain under script control.

The first paired Terra review caught uniform black dots, missing groups
on the outer bend and a triple hit too high above the canister. Check
`near`, `paired`, `breach` and `high` for the wider, lighter residue,
the glancing strikes and the single shoulder mark. Check `rake` and
`plan` for seams. Keep damage off the repeating deck material.

In the final paired review Terra found the marks stayed on the curved
panels between views. The impacts still read darker and sharper than K1
at distance. The main hit over the drum is visible, the faint mark to
its left is hard to pick out. Recheck those two together on any relight.

All 19 deck marks kept the original triangle positions and normals.
Border pixels matched the clean finish on all three maps. All 56
clearance checks passed. Walks through the crossing in both directions
ended at identical positions with the remaster off and on. The 24-second
recording covers six live switches. A full campaign run remains untested.

## Damaged hatch leaves · 18 December 2026

Use [20 matched views](reviews/damaged-hatches.toml) across both modules.
The original-only Terra review found a long horizontal tear with a short
upward branch and clustered punctures below the left controls. A smaller
tear sits above the right indicator. Both show narrow strips of metal,
dark centres and diffuse soot. Keep the curved black centre band separate
from the damage. The five failed doors repeat these marks in K1.

In the first paired review Terra read the broad triangular cuts and even
bars as vents. Break the webs at different heights, preserve the horizontal
split and scatter the soot along each torn edge. The second review found
both clusters legible at range and at grazing angles without visible
clipping. The soot still reads darker and the upper strike a little more
compact than in the original.

The penetration depth is an interpretation. Inspect `lower`, `upper` and
`torn` together. Each opening must pass through both front layers, expose
metal or a dark liner and stop before the back plate. A ray at each of the
six puncture centres met the liner 41 mm behind the paint on every door.
The mask uses the same closed-leaf outlines as the cutters. Check that the
scorch follows the cut after both the model mirror and the image row flip.

All 83 protected volumes passed. Only the five `dor_lhr02` rigs changed
in the preview room data. Each gained 3,204 triangles and lost four
surfaces. The three shared compressed maps add 3.4 MiB. Compare the
polished maps against a full room bake before judging the grain.
The final comparison matched the baked canister-room rig and maps.
Terra still found the damage sharper and more regular than the original,
especially at a slant. The gallery walks reached the original stops in
both directions with a stable idle camera. All six timed toggles returned
to remastered. One earlier capture crashed in the NVIDIA EGL library on
exit and completed on retry. These staged checks exclude campaign travel.

## Hatches on the crossing route · 18 December 2026

Use [24 matched views](reviews/approach-hatches.toml) in K1 `end_m01aa`.
Read the clean seals as the way forward and the two scorched shutters as
dead ends. The original-only Terra inventory found flattened tops and
sills, white segmented light inside the jambs, pale end walls with separate
burgundy corner blocks and a reversed division between the moving leaves.
The original transfer side in `dispatch` has a solid burgundy panel beside
the lockers. Keep that exception when reusing the corridor pressing.

The first paired pass exposed projecting rings on the other side of each
live opening. Review `reverse` and `beyond` from the adjoining rooms, too.
On the transfer side the first lighting bake sampled both hidden edges
of the panel and left its entire face almost black. Align the panel with
the locker wall and sample across the exposed face. Terra found no obvious
clipping in the revised pairs. The panes look broader and whiter than
the original cyan strips. The old damage also has a wider soot stain.

All 103 protected volumes passed across the six rooms. The unshortened
return at the canister failed the shutter check in a negative test.
Third-person walks through the window gallery reached the original stop
in both directions and the idle view held still. The staged transfer hatch
opened through the new surround. The ambush reached the original camera
and player positions. With the ramp door unlocked in the isolated travel
profile, the duel began and the uphill hatch opened behind the fighters
in both modes. This test skips the campaign unlock conditions.

## Crossing deck and drains · 18 December 2026

Use [the 33 deck cameras](reviews/approach-deck.toml) from the forward hatch through the ambush to the gallery and uphill exit. Keep the sightline to the crew and the next door clear. Terra's original-only review identified blue-grey stampings, short paired slots, narrow transverse grilles under the red curbs, dark threshold pads and localised blast marks. Drainage is an interpretation of the paired grilles. The original `lhr_flr01` spans objects 132, 243, 179 and 02. Object 159 has three octagonal pads at the first hatch. The gallery and ramp each have four, and the failed hatch has two. Keep object 5046 for the original floor strikes.

The first paired review caught two departures in `plan` and `foot`. Even illumination flattened the crossing and the blades disappeared into the dark channels. Restore the shadow under the centre panel, soften the room boundaries and use a narrow brace over lighter recessed blades. Inspect the inside and outside drains separately. Check for a change of light or broken stamping at `join` and `west`.

The 15 deck joints matched within 3.5 mm, including the survey offsets at the three neighbouring rooms. Replacing the port turn with a straight track in a test recipe failed at the first uncovered foot track. All 65 protected volumes passed. Across these four rooms the full-detail count fell from 2,628,960 to 2,359,470 triangles compared with the hull preview. This measures packaged geometry. Check frame time separately.

Inspect `blast` and `start` for a dark line across the deck. A raised joint obscured the final row of lighting samples. Keep the support below the walking surface. Both isolated third-person walks through the window gallery reached the original endpoints and the idle camera stayed still. On an RTX 4070 Ti SUPER at 1600 × 900, the two remastered mid-walk p95 samples were 17.93 and 17.91 ms. The start of each run included hitches and other captures overlapped parts of the test. Repeat with a dedicated run before drawing performance conclusions.

**Keep for player review.** Terra found the revised inset grilles, blast marks and centre shadow coherent. The bend still reads brighter and the primer wear is subtler than in the original. The staged hatch ambush ended with identical player and camera positions in both modes. An intermediate headless capture faulted in the NVIDIA driver after quit. The retry and all three final comparison batches exited normally. Full campaign progression remains unverified.

## Hull walls and ribs at the crossing · 18 December 2026

Use [the 34 matched cameras](reviews/approach-hull.toml) to check the four approaches in `end_m01aa`. Terra's original-only review identified the pale curved panels, narrow white waist lights above the burgundy rail, flush lower straps and inset lozenge lamps. The source keeps the panels intact at the bends. The location and density of individual impact marks are approximate.

In the paired review, follow the waist lights through both turns and look along the window dividers from both ends. The second pass separated the panes, reduced the ramp lighting and restored local scorch marks. The final close-up at `breach` shows a more compact upper impact than the original. The window recesses still read darker and the shading along the walls is softer.

The raised sill tapers at the inside turns. The rib beside the failed hatch canister moves 20 cm towards the crossing to clear the low battle camera. Keep the original clearance volumes when recooking. Check the nine liner variants and all eight curved ends during export. The four room checks passed all 65 clearances. Isolated gallery walks in both directions ended at the original positions, as did the camera and party leader after the hatch ambush. A campaign playthrough remains open.

## Four approaches to the crossing · 18 December 2026

**Keep for gameplay review.** In [the 29 paired views](reviews/approach-ceilings.toml), follow the ambush route from the forward hatch, look down the damaged arm, then check the window gallery and uphill exit. Terra's original-only inventory found paired edge lights, dark longitudinal channels and a burgundy centre with framed wells along the straights. The solid cover sweeps around the bends. Pipe counts and the exact spacing of the wells are inferred.

The independent paired review found the runs continuous. The darker channels and brighter, more sharply divided lights change their visual weight. Check the bar in `slope` against `rampjoin`. It is the shoe between the straight and curved diffusers. The recessed backing spans the 3.5 mm offset at the ramp. The overhead emergency fixtures stay out.

The 13 internal joins matched within 0.006 mm at the light and shell reference points after bending and grading. All four crossing connections were within 3.5 mm. The 65 protected volumes passed. The isolated third-person gallery walks ended at the same positions with the remaster off and on, and the scripted hatch battle returned the same final camera and player positions. A full campaign run remains open.

## Four-way crossing ceiling · 18 December 2026

**Keep for ceiling review.** This replaces the retained distributor in the previous pass. During the K1 command deck ambush, the party comes around the bend into `m01aa_05a` and looks across the intersection towards the ramp. Preserve the route, the live explosive canister, the hatch rigs and the views used by the battle script.

Terra's original-only review identified a quiet burgundy square, four perpendicular pipe bays and curved white corner lights. See `plan`, `north` and `west` in [the paired views](reviews/crossing-ceiling.toml). The local survey puts `object2267` above the red cover and `object2219` along the edge. The sleeves and fasteners are inferred service hardware. The source does not establish what runs through each line.

One Blender assembly replaces the five overlapping ceiling pieces. The deck access remains circular. The fixed enamel has its own finish because the shutter material repeated four dark wear marks across the cover in the first lit review. Terra's final comparison found a continuous return and the original cross readable again. The pipes still read broader and darker than the original, with a lighter frame. Judge the panel contrast again when reviewing the neighbouring straight runs.

The crossing uses ceiling-height light pockets to lift the shaded metal. The seventh value is a linear multiplier from above zero through four, with one neutral. Check the opening and the uphill end for spill. All eight light ends and 96 conduit ends passed the export check. Eleven matched views and the isolated scripted battle passed, with matching final camera and player position. Full-detail geometry went from 676,490 to 614,390 triangles. The other sixteen room bundles were unchanged.

## Clear passage ceilings · 18 December 2026

**Keep for the beacon removal.** This supersedes the earlier notes about retaining the overhead alarms. Review `reviews/spire-ceilings.toml` with original on the left and remaster on the right. It covers command deck rooms 02a, 03a, 10, 05a, 09, 06b and 06a and starboard room 09a.

The crew need clear routes between stations during the attack. The original-only Terra review identified the burgundy ceiling panels, recessed banks of parallel lines and continuous cool edge lights through the turns. The images alone do not establish what each conduit carries. The added alarms competed with that rhythm. Remove the seven suspended units, supports and pulse sources. At the crossing, remove the eighth lamp and cage beneath the distributor. Keep the bearing cap, white annulus, local equipment indicators and failed wall lights.

The independent Terra review of 16 matched views found the closest match at the ceiling junction, with no clear orphan mounts or stray light at contact-sheet scale. The later grilles are darker and more uniform. The circular distributor remains an interpretation where the original has rectangular conduit bays. Review `crossing` and `bearing` before changing its shape.

The assembled preview went from 187 pulsed material entries to zero. Original mesh cuts, equipment anchors and indexed door geometry were preserved. The hatch and junction walks reached matching endpoints with a stable idle camera in both modes. The live switch was tested separately. These checks cover the inspected routes and views, not a full story playthrough.

## Junction beyond the crew passage · 18 December 2026

In K1 `end_m01aa`, room `m01aa_03a`, look across from the second hatch, walk the long passage and turn towards the two power units. The original-only Terra inventory found a continuous rolled shell, a burgundy belt, bright curved edge lights and alternating red covers and recessed conduit banks. The original is too dark to identify each broken component. The room survey puts the transverse opening between Y 1.62 and 3.96 m and the corners at −2.19 and 7.77 m. The pale hull opposite the entry and beside the power units stays intact. The two dead ends carry the damage.

The first paired review found a mostly solid red ceiling. Wider wells, pale rims and three exposed runs meeting a common cover recovered the transverse rhythm. The next review kept the curves but found both dead ends too bright. The revised apertures use lifted pieces of the same pressings, inset service lines and a dim reserve circuit. The loose panels hid the torn edges on approach, so the surviving webs now sit towards the incoming frame. Exposed webs now have asymmetric sheared profiles. On their bare edges alone, the bake retains more of the light from the working passage. These faces still receive contact shadows and have no emission. The beacon and its crossbar remain an interpretation. Both saddles terminate at the overhead structure. The underlying blocking geometry, existing wreckage, navigation and game events are unchanged.

Use [the 33 matched cameras](reviews/junction-hull.toml). Compare `entry` and `hull` opposite the door. Check the elbows in `junction`, `rise` and `west`. Inspect the folded edges in `port`, `starboard`, `armleft` and `armright`. The first lit frame should remain distinct from the reserve strips. The turn lights should continue around the corner without a straight crossbeam blocking them.

Build `03a` through `ship.py`. The new junction library shares the straight passage’s liner, galleries and pipe layouts. The generator checks the 24 curved pipe ends and the folded sheets against the nearest rib. The checks rejected a 2 mm displacement and a deliberately obstructed route. The real job passed all ten clearance volumes. The bake uses 44 streamed groups, 916,828 base triangles and 1,818,040 at full detail, down from 54, 981,776 and 2,077,208. Compressed maps increased from 87.5 to 88.5 MiB. The other 16 packed rooms, junction cut list and furniture bindings matched the preceding preview.

**Keep for player review.** Terra found that the pale broken edges read at gameplay distance in `fracture`. They still form a more regular arc than in the source. On the oblique `armleft` view the web turns edge-on and the exposed lines are easier to see than the break. The red alarm also draws more attention than the original ceiling. Check these three angles before treating this as final.

The staged player reached matching endpoints in five off/on walks, including both directions through the junction and an open entry hatch. Idle camera frames matched after each stop. A four-second recording switched off, on, off and on in one session. The long walk was repeated on the installed preview after a test process stopped early. The campaign encounter and door scripting still need a normal playthrough.

At 1600 × 900 on the RTX 4070 Ti SUPER, the highest midpoint p95/p99 across the capped walks was 17.67/18.68 ms off and 18.71/20.38 ms on. Peak reported footprint was 1,699/3,713 MB, respectively. Mean opaque draws at the midpoint ranged from 171–197 off and 248–276 on. Both modes hitched during startup. The midpoint and stopping samples recorded one hitch off and three on. The views, logs and per-run measurements are in the local `context/artifacts/2026-12-18-junction-hull` folder.

## First corridor and junction liners · 18 December 2026

**Keep for review.** Use the [22 paired views](reviews/passage-enamel.toml) in K1 `end_m01aa`. The source-only Terra review traced a low pale rolled shell with a burgundy waist, lozenges above the red straps, dark drains and a quieter central path. Preserve the local failure beside the droid, readable access through the hatch and the contrast between the route forward and the two failed ends. The small marks in `close` look like fasteners and finger tabs. Their exact function and the depth of the recesses are interpretations.

Rebuild the passage liner library for both 02a and 03a. The two press patterns share one enamel map. Keep the die coordinates on the loose pieces at the droid. Check the rail tangencies after export and both circuits in the junction. The paired review caught prominent pulls, projecting frame feet and bright failed ends. The revised `close`, `bay`, `advance`, `side`, `south` and `turn` pairs passed a second visual check. The finish remains cleaner and the brace more visible than stock. The dedicated switchboard and damaged junction assemblies retain their earlier designs.

At full detail 02a went from 727,806 to 537,442 triangles and 03a from 2,467,652 to 2,077,208. The normal streaming budget gives 22 and 54 detail groups respectively. The junction gains 3.3 MiB of compressed maps. Walk both ways across the open second hatch and along the junction, then stop and compare idle cameras. In the isolated test profile the four paired walks reached matching endpoints. The 1600 × 900 headless runs on a 4070 Ti SUPER had cold-start hitches. After the initial samples the remaster recorded 17.3–19.0 ms p95 with no further hitches on these short routes. Check campaign timing separately.

## Crew quarters and first passage materials · 18 December 2026

Use the [22 paired views](reviews/cabin-metals.toml) in order. Start with the original cabin. Check the dark deck, burgundy frames, pale wall panels and small amber controls at standing height. Compare the same finishes in the brighter passage. The visible grain should change with the light. Check that wear tracks the folds of both the lit and failed ribs and stays off the middle of each painted face.

In gameplay, face the personal locker from `12.27,21.91,-1.27,180`, look down and open it. Check that the two pressings and paired fasteners move with the lid. The first paired review caught a black liner obscuring the interior. Keep the tray and inner skin legible in the blue light, with the dark gasket confined to the rim. Cross the hatch from the cabin, walk past the droid in both directions and check a stationary live toggle. Watch the brighter white panels for lost detail.

## First passage outside crew quarters · 18 December 2026

**Keep the hull and lighting for review.** In K1 `end_m01aa`, room `m01aa_02a` connects the cabin to the first junction. The original-only Terra review identified the pale rolled shell, long burgundy waist and toe, bright upright lozenges, twin overhead runs and local failure at the repair droid. The room survey locates four frame stations on each wall at 4.708 m intervals. Each 420 mm frame leaves space for four pressings between stations. The depth of the pressings and the service connections behind the torn edges are interpretations.

The paired Terra review caught lost debris and overemphasised repeating seams. The revised arrangement restores the bowed sheet across the drain, the distant broken end and the two pieces beside the droid. The final review found the asymmetry readable again. Keep the droid-side failed lamp dark. The centred emergency beacon is a previous art addition. Its housing hangs from the rails and its spill stays local.

Use [these 12 paired views](reviews/passage-hull.toml). Read the frame spacing in `entry` and `reverse`, the two broken ends in `angle`, and the perforated returns and conduit clearance in `deck` and `steam`. Check the exposed lines terminate in the sides of the opening. Walk from the cabin through the shared hatch, then back. Stage beyond the conversation trigger for an uninterrupted walk past the droid.

### Passage lighting

**Keep for review.** The original-only review identified bright longitudinal strips, cool pale returns at each hatch and a softer blue shadow under the torn sheets near the droid. Keep both approaches readable. The failed lamp and the damage should read as a local interruption during the attack. The stock views show the distribution of light. Individual light sources and shadow casting remain interpretations.

Use [the 16 lighting views](reviews/passage-light.toml). Check both hatches in `entry` and `returning`, then inspect `droid`, `cross` and `steam` for separation of the pale upper faces from their shadows. The first paired review found the bay too flat. A stronger shadow reached up onto the sheets. The third bake confines the strongest falloff to the deck and retains a slightly cooler repair area. Compare `second` and `third` from above for smooth transitions.

Reauthor the room with `passage.py` and rebake the entire passage. Each `light_pockets` row gives a local centre and three radii in metres, remaining linear light at the centre and the fraction of warm light shifted to cool. Pockets taper to the surrounding light with zero slope at their edges. The `cool_shadow` profile uses the pearl highlights and a bluer return in shade. These are static adjustments. Keep moving actors and the destructible conductor out of the baked shadow shapes.

### Return to crew quarters and exposed services

**Keep for review.** In the [22 matched views](reviews/passage-service.toml) check `level`, `port` and `arch` against the stock cool rim, muted grey face, asymmetric burgundy stripe and small amber indicators. The cabin owns the animated shutter. Each face receives a different pair of recessed lights, with the same paint and normals. The passage face has extra occlusion under the header and at the sill. The cabin side retains its cooler treatment. Check `cabin` for spill from the opposite jamb and walk through from both directions.

In `lower` and `lower2` follow the bundle between the jambs. The installed and displaced pressings explain the available space. The density and functions inside are inferred. Keep the lines behind the skin, the upper screen in place and the original white sheet, blue display and orange droid as the landmarks. `pipe_bank` checks the cross sections against the closed liner, backing and adjacent fittings. The gameplay clearance volumes separately protect the crew route. Rebuild both `LinerSteam` and `LinerBreach` and rebake 02a. Rebuild 01a with its moving props and openings for the hatch. See [the technique study](REFERENCE-STUDY.md) for design decisions.

### Junction crossing and loose pressings

The original keeps the crew route open on both sides of the junction. From the open hatch the player can see the next encounter down the main run. The old remastered ring hid the player near the jamb. A first recessed version revealed the player but the solid cheeks still hid the encounter. Follow the hull roll around both open sides. Set the lamps inside the reveal. Keep the matching pale belt and burgundy corners, with the light across the centre of the deck between the ties from `object2761`.

With the junction hatch open, walk from X 28.90 along Y 20.72 facing 0 degrees and stop at X 41.417. Check the whole silhouette and the sightline past the player. Reverse the walk from X 42.10. The `side_camera` and `junction_view` volumes in `junction.py` check different failures, both reproduced on the old assembly. Keep them in addition to the walking clearance. Rebuild the Junction library and the 03a bake when changing this return.

The original-only review found a quiet central lane, loose pale sheets and small impacts beside the droid and conductor. The pulled retainers are an interpretation of how the existing sheets came free. Their spacing comes from the intact pressings. Leave the power unit, droid, steam and scars to the game. Rebuild the passage liner and 02a for changes to the fasteners.

Use [the paired inspection views](reviews/passage-watch.toml). In `downline` and `upline`, check the view past both ribs. Inspect `edge` and `back` for exposed gaps and shading at the curved returns, then `above` and `sill` for the tread. Use `tab` and `loose` to check the broken keeper against the empty seat. At `entry` the damage should remain secondary to the escape route.

### Pressed passage deck

**Keep for review.** The original-only Terra review found shallow linked roundels, tapered flutes and paired slots in a continuous cool grey sheet. The K1 room survey puts the four `LHR_flr01` meshes between Y −2.173 and 2.185 m. Their texture coordinates centre the pattern on the aisle. The new sheet finishes two repeats per 4.708 m bay to keep adjacent edges aligned. The shallow relief uses material maps. The edge channels use paired recessed strainers. Short primer scratches interpret the worn finish. The existing impact decals remain local to the attack.

The first paired review flagged long scratches and a harsh grille pattern. The second accepted the shorter wear marks, muted grey-blue and plain metal flutes. Compare [the 16 deck views](reviews/passage-deck.toml) at walking height and from above. Check `first` through `fourth` for jumps in the die pattern and `drain`, `mat` and `threshold` for contact at the edges. Use the lighting views above to judge the final shadows.

Rebuild both passage libraries and the full corridor bake. `check_deck_joins` checks coverage, height, normals and wrapped UVs across the exported pressing. The threshold rubber uses `rs_footing`. Keep `rs_pad` for the fitted vinyl on the bunks.

### Passage hatchways

The original-only Terra review identified broad pale end walls, burgundy blocks with small curved corners, a thin segmented rim inside each opening and four dark pads with clipped corners. Keep the opposite handedness of the two shutters. The new pressing and rubber finish interpret the surface detail. Both corridor faces share `PassageCabinSeal`. The cabin and junction own the far sides.

The first paired review caught a charcoal band across the pale wall. Both vertex samples sat under trim. Follow the coloured edges with separate samples on the exposed enamel when baking the wall. The second review found the colour balance restored. The header and sill are still more angular than the original.

Compare [these 14 paired views](reviews/passage-seals.toml), especially `lip`, `crown`, `heel` and `mats`. Recheck the approach and the return for each hatch during gameplay. Keep all the fixed parts outside the shutter slot and the five light panes per side inside the curved return. See `check_hatch_lenses` in `cabin_layout.py`.

### Overhead service pipes

The original-only review found unequal blue-grey pipes, fine dark lines, short transverse interruptions and patchy surface wear in the recesses. The exact fittings are unclear. The new sleeves and retaining straps interpret those marks. Keep the pipes recessed behind the lamp rails. Leave the burgundy spine and the exit as the larger shapes.

Use [the pipe views](reviews/passage-pipes.toml) to check the broad jackets and narrow lines from below, across the next bay and along the two side runs. The first paired review found even streaks and flat crossbars. The next pass separated the finishes but looked chalky close up. Limit dulling to patches and keep the brighter rubs near the sleeves.

Regenerate `LinerKeel` and rebake `02a`. The exporter checks sleeve clearance and compares positions, normals and wrapped UVs at both ends of each side bundle. The bake uses three texture repeats per bay. The two new pipe finishes apply only to this assembly.

## Crew quarters

## Matching end-wall lights · 18 December 2026

**Keep the shared upper bank.** The original-only review found four bands at each bed and behind each desk hood. The hoods obscure the inner ends. The two lower desk lights and the vertical divider serve different openings. Keep those distinctions. The paired review found the first bunk revision too hazy. Matching the glass and tracing the light spill along the tapered edges restored the visible recess. The new strips still read a little whiter than the originals.

Regenerate both `Headwall` and `Stations` when editing the shared bank, then rebake the cabin. Use [the lamp views](reviews/quarters-lamps.toml) to check both mirrored pairs, including the side return in `rake`. Compare the glass in the wall plane. The shallower berth cavity changes the depth. The four upper profiles agreed within 0.1 mm in the evaluated exports. This pass reduced the full-detail room from 846,009 to 816,217 triangles.

## Integrated review · 18 December 2026

**Keep the cabin as the reference for the first corridor.** The opening view still reads as KOTOR's long, cool sleeping quarters. The low paired bunks and central console, three burgundy arches, four staggered overhead units, curved blue seats, paired amber stations and round side hatch remain legible. The brighter floor and softer shadow lift the footlocker out of the dark. The segmented cushions draw more attention than the originals. At close range the dark seat join is sharp and the blanket fold looks stiff. Both can wait for a fabric pass.

Use [the 35-camera plan](reviews/quarters-overview.toml) with `python3 tools/remaster/review.py --plan tools/remaster/reviews/quarters-overview.toml --binary <kjk> --bundle <pack-directory> --out <fresh-directory>` from the repository root. Compare original OFF on the left with ON on the right.

### Carry into the first passage

- Record the stock layout from both sides first. Count spans, openings, lights and service panels. Preserve asymmetry and each fixture's lit or unlit state.
- Keep the lamps recessed **inside** the hatchway. Check the moving leaves, crown and sill at grazing angles and in both directions of travel.
- Trace the deck joints and drains through the threshold. Check how cool cabin light gives way to the warmer hall on the same metal, including in greyscale.
- Keep controls reachable, storage accessible and the centre route clear. Inspect from a standing character's view and with a companion present before adding personal effects.

### Evidence and limits

The two visual reviews covered the original layout and then the paired views. A separate human recognition test remains open. The scripted wake-up used normal entry. Staged third-person runs covered the centre aisle, locker approach and open hatch in both directions. Independent runs can differ slightly in movement timing. The route simulation met 55/55 goals with zero blocked and one missing script (`k_pend_carth11`). It does not cover every party configuration or quest state.

At 1600 × 900 on a Vulkan RTX 4070 Ti SUPER with Enhanced lighting, the paced stationary test gave median frame times of 16.69 ms OFF and 16.67 ms ON over 602 frames after warm-up. The corresponding p95 values were 17.58 and 17.99 ms. Process footprint rose from 1,465 to 3,119 MB. This includes the loaded module. Measure on lower-end hardware before setting a target.

One headless still capture hit SIGSEGV in an NVIDIA compiler thread after the quit command completed. The repeated batch exited normally in both modes. Root cause remains open.

## Earlier prototype

The following pilot observations and transfer tests predate the integrated cabin and passage work.

### Gameplay findings

| View | What held up | Follow-up |
| --- | --- | --- |
| Scripted wake-up | The paired bunks, rib rhythm and backlit instrument wall remain recognizable. At the face close-up the head rests against the pillow. | Review the full sit-up and foot contact with other body sizes. |
| Bunk aisle | The player reaches the centre console between the two raised beds. Bedding, metal and luminous diffusers remain distinct while approaching. | Watch the player's silhouette against the pale slats. Preserve the quiet floor around the actor. |
| Footlocker | The low box remains in the original approach path. The player can reach the wall side. The lower shell reads darker against the new floor. | Weakest gameplay cue. Test a restrained edge highlight or slightly brighter latch from the tutorial angle before adding any detail. |
| Watch stations | The desk light draws attention beyond the curved seats. Seats retain their outline and the path stays legible. | Check companion turns around both ends of the banquette. |
| Pressure hatch | The red sweep, round opening and paired rim lights signal the way out. No obvious new obstruction in the approach. | The filmed approach ends at the closed hatch. Verify the full sweep, interaction range and rear view separately. |

These were scripted movement inputs driving the third-person player in an isolated view. The walk fixture bypassed the area entry script to keep the opening from taking over the camera. The scripted opening used a separate view with normal entry. Stills were selected from settled poses. A repeat of the same timed inputs can give slight camera and actor timing differences. No character, UI, collision, quest or installation edits were needed for the remaster.

For reproduction use `play --stage end_m01aa --camera third --lighting enhanced --headless --size 1600x900`, a matching playable state and `--at` from the table. Use `--moves '2s;2.4s w walk;1s;1.8s s walk;3s'` with the forward duration below, plus `--cmds 'wait 62f; film 7s walk 60fps; dump end; quit'`. The baseline comes first. The 25-second comparison trims 45 warm-up frames per shot. It has no audio.

| Shot | Starting XYZ and yaw | Forward |
| --- | --- | --- |
| Bunk aisle | `15.56,23.7,-1.27,270` | 2.4 s |
| Footlocker | `15.5,21.1,-1.27,180` | 1.6 s |
| Watch stations | `15.45,19.65,-1.27,90` | 3.5 s |
| Pressure hatch | `14.9,21.25,-1.27,0` | 2.6 s |

### Cost on one machine

K1, release launcher, Vulkan RTX 4070 Ti SUPER, Enhanced lighting, TAA, full SSR, PBR, 1920 × 1080. Separate launches without live switching. Two forward/back/strafe walks per mode, 602 measured frames per run after warm-up. Each pair uses the same inputs. The harness paced close to 60 fps. Times are milliseconds. Memory is the process footprint reported by KJK, not a VRAM measurement.

| Run | Median | p95 | p99 | Max | Hitches | Mean opaque GPU | Mean opaque draws | Footprint MB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original off 1 | 16.71 | 17.36 | 18.01 | 19.21 | 0 | 0.87 | 50.7 | 1,659 |
| Remaster on 1 | 16.70 | 17.38 | 18.08 | 45.29 | 1 | 2.31 | 71.5 | 3,536 |
| Original off 2 | 16.70 | 17.29 | 17.82 | 36.43 | 1 | 1.22 | 50.7 | 1,576 |
| Remaster on 2 | 16.71 | 17.31 | 18.02 | 18.80 | 0 | 2.29 | 71.5 | 3,571 |

The repeatable cost here was roughly 1.9–2.0 GB additional process memory and about 21 extra opaque draws. One hitch occurred in each mode across the two runs. No uncapped throughput, cold load, peak VRAM, live-switch memory or lower-spec result yet. The full cabin bake used 2,238,894 triangles including bake inputs, 52 materials and a roughly 197 MiB JSON manifest. Bake triangles are not drawn triangles. Profile decoded mesh copies, generated maps and residency separately. Test shared maps, lower tessellation on hidden faces, levels of detail and unloading before multiplying this budget across a module.

### Transfer and safety checks

- Rebuilding from the same exports with the shared style and importer matched the existing complete cabin output byte for byte. Regenerating the Blender collar, windows and lining with shared fittings matched positions and normals exactly. Maximum UV delta was below 0.000001.
- The second-room trial replaced one eight-triangle light strip with four placements of one new test fixture using a distinct resource prefix. It loaded alongside the cabin in one isolated K1 module. A deliberately incorrect expected count restored that strip to stock while the cabin remained remastered. This tests the pipeline only. The neighbouring hall has no finished art pass.
- The shared service port and air return also baked together from standalone Blender exports. Duplicate room, duplicate node and out-of-bounds placement checks rejected invalid inputs.
- Both uncached `endar_spire` route reruns met 55/55 goals with zero blocked. Both reported one missing script. An earlier invocation exited with code 139 after printing success. The paired reruns exited normally. Cause unconfirmed. This is a simulation check. A four-second viewer recording with both manifests loaded showed the cabin switching off, on, off and on again in one session. This exercised timed cues. A manual F10 press, full interaction travel and all quest states remain outside this check.

## Crossing curves and passage sills

Use [the crossing curve cameras](reviews/crossing-curves.toml) from both directions, including the low and overhead views. In the original K1 review Terra identified a flared pale lower wall, substantial horizontal burgundy base, narrow striped grille and clear walking deck. The inside turns had lost almost the full height of the base to make space for the party.

The elbow now draws the wall and its grille back together in plan. The blast camera bay uses a shallower flare. The four-way crossing uses continuous normals across the enamel sectors, with a single narrower panel return near the belt. Inspect the grille against the burgundy edge along the full turn. Checking only the two ends missed the original dip. The Blender checks sample the seats at 65 stations and reject reversals in the curve.

The first clearance pass flattened the middle of both turns. The low view across the soldiers made the resulting kink particularly clear. Check the shape of the whole bend from player height even when the seams and clearance tests pass.

## Light on the curved hull

Use [the crossing lighting cameras](reviews/crossing-shade.toml) with the same lens and renderer settings in both modes. In the original alone, Terra identified the continuous bright belt, a spreading shadow above it and a pale return below. The two offset dim sections on the climb silhouette the ambush against the hatch. Keep that rhythm and the dark centre of the crossing.

The strip lighting bake shades the enamel as it rolls overhead. Keep some indirect light on the underside and grade the deck separately. Terra found the first shoulder shadows too patchy in the paired views. Lifting the return above the four corners restored a smooth transition without washing out the walking lane. Watch the orange uniform at the foot of the ramp, where the face is still deep in shade.

## Inside turns and the uphill hatch

Use [the inside turn cameras](reviews/crossing-arcs.toml) for 13 matched original OFF and remaster ON pairs. Start with the low approach past the soldiers, then inspect both elbows from above. Terra identified the parallel sweep of the pale hull, burgundy toe and grated edge in K1 and confirmed continuity into the straights in the paired review.

Rooms 09 and 10 follow a quarter circle with a 5.47 m centreline radius. Keep the hull and deck edges at constant offsets. Check the radius at 65 stations and protect the walking route with 13 overlapping clearance boxes of half-width 1.72 m per turn. A single diagonal clearance across the bend can force a flat spot. Walk the bend in third person, cut back across the inside and play through the ambush.

Face north at x 29.18, z 0.17 with a 57 degree field of view. Approach from y 81.9 to 83.9 and retreat. Watch the hatch enamel and the shaded uniforms independently. The moving leaves used to brighten as the nearby lamps entered the camera's light list. Only the uphill hatch uses `probe_lit = true` on its fixture. Its local probe includes the ordinary lamps, so the renderer skips their second contribution and keeps combat flashes. Two short-range sources model the lit jambs. With rays disabled, the same enamel patch measured 147–148 out of 255 across nine samples, previously 66–147. Repeat the live switch and check the far and near views with rays enabled too.

## Full ray tracing in previews

Compare original art on the left and remastered art on the right. Keep the camera and full lighting profile fixed. Use the [reflection cameras](reviews/rt-reflections.toml) plus the uphill hatch from [the crossing review](reviews/crossing-arcs.toml). Check the cool hull, warm burgundy, floor engraving, shadow under boots and the silhouettes against the bright hatch. Use a separate raster run to isolate lighting cost.

The first paired review found the soldiers looked detached from the deck. The module viewer had omitted character meshes from the ray scene. After restoring them, Terra judged the contact shadows subtle and the soldiers better grounded. Keep the pass. The quarters still read slightly darker and bluer than the original. The bridge arch changes the sight line, so the paired views alone cannot isolate the lighting change.

All ten pairs passed the ray checks at 1600 × 900 with no failed or waiting pipelines. The 60 Hz live switch test preserved the camera, player and six matching simulation hashes. An uncapped launch showed a small camera height difference during settling (about 0.000004 units). Retain the exact camera check. See [performance notes](PERFORMANCE.md#full-ray-tracing-in-previews) for the warm timing runs.

### Reflection stability review

Keep the filter. Terra's independent original inventory identified the subdued blue quarters, quiet deck, four upright figures and two casualties at the crossing, the ramp silhouettes and the bright exterior beyond the darker bridge instruments. In ten matched OFF/ON pairs the second reviewer found no obvious leaks or isolated hot spots. The quarters are still bluer, the uphill hatch darker and the bridge foreground brighter than the original. Check the bridge locally before changing overall exposure.

All twenty frames used hardware tracing and had no failed or pending pipelines. The live switch preserved the camera, feet and nine matching simulation hashes. See the [isolated reflection and walking measurements](PERFORMANCE.md#reflection-stability-and-indirect-light) for temporal limits and the first run's stalls.

### Light in the air

Keep the air clear. Terra's original-only review found cool, quiet quarters, sharp silhouettes on the ramp against the circular hatch, pale lamps and burgundy ribs at the crossing, and warm consoles against dark bridge windows. Scorch marks and casualties already establish the attack. The stills give no evidence for persistent smoke, visible beams or a specific timing for transient effects.

Compare original OFF and remaster ON with the [nine reflection cameras](reviews/rt-reflections.toml) plus the uphill hatch from the [crossing review](reviews/crossing-arcs.toml) and full lighting. Inspect `ramp` for spill across the figures, `cross` and `bend` for a veil across distant detail, and `bridge` and `helm` for lost window contrast. The independent paired review recommended keeping the local glow. The quarters read cooler, the lamp edges at the crossing whiter and the bridge foreground brighter. Revisit those materials locally. The pairs also change geometry and finishes, so use the isolated volumetric output to judge scattering alone.

See [the performance notes](PERFORMANCE.md#local-light-and-room-preparation) for the hardware cost, loading and replay checks.

## Indirect light and colour bounce · 19 December 2026

**Keep for gameplay review.** Use the [16 matched cameras](reviews/rt-bounce.toml) with full lighting. The original-only inventory for K1 `end_m01aa` puts four pale side lamps against burgundy arches, a quiet blue-grey deck below the seats, dark figures against the uphill hatch, and amber instruments against dark bridge windows. A visible glow in a still does not establish which triangles emit light.

Check `watch` for excess blue on the ceiling and seats. Leave the crown lenses unpowered and the side lamps recessed. Compare the cabin door at `jamb` with the uphill door at `crown`. Look for readable panel seams, a shadow inside the rim and no colour spilling across the seal. Follow the strips around `bend` to `cross` and check the outlines at `ramp`. In `panel` and `helm`, the consoles should keep their warm accents without tinting the entire bridge.

The first paired review flagged blue in the quarters and lost midtones on the uphill shutter. We reduced the saturation of broad probe light before bringing back nearby surface colour and gave shaded moving panels a bounded share of the live irradiance. The independent review of the optimized build kept the change. The quarters still read bluer than the original and the ramp floor is brighter. Furniture, lamp silhouettes and exposure also differ between OFF and ON. Use the same pack on two builds to isolate renderer changes.

## Quarters colour · 19 December 2026

**Keep.** The original-only Terra review found a quiet blue-grey aisle between blue benches, wine ribs, a pale hatch and small amber screens under dark hoods. Keep that distinction between the colour of the room light and the colour of the upholstery. The first paired review still found the deck, bunk spill and door too blue.

The polished cabin now feeds the same cooler grey light profile to the hull and planar deck. The inner hatch strips and the return beneath the bunks have their own softer settings. Leave the passage face and the ship-wide renderer unchanged. The second paired review kept the adjustment. The ceiling and deck still read a little darker and bluer than the original. The benches are deeper navy and the bunk lights remain more localized.

Review [watch, floor and jamb](reviews/rt-bounce.toml), [wake and bunks](reviews/quarters-light.toml) and [level](reviews/passage-service.toml) with full lighting. Twelve original OFF and remaster ON pairs and both third-person walks through the seating gap completed with ray tracing active and all pipelines ready.

## Pressed surfaces in the quarters and first passage · 19 December 2026

**Keep for gameplay review.** In K1 `end_m01aa`, the original-only Terra inventory identified rounded access panels under the windows, quiet deck and crown stampings, then grouped slots in the much brighter passage. The source establishes their pattern. Recess depth in millimetres is an artistic estimate.

Use the [26 matched cameras](reviews/spire-relief.toml) with full ray tracing. Compare `panel` and `access` for the locker reveals, `rib` and `wake` for the crown, `lower2` and `skim` across the torn and intact liners, and `grazing` and `plate` for the deck. The material generator uses the same die for the normal, cavity and height maps. Keep grain and scratches out of the displacement. The broad hull curve stays in the mesh. Parallax fades from 2.5 to 6.5 metres and leaves silhouettes and collision unchanged.

The first paired Terra review kept the locker treatment and flagged the floor and ceiling contrast, the slot pattern and the damaged bay. The revision softened the deck and crown, restored grouped slots and rounded the inner return. The second review kept the pass. Watch the darker locker borders in motion. The slotted service tray in `upper` still differs from the original round perforations, and the loose sheet exposes more pipework in `skim`. Those earlier geometry choices remain open for review.

Both gameplay walks finished at the same point beyond the seats. Two warm 1080p runs per build on an RTX 4070 Ti SUPER averaged 4.5% lower FPS across `wake`, `grazing`, `lower2` and `bend` compared with the preceding remaster. The preview adds 18.3 MiB of unique texture data. Half-size height maps took 313 ms to prepare for 23 bindings in the gallery run. Retest on slower hardware before extending this treatment throughout the ship.

## Crew quarters · Moving hatch, seating and arches

Use the [hatch](reviews/quarters-hatch.toml), [lounge](reviews/quarters-lounge.toml) and [arches](reviews/quarters-arches.toml) cameras together. Compare original OFF with ON under full ray tracing. The original-only Terra inventory identified the asymmetrical pale fields and curved wine divider, paired segmented blue benches, three chairs and unlit crown strips. The stills establish the visible shapes. The six rest poses and a moving gameplay check establish how the hatch works.

**Keep the relief.** The first matched review found that the recesses disappeared at `exit`. The second confirmed the arched field, four intakes and unequal lower panels read again after fitting shoulders to the vent bed and reducing the light returned from the recesses. Check both `jamb` and `hall` when changing either face. Sliding tongues have 1 mm clearance to the skins and the shutters clear the fittings by 6 mm in depth. The export checks these limits separately from the in-game opening test.

At `post` and `frameglance`, trace the inset lamps and the stepped, unlit diffuser into the tapered arch. The outer chairs have over 0.5 m to the arch even using a full swivel envelope. The biggest departure at `other` is the darker, fuller upholstery. Keep the rolled white ends and the open aisle. If the benches feel too plush, reduce the cushion crown and seam contrast first.

The 50 paired views settled with ray tracing and ambient occlusion. The unlocked test hatch opened, the player crossed and returned, and the live toggle restored the remastered set in place. This leaves campaign scripting untested. Full-detail static geometry rose from 816,257 to 826,837 triangles and unique texture storage grew by 2 MiB. A warm 1080p run per build on an RTX 4070 Ti SUPER averaged 209.0 FPS before and 205.7 after across `room`, `exit`, `end` and `frameglance`. Treat this as a local sample.

## Crew quarters · Berths and instrument desks

**Keep.** Compare the [15 berth views](reviews/quarters-berths.toml) and [20 station views](reviews/quarters-stations.toml) with full ray tracing. Terra's original inventory identified a wide wine-coloured foot on each bunk, a thin continuous light below it and paired dark instrument arms with amber screens. Preserve the centre switch panel, all three chair positions and the empty parts of both counters.

The first paired review caught a black gap at `foot` and overly red glass at `left`. The revised casting follows the different hem positions inside identical outer rails. Only the spare mattress and its folded bedding sit 32 mm deeper. The second review confirmed contact at the foot and the amber glass inside each housing. The softer bedding and thicker bezels remain the largest departures. Check `binding` for the occupied berth, `console` for the runners and `counter` for the six cover seats. The importer checks the glass setback and cover heights on both sides. Both a displaced bezel and a raised cover failed as intended.

Normal stage entry at 1280 × 720 showed the wake-up through standing. A separate 1600 × 900 third-person test bypassed entry, walked four seconds toward the desks, paused, then walked back for four seconds. Both modes reached the same endpoints and settled at idle. Live switching restored the full set. The packer rejected a bad manifest in isolation.

The cabin gained 7,276 full-detail triangles with no increase in unique texture bytes. A warm run per build at 1080p on an RTX 4070 Ti SUPER averaged 217.6 then 215.4 FPS across `bunks`, `foot`, `front` and `left`. Opaque draw counts held at 66, 39, 57 and 43. The revised run recorded 4.45–6.02 ms p95, 4.62–6.52 ms p99, no hitches and 2,933–3,105 MB resident. These are local stationary samples.

## Crew quarters windows and locker doors · 19 December 2026

**Keep for gameplay review.** In K1 `end_m01aa`, the original-only Terra review identified three pairs of slanted panes, pale frames with clipped lower corners, burgundy arches and four doors beneath each pipe run. The opposite lockers have high pulls over four shallow ribs. Keep the pale margins quiet and the path from the bunks past the footlocker to the hatch clear.

The revised windows sit on a common sill per pair. The sloping returns step down through a dark gasket to the glazing bead. The forward pair flares out at the glass. The locker faces press back 16 mm with 7 mm ribs. These depths are estimates. The first paired review found heavy ribs and partially hidden pulls. The second kept the shallower ribs and the lowered bunk-side pulls. The frames and pressings still have stronger contrast than the original and reflections obscure more stars at oblique angles.

Use the [wall](reviews/quarters-walls.toml) and [locker](reviews/quarters-lockers.toml) cameras with full ray tracing. Inspect `forward` for access below the shelf, `reveal` and `rake` for the corners, and `cabinets` for rib shadows. All 29 OFF/ON pairs passed capture checks. The importer rejected a flat bank and a missing glazing bead in isolation. Staged third-person walks through the seats and out through the unlocked hatch reached matching endpoints in both modes. Switching the remaster off and back on at the window restored the full set.

The streamed room went from 834,113 to 828,261 full-detail triangles. Unique texture bytes and opaque draw counts held steady. One warm 1080p full RT run per build on an RTX 4070 Ti SUPER averaged 248.8 then 251.4 FPS across `port`, `reveal`, `latch` and `centre`. Final p95 was 3.66–5.30 ms with no recorded hitches. Resident memory rose by 29–59 MB across these stationary samples.

## From the cabin hatch to the escape pods · 19 December 2026

Use [the ship tour](reviews/endar-spire.toml) and [crew views](reviews/on-duty.toml).
Start at the breach and sight along the pale pressed panels. Check the 16 mm
nominal recesses, inset flutes and finger pulls in grazing light. Follow the
waist lamp and lower drain around the crossing. The relief fades at the turns
where the curved skins land. Check both decks for continuous floor engraving.
The walk surface uses a half-resolution relief layer. Keep local blast wear
in the same UV footprint on each layer when changing its resolution.

The original-only Terra review identified the uninterrupted light ribbon,
dark bridge with orange instruments, paired crew stations and repeating pod
sleeves as landmarks. The first matched review found too much light near
the chart and too little distinction between the empty sleeves and the
occupied one. We reduced the spill, restored the paired maroon floor pads
and separated the solid iris from the open tubes. The second review still
found the bridge warmer and brighter, the drains busier and the docked
pod clearer up close than across the room. Keep for play review.

The cabin remained the reference. The other 16 recipes passed 333 clearance
checks. All 103 off/on pairs settled with ray tracing and ambient occlusion.
Check detail streaming on cold starts before accepting a capture. The
isolated hatch and pod walks agreed at the turn and return points in both
modes. Dialogue, combat and the scripted launch still need a campaign run.
A single warm 1080p full-RT sample across four fixed views on an RTX 4070 Ti
SUPER averaged 159.9 FPS on the previous pack and 154.9 on this one.

See [the production procedure](PRODUCTION.md) for the transfer workflow and review template.
