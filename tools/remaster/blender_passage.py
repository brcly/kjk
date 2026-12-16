"""Editable Republic passage assemblies. +X follows the deck, +Y faces inboard."""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_republic import library, service_port

PITCH = 4.708
HALF = PITCH / 2
DECK = -1.267
SHOULDER = 2.59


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


def cassette(parent, x, top, variant):
    p = pad(parent, 'Inspection door', top, 0.547, x, 0.027)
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


def waist(parent, blank=False, width=PITCH):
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
        lit = not blank or i in (0, 3)
        box('Socket', 'alloy', x, -4.831, 0.297, PITCH / 4 - 0.016, 0.116, 0.313, 0.016)
        box('Gasket', 'seal', x, -4.763, 0.297, PITCH / 4 - 0.061, 0.049, 0.271, 0.013)
        box('Lens', 'white' if lit else 'belt', x, -4.729, 0.297, PITCH / 4 - 0.105, 0.035, 0.209, 0.012)
        if not lit:
            for j in (-1, 0, 1):
                box('Idle filament', 'grate', x, -4.707, 0.3 + j * 0.049, 1.012, 0.011, 0.009, 0.002)
        box('Hood', 'iron', x, -4.682, 0.441, PITCH / 4 - 0.004, 0.185, 0.044, 0.009)


def pocket(parent, width=PITCH, *, lower_only=False):
    s = Section(parent, 'Liner panels')
    for top in (False,) if lower_only else (False, True):
        skin(s, 'Shadow return', 'seal', 0, width, top, 0, 1.014, -0.032, 0.102)
        for i in range(round(4 * width / PITCH)):
            x = (i + 0.5) * PITCH / 4 - width / 2
            for a, b, mat in [
                (0.003, 0.196, 'kick' if not top else 'pearl'),
                (0.201, 0.747, 'hull'),
                (0.752, 0.99, 'kick' if not top else 'locker'),
            ]:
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
            if top or i in (0, 3):
                cassette(parent, x, top, i % 2 == 1)
            for offset in (-0.44, 0.44):
                skin(s, 'Dog', 'iron', x + offset, 0.067, top, 0.719, 0.744, 0.014, 0.018, 0.003)
    waist(parent, width=width)


def portlights(parent):
    """Leave the stock viewports, rebates and glazing exposed to the starfield."""
    pocket(parent, lower_only=True)
    s = Section(parent, 'Window reveal')
    box = s.box
    box('Sill', 'hull', 0, -4.576, 0.513, PITCH, 0.556, 0.121, 0.013)
    box('Cabin trim', 'alloy', 0, -4.293, 0.471, PITCH, 0.056, 0.141, 0.011)
    box('Latch strip', 'iron', 0, -4.252, 0.512, PITCH - 0.025, 0.044, 0.073, 0.007)
    box('Header', 'iron', 0, -3.301, 1.775, PITCH, 1.592, 0.25, 0.017)
    box('Lintel', 'pearl', 0, -3.022, 1.65, PITCH, 1.029, 0.183, 0.011)
    for x in (-1.177, 1.177):
        box('Cover', 'hull', x, -3.136, 1.575, HALF - 0.033, 0.654, 0.072, 0.014)
        box('Vent', 'seal', x, -3.116, 1.539, 1.002, 0.193, 0.022, 0.003)
        for i in range(11):
            box('Louvre', 'alloy', x + 0.086 * (i - 5), -3.116, 1.532, 0.039, 0.175, 0.019, 0.002)
        box('Sill return', 'belt', x, -4.362, 0.576, HALF - 0.028, 0.197, 0.037, 0.005)
        for sign in (-1, 1):
            xx = x + sign * 0.968
            box('Clip', 'rim', xx, -4.262, 0.565, 0.118, 0.18, 0.065, 0.009)
            box('Notch', 'seal', xx, -4.18, 0.561, 0.065, 0.038, 0.037, 0.006)


def ring(parent):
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
        s.box('Load shoe', 'iron', 0, -2.653, z + side * 0.108, 0.522, 0.483, 0.242, 0.024)
        s.box('Latch cover', 'ruby', 0, -2.467, z + side * 0.128, 0.398, 0.196, 0.219, 0.014)
        for x in (-0.134, 0.134):
            s.bolt(x, -2.372, z + side * 0.118)
    s.box('Head stay', 'oxide', 0, -2.17, 1.636, 0.178, 0.533, 0.093, 0.007)
    s.box('Upright', 'iron', 0, -1.924, 1.776, 0.135, 0.093, 0.32, 0.008)


def raceway(parent):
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
            box('Lens', 'slat', x, sign * 1.112, 1.886, PITCH / 4 - 0.046, 0.176, 0.031, 0.009)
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
        plate('Gutter', 'iron', 0, sign * 2.346, PITCH, 0.406, -0.029)
        for y in (2.18, 2.51):
            plate('Runner', 'alloy', 0, sign * y, PITCH, 0.055, -0.006)
        for i in range(44):
            plate('Drain', 'grate', (i - 21.5) * PITCH / 44, sign * 2.346, 0.059, 0.282, -0.009, 0.003)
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


