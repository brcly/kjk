"""The wreckage that blocks the two broken ends of the crossing.

The original closes both ends with one flat black sheet behind the smoke. Here parts of the ship have come down in front of it:
wall covers, crumpled hull sheets, girders, pipes and a broken lamp. `wreckage_sim.py` drops the loose parts on a heap and
writes the place where each one comes to rest to `wreckage.json`. All of it lies where the player cannot walk.

    python3 wreckage.py <colliders.json>      writes the shapes that the simulation needs

The frame of an end is (across, away from the end wall, up). Lengths are metres.
"""
import json
import sys
from pathlib import Path

import numpy as np

if __name__ == '__main__':
    sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
import corridor  # noqa: E402
from corridor import PLAIN  # noqa: E402
from quarters import DARK, HULL, SHADE, STEEL  # noqa: E402
from relief import tube  # noqa: E402

DECK = -1.262
FILE = Path(__file__).resolve().with_suffix('.json')
# The height of the heap over the way from the end wall, and how far the ceiling has come down there.
ENDS = {
    'south': dict(seed=11, heap=[(0, 1.50), (.8, 1.05), (1.7, .45), (2.7, -.45), (3.6, -1.12), (4.1, -1.40)], roof=[(0, 1.36), (1.06, 1.45), (2.34, 1.64)]),
    'east': dict(seed=23, heap=[(0, 1.10), (.8, .62), (1.7, .10), (2.6, -.60), (3.5, -1.15), (4.0, -1.40)], roof=[(0, .74), (1.07, 1.05), (2.34, 1.64)]),
}
# The girders that hang from the ceiling, as their two ends.
GIRDERS = {
    'south': [((-1.75, .55, 1.62), (.05, 3.55, -1.10)), ((2.05, .45, 1.58), (1.30, 2.95, -.62)), ((-3.30, .50, 1.10), (-2.35, 3.05, -.80))],
    'east': [((1.55, .75, 1.45), (-.35, 3.45, -1.10)), ((-1.95, .60, 1.35), (-1.70, 2.85, -.72)), ((3.20, .55, .90), (2.45, 2.75, -.78))],
}
# The broken piece of the ceiling's line of light. Its upper half still burns.
LAMP = {'south': ((1.22, 1.70, 1.42), (.42, 2.95, -.25)), 'east': ((-1.22, 1.75, 1.30), (-.30, 2.90, -.35))}


def turned(part, turn, shift):
    return part | dict(positions=part['positions'] @ turn.T + shift, normals=part['normals'] @ turn.T)


def along(one, other, roll=0.0):
    """The turn that lays the Y axis of a part from one point to the other."""
    y = np.subtract(other, one) / np.linalg.norm(np.subtract(other, one))
    x = np.cross(y, [0, 0, 1.0])
    x /= np.linalg.norm(x)
    z = np.cross(x, y)
    return np.stack([x * np.cos(roll) + z * np.sin(roll), y, z * np.cos(roll) - x * np.sin(roll)], 1)


