"""Starboard pressure members, reserve air lockers and deck lighting."""

import sys
from math import cos, pi, sin
from pathlib import Path

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_diffuser import fit_lens
from blender_export import export
from blender_headwall import Section
from blender_openings import sweep
from blender_passage import DECK, outline, pocket, raceway, tube
from blender_republic import library


def brace(parent):
    """A deep transverse web spans the gap between two banks of liners."""
    s = Section(parent, 'Pressure web')
    s.frame @= Matrix.Rotation(-pi / 2, 4, 'Z')
    b = s.box
    for side in (-1, 1):
        for top in (False, True):
            sign = 1 if top else -1
            pivot = 0.51 if top else -0.14

            def web(label, mat, inner, outer, depth, start=0, end=1, edge=0.009,
                    sign=sign, pivot=pivot, side=side):
                # The outside edge buries into the hull. The inner edge
                # turns through a tighter radius to meet the foot casting.
                rows = []
                for i in range(17):
                    t = (start + i * (end - start) / 16) * pi / 2
                    rows.append([
                        (side * (2.54 + (1.09 + 1.31 * r) * sin(t)), y,
                         pivot + sign * (0.902 + 0.29 * r) * cos(t))
                        for r, y in ((inner, -depth), (outer, -depth),
                                     (outer, depth), (inner, depth))
                    ])
                sweep(s, label, mat, rows, edge, lens=mat == 'guide')

            web('Web', 'iron', 0.02, 1.025, 0.171)
            web('Painted carriage', 'arch', 0.16, 0.928, 0.193, 0.021, 0.998)
            web('Inboard flange', 'ruby', -0.021, 0.161, 0.243)
            web('Wear bead', 'rim', 0.137, 0.16, 0.254, 0.032, 0.997, 0.003)
            web('Lamp socket', 'seal', 0.247, 0.51, 0.212, 0.222, 0.861)
            for lo, hi in ((0.239, 0.528), (0.55, 0.842)):
                web('Arc light', 'guide', 0.305, 0.454, 0.218, lo, hi, 0.005)
        x = side * 4.215
        b('Coupling', 'iron', x, 0, 0.185, 1.228, 0.359, 0.681, 0.034)
        b('Cladding', 'ruby', x, 0, 0.185, 1.134, 0.405, 0.617, 0.022)
        b('Bullnose', 'alloy', side * 3.638, 0, 0.185, 0.134, 0.472, 0.759, 0.023)
        b('Switch well', 'seal', side * 4.08, 0, 0.182, 0.503, 0.43, 0.437, 0.025)
        for i in (-1, 0, 1):
            b('Trip flag', 'lamp' if i < 0 else 'rim', side * 4.08, 0,
              0.182 + i * 0.103, 0.279, 0.449, 0.049)
        b('Shoe', 'iron', side * 2.667, 0, DECK + 0.124, 0.563, 0.609, 0.296, 0.036)
        b('Ankle', 'arch', side * 2.504, 0, DECK + 0.164, 0.344, 0.456, 0.284, 0.021)
        b('Tie', 'iron', side * 2.418, 0, 1.594, 0.572, 0.528, 0.389, 0.029)
        b('Retainer', 'pearl', side * 2.419, 0, 1.431, 0.501, 0.562, 0.163, 0.018)
    b('Spar', 'iron', 0, 0, 1.72, 4.493, 0.401, 0.446, 0.043)
    b('Enamel', 'ruby', 0, 0, 1.527, 4.378, 0.458, 0.174, 0.023)
    b('Light recess', 'seal', 0, 0, 1.447, 2.91, 0.367, 0.102, 0.017)
    for i in (-1, 0, 1):
        fit_lens(b('Lamp', 'read', 0.902 * i, 0, 1.388, 0.851, 0.251, 0.037), 0, 1)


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
    ('PassageWeb', brace),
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
