"""The clay walls and the standing stones of the grassland. One height field gives both their shape and their paint.

The original's own picture says what each height of a clay wall is, from V = 0 to V = 1. It has grass at the foot,
broken clay, pointed folds, a dark hollow, and long grass that hangs over the edge. The new field keeps these places.
"""
import numpy as np
from PIL import Image, ImageDraw

from paint import tile

REPEAT = 4                 # The original's picture of a clay wall fits into the new one this many times.
CLIFF = (24.0, 6.0)        # The metres that the new picture covers, along the wall and up.
STONE = (6.5, 6.5)


def noise(shape, cells, seed):
    """Soft noise from 0 to 1 that repeats. `cells` is the number of spots down and across."""
    down, across = (np.fft.fftfreq(n) * n for n in shape)
    r = np.hypot(down[:, None] / cells[0], across[None] / cells[1])
    x = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=shape)) * np.exp(-r ** 2)).real
    return np.clip(.5 + (x - x.mean()) / (5 * x.std()), 0, 1)


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def soft(x, down, across):
    """The field without details smaller than about `down` and `across` texels."""
    a, b = (np.fft.fftfreq(n) * n for n in x.shape)
    keep = np.exp(-((a[:, None] * down * 2 / x.shape[0]) ** 2 + (b[None] * across * 2 / x.shape[1]) ** 2))
    return np.fft.ifft2(np.fft.fft2(x) * keep).real


def bigger(x, shape):
    pad = 8
    big = np.pad(x, pad, mode='wrap')
    k = shape[1] // x.shape[1]
    out = np.asarray(Image.fromarray(big.astype('f4')).resize((big.shape[1] * k, big.shape[0] * k), Image.BICUBIC))
    return out[pad * k:pad * k + shape[0], pad * k:pad * k + shape[1]]


def folds(shape=(1024, 2048)):
    """The height of a clay wall in metres, and what the painter needs to know about it."""
    rng = np.random.default_rng(31)
    v = (np.arange(shape[0]) + .5) / shape[0]
    x = (np.arange(shape[1]) + .5) / shape[1] * CLIFF[0]
    wander = (noise(shape, (2, 7), 32) - .5) * .8
    spire = np.zeros(shape)
    for _ in range(78):                                     # Pointed buttresses that grow wider toward the foot.
        middle, top = rng.uniform(0, CLIFF[0]), rng.uniform(.38, .80)
        wide, deep = rng.uniform(.35, 1.25), rng.uniform(.16, .46)
        down = np.clip(top - v, 0, 1) / top
        d = abs((x[None] - middle + wander + CLIFF[0] / 2) % CLIFF[0] - CLIFF[0] / 2)
        w = wide * down[:, None] ** .75 + 1e-3
        spire = np.maximum(spire, deep * np.clip(1 - (d / w) ** 1.35, 0, 1) * smooth(0, .22, down)[:, None])
    # Water has cut valleys between round ribs. A valley lies where the noise passes its middle.
    ribs = lambda cells, seed: np.clip(abs(noise(shape, cells, seed) - .5) * 4, 0, 1)
    wide, thin = ribs((1.1, 36), 33), noise(shape, (4, 130), 34)
    crease, fine = np.exp(-wide / .22) * smooth(.35, .75, noise(shape, (4, 26), 39)), smooth(.50, .85, thin)
    lump = noise(shape, (18, 60), 35) - .5              # Rain has left the clay lumpy, not smooth.
    clod = .5 * smooth(.40, .85, noise(shape, (46, 150), 36)) + .16 * smooth(.35, .85, noise(shape, (110, 400), 37))     # Crumbled clay, without hard edges.
    up = v[:, None] + .05 * (noise(shape, (2, 14), 38) - .5)
    wall = smooth(.12, .22, up) * (1 - smooth(.78, .86, up))
    foot = smooth(.05, .12, up) * (1 - smooth(.20, .29, up))
    hollow = smooth(.62, .74, up) * (1 - smooth(.78, .86, up))
    height = wall * (spire + .11 * wide ** .7 + (-.018) * fine + .075 * lump) + .040 * foot * clod - .20 * hollow
    return height, dict(up=up, spire=spire, crease=crease * wall, fine=fine * wall, foot=foot, wall=wall, hollow=hollow, clod=clod)


