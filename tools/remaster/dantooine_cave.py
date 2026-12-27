"""Rebuild the Crystal Cave on Dantooine (`danm14ae`).

The rock and the floor start as the original's own meshes. They are divided
finely over both rooms at once and get ledges, broken faces and cracks. Every
shard of the 72 crystal clusters keeps its place, its size and its colour, and
becomes a real six-sided crystal. New light textures hold the crystals' light,
the daylight at the mouth of the cave and a faint rest of the original's light.
Collision does not change. Lengths are metres.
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
from meshwork import average, divide, face_normals, lattice, read, smooth, unit, vertex_normals, weld

MODULE = 'danm14ae'
ROCK, FLOOR, WATER, MOSS = 'lko_cliff01', 'lrk_flr03', 'lda_water04', 'lko_moss01'
FLECKS = ('lda_ultimate1', 'lda_ultimate2', 'lda_ultimate3')
SKINS = {ROCK: 'ca_rock', FLOOR: 'ca_floor'}
CRYSTALS = {'lda_crystalblue': 'ca_blue', 'lda_crystalgrn': 'ca_green', 'lda_crystalred': 'ca_red', 'lda_crystalylw': 'ca_yellow',
            'lda_crystalprpl': 'ca_violet'}
# The light that each kind of crystal sheds into the cave, in linear colour.
SHED = dict(ca_blue=(.03, .42, 1.), ca_green=(.26, 1., .05), ca_red=(1., .13, .015), ca_yellow=(1., .62, .05), ca_violet=(.80, .05, .75))
POWER = 14.
# How brightly a crystal shows its own picture.
GLOW = 1.0
EDGE, TILE = .20, dict(ca_rock=3.4, ca_floor=3.0)
# The low sun outside shines on the mouth of the cave.
MOUTH = dict(x=-2.7, y=(148.5, 158.5), z=(7.4, 11.2), glow=(2.6, 1.75, 1.05))
# The share of the original's own light that stays, and the least light.
KEPT, LEAST = 1.2, np.array([.0095, .0110, .0140])
LEVEL = 7.4


class Near:
    """Finds the closest of many points quickly, by cells of `size` metres."""

    def __init__(self, points, size=.5):
        self.points, self.size, self.cells = points, size, {}
        for index, key in enumerate(map(tuple, np.floor(points / size).astype(int).tolist())):
            self.cells.setdefault(key, []).append(index)

    def around(self, at, count=1):
        """The `count` closest points, the nearest first, and their distances."""
        x, y, z = np.floor(np.asarray(at) / self.size).astype(int).tolist()
        for reach in (1, 2, 4):
            found = [i for a in range(-reach, reach + 1) for b in range(-reach, reach + 1) for c in range(-reach, reach + 1)
                     for i in self.cells.get((x + a, y + b, z + c), ())]
            if len(found) >= count:
                break
        else:
            found = np.arange(len(self.points))
        found = np.array(found)
        far = np.linalg.norm(self.points[found] - at, axis=1)
        order = far.argsort()[:count]
        return found[order], far[order]


def carve(points, normals, floor):
    """How far the surface moves along its normals. `floor` is 1 on the floor
    and 0 on the rock."""
    warp = np.column_stack([lattice(points * .35, 41 + i) for i in range(3)])
    at = points + 1.1 * warp
    ridge = 1 - 2 * np.abs(lattice(at * [.55, .55, .8], 3))
    broken = lattice(at * 1.5, 5)
    # Broken blocks: the rock steps in and out along slanted planes.
    slant = at @ np.array([[.8, .3, .5], [-.4, .7, .6]]).T * 1.1
    block = lattice(np.column_stack([np.floor(slant), np.floor(at[:, 2] * .9)]) + .5, 23)
    steps = at[:, 2] * 1.35 + .5 * lattice(points * [.3, .3, .2], 9)
    ledge = smooth(.25, .75, steps - np.floor(steps)) - .5
    level = np.abs(normals[:, 2])
    rock = (.24 * ridge + .10 * block + .11 * np.sign(broken) * np.abs(broken) ** .6 + .13 * ledge * (1 - level)
            + .05 * lattice(points * 3.4, 11) + .025 * lattice(points * 7.5, 13) - .10)
    # Rock that comes into the cave would get into the camera's way.
    rock = np.where(rock > .06, .06 + .25 * (rock - .06), rock)
    ground = .035 * lattice(points * .8, 17) + .018 * lattice(points * 2.7, 19)
    return rock * (1 - floor) + ground * floor


def surface(rooms, places):
    """The cave's whole rock as one divided surface."""
    parts = [(room, mesh) for room in places for mesh in read(rooms / f'{room}.glb', tuple(SKINS))]
    points = np.concatenate([mesh['points'] + places[room] for room, mesh in parts])
    start = np.cumsum([0] + [len(mesh['points']) for _, mesh in parts])
    faces = np.concatenate([mesh['faces'] + s for (_, mesh), s in zip(parts, start)])
    solid = np.linalg.norm(face_normals(points, faces), axis=1) > 1e-7
    owner = np.concatenate([np.full(len(mesh['points']), i) for i, (_, mesh) in enumerate(parts)])
    fields = np.column_stack([np.concatenate([mesh['uv2'] for _, mesh in parts]), owner])
    points, fields, faces, fixed = divide(points, fields, faces[solid], EDGE)
    owner = np.rint(fields[:, 2]).astype(int)
    kind = np.array([mesh['texture'] == FLOOR for _, mesh in parts], float)[owner]
    name = weld(points)
    normals = vertex_normals(points, faces, name)
    move = carve(points, normals, kind)
    move[fixed] = 0
    move = average(name, np.column_stack([move, np.ones_like(move)]))
    move = move[:, 0] / move[:, 1]
    made = points + normals * move[:, None]
    return dict(parts=parts, before=points, points=made, normals=vertex_normals(made, faces, name), flat=normals,
                uv2=fields[:, :2], faces=faces, owner=owner)


