"""The junction of the Endar Spire (`m01aa_05a` in `end_m01aa`), where four corridors meet.

The brief is docs/remaster/endar-spire-junction.md. The south arm is a straight piece of the first corridor and ends at a
damaged door. The other three arms are only as long as the round corners, and the next rooms begin there. All four corners
are the corner of the crossing, turned by quarters. Lengths are metres, and the middle of the junction is the origin.
"""
import numpy as np

import bend
import corridor
import crossing
import grate
import straight
import trims
from corridor import down
from fittings import dimmed
from quarters import DARK

ROOM = 'm01aa_05a'
LEVEL = .47                         # The brightness of the whole room.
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
SWAP = crossing.SWAP | {'h2_frame': 'h2_redwall', 'rs_pipe': 'rs_junctpipe', 'rs_palepipe': 'rs_junctpale'}      # Little light reaches the pipes over the middle, so their paint is brighter.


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
    joint = [down('rs_iron', -4.95, 4.95, *sorted((side * 1.09, side * 1.138)), 2.084, 2.12) for side in (-1, 1)]     # Over the joints beside the openings.
    along = corridor.red_plates((SOUTH, -3.87), WELLS) + [plate(-1.19, 1.19), plate(3.85, BACK)] + joint       # The plates reach into the frames of the openings, so that no slit is left.
    along += straight.ceiling_end(SOUTH, 1) + straight.ceiling(ARM, STRETCHES, RIBS, WELLS + INNER)
    along.append(trims.block('rs_iron', (SOUTH - 1.0, -3.1, -1.5), (SOUTH - .93, 3.1, 2.0), (1, 2), .003))    # Behind the door, which never opens.
    across = joint + [plate(-6.045, -BACK, 1.168), plate(-BACK, -3.85), plate(-1.19, -1.139), plate(1.139, 1.19)]    # It reaches into the west corridor, up to the first opening there.
    for a, b in INNER:
        across += corridor.well(a, b)
    return [arm(part) for part in along] + [turned(part, 0) for part in across]


def grates():
    """The grates on both sides of the south arm and round the four corners."""
    return [arm(part) for part in straight.grates(ARM)] + corner_grates(range(4))


def corner_grates(quarters):
    """The grates round some of the corners. Their number is one higher than the one that `in_corner` gives the same corner."""
    # The inner side of the curved corridor has the same corner. Its bend begins at bend.A.
    middle = bend.CENTRE + BACK
    ring = grate.strip(bend.A, bend.B, BACK / (BACK - 2.345))
    ring += [trims.block(texture, (bend.A, d0, low), (bend.B, d1, high), (2, 1), .003) for d0, d1, texture, low, high in bend.RAILS]
    ring = [bend.bent(part) for part in ring]
    return [turned(part, n, middle) for n in quarters for part in ring]


def door_wall():
    """The wall and the lamps round the south door, at the end of the south arm."""
    return [turned(part, 2, (0, SOUTH)) for part in straight.door_end()]


def housings(original):
    return corridor.housings(original, [(side, a, b) for side in (-1, 1) for a, b in RIBS], (
        lambda p: np.c_[p[:, 1] - MIDDLE[1], MIDDLE[0] - p[:, 0], p[:, 2]], lambda p: np.c_[MIDDLE[0] - p[:, 1], p[:, 0] + MIDDLE[1], p[:, 2]]))


def lamps_in_place(stand):
    ring = crossing.round_line(crossing.Corner(crossing.TURNS[0]))
    return [arm(part) for part in straight.lamps(ARM, STRETCHES, RIBS, stand)] + [in_corner(n)(part) for n in range(4) for part in ring]


def stains(mesh):
    """The scorch marks on the walls. They lie on the raised faces of the new panels."""
    normals = np.asarray(mesh['normals'], float)
    return [dict(texture=mesh['texture'], lightmap=True, new=True, positions=np.asarray(mesh['points'], float) + normals * .026, normals=normals, uv=np.asarray(mesh['uv'], float),
                 indices=np.asarray(mesh['faces']).reshape(-1, 3))]


def flat(original):
    """All flat parts, in the room. `original` holds the meshes of the original room."""
    boxes, stand = housings(original)
    return [deck_shade()] + boxes + ceiling() + grates() + door_wall() + lamps_in_place(stand) + [arm(part) for part in straight.shades(STRETCHES)] + [
        in_corner(n)(part) for n in range(4) for part in crossing.corner_shade(crossing.Corner(crossing.TURNS[0]))]


def deck_shade():
    """The soft dark ring on the deck round the middle of the junction. The original paints it there."""
    r, w = np.meshgrid(np.linspace(0, 3.6, 25), np.linspace(0, 2 * np.pi, 65), indexing='ij')
    n = (np.arange(24)[:, None] * 65 + np.arange(64)).reshape(-1, 1)
    points = np.stack([r * np.cos(w) + MIDDLE[0], r * np.sin(w) + MIDDLE[1], np.full(r.shape, -1.2695)], -1).reshape(-1, 3)
    keep = np.interp(r, [0, .6, 1.2, 1.6, 2.0, 2.4, 2.9, 3.5], [1, 1, .91, .80, .77, .80, .89, 1])
    return dict(texture='rs_deepshade', lightmap=False, new=True, positions=points, normals=np.tile([0.0, 0, 1], (len(points), 1)),
                uv=np.c_[np.full(len(points), .5), np.clip(dimmed(keep), .02, .98).ravel()], indices=np.concatenate([n + [0, 65, 66], n + [0, 66, 1]]))


def lights(offset):
    """One light for every lamp."""
    out = []
    turn = lambda v: np.array([-v[1], v[0], v[2]], float)

    def lamp(x, d, z, colour, radius, aim, way=(1, 0, 0), half=0.0, air=0):
        """A lamp in the frame of the south arm."""
        out.append(dict(at=turn((x, d, z)) + [*MIDDLE, 0] + offset, colour=colour, radius=radius, aim=turn(aim), cone=0, way=turn(way), half=half, air=air))

    straight.lights(lamp, ARM, STRETCHES, RIBS)
    straight.door_lights(lambda x, d, z, colour, *rest: lamp(x, d, z, colour * 1.6, *rest), SOUTH, 1)          # The soft shadows on the wall take some of this light away.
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


def paints(folder):
    """The brighter pipes of this ceiling."""
    corridor.tinted(folder, 'rs_iron', 'rs_junctpipe', (2.35, 2.17, 1.95))
    corridor.tinted(folder, 'rs_shaded', 'rs_junctpale', (1.86, 1.80, 1.74))
