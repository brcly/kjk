"""The inside of the Sandral estate (`danm16`).

    estate.py <exported original rooms> <mod folder> [rooms]

The original paints slats, louvres, sunken panels and coffers on flat faces. This builder keeps every wall, beam and bench where it stands,
cuts the faces along the painted lines and gives each line its real depth. All relief rises out of the original face, so nothing opens a gap.
The lamps and the beds are built new in the places of the old ones. `estate_paint.py` paints the materials.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import building  # noqa: E402
import courtyard  # noqa: E402
import land  # noqa: E402
import room_file  # noqa: E402
from building import cut, flat_normals, metres, push, smooth_normals, whole  # noqa: E402

BEVEL = dict(lts_unwal07=.016, lda_trim02=.010, lda_wall04=.009, lda_trim01=.003, lda_trim03=.008, lda_stone02=.012, lda_wall02=.010, lda_window01=.002, lda_wall05=.010, lda_trim04=.006, thin_pipes=.003, claw=.007)
BACK = ('lts_unwal07', 'lda_trim02', 'lda_wall02', 'lda_stone02')
FLAT = ('coil', 'lda_wall03', 'lda_grate02', 'lda_flr05', 'lda_flr09', 'lda_lite01')
TILE = dict(est_wood=2.4, est_gap=2.4, est_rug=1.5, est_mat=1.5, est_metal=2.0, est_concrete=4.0, est_plaster=4.0, est_slat=2.4, est_stone=3.0, dan_red_a=4.0, est_planter=4.0, est_cloth=1.2, est_linen=1.2, est_copper=1.5, est_hose=.5)
SHEET = ('est_tiles', 'est_pebble', 'est_pipes', 'est_crate', 'est_panel', 'dan_window', 'est_window', 'est_strip', 'est_steel')       # These lie where the original's picture lies.
GLOW = ('est_lamp', 'est_strip', 'dan_window', 'est_black')


def rows_of(c, axis, marks, per=1.):
    """Cuts at the places `marks` of every repeat and returns the height there. `marks` are (place, height) from 0 to 1."""
    at, high = np.array(marks, float).T
    turns = whole(c[..., axis].min() * per, c[..., axis].max() * per)
    return [(t + a) / per for t in turns for a in at if 0 < a < 1] + [t / per for t in turns], lambda x: np.interp(x * per - np.floor(x.mean(1) * per)[:, None], at, high)


def slats(c, o):
    """Six upright boards to a repeat, with dark gaps between them."""
    marks = [(0, .004), (.14, .004), (.15, .020), (.20, .026), (.50, .028), (.80, .026), (.85, .020), (.86, .004), (1, .004)]
    lines, height = rows_of(c, 3, marks, 6)
    c, o = cut(c, o, lambda x: x[..., 3], lines)
    h = height(c[..., 3])
    return c, o, h, np.where(h.max(1) < .005, 'est_gap', 'est_slat').astype(object)


def louvres(c, o, top=1., pitch=1 / 6, shift=.02):
    """Level boards that lean outward like the boards of a ship. `top` is the place of the upper edge on the picture."""
    place = lambda x: (top - x[..., 4]) / pitch - shift * 6 * pitch
    s = place(c)
    marks = [(0, .012), (.03, .018), (.70, .038), (.75, .036), (.77, .004), (.98, .004)]
    lines = [t + a for t in whole(s.min(), s.max()) for a, _ in marks]
    c, o = cut(c, o, place, lines)
    s = place(c)
    at, high = np.array(marks + [(1, .012)], float).T
    h = np.interp(s - np.floor(s.mean(1))[:, None], at, high)
    return c, o, h, np.where(h.max(1) < .013, 'est_gap', 'est_wood').astype(object)


def ramp(x, a, b):
    return np.clip((x - a) / (b - a), 0, 1)


def mouldings(c, o):
    """Concrete with two mouldings, two rows of sunken fields and a row of raised blocks that grow narrower to the top.

    A face that ends in the middle of a row keeps that row flat. Its edge would have teeth otherwise."""
    of, o = o, np.arange(len(o))
    tall = 1 - (c[..., 4] - np.floor(c[..., 4].mean(1) + 1e-6)[:, None])
    ends = np.stack([tall.min(1), tall.max(1)])
    halved = np.stack([((ends > a + .002) & (ends < b - .002)).any(0) for a, b in ((0, .125), (.125, .240), (.283, .345), (.407, .469), (.530, .716))])
    y = lambda x: np.floor(x[..., 4].mean(1))[:, None] + 1 - x[..., 4]
    lines = [0, .012, .020, .085, .100, .112, .125, .140, .215, .230, .240, .283, .290, .338, .345, .407, .414, .462, .469, .530, .540, .708, .716]
    c, o = cut(c, o, lambda x: x[..., 4], [t + 1 - a for t in whole(c[..., 4].min() - 1, c[..., 4].max()) for a in lines])
    where = y(c).mean(1)
    fields, blocks = ((where > .283) & (where < .345)) | ((where > .407) & (where < .469)), (where > .530) & (where < .716)
    parts, owners = [c[~fields & ~blocks]], [o[~fields & ~blocks]]
    turns = whole(c[..., 3].min(), c[..., 3].max())
    a, b = cut(c[fields], o[fields], lambda x: x[..., 3], [t + u for t in turns for u in (.014, .019, .475, .480, .516, .521, .977, .982)])
    parts.append(a), owners.append(b)
    a, b = c[blocks], o[blocks]
    base = np.floor(a[..., 4].mean(1)) if len(a) else a
    edge = lambda x, left: (1 - (x[..., 4] - np.floor(x[..., 4].mean(1))[:, None]) - .530) / .186 * (-.020 if left else .020)
    for left in (True, False):
        for deep in (0, .010):
            first = (.048 + deep) if left else (.208 - deep)
            a, b = cut(a, b, lambda x: x[..., 3] - edge(x, left), [t + first + .2487 * k for t in turns for k in range(4)])
    parts.append(a), owners.append(b)
    c, o = np.concatenate(parts), np.concatenate(owners)
    v, where = y(c), y(c).mean(1)
    fields, blocks = ((where > .283) & (where < .345)) | ((where > .407) & (where < .469)), (where > .530) & (where < .716)
    h = np.interp(v, [0, .012, .020, .085, .100, .112, .125, .140, .215, .230, .240], [0, 0, .020, .026, .010, .004, .010, .024, .020, .004, 0])
    u = (c[..., 3] - np.floor(c[..., 3].mean(1))[:, None])
    half = np.minimum(ramp(v, .283, .290), ramp(.345 - v, 0, .007)) + np.minimum(ramp(v, .407, .414), ramp(.469 - v, 0, .007))
    side = np.maximum(np.minimum(ramp(u, .014, .019), ramp(-u, -.480, -.475)), np.minimum(ramp(u, .516, .521), ramp(-u, -.982, -.977)))
    h = np.where(fields[:, None], -.022 * half * side, h)
    k = np.floor((c[..., 3] - .0) / .2487 - np.floor(c[..., 3].mean(1))[:, None] * 0).astype(float)
    k = np.clip(np.floor((u.mean(1) - .004) / .2487), 0, 3)[:, None]
    w, lean = u - .2487 * k, (v - .530) / .186 * .020
    rise = np.minimum(ramp(w, .048 - lean, .058 - lean), ramp(-w, -(.208 + lean), -(.198 + lean)))
    rise = np.minimum(rise, np.minimum(ramp(v, .530, .540), ramp(.716 - v, 0, .008)))
    h = np.where(blocks[:, None], .028 * rise, h)
    row = np.select([where < .125, where < .262, where < .376, where < .5], [0, 1, 2, 3], 4)
    return c, of[o], np.where(halved[row, o][:, None], 0, h), np.full(len(c), 'est_concrete', object)


def beams(c, o):
    """Painted metal beams with pressed grooves."""
    marks = [(0, 0), (.125, 0), (.135, .008), (.150, .008), (.160, 0), (.290, 0), (.300, -.010), (.335, -.010), (.345, 0), (.405, 0), (.412, -.006), (.428, -.006), (.435, 0), (.455, .006), (.535, .006), (.545, -.014),
             (.580, -.014), (.592, 0), (.640, .004), (.715, .004), (.725, -.014), (.750, -.014), (.760, .004), (.800, .004), (.812, -.014), (.845, -.014), (.855, 0), (.925, 0), (.935, -.010), (.965, -.010), (.975, 0), (1, 0)]
    c, o = cut(c, o, lambda x: x[..., 4], [t + 1 - a for t in whole(c[..., 4].min() - 1, c[..., 4].max()) for a, _ in marks])
    at, high = np.array(marks).T
    return c, o, np.interp(np.floor(c[..., 4].mean(1))[:, None] + 1 - c[..., 4], at, high), np.full(len(c), 'est_metal', object)


def joined(c, o):
    """Concrete panels. A groove runs between them at each whole number of the picture."""
    c, o = cut(c, o, lambda x: x[..., 3], [x + d for x in whole(c[..., 3].min(), c[..., 3].max()) for d in (-.010, -.006, .006, .010)])
    return c, o, np.where(abs((c[..., 3] + .5) % 1 - .5) < .0075, -.016, 0), np.full(len(c), 'est_panel', object)


def mixed(c, o, meshes):
    """The sheet `lda_trim01`, which holds red stone, louvres, windows, pipes and the panels of the crates."""
    c, o = cut(c, o, lambda x: x[..., 4], [t + a for t in whole(c[..., 4].min(), c[..., 4].max()) for a in (.25, .5, .752)])
    low = np.array([m['corners'][..., 4].min() for m in meshes])[o]
    high = np.array([m['corners'][..., 4].max() for m in meshes])[o]
    v, u = c[..., 4].mean(1) % 1, c[..., 3].mean(1) % 1
    clamp = (abs(low - .04) < .012) & (high > .6)
    strip = (high - low < .2) & (low > .5)
    louvre = ~clamp & ~strip & (v > .5) & (v < .752)
    paint = np.select([clamp & (v < .5), clamp | strip, v > .752, v > .5, v > .25, u < .5], ['est_metal', 'est_wood', 'dan_red_a', 'est_wood', 'est_window', 'est_pipes'], 'est_crate').astype(object)
    a, b, h, skin = louvres(c[louvre], o[louvre], .750, .0405, 0) if louvre.any() else (c[:0], o[:0], np.zeros((0, 3)), paint[:0])
    return np.concatenate([a, c[~louvre]]), np.concatenate([b, o[~louvre]]), np.concatenate([h, np.zeros((int((~louvre).sum()), 3))]), np.concatenate([skin, paint[~louvre]])


def skirts(before, after, owner, height):
    """Closes the open edges of a mesh where the relief lifted them off their old place."""
    edge = np.stack([before[:, [0, 1, 2]], before[:, [1, 2, 0]]], 2).reshape(-1, 2, 7)
    moved = np.stack([after[:, [0, 1, 2]], after[:, [1, 2, 0]]], 2).reshape(-1, 2, 7)
    lift = abs(np.stack([height[:, [0, 1, 2]], height[:, [1, 2, 0]]], 2).reshape(-1, 2)).max(1)
    who, face = np.repeat(owner, 3), np.repeat(np.arange(len(owner)), 3)
    key = np.c_[np.tile(who[:, None], 2).reshape(-1), np.round(edge[..., :3].reshape(-1, 3) / .0015)].astype(np.int64)
    spot = np.unique(key, axis=0, return_inverse=True)[1].reshape(-1, 2)
    pair = np.sort(spot, 1)
    _, same, count = np.unique(pair, axis=0, return_inverse=True, return_counts=True)
    open_ = (count[same.reshape(-1)] == 1) & (lift > 1e-4) & (spot[:, 0] != spot[:, 1])
    a, b, A, B = edge[open_, 0], edge[open_, 1], moved[open_, 0], moved[open_, 1]
    return np.concatenate([np.stack([a, b, B], 1), np.stack([a, B, A], 1)]), np.tile(who[open_], 2), np.tile(face[open_], 2)


def islands(faces, points):
    """The numbers of the triangles of each connected piece."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    spot = np.unique(np.round(points / .0015).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)[faces]
    n = spot.max() + 1
    label = connected_components(coo_matrix((np.ones(len(spot) * 2), (spot[:, [0, 1]].reshape(-1), spot[:, [1, 2]].reshape(-1))), (n, n)), False)[1]
    return [np.flatnonzero(label[spot[:, 0]] == k) for k in np.unique(label[spot[:, 0]])]


