"""Republic four-way distributor, matching deck access and a captive drum seat."""

import sys
from math import cos, pi, sin
from pathlib import Path

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_freight import flange
from blender_headwall import Section
from blender_passage import DECK, outline
from blender_republic import library


def sector(s, name, mat, inner, outer, span, low, high, edge=0.005):
    """A removable arc centred on the local +Z of a horizontal work plane."""
    angles = [span * (i / 16 - 0.5) for i in range(17)]
    lip = [(outer * sin(t), outer * cos(t)) for t in angles]
    lip.extend((inner * sin(t), inner * cos(t)) for t in reversed(angles))
    s.profile(name, mat, lip, low, high, edge)


def distributor(parent):
    """Branch off the keel ducts. Put the reserve beacon below the four feeds."""
    s = Section(parent, 'Distribution ring', rake=90)
    s.knob('Plenum', 'iron', 0, 1.674, 0, 1.985, 0.274, 80)
    flange(s, 'Rolled coaming', 'belt', 2.01, 1.905, 1.632, 0.158, 80)
    flange(s, 'Outer bead', 'rim', 2.017, 1.983, 1.682, 0.032, 80)
    flange(s, 'Ceramic liner', 'pearl', 1.92, 1.79, 1.596, 0.102, 80)
    flange(s, 'Return', 'seal', 1.81, 1.48, 1.628, 0.066, 80)
    flange(s, 'Shadow gap', 'seal', 0.963, 0.546, 1.623, 0.073, 56)
    flange(s, 'Clamping band', 'rim', 1.032, 0.951, 1.576, 0.125, 64)

    for _ in range(4):
        s.frame @= Matrix.Rotation(pi / 2, 4, 'Y')
        # Four cassettes around the ring with independent retainers.
        sector(s, 'Lens', 'slat', 1.572, 1.726, 1.205, 1.603, 1.65)
        sector(s, 'Painted cowl', 'ruby', 1.053, 1.492, 1.54, 1.554, 1.702, 0.014)
        sector(s, 'Rebate', 'oxide', 1.327, 1.431, 1.25, 1.54, 1.57)
        sector(s, 'Service stripe', 'bone', 1.351, 1.39, 1.16, 1.534, 1.546, 0.002)
        s.box('Feed', 'belt', 0, 1.652, 1.723, 0.368, 0.162, 0.50, 0.019)
        s.box('Load clip', 'alloy', 0, 1.573, 1.724, 0.24, 0.047, 0.386, 0.011)
        for x in (-0.064, 0.064):
            s.knob('Stud', 'iron', x, 1.529, 1.813, 0.038, 0.031, 8)
        for i in (-3, -2, -1, 1, 2, 3):
            guard = Section(parent, 'Lamp retainer', rake=90)
            guard.frame = s.frame @ Matrix.Rotation(i * 0.174, 4, 'Y')
            guard.box('Bar', 'iron', 0, 1.604, 1.649, 0.022, 0.048, 0.334, 0.004)

    for i in range(24):
        s.frame @= Matrix.Rotation(pi / 12, 4, 'Y')
        s.box('Intake fin', 'alloy', 0, 1.609, 0.746, 0.041, 0.066, 0.367)
        if i % 6:
            s.knob('Plate pin', 'belt', 0, 1.541, 1.14, 0.03, 0.019, 8)
    s.knob('Bearing cap', 'kick', 0, 1.531, 0, 0.582, 0.16, 48)
    flange(s, 'Ceramic collar', 'pearl', 0.489, 0.363, 1.485, 0.068, 48)
    s.knob('Red glass', 'alarm', 0, 1.381, 0, 0.35, 0.163, 40)
    flange(s, 'Guard return', 'iron', 0.399, 0.32, 1.35, 0.046)
    s.knob('End plate', 'belt', 0, 1.369, 0, 0.324, 0.026, 40)
    for _ in range(16):
        s.frame @= Matrix.Rotation(pi / 8, 4, 'Y')
        s.box('Cage', 'iron', 0, 1.435, 0.38, 0.029, 0.155, 0.027)


