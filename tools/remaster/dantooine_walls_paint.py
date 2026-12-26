"""Paint the materials of the Dantooine Enclave.

Every map is drawn from scratch. The layout follows the original textures,
because the walls keep their original texture coordinates. The average colour
of each original texture sets the tone. Joints, ribs, niches and louvres are
real shapes (`dantooine_walls.py`), so the maps hold only their dirt.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from dantooine_paint import SIDE, blur, cells, noise, smooth, write

SHAPE = (SIDE, SIDE)
# How much of the original's colour strength is kept.
STRENGTH = .80
# The grooves of the ribbed band, which `dantooine_walls.py` cuts.
RIBS = (.747, .706, .665, .624, .583, .542, .506)


def tone(art, name, top=0, bottom=1):
    """The average colour of a band of an original texture."""
    picture = np.asarray(Image.open(art / f'{name}.png').convert('RGB'), 'f4')
    band = picture[int(top * len(picture)):int(bottom * len(picture))].reshape(-1, 3).mean(0)
    return band.mean() + (band - band.mean()) * STRENGTH


def grid():
    """The original's coordinates of every texel, u to the right and v up."""
    at = (np.arange(SIDE, dtype='f4') + .5) / SIDE
    return np.broadcast_to(at[None], SHAPE), np.broadcast_to(1 - at[:, None], SHAPE)


def line(at, places, half, period=1.):
    """1 on each of `places`, falling to 0 at `half` away."""
    away = np.full(at.shape, 9., 'f4')
    for place in places:
        away = np.minimum(away, np.abs((at - place + period / 2) % period - period / 2))
    return 1 - smooth(half * .4, half, away)


def runs(rng, power=1.):
    """Rain streaks: long down the wall and narrow across it."""
    return smooth(.4, 2.2, noise(rng, SHAPE, 14, 1.35, (.08, 1.6))) * power * .6


def weathered(rng, base, warm=.10, pits=1.7):
    """Fine-grained stone: colour, height and roughness."""
    broad, mid = noise(rng, SHAPE, 3, 1.8), noise(rng, SHAPE, 14, 1.5)
    grain, fine = noise(rng, SHAPE, 110, .9), noise(rng, SHAPE, 420, .4)
    holes = smooth(pits, pits + .8, noise(rng, SHAPE, 95, 1.1))
    veins = 1 - smooth(0, .10, np.abs(noise(rng, SHAPE, 9, 1.7) + .15 * mid))
    veins *= smooth(.4, 1.5, noise(rng, SHAPE, 6, 1.8))
    light = 1 + .022 * broad + .028 * mid + .038 * grain + .035 * fine - .38 * holes - .16 * veins
    hue = np.array([.35, 0, -.55], 'f4') * (.3 * warm * (broad * .6 + mid * .4))[..., None]
    colour = np.asarray(base, 'f4') * light[..., None] * (1 + hue)
    height = .6 + .05 * mid + .022 * grain + .018 * fine - .30 * holes - .09 * veins
    return colour, height, .80 + .05 * mid * .5 + .08 * holes


def dirt(colour, amount, shade=(.40, .35, .30)):
    amount = np.clip(amount, 0, 1)[..., None]
    return colour * (1 - amount + amount * np.array(shade, 'f4'))


def trim(folder, art, rng):
    """Capstones in the top quarter and ribs in the second quarter."""
    u, v = grid()
    colour, height, rough = weathered(rng, (1, 1, 1))
    stone = np.floor(u * 4).astype(int) % 4
    tones = np.array([.93, 1.06, .98, 1.03], 'f4')[stone][..., None]
    # The sunlit original is paler and pinker than its texture's average.
    cap = tone(art, 'lda_trim01', 0, .24) * np.array([1.17, 1.13, 1.10], 'f4')
    rib = cap * .86
    split = smooth(.752, .756, v)[..., None]
    colour = colour * (cap * tones * split + rib * (1 - split))
    joint = line(u, (0, .25, .5, .75), .0045) * split[..., 0]
    near = line(u, (0, .25, .5, .75), .045) * split[..., 0]
    broad = noise(rng, SHAPE, 22, 1.5)
    # The edges of the stones are chipped, and dust lies in the ribs.
    chips = near * smooth(.7, 1.5, broad)
    colour = dirt(colour, .75 * joint + .16 * near * (1 + .5 * broad) + .24 * runs(rng))
    colour = colour * (1 + .16 * chips[..., None])
    foot = 1 - smooth(.50, .56, v)
    ribs = line(v, RIBS, .014)
    colour = dirt(colour, .85 * ribs + .30 * foot * (1 + .4 * broad))
    write(folder, 'dr_trim', colour, height - .35 * joint - .22 * chips, rough, 2.6, .012)


