"""The first corridor of the Endar Spire (`m01aa_02a` in `end_m01aa`).

The brief is docs/remaster/endar-spire-corridor.md. The corridor runs along X. The tools for curved walls work
along Y, so every wall is built in a frame that is turned by 90 degrees and is turned back at the end.
In that frame, `along` is minus the X of the room. Lengths are metres.
"""
import numpy as np

import paint
import trims
from fittings import Door, louvred, service
from lamps import UP
from quarters import DARK, HULL, PALE, RED, SHADE
from relief import Curve, Relief, Rim, lines, rounded, tube
from trims import block

ROOM = 'm01aa_02a'
MAROON = 8  # The dark red of the strips under the lamps.
PERFORATED = 7  # The next number after the paints of quarters.py.
# The profile of the right wall, as the distance from the middle and the height.
UPPER = [(4.89, .42), (4.81, .55), (4.71, .72), (4.62, .83), (4.51, .97), (4.43, 1.04), (4.32, 1.13), (4.23, 1.19), (4.12, 1.27), (4.03, 1.33), (3.90, 1.40)]
SLOPE = [(3.87, 1.42), (3.65, 1.50), (3.36, 1.60), (3.05, 1.645), (2.64, 1.70)]
LOWER = [(2.65, -1.06), (2.93, -1.03), (3.14, -1.01), (3.31, -.97), (3.44, -.95), (3.59, -.90), (3.71, -.87), (3.87, -.80), (3.99, -.74),
         (4.15, -.65), (4.27, -.58), (4.41, -.46), (4.54, -.33)]
STRIP = [(4.535, -.335), (4.64, -.20), (4.72, -.10), (4.82, .07), (4.89, .20)]
RIBS = [(-7.10, -6.68), (-2.39, -1.96), (2.33, 2.76), (7.05, 7.47)]
ENDS = (-9.23, 9.60)
PLAIN = 'rs_hall'  # The pale enamel of the corridor.
JOINT = .045
ALONG_X = (1, 0, 0)
WHITE = np.array([.92, .98, .97])  # Whiter than the lamps of the crew quarters.
LEVEL = .375  # The brightness of the whole room.
# Where the original's own lamps go dark.
DARKENED = [(('lhr_lit01', 'lhr_lit02', 'hidden lamp'), (x, 0, .3), 5.9) for x in (-5.0, 0, 5.0)]


def bays():
    """The stretches of wall between the ribs, and how many panels each one has."""
    edges = [ENDS[0]] + [x for rib in RIBS for x in rib] + [ENDS[1]]
    return [(a, b, 2 if b - a < 3 else 4) for a, b in zip(edges[::2], edges[1::2])]


def panels():
    """The two sides of every panel along the room."""
    for a, b, count in bays():
        wide = (b - a) / count
        for n in range(count):
            yield round(a + n * wide, 3), round(a + (n + 1) * wide, 3), n


def wall(profile, side, under=False):
    """A line of the wall on one side of the room. The room is on its inside. A line that is seen from `under`neath may sink towards the room."""
    line = np.array([(side * d, z) for d, z in profile])
    up = line if line[-1, 1] > line[0, 1] else line[::-1]
    curve = Curve(up if side < 0 else up[::-1], round_m=.03)
    if under and curve.inside[:, 1].mean() > 0:
        curve = Curve(curve.q[::-1])
    return curve


def plate(curve, x0, x1, low, high, kind, edge=HULL, back=-.03):
    """A plate over a stretch of wall. It stands out by `low` at the lower end of the curve's line and by `high` at the upper end."""
    y, half, e = -(x0 + x1) / 2, (x1 - x0) / 2, .003
    long = curve.length
    first, last = (low, high) if curve.q[-1, 1] > curve.q[0, 1] else (high, low)

    def height(s, v):
        inside = np.clip(np.minimum(np.minimum(s, long - s), half - abs(v)) / e, 0, 1)
        return back + (first + (last - first) * s / long - back) * inside

    def material(s, v):
        rim = np.minimum(np.minimum(s, long - s), half - abs(v))
        return np.where(rim < e, edge, kind)
    return Relief(curve, y, lines(0, long, .06, (0, e), (long - e, long), detail=1), lines(-half, half, .25, (-half, -half + e), (half - e, half), detail=1),
                  height, material)


