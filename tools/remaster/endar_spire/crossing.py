"""The crossing of the Endar Spire (`m01aa_03a` in `end_m01aa`).

The brief is docs/remaster/endar-spire-crossing.md. The room has the section of the first corridor, so its walls,
ribs and ceiling come from corridor.py. That file builds everything along X with the middle of the deck at Y = 0.
Here `MAIN` turns the parts to the long corridor along Y, and `BRANCH` moves them to the branch along X.
In both, `side` is 1 for the wall on the left of a person who looks along the way: west in the main corridor and
north in the branch. Lengths are metres.
"""
import numpy as np

import carried
import corridor
import grate
import paint
import trims
import wreckage
from corridor import HULL, JOINT, LOWER, MAROON, PERFORATED, PLAIN, SLOPE, STRIP, UPPER, down, near, plate, upright, wall
from fittings import Door, dimmed, over_lamps, service, veil
from lamps import UP
from quarters import DARK, RED, SHADE
from relief import Curve, Grid, Relief, lines, tube

ROOM = 'm01aa_03a'
CENTRE, AXIS = .015, 2.79           # The middle of the main corridor and of the branch.
BACK = 4.975                        # From the middle of a corridor to the back edge of its wall. The corners turn round it.
SOUTH, NORTH, EAST = -27.52, 17.16, 14.39
TURNS = (-2.185, 7.765)             # Where the two round corners leave the main corridor.
MOUTH = 4.99                        # Where they reach the branch.
ENTRY = (-15.58, -9.46)             # The opening of the first corridor in the west wall.
DEAD = [('main', -1, -15.58), ('main', 1, .40), ('main', 1, 3.05)]    # The stretches of wall without a burning lamp.
FINS = (2.53, 3.05)                 # The dark strip in the west wall.
EDGE = [(2.615, -1.275), (2.615, -1.115), (2.625, -1.085), (2.652, -1.055)]  # The red edge over the grates.
LEVEL = .287                         # The brightness of the whole room. The bake makes all lamps stronger or weaker until the room reaches it.
WHITE = np.array([.58, .68, .73])  # The light of the lamps, as red, green and blue.
SWAP = corridor.SWAP | {'h2_passdeck': 'h2_passdeck', 'h2_frame': 'rs_shadered', 'h3_grate': 'rs_gratepale', 'rs_maroon': 'rs_wine'}

# The stretches of wall between the ribs, with the number of panels of each one.
STRETCHES = {
    ('main', 1): [(-27.52, -25.39, 2), (-24.97, -20.72, 4), (-20.29, -16.00, 4), (-9.03, -4.74, 4), (-4.31, -.02, 4), (.40, 2.53, 2),
                  (3.05, 5.17, 2), (5.60, 9.89, 4), (10.32, 14.61, 4), (15.03, 17.16, 2)],
    ('main', -1): [(-27.52, -25.39, 2), (-24.97, -20.72, 4), (-20.29, -16.00, 4), (-15.58, -9.46, 6), (-9.03, -4.74, 4), (-4.31, -2.185, 2),
                   (7.765, 9.89, 2), (10.32, 14.61, 4), (15.03, 17.16, 2)],
    ('branch', 1): [(4.99, 7.12, 2), (7.54, 11.84, 4), (12.26, 14.39, 2)],
    ('branch', -1): [(4.99, 7.12, 2), (7.54, 11.84, 4), (12.26, 14.39, 2)],
}
RIBS = {
    ('main', 1): [(-25.39, -24.97), (-20.72, -20.29), (-16.00, -15.58), (-9.46, -9.03), (-4.74, -4.31), (-.02, .40), (5.17, 5.60), (9.89, 10.32), (14.61, 15.03)],
    ('main', -1): [(-25.39, -24.97), (-20.72, -20.29), (-16.00, -15.58), (-9.46, -9.03), (-4.74, -4.31), (9.89, 10.32), (14.61, 15.03)],
    ('branch', 1): [(7.12, 7.54), (11.84, 12.26)],
    ('branch', -1): [(7.12, 7.54), (11.84, 12.26)],
}
GRATES = [('main', 1, SOUTH, 17.16), ('main', -1, SOUTH, TURNS[0]), ('main', -1, TURNS[1], 17.16), ('branch', 1, MOUTH, 14.39), ('branch', -1, MOUTH, 14.39)]
WELLS = {'main': [(-21.78, -19.23), (-17.06, -14.51), (-10.52, -7.97), (-5.80, -3.25), (-1.08, 1.62), (3.96, 6.66), (8.83, 11.38), (13.55, 16.10)],
         'branch': [(1.18, 3.89), (6.06, 8.61), (10.77, 13.32)]}
HANGING = (-26.46, -23.91)          # The well over the south end, which has come down.
BARE = (-23.91, -21.78)             # The red plate beside it is gone, and the perforated metal shows.

# What the attack did, as the original's own lines from the lower to the upper edge or from the wall to the ceiling. The key is the
# side of the panel with the lower number. A pair of lines belongs to a panel that is twisted, one line for each side.
HOLES = {('main', 1): [-26.44], ('main', -1): [-27.52, -24.97, -3.25], ('branch', -1): [13.33], ('branch', 1): [9.69, 13.33]}
BROKEN_UPPER = {
    ('main', 1): {-24.97: [(4.79, .25), (4.58, .53), (4.35, .74), (4.14, .88), (3.93, .99), (3.69, 1.09)]},
    ('main', -1): {-26.45: [(4.89, .42), (4.72, .72), (4.52, .97), (4.32, 1.03), (4.00, 1.10), (3.78, 1.24)]},
    ('branch', -1): {13.33: [(4.89, .42), (4.72, .72), (4.52, .97), (4.32, 1.10), (4.13, 1.21), (3.91, 1.31)]},
    ('branch', 1): {12.26: ([(4.89, .42), (4.71, .72), (4.52, .97), (4.32, 1.05), (4.13, 1.12), (3.91, 1.22)],
                            [(4.89, .42), (4.71, .72), (4.52, .89), (4.32, 1.02), (4.13, 1.09), (3.91, 1.22)])},
}
BROKEN_SLOPE = {
    ('main', 1): {-24.97: [(3.65, 1.11), (3.12, 1.22), (2.40, 1.22)]},
    ('main', -1): {-27.52: [(3.87, 1.42), (3.36, 1.44), (2.50, 1.43)], -24.97: [(3.87, 1.42), (3.36, 1.48), (2.65, 1.47)]},
    ('branch', -1): {10.765: ([(3.87, 1.23), (3.36, 1.41), (2.65, 1.51)], [(3.87, 1.23), (3.36, 1.41), (2.65, 1.64)]),
                     12.26: ([(3.87, 1.42), (3.36, 1.60), (2.65, 1.66)], [(3.87, 1.42), (3.36, 1.60), (2.65, 1.70)]),
                     13.33: [(3.87, 1.33), (3.36, 1.36), (2.65, 1.25)]},
    ('branch', 1): {13.33: [(3.80, 1.27), (3.25, 1.38), (2.44, 1.39)]},
}
SOUND = [(2.65, -1.06), (3.14, -1.01), (3.44, -.95), (3.72, -.87), (3.99, -.74), (4.27, -.58), (4.51, -.36)]
RAISED = [(2.65, -.64), (3.14, -.74), (3.44, -.78), (3.72, -.78), (3.99, -.74), (4.27, -.58), (4.51, -.36)]
BENT = [(2.65, -.73), (3.14, -.86), (3.44, -.95), (3.72, -.87), (3.99, -.74), (4.27, -.58), (4.51, -.36)]
BROKEN_LOWER = {
    ('main', 1): {-24.97: (SOUND, [(2.55, -.62), (3.05, -.65), (3.35, -.64), (3.64, -.61), (3.93, -.53), (4.24, -.42), (4.51, -.25)])},
    ('main', -1): {-26.45: [(2.39, -.72), (2.88, -.66), (3.18, -.60), (3.45, -.52), (3.73, -.40), (4.01, -.23), (4.25, -.02)],
                   -24.97: [(2.49, -.72), (3.14, -.80), (3.44, -.79), (3.72, -.75), (4.00, -.69), (4.28, -.58), (4.52, -.36)]},
    ('branch', -1): {9.69: [(2.65, -.76), (3.13, -.79), (3.44, -.80), (3.72, -.79), (4.00, -.70), (4.28, -.56), (4.52, -.36)]},
    ('branch', 1): {8.615: [(2.65, -.87), (3.14, -.90), (3.44, -.87), (3.72, -.81), (3.99, -.73), (4.27, -.58), (4.51, -.36)],
                    10.765: RAISED, 12.26: (BENT, SOUND)},
}
BROKEN_FOOT = {('main', -1): {-25.39: ([(2.39, -.72), (2.88, -.66), (3.18, -.60), (3.45, -.52), (3.73, -.40), (4.01, -.23)], SOUND[:6])},
               ('branch', 1): {11.84: (RAISED[:6], BENT[:6])}}
