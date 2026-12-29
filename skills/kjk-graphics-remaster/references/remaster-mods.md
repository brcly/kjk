# Remaster mods

Every remastered place is an ordinary kjk mod. The game loads it from a mod folder, and the player can turn it on and off like any other mod. This is the method of the kjk team's own remaster branch, `remaster/main`. Use their systems. Do not write a second system for something that they already have.

## What goes into the mod

| What you change | File in the mod | Guide |
| --- | --- | --- |
| The shapes of a room | `rooms/<room>.glb`, or parts in `rooms/<room>/<part>.glb` | The comments at the top of `crates/game/src/replacement.rs` |
| An object that stands in several rooms | `shared/<name>.glb`, placed by `rooms/<room>.toml` | `docs/SHARED-MODELS.md` |
| Paint, dirt, bare metal, rust and dust on walls and metal | `[[built]]` materials in `surface/<area>.materials.toml` | `crates/game/src/surface_built.rs` |
| Where one building is worn, dirty or dusty | A wear map in `override/`, named after the light texture with `_w` | `docs/TEXTURE-MAPS.md` |
| Textures and their companion maps | PNG files in `textures/` | `docs/modding-sdk/models-and-pictures.md`, `docs/TEXTURE-MAPS.md` and the `kjk-texture-authoring` skill |
| Lamps and the sun | `areas/<module>.toml` | `docs/modding-sdk/tier1-spec.md`, section 12 |
| Baked light | `bakes/<module>/` | `tools/remaster/bake.sh` |
| Glow, relief, clear coat and reflections | `looks/<module>.toml` and `env/<module>.png` | `docs/TEXTURE-MAPS.md` |
| The sky and its light | A sky file | `docs/SKY.md` |
| A weapon, an item or a single object | `models/<model>.glb` | The `kjk-model-authoring` skill |

`docs/INDEX.md` lists the guides for ground, grass, water and the far view. `docs/modding-sdk/studio/AGENT.md` explains how kjk Studio shows a changed file at once.

Better textures alone do not reach the [quality standard](quality-standard.md) for a place. Original rooms have flat walls with painted depth. Give every room new shapes.

A mod with baked light needs these lines in its `mod.toml`. Add `areas = true` when the mod has an area file.

```toml
[mod]
engine_api = "0.4"

[capabilities]
lighting = true
```

## Size and packages

- Put textures into `textures/` as PNG files. kjk compresses them when it loads the mod. Uncompressed TGA files in `override/` are about five times as large in memory. With this change the Endar Spire mod went from 909 MB to 286 MB (before the finer light textures), and the game's video memory went from 2848 MiB to 1568 MiB.
- kjk reads a PNG from the top. `paint.tga` writes the row at V = 0 first. `paint.pictures` turns the rows over and leaves out paints that no room uses.
- `kjk mod pack <mod folder>` makes one `.kjkmod` file. It may have at most 128 MB, its files at most 256 MB together, and one file at most 32 MB. The Endar Spire mod has 395 MB with four finished rooms, so it is over this limit. Share a larger mod as a folder or as a `.zip` file.
- The name of a paint may have at most 13 characters. The game allows 16, and the ending `_rm` takes three of them.
- Write room files with `small=True` in `room_file.write`. It halves their size.

## One mod for each place

- Every place has a mod of its own, such as the Endar Spire, the Taris apartment or Dantooine. A player can then take one place without the others.
- One area, such as `end_m01aa`, belongs to one mod only. When two mods have a bake for the same area, the game takes the bake of the later mod and ignores the other.
- The builder of a place is in `tools/remaster/<place>/`. Its folder `mod` holds `mod.toml`, `README.md` and `CHANGELOG.md`. The builder copies them into the mod. Change them there when the mod does something new.
- The user chooses the licence of a mod and the names in `authors`. Leave both empty until the user has decided.
- `kjk mod init` writes these files for a mod in the folder My mods. It refuses other folders when an AI runs it.

## Rules for a room file