def lower(curve, y, low, high, v0, v1, second):
    """The door under the red strip, with two fields. Every second one has a line across its lower field, and the others have three handles."""
    d = Door(curve, y, low, high, v0, v1)
    t = d.tall
    for a, b in ((.15, .36), (.64, .85)):
        for down in (.020, .925):
            d.patch(down * t, .030 * t, a, b, .023, .038)
            d.patch((down + .012) * t, .030 * t, a + .06, b - .06, .038, .044, HULL, DARK, .004)
    d.field(.095 * t, .385 * t, .13, .87, (.20, .05, .20, .05))
    d.handle(.150 * t, .5, .10, .026)
    d.handle(.270 * t, .5, .10, .026)
    d.field(.560 * t, .320 * t, .13, .87, (.05, .20, .05, .20))
    if second:
        d.patch(.660 * t, .006 * t, .32, .87, .0225, .0225, DARK, DARK, .002)
    else:
        for n in range(3):
            d.handle((.735 + .028 * n) * t, .5, .11, .022)
    for x in (.045, d.wide - .045):
        d.bolt(.510 * t, x)
        d.bolt(.525 * t, x)
    d.bolts()
    return d.parts


def door(kind, curve, x0, x1, *more):
    """One panel. The upper and the lower edge of the curve's line are the panel's own."""
    z = np.sort(curve.q[[0, -1], 1])
    y, half = -(x0 + x1) / 2, (x1 - x0 - JOINT) / 2
    return kind(curve, y, z[0] + .004, z[1] - .004, -half, half, *more)


# What the attack did to the left wall, as the original's own lines. The numbers are the left side of a panel along the room.
GONE_UPPER = {-1.96: [(4.84, .36), (4.62, .64), (4.39, .85), (4.18, .99), (3.97, 1.10), (3.74, 1.20)],      # A perforated back is left.
              1.257: [(4.88, .42), (4.70, .705), (4.48, .935), (4.275, 1.075), (4.07, 1.20), (3.845, 1.31)]}
GONE_SLOPE = {.185: [(3.85, 1.405), (3.31, 1.425), (2.60, 1.305)], 3.832: [(3.72, 1.06), (3.26, 1.35), (2.59, 1.60)]}
MOVED_LOWER = {-3.463: [(2.66, -.90), (3.14, -.85), (3.44, -.79), (3.71, -.71), (3.99, -.58), (4.27, -.42), (4.50, -.24)],
               -.888: [(2.66, -1.06), (3.15, -1.01), (3.42, -.90), (3.64, -.78), (3.89, -.61), (4.14, -.40), (4.34, -.14)]}
MOVED_STRIP = {.185: [(4.49, -.30), (4.60, -.03), (4.69, .30)]}
LOW_CORNICE = {.185: 1.30, 3.832: 1.61}                      # How far down the block over a panel hangs.
OPENINGS = [(-8.17, -5.62), (-3.45, -.90), (1.27, 3.82), (5.99, 8.54)]  # The openings of the ceiling.


def slatted(curve, y, low, high, v0, v1):
    """The door with five slats, which stand out further than those of the crew quarters."""
    return louvred(curve, y, low, high, v0, v1, .022)


def near(table, x):
    return next((value for key, value in table.items() if abs(key - x) < .03), None)


