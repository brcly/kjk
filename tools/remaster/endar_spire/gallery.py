"""The gallery of the escape pods on the Endar Spire (`m01ab_12a` in `end_m01ab`), the last room of the ship.

The brief is docs/remaster/endar-spire-gallery.md. The five bays of the pods, the ribs, the desks and both ends came along from the
first version with new paints. The panels of the curved wall in the west are new. Lengths are metres.
"""
import shutil

import numpy as np

import carried
import corridor
import hall
import paint
import station
from bedwall import GLOW
from fittings import Curve, Door, over_faces
from lamps import ACROSS, ALONG, UP
from power import strip
from station import WHITE

ROOM = 'm01ab_12a'
LEVEL = .365                               # The brightness of the whole room.
FIELDS = [(-8.33, -6.59), (-5.74, -4.05), (-3.97, -2.28), (-1.43, .26), (.35, 2.04), (2.89, 4.58), (4.66, 6.35), (7.20, 8.92)]
STRIPS = [(-6.59, -5.74), (-2.28, -1.43), (2.04, 2.89), (6.35, 7.20)]        # The strips with pipes between them.
UPPER = ([(4.549, 1.794), (4.400, 2.063), (4.232, 2.366)], [(4.227, 2.372), (3.767, 2.754), (3.121, 2.975)])      # Two rows with slats.
LOWER = ([(4.549, 1.181), (4.420, .895), (4.232, .609), (4.000, .400)], [(4.000, .392), (3.767, .221), (3.460, .085), (3.121, .004)])     # Two rows.
RED = [(4.530, 1.205), (4.530, 1.770)]     # The red strip between them.
COLD = np.array([.86, 1.0, .98])
AMBER = np.array([1.0, .80, .48])
PODS = (-5.40, -1.93, 5.00)                # The open pods. A round door closes the fourth one.
RINGS = [(5.415, .56), (6.19, .15), (6.965, -.26)]        # The middle of each ring of lamps in a pod.
INTO = np.array([.884, 0, -.468])          # The way into the pods.
LAMPS = 18                                 # The lamps of one ring.
BAYS = (-5.40, -1.93, 1.52, 5.00)


# The dark plate in the closed doorway in the south.
BACK = station.sheet('rs_galback', [(-1.75, -8.288, .60), (2.10, -8.288, .60), (2.10, -8.288, 2.15), (-1.75, -8.288, 2.15)], (0, 1, 0))

# The brown strip between the wall in the west and the deck.
SILL = station.sheet('rs_deskbrown', [(-3.20, -8.33, .012), (-3.01, -8.33, .012), (-3.01, 8.93, .012), (-3.20, 8.93, .012)], (0, 0, 1))

# The plate under the sill of the north door. It closes the slit between this deck and that of the power hall.
UNDER = station.sheet('rs_iron', [(-2.0, 8.88, -.012), (2.5, 8.88, -.012), (2.5, 9.95, -.012), (-2.0, 9.95, -.012)], (0, 0, 1))

# The pale floor beyond the last bay in the north, and the narrow strip beyond the first one in the south.
ENDS = [station.sheet('rs_worn', [(1.627, a, 0), (3.66, a, 0), (3.66, b, 0), (1.627, b, 0)], (0, 0, 1)) for a, b in ((6.25, 7.268), (-6.662, -6.555))]


# The share of its brightness that both end walls keep at each height, as in the original.
END_SHADE = [(0, .74), (.5, .90), (1.0, 1), (1.7, .96), (2.3, .72), (2.95, .52)]


def end_shades(parts):
    """The soft shadows on the walls round both doors."""
    keep, out = lambda p: np.interp(p[:, 2], *zip(*END_SHADE)), []
    for part in parts:
        if part['texture'] == 'rs_worn':
            middle = part['positions'][part['indices']].mean(1)[:, 1]
            for chosen, facing in ((middle > 8.8, (0, -1, 0)), (middle < -8.2, (0, 1, 0))):
                if chosen.any():
                    out.append(over_faces(part | dict(indices=part['indices'][chosen]), facing, keep))
    return [shade for shade in out if len(shade['indices'])]


