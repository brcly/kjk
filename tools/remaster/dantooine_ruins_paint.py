"""Paint the stone of the Rakatan ruins on Dantooine (`danm15`).

The original's two trim textures hold bands of mouldings, niches and carved
figures. Every band keeps its place here, because the walls, the columns and
the beams all take their pieces from it. The carvings are drawn from scratch
as heights in metres, which the builder also presses into the geometry.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from dantooine_paint import SIDE, blur, match, noise, smooth, write
from dantooine_cave_paint import facets
from dantooine_speeders_paint import mix

SHAPE = (SIDE, SIDE)
# The width in metres that one tile of each texture covers.
METRES = dict(ru_trim1=4.6, ru_trim2=4.3, ru_panel=1.78, ru_stone=3.9, ru_floor=3.9, ru_slab=3.9,
              ru_door=3.2, ru_idol=2.6, ru_console=1.9, ru_banner=1.3, ru_map=1.5, ru_earth=2.4)


def places(columns=1, shift=0.):
    """Across from -.5 to .5 in each of `columns`, and down from 0 to 1."""
    y, x = np.indices(SHAPE, dtype='f4')
    across = ((x + .5) / SIDE - shift) * columns
    return across - np.floor(across) - .5, (y + .5) / SIDE, np.floor(across).astype(int) % columns


def box(x, y, wide, tall, edge):
    """1 inside a box, 0 outside, with a slope of `edge`."""
    return smooth(0, 1, np.clip((np.minimum(wide - np.abs(x), tall - np.abs(y))) / edge + .5, 0, 1))


def dome(x, y, wide, tall, power=.5):
    """A rounded lump, 1 at its middle."""
    return np.clip(1 - (x / wide) ** 2 - (y / tall) ** 2, 0, None) ** power


def roll(down, top, foot):
    """A round moulding between two lines."""
    middle, half = (top + foot) / 2, (foot - top) / 2
    return np.clip(1 - ((down - middle) / half) ** 2, 0, None) ** .5


def inside(down, top, foot, edge=.0015):
    return smooth(top - edge, top + edge, down) * (1 - smooth(foot - edge, foot + edge, down))


def joints(rng, down, top, foot, at, wide=.0022):
    """The joints between the blocks of one course."""
    x = (np.indices(SHAPE, dtype='f4')[1] + .5) / SIDE
    wander = .0016 * noise(rng, SHAPE, 14, 1.5)
    near = np.min([np.abs((x + wander - a + .5) % 1 - .5) for a in at], 0)
    return (1 - smooth(wide * .4, wide * 1.8, near)) * inside(down, top, foot)


def head(x, y):
    """A Rakatan face in a square from -1 to 1: a tall skull that narrows to
    the top, an eye on a short stalk at each side, and a wide mouth."""
    skull = dome(x, y + .12, .46 * np.clip(.78 + .34 * y, .3, 1.1), .92)
    ridge = .16 * np.exp(-(x / .06) ** 2) * (y < .15) * (skull > .1)
    eyes = dome(np.abs(x) - .62, y - .02, .25, .20)
    lids = -.30 * np.exp(-((y - .02) / .035) ** 2) * (np.hypot(np.abs(x) - .62, y - .02) < .19)
    mouth = -.40 * np.exp(-((y - .50 - .10 * x * x) / .045) ** 2) * (np.abs(x) < .34)
    chin = .7 * dome(x, y - .66, .50, .28)
    return np.maximum(np.maximum(skull, .85 * eyes), chin) + ridge + lids + mouth


def glyph(x, y, kind):
    """One carved sign of straight strokes in a square from -1 to 1."""
    ring = box(x, y, .86, .86, .10) - box(x, y, .60, .60, .10)
    bars = np.max([box(x - dx, y - dy, w, t, .10) for dx, dy, w, t in (
        ((0, 0, .16, .60), (0, -.1, .50, .14)), ((-.25, 0, .13, .50), (.25, 0, .13, .50)),
        ((0, -.25, .50, .13), (0, .25, .24, .13)), ((0, 0, .30, .30),))[kind % 4]], 0)
    return np.maximum(ring, bars)


def worn(rng, height, metres, chips=.010, soft=1.6):
    """Age: rounded edges, broken corners, pits and a rough grain."""
    texel = metres / SIDE
    broad, crumbs, grain = noise(rng, SHAPE, 6, 1.8), noise(rng, SHAPE, 40, 1.5), noise(rng, SHAPE, 200, 1.1)
    height = blur(height.astype('f4'), soft)
    proud = np.clip((height - blur(height, .03 / texel)) / .012, 0, 1)
    broken = smooth(.7, 1.7, noise(rng, SHAPE, 26, 1.6) + .5 * broad)
    flakes, _ = facets(rng, SHAPE, 48, [.2 * crumbs, .2 * broad])
    height = height - proud * broken * (chips + .010 * np.clip(-flakes, 0, 1))
    pits = smooth(1.5, 2.3, noise(rng, SHAPE, 110, 1.3))
    return height + .0016 * crumbs + .0007 * grain - .004 * pits + .003 * broad, broad, crumbs, grain, broken


def stone(folder, rng, name, height, stain=0., tone=(112, 102, 92), layers=.5, chips=.010, runs=1., shine=0.):
    """Weathered grey-brown stone over a relief in metres."""
    metres = METRES[name]
    np.save(folder / f'{name}_h.npy', blur(height.astype('f4'), 4.)[::4, ::4].astype('f4'))
    height, broad, crumbs, grain, broken = worn(rng, height, metres, chips)
    texel = metres / SIDE
    # Smooth materials show less grain.
    calm = np.clip(1 - 2 * shine, .2, 1)
    beds = noise(rng, SHAPE, 5, 1.6, (6., .5))
    hollow = np.clip((height - blur(height, .07 / texel)) / .035, -1, 1)
    small = np.clip((height - blur(height, .012 / texel)) / .006, -1, 1)
    warm, cool = np.array([116, 105, 94], 'f4'), np.array([103, 100, 99], 'f4')
    colour = mix(np.broadcast_to(warm, SHAPE + (3,)), cool, smooth(-2.2, 2.2, broad + .5 * beds + .5 * crumbs) * calm + .5 * (1 - calm))
    colour = colour * (1 + .10 * layers * beds + .06 * calm * crumbs + .035 * calm * grain + .20 * small + .22 * hollow + .10 * broken * np.clip(small, 0, 1))[..., None]
    # Dust lies in the hollows, and soot and damp run down in dark streaks.
    dust = np.clip(-hollow, 0, 1) * smooth(-.8, 1., crumbs + broad)
    colour = mix(colour, np.array([92, 82, 70], 'f4'), .40 * dust)
    streaks = runs * smooth(-.2, 2.4, blur(noise(rng, SHAPE, 8, 1.7, (.5, 2.2)), 5.) + .3 * broad + .12 * grain)
    colour = colour * (1 - .30 * streaks)[..., None]
    if np.any(stain):
        colour = mix(colour, np.array([44, 44, 50], 'f4'), np.clip(stain * (.78 + .16 * crumbs), 0, .92))
    cavity = np.clip(.92 + .80 * np.minimum(hollow, 0) + .16 * small, .12, 1)
    rough = np.clip(.80 - .16 * streaks + .05 * crumbs - .10 * np.asarray(stain) - shine, .2, 1)
    write(folder, name, match(colour, tone), height, rough, metres, 1., cavity)


def trim1(folder, rng):
    """Niches, four rolls, a dark course and a row of rounded blocks."""
    x, y, _ = places(12, -.001)
    height = np.zeros(SHAPE, 'f4')
    height -= .02 * inside(y, .074, .206)
    frame, hole = box(x, (y - .140) * 12, .40, .74, .05), box(x, (y - .143) * 12, .27, .58, .10)
    height += (.045 * frame - .17 * hole + .05 * box(x, (y - .143) * 12, .10, .40, .06)) * inside(y, .074, .206)
    lines = (.236, .298, .361, .427, .490)
    height -= .03 * inside(y, .232, .500)
    for top, foot in zip(lines, lines[1:]):
        height += .10 * roll(y, top + .003, foot - .004) - .05 * inside(y, foot - .004, foot + .003)
    height += .05 * roll(y, .498, .616) ** .5 * inside(y, .500, .614) - .05 * joints(rng, y, .503, .612, (.105, .345, .53, .81))
    height += (.02 + .07 * np.clip(np.sin(np.clip((y - .616) / .130, 0, 1) * np.pi), 0, 1) ** 1.5) * inside(y, .616, .746) - .04 * joints(rng, y, .616, .744, (.13, .36, .62, .87))
    height += .08 * roll(y, .752, .822) - .04 * inside(y, .820, .829)
    height += .11 * roll(y, .826, .965) ** .7 - .06 * joints(rng, y, .828, .963, (.002, .252, .502, .752), .003)
    stain = inside(y, .500, .748, .012)
    stone(folder, rng, 'ru_trim1', height, .9 * stain)


def trim2(folder, rng):
    """A frieze, bolsters, panels with totems and two rows of brackets."""
    height = np.zeros(SHAPE, 'f4')
    # The frieze: Rakatan heads and round shields in turn.
    x, y, n = places(8)
    band, u, v = inside(y, .045, .147), x * 2, (y - .096) / .046
    far = np.hypot(u, v)
    shield = .75 * dome(u, v, .84, .84, .35) - .35 * np.exp(-((far - .56) / .07) ** 2) + .45 * dome(u, v, .26, .26)
    height += band * (-.10 + .13 * np.where(n % 2, shield, head(u / .92, v / .98)))
    x, y, _ = places(24)
    height += inside(y, .147, .186) * (-.05 + .07 * box(x, (y - .167) * 24, .32, .40, .10))
    for top, foot, high in ((.190, .218, .04), (.222, .252, .06), (.256, .300, .05)):
        height += high * roll(y, top, foot) - .02 * inside(y, foot - .001, foot + .004)
    # The bolsters: two cushions held apart by short posts.
    x, y, _ = places(4)
    band, u, v = inside(y, .303, .462), x * 2, y
    cap = box(u, (v - .318) * 8, .97, .12, .04)
    upper = box(u, (v - .366) * 8, .92, .20, .06) * (.8 + .2 * roll(v, .338, .394))
    posts = np.max([box(u - d, (v - .402) * 8, .10, .16, .05) for d in (-.52, 0, .52)], 0)
    lower = dome(u, (v - .433) / .031, 1.02, 1., .35)
    height += band * (-.16 + np.max([.17 * cap, .20 * upper, .14 * posts, .24 * lower], 0))
    height += .02 * inside(y, .466, .492) + .035 * roll(y, .496, .530)
    # The panels: a deep frame, and in it a totem of two heads and signs.
    band, u, v = inside(y, .537, .718), x / .42, (y - .628) / .088
    niche = box(u, v, 1.02, .98, .05)
    totem = .10 * box(u, v, .46, .96, .05)
    for middle, kind in ((-.66, None), (-.16, 0), (.26, 1), (.70, None)):
        a, b = u / .36, (v - middle) / .24
        sign = head(a, b) if kind is None else .7 * glyph(a, b, kind)
        totem = totem + .055 * sign * box(a, b, 1.2, 1.0, .1)
    for side in (-1, 1):
        for step in range(6):
            totem = totem + .035 * glyph((u - side * .74) / .17, (v + .80 - step * .32) / .14, step + (side > 0)) * box(u - side * .74, v + .80 - step * .32, .19, .15, .03)
    height += band * (niche * (-.15 + totem))
    height += .05 * roll(y, .721, .757)
    # The brackets: two rows of carved blocks over a dark gap.
    height -= .02 * inside(y, .762, .998)
    x, y, n = places(6)
    for middle, half, shift in ((.810, .045, 0), (.936, .050, .5)):
        u, v = ((x + .5 + shift) % 1 - .5) * 2, (y - middle) / half
        block = .16 * box(u, v, .84, .92, .08) - .05 * box(u, v, .62, .66, .08) + .07 * head(u / .60, v / .72) * box(u, v, .58, .62, .05)
        height += inside(y, middle - half, middle + half) * (block - .12)
    height -= .15 * inside(y, .857, .884)
    stone(folder, rng, 'ru_trim2', height, .65 * inside(y, .762, .998, .01))


def coffer(x, y):
    """One coffer in a square from 0 to 1: deep holes round a totem."""
    height = -.05 * box(x - .5, y - .5, .42, .44, .02)
    for dx in (.25, .75):
        for dy in (.24, .74):
            height -= .13 * box(x - dx, y - dy, .115, .075, .02)
        height += .03 * box(x - dx, y - .49, .10, .10, .02) * (.4 + glyph((x - dx) / .10, (y - .49) / .10, 3))
    height += .05 * box(x - .5, y - .5, .10, .43, .02)
    for middle, kind in ((.24, None), (.44, 0), (.62, 2), (.80, None)):
        a, b = (x - .5) / .10, (y - middle) / .09
        height += .030 * (head(a, b) if kind is None else .7 * glyph(a, b, kind)) * box(a, b, 1.2, 1., .1)
    return height


def panel(folder, rng):
    """The upper walls' coffers, four to a tile."""
    y, x = np.indices(SHAPE, dtype='f4')
    stone(folder, rng, 'ru_panel', coffer((x + .5) / SIDE * 2 % 1, (y + .5) / SIDE * 2 % 1), tone=(104, 92, 80))


