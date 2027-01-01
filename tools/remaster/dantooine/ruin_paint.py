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


def sheet(folder, name, size=4096, metres=6.):
    """A sheet of carved bands. The large steps are real shapes, so the normal map only gets what the builder does not carve."""
    bands = ruin.SHEETS[dict(rui_trim_a='lrk_trim01', rui_trim_b='lrk_trim02')[name]]
    colour, fine, broken, crack = weather(size, 40 if name.endswith('a') else 70, metres)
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
    else:                                                     # A fret of small lines covers the mask panels and the lowest blocks.
        fret = frets(size, 9)
        zone = np.maximum(box(t, .541, .713) * box(u * 4 % 1, .22, .80), np.maximum(box(t, .803, .857), box(t, .899, .943))) * (1 - .8 * broken)
        small = small - .0006 * fret * zone
        dirt = np.maximum(dirt, .12 * fret * zone)
    run = f(6, 90, 64) * smooth(.30, .75, f(4, 30, 65))
    colour = mix(colour, DARK, np.clip(.30 * hole + .22 * dirt + .06 * smooth(.35, .65, run), 0, .6))
    colour = mix(colour, PALE * 1.15, .40 * edge * (1 - broken))
    high = small * metres + fine
    rough = .80 + .10 * (f(40, 40, 66) - .5) - .10 * edge + .05 * hole
    paint.tile(folder, name, (metres, metres), np.clip(colour, 0, 1), high, np.clip(rough, .3, 1), cavity=np.clip(1 - .40 * hole - .12 * dirt, .4, 1))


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
    step = .5 * smooth(.2, .9, f(3, 3, 97)) * top     # Thousands of feet have polished parts of the floor.
    paint.tile(folder, 'rui_floor', (metres, metres), np.clip(colour * 1.20, 0, 1), high, np.clip(.84 - .30 * step - .05 * lean[..., 1], .32, 1), cavity=np.clip(.80 + .20 * top, 0, 1), depth=.02)


def ashlar(folder, size=4096, metres=6.):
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
    paint.tile(folder, 'rui_ashlar', (metres, metres), np.clip(colour, 0, 1), .006 * face + .001 * tone * face + fine, .84 + .10 * (f(30, 30, 126) - .5), cavity=np.clip(.80 + .20 * face, 0, 1))


def glyph(folder, size=4096):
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
    paint.tile(folder, 'rui_glyph', metres, np.clip(colour, 0, 1), h * .55 + fine, .84 + .08 * (f(30, 30, 151) - .5), cavity=np.clip(1 - .8 * hole, .15, 1), depth=.16)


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


JOBS = dict(rui_map=star_map, rui_mapfoot=map_foot, rui_mapstar=map_star, rui_door=door, rui_sky=sky, rui_trim_a=lambda to: sheet(to, 'rui_trim_a'), rui_trim_b=lambda to: sheet(to, 'rui_trim_b'), rui_floor=floor, rui_ashlar=ashlar, rui_glyph=glyph)


def job(name, folder):
    JOBS[name](folder)
    return name


if __name__ == '__main__':
    to, names = Path(sys.argv[1]), sys.argv[2:] or list(JOBS)
    with ProcessPoolExecutor(2) as pool:
        print(*pool.map(job, names, [to] * len(names)))
