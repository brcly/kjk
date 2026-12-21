"""Power distribution and damaged quadrant for the Republic passage family."""

import sys
from math import cos, pi, sin
from pathlib import Path

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_lifeboats import backstop
from blender_junction import RADIUS, curved_drain, elbow, vestibule
from blender_passage import (
    DECK, DRAIN_BAR, DRAIN_CENTER, DRAIN_PITCH, DRAIN_RAILS, PITCH, outline, pocket, roll, tube,
)
from blender_republic import library


def approach_deck(parent, *, fork=False):
    """One continuous pressing inside the drain, including both quarter turns."""
    half = 4.975 if fork else PITCH / 2
    edge = DRAIN_RAILS[1][0] - .004
    base = Matrix.Rotation(-pi / 2, 4, 'Z')
    deck = Section(parent, 'Pressed passage')
    contour = [(-edge, -half)]
    if fork:
        # Fit both drain arcs to the same tangencies as the curved foot panels.
        for side in (-1, 1):
            def point(angle, inset, side=side):
                return (RADIUS - (RADIUS - inset)*cos(angle),
                        side*(half - (half - inset)*sin(angle)))

            curved_drain(deck, base, point, 1, side, half, curb=True)
            arc = [point(i*pi/96, edge) for i in range(49)]
            contour.extend(arc if side < 0 else reversed(arc))
    else:
        contour.extend([(edge, -half), (edge, half)])
    contour.append((-edge, half))
    deck.frame = base @ Matrix.Rotation(-pi / 2, 4, 'X')
    deck.profile('Walking surface', 'passdeck', contour, -DECK, -DECK+.048, 0)
    deck.frame = base
    count = round(2*half/DRAIN_PITCH)
    for side in ((-1,) if fork else (-1, 1)):
        deck.box('Enamel curb', 'frame', side*2.57, 0, DECK-.033, .081, 2*half, .09, .004)
        for x, width, height, slot in DRAIN_RAILS:
            deck.box('Rail', slot, side*x, 0, DECK+height-.041, width, 2*half, .082, .004)
        width, length, top, bevel = DRAIN_BAR
        for i in range(count):
            y = (2*i+1-count)*half/count
            deck.box('Drain', 'grate', side*DRAIN_CENTER, y, DECK+top-.041,
                     length, width, .082, bevel)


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


# The transverse hatch uses the same rolled cheek as the crossing.
# A second jamb here would mask the damaged door from the approach.
ASSEMBLIES = [
    ('PassagePress', approach_deck),
    ('PassageFork', lambda p: approach_deck(p, fork=True)),
    ('PassageBlind', lambda p: backstop(p, passage=True)),
    ('PassageFeed', feed), ('PassageKeeper', keeper),
    ('FailedTurn', failed_turn), ('EmergencyThroat', lambda p: vestibule(p, duel=True)),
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
