---
name: kjk-texture-authoring
description: Author companion maps, look files, and texture packs for kjk Enhanced lighting. Use when creating or editing _n, _rm, _e, _h maps, looks/<module>.toml files, or per-texture TXI tuning for KOTOR remasters. Includes planet-specific material guidance.
---

# Texture Authoring for kjk

Read `kjk-graphics-remaster` first when the texture is part of the remaster. It holds the quality standard and the required checks. A place in the remaster is a mod, so the file rules and the material notes below apply to it. Walls and metal in a remastered room can also use `[[built]]` materials. These add paint, dirt, bare metal, rust and dust in layers. The page `references/remaster-mods.md` of `kjk-graphics-remaster` says where each file goes.

Characters are out of scope for the remaster for now, so leave their textures alone.

Companion maps and look files are the primary way to give textures modern material response under Enhanced lighting. Classic lighting ignores them.

## Companion map suffixes

Place these next to the base texture in the mod’s `override/` or `textures/` folder. Use the full original name + suffix.

| Suffix | Purpose | Channels |
|--------|---------|----------|
| `_n`   | Normal  | Tangent-space normal map |
| `_rm`  | Roughness/Metalness | R = roughness (0=mirror, 1=rough), G = metalness (0=dielectric, 1=metal), B = cavity (0=closed recess, 255=open; a map whose blue is 0 everywhere has no cavity), A = clear-coat mask (lower = more coat) |
| `_e`   | Emissive | Colour of light the surface emits (black = none). Bloom spreads the brightest parts. |
| `_h`   | Height  | Red channel. 128 = surface. Darker = recess (parallax), lighter = raised. |

Notes:
- Companions are found by their whole name (no 16-character truncation).
- A game-shipped file with the same name is never treated as a companion.
- Each map uses its own TXI (loose `.txi` or inside TPC). It does not inherit the base texture’s TXI.
- Height maps are ignored on alpha-cutout textures (grates, leaves). Water ignores glow, height, and clear-coat.

## Look files

`looks/<module>.toml` inside a mod tunes the whole area. Latest mod in load order wins.

Common keys (defaults shown):

- `emissive_strength = 1.0`
- `parallax_depth = 0.04` (metres for black texel)
- `parallax_shadow = 1.0`
- `parallax_fade_near = 30`, `parallax_fade_far = 70`
- `height_occlusion = 1.0`
- `clear_coat = 1.0`
- `clear_coat_roughness = 0.07`
- `paint_roughen = 0.12`

Per-texture override inside the same file:

```toml
[texture.per_eh1]
parallax_depth = 0.12
emissive_strength = 2.0
```

Priority order (later wins): defaults → area look file top-level → companion TXI (`_n` then `_rm` then `_e` then `_h`) → look file `[texture.name]` table.

## Planet-specific material guidance

Use these as starting points. Always preserve the original albedo identity and colour palette.

**Taris Upper City**
- Clean metallic architecture, subtle clear-coat on polished surfaces.
- Warm practical lights (emissive on signage and windows).
- Low roughness on walkways, slightly higher on older stone accents.
- Example: `parallax_depth = 0.02` for fine panel lines; modest `clear_coat` on glass and polished metal.

**Taris Lower / Undercity**
- Dirtier, higher roughness, more cavity in metal and concrete.
- Flickering practical lights → controlled emissive with slight variation.
- Stronger height on grates, pipes, and wear.
- Cooler overall palette; avoid over-polishing.

**Dantooine**
- The grass is gold and brown with a few pink flowers. It is not lavender.
- The Enclave's walls are pale concrete with a slight purple tint. They have joints between the cast parts and no mortar lines.
- The Enclave also has red slatted wood panels, metal frames, pink stone terraces and pale square paving with pebbled borders.
- Metalness is 0 on concrete, stone, wood and plants. Only the frames, pipes and fittings are metal.
- Concrete and paving have large soft changes in tone. Keep their fine grain weak, because strong grain at every distance looks old.
- The low sun is warm. The Enclave's lamps are blue-white. Keep other glow maps to a minimum.

**Ebon Hawk**
- White hull: moderate roughness with subtle wear (higher roughness in recesses).
- Red accents: slightly lower roughness, small clear-coat.
- Interior metals: lived-in, not showroom. Higher cavity and roughness variation.
- Cockpit screens and instrument lights as controlled emissive.

**Kashyyyk**
- Bark and wood: high roughness, strong height and cavity.
- Leaves and canopy: alpha-cutout where needed; avoid height on cutouts.
- Shadowlands: darker, wetter surfaces (slightly lower roughness on some stone/wood).

**Tatooine**
- Sand and rock: high roughness, subtle height for dunes and erosion.
- Metal (ships, moisture vaporators): weathered, higher roughness, low metalness on rusted areas.
- Twin-sun lighting favours warm highlights — keep metalness restrained.

**Korriban**
- Red rock and ancient stone: high roughness, strong height on carvings and erosion.
- Dark metal and Sith architecture: mixed metalness, worn edges.
- Harsh light — avoid over-polished surfaces.

**Manaan**
- Wet stone and metal: lower roughness, modest clear-coat on floors and railings.
- Water-adjacent surfaces should read as slightly reflective.
- Cool blue-white palette; emissive mostly on technology and kolto-related elements.

## TXI examples

Loose file `per_eh1_h.txi`:

```
parallax_depth 0.08
height_occlusion 0.6
```

You can also put ordinary KOTOR TXI keys (e.g. `mipmap 1`) in the companion TXI.

## Env maps for reflections

`env/<module>.png` — six square 90° views stacked top-to-bottom (+X, -X, +Z, -Z, up, down). Height = 6 × width. Tune with `env_strength`, `env_origin`, `env_radius`, `env_blur` in the look file.

## Practical workflow

1. Start with a clean albedo that preserves the original identity.
2. Generate or paint normal, roughness/metalness, and height maps. Keep roughness variation believable; metalness is 0 (black) on everything that is not metal, and close to 1 on bare metal.
3. Add emissive only where the original had glowing elements or lore supports it.
4. Drop files into the mod folder.
5. Create or update `looks/<module>.toml` using the planet guidance above as a starting point.
6. Test under Enhanced lighting in Studio or headless screenshots. Compare with the original game from the same camera, and with Classic lighting.
7. Check for shimmer at distance and in motion (especially under FSR/DLSS).
8. Look at large floors and walls from far away. The texture must not repeat visibly, and its grain must fade with distance.
9. For the remaster, do all checks in `skills/kjk-graphics-remaster/references/checks.md`.

## AI generation tips

When prompting an image model for maps from an albedo:
- Explicitly request "tangent space normal map", "roughness map (darker = shinier)", "height map (grey 128 = flat)".
- Keep the original colour palette and major features locked.
- Generate at 2× or 4× then downscale if needed for performance.
- Always verify the result in-engine; pure AI maps often need manual cleanup on seams and extreme values.
- Reference the planet-specific notes above when writing the prompt.

See `docs/TEXTURE-MAPS.md` in the kjk repo for the full specification.
