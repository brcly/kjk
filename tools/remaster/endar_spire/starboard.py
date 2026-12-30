"""The corridors of the Starboard Section of the Endar Spire (`m01ab_09a` in `end_m01ab`).

The brief is docs/remaster/endar-spire-starboard.md. A long corridor runs north from a damaged door and bends to the west. An
arm leaves it to the east and bends to the south. The original joins copies of its earlier pieces here, so this file does too.
The long corridor is built in the space of bend.py, the arm is the whole curved corridor of bend.py, and the two round
corners between them come from the junction. Lengths are metres.
"""
import numpy as np

import bend
import bridge
import corridor
import crossing
import junction
import paint
import straight
from corridor import LOWER, SLOPE, STRIP, UPPER, down, wall
from fittings import soft
from quarters import DARK

ROOM = 'm01ab_09a'
LEVEL = .51                        # The brightness of the whole room.
WHITE = bend.WHITE
FLOOR = 1.27                        # The height of this room over the space of bend.py.
A, B = bend.A, bend.B
FIRST, SECOND = np.array([-5.075, 11.98]), np.array([9.59, -12.08])       # The two bends turn round these places.
MIDDLE = np.array([-.10, -7.105])   # Where the middle lines of the long corridor and of the arm meet.
SOUTH, WEST = -21.48, -14.47        # The walls at both ends of the long corridor.
START, END = SOUTH - FIRST[1] + A, B + FIRST[0] - WEST
FINS = (-7.36, -6.86)               # The dark strip in the west wall, opposite the arm.


def along(*spans):
    """Places on the Y of the room, as places on the way through the long corridor."""
    return [(a - FIRST[1] + A, b - FIRST[1] + A, *rest) for a, b, *rest in spans]


# The straight parts of the long corridor. Each has its ends, its stretches of wall, its ribs and its sides. Side 1 is the west wall, and later the south wall.
RUNS = [(along((SOUTH, SECOND[1]))[0], along((SOUTH, -19.34, 2), (-18.92, -14.62, 4), (-14.20, SECOND[1], 2)), along((-19.34, -18.92), (-14.62, -14.20)), (-1, 1)),
        (along((SECOND[1], -2.13))[0], along((SECOND[1], -9.90, 2), (-9.48, FINS[0], 2), (FINS[1], -4.72, 2), (-4.30, -2.13, 2)), along((-9.90, -9.48), (-4.72, -4.30)), (1,)),
        (along((-2.13, FIRST[1]))[0], along((-2.13, 0, 2), (.42, 4.72, 4), (5.14, 9.44, 4), (9.86, FIRST[1], 2)), along((0, .42), (4.72, 5.14), (9.44, 9.86)), (-1, 1)),
        ((B, END), [(B, B + 2.145, 2), (B + 2.565, B + 6.845, 4), (B + 7.265, END, 2)], [(B + 2.145, B + 2.565), (B + 6.845, B + 7.265)], (-1, 1))]
WELLS = along((-20.41, -17.87), (-15.69, -13.15), (-10.975, -8.275), (-5.935, -3.235), (-1.07, 1.49), (3.65, 6.21), (8.37, 10.91)) + [(B + 1.065, B + 3.615), (B + 5.785, B + 8.335)]
EAST_WELL = (1.17, 3.87)            # The first opening over the arm, counted from the middle of the long corridor.
TURN = bend.Way(A, [], [], [], B)   # Only the bend itself.
CORNICE = 'rs_cornice'               # The enamel of the walls without its gloss.
ARM = bend.Way(0, bend.STRETCHES, bend.RIBS, bend.WELLS, thick=True)
# The places of the hangers under the thick pipes, by the side of the corridor. The last two lie behind the bend.
HANGERS = {1: along((-20.305, -15.805), (-11.09, -5.675), (-.955, 3.765), (8.255, 8.255)) + [(B + FIRST[0] + 10.75, B + FIRST[0] + 6.035)],
           -1: along((-17.755, -13.255), (1.595, 6.315), (10.805, 10.805)) + [(B + FIRST[0] + 13.30, B + FIRST[0] + 8.585)]}
