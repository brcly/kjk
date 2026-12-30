"""The curved corridor of the Endar Spire (`m01aa_10` in `end_m01aa`), between the transfer station and the junction.

The brief is docs/remaster/endar-spire-bend.md. The corridor has the section of the first corridor, so its walls, ribs and
ceiling come from corridor.py and crossing.py. Everything is built along a straight line first. X counts metres along the
middle from the south door, Y is the distance from the middle, and the inner side of the bend has positive Y. `bent` then
brings each part to its place in the room. Lengths are metres.
"""
import numpy as np

import carried
import corridor
import crossing
import trims
from corridor import LOWER, PLAIN, SLOPE, STRIP, UPPER, down, wall
from fittings import over_lamps, service
from lamps import UP
from quarters import DARK, SHADE

ROOM = 'm01aa_10'
LEVEL = .527                         # The brightness of the whole room.
WHITE = np.array([.72, .86, .96])   # The light of the lamps, as red, green and blue.
BACK = crossing.BACK                # The bend turns round the back edge of its inner wall, and this is the radius of its middle.
CENTRE = np.array([-4.115, -3.215])
SOUTH = -12.61                      # The south wall, on the Y of the room.
A = CENTRE[1] - SOUTH               # Where the bend begins on the way through the corridor, and where it ends.
B = A + BACK * np.pi / 2
END = B + 4.725
DEGREE = BACK * np.pi / 180         # One degree of the bend on the middle line.
STEP = 90 / 48 * DEGREE             # Long faces are cut at these steps, so that all parts of the bend have the same corners.
STRETCHES = [(0, 2.12, 2), (2.55, 6.84, 4), (7.27, A, 2), (B, 19.38, 2), (19.81, END, 2)]
RIBS = [(2.12, 2.55), (6.84, 7.27), (19.38, 19.81)]
WELLS = [(1.06, 3.61), (5.78, 8.33), (18.32, 20.87)]
# The rails that carry the grates, as distances from the middle, paint and heights.
RAILS = ((2.151, 2.206, 'h2_alloy', -1.355, -1.273), (2.482, 2.537, 'h2_alloy', -1.355, -1.273), (2.142, 2.62, 'h2_iron', -1.378, -1.345))
# The outer wall of the bend, as pairs of the degrees where a stretch begins and ends, with its number of panels.
OUTER = {'upper': [(0, 90, 16)], 'slope': [(0, 90, 11)], 'lower': [(0, 24, 3), (26.7, 63.2, 4), (65.9, 90, 3)], 'strip': [(0, 90, 15)], 'cornice': [(0, 90, 11)]}
STRIPES = [(24, 26.7), (63.2, 65.9)]  # The red stripes on its lower wall.
REACH = dict(upper=4.45, slope=3.25, lower=3.70, strip=4.80, cornice=2.63)  # The distance from the middle at which these panels have their true width.
PIPE, PALEPIPE = 9, 10              # The next numbers after the paints of corridor.py.


class Way:
    """A corridor with this bend. It begins at `start` with a door and ends at `end`. `thick` gives it the thick pipes of the Starboard Section. The bend itself lies between A and B in every one."""

    def __init__(self, start, stretches, ribs, wells, end=END, thick=False):
        self.start, self.stretches, self.ribs, self.wells, self.end, self.thick = start, stretches, ribs, wells, end, thick
        self.straight = [run for run in ((start, A), (B, end)) if run[1] > run[0]]


HERE = Way(0, STRETCHES, RIBS, WELLS)
SWAP = crossing.SWAP | {'h2_frame': 'h2_redwall', 'rs_redplate': 'rs_bendplate'}  # The red beside the door and on the ceiling is brighter here than in the crossing.


