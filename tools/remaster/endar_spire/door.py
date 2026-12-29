"""The door of the crew quarters (dor_lhr01). Its faces are built again from the original's measurements.

X runs across the door, Z upwards and Y through it, in the space of the model. Both sides of the door are the same."""
import numpy as np

import paint
import relief

FACE, BAND = .120, .083          # How far the two leaves and the red band between them stand out from the middle.
SLOPE, SCREEN, PALE, BEIGE, RED, RED_UP, WINE, DARK, METAL = 'rs_doorslope', 'rs_doorscreen', 'rs_doorpale', 'rs_doorbeige', 'rs_doorred', 'rs_doorredup', 'rs_doorwine', 'rs_doordark', 'rs_doormetal'
# The circles on which the original's outlines lie. Each has a middle and a radius.
LEFT_EDGE, RIGHT_EDGE = (1.717, 1.425, 2.88), (1.486, 1.425, 1.79)
SPLIT = ((-1.163, 1.750), (-.304, 1.642))      # The joint between the two halves of the band.


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# Distances to shapes. They are below zero inside.
def rect(x0, x1, z0, z1):
    f = lambda x, z: np.maximum(np.maximum(x0 - x, x - x1), np.maximum(z0 - z, z - z1))
    f.sides = (x0, x1, z0, z1)
    return f


def disc(x0, z0, r):
    return lambda x, z: np.hypot(x - x0, z - z0) - r


def beyond(a, b):
    """The side on the left of the way from `a` to `b`."""
    (ax, az), (bx, bz) = a, b
    long = np.hypot(bx - ax, bz - az)
    return lambda x, z: ((x - ax) * (bz - az) - (z - az) * (bx - ax)) / long


def both(*shapes):
    f = lambda x, z: np.max([g(x, z) for g in shapes], axis=0)
    f.sides_of = shapes
    return f


def mitres(T, f):
    """Cuts along every edge of a shape and along the lines on which two edges meet."""
    parts = getattr(f, 'sides_of', ())
    for i, a in enumerate(parts):
        T = split(T, a)
        for b in parts[:i]:
            T = split(T, lambda x, z, a=a, b=b: a(x, z) - b(x, z))
    return T


def outside(f):
    return lambda x, z: -f(x, z)


class Shape:
    """A part of the relief. `rows` has the way inwards from its outline, the height there and the paint up to the next row."""

    def __init__(self, distance, rows):
        self.f, self.rows = distance, rows
        self.at, self.high = np.array([r[0] for r in rows]), np.array([r[1] for r in rows])
        self.soft = False

    def height(self, x, z):
        d = -self.f(x, z)
        return -DEEP * smooth(d / WIDTH) if self.soft else np.interp(d, self.at, self.high)


DEEP, WIDTH = .050, .085      # The beige fields lie this deep, and their edges are this wide.


def panel(*shapes):
    """A beige field that lies 3.5 cm deep. Its edge is a wide soft slope, as on the original."""
    shape = Shape(both(*shapes), [(a, 0, SLOPE if a < WIDTH else BEIGE) for a in np.linspace(0, WIDTH, 9)])
    shape.soft = True
    return shape


def vent(x):
    return Shape(rect(x, x + .30, 1.745, 1.845), [(0, 0, PALE), (.010, .022, PALE), (.026, .022, DARK), (.030, .002, DARK)])


def red_field(x0, x1):
    return Shape(rect(x0, x1, 1.26, 1.515), [(0, 0, DARK), (.004, -.004, DARK), (.014, -.016, WINE)])


def peg(x, z):
    return Shape(rect(x - .042, x + .042, z - .017, z + .017), [(0, .0015, DARK), (.007, .0015, DARK), (.009, .020, PALE)])


def slat(z):
    shape = Shape(rect(-.205, .415, z - .010, z + .010), [(0, 0, METAL), (.004, .016, METAL)])
    shape.sunk = .018          # It stands on the ground of the grille.
    return shape


def plate(paint_name, *shapes):
    """The raised plate on the red band, with a ridge along its edge."""
    return Shape(both(*shapes), [(0, 0, WINE), (.010, .014, paint_name), (.020, .014, paint_name), (.032, .007, paint_name)])


