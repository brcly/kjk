"""Paints the stone of the ancient ruins (`danm15`).

    ruin_paint.py <folder of the paints> [names...]

The carved bands follow `SHEETS` in `ruin.py`. Everything is warm grey stone, as in the original, and the violet tone comes from the light.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import near  # noqa: E402
import paint  # noqa: E402
import ruin  # noqa: E402
import ruin_carving as carving  # noqa: E402

PALE, WARM, DARK, STAIN = (np.array(c) for c in ((.60, .545, .515), (.47, .410, .380), (.27, .238, .222), (.135, .125, .125)))


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a * (1 - t[..., None]) + np.asarray(b) * t[..., None]


def blur(x, wide):
    f = np.fft.fftfreq(x.shape[0]) * x.shape[0]
    g = np.fft.rfftfreq(x.shape[1]) * x.shape[1]
    s = 2 * (np.pi * wide / x.shape[0]) ** 2
    return np.fft.irfft2(np.fft.rfft2(x) * np.exp(-s * (f[:, None] ** 2 + g[None] ** 2)), x.shape)


def weather(size, seed, metres, level=True):
    """The old face of a stone. Returns its colour and its fine relief in metres. Layers run along U."""
    f = lambda a, b, k: near.field(a * metres / 6, b * metres / 6, seed + k, size)
    layer = .55 * f(46, 5, 1) + .30 * f(130, 14, 2) + .15 * f(20, 20, 3) if level else .5 + .30 * (f(160, 160, 3) - .5) + .22 * (f(45, 45, 2) - .5) + .12 * (f(7, 7, 1) - .5)
    grain, pits = f(420, 420, 4), smooth(.70, .84, f(260, 260, 5)) * smooth(.40, .65, f(12, 16, 15))
    broken = smooth(.60, .74, f(12, 16, 6) + .25 * (f(80, 80, 7) - .5))              # Places where the skin of the stone has come off.
    crack = near.valley(f(5, 6, 8) + .07 * (f(60, 60, 9) - .5), .0045) * smooth(.45, .6, f(6, 6, 10))
    colour = mix(mix(np.ones((size, size, 3)) * WARM, PALE, smooth(.30, .72, layer)), DARK, .22 * smooth(.5, .9, f(7, 9, 11)))
    colour = mix(colour, [.50, .385, .33], .18 * smooth(.58, .8, f(10, 13, 12)))       # Rust-brown patches, as in the original.
    colour = mix(colour, DARK, np.clip(.30 * crack + .12 * pits, 0, 1)) * (1 + .22 * (grain - .5) + .10 * broken)[..., None]
    relief = .0045 * layer - .0012 * pits - .003 * broken * (.6 + .8 * f(60, 60, 13)) - .003 * crack + .0012 * grain
    return colour, relief, broken, crack


def carved(size, metres, draw, deep, seed, cells=5, share=.20, ground=.45):
    """Carves what `draw` draws. It gets three pictures: the sunk fields, the figures that stand in them and the cut lines.

    Returns the height in metres, how deep a place lies from 0 to 1, the sharp upper edges, and the places where the stone has broken off.
    `ground` says how dark the sunk ground behind the figures is."""
    one = (metres, metres) if np.ndim(metres) == 0 else metres
    field, figure, cut = (carving.Picture(size, one) for _ in range(3))
    draw(field, figure, cut)
    field, figure, cut = (x.done() for x in (field, figure, cut))
    px = size / one[0]                                        # Dots in one metre.
    body = .45 * blur(figure, .006 * px) + .55 * np.minimum(1, 1.5 * blur(figure, .035 * px) * figure)      # Figures are round and not cut out like paper.
    shape = -blur(field, .005 * px) + .85 * body * field - .60 * blur(cut, .0035 * px)
    gone, soft = carving.lost(size, seed, cells, max(share, .05))
    gone = gone * (share > 0)
    dull = blur(shape, .020 * px)
    shape = (shape * (1 - soft) + (.35 * shape + .65 * dull) * soft) * (1 - gone) + (.30 * dull - .30) * gone
    rubble = near.field(60, 60, seed + 9, size) * .55 + near.field(190, 190, seed + 10, size) * .25
    shape = shape + gone * (rubble - .4) * .6 * min(1, one[0] / 5)
    hole = np.clip((blur(shape, .030 * px) - shape) * 1.5, 0, 1) * (1 - gone)
    hole = np.maximum(hole, ground * blur(field * (1 - np.minimum(1, 1.2 * figure)), .006 * px) * (1 - .55 * soft) * (1 - gone))
    edge = np.clip((shape - blur(shape, .008 * px)) * 2.2, 0, 1)
    return shape * deep, hole, edge, gone


def cut_in(colour, high, work):
    """Puts a carving on a painted stone. The depth shows by light and shade, so the paint only gets a little darker in it."""
    shape, hole, edge, gone = work
    colour = mix(mix(colour, DARK * .9, .60 * hole), PALE * 1.1, .30 * edge)
    return mix(colour, WARM * 1.06, .30 * gone), high + shape, 1 - .50 * hole


def wall_work(field, figure, cut, other=False):
    """The walls and the columns: three lines of text, a row of figures, a band of hooks and a band of holes. Above them the stone is bare."""
    rng = np.random.default_rng(41 if other else 31)
    for y in (.20, .60, 1.00):
        carving.writing(cut, 0, 6, y, .27, rng)
    for y in (.08, .535, .935, 1.38, 4.42):
        cut.line((0, y), (6, y), .018)
    field.box(0, 6, 1.50, 3.00)
    carving.march(figure, cut, 1.50, 1.44, ['spire', 'right', 'staff', 'praise', 'left', 'forge', 'point', 'left'] if other else ['forge', 'praise', 'left', 'left', 'staff', 'right', 'right', 'spire'])
    carving.hooks(cut, 3.16, 3.68, 10, .045)
    field.box(0, 6, 3.10, 3.74, 110)
    carving.holes(field, 3.80, 4.36, 12)


def sheet_work(name):
    other = name.endswith('2')
    def a(field, figure, cut):
        rng = np.random.default_rng(32)
        y = lambda t: (1 - t) * 6
        carving.writing(cut, 0, 6, y(.585), .40, rng)
        carving.hooks(cut, y(.722), y(.632), 8, .048)
        carving.writing(cut, 0, 6, y(.930), .36, rng), carving.writing(cut, 0, 6, y(.066), .24, rng)
        carving.writing(cut, 0, 6, y(.285), .20, rng)

    def b(field, figure, cut):
        rng = np.random.default_rng(43 if other else 33)
        y = lambda t: (1 - t) * 6
        for k in range(4):
            field.box((k + .22) * 1.5, (k + .80) * 1.5, y(.713), y(.541))
            carving.mask(figure, cut, (k + .24) * 1.5, (k + .78) * 1.5, y(.710), y(.544), rng)
            carving.sign(cut, int(rng.integers(0, 16)), (k + .09) * 1.5, y(.60), .20), carving.sign(cut, int(rng.integers(0, 16)), (k + .09) * 1.5, y(.66), .20)
            carving.sign(cut, int(rng.integers(0, 16)), (k + .84) * 1.5, y(.60), .11), carving.sign(cut, int(rng.integers(0, 16)), (k + .84) * 1.5, y(.66), .11)
        field.box(0, 6, y(.143), y(.046))
        carving.bearers(figure, cut, y(.141), y(.048), 7)
        carving.writing(cut, 0, 6, y(.527), .22, rng), carving.writing(cut, 0, 6, y(.031), .14, rng)
        carving.hooks(cut, y(.853), y(.806), 18, .026), carving.writing(cut, 0, 6, y(.985), .17, rng)
    return a if name == 'rui_trim_a' else b


SEEDS = dict(rui_trim_a=(40, 340), rui_trim_b=(70, 360), rui_trim_b2=(75, 410))


def sheet(folder, name, size=4096, metres=6.):
    """A sheet of carved bands. The large steps are real shapes, so the normal map only gets what the builder does not carve."""
    bands = ruin.SHEETS[dict(rui_trim_a='lrk_trim01', rui_trim_b='lrk_trim02', rui_trim_b2='lrk_trim02')[name]]
    colour, fine, broken, crack = weather(size, SEEDS[name][0], metres)
    u = ((np.arange(size) + .5) / size)[None] * np.ones((size, 1))
    t = 1 - ((np.arange(size) + .5) / size)[:, None] * np.ones((1, size))               # Row 0 is the foot of the sheet.
    whole = ruin.height(bands, u, t)
    small = whole - ruin.height(bands, u, t, carved_only=True)
    f = lambda a, b, k: near.field(a, b, k, size)
    hole = np.clip((blur(whole, size * .010) - whole) / .018, 0, 1)
    dirt = np.clip((blur(whole, size * .003) - whole) / .006, 0, 1)
    edge = np.clip((whole - blur(whole, size * .0022)) / .004, 0, 1)
    if name.endswith('a'):                                    # Soot-black stain covers the two round courses over the doors.
        stain = smooth(.488, .506, t) * (1 - smooth(.738, .750, t))
        colour = mix(colour, STAIN * (1 + .7 * (f(60, 60, 61) - .5))[..., None], stain * np.clip(.62 + .25 * (f(9, 9, 62) - .5), .4, .8))
    else:                                                     # A fret of small lines covers the lowest blocks.
        fret = frets(size, 9)
        zone = box(t, .899, .943) * (1 - .8 * broken)
        small = small - .0006 * fret * zone
        dirt = np.maximum(dirt, .12 * fret * zone)
    run = f(6, 90, 64) * smooth(.30, .75, f(4, 30, 65))
    colour = mix(colour, DARK, np.clip(.30 * hole + .22 * dirt + .06 * smooth(.35, .65, run), 0, .6))
    colour = mix(colour, PALE * 1.15, .40 * edge * (1 - broken))
    high = small * metres + fine
    work = carved(size, metres, sheet_work(name), .030, SEEDS[name][1], ground=.45 if name.endswith('a') else .30 + .70 * box(t, .046, .143))
    colour, high, shade = cut_in(colour, high, work)
    rough = .80 + .10 * (f(40, 40, 66) - .5) - .10 * edge + .05 * hole
    paint.tile(folder, name, (metres, metres), np.clip(colour, 0, 1), high, np.clip(rough, .3, 1), cavity=np.clip(shade * (1 - .40 * hole - .12 * dirt), .4, 1))


def box(x, low, high):
    return ((x > low) & (x < high)).astype(float)


def frets(size, seed, count=34):
    """Right-angled lines that turn and nest, as on the doors of the Builders. 1 is the bottom of a line."""
    rng = np.random.default_rng(seed)
    grid = rng.integers(0, 4, (count, count))
    y, x = np.meshgrid(*[(np.arange(size) + .5) / size * count] * 2, indexing='ij')
    i, j = np.floor(y).astype(int), np.floor(x).astype(int)
    a, b, kind = x - j, y - i, grid[i, j]
    a, b = np.where(kind % 2, b, a), np.where(kind % 2, a, b)
    a = np.where(kind > 1, 1 - a, a)
    d = np.maximum(abs(a - .5), abs(b - .5))
    ring = (abs(d - .34) < .055) & ~((a > .5) & (abs(b - .5) < .12))
    bar = (abs(b - .5) < .055) & (a > .40)
    dot = np.maximum(abs(a - .38), abs(b - .5)) < .07
    return blur((ring | bar | dot).astype(float), size * .0006)


def slabs(count, seed, low=2, high=4):
    """Fills a square that repeats with right-angled slabs. Returns the number of the slab in each cell."""
    rng = np.random.default_rng(seed)
    grid = -np.ones((count, count), int)
    number = 0
    for i in range(count):
        for j in range(count):
            if grid[i, j] >= 0:
                continue
            tall, wide = rng.integers(low, high + 1, 2)
            w = 1
            while w < wide and grid[i, (j + w) % count] < 0:
                w += 1
            h = 1
            while h < tall and (grid[(i + h) % count, (j + np.arange(w)) % count] < 0).all():
                h += 1
            grid[np.ix_((i + np.arange(h)) % count, (j + np.arange(w)) % count)] = number
            number += 1
    return grid, number


def joints(grid, size, seed, bend):
    """The distance to the next joint in cells, and the number of the slab at each pixel."""
    count = len(grid)
    f = lambda k: near.field(9, 9, seed + k, size) - .5
    y, x = np.meshgrid(*[(np.arange(size) + .5) / size * count] * 2, indexing='ij')
    x, y = x + bend * f(1) + .05 * (near.field(70, 70, seed + 3, size) - .5), y + bend * f(2) + .05 * (near.field(70, 70, seed + 4, size) - .5)
    i, j = np.floor(y).astype(int), np.floor(x).astype(int)
    a, b = x - j, y - i
    me = grid[i % count, j % count]
    far = np.full(me.shape, 1.)
    for di, dj, d in ((0, -1, a), (0, 1, 1 - a), (-1, 0, b), (1, 0, 1 - b)):
        far = np.where(grid[(i + di) % count, (j + dj) % count] != me, np.minimum(far, d), far)
    for di, dj, d in ((-1, -1, np.hypot(a, b)), (-1, 1, np.hypot(1 - a, b)), (1, -1, np.hypot(a, 1 - b)), (1, 1, np.hypot(1 - a, 1 - b))):
        far = np.where(grid[(i + di) % count, (j + dj) % count] != me, np.minimum(far, d), far)
    return far, me


def floor(folder, size=4096, metres=7.5):
    """The paving. Every slab has its own tone, leans a little and has worn edges."""
    grid, number = slabs(20, 4)
    rng = np.random.default_rng(5)
    far, me = joints(grid, size, 80, .10)
    colour, fine, broken, crack = weather(size, 90, metres, level=False)
    f = lambda a, b, k: near.field(a, b, k, size)
    cell = metres / 20
    worn = far * cell + .008 * (f(40, 40, 91) - .5) - .010 * smooth(.70, .85, f(14, 14, 92))          # Chipped edges.
    top = smooth(.002, .017, worn)
    y, x = np.meshgrid(*[(np.arange(size) + .5) / size] * 2, indexing='ij')
    lean = rng.normal(0, 1, (number, 3))[me]
    wave = lambda q: np.sin(2 * np.pi * q)
    slab = .0015 * lean[..., 0] + .0014 * (lean[..., 1] * wave(x * 3) + lean[..., 2] * wave(y * 3))
    dust = smooth(.42, .70, f(5, 5, 93) + .30 * (f(30, 30, 94) - .5)) * (1 - .6 * top * smooth(.5, .7, f(18, 18, 95)))
    high = .009 * top + slab * top + fine - .003 * broken * top + .004 * (1 - top) * f(90, 90, 96)
    colour = colour * (1 + .075 * lean[..., :1])
    colour = mix(colour, DARK, .62 * (1 - top))
    colour = mix(colour, [.45, .41, .39], .18 * dust)
    def work(field, figure, cut):                             # Every sixth slab or so bears diamonds or a line of signs, as on the floors of Korriban.
        rng = np.random.default_rng(34)
        for k in rng.permutation(number)[:number // 5]:
            i, j = np.nonzero(grid == k)
            if np.ptp(i) > 8 or np.ptp(j) > 8:                # It runs over the edge of the picture.
                continue
            x0, x1, y0, y1 = j.min() * cell, (j.max() + 1) * cell, i.min() * cell, (i.max() + 1) * cell
            c, r = np.array([(x0 + x1) / 2, (y0 + y1) / 2]), np.array([x1 - x0, y1 - y0]) / 2 - .07
            for s in (.98, .74, .36):
                p = [c + r * s * q for q in ((0, 1), (1, 0), (0, -1), (-1, 0))]
                for a, b in zip(p, p[1:] + p[:1]):
                    cut.line(a, b, .020)
            carving.sign(cut, int(rng.integers(0, 16)), c[0] - .055, c[1] - .08, .15)
    cutwork = carved(size, metres, work, .016, 380, 6, 0)
    colour, high, shade = cut_in(colour, high, cutwork)
    step = .5 * smooth(.2, .9, f(3, 3, 97)) * top     # Thousands of feet have polished parts of the floor.
    paint.tile(folder, 'rui_floor', (metres, metres), np.clip(colour * 1.20, 0, 1), high, np.clip(.84 - .30 * step - .05 * lean[..., 1], .32, 1), cavity=np.clip(shade * (.80 + .20 * top), 0, 1), depth=.02)


def ashlar(folder, size=4096, metres=6., name='rui_ashlar', tint=1., work=wall_work, seed=320):
    """Walls and shafts of long blocks in level courses. Thin layers run through every block."""
    rng = np.random.default_rng(12)
    colour, fine, broken, crack = weather(size, 120, metres)
    f = lambda a, b, k: near.field(a, b, k, size)
    v, u = np.meshgrid(*[(np.arange(size) + .5) / size] * 2, indexing='ij')
    courses = np.array([0, .24, .51, .74, 1.])
    row = np.clip(np.searchsorted(courses, v + .002 * (f(8, 30, 121) - .5)) - 1, 0, 3)
    up = np.minimum(v - courses[row], courses[row + 1] - v) * metres
    joint, tone = np.full(v.shape, 9.), np.zeros(v.shape)
    for k in range(4):
        cuts = np.sort((np.arange(4) + rng.uniform(.3, .7, 4)) / 4)
        d = (u[..., None] - cuts + .5) % 1 - .5
        joint = np.where(row == k, abs(d).min(-1) * metres, joint)
        tone = np.where(row == k, rng.normal(0, 1, 4)[np.searchsorted(cuts, u[0]) % 4][None] * np.ones_like(v), tone)
    edge = np.minimum(up, joint) + .005 * (f(50, 50, 122) - .5)
    face = smooth(.001, .010, edge)
    colour = colour * (1 + .035 * tone)[..., None]
    run = smooth(.35, .7, f(3, 70, 124)) * smooth(.3, .6, f(5, 12, 125))
    colour = mix(mix(colour, DARK * 1.15, .40 * (1 - face)), DARK, .07 * run)
    colour, high, shade = cut_in(colour, .006 * face + .001 * tone * face + fine, carved(size, metres, work, .045, seed, 4)) if work else (colour, .006 * face + .001 * tone * face + fine, 1.)
    paint.tile(folder, name, (metres, metres), np.clip(colour * tint, 0, 1), high, .84 + .10 * (f(30, 30, 126) - .5), cavity=np.clip(shade * (.80 + .20 * face), 0, 1))


def tall_work(field, figure, cut, other=False):
    """The great columns. The scenes are as tall as a person and a half, so they can be read from the floor."""
    rng = np.random.default_rng(46 if other else 36)
    for y in (.10, .95, 3.72, 4.95, 7.72, 8.62):
        cut.line((0, y), (ruin.TALL, y), .040)
    carving.hooks(cut, .20, .85, 12, .070)
    field.box(0, ruin.TALL, 1.05, 3.62)
    carving.march(figure, cut, 1.05, 2.50, ['staff', 'right', 'right', 'spire', 'praise', 'point', 'forge'] if other else ['praise', 'forge', 'praise', 'left', 'left', 'staff', 'spire'])
    for y in (3.86, 4.42):
        carving.writing(cut, 0, ruin.TALL, y, .42, rng)
    for k in range(4):                                        # Masks stand over the scenes, and a Builder with a staff stands between two of them.
        x = (k + .5) * ruin.TALL / 4
        field.box(x - 1.02, x + 1.02, 5.06, 7.62)
        if k % 2 != other:
            carving.mask(figure, cut, x - .88, x + .88, 5.16, 7.54, rng)
        else:
            carving.builder(figure, cut, x, 5.06, 2.05, 'praise' if other else 'staff', 1 if k else -1)
    carving.holes(field, 7.84, 8.50, 12)
    carving.writing(cut, 0, ruin.TALL, 8.76, .46, rng)


def tall(folder, size=4096, metres=ruin.TALL, name='rui_tall', work=tall_work, seed=330):
    """The shafts of the great columns. Each drum of stone is a third of the picture high."""
    colour, fine, broken, crack = weather(size, 130, metres)
    f = lambda a, b, k: near.field(a, b, k, size)
    v = ((np.arange(size) + .5) / size)[:, None] * np.ones((1, size))
    up = abs((v * 3 + .003 * (f(6, 40, 131) - .5)) % 1 - .5)
    face = smooth(.001, .012, (.5 - up) * metres / 3 + .005 * (f(60, 60, 132) - .5))
    run = smooth(.35, .7, f(3, 80, 134)) * smooth(.3, .6, f(5, 12, 135))
    colour = mix(mix(colour, DARK * 1.15, .35 * (1 - face)), DARK, .10 * run)
    colour, high, shade = cut_in(colour, .006 * face + fine, carved(size, metres, work, .075, seed, 4, .20, ground=.75))
    paint.tile(folder, name, (metres, metres), np.clip(colour, 0, 1), high, .84 + .10 * (f(40, 40, 136) - .5), cavity=np.clip(shade * (.80 + .20 * face), 0, 1))


def rib(folder, size=1024):
    """The sloped stones beside the doors. The picture fits one slope exactly: a frame, a ball of stars and one column of signs."""
    wide, long = ruin.RIB
    colour, fine, broken, crack = weather(size, 140, 2.)
    def work(field, figure, cut):
        rng = np.random.default_rng(37)
        for q in (.045, .085):
            for a, b in (((q, q), (q, long - q)), ((wide - q, q), (wide - q, long - q)), ((q, q), (wide - q, q)), ((q, long - q), (wide - q, long - q))):
                cut.line(a, b, .016)
        field.box(.12, wide - .12, long - .68, long - .13)
        carving.forge(figure, cut, wide / 2, long - .405, .145)
        y = long - .78
        while y > .32:
            carving.sign(cut, int(rng.integers(0, 16)), wide / 2 - .085, y - .22, .235)
            y -= .30
    colour, high, shade = cut_in(colour, fine, carved(size, (wide, long), work, .035, 396, 2, .08))
    paint.tile(folder, 'rui_rib', (wide, long), np.clip(colour, 0, 1), high, .86, cavity=np.clip(shade, 0, 1))


def glyph(folder, size=4096, name='rui_glyph', tint=1.):
    """The lattice of the high walls. One panel has four deep square holes and a carved post between them. The picture holds 4 by 4 panels."""
    metres = (2.9, 4.75)
    colour, fine, broken, crack = weather(size, 150, 4.)
    f = lambda a, b, k: near.field(a, b, k, size)
    v, u = np.meshgrid(*[(np.arange(size) + .5) / size * 4] * 2, indexing='ij')
    t, a = 1 - v % 1, u % 1
    def block(left, right, top, foot, e=.022):
        return np.clip(np.minimum(np.minimum((a - left) / e, (right - a) / e), np.minimum((t - top) / e, (foot - t) / e)), 0, 1)
    h = -.03 * block(.06, .94, .05, .95)
    for x0, x1 in ((.11, .33), (.61, .83)):
        for y0, y1 in ((.16, .32), (.67, .82)):
            h = h + .012 * block(x0 - .04, x1 + .04, y0 - .035, y1 + .035) - .085 * block(x0, x1, y0, y1)
    h = h + .026 * block(.38, .57, .07, .93)
    for y0, y1, x0, x1, d in ((.17, .30, .42, .53, -.022), (.205, .275, .455, .495, .018), (.34, .37, .36, .59, .012), (.42, .62, .42, .53, -.020), (.46, .58, .45, .50, .018), (.645, .67, .36, .59, .012), (.72, .84, .42, .53, -.022), (.76, .83, .455, .495, .018)):
        h = h + d * block(x0, x1, y0, y1, .010)
    for x0, x1 in ((.12, .18), (.25, .31), (.64, .70), (.77, .83)):
        h = h + .016 * block(x0, x1, .40, .60, .012)
    h = h - .002 * block(.36, .60, .0, 1.) * frets(size, 21, 64) * (1 - broken)
    hole, edge = np.clip((blur(h, size * .010) - h) / .035, 0, 1), np.clip((h - blur(h, size * .0025)) / .010, 0, 1)
    colour = mix(mix(colour, DARK * .8, .60 * hole), PALE * 1.1, .30 * edge)
    paint.tile(folder, name, metres, np.clip(colour * tint, 0, 1), h * .55 + fine, .84 + .08 * (f(30, 30, 151) - .5), cavity=np.clip(1 - .8 * hole, .15, 1), depth=.16)


def sky(folder):
    """The pale light at the top of a well."""
    one = np.ones((64, 64))
    paint.tile(folder, 'rui_sky', (1, 1), one[..., None] * [.62, .60, .80], one * 0, .9)
    paint.tga(f'{folder}/rui_sky_e.tga', one[..., None] * [.55, .53, .75])


def door(folder, size=2048, metres=(1., 3.1)):
    """The pillars of a door. They are dark stone with a cool tone, and hands have polished the round parts."""
    import ruin_props
    f = lambda a, b, k: near.field(a * 3.1, b, 200 + k, size)
    u = ((np.arange(size) + .5) / size)[None] * np.ones((size, 1))
    t = 1 - ((np.arange(size) + .5) / size)[:, None] * np.ones((1, size))
    whole = ruin.height(ruin_props.DOOR, u, t)
    hole, edge = np.clip((blur(whole, size * .016) - whole) / .010, 0, 1), np.clip((whole - blur(whole, size * .004)) / .003, 0, 1)
    colour = mix(np.ones((size, size, 3)) * [.34, .33, .35], [.46, .445, .46], smooth(.3, .75, .6 * f(3, 22, 1) + .4 * f(9, 9, 2)))
    colour = mix(mix(colour, [.13, .125, .14], .85 * hole), [.60, .58, .60], .45 * edge) * (1 + .22 * (f(90, 90, 3) - .5))[..., None]
    fine = .0016 * f(4, 60, 4) + .0012 * f(50, 50, 5) - .002 * smooth(.66, .8, f(24, 24, 6))
    paint.tile(folder, 'rui_door', metres, np.clip(colour, 0, 1), fine, np.clip(.62 - .22 * edge + .2 * hole + .1 * (f(12, 12, 7) - .5), .25, 1), cavity=np.clip(1 - .8 * hole, .15, 1))


# The foot of the Star Map as (radius, height) in metres, upward on the outside. `ruin_props.py` turns it into the foot.
FOOT = [(.492, -.01), (.492, .070), (.484, .082), (.470, .088), (.462, .088), (.458, .082), (.452, .082), (.448, .090), (.330, .214), (.322, .226), (.308, .232), (.290, .232), (.282, .222), (.262, .214), (.0, .214)]
FOOT_SIZE, STAR_SIZE = 1.3, .26     # The width in metres of the pictures of the foot and of one star on the ball.


class Carving:
    """Draws in metres on a picture, from its top left corner. Everything is drawn twice as large and then made smaller."""

    def __init__(self, size, metres):
        from PIL import Image, ImageDraw
        self.size, self.metres, self.image = size, metres, Image.new('L', (size * 2, size * 2), 0)
        self.draw = ImageDraw.Draw(self.image)

    def at(self, points):
        return [(x / self.metres[0] * self.size * 2, y / self.metres[1] * self.size * 2) for x, y in points]

    def line(self, points, wide, tone=255):
        """A line as a row of four-sided pieces, because the picture is not equally dense across and down."""
        points = np.asarray(points, float)
        for a, b in zip(points[:-1], points[1:]):
            way = (b - a) / max(np.linalg.norm(b - a), 1e-9)
            side = np.array([-way[1], way[0]]) * wide / 2
            a, b = a - way * wide / 2, b + way * wide / 2
            self.draw.polygon(self.at([a + side, b + side, b - side, a - side]), fill=tone)

    def face(self, points, tone=255):
        self.draw.polygon(self.at(points), fill=tone)

    def signs(self, a, b, high, seed, bend=None, wide=.13):
        """A row of made-up signs of the Builders from a to b. Each has a few right-angled strokes on a grid of 3 by 3. `bend` moves the finished points."""
        rng, a, b = np.random.default_rng(seed), np.asarray(a, float), np.asarray(b, float)
        long = np.linalg.norm(b - a)
        way = (b - a) / long
        side = np.array([-way[1], way[0]])
        count = max(int(long / (high * 1.12)), 1)
        for k in range(count):
            at = rng.integers(0, 3, 2)
            strokes = []
            for _ in range(rng.integers(3, 6)):
                to = at.copy()
                axis = rng.integers(0, 2)
                to[axis] = (at[axis] + rng.integers(1, 3)) % 3
                strokes.append((at, to))
                at = to if rng.random() < .75 else rng.integers(0, 3, 2)
            for x, y in strokes:
                two = [a + way * long * (k + .5) / count + way * (q[0] - 1) * high * .36 + side * (q[1] - 1) * high * .42 for q in (x, y)]
                self.line([bend(q) for q in two] if bend else two, high * wide)

    def done(self, soft=0.):
        from PIL import Image
        x = np.asarray(self.image.resize((self.size, self.size), Image.LANCZOS), float) / 255
        return blur(x, soft) if soft else x


def map_metal(size, seed, cells):
    """The dark blue metal under the carvings, with small pits from its great age. Returns the colour, the height, the pits and the clouds."""
    f = lambda a, k: near.field(a, a, seed + k, size)
    cloud = .6 * f(cells, 1) + .4 * f(cells * 3, 2)
    pits = smooth(.72, .84, f(cells * 24, 3)) * smooth(.40, .65, f(cells * 2, 4))
    colour = mix(np.ones((size, size, 3)) * [.165, .172, .200], [.225, .232, .262], smooth(.25, .8, cloud))
    return mix(colour, [.13, .13, .16], .6 * pits), -.0007 * pits + .00012 * f(cells * 9, 5), pits, cloud


def map_save(folder, name, metres, colour, high, pits, cloud, cut, edge, gold=None):
    """Joins the metal and the carvings. `cut` is 1 in the bottom of a line, and `edge` is 1 on a bright worn rim."""
    colour = mix(mix(colour, [.115, .120, .155], .65 * cut), [.50, .43, .31], .70 * edge)
    if gold is not None:
        colour = mix(colour, [.93, .75, .44], .95 * gold)
    rough = np.clip(.42 + .2 * (cloud - .5) + .25 * pits + .15 * cut - .10 * edge, .2, 1)
    paint.tile(folder, name, metres, colour, high - .0016 * cut + .0007 * edge + (0 if gold is None else .0009 * gold), rough, metal=.22 * (1 - .5 * pits), cavity=1 - .35 * cut)


def star_map(folder, size=2048):
    """The arms and the legs of the Star Map, in the layout of the original's picture. It has carved signs along the edges of an arm, framed panels and a groove with signs on the narrow side."""
    metres = (1.25, 2.14)
    place = lambda x, y: (x / 963 * metres[0], y / 963 * metres[1])
    colour, high, pits, cloud = map_metal(size, 300, 5)
    cut, edge = Carving(size, metres), Carving(size, metres)
    for a, b, k in (((118, 440), (303, 62), 1), ((341, 72), (346, 520), 2), ((592, 38), (955, 38), 3), ((770, 70), (770, 590), 4), ((590, 850), (750, 728), 5), ((790, 728), (958, 850), 6)):
        cut.signs(place(*a), place(*b), .034, k)
    inner = [(90, 585), (275, 165), (333, 165), (333, 500), (250, 585), (90, 585)]
    for frame in (inner, [(80, 627), (222, 627), (196, 730), (80, 730), (80, 627)], [(80, 768), (205, 768), (205, 910), (145, 910), (80, 768)], [(63, 30), (172, 92), (158, 245), (57, 310), (25, 165), (63, 30)]):
        cut.line([place(*x) for x in frame], .010)
        middle = np.mean([place(*x) for x in frame[:-1]], 0)
        edge.line([middle + (np.array(place(*x)) - middle) * 1.055 for x in frame], .006)
    for x in (515, 563):
        cut.line([place(x, 0), place(x, 963)], .007)
        edge.line([place(x + (9 if x < 540 else -9), 0), place(x + (9 if x < 540 else -9), 963)], .005)
    trough = Carving(size, metres)
    trough.face([place(*x) for x in ((412, 14), (460, 14), (460, 525), (412, 525))])
    raised = Carving(size, metres)
    raised.signs(place(436, 20), place(436, 520), .046, 9, wide=.17)
    trough, raised = trough.done(size * .0012), raised.done(size * .0005)
    cut, edge = np.maximum(cut.done(size * .0004), trough * (1 - raised)), np.maximum(edge.done(size * .0005), .55 * raised * trough)
    turn = lambda x: x[::-1]                                  # The rows of a picture count from V = 0, which is the foot of an arm.
    map_save(folder, 'rui_map', metres, turn(colour), turn(high), turn(pits), turn(cloud), turn(cut), turn(edge))


