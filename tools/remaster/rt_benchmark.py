"""Measure warm, stationary remaster views with and without hardware ray queries."""

import argparse
import json
import os
import re
import subprocess
import tomllib
from pathlib import Path

from preview import settings
from review import cameras


def measure(binary, bundle, out, module, views, rays, ssr):
    out.mkdir()
    env = os.environ.copy()
    for key in ('KJK_ROOM_ART_LIVE', 'KJK_ROOM_ART_CUES', 'KJK_ROOM_SURVEY'):
        env.pop(key, None)
    env.update(settings(ssr if rays == 'on' else 'off'))
    env.update(
        KJK_ROOM_ART=str(bundle.resolve()),
        KJK_UNCAPPED='1', KJK_LOW_LATENCY='on', KJK_LATENCY_QUEUE='3',
        KJK_GPU_TIMES='1',
    )
    # Dumps reset the frame counters. Keep screenshots and streaming out of each sample.
    # The capture command waits for shader compilation and room streaming.
    # The following warm dump discards capture and camera-cut costs.
    cmds = 'anim 0;wait 320f;'
    for name, pose in views.items():
        cmds += (f'camera {pose};wait 120f;screenshot settle{name};'
                 f'wait 1500ms;dump warm{name};wait 3000ms;dump {name};')
    log = out / 'run.log'
    with log.open('w') as output:
        subprocess.run(
            [str(binary.resolve()), 'module', 'k1', module, '--lighting', 'enhanced',
             '--headless', '--size', '1920x1080', '--cmds', cmds + 'wait 50f;quit'],
            stdout=output, stderr=subprocess.STDOUT, env=env, check=True,
        )
    match = re.search(r'^run folder: (.+)$', log.read_text(), re.MULTILINE)
    if not match:
        raise RuntimeError(f'No run folder in {log}')
    run = Path(match[1].strip())
    rows = []
    for name in views:
        start, end = [json.loads((run / f'{prefix}{name}.json').read_text()) for prefix in ('warm', '')]
        for sample in (start, end):
            facts = sample['facts']
            detail = facts['room_detail']
            rt = facts['ray_structures']
            if (facts['scene']['name'] != module or not detail['near'] or detail['failed']
                    or detail['reading'] or facts.get('room_art_warnings')
                    or facts['pipelines']['failed'] or facts['pipelines']['waiting']
                    or rt['traced'] != (rays == 'on') or (rt['traced'] and not rt['room_traced_triangles'])):
                raise RuntimeError(f'Check art, shaders and ray support in {run}/{name}.json')
        if (start['facts']['room_detail']['near_triangles'] != end['facts']['room_detail']['near_triangles']
                or start['facts']['ray_structures']['room_builds'] != end['facts']['ray_structures']['room_builds']):
            raise RuntimeError(f'Geometry changed during {name} in {run}')
        vitals = end['facts']['vitals']
        gpu = vitals['gpu']['ms']
        elapsed = end['elapsed_ms'] - start['elapsed_ms']
        if elapsed < 3000 or 'ssr' not in gpu or 'volumetrics' not in gpu or any(
                (stage in gpu) != (rays == 'on') for stage in ('rt_gi', 'rt_direct')):
            raise RuntimeError(f'Incomplete timing data for {name} in {run}')
        rows.append(dict(
            view=name, adapter=end['facts']['render_adapter'], source=str(run / f'{name}.json'),
            fps=round(1000 * (end['frame'] - start['frame']) / elapsed, 1),
            frame_p95_ms=round(vitals['frame_ms']['p95'], 3),
            ssr_p50_ms=round(gpu['ssr']['p50'], 3),
            direct_p50_ms=round(gpu['rt_direct']['p50'], 3) if rays == 'on' else None,
            gi_p50_ms=round(gpu['rt_gi']['p50'], 3) if rays == 'on' else None,
            volumetrics_p50_ms=round(gpu['volumetrics']['p50'], 3),
        ))
    (out / 'timings.json').write_text(json.dumps(rows, indent=2) + '\n')
    for row in rows:
        print(out.name, row['view'], row['fps'], row['frame_p95_ms'], row['ssr_p50_ms'],
              row['direct_p50_ms'], row['gi_p50_ms'], row['volumetrics_p50_ms'], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('binary', 'bundle', 'out'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, help='Previous release executable for the same full RT run')
    args = parser.parse_args()
    plan = tomllib.loads((Path(__file__).parent / 'reviews' / 'rt-reflections.toml').read_text())
    ((module, shots),) = cameras(plan).items()
    views = {name: shots[name] for name in ('quarters', 'cross', 'bridge')}
    args.out.mkdir(parents=True)
    print('profile view fps frame_p95_ms ssr_p50_ms direct_p50_ms gi_p50_ms volumetrics_p50_ms', flush=True)
    if args.baseline:
        measure(args.baseline, args.bundle, args.out / 'baseline', module, views, 'on', 'full')
    for profile, rays, ssr in [('full', 'on', 'full'), ('half', 'on', 'half'), ('raster', 'off', 'full')]:
        measure(args.binary, args.bundle, args.out / profile, module, views, rays, ssr)


if __name__ == '__main__':
    main()
