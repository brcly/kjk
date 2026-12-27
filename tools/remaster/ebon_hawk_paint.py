"""Paint the materials of the Ebon Hawk.

The paint is smooth and satin. Fine panel lines, rivets and slots are pressed
into it. Dirt gathers in the seams, and the edges are rubbed bare. The
colours follow the original's texture and the KOTOR Remake's ship.

Each paint has two sets of maps. The plain one covers the middle of a plate.
The one that ends in `_rim` runs along the plate's border (`ebon_hawk.py`).
Its rows from 0 to 1/4 lead away from a seam, and its rows from 1/2 back to
1/4 lead away from a rounded edge of the hull. The lower half mirrors them.
"""
import argparse
from pathlib import Path

import numpy as np

from dantooine_paint import blur, noise, smooth
from dantooine_speeders_paint import edge, metalwork, mix, save

HULL_TILE, RIM, RIM_TILE = 2.6, .11, 1.3
COATS = dict(eh_white=(142, 138, 130), eh_pale=(130, 125, 115), eh_slate=(114, 115, 114), eh_rust=(114, 73, 57),
             eh_brick=(100, 63, 50), eh_ochre=(124, 88, 58))
DIRT = np.array([34, 29, 26], 'f4')


def lines(rng, side):
    """Fine panel lines, rivets, slots and small raised plates. Returns the
    height in millimetres and where the grooves are."""
    height, groove = np.zeros((side, side), 'f4'), np.zeros((side, side), 'f4')
    unit = side / HULL_TILE / 1000      # Texels per millimetre.
    px = lambda mm: max(1, int(round(mm * unit)))

    def mark(x0, y0, x1, y1, deep):
        x0, x1, y0, y1 = (int(np.clip(v, 0, side)) for v in (min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)))
        height[y0:y1, x0:x1] = -deep
        groove[y0:y1, x0:x1] = 1

    def part(x0, y0, x1, y1, depth):
        w, h = x1 - x0, y1 - y0
        if depth == 0 or min(w, h) < px(230):
            if rng.uniform() < .22:
                a = px(rng.uniform(22, 40))
                height[y0 + a:y1 - a, x0 + a:x1 - a] += rng.choice([-2.5, 2.5])
            kind = rng.uniform()
            if kind < .16:
                x, y = x0 + int(w * rng.uniform(.2, .6)), y0 + int(h * rng.uniform(.2, .6))
                for index in range(rng.integers(3, 6)):
                    mark(x + index * px(26), y, x + index * px(26) + px(10), y + px(70), 5)
            elif kind < .36:
                for x in np.arange(x0 + px(30), x1 - px(30), px(60)):
                    yy, xx = np.ogrid[-px(6):px(6) + 1, -px(6):px(6) + 1]
                    disc = np.clip(1 - (yy ** 2 + xx ** 2) / px(6) ** 2, 0, 1) ** .5 * 2.5
                    y, x = y0 + px(26), int(x)
                    target = height[y - px(6):y + px(6) + 1, x - px(6):x + px(6) + 1]
                    if target.shape == disc.shape:
                        target += disc
            return
        across = w > h if rng.uniform() < .85 else w <= h
        t = rng.uniform(.28, .72)
        wide = px(rng.choice([4, 5, 7]))
        if across:
            x = int(x0 + w * t)
            if rng.uniform() < .72:
                step = y0 + int(h * rng.uniform(.3, .7))
                shift = px(rng.choice([0, 0, 45, 80]))
                mark(x, y0, x + wide, step, 4)
                mark(x + shift, step, x + shift + wide, y1, 4)
                mark(x, step, x + shift + wide, step + wide, 4)
            part(x0, y0, x, y1, depth - 1)
            part(x + wide, y0, x1, y1, depth - 1)
        else:
            y = int(y0 + h * t)
            if rng.uniform() < .72:
                step = x0 + int(w * rng.uniform(.3, .7))
                shift = px(rng.choice([0, 0, 45, 80]))
                mark(x0, y, step, y + wide, 4)
                mark(step, y + shift, x1, y + shift + wide, 4)
                mark(step, y, step + wide, y + shift + wide, 4)
            part(x0, y0, x1, y, depth - 1)
            part(x0, y + wide, x1, y1, depth - 1)
    part(0, 0, side, side, 4)
    return blur(height, 1.), groove


def wear(rng, shape, base):
    """Satin paint with soft fading, streaks and a few small chips."""
    broad, mid, fine = noise(rng, shape, 3, 1.8), noise(rng, shape, 14, 1.5), noise(rng, shape, 300, .4)
    streak = noise(rng, shape, 30, 1.2, (.12, 2.2))
    colour = np.asarray(base, 'f4') * (1 + .050 * broad + .028 * mid + .012 * fine + .030 * streak)[..., None]
    # Thin smoke stains, as on a ship that has flown for years.
    smoke = smooth(.2, 2.6, .55 * noise(rng, shape, 5, 2.0) + .9 * noise(rng, shape, 9, 1.6, (.3, 1.8)))
    colour = mix(colour, DIRT * 1.5, smoke * .17)
    chips = smooth(2.75, 2.95, noise(rng, shape, 90, .9) + .6 * mid)
    colour = mix(colour, np.array([120, 114, 106], 'f4'), chips * .7)
    rough = .47 + .035 * mid + .02 * fine + .03 * broad + .02 * streak
    return colour, rough, chips, mid