def map_foot(folder, size=2048):
    """The round foot, seen from above and rolled out flat. The distance from the middle is the way along the profile."""
    colour, high, pits, cloud = map_metal(size, 320, 6)
    cut, edge = Carving(size, (FOOT_SIZE, FOOT_SIZE)), Carving(size, (FOOT_SIZE, FOOT_SIZE))
    step = np.cumsum([0] + [np.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(FOOT[::-1][:-1], FOOT[::-1][1:])])[::-1]
    round_ = lambda q: FOOT_SIZE / 2 + q[1] * np.array([np.cos(q[0] / q[2]), np.sin(q[0] / q[2])])
    ring = lambda r, a=0, b=360: [round_((np.radians(t), r, 1)) for t in np.linspace(a, b, max(int(abs(b - a)), 2) + 1)]
    def signs(r, high_, k):
        cut.signs((0, r), (2 * np.pi * r, r), high_, k, lambda q: round_((q[0], q[1], r)))
    rim, low, top = (step[0] + step[1]) / 2, step[7], step[8]
    signs(rim, .040, 11)
    signs(.215, .030, 12)
    for r in (rim - .030, rim + .030, .190, .240):
        cut.line(ring(r), .004)
    for middle in (90, 210, 330):                             # One framed panel stands between every two legs.
        for carve, more, wide in ((cut, 0, .007), (edge, .010, .005)):
            r0, r1, t = top + .018 - more, low - .018 + more, 31 + more * 120
            carve.line(ring(r0, middle - t, middle + t) + ring(r1, middle + t, middle - t) + ring(r0, middle - t, middle - t + 1), wide)
    map_save(folder, 'rui_mapfoot', (FOOT_SIZE, FOOT_SIZE), colour, high, pits, cloud, cut.done(size * .0005), edge.done(size * .0005))


