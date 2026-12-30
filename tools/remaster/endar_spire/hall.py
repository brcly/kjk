"""The hall of the Endar Spire (`m01aa_06a` in `end_m01aa`), behind the round door north of the slope.

The brief is docs/remaster/endar-spire-hall.md. The main corridor runs from south to north, and an arm leaves it to the west.
Both have the section of the first corridor. The two corners come from junction.py, and the alcove with the damaged door comes
from crossing.py. Only the closed west end is new. In both ways `side` is 1 for the wall on the left of a person who looks
north or east. Lengths are metres.
"""
import numpy as np

import bend
import carried
import corridor
import crossing
import junction
import paint
import straight
import trims
from corridor import MAROON, down, plate, wall
from quarters import DARK, HULL, RED, SHADE
from relief import Grid, tube

ROOM = 'm01aa_06a'
LEVEL = .541                         # The brightness of the whole room.
WHITE = bend.WHITE
LIFT = 1.27                         # The deck of this room is its zero.
CENTRE, AXIS = 6.775, .085          # The middle of the main corridor and of the arm.
BACK = crossing.BACK
SOUTH, NORTH, WEST = -14.290, 14.460, -9.470
TURNS = (AXIS - BACK, AXIS + BACK)  # Where the round corners leave the main corridor.
MOUTH = CENTRE - BACK               # Where they reach the arm.
ENTRY = (-6.880, -.760)             # The alcove in the south wall of the arm.
FINS = (-.180, .350)                # The dark strip in the east wall.
UMBER, SHUT = 11, 12                # The paints of the west end, the next numbers after those of bend.py.
PLACES = {'main': (crossing.to_main, np.array([CENTRE, 0, LIFT])), 'arm': (lambda p: p, np.array([0, AXIS, LIFT]))}

STRETCHES = {
    ('main', -1): [(SOUTH, -12.16, 2), (-11.74, -7.44, 4), (-7.02, -2.73, 4), (-2.30, -.18, 2), (.35, 2.47, 2), (2.90, 7.19, 4), (7.61, 11.91, 4), (12.33, NORTH, 2)],
    ('main', 1): [(SOUTH, -12.16, 2), (-11.74, -7.44, 4), (-7.02, TURNS[0], 2), (TURNS[1], 7.19, 2), (7.61, 11.91, 4), (12.33, NORTH, 2)],
    ('arm', 1): [(WEST, -7.30, 2), (-6.88, -.76, 6), (-.33, MOUTH, 2)],
    ('arm', -1): [(WEST, -7.30, 2), (-.33, MOUTH, 2)],
}
RIBS = {
    ('main', -1): [(-12.16, -11.74), (-7.44, -7.02), (-2.73, -2.30), (2.47, 2.90), (7.19, 7.61), (11.91, 12.33)],
    ('main', 1): [(-12.16, -11.74), (-7.44, -7.02), (7.19, 7.61), (11.91, 12.33)],
    ('arm', 1): [(-7.30, -6.88), (-.76, -.33)],
    ('arm', -1): [(-7.30, -6.88), (-.76, -.33)],
}
# The parts of each wall without a break.
RUNS = {('main', -1): [(SOUTH, NORTH)], ('main', 1): [(SOUTH, TURNS[0]), (TURNS[1], NORTH)], ('arm', 1): [(WEST, MOUTH)], ('arm', -1): [(WEST, MOUTH)]}
EDGES = RUNS | {('arm', -1): [(WEST, ENTRY[0] + .05), (ENTRY[1] - .05, MOUTH)]}
WELLS = {'main': [(m - 1.275, m + 1.275) for m in (-11.95, -7.23, -2.51, 2.68, 7.40, 12.12)], 'arm': [(-8.365, -5.815), (-1.815, .735), (2.895, CENTRE - 1.17)]}
CORNERS = (2, 3)                    # The north-west and the south-west corner, as the quarters by which junction.py turns its corner.
SWAP = crossing.SWAP | {'h2_frame': 'h2_redwall'}


def key_of(part):
    return 'positions' if 'positions' in part else 'points'


def placed(way, part):
    """A part from the frame of corridor.py in its place in the room."""
    turn, shift = PLACES[way]
    if 'points' in part:
        part = corridor.turned(part)
    return part | {key_of(part): turn(np.asarray(part[key_of(part)], float)) + shift, 'normals': turn(np.asarray(part['normals'], float))}


