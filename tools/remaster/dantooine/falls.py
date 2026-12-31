"""Paints the two detail pictures of a waterfall that the game's water shader reads.

    falls.py <mod folder>

`water/fall_clumps.png` holds falling clumps of water. Red is how dense the water is, green its bright lower edge, blue
its height above the sheet, and alpha the grain of its spray. `water/fall_micro.png` holds finer lace. Red is the lace,
green the drops, and blue and alpha the slope of its surface. Down in the picture is down the fall. Both repeat.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 1024


def noise(across, down, seed, octaves=4):
    """Repeating noise from 0 to 1 with `across` by `down` cells in its first octave."""
    out, total = np.zeros((SIZE, SIZE)), 0
    for k in range(octaves):
        a, d = across << k, down << k
        grid = np.random.default_rng([seed, k]).random((d, a))
        x, y = np.arange(SIZE) * a / SIZE, np.arange(SIZE) * d / SIZE
        i, j = x.astype(int), y.astype(int)
        u, v = (t * t * (3 - 2 * t) for t in (x - i, y - j))
        top = grid[j][:, i] * (1 - u) + grid[j][:, (i + 1) % a] * u
        low = grid[(j + 1) % d][:, i] * (1 - u) + grid[(j + 1) % d][:, (i + 1) % a] * u
        out += (top * (1 - v)[:, None] + low * v[:, None]) * .5 ** k
        total += .5 ** k
    return out / total


def stretch(a):
    low, high = np.percentile(a, [1, 99])
    return np.clip((a - low) / (high - low), 0, 1)


def threads(across, down, seed):
    """Fine threads of water that run down the picture, sway a little and part. They repeat like the noise does."""
    sway = ((noise(5, 4, seed + 1, 3) - .5) * 70).astype(int)
    line = stretch(noise(across, down, seed, 3))
    return line[np.arange(SIZE)[:, None], (np.arange(SIZE)[None] + sway) % SIZE]


def strands(count, wide, long, seed, soft=.06):
    """Clumps with a bright lower edge and a tail that thins upward. The nearest clump covers the others. A higher
    `soft` blurs the lower edge."""
    rng = np.random.default_rng(seed)
    bend = (noise(7, 5, seed + 1) - .5) * 60
    dense, head, height = (np.zeros((SIZE, SIZE)) for _ in range(3))
    for level in np.sort(rng.random(count)):
        w, l = rng.uniform(*wide) * SIZE, rng.uniform(*long) * SIZE
        cx, cy = rng.random(2) * SIZE
        half, rows = int(w * 2.4) + 34, np.arange(int(l * 1.12))
        cols = np.arange(-half, half)
        yy, xx = (rows + int(cy)) % SIZE, (cols + int(cx)) % SIZE
        at = np.ix_(yy, xx)
        t = (rows / l)[:, None]                                         # 0 at the end of the tail, 1 at the lower edge.
        x = (cols[None] + bend[at]) / (w * (.35 + .75 * np.clip(t, 0, 1)))
        edge = 1 - .10 * x * x                                          # The lower edge is round.
        body = np.exp(-x * x) * np.clip(t / edge, 0, 1) ** .8 * np.clip((edge + .05 - t) / soft, 0, 1)
        front = body * np.exp(-((edge - t) / .13) ** 2)
        lift = level * .6 + .4 * body
        over = body * (.55 + .45 * level)
        dense[at] = dense[at] * (1 - over) + body * over
        head[at] = head[at] * (1 - over) + front * over
        height[at] = height[at] * (1 - over) + lift * over
    return stretch(dense), stretch(head), stretch(height)


def main(mod):
    a, b = strands(300, (.008, .034), (.35, .95), 3, .22), strands(1300, (.0025, .008), (.12, .42), 5, .16)
    wide, fine = threads(56, 3, 21), threads(170, 7, 23)
    grain = stretch(noise(128, 96, 9, 3))
    clumps = [stretch(.40 * a[0] + .22 * b[0] + .24 * wide + .20 * fine), np.clip((.55 * a[1] + .45 * b[1]) * (.45 + .75 * fine), 0, 1),
              stretch(.45 * a[2] + .20 * b[2] + .20 * wide + .15 * fine), np.clip(grain * (.35 + .65 * a[0]), 0, 1)]
    c = strands(2600, (.004, .012), (.03, .12), 7)
    lace = np.clip(1 - abs(stretch(noise(26, 14, 13)) - .5) * 3.4, 0, 1) * .55 + c[0] * .45
    drops = stretch(noise(200, 150, 15, 2)) ** 3 * (.3 + .7 * c[0])
    high = c[2] * .7 + lace * .3
    slope = [np.clip(.5 + (np.roll(high, -1, k) - np.roll(high, 1, k)) * 2.2, 0, 1) for k in (1, 0)]
    (mod / 'water').mkdir(exist_ok=True)
    for name, parts in (('fall_clumps', clumps), ('fall_micro', [stretch(lace), stretch(drops), *slope])):
        Image.fromarray((np.stack(parts, 2) * 255).round().astype(np.uint8), 'RGBA').save(mod / 'water' / f'{name}.png')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
