"""Shapes for ships and machines: hull plates, chamfered blocks, turned parts, pipes and louvres.

Every edge is a narrow chamfer whose normals run from one face to the next, so it catches the light like a rounded edge. Lengths are metres.
"""
import numpy as np

TILE = 1.6


def unit(v):
    v = np.asarray(v, 'f8')
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smooth_curve(at, values, where):
    """A curve through `values` that never overshoots them."""
    at, values, where = np.asarray(at, 'f8'), np.asarray(values, 'f8'), np.asarray(where, 'f8')
    step = np.diff(at)
    shape = (-1,) + (1,) * (values.ndim - 1)
    rise = np.diff(values, axis=0) / step.reshape(shape)
    slope = np.concatenate([rise[:1], np.where(rise[:-1] * rise[1:] > 0, 2 * rise[:-1] * rise[1:]
                                               / np.where(rise[:-1] + rise[1:] == 0, 1, rise[:-1] + rise[1:]), 0),
                            rise[-1:]])
    i = np.clip(np.searchsorted(at, where, 'right') - 1, 0, len(step) - 1)
    h = step[i].reshape(shape)
    t = ((where - at[i]) / step[i]).reshape(shape)
    return ((1 + 2 * t) * (1 - t) ** 2 * values[i] + t * (1 - t) ** 2 * h * slope[i]
            + t * t * (3 - 2 * t) * values[i + 1] + t * t * (t - 1) * h * slope[i + 1])


def sheet(first, second, count=2):
    """A grid between two lines of points."""
    return np.stack([np.asarray(first, 'f8') * (1 - t) + np.asarray(second, 'f8') * t
                     for t in np.linspace(0, 1, count)])


def tightened(grid, by):
    """Move a grid's border inwards by a distance."""
    grid = grid.copy()
    for _ in range(2):
        a, b = unit(grid[1] - grid[0]), unit(grid[-2] - grid[-1])
        grid[0] += a * by
        grid[-1] += b * by
        grid = grid.swapaxes(0, 1)
    return grid