def shape_of(height, metres):
    """The part of the field that the mesh can hold, whose edges are about 30 centimetres long."""
    return soft(height, .24 / metres[1] * height.shape[0], .24 / metres[0] * height.shape[1])


def cliff(folder, name):
    shape = (2048, 4096)
    height, field = folds()
    rest = bigger(height - shape_of(height, CLIFF), shape)
    f = {k: np.clip(bigger(x * np.ones_like(height), shape), 0, 1) for k, x in field.items()}
    large, middle, grain = noise(shape, (4, 12), 41), noise(shape, (40, 160), 42), noise(shape, (500, 2000), 43)
    up = f['up']
    pits = noise(shape, (130, 420), 48)
    clay = np.array([.575, .555, .505]) * (.80 + .22 * large + .26 * (middle - .5) + .26 * (pits - .5) + .12 * (grain - .5))[..., None]
    clay *= 1 + (np.array([.06, 0, -.07]) * (large - .5)[..., None])
    run = noise(shape, (2, 110), 44) * smooth(.30, .78, up)                 # Dark rain marks below the edge.
    clay = clay * (1 - .42 * np.clip(run * 1.5 - .25, 0, 1))[..., None]
    clay *= (1 - .50 * f['crease'] - .20 * f['fine'])[..., None]
    dark = np.array([.145, .100, .064]) * (.7 + .6 * middle)[..., None]
    t = np.clip(smooth(.58, .76, up + .10 * (noise(shape, (3, 130), 45) - .5)), 0, 1)[..., None]
    colour = clay * (1 - t) + dark * t
    earth = np.array([.330, .272, .185]) * (.72 + .55 * f['clod'] + .3 * (middle - .5))[..., None]
    t = f['foot'][..., None]
    colour = colour * (1 - .85 * t) + earth * .85 * t
    turf = np.array([.205, .158, .066]) * (.6 + .8 * noise(shape, (120, 420), 46))[..., None]
    t = np.clip((1 - smooth(.07, .14, up)) + smooth(.83, .89, up), 0, 1)[..., None]
    colour = colour * (1 - t) + turf * t
    rng = np.random.default_rng(47)
    picture, high = Image.new('RGBA', shape[::-1]), Image.new('L', shape[::-1])
    a, b = ImageDraw.Draw(picture), ImageDraw.Draw(high)
    tones = np.array([(.36, .29, .12), (.29, .22, .09), (.44, .36, .17), (.24, .17, .08)])
    for k in range(9000):                                    # Dead stalks hang from the edge and grow from the foot.
        foot = k % 3 == 0
        x, long = rng.uniform(0, shape[1]), rng.uniform(60, 330) if not foot else rng.uniform(40, 150)
        y = rng.uniform(.82, .90) * shape[0] if not foot else rng.uniform(.03, .13) * shape[0]
        s = np.linspace(0, 1, 7)
        px, py = x + rng.uniform(-60, 60) * s ** 2, y + (long * s if foot else 26 * np.sin(s * 2.4) - long * s ** 1.3)
        tone = tuple(int(255 * c) for c in tones[rng.integers(4)] * rng.uniform(.55, 1.1)) + (255,)
        for by in (-shape[1], 0, shape[1]):
            if px.max() + by > 0 and px.min() + by < shape[1]:
                line = list(zip(px + by, py))
                a.line(line, tone, int(rng.integers(2, 5)))
                b.line(line, int(rng.integers(90, 255)), 3)
    stalks = np.asarray(picture, float) / 255
    colour = colour * (1 - stalks[..., 3:]) + stalks[..., :3] * stalks[..., 3:]
    rest = rest + .009 * (middle - .5) + .008 * (pits - .5) + .0016 * (grain - .5) + .014 * np.asarray(high, float) / 255
    tile(folder, name, CLIFF, np.clip(colour, 0, 1), rest, .90 + .06 * (middle - .5), cavity=np.clip(1 - .55 * f['crease'] - .4 * f['hollow'] - .25 * f['fine'], .2, 1))


