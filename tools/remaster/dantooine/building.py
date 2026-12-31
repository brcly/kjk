"""Builds what people built in the outdoor areas: the Enclave's outside, the estates, the bridges, the terraces and the old ruins.

The original paints stone blocks, slats, louvres and lamps on flat faces. This builder cuts the faces along those
painted lines and gives each line its real depth, so everything stays where the original has it.
"""
import hashlib
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import room_file
import works

HERE = Path(__file__).resolve().parent
BEVEL = {'lda_wall02': .035, 'lda_wall01': .018, 'lda_unwal05': .03, 'lza_wall04': .02, 'lda_stone02': .02, 'lda_riverbed01': .035, 'lts_unwal07': .03, 'lts_unwal02': .03, 'lda_rock07': .05, 'lda_rock08': .05, 'lda_freightl01': .022}
PICTURES = {*BEVEL, 'lda_trim01', 'lda_grate01', 'lza_lit01', 'lda_flr01', 'lda_flr02', 'lda_ivy01', 'lda_lite01', 'lda_window01', 'lda_bush03', 'lda_freightl01'}
GLOW = {'dan_lamp', 'dan_window'}
STONES = ['dan_red_a', 'dan_red_b', 'dan_red_c']


def halving(levels):
    """The levels in an order that always takes the middle of what is left. Cuts in this order leave few triangles."""
    levels, out, rest = sorted(set(np.round(levels, 6))), [], []
    rest.append((0, len(levels)))
    while rest:
        a, b = rest.pop(0)
        if a < b:
            m = (a + b) // 2
            out.append(levels[m])
            rest += [(a, m), (m + 1, b)]
    return out


def cut(corners, owner, value, levels):
    """Splits the triangles where `value(corners)` passes each level."""
    for level in halving(levels):
        d = value(corners) - level
        d = np.where(abs(d) < 1e-5, 0, d)
        cross = (d.min(1) < 0) & (d.max(1) > 0)
        if not cross.any():
            continue
        c, d, o = corners[cross], d[cross], owner[cross]
        # Turn each triangle so that its first corner is alone on one side, or lies on the line.
        sign = np.sign(d)
        alone = np.where((sign == 0).any(1), (sign == 0).argmax(1), np.where((sign > 0).sum(1) == 1, sign.argmax(1), sign.argmin(1)))
        turn = (alone[:, None] + np.arange(3)) % 3
        c, d = np.take_along_axis(c, turn[..., None], 1), np.take_along_axis(d, turn, 1)
        on = d[:, 0] == 0
        between = lambda i, j: c[:, i] + (c[:, j] - c[:, i]) * (d[:, i] / np.where(d[:, i] == d[:, j], 1, d[:, i] - d[:, j]))[:, None]
        new, who = [corners[~cross]], [owner[~cross]]
        m = between(1, 2)
        for tri in ((c[:, 0], c[:, 1], m), (c[:, 0], m, c[:, 2])):
            new.append(np.stack(tri, 1)[on]); who.append(o[on])
        p, q = between(0, 1), between(0, 2)
        for tri in ((c[:, 0], p, q), (p, c[:, 1], c[:, 2]), (p, c[:, 2], q)):
            new.append(np.stack(tri, 1)[~on]); who.append(o[~on])
        corners, owner = np.concatenate(new), np.concatenate(who)
    return corners, owner


def flat_normals(corners):
    n = np.cross(corners[:, 1, :3] - corners[:, 0, :3], corners[:, 2, :3] - corners[:, 0, :3])
    size = np.linalg.norm(n, axis=1)
    return n / np.maximum(size, 1e-12)[:, None], size / 2