def map_star(folder, size=1024):
    """One of the 14 gold stars of the ball. Rings lie inside a broad ring, and eight rays go out from it. Every second ray is a fan with cross lines."""
    colour, high, pits, cloud = map_metal(size, 340, 3)
    gold, cut = Carving(size, (1, 1)), Carving(size, (1, 1))
    at = lambda r, a: (.5 + r * np.cos(np.radians(a)), .5 + r * np.sin(np.radians(a)))
    ring = lambda r, a=0, b=360: [at(r, t) for t in np.linspace(a, b, max(int(abs(b - a) / 3), 2) + 1)]
    cut.draw.ellipse([(.5 - .15) * size * 2, (.5 - .15) * size * 2, (.5 + .15) * size * 2, (.5 + .15) * size * 2], fill=150)
    for r, wide in ((.055, .010), (.085, .010), (.115, .011), (.152, .019), (.182, .013)):
        gold.line(ring(r), wide)
    for k in range(24):
        gold.line([at(.152, 15 * k), at(.182, 15 * k)], .010)
    for k in range(4):
        for a in (90 * k - 9, 90 * k + 9):                    # The straight rays.
            gold.line([at(.176, a), at(.325, 90 * k + (a - 90 * k) * .55)], .014)
        for a in (90 * k + 27, 90 * k + 63):                  # The fans between them.
            gold.line([at(.176, a), at(.31, a)], .014)
        for r in (.215, .255, .295):
            gold.line(ring(r, 90 * k + 27, 90 * k + 63), .011)
    worn = 1 - .35 * smooth(.50, .72, near.field(9, 9, 351, size))
    map_save(folder, 'rui_mapstar', (STAR_SIZE, STAR_SIZE), colour, high, pits, cloud, cut.done(size * .002), np.zeros((size, size)), gold.done(size * .0006) * worn)