def breach(parent):
    """A failed return manifold. The plenum has lost two lower skins and a lamp."""
    s = Section(parent, 'Casualty isolation')
    box = s.box
    waist(parent, True)
    skin(s, 'Bulkhead', 'seal', 0, PITCH, False, 0, 1.02, -0.187, 0.112)
    skin(s, 'Pressure skin', 'iron', 0, PITCH, True, 0, 1.03, -0.071, 0.072)
    for sign in (-1, 1):
        x = sign * 1.77
        skin(s, 'Outside leaf', 'kick', x, 1.151, False, 0, 1.0, 0.003, 0.058, 0.01)
        skin(s, 'Top leaf', 'locker', x, 1.151, True, 0, 1.0, 0.003, 0.058, 0.01)
        skin(s, 'Wear plate', 'alloy', x, 1.151, True, 0.20, 0.23, 0.016, 0.02)
        cassette(parent, x, True, True)
        skin(s, 'Emergency web', 'oxide', sign * 1.161, 0.094, False, 0, 1.0, 0.013, 0.213)
    for top in (False, True):
        for i in range(-3, 4):
            skin(s, 'Stud', 'belt', i * 0.313, 0.041, top, 0, 1, 0.008, 0.212, 0.004)
        for i in range(5):
            skin(
                s,
                'Stringer',
                'grate',
                0,
                2.32,
                top,
                0.029 + i * 0.19,
                0.05 + i * 0.19,
                0.002,
                0.142,
                0.003,
            )
    for i in range(4):
        y, z = roll(False, 0.358 + i * 0.113, 0.083)
        tube(
            s,
            'Coolant',
            'alloy' if i % 2 else 'band',
            [
                (-1.2, y - 0.18, z),
                (-0.98, y, z),
                (0.45, y + 0.04, z + 0.043),
                (0.9, y, z),
                (1.21, y - 0.18, z),
            ],
            0.057,
            16,
        )
        for x in (-0.73, 0.72):
            tube(
                s,
                'Clamp',
                'iron',
                [(x - 0.055, y + 0.013, z + 0.012), (x + 0.055, y + 0.013, z + 0.012)],
                0.077,
                16,
            )
    for i in range(3):
        points = [
            (-1.22, -4.8, 0.81 + i * 0.12),
            (-0.85, -4.54, 0.72 + i * 0.127),
            (-0.3, -4.377, 0.46 + i * 0.106),
            (0.194, -4.27, 0.36 + i * 0.131),
            (0.438, -4.247, 0.413 + i * 0.141),
            (0.735, -4.35, 0.61 + i * 0.193),
            (1.29, -4.703, 1.02 + i * 0.099),
        ]
        tube(s, 'Strained loom', ('seal', 'oxide', 'iron')[i], points, 0.032)
    for sign in (-1, 1):
        box('Disconnect', 'iron', sign * 0.916, -4.342, 1.038, 0.29, 0.285, 0.366, 0.024)
        box(
            'Trip',
            'lamp' if sign > 0 else 'alarm',
            sign * 0.916,
            -4.19,
            1.037,
            0.155,
            0.042,
            0.085,
            0.009,
        )
    # A louver is still hanging from one end of the return.
    box('Rear hanger', 'iron', 0.43, -3.991, 1.45, 0.86, 0.232, 0.238, 0.011)
    box('Hinge', 'alloy', 0.43, -3.946, 1.649, 0.937, 0.118, 0.088, 0.008)
    for x in (-0.052, 0.837):
        box('Suspension web', 'belt', x, -3.97, 1.346, 0.096, 0.175, 0.582, 0.013)
    p = Section(parent, 'Failed grille', (0.41, -3.465, 1.36), -58)
    p.frame @= Matrix.Rotation(radians(7), 4, 'Y')
    p.box('Tray', 'belt', 0, 0, 0, 1.117, 0.067, 1.221, 0.023)
    for i in range(10):
        p.box('Blade', 'grate', 0, 0.048, (i - 4.5) * 0.105, 1.013, 0.057, 0.034, 0.005)


def torn(parent):
    """Free end of a buckled kick panel, with the hollow ribs visible."""
    s = Section(parent, 'Sprung liner')
    yz = [
        (-3.66, -1.077),
        (-3.302, -1.191),
        (-3.013, -1.192),
        (-2.674, -1.128),
        (-2.379, -0.985),
        (-2.107, -0.736),
        (-1.964, -0.668),
    ]

    def leaf(name, mat, width, z, h):
        section = [(y, v + z) for y, v in yz] + [(y, v + z - h) for y, v in reversed(yz)]
        s.profile(name, mat, section, -width / 2, width / 2, 0.004, True)

    leaf('Face', 'kick', 1.128, 0, 0.03)
    leaf('Insulation', 'seal', 1.104, -0.026, 0.047)
    leaf('Liner', 'iron', 1.116, -0.071, 0.016)
    for i in range(10):
        s.box('Web', 'grate', (i - 4.5) * 0.11, -1.961, -0.719, 0.021, 0.022, 0.061, 0.002)
    s.box('Tab', 'iron', -0.32, -2.937, -1.179, 0.16, 0.093, 0.027, 0.005)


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


def signal(parent):
    """Caged beacon suspended from the two longitudinal light rails."""
    s = Section(parent, 'Recirculation trip')
    for sign in (-1, 1):
        s.box('Cable sleeve', 'belt', 0, sign * 0.678, 1.749, 0.127, 1.39, 0.096, 0.015)
        s.box('Saddle', 'iron', 0, sign * 1.345, 1.728, 0.343, 0.251, 0.143, 0.02)
    y = 1.28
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
    ('PassageKeel', raceway),
    ('PassageDeck', deck),
    ('PassageBreach', breach),
    ('PassagePeel', torn),
    ('PassageSill', collar),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Passage.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Use a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.116)
