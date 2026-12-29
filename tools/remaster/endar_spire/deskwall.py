"""The smooth arches, the wall behind the desks and the window glass in the crew quarters of the Endar Spire."""
import numpy as np
import bays
import paint
import quarters
from bedwall import DARK, GLOW, PALE, STEEL, TAUPE, fixings, lamps, loft, plate, sheet, soft
from furnishings import MIDDLE
from relief import Curve, Relief, lines

WALL = 8.25
ARCH_RED, ARCH_PALE, HOOD = 'rs_archred', 'rs_archpale', 'rs_hood'
# The openings of the lamps over and under the shelf, and of the dark niche below, as (x, z).
UPPER = [(1.47, .15), (3.97, .15), (3.97, .48), (3.90, .78), (3.74, 1.09), (3.56, 1.32), (1.47, 1.32)]
LOWER = [(1.47, -.72), (3.56, -.72), (3.72, -.50), (3.86, -.23), (1.47, -.23)]


def grid_part(grid, number, texture, tile=2.0):
    """The cells of one material of a relief, as a part with its own place on the light texture."""
    got = grid.mesh(number, lambda s, v: np.stack([s, v], -1), tile_m=tile)
    if got is None:
        return []
    return [dict(texture=texture, lightmap='x', positions=got['points'], normals=got['normals'], uv=got['uv'], indices=got['faces'], own=got['uv2'])]


def arches(places=quarters.ARCHES, shift=(0, 0, 0), back=quarters.BACK):
    """The three arches. Their curve goes through the corners of the original's arch and has no corners itself. `shift` brings them to another room."""
    paints_of = {quarters.RED: ARCH_RED, quarters.PALE: ARCH_PALE, quarters.DARK: DARK, quarters.STEEL: STEEL, quarters.SHADE: 'rs_channel'}
    parts = []
    for middle, end in places:
        body, glass = quarters.arch(middle, end, back)
        for number, texture in paints_of.items():
            parts += grid_part(body, number, texture)
        for lamp in glass:
            texture = 'rs_archglow' if lamp['texture'] == 'esr_lampa' else GLOW
            uv = lamp['uv'] % 1 if texture == GLOW else lamp['uv']
            parts.append(dict(texture=texture, lightmap=None, glow=[1] * 3, positions=lamp['points'], normals=lamp['normals'],
                              uv=np.stack([np.full(len(uv), .5), uv[:, 1]], -1), indices=lamp['faces'], own=lamp['uv']))
    return [part | dict(positions=np.asarray(part['positions']) + shift) for part in parts]