def sail(points):
    """One half of a lamp: a curved shade of white glass that grows out of a metal collar. `points` are the corners of the old one."""
    p = np.unique(np.round(points, 4), axis=0)
    # The long axis runs from the collar, which has four corners at one end, to the tip, which has two.
    for axis in range(3):
        for end in (p[:, axis].min(), p[:, axis].max()):
            four = p[abs(p[:, axis] - end) < .004]
            far = p[abs(p[:, axis] - (p[:, axis].min() + p[:, axis].max() - end)) < .004]
            if len(four) == 4 and len(far) == 2:
                break
        else:
            continue
        break
    else:
        return None
    way = (far.mean(0) - four.mean(0)) * (np.arange(3) == axis)
    long = np.linalg.norm(way)
    way = way / long
    across = far[1] - far[0]
    tip, across = np.linalg.norm(across) / 2, across / np.linalg.norm(across)
    out = np.cross(way, across)
    back = four[np.argsort(np.linalg.norm(four - far.mean(0) - (-long) * way, axis=1))[:2]].mean(0)       # The middle of the edge at the wall.
    out *= np.sign(out @ (four.mean(0) - back))
    deep, half = 2 * abs(out @ (four.mean(0) - back)), np.ptp(four @ across) / 2
    t = np.sin(np.linspace(0, np.pi / 2, 21))
    ring = np.linspace(-1, 1, 19)
    T, S = np.meshgrid(t, ring, indexing='ij')
    d = deep * np.sqrt(np.clip(1 - T ** 2.15, 0, 1))
    w = half + (tip - half) * T ** 1.6
    bend = np.clip(1 - abs(S) ** 3.2, 0, 1) ** (1 / 2.2)                    # A flat front with round shoulders.
    glass = back + (T * long)[..., None] * way + (np.sign(S) * abs(S) ** .9 * w)[..., None] * across + (d * bend)[..., None] * out
    from shapes import grid_parts
    parts = [dict(points=glass, way=out, paint='est_lamp')]
    lip = []
    for shift, grow in ((-.004, .006), (.030, .006), (.034, .0)):            # The collar.
        lip.append(back + shift * way + ((half + grow) * np.sign(ring) * abs(ring) ** .9)[:, None] * across + (((deep + grow) * np.clip(1 - abs(ring) ** 3.2, 0, 1) ** (1 / 2.2)))[:, None] * out)
    parts.append(dict(points=np.array(lip), way=out, paint='est_metal'))
    return parts