class Kit:
    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)
        self.parts = {}

    def add(self, skin, points, normals, faces, uv=None):
        """Takes any winding: each triangle is turned to face its normals."""
        points, normals = np.asarray(points, 'f8').reshape(-1, 3), unit(np.asarray(normals, 'f8').reshape(-1, 3))
        faces = np.asarray(faces, 'i8').reshape(-1, 3)
        if uv is None:
            uv = self.boxed(points, normals)
        corner = points[faces]
        flat = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
        good = np.linalg.norm(flat, axis=1) > 1e-10
        back = (flat * normals[faces].sum(1)).sum(1) < 0
        faces = np.where(back[:, None], faces[:, ::-1], faces)[good]
        self.parts.setdefault(skin, []).append((points, normals, np.asarray(uv, 'f8').reshape(-1, 2), faces))

    def boxed(self, points, normals):
        """Texture places from the side that the part faces most. Each part
        starts elsewhere in the texture, so that no stain repeats."""
        axis = np.abs(normals).sum(0).argmax()
        flat = points[:, {0: [1, 2], 1: [0, 2], 2: [0, 1]}[axis]]
        return flat / TILE + self.rng.uniform(0, 1, 2)

    def grid(self, skin, grid, normals, uv=None):
        rows, columns = grid.shape[:2]
        at = np.arange(rows * columns).reshape(rows, columns)
        a, b, c, d = at[:-1, :-1], at[:-1, 1:], at[1:, 1:], at[1:, :-1]
        faces = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
        self.add(skin, grid, normals, faces, uv)

    def facing(self, grid, out):
        """Smooth normals of a grid, turned towards `out`."""
        normals = np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1))
        size = np.linalg.norm(normals, axis=-1)
        mean = unit(normals.sum((0, 1)))
        normals[size < 1e-9] = mean
        normals = unit(normals)
        return normals if (mean * out).sum() > 0 else -normals

    def plate(self, skin, grid, out, gap=.005, bevel=.006, thick=.022, edge=None):
        """A hull plate on a grid of points, with a chamfer and thin sides."""
        edge = edge or skin + '_edge'
        out = np.asarray(out, 'f8')
        outer = tightened(np.asarray(grid, 'f8'), gap)
        inner = tightened(outer, bevel)
        normals = self.facing(inner, out)
        self.grid(skin, inner, normals)
        loop = lambda g: np.concatenate([g[0, :-1], g[:-1, -1], g[-1, :0:-1], g[:0:-1, 0]])
        a, b, up = loop(inner), loop(outer), loop(normals)
        side = unit(b - a)
        down = b - up * thick
        b = b - up * bevel * .7
        close = lambda v: np.concatenate([v, v[:1]])
        self.grid(edge, np.stack([close(a), close(b)]), np.stack([close(up), close(unit(up * .5 + side))]))
        self.grid('eh_dark', np.stack([close(b), close(down)]), np.stack([close(side)] * 2))

    def block(self, skin, low, high, bevel=.008, turn=None, middle=None, edge=None):
        """A chamfered box. `turn` is a 3 by 3 matrix about `middle`."""
        low, high = np.minimum(low, high).astype('f8'), np.maximum(low, high).astype('f8')
        bevel = min(bevel, (high - low).min() * .45)
        points, normals, name = [], [], {}
        signs = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        for sign in signs:
            corner = np.where(sign, high, low)
            step = np.where(sign, -bevel, bevel)
            for axis in range(3):
                move = step.copy()
                move[axis] = 0
                name[sign, axis] = len(points)
                points.append(corner + move)
                normals.append(np.eye(3)[axis] * (1 if sign[axis] else -1))
        points, normals = np.array(points), np.array(normals)
        if turn is not None:
            middle = (low + high) / 2 if middle is None else np.asarray(middle)
            points, normals = (points - middle) @ np.asarray(turn).T + middle, normals @ np.asarray(turn).T
        flat, soft = [], []
        flip = lambda sign, axis: tuple(1 - s if i == axis else s for i, s in enumerate(sign))
        for axis in range(3):
            j, k = [i for i in range(3) if i != axis]
            for sign in signs:
                if sign[j] == sign[k] == 0:
                    ring = [sign, flip(sign, j), flip(flip(sign, j), k), flip(sign, k)]
                    a, b, c, d = (name[s, axis] for s in ring)
                    flat.append([a, b, c, d])
            for sign in signs:
                if sign[axis] == 0:
                    other = flip(sign, axis)
                    a, b, c, d = name[sign, j], name[sign, k], name[other, k], name[other, j]
                    soft += [[a, b, c], [a, c, d]]
        soft += [[name[sign, 0], name[sign, 1], name[sign, 2]] for sign in signs]
        for quad in flat:
            self.add(skin, points[quad], normals[quad], [[0, 1, 2], [0, 2, 3]])
        self.add(edge or skin, points, normals, soft)

    def turned(self, skin, profile, start, axis, sides=32, sharp=.82):
        """A part turned on a lathe. `profile` holds pairs of the distance
        along `axis` and the radius. The outside lies to the left of it."""
        profile = np.asarray(profile, 'f8')
        axis = unit(axis)
        first = unit(np.cross(axis, [.31, .17, .93] if abs(axis[2]) < .9 else [1, 0, 0]))
        second = np.cross(axis, first)
        turn = np.linspace(0, 2 * np.pi, sides + 1)
        ring = first * np.cos(turn)[:, None] + second * np.sin(turn)[:, None]
        run = np.diff(profile, axis=0)
        flat = unit(np.stack([-run[:, 1], run[:, 0]], 1))
        travelled = np.concatenate([[0], np.cumsum(np.linalg.norm(run, axis=1))])
        offset = self.rng.uniform(0, 1, 2)
        for index in range(len(run)):
            ends = [flat[index], flat[index]]
            if index and (flat[index - 1] * flat[index]).sum() > sharp:
                ends[0] = unit(flat[index - 1] + flat[index])
            if index + 1 < len(run) and (flat[index + 1] * flat[index]).sum() > sharp:
                ends[1] = unit(flat[index + 1] + flat[index])
            grid, normals, uv = [], [], []
            for end, n in zip((index, index + 1), ends):
                t, r = profile[end]
                grid.append(np.asarray(start) + axis * t + ring * r)
                normals.append(axis * n[0] + ring * n[1])
                around = turn * max(profile[:, 1].max(), .02) / TILE
                uv.append(np.stack([around + offset[0], np.full(sides + 1, travelled[end] / TILE + offset[1])], 1))
            self.grid(skin, np.array(grid), np.array(normals), np.array(uv))

    def pipe(self, skin, path, radius, sides=10, steps=6):
        """A round pipe along a smooth path."""
        path = np.asarray(path, 'f8')
        if len(path) > 2:
            at = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
            path = smooth_curve(at, path, np.linspace(0, at[-1], (len(path) - 1) * steps + 1))
        along = unit(np.gradient(path, axis=0))
        first = unit(np.cross(along, [.31, .17, .93]))
        second = np.cross(along, first)
        turn = np.linspace(0, 2 * np.pi, sides + 1)
        out = first[:, None] * np.cos(turn)[None, :, None] + second[:, None] * np.sin(turn)[None, :, None]
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        uv = np.stack(np.broadcast_arrays(turn[None] * radius / TILE, far[:, None] / TILE), -1)
        self.grid(skin, path[:, None] + out * radius, out, uv + self.rng.uniform(0, 1, 2))
        for end, way in ((0, -1), (-1, 1)):
            rim = path[end] + out[end] * radius
            points = np.concatenate([[path[end]], rim])
            self.add(skin, points, np.tile(along[end] * way, (len(points), 1)),
                     [[0, i, i + 1] for i in range(1, sides + 1)])

    def bolts(self, skin, places, out, radius=.009):
        for place in places:
            self.turned(skin, [(-.002, radius), (.004, radius), (.006, radius * .7), (.006, 0)], place, out, 6)

    def merge(self, other):
        for skin, parts in other.parts.items():
            self.parts.setdefault(skin, []).extend(parts)
        return self

    def surfaces(self, glow={}):
        """The parts joined by material, as the entries of a room file."""
        out = []
        for skin, parts in sorted(self.parts.items()):
            starts = np.cumsum([0] + [len(p[0]) for p in parts])
            columns = [np.concatenate([p[i] for p in parts]).round(5) for i in range(3)]
            surface = dict(texture=skin, positions=columns[0].tolist(), normals=columns[1].tolist(), uv=columns[2].tolist(),
                           indices=np.concatenate([p[3] + s for p, s in zip(parts, starts)]).ravel().tolist())
            if skin in glow:
                surface['glow'] = list(glow[skin])
            out.append(surface)
        return out