ARM_HANGERS = {1: (A - 20.305 - SECOND[1], A - 15.805 - SECOND[1], B + SECOND[0] - 8.595), -1: (A - 17.755 - SECOND[1], A - 13.255 - SECOND[1], B + SECOND[0] - 6.045)}
SWAP = bend.SWAP | {'h2_passdeck': 'rs_stardeck', 'rs_maroon': bridge.DARKRED, 'rs_dim': 'rs_yellow', 'rs_pipe': 'rs_starpipe', 'rs_palepipe': 'rs_starpipe2'}


def dead(kind, side, x):
    """The lamps that are out, before the first bend."""
    y = x - A + FIRST[1]
    if y > FIRST[1]:
        return False
    if kind == 'ceiling':
        return side < 0 and y > -2.13
    return kind == 'line' and y > (5.0 if side > 0 else .3)


def shifted(part, by):
    key = 'positions' if 'positions' in part else 'points'
    return part | {key: np.asarray(part[key], float) + [*by, FLOOR]}


first = lambda part: shifted(part, FIRST - bend.CENTRE)                   # From the space of bend.py to the first bend and to the second one.
second = lambda part: shifted(part, SECOND - bend.CENTRE)
middle = lambda part: shifted(part, MIDDLE - junction.MIDDLE)             # From the space of the junction.


def pipes():
    """The pipes over the openings and beside the lines of light."""
    rng, out, over_arm = np.random.default_rng(89), [], corridor.thick_wells(*EAST_WELL)
    for a, b in WELLS:
        out += corridor.thick_wells(a, b)
    for side, ends in ((1, (START, A)), (1, RUNS[3][0]), (-1, RUNS[0][0]), (-1, RUNS[2][0]), (-1, RUNS[3][0])):
        out.append(corridor.thick_pipe([(side * corridor.THICK[0], -x, corridor.THICK[1]) for x in ends]))
        out += corridor.slim_pipes(rng, *ends, side)
        for y, radius in corridor.BESIDE_THICK:
            out += corridor.pipe(rng, *ends, side * y, 2.35 - radius, radius, DARK, DARK)
    return bend.pale_pipes(out), over_arm


def fins():
    """The dark upright strip in the west wall. The line of lamps and the red strip run over it."""
    (a, b), = along(FINS)
    return corridor.sheet(1, a, b) + corridor.strip(wall(STRIP, 1), a, b) + [corridor.fins(wall(line, 1), a, b, 5) for line in (UPPER, SLOPE, LOWER)]


def groups():
    """All curved shapes, each group with the way that brings its meshes to their place."""
    long, over_arm = pipes()
    walls = [shape for ends, stretches, ribs, sides in RUNS for shape in bend.straight_walls(stretches, ribs, [ends], sides=sides)]
    out = [(walls + fins() + long, lambda mesh: first(bend.bent(corridor.turned(mesh)))), (over_arm, lambda mesh: middle(junction.turned(corridor.turned(mesh), 0)))]
    for shapes, way in bend.outer_wall() + [(bend.pale_pipes(crossing.corner_wall(bend.Round(1), True) + crossing.corner_trim(bend.Round(-1), np.linspace(.08, .92, 6), True)), lambda mesh: mesh)]:
        out.append((shapes, lambda mesh, way=way: first(way(mesh))))
    out += [(shapes, lambda mesh, way=way: second(way(mesh))) for shapes, way in bend.groups(ARM)]
    for n in range(2):
        corner = crossing.Corner(crossing.TURNS[0])
        out.append((bend.pale_pipes(crossing.corner_wall(corner, True) + crossing.fill(corner)), lambda mesh, n=n: middle(junction.in_corner(n)(mesh))))
    return out


