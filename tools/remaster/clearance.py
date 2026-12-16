"""Check protected circulation and animation volumes before a room bake."""

import numpy as np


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
