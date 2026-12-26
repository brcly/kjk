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


def beam(folder, art, rng):
    """The red stained timber of the beams, panels and the skylight's ring."""
    fibre, long = noise(rng, SHAPE, 110, 1.1, (.05, 1.8)), noise(rng, SHAPE, 14, 1.5, (.15, 1.8))
    broad = noise(rng, SHAPE, 6, 1.7)
    colour = tone(art, 'lda_wall04') * np.array([1.14, 1.0, .92], 'f4') * (1 + .030 * fibre + .035 * long + .03 * broad)[..., None]
    worn = smooth(1.7, 2.5, noise(rng, SHAPE, 40, 1.5, (.3, 1.4)) + .4 * broad)
    colour = dirt(colour, .30 * worn + .12 * runs(rng))
    write(folder, 'dr_beam', colour, .6 + .08 * fibre - .12 * worn, .50 + .05 * long + .16 * worn, 2.4, .003)


def mat(folder, art, rng):
    """The woven red cloth of the training mat, scuffed by feet."""
    u, v = grid()
    count, turn = 128, 2 * np.pi
    warp, weft = np.cos(turn * u * count), np.cos(turn * v * count)
    over = (np.floor(u * count + .5) + np.floor(v * count + .5)) % 2 > .5
    weave = np.where(over, .5 + .5 * warp, .5 + .5 * weft)
    broad, slub = noise(rng, SHAPE, 6, 1.7), noise(rng, SHAPE, 60, 1.2, (.2, 1.6))
    scuff = smooth(.9, 2.3, noise(rng, SHAPE, 16, 1.5, (.6, 1.6)) + .5 * broad)
    colour = tone(art, 'lda_wall04') * np.array([1.20, .94, .82], 'f4') * (.80 + .24 * weave + .030 * slub + .015 * broad)[..., None]
    colour = colour * (1 - .05 * scuff[..., None]) + np.array([150, 112, 92], 'f4') * .05 * scuff[..., None]
    write(folder, 'dr_mat', colour, .35 + .5 * weave + .06 * slub, .86 - .10 * scuff, 1.6, .0022)


def seat(folder, art, rng):
    """The blue-grey shell of the Council's seats: satin metal, a little worn."""
    brushed, broad = noise(rng, SHAPE, 150, .8, (.08, 1.6)), noise(rng, SHAPE, 5, 1.7)
    base = tone(art, 'lda_trim03') * np.array([1.06, 1.02, .98], 'f4')
    marks = smooth(1.8, 2.4, noise(rng, SHAPE, 34, 1.3) + .3 * broad)
    colour = dirt(base * (1 + .022 * brushed + .05 * broad)[..., None], .22 * marks + .10 * smooth(.3, 1.8, broad))
    rim = dirt(base * np.array([1.42, 1.50, 1.56], 'f4') * (1 + .03 * brushed + .04 * broad)[..., None], .30 * marks)
    write(folder, 'dr_seatrim', rim, .6 + .03 * brushed - .10 * marks, .28 + .04 * brushed + .22 * marks, 1.0, .0012)
    write(folder, 'dr_seat', colour, .6 + .03 * brushed - .10 * marks, .34 + .04 * brushed + .06 * broad + .20 * marks, 1.0, .0012)


def shutter(folder, art, rng):
    """Concrete cast in wooden forms: a panel of 3.4 metres with a joint
    around it, the faint lines of its boards, bolt holes and their stains."""
    u, v = grid()
    base = tone(art, 'lda_unwal07') * np.array([1.05, 1.01, .97], 'f4')
    colour, height, rough = weathered(rng, base, .05, 2.0)
    board = np.floor(v * 12).astype(int) % 12
    tones = rng.uniform(-1, 1, 12).astype('f4')[board]
    grain = noise(rng, SHAPE, 90, 1.1, (1.8, .06))
    seam = line(v * 12, (0,), .035)
    joint = np.maximum(line(u, (0,), .0040), line(v, (0,), .0040))
    near = np.maximum(line(u, (0,), .030), line(v, (0,), .030))
    hole, ring, stain = (np.zeros(SHAPE, 'f4') for _ in range(3))
    streak = noise(rng, SHAPE, 60, 1.2, (.05, 1.5))
    for x in (.22, .78):
        for y in (.25, .75):
            away = np.hypot(u - x, v - y)
            hole = np.maximum(hole, 1 - smooth(.0065, .0085, away))
            ring = np.maximum(ring, smooth(.0085, .0105, away) * (1 - smooth(.013, .018, away)))
            fall = np.clip((y - v) / .22, 0, 1)
            stain = np.maximum(stain, (v < y) * (1 - fall) ** 1.5 * np.exp(-((u - x) / (.006 + .012 * fall)) ** 2) * (.7 + .3 * streak))
    colour = colour * (1 + .030 * tones + .018 * grain + .05 * ring)[..., None]
    colour = dirt(colour, .85 * joint + .13 * near + .12 * seam + .90 * hole + .34 * np.clip(stain, 0, 1) + .12 * runs(rng))
    height = height + .03 * tones + .018 * grain - .10 * seam - .55 * joint - .6 * hole
    write(folder, 'dr_shutter', colour, height, rough, 3.4, .012)


