---
name: kjk-texture-authoring
description: Author companion maps, look files, and texture packs for kjk Enhanced lighting. Use when creating or editing _n, _rm, _e, _h maps, looks/<module>.toml files, or per-texture TXI tuning for KOTOR remasters.
---

# Texture Authoring for kjk

Companion maps and look files are the primary way to give textures modern material response under Enhanced lighting. Classic lighting ignores them.

## Companion map suffixes

Place these next to the base texture in the mod’s `override/` or `textures/` folder. Use the full original name + suffix.

| Suffix | Purpose | Channels |
|--------|---------|----------|
| `_n`   | Normal  | Tangent-space normal map |
| `_rm`  | Roughness/Metalness | R = roughness (0=mirror, 1=rough), G = metalness (0=dielectric, 1=metal), B = cavity (0=closed recess, 255=open), A = clear-coat mask (lower = more coat) |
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
2. Generate or paint normal, roughness/metalness, and height maps. Keep roughness variation believable; avoid pure black metalness on non-metals.
3. Add emissive only where the original had glowing elements or lore supports it.
4. Drop files into the mod folder.
5. Create or update `looks/<module>.toml`.
6. Test under Enhanced lighting in Studio or headless screenshots. Compare with Classic.
7. Check for shimmer at distance and in motion.

## AI generation tips

When prompting an image model for maps from an albedo:
- Explicitly request "tangent space normal map", "roughness map (darker = shinier)", "height map (grey 128 = flat)".
- Keep the original colour palette and major features locked.
- Generate at 2× or 4× then downscale if needed for performance.
- Always verify the result in-engine; pure AI maps often need manual cleanup on seams and extreme values.

See `docs/TEXTURE-MAPS.md` in the kjk repo for the full specification.
