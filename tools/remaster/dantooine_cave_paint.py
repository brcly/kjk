"""Paint the materials of the Crystal Cave on Dantooine (`danm14ae`).

The average colours of the original's rock and floor set the tones. The rest
is drawn from scratch.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from dantooine_paint import SIDE, blur, cells, match, noise, smooth, write
from dantooine_sky import CUBE
from dantooine_speeders_paint import mix, save

# The colours at the foot and at the tip of each kind of crystal.
CRYSTALS = dict(ca_blue=((18, 84, 150), (150, 214, 236)), ca_green=((52, 150, 22), (208, 240, 150)),
                ca_red=((190, 26, 6), (255, 150, 92)), ca_yellow=((186, 146, 8), (255, 240, 160)),
                ca_violet=((150, 24, 120), (244, 186, 232)))


def facets(rng, shape, count, warp, sides=4):
    """Broken faces that meet in ridges and valleys, without gaps. Around each
    of `count` x `count` points stands a peak with a few flat sides. Gives the
    height in units of the points' spacing, and a number from -1 to 1 for
    each peak's side."""
    jitter = rng.uniform(.05, .95, (count, count, 2)).astype('f4')
    turn = np.sort(rng.uniform(0, 2 * np.pi, (count, count, sides)), -1) * .5 + np.arange(sides) * np.pi / sides
    steep, lift = rng.uniform(.45, 1.25, (count, count, sides)), rng.uniform(-.30, .30, (count, count))
    shade = rng.uniform(-1, 1, (count, count, sides))
    y, x = np.indices(shape, dtype='f4')
    y, x = (y + .5) / shape[0] * count + warp[0], (x + .5) / shape[1] * count + warp[1]
    cy, cx = np.floor(y).astype('i4'), np.floor(x).astype('i4')
    low, tone = np.full(shape, 9., 'f4'), np.zeros(shape, 'f4')
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            j, i = (cy + dy) % count, (cx + dx) % count
            ty, tx = cy + dy + jitter[j, i, 0] - y, cx + dx + jitter[j, i, 1] - x
            far, side = np.full(shape, -9., 'f4'), np.zeros(shape, 'i4')
            for k in range(sides):
                angle = turn[j, i, k] * 2
                reach = (ty * np.sin(angle) + tx * np.cos(angle)) * steep[j, i, k]
                side = np.where(reach > far, k, side)
                far = np.maximum(far, reach).astype('f4')
            far = far + lift[j, i]
            near = far < low
            tone = np.where(near, shade[j, i, side], tone).astype('f4')
            low = np.where(near, far, low).astype('f4')
    return -low, tone


def rock(folder, rng):
    """Broken cave rock: large faces, smaller chips on them and damp streaks."""
    shape, metres = (SIDE, SIDE), 3.4
    broad, crumbs, grain = noise(rng, shape, 4, 1.9), noise(rng, shape, 18, 1.8), noise(rng, shape, 120, 1.3)
    bend = [noise(rng, shape, 5, 2.4) for _ in range(2)]
    height, tones = .05 * blur(broad, 14) + .004 * blur(crumbs, 3), 0
    rough = smooth(-1., 1., broad + .3 * crumbs)
    # Each size of face gives its share of the relief, in metres.
    for count, slope, share in ((4, .34, 1), (10, .34, .5 + .5 * rough), (25, .28, .25 + .75 * rough), (60, .20, rough)):
        high, tone = facets(rng, shape, count, [.10 * b for b in bend])
        height = height + high * metres / count * slope * share
        tones = tones + tone * share * {4: .05, 10: .05, 25: .04, 60: .03}[count]
    height = height + .0007 * grain
    height = blur(height.astype('f4'), 1.2)
    hollow = np.clip((height - blur(height, 30)) / .035, -1, 1)
    small = np.clip((height - blur(height, 7)) / .008, -1, 1)
    warm, cool = np.array([104, 94, 82], 'f4'), np.array([86, 86, 88], 'f4')
    colour = mix(np.broadcast_to(warm, shape + (3,)), cool, smooth(-.6, 1.3, broad + .4 * crumbs))
    colour = colour * (.92 + tones + .03 * crumbs + .02 * grain + .20 * hollow + .10 * small)[..., None]
    wet = smooth(.1, 1.3, noise(rng, shape, 6, 1.9, (.4, 1.3)) + .3 * broad - .3 * hollow)
    colour = colour * (1 - .30 * wet)[..., None]
    write(folder, 'ca_rock', match(colour, (92, 84, 75)), height, np.clip(.78 - .50 * wet + .05 * crumbs, .2, 1), metres, 1.,
          np.clip(.86 + .24 * hollow + .14 * small, .35, 1))


