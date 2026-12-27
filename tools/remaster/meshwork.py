"""Read the meshes that `kjk` exports, divide them finely and find their normals."""
import json
import struct

import numpy as np


def read(path, wanted):
    """The meshes of one exported room: name, texture, lightmap and arrays."""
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
        if 'node' not in facts or facts.get('texture') not in wanted:
            continue
        part = mesh['primitives'][0]
        fields = part['attributes']
        points = column(fields['POSITION']).astype('f8')
        light = column(fields['TEXCOORD_1']) if 'TEXCOORD_1' in fields else np.zeros((len(points), 2))
        meshes.append(dict(node=facts['node'], texture=facts['texture'], lightmap=facts.get('lightmap'),
                           points=points, uv=column(fields['TEXCOORD_0']).astype('f8') if 'TEXCOORD_0' in fields else np.zeros((len(points), 2)),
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


def divide(points, fields, faces, longest, normals=None, stretch=1.):
    """Halve every edge over `longest` until none is left. Both sides of a
    seam make the same choice, so the surface stays closed. The new points
    follow the curve that the old normals describe. `normals` gives other
    normals, for a mesh with hard edges. `stretch` weighs x, y and z, for
    shorter edges in one direction."""
    name = weld(points)
    if normals is None:
        normals = vertex_normals(points, faces, name)
    else:
        # At a hard edge the two sides have different normals. They would bend
        # away from each other and leave a crack, so such an edge stays straight.
        shared = average(name, normals) / np.bincount(name)[name][:, None]
        normals = np.where((np.linalg.norm(shared, axis=1) > .999)[:, None], normals, 0)
    fixed = borders(faces, name)
    fields = np.column_stack([fields, normals, fixed])
    while True:
        ends = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), 1)
        edges, which = np.unique(ends, axis=0, return_inverse=True)
        which = which.reshape(3, -1).T
        a, b = points[edges[:, 0]], points[edges[:, 1]]
        long = np.sqrt((((a - b) * stretch) ** 2).sum(1)) > longest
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


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)
