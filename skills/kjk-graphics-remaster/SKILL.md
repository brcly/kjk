---
name: kjk-graphics-remaster
description: Full-game graphics remaster for KOTOR and KOTOR II in kjk. Bring every planet, the Ebon Hawk, interiors, exteriors and props to modern 2026 visual fidelity while preserving the 2003 identity. Covers research of the original, remaster mods, the quality standard (the KOTOR Remake trailer), and the required checks and reviews. Use it before any visual work on a place, a prop, a material, light or an effect, and for every comparison of original and remaster. Characters are out of scope for now.
---

# KOTOR Graphics Remaster

You are helping remaster the graphics of Star Wars: Knights of the Old Republic (2003) and KOTOR II in the kjk engine so the entire game looks like a modern 2026 title without losing its original identity.

## Before you start

Read these files. They hold the rules that the rest of this skill only names.

| File | Read it |
| --- | --- |
| [original-first.md](references/original-first.md) | Before you change anything in a place. It explains how to study the original and write a brief. |
| [quality-standard.md](references/quality-standard.md) | Before you build, and again when you judge the result. It explains the benchmark. |
| [remaster-mods.md](references/remaster-mods.md) | Before you choose how to build. It explains the files of a remaster mod, the tools and the steps. |
| [room-design.md](references/room-design.md) | Before you add or move something in a room, and when you check joins between rooms. |
| [checks.md](references/checks.md) | Before you call anything finished. Every check in it is required. |
| [production.md](references/production.md) | When you plan parts that several rooms share. |

Then read the research of the place in `docs/remaster/`. It has `endar-spire.md`, `taris.md` and `dantooine.md`. The file `techniques.md` explains what other games can teach.

## The fresh start

The remaster began again on the branch `kotor-remaster-v2` on 27 December 2026. The first version of the Endar Spire, the Taris apartment and Dantooine is on the branch `kotor-remaster`. All three are built again here, so that every place follows the same rules.

- The branch starts from the kjk team's own remaster branch, `remaster/main`. Use its systems for rooms, materials, light, sky and water.
- The research, the skills and a few small tools came along. The old room pack system, its builders, painters, camera lists and build notes did not.
- Start every place from the original game. Do not start from the old version.
- You may read the old branch to learn how something was solved. `git show kotor-remaster:<path>` prints a file. Files that these pages name but that are missing here are on that branch.
- Bring an old part over only if it passes the quality standard and all checks. Bring over the smallest useful piece, give it a name that fits every place, and commit it separately with the reason.
- Never show the old version as the "before" picture. That is always the original game.

## Scope

This is a full-game visual overhaul. These locations and assets are in scope:

- **Planets (KOTOR 1):** Endar Spire, Taris (all layers), Dantooine, Tatooine, Kashyyyk, Manaan, Korriban, Lehon / Unknown World, Star Forge.
- **Planets (KOTOR II):** Peragus, Telos, Nar Shaddaa, Dantooine, Onderon / Dxun, Korriban, Malachor V, and supporting areas.
- **The Ebon Hawk:** Exterior silhouette and interior (cockpit, main hold, crew quarters, garage, etc.). It is the player’s home base and must remain unmistakably itself.
- **Architecture, furniture, placeables, vehicles and weapons** across all of the above.
- **Lighting, atmosphere, materials, and geometry** where they serve the identity and modern fidelity goals.

The goal is elevated 2026 graphic fidelity: higher-detail models and textures, physically based materials via companion maps, modern lighting (Enhanced + ray tracing where available), atmospheric effects, and clean integration with kjk’s upscalers (FSR 3.1, DLSS in source builds).

**Characters and creatures are out of scope for now.** Do not change their models, textures, clothes, hair or animations. They still appear in every room, so the light of a room must suit them. The user decides when this changes.

Sound is also out of scope.

Everything remains **opt-in**. Classic lighting and original assets stay available. Everything is delivered as mods.

## Core principles

1. **Recognisable first.** A player returning after 23 years must instantly know where they are from a screenshot. Taris must still feel like Taris. The Ebon Hawk must still be the Ebon Hawk. Dantooine must still be Dantooine. Preserve skyline silhouettes, door shapes, colour palettes, layout, collision and key landmarks.

2. **Lore-friendly but transformative.** Respect established lore. Where 2003 technical limits clearly prevented something the lore supports (flying traffic on Taris, denser urban life, better practical lighting, more detailed interiors, richer vegetation), add it. Do not invent contradictory lore.

3. **Opt-in and non-destructive.** Everything is delivered as a mod. Classic lighting and the original assets remain available. Never require the remaster to play the game.

4. **Judge in motion and conversation.** Still screenshots are useful, but the real test is how it looks while walking, talking, and fighting. Avoid details that only work in extreme close-ups or cause shimmer/aliasing in motion. Target looks good under DLSS/FSR and ray tracing.

