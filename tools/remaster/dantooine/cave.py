"""Builds the Crystal Cave of Dantooine (`danm14ae`).

    cave.py <export of the original rooms> <mod folder>

The rock and the floor start as the original's own faces. They are divided finely over both rooms at once, and the rock
breaks into slabs, ledges and cracks. Every crystal keeps its place, its size and its colour. Collision does not change,
so the floor keeps its height to within 3 centimetres, and the rock only moves away from the players.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import land  # noqa: E402
import lightmap  # noqa: E402
import room_file  # noqa: E402

ROOMS = ('m14ae_01a', 'm14ae_02a')
ROCK, FLOOR = 'lko_cliff01', 'lrk_flr03'
GONE = ('lko_moss01', 'lda_ultimate1', 'lda_ultimate2', 'lda_ultimate3')     # Flat pictures of lichen and of crystal dust. Real ones take their place.
CRYSTALS = dict(lda_crystalblue='cav_blue', lda_crystalgrn='cav_green', lda_crystalred='cav_red', lda_crystalylw='cav_yellow', lda_crystalprpl='cav_violet')
# The light that each kind of crystal gives, linear. The original's light textures show these colours on its rock.
SHED = dict(cav_blue=(.075, .30, .35), cav_green=(.42, .74, .24), cav_red=(1., .27, .09), cav_yellow=(.95, .72, .28), cav_violet=(.70, .22, .68))
WATER = 7.05                # The height of the pool.


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def turned(points, seed):
    """The points turned at random, so that the noise of each size runs along axes of its own."""
    way, _ = np.linalg.qr(np.random.default_rng(seed).normal(size=(3, 3)))
    return points @ way.T


def noise(points, size, seed):
    return land.lumps(turned(points, seed), size, seed)


def slabs(points, size, seed, edge=.07):
    """Broken rock. Space is cut into pieces of about `size` metres, and each piece has a flat face with a slant of its own. Returns the height
    of the faces, from about -1 to 1, and how close each point is to a joint between two pieces, from 0 to 1."""
    p = points / size
    base = np.floor(p).astype(np.int64)
    best, second, value = np.full(len(p), 9.), np.full(len(p), 9.), np.zeros(len(p))
    total, weight = np.zeros(len(p)), np.zeros(len(p))

    def chance(c, k):
        h = (c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ c[:, 2] * 83492791 ^ (seed * 31 + k) * 2654435) & 0xffffffff
        h = (h ^ h >> 13) * 1274126177 & 0xffffffff
        return ((h ^ h >> 16) & 0xffff) / 65535
    cells = [base + [i, j, k] for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]
    spots = [c + np.stack([chance(c, k) for k in range(3)], 1) * .9 + .05 for c in cells]
    far = [np.linalg.norm(p - s, axis=1) for s in spots]
    for d in far:
        second = np.where(d < best, best, np.minimum(second, d))
        best = np.minimum(best, d)
    for c, s, d in zip(cells, spots, far):
        slant = np.stack([chance(c, k) for k in (4, 5, 6)], 1) * 2 - 1
        value = (chance(c, 3) * 2 - 1) * .6 + ((p - s) * slant).sum(1) * .9
        w = np.exp(-(d - best) / edge)
        total += w * value
        weight += w
    return total / weight, np.exp(-(second - best) / .09)


def carve(points, normals, small):
    """How far the rock moves along its normals. A positive number comes toward the player."""
    warp = np.stack([noise(points, 2.6, 41 + k) for k in range(3)], 1)
    at = points + .55 * warp
    flat = np.array([1, 1, 1.9])                            # The layers of the rock lie flat, so its pieces are wider than they are tall.
    big, joint = slabs(at * flat, 2.3, 3)
    mid, seam = slabs((at + .15 * warp) * flat, .85, 5)
    tiny, _ = slabs(points * flat, .34, 7, .12)
    layer = at[:, 2] / .62 + .7 * noise(points, 5., 9)
    step = layer - np.floor(layer)
    ledge = (smooth(.0, .16, step) - smooth(.55, 1., step)) * (1 - abs(normals[:, 2]))
    move = .30 * big + .13 * mid + .045 * tiny + .10 * ledge - .16 * joint - .07 * seam + .05 * noise(points, .5, 11) + .25 * noise(points, 6., 13)
    move = move - .26
    move = np.where(move > .03, .03 + .15 * (move - .03), move)           # Rock that comes into the cave would get into the way of the camera.
    return move * small


def gather(export):
    """All faces of the rock and the floor, in the area's own metres, as one surface."""
    corners, owner, meshes = [], [], []
    for room in ROOMS:
        facts, all_meshes = room_file.read(export / f'{room}.glb')
        for mesh in all_meshes:
            if mesh['texture'] not in (ROCK, FLOOR) or not len(mesh['faces']):
                continue
            f = np.asarray(mesh['faces'])
            p = np.asarray(mesh['points'], float)[f] + np.asarray(facts['room_offset'])
            corners.append(np.concatenate([p, np.asarray(mesh['uv2'], float)[f]], 2))
            owner.append(np.full(len(f), len(meshes)))
            meshes.append(dict(room=room, offset=np.asarray(facts['room_offset'], float), number=mesh['kjk_index'], light=mesh['lightmap'], node=mesh['node'], rock=mesh['texture'] == ROCK))
    corners, owner = np.concatenate(corners), np.concatenate(owner)
    key, faces = np.unique(np.round(corners[..., :3].reshape(-1, 3) / .004).astype(np.int64), axis=0, return_inverse=True)
    faces = faces.reshape(-1, 3)
    points = np.zeros((len(key), 3))
    points[faces.reshape(-1)] = corners[..., :3].reshape(-1, 3)
    a, b, c = (points[faces[:, k]] for k in range(3))
    good = np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-7
    return points, faces[good], corners[good][..., 3:], owner[good], meshes


