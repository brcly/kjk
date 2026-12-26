"""The benches of the Enclave, the rubble in the grass and the bed of the
river on Dantooine.

Each piece keeps the original's place, size and outline. Lengths are metres.
"""
import numpy as np

import meshwork
from hardware import Kit, smooth_curve
from meshwork import divide, lattice, smooth, unit, vertex_normals, weld

PALE, INSET, STEEL, DARK = 'dr_bench', 'dr_benchin', 'ds_steel', 'ds_black'
RUBBLE, PEBBLE = 'dr_rubble', 'dr_pebble'
BENCHES = ((109.7099, 78.6060, 1.5), (132.9950, 101.3341, 1.4955), (112.2140, 145.9213, 1.5), (112.3218, 131.9513, 1.5))
STONES = ((238.1334, 102.1596, 2.1655), (238.8185, 102.0708, 2.0064), (241.4542, 96.4011, 1.7539),
          (241.5545, 95.8514, 1.7442), (239.2654, 102.6580, 2.0938), (260.4358, 107.6999, 1.0840),
          (261.1614, 107.0557, 1.0524), (259.5435, 112.1303, 1.1974), (260.1380, 112.4698, 1.2026))
# Places inside a triangle, by the share of its corners.
SPOTS = np.array([(i, j, 6 - i - j) for i in range(7) for j in range(7 - i)]) / 6
# The mesh of the river's bed, its room and the height of the water.
RIVER, CHANNEL, WATER = 'm14aa_01b', 'object11', .259


def framed(kit, axis, low, high, rim, sink):
    """A slab with a frame round a sunk panel on both faces of `axis`."""
    low, high = np.array(low, 'f8'), np.array(high, 'f8')
    j, k = [i for i in range(3) if i != axis]
    for side in (0, 1):
        a, b = low.copy(), high.copy()
        a[j], b[j] = (low[j], low[j] + rim) if side == 0 else (high[j] - rim, high[j])
        kit.block(PALE, a, b, .007)
        a, b = low.copy(), high.copy()
        a[j], b[j] = low[j] + rim, high[j] - rim
        a[k], b[k] = (low[k], low[k] + rim) if side == 0 else (high[k] - rim, high[k])
        kit.block(PALE, a, b, .007)
    # A thin dark gap separates the panel from its frame.
    a, b = low + rim, high - rim
    a[axis], b[axis] = low[axis] + sink * 2, high[axis] - sink * 2
    kit.block(DARK, a, b, .001)
    a, b = low + rim + .005, high - rim - .005
    a[axis], b[axis] = low[axis] + sink, high[axis] - sink
    kit.block(INSET, a, b, .005)


def bench():
    """`plc_bench`: a seat and a back of pale stone between two uprights."""
    kit = Kit(90)
    framed(kit, 2, (-.241, -.512, .458), (.222, .512, .500), .085, .006)
    framed(kit, 0, (.232, -.512, .453), (.273, .512, 1.0), .085, .006)
    kit.block(DARK, (.215, -.500, .464), (.240, .500, .494), .001)
    for side in (-1, 1):
        y = lambda a, b: sorted((side * a, side * b))
        inner, outer = y(.599, .694)
        kit.block(PALE, (-.196, inner, .018), (.256, outer, .500), .009)
        kit.block(PALE, (-.190, inner + .006, .506), (.250, outer - .006, .535), .009)
        kit.block(DARK, (-.180, inner + .012, 0), (.240, outer - .012, .510), .002)
        # The dark band that the original paints along the foot.
        low, high = y(.690, .697)
        kit.block(INSET, (-.150, low, .070), (.210, high, .180), .003)
        for x in (-.095, .155):
            low, high = y(.500, .604)
            kit.block(STEEL, (x - .022, low, .463), (x + .022, high, .490), .004)
            kit.turned(STEEL, [(0, .013), (.006, .013), (.008, .009), (.008, 0)], (x, side * .557, .490), (0, 0, 1), 12)
    return kit


def boxed(points, normals, scale):
    """Texture places from the side that each face looks to most."""
    axis = np.abs(normals).argmax(1)
    other = np.array([[1, 2], [0, 2], [0, 1]])[axis]
    return np.take_along_axis(points, other, 1) / scale


