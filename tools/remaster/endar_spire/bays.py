"""The window bays along the sides of the crew quarters: windows, wall lockers, floor lockers and the walls beside the arches."""
import numpy as np
import quarters
from quarters import DARK, HULL, MIDDLE, NONE, PALE, STEEL
from relief import Curve, Relief, Rim, box, lines, rounded

# The wall over the pipes, up to its lip under the ceiling.
ABOVE = [(-5.505, .47), (-5.42, .78), (-5.26, 1.10), (-5.08, 1.34), (-4.69, 1.70), (-4.30, 1.715)]
# The profile of a window frame, from its outer edge into the opening. The corners are cut off at 45 degrees, as on the original.
FRAME = [(.070, -.004, PALE), (.070, .016, PALE), (.066, .022, PALE), (.060, .024, PALE), (.006, .010, PALE), (0, .004, DARK), (-.022, -.040, DARK),
         (-.026, -.044, DARK), (-.034, -.052, STEEL), (-.040, -.056, STEEL), (-.046, -.066, NONE), (-.060, -.235, DARK), (-.085, -.238, DARK), (-.085, -.30, DARK)]


CUT = .13


def cut_corners(s0, s1, v0, v1, cut=CUT):
    """The outline of a rectangle with its corners cut off, and at each point the way that keeps all sides equally wide."""
    t = np.tan(np.pi / 8)
    corners = [((s1, v0 + cut), (1, -t)), ((s1, v1 - cut), (1, t)), ((s1 - cut, v1), (t, 1)), ((s0 + cut, v1), (-t, 1)),
               ((s0, v1 - cut), (-1, t)), ((s0, v0 + cut), (-1, -t)), ((s0 + cut, v0), (-t, -1)), ((s1 - cut, v0), (t, -1))]
    p, n = [], []
    for (a, u), (b, w) in zip(corners, corners[1:] + corners[:1]):
        a, b, u, w = map(np.array, (a, b, u, w))
        k = max(1, int(np.ceil(np.linalg.norm(b - a) / .08)))
        for i in np.arange(k) / k:
            p.append(a + (b - a) * i)
            n.append(u + (w - u) * i)
    return np.array(p + p[:1], float), np.array(n + n[:1], float)


def outside(s, v, q, cut=CUT):
    """How far a point lies outside the opening `q`, in metres."""
    ds, dv = abs(s - (q[0] + q[1]) / 2) - (q[1] - q[0]) / 2, abs(v - (q[2] + q[3]) / 2) - (q[3] - q[2]) / 2
    return np.maximum(np.maximum(ds, dv), (ds + dv + cut) / np.sqrt(2))


def window(curve, y, a, b, low=.57, high=1.60, profile=FRAME):
    return Rim(curve, y, cut_corners(*quarters.span(curve, low, high), a - y, b - y), profile)


def above(curve, bay, windows=(), doors=()):
    """The wall over the pipes with its windows or its lockers."""
    y, half = sum(bay) / 2, (bay[1] - bay[0]) / 2
    holes = [(*quarters.span(curve, .57, 1.60), a - y, b - y) for a, b in windows]

    def height(s, v):
        return -.014 * box(v, -.016, .016, .004) * np.ones_like(s) if holes else np.zeros(np.broadcast(s, v).shape)

    def material(s, v):
        m = np.full(np.broadcast(s, v).shape, DARK if doors else PALE)   # The joints between the lockers are dark.
        if holes:
            m[np.broadcast_to(abs(v) < .018, m.shape)] = DARK
        for q in holes:
            m[np.broadcast_to(outside(s, v, q) < .022, m.shape)] = NONE
        return m

    # Small cells at the corners follow the cut edge behind the frame.
    steps = [x * .022 for x in range(7)]
    at_s = [x for q in holes for x in [(q[0] + k, q[0] + k + .011) for k in steps] + [(q[1] - k - .011, q[1] - k) for k in steps]]
    at_v = [x for q in holes for x in [(q[2] + k, q[2] + k + .011) for k in steps] + [(q[3] - k - .011, q[3] - k) for k in steps]]
    at_s += [x for q in holes for x in ((q[0] - .03, q[0] - .022), (q[1] + .022, q[1] + .03))]
    at_v += [x for q in holes for x in ((q[2] - .03, q[2] - .022), (q[3] + .022, q[3] + .03))]
    at_v = at_v + ([(-.021, -.017), (.017, .021)] if holes else [])
    out = [Relief(curve, y, lines(0, curve.length, .06, *at_s, detail=3), lines(-half, half, .2, *at_v, detail=3), height, material)]
    out += [window(curve, y, a, b) for a, b in windows]
    for a, b in doors:
        out += quarters.door(curve, y, .52, 1.32, a - y, b - y, 'louvred')
    if doors:
        out += upper_panel(curve, y, -half + .02, -.02) + upper_panel(curve, y, .02, half - .02)
    return out


