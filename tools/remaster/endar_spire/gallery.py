"""The gallery of the escape pods on the Endar Spire (`m01ab_12a` in `end_m01ab`), the last room of the ship.

The brief is docs/remaster/endar-spire-gallery.md. The five bays of the pods, the ribs, the desks and both ends came along from the
first version with new paints. The panels of the curved wall in the west are new. Lengths are metres.
"""
import shutil

import numpy as np

import carried
import corridor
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
UPPER = [(4.549, 1.794), (4.232, 2.366), (3.767, 2.754), (3.121, 2.975)]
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
BACK = station.sheet('rs_galfloor', [(-1.75, -8.288, .60), (2.10, -8.288, .60), (2.10, -8.288, 2.15), (-1.75, -8.288, 2.15)], (0, 1, 0))

# The brown strip between the wall in the west and the deck.
SILL = station.sheet('rs_deskbrown', [(-3.20, -8.33, .012), (-3.01, -8.33, .012), (-3.01, 8.93, .012), (-3.20, 8.93, .012)], (0, 0, 1))

# The plate under the sill of the north door. It closes the slit between this deck and that of the power hall.
UNDER = station.sheet('rs_iron', [(-2.0, 8.88, -.012), (2.5, 8.88, -.012), (2.5, 9.95, -.012), (-2.0, 9.95, -.012)], (0, 0, 1))

# The pale floor beyond the last bay in the north, and the narrow strip beyond the first one in the south.
ENDS = [station.sheet('rs_worn', [(1.627, a, 0), (3.66, a, 0), (3.66, b, 0), (1.627, b, 0)], (0, 0, 1)) for a, b in ((6.25, 7.268), (-6.662, -6.555))]


# The share of its brightness that both end walls keep at each height, as in the original.
END_SHADE = [(0, .62), (.5, .82), (1.0, 1), (1.7, .96), (2.3, .72), (2.95, .52)]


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
        for at in (4, 11, 18, 25, 32, 37):                             # Flat clamps over some of the pipes.
            wide, first = rng.uniform(.35, .75) * (b - a), rng.uniform(.03, .2)
            y0, y1 = a + first * (b - a), min(b - .03, a + first * (b - a) + wide)
            q = [line[at + k] + inward[at + k] * .014 for k in (0, 1)]
            q[1] = q[0] + (q[1] - q[0]) * .42
            face = np.array([(-q[0][0], y0, q[0][1]), (-q[0][0], y1, q[0][1]), (-q[1][0], y1, q[1][1]), (-q[1][0], y0, q[1][1])])
            out.append(station.sheet('rs_galpale', face, (inward[at][0] * -1, 0, inward[at][1])))
    return out


def parts():
    # The pressed lines on the floors of the bays are as large as those on the deck.
    old = [part | dict(uv=part['uv'] * .42) if part['texture'] == 'rs_galfloor' else part for whole in carried.corridor('gallery') for part in tubes(without_strips(whole))]
    old = [part for part in old if len(part['indices'])] + pipes()
    return old + end_shades(old) + [ring(y, x, z) for y in PODS for x, z in RINGS] + [BACK, SILL, UNDER] + ENDS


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
            walls += corridor.door(corridor.slatted, corridor.wall(UPPER, -1), x0, x1)
            for row in LOWER:
                walls += corridor.door(sunken, corridor.wall(row, -1), x0, x1)
        walls += strip(corridor.wall(RED, -1), -high, -low)
    return [(walls, lambda mesh: mesh)]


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
        lamp((4.0, y, 2.35), COLD * 1.25, 3.2, (.2, 0, -1), ALONG, .6)      # The lamp over each hatch.
        lamp((4.35, y, -.15), COLD * .95, 2.4, (.1, 0, 1), ALONG, .8)      # The line of lamps in front of it.
    for y in PODS:
        lamp((5.9, y, .35), COLD * .6, 2.4, (-1, 0, .3))                  # The rings in the pod.
    for y in (-7.5, 7.8):                                                 # The amber screens in both corners.
        lamp((4.15, y, .75), AMBER * .16, 1.9, (-.7, 0, .7), ALONG, .5)
    lamp((0, 8.3, 1.6), WHITE * .55, 2.8, (0, 1, .1), ACROSS, .8, .5)       # The light on the door.
    return out


DARKENED = [(corridor.SHIP_LAMPS + ('lhr_wall07', 'lhr_wall08', 'lhr_panl02', 'lhr_red02'), (x, y, 1.5), 3.9) for x in (-3, 0, 3, 6.5) for y in (-6.5, -3.5, -.5, 2.5, 5.5, 8.5)]


def paints(folder):
    for source, name, colour in (('rs_worn', 'rs_galcheek', (134, 148, 146)), ('rs_worn', 'rs_galrib', (40, 48, 49)), ('rs_worn', 'rs_galtop', (30, 35, 36)),
                                 ('h2_passdeck', 'rs_galdeck', (148, 154, 156)), ('h2_passdeck', 'rs_galfloor', (120, 130, 132)),
                                 ('rs_rosered', 'rs_galred', (120, 72, 82)), ('rs_worn', 'rs_galpole', (66, 54, 57)), ('rs_worn', 'rs_galpipe', (118, 126, 130)), ('rs_worn', 'rs_galpale', (206, 214, 218))):
        station.tinted(folder, source, name, colour)
    for picture in folder.glob('rs_screens*'):                            # A copy, so that the lamp rules can name the screens of this room.
        shutil.copyfile(picture, folder / picture.name.replace('rs_screens', 'rs_galscreen'))