TOP, LOW, WIDE = 1.563, 1.287, 1.157     # The heights and the size of the circles round the beige fields.


def above(z):
    return lambda x, h: z - h


def below(z):
    return lambda x, h: h - z


def leaf_outline(points):
    """The straight outer edges of a leaf."""
    return [beyond(a, b) for a, b in zip(points, points[1:])]


def ring(edge, more):
    x, z, r = edge
    return disc(x, z, r + more)


def leaves():
    """Every moving part with its outline, its height and its relief."""
    big, small = 1.160, -1.200
    right = [panel(disc(big, TOP, WIDE), above(2.09)), panel(disc(big, TOP, WIDE), above(1.61), below(1.97)),
             panel(disc(big, LOW, WIDE), below(1.15), lambda x, z: x - 1.26), panel(disc(big, LOW, WIDE), below(1.15), lambda x, z: 1.68 - x)]
    right += [vent(x) for x in (.285, .72, 1.13, 1.53)] + [red_field(a, b) for a, b in ((1.60, 1.78), (1.85, 2.03), (2.13, 2.33), (2.39, 2.57))]
    right += [Shape(rect(-.24, .45, 1.235, 1.445), [(0, 0, METAL), (.006, .008, METAL), (.020, .008, DARK), (.026, -.018, DARK)])]
    right += [Shape(rect(.605, 1.365, 1.240, 1.440), [(0, 0, METAL), (.005, .010, METAL), (.018, .010, METAL), (.022, .005, METAL)])]
    right += [slat(z) for z in np.linspace(1.280, 1.400, 5)]
    right += [peg(x, z) for x, z in ((.55, 2.76), (.55, 2.67), (2.47, 1.77), (2.47, 1.69), (1.475, 1.42), (1.475, 1.33), (2.47, 1.11), (2.47, 1.03), (.64, .14), (.64, .05))]
    inner = disc(1.717, 1.425, 3.040)
    left = [panel(field(small, TOP, 1), above(1.61), outside(inner)), panel(field(small, LOW, -1), below(1.15), outside(inner)), red_field(-2.59, -2.16)]
    left += [peg(x, z) for x, z in ((-2.47, 1.78), (-2.47, 1.69), (-2.48, 1.11), (-2.48, 1.03))]
    a, b = SPLIT
    tilt = (b[1] - a[1]) / (b[0] - a[0])
    line = lambda more: ((0, a[1] - a[0] * tilt + more), (1, a[1] + (1 - a[0]) * tilt + more))
    upper, lower = (lambda more: (lambda x, z: line(more)[0][1] + x * tilt - z)), (lambda more: (lambda x, z: z - line(more)[0][1] - x * tilt))
    sides = lambda more: (ring(LEFT_EDGE, -more), outside(ring(RIGHT_EDGE, more)), lambda x, z: x - 1.0)
    ends = above(-.047), below(2.853)
    return {
        'object01': (both(rightmost(), *leaf_outline([(1.698, -.047), (2.520, .511), (2.750, 1.403), (2.520, 2.294), (1.698, 2.853)]), *ends), FACE, right, None),
        'object04': (both(outside(disc(*LEFT_EDGE)), *leaf_outline([(-1.698, 2.853), (-2.520, 2.294), (-2.750, 1.403), (-2.520, .511), (-1.698, -.047)]), *ends), FACE, left, None),
        'object02': (both(*sides(-.015), upper(.002), ends[1]), BAND, [plate(RED_UP, *sides(.125), upper(.125), below(2.69))], upper(.050)),
        'object03': (both(*sides(-.015), lower(-.002), ends[0]), BAND, [plate(RED, *sides(.125), lower(-.125), above(.135))], lower(-.050)),
    }


def rightmost():
    """The right leaf lies inside the right circle or to the right of its middle."""
    f = disc(*RIGHT_EDGE)
    return lambda x, z: np.where(x < RIGHT_EDGE[0], f(x, z), -1.0)


def field(x0, z0, way):
    """The left leaf's fields follow a circle on their left. From its top on, the edge runs on level."""
    return lambda x, z: np.where(x < x0, np.hypot(x - x0, z - z0) - WIDE, way * (z - z0) - WIDE)