5. **Study the original first.** Look at the original rooms in the game before you form an idea. Read what the game's own text says about the place. Name the 3 to 5 visual anchors that must survive. If the original and another source disagree, the original wins. This rule also covers this skill. If a line here does not match what the game shows, follow the game and correct the line.

6. **Every change has a reason.** Name the visible fault that the change fixes and the view that would prove the change wrong. "More modern" is not a reason.

7. **All new art is made here.** Other games, films and the Remake may teach a technique. Never import or trace their models, textures or layouts.

8. **Meet the quality standard.** The benchmark is the KOTOR Remake trailer. Compare every finished place with it.

## Modern tech targets

kjk already provides the foundation. The remaster content is built to take full advantage of it:

- **Enhanced lighting** as the primary target (PBR companion maps, look-file tuning, env maps, volumetrics).
- **Ray tracing** (shadows, lighting, reflections, global illumination) where hardware supports it. Content should look correct both with and without RT.
- **Upscaling & anti-aliasing:** Design materials and geometry so they hold up under FSR 3.1 (and DLSS in source builds) and temporal anti-aliasing. Avoid high-frequency noise that becomes shimmer under upscaling.
- **Higher fidelity assets:** Higher-resolution albedo + companion maps, additional geometric detail on architecture and props while keeping original massing, and practical light sources that work with the modern lighting model.

Classic lighting must remain a clean fallback that looks like the original game.

## Project roadmap (recommended order)

Work area-by-area so each completed location is playable and reviewable. Suggested sequence for KOTOR 1 (adjust as needed):

1. **Endar Spire** — First place the player wakes up. Republic cruiser under attack. Compact interior spaces, emergency lighting, corridors, and the escape. Sets the tone for ship interiors and emergency atmosphere. Good early test of practical lights and metallic materials.
2. **Taris** — Highest early impact. Distinct layers (Upper, Lower, Undercity) teach the lighting and material language. Read `docs/remaster/taris.md`.
3. **Ebon Hawk** — The constant companion. Exterior silhouette + key interior spaces (cockpit, main hold). Sets the bar for ship materials and interior lighting.
4. **Dantooine** — Soft organic contrast after Taris. Gold grass, the concrete and wood of the Enclave, open sky, two moons. Good test of natural materials and softer lighting.
5. **Tatooine** — Desert weathering, twin suns, moisture farms, cantina scale. Tests high-roughness materials and harsh lighting.
6. **Kashyyyk** — Vertical scale and layered canopy (bright upper → dark shadowlands). Challenges for vegetation, scale, and lighting transitions.
7. **Manaan** — Water, reflections, cool palette, floating city. Strong test for clear-coat, reflections, and wet surfaces.
8. **Korriban** — Harsh red rock, ancient tombs, dark-side atmosphere. Tests extreme lighting and weathered stone.
9. **Lehon / Unknown World and Star Forge** — Final major environments. Apply lessons from earlier planets.
10. **Weapons and shared props** — Parallel or after the first few locations once the material language is established.

No place is finished on this branch yet. The Endar Spire, the Taris apartment and Dantooine come first, because their first versions already taught us a lot.

KOTOR II locations can follow a similar pattern once the KOTOR 1 pipeline is proven (Telos, Nar Shaddaa, and the Ebon Hawk interior are high-value early targets).

Each stage should produce:
- A written brief with the anchors, the evidence and the changes
- A mod for the place, and separate mods for weapons
- Pictures before and after with the same cameras, under Enhanced lighting (with and without RT) and Classic lighting
- The results of all [checks](references/checks.md)
- Notes in `docs/remaster/` with the commands that build it again

## KOTOR art direction (foundation)

BioWare’s Concept Art Director John Gallagher and Art Director Derek Watts created the look. Key traits that must be preserved:

- **Elegant simplicity.** Star Wars form language is clean shapes, clear silhouettes, and restrained palettes. Do not over-detail into visual noise. Concept art was marker and ink based; the final game tried to keep that painted, readable quality.
- **Familiar yet different.** It is Star Wars ~4,000 BBY. Ships have rounded/industrial protagonists and sharper villains. Aliens feel at home in Mos Eisley. Sith troopers echo stormtroopers without copying them.
- **Memorable hooks.** Characters and locations have one strong visual idea (Revan’s tribal-Mandalorian mask, Taris’ layered class structure, Ebon Hawk as Millennium Falcon analogue).
- **Location identity through colour and light.** Each planet has a distinct palette and atmosphere that tells its story at a glance.

### Key location anchors

**Taris (ecumenopolis)**
- Upper City: Bright, Coruscant-like skyline of curved metallic towers and spires. Clean walkways, warm evening light, sense of privilege. Preserve the radial plazas, fountain anchors, and distinctive door openings.
- Lower City: Darker, denser, metal corridors, limited sky, gang-controlled streets, flickering practical lights, wreckage. Cooler, dirtier palette.
- Undercity: Near-pitch darkness, massive support columns, wreckage, outcast settlement, desolate ground level. Desperation and isolation.
- Creative liberties: Flying traffic and denser ambient life are lore-friendly (technical limits of 2003). Keep original massing and routes clear.

