"""Editable Republic passage assemblies. +X follows the deck, +Y faces inboard."""

import sys
from itertools import pairwise
from math import cos, pi, sin
from pathlib import Path

from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_conductor import conductor
from blender_export import export
from blender_headwall import Section
from blender_openings import sweep
from blender_props import hatch
from blender_republic import library, service_port
from runs import PITCH, PORT_DIVIDER

HALF = PITCH / 2
DECK = -1.267
SHOULDER = 2.59

# Shared by the straight deck, T backing strip and elliptical corner.
DRAIN_CENTER = 2.346
DRAIN_PITCH = PITCH / 44
DRAIN_BAR = (0.059, 0.282, -0.009, 0.003)  # width, span, top, bevel
DRAIN_RAILS = (
    (DRAIN_CENTER, 0.406, -0.029, 'iron'),
    (2.18, 0.055, -0.006, 'alloy'),
    (2.51, 0.055, -0.006, 'alloy'),
)


def outline(w, h, r, x=0, z=0):
    return [
        (x + sx * (w / 2 - r) + r * cos(a), z + sz * (h / 2 - r) + r * sin(a))
        for i, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
        for a in (i * pi / 2 + j * pi / 8 for j in range(5))
    ]


def tube(s, name, mat, points, radius, sides=12):
    """Swept pipe with closed ferrules. Runs advance along the deck."""
    verts, faces = [], []
    path = list(map(Vector, points))
    for i, point in enumerate(path):
        along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        u = along.cross(Vector((0, 0, 1))).normalized()
        v = along.cross(u)
        for j in range(sides):
            angle = 2 * pi * j / sides
            verts.append(point + radius * (cos(angle) * u + sin(angle) * v))
            a, b = i * sides + j, i * sides + (j + 1) % sides
            if i:
                faces.append((a - sides, b - sides, b, a))
    faces.extend([tuple(range(sides)), tuple(range(len(verts) - sides, len(verts)))])
    return s.solid(name, mat, verts, faces, 0)


def roll(top, t, depth=0):
    """Point on the liner. Positive depth is towards the aisle."""
    a = t * pi / 2
    z, radius = (0.51, 1.16) if top else (-0.14, -1.127)
    return (-SHOULDER - (2.29 - depth) * sin(a), z + (radius - depth * (1 if top else -1)) * cos(a))


def skin(s, name, mat, x, width, top, lo, hi, front, thickness, edge=0.006):
    steps = max(2, round((hi - lo) * 16))
    ts = [lo + (hi - lo) * i / steps for i in range(steps + 1)]
    contour = [roll(top, t, front) for t in ts]
    contour += [roll(top, t, front - thickness) for t in reversed(ts)]
    return s.profile(name, mat, contour, x - width / 2, x + width / 2, edge, across=True)


def pad(parent, label, top, t, x, depth):
    y, z = roll(top, t, depth)
    a = t * pi / 2
    # A tangent frame keeps latches, cages and screws rigid on a curved skin.
    dy = -2.29 * cos(a)
    dz = (-1.16 if top else 1.127) * sin(a)
    from math import atan2, degrees

    return Section(parent, label, (x, y, z), degrees(atan2(dy if top else -dy, abs(dz))))


def cassette(parent, x, top, variant, *, hinge=None):
    p = pad(parent, 'Inspection door', top, 0.547, x, 0.027)
    if hinge is not None:
        p.frame = hinge @ p.frame
    # A shallow die casting with two glove-operated quarter-turns.
    p.profile('Inset foot', 'iron', outline(0.755, 0.448, 0.089), -0.033, 0.013, 0.007)
    p.rim(
        'Pressed seal',
        'seal',
        outline(0.738, 0.429, 0.081),
        outline(0.674, 0.375, 0.064),
        0.01,
        0.023,
        0.003,
    )
    p.profile('Lift panel', 'locker' if top else 'kick', outline(0.661, 0.36, 0.06), 0.008, 0.033, 0.009)
    if variant:
        for i in range(5):
            p.box('Return slot', 'seal', -0.168 + i * 0.084, 0.034, 0, 0.044, 0.008, 0.194, 0.003)
            p.box('Blade', 'grate', -0.158 + i * 0.084, 0.04, 0.005, 0.012, 0.009, 0.17, 0.002)
    else:
        p.box('Recess', 'belt', 0, 0.033, 0.025, 0.317, 0.012, 0.095, 0.005)
        p.box('Finger pull', 'rim', 0, 0.052, 0.044, 0.285, 0.04, 0.029, 0.007)
        p.box('Index', 'oxide', -0.114, 0.036, -0.077, 0.097, 0.007, 0.015, 0.002)
    for sign in (-1, 1):
        p.knob('Catch', 'iron', sign * 0.264, 0.029, 0, 0.034, 0.011, 12)
        p.box('Key', 'rim', sign * 0.264, 0.044, 0, 0.037, 0.009, 0.011, 0.002)


