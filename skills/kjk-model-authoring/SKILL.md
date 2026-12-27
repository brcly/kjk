---
name: kjk-model-authoring
description: Author models for kjk using Blender, .glb exports, and .kjkmdl.toml sidecars. Use for characters, weapons, placeables, architecture, or any custom geometry in a KOTOR remaster. Includes guidance on detail level and location-appropriate geometry.
---

# Model Authoring for kjk

Models are delivered as `.glb` files (optionally with a `.kjkmdl.toml` sidecar) inside a mod’s `models/` folder. kjk converts them on load. No separate build step is required for most cases.

## Recommended tool

**Blender** is the preferred authoring tool. It has good glTF export, good sculpting, and the mannequin kit workflow is designed around it. Sculptris is abandoned and not recommended.

## Axes and export

- Model in Blender with **Z-up, Y-forward**.
- Export as glTF Binary (`.glb`).
- Material name on each mesh becomes the texture name the game looks for.
- A mesh with multiple materials is split into multiple meshes (KOTOR models have one texture per mesh).

## Detail and geometry guidelines

- Prefer adding detail that reads at gameplay distance and in motion. Extreme micro-detail that only appears in extreme close-ups is usually wasted and can shimmer under upscaling.
- Preserve original massing, silhouette, door openings, and major landmarks. Add panel lines, edge wear, structural ribbing, and secondary forms rather than changing the overall shape.
- For architecture: keep original proportions and openings. Enrich with bevels, panel gaps, and practical light fixtures.
- For characters: use mannequin kits. Focus on clothing folds, armor plates, and hair volume that still reads clearly in dialogue cameras.
- For the Ebon Hawk: protect the white/red silhouette and engine placement. Interior can gain more believable machinery and wear.
- Test under both Classic and Enhanced lighting, and with ray tracing on/off.

## Planet / location notes

- **Taris Upper:** Clean, precise geometry. Curved towers and radial plazas. Avoid heavy weathering.
- **Taris Lower / Undercity:** More irregular, damaged, and cluttered geometry. Exposed structure, pipes, and wreckage.
- **Dantooine:** Soft, low-density forms. Enclave stonework should feel carved rather than industrial. Grass and terrain benefit from modest height displacement.
- **Ebon Hawk:** Protect the exterior silhouette. Interior can be denser with believable machinery, storage, and wear.
- **Kashyyyk:** Vertical emphasis. Tree trunks and platforms need strong scale contrast between upper canopy and shadowlands.
- **Tatooine / Korriban:** Rock and sand forms with erosion. Man-made structures show desert weathering.

## Mannequin kits (characters)

```sh
kjk mdl mannequin k1 female --out ./mannequin-kit
```

This unpacks body + head `.glb` files plus a starter `.kjkmdl.toml` with hooks. Import the kit into Blender, model clothing/armor/hair over it, then export your new meshes.

## Sidecar `.kjkmdl.toml`

Required for:
- Lightsaber hilts (blade starts)
- Blasters (`bullethook` point)
- Models with bones/animations
- Any model that needs extra metadata

Example (simple placeable):

```toml
[model]
classification = "placeable"

[[meshes]]
node = "body"
bitmap = "my_texture"
```

Lightsaber example:

```toml
[[blades]]
name = "main"
start = [0.0, 0.0, 0.14]
length = 1.0
texture = "w_lsabrered01"
```

Blaster example:

```toml
[[points]]
name = "bullethook"
at = [0.0, 0.32, 0.08]
```

All distances are in metres. X = right, Y = forward, Z = up.

## Character Preview testing

Launch headless Character Preview with hot-reload:

```sh
KJK_HOME=/tmp/kjk-char-run KJK_EDITOR_LINK=1 \
  kjk-studio character k1 --mannequin female --mod ./my-mod \
  --watch --headless --viewer
```

Useful inbox / MCP commands:
- `reload`
- `camera preset front|face|full|...`
- `lighting enhanced|classic`
- `debug channel albedo|normal|roughness|metalness|...`
- `shot view preview.png`

## Workflow checklist

1. Research the original model and its visual role. Note the silhouette and key landmarks that must survive.
2. Decide whether you are replacing the whole model or adding detail over the original.
3. Author in Blender (use mannequin kit for characters). Keep gameplay-relevant collision and openings clear.
4. Export `.glb` + write sidecar if needed.
5. Place in mod `models/` folder.
6. Test in Character Preview or Studio with Enhanced lighting.
7. Check in motion, dialogue cameras, and with remaster off.
8. Verify hooks, blade starts, and collision-relevant geometry do not break gameplay.
9. Spot-check under FSR/DLSS and with ray tracing on/off.

## Limits (from kjk docs)

- `.glb` / `.png` ≤ 64 MB
- Sidecar ≤ 2 MB
- ≤ 1,000,000 vertices
- Material name = texture name (1–16 chars, lowercase, digits, underscore)

See `docs/modding-sdk/models-and-pictures.md` for the full specification and lightsaber/blaster sizing tables.
