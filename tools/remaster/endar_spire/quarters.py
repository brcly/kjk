"""The shapes of the crew quarters of the Endar Spire (`m01aa_01a` in `end_m01aa`) that several parts share.

The brief is docs/remaster/endar-spire-quarters.md. Lengths are metres in the
room's own space. The floor lies at a height of about -1.3.
"""
import numpy as np

from relief import Curve, Relief, box, lines, ramp, tube

ROOM = 'm01aa_01a'
MIDDLE = -0.28  # The room is the same on both sides of this X.
RED, PALE, DARK, HULL, STEEL, SHADE, SHADOW = range(7)
NONE = -1  # An opening.

# Half of the original arch from the foot to the middle, as the distance from MIDDLE and the height.
ARCH = [(4.16, -1.10), (4.55, -.77), (4.74, -.52), (4.90, -.19), (4.97, .11), (4.97, .48), (4.90, .79),
        (4.74, 1.11), (4.55, 1.36), (4.29, 1.59), (4.00, 1.75), (2.08, 2.11), (0, 2.11)]
# The original's middle of each arch along the room. The first one ends at the box over the door.
ARCHES = [(-2.81, 3.88), (2.29, None), (7.40, None)]
BEAM = 1.70      # The height of the box's lower side.
STEP = -1.097    # The top of the step under the arches.
ARCH_HALF = 0.86
OUT = 0.12       # How far the arch stands into the room.
DEEP = 0.05      # How much deeper than the one overhead the lamps at the sides of an arch lie.
BACK = -0.25     # How far its sides reach back into the wall.
# The wall over the shelf and the lockers under it, on the left side of the middle bay.
WALL = [(-5.47, -.19), (-5.50, .11), (-5.505, .48), (-5.42, .78), (-5.26, 1.10), (-5.08, 1.34), (-4.69, 1.70)]
LOCKERS = [(-5.56, -1.10), (-5.64, -1.03), (-5.94, -.77), (-6.13, -.52), (-6.24, -.29), (-6.29, -.17)]
SIDES = [(-7.05, -3.65), (-1.95, 1.45), (3.15, 6.55)]


def both(half):
    """The whole line from its left end to its right end, from one half of it."""
    left = [(MIDDLE - d, z) for d, z in half]
    return left + [(MIDDLE + d, z) for d, z in half[-2::-1]]


def bow(points, step=.02):
    """One curve without corners along a line of points. It touches the middle of every stretch between two points."""
    p = np.asarray(points, float)
    middles = np.concatenate([p[:1], (p[1:] + p[:-1]) / 2, p[-1:]])
    out = [p[0]]
    for a, corner, b in zip(middles, p, middles[1:]):
        t = np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / step)))[1:, None]
        out += list((1 - t) ** 2 * a + 2 * t * (1 - t) * corner + t ** 2 * b)
    return out


