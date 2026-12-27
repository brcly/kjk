# Keeping a location faithful to KOTOR

The test is specific. Could a returning player recognise the **game, place, purpose and moment** at a glance, and find the same subtle details on a second look? Preserve intentional stylisation. Spend modern rendering and modelling effort on what the player can discover inside those shapes.

## Establish the source before authoring

Work from the outside in. Research the world or vessel, its people, the route through it, this room, then the particular fitting. Put the findings where the next pass can use them. Reuse location research across tasks and check the actual placement each time. A small repair can cite the existing brief and record only the new evidence and risk.

| Question | Evidence to collect | How it changes the work |
| --- | --- | --- |
| Which original? | Title, release, platform, module, room, story state, mods and overrides. Check a clean game view. Distinguish restored or cut material from the shipped scene. | Use that game's actual scene as the visual authority. A K1 version of a returning K2 place can explain a change, never silently undo it. |
| What is this place for? | Dialogue, journals, cinematics, mission sequence, signs, map and connections. Who made and operates it, how people normally live, what has changed, what the player knows so far. | Protect use, wayfinding, timing, tone and reveals. Keep a deliberately empty watch post empty. Don't telegraph a later event. |
| What makes this view distinctive? | Original entrance, gameplay and reverse frames, scripted framing, a moving pass and neighbouring views. Inspect meshes, original texture motifs, lightmaps, visible fixtures, animations and damage states. | Mark large shapes, relative widths, repeated intervals, colour areas, dark and light masses, quiet areas and focal points. Name three landmarks and a small detail that would be easy to lose. |
| Why change this element? | Identify the visible limitation at a named pose and distance. Compare another instance or state. Check whether the problem is a renderer difference, a damaged asset, a technical shortcut or deliberate art. | Fix the cause at the smallest appropriate level. If the large form works, retain it. A painted recess can gain depth without gaining a new outline. |

**Resolve conflicts by the question being asked.** The shipped frame governs visible appearance, the active script governs behaviour, and local dialogue or a journal governs story. A texture viewed in isolation cannot determine the final colour under light. KJK with the pack off is the matched engineering baseline. Where lighting, framing or missing effects are in doubt, check original executable footage or an authenticated contemporary capture as well. Log the renderer difference separately. Avoid baking a compensation for a KJK bug into the art.

Look up original developer accounts, period manuals or concept work for intent and cite the specific passage or shot. Check factual claims against the game. Guides and wikis can locate scenes. Label conjecture, unresolved contradictions and secondary sources. If a source is inaccessible, record the gap and use another source. Never invent a citation or convert concept art into evidence of what shipped.

