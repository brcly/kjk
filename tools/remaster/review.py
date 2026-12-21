"""Capture a K1 environment review with one camera list for both render paths."""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import tomllib
from html import escape
from pathlib import Path

from preview import configure


def cameras(plan):
    modules = {}
    for section in plan['section']:
        module = section['module']
        if not re.fullmatch(r'[a-z0-9_]+', module):
            raise ValueError(f'Invalid module {module!r}')
        shots = modules.setdefault(module, {})
        for name, pose in section['shots'].items():
            if not re.fullmatch(r'[a-z0-9_]+', name) or name in shots:
                raise ValueError(f'Invalid or repeated shot {module}/{name}')
            if (
                not isinstance(pose, list)
                or len(pose) != 6
                or any(type(x) not in (int, float) or not math.isfinite(x) for x in pose)
            ):
                raise ValueError(f'Expected six camera numbers for {module}/{name}')
            shots[name] = ' '.join(map(str, pose))
        if not section['shots']:
            raise ValueError(f'No shots for {section["title"]}')
    if not modules:
        raise ValueError('No sections')
    return modules


def capture(binary, dest, module, shots, bundle, settle):
    dest.mkdir(parents=True)
    env = os.environ.copy()
    for key in ('KJK_ROOM_ART', 'KJK_ROOM_ART_LIVE', 'KJK_ROOM_ART_CUES', 'KJK_ROOM_SURVEY'):
        env.pop(key, None)
    configure(env)
    if bundle:
        env['KJK_ROOM_ART'] = str(bundle.resolve())
    # Starting above the first starboard bend can leave three groups
    # streaming at frame 420. Allow for that cold start on the first view.
    warmup = 860 if bundle and module == 'end_m01ab' else 180
    commands = ''.join(
        f'camera {pose};wait {max(warmup, settle) if not i else settle}f;screenshot {name};dump {name};'
        for i, (name, pose) in enumerate(shots.items())
    )
    log = dest / 'capture.log'
    print(f'{dest} · {len(shots)} views', flush=True)
    with log.open('w') as output:
        subprocess.run(
            [
                str(binary.resolve()),
                'module',
                'k1',
                module,
                '--lighting',
                'enhanced',
                '--headless',
                '--size',
                '1600x900',
                '--cmds',
                commands + 'quit',
            ],
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT,
            check=True,
        )
    match = re.search(r'^run folder: (.+)$', log.read_text(), re.MULTILINE)
    if not match:
        raise RuntimeError(f'No run folder in {log}')
    run = Path(match[1].strip())
    for name in shots:
        facts = json.loads((run / f'{name}.json').read_text())['facts']
        detail = facts.get('room_detail', {})
        if (
            facts['scene']['name'] != module
            or facts.get('room_art_warnings')
            or facts.get('pipelines', {}).get('failed')
            or detail.get('failed')
            or detail.get('reading')
            or bool(detail.get('groups')) != bool(bundle)
        ):
            raise RuntimeError(f'Unexpected room art state in {run}/{name}.json, see {log}')
        shutil.copyfile(run / f'{name}.png', dest / f'{name}.png')


def gallery(plan):
    title = escape(plan['title'])
    page = [
        """<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<style>
body{background:#101419;color:#f0f3f6;margin:3vw;font:16px/1.5 system-ui}
nav{display:flex;gap:1.5em;position:sticky;top:0;overflow:auto;white-space:nowrap;
background:#101419ee;padding:.8em 0;border-block:1px solid #344150}
section{scroll-margin-top:5em;margin:3em 0}
a,p{color:#b8cada}a{text-decoration:none}a:hover,a:focus,figure+figure{color:#ffca97}
div{display:grid;grid-template-columns:1fr 1fr;gap:.45em;margin-bottom:1.5em}
figure,h2{margin:0}figcaption{font-size:.8em;letter-spacing:.08em;margin:.5em 0}
img{display:block;width:100%;height:auto;cursor:zoom-in}
@media(max-width:800px){div{grid-template-columns:1fr}}
</style>""",
        f'<title>{title} · KJK</title><h1>{title}</h1>',
        '<p>Matched cameras · Enhanced lighting · TAA · Full SSR · Select a frame to enlarge.</p><nav>',
    ]
    for i, section in enumerate(plan['section']):
        page.append(f'<a href="#s{i}">{escape(section["title"])}</a>')
    page.append('</nav>')
    for i, section in enumerate(plan['section']):
        page.append(
            f'<section id=s{i}><h2>{escape(section["title"])}</h2><p>{escape(section["note"])}</p>'
        )
        for name in section['shots']:
            page.append('<div>')
            for side, label in [('off', 'Original · Remaster off'), ('on', 'Remaster on')]:
                path = f'{section["module"]}/{side}/{name}.png'
                page.append(
                    f'<figure><figcaption>{name} / {label}</figcaption><a href="{path}">'
                    f'<img loading=lazy src="{path}" width=1600 height=900 alt="{name} {label}"></a></figure>'
                )
            page.append('</div>')
        page.append('</section>')
    return '\n'.join(page + ['</html>'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--plan', type=Path, default=Path(__file__).with_name('reviews') / 'endar-spire.toml'
    )
    for name in ('binary', 'bundle', 'out'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    parser.add_argument('--settle', type=int, default=60, help='Frames to settle at each pose')
    args = parser.parse_args()
    if args.settle < 1:
        parser.error('--settle must be positive')
    plan = tomllib.loads(args.plan.read_text())
    modules = cameras(plan)
    index = json.loads((args.bundle / 'pack.json').read_text())
    if missing := modules.keys() - index['modules'].keys():
        parser.error(f'No bundled rooms for {sorted(missing)}')
    args.out.mkdir(parents=True)
    for module, shots in modules.items():
        for side, pack in [('off', None), ('on', args.bundle)]:
            capture(args.binary, args.out / module / side, module, shots, pack, args.settle)
    report = args.out / 'index.html'
    report.write_text(gallery(plan), encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