def walls():
    """All panels, on both sides."""
    out = []
    dark = lambda s, v: np.full(np.broadcast(s, v).shape, DARK)
    for side in (-1, 1):
        for a, b, _ in bays():
            for line in (UPPER[:-1] + [(3.885, 1.41)] + SLOPE[1:], LOWER + STRIP[1:]):
                curve = wall(line, side)
                out.append(Relief(curve, -(a + b) / 2, lines(0, curve.length, .08), lines(-(b - a) / 2, (b - a) / 2, .3),
                                  lambda s, v: np.full(np.broadcast(s, v).shape, -.012), dark))
        for x0, x1, n in panels():
            left = side > 0
            for table, profile, kind in ((GONE_UPPER, UPPER, service), (GONE_SLOPE, SLOPE, slatted)):
                broken = near(table, x0) if left else None
                if broken:
                    out.append(plate(wall(broken, side, table is GONE_SLOPE), x0 + .02, x1 - .02, 0, 0, PERFORATED))
                else:
                    out += door(kind, wall(profile, side), x0, x1)
            other = near(MOVED_LOWER, x0) if left else None
            curve = wall(other or LOWER, side)
            if other:
                out.append(plate(curve, x0 + .02, x1 - .02, 0, 0, HULL))
            out += door(lower, curve, x0, x1, n % 2)
            out += strip(wall((near(MOVED_STRIP, x0) if left else None) or STRIP, side), x0, x1)
    return out


def strip(curve, x0, x1):
    """The red strip under the lamps, with four pairs of upright fields to a panel."""
    y, half = -(x0 + x1) / 2, (x1 - x0) / 2
    out = [plate(curve, x0 + .003, x1 - .003, 0, 0, MAROON, MAROON, -.06)]
    step = 2 * half / 4
    for n in range(4):
        for at in (.29, .71):
            middle = -half + (n + at) * step
            line = rounded(.10 * curve.length, .90 * curve.length, middle - .040, middle + .040, .022, 3, .2)
            out.append(Rim(curve, y, line, [(.004, -.0005, MAROON), (0, .002, MAROON), (-.007, .008, MAROON)], MAROON))
    return out


def fins(curve, a, b, count=5):
    """Pale fins over a dark ground, on a rib."""
    y, half = -(a + b) / 2, (b - a) / 2
    step = 2 * (half - .03) / count
    at = lambda v: ((v + half - .03) / step) % 1
    bar = lambda v: (abs(v) < half - .03) & (at(v) > .3) & (at(v) < .7)
    edges = [(-half + .03 + (n + k - .02) * step, -half + .03 + (n + k + .02) * step) for n in range(count) for k in (.3, .7)]
    return Relief(curve, y, lines(0, curve.length, .06), lines(-half, half, .2, *edges, detail=1),
                  lambda s, v: np.broadcast_to(np.where(bar(v), .004, -.035), np.broadcast(s, v).shape),
                  lambda s, v: np.broadcast_to(np.where(bar(v), HULL, DARK), np.broadcast(s, v).shape))


def ribs():
    """The faces of the ribs. A red stripe with sunk fields runs up to the slots under the lamp, and fins run over it to the ceiling."""
    out = []
    for side in (-1, 1):
        for a, b in RIBS:
            low = LOWER[:10]
            curve = wall(low, side)
            out.append(plate(curve, a - .02, b + .02, -.006, -.006, RED, RED, -.06))
            y, long = -(a + b) / 2, curve.length
            for n in range(4):
                for v0, v1 in ((-.180, -.015), (.015, .180)):
                    line = rounded((n + .06) * long / 4, (n + .94) * long / 4, v0, v1, .02, 3, .1)
                    out.append(Rim(curve, y, line, [(.004, -.0065, RED), (0, -.002, RED), (-.010, .014, RED)], RED))
            out.append(fins(wall(LOWER[9:] + STRIP[1:3], side), a, b, 4))
            out.append(fins(wall(UPPER, side), a, b))
            for line in (UPPER[:-1] + [(3.885, 1.41)] + SLOPE[1:], LOWER + STRIP[1:]):     # Behind the joints beside the rib.
                out.append(plate(wall(line, side), a - .30, b + .30, -.065, -.065, DARK, DARK, -.07))
            out.append(fins(wall(SLOPE[2:], side), a, b))
    return out