def terra(folder, art, rng):
    """Cast blocks with shallow panel lines."""
    u, v = grid()
    colour, height, rough = weathered(rng, tone(art, 'lda_wall01'), .08, 1.9)
    seams = np.maximum(line(v, (.02, .345), .0035), line(u, (.0, .5), .0035) * (v < .345))
    bolts = np.zeros(SHAPE, 'f4')
    for x in (.12, .25, .37, .62, .75, .87):
        bolts = np.maximum(bolts, 1 - smooth(.007, .010, np.hypot((u - x), (v - .075))))
    niches = np.zeros(SHAPE, 'f4')
    for left in (.16, .665):
        niches = np.maximum(niches, smooth(left - .012, left, u) * (1 - smooth(left + .175, left + .187, u))
                            * smooth(.42, .85, v) * (1 - smooth(.89, .90, v)))
    colour = dirt(colour, .30 * runs(rng) + .55 * seams + .10 * niches + .55 * niches * smooth(.80, .88, v) + .5 * bolts
                  + .16 * (1 - smooth(0, .16, v)))
    write(folder, 'dr_terra', colour, height - .45 * seams - .5 * bolts, rough, 1.3, .009)


def concrete(folder, art, rng, name='dr_concrete', metres=3., boards=1, tie=.013, source='lda_wall02', joint=1):
    """Board-marked concrete, with the round marks of the formwork ties.
    `joint` is how dark the dirt beside the joints is."""
    u, v = grid()
    base = tone(art, source) * np.array([1.04, 1.0, .97], 'f4')
    colour, height, rough = weathered(rng, base, .05, 2.0 if boards == 1 else 2.6)
    planks = 12 * boards
    plank = np.floor(v * planks).astype(int) % planks
    step = rng.uniform(-1, 1, planks).astype('f4')[plank]
    wood = noise(rng, SHAPE, 60, 1.2, (1.4, .06))
    colour = colour * (1 + .030 * step + .008 * wood)[..., None]
    height = height + .05 * step + .008 * wood
    lifts = line(v, np.arange(boards) / boards, .0035) if boards > 1 else np.zeros(SHAPE, 'f4')
    if boards > 1:
        lifts = np.maximum(lifts, line(u, np.arange(boards) / boards, .0022))
        panel = (np.floor(v * boards) * boards + np.floor(u * boards)).astype(int)
        colour = colour * rng.uniform(.93, 1.06, boards * boards).astype('f4')[panel][..., None]
    seat, tears = np.zeros(SHAPE, 'f4'), np.zeros(SHAPE, 'f4')
    for x in (.25, .75):
        for y in (.255, .755):
            du = ((u * boards) % 1 - x) / boards
            dv = ((v * boards) % 1 - y) / boards
            away = np.hypot(du, dv)
            seat = np.maximum(seat, 1 - smooth(tie * .75, tie, away))
            fall = np.clip(-dv / (.20 / boards), 0, 1)
            tears = np.maximum(tears, (dv < 0) * (1 - fall) ** 1.5 * (1 - smooth(tie * .4, tie * 1.4, np.abs(du))))
    edge = line(u, (0,), .035)
    streaks = runs(rng)
    colour = dirt(colour, .30 * streaks + .42 * tears + .80 * seat + .5 * lifts + .34 * joint * edge * (1 + .5 * streaks)
                  + .60 * joint * line(u, (0,), .006))
    write(folder, name, colour, height - .7 * seat - .4 * lifts, rough, metres, .014)


def concrete_far(folder, art, rng):
    """The towers and the dome stretch one tile over 14 metres, so theirs
    holds four panels by four."""
    concrete(folder, art, rng, 'dr_concrete2', 14., 4, .0035)


def wing(folder, art, rng):
    """Stained render on the long wings."""
    colour, height, rough = weathered(rng, tone(art, 'lda_unwal05') * 1.06, .10, 1.6)
    blotch = smooth(.3, 1.8, noise(rng, SHAPE, 7, 1.7))
    write(folder, 'dr_wing', dirt(colour, .10 * blotch + .22 * runs(rng)), height, rough, 2., .010)