def push(corners, owner, height):
    """Moves each corner by `height` along the direction in which all faces at its place move equally far."""
    normal, area = flat_normals(corners)
    _, place = np.unique(np.c_[np.repeat(owner, 3), np.round(corners[..., :3].reshape(-1, 3) / .002)].astype(np.int64), axis=0, return_inverse=True)
    place = place.reshape(-1)
    n, weight = np.repeat(normal, 3, 0), np.repeat(np.sqrt(area), 3) + 1e-9
    total = np.stack([np.bincount(place, n[:, k] * weight) for k in range(3)], 1)
    way = total / np.maximum(np.linalg.norm(total, axis=1), 1e-9)[:, None]
    count = np.maximum(np.bincount(place), 1)
    h = np.bincount(place, height.reshape(-1)) / count
    lean = np.bincount(place, np.einsum('ij,ij->i', n, way[place]) * weight) / np.bincount(place, weight)
    out = corners.copy()
    out[..., :3] += ((way * (h / np.clip(lean, .6, 1))[:, None])[place]).reshape(-1, 3, 3)
    return out


def smooth_normals(corners, degrees=36):
    """Corner normals. Faces that meet at a small angle share one, and large faces count more."""
    normal, area = flat_normals(corners)
    _, place = np.unique(np.round(corners[..., :3].reshape(-1, 3) / .001).astype(np.int64), axis=0, return_inverse=True)
    place, face = place.reshape(-1), np.repeat(np.arange(len(corners)), 3)
    order = np.argsort(place, kind='stable')
    start = np.r_[0, np.cumsum(np.bincount(place))]
    out, limit = np.zeros((len(face), 3)), np.cos(np.radians(degrees))
    size = np.diff(start)
    for k in range(int(size.max())):             # Each corner looks at the k-th face at its place.
        has = size[place] > k
        other = face[order[start[place[has]] + k]]
        near = np.einsum('ij,ij->i', normal[face[has]], normal[other]) > limit
        out[np.nonzero(has)[0]] += normal[other] * (area[other] * near)[:, None]
    return (out / np.maximum(np.linalg.norm(out, axis=1), 1e-12)[:, None]).reshape(-1, 3, 3)


def metres(corners, normal):
    """Picture places in metres. Upright faces run along their own level line, and flat faces lie on x and y."""
    level = abs(normal[:, 2]) > .8
    along = np.stack([-normal[:, 1], normal[:, 0]], 1)
    along /= np.maximum(np.linalg.norm(along, axis=1), 1e-6)[:, None]
    along = np.round(along * 40) / 40
    p = corners[..., :3]
    rise = np.maximum(np.sqrt(1 - normal[:, 2] ** 2), .3)[:, None]
    side = np.stack([np.einsum('ijk,ik->ij', p[..., :2], along), p[..., 2] / rise], -1)
    return np.where(level[:, None, None], p[..., :2], side)


def whole(low, high):
    return np.arange(np.floor(low), np.ceil(high) + 1)


def trimmed(c, o):
    """The terrace walls. Blocks of red stone lie above five wooden slats."""
    v = lambda x: x[..., 4]
    turns = whole(c[..., 4].min(), c[..., 4].max())
    step = .048
    slat = [(0, -.012), (.07, 0), (.60, 0), (.68, -.012), (.70, -.060), (.97, -.060)]
    marks = [(.50 + step * (k + a), h) for k in range(5) for a, h in slat] + [(.74, -.012), (.752, 0)]
    c, o = cut(c, o, v, [t + m for t in turns for m, _ in marks])
    middle = c[..., 4].mean(1) % 1
    stone = middle > .752
    joints = [x + d for x in np.arange(np.floor(c[..., 3].min() * 4), np.ceil(c[..., 3].max() * 4) + 1) / 4 for d in (-.0075, -.0045, .0045, .0075)]
    a, b = cut(c[stone], o[stone], lambda x: x[..., 3], joints)
    c, o = np.concatenate([a, c[~stone]]), np.concatenate([b, o[~stone]])
    middle = c[..., 4].mean(1) % 1
    stone, wood = middle > .752, (middle > .5) & (middle <= .752)
    height = np.zeros(c.shape[:2])
    near = abs((c[..., 3] * 4 + .5) % 1 - .5) / 4
    height[stone] = np.where(near[stone] < .006, -.016, 0)
    at, high = np.array(marks).T
    height[wood] = np.interp(c[wood][..., 4] - np.floor(c[wood][..., 4].mean(1))[:, None], at, high)
    deep = wood & (height.mean(1) < -.055)
    block = np.floor(c[..., 3].mean(1) * 4).astype(int) * 7 + o * 5
    # Below its middle the picture has a lamp and pipes. The original shows them on small plates that hold a lamp.
    paint = np.where(stone, np.take(STONES, block % 3), np.where(deep, 'dan_vent', np.where(wood, 'dan_slat', 'dan_trim')))
    return c, o, height, paint.astype(object)


