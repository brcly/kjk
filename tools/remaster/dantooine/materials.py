"""The materials that all buildings of the Enclave share. Every picture repeats without a seam.

The colours come from the original: pale concrete, red stone, red wood, blue-grey metal, pale square plates and pebbled ground.
All materials are quiet from a distance. Their large changes are soft, and the fine grain is weak.
"""
import numpy as np

import near
from paint import cover, noise, slab, squares, tile

TILE = {}                              # The metres that one picture covers, for each material.


def material(metres):
    def keep(function):
        TILE['dan_' + function.__name__] = metres
        return function
    return keep


def blur(x, times=1):
    for _ in range(times):
        x = (x + np.roll(x, 1, 0) + np.roll(x, -1, 0) + np.roll(x, 1, 1) + np.roll(x, -1, 1)) / 5
    return x


def pits(side, count, low, high, seed):
    """Small round holes, as air bubbles leave them in concrete. The depth is 1 in the middle of a hole."""
    rng, out = np.random.default_rng(seed), np.zeros((side, side))
    for x, y, r in zip(rng.integers(0, side, count), rng.integers(0, side, count), rng.uniform(low, high, count) ** 1.0):
        n = int(np.ceil(r)) + 1
        k = np.arange(-n, n + 1)
        d = np.clip(1 - np.hypot(k[:, None], k[None]) / r, 0, 1)
        rows, columns = np.ix_((y + k) % side, (x + k) % side)
        out[rows, columns] = np.maximum(out[rows, columns], np.sqrt(d))
    return out


@material(4.0)
def concrete(folder, name, side=2048, colour=(.600, .580, .535)):
    """Pale concrete that was poured between boards. The rain of many years has left soft streaks."""
    large, middle, fine = noise(side, 3, 11), noise(side, 14, 12), noise(side, 420, 13)
    streak = np.repeat(noise(side, 26, 14).mean(0, keepdims=True), side, 0)
    streak = (streak - streak.min()) / np.ptp(streak)
    run = np.clip((.55 * streak + .45 * noise(side, 7, 15) - .52) * 3, 0, 1)
    y = np.arange(side)[:, None] / side * 4.0
    board = np.floor(y / .5).astype(int)
    tone = np.random.default_rng(16).uniform(-1, 1, 8)[board] * np.ones((1, side))
    joint = np.exp(-((y % .5 - .25) / .006) ** 2)
    hole = pits(side, 620, 2, 6, 17)
    shade = 1 + .11 * (large - .5) + .09 * (middle - .5) + .030 * tone + .05 * (fine - .5) - .10 * run - .30 * hole - .05 * joint
    warm = np.stack([1 + .03 * (large - .5), np.ones_like(large), 1 - .05 * (large - .5) - .03 * run], -1)
    height = .0009 * middle + .00012 * fine - .0022 * hole + .0006 * joint + .0002 * tone
    tile(folder, name, (4, 4), np.asarray(colour) * shade[..., None] * warm, height, .80 + .10 * (middle - .5) - .06 * run, cavity=1 - .5 * hole)


@material(4.0)
def redstone(folder, name, side=2048, tint=(.500, .335, .262), seed=0):
    """The pink and red stone of the planters, with soft veins and a worn face."""
    large, middle, fine = noise(side, 4, 21 + seed), noise(side, 22, 22 + seed), noise(side, 380, 23 + seed)
    vein = np.exp(-(abs(noise(side, 6, 24) - .5) / .012) ** 2) * noise(side, 9, 25)
    hole = pits(side, 900, 1.5, 4.5, 26)
    colour = np.array(tint) * (1 + .14 * (large - .5) + .08 * (middle - .5) + .07 * (fine - .5) - .25 * hole)[..., None]
    colour = colour + np.array([.13, .12, .10]) * (.5 * vein + .55 * np.clip(middle - .62, 0, 1))[..., None]
    tile(folder, name, (4, 4), colour, .0012 * middle + .0001 * fine - .0016 * hole, .62 + .20 * (middle - .5) + .08 * (large - .5), cavity=1 - .4 * hole)


@material(4.0)
def red_b(folder, name):
    """The same stone from another block, a little darker."""
    redstone(folder, name, tint=(.445, .335, .288), seed=300)