def sheet_triangles(grid, way):
    """Triangles and smooth normals of a grid of points. They face to the side of `way`."""
    n, m = grid.shape[:2]
    k = np.arange(n * m).reshape(n, m)
    f = np.concatenate([np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:]], -1).reshape(-1, 3), np.stack([k[:-1, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 3)])
    p = grid.reshape(-1, 3)
    c = p[f]
    c = c[flat_normals(c)[1] > 1e-9]
    if (flat_normals(c)[0] @ way).sum() < 0:
        c = c[:, ::-1]
    return c


def fold(x, y, seed):
    """Soft folds of cloth, about 1 cm high."""
    rng, out = np.random.default_rng(seed), 0
    for _ in range(30):
        a, k = rng.uniform(0, 2 * np.pi), rng.uniform(7, 24)
        s = (x * np.cos(a) + y * np.sin(a)) * k + rng.uniform(0, 7) + .8 * np.sin((y * np.cos(a) - x * np.sin(a)) * rng.uniform(3, 7) + rng.uniform(0, 7))
        out = out + (1 - abs(np.sin(s / 2))) ** 3 / k * rng.uniform(.3, 1)
    return out * .14


def wrinkles(x, y, seed, count=26):
    """Long wrinkles of a heavy blanket. Each one is a curved ridge that is steep on one side and fades at its ends."""
    rng, out = np.random.default_rng(seed + 5), 0
    for _ in range(count):
        a, bend = rng.normal(.75, .45) * rng.choice([1, 1, -1]), rng.uniform(-.9, .9)
        dx, dy = x - rng.uniform(x.min(), x.max()), y - rng.uniform(y.min(), y.max())
        along, off = dx * np.cos(a) + dy * np.sin(a), dy * np.cos(a) - dx * np.sin(a)
        off = off - bend * along ** 2
        steep, soft, long = rng.uniform(.012, .022), rng.uniform(.035, .075), rng.uniform(.16, .42)
        out = out + rng.uniform(.006, .015) * np.exp(-(off / np.where(off > 0, steep, soft)) ** 2 - (along / long) ** 4)
    return out


