"""Paints the pictures that clay and stone show when the player stands close to them.

    near.py <mod folder>

A large picture covers a whole clay wall, so a single metre of it holds few details. The engine lays these small
pictures over it, along the axes of the world (`surface/materials.toml`). They only make the large picture lighter
and darker, so its colours stay. Every picture repeats without a seam.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SIDE = 1024


def field(down, across, seed, side=SIDE):
    """Soft noise from 0 to 1 that repeats, with about this many spots down and across."""
    f = np.fft.fftfreq(side) * side
    r = np.hypot(f[:, None] / down, f[None] / across)
    x = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(side, side))) * np.exp(-r ** 2)).real
    return np.clip(.5 + (x - x.mean()) / (5 * x.std()), 0, 1)


def valley(x, wide):
    """1 along the lines where the noise passes its middle, and 0 away from them."""
    return np.exp(-(abs(x - .5) / wide) ** 2)


def cells(side, count, seed, bend=None):
    """Broken pieces that fill the picture. Returns the distance to the nearest edge as a share of a piece, and the number of each piece."""
    rng = np.random.default_rng(seed)
    spot = rng.uniform(.12, .88, (count, count, 2))
    y, x = np.meshgrid(*[(np.arange(side) + .5) / side * count] * 2, indexing='ij')
    if bend is not None:
        x, y = x + bend[0], y + bend[1]
    row, column = np.floor(y).astype(int), np.floor(x).astype(int)
    first, second, number = np.full(x.shape, 9.), np.full(x.shape, 9.), np.zeros(x.shape, int)
    for i in range(-2, 3):
        for j in range(-2, 3):
            a, b = (row + i) % count, (column + j) % count
            d = np.hypot(column + j + spot[a, b, 0] - x, row + i + spot[a, b, 1] - y)
            nearer = d < first
            second = np.where(nearer, first, np.minimum(second, d))
            number = np.where(nearer, a * count + b, number)
            first = np.where(nearer, d, first)
    return second - first, number


def write(folder, name, metres, shade, height, rough):
    """`shade` is the light and dark around 1, and `height` is in metres."""
    step = metres / SIDE
    x = -(np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * step)
    y = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * step)
    long = np.sqrt(x ** 2 + y ** 2 + 1)
    around = sum(np.roll(height, (int(a * r), int(b * r)), (0, 1)) for r in (5, 14) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))) / 16
    open_ = np.clip(1 - np.maximum(around - height, 0) / .0035, .25, 1)
    level = np.clip((height - height.min()) / np.ptp(height), 0, 1)
    linear = np.clip(.22 * shade * (.55 + .45 * open_), .004, 1)
    save = lambda path, *parts: Image.fromarray((np.clip(np.stack(parts, -1), 0, 1) * 255 + .5).astype(np.uint8)).save(path, compress_level=4)
    tone = linear ** (1 / 2.2)
    save(folder / f'{name}.png', tone, tone, tone, level)
    save(folder / f'{name}_pbr.png', x / long / 2 + .5, y / long / 2 + .5, rough * np.ones_like(height), open_)


def clay(folder):
    """Dry clay. Rain has cut thin rills down the wall, and the skin between them crumbles into clods and splits."""
    broad, clod, crumb, grit = field(9, 14, 1), field(30, 38, 6), field(100, 120, 7), field(330, 330, 8)
    rill = np.clip((field(3, 20, 2) + .30 * (clod - .5) + .16 * (crumb - .5) - .60) * 4, 0, 1)
    knob = np.clip((field(44, 54, 5) + .25 * (crumb - .5) - .52) * 4, 0, 1)         # Hard knobs stand out where the soft clay has gone.
    edge, _ = cells(SIDE, 7, 11, [(field(20, 20, k) - .5) * .7 + (field(70, 70, k + 9) - .5) * .16 for k in (9, 10)])
    split = np.exp(-(edge / .016) ** 2) * np.clip((field(6, 6, 12) - .60) * 6, 0, 1)
    pebble = np.clip((field(80, 80, 14) - .80) * 14, 0, 1)                         # Small stones stick in the clay.
    height = .0060 * broad + .0040 * clod + .0030 * knob + .0022 * crumb + .0008 * grit + .0020 * pebble - .0050 * rill - .0035 * split
    shade = 1 + .20 * (broad - .5) + .34 * (clod - .5) + .16 * (knob - .4) + .44 * (crumb - .5) + .34 * (grit - .5) + .26 * pebble - .24 * rill - .36 * split
    write(folder, 'clay', 1.6, shade, height, .92 - .08 * pebble)


def stone(folder):
    """Old weathered stone. Its skin is pitted and grainy, thin cracks run through it, and flakes have come off."""
    large, middle, fine, grit = field(7, 7, 21), field(28, 28, 22), field(120, 120, 23), field(360, 360, 24)
    crack = valley(field(6, 5, 25) + .09 * (middle - .5), .010) * np.clip((field(5, 5, 26) - .60) * 6, 0, 1)
    flake = np.clip((field(11, 9, 27) + .14 * (middle - .5) + .05 * (fine - .5) - .55) * 26, 0, 1)
    pit = np.clip((field(75, 75, 28) - .72) * 9, 0, 1)
    height = .0030 * middle + .0020 * fine + .0008 * grit - .0024 * flake - .0016 * pit - .0035 * crack
    shade = 1 + .16 * (large - .5) + .30 * (middle - .5) + .40 * (fine - .5) + .34 * (grit - .5) - .10 * flake - .14 * pit - .36 * crack
    write(folder, 'stone', 1.1, shade, height, .88 + .08 * (fine - .5))


if __name__ == '__main__':
    to = Path(sys.argv[1]) / 'surface/near'
    if not to.exists() or max(p.stat().st_mtime for p in to.iterdir()) < Path(__file__).stat().st_mtime:
        to.mkdir(parents=True, exist_ok=True)
        clay(to)
        stone(to)
