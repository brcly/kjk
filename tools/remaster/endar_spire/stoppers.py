"""Small dark plates behind the thin gaps between parts, so that no stars show through them.

A search sent test rays from many points in each room. `stoppers.json` has a plate for each place where a ray left the ship.
A plate is its middle in the room, the way it faces and half the length of its side in metres. After a large change of
a room its list must be made again, because a plate must never stand where the player can see it whole.
"""
import json
from pathlib import Path

import numpy as np

PLATES = json.loads((Path(__file__).resolve().parent / 'stoppers.json').read_text())


def plates(room):
    out = []
    for middle, facing, half in PLATES.get(room, []):
        n = np.array(facing) / np.linalg.norm(facing)
        across = np.cross(n, [0, 0, 1.0] if abs(n[2]) < .9 else [1.0, 0, 0])
        across /= np.linalg.norm(across)
        up = np.cross(n, across)
        corners = np.array([np.array(middle) + half * (a * across + b * up) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        out.append(dict(texture='rs_iron', lightmap=True, new=True, positions=corners, normals=np.tile(n, (4, 1)), uv=half * np.array([[-1, -1], [1, -1], [1, 1], [-1, 1.0]]), indices=np.array([[0, 1, 2], [0, 2, 3]])))
    return out
