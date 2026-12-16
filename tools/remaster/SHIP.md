# Endar Spire environment preview

The command module uses the [crew quarters](README.md) and twelve room recipes. Its two remaining survey entries are the space backdrop and an empty entry. Four more recipes cover the escape deck. The 09b door is unchanged. Both modules use original walkmeshes, events, actors, doors and camera tracks. The bridge still uses original displays, consoles and glass. This is a local art preview. Campaign installation and the player-facing option remain open.

## Build the shared library

Run from the checkout root in the [isolated game view](PRODUCTION.md). Use the full original module survey, including all rooms. The authoring tools require Python 3.11+, NumPy, Pillow, blake3, Blender, the [Embree baker](README.md#build-an-isolated-preview) and the [mesh reducer](OPTIMIZATION.md). The cabin has its own animation, prop and window rig. Build it separately through [streaming](STREAMING.md) and include its single-room output.

```sh
env -u KJK_ROOM_ART KJK_ROOM_SURVEY='*' target/release/kjk module k1 end_m01aa \
    --lighting enhanced --headless --cmds 'wait 35f; dump survey; quit'

# Set run to the reported folder. Choose fresh output paths.
d=target/berth
python3 -B tools/remaster/ship.py "$run/survey.json" --out target/ship-check --check-only
python3 -B tools/remaster/ship.py "$run/survey.json" --out target/ship \
    --library target/ship-check/library --baker "$d/occlusion" \
    --reducer "$d/reduce" --include "$d/streamed"

# Survey the escape deck separately. Set escape_run to the new run folder.
env -u KJK_ROOM_ART KJK_ROOM_SURVEY='*' target/release/kjk module k1 end_m01ab \
    --lighting enhanced --headless --cmds 'wait 35f; dump survey; quit'
python3 -B tools/remaster/ship.py "$escape_run/survey.json" --out target/escape \
    --baker "$d/occlusion" --reducer "$d/reduce"
python3 -B tools/remaster/rooms.py pack --compact "$d/streamed" \
    target/ship/*/streamed target/escape/*/streamed --out target/spire
```

Omit `--library` to make fresh editable .blend files and .npz exports. Re-export an edited library with its Blender script and `--export-only` in a working copy. A reused library is linked into the new job directory, so keep the source available. Select a subset by repeating `--room 03a --room 06a`. Use `--include` for each additional prebuilt room. A failed bake leaves its inputs and completed siblings for inspection. Combine known-good rooms with `rooms.py pack --compact` after a repair.

Copy `preview/override` into a fresh disposable game view, preserving hard links if supported. Set `KJK_ROOM_ART` to the absolute path of `preview/rooms`. Leave the install and personal profile untouched. Use `KJK_ROOM_ART_LIVE=1` for the developer F10 switch. For comparisons, unset both variables for the original launch, then set only the room directory for the second launch.

## Where to work

| Survey suffix | Library and recipe | Preserve and inspect |
| --- | --- | --- |
| 01a | Cabin toolchain | Opening animation, footlocker, window light, sightline through the hatch |
| 02a | Passage, passage.py | Ruptured liner, exposed services, steam and both thresholds |
| 03a | Passage + Junction, junction.py | Long run, two openings, blind ends and corridor branch |
| 04a | Watch, watch.py | Both aisles, cargo, load table and offset doors |
| 10, 05a, 09, 06b | Passage + Junction, approach.py | Opposed bends, crossing, sightline through the original portlights, 1.234 m rise |
| 06a, 08b, 08c | Passage + Junction, upper_deck.py | Damaged hatch, service spur and short galleries |
| 08a | Watch + Junction, upper_deck.py | Live signal on the relay desk, four amber shutters and side portal |
| 07a | Bridge, bridge.py | Chart projection, 18 seat pivots, helm recess, original display planes and exterior |
| 09a | Passage + Junction, escape.py | Preserve both outer bends, entry transitions, central intersection and live effects |
| 10a, 11a | Watch + Escape, escape.py | Cargo, starfield and glass. Inspect both sides of the power bench and the door offsets |
| 12a | Passage + Escape, escape.py | Four shallow ramps, pod sleeves, original iris, terminal, signs and boarding scene |

## Fit and safety checks

Work in local metres. The Blender run points along +X with +Z up. Give `runs.Run` the deck centre, heading in degrees, length and optional rise or signed bend radius. A positive radius turns left. The transform shortens the inside wall and lengthens the outside. Give the outer wall more panels. Only long longitudinal edges need extra samples. The 0.032 radian chord limit kept the tested bend within about 1.4 mm of its intended radius and reduced the full-detail count from 1,397,674 to 1,087,684. Grade keeps the door jambs vertical. `alignment.py` transforms normals with the local inverse transpose before yaw.

Survey each new model. `room_job.Job` checks the module, unique stationary nodes and full cut bounds. Keep light effects, window glass, animated elements and interaction targets out of the cut list. Write named low/high boxes under `[clearance]` for walking lanes, swept door areas, cargo and other protected spaces. Test slopes in short steps. Run the job before baking.

```sh
python3 -B tools/remaster/rooms.py check target/ship-check/library/04a.toml
```

The triangle/box test catches faces spanning a lane even if every vertex lies outside it. An early arch had just such a face. Connect corresponding profile stations explicitly and check the foot of each frame in both directions. Volumes only guard the chosen spaces against replacement triangles. Inspect other contacts, view-dependent occlusion, native effects, actors and the off state in the engine. Exercise the actual gameplay route too.

## Pack and runtime

- `rooms.py pack` still writes JSON by default. `ship.py` uses `--compact`. The packer links identical TPC payloads inside its new output and falls back to copies on filesystems without hard links. Treat the output as immutable. Edit and regenerate sources, since editing a linked texture in place would change every linked copy. TXI and light bindings remain local.
- A .kjroom starts with KJR1 and a 32-byte BLAKE3 digest of the remaining bytes. These contain a little-endian u32 JSON length, the original JSON metadata with empty static arrays, and one block per surface. Each block has two u32 counts (vertices, indices), then contiguous f32 position, normal, UV and optional lightmap UV arrays followed by u32 indices. Rigged furniture stays in the header. The reader checks byte lengths and digest, then uses the regular section validator before any cut. Keep only one representation per room. An adjacent JSON file takes precedence.
- Fine detail stays in the same hashed files in both packs. Long runs in 03a, 06a, 07a and 09a use `stream.py --span 11` to keep dense groups local. This is a splitting target. Small groups and surfaces that cannot be usefully simplified can still span a longer distance.

## Local validation

The command module and escape deck were reviewed at 30 and 27 matched 1600 × 900 angles respectively with enhanced lighting, TAA, PBR and full SSR. The original launch had no room detail. The preview registered 585 groups in the command module and 286 in the escape deck with zero failed detail loads. A saved game at the open cabin hatch switched off, on, off and on at 0, 2, 4 and 6 seconds without a level reload.

The combined preview passed 25/25 opening and return goals and 55/55 full Endar Spire goals. Both original and preview runs reported one missing script. Simulation checks cannot detect a purely visual obstruction. Review the pod threshold from both ends, from the terminal, and in the boarding cut before release.

### Twelve-room cost comparison before adding the bridge

RTX 4070 Ti SUPER, Vulkan, 1920 × 1080, third person, enhanced lighting, TAA, full SSR, two runs per mode. Use the [walk fixture](STREAMING.md#playable-walk) with `--at 28.3,20.72,-1.267,0`. Wait 155 frames and measure 600 frames with live switching disabled. Room time is the scene loader's rooms phase. GPU memory is the median of the last seven per-process samples. The frame cap and the single adapter limit the conclusion.

| Build | Room load ms | RSS MiB | GPU MiB | Opaque ms | p95 ms | p99 ms | Worst ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Original | 6–8 | 1635–1760 | 815–817 | 1.08–1.17 | 17.25–17.26 | 17.78–17.99 | 18.70 |
| JSON | 1082–1363 | 4521–4621 | 1523–1587 | 2.35–2.56 | 17.35–17.38 | 18.10–18.28 | 69.17 |
| Compact | 336–346 | 4436–4468 | 1511 | 2.08–2.32 | 17.30–17.38 | 18.02–18.11 | 27.60 |

The twelve-room compact pack occupied about 1.02 GiB on a hard-link-capable volume, down from about 1.80 GiB. An independent decode matched all 659 static surfaces at f32/u32 precision and all texture bytes. The 23 camera pairs showed small pixel differences between launches. Investigate frame spikes, resident CPU copies and lower-tier GPU performance before choosing defaults.