def wall():
    """The wall behind the desks. The hoods, the screens and the desks stand in front of it."""
    def on(a, b, h):
        return np.stack(np.broadcast_arrays(a, WALL - h, b), -1)

    def front(a, b, h):
        return on(a, b, h + .014)

    parts = [sheet(MIDDLE, 4.40, -1.29, -1.10, ARCH_RED, on, .004), sheet(MIDDLE, 1.42, -1.10, 2.13, DARK, on), sheet(1.42, 4.75, 1.36, 2.13, DARK, on),
             sheet(1.42, 4.40, -1.10, -.76, DARK, on)]
    parts += lamps(on, UPPER, (1.42, .06), (4.80, 1.36), 4, (2.8, .74), TAUPE, PALE)
    parts += lamps(on, LOWER, (1.42, -.76), (4.70, -.16), 2, (2.7, -.47), DARK, PALE)
    # The band between both lamps has three drawers.
    parts.append(sheet(1.42, 4.80, -.16, .06, DARK, on))
    for a, b in ((1.43, 2.20), (2.215, 2.985), (3.0, 3.80)):
        parts.append(plate(a, b, -.150, .050, .014, PALE, on, .020, .004))
        parts.append(plate((a + b) / 2 - .07, (a + b) / 2 + .07, -.125, -.100, .012, STEEL, front, .009, .004))
    parts.append(plate(3.815, 4.79, -.150, .050, .014, PALE, on, .020))
    for a, b in ((1.43, 2.42), (2.435, 3.42), (3.435, 4.38)):
        parts.append(plate(a, b, -1.090, -.830, .014, PALE, on, .018))
        parts += fixings(a, b, -1.090, -.830, front)
    # The middle of the wall. The hoods and the screens hide much of it.
    for a, b, c, d in ((.612, 1.412, .40, 1.060), (MIDDLE + .006, .60, 1.075, 1.70), (.612, 1.412, 1.075, 1.70), (1.427, 2.60, 1.42, 1.70), (2.615, 3.95, 1.42, 1.70),
                       (MIDDLE + .006, .60, 1.712, 2.12), (.612, 1.412, 1.712, 2.12), (MIDDLE + .006, .125, .19, .60), (MIDDLE + .006, .60, .615, 1.060), (1.427, 2.60, 1.712, 2.12), (2.615, 3.95, 1.712, 2.12), (MIDDLE + .006, .125, -.60, .175),
                       (MIDDLE + .006, .125, -1.09, -.615), (.137, 1.412, -1.09, .30)):
        parts.append(plate(a, b, c, d, .014, PALE, on, .020))
        parts += fixings(a, b, c, d, front)
    for k in range(7):
        parts.append(plate(1.10, 1.30, -.10 + k * .030, -.086 + k * .030, .004, DARK, front, .005))
    # The round shoulder of the hood. The old one had corners along its curve.
    round_side = quarters.bow([(.142, .26), (.148, .42), (.190, .600), (.285, .745), (.455, .895), (.640, .980), (.85, 1.004), (1.00, 1.004)])
    q, n = soft([tuple(p) for p in round_side] + [(1.415, 1.004), (1.415, .26)], .010)
    hood = loft((q, n), [(0, 0), (0, .100), (-.002, .104), (-.007, .106)], HOOD, on)
    # Its edges touch the arm and the screen. They take the light from further in, or dark spots would show there.
    size = np.ptp(hood['own'][-1 - 2 * len(q):], axis=0) / np.ptp(q, axis=0)
    hood['own'] = np.clip(hood['own'], np.array([.20, .33]) * size[0], np.array([1.33, .96]) * size[0])
    parts.append(hood)
    left = [dict(s, positions=s['positions'] * [-1, 1, 1] + [2 * MIDDLE, 0, 0], normals=s['normals'] * [-1, 1, 1], indices=s['indices'][:, ::-1]) for s in parts]
    return parts + left


def reveals():
    """The inner edges of the windows. They shine pale, as on the original, where light from outside falls on them."""
    parts = []
    for bay, back in zip(quarters.SIDES, (-.85, 0, 0)):
        curve = Curve([(x + back, z) for x, z in (quarters.WALL if back else bays.ABOVE)], round_m=.03)
        middle = sum(bay) / 2
        for a, b in ((bay[0] + .09, middle - .10), (middle + .10, bay[1] - .09)):
            ring = bays.window(curve, middle, a, b, profile=[(-.046, -.066, 0), (-.060, -.235, 0)])
            got = ring.mesh(0, lambda s, v: np.stack([s, v], -1))
            parts.append(dict(texture='rs_reveal', lightmap=None, glow=[1] * 3, positions=got['points'], normals=got['normals'],
                              uv=np.full((len(got['points']), 2), .5), indices=got['faces'], own=got['uv2']))
    return parts