def bar(texture, box, line, lit=True):
    """A straight-edged bar of the section `box` (x0, x1, z0, z1) that follows a bent line of (x, y, z)."""
    x0, x1, z0, z1 = box
    line = np.asarray(line, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    ring = np.array([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
    points, normals, uv, faces = [], [], [], []

    def quad(q, n, t):
        q, t = np.asarray(q), np.asarray(t)
        if np.cross(q[1] - q[0], q[2] - q[0]) @ n < 0:
            q, t = q[::-1], t[::-1]
        k = len(points)
        points.extend(q), normals.extend([n] * 4), uv.extend(t), faces.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])

    for k in range(4):
        a, b = ring[k], ring[(k + 1) % 4]
        n = np.array([(b - a)[1], 0, -(b - a)[0]]) / np.linalg.norm(b - a)
        wide = np.linalg.norm(b - a)
        for i in range(len(line) - 1):
            q = [line[j] + [c[0], 0, c[1]] for c, j in ((a, i), (b, i), (b, i + 1), (a, i + 1))]
            quad(q, n, [(0, s[i]), (wide, s[i]), (wide, s[i + 1]), (0, s[i + 1])])
    for j, way in ((0, -1.0), (-1, 1.0)):
        quad([line[j] + [c[0], 0, c[1]] for c in ring], np.array([0, way, 0]), ring)
    return dict(texture=texture, lightmap=lit, positions=np.array(points), normals=np.array(normals), uv=np.array(uv), indices=np.array(faces))


def bent(rng, long, by, steps=9):
    """A line along Y with one kink, where a girder gave way."""
    y = np.linspace(-long / 2, long / 2, steps)
    kink, turn = rng.uniform(-.25, .25) * long, rng.uniform(0, 2 * np.pi)
    off = by * long * (np.sqrt((y - kink) ** 2 + .004) - .5 * abs(y).max())
    return np.stack([off * np.cos(turn), y, off * np.sin(turn)], 1)


def girder(rng, long, size=.10, by=.10):
    """An I-shaped girder with cross plates."""
    line, thin = bent(rng, long, by), .011
    skin = str(rng.choice(['rs_iron', 'rs_shaded', PLAIN], p=[.45, .35, .20]))
    out = [bar(skin, (-size, size, z - thin, z + thin), line) for z in (-size, size)] + [bar('rs_iron', (-thin, thin, -size + thin, size - thin), line)]
    for y in np.arange(-long / 2 + .18, long / 2 - .1, .36):
        at = np.stack([np.interp([y - .006, y + .006], line[:, 1], line[:, k]) for k in range(3)], 1)
        out.append(bar('rs_iron', (-size * .92, size * .92, -size + thin, size - thin), at))
    return out


def box_beam(rng, long):
    """A closed beam with a raised band, like the frames of the ceiling."""
    wide, high = rng.uniform(.10, .17), rng.uniform(.06, .10)
    line = bent(rng, long, .05)
    skin = str(rng.choice([PLAIN, 'rs_shaded', 'rs_redplate'], p=[.50, .25, .25]))
    return [bar(skin, (-wide, wide, -high, high), line), bar('rs_iron', (-wide * .35, wide * .35, -high - .012, high + .012), line * [1, 1.012, 1])]


def edge(rng, n, rough):
    """The run of a torn edge: long teeth with small ones between them."""
    x = np.linspace(0, 1, n)
    teeth = np.interp(x, np.linspace(0, 1, 7), rng.uniform(0, 1, 7)) + .35 * rng.uniform(0, 1, n)
    return rough * teeth


def sheet(rng, wide, long, thick=.022, front=None, back='rs_iron', bend=1.0, step=.055):
    """A crumpled plate. Two of its edges are torn. `step` is the distance between its points."""
    nx, ny = max(7, round(wide / step)), max(7, round(long / step))
    u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny), indexing='ij')
    rough = [.16 * min(wide, long) if torn else .004 for torn in rng.permutation([1, 1, 0, 0])]
    x = (-wide / 2 + edge(rng, ny, rough[0])) * (1 - u) + (wide / 2 - edge(rng, ny, rough[1])) * u
    y = (-long / 2 + edge(rng, nx, rough[2]))[:, None] * (1 - v) + (long / 2 - edge(rng, nx, rough[3]))[:, None] * v
    z, size = np.zeros_like(x), max(wide, long)
    for _ in range(rng.integers(2, 4)):                                   # The folds.
        turn, at = rng.uniform(0, np.pi), rng.uniform(-.3, .3) * size
        d = x * np.cos(turn) + y * np.sin(turn) - at
        z += rng.choice([-1, 1]) * rng.uniform(.10, .34) * bend * np.sqrt(d ** 2 + .0006)
    for _ in range(4):                                                    # The dents.
        d2 = (x - rng.uniform(-.5, .5) * wide) ** 2 + (y - rng.uniform(-.5, .5) * long) ** 2
        z += rng.uniform(-.05, .05) * np.exp(-d2 / rng.uniform(.004, .03))
    z -= z.mean()
    top = np.stack([x, y, z], -1)
    n = np.cross(np.gradient(top, axis=0), np.gradient(top, axis=1))
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    low = top - n * thick
    k = (np.arange(nx - 1)[:, None] * ny + np.arange(ny - 1)).reshape(-1)
    faces = np.concatenate([np.stack([k, k + ny, k + ny + 1], 1), np.stack([k, k + ny + 1, k + 1], 1)])
    flat, shift = np.stack([x, y], -1).reshape(-1, 2), rng.uniform(0, 4, 2)
    part = lambda texture, p, n, f, t: dict(texture=texture, lightmap=True, positions=p.reshape(-1, 3), normals=n.reshape(-1, 3), uv=t, indices=f)
    front = front or str(rng.choice([PLAIN, 'rs_redplate', 'rs_shaded', 'rs_iron'], p=[.30, .18, .32, .20]))
    out = [part(front, top, n, faces, flat + shift), part(back, low, -n, faces[:, ::-1], flat + shift)]
    around = [(np.arange(nx), 0 * np.arange(nx)), (np.full(ny, nx - 1), np.arange(ny)), (np.arange(nx)[::-1], np.full(nx, ny - 1)), (np.zeros(ny, int), np.arange(ny)[::-1])]
    for i, j in around:                                                   # The bare metal of the edges.
        a, b = top[i, j], low[i, j]
        m = np.cross(np.gradient(a, axis=0), n[i, j])
        m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
        c = len(i)
        f = np.concatenate([np.stack([np.arange(c - 1), np.arange(c - 1) + c, np.arange(1, c) + c], 1), np.stack([np.arange(c - 1), np.arange(1, c) + c, np.arange(1, c)], 1)])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]
        out.append(part('h2_alloy', np.stack([a, b]), np.stack([m, m]), f, np.concatenate([np.stack([s, 0 * s], 1), np.stack([s, 0 * s + thick], 1)])))
    i, j = (np.linspace(0, n - 1, max(3, round(size / .22)) if n > 8 else 3).astype(int) for n, size in ((nx, wide), (ny, long)))
    tiles = [np.concatenate([side[np.ix_([a, b], [c, d])].reshape(-1, 3) for side in (top, low)]) for a, b in zip(i, i[1:]) for c, d in zip(j, j[1:])]
    return out, tiles


