"""Paints the rock, the floor and the crystals of the Crystal Cave.

    cave_paint.py <folder of the paints> <mod folder>

The colours follow the original's pictures. Its rock is brown with patches of blue-grey, its floor is dark cracked mud,
and its crystals are pale, with a strong colour only at the edges and in the light that they throw on the rock.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import near  # noqa: E402
import paint  # noqa: E402

WIDE = 2048
mix = lambda a, b, t: a * (1 - t[..., None]) + b * t[..., None]
colour = lambda *c: np.array(c, float)
ramp = lambda x, low, high: np.clip((x - low) / (high - low), 0, 1)


def save(folder, name, metres, tint, height, rough):
    """A picture with its height in alpha, and a second one with the slope, the roughness and the open sky. `tint` is sRGB, `height` in metres."""
    side = len(height)
    step = metres / side
    x = -(np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * step)
    y = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * step)
    long = np.sqrt(x ** 2 + y ** 2 + 1)
    ways = ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))
    around = sum(np.roll(height, (int(a * r), int(b * r)), (0, 1)) for r in (6, 18, 44) for a, b in ways) / 24
    open_ = np.clip(1 - np.maximum(around - height, 0) / .018, .2, 1)
    level = np.clip((height - height.min()) / np.ptp(height), 0, 1)
    out = lambda path, *parts: Image.fromarray((np.clip(np.dstack(parts), 0, 1) * 255 + .5).astype(np.uint8)).save(path, compress_level=4)
    out(folder / f'{name}.png', tint * (.62 + .38 * open_[..., None]), level)
    out(folder / f'{name}_pbr.png', x / long / 2 + .5, y / long / 2 + .5, rough * np.ones_like(height), open_)


def rock(folder, paints):
    """Broken rock in flat layers, 3 metres to a repeat. Each broken face has a height and a shade of its own."""
    f = lambda a, b, seed: near.field(a, b, seed, WIDE)
    bend = [(f(4, 4, k) - .5) * .7 + (f(26, 26, k + 5) - .5) * .07 for k in (1, 2)]
    edge, number = near.cells(WIDE, 6, 3, bend)
    edge2, number2 = near.cells(WIDE, 17, 4, [b * 1.6 for b in bend])
    rng = np.random.default_rng(5)
    high, high2, tone = rng.uniform(0, 1, 36)[number], rng.uniform(0, 1, 289)[number2], rng.uniform(0, 1, 36)[number]
    broad, middle, fine, grit = f(7, 5, 6), f(34, 24, 7), f(130, 110, 8), f(520, 520, 9)
    layer = .6 * np.clip(abs(f(15, 2, 10) - .5) * 5, 0, 1) + .4 * np.clip(abs(f(38, 5, 18) - .5) * 5, 0, 1)      # Thin layers show as lines along the rock.
    crack = np.exp(-(edge / .016) ** 2) * ramp(f(5, 5, 11), .60, .80)
    thin = np.exp(-(edge2 / .035) ** 2) * ramp(f(7, 7, 12), .68, .84)
    pit = ramp(f(90, 90, 13), .70, .82)
    height = .050 * broad + .034 * high + .016 * high2 + .012 * middle + .004 * fine + .0012 * grit + .022 * layer - .022 * crack - .010 * thin - .004 * pit
    height = height + .010 * ramp(edge, 0, .25)
    brown, pale, slate = colour(.43, .345, .255), colour(.60, .50, .375), colour(.335, .365, .40)
    tint = mix(brown, pale, ramp(.55 * middle + .45 * tone + .25 * (fine - .5), .42, .86))
    tint = mix(tint, slate, .55 * ramp(.6 * f(5, 9, 14) + .4 * f(26, 30, 15), .52, .66))
    tint = mix(tint, colour(.50, .33, .19), .45 * ramp(f(9, 6, 16), .60, .78))          # Iron has stained it.
    shade = 1 + .38 * (fine - .5) + .28 * (grit - .5) + .34 * (layer - .5) + .16 * (high2 - .5) - .45 * crack - .22 * thin - .22 * pit
    rough = .80 - .22 * ramp(f(6, 6, 17), .5, .75) + .10 * (fine - .5)
    save(folder, 'cave_rock', 3.0, tint * shade[..., None], height, rough)
    paint.tile(paints, 'cav_rock', (3.0, 3.0), (tint * shade[..., None])[::4, ::4], height[::4, ::4], rough[::4, ::4])      # Traced light and older settings show this one.


def boulder(folder):
    """The large shapes of the rock, 14 metres to a repeat. It only makes the rock lighter and darker."""
    f = lambda a, b, seed: near.field(a, b, seed, WIDE)
    bend = [(f(4, 4, k) - .5) * .9 for k in (31, 32)]
    edge, number = near.cells(WIDE, 7, 33, bend)
    tone = np.random.default_rng(34).uniform(0, 1, 49)[number]
    run = ramp(f(2, 60, 35), .55, .75) * ramp(f(5, 9, 36), .45, .65)     # Water has left dark streaks below the cracks.
    chalk = ramp(f(3, 40, 37), .62, .78) * ramp(f(6, 7, 38), .50, .68)   # It has left pale lime in other places.
    shade = .5 + .16 * (tone - .5) + .22 * (f(6, 5, 39) - .5) + .20 * (f(30, 22, 40) - .5) - .17 * run + .20 * chalk - .05 * np.exp(-(edge / .03) ** 2)
    height = .20 * f(6, 5, 39) + .10 * tone + .05 * f(24, 18, 41) - .02 * np.exp(-(edge / .04) ** 2)
    save(folder, 'cave_large', 14.0, np.repeat(shade[..., None], 3, 2), height, .5)


def floor(folder):
    """Dark mud that dried and split, with grit and small stones in it."""
    f = lambda a, b, seed: near.field(a, b, seed, WIDE)
    bend = [(f(8, 8, k) - .5) * .8 + (f(50, 50, k + 7) - .5) * .25 for k in (51, 52)]
    edge, number = near.cells(WIDE, 15, 53, bend)
    edge2, _ = near.cells(WIDE, 41, 54, [b * 2.5 for b in bend])
    dry = ramp(f(4, 4, 55), .40, .62)                                    # Cracks run only where the mud dried.
    crack = np.exp(-(edge / .050) ** 2) * dry
    small = np.exp(-(edge2 / .07) ** 2) * dry * ramp(f(6, 6, 56), .45, .6)
    stone_, which = near.cells(WIDE, 46, 57)
    rng = np.random.default_rng(58)
    there = (rng.uniform(0, 1, 46 * 46) < .16)[which] * ramp(stone_, .15, .40)
    fine, grit, broad = f(130, 130, 59), f(560, 560, 60), f(6, 6, 61)
    curl = ramp(edge, .05, .30) * (1 - ramp(edge, .30, .75)) * dry
    height = .020 * broad + .004 * curl + .004 * fine + .0016 * grit + .010 * there - .012 * crack - .005 * small + .006 * f(26, 26, 62)
    tint = mix(colour(.235, .215, .195), colour(.335, .300, .255), ramp(broad + .3 * (f(30, 30, 63) - .5), .35, .7))
    tint = mix(tint, mix(colour(.30, .31, .32), colour(.45, .39, .31), rng.uniform(0, 1, 46 * 46)[which]), there)
    shade = 1 + .34 * (fine - .5) + .34 * (grit - .5) - .55 * crack - .35 * small + .12 * curl
    wet = ramp(f(5, 5, 64) - .25 * dry, .38, .55)
    paint.tile(folder, 'cav_floor', (3.0, 3.0), tint * shade[..., None] * (1 - .25 * wet[..., None]), height, .86 - .42 * wet * (1 - there), cavity=1 - .6 * crack)


# Of each crystal: the colour of its depth, its pale body, and the other colour that plays in it. The original's are pale like mother-of-pearl.
SKINS = dict(cav_blue=((.10, .38, .44), (.66, .88, .86), (.82, .86, .62)), cav_green=((.20, .50, .12), (.78, .90, .56), (.90, .92, .56)),
             cav_red=((.52, .17, .10), (.94, .74, .56), (.92, .84, .56)), cav_yellow=((.46, .45, .06), (.92, .92, .52), (.72, .90, .58)),
             cav_violet=((.42, .18, .44), (.92, .80, .88), (.94, .87, .70)))


def crystals(folder):
    """The inside of the crystals shows through their skin: clouds at the foot, clear depths, and healed cracks that catch the light.

    The left half of a picture is for faces that look dark and deep, and the right half for faces that catch the light. So each face of
    a crystal stands out from the next one, as in the original."""
    size = 1024
    v = ((np.arange(size) + .5) / size)[:, None]
    across = (np.arange(size) + .5) / size
    bright = (ramp(across, .47, .53) * (1 - ramp(across, .97, 1.)) + 0)[None]
    for number, (name, (deep, pale, other)) in enumerate(SKINS.items()):
        s = 100 + 20 * number
        f = lambda a, b, k: near.field(a, b, s + k, size)
        cloud = ramp(f(9, 9, 2) * .6 + f(34, 34, 3) * .28 + f(110, 110, 12) * .12, .40, .68)
        bend = [(f(4, 4, k) - .5) * .5 for k in (13, 14)]
        edge, piece = near.cells(size, 5, s + 15, bend)
        plane = np.random.default_rng(s).uniform(0, 1, 25)[piece]                  # Inner faces, each with a tone of its own.
        sheet = np.exp(-(edge / .012) ** 2) * ramp(f(6, 6, 6), .46, .60)
        fleck = ramp(f(330, 330, 7), .90, .98) * ramp(f(7, 7, 16), .5, .7)
        milk = np.clip(1.05 - v * 2.9, 0, 1) * (.35 + .65 * cloud)
        light = .05 + .30 * bright + .24 * (plane - .4) * (.5 + bright) + .26 * (cloud - .3) * (.5 + bright) + .26 * milk + .22 * ramp(v, .55, 1) * (.4 + .6 * bright) + .30 * sheet
        light = np.clip(light, .015, 1)
        tint = mix(colour(*deep), colour(*pale), np.clip(light * 2.1, 0, 1))
        tint = mix(tint, colour(*other), .60 * ramp(f(5, 6, 8) * .7 + plane * .3, .48, .66) * np.clip(light * 2, 0, 1))
        play = .5 + .5 * np.cos(2 * np.pi * (1.6 * f(4, 5, 17) + .8 * plane + .5 * f(16, 16, 18))[..., None] + np.array([0, 2.1, 4.2]))     # Mother-of-pearl. Thin layers inside split the light into pink, green and blue.
        tint = tint * (1 - .30 * ramp(f(5, 5, 19), .40, .62)[..., None] * np.clip(light * 2.5, 0, 1)[..., None] * (1 - play))
        foot = ramp(v, 0, .08) * np.ones_like(cloud)
        glow = tint ** 2.2 * (light[..., None] * 1.05 + .45 * fleck[..., None]) * (.30 + .70 * foot[..., None])
        height = .0008 * f(170, 5, 9) + .0004 * f(300, 40, 10)                     # Fine growth lines cross the sides.
        rough = .06 + .14 * ramp(f(12, 12, 11), .58, .75) + .50 * (1 - foot)
        paint.tile(folder, name, (1.1, 1.1), tint * (.30 + .30 * milk[..., None]), height, rough, coat=.9 * foot)
        paint.tga(f'{folder}/{name}_e.tga', np.clip(glow, 0, 1) ** (1 / 2.2))
        paint.tga(f'{folder}/{name}_h.tga', np.repeat(np.clip(.18 + .5 * (1 - foot) + .25 * sheet, 0, .5)[..., None], 3, -1))


if __name__ == '__main__':
    paints, to = Path(sys.argv[1]), Path(sys.argv[2]) / 'surface/cave'
    to.mkdir(parents=True, exist_ok=True)
    rock(to, paints), boulder(to), floor(paints), crystals(paints)
