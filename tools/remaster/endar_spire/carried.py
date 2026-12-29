"""The parts of the first version of these rooms that the new ones keep.

The first version is on the branch `kotor-remaster`. Its floor, ceiling covers, bed frames, desks and small
fittings passed the review, so they came along as finished shapes and pictures. All of them were made for the
remaster. None of them comes from the game's files.

    carried/room.npz        The shapes in the crew quarters.
    carried/corridor.npz    The shapes in the corridor.
    carried/crossing.npz    The shapes in the crossing.
    carried/station.npz     The shapes in the transfer station.
    carried/bridge.npz      The shapes on the bridge.
    carried/laststand.npz   The shapes in the room of the last stand.
    carried/models.npz      The shapes of the door, the footlocker and the chair.
    carried/corridor-models.npz  The shapes of the pipes beside the droid.
    carried/bed-*.npz       The bedding, which `bedding_sim.py` drapes.
    carried/paints/*.webp   The pictures, with their first row at V = 0.
"""
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

import paint

HERE = Path(__file__).parent / 'carried'


def shapes(name):
    """The parts in one file, in their old order."""
    data = np.load(HERE / f'{name}.npz')
    out = []
    for n, label in enumerate(data['labels']):
        normals = data[f'{n}n'] / 32767
        out.append(dict(texture=str(label), positions=data[f'{n}p'].astype(float), uv=data[f'{n}u'].astype(float),
                        normals=normals / np.linalg.norm(normals, axis=1, keepdims=True), indices=data[f'{n}f'].astype(int)))
    return data, out


def room():
    """The parts, and how many of them come before the new ones on the light texture."""
    data, parts = shapes('room')
    for part, lit in zip(parts, data['lit']):
        part['lightmap'] = bool(lit)
    return parts[:int(data['early'])], parts[int(data['early']):]


def models():
    """For each model, its parts by the node that moves them."""
    out = {}
    for name in ('models', 'corridor-models'):
        data, parts = shapes(name)
        for part, place in zip(parts, data['places']):
            model, node = str(place).split('/')
            out.setdefault(model, {}).setdefault(node, []).append(part)
    return out


def pieces(points, faces):
    """A number for every triangle, the same for all triangles that hang together."""
    _, same = np.unique(points.round(3), axis=0, return_inverse=True)
    corner = same.reshape(-1)[faces]
    group = np.arange(corner.max() + 1)
    while True:
        least, new = group[corner].min(1), group.copy()
        for n in range(3):
            np.minimum.at(new, corner[:, n], least)
        new = new[new]
        if (new == group).all():
            return np.unique(group[corner[:, 0]], return_inverse=True)[1]
        group = new


def corridor(name='corridor'):
    data, parts = shapes(name)
    for part, lit in zip(parts, data['lit']):
        part['lightmap'] = bool(lit)
    return parts


def paints(folder):
    for source in sorted((HERE / 'paints').glob('*.webp')):
        paint.tga(folder / f'{source.stem}.tga', np.asarray(Image.open(source)) / 255)
    for source in (HERE / 'paints').glob('*.txi'):
        shutil.copyfile(source, folder / source.name)
