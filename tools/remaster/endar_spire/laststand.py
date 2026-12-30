"""The room of Trask's last stand (`m01aa_08a` in `end_m01aa`), south of the short corridor beside the bridge.

The brief is docs/remaster/endar-spire-last-stand.md. The deck, the arches, the ceiling and the lockers have the same places as
in the transfer station, so station.py builds them here too. The table, the consoles, the screens and the east doorway are
carried over from the first version. Lengths are metres.
"""
import numpy as np

import bridge
import carried
import corridor
import deskwall
import paint
import station
import trims
from lamps import ACROSS, ALONG, UP

ROOM = 'm01aa_08a'
SHIFT = np.array([.34, -.82, 1.27])        # From the space of the transfer station to the space of this room.
MIDDLE = station.MIDDLE + SHIFT[0]
ARCHES = [y + SHIFT[1] for y in station.ARCHES]
LEVEL = .33                               # The brightness of the whole room.
WHITE = station.WHITE
AMBER = np.array([1.0, .60, .16])
BOX = 3.88                                 # Where the middle arch meets the box over the east door, in the space of the crew quarters.
BAYS = {-1: station.BAYS, 1: (station.BAYS[0], (station.BAYS[1][0], -.39))}      # The east door takes the place of one and a half bays.
GREY, PALE, ORANGE, PLAIN, SCREEN = 'rs_standgrey', 'rs_standpale', 'rs_standamber', 'rs_standplain', bridge.SCREEN
RED, WALL, SIDE = 'rs_standred', 'rs_standwall', 'rs_standside'
STEEL = 'rs_greypipe'                      # east.py mixes it.
SCREENS = (1, 34)                          # The original meshes of the round screens.


def moved(part):
    return part | dict(positions=np.asarray(part['positions'], float) + SHIFT)


def kept(original):
    """The parts that were carried over."""
    out = []
    for part in carried.corridor('laststand'):
        points = part['positions']
        if part['texture'] in (GREY, SIDE):       # The lines of the ceiling, as on the original.
            way = abs(part['normals']).argmax(1)[:, None]
            part['uv'] = np.where(way == 1, points[:, [0, 2]], np.where(way == 0, points[:, 1:], points[:, :2])) * station.LINES
        if part['texture'] == SCREEN:
            part = on_screens(part, original)
        part = smaller(part)
        out += part if isinstance(part, list) else [part]
    return out


def smaller(part, share=.80):
    """The screens and their frames. In the original they lie deep in the round openings and look smaller, and their frames are dark."""
    if part['texture'] not in (SCREEN, 'h2_alloy', 'h2_belt', 'h2_iron'):
        return part
    points = part['positions'].copy()
    for x, y in ((2.522, 6.67), (3.880, 6.67), (-3.081, -8.50), (-1.724, -8.50)):
        for z in (.871, 2.274):
            near = (abs(points[:, 0] - x) < .42) & (abs(points[:, 1] - y) < .08) & (abs(points[:, 2] - z) < .42)
            points[near] = (points[near] - [x, 0, z]) * [share, 1, share] + [x, 0, z]
    if part['texture'] == 'h2_belt':                      # The frame round the glass, nearly black as in the original.
        return part | dict(positions=points)
    frames = part['texture'] == 'h2_alloy' and [abs(points[part['indices']].mean(1)[:, 1] - y) < .04 for y in (6.667, -8.493)]
    if not frames or not np.any(frames):
        return part | dict(positions=points)
    dark = np.any(frames, 0)
    return [part | dict(positions=points, indices=part['indices'][~dark]), part | dict(positions=points, indices=part['indices'][dark], texture='h2_belt')]


def on_screens(part, original):
    """The screens with the picture that the original shows on each of them."""
    points, faces = part['positions'], part['indices']
    corners = np.concatenate([np.asarray(original[n]['points'], float)[np.asarray(original[n]['faces']).reshape(-1, 3)] for n in SCREENS])
    places = np.concatenate([np.asarray(original[n]['uv'], float)[np.asarray(original[n]['faces']).reshape(-1, 3)] for n in SCREENS])
    number, uv = carried.pieces(points, faces), np.array(part['uv'], float)
    for n in np.unique(number):
        own = np.unique(faces[number == n])
        p = points[own]
        near = np.linalg.norm(corners.mean(1) - (p.min(0) + p.max(0)) / 2, axis=1) < .5
        a, b = corners[near].reshape(-1, 3), places[near].reshape(-1, 2)
        flat = lambda q: np.c_[q[:, 0], q[:, 2], np.ones(len(q))]
        way = np.linalg.lstsq(flat(a), b, rcond=None)[0]
        size = np.ptp(a[:, [0, 2]], 0) / np.ptp(p[:, [0, 2]], 0)               # The new glass may be smaller or larger.
        middle, old = (p.min(0) + p.max(0)) / 2, (a.min(0) + a.max(0)) / 2
        q = np.c_[(p[:, 0] - middle[0]) * size[0] + old[0], p[:, 1], (p[:, 2] - middle[2]) * size[1] + old[2]]
        uv[own] = flat(q) @ way
    return part | dict(uv=uv)