def cheeks():
    """The sides of the pieces that moved, from their own line back to the wall."""
    out = []
    for table, home in ((GONE_UPPER, UPPER), (GONE_SLOPE, SLOPE), (MOVED_LOWER, LOWER)):
        for x0, line in table.items():
            one, two = (Curve(np.array(sorted(p))) for p in (line, home))
            share = np.linspace(0, 1, 13)
            one, two = one.at(share * one.length), two.at(share * two.length)
            for x, way in ((x0 + .022, -1), (x0 + 1.05, 1)):
                rows = [np.c_[np.full(13, x), p] for p in (one, two)]
                points = np.concatenate(rows)
                k = np.arange(12)[:, None]
                faces = np.concatenate([k + [0, 1, 14], k + [0, 14, 13]])
                n = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])[:, 0]
                faces[n * way < 0] = faces[n * way < 0][:, ::-1]
                out.append(dict(texture=PLAIN, lightmap=True, positions=points, normals=np.tile([way, 0, 0], (26, 1)).astype(float), uv=points[:, 1:], indices=faces))
    for x0, line in GONE_UPPER.items():                      # The upper side of a perforated back.
        (d0, z0), (d1, z1) = line[-1], (3.92, 1.45)
        a, b = x0 + .02, x0 + 1.05
        points = np.array([(a, d0, z0), (b, d0, z0), (b, d1, z1), (a, d1, z1)])
        n = np.array([0, -(z1 - z0), d1 - d0]) / np.hypot(z1 - z0, d1 - d0)
        out.append(dict(texture=PLAIN, lightmap=True, positions=points, normals=np.tile(n, (4, 1)), uv=points[:, :2], indices=np.array([[0, 1, 2], [0, 2, 3]])))
    x0, x1 = -3.45, -2.40                                    # The raised panel stands on a red block.
    out.append(block('rs_frame', (x0, 2.60, -1.27), (x1, 2.652, -.90), (1, -1), .006))
    return out


def pipes():
    """The pipes over the openings of the ceiling and in the two dark channels beside the lamps."""
    rng, out = np.random.default_rng(12), []

    def pipe(x0, x1, y, z, radius, kind):
        ends = np.linspace(-x0, -x1, 2 if x1 - x0 < 3 else 5)
        out.append(tube([(y, a, z) for a in ends], radius, kind, 12))
        # The sleeves, at uneven steps.
        for x in np.arange(x0 + rng.uniform(.2, .9), x1 - .1, 1.6 if x1 - x0 < 3 else 2.35):
            out.append(tube([(y, -x + e, z) for e in (-.05, -.045, .045, .05)], [radius, radius * 1.18, radius * 1.18, radius], SHADE, 12))
    for a, b in OPENINGS:
        y = -.93
        while y < .90:
            radius = rng.choice([.028, .040, .055, .070])
            pipe(a + .05, b - .05, y + radius, 2.03 - radius * rng.uniform(.9, 1.4), radius, rng.choice([SHADE, DARK], p=[.45, .55]))
            y += 2 * radius + rng.uniform(.004, .022)
    for side in (-1, 1):
        for y, radius, kind in ((1.53, .050, DARK), (1.67, .075, DARK), (1.84, .050, DARK), (1.98, .075, DARK), (2.15, .060, DARK), (2.31, .080, DARK), (2.48, .055, DARK)):
            pipe(*ENDS, side * y, 2.35 - radius, radius, kind)
    return out


