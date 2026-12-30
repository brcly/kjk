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
COPPER, SILVER = 'rs_doorcopper', 'rs_doorsilver'
# The damaged door stands in weak light in both of its places. Its paints are lighter than those of the whole door, because it came out about 37% too dark.
LIGHTER = {name: name.replace('rs_door', 'rs_torn') for name in (door.PALE, door.BEIGE, door.SLOPE, door.RED, door.RED_UP, door.WINE, door.METAL, FRAME)}
# How the two halves of the band moved, as a turn and a shift of the turned door. They were fitted to the original.
FALLEN = {
    'object02': ([[.9898, 0, .1427], [-.0005, 1, .0035], [-.1427, -.0036, .9898]], [.236, -.0158, .1458]),
    'object03': ([[.573, -.0435, -.8184], [.028, .999, -.0334], [.8191, -.0038, .5736]], [-1.6913, -.0014, -.4287]),
}
# The torn holes in the space of door.py, as the corners of their outline. The front of the damaged door shows them mirrored.
HOLES = {
    'object01': [(1.21, 1.07), (1.19, 1.00), (1.13, .92), (1.09, .85), (1.09, .76), (1.00, .71), (.96, .665), (.85, .65), (.83, .58), (.79, .50), (.74, .54), (.69, .58),
                 (.665, .64), (.53, .65), (.40, .68), (.35, .74), (.27, .83), (.35, .89), (.47, .905), (.58, .885), (.665, .83), (.80, .81), (.93, .82), (.98, .86), (1.03, .96), (1.08, 1.03), (1.12, 1.085)],
    'object04': [(-1.366, 2.284), (-1.366, 2.253), (-1.433, 2.192), (-1.470, 2.138), (-1.604, 2.119), (-1.616, 2.034), (-1.630, 1.949), (-1.647, 1.84), (-1.690, 1.949),
                 (-1.750, 2.040), (-1.763, 2.095), (-1.805, 2.113), (-1.763, 2.150), (-1.744, 2.192), (-1.567, 2.229), (-1.506, 2.266)],
}
# The two columns behind the fallen band. Each lies between two circles, and has dark fields between (low, high).
MIDDLE, INNER = (1.187, 1.400, 1.93), (1.215, 1.450, 1.94)
COLUMNS = {
    'mesh01': (door.LEFT_EDGE, MIDDLE, .046, [(-.01, .24), (.37, .90), (.99, 1.31), (1.52, 2.26), (2.36, 2.76)]),
    'mesh02': (INNER, door.RIGHT_EDGE, .060, [(-.03, .20), (.33, .85), (.95, 1.25), (1.49, 2.22), (2.33, 2.74)]),
}
MORE_SOOT = {'object01': [], 'object04': [(-1.30, 1.56, .30), (-1.36, 1.15, .26)]}      # Round the orange screen.
SHOTS = {'object01': [(.875, .945, .047), (.945, .525, .047), (.855, .435, .045)], 'object04': []}
BRACKETS = {'object01': [(.385, .665, .845), (.520, .640, .870)], 'object04': []}       # Pale brackets over the pipes, as their place and their two ends.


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


def shot(x0, z0, r):
    """A round hole of a blaster bolt. The metal round it burst open, and its bright inside shows."""
    def f(x, z):
        turn = np.arctan2(z - z0, x - x0)
        ragged = .010 * np.sin(7 * turn + 40 * x0) + .008 * np.sin(13 * turn + 9 * z0) + .004 * np.sin(29 * turn)
        far = np.hypot(x - x0, z - z0) - r
        return far - np.clip(far / .034, 0, 1) * (.034 + ragged)
    return Shape(f, [(0, 0, door.BEIGE), (.0005, .003, SILVER), (.004, .009, SILVER), (.010, -.012, CHAR), (.018, -.052, DARK)])


def shards(name):
    """Torn strips of metal along the edge of a hole. The lower edge has the most, and copper shows there."""
    at, rng, out = np.array(HOLES[name], float), np.random.default_rng(int(abs(at_sum(name)) * 100)), []
    ends = np.roll(at, -1, 0)
    turn = np.sign(((ends[:, 0] - at[:, 0]) * (ends[:, 1] + at[:, 1])).sum())      # Which side of the outline is the inside.
    for a, b in zip(at, ends):
        long = np.linalg.norm(b - a)
        inward = turn * np.array([b[1] - a[1], a[0] - b[0]]) / long
        low = inward[1] > .3
        for s in np.arange(.3, 1, .55) if long < .05 else np.arange(rng.uniform(.0, .02), long, .030 if low else .050) / long:
            wide, deep = rng.uniform(.010, .020), rng.uniform(.015, .046 if low else .026)
            foot, along = a + (b - a) * s - inward * .006, (b - a) / long
            tip = foot + inward * deep + along * rng.uniform(-.014, .014)
            corners = np.array([[*(foot - along * wide), .004], [*(foot + along * wide), .004], [*tip, rng.uniform(-.018, .016)]])[:, [0, 2, 1]]
            n = np.cross(corners[1] - corners[0], corners[2] - corners[0])
            n /= np.linalg.norm(n)
            n = n if n[1] > 0 else -n
            colour = rng.choice([COPPER, COPPER, BARE, SILVER] if low else [BARE, SILVER, CHAR])
            for way in (-1, 1):
                out.append(door.turned(colour, corners, np.tile(n, (3, 1)), corners[:, [0, 2]] / .5, np.array([[0, 1, 2], [0, 2, 1]]), way))
    return out