OLD = np.array([.84, .75, .65])     # The pillars and the obelisks are of a darker and browner stone than the walls.
DARKER = .74                                  # The obelisks are darker still. A pale one draws the eye away from the Star Map.


def rust(size, seed, cells):
    """The brown metal of the computers. Rust lies on it in flat flakes, and long scratches run across."""
    f = lambda a, b, k: near.field(a, b, seed + k, size)
    cloud = .55 * f(cells, cells, 1) + .3 * f(cells * 3, cells * 3, 2) + .15 * f(cells * 9, cells * 9, 3)
    flake = smooth(.50, .56, .6 * f(cells * 2, cells * 4, 4) + .4 * f(cells * 8, cells * 14, 5))
    lines = smooth(.62, .8, f(cells, cells * 40, 6)) * smooth(.4, .6, f(cells * 2, cells * 2, 7))
    colour = mix(np.ones((size, size, 3)) * [.315, .230, .180], [.49, .365, .290], smooth(.25, .75, cloud))
    colour = mix(mix(colour, [.385, .240, .160], .50 * flake), [.24, .165, .12], .30 * lines)
    return colour, .0005 * flake - .0003 * lines + .0002 * f(cells * 20, cells * 20, 8), np.clip(.50 + .25 * flake + .15 * (cloud - .5), .3, 1), .22 * (1 - .8 * flake)


