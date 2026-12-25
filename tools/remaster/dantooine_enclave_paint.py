"""Paint the materials that only the inside of the Dantooine Enclave has.

As in `dantooine_walls_paint.py`, the original's average colours set the
tones, the steps and gaps are real shapes, and the maps hold only their dirt.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

import dantooine_walls as walls
from dantooine_paint import noise, smooth, write
from dantooine_walls_paint import SHAPE, dirt, grid, line, pave, runs, tile, tone, weathered


def under(profile, v):
    """How dirty a step is: most in its grooves, some just below its edges."""
    stops, deep = zip(*profile)
    return np.clip(np.interp(1 - v, stops, deep) / max(deep), 0, 1)


def warmed(path, tint):
    colour = np.asarray(Image.open(path), 'f4') * np.array(tint, 'f4')
    Image.fromarray(np.rint(np.clip(colour, 0, 255)).astype('u1')).save(path)


def pebbles(folder, art, rng):
    """The paving of the grassland, with stones that differ less."""
    pave(folder, art, rng, 'dr_pebbles', .5)
    warmed(folder / 'dr_pebbles.tga', (1.06, 1.0, .90))


def flags(folder, art, rng):
    """The square paving of the grassland in the courtyard's honey colour."""
    tile(folder, art, rng, 'dr_flags')
    warmed(folder / 'dr_flags.tga', (1.16, 1.03, .80))


def cast(folder, art, rng):
    """Plain cast concrete with air holes and rain marks."""
    base = tone(art, 'lda_unwal07') * np.array([1.05, 1.01, .97], 'f4')
    colour, height, rough = weathered(rng, base, .07, 1.9)
    cloud = noise(rng, SHAPE, 4, 1.7)
    damp = smooth(.5, 2., noise(rng, SHAPE, 6, 1.6, (.7, 1.3)))
    colour = colour * (1 + .035 * cloud)[..., None]
    write(folder, 'dr_cast', dirt(colour, .11 * runs(rng) + .13 * damp), height, rough, 3.4, .013)


def frieze(folder, art, rng):
    """The concrete seat along the walls, with slots and raised blocks."""
    u, v = grid()
    base = tone(art, 'lda_trim02') * np.array([1.05, 1.01, .97], 'f4')
    colour, height, rough = weathered(rng, base, .07, 1.9)
    slot = np.zeros(SHAPE, 'f4')
    for low in (.667, .543):
        slot = np.maximum(slot, smooth(low, low + .01, v) * (1 - smooth(low + .035, low + .045, v)))
    slot *= np.maximum(*(smooth(a, a + .01, u) * (1 - smooth(a + .46, a + .47, u)) for a in (.015, .515)))
    facts = walls.BLOCKS
    half = facts['half'] - facts['lean'] * (v - facts['low'])
    side = np.max([half - np.abs(u - middle) for middle in facts['middles']], 0)
    inside = np.min([side, v - facts['low'], facts['high'] - v], 0)
    rim = 1 - smooth(.002, .018, np.abs(inside + .004))
    worn = smooth(.0, .012, inside) * (1 - smooth(.012, .05, inside))
    broad = noise(rng, SHAPE, 20, 1.5)
    colour = colour * (1 + .07 * worn * (1 + .5 * broad))[..., None]
    colour = dirt(colour, .45 * under(walls.MOULDING, v) + .24 * slot + .16 * rim * (1 + .4 * broad) + .22 * runs(rng)
                  + .16 * (1 - smooth(.02, .28, v)))
    write(folder, 'dr_frieze', colour, height, rough, 3.2, .012)


def frame(folder, art, rng):
    """The blue-grey painted metal of the eaves and door frames."""
    u, v = grid()
    grain, broad = noise(rng, SHAPE, 120, .9, (1.6, .25)), noise(rng, SHAPE, 7, 1.7)
    base = tone(art, 'lda_trim03') * 1.12
    colour = base * (1 + .030 * grain + .045 * broad)[..., None]
    chips = smooth(1.9, 2.3, noise(rng, SHAPE, 46, 1.4) + .35 * broad)
    colour = colour * (1 - chips[..., None]) + np.array([92, 84, 76], 'f4') * chips[..., None]
    colour = dirt(colour, .62 * under(walls.FRAME, v) + .30 * runs(rng) + .10 * smooth(.2, 1.6, broad))
    write(folder, 'dr_frame', colour, .6 + .02 * grain - .20 * chips, .46 + .05 * broad + .30 * chips, 2.6, .006)


def rib(folder, art, rng):
    """The rust-red stone ribs between the seats."""
    u, v = grid()
    colour, height, rough = weathered(rng, tone(art, 'lda_trim04') * np.array([1.18, 1.08, 1.02], 'f4'), .16, 1.7)
    stud = np.zeros(SHAPE, 'f4')
    for low in (.080, .825):
        inside = np.min([u - .39, .64 - u, v - low, low + .065 - v], 0)
        stud = np.maximum(stud, smooth(0, .012, inside))
    edge = stud * (1 - stud) * 4
    colour = dirt(colour, .42 * under(walls.RIB, v) + .5 * edge + .25 * runs(rng))
    write(folder, 'dr_rib', colour, height * .55 + .45 * stud, rough, 1.1, .014)


def board(folder, art, rng):
    """Upright wooden slats with an orange stain."""
    u, v = grid()
    slat = np.floor(u * 6).astype(int) % 6
    shift = rng.uniform(0, 1, 6)[slat]
    fibre, long = noise(rng, SHAPE, 90, 1.1, (.05, 1.8)), noise(rng, SHAPE, 12, 1.5, (.2, 2.))
    fibre = np.where(slat % 2, np.roll(fibre, 300, 0), fibre)
    base = tone(art, 'lda_wall03') * np.array([1.30, 1.14, 1.0], 'f4')
    colour = base * (1 + .10 * fibre + .07 * long + .12 * (shift - .5))[..., None]
    gap = line(u * 6, (0,), .15)
    knots = smooth(2.2, 2.7, noise(rng, SHAPE, 24, 1.6, (.7, 1.4)))
    colour = dirt(colour, .88 * smooth(.2, .7, gap) + .4 * knots + .18 * runs(rng))
    write(folder, 'dr_board', colour, .6 + .10 * fibre - .2 * knots, .62 + .05 * long, 1.1, .004)


PAINTS = (cast, frieze, frame, rib, board, pebbles, flags)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('art', type=Path, help='the original textures as PNG files')
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    for index, paint in enumerate(PAINTS):
        paint(args.out, args.art, np.random.default_rng(2100 + index))
        print('painted', paint.__name__, flush=True)


if __name__ == '__main__':
    main()
