---
name: kjk-model-authoring
description: Author models for kjk using Blender, .glb exports, and .kjkmdl.toml sidecars. Use for characters, weapons, placeables, architecture, or any custom geometry in a KOTOR remaster.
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

1. Research the original model and its visual role.
2. Decide whether you are replacing the whole model or adding detail over the original.
3. Author in Blender (use mannequin kit for characters).
4. Export `.glb` + write sidecar if needed.
5. Place in mod `models/` folder.
6. Test in Character Preview or Studio with Enhanced lighting.
7. Check in motion, dialogue cameras, and with remaster off.
8. Verify hooks, blade starts, and collision-relevant geometry do not break gameplay.

## Limits (from kjk docs)

- `.glb` / `.png` ≤ 64 MB
- Sidecar ≤ 2 MB
- ≤ 1,000,000 vertices
- Material name = texture name (1–16 chars, lowercase, digits, underscore)

See `docs/modding-sdk/models-and-pictures.md` for the full specification and lightsaber/blaster sizing tables.
