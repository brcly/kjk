# Distance-based room detail

Use this optional pass for dense lightmapped rooms after the [optimization pass](OPTIMIZATION.md). Keep the optimized bake as the fixed-detail control. The exported pack works through the same `KJK_ROOM_ART` preview path. Existing room manifests still work.

## Build

Use the same Python environment, reducer and fresh output directories as the optimization pass. The authoring and packing steps for streamed rooms also require the Python `blake3` package. The runtime uses the existing Rust dependency.

```sh
d=target/berth
python3 -m pip install blake3
python3 -B tools/remaster/stream.py "$d/optimized" --reducer "$d/reduce" --out "$d/streamed"
python3 -B tools/remaster/rooms.py pack "$d/streamed" --out "$d/stream-preview"
```

Pass additional room directories to `pack` to mix fixed and streamed rooms. Stage the output's `override` in a disposable game view as in [production](PRODUCTION.md). Set `KJK_ROOM_ART` to the absolute path of the output's `rooms`. Preserve each module's `detail/` directory next to its manifests. Always regenerate from the optimized source when changing thresholds.

## What the player sees

- Each eligible surface is split by triangle centres along the longest axis into groups of at most 60,000 triangles. The reducer locks borders and targets 8 mm of error. Tune with `--group-triangles` and `--error-mm`. Keep the original surface if any group saves less than 15%. Small, unlightmapped and emitting surfaces and separate furniture replacements stay fixed.
- The base keeps the complete room, including the cut boundaries and baked UVs. The near mesh restores the optimized vertices, normals and both sets of UVs. It uses the same material and takes the place of the base on that draw. Collision, scripted objects and game state stay independent.
- Splitting by position scatters triangles that shared vertices. For the near draw, `stream.py` uses the optimizer’s first-use vertex numbers to group nearby reads again. Only whole triangles move. Winding, attributes, material boundaries, group membership and the base reduction stay intact. Regenerate the streamed room and repack it to get the new detail keys. Existing packs still load.
- Distance is measured from the camera to the nearest point of each group's box in metres. Within the room visibility set, queue from 7 m and prefer closer groups. Switch to fine detail at 5 m, return to base beyond 6 m. Keep the fine handle for 1.5 seconds outside 9 m or out of view to tolerate reversals and preview toggles.
- Up to three reads run in the background. Publish at most two new meshes per frame and allow two frames before selecting them. Each little-endian KJD1 file contains vertex and index counts, ten floats per vertex and u32 indices. Its BLAKE3 digest is its filename. Packing checks the digest. Runtime checks the digest, lengths, bounds, normals and indices. A missing or invalid file leaves that group on its base until the next scene load.
- Identical static room images can share a GPU handle when encoding, dimensions and every mip match. Resource names, material settings and light bindings remain local. This saves duplicate uploads within a module. Textures and base geometry still load at module entry. Disk files and CPU texture records can still be duplicated.
- At upload, the streamed base and fine draws omit uniform white vertex colours. Validated groups with at most 65,536 vertices use 16-bit GPU indices. KJD1 files still store 32-bit indices. Positions, normals, both UV sets and triangle order stay the same.
- Hardware rays use the complete base surface and its matching per-triangle samples. A fine draw can have different triangle numbers. Keeping rays on the base prevents a camera move from rebuilding all the room acceleration structures. Tiny features visible only in the fine mesh may differ in a ray hit. Check that the base preserves silhouettes and light seals.

## Check a new space

Inspect `facts.room_detail` in console dumps from both `module` and `play`. Check the settled camera, a doorway, a quick reversal, a long move away, the first frames back and a settled return. Also run the scripted opening and toggle the review layer while walking. A timed camera cut can expose a base briefly.