def bed(points, seed):
    """A mattress under a blanket with folds, a turned sheet and two pillows. It fills the box of the old one."""
    low, high = points.min(0), points.max(0)
    # The raised pillow of the old bed is at the head.
    top = points[points[:, 2] > high[2] - .02].mean(0)
    size = high - low
    along = 0 if size[0] > size[1] else 1
    head_low = top[along] < (low[along] + high[along]) / 2
    long, wide = size[along], size[1 - along]

    def place(s, w, z):
        out = np.empty(np.broadcast(s, w, z).shape + (3,))
        out[..., along] = low[along] + s if head_low else high[along] - s
        out[..., 1 - along] = (low + high)[1 - along] / 2 + w
        out[..., 2] = z
        return out
    parts, up = [], np.array([0, 0, 1.])
    deck = low[2] + .17

    def cover(start, end, lift, paint, folds, hang, out=0.):
        """A cloth over the mattress. Its sides hang down by `hang`."""
        r = .055
        w = np.r_[np.full(8, -wide / 2) + 0, np.linspace(-wide / 2 + r, wide / 2 - r, 61), np.full(8, wide / 2)]
        side = np.r_[np.linspace(1, 0, 8), np.zeros(61), np.linspace(0, 1, 8)]
        s = np.r_[np.linspace(start, end - r, 96), np.full(8, end)]
        foot = np.r_[np.zeros(96), np.linspace(0, 1, 8)]
        S, W = np.meshgrid(s, w, indexing='ij')
        A, B = np.meshgrid(foot, side, indexing='ij')
        down = np.maximum(A, B)
        calm = np.clip(np.minimum(end - S, wide / 2 - abs(W)) / .10, .15, 1)            # The edges lie flat.
        bump = folds * (wrinkles if paint == 'est_cloth' else fold)(S, W, seed) * calm if folds else 0
        drop = np.where(down > 0, r * .35 + down * hang, 0)
        swell = np.where(down > 0, (.012 + .5 * bump) * np.sin(np.clip(down, 0, 1) * np.pi * .8), 0)
        z = deck + lift + .020 * (1 - (2 * W / wide) ** 4) * (down == 0) + np.where(down > 0, 0, bump) - drop
        g = place(S + swell * (A > 0), W + np.sign(W) * (swell + out) * (B > 0), z)
        parts.append(dict(points=g, way=up, paint=paint))
    cover(.0, .76, .0, 'est_linen', .25, .165)
    cover(.58, long, .018, 'est_cloth', 1., .175, .008)
    cover(.52, .76, .027, 'est_linen', 1., .10, .014)
    for k in (-1, 1):                                          # The pillows.
        a, b = np.meshgrid(np.linspace(-1, 1, 33), np.linspace(-1, 1, 33), indexing='ij')
        rise = (np.clip(1 - abs(a) ** 2.6, 0, 1) * np.clip(1 - abs(b) ** 2.6, 0, 1)) ** .55
        pinch = 1 - .07 * (a * b) ** 2 - .05 * (1 - abs(a * b))
        x, y = .27 + a * .20 * pinch, k * (wide / 4 - .012) + b * (wide / 4 - .035) * pinch
        for way in (1, -1):
            parts.append(dict(points=place(x, y, deck + .065 + way * (.060 * rise + .35 * fold(x, y, seed + k) * rise * (way > 0))), way=way * up, paint='est_linen'))
    return parts


def copper(c, o):
    """The red-brown metal of the benches, with a lip along each edge."""
    marks = [(0, .002), (.03, .006), (.20, .006), (.225, -.004), (.25, -.004), (.28, 0), (.74, 0), (.78, .005), (.97, .005), (1, .002)]
    c, o = cut(c, o, lambda x: x[..., 4], [t + 1 - a for t in whole(c[..., 4].min() - 1, c[..., 4].max()) for a, _ in marks])
    at, high = np.array(marks).T
    return c, o, np.interp(np.floor(c[..., 4].mean(1))[:, None] + 1 - c[..., 4], at, high), np.full(len(c), 'est_copper', object)


# The Enclave has the same pictures under other names.
SAME = dict(lda_flr11='lda_flr05', lda_flr12='lda_flr09', lda_unwal07='lts_unwal07', lda_grate01='lda_grate02')
WORK = {'lda_trim04': copper, 'lda_wall03': slats, 'lda_grate02': louvres, 'lda_trim02': mouldings, 'lda_trim03': beams, 'lda_wall02': joined}
PLAIN = dict(lts_unwal07='est_concrete', lda_wall04='est_wood', lda_stone02='est_stone', lda_flr05='est_pebble', lda_flr09='est_tiles', lda_wall05='est_plaster', lda_lite01='est_strip', thin_pipes='est_metal', claw='est_steel', coil='est_coil')
SKY_LAMP = (.62, .55, .43)
DIM = [((45.4, 55.9, 9.8), (0., -.93, -.37), 2.6, 5.5), ((45.4, 67.9, 9.8), (0., .93, -.37), 2.6, 5.5), ((43.4, 63.3, 9.9), (-.8, 0., -.6), 3.2, 5.)]      # The doors and the chests of the control room, which the original's hidden lamps light.
# The claws of the droid workshop. Their heads are stacks of plates.
CLAWS = ('clamp1center', 'clamp1holder', 'clamp1r', 'clamp1l', 'clamp2center', 'clamp2holder', 'clamp2', 'object5007', 'otherclamps', 'object5010')
GONE = ('lkofx_clouds', 'lda_gobo1')                         # Painted light. The engine now draws the real light in the air.


def place_on(name, a, flat, grain):
    """Where the paint lies on each corner."""
    if name == 'est_crate':
        return np.stack([(a[..., 3] - .5) * 2, a[..., 4] * 4], -1)
    if name in ('est_pipes', 'est_coil'):
        return a[..., 3:5] * 2
    if name in SHEET:
        return a[..., 3:5]
    uv = metres(a, flat)
    if name in ('est_wood', 'est_slat'):                                   # On a level board the grain follows the longest edges, whichever way the board lies.
        level = np.flatnonzero(abs(flat[:, 2]) > .8)
        if len(level):
            p = a[level][..., :2]
            e = (p[:, [1, 2, 0]] - p).reshape(-1, 2)
            turn = .5 * np.angle(((e[:, 0] + 1j * e[:, 1]) ** 2 * np.linalg.norm(e, axis=1)).sum())
            uv[level] = p @ np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
            grain = grain.copy()
            grain[level] = True
    if name in ('est_wood', 'est_slat', 'est_gap'):                      # The grain runs along each board.
        uv = np.where(grain[:, None, None], uv[..., ::-1], uv)
    return uv / TILE[name]


def scale_of(c):
    """How many metres one repeat of the picture covers."""
    a, b = c[:, 1, 3:5] - c[:, 0, 3:5], c[:, 2, 3:5] - c[:, 0, 3:5]
    return (2 * flat_normals(c)[1].sum() / max(abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum(), 1e-9)) ** .5


