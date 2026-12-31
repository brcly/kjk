"""Builds vehicles and furniture from separate body panels.

A `Kit` collects panels, blocks, turned parts and pipes. Every body panel has its own place on one large picture, so its paint can chip at
its own edges. Lengths are metres in the model's own space, with X to the right, Y backward or forward as in the original, and Z up.
"""
import numpy as np

import lightmap
from paint import noise, tile

SIDE, DENSE = 2048, 1.0


def line(*points, soft=.0):
    """A curve through points of (y, x, z). It returns the points for any `y`."""
    p = np.array(sorted(points), float)
    y = np.linspace(p[0, 0], p[-1, 0], 800)
    v = np.stack([np.interp(y, p[:, 0], p[:, k]) for k in range(1, p.shape[1])], -1)
    if soft:
        n = max(1, int(soft / (y[1] - y[0])))
        w = np.hanning(2 * n + 3)[1:-1]
        low, high = 2 * v[:1] - v[1:n + 1][::-1], 2 * v[-1:] - v[-n - 1:-1][::-1]
        long = np.concatenate([low, v, high])
        v = np.stack([np.convolve(long[:, k], w / w.sum(), 'valid') for k in range(v.shape[1])], -1)
    return lambda q: np.stack([np.interp(q, y, v[:, k]) for k in range(v.shape[1])], -1)


def between(a, b, front, back, bulge=0.0, power=1.0):
    """The surface between two curves of `line`, from y = front(s) to y = back(s). `bulge` swells it outward in the middle."""
    def place(s, t):
        y = front(s) * (1 - t) + back(s) * t
        w = (s ** power)[..., None]
        p = a(y) * (1 - w) + b(y) * w
        return np.stack([p[..., 0], y, p[..., 1] + bulge * 4 * s * (1 - s)], -1)
    return place


def corners(a, b, c, d):
    """The flat or twisted surface between four corners. s runs from a to b, and t runs from a to d."""
    a, b, c, d = (np.asarray(x, float) for x in (a, b, c, d))
    return lambda s, t: (a * ((1 - s) * (1 - t))[..., None] + b * (s * (1 - t))[..., None] + c * (s * t)[..., None] + d * ((1 - s) * t)[..., None])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def soft_normals(points, faces):
    n = np.zeros_like(points)
    c = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    for k in range(3):
        np.add.at(n, faces[:, k], c)
    return unit(n)


def quads(rows, columns, first=0):
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(columns - 1), indexing='ij')
    a = (i * columns + j).ravel() + first
    return np.concatenate([np.stack([a, a + columns, a + columns + 1], 1), np.stack([a, a + columns + 1, a + 1], 1)])