def cut(part, low=A, high=B, step=STEP):
    """Cuts the faces of a part where they cross the steps of the bend."""
    place, faces_at = ('positions', 'indices') if 'positions' in part else ('points', 'faces')
    keys = [k for k in (place, 'normals', 'uv', 'uv2') if part.get(k) is not None]
    wide = [np.asarray(part[k]).shape[1] for k in keys]
    data, faces = np.concatenate([np.asarray(part[k], float) for k in keys], 1), np.asarray(part[faces_at]).reshape(-1, 3)
    last = round((high - low) / step)
    while len(faces):
        x = (data[faces, 0] - low) / step
        first, end = np.floor(x.min(1) + 1e-5), np.ceil(x.max(1) - 1e-5)
        first, end = np.maximum(first, -1), np.minimum(end, last + 1)        # Nothing is cut outside the bend.
        long = end - first > 1
        if not long.any():
            break
        at = np.clip(np.floor((first + end) / 2)[long], 0, last)
        t, x = faces[long], x[long] - at[:, None]
        side = np.where(abs(x) < 1e-5, 0, np.sign(x)).astype(int)
        on = (side == 0).any(1)
        lone = np.where(on, (side == 0).argmax(1), (side == -np.sign(side.sum(1))[:, None]).argmax(1))
        turn = (lone[:, None] + np.arange(3)) % 3
        t, x = np.take_along_axis(t, turn, 1), np.take_along_axis(x, turn, 1)
        ends = np.concatenate([t[on][:, [1, 2]], t[~on][:, [0, 1]], t[~on][:, [0, 2]]])
        far = np.concatenate([x[on][:, [1, 2]], x[~on][:, [0, 1]], x[~on][:, [0, 2]]])
        flip = ends[:, 0] > ends[:, 1]
        ends[flip], far[flip] = ends[flip][:, ::-1], far[flip][:, ::-1]
        planes = np.concatenate([at[on], at[~on], at[~on]])
        _, one, same = np.unique(np.c_[ends, planes], axis=0, return_index=True, return_inverse=True)
        share = (far[:, 0] / (far[:, 0] - far[:, 1]))[one, None]
        fresh = data[ends[one, 0]] * (1 - share) + data[ends[one, 1]] * share
        fresh[:, 0] = low + planes[one] * step
        number = same.reshape(-1) + len(data)
        data = np.concatenate([data, fresh])
        n, m = on.sum(), (~on).sum()
        p, q, r = number[:n], number[n:n + m], number[n + m:]
        a, b = t[on], t[~on]
        faces = np.concatenate([faces[~long], np.c_[a[:, 0], a[:, 1], p], np.c_[a[:, 0], p, a[:, 2]],
                                np.c_[b[:, 0], q, r], np.c_[q, b[:, 1], b[:, 2]], np.c_[q, b[:, 2], r]])
    out = dict(zip(keys, np.split(data, np.cumsum(wide)[:-1], 1)))
    out['normals'] = out['normals'] / np.maximum(np.linalg.norm(out['normals'], axis=1, keepdims=True), 1e-9)
    return part | out | {faces_at: faces}


def path(p):
    """The place in the room, and how far the corridor has turned there."""
    x, d = p[..., 0], p[..., 1]
    w, r = np.clip((x - A) / BACK, 0, np.pi / 2), BACK - d
    on = np.stack([CENTRE[0] + r * np.cos(w) - np.maximum(x - B, 0), CENTRE[1] + r * np.sin(w) + np.minimum(x - A, 0), p[..., 2]], -1)
    return on, w


def aimed(n, w):
    """A direction of the straight frame in the room."""
    return np.stack([-n[..., 0] * np.sin(w) - n[..., 1] * np.cos(w), n[..., 0] * np.cos(w) - n[..., 1] * np.sin(w), n[..., 2]], -1)


def bent(part):
    """A part from the straight frame in its place in the room."""
    part = cut(part)
    key = 'positions' if 'positions' in part else 'points'
    on, w = path(part[key])
    return part | {key: on, 'normals': aimed(part['normals'], w)}


def unbent(points, normals):
    """Points of the room in the straight frame, with their normals."""
    x, y = (points[:, :2] - CENTRE).T
    w = np.where(y <= 0, 0, np.where(x <= 0, np.pi / 2, np.arctan2(y, x)))
    r = np.where(y <= 0, x, np.where(x <= 0, y, np.hypot(x, y)))
    way = np.where(y <= 0, A + y, np.where(x <= 0, B - x, A + w * BACK))
    n = np.stack([normals[:, 1] * np.cos(w) - normals[:, 0] * np.sin(w), -normals[:, 0] * np.cos(w) - normals[:, 1] * np.sin(w), normals[:, 2]], -1)
    return np.stack([way, BACK - r, points[:, 2]], -1), n


