"""The damaged round door of the Endar Spire (dor_lhr02).

It is the door of door.py, turned round. The lower half of its red band has fallen, the upper half has slipped, and shots
have torn a hole into each leaf. Lengths are metres.
"""
import numpy as np

import carried
import door
import paint
from door import DARK, Shape, both

CHAR, BARE, SOOT, HAZE, FRAME, PIT = 'rs_doorchar', 'rs_doorbare', 'rs_doorsoot', 'rs_doorhaze', 'rs_doorframe', 'rs_doorpit'
# The damaged door stands in weak light in both of its places. Its paints are lighter than those of the whole door, because it came out about 37% too dark.
LIGHTER = {name: name.replace('rs_door', 'rs_torn') for name in (door.PALE, door.BEIGE, door.SLOPE, door.RED, door.RED_UP, door.WINE, door.METAL, FRAME)}
# How the two halves of the band moved, as a turn and a shift of the turned door. They were fitted to the original.
FALLEN = {
    'object02': ([[.9898, 0, .1427], [-.0005, 1, .0035], [-.1427, -.0036, .9898]], [.236, -.0158, .1458]),
    'object03': ([[.573, -.0435, -.8184], [.028, .999, -.0334], [.8191, -.0038, .5736]], [-1.6913, -.0014, -.4287]),
}
# The torn holes in the space of door.py, as the corners of their outline. The front of the damaged door shows them mirrored.
HOLES = {
    'object01': [(1.23, 1.03), (1.16, 1.02), (.98, .85), (.55, .87), (.29, .83), (.30, .76), (.52, .69), (.70, .62), (.80, .47), (.88, .49), (.98, .68), (1.12, .86)],
    'object04': [(-1.36, 2.28), (-1.42, 2.29), (-1.56, 2.19), (-1.80, 2.18), (-1.81, 2.12), (-1.74, 2.05), (-1.70, 1.95), (-1.62, 1.97), (-1.55, 2.07), (-1.43, 2.18)],
}
# The two columns behind the fallen band. Each lies between two circles, and has dark fields between (low, high).
MIDDLE, INNER = (1.187, 1.400, 1.93), (1.215, 1.450, 1.94)
COLUMNS = {
    'mesh01': (door.LEFT_EDGE, MIDDLE, .046, [(-.01, .24), (.37, .90), (.99, 1.31), (1.52, 2.26), (2.36, 2.76)]),
    'mesh02': (INNER, door.RIGHT_EDGE, .060, [(-.03, .20), (.33, .85), (.95, 1.25), (1.49, 2.22), (2.33, 2.74)]),
}
MORE_SOOT = {'object01': [], 'object04': [(-1.30, 1.56, .30), (-1.36, 1.15, .26)]}      # Round the orange screen.
SHOTS = {'object01': [(.875, .945, .040), (.945, .525, .038), (.855, .435, .036)], 'object04': []}