def shell(export):
    """The divided and broken surface of the whole cave."""
    points, faces, extra, owner, meshes = gather(export)
    rock = np.array([m['rock'] for m in meshes])
    path = points[np.unique(faces[~rock[owner]])]
    grid = {}
    for x, y, z in path:
        grid.setdefault((int(x // 2), int(y // 2)), []).append(z)
    level = float(np.median(path[:, 2]))
    wider = lambda p: np.clip((p[:, 2] - level - 3) / 4, 1, 2.2)           # Rock far over the players has larger faces.
    points, faces, extra, owner, rim = land.divide(points, faces, extra, owner, .27, .6, lambda p: np.zeros(len(p), bool), wider)
    corner = faces.reshape(-1)
    count = np.maximum(np.bincount(corner, minlength=len(points)), 1)
    hard = np.bincount(corner, np.repeat(rock[owner], 3), len(points)) / count        # 1 on the rock, 0 on the floor and between them on their border.
    still = rim | (hard < 1)
    points = land.relaxed(points, faces, still, 6)
    normals = land.normals_of(points, faces)
    free = smooth(0, 1, land.away(points, faces, still, .7) / .7)
    size = np.bincount(owner, np.linalg.norm(np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]]), axis=1) / 2)
    small = np.zeros(len(points))
    small[corner] = np.repeat(np.clip(np.sqrt(size) / 9, .12, 1)[owner], 3)          # A thin spike of rock gets small dents.
    low, high = np.full((len(meshes), 3), np.inf), np.full((len(meshes), 3), -np.inf)
    for k in range(3):
        np.minimum.at(low[:, k], np.repeat(owner, 3), points[corner, k])
        np.maximum.at(high[:, k], np.repeat(owner, 3), points[corner, k])
    wide = high - low                                        # A column is a mesh that is much taller than it is wide.
    column = np.zeros(len(points))
    column[corner] = np.repeat((wide[:, 2] > 1.7 * wide[:, :2].max(1))[owner], 3)
    from scipy.spatial import cKDTree
    ground = points[hard == 0]
    far, which = cKDTree(ground[:, :2]).query(points[:, :2])
    foot = smooth(.1, 1.1, points[:, 2] - ground[which, 2])   # The rock hardly moves at its foot. The floor runs on behind it, and nobody may see that.
    small = small * np.where(far < 1.5, .15 + .85 * foot, 1)
    thin = np.maximum(smooth(.5, .3, small), column)                           # Columns and hanging spikes are dripstone. Water built them up in ribs that run down.
    flute = .030 * noise(points * [1, 1, .10], .22, 21) + .050 * noise(points * [1, 1, .16], .55, 23) + .016 * np.sin(points[:, 2] * 15 + 3 * noise(points, .9, 25)) - .02
    move = np.where(hard == 1, carve(points, normals, small) * (1 - thin) + flute * np.clip(small * 2.5, .2, 1) * thin, 0)
    ground = .030 * noise(points, 1.1, 17) + .012 * noise(points, .35, 19) - .012
    move = np.where(hard == 0, ground, move) * free
    edge, _, _ = land.edges_of(faces, len(points))           # Neighbours share a little of their move, so that no thin face folds over.
    sums = np.bincount(edge[:, 0], move[edge[:, 1]], len(points)) + np.bincount(edge[:, 1], move[edge[:, 0]], len(points))
    move = np.where(hard == 1, .55 * move + .45 * sums / np.maximum(np.bincount(edge.reshape(-1), minlength=len(points)), 1), move)
    points = points + normals * move[:, None]
    seam = (hard > 0) & (hard < 1) & ~rim                     # The line where the rock meets the mud is no longer straight.
    points[seam] += np.stack([.10 * noise(points[seam], .8, 31), .10 * noise(points[seam], .8, 33), .07 * noise(points[seam], .5, 35) + .02], 1)
    return dict(points=points, faces=faces, uv2=extra[..., :2], owner=owner, meshes=meshes, normals=land.normals_of(points, faces), hard=hard)


