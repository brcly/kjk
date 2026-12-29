"""The junction of the Endar Spire (`m01aa_05a` in `end_m01aa`), where four corridors meet.

The brief is docs/remaster/endar-spire-junction.md. The south arm is a straight piece of the first corridor and ends at a
damaged door. The other three arms are only as long as the round corners, and the next rooms begin there. All four corners
are the corner of the crossing, turned by quarters. Lengths are metres, and the middle of the junction is the origin.
"""
import numpy as np

import bend
import carried
import corridor
import crossing
import trims
from corridor import PLAIN, UPPER, down
from fittings import over_lamps
from lamps import UP
from quarters import DARK

ROOM = 'm01aa_05a'
LEVEL = .40                         # The brightness of the whole room.
WHITE = bend.WHITE
BACK = crossing.BACK
MIDDLE = np.array([.385, .165])     # The middle of the junction in the room.
# The south arm in the frame of corridor.py. X runs from the door at the south end to the north, and Y to the west.
SOUTH = -14.415
ARM = (SOUTH, -BACK)
STRETCHES = [(SOUTH, -12.295, 2), (-11.865, -7.575, 4), (-7.145, -BACK, 2)]
RIBS = [(-12.295, -11.865), (-7.575, -7.145)]
INNER = [(-3.87, -1.17), (1.17, 3.87)]             # The openings of the ceiling next to the middle, on both axes.
WELLS = [(-13.355, -10.805), (-8.635, -6.085)]     # The openings over the south arm.
SWAP = crossing.SWAP | {'h2_frame': 'h2_redwall'}


def turned(part, quarters=1, back=(0, 0)):
    """Moves a part so that `back` is the origin, turns it by quarters and brings it to its place in the room."""
    key = 'positions' if 'positions' in part else 'points'
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][quarters % 4]
    turn = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])
    return part | {key: (np.asarray(part[key], float) - [*back, 0]) @ turn + [*MIDDLE, 0], 'normals': np.asarray(part['normals'], float) @ turn}


def arm(part):
    """A part from the frame of corridor.py in the south arm."""
    return turned(part)


def in_corner(quarters):
    """The way of a part of the crossing's southern corner to one of the four corners here."""
    return lambda part: turned(part, quarters, (crossing.CENTRE, crossing.AXIS))


def pipes():
    """The pipes over the south arm and over the openings, by the quarters by which they turn."""
    rng, along, across = np.random.default_rng(53), [], []
    for a, b in WELLS + INNER:
        along += corridor.well_pipes(rng, a, b)
    for a, b in INNER:
        across += corridor.well_pipes(rng, a, b)
    for side in (-1, 1):
        for y, radius in corridor.CHANNEL:
            along += corridor.pipe(rng, *ARM, side * y, 2.35 - radius, radius, DARK, DARK)
    return bend.pale_pipes(along), bend.pale_pipes(across)


def groups():
    """All curved shapes, each group with the way that brings its meshes to their place."""
    along, across = pipes()
    corner = crossing.Corner(crossing.TURNS[0])
    return [(bend.straight_walls(STRETCHES, RIBS, [ARM]) + along, lambda mesh: arm(corridor.turned(mesh))), (across, lambda mesh: turned(corridor.turned(mesh), 0))] + [
        (bend.pale_pipes(crossing.corner_wall(corner) + crossing.fill(corner)), in_corner(n)) for n in range(4)]       # Every corner needs shapes of its own, because each shape gets one place on the light texture.


def ceiling():
    """The flat parts of the ceiling along the south arm and across it."""
    plate = lambda a, b, half=1.14: down('rs_redplate', a, b, -half, half, 1.700, 1.728, .004)
    joint = [down('rs_iron', -4.95, 4.95, *sorted((side * 1.09, side * 1.21)), 2.084, 2.12) for side in (-1, 1)]     # Over the joints beside the openings.
    along = corridor.red_plates((SOUTH, -3.87), WELLS) + [plate(-1.19, 1.19), plate(3.85, BACK)] + joint       # The plates reach into the frames of the openings, so that no slit is left.
    along += [down(PLAIN, SOUTH - .06, SOUTH + .035, -2.66, 2.66, 1.635, 1.78), trims.block('rs_iron', (SOUTH - .04, -2.70, 1.95), (SOUTH + .04, 2.70, 2.42), (0, 1), .003)]
    along.append(trims.block('rs_iron', (SOUTH - 1.0, -3.1, -1.5), (SOUTH - .93, 3.1, 2.0), (1, 2), .003))    # Behind the door, which never opens.
    for a, b in WELLS + INNER:
        along += corridor.well(a, b)
    spans = [(x0, x1) for a, b, count in STRETCHES for x0, x1 in zip(np.linspace(a, b, count + 1), np.linspace(a, b, count + 1)[1:])] + RIBS
    for side in (-1, 1):
        along += corridor.channel(side, *ARM, spans)
    across = joint + [plate(-6.045, -BACK, 1.168), plate(-BACK, -3.85), plate(-1.19, -1.139), plate(1.139, 1.19)]                      # It reaches into the west corridor, up to the first opening there.
    for a, b in INNER:
        across += corridor.well(a, b)
    return [arm(part) for part in along] + [turned(part, 0) for part in across]