def floor(folder, rng):
    """Packed silt with loose stones and damp hollows."""
    shape = (SIDE, SIDE)
    broad, crumbs, grain = noise(rng, shape, 4, 1.9), noise(rng, shape, 22, 1.5), noise(rng, shape, 120, .9)
    height = .35 + .10 * broad + .04 * crumbs + .02 * grain
    a, b, _ = cells(rng, shape, 13, (.8 * blur(crumbs, 3), .8 * blur(broad, 3)))
    dry = (1 - smooth(0, .05, b - a)) * smooth(-.2, 1, broad)
    height = height - .12 * dry
    colour = np.array([74, 64, 53], 'f4') * (1 + .10 * crumbs + .09 * grain + .10 * broad - .45 * dry)[..., None]
    for count, share, size in ((60, .34, .95), (28, .22, .85)):
        a, b, name = cells(rng, shape, count, (.35 * crumbs, .35 * broad))
        shown = rng.uniform(0, 1, name.max() + 1)[name] < share
        dome = np.clip(1 - a / size * 1.6, 0, 1) ** .55 * smooth(0, .10, b - a) * shown
        tone = rng.uniform(.75, 1.45, name.max() + 1)[name]
        on = smooth(.0, .22, dome)
        colour = mix(colour * (1 - .35 * shown * smooth(.9, .4, a) * (1 - on))[..., None],
                     np.array([92, 82, 72], 'f4') * (tone * (.55 + .5 * dome) * (1 + .08 * grain))[..., None], on)
        height = np.maximum(height, on * (.40 + .42 * dome * 40 / count))
    wet = smooth(.3, 1.4, -broad + .3 * crumbs)
    colour = colour * (1 - .34 * wet)[..., None]
    write(folder, 'ca_floor', match(colour, (64, 55, 46)), height, .90 - .55 * wet, 3.0, .055)


def crystal(folder, rng, name, foot, tip):
    """A crystal's faces. The rows run from the tip to the foot. Cloudy veils
    and cracks lie inside it."""
    side = 1024
    shape = (side, side)
    up = 1 - ((np.arange(side) + .5) / side)[:, None] * np.ones((1, side), 'f4')
    foot, tip = np.array(foot, 'f4'), np.array(tip, 'f4')
    veil, wisp = noise(rng, shape, 4, 2.7, (.6, 1.6)), noise(rng, shape, 22, 1.7, (.5, 1.6))
    colour = mix(np.broadcast_to(foot, shape + (3,)), tip, np.clip(smooth(.0, .95, up + .07 * veil), 0, 1))
    a, b, plane = cells(rng, shape, 5, (.05 * blur(veil, 30), .05 * blur(wisp, 30)))
    shard = rng.uniform(-1, 1, plane.max() + 1)[plane]
    line = (1 - smooth(0, .018, b - a)) * smooth(-.6, .8, veil)
    colour = colour * (.86 + .20 * shard + .07 * veil + .03 * wisp)[..., None]
    colour = mix(colour, np.minimum(tip * 1.12, 255), np.clip(line * .45, 0, 1))
    deep = smooth(.4, 1.8, noise(rng, shape, 3, 2.6)) * smooth(.9, .2, up)
    colour = mix(colour, foot * .35, deep * .6)
    # Each face shows another part of the picture. Dark and bright columns
    # therefore make some faces dark and others bright, as in cut glass.
    column = np.arange(side)[None] / side * 2 * np.pi
    colour = colour * (.80 + .16 * np.sin(column) + .09 * np.sin(3 * column + 2 * veil))[..., None]
    # Growth lines run across the faces.
    bands = noise(rng, shape, 50, 1.2, (2.4, .05))
    grime = smooth(.16, .0, up + .03 * wisp)
    colour = mix(colour, np.array([46, 38, 32], 'f4'), grime * .75)
    save(folder, name, np.clip(colour, 0, 255), .25 * bands + .12 * wisp, np.clip(.10 + .05 * smooth(.5, 2, wisp) + .6 * grime, 0, 1),
         0, .0006, metres=1.)