def stains(meshes):
    """The scorch marks of the original. They lie on the raised faces of the new panels, or the panels would cover them."""
    out = []
    for mesh in meshes:
        points, normals = unbent(np.asarray(mesh['points'], float), np.asarray(mesh['normals'], float))
        out.append(bent(dict(texture=mesh['texture'], lightmap=True, new=True, positions=points + normals * .026, normals=normals, uv=np.asarray(mesh['uv'], float), indices=np.asarray(mesh['faces']).reshape(-1, 3))))
    return out


def outward(distance):
    """Brings a part of the outer wall to the straight frame. Its X counts true metres at this distance from the middle."""
    def move(part):
        key = 'positions' if 'positions' in part else 'points'
        p = np.array(part[key], float)
        p[:, 0] = A + p[:, 0] * BACK / (BACK + distance)
        return bent(part | {key: p})
    return move


def spans(name):
    """The panels of the outer wall in true metres."""
    metre = (BACK + REACH[name]) * np.pi / 180
    for a, b, count in OUTER[name]:
        at = np.linspace(a, b, count + 1) * metre
        yield from ((x0, x1, n) for n, (x0, x1) in enumerate(zip(at, at[1:])))


class Round(crossing.Corner):
    """The frame of one side of the bend. `side` is 1 for the inner side."""
    rim = True

    def __init__(self, side):
        self.side, self.way = side, 1

    def radius(self, d):
        return BACK - self.side * d

    def point(self, d, turn, z):
        r, w = self.radius(np.asarray(d, float)), np.asarray(turn) * np.pi / 2
        return np.stack(np.broadcast_arrays(CENTRE[0] + r * np.cos(w), CENTRE[1] + r * np.sin(w), z), -1)


def pale_pipes(shapes):
    """Gives all pipes among the shapes the paler paints of this ship section. They hang so high that little light reaches them."""
    for shape in shapes:
        p = shape.points
        if p[..., 2].min() > 1.8 and np.allclose(p[0], p[-1]):        # A pipe closes round itself.
            shape.material = np.select([shape.material == DARK, shape.material == SHADE], [PIPE, PALEPIPE], shape.material)
    return shapes


def straight_walls(stretches=STRETCHES, ribs=RIBS, straight=HERE.straight, windows=None, sides=(-1, 1)):
    """The panels and ribs of the straight parts. `windows` gives the shapes of a window between two places on the outer side, or None where the wall is whole."""
    out = []
    for side in sides:
        for a, b, count in stretches:
            at = np.linspace(a, b, count + 1)
            glazed = [windows(x0, x1) if windows and side < 0 else None for x0, x1 in zip(at, at[1:])]
            out += corridor.sheet(side, a, b, [hole for _, hole in filter(None, glazed)])
            for n, (x0, x1) in enumerate(zip(at, at[1:])):
                out += (glazed[n][0] if glazed[n] else corridor.door(service, wall(UPPER, side), x0, x1)) + corridor.door(corridor.slatted, wall(SLOPE, side, True), x0, x1)
                out += corridor.door(corridor.lower, wall(LOWER, side), x0, x1, n % 2) + corridor.strip(wall(STRIP, side), x0, x1)
        for a, b in ribs:
            out += corridor.rib(side, a, b, glazed=bool(windows and side < 0 and windows(a, b)))
        for a, b in straight:
            at = np.linspace(a, b, max(1, round((b - a) / 2.36)) + 1)
            out += [corridor.plate(wall(crossing.EDGE, side), x0 + .002, x1 - .002, 0, 0, crossing.RED, crossing.RED) for x0, x1 in zip(at, at[1:])]
    return out


def outer_wall():
    """The panels of the outer wall, each kind with the way to its place."""
    make = dict(upper=lambda a, b, n: corridor.door(service, wall(UPPER, -1), a, b), slope=lambda a, b, n: corridor.door(corridor.slatted, wall(SLOPE, -1, True), a, b),
                lower=lambda a, b, n: corridor.door(corridor.lower, wall(LOWER, -1), a, b, n % 2), strip=lambda a, b, n: corridor.strip(wall(STRIP, -1), a, b))
    out = [([shape for x0, x1, n in spans(name) for shape in one(x0, x1, n)], name) for name, one in make.items()]
    metre = (BACK + REACH['lower']) * np.pi / 180
    out.append(([shape for a, b in STRIPES for shape in corridor.rib_foot(-1, a * metre, b * metre, LOWER)], 'lower'))
    out.append((corridor.sheet(-1, 0, 90 * metre), 'lower'))
    return [(shapes, lambda mesh, move=outward(REACH[name]): move(corridor.turned(mesh))) for shapes, name in out]