@material(4.0)
def red_c(folder, name):
    """The same stone from another block, a little paler."""
    redstone(folder, name, tint=(.535, .425, .372), seed=600)


@material(4.0)
def red_a(folder, name):
    """The red stone of the terraces. It is paler and dustier than the stone inside the Enclave."""
    redstone(folder, name, tint=(.490, .375, .325), seed=150)


@material(2.0)
def slat(folder, name):
    """The brown slats under the red stone."""
    redstone(folder, name, side=1024, tint=(.390, .275, .225), seed=1800)


@material(4.0)
def redwall(folder, name):
    """The brown and red plaster of the wings and of the walls below them."""
    redstone(folder, name, tint=(.395, .312, .285), seed=900)


@material(4.0)
def panel(folder, name, side=4096):
    """Four concrete panels. Each has four holes from its mould, and rain has drawn soft streaks below them."""
    half = side // 2
    large, middle, fine = noise(side, 5, 111), noise(side, 26, 112), noise(side, 800, 113)
    x, y = (np.arange(side) + .5) / half % 1, (np.arange(side) + .5) / half % 1        # The first row is at V = 0, the lower edge.
    X, Y = np.meshgrid(x, y)
    number = (np.arange(side) // half)[:, None] * 2 + np.arange(side)[None] // half
    tone = np.array([-.5, .6, .2, -.8])[number]
    rng = np.random.default_rng(114)
    run, hole = np.zeros((side, side)), np.zeros((side, side))
    for i in range(4):
        for a in (.25, .75):
            for b in (.25, .75):
                d = np.hypot(X - a, Y - b) + (number != i) * 9
                hole = np.maximum(hole, np.clip((.0155 - d) / .003, 0, 1))
                below = np.clip(b - Y, 0, 1)
                run = np.maximum(run, (number == i) * (Y < b) * np.exp(-((X - a) / .010) ** 2) * np.exp(-below / rng.uniform(.08, .22)) * rng.uniform(.4, 1))
    edge = np.minimum(X, 1 - X)
    dirt = np.exp(-edge / .018) * (.35 + .9 * middle)
    streak = np.repeat(noise(side, 60, 115).mean(0, keepdims=True), side, 0)
    streak = np.clip(((streak - streak.min()) / np.ptp(streak) - .55) * 3, 0, 1) * noise(side, 7, 116)
    pit = pits(side, 1500, 2, 7, 117)
    chip = np.clip((noise(side, 150, 118) - .70) * 6, 0, 1) * np.exp(-edge / .03)
    shade = 1 + .05 * tone + .14 * (large - .5) + .10 * (middle - .5) + .06 * (fine - .5) - .30 * run - .22 * dirt - .22 * streak - .30 * pit - .55 * hole - .15 * chip
    colour = np.array([.485, .470, .455]) * shade[..., None] * np.stack([1 + .10 * run + .03 * dirt, np.ones_like(run), 1 - .12 * run - .05 * dirt], -1)
    height = .0010 * middle + .00014 * fine - .0025 * pit - .010 * hole - .004 * chip
    tile(folder, name, (4, 4), colour, height, .80 + .10 * (middle - .5) - .05 * streak, cavity=1 - .7 * hole - .4 * pit)


@material(3.0)
def bed(folder, name):
    """The bed and the banks of the river: brown silt with gravel and half buried stones of every size."""
    side, metres = 2048, 3.0
    rng = np.random.default_rng(171)
    large, middle, fine = noise(side, 3, 172), noise(side, 16, 173), noise(side, 260, 174)
    colour = np.array([.265, .215, .140]) * (.70 + .40 * large + .30 * (middle - .5) + .22 * (fine - .5))[..., None]
    height = .012 * large + .006 * middle + .0012 * fine
    rough = .90 - .10 * large
    tones = np.array([(.36, .335, .285), (.30, .290, .265), (.40, .345, .260), (.265, .255, .215), (.33, .275, .205), (.44, .415, .365)])
    # The stones lie in drifts. Small gravel comes first, so the large stones lie on it.
    sizes = np.sort(np.minimum(.0045 * (1 - rng.random(15000)) ** -.62, .085))
    for size in sizes:
        x, y = rng.integers(0, side, 2)
        if rng.random() > np.clip((middle[y, x] * .6 + large[y, x] * .7 - .42) * 3.2, .10, 1):
            continue
        r = size / metres * side
        n = int(r * 1.35) + 2
        k = np.arange(-n, n + 1)
        turn, flat, corner = rng.uniform(0, np.pi), rng.uniform(.58, .95), rng.uniform(0, 6.28, 2)
        a, b = k[None] * np.cos(turn) + k[:, None] * np.sin(turn), (k[:, None] * np.cos(turn) - k[None] * np.sin(turn)) / flat
        angle = np.arctan2(b, a)
        d = np.hypot(a, b) / (r * (1 + .10 * np.sin(2 * angle + corner[0]) + .07 * np.sin(3 * angle + corner[1])))
        rows, columns = np.ix_((y + k) % side, (x + k) % side)
        shade = np.clip((1.22 - d) / .22, 0, 1) * (d >= 1)
        dome = np.sqrt(np.clip(1 - d ** 2.4, 0, 1))
        on = np.clip((1 - d) * r / 1.2, 0, 1)
        stone = tones[rng.integers(len(tones))] * rng.uniform(.75, 1.2) * (.78 + .30 * dome + .30 * (fine[rows, columns] - .5))[..., None]
        silt = np.clip(1 - dome * 2.2, 0, .7)[..., None]             # Silt lies round the foot of each stone.
        stone = stone * (1 - silt) + colour[rows, columns] * silt
        old = colour[rows, columns] * (1 - .38 * shade)[..., None]
        colour[rows, columns] = old * (1 - on[..., None]) + stone * on[..., None]
        height[rows, columns] = np.where(on > 0, np.maximum(height[rows, columns], height[y, x] + size * .34 * dome), height[rows, columns])
        rough[rows, columns] = np.where(on > .5, .62, rough[rows, columns])
    weed = np.clip((noise(side, 7, 175) - .60) * 5, 0, 1) * (.5 + .5 * fine)
    colour = colour * (1 - .55 * weed)[..., None] + np.array([.165, .190, .075]) * (.55 * weed)[..., None]
    around = blur(height, 30)
    tile(folder, name, (3, 3), np.clip(colour, 0, 1), height, rough, cavity=np.clip(1 - (around - height) * 55, .45, 1))


@material(4.0)
def block(folder, name):
    """The fallen blocks beside the river: coarse grey stone, split and pitted, with lichen in its hollows."""
    side = 2048
    large, middle, small, fine = noise(side, 4, 181), noise(side, 15, 182), noise(side, 70, 183), noise(side, 420, 184)
    crack = np.exp(-(abs(noise(side, 5, 185) + .10 * (small - .5) - .5) / .0055) ** 2) * np.clip((noise(side, 6, 186) - .45) * 6, 0, 1)
    hole = pits(side, 2600, 2, 11, 187)
    grain = np.random.default_rng(188).normal(0, 1, (side, side))
    grain = blur(grain, 2) * 1.6
    colour = np.array([.365, .350, .315]) * (1 + .34 * (large - .5) + .26 * (middle - .5) + .22 * (small - .5) + .10 * grain - .38 * hole - .60 * crack)[..., None]
    old = np.clip((noise(side, 9, 189) + .35 * small - .78) * 5, 0, 1) * (.65 + .35 * fine)
    pale = np.clip((noise(side, 24, 190) + .3 * small - .86) * 8, 0, 1)
    colour = colour * (1 - .62 * old)[..., None] + np.array([.255, .260, .125]) * (.62 * old)[..., None]
    colour = colour * (1 - .5 * pale)[..., None] + np.array([.52, .51, .43]) * (.5 * pale)[..., None]
    height = .010 * middle + .005 * small + .0010 * fine - .006 * hole - .009 * crack + .0015 * old
    tile(folder, name, (4, 4), np.clip(colour, 0, 1), height, .84 + .10 * (middle - .5), cavity=np.clip(1 - .5 * hole - .6 * crack, .3, 1))


@material(4.0)
def ruin(folder, name):
    """The grey stone of the old pillars and of the way down to the ruins. It is baked together from broken lumps, and time has worn it."""
    side = 2048
    large, middle, fine = noise(side, 4, 1201), noise(side, 26, 1202), noise(side, 380, 1203)
    crumb = noise(side, 110, 1204)
    height, light, gap = np.zeros((side, side)), np.ones((side, side)), np.ones((side, side))
    for count, high in ((86, .010), (44, .024)):                      # Small lumps fill the gaps between the large ones.
        bend = [(noise(side, 2.2 * count, k + count) - .5) * .8 for k in (1210, 1212)]
        edge, number = near.cells(side, count, 1230 + count, bend)
        rng = np.random.default_rng(1220 + count)
        size = rng.uniform(.05, .34, count ** 2)[number]              # The gaps beside a small lump are wide.
        dome = np.clip((edge - size + .30 * (crumb - .5)) / .30, 0, 1) ** .6
        on = np.clip(dome * 4, 0, 1)
        height = height * (1 - on) + (high * (.35 + .65 * dome) * rng.uniform(.6, 1, count ** 2)[number]) * on
        light = light * (1 - on) + (rng.uniform(.78, 1.22, count ** 2)[number] * (.60 + .40 * dome)) * on
        gap = gap * (1 - on)
    warm = noise(side, 30, 1206)[..., None]
    colour = (np.array([.430, .455, .490]) * (1 - warm) + np.array([.500, .485, .465]) * warm) * light[..., None]
    worn = np.clip((noise(side, 6, 1207) - .50) * 5, 0, 1) * .55      # Worn places are flat, and dust fills the gaps there.
    plain = np.array([.400, .405, .405])
    colour = colour * (1 - .5 * worn)[..., None] + plain * (.5 * worn)[..., None]
    height, gap = height * (1 - .6 * worn), gap * (1 - .6 * worn)
    colour = colour * ((1 - .32 * gap) * (1 + .24 * (large - .5) + .22 * (middle - .5) + .22 * (fine - .5)))[..., None]
    moss = np.clip((noise(side, 7, 1208) + .30 * (middle - .5) - .64) * 6, 0, 1) * (.35 + .4 * gap)
    colour = colour * (1 - moss)[..., None] + np.array([.290, .310, .165]) * (.7 + .6 * fine)[..., None] * moss[..., None]
    tile(folder, name, (4, 4), np.clip(colour, 0, 1), height + .0012 * fine, .88 + .06 * (middle - .5), cavity=np.clip(1 - .6 * gap, .3, 1))


@material(4.0)
def sandstone(folder, name):
    """The pale stone of the small signposts."""
    redstone(folder, name, tint=(.520, .440, .365), seed=1500)


@material(1.0)
def bark(folder, name, side=2048):
    """The skin of the thick trees. It lies once round a trunk. Pale folds rise from the roots, and grey brown wrinkles lie above."""
    v = ((np.arange(side) + .5) / side)[:, None]
    large, middle, fine = noise(side, 5, 131), noise(side, 40, 132), noise(side, 500, 133)
    wave = lambda across, up, seed: noise_box(side, across, up, seed)
    fold = np.clip(abs(wave(26, 3, 134) - .5) * 5, 0, 1)            # Valleys between the roots.
    ring = np.clip(abs(wave(5, 60, 135) + .10 * (middle - .5) - .5) * 5, 0, 1)     # Wrinkles across the trunk and the arms.
    small = np.clip(abs(wave(14, 170, 136) - .5) * 5, 0, 1)
    foot = np.clip((.42 - v + .12 * (large - .5)) / .16, 0, 1)
    crease = np.exp(-fold / .12) * foot + (np.exp(-ring / .10) * .8 + np.exp(-small / .15) * .4) * (1 - .8 * foot)
    colour = np.array([.400, .345, .265]) * (1 - foot) [..., None] + np.array([.480, .435, .360]) * foot[..., None]
    colour = colour * (1 + .30 * (large - .5) + .26 * (middle - .5) + .14 * (fine - .5) - .50 * np.clip(crease, 0, 1))[..., None]
    moss = np.clip((wave(16, 10, 137) + .3 * (middle - .5) - .60) * 5, 0, 1) * .55
    colour = colour * (1 - moss)[..., None] + np.array([.255, .265, .110]) * (.7 + .6 * fine)[..., None] * moss[..., None]
    ground = np.clip((.06 - v + .04 * (middle - .5)) / .04, 0, 1)
    colour = colour * (1 - .6 * ground)[..., None] + np.array([.250, .190, .080]) * .6 * ground[..., None]
    height = .030 * fold ** .6 * foot + (.014 * ring ** .6 + .005 * small ** .6) * (1 - .8 * foot) + .006 * middle + .001 * fine
    tile(folder, name, (4.5, 5.5), colour, height, .88 + .08 * (middle - .5), cavity=np.clip(1 - .6 * crease, .3, 1))


@material(1.6)
def oldbark(folder, name, side=2048):
    """The bark of the old trees around the ruins of the Grove. Deep furrows run along the wood, and lichen lies on the ridges."""
    large, middle, fine = noise(side, 3, 231), noise(side, 30, 232), noise(side, 480, 233)
    furrow = np.clip(abs(noise_box(side, 15, 2.2, 234) + .06 * (middle - .5) - .5) * 4.2, 0, 1)
    small = np.clip(abs(noise_box(side, 44, 7, 235) + .05 * (fine - .5) - .5) * 4.2, 0, 1)
    plate = np.clip(abs(noise_box(side, 9, 16, 236) - .5) * 6, 0, 1)          # Cracks across the ridges.
    deep = np.exp(-furrow / .16) + .45 * np.exp(-small / .16) + .35 * np.exp(-plate / .10)
    colour = np.array([.255, .205, .160]) * (1 + .30 * (large - .5) + .30 * (middle - .5) + .22 * (fine - .5) - .62 * np.clip(deep, 0, 1.2))[..., None]
    colour = colour + np.array([.085, .080, .070]) * (furrow * small)[..., None] * middle[..., None]
    lichen = np.clip((noise_box(side, 14, 12, 237) + .35 * (middle - .5) - .66) * 6, 0, 1) * furrow * .6
    colour = colour * (1 - lichen)[..., None] + np.array([.300, .305, .215]) * (.7 + .6 * fine)[..., None] * lichen[..., None]
    height = .020 * furrow ** .6 + .006 * small ** .6 + .004 * plate ** .5 + .003 * middle + .0008 * fine
    tile(folder, name, (1.6, 1.6), colour, height, .90 + .07 * (middle - .5), cavity=np.clip(1 - .75 * deep, .2, 1))


def noise_box(side, across, up, seed):
    """Soft noise from 0 to 1 with `across` spots along U and `up` spots along V."""
    f = np.fft.fftfreq(side) * side
    x = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(side, side))) * np.exp(-(f[:, None] / up) ** 2 - (f[None] / across) ** 2)).real
    return np.clip(.5 + x / (5 * x.std()), 0, 1)