**Ebon Hawk**
- Dynamic-class freighter. Distinctive silhouette: white hull with red accents on the prongs, twin engines, concave red stripes. Millennium Falcon analogue — your home base. Preserve the overall shape and colour blocking. Interior should feel lived-in, functional, and intimate for party conversations.

**Other planets (quick anchors)**
- Dantooine: Wide open grassland with few people. The grass is gold and brown with a few pink flowers. The sun stands low, there are two moons, and the horizon is pink. The Enclave has pale concrete walls, tapered towers, red slatted wood panels and doors, pink stone terraces and ivy on its roof edges. Other Star Wars sources describe lavender grass, but the original game does not show it.
- Kashyyyk: Giant trees, layered canopy (bright upper, dark shadowlands), Wookiee tree villages. Vertical scale is the identity.
- Manaan: Pure ocean world, floating Ahto City, Selkath neutrality, kolto harvest. Cool blues and whites, water reflections.
- Korriban: Ancient Sith tombs, red rock, harsh desert light, dark side atmosphere.
- Tatooine: Desert dunes, twin suns, moisture farm and cantina scale, sand and rock palette.

These anchors are only a start. Dantooine and Taris were checked against the original game. The other places in this list were not. Look at the original and correct the list before you begin a new place.

## Asset pipeline overview

### Rooms

Every place is a mod that brings new room shapes, materials, lamps and baked light. New textures on the original's flat walls do not reach the quality standard. [remaster-mods.md](references/remaster-mods.md) explains the files, the steps and what the finished areas taught us.

### Textures

- Keep the base albedo close to the original (or a carefully upscaled version that preserves identity).
- Add companion maps for Enhanced lighting:
  - `_n` — tangent-space normal
  - `_rm` — R = roughness, G = metalness, B = cavity, A = clear-coat mask
  - `_e` — emissive colour
  - `_h` — height (red channel, 128 = surface)
- Names follow the pattern `originalname_n.tga` (or .png / .tpc). Full name is used; companions have no 16-character limit.
- Tune per area with `looks/<module>.toml` or per texture via TXI / `[texture.name]` tables.
- See the `kjk-texture-authoring` skill for exact formats, defaults, and planet-specific material examples.

### Models in mods
- Prefer Blender. Export `.glb` (model with Z-up and Y-forward in Blender).
- Sidecar `.kjkmdl.toml` for hooks, blades, points, classification, etc.
- See the `kjk-model-authoring` skill for geometry guidelines and location notes.

### Lighting & atmosphere
- Use look files for per-area tuning of emissive strength, parallax, clear coat, fog, weather, and env maps.
- Enhanced lighting is the target. Classic remains untouched.
- Env maps (`env/<module>.png`) supply reflections of off-screen surroundings.

### Testing loop
1. Take pictures of the original first, from the cameras that you will use for the whole job.
2. Build the smallest part that shows the change.
3. Take the same pictures of the new version, without a window. Use `tools/remaster/shoot.sh` or kjk Studio.
4. Look at the pictures, name the weakest point and fix it.
5. Repeat steps 2 to 4 until the result stands up to the quality standard.
6. Do all [checks](references/checks.md).

## Creative liberties guidelines

**Allowed** when lore supports it and identity is preserved:
- Flying traffic / more dynamic city life on Taris
- Better interior lighting and practical light sources
- Higher geometric detail on architecture while keeping original massing and openings
- Subtle material richness (worn metal, cloth variation, wet surfaces, denser vegetation)
- Atmospheric effects consistent with the planet/location

**Not allowed:**
- Changing colour palettes so the location becomes unrecognisable
- Replacing iconic shapes (Ebon Hawk silhouette, Taris skyline, specific door frames)
- Adding elements that contradict established lore or story beats
- Purely decorative clutter that blocks navigation or original interactables

## Workflow for a new area or asset set

1. Research the original modules and the lore. Write the brief and list the visual anchors.
2. Choose the closest pictures from the trailer.
3. Decide the scope and which files the mod needs.
4. Finish one room that represents the area. Show it to the user before you build the rest.
5. Build the other rooms with the same parts and materials. Look at each border from both sides.
6. Do all checks, including the independent review.
7. Write the commands and the creative choices into the notes of the place.
8. Show the user the pictures and the largest fault that is left. The user decides whether the place is finished.

## Related skills

- `kjk-texture-authoring` — companion maps, look files, TXI, packing rules, planet-specific material examples
- `kjk-model-authoring` — Blender, .glb, sidecars, Character Preview, geometry guidelines
- `kjk-studio` — Studio MCP / inbox workflow, testing, screenshots
- `kjk-mods` — how to install, order and undo mods
- `kjk-mod-tier1` and `kjk-mod-tier3` — mods that change rules or add code
