"""The power hall of the Endar Spire (`m01ab_11a` in `end_m01ab`), between the cargo hall and the escape pods.

The brief is docs/remaster/endar-spire-power.md. The outline, the arches, the ceiling and both ends are those of the transfer
station, so station.py builds them. The long console with its chairs, the windows and the black slats came along from the first
version. Lengths are metres.
"""
import numpy as np

import bridge
import carried
import corridor
import deskwall
import laststand
import paint
import station
import trims
from bedwall import GLOW
from fittings import DARK, louvred
from lamps import ACROSS, ALONG, UP
from station import WHITE

ROOM = 'm01ab_11a'
SHIFT = np.array([.120, -.517, 1.27])      # From the space of the transfer station to the space of this room.
MIDDLE = station.MIDDLE + SHIFT[0]
LEVEL = .327                                # The brightness of the whole room.
BAYS = [(low + SHIFT[1], high + SHIFT[1]) for low, high in station.BAYS]
STRIP = [(5.196, 1.090), (5.228, 1.384)]   # The red strip in the two bays beside the console. They are less deep than the south bays.
UPPER = [(5.206, 1.768), (5.140, 2.053), (4.981, 2.379), (4.802, 2.613)]       # The panels with slats over it, in the west.
OVER = [(4.770, 2.622), (4.382, 2.965)]    # The pale panels over those.
WARM = np.array([1.0, .96, .80])
ARCHES = [y + SHIFT[1] for y in station.ARCHES]


def moved(part):
    texture = laststand.PALE if part['texture'] == deskwall.ARCH_PALE else part['texture']       # The bands on the arches are nearly white here.
    return part | dict(texture=texture, positions=np.asarray(part['positions'], float) + SHIFT)


def ours(texture, low, high):
    """Whether a piece of the transfer station also stands here. The numbers are in the space of the transfer station."""
    middle = (low + high) / 2
    out = abs(middle[0] - station.MIDDLE)
    if out < 1.75 and -5 < middle[1] < 4.6 and low[2] > -1.30 and high[2] < 1.75 and middle[2] < 1.0 or high[2] - low[2] > 1.5 and high[0] - low[0] < .5 and out < .4:
        return texture in ('rs_statdeck', 'rs_deepshade')                                  # The table, its drum and its poles.
    if low[1] > 7.90:
        return False                                                     # The cargo hall brings its own ring of lamps.
    if texture == 'rs_shadow' and out > 4 and (low[1] > -3 or low[0] > 4):
        return False
    if out > 4.1 and high[2] < 2.4 and low[2] > 1.60 and low[1] > -3 and high[1] < 6:
        return False                                                     # The ceiling ends at the beams here.
    for n, (y0, y1) in enumerate(station.BAYS):
        if out > 3.95 and low[1] > y0 - .06 and high[1] < y1 + .06 and middle[2] < 1.75:
            if n:
                return False
            if middle[2] > .1 or texture == 'rs_walkway':                # The lamps of the south bays, and the grate.
                return middle[0] < 0 and texture in ('rs_panels', 'rs_shadow')
    if texture == 'h2_iron' and low[2] > 1.4 and high[2] - low[2] > .8 and max(high[:2] - low[:2]) < .10:      # What is left of the poles over the table of the station.
        return False
    return True


def shared():
    """The parts of the transfer station that this room has too."""
    out = []
    for part in station.kept() + station.arches() + station.closed(False) + station.shades() + [station.deck_shade(deck_light)]:
        points, faces = part['positions'], part['indices']
        number = carried.pieces(points, faces)
        stays, dead = np.ones(len(faces), bool), np.zeros(len(faces), bool)
        for n in np.unique(number):
            p = points[np.unique(faces[number == n])]
            low, high = p.min(0), p.max(0)
            stays[number == n] = ours(part['texture'], low, high)
            dead[number == n] = part['texture'] == GLOW and low[2] > 1 and high[0] - low[0] > 1.5
        if (stays & ~dead).any():
            out.append(part | dict(indices=faces[stays & ~dead]))
        if (stays & dead).any():                                          # The lamps under the arches are out.
            out.append(part | dict(texture='rs_deadglass', lightmap=True, new=True, indices=faces[stays & dead]))
    return [moved(part) for part in out]


def parts():
    """Everything in the room that is not a curved wall."""
    slats = [part | dict(positions=part['positions'] - laststand.SHIFT + SHIFT) for part in laststand.slats()]
    return shared() + slats + beams() + [printed(part) for whole in carried.corridor('power') for lamp in lined(whole) for slope in slopes(lamp) for part in console_tops(slope)]


