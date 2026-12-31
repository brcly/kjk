"""Grows the old trees that close in the ruins of the Grove (danm14ac), where Juhani hides.

    grove.py <mod folder> <work folder>        Writes the crowns' list and the trees' middle lines.

The original has one great tree behind the ruins and calls the place a grove. These trees stand on the clay ridges
around it and in places where nobody can walk. They have no collision. `land.py` puts their wood into the rooms.
"""
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

# x and y of the foot, how tall the tree is, the radius of its trunk, the way it leans (degrees), how far, and a seed.
TREES = [
    # The ridge south of the ruins. The sun stands behind these.
    (425.5, 361.5, 11.5, .80, 70, .30, 3), (434.0, 369.0, 9.5, .62, 100, .35, 5), (415.0, 371.5, 12.0, .85, 40, .28, 8),
    (443.5, 367.5, 11.0, .75, 120, .25, 13), (404.5, 373.5, 9.0, .60, 80, .35, 21),
    # Beside and behind the great tree.
    (451.0, 392.5, 12.5, .90, 215, .30, 34), (452.5, 374.5, 13.0, .95, 165, .22, 55), (447.5, 401.0, 10.0, .70, 200, .35, 89),
    # The east ridge.
    (446.0, 412.5, 11.5, .80, 190, .35, 144), (443.5, 425.0, 9.5, .65, 200, .35, 233),
    # The small hill in the west gate, and the two hills the player walks round.
    (414.2, 383.0, 8.0, .55, 300, .25, 377), (414.5, 400.0, 11.0, .80, 330, .35, 610), (404.0, 391.5, 9.5, .65, 280, .35, 987),
    (418.0, 421.0, 9.5, .70, 300, .30, 1597), (400.0, 410.0, 10.0, .70, 60, .25, 2584),
]
CELL = .075
THICK = .11            # Thinner wood, by its radius in metres, is made of tubes.


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Ground:
    """The height of the original's ground under a place."""
    def __init__(self, export):
        import room_file
        found = []
        for file in sorted(Path(export).glob('m14ac_10[a-f].glb')):
            facts, meshes = room_file.read(file)
            found += [mesh['points'][mesh['faces']] + facts['room_offset'] for mesh in meshes if mesh['texture'] in ('lda_grass07', 'lda_rock04')]
        self.corners = np.concatenate(found).astype(float)
        self.low, self.high = self.corners[..., :2].min(1), self.corners[..., :2].max(1)

    def __call__(self, x, y):
        a, b, c = np.moveaxis(self.corners[((self.low <= (x, y)) & (self.high >= (x, y))).all(1)], 1, 0)
        u, v, d = b - a, c - a, np.array([x, y]) - a[:, :2]
        size = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        size = np.where(abs(size) < 1e-9, np.inf, size)
        s, t = (d[:, 0] * v[:, 1] - d[:, 1] * v[:, 0]) / size, (u[:, 0] * d[:, 1] - u[:, 1] * d[:, 0]) / size
        on = (s >= -1e-6) & (t >= -1e-6) & (s + t <= 1 + 1e-6) & np.isfinite(size)
        return float((a[:, 2] + s * u[:, 2] + t * v[:, 2])[on].max()) if on.any() else None


@lru_cache(None)
def ground(export):
    return Ground(export)