def waist(parent, blank=False, width=PITCH, *, outage=False):
    p = Section(parent, 'Armoured light belt')
    box = p.box
    box('Cable plenum', 'seal', 0, -4.981, 0.186, width, 0.185, 0.739, 0.012)
    box('Rub rail', 'oxide', 0, -4.835, -0.009, width, 0.11, 0.306, 0.012)
    box('Paint band', 'ruby', 0, -4.764, -0.016, width - 0.012, 0.062, 0.219, 0.014)
    for z in (-0.142, 0.115, 0.481):
        box('Drip rail', 'iron', 0, -4.8, z, width, 0.205, 0.052, 0.008)
        box('Polished edge', 'rim', 0, -4.693, z, width - 0.02, 0.026, 0.018, 0.004)
    for i in range(round(4 * width / PITCH)):
        x = (i + 0.5) * PITCH / 4 - width / 2
        lit = not outage and (not blank or i in (0, 3))
        box('Socket', 'alloy', x, -4.831, 0.297, PITCH / 4 - 0.016, 0.116, 0.313, 0.016)
        box('Gasket', 'seal', x, -4.763, 0.297, PITCH / 4 - 0.061, 0.049, 0.271, 0.013)
        box('Lens', 'white' if lit else 'belt', x, -4.729, 0.297, PITCH / 4 - 0.105, 0.035, 0.209, 0.012)
        if not lit:
            for j in (-1, 0, 1):
                box('Idle filament', 'grate', x, -4.707, 0.3 + j * 0.049, 1.012, 0.011, 0.009, 0.002)
        box('Hood', 'iron', x, -4.682, 0.441, PITCH / 4 - 0.004, 0.185, 0.044, 0.009)


def pocket(parent, width=PITCH, *, lower_only=False, outage=False, opened=False, centre_rib=False, feed_bay=None):
    s = Section(parent, 'Liner panels')
    for top in (False,) if lower_only else (False, True):
        if opened:
            skin(s, 'Inner hull', 'belt', 0, width, top, 0.19, 0.76, -0.308, 0.048)
            for a, b in ((0, 0.201), (0.747, 1.014)):
                skin(s, 'Edge return', 'seal', 0, width, top, a, b, -0.032, 0.31)
        else:
            skin(s, 'Shadow return', 'seal', 0, width, top, 0, 1.014, -0.032, 0.102)
        for i in range(round(4 * width / PITCH)):
            x = (i + 0.5) * PITCH / 4 - width / 2
            missing = opened and i in (1, 2)
            for a, b, mat in [
                (0.003, 0.196, 'kick' if not top else 'pearl'),
                (0.201, 0.747, 'hull'),
                (0.752, 0.99, 'kick' if not top else 'locker'),
            ]:
                if not (missing and mat == 'hull'):
                    skin(s, 'Removable liner', mat, x, PITCH / 4 - 0.013, top, a, b, 0, 0.055, 0.01)
            skin(
                s,
                'Inspection strip',
                'alloy',
                x,
                PITCH / 4 - 0.026,
                top,
                0.154,
                0.169,
                0.009,
                0.018,
                0.003,
            )
            if missing:
                continue
            if not top and i == feed_bay:
                continue
            if (top and not centre_rib) or i in (0, 3):
                cassette(parent, x, top, i % 2 == 1)
            for offset in (-0.44, 0.44):
                skin(s, 'Dog', 'iron', x + offset, 0.067, top, 0.719, 0.744, 0.014, 0.018, 0.003)
    waist(parent, blank=opened, width=width, outage=outage)