def conduit(rng, long, radius):
    """A torn pipe. One end is squeezed flat, and a dark inside shows at the other."""
    y = np.linspace(-long / 2, long / 2, 15)
    turn, kink = rng.uniform(0, 2 * np.pi), rng.uniform(-.3, .3) * long
    off = rng.uniform(.15, .6) * (np.sqrt((y - kink) ** 2 + .01) - .25 * long)
    line = np.stack([off * np.cos(turn), y, off * np.sin(turn)], 1)
    round_ = np.full(15, radius)
    round_[0] = radius * .35
    round_[1] = radius * .8
    kind = int(rng.choice([SHADE, DARK, STEEL], p=[.45, .35, .20]))
    out = [tube(line, round_, kind, 14), tube(line[-2:] - [0, .002, 0], radius * .86, DARK, 14)]
    for at in rng.uniform(.2, .8, max(1, round(long / .9))):              # The sleeves.
        p = np.stack([np.interp(at * long - long / 2 + np.array([-.05, -.045, .045, .05]), y, line[:, k]) for k in range(3)], 1)
        out.append(tube(p, [radius, radius * 1.2, radius * 1.2, radius], DARK, 14))
    cap = line[-1] + [0, -.10, 0]
    ring = np.linspace(0, 2 * np.pi, 13)[:-1]
    disc = np.stack([cap[0] + radius * .9 * np.cos(ring), np.full(12, cap[1]), cap[2] + radius * .9 * np.sin(ring)], 1)
    part = dict(texture='rs_iron', lightmap=True, positions=disc, normals=np.tile([0, 1.0, 0], (12, 1)), uv=disc[:, [0, 2]], indices=np.array([(0, i + 1, i) for i in range(1, 11)]))
    return out, [part], line


