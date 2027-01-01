"""The carvings of the ancient ruins: signs, stepped bands, masks and rows of figures, and the wear that has eaten much of them.

The bands follow two things in the original game. The ruins themselves have stacked masks and a frieze of round figures. The tombs of
Korriban have stepped hooks, deep U-shaped holes and diamonds. The signs are made up for this remaster. The figures are Builders, with the
tall heads and the eyes on stalks that the game shows, and the people who had to work for them.
"""
import numpy as np

import near

# The signs as strokes in a square: from x, y to x, y. Y runs down. Every stroke is a wedge that starts wide and ends in a point.
SIGNS = [
    [(.5, 0, .5, 1), (.5, .2, .95, .45), (.5, .5, .05, .75)], [(.5, 0, .5, 1), (.5, 0, .05, .45), (.5, 0, .95, .45)],
    [(.1, .05, .9, .05), (.5, .05, .5, 1), (.5, .55, .95, .95)], [(.1, 0, .1, 1), (.1, 0, .9, .5), (.9, .5, .9, 1), (.48, .6, .48, 1)],
    [(.5, 0, .1, .7), (.5, 0, .9, .7), (.5, .45, .5, 1)], [(.9, 0, .15, .5), (.15, .5, .9, 1), (.6, .5, .95, .5)],
    [(.1, .1, .9, .1), (.9, .1, .9, .6), (.9, .6, .2, 1)], [(.5, 0, .5, .6), (.1, .35, .9, .35), (.5, .6, .15, 1), (.5, .6, .85, 1)],
    [(.15, 0, .15, 1), (.15, 1, .9, 1), (.9, 1, .9, .5), (.52, .2, .52, .75)], [(.5, 0, .05, .5), (.5, 0, .95, .5), (.95, .5, .5, 1), (.05, .5, .5, 1)],
    [(.8, 0, .3, .35), (.3, .35, .8, .65), (.3, .35, .3, 1)], [(.1, 0, .9, 0), (.1, 0, .1, .5), (.1, .5, .9, .5), (.5, .5, .5, 1), (.9, .5, .9, .8)],
    [(.5, 0, .5, 1), (.1, .7, .5, 1), (.9, .7, .5, 1), (.2, .2, .8, .2)], [(.1, 0, .1, .7), (.5, .15, .5, 1), (.9, 0, .9, .7)],
    [(.9, .05, .1, .95), (.1, .35, .5, .05), (.9, .65, .5, .95)], [(.2, .05, .9, .05), (.2, .05, .2, .95), (.5, .3, .9, .5), (.5, .7, .9, .95)]]


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


class Picture:
    """A grey picture of the surface in metres, with Y up from the foot. Shapes that leave one side come back on the other."""

    def __init__(self, size, metres, tone=0):
        from PIL import Image, ImageDraw
        self.size, self.metres = size, metres
        self.image = Image.new('L', (size, size), tone)
        self.draw = ImageDraw.Draw(self.image)
        self.scale = np.array([size / metres[0], size / metres[1]])

    def face(self, points, tone=255):
        p = np.asarray(points, float) * self.scale
        for x in (-self.size, 0, self.size):
            q = p + [x, 0]
            if q[:, 0].max() >= 0 and q[:, 0].min() <= self.size:
                self.draw.polygon([tuple(a) for a in q], fill=tone)

    def box(self, x0, x1, y0, y1, tone=255):
        self.face([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], tone)

    def round(self, x, y, r, tone=255, tall=1.):
        t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        self.face(np.c_[x + r * np.cos(t), y + r * tall * np.sin(t)], tone)

    def line(self, a, b, wide, tone=255, end=None):
        a, b = np.asarray(a, float), np.asarray(b, float)
        way = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        side = np.array([-way[1], way[0]]) / 2
        end = wide if end is None else end
        self.face([a + side * wide - way * wide * .3, a - side * wide - way * wide * .3, b - side * end, b + side * end], tone)

    def done(self):
        return np.asarray(self.image, np.float32) / 255


