"""Remodel the cliffs, the standing stones and the Enclave on Dantooine.

The input is `kjk export-room` and the maps of `dantooine_paint.py`. Every
new surface starts as the original's own mesh. It is divided finely, rounded
and then moved by up to about 25 centimetres, so that each cliff and stone
keeps its place and outline. Collision stays the original's.
"""
import argparse
import json
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from PIL import Image

import dantooine_fittings
import dantooine_light
import dantooine_sky
import dantooine_speeders
import dantooine_trees
import dantooine_walls
import optimize
import packed

MODULE = 'danm14aa'
CLIFF, STONE, TURF, BED = 'lda_rock04', 'lda_rock06', 'lda_grass07', 'lda_riverbed01'
TRUNK, SAPLING, LEAF = 'lda_bark04', 'lda_bark02', 'lda_leaf02'
SKINS = {CLIFF: 'dr_cliff', STONE: 'dr_stone', TRUNK: 'dr_bark', SAPLING: 'dr_bark2'}
# How far `reduce` may move each surface. All others may move by 3 mm.
SLACK = dict(dr_cliff=.010, dr_bark=.006, dr_bark2=.006, dr_stone=.006)
FINISHES = {TURF: 'dr_ground', BED: 'dr_gravel'}
MARKS = {'lda_blast2': 'dr_blast'}
PAVING = 1.5    # The height of the paving that the marks lie on.
EDGE = {CLIFF: .46, STONE: .26, TRUNK: .24, SAPLING: .16}
SUN = dict(way=[-.0207, -.9903, .1374], rgb=[2.9, 1.95, 1.15], air=1.6, reach=200)
WALLS = ('lda_trim01', 'lda_wall01', 'lda_wall02', 'lda_unwal05', 'lza_wall04', 'lza_lit01', 'lda_flr01', 'lda_flr02',
         'lda_blast2', 'lda_stone02', 'lda_grate01', 'lda_ivy01')
# Where the player enters the area.
EYE = np.array([163.2, 139.3, 3.8])
FLOWERS, RUSSET, GOLD, SHORT, HANGING = range(5)


def read(path, wanted=None):
    """The meshes of one exported room: name, texture, lightmap and arrays."""
    wanted = wanted or (*SKINS, *FINISHES, LEAF)
    data = path.read_bytes()
    size = struct.unpack_from('<I', data, 12)[0]
    scene, blob = json.loads(data[20:20 + size]), data[20 + size + 8:]

    def column(index):
        entry = scene['accessors'][index]
        view = scene['bufferViews'][entry['bufferView']]
        kind = {5126: 'f4', 5125: 'u4', 5123: 'u2'}[entry['componentType']]
        wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[entry['type']]
        start = view.get('byteOffset', 0) + entry.get('byteOffset', 0)
        return np.frombuffer(blob, kind, entry['count'] * wide, start).reshape(-1, wide)

    meshes = []
    for mesh in scene['meshes']:
        facts = mesh.get('extras', {})
        if facts.get('texture') not in wanted:
            continue
        part = mesh['primitives'][0]
        fields = part['attributes']
        points = column(fields['POSITION']).astype('f8')
        light = column(fields['TEXCOORD_1']) if 'TEXCOORD_1' in fields else np.zeros((len(points), 2))
        meshes.append(dict(node=facts['node'], texture=facts['texture'], lightmap=facts.get('lightmap'),
                           points=points, uv=column(fields['TEXCOORD_0']).astype('f8'),
                           uv2=light.astype('f8'), faces=column(part['indices']).reshape(-1, 3).astype('i8')))
    return meshes


def weld(points):
    """A number for each distinct place, to the millimetre."""
    _, name = np.unique(np.rint(points * 1000).astype('i8'), axis=0, return_inverse=True)
    return name.reshape(-1)


def average(name, values):
    """The sum of `values` over each welded place, given back per vertex."""
    total = np.zeros((name.max() + 1, values.shape[1]))
    np.add.at(total, name, values)
    return total[name]


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-9)


def face_normals(points, faces):
    a, b, c = (points[faces[:, i]] for i in range(3))
    return np.cross(b - a, c - a)


