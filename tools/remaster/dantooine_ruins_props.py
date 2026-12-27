"""The doors, the Star Map and the furniture of the ruins on Dantooine.

Each part starts as the original's own mesh and keeps its node, so the game's
own animations still move it. The builder divides it finely and presses the
heights from `dantooine_ruins_paint.py` into it. The dark patches on the floor
become low heaps of earth.
"""
import numpy as np

import dantooine_land as land
from meshwork import average, borders, divide, lattice, read, smooth, unit, vertex_normals, weld

# Each model with its picture, its new picture and its longest edge.
MODELS = dict(dor_lrk04=('lrk_dor04', 'ru_door', .035), plc_rnepillr=('plc_rnepillr', 'ru_idol', .05),
              plc_rneoblsk=('plc_rnepillr', 'ru_idol', .05), plc_rakatcom=('plc_rakatcom', 'ru_console', .04),
              plc_rakatflg=('plc_rakatflg', 'ru_banner', .035), plc_starmap=('plc_starmap_00', 'ru_map', .025))
# The computers' screens stay the original's, because the game lights them.
KEEP = {'object06', 'object72', 'object121', 'object122', 'object123', 'object124', 'object5064'}
# The sill under the doors would be the brightest thing in sight.
SILL = ('dor_lrk04', 'box02')
# The places of each template, from the area's own list of objects.
PLACES = dict(
    man15_door01=('dor_lrk04', [(156.75, 135.469, 4.417), (137.864, 135.469, 4.417), (147.456, 126.175, 4.417)]),
    man15_door02=('dor_lrk04', [(147.456, 88.439, 4.417)]),
    man15_door03=('dor_lrk04', [(147.456, 145.062, 4.417)]),
    dan15_door05=('dor_lrk04', [(147.456, 163.926, 4.417)]),
    man15_door002=('dor_lrk04', [(147.456, 69.562, 4.417)]),
    dan15_starmap=('plc_starmap', [(148.129, 191.468, 4.417)]),
    dan15_compb=('plc_rakatcom', [(106.376, 135.06, 4.417)]),
    dan15_compw=('plc_rakatcom', [(188.176, 135.629, 4.417)]),
    plc_rneoblsk=('plc_rneoblsk', [(105.926, 131.054, 4.417), (105.73, 139.261, 4.417), (188.315, 139.837, 4.417), (188.277, 131.315, 4.417),
                                   (141.041, 191.439, 4.417), (153.703, 191.368, 4.417), (154.367, 168.393, 4.417), (153.933, 178.606, 4.417),
                                   (141.081, 178.782, 4.417), (140.84, 169.163, 4.417)]),
    plc_rakatflg=('plc_rakatflg', [(109.707, 130.848, 4.417), (109.917, 140.327, 4.417), (127.783, 129.783, 4.417), (132.88, 129.742, 4.417),
                                   (132.542, 141.798, 4.417), (116.591, 130.886, 4.417), (184.758, 140.222, 4.417), (179.231, 142.313, 4.417),
                                   (170.082, 142.435, 4.417), (170.52, 128.759, 4.417), (179.693, 128.732, 4.417), (185.005, 131.448, 4.417),
                                   (140.503, 158.828, 4.417), (140.41, 150.479, 4.417), (154.22, 158.361, 4.417), (154.242, 150.177, 4.417)]),
    plc_rnepillr=('plc_rnepillr', [(192.037, 135.857, 4.417), (102.146, 134.837, 4.417), (147.163, 194.426, 4.417)]))
SLACK = dict(ru_door=.0012, ru_idol=.003, ru_console=.0015, ru_banner=.0008, ru_map=.0008)