- `kjk export-room --game k1 <module> <room> --out <folder>` writes the original room. Every original mesh has a number, `kjk_index`.
- A new mesh has `kjk_add` and names an original mesh as its `template`. It takes the position and the settings of that mesh.
- To hide an original mesh, add a mesh with its `kjk_index` and an empty triangle list. The mesh must still have one part with one corner. The game skips a mesh without any part and gives no message, so the original stays visible.
- One file can hold at most 2,000,000 triangles. The packed form of a mod can hold files of at most 32 MiB. A mod folder has no such limit.
- A new mesh can name a new light texture. The game then shows the new room only when the mod has a bake for the area.
- Classic lighting ignores the bake, so it shows the original room if the new room has a new light texture. This keeps Classic lighting clean.
- A door, a prop or a room without a new light texture also appears under Classic lighting, where its paint has the wrong brightness. Give its meshes `kjk_baked`. The game then shows the original there.
- The files change only what the player sees. Collision, scripts and doors stay the original's.
- Every normal has a length of 1. A texture name has at most 16 characters.

## The steps

1. Export the original room and take the pictures of the original.
2. Build the new shapes with a script or in Blender. `tools/remaster/room_file.py` reads an exported room and writes a room file. It needs Python with NumPy.
3. Run `kjk mod check <mod folder>`.
4. Run `tools/remaster/bake.sh <profile> <mod folder> <module>`. It bakes the area's light and puts it into the mod.
5. Run `tools/remaster/loaded.sh <profile> <module>`. It says which rooms the game takes from the mod. It gives the reason for every file that the game leaves out.
6. Run `tools/remaster/shoot.sh` to take the pictures.

A profile is a small file that names the mods of a test. Give an absolute path.

```toml
name = "remaster-test"
game = "k1"

[[layers]]
name = "endar-spire"
kind = "mod_folder"
path = "/absolute/path/to/the/mod"
enabled = true
```

Bake again after every change to a shape, a lamp or the sky. The game compares a bake with the shapes that it was made from. It leaves out the light textures that do not fit anymore.

## Lessons

**Light**
- The original's mood is often painted into its light textures. The crew quarters of the Endar Spire are blue for this reason. The first bake with the area's own lamps turned the room grey. Compare the colours of every bake with the original, and give the mod its own lamps when the mood is lost.
- The game stores baked light in blocks of 4 by 4 texels, which are the dots of the light texture. Two surfaces that share a block tint each other. In the crew quarters a bright rail left a pale spot on a dark plate in this way. `unwrap` in `tools/remaster/lightmap.py` gives every surface blocks of its own.
- An original light texture outdoors already holds the sunlight. A real sun on top of it lights the place twice.
- Do not let small locks and buttons light the room.
- `level` in the light file sets the brightness of a room. The bake makes all lamps of the room stronger or weaker until the room reaches it. A stronger colour for all lamps changes nothing. Change `level` for the brightness, and the lamps for the balance and the colour.
- `kinds.toml` holds for the whole area. A colour that suits one room can spoil the next one. Turn the original's lamps off in the rooms that have their own.
- Glass that glows can look grey under ray tracing. Give it an `_e` map.
- A see-through layer close to a wall or a floor needs a light texture. Without one the bake takes the layer for a solid sheet and stores black light behind it. This shows only when ray tracing is off, so always look at a room without ray tracing too.
- Look at where a measured spot really lies before you act on its number. A spot across the edge of two parts gives a false result. Name the part under the spot first.
- When a new layer changes nothing in the pictures, check which way it was moved away from its wall. The layer lies above a wall that faces up. It lies below a wall that faces down.
- Two builders must not use the same name for a paint. The second one replaces the first, and a finished room changes.

**Shapes**
- Round the outline of curved things. Leave flat things flat.
- Turn painted joints, ribs, niches and louvres into real shapes.
- Move walls and rock away from the player more than towards the player.
- Build rooms that share a border together, so that the border stays closed.

**Original files**
- Name the game's textures in a room file. Never copy them into the mod.
- Never put files into the game's folder.
- Keep animated pictures, such as screens, as they are.

## The first version

The branch `kotor-remaster` has the first version of the Endar Spire, the Taris apartment and Dantooine. It used room packs, which were our own system. This branch cannot load them. Read the old branch only to learn how a shape or a material was made.
