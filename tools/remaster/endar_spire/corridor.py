"""The first corridor of the Endar Spire (`m01aa_02a` in `end_m01aa`).

The brief is docs/remaster/endar-spire-corridor.md. The corridor runs along X. The tools for curved walls work
along Y, so every wall is built in a frame that is turned by 90 degrees and is turned back at the end.
In that frame, `along` is minus the X of the room. Lengths are metres.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import carried
import paint
import trims
from fittings import Door, dimmed, louvred, over_lamps, service, soft
from lamps import UP
from quarters import DARK, HULL, NONE, PALE, RED, SHADE
from relief import Curve, Grid, Relief, Rim, lines, rounded, tube
from trims import block

ROOM = 'm01aa_02a'
SWAP = {'h2_passdeck': 'rs_corrdeck', 'rs_frame': 'rs_crimson', 'h2_claret': 'h2_crimson', 'h2_frame': 'h2_redwall',  # The red is warmer and brighter here than in the crew quarters.
        'h2_seal': 'rs_seal', 'h2_oxide': 'rs_oxide', 'h2_hull': 'rs_hull'}  # These are the same pictures under two names.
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
JOINT = .030
ALONG_X = (1, 0, 0)
WHITE = np.array([.78, .92, 1.05])
LEVEL = .497  # The brightness of the whole room. The bake makes all lamps stronger or weaker until the room reaches it.
# Every kind of lamp that the original has here. kinds.toml makes their light blue, which is right for the crew quarters only. The small
# amber display on each round door counts as a lamp too, and it painted the wall round the door yellow.
SHIP_LAMPS = ('lhr_lit01', 'lhr_lit02', 'lhr_red01', 'lhr_trim03', 'lhr_wall01', 'lhr_wall04', 'lhr_wall05', 'lhr_wall06', 'lhr_wall09', 'lhr_panl01', 'lhr_dor01', 'lhr_dor02', 'hidden lamp')
# Where the original's own lamps go dark.
DARKENED = [(SHIP_LAMPS, (x, 0, .3), 5.9) for x in (-5.0, 0, 5.0)]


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


def sheet(side, a, b, holes=()):
    """The dark sheets behind the joints of a stretch of wall. `holes` has the openings in the upper wall, as two places on its line and two along the room."""
    dark = lambda s, v: np.full(np.broadcast(s, v).shape, DARK)
    out, y = [], -(a + b) / 2
    cut = [(s0, s1, -x1 - y, -x0 - y) for s0, s1, x0, x1 in holes]

    def open_dark(s, v):
        m = dark(s, v)
        for s0, s1, v0, v1 in cut:
            m[np.broadcast_to((s > s0) & (s < s1) & (v > v0) & (v < v1), m.shape)] = NONE
        return m
    if holes:
        curve = wall(UPPER[:-1] + [(3.885, 1.41)] + SLOPE[1:], side)
        at_s, at_v = ([(x, x + .002) for q in cut for x in q[n:n + 2]] for n in (0, 2))
        out.append(Relief(curve, y, lines(0, curve.length, .08, *at_s[:2], detail=1), lines(-(b - a) / 2, (b - a) / 2, .3, *at_v, detail=1), lambda s, v: np.full(np.broadcast(s, v).shape, -.012), open_dark))
    for line in (UPPER[:-1] + [(3.885, 1.41)] + SLOPE[1:], LOWER + STRIP[1:])[1 if holes else 0:]:
        curve = wall(line, side)
        out.append(Relief(curve, -(a + b) / 2, lines(0, curve.length, .08), lines(-(b - a) / 2, (b - a) / 2, .3),
                          lambda s, v: np.full(np.broadcast(s, v).shape, -.012), dark))
    return out


def walls():
    """All panels, on both sides."""
    out = []
    for side in (-1, 1):
        for a, b, _ in bays():
            out += sheet(side, a, b)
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


def rib_foot(side, a, b, line=LOWER[:10]):
    """The red stripe of a rib with its sunk fields. `line` runs from the red edge over the grate up to the slots under the lamp."""
    curve = wall(line, side)
    out = [plate(curve, a - .02, b + .02, -.006, -.006, RED, RED, -.06)]
    y, long = -(a + b) / 2, curve.length
    for n in range(4):
        for v0, v1 in ((-.180, -.015), (.015, .180)):
            line = rounded((n + .06) * long / 4, (n + .94) * long / 4, v0, v1, .02, 3, .1)
            out.append(Rim(curve, y, line, [(.004, -.0065, RED), (0, -.002, RED), (-.010, .014, RED)], RED))
    return out


def rib(side, a, b, reach=(.30, .30), glazed=False):
    """The face of a rib. A red stripe with sunk fields runs up to the slots under the lamp, and fins run over the lamp to the ceiling.

    `reach` says how far the dark sheet behind the joints goes on past each side. Beside windows, which `glazed` stands for, the sheet ends early."""
    out = rib_foot(side, a, b)
    # The fins stop under and over the housing of the lamp.
    out.append(fins(wall(LOWER[9:11] + [(4.435, -.435)], side), a, b, 4))
    out.append(fins(wall([(4.115, 1.274)] + UPPER[9:], side), a, b))
    # The ground goes on a little behind the housing, so that no slit is left.
    top, foot = [(4.215, 1.20), (4.115, 1.274)] + UPPER[9:-1] + [(3.885, 1.41)] + SLOPE[1:], LOWER[:11] + [(4.435, -.435), (4.50, -.37)]
    behind = lambda line, x0, x1: out.append(plate(wall(line, side), x0, x1, -.065, -.065, DARK, DARK, -.07))
    for line in (top, foot):                                                      # Behind the fins.
        behind(line, a, b)
    beside = [(UPPER[:-1] + [(3.885, 1.41)] + SLOPE[1:], reach), (LOWER + STRIP[1:], reach)]     # Behind the joints beside the rib.
    if glazed:
        beside = [(UPPER, (.05, .05)), (UPPER[-2:-1] + [(3.885, 1.41)] + SLOPE[1:], reach), (LOWER + STRIP[1:], reach)]
    for line, far in beside:
        behind(line, a - far[0], a + .004)
        behind(line, b - .004, b + far[1])
    out.append(fins(wall(SLOPE[2:], side), a, b))
    return out


def ribs():
    return [part for side in (-1, 1) for a, b in RIBS for part in rib(side, a, b)]


HOOD = ('h2_iron', 'h2_belt')          # The dark box behind the tall lamps of the first version.
BOX_FRONT = [(3.95, 1.43), (4.25, 1.24), (4.63, .90), (4.91, .46), (4.91, .15), (4.64, -.22), (4.44, -.47), (4.10, -.70)]  # Behind the wall.
BOX_BACK = [(3.95, 1.43), (4.60, 1.45), (5.08, 1.05), (5.10, .5), (5.10, .1), (5.08, -.35), (4.70, -.62), (4.10, -.70)]
LAMP = ('h2_ruby', 'h2_guide', 'h2_alloy', 'h2_belt')


def dark_box(side, a, b):
    """Closes the slits round the housing from behind. Its faces look to the housing."""
    front, back = (np.array(line) * [side, 1] for line in (BOX_FRONT, BOX_BACK))
    faces = [(np.array([(x, *p) for p in (front[n], front[n + 1], back[n + 1], back[n])]), np.array([way, 0, 0.0]))
             for x, way in ((a - .015, 1), (b + .015, -1)) for n in range(len(front) - 1)]
    middle = np.array([(a + b) / 2, side * 4.5, .4])
    for one, other in zip(back[:-1], back[1:]):
        corners = np.array([(x, *p) for x, p in ((a - .02, one), (b + .02, one), (b + .02, other), (a - .02, other))])
        n = np.cross(corners[1] - corners[0], corners[2] - corners[0])
        faces.append((corners, n / np.linalg.norm(n) * np.sign(n @ (middle - corners[0]))))
    out = []
    for corners, n in faces:
        order = np.array([[0, 1, 2], [0, 2, 3]])
        if np.cross(corners[1] - corners[0], corners[2] - corners[0]) @ n + np.cross(corners[2] - corners[0], corners[3] - corners[0]) @ n < 0:
            order = order[:, ::-1]
        uv = corners[:, 1:] if abs(n[0]) > .5 else np.c_[corners[:, 0], corners[:, 1] + corners[:, 2]]
        out.append(dict(texture='rs_iron', lightmap=True, positions=corners, normals=np.tile(n, (4, 1)), uv=uv, indices=order, new=True))
    return out


def housings(original, ribs, place):
    """The pale housing of each tall lamp, with the flat faces of the original.

    `original` holds the meshes of the room. `ribs` has the side and the ends of each rib. `place` turns points of the
    room into the place along the wall, the distance from the middle and the height, and its second part turns them back.
    Returns the parts, and for each rib its lens as (distance, height) of the lower and the upper end, and whether its frame is red.
    """
    there, back = place
    out, stand = [], {}
    for side, a, b in ribs:
        lens, red = [], False
        for mesh in original:
            if mesh['texture'] not in ('lhr_wall01', 'lhr_trim02', 'lhr_red01', 'lhr_lit02') or not len(mesh['points']):
                continue
            corners = (there(np.asarray(mesh['points'], float)) * [1, side, 1])[np.asarray(mesh['faces']).reshape(-1, 3)]
            low, high = corners.min(1), corners.max(1)
            used = corners[(low[:, 0] > a - .02) & (high[:, 0] < b + .02) & (low[:, 1] > 4.05) & (high[:, 1] < 5.1) & (low[:, 2] > -.46) & (high[:, 2] < 1.31)]
            if mesh['texture'] == 'lhr_lit02':
                lens.append(used.reshape(-1, 3))
            elif mesh['texture'] == 'lhr_red01':
                red |= len(used) > 8
            elif len(used):
                points = back(used.reshape(-1, 3) * [1, side, 1])
                q = points.reshape(-1, 3, 3)
                n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
                keep = np.linalg.norm(n, axis=1) > 1e-6
                points, n = q[keep].reshape(-1, 3), np.repeat(n[keep] / np.linalg.norm(n[keep], axis=1, keepdims=True), 3, 0)
                flat = np.where(abs(n[:, 2:]) > .7, points[:, :2], np.c_[points[:, 0] + points[:, 1], points[:, 2]])
                out.append(dict(texture=PLAIN, lightmap=True, positions=points, normals=n, uv=flat, indices=np.arange(len(points)).reshape(-1, 3), new=True))
        for part in dark_box(side, a, b):
            shift = back(np.zeros((1, 3)))
            out.append(part | dict(positions=back(part['positions']), normals=back(part['normals']) - shift))
        lens = np.concatenate(lens)[:, 1:]
        stand[side, a] = lens[lens[:, 1].argmin()], lens[lens[:, 1].argmax()], red
    return out, stand


def tilted(d, z, lens):
    """Moves a point of an upright lamp to the place of the original's lens. Also returns the turn."""
    foot, head = lens
    way = (head - foot) / np.linalg.norm(head - foot)
    across = np.array([way[1], -way[0]])
    return foot[0] + (z + .15) * way[0] + (d - 4.59) * across[0], foot[1] + (z + .15) * way[1] + (d - 4.59) * across[1], (way, across)