def boxed(points, normals, faces, tile):
    """Texture places from the side that each triangle faces, so that no
    picture is stretched. Gives the corners' order and their places."""
    side = np.abs(unit(normals[faces].sum(1))).argmax(1)
    key = faces + side[:, None] * len(points)
    used, local = np.unique(key, return_inverse=True)
    corner, axis = used % len(points), used // len(points)
    at = points[corner] / tile
    uv = np.where((axis == 0)[:, None], at[:, [1, 2]], np.where((axis == 1)[:, None], at[:, [0, 2]], at[:, [0, 1]]))
    return corner, uv, local.reshape(-1, 3)


def pieces(points, faces):
    """The triangles of each connected part."""
    name = weld(points)
    label = np.arange(name.max() + 1)
    corner = name[faces]
    while True:
        low = label[corner].min(1)
        before = label.copy()
        np.minimum.at(label, corner.ravel(), np.repeat(low, 3))
        label = label[label]
        if (label == before).all():
            break
    group = label[corner[:, 0]]
    return [faces[group == g] for g in np.unique(group)]


def shard(rng, foot, way, long, wide):
    """One six-sided crystal with an uneven point. Every face is flat."""
    side = unit(np.cross(way, [.3, .2, .93] if abs(way[2]) < .9 else [1., 0, 0]))
    other = np.cross(way, side)
    turn = np.arange(6) / 6 * 2 * np.pi + rng.uniform(0, 1) + rng.uniform(-.16, .16, 6)
    size = wide * rng.uniform(.80, 1.08, 6)
    ring = np.cos(turn)[:, None] * side + np.sin(turn)[:, None] * other
    neck = long * rng.uniform(.66, .80) + wide * rng.uniform(-.30, .30, 6)
    top = foot + way * long + (side * rng.uniform(-.3, .3) + other * rng.uniform(-.3, .3)) * wide
    low, high = foot + ring * size[:, None] * .90, foot + ring * size[:, None] + way * np.minimum(neck, long * .93)[:, None]
    out = []
    for i in range(6):
        j = (i + 1) % 6
        out += [(low[i], low[j], high[j]), (low[i], high[j], high[i]), (high[i], high[j], top)]
    corner = np.array(out)
    flat = unit(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]))
    # Both halves of a side share a normal, so that no line crosses it.
    for i in range(6):
        flat[3 * i:3 * i + 2] = unit(flat[3 * i:3 * i + 2].sum(0))
    if (flat * (corner.mean(1) - foot - way * long * .4)).sum() < 0:
        corner, flat = corner[:, ::-1], -flat
    points = corner.reshape(-1, 3)
    along = (points - foot) @ way / long
    around = np.arange(18).repeat(3) // 9
    across = ((points - foot) @ side + (points - foot) @ other * .37)
    uv = np.column_stack([across * .55 + around * .29 + rng.uniform(), np.clip(along, .01, .99)])
    return points, np.repeat(flat, 3, 0), uv


