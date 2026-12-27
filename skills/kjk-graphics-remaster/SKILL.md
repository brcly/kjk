---
name: kjk-graphics-remaster
description: Full-game graphics remaster for KOTOR and KOTOR II in kjk. Elevate every planet, the Ebon Hawk, characters, interiors and exteriors to modern 2026 visual fidelity (Enhanced lighting, ray tracing, DLSS/FSR, high-detail materials and geometry) while preserving the 2003 identity, charm and recognisability. Grounded in BioWare’s art direction by John Gallagher and Derek Watts. Use for any visual overhaul work.
---

# KOTOR Graphics Remaster

You are helping remaster the graphics of Star Wars: Knights of the Old Republic (2003) and KOTOR II in the kjk engine so the entire game looks like a modern 2026 title without losing its original identity.

## Scope

This is a full-game visual overhaul. Every major location and asset category is in scope:

- **Planets (KOTOR 1):** Endar Spire, Taris (all layers), Dantooine, Tatooine, Kashyyyk, Manaan, Korriban, Lehon / Unknown World, Star Forge.
- **Planets (KOTOR II):** Peragus, Telos, Nar Shaddaa, Dantooine, Onderon / Dxun, Korriban, Malachor V, and supporting areas.
- **The Ebon Hawk:** Exterior silhouette and interior (cockpit, main hold, crew quarters, garage, etc.). It is the player’s home base and must remain unmistakably itself.
- **Characters, creatures, weapons, placeables, and architecture** across all of the above.
- **Lighting, atmosphere, materials, and geometry** where they serve the identity and modern fidelity goals.

The goal is elevated 2026 graphic fidelity: higher-detail models and textures, physically based materials via companion maps, modern lighting (Enhanced + ray tracing where available), atmospheric effects, and clean integration with kjk’s upscalers (FSR 3.1, DLSS in source builds).

Everything remains **opt-in**. Classic lighting and original assets stay available. The remaster is delivered as mods, look files, model packs, and Studio projects.

## Core principles

1. **Recognisable first.** A player returning after 23 years must instantly know where they are from a screenshot. Taris must still feel like Taris. The Ebon Hawk must still be the Ebon Hawk. Dantooine must still be Dantooine. Preserve skyline silhouettes, door shapes, colour palettes, layout, and key landmarks.

2. **Lore-friendly but transformative.** Respect established lore. Where 2003 technical limits clearly prevented something the lore supports (flying traffic on Taris, denser urban life, better practical lighting, more detailed interiors, richer vegetation), add it. Do not invent contradictory lore.

3. **Opt-in and non-destructive.** Everything is delivered as a mod (texture pack, model mod, look file, or Studio project). Classic lighting and the original assets remain available. Never require the remaster to play the game.

4. **Judge in motion and conversation.** Still screenshots are useful, but the real test is how it looks while walking, talking, and fighting. Avoid details that only work in extreme close-ups or cause shimmer/aliasing in motion. Target looks good under DLSS/FSR and ray tracing.

5. **Research the area.** Before changing a location, study the original module(s), existing lore, and current visual language. Name the 3–5 visual anchors that must survive. Cross-check with existing area notes (e.g. the Taris remaster plan) when they exist.

## Modern tech targets

kjk already provides the foundation. The remaster content is built to take full advantage of it:

- **Enhanced lighting** as the primary target (PBR companion maps, look-file tuning, env maps, volumetrics).
- **Ray tracing** (shadows, lighting, reflections, global illumination) where hardware supports it. Content should look correct both with and without RT.
- **Upscaling & anti-aliasing:** Design materials and geometry so they hold up under FSR 3.1 (and DLSS in source builds) and temporal anti-aliasing. Avoid high-frequency noise that becomes shimmer under upscaling.
- **Higher fidelity assets:** Higher-resolution albedo + companion maps, additional geometric detail on architecture and characters while keeping original massing, and practical light sources that work with the modern lighting model.

Classic lighting must remain a clean fallback that looks like the original game.

## Project roadmap (recommended order)

Work area-by-area so each completed location is playable and reviewable. Suggested sequence for KOTOR 1 (adjust as needed):