def rust_plain(folder, size=1024):
    colour, high, rough, metal = rust(size, 400, 4)
    paint.tile(folder, 'rui_rust', (.8, .8), colour, high, rough, metal=metal)


def rust_bowl(folder, size=1024):
    """One panel of the bowl. As in the original, a group of pressed ribs sits in the middle and a seam runs down the side."""
    colour, high, rough, metal = rust(size, 420, 2)
    v, u = np.meshgrid(*[(np.arange(size) + .5) / size] * 2, indexing='ij')
    rib = np.zeros((size, size))
    for k in range(5):
        rib = np.maximum(rib, smooth(0, .010, .020 - abs(v - .33 - .085 * k)) * smooth(0, .015, .17 - abs(u - .5)))
    seam = np.maximum(smooth(.008, .003, np.minimum(u, 1 - u)), smooth(.008, .003, np.minimum(v, 1 - v)))
    edge = smooth(.004, 0, abs(np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) - .016))
    colour = mix(mix(mix(colour, [.66, .48, .36], .35 * rib), [.17, .115, .085], .7 * seam), [.64, .46, .34], .30 * edge)
    # Every second side is darker and has no ribs. The picture holds one side of each kind.
    plain = mix(mix(rust(size, 450, 2)[0] * .58, [.17, .115, .085], .7 * seam), [.44, .33, .26], .30 * edge)
    both = lambda a, b: np.concatenate([a, b], 1)
    high = high - .004 * seam
    paint.tile(folder, 'rui_rustbowl', (.68, .34), both(colour, plain), both(high + .007 * blur(rib, size * .003), high), both(rough, rough), metal=both(metal * (1 - seam), metal * (1 - seam)), cavity=both(1 - .5 * seam, 1 - .5 * seam))