# The cornice, as its upper and its lower edge.
BROKEN_CORNICE = {
    ('main', -1): {-27.52: [(2.42, 2.38), (2.47, 1.46)], -26.45: [(2.55, 2.38), (2.62, 1.62)], -25.39: [(2.52, 2.38), (2.62, 1.58)], -24.97: [(2.46, 2.38), (2.62, 1.52)]},
    ('branch', -1): {10.765: [(2.62, 2.38), (2.62, 1.54)], 11.84: [(2.62, 2.38), (2.62, 1.60)], 13.33: [(2.30, 2.38), (2.62, 1.28)]},
    ('branch', 1): {13.33: [(2.17, 2.38), (2.41, 1.43)]},
}
# How far the ceiling has come down, over the way along the room. South of the first number the main corridor's sags, and east of it the branch's.
SAG = {'main': ((-27.60, -26.46, -25.18), (.27, .18, 0)), 'branch': ((12.05, 13.32, 14.50), (0, .58, .92))}

# The straight parts of the dark channel. They end where the ceiling begins to sag or bends, because a long block has corners only at its ends.
RUNS = {('main', 1): [(SOUTH, -26.46), (-26.46, -25.18), (-25.18, NORTH)], ('main', -1): [(SOUTH, -26.46), (-26.46, -25.18), (-25.18, TURNS[0]), (TURNS[1], NORTH)],
        ('branch', 1): [(MOUTH, 12.05), (12.05, 13.32), (13.32, EAST)], ('branch', -1): [(MOUTH, 12.05), (12.05, 13.32), (13.32, EAST)]}

# The covers that fell off the walls, as the original's points along both sides of each one.
LOOSE = [
    ([(-2.546, -26.701, -.910), (-2.262, -26.818, -1.019), (-1.963, -26.934, -1.063), (-1.679, -27.040, -1.070), (-1.410, -27.137, -1.038), (-1.128, -27.236, -.980), (-.678, -27.390, -.845)],
     [(-2.184, -25.729, -1.008), (-1.900, -25.846, -1.117), (-1.601, -25.962, -1.161), (-1.317, -26.069, -1.167), (-1.049, -26.165, -1.136), (-.766, -26.265, -1.077), (-.316, -26.419, -.942)]),
    ([(-1.002, -22.933, -1.008), (-.805, -22.697, -1.117), (-.605, -22.446, -1.161), (-.418, -22.207, -1.167), (-.245, -21.980, -1.136), (-.065, -21.741, -1.077), (.217, -21.358, -.942)],
     [(-.185, -23.570, -.910), (.012, -23.334, -1.019), (.213, -23.084, -1.063), (.400, -22.845, -1.070), (.573, -22.618, -1.038), (.752, -22.378, -.980), (1.035, -21.995, -.845)]),
    ([(-.074, -24.483, -.910), (.210, -24.600, -1.019), (.509, -24.716, -1.063), (.793, -24.822, -1.070), (1.061, -24.919, -1.038), (1.344, -25.018, -.980), (1.794, -25.173, -.845)],
     [(.287, -23.512, -1.008), (.572, -23.628, -1.117), (.871, -23.744, -1.161), (1.155, -23.851, -1.167), (1.423, -23.948, -1.136), (1.706, -24.047, -1.077), (2.156, -24.201, -.942)]),
    ([(1.393, -26.284, .491), (1.689, -26.255, .357), (1.949, -26.218, .168), (2.171, -26.180, -.036), (2.353, -26.139, -.254), (2.525, -26.094, -.501), (2.771, -26.018, -.924)],
     [(1.413, -27.310, .317), (1.709, -27.282, .184), (1.969, -27.245, -.005), (2.190, -27.206, -.210), (2.372, -27.166, -.428), (2.545, -27.121, -.675), (2.790, -27.044, -1.098)]),
    ([(1.398, -1.906, -.979), (1.505, -1.618, -1.088), (1.617, -1.317, -1.133), (1.722, -1.032, -1.139), (1.820, -.765, -1.108), (1.924, -.484, -1.049), (2.087, -.037, -.914)],
     [(2.375, -2.266, -.972), (2.482, -1.978, -1.082), (2.593, -1.678, -1.126), (2.698, -1.393, -1.132), (2.797, -1.125, -1.101), (2.900, -.844, -1.043), (3.064, -.397, -.907)]),
    ([(10.364, 3.116, -.987), (10.481, 3.400, -1.096), (10.597, 3.699, -1.140), (10.703, 3.983, -1.146), (10.800, 4.252, -1.115), (10.899, 4.534, -1.057), (11.054, 4.984, -.921)],
     [(11.336, 2.754, -.890), (11.452, 3.038, -.998), (11.568, 3.337, -1.043), (11.675, 3.621, -1.049), (11.772, 3.890, -1.017), (11.871, 4.172, -.959), (12.025, 4.622, -.824)]),
    ([(12.678, 5.690, -.668), (12.861, 5.274, -.471), (12.969, 5.007, -.373), (13.064, 4.745, -.302), (13.155, 4.458, -.263), (13.239, 4.146, -.257), (13.301, 3.831, -.313)],
     [(13.625, 5.939, -1.023), (13.808, 5.524, -.827), (13.915, 5.256, -.728), (14.011, 4.995, -.657), (14.101, 4.708, -.618), (14.186, 4.395, -.612), (14.248, 4.080, -.668)]),
    ([(12.914, 1.408, -.141), (12.969, 1.087, -.125), (13.009, .769, -.173), (13.036, .478, -.252), (13.053, .213, -.361), (13.063, -.059, -.500), (13.068, -.480, -.760)],
     [(13.915, 1.568, -.379), (13.970, 1.247, -.364), (14.009, .929, -.412), (14.037, .638, -.491), (14.053, .373, -.600), (14.064, .101, -.739), (14.069, -.320, -.999)]),
]
# The dark pieces of metal on the deck of both wrecked ends, as their middle and their size.
RUBBLE = [
    ((-1.81, -24.99, -1.23), (.16, .45, .22)), ((-1.54, -25.62, -1.21), (.46, .42, .27)), ((-1.28, -23.69, -1.12), (.88, .70, .51)), ((-1.35, -25.01, -1.24), (.34, .30, .26)),
    ((-1.29, -23.20, -1.19), (.22, .29, .32)), ((-.96, -24.85, -1.18), (.24, .40, .28)), ((-.40, -24.00, -1.18), (.62, .23, .26)), ((-.41, -21.55, -1.21), (.52, .51, .23)),
    ((-.47, -24.76, -1.18), (.29, .43, .28)), ((.48, -26.12, -1.22), (.39, .29, .26)), ((.80, -25.48, -1.19), (.28, .27, .28)), ((1.23, -23.49, -1.19), (.42, .36, .32)),
    ((1.17, -26.70, -1.20), (.28, .24, .30)), ((1.33, -27.05, -1.17), (.27, .23, .28)), ((10.18, 1.66, -1.10), (.70, .88, .51)), ((10.04, 3.21, -1.16), (.36, .42, .32)),
    ((10.25, 3.51, -1.19), (.51, .52, .23)), ((10.21, .96, -1.17), (.29, .22, .32)), ((10.85, 2.43, -1.16), (.23, .62, .26)), ((11.61, 2.36, -1.16), (.43, .29, .28)),
    ((11.71, 1.86, -1.16), (.40, .24, .28)), ((11.84, 1.02, -1.21), (.46, .16, .22)), ((11.86, 1.48, -1.22), (.30, .34, .27)), ((12.33, 3.62, -1.17), (.27, .28, .28)),
    ((12.47, 1.29, -1.19), (.42, .46, .27)), ((12.97, 3.31, -1.20), (.29, .39, .26)), ((13.55, 4.00, -1.18), (.24, .28, .30)), ((13.91, 4.16, -1.15), (.23, .27, .29)),
]