@material(3.75)
def slabs(folder, name):
    """The grey ground of the terraces. Small stones are set in slabs with a dark joint, four to each side of the picture."""
    pebbles(folder, name, slab_m=.75, colour=(.420, .395, .350))


@material(2.0)
def trim(folder, name, side=1024):
    """Painted blue-grey metal."""
    large, middle, fine = noise(side, 4, 31), noise(side, 20, 32), noise(side, 300, 33)
    wipe = noise(side, 40, 34, stretch=7)
    shade = 1 + .16 * (large - .5) + .10 * (middle - .5) + .05 * (wipe - .5)
    tile(folder, name, (2, 2), np.array([.360, .395, .385]) * shade[..., None], .0002 * middle + .00003 * fine, .50 + .16 * (large - .5) + .16 * (wipe - .5), metal=.2)


@material(2.0)
def vent(folder, name, side=1024):
    """Dark metal inside the ceiling's openings and under the planters."""
    large, middle, fine = noise(side, 4, 41), noise(side, 20, 42), noise(side, 300, 43)
    shade = 1 + .20 * (large - .5) + .14 * (middle - .5)
    tile(folder, name, (2, 2), np.array([.235, .255, .245]) * shade[..., None], .0002 * middle + .00004 * fine, .60 + .2 * (large - .5), metal=.25)