def tubes(part):
    """The lamps at the feet of the poles are plain white glass."""
    if part['texture'] != GLOW:
        return [part]
    middle = part['positions'][part['indices']].mean(1)
    feet = (abs(middle[:, 0] - 2.635) < .10) & (middle[:, 2] > .37) & (middle[:, 2] < 1.06)
    return [part | dict(indices=part['indices'][~feet]), part | dict(texture='h2_white', indices=part['indices'][feet], uv=np.full((len(part['positions']), 2), .5))]


def without_strips(part):
    """The strips with pipes in the curved wall of the first version stopped at a box in the middle. `pipes` builds them anew."""
    if part['texture'] == 'rs_slate':              # The dark sheet behind the wall cut through the upper ends of the panels. `pipes` brings another one.
        middle = part['positions'][part['indices']].mean(1)
        return part | dict(indices=part['indices'][(middle[:, 0] > -2.95) | (middle[:, 2] < -.02) | (middle[:, 2] > 3.0)])
    if part['texture'] not in ('h2_alloy', 'h2_iron', 'rs_palepipe'):
        return part
    middle = part['positions'][part['indices']].mean(1)
    gone = (middle[:, 0] < -2.4) & np.any([(middle[:, 1] > a - .03) & (middle[:, 1] < b + .03) for a, b in STRIPS], 0)
    return part | dict(indices=part['indices'][~gone])


def pipes():
    """The pipes of the strips in the curved wall. They run from the deck to the ceiling without a stop, as in the original."""
    rng, out = np.random.default_rng(12), []
    curve = Curve([(3.121, .004), (3.460, .085), (3.767, .221), (4.000, .396), (4.232, .609), (4.420, .895), (4.549, 1.181), (4.549, 1.794), (4.232, 2.366), (3.767, 2.754), (3.121, 2.975)], round_m=.30)
    s = np.linspace(0, curve.length, 41)
    line, inward = curve.at(s), curve.normal(s)
    if (inward[20] @ (np.array([3.0, 1.5]) - line[20])) < 0:
        inward = -inward
    turn = np.linspace(0, 2 * np.pi, 11)
    y, back = np.arange(-8.34, 8.95, .432), line - inward * .11         # The dark sheet behind the panels and the pipes.
    points = np.stack(np.broadcast_arrays(-back[:, None, 0], y, back[:, None, 1]), -1)
    k = (np.arange(40)[:, None] * len(y) + np.arange(len(y) - 1)).reshape(-1, 1)
    faces = np.concatenate([k + [0, len(y), len(y) + 1], k + [0, len(y) + 1, 1]])
    p, n = points.reshape(-1, 3), np.repeat(np.c_[-inward[:, 0], np.zeros(41), inward[:, 1]], len(y), 0)
    if np.cross(p[faces[0, 1]] - p[faces[0, 0]], p[faces[0, 2]] - p[faces[0, 0]]) @ n[0] < 0:
        faces = faces[:, ::-1]
    out.append(dict(texture='rs_slate', lightmap=True, new=True, positions=p, normals=n, uv=np.c_[np.tile(y, 41), np.repeat(s, len(y))] / 2, indices=faces))

    def tube(y, radius, deep, paint, where=slice(None)):
        middle, side = (line - inward * deep)[where], inward[where]
        points = np.stack([-(middle[:, None, 0] + side[:, None, 0] * radius * np.cos(turn)), np.broadcast_to(y + radius * np.sin(turn), (len(middle), 11)), middle[:, None, 1] + side[:, None, 1] * radius * np.cos(turn)], -1)
        normals = (points - np.stack([-middle[:, 0], np.full(len(middle), y), middle[:, 1]], -1)[:, None]) / radius
        k = (np.arange(len(middle) - 1)[:, None] * 11 + np.arange(10)).reshape(-1, 1)
        faces = np.concatenate([k + [0, 11, 12], k + [0, 12, 1]])
        p, n = points.reshape(-1, 3), normals.reshape(-1, 3)
        if np.cross(p[faces[0, 1]] - p[faces[0, 0]], p[faces[0, 2]] - p[faces[0, 0]]) @ n[faces[0, 0]] < 0:
            faces = faces[:, ::-1]
        out.append(dict(texture=paint, lightmap=True, new=True, positions=p, normals=n, uv=np.c_[np.tile(turn * radius, len(middle)), np.repeat(s[where], 11)] / 2, indices=faces))

    for a, b in STRIPS:
        y = a + .055
        while y < b - .06:
            radius = rng.choice([.020, .026, .034, .048], p=[.30, .35, .20, .15])
            tube(y + radius, radius, .05 + rng.uniform(0, .02), 'rs_galpale' if rng.random() < .68 else 'rs_galpipe')
            y += 2 * radius + rng.uniform(.004, .018)
        for low, high, paint in ((0, .74, 'rs_galred'), (curve.length - .69, curve.length, 'rs_galbrown')):      # The original has a red plate at the foot and a brown one under the ceiling.
            q, facing = curve.at(np.linspace(low, high, 9)), curve.normal(np.linspace(low, high, 9))
            facing = facing if facing[0] @ inward[np.argmin(abs(s - low))] > 0 else -facing
            q = q + facing * .016
            points = np.stack([np.c_[-q[:, 0], np.full(9, y), q[:, 1]] for y in (a, b)], 1).reshape(-1, 3)
            normals = np.repeat(np.c_[-facing[:, 0], np.zeros(9), facing[:, 1]], 2, 0)
            k = np.arange(8)[:, None] * 2
            faces = np.concatenate([k + [0, 1, 3], k + [0, 3, 2]])
            if np.cross(points[faces[0, 1]] - points[faces[0, 0]], points[faces[0, 2]] - points[faces[0, 0]]) @ normals[0] < 0:
                faces = faces[:, ::-1]
            out.append(dict(texture=paint, lightmap=True, new=True, positions=points, normals=normals, uv=np.c_[points[:, 1], np.repeat(np.linspace(low, high, 9), 2)] / 2, indices=faces))
            rim = low or high                                           # The edge towards the pipes gets a narrow face.
            edge, out_ = curve.at(np.array([rim]))[0], curve.normal(np.array([rim]))[0]
            out_ = out_ if out_ @ inward[np.argmin(abs(s - rim))] > 0 else -out_
            back = edge - out_ * .06
            front = edge + out_ * .016
            along = curve.at(np.array([min(rim + .01, curve.length)]))[0] - curve.at(np.array([rim - .01]))[0]
            along = along / np.linalg.norm(along) * (1 if not low else -1)
            out.append(station.sheet('rs_galbrown', [(-front[0], a, front[1]), (-front[0], b, front[1]), (-back[0], b, back[1]), (-back[0], a, back[1])], (-along[0], 0, along[1])))
        for at in (11, 18, 25, 31):                                     # Flat clamps over some of the pipes.
            wide, first = rng.uniform(.35, .75) * (b - a), rng.uniform(.03, .2)
            y0, y1 = a + first * (b - a), min(b - .03, a + first * (b - a) + wide)
            q = [line[at + k] + inward[at + k] * .014 for k in (0, 1)]
            q[1] = q[0] + (q[1] - q[0]) * .42
            face = np.array([(-q[0][0], y0, q[0][1]), (-q[0][0], y1, q[0][1]), (-q[1][0], y1, q[1][1]), (-q[1][0], y0, q[1][1])])
            out.append(station.sheet('rs_galpale', face, (inward[at][0] * -1, 0, inward[at][1])))
    return out