def screens(folder, size=2048):
    """The three screens of a computer, in the rows and the colours of the original. The signs on them are made up."""
    glow, green = Carving(size, (1, 1)), Carving(size, (1, 1))
    for row in range(3):
        rng, y = np.random.default_rng(60 + row), .26 + row * .25
        x0, x1, y0, y1 = .035, .285, y + .03, y + .205
        for x in np.arange(x0 + .01, x1 - .07, .0165):                     # Bars of different height, as on a plan of a building.
            if rng.random() < .75:
                glow.line([(x, y1), (x, y1 - rng.uniform(.03, .125))], .0045, int(rng.integers(150, 255)))
        for _ in range(9):
            a = np.array([rng.uniform(x0, x1 - .08), rng.uniform(y0 + .02, y1 - .01)])
            b = a + [rng.uniform(.03, .08), 0]
            glow.line([a, b, b + [0, rng.uniform(-.03, .03)]], .0035, int(rng.integers(120, 230)))
        glow.signs((x0, y0 - .008), (x0 + .15, y0 - .008), .014, 70 + row)
        middle, r = (x1 - .045, y0 + .035 + .06 * (row == 2)), .030 + .014 * (row == 2)
        ring = lambda q, a=0, b=360: [(middle[0] + q * np.cos(np.radians(t)), middle[1] + q * np.sin(np.radians(t))) for t in np.linspace(a, b, 60)]
        (glow if row == 2 else green).line(ring(r), .004)
        green.line(ring(r * .55, 20, 290), .004)
        green.signs((x1 - .085, y0 + .10), (x1 - .01, y0 + .10), .020, 80 + row)
    a, b = glow.done(size * .0006), green.done(size * .0006)
    soft = lambda x: np.maximum(x, .30 * np.clip(blur(x, size * .006) * 1.6, 0, 1))
    line = .88 + .12 * np.cos((np.arange(size) + .5) * np.pi / 3)[:, None]
    light = (soft(a)[..., None] * [.16, .72, .86] + soft(b)[..., None] * [.20, .85, .45]) * line[..., None]
    light = np.clip(light + [.004, .012, .016], 0, 1)
    dust = near.field(6, 6, 440, size)
    paint.tile(folder, 'rui_screen', (1.2, 1.2), light * .5 + .012, np.zeros((size, size)), .22 + .25 * smooth(.4, .8, dust))
    paint.tga(f'{folder}/rui_screen_e.tga', light)