def panel(folder, art, rng):
    """The pale panels beside the doors."""
    u, v = grid()
    colour, height, rough = weathered(rng, tone(art, 'lza_wall04') * 1.05, .06, 2.2)
    seams = np.maximum(line(v, (.0, .34, .68), .003), line(u, (.0, .5), .003))
    colour = dirt(colour, .5 * seams + .25 * runs(rng))
    write(folder, 'dr_panel', colour, height - .4 * seams, rough - .15, 3.3, .008)


def pave(folder, art, rng, name='dr_pave', spread=1.):
    """Slabs of washed pebbles, four by four, each in a narrow stone frame.
    `spread` is how much the stones differ from each other."""
    u, v = grid()
    warp = (.16 * noise(rng, SHAPE, 60, 1.7), .16 * noise(rng, SHAPE, 60, 1.7))
    a, b, stone = cells(rng, SHAPE, 92, warp)
    edge = b - a
    dome = np.sqrt(np.clip(smooth(.02, .50, edge), 0, 1))
    grain = noise(rng, SHAPE, 200, .8)
    bright = rng.uniform(.97 - .35 * spread, .97 + .35 * spread, stone.max() + 1).astype('f4')[stone]
    hue = spread * rng.uniform(-1, 1, stone.max() + 1).astype('f4')[stone][..., None]
    stones = (np.array([1, .97, .90], 'f4') + hue * np.array([.10, .01, -.09], 'f4')) \
        * (bright * (.30 + .75 * dome) * (1 + .05 * grain))[..., None]
    slab = (np.floor(u * 4) * 4 + np.floor(v * 4)).astype(int)
    stones = stones * rng.uniform(.99 - .11 * spread, .99 + .11 * spread, 16).astype('f4')[slab][..., None]
    frame = np.maximum(line(u * 4, (0,), .024), line(v * 4, (0,), .024))
    joint = np.maximum(line(u * 4, (0,), .010), line(v * 4, (0,), .010))
    border = np.array([.92, .86, .77], 'f4') * (1 + .10 * grain)[..., None]
    colour = stones * (1 - frame[..., None]) + border * frame[..., None]
    height = (.25 + .55 * dome) * (1 - frame) + .72 * frame
    worn = noise(rng, SHAPE, 5, 1.8)
    colour = dirt(colour, .8 * joint + .20 * spread ** 2 * smooth(.2, 1.8, worn))
    colour *= tone(art, 'lda_flr01') / colour.reshape(-1, 3).mean(0) * 1.12
    write(folder, name, colour, height - .5 * joint, .96 - .06 * dome * (1 - frame), 3.8, .016)


def tile(folder, art, rng, name='dr_tile'):
    """Cut stone slabs, four by four, each with a sunk field."""
    u, v = grid()
    colour, height, rough = weathered(rng, tone(art, 'lda_flr02'), .07, 1.9)
    slab = (np.floor(u * 4) * 4 + np.floor(v * 4)).astype(int)
    colour = colour * rng.uniform(.90, 1.09, 16).astype('f4')[slab][..., None]
    joint = np.maximum(line(u * 4, (0,), .014), line(v * 4, (0,), .014))
    out = np.maximum(np.abs((u * 4) % 1 - .5), np.abs((v * 4) % 1 - .5))
    step = 1 - smooth(.008, .022, np.abs(out - .365))
    worn = smooth(.1, 1.7, noise(rng, SHAPE, 6, 1.7))
    colour = dirt(colour, .75 * joint + .30 * step + .12 * worn)
    write(folder, name, colour, height - .4 * joint, rough - .10, 3.7, .008)


def slats(folder, art, rng):
    """Painted metal louvres, six to a tile."""
    u, v = grid()
    grain, broad = noise(rng, SHAPE, 90, 1.0, (1, .1)), noise(rng, SHAPE, 8, 1.7)
    base = tone(art, 'lda_grate01') * 1.45
    rust = smooth(.8, 1.9, broad + .3 * grain)[..., None]
    colour = base * (1 + .05 * grain + .06 * broad)[..., None]
    colour = colour * (1 - .5 * rust) + np.array([98, 66, 46], 'f4') * .5 * rust
    t = (v * 6) % 1
    colour = dirt(colour, .7 * smooth(.62, .80, t) + .28 * runs(rng))
    write(folder, 'dr_slats', colour, .5 + .03 * grain - .05 * rust[..., 0], .55 + .25 * rust[..., 0], 2.5, .008)


