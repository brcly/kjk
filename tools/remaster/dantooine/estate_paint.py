"""Paints the materials of the inside of the Sandral estate.

    estate_paint.py <folder> [names]

The colours come from the original: red wood, grey concrete, blue-grey metal, pale plates in a floor of small stones, and grey blankets.
Only the sheets for the crates, the pipes and the floor follow the layout of the original's pictures. Their lines are drawn new.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
import materials  # noqa: E402
from materials import blur, pits  # noqa: E402
from paint import noise, read, squares, tga, tile  # noqa: E402


def streaks(side, seed, fine, long):
    """Noise that is drawn out along V."""
    f = np.fft.fftfreq(side) * side
    x = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(side, side))) * np.exp(-(f[None] / fine) ** 2 - (f[:, None] / long) ** 2)).real
    return np.clip(.5 + x / (5 * x.std()), 0, 1)


def wood(folder, name='est_wood', side=2048, colour=(.520, .305, .170), rough=.52):
    """Oiled red-brown wood. The grain runs along V. Broad years, fine pores and a little wear."""
    grain, years, pore = streaks(side, 501, 240, 5), streaks(side, 502, 34, 2.2), streaks(side, 503, 620, 26)
    large, middle = noise(side, 3, 504), noise(side, 14, 505)
    pore = np.clip((pore - .66) * 5, 0, 1)
    shade = 1 + .16 * (grain - .5) + .16 * (years - .5) + .14 * (large - .5) + .08 * (middle - .5) - .18 * pore
    warm = np.stack([np.ones_like(years), 1 + .16 * (years - .5), 1 + .22 * (years - .5)], -1)
    tile(folder, name, (2.4, 2.4), np.asarray(colour) * shade[..., None] * warm, .00035 * grain - .0005 * pore, rough + .16 * (grain - .5) + .14 * (large - .5) + .12 * pore, cavity=1 - .25 * pore)


def slat(folder, name='est_slat'):
    """The boards between the frames. They are lighter than the frames, as in the original."""
    wood(folder, name, 2048, (.570, .375, .215), .56)


def gap(folder, name='est_gap'):
    """The dark board behind the slats."""
    wood(folder, name, 512, (.060, .034, .026), .80)


def rug(folder, name='est_rug', side=1024):
    """A woven mat of red-brown fibre."""
    x = np.arange(side) / side * 2 * np.pi * 120
    weave = (np.sin(x)[None] * np.sin(x)[:, None] * .5 + .5)
    large, fine = noise(side, 4, 511), noise(side, 300, 512)
    tile(folder, name, (1.5, 1.5), np.array([.460, .250, .135]) * (1 + .22 * (weave - .5) + .22 * (large - .5) + .18 * (fine - .5))[..., None], .0012 * weave, .93)


def metal(folder, name='est_metal', side=1024):
    """Painted blue-grey metal, rubbed by hands and tools."""
    large, middle, fine, wipe = noise(side, 4, 521), noise(side, 20, 522), noise(side, 300, 523), noise(side, 40, 524, stretch=7)
    scratch = np.clip((streaks(side, 525, 420, 9) - .78) * 6, 0, 1) * np.clip((noise(side, 7, 526) - .45) * 4, 0, 1)
    shade = 1 + .18 * (large - .5) + .10 * (middle - .5) + .07 * (wipe - .5)
    colour = np.array([.315, .380, .405]) * shade[..., None] + .10 * scratch[..., None]
    tile(folder, name, (2, 2), colour, .0002 * middle + .00003 * fine - .0001 * scratch, .47 + .18 * (large - .5) + .18 * (wipe - .5) - .10 * scratch, metal=.35)


def concrete(folder, name='est_concrete'):
    """The grey concrete of the walls, the ceilings and the posts."""
    materials.concrete(folder, name, 2048, (.520, .525, .495))


def plaster(folder, name='est_plaster', side=2048):
    """Pale plaster, rubbed on by hand."""
    large, middle, fine = noise(side, 4, 531), noise(side, 30, 532), noise(side, 260, 533)
    sweep = noise(side, 60, 534, stretch=3)
    high = .0011 * sweep + .0008 * middle + .0002 * fine
    tile(folder, name, (4, 4), np.array([.680, .660, .600]) * (1 + .10 * (large - .5) + .08 * (middle - .5) + .06 * (sweep - .5))[..., None], high, .86 + .08 * (middle - .5))


def panel(folder, name='est_panel'):
    """Concrete panels with the four holes of their mould, as grey as the walls beside them."""
    materials.panel(folder, name, 2048)
    picture = f'{folder}/{name}.tga'
    tga(picture, np.clip(read(picture)[..., :3] * np.array([1.05, 1.08, 1.06]), 0, 1))


def tiles(folder, name='est_tiles', side=4096):
    """Sixteen pale plates to a picture. Each has a raised field inside a brown border, and a joint round it."""
    x, y = squares((4.2, 4.2), (side, side))
    u, v = (x / 4.2 * 4 + 2), (y / 4.2 * 4 + 2)
    which = (np.floor(u).astype(int) % 4) * 4 + np.floor(v).astype(int) % 4
    d = np.maximum(abs(u % 1 - .5), abs(v % 1 - .5)) * 1.05                  # Metres from the middle of a plate. The edge is at .525.
    rng = np.random.default_rng(541)
    tone, warm = rng.uniform(-1, 1, 16)[which], rng.uniform(-1, 1, 16)[which]
    large, middle, fine = noise(side, 5, 542), noise(side, 34, 543), noise(side, 800, 544)
    field, joint = np.clip((.388 - d) / .010, 0, 1), np.clip((d - .517) / .003, 0, 1)
    edge = np.exp(-((d - .386) / .010) ** 2)
    pit = pits(side, 1500, 2, 6, 545)
    worn = np.clip((middle + .6 * large - .92) * 4, 0, 1)
    dirt = np.exp(-np.clip(.517 - d, 0, 1) / .04) * (.3 + .9 * middle)
    pale, brown = np.array([.660, .620, .530]), np.array([.570, .530, .445])
    colour = brown + (pale - brown) * (field * .80 + .20)[..., None]
    shade = 1 + .05 * tone + .11 * (large - .5) + .10 * (middle - .5) + .06 * (fine - .5) - .16 * dirt - .20 * pit - .10 * edge
    colour = colour * shade[..., None] * np.stack([1 + .02 * warm, np.ones_like(warm), 1 - .03 * warm], -1)
    colour = colour * (1 - joint)[..., None] + np.array([.300, .275, .225]) * joint[..., None]
    high = .0045 * field - .007 * joint + .0005 * middle + .0001 * fine - .0010 * pit - .0004 * worn
    tile(folder, name, (4.2, 4.2), colour, high, .60 - .07 * worn + .12 * (middle - .5) + .05 * tone + .25 * joint, cavity=1 - .55 * joint - .2 * edge - .3 * pit)


def pebble(folder, name='est_pebble'):
    """Slabs of small river stones, sixteen to a picture."""
    materials.pebbles(folder, name, 4096, .75, (.440, .412, .350), 128)
    picture = f'{folder}/{name}.tga'                          # The joints between the slabs stay quiet.
    c = read(picture)[..., :3]
    x = (np.arange(len(c)) + .5) / len(c) * 4 % 1
    x = np.minimum(x, 1 - x)
    near = np.exp(-(x / .009) ** 4)
    line = np.maximum(near[None], near[:, None])[..., None]
    tga(picture, np.clip(c * (1 + .75 * line), 0, 1))


def cloth(folder, name='est_cloth', side=1024, colour=(.480, .478, .462)):
    """A woven blanket."""
    x = np.arange(side) / side * 2 * np.pi * 160
    weave = np.sin(x[None] + x[:, None]) * .5 + .5
    large, fine = noise(side, 5, 551), noise(side, 330, 552)
    tile(folder, name, (1.2, 1.2), np.asarray(colour) * (1 + .12 * (weave - .5) + .12 * (large - .5) + .16 * (fine - .5))[..., None], .0005 * weave + .0003 * fine, .90)


def linen(folder, name='est_linen'):
    """The sheet and the pillows."""
    cloth(folder, name, 1024, (.720, .705, .660))


def lamp(folder, name='est_lamp', side=512):
    """White frosted glass. It shines evenly and a little warm."""
    light = .93 + .05 * (noise(side, 5, 561) - .5)
    white = np.clip(light[..., None] * np.array([1.06, 1.04, .99]), 0, 1)
    tga(f'{folder}/{name}.tga', white)
    tga(f'{folder}/{name}_e.tga', white)


def stone(folder, name='est_stone', side=2048, cells=15):
    """Rough grey-brown blocks of many sizes, cut to fit one another without mortar. The picture covers 3 metres."""
    from scipy.ndimage import distance_transform_edt
    rng = np.random.default_rng(601)
    plan, count = -np.ones((cells, cells), int), 0
    for w, h in [(3, 3)] * 9 + [(3, 2)] * 16 + [(2, 3)] * 16 + [(2, 2)] * 60 + [(2, 1)] * 40 + [(1, 2)] * 40:      # Large blocks first. Small ones fill the gaps.
        for _ in range(40):
            i, j = (rng.integers(0, cells) + np.arange(h)) % cells, (rng.integers(0, cells) + np.arange(w)) % cells
            if (plan[np.ix_(i, j)] < 0).all():
                plan[np.ix_(i, j)] = count
                count += 1
                break
    for i, j in zip(*np.where(plan < 0)):                       # A single cell joins the block beside it.
        plan[i, j] = plan[i, (j + 1) % cells] if plan[i, (j + 1) % cells] >= 0 else plan[i, j - 1]
    x = np.arange(side) / side * cells
    X, Y = np.meshgrid(x, x)
    X, Y = X + .55 * (noise(side, 5, 602) - .5) + .10 * (noise(side, 40, 603) - .5), Y + .55 * (noise(side, 5, 604) - .5) + .10 * (noise(side, 40, 605) - .5)
    block = plan[np.floor(Y).astype(int) % cells, np.floor(X).astype(int) % cells]
    line = (block != np.roll(block, 1, 0)) | (block != np.roll(block, 1, 1))
    wide = np.pad(line, 64, mode='wrap')
    d = distance_transform_edt(~wide)[64:-64, 64:-64] * 3 / side                # Metres to the nearest joint.
    tone, warm = rng.uniform(-1, 1, count)[block], rng.uniform(-1, 1, count)[block]
    large, middle, fine = noise(side, 6, 606), noise(side, 50, 607), noise(side, 280, 608)
    edge = 1 - np.exp(-(d / .012) ** 2)
    shade = (1 + .13 * tone + .14 * (large - .5) + .20 * (middle - .5) + .14 * (fine - .5)) * (.62 + .38 * (1 - np.exp(-d / .006)))
    colour = np.array([.455, .415, .355]) * shade[..., None] * np.stack([1 + .03 * warm, np.ones_like(warm), 1 - .04 * warm], -1)
    tile(folder, name, (3, 3), colour, .010 * edge + .003 * tone * edge + .0045 * middle + .0010 * fine, .88 + .08 * (middle - .5), cavity=.45 + .55 * edge)


def black(folder, name='est_black'):
    """The inside of the walls, where no light comes."""
    tga(f'{folder}/{name}.tga', np.zeros((16, 16, 3)))


def root(folder, name='est_root', side=512):
    """The moss and the dry stalks from which the ivy hangs."""
    large, middle, fine = noise(side, 5, 591), noise(side, 40, 592), noise(side, 160, 593)
    colour = np.array([.150, .150, .070]) * (1 + .5 * (large - .5) + .7 * (middle - .5) + .7 * (fine - .5))[..., None]
    tile(folder, name, (1.5, 1.5), colour, .008 * middle + .004 * fine, .95, cavity=.5 + .5 * middle)


def boxes(side, seed, count, low, high):
    """Random boxes with level sides, as (left, top, right, foot)."""
    rng = np.random.default_rng(seed)
    at, size = rng.uniform(0, 1, (count, 2)), rng.uniform(low, high, (count, 2))
    return [(int(x * side), int(y * side), int((x + w) * side), int((y + h) * side)) for (x, y), (w, h) in zip(at, size)]


def pipes(folder, name='est_pipes', side=1024):
    """Machines behind the walls: a dark post on the left, and rows of level pipes with sleeves beside it. V runs over two repeats."""
    y = (np.arange(side) + .5) / side
    u = (np.arange(side) + .5) / side
    U, V = np.meshgrid(u, y)
    rng = np.random.default_rng(571)
    high, pale, dark = np.zeros((side, side)), np.zeros((side, side)), np.ones((side, side))
    at = 0.
    while at < 1:
        r = rng.choice([.012, .018, .030, .042])
        if at + 2 * r > 1:
            break
        d = (V - at - r) / r
        on = abs(d) < 1
        round_ = np.sqrt(np.clip(1 - d ** 2, 0, 1))
        high = np.where(on, round_ * r * .9, high)
        pale = np.where(on, rng.uniform(.5, 1.) * np.ones_like(d), pale)
        for _ in range(rng.integers(2, 5)):                     # Sleeves and clamps.
            x, w = rng.uniform(.25, .95), rng.uniform(.015, .07)
            s = on & (abs(U - x) < w)
            high = np.where(s, round_ * r * .9 + .006, high)
            pale = np.where(s, rng.uniform(.35, 1.2), pale)
        at += 2 * r + rng.choice([.004, .010, .022])
    post = np.clip((.20 - U) / .004, 0, 1)
    ridge = .5 + .5 * np.cos(U * 2 * np.pi * 15)
    high = high * (1 - post) + post * (.040 + .008 * ridge)
    large, fine = noise(side, 6, 572), noise(side, 200, 573)
    base = np.array([.235, .245, .245]) * (.35 + .75 * pale)[..., None]
    colour = (base * (1 - post)[..., None] + np.array([.105, .120, .125]) * post[..., None]) * (1 + .25 * (large - .5) + .12 * (fine - .5))[..., None]
    deep = np.clip(high / .02, 0, 1)
    tile(folder, name, (1, 1), colour * (.25 + .75 * deep)[..., None], high * .5, .48 + .2 * (large - .5), metal=.45, cavity=.3 + .7 * deep)


def crate(folder, name='est_crate', side=1024):
    """The cream plates of the crates. A dark ribbed edge is on the left and a yellow band beside it, as on the original."""
    u = (np.arange(side) + .5) / side
    U, V = np.meshgrid(u, u)
    large, middle, fine = noise(side, 5, 581), noise(side, 24, 582), noise(side, 300, 583)
    line, tone = np.zeros((side, side)), np.zeros((side, side))
    rng = np.random.default_rng(584)
    for a, b, c, d in boxes(side, 585, 26, .05, .34):            # Plates with fine joints.
        a, c = max(a, int(.42 * side)), min(c, side - 1)
        d = min(d, side - 1)
        if c - a < 30 or d - b < 30:
            continue
        tone[b:d, a:c] += rng.uniform(-.5, .5)
        line[b:b + 3, a:c] = line[d - 3:d, a:c] = 1
        line[b:d, a:a + 3] = line[b:d, c - 3:c] = 1
    edge, band = U < .205, (U > .27) & (U < .385)
    patch = (abs(U - .775) < .095) & (abs(V - .52) < .06)
    chip = np.clip((noise(side, 70, 586) + .5 * middle - 1.02) * 7, 0, 1)
    colour = np.where((band | patch)[..., None], np.array([.560, .385, .140]), np.where(edge[..., None], np.array([.200, .215, .215]), np.array([.660, .645, .580])))
    colour = colour * (1 + .05 * tone + .16 * (large - .5) + .10 * (middle - .5) + .05 * (fine - .5) - .55 * line)[..., None]
    colour = colour * (1 - chip)[..., None] + np.array([.20, .19, .17]) * chip[..., None]
    rib = (.5 + .5 * np.cos(U * 2 * np.pi * 24)) * edge
    tile(folder, name, (1, 1), colour, -.0020 * blur(line, 1) + .003 * blur(rib, 1) + .0004 * tone - .0006 * chip, .56 + .16 * (middle - .5) + .12 * chip, cavity=1 - .5 * line)


JOBS = dict(est_wood=wood, est_slat=slat, est_stone=stone, est_gap=gap, est_rug=rug, est_metal=metal, est_concrete=concrete, est_plaster=plaster, est_panel=panel, est_tiles=tiles, est_pebble=pebble, est_cloth=cloth, est_linen=linen, est_lamp=lamp, est_black=black, est_root=root, est_pipes=pipes, est_crate=crate)


def job(name, folder):
    JOBS[name](folder)
    return name


if __name__ == '__main__':
    to, names = sys.argv[1], sys.argv[2:] or list(JOBS)
    with ProcessPoolExecutor(3) as pool:
        print(*pool.map(job, names, [to] * len(names)))