def flag_cloth(folder, size=2048):
    """The cloth of the war flag. It is coarse, pale and stained, and the olive sign of the Rakata is dyed into it."""
    from PIL import Image, ImageDraw
    f = lambda a, b, k: near.field(a, b, 460 + k, size)
    image = Image.new('L', (size, size), 0)
    draw = ImageDraw.Draw(image)
    def curve(a, b, c, n=24):
        t = np.linspace(0, 1, n)[:, None]
        return [tuple(p) for p in (1 - t) ** 2 * np.array(a, float) + 2 * t * (1 - t) * np.array(b, float) + t ** 2 * np.array(c, float)]
    top = [(92, 52), (110, 52)] + curve((110, 52), (115, 138), (94, 190)) + [(45, 190)] + curve((45, 190), (88, 130), (92, 52))
    low = [(33, 228), (90, 228)] + curve((90, 228), (96, 268), (115, 300)) + curve((115, 300), (109, 345), (118, 448)) + [(103, 448)] + curve((103, 448), (80, 330), (33, 228))
    place = lambda x, y: ((x - 5) / 240 * size, y / 497 * size)
    for shape in (top, low):
        draw.polygon([place(x, y) for x, y in shape], fill=255)
        draw.polygon([place(250 - x, y) for x, y in shape], fill=255)
    for x in (62, 160):                                       # The two small parts beside the middle have round outer ends.
        draw.rounded_rectangle([place(x, 197), place(x + 28, 221)], radius=size * .030, fill=255)
    draw.ellipse([place(87, 150), place(163, 277)], fill=0)
    draw.ellipse([place(92, 155), place(158, 272)], fill=255)
    sign = blur(np.asarray(image, float) / 255, size * .0012)
    v, u = np.meshgrid(*[(np.arange(size) + .5) / size] * 2, indexing='ij')
    warp, weft = (.5 + .5 * np.cos(2 * np.pi * n * x) for n, x in ((130, u + .0008 * f(4, 60, 1)), (350, v + .0005 * f(60, 4, 2))))
    over = (np.floor(u * 130) + np.floor(v * 350)) % 2
    weave = np.where(over > 0, warp, weft)
    thread = .5 * f(130, 6, 3) + .5 * f(5, 350, 4)
    colour = mix(np.ones((size, size, 3)) * [.70, .66, .55], [.88, .84, .73], smooth(.2, .8, thread))
    faded = sign * (.90 - .25 * smooth(.5, .75, f(9, 14, 5)) - .12 * thread)
    colour = mix(colour, [.175, .180, .090], faded)
    stain = np.clip(.5 * smooth(.50, .75, .6 * f(3, 5, 6) + .4 * f(11, 18, 7)) + .75 * smooth(.78, 1.02, v + .12 * (f(7, 5, 8) - .5)), 0, 1)
    hem = smooth(.006, .002, abs(np.minimum(u, 1 - u) - .035)) * smooth(.3, .5, np.cos(2 * np.pi * v * 90) * .5 + .5)
    colour = mix(colour * (.80 + .20 * weave)[..., None], [.40, .31, .21], .50 * stain)
    colour = mix(colour, [.45, .40, .30], .5 * hem)
    turn = lambda x: x[::-1]
    paint.tile(folder, 'rui_flag', (.48, 1.30), turn(colour), turn(.0006 * weave - .0008 * hem), .92, cavity=turn(.75 + .25 * weave))