def ceiling():
    """The flat parts of the ceiling, in the space of bend.py, and those over the beginning of the arm."""
    long = corridor.red_plates((START, END), WELLS) + straight.ceiling_end(START, 1) + straight.ceiling_end(END, -1)
    for a, b in WELLS:
        long += corridor.well(a, b, True)
    for side, ends, runs in ((1, (START, A), RUNS[:3]), (-1, RUNS[0][0], RUNS[:1]), (-1, RUNS[2][0], RUNS[2:3]), (1, RUNS[3][0], RUNS[3:]), (-1, RUNS[3][0], RUNS[3:])):
        long += corridor.channel(side, *ends, [span for _, stretches, ribs, _ in runs for span in straight.panels(stretches) + ribs] + (along(FINS) if len(runs) == 3 else []), shade=False, thick=True)
    joint = [down('rs_iron', *run, *sorted((side * 1.09, side * 1.138)), 2.084, 2.12) for run in along((SECOND[1], -2.13)) for side in (-1, 1)]     # Over the joints beside the openings.
    arm = [down('rs_iron', 1.0, 4.95, *sorted((side * 1.09, side * 1.138)), 2.084, 2.12) for side in (-1, 1)] + [down('rs_redplate', 1.139, 1.19, -1.14, 1.14, 1.700, 1.728, .004)]
    return long + joint, arm + corridor.well(*EAST_WELL, True)


# The share of its brightness that each surface keeps, measured on the original. The first row holds the heights over the deck,
# and each other row begins with a place on the Y of the room. Side 1 is the west wall.
LOWER_WALLS = {
    1: [(None, .20, .47, .72, .97, 1.25, 1.47), (-6.8, 1, .97, .85, .60, .60, .65), (-3.8, .98, .95, .71, .32, .40, .50), (-.8, .85, .69, .59, .37, .33, .40), (.8, .81, .71, .56, .20, .30, .35),
        (2.3, .61, .36, .19, .14, .12, .20), (3.8, .62, .55, .44, .28, .23, .25), (5.2, .46, .45, .40, .20, .08, .10), (6.8, .26, .11, .06, .06, .06, .08), (8.2, .34, .19, .07, .07, .07, .09),
        (9.8, .46, .48, .55, .10, .08, .10), (11.2, .34, .26, .11, .11, .14, .16), (12.0, .25, .15, .08, .10, .14, .18)],
    -1: [(None, .20, .47, .72, .97, 1.25, 1.47), (-2.13, .55, .30, .25, .60, .60, .65), (-1.2, .70, .90, .85, .50, .28, .30), (.8, .95, .95, .80, .19, .07, .09), (2.3, .65, .44, .08, .15, .06, .08),
         (3.8, .95, .95, .85, .30, .07, .09), (5.2, 1, 1, .95, .35, .06, .08), (6.8, .95, .55, .07, .12, .07, .09), (8.2, .90, .75, .65, .35, .08, .10), (9.8, .90, 1, .95, .28, .06, .08),
         (11.2, .38, .40, .15, .22, .22, .25), (12.0, .30, .25, .15, .30, .20, .25)]}
USUAL = [(.20, 1), (.47, .97), (.72, .85), (.97, .60), (1.25, .60), (1.47, .65)]        # The same where all lamps burn.
CORNERS = [(.20, .80), (.47, .55), (.72, .38), (.97, .28), (1.25, .30), (1.47, .35)]         # The same on the round corners.
# The deck by the distance from the middle, and how strong that shadow is along the way.
DECK = [(-2.15, .85), (-1.85, .60), (-1.5, .20), (-.75, .17), (-.45, .60), (-.1, .95), (.3, 1)], [(-3.4, 0), (-1.8, 1), (10.4, 1), (12.6, .3), (13.8, 0)]
# The ceiling along the way.
OVERHEAD = [(-2.6, 1), (-1.6, .45), (-.4, .22), (11.0, .22), (12.6, .40), (14.2, .85), (14.8, 1)]


def on_table(table, y, z):
    """The value of a table of LOWER_WALLS at some places and heights."""
    heights, at, rows = table[0][1:], np.array([row[0] for row in table[1:]]), np.array([row[1:] for row in table[1:]])
    z = np.clip(z, heights[0], heights[-1])
    k = np.clip(np.searchsorted(heights, z) - 1, 0, len(heights) - 2)
    t = (z - np.take(heights, k)) / (np.take(heights, k + 1) - np.take(heights, k))
    n = np.clip(np.searchsorted(at, y) - 1, 0, len(at) - 2)
    u = np.clip((y - at[n]) / (at[n + 1] - at[n]), 0, 1)
    u = u * u * (3 - 2 * u)
    value = lambda n: rows[n, k] * (1 - t) + rows[n, k + 1] * t
    return value(n) * (1 - u) + value(n + 1) * u


