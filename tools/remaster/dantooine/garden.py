"""The round garden of the Enclave, room `m13aa_02a`.

The room is a turned shape round one middle. It has 20 segments of 18 degrees. Each of the four doorways takes two segments, and three wall bays stand between two doorways.
One quarter is built here with its doorway in the direction of x, and four turned copies make the room. Lengths are metres and heights are those of the original.
"""
import numpy as np

from shapes import block, moved, plate, prism, turned

ROOM = 'm13aa_02a'
MIDDLE = np.array([.41, .36, 0])
HALF = 3.82                 # Half the width of a doorway.
C, S, T, V, W, P, B, G = ('dan_' + name for name in ('concrete', 'redstone', 'trim', 'vent', 'wood', 'paving', 'pebbles', 'soil'))
KEEP = {'cylinder02', 'box299', 'vents01', 'plane02', 'bendytree22', 'bendytree25', 'nurock02',
        'branchie147', 'branchie146', 'branchie137', 'branchie240', 'branchie251'}      # The original meshes that stay for now.
LIT, UNLIT = 'box182', 'object08'                                                       # Their settings are taken over by new meshes with and without baked light.


def ramp(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def groove(x, at, half, edge):
    """1 inside a narrow joint."""
    return 1 - ramp(abs(x - at), half, half + edge)


def columns(marks, wide=2.0, half=HALF):
    """The angles of a quarter's grid for a radius. The two ends lie on the sides of the doorways, which are parallel to the paths."""
    inner = [19.5]
    for a in sorted({19.5, 70.5, *marks}):
        if a > inner[-1] + 1e-6:
            inner += list(np.linspace(inner[-1], a, max(1, int(np.ceil((a - inner[-1]) / wide))) + 1)[1:])

    def angles(r):
        end = np.degrees(np.arcsin(half / r))
        first = np.linspace(end, 19.5, 4)
        return np.r_[first[:-1], inner, 90 - first[:-1][::-1]]
    return angles


def joints(at, r, half=.010, edge=.012):
    """Grid lines for joints at the angles `at` on a surface with the radius `r`."""
    return [a + np.degrees(x / r) for a in at for x in (-half - edge, -half, half, half + edge)]


def rim():
    """The band round the roof opening, with a joint between its panels. The roof behind it carries the ivy."""
    # The band runs all the way round, so it is built for the whole quarter from -45 to 45 degrees.
    marks = sorted({-45, 45, *joints([-36, -18, 0, 18, 36], 13.5)})
    line = [marks[0]]
    for a in marks[1:]:
        line += list(np.linspace(line[-1], a, max(1, int(np.ceil((a - line[-1]) / 1.5))) + 1)[1:])
    profile = [(17.9, 7.02), (14.33, 6.88), (13.51, 6.30), (13.51, 4.20), (13.43, 4.20), (13.43, 4.12), (13.58, 4.12)]

    def height(a, s, r):
        joint = sum(groove(np.radians(a - k) * 13.5, 0, .010, .012) for k in (-36, -18, 0, 18, 36))
        return -.022 * joint * (r < 14.4) * (r > 13.49)
    return turned(profile, [G, 'dan_moss', C, T, T, T], line, height, step=.35)


def coffer(d, steps=3, rise=.57, first=.03, tread=.075):
    """The height of a stepped opening in the ceiling at the distance `d` from its edge."""
    up = rise / steps
    return sum(up * ramp(d, first + k * tread, first + k * tread + .012) for k in range(steps))


def steps_at(edge, way, steps=3, first=.03, tread=.075):
    return [edge + way * (first + k * tread + x) for k in range(steps) for x in (0, .004, .008, .012)]


def ceiling():
    """The ring of the ceiling over the wall. Each bay has one wide opening between two narrow ones."""
    low, high, middle = 13.58, 15.17, 14.35
    spans = [(b + x, b + y) for b in (18, 36, 54) for x, y in ((.8, 2.6), (4.2, 13.6), (15.1, 17.3))]
    inner, outer = 13.70, 14.97
    marks = [m for a, b in spans for edge, way in ((a, 1), (b, -1)) for m in np.degrees(np.array(steps_at(0, way)) / middle) + edge]
    cuts = [x - low for x in steps_at(inner, 1) + steps_at(outer, -1)]

    def height(a, s, r):
        out = 0
        for x, y in spans:
            d = np.minimum(np.minimum(np.radians(a - x), np.radians(y - a)) * middle, np.minimum(r - inner, outer - r))
            out = out - coffer(d)
        return out
    parts = turned([(low, 4.12), (high, 4.12)], [T], columns(marks), height, step=.2, cuts=cuts, bevel=0)
    # The deep parts of the openings are dark metal, and their tops are concrete.
    out = []
    for part in parts:
        z = part['positions'][part['indices']][..., 2].mean(1)
        for texture, on in ((T, z < 4.121), (V, (z >= 4.121) & (z < 4.68)), (C, z >= 4.68)):
            used, faces = np.unique(part['indices'][on], return_inverse=True)
            out.append(part | dict(texture=texture, positions=part['positions'][used], normals=part['normals'][used], uv=part['uv'][used], indices=faces.reshape(-1, 3)))
    return out


def wall():
    """The leaning wall, the sloped seat with its raised plates, and the bed of grass in front of it."""
    at = [36, 54]
    parts = turned([(15.17, 4.12), (16.95, 1.35), (16.99, 1.27)], [C, C], columns(joints(at, 16)),
                   lambda a, s, r: -.022 * sum(groove(np.radians(a - k) * r, 0, .010, .012) for k in at), step=.4)
    plates = [(b + 1.3 + k * 3.14, b + 1.3 + k * 3.14 + 2.6) for b in (18, 36, 54) for k in range(5)]
    marks = [m for x, y in plates for m in (x, x + .08, x + .26, y - .26, y - .08, y)]
    long = np.hypot(.61, .75)

    def height(a, s, r):
        out = 0
        for x, y in plates:
            # A plate is a little narrower at its top, as in the original.
            slant = .35 * (1 - np.clip(s / long, 0, 1))
            d = np.minimum(np.minimum(a - x - slant, y - slant - a) * np.pi / 180 * 17, np.minimum(s - .20, long - .16 - s))
            out = out + .035 * ramp(d, 0, .05)
        return out + .02 * (1 - ramp(s, .07, .09)) + .02 * ramp(s, long - .10, long - .08)
    parts += turned([(16.99, 1.27), (17.28, .75)], [C], columns([]), step=.3, bevel=0)
    parts += turned([(17.28, .75), (16.67, 0)], [C], columns(marks, 1.0), height, cuts=[.07, .09, .20, .21, .225, .25, long - .21, long - .185, long - .17, long - .16, long - .10, long - .08], step=.12, bevel=0)
    rng = np.random.default_rng(5)
    waves = [(rng.uniform(.3, 1.6), rng.uniform(.3, 1.6), rng.uniform(0, 6)) for _ in range(6)]

    def bumps(a, s, r):
        x, y = r * np.cos(np.radians(a)), r * np.sin(np.radians(a))
        edge = np.minimum(np.minimum(r - 11.08, 16.67 - r), np.minimum(x, y) - 3.78)
        return ramp(edge, 0, .9) * (.05 + .016 * sum(np.sin(p * x + q * y + o) for p, q, o in waves))
    parts += turned([(16.67, 0), (16.67, -.17)], [C], columns([]), bevel=0, step=.2)
    parts += turned([(16.67, -.17), (11.08, -.17)], [G], columns([], 1.5, 3.76), bumps, step=.25, bevel=0)
    return parts


def basin():
    """One of the four angular troughs with a rim of red stone. It follows the ring of the floor and ends beside the paths."""
    low, high = 8.94, 11.08
    knots = np.array([(0, .37), (.13, .60), (.27, .60), (.28, .585), (.66, -.12), (.70, -.15), (9, -.15)])
    lines = [0, .06, .115, .13, .145, .20, .255, .27, .28, .30, .42, .54, .64, .66, .70, .74]
    r = np.unique(np.round(np.r_[[low + x for x in lines], np.linspace(low + .74, high - .74, 4), [high - x for x in lines]], 4))
    ends = np.array(lines)
    angle = np.linspace(0, 1, 40)

    def place(U, Q, D):
        """`Q` is 0 to 1 between the ends. Beyond that it is the distance to an end, in metres."""
        start = np.degrees(np.arcsin((3.76 + .74) / U))
        a = np.radians(start + (90 - 2 * start) * np.clip(Q, 0, 1))
        x, y = U * np.cos(a), U * np.sin(a)
        first, last = Q < 0, Q > 1
        y = np.where(first, 3.76 + .74 + Q, y)
        x = np.where(first, np.sqrt(np.maximum(U ** 2 - y ** 2, 0)), x)
        x2 = np.where(last, 3.76 + .74 - (Q - 1), x)
        y = np.where(last, np.sqrt(np.maximum(U ** 2 - x2 ** 2, 0)), y)
        return x2, y, D

    def height(U, Q):
        end = np.where(Q < 0, .74 + Q, np.where(Q > 1, .74 - (Q - 1), 9))
        d = np.minimum(np.minimum(U - low, high - U), end)
        return np.interp(d, *knots.T)
    q = np.r_[ends[:-1] - .74, angle, 1 + .74 - ends[:-1][::-1]]
    out = []
    for part in plate(r, q, place, C, (0, 0, 1), height):
        # The rim is red stone and the trough is concrete.
        x, y = part['positions'][part['indices']].mean(1)[:, :2].T
        far = np.hypot(x, y)
        d = np.minimum(np.minimum(far - low, high - far), np.minimum(x, y) - 3.76)
        for texture, on in ((S, d < .275), (C, d >= .275)):
            used, faces = np.unique(part['indices'][on], return_inverse=True)
            out.append(part | dict(texture=texture, positions=part['positions'][used], normals=part['normals'][used], uv=part['positions'][used][:, :2].copy(), indices=faces.reshape(-1, 3)))
    # The outer side and the two ends stand over the grass and the paths.
    out += turned([(11.08, -.2), (11.08, .37)], [C], lambda x: np.linspace(np.degrees(np.arcsin(3.76 / x)), 90 - np.degrees(np.arcsin(3.76 / x)), 40), bevel=0)
    x0, x1 = np.sqrt(low ** 2 - 3.76 ** 2), np.sqrt(high ** 2 - 3.76 ** 2)
    side = plate(np.linspace(x0, x1, 8), np.array([0, .37]), lambda U, Q, D: (U, 3.76 + 0 * U, Q), V, (0, -1, 0))
    out += side
    for part in side:
        out.append(part | dict(positions=part['positions'][:, [1, 0, 2]], normals=part['normals'][:, [1, 0, 2]], indices=part['indices'][:, ::-1]))
    return out


def floor():
    """The ring round the planter, and the path with its square plates."""
    parts = turned([(9.02, .37), (5.60, .37)], [B], np.linspace(-45, 45, 41), bevel=0, step=.5)
    level = lambda r: .37 * (1 - np.clip((r - 9.05) / 2.09, 0, 1))
    y = np.unique(np.r_[np.linspace(-3.86, 3.86, 17), -2.84, 2.84])

    def path(U, Q, D):
        start = np.sqrt(9.02 ** 2 - Q ** 2)
        x = np.where(U < 1, start + (12.25 - start) * U, 12.25 + (U - 1))
        return x, Q, level(np.hypot(x, Q)) + D
    parts += plate(np.r_[np.linspace(0, 1, 16)], y, path, B, (0, 0, 1))
    parts += [part | dict(uv=part['positions'][:, :2].copy()) for sides in ((-3.86, -2.84), (2.84, 3.86))
              for part in plate(np.linspace(12.25, 17.77, 12), np.linspace(*sides, 3), lambda U, Q, D: (U, Q, D), B, (0, 0, 1))]
    parts += [part | dict(uv=part['positions'][:, :2].copy()) for part in plate(np.linspace(16.25, 17.77, 4), np.linspace(-2.84, 2.84, 7), lambda U, Q, D: (U, Q, D), B, (0, 0, 1))]
    for part in parts:
        part['uv'] = part['positions'][:, :2].copy()
    # The plates are 1 m wide. The field is 4 m long and a little under 6 m wide, so whole plates fit.
    for part in plate(np.linspace(12.25, 16.25, 5), np.linspace(-2.84, 2.84, 7), lambda U, Q, D: (U, Q, D), P, (0, 0, 1)):
        parts.append(part | dict(uv=np.stack([part['positions'][:, 0] - 12.25, (part['positions'][:, 1] + 2.84) / (5.68 / 6)], 1)))
    # The path stands over the grass on both sides.
    for way in (-1, 1):
        parts += plate(np.linspace(10.4, 16.3, 6), np.array([-.2, .005]), lambda U, Q, D: (U, way * 3.86 + 0 * U, Q), C, (0, way, 0))
    return parts


def doorway():
    """The passage behind a doorway, with a deep ceiling, slatted openings in both sides and the frame at its end."""
    end, parts = 17.77, []
    front = lambda z: np.sqrt(np.interp(z, [0, .75, 1.27, 1.35, 4.12], [16.67, 17.28, 16.99, 16.95, 15.17]) ** 2 - HALF ** 2)
    # The ceiling begins behind the rim, which is round.
    fields = [(-3.40, -1.00), (-.68, .68), (1.00, 3.40)]
    near, far = 14.02, 17.50
    x = np.unique(np.round(np.r_[np.linspace(near, far, 14), steps_at(near, 1), steps_at(far, -1), end], 4))
    y = np.unique(np.round(np.r_[np.linspace(-HALF, HALF, 25), [m for a, b in fields for m in steps_at(a, 1) + steps_at(b, -1)]], 4))
    top = plate(np.r_[0, .5, 1 + x], y, lambda U, Q, D: (np.where(U < 1, np.where(U < .25, np.sqrt(13.58 ** 2 - Q ** 2), (np.sqrt(13.58 ** 2 - Q ** 2) + near) / 2), U - 1), Q, 4.12 + D),
                T, (0, 0, -1), lambda U, Q: sum(coffer(np.minimum(np.minimum(Q - a, b - Q), np.minimum(U - 1 - near, far - U + 1))) for a, b in fields))
    for part in top:
        z = part['positions'][part['indices']][..., 2].mean(1)
        for texture, on in ((T, z < 4.121), (V, (z >= 4.121) & (z < 4.68)), (C, z >= 4.68)):
            used, faces = np.unique(part['indices'][on], return_inverse=True)
            parts.append(part | dict(texture=texture, positions=part['positions'][used], normals=part['normals'][used], uv=part['positions'][used][:, :2].copy(), indices=faces.reshape(-1, 3)))
    # The frame round the opening to the corridor.
    for a, b, c, d in ((-HALF, -3.25, 0, 2.98), (3.25, HALF, 0, 2.98), (-HALF, HALF, 2.98, 4.12)):
        parts += plate(np.linspace(a, b, 2 + int((b - a) * 2)), np.linspace(c, d, 4), lambda U, Q, D: (end - .01 + 0 * U, U, Q), C, (-1, 0, 0))
    # The two sides, each with a slanted opening full of slats.
    low, high = 1.35, 3.92
    left = lambda z: np.interp(z, [low, high], [16.81, 15.19])
    z = np.unique(np.round(np.r_[np.linspace(0, .75, 3), 1.27, np.linspace(low, high, 9), 4.12], 4))
    for way in (-1, 1):
        def side(U, Q, D, way=way):
            a, b = front(Q), np.where((Q >= low) & (Q <= high), left(Q), (front(Q) + 17.56) / 2)
            return np.select([U < .5, U < 1.5, U < 2.5], [a, b, 17.56 + 0 * Q], end + 0 * Q), way * HALF + 0 * U, Q
        for a, b, rows in ((0, 1, z), (1, 2, z[z <= low]), (1, 2, z[z >= high]), (2, 3, z)):
            parts += plate(np.array([a, b]), rows, side, C, (0, -way, 0))
        # The hollow behind the slats.
        rows = z[(z >= low) & (z <= high)]
        parts += plate(np.array([0, 1]), rows, lambda U, Q, D: (np.where(U < .5, left(Q), 17.56), way * (HALF + .20) + 0 * U, Q), V, (0, -way, 0))
        for a, b in ((left, 1), (lambda q: 17.56 + 0 * q, -1)):
            parts += plate(np.array([0, .20]), rows, lambda U, Q, D: (a(Q), way * (HALF + U), Q), T, (b, 0, 0))
        for level, up in ((low, 1), (high, -1)):
            parts += plate(np.array([0, .20]), np.array([0, 1]), lambda U, Q, D: (np.where(Q < .5, left(level), 17.56), way * (HALF + U), level + 0 * U), T, (0, 0, up))
        for x0 in np.arange(15.27, 17.52, .118):
            bottom = max(low, np.interp(x0, [15.19, 16.81], [high, low]))
            if high - bottom > .12:
                parts.append(block((x0, way * HALF + (.03 if way > 0 else -.09), bottom), (x0 + .078, way * HALF + (.09 if way > 0 else -.03), high), W, .006))
    return parts


def posts():
    """The leaning posts at the joints of the wall, each on a foot of concrete."""
    out = []
    for angle in (18, 36, 54, 72):
        for part in (prism([(16.62, .10), (16.80, .10), (17.72, 1.30), (17.66, 1.40), (17.50, 1.40)], .20, W, .012),
                     prism([(16.68, .32), (16.74, .30), (17.02, .67), (16.96, .69)], .09, T, .004),
                     prism([(16.50, -.18), (17.00, -.18), (17.00, .30), (16.86, .13), (16.50, .13)], .30, C, .014)):
            out.append(moved(part, angle))
    return out


def planter():
    """The round planter: curved plates of red stone with a joint every 18 degrees, over a dark hollow base. Each quarter has two lamps."""
    lamps = [(21, 32.4), (57.1, 68.5)]
    seams = [-9 + 18 * k for k in range(1, 6)]
    marks = sorted({0, 90, *joints(seams, 5.5, .007, .010), *[a for lamp in lamps for a in lamp]})
    line = [0]
    for a in marks[1:]:
        line += list(np.linspace(line[-1], a, max(1, int(np.ceil((a - line[-1]) / 2))) + 1)[1:])
    face = [(4.98, 1.25), (4.98, 1.50), (5.08, 1.50), (5.32, 1.33), (5.59, 1.12), (5.75, .95), (5.92, .75), (5.92, .68), (5.70, .68), (5.70, .36)]

    long = np.linalg.norm(np.diff(face, axis=0), axis=1)
    whole, short = long.sum(), long[:4].sum() + np.hypot(.07, .05)
    lines = [.93, .938, .942, .962, .970]        # A narrow metal strip runs round the plates here, measured from the inner edge.

    def height(total):
        def of(a, s, r):
            s = total - s
            joint = sum(groove(np.radians(a - k) * 5.5, 0, .007, .010) for k in seams)
            return -.016 * joint * (s > .30) * (s < 1.45) - .010 * groove(s, .95, .012, .008)
        return of
    arcs, out = [(0, 21), (32.4, 57.1), (68.5, 90)], []
    for a, b in arcs:       # The plates stop at the lamps.
        out += turned(face[::-1], [V, V, T, S, S, S, S, S, S], [x for x in line if a <= x <= b], height(whole), step=.12, cuts=[whole - x for x in lines])
    for a, b in lamps:
        out += turned([(5.66, 1.07)] + face[:5][::-1], [T, S, S, S, S], [x for x in line if a <= x <= b], height(short), step=.12, cuts=[short - x for x in lines])
        out += turned([(5.72, .36), (5.72, .40), (5.58, .40), (5.58, 1.04), (5.66, 1.07)], [T, T, 'dan_lamp', T], np.linspace(a, b, 6), bevel=0)
        for end in (a, b):
            out.append(moved(prism([(5.54, .38), (5.96, .66), (6.00, .74), (5.66, 1.20), (5.54, 1.20)], .055, T, .006), end))
        for z in (.525, .665, .805, .945):       # The bars in front of the light.
            out += turned([(5.60, z + .022), (5.76 - (z - .525) * .16, z + .022), (5.76 - (z - .525) * .16, z - .022), (5.60, z - .022)][::-1], [T] * 3, np.linspace(a, b, 6)[::-1], bevel=.006)
    return out


def parts():
    quarter = rim() + ceiling() + wall() + basin() + floor() + doorway() + posts() + planter()
    return [moved(part, 90 * k, MIDDLE) for k in range(4) for part in quarter]
