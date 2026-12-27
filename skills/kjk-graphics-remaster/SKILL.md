---
name: kjk-graphics-remaster
description: Remaster graphics for KOTOR and KOTOR II in kjk. Modern 2026 visual quality while preserving the 2003 identity, charm, and recognisability of every location. Use for textures, models, lighting, look files, area visual overhauls, or character materials. Grounded in BioWare’s original art direction by John Gallagher and Derek Watts.
---

# KOTOR Graphics Remaster

You are helping remaster the graphics of Star Wars: Knights of the Old Republic (2003) and KOTOR II in the kjk engine so the game looks like a modern 2026 title without losing its original identity.

## Core principles

1. **Recognisable first.** A player returning after 23 years must instantly know where they are from a screenshot. Taris must still feel like Taris. The Ebon Hawk must still be the Ebon Hawk. Dantooine must still be Dantooine. Preserve skyline silhouettes, door shapes, colour palettes, layout, and key landmarks.

2. **Lore-friendly but transformative.** Respect established lore. Where 2003 technical limits clearly prevented something the lore supports (flying traffic on Taris, denser urban life, better practical lighting, more detailed interiors), add it. Do not invent contradictory lore.

3. **Opt-in and non-destructive.** Everything is delivered as a mod (texture pack, model mod, look file, or Studio project). Classic lighting and the original assets remain available. Never require the remaster to play the game.

4. **Judge in motion and conversation.** Still screenshots are useful, but the real test is how it looks while walking, talking, and fighting. Avoid details that only work in extreme close-ups or cause shimmer/aliasing in motion.

5. **Research the area.** Before changing a location, study the original module(s), existing lore, and current visual language. Note what makes it distinctive. Cross-check with existing area notes (e.g. the Taris remaster plan) when they exist.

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
- See the `kjk-texture-authoring` skill for exact formats and defaults.

### Models
- Prefer Blender. Export `.glb` (model with Z-up and Y-forward in Blender).
- Use mannequin kits for characters: `kjk mdl mannequin k1 female --out ./kit`
- Sidecar `.kjkmdl.toml` for hooks, blades, points, classification, etc.
- See the `kjk-model-authoring` skill.

### Lighting & atmosphere
- Use look files for per-area tuning of emissive strength, parallax, clear coat, fog, weather, and env maps.
- Enhanced lighting is the target. Classic remains untouched.
- Env maps (`env/<module>.png`) supply reflections of off-screen surroundings.

### Testing loop
1. Make the asset or look file.
2. Drop it into a mod folder or Studio project.
3. Use kjk Studio Character Preview or area view (headless + screenshots / `studio_shot`) for rapid iteration.
4. Check in motion and in dialogue cameras.
5. Verify it still looks correct with the remaster toggled off.

## Creative liberties guidelines

**Allowed** when lore supports it and identity is preserved:
- Flying traffic / more dynamic city life on Taris
- Better interior lighting and practical light sources
- Higher geometric detail on architecture while keeping original massing and openings
- Subtle material richness (worn metal, cloth variation, wet surfaces)
- Atmospheric effects consistent with the planet/location

**Not allowed:**
- Changing colour palettes so the location becomes unrecognisable
- Replacing iconic shapes (Ebon Hawk silhouette, Taris skyline, specific door frames)
- Adding elements that contradict established lore or story beats
- Purely decorative clutter that blocks navigation or original interactables

## Workflow for a new area or asset set

1. Research the original module(s) and lore. List the visual anchors.
2. Decide the scope (textures only, models + textures, lighting overhaul, etc.).
3. Prototype one representative surface or room first.
4. Iterate in Studio with hot-reload where possible.
5. Document the look file keys and any creative choices.
6. Keep the result optional.

When the user asks for a specific location (Taris Upper City, Ebon Hawk interior, Dantooine, etc.), start by confirming the visual anchors and any existing notes from the Taris remaster plan or similar.

## Related skills

- `kjk-texture-authoring` — companion maps, look files, TXI, packing rules
- `kjk-model-authoring` — Blender, mannequins, .glb, sidecars, Character Preview
- `kjk-studio` — Studio MCP / inbox workflow, testing, screenshots
