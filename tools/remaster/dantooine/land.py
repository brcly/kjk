"""Builds the land and the buildings of one outdoor area: the ground, the clay walls, the standing stones, the trunks and what people built.

    land.py <aa|ab|ac|ad> <export of the original rooms> <mod folder> <area file of kjk distance inspect>

The original's faces are divided finely and rounded, and the clay and the stones get real folds. The ground that a
player can walk on keeps its shape, and so does each border between two materials.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import building  # noqa: E402
import grove  # noqa: E402
import lightmap  # noqa: E402
import materials  # noqa: E402
import room_file  # noqa: E402
import wild  # noqa: E402

# For each picture of the original: the new paint, the longest edge in metres, and how round its faces become.
KINDS = {'lda_grass07': ('dan_meadow', 1.5, .75), 'lda_rock04': ('dan_cliff', .33, .75), 'lda_rock06': ('dan_lichen', .20, .55),
         'lda_bark04': ('dan_bark', .24, .7), 'lda_bark02': ('dan_bark', .20, .7)}
# The rooms of each area, and the box (middle and half size) under a bridge in which no grass hangs.
AREAS = {'aa': ('m14aa_01*', [(147, 138.6, 11, 4)]), 'ab': ('m14ab_*', [(262.9, 122.7, 9, 5)]), 'ac': ('m14ac_*', []), 'ad': ('m14ad_*', [(400, 145, 8, 7)])}
SPRAY = {'ac': (351, 447, 14)}          # Stones within so many metres of a waterfall wear moss.
LEFT_OUT = {'m14aa_01f', 'm14ac_10g'}     # The ground in the sky's rooms is a wide flat field. The far land takes its place.


def gather(export, rooms, picture):
    """All faces of one picture in the area's own metres. Corners at one place share a number."""
    corners, owner, meshes, plain = [], [], [], []
    for file in sorted(export.glob(rooms + '.glb')):
        facts, all_meshes = room_file.read(file)
        for mesh in all_meshes:
            if str(mesh['texture']).lower() != picture or not len(mesh['faces']) or file.stem in LEFT_OUT:
                continue
            f = np.asarray(mesh['faces'])
            p = np.asarray(mesh['points'][f], float)
            flat = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])            # The way each face of the original looks. A stone's paint lies on it from there.
            corners.append(np.concatenate([p + np.asarray(facts['room_offset']), mesh['uv'][f], mesh['uv2'][f], np.repeat(flat[:, None], 3, 1)], 2).astype(float))
            owner.append(np.full(len(f), len(meshes)))
            meshes.append(dict(room=file.stem, offset=np.asarray(facts['room_offset'], float), number=mesh['kjk_index'], light=mesh['lightmap'], node=mesh['node']))
    if not corners:
        return None
    corners, owner = np.concatenate(corners), np.concatenate(owner)
    key, faces = np.unique(np.round(corners[..., :3].reshape(-1, 3) / .004).astype(np.int64), axis=0, return_inverse=True)
    faces = faces.reshape(-1, 3)
    points = np.zeros((len(key), 3))
    points[faces.reshape(-1)] = corners[..., :3].reshape(-1, 3)
    good = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
    return points, faces[good], corners[good][..., 3:], owner[good], meshes


def normals_of(points, faces):
    a, b, c = (points[faces[:, k]] for k in range(3))
    flat, out = np.cross(b - a, c - a), np.zeros_like(points)
    for k in range(3):
        for axis in range(3):
            out[:, axis] += np.bincount(faces[:, k], flat[:, axis], len(points))
    return out / (np.linalg.norm(out, axis=1)[:, None] + 1e-12)