def spires(points, faces):
    """The original's clusters are single mounds with sharp points and an open
    foot. Gives the middle of the foot and the points, or nothing for a
    single crystal, which is closed."""
    name = weld(points)
    corner, tris = name[faces], points[faces]
    ends = np.sort(np.concatenate([corner[:, [0, 1]], corner[:, [1, 2]], corner[:, [2, 0]]]), 1)
    edge, uses = np.unique(ends, axis=0, return_counts=True)
    rim = np.unique(edge[uses == 1])
    if not len(rim):
        return None
    turn = np.zeros(name.max() + 1)
    for i in range(3):
        a, b = unit(tris[:, (i + 1) % 3] - tris[:, i]), unit(tris[:, (i + 2) % 3] - tris[:, i])
        np.add.at(turn, corner[:, i], np.degrees(np.arccos(np.clip((a * b).sum(1), -1, 1))))
    place = np.zeros((name.max() + 1, 3))
    place[name] = points
    sharp = np.setdiff1d(np.unique(corner)[turn[np.unique(corner)] < 195], rim)
    return place[rim].mean(0), place[sharp]


def clusters(rng, meshes, rock):
    """The shards of all the crystals, by material."""
    made, seeds = {}, []
    for mesh in meshes:
        skin = CRYSTALS[mesh['texture']]
        for faces in pieces(mesh['points'], mesh['faces']):
            if spire := spires(mesh['points'], faces):
                foot, tips = spire
                tall = np.linalg.norm(tips - foot, axis=1).max()
                for tip in tips:
                    way, long = unit(tip - foot), np.linalg.norm(tip - foot)
                    # The crystals stand side by side and not all in one place.
                    start = foot + unit(rng.normal(0, 1, 3)) * tall * .07
                    way, long = unit(tip - start), np.linalg.norm(tip - start)
                    wide = tall * rng.uniform(.085, .12) * (.45 + .55 * long / tall)
                    made.setdefault(skin, []).append(shard(rng, start - way * tall * .10, way, long + tall * .10, wide))
                    seeds.append((skin, start, way, long, wide))
                continue
            points = np.unique(mesh['points'][faces.ravel()].round(4), axis=0)
            middle = points.mean(0)
            _, _, axes = np.linalg.svd(points - middle, full_matrices=False)
            at = (points - middle) @ axes.T
            low, high = at[:, 0].min(), at[:, 0].max()
            ends = middle + axes[0] * np.array([low, high])[:, None]
            near = [rock.around(end)[1][0] for end in ends]
            foot, tip = ends if near[0] + (.02 if ends[0][2] > ends[1][2] else 0) <= near[1] else ends[::-1]
            long, wide = high - low, max(np.percentile(np.linalg.norm(at[:, 1:], axis=1), 80), .012)
            way = unit(tip - foot)
            wide = min(wide, long * .42)
            made.setdefault(skin, []).append(shard(rng, foot - way * long * .06, way, long * 1.06, wide))
            seeds.append((skin, foot, way, long, wide))
    # Smaller shards crowd round the foot of each large one.
    for skin, foot, way, long, wide in [seed for seed in seeds if seed[3] > .45]:
        for _ in range(rng.integers(2, 5)):
            lean = unit(way + rng.normal(0, .42, 3))
            around = np.cross(way, unit(rng.normal(0, 1, 3)))
            size = long * rng.uniform(.10, .36)
            made[skin].append(shard(rng, foot + unit(around) * wide * rng.uniform(.8, 1.7), lean, size, size * rng.uniform(.13, .22)))
    return made, seeds