def loose(points, faces, seed, longest, depth):
    """A broken stone from the original's few triangles."""
    points, _, faces, fixed = divide(points, np.zeros((len(points), 1)), faces, longest)
    name = weld(points)
    normals = vertex_normals(points, faces, name)
    ridge = 1 - np.abs(lattice(points * 9, seed)) * 2
    crack = smooth(.80, .97, 1 - np.abs(lattice(points * [11, 11, 6], seed + 1)))
    move = depth * (.9 * ridge + .35 * lattice(points * 17, seed + 2) - .8 * crack)
    points = points + normals * np.where(fixed, 0, move)[:, None]
    # Corners of a face share one side, so that the texture does not smear.
    corner = points[faces]
    flat = unit(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]))
    normals = vertex_normals(points, faces, name)[faces].reshape(-1, 3)
    flat = np.repeat(flat, 3, 0)
    return corner.reshape(-1, 3), unit(normals + .8 * flat), boxed(corner.reshape(-1, 3), flat, .9)


def rubble(path):
    """`plc_rubble`: five stones, each on its own node."""
    parts = {}
    for index, mesh in enumerate(meshwork.read(path, ('plc_rubble',))):
        kit = Kit(95 + index)
        points, normals, uv = loose(mesh['points'], mesh['faces'], 400 + 10 * index, .032, .016)
        kit.add(RUBBLE, points, normals, np.arange(len(points)), uv + kit.rng.uniform(0, 1, 2))
        parts[mesh['node']] = dict(triangles=len(mesh['faces']), surfaces=kit.surfaces())
    return parts


def water(mesh):
    """The river's surface with smooth banks. Its texture places are metres
    divided by 4: across the river, and downstream."""
    def bank(low):
        side = (mesh['uv'][:, 0] < .5) == low
        v, first = np.unique(mesh['uv'][side, 1].round(3), return_index=True)
        return v, mesh['points'][side][first]
    (v0, left), (v1, right) = bank(True), bank(False)
    fields = np.column_stack([mesh['uv'], mesh['uv2']])
    points, fields, faces, _ = divide(mesh['points'], fields, mesh['faces'], 2.)
    row, share = fields[:, 1], np.clip((fields[:, 0] - fields[:, 0].min()) / np.ptp(fields[:, 0]), 0, 1)[:, None]
    line = np.linspace(row.min(), row.max(), 800)
    middle = (smooth_curve(v0, left, line) + smooth_curve(v1, right, line)) / 2
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(middle, axis=0), axis=1))])
    a, b = smooth_curve(v0, left, row), smooth_curve(v1, right, row)
    points = a * (1 - share) + b * share
    wide = (share[:, 0] - .5) * np.linalg.norm(b - a, axis=1)
    # The original's picture moves towards lower rows.
    uv = np.column_stack([wide, run[-1] - np.interp(row, line, run)]) / 4
    if meshwork.face_normals(points, faces)[:, 2].sum() < 0:
        faces = faces[:, ::-1]
    mesh.update(count=len(mesh['faces']), points=points, uv=uv, uv2=fields[:, 2:4], faces=faces,
                normals=np.tile([0., 0, 1], (len(points), 1)))


