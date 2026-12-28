"""Looks for gaps, visible back sides and flickering surfaces in a room.

    blender -b --factory-startup -P gaps.py -- <room.glb> <low x,y,z> <high x,y,z> [<open x0,x1,y0,y1,z0,z1>]...

It casts rays in all directions from points in the box between `low` and `high`.
A gap is a ray that leaves the room without a hit. A ray that ends or leaves in an
`open` box, such as a doorway, does not count. A back side is a first hit on the rear
of a surface. Two surfaces flicker if they lie within 0.7 mm of each other. Two
surfaces cut through each other if each lies up to 15 mm in front of the other in one place.
"""
import collections
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).parent))
import json
import struct

args = sys.argv[sys.argv.index('--') + 1:]
low, high = (np.array([float(x) for x in a.split(',')]) for a in args[1:3])
opens = [np.array([float(x) for x in a.split(',')]).reshape(3, 2) for a in args[3:]]


def load(path):
    data = Path(path).read_bytes()
    size = struct.unpack_from('<I', data, 12)[0]
    head, body = json.loads(data[20:20 + size]), data[28 + size:]

    def values(number):
        a = head['accessors'][number]
        view = head['bufferViews'][a['bufferView']]
        width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        kind = np.dtype({5126: '<f4', 5125: '<u4', 5123: '<u2', 5122: '<i2', 5120: 'i1'}[a['componentType']])
        step = view.get('byteStride', width * kind.itemsize)
        start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
        out = np.ndarray((a['count'], width), kind, body, start, (step, kind.itemsize))
        return out / np.iinfo(kind).max if a.get('normalized') else out

    points, normals, faces, names, first = [], [], [], [], 0
    for node in head['nodes']:
        part = head['meshes'][node['mesh']]['primitives'][0] if 'mesh' in node else None
        # Soft shadows lie on other surfaces on purpose.
        if not part or 'shadow' in head['meshes'][node['mesh']]['name'] or not head['accessors'][part['indices']]['count']:
            continue
        p, f = values(part['attributes']['POSITION']), values(part['indices']).reshape(-1, 3).astype(int)
        p = p * node.get('scale', [1, 1, 1]) + node.get('translation', [0, 0, 0])
        n = values(part['attributes']['NORMAL'])
        points.append(p)
        normals.append(n[f].mean(1))
        faces.append(f + first)
        names += [node['name']] * len(f)
        first += len(p)
    return np.concatenate(points), np.concatenate(normals), np.concatenate(faces), names


points, normals, faces, names = load(args[0])
tree = BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)
corners = points[faces].astype(float)
flat = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
size = np.linalg.norm(flat, axis=1)
flat /= np.maximum(size, 1e-12)[:, None]


def cast(o, d):
    hit = tree.ray_cast(Vector(o), Vector(d))
    return None if hit[0] is None else (hit[3], hit[2])


def outward(p):
    return any(((p >= box[:, 0]) & (p <= box[:, 1])).all() for box in opens)


def escapes(o, d):
    """Whether the ray leaves through an open box."""
    for box in opens:
        with np.errstate(divide='ignore'):
            a, b = (box[:, 0] - o) / d, (box[:, 1] - o) / d
        if np.minimum(a, b).max() <= np.maximum(a, b).min():
            return True
    return False


rng = np.random.default_rng(3)
count = 9000
k = np.arange(count) + .5
z = 1 - 2 * k / count
sphere = np.stack([np.sqrt(1 - z * z) * np.cos(k * 2.399963), np.sqrt(1 - z * z) * np.sin(k * 2.399963), z], 1)
gaps, backs, close = (collections.defaultdict(list) for _ in range(3))
used = 0
cross = collections.defaultdict(lambda: ([], []))
grid = [np.linspace(a, b, max(2, int((b - a) / s) + 1)) for a, b, s in zip(low, high, (1.0, 1.1, .75))]
for o in np.stack(np.meshgrid(*grid, indexing='ij'), -1).reshape(-1, 3):
    o = o + rng.uniform(-.15, .15, 3)
    near = tree.find_nearest(Vector(o))
    if near[3] < .12:
        continue
    turn, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    rays = sphere @ turn
    hits = [cast(o, d) for d in rays]
    behind = [h is not None and normals[h[1]] @ d > .05 for h, d in zip(hits, rays)]
    if np.mean(behind) > .25:      # This point lies inside something solid.
        continue
    used += 1
    for d, h, b in zip(rays, hits, behind):
        if h is None:
            if escapes(o, d):
                continue
            side = np.cross(d, [.3, .5, .8])
            side /= np.linalg.norm(side)
            other = np.cross(d, side)
            found = []
            for wide in (.001, .002, .004, .008, .016, .03, .06):
                for t in np.arange(8) * np.pi / 4:
                    q = d + wide * (np.cos(t) * side + np.sin(t) * other)
                    e = cast(o, q)
                    if e:
                        found.append((e[0], names[e[1]], o + q * e[0]))
                if len(found) > 2:
                    break
            if found:
                found.sort(key=lambda x: x[0])
                gaps[tuple(np.round(found[0][2] / .4).astype(int))].append((found[0][2], sorted({x[1] for x in found}), o, d))
        else:
            p = o + d * h[0]
            if b and not outward(p):
                backs[(names[h[1]], *np.round(p / .3).astype(int))].append((p, o, d))
            again = cast(p + d * 1e-5, d)
            if again and names[again[1]] != names[h[1]] and .0007 < again[0] * abs(flat[h[1]] @ d) < .015 and abs(flat[h[1]] @ flat[again[1]]) > .9 and not outward(p):
                pair = sorted((names[h[1]], names[again[1]]))
                cross[(*pair, *np.round(p / .4).astype(int))][names[h[1]] == pair[0]].append((p, o, d))
            if again and again[0] * abs(flat[h[1]] @ d) < .0007 and abs(flat[h[1]] @ flat[again[1]]) > .999 and names[again[1]] != names[h[1]] and not outward(p):
                close[(*sorted((names[h[1]], names[again[1]])), *np.round(p / .4).astype(int))].append((p, o, d))
cross = {k: min(a, b, key=len) for k, (a, b) in cross.items() if min(len(a), len(b)) > 2}
print('POINTS', used, 'RAYS', used * count, 'GAP RAYS', sum(map(len, gaps.values())), 'BACK RAYS', sum(map(len, backs.values())), 'FLICKER RAYS', sum(map(len, close.values())))


def show(title, groups, most):
    for key, rays in sorted(groups.items(), key=lambda x: -len(x[1]))[:most]:
        p = np.mean([r[0] for r in rays], 0).round(2).tolist()
        text = ' '.join(rays[0][1]) if title == 'GAP' else ' '.join(str(x) for x in key if isinstance(x, str))
        print(title, len(rays), p, 'from', np.round(rays[0][-2], 2).tolist(), text)


show('GAP', gaps, 90)
show('BACK', backs, 40)
show('FLICKER', close, 40)
show('CROSS', cross, 60)
