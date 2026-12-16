"""Quarter-turn, junction deck and pressure closures for the Republic passage kit."""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_passage import DECK, roll, tube
from blender_republic import library

RADIUS = 5.04


def elbow(parent):
    """Sweep the straight liner profile around the inside of a ninety degree turn."""
    s = Section(parent, 'Turn')

    def sweep(name, mat, section, a=0.0, b=1.0, steps=18, edge=0.004):
        n = len(section)
        verts, faces = [], []
        for k in range(steps + 1):
            angle = (a + (b - a) * k / steps) * pi / 2
            for r, z in section:
                verts.append((-r * cos(angle), r * sin(angle), z))
            if k:
                for j in range(n):
                    v, w = n * k + j, n * k + (j + 1) % n
                    faces.append((v - n, w - n, w, v))
        faces.extend([tuple(range(n)), tuple(range(n * steps, n * (steps + 1)))])
        s.solid(name, mat, verts, faces, edge)

    def shell(top, a, b, depth):
        return [(RADIUS + y, z) for i in range(14) for y, z in [roll(top, a + (b - a) * i / 13, depth)]]

    for top in (True, False):
        sweep('Return seal', 'seal', shell(top, 0, 1, -0.025) + shell(top, 0, 1, -0.081)[::-1])
        for a, b, mat in [(0.002, 0.19, 'pearl'), (0.196, 0.748, 'hull'), (0.755, 1, 'locker')]:
            section = shell(top, a, b, 0) + shell(top, a, b, -0.046)[::-1]
            for i in range(4):
                sweep('Drawn quadrant', mat, section, i / 4 + 0.003, (i + 1) / 4 - 0.003, 6)
        for a, b in [(0.128, 0.139), (0.16, 0.168), (0.79, 0.812)]:
            sweep('Wear bead', 'alloy', shell(top, a, b, 0.012) + shell(top, a, b, -0.018)[::-1])

    def rail(name, mat, r, w, z, h):
        sweep(name, mat, [(r, z), (r + w, z), (r + w, z + h), (r, z + h)], edge=min(0.004, r * 0.014))

    rail('Post', 'iron', 0.045, 0.19, -0.151, 0.685)
    rail('Stripe', 'ruby', 0.21, 0.099, -0.126, 0.262)
    rail('Cast glass', 'white', 0.228, 0.086, 0.186, 0.222)
    rail('Visor', 'rim', 0.227, 0.154, 0.411, 0.053)
    rail('Duct', 'belt', 2.39, 0.278, 1.612, 0.71)
    rail('Skirt', 'pearl', 2.322, 0.322, 1.553, 0.172)
    rail('Lower lip', 'alloy', 2.447, 0.142, 1.535, 0.063)
    rail('Gutter', 'seal', 2.41, 0.512, DECK - 0.086, 0.067)
    rail('Curb', 'alloy', 2.472, 0.045, DECK - 0.055, 0.049)
    for i in range(40):
        sweep(
            'Scupper',
            'iron',
            [(2.53, DECK - 0.032), (2.84, DECK - 0.032), (2.84, DECK - 0.006), (2.53, DECK - 0.006)],
            i / 40 + 0.005,
            (i + 1) / 40 - 0.005,
            1,
            0.002,
        )
    # Bridge the run to the straight aisle, filling only the outside of the arc.
    # Each boundary lies on one of two perpendicular deck edges.
    for i in range(8):

        def edge(t):
            a = t * pi / 2
            return (-2.88 * cos(a), 2.88 * sin(a))

        arc = [edge((i + j / 6) / 8) for j in range(7)]

        def border(pt, i=i):
            x, y = pt
            return (-2.89, y) if i < 4 else (x, 2.89)

        line = [*arc, border(arc[-1]), border(arc[0])]
        if i == 3:
            line[-2:-1] = [(arc[-1][0], 2.89), (-2.89, 2.89)]
        s.frame = Matrix.Rotation(-pi / 2, 4, 'X')
        s.profile('Corner tread', 'border', line, -DECK + 0.001, -DECK + 0.087, 0.002)
        s.frame = Matrix.Identity(4)


