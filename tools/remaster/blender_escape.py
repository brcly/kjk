"""Repair station, isolation doors and window bays for a Republic service deck."""

import sys
from pathlib import Path

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_passage import outline, tube
from blender_republic import library
from blender_watch import bank


def repair(parent):
    """Backlit maintenance island with individually removable diffuser plates."""
    s = Section(parent, 'Power bank')
    b = s.box
    top = Section(parent, 'Plan', (0, 0, 0), 90)

    def layer(name, slot, w, h, z, t, r=0.696):
        top.profile(name, slot, outline(w, h, min(r, w * 0.5 - 0.01)), z, z + t, 0.01)

    layer('Sole', 'iron', 2.092, 7.717, 0.002, 0.117)
    layer('Return', 'frame', 2.014, 7.654, 0.105, 0.303)
    layer('Cover', 'ruby', 2.039, 7.691, 0.197, 0.14)
    layer('Bumper', 'alloy', 2.114, 7.732, 0.387, 0.075)
    layer('Liner', 'belt', 1.566, 7.18, 0.455, 0.529)

    def ring(name, slot, steps):
        vertices = []
        for w, h, z in steps:
            vertices.extend((x, y, z) for x, y in outline(w, h, 0.689))
        n = len(vertices) // len(steps)
        faces = [tuple(range(n)), tuple(range(len(vertices) - n, len(vertices)))]
        for k in range(len(steps) - 1):
            for i in range(n):
                a = k * n + i
                c = k * n + (i + 1) % n
                faces.append((a, c, c + n, a + n))
        s.solid(name, slot, vertices, faces, 0.005)

    ring('Diffuser', 'white', [(2.084, 7.69, 0.455), (1.675, 7.282, 0.924)])
    for i in range(5):
        z = 0.491 + i * 0.096
        w = 2.12 - (z - 0.456) * 0.862
        ring('Insulator', 'kick', [(w, w + 5.603, z), (w - 0.011, w + 5.592, z + 0.012)])
    layer('Rim', 'iron', 1.848, 7.453, 0.902, 0.099)
    layer('Plate', 'arch', 1.821, 7.431, 0.996, 0.065)
    layer('Access', 'locker', 1.744, 7.346, 1.058, 0.039)
    for sign in (-1, 1):
        for j in range(5):
            y = (j - 2) * 1.315
            rail = Section(parent, 'Band', (sign * 0.941, y, 0.685))
            rail.frame @= Matrix.Rotation(-sign * 0.409, 4, 'Y')
            rail.box('Shield', 'iron', 0, 0, 0, 0.098, 0.115, 0.491, 0.01)
            rail.box('Stay', 'rim', sign * 0.052, 0, 0, 0.035, 0.058, 0.421, 0.006)
            for z in (-0.163, 0.163):
                rail.box('Latch', 'oxide', sign * 0.069, 0, z, 0.02, 0.069, 0.051, 0.004)
            b('Vent', 'seal', sign * 1.014, y, 0.258, 0.046, 0.559, 0.073, 0.009)
            for k in range(6):
                b(
                    'Louvre',
                    'alloy',
                    sign * 1.039,
                    y + (k - 2.5) * 0.079,
                    0.259,
                    0.013,
                    0.035,
                    0.063,
                    0.003,
                )
        for j in range(4):
            y = (j - 1.5) * 1.232
            b('Tray', 'alloy', sign * 0.512, y, 1.103, 0.576, 1.207, 0.028, 0.006)
            b('Bay', 'belt', sign * 0.512, y, 1.126, 0.491, 1.099, 0.037, 0.007)
            b('Insert', 'kick', sign * 0.512, y, 1.146, 0.409, 0.962, 0.031, 0.009)
            for offset in (-0.377, 0.377):
                b('Grip', 'iron', sign * 0.512, y + offset, 1.162, 0.281, 0.068, 0.038, 0.006)
        y = sign * 3.028
        b('Screen bed', 'seal', 0, y, 1.129, 1.046, 0.588, 0.097, 0.031)
        top.box('Diagnostics', 'meter', 0, 1.183, -y, 0.753, 0.012, 0.472, 0.001, artwork=True)
        for k in range(4):
            b(
                'Key',
                'lamp' if k == 2 else 'bone',
                sign * 0.446,
                y + 0.106 * (k - 1.5),
                1.189,
                0.079,
                0.069,
                0.038,
                0.006,
            )
    # A cell being tested on one of the leaf trays. The cable returns to
    # the live bus. Keep the rider clear of the two removable lid latches.
    b('Bus bar', 'frame', 0, 0, 1.175, 0.332, 5.42, 0.153, 0.028)
    for x, y in [(-0.512, 1.848), (0.512, -0.616)]:
        cell = Section(parent, 'Bench test', (x, y, 1.158))
        c = cell.box
        c('Cradle', 'belt', 0, 0, 0.038, 0.35, 0.61, 0.074, 0.012)
        c('Insulator', 'iron', 0, 0, 0.097, 0.316, 0.497, 0.152, 0.034)
        c('Casing', 'hull', 0, 0, 0.133, 0.33, 0.424, 0.136, 0.028)
        c('Stripe', 'oxide', 0, 0.103, 0.143, 0.335, 0.047, 0.134, 0.009)
        for sign in (-1, 1):
            c('Guard', 'rim', 0, sign * 0.219, 0.109, 0.349, 0.041, 0.172, 0.012)
            c('Socket', 'seal', sign * 0.082, -0.249, 0.122, 0.11, 0.063, 0.062, 0.011)
            c('Contact', 'alloy', sign * 0.082, -0.284, 0.12, 0.073, 0.019, 0.048, 0.005)
            for j in range(6):
                c(
                    'Fin',
                    'kick',
                    sign * 0.168,
                    (j - 2.5) * 0.033 - 0.057,
                    0.134,
                    0.027,
                    0.019,
                    0.089,
                    0.004,
                )
        for i in range(5):
            c(
                'Test light',
                'lamp' if i == 1 and x > 0 else 'belt',
                0,
                (i - 2) * 0.034 - 0.056,
                0.202,
                0.099,
                0.021,
                0.014,
                0.002,
            )
    b('Jack', 'alloy', 0.128, -1.067, 1.266, 0.087, 0.093, 0.079, 0.009)
    tube(
        s,
        'Lead',
        'belt',
        [
            (0.128, -1.067, 1.288),
            (0.146, -1.063, 1.36),
            (0.199, -1.062, 1.402),
            (0.295, -1.053, 1.41),
            (0.405, -1.043, 1.352),
            (0.431, -1.022, 1.294),
            (0.431, -0.898, 1.279),
        ],
        0.013,
    )
    for y in (-2.25, 2.25):
        b('Drop', 'belt', 0, y, 2.373, 0.125, 0.139, 2.303, 0.018)
        b('Sleeve', 'rim', 0, y, 1.597, 0.161, 0.189, 0.489, 0.024)
        b('Conductor', 'alloy', -0.077, y, 2.473, 0.039, 0.058, 2.054, 0.007)
        for z in (1.311, 1.926, 3.029):
            b('Socket', 'iron', 0, y, z, 0.228, 0.233, 0.137, 0.017)
    b('Gantry', 'oxide', 0, 0, 3.312, 0.564, 5.118, 0.198, 0.028)
    for y, d in [(-1.433, 1.115), (-0.404, 0.851), (1.608, 0.702)]:
        b('Inset', 'belt', 0, y, 3.173, 0.481, d, 0.175, 0.017)
        b('Work light', 'slat', 0, y, 3.062, 0.266, d - 0.081, 0.067, 0.009)