def room(job):
    export, mod, file = job
    head, all_ = room_file.read(file)
    offset = np.array(head['room_offset'], float)
    meshes, hide, new = [], [], []
    number = 0
    for m in all_:
        f = np.asarray(m['faces'])
        if not len(f):
            continue
        picture = str(m['texture']).lower()
        picture = SAME.get(picture, picture)
        if picture in GONE:
            hide.append(m['kjk_index'])
        if m['node'].split(':')[-1] in CLAWS and picture in ('lda_trim03', 'lda_window01'):
            picture = {'lda_trim03': 'claw', 'lda_window01': 'coil'}[picture]
        if m['node'].endswith('loft31'):                        # The hoses are built new.
            continue
        if picture in BEVEL or picture in FLAT:
            c = np.concatenate([np.asarray(m['points'], float)[f] + offset, np.asarray(m['uv'], float)[f], np.asarray(m['uv2'], float)[f] if m['uv2'] is not None else np.zeros((len(f), 3, 2))], 2)
            good = flat_normals(c)[1] > 1e-7
            c = c[good]
            if np.ptp(c[..., 3:5].reshape(-1, 2), axis=0).max() > 40:       # The bars of the cell have a picture that repeats 906 times.
                c[..., 3:5] = .05
            if picture == 'lda_trim03' and scale_of(c) < .3:                          # Thin pipes stay smooth.
                picture = 'thin_pipes'
            meshes.append(dict(m=m, picture=picture, corners=c))
            hide.append(m['kjk_index'])
    made = [(m, x) for m in all_ for x in new_parts(m, offset)]
    hide += sorted({m['kjk_index'] for m, _ in made})
    c, o = np.concatenate([x['corners'] for x in meshes]), np.concatenate([np.full(len(x['corners']), k) for k, x in enumerate(meshes)])
    hard = np.array([x['picture'] in BEVEL for x in meshes])
    a, b = building.bevelled(c[hard[o]], o[hard[o]], [BEVEL.get(x['picture'], 0) for x in meshes])
    c, o = np.concatenate([a, c[~hard[o]]]), np.concatenate([b, o[~hard[o]]])
    kind = np.array([x['picture'] for x in meshes])[o]
    groups = {}
    for picture in np.unique(kind):
        a, b = c[kind == picture], o[kind == picture]
        if picture == 'lda_trim01':
            a, b, h, paint = mixed(a, b, meshes)
            if file.stem == courtyard.ROOM:                  # The planters, with a joint between their plates.
                rows = paint == 'dan_red_a'
                p, q = cut(a[rows], b[rows], lambda x: x[..., 3], [x + d for x in whole(a[rows][..., 3].min(), a[rows][..., 3].max()) for d in (-.006, -.003, .003, .006)])
                a, b = np.concatenate([a[~rows], p]), np.concatenate([b[~rows], q])
                h = np.concatenate([h[~rows], np.where(abs((p[..., 3] + .5) % 1 - .5) < .0045, -.016, 0)])
                paint = np.concatenate([paint[~rows], np.full(len(p), 'est_planter', object)])
        elif picture == 'lda_window01':
            a, b = cut(a, b, lambda x: x[..., 4], [t + .5 for t in whole(a[..., 4].min(), a[..., 4].max())] + list(whole(a[..., 4].min(), a[..., 4].max())))
            h, paint = None, np.where(a[..., 4].mean(1) % 1 > .5, 'dan_window', 'est_pipes').astype(object)
            crate = (paint == 'dan_window') & np.array([len(x['m']['faces']) > 100 for x in meshes])[b]
            dark = (paint == 'dan_window') & np.array([x['corners'][..., 4].max() > 1.3 for x in meshes])[b]
            paint[crate | dark] = 'est_window'              # The windows of the crates and the slots in the Enclave's ceilings have no light of their own.
            base = np.floor(a[crate][..., 4].mean(1))[:, None]
            a[crate, :, 4] = (a[crate][..., 4] - base - .5) / 2 + .25
        elif picture in WORK:
            a, b, h, paint = WORK[picture](a, b)
            if picture == 'lda_grate02':                     # The vents of the towers are plain concrete.
                paint[(paint == 'est_wood') & np.array([x['m']['node'].endswith('vents') for x in meshes])[b]] = 'est_concrete'
        else:
            h, paint = None, np.full(len(a), PLAIN[picture], object)
            if picture == 'lda_wall04':                      # The red mat on the floor of the cell.
                paint[(flat_normals(a)[0][:, 2] > .9) & (a[..., 2].max(1) < 7.56)] = 'est_rug'
                paint[(paint == 'est_rug') & (a[..., 2].max(1) < 4.95)] = 'est_mat'        # The mat of the Enclave's training room.
        flat = flat_normals(a)[0]
        # Boards: the grain follows the longer side of each piece. Louvres always lie level.
        up = np.ptp(a[..., 2], 1)
        level = np.linalg.norm(np.ptp(a[..., :2], 1), axis=1)
        grain = np.full(len(a), True) if picture in ('lda_grate02', 'lda_trim01') else np.full(len(a), False) if picture == 'lda_wall03' else level > up
        if h is not None:
            moved = push(a, b, h)
            skirt, who, face = skirts(a, moved, b, h)
            a, b, paint, grain = np.concatenate([moved, skirt]), np.concatenate([b, who]), np.concatenate([paint, np.where(paint[face] == 'est_gap', 'est_slat' if picture == 'lda_wall03' else 'est_wood', paint[face])]), np.concatenate([grain, grain[face]])
            flat = np.concatenate([flat, flat_normals(skirt)[0]])
        good = flat_normals(a)[1] > 1e-7
        a, b, paint, flat, grain = (x[good] for x in (a, b, paint, flat, grain))
        n = np.empty((len(a), 3, 3))
        for k in np.unique(b):
            n[b == k] = smooth_normals(a[b == k], 38)
        for name in np.unique(paint.astype(str)):
            rows = paint == name
            uv = place_on(name, a[rows], flat[rows], grain[rows])
            for k in np.unique(b[rows]):
                w = b[rows] == k
                groups[k, name] = a[rows][w], n[rows][w], uv[w]
    # The rounded edges leave thin slits where two parts meet. The old faces stand behind them, just deeper than the rounding, and close the slits.
    for k, x in enumerate(meshes):
        if x['picture'] in BACK:
            a = x['corners']
            a = a[flat_normals(a)[1] > 1e-6]
            if not len(a):
                continue
            flat = flat_normals(a)[0]
            a = a.copy()
            a[..., :3] -= flat[:, None] * (BEVEL[x['picture']] * 1.05 + .001)
            behind = a, np.repeat(flat[:, None], 3, 1), place_on('est_concrete', a, flat, np.zeros(len(a), bool))
            old = groups.get((k, 'est_concrete'))
            groups[k, 'est_concrete'] = behind if old is None else tuple(np.concatenate(y) for y in zip(old, behind))
    lit = [x for x in meshes if x['m']['lightmap']]
    for (k, name), (a, n, uv) in groups.items():
        m, uv2 = meshes[k]['m'], a[..., 5:7]
        if not m['lightmap'] and name not in GLOW:              # The engine lights such a mesh as if it stood in the dark. It takes the light of the nearest wall.
            light = near_light(a[..., :3], lit)
            m, uv2 = light['m'], light_places(a[..., :3], light)
        add(new, m, name, a[..., :3] - offset, n, uv, None if name in GLOW else uv2)
    for m in all_:
        if m['texture'] is None and len(m['faces']) and not file.stem.startswith('m16') and file.stem != courtyard.ROOM:
            # The black box round the room. The bake and the sun's shadow do not see a mesh without a picture, so its sides stand here again. They stop the evening sun behind the walls.
            a = np.asarray(m['points'], float)[np.asarray(m['faces'])]
            a = a[(flat_normals(a)[1] > 1e-7)]
            a = a[abs(flat_normals(a)[0][:, 2]) < .5]
            add(new, meshes[0]['m'], 'est_black', a, np.repeat(flat_normals(a)[0][:, None], 3, 1), np.zeros((len(a), 3, 2)), None)
    for m, part in made:
        a = part['triangles'] if 'triangles' in part else sheet_triangles(part['points'], part['way'])
        light = m if m['lightmap'] else near_light(a, lit)
        uv2 = None if part['paint'] in GLOW else light_places(a, light)
        owner = m if m['lightmap'] or part['paint'] in GLOW else light['m']
        uv = metres(a, flat_normals(a)[0]) / TILE.get(part['paint'], .5)
        add(new, owner, part['paint'], a - offset, smooth_normals(a, 60), uv, uv2)
    if file.stem == courtyard.ROOM:
        more, gone = courtyard.parts(Path(export), all_, offset)
        new += more
        hide += gone
    if file.stem == courtyard.COUNCIL:
        more, gone = courtyard.grown(Path(export), file.stem, offset)
        new += more
        hide += gone
    if file.stem == 'm16aa_01a':
        new.append(shell(export, all_, offset))
        tree, number = trunks(export, offset)
        new.append(tree)
        hide.append(number)
    for m in all_:
        if m['texture'] == 'lda_ivy02' and len(m['faces']):
            hide.append(m['kjk_index'])
            for a in roots(m, offset):
                flat = flat_normals(a)[0]
                a[..., :3] += flat[:, None] * .012
                uv2, owner = lower_light(a, flat, lit)
                for k in np.unique(owner):
                    w = owner == k
                    add(new, lit[k]['m'], 'est_root', a[w][..., :3] - offset, np.repeat(flat[w][:, None], 3, 1), metres(a[w], flat[w]) / 1.5, uv2[w])
    new = merged(new)
    path = Path(mod) / 'rooms' / f'{file.stem}.glb'
    path.parent.mkdir(parents=True, exist_ok=True)
    if file.stem == courtyard.ROOM:                         # A file can have 32 MB at most, so the ship has a file of its own.
        ship = [m for m in new if m['texture'].startswith(('eh_', 'leh_'))]
        new = [m for m in new if not m['texture'].startswith(('eh_', 'leh_'))]
        (path.parent / file.stem).mkdir(exist_ok=True)
        # Classic lighting does not read this file. The original ship is therefore hidden here and not in the room's file, or there would be no ship.
        old = {m['kjk_index'] for m in all_ if m['node'].split(':')[-1] in courtyard.hawk.REPLACED}
        room_file.write(path.parent / file.stem / 'hawk.glb', sorted(old), ship, small=True)
        hide = [k for k in hide if k not in old]
    room_file.write(path, sorted(set(hide)), new, small=True)
    return file.stem, sum(len(m['faces']) for m in new), round(path.stat().st_size / 1e6, 1)