def coat(folder, rng, name, base, side):
    colour, rough, chips, mid = wear(rng, (side, side), base)
    middle = np.median(colour.reshape(-1, 3), 0)
    height, groove = lines(rng, side)
    scale = side / 2048
    halo = np.clip(blur(groove, 14 * scale) * 2.4 + blur(groove, 4 * scale) * .9, 0, 1) * smooth(-1.4, 1.2, mid)
    colour = mix(colour, DIRT, np.clip(.42 * halo + .72 * groove, 0, .9))
    rough = np.clip(rough + .22 * halo, 0, 1)
    cavity = np.clip(1 - .75 * groove - .30 * halo, .2, 1)
    save(folder, name, colour, height - .3 * chips, rough, chips * .5, .001, cavity, HULL_TILE)
    rim(folder, rng, name + '_rim', base, middle)
    edge(folder, rng, name + '_edge', base)


def rim(folder, rng, name, base, middle):
    """The border of a plate, as the module's text describes."""
    side, quarter = 1024, 256
    shape = (side, side)
    colour, rough, chips, _ = wear(rng, shape, base)
    along = lambda scale: np.repeat(noise(rng, shape, scale, 1.)[:1], side, 0)
    ragged, slow, spots = noise(rng, shape, 60, 1.), along(9), noise(rng, shape, 26, 1.2)
    row = np.arange(side)[:, None]
    row = np.minimum(row, side - 1 - row)
    far = np.where(row < quarter, row, 2 * quarter - 1 - row) / quarter * RIM * np.ones((1, side))
    seam = row < quarter
    # The colour runs into the middle of the plate without a step.
    colour = mix(colour, middle, smooth(.5, 1, far / RIM))
    metal = np.array([150, 144, 136], 'f4') * (1 + .05 * ragged)[..., None]
    dirt = np.clip(np.exp(-np.maximum(far - .012, 0) / (.024 + .012 * np.clip(slow, -1, 1.5))) * (.36 + .08 * slow + .05 * spots), 0, .5)
    dirt = np.where(seam, dirt, 0) * smooth(1, .75, far / RIM)
    rub = smooth(.35, .9, ragged * .22 + slow * .30 + spots * .15 + np.where(seam, .62, .75) - far / np.where(seam, .013, .020))
    colour = mix(colour, DIRT, dirt)
    colour = mix(colour, metal, rub * np.where(seam, .45, .8))
    height = -.3 * rub.astype('f4')
    # Rivets, and short notches as on the Remake's seams.
    grid = np.arange(side) / side * RIM_TILE
    for place in np.arange(.065, RIM_TILE, .13):
        dot = np.hypot(grid[None] - place, far - .038)
        height = np.where(seam, height + 2.2 * np.sqrt(np.clip(1 - (dot / .0065) ** 2, 0, 1)), height)
        ring = np.where(seam, smooth(.012, .0065, dot) * smooth(.004, .0065, dot), 0)
        colour = mix(colour, DIRT, ring * .6)
    for place in rng.uniform(.05, RIM_TILE - .1, 2):
        notch = seam & (np.abs(grid[None] - place) < .022) & (far < .024)
        colour = mix(colour, DIRT, notch * .6)
        height = np.where(notch, -5, height)
    save(folder, name, colour, height, np.clip(rough + .25 * dirt - .1 * rub, 0, 1), rub * .75, .001,
         np.clip(1 - .55 * dirt, .3, 1), RIM_TILE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    for index, (name, base) in enumerate(COATS.items()):
        coat(args.out, np.random.default_rng(3100 + index), name, base, 2048 if name in ('eh_white', 'eh_rust') else 1024)
        print('painted', name, flush=True)
    # The yellow of the freighter in the Sandral Grounds.
    coat(args.out, np.random.default_rng(3150), 'fr_gold', (168, 116, 34), 1024)
    rng = np.random.default_rng(3200)
    metalwork(args.out, rng, 'eh_metal', (138, 136, 132), .44, .6, .30, .02, .5)
    metalwork(args.out, rng, 'eh_chrome', (196, 198, 202), .16, .95, .08, 0., .2)
    metalwork(args.out, rng, 'eh_gun', (84, 84, 86), .42, .65, .35, .02, .6)
    metalwork(args.out, rng, 'eh_green', (44, 52, 42), .48, .6, .6, .08, .4)
    metalwork(args.out, rng, 'eh_burnt', (92, 80, 72), .52, .7, .7, .20, .5)


if __name__ == '__main__':
    main()