def parts(points, faces):
    """The faces of each connected part."""
    key, name = np.unique(np.round(points / .002).astype(np.int64), axis=0, return_inverse=True)
    name = name.reshape(-1)
    label, corner = np.arange(len(key)), name[faces]
    while True:
        before = label.copy()
        np.minimum.at(label, corner.ravel(), np.repeat(label[corner].min(1), 3))
        label = label[label]
        if (label == before).all():
            break
    group = label[corner[:, 0]]
    return [faces[group == g] for g in np.unique(group)]


def shard(rng, foot, way, long, wide):
    """One six-sided crystal. Its sides have different widths, its edges are cut off, and its point stands out of the middle."""
    side = unit(np.cross(way, [.3, .2, .93] if abs(way[2]) < .9 else [1., 0, 0]))
    other = np.cross(way, side)
    turn = np.sort(np.arange(6) / 6 * 2 * np.pi + rng.uniform(-.24, .24, 6)) + rng.uniform(0, 6)
    size = wide * rng.uniform(.82, 1.06, 6)
    ring = (np.cos(turn) * size)[:, None] * side + (np.sin(turn) * size)[:, None] * other
    cut = rng.uniform(.06, .13)                               # The share of each side that its cut edge takes.
    low = np.stack([ring * (1 - cut) + np.roll(ring, 1, 0) * cut, ring * (1 - cut) + np.roll(ring, -1, 0) * cut], 1).reshape(-1, 3)
    neck = np.repeat(np.minimum(long * rng.uniform(.70, .84) + wide * rng.uniform(-.55, .55, 6), long * .93), 2)
    top = foot + way * long + (side * rng.uniform(-.35, .35) + other * rng.uniform(-.35, .35)) * wide
    high = foot + low + way * neck[:, None]
    low = foot + low * .88
    tip = top + (high - top) * .07                            # The very point is a little blunt.
    faces = []
    for i in range(12):
        j = (i + 1) % 12
        faces += [(low[i], low[j], high[j]), (low[i], high[j], high[i]), (high[i], high[j], tip[j]), (high[i], tip[j], tip[i]), (tip[i], tip[j], top)]
    corner = np.array(faces)
    flat = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    keep = np.linalg.norm(flat, axis=1) > 1e-10
    for i in range(12):                                       # The two halves of a side share a normal, so that no line crosses it.
        for k in (0, 2):
            flat[5 * i + k:5 * i + k + 2] = flat[5 * i + k:5 * i + k + 2].sum(0)
    flat = unit(flat)
    middle = foot + way * ((corner.mean(1) - foot) @ way)[:, None]
    if ((corner.mean(1) - middle) * flat).sum() < 0:
        corner, flat = corner[:, ::-1], -flat
    corner, flat = corner[keep], flat[keep]
    points = corner.reshape(-1, 3)
    around = np.repeat(np.repeat(np.arange(12), 5)[keep], 3)
    across = ((points - foot) @ side) + ((points - foot) @ other) * .6
    wide_side = around % 2 == 1                               # Each side takes the dark or the bright half of the picture. The narrow cut edges are bright.
    turn_ = (around // 2 + (np.repeat(np.repeat(np.tile([0, 0, 1, 1, 1], 12), 1)[keep], 3))) % 2
    half = np.where(wide_side, turn_, 1)
    start = {k: across[around == k].min() for k in np.unique(around)}
    inside = (across - np.array([start[k] for k in around])) / 1.1
    shift = rng.uniform(.03, .10, 12)[around]
    uv = np.stack([.5 * half + np.minimum(shift + inside, .46), np.clip((points - foot) @ way / long, .004, .996)], 1)
    return points, np.repeat(flat, 3, 0), uv


def spires(points, faces):
    """The original's clusters are single mounds with sharp points and an open foot. Returns the middle of the foot and the points, or nothing
    for a loose crystal, which is closed."""
    key, name = np.unique(np.round(points / .002).astype(np.int64), axis=0, return_inverse=True)
    name = name.reshape(-1)
    corner, tris = name[faces], points[faces]
    edge, uses = np.unique(np.sort(np.concatenate([corner[:, [0, 1]], corner[:, [1, 2]], corner[:, [2, 0]]]), 1), axis=0, return_counts=True)
    rim = np.unique(edge[uses == 1])
    if not len(rim):
        return None
    turn = np.zeros(len(key))
    for i in range(3):
        a, b = unit(tris[:, (i + 1) % 3] - tris[:, i]), unit(tris[:, (i + 2) % 3] - tris[:, i])
        np.add.at(turn, corner[:, i], np.degrees(np.arccos(np.clip((a * b).sum(1), -1, 1))))
    place = np.zeros((len(key), 3))
    place[name] = points
    used = np.unique(corner)
    foot = place[rim].mean(0)
    near_ = {k: set() for k in used}
    for a, b in edge:
        near_[a].add(b), near_[b].add(a)
    out = np.linalg.norm(place - foot, axis=1)
    tips = []                                                 # A blade ends in a sharp point or in a blunt one, which lies farther out than all the corners round it.
    for k in sorted(np.setdiff1d(used, rim), key=lambda k: -out[k]):
        if turn[k] < 195 or (turn[k] < 330 and out[k] > .30 * out[used].max() and all(out[k] >= out[j] for j in near_[k])):
            if all(np.linalg.norm(place[k] - t) > .16 * out[used].max() for t in tips):
                tips.append(place[k])
    return foot, np.array(tips).reshape(-1, 3)


def clusters(rng, export, near):
    """The shards of all crystals, as (paint, original mesh, shard), and the large crystals that give light."""
    facts, meshes = room_file.read(export / f'{ROOMS[1]}.glb')
    made, lamps = [], []
    for mesh in meshes:
        if mesh['texture'] not in CRYSTALS:
            continue
        skin, number, all_points = CRYSTALS[mesh['texture']], mesh['kjk_index'], np.asarray(mesh['points'], float) + np.asarray(facts['room_offset'])
        for faces in parts(all_points, np.asarray(mesh['faces'])):
            found = spires(all_points, faces)
            if found and len(found[1]):
                foot, tips = found
                tall = np.linalg.norm(tips - foot, axis=1).max()
                lamps.append((skin, foot, unit((tips - foot).sum(0)), tall, len(tips)))
                for tip in tips:
                    start = foot + unit(rng.normal(0, 1, 3)) * tall * .07
                    way, long = unit(tip - start), np.linalg.norm(tip - start)
                    wide = tall * rng.uniform(.100, .135) * (.45 + .55 * long / tall) * min(1.12 / tall ** .40, 1.15)      # The blades of a tall cluster are slimmer.
                    made.append((skin, number, shard(rng, start - way * tall * .12, way, long + tall * .12, wide)))
                    for _ in range(rng.integers(3, 7) if long > .4 else rng.integers(0, 3)):      # Young crystals crowd round the foot of each large one.
                        lean, off = unit(way + rng.normal(0, .45, 3)), unit(np.cross(way, unit(rng.normal(0, 1, 3))))
                        size = long * rng.uniform(.08, .34)
                        made.append((skin, number, shard(rng, start + off * wide * rng.uniform(.8, 2.0) - lean * size * .15, lean, size * 1.15, size * rng.uniform(.11, .20))))
                continue
            points = np.unique(all_points[faces.ravel()].round(4), axis=0)
            middle = points.mean(0)
            axes = np.linalg.svd(points - middle, full_matrices=False)[2]
            at = (points - middle) @ axes.T
            long = max(np.ptp(at[:, 0]), .03)
            way = axes[0] if axes[0][2] > 0 else -axes[0]
            lies = near(middle)
            way = unit(way - lies[1] * (way @ lies[1]) * .8)
            made.append((skin, number, shard(rng, lies[0] - way * long / 2 + lies[1] * long * .05, way, long, long * rng.uniform(.12, .22))))
    return made, lamps


def dust(rng, export, lamps, near):
    """Splinters on the ground where the original has flat pictures of coloured dust."""
    facts, meshes = room_file.read(export / f'{ROOMS[1]}.glb')
    feet = np.array([l[1] for l in lamps])
    first = {CRYSTALS[m['texture']]: m['kjk_index'] for m in meshes if m['texture'] in CRYSTALS}
    out = []
    for mesh in meshes:
        if not str(mesh['texture']).startswith('lda_ultimate'):
            continue
        tris = (np.asarray(mesh['points'], float) + np.asarray(facts['room_offset']))[np.asarray(mesh['faces'])]
        area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) / 2
        for tri, count in zip(tris, rng.poisson(area * 15)):
            for a, b in rng.uniform(0, 1, (count, 2)):
                a, b = (1 - a, 1 - b) if a + b > 1 else (a, b)
                at = tri[0] + a * (tri[1] - tri[0]) + b * (tri[2] - tri[0])
                gap = np.linalg.norm(feet - at, axis=1)
                if rng.uniform() > np.exp(-gap.min() / 1.1) + .05:        # The splinters lie close to the crystal that they broke from.
                    continue
                place, up = near(at)
                way = unit(rng.normal(0, 1, 3))
                way = unit(way - (way @ up) * up * .9)
                long = rng.uniform(.02, .085)
                skin = lamps[gap.argmin()][0]
                out.append((skin, first[skin], shard(rng, place + up * .008 - way * long / 2, way, long, long * rng.uniform(.13, .24))))
    return out


