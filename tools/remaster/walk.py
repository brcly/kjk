"""Check matched third-person walk captures before reporting their cost."""
import argparse
import json
import math
import struct
from pathlib import Path


def sample(run, on):
    def read(name):
        path = run / f'{name}.json'
        facts = json.loads(path.read_text())['facts']
        detail = facts.get('room_detail', {})
        if facts.get('dialogue', {}).get('dialog') or facts['fade']['alpha'] > 0.01:
            raise ValueError(f'{path}: dialogue or fade')
        if facts.get('room_art_warnings') or detail.get('failed') or facts['pipelines']['failed']:
            raise ValueError(f'{path}: failed asset or pipeline')
        if bool(detail.get('groups')) != on or (on and not detail.get('near')):
            raise ValueError(f'{path}: unexpected room detail')
        return facts

    # dump resets the frame counters. Keep the timed interval uninterrupted.
    warm, measure, finish = (read(name) for name in ('warm', 'measure', 'finish'))
    snapshots = (warm, measure, finish)
    module = measure['scene']['name']
    if any(f['scene']['name'] != module for f in snapshots):
        raise ValueError(f'{run}: scene changed')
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
        'p95_ms': round(frame['p95'], 2),
        'p99_ms': round(frame['p99'], 2),
        'hitches': frame['hitches'],
    }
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
    print(json.dumps(dict(scene_and_device=devices.pop(), runs=rows), indent=2))


if __name__ == '__main__':
    main()
