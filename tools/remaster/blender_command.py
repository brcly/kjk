"""Power distribution and damaged quadrant for the Republic passage family."""

import sys
from math import cos, pi, sin
from pathlib import Path

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_junction import RADIUS, elbow, vestibule
from blender_passage import outline, pocket, roll, tube
from blender_republic import library


def feed(parent):
    """Porcelain bus isolators in a recess between surviving strip lights."""
    pocket(parent)
    s = Section(parent, 'Feeder bay', (0, -4.235, 0.209))
    b = s.box
    # Keep the ends of the light belt and a clear sightline past the case.
    s.profile('Embed', 'iron', outline(2.444, 1.82, 0.36), -0.62, -0.064, 0.022)
    s.profile('Ceramic', 'locker', outline(2.392, 1.764, 0.349), -0.16, 0.028, 0.019)
    s.rim('Rebate', 'alloy', outline(2.264, 1.645, 0.298),
          outline(2.164, 1.545, 0.254), 0.012, 0.059, 0.008)
    s.profile('Sockets', 'seal', outline(2.177, 1.55, 0.256), 0.015, 0.038)
    for side in (-1, 1):
        x = side * 0.785
        b('Insulator', 'plate', x, 0.085, 0, 0.432, 0.109, 1.207, 0.035)
        b('Armoured cover', 'ruby', x, 0.146, 0.057, 0.362, 0.116, 0.993, 0.039)
        b('Divider', 'oxide', x, 0.206, 0.124, 0.277, 0.029, 0.538, 0.009)
        for j in range(5):
            b('Vent', 'iron', x, 0.224, 0.31 - 0.09 * j, 0.189, 0.023, 0.037)
        for z in (-0.444, 0.512):
            b('Retaining clip', 'rim', x, 0.187, z, 0.241, 0.067, 0.068, 0.008)
        b('Lug', 'iron', side * 0.473, 0.099, -0.187, 0.083, 0.13, 0.767, 0.012)
        for z in (-0.59, 0.595):
            s.bolt(side * 0.969, 0.045, z)
    # Mechanical status flags sit above the three recessed conductor sockets.
    for i, x in enumerate((-0.291, 0, 0.291)):
        for z in (-0.374, 0.074):
            s.knob('Socket', 'belt', x, 0.031, z, 0.129, 0.08, 20)
            s.knob('Washer', 'bone', x, 0.105, z, 0.093, 0.032, 16)
            s.knob('Cap', 'alloy', x, 0.131, z, 0.061, 0.081, 8)
        b('Link', 'band', x, 0.16, -0.15, 0.103, 0.04, 0.471, 0.008)
        b('Flag socket', 'belt', x, 0.07, 0.391, 0.251, 0.117, 0.196, 0.016)
        b('Flag', 'lamp' if i == 1 else 'cove', x, 0.136, 0.391, 0.14, 0.032, 0.079)
    b('Task light hood', 'locker', 0, 0.159, 0.629, 1.133, 0.253, 0.119, 0.016)
    b('Reflector', 'iron', 0, 0.263, 0.571, 1.029, 0.078, 0.086, 0.012)
    b('Glass', 'read', 0, 0.274, 0.531, 0.948, 0.054, 0.029)
    for i in range(-3, 4):
        b('Guard', 'alloy', i * 0.135, 0.277, 0.529, 0.014, 0.077, 0.058, 0.003)


def keeper(parent):
    """Tie the two light rails back to a joint on either side of the junction."""
    s = Section(parent, 'Transverse stay')
    s.frame @= Matrix.Rotation(-pi / 2, 4, 'Z')
    b = s.box
    contour = [(-2.568, 1.697), (-2.177, 1.462), (-1.466, 1.462),
               (-1.096, 1.567), (1.096, 1.567), (1.466, 1.462),
               (2.177, 1.462), (2.568, 1.697), (2.568, 1.801), (-2.568, 1.801)]
    s.profile('Cross tie', 'iron', contour, -0.179, 0.179, 0.021)
    b('Ventral plate', 'ruby', 0, 0, 1.583, 2.264, 0.391, 0.157, 0.03)
    for sign in (-1, 1):
        x = sign * 1.782
        b('Load pad', 'alloy', x, 0, 1.605, 0.712, 0.432, 0.332, 0.037)
        b('Shroud', 'locker', x, 0, 1.491, 0.61, 0.452, 0.192, 0.029)
        b('Hood', 'seal', x, 0, 1.4, 0.507, 0.354, 0.091, 0.014)
        for j in range(3):
            b('Panel', 'read', x + (j - 1) * 0.154, 0, 1.358, 0.121, 0.273, 0.037)
    for y in (-0.194, 0.194):
        b('Rub strip', 'rim', 0, y, 1.557, 1.956, 0.022, 0.029)