def grates():
    """The grates on both sides of the south arm and round the four corners."""
    bar, out, a, b = bend.grate_bar(), [], *ARM
    count = round((b - a) / .1059)
    rails = ((2.151, 2.206, 'h2_alloy', -1.355, -1.273), (2.482, 2.537, 'h2_alloy', -1.355, -1.273), (2.142, 2.62, 'h2_iron', -1.378, -1.345))
    for side in (-1, 1):
        for x in a + (np.arange(count) + .5) * (b - a) / count:
            out.append(arm(bar | dict(positions=bar['positions'] * [side, side, 1] + [x, 0, 0], normals=bar['normals'] * [side, side, 1])))
        for d0, d1, texture, low, high in rails:
            out.append(arm(trims.block(texture, (a, min(side * d0, side * d1), low), (b, max(side * d0, side * d1), high), (2, 1), .003)))
    # The inner side of the curved corridor has the same corner. Its bend begins at bend.A.
    middle = bend.CENTRE + BACK
    scale = BACK / (BACK - 2.345)
    count = round((bend.B - bend.A) / scale / .1059)
    ring = [bar | dict(positions=bar['positions'] * [scale, 1, 1] + [x, 0, 0]) for x in bend.A + (np.arange(count) + .5) * (bend.B - bend.A) / count]
    ring += [trims.block(texture, (bend.A, d0, low), (bend.B, d1, high), (2, 1), .003) for d0, d1, texture, low, high in rails]
    ring = [bend.bent(part) for part in ring]
    return out + [turned(part, n, middle) for n in range(4) for part in ring]


def door_wall():
    """The wall and the lamps round the south door. They are the north end of the crossing, turned round."""
    out = []
    for part in carried.corridor('crossing'):
        points, faces = part['positions'], part['indices']
        number = carried.pieces(points, faces)
        for n in np.unique(number):
            used, own = np.unique(faces[number == n], return_inverse=True)
            low = points[used].min(0)
            if low[1] > 17.1 or part['texture'] == 'h2_footing' and low[1] > 15:
                piece = part | dict(positions=points[used], normals=part['normals'][used], uv=part['uv'][used], indices=own.reshape(-1, 3), new=True)
                # The wall stands at the end of the south arm.
                out.append(turned(piece, 2, (crossing.CENTRE, crossing.NORTH + SOUTH)))
    return out


def housings(original):
    return corridor.housings(original, [(side, a, b) for side in (-1, 1) for a, b in RIBS], (
        lambda p: np.c_[p[:, 1] - MIDDLE[1], MIDDLE[0] - p[:, 0], p[:, 2]], lambda p: np.c_[MIDDLE[0] - p[:, 1], p[:, 0] + MIDDLE[1], p[:, 2]]))


def lamps_in_place(stand):
    kits, out = crossing.lamp_kits(), []
    for side in (-1, 1):
        for a, b, count in STRETCHES:
            at = np.linspace(a, b, count + 1)
            for x0, x1 in zip(at, at[1:]):
                for kit, wide in (('line', 1.0725), ('back', 4.29)):
                    out += crossing.lamp_at(kits[kit], side, (x0 + x1) / 2, (x1 - x0) / wide)
        for a, b in RIBS:
            out += crossing.lamp_at(crossing.rib_lamp(kits['rib'], stand[side, a]), side, (a + b) / 2)
        a, b = ARM
        for x in a + (np.arange(8) + .5) * (b - a) / 8:
            out += crossing.lamp_at(kits['ceiling'], side, x, (b - a) / 8 / 1.178)
    ring = crossing.round_line(crossing.Corner(crossing.TURNS[0]))
    return [arm(part) for part in out] + [in_corner(n)(part) for n in range(4) for part in ring]