def tube(path, radius, sides, wobble, seed):
    """A round body along a path. Dripstone and stalagmites use it."""
    t = np.arange(sides) / sides * 2 * np.pi
    grid = path[:, None] + np.stack([np.cos(t), np.sin(t), 0 * t], 1)[None] * radius[:, None, None]
    points = grid.reshape(-1, 3)
    points[:, :2] += (points[:, :2] - np.repeat(path[:, :2], sides, 0)) * (wobble * land.lumps(points * [1, 1, .5], .11, seed))[:, None]
    i, j = np.meshgrid(np.arange(len(path) - 1), np.arange(sides), indexing='ij')
    a, b = i * sides + j, i * sides + (j + 1) % sides
    faces = np.concatenate([np.stack([a, b, a + sides], -1).reshape(-1, 3), np.stack([b, b + sides, a + sides], -1).reshape(-1, 3)])
    normals = land.normals_of(points, faces)
    if ((points - np.repeat(path, sides, 0)) * normals).sum() < 0:
        faces, normals = faces[:, ::-1], -normals
    return points, normals, faces


def dripstone(rng, cave):
    """Stalactites under the roof, and a stalagmite under some of them. They hang above the heads of the characters."""
    roof = np.flatnonzero((cave['normals'][:, 2] < -.72) & (cave['hard'] == 1))
    at = cave['points'][roof]
    chance = smooth(.05, .8, noise(at, 2.6, 71) + .4 * noise(at, .8, 73))
    picked = roof[rng.uniform(0, 1, len(roof)) < chance * .075]
    floor = cave['points'][cave['hard'] < .5]
    cells = {}
    for index, key in enumerate(zip(*(np.floor(floor[:, :2]).astype(int)).T.tolist())):
        cells.setdefault(key, []).append(index)
    out = []
    for index in picked:
        top = cave['points'][index]
        x, y = int(np.floor(top[0])), int(np.floor(top[1]))
        below = [floor[k][2] for i in (-1, 0, 1) for j in (-1, 0, 1) for k in cells.get((x + i, y + j), ())]
        room = top[2] - max(below) if below else 9.
        long = min(rng.gamma(1.7, .20) + .07, room - 2.5, 1.9)
        if long < .07:
            continue
        straw = rng.uniform() < .45                           # A young one is a thin tube of one width.
        t = np.linspace(-.18, 1, 12)
        wide = .012 + .008 * long if straw else (.030 + .13 * long) * rng.uniform(.7, 1.3)
        radius = wide * (np.clip(1 - t, 0, 1) ** (.25 if straw else 1.15) + .8 * smooth(.3, -.18, t)) * (1 + (.03 if straw else .10) * np.sin(t * 21 + rng.uniform(0, 6)))
        lean = rng.normal(0, .035, 2)
        path = top + np.stack([lean[0] * t * long, lean[1] * t * long, -t * long], 1)
        out.append((index, *tube(path, radius + .002, 6 if straw else 12, .0 if straw else .35, int(index))))
    return out


