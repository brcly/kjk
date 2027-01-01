"""The ancient ruins (`danm15`), a temple of the Builders under the plains of Dantooine.

    ruin.py <exported original rooms> <mod folder>

The original shows its carved bands as flat pictures on many-sided columns and beams. This builder keeps every wall, beam and column where it
stands. It makes the columns round and carves the bands into the stone. `SHEETS` describes the bands, and `ruin_paint.py` paints from the
same description, so that the paint fits the carving.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import building  # noqa: E402
import room_file  # noqa: E402

ROOMS = ('m15aa_01a', 'm15aa_02a')
PAINT = dict(lrk_trim01='rui_trim_a', lrk_trim02='rui_trim_b', lrk_trim03='rui_glyph', lrk_rock03='rui_ashlar', lrk_flr01='rui_floor', lrk_flr04='rui_floor', lrk_cave01='rui_ashlar')
FLOOR = 4.42                                                 # The height of the floor of the halls.
RIB = (.75, 2.05)                                            # The width and the length of the sloped stones beside the doors.
TALL = 9.4                                                   # The carvings on the great columns repeat after this many metres.
TILE = 6.                                                     # The stone courses repeat after this many metres.


def torus(top, foot, deep, rows=5):
    """A round moulding between two grooves."""
    turn = np.linspace(0, np.pi, rows)
    return [(top + (foot - top) * (1 - np.cos(a)) / 2, -deep * (1 - np.sin(a))) for a in turn]


def cut_(n, left, right, top, foot, deep, carve=True, e=.0035, shift=0.):
    """A raised or sunken block. It comes `n` times along the sheet, `left` and `right` are shares of one repeat, and `top` and `foot` are places on the sheet."""
    return dict(n=n, left=left, right=right, top=top, foot=foot, deep=deep, carve=carve, e=e, shift=shift)


# Each profile lists places from the top of the sheet (0) to its foot (1) with their height. One unit is the height of the sheet.
SHEETS = dict(
    lrk_trim01=dict(
        profile=[(0, 0), (.200, 0), (.203, -.016), (.224, -.016)] + torus(.228, .296, .022) + torus(.304, .356, .022) + torus(.364, .428, .022) + torus(.436, .492, .022)
        + torus(.502, .600, .026) + torus(.610, .742, .030) + [(.748, -.012), (.755, 0), (.775, 0), (.800, -.008), (.824, -.016), (.828, 0), (.840, .003), (.890, .007), (.945, .002), (.954, -.012), (.961, 0), (1, 0)],
        blocks=[cut_(12, .32, .68, .092, .194, -.026), cut_(12, .02, .20, .084, .198, -.010, shift=.0)]
        + [cut_(1, u, u + .007, .502, .600, -.012) for u in (.105, .340, .529, .809)] + [cut_(1, u, u + .007, .610, .742, -.012) for u in (.132, .347, .600, .857)]
        + [cut_(4, 0, .028, .829, .999, -.010, shift=.5)]),
    lrk_trim02=dict(
        profile=[(0, 0), (.042, 0), (.046, -.030), (.143, -.030), (.147, -.004), (.166, -.004), (.170, -.016), (.176, -.016)] + torus(.178, .201, .010, 4) + torus(.206, .247, .014) + torus(.252, .277, .010, 4)
        + [(.281, -.003), (.300, 0), (.318, 0), (.322, -.008), (.334, -.012), (.337, -.034), (.348, -.034), (.352, -.004), (.362, 0), (.375, 0), (.405, -.003), (.420, .005), (.440, .003), (.452, -.010), (.456, -.034),
           (.461, -.034), (.465, 0), (.475, 0), (.490, -.010), (.505, -.004), (.530, 0), (.716, 0), (.720, .006), (.735, .006), (.750, -.004), (.762, 0), (.766, -.022), (.797, -.022), (.801, 0), (.858, 0), (.862, -.050),
           (.893, -.050), (.897, -.004), (.944, -.004), (.950, 0), (1, 0)],
        blocks=[cut_(7, .22, .78, .050, .140, .024, e=.026)]
        + [cut_(28, 0, .36, .148, .165, -.008, carve=False), cut_(4, 0, .05, .300, .334, -.014), cut_(4, 0, .05, .352, .454, -.026), cut_(4, .22, .46, .378, .403, -.022), cut_(4, .60, .84, .378, .403, -.022)]
        + [cut_(4, .06, .94, .537, .714, -.026), cut_(4, .22, .80, .541, .713, .016), cut_(4, .22, .32, .541, .713, .004, carve=False), cut_(4, .70, .80, .541, .713, .004, carve=False),
           cut_(4, .30, .385, .578, .592, .009, carve=False), cut_(4, .385, .455, .587, .601, .012), cut_(4, .635, .72, .578, .592, .009, carve=False), cut_(4, .565, .635, .587, .601, .012), cut_(4, .315, .440, .599, .628, -.013), cut_(4, .580, .705, .599, .628, -.013), cut_(4, .465, .555, .604, .650, .012), cut_(4, .335, .685, .664, .698, -.015)] + [cut_(4, x, x + .045, .664, .698, .011, carve=False) for x in (.358, .434, .541, .617)]
        + [cut_(4, x, x + .045, .686, .712, -.014, carve=False) for x in (.300, .675)]        # The corners of the mouth hang down.
        + [cut_(5, .05, .30, .766, .798, .016), cut_(5, .46, .58, .766, .798, .020), cut_(5, .74, .86, .766, .798, .012), cut_(5, .00, .09, .801, .861, -.036), cut_(5, .62, .68, .801, .861, -.018), cut_(5, .30, .44, .812, .846, -.012),
           cut_(5, .78, .92, .815, .850, -.012), cut_(5, .10, .18, .895, .946, -.030), cut_(5, .55, .62, .895, .946, -.018), cut_(5, .26, .42, .905, .935, -.010), cut_(5, .72, .90, .905, .935, -.010)]))


def height(sheet, u, t, n_cell=None, carved_only=False):
    """The height of a carved sheet. `n_cell(n, shift)` gives the whole repeat that a place belongs to."""
    h = np.interp(t, *np.array(sheet['profile']).T)
    for b in sheet['blocks']:
        if carved_only and not b['carve']:
            continue
        x = u * b['n'] + b['shift']
        x = x - (np.floor(x) if n_cell is None else n_cell(b['n'], b['shift']))
        wide, side = b['e'] * b['n'], np.minimum
        across = np.clip(side((x - b['left']) / wide, (b['right'] - x) / wide), 0, 1)
        down = np.clip(side((t - b['top']) / b['e'], (b['foot'] - t) / b['e']), 0, 1)
        h = h + b['deep'] * side(across, down)
    return h


def block_lines(sheet, t, u0, u1):
    """Places along U, as shares of the way from `u0` to `u1`, where the blocks of the row at `t` need a column."""
    found = [np.array([0., 1.])]
    for block in sheet['blocks']:
        if block['carve'] and block['top'] < t < block['foot']:
            e, n = block['e'], block['n']
            cells = np.arange(np.floor(min(u0, u1) * n) - 1, np.ceil(max(u0, u1) * n) + 1)
            q = np.concatenate([(cells + x - block['shift']) / n + f for x, f in ((block['left'], 0), (block['left'], e), (block['right'], -e), (block['right'], 0))])
            q = (q - u0) / (u1 - u0)
            found.append(q[(q > 1e-3) & (q < 1 - 1e-3)])
    return np.concatenate(found)


def row_lines(sheet, low, high, fine):
    """The places on V between `low` and `high` where the relief bends."""
    lines = [t for t, _ in sheet['profile']] + [q for b in sheet['blocks'] if b['carve'] and fine for q in (b['top'], b['top'] + b['e'], b['foot'] - b['e'], b['foot'])]
    v = np.concatenate([n + 1 - np.array(lines) for n in building.whole(low, high)])
    return v[(v > low + 2e-4) & (v < high - 2e-4)]


def relief(sheet, quads, whole, fine):
    t = 1 - (quads[..., 4] - whole)
    cell = lambda n, shift: np.floor((quads[..., 3] * n + shift).mean(1))[:, None]
    return (height(sheet, quads[..., 3], t, cell, carved_only=True) if fine else np.interp(t, *np.array(sheet['profile']).T)) * quads[..., 7]


def quads_of(g, normal):
    """Two triangles for each field between two rows of corners, with their front on the side of `normal`."""
    h = np.arange(g.shape[1] - 1)
    quads = np.concatenate([np.stack([g[0][h], g[0][h + 1], g[1][h]], 1), np.stack([g[0][h + 1], g[1][h + 1], g[1][h]], 1)])
    turn = np.cross(quads[:, 1, :3] - quads[:, 0, :3], quads[:, 2, :3] - quads[:, 0, :3])
    wrong = np.einsum('ij,j->i', turn, normal) < 0
    quads[wrong] = quads[wrong][:, ::-1]
    return quads


def stitched(a, b, qa, qb, normal):
    """Triangles between two rows of corners that are cut at different places. `qa` and `qb` are the places along the rows."""
    i, j = np.arange(len(qa) - 1), np.arange(len(qb) - 1)
    over = np.maximum(np.searchsorted(qb, qa[1:], 'left') - 1, 0)
    under = np.maximum(np.searchsorted(qa, qb[1:], 'right') - 1, 0)
    out = np.concatenate([np.stack([a[i], a[i + 1], b[over]], 1), np.stack([a[under], b[j + 1], b[j]], 1)])
    turn = np.cross(out[:, 1, :3] - out[:, 0, :3], out[:, 2, :3] - out[:, 0, :3])
    wrong = np.einsum('ij,j->i', turn, normal) < 0
    out[wrong] = out[wrong][:, ::-1]
    return out


def panels(c, sheet, fine, hall=True):
    """Builds the flat sides of a beam again as rows of relief. A side must be a rectangle on the picture. Other sides stay as they are.
    With `hall`, sides that nobody in the halls can see get no blocks."""
    normal, _ = building.flat_normals(c)
    key = np.round(np.c_[normal, np.einsum('ij,ij->i', normal, c[:, 0, :3]) / 2] * 50).astype(int)
    _, group = np.unique(key, axis=0, return_inverse=True)
    group = group.reshape(-1)
    out, heights = [], []
    for k in range(group.max() + 1):
        x = c[group == k]
        uv = x[..., 3:5]
        e, f = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        size = abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]).sum() / 2
        (u0, v0), (u1, v1) = uv.reshape(-1, 2).min(0), uv.reshape(-1, 2).max(0)
        flat = x.reshape(-1, 8)
        place = np.c_[flat[:, 3:5], np.ones(len(flat))]
        fit = np.linalg.lstsq(place, flat[:, [0, 1, 2, 5, 6]], rcond=None)[0]
        if size < 1e-6 or abs(size / max((u1 - u0) * (v1 - v0), 1e-9) - 1) > .02 or abs(place @ fit - flat[:, [0, 1, 2, 5, 6]]).max() > .01:
            out.append(x), heights.append(np.zeros((len(x), 3)))
            continue
        look = fine and (not hall or seen(flat[:, :3].mean(0), normal[group == k][0]))
        levels = np.unique(np.round(np.r_[v0, v1, row_lines(sheet, v0, v1, look)], 5))
        own = [np.unique(np.round(block_lines(sheet, 1 - (v - np.floor(v)), u0, u1) if look else np.array([0., 1.]), 5)) for v in (levels[:-1] + levels[1:]) / 2]
        # Two rows share all corners on the edge between them. Without that one can look through between them.
        edge = [np.unique(np.concatenate(own[max(n - 1, 0):n + 1])) for n in range(len(levels))]
        for n, (low, high) in enumerate(zip(levels[:-1], levels[1:])):
            whole = np.floor((low + high) / 2)
            g = []
            for v, q in ((low, edge[n]), (high, edge[n + 1])):
                u = u0 + (u1 - u0) * q
                at = np.c_[u, np.full(len(u), v), np.ones(len(u))] @ fit
                g.append(np.c_[at[:, :3], u, np.full(len(u), v), at[:, 3:], np.full(len(u), flat[0, 7])])
            quads = stitched(*g, edge[n], edge[n + 1], normal[group == k][0])
            rim = (abs(quads[..., 3] - u0) < 1e-4) | (abs(quads[..., 3] - u1) < 1e-4) | (abs(quads[..., 4] - v0) < 1e-4) | (abs(quads[..., 4] - v1) < 1e-4)
            out.append(quads), heights.append(np.where(rim, 0, relief(sheet, quads, whole, look)))    # The rim stays, so that no gap opens beside the next stone.
    return np.concatenate(out), np.concatenate(heights)


def still(c, o):
    """The corners on hard edges of a mesh. They stay in place, so that the sides of a beam stay joined."""
    n, _ = building.flat_normals(c)
    _, place = np.unique(np.c_[np.repeat(o, 3), np.round(c[..., :3].reshape(-1, 3) / .002)].astype(np.int64), axis=0, return_inverse=True)
    place, n = place.reshape(-1), np.repeat(n, 3, 0)
    count = np.bincount(place)
    mean = np.stack([np.bincount(place, n[:, k]) for k in range(3)], 1) / count[:, None]
    worst = np.full(len(count), 1.)
    unit = mean / np.maximum(np.linalg.norm(mean, axis=1), 1e-9)[:, None]
    np.minimum.at(worst, place, np.einsum('ij,ij->i', n, unit[place]))
    return (worst < .90)[place].reshape(-1, 3)


def hard_edges(c):
    """The edges where two sides of a stone meet and stick out, with the way into the stone, and the open edges where the next stone begins."""
    n, _ = building.flat_normals(c)
    _, place = np.unique(np.round(c[..., :3].reshape(-1, 3) / .004).astype(np.int64), axis=0, return_inverse=True)
    place = place.reshape(-1, 3)
    found = {}
    for k in range(len(c)):
        for i in range(3):
            a, b = place[k, i], place[k, (i + 1) % 3]
            if a != b:
                found.setdefault((min(a, b), max(a, b)), []).append((k, i))
    out, open_ = [], []
    for rows in found.values():
        k, i = rows[0]
        a, b = c[k, i, :3], c[k, (i + 1) % 3, :3]
        if len(rows) == 1:
            open_.append((a, b))
        elif len(rows) == 2:
            j = rows[1][0]
            if n[k] @ n[j] < .8 and (c[j, :, :3].mean(0) - a) @ n[k] < -1e-4:
                out.append((a, b, -(n[k] + n[j]) / max(np.linalg.norm(n[k] + n[j]), 1e-6)))
    return out, open_


def away(p, edges):
    """The distance from each place to the nearest edge, and the number of that edge."""
    best, number = np.full(len(p), 9.), np.zeros(len(p), int)
    for k, e in enumerate(edges):
        a, b = e[0], e[1]
        t = np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)
        d = np.linalg.norm(p - a - t[:, None] * (b - a), axis=1)
        best, number = np.where(d < best, d, best), np.where(d < best, k, number)
    return best, number


def finer(c, edges, size=.20, reach=.12):
    """Cuts the faces beside hard edges into small ones. Both sides of an edge are cut at the same places. Without `edges` all faces are cut."""
    for _ in range(9):
        half = (c + np.roll(c, -1, 1)) / 2
        long = np.linalg.norm(c[..., :3] - np.roll(c, -1, 1)[..., :3], axis=2)
        d = away(half[..., :3].reshape(-1, 3), edges)[0] if edges else np.zeros(half[..., 0].size)
        cut = long > np.maximum(size, (d.reshape(-1, 3) - reach) * 4)
        if not cut.any():
            break
        out = [c[~cut.any(1)]]
        for turn in range(3):                                 # One edge to cut, then two, in each of the three positions.
            x, m, q = np.roll(c, -turn, 1), np.roll(half, -turn, 1), np.roll(cut, -turn, 1)
            one = q[:, 0] & ~q[:, 1] & ~q[:, 2]
            out += [np.stack([x[one, 0], m[one, 0], x[one, 2]], 1), np.stack([m[one, 0], x[one, 1], x[one, 2]], 1)]
            two = q[:, 0] & q[:, 1] & ~q[:, 2]
            out += [np.stack([m[two, 0], x[two, 1], m[two, 1]], 1), np.stack([x[two, 0], m[two, 0], m[two, 1]], 1), np.stack([x[two, 0], m[two, 1], x[two, 2]], 1)]
        al = cut.all(1)
        out += [np.stack([c[al, 0], half[al, 0], half[al, 2]], 1), np.stack([half[al, 0], c[al, 1], half[al, 1]], 1), np.stack([half[al, 2], half[al, 1], c[al, 2]], 1), half[al]]
        c = np.concatenate(out)
    return c


def touching(p, tris, reach=.15):
    """How free each place is of other stones. 0 is on the surface of another stone, and 1 is `reach` or more away from it."""
    out = np.ones(len(p))
    low, high = p.min(0) - reach, p.max(0) + reach
    for t in tris[((tris.max(1) > low) & (tris.min(1) < high)).all(1)]:
        n = np.cross(t[1] - t[0], t[2] - t[0])
        size = np.linalg.norm(n)
        if size < 1e-8:
            continue
        d = abs((p - t[0]) @ n) / size
        k = np.flatnonzero(d < reach)
        inside = np.ones(len(k), bool)
        for i in range(3):                                    # On the inner side of each edge, or at most `reach` outside it.
            e = t[(i + 1) % 3] - t[i]
            inside &= (p[k] - t[i]) @ np.cross(n, e) / (size * max(np.linalg.norm(e), 1e-9)) > -reach
        k = k[inside]
        out[k] = np.minimum(out[k], d[k] / reach)
    return out


def thickness(c):
    """The least distance between two sides of a stone that look away from each other and lie opposite."""
    n, area = building.flat_normals(c)
    _, first = np.unique(np.round(np.c_[n, np.einsum('ij,ij->i', n, c[:, 0, :3])] / .02).astype(int), axis=0, return_index=True)
    least = 9.
    for k in first:
        for j in first:
            if n[k] @ n[j] < -.95:
                d = (c[k, 0, :3] - c[j, 0, :3]) @ n[k]
                if d > .01:
                    least = min(least, d)
    return least


def chipped(c, edges, open_, seed, deep=.17, reach=.24, others=None):
    """Wears the hard edges down. Most of an edge is a little round, and here and there a piece has broken off."""
    import land
    p = c[..., :3].reshape(-1, 3)
    d, k = away(p, edges)
    way = np.array([e[2] for e in edges])[k]
    broken = np.clip(.5 * land.lumps(p, .55, seed) + .45 * land.lumps(p, .19, seed + 1) + .25 * land.lumps(p, 2.5, seed + 2) - .03, 0, .5) * 2
    near = np.clip(1 - d / reach, 0, 1)
    depth = .014 * np.clip(1 - d / .05, 0, 1) + deep * broken * near * (.8 + .3 * land.lumps(p, .09, seed + 3))
    if open_:
        depth = depth * np.clip(away(p, open_)[0] / .15, 0, 1)
    if others is not None:
        depth = depth * touching(p, others)
    # A chip may take at most a sixth of the stone. The thickness is measured straight through from each side.
    thin = thickness(c) / 6
    depth = np.minimum(depth, thin)
    out = c.copy()
    out[..., :3] += (way * depth[:, None]).reshape(-1, 3, 3)
    return out


def scales(c):
    """Metres for one unit of U and of V on each face."""
    e, f = c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]
    det = e[:, 3] * f[:, 4] - e[:, 4] * f[:, 3]
    det = np.where(abs(det) < 1e-9, np.nan, det)[:, None]
    u, v = (e[:, :3] * f[:, 4:5] - f[:, :3] * e[:, 4:5]) / det, (f[:, :3] * e[:, 3:4] - e[:, :3] * f[:, 3:4]) / det
    return np.nan_to_num(np.linalg.norm(u, axis=1), nan=1.), np.nan_to_num(np.linalg.norm(v, axis=1), nan=1.)


def aside(p):
    """The distance to the cross of halls where the player walks."""
    x, y = p[..., 0], p[..., 1]
    return np.minimum(np.hypot(x - 147.5, np.maximum(np.maximum(68 - y, y - 197), 0)), np.hypot(y - 135.3, np.maximum(np.maximum(102 - x, x - 193), 0)))


def seen(p, n):
    """Whether somebody in the halls can see a face at `p` that looks along `n`."""
    x, y, z = p
    eyes = [(147.5, np.clip(y + d, 68, 197), 6.2) for d in (-14, 0, 14)] + [(np.clip(x + d, 102, 193), 135.3, 6.2) for d in (-14, 0, 14)]
    return any((np.array(e) - p) @ n > .18 * np.linalg.norm(np.array(e) - p) and np.hypot(e[0] - x, e[1] - y) < 15.5 for e in eyes)


def leans(p):
    """Whether the top of a column stands more than 30 cm beside its foot. Such a column cannot be built as a part that turns round an upright line."""
    z = p[:, 2]
    foot, top = p[z < z.min() + .3, :2], p[z > z.max() - .3, :2]
    return np.linalg.norm((foot.min(0) + foot.max(0) - top.min(0) - top.max(0)) / 2) > .3


def rounds(c, o, chosen):
    """Like `building.rings`, and it also finds the plainer columns with 9 to 11 sides."""
    found = building.rings(c, o, chosen)
    for number in set(chosen) - set(found):
        p = c[o == number][..., :3].reshape(-1, 3)
        if abs(np.ptp(p[:, 0]) - np.ptp(p[:, 1])) > .5:
            continue
        for sides in (10, 9, 11, 8):
            top = np.unique(p[:, :2].round(3), axis=0)
            middle = (top.min(0) + top.max(0)) / 2
            for _ in range(20):
                d = top - middle
                far = d[np.linalg.norm(d, axis=1) > np.linalg.norm(d, axis=1).max() * .97]
                middle = middle + far.mean(0) * .5
            angle = np.arctan2(far[:, 1], far[:, 0])
            if abs(np.exp(1j * sides * angle).mean()) > .95:
                found[number] = middle, np.angle(np.exp(1j * sides * angle).mean()) / sides, sides, np.linalg.norm(far, axis=1).max()
                break
    return found


def hash_place(c):
    """Whether a part takes the second version of its picture. Neighbours that are 19 m apart, which is the distance of the great columns, never look alike."""
    if not len(c):
        return False
    p = c[..., :3].reshape(-1, 3)
    i, j = np.floor((p.min(0) + p.max(0))[:2] / 2 / 9.5).astype(int)
    return bool((i // 2 + j // 2 + (i % 2) * (j % 2)) % 2)


HIGH = 15.                                                   # A round shaft that is higher than this is a great column.


TWICE = ('rui_ashlar', 'rui_tall', 'rui_trim_b')             # These pictures have a second version with other scenes and other wear.


def stone_skins(c, o, upright, rings):
    """The picture that each face of the plain stones takes, and the finished places on it. Slopes get no part of a wall carving, because it would be cut off."""
    n, _ = building.flat_normals(c)
    skins, uv = np.full(len(c), 'rui_ashlar', object), stone_places(c, o, upright, rings)
    for number in np.unique(o):
        rows = np.flatnonzero(o == number)
        p, up = c[rows][..., :3], abs(n[rows][:, 2])
        size = np.ptp(p.reshape(-1, 3), axis=0)
        if size.max() > HIGH and (number in rings or not upright[number]):
            skins[rows] = 'rui_tall'
            continue
        if number in rings or not upright[number]:
            continue
        long = int(size[1] > size[0])
        rib = size[1 - long] < .95 and 2 < size[long] < 3 and 2.2 < size[2] < 3
        plain = rows if rib else rows[(up > .25) & (up < .97)]
        skins[plain] = 'rui_plain'
        uv[plain] *= TILE / 3
        if rib:
            front = (up > .2) & (up < .97) & (abs(n[rows][:, long]) > .5)
            q = p[front]
            if len(q):
                low, high = q.reshape(-1, 3).min(0), q.reshape(-1, 3).max(0)
                across = (q[..., 1 - long] - low[1 - long]) / (high - low)[1 - long]
                skins[rows[front]], uv[rows[front]] = 'rui_rib', np.stack([across, (q[..., 2] - low[2]) / (high - low)[2]], -1)
    return skins, uv


def stone_places(c, o, upright, rings):
    """Places on the picture of the stone courses, in metres. Courses run level round walls and columns."""
    n, _ = building.flat_normals(c)
    uv = building.metres(c, n) / TILE - [0, FLOOR / TILE]              # The lines of text start at the floor.
    su, sv = scales(c)
    for number in np.unique(o):
        rows = o == number
        if number in rings:
            middle, first, _, wide = rings[number]
            d = c[rows][..., :2] - middle
            turn = (np.arctan2(d[..., 1], d[..., 0]) - first) / (2 * np.pi)
            turn = turn - np.round(turn - turn[:, :1])
            tall = np.ptp(c[rows][..., 2]) > HIGH
            tile = TALL if tall else TILE
            side = np.stack([turn * max(1, round(2 * np.pi * wide / tile)), (c[rows][..., 2] - (c[rows][..., 2].min() if tall else FLOOR)) / tile], -1)
            uv[rows] = np.where((abs(n[rows][:, 2]) < .9)[:, None, None], side, uv[rows])
        elif not upright[number]:                             # Fallen columns keep the original's own places.
            span = max(np.ptp(c[rows][..., 3]), 1e-3)
            tile = TALL if np.ptp(c[rows][..., :3].reshape(-1, 3), axis=0).max() > HIGH else TILE
            u = max(1, round(np.median(su[rows]) * span / tile)) / span
            uv[rows] = c[rows][..., 3:5] * [u, np.median(sv[rows]) / tile]
    return uv


def turned(c, ring, sheet, fine, parts):
    """Builds a round part again as a profile that turns round its middle. Returns the new corners and their heights.

    The original makes each side from flat strips. Every strip becomes rows that follow the mouldings of `sheet`, and only the rows
    that hold blocks get the many columns that the blocks need. Places on the light picture follow the original strip.
    """
    middle, first, sides, _ = ring
    step = 2 * np.pi / sides
    d = c[..., :2] - middle
    mid = d.mean(1)
    number = np.floor(((np.arctan2(mid[:, 1], mid[:, 0]) - first) % (2 * np.pi)) / step + 1e-6).astype(int) % sides
    way = first + (number + .5) * step
    r = (d[..., 0] * np.cos(way)[:, None] + d[..., 1] * np.sin(way)[:, None]) / np.cos(step / 2)
    spot = (np.arctan2(d[..., 1], d[..., 0]) - way[:, None] + np.pi) % (2 * np.pi) - np.pi
    row = np.round(np.stack([r, c[..., 2]], -1) / .02).astype(int)
    normal, _ = building.flat_normals(c)
    strips, rest = {}, []
    for k in range(len(c)):
        ends = sorted(set(map(tuple, row[k])))
        if len(ends) == 2:
            strips.setdefault((ends[0], ends[1], normal[k] @ [np.cos(way[k]), np.sin(way[k]), .01] > 0, number[k]), []).append(k)
        else:
            rest.append(k)
    out, heights = [c[rest]], [np.zeros((len(rest), 3))]
    shared = {}
    for a, b, _, k in strips:
        for end in (a, b):
            shared[end, k] = shared.get((end, k), 0) + 1
    for (a, b, outward, k), faces in strips.items():
        x, rows, side = c[faces].reshape(-1, 8), row[faces].reshape(-1, 2), spot[faces].reshape(-1)
        at_a = (rows == a).all(1)
        hub = r[faces].reshape(-1) < .02
        left, right = (x[(np.sign(side) == s) & ~hub] for s in (-1, 1))
        if not len(left) or not len(right):
            out.append(c[faces]), heights.append(np.zeros((len(faces), 3)))
            continue
        u0, u1 = left[:, 3].mean(), right[:, 3].mean()
        end = [np.r_[r[faces].reshape(-1)[m].mean(), x[m, 2].mean(), x[m, 4].mean()] for m in (at_a, ~at_a)]
        place = np.c_[x[:, :3] - x[0, :3], np.ones(len(x))]
        fit = np.linalg.pinv(place, rcond=1e-4) @ x[:, 5:7]
        low, high = sorted((end[0][2], end[1][2]))
        look = fine and seen(x[:, :3].mean(0), normal[faces[0]])
        levels = [0., 1.]
        if sheet and high - low > 1e-3:
            levels += list((row_lines(sheet, low, high, look) - end[0][2]) / (end[1][2] - end[0][2]))
        levels = np.unique(np.round(levels, 5))
        fields = parts if look else max(2, parts // 2)
        base = np.linspace(0, 1, fields + 1)
        for w0, w1 in zip(levels[:-1], levels[1:]):
            v = end[0][2] + (end[1][2] - end[0][2]) * np.array([w0, w1])
            whole = np.floor(v.mean())
            t = 1 - (v - whole)
            q = np.r_[base, block_lines(sheet, t.mean(), u0, u1)] if sheet and look and abs(u1 - u0) > 1e-3 else base
            q = np.unique(np.round(q, 4))
            # The columns between two of the even ones stay on the straight line between them, so that the rows meet without a gap.
            cell = np.clip(np.floor(q * fields + 1e-6), 0, fields - 1)
            small = step / fields
            inside = (q * fields - cell - .5) * small
            share = np.cos(small / 2) / np.cos(inside)
            angle = first + (k + q) * step
            grid = []
            for w, tt, vv in ((w0, t[0], v[0]), (w1, t[1], v[1])):
                radius, z = end[0][0] + (end[1][0] - end[0][0]) * w, end[0][1] + (end[1][1] - end[0][1]) * w
                flat = radius * np.cos(step / 2) / np.cos((q - .5) * step)
                p = np.stack([middle[0] + flat * np.cos(angle), middle[1] + flat * np.sin(angle), np.full(len(q), z)], 1)
                light = np.c_[p - x[0, :3], np.ones(len(q))] @ fit
                p[:, :2] = middle + np.stack([np.cos(angle), np.sin(angle)], 1) * (radius * share)[:, None]
                grid.append(np.c_[p, u0 + (u1 - u0) * q, np.full(len(q), vv), light, np.full(len(q), x[0, 7])])
            quads = quads_of(np.stack(grid), normal[faces[0]])
            out.append(quads)
            carved = relief(sheet, quads, whole, look) if sheet and high - low > 1e-3 else np.zeros((len(quads), 3))
            for key, x_ in ((a, end[0]), (b, end[1])):        # A rim that only touches the next part of the column stays in place. Otherwise a gap opens there.
                if shared[key, k] == 1:
                    carved = np.where(abs(quads[..., 4] - x_[2]) < 1e-5, 0, carved)
            heights.append(carved)
    return np.concatenate(out), np.concatenate(heights)


# Light falls through narrow wells in the ceiling of the halls. Each line is the place on the floor, the strength and the cosine of the half angle.
CEILING = 27.9
SHAFTS = [((147.5, 79), .80, .960), ((147.5, 90.5), .55, .960), ((147.5, 102.5), 1.15, .960), ((147.5, 121), .45, .965), ((147.5, 135.3), 1.0, .955), ((113, 135.3), 1.15, .955), ((132.5, 135.3), .40, .965), ((180, 135.3), 1.15, .955), ((190.5, 135.3), .95, .955),
          ((161, 135.3), .40, .965), ((147.5, 150), .50, .960), ((147.5, 169.5), .45, .960), ((148.1, 187.0), .50, .955)]
OUTSIDE = [(128, 84), (126, 112), (167, 106), (169, 163), (127, 158), (106, 168), (187, 158), (168, 84), (98, 108), (205, 152), (148, 216), (121, 196), (176, 192), (196, 110), (204, 190), (92, 148)]
# The great columns beside the halls, and the way from each to the middle of its hall.
RAKES = [(x, y, a, 0) for y in (88, 107, 164, 183) for x, a in ((138, 1), (157, -1))] + [(x, y, 0, b) for x in (100, 119, 176, 195) for y, b in ((126, 1), (145, -1))] + [(x, y, a, b) for x, a in ((138, .7), (157, -.7)) for y, b in ((126, .7), (145, -.7))]
COOL = np.array((.58, .66, 1.08))
POWER = .75


def wells(rng=None):
    """The square openings in the ceiling where the light comes in. Each has a deep stone frame."""
    out = []
    for (x, y), power, _ in SHAFTS:
        for name, size, z, skin in (('light', .95, CEILING - .02, 'rui_sky'), ('frame', 1.55, CEILING - .30, 'rui_ashlar')):
            a = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)
            if name == 'light':
                p = np.c_[a * size + [x, y], np.full(4, z)]
                out.append((skin, p, np.array([[0, 2, 1], [0, 3, 2]])))
                continue
            ring = [np.c_[a * s + [x, y], np.full(4, h)] for s, h in ((size, CEILING), (size, z), (.95, z), (.95, CEILING))]
            p = np.concatenate(ring)
            f = [t for k in range(3) for i in range(4) for t in ((4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + i), (4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i))]
            out.append((skin, p, np.array(f)[:, ::-1]))
    return out


def light_file(path, levels):
    line = lambda v: '[' + ', '.join(f'{x:.3f}' for x in v) + ']'
    text = '# Written by tools/remaster/dantooine/ruin.py.\n' + ''.join(f'\n[[level]]\nroom = "{r}"\nlevel = {v}\n' for r, v in levels.items())
    text += '\n[[change]]\ntexture = "hidden lamp"\nnear = [148.971, 274.777, 1006.713]\nwithin = 2.0\nstrength = 0.0\nreason = "The shafts of light take the place of this one far lamp."\n'
    for name in ('plc_starmap15', 'plc_starmap_06', 'plc_starmap14', 'fx_tex_13'):    # Each part of the Star Map has its own lamp in the engine. Together they hide the map in white haze.
        text += f'\n[[change]]\ntexture = "{name}"\nnear = [148.1, 191.5, 6.2]\nwithin = 2.5\nstrength = 0.0\nreason = "One soft blue lamp takes the place of the 28 lamps of the Star Map."\n'
    lamps = [dict(at=(148.1, 191.5, 7.6), colour=(.27, .38, .56), radius=10., aim=(0, 0, 1), cone=-1., air=.5),
             dict(at=(146.2, 185.2, 8.6), colour=COOL * .6, radius=14., aim=(1.9, 6.3, -2.6), cone=.90, air=0.)]
    for (x, y), power, cone in SHAFTS:
        lamps.append(dict(at=(x, y, CEILING - .7), colour=COOL * power * POWER * 2.0, radius=40., aim=(0, 0, -1), cone=cone, air=1.))
        lamps.append(dict(at=(x, y, 8.5), colour=COOL * power * .012, radius=13., aim=(0, 0, -1), cone=-1., air=0.))
    for k, (x, y) in enumerate(OUTSIDE):
        lamps.append(dict(at=(x + 2, y - 2, 29.5), colour=COOL * POWER * (.38 + .25 * np.sin(k * 2.4)), radius=46., aim=(-2, 2, -25.), cone=.945, air=1.))
    for x, y, a, b in RAKES:                                  # Light that runs down the great columns and throws shadows into their carvings.
        lamps.append(dict(at=(x + 6.4 * a, y + 6.4 * b, 27.), colour=COOL * POWER * 1.3, radius=26., aim=(-.36 * a, -.36 * b, -1.), cone=.93, air=0.))
    for lamp in lamps:
        aim = np.array(lamp['aim'], float)
        lamp['aim'] = aim / np.linalg.norm(aim)
        text += '\n[[placed]]\n' + ''.join(f'{k} = {line(v) if np.ndim(v) else round(float(v), 3)}\n' for k, v in lamp.items()) + 'reason = "Light that falls from far above."\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return len(lamps)


def chips(rng, middle, count, spread, size):
    """Broken stone on the floor round a place. Each piece is a small solid with sharp edges."""
    from scipy.spatial import ConvexHull
    out = []
    for _ in range(count):
        at = middle + rng.normal(0, spread, 2)
        if np.hypot(*(at - [148.1, 191.5])) < 2.5:            # No stones between the legs of the Star Map.
            continue
        wide = size * rng.lognormal(0, .55)
        p = rng.normal(0, 1, (11, 3))
        p = p / np.linalg.norm(p, axis=1)[:, None] * rng.uniform(.75, 1., (11, 1)) * [1, rng.uniform(.5, .9), rng.uniform(.3, .65)] * wide
        a = rng.uniform(0, 2 * np.pi)
        p[:, :2] = p[:, :2] @ [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
        hull = ConvexHull(p)
        f = p[hull.simplices]
        wrong = np.einsum('ij,ij->i', np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]), f.mean(1)) < 0
        f[wrong] = f[wrong][:, ::-1]
        out.append(f + [*at, 4.42 + .25 * wide])
    return out


def litter(meshes, offset):
    """Rubble under the fallen stones and at the places where the original paints patches of grit."""
    rng, rows = np.random.default_rng(15), []
    for m in meshes:
        p = np.asarray(m['points'], float) + offset
        if aside(p).min() > 9 or p[:, 2].max() > 6.5:
            continue
        if m['node'].startswith('stone'):
            rows += chips(rng, p.mean(0)[:2], 4, 1.1, .05)
        elif m['texture'] == 'lrk_rocky02':
            rows += chips(rng, p.mean(0)[:2], 70, 1.9, .045)
    return np.concatenate(rows)


def build(export, mod):
    for room in ROOMS:
        head, meshes = room_file.read(export / f'{room}.glb')
        offset = np.array(head['room_offset'])
        rubble = litter(meshes, offset) if room == ROOMS[0] else None
        grit = [m['kjk_index'] for m in meshes if m['texture'] == 'lrk_rocky02']
        meshes = [m for m in meshes if m['texture'] in PAINT]
        corners, owner = [], []
        for number, m in enumerate(meshes):
            f = np.asarray(m['faces'])
            p, uv, uv2 = (np.asarray(m[k], float)[f] for k in ('points', 'uv', 'uv2'))
            row = np.concatenate([p + offset, uv, uv2, np.zeros((len(f), 3, 1))], 2)
            _, area = building.flat_normals(row)
            row = row[area > 1e-7]
            su, sv = scales(row)
            row[..., 7] = np.clip(np.minimum(su, sv), .3, 7.)[:, None]
            corners.append(row), owner.append(np.full(len(row), number))
        c, o = np.concatenate(corners), np.concatenate(owner)
        tilted = np.array([m['node'].startswith(('cyl', 'pillar')) for m in meshes])
        lean = {k for k in np.flatnonzero(tilted) if leans(c[o == k][..., :3].reshape(-1, 3))}
        rings = rounds(c, o, [k for k in np.flatnonzero(tilted) if k not in lean])
        near = np.array([aside(c[o == k][..., :3].reshape(-1, 3)).min() < 13 for k in range(len(meshes))])
        fine = near & (room == ROOMS[0])
        textures = np.array([m['texture'] for m in meshes], object)
        out, owners, places, skins = [], [], [], []
        for texture in PAINT:
            sheet = SHEETS.get(texture)
            mine = np.flatnonzero(textures == texture)
            a, b, h = [], [], []
            for k in mine:
                x = c[o == k]
                z = np.zeros((len(x), 3))
                if k in rings:
                    x, z = turned(x, rings[k], sheet if near[k] else None, fine[k], 4 if near[k] else 2)
                elif sheet and near[k] and k not in lean:                       # The far side of the outer halls keeps flat stone with the painted bands.
                    x, z = panels(x, sheet, fine[k])
                a.append(x), b.append(np.full(len(x), k)), h.append(z)
            a, b, h = (np.concatenate(x) if x else np.zeros((0, 3)) for x in (a, b, h))
            if not len(a):
                continue
            if sheet:
                a = building.push(a, b, np.where(still(a, b), 0, h))
                uv = a[..., 3:5]
            elif texture in ('lrk_rock03', 'lrk_cave01'):
                parts, wear = [], {}
                for k in np.unique(b):                        # The stones that the player can walk up to have worn edges.
                    x = a[b == k]
                    low = x[..., 2].min()
                    if k not in rings and not tilted[k] and room == ROOMS[0] and low < 4.7 and x[..., 2].max() < 9 and aside(x[..., :3].reshape(-1, 3)).min() < 7.5 and near[k] and not meshes[k]['node'].startswith('stone') and np.ptp(x[..., 2]) > .3:
                        edges, open_ = hard_edges(x)
                        if edges:
                            x = finer(x, edges)
                            wear[k] = edges, open_
                    parts.append((x, np.full(len(x), k)))
                a, b = np.concatenate([x for x, _ in parts]), np.concatenate([k for _, k in parts])
                skin, uv = stone_skins(a, b, ~tilted, rings)
                for k, (edges, open_) in wear.items():
                    a[b == k] = chipped(a[b == k], edges, open_, 31, others=c[o != k][..., :3])
            else:
                uv = a[..., 3:5] * (.25 if texture == 'lrk_trim03' else .5)
            if texture not in ('lrk_rock03', 'lrk_cave01'):
                skin = np.full(len(a), PAINT[texture], object)
            out.append(a), owners.append(b), places.append(uv), skins.append(skin)
        c, o, uv, skin = (np.concatenate(x) for x in (out, owners, places, skins))
        _, area = building.flat_normals(c)
        c, o, uv, skin = (x[area > 1e-8] for x in (c, o, uv, skin))
        n = np.zeros((len(c), 3, 3))
        for number in range(len(meshes)):
            rows = o == number
            n[rows] = building.smooth_normals(c[rows], 40)
        other = np.array([hash_place(c[o == k]) for k in range(len(meshes))])[o] & np.isin(skin.astype(str), TWICE)
        skin[other] = [f'{s}2' for s in skin[other]]
        new = []
        print({str(k): int((skin == k).sum()) for k in np.unique(skin.astype(str))})
        for number, name in sorted(set(zip(o.tolist(), skin.tolist()))):
            m, rows = meshes[number], (o == number) & (skin == name)
            data = np.concatenate([c[rows][..., :3] - offset, n[rows], uv[rows], c[rows][..., 5:7]], 2).reshape(-1, 10)
            same, index = np.unique(np.round(data, 5), axis=0, return_inverse=True)
            normal = same[:, 3:6] / np.maximum(np.linalg.norm(same[:, 3:6], axis=1), 1e-9)[:, None]
            new.append(dict(name=f"{name}-{m['node']}", texture=name, template=m['kjk_index'], lightmap=m['lightmap'], points=same[:, :3], normals=normal, uv=same[:, 6:8], uv2=same[:, 8:10], faces=index.reshape(-1, 3)))
        if rubble is not None:
            ground = [(m, (np.asarray(m['points'], float) + offset)[np.asarray(m['faces'])], np.asarray(m['uv2'], float)[np.asarray(m['faces'])]) for m in meshes if m['texture'] == 'lrk_flr01']
            groups = {}
            spot = rubble.mean(1)[:, :2]
            for m, p, light in ground:
                for tri, uv2 in zip(p, light):
                    if np.ptp(tri[:, 2]) > .05 or abs(tri[0, 2] - 4.42) > .1:
                        continue
                    fit = np.linalg.pinv(np.c_[tri[:, :2], np.ones(3)])
                    share = np.c_[spot, np.ones(len(spot))] @ fit
                    inside = (share > 0).all(1)
                    if inside.any():
                        groups.setdefault(m['kjk_index'], (m, []))[1].append((rubble[inside], np.repeat((share[inside] @ uv2)[:, None], 3, 1)))
            for m, parts in groups.values():
                x, light = (np.concatenate(q).reshape(-1, k) for q, k in zip(zip(*parts), (3, 2)))
                n = np.repeat(building.flat_normals(x.reshape(-1, 3, 3))[0], 3, 0)
                new.append(dict(name=f"rui_rubble-{m['node']}", texture='rui_ashlar', template=m['kjk_index'], lightmap=m['lightmap'], points=x - offset, normals=n, uv=(x[:, :2] + x[:, 2:]) / 2.5, uv2=light, faces=np.arange(len(x)).reshape(-1, 3)))
        if room == ROOMS[0]:
            roof = next(m for m in meshes if m['texture'] == 'lrk_flr01' and np.asarray(m['points'])[:, 2].max() + offset[2] > 27)
            for k, (skin, p, f) in enumerate(wells()):
                x = p[f].reshape(-1, 3)
                n = np.repeat(building.flat_normals(x.reshape(-1, 3, 3))[0], 3, 0)
                lit = dict(lightmap=roof['lightmap'], uv2=np.repeat(np.asarray(roof['uv2'], float)[:1], len(x), 0)) if skin != 'rui_sky' else {}
                new.append(dict(name=f'{skin}-well{k}', texture=skin, template=roof['kjk_index'], points=x - offset, normals=n, uv=(x[:, :2] + x[:, 2:]) / TILE, faces=np.arange(len(x)).reshape(-1, 3)) | lit)
        path = mod / 'rooms' / f'{room}.glb'
        path.parent.mkdir(parents=True, exist_ok=True)
        room_file.write(path, sorted({m['kjk_index'] for m in meshes} | set(grit)), new, small=True)
        count = lambda name: sum(len(m['faces']) for m in new if m['texture'] == name)
        print(room, len(c), 'triangles,', len(rings), 'round parts,', round(path.stat().st_size / 1e6, 1), 'MB', {k: count(k) for k in sorted({m['texture'] for m in new})})
    print(light_file(mod / 'lights/danm15.toml', LEVELS), 'lamps')


LEVELS = {'m15aa_01a': .140, 'm15aa_02a': .060}

if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))
