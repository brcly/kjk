"""Exercise rapid art switches on a stationary save and compare simulation ticks."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

SAMPLES = 41


def sequence():
    # Stop the timeline explicitly. Otherwise the next cue fires during the dumps.
    commands = ['wait world', 'wait 175f', 'dump prior']
    for side, seconds in [('off', 1.45), ('on', 1.8)]:
        film = 'show' if side == 'on' else 'hide'
        commands.extend((f'film {seconds}s {film} 30fps', 'path off'))
        commands.extend(f'wait 5f;dump {side}{i}' for i in range(SAMPLES))
        commands.append(f'screenshot {side}')
    return ';'.join(commands + ['quit'])


def launch(args, switched):
    label = 'switched' if switched else 'control'
    env = os.environ.copy()
    env.pop('KJK_ROOM_SURVEY', None)
    env.pop('KJK_ROOM_ART_CUES', None)
    env.update(KJK_ROOM_ART=str(args.bundle.resolve()), KJK_ROOM_ART_LIVE='1',
               KJK_AA='taa', KJK_SSR='full', KJK_PBR='1')
    if switched:
        env['KJK_ROOM_ART_CUES'] = '0,0.2,0.4,0.6,0.8,1.0,1.2,1.6'
    log = args.out / f'{label}.log'
    with log.open('w') as output:
        subprocess.run(
            [str(args.binary.resolve()), '--load', args.save, '--no-splash', '--lighting',
             'enhanced', '--headless', '--size', '960x540', '--cmds', sequence()],
            env=env, stdout=output, stderr=subprocess.STDOUT, check=True,
        )
    match = re.search(r'^run folder: (.+)$', log.read_text(), re.MULTILINE)
    if not match:
        raise ValueError(f'No run folder in {log}')
    run = Path(match[1].strip())
    print(label, run, flush=True)
    return run


def inspect(run, switched):
    def read(name):
        return json.loads((run / f'{name}.json').read_text())['facts']

    initial = read('prior')
    module = initial['sim']['module']
    camera = initial['play']['camera_units']
    feet = initial['play']['soles_m']
    window = 'window_light' in initial
    hashes = {}
    draws = {}
    for side in ('off', 'on'):
        enabled = not switched or side == 'on'
        for i in range(SAMPLES):
            name = f'{side}{i}'
            f = read(name)
            layers = f['room_switch']
            play = f['play']
            counts = (layers['original'], layers['remastered'])
            active, hidden = counts[::-1] if enabled else counts
            if (layers['enabled'] != enabled or not active or hidden
                    or counts != draws.setdefault(side, counts)):
                raise ValueError(f'{run}/{name}: unexpected layers {layers}')
            if ('window_light' in f) != (window and enabled):
                raise ValueError(f'{run}/{name}: stale or missing window light')
            if f.get('dialogue', {}).get('dialog') or f['fade']['alpha'] > 0.01:
                raise ValueError(f'{run}/{name}: expected idle gameplay')
            if f.get('room_art_warnings') or f['room_detail']['failed'] or f['pipelines']['failed']:
                raise ValueError(f'{run}/{name}: failed room or pipeline')
            if (play['camera_units'] != camera or play['soles_m'] != feet
                    or f['sim']['module'] != module):
                raise ValueError(f'{run}/{name}: camera, player or area moved')
            hashes[f['sim']['tick']] = f['sim']['hash']
    return hashes, draws


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('binary', 'bundle', 'out'):
        p.add_argument(f'--{arg}', type=Path, required=True)
    p.add_argument('--save', required=True, help='An idle gameplay save in the test profile')
    args = p.parse_args()
    args.out.mkdir(parents=True)
    switched, draws = inspect(launch(args, True), True)
    control, _ = inspect(launch(args, False), False)
    common = switched.keys() & control.keys()
    if not common:
        p.error('No common simulation ticks. Repeat the pair.')
    if differing := sorted(t for t in common if switched[t] != control[t]):
        p.error(f'Simulation mismatch at ticks {differing}')
    result = dict(draws_original_remastered=draws, matched_ticks=sorted(common))
    (args.out / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(f'{len(common)} matching ticks, {draws}')


if __name__ == '__main__':
    main()