def split(T, f, level=0.0):
    """Cuts all triangles along the line where `f` has the value `level`."""
    g = f(T[..., 0], T[..., 1]) - level
    g = np.where(abs(g) < 2e-6, 0, g)
    cut = (g > 0).any(1) & (g < 0).any(1)
    if not cut.any():
        return T
    out, t, g = [T[~cut]], T[cut], g[cut]
    lone = np.where(((g > 0).sum(1) == 1)[:, None], g > 0, g < 0)
    first = np.argmax(np.where((lone.sum(1) == 1)[:, None], lone, g > 0), 1)
    order = (first[:, None] + np.arange(3)) % 3
    row = np.arange(len(t))[:, None]
    t, g = t[row, order], g[row, order]

    def root(p, q, gp, gq):
        """The place between two points where the line passes. The order of the two does not matter."""
        swap = (p[:, 0] > q[:, 0]) | ((p[:, 0] == q[:, 0]) & (p[:, 1] > q[:, 1]))
        a, b, ga = np.where(swap[:, None], q, p), np.where(swap[:, None], p, q), np.where(swap, gq, gp)
        lo, hi = np.zeros(len(p)), np.ones(len(p))
        for _ in range(30):
            m = (lo + hi) / 2
            at = a + (b - a) * m[:, None]
            same = (f(at[:, 0], at[:, 1]) - level > 0) == (ga > 0)
            lo, hi = np.where(same, m, lo), np.where(same, hi, m)
        return a + (b - a) * ((lo + hi) / 2)[:, None]

    A, B, C = t[:, 0], t[:, 1], t[:, 2]
    on_b, on_c = g[:, 1] == 0, g[:, 2] == 0
    P = np.where(on_b[:, None], B, root(A, B, g[:, 0], np.where(on_b, -g[:, 0], g[:, 1])))
    Q_ = np.where(on_c[:, None], C, root(A, C, g[:, 0], np.where(on_c, -g[:, 0], g[:, 2])))
    for tri in ((A, P, Q_), (P, B, C), (P, C, Q_)):
        out.append(np.stack(tri, 1))
    T = np.concatenate(out)
    area = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 2, 0] - T[:, 0, 0]) * (T[:, 1, 1] - T[:, 0, 1])
    return T[abs(area) > 1e-10]


def pieces(T, height, kind, slope=None):
    """The faces of a relief for both sides of the door, and the edge round them."""
    out = []
    points, index = np.unique(T.reshape(-1, 2).round(6), axis=0, return_inverse=True)
    F = index.reshape(-1, 3)
    good = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    F, kind = F[good], kind[good]
    x, z = points.T
    y, e = height(x, z), 1e-4
    # Each corner looks at the slope a little way inside its own triangle, so that a hard edge stays hard.
    corner = points[F]
    way_in = corner.mean(1)[:, None] - corner
    far = np.linalg.norm(way_in, axis=-1, keepdims=True)
    cx, cz = np.moveaxis(corner + way_in * np.minimum(.5, 4e-4 / np.maximum(far, 1e-9)), -1, 0)
    n = np.stack([(height(cx - e, cz) - height(cx + e, cz)) / (2 * e), np.ones(cx.shape), (height(cx, cz - e) - height(cx, cz + e)) / (2 * e)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    for way in (-1, 1):
        for texture in dict.fromkeys(kind):
            k = kind == texture
            uv = slope(cx[k], cz[k]).reshape(-1, 2) if texture == SLOPE else points[F[k].reshape(-1)] / 2
            used, faces = np.unique(np.c_[F[k].reshape(-1), n[k].reshape(-1, 3).round(2), uv.round(2)], axis=0, return_index=True, return_inverse=True)[1:]
            i = F[k].reshape(-1)[used]
            out.append(turned(texture, np.stack([x, y, z], -1)[i], n[k].reshape(-1, 3)[used], uv[used], faces.reshape(-1, 3), way))
    edges = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    edge, count = np.unique(edges, axis=0, return_counts=True)
    return out, points, y, edge[count == 1]


def turned(texture, P, N, uv, faces, way):
    """One surface. `way` is -1 for the side with the lower Y."""
    P, N = P * [1, way, 1], N * [1, way, 1]
    c = P[faces]
    turn = (np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]) * N[faces].mean(1)).sum(1) < 0
    P, N, uv, faces = relief.slim(P, N, uv, np.where(turn[:, None], faces[:, ::-1], faces))
    return dict(texture=texture, positions=P, normals=N, uv=uv, indices=faces, lightmap=None)


