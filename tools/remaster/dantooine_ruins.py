"""Rebuild the Rakatan ruins on Dantooine (`danm15`).

Every wall, column and beam starts as the original's own mesh and keeps its
place. Around the player's path the meshes are divided finely, and the heights
that `dantooine_ruins_paint.py` carves are pressed into them. The rest of the
great hall only gets the new stone. Broken stone lies along the walls. New
light textures hold the light of a lamp above each bay. Collision does not
change. Lengths are metres.
"""
import argparse
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

import dantooine_land as land
import dantooine_light
import optimize
import packed
from meshwork import average, borders, divide, face_normals, lattice, read, unit, weld
import dantooine_ruins_props as props
from dantooine_ruins_paint import METRES

MODULE = 'danm15'
SKINS = dict(lrk_trim01='ru_trim1', lrk_trim02='ru_trim2', lrk_trim03='ru_panel', lrk_rock03='ru_stone', lrk_flr01='ru_floor', lrk_flr04='ru_slab')
# The longest edge of the carved pieces near the player.
FINE = dict(ru_trim1=.15, ru_trim2=.15, ru_stone=.40)
# Edges that go up are half as long, because the mouldings lie flat.
STRETCH = np.array([.9, .9, 1.8])
# How far the merging of small triangles may move each surface.
land.SLACK.update(ru_trim1=.006, ru_trim2=.006, ru_stone=.008)
# The cross that the player walks through: low and high corners of its halls.
HALLS = (((138, 70), (157, 202)), ((100, 126.5), (195, 145)))
GROUND = 4.4
# The corners of one loose stone: 6 sides of 8 triangles.
CORNERS = 144
# The original's dark patches on the floor.
PATCH = 'lrk_rocky02'
COOL = np.array([.64, .62, 1.])
# Lamps above the bays: x, y and strength. The brightest ones hang where the
# original's floor is brightest. Those outside light the great hall.
INSIDE = ((147.5, 77, 95), (147.5, 98, 35), (147.5, 114, 60), (147.5, 135.5, 105), (147.5, 155, 40), (147.5, 190, 90),
          (109, 135.5, 85), (166, 135.5, 25), (187, 135.5, 70))
OUTSIDE = ((128, 60, 240), (165, 60, 220), (205, 75, 260), (75, 80, 150), (75, 135, 90), (75, 190, 130), (128, 182, 260), (166, 176, 200),
           (205, 150, 200), (205, 205, 160), (110, 98, 120), (185, 108, 200), (128, 108, 120))
KEPT, LEAST = .10, np.array([.0040, .0043, .0056])


def soft_normals(points, faces, limit=.70):
    """A normal for each corner of each triangle. It averages the neighbours
    that turn away by less than 45 degrees, so that hard edges stay hard."""
    name = weld(points)[faces].ravel()
    flat = np.repeat(face_normals(points, faces), 3, 0)
    way, order = unit(flat), np.argsort(name, kind='stable')
    first = np.searchsorted(name[order], np.arange(name.max() + 2))
    total = np.zeros_like(flat)
    count = np.diff(first)[name]
    for step in range(count.max()):
        has = step < count
        other = order[first[name[has]] + step]
        near = (way[other] * way[has]).sum(1) > limit
        total[np.flatnonzero(has)[near]] += flat[other[near]]
    return unit(total)


def separate(mesh):
    """The mesh with one vertex for each place, normal and texture place."""
    faces = mesh['faces'][np.linalg.norm(face_normals(mesh['points'], mesh['faces']), axis=1) > 1e-9]
    normals = soft_normals(mesh['points'], faces)
    corner = faces.ravel()
    rows = np.column_stack([mesh['points'][corner], normals, mesh['uv'][corner], mesh['uv2'][corner]])
    _, first, local = np.unique(np.rint(rows * 1e4).astype('i8'), axis=0, return_index=True, return_inverse=True)
    rows = rows[first]
    return rows[:, :3], rows[:, 3:6], rows[:, 6:8], rows[:, 8:], local.reshape(-1, 3)


def width(points, uv, faces):
    """How many metres one tile covers on this piece."""
    real = np.linalg.norm(face_normals(points, faces), axis=1).sum()
    a, b, c = (uv[faces[:, i]] for i in range(3))
    drawn = np.abs((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]).sum()
    return np.sqrt(real / max(drawn, 1e-9))