def loose(rng, cave, feet):
    """Loose stones and stalagmites. They gather at the foot of the walls, where nobody walks. Only small stones lie in the open."""
    from scipy.spatial import cKDTree
    ground = np.flatnonzero((cave['hard'] == 0) & (cave['normals'][:, 2] > .75))
    steep = np.flatnonzero((cave['hard'] == 1) & (cave['normals'][:, 2] < .45) & (cave['normals'][:, 2] > -.5))
    tree = cKDTree(cave['points'][steep])
    gap, which = tree.query(cave['points'][ground])
    toward = ((cave['points'][ground] - cave['points'][steep[which]]) * cave['normals'][steep[which]]).sum(1)
    ground, gap = ground[toward > -.05], gap[toward > -.05]     # The floor runs on behind the walls, where nobody sees a stone.
    out = []
    for index, far in zip(ground, gap):
        edge = np.exp(-far / .40)
        if rng.uniform() > .020 + .42 * edge:
            continue
        at = cave['points'][index]
        tall = edge > .30 and at[2] > WATER + .1 and rng.uniform() < .09
        if tall:
            long = rng.uniform(.18, .95)
            t = np.linspace(0, 1, 13)
            radius = (.045 + .15 * long) * (np.clip(1 - t, 0, 1) ** .75 + .5 * np.exp(-t * 9)) * (1 + .07 * np.sin(t * 24 + rng.uniform(0, 6))) + .003
            lean = rng.normal(0, .05, 2)
            path = at + np.stack([lean[0] * t * long, lean[1] * t * long, t * long - .06], 1)
            out.append((index, *tube(path, radius, 14, .30, int(index))))
            continue
        size = min(rng.gamma(1.5, .035) + .012, .035 + .24 * edge)
        rows, sides = (7, 9) if size > .07 else (4, 6)
        t, turn = np.linspace(0, np.pi, rows), np.arange(sides) / sides * 2 * np.pi
        grid = np.stack([np.sin(t)[:, None] * np.cos(turn), np.sin(t)[:, None] * np.sin(turn), np.repeat(-np.cos(t)[:, None], sides, 1)], -1).reshape(-1, 3)
        grid = grid * size * rng.uniform(.6, 1.2, 3) * [1, 1, .75]
        for _ in range(8):                                    # Flat cuts give a stone its broken faces.
            way = unit(rng.normal(0, 1, 3))
            grid -= np.maximum(grid @ way - size * rng.uniform(.40, .72), 0)[:, None] * way
        points = grid + at + [0, 0, size * .18]
        i, j = np.meshgrid(np.arange(rows - 1), np.arange(sides), indexing='ij')
        a, b = i * sides + j, i * sides + (j + 1) % sides
        faces = np.concatenate([np.stack([a, b, a + sides], -1).reshape(-1, 3), np.stack([b, b + sides, a + sides], -1).reshape(-1, 3)])
        u, v, w = (points[faces[:, k]] for k in range(3))
        faces = faces[np.linalg.norm(np.cross(v - u, w - u), axis=1) > 1e-9]
        out.append((index, points, land.normals_of(points, faces), faces))
    return out