def pipes(way=HERE):
    rng, out = np.random.default_rng(47), []
    for a, b in way.wells:
        out += corridor.thick_wells(a, b) if way.thick else corridor.well_pipes(rng, a, b)
    for side in (-1, 1):
        for a, b in way.straight:
            if way.thick:
                out.append(corridor.thick_pipe([(side * corridor.THICK[0], -x, corridor.THICK[1]) for x in (a, b)]))
            for y, radius in corridor.BESIDE_THICK if way.thick else corridor.CHANNEL:
                out += corridor.pipe(rng, a, b, side * y, 2.35 - radius, radius, DARK, DARK)
    return out


def groups(way=HERE, windows=None):
    """All curved shapes, each group with the way that brings its meshes to their place."""
    out = [(straight_walls(way.stretches, way.ribs, way.straight, windows) + pale_pipes(pipes(way)), lambda mesh: bent(corridor.turned(mesh)))] + outer_wall()
    out.append((pale_pipes(crossing.corner_wall(Round(1), way.thick) + crossing.corner_trim(Round(-1), np.linspace(.08, .92, 6), way.thick)), lambda mesh: mesh))
    return out


def plating(way):
    """Low plates on the long red ceiling of the bend. The original paints such lines there."""
    rng, out, x = np.random.default_rng(23), [], way.wells[-2][1] + .35
    while x < way.wells[-1][0] - .9:
        long, y = rng.uniform(.45, 1.05), -1.02
        while y < .75:
            wide = min(rng.uniform(.22, .70), 1.02 - y)
            if rng.random() < .62:
                low = 1.700 - rng.choice([.005, .009])
                out.append(down('rs_redplate', x + rng.uniform(.01, .12), x + long - rng.uniform(.01, .12), y + .012, y + wide - .012, low, 1.71, .003))
            y += wide
        x += long
    return out


def ceiling(way=HERE):
    x = way.start
    out = corridor.red_plates((x, END), way.wells) + plating(way) + [down(PLAIN, x - .06, x + .035, -2.66, 2.66, 1.635, 1.78), trims.block('rs_iron', (x - .04, -2.70, 1.95), (x + .04, 2.70, 2.42), (0, 1), .003)]
    out.append(trims.block('rs_shaded', (x - .19, -1.37, 1.446), (x - .03, 1.37, 1.60), (0, 1), .002))   # Closes the joint between the wall and the ring of lamps over the door.
    out.append(down('rs_iron', x - .46, x + .05, -1.75, 1.75, 1.605, 1.633))                                # Stars were visible through the dark slots over the door.
    out.append(down('rs_redplate', END - .005, END + 1.102, -1.14, 1.14, 1.700, 1.728, .004))   # The red ceiling reaches into the junction, up to its first opening.
    for a, b in way.wells:
        out += corridor.well(a, b, way.thick)
    for side in (-1, 1):
        for a, b in way.straight:
            out += corridor.channel(side, a, b, [(x0, x1) for low, high, count in way.stretches if a <= low < b for x0, x1 in zip(*(lambda at: (at, at[1:]))(np.linspace(low, high, count + 1)))]
                                    + [rib for rib in way.ribs if a <= rib[0] < b], shade=not way.thick, thick=way.thick)
    return out


def grate_bar():
    """One bar of the grate on the inner side, from the first version. Its middle lies at X = 0."""
    for part in carried.corridor('crossing'):
        if part['texture'] != 'h3_grate':
            continue
        number = carried.pieces(part['positions'], part['indices'])
        for n in np.unique(number):
            used, own = np.unique(part['indices'][number == n], return_inverse=True)
            p = part['positions'][used]
            if p[:, 0].max() < -2 and abs(p[:, 1].min() - 5.039) < .02:
                turn = lambda v: np.c_[v[:, 1], -v[:, 0], v[:, 2]]
                bar = part | dict(positions=turn(p - [crossing.CENTRE, 5.0685, 0]), normals=turn(part['normals'][used]), uv=part['uv'][used], indices=own.reshape(-1, 3), new=True)
    return bar