def ceiling():
    """The flat parts of the ceiling, in the room."""
    out = []
    down = lambda texture, x0, x1, y0, y1, low, high, bevel=.006: out.append(block(texture, (x0, y0, low), (x1, y1, high), (2, -1), bevel))
    edges = [ENDS[0]] + [x for hole in OPENINGS for x in hole] + [ENDS[1]]
    for a, b in zip(edges[::2], edges[1::2]):
        down('rs_frame', a, b, -1.14, 1.14, 1.70, 1.80, .012)
        for x in (a + .10, b - .10):
            for y in (-1.02, 1.02):
                for e in (-.022, .022):
                    down('rs_iron', x + e - .008, x + e + .008, y - .008, y + .008, 1.695, 1.705, .002)
    for x0, x1 in ((ENDS[0] - .06, ENDS[0] + .035), (ENDS[1] - .035, ENDS[1] + .06)):         # Over the doors.
        down(PLAIN, x0, x1, -2.66, 2.66, 1.635, 1.78)
    for a, b in OPENINGS:
        for side in (-1, 1):
            y0, y1 = sorted((side * .99, side * 1.14))
            down(PLAIN, a, b, y0, y1, 1.67, 2.06, .02)
        for x0, x1 in ((a, a + .14), (b - .14, b)):
            down(PLAIN, x0, x1, -.99, .99, 1.67, 2.06, .02)
        down('rs_iron', a, b, -1.0, 1.0, 2.045, 2.08)
        for x in (a + .85, b - .85):      # The clamps that carry the pipes.
            down('rs_iron', x - .035, x + .035, -.99, .99, 1.895, 1.925)
    for x0, x1 in ((ENDS[0] - .04, ENDS[0] + .02), (ENDS[1] - .02, ENDS[1] + .04)):         # The ends of the dark channels.
        out.append(block('rs_iron', (x0, -2.70, 1.95), (x1, 2.70, 2.42), (0, 1 if x0 < 0 else -1), .003))
    for side in (-1, 1):
        flat = lambda texture, x0, x1, d0, d1, z0, z1, way, bevel=.005: out.append(
            block(texture, (x0, min(side * d0, side * d1), z0), (x1, max(side * d0, side * d1), z1), (1, way * side), bevel))
        down('rs_iron', *ENDS, *sorted((side * 1.20, side * 2.72)), 2.36, 2.40)
        flat(PLAIN, *ENDS, 1.135, 1.165, 1.72, 1.97, 1)
        down('rs_shaded', *ENDS, *sorted((side * 1.10, side * 1.44)), 1.975, 2.00)      # Over the lines of light.
        down('rs_iron', *ENDS, *sorted((side * 2.10, side * 2.75)), -1.40, -1.36)       # Under the grates.
        flat('rs_frame', *ENDS, 2.63, 2.68, -1.38, -1.06, -1)                           # Behind the red edge.
        flat('rs_shaded', *ENDS, 1.405, 1.43, 1.945, 2.38, 1)
        for x in np.arange(ENDS[0] + 1.2, ENDS[1], 2.36):
            down('rs_iron', x - .03, x + .03, *sorted((side * 1.42, side * 2.62)), 2.17, 2.20)
        flat('rs_iron', *ENDS, 2.662, 2.70, 1.66, 2.38, -1)                             # Behind the joints of the cornice.
        spans = [(x0, x1) for x0, x1, _ in panels()] + RIBS
        for x0, x1 in spans:
            low = (near(LOW_CORNICE, x0) if side > 0 else None) or 1.70
            flat(PLAIN, x0 + .004, x1 - .004, 2.61, 2.66, low, 2.38, -1, .010)
            for z in (low + .07, 2.12):
                for x in (x0 + .09, x1 - .09):
                    for e in (-.022, .022):
                        flat('rs_iron', x + e - .008, x + e + .008, 2.606, 2.615, z - .008, z + .008, -1, .002)
    return out