def light_file(path, lamps, along):
    """One lamp for each group of crystals. The original's rooms have no other light but the day at the mouth of the cave."""
    line = lambda v: '[' + ', '.join(f'{x:.3f}' for x in v) + ']'
    groups = []
    for skin, foot, way, tall, tips in sorted(lamps, key=lambda l: -l[3]):
        for g in groups:
            if g['skin'] == skin and np.linalg.norm(g['at'] - foot) < 1.3:
                share = tall ** 2 / (g['size'] + tall ** 2)
                g['at'], g['way'], g['size'] = g['at'] * (1 - share) + (foot + way * tall * .6) * share, g['way'] + way, g['size'] + tall ** 2
                break
        else:
            groups.append(dict(skin=skin, at=foot + way * tall * .6, way=way.copy(), size=tall ** 2))
    text = '# Written by tools/remaster/dantooine/cave.py.\n'
    for room, level in LEVELS.items():
        text += f'\n[[level]]\nroom = "{room}"\nlevel = {level}\n'
    lit = []
    for g in groups:
        power = POWER * min(g['size'], 5.) ** .50
        lit.append(dict(at=g['at'] + unit(g['way']) * .12, colour=np.array(SHED[g['skin']]) * power, radius=float(np.clip(3.2 + 2.2 * np.sqrt(g['size']), 3.4, 9.)), aim=unit(g['way']), cone=-1., air=.6))
    lit += MOUTH + [dict(at=p, colour=DIM, radius=15., aim=(0, 0, -1), cone=-1., air=1.) for p in along]
    for x, y, z in HIDDEN:                                   # The original's own lamps at the crystals and over the mouth give way to ours.
        text += f'\n[[change]]\ntexture = "hidden lamp"\nnear = {line((x, y, z))}\nwithin = 0.6\nstrength = 0.0\nreason = "The new lamps take its place."\n'
    for lamp in lit:
        text += '\n[[placed]]\n' + ''.join(f'{k} = {line(v) if np.ndim(v) else round(float(v), 3)}\n' for k, v in lamp.items()) + 'reason = "The light of a group of crystals."\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return len(lit)


