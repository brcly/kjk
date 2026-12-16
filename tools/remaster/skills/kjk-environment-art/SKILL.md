---
name: kjk-environment-art
description: Direct, implement and critique Star Wars environment art for the KJK KOTOR remaster. Use for room redesigns, modular environment kits, architecture, lighting, materials, Blender props, room recipes, set dressing, gameplay fidelity reviews and comparisons. For engine-only debugging or capture tooling, use this when visual direction is also in scope.
---

# KJK environment art

Start with a matched **original (remaster off)** view of the exact room. Establish the composition from the player's entrance, main movement path and scripted camera. Identify the silhouettes, color blocks, empty spaces and interactable objects that make it that place. Preserve those decisions across the toggle. The original game is the best source for its own era and location. Read [design research](references/design-research.md) for sources, visual comparisons and the Endar Spire brief.

## Decide what belongs

- Describe who built the space, who maintains it, what it costs to keep running and what just happened. Give the room a real-world functional reference such as a ship's watch station. Let the architecture show the institution and the loose objects show individuals.
- Use the local design family. Derive a curve, painted mass, trim or latch from the original room and carry it through related equipment at sensible scales. Borrow production methods from other Star Wars eras. Keep their faction symbols, era-specific tech and iconic props out of this period unless evidenced locally.
- At thumbnail size, make the exit, primary activity and broad light sources understandable. Leave quiet painted surfaces beside densely serviced areas. Check in grayscale. When all edges glow or every panel competes, subtract before adding detail.
- Give exposed machinery an intelligible path. Follow a pipe from its source through a support and a joint to its destination. Show how people reach a handle, remove a cover or service a module. Keep moving parts rigid. Put bends in the supporting shell.
- Prefer tactile, task-specific controls, guarded lamps, recessed optics, separate switches and simple instrument graphics. Relate lit states to the physical controls. Keep decorative fittings subordinate to usable objects. Avoid random glyphs that imply text or interaction.
- Ground light in visible fixtures, separate general illumination from local task light, preserve readable faces and thresholds. Check that a dark grade still works in motion. Assign wear by cause, such as polished latches, a replaced panel or tracked paths. A maintained vessel, a luxury suite and a sewer each age differently.
- Convey oppression through access, maintenance priorities, privacy, power and resource allocation. Show what ordinary life is worth protecting. Check the image with franchise emblems, characters and floating UI mentally removed.

## Carry the benchmark between rooms

Read [production practice](references/production.md) before planning art or giving a fidelity verdict. Consult the checkout's `tools/remaster/PRODUCTION.md` for current commands and `tools/remaster/REVIEW.md` for the measured cabin baseline. Give the new space a short brief with three original landmarks, owner, occupation, recent event, protected interactions and the part of the story you are inferring.

1. Survey both sides of a transition. Group rooms by builder and maintenance history. Define the shared profile, palette, hardware and dimensions before building variants. Keep the craftsmanship consistent across wealthy, neglected and industrial places. Derive each family's visual language from the original.
2. Separate a repeatable mechanism, a family asset and a particular placement. Use the existing Blender library, TOML jobs, shared importer and baker for static work. Add a parameter or an asset at the narrowest appropriate level. Keep room names, coordinates and story clues out of renderer branches. Document exceptions and which feature should be extracted next.
3. Preserve protected volumes, original interactions, collision, animated nodes and sightlines. Confirm a fit on two different placements. Check one rejected manifest in an isolated pack. A bake or screenshot alone cannot demonstrate that a part is reusable.
4. Record the pass in the project, including the evidence, known compromises, performance cost, and what still needs a gameplay check. Promote a technique to the family library once it works in more than one context. Keep the room-specific artistic choice in its brief.

## Build and review

Read the checkout's project instructions and `tools/remaster/README.md` for the actual pipeline. Respect the active branch and use the current room sources. Keep the Taris concept separate. Work in the isolated preview. Keep environment-only work clear of UI, character models, navigation and gameplay. Preserve artist edits, regenerate changed Blender collections, rebake lighting and check the actual staged manifest.

Compare **off first, then on** with the same camera, lens and render settings. Include a full-height gameplay view, the reverse view and a grazing close-up of edited joins. Check lid and door travel, contact shadows, light leaks, camera clearance, visibility after switching and the opening sequence when affected. A development viewer check covers only what it can show. State which checks ran.

Drive the third-person player in both directions and stop to check the idle camera. Inspect the moving highlight, the player against the background, the next interaction and the route through the nearest doorway. Distinguish scripted play, harness shortcuts, free-camera inspection and simulation checks. Record input timing, camera, resolution, hardware, p95/p99 frame time, hitches, draw cost and memory. Compare independent baseline launches as well as testing live visibility. Never infer scalability from capped frame rate.

Report what survived from KOTOR, what changed, what is inferred and what still reads wrong. Keep the current room under review until the user is happy with its identity. Treat project preferences as revisable and keep any new room's palette specific to its occupants.
