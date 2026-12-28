"""Lays the surfaces of a room flat on one light texture, and thins out meshes that already have a place on it.

A part is a dict with `positions`, `normals`, `uv` and `indices`. Lengths are metres.
"""
import ctypes

import numpy as np


def cross(corners):
    return np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])


def spread(links, count):
    """The lowest number that each of `count` things reaches through `links`, which join things in groups."""
    group = np.arange(count)
    while True:
        least = group[links].min(1)
        new = group.copy()
        for i in range(links.shape[1]):
            np.minimum.at(new, links[:, i], least)
        new = new[new]
        if (new == group).all():
            return group
        group = new


def sides(points, faces):
    """The way (0 to 5) in which each triangle is laid flat. A small patch follows the larger patch beside it.

    A patch of a few triangles on a cushion can be smaller than one texel of the light texture. It would get
    no light and look like a dark tear.
    """
    corners = points[faces].astype(float)
    normal = cross(corners)
    size = np.linalg.norm(normal, axis=1)
    area = size / 2
    normal /= np.maximum(size, 1e-12)[:, None]
    six = np.stack([way * normal[:, axis] for axis in range(3) for way in (1, -1)], 1)
    six[area < 1e-9] = 1
    side = six.argmax(1)

    # The pairs of triangles that share an edge, and the length of that edge.
    _, same = np.unique(points.round(4), axis=0, return_inverse=True)
    key = same.reshape(-1)[faces]
    edge = np.sort(np.concatenate([key[:, [0, 1]], key[:, [1, 2]], key[:, [2, 0]]]), 1)
    owner = np.tile(np.arange(len(faces)), 3)
    length = np.concatenate([np.linalg.norm(corners[:, (i + 1) % 3] - corners[:, i], axis=1) for i in range(3)])
    order = np.lexsort((edge[:, 1], edge[:, 0]))
    edge, owner, length = edge[order], owner[order], length[order]
    pair = (edge[1:] == edge[:-1]).all(1)
    a, b, shared = owner[1:][pair], owner[:-1][pair], length[1:][pair]
    if not len(a):
        return side

    for turn in range(40):
        joined = side[a] == side[b]
        patch = spread(np.stack([a[joined], b[joined]], 1), len(faces))
        total = np.bincount(patch, area, len(faces))[patch]
        small = total < (.0025 if turn < 12 else .006)
        x, y, both = np.concatenate([a, b]), np.concatenate([b, a]), np.concatenate([shared, shared])
        on = small[x] & (side[x] != side[y]) & (total[y] >= total[x])
        vote = np.zeros((len(faces), 6))
        np.add.at(vote, (x[on], side[y[on]]), both[on] + 1e-6)
        vote[six < .12] = 0
        move = vote.max(1) > 0
        if not move.any():
            break
        side = np.where(move, vote.argmax(1), side)
    return side


def charts(points, faces, cell=None):
    """A number for each triangle, and the axis along which it is laid flat.

    Joined triangles that face the same way have the same number.
    """
    side = sides(points, faces)
    _, same = np.unique(points.round(4), axis=0, return_inverse=True)
    key = same.reshape(-1)[faces] * 6 + side[:, None]
    if cell is not None:
        key = key * (cell.max() + 1) + cell[:, None]
    _, key = np.unique(key, return_inverse=True)
    key = key.reshape(-1, 3)
    group = spread(key, key.max() + 1)
    return np.unique(group[key[:, 0]], return_inverse=True)[1].reshape(-1), side // 2


def bounds(corners, chart):
    low = np.full((chart.max() + 1, 3), 1e9)
    high = -low
    np.minimum.at(low, chart, corners.min(1))
    np.maximum.at(high, chart, corners.max(1))
    return low, high


def flatten(part, first):
    """Cuts one part into charts and lays each one flat. The charts get numbers from `first` on. Returns their sizes."""
    if 'own' in part:  # This part brings its own flat outline.
        low = part['own'].min(0)
        part.update(corner=np.arange(len(part['positions'])), faces=part['indices'], flat=part['own'] - low,
                    chart=np.full(len(part['positions']), first))
        return [tuple(np.ptp(part['own'], 0))]
    points, faces = part['positions'], part['indices']
    chart, axis = charts(points, faces)

    # A chart that fills little of its rectangle is cut into pieces of 60 cm.
    corners = points[faces].astype(float)
    area = abs(cross(corners)).max(1) / 2
    low, high = bounds(corners, chart)
    size = high - low
    along = np.zeros(len(low), int)
    along[chart] = axis
    face = size.copy()
    face[np.arange(len(along)), along] = 1
    full = np.bincount(chart, area) / np.maximum(face.prod(1), 1e-9)
    poor = (full < .4) & (np.sort(size, 1)[:, 2] > .6)
    grid = np.floor((corners.mean(1) + 20) / .6).astype(np.int64)
    cell = np.where(poor[chart], 1 + grid[:, 0] + 100 * grid[:, 1] + 10000 * grid[:, 2], 0)
    cell = np.unique(cell, return_inverse=True)[1].reshape(-1)
    chart, axis = charts(points, faces, cell)

    used, back = np.unique(np.stack([np.repeat(chart, 3), faces.reshape(-1)], 1), axis=0, return_inverse=True)
    owner, corner = used[:, 0], used[:, 1]
    along = np.zeros(chart.max() + 1, int)
    along[chart] = axis
    way, p = along[owner][:, None], points[corner]
    flat = np.where(way == 0, p[:, 1:], np.where(way == 1, p[:, [0, 2]], p[:, :2])).astype(float)
    low = np.full((len(along), 2), 1e9)
    high = -low
    np.minimum.at(low, owner, flat)
    np.maximum.at(high, owner, flat)
    part.update(corner=corner, faces=back.reshape(-1, 3), flat=flat - low[owner], chart=owner + first)
    return list(map(tuple, high - low))


