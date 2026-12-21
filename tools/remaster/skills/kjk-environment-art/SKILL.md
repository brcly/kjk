---
name: kjk-environment-art
description: Research, design and review KJK environment art against the original Knights of the Old Republic (KOTOR 1 or KOTOR 2). Use before changing locations, props, materials, lighting or effects, and for art direction, visual drift and off/on comparisons. Skip purely technical work with no visual decisions.
---

# KJK environment art

Preserve the particular game, place and moment the player remembers. Aim for the same composition, character and emotional beat with better construction, surface response and motion. A beautiful frame can fail this review.

For KJK remaster art passes the project owner has requested Terra visual review. Before authoring, ask a GPT-6.1 Terra agent to inspect the original views alone. After the in-engine bake, ask a fresh Terra agent to compare the matched off/on views independently. Follow the [review procedure](references/fidelity.md#from-a-short-request-to-a-verified-edit) and record both findings. If Terra is unavailable, state which checks remain unverified and continue with local measurements.

## One room at a time

Keep a single active room for the Endar Spire fidelity review. Inspect the adjoining spaces for continuity and use the opening quarters and first corridors to judge craftsmanship. Compare the room's own original views to determine what belongs there. Check that an edit to a shared collection leaves other rooms unchanged unless wider work was requested.

Record the status of each landmark, hull and ceiling, deck, working fixtures, lighting and interactions. A successful check of one assembly covers only that assembly. Show the matched original and remastered views, identify the strongest remaining mismatch and keep the room open for the player's assessment before moving on.

## Before changing any art

1. Read the [research and review procedure](references/fidelity.md). Identify K1 or K2, version, location, module, room, story state and the affected neighbours. Research the place before touching a mesh, texture, light, recipe or effect. Extend a verified brief when it still applies. For a critique, distinguish visible problems from proposed edits.
2. Start from the shipped game. Gather matching original views, check the scene in motion and consult the game's dialogue, events and assets. Record sources, uncertainty and the purpose of each change in the local work log. Resolve anything that could change the design first. If evidence is missing, continue the investigation and leave the disputed feature intact.
3. Name what must survive, including an oddity, a quiet area and a relationship between colours or lights. Explain what the player notices first, what they do and what they should feel. Protect these before adding detail. Tie each edit to a visible limitation and a way to check the result. “More modern” alone is insufficient.
4. Keep K1 and K2 distinct, even in a returning location. Other games, screen productions and generated concepts may inform techniques. They cannot establish local shapes, colours, lore or lighting. Prior remasters are candidates for review. For the Endar Spire, read the [ship study](references/design-research.md) before proposing a change.

## Authorship and era

Create all new art in this project. Use the player's original game as the evidence for local design. Outside productions can teach a method, such as placing reflected light or organising modular fittings. Never import or trace another project's meshes, textures, decals or layouts. A later-era ship cannot supply Republic hardware for this one. For each outside reference, record the transferable technique, the local KOTOR evidence and the original work made here. See the [lighting and detail study](../../REFERENCE-STUDY.md).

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

Read [production practice](references/production.md) before planning art or giving a fidelity verdict. Consult the checkout's `tools/remaster/PRODUCTION.md` for current commands and `tools/remaster/REVIEW.md` for the measured cabin baseline. Give the new space a short brief with three original landmarks, owner, occupation, recent event, protected interactions and the part of the story you are inferring.

1. Survey both sides of a transition. Group rooms by builder and maintenance history. Derive shared dimensions, finishes and light behaviour from the original. Note deliberate differences between spaces before building variants. Keep craftsmanship consistent across wealthy, neglected and industrial places.
2. Separate a repeatable mechanism, a family asset and a particular placement. Use the existing Blender library, TOML jobs, shared importer and baker for static work. Add a parameter or an asset at the narrowest appropriate level. Keep room names, coordinates and story clues out of renderer branches. Document exceptions and which feature should be extracted next.
3. Preserve protected volumes, original interactions, collision, animated nodes and sightlines. Confirm a fit on two different placements. Check one rejected manifest in an isolated pack. A bake or screenshot alone cannot demonstrate that a part is reusable.
4. Record the pass in the project, including the evidence, known compromises, performance cost, and what still needs a gameplay check. Promote a technique to the family library once it works in more than one context. Keep the room-specific artistic choice in its brief.

## Build and review

Read the checkout's project instructions and `tools/remaster/README.md` for the actual pipeline. Respect the active branch and use the current room sources. Keep the Taris concept separate. Work in the isolated preview. Keep environment-only work clear of UI, character models, navigation and gameplay. Preserve artist edits, regenerate changed Blender collections, rebake lighting and check the actual staged manifest.

Compare **off first, then on** with the same camera, lens and render settings. Include a full-height gameplay view, the reverse view and a grazing close-up of edited joins. Check lid and door travel, contact shadows, light leaks, camera clearance, visibility after switching and the opening sequence when affected. A development viewer check covers only what it can show. State which checks ran.

Drive the third-person player in both directions and stop to check the idle camera. Inspect the moving highlight, the player against the background, the next interaction and the route through the nearest doorway. Distinguish scripted play, harness shortcuts, free-camera inspection and simulation checks. Record input timing, camera, resolution, hardware, p95/p99 frame time, hitches, draw cost and memory. Compare independent baseline launches as well as testing live visibility. Never infer scalability from capped frame rate.

Give a **keep**, **revise** or **unverified** verdict against the brief. Apply the [visual checks](references/fidelity.md) separately from technical acceptance. Name the strongest surviving feature, the largest departure, the evidence and the smallest correction. Preserve unknowns. Keep the current room under review until the user is happy with its identity.
