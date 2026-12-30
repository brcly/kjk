"""The corridor of the Endar Spire south of the room of Trask's last stand (`m01aa_08b` in `end_m01aa`).

The brief is docs/remaster/endar-spire-south.md. The original has the same walls as in the corridor `m01aa_08c`, so east.py
makes them here too. Perforated plates close the openings of the ceiling, and two red plates have fallen on the deck.
Lengths are metres.
"""
import numpy as np

import corridor
import deskwall
import east
import paint
import station
import straight
import trims
from fittings import soft
from corridor import PLAIN, down

ROOM = 'm01aa_08b'
LEVEL = .515                       # The brightness of the whole room.
SHIFT = np.array([.050, -.220, 0])  # From a place in `m01aa_08c` to the same place here.
SWAP = east.SWAP | {'h2_passdeck': 'rs_southdeck', PLAIN: 'rs_southwall'}
BEAM, PLATE, FALLENRED = 'rs_southbeam', 'rs_southplate', 'rs_fallenred'
PITCH, HOLE = (.193, .2168), .061   # The distance between the holes of a ceiling plate, along and across the corridor, and their radius.
# The fallen plates, as three rows of three points each. A corner and the middle of each plate stand up, as in the original.
FALLEN = [[[(-.48, 1.16, 0), (.62, .81, 0), (1.71, .47, 0)], [(-.17, 2.17, 0), (.92, 1.83, .13), (2.01, 1.48, 0)], [(.13, 3.18, 0), (1.22, 2.84, 0), (2.31, 2.50, .25)]],
          [[(-2.45, -2.62, 0), (-1.57, -2.44, 0), (-.22, -2.13, 0)], [(-2.21, -3.65, 0), (-1.33, -3.47, .16), (.03, -3.15, 0)], [(-1.97, -4.68, .17), (-1.08, -4.50, 0), (.28, -4.18, 0)]]]
THICK = .018


def moved(part):
    key = 'positions' if 'positions' in part else 'points'
    return part | {key: np.asarray(part[key], float) + SHIFT}


def fallen(points, steps=16):
    """A bent red plate on the deck."""
    points = np.array(points, float)
    t = np.linspace(0, 1, steps + 1)
    weight = np.stack([(1 - t) * (1 - 2 * t), 4 * t * (1 - t), t * (2 * t - 1)], 1)       # A smooth curve through three points.
    top = np.einsum('ai,bj,ijk->abk', weight, weight, points)
    straight_ = np.stack([np.maximum(1 - 2 * t, 0), 1 - abs(2 * t - 1), np.maximum(2 * t - 1, 0)], 1)
    top[..., 2] = np.maximum(top[..., 2], np.einsum('ai,bj,ij->ab', straight_, straight_, points[..., 2]) * .5) + THICK + .003
    along, across = np.gradient(top, axis=0), np.gradient(top, axis=1)
    normal = np.cross(along, across)
    normal *= np.sign(normal[..., 2:]) / np.linalg.norm(normal, axis=-1, keepdims=True)
    n = steps + 1
    k = np.arange(n * n).reshape(n, n)
    quads = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4)
    faces = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    size = np.linalg.norm(points[2, 0] - points[0, 0]), np.linalg.norm(points[0, 2] - points[0, 0])
    uv = np.stack(np.meshgrid(t * size[0], t * size[1], indexing='ij'), -1).reshape(-1, 2)

    def sheet(p, nor, u, f):
        face = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        f = np.where(((face * nor[f[:, 0]]).sum(1) < 0)[:, None], f[:, ::-1], f)
        return dict(texture=FALLENRED, lightmap=True, positions=p, normals=nor, uv=u, indices=f)

    flat, up = top.reshape(-1, 3), normal.reshape(-1, 3)
    out = [sheet(flat, up, uv, faces), sheet(flat - up * THICK, -up, uv, faces)]
    middle = flat.mean(0)
    for edge in (k[0], k[-1], k[:, 0], k[:, -1]):
        line = flat[edge]
        side = np.cross(np.gradient(line, axis=0), up[edge])
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        side *= np.sign(((line - middle) * side).sum(1, keepdims=True))
        i = np.arange(n - 1)[:, None]
        strip = np.concatenate([i + [0, 1, n + 1], i + [0, n + 1, n]])
        out.append(sheet(np.r_[line, line - up[edge] * THICK], np.r_[side, side], np.r_[uv[edge], uv[edge] + THICK], strip))
    return out