@lru_cache(None)
def skeleton(tree, export):
    """The middle lines of one tree. Each point has a place, a radius and the number of the point before it."""
    x, y, tall, thick, lean, far, seed = tree
    land = ground(export)
    z = min(land(x + a, y + b) or 1e9 for a in (-.5, 0, .5) for b in (-.5, 0, .5))
    assert z < 1e8, f'There is no ground under the tree at {x}, {y}.'
    rng = np.random.default_rng(seed)
    lean = np.array([np.cos(np.radians(lean)), np.sin(np.radians(lean)), 0])
    at, radius, parent = [], [], []

    def put(p, r, before):
        at.append(np.asarray(p, float))
        radius.append(float(r))
        parent.append(before)
        return len(at) - 1

    foot = np.array([x, y, z])
    fork = tall * rng.uniform(.20, .28)
    k, p, way = -1, foot - [0, 0, 1.0], np.array([0, 0, 1.]) + lean * far
    trunk = []
    bend = rng.normal(0, .5, 3) * [1, 1, 0]
    for h in np.arange(-1.0, fork, .3):
        k = put(p, thick * (1 + .75 * np.exp(-max(h + .1, 0) / .55)) * (1 - .16 * h / fork), k)
        trunk.append(k)
        bend = .85 * bend + rng.normal(0, .20, 3) * [1, 1, 0]
        p = p + unit(way + .35 * bend) * .3
    # The roots leave the trunk low, follow the ground and go down into it. At the edge of a ridge they hang over it.
    for turn in np.linspace(0, 2 * np.pi, rng.integers(7, 10), endpoint=False) + rng.uniform(0, 1):
        way, r = turn + rng.normal(0, .22), thick * rng.uniform(.32, .50)
        k, q = trunk[4], foot[:2].copy()
        count, curl = int(thick * rng.uniform(3.4, 6.0) / .28), rng.normal(0, .10)
        level = z + .55 * thick
        for n in range(1, count + 1):
            t = n / count
            curl = .8 * curl + rng.normal(0, .11)
            way += curl
            q = q + np.array([np.cos(way), np.sin(way)]) * .28
            under = land(*q)
            here = r * (1 - .70 * t)
            level = max(level - .62, (level if under is None else under) + here * (.75 - 1.5 * t ** 3))
            k = put([*q, level], here, k)
    # The arms. Each one wanders, divides and gets thinner. Its thick part rises, and its end sinks.
    def arm(k, way, r, length, deep):
        p, step, curl = at[k], .34, rng.normal(0, .5, 3)
        count = max(int(length / step), 3)
        forks = set(rng.choice(np.arange(2, count), min(count - 2, 2 + (deep == 0) + int(length > 4)), replace=False)) if deep < 3 else set()
        for n in range(1, count + 1):
            t = n / count
            curl = .66 * curl + rng.normal(0, .60, 3)
            rise = (.24 * (1 - t) - .22 * t * (deep > 0)) if way[2] < .85 else -.05
            way = unit(way + .36 * curl * [1, 1, .75] + [0, 0, rise])
            p = p + way * step
            here = r * (1 - .86 * t ** .85)
            k = put(p, max(here, .020), k)
            if n in forks and here > .05:
                side = unit(np.cross(way, rng.normal(0, 1, 3)))
                arm(k, unit(way * rng.uniform(.35, .8) + side * rng.uniform(.7, 1.1) + [0, 0, .10]), here * rng.uniform(.58, .80), length * rng.uniform(.42, .68), deep + 1)

    count = rng.integers(4, 6)
    for n, turn in enumerate(np.linspace(0, 2 * np.pi, count, endpoint=False) + rng.uniform(0, 6)):
        turn += rng.normal(0, .25)
        out = np.array([np.cos(turn), np.sin(turn), rng.uniform(.55, 1.35) if n else 2.4])
        arm(trunk[-1 - int(rng.integers(0, 4))], unit(out + lean * .35), thick * rng.uniform(.46, .64), tall * rng.uniform(.66, .92), 0)
    return np.array(at), np.array(radius), np.array(parent), z


def surface(field, low, cell):
    """The surface where `field` is 0, as triangles that share their points (surface nets)."""
    inside = field < 0
    corner = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    size = np.array(field.shape) - 1
    count = sum(inside[i:size[0] + i, j:size[1] + j, k:size[2] + k].astype(int) for i, j, k in corner)
    cells = np.argwhere((count > 0) & (count < 8))
    number = np.full(size, -1)
    number[tuple(cells.T)] = np.arange(len(cells))
    value = np.stack([field[tuple((cells + c).T)] for c in corner], 1)
    total, times = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for a in range(8):
        for b in range(a + 1, 8):
            if abs(corner[a] - corner[b]).sum() != 1:
                continue
            cut = (value[:, a] < 0) != (value[:, b] < 0)
            t = value[cut, a] / (value[cut, a] - value[cut, b])
            total[cut] += corner[a] + t[:, None] * (corner[b] - corner[a])
            times[cut] += 1
    points = low + (cells + total / times[:, None]) * cell
    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        step = np.eye(3, dtype=int)
        first, second = np.moveaxis(inside, axis, 0)[:-1], np.moveaxis(inside, axis, 0)[1:]
        found = np.argwhere(np.moveaxis(first != second, 0, axis))
        found = found[(found[:, u] > 0) & (found[:, v] > 0) & (found[:, u] < size[u]) & (found[:, v] < size[v])]
        quad = np.stack([number[tuple((found - a * step[u] - b * step[v]).T)] for a, b in ((1, 1), (0, 1), (0, 0), (1, 0))], 1)
        turned = ~inside[tuple(found.T)]
        quad[turned] = quad[turned][:, ::-1]
        faces += [quad[:, [0, 1, 2]], quad[:, [0, 2, 3]]]
    return points, np.concatenate(faces)