DESKS = (-3.466, 0, 3.466, 6.932)          # How far each desk stands from the one in the middle.
FRONT = [(2.204, -.006), (2.312, .069), (2.495, .209), (2.705, .406), (2.739, .443), (2.915, .674), (2.999, .876)]     # The sloped front of a desk, as in the original.


def without_fronts(part):
    """The desks of the first version had a dark box and two small blocks in front. `fronts` builds the original's shape."""
    if part['texture'] not in ('rs_worn', 'h2_iron', 'h2_alloy'):
        return part
    points, faces = part['positions'], part['indices']
    number, gone = carried.pieces(points, faces), np.zeros(len(faces), bool)
    for n in np.unique(number):
        p = points[faces[number == n]].reshape(-1, 3)
        low, high = p.min(0), p.max(0)
        if min(abs((low[1] + high[1]) / 2 - y + .183) for y in DESKS) > .25 or low[0] < 2.17 or high[0] > 3.06:
            continue
        block = part['texture'] == 'rs_worn' and abs(high[2] - .657) < .01
        box = part['texture'] == 'h2_iron' and abs(low[0] - 2.80) < .01
        plate = part['texture'] == 'h2_alloy' and high[2] < .05
        gone |= (number == n) & (block or box or plate)
    return part | dict(indices=faces[~gone])