@material(2.4)
def wood(folder, name, side=1024):
    """The red wood of the doors, the slats and the posts. The grain runs along V."""
    long = noise(side, 300, 51, stretch=1).copy()
    grain = np.fft.ifft2(np.fft.fft2(np.random.default_rng(52).normal(size=(side, side))) * np.exp(-((np.fft.fftfreq(side) * side)[None] / 170) ** 2 - ((np.fft.fftfreq(side) * side)[:, None] / 5) ** 2)).real
    grain = np.clip(.5 + grain / (5 * grain.std()), 0, 1)
    large, middle = noise(side, 3, 53), noise(side, 12, 54)
    shade = 1 + .26 * (grain - .5) + .20 * (large - .5) + .10 * (middle - .5) + .04 * (long - .5)
    tile(folder, name, (2.4, 2.4), np.array([.470, .185, .095]) * shade[..., None], .0005 * grain, .48 + .24 * (grain - .5) + .14 * (large - .5), cavity=.94 + .06 * grain)


@material(4.0)
def paving(folder, name, side=2048):
    """Pale square plates of 1 m. Each has a cut edge and a shallow square line inside, as in the original."""
    x, y = squares((4, 4), (side, side))
    number = (np.floor(x + 2).astype(int) + 4 * np.floor(y + 2).astype(int)) % 16
    rng = np.random.default_rng(61)
    tone, warm = rng.uniform(-1, 1, 16)[number], rng.uniform(-1, 1, 16)[number]
    px, py = (x + 2) % 1 - .5, (y + 2) % 1 - .5
    edge = slab(px, py, .492, .492, .012)
    line = np.exp(-(slab(px, py, .365, .365, .03) / .006) ** 2)
    gap = 1 - cover(edge, .004)
    large, middle, fine = noise(side, 5, 62), noise(side, 26, 63), noise(side, 420, 64)
    dirt = np.exp(-np.clip(-edge, 0, 1) / .035) * (.4 + .9 * middle)
    hole = pits(side, 500, 1.5, 4, 65)
    shade = 1 + .055 * tone + .10 * (large - .5) + .09 * (middle - .5) + .05 * (fine - .5) - .13 * dirt - .16 * line - .22 * hole
    colour = np.array([.565, .505, .405]) * shade[..., None] * np.stack([1 + .015 * warm, np.ones_like(warm), 1 - .025 * warm], -1)
    colour = colour * (1 - gap)[..., None] + np.array([.135, .125, .095]) * gap[..., None]
    height = -.007 * gap - .0022 * line + .0006 * middle + .00012 * fine - .0012 * hole - .003 * np.exp(-np.clip(-edge, 0, 1) / .006)
    tile(folder, name, (4, 4), colour, height, .60 + .14 * (middle - .5) + .10 * (large - .5) + .05 * tone + .25 * gap, cavity=1 - .55 * gap - .25 * line - .3 * hole)