def shades():
    """The soft shadows that the original paints into its light, in the space of bend.py."""
    out, line = [], [(d, z) for d, z in LOWER + STRIP[1:]]
    height = lambda z: z + FLOOR
    usual = lambda x, d, z: np.interp(height(z), *zip(*USUAL))
    for ends, stretches, _, sides in RUNS:
        for side in sides:
            straight_on = lambda d, x, z, side=side: np.stack([x, side * d, z], -1)
            table = LOWER_WALLS[side]
            dark = lambda x, d, z: on_table(table, x - A + FIRST[1], height(z))
            for a, b, _ in stretches:
                keep = dark if a < A and a - A + FIRST[1] > table[1][0] - .1 else usual
                out.append(bend.bent(soft(line, np.linspace(a + .01, b - .01, max(3, round((b - a) / .3) + 1)), straight_on, keep)))
    out += [bend.bent(edge_shade(np.linspace(a, b, max(3, round((b - a) / 1.2) + 1)), lambda d, x, z, side=side: np.stack([x, side * d, z], -1))) for (a, b), _, _, sides in RUNS for side in sides]
    flat = lambda d, x, z: np.stack([x, d, z], -1)
    y = lambda x: x - A + FIRST[1]
    (a, b), = along((-3.4, 13.8))
    across = [(d, -FLOOR) for d in np.linspace(-2.12, 2.12, 40)]
    out.append(bend.bent(soft(across, np.linspace(a, b, 70), flat, lambda x, d, z: 1 - (1 - np.interp(d, *zip(*DECK[0]))) * np.interp(y(x), *zip(*DECK[1])), above=.0005)))
    (a, b), = along((-2.6, 14.8))
    overhead = lambda x, d, z: np.interp(y(x), *zip(*OVERHEAD))
    out.append(bend.bent(soft([(1.13, 1.655), (-1.13, 1.655)], np.linspace(a, b, 60), flat, overhead, above=.002)))
    side = lambda x, d, z: 1 - (1 - np.interp(y(x), *zip(*OVERHEAD))) * np.interp(d, (-2.60, -2.3, -1.5), (.90, .85, .5))
    out.append(bend.bent(soft([(-1.45, 1.69), (-2.60, 1.69)], np.linspace(a, along((12.0, 0))[0][0], 50), flat, side, above=.002)))      # The dark channel on the side of the dead lamps.
    cornice = lambda d, x, z: np.stack([x, -d, z], -1)
    out.append(bend.bent(soft([(2.61, 1.70), (2.61, 2.38)], np.linspace(a, along((12.0, 0))[0][0], 50), cornice, overhead, above=.012)))
    return out


def edge_shade(along, place):
    """The red edge over the grates lies in the shadow of the wall."""
    return soft(crossing.EDGE, along, place, lambda x, d, z: np.full(np.shape(z), .42), above=.008)


def outer_shades(n):
    """The usual shadow on the lower walls of one bend. `n` is 0 for the first one and 1 for the second. The first bend begins in the dark."""
    line, metre = LOWER + STRIP[1:], (bend.BACK + bend.REACH['lower']) * np.pi / 180
    usual = lambda z: np.interp(z + FLOOR, *zip(*USUAL))
    grow = (lambda x: np.interp(x / metre, (0, 22), (0, 1))) if n == 0 else lambda x: 1
    keep = lambda x, d, z: usual(z) * (1 - (1 - grow(x)) * .65)
    out = [bend.bent(edge_shade(np.linspace(A, B, 49), lambda d, x, z: np.stack([x, -d, z], -1)))]
    out.append(bend.outward(bend.REACH['lower'])(soft(line, np.linspace(0, 90, 61) * metre, lambda d, x, z: np.stack([x, -d, z], -1), keep)))
    if n:                      # The straight parts beside the second bend.
        for a, b, _ in bend.STRETCHES:
            for side in (-1, 1):
                out.append(bend.bent(soft(line, np.linspace(a + .01, b - .01, max(3, round((b - a) / 1.2) + 1)), lambda d, x, z, side=side: np.stack([x, side * d, z], -1), lambda x, d, z: usual(z))))
        out += [bend.bent(edge_shade(np.linspace(a, b, 5), lambda d, x, z, side=side: np.stack([x, side * d, z], -1))) for a, b in bend.HERE.straight for side in (-1, 1)]
    return out