def tubes(at, radius, parent):
    """The thin branches as round tubes. Each one starts inside the wood that it leaves."""
    children = {}
    for k in np.flatnonzero(parent >= 0):
        children.setdefault(int(parent[k]), []).append(int(k))
    out = []
    starts = [k for k in range(len(at)) if radius[k] < THICK and (parent[k] < 0 or radius[parent[k]] >= THICK)]
    while starts:
        k = starts.pop()
        line = [int(parent[k]), k]
        while True:
            after = sorted(children.get(k, []), key=lambda n: -radius[n])
            if not after:
                break
            starts += after[1:]
            k = after[0]
            line.append(k)
        p, r = at[line], np.minimum(radius[line], radius[line[1]] * 1.15)
        r = np.append(r[:-1], .008)
        fine = np.linspace(0, len(line) - 1, (len(line) - 1) * 3 + 1)
        i = np.minimum(fine.astype(int), len(line) - 2)
        t = (fine - i)[:, None]
        before, after = np.concatenate([p[:1], p[:-1]]), np.concatenate([p[1:], p[-1:]])
        slope = (after - before) / 2
        path = (2 * t ** 3 - 3 * t ** 2 + 1) * p[i] + (t ** 3 - 2 * t ** 2 + t) * slope[i] + (3 * t ** 2 - 2 * t ** 3) * p[i + 1] + (t ** 3 - t ** 2) * slope[i + 1]
        width = np.interp(fine, np.arange(len(line)), r)
        sides = 9 if width.max() > .06 else 7 if width.max() > .035 else 5
        way = unit(np.gradient(path, axis=0))
        side = np.zeros_like(way)                            # The ring turns as little as it can from one place to the next.
        side[0] = unit(np.cross(way[0], [.31, .17, .93]))
        for n in range(1, len(way)):
            side[n] = unit(side[n - 1] - way[n] * (side[n - 1] @ way[n]))
        turn = np.linspace(0, 2 * np.pi, sides + 1)
        off = side[:, None] * np.cos(turn)[None, :, None] + np.cross(way, side)[:, None] * np.sin(turn)[None, :, None]
        knots = 1 + .16 * np.sin(fine * 2.3 + k) * np.sin(fine * .9)
        points = path[:, None] + off * (width * knots)[:, None, None]
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        round_ = 2 * np.pi * width.max()
        flat = np.stack(np.broadcast_arrays((turn / (2 * np.pi) * round_)[None], far[:, None]), -1)
        row = (np.arange(len(path) - 1)[:, None] * (sides + 1) + np.arange(sides)[None]).ravel()
        faces = np.concatenate([np.stack([row, row + 1, row + sides + 1], 1), np.stack([row + 1, row + sides + 2, row + sides + 1], 1)])
        paint = flat * [.8 / round_, 1]                      # Half the picture goes round thin wood.
        out.append(dict(positions=points.reshape(-1, 3), normals=off.reshape(-1, 3), uv=paint.reshape(-1, 2), own=flat.reshape(-1, 2), indices=faces))
    return out


