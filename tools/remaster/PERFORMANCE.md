# Measuring streamed environments

Use a release launcher. Check the same pack, camera, stage, profile, resolution and renderer settings in every comparison. Keep the original game view read-only. For visual comparisons, start with a separate original OFF run, then repeat with room art ON. A hidden layer in a live F10 preview still occupies memory.

## Repeat the measurements

1. Follow the [checked walk](SHIP.md#checked-walking-runs). Start a fresh process per take. Use the same third-person movement loop for each variant. Check the final images and inspect `warm`, `measure` and `finish`. Keep the timed interval free of screenshots and extra dumps. A dump resets the timing counters.
2. Compare a paced walk with an uncapped walk. For the latter use `KJK_UNCAPPED=1 KJK_LOW_LATENCY=on KJK_LATENCY_QUEUE=3` on both builds, specifying both intervals in milliseconds. Use `wait world;dump start;wait 2300ms;dump warm;wait 10000ms;dump measure;wait 1100ms;dump finish;screenshot end;quit`. Use a longer interval where needed to record at least 600 frames of actual movement.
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

## Endar Spire reflection review · 18 December 2026

Use the [nine camera poses](reviews/rt-reflections.toml) for visual review. Capture original room art OFF and the remaster ON with the same pose, PBR, enhanced lighting and TAA. Use a second, separate run with art ON in both builds to isolate renderer changes.

```sh
KJK_PREVIEW_RT=full python3 tools/remaster/review.py \
  --plan tools/remaster/reviews/rt-reflections.toml --settle 100 \
  --binary "$KJK" --bundle "$PACK" --out "$OUT/visual"
python3 tools/remaster/rt_benchmark.py --binary "$KJK" --bundle "$PACK" \
  --baseline "$OLD_KJK" --out "$OUT/timings"
```

Use a clean profile and fresh output directories. Omit `--baseline` to measure only the new build. The benchmark requires hardware ray queries and GPU timestamps. It runs each setting in a fresh process, waits for streaming, and rejects samples with missing pipelines, unsupported ray settings or geometry changes. All timing runs use the same remastered art. The raster control disables ray queries while keeping screen-space reflections.

### What changed

KJK traces a hardware ray when a reflective surface misses the screen-space image. The hit now reads the same packed room triangle as diffuse global illumination. We use its surface colour, geometric normal and emission. The peak channel limits the influence of a bright lamp without shifting its hue. Hits without room metadata retain a neutral approximation. Direct lights already support a line segment, so nearby strip lights use the closest point along their length. Broad rectangular area lights and their soft shadows would need a separate sampling and visibility budget.

In baked areas, the far probe grid supplies static light. When combat lighting is active, including its decay, the near grid contributes its dynamic bounce. Reflections-only mode skips the near grid. Rooms running full dynamic GI already have combat bounce in their near static-plus-dynamic result.

With temporal blending, neighbouring glossy pixels sample different parts of the reflection cone. A 3×3 filter expands to 5×5 for rougher full-resolution highlights. It uses depth, roughness and strength to avoid smearing reflected light across silhouettes. The underlying scene stays sharp. Full RT uses an additional RGBA16F target (15.8 MiB per 1080p view, 63.3 MiB at 4K). Half resolution reuses its existing target. This adds no secondary rays. Full resolution also uses the [temporal filter](#reflection-stability-and-indirect-light) described below.

### Visual checks

The original-only Terra review identified the cool blue quarters, burgundy arches, etched matte decks and local amber instruments as anchors. The paired review found a brighter crossing wall and bridge deck. With art and RT settings held constant the initial material change barely moved mean brightness in those regions. A full-resolution inspection of the ramp exposed noisy highlights on the lower wall and helmet. Always inspect these against the original at native size and check multiple frames with a fixed camera. Inspect the helmet silhouette, deck engraving, bright wall bands and the dark edges around the windows.

The final Terra review found moderate residual sheen on the sloped ramp and low to moderate noise in those highlights. Quarters and crossing floors remained matte. Six fixed-camera frames with animation frozen showed mixed temporal results. Mean per-pixel standard deviation of display luma (0–255) changed from 1.37 to 1.12 on the helmet and from 1.12 to 0.77 on a wall highlight. A second wall patch rose from 0.10 to 0.85 and the shoulder rose from 0.65 to 1.02. These are small samples from the old and new full RT builds with art ON. Inspect moving footage before promoting this to a default.

### Warm GPU timings

RTX 4070 Ti SUPER, Vulkan, 1920×1080, TAA, enhanced lighting, PBR, uncapped release launcher. Each cell gives the median GPU time for the whole reflection pass in milliseconds. One three-second stationary sample per camera and setting, with the same 5,749,879 traced room triangles across RT builds.

| View | Previous full RT | New full RT | New half RT | Full SSR without rays |
| --- | ---: | ---: | ---: | ---: |
| Crew quarters | 0.229 | 0.327 | 0.123 | 0.102 |
| Crossing | 0.214 | 0.332 | 0.131 | 0.093 |
| Bridge | 0.343 | 0.511 | 0.184 | 0.163 |

These reflection measurements predate the direct-lighting preview below. Selecting ray support alone does not turn on all the effects.

Full RT frame time at the 95th percentile ranged from 2.70 to 2.86 ms. Half RT ranged from 2.39 to 2.45 ms. These are isolated static views on one desktop GPU. Repeat the checked walk and test slower hardware before choosing a player default.

## Full ray tracing in previews

[Preview settings](preview.py) request direct lighting even in Enhanced mode, where automatic direct lighting normally leaves the original lightmaps alone. Full and half both enable hardware shadows, direct lighting, contact shadows, global illumination, ambient occlusion and reflections. Half uses a smaller reflection target and skips temporal reflection history. The [launcher instructions](README.md#live-room-preview) include a raster control. F10 keeps the rendering settings fixed and invalidates the direct lighting, probe and reflection histories when the visible geometry changes.

The direct pass samples the length of fitted strip lamps and sends one additional short ray per nearby half-resolution sample for contact shading. Its contribution fades with hit distance and view depth. Reprojection rejects depth and normal discontinuities. Contact history shares existing storage. A bright sample is limited consistently for both diffuse and specular response. In Enhanced and externally baked scenes, the renderer combines the traced and authored results in linear light and bounds the new fill by the local light level. This protects deliberately dim sections of the route.

The module viewer now includes visible creature bodies in the hardware ray scene. The viewer uses rest bounds for selection and posed triangles for intersections. Gameplay keeps its existing cast. The ramp view previously reported zero character triangles and now traces 25,472. The figures below include that extra work. They compare the same art pack and explicit full settings on both releases. The raster control uses the new release.

| Warm stationary view | Raster p95 | Previous full p95 | New full p95 | New full p99 | Direct pass median |
|---|---:|---:|---:|---:|---:|
| Crew quarters | 1.87 ms | 4.42 ms | 4.50 ms | 4.76 ms | 0.33 ms |
| Crossing | 1.97 ms | 4.86 ms | 5.61 ms | 5.95 ms | 0.31 ms |
| Bridge | 1.92 ms | 5.11 ms | 5.50 ms | 5.87 ms | 0.36 ms |

With half-resolution reflections, p95 was 4.22 ms in quarters, 6.00 ms at the crossing and 5.87 ms on the bridge. These samples show no consistent frame time saving from lowering reflection resolution.

RTX 4070 Ti SUPER, Vulkan, 1920 × 1080, TAA, Enhanced, uncapped release module viewer. One three-second sample per view after streaming and pipeline warm-up. New full runs peaked at 6.76 ms per frame and 2,964 MB reported process footprint. Opaque draws averaged 72, 140 and 119 respectively. The crossing has the largest increase. These short stationary runs exclude cold compilation, travel and live combat. Check those separately before changing player defaults.

## Reflection stability and indirect light

Both diffuse probe grids now gather from a snapshot taken before either dispatch. This costs 1.88 MiB and prevents a probe from reading a neighbouring workgroup's partially updated result. A bounce uses the probe's relocated position, surface orientation and directional distance moments to reduce transfer through walls. Sparse samples fade instead of contributing a full-strength bounce from a nearly hidden probe.

The full RT composite reprojects the previous glossy contribution and its attenuation using the receiving surface's motion. Compare material tags and depth at each tap, clip the history to the local spread and reduce reuse during rapid motion. The reflection itself can move independently of the receiver. Check fast highlights, silhouettes and cuts in motion. The two RG32Uint history targets add 31.6 MiB at 1080p or 126.6 MiB at 4K per full-resolution jittered RT view. Half resolution keeps the spatial filter. Neither change adds rays.

Use the [matched cameras](reviews/rt-reflections.toml) with the pack enabled on both releases. Freeze animation, warm the scene with a screenshot, settle 160 frames, then capture twelve frames with three frames between screenshot commands. Repeat with `KJK_SSR_DEBUG=1` to isolate the reflection contribution. At 1600 × 900 the mean per-pixel standard deviation of 8-bit display luma was as follows.

| View | Reflections before | Reflections now | Whole frame before | Whole frame now |
|---|---:|---:|---:|---:|
| Ramp | 0.383 | 0.289 | 0.950 | 0.869 |
| Crossing | 0.272 | 0.220 | 1.065 | 1.085 |
| Bridge | 0.166 | 0.120 | 0.965 | 0.999 |
| Quarters | 0.056 | 0.051 | 0.815 | 0.807 |

The improvement is specific to reflections. The crossing and bridge showed slightly more variation across the whole frame. Short samples cannot establish the absence of ghosting or flicker. A second isolated run agreed within 0.008 luma units in all four views.

The same 1080p release benchmark on the RTX 4070 Ti SUPER gave full-profile p95 times of 4.02, 4.90 and 4.72 ms in quarters, crossing and bridge. Median GPU reflection cost increased by 0.035–0.042 ms and GI by 0.006–0.010 ms. Half and raster also completed.

On the [scripted walk](SHIP.md#checked-walking-runs) starting at the command ramp, the paired uncapped ten-second samples gave p95/p99 of 5.63/6.07 ms before and 6.29/7.01 ms after. Both had zero hitches and about 430 opaque draws. The new build recorded 1,851 frames and a 3,950 MB footprint. A separate first run recorded eight hitches with a 140 ms maximum. The cause remains open. An intermediate probe-only build crashed once at process exit after captures. The repeat under a debugger and the combined release completed normally.

## Local light and room preparation

Ultra samples six fixed midpoints per local light chord. It uses the nearest point of each fitted strip and traces one visibility ray at the scattering centroid for significant contributions when hardware rays are available. This approximates partial shadows across a strip. The density, 16-light limit and resolution cap stay the same. Low and High retain their existing point samples. Areas with an active fog grid continue to use that grid for local light.

Release Vulkan on RTX 4070 Ti SUPER at 1920 × 1080. One three-second stationary interval after settling per view using [the benchmark](rt_benchmark.py). Both binaries received the full profile with Ultra requested. The previous local pass treated Ultra like High. These GPU medians isolate the volumetric pass. The full frame includes other work.

| View | Previous GPU ms | Ultra GPU ms | Ultra frame p95 ms |
| --- | ---: | ---: | ---: |
| Quarters | 0.104 | 0.152 | 4.06 |
| Crossing | 0.076 | 0.132 | 4.99 |
| Bridge | 0.132 | 0.193 | 4.84 |

Half and raster also completed. The following check used the command ramp walk, the same full profile and a separate process each time. Start measuring after `wait world`, record the first 2.3 s separately and then measure ten seconds of movement. A fixed frame wait can expire on the loading screen. Fresh runs used separate empty home caches. Driver and OS state can still vary.

| Cache and build | First 2.3 s max ms | Movement p95 / p99 ms | Movement max ms | Movement frames ≥33.4 ms |
| --- | ---: | ---: | ---: | ---: |
| Fresh, previous | 185.29 | 7.42 / 9.61 | 90.93 | 1 |
| Fresh, updated | 12.76 | 5.75 / 6.13 | 7.76 | 0 |
| Reused, updated 1 | 12.54 | 5.82 / 6.28 | 7.76 | 0 |
| Reused, updated 2 | 10.66 | 6.26 / 7.03 | 53.70 | 1 |

The first complete set of 5,745,593 room triangles now builds after two matching frames, including while the camera is held during pipeline warm-up. Partial sets and subsequent changes retain the 30-frame settling period. All three updated runs had one complete build at world entry and no further room builds. Preparation still took 107–139 ms of CPU time during startup. The remaining 53.7 ms frame occurred in an interval with a 50.0 ms render graph maximum, a 0.66 ms maximum CPU ray build and no measured GPU pass over 3.8 ms. The cause remains open.

In the live switch check the original and remaster traced 77,282 and 5,745,593 room triangles respectively. A switched run crashed on exit after the last capture and save on both an intermediate and the updated build. A debugger repeat matched eight simulation ticks with its control. Two consecutive normal repeats matched three and six ticks respectively. All three repeats exited cleanly. Keep process exit status in the check even when all screenshots exist.

## Near-field indirect light · 19 December 2026

The [bounce cameras](reviews/rt-bounce.toml) use the full lighting preview. The comparison gallery switches art OFF and ON with the same renderer settings. Timing comparisons below hold the remaster ON and change only the executable. Measurements are single warm 1080p samples on an RTX 4070 Ti SUPER using Vulkan, uncapped, TAA and full-resolution reflections.

| View | Previous FPS | Updated FPS | Previous / updated frame p95 (ms) | Previous / updated direct pass median (ms) |
| --- | ---: | ---: | ---: | ---: |
| Quarters | 221.8 | 217.5 | 4.74 / 4.79 | 0.328 / 0.341 |
| Crossing | 181.7 | 178.7 | 5.68 / 5.78 | 0.314 / 0.321 |
| Bridge | 180.8 | 177.3 | 5.74 / 5.82 | 0.370 / 0.381 |

The ten-second walking sample on the command ramp went from 6.09 to 6.24 ms mean, 6.43 to 6.62 ms p95 and 6.77 to 7.07 ms p99. Both had zero reported hitches during the sample, one complete room build before it and no further builds. Each still had three startup hitches. The 5,745,593-triangle room took about 120 ms CPU to prepare. These numbers exclude that cost from the walk.

With both traced direct light and probe GI active, reuse the cosine-weighted contact ray for surface colour and emission out to 85 cm. The contact term still stops at 38 cm. Filter against motion, depth and normals. The combined reservoir and irradiance histories retain the same total byte count and free two bindings for the existing surface tables. On static receivers, KJK_RT_DIRECT_DEBUG=5 isolates the magnitude of local tint change plus emissive spill before material shading. It excludes the broad lighting and moving-panel correction. Use the same art on both builds to check the latter.

The pre-optimization build spent 4.02 ms in the crossing opaque pass. Sharing the probe blend for normal and diagnostic shading brought this to 3.64 ms, against 3.56 ms before the change. Check that pass as well as ray timings when editing the surface shader.

With animation held, take 12 frames per view at 1600×900 after settling, separated by three frames. Mean per-pixel temporal standard deviation in 8-bit luma went from 1.62 to 1.51 at `jamb`, 1.09 to 1.17 at `crown` and 0.87 to 0.84 at `panel`. Watch the uphill hatch in motion.

The intermediate build and the first optimized live run both exited with SIGSEGV after the final capture, quit and save. The debugger repeat exited cleanly, matching its control at three common simulation ticks. Two further runs outside the debugger passed with 11 and 8 matching ticks, the second with checked shaders. OFF and ON traced 77,282 and 5,745,593 room triangles. The intermittent shutdown crash remains unresolved.