def arch(middle, end, back=BACK):
    curve = Curve(bow(both(ARCH)), round_m=0.08)
    top = curve.where(lambda x, z: (z > 1.72) & (abs(x - MIDDLE) < 3.93))
    if end is not None:
        top = top[0], curve.where(lambda x, z: (x < end - .20) & (z > 1.5))[1]
    last = curve.length if end is None else curve.where(lambda x, z: (x < end + .14) & (z > 1.4))[1]
    face = curve.q + curve.inside * OUT
    face = face[(face[:, 0] > 0) & (face[:, 1] > 1.4)]     # Its upper right part, where X only grows.
    low = np.interp(end, face[:, 0], face[:, 1]) if end is not None else 0

    def settle(shape):
        """Lets an arch meet the box over the door at the box's own height, and lets no foot reach into the step."""
        p, n = shape.points, shape.normals
        if end is not None:
            u = np.clip((p[..., 0] - 1.9) / (end - 1.9), 0, 1)
            n[..., 0] -= (BEAM - low) * 2 * u / (end - 1.9) * n[..., 2]
            n /= np.linalg.norm(n, axis=-1, keepdims=True)
            p[..., 2] += (BEAM - low) * u ** 2
            over = p[..., 0] > end - .001
            p[..., 2] = np.where(over, np.maximum(p[..., 2], BEAM), p[..., 2])
            p[..., 0] = np.minimum(p[..., 0], end - .001)
        p[..., 2] = np.maximum(p[..., 2], STEP)
        return shape

    def bar(s):
        """1 on the plain red bar between the lamp's end and the box."""
        return ramp(s, top[1], top[1] + .014) if end is not None else 0 * s
    sides = [False] if end is not None else [False, True]

    def part(low, high, right):
        """The stretch of one side between two heights."""
        return curve.where(lambda x, z: (z > low) & (z < high) & ((x > 0) == right) & (abs(x - MIDDLE) > 4.4))

    lamps = [part(-.52, .78, right) for right in sides]
    bands = [part(-.19, .11, right) for right in sides]
    joints = [x for band in bands for x in band]
    e = 0.006

    def lamp_cover(s, v):
        """1 where a plain cover closes the channel, and 0 over a lamp."""
        opened = box(s, *top, 0.03)
        for a, b in lamps:
            opened = np.maximum(opened, box(s, a, b, 0.03))
        return 1 - opened

    def sunk_at(s):
        return np.max([box(s, a, b, .012) for a, b in lamps], 0)

    def height(s, v):
        w = abs(v)
        d = back + (OUT - back) * (1 - ramp(w, ARCH_HALF - .045, ARCH_HALF))
        d -= .022 * box(w, .752, .766, e)                          # the groove between the pale edge and the red
        seams = sum(box(s, x - .007, x + .007, e) for x in joints)
        d -= .016 * np.minimum(seams, 1) * box(w, .30, .752, e)    # the joints across the red covers
        cover = lamp_cover(s, v)
        lip = 1 - ramp(w, .29, .325)
        d -= .045 * lip * (1 - bar(s))                                            # the step down to the pale frame
        # The channel of the lamp overhead. A mesh without a light texture takes the light of the nearest metal up to 15 cm away.
        # The channel is deeper than that, so the lamp takes the even light of its frame and not the spots on the hidden metal.
        d -= .270 * (1 - ramp(w, .225, .245)) * box(s, *top, .03)
        sunk = sunk_at(s)
        d -= (.105 + DEEP) * (1 - ramp(w, .183, .198)) * sunk      # The lamps at the sides lie deeper than the one overhead.
        d -= .020 * box(w, .215, .230, e) * cover * (1 - bar(s))
        d += .020 * box(w, 0, .035, .012) * cover * (1 - bar(s))                  # the pale fin down the middle
        # The arch runs out into a plinth at each foot.
        foot = ramp(s, 0, .16) * (ramp(curve.length - s, 0, .16) if end is None else 1)
        return np.where(d > 0, d * foot, d)

    def material(s, v):
        w = abs(v)
        m = np.full(np.broadcast(s, v).shape, RED)
        for a, b in bands:
            m[(s > a) & (s < b) & (w > .30)] = PALE
        cover = lamp_cover(s, v)
        # Over the lamp only a thin pale fin shows, as on the original. Under it two pale strips run down.
        over = np.interp(s, curve.s, curve.q[:, 1]) > .76
        m[(w < .2905) & ~(over & (cover > .5) & (w > .047))] = PALE
        m[(w < .235) & (cover > .5)] = RED
        m[(w < .047) & (cover > .5)] = PALE
        m[(w < .235) & (box(s, *top, .03) > .5)] = SHADE
        m[(w < .2905) & (np.max([box(s, a - .02, b + .02, .001) for a, b in lamps], 0) > .5)] = RED         # The lamps at the sides sit in the red itself.
        m[(w < .30) & (bar(s) > .5)] = RED
        for x in joints:
            m[(abs(s - x) < .0095) & (w > .30)] = DARK
        m[w > .759] = PALE
        m[(w > .752) & (w < .766)] = DARK
        m[w > ARCH_HALF - .002] = DARK
        return m

    # The paint changes halfway up the ramp at the ends of a lamp. A row of points there keeps its edge straight.
    at = [r for lamp in lamps for r in ((lamp[0] - .03, lamp[0] - .015), (lamp[0] - .014, lamp[0]), (lamp[1], lamp[1] + .014), (lamp[1] + .015, lamp[1] + .03))]
    at += [(top[0] - .03, top[0] - .015), (top[0] - .014, top[0]), (top[1], top[1] + .014), (top[1] + .015, top[1] + .03)]
    at += [r for x in joints for r in ((x - .007 - e, x - .007), (x + .007, x + .007 + e))]
    s = lines(0, last, .09, *at)
    half = [(ARCH_HALF - .045, ARCH_HALF), (.752 - e, .752), (.766, .766 + e), (.30 - e, .30), (.29, .325), (.225, .245), (.183, .198),
            (.215 - e, .215), (.230, .230 + e), (.035, .047)]
    v = lines(-ARCH_HALF, ARCH_HALF, .12, *half, *[(-b, -a) for a, b in half])
    body = settle(Relief(curve, middle, s, v, height, material))

    glass = []
    for (a, b), wide, picture, template in [(lamp, .175, 'esr_lampb', 14) for lamp in lamps] + [(top, .195, 'esr_lampa', 22)]:
        a, b = a + .02, b - .02
        def tube(s, v, wide=wide, a=a, b=b, deep=DEEP if picture == 'esr_lampb' else 0):
            end_cap = np.sqrt(np.clip(1 - (1 - np.minimum(np.minimum(s - a, b - s) / .05, 1)) ** 2, 0, 1))
            return OUT - .15 - deep + .085 * np.sqrt(np.clip(1 - (v / wide) ** 2, 0, 1)) * end_cap
        across = wide * np.sin(np.linspace(-np.pi / 2, np.pi / 2, 17))
        way = np.r_[a + .05 * (1 - np.cos(np.linspace(0, np.pi / 2, 7))), lines(a + .05, b - .05, .06)[1:-1],
                    b - .05 * (1 - np.cos(np.linspace(np.pi / 2, 0, 7)))]
        shape = settle(Relief(curve, middle, way, across, tube, lambda s, v: np.zeros(np.broadcast(s, v).shape, int)))
        long, broad = shape.size
        uv = lambda s, v, broad=broad: np.stack([s / 2, v / broad], -1)
        glass.append(shape.mesh(0, None, uv=uv) | dict(texture=picture, template=template))
    return body, glass