def upper_panel(curve, y, v0, v1, low=1.355, high=1.695):
    """A panel over the lockers, with two rows of three sunk fields. The outer corners of the fields are round, as on the original."""
    s0, s1 = quarters.span(curve, low, high)
    z = quarters.height_of(curve)
    down = z(low) > z(high)      # On the right side the line of the wall runs down.
    tall, wide = s1 - s0, v1 - v0
    fields = []
    for top, bottom in ((.12, .47), (.60, .92)):
        a, b = (s0 + top * tall, s0 + bottom * tall) if down else (s1 - bottom * tall, s1 - top * tall)
        for left, right in ((.04, .20), (.25, .74), (.79, .96)):
            outer_s = 1 if ((top < .5) != down) else -1
            outer_v = -1 if left < .1 else 1 if left > .7 else 0
            fields.append((a, b, v0 + left * wide, v0 + right * wide, outer_s, outer_v))

    def corner(outer_s, outer_v, s, v):
        """The radius of a corner that looks towards `s` and `v`."""
        return .09 if (outer_s, outer_v) == (s, v) else .012

    def height(s, v):
        return .020 * box(s, s0 + .006, s1 - .006, .006) * box(v, v0 + .006, v1 - .006, .006)

    def material(s, v):
        m = np.full(np.broadcast(s, v).shape, HULL)
        for a, b, c, d, outer_s, outer_v in fields:
            ps, pv = s - (a + b) / 2, v - (c + d) / 2
            r = np.where((outer_v != 0) & (ps * outer_s > 0) & (pv * outer_v > 0), .09, .012)
            qs, qv = abs(ps) - (b - a) / 2 + r, abs(pv) - (d - c) / 2 + r
            m[np.minimum(np.maximum(qs, qv), 0) + np.hypot(np.maximum(qs, 0), np.maximum(qv, 0)) - r < .004] = NONE
        return m

    at_s = [(s0, s0 + .006), (s1 - .006, s1)] + [e for a, b, *_ in fields for e in ((a, a + .014), (b - .014, b))]
    at_v = [(v0, v0 + .006), (v1 - .006, v1)] + [e for _, _, c, d, *_ in fields for e in ((c, c + .014), (d - .014, d))]
    fine_s = [(a, b) for a, b, *_ in fields[::3]]
    fine_v = [(c, c + .10) for _, _, c, _, _, o in fields if o < 0] + [(d - .10, d) for _, _, _, d, _, o in fields if o > 0]
    s, v = lines(s0, s1, .05, *at_s, detail=2), lines(v0, v1, .2, *at_v, detail=2)
    s = np.unique(np.r_[s, *[np.linspace(a, b, 12) for a, b in fine_s]].round(5))
    v = np.unique(np.r_[v, *[np.linspace(a, b, 11) for a, b in fine_v]].round(5))
    out = [Relief(curve, y, s, v, height, material)]
    for a, b, c, d, outer_s, outer_v in fields:
        radius = [corner(outer_s, outer_v, *k) for k in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        out.append(Rim(curve, y, rounded(a, b, c, d, radius),
                       [(.018, .018, HULL), (.016, .023, HULL), (0, .023, HULL), (-.004, .018, PALE), (-.010, .004, PALE), (-.014, .007, HULL)], HULL))
    for c in (s0 + .028, s1 - .028):
        for d in v0 + wide * np.array([.10, .36, .62, .90]):
            out.append(Rim(curve, y, rounded(c - .009, c + .009, d - .009, d + .009, .0089, 2),
                           [(0, .019, STEEL), (0, .024, STEEL), (-.003, .026, STEEL)], STEEL))
    return out


def bays():
    """The two window bays on the left and the locker bay on the right."""
    out = []
    for bay in quarters.SIDES[1:]:
        middle = sum(bay) / 2
        out += above(Curve(ABOVE, round_m=.03), bay, windows=[(bay[0] + .09, middle - .10), (middle + .10, bay[1] - .09)])
        out += quarters.lockers(Curve(quarters.LOCKERS, round_m=.03), bay, 4, .10, 'hinged')
    at = np.linspace(*bay, 5)
    out += above(Curve(quarters.mirrored(ABOVE), round_m=.03), bay, doors=[(a + .02, b - .02) for a, b in zip(at, at[1:])])
    out += quarters.lockers(Curve(quarters.mirrored(quarters.LOCKERS, -.58), round_m=.03), bay, 4, .10, 'hinged')
    return out


def bands():
    """The bands of thin pipes, three on the shelves, one beside the left bed and one beside the right bed."""
    from fittings import Band
    parts = []
    # The original's shelves are darker than its bands beside the beds.
    for seed, (side, bay) in enumerate(((-1, quarters.SIDES[1]), (-1, quarters.SIDES[2]), (1, quarters.SIDES[2]))):
        band = Band(lambda a, y, h, side=side: np.stack([MIDDLE + side * (5.177 - h), y, .078 + a], -1), 300 + seed)
        for a in (0, .316):
            band.rail(a, a + .014, bay[0] + .006, bay[1] - .012, .05, bolts=False)
        band.fill(.018, .312, bay[0] + .006, bay[1] - .012)
        parts += band.parts('rs_archpale', 'rs_beam')
    for seed, bay, line in ((310, quarters.SIDES[0], [(x - .85, z) for x, z in quarters.WALL]), (311, (-7.05, -4.50), [(4.99, 1.70), (4.99, -.19)])):
        curve = Curve(line, round_m=.03)
        place = quarters.height_of(curve)

        def on(a, y, h, curve=curve, place=place):
            s = np.array([place(z) for z in np.atleast_1d(.128 + a)])
            p = curve.at(s) + curve.normal(s) * (np.asarray(h) - .072)[:, None]
            return np.stack([p[:, 0], y, p[:, 1]], -1)

        band = Band(on, seed)
        for a in (.004, .288):
            band.rail(a, a + .042, bay[0] + .016, bay[1] - .016, .062)
        band.fill(.052, .282, bay[0] + .016, bay[1] - .016)
        parts += band.parts('rs_worn', 'rs_beam')
    return parts


def ceiling_shade(crown):
    """The shade on the ceiling before the wall behind the beds, as on the original. It follows the ceiling 2 mm below it."""
    a, b, c = crown[:, 0], crown[:, 1], crown[:, 2]
    n = np.cross(b - a, c - a)
    size = np.linalg.norm(n, axis=1)
    keep = (size > 1e-9) & (crown[:, :, 1].min(1) < -5.0)
    t, n = crown[keep], n[keep] / size[keep, None]
    n[n[:, 2] > 0] *= -1
    while True:      # The shade changes at the corners only, so large triangles are cut into four.
        long = np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1) > .34
        if not long.any():
            break
        p = t[long]
        m = (p + np.roll(p, -1, 1)) / 2
        four = [np.stack([p[:, 0], m[:, 0], m[:, 2]], 1), np.stack([m[:, 0], p[:, 1], m[:, 1]], 1), np.stack([m[:, 2], m[:, 1], p[:, 2]], 1), m]
        t, n = np.concatenate([t[~long], *four]), np.concatenate([n[~long], *[n[long]] * 4])
    start = -6.05 + .22 * np.maximum(abs(t[..., 0] - MIDDLE) - .8, 0)
    dark = np.clip((start - t[..., 1]) / .50, 0, 1)
    dark = .74 * dark * dark * (3 - 2 * dark)
    some = dark.max(1) > .01
    t, n, dark = t[some], n[some], dark[some]
    points = (t + n[:, None] * .002).reshape(-1, 3)
    return dict(points=points, normals=np.repeat(n, 3, 0), uv=np.stack([np.zeros(len(points)), .02 + .96 * dark.reshape(-1)], -1),
                faces=np.arange(len(points)).reshape(-1, 3))