def chips(rng, meshes, seeds, made, rock, close):
    """Loose splinters where the original paints coloured flecks."""
    feet = np.array([seed[1] for seed in seeds])
    for mesh in meshes:
        tris = mesh['points'][mesh['faces']]
        area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) / 2
        for tri, count in zip(tris, rng.poisson(area * 16)):
            up = unit(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
            for a, b in rng.uniform(0, 1, (count, 2)):
                a, b = (1 - a, 1 - b) if a + b > 1 else (a, b)
                at = tri[0] + a * (tri[1] - tri[0]) + b * (tri[2] - tri[0])
                at = at + up * ((rock['points'][close.around(at)[0][0]] - at) @ up)
                skin = seeds[np.linalg.norm(feet - at, axis=1).argmin()][0]
                way = unit(rng.normal(0, 1, 3))
                way = unit(way - (way @ up) * up * .85)
                long = rng.uniform(.025, .10)
                made.setdefault(skin, []).append(shard(rng, at + up * .012 - way * long / 2, way, long, long * rng.uniform(.14, .24)))


def spikes(rng, rock):
    """Stalactites under the roof. They hang above the characters' heads."""
    roof = np.flatnonzero((rock['flat'][:, 2] < -.72) & np.isin(rock['owner'], [i for i, (_, m) in enumerate(rock['parts']) if m['texture'] == ROCK]))
    at = rock['points'][roof]
    chance = smooth(.15, .75, lattice(at * .42, 71) + .3 * lattice(at * 1.6, 73))
    picked = roof[rng.uniform(0, 1, len(roof)) < chance * .028]
    ground = rock['points'][rock['flat'][:, 2] > .6]
    out = []
    for index in picked:
        top = rock['points'][index]
        below = ground[np.linalg.norm(ground[:, :2] - top[:2], axis=1) < .8]
        below = below[below[:, 2] < top[2] - .5]
        if not len(below):
            continue
        long = min(rng.gamma(2.2, .16) + .10, top[2] - below[:, 2].max() - 2.35)
        if long < .10:
            continue
        wide = (.035 + .16 * long) * rng.uniform(.8, 1.3)
        rows, sides = 9, 10
        t = np.linspace(-.12, 1, rows)
        turn = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        radius = wide * (np.clip(1 - t, 0, 1) ** 1.25 + .5 * smooth(.25, -.12, t)) * (1 + .16 * np.sin(t * 17 + rng.uniform(0, 6)))
        lean = rng.normal(0, .05, 2)
        grid = np.stack([top[0] + radius[:, None] * np.cos(turn) + lean[0] * long * t[:, None],
                         top[1] + radius[:, None] * np.sin(turn) + lean[1] * long * t[:, None],
                         np.repeat((top[2] - long * t)[:, None], sides, 1)], -1)
        points = grid.reshape(-1, 3)
        points[:, :2] += (lattice(points * 9, 77) * .10 * radius.repeat(sides))[:, None]
        i, j = np.meshgrid(np.arange(rows - 1), np.arange(sides), indexing='ij')
        a, b = i * sides + j, i * sides + (j + 1) % sides
        c, d = a + sides, b + sides
        faces = np.concatenate([np.stack([a, c, b], -1).reshape(-1, 3), np.stack([b, c, d], -1).reshape(-1, 3)])
        normals = vertex_normals(points, faces, np.arange(len(points)))
        if ((points - points.mean(0))[:, :2] * normals[:, :2]).sum() < 0:
            faces, normals = faces[:, ::-1], -normals
        out.append((index, points, normals, faces))
    return out


def rubble(rng, rock):
    """Loose stones and stalagmites. They gather at the foot of the walls,
    where nobody walks, and only small stones lie in the open."""
    floor = np.array([m['texture'] == FLOOR for _, m in rock['parts']])[rock['owner']] & (rock['flat'][:, 2] > .75)
    ground = np.flatnonzero(floor)
    steep = np.flatnonzero(rock['flat'][:, 2] < .35)
    wall = Near(rock['points'][steep], .8)
    out = []
    for index in ground[rng.uniform(0, 1, len(ground)) < .16]:
        at = rock['points'][index]
        near, far = wall.around(at)
        away, far = at - rock['points'][steep[near[0]]], far[0]
        # The floor runs on behind the walls, where nobody sees a stone.
        if far < 2 and away @ rock['flat'][steep[near[0]]] < .04:
            continue
        edge = np.exp(-far / .45)
        if rng.uniform() > .04 + .75 * edge:
            continue
        size = min(rng.gamma(1.6, .045) + .02, .05 + .30 * edge)
        tall = edge > .45 and at[2] > LEVEL and rng.uniform() < .10
        rows, sides = (12, 12) if tall else (9, 12)
        turn, t = np.arange(sides) / sides * 2 * np.pi, np.linspace(0, 1, rows)
        if tall:
            long = rng.uniform(.25, .95)
            radius, high = (.05 + .16 * long) * ((1 - t) ** .8 + .25 * np.exp(-t * 9)) + .004, long * t - .05
        else:
            radius, high = size * np.sin(np.pi * np.clip(t, .02, .98)) ** .7, -size * .62 * np.cos(np.pi * t)
        grid = np.stack([radius[:, None] * np.cos(turn), radius[:, None] * np.sin(turn), np.repeat(high[:, None], sides, 1)], -1).reshape(-1, 3)
        if not tall:
            grid = grid * rng.uniform(.65, 1.25, 3)
            # Flat cuts give a stone its broken faces.
            for _ in range(9):
                way = unit(rng.normal(0, 1, 3))
                over = np.maximum(grid @ way - size * rng.uniform(.42, .75), 0)
                grid = grid - over[:, None] * way
        grid = grid + unit(grid + 1e-6) * (lattice(grid / max(size, .06) * 1.7 + index, 83) * size * .10)[:, None]
        points = grid + at + [0, 0, 0 if tall else size * .22]
        i, j = np.meshgrid(np.arange(rows - 1), np.arange(sides), indexing='ij')
        a, b = i * sides + j, i * sides + (j + 1) % sides
        faces = np.concatenate([np.stack([a, b, a + sides], -1).reshape(-1, 3), np.stack([b, b + sides, a + sides], -1).reshape(-1, 3)])
        out.append((index, points, vertex_normals(points, faces, np.arange(len(points))), faces))
    return out


def moss(mesh, rock, close):
    """The original's patches of lichen, laid on the new rock."""
    points, fields, faces, _ = divide(mesh['points'], np.column_stack([mesh['uv'], mesh['uv2']]), mesh['faces'], .14)
    flat = vertex_normals(points, faces, weld(points))
    made = np.empty_like(points)
    for i, (point, out) in enumerate(zip(points, flat)):
        near, far = close.around(point, 6)
        front = rock['flat'][near] @ out > 0
        near, far = (near[front], far[front]) if front.any() else (near, far)
        share = 1 / (far + .02)
        step = ((rock['points'][near] - rock['before'][near]) @ out * share).sum() / share.sum()
        made[i] = point + out * (step + .022)
    return dict(points=made, normals=vertex_normals(made, faces, weld(points)), uv=fields[:, :2], uv2=fields[:, 2:], faces=faces)


def pool(mesh, rock, step=.4):
    """The water, as far as the cave's floor lies under it. The original's has
    no light texture, so all of it takes the light of one place on the shore."""
    low, high = mesh['points'].min(0)[:2], mesh['points'].max(0)[:2]
    x, y = np.meshgrid(np.arange(low[0], high[0] + step, step), np.arange(low[1], high[1] + step, step), indexing='ij')
    points = np.column_stack([x.ravel(), y.ravel(), np.full(x.size, LEVEL)])
    bed = np.flatnonzero((rock['flat'][:, 2] > .3) & (rock['points'][:, 2] < LEVEL + .4))
    close = Near(rock['points'][bed] * [1, 1, 0])
    found = [close.around(p * [1, 1, 0]) for p in points]
    wet = (np.array([f[1][0] for f in found]) < .5).reshape(x.shape)
    shore = bed[close.around(np.array([110., 178., 0]))[0][0]]
    index = np.arange(x.size).reshape(x.shape)
    shown = wet[:-1, :-1] & wet[1:, 1:] & wet[:-1, 1:] & wet[1:, :-1]
    a, b, c, d = index[:-1, :-1][shown], index[1:, :-1][shown], index[1:, 1:][shown], index[:-1, 1:][shown]
    faces = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    corner = points[faces].reshape(-1, 3)
    return dict(positions=corner, normals=np.tile([0., 0, 1], (len(corner), 1)), uv=corner[:, :2] / 4, uv2=np.tile(rock['uv2'][shore], (len(corner), 1)),
                indices=np.arange(len(corner))), rock['owner'][shore]


def thrown(shapes, paint):
    """The stalactites and stones, which throw shadows in the bake."""
    start = np.cumsum([0] + [len(s[1]) for s in shapes])
    points = np.concatenate([s[1] for s in shapes])
    return dict(points=points, normals=np.concatenate([s[2] for s in shapes]), uv2=np.zeros((len(points), 2)),
                faces=np.concatenate([s[3] + n for s, n in zip(shapes, start)]), lightmap=None,
                albedo=dantooine_light.mean(paint / 'ca_rock.tga'), cover=1, lamp=False)


def light(rock, made, extra, art, paint, baker, out):
    """Bake the crystals' light."""
    parts = []
    for index, (room, mesh) in enumerate(rock['parts']):
        mine = rock['owner'][rock['faces'][:, 0]] == index
        used, faces = np.unique(rock['faces'][mine], return_inverse=True)
        faces = faces.reshape(-1, 3)
        old = dantooine_light.linear(np.asarray(Image.open(art / f"{mesh['lightmap']}.png").convert('RGB')))
        at = rock['uv2'][used][faces].mean(1)
        size = np.array(old.shape[:2])
        row = np.clip(((1 - at[:, 1]) * size[0]).astype(int), 0, size[0] - 1)
        column = np.clip((at[:, 0] * size[1]).astype(int), 0, size[1] - 1)
        albedo = dantooine_light.mean(paint / f"{SKINS[mesh['texture']]}.tga")
        # Beside the crystals the original's light holds theirs, so that only
        # its fainter share stays.
        rest = old[row, column] * KEPT
        rest = rest * np.minimum(1, .045 / np.maximum(rest.max(1, keepdims=True), 1e-9)) + LEAST
        parts.append(dict(points=rock['points'][used], normals=rock['normals'][used], uv2=rock['uv2'][used], faces=faces,
                          lightmap=mesh['lightmap'], albedo=albedo, cover=1, lamp=False, glow=albedo * rest))
    for skin, shards in made.items():
        points = np.concatenate([s[0] for s in shards])
        parts.append(dict(points=points, normals=np.concatenate([s[1] for s in shards]), uv2=np.zeros((len(points), 2)),
                          faces=np.arange(len(points)).reshape(-1, 3), lightmap=None, albedo=np.full(3, .3), cover=1, lamp=False,
                          glow=np.array(SHED[skin]) * POWER))
    (y0, y1), (z0, z1), x = MOUTH['y'], MOUTH['z'], MOUTH['x']
    corner = np.array([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z0), (x, y1, z1), (x, y0, z1)])
    parts.append(dict(points=corner, normals=np.tile([1., 0, 0], (6, 1)), uv2=np.zeros((6, 2)), faces=np.arange(6).reshape(-1, 3),
                      lightmap=None, albedo=np.zeros(3), cover=1, lamp=False, glow=np.array(MOUTH['glow'])))
    parts += extra
    sky = np.zeros((dantooine_light.HEIGHTS, dantooine_light.YAWS, 3))
    return dantooine_light.bake(baker, parts, sky, dict(way=[0, 0, 1.], rgb=[0, 0, 0]), art, out, bounces=2, soft=.5, directed=True)