LEVELS = {'m14ae_01a': .190, 'm14ae_02a': .290}
POWER = .36
# The low sun falls into the mouth of the cave and lights the bend behind it gold. The colour is that of the original's own lamp there.
MOUTH = [dict(at=(2.3, 152.8, 9.6), colour=(2.3, 1.75, .88), radius=13., aim=(.95, -.25, -.15), cone=-1., air=1.), dict(at=(.3, 155., 9.6), colour=(1.7, 1.28, .62), radius=7., aim=(0, 0, 1), cone=-1., air=.6)]
# The original has a faint grey light in the whole first passage, which shows the way. These soft lamps have no source that can be seen.
DIM, EVERY = (.085, .084, .094), 8.5


HIDDEN = [(-2.116, 152.258, 18.040), (125.578, 187.885, 8.247), (108.147, 180.644, 8.197), (118.054, 181.749, 8.067), (109.977, 191.853, 9.650), (124.516, 185.005, 8.020),
          (110.803, 199.363, 9.182), (111.831, 188.494, 10.452), (161.964, 199.025, 117.106), (115.950, 198.046, 8.481), (105.390, 181.052, 8.301), (108.651, 190.732, 9.828), (108.487, 188.367, 9.720)]


def passage(cave):
    """Places in the air along the first passage, a little under the roof."""
    floor = cave['points'][(cave['hard'] == 0) & (cave['normals'][:, 2] > .8)]
    roof = cave['points'][(cave['hard'] == 1) & (cave['normals'][:, 2] < -.5)]
    out = []
    for x in np.arange(18., 98., EVERY):
        ground, over = floor[abs(floor[:, 0] - x) < .8], roof[abs(roof[:, 0] - x) < .8]
        y = np.median(ground[:, 1])
        near_ = lambda p: p[abs(p[:, 1] - y) < 1.5][:, 2]
        low, high = np.median(near_(ground)), (np.median(near_(over)) if len(near_(over)) else 11.)
        out.append((x, y, min(high - .6, low + 3.2)))
    return out


