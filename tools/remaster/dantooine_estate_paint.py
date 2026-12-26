"""Paint the materials of the estates on Dantooine and of the swoop bike.

The estates have concrete, enamel on the chimneys and light in the long
windows. The average colour of the original's concrete sets its tone. The
rest is drawn from scratch.
"""
import argparse
import shutil
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from dantooine_paint import noise, smooth
from dantooine_speeders_paint import hide, metalwork, painted
from dantooine_walls_paint import concrete


def window(folder, rng):
    """A room behind frosted glass, brightest near the ceiling."""
    side = 256
    x, y = np.meshgrid((np.arange(side) + .5) / side, (np.arange(side) + .5) / side)
    edge = smooth(0, .10, np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)))
    glow = np.exp(-((y - .24) / .20) ** 2) + .40 * (1 - y) + .06 * noise(rng, (side, side), 5, 1.6)
    # Low shapes stand in front of the light.
    for low, high, top in ((.12, .34, .74), (.55, .86, .68)):
        inside = smooth(low - .03, low + .03, x) * (1 - smooth(high - .03, high + .03, x)) * smooth(top - .04, top + .04, y)
        glow = glow * (1 - .55 * inside)
    share = np.clip(glow * edge, 0, 1)[..., None]
    colour = np.array([34, 74, 72], 'f4') * (1 - share) + np.array([214, 246, 234], 'f4') * share
    Image.fromarray(np.rint(np.clip(colour * (.35 + .65 * edge[..., None]), 0, 255)).astype('u1')).save(folder / 'dr_window.tga')


def screen(folder, rng):
    """The lock's blue display: a chart, a line of text and a row of marks."""
    high, wide = 256, 160
    pixels = np.empty((high, wide, 3), 'f4')
    pixels[:] = (8, 14, 120)
    pixels += (10 * noise(rng, (high, wide), 4, 1.6))[..., None] * [.2, .3, 1]
    line, pale = (150, 180, 255), (225, 235, 255)
    for y in range(18, 60, 9):
        pixels[y:y + 3, 14:14 + int(rng.integers(40, 130))] = line
    pixels[70:73, 12:148] = pale
    for index, x in enumerate(range(22, 140, 20)):
        tall = int(rng.integers(20, 78))
        pixels[166 - tall:166, x:x + 9] = pale if index % 2 else line
    pixels[172:175, 12:148] = pale
    for y in (190, 206, 222):
        for x in range(14, 140, 14):
            if rng.uniform() < .75:
                pixels[y:y + 7, x:x + 9] = line
    pixels[1::4] *= .82
    Image.fromarray(np.rint(np.clip(pixels, 0, 255)).astype('u1')).save(folder / 'dr_screen.tga')


def sable(folder, rng):
    """The speeders' seat leather, dyed black for the swoop bike."""
    with tempfile.TemporaryDirectory() as made:
        hide(Path(made), rng)
        for end in ('_n', '_rm'):
            shutil.copyfile(Path(made) / f'ds_hide{end}.tga', folder / f'ds_sable{end}.tga')
        colour = np.asarray(Image.open(Path(made) / 'ds_hide.tga').convert('RGB'), 'f4')
    grey = colour.mean(-1, keepdims=True)
    colour = grey / grey.mean() * np.array([44, 42, 40], 'f4')
    Image.fromarray(np.rint(np.clip(colour, 0, 255)).astype('u1')).save(folder / 'ds_sable.tga')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('art', type=Path, help='the original textures as PNG files')
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2100)
    concrete(args.out, args.art, rng, 'dr_house', 2.5, source='lts_unwal07', joint=0)
    painted(args.out, rng, 'dr_white', (184, 181, 172), chips=2.1, rust=2.0, fade=.07, bleach=(158, 150, 138))
    painted(args.out, rng, 'dr_ochre', (186, 132, 48), chips=2.0, rust=2.0, fade=.08, bleach=(160, 124, 70))
    painted(args.out, rng, 'dr_gate', (182, 82, 34), chips=2.3, rust=2.6, fade=.08)
    painted(args.out, rng, 'ds_azure', (66, 88, 128), chips=1.9, rust=2.0, fade=.08)
    metalwork(args.out, rng, 'dr_band', (108, 130, 142), .45, .45, .4, .1, 1)
    Image.fromarray(np.full((64, 64, 3), (255, 248, 236), 'u1')).save(args.out / 'dr_bulb.tga')
    window(args.out, rng)
    screen(args.out, rng)
    # The swoop bike.
    painted(args.out, rng, 'ds_bone', (170, 143, 116), chips=2.2, rust=2.7, fade=.10, bleach=(188, 170, 148))
    sable(args.out, rng)


if __name__ == '__main__':
    main()