def transfer(parent):
    """Filler plates meet the continuous deck and leave the corners to the elbows."""
    s = Section(parent, 'Junction')
    for i in (-1, 1):
        for j in (-1, 1):
            s.box('Threshold', 'walk', i * 0.72, j * 0.715, DECK - 0.04, 1.433, 1.42, 0.078, 0.006)
    for side in (-1, 1):
        s.box('Edge marker', 'iron', 0, side * 1.792, DECK - 0.047, 2.89, 0.707, 0.087, 0.005)
        for i in range(9):
            x = (i - 4) * 0.284
            s.box('Escutcheon', 'alloy', x, side * 1.717, DECK - 0.006, 0.156, 0.254, 0.014, 0.003)
        s.box('Registration', 'lamp', 0, side * 1.966, DECK - 0.012, 1.364, 0.05, 0.026, 0.003)
    s.box('Link', 'belt', 0, 0, 2.286, 3.191, 9.981, 0.208, 0.01)
    for i in range(3):
        s.box(
            'Return pipe',
            ('iron', 'alloy', 'band')[i],
            0,
            (i - 1) * 0.286,
            2.106,
            3.01,
            0.146,
            0.157,
            0.032,
        )
    for i in (-1, 1):
        s.box('Guide frame', 'iron', 0, i * 1.12, 1.967, 3.08, 0.326, 0.195, 0.013)
        s.box('Way light', 'slat', 0, i * 1.12, 1.862, 3.04, 0.158, 0.032, 0.009)
        s.box('Gasket', 'belt', 0, i * 1.423, 1.993, 3.08, 0.206, 0.417, 0.012)
        for j in range(6):
            s.box('Fill', 'grate', 0, i * (1.701 + j * 0.263), 2.157, 3.078, 0.232, 0.17, 0.008)


def isolation(parent):
    """Shut pressure barrier at an impassable end. The seal is under strain."""
    s = Section(parent, 'Isolated compartment')
    box = s.box
    box('Spall shield', 'seal', 0, -0.095, 0.41, 10.448, 0.223, 3.92, 0.01)
    box('Bulkhead', 'iron', 0, 0.021, 0.112, 8.92, 0.121, 3.49, 0.01)
    for i in range(9):
        x = (i - 4) * 0.851
        box('Shutter', 'belt', x, 0.096, 0.125, 0.823, 0.154, 2.844, 0.021)
        box('Strengthener', 'iron', x, 0.18, 0.125, 0.136, 0.071, 2.816, 0.018)
    for side in (-1, 1):
        x = side * 2.34
        box('Coupler', 'oxide', x, 0.27, 0.194, 0.482, 0.296, 3.262, 0.028)
        box('Service rail', 'ruby', x, 0.444, 0.223, 0.346, 0.121, 3.173, 0.026)
        for z in (0.41, 0.59, 0.77):
            box('Trip indicator', 'lamp', x, 0.513, z, 0.198, 0.045, 0.081, 0.008)
        for z in (-0.92, 1.3):
            box('Keeper', 'alloy', x, 0.503, z, 0.526, 0.113, 0.111, 0.009)
    for i, z in enumerate([-0.629, 0.102, 1.051]):
        rail = box('Racked brace', 'iron', 0, 0.624, z, 5.187, 0.135, 0.287, 0.024)
        rail.rotation_euler.y = radians(2 - i * 2)
    # Break up the regular mass behind the smoke without moving its source.
    for i in range(4):
        tube(
            s,
            'Displaced conduit',
            'band' if i == 2 else 'iron',
            [
                (-3.65, 0.285, 1.41 - i * 0.107),
                (-2.21, 0.764, 1.201 - i * 0.121),
                (-0.8, 1.211, 0.936 - i * 0.129),
                (0.186, 1.313, 0.788 - i * 0.161),
                (1.335, 0.863, 1.162 - i * 0.101),
                (3.49, 0.266, 1.365 - i * 0.086),
            ],
            0.044,
        )
    for i in range(5):
        x = (i - 2) * 1.06
        panel = box(
            'Dislodged plate', 'kick' if i % 2 else 'belt', x, 0.861, -0.85, 1.245, 0.146, 0.988, 0.034
        )
        panel.rotation_euler.x = radians(19 + i * 6)
        panel.rotation_euler.z = radians(6 - 3 * i)


