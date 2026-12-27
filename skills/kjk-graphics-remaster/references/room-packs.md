# Room packs and mods

The remaster uses two methods. Choose the method by what you are changing.

| What you change | Method | Why |
| --- | --- | --- |
| A room, a building, a landscape, its light, or furniture that belongs to one area | Room pack | It can replace the shapes of a whole room, bring its own baked light and sun, and be switched on and off while the game runs. |
| A weapon, an item or an object that appears in many areas | Mod with a `.glb` model | One file changes it everywhere. |
| A texture that is good enough in shape but needs a better surface | Mod with companion maps | The shape stays the original's. |
| The fog, glow or reflections of an area that keeps its original rooms | Mod with a look file | No model or texture has to change. |

Better textures alone do not reach the [quality standard](quality-standard.md) for a place. Original rooms have flat walls with painted depth, and their light textures are 16 to 256 pixels wide. Use a room pack for every place in the roadmap.

The `kjk-texture-authoring` and `kjk-model-authoring` skills describe mods. The rest of this page describes room packs.

## What a room pack is

A room pack is a folder with one JSON file for each room, and the models and textures that the files name. The setting `KJK_ROOM_ART` holds the absolute path of the folder. Without it, the game shows its original rooms.

- A room file says which original surfaces are taken away and which new ones take their place.
- It can bring new light textures, a sun and the direction of the light.
- If a room file does not fit the original room, the game keeps the original room and writes "Keeping original" in its log.
- The game's collision, scripts, doors and characters stay the original's.

A room pack cannot be installed as a mod yet. The finished packs are in `context/`, which git ignores, so they exist only on the computer that built them. The builders in `tools/remaster/` are in git.

## How a pack is made

1. Export the original rooms with `kjk export-room --game k1 <module> --out <folder>`.
2. Paint the materials with a painter, such as `dantooine_enclave_paint.py`.
3. Build the rooms with a builder, such as `dantooine_enclave.py`. It starts from the original's own meshes, so the layout and the outline stay.
4. The builder bakes the light and writes a compact pack.
5. Join the packs of several areas with `join_packs.py`.

Read these before you write a new builder.

- `tools/remaster/DANTOOINE.md` is the newest example. It has the commands for outdoor areas, buildings, caves, ruins and furniture.
- `tools/remaster/HIDEOUT.md` covers the apartment on Taris.
- `tools/remaster/PRODUCTION.md` and `tools/remaster/SHIP.md` cover the Endar Spire and its Blender parts.
- [Production practice](production.md) explains which parts to share between rooms.

Use an existing builder or material before you write a new one. The Enclave's builders also made the Sandral estate, because the original paints both with the same materials.

## Lessons from the finished areas

**Light**
- An original light texture already holds the sunlight. A real sun on top of it lights the place twice. Bake light textures that hold only the light of the sky, and let the real sun do the rest.
- An indoor area usually needs a sun that is almost dark, because a bright one shines through gaps between the original's walls.
- The game draws added plants only in an area whose room file brings a sun.
- The game makes a lamp of every glowing part, however weak it is. Paint the light on small locks and buttons, and do not let them glow.
- Bake again after every change to a shape, a lamp, the sun or the sky.

**Shapes**
- Round the outline of curved things. Leave flat things flat.
- Turn painted joints, ribs, niches and louvres into real shapes.
- Move rock and walls away from the player more than towards the player. Headroom for the camera is easily lost.
- Build rooms that share a border together, so that the border stays closed.
- Every normal must have a length of 1. Texture names have at most 16 characters.

**Original files**
- The user's game may hold mods. Name the game's textures in a room file, and never copy them into a pack.
- Never put files into the game's folder.
- Keep animated pictures, such as screens, as they are.