def corner_shades(corner):
    """The shadows on the lower wall and on the red edge of a round corner. The wall is darkest under the line of lamps."""
    keep = lambda x, d, z: np.interp(z + FLOOR, *zip(*CORNERS))
    at = np.linspace(.004, .996, 33), lambda d, turn, z: corner.point(d, turn, z)
    return [soft(LOWER + STRIP[1:], *at, keep), edge_shade(*at)]


def housings(original):
    """The pale housings of the tall lamps on the long corridor, and how the lamp of each rib stands."""
    x, y = MIDDLE[0], FIRST[1] + bend.BACK
    before = lambda p: np.c_[p[:, 1] - FIRST[1] + A, x - p[:, 0], p[:, 2] - FLOOR], lambda p: np.c_[x - p[:, 1], p[:, 0] + FIRST[1] - A, p[:, 2] + FLOOR]
    after = lambda p: np.c_[B + FIRST[0] - p[:, 0], y - p[:, 1], p[:, 2] - FLOOR], lambda p: np.c_[B + FIRST[0] - p[:, 0], y - p[:, 1], p[:, 2] + FLOOR]
    out, stand = [], {}
    for runs, place in ((RUNS[:3], before), (RUNS[3:], after)):
        boxes, lamps = corridor.housings(original, [(side, a, b) for _, _, ribs, sides in runs for side in sides for a, b in ribs], place)
        out += boxes
        stand |= lamps
    return out, stand


def lamps_in_place(stand):
    """The lamps of the long corridor, in the space of bend.py."""
    straights = [part for ends, stretches, ribs, sides in RUNS for part in straight.lamps(ends, stretches, ribs, stand, dead, sides)]
    kits, ((a, b),) = crossing.lamp_kits(), along(FINS)
    straights += [part for kit, wide in (('line', 1.0725), ('back', 4.29)) for part in crossing.lamp_at(kits[kit], 1, (a + b) / 2, (b - a) / wide)]
    return [bend.bent(part) for part in straights] + bend.lamps_in_place({}, TURN)


def doors():
    """The walls round all three doors. The hall behind the arm brings the other half of its doorway."""
    about = lambda part, at: part | dict(positions=part['positions'] * [-1, -1, 1] + [*at, FLOOR], normals=part['normals'] * [-1, -1, 1])
    west = lambda part: part | {key: np.c_[-part[key][:, 1], part[key][:, 0], part[key][:, 2]] for key in ('positions', 'normals')}
    out = [about(part, (MIDDLE[0], SOUTH)) for part in straight.door_end()]
    return out + [shifted(west(part), (WEST, FIRST[1] + bend.BACK)) for part in straight.door_end()]


def arm_door():
    """The wall round the door at the end of the arm, in the space of bend.py."""
    return [part | dict(positions=part['positions'] * [-1, -1, 1] + [bend.CENTRE[0] + bend.BACK, bend.SOUTH, 0], normals=part['normals'] * [-1, -1, 1]) for part in straight.door_end(both=False)]


def hangers():
    """The brackets under the thick pipes of the long corridor and of the arm, and one in each round corner between them."""
    at = lambda side, x0: lambda d, x, z: bend.path(np.array([x0 + x, side * d, z], float))[0]
    long = [first(corridor.hanger(at(side, x))) for side, pairs in HANGERS.items() for x in sorted({x for pair in pairs for x in pair})]
    arm = [second(corridor.hanger(at(side, x))) for side, places in ARM_HANGERS.items() for x in places]
    corner, out = crossing.Corner(crossing.TURNS[0]), long + arm
    for n, turn in enumerate((.76, .76)):
        way = corner.point(corridor.THICK[0], turn + .01, 0) - corner.point(corridor.THICK[0], turn - .01, 0)
        part = corridor.hanger(lambda d, x, z: corner.point(d, turn, z) + way / np.linalg.norm(way) * x)
        out.append(middle(junction.in_corner(n)(part)))
    return out