def vestibule(parent):
    """Short threshold between the transverse hatch and the deck. +Y leads in."""
    s = Section(parent, 'Entry throat')
    b = s.box
    b('Frame', 'iron', 0, 1.504, DECK - 0.059, 5.995, 3.021, 0.099, 0.004)
    for side in (-1, 1):
        x = side * 2.254
        b('Side plate', 'plate', x, 1.51, DECK - 0.029, 1.436, 2.969, 0.056, 0.008)
        for j in range(3):
            y = 0.53 + j * 0.965
            b('Light well', 'seal', x, y, DECK - 0.018, 1.129, 0.723, 0.047, 0.009)
            for k in range(4):
                b(
                    'Deck light',
                    'cove',
                    x,
                    y + (k - 1.5) * 0.144,
                    DECK + 0.006,
                    0.881,
                    0.082,
                    0.016,
                    0.004,
                )
            for dx in (-0.379, 0.379):
                b('Reinforcement', 'rim', x + dx, y, DECK + 0.012, 0.029, 0.704, 0.012, 0.002)
        b('Guard', 'ruby', side * 1.59, 1.494, DECK - 0.014, 0.107, 2.948, 0.049, 0.005)
        b('Brace', 'belt', side * 2.822, 1.295, 1.391, 0.267, 2.522, 0.285, 0.031)
        b('Fairlead', 'hull', side * 2.811, 1.482, 1.262, 0.238, 2.576, 0.113, 0.022)
        for x in (side * 2.194, side * 1.589):
            b('Sleeve', 'iron', x, 1.32, 1.577, 0.119, 2.659, 0.155, 0.012)
    for j in range(3):
        y = 0.529 + j * 0.965
        b('Tread', 'walk', 0, y, DECK - 0.026, 3.047, 0.942, 0.052, 0.009)
        for side in (-1, 1):
            for i in range(5):
                b(
                    'Grip',
                    'grate',
                    side * 1.215,
                    y + (i - 2) * 0.118,
                    DECK + 0.001,
                    0.348,
                    0.044,
                    0.005,
                    0.002,
                )
    # End the liner against a continuous reveal. Corner panels stop light
    # leaks around the circular portal without touching the moving door.
    for sign in (-1, 1):
        b('Jamb', 'iron', sign * 2.966, 1.322, 0.13, 0.154, 2.782, 3.04, 0.008)
        b('Cheek', 'hull', sign * 2.874, 1.29, 0.13, 0.131, 2.53, 2.752, 0.012)
        b('Stripe', 'ruby', sign * 2.793, 1.295, 0.059, 0.057, 2.577, 0.605, 0.006)
        b('Bumper', 'alloy', sign * 2.757, 1.295, -0.247, 0.048, 2.55, 0.077, 0.006)
        b('Arch stop', 'frame', sign * 2.679, 0.036, 0.141, 0.678, 0.157, 2.972, 0.018)
        b('Reveal', 'alloy', sign * 2.472, 0.117, 0.073, 0.081, 0.08, 2.569, 0.009)
        for z in (-0.76, 0.902):
            b('Catch', 'iron', sign * 2.749, 0.426, z, 0.115, 0.316, 0.173, 0.018)
            b('Check', 'lamp', sign * 2.684, 0.42, z, 0.025, 0.183, 0.071, 0.005)
    b('Lid', 'belt', 0, 1.267, 1.631, 5.89, 2.746, 0.14, 0.014)
    for x in (-0.946, 0.946):
        b('Cap', 'pearl', x, 1.294, 1.564, 1.812, 2.545, 0.096, 0.015)
        b('Recess', 'iron', x, 1.305, 1.513, 0.46, 1.727, 0.04, 0.01)
        b('Fixture', 'seal', x, 1.305, 1.482, 0.31, 1.586, 0.039, 0.009)
        b('Exit lamp', 'white', x, 1.305, 1.461, 0.178, 1.483, 0.019, 0.006)


def scuttle(parent):
    """A sprung end shutter, folded liner and insulation around a split service line."""
    isolation(parent)
    s = Section(parent, 'Lost services')
    b = s.box
    for j in range(5):
        x = -1.828 + j * 0.751
        leaf = b(
            'Shed cladding',
            'kick' if j in (1, 3) else 'locker',
            x,
            1.56,
            0.104 - j * 0.175,
            0.711,
            0.147,
            1.785 - j * 0.105,
            0.023,
        )
        leaf.rotation_euler.x = radians(-26 - j * 9)
        leaf.rotation_euler.y = radians(16 - j * 7)
        leaf.rotation_euler.z = radians(14 - j * 10)
    for k in range(5):
        r = k * 0.109
        tube(
            s,
            'Displaced braid',
            'iron' if k % 2 else 'band',
            [
                (-3.18, 0.413, 0.858 - r),
                (-2.341, 1.556, 0.571 - r),
                (-1.616, 2.184, 0.891 - r),
                (-0.755, 2.46, 0.24 - r),
                (-0.162, 2.025, -0.186 - r),
                (0.734, 1.775, 0.51 - r),
                (2.817, 0.463, 1.05 - r),
            ],
            0.043,
        )
    for z in (0.636, 0.878):
        b('Backlight', 'read', -1.251, 1.285, z, 1.22, 0.16, 0.175, 0.017)


ASSEMBLIES = [
    ('Turn', elbow),
    ('Landing', transfer),
    ('Closure', isolation),
    ('Throat', vestibule),
    ('Scuttle', scuttle),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Junction.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Use a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.12)