def louvred(c, o):
    """Metal louvres that lean outward, with dark gaps between them. The picture has six in its height."""
    turns = whole(c[..., 4].min() * 6, c[..., 4].max() * 6) / 6
    slat = [(0, 0), (.62, -.10), (.70, -.11), (.72, -.24), (.96, -.24)]
    c, o = cut(c, o, lambda x: x[..., 4], [t + a / 6 for t in turns for a, _ in slat])
    at, high = np.array(slat + [(1, 0)]).T
    middle = np.floor(c[..., 4].mean(1) * 6)[:, None]
    height = np.interp(c[..., 4] * 6 - middle, at, high)
    return c, o, height, np.where(height.mean(1) < -.2, 'dan_vent', 'dan_trim').astype(object)


def lit(c, o):
    """Round lamps in a metal frame. The picture has four in its height."""
    turns = whole(c[..., 4].min() * 4, c[..., 4].max() * 4) / 4
    tube = [(.16, -.02), (.20, .0), (.32, .028), (.5, .038), (.68, .028), (.80, .0), (.84, -.02)]
    c, o = cut(c, o, lambda x: x[..., 4], [t + a / 4 for t in turns for a, _ in tube])
    at, high = np.array([(0, -.02)] + tube + [(1, -.02)]).T
    part = c[..., 4] * 4 - np.floor(c[..., 4].mean(1) * 4)[:, None]
    middle = part.mean(1)
    return c, o, np.interp(part, at, high), np.where((middle > .2) & (middle < .8), 'dan_lamp', 'dan_trim').astype(object)


def niched(c, o):
    """The round towers of the estates. Tall niches with a dark slot at their top go round them."""
    turns = whole(c[..., 4].min(), c[..., 4].max())
    c, o = cut(c, o, lambda x: x[..., 4], [t + a for t in turns for a in (.40, .415, .838, .846, .886, .894)])
    c, o = cut(c, o, lambda x: x[..., 3], [t + a for t in whole(c[..., 3].min(), c[..., 3].max()) for a in (0, .08, .16, .170, .25, .329, .339, .42, .5, .58, .665, .675, .75, .832, .842, .92)])
    u, v = c[..., 3] % 1, c[..., 4]
    middle = c.mean(1)
    mu, mv = middle[:, 3] % 1, middle[:, 4] % 1
    v = v - np.floor(middle[:, 4])[:, None]
    u = c[..., 3] - np.floor(middle[:, 3])[:, None]
    inside = ((mu > .16) & (mu < .339)) | ((mu > .665) & (mu < .842))
    left, right = np.where(mu < .5, .16, .665)[:, None], np.where(mu < .5, .339, .842)[:, None]
    side = np.clip(np.minimum(u - left, right - u) / .010, 0, 1)
    height = -.15 * side * np.clip((v - .40) / .015, 0, 1) * np.clip((.894 - v) / .008, 0, 1)
    height -= .22 * side * np.clip((v - .838) / .008, 0, 1) * np.clip((.894 - v) / .008, 0, 1)
    height = np.where((inside & (mv > .40) & (mv < .894))[:, None], height, 0)
    return c, o, height, np.where(inside & (mv > .846) & (mv < .886), 'dan_vent', 'dan_tower').astype(object)


def glazed(c, o):
    """The window bands of the estates. Each window has two panes in a deep metal frame, and light comes through its blinds."""
    c, o = cut(c, o, lambda x: x[..., 4], [t + a for t in whole(c[..., 4].min(), c[..., 4].max()) for a in (.53, .545, .945, .96)])
    c, o = cut(c, o, lambda x: x[..., 3], [t + a for t in whole(c[..., 3].min(), c[..., 3].max()) for a in (.02, .03, .478, .488, .512, .522, .97, .98)])
    middle = c.mean(1)
    u, v = c[..., 3] - np.floor(middle[:, 3])[:, None], c[..., 4] - np.floor(middle[:, 4])[:, None]
    across = np.maximum(np.clip(np.minimum(u - .02, .488 - u) / .010, 0, 1), np.clip(np.minimum(u - .512, .98 - u) / .010, 0, 1))
    depth = across * np.clip(np.minimum(v - .53, .96 - v) / .015, 0, 1)
    return c, o, -.12 * depth, np.where(depth.mean(1) > .99, 'dan_window', 'dan_trim').astype(object)