def square():
    y, x = np.indices(SHAPE, dtype='f4')
    return (x + .5) / SIDE, (y + .5) / SIDE


def drawn(shapes, wide=0):
    """1 inside the given outlines, or along them when `wide` is a width."""
    picture = Image.new('L', (SIDE, SIDE))
    pen = ImageDraw.Draw(picture)
    for shape in shapes:
        points = [(float(x) * SIDE, float(y) * SIDE) for x, y in shape]
        if wide:
            pen.line(points, fill=255, width=int(wide * SIDE), joint='curve')
        else:
            pen.polygon(points, fill=255)
    return blur(np.asarray(picture).astype('f4') / 255, 1.5)


def door(folder, rng):
    """Upright bars with square holes, signs and long rounded ribs."""
    x, y = square()
    height = np.zeros(SHAPE, 'f4')
    holes = lambda c, rows: sum(-.055 * box(x - c, y - r, .026, .017, .006) + .018 * (box(x - c, y - r, .040, .030, .005) - box(x - c, y - r, .028, .019, .005)) for r in rows)
    rib = lambda c, top, foot: .040 * np.clip(1 - ((x - c) / .040) ** 2, 0, None) ** .5 * inside(y, top, foot, .004)
    for column, c in enumerate((.085, .236, .375, .527)):
        height += -.022 * box(x - c, y - .505, .052, .425, .006) + holes(c, (.125, .375, .650, .890)) + rib(c, .408, .618)
        for block in (.250, .770):
            for step, kind in ((-.062, None), (0., column + (block > .5)), (.062, None)):
                a, b = (x - c) / .036, (y - block - step) / .030
                height += .024 * (head(a, b) if kind is None else .8 * glyph(a, b, kind)) * box(a, b, 1.1, 1., .1)
    c = .678
    height += -.022 * box(x - c, y - .27, .056, .165, .006) - .022 * box(x - c, y - .755, .056, .165, .006)
    height += holes(c, (.125, .375, .650, .890)) + rib(c, .160, .345) + rib(c, .682, .860)
    # The boss in the middle of the door.
    for half, high in ((.066, .020), (.048, -.026), (.034, .030)):
        height += high * box(x - c, y - .5, half, half * .95, .006)
    height += -.050 * box(x - c, y - .5, .020, .018, .006)
    height += -.022 * box(x - .872, y - .5, .042, .48, .006)
    for row in range(8):
        height += .024 * box(x - .872, y - (row + .5) / 8, .040, .012, .005)
    stone(folder, rng, 'ru_door', height, tone=(168, 166, 178), layers=.25, runs=.6, shine=.22, chips=.006)