def pond(mesh, place):
    """A river with bends, a pool and a waterfall. The original's texture
    already runs along the water, at about 4 metres for each tile. Gives the
    height of the water at a place, and nothing on dry land."""
    points, fields, faces, fixed = divide(mesh['points'] + place, np.column_stack([mesh['uv'], mesh['uv2']]), mesh['faces'], 1.5)
    # The original's surface is lumpy. Even it out, but not on the waterfall.
    name = weld(points)
    ends = np.unique(np.sort(name[np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])], 1), axis=0)
    first = np.unique(name, return_index=True)[1]
    z, still = points[first, 2].copy(), fixed[first] | (points[first, 2] < 5.2)
    count = np.bincount(ends.ravel(), minlength=len(first))
    for _ in range(120):
        total = np.bincount(ends[:, 0], z[ends[:, 1]], len(first)) + np.bincount(ends[:, 1], z[ends[:, 0]], len(first))
        z = np.where(still, z, total / count)
    points[:, 2] = z[name]
    if meshwork.face_normals(points, faces)[:, 2].sum() < 0:
        faces = faces[:, ::-1]
    mesh.update(count=len(mesh['faces']), points=points - place, uv=np.column_stack([fields[:, 0], fields[:, 1].max() - fields[:, 1]]),
                uv2=fields[:, 2:4], faces=faces, normals=vertex_normals(points, faces, name))
    corner, step = points[faces], .5
    low = points[:, :2].min(0) - 1
    heights = np.full(np.ceil((points[:, :2].max(0) + 1 - low) / step).astype(int) + 1, np.nan)
    for a, b, c in corner:
        x0, y0 = np.floor((np.minimum(np.minimum(a, b), c)[:2] - low) / step).astype(int)
        x1, y1 = np.ceil((np.maximum(np.maximum(a, b), c)[:2] - low) / step).astype(int)
        x, y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), indexing='ij')
        d = np.stack([x, y], -1) * step + low - a[:2]
        u, w = (b - a)[:2], (c - a)[:2]
        area = u[0] * w[1] - u[1] * w[0]
        if abs(area) < 1e-6:
            continue
        s, t = (d[..., 0] * w[1] - d[..., 1] * w[0]) / area, (u[0] * d[..., 1] - u[1] * d[..., 0]) / area
        hit = (s >= -1e-6) & (t >= -1e-6) & (s + t <= 1 + 1e-6)
        heights[x[hit], y[hit]] = (a[2] + s * (b - a)[2] + t * (c - a)[2])[hit]

    def level(points):
        at = np.rint((points[:, :2] - low) / step).astype(int)
        inside = ((at >= 0) & (at < heights.shape)).all(1)
        return np.where(inside, heights[tuple(np.clip(at, 0, np.array(heights.shape) - 1).T)], np.nan)
    return level


def shore(mesh, place, level):
    """Gravel on the part of a lawn that lies under water. The sheet lies up
    to 3 centimetres above the lawn, and its border dips below it."""
    if level is None:
        return []
    points, faces = mesh['points'] + place, mesh['faces']
    for longest in (4., 1.6, .6):
        # Large triangles may have no corner in the water, so their inside counts.
        corner = points[faces]
        spots = np.einsum('kc,fcd->fkd', SPOTS, corner)
        deep = level(spots.reshape(-1, 3)).reshape(len(faces), -1) - spots[..., 2]
        near = (np.nan_to_num(deep, nan=-9) > -1.2 * longest).any(1)
        faces = faces[near]
        if not len(faces):
            return []
        used, local = np.unique(faces, return_inverse=True)
        fields = np.column_stack([mesh['uv2'][used]]) if longest == 4. else fields[used]
        points, fields, faces, _ = divide(points[used], fields, local.reshape(-1, 3), longest)
    deep = np.nan_to_num(level(points) - points[:, 2], nan=-9)
    deep = deep + .10 * lattice(points * [.8, .8, 0], 91) + .05 * lattice(points * [2.3, 2.3, 0], 93)
    faces = faces[(deep[faces] > -.30).any(1)]
    if not len(faces):
        return []
    used, local = np.unique(faces, return_inverse=True)
    points, fields, deep, faces = points[used], fields[used], deep[used], local.reshape(-1, 3)
    normals = vertex_normals(points, faces, weld(points))
    points = points + normals * (.055 * smooth(-.28, -.05, deep) - .025)[:, None]
    return [dict(lightmap=mesh['lightmap'], positions=points - place, normals=normals, uv=points[:, :2] / 3., uv2=fields,
                 indices=faces.ravel())]


