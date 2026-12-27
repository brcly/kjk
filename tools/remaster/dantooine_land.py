"""Remodel the open areas of Dantooine: the cliffs, the standing stones, the
trees, the river, the Enclave and the estates.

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
from typing import NamedTuple

import numpy as np

from PIL import Image

import dantooine_estate
import dantooine_fittings
import dantooine_freighter
import dantooine_grove
import dantooine_halls
import dantooine_light
import dantooine_props
import dantooine_sky
import dantooine_speeders
import dantooine_swoop
import dantooine_trees
import dantooine_walls
import meshwork
import optimize
import packed
from meshwork import average, divide, face_normals, lattice, smooth, unit, vertex_normals, weld

CLIFF, STONE, TURF, BED = 'lda_rock04', 'lda_rock06', 'lda_grass07', 'lda_riverbed01'
TRUNK, SAPLING, LEAF = 'lda_bark04', 'lda_bark02', 'lda_leaf02'
SKINS = {CLIFF: 'dr_cliff', STONE: 'dr_stone', TRUNK: 'dr_bark', SAPLING: 'dr_bark2'}
QUAY = 100       # The triangles of one block along the estates' river.
PLANTER = 156    # The triangles of a planter's rim.
# How far `reduce` may move each surface. All others may move by 3 mm.
SLACK = dict(dr_cliff=.010, dr_bark=.006, dr_bark2=.006, dr_stone=.006)
WATER = 'lda_water03'
FINISHES = {TURF: 'dr_ground', BED: 'dr_gravel'}
MARKS = {'lda_blast2': 'dr_blast'}
PAVING = 1.5    # The height of the paving that the marks lie on.
EDGE = {CLIFF: .46, STONE: .26, TRUNK: .24, SAPLING: .16}
SUN = dict(rgb=[2.9, 1.95, 1.15], air=1.6, reach=200)
WALLS = ('lda_trim01', 'lda_wall01', 'lda_wall02', 'lda_unwal05', 'lza_wall04', 'lza_lit01', 'lda_flr01', 'lda_flr02',
         'lda_blast2', 'lda_stone02', 'lda_grate01', 'lda_ivy01', 'lts_unwal07', 'lts_unwal02', 'lda_window01')


class Area(NamedTuple):
    sky: str        # The room that holds the painted sky.
    lead: str       # The room whose file brings the sun, the doors and the props.
    eye: tuple      # A place in the middle of the area, from which the sky is measured.
    way: tuple = None       # The way to the sun. Without it, the painted sun gives the way.
    doors: dict = {}        # The estates' doors and their places.
    speeder: tuple = None   # The place of the blue speeder with white stripes.
    # The rooms without a floor that throw shadows. The engine takes every
    # other room without a floor for a backdrop, which throws none.
    solid: tuple = ()
    swoop: tuple = None     # The model of the swoop bikes, and the place of each.
    estate: bool = True
    grove: bool = False     # Whether it has the ruins and the red haze.


AREAS = dict(
    danm14aa=Area('m14aa_01h', 'm14aa_01b', (163.2, 139.3, 3.8), (-.0207, -.9903, .1374), estate=False),
    danm14ab=Area('m14ab_02e', 'm14ab_02a', (322., 100., 8.5),
                  doors=dict(man14ab_door01=((332.77, 98.61, 6.87),), man14ab_door02=((349.80, 115.59, 6.87),)),
                  speeder=(193.32626, 156.12286, 8.072594), swoop=('plc_swpbike1', (199.4873, 157.956, 7.703146))),
    danm14ac=Area('m14ac_10g', 'm14ac_10e', (400., 400., 63.), speeder=(348.84, 359.57, 60.73), grove=True),
    danm14ad=Area('m14ad_05g', 'm14ad_05a', (420., 130., 58.),
                  doors=dict(dan14ad_door01=((336.70, 138.71, 56.27),), dan14ad_door02=((353.69, 121.72, 56.27),),
                             dan14ad_door002=((350.47, 121.72, 56.27), (336.70, 135.47, 56.27))),
                  solid=('m14ad_05f',), swoop=('plc_swpbike2', (480.81, 110.65, 56.22), (470.60, 108.46, 56.17))),
)
FLOWERS, RUSSET, GOLD, SHORT, HANGING = range(5)


def read(path, wanted=None):
    return meshwork.read(path, wanted or (*SKINS, *FINISHES, LEAF, *dantooine_grove.RUINS))


def sample(picture, u, v):
    rows, columns = picture.shape
    y, x = (1 - v) * rows - .5, u * columns - .5
    j, i = np.floor(y).astype('i8'), np.floor(x).astype('i8')
    fy, fx = y - j, x - i
    at = lambda a, b: picture[a % rows, b % columns]
    return ((at(j, i) * (1 - fx) + at(j, i + 1) * fx) * (1 - fy)
            + (at(j + 1, i) * (1 - fx) + at(j + 1, i + 1) * fx) * fy)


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
            solid = np.abs(area) > 1e-6
            area = np.where(solid, area, np.inf)
            s = (d[:, 0] * w[:, 1] - d[:, 1] * w[:, 0]) / area
            t = (u[:, 0] * d[:, 1] - u[:, 1] * d[:, 0]) / area
            z = a[:, 2] + s * (b - a)[:, 2] + t * (c - a)[:, 2]
            off = np.where(solid & (s >= 0) & (t >= 0) & (s + t <= 1), np.abs(z - at[2]), np.inf)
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


def light(area, sun, dome, rooms, loaded, stream, walls, places, branches, paint, art, baker, out):
    """Bake the whole area with its new shapes. The parts that keep the
    original's shape also get new light."""
    parts = []

    def add(room, mesh, albedo, normals, cover=1, lamp=False):
        parts.append(dict(points=mesh['points'] + places[room], normals=normals, uv2=mesh['uv2'], faces=mesh['faces'],
                          lightmap=mesh['lightmap'], albedo=albedo, cover=cover, lamp=lamp))
    for room, meshes in loaded.items():
        for mesh in meshes:
            new = (SKINS | FINISHES | dantooine_grove.RUINS).get(mesh['texture'])
            colour = dantooine_light.mean(paint / f'{new}.tga') if new else np.array([.06, .06, .015])
            normals = mesh.get('normals')
            if normals is None:
                normals = vertex_normals(mesh['points'], mesh['faces'], weld(mesh['points']))
            add(room, mesh, colour, normals, .45 if mesh['texture'] == LEAF else 1)
        if room in stream:
            add(room, stream[room], np.zeros(3), stream[room]['normals'], 0)
        done = set()
        for mesh in walls[room]:
            done.add(mesh['node'])
            plain = mesh['plain']
            add(room, plain | dict(points=plain['points'] - places[room], lightmap=mesh['lightmap']),
                dantooine_light.mean(paint / f"{mesh['skin']}.tga"), plain['normals'],
                .7 if mesh['skin'] == 'dr_ivy' else 1)
        for mesh in read(rooms / f'{room}.glb', (*WALLS, dantooine_fittings.LAMPS[1], dantooine_freighter.SKIN)):
            if mesh['node'] in done:
                continue
            # Walls have hard edges, so every corner keeps its own face's normal.
            faces = mesh['faces']
            flat = np.repeat(unit(face_normals(mesh['points'], faces)), 3, 0)
            mesh.update(points=mesh['points'][faces.ravel()], uv2=mesh['uv2'][faces.ravel()],
                        faces=np.arange(faces.size).reshape(-1, 3))
            # A mark lies on the paving and must not shade it.
            add(room, mesh, dantooine_light.mean(art / f"{mesh['texture']}.png"), flat, 0 if mesh['texture'] in MARKS else 1,
                lamp=mesh['texture'] in (*dantooine_fittings.LAMPS, dantooine_estate.WINDOW))
    for room, lightmap, mesh in branches:
        add(room, dict(points=mesh['positions'], uv2=mesh['uv2'], faces=mesh['indices'].reshape(-1, 3), lightmap=None),
            dantooine_light.mean(paint / 'dr_bark.tga'), mesh['normals'])
    return dantooine_light.bake(baker, parts, dantooine_light.painted_sky(dome, art, np.array(area.eye)), sun, art, out)