def idol(folder, rng):
    """The standing stones: rough blocks, and a strip of three coffers."""
    x, y = square()
    strip = smooth(.655, .662, x)
    broad = noise(rng, SHAPE, 5, 2.)
    plain_ = .012 * broad + .004 * noise(rng, SHAPE, 14, 2.)
    for row in range(3):
        plain_ = plain_ - .020 * joints(rng, y, row / 3, (row + 1) / 3, ((.12, .47), (.30, .62), (.08, .40))[row])
    plain_ = plain_ - .020 * (1 - smooth(.0015, .005, np.abs((y * 3 + .5) % 1 - .5) / 3))
    height = plain_ * (1 - strip) + coffer(np.clip((x - .665) / .325, 0, 1), y * 3 % 1) * strip
    stone(folder, rng, 'ru_idol', height, tone=(146, 132, 116), layers=.2, runs=.6, shine=.12, chips=.006)


def console(folder, rng):
    """The computers: old bronze plates with seams, rivets and slits."""
    x, y = square()
    height = .004 * noise(rng, SHAPE, 5, 2.)
    height -= .012 * np.exp(-((x - .43) / .003) ** 2) + .012 * np.exp(-((x - .365) / .003) ** 2)
    for row in (.0, .25, .50, .75):
        height -= .010 * np.exp(-(((y - row + .5) % 1 - .5) / .003) ** 2)
        height += .006 * (box(x - .175, y - row - .125, .150, .108, .006) - box(x - .175, y - row - .125, .132, .092, .006)) * (x < .36)
        for column in (.45, .71, .97):
            for side in (.035, .215):
                height += .007 * dome(x - column, y - row - side, .010, .010)
    for step in range(6):
        height -= .012 * box(x - .645 - step * .033, y - .5, .006, .062, .004)
    height += .008 * (box(x - .727, y - .5, .125, .090, .006) - box(x - .727, y - .5, .115, .080, .006))
    stone(folder, rng, 'ru_console', height, tone=(130, 102, 78), layers=.15, runs=.7, shine=.30, chips=.003)


