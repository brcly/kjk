"""Editable Republic passage assemblies. +X follows the deck, +Y faces inboard."""

import sys
from itertools import pairwise
from math import cos, pi, sin, sqrt
from pathlib import Path

from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_conductor import conductor
from blender_export import export
from blender_headwall import Section
from blender_openings import reveal_lights, sweep
from blender_props import hatch
from blender_republic import library
from cabin_layout import PASSAGE_ANGLES, PASSAGE_HALF_ANGLE
from runs import PITCH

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


def pocket(parent, width=PITCH, *, outage=False, opened=False):
    if not opened:
        from blender_passage_liner import deep_bay
        return deep_bay(parent, width, outage=outage)
    s = Section(parent, 'Liner panels')
    for top in (False, True):
        skin(s, 'Inner hull', 'belt', 0, width, top, 0.19, 0.76, -0.308, 0.048)
        for a, b in ((0, 0.201), (0.747, 1.014)):
            skin(s, 'Edge return', 'seal', 0, width, top, a, b, -0.032, 0.31)
        for i in range(round(4 * width / PITCH)):
            x = (i + 0.5) * PITCH / 4 - width / 2
            missing = i in (1, 2)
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
            cassette(parent, x, top, i % 2 == 1)
            for offset in (-0.44, 0.44):
                skin(s, 'Dog', 'iron', x + offset, 0.067, top, 0.719, 0.744, 0.014, 0.018, 0.003)
    waist(parent, blank=opened, width=width, outage=outage)


def portlights(parent):
    """Leave the stock viewports, rebates and glazing exposed to the starfield."""
    # The half liners under the windows land on either side of the pressure frame.
    s = Section(parent, 'Window reveal')
    box = s.box
    # Each half terminates against the sides of the frame. Keep the
    # pressure web behind the hoop so the lamp housing remains visible.
    contour = [(-5.115,.51),(-4.79,.51),(-4.61,1.01),(-4.12,1.35),
               (-3.46,1.65),(-4.25,1.65),(-4.78,1.25),(-5.115,.82)]
    s.profile('Rib seal', 'seal', contour, -.281, .281, .009, across=True)
    box('Header', 'iron', 0, -3.301, 1.809, PITCH, 1.592, 0.19, 0.017)
    for side in (-1, 1):
        width = HALF - .244
        x = side * (HALF - width/2)
        box('Sill', 'locker', x, -4.669, .539, width, .632, .094, .009)
        box('Glazing seat', 'seal', x, -4.445, .586, width, .212, .041, .005)
        box('End cap', 'alloy', side*.265, -4.642, .547, .068, .64, .108, .006)
        box('Lintel', 'iron', x, -3.319, 1.761, width, 1.294, .098, .009)
        box('Glazing stop', 'seal', x, -4.051, 1.597, width, .384, .218, .009)
        box('Upper trim', 'pearl', x, -3.86, 1.510, width, .146, .065, .008)
        box('Lower trim', 'pearl', x, -4.334, .564, width, .081, .072, .007)


def pressure_frame(parent):
    from blender_passage_liner import junction_frame
    junction_frame(parent)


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
    # Import lazily because the liner library also uses the deep roll above.
    from blender_passage_liner import raceway as gallery
    gallery(parent, outage=outage)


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


