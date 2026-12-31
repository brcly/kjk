"""Shapes for the round rooms and the doorways of the Enclave.

Every function returns parts. A part is a dict with `texture`, `positions`, `normals`, `uv` in metres and `indices`. Lengths are metres.
"""
import numpy as np

from relief import Grid


def bevelled(profile, width=.012):
    """Cuts each sharp corner of a profile of (r, z), so that its edges catch light. Returns the new points and which old piece each new piece belongs to."""
    p = np.asarray(profile, float)
    points, piece = [p[0]], []
    for k in range(1, len(p) - 1):
        for other, last in ((p[k - 1], True), (p[k + 1], False)):
            way = other - p[k]
            points.append(p[k] + way * min(width / np.linalg.norm(way), .3))
            piece.append(k - 1)
    return np.array([*points, p[-1]]), np.array(piece + [len(p) - 2])


def grid_parts(points, flat, kinds, material, inward):
    """Parts from a grid of points. `material` has for each cell the number of a paint in `kinds`."""
    grid = Grid(points, flat, material, inward)
    out = []
    for number, texture in enumerate(kinds):
        mesh = grid.mesh(number, None, 1.0)
        if mesh:
            out.append(dict(texture=texture, lightmap='x', new=True, positions=mesh['points'], normals=mesh['normals'], uv=mesh['uv'] + grid.low, indices=mesh['faces']))
    return out


def turned(profile, kinds, angles, relief=None, step=.3, cuts=(), bevel=.012):
    """Turns a profile of (r, z) round the middle. `kinds` names the paint of each piece.

    The surface is seen from the left side of the way the profile runs, with r to the right and z up, so a wall runs down and a floor runs inward.
    `angles` are degrees, or a function that gives them for a radius. `relief(angle, s, r)` is the height over the surface. `cuts` adds grid lines at places `s` along the profile.
    """
    p, piece = bevelled(profile, bevel) if bevel else (np.asarray(profile, float), np.arange(len(profile) - 1))
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    marks = np.unique(np.round(np.r_[way, [c for c in cuts if 0 < c < way[-1]]], 5))
    s = [marks[0]]
    for a, b in zip(marks, marks[1:]):
        s += list(np.linspace(a, b, max(1, int(np.ceil((b - a) / step))) + 1)[1:])
    s = np.array(s)
    r, z = np.interp(s, way, p[:, 0]), np.interp(s, way, p[:, 1])
    # Each corner takes the mean direction of the pieces beside it.
    tangent = np.diff(np.stack([r, z], 1), axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    mean = np.concatenate([tangent[:1], tangent[1:] + tangent[:-1], tangent[-1:]])
    mean /= np.linalg.norm(mean, axis=1, keepdims=True)
    out_r, out_z = mean[:, 1:2], -mean[:, 0:1]
    a = np.array([angles(x) for x in r]) if callable(angles) else np.tile(np.asarray(angles, float), (len(s), 1))
    high = relief(a, s[:, None], r[:, None]) if relief else np.zeros_like(a)
    R, Z, turn = r[:, None] + out_r * high, z[:, None] + out_z * high, np.radians(a)
    points = np.stack([R * np.cos(turn), R * np.sin(turn), Z], -1)
    inward = np.stack([out_r * np.cos(turn), out_r * np.sin(turn), out_z * np.ones_like(turn)], -1)
    middle = np.clip(np.searchsorted(way, (s[1:] + s[:-1]) / 2) - 1, 0, len(piece) - 1)
    names = sorted(set(kinds))
    material = np.array([names.index(kinds[piece[k]]) for k in middle])[:, None] * np.ones((1, a.shape[1] - 1), int)
    flat = np.stack([turn * r.mean(), np.broadcast_to(s[:, None], turn.shape)], -1)
    parts = grid_parts(points, flat, names, material, inward)
    level = abs(np.ptp(z)) < .5 * np.ptp(r)
    for part in parts:  # A floor or a ceiling lies flat on its picture, so that joints and pebbles run straight.
        if level:
            part['uv'] = part['positions'][:, :2].copy()
    return parts


def plate(u, v, place, texture, inward, height=None, uv=None):
    """A sheet over the lines `u` and `v`. `place(U, V, D)` gives the points, where `D` is the height from `height(U, V)`."""
    U, V = np.meshgrid(u, v, indexing='ij')
    D = height(U, V) if height else np.zeros_like(U)
    return grid_parts(np.stack(np.broadcast_arrays(*place(U, V, D)), -1).astype(float), np.stack([U, V], -1), [texture], np.zeros((len(u) - 1, len(v) - 1), int), np.asarray(inward, float))


def block(low, high, texture, bevel=.008):
    """A box with cut edges. Its large sides stay flat in the light."""
    low, high = np.asarray(low, float), np.asarray(high, float)
    corners = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)])
    points, normals = [], []
    for axis in range(3):
        for c in corners:
            sign = 2 * c - 1
            p = np.where(c, high, low) - sign * bevel
            p[axis] += sign[axis] * bevel
            points.append(p)
            normals.append(np.eye(3)[axis] * sign[axis])
    at = lambda axis, c: axis * 8 + c[0] * 4 + c[1] * 2 + c[2]
    faces = []
    for axis in range(3):
        a, b = [k for k in range(3) if k != axis]
        for side in (0, 1):
            ring = []
            for x, y in ((0, 0), (1, 0), (1, 1), (0, 1)):
                c = [0] * 3
                c[axis], c[a], c[b] = side, x, y
                ring.append(at(axis, c))
            faces += [(ring[0], ring[1], ring[2]), (ring[0], ring[2], ring[3])]
        for x in (0, 1):       # The cut edges that run along this axis.
            for y in (0, 1):
                ends = []
                for side in (0, 1):
                    c = [0] * 3
                    c[axis], c[a], c[b] = side, x, y
                    ends.append((at(a, c), at(b, c)))
                (p, q), (t, w) = ends
                faces += [(p, q, w), (p, w, t)]
    for c in corners:
        faces.append(tuple(at(axis, c) for axis in range(3)))
    points, normals, faces = np.array(points), np.array(normals, float), np.array(faces)
    return part_of(points, normals, faces, texture)


