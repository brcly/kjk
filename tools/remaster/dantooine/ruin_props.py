"""The doors, pillars and obelisks of the ancient ruins.

    ruin_props.py <folder of the exported original models> <mod folder>

Each new model keeps the size, the outline and the moving parts of the original. Classic lighting shows the original.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import building  # noqa: E402
import room_file  # noqa: E402
import ruin  # noqa: E402
import ruin_paint  # noqa: E402

cut_ = ruin.cut_
# One sheet holds both kinds of pillar that form a door. U from 0 to 0.5 is an outer pillar, and U from 0.5 to 1 is the middle one. One unit is 3 m.
DOOR = dict(profile=[(0, 0), (1, 0)], blocks=[
    cut_(1, .115, .385, .085, .125, -.016, e=.006), cut_(1, .085, .415, .137, .327, -.007, e=.006), cut_(1, .115, .385, .337, .377, -.016, e=.006), cut_(1, .090, .410, .390, .618, .011, e=.030),
    cut_(1, .115, .385, .630, .670, -.016, e=.006), cut_(1, .085, .415, .682, .858, -.007, e=.006), cut_(1, .115, .385, .868, .908, -.016, e=.006)]
    + [cut_(1, a, b, t + c, t + d, h, e=.005) for t in (.137, .674) for a, b, c, d, h in ((.11, .20, .022, .055, .010), (.30, .39, .022, .055, .010), (.19, .31, .066, .100, .012), (.215, .285, .076, .091, -.008), (.11, .17, .115, .165, .009), (.33, .39, .115, .165, .009), (.21, .29, .125, .170, .011))]
    + [cut_(1, .615, .885, .060, .100, -.016, e=.006), cut_(1, .590, .910, .115, .360, .011, e=.030), cut_(1, .615, .885, .372, .412, -.016, e=.006), cut_(1, .60, .90, .450, .575, -.010, e=.008), cut_(1, .66, .84, .476, .549, .010, e=.008),
       cut_(1, .705, .795, .494, .531, -.016, e=.006), cut_(1, .615, .885, .632, .672, -.016, e=.006), cut_(1, .590, .910, .686, .905, .011, e=.030), cut_(1, .615, .885, .918, .955, -.016, e=.006)])


def side(p, uv):
    """A rectangle from four corners, with the places on the picture and the scale of the relief."""
    q = np.concatenate([p, uv, np.zeros((4, 2)), np.full((4, 1), 3.)], 1)
    return q[[[0, 1, 2], [0, 2, 3]]]


def column(low, high, middle):
    """One pillar of the door. Front and back are carved, and the other sides are flat."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    v0, v1, u = (z0 + .11) / 3.1, (z1 + .11) / 3.1, .5 if middle else 0.
    v0, v1 = max(v0, .002), min(v1, .998)
    wall = lambda a, b, left, right: side(np.array([[*a, z0], [*b, z0], [*b, z1], [*a, z1]], float), np.array([[left, v0], [right, v0], [right, v1], [left, v1]]))
    carved = np.concatenate([wall((x0, y0), (x1, y0), u + .005, u + .495), wall((x1, y1), (x0, y1), u + .005, u + .495)])
    a, h = ruin.panels(carved, DOOR, True, hall=False)
    plain = [wall((x1, y0), (x1, y1), u + .01, u + .09), wall((x0, y1), (x0, y0), u + .01, u + .09)]
    for z, turn in ((z0, 1), (z1, -1)):
        p = np.array([[x0, y0, z], [x0, y1, z], [x1, y1, z], [x1, y0, z]], float)[::turn]
        plain.append(side(p, np.array([[u + .01, .01], [u + .01, .05], [u + .09, .05], [u + .09, .01]])[::turn]))
    c = np.concatenate([a] + plain)
    h = np.concatenate([h, np.zeros((len(c) - len(a), 3))])
    c = building.push(c, np.zeros(len(c), int), np.where(ruin.still(c, np.zeros(len(c), int)), 0, h))
    return c


def mesh(name, texture, template, c, uv=None, angle=40):
    n = building.smooth_normals(c, angle)
    data = np.concatenate([c[..., :3], n, c[..., 3:5] if uv is None else uv], 2).reshape(-1, 8)
    same, index = np.unique(np.round(data, 5), axis=0, return_inverse=True)
    normal = same[:, 3:6] / np.maximum(np.linalg.norm(same[:, 3:6], axis=1), 1e-9)[:, None]
    return dict(name=name, texture=texture, template=template, points=same[:, :3], normals=normal, uv=same[:, 6:8], faces=index.reshape(-1, 3), extras=dict(kjk_baked=True))


def door(export, mod, model):
    hide, new = [], []
    for m in room_file.read(export / f'{model}.glb')[1]:
        if not m['texture']:
            continue
        hide.append(m['kjk_index'])
        p = np.asarray(m['points'], float)
        low, high = p.min(0), p.max(0)
        if m['node'].startswith('chamfer'):
            middle = low[0] > -.26 and high[0] < .26
            c = column(low + [.004, 0, 0], high - [.004, 0, 0], middle)
            new.append(mesh(m['node'], 'rui_door', m['kjk_index'], c))
        elif m['node'].startswith('box'):                     # The sill.
            new.append(mesh(m['node'], 'rui_ashlar', m['kjk_index'], p[np.asarray(m['faces'])], p[np.asarray(m['faces'])][..., :2] / ruin.TILE))
    room_file.write(mod / 'models' / f'{model}.glb', hide, new)
    return sum(len(m['faces']) for m in new)