def fronts():
    """The sloped fronts of the desks. Each has two pale plates with a groove between them, and a brown pad in a frame above."""
    line = np.array(FRONT)
    way = np.gradient(line, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    line = line + np.c_[-way[:, 1], way[:, 0]] * .010                    # A little in front of the body.
    out = []

    def plate(texture, a, b, y0, y1, facing=None):
        """A flat piece between two places on the front."""
        run = (b - a) / np.linalg.norm(b - a)
        out.append(station.sheet(texture, [(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])], facing or (-run[1], 0, run[0])))

    def wall(texture, a, b, y, deep, side):
        """A narrow face that runs back into the desk."""
        out.append(station.sheet(texture, [(a[0], y, a[1]), (b[0], y, b[1]), (b[0] + deep, y, b[1]), (a[0] + deep, y, a[1])], (0, side, 0)))

    for dy in DESKS:
        for n, (a, b) in enumerate(zip(line, line[1:])):
            if n == 3:                                                    # The narrow joint across the front.
                plate('rs_galrib', a + [.012, 0], b + [.012, 0], dy - .442, dy + .076)
                out.append(station.sheet('rs_galrib', [(a[0], dy - .442, a[1]), (a[0], dy + .076, a[1]), (a[0] + .06, dy + .076, a[1]), (a[0] + .06, dy - .442, a[1])], (0, 0, 1)))
                out.append(station.sheet('rs_galrib', [(b[0], dy - .442, b[1]), (b[0], dy + .076, b[1]), (b[0] + .06, dy + .076, b[1]), (b[0] + .06, dy - .442, b[1])], (0, 0, -1)))
            elif n == 5:                                                  # The frame round the brown pad.
                at = lambda t: a + (b - a) * t
                for t0, t1, y0, y1 in ((0, .10, -.442, .076), (.90, 1, -.442, .076), (.10, .90, -.442, -.392), (.10, .90, .026, .076)):
                    plate('rs_galdesk', at(t0), at(t1), dy + y0, dy + y1)
                plate('rs_galbrown', at(.10) + [.011, 0], at(.90) + [.011, 0], dy - .392, dy + .026)
                wall('rs_galdesk', at(.10), at(.90), dy - .392, .035, 1)
                wall('rs_galdesk', at(.10), at(.90), dy + .026, .035, -1)
                for t, facing in ((.10, 1), (.90, -1)):
                    q = at(t)
                    out.append(station.sheet('rs_galdesk', [(q[0], dy - .392, q[1]), (q[0], dy + .026, q[1]), (q[0] + .035, dy + .026, q[1]), (q[0] + .035, dy - .392, q[1])], (0, 0, facing)))
            else:
                for y0, y1 in ((-.442, -.209), (-.158, .076)):
                    plate('rs_galdesk', a, b, dy + y0, dy + y1)
                plate('rs_galrib', a + [.013, 0], b + [.013, 0], dy - .209, dy - .158)
                wall('rs_galdesk', a, b, dy - .209, .013, 1)
                wall('rs_galdesk', a, b, dy - .158, .013, -1)
            back = [.031, 0]                                              # The bevelled edges and the sides.
            for y, side in ((-.442, -1), (.076, 1)):
                p, q = a if n != 3 else a + [.02, 0], b if n != 3 else b + [.02, 0]
                run = (b - a) / np.linalg.norm(b - a)
                facing = np.array([-run[1] * .7, side * .7, run[0] * .7])
                edge = [(p[0], dy + y, p[1]), (q[0], dy + y, q[1]), (q[0] + back[0], dy + y + side * .023, q[1]), (p[0] + back[0], dy + y + side * .023, p[1])]
                sheet = station.sheet('rs_galdesk', edge, facing)
                out.append(sheet | dict(uv=np.array([(p[0], 0), (q[0], 0), (q[0], .03), (p[0], .03)]) / 2))
                far = 3.125 if b[1] < .70 else 2.990
                if far > q[0] + back[0]:
                    out.append(station.sheet('rs_galdesk', [(p[0] + back[0], dy + y + side * .022, p[1]), (q[0] + back[0], dy + y + side * .022, q[1]), (far, dy + y + side * .022, q[1]), (far, dy + y + side * .022, p[1])], (0, side, 0)))
    return out