def furniture(props, place):
    """The entries for a room file. `props` holds the exported models."""
    kit = bench()
    made = {'plc_bench': ({'box34': dict(triangles=112, surfaces=kit.surfaces())}, BENCHES),
            'plc_rubble': (rubble(props / 'plc_rubble.glb'), STONES)}
    out = []
    for name, (parts, places) in made.items():
        print(name, sum(len(s['indices']) // 3 for part in parts.values() for s in part['surfaces']), 'triangles', flush=True)
        out.append(dict(template=name, anchors=[(np.array(at) - place).round(4).tolist() for at in places],
                        rig=dict(model=name, parts=parts)))
    return out


def ball(rounds):
    """A sphere of triangles: 20 faces, each divided `rounds` times."""
    g = (1 + 5 ** .5) / 2
    points = unit(np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g),
                            (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]))
    faces = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
                      (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11),
                      (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    for _ in range(rounds):
        a, b, c = (points[faces[:, i]] for i in range(3))
        corners = np.concatenate([np.stack(t, 1) for t in ((a, a + b, a + c), (b, b + c, a + b), (c, a + c, b + c),
                                                           (a + b, b + c, a + c))])
        corners = unit(corners.reshape(-1, 3)).round(9)
        points, faces = np.unique(corners, axis=0, return_inverse=True)
        faces = faces.reshape(-1, 3)
    return points, faces


def river(bed, rocks, place, count=1500):
    """Give the bed a rounded channel and scatter stones along the water.
    Changes `bed`, and gives the surface of the stones."""
    fields = np.column_stack([bed['uv'], bed['uv2']])
    points, fields, faces, fixed = divide(bed['points'] + place, fields, bed['faces'], .45)
    under = np.clip(WATER - points[:, 2], 0, None)
    # The large rocks in the river still stand on the bed.
    low = rocks[(rocks[:, 2] < .9)][:, :2]
    away = np.concatenate([np.sqrt(((part[:, None] - low[None]) ** 2).sum(-1).min(1))
                           for part in np.array_split(points[:, :2], max(len(points) // 500, 1))])
    points[:, 2] -= np.minimum(under * 2.1, 1.1) * smooth(0, .22, under) * smooth(.2, 1.4, away)
    points[:, 2] += np.where(fixed, 0, .035 * lattice(points * [1.1, 1.1, 0], 71) + .02 * lattice(points * [2.9, 2.9, 0], 73))
    normals = vertex_normals(points, faces, weld(points))
    bed.update(count=len(bed['faces']), points=points - place, normals=normals, uv=fields[:, :2], uv2=fields[:, 2:4], faces=faces)

    rng = np.random.default_rng(1900)
    corner = points[faces]
    area = np.linalg.norm(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]), axis=1)
    level = corner[:, :, 2].mean(1) - WATER
    # Most stones lie close to the edge of the water.
    chance = area * (np.exp(-(level / .13) ** 2) + .15) * (level < .24) * (level > -.7)
    drift = .5 + .5 * lattice(corner.mean(1) * [.45, .45, 0], 79)
    pick = rng.choice(len(faces), count, p=chance * drift ** 2 / (chance * drift ** 2).sum())
    share = rng.dirichlet((1, 1, 1), count)
    foot = (corner[pick] * share[..., None]).sum(1)
    light = (fields[faces[pick], 2:4] * share[..., None]).sum(1)
    made, start = [], 0
    for index, (at, lit) in enumerate(zip(foot, light)):
        size = min(.075 * np.exp(rng.normal(0, .55)), .28)
        form, sides = ball(2 if size > .16 else 1)
        half = size * np.array([1, rng.uniform(.62, .95), rng.uniform(.42, .68)])
        shape = form * (1 + .20 * lattice(form * 1.3 + index * 7.3, 83)[:, None] + .07 * lattice(form * 3.1 + index * 3.7, 89)[:, None])
        turn = rng.uniform(0, 2 * np.pi)
        c, s = np.cos(turn), np.sin(turn)
        shape = shape * half @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        normal = vertex_normals(shape, sides, np.arange(len(shape)))
        uv = shape[:, :2] / .8 + shape[:, 2:] * .5 + rng.uniform(0, 1, 2)
        made.append((shape + at + [0, 0, half[2] * rng.uniform(-.1, .45)] - place, normal, uv, np.tile(lit, (len(shape), 1)),
                     sides + start))
        start += len(shape)
    columns = [np.concatenate(part) for part in zip(*made)]
    print('river', len(faces), 'triangles,', len(columns[4]), 'in stones', flush=True)
    return dict(texture=PEBBLE, positions=columns[0], normals=columns[1], uv=columns[2], uv2=columns[3], indices=columns[4].ravel())