def vertex_normals(points, faces, name):
    total = np.zeros_like(points)
    flat = face_normals(points, faces)
    for corner in range(3):
        np.add.at(total, faces[:, corner], flat)
    return unit(average(name, total))


def borders(faces, name):
    """Whether each vertex lies on an open edge of the welded surface."""
    ends = np.sort(name[np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])], 1)
    edge, uses = np.unique(ends, axis=0, return_counts=True)
    open_ = np.zeros(name.max() + 1, bool)
    open_[edge[uses == 1].ravel()] = True
    return open_[name]


def divide(points, fields, faces, longest):
    """Halve every edge over `longest` until none is left. Both sides of a
    seam make the same choice, so the surface stays closed. The new points
    follow the curve that the old normals describe."""
    name = weld(points)
    normals = vertex_normals(points, faces, name)
    fixed = borders(faces, name)
    fields = np.column_stack([fields, normals, fixed])
    while True:
        ends = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), 1)
        edges, which = np.unique(ends, axis=0, return_inverse=True)
        which = which.reshape(3, -1).T
        a, b = points[edges[:, 0]], points[edges[:, 1]]
        long = np.sqrt(((a - b) ** 2).sum(1)) > longest
        if not long.any():
            break
        first, second = fields[edges[:, 0]], fields[edges[:, 1]]
        na, nb = first[:, -4:-1], second[:, -4:-1]
        bend = -(((b - a) * na).sum(1)[:, None] * na + ((a - b) * nb).sum(1)[:, None] * nb) / 8
        rigid = (first[:, -1] > 0) & (second[:, -1] > 0) | ((na * nb).sum(1) < .3)
        bend[rigid] = 0
        middle = (a + b) / 2 + bend
        mixed = (first + second) / 2
        mixed[:, -4:-1] = unit(mixed[:, -4:-1])
        mixed[:, -1] = (first[:, -1] > 0) & (second[:, -1] > 0)
        at = np.full(len(edges), -1)
        at[long] = len(points) + np.arange(long.sum())
        points = np.concatenate([points, middle[long]])
        fields = np.concatenate([fields, mixed[long]])
        cut = at[which]
        done = []
        split = (cut >= 0).sum(1)
        done.append(faces[split == 0])
        for count in (1, 2, 3):
            rows = split == count
            tri, mid = faces[rows], cut[rows]
            if not len(tri):
                continue
            if count == 3:
                m0, m1, m2 = mid.T
                done += [np.stack(t, 1) for t in ((tri[:, 0], m0, m2), (m0, tri[:, 1], m1),
                                                  (m2, m1, tri[:, 2]), (m0, m1, m2))]
                continue
            # Turn each triangle so that its first edge is the odd one out.
            lead = np.argmax(mid >= 0, 1) if count == 1 else np.argmax(mid < 0, 1)
            order = (lead[:, None] + np.arange(3)) % 3
            tri, mid = np.take_along_axis(tri, order, 1), np.take_along_axis(mid, order, 1)
            if count == 1:
                m = mid[:, 0]
                done += [np.stack(t, 1) for t in ((tri[:, 0], m, tri[:, 2]), (m, tri[:, 1], tri[:, 2]))]
            else:
                m1, m2 = mid[:, 1], mid[:, 2]
                done += [np.stack(t, 1) for t in ((tri[:, 0], tri[:, 1], m1), (tri[:, 0], m1, m2),
                                                  (m2, m1, tri[:, 2]))]
        faces = np.concatenate(done)
    return points, fields[:, :-4], faces, fields[:, -1] > 0


def lattice(at, seed):
    """Smooth noise in space, from -1 to 1."""
    cell = np.floor(at).astype('i8')
    f = at - cell
    f = f * f * (3 - 2 * f)
    total = np.zeros(len(at))
    for corner in range(8):
        step = np.array([corner & 1, corner >> 1 & 1, corner >> 2 & 1])
        x, y, z = (cell + step).T
        h = (x * 73856093 ^ y * 19349663 ^ z * 83492791 ^ seed * 2654435761) & 0xffffffff
        h = (h ^ h >> 15) * 2246822519 & 0xffffffff
        h = (h ^ h >> 13) * 3266489917 & 0xffffffff
        value = (h ^ h >> 16) / 2 ** 31 - 1
        total += value * np.prod(np.where(step, f, 1 - f), 1)
    return total


