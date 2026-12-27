# Modern detail on an Old Republic ship

## What the reference can decide

KOTOR 1 is the design reference for the Endar Spire. KOTOR 2 gets its own location studies. Every new mesh, surface, marking and lighting setup is authored here. Keep other productions at the level of technique. A much later ship tells us nothing about the fittings the Republic installed in this passage.

For every comparison, write down the production observation, the KOTOR evidence that makes a technique relevant, the smallest local experiment and the reason to reject it. The proposals below are our interpretation. They do not describe either studio's proprietary implementation.

## Star Wars Outlaws

**Design from a physical precedent.** Art directors Marthe Jonkers and Benedikt Podlesnigg describe going back to the influences of the films. One reference for a portable tool came from people repairing vintage televisions. They also considered the weather, resources and people of a place together. [Art direction interview](https://www.cgmagonline.com/interviews/art-vision-behind-star-wars-outlaws/). The [Toshara world design interview](https://news.xbox.com/en-us/2024/09/13/how-ubisoft-built-an-authentic-new-world-for-star-wars-outlaws/) describes how conditions in orbit explain which pilots can reach the settlement.

**Apply it at arm's length.** Think of a mechanic replacing a leaking line inside a naval access bay. They undo the same cover seen one bay down, isolate the line, get a wrench onto a flat, then close the panel. The opening, cover and hand clearance govern the detail. A support, seal, spanner flat and short identification band have different jobs. When a line disappears through a frame it needs a seat. Give the cleaner outer skin room to catch light. Reject any fitting that would keep the panel from closing.

**Keep light continuous during movement.** In [VFX Voice's production interview](https://vfxvoice.com/massive-entertainment-stretches-the-galaxy-for-star-wars-outlaws/), Stephen Hawes describes lighting a collapsing passage during explosions and movement. [Ubisoft's PC technology overview](https://news.ubisoft.com/en-ca/article/1kM8vuDrfvIqjmUnES7tLE/ubisoft-collaborates-with-nvidia-on-star-wars-outlaws) distinguishes the ray-traced indirect lighting and direct light sampling used there. The useful test for KJK is whether a moving surface remains in the same light field as the room.

**Apply it to the hatch.** Keep the original switches and the arc of segmented white lamps. The paint, fine wear and bevels travel with each leaf. The source stays in the recess. Light the two faces from their respective jambs. Shade the long top and bottom tracks in a height-only mask where a leaf translates horizontally. Never bake the side lamps or the shadow of a stationary post onto a moving part. Check the effect from a low oblique angle as well as straight on. KJK can do this with its current strip response and material maps. This pass adds no ray tracing requirement.

**Keep the camera honest.** The same production interview describes simulating a particular anamorphic lens. It illustrates the value of consistent optics. Keep the original gameplay lens and match the two review cameras. Check highlight width at a grazing angle, fine shimmer in motion and legibility at the third-person distance before considering any lens effect.

## Star Wars Jedi: Survivor

**Start with the identity of the returning space.** [Tim Wallace's ship interior breakdown](https://timaustinw.artstation.com/projects/n0vqQe) describes checking the previous game's interior and design concepts, building a library of parts and textures and coordinating overlapping areas with the exterior artist. [Raul Aparicio's account of Cere's base](https://badboi3d.com/projects/vDmvoO) shows how a studio can share surface construction across distinct places while authoring the local rock, pipes, cables and doors. [His staged comparisons](https://www.badboi3d.com/projects/dK91Dx) separate design, art and final presentation.

**Apply it across scales.** First preserve the wide shot. On the Endar Spire the repeating rolled hull, pale paint, burgundy waist, white lights and oval return do that work. At walking distance, keep the displaced pale sheet and dark space behind it. In close-up, vary diameters, recesses, fastening and roughness. A silhouette or moving highlight earns geometry. Put shallow scores and rubbed paint into maps. Reuse our own fittings and finish definitions across the two openings. Preserve how much of each assembly the torn cover conceals. Reject an improvement if it needs a changed camera or an extra glowing edge to be readable.

**Judge dressing and lighting together.** [Evan Cwiertny on Pyloon's Saloon](https://evanc.art/projects/WBJ0BG) describes modular work, surface creation, dressing and optimisation as parts of the same effort. [Matthew Cooke on Coruscant](https://mattcooke.artstation.com/projects/DvEYyR) distinguishes the level and cinematic passes. [Rob Simpson on the Fogged Expanse](https://www.robsimpson.art/projects/YBg8B6) discusses preserving play and performance across lighting scenarios. For our corridor, the mechanic's blue display must still stand apart from the exposed services. A black recess that hides every connection and a uniformly lit recess that erases depth both fail.

## What to test next

| Problem visible in K1 | Local experiment | Evidence to retain |
| --- | --- | --- |
| Repeated small details merge into one dark patch during motion | Keep large joints in the distant mesh and merge only hidden or subpixel detail | Same walk at two distances, triangle counts and frame times with the same cap |
| Every component wears identically | On a single serviced joint, localise burnish around the wrench flats and leave the protected underside dull | Grazing light close-up, normal gameplay shot and a clean neighbouring fitting |
| A beacon looks detached from its surroundings | Check whether existing metal catches a short coloured reflection in phase with the visible pulse | Locked shot through a full cycle with the failed lamp kept dark |
| Hardware crosses between authored rooms | Measure both faces of the opening and share the location of the light channel between the fixture and its receiver | Two approaches, closed and open shots, and a deliberate bad placement that the authoring check rejects |

Begin with the first passage cameras (`tools/remaster/reviews/passage-service.toml` on `kotor-remaster`) and the review record (`tools/remaster/REVIEW.md` on `kotor-remaster`). A reference is useful only if we can explain the decision in the player's own room without naming another game.