def banner(folder, rng):
    """The Rakatan sign on old cloth, and the bars of the frame."""
    x, y = square()
    upper = [(.180, .100), (.220, .100), (.206, .200), (.234, .300), (.190, .385), (.080, .385), (.140, .270), (.170, .180)]
    lower = [(.070, .455), (.155, .455), (.230, .660), (.212, .780), (.230, .905), (.195, .905), (.150, .720)]
    mirror = lambda shape: [(.487 - a, b) for a, b in shape]
    sign = drawn([upper, mirror(upper), lower, mirror(lower)])
    # A bare line runs round the oval in the middle.
    far = ((x - .2435) / .066) ** 2 + ((y - .43) / .120) ** 2
    sign = sign * smooth(1.35, 1.50, far)
    for a, b, wide, tall in ((.2435, .43, .066, .120), (.140, .42, .033, .022), (.347, .42, .033, .022)):
        sign = np.maximum(sign, smooth(0, .10, 1 - ((x - a) / wide) ** 2 - ((y - b) / tall) ** 2))
    threads = np.sin(x * 2 * np.pi * 420) * np.cos(y * 2 * np.pi * 210)
    broad, crumbs, grain = noise(rng, SHAPE, 5, 1.8), noise(rng, SHAPE, 40, 1.4), noise(rng, SHAPE, 200, 1.1)
    height = .0005 * threads + .004 * broad + .0006 * crumbs
    faded = np.clip(sign * (.86 + .14 * crumbs) - .25 * smooth(.6, 1.8, crumbs + .5 * broad), 0, 1)
    colour = mix(np.broadcast_to(np.array([238, 218, 180], 'f4'), SHAPE + (3,)), np.array([50, 52, 28], 'f4'), faded)
    dirt = smooth(-.6, 1.8, broad + .5 * crumbs) * .35 + .35 * smooth(.62, 1., y) + .25 * smooth(.12, 0, y)
    colour = colour * (1 - .7 * dirt + .05 * threads + .04 * grain)[..., None]
    rough = np.full(SHAPE, .92, 'f4')
    # The frame's bars run up the picture.
    bar = smooth(.566, .568, x)
    ridges = .008 * np.abs(np.sin((x - .57) / .43 * np.pi * 5)) ** .6 + .0008 * crumbs
    for step in range(9):
        ridges = ridges - .010 * box(x - .955, y - (step + .5) / 9, .014, .035, .004)
    metal = np.array([168, 152, 130], 'f4') * (1 + .08 * crumbs + .05 * grain + .10 * broad)[..., None] * (.55 + 60 * np.clip(ridges, 0, .008))[..., None]
    height, colour = height * (1 - bar) + ridges * bar, mix(colour, metal, bar)
    write(folder, 'ru_banner', colour, height, np.clip(rough * (1 - bar) + .48 * bar + .05 * crumbs, .2, 1), METRES['ru_banner'], 1.)
    np.save(folder / 'ru_banner_h.npy', (blur((height * bar).astype('f4'), 4.))[::4, ::4])