def sample(picture, u, v):
    rows, columns = picture.shape
    y, x = (1 - v) * rows - .5, u * columns - .5
    j, i = np.floor(y).astype('i8'), np.floor(x).astype('i8')
    fy, fx = y - j, x - i
    at = lambda a, b: picture[a % rows, b % columns]
    return ((at(j, i) * (1 - fx) + at(j, i + 1) * fx) * (1 - fy)
            + (at(j + 1, i) * (1 - fx) + at(j + 1, i + 1) * fx) * fy)


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def carve(kind, points, uv, faces, fixed, relief):
    """Move the divided surface along its normals."""
    name = weld(points)
    normals = vertex_normals(points, faces, name)
    if kind == CLIFF:
        v = uv[:, 1] % 1
        rock = smooth(.13, .27, v) * (1 - smooth(.80, .88, v))
        shape = sample(relief, uv[:, 0] / 2, uv[:, 1])
        move = rock * (.62 * (shape - .24)
                       + .13 * lattice(points * [.55, .55, .22], 3) + .06 * lattice(points * [1.7, 1.7, .6], 5))
        # The turf on the lip swells and sags a little.
        move += .10 * (1 - rock) * lattice(points * .8, 7)
    elif kind in (TRUNK, SAPLING):
        foot = 1 - smooth(.12, .45, uv[:, 1])
        move = (.03 * lattice(points * [1.8, 1.8, .7], 23) + .014 * lattice(points * 5.3, 29)
                + foot * .09 * lattice(points * [3.1, 3.1, .45], 31))
    else:
        ridge = 1 - np.abs(lattice(points * 1.1, 11)) * 2
        move = (.075 * ridge + .05 * lattice(points * 2.6, 13) + .022 * lattice(points * 6.1, 17)
                - .05 * smooth(.72, .95, 1 - np.abs(lattice(points * [1.6, 1.6, .7], 19))))
    move[fixed] = 0
    move = average(name, np.column_stack([move, np.ones_like(move)]))
    points = points + normals * (move[:, :1] / move[:, 1:])
    return points, vertex_normals(points, faces, name)


def band(v):
    """The height in the original's texture, from 0 at the foot to 1."""
    return np.where((v >= 0) & (v <= 1), v, v % 1)


def scatter(rng, mesh, density, choose):
    """Random clumps over a mesh. `density` is per square metre at each
    vertex, and `choose` gives the kinds and sizes."""
    faces, points = mesh['faces'], mesh['points']
    area = np.linalg.norm(face_normals(points, faces), axis=1) / 2
    want = area * density[faces].mean(1)
    count = np.floor(want + rng.uniform(size=len(want))).astype(int)
    face = np.repeat(np.arange(len(faces)), count)
    if not len(face):
        return []
    a, b = rng.uniform(size=(2, len(face)))
    fold = a + b > 1
    a, b = np.where(fold, 1 - a, a), np.where(fold, 1 - b, b)
    share = np.stack([1 - a - b, a, b], 1)[..., None]
    pick = lambda column: (column[faces[face]] * share).sum(1)
    at, uv, uv2 = pick(points), pick(mesh['uv']), pick(mesh['uv2'])
    normal = unit(pick(mesh['normals']))
    kind, size = choose(rng, uv, normal)
    keep = size > 0
    return [dict(foot=p.round(3).tolist(), normal=n.round(4).tolist(), size=round(float(s), 2), kind=int(k),
                 lightmap_uv=l.round(5).tolist())
            for p, n, s, k, l in zip(at[keep], normal[keep], size[keep], kind[keep], uv2[keep])]