CLOSED = np.array([RINGS[0][0], 1.52, RINGS[0][1]])       # The middle of the closed pod's hatch.
OVER = np.array([.468, 0, .884])                          # The way up on the hatch.


def on_hatch(points):
    """How deep points lie behind the middle of the closed hatch, and how far from its axis."""
    d = points - CLOSED
    return d @ INTO, np.hypot(d[..., 1], d @ OVER)


def without_hatch(part):
    """The hatch of the first version had brown wedges. `hatch` builds the fields of the original. The southern doorway gets a plain back."""
    if part['texture'] == 'rs_galfloor':
        south = part['positions'][part['indices']].mean(1)[:, 1] < -8.2
        if south.any():
            return [part | dict(indices=part['indices'][~south]), part | dict(texture='rs_galback', indices=part['indices'][south])]
    if part['texture'] not in ('rs_galcheek', 'rs_deskbrown', 'h2_seal', 'h2_alloy', 'h2_rim', 'h2_iron'):
        return [part]
    deep, wide = on_hatch(part['positions'][part['indices']])
    gone = (wide.max(1) < .845) & (deep.min(1) > .15) & (deep.max(1) < .33)
    if part['texture'] == 'rs_deskbrown':                                 # The wedges reach under the ring round the hatch.
        gone |= (wide.min(1) < .83) & (deep.min(1) > .15) & (deep.max(1) < .33)
    return [part | dict(indices=part['indices'][~gone])]


def hatch():
    """The face of the closed pod's hatch: a hub, brown fields, pale plates outside them, and six pale spokes."""
    out = []

    def sector(texture, a0, a1, r0, r1, deep, back=.200):
        """A plate between two angles and two distances from the middle, with narrow edges."""
        turn = np.linspace(a0, a1, max(3, int((a1 - a0) / 4)))
        cos, sin = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        ring = lambda r, d: CLOSED + r * (cos[:, None] * OVER + sin[:, None] * np.array([0, 1.0, 0])) + d * INTO
        away = cos[:, None] * OVER + sin[:, None] * np.array([0, 1.0, 0])
        side = lambda n: (-sin[n] * OVER + cos[n] * np.array([0, 1.0, 0]))

        def band(p, q, facing):
            k, count = np.arange(len(p) - 1)[:, None], len(p)
            points, faces = np.concatenate([p, q]), np.concatenate([k + [0, 1, count + 1], k + [0, count + 1, count]])
            normals = np.tile(np.broadcast_to(facing, p.shape), (2, 1))
            if np.cross(points[faces[0, 1]] - points[faces[0, 0]], points[faces[0, 2]] - points[faces[0, 0]]) @ normals[0] < 0:
                faces = faces[:, ::-1]
            out.append(dict(texture=texture, lightmap=True, new=True, positions=points, normals=normals, uv=np.c_[points[:, 1], points @ OVER] / 2, indices=faces))

        band(ring(r0, deep), ring(r1, deep), -INTO)
        band(ring(r1, deep), ring(r1, back), away)
        if r0 > .05:
            band(ring(r0, deep), ring(r0, back), -away)
        for n, way in ((0, -1), (-1, 1)):
            band(np.array([ring(r0, deep)[n], ring(r1, deep)[n]]), np.array([ring(r0, back)[n], ring(r1, back)[n]]), side(n) * way)

    sector('rs_galbrown', 0, 360, .001, .800, .200, .201)
    sector('rs_galhatch', 0, 360, .800, .850, .200, .201)
    for n in range(6):
        middle = 60 * n
        sector('rs_galhatch', middle + 1, middle + 59, .012, .245, .184)                 # The hub.
        sector('rs_galhatch', middle - 7.6, middle + 7.6, .290, .795, .170)              # A spoke.
        sector('rs_galdark', middle + 9.5, middle + 50.5, .275, .520, .191)              # A brown field.
        sector('rs_galhatch', middle + 9.5, middle + 50.5, .530, .795, .182)              # The pale plate outside it.
        for a, r in ((20, .70), (38, .62)):
            sector('rs_galrib', middle + a, middle + a + 3.2, r, r + .009, .1805, .182)
    return out