def flat(original, number, chosen, texture, lines=False, lit=True, by=(0, 0, 0)):
    """Faces of the original in a new paint. `chosen` looks at the middle of each triangle."""
    mesh = original[number]
    points, normals, faces = np.asarray(mesh['points'], float), np.asarray(mesh['normals'], float), np.asarray(mesh['faces']).reshape(-1, 3)
    way = abs(normals).argmax(1)[:, None]
    uv = np.where(way == 1, points[:, [0, 2]], np.where(way == 0, points[:, 1:], points[:, :2])) * (station.LINES if lines else .5)
    return dict(texture=texture, lightmap=lit, positions=points + by, normals=normals, uv=uv if lit else np.asarray(mesh['uv'], float), indices=faces[chosen(points[faces].mean(1))], new=True)


def table(original):
    """The long box between the table and its console, its foot, and the glass of its screen. The original's emblem turns on the glass."""
    behind = lambda p: (p[:, 1] > -1.10) & (abs(p[:, 0] - MIDDLE) < 1.3)
    return [flat(original, 26, behind, GREY, lines=True), flat(original, 18, lambda p: behind(p) & (p[:, 1] < 4), bridge.REDPANEL),
            flat(original, 34, lambda p: abs(p[:, 1]) < 4, SCREEN, lit=False)]


def door_plates(original):
    """The four red plates round the east door."""
    return [flat(original, 33, lambda p: p[:, 0] > 6.5, RED, by=(-.012, 0, 0))]


def slats(count=5):
    """The red slats and the pale ledge on the floor of both south bays."""
    out = []
    y0, y1 = station.BAYS[0][0] + SHIFT[1] + .01, station.BAYS[0][1] + SHIFT[1] - .005
    for side in (-1, 1):
        at = lambda a, b: sorted((MIDDLE + side * a, MIDDLE + side * b))
        a, b = at(4.18, 4.72)
        out.append(trims.block('rs_bridgewine', (a, y0, .10), (b, y1, .135), (2, 1)))
        step = .54 / count
        for n in range(count):
            a, b = at(4.18 + (n + .10) * step, 4.18 + (n + .90) * step)
            out.append(trims.block('rs_bridgewine', (a, y0, .135), (b, y1, .172), (2, 1), .012))
        a, b = at(4.73, 5.40)
        out.append(trims.block('rs_worn', (a, y0, .10), (b, y1, .172), (2, 1), .006))
    return [part | dict(new=True) for part in out]


PIPES = ((5.655, 2.63), (5.265, 2.98))     # The line up the slope over the upper walls, as distances from the middle.


def pipes(count=7, thick=.023, detail=8):
    """Black pipes over the upper walls."""
    out = []
    for side in (-1, 1):
        for low, high in BAYS[side]:
            y0, y1 = low + SHIFT[1] + .012, high + SHIFT[1] - .012
            for t in (np.arange(count) + .5) / count:
                d, z = np.array(PIPES[0]) * (1 - t) + np.array(PIPES[1]) * t
                turn = np.linspace(0, 2 * np.pi, detail + 1)
                round_ = np.stack([np.cos(turn), 0 * turn, np.sin(turn)], 1)
                points = np.concatenate([np.array([MIDDLE + side * (d - .012), y, z - .012]) + round_ * thick for y in (y0, y1)])
                k = np.arange(detail)
                faces = np.concatenate([np.stack([k, k + 1, k + detail + 2], 1), np.stack([k, k + detail + 2, k + detail + 1], 1)])
                if np.cross(points[faces[0, 1]] - points[faces[0, 0]], points[faces[0, 2]] - points[faces[0, 0]]) @ round_[0] < 0:
                    faces = faces[:, ::-1]
                out.append(dict(texture=STEEL, lightmap=True, positions=points, normals=np.tile(round_, (2, 1)), uv=np.stack([points[:, 1], np.tile(turn * thick, 2)], 1), indices=faces, new=True))
    return out