class Kit:
    def __init__(self, sheet, metal, side=SIDE, fine=.0016):
        self.sheet, self.metal, self.side, self.fine = sheet, metal, side, fine
        self.parts, self.panels, self.names = [], [], {}

    def add(self, texture, points, normals, uv, faces, mirror=True):
        """Adds a part and, if wanted, its mirror image on the left side."""
        part = dict(texture=texture, points=np.asarray(points, float), normals=unit(np.asarray(normals, float)), uv=np.asarray(uv, float), faces=np.asarray(faces))
        self.parts.append(part)
        if mirror:
            flip = np.array([-1, 1, 1])
            self.parts.append(part | dict(points=part['points'] * flip, normals=part['normals'] * flip, faces=part['faces'][:, ::-1]))

    def boxed(self, texture, points, normals, faces, mirror=True, metres=1.0):
        """A part whose picture lies on it from the side that it faces."""
        points, normals = np.asarray(points, float), np.asarray(normals, float)
        axis = abs(normals).argmax(1)
        uv = np.where((axis == 0)[:, None], points[:, 1:], np.where((axis == 1)[:, None], points[:, [0, 2]], points[:, [1, 0]]))
        self.add(texture, points, normals, uv / metres, faces, mirror)

    def panel(self, name, place, paint, gap=.005, bevel=.009, deep=.045, step=.07, mirror=True, out=None, shape=None, texture=None, back=True, metres=1.0):
        """One body panel with round edges, a thickness of `deep` and a back.

        `place(s, t)` gives points for s and t from 0 to 1. `out` is a direction that the panel faces roughly. `paint` is given to `sheets`.
        `shape(u, v)` may raise the surface. It gets the distances in metres from the side s = 0 and the side t = 0. A `texture` makes it plain.
        """
        q = np.linspace(0, 1, 33)
        S, T = np.meshgrid(q, q, indexing='ij')
        rough = place(S, T)
        across = np.linalg.norm(np.diff(rough, axis=0), axis=-1).sum(0)          # The length along s for each t.
        along = np.linalg.norm(np.diff(rough, axis=1), axis=-1).sum(1)
        wide, long = across.max(), along.max()
        k = np.array([0, .12, .35, .65, 1.0])
        inset, low = gap + bevel * k, bevel * (np.sqrt(np.clip(1 - (1 - k) ** 2, 0, 1)) - 1)

        def rows(length):
            n = max(1, int(np.ceil(length / step)))
            middle = np.arange(1, n) / n
            return np.r_[np.zeros(5), middle, np.ones(5)], np.r_[inset, np.full(n - 1, inset[-1]), inset[::-1]], np.r_[low, np.zeros(n - 1), low[::-1]]
        a, oa, ha = rows(wide)
        b, ob, hb = rows(long)
        A, B = np.meshgrid(a, b, indexing='ij')
        OA, OB = np.meshgrid(oa, ob, indexing='ij')
        ls = np.maximum(np.interp(B, q, across), 4 * inset[-1])
        lt = np.maximum(np.interp(A, q, along), 4 * inset[-1])
        S = np.where(A == 0, OA / ls, np.where(A == 1, 1 - OA / ls, inset[-1] / ls + A * (1 - 2 * inset[-1] / ls)))
        T = np.where(B == 0, OB / lt, np.where(B == 1, 1 - OB / lt, inset[-1] / lt + B * (1 - 2 * inset[-1] / lt)))
        e = 2e-3
        P = place(S, T)
        N = unit(np.cross(place(np.minimum(S + e, 1), T) - place(np.maximum(S - e, 0), T), place(S, np.minimum(T + e, 1)) - place(S, np.maximum(T - e, 0))))
        turn = False
        if out is not None and (N.reshape(-1, 3) @ np.asarray(out, float)).sum() < 0:
            N, turn = -N, True
        high = np.minimum(ha[:, None], hb[None])
        if shape:
            high = high + shape(S * ls, T * lt)
        P = P + N * high[..., None]
        n, m = S.shape
        faces = quads(n, m)
        if turn:
            faces = faces[:, ::-1]
        flat = P.reshape(-1, 3)
        normals = soft_normals(flat, faces)
        if texture:
            uv = np.stack([S * wide, T * long], -1).reshape(-1, 2) / metres
            self.add(texture, flat, normals, uv, faces, mirror)
        else:
            self.panels.append(dict(name=name, wide=wide, long=long, paint=paint, first=len(self.parts), count=1 + mirror))
            self.add(self.sheet, flat, normals, np.stack([S, T], -1).reshape(-1, 2), faces, mirror)
        # The sides and the back.
        index = np.arange(n * m).reshape(n, m)
        ring = np.r_[index[0, :-1], index[:-1, -1], index[-1, :0:-1], index[:0:-1, 0]]
        top, down = flat[ring], N.reshape(-1, 3)[ring]
        size, count = len(ring), np.arange(len(ring))
        middle = flat.mean(0)
        base = top - down * deep
        side = unit(np.cross(np.roll(top, -1, 0) - np.roll(top, 1, 0), down))
        side *= np.sign(((top - middle) * side).sum(1).mean()) or 1
        after = (count + 1) % size
        wall = np.concatenate([np.stack([count, after, after + size], 1), np.stack([count, after + size, count + size], 1)])
        points = np.concatenate([top, base])
        wall = facing(points, wall, np.concatenate([side, side]))
        self.boxed(self.metal, points, np.concatenate([side, side]), wall, mirror)
        if back:
            keep = np.ix_(np.r_[0, 5:n - 5, n - 1], np.r_[0, 5:m - 5, m - 1])
            behind, there = (P - N * deep)[keep], -N[keep]
            other = quads(*behind.shape[:2])
            other = facing(behind.reshape(-1, 3), other, there.reshape(-1, 3))
            self.boxed(self.metal, behind.reshape(-1, 3), there.reshape(-1, 3), other, mirror)

    def block(self, low, high, texture=None, bevel=.006, mirror=True, place=None):
        """A box with cut edges. `place` may move its corners afterwards."""
        from shapes import block
        part = block(low, high, texture or self.metal, min(bevel, .45 * float(np.min(np.subtract(high, low)))))
        points, normals = part['positions'], part['normals']
        if place:
            points = place(points)
            normals = soft_flat(points, part['indices'], normals)
        self.boxed(texture or self.metal, points, normals, part['indices'], mirror)

    def turned(self, profile, middle, texture=None, sides=40, bevel=.006, mirror=True, axis=1, ribs=None):
        """Turns a profile of (r, along) round a line that runs along `axis` through `middle`. The outside lies to the left of the way it runs.

        `ribs(turn, along, r)` gives the height over the surface.
        """
        from shapes import bevelled
        p = bevelled(profile, bevel)[0] if bevel else np.asarray(profile, float)
        way = unit(np.diff(p, axis=0))
        mean = unit(np.concatenate([way[:1], way[1:] + way[:-1], way[-1:]]))
        out_r, out_a = mean[:, 1], -mean[:, 0]
        turn = np.linspace(0, 2 * np.pi, sides + 1)
        r = p[:, :1] * np.ones((1, sides + 1))
        if ribs:
            r = r + ribs(turn[None], p[:, 1:], p[:, :1])
        u, v = [k for k in range(3) if k != axis]
        P, N = np.zeros((len(p), sides + 1, 3)), np.zeros((len(p), sides + 1, 3))
        P[..., u], P[..., v], P[..., axis] = r * np.cos(turn), r * np.sin(turn), p[:, 1:]
        N[..., u], N[..., v], N[..., axis] = out_r[:, None] * np.cos(turn), out_r[:, None] * np.sin(turn), out_a[:, None]
        N = N.reshape(-1, 3)
        P = P.reshape(-1, 3) + np.asarray(middle, float)
        faces = facing(P, quads(len(p), sides + 1), N)
        if ribs:
            N = soft_normals(P, faces)
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        uv = np.stack([np.repeat(far[:, None], sides + 1, 1), np.repeat(turn[None] * max(.05, p[:, 0].max()), len(p), 0)], -1).reshape(-1, 2)
        self.add(texture or self.metal, P, N, uv, faces, mirror)

    def pipe(self, points, radius, texture=None, sides=10, soft=3, mirror=True):
        """A pipe or a cable through points. `soft` rounds its bends."""
        p = np.asarray(points, float)
        for _ in range(soft):
            p = np.concatenate([p[:1], np.stack([.75 * p[:-1] + .25 * p[1:], .25 * p[:-1] + .75 * p[1:]], 1).reshape(-1, 3), p[-1:]])
        way = unit(np.gradient(p, axis=0))
        up = np.array([0, 0, 1.0]) if abs(way[:, 2]).max() < .9 else np.array([1.0, 0, 0]) if abs(way[:, 0]).max() < .9 else np.array([.3, .9, .3])
        a = unit(np.cross(way, up))
        b = np.cross(way, a)
        turn = np.linspace(0, 2 * np.pi, sides + 1)[None, :, None]
        N = a[:, None] * np.cos(turn) + b[:, None] * np.sin(turn)
        P = p[:, None] + radius * N
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        uv = np.stack([np.repeat(far[:, None], sides + 1, 1), np.repeat(turn[..., 0] * radius, len(p), 0)], -1).reshape(-1, 2)
        N = N.reshape(-1, 3)
        faces = facing(P.reshape(-1, 3), quads(len(p), sides + 1), N)
        self.add(texture or self.metal, P.reshape(-1, 3), N, uv, faces, mirror)
        for end in (0, -1):                                          # The flat ends.
            ring = P.reshape(len(p), sides + 1, 3)[end]
            n = way[end] * (1 if end else -1)
            cap = np.array([[0, k, k + 1] for k in range(1, sides - 1)])
            self.boxed(texture or self.metal, ring, np.tile(n, (sides + 1, 1)), facing(ring, cap, np.tile(n, (sides + 1, 1))), mirror)

    def cushion(self, middle, size, texture, tilt=0.0, power=2.6, mirror=True, folds=0.0, seed=1, cells=26):
        """A stuffed cushion. `tilt` turns it round the X axis, in degrees."""
        a, b = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, cells), np.linspace(-np.pi, np.pi, 2 * cells), indexing='ij')
        f = lambda x: np.sign(x) * abs(x) ** (2 / power)
        d = np.stack([f(np.cos(a)) * f(np.cos(b)), f(np.sin(a)), f(np.cos(a)) * f(np.sin(b))], -1)
        P = d * np.asarray(size, float) / 2
        if folds:
            rng = np.random.default_rng(seed)
            for _ in range(5):
                way, turn, k = unit(rng.normal(size=3)), rng.uniform(0, 6.28), rng.uniform(16, 34)
                P = P * (1 + folds * np.sin(P @ way * k + turn))[..., None]
        c, s = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
        P = P @ np.array([[1, 0, 0], [0, c, s], [0, -s, c]]) + np.asarray(middle, float)
        flat = P.reshape(-1, 3)
        faces = quads(cells, 2 * cells)
        faces = facing(flat, faces, flat - np.asarray(middle, float))
        n = np.zeros_like(flat)                                       # Corners at one place share one direction.
        _, same = np.unique(flat.round(5), axis=0, return_inverse=True)
        same = same.reshape(-1)
        c = np.cross(flat[faces[:, 1]] - flat[faces[:, 0]], flat[faces[:, 2]] - flat[faces[:, 0]])
        for k in range(3):
            np.add.at(n, same[faces[:, k]], c)
        self.boxed(texture, flat, unit(n[same]), faces, mirror)

    def sheets(self, folder, painter):
        """Gives each panel its place on the sheet, and paints them. `painter(paint, u, v, wide, long, noises)` returns colour, height, roughness and metal."""
        dense, pad = 640.0 * self.side / 2048, 5
        order = sorted(self.panels, key=lambda p: -min(p['long'], p['wide']) * p['paint'].get('scale', 1.0))
        while True:                                                  # Find the largest scale at which every panel fits.
            x = y = high = 0
            fits = True
            for p in order:
                dens = p['dense'] = dense * p['paint'].get('scale', 1.0)                 # An underside takes less room.
                w, h = int(np.ceil(p['long'] * dens)) + 2 * pad, int(np.ceil(p['wide'] * dens)) + 2 * pad
                p['turn'] = h > w
                w, h = max(w, h), min(w, h)
                if x + w > self.side:
                    x, y, high = 0, y + high, 0
                fits &= x + w <= self.side and y + h <= self.side
                p['at'] = (x, y, w, h)
                x, high = x + w, max(high, h)
            if fits:
                break
            dense *= .985
        side = self.side
        colour, height = np.zeros((side, side, 3)) + .2, np.zeros((side, side))
        rough, metal = np.full((side, side), .6), np.zeros((side, side))
        fields = [noise(side, c, 700 + k) for k, c in enumerate((6, 26, 110, 420))] + [noise(side, 160, 710, 14), noise(side, 160, 711, 14).T]
        for p in order:
            x, y, w, h = p['at']
            dens = p['dense']
            X, Y = np.meshgrid((np.arange(w) - pad + .5) / dens, (np.arange(h) - pad + .5) / dens)
            U, V = (X, Y) if p['turn'] else (Y, X)
            here = [f[y:y + h, x:x + w] for f in fields]
            if p['turn']:
                here[4], here[5] = here[5], here[4]
            c, hgt, r, m = painter(p['paint'], np.clip(U, 0, p['wide']), np.clip(V, 0, p['long']), p['wide'], p['long'], here)
            box = np.s_[y:y + h, x:x + w]
            colour[box], height[box], rough[box], metal[box] = c, hgt, r, m
            for part in self.parts[p['first']:p['first'] + p['count']]:
                s, t = part['uv'][:, 0] * p['wide'] * dens + pad, part['uv'][:, 1] * p['long'] * dens + pad
                part['uv'] = np.stack([(x + (s if p['turn'] else t)) / side, (y + (t if p['turn'] else s)) / side], 1)
        tile(folder, self.sheet, (side / dense, side / dense), np.clip(colour, 0, 1), height, np.clip(rough, .05, 1), np.clip(metal, 0, 1))
        return dense

    def write(self, path, export, glow=(), glass=None):
        """Writes the model file. It hides every mesh of the original. `glass` names the paint that takes the settings of the original's glass."""
        import room_file
        old = [m for m in room_file.read(export)[1]]
        solid = [m for m in old if 'win' not in str(m['texture'])]
        clear = [m for m in old if 'win' in str(m['texture'])] or solid
        out = []
        for texture in dict.fromkeys(p['texture'] for p in self.parts):
            same = [p for p in self.parts if p['texture'] == texture]
            first = np.cumsum([0] + [len(p['points']) for p in same])
            mesh = {k: np.concatenate([p[k] for p in same]) for k in ('points', 'normals', 'uv')}
            mesh['faces'] = np.concatenate([p['faces'] + n for p, n in zip(same, first)])
            mesh = lightmap.slim(mesh | dict(uv2=None), self.fine, edges=False)   # The bake stores light for every corner, so flat places keep few.
            mesh.pop('uv2', None)
            out.append(mesh | dict(name=f'new-{texture}', texture=texture, template=(clear if texture == glass else solid)[0]['kjk_index'], extras=dict(kjk_baked=True)))
        room_file.write(path, [m['kjk_index'] for m in old], out)
        print(path, sum(len(m['faces']) for m in out), 'triangles', round(path.stat().st_size / 1e6, 2), 'MB')


def facing(points, faces, normals):
    """The faces, each one turned to the side of its normals. Faces without a size are left out."""
    c = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    turn = np.einsum('ij,ij->i', c, normals[faces].sum(1)) < 0
    return np.where(turn[:, None], faces[:, ::-1], faces)[np.linalg.norm(c, axis=1) > 1e-12]


def soft_flat(points, faces, old):
    """New directions for a block whose corners were moved. Its large sides stay flat."""
    c = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    n = np.zeros_like(points)
    same = (old[faces[:, 0]] == old[faces[:, 1]]).all(1) & (old[faces[:, 0]] == old[faces[:, 2]]).all(1)
    c = c * np.where(np.einsum('ij,ij->i', c, old[faces].sum(1)) < 0, -1, 1)[:, None]
    for k in range(3):
        np.add.at(n, faces[same, k], c[same])
    return unit(n)