def on_ribs(parts, stand):
    """The parts of the first version without the dark boxes, and with each lamp in its housing."""
    out = []
    for part in parts:
        if part['texture'] not in HOOD + LAMP:
            out.append(part)
            continue
        points, faces, normals = part['positions'].copy(), part['indices'], part['normals'].copy()
        number, keep = carried.pieces(points, faces), np.ones(len(faces), bool)
        for n in np.unique(number):
            used = np.unique(faces[number == n])
            p = points[used]
            low, high = p.min(0), p.max(0)
            rib = next(((a, b) for a, b in RIBS if a - .05 < low[0] and high[0] < b + .05), None)
            if rib is None or abs(p[:, 1]).min() < 4.4 or low[2] < -.3 or high[2] > .9:
                continue
            side = 1 if low[1] > 0 else -1
            lens = high[2] - low[2] > .9 and abs(p[:, 1]).max() < 4.62
            if not lens:
                keep[number == n] = part['texture'] not in HOOD
                continue
            d, z, (way, across) = tilted(p[:, 1] * side, p[:, 2], stand[side, rib[0]][:2])
            points[used, 1], points[used, 2] = d * side, z
            m = normals[used]
            normals[used] = np.c_[m[:, 0], (m[:, 1] * side * across[0] + m[:, 2] * way[0]) * side, m[:, 1] * side * across[1] + m[:, 2] * way[1]]
        out.append(part | dict(positions=points, normals=normals, indices=faces[keep]))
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