def build(export, mod, only=(), rooms='m16aa_*.glb'):
    jobs = [(export, mod, file) for file in sorted(Path(export).glob(rooms)) if not file.stem.endswith('set') and (not only or file.stem[-3:] in only)]
    with ProcessPoolExecutor(5) as pool:
        for name, count, size in pool.map(room, jobs):
            print(name, count, 'triangles,', size, 'MB', flush=True)


def sky_lamps(export, mod):
    """One soft lamp high in each skylight, every five metres. The original paints a beam of light there."""
    text = (HERE / 'mod/lights/danm16.toml').read_text()
    lamps = []
    for file in sorted(Path(export).glob('m16aa_*.glb')):
        head, meshes = room_file.read(file)
        for m in meshes:
            if m['texture'] != 'lkofx_clouds' or not len(m['faces']):
                continue
            p, f = np.asarray(m['points'], float) + head['room_offset'], np.asarray(m['faces'])
            boxes_ = []                                          # The flat pictures of one beam cross one another.
            for rows in islands(f, p):
                q = p[np.unique(f[rows])]
                low, high = q.min(0), q.max(0)
                for box in boxes_:
                    if (low < box[1] + .3).all() and (high > box[0] - .3).all():
                        box[:] = [np.minimum(low, box[0]), np.maximum(high, box[1])]
                        break
                else:
                    boxes_.append([low, high])
            for low, high in boxes_:
                size = high - low
                axis = int(size[:2].argmax())
                number = max(1, round(size[axis] / 5))
                hall = file.stem.endswith('01a')
                for k in range(number):
                    at = (low + high) / 2
                    at[axis], at[2] = low[axis] + size[axis] * (k + .5) / number, high[2] - .3
                    if not hall:
                        lamps.append((at, 1., 6.5, (0., 0., -1.), .25))
                        continue
                    # The opening of the hall lies above the trees. A second, weaker row below the eave reaches the pools.
                    lamps.append((np.array([at[0], 39.7, 12.9]), .52, 13., (0., -.45, -.89), .1))
                    lamps.append((np.array([at[0], 36.6, 10.9]), .34, 7.5, (0., -.2, -.98), .1))
    lamps += [(np.array(at), power, radius, aim, .35) for at, aim, power, radius in DIM]
    for at, power, radius, aim, cone in lamps:
        text += f"\n[[placed]]\nat = {np.round(at, 2).tolist()}\ncolour = {np.round(np.array(SKY_LAMP) * power, 3).tolist()}\nradius = {radius}\naim = {list(aim)}\ncone = {cone}\nair = 0.4\nreason = \"The light that falls through a skylight.\"\n"
    path = Path(mod) / 'lights/danm16.toml'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(len(lamps), 'lamps in the skylights')