def banded(c, o):
    """Concrete with two sunken bands, where the original paints them."""
    lines = [t + a for t in whole(c[..., 4].min(), c[..., 4].max()) for a in (.170, .180, .350, .360, .675, .685, .835, .845)]
    c, o = cut(c, o, lambda x: x[..., 4], lines)
    v = c[..., 4] - np.floor(c[..., 4].mean(1))[:, None]
    deep = np.maximum(np.clip(np.minimum(v - .170, .360 - v) / .010, 0, 1), np.clip(np.minimum(v - .675, .845 - v) / .010, 0, 1))
    return c, o, -.035 * deep, np.where(deep.mean(1) > .99, 'dan_trim', 'dan_house').astype(object)


def rings(corners, owner, chosen):
    """The middle, the first corner's angle, the number of sides and the radius of each many-sided tower or ring."""
    found = {}
    for number in chosen:
        p = corners[owner == number][..., :2].reshape(-1, 2)
        if not len(p):
            continue
        middle = (p.min(0) + p.max(0)) / 2
        d = p - middle
        r, angle = np.linalg.norm(d, axis=1), np.arctan2(d[:, 1], d[:, 0])
        turns = np.sort(angle[r > r.max() * .985])
        turns = turns[np.r_[True, np.diff(turns) > .02]]
        # The corners of a tower with 12 sides also lie on a figure with 24, so the smallest figure that fits counts.
        sides = next((n for n in (12, 14, 16, 18, 20, 24) if abs(np.exp(1j * n * turns).mean()) > .97), 0)
        if sides:
            found[number] = middle, np.angle(np.exp(1j * sides * turns).mean()) / sides, sides, r.max()
    return found