def edges_of(faces, count):
    pairs = np.sort(faces[:, [[0, 1], [1, 2], [2, 0]]], 2)
    code, which, times = np.unique(pairs[..., 0] * count + pairs[..., 1], return_inverse=True, return_counts=True)
    return np.stack([code // count, code % count], 1), which.reshape(-1, 3), times


def divide(points, faces, extra, owner, limit, round_, still, wider=None):
    """Halves each edge longer than `limit` until none is left. New points follow a round surface, except on borders."""
    normals = normals_of(points, faces)
    edge, _, times = edges_of(faces, len(points))
    border = np.unique(edge[times == 1])
    rim = np.zeros(len(points), bool)
    rim[border] = True
    for _ in range(14):
        edge, which, times = edges_of(faces, len(points))
        a, b = edge.T
        long = np.linalg.norm(points[a] - points[b], axis=1) > limit * (wider((points[a] + points[b]) / 2) if wider else 1)
        if not long.any():
            break
        middle, na, nb = (points[a] + points[b]) / 2, normals[a], normals[b]
        lift = -(((middle - points[a]) * na).sum(1)[:, None] * na + ((middle - points[b]) * nb).sum(1)[:, None] * nb) / 2
        fixed = (times == 1) | still(middle)
        lift *= np.minimum(1, .35 / (np.linalg.norm(lift, axis=1)[:, None] + 1e-9)) if limit < 1 else 1
        middle += np.where(fixed[:, None], 0, round_ * lift)
        new = np.full(len(edge), -1)
        new[long] = len(points) + np.arange(long.sum())
        n = na + nb
        points = np.concatenate([points, middle[long]])
        normals = np.concatenate([normals, (n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12))[long]])
        rim = np.concatenate([rim, (times == 1)[long]])
        cut = new[which]                                   # The new point on the edges 0-1, 1-2 and 2-0 of each face.
        marks = (cut >= 0).sum(1)
        half = (extra + np.roll(extra, -1, 1)) / 2
        out = [(faces[marks == 0], extra[marks == 0], owner[marks == 0])]
        def put(rows, corner_ids, corner_extra):
            out.append((np.stack(corner_ids, 1), np.stack(corner_extra, 1), owner[rows]))
        rows = np.nonzero(marks == 3)[0]
        f, m, e, h = faces[rows], cut[rows], extra[rows], half[rows]
        put(rows, (f[:, 0], m[:, 0], m[:, 2]), (e[:, 0], h[:, 0], h[:, 2]))
        put(rows, (m[:, 0], f[:, 1], m[:, 1]), (h[:, 0], e[:, 1], h[:, 1]))
        put(rows, (m[:, 2], m[:, 1], f[:, 2]), (h[:, 2], h[:, 1], e[:, 2]))
        put(rows, (m[:, 0], m[:, 1], m[:, 2]), (h[:, 0], h[:, 1], h[:, 2]))
        for k in range(3):                                 # One long edge, turned so that it is the edge i-j.
            i, j, l = k, (k + 1) % 3, (k + 2) % 3
            rows = np.nonzero((marks == 1) & (cut[:, k] >= 0))[0]
            f, m, e, h = faces[rows], cut[rows, k], extra[rows], half[rows, k]
            put(rows, (f[:, i], m, f[:, l]), (e[:, i], h, e[:, l]))
            put(rows, (m, f[:, j], f[:, l]), (h, e[:, j], e[:, l]))
            rows = np.nonzero((marks == 2) & (cut[:, k] < 0))[0]     # The edge i-j is short, and the other two are long.
            f, e = faces[rows], extra[rows]
            p, q, hp, hq = cut[rows, j], cut[rows, l], half[rows, j], half[rows, l]
            put(rows, (p, f[:, l], q), (hp, e[:, l], hq))
            put(rows, (f[:, i], f[:, j], p), (e[:, i], e[:, j], hp))
            put(rows, (f[:, i], p, q), (e[:, i], hp, hq))
        faces, extra, owner = (np.concatenate([x[k] for x in out]) for k in range(3))
    return points, faces, extra, owner, rim


def relaxed(points, faces, rim, times):
    """Moves each point toward the middle of its neighbours. This removes the kinks that long, thin faces leave."""
    edge, _, _ = edges_of(faces, len(points))
    count = np.maximum(np.bincount(edge.reshape(-1), minlength=len(points)), 1)[:, None]
    for _ in range(times):
        total = np.stack([np.bincount(edge[:, 0], points[edge[:, 1], k], len(points)) + np.bincount(edge[:, 1], points[edge[:, 0], k], len(points)) for k in range(3)], 1)
        points = np.where(rim[:, None], points, .4 * points + .6 * total / count)
    return points


def away(points, faces, rim, reach):
    """How far each point is from a border, up to `reach` metres."""
    edge, _, _ = edges_of(faces, len(points))
    long = np.linalg.norm(points[edge[:, 0]] - points[edge[:, 1]], axis=1)
    far = np.where(rim, 0., reach)
    for _ in range(40):
        before = far.copy()
        np.minimum.at(far, edge[:, 0], before[edge[:, 1]] + long)
        np.minimum.at(far, edge[:, 1], before[edge[:, 0]] + long)
        if np.allclose(far, before):
            break
    return np.minimum(far, reach)


def sampled(field, u, v):
    """The field at places from 0 to 1, with soft steps between its cells. It repeats."""
    x, y = u * field.shape[1] - .5, v * field.shape[0] - .5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    s, t = x - i, y - j
    at = lambda a, b: field[b % field.shape[0], a % field.shape[1]]
    return (at(i, j) * (1 - s) + at(i + 1, j) * s) * (1 - t) + (at(i, j + 1) * (1 - s) + at(i + 1, j + 1) * s) * t


def lumps(points, size, seed):
    """Noise from -1 to 1 in space, with one wave to `size` metres."""
    p = points / size + np.random.default_rng(seed).uniform(0, 50, 3)
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = np.zeros(len(points))
    for k in range(8):
        d = np.array([k & 1, k >> 1 & 1, k >> 2 & 1])
        c = i + d
        h = (c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ c[:, 2] * 83492791 ^ seed * 2654435) & 0xffffffff
        h = (h ^ h >> 13) * 1274126177 & 0xffffffff
        out += (((h ^ h >> 16) & 0xffff) / 32767.5 - 1) * np.prod(np.where(d, f, 1 - f), 1)
    return out


def walked(file):
    """A function that says which places lie on the ground of the players, seen from above."""
    outline = np.asarray(json.loads(Path(file).read_text())['playable_ground']['outline'], float)
    lines, middles = outline[..., :2], outline.mean(1)
    def test(points):
        inside = np.zeros(len(points), bool)
        near = np.zeros(len(points), bool)
        for a, b in lines:
            cross = (a[1] > points[:, 1]) != (b[1] > points[:, 1])
            x = a[0] + (points[cross, 1] - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) if cross.any() else 0
            inside[cross] ^= points[cross, 0] < x
            d = b - a
            t = np.clip(((points[:, :2] - a) @ d) / max(d @ d, 1e-9), 0, 1)
            near |= np.linalg.norm(points[:, :2] - a - t[:, None] * d, axis=1) < .6
        # A hill over the ground of the players may become round.
        least, level = np.full(len(points), np.inf), np.zeros(len(points))
        for x, y, z in middles:
            d = (points[:, 0] - x) ** 2 + (points[:, 1] - y) ** 2
            level = np.where(d < least, z, level)
            least = np.minimum(least, d)
        return (inside | near) & (points[:, 2] < level + 1.5)

    def wider(points):
        """How many times longer the edges may be. Rock far from the ground of the players has larger faces."""
        least = np.full(len(points), np.inf)
        for x, y, _ in middles:
            least = np.minimum(least, (points[:, 0] - x) ** 2 + (points[:, 1] - y) ** 2)
        return np.clip(np.sqrt(least) / 25, 1, 5)
    return test, wider


def under(export, rooms, points, reach=1.3):
    """Whether something that people built lies less than `reach` metres above each point."""
    covered = np.zeros(len(points), bool)
    for file in sorted(export.glob(rooms + '.glb')):
        facts, meshes = room_file.read(file)
        for mesh in meshes:
            name = str(mesh['texture']).lower()
            if name in KINDS or not name.startswith(('lda_flr', 'lda_trim', 'lda_wall', 'lda_stone', 'lda_unwal', 'lts_unwal', 'lza_wall')) or not len(mesh['faces']):
                continue
            corners = np.asarray(mesh['points'], float)[np.asarray(mesh['faces'])] + np.asarray(facts['room_offset'])
            low, high = corners.reshape(-1, 3).min(0), corners.reshape(-1, 3).max(0)
            near = np.flatnonzero(((points[:, :2] > low[:2]) & (points[:, :2] < high[:2])).all(1) & (points[:, 2] < high[2]) & (points[:, 2] > low[2] - reach))
            for a, b, c in corners if len(near) else []:
                u, v = b - a, c - a
                size = u[0] * v[1] - u[1] * v[0]
                if abs(size) < 1e-6:
                    continue
                d = points[near] - a
                s, t = (d[:, 0] * v[1] - d[:, 1] * v[0]) / size, (u[0] * d[:, 1] - u[1] * d[:, 0]) / size
                over = s * u[2] + t * v[2] - d[:, 2]
                covered[near[(s >= 0) & (t >= 0) & (s + t <= 1) & (over > (.004 if name.startswith('lda_flr') else .02)) & (over < reach)]] = True
    return covered


def shaped(paint, points, faces, extra, owner, rim):
    """Gives clay, bark and stone their dents. Borders stay where they are."""
    normals = normals_of(points, faces)
    free = away(points, faces, rim, .8) / .8
    free = free * free * (3 - 2 * free)
    corner = faces.reshape(-1)
    uv = extra[..., :2].reshape(-1, 2)
    if paint == 'dan_cliff':
        field, _ = wild.folds()
        push = sampled(wild.shape_of(field, wild.CLIFF), uv[:, 0] / wild.REPEAT, uv[:, 1])
        push = np.bincount(corner, push, len(points)) / np.maximum(np.bincount(corner, minlength=len(points)), 1) - .10
    elif paint == 'dan_bark':
        push = .045 * lumps(points * [1, 1, .35], .55, 7) + .018 * lumps(points * [1, 1, .5], .2, 8)
    else:
        push = .07 * lumps(points, 1.9, 1) + .035 * lumps(points, .55, 3)
        for size_m, deep, seed in ((1.6, .13, 4), (.75, .06, 5)):      # Broken faces with sharp hollows between them.
            push += deep * (np.minimum(abs(lumps(points * [1, 1, .55], size_m, seed)) * 2.5, 1) - .7)
        size = np.bincount(owner, np.linalg.norm(np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]]), axis=1) / 2)
        small = np.zeros(len(points))
        small[corner] = np.repeat(np.clip(np.sqrt(size) / 6, .12, 1)[owner], 3)      # A small stone gets small dents.
        push *= small
    return points + normals * (push * free)[:, None]