@material(3.0)
def pebbles(folder, name, side=2048, slab_m=1.5, colour=(.400, .360, .290), count=96):
    """Small round stones set in mortar. Slabs of 1.5 m have a narrow joint between them."""
    rng = np.random.default_rng(71)
    n, cell = count, side / count
    at = (np.stack(np.meshgrid(np.arange(n), np.arange(n), indexing='ij'), -1) + .5 + rng.uniform(-.42, .42, (n, n, 2))) * cell
    size, tone, hue = rng.uniform(.75, 1.25, (n, n)), rng.uniform(-1, 1, (n, n)), rng.uniform(-1, 1, (n, n))
    yy, xx = np.mgrid[:side, :side] + .5
    row, column = (yy / cell).astype(int), (xx / cell).astype(int)
    best, second = np.full((side, side), 9.0), np.full((side, side), 9.0)
    owner = np.zeros((side, side), int)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            r, c = (row + i) % n, (column + j) % n
            dy = (yy - at[r, c, 0] + side / 2) % side - side / 2
            dx = (xx - at[r, c, 1] + side / 2) % side - side / 2
            d = np.hypot(dx, dy) / cell / size[r, c]
            near = d < best
            second = np.where(near, best, np.minimum(second, d))
            owner = np.where(near, r * n + c, owner)
            best = np.where(near, d, best)
    stone = np.clip((second - best) * 2.6, 0, 1)
    dome = np.sqrt(np.clip(1 - (1 - stone) ** 2, 0, 1))
    x, y = squares((3, 3), (side, side))
    joint = np.exp(-(np.minimum(abs((x + slab_m / 2) % slab_m - slab_m / 2), abs((y + slab_m / 2) % slab_m - slab_m / 2)) / .010) ** 4)
    large, middle = noise(side, 4, 72), noise(side, 18, 73)
    t, h = tone.reshape(-1)[owner], hue.reshape(-1)[owner]
    shade = 1 + .13 * t + .16 * (large - .5) + .14 * (middle - .5)
    colour = np.array(colour) * shade[..., None] * np.stack([1 + .05 * h, np.ones_like(h), 1 - .08 * h], -1)
    colour = colour * (.72 + .28 * dome)[..., None]
    colour = colour * (1 - .55 * joint)[..., None]
    height = .0045 * dome * (1 - joint) + .001 * middle
    tile(folder, name, (3, 3), colour, height, .78 - .16 * dome + .10 * (large - .5), cavity=.62 + .38 * dome)


