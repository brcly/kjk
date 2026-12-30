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
    carried/cargo.npz       The windows of the cargo hall.
    carried/power.npz       The console, the windows and the black slats of the power hall.
    carried/gallery.npz     The shapes in the gallery of the escape pods.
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


def lamp_rings(parts):
    """The rings of ten or more lamps round the doors, each with the number of the axis that runs through the door, and its middle."""
    lamps = []
    for part in parts:
        if part['texture'] == 'h2_lens':
            group = pieces(part['positions'], part['indices'])
            for n in np.unique(group):
                points = part['positions'][np.unique(part['indices'][group == n])]
                lamps.append((points.min(0) + points.max(0)) / 2)
    lamps, out = np.array(lamps).reshape(-1, 3), []
    while len(lamps):
        near = [(abs(lamps[:, axis] - lamps[0, axis]) < .12) & (abs(lamps[:, 1 - axis] - lamps[0, 1 - axis]) < 5.2) for axis in (0, 1)]
        axis = int(near[1].sum() > near[0].sum())
        if near[axis].sum() >= 8:
            out.append((axis, (lamps[near[axis]].min(0) + lamps[near[axis]].max(0)) / 2))
        lamps = lamps[~near[axis]]
    return out


def split(points, extra, faces, spans, middle):
    """Cuts every edge for which `spans` is true in two. `middle` gives the new point of two old ones."""
    points, extra, done, todo, known = list(points), list(extra), [], [tuple(f) for f in faces], {}
    while todo:
        face = todo.pop()
        long = [(spans(points[face[n]], points[face[(n + 1) % 3]]), n) for n in range(3)]
        most, n = max(long)
        if most <= 1:
            done.append(face)
            continue
        a, b, c = face[n], face[(n + 1) % 3], face[(n + 2) % 3]
        key = (min(a, b), max(a, b))
        if key not in known:
            known[key] = len(points)
            points.append(middle(points[a], points[b]))
            extra.append((extra[a] + extra[b]) / 2)
        todo += [(a, known[key], c), (known[key], b, c)]
    return np.array(points), np.array(extra), np.array(done)


def smooth_rings(parts, step=2.0):
    """Puts the frames round the door lamps back on their curve. They had long straight pieces, which cut across the lamps. `step` is in degrees."""
    for axis, middle in lamp_rings(parts):
        flat = lambda p: np.stack([p[:, 1 - axis] - middle[1 - axis], p[:, axis] - middle[axis], p[:, 2] - middle[2]], 1)
        guide = np.concatenate([flat(part['positions']) for part in parts if part['texture'] == 'h2_lens'])
        guide = guide[(abs(guide) < (3, .1, 1.5)).all(1)]
        turn, far = np.arctan2(guide[:, 2], abs(guide[:, 0])), np.hypot(guide[:, 0], guide[:, 2])
        even = np.polynomial.Polynomial.fit(turn, far, 6)
        for part in parts:
            if part['texture'] not in ('h2_alloy', 'h2_rim', 'h2_iron', 'rs_worn', 'rs_seal', 'h2_seal'):
                continue
            points, faces, group = part['positions'], part['indices'], pieces(part['positions'], part['indices'])
            local, chosen = flat(points), np.zeros(len(faces), bool)
            side = np.sign(local[:, 0])                                   # The way round the ring, and the distance from its curve.
            angle = np.arctan2(local[:, 2], abs(local[:, 0]))
            away = np.hypot(local[:, 0], local[:, 2]) - even(angle)
            for n in np.unique(group):
                used = np.unique(faces[group == n])
                p = local[used]
                frame = part['texture'] != 'h2_iron' and abs(p[:, 0]).max() < 2.55 and np.ptp(p[:, 2]) > 1.5
                plate = abs(p[:, 1]).max() < .15 and abs(away[used]).max() < .07          # The plates with slots between the lamps.
                chosen |= (group == n) & bool(abs(p[:, 1]).max() < .3 and abs(p[:, 0]).min() > 1.4 and (frame or plate))
            if not chosen.any():
                continue
            place = np.stack([angle, away, local[:, 1], side], 1)
            extra = np.concatenate([part['uv'], part['normals']], 1)
            place, extra, new = split(place, extra, faces[chosen], lambda a, b: abs(a[0] - b[0]) / np.radians(step), lambda a, b: (a + b) / 2)
            far = even(place[:, 0]) + place[:, 1]
            whole = np.empty((len(place), 3))
            whole[:, 1 - axis] = place[:, 3] * np.cos(place[:, 0]) * far + middle[1 - axis]
            whole[:, axis], whole[:, 2] = place[:, 2] + middle[axis], np.sin(place[:, 0]) * far + middle[2]
            whole[:len(points)] = points
            normals = extra[:, 2:] / np.linalg.norm(extra[:, 2:], axis=1, keepdims=True)
            part.update(positions=whole, uv=extra[:, :2], normals=normals, indices=np.concatenate([faces[~chosen], new]))
    return parts