def slab(folder, art, rng):
    """Dry-laid blocks on the four old posts."""
    colour, height, rough = weathered(rng, tone(art, 'lda_stone02'), .12, 1.6)
    u, v = grid()
    v = v + .004 * noise(rng, SHAPE, 9, 1.8)
    course = np.floor(v * 6).astype(int) % 6
    shift = u * 3 + np.array([0, .45, .15, .6, .3, .75], 'f4')[course]
    gap = np.maximum(line(v * 6, (0,), .05), line(shift, (0,), .028))
    colour = colour * rng.uniform(.84, 1.12, 18).astype('f4')[course * 3 + np.floor(shift).astype(int) % 3][..., None]
    write(folder, 'dr_slab', dirt(colour, .7 * gap + .2 * runs(rng)), height - .6 * gap, rough, 1.4, .016)


def ivy(folder, art, rng):
    """Leaves on hanging runners: closed at the top and thin at the foot."""
    picture = Image.open(art / 'lda_ivy01.png').convert('RGBA')
    texels = np.asarray(picture, 'f4').reshape(-1, 4)
    base = texels[texels[:, 3] > 128][:, :3].mean(0)
    size = (SIDE, SIDE)
    colour, height, cover = Image.new('RGB', size), Image.new('L', size), Image.new('L', size)
    pens = [ImageDraw.Draw(image) for image in (colour, height, cover)]
    outline = np.array([(0, -.12), (.28, -.42), (.55, -.10), (.38, .18), (.30, .30), (0, 1), (-.30, .30), (-.38, .18),
                        (-.55, -.10), (-.28, -.42)])

    def polygon(points, shade, level):
        for dx in (-SIDE, 0, SIDE):
            moved = [(x + dx, y) for x, y in points]
            for pen, fill in zip(pens, (tuple(int(c) for c in np.clip(shade, 0, 255)), int(level), 255)):
                pen.polygon(moved, fill=fill)
    leaves = []
    for _ in range(330):
        x, y = rng.uniform(0, SIDE), -20.
        reach = SIDE * (.18 + .80 * rng.beta(1.5, 1.6))
        while y < reach:
            leaves.append((x + rng.normal(0, 26), y, 1 - .35 * y / reach))
            x, y = x + rng.normal(0, 5), y + rng.uniform(9, 20)
    # Lower leaves lie under the upper ones, in two passes of depth.
    leaves = [leaves[i] for i in np.argsort([rng.uniform(0, 1) for _ in leaves])]
    for index, (x, y, full) in enumerate(leaves):
        deep = index / len(leaves)
        turn = rng.normal(0, .65)
        long = rng.uniform(17, 34) * full
        turned = outline @ np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]]) * long + (x, y)
        shade = base * rng.uniform(.70, 1.25) * (.45 + .80 * deep) * (1 + rng.normal(0, .06, 3))
        if rng.uniform() < .05:
            shade = shade * (1.5, 1.05, .8)
        level = 40 + 190 * deep
        polygon(turned, shade, level)
        middle = np.array([(0, -.12), (.05, 0), (0, .9), (-.05, 0)]) \
            @ np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]]) * long + (x, y)
        polygon(middle, shade * 1.22, max(level - 14, 0))
    seen = np.asarray(cover)
    pixels = np.asarray(colour, 'f4')
    full = seen > 0
    # The hidden texels carry the average, so that no dark rim shows far away.
    pixels = np.where(full[..., None], pixels, pixels[full].mean(0))
    write(folder, 'dr_ivy', pixels, blur(np.asarray(height, 'f4') / 255, 1.2), np.full(SHAPE, .72, 'f4'), 4.4, .05)
    Image.fromarray(np.dstack([np.rint(np.clip(pixels, 0, 255)).astype('u1'), seen])).save(folder / 'dr_ivy.tga')


PAINTS = (trim, terra, concrete, concrete_far, wing, panel, pave, tile, slats, slab, ivy)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('art', type=Path, help='the original textures as PNG files')
    parser.add_argument('out', type=Path)
    parser.add_argument('--only', choices=[paint.__name__ for paint in PAINTS])
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for index, paint in enumerate(PAINTS):
        if args.only in (None, paint.__name__):
            paint(args.out, args.art, np.random.default_rng(1500 + index))
            print('painted', paint.__name__, flush=True)


if __name__ == '__main__':
    main()