def shades():
    """The shadow over the line of lamps."""
    return [arm(part) for part in over_lamps(UPPER, [(side, *run) for side in (-1, 1) for run in STRETCHES], lambda side, x: False)]


def stains(mesh):
    """The scorch marks on the walls. They lie on the raised faces of the new panels."""
    normals = np.asarray(mesh['normals'], float)
    return [dict(texture=mesh['texture'], lightmap=True, new=True, positions=np.asarray(mesh['points'], float) + normals * .026, normals=normals, uv=np.asarray(mesh['uv'], float),
                 indices=np.asarray(mesh['faces']).reshape(-1, 3))]


def flat(original):
    """All flat parts, in the room. `original` holds the meshes of the original room."""
    boxes, stand = housings(original)
    return boxes + ceiling() + grates() + door_wall() + lamps_in_place(stand) + shades()


def lights(offset):
    """One light for every lamp."""
    out, (a, b) = [], ARM
    turn = lambda v: np.array([-v[1], v[0], v[2]], float)

    def lamp(x, d, z, colour, radius, aim, way=(1, 0, 0), half=0.0, air=0):
        """A lamp in the frame of the south arm."""
        out.append(dict(at=turn((x, d, z)) + [*MIDDLE, 0] + offset, colour=colour, radius=radius, aim=turn(aim), cone=0, way=turn(way), half=half, air=air))

    for side in (-1, 1):
        for x in a + (np.arange(4) + .5) * (b - a) / 4:
            lamp(x, side * 1.26, 1.90, WHITE * 1.3, 4.6, (0, 0, -1), half=(b - a) / 8, air=.3)
        for low, high, _ in STRETCHES:
            count = 3 if high - low > 3 else 1
            for x in low + (np.arange(count) + .5) * (high - low) / count:
                lamp(x, side * 4.86, .31, WHITE * .85, 3.0, (0, -side, 0), half=.9 if count == 1 else .7, air=.2)
                lamp(x, side * 4.45, .20, WHITE * .34, 2.4, (0, -side * .5, -.87), half=.7)
        for low, high in RIBS:
            lamp((low + high) / 2, side * 4.45, .32, WHITE * .75, 2.4, (0, -side, 0), UP, .45, air=.3)
            lamp((low + high) / 2, side * 3.62, 1.52, WHITE * .5, 2.2, (0, -side * .4, -.92), half=.2)
        lamp(SOUTH + 1.5, side * 1.26, 1.80, WHITE * .55, 3.4, (-.85, 0, -.53), (0, 1, 0), .3)
        lamp(SOUTH + 1.3, side * 3.1, .2, WHITE * .80, 2.6, (-1, 0, 0), UP, .5)
    lamp(SOUTH + 2.2, 0, .5, WHITE * 1.0, 3.6, (-1, 0, -.1), (0, 1, 0), 1.6)            # The deck and the lamps light the door.
    for x, d in ((0, 2.6), (0, -2.6), (2.6, 0), (-2.6, 0), (-7.4, 0), (-12.1, 0)):       # The deck throws light up into the openings of the ceiling.
        lamp(x, d, -.9, WHITE * (.60 if x > -5 else .17), 3.6, (0, 0, 1), half=.8)
    for x, d in ((0, 0), (1.6, 0), (-1.6, 0)):                                           # The round lines of light meet over the middle of the deck.
        lamp(x, d, 1.55, WHITE * .15, 4.6, (0, 0, -1), (0, 1, 0), 1.0, air=.2)
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):       # The round lines of light.
        for w in np.radians((15, 45, 75)):
            r = BACK - 1.26
            out.append(dict(at=np.array([sx * (BACK - r * np.cos(w)), sy * (BACK - r * np.sin(w)), 1.90]) + [*MIDDLE, 0] + offset, colour=WHITE * .9, radius=4.4, aim=np.array([0, 0, -1.0]), cone=0,
                            way=np.array([-sx * np.sin(w), sy * np.cos(w), 0]), half=.9, air=.3))
    return out


# Where the original's own lamps go dark.
DARKENED = [(corridor.SHIP_LAMPS, (.385 + x, .165 + y, .3), r) for x, y, r in [(0, 0, 5.0), (0, -7.0, 5.9), (0, -12.0, 5.9)] + [(x, y, 2.6) for x in (-3.4, 3.4) for y in (-3.4, 3.4)]]
