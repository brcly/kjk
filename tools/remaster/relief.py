"""Shapes with real depth, made from a grid that follows a curve.

A `Relief` is a grid over `s`, the way along the curve, and `v`, the way across
it, both in metres. A function gives each place its height over the curve, so
one grid can hold covers, grooves, lamp channels and openings. Another function
gives each cell its material.
"""
import numpy as np


def ramp(x, start, end):
    """0 before `start`, 1 after `end`, with a round shape between them."""
    t = np.clip((np.asarray(x, float) - start) / (end - start), 0, 1)
    return t * t * (3 - 2 * t)


def box(x, low, high, edge):
    """1 between `low` and `high`, falling to 0 over `edge` metres outside."""
    return ramp(x, low - edge, low) * (1 - ramp(x, high, high + edge))


def lines(low, high, step, *edges, detail=4):
    """Grid lines at most `step` apart, with `detail` cells over each (start, end) in `edges`."""
    marks = {round(low, 5), round(high, 5)}
    for a, b in edges:
        marks |= {round(float(x), 5) for x in np.linspace(a, b, detail + 1) if low < x < high}
    marks = sorted(marks)
    out = [marks[0]]
    for a, b in zip(marks, marks[1:]):
        if b - a > 2e-4:
            out += list(np.linspace(a, b, int(np.ceil((b - a) / step)) + 1)[1:])
    return np.array(out)