def pod_liner(parent):
    """Offset the central raceway to leave room for the inclined pod struts."""
    b = Section(parent, 'Rescue gallery').box
    length = 4.316
    b('Vault', 'seal', 0.5, 0, 3.21, 6.4, length, 0.267)
    b('Abutment', 'iron', -2.403, 0, 3.01, 0.347, length, 0.307)
    b('Canopy', 'belt', 2.327, 0, 3.043, 2.854, length, 0.16)
    for x in (-1.939, 0.455):
        b('Recess', 'seal', x, 0, 3.073, 0.653, length, 0.141)
        for side in (-1, 1):
            b('Reveal', 'alloy', x + side * 0.298, 0, 2.986, 0.082, length, 0.235)
            b('Heat sink', 'iron', x + side * 0.209, 0, 3.016, 0.106, length, 0.152)
        for i in range(4):
            y = length / 4 * (i - 1.5)
            b('Diffuser', 'slat', x, y, 2.992, 0.295, length / 4 - 0.049, 0.065, 0.01)
            b('Cage', 'rim', x, y - 0.469, 2.941, 0.363, 0.046, 0.069, 0.006)
    b('Mount', 'iron', -0.742, 0, 3.026, 1.771, length, 0.149)
    b('Pressure rib', 'frame', -0.742, -2.061, 2.912, 3.747, 0.191, 0.169, 0.026)
    for i in range(2):
        y = length / 2 * (i - 0.5) + 0.093
        b('Spine', 'ruby', -0.742, y, 2.967, 1.729, 1.931, 0.123, 0.021)
        b('Access', 'oxide', -0.742, y, 2.908, 1.571, 1.728, 0.041, 0.013)
        for x in (-1.406, -0.078):
            for dy in (-0.716, 0.716):
                b('Strike', 'kick', x, y + dy, 2.882, 0.162, 0.053, 0.03)
        for x, width in [(1.402, 1.001), (2.509, 1.16), (3.402, 0.557)]:
            b('Underside', 'locker', x, y, 2.986, width, 2.106, 0.165, 0.016)
        b('Plenum', 'seal', 1.894, y, 2.905, 0.68, 1.833, 0.08, 0.017)
        for j in range(16):
            b('Return', 'grate', 1.894, y + 0.106 * (j - 7.5), 2.855, 0.619, 0.057, 0.067, 0.009)
    b('Trunk', 'iron', -0.038, 0, -0.083, 2.663, length, 0.077)
    b('Foundation', 'seal', -1.284, 0, -0.091, 3.18, length, 0.109)
    for i in range(2):
        y = length / 2 * (i - 0.5)
        for x, width, slot in [
            (-2.361, 0.426, 'grate'),
            (-1.615, 0.977, 'border'),
            (-0.536, 1.154, 'walk'),
            (0.62, 1.129, 'walk'),
        ]:
            b('Tile', slot, x, y, -0.041, width, length / 2 - 0.015, 0.082, 0.007)
            for sign in (-1, 1):
                dx = x + sign * (width / 2 - 0.084)
                for dy in (-0.933, 0.933):
                    b('Dog', 'iron', dx, y + dy, -0.005, 0.067, 0.058, 0.015, 0.003)
        for j in range(20):
            b('Tread', 'alloy', -2.325, y + (j - 9.5) * 0.105, -0.014, 0.338, 0.047, 0.032, 0.003)
        for j in range(7):
            b('Wear strip', 'grate', -1.689, y + (j - 3) * 0.137, -0.016, 0.562, 0.059, 0.037, 0.004)
    b('Pod sill', 'iron', 1.24, 0, -0.042, 0.106, length, 0.079)
    b('Sightline', 'rim', 1.239, 0, -0.012, 0.038, length, 0.028, 0.003)