1. **Endar Spire** — First place the player wakes up. Republic cruiser under attack. Compact interior spaces, emergency lighting, corridors, and the escape. Sets the tone for ship interiors and emergency atmosphere. Good early test of practical lights and metallic materials.
2. **Taris** — Highest early impact. Distinct layers (Upper, Lower, Undercity) teach the lighting and material language. Existing taris-remaster notes are useful.
3. **Ebon Hawk** — The constant companion. Exterior silhouette + key interior spaces (cockpit, main hold). Sets the bar for ship materials and interior lighting.
4. **Dantooine** — Soft organic contrast after Taris. Grass, enclave stone, open sky, two moons. Good test of natural materials and softer lighting.
5. **Tatooine** — Desert weathering, twin suns, moisture farms, cantina scale. Tests high-roughness materials and harsh lighting.
6. **Kashyyyk** — Vertical scale and layered canopy (bright upper → dark shadowlands). Challenges for vegetation, scale, and lighting transitions.
7. **Manaan** — Water, reflections, cool palette, floating city. Strong test for clear-coat, reflections, and wet surfaces.
8. **Korriban** — Harsh red rock, ancient tombs, dark-side atmosphere. Tests extreme lighting and weathered stone.
9. **Lehon / Unknown World and Star Forge** — Final major environments. Apply lessons from earlier planets.
10. **Characters, weapons, and shared assets** — Parallel or after the first few locations once the material language is established. Use mannequin kits.

KOTOR II locations can follow a similar pattern once the KOTOR 1 pipeline is proven (Telos, Nar Shaddaa, and the Ebon Hawk interior are high-value early targets).

Each stage should produce:
- Look file(s) for the modules
- Companion maps for key surfaces
- Optional geometry updates
- Screenshots under Enhanced lighting (with and without RT) and a Classic comparison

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
- Dantooine: Peaceful grasslands, lavender grasses, Jedi enclave, low population, open sky, two moons. Soft, pastoral light.
- Kashyyyk: Giant trees, layered canopy (bright upper, dark shadowlands), Wookiee tree villages. Vertical scale is the identity.
- Manaan: Pure ocean world, floating Ahto City, Selkath neutrality, kolto harvest. Cool blues and whites, water reflections.
- Korriban: Ancient Sith tombs, red rock, harsh desert light, dark side atmosphere.
- Tatooine: Desert dunes, twin suns, moisture farm and cantina scale, sand and rock palette.

When working on any location, name the 3–5 visual anchors that must survive before changing anything.

## Asset pipeline overview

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

### Models
- Prefer Blender. Export `.glb` (model with Z-up and Y-forward in Blender).
- Use mannequin kits for characters: `kjk mdl mannequin k1 female --out ./kit`
- Sidecar `.kjkmdl.toml` for hooks, blades, points, classification, etc.
- See the `kjk-model-authoring` skill for geometry guidelines and location notes.

### Lighting & atmosphere
- Use look files for per-area tuning of emissive strength, parallax, clear coat, fog, weather, and env maps.
- Enhanced lighting is the target. Classic remains untouched.
- Env maps (`env/<module>.png`) supply reflections of off-screen surroundings.

### Testing loop
1. Make the asset or look file.
2. Drop it into a mod folder or Studio project.
3. Use kjk Studio Character Preview or area view (headless + screenshots / `studio_shot`) for rapid iteration.
4. Check in motion and in dialogue cameras.
5. Verify it still looks correct with the remaster toggled off, and under both Classic and Enhanced lighting.
6. Spot-check under FSR/DLSS and with ray tracing on/off.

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

1. Research the original module(s) and lore. List the visual anchors.
2. Decide the scope (textures only, models + textures, lighting overhaul, geometry pass, etc.).
3. Prototype one representative surface or room first.
4. Iterate in Studio with hot-reload where possible.
5. Document the look file keys and any creative choices.
6. Keep the result optional and test with remaster off.

When the user asks for a specific location (Taris Upper City, Ebon Hawk interior, Dantooine, etc.), start by confirming the visual anchors and any existing notes from the Taris remaster plan or similar.

## Related skills

- `kjk-texture-authoring` — companion maps, look files, TXI, packing rules, planet-specific material examples
- `kjk-model-authoring` — Blender, mannequins, .glb, sidecars, Character Preview, geometry guidelines
- `kjk-studio` — Studio MCP / inbox workflow, testing, screenshots
