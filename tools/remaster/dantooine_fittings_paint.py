"""Paint the materials of the Enclave's doors and lamps, and the marks of
blasts on its floors. The colours and the outlines of the marks come from the
original textures. Everything else is drawn from scratch.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from dantooine_paint import blur, noise, smooth
from dantooine_speeders_paint import metalwork, mix, painted, save


def lamps(folder):
    """The tube is white in the middle and turns teal towards its rim."""
    side = 128
    around = (np.arange(side) + .5) / side
    # The side that faces the room lies at a quarter of the way round.
    facing = np.clip(np.cos((around - .25) * 2 * np.pi), 0, 1)
    along = (np.arange(side) + .5) / side
    ends = smooth(0, .10, np.minimum(along, 1 - along))
    white = (facing[:, None] ** .7) * (.55 + .45 * ends[None])
    teal, bright = np.array([40, 132, 132], 'f4'), np.array([242, 255, 250], 'f4')
    # A picture is stored from the top, and v counts from the foot.
    colour = (teal * (1 - white[..., None]) + bright * white[..., None])[::-1]
    Image.fromarray(np.rint(colour).astype('u1')).save(folder / 'dr_lamp.tga')
    edge = np.minimum(np.minimum(along, 1 - along)[:, None], .5)
    back = np.array([96, 170, 162], 'f4') * (.35 + .65 * smooth(0, .4, edge) * np.ones((1, side)))[..., None]
    Image.fromarray(np.rint(back).astype('u1')).save(folder / 'dr_lampback.tga')
    Image.fromarray(np.full((64, 64, 3), (120, 205, 255), 'u1')).save(folder / 'dr_spot.tga')


def blast(folder, art, rng):
    """Broken, burnt paving. The original's picture gives the outline."""
    side = 1024
    old = Image.open(art / 'lda_blast2.png').convert('RGBA').resize((side, side), Image.Resampling.BICUBIC)
    old = np.asarray(old, 'f4')
    shape = (side, side)
    broad, mid, grit = noise(rng, shape, 6, 1.6), noise(rng, shape, 34, 1.2), noise(rng, shape, 150, .6)
    cover = blur(old[..., 3] / 255, 2.5)
    inside = smooth(.34, .62, cover + .10 * mid + .05 * grit)
    light = blur(old[..., :3].mean(-1), 1.5)
    strokes = (light - blur(light, 18)) / 40
    stone = np.array([124, 104, 88], 'f4') * (1 + .16 * mid + .10 * grit + .35 * np.clip(strokes, -1, 1))[..., None]
    burnt = mix(stone, np.array([46, 38, 33], 'f4'), smooth(-.6, 1.4, broad + .6 * mid) * .6)
    colour = mix(np.broadcast_to(np.array([20, 17, 15], 'f4'), shape + (3,)), burnt, inside)
    height = 1 - inside * (.5 + .16 * mid + .08 * grit - .25 * np.clip(strokes, -1, 1))
    alpha = inside * .92
    save(folder, 'dr_blast', colour, height, .88 + .04 * mid, 0, .030, metres=4., alpha=alpha * 255)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('art', type=Path, help='the original textures as PNG files')
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1800)
    painted(args.out, rng, 'dr_door', (170, 100, 60), chips=2.5, rust=3.2, fade=.10, bleach=(146, 88, 58))
    metalwork(args.out, rng, 'dr_doorbase', (112, 106, 92), .62, .25, .45, .1)
    lamps(args.out)
    blast(args.out, args.art, rng)


if __name__ == '__main__':
    main()