def moss(folder, rng):
    """Crusts of cave lichen on a clear ground."""
    side = 1024
    shape = (side, side)
    crumbs, fine, broad = noise(rng, shape, 18, 1.5), noise(rng, shape, 130, .9), noise(rng, shape, 5, 1.8)
    row, column = np.mgrid[0:side, 0:side] / side - .5
    edge = smooth(.50, .34, np.hypot(row, column) + .05 * broad)
    cover, colour = np.zeros(shape, 'f4'), np.broadcast_to(np.array([96, 98, 62], 'f4'), shape + (3,))
    for count, share, tone in ((5, .55, (112, 114, 66)), (11, .45, (136, 134, 88)), (24, .35, (92, 102, 58))):
        a, _, name = cells(rng, shape, count, (.18 * broad, .18 * crumbs))
        inside = smooth(0, .05, (rng.uniform(0, 1, name.max() + 1) < share)[name] * .66 - a + .06 * crumbs + .03 * fine)
        colour = mix(colour, np.array(tone, 'f4') * (.86 + .16 * fine + .10 * crumbs)[..., None], inside)
        cover = np.maximum(cover, inside)
    save(folder, 'ca_moss', np.clip(colour, 0, 255), 1.5 * cover * (1 + .4 * fine), np.full(shape, .92, 'f4'), 0, .002, alpha=255 * cover * edge)


def pool(folder):
    """The pool's settings, and the dark cave with its crystals that the pool
    mirrors."""
    side = 128
    at = (np.arange(side) + .5) / side * 2 - 1
    x, y = np.meshgrid(at, at)
    faces = []
    for ahead, right, down in np.array(CUBE, 'f4'):
        way = ahead + x[..., None] * right + y[..., None] * down
        way = way / np.linalg.norm(way, axis=-1, keepdims=True)
        colour = np.array([9, 11, 13], 'f4') * (1 + .5 * way[..., 2:])
        # The yaw in degrees, the height and the colour of each glow, as seen
        # from the middle of the pool.
        for yaw, high, tone in ((100, .10, (46, 120, 20)), (55, .14, (150, 34, 8)), (70, .10, (110, 22, 92)),
                                (125, .12, (24, 84, 140)), (200, .08, (18, 60, 100)), (300, .10, (14, 44, 70))):
            to = np.array([np.cos(np.radians(yaw)), np.sin(np.radians(yaw)), high], 'f4')
            near = way @ (to / np.linalg.norm(to))
            colour = colour + np.array(tone, 'f4') * (.8 * np.exp((near - 1) / .012) + .22 * np.exp((near - 1) / .10))[..., None]
        faces.append(np.dstack([colour, np.full(colour.shape[:2], 150)]))
    Image.fromarray(np.rint(np.clip(np.concatenate(faces), 0, 255)).astype('u1')).save(folder / 'ca_dark.tga')
    (folder / 'ca_dark.txi').write_text('cube 1\n')
    Image.fromarray(np.full((8, 8, 4), (22, 44, 48, 190), 'u1')).save(folder / 'ca_pool.tga')
    (folder / 'ca_pool.txi').write_text('wateralpha 0.75\nbumpyshinytexture ca_dark\nbumpmaptexture lda_water03b\nriverflow 0.05\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--only', choices=('rock', 'floor', 'crystal', 'moss', 'pool'))
    args = parser.parse_args()
    todo = lambda name: args.only in (None, name)
    if todo('rock'):
        rock(args.out, np.random.default_rng(1510))
    if todo('floor'):
        floor(args.out, np.random.default_rng(1511))
    if todo('crystal'):
        for index, (name, (foot, tip)) in enumerate(CRYSTALS.items()):
            crystal(args.out, np.random.default_rng(1520 + index), name, foot, tip)
    if todo('moss'):
        moss(args.out, np.random.default_rng(1530))
    if todo('pool'):
        pool(args.out)
    print('painted the cave')


if __name__ == '__main__':
    main()
