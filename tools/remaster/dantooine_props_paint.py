"""Paint the materials of the benches, the rubble and the river stones on
Dantooine. The average colours of the original textures set their tones.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from dantooine_paint import blur, cells, match, noise, smooth, write
from dantooine_walls_paint import SHAPE, dirt, runs, weathered
from hardware import TILE


def area(art, name, box):
    """The average colour of a part of an original texture. `box` holds the
    left, top, right and lower edges as shares of its size."""
    picture = Image.open(art / f'{name}.png').convert('RGB')
    box = [int(share * size) for share, size in zip(box, picture.size * 2)]
    return np.asarray(picture.crop(box), 'f4').reshape(-1, 3).mean(0)


def bench(folder, art, rng):
    """Pale green cast stone, and the darker stone of the sunk panels."""
    for name, box, stain in (('dr_bench', (.02, .50, .98, .73), .16), ('dr_benchin', (.20, .02, .78, .44), .22)):
        colour, height, rough = weathered(rng, area(art, 'plc_chair1', box), .05, 1.9)
        worn = smooth(.5, 2.0, noise(rng, SHAPE, 9, 1.6))
        colour = dirt(colour, stain * runs(rng) + .14 * worn, (.52, .50, .44))
        write(folder, name, colour, height, rough - .12, TILE, .006)


def rubble(folder, art, rng):
    """Brown broken rock with dark cracks and rusty stains."""
    broad, mid = noise(rng, SHAPE, 5, 1.8), noise(rng, SHAPE, 22, 1.5)
    grain, bands = noise(rng, SHAPE, 120, .9), noise(rng, SHAPE, 16, 1.4, (.3, 1.6))
    a, b, _ = cells(rng, SHAPE, 9, (.8 * blur(mid, 3), .8 * blur(broad, 3)))
    crack = (1 - smooth(0, .06, b - a)) * smooth(-.9, .2, mid)
    pits = smooth(1.2, 2.3, noise(rng, SHAPE, 70, 1.2))
    rock = np.array([118, 100, 78], 'f4') * (1 + .10 * mid + .05 * grain + .13 * bands)[..., None]
    rust = smooth(.4, 1.8, broad + .5 * bands)[..., None]
    rock = rock * (1 - .5 * rust) + np.array([134, 84, 48], 'f4') * .5 * rust
    rock = rock * (1 - .80 * crack - .12 * pits)[..., None]
    height = .6 + .07 * mid + .02 * grain + .08 * bands - .35 * crack - .05 * pits
    write(folder, 'dr_rubble', match(rock, area(art, 'plc_rubble', (0, 0, 1, 1)) * 1.12), height, .90 + .04 * grain, .9, .014)


def pebble(folder, art, rng):
    """Smooth river stones. Broad patches give each stone its own tone."""
    a, b, name = cells(rng, SHAPE, 7)
    count = name.max() + 1
    light, hue = rng.uniform(.62, 1.35, count)[name], rng.uniform(-1, 1, count)[name]
    light, hue = blur(light.astype('f4'), 30), blur(hue.astype('f4'), 30)[..., None]
    mid, grain = noise(rng, SHAPE, 30, 1.4), noise(rng, SHAPE, 200, .7)
    vein = 1 - smooth(0, .06, np.abs(noise(rng, SHAPE, 7, 1.8)))
    colour = (np.array([104, 96, 82], 'f4') + hue * np.array([14, 0, -14], 'f4')) * (light * (1 + .07 * mid + .06 * grain + .12 * vein))[..., None]
    write(folder, 'dr_pebble', colour, .6 + .05 * mid + .03 * grain, .52 + .08 * mid, .8, .004)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('art', type=Path, help='the original textures as PNG files')
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for index, paint in enumerate((bench, rubble, pebble)):
        paint(args.out, args.art, np.random.default_rng(1950 + index))


if __name__ == '__main__':
    main()