def settle(rng, clumps, lawns, place):
    """Move the grass round a stone onto the lawn beside it, with the lawn's
    slope and light. The stone's own light map is black below the ground."""
    moved = {}
    for clump in clumps:
        side = np.array(clump['normal'][:2])
        side = side / max(np.linalg.norm(side), 1e-6) * rng.uniform(.03, .35)
        at = np.array(clump['foot']) + place + [*side, 0]
        best = None
        for room, mesh, corners, uv2 in lawns:
            a, b, c = corners[:, 0], corners[:, 1], corners[:, 2]
            u, w, d = b[:, :2] - a[:, :2], c[:, :2] - a[:, :2], at[:2] - a[:, :2]
            area = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]
            area = np.where(np.abs(area) < 1e-9, np.inf, area)
            s = (d[:, 0] * w[:, 1] - d[:, 1] * w[:, 0]) / area
            t = (u[:, 0] * d[:, 1] - u[:, 1] * d[:, 0]) / area
            z = a[:, 2] + s * (b - a)[:, 2] + t * (c - a)[:, 2]
            off = np.where((s >= 0) & (t >= 0) & (s + t <= 1), np.abs(z - at[2]), np.inf)
            i = int(off.argmin())
            if off[i] < (best[0] if best else 1.2):
                flat = unit(np.cross(b[i] - a[i], c[i] - a[i]))
                light = uv2[i, 0] * (1 - s[i] - t[i]) + uv2[i, 1] * s[i] + uv2[i, 2] * t[i]
                best = off[i], room, mesh['lightmap'], z[i], flat * np.sign(flat[2]), light
        if best:
            _, room, lightmap, z, flat, light = best
            moved.setdefault((room, lightmap), []).append(
                clump | dict(foot=[at[0], at[1], z], normal=flat.round(4).tolist(), lightmap_uv=light.round(5).tolist()))
    return moved


def standing(rng, count):
    return rng.choice([GOLD, RUSSET, SHORT], count, p=[.5, .35, .15])


def grow(rng, mesh):
    """The grass that the original painted on a cliff or round a stone."""
    # The top edge is 1, which must not wrap round to the foot.
    v = band(mesh['uv'][:, 1])
    if mesh['texture'] == CLIFF:
        lip = 7 * smooth(.835, .85, v) * (1 - smooth(.90, .92, v))
        turf = 4.5 * smooth(.89, .92, v) + 3 * (1 - smooth(.10, .15, v))

        def choose(rng, uv, normal):
            v = band(uv[:, 1])
            hangs = (v > .5) & (rng.uniform(size=len(v)) < 1 - smooth(.89, .925, v))
            kind = np.where(hangs, HANGING, standing(rng, len(v)))
            size = np.where(hangs, rng.uniform(.4, .85, len(v)), rng.uniform(.6, 1.0, len(v)))
            size[~hangs & (normal[:, 2] < .25)] = 0
            return kind, size
        return scatter(rng, mesh, lip + turf, choose)
    foot = 5 * (1 - smooth(.10, .16, v))
    return scatter(rng, mesh, foot, lambda rng, uv, normal: (
        standing(rng, len(uv)), np.where(normal[:, 2] > -.2, rng.uniform(.5, .95, len(uv)), 0)))


def creeper(rng, mesh, place):
    """Bunches of leaves that stand off the painted ivy, most near its top."""
    points = mesh['points'][mesh['faces']]
    area = np.linalg.norm(face_normals(mesh['points'], mesh['faces']), axis=1) / 2
    face = rng.choice(len(area), int(area.sum() * 5), p=area / area.sum())
    at = rng.dirichlet((1, 1, 1), len(face))[..., None]
    uv, uv2, normal = ((mesh[key][mesh['faces'][face]] * at).sum(1) for key in ('uv', 'uv2', 'normals'))
    kept = rng.uniform(0, 1, len(face)) < smooth(.15, .85, uv[:, 1])
    foot = (points[face] * at).sum(1) + unit(normal) * .03 - place
    way = unit(unit(normal) * .8 + [0, 0, -.6])
    return [dict(foot=f.round(3).tolist(), normal=w.round(4).tolist(), size=round(float(s), 3),
                 kind=dantooine_trees.LEAVES, lightmap_uv=l.round(5).tolist())
            for f, w, s, l in zip(foot[kept], way[kept], rng.uniform(.16, .34, kept.sum()), uv2[kept])]