def star_map(folder, rng):
    """The Star Map's blue-grey metal, with its lines cut into it."""
    x, y = square()
    height = .003 * noise(rng, SHAPE, 5, 2.)
    plates = drawn([[(.28, .16), (.345, .16), (.345, .50), (.31, .55), (.08, .61)]])
    height += .010 * plates
    lines = drawn([[(.04, .03), (.17, .09), (.15, .16), (.175, .23), (.05, .32), (.02, .20), (.04, .03)],
                   [(.33, .03), (.05, .60), (.36, .56), (.395, .50), (.40, .03)], [(.805, .03), (.805, .74)], [(.61, .035), (.99, .035)],
                   [(.795, .74), (.60, .88)], [(.795, .74), (1., .88)]], .010)
    lines = np.maximum(lines, np.exp(-((np.hypot((x - .795) / .085, (y - .74) / .12) - 1) / .07) ** 2))
    height -= .010 * lines
    for top, foot in ((.66, .75), (.79, .95)):
        for grow, high in ((0, .008), (.018, -.012)):
            height += high * box(x - .148, y - (top + foot) / 2, .065 - grow, (foot - top) / 2 - grow, .006)
    height -= .012 * box(x - .457, y - .28, .026, .27, .005) + .010 * box(x - .56, y - .5, .036, .5, .005)
    for step in range(13):
        height += .012 * glyph((x - .457) / .020, (y - .035 - step * .041) / .017, step) * box(x - .457, y - .035 - step * .041, .021, .018, .003)
    stone(folder, rng, 'ru_map', height, tone=(104, 111, 128), layers=.1, runs=.4, shine=.42, chips=.003)


