"""Paint the ground, cliff and standing stone materials for Dantooine.

Every map is drawn from scratch and tiles in both directions. The original
textures only set the average colour of each band, so that the rock, moss
and dry grass keep the hues of the original game.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SIDE = 2048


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


def cells(rng, shape, count, warp=None):
    """The distances to the two nearest of `count` x `count` jittered points,
    in units of their spacing, and the nearest point's number."""
    rows, columns = shape
    across = count * columns // rows
    jitter = rng.uniform(.08, .92, (count, across, 2))
    y, x = np.indices(shape, dtype='f4')
    y, x = (y + .5) / rows * count, (x + .5) / columns * across
    if warp is not None:
        y, x = y + warp[0], x + warp[1]
    cy, cx = np.floor(y).astype('i4'), np.floor(x).astype('i4')
    first, second = np.full(shape, 9., 'f4'), np.full(shape, 9., 'f4')
    name = np.zeros(shape, 'i4')
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            j, i = (cy + dy) % count, (cx + dx) % across
            away = np.hypot(cy + dy + jitter[j, i, 0] - y, cx + dx + jitter[j, i, 1] - x)
            near = away < first
            second = np.where(near, first, np.minimum(second, away))
            name = np.where(near, j * across + i, name)
            first = np.where(near, away, first)
    return first, second, name


def thatch(rng, shape, count, length, lean, colours):
    """Lay `count` dry blades over each other. Later ones lie on top. Gives
    their colour, their height from 0 to 1, and where any lies."""
    rows, columns = shape
    colour = Image.new('RGB', (columns, rows))
    height = Image.new('L', (columns, rows))
    paint, raise_ = ImageDraw.Draw(colour), ImageDraw.Draw(height)
    for index in range(count):
        x, y = rng.uniform(0, columns), rng.uniform(0, rows)
        turn = rng.normal(*lean)
        long = length * rng.uniform(.5, 1.4)
        curl = rng.normal(0, .5)
        steps = np.linspace(0, 1, 5)
        path = np.stack([x + np.cumsum(np.cos(turn + curl * steps)) * long / 5,
                         y + np.cumsum(np.sin(turn + curl * steps)) * long / 5], 1)
        shade = colours[rng.integers(len(colours))] * rng.uniform(.62, 1.25)
        level = 60 + 180 * index / count * rng.uniform(.75, 1)
        wide = int(rng.integers(2, 5))
        for dx in (-columns, 0, columns):
            for dy in (-rows, 0, rows):
                moved = path + (dx, dy)
                if (moved.max(0) < -8).any() or (moved.min(0) > (columns + 8, rows + 8)).any():
                    continue
                points = [tuple(p) for p in moved]
                paint.line(points, fill=tuple(int(c) for c in shade.clip(0, 255)), width=wide)
                raise_.line(points, fill=int(level), width=wide)
    level = np.asarray(height, 'f4') / 255
    return np.asarray(colour, 'f4'), level, level > 0


def match(colour, target, where=None):
    """Scale `colour` so that its average is `target`."""
    picked = colour if where is None else colour[where]
    return colour * (np.asarray(target, 'f4') / picked.reshape(-1, 3).mean(0))


