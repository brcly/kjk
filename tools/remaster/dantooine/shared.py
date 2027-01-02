"""Writes the files of the other areas from those of the grassland, so that the whole planet has one sky, one clock and one kind of grass.

    shared.py <mod folder>

The original paints the same evening over all outdoor areas, with the sun at 270 degrees. The Enclave has another north, so its sky is turned by 137.5 degrees.
The rooms of the Sandral estate are turned by 180 degrees. Its front door is in the north wall on the grounds and in the south wall inside.
"""
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AREAS = {'danm13': (137.5, 'm13aa_99z', 'the Enclave'), 'danm14ab': (0, 'm14ab_02e', 'the Matale grounds'),
         'danm14ac': (0, 'm14ac_10g', 'the Grove'), 'danm14ad': (0, 'm14ad_05g', 'the Sandral grounds'), 'danm16': (180, 'm16aa_set', 'the Sandral estate')}
ONLY = {'danm13': ('flora', 'ground'), 'danm16': ()}                  # These take only the sky, and the lawns of the courtyard take the grass.

FLOOR = {'danm14ab': 5.0, 'danm14ac': 59.5, 'danm14ad': 54.5}          # The height of the river or of the lowest ground.


def turned(text, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))

    def one(found):
        x, y, z = (float(part) for part in found[2].split(','))
        return f'{found[1]}[{x * c - y * s:.4f}, {x * s + y * c:.4f}, {z}]'
    return re.sub(r'(?m)^((?:toward|lit_from|pole) = )\[([^\]]+)\]', one, text)


def note(name, kind):
    return f'# {name}. The script shared.py wrote this file from the {kind} file of the grassland. Change that one instead.\n'


if __name__ == '__main__':
    mod = Path(sys.argv[1])
    source = (mod / 'sky/danm14aa.toml').read_text()
    body = source[source.index('draw = '):]
    for area, (degrees, room, name) in AREAS.items():
        text, count = re.subn(r'(?m)^replaces = .*$', f'replaces = ["{room}"]', turned(body, degrees) if degrees else body)
        assert count == 1
        mood = HERE / f'moods/{area}.toml'                            # Only the Grove has one.
        (mod / f'sky/{area}.toml').write_text(note(f'The sky over {name}', 'sky') + text + (mood.read_text() if mood.exists() else ''))
        for kind in ONLY.get(area, ('flora', 'ground', 'shading', 'distance', 'looks', 'hanging')):
            file = f'flora/{{}}.hanging.toml' if kind == 'hanging' else f'{kind}/{{}}.toml'
            text = (mod / file.format('danm14aa')).read_text()
            if kind == 'hanging':                                     # The ivy grows only on the Enclave.
                text = text[:text.index('# The ivy')]
                moss = HERE / f'moods/{area}.hanging.toml'
                text += moss.read_text() if moss.exists() else ''
            if kind == 'flora' and area in ONLY:                      # The Jedi cut their lawns, so less long grass stands there.
                text = text.replace('density = { normal = 3.6, dense = 4.8, very_dense = 6.0 }', 'density = { normal = 1.3, dense = 1.7, very_dense = 2.1 }')
                # The shadow map of the grass knows no walls. The lawns lie higher than the halls, so it would darken every hall.
                text = text.replace('shadows = true', 'shadows = false')
                # No grass grows round the two trees of the Council.
                text = re.sub(r'when = "([^"]*)"', r'when = "open_air * (\1)"', text).replace('vars = [\n', 'vars = [\n  "open_air = step(22, distance_xy(110, 28))",\n', 1)
            if kind == 'looks':                                       # The mist lies on the lowest ground of the players.
                text = re.sub(r'(?m)^height_floor = .*$', f'height_floor = {FLOOR[area]}', text)
                if mood.exists():                                     # Dead leaves blow through the air there.
                    text = text.replace('[small_life]\n', '[small_life]\nleaves = 2.60\nleaf_colour = [0.34, 0.20, 0.15]\n')
            (mod / file.format(area)).write_text(note(f'The {kind} plants of {name}' if kind == 'hanging' else f'The {kind} of {name}', kind) + text)
