"""Paint the materials that only the inside of the Sandral estate has.

The estate shares its shapes with the Jedi Enclave, but its wood is more
orange, its ribs are red and its floor has brown fields in pale frames. Run
this after the other painters, because some of these are recoloured copies.
"""
import argparse
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from dantooine_paint import noise, smooth, write
from dantooine_walls_paint import SHAPE, dirt, grid, line, weathered


def recoloured(folder, old, new, colour, contrast=1., keep=.35):
    """A copy whose average is `colour`. Its spots of other hues get weaker,
    and a `contrast` below 1 also makes its dark spots weaker."""
    picture = np.asarray(Image.open(folder / f'{old}.tga').convert('RGB'), 'f4')
    mean = picture.reshape(-1, 3).mean(0)
    grey = picture.mean(-1, keepdims=True) / mean.mean()
    made = (keep * picture / mean + (1 - keep) * grey) * np.maximum(grey, .02) ** (contrast - 1)
    made *= np.array(colour, 'f4') / made.reshape(-1, 3).mean(0)
    Image.fromarray(np.rint(np.clip(made, 0, 255)).astype('u1')).save(folder / f'{new}.tga')
    for path in folder.glob(f'{old}_*'):
        if path.stem in (f'{old}_n', f'{old}_rm'):
            shutil.copyfile(path, folder / path.name.replace(old, new, 1))


def floor(folder, rng):
    """Sixteen slabs: a polished brown field in a pale stone frame."""
    u, v = grid()
    pale, height, rough = weathered(rng, (150, 138, 117), .07, 1.9)
    slab = (np.floor(u * 4) * 4 + np.floor(v * 4)).astype(int)
    # Some fields are redder than others.
    red = rng.permutation(np.linspace(0, 1, 16)).astype('f4')[slab][..., None] ** 1.6
    field = np.array([108, 90, 68], 'f4') * (1 - red) + np.array([118, 84, 62], 'f4') * red
    cloud, vein = noise(rng, SHAPE, 9, 1.7), noise(rng, SHAPE, 40, 1.2)
    field = field * (pale / np.array([150, 138, 117], 'f4')) ** .7 * (1 + .05 * cloud + .035 * vein)[..., None]
    away = np.maximum(np.abs((u * 4) % 1 - .5), np.abs((v * 4) % 1 - .5))
    inside = 1 - smooth(.350, .358, away)
    joint = np.maximum(line(u * 4, (0,), .014), line(v * 4, (0,), .014))
    step = 1 - smooth(.006, .020, np.abs(away - .365))
    worn = smooth(.2, 1.8, noise(rng, SHAPE, 6, 1.7))
    colour = pale * (1 - inside[..., None]) + field * inside[..., None]
    colour = dirt(colour, .70 * joint + .38 * step + .10 * worn)
    write(folder, 'dr_inlay', colour, height * (1 - .6 * inside) + .36 * inside - .4 * joint,
          rough - .12 - (.30 - .12 * worn) * inside, 3.7, .007)


def shade(folder, rng):
    """Frosted glass in front of a lamp: brightest in the middle, warm at its
    edges, with two thin ribs. u runs across and v from the band to the tip."""
    size = (256, 256)
    u, v = np.meshgrid((np.arange(256) + .5) / 256, 1 - (np.arange(256) + .5) / 256)
    across = np.abs(u - .5) * 2
    core = np.exp(-(across / .62) ** 2.4) * np.exp(-(np.clip(v - .12, 0, None) / .78) ** 3)
    foot = smooth(0, .07, v)
    glow = .62 + .38 * core * (.55 + .45 * foot)
    rib = sum(np.exp(-((u - at) / .012) ** 2) for at in (.24, .76))
    glow = (glow - .10 * rib + .012 * noise(rng, size, 40, 1.1)).astype('f4')
    warm = np.clip(1 - glow, 0, 1)[..., None]
    colour = 255 * glow[..., None] * (1 - warm * np.array([.0, .16, .42], 'f4'))
    Image.fromarray(np.rint(np.clip(colour, 0, 255)).astype('u1')).save(folder / 'dr_shade.tga')