def shades():
    """The shadow over the line of lamps."""
    return over_lamps(UPPER, [(side, *bay) for side in (-1, 1) for bay in bays()], lambda side, x: side > 0 and near(GONE_UPPER, x))


HATCH = -9.6545  # The middle of the round door to the crew quarters.


# The edge of the opening on that side, as the height and the distance from the middle.
OPENING = [(-1.275, 1.706), (-1.075, 2.015), (-.804, 2.323), (-.472, 2.528), (-.105, 2.631), (.275, 2.631), (.642, 2.528), (.974, 2.323), (1.245, 2.015), (1.445, 1.706)]


def hatch():
    """The ring of lamps round the door, once more on the side of the crew quarters. In the original both rings belong to the corridor.

    The opening there is wider and has straight edges, and the ring follows them.
    """
    pieces = []
    for part in carried.corridor():
        points, faces = part['positions'], part['indices']
        number = carried.pieces(points, faces)
        for n in np.unique(number):
            used, own = np.unique(faces[number == n], return_inverse=True)
            p = points[used]
            if p[:, 0].max() < -9.1 and np.hypot(p[:, 1] * .62, p[:, 2] - .09).max() < 2 and part['texture'] not in ('h2_hull', 'h2_pearl'):
                if part['texture'] == 'h2_alloy' and abs(p[:, 2]).min() > 1.1 and np.ptp(p[:, 1]) < .3:
                    continue  # The blocks at the corners do not fit the straight edges.
                pieces.append((part, p, part['normals'][used], part['uv'][used], own.reshape(-1, 3)))
    # The outer edge of the round ring at each height.
    ring = np.concatenate([p for part, p, *_ in pieces if part['texture'] == 'h2_rim' and p[:, 1].min() > 1])
    heights = np.linspace(ring[:, 2].min(), ring[:, 2].max(), 28)
    step = heights[1] - heights[0]
    edge = np.array([ring[abs(ring[:, 2] - z) < step, 1].max() for z in heights])
    edge = np.polyval(np.polyfit(heights, edge ** 2, 2), heights) ** .5
    out = []
    for part, p, normals, uv, faces in pieces:
        deep = np.interp(p[:, 0] - HATCH, [0, .19, .40, .47], [0, .17, .345, .36])  # The ring stands behind the pale edge of the opening.
        wider = np.interp(p[:, 2], *np.transpose(OPENING)) - .006 - np.interp(p[:, 2], heights, edge)
        across = p[:, 1] + wider * np.clip(p[:, 1] / 1.5, -1, 1)
        out.append(part | dict(positions=np.c_[HATCH - deep, across, p[:, 2]], normals=normals * [-1, 1, 1], uv=uv, indices=faces[:, ::-1], new=True))
    # The pale edge between the wall and the ring.
    line = np.array([(y, z) for z, y in OPENING] + [(-y, z) for z, y in OPENING[::-1]])
    for one, other in zip(line[:-1], line[1:]):
        away = np.array([-(other - one)[1], (other - one)[0]]) / np.linalg.norm(other - one)
        points = np.array([(HATCH - deep, *at) for at in (one, other) for deep in (.425, .17)])
        out.append(dict(texture=PLAIN, lightmap=True, positions=points, normals=np.tile([0, *away], (4, 1)), uv=np.c_[points[:, 0], points[:, 1] + points[:, 2]],
                        indices=np.array([[0, 1, 2], [2, 1, 3]]), new=True))
    return out


