# Optimizing a KJK environment

Preserve editable Blender sources and the full room bake. Make a separate runtime build for gameplay review. This works both for `berth.py` and the static `rooms.py build` output. It never needs to write to the installation.

## Reproduce the optimized pack

Use Python 3.11+, NumPy and Pillow with DXT1/5 DDS writing (tested with Pillow 13). Build the optional offline geometry helper with C++17 and meshoptimizer 0.22. No extra runtime library is required. With the meshoptimizer source directory in `src` and a freshly baked room in `target/berth/art`, run from the repository root.

```sh
d=target/berth
c++ -O3 -std=c++17 -I "$src" tools/remaster/reduce.cpp \
  "$src"/simplifier.cpp "$src"/vcacheoptimizer.cpp "$src"/allocator.cpp -o "$d/reduce"
python3 -B tools/remaster/optimize.py "$d/art" --out "$d/optimized" --reducer "$d/reduce"
python3 -B tools/remaster/rooms.py pack "$d/optimized" --out "$d/preview"
```

The helper can also link against an installed meshoptimizer library with `-lmeshoptimizer`. Omit `--reducer` for compression alone. Use fresh destinations. Stage only `preview/override` in the disposable game view and set `KJK_ROOM_ART` to the absolute path of `preview/rooms`. Keep the whole generated set together, including the normal-map TXIs. A stale TPC takes priority over a TGA with the same name. For the full art reference, switch to a separate clean view with the original bake.

## What changes

- Recognize complete material sets by the normal and roughness companions. Preserve source width and height. Build the full mip chain in bottom-up order with the same integer box filter used for TGA uploads. Compress three-channel color to BC1 and four-channel data to BC3. Keep standalone lighting, cubemaps, grids, control displays and small maps unchanged.
- Normal maps need independent axes. Store tangent X in BC3 alpha and Y in green. Only a BC3 normal companion marked `normal_dxt5 1` in its own TXI opts into reconstructing positive Z. Regular normal maps retain their channel layout. Avoid treating the NM format as an ordinary RGB TPC in other tools.
- Reduce large lightmapped static surfaces after baking, preserving original vertices, normals, texture UVs and light UVs on surviving points. Lock open borders, weight all attributes, retain at least roughly a third of the index count as the target, then reorder triangles for the vertex cache. The default `--error-mm 1.5` is a simplifier error target, not a measured maximum deviation. A lower value preserves more detail. The helper leaves animated fittings, glass, motes and luminous geometry alone. All original cut checks, anchors and gameplay surfaces remain unchanged.
- CPU-side texture caching no longer makes a second copy just to return the newly decoded texture. The viewer drops the raw JSON buffer before it validates texture bindings. The optimized pack still contains authoring JSON, so this remains a development format.

## Review before adopting

Measure the original first, then the existing full remaster and the optimized pack. Match render options and camera. Compare CPU process memory and per-process GPU memory separately. Do not add them together. Keep capture work outside the timed interval. Record shader and fitted-light warm-up separately from play. Take at least two independent launches after a pack change. Review the animated opening, surfaces at grazing angles, trim seams, the long haze view, the desk, upholstery, bright controls and a live toggle. Watch for color banding, flashing highlights and light leaking along a reduced edge. If a change is visible, isolate texture compression by rerunning without the geometry helper.

Use [the production checklist](PRODUCTION.md) for route checks. A budget target applies to the visible set plus neighbouring rooms and transition overhead. Never multiply one room's memory by a campaign room count to predict the final requirement.

## Crew quarters results

The test used the same third-person walk as the [gameplay review](REVIEW.md), with the area entry bypassed only for the walk. Release Vulkan at 1920 × 1080, RTX 4070 Ti SUPER, Enhanced lighting, PBR, TAA and full SSR. Medians of three successful process launches per configuration, each with a warm-up followed by a 602-frame measurement. The GPU column is the per-process framebuffer allocation from NVIDIA pmon, using the median of the final seven samples per run. Process memory is Linux RSS from KJK. The opaque column uses the mean GPU pass time per run. These are steady-state measurements without live switching.

| Mode | Process MiB | GPU MiB | Opaque ms | Early prepass ms | Frame p95 ms | Frame p99 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original off | 1,658 | 813 | 1.24 | 0.09 | 17.33 | 17.60 |
| Previous remaster | 3,565 | 1,649 | 2.78 | 0.46 | 17.33 | 17.89 |
| Optimized remaster | 2,308 | 1,137 | 2.32 | 0.35 | 17.44 | 17.98 |

- Static section geometry fell from 1,819,757 to 1,135,303 vertices and 2,180,510 to 1,219,224 triangles. Counts exclude attached furniture and the original game's meshes. The bake still uses the full detail.
- The 132 compressed maps retained their dimensions. Room texture resources fell from 392.8 to 137.4 MiB. The complete generated folder fell from 589.2 to 259.9 MiB.
- The local air grid now uses eight fixed midpoints per ray, down from 16. Extinction still uses physical distance. A 90-frame long view at 1280 × 720 gave mean absolute RGB difference 0.84/255 on a six-pixel sampling grid, including the moving lights. No obvious new banding appeared. Recheck long hallways and more concentrated fog separately.
- Opaque GPU timing varied between 2.57 and 2.87 ms for the previous remaster and 2.16 and 2.70 ms for the optimized one. Draw counts stayed near 71.5. A lower memory cost is the clearest result. Frame pacing stayed close to 60 fps. No uncapped speedup or hardware minimum follows from this test.
- An extra original-mode run exited with 139 after saving its final capture. It was excluded and repeated. The cause remains unresolved. The timed viewer toggle and scripted opening were checked separately. The Endar Spire route met all 55 goals and still reports one missing script.
- A cold fitted-light rebuild still takes seconds. Measure that separately from warm play. The numbers above use fixed geometry. See [streaming](STREAMING.md) for the optional distance-based pass and its separate memory cost.