def tilt(degrees, axis):
    """A turn about one of the axes."""
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    i, j = [(1, 2), (2, 0), (0, 1)][axis]
    out = np.eye(3)
    out[i, i] = out[j, j] = c
    out[i, j], out[j, i] = -s, s
    return out


def moved(kit, turn, place):
    """The kit's parts, turned by a matrix and then moved."""
    turn, place = np.asarray(turn, 'f8'), np.asarray(place, 'f8')
    flip = np.linalg.det(turn) < 0
    for skin, parts in kit.parts.items():
        kit.parts[skin] = [(p @ turn.T + place, n @ turn.T, uv, f[:, ::-1] if flip else f) for p, n, uv, f in parts]
    return kit


def weld(points):
    """A number for each distinct place, to the millimetre."""
    _, name = np.unique(np.rint(points.reshape(-1, 3) * 1000).astype('i8'), axis=0, return_inverse=True)
    return name.reshape(points.shape[:-1])


def crosses(soup):
    return np.cross(soup[:, 1] - soup[:, 0], soup[:, 2] - soup[:, 0])


def corner_normals(soup, limit):
    """Each corner's average over the faces at that place that turn less than
    `limit`, weighted by area."""
    name, area = weld(soup).ravel(), crosses(soup)
    own = np.repeat(unit(area), 3, 0)
    weight = np.repeat(area, 3, 0)
    order = np.argsort(name, kind='stable')
    starts = np.flatnonzero(np.r_[True, np.diff(name[order]) > 0])
    out = np.zeros_like(own)
    for group in np.split(order, starts[1:]):
        near = own[group] @ own[group].T > limit
        out[group] = near @ weight[group]
    bad = np.linalg.norm(out, axis=1) < 1e-12
    out[bad] = own[bad]
    bad = np.linalg.norm(out, axis=1) < 1e-12
    out[bad] = [0, 0, 1]
    return unit(out).reshape(-1, 3, 3)


def sunk(soup, depths):
    """Move every corner inwards. Where faces meet, the corner goes to the
    place that suits them all, so that a groove turns a corner cleanly."""
    normals = unit(crosses(soup))
    name = weld(soup).ravel()
    flat = np.repeat(normals, 3, 0)
    size = np.repeat(np.linalg.norm(crosses(soup), axis=1), 3) + 1e-9
    count = name.max() + 1
    left, right = np.zeros((count, 3, 3)), np.zeros((count, 3))
    np.add.at(left, name, flat[:, :, None] * flat[:, None] * size[:, None, None])
    np.add.at(right, name, flat * (-depths.ravel() * size)[:, None])
    total = np.trace(left, axis1=1, axis2=2)[:, None, None]
    move = np.linalg.solve(left + np.eye(3) * np.maximum(total, 1e-9) * 1e-3, right[..., None])[..., 0]
    far = np.linalg.norm(move, axis=1, keepdims=True)
    deepest = np.zeros(count)
    np.maximum.at(deepest, name, np.abs(depths.ravel()))
    move *= np.minimum(1, 1.6 * deepest[:, None] / np.maximum(far, 1e-9))
    return soup + move[name].reshape(soup.shape)


def joined(soup, corners, limit):
    """Indexed arrays with one vertex for each distinct corner."""
    normals = corner_normals(soup, limit)
    rows = np.concatenate([soup, corners, normals], -1).reshape(-1, 10)
    _, first, index = np.unique(np.rint(rows * ([1e4] * 3 + [1e5] * 4 + [1e3] * 3)), axis=0,
                                return_index=True, return_inverse=True)
    rows = rows[first]
    return dict(points=rows[:, :3], uv=rows[:, 3:5], uv2=rows[:, 5:7], normals=unit(rows[:, 7:]),
                faces=index.reshape(-1, 3))
