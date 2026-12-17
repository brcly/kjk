"""Check matched third-person walk captures before reporting their cost."""
import argparse
import json
import math
import struct
from pathlib import Path


def sample(run, on):
    def read(name):
        path = run / f'{name}.json'
        dump = json.loads(path.read_text())
        facts = dump['facts']
        detail = facts.get('room_detail', {})
        if facts.get('dialogue', {}).get('dialog') or facts['fade']['alpha'] > 0.01:
            raise ValueError(f'{path}: dialogue or fade')
        if facts.get('room_art_warnings') or detail.get('failed') or facts['pipelines']['failed']:
            raise ValueError(f'{path}: failed asset or pipeline')
        if bool(detail.get('groups')) != on or (on and not detail.get('near')):
            raise ValueError(f'{path}: unexpected room detail')
        return dump

    # dump resets the frame counters. Keep the timed interval uninterrupted.
    start, stop, finish = (read(name) for name in ('warm', 'measure', 'finish'))
    measure = stop['facts']
    snapshots = (start['facts'], measure, finish['facts'])
    module = measure['scene']['name']
    if any(f['scene']['name'] != module for f in snapshots):
        raise ValueError(f'{run}: scene changed')
    if any('room_switch' in f and f['room_switch']['enabled'] != on for f in snapshots):
        raise ValueError(f'{run}: wrong visible room layer')
    rays = [f.get('ray_structures', {}) for f in snapshots]
    traced = rays[1].get('traced', False)
    if any(r.get('traced', False) != traced or (traced and r.get('room_unfit')) for r in rays):
        raise ValueError(f'{run}: unstable or incomplete room tracing')
    if traced and any(r.get('dropped') or not r.get('room_builds') for r in rays):
        raise ValueError(f'{run}: missing ray instances or no room build')
    points = [f['play']['soles_m'] for f in snapshots]
    if not all(len(p) == 3 and all(map(math.isfinite, p)) for p in points):
        raise ValueError(f'{run}: invalid position')
    displacement = math.dist(points[0], points[1])
    if displacement < 0.3 or not any('WALK' in f['play']['legs'] for f in snapshots):
        raise ValueError(f'{run}: no clear walking movement during measurement')
    vitals = measure['vitals']
    if vitals['frames'] < 600:
        raise ValueError(f'{run}: fewer than 600 measured frames')
    frame = vitals['frame_ms']
    adapter = measure['render_adapter']
    with (run / 'end.png').open('rb') as png:
        header = png.read(24)
    if len(header) != 24 or not header.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError(f'{run}: expected a final gameplay screenshot')
    size = struct.unpack('>II', header[16:])
    device = (module, size, adapter['name'], adapter['backend'], adapter['driver'])
    result = {
        'frames': vitals['frames'],
        'displacement_m': round(displacement, 2),
        'process_mib': round(vitals['footprint_mb']),
        'mean_ms': round(frame['mean'], 3),
        'p95_ms': round(frame['p95'], 2),
        'p99_ms': round(frame['p99'], 2),
        'max_ms': round(frame['max'], 2),
        'hitches': frame['hitches'],
        'traced': traced,
        'live': 'room_switch' in measure,
    }
    # Vitals retains a bounded history. A fast uncapped walk can outgrow
    # it. Count the whole interval for throughput and label partial tails.
    if all('frame' in d and 'elapsed_ms' in d for d in (start, stop)):
        count = stop['frame'] - start['frame']
        elapsed = stop['elapsed_ms'] - start['elapsed_ms']
        if count <= 0 or elapsed <= 0:
            raise ValueError(f'{run}: invalid measurement interval')
        result['interval_frames'] = count
        result['interval_fps'] = round(1000 * count / elapsed, 2)
        result['partial_history'] = count > vitals['frames']
    if vitals.get('main_ms'):
        result['main_ms'] = round(vitals['main_ms']['mean'], 3)
    if vitals.get('opaque_draws'):
        result['opaque_draws'] = round(vitals['opaque_draws']['mean'], 1)
    opaque = ((vitals.get('gpu') or {}).get('ms') or {}).get('main_opaque_pass_3d')
    if opaque:
        result['opaque_gpu_ms'] = round(opaque['mean'], 3)
    if traced:
        # Unlike vitals, the room build counter survives a dump.
        result['room_rebuilds'] = rays[1]['room_builds'] - rays[0]['room_builds']
        if 'room_traced_triangles' in rays[1]:
            result['room_traced_triangles'] = rays[1]['room_traced_triangles']
            result['room_resident_triangles'] = rays[1]['room_triangles']
    return device, result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--off', type=Path, nargs='+', required=True)
    p.add_argument('--on', type=Path, nargs='+', required=True)
    args = p.parse_args()
    rows = []
    devices = set()
    try:
        for label, runs in (('off', args.off), ('on', args.on)):
            for run in runs:
                device, values = sample(run, label == 'on')
                devices.add(device)
                rows.append(dict(mode=label, run=run.name, **values))
    except (OSError, ValueError, KeyError, TypeError) as error:
        p.error(str(error))
    if len(devices) != 1:
        p.error('different scenes, resolutions, devices or drivers')
    if len({row['traced'] for row in rows}) != 1:
        p.error('different ray tracing modes')
    print(json.dumps(dict(scene_and_device=devices.pop(), runs=rows), indent=2))


if __name__ == '__main__':
    main()