def write(folder, name, colour, height, rough, metres, depth, cavity=None):
    """The four maps. `metres` is the tile's width in the world, and `depth`
    is how much the height's whole range stands for."""
    rows, columns = height.shape
    texel = metres / columns
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * depth / (2 * texel)
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * depth / (2 * texel)
    normal = np.stack([-dx, -dy, np.ones_like(dx)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    if cavity is None:
        cavity = np.clip(1 + (height - blur(height, .02 / texel)) * depth / .012, .25, 1)

    def save(suffix, pixels):
        Image.fromarray(np.rint(np.clip(pixels, 0, 255)).astype('u1')).save(folder / f'{name}{suffix}.tga')

    save('', colour)
    save('_n', normal * 127.5 + 127.5)
    save('_rm', np.stack([rough * 255, np.zeros_like(rough), cavity * 255], -1))


DRY = np.array([[150, 118, 46], [128, 96, 38], [176, 144, 66], [104, 74, 28], [138, 92, 40], [92, 72, 30]], 'f4')


def grass_floor(rng, shape, count=26000):
    """Matted dry grass over dark soil."""
    soil = noise(rng, shape, 24, 1.3)
    straw, level, lies = thatch(rng, shape, count, SIDE / 13, (-.7, .75), DRY)
    base = np.array([46, 33, 16], 'f4') * (1 + .16 * soil[..., None])
    colour = np.where(lies[..., None], straw, base)
    height = np.where(lies, .25 + .75 * level, .12 + .04 * soil)
    # The mat is thinner in some places and lets the soil through.
    thin = smooth(.6, 1.9, noise(rng, shape, 5, 1.9))
    colour = colour * (1 - .35 * thin[..., None])
    wide = noise(rng, shape, 3, 2)
    colour = colour * (1 + .07 * wide[..., None]) * (.55 + .6 * height[..., None])
    return colour, height * (1 - .3 * thin), .93 - .1 * height


def ground(folder, rng):
    colour, height, rough = grass_floor(rng, (SIDE, SIDE))
    # Slightly more golden than the original, to go with the blades.
    write(folder, 'dr_ground', match(colour, (80, 58, 19)), height, rough, 7.5, .05)


def cliff(folder, rng):
    """Two of the original's repeats side by side. The rows run from the
    grass lip at the top to the turf at the foot."""
    shape = (SIDE, SIDE * 2)
    row = ((np.arange(SIDE) + .5) / SIDE)[:, None]
    sway = noise(rng, shape, 7, 2, (.5, 1))
    # Rain has cut the clay into pointed buttresses. Each one starts at its
    # own height and widens towards the foot, and they overlap.
    x = (np.arange(shape[1])[None] / SIDE).astype('f4')
    crumbs, grain = noise(rng, shape, 14, 1.5), noise(rng, shape, 60, 1.15)
    lean = noise(rng, shape, 4, 2.2, (.5, 1))
    at = x + .012 * lean + .004 * crumbs
    back = noise(rng, shape, 16, 1.25, (.10, 1))
    body, rill, rim = .010 + .006 * back, .5 * back, np.full(shape, .45, 'f4')
    count = 58
    for index in range(count):
        middle, top = 2 * (index + rng.uniform(.1, .9)) / count, rng.uniform(.10, .50)
        spread = rng.uniform(.13, .30) * (1.2 - top)
        across = (at - middle + 1) % 2 - 1
        down = row + .012 * crumbs - top
        radius = spread * np.maximum(down, 0) ** .92 + 1e-4
        side = across / radius
        cone = np.sqrt(np.clip(1 - side * side, 0, 1)) * radius * rng.uniform(.75, 1.1)
        cone = np.where(down > 0, cone + .012 * smooth(0, .05, down), 0)
        over = cone > body
        waves = sum(np.sin(np.arcsin(np.clip(side, -1, 1)) * k + rng.uniform(0, 6.28)) / n
                    for n, k in ((1, 7), (1.6, 13), (2.4, 23)))
        edge = np.clip((1 - np.abs(side)) * radius / .030, 0, 1)
        body, rill = np.where(over, cone, body), np.where(over, waves * .6, rill)
        rim = np.where(over, edge, rim)
    # The gullies between them, and the crests.
    fall = np.clip((body - blur(body, 60)) / .030, -1.5, 1.2)
    layers = noise(rng, shape, 14, 1.2, (1, .10))
    ledges = smooth(.8, 1.8, layers)
    a, b, _ = cells(rng, shape, 46, (.7 * crumbs, .5 * lean))
    cracks = (1 - smooth(.02, .09, b - a)) * smooth(.5, 1.6, crumbs + .4 * layers)
    height = body / .14 * .62 + .10 + .030 * rill + .035 * ledges + .025 * crumbs + .016 * grain - .06 * cracks - .10 * (1 - rim) ** 2
    # Clay: dark and damp under the lip, pale and dry below.
    stops = [0, .16, .22, .28, .36, .48, .62, .72, .80, 1]
    tones = np.array([[34, 24, 14], [40, 29, 17], [58, 43, 26], [86, 67, 43], [106, 88, 59], [124, 110, 78],
                      [138, 124, 90], [126, 112, 80], [98, 86, 58], [80, 66, 40]], 'f4')
    drift = np.clip(row + .02 * lean + .012 * crumbs - .03 * np.clip(fall, -1, 1), 0, 1)
    clay = np.stack([np.interp(drift, stops, tones[:, c]) for c in range(3)], -1)
    shade = .50 + .52 * rim ** .7 + .20 * fall + .10 * rill + .05 * crumbs + .07 * grain + .06 * ledges - .34 * cracks
    clay = clay * np.clip(shade, .22, 1.5)[..., None]
    rust = smooth(.3, 1.7, noise(rng, shape, 9, 1.6, (.25, 1.4))) * smooth(.75, .30, row)
    clay = clay * (1 + rust[..., None] * np.array([.04, -.10, -.20]))
    # Fine roots hang out of the soil under the lip.
    roots, root_level, rooted = thatch(rng, shape, 2600, SIDE / 9, (1.57, .22), DRY[[1, 3, 5]] * .8)
    hang = rooted & (row + .03 * crumbs + .035 * sway < .27) & (row > .10)
    clay = np.where(hang[..., None], roots, clay)
    height = np.where(hang, .55 + .25 * root_level, height)
    # Broken stone lies along the foot.
    a, b, name = cells(rng, shape, 84, (.45 * crumbs, .45 * noise(rng, shape, 20, 1.6)))
    dome = np.clip(1 - a * 1.25, 0, 1) ** .6 * smooth(.0, .12, b - a)
    tone = rng.uniform(.5, 1.25, name.max() + 1)[name]
    rubble = np.array([112, 98, 68], 'f4') * (tone * (.35 + .75 * dome) * (1 + .06 * grain))[..., None]
    lies = smooth(.76, .80, row + .012 * crumbs + .008 * noise(rng, shape, 8, 1.7))
    clay = clay * (1 - lies[..., None]) + rubble * lies[..., None]
    height = height * (1 - lies) + (.16 + .42 * dome * np.clip(tone, .6, 1)) * lies
    # Turf above and below.
    turf, turf_height, _ = grass_floor(rng, shape, 46000)
    turf = match(turf, (76, 57, 21))
    edge = .03 * crumbs + .02 * sway
    grown = np.maximum(1 - smooth(.105, .135, row + edge), smooth(.845, .885, row + edge))
    colour = clay * (1 - grown[..., None]) + turf * grown[..., None]
    height = height * (1 - grown) + (.42 + .3 * turf_height) * grown
    rough = np.full(shape, .92, 'f4') - .06 * ledges
    write(folder, 'dr_cliff', colour, height, rough, 10, .16)
    # The modeller moves the cliff's surface by the broad shapes alone.
    broad = blur(height * (1 - lies) * (1 - grown), 14)[::8, ::8]
    np.save(folder / 'cliff_relief.npy', broad.astype('f4'))


def stone(folder, rng):
    """Weathered standing stone with lichen, and turf along its foot."""
    shape = (SIDE, SIDE)
    row = ((np.arange(SIDE) + .5) / SIDE)[:, None]
    broad, crumbs = noise(rng, shape, 5, 1.9), noise(rng, shape, 18, 1.5)
    grain, streak = noise(rng, shape, 90, 1.0), noise(rng, shape, 10, 1.5, (.25, 1.3))
    warp = (.9 * blur(crumbs, 3), .9 * blur(broad, 3))
    a, b, _ = cells(rng, shape, 5, warp)
    split = 1 - smooth(.0, .035, b - a)
    a, b, _ = cells(rng, shape, 17, warp)
    chips = 1 - smooth(.0, .05, b - a)
    pits = smooth(1.1, 2.2, noise(rng, shape, 60, 1.3))
    height = .45 + .11 * broad + .06 * crumbs + .03 * streak + .02 * grain - .30 * split - .07 * chips - .10 * pits
    warm, cool = np.array([150, 130, 104], 'f4'), np.array([100, 98, 96], 'f4')
    mix = smooth(-.3, 1.5, broad - .6 * streak)[..., None]
    rock = warm * (1 - mix) + cool * mix
    rock = rock * (.92 + .10 * crumbs + .09 * grain - .5 * split - .22 * chips - .34 * pits)[..., None]
    # Lichen grows in round crusts of several ages that run into each other.
    cover = np.zeros(shape, 'f4')
    lobes = (noise(rng, shape, 26, 1.5), noise(rng, shape, 26, 1.5))
    fine = noise(rng, shape, 150, .9)
    a, b, _ = cells(rng, shape, 380)
    warts = smooth(.0, .45, b - a) * (1 - .45 * a)
    for count, share, tone, thick in ((5, .40, (98, 103, 68), .05), (8, .36, (112, 114, 74), .05),
                                      (13, .30, (136, 131, 80), .06), (17, .16, (142, 140, 116), .04),
                                      (30, .26, (120, 119, 78), .04)):
        a, _, name = cells(rng, shape, count, (.10 * lobes[0] + .16 * broad, .10 * lobes[1] + .16 * streak))
        size = rng.uniform(.32, .80, name.max() + 1) * (rng.uniform(0, 1, name.max() + 1) < share)
        inside = size[name] - a + .035 * crumbs + .02 * fine
        patch = smooth(0, .03, inside)
        rim = patch * (1 - smooth(.03, .16, inside))
        bare = smooth(.25, .5, inside) * smooth(.3, 1.2, crumbs) * .6
        patch = patch * (1 - bare)
        rock = rock * (1 - .45 * (smooth(-.07, 0, inside) - smooth(0, .03, inside)))[..., None]
        shades = rng.uniform(.80, 1.16, name.max() + 1)[name]
        crust = np.array(tone, 'f4') * (shades * (.74 + .26 * warts + .06 * fine) + .16 * rim)[..., None]
        rock = rock * (1 - patch[..., None]) + crust * patch[..., None]
        height = height + patch * (thick + .012 * warts)
        cover = np.maximum(cover, patch)
    high = rock[:int(SIDE * .65)].mean()
    rock = rock * (101 / high)
    # Damp and shaded towards the foot, then turf as in the original.
    damp = smooth(.60, .80, row + .03 * crumbs)
    rock = rock * (1 - .26 * damp[..., None])
    turf, turf_height, _ = grass_floor(rng, shape, 24000)
    turf = match(turf, (100, 77, 32))
    grown = smooth(.86, .92, row + .035 * crumbs + .02 * broad)
    colour = rock * (1 - grown[..., None]) + turf * grown[..., None]
    height = height * (1 - grown) + (.4 + .3 * turf_height) * grown
    write(folder, 'dr_stone', colour, height, .86 + .08 * cover, 4.5, .07)


def bark(folder, rng, name='dr_bark', split=.60):
    """Smooth golden bark with rings and cracks above, and pale, folded roots
    from `split` downwards, as on the original's trunks."""
    shape = (SIDE, SIDE)
    row = ((np.arange(SIDE) + .5) / SIDE)[:, None]
    crumbs, grain = noise(rng, shape, 16, 1.5), noise(rng, shape, 80, 1.05)
    broad, wave = noise(rng, shape, 4, 1.9), noise(rng, shape, 5, 2.1, (1, .6))
    rings = noise(rng, shape, 22, 1.15, (1, .07))
    lines = 1 - smooth(.0, .20, np.abs(noise(rng, shape, 16, 1.5, (1, .13)) + .12 * crumbs))
    lines *= smooth(-.2, .9, noise(rng, shape, 9, 1.6))
    folds = noise(rng, shape, 9, 1.7, (.16, 1)) + .30 * noise(rng, shape, 30, 1.3, (.12, 1))
    gully = 1 - smooth(0, .42, np.abs(folds))
    roots = smooth(split - .16, split + .10, row + .045 * folds + .02 * broad)
    scar = smooth(1.5, 2.1, noise(rng, shape, 12, 1.8))
    skin = np.array([150, 116, 62], 'f4') * (1 + .13 * rings + .10 * broad + .06 * grain - .45 * lines)[..., None]
    skin = skin * (1 + (.16 * smooth(.2, 1.6, wave))[..., None] * np.array([.4, .1, -.9]))
    pale = np.array([168, 146, 106], 'f4') * (1 + .10 * folds + .07 * crumbs + .06 * grain - .58 * gully)[..., None]
    colour = skin * (1 - roots[..., None]) + pale * roots[..., None]
    colour = colour * (1 - .32 * scar[..., None])
    # Thin moss in the damp folds near the ground.
    moss = smooth(.5, 1.5, crumbs + .6 * gully + 2.2 * (row - .85)) * roots * .45
    colour = colour * (1 - moss[..., None]) + np.array([112, 106, 50], 'f4') * (1 + .12 * grain)[..., None] * moss[..., None]
    height = (.5 + (1 - roots) * (.07 * rings - .20 * lines + .04 * crumbs) + roots * (.13 * folds - .22 * gully + .04 * crumbs)
              + .015 * grain - .10 * scar)
    turf, turf_height, _ = grass_floor(rng, shape, 24000)
    grown = smooth(.945, .975, row + .012 * crumbs)
    colour = colour * (1 - grown[..., None]) + match(turf, (104, 84, 34)) * grown[..., None]
    height = height * (1 - grown) + (.45 + .2 * turf_height) * grown
    write(folder, name, colour, height, .84 + .06 * roots, 5, .055)


def bark_low(folder, rng):
    """The smaller trees, whose roots reach higher in the texture."""
    bark(folder, rng, 'dr_bark2', .42)


def gravel(folder, rng):
    """River stones of several sizes pressed into damp silt."""
    shape = (SIDE, SIDE)
    grain, broad = noise(rng, shape, 90, 1.0), noise(rng, shape, 4, 1.9)
    silt = np.array([58, 50, 37], 'f4') * (1 + .10 * grain)[..., None]
    height = .12 + .03 * grain
    colour = silt
    for count, keep, low in ((96, .95, .10), (48, .75, .16), (26, .42, .24)):
        warp = (.10 * noise(rng, shape, count, 1.8), .10 * noise(rng, shape, count, 1.8))
        a, b, name = cells(rng, shape, count, warp)
        lies = rng.uniform(0, 1, name.max() + 1)[name] < keep
        edge = b - a
        dome = np.sqrt(np.clip(smooth(.04, .55, edge), 0, 1))
        stone_ = lies & (edge > .07)
        hue = rng.uniform(-1, 1, name.max() + 1)[name][..., None]
        light = rng.uniform(.6, 1.3, name.max() + 1)[name]
        body = (np.array([104, 95, 78], 'f4') + hue * np.array([10, 0, -9])) * (light * (.5 + .55 * dome) * (1 + .07 * grain))[..., None]
        level = low + (.2 + 12 / count) * dome
        top = stone_ & (level > height)
        colour = np.where(top[..., None], body, colour)
        height = np.where(top, level, height)
    height = height / height.max()
    muddy = smooth(.4, 1.6, broad)[..., None]
    colour = colour * (1 - .55 * muddy) + silt * .55 * muddy
    write(folder, 'dr_gravel', match(colour, (75, 67, 52)), height * (1 - .4 * muddy[..., 0]), .96 - .06 * height, 2.4, .035)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--only', choices=('ground', 'cliff', 'stone', 'gravel', 'bark', 'bark_low'))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for index, paint in enumerate((ground, cliff, stone, gravel, bark, bark_low)):
        if args.only in (None, paint.__name__):
            paint(args.out, np.random.default_rng(1400 + index))
            print('painted', paint.__name__, flush=True)


if __name__ == '__main__':
    main()