THICKPIPE = 13                                                     # The next number after the paints of hall.py.
THICK = 2.03, 2.02, .21                                            # The thick pipe of the Starboard Section, as its place across, its height and its radius.
CHANNEL = ((1.53, .050), (1.67, .075), (1.84, .050), (1.98, .075), (2.15, .060), (2.31, .080), (2.48, .055))  # The pipes in the dark channel, as their place across and their radius.
BESIDE_THICK = tuple(pipe for pipe in CHANNEL if abs(pipe[0] - THICK[0]) > THICK[2] + pipe[1])   # The thin pipes that have room beside the thick one.
SLIM = ((1.505, .032, 2.12), (1.590, .040, 2.15), (1.690, .034, 2.13))      # The thin pipes between the line of light and the thick pipe, as place across, radius and height.


def pipe(rng, x0, x1, y, z, radius, kind, sleeve=SHADE):
    """A pipe along the room, with sleeves at uneven steps."""
    ends = np.linspace(-x0, -x1, 2 if x1 - x0 < 3 else 5)
    out = [tube([(y, a, z) for a in ends], radius, kind, 12)]
    for x in np.arange(x0 + rng.uniform(.2, .9), x1 - .1, 1.6 if x1 - x0 < 3 else 2.35):
        out.append(tube([(y, -x + e, z) for e in (-.05, -.045, .045, .05)], [radius, radius * 1.18, radius * 1.18, radius], sleeve, 12))
    return out