@material(3.0)
def soil(folder, name, side=2048, tint=1.0):
    """Dark earth with straw, moss and small dead leaves. The grass grows out of it."""
    rng = np.random.default_rng(81)
    large, middle, fine = noise(side, 5, 82), noise(side, 30, 83), noise(side, 300, 84)
    colour = np.array([.250, .190, .095]) * (1 + .5 * (middle - .5) + .3 * (fine - .5))[..., None]
    moss = np.clip((large + .5 * middle - .82) * 4, 0, 1)
    colour = colour * (1 - moss)[..., None] + np.array([.215, .215, .085]) * (.8 + .5 * fine)[..., None] * moss[..., None]
    height = .006 * middle + .002 * fine + .003 * moss
    straw = [(.44, .34, .17), (.36, .26, .12), (.52, .42, .23), (.30, .20, .10)]
    for _ in range(5200):
        x, y, a, long = rng.uniform(0, side), rng.uniform(0, side), rng.uniform(0, np.pi), rng.uniform(14, 62)
        s = np.linspace(-long / 2, long / 2, int(long * 1.5))
        bend = rng.normal(0, .006) * s * s
        px, py = (x + s * np.cos(a) - bend * np.sin(a)).astype(int), (y + s * np.sin(a) + bend * np.cos(a)).astype(int)
        c = np.array(straw[rng.integers(4)]) * rng.uniform(.75, 1.15)
        for w in (0, 1):
            colour[(py + w) % side, px % side] = c * (1 - .25 * w)
            height[(py + w) % side, px % side] = .011 - .002 * w
    tile(folder, name, (3, 3), np.clip(colour * tint, 0, 1), height, .92 - .12 * moss, cavity=.75 + .25 * middle)