def failed_turn(parent):
    """Half the curved liner has gone, exposing the two emergency circuits."""
    elbow(parent, damaged=True)
    s = Section(parent, 'Burned return')
    s.frame @= Matrix.Rotation(pi / 4, 4, 'Z')
    for top in (True, False):
        # Use the same elliptical section as the retained sheets. Each cut
        # rib keys into the seal and terminates under an intact panel edge.
        for j in range(-2, 3):
            rib = Section(parent, 'Exposed rib')
            rib.frame = s.frame @ Matrix.Rotation(j * 0.151, 4, 'Z')
            contour = []
            for depth, steps in ((0.031, range(17)), (-0.052, reversed(range(17)))):
                for i in steps:
                    y, z = roll(top, 0.19 + 0.56 * i / 16, depth)
                    contour.append((RADIUS + y, z))
            rib.profile('Stud', 'belt' if j % 2 else 'alloy', contour,
                        -0.018, 0.018, 0.004, across=True)
        for i in range(4):
            y, z = roll(top, 0.262 + i * 0.089, 0.055)
            r = RADIUS + y
            line = [(r * sin(a), r * cos(a), z) for a in
                    [0.36 - j * 0.06 for j in range(13)]]
            tube(s, 'Return', 'band' if i == 2 else 'iron', line, 0.036)
    # Both ends disappear into ferrules. The loosened outer sheath drops
    # away from its clamps in the centre of the bend.
    for i, mat in enumerate(('iron', 'band', 'seal')):
        z = 0.522 + i * 0.093
        path = [(-0.97, -0.442, z), (-0.827, -0.189, z), (-0.669, 0.22, z),
                (-0.478, 0.487, z - 0.089), (-0.22, 0.709, z - 0.29),
                (-0.08, 0.782, z - 0.354), (0.072, 0.809, z - 0.367),
                (0.221, 0.762, z - 0.341), (0.451, 0.566, z - 0.198),
                (0.645, 0.267, z), (0.838, -0.141, z), (0.98, -0.448, z)]
        tube(s, 'Loose service line', mat, path, 0.037)
        for j in (2, 8):
            a, b = path[j:j + 2]
            ends = [tuple((1 - t) * u + t * v for u, v in zip(a, b, strict=True))
                    for t in (0.38, 0.56)]
            tube(s, 'Marker sleeve', 'bone' if i == 1 else 'rim', ends, 0.043)
    for side in (-1, 1):
        end = Section(parent, 'Coupler')
        end.frame = s.frame @ Matrix.Translation((side * 0.854, -0.287, 0.598))
        end.frame @= Matrix.Rotation(side * pi / 4, 4, 'Z')
        end.box('Junction box', 'belt', 0, 0, 0, 0.473, 0.326, 0.719, 0.033)
        end.box('Service cap', 'oxide', 0, 0.154, 0, 0.312, 0.114, 0.554, 0.019)
        for j in range(3):
            end.box('Overload', 'alarm' if j == 0 else 'iron', 0, 0.212,
                    0.15 - j * 0.105, 0.158, 0.027, 0.041)


def emergency_throat(parent):
    """Finish the exposed backs of both jambs where they meet a rolled liner."""
    vestibule(parent)
    for sign in (-1, 1):
        s = Section(parent, 'Flank', (sign * 3.043, 2.713, 0))
        s.frame @= Matrix.Rotation(-sign * pi / 2, 4, 'Z')
        # Local X runs back from the mouth to the door. Stop each panel
        # short of the curved liner rather than hiding the seam with a box.
        def panel(label, slot, contour, low, high, edge, s=s, sign=sign):
            s.profile(label, slot, [(sign * x, z) for x, z in contour], low, high, edge)

        panel('Upper fairing', 'hull', [
            (0.122, 0.469), (2.222, 0.469), (2.087, 0.856),
            (1.655, 1.162), (1.023, 1.38), (0.122, 1.452),
        ], -0.02, 0.038, 0.014)
        panel('Kick plate', 'kick', [
            (0.122, -1.112), (0.929, -1.044), (1.606, -0.858),
            (2.061, -0.544), (2.232, -0.141), (0.122, -0.141),
        ], -0.02, 0.038, 0.014)
        b = s.box
        b('Belt return', 'ruby', sign * 1.191, 0.026, 0.155, 2.164, 0.071, 0.575, 0.017)
        b('Light trap', 'seal', sign * 1.235, 0.068, 0.276, 2.047, 0.057, 0.226, 0.009)
        for i in range(3):
            b('Reserve strip', 'cove', sign * (0.746 + i * 0.593), 0.105, 0.276,
              0.542, 0.037, 0.109, 0.007)
        b('Edge guard', 'belt', sign * 0.123, 0.035, 0.13, 0.209, 0.153, 2.71, 0.029)
        b('Nose', 'ruby', sign * 0.086, 0.094, 0.132, 0.141, 0.092, 2.533, 0.019)
        b('Inspection cover', 'locker', sign * 0.871, 0.046, 0.872, 0.923, 0.046, 0.545, 0.02)
        for dx in (-0.37, 0.37):
            for dz in (-0.193, 0.193):
                s.bolt(sign * (0.871 + dx), 0.069, 0.872 + dz)
        for i in range(6):
            b('Louvre', 'iron', sign * (0.56 + i * 0.111), 0.071, -0.589,
              0.055, 0.077, 0.429, 0.009)
        for z in (-0.81, 1.024):
            b('Clamp', 'alloy', sign * 0.116, 0.13, z, 0.177, 0.061, 0.106, 0.008)


ASSEMBLIES = [
    ('PassageFeed', feed), ('PassageKeeper', keeper),
    ('FailedTurn', failed_turn), ('EmergencyThroat', emergency_throat),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Command.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Use a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.12)