def sliced(corners, owner, found, parts=4):
    """Cuts each tower like a cake, every side into equal parts, so that `rounded` has corners to move."""
    rest = ~np.isin(owner, list(found))
    out, owners = [corners[rest]], [owner[rest]]
    for number, (middle, first, sides, _) in found.items():
        a, b = corners[owner == number], owner[owner == number]
        for k in range(sides * parts // 2):
            turn = first + 2 * np.pi * k / (sides * parts)
            across = np.array([-np.sin(turn), np.cos(turn)])
            a, b = cut(a, b, lambda x: (x[..., :2] - middle) @ across, [0.])
        out.append(a), owners.append(b)
    return np.concatenate(out), np.concatenate(owners)


def rounded(corners, owner, found):
    """Makes the many-sided towers and their rings round. The corners of the original stay where they are."""
    out = corners.copy()
    for number, (middle, first, sides, wide) in found.items():
        rows = owner == number
        p = out[rows][..., :3].reshape(-1, 3)
        d = p[:, :2] - middle
        r, half = np.linalg.norm(d, axis=1), np.pi / sides
        off = (np.arctan2(d[:, 1], d[:, 0]) - first) % (2 * half) - half
        near = np.clip((r / wide - .55) / .2, 0, 1)
        p[:, :2] = middle + d * (1 + near * (np.cos(off) / np.cos(half) - 1))[:, None]
        out[rows, :, :3] = p.reshape(-1, 3, 3)
    return out


def panelled(c, o):
    """Concrete panels with a groove between them, at each whole number of the original's picture."""
    lines = [x + d for x in whole(c[..., 3].min(), c[..., 3].max()) for d in (-.012, -.007, .007, .012)]
    c, o = cut(c, o, lambda x: x[..., 3], lines)
    near = abs((c[..., 3] + .5) % 1 - .5)
    return c, o, np.where(near < .009, -.022, 0), np.full(len(c), 'dan_panel', object)


def walls(c, o, nodes):
    """The red walls of the wings. Moss covers their upper edge, and ivy hangs from it."""
    paint = np.full(len(c), 'dan_redwall', object)
    out, owners, paints = [], [], []
    for number in np.unique(o):
        part = c[o == number]
        colour = 'dan_redwall'
        if nodes[number] in ('box66', 'box59'):
            normal, area = flat_normals(part)
            roof = part[normal[:, 2] > .97].reshape(-1, 7)
            fit = np.linalg.lstsq(np.c_[roof[:, :2], np.ones(len(roof))], roof[:, 2], rcond=None)[0]
            below = lambda x: x[..., 2] - x[..., :2] @ fit[:2] - fit[2]
            part, _ = cut(part, np.zeros(len(part)), below, [-1.05])
            normal, _ = flat_normals(part)
            colour = np.where((below(part).mean(1) > -1.05) & (normal[:, 2] < .97) & (normal[:, 2] > -.5), 'dan_moss', 'dan_redwall')
        out.append(part); owners.append(np.full(len(part), number)); paints.append(np.broadcast_to(np.asarray(colour, object), len(part)))
    return np.concatenate(out), np.concatenate(owners), None, np.concatenate(paints)


def bevelled(corners, owner, widths):
    """Rounds the hard edges in Blender. Blender's last digits differ from run to run, and a bake only fits rooms that did not change.
    So the result is kept under a name made from the input, and the same input always gives the same rooms."""
    print_ = hashlib.sha256(b''.join(np.ascontiguousarray(x).tobytes() for x in (corners, owner, widths)) + (HERE / 'bevel.py').read_bytes()).hexdigest()[:20]
    kept = Path.home() / '.cache' / 'kjk-remaster' / f'bevel-{print_}.npz'
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=kept.parent) as folder:
            a, b = Path(folder) / 'in.npz', Path(folder) / 'out.npz'
            np.savez(a, corners=corners, owner=owner, width=widths)
            done = subprocess.run(['blender', '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'bevel.py'), '--', str(a), str(b)], capture_output=True, text=True)
            if done.returncode:
                raise SystemExit(done.stdout[-1500:] + done.stderr[-1500:])
            b.replace(kept)
    with np.load(kept) as data:
        return data['corners'], data['owner']


def water_over(places, water):
    """The height of the water over each place, or a very low number beside the river."""
    high = np.full(len(places), -1e3)
    a, b, c = water[:, 0], water[:, 1], water[:, 2]
    u, v = b - a, c - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    for k in np.nonzero(abs(det) > 1e-6)[0]:
        p = places[:, :2] - a[k, :2]
        s, t = (p[:, 0] * v[k, 1] - p[:, 1] * v[k, 0]) / det[k], (p[:, 1] * u[k, 0] - p[:, 0] * u[k, 1]) / det[k]
        on = (s >= -1e-4) & (t >= -1e-4) & (s + t <= 1.0001)
        high[on] = np.maximum(high[on], a[k, 2] + s[on] * u[k, 2] + t[on] * v[k, 2])
    return high


def river_stones(meshes, water, count=1500):
    """Round stones on the river's bed. Each takes the light of the bed below it."""
    rng, made = np.random.default_rng(5), []
    if not len(water):
        return made
    c = np.concatenate([m['corners'] for m in meshes])
    of = np.repeat(np.arange(len(meshes)), [len(m['corners']) for m in meshes])
    normal, area = flat_normals(c)
    over = water_over(c[..., :3].mean(1), water) - c[..., 2].mean(1)
    area = area * (normal[:, 2] > .5) * (over > -.45) * (over < 1.6)
    if not area.any():
        return made
    count = int(min(count, area.sum() * .9))
    pick, a, b = rng.choice(len(c), count, p=area / area.sum()), *rng.random((2, count))
    a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
    at = c[pick, 0] + (c[pick, 1] - c[pick, 0]) * a[:, None] + (c[pick, 2] - c[pick, 0]) * b[:, None]
    points, faces = ball(3)
    level = water_over(at, water)
    out, first = {}, {}
    for k, place in enumerate(at):
        size = .055 + .24 * rng.random() ** 2.6 if k % 23 else rng.uniform(.35, .62)
        high = (level[k] + .12 - place[2]) / size if k % 23 == 0 and level[k] > -999 else 1
        p = points * (1 + .22 * np.sin(points @ rng.normal(size=(3, 3)) * 2.4 + rng.uniform(0, 6, 3)).mean(1))[:, None] * [1, rng.uniform(.6, .95), np.clip(high, .5, 1.3) * rng.uniform(.5, .75)]
        t = rng.uniform(0, 2 * np.pi)
        p = p @ np.array([[np.cos(t), np.sin(t), 0], [-np.sin(t), np.cos(t), 0], [0, 0, 1]]) * size
        tri = p[faces]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        normals = np.stack([np.bincount(faces.reshape(-1), np.repeat(n[:, i], 3), len(p)) for i in range(3)], 1)
        uv = p[:, :2] * 1.4 / 6.5 + rng.random(2) * [1, .6] + [0, .22]
        bed = of[pick[k]]
        out.setdefault(bed, []).append((p + place[:3] - meshes[bed]['offset'], normals / np.linalg.norm(normals, axis=1)[:, None], uv, np.repeat(place[None, 5:], len(p), 0), faces + first.get(bed, 0)))
        first[bed] = first.get(bed, 0) + len(p)
    for bed, parts_ in out.items():
        points, normals, uv, uv2, faces = (np.concatenate(x) for x in zip(*parts_))
        made.append((meshes[bed]['room'], dict(name=f"river-stones-{meshes[bed]['node']}", texture='dan_block', template=meshes[bed]['number'], lightmap=meshes[bed]['light'], points=points, normals=normals, uv=uv, uv2=uv2, faces=faces)))
    return made


def ball(times):
    """A round shape of triangles with radius 1."""
    g = (1 + 5 ** .5) / 2
    p = [np.array(x, float) for x in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(times - 1):
        made, new = {}, []
        def middle(a, b):
            key = min(a, b), max(a, b)
            if key not in made:
                made[key] = len(p)
                p.append((p[a] + p[b]) / 2)
            return made[key]
        for a, b, c in f:
            x, y, z = middle(a, b), middle(b, c), middle(c, a)
            new += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
        f = new
    p = np.array(p)
    return p / np.linalg.norm(p, axis=1)[:, None], np.array(f)


def broken(export, pattern, rooms, hide):
    """Holes in the paving for the original's flat pictures of a blast mark. The earth below shows in them."""
    for file in sorted(Path(export).glob(pattern + '.glb')):
        facts, all_meshes = room_file.read(file)
        for mesh in all_meshes:
            q, f = np.asarray(mesh['points'], float), np.asarray(mesh['faces'])
            if str(mesh['texture']).lower() != 'lda_blast2' or not len(f) or np.ptp(q[:, 2]) > .05:
                continue
            low, wide = q.min(0), np.ptp(q, axis=0)
            fit = np.linalg.lstsq(np.c_[q[:, :2], np.ones(len(q))], mesh['uv2'], rcond=None)[0]
            rng = np.random.default_rng(mesh['kjk_index'])
            turn = np.sort(np.arange(40) + rng.uniform(-.3, .3, 40)) / 40 * 2 * np.pi
            far = .74 + .13 * np.sin(3 * turn + rng.uniform(0, 6)) + rng.uniform(-.13, .13, 40)
            rim = np.c_[np.cos(turn), np.sin(turn)] * far[:, None] * wide[:2] / 2 + low[:2] + wide[:2] / 2
            points = np.c_[np.vstack([rim.mean(0), rim]), np.full(41, low[2] - .062)]
            faces = np.array([[0, k + 1, (k + 1) % 40 + 1] for k in range(40)])
            hide.setdefault(file.stem, []).append(mesh['kjk_index'])
            rooms.setdefault(file.stem, []).append(dict(name=f"dan_bed-{mesh['node']}", texture='dan_bed', template=mesh['kjk_index'], lightmap=mesh['lightmap'], points=points,
                normals=np.tile([0., 0, 1], (41, 1)), uv=(points + facts['room_offset'])[:, :2] / 2, uv2=np.c_[points[:, :2], np.ones(41)] @ fit, faces=faces))
            print('hole in the paving', file.stem, mesh['node'])


def parts(export, pattern, tiles):
    """For each room: the new meshes and the numbers of the original meshes that they replace."""
    corners, owner, meshes, water, tanks = {}, {}, [], [], []
    for file in sorted(Path(export).glob(pattern + '.glb')):
        facts, all_meshes = room_file.read(file)
        for mesh in all_meshes:
            picture, f = str(mesh['texture']).lower(), np.asarray(mesh['faces'])
            if picture.startswith('lda_water0') and len(f):
                water.append(mesh['points'][f].astype(float) + facts['room_offset'])
            if picture not in PICTURES or not len(f):
                continue
            whole_mesh = np.concatenate([mesh['points'][f] + facts['room_offset'], mesh['uv'][f], mesh['uv2'][f]], 2).astype(float)
            if tank(picture, mesh):
                tanks.append(dict(room=file.stem, offset=np.asarray(facts['room_offset'], float), number=mesh['kjk_index'], light=mesh['lightmap'], node=mesh['node'], corners=whole_mesh))
                continue
            corners.setdefault(picture, []).append(whole_mesh)
            owner.setdefault(picture, []).append(np.full(len(f), len(meshes)))
            meshes.append(dict(room=file.stem, offset=np.asarray(facts['room_offset'], float), number=mesh['kjk_index'], light=mesh['lightmap'], node=mesh['node'], picture=picture, faces=len(f),
                               corners=corners[picture][-1], wide=float(np.ptp(mesh['points'][:, :2], axis=0).max())))
    nodes = [m['node'] for m in meshes]
    hard = [p for p in corners if p in BEVEL]
    c, o = bevelled(np.concatenate([x for p in hard for x in corners[p]]), np.concatenate([x for p in hard for x in owner[p]]), [BEVEL.get(m['picture'], 0) for m in meshes])
    of = np.array([m['picture'] for m in meshes])[o]
    rooms, hide = works.tanks(tanks, tiles) if tanks else {}, {}
    for mesh in meshes + tanks:
        hide.setdefault(mesh['room'], []).append(mesh['number'])
    for picture in corners:
        if picture in ('lda_ivy01', 'lda_bush03'):         # Grown plants take the place of the flat pictures.
            continue
        a, b = (c[of == picture], o[of == picture]) if picture in BEVEL else (np.concatenate(corners[picture]), np.concatenate(owner[picture]))
        round_ones = [k for k, m in enumerate(meshes) if m['picture'] == picture and (picture == 'lda_wall01' and m['node'].startswith('cylinder') or m['node'].startswith('towerself'))]
        ring = rings(a, b, round_ones)
        if ring:
            a, b = sliced(a, b, ring)
        height = None
        if picture == 'lda_trim01':
            # The upper band of the wings lies under the moss from which the ivy hangs.
            roof = np.isin(b, [k for k, n in enumerate(nodes) if n in ('mesh17', 'mesh16', 'mesh18')]) & (a[..., 2].mean(1) > 10.3) & (flat_normals(a)[0][:, 2] < .97)
            top, top_owner = a[roof], b[roof]
            a, b, height, paint = trimmed(a[~roof], b[~roof])
            plate = np.isin(b, [k for k, m in enumerate(meshes) if m['faces'] <= 4])
            height[plate], paint[plate] = 0, 'dan_trim'
            a, b, height, paint = np.concatenate([a, top]), np.concatenate([b, top_owner]), np.concatenate([height, np.zeros(top.shape[:2])]), np.concatenate([paint, np.full(len(top), 'dan_moss', object)])
        elif picture == 'lda_grate01':
            a, b, height, paint = louvred(a, b)
        elif picture in ('lza_lit01', 'lda_lite01'):
            a, b, height, paint = lit(a, b)
        elif picture == 'lda_wall02':
            a, b, height, paint = panelled(a, b)
        elif picture == 'lda_unwal05':
            a, b, height, paint = walls(a, b, nodes)
        elif picture == 'lda_wall01' and any(m['node'].startswith('cylinder') for m in meshes if m['picture'] == picture):
            a, b, height, paint = niched(a, b)
        elif picture == 'lda_window01':
            a, b, height, paint = glazed(a, b)
        elif picture == 'lts_unwal02':
            a, b, height, paint = banded(a, b)
        else:
            paint = np.full(len(a), {'lda_flr01': 'dan_slabs', 'lda_flr02': 'dan_paving', 'lza_wall04': 'dan_concrete', 'lda_stone02': 'dan_sandstone',
                                     'lts_unwal07': 'dan_house', 'lda_rock07': 'dan_grove', 'lda_rock08': 'dan_grove', 'lda_freightl01': 'dan_freighter'}.get(picture, 'dan_red_a'), object)
            if picture == 'lda_riverbed01':
                paint = np.array(['dan_ruin' if meshes[k]['room'].startswith('m14aa') and meshes[k]['room'] != 'm14aa_01b' else 'dan_bed' if meshes[k]['wide'] > 15 else 'dan_block' for k in b], object)
        flat, size = flat_normals(a)
        if height is not None:
            a = push(a, b, height)
        if ring:
            a = rounded(a, b, ring)
        good = flat_normals(a)[1] > 1e-7
        a, b, paint, flat = a[good], b[good], paint[good], flat[good]
        normal, uv = np.empty((len(a), 3, 3)), metres(a, flat)
        for number in np.unique(b):
            normal[b == number] = smooth_normals(a[b == number])
        for name in np.unique(paint.astype(str)):
            rows = paint == name
            if name in ('dan_slabs', 'dan_paving', 'dan_freighter'):
                uv[rows] = a[rows][..., 3:5]
            elif name == 'dan_panel':
                uv[rows] = a[rows][..., 3:5] / 2
            else:
                uv[rows] = uv[rows] / tiles[name]
        for number in np.unique(b):
            for name in np.unique(paint[b == number].astype(str)):
                rows, mesh = (b == number) & (paint == name), meshes[number]
                data = np.concatenate([a[rows][..., :3] - mesh['offset'], normal[rows], uv[rows], a[rows][..., 5:]], 2).reshape(-1, 10)
                same, index = np.unique(np.round(data, 5), axis=0, return_inverse=True)
                number_, light = mesh['number'], None if name in GLOW else mesh['light']
                if name not in GLOW and light is None:     # The frame of a lamp takes the light of the wall that holds it.
                    number_, light, same[:, 8:] = beside(same[:, :3] + mesh['offset'], mesh, meshes)
                rooms.setdefault(mesh['room'], []).append(dict(name=f"{name}-{mesh['node']}", texture=name, template=number_, lightmap=light,
                    points=same[:, :3], normals=same[:, 3:6] / np.maximum(np.linalg.norm(same[:, 3:6], axis=1), 1e-9)[:, None], uv=same[:, 6:8], uv2=same[:, 8:], faces=index.reshape(-1, 3)))
        print(picture, len(a), 'triangles')
    broken(export, pattern, rooms, hide)
    beds = [m for m in meshes if m['picture'] == 'lda_riverbed01' and m['wide'] > 15 and m['room'] not in ('m14aa_01a', 'm14aa_01c', 'm14aa_01e')]
    for room, mesh in river_stones(beds, np.concatenate(water) if water else np.zeros((0, 3, 3))) if beds else []:
        rooms.setdefault(room, []).append(mesh)
    return rooms, hide


def tank(picture, mesh):
    """The silver tanks and their poles on the towers. `works.py` builds them."""
    return picture == 'lda_trim01' and mesh['node'].startswith('cylinder') and mesh['uv'][:, 1].max() < .26


def beside(points, mesh, meshes):
    """The number, the lightmap and the places on it of the nearest lit mesh in the same room."""
    lit_ones = [m for m in meshes if m['room'] == mesh['room'] and m['light']]
    middle = points.mean(0)
    best = min(lit_ones, key=lambda m: np.linalg.norm(np.clip(middle, m['corners'][..., :3].min((0, 1)), m['corners'][..., :3].max((0, 1))) - middle) + .001 * np.linalg.norm(m['corners'][..., :3].mean((0, 1)) - middle))
    c = best['corners'].reshape(-1, 7)
    near = np.array([((c[:, :3] - p) ** 2).sum(1).argmin() for p in points])
    return best['number'], best['light'], c[near, 5:]