def shifted(part):
    """A part from its place in the junction to its place here."""
    return part | {key_of(part): part[key_of(part)] + [CENTRE - junction.MIDDLE[0], AXIS - junction.MIDDLE[1], LIFT]}


def in_corner(quarters):
    move = junction.in_corner(quarters)
    return lambda part: shifted(move(part))


def in_alcove(part):
    """A part of the crossing's entry in the alcove here. The door stands 19 cm less deep than there."""
    p, n = np.array(part[key_of(part)], float), np.asarray(part['normals'], float)
    d = np.interp(crossing.CENTRE - p[:, 0], [-9, 5.10, 5.43, 5.60, 6.2], [-9, 5.10, 5.345, 5.46, 5.70])
    return part | {key_of(part): np.stack([sum(ENTRY) / 2 + sum(crossing.ENTRY) / 2 - p[:, 1], AXIS - d, p[:, 2] + LIFT], -1), 'normals': np.stack([-n[:, 1], n[:, 0], n[:, 2]], -1)}


def alcove_wall():
    """The wall and the lamps round the damaged door."""
    out = []
    for part in carried.corridor('crossing'):
        points, faces = part['positions'], part['indices']
        number = carried.pieces(points, faces)
        for n in np.unique(number):
            used, own = np.unique(faces[number == n], return_inverse=True)
            low, high = points[used].min(0), points[used].max(0)
            if high[0] < -2.6 and low[0] > -5.7 and low[1] > -15.8 and high[1] < -9.2:       # Without the back of the doorway, which the door hides.
                out.append(in_alcove(part | dict(positions=points[used], normals=part['normals'][used], uv=part['uv'][used], indices=own.reshape(-1, 3), new=True)))
    return out


def fin_strip():
    """The dark upright strip in the east wall. The line of lamps and the red strip run over it."""
    out = corridor.sheet(-1, *FINS) + corridor.strip(wall(corridor.STRIP, -1), *FINS)
    return out + [corridor.fins(wall(line, -1), *FINS, 5) for line in (corridor.UPPER, corridor.SLOPE, corridor.LOWER)]


# The closed west end. Every place is (distance inward from the outline of the opening, height over the wall, paint of the band that follows).
FRAME = [(-.045, -.06, RED), (-.045, .076, RED), (-.040, .081, RED), (-.012, .081, RED), (-.007, .076, UMBER), (-.005, .056, UMBER), (.034, .056, RED), (.036, .084, RED), (.041, .089, RED), (.062, .089, RED),
         (.067, .084, UMBER), (.069, .062, UMBER), (.100, .062, RED), (.102, .092, RED), (.107, .097, RED), (.126, .097, RED), (.131, .092, UMBER), (.133, .068, UMBER), (.164, .068, RED), (.166, .098, RED),
         (.171, .103, RED), (.190, .103, RED), (.195, .098, UMBER), (.198, .084, UMBER), (.404, .084, UMBER), (.406, .096, HULL), (.412, .102, HULL), (.466, .102, HULL), (.472, .096, HULL),
         (.474, 0, DARK), (.800, 0, DARK), (.802, .096, HULL), (.808, .102, HULL), (.854, .102, HULL), (.860, .096, HULL), (.862, .078, UMBER), (.952, .078, UMBER), (.955, .066, HULL),
         (.99, .060, HULL), (1.12, .040, HULL), (1.25, .028, HULL), (1.36, .022, HULL)]
# The bent shutter in front of it, as heights over the deck with half the width and the height over the wall.
SHUTTER = np.array([(1.215, 1.035, .130), (1.53, 1.035, .200), (1.84, 1.10, .250), (2.11, 1.25, .262), (2.51, 1.615, .262), (2.735, 1.70, .240)])



def on_west_wall(y, z, high):
    return np.stack(np.broadcast_arrays(WEST + high, AXIS + y, z), -1)


def west_frame():
    """The red steps, the bands and the pale field, all round one outline."""
    rows = np.stack([crossing.opening(o) for o, _, _ in FRAME])
    high = np.array([h for _, h, _ in FRAME])
    way = np.r_[0, np.cumsum(np.hypot(np.diff([o for o, _, _ in FRAME]), np.diff(high)))]
    flat = np.stack([crossing.opening(1.36 - way[-1] + w) for w in way])                    # Steep sides are unrolled outward, so that every place has its own spot on the light texture.
    kinds = np.repeat([[k] for *_, k in FRAME[:-1]], rows.shape[1] - 1, 1)
    return Grid(on_west_wall(rows[..., 0], rows[..., 1] + 1.36, high[:, None]), flat, kinds, np.array([1.0, 0, 0]))


