"""Build selected Endar Spire rooms from a local survey and shared Blender libraries."""

import argparse
import subprocess
import sys
from pathlib import Path

import approach
import bridge
import junction
import passage
import upper_deck
import watch

TOOLS = Path(__file__).resolve().parent
RECIPES = {
    '02a': passage.author,
    '03a': junction.author,
    '04a': watch.author,
    '07a': bridge.author,
    **approach.RECIPES,
    **upper_deck.RECIPES,
}
LIBRARIES = {
    'passage': {'02a', '03a', '10', '05a', '09', '06b', '06a', '08b', '08c'},
    'junction': {'03a', '05a', '06a', '08a'},
    'watch': {'04a', '08a'},
    'bridge': {'07a'},
}


def run(name, *args):
    subprocess.run([sys.executable, '-B', TOOLS / (name + '.py'), *args], check=True)


def build(args):
    selection = args.room or list(RECIPES)
    if len(set(selection)) != len(selection):
        raise ValueError('Choose each room once')
    if not args.check_only and (not args.baker or not args.reducer):
        raise ValueError('Provide --baker and --reducer or use --check-only')
    if args.library and not args.library.is_dir():
        raise ValueError('Use a library containing the exported .npz files')
    root = args.out.resolve()
    root.mkdir(parents=True, exist_ok=False)
    assembly = root / 'library'
    assembly.mkdir()
    # Validate the surveyed model and every cut before starting Blender.
    jobs = {}
    for key in selection:
        jobs[key] = assembly / (key + '.toml')
        RECIPES[key](args.survey, jobs[key])
    if args.library:
        for source in args.library.glob('*.npz'):
            (assembly / source.name).symlink_to(source.resolve())
    else:
        for name, rooms in LIBRARIES.items():
            if rooms.intersection(selection):
                subprocess.run(
                    [
                        args.blender,
                        '-t',
                        '4',
                        '-b',
                        '--factory-startup',
                        '--python-exit-code',
                        '1',
                        '-P',
                        TOOLS / ('blender_' + name + '.py'),
                        '--',
                        assembly,
                    ],
                    check=True,
                )
    for job in jobs.values():
        run('rooms', 'check', job)
    if args.check_only:
        return

    ready = list(args.include)
    for key, job in jobs.items():
        dest = root / key
        run('rooms', 'build', job, '--baker', args.baker, '--out', dest / 'baked')
        run('optimize', dest / 'baked', '--reducer', args.reducer, '--out', dest / 'optimized')
        extra = ['--span', '11'] if key in ('03a', '06a', '07a') else []
        run('stream', dest / 'optimized', '--reducer', args.reducer, *extra, '--out', dest / 'streamed')
        ready.append(dest / 'streamed')
    run('rooms', 'pack', *ready, '--compact', '--out', root / 'preview')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('--out', type=Path, required=True, help='Fresh working directory')
    parser.add_argument('--room', action='append', choices=RECIPES, help='Repeat to select a subset')
    parser.add_argument('--check-only', action='store_true', help='Stop after verifying all jobs')
    parser.add_argument('--library', type=Path, help='Reuse existing Blender exports')
    parser.add_argument('--blender', default='blender')
    parser.add_argument('--baker', type=Path)
    parser.add_argument('--reducer', type=Path)
    parser.add_argument(
        '--include',
        action='append',
        type=Path,
        default=[],
        help='Add a previously built room, e.g. the streamed cabin',
    )
    args = parser.parse_args()
    try:
        build(args)
    except (KeyError, ValueError, OSError, subprocess.CalledProcessError) as err:
        parser.error(str(err))


if __name__ == '__main__':
    main()