@material(3.0)
def moss(folder, name, side=1024):
    """Moss and old leaves over concrete, on the edges of the roofs."""
    large, middle, fine = noise(side, 5, 91), noise(side, 34, 92), noise(side, 300, 93)
    bare = np.clip((large + .4 * middle - .78) * 4, 0, 1)
    green = np.array([.235, .240, .105]) * (.75 + .5 * middle + .3 * (fine - .5))[..., None]
    stone = np.array([.40, .385, .33]) * (1 + .2 * (fine - .5))[..., None]
    tile(folder, name, (3, 3), green * (1 - bare)[..., None] + stone * bare[..., None], .012 * middle * (1 - bare) + .002 * fine, .92 - .08 * bare, cavity=.7 + .3 * middle)


@material(1.0)
def lamp(folder, name):
    """The frosted glass of the lamps in the planter."""
    from paint import lamp as glass
    glass(folder, name, (.80, .95, 1.0))


@material(3.0)
def lip(folder, name):
    """The matted dead grass on the upper edge of the clay walls. Long grass hangs from it."""
    soil(folder, name, 1024, tint=np.array([1.55, 1.50, 1.30]))


@material(3.0)
def meadow(folder, name):
    """The ground under the grass where the game does not draw the layers of the ground file."""
    soil(folder, name, 1024, tint=np.array([2.05, 2.15, 1.75]))