def joints(crown):
    """A dark strip in the groove between each arch and the ceiling. `crown` has three points for each triangle of the ceiling.

    The baked light at the bottom of the groove was uneven and showed as a jagged black line.
    """
    parts = []
    a, b, c = crown[:, 0], crown[:, 1], crown[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    keep = abs(area) > 1e-9
    a, b, c, area = a[keep], b[keep], c[keep], area[keep]

    def under(x, y):
        """The height of the lowest part of the ceiling over a place."""
        u = ((b[:, 0] - x) * (c[:, 1] - y) - (b[:, 1] - y) * (c[:, 0] - x)) / area
        v = ((c[:, 0] - x) * (a[:, 1] - y) - (c[:, 1] - y) * (a[:, 0] - x)) / area
        hit = (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6)
        z = (u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2])[hit]
        return z.min() if len(z) else np.nan

    for middle, end in quarters.ARCHES:
        for way in (-1, 1):
            x = np.arange(-4.30, (3.86 if end else 3.74) + .001, .04)
            near, far = middle + way * .795, middle + way * .912
            z = np.array([under(k, middle + way * .905) for k in x])
            if np.isfinite(z).mean() < .5:
                continue
            z = np.interp(x, x[np.isfinite(z)], z[np.isfinite(z)])
            wide = np.pad(z, 7, mode='reflect', reflect_type='odd')
            z = np.median(np.lib.stride_tricks.sliding_window_view(wide, 15), 1)      # The joints between the panels do not count.
            points = np.stack([np.stack([x, np.full(len(x), y), z + up], -1) for y, up in ((near, .022), (far, .004))], 1).reshape(-1, 3)      # It ends inside the arch.
            k = np.arange(len(x) - 1)[:, None] * 2
            faces = np.concatenate([k + [0, 1, 2], k + [1, 3, 2]])
            t = points[faces[0]]
            if np.cross(t[1] - t[0], t[2] - t[0])[2] > 0:
                faces = faces[:, ::-1]
            # Its place on the light texture is wider than the strip, or it would be smaller than one block of texels.
            flat = np.stack([points[:, 0], np.tile([0, .16], len(x))], -1)
            parts.append(dict(texture='rs_baydark', lightmap='x', positions=points, normals=np.tile([0., 0, -1], (len(points), 1)), uv=points[:, :2] / 2,
                              indices=faces, own=flat))
    return parts