def sample(height, uv):
    size = height.shape[0]
    x, y = uv[:, 0] * size - .5, (1 - uv[:, 1]) * size - .5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - i, y - j
    at = lambda b, a: height[(j + b) % size, (i + a) % size]
    return (at(0, 0) * (1 - fx) + at(0, 1) * fx) * (1 - fy) + (at(1, 0) * (1 - fx) + at(1, 1) * fx) * fy


def close_by(points):
    low, high = points.min(0), points.max(0)
    return low[2] < 9.4 and any((low[:2] < np.add(b, 1.5)).all() and (high[:2] > np.subtract(a, 1.5)).all() for a, b in HALLS)


def carve(mesh, heights):
    """One piece with its new stone, and with real relief near the player."""
    skin = SKINS[mesh['texture']]
    points, normals, uv, uv2, faces = separate(mesh)
    covers = width(points, uv, faces)
    if skin in ('ru_stone', 'ru_floor', 'ru_slab'):
        uv = uv * max(1, round(covers / METRES[skin]))
    if skin == 'ru_panel':
        # The new picture holds four panels, the original's holds one.
        uv = uv / 2
    if skin in FINE and close_by(points):
        fields = np.column_stack([uv, uv2])
        points, fields, faces, normals = split(points, fields, normals, faces, FINE[skin])
        uv, uv2 = fields[:, :2], fields[:, 2:]
        name = weld(points)
        push = sample(heights[skin], uv) * np.clip(covers / METRES[skin], .5, 1.2)
        if skin == 'ru_stone':
            push = push + .035 * lattice(points * .8, 5) + .018 * lattice(points * 2.6, 6)
        push = push * ~borders(faces, name)
        shift = average(name, normals * push[:, None]) / np.bincount(name)[name][:, None]
        points = points + shift
    return dict(node=mesh['node'], room=mesh['room'], lightmap=mesh['lightmap'], skin=skin, count=len(mesh['faces']),
                points=points, normals=normals, uv=uv, uv2=uv2, faces=faces)


def split(points, fields, normals, faces, longest):
    points, fields, faces, _ = divide(points, np.column_stack([fields, normals]), faces, longest, normals, 1. if longest > .3 else STRETCH)
    return points, fields[:, :-3], faces, unit(fields[:, -3:])


def boulder(rng, middle, size):
    """A broken block with flat faces."""
    grid = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], 'f8')
    way = unit(rng.normal(size=(9, 3)))
    reach = rng.uniform(.62, .95, 9)
    body = grid / np.maximum(np.linalg.norm(grid, axis=1, keepdims=True) ** .5, 1)
    for w, r in zip(way, reach):
        body -= np.clip(body @ w - r, 0, None)[:, None] * w
    look = {tuple(p): i for i, p in enumerate(grid.astype(int).tolist())}
    faces = []
    for axis in range(3):
        for end in (-1, 1):
            others = [a for a in range(3) if a != axis]
            for i in (-1, 0):
                for j in (-1, 0):
                    quad = []
                    for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        spot = [0, 0, 0]
                        spot[axis], spot[others[0]], spot[others[1]] = end, a, b
                        quad.append(look[tuple(spot)])
                    if (end > 0) == (axis == 1):
                        quad.reverse()
                    faces += [quad[:3], [quad[0], quad[2], quad[3]]]
    turn = rng.uniform(0, 2 * np.pi)
    body = body * size * rng.uniform((.7, .7, .45), (1.3, 1.1, .8))
    c, s = np.cos(turn), np.sin(turn)
    body = body @ np.array([(c, s, 0), (-s, c, 0), (0, 0, 1)])
    body = body + [*middle, GROUND - body[:, 2].min() - .25 * size]
    faces = np.array(faces)
    outward = ((body[faces].mean(1) - body.mean(0)) * face_normals(body, faces)).sum(1) > 0
    faces[~outward] = faces[~outward][:, ::-1]
    corner = faces.ravel()
    points = body[corner]
    normals = np.repeat(unit(face_normals(points, np.arange(len(points)).reshape(-1, 3))), 3, 0)
    side = np.abs(normals).argmax(1)
    at = points / METRES['ru_stone']
    uv = np.where((side == 0)[:, None], at[:, [1, 2]], np.where((side == 1)[:, None], at[:, [0, 2]], at[:, [0, 1]]))
    return points, normals, uv