def part_of(points, normals, faces, texture):
    """A part from triangles in any order. Each one is turned to the side of its normals. The picture lies on it along the axis it faces."""
    turn = np.einsum('ij,ij->i', np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]]), normals[faces].sum(1)) < 0
    faces = np.where(turn[:, None], faces[:, ::-1], faces)
    axis = abs(normals).argmax(1)
    uv = np.where((axis == 0)[:, None], points[:, 1:], np.where((axis == 1)[:, None], points[:, [0, 2]], points[:, :2]))
    return dict(texture=texture, lightmap='x', new=True, positions=points, normals=normals, uv=uv, indices=faces)


def prism(outline, wide, texture, bevel=.010):
    """A shape that is cut from a board: an outline of (r, z) and its width. It stands along x with its middle at y = 0."""
    p = np.asarray(outline, float)
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    p = p if area > 0 else p[::-1]
    way = np.roll(p, -1, 0) - p
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    out = np.stack([way[:, 1], -way[:, 0]], 1)
    points, normals, faces, n, h = [], [], [], len(p), wide / 2
    corner = out + np.roll(out, 1, 0)
    inner = p - bevel * corner / np.maximum(np.einsum('ij,ij->i', corner, out), .3)[:, None]
    for side in (-1, 1):
        points += [(x, side * h, z) for x, z in inner]
        normals += [(0, side, 0)] * n
    for side in (0, 1):
        faces += [(side * n, side * n + k, side * n + k + 1) for k in range(1, n - 1)]
    for k in range(n):
        first, q = len(points), (k + 1) % n
        for end in (k, q):
            for y in (-h + bevel, h - bevel):
                points.append((p[end][0], y, p[end][1]))
                normals.append((out[k][0], 0, out[k][1]))
        faces += [(first, first + 1, first + 3), (first, first + 3, first + 2), (first, first + 2, q), (first, q, k), (first + 1, first + 3, n + q), (first + 1, n + q, n + k)]
    return part_of(np.array(points, float), np.array(normals, float), np.array(faces), texture)


def moved(part, degrees=0.0, by=(0, 0, 0)):
    """The part, turned round the upright line through zero and then moved."""
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    turn = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    return part | dict(positions=part['positions'] @ turn + by, normals=part['normals'] @ turn)