def portlights(parent):
    """Leave the stock viewports, rebates and glazing exposed to the starfield."""
    pocket(parent, lower_only=True)
    s = Section(parent, 'Window reveal')
    box = s.box
    # Each half terminates against the sides of the frame. Keep the
    # pressure web behind the hoop so the lamp housing remains visible.
    contour = [(-5.115,.51),(-4.79,.51),(-4.61,1.01),(-4.12,1.35),
               (-3.46,1.65),(-4.25,1.65),(-4.78,1.25),(-5.115,.82)]
    s.profile('Rib seal', 'seal', contour, -.281, .281, .009, across=True)
    box('Header', 'iron', 0, -3.301, 1.775, PITCH, 1.592, 0.25, 0.017)
    for side in (-1, 1):
        width = HALF - .244
        x = side * (HALF - width/2)
        box('Sill', 'hull', x, -4.576, .513, width, .556, .121, .013)
        box('Cabin trim', 'alloy', x, -4.293, .471, width, .056, .141, .011)
        box('Latch strip', 'iron', x, -4.252, .512, width, .044, .073, .007)
        box('Sill return', 'belt', x, -4.362, .576, width, .197, .037, .005)
        box('End cap', 'belt', side*.279, -4.482, .501, .073, .519, .192, .009)
        box('Lintel', 'pearl', x, -3.022, 1.65, width, 1.029, .183, .011)
        box('Cover', 'hull', x, -3.136, 1.575, width-.012, .654, .072, .014)
        box('Glazing stop', 'seal', x, -3.838, 1.583, width, .813, .168, .009)
        for sign in (-1, 1):
            vent = side * (PORT_DIVIDER + sign*.536)
            box('Vent', 'seal', vent, -3.116, 1.539, .684, .193, .022, .003)
            for i in range(-3,4):
                box('Louvre', 'alloy', vent+.086*i, -3.116, 1.532, .039, .175, .019, .002)


def ring(parent, *, recessed=False):
    """The frame is continuous through the deck trough, shoulder and upper beam."""
    s = Section(parent, 'Pressure frame')
    for top in (False, True):
        for name, slot, w, depth, gauge in [
            ('Isolation strip', 'seal', 0.483, 0.039, 0.089),
            ('Enamel flange', 'ruby', 0.443, 0.109, 0.081),
            ('Carrying hoop', 'arch', 0.301, 0.169, 0.079),
        ]:
            skin(s, name, slot, 0, w, top, 0, 1.012, depth, gauge, 0.013)
        for x in (-0.185, 0.185):
            skin(s, 'Edge bead', 'rim', x, 0.017, top, 0.007, 0.985, 0.121, 0.021, 0.003)
        skin(s, 'Riser', 'oxide', 0, 0.177, top, 0.03, 0.953, 0.178, 0.026, 0.006)
        for t in (0.196, 0.76):
            skin(s, 'Cross clip', 'iron', 0, 0.335, top, t, t + 0.025, 0.197, 0.047, 0.004)

    # Original diamond light, recessed behind two staggered bezels.
    def diamond(w, h):
        return [
            (w * a, 0.187 + h * b)
            for a, b in [
                (-1, -0.48),
                (-0.4, -1),
                (0.4, -1),
                (1, -0.48),
                (1, 0.48),
                (0.4, 1),
                (-0.4, 1),
                (-1, 0.48),
            ]
        ]

    for i, (mat, w, h, y) in enumerate(
        [
            ('oxide', 0.298, 0.604, -4.61),
            ('ruby', 0.274, 0.551, -4.562),
            ('rim', 0.195, 0.465, -4.548),
            ('seal', 0.176, 0.445, -4.532),
        ]
    ):
        s.profile('Cast housing', mat, diamond(w, h), -4.76 if not i else y - 0.053, y, 0.012)
    s.profile('Face', 'lens', diamond(0.143, 0.39), -4.545, -4.518, 0.008)
    for x in (-0.238, 0.238):
        for z in (-0.016, 0.389):
            s.bolt(x, -4.565, z)
    for z in (-0.10, 0.47):
        s.box('Guard', 'iron', 0, -4.502, z, 0.324, 0.028, 0.016, 0.003)
    for d in (-1, 1):
        s.box('Cheek', 'belt', d * 0.159, -4.553, 0.186, 0.027, 0.127, 0.667, 0.005)
    # Terminate each curved member into a flat shoe.
    for z, side in ((DECK, 1), (1.67, -1)):
        # The narrow shoulder leaves the aisle end of the bottom latch flush
        # with the grating. The upper shoe still meets the same head stay.
        inset = 0.072 if recessed and side == 1 else 0
        s.box('Load shoe', 'iron', 0, -2.653 - inset, z + side * 0.108, 0.522, 0.483, 0.242, 0.024)
        s.box('Latch cover', 'ruby', 0, -2.467 - inset, z + side * 0.128, 0.398, 0.196, 0.219, 0.014)
        for x in (-0.134, 0.134):
            s.bolt(x, -2.372 - inset, z + side * 0.118)
    s.box('Head stay', 'oxide', 0, -2.17, 1.636, 0.178, 0.533, 0.093, 0.007)
    s.box('Upright', 'iron', 0, -1.924, 1.776, 0.135, 0.093, 0.32, 0.008)