def cheeks(texture, shaded):
    """The side walls of the bays. They run from the arch back to the lockers and leave no gap."""
    parts = []
    # The front edge follows the round line of the arch, not the corners from which that line is made.
    line = Curve(quarters.both(quarters.ARCH), round_m=.22).q
    line = line[(line[:, 0] > MIDDLE) & (line[:, 1] < 1.80)]
    line = line[np.argsort(line[:, 1])]
    d, z = line[:, 0] - MIDDLE, line[:, 1]
    # The bay beside the left bed lies .85 m deeper. Its wall on the bed's side goes on from the wall behind the beds.
    # The last one stands between the door and the arch.
    for side, edge, way, back, start, end in ((-1, -1.95, 1, 0, 0, 6.15), (-1, 1.43, -1, 0, 0, 6.15), (-1, 3.15, 1, 0, 0, 6.15), (-1, 6.54, -1, 0, 0, 6.15),
                                              (1, 3.15, 1, 0, 0, 5.52), (1, 6.54, -1, 0, 0, 5.52), (-1, -3.67, -1, .85, 0, 6.15), (-1, -7.05, 1, .85, 5.20, 6.15),
                                              (1, 1.43, -1, None, 0, 5.29)):
        rows = np.r_[np.linspace(-1.094 if back is None else -1.14, -.18, 16), np.linspace(-.17, .46, 9), np.linspace(.48, 1.72, 20)]
        near = np.maximum(np.interp(rows, z, d) + .03, start)
        # Over the pipes they end in the wall, or they would show through the windows.
        w = np.array(ABOVE[:5])
        far = np.full(len(rows), end) if back is None else np.where(
            rows > .47, np.maximum(np.interp(rows, w[:, 1], MIDDLE - w[:, 0]) + .02 + back, near + .01), end + (.10 if back else 0))
        t = np.linspace(0, 1, 9)
        off = near[:, None] + (far - near)[:, None] * t
        up = np.repeat(rows[:, None], 9, 1)
        points = np.stack([MIDDLE + side * off, np.full_like(off, edge + way * .004), up], -1).reshape(-1, 3)
        k = (np.arange(44)[:, None] * 9 + np.arange(8)).reshape(-1)
        faces = np.concatenate([np.stack([k, k + 1, k + 10], -1), np.stack([k, k + 10, k + 9], -1)])
        c = points[faces[0]]
        if np.cross(c[1] - c[0], c[2] - c[0])[1] * way < 0:
            faces = faces[:, ::-1]
        flat = np.stack([off, up], -1).reshape(-1, 2)
        # Under the shelves the original's side walls are pale. The paint of `shaded` turns pale towards the floor (deskwall.paints).
        plain = back != 0
        parts.append(dict(texture=texture if plain else shaded, lightmap='x', positions=points, normals=np.tile([0., way, 0], (len(points), 1)),
                          uv=flat / 2 if plain else (flat + [0, 1.2]) / 4, indices=faces, own=flat))
    return parts