def to_main(p):
    return np.stack([-p[..., 1], p[..., 0], p[..., 2]], -1)


PLACES = {'main': (to_main, np.array([CENTRE, 0, 0])), 'branch': (lambda p: p, np.array([0, AXIS, 0]))}


def placed(way, shape):
    """A part from the frame of corridor.py in its place in the room. A shape of walls comes from the turned frame first."""
    turn, shift = PLACES[way]
    keys = ('positions', 'normals') if 'positions' in shape else ('points', 'normals')
    if 'points' in shape:
        shape = corridor.turned(shape)
    return shape | {keys[0]: turn(shape[keys[0]]) + shift, keys[1]: turn(shape[keys[1]])}


def renewed(grid, points):
    """The same surface with other points, and with the normals that belong to them."""
    host, uvs, low = grid.host, grid.uvs, grid.low
    Grid.__init__(grid, points, grid.flat + low, grid.material, grid.normals)
    grid.host, grid.uvs = host, uvs
    return grid


def twisted(parts, one, other, side, x0, x1):
    """Turns a flat panel on the line `one` so that its far side lies on the line `other`."""
    a, b = wall(one, side), wall(other, side)
    out = []
    for grid in parts:
        p = grid.points.copy()
        q = p.reshape(-1, 3)
        s = a.s[((q[:, None, [0, 2]] - a.q[None, ::4]) ** 2).sum(-1).argmin(1) * 4]
        share = np.clip((-q[:, 1] - x0) / (x1 - x0), 0, 1)[:, None]
        q[:, [0, 2]] += share * (b.at(s / a.length * b.length) - a.at(s))
        out.append(renewed(grid, q.reshape(p.shape)))
    return out


def lines_of(entry):
    """The line of each side of a damaged panel."""
    return entry if isinstance(entry, tuple) else (entry, entry)


def opening(inset=0.0, arc=33, flat=25):
    """The outline of the opening round a door, from its middle. It has two level edges and two arcs. `inset` makes it smaller on all sides."""
    half, r = 1.36 - inset, 1.4625 - inset
    turn = np.linspace(-1, 1, arc) * np.arcsin(half / r)
    right = np.stack([1.1625 + r * np.cos(turn), r * np.sin(turn)], 1)
    level = np.linspace(right[-1, 0], -right[-1, 0], flat)[1:-1]
    top = np.stack([level, np.full(len(level), half)], 1)
    return np.concatenate([right, top, -right, -top, right[:1]])


def entry_border():
    """The pale border round the door of the entry."""
    rows = np.stack([opening(-.02), opening(-.014), opening(.15)])
    rows[..., 1] = np.clip(rows[..., 1] + .09, -1.30, 1.586)
    out = np.array([5.372, 5.360, 5.360])[:, None] * np.ones(rows.shape[1])
    points = np.stack([CENTRE - out, sum(ENTRY) / 2 + rows[..., 0], rows[..., 1]], -1)
    return [Grid(points, rows, np.full((2, rows.shape[1] - 1), HULL), np.array([1.0, 0, 0]))]


def side_wall(way, side):
    """All panels, ribs and dark sheets of one wall."""
    key, out = (way, side), []
    get = lambda table, x: near(table.get(key, {}), x)
    for a, b, count in STRETCHES[key]:
        out += corridor.sheet(side, a, b)
        for n in range(count):
            x0, x1 = (round(a + k * (b - a) / count, 3) for k in (n, n + 1))
            hole = any(abs(x - x0) < .03 for x in HOLES.get(key, ()))
            for table, profile, kind in ((BROKEN_UPPER, UPPER, service), (BROKEN_SLOPE, SLOPE, corridor.slatted), (BROKEN_LOWER, LOWER, corridor.lower)):
                broken = get(table, x0)
                one, other = lines_of(broken or profile)
                curve = wall(one, side, profile is SLOPE)
                if hole and profile is UPPER:
                    parts = [plate(curve, x0 + .02, x1 - .02, 0, 0, PERFORATED)]
                else:
                    parts = corridor.door(kind, curve, x0, x1, *([n % 2] if profile is LOWER else []))
                    if broken:   # Its frame and its back can be seen past the edge.
                        parts.append(plate(curve, x0 + .02, x1 - .02, 0, 0, HULL, HULL, -.05))
                if broken and profile is LOWER:  # The red edge has come up with it.
                    foot = [[(2.64, -1.27), line[0]] for line in (one, other)]
                    red = [plate(wall(foot[0], side), x0 + .004, x1 - .004, .004, .004, RED, RED)] if foot[0][1][1] > -1.0 or foot[1][1][1] > -1.0 else []
                    out += twisted(red, *foot, side, x0, x1) if one is not other else red
                out += twisted(parts, one, other, side, x0, x1) if one is not other else parts
            out += corridor.strip(wall(STRIP, side), x0, x1)
    for a, b in RIBS[key]:
        broken = get(BROKEN_FOOT, a)
        # Beside the entry the dark sheet ends inside its wall. It would show there.
        reach = [.05 if key == ('main', 1) and abs(x - edge) < .1 else .30 for x, edge in ((a, -9.54), (b, -15.49))]
        parts = corridor.rib(side, a, b, reach)
        if broken:
            foot = corridor.rib_foot(side, a, b, broken[0])
            parts = twisted(foot, *broken, side, a, b) + parts[len(foot):]
        out += parts
    return out


def fin_strip():
    """The dark upright strip in the west wall. The line of lamps and the red strip run over it."""
    a, b = FINS
    out = corridor.sheet(1, a, b) + corridor.strip(wall(STRIP, 1), a, b)
    return out + [corridor.fins(wall(line, 1), a, b, 5) for line in (UPPER, SLOPE, LOWER)]


def red_edges():
    """The red edge between the grates and the walls, for each way."""
    out = {'main': [], 'branch': []}
    for (way, side), runs in {('main', 1): [(SOUTH, ENTRY[0] + .05), (ENTRY[1] - .05, NORTH)], ('main', -1): [(SOUTH, TURNS[0]), (TURNS[1], NORTH)],
                              ('branch', 1): [(MOUTH, EAST)], ('branch', -1): [(MOUTH, EAST)]}.items():
        for a, b in runs:
            at = np.linspace(a, b, max(1, round((b - a) / 2.36)) + 1)
            out[way] += [plate(wall(EDGE, side), x0 + .002, x1 - .002, 0, 0, RED, RED) for x0, x1 in zip(at, at[1:])]
    return out


