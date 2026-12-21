"""Build selected Endar Spire rooms from a local survey and shared Blender libraries."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import approach
import bridge
import escape
import junction
import passage
import upper_deck
import watch

TOOLS = Path(__file__).resolve().parent
COMMAND = {
    '02a': passage.author,
    '03a': junction.author,
    '04a': watch.author,
    '07a': bridge.author,
    **approach.RECIPES,
    **upper_deck.RECIPES,
}
RECIPES = {'end_m01aa': COMMAND, 'end_m01ab': escape.RECIPES}
LIBRARIES = {
    'passage': {'02a', '03a', '04a', '10', '05a', '09', '06b', '06a', '07a', '08a',
                '08b', '08c', '09a', '10a', '11a', '12a'},
    'passage_liner': {'06a', '02a', '03a', '10', '05a', '09', '06b', '08b', '08c', '09a'},
    'junction_hull': {'03a'},
    'doorway': {'02a', '03a', '04a', '05a', '09', '06a', '08a', '08b', '08c', '09a', '10a', '11a'},
    'junction': {'03a', '05a', '06a', '06b', '08a', '09', '10'},
    'watch': {'04a', '05a', '08a', '10a', '11a'},
    'crossing': {'06a', '05a', '09', '10', '06b', '08b', '08c', '09a'},
    'command': {'06a'},
    'aft': {'08b'},
    'escape': {'10a', '11a', '12a'},
    'bridge': {'07a'},
    'relay': {'08a'},
}


def run(name, *args):
    subprocess.run([sys.executable, '-B', TOOLS / (name + '.py'), *args], check=True)


def blender(executable, name, out, *groups, scene=None):
    source = ['--factory-startup'] if scene is None else [scene]
    subprocess.run(
        [
            executable,
            '-b',
            *source,
            '-t',
            '4',
            '--python-exit-code',
            '1',
            '-P',
            TOOLS / ('blender_' + name + '.py'),
            '--',
            out,
            *groups,
        ],
        check=True,
    )


def cook(dest, reducer, *, split=False):
    run('optimize', dest / 'baked', '--reducer', reducer, '--out', dest / 'optimized')
    extra = ['--span', '11'] if split else []
    run('stream', dest / 'optimized', '--reducer', reducer, *extra, '--out', dest / 'streamed')
    return dest / 'streamed'


def cabin(dest, args):
    """Build the full reference cabin from its editable Blender sources."""
    dest.mkdir()
    for script, directory, exports in [
        ('bunk', '', {'bedding': ''}),
        ('headwall', '', {'forward': 'Headwall'}),
        ('stations', '', {'stations': 'Stations'}),
        ('seats', 'seating', {'Banquettes': 'Banquettes', 'Swivel': 'Swivel'}),
        ('lining', '', {'Lining': 'Lining'}),
        ('structure', 'structure', {'Deck': 'Deck', 'Arches': 'Arches'}),
        ('openings', 'openings', {'Collar': 'Collar', 'Windows': 'Windows'}),
        (
            'props',
            'moving',
            {k: k for k in 'object01 object02 object03 object04 mesh01 mesh02 box18 mesh03'.split()},
        ),
        ('story', 'story', {k: k for k in ('Cards', 'Watch')}),
    ]:
        folder = dest / directory
        folder.mkdir(exist_ok=True)
        scene = folder / (script + '.blend')
        blender(args.blender, script, scene)
        for stem, group in exports.items():
            blender(
                args.blender,
                'export',
                folder / (stem + '.npz'),
                *([group] if group else []),
                scene=scene,
            )
        if script == 'stations':
            blender(args.blender, 'worktop', folder / 'worktop.npz', scene=scene)
        elif script == 'seats':
            blender(args.blender, 'leather', folder / 'hide.npz', scene=scene)
    run(
        'berth',
        dest / 'baked',
        args.baker,
        '--polish',
        '--bedding',
        dest / 'bedding.npz',
        '--headwall',
        dest / 'forward.npz',
        '--stations',
        dest / 'stations.npz',
        '--worktop',
        dest / 'worktop.npz',
        '--seating',
        dest / 'seating',
        '--lining',
        dest / 'Lining.npz',
        '--structure',
        dest / 'structure',
        '--openings',
        dest / 'openings',
        '--moving',
        dest / 'moving',
        '--story',
        dest / 'story',
    )
    return cook(dest, args.reducer)


def build(args):
    recipes = {}
    for survey in args.survey:
        module = json.loads(survey.read_bytes())['facts']['room_survey']['module']
        if module not in RECIPES:
            raise ValueError(f'No ship recipes for {module}')
        for key, author in RECIPES[module].items():
            if key in recipes:
                raise ValueError(f'Duplicate survey or ambiguous room {key}')
            recipes[key] = (author, survey)
    selection = args.room or list(recipes)
    if set(selection) - recipes.keys():
        raise ValueError(f'Choose rooms from {", ".join(recipes)}')
    if args.cabin and (args.check_only or '02a' not in recipes):
        raise ValueError('Use --cabin on a full bake with a command-module survey')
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
        author, survey = recipes[key]
        author(survey, jobs[key])
    if args.library:
        for source in args.library.glob('*.npz'):
            (assembly / source.name).symlink_to(source.resolve())
    else:
        for name, rooms in LIBRARIES.items():
            if rooms.intersection(selection):
                blender(args.blender, name, assembly)
    for job in jobs.values():
        run('rooms', 'check', job)
    if args.check_only:
        return

    ready = list(args.include)
    if args.cabin:
        ready.append(cabin(root / '01a', args))
    for key, job in jobs.items():
        dest = root / key
        run('rooms', 'build', job, '--baker', args.baker, '--out', dest / 'baked')
        # The pressed junction liners now fit the normal group budget.
        ready.append(cook(dest, args.reducer, split=key in ('06a', '07a', '09a')))
    mode = '--bundle' if args.bundle else '--compact'
    options = ['--lz4'] if args.lz4 else []
    run('rooms', 'pack', *ready, mode, *options, '--out', root / 'preview')
    if args.bundle:
        run('orbit', root / 'preview')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', nargs='+', type=Path, help='One survey per module')
    parser.add_argument(
        '--bundle', action='store_true', help='Pack textures separately from the install'
    )
    parser.add_argument(
        '--cabin', action='store_true', help='Also build the reference cabin from scratch'
    )
    parser.add_argument('--lz4', action='store_true', help='Losslessly compress geometry in the preview')
    parser.add_argument('--out', type=Path, required=True, help='Fresh working directory')
    parser.add_argument(
        '--room', action='append', help='Repeat to select a subset in the surveyed module'
    )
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