def slats():
    """The slats in the floor beside the beds, over a dark ground, as on the original."""
    from bedwall import DARK as GROUND, PALE as BAR, loft, sheet
    parts = []
    for x0, x1, y0, y1 in ((-5.50, -5.01, -7.04, -3.67), (-4.98, -4.50, -7.04, -3.67), (3.93, 4.33, -7.04, -4.51)):
        floor = lambda a, b, h: np.stack(np.broadcast_arrays(a, b, np.asarray(h) - 1.165), -1)
        parts.append(sheet(x0 - .02, x1 + .02, y0, y1, GROUND, floor))
        count = round((y1 - y0) / .075)
        step = (y1 - y0) / count
        bars = []
        for a in y0 + step * (np.arange(count) + .5):
            p = np.array([(x0, a - .021), (x1, a - .021), (x1, a + .021), (x0, a + .021), (x0, a - .021)])
            n = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)], float)
            bar = loft((p, n), [(0, 0), (0, .036), (-.004, .040)], BAR, floor, turns=(0,))
            bars.append(bar)
        # All slats share one place on the light texture. A place for each would be narrower than a block of its compression.
        first = np.cumsum([0] + [len(b['positions']) for b in bars])
        panel = {k: np.concatenate([b[k] for b in bars]) for k in ('positions', 'normals', 'uv')}
        parts.append(bars[0] | panel | dict(indices=np.concatenate([b['indices'] + n for b, n in zip(bars, first)]), own=panel['positions'][:, :2].copy()))
    return parts