def grates(way=HERE):
    """The grates on both sides of the deck."""
    bar, out = grate_bar(), []
    for side in (-1, 1):
        r = BACK - side * 2.345
        for a, b, scale in [(*run, 1) for run in way.straight] + [(A, B, BACK / r)]:
            count = round((b - a) / scale / .1059)
            for x in a + (np.arange(count) + .5) * (b - a) / count:
                out.append(bar | dict(positions=bar['positions'] * [side * scale, side, 1] + [x, 0, 0], normals=bar['normals'] * [side, side, 1]))
        for d0, d1, texture, low, high in RAILS:
            out.append(trims.block(texture, (way.start, min(side * d0, side * d1), low), (way.end, max(side * d0, side * d1), high), (2, 1), .003))
    return out


def door_wall():
    """The wall round the south door. It is the north wall of the crossing, turned round."""
    out = []
    for part in carried.corridor('crossing'):
        points, faces = part['positions'], part['indices']
        number = carried.pieces(points, faces)
        for n in np.unique(number):
            used, own = np.unique(faces[number == n], return_inverse=True)
            p = points[used]
            low, high = p.min(0), p.max(0)
            flat = part['texture'] in ('h2_kick', 'h2_pearl', 'h2_hull', 'h2_frame') and low[1] > 16.9
            if flat or part['texture'] == 'h2_footing' and low[1] > 15 or part['texture'] == 'h2_iron' and low[1] > 17.1 and high[1] < 17.15:
                turned = (p - [crossing.CENTRE, crossing.NORTH, 0]) * [-1, -1, 1] + [CENTRE[0] + BACK, SOUTH, 0]
                out.append(part | dict(positions=turned, normals=part['normals'][used] * [-1, -1, 1], uv=part['uv'][used], indices=own.reshape(-1, 3), new=True))
    return out


def housings(original, way=HERE):
    """The pale housings of the tall lamps, and how the lamp of each rib stands."""
    axis = CENTRE + BACK
    out, stand = [], {}
    for ribs, there, back in (
            (way.ribs[:-1], lambda p: np.c_[p[:, 1] - SOUTH, axis[0] - p[:, 0], p[:, 2]], lambda p: np.c_[axis[0] - p[:, 1], p[:, 0] + SOUTH, p[:, 2]]),
            (way.ribs[-1:], lambda p: np.c_[B + CENTRE[0] - p[:, 0], axis[1] - p[:, 1], p[:, 2]], lambda p: np.c_[B + CENTRE[0] - p[:, 0], axis[1] - p[:, 1], p[:, 2]])):
        boxes, lamps = corridor.housings(original, [(side, a, b) for side in (-1, 1) for a, b in ribs], (there, back))
        out += boxes
        stand |= lamps
    return out, stand


def lamps_in_place(stand, way=HERE):
    kits, out = crossing.lamp_kits(), []
    for side in (-1, 1):
        for a, b, count in way.stretches:
            at = np.linspace(a, b, count + 1)
            for x0, x1 in zip(at, at[1:]):
                for kit, wide in (('line', 1.0725), ('back', 4.29)):
                    out += crossing.lamp_at(kits[kit], side, (x0 + x1) / 2, (x1 - x0) / wide)
        for a, b in way.ribs:
            out += crossing.lamp_at(crossing.rib_lamp(kits['rib'], stand[side, a]), side, (a + b) / 2)
        for a, b in way.straight:
            count = round((b - a) / 1.178)
            for x in a + (np.arange(count) + .5) * (b - a) / count:
                out += crossing.lamp_at(kits['ceiling'], side, x, (b - a) / count / 1.178)
    out = [bent(part) for part in out]
    for x0, x1, _ in spans('strip'):                      # The line of lamps in the outer wall of the bend.
        for kit, wide in (('line', 1.0725), ('back', 4.29)):
            out += [outward(REACH['strip'])(part) for part in crossing.lamp_at(kits[kit], -1, (x0 + x1) / 2, (x1 - x0) / wide)]
    return out + crossing.round_line(Round(1)) + crossing.round_line(Round(-1), 9)


def shades(way, broken):
    """The shadow over the line of lamps. `broken` tells where the upper wall has no whole panel."""
    out = [bent(part) for part in over_lamps(UPPER, [(side, *run) for side in (-1, 1) for run in way.stretches], broken)]
    long = (BACK + REACH['upper']) * np.pi / 2
    return out + [outward(REACH['upper'])(part) for part in over_lamps(UPPER, [(-1, 0, long, 16)], lambda side, x: False)]