def way_to_sun(dome, eye):
    """The way from `eye` to the sun in the painted sky."""
    name, u, v = dantooine_sky.SUN
    mesh = next(mesh for mesh in dome if mesh['texture'] == name)
    for face in mesh['faces']:
        uv = mesh['uv'][face]
        s, t = np.linalg.solve(np.stack([uv[1] - uv[0], uv[2] - uv[0]], 1), np.array([u, v]) - uv[0])
        if s >= 0 and t >= 0 and s + t <= 1:
            a, b, c = mesh['points'][face]
            return unit(a + s * (b - a) + t * (c - a) - eye)
    raise ValueError('The sky has no sun')


def shrink(paint, out, used):
    """Copy the maps of the used textures. Roughness needs half the size of
    the colours."""
    out.mkdir()
    needed = lambda path: path.stem in used or path.stem.rsplit('_', 1)[0] in used and path.stem.endswith(('_n', '_rm'))
    for path in filter(needed, paint.glob('*.tga')):
        with Image.open(path) as image:
            if path.stem.startswith('dr_') and path.stem.endswith('_rm'):
                image.reduce(2).save(out / path.name)
            else:
                shutil.copyfile(path, out / path.name)
    for path in filter(needed, paint.glob('*.txi')):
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


def open_place(room, lawns, relit, maps):
    """A place in a room's light textures where a lawn lies under the open
    sky. The far hills have no light texture of their own."""
    best = None
    for home, mesh, _, _ in lawns:
        if not mesh['lightmap']:
            continue
        light = np.asarray(Image.open(maps / f"{relit[mesh['lightmap']]}.tga").convert('RGB'), 'f4').mean(-1)
        uv = mesh['uv2'][mesh['faces']].mean(1)
        tall, wide = light.shape
        shown = light[np.clip(((1 - uv[:, 1]) * tall).astype(int), 0, tall - 1), np.clip((uv[:, 0] * wide).astype(int), 0, wide - 1)]
        pick = np.argsort(shown)[int(len(shown) * .8)]
        if best is None or (home == room, shown[pick]) > best[0]:
            best = (home == room, shown[pick]), mesh['lightmap'], uv[pick].round(5).tolist()
    return best[1:]