def triangles(x, z):
    p = np.stack(np.meshgrid(x, z, indexing='ij'), -1)
    return np.concatenate([np.stack([p[:-1, :-1], p[1:, :-1], p[1:, 1:]], 2).reshape(-1, 3, 2), np.stack([p[:-1, :-1], p[1:, 1:], p[:-1, 1:]], 2).reshape(-1, 3, 2)])


def paint_of(shapes, middle, kind):
    for shape in shapes:
        deep = -shape.f(*middle.T)
        for a, _, texture in shape.rows:
            kind[deep > a] = texture
    return kind


def surfaces(name, step=.08, shapes=None):
    """The surfaces of one moving part, for both sides of the door, and the height of its relief."""
    outline, face, shapes, strip = (shapes or leaves())[name]
    large, small = [s for s in shapes if not hasattr(s.f, 'sides')], [s for s in shapes if hasattr(s.f, 'sides')]
    rim = np.array([0, .006, .012])
    T = triangles(np.arange(-2.80, 2.80, step), np.arange(-.10, 2.95, step))
    T = mitres(T[(outline(T[..., 0], T[..., 1]) < step).any(1)], outline)
    for a in rim:
        T = split(T, outline, -a)
    T = T[outline(*T.mean(1).T) < 0]
    for shape in large:
        T = mitres(T, shape.f)
        for a in shape.at:
            T = split(T, shape.f, -a)
    if strip:
        T = split(split(T, strip), strip, -.004)
    for shape in small:            # A part that goes inwards needs a hole.
        if shape.high.min() < 0:
            T = mitres(T, both(*edges_of(shape)))
            T = T[shape.f(*T.mean(1).T) > 0]
    T = T[outline(*T.mean(1).T) < 0]

    def height(x, z):
        h = face - .012 * (1 - np.interp(-outline(x, z), rim, [0, .75, 1]))
        for shape in large:
            h = h + shape.height(x, z)
        if strip:
            h = h + .006 * smooth(np.clip(strip(x, z) / .004 + 1, 0, 1))
        return h

    middle = T.mean(1)
    kind = np.full(len(T), WINE if strip else PALE, dtype=object)
    if strip:
        kind[strip(*middle.T) > -.004] = PALE
    def slope(x, z):
        """The place on the picture of a soft edge. U runs down the slope, and V tells whether it lies at the top or at the bottom."""
        deep, up = np.zeros(x.shape), np.zeros(x.shape)
        for shape in large:
            if shape.soft:
                d = -shape.f(x, z)
                on = d > -1e-4
                deep = np.where(on, d / WIDTH, deep)
                up = np.where(on, (shape.f(x, z + 1e-4) - shape.f(x, z - 1e-4)) / 2e-4, up)
        return np.stack([.02 + .96 * np.clip(deep, 0, 1), .5 + .48 * np.clip(up, -1, 1)], -1)

    out, points, y, edge = pieces(T, height, paint_of(large, middle, kind), slope)
    if name == 'object04':         # The picture on the small orange screen.
        for way in (-1, 1):
            P = np.array([[x, .1295, z] for x, z in ((-1.440, 1.297), (-1.262, 1.297), (-1.262, 1.403), (-1.440, 1.403))])
            out.append(turned(SCREEN, P, np.tile([0., 1, 0], (4, 1)), np.array([[0., 0], [1, 0], [1, 1], [0, 1]]), np.array([[0, 1, 2], [0, 2, 3]]), way))
    for shape in small:
        x0, x1, z0, z1 = shape.f.sides
        T = triangles(np.sort(np.r_[x0 + shape.at, x1 - shape.at]), np.sort(np.r_[z0 + shape.at, z1 - shape.at]))
        base = float(height(np.array([(x0 + x1) / 2]), np.array([(z0 + z1) / 2]))[0]) - getattr(shape, 'sunk', 0)
        more, _, _, _ = pieces(T, lambda x, z: base + shape.height(x, z), paint_of([shape], T.mean(1), np.full(len(T), PALE, dtype=object)))
        out += more
    # The narrow side of the part. It can be seen while the door opens.
    a, b, m = points[edge[:, 0]], points[edge[:, 1]], points[edge].mean(1)
    on = abs(outline(*m.T)) < .004
    a, b, m, edge = a[on], b[on], m[on], edge[on]
    side = np.stack([b[:, 1] - a[:, 1], a[:, 0] - b[:, 0]], -1)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    side *= np.where(outline(*(m + side * 1e-3).T) > outline(*(m - side * 1e-3).T), 1, -1)[:, None]
    zero = np.zeros(len(m))
    P = np.stack([np.c_[a[:, 0], y[edge[:, 0]], a[:, 1]], np.c_[b[:, 0], y[edge[:, 1]], b[:, 1]], np.c_[b[:, 0], zero, b[:, 1]], np.c_[a[:, 0], zero, a[:, 1]]], 1).reshape(-1, 3)
    k = np.arange(len(m))[:, None] * 4
    faces, normal = np.concatenate([k + [0, 1, 2], k + [0, 2, 3]]), np.repeat(np.c_[side[:, 0], zero, side[:, 1]], 4, 0)
    return joined(out + [turned(DARK if strip else METAL, P, normal, np.stack([P[:, 0] + P[:, 1], P[:, 2]], -1) / 2, faces, way) for way in (-1, 1)]), height