def rubble(rng):
    """Broken stone: most of it at the foot of the walls and round the beams
    that have fallen, a little of it on the open floor."""
    spots = []
    for (x0, y0), (x1, y1) in HALLS:
        for _ in range(int((x1 - x0) * (y1 - y0) * .9)):
            x, y = rng.uniform((x0, y0), (x1, y1))
            wall = min(x - x0, x1 - x, y - y0, y1 - y)
            if rng.random() < .03 + .8 * np.exp(-max(wall - 1.2, 0) / .7):
                spots.append((x, y, .028 * rng.pareto(1.7) + .022))
    for x, y in ((122, 134), (128, 137), (118, 131)):
        spots += [(*rng.normal((x, y), 2.4), .04 * rng.pareto(1.5) + .03) for _ in range(150)]
    shapes = [boulder(rng, (x, y), min(size, .30)) for x, y, size in spots]
    return [np.concatenate(columns) for columns in zip(*shapes)], len(shapes)


def light(parts, stones, art, paint, baker, out):
    given = []
    for part in parts:
        old = dantooine_light.linear(np.asarray(Image.open(art / f"{part['lightmap']}.png").convert('RGB')))
        albedo = dantooine_light.mean(paint / f"{part['skin']}.tga")
        rest = np.minimum(old.mean((0, 1)) * KEPT, .010) + LEAST
        given.append(dict(points=part['points'], normals=part['normals'], uv2=part['uv2'], faces=part['faces'], lightmap=part['lightmap'],
                          albedo=albedo, cover=1, lamp=False, glow=albedo * rest))
    points, normals, _ = stones
    given.append(dict(points=points, normals=normals, uv2=np.zeros((len(points), 2)), faces=np.arange(len(points)).reshape(-1, 3), lightmap=None,
                      albedo=np.full(3, .15), cover=1, lamp=False))
    sky = np.zeros((dantooine_light.HEIGHTS, dantooine_light.YAWS, 3))
    spots = [((x, y, 26.), COOL * power * 16, .5, 11.) for x, y, power in INSIDE] + [((x, y, 27.), COOL * power * 3, 1.2, 1.) for x, y, power in OUTSIDE]
    return dantooine_light.bake(baker, given, sky, dict(way=[0, 0, 1.], rgb=[0, 0, 0]), art, out, bounces=2, soft=.5, directed=True, spots=spots)


def floor_light(parts, points):
    """The light texture and the place in it of the floor beside each stone.
    The floor under a stone lies in the stone's own shadow."""
    each = points.reshape(-1, CORNERS, 3)[:, :, :2]
    middle = each.mean(1)
    inward = np.array([147.5, 135.5]) - middle
    along = np.abs(middle[:, 0] - 147.5) < 10
    inward[along, 1], inward[~along, 0] = 0, 0
    middle = middle + unit(inward) * (np.ptp(each, axis=1).max(1) * .9 + .15)[:, None]
    found = [None] * len(middle)
    for part in parts:
        if part['skin'] != 'ru_floor':
            continue
        corner = part['points'][part['faces']]
        for t, face in zip(corner, part['faces']):
            if abs(t[:, 2].mean() - GROUND) > .3:
                continue
            a, b, c = t[:, :2]
            area = (b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0]
            if area < 1e-6:
                continue
            gap = middle - a
            v = (gap[:, 0] * (c - a)[1] - gap[:, 1] * (c - a)[0]) / area
            w = ((b - a)[0] * gap[:, 1] - (b - a)[1] * gap[:, 0]) / area
            for i in np.flatnonzero((v >= 0) & (w >= 0) & (v + w <= 1)):
                uv2 = part['uv2'][face]
                found[i] = (part['room'], part['lightmap'], uv2[0] * (1 - v[i] - w[i]) + uv2[1] * v[i] + uv2[2] * w[i])
    return found


def patches(rooms, room, offset):
    """The heaps of earth, in the shape of the other pieces."""
    for index, mesh in enumerate(read(rooms / f'{room}.glb', (PATCH,))):
        points, normals, uv, uv2, faces = props.earth(dict(mesh, points=mesh['points'] + offset), index + 1)
        yield dict(node=mesh['node'], room=room, lightmap=mesh['lightmap'], skin='ru_earth', count=len(mesh['faces']),
                   points=points, normals=normals, uv=uv, uv2=uv2, faces=faces)