class Curve:
    """A smooth line through points in the plane of X and Z, drawn at a fixed Y."""

    def __init__(self, points, round_m=0.0, step=0.005):
        p = np.asarray(points, float)
        way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        s = np.linspace(0, way[-1], int(way[-1] / step) + 1)
        q = np.stack([np.interp(s, way, p[:, k]) for k in (0, 1)], 1)
        if round_m:
            n = int(4 * round_m / step)
            # Mirroring the ends keeps the first and the last point in place.
            q = np.concatenate([2 * q[0] - q[n:0:-1], q, 2 * q[-1] - q[-2:-n - 2:-1]])
            w = np.exp(-0.5 * (np.arange(-n, n + 1) * step / round_m) ** 2)
            q = np.stack([np.convolve(q[:, k], w / w.sum(), 'valid') for k in (0, 1)], 1)
        self.q, self.s = q, np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        t = np.gradient(q, self.s, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        self.inside = np.stack([t[:, 1], -t[:, 0]], 1)
        self.length = self.s[-1]

    def at(self, s):
        return np.stack([np.interp(s, self.s, self.q[:, k]) for k in (0, 1)], -1)

    def normal(self, s):
        n = np.stack([np.interp(s, self.s, self.inside[:, k]) for k in (0, 1)], -1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def where(self, test):
        """The first and the last `s` at which `test(x, z)` holds."""
        found = self.s[test(self.q[:, 0], self.q[:, 1])]
        return found[0], found[-1]


class Grid:
    """Points in rows. `flat` gives each point its place on the unrolled surface, in metres."""

    def __init__(self, points, flat, material, inward):
        """`inward` points to the side from which the surface is seen. `material` has a number for each cell."""
        self.points, self.material = points, material
        self.low = flat.reshape(-1, 2).min(0)      # Where the surface begins on the unrolled wall.
        self.uvs = None                            # Places on a picture of its own, for a strip of soft shadow.
        self.host = None                           # Another surface whose place on the light texture this one shares.
        self.flat = flat - self.low
        self.size = tuple(self.flat.reshape(-1, 2).max(0))
        a, b = points[1:] - points[:-1], points[:, 1:] - points[:, :-1]
        # Every corner takes the mean of its four cells by their size, so a large flat cover stays flat.
        face = np.cross((b[:-1] + b[1:]) / 2, (a[:, :-1] + a[:, 1:]) / 2)
        total = np.zeros_like(points)
        n, m = points.shape[:2]
        for i in (0, 1):
            for j in (0, 1):
                total[i:n - 1 + i, j:m - 1 + j] += face
        if np.allclose(points[0], points[-1]):      # The first and the last row are the same line.
            total[0] = total[-1] = total[0] + total[-1]
        inward = np.broadcast_to(inward, points.shape)
        self.flip = np.sum(total * inward) < 0
        if self.flip:
            total = -total
        length = np.linalg.norm(total, axis=-1, keepdims=True)
        self.normals = np.where(length > 1e-12, total / np.maximum(length, 1e-12), inward)

    def mesh(self, material, place, tile_m=2.0, uv=None):
        """The cells of one material. `place` maps metres on the surface to the light texture."""
        i, j = np.nonzero(self.material == material)
        if not len(i):
            return None
        m = self.points.shape[1]
        k = i * m + j
        faces = np.stack([k, k + 1, k + m, k + 1, k + m + 1, k + m], -1).reshape(-1, 3)
        if self.flip:
            faces = faces[:, ::-1]
        corners = self.points.reshape(-1, 3)[faces]
        size = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
        used, faces = np.unique(faces[size > 1e-10], return_inverse=True)
        S, V = self.flat.reshape(-1, 2)[used].T
        if self.uvs is not None:
            uv = lambda s, v: self.uvs.reshape(-1, 2)[used]
        return dict(points=self.points.reshape(-1, 3)[used], normals=self.normals.reshape(-1, 3)[used],
                    uv=np.stack([S, V], -1) / tile_m if uv is None else uv(S, V),
                    uv2=place(S, V) if place else None, faces=faces.reshape(-1, 3))


class Relief(Grid):
    def __init__(self, curve, y, s, v, height, material):
        """`height(s, v)` is in metres towards the inside. `material(s, v)` gives a number for each cell."""
        S, V = np.meshgrid(s, v, indexing='ij')
        D = height(S, V)
        at, n = curve.at(s)[:, None], curve.normal(s)[:, None]
        on = at + n * D[..., None]
        # The way over the surface, so that a steep side gets its share of a picture.
        ways = (np.r_[0, np.cumsum(np.sqrt(np.diff(s) ** 2 + (np.diff(D, axis=0) ** 2).max(1)))],
                np.r_[0, np.cumsum(np.sqrt(np.diff(v) ** 2 + (np.diff(D, axis=1) ** 2).max(0)))])
        super().__init__(np.stack([on[..., 0], y + V, on[..., 1]], -1), np.stack(np.meshgrid(*ways, indexing='ij'), -1),
                         material((S[1:, 1:] + S[:-1, :-1]) / 2, (V[1:, 1:] + V[:-1, :-1]) / 2),
                         np.stack([n[..., 0], np.zeros_like(n[..., 0]), n[..., 1]], -1))
        self.low = np.array([s[0], v[0]])


def rounded(s0, s1, v0, v1, radius, detail=6, step=.08):
    """The outline of a rectangle with round corners, as points and the directions away from it.

    `radius` is one number, or four for the corners (s1, v1), (s0, v1), (s0, v0) and (s1, v0).
    """
    radius = np.broadcast_to(radius, 4)
    points, away = [], []
    for k, (r, s, v, ks, kv) in enumerate(zip(radius, (s1, s0, s0, s1), (v1, v1, v0, v0), (-1, 1, 1, -1), (-1, -1, 1, 1))):
        turn = np.linspace(0, np.pi / 2, detail + 1) + k * np.pi / 2
        n = np.stack([np.cos(turn), np.sin(turn)], -1)
        points.append(np.array([s + ks * r, v + kv * r]) + r * n)
        away.append(n)
    points, away = np.concatenate(points), np.concatenate(away)
    # Straight sides get more points, so that they can follow the curve of a wall.
    p, n = [], []
    for a, b, c, d in zip(points, np.roll(points, -1, 0), away, np.roll(away, -1, 0)):
        k = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        for x in range(k):
            p.append(a + (b - a) * x / k)
            q = c + (d - c) * x / k
            n.append(q / np.linalg.norm(q))
    return np.array(p + p[:1]), np.array(n + n[:1])


class Rim(Grid):
    """A profile that runs round an outline on a curved wall, such as a window frame or the edge of a door."""

    def __init__(self, curve, y, outline, profile, fill=None, rings=5):
        """`profile` has (metres away from the outline, height, material of the cell that follows).

        With `fill`, the last height is closed by a flat field of that material. More `rings` make it follow a curved wall more closely.
        """
        p, n = outline
        way = np.r_[0, np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(profile, profile[1:])])]
        on = [p + n * o for o, _, _ in profile]
        # Steep sides are unrolled, so that no two places share a spot on the light texture.
        flat = [on[-1] + n * (way[-1] - w) for w in way]
        high, kinds = [d for _, d, _ in profile], [k for *_, k in profile[:-1]]
        if fill is not None:
            middle = (p.min(0) + p.max(0)) / 2
            for size in np.linspace(1, 0, rings + 1)[1:]:
                # The field shrinks to a line and not to a point if the outline is long.
                half = (on[-1].max(0) - on[-1].min(0)) / 2
                core = np.clip(on[-1] - middle, -(half - half.min()), half - half.min())
                on.append(middle + core + (on[len(profile) - 1] - middle - core) * size)
                flat.append(on[-1])
                high.append(high[-1])
                kinds.append(fill)
        on, D = np.array(on).transpose(1, 0, 2), np.array(high)[None]
        out = curve.normal(on[..., 0])
        at = curve.at(on[..., 0]) + out * D[..., None]
        super().__init__(np.stack([at[..., 0], y + on[..., 1], at[..., 1]], -1), np.array(flat).transpose(1, 0, 2),
                         np.broadcast_to(np.array(kinds), (len(p) - 1, len(kinds))),
                         np.stack([out[..., 0], np.zeros_like(out[..., 0]), out[..., 1]], -1))