def well_pipes(rng, a, b):
    """The pipes over one opening of the ceiling."""
    out, y = [], -.93
    while y < .90:
        radius = rng.choice([.028, .040, .055, .070])
        z = 2.03 - radius * rng.uniform(.9, 1.4)
        out += pipe(rng, a + .05, b - .05, y + radius, z, radius, rng.choice([SHADE, DARK], p=[.45, .55]))
        y += 2 * radius + rng.uniform(.004, .022)
    return out


def thick_pipe(line, radius=THICK[2]):
    """A thick pale pipe along points in the room. Every 1.2 metres it has two grooves close together."""
    line = np.asarray(line, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    groove = [(-.058, 0), (-.052, 1), (-.038, 1), (-.032, 0), (.032, 0), (.038, 1), (.052, 1), (.058, 0)]
    grooves = [(at + e, deep) for at in np.arange(.55, s[-1] - .1, 1.18) for e, deep in groove]
    at, deep = np.array(sorted(grooves + [(x, 0) for x in s if all(abs(x - g) > .012 for g, _ in grooves) and not any(abs(x - g) < .06 for g, d in grooves if d)])).T
    out = tube(np.stack([np.interp(at, s, line[:, k]) for k in range(3)], -1), radius - .010 * deep, THICKPIPE, 24)
    out.material[:, (deep[1:] > 0) & (deep[:-1] > 0)] = DARK
    return out


def slim_pipes(rng, x0, x1, side):
    """Three thin pipes between the line of light and the thick pipe."""
    return [part for y, radius, z in SLIM for part in pipe(rng, x0, x1, side * y, z, radius, SHADE, DARK)]


def thick_wells(a, b):
    """The four thick pipes over one opening of the ceiling. Only their lower half is there, because a plate hides the rest."""
    whole = [thick_pipe([(y, -a - .06, 2.045), (y, -b + .06, 2.045)], .236) for y in (-.75, -.25, .25, .75)]
    return [Grid(pipe.points[12:], pipe.flat[12:], pipe.material[12:], pipe.points[12:] - np.array([pipe.points[:, 0, 0].mean(), 0, 2.045]) * [1, 0, 1] - pipe.points[12:] * [0, 1, 0]) for pipe in whole]


def hanger(place):
    """The pale bracket that carries a thick pipe. `place` turns a distance from the middle, a place along the way and a height into a point."""
    line = np.array([(1.42, 2.32), (1.42, 1.96), (1.72, 1.775), (2.34, 1.775), (2.62, 1.94), (2.62, 2.32)])
    points, normals = [], []
    for p, q in zip(line, line[1:]):
        way = (q - p) / np.linalg.norm(q - p)
        up = np.array([-way[1], way[0]]) * .028
        corner = lambda e, t, u: place(*(lambda v: (v[0], u * .065, v[1]))((p if e < 0 else q) + (up if t > 0 else 0)))
        middle = np.mean([corner(e, t, u) for e in (-1, 1) for t in (-1, 1) for u in (-1, 1)], 0)
        for axis in range(3):
            for sign in (-1, 1):
                face = [corner(*np.insert([e, t], axis, sign)) for e, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                n = np.cross(face[1] - face[0], face[2] - face[0])
                n /= np.linalg.norm(n)
                if n @ (np.mean(face, 0) - middle) < 0:
                    n, face = -n, face[::-1]
                points += [face[k] for k in (0, 1, 2, 0, 2, 3)]
                normals += [n] * 6
    points, normals = np.array(points), np.array(normals)
    flat = np.where(abs(normals[:, 2:]) > .7, points[:, :2], points[:, [0, 2]] + points[:, [1, 1]] * [1, 0])
    return dict(texture=PLAIN, lightmap=True, new=True, positions=points, normals=normals, uv=flat / 2, indices=np.arange(len(points)).reshape(-1, 3))


def pipes():
    """The pipes over the openings of the ceiling and in the two dark channels beside the lamps."""
    rng, out = np.random.default_rng(12), []
    for a, b in OPENINGS:
        out += well_pipes(rng, a, b)
    for side in (-1, 1):
        for y, radius in CHANNEL:
            out += pipe(rng, *ENDS, side * y, 2.35 - radius, radius, DARK, DARK)
    return out


def down(texture, x0, x1, y0, y1, low, high, bevel=.006):
    """A block of the ceiling whose clean face looks down."""
    return block(texture, (x0, y0, low), (x1, y1, high), (2, -1), bevel)


def red_plates(ends, openings):
    """The red plates between the openings, with their bolts."""
    out = []
    edges = [ends[0]] + [x for hole in openings for x in hole] + [ends[1]]
    for a, b in zip(edges[::2], edges[1::2]):
        out.append(down('rs_redplate', a, b, -1.137, 1.137, 1.70, 1.80, .012))       # A little narrower than the space, because the pale beams stand at 1.14.
        for x in (a + .10, b - .10):
            for y in (-1.02, 1.02):
                for e in (-.022, .022):
                    out.append(down('rs_iron', x + e - .008, x + e + .008, y - .008, y + .008, 1.695, 1.705, .002))
    return out


def well(a, b, thick=False):
    """The frame of one opening, its dark back and the clamps that carry the pipes. Thick pipes have one pale bar under them instead."""
    out = []
    for side in (-1, 1):
        y0, y1 = sorted((side * .99, side * 1.14))
        out.append(down(PLAIN, a, b, y0, y1, 1.67, 2.06, .02))
    for x0, x1 in ((a, a + .14), (b - .14, b)):
        out.append(down(PLAIN, x0, x1, -.99, .99, 1.67, 2.06, .02))
    out.append(down('rs_iron', a, b, -1.0, 1.0, 2.045, 2.08))
    if thick:
        return out + [down(PLAIN, (a + b) / 2 - .05, (a + b) / 2 + .05, -.99, .99, 1.735, 1.795)]
    return out + [down('rs_iron', x - .035, x + .035, -.99, .99, 1.895, 1.925) for x in (a + .85, b - .85)]


def upright(side, texture, x0, x1, d0, d1, z0, z1, way, bevel=.005):
    """A block that stands beside the walls. `way` is 1 if its clean face looks away from the middle of the room."""
    return block(texture, (x0, min(side * d0, side * d1), z0), (x1, max(side * d0, side * d1), z1), (1, way * side), bevel)


def channel(side, x0, x1, spans, low=lambda x: None, edges=None, shade=True, thick=False):
    """The dark channel on one side, with the edge of the line of light and the cornice. `spans` are the parts of the cornice, and `low` gives how far one hangs down. `edges` are the parts with a red edge over the grate, if it does not run all the way. `shade` adds the soft shadows. With `thick` the clamps leave room for the thick pipe."""
    across = lambda a, b: sorted((side * a, side * b))
    out = [down('rs_iron', x0, x1, *across(1.20, 2.72), 2.36, 2.40),
           upright(side, PLAIN, x0, x1, 1.135, 1.165, 1.70, 1.80, 1),               # Low, so that the lamps can be seen from the deck.
           upright(side, PLAIN, x0, x1, 1.085, 1.105, 1.79, 1.99, 1),
           down('rs_shaded', x0, x1, *across(1.10, 1.44), 1.975, 2.00),             # Over the lines of light.
           down('rs_iron', x0, x1, *across(2.10, 2.75), -1.40, -1.36),              # Under the grates.
           *(upright(side, 'rs_frame', a, b, 2.63, 2.68, -1.38, -1.06, -1) for a, b in ([(x0, x1)] if edges is None else edges)),        # Behind the red edge.
           upright(side, 'rs_shaded', x0, x1, 1.405, 1.43, 1.945, 2.38, 1)]
    for x in np.arange(x0 + 1.2, x1, 2.36):
        out.append(down('rs_iron', x - .03, x + .03, *across(1.42, 1.78 if thick else 2.62), 2.17, 2.20))
    out.append(upright(side, 'rs_iron', x0, x1, 2.662, 2.70, 1.66, 2.38, -1))       # Behind the joints of the cornice.
    for a, b in spans:
        out += cornice(side, a, b, low(a) or 1.70, shade)
    if shade:                                                                       # The original's channel has about half of the light of the plates beside it.
        out.append(channel_shade(np.linspace(x0, x1, max(3, round((x1 - x0) / .6) + 1)), lambda d, x, z: np.stack([x, side * d, z], -1)))
    return out


def cornice(side, a, b, low=1.70, shade=True):
    """One pale block of the cornice, with its bolts. `shade` adds the shadow that grows towards its upper edge."""
    out = [upright(side, PLAIN, a + .004, b - .004, 2.61, 2.66, low, 2.38, -1, .010)]
    for z in (low + .07, 2.12):
        for x in (a + .09, b - .09):
            for e in (-.022, .022):
                out.append(upright(side, 'rs_iron', x + e - .008, x + e + .008, 2.606, 2.615, z - .008, z + .008, -1, .002))
    if shade:
        out.append(cornice_shade(np.linspace(a + .004, b - .004, max(3, round((b - a) / .6) + 1)), lambda d, x, z: np.stack([x, side * d, z], -1), low))
    return out


def channel_shade(along, place):
    """The shadow over the dark channel."""
    return soft([(2.60, 2.16), (1.45, 2.16)], along, place, lambda x, d, z: 1 - .90 * dimmed(np.full(np.shape(x), .56)), above=.002)


def cornice_shade(along, place, low=1.70):
    """The shadow on the cornice, which grows towards its upper edge."""
    keep = lambda x, d, z: 1 - .90 * dimmed(np.interp(z, (low, 1.95, 2.15, 2.38), (.95, .72, .50, .30)))
    return soft([(2.61, low), (2.61, 2.157)], along, place, keep, above=.010)      # The shadow over the channel begins there. Two layers would darken the rest twice.


def ceiling():
    """The flat parts of the ceiling, in the room."""
    out = red_plates(ENDS, OPENINGS)
    for x0, x1 in ((ENDS[0] - .06, ENDS[0] + .035), (ENDS[1] - .035, ENDS[1] + .06)):         # Over the doors.
        out.append(down(PLAIN, x0, x1, -2.66, 2.66, 1.635, 1.78))
    for a, b in OPENINGS:
        out += well(a, b)
    for x0, x1 in ((ENDS[0] - .04, ENDS[0] + .02), (ENDS[1] - .02, ENDS[1] + .04)):         # The ends of the dark channels.
        out.append(block('rs_iron', (x0, -2.70, 1.95), (x1, 2.70, 2.42), (0, 1 if x0 < 0 else -1), .003))
    spans = [(x0, x1) for x0, x1, _ in panels()] + RIBS
    for side in (-1, 1):
        out += channel(side, *ENDS, spans, lambda x: near(LOW_CORNICE, x) if side > 0 else None)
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


def cover(kind, one, other):
    """A cover on the deck, as its shapes and the way to its place."""
    curve, wide, turn, shift = lying(one, other)
    half = wide / 2
    shapes = door(slatted if kind == SLATS else service, curve, -half - JOINT / 2 + .004, half + JOINT / 2 - .004)
    # The thick frame behind the cover, and its perforated back.
    shapes.append(plate(curve, -half, half, .004, .004, HULL, PERFORATED, -.13))
    behind = Curve((curve.q - curve.inside * .13)[::-1])
    shapes.append(plate(behind, -half, half, .001, .001, PERFORATED, PERFORATED, 0))
    return shapes, turn, shift


def loose():
    """The four covers on the deck."""
    return [cover(*part) for part in LOOSE]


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
        # The ends of those lines shine on the door to the crossing.
        lamp((8.1, side * 1.26, 1.80), WHITE * .55, 3.4, (.85, 0, -.53), (0, 1, 0), .3)
        # The ring of lamps on the crew quarters' side of the round door.
        lamp((HATCH - .28, side * 2.45, .1), WHITE * .45, 2.2, (0, -side, 0), UP, .5)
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


def tinted(folder, source_name, name, colour, replace=False):
    """A paint again in another colour. `colour` is multiplied with the old one."""
    if not replace and (folder / f'{name}.tga').exists():
        raise SystemExit(f'Another surface already uses the paint {name}.')
    for part in ('_n', '_rm', '_h', ''):
        source = folder / f'{source_name}{part}.tga'
        if source.exists():
            picture = paint.read(source).copy()
            if not part:
                picture[..., :3] = np.clip(picture[..., :3] * colour, 0, 1)
            paint.tga(folder / f'{name}{part}.tga', picture)
    for part in ('.txi', '_h.txi'):
        source = folder / f'{source_name}{part}'
        if source.exists():
            (folder / f'{name}{part}').write_text(source.read_text().replace(source_name, name))


def pale_fields(folder, name='h2_passdeck', gain=1.06):
    """Makes the sunk fields of the deck paler than the rest, as on the original."""
    picture = paint.read(folder / f'{name}.tga').copy()
    high, wide = picture.shape[:2]
    mask = Image.new('L', (wide, high))
    draw = ImageDraw.Draw(mask)
    size = wide / 2 / 350  # The paint holds the pattern twice in both ways. The numbers below are its 350ths.
    for x0 in (0, 350):
        for y0 in (0, 350):
            fill = lambda points: draw.polygon([((x0 + x) * size, (y0 + y) * size) for x, y in points], fill=255)
            fill([(133, 10), (217, 10), (217, 338), (133, 338)])
            draw.ellipse([(x0 + 90) * size, (y0 + 90) * size, (x0 + 260) * size, (y0 + 260) * size], fill=255)
            for bar in ([(12, 26), (129, 26), (129, 29), (94, 45), (12, 45)], [(12, 69), (62, 69), (45, 86), (34, 107), (26, 130), (12, 130)]):
                for turn in (lambda x, y: (x, y), lambda x, y: (350 - x, y), lambda x, y: (x, 350 - y), lambda x, y: (350 - x, 350 - y)):
                    fill([turn(*point) for point in bar])
    share = np.asarray(mask.filter(ImageFilter.GaussianBlur(1.2 * size)), float)[..., None] / 255
    picture[..., :3] = np.clip(picture[..., :3] * (.985 + (gain - .985) * share), 0, 1)
    paint.tga(folder / f'{name}.tga', picture)


def shining(folder, names=('h2_white', 'h2_guide', 'h2_lens', 'h2_cove'), strength=.7):
    """Gives the glass of the lamps a map of its glow. Without the map a lamp that is on looks light grey under ray tracing."""
    for name in names:
        paint.tga(folder / f'{name}_e.tga', paint.read(folder / f'{name}.tga')[..., :3])
        (folder / f'{name}_e.txi').write_text(f'emissive_strength {strength}\n')


def paints(folder):
    pale_fields(folder)
    tinted(folder, 'h2_passdeck', 'rs_corrdeck', .87)  # The deck of this corridor is darker than that of the crossing.
    shining(folder)
    trims.worn_paint(folder, name=PLAIN, base=(.82, .83, .79))
    trims.worn_paint(folder, name='rs_lilac', base=(.60, .59, .65))  # The pipes beside the droid.
    trims.worn_paint(folder, name='rs_lilacdark', base=(.25, .245, .28))
    perforated_paint(folder)
    tinted(folder, 'rs_frame', 'rs_maroon', .50)
    tinted(folder, 'rs_frame', 'rs_redplate', (1.35, 1.8, 1.45))  # The ceiling gets only the light that the deck throws back.
    tinted(folder, 'rs_frame', 'rs_crimson', (1.35, 1.6, 1.3), replace=True)  # The crew quarters use this red too.
    tinted(folder, 'h2_frame', 'h2_redwall', (1.35, 1.59, 1.3))
    tinted(folder, 'h2_claret', 'h2_crimson', (1.3, 1.47, 1.18))
