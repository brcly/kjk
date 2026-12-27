# Designing a room and its joins

Read this before you add or move anything in a room. It was written for the Endar Spire, but the rules apply to every place. The files in `tools/remaster/` that it names are on the branch `kotor-remaster`.

## Decide what belongs

- Describe who built the space, who maintains it, what it costs to keep running and what just happened. Give the room a real-world functional reference such as a ship's watch station. Let the architecture show the institution and the loose objects show individuals.
- Derive proportions, curves, paint coverage, recesses and fittings from this location. Keep local exaggeration, asymmetry, repetition and simplicity where they carry character. A shared library conveys construction quality. Match the visual style to each source.
- At thumbnail size, make the exit, primary activity and broad light sources understandable. Leave quiet painted surfaces beside densely serviced areas. Check in grayscale. When all edges glow or every panel competes, subtract before adding detail.
- Give exposed machinery an intelligible path. Follow a pipe from its source through a support and a joint to its destination. Show how people reach a handle, remove a cover or service a module. Keep moving parts rigid. Put bends in the supporting shell.
- Prefer tactile, task-specific controls, guarded lamps, recessed optics, separate switches and simple instrument graphics. Relate lit states to the physical controls. Keep decorative fittings subordinate to usable objects. Avoid random glyphs that imply text or interaction.
- Ground light in visible fixtures, separate general illumination from local task light, preserve readable faces and thresholds. Check that a dark grade still works in motion. Assign wear by cause, such as polished latches, a replaced panel or tracked paths. A maintained vessel, a luxury suite and a sewer each age differently.
- Preserve the local mood, whether hopeful, mundane, oppressive or uncanny. Look for it in access, upkeep, privacy, open space and the rhythm of the player's journey. Check the image with emblems, characters and floating UI mentally removed.

## Design the working room first

- Mentally restore the room to an ordinary shift. Trace one worker from the entrance to their task and back out while someone else passes. Identify where they stand or sit, what they see, which hand reaches the controls and where tools or freight go. Give every addition a job or a story the player can read.
- Lay out structure, workstations and storage together. Trace each span to a bearing surface. Reserve the operator’s feet, head, sightline, reach and an approach from the aisle. Include room to open lids and withdraw service panels. Use explicit clearance volumes for contested space and check live props separately. Move or omit a station that cannot be used.
- Build damage from the intact assembly. Show where each piece fitted, what failed and what still holds it. Test whether the cover could close over the pipes, clamps and lights behind it. Keep the neighbouring curvature, panel divisions, finish and hardware. Make any lost access legible as a consequence of the event.
- Before sign-off, inspect from the operator’s eye level, the opposite aisle and along the wall. Check a second placement of shared parts. A clear player route alone cannot establish that the crew could use the room.
- For repeated openings, measure the edges of the original glass, lights and screens independently of the deck spacing. Protect each clear opening with a named volume in the room job. Test that a known bad placement fails. Save matched inspection cameras at both ends, across the full run and along the sill to catch gaps and buried fasteners. Check the first and last bay where straight runs meet bends or hatches.
- For an illuminated opening, inspect the original from inside it and from both approaches. Identify the mounting surface and the direction the glass faces. Count individual panes and spacers at grazing angles. Check both adjoining room assemblies with the moving part open and shut. A front view alone can hide a lamp misplaced onto the surrounding wall.

## Check every transition

- For every changed element, trace its edges into the surrounding environment, including untouched assets and adjacent rooms. Decide where each surface continues, changes material or ends. Give visible breaks a physical cause such as a panel joint, threshold, gasket, repair or change in terrain.
- Build continuous runs from shared profiles and spacing. Carry heights, curves, trim, panel seams and repeating patterns through bends, mirrored sections and junctions. A perforated drain should keep its hole spacing and rail alignment around a corner. Match texture scale and direction, shading normals, colour, roughness, wear and lighting across continuous surfaces.
- Treat coarse segments on a round silhouette as a modelling limit. Keep the original span, straight runs, tangents, offsets and deliberate folds. Fit a smooth curve through each bend and derive the surrounding skins, seals, light masks and cutouts from the same profile. Check the actual silhouette and moving highlight after mesh reduction at close range, along the surface and from gameplay distance. Look for flat spots, pinching, shading bands and jumps when detail streams in. Apply this to every family of curved parts, including hulls, windows, hatches, furniture and pipes.
- Before sign-off, load both sides together and walk the transition in both directions. Check close up and at a grazing angle, from overhead for floors and from below for overhead work. Look for gaps, clipping, abrupt texture changes, broken reflections and seams that appear with distance. Compare matched original (remaster off) and remaster on views.
- When a shared part fails, fix the source and verify every affected placement type, including damaged variants. Save a camera at the failing join and add a repeatable alignment check where the fit can be measured.

## Carry the benchmark between rooms

Read [production practice](production.md) before planning art or giving a fidelity verdict. Consult the checkout's `tools/remaster/PRODUCTION.md` for current commands and `tools/remaster/REVIEW.md` for the measured cabin baseline. Give the new space a short brief with three original landmarks, owner, occupation, recent event, protected interactions and the part of the story you are inferring.

1. Survey both sides of a transition. Group rooms by builder and maintenance history. Derive shared dimensions, finishes and light behaviour from the original. Note deliberate differences between spaces before building variants. Keep craftsmanship consistent across wealthy, neglected and industrial places.
2. Separate a repeatable mechanism, a family asset and a particular placement. Use the existing Blender library, TOML jobs, shared importer and baker for static work. Add a parameter or an asset at the narrowest appropriate level. Keep room names, coordinates and story clues out of renderer branches. Document exceptions and which feature should be extracted next.
3. Preserve protected volumes, original interactions, collision, animated nodes and sightlines. Confirm a fit on two different placements. Check one rejected manifest in an isolated pack. A bake or screenshot alone cannot demonstrate that a part is reusable.
4. Record the pass in the project, including the evidence, known compromises, performance cost, and what still needs a gameplay check. Promote a technique to the family library once it works in more than one context. Keep the room-specific artistic choice in its brief.