def pieces(end):
    """The loose parts of one end in the order in which they fall. Each is (flat parts, round shapes, the solid tiles for the simulation, weight)."""
    import crossing
    rng, out = np.random.default_rng(ENDS[end]['seed']), []

    def flat(parts, weight):
        out.append((parts, [], [np.concatenate([p['positions'] for p in parts])], weight))

    def plate(*size, **more):
        parts, tiles = sheet(rng, *size, **more)
        out.append((parts, [], tiles, size[0] * size[1] * 20))

    def cover():
        shapes, turn, shift = corridor.cover(corridor.BOXES, *crossing.LOOSE[1])
        line, wide, _, _ = corridor.lying(*crossing.LOOSE[1])
        q = line.q[np.linspace(0, len(line.q) - 1, 6).astype(int)]
        back = q - line.inside[np.linspace(0, len(line.q) - 1, 6).astype(int)] * .13
        tiles = [np.array([(p[0], a, p[1]) for a in (-wide / 2, wide / 2) for p in (q[k], q[k + 1], back[k], back[k + 1])]) for k in range(5)]
        middle = np.concatenate(tiles).mean(0)
        out.append(([], [(shapes, middle)], [tile - middle for tile in tiles], 30))

    def pipe(long, radius):
        shapes, parts, line = conduit(rng, long, radius)
        out.append((parts, [(shapes, np.zeros(3))], [np.concatenate([line[k:k + 5] + [a * radius, 0, b * radius] for a in (-1, 1) for b in (-1, 1)]) for k in (0, 4, 8, 10)], long * radius * 90))

    order = [cover] * 7 + [lambda: plate(rng.uniform(.6, 1.0), rng.uniform(.8, 1.4), thick=.03)] * 12 + [lambda: flat(girder(rng, rng.uniform(1.1, 2.3)), 40)] * 6
    order += [lambda: flat(box_beam(rng, rng.uniform(.8, 1.9)), 30)] * 6 + [lambda: pipe(rng.uniform(.9, 2.1), rng.uniform(.035, .10))] * 9
    small = [lambda: plate(rng.uniform(.22, .60), rng.uniform(.25, .70), bend=1.5)] * 40 + [lambda: flat(box_beam(rng, rng.uniform(.25, .5)), 6)] * 7
    small += [lambda: flat(girder(rng, rng.uniform(.3, .6), .06), 6)] * 5 + [lambda: pipe(rng.uniform(.25, .6), rng.uniform(.02, .05))] * 8
    for one in [order[i] for i in rng.permutation(len(order))] + [small[i] for i in rng.permutation(len(small))]:
        one()
    return out


def height(end, across, s):
    """The heap under the loose parts."""
    lumps = .10 * np.sin(2.1 * across + 1.3 * s) + .09 * np.sin(3.7 * across - 2.2 * s + 1) + .05 * np.sin(7.3 * across + 5.1 * s)
    low = np.interp(s, *np.array(ENDS[end]['heap']).T)
    return low + lumps * np.clip((low + 1.4) / .8, 0, 1) - .035 * np.abs(across) ** 2 * np.clip(s, 0, 1)


def heap(end):
    a, s = np.meshgrid(np.linspace(-5.0, 5.0, 84), np.linspace(-.05, 4.2, 40), indexing='ij')
    p = np.stack([a, s, height(end, a, s)], -1)
    n = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    k = (np.arange(83)[:, None] * 40 + np.arange(39)).reshape(-1)
    f = np.concatenate([np.stack([k, k + 40, k + 41], 1), np.stack([k, k + 41, k + 1], 1)])
    return dict(texture='rs_iron', lightmap=True, positions=p.reshape(-1, 3), normals=n.reshape(-1, 3), uv=np.stack([a, s], -1).reshape(-1, 2), indices=f)


def buried(end):
    """Plates that lie half in the heap and cover it, dark towards the end wall."""
    rng, out = np.random.default_rng(ENDS[end]['seed'] + 2), []
    for s0 in np.arange(.15, 3.3, .52):
        for a0 in np.arange(-3.9, 4.0, .98):
            a, s = a0 + rng.uniform(-.35, .35), s0 + rng.uniform(-.2, .2)
            e = .05
            n = np.array([height(end, a - e, s) - height(end, a + e, s), height(end, a, s - e) - height(end, a, s + e), 2 * e]) + rng.normal(0, .034, 3)
            n /= np.linalg.norm(n)
            way = np.cross(n, [np.cos(t := rng.uniform(0, np.pi)), np.sin(t), 0])
            way /= np.linalg.norm(way)
            front = str(rng.choice([PLAIN, 'rs_redplate', 'rs_shaded', 'rs_iron'], p=[.34, .12, .32, .22]))
            parts, _ = sheet(rng, rng.uniform(.75, 1.25), rng.uniform(.8, 1.4), .025, front, bend=.8, step=.085)
            out += [turned(p, np.stack([way, np.cross(n, way), n], 1), np.array([a, s, height(end, a, s) + .035])) for p in parts[:1] + parts[2:]]          # Nobody sees their backs.
    return out


