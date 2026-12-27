"""Paint the materials of Dantooine's two landspeeders.

Every map is drawn from scratch and tiles in both directions. The colours are
those of the original textures. Paint is chipped down to grey primer and
metal, and rust grows from the chips. Seams, louvres and pipes are real shapes
(`dantooine_speeders.py`).
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from dantooine_paint import blur, cells, noise, smooth
from hardware import TILE

SIDE = 1024


def save(folder, name, colour, height, rough, metal=0., depth=.002, cavity=None, metres=TILE, alpha=None):
    texel = metres / height.shape[1]
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * depth / (2 * texel)
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * depth / (2 * texel)
    normal = np.stack([-dx, -dy, np.ones_like(dx)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    if cavity is None:
        cavity = np.clip(1 + (height - blur(height, 8)) * .5, .4, 1)
    maps = {'': colour if alpha is None else np.dstack([colour, alpha]), '_n': normal * 127.5 + 127.5,
            '_rm': np.stack([np.clip(rough, .04, 1) * 255, np.broadcast_to(np.asarray(metal, 'f4'), height.shape) * 255,
                             cavity * 255], -1)}
    for suffix, pixels in maps.items():
        Image.fromarray(np.rint(np.clip(pixels, 0, 255)).astype('u1')).save(folder / f'{name}{suffix}.tga')


def mix(a, b, share):
    """`b` over `a`, for a map with or without colour channels."""
    share = share[..., None] if np.ndim(a) == 3 else share
    return a * (1 - share) + np.asarray(b, 'f4') * share


def painted(folder, rng, name, base, chips=1.75, rust=1.5, fade=.06, patch=None, bleach=None):
    """Old paint on metal: fading, scratches, chips, rust and dust."""
    shape = (SIDE, SIDE)
    broad, mid, fine = noise(rng, shape, 3, 1.8), noise(rng, shape, 16, 1.5), noise(rng, shape, 260, .5)
    grit = noise(rng, shape, 60, 1.0)
    brush = noise(rng, shape, 40, 1.2, (.10, 2.5))
    colour = np.asarray(base, 'f4') * (1 + fade * broad + .035 * mid + .02 * fine + .035 * brush)[..., None]
    height = 1 + .02 * fine + .03 * mid
    rough = .50 + .05 * mid + .03 * fine + .05 * broad
    if bleach is not None:
        # Whole areas have lost their colour.
        colour = mix(colour, np.asarray(bleach, 'f4') * (1 + .06 * mid + .03 * brush)[..., None], smooth(.1, 1.3, broad + .5 * mid) * .7)
    if patch is not None:
        # Older plates carry another colour, with hard edges like a stencil.
        grid = noise(rng, (8, 8), 2, .8)
        block = np.kron(grid > 1.15, np.ones((SIDE // 8, SIDE // 8)))
        worn = smooth(-.6, .1, grit + .8 * mid + 1.0) * block
        colour = mix(colour, np.asarray(patch, 'f4') * (1 + .08 * mid + .05 * grit)[..., None], worn * .85)
    # Chips cluster: large areas stay whole.
    where = mid * .75 + grit * .75 + .45 * broad
    primer = smooth(chips - .12, chips - .02, where)
    bare = smooth(chips + .28, chips + .38, where)
    colour = mix(colour, np.array([128, 122, 114], 'f4') * (1 + .06 * fine)[..., None], primer * .8)
    colour = mix(colour, np.array([92, 86, 80], 'f4') * (1 + .10 * fine)[..., None], bare)
    height -= .35 * primer + .35 * bare
    metal = bare * .75
    rough = mix(rough, .42, bare)
    stain = noise(rng, shape, 9, 1.6)
    halo = np.clip(blur(primer, 9) * 1.6 + blur(bare, 4), 0, 1) * smooth(-.4, .9, stain)
    deep = smooth(rust, rust + .7, stain + .55 * grit)
    orange = np.array([128, 82, 48], 'f4') * (1 + .22 * grit + .12 * fine)[..., None]
    colour = mix(colour, orange, np.clip(.45 * halo + .85 * deep, 0, 1))
    rough = mix(rough, .86, np.clip(.4 * halo + deep, 0, 1))
    metal *= 1 - np.clip(halo + deep, 0, 1)
    height += .15 * deep * grit
    scratches = Image.new('L', shape[::-1])
    pen = ImageDraw.Draw(scratches)
    for _ in range(170):
        x, y, turn, size = *rng.uniform(0, SIDE, 2), rng.normal(0, .5), rng.gamma(2, 16)
        end = (x + size * np.cos(turn), y + size * np.sin(turn))
        for dx in (-SIDE, 0, SIDE):
            for dy in (-SIDE, 0, SIDE):
                pen.line([(x + dx, y + dy), (end[0] + dx, end[1] + dy)], fill=int(rng.uniform(60, 190)), width=1)
    scratch = np.asarray(scratches, 'f4') / 255
    colour = mix(colour, np.array([165, 155, 142], 'f4'), scratch * .55)
    height -= .2 * scratch
    dust = smooth(-.3, 2.0, noise(rng, shape, 5, 1.7) + .3 * grit)
    colour = mix(colour, np.array([134, 110, 78], 'f4'), dust * .20)
    rough = np.clip(rough + .18 * dust, 0, 1)
    save(folder, name, colour, height, rough, metal)
    edge(folder, rng, name + '_edge', base)


def edge(folder, rng, name, base):
    """The chamfers of a painted plate, rubbed bare in many places."""
    shape = (256, 256)
    worn, fine = noise(rng, shape, 12, 1.2), noise(rng, shape, 70, .6)
    bare = smooth(.15, .8, worn + .5 * fine)
    colour = mix(np.asarray(base, 'f4') * (1.10 + .05 * fine)[..., None], np.array([140, 132, 122], 'f4'), bare * .85)
    save(folder, name, colour, 1 - .3 * bare, .5 - .10 * bare, bare * .7)


def metalwork(folder, rng, name, base, rough, metal, grime=.5, rust=0., brushed=0.):
    shape = (512, 512)
    broad, mid, fine = noise(rng, shape, 4, 1.7), noise(rng, shape, 22, 1.3), noise(rng, shape, 130, .5)
    lines = noise(rng, shape, 90, .8, (.05, 1.5)) * brushed
    colour = np.asarray(base, 'f4') * (1 + .06 * broad + .06 * mid + .04 * fine + .05 * lines)[..., None]
    dirty = smooth(-.2, 1.8, mid + broad) * grime
    colour = mix(colour, np.array([34, 28, 22], 'f4'), dirty * .7)
    red = smooth(1.3 - rust, 2.4 - rust, noise(rng, shape, 12, 1.4) + .4 * fine) * min(rust * 1.4, 1)
    colour = mix(colour, np.array([118, 64, 32], 'f4') * (1 + .15 * mid)[..., None], red)
    save(folder, name, colour, .8 + .06 * mid + .05 * fine + .05 * lines, rough + .05 * mid + .22 * dirty + .3 * red,
         np.clip(metal * (1 - .5 * dirty) * (1 - red), 0, 1), .0015)


def hide(folder, rng):
    """Cracked olive leather, like the original's seats."""
    shape = (512, 512)
    first, second, name = cells(rng, shape, 64, (noise(rng, shape, 30, 1.2) * .25, noise(rng, shape, 30, 1.2) * .25))
    grain = smooth(0, .22, second - first)
    broad, mid = noise(rng, shape, 4, 1.8), noise(rng, shape, 18, 1.4)
    creases = 1 - smooth(0, .09, np.abs(noise(rng, shape, 8, 1.6)))
    worn = smooth(.2, 1.7, broad + .5 * mid)
    colour = np.array([78, 68, 46], 'f4') * (.80 + .20 * grain + .08 * mid - .22 * creases)[..., None]
    colour = mix(colour, np.array([100, 86, 60], 'f4'), worn * .35)
    save(folder, 'ds_hide', colour, .6 + .3 * grain - .4 * creases, .58 - .12 * worn + .06 * mid, 0, .0012)