def beams():
    """The pale beams between the ceiling and the walls beside the console, and the cover over the south window."""
    out = [trims.block('h2_iron', (5.36, BAYS[0][0], 2.965), (5.66, BAYS[0][1], 3.10), (0, 1))]
    out.append(station.sheet('rs_standgrey', [(-5.60, BAYS[0][0], 2.55), (-5.60, BAYS[0][1], 2.55), (-5.06, BAYS[0][1], 3.01), (-5.06, BAYS[0][0], 3.01)], (.65, 0, -.76)))     # Behind the upper edge of the south-west bay.
    for low, high in BAYS[1:]:
        out += [trims.block('rs_worn', (4.336, low, 2.972), (4.61, high, 3.45), (2, -1), .006), trims.block('rs_worn', (-4.25, low, 2.972), (-3.983, high, 3.45), (2, -1), .006)]
    return [part | dict(new=True) for part in out] + [moved(part) for part in station.corners()]


def deck_light(x, y):
    """The share of its brightness that the deck keeps, in the space of the transfer station. The lamps of the console make it brighter at both ends."""
    ends = np.exp(-((y + 5.0) / 1.2) ** 2) + np.exp(-((y - 5.2) / 1.2) ** 2)
    north = np.interp(y, (3.6, 5.6), (1, .55))              # The deck in front of the north door lies in the dark.
    return np.clip((.72 + .16 * ends * np.exp(-(x / 2.0) ** 2)) * north, 0, 1)


def lined(part):
    """The large lamps at both ends of the console get glass with fine lines. All other parts stay as they are."""
    if part['texture'] != GLOW:
        return [part]
    points, faces = part['positions'], part['indices']
    number = carried.pieces(points, faces)
    large = np.zeros(len(faces), bool)
    for n in np.unique(number):
        large[number == n] = points[np.unique(faces[number == n])][:, 2].min() > .3
    lines = np.c_[(points[:, 0] + points[:, 1]) / 1.2, (points[:, 2] - .51) / .46]
    return [part | dict(indices=faces[~large]), part | dict(texture='rs_lineglass', new=True, uv=lines, indices=faces[large])]


def slopes(part):
    """The pale panels under the windows are smaller than in the first version, so that wide brown strips show between them, as in the original."""
    if part['texture'] != laststand.GREY:
        return [part]
    points, faces, out = part['positions'].copy(), part['indices'], []
    number, chosen = carried.pieces(points, faces), np.zeros(len(faces), bool)
    for n in np.unique(number):
        used = np.unique(faces[number == n])
        p = points[used]
        low, high = p.min(0), p.max(0)
        if abs(p[:, 0] - station.MIDDLE).min() < 5 or abs(high[1] - low[1] - .73) > .03 or abs(high[2] - low[2] - .92) > .03:
            continue
        order = np.argsort(p[:, 2])
        curve = lambda z: np.interp(z, *np.array([(q[:, 2].mean(), q[:, 0].mean()) for q in np.array_split(p[order], 12)]).T)
        z = .615 + (p[:, 2] - .63) * .73 / .92
        points[used] = np.c_[p[:, 0] + curve(z) - curve(p[:, 2]), (low[1] + high[1]) / 2 + (p[:, 1] - (low[1] + high[1]) / 2) * .63 / .73, z]
        chosen |= number == n
    pale = part | dict(texture=bridge.WHITEROOF, new=True, positions=points, uv=points[:, 1:] / 2, indices=faces[chosen])
    return [part | dict(indices=faces[~chosen]), pale] if chosen.any() else [part]


def printed(part):
    """The pressed lines of the ceiling, which the original also has on the low panels and on the ends of the console."""
    if part['texture'] != laststand.GREY:
        return part
    points, up = part['positions'], abs(part['normals'][:, 2:]) > .9
    along = np.hypot(points[:, 0] - MIDDLE, points[:, 2] * 1.4)
    return part | dict(uv=np.where(up, points[:, :2], np.c_[points[:, 1], along]) * station.LINES)


def console_tops(part):
    """The pale blocks of the long console get the grey plates with pressed lines that the original shows there."""
    if part['texture'] != 'rs_worn':
        return [part]
    middle = part['positions'][part['indices']].mean(1)
    chosen = (abs(middle[:, 0] - MIDDLE) < 1.35) & (abs(middle[:, 1] + .4) < 4.4) & (middle[:, 2] > .02) & (middle[:, 2] < 1.25)
    if not chosen.any():
        return [part]
    return [part | dict(indices=part['indices'][~chosen]), printed(part | dict(texture=laststand.GREY, new=True, indices=part['indices'][chosen]))]


def strip(curve, x0, x1, kind=corridor.MAROON, high=.014):
    """A piece of the red strip with one long raised field. The pale panels over the lockers have a sunken one."""
    y, half = -(x0 + x1) / 2, (x1 - x0) / 2
    line = corridor.rounded(.16 * curve.length, .84 * curve.length, -half + .07, half - .07, .045, 4, .2)
    return [corridor.plate(curve, x0 + .004, x1 - .004, 0, 0, kind, kind, -.06),
            corridor.Rim(curve, y, line, [(.014, -.0005, DARK), (.008, .001, kind), (0, high, kind), (-.05, high, kind)], kind)]