def raceway(parent, *, outage=False):
    """Service spine with overlapping stays and open coolant galleries."""
    s = Section(parent, 'Overhead')
    box = s.box
    box('Backplane', 'seal', 0, 0, 2.302, PITCH, 5.356, 0.145)
    for sign in (-1, 1):

        def run(name, mat, y, z, w, h, sign=sign):
            box(name, mat, 0, sign * y, z, PITCH, w, h, 0.009)

        run('Box girder', 'iron', 2.608, 1.983, 0.278, 0.719)
        run('Soffit', 'pearl', 2.488, 1.847, 0.27, 0.357)
        run('Cable chase', 'iron', 1.398, 2.055, 0.195, 0.439)
        run('Landing', 'pearl', 1.366, 1.821, 0.205, 0.15)
        run('Lower rail', 'alloy', 1.366, 1.742, 0.135, 0.032)
        run('Light trap', 'seal', 1.109, 1.953, 0.316, 0.113)
        run('Inside edge', 'iron', 0.926, 1.985, 0.114, 0.225)
        for i in range(4):
            x = (i - 1.5) * PITCH / 4
            box('Skirt', 'locker', x, sign * 2.631, 1.626, PITCH / 4 - 0.016, 0.314, 0.128, 0.012)
            box('Lens', 'belt' if outage else 'slat', x, sign * 1.112, 1.886,
                PITCH / 4 - 0.046, 0.176, 0.031, 0.009)
            box('Separator', 'rim', x, sign * 1.112, 1.852, 0.024, 0.243, 0.041, 0.003)
        for _j, (y, z, r, mat) in enumerate(
            [
                (1.642, 2.032, 0.085, 'belt'),
                (1.897, 2.081, 0.115, 'alloy'),
                (2.157, 2.014, 0.053, 'band'),
                (2.275, 2.014, 0.042, 'iron'),
            ]
        ):
            y *= sign
            tube(s, 'Insulated return', mat, [(-HALF, y, z), (HALF, y, z)], r, 20)
            for x in (-1.42, 1.42):
                tube(s, 'Swage', 'iron', [(x - 0.066, y, z), (x + 0.066, y, z)], r + 0.017, 20)
                tube(s, 'Crimp', 'rim', [(x - 0.017, y, z), (x + 0.017, y, z)], r + 0.024, 20)
        for x in (-1.42, 0, 1.42):
            box('Channel support', 'iron', x, sign * 1.924, 1.911, 0.087, 0.938, 0.087, 0.009)
        for x in (-1.42, 1.42):
            box('Pier', 'oxide', x, sign * 2.608, 1.584, 0.127, 0.379, 0.057, 0.007)
    for x in (-1.572, 1.572):
        box('Shouldered cover', 'ruby', x, 0, 1.999, 1.528, 1.831, 0.171, 0.026)
        for y in (-0.74, 0.74):
            box('Witness line', 'oxide', x, y, 1.914, 1.324, 0.026, 0.014, 0.004)
        for y in (-0.612, 0.612):
            for dx in (-0.492, 0.492):
                box('Over-centre catch', 'belt', x + dx, y, 1.909, 0.163, 0.066, 0.021, 0.005)
    box('Intake', 'belt', 0, 0, 2.156, 1.574, 1.827, 0.192, 0.01)
    for j in range(16):
        box('Turning vane', 'iron', (j - 7.5) * 0.091, 0, 2.02, 0.034, 1.728, 0.153, 0.005)
    for x in (-0.754, 0.754):
        box('Clamp', 'rim', x, 0, 1.944, 0.078, 1.886, 0.112, 0.008)