def heat(folder, rng):
    """Burnt metal, blue and straw where it was hottest."""
    shape = (512, 512)
    broad, mid, fine = noise(rng, shape, 4, 1.6), noise(rng, shape, 20, 1.3), noise(rng, shape, 120, .5)
    colour = np.array([84, 62, 50], 'f4') * (1 + .12 * mid + .06 * fine)[..., None]
    colour = mix(colour, np.array([70, 74, 96], 'f4'), smooth(.4, 1.5, broad) * .5)
    colour = mix(colour, np.array([26, 22, 20], 'f4'), smooth(-.4, 1.6, mid - broad) * .65)
    save(folder, 'ds_heat', colour, .7 + .08 * mid + .06 * fine, .52 + .10 * mid, .75, .0015)


def screen(folder, rng):
    """A display with readings, drawn from scratch. It wraps every 1.6 m, so
    small marks fill the whole tile."""
    side = 512
    picture = Image.new('RGB', (side, side), (4, 20, 18))
    pen = ImageDraw.Draw(picture)
    for top in range(0, side, 16):
        x = 2
        while x < side - 12:
            size = int(rng.integers(2, 12))
            shade = [(60, 190, 150), (40, 120, 110), (220, 150, 50), (90, 210, 200)][rng.choice(4, p=[.45, .35, .08, .12])]
            pen.rectangle([x, top + 3, x + size, top + 3 + int(rng.integers(1, 8))], fill=shade)
            x += size + int(rng.integers(3, 7))
    save(folder, 'ds_screen', np.asarray(picture, 'f4'), np.ones((side, side), 'f4'), np.full((side, side), .2, 'f4'), 0, .0001)