def wood_of(tree, export):
    """The thick wood of one tree as one closed skin, with places on the picture in metres, and its thin branches."""
    at, radius, parent, z = skeleton(tree, export)
    thin = tubes(at, radius, parent)
    thick = radius >= THICK
    number = np.cumsum(thick) - 1
    # An arm that starts thin has no thick part. The thick points before a thick one are always there.
    at, radius, parent = at[thick], radius[thick], np.where(parent[thick] >= 0, number[parent[thick]], -1)
    rng = np.random.default_rng(tree[-1] + 1)
    one = np.flatnonzero(parent >= 0)
    a, b, ra, rb = at[parent[one]], at[one], radius[parent[one]], radius[one]
    # A side arm starts with its own width inside the thicker wood.
    ra = np.minimum(ra, rb * 1.25)
    cell = CELL
    low, high = (at - radius[:, None]).min(0) - .4, (at + radius[:, None]).max(0) + .4
    size = np.ceil((high - low) / cell).astype(int) + 1
    field = np.full(size, .5, 'f4')
    phase = rng.uniform(0, 6.28, 3)
    for p, q, r, s in zip(a, b, ra, rb):
        most = max(r, s)
        i = np.maximum(((np.minimum(p, q) - most * 1.3 - .2 - low) / cell).astype(int), 0)
        j = np.minimum(((np.maximum(p, q) + most * 1.3 + .2 - low) / cell).astype(int) + 2, size)
        g = np.stack(np.meshgrid(*[low[n] + np.arange(i[n], j[n]) * cell for n in range(3)], indexing='ij'), -1)
        d = q - p
        t = np.clip(((g - p) @ d) / max(d @ d, 1e-9), 0, 1)
        off = g - p - t[..., None] * d
        out = np.linalg.norm(off, axis=-1)
        width = r + (s - r) * t
        # Strong strands turn slowly round the thick wood, as in a trunk that has twisted while it grew.
        turn, height = np.arctan2(off[..., 1], off[..., 0]), g[..., 2]
        strand = np.cos(5 * turn + 1.3 * height + phase[0]) + .6 * np.cos(9 * turn - .9 * height + phase[1])
        width = width * (1 + .085 * strand * min(1, most / .30))
        new = (out - width).astype('f4')
        old = field[i[0]:j[0], i[1]:j[1], i[2]:j[2]]
        k = .10 + .35 * most                                 # The wood runs softly over from one part into the next.
        h = np.clip(.5 + .5 * (old - new) / k, 0, 1)
        field[i[0]:j[0], i[1]:j[1], i[2]:j[2]] = old * (1 - h) + new * h - k * h * (1 - h) * .5
    points, faces = surface(field, low, cell)
    keep = points[faces][..., 2].max(1) > z - 4     # What lies deep below the ground is never seen.
    used, new = np.unique(faces[keep], return_inverse=True)
    points, faces = points[used], new.reshape(-1, 3)
    normals = np.zeros_like(points)
    flat = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    for n in range(3):
        for m in range(3):
            normals[:, m] += np.bincount(faces[:, n], flat[:, m], len(points))
    normals = unit(normals)
    return points, normals, faces, places(points, faces, a, b, np.maximum(ra, rb)), thin


def places(points, faces, a, b, wide):
    """Where the picture lies, in metres: up along the wood and round it. Each triangle takes the wood nearest to it."""
    middle = points[faces].mean(1)
    best, least = np.zeros(len(faces), int), np.full(len(faces), np.inf)
    d = b - a
    for n in range(len(a)):
        near = np.flatnonzero((abs(middle - (a[n] + b[n]) / 2) < abs(d[n]) / 2 + wide[n] * 2 + .2).all(1))
        if not len(near):
            continue
        t = np.clip(((middle[near] - a[n]) @ d[n]) / max(d[n] @ d[n], 1e-9), 0, 1)
        off = np.linalg.norm(middle[near] - a[n] - t[:, None] * d[n], axis=1) - wide[n]
        closer = off < least[near]
        least[near[closer]], best[near[closer]] = off[closer], n
    way = unit(d)
    side = unit(np.cross(way, np.array([.31, .17, .93])))
    up = np.cross(way, side)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(d, axis=1))])[:-1]
    p = points[faces] - a[best][:, None]
    turn = np.arctan2((p * up[best][:, None]).sum(2), (p * side[best][:, None]).sum(2)) / (2 * np.pi)
    turn = turn[:, :1] + (turn - turn[:, :1] + .5) % 1 - .5
    round_ = np.maximum(np.round(2 * np.pi * wide / 1.6), 1) * 1.6        # The picture closes round the wood.
    return np.stack([turn * round_[best][:, None], (p * way[best][:, None]).sum(2) + along[best][:, None]], 2)


def room_of(tree):
    return 'm14ac_10e' if tree[0] > 430 else 'm14ac_10d'