def access(parent):
    """A flush circular service cover with four opposing pairs of dogs."""
    s = Section(parent, 'Inspection cover', (0, 0, DECK), 90)
    s.knob('Seat', 'iron', 0, -0.024, 0, 1.19, 0.035, 72)
    flange(s, 'Bright edge', 'alloy', 1.175, 1.108, 0.008, 0.009, 72)
    s.knob('Cover', 'plate', 0, 0.007, 0, 0.869, 0.012, 64)
    flange(s, 'Crush ring', 'belt', 0.78, 0.745, 0.014, 0.008, 64)
    for _ in range(4):
        s.frame @= Matrix.Rotation(pi / 2, 4, 'Y')
        sector(s, 'Lip', 'kick', 0.898, 1.078, 1.483, 0.006, 0.021, 0.003)
        sector(s, 'Index', 'oxide', 0.959, 1.015, 0.686, 0.018, 0.024, 0.002)
        for x in (-0.119, 0.119):
            s.box('Finger well', 'seal', x, 0.021, 0.609, 0.181, 0.008, 0.071, 0.003)
            s.box('Sliding dog', 'alloy', x, 0.026, 0.609, 0.107, 0.007, 0.064, 0.003)
        for t in (-0.605, -0.476, 0.476, 0.605):
            s.bolt(0.99 * sin(t), 0.021, 0.99 * cos(t))


def socket(parent):
    """The canister foot is 9 mm below its origin. Support it at deck +103 mm."""
    s = Section(parent, 'Tie down', (0, 0, DECK), 90)
    s.profile('Bed', 'iron', outline(0.873, 0.873, 0.168), -0.04, 0.067, 0.011)
    s.profile('Receiver', 'kick', outline(0.836, 0.836, 0.174), 0.05, 0.096, 0.009)
    s.knob('Rubber pad', 'seal', 0, 0.083, 0, 0.337, 0.021, 40)
    flange(s, 'Foot ring', 'rim', 0.366, 0.339, 0.087, 0.022)
    for _ in range(4):
        s.frame @= Matrix.Rotation(pi / 2, 4, 'Y')
        s.box('Locator', 'oxide', 0, 0.084, 0.398, 0.306, 0.045, 0.053, 0.006)
        for x in (-0.234, 0.234):
            s.bolt(x, 0.096, 0.32)


def mullion(parent):
    """Roll the pressure web back from the existing sill to the lintel."""
    s = Section(parent, 'Port divider')
    # The glass curves away from the inner lip. Keep a deep web behind
    # the frame so the stars cannot show through at grazing angles.
    path = [(-4.36, 0.54), (-4.30, 0.76), (-4.16, 1.01),
            (-3.96, 1.24), (-3.72, 1.47), (-3.43, 1.66)]

    def rail(name, slot, x, width, back, front, edge):
        contour = [(y + front, z) for y, z in path]
        contour.extend((y + back, z) for y, z in reversed(path))
        s.profile(name, slot, contour, x - width / 2, x + width / 2, edge, across=True)

    rail('Glazing rubber', 'seal', 0, 0.218, -0.765, -0.072, 0.012)
    rail('Web', 'alloy', 0, 0.164, -0.118, 0.006, 0.01)
    rail('Thermal break', 'iron', 0, 0.108, -0.015, 0.025, 0.005)
    rail('Pressure bar', 'locker', 0, 0.067, 0.011, 0.051, 0.006)
    s.box('Shoe', 'belt', 0, -4.318, 0.609, 0.272, 0.224, 0.127, 0.013)
    s.box('Keeper', 'kick', 0, -4.203, 0.612, 0.22, 0.057, 0.096, 0.008)
    for x in (-0.072, 0.072):
        s.bolt(x, -4.174, 0.613)
    s.box('Header clip', 'belt', 0, -3.734, 1.462, 0.248, 0.318, 0.102, 0.012)


ASSEMBLIES = [
    ('Distributor', distributor), ('DeckAccess', access),
    ('DrumSocket', socket), ('PassageMullion', mullion),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Crossing.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Use a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.12)