def groups():
    """The low lockers of the south bays, the red strips of all bays, and the panels with slats in the west."""
    walls = []
    for side in (-1, 1):
        for low, high in BAYS[1:]:
            edges = np.linspace(-high, -low, 5)                           # The walls run from north to south.
            for x0, x1 in zip(edges, edges[1:]):
                if side < 0:
                    walls += corridor.door(louvred, corridor.wall(UPPER, side), x0, x1)
            for x0, x1 in zip(edges[::2], edges[2::2]):
                walls += strip(corridor.wall(STRIP, side), x0, x1)
                if side < 0:
                    walls += strip(corridor.wall(OVER, side), x0, x1, corridor.HULL)
    south = station.groups({side: station.BAYS[:1] for side in (-1, 1)})
    return [(shapes, lambda mesh, way=way: moved_mesh(way(mesh))) for shapes, way in south] + [(walls, lambda mesh: mesh | dict(points=mesh['points'] + [MIDDLE, 0, 0]))]


def moved_mesh(mesh):
    return mesh | dict(points=mesh['points'] + SHIFT)


def lights(offset):
    """One light for every lamp that can be seen, and the light that the pale deck throws back."""
    out = []

    def lamp(at, colour, radius, aim, way=(0, 0, 0), half=0.0, cone=0, air=0):
        out.append(dict(at=np.add(at, offset), colour=np.asarray(colour), radius=radius, aim=aim, cone=cone, way=way, half=half, air=air))

    for y in ARCHES:
        for side in (-1, 1):                                              # The upright lamps at the sides of the arches.
            lamp((MIDDLE + side * 4.82, y, 1.40), WHITE, 3.4, (-side, 0, 0), UP, .55, air=.4)
        for way in (-1, 1):
            if y + way * 1.9 < 6.5:
                lamp((MIDDLE, y + way * 1.9, 2.2), WHITE * (.72 if y + way * 1.9 < 4.5 else .30), 2.9, (0, -way * .6, .8), ACROSS, 2.4)
    for y, way in ((-4.45, -1), (3.70, 1)):                               # The large lamps at both ends of the console.
        lamp((MIDDLE, y, .75), WHITE * (1.05 if way > 0 else 1.5), 4.2, (0, way, .1), ACROSS, .7, air=.4)
        for side in (-1, 1):
            lamp((MIDDLE + side * 1.25, y - way * .8, .75), WHITE * .8, 3.4, (side, way * .3, .1), ALONG, .4)
    for y in (-1.78, -.85, .08, 1.02):                                    # The small lamps between the chairs.
        for side in (-1, 1):
            lamp((MIDDLE + side * .95, y, .60), WHITE * .30, 2.0, (side, 0, 0), UP, .3)
    for low, high in BAYS:
        for side in (-1, 1):
            deep = 4.95 if low > -5 else 5.9
            if low > -5:                                                  # The warm light under the red strip.
                lamp((MIDDLE + side * deep, (low + high) / 2, 1.06), WARM * .8, 1.6, (side * .45, 0, -.9), ALONG, 1.2, .5)
            lamp((MIDDLE + side * (3.6 if low < -5 else 3.0), (low + high) / 2, 2.0), WHITE * .70, 3.0, (side * .3, 0, 1), ALONG, .9)
            lamp((MIDDLE + side * 3.2, (low + high) / 2, 1.5), WHITE * .60, 3.2, (side, 0, .1), ALONG, 1.2)        # The light on the walls.
    for x, y, way in ((-1.2, 6.2, 1), (1.55, -7.0, -1)):                  # The light on both doors.
        lamp((x, y, 1.7), WHITE * .9, 2.8, (0, way, .1), ACROSS, .8, .5)
    return out


# Where the original's own lamps go dark.
DARKENED = [(corridor.SHIP_LAMPS + ('lhr_wall07',), (MIDDLE + x, y, 1.57), 3.9) for x in (-3.1, 0, 3.1) for y in (-5.4, -2.2, 1.1, 4.0)]


def paints(folder):
    station.tinted(folder, 'rs_worn', 'rs_deadglass', (142, 154, 160))
    station.tinted(folder, 'h2_belt', 'rs_blackslat', (58, 61, 63))
    station.tinted(folder, 'rs_floorpad', 'rs_hallpad', (74, 62, 63))
    side, rng = 512, np.random.default_rng(11)
    tone = np.ones((side, side))
    for row in range(9):                                                  # Thin grey lines, which are weaker in some places.
        y = int((row + .5) * side / 9)
        tone[y - 3:y + 3] -= .20 + .12 * np.repeat(rng.random(32), side // 32)
    for x in rng.integers(0, side - 8, 5):                                # A few seams between the panes.
        tone[:, x:x + 4] -= .16
    paint.tga(folder / 'rs_lineglass.tga', np.clip(np.array([.90, .955, .97]) * tone[..., None], 0, 1))