def deck(parent):
    """Walkable deck with flush inspection tracks and a buried cable trench."""
    s = Section(parent, 'Deck')

    def plate(name, slot, x, y, w, h, depth=0, edge=0.006):
        s.box(name, slot, x, y, DECK + depth - 0.041, w, h, 0.082, edge)

    plate('Deck support', 'seal', 0, 0, PITCH, 5.34, -0.038, 0)
    for sign in (-1, 1):
        for y, width, top, slot in DRAIN_RAILS:
            plate('Drain rail', slot, 0, sign * y, PITCH, width, top)
        for i in range(44):
            plate('Drain', 'grate', (i - 21.5) * DRAIN_PITCH, sign * DRAIN_CENTER, *DRAIN_BAR)
        for j in range(2):
            x = (j - 0.5) * HALF
            plate('Tread', 'walk', x, sign * 0.612, HALF - 0.014, 1.209)
            plate('Load strip', 'border', x, sign * 1.681, HALF - 0.014, 0.899, -0.001)
            for dx in (-1.07, 1.07):
                for y in (0.093, 1.11):
                    plate('Lock', 'iron', x + dx, sign * y, 0.084, 0.042, 0.002, 0.002)
                    plate('Pin', 'rim', x + dx, sign * y, 0.019, 0.03, 0.004, 0.001)
            for k in range(8):
                plate('Grip', 'grate', x + (k - 3.5) * 0.112, sign * 1.928, 0.069, 0.181, 0.002, 0.003)
            for dx in (-0.858, 0.858):
                plate('Flush lift', 'iron', x + dx, sign * 1.45, 0.215, 0.063, 0.0015, 0.003)
                plate('Hand slot', 'seal', x + dx, sign * 1.45, 0.138, 0.031, 0.0035, 0.002)
            for dx in (-1.015, 1.015):
                for y in (1.295, 2.04):
                    plate('Latch', 'access', x + dx, sign * y, 0.085, 0.033, 0.002, 0.002)
            plate('Edge paint', 'oxide', x, sign * 2.101, HALF - 0.035, 0.041, 0.001, 0.001)


def lifted(parent, x, top, angle):
    """Rotate one complete factory pressing about its retained inboard edge."""
    y, z = roll(top, 0.201)
    pivot = Matrix.Translation((0, y, z))
    hinge = pivot @ Matrix.Rotation(angle * pi / 180, 4, 'X') @ pivot.inverted()
    s = Section(parent, 'Released liner')
    s.frame = hinge
    skin(s, 'Removable liner', 'hull', x, PITCH / 4 - 0.013, top, 0.201, 0.747, 0, 0.055, 0.01)
    if top:
        cassette(parent, x, top, x < 0, hinge=hinge)
    for sign in (-1, 1):
        dx = x + sign * 0.44
        skin(s, 'Dog', 'iron', dx, 0.067, top, 0.719, 0.744, 0.014, 0.018, 0.003)
        skin(s, 'Folded return', 'alloy', dx, 0.037, top, 0.22, 0.713, -0.052, 0.041)
        tube(s, 'Hinge barrel', 'iron', [(dx - 0.085, y, z), (dx + 0.085, y, z)], 0.03)


def breach(parent, steam=False):
    """Two missing pressings expose the services between the liner and pressure hull."""
    pocket(parent, opened=True)
    s = Section(parent, 'Recessed services')
    for top in (False, True):
        for side in (-1, 1):
            x = side * PITCH / 4
            skin(s, 'Panel landing', 'iron', x, 0.075, top, 0.201, 0.747, -0.056, 0.052)
            skin(s, 'Channel', 'oxide', x, 0.038, top, 0.201, 0.747, -0.046, 0.012)
        for a in (0.201, 0.716):
            skin(s, 'Coaming', 'iron', 0, HALF, top, a, a + 0.031, -0.056, 0.26)
            skin(s, 'Lip', 'rim', 0, HALF, top, a, a + 0.008, -0.045, 0.021, 0.002)
        for x in (-0.89, 0, 0.89):
            skin(s, 'Saddle web', 'iron', x, 0.086, top, 0.232, 0.716, -0.262, 0.064)

        # Through lines continue under the neighbouring pressings. Their
        # clamps and saddles must also fit behind a closed replacement.
        for i, t in enumerate((0.337, 0.477, 0.615)):
            y, z = roll(top, t, -0.19)
            radius = (0.029, 0.042, 0.024)[i] if top else (0.05, 0.039, 0.052)[i]
            slot = ('seal', 'oxide', 'belt')[i] if top else ('iron', 'band', 'alloy')[i]
            tube(s, 'Through line', slot, [(-1.51, y, z), (1.51, y, z)], radius, 16)
            for x in (-0.89, 0, 0.89):
                skin(s, 'Saddle', 'iron', x, 0.077, top, t - 0.022, t + 0.022, -0.19, 0.089)
                for d, w, extra, mat in (
                    (0, 0.113, 0.012, 'seal'), (0, 0.061, 0.022, 'access'),
                    (-0.044, 0.013, 0.017, 'rim'), (0.044, 0.013, 0.017, 'rim'),
                    (0.121, 0.039, 0.003, 'enamel' if i == 1 else 'bone'),
                ):
                    tube(s, 'Ferrule', mat, [(x + d + e * w / 2, y, z) for e in (-1, 1)],
                         radius + extra, 16)
        # A shielded work strip sits inside the rebate and washes the lines.
        p = pad(parent, 'Service light', top, 0.688, 0, -0.137)
        p.box('Hood', 'iron', 0, -0.062, 0, 2.22, 0.187, 0.105, 0.011)
        p.box('Lens', 'read', 0, 0.034, 0, 2.101, 0.022, 0.047, 0.005)
        for i in range(-4, 5):
            p.box('Guard', 'belt', i * 0.231, 0.043, 0, 0.014, 0.026, 0.077, 0.003)
    lifted(parent, (1 if steam else -1) * PITCH / 8, True, 12 if steam else 7)