def entry():
    """The floor and the ceiling of the opening to the first corridor, in the room."""
    out = []
    put = lambda texture, x0, x1, y0, y1, z0, z1, way, bevel=.004: out.append(trims.block(texture, (x0, y0, z0), (x1, y1, z1), (2, way), bevel))
    south, north, middle = -15.49, -9.54, (-14.51, -10.52)
    put('rs_umber', -5.42, -2.58, south - .02, north + .02, -1.31, -1.272, 1, .001)
    for x0, x1 in ((-3.88, -3.45), (-3.28, -2.87)):                      # The two red plates.
        for y0, y1 in ((middle[0], -12.52), (-12.51, middle[1])):
            put('rs_wine', x0, x1, y0, y1, -1.30, -1.264, 1, .006)
    for x0, x1 in ((-5.07, -4.65), (-4.48, -4.05)):                      # The two rows of bright plates.
        put('rs_iron', x0, x1, *middle, -1.30, -1.266, 1)
        at = np.linspace(*middle, 5)
        for y0, y1 in zip(at, at[1:]):
            glass = trims.block('h2_guide', (x0 + .025, y0 + .02, -1.29), (x1 - .025, y1 - .02, -1.2625), (2, 1), .003)
            p = glass['positions']
            glass.update(lightmap=False, uv=np.stack([(p[:, 1] - y0) / (y1 - y0), (p[:, 0] - x0) / (x1 - x0)], -1))
            out.append(glass)
    for x0, x1 in ((-4.65, -4.48), (-4.05, -3.88), (-3.45, -3.28)):      # The pale strips with two slots.
        for y0, y1 in ((south, middle[0]), (middle[1], north)):
            put(PLAIN, x0 + .01, x1 - .01, y0, y1, -1.30, -1.262, 1)
            for k in (.27, .73):
                y = y0 + k * (y1 - y0)
                put('rs_iron', (x0 + x1) / 2 - .022, (x0 + x1) / 2 + .022, y - .16, y + .16, -1.28, -1.2605, 1, .002)
    # The ceiling, with two pale plates with slots and four red stripes.
    put(PLAIN, -5.42, -3.33, south - .02, north + .02, 1.588, 1.66, -1)
    for y0, y1 in ((-15.16, -12.58), (-12.45, -9.87)):
        put(PLAIN, -4.98, -4.46, y0, y1, 1.562, 1.60, -1, .010)
        for n in range(16):
            y = y0 + .10 + (n + .5 + .7 * (n // 4 - 1.5) * .5) * (y1 - y0 - .20) / 16
            for x in (-4.85, -4.61):
                put('rs_iron', x - .040, x + .040, y - .042, y + .042, 1.5605, 1.58, -1, .002)
    for x in (-4.29, -4.035, -3.785, -3.535):
        put('rs_wine', x - .064, x + .064, -15.12, -9.91, 1.574, 1.60, -1, .006)
    return out


def entry_sides():
    """The straight sides of the entry, with a red border along the curve and a red band in the middle, and the edge between them and the ribs."""
    line = LOWER + STRIP[1:] + UPPER + SLOPE[1:4]
    d, z = np.array(line).T
    out, back = [], 5.44
    rows = lines(-1.295, 1.62, .05, (-1.215, -1.20), (-.115, -.10), (.28, .295), (1.53, 1.545), detail=2)
    edge = np.interp(rows, z, d)
    lean = np.hypot(np.gradient(edge, rows), 1)                          # The border is as wide where the curve runs flat.
    lean = np.convolve(np.pad(np.minimum(lean, 6), 4, 'edge'), np.ones(9) / 9, 'valid')     # Without kinks at the corners of the line.
    share = np.r_[0, np.linspace(0, 1, 9)[1:]]
    for y, way in ((-15.49, 1), (-9.54, -1)):
        first = np.minimum(edge + .055 * lean, back - .15)
        far = np.concatenate([np.stack([edge, first - .012, first], 1), first[:, None] + (back - .072 - first)[:, None] * share[1:], np.tile([back - .060, back], (len(rows), 1))], 1)
        middle = (rows > -.105) & (rows < .285)
        high = np.zeros(far.shape)
        field = ~middle & (rows > -1.205) & (rows < 1.535)
        high[field, 2:-2] = -.010                                        # The pale fields lie a little deeper than the red parts.
        points = np.stack([CENTRE - far, y + way * (high + .004), np.broadcast_to(rows[:, None], far.shape)], -1)
        cell = (rows[1:] + rows[:-1]) / 2
        kind = np.full((len(rows) - 1, far.shape[1] - 1), HULL)
        kind[:, :2] = RED
        kind[(cell > -.108) & (cell < .288) | (cell < -1.21) | (cell > 1.54)] = RED
        kind[:, -2:] = RED
        out.append(Grid(points, np.stack([far, np.broadcast_to(rows[:, None], far.shape)], -1), kind, np.array([0, way, 0.0])))
    return out


def entry_rims():
    """The red edge between the straight sides and the ribs beside them."""
    line = [(2.65, -1.27)] + LOWER[1:] + STRIP[1:] + UPPER + SLOPE[1:4]
    return [plate(wall(line, 1), a, b, .008, .008, RED, RED, -.03) for a, b in ((-15.58, -15.485), (-9.545, -9.46))]


def fallen_plate():
    """The bent red plate that came down in the south end, from nine points of the original's."""
    nine = np.array([[(-3.817, -23.055, -.809), (-3.499, -22.042, -.836), (-3.204, -21.029, -.989)],
                     [(-2.724, -23.399, -.812), (-2.430, -22.386, -1.101), (-2.095, -21.372, -.959)],
                     [(-1.625, -23.742, -.758), (-1.328, -22.729, -1.026), (-1.031, -21.716, -1.258)]]) + [0, 0, .055]     # Clear of the handles on the wall.
    at = np.linspace(0, 2, 17)
    way = np.stack([(at - 1) * (at - 2) / 2, at * (2 - at), at * (at - 1) / 2], 1)
    top = np.einsum('ai,bj,ijk->abk', way, way, nine)
    flat = np.stack(np.meshgrid(at * .57, at * .53, indexing='ij'), -1)
    out = [Grid(top, flat, np.full((16, 16), RED), np.array([0, 0, 1.0])), Grid(top - [0, 0, .035], flat, np.full((16, 16), DARK), np.array([0, 0, -1.0]))]
    middle = top.mean((0, 1))
    for side in (top[0], top[-1], top[:, 0], top[:, -1]):
        away = side.mean(0) - middle
        out.append(Grid(np.stack([side, side - [0, 0, .035]]), np.stack([np.stack([at * .55, np.full(17, h)], -1) for h in (0, .035)]), np.full((1, 16), RED), away / np.linalg.norm(away)))
    return out


def entry_edge():
    """The front edge of the entry's ceiling. Its middle has a relief of fields, and each side has two long slots."""
    line = wall([(3.34, 1.600), (2.98, 1.65), (2.63, 1.700)], 1)
    span = np.sort(line.q[[0, -1], 1])
    out = [plate(line, ENTRY[0], ENTRY[1], -.02, -.02, DARK, DARK, -.05)]

    def field(a, b):
        half = (b - a - .012) / 2
        return Door(line, -(a + b) / 2, span[0] + .001, span[1] - .001, -half, half)

    middle = field(-14.51, -10.52)
    t = middle.tall
    for down in (.10, .54):
        for left, right, corner in ((.03, .11, 0), (.13, .34, None), (.37, .485, 1), (.515, .63, 0), (.66, .87, None), (.89, .97, 1)):
            r = [.02] * 4
            if corner is not None:
                r[corner if down < .5 else 3 - corner] = .13
            middle.field(down * t, .36 * t, left, right, r)
    out += middle.parts
    for a, b in ((ENTRY[0] + .02, -14.51), (-10.52, ENTRY[1] - .02)):
        side = field(a, b)
        side.field(.14 * t, .72 * t, .10, .90, (.2, .2, .2, .2))
        for left in (.36, .56):
            side.patch(.20 * t, .60 * t, left, left + .07, .0235, .0235, DARK, HULL, .006)
        out += side.parts
    return out


# The lamps. Their shapes are those of the first corridor.
DEAD_LINE = {('main', 1): [(SOUTH, -18.2), (.3, 5.2)], ('main', -1): [(SOUTH, -18.2)], ('branch', 1): [(MOUTH, EAST)], ('branch', -1): [(MOUTH, EAST)]}
DEAD_RIB = {'main': -24.9, 'branch': 11.8}     # Ribs further into the wreck than this are dark.
GLASS = ('h2_white', 'h2_guide')


def lamp_kits():
    """The lamps of one rib, one panel of the line in the wall and one length of the line in the ceiling, for the right wall. Each lies round X = 0."""
    kits = dict(rib=[], line=[], back=[], ceiling=[])
    for part in carried.corridor():
        points, faces = part['positions'], part['indices']
        number = carried.pieces(points, faces)
        for n in np.unique(number):
            used, own = np.unique(faces[number == n], return_inverse=True)
            p = points[used]
            low, high, d = p.min(0), p.max(0), abs(p[:, 1])
            if high[1] > 0:
                continue
            piece = part | dict(positions=p, normals=part['normals'][used], uv=part['uv'][used], indices=own.reshape(-1, 3))
            add = lambda kit, middle: kits[kit].append(piece | dict(positions=p - [middle, 0, 0]))
            line = d.min() > 4.7 and low[2] > .1 and high[2] < .48
            if low[0] > 7.0 and high[0] < 7.5 and d.min() > 2.7 and not line:
                add('rib', 7.255)
            elif line and low[0] > 2.7 and high[0] < 3.84:
                add('line', 3.286)
                if high[0] < 2.8:        # The bracket at the other end.
                    turned = piece | dict(positions=(p - [3.286, 0, 0]) * [-1, 1, 1], normals=piece['normals'] * [-1, 1, 1], indices=piece['indices'][:, ::-1])
                    kits['line'].append(turned)
            elif line and low[0] > 2.7 and high[0] - low[0] > 4 and high[0] < 7.2:
                add('back', 4.895)
            elif d.max() < 1.5 and low[2] > 1.6 and low[0] > .1 and high[0] < 1.4:
                add('ceiling', .775)
    return kits


def lamp_at(kit, side, x, wide=1.0, dead=False):
    """One lamp in the frame of corridor.py. `wide` stretches it along the room. A dead one has dull glass."""
    out = []
    for part in kit:
        p, n = part['positions'] * [wide, 1, 1], part['normals'].copy()
        if side > 0:
            p, n = p * [-1, -1, 1], n * [-1, -1, 1]
        new = part | dict(positions=p + [x, 0, 0], normals=n, new=True)
        if part['texture'] in GLASS and (dead(part) if callable(dead) else dead):
            new.update(texture='rs_dim')
        out.append(new)
    return out


def set_lamp(kit, way, side, x, wide=1.0, dead=False, sag=False):
    """One lamp in its place in the room."""
    out = lamp_at(kit, side, x, wide, dead)
    for part in out if sag else ():
        part['positions'][:, 2] -= np.interp(part['positions'][:, 0], *SAG[way])
    return [placed(way, part) for part in out]


def round_line(corner, count=6):
    """The line of light in the ceiling round a corner."""
    out = []
    for n in range(count):
        lens = corner.surface([(1.40, 1.956), (1.395, 1.938), (1.31, 1.930), (1.225, 1.938), (1.22, 1.956)][::-1], RED, round_m=0, count=6, start=n / count + .0025, end=(n + 1) / count - .0025)
        mesh = lens.mesh(RED, None)
        out.append(dict(texture='h2_white', lightmap=False, new=True, positions=mesh['points'], normals=mesh['normals'], uv=np.full((len(mesh['points']), 2), .5), indices=mesh['faces']))
    return out


def housings(original):
    """The pale housings of the tall lamps, and how the lamp of each rib stands."""
    out, stand = [], {}
    for way, (turn, shift) in PLACES.items():
        matrix = turn(np.eye(3))                      # The rows are the turned axes, so its transpose turns back.
        ribs = [(side, a, b) for (w, side), those in RIBS.items() if w == way for a, b in those]
        boxes, lamps = corridor.housings(original, ribs, (lambda p: (p - shift) @ matrix.T, lambda p: turn(p) + shift))
        out += boxes
        stand |= {(way, *key): lamp for key, lamp in lamps.items()}
    return out, stand


def rib_lamp(kit, lamp):
    """The lamp of a rib without its dark box, as it stands in the original. `lamp` comes from `housings`."""
    out = []
    for part in kit:
        p = part['positions']
        if part['texture'] in corridor.HOOD:
            continue
        if p[:, 2].min() < 0:
            d, z, (way, across) = corridor.tilted(-p[:, 1], p[:, 2], lamp[:2])
            n = part['normals']
            part = part | dict(positions=np.c_[p[:, 0], -d, z], normals=np.c_[n[:, 0], n[:, 1] * across[0] - n[:, 2] * way[0], n[:, 2] * way[1] - n[:, 1] * across[1]])
            if part['texture'] == 'h2_ruby' and not lamp[2]:
                part['texture'] = PLAIN           # Three frames in the original are grey.
        out.append(part)
    return out


def lamps_in_place(stand):
    kits, out = lamp_kits(), []
    for key, stretches in STRETCHES.items():
        way, side = key
        out_here = lambda x: any(a <= x <= b for a, b in DEAD_LINE.get(key, ()))
        panels = [(a + n * (b - a) / count, a + (n + 1) * (b - a) / count) for a, b, count in stretches for n in range(count)]
        for a, b in panels + ([FINS] if key == ('main', 1) else []):
            out += set_lamp(kits['line'], way, side, (a + b) / 2, (b - a) / 1.0725, out_here((a + b) / 2))
            out += set_lamp(kits['back'], way, side, (a + b) / 2, (b - a) / 4.29)
        for a, b in RIBS[key]:
            deep = a < DEAD_RIB['main'] if way == 'main' else a > DEAD_RIB['branch']
            # The small lamp near the ceiling is also out on the first rib of the branch.
            out += set_lamp(rib_lamp(kits['rib'], stand[way, side, a]), way, side, (a + b) / 2, 1, lambda part, deep=deep: deep or way == 'branch' and part['texture'] == 'h2_white')
        runs = [(MOUTH, EAST, True)] if way == 'branch' else [(SOUTH, -18.17, True), (-18.17, NORTH if side > 0 else TURNS[0], False)] + (
            [(TURNS[1], NORTH, False)] if side < 0 else [])
        for a, b, dead in runs:
            count = round((b - a) / 1.178)
            for x in a + (np.arange(count) + .5) * (b - a) / count:
                out += set_lamp(kits['ceiling'], way, side, x, (b - a) / count / 1.178, dead, True)
    for y in TURNS:                       # The line of light turns with the corner.
        out += round_line(Corner(y))
    return out


class Corner:
    """The frame of a round corner. The wall turns by 90 degrees round its own back edge."""
    rim = False         # In a bend a pale rim joins the line of light to the red ceiling.

    def __init__(self, y):
        self.at, self.way = np.array([CENTRE + BACK, y]), 1 if y < AXIS else -1

    def radius(self, d):
        return BACK - d

    def point(self, d, turn, z):
        """The place `d` metres from the middle of the corridor. `turn` goes from 0 in the main corridor to 1 in the branch."""
        r, w = self.radius(np.asarray(d, float)), np.asarray(turn) * np.pi / 2
        return np.stack(np.broadcast_arrays(self.at[0] - r * np.cos(w), self.at[1] + self.way * r * np.sin(w), z), -1)

    def surface(self, line, material, high=0.0, round_m=.03, count=48, start=0, end=1):
        """A smooth surface over a line of (distance, height). It looks away from the back edge or down."""
        curve = Curve(line, round_m=round_m)
        s = lines(0, curve.length, .05)
        # The ends reach a little into the straight walls, so that no slit is left.
        turn = np.linspace(start - .003 * (start == 0), end + .003 * (end == 1), count + 1)
        q = curve.at(s) + curve.normal(s) * high
        points = self.point(q[:, None, 0], turn[None], q[:, None, 1])
        n = curve.normal(s)
        away = self.point(q[:, None, 0] + n[:, None, 0], turn[None], q[:, None, 1] + n[:, None, 1]) - points
        r = self.radius(curve.at(s)[:, 0].mean())
        flat = np.stack(np.meshgrid(s, turn * r * np.pi / 2, indexing='ij'), -1)
        return Grid(points, flat, np.full((len(s) - 1, count), material), away)

    def ring(self, d, z, radius, kind, detail=12):
        turn = np.linspace(-.004, 1.004, 33)
        return tube(self.point(d, turn, z), radius, kind, detail)


def inside(line):
    """The line in the order in which its clean side looks to the middle of the room."""
    line = sorted(line, key=lambda p: p[0])
    return line if Curve(line).inside[:, 0].mean() < 0 else line[::-1]


def inside_edge():
    return inside([(d + 1e-4 * n, z) for n, (d, z) in enumerate(EDGE)])


def corner_wall(corner, thick=False):
    """The smooth walls of a round corner, with all that follows them."""
    out = [corner.surface(inside(LOWER), HULL), corner.surface(inside(UPPER), HULL), corner.surface(inside(STRIP), MAROON)]
    out.append(corner.surface(SLOPE[::-1], HULL))
    out.append(corner.surface((UPPER[:-1] + [(3.885, 1.41)] + SLOPE[1:])[::-1], DARK, -.02))     # Behind the joint between the two upper parts.
    out.append(corner.surface([(4.84, .44), (4.84, .18)], HULL, round_m=0, count=12))       # The post between the two lines of lamps.
    # The cornice, and the edges of the line of light.
    out.append(corner.surface([(2.61, 2.38), (2.61, 1.71), (2.62, 1.70), (2.68, 1.70)], HULL, round_m=0))
    return out + corner_trim(corner, thick=thick)


def corner_shade(corner):
    """The shadows on the cornice, over the dark channel and over the pipes of a round corner. Without them the corner was brighter than the straight parts on both sides."""
    out = [shade(np.linspace(0, 1, 33), lambda d, turn, z: corner.point(d, turn, z)) for shade in (corridor.cornice_shade, corridor.channel_shade)]
    if not corner.rim:              # Between the box of the light and the two straight strips.
        ring = np.concatenate([corner.point(d, np.linspace(a, b, n), 2.16) for d, a, b, n in ((1.142, 0, 0, 1), (1.18, 0, 1, 33), (1.142, 1, 1, 1))])
        tip = np.array([[CENTRE + 1.142, AXIS - corner.way * 1.142, 2.16]])
        points, n = np.concatenate([ring, tip]), np.arange(34)
        faces = np.stack([n, n + 1, np.full(34, 35)], 1)
        up = np.cross(points[faces[9, 1]] - points[faces[9, 0]], points[35] - points[faces[9, 0]])[2] > 0
        out.append(out[1] | dict(positions=points, normals=np.tile([0., 0, -1], (36, 1)), uv=np.tile(out[1]['uv'][:1], (36, 1)), indices=faces[:, ::-1] if up else faces))
    return out


def corner_trim(corner, clamps=(.24, .50, .76), thick=False):
    """The red edge, the edges of the line of light and the dark channel with its pipes, round a corner."""
    out = [corner.surface(inside_edge(), RED, round_m=0)]
    # Round a corner of two corridors the line of light hangs in a narrow box of its own. In a bend the red ceiling lies beside it.
    beside = [([(1.135, 1.70), (1.165, 1.70)], HULL), ([(1.165, 1.70), (1.165, 1.80)], HULL), ([(1.105, 1.79), (1.105, 1.99)], HULL), ([(1.103, 1.99), (1.103, 1.79)], HULL)] if corner.rim else [
        ([(1.215, 1.945), (1.19, 1.945)], HULL), ([(1.19, 1.945), (1.215, 1.945)], HULL), ([(1.19, 1.945), (1.19, 2.38)], HULL), ([(1.19, 2.38), (1.19, 1.945)], HULL)]
    # The first two close the room under the grate and behind the red edge.
    for line, kind in (*beside, ([(2.66, -1.05), (2.66, -1.40)], RED), ([(2.75, -1.38), (2.02, -1.38)], DARK),
                       ([(1.405, 1.945), (1.405, 2.38)], SHADE), ([(1.405, 2.38), (1.405, 1.945)], SHADE), ([(1.405, 1.945), (1.43, 1.945)], SHADE),
                       ([(1.43, 1.945), (1.43, 2.38)], SHADE), ([(1.09 if corner.rim else 1.19, 1.975), (1.44, 1.975)], SHADE), ([(1.20, 2.36), (2.72, 2.36)], DARK)):
        out.append(corner.surface(line, kind, round_m=0))
    if thick:
        out.append(corridor.thick_pipe(corner.point(corridor.THICK[0], np.linspace(-.004, 1.004, 49), corridor.THICK[1])))
        out += [corner.ring(d, z, radius, SHADE) for d, radius, z in corridor.SLIM]
    for d, radius in corridor.BESIDE_THICK if thick else corridor.CHANNEL:
        out.append(corner.ring(d, 2.35 - radius, radius, DARK))
        for turn in (.18, .52, .86):
            at = corner.point(d, turn + np.array([-.010, -.009, .009, .010]), 2.35 - radius)
            out.append(tube(at, [radius, radius * 1.18, radius * 1.18, radius], DARK, 12))
    for turn in clamps:                                                      # The clamps that carry the pipes.
        out.append(tube(corner.point(np.array([1.42, 1.78 if thick else 2.62]), turn, 2.17), .018, DARK, 8))
    return out


def fill(corner):
    """The ceiling between the round line of light and the two straight middle strips. Pipes run under a dark ground there, as high as in the channels."""
    turn = np.linspace(0, 1, 49)
    x0, y0 = CENTRE + 1.14, AXIS - corner.way * 1.14
    beside = lambda p: np.stack([np.maximum(p[..., 0], x0), np.minimum(p[..., 1] * corner.way, y0 * corner.way) * corner.way, p[..., 2]], -1)
    above = lambda line, z: np.concatenate([line[:, :2], np.full((len(line), 1), z)], 1)
    down, out = np.array([0, 0, -1.0]), []

    def surface(rows, kind, inward):
        points = np.stack(rows)
        out.append(Grid(points, np.stack([points[..., 0] + points[..., 1] * .5, points[..., 1] + points[..., 2]], -1), np.full((len(rows) - 1, points.shape[1] - 1), kind), inward))

    corners = np.array([[x0, y0, 2.36]])
    edge = np.concatenate([corner.point(1.138, np.zeros(1), 2.36), corner.point(1.20, turn, 2.36), corner.point(1.138, np.ones(1), 2.36)])       # It begins and ends at the straight strips.
    surface([edge, np.repeat(corners, 51, 0)], DARK, down)
    ends = beside(corner.point(.97, np.array([0.0, 1.0]), 1.70))
    for end, side in ((ends[0], [1, 0, 0]), (ends[1], [0, -corner.way, 0])):       # The edges of the straight strips.
        line = np.stack([end, corners[0]])
        surface([above(line, 1.70), above(line, 2.38)], HULL, np.array(side, float))
        cap = np.stack([end, end - .040 * np.array(side, float)])          # The straight strip stands 35 mm further back. Without this end a black slot shows there.
        surface([above(cap, 1.70), above(cap, 2.38)], HULL, (end - corners[0]) * [1, 1, 0] / np.linalg.norm((end - corners[0])[:2]))
    rng, y = np.random.default_rng(7), .03
    while True:
        radius = rng.choice([.028, .040, .055, .070])
        at = y0 - corner.way * (y + radius)
        reach = BACK - 1.30                                     # The pipes end inside the box of the light.
        far = (at - corner.at[1]) * corner.way
        x1 = corner.at[0] - np.sqrt(max(reach ** 2 - far ** 2, 0))
        if x1 - x0 < .25:
            break
        out.append(tube(np.array([[x0, at, 2.35 - radius], [x1, at, 2.35 - radius]]), radius, rng.choice([SHADE, DARK, DARK]), 12))
        y += 2 * radius + rng.uniform(.004, .022)
    return out


def ceiling():
    """The flat parts of the ceiling, as pairs of the way and the parts."""
    plates = corridor.red_plates((SOUTH, NORTH), [HANGING] + WELLS['main'])
    # The perforated back shows between the first two wells.
    plates = [p for p in plates if not (BARE[0] - .01 < p['positions'][:, 0].min() and p['positions'][:, 0].max() < BARE[1] + .01)]
    main = plates + [down('rs_perforated', *BARE, -1.14, 1.14, 1.74, 1.80), down(PLAIN, NORTH - .035, NORTH + .06, -2.66, 2.66, 1.635, 1.78)]
    for a, b in [HANGING] + WELLS['main']:
        main += corridor.well(a, b)
    branch = corridor.red_plates((CENTRE + 1.14, EAST), WELLS['branch'])
    for a, b in WELLS['branch']:
        branch += corridor.well(a, b)
    for key in STRETCHES:
        way, side = key
        spans = [(a + n * (b - a) / count, a + (n + 1) * (b - a) / count) for a, b, count in STRETCHES[key] for n in range(count)] + RIBS[key]
        if key == ('main', 1):
            spans += [FINS] + [(a, a + 1.02) for a in np.arange(ENTRY[0], ENTRY[1] - .5, 1.02)]
        broken = BROKEN_CORNICE.get(key, {})
        whole = [s for s in spans if near(broken, s[0]) is None]
        parts = [p for a, b in RUNS[key] for p in corridor.channel(side, a, b, [], edges=[(a, ENTRY[0]), (ENTRY[1], b)] if key == ('main', 1) and a < ENTRY[0] < b else None)] + [p for a, b in whole for p in corridor.cornice(side, a, b)]
        for x0, line in broken.items():
            b = next(b for a, b in spans if abs(a - x0) < .03)
            parts.append(leaning(side, x0, b, *line))
        (main if way == 'main' else branch).extend(parts)
    for x, one in ((SOUTH, -1), (NORTH, 1)):                                          # The ends of the dark channels.
        main.append(trims.block('rs_iron', (x - .04, -2.70, 1.95), (x + .04, 2.70, 2.42), (0, -one), .003))
    branch.append(trims.block('rs_iron', (EAST - .02, -2.70, 1.40), (EAST + .06, 2.70, 2.42), (0, -1), .003))
    return [('main', [sagged('main', p) for p in main]), ('branch', [sagged('branch', p) for p in branch])]


def leaning(side, x0, x1, top, foot):
    """A part of the cornice that hangs loose."""
    part = upright(side, PLAIN, x0 + .004, x1 - .004, 2.61, 2.66, foot[1], top[1], -1, .010)
    p = part['positions']
    p[:, 1] += side * (foot[0] + (top[0] - foot[0]) * (p[:, 2] - foot[1]) / (top[1] - foot[1]) - 2.62)
    return part


def sagged(way, part):
    """Lowers a part of the ceiling where it has come down. The walls and what lies under the grates stay."""
    at, by = SAG[way]
    p = part['positions'] if isinstance(part, dict) else part.points
    x = p[..., 0] if isinstance(part, dict) else -p[..., 1]
    if p[..., 2].min() < 1.2 or abs(p[..., 1 if isinstance(part, dict) else 0]).max() > 1.5 and p[..., 2].min() < 1.9:
        return part
    p[..., 2] -= np.interp(x, at, by)
    return part


def pipes():
    """The pipes in the wells and in the straight parts of the dark channels, by the way they follow."""
    rng, main, branch = np.random.default_rng(31), [], []
    for a, b in [HANGING] + WELLS['main']:
        main += corridor.well_pipes(rng, a, b)
    for a, b in WELLS['branch']:
        branch += corridor.well_pipes(rng, a, b)
    for (way, side), runs in RUNS.items():
        for a, b in runs:
            for y, radius in corridor.CHANNEL:
                (main if way == 'main' else branch).extend(corridor.pipe(rng, a, b, side * y, 2.35 - radius, radius, DARK, DARK))
    return [('main', [sagged('main', p) for p in main]), ('branch', [sagged('branch', p) for p in branch])]


def rubble():
    """Torn pieces of dark metal."""
    rng, out = np.random.default_rng(5), []
    for middle, size in RUBBLE:
        part = trims.block(rng.choice(['rs_iron', 'rs_shaded', PLAIN], p=[.10, .30, .60]), -np.array(size) / 2, np.array(size) / 2, (2, 1), .012)
        p = part['positions']
        corner = np.sign(p)
        # Every corner of the box moves, so that no two pieces are alike.
        move = {tuple(c): rng.uniform(-.34, .10, 3) * size for c in np.unique(corner, axis=0)}
        p += corner * np.array([move[tuple(c)] for c in corner])
        turn = rng.uniform(0, np.pi)
        p[:, :2] = p[:, :2] @ np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])
        p[:, 2] += -1.262 - p[:, 2].min()
        p[:, :2] += middle[:2]
        q = p[part['indices']]
        n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        wrong = (n * (q.mean(1) - p.mean(0))).sum(1) < 0
        n[wrong] *= -1
        part['indices'][wrong] = part['indices'][wrong][:, ::-1]
        part['normals'][part['indices'].reshape(-1)] = np.repeat(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), 3, 0)
        out.append(part)
    return out


