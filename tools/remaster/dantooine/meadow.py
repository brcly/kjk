"""Draws the grass, flowers and soil of the grassland and builds the plants' shapes.

    meadow.py <mod folder>

The shapes are in metres with Z up. Each object of a file is one variant of a plant.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# The picture of all meadow plants has 8 upright strips of colour, from the root at the bottom to the tip.
STRIPS = [
    ((.190, .155, .052), (.500, .425, .155)),   # 0 green gold blade
    ((.240, .170, .055), (.690, .510, .200)),   # 1 gold blade
    ((.230, .130, .048), (.590, .375, .160)),   # 2 russet blade
    ((.290, .205, .085), (.760, .600, .300)),   # 3 dry straw blade
    ((.290, .215, .085), (.600, .450, .190)),   # 4 stem
    ((.460, .310, .120), (.740, .540, .245)),   # 5 ripe ear
    ((.480, .250, .360), (.860, .560, .700)),   # 6 pink bud
    ((.200, .190, .070), (.420, .380, .150)),   # 7 leaf of the flower
]
SIZE = 512


def plant_picture(file):
    rng = np.random.default_rng(4)
    wide = SIZE // len(STRIPS)
    up = np.linspace(1, 0, SIZE)[:, None]
    rows = []
    for low, high in STRIPS:
        tone = np.asarray(low) * (1 - up ** .8) + np.asarray(high) * up ** .8
        across = np.abs(np.linspace(-1, 1, wide))
        ribs = .90 + .10 * np.cos(across * 9) + rng.normal(0, .035, (1, wide)) + .06 * (across < .10)
        spots = np.asarray(Image.fromarray((rng.random((40, 3)) * 255).astype('u1')).resize((wide, SIZE), Image.BICUBIC), float) / 255 - .5
        rows.append(tone[:, None, :] * (ribs * (1 + .22 * spots))[..., None])
    picture = np.clip(np.concatenate(rows, 1), 0, 1)
    Image.fromarray((np.concatenate([picture, np.ones(picture.shape[:2] + (1,))], -1) * 255).astype('u1')).save(file)


class Shapes:
    """Collects the variants of one plant and writes them as an OBJ file."""

    def __init__(self):
        self.lines, self.count, self.faces = [], 0, 0

    def variant(self, name):
        self.lines.append(f'o {name}')

    def ribbon(self, middle, side, strip, wide, low=0., high=1.):
        """A strip of quads along `middle`, `wide` at each place, coloured by a strip of the picture."""
        middle, side = np.asarray(middle, float), np.asarray(side, float)
        along = np.gradient(middle, axis=0)
        normal = np.cross(side, along)
        normal /= np.linalg.norm(normal, axis=1)[:, None] + 1e-9
        t = np.linspace(low, high, len(middle))
        for k, (p, n) in enumerate(zip(middle, normal)):
            for way in (-1, 1):
                q = p + side * way * wide[k] / 2
                turned = n + side * way * .45
                self.lines += ['v %.4f %.4f %.4f' % tuple(q), 'vt %.4f %.4f' % ((strip + .5 + way * .44) / len(STRIPS), t[k]),
                               'vn %.3f %.3f %.3f' % tuple(turned / np.linalg.norm(turned))]
        corner = lambda i: f'{i}/{i}/{i}'
        for k in range(len(middle) - 1):
            a = self.count + 2 * k + 1
            self.lines.append('f ' + ' '.join(map(corner, (a, a + 1, a + 3, a + 2))))
        self.count += 2 * len(middle)
        self.faces += 2 * (len(middle) - 1)

    def save(self, file):
        Path(file).write_text('\n'.join(self.lines) + '\n')


def arch(rng, root, turn, tall, bend, parts):
    """The middle line of a blade that rises and then bends over, and the way across it."""
    t = np.linspace(0, 1, parts + 1)
    out, up = bend * tall * t ** 2.2, tall * (t - .32 * bend * t ** 3)
    drift = rng.uniform(-.10, .10) * tall * t ** 2
    way, across = np.array([np.cos(turn), np.sin(turn), 0]), np.array([-np.sin(turn), np.cos(turn), 0])
    return np.asarray(root) + out[:, None] * way + drift[:, None] * across + up[:, None] * [0, 0, 1], across


def blades(shapes, rng, count, tall, wide, bend, strips, spread, parts=4):
    for _ in range(count):
        a, r = rng.uniform(0, 2 * np.pi), spread * np.sqrt(rng.random())
        turn = a + rng.uniform(-.9, .9)
        line, across = arch(rng, (np.cos(a) * r, np.sin(a) * r, -.02), turn, rng.uniform(*tall), rng.uniform(*bend), parts)
        w = rng.uniform(*wide) * np.array([.75, 1., .86, .55, .06][:parts + 1] if parts == 4 else [.8, 1., .6, .06])
        shapes.ribbon(line, across, strips[rng.integers(len(strips))], w)


def ear(shapes, rng, line, across, long, strip=5):
    """A ripe ear at the end of a stem. Short awns stand on it in three rows."""
    foot, way = line[-1], line[-1] - line[-2]
    way /= np.linalg.norm(way)
    for k in range(9):
        t = k / 9
        turn = k * 2.4
        out = np.cos(turn) * across + np.sin(turn) * np.cross(way, across)
        a = foot + way * long * t
        tip = a + (way * .75 + out * .55) * long * (.42 - .16 * t)
        side = np.cross(tip - a, out)
        side /= np.linalg.norm(side) + 1e-9
        shapes.ribbon([a, (a + tip) / 2 + out * .003, tip], side, strip, long * np.array([.04, .075, .012]), .2 + .3 * t, 1.)


def plants(folder):
    """Writes long grass, ripe grass with ears, dry tufts and the pink buds. Returns the number of triangles of each."""
    result = {}
    rng = np.random.default_rng(11)
    long = Shapes()
    for k in range(6):
        long.variant(f'long{k}')
        blades(long, rng, 22, (.38, .80), (.009, .015), (.30, .85), [0, 0, 0, 1, 1, 1, 2, 3], .21)
    ripe = Shapes()
    for k in range(6):
        ripe.variant(f'ripe{k}')
        blades(ripe, rng, 8, (.30, .60), (.007, .012), (.25, .7), [1, 1, 3, 2], .12)
        for _ in range(5):
            a, r = rng.uniform(0, 2 * np.pi), .12 * np.sqrt(rng.random())
            line, across = arch(rng, (np.cos(a) * r, np.sin(a) * r, -.02), a + rng.uniform(-1, 1), rng.uniform(.62, .95), rng.uniform(.12, .38), 4)
            ripe.ribbon(line, across, 4, np.array([.0055, .005, .0045, .004, .003]))
            ear(ripe, rng, line, across, rng.uniform(.10, .15))
    dry = Shapes()
    for k in range(5):
        dry.variant(f'dry{k}')
        blades(dry, rng, 20, (.16, .40), (.006, .010), (.6, 1.25), [2, 2, 3, 1], .13, 3)
    bud = Shapes()
    for k in range(5):
        bud.variant(f'bud{k}')
        blades(bud, rng, 5, (.16, .30), (.014, .022), (.45, .9), [7, 0], .05, 3)
        for _ in range(rng.integers(2, 5)):
            a = rng.uniform(0, 2 * np.pi)
            line, across = arch(rng, (np.cos(a) * .03, np.sin(a) * .03, -.02), a, rng.uniform(.42, .68), rng.uniform(.10, .30), 4)
            bud.ribbon(line, across, 4, np.array([.006, .0055, .005, .0045, .004]))
            foot, way = line[-1], (line[-1] - line[-2]) / np.linalg.norm(line[-1] - line[-2])
            high = rng.uniform(.060, .085)
            for petal in range(6):   # A closed bud of six petals that overlap.
                turn = petal * np.pi / 3
                out = np.cos(turn) * across + np.sin(turn) * np.cross(way, across)
                side = np.cross(way, out)
                r = np.array([.10, .27, .24, .06]) * high
                bud.ribbon([foot + way * high * h + out * q for h, q in zip((0, .30, .68, 1.), r)], side, 6, high * np.array([.12, .33, .30, .04]))
    fringe = Shapes()
    for k in range(6):       # Long dead grass that hangs over an edge. Here Z points down.
        fringe.variant(f'fringe{k}')
        for _ in range(20):
            a, r = rng.uniform(0, 2 * np.pi), .10 * np.sqrt(rng.random())
            t, long_, out = np.linspace(0, 1, 5), rng.uniform(.30, .95), rng.uniform(.10, .34)
            way, across = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
            line = (r + out * np.sin(t * 1.9))[:, None] * way + (long_ * t ** 1.4 - .06)[:, None] * [0, 0, 1] + (rng.uniform(-.12, .12) * t ** 2)[:, None] * across
            fringe.ribbon(line, across, [1, 1, 3, 2, 0][rng.integers(5)], rng.uniform(.016, .027) * np.array([.9, 1., .85, .55, .06]), .42, 1.)
    for name, shapes, count in (('fringe', fringe, 6), ('long', long, 6), ('ripe', ripe, 6), ('dry', dry, 5), ('bud', bud, 5)):
        shapes.save(folder / f'meadow_{name}.obj')
        result[name] = shapes.faces // count
    return result


def sheet(file):
    """The sheet of cells. The short blades take their colours from it."""
    cells = np.zeros((1024, 1024, 4))
    tones = [((.205, .190, .070), (.480, .410, .150)), ((.265, .200, .075), (.650, .485, .190)), ((.250, .160, .065), (.570, .365, .155))]
    for k in range(16):
        low, high = tones[k % 3]
        t = np.linspace(1, 0, 256)[:, None, None]
        x, y = k % 4, 3 - k // 4
        cells[y * 256:y * 256 + 256, x * 256:x * 256 + 256, :3] = np.asarray(low) * (1 - t) + np.asarray(high) * t
    cells[..., 3] = 1
    Image.fromarray((cells * 255).astype('u1')).save(file)


def waves(rng, size, octaves, first=4):
    """Smooth noise from 0 to 1 that repeats without a seam."""
    total, weight = np.zeros((size, size)), 0
    for k in range(octaves):
        n = first * 2 ** k
        small = np.pad(rng.random((n, n)), 2, mode='wrap')
        step = size // n
        big = np.asarray(Image.fromarray(small.astype('f4')).resize(((n + 4) * step,) * 2, Image.BICUBIC))
        total += big[2 * step:2 * step + size, 2 * step:2 * step + size] * .55 ** k
        weight += .55 ** k
    return np.clip(total / weight, 0, 1)


def soil(folder, name, seed, straws, colour, litter):
    """A picture of soil with dead grass on it, 1024 texels wide: colour with height, and the maps of its surface."""
    rng, n = np.random.default_rng(seed), 1024
    low, fine = waves(rng, n, 6), waves(rng, n, 5, 32)
    high = .34 * low + .16 * fine
    base = np.asarray(colour) * (.62 + .55 * low + .35 * (fine - .5))[..., None]
    for layer in range(5):       # Straws lie on each other in five layers.
        shape, tone = Image.new('L', (n, n)), Image.new('L', (n, n))
        a, b = ImageDraw.Draw(shape), ImageDraw.Draw(tone)
        for _ in range(straws):
            x, y, turn, long = *rng.uniform(0, n, 2), rng.uniform(0, np.pi), rng.uniform(26, 90)
            bow, value, wide = rng.uniform(-.5, .5), int(rng.integers(70, 255)), int(rng.integers(2, 4))
            t = np.linspace(-.5, .5, 7)
            line = np.stack([x + long * t * np.cos(turn + bow * t), y + long * t * np.sin(turn + bow * t)], 1)
            for dx in (-n, 0, n):
                for dy in (-n, 0, n):
                    q = line + [dx, dy]
                    if (q.max(0) > 0).all() and (q.min(0) < n).all():
                        points = [tuple(p) for p in q]
                        a.line(points, 255, wide)
                        b.line(points, value, wide)
        on, value = np.asarray(shape, float) / 255, np.asarray(tone, float) / 255
        kind = np.asarray(litter[layer % len(litter)])
        shade = np.asarray(shape.filter(ImageFilter.GaussianBlur(4)), float) / 255
        base *= (1 - .30 * shade * (1 - on))[..., None]
        base = base * (1 - on[..., None]) + (kind * (.45 + .75 * value[..., None])) * on[..., None]
        high = np.where(on > 0, np.maximum(high, .34 + .11 * layer + .10 * value), high)
    soft = np.asarray(Image.fromarray((np.clip(high, 0, 1) * 255).astype('u1')).filter(ImageFilter.GaussianBlur(.8)), float) / 255
    x, y = (np.roll(soft, -1, 1) - np.roll(soft, 1, 1)) * 3.2, (np.roll(soft, 1, 0) - np.roll(soft, -1, 0)) * 3.2
    size = np.sqrt(x * x + y * y + 1)
    around = np.asarray(Image.fromarray((soft * 255).astype('u1')).filter(ImageFilter.GaussianBlur(9)), float) / 255
    dark = np.clip(1 - 1.7 * np.clip(around - soft, 0, 1), .25, 1)
    save = lambda planes, file: Image.fromarray((np.clip(np.stack(planes, -1), 0, 1) * 255).astype('u1')).save(folder / file)
    save([base[..., 0], base[..., 1], base[..., 2], soft], f'{name}.png')
    save([.5 - .5 * x / size, .5 - .5 * y / size, np.clip(.93 - .12 * fine, 0, 1), dark], f'{name}_pbr.png')


def main():
    mod = Path(sys.argv[1])
    flora, ground = mod / 'flora/meadow', mod / 'ground/meadow'
    for folder in (flora, ground):
        folder.mkdir(parents=True, exist_ok=True)
    plant_picture(flora / 'meadow.png')
    sheet(flora / 'sheet.png')
    print('triangles of one plant', plants(flora))
    straw = [(.430, .325, .125), (.580, .440, .175), (.450, .285, .110), (.660, .520, .230)]
    soil(ground, 'turf', 21, 2600, (.370, .275, .115), straw)
    soil(ground, 'earth', 22, 260, (.300, .228, .145), straw)


if __name__ == '__main__':
    main()
