# Endar Spire environment preview

The command module uses the [crew quarters](README.md) and twelve room recipes. Its two remaining survey entries are the space backdrop and an empty entry. Four more recipes cover the escape deck. The 09b door is unchanged. Both modules use original walkmeshes, events, actors, doors and camera tracks. The bridge still uses original displays, consoles and glass. This is a local art preview. Campaign installation and the player-facing option remain open.

## Build the shared library

Run from the checkout root in the [isolated game view](PRODUCTION.md). Use full original module surveys, including all rooms. The authoring tools require Python 3.11+, NumPy, Pillow, blake3, Blender, the [Embree baker](README.md#build-an-isolated-preview) and the [mesh reducer](OPTIMIZATION.md). Point KJK at the original game view and a separate profile. Keep both survey files in local scratch space.

```sh
unset KJK_ROOM_ART KJK_ROOM_ART_LIVE KJK_ROOM_ART_CUES
for module in end_m01aa end_m01ab; do
    KJK_ROOM_SURVEY='*' target/release/kjk module k1 "$module" \
        --lighting enhanced --headless --cmds 'wait 35f; dump survey; quit'
done

# Set command_run and escape_run to the two reported run folders.
d=target/berth
python3 -B tools/remaster/ship.py "$command_run/survey.json" "$escape_run/survey.json" \
    --cabin --bundle --out target/ship --baker "$d/occlusion" --reducer "$d/reduce"

# Check with the original game resources. The pack never goes in override.
KJK_ROOM_ART="$PWD/target/ship/preview" KJK_ROOM_ART_LIVE=1 \
    target/release/kjk module k1 end_m01aa --lighting enhanced
```

Use fresh output paths. The cabin has its own animation, prop and window rig. Omit `--cabin` and use `--include "$d/streamed"` to reuse a previously built [cabin](STREAMING.md). Repeat `--include` for each additional prebuilt room. A failed bake leaves completed siblings for inspection. Combine known-good rooms with `rooms.py pack --bundle` after a repair.

For a smaller pack, install the Python `lz4` package in the authoring environment. Add `--lz4` to the ship command or repack existing streamed outputs.

```sh
python3 -B tools/remaster/rooms.py pack --bundle --lz4 target/ship/*/streamed --out target/ship-lz4
```

For faster iteration, omit `--cabin` and use `--check-only` to validate the selected fitted rooms without baking. Repeat `--room 03a --room 06a` to select a subset. Use `--library target/ship/library` on the next job to reuse Blender exports. Re-export an edited library with its Blender script and `--export-only` in a working copy. Keep the source available while using its linked exports.

## Matched review

```sh
python3 -B tools/remaster/review.py --binary target/release/kjk \
    --bundle target/ship/preview --out target/ship-review
```

Open `target/ship-review/index.html` locally. [The shot list](reviews/endar-spire.toml) drives both launches per module. To review a different area, pass `--plan` with its own sections and six-number camera poses. The tool expects streamed groups in the second launch. It checks component failures, warnings and the module name in every dump. A stock fallback fails the review. Check shots manually for unloaded detail, changing effects, clipping and visible art errors. For gameplay use the developer F10 switch with `KJK_ROOM_ART_LIVE=1`. Leave live switching off for cost measurements.

The review also flags detail reads still pending at the time of the dump. Increase `--settle` from the default 60 frames on slower storage and repeat both launches.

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
| 07a | Bridge, bridge.py | Chart projection, 18 seat strips, recessed helm, 12 open bezels, six key panels, original display planes and exterior |
| 09a | Passage + Junction, escape.py | Preserve both outer bends, entry transitions, central intersection and live effects |
| 10a, 11a | Watch + Escape, escape.py | Cargo, starfield and glass. Inspect both sides of the power bench and the door offsets |
| 12a | Passage + Escape, escape.py | Four shallow ramps, pod sleeves, original iris, terminal, signs and boarding scene |

## Fit and safety checks

Work in local metres. The Blender run points along +X with +Z up. Give `runs.Run` the deck centre, heading in degrees, length and optional rise or signed bend radius. A positive radius turns left. The transform shortens the inside wall and lengthens the outside. Give the outer wall more panels. Only long longitudinal edges need extra samples. The 0.032 radian chord limit kept the tested bend within about 1.4 mm of its intended radius and reduced the full-detail count from 1,397,674 to 1,087,684. Grade keeps the door jambs vertical. `alignment.py` transforms normals with the local inverse transpose before yaw.

Survey each new model. `room_job.Job` checks the module, unique stationary nodes and full cut bounds. Keep light effects, window glass, animated elements and interaction targets out of the cut list. Write named low/high boxes under `[clearance]` for walking lanes, swept door areas, cargo and other protected spaces. Test slopes in short steps. Run the job before baking.

```sh
python3 -B tools/remaster/rooms.py check target/ship/library/04a.toml
```

The triangle/box test catches faces spanning a lane even if every vertex lies outside it. An early arch had just such a face. Connect corresponding profile stations explicitly and check the foot of each frame in both directions. Volumes only guard the chosen spaces against replacement triangles. Inspect other contacts, view-dependent occlusion, native effects, actors and the off state in the engine. Exercise the actual gameplay route too.

## Pack and runtime

- With `--bundle`, the viewer reads the versioned `pack.json` index at the root of `KJK_ROOM_ART`. Each module lists its room digests and maps resource names to BLAKE3 keys under `textures/`. The renderer mounts only that module's verified images and TXIs, sharing identical payloads. Existing TPC, TGA or TXI bindings take precedence. A collision, invalid index or damaged texture keeps the area original. A bad room header or digest keeps that room original. Check `facts.room_art_warnings` and the log for reasons. Hashes detect corruption. Use only trusted local builds.
- For legacy jobs, `rooms.py pack` writes JSON by default. `ship.py` defaults to compact rooms. Both loose modes require the generated override in an isolated view and `KJK_ROOM_ART` pointing to the rooms directory. The packer links identical TPCs inside its output when possible. Treat all packed output as immutable.
- Optional compression wraps each KJR1 or KJD1 file in KJZ1 followed by a little-endian u32 uncompressed length and an LZ4 block. The loader bounds the decoded size by 256 MiB per room and the existing triangle budget per detail group. It then applies the original format and digest validation. Texture bindings, digests and filenames are unchanged. Files stay raw if compression would increase their size.
- A .kjroom starts with KJR1 and a 32-byte BLAKE3 digest of the remaining bytes. These contain a little-endian u32 JSON length, the original JSON metadata with empty static arrays, and one block per surface. Each block has two u32 counts (vertices, indices), then contiguous f32 position, normal, UV and optional lightmap UV arrays followed by u32 indices. Rigged furniture stays in the header. The reader checks byte lengths and digest, then uses the regular section validator before any cut. Keep only one representation per room. An adjacent JSON file takes precedence.
- Fine detail stays in the same hashed files in both packs. Long runs in 03a, 06a, 07a and 09a use `stream.py --span 11` to keep dense groups local. This is a splitting target. Small groups and surfaces that cannot be usefully simplified can still span a longer distance.

## Bridge and clearance review

The later bridge pass changes the command deck to 593 groups. The escape deck still has 286. The final compressed pack occupies 773.3 MiB. It includes 12 open display surrounds and six banks of controls. Retain the original screen surfaces, keyed lights, transparent window layer and exterior. Measure the pitch of the keyboard separately from the rake of the display above it. A housing fitted to a seat pivot can intersect its panel.

Follow the lip of the helm aperture. The cockpit widens below deck. A rectangular opening based on its widest point used to expose space from above. The current job has separate clearance checks above and below that lip. Inspect the shape looking down and in reverse, including the clipped corners at the rear. Also inspect the illuminated strips along the seat fronts. Keep the native strip clear of the raised sill with a continuous backing behind it.

The review plan includes seven close and overhead views for these checks in addition to the original 57. In future rooms, include a low-angle test of illuminated surfaces that survive after their supporting geometry is replaced.

The command and escape decks share support frames. Fit the feet to a narrowing in the original aisle and leave both walking lanes open. The four rooms using these frames have 46 named clearance volumes between them. The test near the cargo terminal came from a real save where a character stood inside a frame. For each new interaction, load the save, wait for gameplay and issue `dump terminal` in the capture commands. Pass the resulting file to the room checker.

```sh
python3 -B tools/remaster/rooms.py check target/ship/library/10a.toml --pose "$play_run/terminal.json"
```

To see the fit, add `--map target/ship/terminal.html` with a fresh filename. Open the local page and select a protected space. Move the height slider to inspect the shoulder line, low trim and overhead supports. White lines show horizontal sections through the fitted replacement triangles. Teal marks protected volumes at that height. Pointer coordinates include the room offset for comparison with captures.

The checker tests whole triangles against the full boxes. On a collision it still fails the command and marks the first offending face and volume in red. Fix that contact, then repeat with a fresh path. The diagram rounds section endpoints to millimetres and omits faces parallel to the slice. It cannot show the original scene, animated doors or unmeasured parts of a route. Keep the plots in local scratch space.

Repeat `--pose` for more positions. Each sample protects a 0.56 m square from 8 cm above the soles to 1.90 m above them. The checker rejects samples from another module or outside the room bounds. The terminal sample fails on the old frame and passes on the new one. These samples cannot check the path between saves or a second actor.

A longer scripted pass reached all 64 goals through the pod gallery and into Taris with the revised bundle. It used `--skill security=2 --god --mighty` in an isolated profile to exercise the route. It still reported the single missing script seen in the original run. Check ordinary play and the boarding sequence separately.

## Local validation before the bridge instrument pass

The command module and escape deck were reviewed at 30 and 27 matched 1600 × 900 angles respectively with enhanced lighting, TAA, PBR and full SSR. The original launch had no room detail. The preview registered 585 groups in the command module and 286 in the escape deck with zero failed detail loads. A saved game at the open cabin hatch switched off, on, off and on at 0, 2, 4 and 6 seconds without a level reload.

The combined preview passed 25/25 opening and return goals and 55/55 full Endar Spire goals. An extended route in an isolated profile reached all 62 goals with the bundle, including seven additional save points. Both original and preview runs reported one missing script. Simulation checks cannot detect a purely visual obstruction. Review the pod threshold from both ends, from the terminal, and in the boarding cut before release.

### Full ship build and first load

The clean Blender build produced 17 rooms and 871 streamed groups. The two modules together bind 2,165 image and TXI names to 369 unique files. The pack measured 1,438.5 MiB before geometry compression and 768.9 MiB after it. Textures accounted for 220.0 MiB in both. Decoding all 888 geometry files reproduced every original byte.

Rebuilding after signed-zero normalization changed mesh digests. Across all 57 matched cameras the average absolute channel differences between the two preview builds were 1.57/255 on the command deck and 1.16/255 on starboard. Repeated original launches measured 1.56 and 1.41 respectively. Effects and temporal filtering vary between launches.

The viewer now checks the fitted-light grid cache when it discovers ray support after loading the scene. The initial light fitting and direct-scale sampling can process separate rooms in parallel. Retain the original order of sums inside each room and the final area sum. A changed reduction order can alter the exposure on a large deck.

In separate empty stores, single 1280 × 720 viewer launches on the same 16-thread machine gave the following scene-spawn times (images, meshes and materials, including initial light fitting). Keep the pack fixed when measuring. Use a fresh `KJK_STORE` for each cold run and compare the resulting fitted-light cache payloads.

| Module | Serial | Parallel | Cache output |
| --- | ---: | ---: | --- |
| Command | 22.48 s | 6.29 s | Byte-identical |
| Escape | 7.38 s | 3.25 s | Byte-identical |

An earlier 1600 × 900 launch with the same command-deck pack measured 22.43 s cold and 2.28 s with a populated cache. These figures cover a single viewer phase. Measure gameplay transitions separately.

### Checked walking runs

Use the release launcher in isolated profiles with a fresh process per sample. The cabin needs the [opening review fixture](REVIEW.md) with area entry bypassed. Starboard uses the standard area with no override. Keep live switching disabled. A conversation can take over even in a test fixture. Verify the screenshots alongside the measurements.

```sh
# Run this once with the art variables unset and once with the bundle.
unset KJK_ROOM_ART_LIVE KJK_ROOM_ART_CUES KJK_ROOM_SURVEY
export KJK_GPU_TIMES=1 KJK_LIGHTING=enhanced KJK_AA=taa KJK_SSR=full KJK_PBR=1
moves='1.6s;1.6s w walk;1.6s s walk;1.6s a walk;1.6s d walk;1.6s w walk;1.6s s walk;1.6s a walk;1.6s d walk;3s'
measure='dump warm;wait 600f;dump measure;wait 70f;dump finish;screenshot end;quit'
target/release/kjk play --stage end_m01aa --at 15.5,21.1,-1.27,180 --camera third \
    --headless --size 1920x1080 --moves "$moves" --cmds "wait 50f;dump start;wait 103f;$measure"

# In the standard view, advance the opening radio lines before the walk.
intro='0.6s;'
for i in $(seq 1 14); do intro="${intro}0.1s skip;0.2s;"; done
target/release/kjk play --stage end_m01ab --at 49.88,120.26,0,0 --camera third \
    --headless --size 1920x1080 --moves "$intro$moves" --cmds "wait 50f;dump start;wait 388f;$measure"

# Supply each module's reported run directories separately.
python3 -B tools/remaster/walk.py --off "$original1" "$original2" --on "$preview1" "$preview2"
```

The checker requires a displacement of at least 30 cm between warm and measure and a walking animation in the samples. It checks for fades, dialogue, failed pipelines, missing detail, changes of scene and mismatched adapters or output sizes. Sampling cannot rule out interruptions between dumps. Check the settings and inputs match and inspect the final shot.

In the command module, share matching mip chains as workers finish decoding. Compare dimensions, format, mip lengths and BLAKE3 digests. Drop the temporary lookup before any material adjustments. Only share GPU images for chains that still have the same storage after copy-on-write edits. Use the same room pack for both builds.

Release Vulkan on one RTX 4070 Ti SUPER. Each timed sample contained 602 frames at a paced 60 fps. Process figures are the medians of the per-run Linux peak RSS and KJK footprint respectively. GPU figures span the per-run medians of the last seven NVIDIA pmon framebuffer samples. Frame and opaque pass times are per-run ranges. Hitches are totals.

| Walk | Runs | Peak MiB | Process MiB | GPU MiB | Opaque ms | Frame p95 ms | Hitches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cabin, off | 2 | 1,648 | 1,622 | 813–817 | 1.10–1.48 | 17.31–17.38 | 1 |
| Cabin, on, late sharing | 3 | 4,337 | 4,298 | 1,521 | 2.22–2.63 | 17.34–17.36 | 0 |
| Cabin, on, sharing during decode | 3 | 4,072 | 4,039 | 1,503–1,525 | 2.17–2.44 | 17.34–17.35 | 0 |
| Starboard, off | 2 | 1,359 | 1,332 | 813 | 0.96–1.57 | 17.05–17.07 | 0 |
| Starboard, on, sharing during decode | 2 | 2,141 | 2,120 | 1,117–1,181 | 2.14–2.49 | 17.01–17.03 | 0 |

The command module saved 265 MiB of median peak RSS with early sharing. Both builds drew 52 near groups with 1,533,022 triangles at the cabin measurement point. The sample size and single GPU limit the conclusions. Check lower-tier hardware and real campaign transitions before setting defaults.

### Thirteen-room command-deck dialogue sample

The earlier twelve-room and thirteen-room corridor measurements used movement inputs but stopped in the opening conversation. Both the warm and measured dumps show the same player position and dialogue. Treat these as load and static scene costs only.

Use the same settings and route as the twelve-room test below. Texture clones share immutable mip data and copy on write. Identical room images can share their pixel data even when material settings differ. The command module shared 593 MiB across 695 image aliases and the escape deck 141 MiB across 169. These are logical byte counts, separate from the sampled process and GPU memory.

| Mode | Process MiB | GPU MiB | Opaque ms | p95 ms | p99 ms | Hitches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original, one control per build | 1,563–1,827 | 815 | 1.09–1.75 | 17.29–17.46 | 17.73–18.12 | 0 |
| Loose compact, before sharing | 4,852–4,953 | 1,585–1,587 | 2.16–2.17 | 17.46–17.62 | 18.86–19.38 | 3 |
| Loose compact, shared | 4,209–4,449 | 1,651 | 2.20–2.61 | 17.38–17.43 | 17.96–17.98 | 0 |
| Indexed bundle, shared | 4,272–4,341 | 1,585–1,631 | 2.14–2.22 | 17.35–17.37 | 17.86–18.10 | 0 |

The two compact runs per build averaged 574 MiB less process memory after sharing. GPU use increased slightly in that sample. The indexed bundle ran in a game view with only the walk fixture in override. Repeat on a lower-tier GPU and through a module change before selecting defaults.

To isolate LZ4, repack the same clean build both ways. In four additional launches (raw, LZ4, LZ4, raw), the room-loading phase took 478–502 ms raw and 549–578 ms compressed. Frame p95 was 17.36–17.44 ms raw and 17.57–17.73 ms compressed. All four recorded zero hitches. This small sample included background authoring work. Use uncompressed rooms for fast iteration and test compressed delivery on the target machine.

### Twelve-room dialogue sample before adding the bridge

RTX 4070 Ti SUPER, Vulkan, 1920 × 1080, third person, enhanced lighting, TAA, full SSR, two runs per mode. These samples used the [walk fixture](STREAMING.md#playable-walk) with `--at 28.3,20.72,-1.267,0`. Wait 155 frames and measure 600 frames with live switching disabled. Room time is the scene loader's rooms phase. GPU memory is the median of the last seven per-process samples. The frame cap and the single adapter limit the conclusion.

| Build | Room load ms | RSS MiB | GPU MiB | Opaque ms | p95 ms | p99 ms | Worst ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Original | 6–8 | 1635–1760 | 815–817 | 1.08–1.17 | 17.25–17.26 | 17.78–17.99 | 18.70 |
| JSON | 1082–1363 | 4521–4621 | 1523–1587 | 2.35–2.56 | 17.35–17.38 | 18.10–18.28 | 69.17 |
| Compact | 336–346 | 4436–4468 | 1511 | 2.08–2.32 | 17.30–17.38 | 18.02–18.11 | 27.60 |

The twelve-room compact pack occupied about 1.02 GiB on a hard-link-capable volume, down from about 1.80 GiB. An independent decode matched all 659 static surfaces at f32/u32 precision and all texture bytes. The 23 camera pairs showed small pixel differences between launches. Investigate frame spikes, resident CPU copies and lower-tier GPU performance before choosing defaults.
