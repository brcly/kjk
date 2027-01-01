"""The doors, pillars, obelisks, war flags, computers and the Star Map of the ancient ruins.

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


def mesh(name, texture, template, c, uv=None, angle=40, n=None):
    n = building.smooth_normals(c, angle) if n is None else n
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


def sides(c, size):
    """Places on a picture of `size` metres, seen straight from the side that a face looks to most. The two halves of a bent side then fit together."""
    axis = abs(building.flat_normals(c)[0]).argmax(1)
    u = np.where(axis[:, None] == 0, c[..., 1], c[..., 0])
    return np.stack([u, np.where(axis[:, None] == 2, c[..., 1], c[..., 2])], -1) / size


def pillar(export, mod, model):
    """The blocks get round, worn edges. The carved waist shows the lattice of the high walls."""
    kind = 'dark' if model == 'plc_rnepillr' else 'old'       # The names of the game are swapped. This one is the tall obelisk.
    m = room_file.read(export / f'{model}.glb')[1][0]
    f = np.asarray(m['faces'])
    c = np.concatenate([np.asarray(m['points'], float)[f], np.asarray(m['uv'], float)[f], np.zeros((len(f), 3, 2))], 2)
    c = c[building.flat_normals(c)[1] > 1e-7]
    waist = (c[..., 3].mean(1) > .66) & (c[..., 3].min(1) > .60)
    lattice = c[waist]
    lattice[..., 3], lattice[..., 4] = (lattice[..., 3] - .665) / .325 * .25, lattice[..., 4] * .75
    stone = c[~waist]
    edges, open_ = ruin.hard_edges(stone)
    # Some sides are bent along their diagonal. The smooth normals of the large faces hide that, so they stay wherever nothing has broken off.
    stone = ruin.finer(np.concatenate([stone, building.smooth_normals(stone, 40)], 2), edges, .085, .15)
    uv = sides(stone, ruin.TILE)
    whole = stone
    stone = ruin.chipped(stone, edges, open_, 47, .13, .19)
    worn = smooth_step(np.linalg.norm(stone[..., :3] - whole[..., :3], axis=2), .001, .006)[..., None]
    n = building.smooth_normals(stone, 40) * worn + stone[..., 7:10] * (1 - worn)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    new = [mesh('stone', f'rui_{kind}', m['kjk_index'], stone, uv, n=n)]
    if len(lattice):
        new.append(mesh('waist', f'rui_{kind}glyph', m['kjk_index'], lattice))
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


def sweep(rows):
    """A skin over rows of points. Each row is a closed line with the same number of points: x, y, z, u, v."""
    g = np.concatenate([rows, rows[:, :1]], 1)
    g[:, -1, 3] = 1 if np.ptp(rows[..., 3]) > .5 else rows[:, 0, 3]
    g = np.concatenate([g, np.zeros(g.shape[:2] + (2,))], 2)
    i, j = (x.reshape(-1) for x in np.meshgrid(np.arange(len(g) - 1), np.arange(g.shape[1] - 1), indexing='ij'))
    return np.concatenate([np.stack([g[i, j], g[i, j + 1], g[i + 1, j]], 1), np.stack([g[i, j + 1], g[i + 1, j + 1], g[i + 1, j]], 1)])


def outward(c):
    """Turns a closed skin so that its faces look outward."""
    a, b, d = (c[:, k, :3] for k in range(3))
    return c[:, ::-1] if np.einsum('ij,ij->i', a, np.cross(b, d)).sum() < 0 else c


def rod(a, b, r, around=20):
    """A round rod between two places."""
    a, b = np.array(a, float), np.array(b, float)
    way = (b - a) / np.linalg.norm(b - a)
    s = np.cross(way, [0, 1, 0])
    t = np.cross(way, s)
    turn = np.linspace(0, 2 * np.pi, around, endpoint=False)
    ring = lambda m, q, v: np.c_[m + q * (np.cos(turn)[:, None] * s + np.sin(turn)[:, None] * t), turn / (2 * np.pi) * .2 + .75, np.full(around, v)]
    return outward(sweep(np.stack([ring(a, 1e-4, 0), ring(a, r, 0), ring(b, r, np.linalg.norm(b - a) / .6), ring(b, 1e-4, 1)])))


def flag(export, mod):
    """The war flag of the Rakata. The frame follows the outline of the original as a smooth curve, and the cloth hangs in soft folds."""
    parts = room_file.read(export / 'plc_rakatflg.glb')[1]
    index = {m['node']: m['kjk_index'] for m in parts}
    # The inner and the outer line of the right half as (x, z), from the middle of the foot to the tip of the horn.
    inner = [(0, .405), (.075, .425), (.15, .47), (.25, .56), (.28, .68), (.295, 1.0), (.30, 1.38), (.28, 1.78), (.33, 1.93), (.46, 2.06), (.71, 2.16)]
    outer = [(0, .305), (.11, .335), (.22, .39), (.35, .55), (.38, .68), (.39, 1.0), (.39, 1.38), (.39, 1.78), (.42, 1.89), (.52, 1.99), (.712, 2.158)]
    half = np.concatenate([inner, outer], 1)
    line = np.concatenate([half[:0:-1] * [-1, 1, -1, 1], half])
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff((line[:, :2] + line[:, 2:]) / 2, axis=0), axis=1))]
    at = np.unique(np.round(np.r_[np.linspace(0, way[-1], 150), way[0], way[-1]], 4))
    # A cubic through all points that does not overshoot, so that the long sides stay straight.
    step, slope = np.diff(way), np.diff(line, axis=0) / np.diff(way)[:, None]
    tangent = np.zeros_like(line)
    a, b = slope[:-1], slope[1:]
    tangent[1:-1] = np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0)
    tangent[0], tangent[-1] = slope[0], slope[-1]
    k = np.clip(np.searchsorted(way, at, 'right') - 1, 0, len(way) - 2)
    t, h = ((at - way[k]) / step[k])[:, None], step[k][:, None]
    curve = (2 * t ** 3 - 3 * t ** 2 + 1) * line[k] + (t ** 3 - 2 * t ** 2 + t) * h * tangent[k] + (3 * t ** 2 - 2 * t ** 3) * line[k + 1] + (t ** 3 - t ** 2) * h * tangent[k + 1]
    wide = np.linalg.norm(curve[:, 2:] - curve[:, :2], axis=1)
    thick = np.clip(wide / .09, .05, 1.1)
    section = [(0, .012, .04), (.05, .019, .10), (.50, .021, .52), (.60, .017, .62), (.94, .004, .95)]
    section = [(s, y, u) for s, y, u in section] + [(1, 0, 1)] + [(s, -y, u) for s, y, u in section[::-1]]
    rows = np.stack([np.stack([curve[:, 0] + (curve[:, 2] - curve[:, 0]) * s, y * thick, curve[:, 1] + (curve[:, 3] - curve[:, 1]) * s, np.full(len(at), u), at / .6], 1) for s, y, u in section], 1)
    skin = [outward(sweep(rows))]
    foot = []                                                 # The stepped foot.
    for q, z in ((.001, 0), (.100, 0), (.100, .030), (.092, .038), (.080, .042), (.074, .080), (.066, .088), (.046, .200), (.044, .240), (.052, .246), (.052, .262), (.040, .270), (.038, .345)):
        x, y = q, q * .8 if z < .2 else q * .6
        r = min(.25 * q, .012)
        corner = [(x - r, -y), (x, -y + r), (x, y - r), (x - r, y), (-x + r, y), (-x, y - r), (-x, -y + r), (-x + r, -y)]
        foot.append([(a, b, z, .66 + .3 * n / 8, z / .6) for n, (a, b) in enumerate(corner)])
    skin.append(outward(sweep(np.array(foot))))
    new = [mesh('ngon05', 'rui_flagframe', index['ngon05'], np.concatenate(skin), None, 34)]
    for name, x, z in (('cylinder36', .30, 1.80), ('cylinder96', .33, 1.90)):
        new.append(mesh(name, 'rui_flagframe', index[name], rod((-x, 0, z), (x, 0, z), .011)))
    u, v = np.meshgrid(np.linspace(0, 1, 41), np.linspace(0, 1, 91))
    width = np.interp(1 - v, [0, .17, .33, 1], [.085, .222, .240, .240])
    x, z = (u * 2 - 1) * width, .53 + 1.285 * (1 - v)
    low = np.clip(v * 1.15, 0, 1) ** .8                       # Folds open toward the foot of the cloth.
    fold = low * (.016 * np.sin(u * 15.5 + 1.2 * v + .4) + .007 * np.sin(u * 31 + 2.1) + .010 * np.sin(v * 7 + u * 3))
    z = z + .0025 * np.sin(u * 23) * smooth_step(v, .93, 1)
    cloth = []
    for sign in (-1, 1):
        y = sign * (.0025 + .011 * np.exp(-((z - 1.80) / .016) ** 2)) + fold
        g = np.stack([x, y, z, u if sign < 0 else 1 - u, 1 - v, x * 0, x * 0], -1)
        i, j = (q.reshape(-1) for q in np.meshgrid(np.arange(90), np.arange(40), indexing='ij'))
        c = np.concatenate([np.stack([g[i, j], g[i + 1, j], g[i, j + 1]], 1), np.stack([g[i, j + 1], g[i + 1, j], g[i + 1, j + 1]], 1)])
        cloth.append(c if building.flat_normals(c)[0][:, 1].mean() * sign > 0 else c[:, ::-1])
    new.append(mesh('line56', 'rui_flag', index['line56'], np.concatenate(cloth), None, 60))
    room_file.write(mod / 'models/plc_rakatflg.glb', sorted(index.values()), new)
    return sum(len(x['faces']) for x in new)


def smooth_step(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def computer(export, mod):
    """The computer of the Builders. Its bowl has ten flat sides in the original and is truly round here. The screens stay flat."""
    hide, new = [], []
    middle, step = np.array([0, -.2]), np.pi / 10
    for m in room_file.read(export / 'plc_rakatcom.glb')[1]:
        hide.append(m['kjk_index'])
        f, p = np.asarray(m['faces']), np.asarray(m['points'], float)
        c = np.concatenate([p[f], np.asarray(m['uv'], float)[f], np.zeros((len(f), 3, 2))], 2)
        c = c[building.flat_normals(c)[1] > 1e-8]
        if m['node'] in ('object06', 'object121', 'object122', 'object123', 'object124'):
            new.append(mesh(m['node'], 'rui_screen', m['kjk_index'], c, c[..., 3:5], 20))
            continue
        c, _ = building.bevelled(c, np.zeros(len(c), int), [.007])
        if m['node'] != 'sphere03':
            new.append(mesh(m['node'], 'rui_rust', m['kjk_index'], c, sides(c, .8), 30))
            continue
        c = ruin.finer(c, None, .07)
        d = c[..., :2] - middle
        turn = np.arctan2(d[..., 1], d[..., 0])
        c[..., :2] = middle + d * (np.cos((turn % step) - step / 2) / np.cos(step / 2))[..., None]
        flat = abs(building.flat_normals(c)[0][:, 2]) > .88
        uv = np.stack([turn / step / 2, np.interp(c[..., 2], [.61, .92, 1.29, 1.62], [0, 1, 2, 3])], -1)
        flat |= np.ptp(uv[..., 0], axis=1) > .7
        new.append(mesh('sphere03', 'rui_rustbowl', m['kjk_index'], c[~flat], uv[~flat], 34))
        c = c[flat]
        new.append(mesh('sphere03-rim', 'rui_rust', m['kjk_index'], c, sides(c, .8), 34))
    room_file.write(mod / 'models/plc_rakatcom.glb', hide, new)
    return sum(len(x['faces']) for x in new)


if __name__ == '__main__':
    export, mod = Path(sys.argv[1]), Path(sys.argv[2])
    (mod / 'models').mkdir(parents=True, exist_ok=True)
    for model in ('dor_lrk01', 'dor_lrk04'):
        print(model, door(export, mod, model), 'triangles')
    for model in ('plc_rnepillr', 'plc_rneoblsk'):
        print(model, pillar(export, mod, model), 'triangles')
    print('plc_starmap', star_map(export, mod), 'triangles')
    print('plc_rakatflg', flag(export, mod), 'triangles')
    print('plc_rakatcom', computer(export, mod), 'triangles')