def unwrap(parts, texels=2048):
    """Gives every part a place on one square light texture, which is `texels` wide after the bake.

    Each part gets `uv2` from 0 to 1, `corner` with the number of the old point of each new point, and `faces`.
    The game stores the light in blocks of 4 by 4 texels. Two charts in one block would tint each other, and a
    bright one would leave a pale spot on a dark one. So every chart has its own blocks.
    """
    sizes = []
    for part in parts:
        sizes += flatten(part, len(sizes))
    sizes = np.array(sizes)

    # What stays smaller than 6 cm is stored larger, so that some texels lie inside it.
    grow = np.clip(.06 / np.maximum(sizes.max(1), 1e-4), 1, 8)
    sizes = sizes * grow[:, None]
    turn = sizes[:, 1] > sizes[:, 0]
    sizes[turn] = sizes[turn][:, ::-1]

    # Rows from the tallest chart to the lowest. The square grows until all rows fit.
    order = np.argsort(-sizes[:, 1], kind='stable')
    side = max(sizes[:, 0].max() * 1.02, np.sqrt(sizes.prod(1).sum()))
    while True:
        texel = side / texels
        # The texels and blocks that each chart fills. It starts 2 texels inside its first block, and 1 texel stays
        # free behind it, because the bake spreads the light over the edge.
        blocks = np.ceil((sizes / texel + 3) / 4).astype(int)
        x = y = row = 0
        spot = np.zeros_like(blocks)
        for n in order:
            wide, high = blocks[n]
            if x + wide > texels // 4:
                x, y, row = 0, y + row, 0
            spot[n] = x, y
            x += wide
            row = max(row, high)
        if y + row <= texels // 4:
            break
        side *= 1.01
    spot = (spot * 4 + 2) * texel
    for part in parts:
        c = part['chart']
        flat = part['flat'] * grow[c][:, None]
        part['uv2'] = (np.where(turn[c][:, None], flat[:, ::-1], flat) + spot[c]) / side
    print(len(sizes), 'charts on a light texture of', round(side, 1), 'm, with texels of', round(100 * texel, 2), 'cm')


def slim(mesh, limit=.0002, edges=True):
    """Joins triangles that lie flat side by side. No surface moves more than `limit` metres. All borders stay as they are with `edges`."""
    import meshoptimizer
    from meshoptimizer import simplifier
    faces = np.ascontiguousarray(np.asarray(mesh['faces']).reshape(-1), 'u4')
    if len(faces) < 9000 or edges and mesh.get('uv2') is None:
        return mesh
    # The Python package does not declare the arguments of this function itself.
    whole, real, size = ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_float), ctypes.c_size_t
    function = simplifier.lib.meshopt_simplifyWithAttributes
    function.argtypes = [whole, whole, size, real, size, size, real, size, real, size,
                         ctypes.POINTER(ctypes.c_ubyte), size, ctypes.c_float, ctypes.c_uint, real]
    function.restype = size

    soft = mesh.get('uv2') is None
    points, normals, uv, uv2 = (np.ascontiguousarray(mesh[k], 'f4') for k in ('points', 'normals', 'uv', 'uv' if soft else 'uv2'))
    corners = points[faces.reshape(-1, 3)]
    metres = np.linalg.norm(corners[:, 1] - corners[:, 0], axis=1).sum() / max(
        np.linalg.norm(uv2[faces[1::3]] - uv2[faces[0::3]], axis=1).sum(), 1e-9)  # The width of the light texture.
    extra = np.ascontiguousarray(np.concatenate([normals, uv2 * metres, uv], 1), 'f4')
    out = np.zeros(len(faces), 'u4')
    count = meshoptimizer.simplify_with_attributes(
        out, faces, points, extra, np.array([.004, .004, .004, .2, .2, .05, .05], 'f4'),
        target_index_count=0, target_error=limit, result_error=np.zeros(1, 'f4'),
        options=(meshoptimizer.SIMPLIFY_LOCK_BORDER if edges else 0) | meshoptimizer.SIMPLIFY_ERROR_ABSOLUTE)
    used, new = np.unique(out[:count], return_inverse=True)
    return mesh | dict(points=points[used], normals=normals[used], uv=uv[used], uv2=None if soft else uv2[used],
                       faces=new.reshape(-1, 3))