def build(area, export, mod, outline):
    pattern, bridges = AREAS[area]
    rooms, hide = {}, {}
    on_path, wider = walked(outline)
    never = lambda p: np.zeros(len(p), bool)
    for picture, (paint, limit, round_) in KINDS.items():
        found = gather(export, pattern, picture)
        if not found:
            continue
        points, faces, extra, owner, meshes = found
        points, faces, extra, owner, rim = divide(points, faces, extra, owner, limit, round_, on_path if paint == 'dan_meadow' else never,
                                                    None if area == 'aa' or paint == 'dan_meadow' else wider)
        if paint == 'dan_meadow' and area != 'ac':         # Smaller faces along the edge of arches and paving, so that the bare soil under them has a close edge.
            spots = np.concatenate([points, points[faces].mean(1)])
            dark = under(export, pattern, spots)
            grid = lambda p: np.floor(p[:, :2] / .5).astype(np.int64)
            code = lambda c: c[:, 0] * 1000003 + c[:, 1]
            around = lambda p: np.unique(np.concatenate([code(grid(p) + [i, j]) for i in range(-3, 4) for j in range(-3, 4)]))
            near = np.intersect1d(around(spots[dark]), around(spots[~dark]))
            points, faces, extra, owner, rim = divide(points, faces, extra, owner, limit, 0, never, lambda p: np.where(np.isin(code(grid(p)), near), .2, 1.))
        if paint == 'dan_cliff':
            points = relaxed(points, faces, rim, 14)
        normals = normals_of(points, faces)
        if paint != 'dan_meadow':
            points = shaped(paint, points, faces, extra, owner, rim)
            normals = normals_of(points, faces)
        up = normals[faces].mean(1)[:, 2]
        v = extra[..., 1].mean(1) % 1
        turf = (paint == 'dan_cliff') & (up > .35) & ((v > .84) | (v < .10))
        lip = (paint == 'dan_cliff') & ~turf & (v > .79)
        middle = points[faces].mean(1)
        for x, y, a, b in bridges:                         # No grass hangs under the bridge.
            lip &= ~((abs(middle[:, 0] - x) < a) & (abs(middle[:, 1] - y) < b))
        if turf.any() and area != 'ac':                    # The bank of the river passes under a bridge, where nothing grows either.
            rows = np.flatnonzero(turf)
            for way in [(0, 0)] + [(.45 * np.cos(k * np.pi / 4), .45 * np.sin(k * np.pi / 4)) for k in range(8)]:
                turf[rows] &= ~under(export, pattern, middle[rows] + [*way, 0])
        bare = np.zeros(len(faces), bool)
        if paint == 'dan_meadow' and area != 'ac':   # Plants on the soil under an arch would grow through it.
            bare = under(export, pattern, points)[faces].any(1) | under(export, pattern, middle)
            for x, y, a, b in bridges:                     # A plant just beside a bridge would lean through its kerb.
                rows = np.flatnonzero((abs(middle[:, 0] - x) < a) & (abs(middle[:, 1] - y) < b))
                for turn in np.arange(8) * np.pi / 4:
                    bare[rows] |= under(export, pattern, middle[rows] + .45 * np.array([np.cos(turn), np.sin(turn), 0]))
            print(bare.sum(), 'faces of the soil lie under a building')
        for number, mesh in enumerate(meshes):
            hide.setdefault(mesh['room'], []).append(mesh['number'])
            for name, chosen in ((paint, ~turf & ~lip & ~bare), ('dan_bed', bare), ('dan_meadow', turf), ('dan_lip', lip)):
                rows = (owner == number) & chosen
                if not rows.any():
                    continue
                if name == 'dan_lichen' and area in SPRAY and np.hypot(*(middle[rows, :2].mean(0) - SPRAY[area][:2])) < SPRAY[area][2]:
                    name = 'dan_spraymoss'
                corner = faces[rows].reshape(-1)
                e = extra[rows].reshape(-1, 7)
                uv = points[corner, :2] / 3 if name in ('dan_meadow', 'dan_bed') else e[:, :2] * 2 if name == 'dan_lip' else e[:, :2] / ([wild.REPEAT, 1] if paint == 'dan_cliff' else [1, 1])
                if name in ('dan_lichen', 'dan_spraymoss'):
                    axis, p = abs(e[:, 4:]).argmax(1), points[corner] / wild.STONE[0]
                    uv = np.where((axis == 0)[:, None], p[:, [1, 2]], np.where((axis == 1)[:, None], p[:, [0, 2]] + .37, p[:, :2] + .61))
                data = np.concatenate([points[corner] - mesh['offset'], normals[corner], uv, e[:, 2:4]], 1)
                same, index = np.unique(np.round(data, 6), axis=0, return_inverse=True)
                rooms.setdefault(mesh['room'], []).append(lightmap.slim(dict(name=f"{name}-{mesh['node']}", texture=name, template=mesh['number'], lightmap=mesh['light'],
                    points=same[:, :3], normals=same[:, 3:6] / np.linalg.norm(same[:, 3:6], axis=1)[:, None], uv=same[:, 6:8], uv2=same[:, 8:], faces=index.reshape(-1, 3)), .012))
        print(paint, len(faces), 'triangles')
    more, gone = building.parts(export, pattern, materials.TILE)
    for room in gone:
        rooms.setdefault(room, []).extend(more.get(room, []))
    for room in gone:
        hide.setdefault(room, []).extend(gone[room])
    if area == 'ac':                                       # The old trees around the ruins.
        for room, trees in grove.wood(export, materials.TILE['dan_oldbark']).items():
            rooms.setdefault(room, []).extend(trees)
    for room in LEFT_OUT:
        if (export / f'{room}.glb').exists():
            hide[room] = [mesh['kjk_index'] for mesh in room_file.read(export / f'{room}.glb')[1] if mesh['texture'] == 'lda_grass07']
    (mod / 'rooms').mkdir(exist_ok=True)
    for room in hide:
        path = mod / 'rooms' / f'{room}.glb'
        room_file.write(path, sorted(set(hide[room])), rooms.get(room, []), small=True)
        print(room, sum(len(m['faces']) for m in rooms.get(room, [])), 'triangles,', round(path.stat().st_size / 1e6, 1), 'MB')


if __name__ == '__main__':
    build(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
