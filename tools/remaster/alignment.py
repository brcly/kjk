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


def ease_shoulder(points, normals, centre, radius, extension):
    """Widen one side of a quarter turn, including the pre-curved deck.

    Use the same room-space field for every piece. Positive extends the
    outside, negative opens the inside. The shift and its slope vanish
    at both axis-aligned tangents, the lane centre and the waist rail.
    """
    if not 0 < abs(extension) <= .5 or radius < 5.2:
        raise ValueError('Check bend dimensions')
    sign = np.sign(extension)
    delta = points[:, :2] - centre
    r = np.linalg.norm(delta, axis=1)
    lateral = sign * (r - radius)
    z = points[:, 2]
    use = (lateral > .4) & (z < 1.16)
    if not use.any():
        return
    r = r[use]
    if (r <= abs(extension)).any():
        raise ValueError('Shoulder reaches the bend centre')
    u = delta[use] / r[:, None]
    t = np.column_stack((-u[:, 1], u[:, 0]))
    angle = 2 * np.arctan2(u[:, 1], u[:, 0])
    a = np.sin(angle)**2
    b = np.clip((lateral[use] - .4) / 1.7, 0, 1)
    h = np.clip((1.16 - z[use]) / .94, 0, 1)
    width = extension * b*b*(3-2*b)
    height = h*h*(3-2*h)
    shift = width * height * a
    points[use, :2] += u * shift[:, None]

    # Inverse transpose of the radial displacement in the local r,t,z basis.
    dr = extension * sign * 6*b*(1-b)/1.7 * height * a
    dt = width * height * 2*np.sin(2*angle)/r
    dz = -width * 6*h*(1-h)/.94 * a
    n = normals[use]
    nr = (n[:, :2]*u).sum(axis=1) / (1+dr)
    nt = ((n[:, :2]*t).sum(axis=1) - nr*dt) / (1+shift/r)
    n[:, :2] = u*nr[:, None] + t*nt[:, None]
    n[:, 2] -= nr*dz
    normals[use] = n / np.linalg.norm(n, axis=1, keepdims=True)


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