def sprung_leaf(parent, x, width, path, *, cells=10, cut=0):
    """Bent sandwich panel. Follow the same arc with both skins and the service ribs."""
    s = Section(parent, 'Released liner', (x, 0, 0))
    line = [Vector(p) for p in path]
    arc = [0.0]
    for a, b in pairwise(line):
        arc.append(arc[-1] + (b - a).length)
    normals = []
    for i in range(len(line)):
        along = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        normals.append(Vector((-along.y, along.x)))

    def leaf(name, mat, w, offset, gauge, dx=0):
        outer = [p + n * offset for p, n in zip(line, normals, strict=True)]
        inner = [p + n * (offset - gauge) for p, n in zip(line, normals, strict=True)]
        # Independent quads keep the paint attached around the bend. A single
        # n-gon across the crown would fill the space under the peel.
        verts = [(u, *p) for a, b in zip(outer, inner, strict=True)
                 for p in (a, b) for u in (dx - w / 2, dx + w / 2)]
        faces = [(0, 1, 3, 2)]
        for j in range(0, len(verts) - 4, 4):
            for a, b in ((0, 1), (1, 3), (3, 2), (2, 0)):
                faces.append((j + a, j + b, j + b + 4, j + a + 4))
        faces.append(tuple(len(verts) - i for i in (4, 3, 1, 2)))
        obj = s.solid(name, mat, verts, faces, 0.003)
        if mat == 'spall':
            mesh = obj.data
            uv = mesh.uv_layers.active.data
            for loop in mesh.loops:
                row, side = divmod(loop.vertex_index, 4)
                # The short remnant has lost the leading part of its stamping.
                t = cut + (1 - cut) * arc[row] / arc[-1]
                uv[loop.index].uv = (0.009 + 0.982 * (side % 2), 0.009 + 0.982 * t)

    leaf('Pressed face', 'spall', width, 0, 0.018)
    leaf('Exposed rim', 'rim', width - 0.007, -0.017, 0.009)
    leaf('Back sheet', 'kick', width - 0.016, -0.094, 0.013)
    span = width - 0.045
    for i in range(cells + 1):
        leaf('Cooling cell', 'iron', 0.014, -0.025, 0.071, span * (i / cells - 0.5))
    # Recessed core stops short of the open edge.
    end = line[-1] - 0.095 * (line[-1] - line[-2]).normalized() - normals[-1] * 0.060
    angle = normals[-1].angle_signed(Vector((0, 1)))
    cap = Section(parent, 'Cell stop', (x, *end), angle * 180 / pi)
    cap.box('Insulator', 'seal', 0, 0, 0, span, 0.022, 0.069, 0.002)


def torn(parent, steam=False):
    """One bowed inspection bay and a folded remnant at the adjacent break."""
    side = 1 if steam else -1
    lifted(parent, side * PITCH / 8, False, -17 if steam else -10)
    # The short edge follows the normal roll before buckling at the tear.
    s = Section(parent, 'Sheared liner')
    x = -side * PITCH / 8
    skin(s, 'Fixed end', 'hull', x, PITCH / 4 - 0.013, False, 0.201, 0.273, 0, 0.055)
    rows = []
    for i, stop in enumerate((0.316, 0.29, 0.313, 0.306, 0.379, 0.354, 0.363, 0.328, 0.344)):
        dx = x + (i / 8 - 0.5) * (PITCH / 4 - 0.013)
        lift = (stop - 0.27) * 0.97
        rows.append([(dx, *roll(False, t, d)) for t, d in
                     ((0.272, 0), (stop, lift), (stop, lift - 0.055), (0.272, -0.055))])
    sweep(s, 'Creased plate', 'hull', rows, 0.004)