def sign(pic, k, x, y, high, tone=255):
    """One sign with its foot at y and its left side at x."""
    for x0, y0, x1, y1 in SIGNS[k % len(SIGNS)]:
        pic.line((x + x0 * high * .72, y + (1 - y0) * high), (x + x1 * high * .72, y + (1 - y1) * high), high * .23, tone, high * .10)


def writing(pic, x0, x1, y, high, rng, tone=255):
    """One line of text. Words have two to six signs, and a small diamond parts them."""
    count = max(int((x1 - x0) / (high * .98)), 1)
    step, left = (x1 - x0) / count, 0
    for k in range(count):
        x = x0 + step * k + (step - high * .72) / 2
        if left == 0 and k:
            m, r = np.array([x + high * .36, y + high * .5]), high * .15
            pic.face([m + [0, r], m + [r, 0], m - [0, r], m - [r, 0]], tone)
            left = int(rng.integers(2, 7))
            continue
        left = left - 1 if k else int(rng.integers(2, 7))
        sign(pic, int(rng.integers(0, len(SIGNS))), x, y, high, tone)


def hooks(pic, y0, y1, count, wide):
    """A band of stepped spirals that stand on their heads in turn, as on the walls of Korriban. The line never crosses itself."""
    a, h = pic.metres[0] / count, y1 - y0
    path = np.array([(0, .06), (.86, .06), (.86, .94), (.20, .94), (.20, .36), (.58, .36), (.58, .64)])
    for k in range(count):
        q = np.c_[(k + path[:, 0]) * a, y0 + (path[:, 1] if k % 2 else 1 - path[:, 1]) * h]
        for u, v in zip(q[:-1], q[1:]):
            pic.line(u, v, wide)


def holes(pic, y0, y1, count):
    """A band of deep U-shaped holes in pairs that look at each other, with a bar between every second pair."""
    a, h = pic.metres[0] / count, y1 - y0
    for k in range(count):
        x = k * a
        for low in (0, 1):
            f = lambda u0, u1, v0, v1: pic.box(x + u0 * a, x + u1 * a, y0 + (v0 if low else 1 - v1) * h, y0 + (v1 if low else 1 - v0) * h)
            if k % 2:
                f(.14, .86, .58, .72), f(.14, .30, .72, .92), f(.70, .86, .72, .92), f(.40, .60, .84, .94)
            else:
                f(.18, .36, .56, .94), f(.64, .82, .56, .94), f(.36, .64, .56, .70)


def diamonds(pic, y0, y1, count, wide):
    a, m, h = pic.metres[0] / count, (y0 + y1) / 2, (y1 - y0) / 2
    for k in range(count):
        c = np.array([(k + .5) * a, m])
        for s in (.92, .52):
            p = [c + np.array(q) * [a / 2 * s, h * s] for q in ((0, 1), (1, 0), (0, -1), (-1, 0))]
            for u, v in zip(p, p[1:] + p[:1]):
                pic.line(u, v, wide)


def builder(pic, cut, x, y, h, pose, way=1):
    """A Builder in a long robe. The raised body goes to `pic` and the lines on it go to `cut`."""
    at = lambda u, v: (x + way * u * h, y + v * h)
    shape = lambda *p: pic.face([at(*q) for q in p])
    shape((-.15, 0), (.17, 0), (.11, .34), (.13, .62), (.06, .70), (-.06, .70), (-.13, .62), (-.10, .34))
    shape((-.045, .68), (.045, .68), (.045, .76), (-.045, .76))
    shape((-.055, .74), (.055, .74), (.10, .83), (.085, .93), (.04, 1.), (-.04, 1.), (-.085, .93), (-.10, .83))
    pic.line(at(-.17, .865), at(.17, .865), .035 * h)
    for s in (-1, 1):
        pic.round(*at(s * .175, .865), .032 * h)
        cut.round(*at(s * .175, .865), .013 * h)
        cut.line(at(s * .02, .80), at(s * .055, .95), .012 * h)
    arm = lambda *p: [pic.line(at(*a), at(*b), .055 * h) for a, b in zip(p[:-1], p[1:])]
    if pose == 'staff':
        arm((.11, .60), (.24, .48), (.27, .62)), arm((-.11, .60), (-.19, .44), (-.10, .34))
        pic.line(at(.27, 0), at(.27, 1.08), .026 * h)
        p = [at(.27, 1.20), at(.33, 1.11), at(.27, 1.02), at(.21, 1.11)]
        pic.face(p), cut.round(*at(.27, 1.11), .018 * h)
    elif pose == 'praise':
        for s in (-1, 1):
            arm((s * .11, .60), (s * .25, .62), (s * .28, .84))
    else:                                                     # It points the way.
        arm((.11, .60), (.26, .58), (.44, .62)), arm((-.11, .60), (-.19, .44), (-.10, .34))
    for v in (.07, .12, .36):
        half = .15 - .1 * v
        cut.line(at(-half, v), at(half, v), .014 * h)
    cut.line(at(0, .12), at(0, .36), .014 * h), cut.line(at(-.07, .66), at(0, .50), .014 * h), cut.line(at(.07, .66), at(0, .50), .014 * h)