# The four covers that fell off the left wall, as the original's points along both sides of each cover, from foot to head.
SLATS, BOXES = 'slats', 'boxes'
LOOSE = [
    (SLATS, [(-0.991, 2.427, -0.797), (-1.097, 2.093, -0.816), (-1.190, 1.799, -0.876), (-1.262, 1.576, -0.972), (-1.327, 1.373, -1.080), (-1.394, 1.165, -1.213)],
     [(-1.984, 2.740, -0.783), (-2.090, 2.406, -0.802), (-2.183, 2.112, -0.862), (-2.255, 1.888, -0.959), (-2.320, 1.685, -1.066), (-2.387, 1.478, -1.199)]),
    (SLATS, [(4.225, -2.898, -0.914), (4.331, -2.564, -0.889), (4.425, -2.264, -0.911), (4.496, -2.030, -0.977), (4.562, -1.815, -1.057), (4.629, -1.592, -1.162)],
     [(5.219, -3.209, -0.942), (5.324, -2.876, -0.917), (5.418, -2.576, -0.938), (5.489, -2.342, -1.004), (5.555, -2.127, -1.085), (5.622, -1.904, -1.189)]),
    (BOXES, [(-2.537, -2.034, -0.942), (-2.070, -1.923, -1.061), (-1.778, -1.849, -1.109), (-1.502, -1.774, -1.131), (-1.211, -1.687, -1.116), (-0.908, -1.589, -1.062), (-0.622, -1.483, -0.946)],
     [(-2.254, -3.017, -0.746), (-1.787, -2.906, -0.865), (-1.495, -2.832, -0.913), (-1.219, -2.756, -0.935), (-0.928, -2.670, -0.920), (-0.625, -2.572, -0.867), (-0.339, -2.466, -0.750)]),
    (BOXES, [(0.932, 2.496, -0.942), (0.568, 2.182, -1.061), (0.344, 1.981, -1.109), (0.133, 1.787, -1.131), (-0.084, 1.576, -1.116), (-0.308, 1.348, -1.062), (-0.513, 1.123, -0.946)],
     [(0.227, 3.237, -0.746), (-0.137, 2.923, -0.865), (-0.361, 2.722, -0.913), (-0.571, 2.528, -0.935), (-0.789, 2.317, -0.920), (-1.013, 2.089, -0.867), (-1.218, 1.864, -0.750)]),
]


def lying(one, other):
    """The bent line of a cover on the deck, its width, and the turn and the shift from its own frame to the room.

    In its own frame the cover stands upright and faces +X, like a panel of the right wall.
    """
    one, other = np.array(one), np.array(other)
    middle = (one + other) / 2
    up = middle[-1] - middle[0]
    up /= np.linalg.norm(up)
    along = (other - one).mean(0)
    wide = np.linalg.norm(along)
    along -= up * (along @ up)
    along /= np.linalg.norm(along)
    if np.cross(along, up)[2] < 0:  # The painted side lies on top.
        along = -along
    turn = np.stack([np.cross(along, up), along, up], 1)
    line = (middle - middle[0]) @ turn
    return Curve(line[:, [0, 2]], round_m=.04), wide, turn, middle[0]


def loose():
    """The four covers on the deck, each as its shapes and the way to its place."""
    out = []
    for kind, one, other in LOOSE:
        curve, wide, turn, shift = lying(one, other)
        half = wide / 2
        shapes = door(slatted if kind == SLATS else service, curve, -half - JOINT / 2 + .004, half + JOINT / 2 - .004)
        # The thick frame behind the cover, and its perforated back.
        shapes.append(plate(curve, -half, half, .004, .004, HULL, PERFORATED, -.13))
        behind = Curve((curve.q - curve.inside * .13)[::-1])
        shapes.append(plate(behind, -half, half, .001, .001, PERFORATED, PERFORATED, 0))
        out.append((shapes, turn, shift))
    return out


def turned(mesh):
    """From the frame of the walls to the room."""
    for key in ('points', 'normals'):
        p = mesh[key]
        mesh[key] = np.stack([-p[:, 1], p[:, 0], p[:, 2]], -1)
    return mesh