def build(rooms, paint, art, baker, reducer, out):
    rng = np.random.default_rng(1500)
    names = [path.stem for path in sorted(rooms.glob('*.glb'))]
    places = {room: np.array(json.loads((rooms / f'{room}.json').read_text())['room_offset'], 'f8') for room in names}
    found = lambda textures: [dict(mesh, room=room, points=mesh['points'] + places[room]) for room in names
                              for mesh in read(rooms / f'{room}.glb', textures)]
    rock = surface(rooms, places)
    gems, flecks, crusts, water = found(tuple(CRYSTALS)), found(FLECKS), found((MOSS,)), found((WATER,))
    close = Near(rock['before'])
    made, seeds = clusters(rng, gems, close)
    chips(rng, flecks, seeds, made, rock, close)
    hung = spikes(rng, rock)
    loose = rubble(rng, rock)
    print(len(loose), 'stones,', len(seeds), 'crystals,', sum(map(len, made.values())), 'with splinters,', len(hung), 'stalactites', flush=True)
    maps = out / 'light'
    maps.mkdir()
    relit = light(rock, made, [thrown(hung + loose, paint)], art, paint, baker, maps)
    index = dict(rooms={}, textures={}, finishes={})
    target = out / 'rooms' / MODULE
    target.mkdir(parents=True)
    used, home = set(), gems[0]['room']
    for room in names:
        surfaces, cuts = [], {}
        joined = {}
        for number, (owner, mesh) in enumerate(rock['parts']):
            if owner != room:
                continue
            cuts[mesh['node']] = len(mesh['faces'])
            skin = SKINS[mesh['texture']]
            mine = rock['faces'][rock['owner'][rock['faces'][:, 0]] == number]
            corner, uv, faces = boxed(rock['points'], rock['normals'], mine, TILE[skin])
            joined.setdefault((skin, mesh['lightmap']), []).append((rock['points'][corner], rock['normals'][corner], uv, rock['uv2'][corner], faces))
        for index_, points, normals, faces in hung + loose:
            owner, mesh = rock['parts'][rock['owner'][index_]]
            if owner != room:
                continue
            corner, uv, local = boxed(points, normals, faces, TILE['ca_rock'])
            joined.setdefault(('ca_rock', mesh['lightmap']), []).append((points[corner], normals[corner], uv, np.tile(rock['uv2'][index_], (len(corner), 1)), local))
        for (skin, lightmap), parts in joined.items():
            starts = np.cumsum([0] + [len(p[0]) for p in parts])
            surfaces.append(dict(texture=skin, lightmap=relit[lightmap], positions=np.concatenate([p[0] for p in parts]) - places[room],
                                 normals=np.concatenate([p[1] for p in parts]), uv=np.concatenate([p[2] for p in parts]),
                                 uv2=np.concatenate([p[3] for p in parts]),
                                 indices=np.concatenate([p[4] + s for p, s in zip(parts, starts)]).ravel()))
        for mesh in crusts:
            if mesh['room'] == room:
                cuts[mesh['node']] = len(mesh['faces'])
                laid = moss(mesh, rock, close)
                surfaces.append(dict(texture='ca_moss', lightmap=relit[mesh['lightmap']], positions=laid['points'] - places[room],
                                     normals=laid['normals'], uv=laid['uv'], uv2=laid['uv2'], indices=laid['faces'].ravel()))
        for mesh in (*gems, *flecks, *water):
            if mesh['room'] == room:
                cuts[mesh['node']] = len(mesh['faces'])
        if room == home:
            for skin, shards in made.items():
                points = np.concatenate([s[0] for s in shards])
                surfaces.append(dict(texture=skin, glow=[GLOW] * 3, positions=points - places[room], normals=np.concatenate([s[1] for s in shards]),
                                     uv=np.concatenate([s[2] for s in shards]), indices=np.arange(len(points))))
        for mesh in water:
            if mesh['room'] == room:
                sheet, lead = pool(mesh, rock)
                surfaces.append(sheet | dict(texture='ca_pool', lightmap=relit[rock['parts'][lead][1]['lightmap']],
                                             positions=sheet['positions'] - places[room]))
        index['finishes'][room] = {old: new for old, new in relit.items() if old.startswith(room + '_')}
        for part in surfaces:
            if part['texture'] in TILE:
                land.reduce(part, reducer)
        used |= {part['texture'] for part in surfaces}
        section = dict(version=1, module=MODULE, room=room, low=[-9000] * 3, high=[9000] * 3, cuts=cuts, surfaces=surfaces)
        print(room, len(surfaces), 'surfaces', sum(len(s['indices']) // 3 for s in surfaces), 'triangles', flush=True)
        index['rooms'][room] = packed.encode(section, target / f'{room}.kjroom', True)
    store = out / 'textures'
    store.mkdir()
    with tempfile.TemporaryDirectory() as cooked:
        cooked = Path(cooked)
        land.shrink(paint, thin := cooked / 'thin', used | {'ca_dark'})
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
    for name in ('rooms', 'paint', 'art', 'baker', 'reducer', 'out'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True)
    build(args.rooms, args.paint, args.art, args.baker, args.reducer.resolve(), args.out)


if __name__ == '__main__':
    main()