def shades():
    """The shadow over the line of lamps, and the dark bay with the fins. The opening of the first corridor and that bay have no lamps that burn."""
    out = []
    for (way, side), runs in STRETCHES.items():
        broken = lambda side, x, table=BROKEN_UPPER.get((way, side), {}): near(table, x)
        out += [placed(way, part) for part in over_lamps(UPPER, [(side, *run) for run in runs if (way, side, run[0]) not in DEAD], broken)]
    # The share of its brightness that the wall keeps along the bay, from the south to the north. The original is darkest beside the fins.
    along = [0, .1, .3, .5, .7, .85, 1]
    for line, keeps, lift in ((UPPER, [.82, .69, .64, .62, .73, .84, .95], 0), (LOWER, [.93, .84, .72, .70, .84, .93, 1], .10)):
        dark = lambda share, s, keeps=keeps, lift=lift: dimmed(np.minimum(1, np.interp(share, along, keeps) + lift * np.clip(s / 2.2, 0, 1) ** 2))
        out.append(placed('main', veil(line, 1, .41, 5.16, dark, .045, 'rs_deepshade', .16)))
    return out + [part for y in TURNS for part in corner_shade(Corner(y))]


def fallen(end, part):
    """A part of the wreckage from the frame of its end to the room."""
    keys = ('positions', 'normals') if 'positions' in part else ('points', 'normals')
    if end == 'east':
        part = part | {key: np.stack([-part[key][:, 1], part[key][:, 0], part[key][:, 2]], -1) for key in keys}
    return part | {keys[0]: part[keys[0]] + ((CENTRE, SOUTH, 0) if end == 'south' else (EAST, AXIS, 0))}