def torn(points):
    """The distance to a ragged outline. It is below zero inside."""
    a = np.array(points, float)
    b = np.roll(a, -1, 0)

    def f(x, z):
        x, z = np.asarray(x, float), np.asarray(z, float)
        p = np.stack([x, z], -1)[..., None, :]
        along = np.clip(((p - a) * (b - a)).sum(-1) / ((b - a) ** 2).sum(-1), 0, 1)
        far = np.linalg.norm(p - a - along[..., None] * (b - a), axis=-1).min(-1)
        cross = (a[:, 1] > z[..., None]) != (b[:, 1] > z[..., None])
        with np.errstate(divide='ignore', invalid='ignore'):
            at = (b[:, 0] - a[:, 0]) * (z[..., None] - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
        inside = (cross & (x[..., None] < at)).sum(-1) % 2 == 1
        rough = .007 * np.sin(31 * x + 17 * z) + .003 * np.sin(83 * z - 47 * x) + .0015 * np.sin(173 * x + 131 * z)
        return np.where(inside, -far, far) + rough
    return f


def hole(f, lip, deep):
    """A hole whose edge was bent outwards. The bare metal shows on the edge, and the ground is black."""
    return Shape(lambda x, z: f(x, z) - lip, [(0, 0, door.BEIGE), (lip * .4, .003, BARE), (lip, .006, CHAR), (lip * 1.4, -.020, CHAR), (lip * 2, -deep, DARK)])


def leaves():
    """The leaves of the whole door, with the holes."""
    out = door.leaves()
    for name, points in HOLES.items():
        outline, face, shapes, strip = out[name]
        shapes = shapes + [hole(torn(points), .014, .058)]
        shapes += [hole(door.disc(x, z, r), .014, .050) for x, z, r in SHOTS[name]]
        out[name] = outline, face, shapes, strip
    return out


def columns():
    """The two dark columns behind the band, each as a part like those of door.leaves."""
    out = {}
    for name, (outer, inner, face, fields) in COLUMNS.items():
        inside = lambda more, outer=outer, inner=inner: (door.ring(outer, -more), door.outside(door.ring(inner, more)), lambda x, z: x - .7)
        pits = [Shape(both(*inside(.070), door.above(low), door.below(high)), [(0, 0, FRAME), (.010, -.006, FRAME), (.026, -.022, PIT)]) for low, high in fields]
        out[name] = both(*inside(.004), door.above(-.047), door.below(2.853)), face, pits, None
    return out


def back_plate():
    """A black plate in the middle of the door, so that no gap shows the other side."""
    P = np.array([[x, 0, z] for x, z in ((-1.7, -.04), (1.7, -.04), (1.7, 2.84), (-1.7, 2.84))])
    return [door.turned(DARK, P + [0, .002, 0], np.tile([0., 1, 0], (4, 1)), P[:, [0, 2]] / 2, np.array([[0, 1, 2], [0, 2, 3]]), way) for way in (-1, 1)]


def pipes(name):
    """The pipes behind a hole, on both sides of the door."""
    from relief import tube
    at = np.array(HOLES[name])
    (x0, z0), (x1, z1) = at.min(0), at.max(0)
    rng, out, z = np.random.default_rng(len(name) + int(z0 * 10)), [], z0 + .02
    inside = torn(HOLES[name])
    while z < z1:
        radius, tilt = rng.choice([.010, .014, .019]), rng.uniform(-.05, .05)
        x = np.linspace(x0 - .02, x1 + .02, 60)
        on = x[inside(x, z + tilt * (x - x0)) < .02]
        if len(on) > 3:
            a, b = on.min() - .02, on.max() + .02
            for way in (-1, 1):
                line = [(x, way * .036, z + tilt * (x - x0)) for x in (a, b)]
                mesh = tube(line, radius, 0, 10).mesh(0, None)
                out.append(dict(texture=rng.choice([door.METAL, 'rs_iron', FRAME]), positions=mesh['points'], normals=mesh['normals'], uv=mesh['uv'], indices=mesh['faces'], lightmap=None))
        z += 2 * radius + rng.uniform(.006, .030)
    return out


def soot(name, height):
    """The black dust round the holes. It follows the relief of the leaf."""
    out, at = [], np.array(HOLES[name])
    low, high = at.min(0), at.max(0)
    spots = [((low + high) / 2, (high - low) / 2 + .30)] + [(np.array([x, z]), np.array([.17, .17])) for x, z, _ in SHOTS[name]]
    spots += [(np.array([x, z]), np.array([r, r])) for x, z, r in MORE_SOOT[name]]
    for n, (middle, size) in enumerate(spots):
        u = np.linspace(-1, 1, 41)
        U, V = np.meshgrid(u, u, indexing='ij')
        x, z = middle[0] + U * size[0], middle[1] + V * size[1]
        y = height(x.ravel(), z.ravel()) + .0025 + .0006 * n
        k = (np.arange(40)[:, None] * 41 + np.arange(40)).ravel()
        faces = np.concatenate([np.c_[k, k + 41, k + 42], np.c_[k, k + 42, k + 1]])
        for way in (-1, 1):
            out.append(door.turned(HAZE if n > len(SHOTS[name]) else SOOT, np.c_[x.ravel(), y, z.ravel()], np.tile([0., 1, 0], (len(y), 1)), np.c_[U.ravel() + 1, V.ravel() + 1] / 2, faces, way))
    return out


def turned_round(part, name):
    """A part of the whole door in its place on the damaged one."""
    p, n = part['positions'] * [-1, -1, 1], part['normals'] * [-1, -1, 1]
    if name in FALLEN:
        turn, shift = map(np.array, FALLEN[name])
        p, n = p @ turn + shift, n @ turn
        n = n / np.linalg.norm(n, axis=1, keepdims=True)
    return part | dict(positions=p, normals=n)


def nodes():
    """For each moving part of the damaged door, its surfaces."""
    shapes, old, out = leaves(), carried.models()['dor_lhr01'], {}
    for name in shapes:
        parts, height = door.surfaces(name, .04 if name in HOLES else .08, shapes)
        if name in HOLES:
            parts = parts + pipes(name) + soot(name, height)
        out[name] = [turned_round(part, name) for part in parts + old.get(name, [])]
    rails = columns()
    for name in rails:
        parts, _ = door.surfaces(name, .08, rails)
        out[name] = [turned_round(part | dict(texture={door.PALE: FRAME}.get(part['texture'], part['texture'])), name) for part in parts]
    out['blackpoly'] = back_plate()
    return {name: [part | dict(texture=LIGHTER.get(part['texture'], part['texture'])) for part in parts] for name, parts in out.items()}


def paints(folder):
    """The paints of the damaged door. The paints of the whole door must be in the folder already."""
    paint.enamel(folder, CHAR, (.115, .100, .090), 97, stains=.8, rough=.80)
    paint.enamel(folder, BARE, (.44, .35, .28), 98, stains=.9, rough=.60)
    paint.enamel(folder, FRAME, (.47, .495, .49), 101, stains=.6)
    for name, light in LIGHTER.items():
        for path in list(folder.glob(f'{name}.*')) + list(folder.glob(f'{name}_*')):
            picture = paint.read(path)
            if path.stem == name:
                picture[..., :3] *= 1.24
            paint.tga(folder / path.name.replace(name, light), picture)
    paint.enamel(folder, PIT, (.21, .22, .215), 102, stains=.5)
    side = 256
    y, x = np.meshgrid(*[(np.arange(side) + .5) / side * 2 - 1] * 2, indexing='ij')
    turn, far = np.arctan2(y, x), np.hypot(x, y)
    rays = .5 + .5 * sum(w * np.sin(k * turn + s) for w, k, s in ((.45, 7, .3), (.30, 13, 1.7), (.25, 29, .9)))
    dark = np.clip(1 - far / (.62 + .36 * rays), 0, 1) ** 1.3 * (.75 + .5 * paint.noise(side, 14, 99))
    paint.tga(f'{folder}/{SOOT}.tga', np.concatenate([np.full((side, side, 3), .02), np.clip(.8 * dark, 0, .66)[..., None]], -1))
    haze = np.clip(1 - far, 0, 1) ** 1.5 * (.25 + 1.1 * paint.noise(side, 9, 103))
    paint.tga(f'{folder}/{HAZE}.tga', np.concatenate([np.full((side, side, 3), .02), np.clip(.55 * haze, 0, .5)[..., None]], -1))
    for name in (SOOT, HAZE):
        with open(f'{folder}/{name}.txi', 'w') as f:
            f.write('decal 1\n')