def worker(pic, cut, x, y, h, way=1, load=True):
    """A bent worker with a stone on the back."""
    at = lambda u, v: (x + way * u * h, y + v * h)
    for p in ([(-.05, .42), (-.20, .22), (-.12, .0)], [(.02, .42), (.14, .24), (.10, .0)], [(.16, .62), (.30, .44), (.34, .58)]):
        for a, b in zip(p[:-1], p[1:]):
            pic.line(at(*a), at(*b), .09 * h)
    pic.face([at(-.12, .38), at(.07, .36), at(.26, .66), at(.14, .76), at(-.06, .62)])
    pic.round(*at(.31, .76), .085 * h)
    if load:
        pic.face([at(-.26, .66), at(.10, .84), at(-.02, 1.08), at(-.38, .90)])
        cut.line(at(-.27, .78), at(.03, .93), .018 * h)
    cut.line(at(-.02, .46), at(.16, .66), .016 * h)


def forge(pic, cut, x, y, r):
    """The ball of stars between three fins, with rays round it. It is the sign of what the Builders made."""
    for k in range(12):
        t = np.pi / 6 * k + np.pi / 12
        d = np.array([np.cos(t), np.sin(t)])
        pic.line(np.array([x, y]) + d * r * 1.22, np.array([x, y]) + d * r * (1.75 if k % 2 else 1.50), r * .17, 255, r * .03)
    pic.round(x, y, r * 1.08)
    cut.round(x, y, r * .92), cut.round(x, y, r * .80, 0)
    for s, u in ((.62, .10), (.30, .30)):
        for a, b in (((-s, -u), (s, u)), ((-u, s), (u, -s))):
            cut.line((x + a[0] * r, y + a[1] * r), (x + b[0] * r, y + b[1] * r), r * .05)
    rng = np.random.default_rng(3)
    for _ in range(9):
        t, q = rng.uniform(0, 2 * np.pi), rng.uniform(.2, .68) * r
        cut.round(x + q * np.cos(t), y + q * np.sin(t), r * .055)


def spire(pic, cut, x, y, h):
    pic.face([(x - .13 * h, y), (x + .13 * h, y), (x + .055 * h, y + .9 * h), (x, y + h), (x - .055 * h, y + .9 * h)])
    for k in range(4):
        cut.line((x - .05 * h, y + (.16 + .18 * k) * h), (x + .05 * h, y + (.16 + .18 * k) * h), .03 * h)


def march(pic, cut, y, h, order):
    """A row of figures that fills the whole width. `order` holds the names of the figures."""
    step = pic.metres[0] / len(order)
    for k, name in enumerate(order):
        x = (k + .5) * step
        if name in ('staff', 'praise', 'point'):
            builder(pic, cut, x, y, h * .84, name, 1 if k % 2 == 0 else -1)
        elif name == 'forge':
            forge(pic, cut, x, y + h * .56, h * .25)
        elif name == 'spire':
            spire(pic, cut, x, y, h * .96)
        else:
            worker(pic, cut, x, y, h * .60, 1 if name == 'right' else -1)