def screens():
    """The small dim screens on two of the desks."""
    front = lambda z: 2.874 + (z - .685) * .474
    out = []
    for y in (.10, -3.37):
        part = station.sheet('rs_dimscreen', [(front(.705), y + .025, .705), (front(.888), y + .025, .888), (front(.888), y + .455, .888), (front(.705), y + .455, .705)], (-.90, 0, .43))
        out.append(part | dict(uv=np.array([(.999, .499), (.999, .001), (.001, .001), (.001, .499)])))
    return out


DOORWAY, SOUTHWALL = .163, -8.30        # The middle of the closed doorway in the south, and the wall there.


def in_south(part):
    """A part of the hall's west end in the closed doorway in the south. The original has the same shapes in both places."""
    key = 'positions' if 'positions' in part else 'points'
    p, n = np.asarray(part[key], float), np.asarray(part['normals'], float)
    return part | {key: np.stack([DOORWAY + hall.AXIS - p[..., 1], SOUTHWALL + p[..., 0] - hall.WEST, p[..., 2]], -1), 'normals': np.stack([-n[..., 1], n[..., 0], n[..., 2]], -1)}


def without_south(part):
    """The plain rings and the shutter of the first version go."""
    if part['texture'] not in ('h2_rim', 'h2_alloy', 'h2_iron', 'h2_belt', 'h2_seal', 'rs_galback', 'rs_deskbrown', 'rs_shadered'):
        return part
    middle = part['positions'][part['indices']].mean(1)
    x, z = abs(middle[:, 0] - DOORWAY), middle[:, 2] - 1.36
    inside = np.where(x < 1.1625, abs(z) < 1.45, np.hypot(x - 1.1625, z) < 1.55)
    return part | dict(indices=part['indices'][~(inside & (middle[:, 1] < -7.6) & (middle[:, 1] > -8.45))])


def parts():
    # The pressed lines on the floors of the bays are as large as those on the deck.
    old = [part | dict(uv=part['uv'] * .42) if part['texture'] == 'rs_galfloor' else part for whole in carried.corridor('gallery') for piece in tubes(without_fronts(without_strips(whole))) for part in without_hatch(piece)]
    old = [part for part in map(without_south, old) if len(part['indices'])] + pipes() + [in_south(part) | dict(new=True) for part in hall.west_bolts() + hall.cases()]
    return old + end_shades(old) + [ring(y, x, z) for y in PODS for x, z in RINGS] + [BACK, SILL, UNDER] + ENDS + screens() + fronts() + hatch()


def ring(y, x, z):
    """One ring of lamps in a pod, with small gaps between them. It faces the room."""
    side, up = np.array([0, 1.0, 0]), np.cross([0, 1.0, 0], INTO)
    points, faces = [], []
    for n in range(LAMPS):
        turns = np.linspace(n + .06, n + .94, 5) * 2 * np.pi / LAMPS
        first = len(points)
        for turn in turns:
            for far in (.915, .962):
                points.append(np.array([x, y, z]) - INTO * .040 + far * (np.cos(turn) * side + np.sin(turn) * up))
        for k in range(0, 8, 2):
            faces += [(first + k, first + k + 1, first + k + 3), (first + k, first + k + 3, first + k + 2)]
    points, faces = np.array(points), np.array(faces)
    a, b, c = points[faces[0]]
    if np.cross(b - a, c - a) @ INTO > 0:
        faces = faces[:, ::-1]
    return dict(texture=GLOW, lightmap=False, new=True, positions=points, normals=np.tile(-INTO, (len(points), 1)), uv=points[:, 1:] / 2, indices=faces)


def aisle(part):
    """The deck of the aisle. The bays have floors of their own."""
    middle = part['positions'][part['indices']].mean(1)
    return part | dict(new=True, indices=part['indices'][(middle[:, 0] < 1.64) | (middle[:, 1] < -6.57) | (middle[:, 1] > 6.26)])


def sunken(curve, y, low, high, v0, v1):
    """The plain door with a sunken field and one small handle."""
    door = Door(curve, y, low, high, v0, v1)
    door.field(.17 * door.tall, .66 * door.tall, .14, .86, (.09, .09, .09, .09))
    door.handle(.46 * door.tall, .5)
    door.bolts()
    return door.parts