def shaft(folder, art, rng):
    """One sheet of the daylight shaft: soft at its sides and its foot."""
    at = (np.arange(256, dtype='f4') + .5) / 256
    across, up = np.broadcast_to(at[None], (256, 256)), np.broadcast_to(1 - at[:, None], (256, 256))
    side = np.clip(1 - np.abs(across * 2 - 1), 0, 1)
    light = smooth(0, .75, side) * (1 - smooth(.80, 1, up)) * smooth(0, .75, up)
    streaks = 1 + .12 * noise(rng, (256, 256), 10, 1.4, (.05, 1.6))
    colour = np.array([255, 238, 208], 'f4') * (light * streaks * .062)[..., None]
    Image.fromarray(np.rint(np.clip(colour, 0, 255)).astype('u1')).save(folder / 'dr_shaft.tga')
    (folder / 'dr_shaft.txi').write_text('blending additive\n')


def glass(folder, art, rng):
    """Ribbed glass: bright daylight for the skylights, and the dim green
    windows beside the doorways."""
    at = (np.arange(512, dtype='f4') + .5) / 512
    across, up = np.broadcast_to(at[None], (512, 512)), np.broadcast_to(1 - at[:, None], (512, 512))
    ribs = .5 + .5 * np.cos(across * 2 * np.pi * 40)
    edge = np.minimum(np.minimum(across, 1 - across), np.minimum(up, 1 - up))
    cloud = noise(rng, (512, 512), 5, 1.6)
    light = (.84 + .10 * ribs + .012 * cloud) * (.62 + .38 * smooth(0, .22, edge))
    for name, colour in (('dr_daylight', (246, 244, 226)), ('dr_haze', (150, 196, 184))):
        picture = np.array(colour, 'f4') * light[..., None]
        Image.fromarray(np.rint(np.clip(picture, 0, 255)).astype('u1')).save(folder / f'{name}.tga')


def rail(folder, art, rng):
    """The same metal in the corridors: smooth, darker and barely worn, for
    the large frames that the player walks past."""
    u, v = grid()
    brushed, broad = noise(rng, SHAPE, 150, .8, (1.6, .06)), noise(rng, SHAPE, 4, 1.8)
    base = tone(art, 'lda_trim03') * np.array([.90, .92, .94], 'f4')
    marks = smooth(2.5, 3.0, noise(rng, SHAPE, 40, 1.3) + .3 * broad)
    colour = dirt(base * (1 + .018 * brushed + .035 * broad)[..., None], .55 * under(walls.FRAME, v) + .10 * runs(rng) + .25 * marks)
    write(folder, 'dr_rail', colour, .6 + .012 * brushed - .05 * marks, .40 + .03 * brushed + .05 * broad + .15 * marks, 2.6, .004)


def linen(folder, art, rng):
    """Woven cloth for the beds: a pale sheet and a grey-brown blanket."""
    u, v = grid()
    for name, base, threads, strong in (('dr_sheet', (188, 183, 172), 150, .35), ('dr_blanket', (92, 87, 80), 70, 1.)):
        weave = np.sin(2 * np.pi * threads * u) * np.sin(2 * np.pi * threads * v)
        slub, broad = noise(rng, SHAPE, 90, 1., (.1, 1.8)), noise(rng, SHAPE, 6, 1.7)
        colour = np.array(base, 'f4') * (1 + strong * .07 * weave + .025 * slub + .04 * broad)[..., None]
        write(folder, name, np.clip(colour, 0, 255), .5 + strong * .10 * weave + .03 * slub, .88 + .02 * broad, 1.0, .003)


PAINTS = (cast, frieze, frame, rib, board, pebbles, flags, beam, mat, seat, shutter, shaft, glass, linen, rail)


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