def shell():
    """A dark shell behind all walls. Through a thin joint it shows as shade, and nobody can look out of the ship."""
    quads = []

    def wall(axis, at, a, b):
        """A plane across `axis`, from `a` to `b` on the two other axes."""
        c = np.array([(a[0], b[0]), (a[1], b[0]), (a[1], b[1]), (a[0], b[1])], float)
        quads.append(np.insert(c, axis, at, axis=1))

    def behind(y0, y1):
        """The shell behind an arch. It stays 20 cm behind the line of the walls, which is less than the depth of the window frames."""
        wall(0, -5.75, (y0 + .06, y1 - .06), (low, .47))     # Lower down the side walls of the bays stand further out.
        p = np.array(ABOVE[:5])
        way = np.gradient(p, axis=0)
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        p = np.concatenate([[(-5.75, .47)], p + .20 * np.stack([-way[:, 1], way[:, 0]], -1), [(-4.40, top)]])
        for a, b in zip(p, p[1:]):
            quads.append(np.array([(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])], float))

    top, low, left, front, back = 2.48, -1.45, -6.80, -7.62, 8.85
    # On the side of the windows the shell stays close to the walls, or it would hide the stars.
    # Over the windows it starts at the outer edge of their frames and leans into the room, so that nobody sees it through the glass.
    edge, lean = (-5.00, 1.74), (-4.40, top)
    wall(2, top, (lean[0] - .85, 5.83), (front, -3.60))
    wall(2, top, (lean[0], 5.83), (-3.65, back))
    for push, a, b in ((-.85, front, -3.60), (0, -3.65, back)):
        quads.append(np.array([(edge[0] + push, a, edge[1]), (edge[0] + push, b, edge[1]), (lean[0] + push, b, top), (lean[0] + push, a, top)], float))
    quads.append(np.array([(edge[0] - .85, -3.62, edge[1]), (edge[0], -3.62, edge[1]), (lean[0], -3.62, top), (lean[0] - .85, -3.62, top)], float))
    wall(2, low, (left, 4.90), (front, back))
    wall(1, front, (left, 5.83), (low, top))
    wall(1, back, (left, 5.83), (low, top))
    wall(0, 5.005, (front, -4.50), (low, -.18))      # The recess with the pipes between both is deeper and has a back of its own.
    wall(0, 5.005, (front, -4.50), (.49, top))
    wall(0, 5.005, (-4.55, 1.50), (1.66, top))
    wall(0, 5.005, (1.45, 3.12), (low, top))
    wall(1, 3.12, (5.0, 5.83), (low, top))
    wall(0, 5.83, (3.12, back), (low, top))
    wall(0, 5.005, (-4.505, -4.46), (low, top))
    wall(0, 5.005, (front, -7.06), (low, top))
    for middle, _ in quarters.ARCHES:                  # Behind the arches on the side of the windows.
        behind(middle - .90, middle + .90)
    behind(8.20, back)
    wall(0, left, (front, -3.60), (low, -.15))
    wall(0, -6.40, (-3.65, back), (low, -.15))
    wall(1, -3.62, (left, -5.70), (low, -.15))
    points = np.concatenate(quads)
    k = np.arange(len(quads))[:, None] * 4
    faces = np.concatenate([k + [0, 1, 2], k + [0, 2, 3]])
    normals = np.repeat([np.cross(q[1] - q[0], q[2] - q[0]) for q in quads], 4, 0)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    return [dict(texture='rs_shade', lightmap=None, glow=[1] * 3, positions=points, normals=normals, uv=np.full((len(points), 2), .5), indices=faces, own=points[:, :2])]