def fillers():
    """Dark plates behind the lobby of the east door and over the box above it. They close the hairlines between the parts there."""
    out = []
    for low, high, front in (((6.62, -1.56, -.20), (9.32, -1.50, 3.10), (1, 1)), ((6.62, 5.32, -.20), (9.32, 5.38, 3.10), (1, -1)), ((6.62, -1.56, 3.04), (9.32, 5.38, 3.10), (2, -1)),
                             ((6.62, -1.56, -.20), (9.32, 5.38, -.14), (2, 1)), ((5.72, -1.5, 3.13), (5.78, 5.3, 4.06), (0, -1)), ((3.4, -1.5, 4.00), (5.78, 5.3, 4.06), (2, -1)),
                             ((5.72, -5.3, 3.13), (6.90, -1.0, 3.19), (2, -1)), ((9.20, .6, -.055), (9.80, 3.5, -.012), (2, 1))):
        out.append(trims.block('rs_iron', low, high, front, .003) | dict(new=True))
    return out


def deck_light(x, y):
    """The share of its brightness that the deck keeps, in the space of the transfer station. X counts from the middle of the room. Lamps make the pale pools beside the arches."""
    base = np.interp(y, [-7.7, -5.7, -4.7, -3.2, -.7, 4.8, 7.5], [.92, .86, .84, .78, .76, .80, .86])
    beside = np.clip((1.75 - abs(x)) / .7, 0, 1) * np.clip((-.3 - y) / .6, 0, 1) * np.clip((y + 2.9) / .4, 0, 1)      # The shadow of the console.
    grate = (x < .1) & (y < -6.05) | (x > -.1) & (y > 5.85)
    return np.where(grate, 1, base * (1 - .14 * beside))


def shell():
    """The arches and the walls that this room shares with the transfer station. The east door leaves no room for the end of the middle arch."""
    out = [moved(part) for part in station.arches((None, BOX, None))]
    for part in out:
        part['texture'] = {deskwall.ARCH_PALE: PALE, station.RED: RED}.get(part['texture'], part['texture'])
    for part in station.closed() + station.shades(BAYS):
        if part['texture'] in ('rs_endred', 'rs_endwall'):
            continue                        # The walls over the doors came along from the first version.
        part['texture'] = RED if part['texture'] == station.RED else part['texture']
        part = moved(part)
        low, high = part['positions'].min(0), part['positions'].max(0)
        if part['texture'] != 'rs_shadow' and low[0] > 4.5 and low[1] > -3.3 and high[1] < 4.9:
            continue
        if part['texture'] == 'rs_worn' and low[0] < 0 and high[1] < -8.3:
            part['texture'] = WALL
        out.append(part)
    return out


def parts(original):
    """Everything in the room that is not a curved wall."""
    return kept(original) + shell() + table(original) + door_plates(original) + slats() + pipes() + fillers() + [moved(station.deck_shade(deck_light))]


def groups():
    return [(walls, lambda mesh, way=way: moved_mesh(way(mesh))) for walls, way in station.groups(BAYS)]


def moved_mesh(mesh):
    return mesh | dict(points=mesh['points'] + SHIFT)