def new_parts(m, offset):
    """The lamps and the beds."""
    f = np.asarray(m['faces'])
    if m['texture'] == 'lda_light03':
        p = np.asarray(m['points'], float) + offset
        for rows in islands(f, p):
            parts = sail(p[np.unique(f[rows])])
            if parts is None:
                print('  a lamp of another shape in', m['node'], len(rows))
            yield from parts or []
    elif m['node'].endswith('loft31'):
        yield from hoses(np.asarray(m['points'], float) + offset, f, np.asarray(m['uv'], float)[:, 1])
    elif m['texture'] == 'lmi_bed01':
        p = np.asarray(m['points'], float) + offset
        yield from bed(p[np.unique(f)], int(abs(p.sum())) % 1000)


def hoses(p, f, along):
    """The hoses of the droid workshop. Each follows the middle of the old one, with round ribs and a metal collar every 40 cm."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    spots, place = np.unique(p.round(3), axis=0, return_inverse=True)
    for rows in islands(f, p):
        # An old hose is a chain of rings with five points each. The points of a ring have the same place along the picture and lie close together.
        t = f[rows]
        e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        ring_edge = (abs(along[e[:, 0]] - along[e[:, 1]]) < 1e-3) & (np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1) < .09)
        g = place.ravel()[e]
        ring = connected_components(coo_matrix((np.ones(ring_edge.sum()), g[ring_edge].T), (len(spots),) * 2), directed=False)[1]
        used = np.unique(ring[g])
        number = {r: k for k, r in enumerate(used)}
        centres = np.array([spots[np.unique(g[ring[g] == r])].mean(0) for r in used])
        radius = np.median([np.linalg.norm(spots[np.unique(g[ring[g] == r])] - c, axis=1).mean() for r, c in zip(used, centres)])
        beside = {k: set() for k in range(len(used))}
        for a, b in ring[g]:
            if a != b:
                beside[number[a]].add(number[b]), beside[number[b]].add(number[a])
        chain = [min(k for k in beside if len(beside[k]) == 1)]
        while len(chain) < len(used):
            chain.append(next(k for k in beside[chain[-1]] if k not in chain))
        middle = centres[chain]
        q = np.concatenate([2 * middle[:1] - middle[1:2], middle, 2 * middle[-1:] - middle[-2:-1]])
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        line = np.concatenate([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(q, q[1:], q[2:], q[3:])] + [middle[-1:]])
        way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        ribs = int(way[-1] / .045)
        # Each rib has four rings. Every ninth rib is a collar.
        at, size = [], []
        for k in range(ribs):
            collar = k % 9 == 4
            at += [(k + x) / ribs for x in ((0, .06, .94, 1) if collar else (0, .30, .70, 1))]
            size += [1.02, 1.32, 1.32, 1.02] if collar else [.86, 1.04, 1.04, .86]
        at = np.array(at) * way[-1]
        centre = np.stack([np.interp(at, way, line[:, k]) for k in range(3)], 1)
        ahead = np.stack([np.interp(at + .02, way, line[:, k]) - np.interp(at - .02, way, line[:, k]) for k in range(3)], 1)
        ahead /= np.linalg.norm(ahead, axis=1)[:, None]
        side = np.empty_like(ahead)                             # A frame that does not twist along the hose.
        side[0] = np.cross(ahead[0], [0, 0, 1] if abs(ahead[0][2]) < .9 else [1, 0, 0])
        for k in range(len(ahead)):
            x = side[max(k - 1, 0)]
            x = x - ahead[k] * (x @ ahead[k])
            side[k] = x / np.linalg.norm(x)
        turn = np.linspace(0, 2 * np.pi, 13)
        ring = side[:, None] * np.cos(turn)[None, :, None] + np.cross(ahead, side)[:, None] * np.sin(turn)[None, :, None]
        grid = centre[:, None] + ring * (radius * np.array(size))[:, None, None]
        for collar in (False, True):
            a = np.concatenate([tube_triangles(grid[4 * k:4 * k + 4], centre[4 * k:4 * k + 4]) for k in range(ribs) if (k % 9 == 4) == collar])
            yield dict(triangles=a, paint='est_metal' if collar else 'est_hose')


def tube_triangles(grid, centre):
    k = np.arange(grid.shape[0] * grid.shape[1]).reshape(grid.shape[:2])
    f = np.concatenate([np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:]], -1).reshape(-1, 3), np.stack([k[:-1, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 3)])
    c = grid.reshape(-1, 3)[f]
    out = (flat_normals(c)[0] * (c.mean(1) - centre.mean(0))).sum(1)
    return c if out.sum() > 0 else c[:, ::-1]


def trunks(export, offset):
    """The trunks and arms of the two trees in the hall, rounder and with lumps, as the trees outside have them."""
    points, faces, extra, owner, meshes = land.gather(Path(export), 'm16aa_01a', 'lda_bark04')
    points, faces, extra, owner, rim = land.divide(points, faces, extra, owner, .15, .7, lambda p: np.zeros(len(p), bool), None)
    points = land.shaped('dan_bark', points, faces, extra, owner, rim)
    normals = land.normals_of(points, faces)
    e = extra.reshape(len(faces), 3, 7)
    m = meshes[0]
    return dict(name='trees', texture='dan_bark', template=m['number'], lightmap=m['light'], data=np.concatenate([points[faces] - offset, normals[faces], e[..., :2], e[..., 2:4]], 2).reshape(-1, 10)), m['number']


def roots(m, offset):
    """The upper edge of each picture of ivy becomes a narrow strip of moss. The engine grows real ivy from it."""
    f = np.asarray(m['faces'])
    c = np.concatenate([np.asarray(m['points'], float)[f] + offset, np.asarray(m['uv'], float)[f], np.asarray(m['uv2'], float)[f] if m['uv2'] is not None else np.zeros((len(f), 3, 2))], 2)
    c = c[flat_normals(c)[1] > 1e-7]
    for rows in islands(np.arange(len(c) * 3).reshape(-1, 3), c[..., :3].reshape(-1, 3)):
        part = c[rows]
        top = part[..., 2].max()
        part, _ = cut(part, np.zeros(len(part)), lambda x: x[..., 2], [top - .07])
        part = part[part[..., 2].mean(1) > top - .07]
        axis = int(np.ptp(part[..., :2].reshape(-1, 2), axis=0).argmax())
        yield cut(part, np.zeros(len(part)), lambda x: x[..., axis], np.arange(part[..., axis].min() + .4, part[..., axis].max(), .4))[0]


def lower_light(a, flat, lit, down=.7):
    """The place on the light picture of the wall `down` metres below each strip. Right under the ceiling the wall is almost black, and the ivy hangs in front of the lighter part."""
    wall = np.concatenate([x['corners'] for x in lit])
    n = flat_normals(wall)[0]
    which = np.concatenate([np.full(len(x['corners']), k) for k, x in enumerate(lit)])
    out, owner = np.empty((len(a), 3, 2)), np.empty(len(a), int)
    e, f = wall[:, 1, :3] - wall[:, 0, :3], wall[:, 2, :3] - wall[:, 0, :3]
    ee, ff, ef = (e * e).sum(1), (f * f).sum(1), (e * f).sum(1)
    for k in range(len(a)):
        p = a[k, :, :3].mean(0) - (0, 0, down) - wall[:, 0, :3]
        pe, pf = (p * e).sum(1), (p * f).sum(1)
        s, t = (pe * ff - pf * ef) / (ee * ff - ef ** 2), (pf * ee - pe * ef) / (ee * ff - ef ** 2)
        s = np.clip(s, 0, 1)
        t = np.clip(t, 0, 1 - s)
        gap = np.linalg.norm(p - s[:, None] * e - t[:, None] * f, axis=1) + 2 * (1 - np.clip((n * flat[k]).sum(1), 0, 1))
        j = gap.argmin()
        out[k] = wall[j, 0, 5:7] + s[j] * (wall[j, 1, 5:7] - wall[j, 0, 5:7]) + t[j] * (wall[j, 2, 5:7] - wall[j, 0, 5:7])
        owner[k] = which[j]
    return out, owner


def shell(export, hall, offset):
    """The black shell round the whole house. It belongs to the room of the painted sky, which the calculated sky hides."""
    head, meshes = room_file.read(Path(export) / 'm16aa_set.glb')
    m = next(m for m in meshes if m['node'] == 'seamblocker')
    a = np.asarray(m['points'], float)[np.asarray(m['faces'])] + head['room_offset']
    a = a[flat_normals(a)[1] > 1e-7]
    owner = next(m for m in hall if m['node'] == 'plane04')
    out = []
    add(out, owner, 'est_black', a - offset, np.repeat(flat_normals(a)[0][:, None], 3, 1), np.zeros((len(a), 3, 2)), None)
    return out[0]


def near_light(a, lit):
    middle = a.reshape(-1, 3).mean(0)
    away = lambda x: np.linalg.norm(np.clip(middle, x['corners'][..., :3].min((0, 1)), x['corners'][..., :3].max((0, 1))) - middle) + .01 * np.linalg.norm(x['corners'][..., :3].mean((0, 1)) - middle)
    return min(lit, key=away)


def light_places(a, light):
    """The place on the light picture of the nearest corner of the old mesh."""
    if 'corners' in light:
        q, uv2 = light['corners'][..., :3].reshape(-1, 3), light['corners'][..., 5:7].reshape(-1, 2)
    else:
        q, uv2 = np.asarray(light['points'], float) + light.get('offset', 0), np.asarray(light['uv2'], float)
    from scipy.spatial import cKDTree
    return uv2[cKDTree(q).query(a.reshape(-1, 3))[1]].reshape(-1, 3, 2)


def add(new, m, name, points, normals, uv, uv2):
    data = np.concatenate([points, normals, uv, uv2 if uv2 is not None else np.zeros((len(points), 3, 2))], 2).reshape(-1, 10)
    new.append(dict(name=f"{name}-{m['node']}", texture=name, template=m['kjk_index'], lightmap=m['lightmap'] if uv2 is not None else None, data=data))


def merged(new):
    """Meshes with one paint and one template become one mesh."""
    groups = {}
    for m in new:
        groups.setdefault((m['texture'], m['template'], m['lightmap']), []).append(m)
    out = []
    for rows in groups.values():
        same, index = np.unique(np.round(np.concatenate([m['data'] for m in rows]), 5), axis=0, return_inverse=True)
        n = same[:, 3:6] / np.maximum(np.linalg.norm(same[:, 3:6], axis=1), 1e-9)[:, None]
        n[np.linalg.norm(same[:, 3:6], axis=1) < 1e-6] = (0, 0, 1)
        out.append({k: rows[0][k] for k in ('name', 'texture', 'template', 'lightmap')} | dict(points=same[:, :3], normals=n, uv=same[:, 6:8], uv2=same[:, 8:10], faces=index.reshape(-1, 3)))
    return out


if __name__ == '__main__':
    sky_lamps(sys.argv[1], sys.argv[2])
    build(sys.argv[1], sys.argv[2], sys.argv[3:])