def wood(export, tile):
    """For each room: the bark of its trees as one mesh with its own light texture."""
    sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
    import lightmap
    import room_file
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(5) as pool:
        made = list(pool.map(wood_of, TREES, [str(export)] * len(TREES)))
    out = {}
    for room in sorted({room_of(t) for t in TREES}):
        facts, meshes = room_file.read(Path(export) / f'{room}.glb')
        offset = np.asarray(facts['room_offset'], float)
        lit = next(m for m in meshes if m['texture'] == 'lda_rock07')
        parts = []
        for tree, (points, normals, faces, uv, thin) in zip(TREES, made):
            if room_of(tree) != room:
                continue
            data = np.concatenate([points[faces] - offset, normals[faces], uv / tile], 2).reshape(-1, 8)
            same, index = np.unique(np.round(data, 5), axis=0, return_inverse=True)
            skin = lightmap.slim(dict(points=same[:, :3], normals=same[:, 3:6], uv=same[:, 6:], uv2=np.zeros((len(same), 2)), faces=index.reshape(-1, 3)), .010, edges=False)
            parts.append(dict(positions=skin['points'].astype(float), normals=skin['normals'], uv=skin['uv'], indices=np.asarray(skin['faces'])))
            parts += [part | dict(positions=part['positions'] - offset, uv=part['uv'] / tile) for part in thin]
        lightmap.unwrap(parts, 2048)
        first, mesh = 0, dict(points=[], normals=[], uv=[], uv2=[], faces=[])
        for part in parts:
            corner = part['corner']
            for key, value in (('points', part['positions'][corner]), ('normals', unit(part['normals'][corner])), ('uv', part['uv'][corner]), ('uv2', part['uv2']), ('faces', part['faces'] + first)):
                mesh[key].append(value)
            first += len(corner)
        mesh = {key: np.concatenate(value) for key, value in mesh.items()}
        print(room, sum(room_of(t) == room for t in TREES), 'old trees,', len(mesh['faces']), 'triangles')
        out[room] = [mesh | dict(name='old_trees', texture='dan_oldbark', template=lit['kjk_index'], lightmap=f'{room}_new')]
    return out


def crowns(mod, work, grow, export):
    """Grows the thin branches and leaves, and adds them to the area's list."""
    import room_file
    here, (mod, work) = Path(__file__).resolve().parent, (Path(mod), Path(work))
    work.mkdir(parents=True, exist_ok=True)
    text = (here / 'mod/crowns/danm14ac.toml').read_text()
    kind = here / 'mod/crowns/kinds/oldtree.toml'
    text = text.replace('file = "ac-bendytree44.crown"\nkind = "broadtree"', 'file = "ac-bendytree44.crown"\nkind = "oldtree"')
    jobs = []
    for number, tree in enumerate(TREES):
        offset = np.asarray(room_file.read(Path(export) / f'{room_of(tree)}.glb')[0]['room_offset'], float)
        at, radius, parent, z = skeleton(tree, str(export))
        at = at - offset
        name = f'ac-old{number:02}'
        limbs = work / f'{name}.limbs.json'
        limbs.write_text(json.dumps(dict(seed=tree[-1], nodes=[dict(at=p.round(4).tolist(), radius_m=round(r, 4), parent=int(b)) for p, r, b in zip(at, radius, parent)])))
        above = z + tree[2] * .30 - offset[2]
        high = at[at[:, 2] > above]
        low, top = high.min(0) - .5, high.max(0) + .7
        middle, half = (low + top) / 2, (top - low) / 2
        dome = ','.join(str(round(v, 3)) for v in (*middle, *half, .25))
        jobs.append((name, subprocess.Popen([grow, '--limbs', limbs, '--kind', kind, '--out', mod / f'crowns/{name}.crown', '--dome', dome, '--above', str(round(above, 2))], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
        text += f'\n[[crown]]\nfile = "{name}.crown"\nkind = "oldtree"\nroom = "{room_of(tree)}"\nbark = ["old_trees dan_oldbark"]\n'
    for name, job in jobs:
        said = job.communicate()[0].strip().split('\n')
        print(name, job.returncode, ' | '.join(line.strip() for line in said)[:260])
    (mod / 'crowns/danm14ac.toml').write_text(text)


if __name__ == '__main__':
    sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
    crowns(*sys.argv[1:5])