def pillar(export, mod, model):
    """The blocks get round, worn edges. The carved waist shows the lattice of the high walls."""
    m = room_file.read(export / f'{model}.glb')[1][0]
    f = np.asarray(m['faces'])
    c = np.concatenate([np.asarray(m['points'], float)[f], np.asarray(m['uv'], float)[f], np.zeros((len(f), 3, 2))], 2)
    c = c[building.flat_normals(c)[1] > 1e-7]
    waist = (c[..., 3].mean(1) > .66) & (c[..., 3].min(1) > .60)
    lattice = c[waist]
    lattice[..., 3], lattice[..., 4] = (lattice[..., 3] - .665) / .325 * .25, lattice[..., 4] * .75
    stone = c[~waist]
    edges, open_ = ruin.hard_edges(stone)
    stone = ruin.finer(stone, edges, .11, .12)
    uv = building.metres(stone, building.flat_normals(stone)[0]) / ruin.TILE
    stone = ruin.chipped(stone, edges, open_, 47, .09, .14)
    new = [mesh('stone', 'rui_ashlar', m['kjk_index'], stone, uv)]
    if len(lattice):
        new.append(mesh('waist', 'rui_glyph', m['kjk_index'], lattice))
    room_file.write(mod / 'models' / f'{model}.glb', [m['kjk_index']], new)
    return sum(len(x['faces']) for x in new)


def turned(profile, around=72):
    """A round part from a profile of (radius, height) that goes upward on the outside."""
    a = np.linspace(0, 2 * np.pi, around + 1)
    g = np.array([[[rad * np.cos(t), rad * np.sin(t), z, 0, 0, 0, 0] for t in a] for rad, z in profile])
    i, j = np.meshgrid(np.arange(len(profile) - 1), np.arange(around), indexing='ij')
    i, j = i.reshape(-1), j.reshape(-1)
    c = np.concatenate([np.stack([g[i, j], g[i, j + 1], g[i + 1, j]], 1), np.stack([g[i, j + 1], g[i + 1, j + 1], g[i + 1, j]], 1)])
    return c[building.flat_normals(c)[1] > 1e-9]


def foot(c, profile):
    """Lays the picture of the foot on it. The distance from the middle of the picture is the way along the profile."""
    way = np.cumsum([0] + [np.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(profile[::-1][:-1], profile[::-1][1:])])[::-1]
    k = np.argmin(np.linalg.norm(np.stack([np.hypot(c[..., 0], c[..., 1]), c[..., 2]], -1)[..., None, :] - np.array(profile), axis=-1), -1)
    r = np.maximum(np.hypot(c[..., 0], c[..., 1]), 1e-9)
    return .5 + c[..., :2] / r[..., None] * way[k][..., None] / ruin_paint.FOOT_SIZE


def stars(c, middle):
    """Lays one of the 14 stars of the original on each part of the ball."""
    ways = [(0, 0, 1), (0, 0, -1)] + [(np.cos(a), np.sin(a), 0) for a in np.radians([60, 150, 240, 330])]
    ways += [(.816 * np.cos(a), .816 * np.sin(a), z) for a in np.radians([15, 105, 195, 285]) for z in (.578, -.578)]
    ways = np.array(ways, float)
    out = c[..., :3] - middle
    near_ = np.argmax(out.mean(1) @ ways.T, 1)
    n = ways[near_]
    side = np.cross(np.where(abs(n[:, 2:]) > .9, [[1., 0, 0]], [[0, 0, 1.]]), n)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(n, side)
    return .5 + np.stack([(out * side[:, None]).sum(-1), (out * up[:, None]).sum(-1)], -1) / ruin_paint.STAR_SIZE


def star_map(export, mod):
    """The Star Map. The three arms and the three legs keep their shape and get soft edges. The foot and the ball become truly round.

    The carvings follow the original's picture. The light picture of the map itself, which appears when the arms open,
    stays the original's. Every Star Map in the game shares this model.
    """
    hide, new = [], []
    for m in room_file.read(export / 'plc_starmap.glb')[1]:
        if m['texture'] not in ('plc_starmap_00', 'plc_starmap_0a') or m['node'].startswith('skydome'):
            continue
        hide.append(m['kjk_index'])
        f, p = np.asarray(m['faces']), np.asarray(m['points'], float)
        name, angle = 'rui_map', 16
        if m['node'] == 'cylinder01':
            c = turned(ruin_paint.FOOT)
            uv, name, angle = foot(c, ruin_paint.FOOT), 'rui_mapfoot', 50
        elif m['node'] == 'sphere02':
            c = turned([(.230 * np.cos(t), .306 + .230 * np.sin(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, 61)], 120)
            uv, name, angle = stars(c, [0, 0, .306]), 'rui_mapstar', 50
        else:
            c = np.concatenate([p[f], np.asarray(m['uv'], float)[f], np.zeros((len(f), 3, 2))], 2)
            c = c[building.flat_normals(c)[1] > 1e-8]
            c, _ = building.bevelled(c, np.zeros(len(c), int), [.011])
            uv = c[..., 3:5]
        new.append(mesh(m['node'], name, m['kjk_index'], c, uv, angle))
    room_file.write(mod / 'models/plc_starmap.glb', hide, new)
    return sum(len(x['faces']) for x in new)


if __name__ == '__main__':
    export, mod = Path(sys.argv[1]), Path(sys.argv[2])
    (mod / 'models').mkdir(parents=True, exist_ok=True)
    for model in ('dor_lrk01', 'dor_lrk04'):
        print(model, door(export, mod, model), 'triangles')
    for model in ('plc_rnepillr', 'plc_rneoblsk'):
        print(model, pillar(export, mod, model), 'triangles')
    print('plc_starmap', star_map(export, mod), 'triangles')