def light(rooms, loaded, walls, places, branches, paint, art, baker, out):
    """Bake the whole area with its new shapes. The parts that keep the
    original's shape also get new light."""
    parts = []

    def add(room, mesh, albedo, normals, cover=1, lamp=False):
        parts.append(dict(points=mesh['points'] + places[room], normals=normals, uv2=mesh['uv2'], faces=mesh['faces'],
                          lightmap=mesh['lightmap'], albedo=albedo, cover=cover, lamp=lamp))
    for room, meshes in loaded.items():
        for mesh in meshes:
            new = (SKINS | FINISHES).get(mesh['texture'])
            colour = dantooine_light.mean(paint / f'{new}.tga') if new else np.array([.06, .06, .015])
            normals = mesh.get('normals')
            if normals is None:
                normals = vertex_normals(mesh['points'], mesh['faces'], weld(mesh['points']))
            add(room, mesh, colour, normals, .45 if mesh['texture'] == LEAF else 1)
        done = set()
        for mesh in walls[room]:
            done.add(mesh['node'])
            plain = mesh['plain']
            add(room, plain | dict(points=plain['points'] - places[room], lightmap=mesh['lightmap']),
                dantooine_light.mean(paint / f"{mesh['skin']}.tga"), plain['normals'],
                .7 if mesh['skin'] == 'dr_ivy' else 1)
        for mesh in read(rooms / f'{room}.glb', WALLS):
            if mesh['node'] in done:
                continue
            # Walls have hard edges, so every corner keeps its own face's normal.
            faces = mesh['faces']
            flat = np.repeat(unit(face_normals(mesh['points'], faces)), 3, 0)
            mesh.update(points=mesh['points'][faces.ravel()], uv2=mesh['uv2'][faces.ravel()],
                        faces=np.arange(faces.size).reshape(-1, 3))
            # A mark lies on the paving and must not shade it.
            add(room, mesh, dantooine_light.mean(art / f"{mesh['texture']}.png"), flat, 0 if mesh['texture'] in MARKS else 1,
                lamp=mesh['texture'] == dantooine_light.LAMP)
    for room, lightmap, mesh in branches:
        add(room, dict(points=mesh['positions'], uv2=mesh['uv2'], faces=mesh['indices'].reshape(-1, 3), lightmap=None),
            dantooine_light.mean(paint / 'dr_bark.tga'), mesh['normals'])
    sky = next(rooms.glob('*_01h.glb'))
    dome = read(sky, [f'lda_sky000{i}' for i in range(1, 6)])
    for mesh in dome:
        mesh['points'] = mesh['points'] + places[sky.stem]
    return dantooine_light.bake(baker, parts, dantooine_light.painted_sky(dome, art, EYE), SUN, art, out)


def shrink(paint, out):
    """Copy the maps. Roughness needs half the size of the colours."""
    out.mkdir()
    for path in paint.glob('*.tga'):
        with Image.open(path) as image:
            if path.stem.startswith('dr_') and path.stem.endswith('_rm'):
                image.reduce(2).save(out / path.name)
            else:
                shutil.copyfile(path, out / path.name)


def outlined(mesh, picture, level, cells=72):
    """A flat mark at a height, cut along its picture's outline. The light
    under the clear parts of a whole rectangle would be blocked."""
    cover = np.asarray(Image.open(picture))[::-1, :, 3] / 255
    corners = np.column_stack([np.ones(len(mesh['uv'])), mesh['uv']])
    fields = np.linalg.lstsq(corners, np.column_stack([mesh['points'][:, :2], mesh['uv2']]), rcond=None)[0]
    low, high = mesh['uv'].min(0), mesh['uv'].max(0)
    u, v = np.meshgrid(*(np.linspace(low[i], high[i], cells + 1) for i in (0, 1)))
    size = len(cover)
    middle = lambda grid: ((grid[:-1, :-1] + grid[1:, 1:]) / 2 % 1 * size).astype(int) % size
    shown = cover[middle(v), middle(u)] > .35
    at = np.arange(u.size).reshape(u.shape)
    a, b, c, d = (grid[shown] for grid in (at[:-1, :-1], at[:-1, 1:], at[1:, 1:], at[1:, :-1]))
    uv = np.column_stack([u.ravel(), v.ravel()])
    made = np.column_stack([np.ones(len(uv)), uv]) @ fields
    faces = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    points = np.column_stack([made[:, :2], np.full(len(uv), level)])
    if face_normals(points, faces)[:, 2].sum() < 0:
        faces = faces[:, ::-1]
    used, local = np.unique(faces, return_inverse=True)
    return dict(positions=points[used], normals=np.tile([0., 0, 1], (len(used), 1)), uv=uv[used], uv2=made[used, 2:],
                indices=local.ravel())