def passage_bulkhead(parent, *, pads=False, transfer=False, pale_lower=False, low_ceiling=False,
                     head_span=2.824):
    """Pale corridor end wall with a recessed jamb. Local +Y faces the aisle before rotation."""
    s = Section(parent, 'Passage bulkhead')
    s.frame @= Matrix.Rotation(-pi / 2, 4, 'Z')
    sill, head = -1.2485, 1.421
    rails = ((-1, sill), (1, head))

    def arch(radius, z):
        # The pod aisle runs to within 1.652 m of the hatch centre at
        # deck height. Terminate the rolled lip in a wider vertical foot.
        toe = .625 if low_ceiling and z < .096 else .475
        return 1.045 + sqrt(max(toe**2, radius**2 - (z - .096)**2))

    def corner(z):
        height = min(1.0, max(0.0, (z - 0.421) / 0.493))
        return 3.56 + 0.56 * (1 - height**1.7)

    # Both jambs have the same 252 mm channel. Only the shallow failed
    # hatch in the crossing needs the depth shortened at placement.
    for side in (-1, 1):

        def point(depth, radius, angle, side=side):
            return side * (1.045 + radius * cos(angle)), depth, 0.096 + radius * sin(angle)

        reveal_lights(s, point, -.147, 1.347, angles=PASSAGE_ANGLES, half=PASSAGE_HALF_ANGLE)

        def panel(name, slot, points, back, face, bevel=0.005, side=side):
            s.profile(name, slot, [(side * u, z) for u, z in points], back, face, bevel)

        # Cut the enamel and the two burgundy corners from the same arc.
        # Continue its ends down to the threshold and up to the header.
        def cheek(name, slot, radius, width, low, high, back, face, side=side):
            count = max(3, round((high - low) / 0.026))
            rows = []
            for i in range(count + 1):
                z = low + (high - low) * i / count
                x = arch(radius, z)
                outer = width if width is not None else x + 0.056
                rows.append([(side * u, d, z) for u, d in ((x, back), (outer, back), (outer, face), (x, face))])
            if slot != 'hull' and not (transfer and slot == 'frame'):
                sweep(s, name, slot, rows, 0.004)
                return

            # Sample the exposed face, too. Both edges are under trim, so a
            # single span would interpolate their shadows across the enamel.
            for row in rows:
                x, _, z = row[3]
                if transfer:
                    # Sample between the locker trim and jamb. Both endpoints
                    # sit in shadow on this narrow, asymmetric end wall.
                    row[3:3] = [(x + (side * width - x) * i / 8, face, z) for i in range(7, 0, -1)]
                    continue
                # Follow both curved edges with a narrow strip on each side.
                # Otherwise the vertex bake stretches shadow into the white band.
                tip = corner(z)
                rim = arch(1.52, min(1.494, max(0.096, z)))
                stations = (4.38, tip + 0.04, tip + 0.014, tip - 0.012, 3.51,
                            3.12, 3.02, 2.91, 2.82, rim + 0.012, rim - 0.023, abs(x) + 0.058)
                row[3:3] = [(side * u, face, z) for u in stations]
            n = len(rows[0])
            faces = []
            for a in range(0, count * n, n):
                for j in range(n):
                    k = (j + 1) % n
                    faces.append((a + j, a + k, a + n + k, a + n + j))
            faces.extend([tuple(range(n)), tuple(range(count * n, (count + 1) * n))])
            s.solid(name, slot, [p for row in rows for p in row], faces, 0.004)

        cheek('Jamb edge', 'pearl', 1.365, None, -1.251, 1.425, -0.033, 0.038)
        if transfer:
            # The offset opening has a solid burgundy surround between
            # the hull turn and the two cupboard doors of WatchEnd.
            cheek('Transfer frame', 'frame', 1.392, 2.658, -1.281, 1.653, -0.026, 0.033)
        else:
            cheek('Pressure face', 'hull', 1.392, 4.997, -1.281, 1.653, -0.026, 0.033)
            cheek('Upper quadrant', 'frame', 1.52, 2.845, 0.481, 1.494, 0.028, 0.037)
            if not pale_lower:
                panel(
                    'Lower quarter',
                    'frame',
                    [(3.062, 0.294), (4.982, 0.294), (4.982, -0.953), (3.062, -0.953)],
                    0.027,
                    0.037,
                    0.002,
                )
            # Small arcs are a distinct piece of the original livery, separate
            # from the large fields below the horizontal pale stripe.
            quadrant = [(3.56, 0.421)]
            for i in range(17):
                z = 0.421 + 0.493 * i / 16
                quadrant.append((corner(z), z))
            panel('Upper corner', 'frame', quadrant, 0.027, 0.037, 0.002)
            s.box('Joint', 'kick', side * 2.94, 0.032, 0.18, 0.013, 0.005, 2.877, 0.001)
        # Follow the vertical foot of the rolled lip, then round the shoe
        # into the straight rail. Keep the full width between the two feet.
        for sign, level in rails:
            start = 1.18
            radius = 1.349
            u = 1.045 + radius*cos(start)
            z = .096 + sign*radius*sin(start)
            # Lap the shoe 7 mm onto the head seal. The cabin passage
            # needs clear corners across its full width up to Z=1.410.
            join = head_span / 2 - .007 if sign > 0 else 1.405
            rows = []
            # Cubic tangent to the carrier at one end and horizontal at
            # the other. Leave the full toe clearance below the lockers.
            for i in range(17):
                t = i/16
                x = u - .024*3*t*(1-t) - (u-join)*t**3
                h = z + sign*.024*cos(start)/sin(start)*3*t*(1-t)**2 + (level-z)*t*t*(3-2*t)
                rows.append([(side*x, d, h+sign*r) for d, r in
                             ((-.273, 0), (-.021, 0), (-.021, .059), (-.273, .059))])
            sweep(s, 'Rail shoe', 'alloy', rows, .002)
            # Close the end grain under the shoe all the way to the jamb
            # and the sill. The front face stays behind the mouth of the rail.
            panel('Corner seat', 'pearl',
                  [(u-.010, z+sign*.008), (u+.192, z-sign*.111),
                   (u+.192, level+sign*.030), (u-.051, level+sign*.030),
                   (u-.051, level-sign*.008)],
                  -.269, -.006, .003)

    # Close the two service recesses above the hatch without a projecting
    # beam masking the ceiling or the light channels.
    s.box('Lintel', 'frame' if transfer else 'hull', 0, -0.009, 1.54, 3.114, 0.081, 0.232, 0.004)
    s.box('Head seal', 'alloy', 0, -.126, head+.017, head_span, .267, .034, .004)
    if not transfer:
        crown = 1.732 if low_ceiling else 2.2565
        s.box('Upper closure', 'pearl', 0, -.038, (crown+1.6375)/2,
              5.448, .125, crown-1.6375, .006)
        s.box('Rebate', 'iron', 0, 0.024, 1.656, 4.53, 0.011, 0.022, 0.002)
    s.box('Threshold', 'pearl', 0, -.109, sill-.0195, 3.346, .304, .039, .004)
    # Paired slotted wear plates on either side of the centre seam. Keep
    # the channels unlit and the runners below the deck clearance plane.
    for sign, level in rails:
        for depth in (-.183, -.089):
            s.box('Runner', 'rim', 0, depth, level-sign*.003, 2.817, .016, .009, .002)
        for side in (-1, 1):
            s.box('Slide bed', 'seal', side*.687, -.136, level-sign*.001, 1.358, .057, .005, .001)
            for x, span in ((.080, .132), (.692, .252), (1.283, .139)):
                s.box('Slide land', 'alloy', side*x, -.136, level-sign*.004, span, .061, .006, .001)
            s.box('Guide', 'rim', side*.685, -.133, level-sign*.004, 1.341, .014, .005, .001)

    # The approach rooms place their own surveyed sets, including on a grade.
    if pads:
        tread_pads(s)