def flag_frame(folder, size=1024):
    """The grey frame of the war flag. U runs across it and V along it. A row of small sunk squares follows the inner side."""
    f = lambda a, b, k: near.field(a, b, 480 + k, size)
    v, u = np.meshgrid(*[(np.arange(size) + .5) / size] * 2, indexing='ij')
    t = v * 6 % 1
    hole = smooth(0, .03, .13 - abs(u - .30)) * smooth(0, .06, .33 - abs(t - .5))
    line = smooth(.014, .006, abs(u - .60))
    worn = smooth(.55, .75, .5 * f(6, 6, 1) + .5 * f(22, 22, 2))
    colour = mix(np.ones((size, size, 3)) * [.46, .445, .43], [.60, .585, .565], smooth(.25, .8, .6 * f(4, 4, 3) + .4 * f(16, 16, 4)))
    colour = mix(mix(colour, [.34, .29, .25], .45 * worn), [.27, .255, .245], .60 * np.maximum(hole, .7 * line))
    high = -.005 * blur(hole, size * .004) - .002 * line - .0004 * worn + .0002 * f(60, 60, 5)
    paint.tile(folder, 'rui_flagframe', (.14, .6), colour, high, .62 + .25 * worn, cavity=1 - .3 * hole)


def second(work):
    return lambda field, figure, cut: work(field, figure, cut, True)


JOBS = dict(rui_tall=tall, rui_tall2=lambda to: tall(to, name='rui_tall2', work=second(tall_work), seed=420), rui_ashlar2=lambda to: ashlar(to, name='rui_ashlar2', work=second(wall_work), seed=430), rui_trim_b2=lambda to: sheet(to, 'rui_trim_b2'),
            rui_rib=rib, rui_plain=lambda to: ashlar(to, 2048, 3., 'rui_plain', work=None), rui_dark=lambda to: ashlar(to, 2048, 6., 'rui_dark', OLD * DARKER), rui_darkglyph=lambda to: glyph(to, 2048, 'rui_darkglyph', OLD * DARKER), rui_old=lambda to: ashlar(to, 2048, 6., 'rui_old', OLD), rui_oldglyph=lambda to: glyph(to, 2048, 'rui_oldglyph', OLD), rui_rust=rust_plain, rui_rustbowl=rust_bowl, rui_screen=screens, rui_flag=flag_cloth, rui_flagframe=flag_frame,
            rui_map=star_map, rui_mapfoot=map_foot, rui_mapstar=map_star, rui_door=door, rui_sky=sky, rui_trim_a=lambda to: sheet(to, 'rui_trim_a'), rui_trim_b=lambda to: sheet(to, 'rui_trim_b'), rui_floor=floor, rui_ashlar=ashlar, rui_glyph=glyph)


def job(name, folder):
    JOBS[name](folder)
    return name


if __name__ == '__main__':
    to, names = Path(sys.argv[1]), sys.argv[2:] or list(JOBS)
    with ProcessPoolExecutor(2) as pool:
        print(*pool.map(job, names, [to] * len(names)))
