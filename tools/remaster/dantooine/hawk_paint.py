"""Paint the materials of the Ebon Hawk.

The paint is smooth and satin. Fine panel lines, rivets and slots are pressed
into it. Dirt gathers in the seams, and the edges are rubbed bare. The
colours follow the original's texture and the KOTOR Remake's ship.

Each paint has two sets of maps. The plain one covers the middle of a plate.
The one that ends in `_rim` runs along the plate's border (`hawk.py`).
Its rows from 0 to 1/4 lead away from a seam, and its rows from 1/2 back to
1/4 lead away from a rounded edge of the hull. The lower half mirrors them.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
from paint import tga, tile  # noqa: E402

HULL_TILE, RIM, RIM_TILE = 2.6, .11, 1.3
COATS = dict(eh_white=(202, 199, 184), eh_pale=(186, 181, 162), eh_slate=(158, 161, 158), eh_rust=(143, 86, 60),
             eh_brick=(124, 74, 54), eh_ochre=(160, 112, 62))
DIRT = np.array([34, 29, 26], 'f4')


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def noise(rng, shape, scale, power=1.8, stretch=(1, 1)):
    """Tiling noise with a deviation of 1. `scale` is the number of the
    largest features across the tile, and `stretch` multiplies it for the
    rows and the columns."""
    rows, columns = shape
    fy = np.fft.fftfreq(rows)[:, None] * rows / stretch[0]
    fx = np.fft.rfftfreq(columns)[None] * columns / stretch[1]
    radius = np.hypot(fy, fx)
    weight = np.where(radius < scale * .5, 0, 1 / np.maximum(radius, scale) ** power)
    turn = rng.uniform(0, 2 * np.pi, weight.shape)
    field = np.fft.irfft2(weight * np.exp(1j * turn), s=shape).astype('f4')
    return (field - field.mean()) / field.std()


def blur(field, radius):
    rows, columns = field.shape
    fy, fx = np.fft.fftfreq(rows)[:, None], np.fft.rfftfreq(columns)[None]
    gauss = np.exp(-2 * (np.pi * radius) ** 2 * (fy * fy + fx * fx))
    return np.fft.irfft2(np.fft.rfft2(field) * gauss, s=field.shape).astype('f4')


def save(folder, name, colour, height, rough, metal=0., depth=.002, cavity=None, metres=1.6):
    """`colour` runs from 0 to 255. `height` is in units of `depth` metres."""
    if cavity is None:
        cavity = np.clip(1 + (height - blur(height, 8)) * .5, .4, 1)
    tile(folder, name, (metres, metres), np.asarray(colour) / 255, height * depth, np.clip(rough, .04, 1), metal, 0, cavity)


def mix(a, b, share):
    """`b` over `a`, for a map with or without colour channels."""
    share = share[..., None] if np.ndim(a) == 3 else share
    return a * (1 - share) + np.asarray(b, 'f4') * share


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


def glass(folder):
    """Clear, slightly dusty glass with a grey-blue tint. What shines through it stays visible."""
    rng, shape = np.random.default_rng(1700), (512, 512)
    wipes = smooth(.5, 2.4, noise(rng, shape, 26, 1.2, (.12, 1.8)))
    dust = np.clip(.07 * smooth(-.5, 2, noise(rng, shape, 3, 1.8)) + .09 * wipes, 0, 1)
    colour = mix(np.broadcast_to(np.array([30, 40, 46], 'f4'), shape + (3,)), np.array([150, 146, 132], 'f4'), np.clip(dust * 3, 0, 1)) / 255
    tga(f'{folder}/eh_glass.tga', np.dstack([colour, .20 + dust]))
    Path(f'{folder}/eh_glass.txi').write_text('decal 1\n')             # The game blends a decal by its alpha.
    tga(f'{folder}/eh_glass_rm.tga', np.dstack([.06 + .7 * dust, 0 * dust, 0 * dust + 1, 0 * dust + 1]))


def screen(folder):
    """The screens of the cockpit: blue pictures with lines, bars and a few yellow signs. Every quarter of the picture shows another one."""
    rng, side = np.random.default_rng(41), 512
    picture = Image.new('RGB', (side, side), (4, 12, 30))
    pen = ImageDraw.Draw(picture)
    for x0 in (0, 256):
        for y0 in (0, 256):
            pen.rectangle([x0 + 8, y0 + 8, x0 + 247, y0 + 247], fill=(8, 34, 84), outline=(40, 120, 200), width=3)
            for y in range(y0 + 22, y0 + 120, 13):
                x = x0 + 22
                while x < x0 + 225:
                    long = int(rng.integers(8, 46))
                    pen.rectangle([x, y, min(x + long, x0 + 234), y + 6], fill=(70, 170, 235) if rng.uniform() < .8 else (230, 190, 60))
                    x += long + 9
            points = [(x0 + 22 + 10 * k, y0 + 190 + int(30 * np.sin(k * .7 + y0) * rng.uniform(.4, 1))) for k in range(22)]
            pen.line(points, fill=(130, 215, 255), width=4)
            pen.line([(x0 + 22, y0 + 232), (x0 + 234, y0 + 232)], fill=(40, 120, 200), width=3)
    light = np.asarray(picture, float)[::-1] / 255
    tga(f'{folder}/eh_screen.tga', light * .6)
    tga(f'{folder}/eh_screen_e.tga', light)


def lamp(folder):
    """The white lamps inside the cockpit."""
    tga(f'{folder}/eh_lamp.tga', np.full((64, 64, 3), (.80, .86, .90)))
    tga(f'{folder}/eh_lamp_e.tga', np.full((64, 64, 3), (.80, .88, .95)))


def paint_all(folder):
    for index, (name, base) in enumerate(COATS.items()):
        coat(folder, np.random.default_rng(3100 + index), name, base, 2048 if name in ('eh_white', 'eh_rust') else 1024)
    rng = np.random.default_rng(3200)
    for name, *facts in (('eh_metal', (138, 136, 132), .44, .6, .30, .02, .5), ('eh_chrome', (196, 198, 202), .16, .95, .08, 0., .2), ('eh_gun', (84, 84, 86), .42, .65, .35, .02, .6),
                         ('eh_green', (44, 52, 42), .48, .6, .6, .08, .4), ('eh_burnt', (92, 80, 72), .52, .7, .7, .20, .5), ('eh_dark', (74, 71, 70), .5, .35, .5, .25), ('eh_black', (14, 14, 15), .75, 0., .3)):
        metalwork(folder, rng, name, *facts)
    glass(folder), screen(folder), lamp(folder)


if __name__ == '__main__':
    paint_all(sys.argv[1])
