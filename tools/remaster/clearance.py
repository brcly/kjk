"""Check protected circulation and animation volumes before a room bake."""

from itertools import chain

import numpy as np


def check_treads(scene, paths):
    """Check both foot tracks, optionally giving the end elevation for a ramp."""
    if not paths:
        return
    for path in paths:
        x, y, end_x, end_y, height = path[:5]
        (end_height,) = path[5:] or (height,)
        direction = np.array([end_x - x, end_y - y])
        length = np.linalg.norm(direction)
        if not np.isfinite(path).all() or length <= 0.035:
            raise ValueError(f'Invalid deck path {path}')
        along = direction / length
        across = np.array([-along[1], along[0]])
        intervals = {-0.61: [], 0.61: []}
        # Flush drainage sheets can carry a track across a plate opening.
        # Side grilles and raised treads must still fail the height test.
        for points, _, _, indices in chain(scene.groups.get('rs_walk', ()),
                                           scene.groups.get('rs_liftplate', ()),
                                           scene.groups.get('rs_grate', ()),
                                           scene.groups.get('rs_passdeck', ()),
                                           scene.groups.get('rs_pitted', ())):
            # Ignore undersides, bevels and vertical returns.
            xy = points[:, :2] - [x, y]
            station = xy @ along
            flat = np.abs(points[:, 2] - height - station*(end_height-height)/length) < 0.002
            faces = indices[flat[indices].all(axis=1)]
            if not len(faces):
                continue
            u, v = station[faces], (xy @ across)[faces]
            for offset, spans in intervals.items():
                # A triangle crossing the track has two edge intersections.
                a, b = v - offset, np.roll(v, -1, axis=1) - offset
                cut = (a > 0) != (b > 0)
                t = a[cut] / (a[cut] - b[cut])
                hits = u[cut] * (1 - t) + np.roll(u, -1, axis=1)[cut] * t
                spans.extend(np.sort(hits.reshape(-1, 2), axis=1).tolist())
        for offset, spans in intervals.items():
            covered = 0.0
            for start, stop in sorted(spans) + [[length, length]]:
                if covered >= length:
                    break
                if start > covered + 0.035:
                    gap = np.array([x, y]) + offset * across + covered * along
                    raise ValueError(f'Walk plate missing at {gap.round(3).tolist()} on {path}')
                covered = max(covered, stop)


def intersects(triangles, low, high):
    """Triangle/box separating-axis test, including triangles spanning the box."""
    center = (high + low) / 2
    half = (high - low) / 2
    # The three box normals reject most faces cheaply.
    candidates = np.flatnonzero(
        ((triangles.max(axis=1) >= low) & (triangles.min(axis=1) <= high)).all(axis=1)
    )
    if not candidates.size:
        return candidates
    a, b, c = (triangles[candidates] - center).transpose(1, 0, 2)

    def separated(axis):
        radius = np.abs(axis) @ half
        da, db, dc = [(point * axis).sum(axis=1) for point in (a, b, c)]
        return (np.minimum(np.minimum(da, db), dc) > radius) | (
            np.maximum(np.maximum(da, db), dc) < -radius
        )

    # Test the triangle normal and every triangle-edge / box-edge cross.
    outside = separated(np.cross(b - a, c - a))
    for edge in (b - a, c - b, a - c):
        for axis in np.eye(3):
            outside |= separated(np.cross(edge, axis))
    return candidates[~outside]


class Obstruction(ValueError):
    def __init__(self, name, material, face):
        self.name = name
        self.material = material
        self.face = face
        super().__init__(f'{name} obstructed by {material} at triangle {face.round(3).tolist()}')


def check(scene, areas):
    if not areas:
        return
    boxes = []
    for name, bounds in areas.items():
        data = np.asarray(bounds, dtype=float)
        if data.shape != (2, 3) or not np.isfinite(data).all() or not (data[0] < data[1]).all():
            raise ValueError(f'Invalid clearance box {name}')
        boxes.append((name, *data))
    for material, parts in scene.groups.items():
        for positions, _, _, indices in parts:
            triangles = positions[indices]
            lo, hi = positions.min(axis=0), positions.max(axis=0)
            for name, low, high in boxes:
                if (hi < low).any() or (lo > high).any():
                    continue
                hits = intersects(triangles, low, high)
                if hits.size:
                    raise Obstruction(name, material, triangles[hits[0]])