def groups():
    """The panels and the red strips of the curved wall."""
    walls = []
    for low, high in FIELDS:
        edges = np.linspace(-high, -low, 3)                               # The wall runs from north to south.
        for x0, x1 in zip(edges, edges[1:]):
            x0, x1 = x0 - .004, x1 + .004                                 # The joints are as narrow as in the original.
            for row in UPPER:
                walls += corridor.door(corridor.slatted, corridor.wall(row, -1), x0, x1)
            for row in LOWER:
                walls += corridor.door(sunken, corridor.wall(row, -1), x0, x1)
        walls += strip(corridor.wall(RED, -1), -high, -low)
    return [(walls, lambda mesh: mesh), ([hall.west_frame(), hall.shutter()] + hall.conduits(), in_south)]


def lights(offset):
    """One light for every lamp that can be seen."""
    out = []

    def lamp(at, colour, radius, aim, way=(0, 0, 0), half=0.0, cone=0, air=0):
        out.append(dict(at=np.add(at, offset), colour=np.asarray(colour), radius=radius, aim=aim, cone=cone, way=way, half=half, air=air))

    for y, share in ((-6.3, .30), (-3.1, .58), (.2, .62), (3.5, .62), (6.8, .62)):       # The white fields between the red ones on the ceiling.
        lamp((-.75, y, 2.80), WHITE * share, 4.4, (0, 0, -1), ACROSS, 1.2, air=.3)
    for y in (-5.5, -1.5, 2.5, 6.5):                                      # The deck throws its light on the curved wall in the west.
        lamp((-1.6, y, .5), WHITE * .13, 3.4, (-1, 0, .1), ALONG, 1.6)
    for y in (-5.8, -2.0, 1.8, 5.6):                                      # The deck also throws light up to the ceiling.
        lamp((-1.2, y, .9), WHITE * .20, 3.4, (0, 0, 1), ALONG, 1.6)
    for y in BAYS:
        lamp((4.0, y, 2.35), COLD * 1.45, 3.2, (.2, 0, -1), ALONG, .6)      # The lamp over each hatch.
        lamp((4.35, y, -.15), COLD * 1.1, 2.4, (.1, 0, 1), ALONG, .8)      # The line of lamps in front of it.
    for y in PODS:
        lamp((5.9, y, .35), COLD * .6, 2.4, (-1, 0, .3))                  # The rings in the pod.
    for y in (-7.5, 7.8):                                                 # The amber screens in both corners.
        lamp((4.15, y, .75), AMBER * .16, 1.9, (-.7, 0, .7), ALONG, .5)
    lamp((0, 8.3, 1.6), WHITE * .55, 2.8, (0, 1, .1), ACROSS, .8, .5)       # The light on the door.
    return out


DARKENED = [(corridor.SHIP_LAMPS + ('lhr_wall07', 'lhr_wall08', 'lhr_panl02', 'lhr_red02'), (x, y, 1.5), 3.9) for x in (-3, 0, 3, 6.5) for y in (-6.5, -3.5, -.5, 2.5, 5.5, 8.5)]


def paints(folder):
    for source, name, colour in (('rs_worn', 'rs_galcheek', (134, 148, 146)), ('rs_worn', 'rs_galdesk', (186, 198, 200)), ('rs_worn', 'rs_galhatch', (138, 152, 151)), ('rs_worn', 'rs_galback', (128, 138, 142)), ('rs_worn', 'rs_galdark', (84, 62, 64)), ('rs_worn', 'rs_galrib', (40, 48, 49)), ('rs_worn', 'rs_galtop', (30, 35, 36)),
                                 ('h2_passdeck', 'rs_galdeck', (162, 168, 170)), ('h2_passdeck', 'rs_galfloor', (120, 130, 132)),
                                 ('rs_rosered', 'rs_galred', (120, 72, 82)), ('rs_deskbrown', 'rs_galbrown', (92, 72, 72)), ('rs_worn', 'rs_galpole', (66, 54, 57)), ('rs_worn', 'rs_galpipe', (118, 126, 130)), ('rs_worn', 'rs_galpale', (206, 214, 218))):
        station.tinted(folder, source, name, colour)
    picture = paint.read(folder / 'rs_screens.tga')[..., :3]
    paint.tga(folder / 'rs_dimscreen.tga', picture * [.42, .46, .50])              # Without the map of its glow, so the screens stay dim.
    for picture in folder.glob('rs_screens*'):                            # A copy, so that the lamp rules can name the screens of this room.
        shutil.copyfile(picture, folder / picture.name.replace('rs_screens', 'rs_galscreen'))