def height_of(curve):
    """The way along a wall for a height above the room's zero."""
    z = curve.q[:, 1]
    order = 1 if z[-1] > z[0] else -1
    return lambda h: float(np.interp(h, z[::order], curve.s[::order]))


def span(curve, low, high):
    a, b = height_of(curve)(low), height_of(curve)(high)
    return min(a, b), max(a, b)


def door(curve, y, low, high, v0, v1, kind):
    """A locker door of one of the original's three kinds, between two heights."""
    import fittings
    return fittings.KINDS[kind](curve, y, low, high, v0, v1)


def upper_wall(curve, bay, fronts, seams):
    """The red strip, the pipes and the part above them, which has windows or lockers."""
    y0, y1 = bay
    y, half = (y0 + y1) / 2, (y1 - y0) / 2
    z = height_of(curve)
    strip, pipes, above = span(curve, -.19, .11), span(curve, .125, .465), span(curve, .48, 1.70)
    first = z(-.19) < z(1)
    holes = [(*span(curve, low, high), a - y, b - y) for kind, low, high, a, b in fronts if kind == 'window']
    e = .008
    seams = [y0, y, y1] if holes else [y0, y1]
    plates = [(strip[0] + .025, strip[1] - .025, a + .012, b - .012) for a, b in zip(seams, seams[1:])]
    plates = [(a, b, c - y, d - y) for a, b, c, d in plates]

    def inside(s, v, q, grow=0.0):
        return (s > q[0] - grow) & (s < q[1] + grow) & (v > q[2] - grow) & (v < q[3] + grow)

    def height(s, v):
        d = -.075 * box(s, pipes[0] + .012, pipes[1] - .012, .012) * box(v, -half + .013, half - .013, .010)
        for q in plates:
            d = d + .006 * box(s, q[0] + e, q[1] - e, e) * box(v, q[2] + e, q[3] - e, e)
        for q in [(strip[0], strip[1], -.004, .004), (above[0], above[1], -.004, .004)] if holes else []:
            d = d - .012 * box(s, q[0], q[1], .003) * box(v, q[2], q[3], .004)
        return d

    def material(s, v):
        m = np.full(np.broadcast(s, v).shape, PALE)
        m[(s > strip[0]) & (s < strip[1])] = DARK
        if not holes:
            m[(s > above[0]) & (s < above[1])] = DARK      # The joints between the lockers.
        for q in plates:
            m[inside(s, v, q)] = RED
        m[(s > pipes[0] + .008) & (s < pipes[1] - .008)] = DARK
        m[(abs(v) < .006) & ~((s > pipes[0]) & (s < pipes[1]))] = DARK
        for q in holes:
            from bays import outside
            m[np.broadcast_to(outside(s, v, q) < .022, m.shape)] = NONE
        return m

    at_s = [(pipes[0], pipes[0] + .012), (pipes[1] - .012, pipes[1])] + [x for q in plates for x in ((q[0], q[0] + e), (q[1] - e, q[1]))]
    at_s += [(strip[0], strip[0] + .004), (strip[1] - .004, strip[1]), (above[0], above[0] + .003)]
    steps = [x * .022 for x in range(7)]
    at_s += [x for q in holes for k in steps for x in ((q[0] + k, q[0] + k + .011), (q[1] - k - .011, q[1] - k))]
    at_s += [x for q in holes for x in ((q[0] - .03, q[0] - .022), (q[1] + .022, q[1] + .03))]
    at_v = [x for q in plates for x in ((q[2], q[2] + e), (q[3] - e, q[3]))] + [(-.008, -.004), (.004, .008)]
    at_v += [(-half + .003, -half + .013), (half - .013, half - .003)]
    at_v += [x for q in holes for k in steps for x in ((q[2] + k, q[2] + k + .011), (q[3] - k - .011, q[3] - k))]
    at_v += [x for q in holes for x in ((q[2] - .03, q[2] - .022), (q[3] + .022, q[3] + .03))]
    out = [Relief(curve, y, lines(0, curve.length, .06, *at_s, detail=3), lines(-half, half, .2, *at_v, detail=3), height, material)]

    for kind, low, high, a, b in fronts:
        if kind == 'window':
            from bays import window
            out.append(window(curve, y, a, b, low, high))
        else:
            out += door(curve, y, low, high, a - y, b - y, 'service')
    from fittings import red_fields
    for q in plates:
        out += red_fields(curve, y, *q, .006)
    return out