def displays(folder):
    """The original's small pictures of lights, drawn sharply. The places on
    the two pictures are the original's, because the models use them."""
    side, fine = 512, 4
    big = side * fine
    box = lambda pen, a, b, c, d, colour, soft=.008: pen.rounded_rectangle([a * big, c * big, b * big, d * big], soft * big, colour)
    keys = Image.new('RGB', (big, big), (5, 7, 10))
    pen = ImageDraw.Draw(keys)
    for x in (0, .5):
        for a, b, c, d in ((.03, .47, .015, .475), (.03, .47, .575, .965)):
            box(pen, x + a, x + b, c, d, (11, 15, 20), .012)
    blue, red = (74, 190, 255), (255, 40, 24)
    for y in (.030, .123, .216, .309):
        box(pen, .09, .41, y, y + .036, blue)
    for x in (.09, .34):
        box(pen, x, x + .07, .402, .438, blue)
    for x, wide in ((.085, .036), (.215, .066)):
        box(pen, x, x + wide, .625, .905, blue)
    for y in (.625, .815):
        box(pen, .345, .405, y, y + .09, blue)
    for x in (.615, .710, .805, .900):
        box(pen, x, x + .042, .155, .375, red)
    for x in (.615, .740, .865):
        box(pen, x, x + .075, .530, .625, red)
    box(pen, .615, .785, .745, .785, red)
    box(pen, .615, .725, .812, .852, red)
    keys.resize((side, side), Image.LANCZOS).save(folder / 'dr_keys.tga')
    ink, pale, thin = (18, 72, 122), (226, 240, 240), (128, 176, 196)
    chart = Image.new('RGB', (big, big), pale)
    pen = ImageDraw.Draw(chart)
    line = lambda points, wide, colour: pen.line([(x * big, y * big) for x, y in points], colour, int(wide * big), 'curve')
    for k in range(1, 16):
        line([(k / 16, 0), (k / 16, 1)], .0016, (200, 222, 226))
        line([(0, k / 16), (1, k / 16)], .0016, (200, 222, 226))
    pen.rounded_rectangle([.05 * big, .05 * big, .95 * big, .95 * big], .03 * big, None, thin, int(.006 * big))
    arc = np.linspace(0, np.pi / 2, 24)
    for turn in (lambda x, y: (x, y), lambda x, y: (1 - x, 1.02 - y)):
        bend = [turn(.36 - .12 * np.cos(a), .30 + .13 * np.sin(a)) for a in arc]
        line([turn(.24, .20), *bend, turn(.84, .43)], .095, ink)
        for x, y in bend:
            pen.ellipse([(x - .0475) * big, (y - .0475) * big, (x + .0475) * big, (y + .0475) * big], ink)
    for x in (.39, .61):
        pen.ellipse([(x - .062) * big, .448 * big, (x + .062) * big, .572 * big], pale, ink, int(.014 * big))
        pen.ellipse([(x - .022) * big, .488 * big, (x + .022) * big, .532 * big], ink)
    for k, wide in enumerate((.20, .13, .17)):
        line([(.62, .12 + k * .045), (.62 + wide, .12 + k * .045)], .012, thin)
        line([(.12, .80 + k * .045), (.12 + wide, .80 + k * .045)], .012, thin)
    line([(.70, .70), (.86, .70), (.86, .88)], .006, (196, 120, 48))
    chart.resize((side, side), Image.LANCZOS).save(folder / 'dr_chart.tga')
    for name, colour in (('blue', (10, 62, 228)), ('cyan', (52, 216, 255)), ('amber', (255, 178, 54))):
        Image.new('RGB', (64, 64), colour).save(folder / f'dr_sign{name}.tga')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, help='the folder with the other painted maps')
    args = parser.parse_args()
    floor(args.out, np.random.default_rng(3100))
    shade(args.out, np.random.default_rng(3101))
    displays(args.out)
    for old, new, colour in (('dr_board', 'dr_plank', (146, 86, 57)), ('dr_beam', 'dr_post', (146, 80, 52)), ('dr_slats', 'dr_blind', (134, 82, 57)),
                             ('dr_trim', 'dr_redtrim', (106, 62, 49)), ('dr_doorbase', 'dr_ovalstone', (128, 118, 104))):
        recoloured(args.out, old, new, colour)
    recoloured(args.out, 'dr_door', 'dr_oval', (166, 97, 60), .5)
    recoloured(args.out, 'dr_white', 'dr_shell', (204, 201, 188), .45, .15)
    recoloured(args.out, 'dr_white', 'dr_case', (158, 157, 172), .5, .15)
    recoloured(args.out, 'dr_white', 'dr_locker', (74, 82, 86), .6, .2)
    print('painted the estate')


if __name__ == '__main__':
    main()
