"""The straight corridors of the Endar Spire that come after the curved one.

Everything lies in the frame of corridor.py. X runs along the corridor and Y is the distance from its middle. A corridor is
given by its two ends, by its stretches of wall as (from, to, number of panels), and by its ribs and ceiling openings as
(from, to). `dead(kind, side, x)` tells whether a lamp is out. The kinds are 'line' for the lamps in the wall, 'tall' and
'small' for those of a rib, and 'ceiling' for the lines of light overhead. Lengths are metres.
"""
import numpy as np

import bend
import carried
import corridor
import crossing
import trims
from corridor import PLAIN, UPPER, down
from fittings import over_faces, over_lamps
from lamps import UP

WHITE = bend.WHITE
burning = lambda kind, side, x: False
# The share of its brightness that the wall round a door keeps at each height, measured on the original's hall.
WALL_SHADE = [(-1.28, .42), (-.96, .52), (-.67, .74), (-.39, .87), (0, 1), (.75, 1), (1.03, .88), (1.32, .60), (1.60, .47), (2.26, .42)]


def panels(stretches):
    """The ends of every panel."""
    return [(x0, x1) for a, b, count in stretches for x0, x1 in zip(np.linspace(a, b, count + 1), np.linspace(a, b, count + 1)[1:])]


def ceiling(ends, stretches, ribs, wells):
    """The openings, the dark channels and the cornices."""
    out = [part for a, b in wells for part in corridor.well(a, b)]
    for side in (-1, 1):
        out += corridor.channel(side, *ends, panels(stretches) + ribs)
    return out


def ceiling_end(x, way):
    """The end of the ceiling over a door. `way` is 1 if the corridor lies towards higher X."""
    return [down(PLAIN, *sorted((x - way * .06, x + way * .035)), -2.66, 2.66, 1.635, 1.78), trims.block('rs_iron', (x - .04, -2.70, 1.95), (x + .04, 2.70, 2.42), (0, way), .003)]


def door_end(both=True):
    """The wall round a door at the north end of a corridor, with the lamps in the doorway.

    The inner edge of the wall is the origin of Y, and Y runs north. `both` adds the far half of the doorway. Leave it out if the
    room behind the door is also remade, because that room brings it. Two far halves would cover the walls of the two rooms."""
    out = []
    for part in carried.corridor('crossing'):
        points, faces = part['positions'], part['indices']
        number = carried.pieces(points, faces)
        for n in np.unique(number):
            used, own = np.unique(faces[number == n], return_inverse=True)
            p = points[used]
            low, high = p.min(0), p.max(0)
            if not both and low[1] > crossing.NORTH + .5:
                continue
            wall = part['texture'] in ('h2_kick', 'h2_pearl', 'h2_hull', 'h2_frame') and low[1] > 16.9
            if wall or part['texture'] == 'h2_footing' and low[1] > 15 or low[1] > 17.1:
                out.append(part | dict(positions=p - [crossing.CENTRE, crossing.NORTH, 0], normals=part['normals'][used], uv=part['uv'][used], indices=own.reshape(-1, 3), new=True))
    keep = lambda p: np.interp(p[:, 2], *zip(*WALL_SHADE))      # The pale sheet also lies behind the red fields, so its shadow covers them too.
    front = [part for part in out if part['texture'] in ('h2_pearl', 'h2_hull') and part['positions'][:, 1].min() < .1 and np.ptp(part['positions'][:, 0]) > .5]
    return out + [over_faces(part, (0, -1, 0), keep) for part in front]


def grates(ends, sides=(-1, 1)):
    """The grates beside the deck."""
    bar, out, (a, b) = bend.grate_bar(), [], ends
    count = round((b - a) / .1059)
    for side in sides:
        for x in a + (np.arange(count) + .5) * (b - a) / count:
            out.append(bar | dict(positions=bar['positions'] * [side, side, 1] + [x, 0, 0], normals=bar['normals'] * [side, side, 1]))
        for d0, d1, texture, low, high in bend.RAILS:
            out.append(trims.block(texture, (a, min(side * d0, side * d1), low), (b, max(side * d0, side * d1), high), (2, 1), .003))
    return out


def lamps(ends, stretches, ribs, stand, dead=burning, sides=(-1, 1)):
    """All lamps. `stand` comes from `corridor.housings`."""
    kits, out, (a, b) = crossing.lamp_kits(), [], ends
    count = round((b - a) / 1.178)
    for side in sides:
        for x0, x1 in panels(stretches):
            x = (x0 + x1) / 2
            for kit, wide in (('line', 1.0725), ('back', 4.29)):
                out += crossing.lamp_at(kits[kit], side, x, (x1 - x0) / wide, dead('line', side, x))
        for x0, x1 in ribs:
            x = (x0 + x1) / 2
            out += crossing.lamp_at(crossing.rib_lamp(kits['rib'], stand[side, x0]), side, x, 1, lambda part: dead('small' if part['positions'][:, 2].min() > 1 else 'tall', side, x))
        for x in a + (np.arange(count) + .5) * (b - a) / count:
            out += crossing.lamp_at(kits['ceiling'], side, x, (b - a) / count / 1.178, dead('ceiling', side, x))
    return out


def shades(stretches, sides=(-1, 1)):
    """The shadow over the lines of lamps in the walls."""
    return over_lamps(UPPER, [(side, *run) for side in sides for run in stretches], lambda side, x: False)


def lights(lamp, ends, stretches, ribs, dead=burning, sides=(-1, 1)):
    """One light for every lamp that burns. `lamp` places it."""
    a, b = ends
    count = round((b - a) / 2.36)
    for side in sides:
        for x in a + (np.arange(count) + .5) * (b - a) / count:
            if not dead('ceiling', side, x):
                lamp(x, side * 1.26, 1.90, WHITE * 1.3, 4.6, (0, 0, -1), half=(b - a) / count / 2, air=.3)
        for low, high, _ in stretches:
            number = 3 if high - low > 3 else 1
            for x in low + (np.arange(number) + .5) * (high - low) / number:
                if not dead('line', side, x):
                    lamp(x, side * 4.86, .31, WHITE * .85, 3.0, (0, -side, 0), half=.9 if number == 1 else .7, air=.2)
                    lamp(x, side * 4.45, .20, WHITE * .34, 2.4, (0, -side * .5, -.87), half=.7)
        for low, high in ribs:
            x = (low + high) / 2
            if not dead('tall', side, x):
                lamp(x, side * 4.45, .32, WHITE * .75, 2.4, (0, -side, 0), UP, .45, air=.3)
            if not dead('small', side, x):
                lamp(x, side * 3.62, 1.52, WHITE * .5, 2.2, (0, -side * .4, -.92), half=.2)


def door_lights(lamp, x, way):
    """The lights that shine on a door. `way` is 1 if the corridor lies towards higher X."""
    for side in (-1, 1):
        lamp(x + way * 1.5, side * 1.26, 1.80, WHITE * .55, 3.4, (-.85 * way, 0, -.53), (0, 1, 0), .3)
        lamp(x + way * 1.3, side * 3.1, .2, WHITE * .80, 2.6, (-way, 0, 0), UP, .5)
    lamp(x + way * 2.2, 0, .5, WHITE * 1.0, 3.6, (-way, 0, -.1), (0, 1, 0), 1.6)            # The deck and the lamps light the door.
