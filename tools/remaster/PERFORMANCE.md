# Measuring streamed environments

Use a release launcher. Check the same pack, camera, stage, profile, resolution and renderer settings in every comparison. Keep the original game view read-only. For visual comparisons, start with a separate original OFF run, then repeat with room art ON. A hidden layer in a live F10 preview still occupies memory.

## Repeat the measurements

1. Follow the [checked walk](SHIP.md#checked-walking-runs). Start a fresh process per take. Use the same third-person movement loop for each variant. Check the final images and inspect `warm`, `measure` and `finish`. Keep the timed interval free of screenshots and extra dumps. A dump resets the timing counters.
2. Compare a paced walk with an uncapped walk. For the latter use `KJK_UNCAPPED=1 KJK_LOW_LATENCY=on KJK_LATENCY_QUEUE=3` on both builds, specifying both intervals in milliseconds. Use `wait 50f;dump start;wait 2300ms;dump warm;wait 10000ms;dump measure;wait 1100ms;dump finish;screenshot end;quit`. Use a longer interval where needed to record at least 600 frames of actual movement.
3. Repeat the paced walk with `KJK_RAYS=on` where supported. Check `traced`, `room_unfit` and the difference in cumulative `room_builds` between warm and measure. Detail transitions alone should leave this counter steady. Each real scene load is separate.
4. Compare first use with a reused lighting cache. Use a new empty `KJK_STORE` for each first run. Compare the **world up** marker in `facts.launch.marks` from a later dump. An early dump can precede the marker. The operating system and driver can still have warm caches. Keep this separate from in-game frame times.
5. Measure resident process memory and GPU allocations independently. For live switching, use `KJK_ROOM_ART_LIVE=1` and verify the active layer. Test repeated F10 presses and a route through both decks outside the timed interval. When measuring without a window, the engine bounds the backlog of unfinished GPU work even with the FPS cap off.

### Reading the walk report

`walk.py` reports frame distribution, mean main-thread timing, opaque draws and, with GPU timestamps, mean time for the main opaque pass. A hitch is a frame of at least 33.4 ms. A 60 FPS average can conceal a long pause. Check the maximum as well as p99. The GPU pass excludes post-processing and other work. For an uncapped test use `interval_fps` from the start and stop counters. When `partial_history` is true, the frame-time distribution and hitch count only cover the retained tail. The reported process footprint is Linux RSS on this test system. Memory accounting differs by platform.

## Endar Spire · 17 December 2026

Release Linux Vulkan on a Ryzen 7 9800X3D and RTX 4070 Ti SUPER, driver 620.85.02. Headless 1920 × 1080 with enhanced lighting, TAA, PBR, full screen-space reflections and GPU timestamps. The updated build ran with room art OFF and ON. The previous release build ran with the same 17-room pack ON. Visible detail thresholds were unchanged.

The test profiles bypass opening interruptions for the walk. Use the command ramp at `29.18,86.11,-1.27,90`, the bridge at `34.38,149.16,0,90` and the starboard turn at `51.16,120.14,0,0`. The first two are in `end_m01aa`, the last in `end_m01ab`. Input timing can change the distance travelled slightly. Each table uses three accepted runs per case. Timings and memory are medians of per-run values unless specified.

### Paced walks

The room art can still cost more GPU time than the original. The main changes here reduce memory and avoid stalls. Each timed interval contained 602 frames. The remastered builds both held about 59.8 FPS with no hitches in these walks. GPU memory is the median of per-process NVIDIA pmon framebuffer samples near the end of each run.

| Walk | Process MiB · OFF / before / now | GPU MiB · OFF / before / now | p99 ms · OFF / before / now |
| --- | ---: | ---: | ---: |
| Command ramp | 1,627 / 4,813 / 3,370 | 817 / 1,913 / 1,637 | 18.82 / 18.69 / 18.30 |
| Bridge | 1,615 / 4,914 / 3,334 | 815 / 1,745 / 1,575 | 18.21 / 18.32 / 18.52 |
| Starboard turn | 1,334 / 2,398 / 1,958 | 817 / 1,121 / 1,059 | 18.18 / 17.87 / 17.97 |

### Ray queries

The previous build rebuilt the room structures when a fine mesh replaced the base draw. Each rebuild also risked using a different triangle numbering scheme from the hit metadata. [Streamed pieces](STREAMING.md#what-the-player-sees) now trace the complete base with its own samples. Fine-only details can differ for ray hits. These runs enabled ray queries independently of the other quality options.

| Remaster ON | Room rebuilds · before / now | Hitches · before / now | Worst frame ms · before / now |
| --- | ---: | ---: | ---: |
| Command ramp | 12 / 0 | 12 / 0 | 181.86 / 21.32 |
| Bridge | 21 / 0 | 21 / 0 | 177.59 / 20.98 |

Counts are totals across the three walks. The worst frame is the maximum across all three. These checks cover camera movement after warm-up. They exclude initial builds, level loads and cutscenes.

### Live ray selection

F10 keeps both versions loaded. The former live preview included even the hidden room in hardware ray queries. The renderer now groups the room structures by layer and selects the active set when assembling each frame. It always keeps geometry shared by both versions. The geometry lookup table uses the full offset of each group, including short groups at a layer boundary.

| Deck | Resident triangles in preview | Traced OFF | Traced ON | Additional room builds |
| --- | ---: | ---: | ---: | ---: |
| Command | 6,823,710 | 77,282 | 6,746,428 | 0 |
| Escape | 2,760,875 | 40,369 | 2,720,546 | 0 |

After the initial build, eight switches per deck with four inspection stops matched both independent launches. Read `facts.ray_structures.room_traced_triangles` for the active count and `room_triangles` for the resident total. Use separate timing measurements for the cost of ray queries. Use the [live check](README.md) with `--check-rays` on a stationary gameplay save. The live preview still shares the lighting bake between layers.

### Uncapped throughput

These are engine frames per second over the full ten-second interval. They exclude display presentation. Ranges show all three runs, with the median first.

| Walk | Remaster before | Remaster now |
| --- | ---: | ---: |
| Command ramp | 311 (296–317) | 328 (326–336) |
| Bridge | 389 (378–394) | 383 (383–386) |
| Starboard turn | 380 (374–381) | 394 (381–394) |

The ranges on the bridge overlap. There is no clear throughput gain there. With live switching enabled, a separate single paced walk on the bridge used 4,790 MiB before and 3,438 MiB now. Test F10 independently of performance captures.

### Entering a module

These values use the same deck starts as the ramp and starboard walks. Run with `--cmds "wait 50f;dump start;wait 120f;dump finish;quit"`. The fresh cases use separate stores for every build and repetition. Read the marker on `finish`. The timing includes engine startup and shader preparation. It cannot predict a transition inside an already running game.

| Deck | KJK store | OFF | Remaster before | Remaster now |
| --- | --- | ---: | ---: | ---: |
| Command | Fresh | 2.04 s | 15.60 s | 6.76 s |
| Command | Reused | 2.35 s | 6.01 s | 2.69 s |
| Escape | Fresh | 1.98 s | 8.13 s | 4.41 s |
| Escape | Reused | 2.10 s | 2.51 s | 1.96 s |

On the command deck with fresh stores, light fitting fell from 8.37 to 2.80 seconds and probe work from 2.11 to 0.76 seconds. Nearby lights retain their original evaluation order. Conservative bounds reject batches of triangles before testing individual hits. The cache keys stayed the same, the fitted-light files matched byte for byte, and the decoded probe sets matched after sorting by position within each room (1,852 command and 749 escape). Room preparation runs in parallel and commits validated changes in order.

At spawn, surface queries now retain small bounding boxes and indices into the loaded room data. This removes two full copies of the triangles. Neither the navigation meshes nor the collision rules change. Check saber contact, animated equipment, moving doors and a full level transition whenever changing how this index is built.

### Static GPU checks and mesh ordering

The walks above keep the pack fixed to isolate runtime costs. A second experiment changed only the triangle order in the close-up meshes. [Streaming](STREAMING.md) now groups triangles using the existing first-use vertex order after splitting the surface. Repacking the 17 rooms verified the full set of oriented triangles, including all ten floats at each corner, across 950 detail files and 19,404,941 triangles. Triangle counts, attribute values, base reduction and detail distances stayed the same. A vertex-cache model helped choose the order. The FPS figures below come from hardware.

Launch `module k1 end_m01aa` with the `ramp` and `bridge` cameras in [the review plan](reviews/endar-spire.toml). Use the uncapped settings above, wait 150 frames and settle for 3.5 seconds after setting each camera. Start with a dump, wait 900 frames, then dump again. Each row shows median FPS across three runs at native resolution. The four columns separate the original layer, previous remaster, runtime changes on the same pack and runtime changes plus the reordered pack.

| RTX 4070 Ti SUPER | Original OFF | Remaster before | Updated engine | With reordered pack |
| --- | ---: | ---: | ---: | ---: |
| 1440p ramp | 659.2 | 274.2 | 284.7 | 304.0 |
| 1440p bridge | 700.7 | 410.0 | 409.2 | 417.3 |
| 2160p ramp | 307.2 | 154.3 | 153.0 | 156.8 |
| 2160p bridge | 357.7 | 202.8 | 201.7 | 204.0 |

These views omit gameplay and presentation. No frame reached 33.4 ms across these stationary samples. At 2160p the remaster throughput change is small. The biggest gains were at 1440p on the ramp.

### Integrated graphics

The same machine’s integrated Radeon ran the same locations under Mesa RADV 26.3.2. These checks used the updated runtime throughout, without hardware ray queries. Each stationary interval started after a 5.5-second settle and contained 302 frames. One original control per resolution, three remaster samples per pack at 720p and two at 1080p. The last column shows two additional 720p runs using the reordered pack with `KJK_SSR=half`. This setting changes reflection resolution only.

| Integrated GPU | Original OFF | Remaster ON | With reordered pack | With half-resolution reflections |
| --- | ---: | ---: | ---: | ---: |
| 720p ramp | 87.5 | 32.6 | 33.7 | 36.7 |
| 720p bridge | 96.9 | 43.5 | 46.1 | 50.6 |
| 1080p ramp | 42.1 | 17.4 | 17.8 | — |
| 1080p bridge | 47.2 | 22.4 | 23.3 | — |

At 720p with the reordered pack, the main opaque pass alone took about 16 ms on the ramp. The early prepass added 4.5 ms and full-resolution reflections another 3.4 ms. Half-resolution reflections are worth trying on this GPU. Neither location sustained 30 FPS at native 1080p with full reflections. These samples cannot establish minimum specifications for other GPUs or areas.

### Integrated graphics in motion

Use the same three starting positions with the final pack, `KJK_UNCAPPED=1`, `KJK_RAYS=off` and the default headless queue. Wait four seconds, repeat the W/S/A/D walk six times at 1.6 seconds per key, then idle for two seconds. Take the warm dump after 5.25 seconds, measure for 29.2 seconds and wait 1.1 seconds before taking a final dump and screenshot. This gives at least 600 rendered frames on each run. Check for real movement, completed detail streaming and the intended GPU in every take.

| Radeon gameplay · Remaster ON | 720p Quality · FPS | p99 ms | 1080p Performance · FPS | p99 ms |
| --- | ---: | ---: | ---: | ---: |
| Command ramp | 38.4 | 28.2 | 33.2 | 32.6 |
| Bridge | 52.9 | 21.2 | 42.3 | 25.8 |
| Starboard turn | 48.1 | 22.4 | 40.2 | 26.7 |

Both options use `KJK_SSR=half`. At 720p use `KJK_AA=taa_quality` with High shadows. At 1080p use `KJK_AA=taa_performance` with Low shadows, which reduces shadow detail and reconstructs the image from 960 × 540. The ramp results use the medians of three walks per setting. The other two routes each have one spot check per setting. The lower shadow setting was confined to the test profile.

The same ramp walk at native 720p with full reflections had a median of 24.1 FPS across three runs, well below the stationary view. Half-resolution reflections alone gave 25.8 FPS in one walk. The main opaque pass took 26.4 ms at native 720p and 15.3 ms with the Quality option. For this GPU, start with the 720p Quality option and leave shadows on High. Only 2 of 3,371 ramp frames reached 33.4 ms at 720p Quality. At 1080p Performance, 21 of 2,910 reached that threshold. Recheck on the target hardware before changing defaults.

### Final preview verification

With the reordered pack and the live ray fix together, the RTX 4070 Ti SUPER averaged 59.8 FPS in each of eight paced 1080p walks. These covered all three locations with hardware rays off, the ramp and bridge with rays on, and all three locations with both rays and live switching enabled. Each combination ran once. No frame reached 33.4 ms. The slowest took 23.84 ms. Switches themselves were checked separately.

| Final preview · Remaster ON | Paced p99 ms | Live with rays p99 ms | Uncapped FPS |
| --- | ---: | ---: | ---: |
| Command ramp | 17.75 | 19.61 | 342 |
| Bridge | 18.06 | 18.44 | 385 |
| Starboard turn | 17.64 | 17.94 | 420 |

Uncapped figures use the median of three full intervals per location with hardware rays off. The display and compositor can limit the frame rate players actually see.

In separate two-minute checks of the headless frame queue, process memory after 30 seconds ranged from 3,255 to 3,351 MiB paced and 4,161 to 4,172 MiB uncapped. No sample showed more than three outstanding GPU frames. Keep watching the queue and memory during longer tests when changing capture or latency code.

### Final preview check

Seventeen more walks used the reordered pack and the final runtime. The three regular walks, two standalone ray walks and three live ray walks all averaged 59.8 FPS. None had a frame of 33.4 ms or longer. The live runs kept both art sets loaded, with the remaster visible. They traced only the active geometry and shared surfaces, with no additional room builds.

| 1080p walk | F10 enabled with rays · p99 / max ms | Uncapped without rays · median FPS (range) |
| --- | ---: | ---: |
| Command ramp | 19.61 / 23.84 | 342 (312–346) |
| Bridge | 18.44 / 21.01 | 385 (362–406) |
| Starboard turn | 17.94 / 20.79 | 420 (402–423) |

The timings with rays use one paced run per location. The uncapped figures use three runs each. Separate rapid switches on each deck matched the triangle counts from independent OFF and ON launches. An assisted OFF and ON replay reached Taris with identical simulation hashes at all 70 sampled ticks. Frame interpolation can still change the displayed character position between runs.
