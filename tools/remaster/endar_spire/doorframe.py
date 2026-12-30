"""The frame behind the west door of the Starboard Section (`m01ab_09b` in `end_m01ab`).

The door leads back to the bridge. The frame can only be seen while the door is open. Lengths are metres.
"""
import numpy as np

import corridor
import station
from lamps import ACROSS

ROOM = 'm01ab_09b'
LEVEL = .48                                # The same as in the corridor in front of the door.
DEEP = [(-.65, 0, 'rs_worn'), (-.30, 0, 'h2_belt'), (-.29, .05, 'h2_belt'), (-.20, .05, 'h2_belt'), (-.19, 0, 'rs_worn'),
        (.17, 0, 'h2_belt'), (.18, .05, 'h2_belt'), (.27, .05, 'h2_belt'), (.28, 0, 'rs_worn'), (.76, 0, None)]      # The place, the depth and the paint of what follows.


def outline(original):
    """The outline of the doorway as a smooth curve, against the clock. Its floor and its top stay flat."""
    points = np.unique(np.round(original['points'][:, 1:], 3), axis=0)
    middle = points.mean(0)
    points = points[np.argsort(np.arctan2(*(points - middle).T[::-1]))]
    out = []
    for n in range(len(points)):
        a, b, c, d = (points[(n + k) % len(points)] for k in (-1, 0, 1, 2))
        if abs(b[0] - c[0]) > 2:                                          # The floor or the top.
            out += [b + (c - b) * t for t in np.linspace(0, 1, 8, endpoint=False)]
            continue
        for t in np.linspace(0, 1, 5, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def parts(original):
    line = outline(original[0])
    after = np.roll(line, -1, 0)
    side = after - np.roll(line, 1, 0)
    outward = np.stack([side[:, 1], -side[:, 0]], 1) / np.linalg.norm(side, axis=1, keepdims=True)
    long = np.r_[0, np.cumsum(np.linalg.norm(after - line, axis=1))]
    out = []
    for (x0, d0, texture), (x1, d1, _) in zip(DEEP, DEEP[1:]):
        points, uv, faces, normals = [], [], [], []
        slope = np.array([x1 - x0, d1 - d0]) / np.hypot(x1 - x0, d1 - d0)
        for n in range(len(line) + 1):
            k = n % len(line)
            for x, d in ((x0, d0), (x1, d1)):
                points.append((x, *(line[k] + outward[k] * d)))
                uv.append((long[n] / 2, x / 2))
                normals.append((slope[1], *(-outward[k] * slope[0])))
        for n in range(len(line)):
            faces += [(2 * n, 2 * n + 2, 2 * n + 1), (2 * n + 1, 2 * n + 2, 2 * n + 3)]
        points, faces, normals = np.array(points), np.array(faces), np.array(normals)
        a, b, c = points[faces[0]]
        if np.cross(b - a, c - a) @ normals[0] < 0:
            faces = faces[:, ::-1]
        out.append(dict(texture=texture, lightmap=True, new=True, positions=points, normals=normals, uv=np.array(uv), indices=faces))
    return out


def lights(offset):
    return [dict(at=np.add((.3, 0, 1.6), offset), colour=station.WHITE * .5, radius=2.6, aim=(-1, 0, 0), cone=0, way=ACROSS, half=.6, air=0)]


DARKENED = [(corridor.SHIP_LAMPS + ('lhr_wall07',), (0, 0, 1.4), 1.5)]