def ring_line(inset, soft=4):
    """The outline without kinks, for a conduit. `inset` has one number or one for each point."""
    rows = crossing.opening(0, 65, 49)[:-1]
    inner = crossing.opening(.8, 65, 49)[:-1]
    p = rows + (inner - rows) * (np.broadcast_to(inset, len(rows)) / .8)[:, None]
    weight = np.exp(-.5 * (np.arange(-12, 13) / soft) ** 2)
    p = sum(w * np.roll(p, k, 0) for k, w in zip(range(-12, 13), weight / weight.sum()))
    return np.concatenate([p, p[:1]])


def laid(line, high, radius, kind, detail=10):
    """A pipe along a line on the west wall."""
    grid = tube(np.c_[line, np.broadcast_to(high, len(line))], radius, kind, detail)       # The tool cannot follow a line that goes straight up, so the wall is its floor.
    grid.points = on_west_wall(grid.points[..., 0], grid.points[..., 1] + 1.36, grid.points[..., 2])
    grid.normals = grid.normals[..., [2, 0, 1]]
    return grid


def conduits():
    """The dense conduits between the two pale strips, with their sleeves, cross pipes and clamps."""
    rng, out = np.random.default_rng(71), []
    count = len(ring_line(0)) - 1
    turn = np.arange(count) / count * 2 * np.pi
    lanes = []
    for n, lane in enumerate(np.linspace(.487, .789, 18)):
        radius = rng.choice([.0065, .008, .0095])
        wave = sum(rng.uniform(.001, .004) * np.sin(k * turn + rng.uniform(0, 6.28)) for k in (3, 8, 15, 23))
        line, high = ring_line(np.clip(lane + wave, .478 + radius, .797 - radius), 2), radius + .008 + .018 * (n % 2)
        lanes.append((line, high))
        out.append(laid(line, high, radius, SHADE if n % 6 == 4 else HULL, 8))
        for k in rng.integers(0, count - 9, 14):                              # Sleeves and couplings.
            out.append(laid(line[k:k + rng.integers(2, 9)], high, radius + rng.choice([.003, .005]), rng.choice([HULL, SHADE], p=[.93, .07]), 8))
    for k in rng.integers(0, count, 64):                                      # Short pipes that lead from one conduit to another.
        n = rng.integers(0, 13)
        ends = np.stack([lanes[n][0][k], lanes[n + rng.integers(2, 5)][0][k]])
        out.append(laid(ends, .040, .006, HULL, 6))
    outer, inner = (crossing.opening(o, 65, 49) for o in (.470, .806))
    for k in np.arange(4, count, count // 12):
        out.append(laid(np.stack([outer[k], inner[k]]), .056, .009, HULL, 8))
    return out


def cases():
    """The small pale boxes on the conduits."""
    rng, out, outer, inner = np.random.default_rng(72), [], crossing.opening(.470, 65, 49), crossing.opening(.806, 65, 49)
    for k in rng.integers(2, len(outer) - 3, 46):
        along = outer[k + 1] - outer[k - 1]
        along = along / np.linalg.norm(along)
        across = np.array([-along[1], along[0]])
        middle = outer[k] + (inner[k] - outer[k]) * rng.uniform(.14, .86)
        long, wide, high = rng.uniform(.018, .050), rng.uniform(.012, .026), rng.uniform(.046, .060)
        part = trims.block(rng.choice(['rs_worn', 'rs_worn', 'rs_seal']), (0, -long, -wide), (high, long, wide), (0, 1), .003)
        turn = np.array([[1, 0, 0], [0, *along], [0, *across]])                # From (height, along, across) to the axes of the room.
        out.append(part | dict(positions=part['positions'] @ turn + [WEST, AXIS + middle[0], middle[1] + 1.36], normals=part['normals'] @ turn))
    return out


def shutter():
    """The bent red plate. Its low plates and fine lines are in the paint (redpaint.py)."""
    z = np.r_[1.215, 1.2155, 1.222, 1.232, np.arange(1.25, 2.72, .02), 2.722, 2.732, 2.735]
    share = np.linspace(-.96, .96, 21)
    soft = lambda values: np.interp(z, fine, np.convolve(np.pad(np.interp(fine, SHUTTER[:, 0], values), 8, 'edge'), np.ones(17) / 17, 'valid'))
    fine = np.linspace(1.215, 2.735, 153)
    half, front = soft(SHUTTER[:, 1])[:, None], soft(SHUTTER[:, 2])[:, None]
    edge = np.array([0, .0005, .007, .018])                                   # Places from each side edge, which is rounded.
    y = np.concatenate([edge - half, share * np.ones_like(half), (half - edge)[:, ::-1]], 1)
    drop = np.r_[0, .012, .004, 0, 0 * share, 0, .004, .012, 0]
    lower = np.interp(z, [1.2155, 1.222, 1.232, 2.722, 2.732, 2.735], [.012, .004, 0, 0, .004, .012])
    high = front - np.maximum(drop, lower[:, None])
    high[:, [0, -1]] = high[[0, -1]] = .03                                    # Its edges go back to the wall.
    kinds = np.full((len(z) - 1, y.shape[1] - 1), SHUT)
    return Grid(on_west_wall(y, z[:, None], high), np.stack([np.broadcast_to(z[:, None], y.shape) + high, y], -1), kinds, np.array([1.0, 0, 0]))


def west_bolts():
    """Pairs of bolts on the two pale strips of the west end."""
    out = []
    for inset, step in ((.439, 9), (.831, 9)):
        for y, z in crossing.opening(inset)[4:-4:step]:
            for e in (-.022, .022):
                p = on_west_wall(y + e, z + 1.36, .102)
                out.append(trims.block('rs_iron', p - [.004, .007, .007], p + [.004, .007, .007], (0, 1), .002))
    return out


def west_end():
    """The wall round the closed west end, without the lamps of a doorway."""
    walls = [part for part in straight.door_end() if part['texture'] in ('h2_kick', 'h2_pearl', 'h2_hull', 'h2_frame') and part['positions'][:, 1].min() < .01]
    turn = lambda v: np.stack([-v[:, 1], v[:, 0], v[:, 2]], -1)
    return [part | dict(texture='rs_hatchband' if part['texture'] == 'h2_frame' else part['texture'], positions=turn(part['positions']) + [WEST, AXIS, LIFT], normals=turn(part['normals'])) for part in walls]


def groups():
    """All curved shapes, each group with the way that brings its meshes to their place."""
    rng, out = np.random.default_rng(67), []
    turn = lambda way: lambda mesh: placed(way, mesh)
    for (way, side), stretches in STRETCHES.items():
        alcove = (way, side) == ('arm', -1)
        shapes = bend.straight_walls(stretches, () if alcove else RIBS[way, side], EDGES[way, side], sides=(side,))
        if alcove:                 # Beside the alcove the dark sheets end inside its walls.
            for a, b in RIBS[way, side]:
                shapes += corridor.rib(side, a, b, (.30, .05) if a < -5 else (.05, .30))
        for a, b in RUNS[way, side]:
            for y, radius in corridor.CHANNEL:
                shapes += bend.pale_pipes(corridor.pipe(rng, a, b, side * y, 2.35 - radius, radius, DARK, DARK))
        out.append((shapes, turn(way)))
    out.append((fin_strip(), turn('main')))
    for way, wells in WELLS.items():
        out.append((bend.pale_pipes([pipe for a, b in wells for pipe in corridor.well_pipes(rng, a, b)]), turn(way)))
    corner = crossing.Corner(crossing.TURNS[0])
    out += [(bend.pale_pipes(crossing.corner_wall(corner) + crossing.fill(corner)), in_corner(n)) for n in CORNERS]
    out.append((crossing.entry_edge() + crossing.entry_rims(), lambda mesh: in_alcove(crossing.placed('main', mesh))))
    out.append((crossing.entry_sides() + crossing.entry_border(), in_alcove))
    return out + [([west_frame(), shutter()] + conduits(), lambda mesh: mesh)]


def ceiling():
    """The flat parts of the ceiling."""
    middle = {'main': AXIS, 'arm': CENTRE}
    joint = lambda way, a, b, sides: [down('rs_iron', middle[way] + a, middle[way] + b, *sorted((side * 1.09, side * 1.138)), 2.084, 2.12) for side in sides]
    main = corridor.red_plates((SOUTH, NORTH), WELLS['main']) + straight.ceiling_end(SOUTH, 1) + straight.ceiling_end(NORTH, -1) + joint('main', -4.95, 4.95, (1,))
    arm = corridor.red_plates((WEST, WELLS['arm'][2][0]), WELLS['arm'][:2]) + straight.ceiling_end(WEST, 1) + joint('arm', -4.95, -1.1, (-1, 1))
    arm.append(down('rs_redplate', CENTRE - 1.19, CENTRE - 1.13, -1.14, 1.14, 1.700, 1.728, .004))       # Between the last opening and the main corridor.
    for way, out in (('main', main), ('arm', arm)):
        for a, b in WELLS[way]:
            out += corridor.well(a, b)
        for side in (-1, 1):
            spans = straight.panels(STRETCHES[way, side]) + RIBS[way, side]
            if (way, side) == ('main', -1):
                spans.append(FINS)
            if (way, side) == ('arm', -1):
                spans += [(a, a + 1.02) for a in np.arange(ENTRY[0], ENTRY[1] - .5, 1.02)]
            for a, b in RUNS[way, side]:
                out += corridor.channel(side, a, b, [span for span in spans if a - .01 < span[0] < b - .01], edges=[(max(a, c), min(b, d)) for c, d in EDGES[way, side] if c < b and d > a])
    return [placed('main', part) for part in main] + [placed('arm', part) for part in arm]


def housings(original):
    """The pale housings of the tall lamps, and how the lamp of each rib stands."""
    out, stand = [], {}
    for way, (turn, shift) in PLACES.items():
        matrix = turn(np.eye(3))                      # The rows are the turned axes, so its transpose turns back.
        ribs = [(side, a, b) for (w, side), those in RIBS.items() if w == way for a, b in those]
        boxes, lamps = corridor.housings(original, ribs, (lambda p: (p - shift) @ matrix.T, lambda p: turn(p) + shift))
        out += boxes
        stand[way] = lamps
    return out, stand


def lamps_in_place(stand):
    out = []
    for (way, side), stretches in STRETCHES.items():
        if (way, side) == ('main', -1):
            stretches = stretches + [(*FINS, 1)]
        for n, run in enumerate(RUNS[way, side]):
            inside = lambda spans: [span for span in spans if run[0] - .01 < span[0] < run[1] - .01]
            out += [placed(way, part) for part in straight.lamps(run, inside(stretches), inside(RIBS[way, side]), stand[way], sides=(side,))]
    ring = crossing.round_line(crossing.Corner(crossing.TURNS[0]))
    return out + [in_corner(n)(part) for n in CORNERS for part in ring]


def flat(original):
    """All flat parts, in the room. `original` holds the meshes of the original room."""
    boxes, stand = housings(original)
    out = boxes + ceiling() + lamps_in_place(stand) + west_end() + west_bolts() + cases() + alcove_wall() + [in_alcove(part) for part in crossing.entry()]
    for (way, side), runs in RUNS.items():
        out += [placed(way, part) for run in runs for part in straight.grates(run, (side,))]
        out += [placed(way, part) for part in straight.shades(STRETCHES[way, side], (side,))]
    out += [shifted(part) for part in junction.corner_grates([n + 1 for n in CORNERS])] + [in_corner(n)(part) for n in CORNERS for part in crossing.corner_shade(crossing.Corner(crossing.TURNS[0]))]
    out += [part | dict(positions=part['positions'] + [CENTRE, NORTH, LIFT]) for part in straight.door_end(both=False)]
    about = lambda v: v * [-1, -1, 1]
    boards = [((CENTRE - 2.2, SOUTH - .3, -.06), (CENTRE + 2.2, NORTH + .3, -.012)), ((WEST, AXIS - 2.2, -.06), (CENTRE, AXIS + 2.2, -.012)),        # Under the hairlines between the plates of the deck.
              ((2.6, AXIS - 4.8, -.26), (CENTRE - 1.6, AXIS + 4.8, -.20)),                                                                           # Under the grates of the two corners.
              ((WEST - .30, AXIS - 5.4, -.32), (WEST - .24, AXIS + 5.4, 3.45)), ((WEST - .30, AXIS - 5.4, -.32), (WEST + .35, AXIS + 5.4, -.26)),      # A box round the seams of the west end.
              ((WEST - .30, AXIS - 5.4, 3.39), (WEST + .35, AXIS + 5.4, 3.45)), ((WEST - .30, AXIS - 5.4, -.32), (WEST + .35, AXIS - 5.34, 3.45)), ((WEST - .30, AXIS + 5.34, -.32), (WEST + .35, AXIS + 5.4, 3.45))]
    x0, x1, back = -6.80, -1.50, -5.98                  # A box behind the wall of the alcove. Its door never opens.
    boards += [((x0, back, -.06), (x1, -5.50, -.012)), ((x0, back, 2.78), (x1, -5.50, 2.83)), ((x0, back - .05, -.06), (x1, back, 2.83)),
               ((x0 - .05, back, -.06), (x0, -5.53, 2.83)), ((x1, back, -.06), (x1 + .05, -5.53, 2.83))]
    out += [trims.block('rs_iron', low, high, (2, -1 if low[2] > 2 else 1), .001) for low, high in boards]      # A block is open at its rear, so the upper ones face down.
    return out + [part | dict(positions=about(part['positions']) + [CENTRE, SOUTH, LIFT], normals=about(part['normals'])) for part in straight.door_end(both=False)]


def lights(offset):
    """One light for every lamp."""
    out = []

    def lamp_in(way):
        turn, shift = PLACES[way]

        def lamp(x, d, z, colour, radius, aim, along=(1, 0, 0), half=0.0, air=0):
            out.append(dict(at=turn(np.array([x, d, z], float)) + shift + offset, colour=colour, radius=radius, aim=turn(np.array(aim, float)), cone=0, way=turn(np.array(along, float)), half=half, air=air))
        return lamp

    main, arm = lamp_in('main'), lamp_in('arm')
    for (way, side), runs in RUNS.items():
        for run in runs:
            inside = lambda spans: [span for span in spans if run[0] - .01 < span[0] < run[1] - .01]
            straight.lights(lamp_in(way), run, inside(STRETCHES[way, side]), inside(RIBS[way, side]), sides=(side,))
    faint = lambda x, d, z, colour, *rest: main(x, d, z, colour * .4, *rest)
    straight.door_lights(faint, SOUTH, 1)
    straight.door_lights(faint, NORTH, -1)
    for lamp, middle, wells in ((main, 0, WELLS['main']), (arm, 0, WELLS['arm'])):          # The deck throws light up into the openings of the ceiling.
        for a, b in wells:
            lamp((a + b) / 2, 0, -.9, WHITE * .17, 3.6, (0, 0, 1), half=.8)
    lamp = arm
    lamp(WEST + 2.0, 0, .3, WHITE * .9, 3.4, (-1, 0, -.1), (0, 1, 0), 1.4)                   # The deck and the lamps light the closed west end.
    middle = sum(ENTRY) / 2
    lamp(middle, -4.215, -1.20, WHITE * .6, 4.2, (0, .6, .8), half=1.8, air=.2)             # The bright plates in the deck of the alcove.
    lamp(middle, -3.415, .5, WHITE * .30, 3.6, (0, -1, -.1), half=1.6)
    for sy in (1, -1):                                                                       # The round lines of light.
        for w in np.radians((15, 45, 75)):
            r = BACK - 1.26
            out.append(dict(at=np.array([CENTRE - (BACK - r * np.cos(w)), AXIS + sy * (BACK - r * np.sin(w)), 1.90 + LIFT]) + offset, colour=WHITE * .9, radius=4.4, aim=np.array([0, 0, -1.0]), cone=0,
                            way=np.array([np.sin(w), sy * np.cos(w), 0]), half=.9, air=.3))
    return out


# Where the original's own lamps go dark.
DARKENED = [(corridor.SHIP_LAMPS, (CENTRE, y, .3 + LIFT), 5.3) for y in (-12.8, -9.8, -6.8, -3.8, -.8, 2.2, 5.2, 8.2, 11.2, 13.0)] + [(corridor.SHIP_LAMPS, (x, AXIS, .3 + LIFT), 5.3) for x in (-8.0, -5.0, -2.0, 1.0)]


def paints(folder):
    """The worn red of the shutter in the west end, and the dark brown of the bands round it."""
    paint.enamel(folder, 'rs_shutter', (.53, .345, .36), 107, stains=.6)
    corridor.tinted(folder, 'rs_umber', 'rs_hatchband', (1.22, 1.28, 1.08))