def earth(folder, rng):
    """Dark dry earth with small stones."""
    cracks, _ = facets(rng, SHAPE, 16, [.3 * noise(rng, SHAPE, 9, 1.7) for _ in range(2)])
    grit, _ = facets(rng, SHAPE, 70, [.2 * noise(rng, SHAPE, 30, 1.5) for _ in range(2)])
    height = .018 * cracks + .010 * np.clip(grit, -.5, .5) + .012 * noise(rng, SHAPE, 6, 1.8)
    stone(folder, rng, 'ru_earth', height, tone=(66, 56, 47), layers=.1, runs=.3)


def plain(folder, rng):
    """The columns and the plain walls: bedded stone in large blocks."""
    x, y, _ = places()
    beds = blur(noise(rng, SHAPE, 6, 1.7, (4., .7)), 2.)
    height = .0045 * beds + .02 * noise(rng, SHAPE, 4, 2.2)
    for row in range(4):
        top = row / 4
        height -= .022 * joints(rng, y, top, top + .25, ((row * .37) % 1, (row * .37 + .52) % 1), .0016)
    wander = .0016 * noise(rng, SHAPE, 9, 1.8)
    height -= .022 * (1 - smooth(.0006, .003, np.abs((y * 4 + 4 * wander + .5) % 1 - .5) / 4))
    stone(folder, rng, 'ru_stone', height, layers=.45, tone=(116, 106, 96))