def groups():
    """All curved shapes, each group with the way that brings its meshes to their place."""
    turn = lambda way: lambda mesh: placed(way, mesh)
    out = [(side_wall(way, side), turn(way)) for way, side in STRETCHES] + [(fin_strip(), turn('main'))]
    out += [(shapes, turn(way)) for way, shapes in pipes()]
    for end in wreckage.ENDS:
        out += [(shapes, lambda mesh, end=end, way=way, shift=shift: fallen(end, corridor.moved(mesh, way, shift))) for shapes, way, shift in wreckage.build(end)[1]]
    out += [(shapes, turn(way)) for way, shapes in red_edges().items()] + [(entry_edge() + entry_rims(), turn('main')), (entry_sides() + entry_border() + fallen_plate(), lambda mesh: mesh)]
    corners = [Corner(y) for y in TURNS]
    out.append(([part for corner in corners for part in corner_wall(corner) + fill(corner)], lambda mesh: mesh))
    for one, other in LOOSE:
        shapes, way, shift = corridor.cover(corridor.BOXES, one, other)
        out.append((shapes, lambda mesh, way=way, shift=shift: corridor.moved(mesh, way, shift)))
    return out


def grates():
    """The grates of both corridors and round the two corners. They take the place of the bars of the first version."""
    import bend
    out = [placed(way, grate.on_side(part, side)) for way, side, a, b in GRATES for part in grate.strip(a, b, floor=True)]
    ring = [bend.bent(part) for part in grate.strip(bend.A, bend.B, BACK / (BACK - 2.345), floor=True)]
    for corner in map(Corner, TURNS):          # The bend turns from +X to +Y. This corner begins at -X.
        turn = np.array([-1, corner.way, 1])
        out += [part | dict(positions=(part['positions'] - [*bend.CENTRE, 0]) * turn + [*corner.at, 0], normals=part['normals'] * turn,
                            indices=part['indices'][:, ::-corner.way]) for part in ring]
    return out