def collar(parent):
    """Reinforce one side of the stock hatch without entering the opening."""
    s = Section(parent, 'Threshold')
    # In local coordinates this is the west end of a span.
    s.frame @= Matrix.Rotation(-pi / 2, 4, 'Z')
    for sign in (-1, 1):
        # The closure extends behind the end frame and overlaps the liner.
        # The opening and the moving door have their own original end return.
        def wing(coords, sign=sign):
            return [(x * sign, z) for x, z in coords]

        s.box('Seal pan', 'belt', sign * 3.854, 0.026, 0.3, 2.578, 0.107, 3.392, 0.009)
        s.profile(
            'Wing',
            'locker',
            wing([(2.83, -1.235), (4.96, -1.235), (4.96, 1.767), (2.84, 1.767)]),
            0.077,
            0.122,
            0.01,
        )
        s.profile(
            'Quarter',
            'ruby',
            wing([(3.16, 0.108), (4.988, 0.108), (4.98, -0.66), (3.94, -1.10), (3.16, -1.086)]),
            0.118,
            0.144,
            0.007,
        )
        s.profile(
            'Return',
            'ruby',
            wing([(3.47, 1.26), (3.47, 0.557), (4.528, 0.557), (4.302, 0.867), (3.86, 1.181)]),
            0.117,
            0.151,
            0.014,
        )
        s.box('Breaker cover', 'hull', sign * 4.407, 0.131, 0.13, 0.396, 0.135, 0.842, 0.028)
        x = sign * 3.09
        s.box('Reinforcing socket', 'iron', x, 0.098, 0.203, 0.552, 0.24, 1.976, 0.053)
        s.box('Painted stile', 'pearl', x, 0.191, 0.211, 0.469, 0.193, 1.853, 0.051)
        s.box('Reveal', 'seal', x, 0.285, 0.241, 0.233, 0.053, 1.446, 0.022)
        s.box('Guide', 'read', x, 0.312, 0.674, 0.122, 0.028, 0.405, 0.011)
        for i in range(7):
            s.box('Grate', 'alloy', x, 0.327, i * 0.056 - 0.034, 0.173, 0.026, 0.024, 0.004)
        s.box('Foot', 'ruby', x, 0.208, -0.497, 0.577, 0.241, 0.389, 0.027)
        for z in (-0.563, -0.425):
            s.bolt(x, 0.33, z)
        for top in (False, True):
            skin_x = sign * 2.668
            s.box('Return', 'iron', skin_x, 0.107, 1.281 if top else -0.936, 0.267, 0.21, 0.508, 0.026)
    s.box('Overdoor', 'seal', 0, 0.074, 1.924, 5.57, 0.268, 0.635, 0.01)
    s.box('Head', 'oxide', 0, 0.196, 1.743, 5.164, 0.192, 0.397, 0.018)
    s.box('Closing lip', 'rim', 0, 0.266, 1.541, 5.123, 0.192, 0.036, 0.008)
    service_port(parent, (0.163, -3.856, 0.068), -pi / 2)