def flat(original, way=HERE, door=door_wall, broken=lambda side, x: False):
    """All flat parts, in the room. `original` holds the meshes of the original room. `door` makes the wall round the door at the start."""
    boxes, stand = housings(original, way)
    cornice = [outward(REACH['cornice'])(part) for x0, x1, _ in spans('cornice') for part in corridor.cornice(-1, x0, x1, shade=not way.thick)]
    return boxes + [bent(part) for part in ceiling(way) + grates(way)] + cornice + door() + lamps_in_place(stand, way) + shades(way, broken) + ([] if way.thick else crossing.corner_shade(Round(1)) + crossing.corner_shade(Round(-1))[1:])


def fading(x, side):
    """The outer wall of the original gets darker towards the end of the bend."""
    return 1 if side > 0 else np.interp((x - A) / DEGREE, (25, 65), (1, .34))


def lights(offset, way=HERE, fading=fading, door=1):
    """One light for every lamp. `fading` makes the lamps of the bend weaker. `door` is the strength of the lamps within 2.6 metres of the door."""
    out = []

    def lamp(x, d, z, colour, radius, aim, along=(1, 0, 0), half=0.0, air=0):
        at, w = path(np.array([x, d, z], float))
        colour = colour * (door if x < way.start + 2.6 else 1)
        turn = lambda v: aimed(np.array(v, float), w)
        out.append(dict(at=at + offset, colour=colour, radius=radius, aim=turn(aim), cone=0, way=turn(along), half=half, air=air))

    for side in (-1, 1):
        # The lines of light in the ceiling.
        for a, b in way.straight:
            count = round((b - a) / 2.36)
            for x in a + (np.arange(count) + .5) * (b - a) / count:
                lamp(x, side * 1.26, 1.90, WHITE * 1.55, 4.6, (0, 0, -1), half=(b - a) / count / 2, air=.3)
        count = 3 if side > 0 else 5
        for x in A + (np.arange(count) + .5) * (B - A) / count:
            lamp(x, side * 1.26, 1.90, WHITE * .80 * fading(x, side), 4.6, (0, 0, -1), half=.95, air=.3)
        # The line of lamps in the walls.
        for a, b, _ in way.stretches:
            count = 3 if b - a > 3 else 1
            for x in a + (np.arange(count) + .5) * (b - a) / count:
                lamp(x, side * 4.86, .31, WHITE * .85, 3.0, (0, -side, 0), half=.9 if count == 1 else .7, air=.2)
                lamp(x, side * 4.45, .20, WHITE * .34, 2.4, (0, -side * .5, -.87), half=.7)   # They light the low wall most.
        for a, b in way.ribs:
            lamp((a + b) / 2, side * 4.45, .32, WHITE * .75, 2.4, (0, -side, 0), UP, .45, air=.3)
            lamp((a + b) / 2, side * 3.62, 1.52, WHITE * .5, 2.2, (0, -side * .4, -.92), half=.2)
        # The ends of the lines in the ceiling shine on the door.
        lamp(way.start + 1.5, side * 1.26, 1.80, WHITE * .55, 3.4, (-.85, 0, -.53), (0, 1, 0), .3)
        lamp(way.start + 1.3, side * 3.1, .2, WHITE * .50, 2.6, (-1, 0, 0), UP, .5)       # The lamps round the door and the pale walls light its red fields.
    for x in A + (np.arange(9) + .5) * (B - A) / 9:
        lamp(x, -4.86, .31, WHITE * .66 * fading(x, -1), 3.0, (0, 1, 0), half=.75, air=.2)
    return out


# Where the original's own lamps go dark.
DARKENED = [(corridor.SHIP_LAMPS, (.86, y, .3), 5.9) for y in (-9.6, -4.6)] + [(corridor.SHIP_LAMPS, (*at, .3), 5.9) for at in ((-.6, .3),)] + [
    (corridor.SHIP_LAMPS, (-6.0, y, .3), 2.85) for y in (-2.8, -.5, 1.76, 4.0, 6.3)]  # They must not reach the junction, which has lamps of its own.


def paints(folder):
    """The red ceiling and the pipes. They get only the light that the deck throws back."""
    corridor.tinted(folder, 'rs_redplate', 'rs_bendplate', (1.30, 1.42, 1.47))
    corridor.tinted(folder, 'rs_iron', 'rs_pipe', (1.72, 1.58, 1.41))
    corridor.tinted(folder, 'rs_shaded', 'rs_palepipe', (1.67, 1.53, 1.37))