def bearers(pic, cut, y0, y1, count):
    """The frieze under the lattice. Round Builders squat side by side and hold up the edge above them. Their wing-like cloaks fill the gaps."""
    a, h = pic.metres[0] / count, y1 - y0
    for k in range(count):
        x = (k + .5) * a
        at = lambda u, v: (x + u * h, y0 + v * h)
        for s in (-1, 1):
            for j in range(3):                                # The folds of the cloak.
                pic.line(at(s * .26, .60 - .13 * j), at(s * (.70 - .05 * j), .88 - .24 * j), .11 * h, 255, .05 * h)
            pic.line(at(s * .20, .56), at(s * .40, .66), .12 * h), pic.line(at(s * .40, .66), at(s * .34, .98), .11 * h)
            pic.round(*at(s * .27, .17), .15 * h), pic.line(at(s * .27, .05), at(s * .40, .05), .09 * h)
        pic.round(*at(0, .34), .28 * h)
        pic.face([at(u, v) for u, v in ((-.12, .56), (.12, .56), (.17, .74), (.11, .97), (-.11, .97), (-.17, .74))])
        pic.line(at(-.25, .78), at(.25, .78), .06 * h)
        for s in (-1, 1):
            pic.round(*at(s * .25, .78), .055 * h), cut.round(*at(s * .25, .78), .022 * h)
            cut.line(at(s * .03, .68), at(s * .08, .92), .022 * h), cut.line(at(s * .14, .06), at(s * .14, .22), .020 * h)
        cut.round(*at(0, .34), .15 * h), cut.round(*at(0, .34), .115 * h, 0), cut.round(*at(0, .34), .04 * h)


def mask(pic, cut, x0, x1, y0, y1, rng):
    """The face that the original stacks in its panels: a tall crown, round eyes in square frames, a broad nose and a row of teeth."""
    at = lambda u, v: (x0 + u * (x1 - x0), y0 + v * (y1 - y0))
    box = lambda p, a, b, c, d, tone=255: p.box(at(a, 0)[0], at(b, 0)[0], at(0, c)[1], at(0, d)[1], tone)
    w = (x1 - x0)
    for s in (0, 1):
        m = lambda a, b: (a, b) if s == 0 else (1 - b, 1 - a)
        box(pic, *m(.10, .42), .46, .70), box(cut, *m(.15, .37), .50, .66), pic.round(*at(.26 if s == 0 else .74, .58), .070 * w)
        for k in range(4):                                    # Ear pieces and the steps of the crown.
            box(pic, *m(.0, .07), .30 + .12 * k, .38 + .12 * k)
            box(pic, *m(.08 + .09 * k, .16 + .09 * k), .76, .82 + .045 * k)
    box(pic, .42, .58, .36, .64), box(pic, .36, .64, .36, .44), box(pic, .10, .90, .04, .32), box(cut, .19, .81, .13, .27)
    for a, b in ((.13, .22), (.78, .87)):                     # The corners of the mouth hang down.
        box(cut, a, b, .055, .17)
    for k in range(6):
        box(pic, .215 + .098 * k, .285 + .098 * k, .13 if k % 2 else .18, .20 if k % 2 else .25)
    for k in range(3):
        sign(cut, int(rng.integers(0, 16)), at(.20 + .24 * k, 0)[0], at(0, .90)[1], .075 * (y1 - y0))


def lost(size, seed, cells, share=.35):
    """Where time has taken the carving, from 0 (sharp) to 1 (gone). Each place is broken off along a rough edge, and round it the lines are only soft."""
    f = lambda a, k: near.field(a, a, seed + k, size)
    n = .74 * f(cells, 1) + .19 * f(cells * 2.7, 2) + .05 * f(cells * 9, 3) + .02 * f(cells * 34, 4)
    line = np.quantile(n[::16, ::16], 1 - share)
    return smooth(line - .010, line + .030, n), smooth(line - .13, line + .02, n)