def holed(x0, x1, y0, y1, low, deep=.035, corners=24):
    """A plate of the ceiling with round holes. Its clean face looks down."""
    count = [round((b - a) / pitch) for a, b, pitch in ((x0, x1, PITCH[0]), (y0, y1, PITCH[1]))]
    step = np.array([(x1 - x0) / count[0], (y1 - y0) / count[1]])
    turn = np.arange(corners) * 2 * np.pi / corners              # A multiple of eight corners, so that some of them lie on the corners of the square.
    ring = np.c_[np.cos(turn), np.sin(turn)]
    square = ring / abs(ring).max(1, keepdims=True) * step / 2
    k = np.arange(corners)
    n = (k + 1) % corners
    middle = np.stack(np.meshgrid(x0 + (np.arange(count[0]) + .5) * step[0], y0 + (np.arange(count[1]) + .5) * step[1], indexing='ij'), -1).reshape(-1, 2)
    base = (np.arange(len(middle)) * 2 * corners)[:, None, None]
    faces = np.concatenate([np.c_[k, k + corners, n + corners], np.c_[k, n + corners, n]])
    flat = np.concatenate([np.stack([m + square, m + ring * HOLE]) for m in middle]).reshape(-1, 2)
    wall = np.repeat(middle, 2 * corners, 0) + np.tile(np.r_[ring, ring], (len(middle), 1)) * HOLE
    high = np.tile(np.r_[np.full(corners, low), np.full(corners, low + deep)], len(middle))

    def part(texture, points, normals, uv, indices):
        a, b, c = (points[indices[:, i]] for i in range(3))
        wrong = (np.cross(b - a, c - a) * normals[indices[:, 0]]).sum(1) < 0
        indices = np.where(wrong[:, None], indices[:, ::-1], indices)
        return dict(texture=texture, lightmap=True, positions=points, normals=normals, uv=uv, indices=indices)

    faces = (base + faces).reshape(-1, 3)
    return [part(PLATE, np.c_[flat, np.full(len(flat), low)], np.tile([0.0, 0, -1], (len(flat), 1)), flat, faces),
            part('rs_iron', np.c_[wall, high], np.c_[np.tile(np.r_[-ring, -ring], (len(middle), 1)), np.zeros(len(wall))], np.c_[wall[:, 0], high], faces)], step, count


def plates():
    """The perforated plates in the ceiling, with a pale rim and small raised tabs between the holes."""
    out = []
    for a, b in east.WELLS:
        for y0, y1 in ((-1.14, -1.06), (1.06, 1.14)):
            out.append(down(PLATE, a, b, y0, y1, 1.67, 1.78, .008))
        for x0, x1 in ((a, a + .08), (b - .08, b)):
            out.append(down(PLATE, x0, x1, -1.06, 1.06, 1.67, 1.78, .008))
        sheet, step, count = holed(a + .08, b - .08, -1.06, 1.06, 1.682)
        out += sheet + [down('rs_iron', a, b, -1.10, 1.10, 1.715, 1.78)]
        for row in range(0, count[0] - 1, 2):
            for gap in range(1, count[1]):
                x, y = a + .08 + (row + 1) * step[0], -1.06 + gap * step[1]
                out.append(down(PLATE, x - .150, x + .150, y - .032, y + .032, 1.678, 1.684, .002))
    return out


def door_end():
    """The wall round a door, without the lower red fields and the dark mats that the other corridors have."""
    return [part for part in straight.door_end(both=False)
            if part['texture'] != 'h2_footing' and not (part['texture'] == 'h2_frame' and part['positions'][:, 2].max() < .4)]


def groups():
    return [(walls, lambda mesh, way=way: moved(way(mesh))) for walls, way in east.groups(())]


def flat(original):
    """All flat parts, in the room. `original` holds the meshes of the original room."""
    there = [mesh | dict(points=np.asarray(mesh['points'], float) - SHIFT) for mesh in original]
    parts = east.flat(there, (), door_end()) + [east.placed(part) for part in plates()]
    for part in parts:                              # The long beams beside the ceiling are grey here.
        low, high = part['positions'].min(0), part['positions'].max(0)
        if part['texture'] == PLAIN and low[2] > 2.88 and abs(np.array([low[0], high[0]]) - east.PLACE[0]).min() > 2.55:
            part['texture'] = BEAM
    sill = trims.block('rs_iron', (-3.2, 4.40, -.19), (3.5, 5.80, -.135), (2, 1), .003)       # Under both halves of the north doorway.
    # The original paints the southern half of the deck darker.
    line = [(x, 0) for x in np.linspace(-1.94, 2.24, 30)]
    dark = soft(line, np.linspace(-4.30, 1.2, 40), lambda d, y, z: np.stack([d, y, z], -1), lambda y, d, z: 1 - (1 - np.interp(y, (-4.3, -3.2, -1.2, 1.2), (.86, .72, .74, 1))) * np.interp(abs(d - .15), (1.3, 2.05), (1, .4)), above=.0012)
    return [moved(part) for part in parts] + [sill, dark] + [part for points in FALLEN for part in fallen(points)]


def lights(offset):
    # The bake never makes lamps weaker than half of what is given here, so they start at half.
    # The lamps in the middle of the corridor light the doors and stay a little stronger.
    middle = offset[0] + SHIFT[0] + east.PLACE[0]
    return [lamp | dict(colour=lamp['colour'] * (.62 if abs(lamp['at'][0] - middle) < .01 else .5)) for lamp in east.lights(offset + SHIFT, (), amber=False)]


def paints(folder):
    """The grey beams and ceiling plates, the red of the fallen plates and a deck with stronger signs."""
    corridor.tinted(folder, PLAIN, BEAM, (.60, .62, .63))
    corridor.tinted(folder, PLAIN, PLATE, (.80, .83, .84))
    corridor.tinted(folder, PLAIN, 'rs_southwall', (.90, .89, .90))
    station.tinted(folder, deskwall.ARCH_RED, FALLENRED, (138, 90, 95))
    corridor.tinted(folder, 'rs_eastdeck', 'rs_southdeck', (1.13, 1.13, 1.12))
    picture = paint.read(folder / 'rs_southdeck.tga').copy()
    mean = picture[..., :3].mean((0, 1))
    picture[..., :3] = np.clip(mean + (picture[..., :3] - mean) * 1.4, 0, 1)
    paint.tga(folder / 'rs_southdeck.tga', picture)


# Where the original's own lamps go dark.
DARKENED = [(kind, tuple(np.array(at) + SHIFT), radius) for kind, at, radius in east.DARKENED]
