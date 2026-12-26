"""Paint the old stone of the Grove's ruins on Dantooine.

The average colour of the original's stone sets its tone. The rest is drawn
from scratch.
"""
import argparse
from pathlib import Path

import numpy as np

from dantooine_paint import SIDE, blur, cells, match, noise, smooth, write


def ruin(folder, rng):
    """Weathered block stone with cracks, pits, dark streaks and dry moss."""
    shape = (SIDE, SIDE)
    broad, crumbs = noise(rng, shape, 4, 1.9), noise(rng, shape, 20, 1.5)
    grain, layers = noise(rng, shape, 110, 1.0), noise(rng, shape, 12, 1.7, (1.2, .55))
    streak = noise(rng, shape, 7, 1.7, (.55, 1.2))
    warp = (.8 * blur(crumbs, 3), .8 * blur(broad, 3))
    a, b, _ = cells(rng, shape, 4, warp)
    crack = (1 - smooth(.0, .022, b - a)) * smooth(-.4, .5, crumbs + broad)
    a, b, _ = cells(rng, shape, 26, warp)
    chips = (1 - smooth(.0, .06, b - a)) * smooth(-.1, 1, broad)
    pits = smooth(1.2, 2.3, noise(rng, shape, 70, 1.3))
    flakes = smooth(.35, .55, crumbs + .5 * layers)
    height = (.5 + .09 * broad + .05 * crumbs + .05 * layers + .012 * grain + .07 * flakes
              - .34 * crack - .06 * chips - .13 * pits)
    warm, cool = np.array([118, 103, 86], 'f4'), np.array([96, 88, 80], 'f4')
    mix = smooth(-.8, 1.4, broad - .5 * layers)[..., None]
    rock = warm * (1 - mix) + cool * mix
    rock = rock * (.94 + .07 * crumbs + .06 * layers + .06 * grain + .07 * flakes - .55 * crack - .16 * chips - .36 * pits)[..., None]
    rock = rock * (1 - .24 * smooth(-.2, 2.2, streak))[..., None]
    fine = noise(rng, shape, 160, .9)
    moss = smooth(.95, 1.9, .8 * noise(rng, shape, 7, 1.7) + .5 * crumbs - .3 * flakes + .8 * crack)
    tone = np.array([88, 80, 54], 'f4') * (.86 + .22 * fine)[..., None]
    rock = rock * (1 - .75 * moss[..., None]) + tone * .75 * moss[..., None]
    height = height + .05 * moss * (1 + .5 * fine)
    write(folder, 'dr_ruin', match(rock, (104, 90, 73)), height, .84 + .10 * moss, 2.4, .05)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    ruin(args.out, np.random.default_rng(1460))
    print('painted ruin')


if __name__ == '__main__':
    main()
