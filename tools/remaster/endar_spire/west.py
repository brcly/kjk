"""The west corridor of the Endar Spire (`m01aa_09` in `end_m01aa`), which bends from the junction to the second damaged door.

The brief is docs/remaster/endar-spire-west.md. The room is the curved corridor of bend.py turned by 180 degrees, with a
longer straight part and with windows in its outer wall. Everything is built in the room of bend.py first, and `about` then
brings it here. X of that frame counts from the damaged door to the junction. Lengths are metres.
"""
import numpy as np

import bend
import straight
from corridor import UPPER, wall
from quarters import DARK, HULL, SHADE, span
from relief import Rim, rounded

ROOM = 'm01aa_09'
LEVEL = .475                        # The brightness of the whole room.
CENTRE = np.array([5.485, -3.265])  # The bend turns round this place in the room.
DOOR = np.array([CENTRE[0] - bend.BACK, 10.85, 0])
START = bend.A + CENTRE[1] - DOOR[1]
A, B, END = bend.A, bend.B, bend.END
WAY = bend.Way(START, [(START, A - 11.985, 2), (A - 11.565, A - 7.265, 4), (A - 6.845, A - 2.555, 4), (A - 2.125, A, 2), (B, B + 2.17, 2), (B + 2.60, END, 2)],
               [(A - 11.985, A - 11.565), (A - 7.265, A - 6.845), (A - 2.555, A - 2.125), (B + 2.17, B + 2.60)],
               [(A - 13.015, A - 10.465), (A - 8.335, A - 5.785), (A - 3.615, A - 1.065), (B + 1.11, B + 3.66)])
SWAP = bend.SWAP
GLASS = (.482, 1.358)               # The lower and the upper end of a window, as heights on the wall.
# The profile of a window frame, from its outer edge into the opening, as metres away from the opening and heights. The glass of the original lies .23 metres deep.
FRAME = [(.050, -.03, HULL), (.050, .018, HULL), (.047, .021, HULL), (.010, .021, HULL), (.002, .016, HULL), (0, .008, SHADE), (-.003, -.055, DARK), (-.006, -.060, DARK), (-.008, -.068, SHADE), (-.012, -.190, DARK),
         (-.026, -.196, DARK), (-.030, -.204, DARK), (-.030, -.250, DARK), (-.012, -.256, SHADE), (-.012, -.40, SHADE)]


def about(part):
    """Turns a part of the room of bend.py by 180 degrees round the middle of the bend, to its place in this room. The same turn brings a part back."""
    key = 'positions' if 'positions' in part else 'points'
    p = np.array(part[key], float)
    p[:, :2] = bend.CENTRE + CENTRE - p[:, :2]
    return part | {key: p} | ({} if part.get('normals') is None else {'normals': np.asarray(part['normals'], float) * [-1, -1, 1]})


def window(x0, x1):
    """The frame of the window between two places, and the opening that it needs in the sheet behind the wall. The outer wall of the long straight part has windows only."""
    if x0 > A - .1:
        return None
    curve, half = wall(UPPER, -1), (x1 - x0) / 2 - .072
    s0, s1 = span(curve, *GLASS)
    return [Rim(curve, -(x0 + x1) / 2, rounded(s0, s1, -half, half, .035, 5, .06), FRAME)], (s0 - .02, s1 + .02, x0 + .052, x1 - .052)


def groups():
    """All curved shapes, each group with the way that brings its meshes to their place."""
    return [(shapes, lambda mesh, way=way: about(way(mesh))) for shapes, way in bend.groups(WAY, window)]


def flat(original):
    """All flat parts, in the room. `original` holds the meshes of the original room."""
    parts = bend.flat([about(mesh) if len(mesh['points']) else mesh for mesh in original], WAY, list, lambda side, x: side < 0 and x < A - .1)
    return [about(part) for part in parts] + [part | dict(positions=part['positions'] + DOOR) for part in straight.door_end()]


def lights(offset):
    """One light for every lamp."""
    turned = lambda v: np.array([-v[0], -v[1], v[2]], float)
    out = []
    for lamp in bend.lights(np.zeros(3), WAY, lambda x, side: 1, .45):
        at = np.array(lamp['at'], float)
        at[:2] = bend.CENTRE + CENTRE - at[:2]
        out.append(lamp | dict(at=at + offset, aim=turned(lamp['aim']), way=turned(lamp['way'])))
    return out


# Where the original's own lamps go dark. They stay on in the junction.
DARKENED = [(kinds, (*(bend.CENTRE + CENTRE - at[:2]), at[2]), radius) for kinds, at, radius in bend.DARKENED] + [(bend.DARKENED[0][0], (DOOR[0], 8.2, .3), 5.9)]