def edges_of(shape):
    x0, x1, z0, z1 = shape.f.sides
    return lambda x, z: x0 - x, lambda x, z: x - x1, lambda x, z: z0 - z, lambda x, z: z - z1


def joined(parts):
    """One surface for each paint."""
    out = []
    for texture in dict.fromkeys(p['texture'] for p in parts):
        same = [p for p in parts if p['texture'] == texture]
        first = np.cumsum([0] + [len(p['positions']) for p in same])
        out.append(dict(texture=texture, lightmap=None, indices=np.concatenate([p['indices'] + n for p, n in zip(same, first)]),
                        **{k: np.concatenate([p[k] for p in same]) for k in ('positions', 'normals', 'uv')}))
    return out


LIGHT = {PALE: (.735, .745, .735), BEIGE: (.67, .668, .635)}


def paints(folder):
    paint.enamel(folder, PALE, LIGHT[PALE], 91, stains=.45)
    paint.enamel(folder, BEIGE, LIGHT[BEIGE], 92, stains=.55)
    paint.enamel(folder, RED, (.68, .325, .345), 93, stains=.35)
    paint.enamel(folder, RED_UP, (.62, .29, .31), 93, stains=.35)
    paint.enamel(folder, WINE, (.54, .215, .245), 94, stains=.35)
    paint.enamel(folder, DARK, (.075, .077, .082), 95, stains=.3)
    paint.enamel(folder, METAL, (.70, .72, .73), 96, stains=.4)
    # The soft edges. The one under a rail lies in its shade, and the one over a rail catches the light.
    side = 256
    deep, up = np.meshgrid((np.arange(side) + .5) / side, 2 * (np.arange(side) + .5) / side - 1)
    body = np.asarray(LIGHT[PALE]) + (np.asarray(LIGHT[BEIGE]) - LIGHT[PALE]) * smooth(deep)[..., None]
    hill = np.sin(np.pi * deep) ** 2
    paint.tile(folder, SLOPE, (.085, 2), np.clip(body * (1 - .42 * hill * np.clip(up, 0, 1) - .10 * hill * (1 - abs(up)) + .10 * hill * np.clip(-up, 0, 1))[..., None], 0, 1), 0 * deep, .62)
    x, z = np.meshgrid((np.arange(side) + .5) / side * .178 - .089, (np.arange(side) + .5) / side * .106 - .053)
    far, turn = np.hypot(x, z), np.arctan2(z, x)
    sign = (abs(far - .021) < .0045) | (far < .008) | ((abs(far - .034) < .007) & (abs(np.cos(turn)) > .72)) | ((abs(x) < .004) & (far < .040) & (far > .021))
    edge = np.minimum(.089 - abs(x), .053 - abs(z))
    glow = np.where(sign[..., None], (1.0, .86, .12), (.95, .50, .05)) * np.where(edge < .006, .35, 1)[..., None]
    paint.tga(f'{folder}/{SCREEN}.tga', glow)