def flat(original):
    """All flat parts, in the room. `original` holds the meshes of the original room."""
    boxes, stand = housings(original)
    return boxes + [placed(way, part) for way, parts in ceiling() for part in parts] + grates() + rubble() + [fallen(end, part) for end in wreckage.ENDS for part in wreckage.build(end)[0]] + entry() + lamps_in_place(stand)


def lights(offset):
    """One light for every lamp that burns."""
    out = []

    def lamp(at, colour, radius, aim, way=(0, 0, 0), half=0.0, cone=0, air=0):
        out.append(dict(at=np.add(at, offset), colour=colour, radius=radius, aim=aim, cone=cone, way=way, half=half, air=air))

    along = {'main': (0, 1, 0), 'branch': (1, 0, 0)}
    place = lambda way, x, d, z: (CENTRE - d, x, z) if way == 'main' else (x, AXIS + d, z)
    face = lambda way, d, z: (-d, 0, z) if way == 'main' else (0, d, z)
    # The lines of light in the ceiling. They are out over the south end and in the branch, where a weak light stands for what falls in from the corridor.
    for way, side, runs in (('main', 1, [(-18.17, NORTH)]), ('main', -1, [(-18.17, TURNS[0]), (TURNS[1], NORTH)]), ('branch', 1, [(MOUTH, 9.71)]), ('branch', -1, [(MOUTH, 9.71)])):
        for a, b in runs:
            count = max(1, round((b - a) / 2.36))
            for x in a + (np.arange(count) + .5) * (b - a) / count:
                lamp(place(way, x, side * 1.26, 1.90), WHITE * (1.08 if way == 'main' else .62), 4.6, (0, 0, -1), along[way], (b - a) / count / 2, air=.3)
    for y in TURNS:
        corner = Corner(y)
        for turn in (1 / 6, .5, 5 / 6):
            way = np.array([np.sin(turn * np.pi / 2), corner.way * np.cos(turn * np.pi / 2), 0])
            lamp(corner.point(1.26, turn, 1.90), WHITE * .95, 4.4, (0, 0, -1), way, .9, air=.3)
    # The line of lamps in the main corridor's walls. The bay with the strip of fins is dark.
    for side in (-1, 1):
        for a, b, _ in STRETCHES['main', side]:
            if b < -20 or side > 0 and .3 < a < 4:
                continue
            count = 3 if b - a > 5 else 2 if b - a > 3 else 1
            for x in a + (np.arange(count) + .5) * (b - a) / count:
                lamp(place('main', x, side * 4.86, .31), WHITE * .85, 3.0, face('main', -side, 0), along['main'], .9, air=.2)
    # The lamps of the ribs.
    for (way, side), ribs in RIBS.items():
        for a, b in ribs:
            x = (a + b) / 2
            if x < -24 or way == 'branch' and x > 10:
                continue
            lamp(place(way, x, side * 4.45, .32), WHITE * .75, 2.4, face(way, -side, 0), UP, .45, air=.3)
            if way == 'main':
                lamp(place(way, x, side * 3.62, 1.52), WHITE * .5, 2.2, face(way, -side * .4, -.92), along[way], .2)
    # The bright plates in the floor of the entry, and the lamps round both doors.
    lamp((-4.2, -12.52, -1.20), WHITE * .8, 4.2, (.6, 0, .8), (0, 1, 0), 1.8, air=.2)
    lamp((-3.4, -12.52, .5), WHITE * .55, 3.6, (-1, 0, -.1), (0, 1, 0), 1.6)  # The deck and the lamps light the doors at both ends.
    lamp((CENTRE, 14.9, .5), WHITE * .75, 3.6, (0, 1, -.1), (1, 0, 0), 1.6)
    for side in (-1, 1):
        lamp((CENTRE + side * 2.35, 17.25, .1), WHITE * .45, 2.2, (0, -1, 0), UP, .5)
    for end in wreckage.ENDS:
        for at, colour, radius, aim in wreckage.light(end, WHITE):
            part = fallen(end, dict(positions=np.array([at]), normals=np.array([aim])))
            lamp(part['positions'][0], colour, radius, part['normals'][0], UP, .3, air=.3)
    for side in (-1, 1):                                                  # What falls from the corridor on the southern heap.
        lamp((CENTRE + side * 1.26, -20.4, 1.85), WHITE * .27, 5.2, (0, -.45, -.89), (0, 1, 0), .9)
    return out


# Where the original's own lamps go dark.
DARKENED = [(corridor.SHIP_LAMPS, at, 5.9) for at in
            [(x, y, .3) for y in (-24.5, -18.5, -12.5, -6.5, -.5, 5.5, 11.5, 16.0) for x in (0,)] + [(8.0, 2.79, .3), (13.0, 2.79, .3)]]


def paints(folder):
    """The glass of a lamp that is out. It is a dull yellow, as on the original."""
    side = 64
    v = abs(np.linspace(-1, 1, side))[:, None]
    tone = (1 - .35 * v ** 4) * np.ones((1, side))
    corridor.tinted(folder, PLAIN, 'rs_louvre', .72)
    corridor.tinted(folder, PLAIN, 'rs_gratepale', (1.02, 1.03, 1.09))      # The plates of the grates are as pale as the walls.
    corridor.tinted(folder, 'h2_frame', 'rs_shadered', .72)    # The walls round the doors lie in shadow.
    corridor.tinted(folder, 'rs_frame', 'rs_wine', .85)       # The strip under the lamps.
    paint.tga(folder / 'rs_dim.tga', np.array([.245, .215, .140]) * tone[..., None])