def flat(original):
    """All flat parts, in the room. `original` holds the meshes of the original room."""
    boxes, stand = housings(original)
    long, arm = ceiling()
    long += [part for ends, _, _, sides in RUNS for part in straight.grates(ends, sides)] + bend.grates(TURN)
    long += [part for _, stretches, _, sides in RUNS for part in straight.shades(stretches, sides)]
    cornice = [bend.outward(bend.REACH['cornice'])(part) for x0, x1, _ in bend.spans('cornice') for part in corridor.cornice(-1, x0, x1, shade=False)]
    here = [bend.bent(part) for part in long] + cornice + lamps_in_place(stand) + bend.shades(TURN, lambda side, x: False) + shades() + outer_shades(0) + corner_shades(bend.Round(1))
    ring = crossing.round_line(crossing.Corner(crossing.TURNS[0]))
    corners = junction.corner_grates((1, 2)) + [junction.in_corner(n)(part) for n in range(2) for part in ring + corner_shades(crossing.Corner(crossing.TURNS[0]))] + [junction.turned(part, 0) for part in arm]
    there = [mesh | dict(points=np.asarray(mesh['points'], float) - [*(SECOND - bend.CENTRE), FLOOR]) if len(mesh['points']) else mesh for mesh in original]
    parts = boxes + [first(part) for part in here] + [middle(part) for part in corners] + [second(part) for part in bend.flat(there, ARM, arm_door) + outer_shades(1) + corner_shades(bend.Round(1))] + doors() + hangers()
    for part in parts:                              # The pale parts of the ceiling are dull, or brown reflections of the red plates show on them.
        if part['texture'] == corridor.PLAIN and np.min(part['positions'], 0)[2] > 1.6 + FLOOR:
            part['texture'] = CORNICE
    return parts


def strength(lamp):
    """The lines of light overhead are weaker here than in the first bend, and the lamps in the walls are not. The round lines over the junction are the strongest."""
    if lamp['aim'][2] < -.99:
        return .60 if abs(lamp['way'][:2]).max() < .999 else .36
    return .50