def glass(folder, rng):
    """Scratched, dusty glass with a grey-blue tint."""
    shape = (512, 512)
    broad, mid = noise(rng, shape, 3, 1.8), noise(rng, shape, 14, 1.4)
    wipes = smooth(.5, 2.4, noise(rng, shape, 26, 1.2, (.12, 1.8)))
    dust = np.clip(.12 * smooth(-.5, 2, broad + .4 * mid) + .16 * wipes, 0, 1)
    colour = mix(np.broadcast_to(np.array([30, 40, 46], 'f4'), shape + (3,)), np.array([150, 146, 132], 'f4'), np.clip(dust * 3, 0, 1))
    save(folder, 'ds_glass', colour, np.ones(shape, 'f4'), .06 + .7 * dust, 0, .0001, alpha=(.26 + dust) * 255)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1700)
    painted(out, rng, 'ds_red', (156, 66, 42), chips=2.0, rust=2.3)
    painted(out, rng, 'ds_tan', (164, 112, 68), chips=1.85, rust=2.0, fade=.09, bleach=(140, 116, 104))
    painted(out, rng, 'ds_blue', (122, 147, 172), chips=1.8, rust=1.75, patch=(158, 92, 52))
    painted(out, rng, 'ds_navy', (72, 92, 122), chips=1.75, rust=1.9)
    metalwork(out, rng, 'ds_dark', (74, 71, 70), .5, .35, .5, .25)
    metalwork(out, rng, 'ds_steel', (168, 163, 157), .36, .9, .55, .15, 1)
    metalwork(out, rng, 'ds_teal', (50, 70, 73), .5, .1, .5, .3)
    metalwork(out, rng, 'ds_black', (14, 14, 15), .75, .0, .3)
    metalwork(out, rng, 'ds_rust', (118, 82, 54), .75, .15, .5, .9)
    edge(out, rng, 'ds_rust_edge', (120, 74, 42))
    edge(out, rng, 'ds_teal_edge', (44, 80, 84))
    edge(out, rng, 'ds_steel_edge', (150, 146, 142))
    painted(out, np.random.default_rng(1750), 'ds_aqua', (92, 132, 140), chips=2.0, rust=2.1)
    hide(out, rng)
    heat(out, rng)
    screen(out, rng)
    glass(out, rng)


if __name__ == '__main__':
    main()