@material(4.0)
def house(folder, name):
    """The cool grey concrete of the estates' houses and of the bridges."""
    concrete(folder, name)
    from paint import read, tga
    picture = f'{folder}/{name}.tga'
    c = read(picture)[..., :3]
    grey = c.mean(-1, keepdims=True)
    tga(picture, np.clip((grey + .35 * (c - grey)) * np.array([.955, .955, .985]), 0, 1))


@material(4.0)
def tower(folder, name, side=2048):
    """The red plaster of the round towers. Thin joints divide it into plates of many sizes, and rain has streaked it."""
    large, middle, fine = noise(side, 4, 201), noise(side, 22, 202), noise(side, 500, 203)
    rng = np.random.default_rng(204)
    joint, tone = np.zeros((side, side)), np.zeros((side, side))

    def split(a, b, c, d, level):
        wide, high = c - a, d - b
        if level and max(wide, high) > 230 and rng.random() < .93:
            m = int(rng.uniform(.35, .65) * max(wide, high))
            for box in ((a, b, a + m, d), (a + m, b, c, d)) if wide > high else ((a, b, c, b + m), (a, b + m, c, d)):
                split(*box, level - 1)
            return
        tone[b:d, a:c] = rng.normal()
        joint[b:b + 3, a:c] = joint[b:d, a:a + 3] = rng.choice([1, 1, .45])
    split(0, 0, side, side, 7)
    run = np.repeat(noise(side, 80, 205).mean(0, keepdims=True), side, 0)
    run = np.clip(((run - run.min()) / np.ptp(run) - .5) * 2.4, 0, 1) * noise(side, 6, 206)
    hole = pits(side, 1100, 1.5, 5, 207)
    pale = np.clip((noise(side, 60, 208) + .4 * middle - .92) * 5, 0, 1)
    colour = np.array([.560, .335, .235]) * (1 + .20 * (large - .5) + .16 * (middle - .5) + .10 * (fine - .5) + .035 * tone - .30 * run - .3 * hole - .45 * joint)[..., None]
    colour = colour * (1 - .35 * pale)[..., None] + np.array([.55, .43, .35]) * (.35 * pale)[..., None]
    tile(folder, name, (4, 4), np.clip(colour, 0, 1), .0012 * middle + .0002 * fine + .0006 * tone - .0018 * hole - .0035 * joint, .80 + .14 * (middle - .5), cavity=1 - .5 * joint - .4 * hole)


@material(1.0)
def window(folder, name, side=1024):
    """The windows of the estates. Pale light comes through blinds with ten slats to a metre."""
    v = (np.arange(side) + .5) / side
    slat = (v * 10) % 1
    light = np.clip(np.minimum(slat, .62 - slat) / .10, 0, 1) * (slat < .62)
    soft = np.clip(1 - abs(slat - .3) / .5, 0, 1)
    glow = (.16 + .20 * soft + .64 * light)[:, None] * (1 + .16 * (noise(side, 4, 211) - .5) + .10 * (noise(side, 30, 212) - .5))
    picture = glow[..., None] * np.array([.62, .84, .80]) + (light[:, None, None] ** 2) * np.array([.16, .10, .10])
    from paint import tga
    tga(f'{folder}/{name}.tga', np.clip(picture, 0, 1))


@material(4.0)
def grove(folder, name):
    """The rough brown rock of the Grove."""
    block(folder, name)
    from paint import read, tga
    picture = f'{folder}/{name}.tga'
    tga(picture, np.clip(read(picture)[..., :3] * np.array([1.18, 1.02, .84]), 0, 1))


TILE.update(dan_tank=2.0, dan_tank_y=2.0, dan_tank_d=1.0, dan_tank_m=1.0)       # `works.py` paints these and the freighter.


def paint_all(folder):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(5) as pool:
        for job in [pool.submit(globals()[name[4:]], folder, name) for name in TILE if not name.startswith('dan_tank')]:
            job.result()
