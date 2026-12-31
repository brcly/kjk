"""Draws a room of the original cut open by an upright plane, with the texture of every surface.

    python3 section.py <room.glb> <picture.png> <x> <y> <direction in degrees> <from> <to> [<low> <high>]

The plane goes through the point `x y` of the room and runs in the given direction. `from` and `to` say how much of it is drawn, in metres from the point.
The program also prints each cut as distance and height, sorted by mesh.
"""
import colorsys
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw

import room_file


def cut(points, faces, at, way):
    """The lines where a mesh crosses the plane, as pairs of (distance, height)."""
    along, side = np.array([np.cos(way), np.sin(way)]), np.array([-np.sin(way), np.cos(way)])
    flat = np.asarray(points, float)[:, :2] - at
    s, off = flat @ along, flat @ side + 1e-7
    z = np.asarray(points, float)[:, 2]
    lines = []
    for f in np.asarray(faces):
        o, ends = off[f], []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if (o[i] > 0) != (o[j] > 0):
                t = o[i] / (o[i] - o[j])
                ends.append((s[f[i]] + t * (s[f[j]] - s[f[i]]), z[f[i]] + t * (z[f[j]] - z[f[i]])))
        if len(ends) == 2:
            lines.append(ends)
    return np.array(lines).reshape(-1, 2, 2)


if __name__ == '__main__':
    room, picture, *rest = sys.argv[1:]
    x, y, way, start, end = map(float, rest[:5])
    low, high = map(float, rest[5:7]) if len(rest) > 5 else (-1, 8)
    scale = min(1800 / (end - start), 1000 / (high - low))
    sheet = Image.new('RGB', (int((end - start) * scale) + 260, int((high - low) * scale) + 20), 'white')
    draw, row = ImageDraw.Draw(sheet), {}
    for mesh in room_file.read(room)[1]:
        lines = cut(mesh['points'], mesh['faces'], (x, y), np.radians(way))
        lines = lines[(lines[..., 0].max(1) > start) & (lines[..., 0].min(1) < end)]
        if not len(lines):
            continue
        name = str(mesh['texture'])
        colour = tuple(int(255 * v) for v in colorsys.hsv_to_rgb(zlib.crc32(name.encode()) % 997 / 997, .9, .75))
        for a, b in lines:
            draw.line([((p[0] - start) * scale, 10 + (high - p[1]) * scale) for p in (a, b)], colour, 3)
        if name not in row:
            row[name] = len(row)
            draw.text((sheet.width - 250, 10 + 14 * row[name]), name, colour)
        print(mesh['node'], name, ' '.join(f'{a[0]:.2f},{a[1]:.2f}>{b[0]:.2f},{b[1]:.2f}' for a, b in lines[np.argsort(lines[:, 0, 0])]))
    sheet.save(picture)