def reduce(surface, reducer):
    """Merge triangles where the surface moves by less than `SLACK`, in metres.
    Open edges stay, so that neighbours still meet."""
    if len(surface['indices']) < 9000 or not surface.get('lightmap'):
        return
    error = SLACK.get(surface['texture'], .003)
    columns = ('positions', 'normals', 'uv', 'uv2')
    widths = np.cumsum([3, 3, 2])
    vertices = np.column_stack([surface[name] for name in columns]).astype('<f4')
    indices = np.asarray(surface['indices'], '<u4')
    header = struct.pack('<IIf', len(vertices), len(indices), error)
    made = subprocess.run([reducer], input=header + vertices.tobytes() + indices.tobytes(),
                          stdout=subprocess.PIPE, check=True).stdout
    used, local = np.unique(np.frombuffer(made, '<u4'), return_inverse=True)
    surface.update(zip(columns, np.split(vertices[used], widths, 1)), indices=local.ravel())


def build(rooms, paint, leaf, art, baker, reducer, out):
    picture = np.asarray(Image.open(leaf).convert('RGBA')).astype('f4')
    side = len(picture)
    # Leaves are the opaque texels away from the painted stem.
    rows, columns = np.nonzero(picture[..., 3] > 128)
    leaves = np.stack([(columns + .5) / side, 1 - (rows + .5) / side], 1)
    leaves = leaves[(leaves[:, 1] > .42) | (np.abs(leaves[:, 0] - .38) > .16) & (leaves[:, 1] > .06)]
    relief = np.load(paint / 'cliff_relief.npy').astype('f8')
    rng = np.random.default_rng(14)
    loaded = {path.stem: read(path) for path in sorted(rooms.glob('*.glb'))}
    places = {room: np.array(json.loads((rooms / f'{room}.json').read_text())['room_offset'], 'f8') for room in loaded}
    # Join each kind over all rooms, so that seams between rooms stay closed.
    for kind in SKINS:
        parts = [(room, mesh) for room, meshes in loaded.items() for mesh in meshes if mesh['texture'] == kind]
        points = np.concatenate([mesh['points'] + places[room] for room, mesh in parts])
        owner = np.concatenate([np.full(len(mesh['points']), i) for i, (_, mesh) in enumerate(parts)])
        start = np.cumsum([0] + [len(mesh['points']) for _, mesh in parts])
        faces = np.concatenate([mesh['faces'] + start[i] for i, (_, mesh) in enumerate(parts)])
        fields = np.column_stack([np.concatenate([mesh['uv'] for _, mesh in parts]),
                                  np.concatenate([mesh['uv2'] for _, mesh in parts]), owner])
        points, fields, faces, fixed = divide(points, fields, faces, EDGE[kind])
        points, normals = carve(kind, points, fields[:, :2], faces, fixed, relief)
        owner = np.rint(fields[:, 4]).astype(int)
        for index, (room, mesh) in enumerate(parts):
            mine = owner[faces[:, 0]] == index
            used, local = np.unique(faces[mine], return_inverse=True)
            mesh.update(count=len(mesh['faces']), points=points[used] - places[room], normals=normals[used],
                        uv=fields[used, :2], uv2=fields[used, 2:4], faces=local.reshape(-1, 3))
    edge = np.concatenate([mesh['points'] + places[room] for room, meshes in loaded.items() for mesh in meshes
                           if mesh['texture'] == CLIFF])
    low, high = edge.min(0)[:2] - 25, edge.max(0)[:2] + 25
    lawns = [(room, mesh, mesh['points'][mesh['faces']] + places[room], mesh['uv2'][mesh['faces']])
             for room, meshes in loaded.items() for mesh in meshes if mesh['texture'] == TURF]
    round_stones = {}
    for room, meshes in loaded.items():
        for mesh in meshes:
            if mesh['texture'] == STONE:
                for (home, lightmap), clumps in settle(rng, grow(rng, mesh), lawns, places[room]).items():
                    local = [c | dict(foot=(np.array(c['foot']) - places[home]).round(3).tolist()) for c in clumps]
                    round_stones.setdefault(home, {}).setdefault((lightmap, False), []).extend(local)
    target = out / 'rooms' / MODULE
    target.mkdir(parents=True)
    index = dict(rooms={}, textures={}, finishes={})
    made, branches = {}, []
    maps = out / 'light'
    maps.mkdir()
    for room, meshes in loaded.items():
        cards = [mesh for mesh in meshes if mesh['texture'] == LEAF]
        trunks = [mesh for mesh in meshes if mesh['texture'] in (TRUNK, SAPLING)]
        made[room] = list(zip(trunks, dantooine_trees.trees(rng, trunks, cards, leaves) if trunks else []))
        branches += [(room, trunk['lightmap'], tree['mesh']) for trunk, tree in made[room] if tree['mesh']]
    walls = {room: [] for room in loaded}
    every = [(room, mesh) for room in loaded for mesh in read(rooms / f'{room}.glb', tuple(dantooine_walls.PARTS))]
    for room, mesh in every:
        mesh.update(room=room, points=mesh['points'] + places[room], count=len(mesh['faces']))
    for mesh in dantooine_walls.remodel([mesh for _, mesh in every]):
        walls[mesh['room']].append(mesh)
    fitted, tops = {}, dantooine_fittings.covers([mesh for made_ in walls.values() for mesh in made_])
    for room in loaded:
        done = {mesh['node'] for mesh in walls[room]}
        left = [mesh for mesh in read(rooms / f'{room}.glb', (dantooine_fittings.LAMP, dantooine_fittings.TRIM))
                if mesh['node'] not in done]
        for mesh in left:
            mesh['points'] = mesh['points'] + places[room]
        own = [mesh for mesh in read(rooms / f'{room}.glb', tuple(dantooine_walls.PARTS)) if mesh['lightmap']]
        for mesh in own:
            mesh['points'] = mesh['points'] + places[room]
        fitted[room] = dantooine_fittings.fittings(room, left, own, places[room])
    relit = light(rooms, loaded, walls, places, branches, paint, art, baker, maps)
    for room, meshes in loaded.items():
        surfaces, cuts, plants = [], {}, round_stones.get(room, {})
        # Each crown stays by itself, because leaves are drawn from farther away.
        crowns = []
        cards = [mesh for mesh in meshes if mesh['texture'] == LEAF]
        for card in cards:
            cuts[card['node']] = len(card['faces'])
        for trunk, tree in made[room]:
            if tree['mesh']:
                surfaces.append(dict(texture='dr_bark', lightmap=relit[trunk['lightmap']], **tree['mesh']))
                crowns.append(dict(lightmap=relit[trunk['lightmap']], fill=False, clumps=tree['clumps']))
        for mesh in read(rooms / f'{room}.glb', tuple(MARKS)):
            # The original's marks float 5 cm above the paving, where they
            # cast a square shadow on it.
            cuts[mesh['node']] = len(mesh['faces'])
            surfaces.append(dict(texture=MARKS[mesh['texture']], lightmap=relit[mesh['lightmap']],
                                 **outlined(mesh, paint / f"{MARKS[mesh['texture']]}.tga", PAVING + .006 - places[room][2])))
        extra, gone = fitted[room]
        cuts.update(gone)
        surfaces += [s | dict(lightmap=relit[s['lightmap']]) if s.get('lightmap') else s for s in extra]
        joined = {}
        for mesh in walls[room]:
            if mesh['node'] in cuts:
                raise ValueError(f"Two meshes on {room}/{mesh['node']}")
            cuts[mesh['node']] = mesh['count']
            joined.setdefault((mesh['skin'], mesh['lightmap']), []).append(mesh['made'])
            if mesh['skin'] == 'dr_ivy':
                crowns.append(dict(lightmap=relit[mesh['lightmap']], fill=False,
                                   clumps=creeper(rng, mesh['made'], places[room])))
        for (skin, lightmap), made_ in joined.items():
            starts = np.cumsum([0] + [len(m['points']) for m in made_])
            surfaces.append(dict(texture=skin, lightmap=relit[lightmap],
                                 positions=np.concatenate([m['points'] for m in made_]) - places[room],
                                 normals=np.concatenate([m['normals'] for m in made_]),
                                 uv=np.concatenate([m['uv'] for m in made_]),
                                 uv2=np.concatenate([m['uv2'] for m in made_]),
                                 indices=np.concatenate([m['faces'] + s for m, s in zip(made_, starts)]).ravel()))
        for mesh in meshes:
            if mesh['texture'] in SKINS:
                if mesh['node'] in cuts:
                    raise ValueError(f"Two meshes on {room}/{mesh['node']}")
                cuts[mesh['node']] = mesh['count']
                uv = mesh['uv'] * ([.5, 1] if mesh['texture'] == CLIFF else [1, 1])
                surfaces.append(dict(texture=SKINS[mesh['texture']], lightmap=relit[mesh['lightmap']],
                                     positions=mesh['points'], normals=mesh['normals'], uv=uv,
                                     uv2=mesh['uv2'], indices=mesh['faces'].ravel()))
                if mesh['texture'] != CLIFF:
                    continue
                clumps = grow(rng, mesh)
                plants.setdefault((mesh['lightmap'], False), []).extend(clumps)
            elif mesh['texture'] == TURF:
                flat = face_normals(mesh['points'], mesh['faces'])
                small = np.linalg.norm(flat, axis=1) < 4000
                mesh['faces'] = mesh['faces'][small]
                world = mesh['points'] + places[room]
                near = ((world[:, :2] > low) & (world[:, :2] < high)).all(1)
                mesh['normals'] = vertex_normals(mesh['points'], mesh['faces'], weld(mesh['points']))
                clumps = scatter(rng, mesh, np.where(near, 1.6, 0), lambda rng, uv, normal: (
                    standing(rng, len(uv)), np.where(normal[:, 2] > .3, rng.uniform(.55, .95, len(uv)), 0)))
                plants.setdefault((mesh['lightmap'], True), []).extend(clumps)
        finish = {old: new for old, new in FINISHES.items() if any(m['texture'] == old for m in meshes)}
        finish |= {old: new for old, new in relit.items() if old.startswith(room + '_')}
        if room.endswith('_01h'):
            finish |= {name: name.replace('lda_sky000', 'dr_sky') for name in dantooine_sky.NAMES}
        if finish:
            index['finishes'][room] = finish
        plants = [dict(lightmap=relit[lightmap], fill=fill, clumps=clumps)
                  for (lightmap, fill), clumps in plants.items() if clumps] + crowns
        for patch in plants:
            feet = np.array([clump['foot'] for clump in patch['clumps']]) + places[room]
            hidden = dantooine_fittings.covered(feet, tops)
            patch['clumps'] = [clump for clump, gone in zip(patch['clumps'], hidden) if not gone or clump['kind'] > HANGING]
        plants = [patch for patch in plants if patch['clumps']]
        if not surfaces and not plants:
            continue
        section = dict(version=1, module=MODULE, room=room, low=[-9000] * 3, high=[9000] * 3, cuts=cuts,
                       surfaces=surfaces, plants=plants)
        if room == 'm14aa_01b':
            section['sun'] = SUN
            section['furniture'] = dantooine_speeders.furniture(places[room]) + dantooine_fittings.furniture(places[room])
        for surface in surfaces:
            reduce(surface, reducer)
        triangles = sum(len(s['indices']) // 3 for s in surfaces)
        index['rooms'][room] = packed.encode(section, target / f'{room}.kjroom', True)
        print(room, len(surfaces), 'surfaces', triangles, 'triangles',
              sum(len(p['clumps']) for p in plants), 'clumps', flush=True)
    store = out / 'textures'
    store.mkdir()
    with tempfile.TemporaryDirectory() as cooked:
        cooked = Path(cooked)
        shrink(paint, thin := cooked / 'thin')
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
    for name in ('rooms', 'paint', 'leaf', 'art', 'baker', 'reducer', 'out'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True)
    build(args.rooms, args.paint, args.leaf, args.art, args.baker, args.reducer.resolve(), args.out)


if __name__ == '__main__':
    main()