def fixed(end):
    """What hangs from the ceiling: girders, a torn plate, the broken lamp and cables. The loose parts fall against the girders."""
    rng, parts, shapes = np.random.default_rng(ENDS[end]['seed'] + 1), [], []
    for one, other in GIRDERS[end]:
        long = np.linalg.norm(np.subtract(other, one))
        parts += [turned(p, along(one, other, rng.uniform(-.5, .5)), np.add(one, other) / 2) for p in girder(rng, long + .2, .12, .05)]
    roof = lambda s: np.interp(s, *np.array(ENDS[end]['roof']).T)
    for a, s, wide in ((-.55, 1.75, 1.0), (.70, 1.35, .8)):               # The red plates of the ceiling hang by one edge.
        plate, _ = sheet(rng, wide, 1.15, .02, 'rs_redplate')
        turn = along((0, 0, 0), (rng.uniform(-.15, .15), .62, -.78))
        parts += [turned(p, turn, np.array([a, s + .33, roof(s) - .38])) for p in plate]
    one, other = map(np.array, LAMP[end])
    turn, long, middle = along(one, other), np.linalg.norm(other - one), (one + other) / 2
    line = lambda a, b: [(0, a * long, 0), (0, b * long, 0)]
    lamp = [bar(PLAIN, (-.13, .13, -.06, .02), line(-.5, .5)), bar('rs_iron', (-.10, -.082, .02, .036), line(-.5, .5)), bar('rs_iron', (.082, .10, .02, .036), line(-.5, .5)),
            bar('h2_cove', (-.08, .08, .015, .030), line(-.49, .02), lit=False), bar('rs_dim', (-.08, .08, .015, .028), line(.03, .46), lit=False)]
    for p in lamp[3:]:
        p['uv'] = np.stack([p['uv'][:, 0] / .16, p['uv'][:, 1] % 1], 1)
    parts += [turned(p, turn, middle) for p in lamp]
    for k in range(9):                                                    # The cables.
        a, s = rng.uniform(-1.05, 1.05), rng.uniform(1.0, 3.3)
        t, deep = np.linspace(0, 1, 26), rng.uniform(.5, 1.5)
        sway = rng.normal(0, .16, 2)
        if k % 3:
            p = np.stack([a + sway[0] * t ** 2 + .03 * np.sin(9 * t + k), s + sway[1] * t ** 2, roof(s) + .30 - deep * t], 1)
        else:                                                            # Some hang in a loop.
            far = rng.uniform(.5, 1.1)
            p = np.stack([a + (np.clip(a + far, -1.1, 1.1) - a) * t, s + sway[1] * t, roof(s) + .30 - deep * 4 * t * (1 - t)], 1)
        shapes.append(tube(p, rng.uniform(.009, .019), DARK, 8))
    return parts, shapes


def build(end):
    """All parts of one end in its own frame: the flat ones, and the round ones with the way to their place."""
    parts, shapes = fixed(end)
    parts, groups, places = [heap(end)] + buried(end) + parts, [(shapes, np.eye(3), np.zeros(3))], json.loads(FILE.read_text())[end]
    for (flat, round_, *_), place in zip(pieces(end), places, strict=True):
        if place is None:                                                 # It did not come to rest inside the corridor.
            continue
        turn, shift = np.array(place[0]), np.array(place[1])
        parts += [turned(p, turn, shift) for p in flat]
        groups += [(shapes, turn, shift - turn @ middle) for shapes, middle in round_]
    return [p | dict(sheet='_wreck') if p['lightmap'] else p for p in parts], groups          # A light texture of their own.


def colliders():
    """What the simulation needs: the loose parts, the heap, the walls and the girders."""
    out = {}
    for end in ENDS:
        across, far = np.linspace(-5, 5, 21), np.linspace(-.05, 4.2, 12)
        still = [[(a, s, z) for a in one for s in two for z in (height(end, a, s) + .06, -3.0)] for one in zip(across, across[1:]) for two in zip(far, far[1:])]
        for one, other in GIRDERS[end]:
            turn, half = along(one, other), np.linalg.norm(np.subtract(other, one)) / 2
            still.append([(turn @ [a, b, c] + np.add(one, other) / 2) for a in (-.12, .12) for b in (-half, half) for c in (-.12, .12)])
        out[end] = dict(loose=[dict(tiles=[t.round(4).tolist() for t in tiles], weight=float(w)) for _, _, tiles, w in pieces(end)],
                        still=np.round(still, 4).tolist(), roof=ENDS[end]['roof'], wall=[(2.62, DECK), (2.65, -1.06)] + corridor.LOWER[1:] + corridor.STRIP[1:])
    return out


def light(end, white):
    """The burning half of the broken lamp, as (place, colour, radius, aim) in the frame of the end."""
    one, other = map(np.array, LAMP[end])
    turn = along(one, other)
    return [(one + (other - one) * .26 + turn[:, 2] * .10, white * (.85 if end == 'south' else .55), 4.2, turn[:, 2])]


if __name__ == '__main__':
    Path(sys.argv[1]).write_text(json.dumps(colliders()))