def moved(mesh, turn, shift):
    return mesh | dict(points=mesh['points'] @ turn.T + shift, normals=mesh['normals'] @ turn.T)


def lights(offset):
    """One light for every lamp that burns."""
    out = []

    def lamp(at, colour, radius, aim, way=(0, 0, 0), half=0.0, cone=0, air=0):
        out.append(dict(at=np.add(at, offset), colour=colour, radius=radius, aim=aim, cone=cone, way=way, half=half, air=air))

    for side in (-1, 1):
        # The two long lines of light in the ceiling.
        for x in np.linspace(-8.05, 8.4, 8):
            lamp((x, side * 1.26, 1.90), WHITE * (.32 if side > 0 and -2.4 < x < 3 else 1.08), 4.6, (0, 0, -1), ALONG_X, 1.1, air=.3)
        # The line of lamps in the wall. It is dark on the left side between the two middle ribs.
        for a, b, _ in bays():
            if side > 0 and -2 < a < 0:
                continue
            for x in np.linspace(a, b, 5 if b - a > 3 else 3)[1::2]:
                lamp((x, side * 4.86, .31), WHITE * .85, 3.0, (0, -side, 0), ALONG_X, .9 if b - a > 3 else .8, air=.2)
        for a, b in RIBS:
            if side > 0 and a == -2.39:
                continue
            x = (a + b) / 2
            lamp((x, side * 4.45, .32), WHITE * .75, 2.4, (0, -side, 0), UP, .45, air=.3)
            lamp((x, side * 3.62, 1.52), WHITE * .5, 2.2, (0, -side * .4, -.92), ALONG_X, .2)
    return out


def perforated_paint(folder, side=1024):
    """Pressed metal with round holes, 13 cm apart. Behind the holes it is dark."""
    size, count = 1.04, 8
    x, y = np.meshgrid((np.arange(side) + .5) / side * size, (np.arange(side) + .5) / side * size)
    step = size / count
    row = np.floor(y / step)
    r = np.hypot((x + .5 * step * (row % 2)) % step - step / 2, y % step - step / 2)
    hole = np.clip((.040 - r) / .003 + .5, 0, 1)
    lip = np.clip(1 - abs(r - .045) / .007, 0, 1)
    big, middle, fine = paint.noise(side, 5, 501), paint.noise(side, 24, 502), paint.noise(side, 280, 503)
    dirt = np.clip((.6 * big + .4 * middle - .42) * 2, 0, 1)
    tone = 1 - .25 * dirt + .08 * (fine - .5) + .14 * lip
    colour = np.array([.40, .44, .47]) * tone[..., None] * (1 - .96 * hole[..., None])
    paint.tile(folder, 'rs_perforated', (size, size), colour, .004 * lip - .022 * hole + .0002 * middle, .55 + .2 * dirt + .2 * hole,
               metal=.55 * (1 - hole), cavity=1 - .9 * hole, depth=.03)


def maroon_paint(folder):
    """The red paint of the frames, much darker."""
    for part in ('_n', '_rm', '_h', ''):
        source = folder / f'rs_frame{part}.tga'
        if source.exists():
            picture = paint.read(source).copy()
            if not part:
                picture[..., :3] *= .50
            paint.tga(folder / f'rs_maroon{part}.tga', picture)
    for part in ('.txi', '_h.txi'):
        source = folder / f'rs_frame{part}'
        if source.exists():
            (folder / f'rs_maroon{part}').write_text(source.read_text().replace('rs_frame', 'rs_maroon'))


def paints(folder):
    trims.worn_paint(folder, name=PLAIN, base=(.82, .83, .79))
    trims.worn_paint(folder, name='rs_lilac', base=(.60, .59, .65))  # The pipes beside the droid.
    trims.worn_paint(folder, name='rs_lilacdark', base=(.25, .245, .28))
    perforated_paint(folder)
    maroon_paint(folder)