def tube(line, radius, kind, detail=14):
    """A pipe along points in the room. `radius` is one number, or one for each point."""
    line = np.asarray(line, float)
    way = np.gradient(line, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    up = np.array([0, 0, 1.]) if abs(way[0, 2]) < .9 else np.array([1., 0, 0])
    side = np.cross(way, up)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, way)
    turn = np.linspace(0, 2 * np.pi, detail + 1)[:, None, None]
    out = np.cos(turn) * side + np.sin(turn) * up
    radius = np.broadcast_to(radius, len(line))
    along = np.r_[0, np.cumsum(np.hypot(np.linalg.norm(np.diff(line, axis=0), axis=1), np.diff(radius)))]
    flat = np.stack(np.broadcast_arrays(turn[..., 0] * radius.max(), along), -1)
    return Grid(line + out * radius[:, None], flat, np.full((detail, len(line) - 1), kind), out)


def layout(sizes, gap_m=0.06):
    """Places rectangles, given in metres, below each other on one square light texture.

    Returns for each a function that maps metres on its surface to the texture.
    """
    side = max(max(w for w, _ in sizes) + 2 * gap_m, np.sqrt(sum((w + gap_m) * (h + gap_m) for w, h in sizes)))
    while True:
        x = y = gap_m
        row, spots = 0, []
        for n in sorted(range(len(sizes)), key=lambda n: -sizes[n][1]):
            w, h = sizes[n]
            if x + w + gap_m > side:
                x, y, row = gap_m, y + row + gap_m, 0
            spots.append((n, x, y))
            x, row = x + w + gap_m, max(row, h)
        if y + row + gap_m <= side:
            break
        side *= 1.02
    spots = {n: (x, y) for n, x, y in spots}
    return [lambda s, v, at=spots[n]: np.stack([(s + at[0]) / side, (v + at[1]) / side], -1) for n in range(len(sizes))]


def slim(points, normals, uv, faces, error_m=.0002):
    """Joins triangles that lie flat side by side. No point moves more than `error_m`, and all edges stay."""
    import ctypes as C
    import meshoptimizer as mo
    import meshoptimizer.simplifier as ms
    U, F, Z = C.POINTER(C.c_uint), C.POINTER(C.c_float), C.c_size_t      # The binding does not declare these itself.
    call = ms.lib.meshopt_simplifyWithAttributes
    call.argtypes, call.restype = [U, U, Z, F, Z, Z, F, Z, F, Z, C.POINTER(C.c_ubyte), Z, C.c_float, C.c_uint, F], Z
    f = np.ascontiguousarray(np.asarray(faces).reshape(-1), 'u4')
    p, a = np.ascontiguousarray(points, 'f4'), np.ascontiguousarray(np.concatenate([normals, uv], 1), 'f4')
    out = np.zeros(len(f), 'u4')
    count = mo.simplify_with_attributes(out, f, p, a, np.array([.004] * 3 + [.05] * 2, 'f4'), target_index_count=0, target_error=error_m,
                                        result_error=np.zeros(1, 'f4'), options=mo.SIMPLIFY_LOCK_BORDER | mo.SIMPLIFY_ERROR_ABSOLUTE)
    used, faces = np.unique(out[:count], return_inverse=True)
    return np.asarray(points)[used], np.asarray(normals)[used], np.asarray(uv)[used], faces.reshape(-1, 3)