def lockers(curve, bay, count, gap, kind):
    """The lower lockers of a bay on their dark back wall."""
    y0, y1 = bay
    y, half = (y0 + y1) / 2, (y1 - y0) / 2
    out = [Relief(curve, y, lines(0, curve.length, .06), lines(-half, half, .2), lambda s, v: np.zeros(np.broadcast(s, v).shape),
                  lambda s, v: np.full(np.broadcast(s, v).shape, DARK))]
    each = 2 * half / count
    z = np.sort(curve.q[[0, -1], 1])
    for n in range(count):
        a = -half + n * each
        out += door(curve, y, z[0] + .05, z[1] - .10, a + gap / 2, a + each - gap / 2, kind)
    return out


def mirrored(points, middle=MIDDLE):
    """The same line on the right side. It runs down, so that its inside is still the room."""
    return [(2 * middle - x, z) for x, z in points[::-1]]


def kept(mesh, name, test, single=False):
    """The pieces of an original mesh that pass `test(low, high)`, as they are.

    A piece is a group of joined triangles, or one triangle with `single`.
    """
    points, faces = mesh['points'], mesh['faces']
    _, same = np.unique(points.round(3), axis=0, return_inverse=True)
    group = np.arange(same.max() + 1)
    corners = same.reshape(-1)[faces]
    while True:
        least = group[corners].min(1)
        new = group.copy()
        for k in range(3):
            np.minimum.at(new, corners[:, k], least)
        if (new == group).all():
            break
        group = new
    of = np.arange(len(faces)) if single else group[corners[:, 0]]
    keep = np.zeros(len(faces), bool)
    for g in np.unique(of):
        p = points[faces[of == g]].reshape(-1, 3)
        keep[of == g] = test(p.min(0), p.max(0))
    used, f = np.unique(faces[keep], return_inverse=True)
    return dict(name=name, template=mesh['kjk_index'], texture=mesh['texture'], lightmap=mesh['lightmap'], points=points[used],
                normals=mesh['normals'][used], uv=mesh['uv'][used], uv2=mesh['uv2'][used], faces=f.reshape(-1, 3))