def prism(line, near, far):
    """A flat shape from X and Z, against the clock, that reaches from `near` to `far` along Y. Every side has its own flat light."""
    line, points, normals, faces = np.array(line, float), [], [], []
    def side(corners, normal):
        first = len(points)
        points.extend(corners)
        normals.extend([normal] * len(corners))
        for n in range(1, len(corners) - 1):
            a, b, c = (np.array(corners[k], float) for k in (0, n, n + 1))
            faces.append((first, first + n, first + n + 1) if np.cross(b - a, c - a) @ normal > 0 else (first, first + n + 1, first + n))
    side([(x, near, z) for x, z in line], (0, -1, 0))
    side([(x, far, z) for x, z in line], (0, 1, 0))
    for (x, z), (u, w) in zip(line, np.roll(line, -1, 0)):
        out = np.array([w - z, 0, x - u]) / np.hypot(w - z, x - u)
        side([(x, near, z), (u, near, w), (u, far, w), (x, far, z)], out)
    return np.array(points, float), np.array(normals, float), np.array(faces)


def corners(parts):
    """The upper corners of the door frames. Loose blocks stood there and hid the ends of the slots. Now the frame goes round the corner, and its pale edge runs along the top."""
    for axis, middle in lamp_rings(parts):
        def flat(p):
            return np.stack([p[:, 1 - axis], p[:, axis], p[:, 2]], 1) - (middle[1 - axis], middle[axis], middle[2])

        band, edge, reach = None, None, None
        for part in parts:
            faces, group, stays = part['indices'], pieces(part['positions'], part['indices']), np.ones(len(part['indices']), bool)
            local = flat(part['positions'])
            for n in np.unique(group):
                p = local[np.unique(faces[group == n])]
                low, high = p.min(0), p.max(0)
                if max(abs(low[1]), abs(high[1])) > .3:
                    continue
                x = sorted((abs(low[0]), abs(high[0])))
                shape = np.array([x[0], x[1], low[2], high[2]])
                if low[0] * high[0] > 0 and any(abs(shape - block).max() < .012 for block in ((1.405, 1.559, 1.249, 1.384), (1.508, 1.751, 1.138, 1.355), (1.524, 1.782, 1.249, 1.341))):
                    stays[group == n] = False
                elif part['texture'] == 'h2_alloy' and high[2] < 1.37 and low[2] > 1.31 and x[0] > 1.35 and low[0] < 0:
                    band, reach = part, x[0]                                                      # The strip of slots along the top.
                elif part['texture'] in ('h2_pearl', 'rs_worn') and high[0] < 0 and abs(shape - (1.520, 2.466, -1.347, 1.329)).max() < .012:
                    edge = part, low[1], high[1]
            part['indices'] = faces[stays]
        if band is None:
            continue
        new = [(band, [(-1.566, 1.262), (-reach + .006, 1.3185), (-reach + .006, 1.352), (-1.60, 1.300)], -.126, .126), (band, [(1.566, 1.262), (1.60, 1.300), (reach - .006, 1.352), (reach - .006, 1.3185)], -.126, .126)]
        if edge:
            new.append((edge[0], [(-1.576, 1.3165), (1.576, 1.3165), (1.500, 1.370), (-1.500, 1.370)], edge[1] - .001, edge[2] + .001))
        for part, line, near, far in new:
            points, normals, faces = prism(line, near, far)
            uv = np.stack([points[:, 0] + points[:, 1], points[:, 2] + points[:, 1]], 1) / 2
            if axis == 0:
                points, normals, faces = points[:, [1, 0, 2]], normals[:, [1, 0, 2]], faces[:, ::-1]
            first = len(part['positions'])
            part.update(positions=np.concatenate([part['positions'], points + middle]), normals=np.concatenate([part['normals'], normals]),
                        uv=np.concatenate([part['uv'], uv]), indices=np.concatenate([part['indices'], faces + first]))
    return parts


BOX = (1.45, -18.75, -1.29), (2.60, -17.55, -.95)          # The place of that box.


def corridor(name='corridor'):
    data, parts = shapes(name)
    for part, lit in zip(parts, data['lit']):
        part['lightmap'] = bool(lit)
    if name in ('station', 'laststand'):
        parts = smooth_rings(parts)
    if name == 'crossing':
        parts = without_box(parts)
    return corners(parts)


def without_box(parts):
    """The first version had a dark box on the deck of the crossing, which the original does not have."""
    out = []
    for part in parts:
        points, faces = part['positions'], part['indices']
        apart, stays = pieces(points, faces), np.ones(len(faces), bool)
        for n in np.unique(apart):
            p = points[np.unique(faces[apart == n])]
            if (p.min(0) > BOX[0]).all() and (p.max(0) < BOX[1]).all():
                stays[apart == n] = False
        out.append(part | dict(indices=faces[stays]))
    return [part for part in out if len(part['indices'])]


def paints(folder):
    for source in sorted((HERE / 'paints').glob('*.webp')):
        paint.tga(folder / f'{source.stem}.tga', np.asarray(Image.open(source)) / 255)
    for source in (HERE / 'paints').glob('*.txi'):
        shutil.copyfile(source, folder / source.name)