def paving(folder, rng, name, tone):
    """Large flags that interlock at right angles, as the original's do."""
    size = 24
    owner = -np.ones((size, size), int)
    count = 0
    for wide, tall in [(6, 6), (6, 5), (5, 6), (5, 4), (4, 5), (4, 4), (4, 3), (3, 4), (3, 3), (3, 2), (2, 3), (2, 2), (2, 1), (1, 2), (1, 1)]:
        for _ in range(60 if wide * tall > 8 else 500):
            r, c = rng.integers(size, size=2)
            rows, columns = (r + np.arange(tall)) % size, (c + np.arange(wide)) % size
            if (owner[np.ix_(rows, columns)] < 0).all() and (wide * tall < 16 or count < 14):
                owner[np.ix_(rows, columns)] = count
                count += 1
    for r, c in np.argwhere(owner < 0):
        owner[r, c] = owner[r, (c + 1) % size] if owner[r, (c + 1) % size] >= 0 else owner[(r + 1) % size, c]
    y, x = np.indices(SHAPE, dtype='f4')
    bend = [.045 * noise(rng, SHAPE, 9, 2.) + .008 * noise(rng, SHAPE, 40, 1.6) for _ in range(2)]
    pick = lambda dy, dx: owner[np.floor((y + .5) / SIDE * size + bend[0] + dy).astype(int) % size, np.floor((x + .5) / SIDE * size + bend[1] + dx).astype(int) % size]
    mine = pick(0, 0)
    gap = np.zeros(SHAPE, 'f4')
    for angle in np.arange(16) * np.pi / 8:
        for reach in (.035, .065):
            gap += pick(reach * np.sin(angle), reach * np.cos(angle)) != mine
    gap = blur(np.clip(gap / 9, 0, 1).astype('f4'), 2.)
    lift = rng.uniform(-.008, .008, count + 1)
    height = lift[mine].astype('f4') - .045 * gap + .010 * noise(rng, SHAPE, 5, 2.) + .004 * noise(rng, SHAPE, 22, 1.7)
    # Some flags are cracked.
    crack, _ = facets(rng, SHAPE, 7, bend, sides=5)
    line = np.exp(-(np.abs(blur(crack, 1.) - blur(crack, 5.)) / .012) ** 2)
    height -= .004 * (1 - line) * (rng.random(count + 1) < .35)[mine]
    stone(folder, rng, name, height, tone=tuple(tone), layers=.15, chips=.006, runs=.25)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--only', nargs='*', default=[])
    args = parser.parse_args()
    todo = dict(trim1=lambda r: trim1(args.out, r), trim2=lambda r: trim2(args.out, r), panel=lambda r: panel(args.out, r),
                stone=lambda r: plain(args.out, r), floor=lambda r: paving(args.out, r, 'ru_floor', (108, 98, 91)),
                slab=lambda r: paving(args.out, r, 'ru_slab', (104, 99, 84)), door=lambda r: door(args.out, r), idol=lambda r: idol(args.out, r),
                console=lambda r: console(args.out, r), banner=lambda r: banner(args.out, r), map=lambda r: star_map(args.out, r),
                earth=lambda r: earth(args.out, r))
    for index, (name, paint) in enumerate(todo.items()):
        if not args.only or name in args.only:
            paint(np.random.default_rng(1600 + index))
    print('painted the ruins')


if __name__ == '__main__':
    main()
