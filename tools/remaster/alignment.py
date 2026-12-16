"""Bend Blender kits along circular runs and raked decks at authoring time."""

import numpy as np


def subdivide(triangles, max_length):
    """Bisect long longitudinal edges, including the narrow bevels.

    The test depends only on the two endpoints. Both faces of a shared edge
    get the same samples, even when the normals or UVs split there.
    """
    done = []
    while len(triangles):
        lengths = np.abs(np.roll(triangles[:, :, 0], -1, axis=1) - triangles[:, :, 0])
        keep = lengths.max(axis=1) <= max_length
        done.append(triangles[keep])
        if keep.all():
            break
        longest = lengths[~keep].argmax(axis=1)
        split = triangles[~keep]
        a, b, c = [split[np.arange(len(split)), (longest + i) % 3] for i in range(3)]
        midpoint = (a + b) * 0.5
        triangles = np.concatenate(
            (np.stack((a, midpoint, c), axis=1), np.stack((midpoint, b, c), axis=1))
        )
    return np.concatenate(done)


def align(positions, normals, scale, radius, grade):
    """Transform points in place and apply the local inverse transpose to normals.

    +X follows the run. Positive radius puts the centre of the curve on
    the +Y side. Grade is metres of rise per metre along the centreline.
    Vertical frames stay plumb even on a slope.
    """
    positions[:, 0] *= scale
    normals[:, 0] /= scale
    if grade:
        positions[:, 2] += grade * positions[:, 0]
        normals[:, 0] -= grade * normals[:, 2]
    if radius:
        angle = positions[:, 0] / radius
        c, s = np.cos(angle), np.sin(angle)
        factor = 1 - positions[:, 1] / radius
        if (factor <= 0).any():
            raise ValueError('Bend crosses its centre')
        positions[:, 0] = (radius - positions[:, 1]) * s
        positions[:, 1] = radius * (1 - c) + positions[:, 1] * c
        nx = normals[:, 0] / factor
        normals[:, 0] = nx * c - normals[:, 1] * s
        normals[:, 1] = nx * s + normals[:, 1] * c
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