def lights(offset):
    """One light for every lamp and every screen that can be seen."""
    out = []

    def lamp(at, colour, radius, aim, way=(0, 0, 0), half=0.0, cone=0, air=0):
        out.append(dict(at=np.add(at, offset), colour=np.asarray(colour), radius=radius, aim=aim, cone=cone, way=way, half=half, air=air))

    for n, y in enumerate(ARCHES):
        for x in (-2.0, 2.0):                                                         # The long lamp under the arch.
            lamp((MIDDLE + x, y, 2.91), WHITE * .9, 4.4, (0, 0, -1), ACROSS, 1.7, air=.4)
        for side in (-1, 1):                                                          # The upright lamps at the sides.
            if n != 1 or side < 0:
                lamp((MIDDLE + side * 4.82, y, 1.40), WHITE * .9, 3.2, (-side, 0, 0), UP, .55, air=.4)
        for way in (-1, 1):                                                           # The light that the deck throws on both faces of the arch.
            if y + way * 1.9 < 6:
                lamp((MIDDLE, y + way * 1.9, 2.27), WHITE * .58, 2.8, (0, -way * .6, .8), ACROSS, 2.4)
        for side in (-1, 1):                                                          # The light of the room on the inner side of the arch.
            if n != 1 or side < 0:
                lamp((MIDDLE + side * 2.9, y, 1.3), WHITE * .42, 2.8, (side, 0, 0), UP, .5)
    for side in (-1, 1):
        for low, high in BAYS[side]:
            middle, half = (low + high) / 2 + SHIFT[1], (high - low) / 2
            lamp((MIDDLE + side * 5.95, middle, 1.57), WHITE * .78, 2.7, (-side * .9, 0, -.45), ALONG, half - 1.2 if half > 1.5 else .3, air=.3)      # The strip over the consoles.
            lamp((MIDDLE + side * 4.1, middle, 1.9), WHITE * .30, 2.8, (side, 0, -.4), ALONG, half * .6)                                            # The light of the room on the consoles.
            lamp((MIDDLE + side * 3.6, middle, 2.17), WHITE * .48, 2.8, (side * .15, 0, 1), ALONG, half * .5)                                       # The light that the deck throws back.
    for side in (-1, 1):
        for y in ARCHES:                                                              # The pale pools on the deck at the feet of the arches.
            lamp((MIDDLE + side * 3.2, y - .1, 1.1), WHITE * .55, 2.0, (0, 0, -1), ALONG, .35)
        lamp((MIDDLE + side * 4.9, -6.86, .95), WHITE * .45, 1.7, (0, 0, -1), ALONG, 1.2)            # The ledge behind the slats.
    lamp((MIDDLE, -4.75, 1.1), WHITE * .22, 1.8, (0, 0, -1))
    for y in (-6.0, -3.4, -.8, 1.8, 4.4):                                             # The same light on the steps and the grates.
        for side in (-1, 1):
            lamp((MIDDLE + side * 2.2, y, .42), WHITE * .16, 3.0, (side, 0, .45), ALONG, .9)
    lamp((MIDDLE + 3.6, 1.95, 2.0), WHITE * .30, 2.8, (.3, 0, 1), ALONG, 1.2)
    for x, y, way, bright in ((-.96, 6.0, 1, .30), (1.76, -7.9, -1, 1.3)):                              # The light on the north door and the south door.
        lamp((x, y - way * .6, 1.75), WHITE * bright, 2.8, (0, way, .1), ACROSS, .8, .5)
        for side in (-1, 1):
            lamp((x + side * 2.45, y + way * .5, 1.4), WHITE * .2, 2.2, (0, way, 0), UP, .5)
    lamp((4.3, 1.91, 1.6), WHITE * 1.2, 3.6, (1, 0, .05), ALONG, 1.6, .6)               # The light on the east door.
    for way in (-1, 1):                                                               # The lobby behind the east door is dim.
        lamp((7.95 - way * .3, 1.91, 1.5), WHITE * .26, 2.6, (way, 0, 0), ALONG, 1.0)
        lamp((7.95, 1.91, 1.4), WHITE * .10, 3.0, (0, 0, way), ALONG, 1.2)
    for x, y, way, cone in ((3.2, 6.60, 1, 0), (-2.4, -8.42, -1, .5)):                             # The amber glow beside the screens. It falls into the room, and the wall behind the screens stays grey.
        lamp((x, y, 2.5), AMBER * 1.5, 3.8, (way * .5, -way * .6, .7), ACROSS, .8, cone)
        lamp((x, y, .7), AMBER * .5, 2.4, (0, -way * .3, -.9), ACROSS, .8, cone)
        lamp((x + way * .9, y - way * .9, 1.5), AMBER * .85, 3.2, (way, -way * .55, 0), UP, .5, cone)
    # The cone in the south keeps their light out of the corridor behind the wall.
    lamp((.42, 1.55, .95), AMBER * .5, 1.4, (0, .7, -.5))                             # The screen on the table.
    return out


# Where the original's own lamps go dark. No place reaches beyond the north door and the south door.
DARKENED = [(corridor.SHIP_LAMPS + ('lhr_wall07', 'lhr_panl02', 'lhr_panl03'), (MIDDLE + x, y, 1.6), 3.7) for x in (-3.1, 0, 3.1) for y in (-5.7, -2.5, .8, 3.7)]
DARKENED += [(corridor.SHIP_LAMPS, (8.0, y, 1.4), 2.2) for y in (.4, 3.4)]


def paints(folder):
    """The paints that only this room has. The numbers are the mean colours of the original's pictures."""
    for source, name, colour in (('rs_crown', GREY, (170, 178, 181)), ('rs_crown', SIDE, (172, 181, 184)), ('rs_worn', WALL, (112, 122, 131)), (deskwall.ARCH_PALE, PALE, (182, 192, 196)),
                                 (deskwall.ARCH_RED, RED, (134, 87, 95)), (deskwall.ARCH_RED, ORANGE, (150, 80, 58)), (deskwall.ARCH_RED, PLAIN, (150, 92, 104))):
        station.tinted(folder, source, name, colour)