def lights(offset):
    """One light for every lamp."""
    out = []

    def lamp(x, d, z, colour, radius, aim, way=(1, 0, 0), half=0.0, air=0):
        """A lamp in the straight frame of the long corridor."""
        at, w = bend.path(np.array([x, d, z], float))
        turn = lambda v: bend.aimed(np.array(v, float), w)
        out.append(dict(at=at + [*(FIRST - bend.CENTRE), FLOOR] + offset, colour=colour, radius=radius, aim=turn(aim), cone=.6 if .98 < aim[2] < .995 else 0, way=turn(way), half=half, air=air))

    for ends, stretches, ribs, sides in RUNS:
        straight.lights(lamp, ends, stretches, ribs, dead, sides)
    for a, b, side, weight in [(START, along((-2.6, 0))[0][0], 1, .5), (START, along((SECOND[1], 0))[0][0], -1, .5), (*along((-2.6, 12.4))[0], 1, .5), (*along((-1.7, 12.4))[0], -1, 1.0), (B, END, 1, .5), (B, END, -1, .5)]:
        count = max(1, round((b - a) / 2.36))
        for x in a + (np.arange(count) + .5) * (b - a) / count:
            lamp(x, side * 3.0, .15, WHITE * weight, 2.3, (0, side * .15, .99), half=(b - a) / count / 2)           # The slopes over the walls are bright, also where the lamps are out.
    for a, b in WELLS:                             # The deck throws light up to the thick pipes in the openings.
        if not -2.6 < (a + b) / 2 - A + FIRST[1] < 12.4:
            lamp((a + b) / 2, 0, .5, WHITE * .9, 2.4, (0, 0, 1), half=.8)
    for ends, _, _, sides in RUNS:                 # The beams beside the thick pipes are as bright as the walls below them.
        count = max(1, round((ends[1] - ends[0]) / 2.4))
        for x in ends[0] + (np.arange(count) + .5) * (ends[1] - ends[0]) / count:
            for side in sides:
                if not dead('ceiling', side, x):
                    lamp(x, side * 1.9, 1.35, WHITE * .50, 1.7, (0, side * .66, .75), half=1.0)
    faint = lambda x, d, z, colour, *rest: lamp(x, d, z, colour * .6, *rest)       # The walls round the doors are darker here than in the first corridors.
    straight.door_lights(faint, START, 1)
    straight.door_lights(faint, END, -1)
    whole = lambda x, side: 1
    turn = bend.Way(A, [], [], [], B)
    turn.start = -99                                                   # The lamps round its door get no strength there.
    for lamps, place in ((bend.lights(np.zeros(3), turn, whole, 0), FIRST), (bend.lights(np.zeros(3), fading=whole), SECOND)):
        out += [one | dict(at=one['at'] + [*(place - bend.CENTRE), FLOOR] + offset, colour=one['colour'] * (1.3 if place is SECOND else 1)) for one in lamps if np.any(one['colour'])]
    for a, b in ARM.wells:
        at, w = bend.path(np.array([(a + b) / 2, 0, .5]))
        out.append(dict(at=at + [*(SECOND - bend.CENTRE), FLOOR] + offset, colour=WHITE * .9, radius=2.4, aim=np.array([0, 0, 1.0]), cone=0, way=bend.aimed(np.array([1.0, 0, 0]), w), half=.8, air=0))
    at = lambda x, y, z: np.array([*(MIDDLE + [x, y]), z + FLOOR]) + offset
    for x, y in ((0, 2.6), (0, -2.6), (2.6, 0)):                       # The deck throws light up into the openings of the ceiling.
        out.append(dict(at=at(x, y, -.9), colour=WHITE * .60, radius=3.6, aim=np.array([0, 0, 1.0]), cone=0, way=np.array([0, 1.0, 0]), half=.8, air=0))
    for sy in (1, -1):                                                 # The round lines of light.
        for w in np.radians((15, 45, 75)):
            r = bend.BACK - 1.26
            out.append(dict(at=at(bend.BACK - r * np.cos(w), sy * (bend.BACK - r * np.sin(w)), 1.90), colour=WHITE * .9, radius=4.4, aim=np.array([0, 0, -1.0]), cone=0,
                            way=np.array([-np.sin(w), sy * np.cos(w), 0]), half=.9, air=.3))
    return [one | dict(colour=one['colour'] * strength(one)) for one in out]


# Where the original's own lamps go dark.
DARKENED = [(corridor.SHIP_LAMPS, (*at, FLOOR + .3), 5.9) for at in [(MIDDLE[0], y) for y in np.arange(-20, 16, 4.0)] + [(x, FIRST[1] + bend.BACK) for x in (-13, -9, -5, -2)]
            + [(x, MIDDLE[1]) for x in (4, 8, 12)] + [(SECOND[0] + bend.BACK, y) for y in (-20, -16, -12, -9)]]


def paints(folder):
    """The deck and the pipes are a little paler and less blue here than in the other corridors."""
    corridor.tinted(folder, 'h2_passdeck', 'rs_stardeck', (1.12, 1.08, 1.04))
    corridor.tinted(folder, 'rs_shaded', 'rs_starpipe', (1.15, 1.12, 1.05))
    corridor.tinted(folder, 'rs_shaded', 'rs_starpipe2', (1.50, 1.45, 1.36))
    for name, colour, rough in (('rs_thickpipe', (.95, .96, .96), .70), (CORNICE, (.97, 1.005, 1.0), .97)):
        corridor.tinted(folder, corridor.PLAIN, name, colour)
        gloss = paint.read(folder / f'{name}_rm.tga').copy()
        gloss[..., 0] = rough
        paint.tga(folder / f'{name}_rm.tga', gloss)