def pressure_seal(parent, *, short_stops=False):
    """Roll a segmented pressure ring around the two full-width sliding hatches."""
    s = Section(parent, 'Hatch face')
    s.frame @= Matrix.Rotation(-pi / 2, 4, 'Z')
    for side in (-1, 1):
        def arc(name, mat, inner, outer, back, front, lo, hi, edge, side=side):
            count = max(3, round((hi - lo) * 21))
            rows = []
            for i in range(count + 1):
                a = lo + (hi - lo) * i / count
                rows.append([(side * (1.045 + r * cos(a)), y, .096 + r * sin(a))
                             for r, y in ((inner, back), (outer, back), (outer, front), (inner, front))])
            sweep(s, name, mat, rows, edge, lens=mat == 'guide')

        # A recessed seal behind a luminous return. Expose the inner edge
        # of each lens to the opening so it stays visible at grazing angles.
        # The pod aisle runs up to the wall on the port side. Shorten the
        # ends of the arc and stops together to clear the boarding route.
        end = 1.089 if short_stops else 1.14
        arc('Inner gasket', 'seal', 1.391, 1.486, -.097, .067, .001-end, end-.001, .009)
        arc('Wear ring', 'rim', 1.389, 1.43, .061, .132, -end, end, .007)
        arc('Cast carrier', 'iron', 1.427, 1.672, -.045, .133, -.951, .951, .014)
        arc('Outer bead', 'ruby', 1.648, 1.718, .034, .161, -.877, .877, .009)
        arc('Reflector', 'pearl', 1.416, 1.555, .088, .172, -1.03, 1.03, .009)
        for i in range(-3, 4):
            a = i * .268
            arc('Shoe', 'hull', 1.541, 1.638, .128, .189, a-.128, a+.128, .011)
            for offset in (-.079, .079):
                t = a + offset
                s.bolt(side * (1.045 + 1.594 * cos(t)), .19, .096 + 1.594 * sin(t))
        for a in (-.75, -.25, .25, .75):
            arc('Guide lens', 'guide', 1.413, 1.537, .154, .204, a-.244, a+.244, .008)
        for a in (-1., -.5, 0., .5, 1.):
            arc('Lens keeper', 'alloy', 1.403, 1.548, .143, .212, a-.008, a+.008, .003)
        for sign in (-1, 1):
            s.box('Arc stop', 'iron', side * 1.85, .067, .096 + sign * 1.315,
                  .362 if short_stops else .529, .193, .159, .02)
            s.box('Clip', 'alloy', side * 1.857, .17, .096 + sign * 1.315,
                  .269, .046, .102, .013)
        s.box('Marker bed', 'iron', side * 1.79, .258, -1.264, .256, .201, .035, .006)
        for i in (-1, 0, 1):
            s.box('Marker', 'lamp', side * 1.79 + i * .071, .258, -1.242,
                  .034, .135, .014, .003)
    s.box('Header gasket', 'seal', 0, .053, 1.483, 3.428, .264, .094, .012)
    s.box('Lintel strip', 'alloy', 0, .178, 1.483, 3.218, .052, .047, .006)
    for y in (.167, .347):
        s.box('Roller guide', 'rim', 0, y, -1.263, 3.26, .039, .027, .004)


def signal(parent):
    """Caged beacon suspended from the two longitudinal light rails."""
    s = Section(parent, 'Recirculation trip')
    for sign in (-1, 1):
        s.box('Cable sleeve', 'belt', 0, sign * 0.678, 1.749, 0.127, 1.39, 0.096, 0.015)
        s.box('Saddle', 'iron', 0, sign * 1.345, 1.728, 0.343, 0.251, 0.143, 0.02)
    y = 0
    s.box('Carrier', 'iron', 0, y, 1.713, 0.372, 0.409, 0.166, 0.017)
    for side in (-1, 1):
        s.box('Clamp', 'alloy', 0, side * 0.271, 1.75, 0.169, 0.064, 0.147, 0.009)
    # The long face follows the transverse support, visible on approach.
    s.frame @= Matrix.Rotation(pi / 2, 4, 'Z')
    s.box('Beacon pan', 'iron', 0, y, 1.619, 0.797, 0.357, 0.143, 0.024)
    s.box('Ceramic', 'hull', 0, y, 1.555, 0.705, 0.294, 0.066, 0.009)
    s.box('Red glass', 'alarm', 0, y, 1.469, 0.549, 0.217, 0.157, 0.033)
    for i in range(7):
        x = (i - 3) * 0.088
        for dy in (-0.117, 0.117):
            s.box('Guard', 'iron', x, y + dy, 1.455, 0.013, 0.016, 0.179, 0.004)
        s.box('Bridge', 'iron', x, y, 1.37, 0.013, 0.247, 0.013, 0.004)


ASSEMBLIES = [
    ('PassageWall', pocket),
    ('PassageHalf', lambda p: pocket(p, HALF)),
    ('PassagePorts', portlights),
    ('PassageSignal', signal),
    ('PassageFrame', ring),
    ('PassageRecessedFrame', lambda p: ring(p, recessed=True)),
    ('PassageKeel', raceway),
    ('PassageDeck', deck),
    ('PassageBreach', breach),
    ('PassagePeel', torn),
    ('PassageSteam', lambda p: breach(p, steam=True)),
    ('PassageSplit', lambda p: torn(p, steam=True)),
    ('PassageSill', collar),
    ('PassageSeal', pressure_seal),
]

FIXTURES = [('PassageHatch', hatch), ('PassageConductor', conductor)]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Passage.blend', ASSEMBLIES + FIXTURES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Use a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.116)
    import bpy

    for name, _ in FIXTURES:
        for group in bpy.data.collections[name].children:
            export(dest / (group.name + '.npz'), group.name)