def build(rooms, models, paint, art, baker, reducer, out):
    rng = np.random.default_rng(1700)
    names = [path.stem for path in sorted(rooms.glob('*.glb'))]
    offsets = {room: np.array(json.loads((rooms / f'{room}.json').read_text())['room_offset'], 'f8') for room in names}
    heights = {skin: np.load(paint / f'{skin}_h.npy') for skin in {*SKINS.values(), *(skin for _, skin, _ in props.MODELS.values())}}
    parts = [carve(dict(mesh, room=room, points=mesh['points'] + offsets[room]), heights) for room in names
             for mesh in read(rooms / f'{room}.glb', tuple(SKINS)) if mesh['lightmap']]
    parts += [part for room in names for part in patches(rooms, room, offsets[room])]
    stones, count = rubble(rng)
    print(count, 'stones', sum(len(p['faces']) for p in parts), 'triangles before merging', flush=True)
    maps = out / 'light'
    maps.mkdir()
    relit = light(parts, stones, art, paint, baker, maps)
    under = floor_light(parts, stones[0])
    index = dict(rooms={}, textures={}, finishes={})
    target = out / 'rooms' / MODULE
    target.mkdir(parents=True)
    for room in names:
        joined, cuts = {}, {}
        for part in parts:
            if part['room'] == room:
                cuts[part['node']] = part['count']
                joined.setdefault((part['skin'], part['lightmap']), []).append([part[k] for k in ('points', 'normals', 'uv', 'uv2', 'faces')])
        for i, place in enumerate(under):
            if place and place[0] == room:
                mine = slice(i * CORNERS, i * CORNERS + CORNERS)
                joined.setdefault(('ru_stone', place[1]), []).append([*(s[mine] for s in stones), np.tile(place[2], (CORNERS, 1)), np.arange(CORNERS).reshape(-1, 3)])
        surfaces = []
        for (skin, lightmap), group in joined.items():
            starts = np.cumsum([0] + [len(g[0]) for g in group])
            surface = dict(texture=skin, lightmap=relit[lightmap], positions=np.concatenate([g[0] for g in group]) - offsets[room],
                           **{name: np.concatenate([g[k] for g in group]) for k, name in ((1, 'normals'), (2, 'uv'), (3, 'uv2'))},
                           indices=np.concatenate([g[4] + s for g, s in zip(group, starts)]).ravel())
            before = len(surface['indices']) // 3
            # One pass removes two thirds at most.
            for _ in range(3):
                land.reduce(surface, reducer)
            print(' ', skin, lightmap, before, 'to', len(surface['indices']) // 3)
            surfaces.append(surface)
        index['finishes'][room] = {old: new for old, new in relit.items() if old.startswith(room + '_')}
        section = dict(version=1, module=MODULE, room=room, low=[-9000] * 3, high=[9000] * 3, cuts=cuts, surfaces=surfaces)
        if room == names[0]:
            section['furniture'] = props.furniture(models, offsets[room], heights, separate, width, sample, METRES, reducer)
        print(room, len(surfaces), 'surfaces', sum(len(s['indices']) // 3 for s in surfaces), 'triangles', flush=True)
        index['rooms'][room] = packed.encode(section, target / f'{room}.kjroom', True)
    store = out / 'textures'
    store.mkdir()
    with tempfile.TemporaryDirectory() as cooked:
        cooked = Path(cooked)
        land.shrink(paint, thin := cooked / 'thin', set(METRES))
        optimize.textures(thin, cooked)
        shutil.rmtree(thin)
        for path in maps.iterdir():
            shutil.move(path, cooked / path.name)
        maps.rmdir()
        for path in sorted(cooked.iterdir()):
            index['textures'][path.name] = packed.store_blob(path, store)
    (out / 'pack.json').write_text(json.dumps(dict(version=1, modules={MODULE: index}), indent=1) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('rooms', 'models', 'paint', 'art', 'baker', 'reducer', 'out'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True)
    build(args.rooms, args.models, args.paint, args.art, args.baker, args.reducer.resolve(), args.out)


if __name__ == '__main__':
    main()