def panes():
    """The curved glass of the six windows. It is nearly clear, so the stars behind it stay visible."""
    parts = []
    for bay, back in zip(quarters.SIDES, (-.85, 0, 0)):
        curve = Curve([(x + back, z) for x, z in quarters.WALL], round_m=.03)
        low, high = quarters.span(curve, .57, 1.60)
        middle = sum(bay) / 2
        for a, b in ((bay[0] + .09, middle - .10), (middle + .10, bay[1] - .09)):
            zero = lambda s, v: np.zeros(np.broadcast(s, v).shape)
            glass = Relief(curve, (a + b) / 2, lines(low - .02, high + .02, .04), lines(-(b - a) / 2 - .02, (b - a) / 2 + .02, .10), lambda s, v: zero(s, v) - .085,
                           lambda s, v: zero(s, v).astype(int))
            got = glass.mesh(0, lambda s, v: np.stack([s, v], -1))
            flat = got['uv2']
            parts.append(dict(texture='rs_glass', lightmap=None, glow=[1] * 3, positions=got['points'], normals=got['normals'],
                              uv=flat / flat.max(0), indices=got['faces'], own=flat))
    return parts


def paints(folder):
    paint.enamel(folder, ARCH_RED, (.315, .108, .160), 71)
    paint.enamel(folder, ARCH_PALE, (.47, .53, .59), 72, stains=.35)
    paint.enamel(folder, 'rs_baypale', (.38, .445, .525), 74, stains=.35)   # The walls round the windows are darker than the arches.
    paint.enamel(folder, 'rs_baydark', (.29, .345, .42), 75, stains=.35)    # The side walls of the bays.
    # The side walls beside the lockers are pale at the floor and dark over the shelf. One picture covers 4 m, from 1.2 m under the room's zero.
    z = (np.arange(2048) + .5) / 2048 * 4 - 1.2
    pale = np.clip((.06 - z) / .55, 0, 1)
    pale = (pale * pale * (3 - 2 * pale))[:, None, None]
    paint.enamel(folder, 'rs_cheek', np.array([.29, .345, .42]) * (1 - pale) + np.array([.53, .56, .58]) * pale, 75, side=2048, tile_m=4.0, stains=.35)
    paint.enamel(folder, 'rs_shaded', (0.431, 0.455, 0.461), 77, stains=.35)   # The paint of the lockers in the shade of a ridge.
    paint.enamel(folder, 'rs_channel', (.022, .024, .030), 78, rough=.80, stains=.2)   # Behind the lamps overhead.
    paint.enamel(folder, 'rs_beam', (.27, .315, .375), 76, stains=.6)       # The panels under the box over the door.
    paint.enamel(folder, HOOD, (.105, .092, .118), 73, rough=.52)
    paint.lamp(folder, 'rs_reveal', (.66, .76, .88))
    # Soft shadows. V is the darkness.
    dark = ((np.arange(64) + .5) / 64)[:, None] * np.ones((1, 64))
    paint.tga(f'{folder}/rs_shadow.tga', np.concatenate([np.full((64, 64, 3), .02), .62 * dark[..., None]], -1))
    paint.tga(f'{folder}/rs_deepshade.tga', np.concatenate([np.full((64, 64, 3), .02), .90 * dark[..., None]], -1))    # For dark places on decks and walls.
    for name in ('rs_shadow', 'rs_deepshade'):
        with open(f'{folder}/{name}.txi', 'w') as f:
            f.write('decal 1\n')
    # The glass has a soft reflection of the room's lamps, and dust along its edges.
    side = 512
    u = (np.arange(side) + .5) / side
    x, y = np.meshgrid(u, u)
    edge = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    dust = .030 * np.exp(-edge / .05) * (.5 + paint.noise(side, 30, 81))
    band = sum(w * np.exp(-((x * .55 + y - c) / d) ** 2) for w, c, d in ((.060, .62, .10), (.035, .84, .035), (.022, 1.18, .07)))
    glow = band * (.8 + .4 * paint.noise(side, 5, 82)) + dust
    colour = np.broadcast_to(np.array([.62, .78, .95]), (side, side, 3))
    paint.tga(f'{folder}/rs_glass.tga', np.concatenate([colour, np.clip(glow * 1.7, 0, .33)[..., None]], -1))
    with open(f'{folder}/rs_glass.txi', 'w') as f:
        # `blending additive` would mark the mod as one that affects saves and co-op. A decal is blended by its alpha.
        f.write('decal 1\n')
