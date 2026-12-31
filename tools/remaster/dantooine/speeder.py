"""The two landspeeders on the grassland, the benches and the paint for them.

    speeder.py <folder of exported models> <mod folder> <paint folder>

The outline, the colours and the place of every large part come from the original models `plc_lndspdr1` and `plc_lndspdr2`.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from paint import metal, noise, tga, tile  # noqa: E402
from vehicle import Kit, between, corners, line  # noqa: E402

METAL, BLACK, SEAT, GLASS, DASH, HOT = 'dan_spd_metal', 'dan_spd_black', 'dan_spd_seat', 'dan_spd_glass', 'dan_spd_dash', 'dan_spd_hot'
COLOUR = dict(red=(.60, .185, .095), tan=(.66, .425, .225), brown=(.43, .34, .25), teal=(.13, .22, .24), grey=(.36, .37, .39),
              blue=(.285, .375, .455), navy=(.17, .235, .315), rust=(.50, .31, .175), orange=(.60, .235, .115), green=(.42, .47, .43), moss=(.27, .34, .295), white=(.70, .70, .66))


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def painter(paint, u, v, wide, long, n):
    """Old enamel. It chips at the edges of a panel, fades in the sun, and collects dust in its corners."""
    large, middle, small, fine, streak, _ = n
    edge = np.minimum(np.minimum(u, wide - u), np.minimum(v, long - v))
    colour = np.ones(u.shape + (3,)) * COLOUR[paint['kind']]
    height = np.zeros(u.shape)
    for a, b, c, d, kind in paint.get('patch', ()):                      # Fields in another colour, with a masked edge.
        inside = np.minimum(np.minimum(u - a, b - u), np.minimum(v - c, d - v)) + .010 * (small - .5)
        colour = np.where((inside > 0)[..., None], COLOUR[kind], colour)
        edge = np.minimum(edge, abs(inside) + .012)
    for shape, kind in paint.get('fields', ()):
        inside = shape(u, v) + .008 * (small - .5)
        colour = np.where((inside > 0)[..., None], COLOUR[kind], colour)
        edge = np.minimum(edge, abs(inside) + .008)
    groove = np.zeros(u.shape)
    for axis, at, low, high in paint.get('lines', ()):                  # Joints between plates.
        x, y = (u, v) if axis == 'u' else (v, u)
        near = np.where((y > low) & (y < high), abs(x - at), 1)
        groove = np.maximum(groove, 1 - smooth(near / .005))
        edge = np.minimum(edge, near + .004)
    step = paint.get('rivets')
    dot = np.zeros(u.shape)
    if step:
        for x, y, w in ((u, v, wide), (v, u, long)):
            far = np.minimum(x, w - x) - .030
            dot = np.maximum(dot, 1 - smooth((np.hypot(far, (y + step / 2) % step - step / 2) - .0035) / .0025))
    wear = paint.get('wear', 1.0)
    chip = smooth((np.exp(-edge / .012) * 1.0 + .55 * small + .55 * middle + .25 * fine - 1.42 + .16 * wear) * 9)
    scratch = smooth((streak + .5 * middle - 1.22 + .05 * wear) * 9) * .55
    bare = np.clip(chip + scratch, 0, 1)
    rim = np.clip(smooth((np.exp(-edge / .016) + .55 * small + .55 * middle + .25 * fine - 1.33 + .16 * wear) * 9) - chip, 0, 1)
    colour = colour * (1 + .20 * (large - .5) + .20 * (middle - .5) + .10 * (fine - .5) + .16 * (streak - .5))[..., None]
    fade = np.clip((large - .50) * .9, 0, .20)[..., None]
    colour = colour * (1 - fade) + (colour * .7 + np.array([.24, .19, .14])) * fade
    dirt = np.clip(np.exp(-edge / .035) * (.25 + .7 * middle) + np.clip(streak + large - 1.15, 0, 1) * .9, 0, .70)
    colour = colour * (1 - dirt[..., None]) + np.array([.17, .125, .08]) * dirt[..., None]
    colour = colour * (1 - rim * .55)[..., None] + np.array([.60, .56, .50]) * (rim * .55)[..., None]
    rusty = smooth((middle + small - 1.02) * 5)[..., None]
    under = np.array([.52, .51, .49]) * (1 - rusty) + np.array([.34, .17, .08]) * rusty
    colour = colour * (1 - bare)[..., None] + under * bare[..., None]
    colour = colour * (1 - .8 * groove - .25 * dot * 0)[..., None]
    rough = .46 + .20 * (large - .5) + .16 * (middle - .5) + .28 * dirt + .10 * fade[..., 0]
    shine = bare * (1 - rusty[..., 0]) * .85
    rough = rough * (1 - bare) + (.42 + .35 * rusty[..., 0]) * bare
    height = height - .0005 * bare - .003 * groove + .0014 * dot + .00012 * fine + .0008 * (middle - .5)
    return colour, height, rough, shine


def shared_paints(folder):
    """The bare metal, the seats and the glass that both speeders use."""
    side = 1024
    large, middle, fine, brushed = noise(side, 4, 801), noise(side, 24, 802), noise(side, 300, 803), noise(side, 260, 804, 12)
    oil = smooth((middle + large - 1.0) * 3)
    for name, base, rough in ((METAL, .30, .46), (BLACK, .105, .42)):
        shade = base * (1 + .5 * (middle - .5) + .22 * (brushed - .5) + .15 * (fine - .5)) * (1 - .45 * oil)
        warm = np.stack([1 + .10 * oil, 1 + .02 * oil, 1.02 - .10 * oil], -1)
        tile(folder, name, (1, 1), shade[..., None] * warm, .0003 * middle + .00008 * brushed, rough + .22 * (large - .5) + .15 * (brushed - .5) + .12 * oil, metal=.92 - .35 * oil)
    crease = np.exp(-(abs(noise(side, 9, 806) - .5) / .020) ** 2)
    worn = smooth((large + middle - .95) * 3)
    leather = np.array([.215, .190, .135]) * (1 + .12 * (middle - .5) + .14 * (fine - .5) - .22 * crease)[..., None] * (1 + .22 * worn)[..., None]
    tile(folder, SEAT, (.6, .6), leather, .0018 * middle + .0002 * fine - .0014 * crease, .58 - .12 * worn + .10 * (fine - .5))
    # The glass is dark and tinted. It has dust, and scratches that run to the back.
    dust = np.clip(.22 * middle + .35 * smooth((brushed + large - 1.12) * 5), 0, .6)
    glass = np.array([.055, .105, .115]) * (1 - dust)[..., None] + np.array([.36, .35, .30]) * dust[..., None]
    tile(folder, GLASS, (1, 1), glass, .00004 * brushed, .06 + .55 * dust)
    picture = Path(folder) / f'{GLASS}.tga'
    from paint import read
    tga(picture, np.concatenate([read(picture)[..., :3], np.clip(.52 + .5 * dust, 0, 1)[..., None]], -1))
    Path(f'{folder}/{GLASS}.txi').write_text('decal 1\n')
    # The instruments.
    side = 512
    x, y = np.meshgrid((np.arange(side) + .5) / side, (np.arange(side) + .5) / side)
    colour, glow = np.ones((side, side, 3)) * .035, np.zeros((side, side, 3))
    rng = np.random.default_rng(5)
    for k in range(8):
        for m in range(4):
            cx, cy = (k + .5) / 8, (m + .5) / 4
            if (k + m) % 3:
                box = (abs(x - cx) < .048) & (abs(y - cy) < .085)
                bars = ((y * 90) % 1 < .55) & (abs(x - cx) < .040 * rng.uniform(.4, 1))
                colour[box] = (.02, .05, .045)
                glow[box & bars] = (.10, .55, .38) if m % 2 else (.65, .36, .08)
            else:
                far = np.hypot((x - cx) * 1.0, (y - cy) * .55)
                colour[far < .045] = (.30, .30, .29)
                colour[far < .038] = (.05, .05, .055)
                hand = (far < .034) & (abs(np.arctan2(y - cy, x - cx) - rng.uniform(-3, 3)) < .10)
                colour[hand] = glow[hand] = (.70, .60, .45)
    tile(folder, DASH, (.6, .3), np.clip(colour + glow, 0, 1), 0 * x, .30)
    # The inside of an engine, brown and blue from the heat.
    side = 512
    large, middle, brushed = noise(side, 3, 811), noise(side, 20, 812), noise(side, 200, 813, 10)
    heat = np.array([.33, .20, .13]) * (1 - large)[..., None] + np.array([.20, .19, .24]) * large[..., None]
    tile(folder, HOT, (.5, .5), heat * (.75 + .5 * middle + .25 * (brushed - .5))[..., None], .0002 * brushed, .42 + .2 * middle, metal=.9)


def cooling(sides, deep, low, high):
    """Ribs that run along an engine between two places."""
    return lambda turn, along, r: deep * smooth((np.cos(turn * sides) + .35) * 3) * ((along > low) & (along < high))


def engine(kit):
    """One of the two engines of the red speeder. It hangs beside the hull at x = 1.11 and z = .92."""
    at = (1.11, 0, .92)
    kit.turned([(.02, .20), (.185, .20), (.185, .90), (.205, .93), (.275, 1.27), (.298, 1.33), (.298, 1.40), (.262, 1.42), (.262, 1.50)], at, BLACK, 48)
    kit.turned([(.262, 1.46), (.262, 1.78), (.298, 1.82), (.298, 2.70), (.272, 2.74)], at, BLACK, 48)
    kit.turned([(.272, 2.72), (.272, 2.96), (.298, 2.99), (.298, 3.50), (.27, 3.52)], at, BLACK, 48)
    for y in (1.36, 1.88, 2.62, 3.05, 3.44):                             # Clamps.
        kit.turned([(.29, y - .028), (.312, y - .028), (.312, y + .028), (.29, y + .028)], at, METAL, 48, .004)
        for a in (.5, 2.6):
            c = np.array([1.11 + .315 * np.cos(a), y, .92 + .315 * np.sin(a)])
            kit.block(c - (.022, .034, .018), c + (.022, .034, .018), METAL, .004)
    for y in np.arange(1.52, 1.77, .042):                                # Cooling discs in the first waist.
        kit.turned([(.25, y), (.284, y + .004), (.284, y + .014), (.25, y + .018)], at, METAL, 40, .002)
    # The nozzle, with its ribs outside and its rings inside.
    kit.turned([(.27, 3.50), (.318, 3.53), (.322, 3.60), (.322, 4.20), (.334, 4.22), (.334, 4.28), (.302, 4.28), (.288, 4.22), (.255, 4.12), (.262, 4.10), (.222, 4.00), (.230, 3.98), (.19, 3.88), (.10, 3.86), (.02, 3.98)],
               at, HOT, 144, .004, ribs=lambda turn, along, r: .012 * smooth((np.cos(turn * 36) + .3) * 3) * ((r > .315) & (along > 3.62) & (along < 4.18)))
    for k in range(18):                                                   # Vanes inside the nozzle.
        a = 2 * np.pi * k / 18
        c, s = np.cos(a), np.sin(a)
        kit.block((-.003, 3.90, .10), (.003, 4.05, .235), HOT, .001, place=lambda p, c=c, s=s: np.stack([1.11 + p[:, 2] * c - p[:, 0] * s, p[:, 1], .92 + p[:, 2] * s + p[:, 0] * c], 1))
    # Pipes and boxes on the engine. They follow it around.
    around = lambda a, r, y: (1.11 + r * np.cos(a), y, .92 + r * np.sin(a))
    for a, r, low, high, thick, paint in ((.15, .318, 1.30, 2.70, .017, METAL), (.38, .320, 1.88, 3.48, .012, HOT), (-.42, .316, 1.30, 3.48, .020, METAL), (1.25, .316, 1.85, 2.70, .015, METAL), (1.45, .314, 1.85, 3.48, .011, HOT),
                                          (-.80, .318, 1.85, 2.70, .012, HOT), (2.2, .316, 1.85, 3.48, .016, METAL)):
        kit.pipe([around(a, r - .06, low), around(a, r, low + .05), around(a, r, high - .05), around(a, r - .06, high)], thick, paint)
    for a, low, high, wide in ((.80, 1.95, 2.28, .075), (.78, 3.08, 3.40, .06), (-.12, 2.02, 2.50, .055), (1.85, 2.0, 2.5, .08), (-.15, 3.10, 3.42, .05)):
        c, s = np.cos(a), np.sin(a)
        lay = lambda p, c=c, s=s: np.stack([1.11 + p[:, 2] * c - p[:, 0] * s, p[:, 1], .92 + p[:, 2] * s + p[:, 0] * c], 1)
        kit.block((-wide, low, .27), (wide, high, .322), METAL, .006, place=lay)
        for y in np.arange(low + .035, high - .02, .034):
            kit.block((-wide * .78, y - .009, .318), (wide * .78, y + .009, .331), BLACK, .002, place=lay)
    # The neck, with its struts and cables.
    for a in (.6, 1.9, 3.6, 5.2):
        kit.pipe([around(a, .20, .26), around(a, .232, .40), around(a, .232, .80), around(a, .262, 1.05), around(a, .288, 1.30)], .019, METAL)
    for a in (0.0, .25, -.35):
        kit.pipe([around(a, .17, .30), around(a + .1, .215, .50), around(a - .15, .212, .75), around(a, .25, 1.12)], .010, HOT)


def red():
    kit = Kit('dan_spd_red', METAL)
    flat = lambda value: (lambda s: np.full(np.shape(s), float(value)))
    ramp = lambda a, b: (lambda s: a + (b - a) * s)
    # The long lines of the hull, as (y, x, z).
    spine = line((-3.62, 0, .80), (-3.2, 0, .885), (-2.45, 0, 1.045), (-1.6, 0, 1.145), (-.97, 0, 1.215), (-.45, 0, 1.262), soft=.25)
    hood = line((-3.62, .30, .765), (-3.24, .42, .815), (-2.85, .56, .880), (-2.43, .68, .945), (-1.7, .735, 1.045), (-.97, .74, 1.150), (-.45, .735, 1.222), soft=.22)
    edge = line((-3.0, .54, .860), (-2.43, .70, .930), (-1.7, .755, 1.030), (-.97, .76, 1.135), (-.45, .755, 1.205), (.0, .79, 1.200), (.92, .81, 1.185), (2.66, .85, 1.120), (3.77, .855, 1.120), soft=.12)
    waist = line((-2.7, .95, .75), (-2.30, 1.03, .775), (-1.72, 1.115, .785), (-.6, 1.135, .86), (.3, 1.13, .88), (1.2, 1.08, .88), (2.66, .955, .88), (3.77, .875, 1.06), soft=.15)
    foot = line((-2.3, 1.16, .56), (-1.68, 1.25, .55), (-.17, 1.29, .55), (1.0, 1.19, .55), (2.0, 1.05, .56), (2.75, .955, .60), (3.77, .88, 1.02), soft=.12)

    # The red hood, in three pieces, and the row of vents before the windscreen.
    nose = lambda s: -3.54 + .30 * s ** 2.6
    up = (0, 0, 1)
    kit.panel('hood', between(spine, hood, nose, flat(-1.18), 0, 2.2), dict(kind='red', lines=[('u', .30, 1.3, 2.2)], wear=1.25), step=.05, out=up, deep=.05, mirror=True)
    kit.panel('cowl', between(spine, hood, flat(-.88), flat(-.46), 0, 2.2), dict(kind='grey', rivets=.14), out=up)
    kit.block((0, -1.19, 1.10), (.70, -.87, 1.125), BLACK)
    for low, high in ((.012, .245), (.275, .47), (.50, .70)):            # Vents.
        for x in np.arange(low + .012, high, .026):
            z = float(np.interp(x / .74, (0, 1), (0, 1)) ** 2.2)
            top = float(spine(-1.03)[1] * (1 - z) + hood(-1.03)[1] * z)
            kit.block((x - .007, -1.168, -.075), (x + .007, -.892, .0), 'dan_spd_red2', .002, place=lambda p, top=top: p + np.stack([0 * p[:, 0] + 0, 0 * p[:, 0], top + .115 * (p[:, 1] + 1.03)], 1))
    for x in (.262, .487, .712):
        kit.block((x - .013, -1.18, -.08), (x + .013, -.88, .004), 'dan_spd_red2', .003, place=lambda p, x=x: p + np.stack([0 * p[:, 0], 0 * p[:, 0], spine(p[:, 1])[:, 1] * (1 - (x / .74) ** 2.2) + hood(p[:, 1])[:, 1] * (x / .74) ** 2.2], 1))
    # The scoop in the hood.
    kit.block((.0, -1.62, 1.135), (.13, -1.30, 1.215), 'dan_spd_red2', .012, place=lambda p: p - np.stack([0 * p[:, 0], 0 * p[:, 0], .10 * np.clip(-1.34 - p[:, 1], 0, 1) + .02], 1))
    kit.block((.0, -1.315, 1.165), (.112, -1.292, 1.188), BLACK, .003)

    # The tan sides. Each one has an upper and a lower half, with a step at the front as in the original.
    side = (.8, 0, .6)
    grey = lambda low: [(lambda u, v: .085 * np.sin(np.clip((v - low) / 2.6, 0, 1) * np.pi) ** .5 + u - .19, 'brown')]
    kit.panel('side1', between(edge, waist, ramp(-2.43, -2.32), flat(-.92), .018), dict(kind='tan', fields=grey(-.2), rivets=.16, wear=1.3), out=side)
    kit.panel('side2', between(edge, waist, flat(-.92), flat(.92), .018), dict(kind='tan', fields=grey(-.4), rivets=.16), out=side)
    kit.panel('side3', between(edge, waist, flat(.92), ramp(3.74, 3.70), .010), dict(kind='tan', fields=[(lambda u, v: .13 - abs(v - 1.0) * .10 - abs(u - .16), 'brown')], lines=[('v', 1.55, 0, 1)], wear=1.2), out=side)
    kit.panel('skirt1', between(waist, foot, ramp(-1.74, -1.68), flat(-.30), .015), dict(kind='tan', fields=[(lambda u, v: v * .4 - u - .03, 'brown')], rivets=.16, wear=1.5), out=(1, 0, 0))
    kit.panel('skirt2', between(waist, foot, flat(-.30), flat(1.35), .015), dict(kind='brown', lines=[('v', .8, 0, 1)], rivets=.16, wear=1.3), out=(1, 0, 0))
    kit.panel('skirt3', between(waist, foot, flat(1.35), ramp(3.70, 3.55), .010), dict(kind='tan', lines=[('v', 1.2, 0, 1)], wear=1.3), out=(1, 0, 0))

    # The two prongs at the front, each on a dark arm.
    inner = line((-4.28, .79, .505), (-3.95, .60, .625), (-3.54, .45, .745), (-3.0, .60, .835), (-2.60, .725, .880))
    ridge = line((-4.28, .835, .512), (-3.70, .96, .600), (-2.95, 1.06, .670), (-2.48, 1.10, .700), (-1.88, 1.17, .700))
    outer = line((-4.28, .87, .485), (-3.95, 1.03, .480), (-3.70, 1.18, .480), (-3.0, 1.26, .480), (-1.87, 1.31, .480), soft=.06)
    kit.panel('prong1', between(inner, ridge, ramp(-3.56, -4.24), ramp(-2.63, -2.50), .012), dict(kind='tan', fields=[(lambda u, v: .20 - np.hypot((u - wide_middle(u)) * .8, (v - 1.35) * .45), 'brown')], wear=1.7), out=side, deep=.07)
    kit.panel('prong2', between(ridge, outer, ramp(-4.24, -4.18), ramp(-1.92, -1.90), .010), dict(kind='tan', fields=[(lambda u, v: v * .25 - .33 + .3 * u, 'brown')], wear=1.6), out=(1, 0, .3), deep=.05)
    kit.block((.62, -3.25, .66), (.90, -2.05, .73), METAL, .012, place=lambda p: p + np.stack([.12 * (p[:, 1] + 2.65), 0 * p[:, 0], .10 * (p[:, 1] + 2.65)], 1))
    kit.pipe([(.80, -3.0, .66), (.92, -2.6, .66), (1.02, -2.2, .69), (1.03, -1.7, .71)], .028, BLACK)
    kit.pipe([(.74, -2.9, .71), (.86, -2.5, .74), (.93, -2.1, .76), (.95, -1.8, .76)], .016, HOT)
    kit.pipe([(1.12, -2.35, .61), (1.14, -1.95, .62), (1.15, -1.6, .63)], .024, METAL)

    # The dark body under the panels, which closes every gap.
    core = lambda ys, top, cut: loft(kit, ys, top, cut)
    front = [y for y in np.linspace(-3.42, -.50, 16)]
    core(front, lambda y: [(0, spine(y)[1] - .07), tuple(hood(y) - (.05, .065)), *([tuple(waist(y) - (.05, .045)), tuple(foot(y) - (.05, -.02))] if y > -1.8 else [(hood(y)[0] * .98, hood(y)[1] - .12), (hood(y)[0] * .94, .60 + .06 * max(0, -2.6 - y))])], True)
    core(list(np.linspace(-.50, .96, 8)), lambda y: [(0, .775), (.735, .775), (.735, edge(y)[1] - .03), tuple(edge(y) - (.022, .035)), tuple(waist(y) - (.05, .045)), tuple(foot(y) - (.05, -.02))], True)
    core(list(np.linspace(.96, 2.60, 8)), lambda y: [(0, deck(y)[1] - .06), tuple(rail(y) - (.03, .05)), tuple(edge(y) - (.05, .05)), tuple(waist(y) - (.05, .045)), tuple(foot(y) - (.05, -.02))], True)

    # The cockpit. Two seats stand beside a raised console.
    kit.panel('floor', corners((.19, -.48, .792), (.73, -.48, .792), (.73, .92, .792), (.19, .92, .792)), None, texture=BLACK, out=up, deep=.02, metres=1)
    kit.panel('wall', corners((.728, -.48, 1.19), (.728, .92, 1.17), (.728, .92, .80), (.728, -.48, .80)), None, texture=SEAT, out=(-1, 0, 0), deep=.015, metres=.6)
    kit.block((0, -.42, .80), (.165, .90, 1.165), BLACK, .02)
    kit.block((0, -.40, 1.16), (.15, .88, 1.195), METAL, .008)
    kit.block((.03, -.02, 1.19), (.125, .30, 1.203), DASH, .003)
    for y, z in ((.40, .06), (.50, .085)):
        kit.pipe([(.07, y, 1.18), (.07, y - .01, 1.18 + z)], .007, METAL)
        kit.cushion((.07, y - .01, 1.18 + z + .012), (.03, .03, .034), BLACK, cells=10)
    kit.block((0, -.50, 1.05), (.73, -.30, 1.215), BLACK, .03)
    kit.block((.20, -.304, 1.075), (.70, -.290, 1.195), DASH, .004)
    kit.block((.02, -.304, 1.10), (.17, -.290, 1.195), DASH, .004)
    for x in np.arange(.235, .70, .058):
        kit.block((x - .012, -.292, 1.052), (x + .012, -.278, 1.066), METAL, .002)
    kit.pipe([(.46, -.32, 1.06), (.46, -.18, 1.10)], .020, METAL)
    kit.pipe([(.33, -.17, 1.19), (.335, -.155, 1.10), (.40, -.15, 1.06), (.52, -.15, 1.06), (.585, -.155, 1.10), (.59, -.17, 1.19)], .015, BLACK, 12)
    for k, (y, z, high, deep, tilt) in enumerate(((.70, 1.02, .34, .17, -14), (.795, 1.255, .25, .15, -12))):   # The back and the head rest.
        kit.cushion((.46, y, z), (.44 - .06 * k, deep, high), SEAT, tilt, folds=.010, seed=3 + k)
    kit.cushion((.46, .40, .885), (.45, .56, .17), SEAT, 5, folds=.010, seed=8)
    for x in (.225, .695):
        kit.cushion((x, .42, .925), (.085, .52, .17), SEAT, 3, folds=.006, seed=9)
    kit.block((.20, .84, .80), (.72, .935, 1.33), BLACK, .02)
    for x in (.34, .58):                                                  # Belts.
        kit.pipe([(x, .80, 1.17), (x, .60, 1.06), (x + .02, .53, .97)], .011, BLACK, 6)

    # The windscreen and its frame.
    a, b, c, d = np.array([0, -.545, 1.262]), np.array([.735, -.500, 1.226]), np.array([.500, -.120, 1.440]), np.array([0, -.165, 1.462])
    e = np.array([.790, -.010, 1.212])
    kit.panel('glass', lambda s, t: corners(a, b, c, d)(s, t) + (.02 * 4 * t * (1 - t))[..., None] * np.array([0, -.4, .9]), None, texture=GLASS, out=(0, -.5, .8), deep=.008, bevel=.003, gap=0, metres=1)
    kit.panel('glass2', corners(b, e, c + (.002, .001, 0), c), None, texture=GLASS, out=(.8, 0, .5), deep=.008, bevel=.003, gap=0, metres=1)
    kit.pipe([d - (.02, 0, 0), c], .013, METAL, 12, 0)
    kit.pipe([a - (.02, 0, 0), b, e], .016, METAL, 12, 0)
    kit.pipe([b, c, e], .014, METAL, 12, 0)

    # The red deck behind the seats, with its louvres.
    kit.panel('deck', between(lambda y: deck(y) * (0, 1), lambda y: np.stack([middle(y), deck(y)[..., 1]], -1), flat(1.0), flat(2.62), 0), dict(kind='red', lines=[('v', .42, 0, 1)], rivets=.17), out=up)
    kit.panel('deck2', between(lambda y: np.stack([middle(y) + .004, deck(y)[..., 1]], -1), rail, flat(1.0), flat(1.24), 0), dict(kind='red'), out=up)
    kit.panel('deck3', between(lambda y: np.stack([middle(y) + .004, deck(y)[..., 1]], -1), rail, flat(2.42), flat(2.62), 0), dict(kind='red', wear=1.6), out=up)
    for y in np.arange(1.275, 2.41, .062):
        low, high = float(middle(y)) + .014, float(rail(y)[0]) - .006
        z = float(deck(y)[1])
        fall = float(deck(y)[1] - rail(y)[1]) / (high - low)
        kit.block((low, y - .024, -.045), (high, y + .024, -.030), 'dan_spd_red2' if y < 1.9 else 'dan_spd_tan2', .003,
                  place=lambda p, y=y, z=z, low=low, fall=fall: p + np.stack([0 * p[:, 0], 0 * p[:, 0], z + .60 * (y - p[:, 1]) * -1 + .030 - fall * (p[:, 0] - low)], 1))
    kit.panel('lip', corners((0, 2.63, 1.268), (.64, 2.63, 1.150), (.62, 2.745, 1.105), (0, 2.745, 1.215)), dict(kind='tan', wear=1.8), out=up)
    kit.panel('fin1', between(rail, lambda y: edge(y) + (0, .012), flat(1.0), flat(2.66), .008), dict(kind='red', wear=1.4), out=side)
    kit.panel('fin2', between(line((2.66, .648, 1.150), (3.74, .835, 1.140)), lambda y: edge(y) + (0, .012), flat(2.66), flat(3.74), .0), dict(kind='red', wear=1.9), out=up, deep=.05)
    kit.block((.16, .955, 1.30), (.60, 1.02, 1.395), 'dan_spd_red2', .015)
    kit.block((0, .955, 1.30), (.17, 1.02, 1.415), 'dan_spd_red2', .015)

    # The machinery at the back.
    kit.block((0, 2.56, .62), (.62, 2.64, 1.13), BLACK, .02)
    for x, z, r in ((.13, .93, .085), (.36, .93, .085), (.13, .73, .06), (.36, .73, .06)):
        kit.turned([(r * .4, 2.60), (r, 2.60), (r, 2.74), (r * .8, 2.76), (r * .72, 2.70), (r * .2, 2.70)], (x, 0, z), HOT, 28, .004)
    for x in (.245, .475, .55):
        kit.pipe([(x, 2.62, .66), (x, 2.71, .70), (x, 2.71, 1.00), (x, 2.62, 1.06)], .016, METAL)
    for z in (.83, 1.05):
        kit.pipe([(0, 2.67, z), (.57, 2.67, z)], .012, HOT, 8, 0)

    # The blue-green boxes at the sides, the thin orange wings through them, and the arms that hold the engines.
    kit.block((.82, -.45, .75), (1.375, .30, 1.05), 'dan_spd_teal2', .022, place=lambda p: p + np.stack([0 * p[:, 0], 0 * p[:, 0], np.where(p[:, 2] > .9, .075 * (1.375 - p[:, 0]) / .555, 0)], 1))
    for y in np.arange(-.40, .27, .083):
        kit.block((.83, y - .013, .735), (1.392, y + .013, 1.058), 'dan_spd_teal2', .006, place=lambda p: p + np.stack([0 * p[:, 0], 0 * p[:, 0], np.where(p[:, 2] > .9, .078 * (1.39 - p[:, 0]) / .56, 0)], 1))
    kit.panel('wing', corners((.80, -.86, .955), (1.45, -.60, .955), (1.45, .0, .955), (.80, .25, .955)), dict(kind='orange', wear=2.2), out=up, deep=.07)
    for y in (1.55, 2.25):
        kit.block((.78, y - .09, .82), (1.0, y + .09, .98), METAL, .012)
        kit.pipe([(.82, y - .13, .80), (.98, y - .15, .78)], .018, HOT)
    engine(kit)
    return kit


def wide_middle(u):
    return .30


deck = line((.9, 0, 1.432), (1.0, 0, 1.430), (2.70, 0, 1.262))
rail = line((.9, .60, 1.392), (1.0, .60, 1.390), (2.66, .640, 1.155), (2.80, .645, 1.14))
middle = lambda y: np.interp(y, (1.0, 2.66), (.165, .285))


def loft(kit, ys, section, mirror):
    """A closed dark body through cross sections. A section lists points from the middle of the top to the middle of the bottom."""
    from vehicle import facing, quads, soft_normals
    P = np.array([[(max(x, 0), y, z) for x, z in section(y)] + [(0, y, section(y)[-1][1] - .0)] for y in ys], float)
    n, m = P.shape[:2]
    middle_ = P.mean((0, 1)) * (.0, 1, 1)
    for k in range(m - 1):                                                # Each face stays flat across.
        strip = P[:, k:k + 2].reshape(-1, 3)
        way = P[:, k + 1] - P[:, k]
        out = np.stack([-way[:, 2], 0 * way[:, 0], way[:, 0]], -1)       # To the outside, for sections that run from the top to the right and down.
        faces = facing(strip, quads(n, 2), np.repeat(out, 2, 0))
        kit.boxed(BLACK, strip, soft_normals(strip, faces) + 1e-9 * np.repeat(out, 2, 0), faces, mirror)
    for end, way in ((0, -1), (-1, 1)):
        ring = P[end]
        base = np.array([0, ring[0, 1], ring[-1, 2]])
        points = np.concatenate([base[None], ring])
        fan = np.array([[0, k, k + 1] for k in range(1, m)])
        out = np.tile((0, way, 0), (m + 1, 1)).astype(float)
        kit.boxed(BLACK, points, out, facing(points, fan, out), mirror)


def bar(kit, sections, ends, kinds, cuts, core):
    """A long beam with a panel on each side. `sections` are the outlines of (x, z) at its two `ends` along y. `cuts` are the joints along it, from 0 to 1."""
    from vehicle import facing, unit
    a, b = (np.asarray(x, float) for x in sections)
    at = lambda k, w: np.r_[a[k] * (1 - w) + b[k] * w, 0][[0, 2, 1]] + np.array([0, ends[0] * (1 - w) + ends[1] * w, 0])
    n, heart = len(a), a.mean(0)
    for k in range(n):
        j = (k + 1) % n
        if kinds[k] is None or np.linalg.norm(a[j] - a[k]) < .05:
            continue
        way = np.r_[(a[k] + a[j]) / 2 - heart, 0][[0, 2, 1]]
        for low, high in zip(cuts, cuts[1:]):
            kit.panel('bar', corners(at(k, low), at(j, low), at(j, high), at(k, high)), dict(kind=kinds[k], wear=1.5, rivets=.2, lines=[('v', .33, .0, .12)]), out=way, deep=.012, back=False, bevel=.007)
    # The solid inside, with its two flat ends.
    small = [heart + (x - heart) * (1 - .009 / np.maximum(np.linalg.norm(x - heart, axis=1, keepdims=True), .02)) for x in (a, b)]
    p = [np.stack([x[:, 0], np.full(n, y), x[:, 1]], 1) for x, y in zip(small, ends)]
    for k in range(n):
        j = (k + 1) % n
        points = np.array([p[0][k], p[0][j], p[1][j], p[1][k]])
        out = unit(np.cross(points[1] - points[0], points[3] - points[0]))
        out = out * (np.sign(out @ (points.mean(0) - (p[0].mean(0) + p[1].mean(0)) / 2)) or 1)
        kit.boxed(core, points, np.tile(out, (4, 1)), facing(points, np.array([[0, 1, 2], [0, 2, 3]]), np.tile(out, (4, 1))))
    for x, way in ((p[0], np.sign(ends[0] - ends[1])), (p[1], np.sign(ends[1] - ends[0]))):
        points = np.concatenate([x.mean(0)[None], x])
        out = np.tile((0., way, 0.), (n + 1, 1))
        kit.boxed(core, points, out, facing(points, np.array([[0, k + 1, (k + 1) % n + 1] for k in range(n)]), out))


def blue():
    kit = Kit('dan_spd_blue', METAL)
    flat = lambda value: (lambda s: np.full(np.shape(s), float(value)))
    ramp = lambda a, b: (lambda s: a + (b - a) * s)
    up, side = (0, 0, 1), (1, 0, 0)
    navy = 'dan_spd_navy2'

    # The two long prongs. Each one has an upper and a lower blade with a slot between them.
    low = [(1.375, .71), (1.375, .39), (1.215, .22), (1.055, .39), (1.055, .71)]
    bar(kit, (low, low), (-4.90, -1.10), ('blue', 'navy', 'navy', 'blue', 'rust'), (0, .30, .62, 1), navy)
    tip = [(1.375, 1.03), (1.36, 1.22), (1.235, 1.46), (1.195, 1.46), (1.07, 1.22), (1.055, 1.03)]
    root = [(1.375, 1.03), (1.365, 1.34), (1.255, 1.47), (1.175, 1.47), (1.065, 1.34), (1.055, 1.03)]
    bar(kit, (tip, root), (-4.90, -1.10), ('blue', 'blue', None, 'blue', 'blue', 'navy'), (0, .34, .70, 1), navy)
    bar(kit, ([(1.365, .70), (1.065, .70), (1.065, 1.04), (1.365, 1.04)],) * 2, (-1.70, -1.10), ('blue', None, 'blue', None), (0, 1), navy)
    kit.block((1.075, -1.78, .72), (1.355, -1.69, 1.02), METAL, .02)
    kit.pipe([(1.215, -4.7, .735), (1.215, -1.75, .735)], .022, METAL, 12, 0)                      # The rail in the slot.
    for y in np.arange(-4.6, -1.8, .40):
        kit.block((1.16, y - .03, .70), (1.27, y + .03, .755), BLACK, .008)
    kit.pipe([(1.215, -4.6, 1.015), (1.215, -1.75, 1.015)], .013, HOT, 8, 0)
    for y in (-3.95, -2.42):                                                                       # Dark service strips.
        for z0, z1 in ((.42, .69), (1.05, 1.31)):
            kit.block((1.362, y - .055, z0), (1.379, y + .055, z1), BLACK, .003)
            for x in (-.028, .0, .028):
                kit.pipe([(1.372, y + x, z0 + .015), (1.386, y + x, z0 + .05), (1.386, y + x, z1 - .05), (1.372, y + x, z1 - .015)], .008, METAL if x else HOT, 6, 1)
            for z in (z0 + .08, z1 - .08):
                kit.block((1.376, y - .05, z - .012), (1.397, y + .05, z + .012), METAL, .003)
    # The joint between a prong and the body, with its cross of pipes.
    bar(kit, ([(1.375, .24), (1.055, .24), (1.055, 1.46), (1.375, 1.46)], [(1.44, .50), (1.0, .50), (1.0, 1.21), (1.44, 1.21)]), (-1.12, -.78), ('blue', None, 'navy', 'blue'), (0, 1), navy)
    kit.block((1.36, -1.30, .80), (1.415, -.88, .90), BLACK, .008)
    kit.block((1.36, -1.17, .52), (1.415, -1.03, 1.20), BLACK, .008)
    kit.turned([(.02, 1.435), (.085, 1.435), (.10, 1.42), (.10, 1.36)][::-1], (0, -1.10, .85), METAL, 32, .006, axis=0)
    kit.turned([(.02, 1.45), (.045, 1.45), (.05, 1.44), (.05, 1.42)][::-1], (0, -1.10, .85), HOT, 24, .004, axis=0)
    for y, z in ((-1.13, 1), (-1.07, 1), (-1.13, -1), (-1.07, -1)):
        kit.pipe([(1.40, y, .85 + z * .08), (1.428, y, .85 + z * .13), (1.428, y, .85 + z * .27), (1.39, y, .85 + z * .33)], .014, METAL, 8)
    for z in (.83, .87):
        kit.pipe([(1.40, -1.27, z), (1.428, -1.24, z), (1.428, -.94, z), (1.40, -.90, z)], .012, METAL, 8)

    # The orange nose between the prongs. Two boosters lie in the channel in its middle.
    kit.panel('nose', corners((.215, -1.33, .972), (1.05, -1.33, .972), (1.05, -.90, 1.222), (.215, -.90, 1.222)), dict(kind='orange', patch=[(.45, .90, .02, .30, 'rust'), (.0, .22, .22, .6, 'rust')], wear=2.0), out=up)
    kit.panel('front', corners((.215, -1.335, .965), (1.05, -1.335, .965), (1.05, -1.20, .735), (.215, -1.20, .735)), dict(kind='navy', rivets=.18), out=(0, -1, 0))
    kit.block((.215, -1.30, .50), (1.05, -.80, .95), BLACK, .02)
    for z in (.80, .87):
        kit.block((.30, -1.345, z - .017), (.97, -1.20, z + .017), BLACK, .005, place=lambda p: p + np.stack([0 * p[:, 0], .58 * (.965 - p[:, 2]), 0 * p[:, 0]], 1))
        kit.block((.29, -1.355, z + .017), (.98, -1.22, z + .026), METAL, .002, place=lambda p: p + np.stack([0 * p[:, 0], .58 * (.965 - p[:, 2]), 0 * p[:, 0]], 1))
    kit.block((0, -1.10, .50), (.215, -.60, .84), BLACK, .02)
    kit.turned([(.02, -1.17), (.045, -1.17), (.062, -1.13), (.062, -.98), (.075, -.965), (.075, -.90), (.058, -.885), (.058, -.70), (.02, -.68)], (.105, 0, .97), METAL, 28, .005)
    kit.pipe([(.035, -1.05, .93), (.03, -.9, 1.02), (.035, -.72, 1.04)], .011, HOT)
    kit.panel('channel', corners((0, -.70, 1.03), (.20, -.70, 1.03), (.20, -.60, 1.24), (0, -.60, 1.24)), dict(kind='navy'), out=(0, -1, .5))
    kit.panel('chin', corners((.215, -1.20, .73), (1.05, -1.20, .73), (1.05, -.85, .495), (.215, -.85, .495)), dict(kind='blue', wear=1.4), out=(0, -1, -1))

    # The body in front of the seats. The lines run along it, as (y, x, z).
    glass_out = line((-.92, .600, 1.224), (-.77, .625, 1.232), (.13, .925, 1.300), (.89, .925, 1.300), soft=.10)
    glass_in = line((-.92, .425, 1.224), (-.77, .400, 1.232), (.13, .100, 1.300), (.89, .100, 1.300), soft=.10)
    shoulder = line((-.80, 1.40, 1.215), (-.55, 1.42, 1.222), (.87, 1.42, 1.222))
    wide = line((-.80, 1.445, .985), (-.70, 1.47, .99), (-.58, 1.54, .99), (.87, 1.54, .99), soft=.05)
    wide2, base = (lambda y: wide(y) * (1, 0) + (0, .67)), (lambda y: shoulder(y) * (1, 0) + (0, .49))
    kit.panel('top', between(glass_out, shoulder, flat(-.90), flat(.87)), dict(kind='blue', patch=[(.12, .42, .75, 1.15, 'rust'), (.10, .45, 1.22, 1.65, 'navy')], lines=[('v', .45, 0, 1), ('v', 1.18, 0, 1)], rivets=.2, wear=1.3), out=up)
    kit.panel('mid', between(lambda y: glass_in(y) * (0, 1), glass_in, flat(-.62), flat(.80)), dict(kind='blue', rivets=.2), out=up)
    kit.panel('midfront', between(lambda y: np.stack([0 * y + .21, 0 * y + 1.224], -1), glass_in, flat(-.90), flat(-.62)), dict(kind='blue'), out=up)
    stripes = [(-.1, .055, .35, 1.32, 'orange'), (.115, .165, .35, 1.32, 'orange')]
    kit.panel('flank1', between(shoulder, wide, flat(-.79), flat(.87)), dict(kind='blue', patch=stripes[1:], wear=1.3, rivets=.2), out=side)
    kit.panel('flank2', between(wide, wide2, flat(-.79), flat(.87)), dict(kind='navy', patch=[(.02, .065, .55, 1.5, 'orange')], lines=[('v', .40, 0, 1)], rivets=.16, wear=1.3), out=side)
    kit.panel('flank3', between(wide2, base, flat(-.79), flat(.87)), dict(kind='blue', wear=1.7), out=side)

    # The two canopies, with their frames.
    def dome(s, t):
        y = -.80 + 1.66 * t
        a, b = glass_in(y)[..., 0] + .035, glass_out(y)[..., 0] - .035
        turn, rise = np.pi * s, .05 + .225 * smooth(t / .58) ** .8
        return np.stack([(a + b) / 2 - (b - a) / 2 * np.sign(np.cos(turn)) * abs(np.cos(turn)) ** .85, y, 1.245 + .055 * np.clip(t / .55, 0, 1) + rise * np.sin(turn) ** .80], -1)
    kit.panel('canopy', dome, None, texture=GLASS, out=up, deep=.008, bevel=.003, gap=0, step=.04, metres=1)
    kit.cushion((.5125, -.80, 1.262), (.215, .10, .085), navy, power=2.4, cells=14)                 # The cap at the front of a canopy.
    q = np.linspace(0, 1, 33)
    for t, thick in ((.0, .014), (.53, .010), (.995, .021)):
        kit.pipe(dome(q, np.full(33, t)), thick, navy if t else METAL, 10, 0)
    for s in (0, 1):
        kit.pipe(dome(np.full(33, float(s)), q), .017, METAL, 10, 0)
    kit.pipe(dome(np.full(33, .5), q * .53), .009, METAL, 8, 0)

    # The seats behind the canopies, with the controls in front of them.
    kit.panel('floor', corners((.11, -.60, .72), (.92, -.60, .72), (.92, 1.62, .72), (.11, 1.62, .72)), None, texture=BLACK, out=up, deep=.02, metres=1)
    for x in (.105, .925):
        kit.block((x - .012, -.55, .72), (x + .012, 1.66, 1.19), BLACK, .005)
        kit.block((x - .012, .12, 1.18), (x + .012, 1.66, 1.275), BLACK, .005)
    kit.block((0, .80, .72), (.10, 1.66, 1.16), BLACK, .02)
    kit.block((0, .92, 1.155), (.085, 1.45, 1.18), DASH, .004)
    kit.block((.12, .78, 1.10), (.91, .88, 1.30), BLACK, .025)
    kit.block((.17, .872, 1.125), (.86, .892, 1.275), DASH, .004)
    kit.pipe([(.515, .86, 1.08), (.515, 1.0, 1.10)], .020, METAL)
    kit.pipe([(.375, 1.02, 1.17), (.38, 1.035, 1.09), (.44, 1.04, 1.06), (.59, 1.04, 1.06), (.65, 1.035, 1.09), (.655, 1.02, 1.17)], .015, BLACK, 12)
    kit.cushion((.515, 1.36, .86), (.62, .60, .20), SEAT, 6, folds=.010, seed=21)
    kit.cushion((.515, 1.575, 1.12), (.62, .20, .50), SEAT, -10, folds=.010, seed=22)
    kit.cushion((.515, 1.635, 1.41), (.42, .16, .24), SEAT, -8, folds=.010, seed=23)
    for x in (.21, .82):
        kit.cushion((x, 1.36, .94), (.10, .54, .20), SEAT, 3, folds=.006, seed=24)
    for x in (.39, .64):
        kit.pipe([(x, 1.53, 1.33), (x, 1.44, 1.13), (x + (.515 - x) * .4, 1.32, .97)], .012, BLACK, 6)

    # The narrow waist beside the seats, with its ribs.
    kit.block((.935, .87, .50), (1.37, 1.68, 1.17), navy, .02)
    for y in np.arange(.945, 1.66, .118):
        kit.block((.94, y - .035, 1.15), (1.385, y + .035, 1.205), 'dan_spd_blue2', .010)
    for z in np.arange(.56, 1.14, .098):
        kit.block((1.33, .875, z - .028), (1.415, 1.675, z + .028), 'dan_spd_blue2', .010)
    kit.pipe([(1.39, .90, 1.165), (1.39, 1.66, 1.165)], .018, HOT, 10, 0)

    # The rear body. Two humps run back from the seats to the engines.
    shoulder = line((1.68, 1.43, 1.222), (2.79, 1.29, 1.222), (3.57, .86, 1.175), soft=.10)
    wide = line((1.68, 1.54, .975), (2.79, 1.40, .975), (3.57, .955, .96), soft=.10)
    wide2, base = (lambda y: wide(y) * (1, 0) + (0, .72)), line((1.68, 1.43, .485), (2.79, 1.29, .49), (3.57, .86, .52), soft=.10)
    rise = line((1.6, .285, 1.300), (2.41, .255, 1.290), (3.10, .150, 1.255), (3.62, .055, 1.215), soft=.25)

    def hump(s, t):
        y, turn = 1.68 + 1.88 * t, np.pi * s
        return np.stack([.525 - .395 * np.sign(np.cos(turn)) * abs(np.cos(turn)) ** .8, y, rise(y)[..., 1] + rise(y)[..., 0] * np.sin(turn) ** .75], -1)
    ribs = lambda u, v: .013 * smooth((np.cos((v - .12) * 2 * np.pi / .052) + .2) * 3) * smooth((.62 - abs(v - .43) - .30) * 60) * smooth((.34 - abs(u - .5)) * 60)
    kit.panel('hump', hump, dict(kind='blue', patch=[(.17, .83, .08, .80, 'rust'), (.30, .80, .95, 1.35, 'rust'), (.1, .45, 1.45, 1.75, 'orange')], lines=[('v', .90, 0, 2), ('v', 1.42, 0, 2)], wear=1.4), out=up, step=.013, shape=ribs)
    kit.panel('spine', lambda s, t: np.stack([.128 * s, 1.68 + 1.86 * t, 1.365 - .15 * t - .02 * s], -1), dict(kind='blue', patch=[(0, .10, .5, .9, 'rust')], lines=[('v', .45, 0, 1), ('v', 1.0, 0, 1)]), out=up)
    kit.panel('rtop', between(lambda y: np.stack([0 * y + .925, rise(y)[..., 1] - .012], -1), shoulder, flat(1.69), flat(3.46)), dict(kind='blue', patch=[(.05, .40, .62, 1.05, 'navy'), (.0, .5, 1.2, 1.5, 'rust')], lines=[('v', .55, 0, 1), ('v', 1.12, 0, 1)], rivets=.2, wear=1.3), out=up)
    kit.panel('rflank1', between(shoulder, wide, flat(1.69), flat(3.55)), dict(kind='blue', lines=[('v', 1.1, 0, 1)], rivets=.2, wear=1.4), out=side)
    kit.panel('rflank3', between(wide2, base, flat(1.69), flat(3.55)), dict(kind='rust', lines=[('v', 1.1, 0, 1)], wear=1.6), out=side)
    kit.panel('rflank2', between(wide, wide2, flat(1.69), flat(1.86)), dict(kind='blue'), out=side)
    kit.panel('rflank2b', between(wide, wide2, flat(3.22), flat(3.55)), dict(kind='blue', wear=1.6), out=side)
    for z in np.linspace(.755, .945, 5):                                 # The long vents.
        kit.panel('vent', lambda s, t, z=z: np.stack([wide(1.86 + 1.36 * t)[..., 0] - .035 * s, 1.86 + 1.36 * t, z + .012 - .030 * s], -1), None, texture='dan_spd_blue2', out=(1, 0, .6), deep=.012, bevel=.003, gap=.001, metres=1)
    for y, w in ((2.10, .17), (2.36, .15)):                              # The open hatches with their machines.
        z = 1.236
        kit.block((1.03, y - w * .6, z - .005), (1.27, y + w * .6, z + .016), BLACK, .005)
        for x in np.arange(1.06, 1.26, .045):
            kit.pipe([(x, y - w * .5, z + .018), (x, y + w * .5, z + .018)], .010, METAL if int(x * 1000) % 2 else HOT, 8, 0)
    # The two engines.
    kit.panel('stern', corners((0, 3.565, 1.235), (.90, 3.565, 1.20), (.90, 3.565, .53), (0, 3.565, .50)), dict(kind='blue', wear=1.6, rivets=.12), out=(0, 1, 0), deep=.02)
    kit.turned([(.345, 3.52), (.345, 3.60), (.330, 3.625), (.300, 3.625), (.288, 3.60), (.288, 3.57)], (.49, 0, .85), METAL, 56, .005)
    kit.turned([(.30, 3.60), (.275, 3.575), (.240, 3.574), (.232, 3.590), (.190, 3.590), (.182, 3.574), (.12, 3.573), (.105, 3.60), (.055, 3.63), (.02, 3.635)], (.49, 0, .85), HOT, 112, .003,
               ribs=lambda turn, along, r: .008 * smooth((np.cos(turn * 28) + .3) * 3) * ((r > .185) & (r < .24)))
    for k in range(20):
        a = 2 * np.pi * k / 20
        c, s = np.cos(a), np.sin(a)
        kit.block((-.004, 3.572, .115), (.004, 3.612, .285), HOT, .001, place=lambda p, c=c, s=s: np.stack([.49 + p[:, 2] * c - p[:, 0] * s, p[:, 1], .85 + p[:, 2] * s + p[:, 0] * c], 1))
    kit.block((0, 3.55, .74), (.10, 3.60, .96), 'dan_spd_blue2', .012)
    for x in (.03, .07):
        kit.pipe([(x, 3.56, .98), (x, 3.61, 1.01), (x, 3.61, 1.12), (x, 3.56, 1.15)], .012, METAL, 8)

    # The dark body under the panels.
    a = [(-.85, 1.38), (-.6, 1.40), (.87, 1.40)]
    out_ = lambda y: float(np.interp(y, *zip(*a)))
    loft(kit, [-.86, -.6, .0, .86], lambda y: [(0, .705), (.932, .705), (.932, float(glass_out(y)[1]) - .035), (out_(y) - .01, 1.175), (out_(y) + .035, .97), (out_(y) + .035, .69), (out_(y) - .01, .515)], True)
    loft(kit, [.86, 1.3, 1.69], lambda y: [(0, .705), (.935, .705), (.935, 1.14), (1.35, 1.14), (1.35, .515)], True)
    loft(kit, list(np.linspace(1.69, 3.54, 9)), lambda y: [(0, 1.31 - .14 * (y - 1.69) / 1.85), (.16, float(rise(y)[1]) - .02), (.30, float(rise(y).sum()) - .085), (.75, float(rise(y).sum()) - .085), (.90, float(rise(y)[1]) - .055), tuple(shoulder(y) - (.045, .05)), tuple(wide(y) - (.05, .02)), tuple(wide2(y) - (.05, -.02)), tuple(base(y) - (.045, -.03))], True)
    kit.block((.13, 1.655, .72), (.92, 1.70, 1.30), BLACK, .02)
    kit.panel('belly1', corners((0, -.85, .492), (1.38, -.80, .492), (1.38, 1.68, .492), (0, 1.68, .492)), dict(kind='rust', wear=1.0, scale=.4), out=(0, 0, -1), deep=.02)
    kit.panel('belly2', between(lambda y: base(y) * (0, 1), base, flat(1.68), flat(3.55)), dict(kind='rust', wear=1.0, scale=.4), out=(0, 0, -1), deep=.02)
    return kit


def bench():
    """A bench of the Enclave: a seat between two upright slabs, and a back. All of it is grey-green metal."""
    kit = Kit('dan_bench', METAL, 1024, .0006)
    plate = lambda a, b, c, d, out, **more: kit.panel('bench', corners(a, b, c, d), dict(kind='green', wear=-1.6) | more, out=out, deep=.010, bevel=.005, gap=.001, step=.12, mirror=False)
    for side in (-1, 1):                                                  # The slabs at the ends, with their darker field at the top.
        y0, y1 = sorted((side * .60, side * .69))
        kit.block((-.20, y0 + .004, .02), (.26, y1 - .004, .526), 'dan_bench2', .004, mirror=False)
        kit.block((-.19, y0 + .012, 0), (.25, y1 - .012, .03), BLACK, .003, mirror=False)
        for y, out in ((y0, -1), (y1, 1)):
            plate((-.20, y, .02), (.26, y, .02), (.26, y, .53), (-.20, y, .53), (0, out, 0), patch=[(.06, .40, .385, .60, 'moss')], lines=[('v', .15, 0, 1)])
        plate((-.20, y0, .53), (.26, y0, .53), (.26, y1, .53), (-.20, y1, .53), (0, 0, 1), patch=[(.06, .40, -.1, .2, 'moss')])
        plate((-.20, y0, .02), (-.20, y1, .02), (-.20, y1, .53), (-.20, y0, .53), (-1, 0, 0))
        plate((.26, y0, .02), (.26, y1, .02), (.26, y1, .53), (.26, y0, .53), (1, 0, 0))
        for z in (.12, .40):
            kit.block((-.13, side * .597 - .006, z - .016), (-.10, side * .597 + .006, z + .016), METAL, .003, mirror=False)
            kit.block((.16, side * .597 - .006, z - .016), (.19, side * .597 + .006, z + .016), METAL, .003, mirror=False)
    # The seat lies on brackets between the slabs. The back stands behind it.
    kit.block((-.225, -.505, .455), (.235, .505, .492), 'dan_bench2', .004, mirror=False)
    kit.block((.243, -.505, .455), (.265, .505, .992), 'dan_bench2', .004, mirror=False)
    dish = lambda s, t: np.stack([-.24 + .48 * s, -.51 + 1.02 * t, .5 - .006 * np.sin(np.pi * s) ** .5 * np.clip(np.minimum(t, 1 - t) * 14, 0, 1)], -1)
    kit.panel('seat', dish, dict(kind='green', wear=-1.0, patch=[(.07, .41, .13, .89, 'moss')]), out=(0, 0, 1), deep=.012, bevel=.005, gap=.001, step=.04, mirror=False)
    plate((-.24, -.51, .45), (-.24, -.51, .5), (-.24, .51, .5), (-.24, .51, .45), (-1, 0, 0))
    plate((-.24, -.51, .45), (.24, -.51, .45), (.24, .51, .45), (-.24, .51, .45), (0, 0, -1))
    plate((.24, -.51, .5), (.24, -.51, 1.0), (.24, .51, 1.0), (.24, .51, .5), (-1, 0, 0), patch=[(.07, .43, .10, .92, 'moss')])
    plate((.27, -.51, .45), (.27, -.51, 1.0), (.27, .51, 1.0), (.27, .51, .45), (1, 0, 0), patch=[(.10, .48, .10, .92, 'moss')])
    kit.panel('rim', corners((.24, -.51, 1.0), (.27, -.51, 1.0), (.27, .51, 1.0), (.24, .51, 1.0)), dict(kind='green', wear=-1.2), out=(0, 0, 1), deep=.01, bevel=.004, gap=0, mirror=False)
    for y in (-.51, .51):
        kit.panel('rim', corners((.24, y, .45), (.27, y, .45), (.27, y, 1.0), (.24, y, 1.0)), dict(kind='green', wear=-1.4), out=(0, y, 0), deep=.01, bevel=.004, gap=0, mirror=False)
        kit.panel('rim', corners((-.24, y, .45), (.24, y, .45), (.24, y, .5), (-.24, y, .5)), dict(kind='green', wear=-1.4), out=(0, y, 0), deep=.01, bevel=.004, gap=0, mirror=False)
        a, b = sorted((y, np.sign(y) * .602))
        kit.block((-.13, a, .458), (.19, b, .490), METAL, .004, mirror=False)
    return kit


def rubble(export):
    """The heap of five broken stones. Each stone keeps the outline of the original one and gets a rough, worn face."""
    import room_file
    from vehicle import soft_normals
    kit = Kit('dan_rubble', METAL, fine=.004)
    for k, mesh in enumerate(room_file.read(export)[1]):
        P, F = np.asarray(mesh['points'], float), np.asarray(mesh['faces']).reshape(-1, 3)
        _, first, same = np.unique(P.round(3), axis=0, return_index=True, return_inverse=True)
        P, F = P[first], same.reshape(-1)[F]
        F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        size = float(np.ptp(P, 0).max())
        while len(F) < 1100 * min(1, .35 + size):                          # Cut every triangle into four, and soften the shape a little.
            pairs = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
            edges, at = np.unique(pairs, axis=0, return_inverse=True)
            a, b, c = (at.reshape(-1).reshape(3, -1) + len(P))
            P = np.concatenate([P, P[edges].mean(1)])
            F = np.concatenate([np.stack(x, 1) for x in ((F[:, 0], a, c), (a, F[:, 1], b), (c, b, F[:, 2]), (a, b, c))])
            near, count = np.zeros_like(P), np.zeros(len(P))
            for i, j in ((0, 1), (1, 2), (2, 0)):
                np.add.at(near, F[:, i], P[F[:, j]])
                np.add.at(near, F[:, j], P[F[:, i]])
                np.add.at(count, F[:, i], 1)
                np.add.at(count, F[:, j], 1)
            P = P + .38 * (near / np.maximum(count, 1)[:, None] - P)
        N = soft_normals(P, F)
        rng, rise = np.random.default_rng(40 + k), np.zeros(len(P))
        for wave, high in ((4, .035), (9, .022), (21, .010), (48, .005), (100, .0022)):    # Large dents first and the grain last.
            for _ in range(5):
                way = rng.normal(size=3)
                rise += high * abs(np.sin(P @ (way / np.linalg.norm(way)) * wave * rng.uniform(.7, 1.4) / max(size, .3) + rng.uniform(0, 6.3))) - high * .5
        P = P + N * (rise * size * .45)[:, None]
        N = soft_normals(P, F)
        P[:, 2] = np.where(P[:, 2] < .01, P[:, 2] - .04, P[:, 2])          # The foot stands in the ground.
        axis = abs(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])).argmax(1)
        flat, wide = P[F], np.repeat(axis[:, None], 3, 1)
        uv = np.where((wide == 0)[..., None], flat[..., [1, 2]], np.where((wide == 1)[..., None], flat[..., [0, 2]], flat[..., [0, 1]]))
        rows, at = np.unique(np.concatenate([flat.reshape(-1, 3), N[F].reshape(-1, 3), (uv.reshape(-1, 2) + .37 * k) / 1.6], 1).round(5), axis=0, return_inverse=True)
        kit.add('dan_ruin', rows[:, :3], rows[:, 3:6], rows[:, 6:], at.reshape(-1, 3), False)
    return kit


def main(export, mod, paints):
    paints.mkdir(parents=True, exist_ok=True)
    shared_paints(paints)
    for name, colour in (('dan_spd_red2', COLOUR['red']), ('dan_spd_tan2', COLOUR['tan']), ('dan_spd_teal2', COLOUR['teal']),
                         ('dan_spd_navy2', COLOUR['navy']), ('dan_spd_blue2', COLOUR['blue']), ('dan_bench2', COLOUR['green'])):
        metal(paints, name, np.asarray(colour) * .92, .50, seed=820, tile_m=1.0, wear=1.6)
    for kit, name in ((red(), 'plc_lndspdr1'), (blue(), 'plc_lndspdr2'), (bench(), 'plc_bench'), (rubble(export / 'plc_rubble.glb'), 'plc_rubble')):
        if kit.panels:
            print(name, round(kit.sheets(paints, painter)), 'pixels a metre')
        kit.write(mod / 'models' / f'{name}.glb', export / f'{name}.glb', glass=GLASS)


if __name__ == '__main__':
    main(*(Path(x) for x in sys.argv[1:4]))
