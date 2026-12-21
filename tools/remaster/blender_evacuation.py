"""Starboard pressure members, reserve air lockers and deck lighting."""

import sys
from math import pi
from pathlib import Path

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_diffuser import fit_lens
from blender_export import export
from blender_headwall import Section
from blender_passage import DECK, outline, pocket, raceway, tube
from blender_republic import library


def reserve(parent, *, empty=False):
    """Quick-release breathing sets in a double-skinned locker against the hull."""
    pocket(parent, outage=True)
    s = Section(parent, 'Reserve air', (0, -3.932, 0.162))
    b = s.box
    for mat, width, height, r, back, front in (
        ('iron', 3.156, 2.14, 0.36, -0.912, -0.219),
        ('hull', 3.039, 2.073, 0.331, -0.253, 0.024),
        ('ruby', 2.838, 1.876, 0.259, 0.009, 0.056),
        ('seal', 2.664, 1.714, 0.21, 0.041, 0.073),
    ):
        s.profile('Carcass', mat, outline(width, height, r), back, front, 0.019)
    s.rim('Door seal', 'alloy', outline(2.705, 1.73, 0.194),
          outline(2.592, 1.626, 0.167), 0.048, 0.288, 0.012)
    for i in (-2, -1, 0, 1, 2):
        x = i * 0.464
        taken = empty and i in (-1, 0)
        b('Cradle', 'belt', x, 0.099, 0, 0.419, 0.066, 1.419, 0.026)
        for z in (-0.415, 0.271):
            b('Saddle', 'iron', x, 0.189, z, 0.389, 0.192, 0.124, 0.009)
            b('Clip', 'rim', x, 0.279, z, 0.341, 0.045, 0.076)
        b('Indicator', 'lamp' if taken else 'cove', x, 0.142, 0.623, 0.156, 0.035, 0.044)
        if taken:
            continue
        # Rotate the lathe axis so the tank stands on the lower rail.
        f = Section(parent, 'Bottle')
        f.frame = s.frame @ Matrix.Translation((x, 0.333, 0)) @ Matrix.Rotation(pi / 2, 4, 'X')
        for mat, z, height, radius in (
            ('iron', -0.758, 0.211, 0.166), ('bone', -0.589, 0.916, 0.143),
            ('ruby', -0.18, 0.19, 0.147), ('alloy', 0.31, 0.067, 0.151),
            ('belt', 0.369, 0.064, 0.116), ('band', 0.421, 0.095, 0.069),
        ):
            f.knob('Cylinder', mat, 0, z, 0, radius, height, 24)
        b('Valve', 'iron', x, 0.334, 0.534, 0.204, 0.129, 0.068, 0.01)
        for z in (-0.419, 0.223):
            f.knob('Strap', 'belt', 0, z, 0, 0.154, 0.069, 20)
            b('Catch', 'rim', x, 0.488, z + 0.032, 0.094, 0.032, 0.071)
    b('Canopy', 'locker', 0, 0.259, 0.902, 2.462, 0.451, 0.156, 0.021)
    b('Reflector', 'iron', 0, 0.361, 0.821, 2.312, 0.237, 0.057)
    fit_lens(b('Lamp', 'read', 0, 0.378, 0.782, 2.166, 0.163, 0.031), 0, 1)
    for sign in (-1, 1):
        b('Upright', 'oxide', sign * 1.326, 0.226, 0, 0.143, 0.368, 1.35, 0.013)
        for z in (-0.543, 0.543):
            b('Socket', 'iron', sign * 1.32, 0.441, z, 0.149, 0.229, 0.123, 0.019)
        x = sign * 1.32
        b('Grab', 'alloy', x, 0.518, 0, 0.071, 0.069, 1.037, 0.021)
    tube(s, 'Guard rail', 'iron', [(-1.32, 0.535, -0.545), (1.32, 0.535, -0.545)], 0.042, 16)


def markers(parent):
    """Recessed pairs of amber lenses between the locks on the edge plates."""
    s = Section(parent, 'Evacuation route')
    for sign in (-1, 1):
        y = sign * 1.657
        s.box('Inset', 'iron', 0, y, DECK, 0.672, 0.162, 0.016, 0.004)
        for i in (-1, 1):
            fit_lens(s.box('Lens', 'lamp', 0.153 * i, y, DECK + 0.009,
                           0.263, 0.07, 0.009, 0.002), 0, 1)


ASSEMBLIES = [
    ('PassageAir', reserve),
    ('PassageUsed', lambda p: reserve(p, empty=True)),
    ('PassageUnlit', lambda p: pocket(p, outage=True)),
    ('PassageReserveKeel', lambda p: raceway(p, outage=True)),
    ('PassageMarkers', markers),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Evacuation.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Use a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.12)