- `groups` counts eligible pieces. `reading` counts outstanding tasks. `resident` counts fine handles held by this system, including prefetched meshes. Graphics drivers may retain allocated memory for reuse.
- `near` and `near_triangles` describe selected fine groups in the current room selection. They exclude fixed geometry, base draws and final GPU occlusion decisions. `shared_images` counts eligible aliases. `failed` counts rejected groups.
- Verify that camera cuts preserve seals, trim, upholstery edges and contact shadows. Try an absent and a damaged file in a copy. The affected pieces should stay complete, log once each and let other detail load.
- Benchmark identical staged textures and camera paths with live comparison disabled. Record process memory, GPU allocations, pass times, frame pacing and the cost of loading a new area separately. For visual review, use original off first and the remaster on from the same viewpoint.
- Repeat a moving [walk](SHIP.md#checked-walking-runs) with `KJK_RAYS=on` on supported hardware. Check `traced` in the report. After warm-up, walking through detail thresholds in a static room should show zero `room_rebuilds`. Test changes to the actual scene separately. A new room set can legitimately need a new build.

Use `--span 11` to split dense groups on long runs even below the triangle target. Small pieces can exceed the spatial target. Compare near triangles, base cost and draw count together before adopting it.

See the [whole-ship performance review](PERFORMANCE.md) for paced walks, ray tracing and startup checks, and [multi-room measurements](SHIP.md#local-validation) for earlier builds.

## Endar Spire validation

The test pack combines the crew quarters and four repeated fittings in the next room. The second room is a placement and texture-sharing test. Only the cabin carries fine meshes. Six duplicate images qualified for reuse.

The cabin changes from 1,219,224 static surface triangles to 572,144 at base detail. The manifest falls from 123 to 66 MiB. The 36 separate files add 54 MiB. The main benefit is the amount of mesh data that can stay off the GPU at distance. A fixed pack remains useful for small rooms.

The room-art preview requests wgpu's memory-saving allocation mode and limits shared mesh buffers to 16 MiB to reduce growth and copying as groups arrive. These settings apply to the render device and allocator across the preview, including fixed rooms. The first streaming experiment with default allocation used 1,391 MiB on the walk below.

In a separate 1080p module-camera run, start in the hall at `30.96 22.0 .12 90 4 61`, cut to the cabin at `15.33 23.8 .27 -95 4`, return to the hall and repeat the cabin shot. Hold for 220, 240, 360 and 180 frames respectively.

| Stop | Loaded fine groups | Selected fine groups | Mesh assets | Sampled GPU MiB |
| --- | ---: | ---: | ---: | ---: |
| Hall at entry | 0 | 0 | 818 | 785 |
| Cabin | 35 | 32 | 853 | 915 |
| Hall after departure | 0 | 0 | 818 | 851 |
| Cabin on return | 35 | 32 | 853 | 915 |

The driver kept some capacity after departure. Process RSS also stayed above its starting value. Unloading meshes does not guarantee an equivalent drop in either measure. With one missing and one corrupt file in a separate copy, the viewer retained both base groups and selected the other 30 near groups at the same camera. The packer also rejected a corrupt input before publishing.

### Playable walk

Use the [gameplay review](REVIEW.md) fixture with the area entry bypassed only for the walk. Use `--at 15.5,21.1,-1.27,180`, `--moves '3s;1.6s w walk;1.6s s walk;1.6s a walk;1.6s d walk;1.3s w walk;1.4s s walk;4s'` and `--cmds 'wait 155f; dump warm; wait 600f; dump measure; screenshot end; quit'`. Compare the same two-room pack with only the cabin manifest changed. Both use the final allocation settings, with live switching disabled.

Release Vulkan, RTX 4070 Ti SUPER, 1920 × 1080, Enhanced lighting, TAA, PBR and full SSR. Median of three successful launches per mode, 602 frames per measurement at a paced 60 fps. GPU memory uses the median of the final seven per-process framebuffer samples from NVIDIA pmon in each run. Opaque time is the mean GPU pass time per run.

| Geometry | Process RSS MiB | GPU MiB | Opaque ms | Opaque draws | Frame p95 ms | Frame p99 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed optimized | 2,184 | 993 | 2.07 | 71.5 | 17.26 | 17.75 |
| Streamed | 2,122 | 1,057 | 2.30 | 82.9 | 17.28 | 17.76 |

Each mode recorded one hitch across its three runs. The longest frames were 95.8 ms fixed and 66.1 ms streamed. One earlier fixed control with the default allocator exited with signal 11 after writing its results. It is excluded. The six final runs exited normally.

Close up, the base and prefetched geometry coexist. The extra draw and memory cost makes this a per-room choice. Process memory varied between launches, including 2,048–2,396 MiB for streaming. Profile several dense adjacent rooms and a lower-tier GPU before choosing defaults or hardware requirements.