def lichen(folder, name):
    """Old grey and pink stone. Crusts of green, yellow and pale lichen grow on it, as in the original."""
    shape, side = (2048, 2048), 2048
    large, middle, fine, grain = noise(shape, (4, 4), 51), noise(shape, (24, 24), 52), noise(shape, (120, 120), 53), noise(shape, (700, 700), 54)
    rib = np.clip(abs(noise(shape, (6, 13), 55) + .30 * (middle - .5) + .10 * (fine - .5) - .5) * 4, 0, 1)
    crack = np.exp(-rib / .035) * smooth(.45, .65, noise(shape, (8, 8), 57))
    stone = np.array([.560, .545, .510]) * (.76 + .30 * large + .26 * (middle - .5) + .16 * (fine - .5) + .10 * (grain - .5))[..., None]
    stone *= 1 + np.array([.10, 0, -.06]) * (noise(shape, (9, 9), 56) - .5)[..., None] * 2
    height = .016 * rib ** .6 + .010 * middle + .005 * fine + .0012 * grain - .012 * crack
    crusts = ((.235, .270, .125), .55, 8, .0034), ((.330, .350, .165), .58, 15, .0030), ((.470, .455, .210), .70, 34, .0024), ((.610, .600, .530), .66, 26, .0022), ((.190, .205, .115), .72, 45, .0030)
    for k, (tone, need, spots, thick) in enumerate(crusts):
        grow = noise(shape, (spots, spots), 60 + k) + .34 * (noise(shape, (spots * 4, spots * 4), 90 + k) - .5) + .30 * (fine - .5) + .24 * (noise(shape, (300, 300), 70 + k) - .5) + .30 * (large - .5)
        on = .74 * smooth(need - .03, need + .17, grow) * (1 - .6 * crack)
        rim = np.exp(-((grow - need - .03) / .018) ** 2)
        crust = np.asarray(tone) * (.70 + .55 * noise(shape, (330, 330), 80 + k) + .25 * rim)[..., None]
        stone = stone * (1 - on[..., None]) + crust * on[..., None]
        height = height + thick * on * (.55 + .9 * noise(shape, (330, 330), 80 + k))
    stone *= (1 - .6 * crack)[..., None]
    tile(folder, name, STONE, np.clip(stone, 0, 1), height, .88 + .08 * (middle - .5), cavity=np.clip(1 - .6 * crack - .25 * (1 - middle), .3, 1))


def spraymoss(folder, name):
    """The stones at the waterfall. The spray keeps them wet, so thick moss covers most of their pink and grey skin, as in the original."""
    shape = (2048, 2048)
    large, middle, fine, grain = noise(shape, (4, 5), 151), noise(shape, (26, 26), 152), noise(shape, (130, 130), 153), noise(shape, (600, 600), 154)
    split = np.clip(abs(noise(shape, (3, 15), 155) + .14 * (middle - .5) - .5) * 4, 0, 1)          # The stone splits along its height.
    crack = np.exp(-split / .06)
    stone = np.array([.660, .590, .520]) * (.74 + .34 * large + .30 * (middle - .5) + .20 * (fine - .5) + .10 * (grain - .5))[..., None]
    stone *= (1 - .55 * crack)[..., None]
    height = .020 * split ** .6 + .008 * middle + .003 * fine + .0008 * grain
    grow = noise(shape, (6, 11), 156) + .30 * (middle - .5) + .26 * (fine - .5) + .16 * crack
    cushion = noise(shape, (75, 75), 157)
    for tone, need, thick in (((.300, .320, .125), .40, .006), ((.440, .430, .175), .54, .005), ((.540, .515, .245), .68, .003)):
        on = smooth(need - .03, need + .09, grow + .26 * (cushion - .5))
        fur = (.52 + .55 * cushion + .42 * fine + .16 * (grain - .5))[..., None]
        stone = stone * (1 - on[..., None]) + np.asarray(tone) * fur * on[..., None]
        height = height + thick * on * (.35 + .9 * cushion + .35 * fine)
    tile(folder, name, STONE, np.clip(stone, 0, 1), height, .90 + .06 * (fine - .5), cavity=np.clip(1 - .5 * crack - .35 * (1 - cushion), .3, 1))


def paint_all(folder):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as pool:
        for job in [pool.submit(cliff, folder, 'dan_cliff'), pool.submit(lichen, folder, 'dan_lichen'), pool.submit(spraymoss, folder, 'dan_spraymoss')]:
            job.result()