def at_sum(name):
    """A number of its own for each hole, so that the holes differ."""
    return np.sum(HOLES[name])


def leaves():
    """The leaves of the whole door, with the holes."""
    out = door.leaves()
    for name, points in HOLES.items():
        outline, face, shapes, strip = out[name]
        shapes = shapes + [hole(torn(points), .014, .058)]
        shapes += [shot(x, z, r) for x, z, r in SHOTS[name]]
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
        radius, tilt = rng.choice([.007, .010, .014, .019]), rng.uniform(-.03, .03)
        x = np.linspace(x0 - .02, x1 + .02, 60)
        on = x[inside(x, z + tilt * (x - x0)) < .02]
        if len(on) > 3:
            a, b = on.min() - .02, on.max() + .02
            paint_name, runs = rng.choice([door.METAL, 'rs_iron', FRAME, FRAME]), [(a, b, radius)]
            if b - a > .25 and rng.random() < .45:                               # A shot tore this pipe in two.
                torn_at, gap = rng.uniform(a + .08, b - .08), rng.uniform(.015, .05)
                runs = [(a, torn_at - gap, radius), (torn_at + gap, b, radius)]
            runs += [(x - .007, x + .007, radius * 1.35) for x in rng.uniform(a, b, int((b - a) / .16))]        # The clamps.
            for way in (-1, 1):
                for x2, x3, r in runs:
                    line = [(x, way * .036, z + tilt * (x - x0)) for x in (x2, x2 + .001, x3 - .001, x3)]
                    mesh = tube(line, [r * .3, r, r, r * .3], 0, 10).mesh(0, None)
                    out.append(dict(texture=paint_name, positions=mesh['points'], normals=mesh['normals'], uv=mesh['uv'], indices=mesh['faces'], lightmap=None))
        z += 2 * radius + rng.uniform(.004, .020)
    for x, low, high in BRACKETS[name]:
        for way in (-1, 1):
            mesh = tube([(x, way * .026, low), (x, way * .026, high)], .008, 0, 8).mesh(0, None)
            out.append(dict(texture=SILVER, positions=mesh['points'], normals=mesh['normals'], uv=mesh['uv'], indices=mesh['faces'], lightmap=None))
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
            parts = parts + pipes(name) + shards(name) + soot(name, height)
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
    paint.enamel(folder, COPPER, (.56, .36, .23), 104, stains=.9, rough=.55)
    paint.enamel(folder, SILVER, (.74, .75, .77), 105, stains=.7, rough=.45)
    paint.enamel(folder, FRAME, (.47, .495, .49), 101, stains=.6)
    for name, light in LIGHTER.items():
        for path in list(folder.glob(f'{name}.*')) + list(folder.glob(f'{name}_*')):
            picture = paint.read(path)
            if path.stem == name:
                picture[..., :3] *= 1.24
            paint.tga(folder / path.name.replace(name, light), picture)
    paint.enamel(folder, PIT, (.21, .22, .215), 102, stains=.5)
    side = 512
    y, x = np.meshgrid(*[(np.arange(side) + .5) / side * 2 - 1] * 2, indexing='ij')
    turn, far = np.arctan2(y, x), np.hypot(x, y)
    rays = .5 + .5 * sum(w * np.sin(k * turn + s) for w, k, s in ((.45, 7, .3), (.30, 13, 1.7), (.25, 29, .9)))
    dark = np.clip(1 - far / (.62 + .36 * rays), 0, 1) ** 1.3 * (.75 + .5 * paint.noise(side, 14, 99))
    rng = np.random.default_rng(106)                                             # Thin scratches run away from the hole on all sides.
    for a, first, last, k in zip(rng.uniform(-np.pi, np.pi, 110), rng.uniform(.15, .55, 110), rng.uniform(.62, .98, 110), rng.uniform(.25, .8, 110)):
        off = abs((turn - a + np.pi) % (2 * np.pi) - np.pi) * far
        dark = np.maximum(dark, k * np.clip(1 - off / .006, 0, 1) * np.clip((far - first) / .05, 0, 1) * np.clip((last - far) / .25, 0, 1))
    paint.tga(f'{folder}/{SOOT}.tga', np.concatenate([np.full((side, side, 3), .02), np.clip(.8 * dark, 0, .66)[..., None]], -1))
    haze = np.clip(1 - far, 0, 1) ** 1.5 * (.25 + 1.1 * paint.noise(side, 9, 103))
    paint.tga(f'{folder}/{HAZE}.tga', np.concatenate([np.full((side, side, 3), .02), np.clip(.55 * haze, 0, .5)[..., None]], -1))
    for name in (SOOT, HAZE):
        with open(f'{folder}/{name}.txi', 'w') as f:
            f.write('decal 1\n')