def pod_ramp(parent):
    """Drop from the lip at 1.63 to the stock sliding door at 4.55."""
    b = Section(parent, 'Ramp').box
    b('Bed', 'seal', 1.46, 0, -0.074, 2.934, 3.47, 0.114, 0.004)
    for sign in (-1, 1):
        b('Skirt', 'border', 1.46, sign * 1.28, -0.034, 2.927, 0.907, 0.065)
        b('Slide', 'iron', 1.46, sign * 0.848, -0.012, 2.923, 0.101, 0.032, 0.004)
        b('Trim', 'rim', 1.46, sign * 0.812, -0.003, 2.916, 0.017, 0.022, 0.002)
        for j in range(3):
            x = 0.49 + j * 0.976
            b('Board', 'walk', x, sign * 0.403, -0.029, 0.963, 0.781, 0.058)
            for i in range(4):
                b(
                    'Grip',
                    'grate',
                    x + 0.201 * (i - 1.5),
                    sign * 0.427,
                    -0.007,
                    0.082,
                    0.568,
                    0.023,
                    0.004,
                )
        for i in range(5):
            b('Guide', 'lamp', 0.196 + i * 0.344, sign * 0.906, -0.007, 0.118, 0.035, 0.021, 0.004)


def pod_end(parent):
    b = Section(parent, 'Terminal landing').box
    b('Landing', 'border', 1.455, 0, -0.043, 2.91, 2.032, 0.082)
    for j in range(3):
        b('Insert', 'kick', 1.455, (j - 1) * 0.587, -0.007, 2.841, 0.566, 0.014, 0.004)


ASSEMBLIES = [
    ('ServiceBench', repair),
    ('WatchGlass', lambda p: bank(p, glazing=True, freight=True)),
    ('FreightBank', lambda p: bank(p, freight=True)),
    ('PodLiner', pod_liner),
    ('PodRamp', pod_ramp),
    ('PodEnd', pod_end),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Escape.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Supply a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.125)