For example, the [K1 quarters dialogue](https://strategywiki.org/wiki/Star_Wars%3A_Knights_of_the_Old_Republic/Command_Module) explains the two occupants' shifts. It does not establish a shared card game. In [K2's Peragus administration area](https://strategywiki.org/wiki/Star_Wars_Knights_of_the_Old_Republic_II%3A_The_Sith_Lords/Administration_Level), the distinction between accessible and inactive consoles matters to progression. Research the actual K2 scene and its sequence before lighting consoles. Neither an evacuation palette from the Spire nor a blanket rule that K2 is darker answers that question.

For a returning place, build two separate briefs. On Dantooine the [K1 Enclave](https://strategywiki.org/wiki/Star_Wars%3A_Knights_of_the_Old_Republic/Jedi_Enclave) supports training and visits to the Council. In K2, distinguish [the site encountered by salvagers](https://strategywiki.org/wiki/Star_Wars_Knights_of_the_Old_Republic_II%3A_The_Sith_Lords/Khoonda_Plains) from [the later Enclave sequence](https://strategywiki.org/wiki/Star_Wars_Knights_of_the_Old_Republic_II%3A_The_Sith_Lords/Rebuilt_Jedi_Enclave). Compare the actual courtyards and preserve what the returning player recognises, what is absent and what the camera reveals in each state. A cleaner asset from one period can erase the point of another.

For landscapes, survey the skyline from the path, the proportion of open ground to cover, the depth of haze, the direction of light, silhouettes against the sky and the rhythm of movement. Preserve long views, lonely stretches and distinctive plant shapes. If ground cover looks sparse, test blade shape, shadows and variation within existing clusters before increasing coverage. Check that the next landmark still appears at the same point in the walk.

## Write the brief

Use this in the local working notes. Attach stable source locators such as a dialogue line's speaker and scene, a camera key, asset name or a source URL. Keep proprietary captures and extracts local.

- **Place and moment** — game and build, room and neighbours, operators, routine, current interruption, route, player knowledge and emotional beat.
- **Evidence** — what is visible, what story or script confirms, what is inferred, what remains unknown. Link each observation to its source.
- **Protect** — three landmarks, exact relationships of scale and spacing, large paint and value areas, brightest and darkest regions, negative space, local quirks, motion and usable objects.
- **Change** — one row per distinct decision or repeating family. Record original evidence → visible limitation → proposed improvement → protected relationship → named view or action that could prove it wrong. Record why any new object belongs and what can be omitted.
- **Checks** — matching poses and settings, script or save state, nearby placements, transitions, test results and unresolved risks. Update after review.

A proposal with no source or purpose stays out. When two readings are plausible, preserve the existing one and investigate. Keep optional interpretations reversible and subordinate to observed details. Escalate an intentional departure clearly to the user before treating it as the new direction.

## From a short request to a verified edit

A location, a screenshot or a complaint is enough to start. The author owns the research, measurements, choice of cameras and checks. Use this process for the smallest affected family of parts. Keep accepted neighbours intact.

Look at the original views first, before you have a proposal. Write down counts, spacing, silhouettes, material boundaries and ambiguous details. Reconcile the inventory with the original geometry before deciding what to build.

1. **Record what the player sees.** Save an original gameplay view and a second view square to the surface. Count visible landmarks separately from the full layout. Mark different patterns, facing directions, empty intervals and which side of each seam they occupy. A wide shot can hide a fourth part behind a beam.
2. **Measure the original.** Use the room survey, then the local model when an overall bounding box hides repeated parts. Check node transforms, units and handedness against two asymmetrical references. Compare UV regions to distinguish different faces on a shared mesh. Record source node names, measurements and uncertainty. Keep game assets and dumps private.
3. **Check shapes before finishes.** Fit a low-cost Blender preview to the measured openings. Verify the evaluated meshes, including their parent transforms. For repeated families, check count, positions, dimensions and one off-centre feature that would expose a mirror or rotation. Try a deliberately wrong placement on a disposable copy. Fix failures before baking. Reuse unchanged exports only when their inputs still match.
4. **Review independently.** Give a reviewer who did not build the room the matched original and candidate captures with the source brief before sharing the artist’s verdict. The [checks](checks.md#independent-review) explain who can review. Ask for specific departures, their camera names and a keep or revise decision. Check findings against the actual meshes and repeat affected comparisons after corrections. Record the review and any disagreements. A model critique is separate from recognition by a returning player.
5. **Change one cause at a time.** A wrong count needs layout work. Flat-looking bays need a grazing view to distinguish shallow geometry from uniform light. Preserve verified placements while refining materials. Rerun the relevant views and gameplay checks. Show the original and candidate, remaining differences and a keep or revise recommendation. Avoid asking the player to find basic mistakes.

For the starter ceiling, use `tools/remaster/reviews/quarters-ceiling.toml`. Compare `along` with `plan` before judging the count, `middle` for the two faces, `rib` for relief, then `seats` and `bunks` for visual weight. The pilot found the fourth face by moving the camera and corrected a mirrored layout by measuring the mesh.

## Review against the original

**Check what still shows through.** For each major surface in the player's view, identify the visible face, its recess or support, and the join to its neighbour. Mark each as rebuilt, deliberately retained with a reason, or still outstanding. Inspect the broad surfaces between fittings at the same distance as an accepted room. A new bezel around an old lamp face counts as work on the bezel alone. When a mesh shares live art or animation, identify which parts must survive and inspect the transition to them from both sides. Pair clearance tests with a check that the intended geometry is present. Record the weakest ordinary view alongside the close-up.

**Test recognition before revealing the comparison.** Use an unlabelled remaster screenshot from a familiar, ordinary view. Hide identifying captions, filenames and other hints. Show it briefly to someone who knows the game and ask which game and room they saw and what gave it away. Repeat with a different viewer or angle where useful. Then show the original first in the paired comparison. If only the franchise is recognised, revisit the location's distinctive shapes, palette and light. Record actual answers separately from your own critique. Without an independent viewer, mark instant recognition unverified.

Present **Original (Remaster off)** left or first, **Remaster on** right or second. Use identical lens, position, aspect ratio, exposure, renderer settings, animation and story timing. Label any unavoidable mismatch and repeat the comparison before drawing conclusions about that property. Never substitute a previous build, concept render or graded trailer for the original.

1. **Reduce the image.** At thumbnail size and in grayscale, describe the first thing the eye finds, the next action and the largest uninterrupted shapes in each view. Blink between matched frames. Check landmark outlines, gaps, wall thickness, horizon and light distribution. A new line of LEDs or a dark trim band can redraw the room even when every vertex lines up.
2. **Compare colour in context.** Sample the same diffuse, lit, shadowed and emissive regions away from highlights. Compare their relative lightness, hue, saturation and area. Look for a cold fill turned neutral, maroon turned scarlet, or a small accent spread across the room. Check a second view and the intended lighting state. Avoid a global grade to fix one material.
3. **Inspect at player scale.** Follow a hero surface into its neighbour. Check panel pitch, edge radius, seam width, fabric compression, contact, wear, legibility and whether a hand could use the hardware. Evaluate bevels relative to the object and reference. Clear glass, stone, painted metal and cloth should respond differently in motion.
4. **Play the moment.** Walk both ways, pause, interact, inspect the scripted cut and switch live. Compare bright and dark states, moving highlights, companions and adjoining rooms. Check whether extra detail competes with an actor, the scene's silence, or the next decision. Record which tests actually ran.

### Check the room at playing distance

Compare the entrance, normal third-person route and reverse view with the
original before enlarging any detail. Identify what actually gains depth
during that walk. Look for a change in silhouette at a joint, a visible
return into a recess, a moving highlight that describes the material or a
shadow that anchors equipment to a supporting surface. Preserve the broad
shape, local palette and quiet spaces of the original.

Use an accepted area of the same environment as a craftsmanship reference.
On the Endar Spire, compare how the quarters carry their detailing from
the cabinet into the wall, floor and lighting. A desk that only changes
when viewed at arm’s length can pass a close-up review while its room
still needs work. Record separate decisions for the assembly and the
room. Name the largest unresolved surface visible in gameplay and show
that view alongside the strongest close-up.

### Translate criticism into observable problems

Treat comparisons to SWTOR, Fortnite or any other title as clues. Ask which feature can be demonstrated in the matched frames. Preserve strong colour, broad geometry or theatrical light when the source uses it.

| Visible drift | First experiment |
| --- | --- |
| The silhouette feels bulky or toy-like | Compare relative widths of frames, lips and cushions. Restore original profiles. Reduce oversized bevels, dark outlines and inflated hardware. |
| Recognition improves but the result looks as flat or angular as the original | Separate defining shapes from polygon limits. Keep the seat arc, lit end profile or spacing of the ceiling bays. Trace real curvature through the joins. Give recessed parts working depth, edge highlights and contact shadows. Verify from a familiar distance, then at a grazing angle and in close-up. |
| A clean surface has lost the smaller shapes inside it | Compare a straight-on crop with a grazing view. Separate recurring lines, edge returns and changes in paint grain from compression artifacts. Record what is visible and label any inferred construction. Check the pattern in its original orientation, then step back to confirm it stays quieter than the main forms. |
| Every object reads as a separate bright shape | Restore broad paint fields and the original ratio of accent to background. Quiet contrasting trim, rim light and ambient occlusion around seams. |
| The room feels uniformly busy or glossy | Remove one repeated layer at a time. Move fine detail into low-contrast relief and local material response. Restore quiet, matte areas and check reflections while walking. |
| An attractive shot has lost the game's mood | Compare the brightest object, shadow shapes, colour cast and negative space. Restore the original light sources and falloff before tuning bloom, haze or exposure. |
| The set tells a different story | Remove the unsupported cue. Restore the room's routine use and original stage of damage. Confirm player knowledge and the timing of the reveal. |

**Revise** if a protected relationship fails, a new prop changes purpose, or gameplay readability suffers. **Unverified** if evidence for an essential check is missing. Give definite failures priority and report missing checks alongside them. **Keep** only for the scope supported by evidence. A successful bake, good performance, visual similarity score or attractive still cannot override a failed identity check. Record the smallest corrective test and repeat the affected views before expanding to other rooms.