def shaped(mesh, model, heights, separate, width, sample, metres, reducer):
    """The surface of one part, with its relief."""
    _, skin, edge = MODELS[model]
    points, normals, uv, _, faces = separate(mesh)
    covers = width(points, uv, faces)
    points, fields, faces, _ = divide(points, np.column_stack([uv, normals]), faces, edge, normals)
    uv, normals = fields[:, :2], unit(fields[:, 2:])
    name = weld(points)
    push = sample(heights[skin], uv) * np.clip(covers / metres[skin], .4, 1.2)
    if skin == 'ru_idol':
        push = push + .020 * lattice(points * 2.1, 8) + .008 * lattice(points * 7., 9)
    if skin == 'ru_console':
        # The screens stay in place, so nothing may move away from them.
        push = np.clip(push, 0, None)
    push = push * ~borders(faces, name)
    if model == 'dor_lrk04':
        # The original's bars stand 1 to 7 millimetres apart, and a bright hall
        # would show through. Each bar grows 5 millimetres on both sides, and
        # its relief only rises straight out of the door.
        middle = (points[:, 0].min() + points[:, 0].max()) / 2
        points = points.copy()
        points[:, 0] += .005 * (points[:, 0] - middle) / (points[:, 0].max() - middle)
        push = np.clip(push, 0, None) * (np.abs(normals[:, 1]) > .5)
    along = normals * [0, 1, 0] if model == 'dor_lrk04' else normals
    points = points + average(name, along * push[:, None]) / np.bincount(name)[name][:, None]
    if mesh['node'] == 'line56':
        # The cloth hangs in soft folds, more so towards its foot.
        loose = np.clip((1.83 - points[:, 2]) / 1.3, 0, 1)
        points[:, 1] += loose * (.022 * np.sin(points[:, 0] * 17 + 1.2 * points[:, 2]) + .012 * np.sin(points[:, 0] * 31 + 2))
        bent = vertex_normals(points, faces, name)
        normals = np.where(((bent * normals).sum(1) > .3)[:, None], bent, normals)
    surface = dict(texture=skin, lightmap='-', positions=points, normals=normals, uv=uv, uv2=np.zeros((len(points), 2)), indices=faces.ravel())
    land.SLACK[skin] = SLACK[skin]
    for _ in range(3):
        land.reduce(surface, reducer)
    # The room file keeps furniture as text, so the numbers are short.
    plain = lambda values, digits: np.round(np.asarray(values, 'f8'), digits).tolist()
    return dict(texture=skin, positions=plain(surface['positions'], 4), normals=plain(unit(np.asarray(surface['normals'], 'f8')), 3),
                uv=plain(surface['uv'], 5), indices=np.asarray(surface['indices']).tolist())


def furniture(models, place, *tools):
    """The entries for a room file. `place` is the room's own offset."""
    rigs = {}
    for model, (texture, _, _) in MODELS.items():
        parts = {mesh['node']: dict(triangles=len(mesh['faces']), surfaces=[shaped(mesh, model, *tools)])
                 for mesh in read(models / f'{model}.glb', (texture,)) if mesh['node'] not in KEEP and (model, mesh['node']) != SILL}
        rigs[model] = dict(model=model, parts=parts)
        print(model, len(parts), 'parts', sum(len(s['indices']) // 3 for p in parts.values() for s in p['surfaces']), 'triangles', flush=True)
    return [dict(template=name, anchors=[(np.array(at) - place).round(4).tolist() for at in spots], rig=rigs[model])
            for name, (model, spots) in PLACES.items()]


def earth(mesh, seed, step=.07):
    """A low heap with a ragged outline in the place of one flat patch."""
    corner = mesh['points'][mesh['faces']]
    low, high = corner.reshape(-1, 3).min(0), corner.reshape(-1, 3).max(0)
    x, y = np.arange(low[0], high[0] + step, step), np.arange(low[1], high[1] + step, step)
    at = np.stack(np.meshgrid(x, y, indexing='ij'), -1).reshape(-1, 2)
    uv2, edge = np.zeros((len(at), 2)), np.full(len(at), -1.)
    for t, light in zip(corner, mesh['uv2'][mesh['faces']]):
        a, b, c = t[:, :2]
        turn = lambda p, q: p[..., 0] * q[..., 1] - p[..., 1] * q[..., 0]
        area = turn(b - a, c - a)
        v, w = turn(at - a, c - a) / area, turn(b - a, at - a) / area
        inside = (v >= -1e-6) & (w >= -1e-6) & (v + w <= 1 + 1e-6)
        uv2[inside] = (light[0] + v[:, None] * (light[1] - light[0]) + w[:, None] * (light[2] - light[0]))[inside]
        edge[inside] = 1
    middle = corner.reshape(-1, 3)[:, :2].mean(0)
    reach = np.abs(at - middle).max(1) / (max(high[0] - low[0], high[1] - low[1]) / 2)
    flat = np.column_stack([at, np.full(len(at), seed * 7.)])
    thick = .22 - .75 * reach ** 2 + .65 * lattice(flat * .9, seed) + .45 * lattice(flat * 2.6, seed + 50) + .25 * lattice(flat * 7, seed + 90)
    height = np.where(thick > 0, .050 * smooth(0, .8, thick) * (1 + .5 * lattice(flat * 3.1, seed + 20)), 0) - .012 * (thick <= 0)
    points = np.column_stack([at, low[2] + height + .004])
    wide = len(y)
    grid = np.arange(len(at)).reshape(len(x), wide)
    a, b, c, d = grid[:-1, :-1].ravel(), grid[1:, :-1].ravel(), grid[1:, 1:].ravel(), grid[:-1, 1:].ravel()
    faces = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    faces = faces[(thick[faces] > 0).any(1) & (edge[faces] > 0).all(1)]
    return points, vertex_normals(points, faces, weld(points)), at / 2.4, uv2, faces