def fall_light(river, relit, place, maps):
    """The waterfall has no light texture. It takes the light of the river
    at its foot, as one flat picture."""
    light = np.asarray(Image.open(maps / f"{relit[river['lightmap']]}.tga").convert('RGB'), 'f4')
    points = river['points'] + place
    uv = river['uv2'][np.linalg.norm(points[:, :2] - dantooine_grove.POOL, axis=1) < 6]
    tall, wide, _ = light.shape
    shown = light[np.clip(((1 - uv[:, 1]) * tall).astype(int), 0, tall - 1), np.clip((uv[:, 0] * wide).astype(int), 0, wide - 1)]
    flat = np.rint(np.percentile(shown, 75, 0)).astype('u1')
    print('light at the waterfall', flat.tolist(), flush=True)
    Image.fromarray(np.broadcast_to(flat, (16, 16, 3)).copy()).save(maps / 'dr_fall_lm.tga')


def build(module, rooms, paint, leaf, art, baker, reducer, props, out):
    area = AREAS[module]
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
    dome = read(rooms / f'{area.sky}.glb', dantooine_sky.NAMES)
    for mesh in dome:
        mesh['points'] = mesh['points'] + places[area.sky]
    sun = SUN | dict(way=list(area.way) if area.way else way_to_sun(dome, np.array(area.eye)).round(4).tolist())
    print('sun', sun['way'], flush=True)
    # Join each kind over all rooms, so that seams between rooms stay closed.
    for kind in SKINS:
        parts = [(room, mesh) for room, meshes in loaded.items() for mesh in meshes if mesh['texture'] == kind]
        if not parts:
            continue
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
    for room, meshes in loaded.items():
        for mesh in meshes:
            if mesh['texture'] in dantooine_grove.RUINS:
                mesh.update(dantooine_grove.ruin(mesh, places[room]))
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
    reeds = {room: read(rooms / f'{room}.glb', (dantooine_grove.REEDS,)) for room in loaded}
    for room, bushes in reeds.items():
        for mesh in bushes:
            clumps = dantooine_grove.reeds(rng, mesh, (GOLD, RUSSET))
            for (home, lightmap), clumps in settle(rng, clumps, lawns, places[room]).items():
                local = [c | dict(foot=(np.array(c['foot']) - places[home]).round(3).tolist()) for c in clumps]
                round_stones.setdefault(home, {}).setdefault((lightmap, False), []).extend(local)
    # The bed of the river, with loose stones along the water.
    stream = {room: mesh for room in loaded for mesh in read(rooms / f'{room}.glb', (WATER,))}
    shore, bed = {}, None
    falls = {room: found for room in loaded if (found := read(rooms / f'{room}.glb', (dantooine_grove.FALLS,)))} if area.grove else {}
    if area.estate:
        level = None
        for room, mesh in stream.items():
            level = dantooine_props.pond(mesh, places[room])
        for room, mesh, _, _ in lawns:
            shore.setdefault(room, []).extend(dantooine_props.shore(mesh, places[room], level))
    else:
        bed = next(mesh for mesh in loaded[dantooine_props.RIVER] if mesh['node'] == dantooine_props.CHANNEL)
        rocks = np.concatenate([mesh['points'] + places[room] for room, meshes in loaded.items() for mesh in meshes
                                if mesh['texture'] == STONE])
        pebbles = dantooine_props.river(bed, rocks, places[dantooine_props.RIVER])
        for mesh in stream.values():
            dantooine_props.water(mesh)
    target = out / 'rooms' / module
    target.mkdir(parents=True)
    index = dict(rooms={}, textures={}, finishes={})
    used = {'dr_watersky', *FINISHES.values()}
    made, branches = {}, []
    maps = out / 'light'
    maps.mkdir()
    for room, meshes in loaded.items():
        cards = [mesh for mesh in meshes if mesh['texture'] == LEAF]
        trunks = [mesh for mesh in meshes if mesh['texture'] in (TRUNK, SAPLING)]
        made[room] = list(zip(trunks, dantooine_trees.trees(rng, trunks, cards, leaves) if trunks else []))
        for trunk, tree in made[room]:
            if area.grove and trunk['node'] == dantooine_grove.GREAT:
                turfs = [mesh | dict(points=mesh['points'] + places[home]) for home, others in loaded.items()
                         for mesh in others if mesh['texture'] == TURF and mesh['node'] in dantooine_grove.HEIGHTS]
                floor = [(mesh['points'] + places[home])[mesh['faces']] for home, others in loaded.items()
                         for mesh in others if mesh['node'] in dantooine_grove.FLOORS]
                more, hung = dantooine_grove.tangle(np.random.default_rng(66), trunk, turfs, np.concatenate(floor), places[room])
                old, start = tree['mesh'], len(tree['mesh']['positions'])
                tree['mesh'] = {name: np.concatenate([old[name], more[name] + (start if name == 'indices' else 0)]) for name in old}
                tree['clumps'] += hung
        branches += [(room, trunk['lightmap'], tree['mesh']) for trunk, tree in made[room] if tree['mesh']]
    walls = {room: [] for room in loaded}
    every = [(room, mesh) for room in loaded for mesh in read(rooms / f'{room}.glb', tuple(dantooine_walls.PARTS))]
    for room, mesh in every:
        mesh.update(room=room, points=mesh['points'] + places[room], count=len(mesh['faces']))
        if area.estate:
            # Nobody sees the undersides of the planters, which show another
            # part of their picture.
            under = unit(face_normals(mesh['points'], mesh['faces']))[:, 2] < -.8
            if len(mesh['faces']) == PLANTER and dantooine_walls.original(mesh):
                mesh['faces'] = mesh['faces'][~under]
            mesh['stiff'] = False
    if area.estate:
        every = [(room, mesh) for room, mesh in every if not dantooine_estate.ours(mesh)]
    for mesh in dantooine_walls.remodel([mesh for _, mesh in every]):
        walls[mesh['room']].append(mesh)
    fitted, tops = {}, dantooine_fittings.covers([mesh for made_ in walls.values() for mesh in made_], not area.estate)
    for room in loaded:
        done = {mesh['node'] for mesh in walls[room]}
        left = [mesh for mesh in read(rooms / f'{room}.glb', (*dantooine_fittings.LAMPS, dantooine_fittings.TRIM))
                if mesh['node'] not in done and not (area.estate and (dantooine_estate.ours(mesh) or mesh['node'].startswith(dantooine_estate.TURNS)))]
        for mesh in left:
            mesh['points'] = mesh['points'] + places[room]
        own = [mesh for mesh in read(rooms / f'{room}.glb', tuple(dantooine_walls.PARTS)) if mesh['lightmap']]
        for mesh in own:
            mesh['points'] = mesh['points'] + places[room]
        fitted[room] = dantooine_fittings.fittings(room, left, own, places[room], 'dr_house' if area.estate else 'dr_concrete')
        if area.estate:
            parts = read(rooms / f'{room}.glb', (dantooine_fittings.TRIM, dantooine_estate.WINDOW, dantooine_estate.BULB))
            for mesh in parts:
                mesh['points'] = mesh['points'] + places[room]
            more, gone = dantooine_estate.fittings(room, parts, own, places[room])
            fitted[room] = dantooine_fittings.merged(fitted[room][0] + more), fitted[room][1] | gone
    stones = [(mesh['points'] + places[room])[mesh['faces']] for room, meshes in loaded.items() for mesh in meshes
              if mesh['texture'] in dantooine_grove.RUINS]
    tops = np.concatenate([tops, *stones])
    relit = light(area, sun, dome, rooms, loaded, stream, walls, places, branches, paint, art, baker, maps)
    for room, meshes in loaded.items():
        surfaces, cuts, plants = [], {}, round_stones.get(room, {})
        # Each crown stays by itself, because leaves are drawn from farther away.
        crowns = []
        cards = [mesh for mesh in meshes if mesh['texture'] == LEAF]
        for card in cards + reeds[room]:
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
        for sheet in shore.get(room, []):
            surfaces.append(sheet | dict(texture=FINISHES[BED], lightmap=relit[sheet['lightmap']]))
        if bed and room == dantooine_props.RIVER:
            cuts[bed['node']] = bed['count']
            surfaces.append(dict(texture=FINISHES[BED], lightmap=relit[bed['lightmap']], positions=bed['points'],
                                 normals=bed['normals'], uv=bed['uv'], uv2=bed['uv2'], indices=bed['faces'].ravel()))
            surfaces.append(pebbles | dict(lightmap=relit[bed['lightmap']]))
        if room in stream:
            mesh = stream[room]
            cuts[mesh['node']] = mesh['count']
            surfaces.append(dict(texture='dr_water', lightmap=relit[mesh['lightmap']], positions=mesh['points'],
                                 normals=mesh['normals'], uv=mesh['uv'], uv2=mesh['uv2'], indices=mesh['faces'].ravel()))
        if room in falls:
            cuts.update({mesh['node']: len(mesh['faces']) for mesh in falls[room]})
            rock = [(mesh['points'] + places[home])[mesh['faces'].ravel()] for home in loaded
                    for mesh in read(rooms / f'{home}.glb', (STONE,)) if mesh['node'] == dantooine_grove.WALL]
            surfaces += dantooine_grove.falls(falls[room], np.concatenate(rock), places[room])
            fall_light(stream[room], relit, places[room], maps)
        parked = [mesh for mesh in read(rooms / f'{room}.glb', (dantooine_freighter.SKIN,)) if mesh['node'] != dantooine_freighter.GLOW]
        if parked:
            cuts.update({mesh['node']: len(mesh['faces']) for mesh in parked})
            for part in dantooine_freighter.build([mesh | dict(points=mesh['points'] + places[room]) for mesh in parked], art):
                surfaces.append(part | dict(positions=part['positions'] - places[room], lightmap=relit.get(part['lightmap'], part['lightmap'])))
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
            if mesh['texture'] in SKINS | dantooine_grove.RUINS:
                if mesh['node'] in cuts:
                    raise ValueError(f"Two meshes on {room}/{mesh['node']}")
                cuts[mesh['node']] = mesh['count']
                uv = mesh['uv'] * ([.5, 1] if mesh['texture'] == CLIFF else [1, 1])
                surfaces.append(dict(texture=(SKINS | dantooine_grove.RUINS)[mesh['texture']], lightmap=relit[mesh['lightmap']],
                                     positions=mesh['points'], normals=mesh['normals'], uv=uv,
                                     uv2=mesh['uv2'], indices=mesh['faces'].ravel()))
                if mesh['texture'] != CLIFF:
                    continue
                clumps = grow(rng, mesh)
                plants.setdefault((mesh['lightmap'], False), []).extend(clumps)
            elif area.estate and mesh['texture'] == BED and len(mesh['faces']) == QUAY:
                # The blocks of stone along the river.
                cuts[mesh['node']] = len(mesh['faces'])
                corner, normals, uv = dantooine_props.loose(mesh['points'], mesh['faces'], 500 + len(surfaces), .22, .035)
                block = dict(texture=dantooine_props.RUBBLE, positions=corner, normals=normals, uv=uv, indices=np.arange(len(corner)))
                surfaces += [part | dict(lightmap=relit[part['lightmap']]) for part in dantooine_halls.relight(block, [mesh])]
            elif mesh['texture'] == TURF:
                flat = face_normals(mesh['points'], mesh['faces'])
                small = np.linalg.norm(flat, axis=1) < 4000
                mesh['faces'] = mesh['faces'][small]
                world = mesh['points'] + places[room]
                near = ((world[:, :2] > low) & (world[:, :2] < high)).all(1)
                mesh['normals'] = vertex_normals(mesh['points'], mesh['faces'], weld(mesh['points']))
                clumps = scatter(rng, mesh, np.where(near, 1.6, 0), lambda rng, uv, normal: (
                    standing(rng, len(uv)), np.where(normal[:, 2] > .3, rng.uniform(.55, .95, len(uv)), 0)))
                lightmap = mesh['lightmap']
                if area.estate and not lightmap:
                    lightmap, place = open_place(room, lawns, relit, maps)
                    for clump in clumps:
                        clump['lightmap_uv'] = place
                plants.setdefault((lightmap, True), []).extend(clumps)
        finish = {old: new for old, new in FINISHES.items() if any(m['texture'] == old for m in meshes)}
        finish |= {old: new for old, new in relit.items() if old.startswith(room + '_')}
        if room == area.sky:
            finish |= {name: name.replace('lda_sky000', 'dr_sky') for name in dantooine_sky.NAMES}
        used |= set(finish.values())
        if finish:
            index['finishes'][room] = finish
        plants = [dict(lightmap=relit[lightmap] if lightmap else None, fill=fill, clumps=clumps)
                  for (lightmap, fill), clumps in plants.items() if clumps] + crowns
        for patch in plants:
            feet = np.array([clump['foot'] for clump in patch['clumps']]) + places[room]
            hidden = dantooine_fittings.covered(feet, tops)
            patch['clumps'] = [clump for clump, gone in zip(patch['clumps'], hidden) if not gone or clump['kind'] > HANGING]
        plants = [patch for patch in plants if patch['clumps']]
        if not surfaces and not plants:
            continue
        # The game refuses a whole room for one plant with bad values.
        for clump in (clump for patch in plants for clump in patch['clumps']):
            if not (abs(np.linalg.norm(clump['normal']) - 1) < .02 and .05 <= clump['size'] <= 4 and np.isfinite(clump['lightmap_uv']).all()):
                raise ValueError(f'A bad plant in {room}: {clump}')
        section = dict(version=1, module=module, room=room, low=[-9000] * 3, high=[9000] * 3, cuts=cuts,
                       surfaces=surfaces, plants=plants)
        if room in area.solid:
            section['solid'] = True
        if room == area.lead:
            section['sun'] = sun
            if area.grove:
                section['mood'] = dantooine_grove.mood(places[room])
        if room == area.lead and area.estate:
            section['furniture'] = dantooine_estate.furniture(area.doors, places[room])
            if area.speeder:
                section['furniture'].append(dantooine_speeders.azure_speeder(area.speeder, places[room]))
            if area.swoop:
                section['furniture'].append(dantooine_swoop.furniture(area.swoop[1:], places[room], area.swoop[0]))
        elif room == area.lead:
            section['furniture'] = (dantooine_speeders.furniture(places[room]) + dantooine_fittings.furniture(places[room])
                                    + dantooine_props.furniture(props, places[room]))
        for surface in surfaces:
            if surface['texture'] not in ('dr_water', 'dr_fall'):
                reduce(surface, reducer)
        triangles = sum(len(s['indices']) // 3 for s in surfaces)
        fitted_ = [s for prop in section.get('furniture', ()) for part in prop['rig']['parts'].values() for s in part['surfaces']]
        used |= {s['texture'] for s in surfaces + fitted_}
        index['rooms'][room] = packed.encode(section, target / f'{room}.kjroom', True)
        print(room, len(surfaces), 'surfaces', triangles, 'triangles',
              sum(len(p['clumps']) for p in plants), 'clumps', flush=True)
    store = out / 'textures'
    store.mkdir()
    with tempfile.TemporaryDirectory() as cooked:
        cooked = Path(cooked)
        shrink(paint, thin := cooked / 'thin', used)
        optimize.textures(thin, cooked)
        shutil.rmtree(thin)
        for path in maps.iterdir():
            shutil.move(path, cooked / path.name)
        maps.rmdir()
        for path in sorted(cooked.iterdir()):
            index['textures'][path.name] = packed.store_blob(path, store)
    (out / 'pack.json').write_text(json.dumps(dict(version=1, modules={module: index}), indent=1) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('rooms', 'paint', 'leaf', 'art', 'baker', 'reducer', 'props', 'out'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--area', choices=AREAS, default='danm14aa')
    args = parser.parse_args()
    if args.out.exists():
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True)
    build(args.area, args.rooms, args.paint, args.leaf, args.art, args.baker, args.reducer.resolve(), args.props, args.out)


if __name__ == '__main__':
    main()