def build(export, mod):
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(14)
    cave = shell(export)
    points, faces, normals, owner, meshes = (cave[k] for k in ('points', 'faces', 'normals', 'owner', 'meshes'))
    print(len(faces), 'triangles of rock and floor')
    offsets = {m['room']: m['offset'] for m in meshes}
    rooms, hide = {r: [] for r in ROOMS}, {r: [] for r in ROOMS}
    first = np.zeros(len(points), int)
    light_at = np.zeros((len(points), 2))
    first[faces.reshape(-1)] = np.repeat(owner, 3)
    light_at[faces.reshape(-1)] = cave['uv2'].reshape(-1, 2)

    def add(room, name, paint, template, light, p, n, uv, uv2, f):
        """Joins equal corners and adds the mesh to the room."""
        data = np.concatenate([p - offsets[room], n, uv] + ([uv2] if light else []), 1)
        same, index = np.unique(np.round(data, 6), axis=0, return_inverse=True)
        mesh = dict(name=name, texture=paint, template=template, points=same[:, :3], normals=unit(same[:, 3:6]), uv=same[:, 6:8], faces=index.reshape(-1)[f])
        if light:
            mesh |= dict(lightmap=light, uv2=same[:, 8:10])
        rooms[room].append(mesh)

    for number, m in enumerate(meshes):
        hide[m['room']].append(m['number'])
        rows = owner == number
        corner = faces[rows].reshape(-1)
        paint = 'cav_rock' if m['rock'] else 'cav_floor'
        add(m['room'], f"{paint}-{m['node']}", paint, m['number'], m['light'], points[corner], normals[corner], points[corner, :2] / 3., cave['uv2'][rows].reshape(-1, 2), np.arange(len(corner)).reshape(-1, 3))
    for room in ROOMS:                                       # A lid of dark rock over each room closes the small gaps that the original has in its roof.
        mine = [k for k, m in enumerate(meshes) if m['room'] == room and m['rock']]
        rows = points[np.unique(faces[np.isin(owner, mine)])]
        low, high = rows.min(0) - 1, rows.max(0)
        number = mine[0]
        top = np.flatnonzero(first == number)
        top = top[points[top, 2].argmax()]
        corner = np.array([[low[0], low[1]], [low[0], high[1] + 1], [high[0] + 1, high[1] + 1], [high[0] + 1, low[1]]])
        p = np.column_stack([corner, np.full(4, high[2] + .2)])
        add(room, 'cav_rock-lid', 'cav_rock', meshes[number]['number'], meshes[number]['light'], p, np.tile([0., 0, -1], (4, 1)), corner / 3., np.tile(light_at[top], (4, 1)), np.array([[0, 1, 2], [0, 2, 3]]))
    tree = cKDTree(points)
    near = lambda p: (lambda k: (points[k], normals[k]))(tree.query(p)[1])
    shards, lamps = clusters(rng, export, near)
    grains = dust(rng, export, lamps, near)
    print(len(shards), 'crystals,', len(grains), 'splinters,', len(lamps), 'clusters')
    groups = {}
    for skin, number, (p, n, uv) in shards + grains:
        groups.setdefault((skin, number), []).append((p, n, uv))
    for (skin, number), rows in groups.items():
        p, n, uv = (np.concatenate([r[k] for r in rows]) for k in range(3))
        add(ROOMS[1], f'{skin}-{number}', skin, number, None, p, n, uv, None, np.arange(len(p)).reshape(-1, 3))
    for room in ROOMS:
        hide[room] += [m['kjk_index'] for m in room_file.read(export / f'{room}.glb')[1] if m['texture'] in CRYSTALS or m['texture'] in GONE]
    extra = {}                                               # Stones and dripstone take the light of the place where they stand.
    for index, p, n, f in dripstone(rng, cave) + loose(rng, cave, lamps):
        extra.setdefault(first[index], []).append((p, n, np.repeat(light_at[index][None], len(p), 0), f))
    for number, rows in extra.items():
        m, start = meshes[number], np.cumsum([0] + [len(r[0]) for r in rows])
        p, n, uv2 = (np.concatenate([r[k] for r in rows]) for k in range(3))
        add(m['room'], f"cav_stone-{m['node']}", 'cav_rock', m['number'], m['light'], p, n, p[:, :2] / 3., uv2, np.concatenate([r[3] + s for r, s in zip(rows, start)]))
    print(sum(len(r) for r in extra.values()), 'stones and dripstones;', light_file(mod / 'lights/danm14ae.toml', lamps, passage(cave)), 'lamps')
    for room in ROOMS:
        path = mod / 'rooms' / f'{room}.glb'
        room_file.write(path, sorted(set(hide[room])), rooms[room], small=True)
        print(room, sum(len(m['faces']) for m in rooms[room]), 'triangles,', round(path.stat().st_size / 1e6, 1), 'MB')


if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))