def approach_pads(parent, count=4):
    """Keep the first pair clear of the roller guide and the two marker beds."""
    s = Section(parent, 'Hatch footing')
    s.frame = Matrix.Rotation(-pi / 2, 4, 'Z')
    tread_pads(s, ((.397, .827), (.897, 1.327)), count)


def relay_pads(parent):
    """The forward link loses the near left pad when facing the relay."""
    s = Section(parent, 'Relay footing')
    s.frame = Matrix.Rotation(-pi / 2, 4, 'Z')
    tread_pads(s, omit=(0, 1))


def tread_pads(s, rows=((.094, 1.007), (1.077, 1.692)), count=4, *, omit=None):
    s.frame @= Matrix.Rotation(pi / 2, 4, 'X')
    for i, (start, end) in enumerate(rows):
        for side in (1, -1)[:max(0, count - 2*i)]:
            if (i, side) == omit:
                continue
            u, v, c = 0.078, 2.023, 0.071
            corners = (
                (u + c, start),
                (v - c, start),
                (v, start + c),
                (v, end - c),
                (v - c, end),
                (u + c, end),
                (u, end - c),
                (u, start + c),
            )
            s.profile(
                'Tread pad', 'footing', [(side * x, -y) for x, y in corners], DECK - 0.002, DECK + 0.009, 0.003
            )


ASSEMBLIES = [
    ('PassageWall', pocket),
    ('PassageHalf', lambda p: pocket(p, HALF)),
    ('PassagePorts', portlights),
    ('PassageFrame', pressure_frame),
    ('PassageRecessedFrame', lambda p: ring(p, recessed=True)),
    ('PassageKeel', raceway),
    ('PassageDeck', deck),
    ('PassageBreach', breach),
    ('PassagePeel', torn),
    ('PassageSteam', lambda p: breach(p, steam=True)),
    ('PassageSplit', lambda p: torn(p, steam=True)),
    ('PassagePads', approach_pads),
    ('PassageRelayPads', relay_pads),
    ('PassageThreePads', lambda p: approach_pads(p, 3)),
    ('PassageShortPads', lambda p: approach_pads(p, 2)),
    ('PassageCabinSeal', lambda p: passage_bulkhead(p, pads=True, head_span=3.014)),
    ('PassageJunctionSeal', lambda p: passage_bulkhead(p, pads=True)),
    ('PassageBulkhead', passage_bulkhead),
    ('PassageTransferSeal', lambda p: passage_bulkhead(p, transfer=True)),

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
    from blender_passage_liner import check_liners
    check_liners(dest, ('PassageWall', 'PassageHalf'), deep=True)
    import bpy

    for name, _ in FIXTURES:
        for group in bpy.data.collections[name].children:
            export(dest / (group.name + '.npz'), group.name)
