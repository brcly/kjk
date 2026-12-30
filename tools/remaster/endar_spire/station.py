"""The transfer station of the Endar Spire (`m01aa_04a` in `end_m01aa`), the room behind the crossing's north door.

The brief is docs/remaster/endar-spire-station.md. Lengths are metres in the room's own space. The floor lies at -1.27.
"""
import numpy as np

import carried
import corridor
import crate
import deskwall
import paint
import quarters
from bedwall import GLOW
from fittings import dimmed, louvred, veil
from trims import block

ROOM = 'm01aa_04a'
MIDDLE = .056  # The room is the same on both sides of this X.
ARCHES = (-3.51, 1.59, 6.71)  # The middle of each red arch along the room.
BAYS = ((-7.74, -4.34), (-2.64, .76), (2.46, 5.86))  # The stretches of wall between them.
ACROSS, ALONG, UP = (1, 0, 0), (0, 1, 0), (0, 0, 1)
WHITE = np.array([.72, .77, .79])
LEVEL = .376  # The brightness of the whole room. The bake makes all lamps stronger or weaker until the room reaches it.
# Where the original's own lamps go dark. No place reaches beyond the north door, or the next corridor would lose its light.
DARKENED = [(corridor.SHIP_LAMPS + ('lhr_wall07',), (MIDDLE + x, y, .3), 3.9)
            for x in (-3.1, 0, 3.1) for y in (-4.9, -1.7, 1.6, 4.5)]
RED = 'rs_rosered'  # The red of the arches is lighter and greyer here than in the crew quarters.


LINES = .24  # How often the picture of the pressed lines repeats on a metre.


def bands(part):
    """The rounded edges of the arches are red. Beside the upright lamps the pale band goes on to the edge, as in the original."""
    points, faces = part['positions'], part['indices']
    for cut in (-.15, .11):
        sides = np.sign(np.round(points[:, 2] - cut, 5))
        for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):               # Every face that the line crosses is divided there.
            i = faces[:, [a, b, c]]
            s = np.sign(np.round(points[i][:, :, 2] - cut, 5))
            alone = (s[:, 0] != 0) & (s[:, 1] * s[:, 0] < 0) & (s[:, 2] * s[:, 0] <= 0) & (abs(points[i][:, :, 0] - MIDDLE).min(1) > 3)
            if not alone.any():
                continue
            one, first = i[alone], len(points)
            blend = []
            for k in (1, 2):
                t = (cut - points[one[:, 0], 2]) / (points[one[:, k], 2] - points[one[:, 0], 2])
                blend.append((one[:, 0], one[:, k], t[:, None]))
            n = len(one)
            for name in [name for name, values in part.items() if name != 'indices' and np.ndim(values) and len(values) == first]:
                part = part | {name: np.concatenate([part[name]] + [part[name][p] * (1 - t) + part[name][q] * t for p, q, t in blend])}
            points, u, v = part['positions'], first + np.arange(n), first + n + np.arange(n)
            faces = np.concatenate([faces[~alone], np.stack([one[:, 0], u, v], 1), np.stack([u, one[:, 1], one[:, 2]], 1), np.stack([u, one[:, 2], v], 1)])
    middle = points[faces].mean(1)
    pale = (middle[:, 2] > -.15) & (middle[:, 2] < .11) & (abs(middle[:, 0] - MIDDLE) > 3)
    return [part | dict(texture=RED, indices=faces[~pale]), part | dict(texture=deskwall.ARCH_PALE, indices=faces[pale])]


def arches(ends=(None, None, None)):
    """The arches of the crew quarters. The original has the same outline here. Their edges are red too, and all lamps burn.

    `ends` holds the X at which an arch stops at a box over a door, in the crew quarters' own space."""
    out = []
    for part in deskwall.arches(list(zip(ARCHES, ends)), (MIDDLE - quarters.MIDDLE, 0, 0), -.10):
        if part['texture'] == 'rs_archglow':
            part['texture'] = GLOW
        elif part['texture'] == deskwall.ARCH_RED:
            part['texture'] = RED
            middle = part['positions'][part['indices']].mean(1)     # Under the upright lamps the original has one wide pale band and not three lines.
            band = (np.min([abs(middle[:, 1] - y) for y in ARCHES], 0) < .245) & (middle[:, 2] < -.56) & (abs(middle[:, 0] - MIDDLE) > 3)
            out.append(part | dict(texture=deskwall.ARCH_PALE, indices=part['indices'][band]))
            part['indices'] = part['indices'][~band]
        elif part['texture'] == deskwall.ARCH_PALE:
            middle = part['positions'][part['indices']].mean(1)
            edge = (np.min([abs(abs(middle[:, 1] - y) - .81) for y in ARCHES], 0) < .052)
            out += bands(part | dict(indices=part['indices'][edge]))
            part['indices'] = part['indices'][~edge]
        out.append(part)
    return out


def sheet(texture, corners, normal):
    """A flat part with four corners. Its picture covers 2 m."""
    corners, normal = np.array(corners, float), np.array(normal, float)
    faces = np.array([[0, 1, 2], [0, 2, 3]])
    if np.cross(corners[1] - corners[0], corners[2] - corners[0]) @ normal < 0:
        faces = faces[:, ::-1]
    return dict(texture=texture, lightmap=True, new=True, positions=corners, normals=np.tile(normal, (4, 1)),
                uv=np.delete(corners, abs(normal).argmax(), 1) / 2, indices=faces)


def closed(beside=True):
    """The faces between the arches and the ceiling, and the walls over both round doors. `beside` adds the sheets beside the ends of the arches."""
    x = np.linspace(-4.2, 4.2, 43)
    d = abs(x)
    under = np.interp(d, [0, 2.08, 4.0, 4.29], [2.12, 2.12, 1.76, 1.60]) + .01
    over = np.interp(d, [0, 2.08, 4.16], [2.60, 2.60, 2.16])
    out = []
    for y in ARCHES:
        for way, off in ((-1, -.865), (1, .866)):
            for n in range(42):
                rows = [(MIDDLE + x[n + k], y + off, z[n + k]) for z, k in ((under, 0), (under, 1), (over, 1), (over, 0))]
                out.append(sheet(RED, rows, (0, way, 0)))
                ends = [(MIDDLE + x[n + k], y + off + e, over[n + k] - .002) for e, k in ((-.04, 0), (-.04, 1), (.02, 1), (.02, 0))]
                out.append(sheet(RED, ends, (0, 0, -1)))
            for side in (-1, 1) if beside else ():  # Beside the ends of the arch, over the side walls.
                for one, two in (((4.12, 1.76), (4.80, 1.20)), ((4.80, 1.20), (5.45, 1.20))):
                    out.append(sheet('rs_worn', [(MIDDLE + side * d, y + off * .99, z) for d, z in (one, two, (two[0], 2.2), (one[0], 2.2))], (0, way, 0)))
    for y, way in [(y, way) for low, high in BAYS for y, way in ((low - .012, 1), (high + .012, -1))]:  # Behind the ends of the consoles.
        for side in (-1, 1):
            rows = [(MIDDLE + side * d, y, z) for d, z in ((4.9, -1.12), (6.4, -1.12), (6.4, .10), (5.35, .10))]
            out.append(sheet('rs_worn', rows, (0, way, 0)))
    wall = lambda texture, x0, x1, z0, z1, y, way: out.append(sheet(texture, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, way, 0)))
    wall('rs_endred', -5.0, 1.36, 1.50, 2.20, 7.398, -1)
    wall('rs_endwall', 1.36, 5.1, 1.50, 2.20, 7.398, -1)
    wall('rs_endred', -1.24, 4.07, 1.50, 1.70, -7.585, 1)
    wall('rs_endwall', -5.4, -1.24, 1.50, 1.70, -7.585, 1)
    wall('rs_endwall', 4.07, 5.5, 1.50, 1.70, -7.585, 1)
    wall('rs_endwall', -5.4, 5.5, 1.70, 2.60, -7.585, 1)
    return out


def corners():
    """Red faces inside the arches, behind the upper corners of the bays. They close the holes between the arches, the ceiling and the side walls."""
    out = []
    for low, high in BAYS:
        for y, way in ((low - .03, 1), (high + .03, -1)):
            for side in (-1, 1):
                out.append(sheet(RED, [(MIDDLE + side * d, y, z) for d, z in ((3.7, 1.55), (5.6, 1.55), (5.6, 2.25), (3.7, 2.25))], (0, way, 0)))
    return out


SLOPE = [(5.284, -1.105), (5.428, -.967), (5.660, -.765), (5.787, -.599), (5.903, -.409), (6.028, -.195)]  # The low wall of the south bays.
STRIP = [(6.022, -.185), (6.172, .108)]  # The red strip under the lamps.


def groups(bays={-1: BAYS, 1: BAYS}):
    """The lockers with slats in both south bays, and the red strip with its fields in all bays. `bays` holds the bays of each side."""
    walls = []
    for side in (-1, 1):
        for low, high in bays[side]:
            edges = np.linspace(-high, -low, 5)  # The walls run from north to south.
            for x0, x1 in zip(edges, edges[1:]):
                walls += corridor.strip(corridor.wall(STRIP, side), x0, x1)
                if low < -5:
                    walls += corridor.door(louvred, corridor.wall(SLOPE, side), x0, x1)
    return [(walls, lambda mesh: mesh | dict(points=mesh['points'] + [MIDDLE, 0, 0]))]


def slats():
    """The red slats on the floor of the south-east bay."""
    out = [block('rs_maroon', (4.24, -7.73, -1.17), (5.35, -4.345, -1.135), (2, 1))]
    for n in range(6):
        x = 4.255 + n * .183
        out.append(block('rs_endred', (x, -7.73, -1.135), (x + .125, -4.345, -1.098), (2, 1), .014))
    return [part | dict(new=True) for part in out]


def shades(bays={-1: BAYS, 1: BAYS}):
    """Soft shadows on the upper walls beside the arches. The original paints them there, and its walls look round because of them."""
    line = [(6.10, .50), (6.03, .78), (5.87, 1.11), (5.68, 1.36), (5.30, 1.69)]
    dark = lambda share, s: (1 - share) ** 1.6 * np.interp(s, [0, .25, 1.2, 1.4], [.35, .8, 1, 1])
    out = []
    turn = [1, 0, 2]
    add = lambda part: out.append(part | dict(positions=part['positions'][:, turn] + [MIDDLE, 0, 0], normals=part['normals'][:, turn], indices=part['indices'][:, ::-1]))
    for side in (-1, 1):
        for low, high in bays[side]:
            for end, way in ((low, 1), (high, -1)):
                add(veil(line, side, end, end + way * .62, dark, .030))
        low, high = BAYS[0]  # The low lockers of the south bays are darker than the walls over them.
        add(veil(SLOPE, side, low, high, lambda share, s: np.full(np.shape(s), dimmed(.86)), .045, 'rs_deepshade', .16))
    return out


def deck_light(x, y):
    """The share of its brightness that the deck keeps. The original paints pale pools of light on a dark deck. X counts from the middle of the room.

    The deck under the table is dark enough without a shadow.
    """
    x = abs(x)
    smooth = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    pool = lambda at_x, at_y, wide, long, bright: bright * np.exp(-((x - at_x) / wide) ** 2 - ((y - at_y) / long) ** 2)
    dark = np.interp(y, [-7.6, -6.8, -5.2, -3, 2, 3.5, 5.5, 7.5], [.69, .58, .57, .54, .53, .66, .69, .73]) + .14 * smooth((x - 2.4) / 1.4)
    away = np.hypot(np.maximum(x - .70, 0), np.maximum(abs(y + .88) - 3.75, 0))
    lit = [smooth(1 - away / .50), pool(1.75, -1.0, 1.05, .80, 1), pool(2.95, -3.7, .85, 1.0, 1), pool(3.0, 6.7, .95, .80, 1), pool(.15, 5.1, .6, .6, .8)]
    return 1 - (1 - dark) * np.prod([1 - part for part in lit], 0)


def deck_shade(light=deck_light):
    """The dark places on the deck. The layer lies between the deck and the pads."""
    x, y = np.meshgrid(np.linspace(-4.05, 4.05, 55), np.linspace(-7.60, 7.50, 102))
    n = (np.arange(101)[:, None] * 55 + np.arange(54)).reshape(-1, 1)
    points = np.stack([x + MIDDLE, y, np.full(x.shape, -1.2695)], -1).reshape(-1, 3)
    return dict(texture='rs_deepshade', lightmap=False, new=True, positions=points, normals=np.tile([0.0, 0, 1], (len(points), 1)),
                uv=np.c_[np.full(len(points), .5), np.clip(dimmed(light(x, y)), .02, .98).ravel()], indices=np.concatenate([n + [0, 1, 56], n + [0, 56, 55]]))


def tinted(folder, source, name, colour):
    """A paint of the first version in another mean colour. Its other maps stay the same."""
    picture = paint.read(folder / f'{source}.tga')
    rgb = picture[..., :3]
    paint.tga(folder / f'{name}.tga', np.concatenate([np.clip(rgb * (np.array(colour) / 255 / rgb.mean((0, 1))), 0, 1), picture[..., 3:]], -1))
    for part in ('_n.tga', '_rm.tga', '_h.tga', '_h.txi'):
        if (folder / (source + part)).exists():
            (folder / (name + part)).write_bytes((folder / (source + part)).read_bytes())


def paints(folder):
    corridor.tinted(folder, 'rs_tabletop', 'rs_tabletop', .88, replace=True)
    corridor.tinted(folder, 'rs_case', 'rs_case', (1.6, 1.5, 1.33), replace=True)  # The footlocker is pale and slightly violet.
    for name, colour, seed in ((crate.PALE, (.56, .585, .59), 71), (crate.OLIVE, (.49, .495, .435), 72), (crate.RED, (.31, .135, .17), 73), (crate.BROWN, (.115, .092, .080), 74)):
        paint.enamel(folder, name, colour, seed, stains=.5)
    for source, name, colour in (('h2_passdeck', 'rs_statdeck', (145, 158, 161)), ('rs_crown', 'rs_roof', (170, 178, 182)), (deskwall.ARCH_RED, RED, (109, 74, 81)), (deskwall.ARCH_RED, 'rs_endred', (68, 45, 51)), ('rs_frame', 'rs_steps', (190, 128, 130)),
                                 ('rs_grate', 'rs_walkway', (148, 163, 170)), ('rs_umber', 'rs_tabledark', (56, 48, 52)), ('rs_crown', 'rs_endwall', (156, 165, 168))):
        tinted(folder, source, name, colour)


def plain_strips(parts):
    """The first version had small green dashes on the long lamps over the consoles. The original's lamps are plain white."""
    out = []
    for part in parts:
        if part['texture'] == 'rs_led':
            part = part | dict(indices=part['indices'][abs(part['positions'][part['indices']].mean(1)[:, 0] - MIDDLE) < 5.4])
        out.append(part)
    return [part for part in out if len(part['indices'])]


def kept():
    """The parts that were carried over. The lamp ring round the north door appears once more on the side of the next corridor."""
    out = []
    for part in carried.corridor('station'):
        points, faces = part['positions'], part['indices']
        if part['texture'] == 'h2_passdeck':
            part['texture'] = 'rs_statdeck'  # The deck is darker here.
        if part['texture'] not in ('rs_statdeck', 'rs_floorpad'):
            part['indices'] = faces = faces[~crate.inside(points[faces].mean(1))]  # The crates are new.
            if not len(faces):
                continue
        middle, up = points[faces].mean(1), part['normals'][faces[:, 0]]
        if part['texture'] == 'rs_walkway':  # The south-east bay has slats.
            part['indices'] = faces = faces[~((middle[:, 0] > 4.2) & (middle[:, 1] < -4.3))]
        elif part['texture'] == 'rs_lockers':  # The low ones are new.
            part['indices'] = faces = faces[~((abs(middle[:, 0]) > 5) & (middle[:, 2] < 0))]
        elif part['texture'] in ('h2_kick', 'h2_iron'):  # Their handles go too.
            part['indices'] = faces = faces[~((abs(middle[:, 0]) > 5.5) & (middle[:, 1] < -4.4) & (abs(middle[:, 2] + .64) < .16))]
        elif part['texture'] == 'rs_wine':
            part['texture'] = 'rs_seal'  # The joints of the tall lockers are dark.
        elif part['texture'] == RED:  # The red walls round both doors are darker than the arches.
            end = (abs(up[:, 1]) > .9) & (abs(middle[:, 1]) > 7.2)
            out.append(part | dict(texture='rs_endred', indices=faces[end]))
            part['indices'] = faces = faces[~end]
        elif part['texture'] == 'rs_worn':  # Both end walls have the pressed lines of the ceiling.
            end = (abs(up[:, 1]) > .9) & (abs(middle[:, 1]) > 7.2) & (abs(middle[:, 1]) < 7.8)
            out.append(part | dict(texture='rs_endwall', uv=points[:, [0, 2]] * LINES, indices=faces[end]))
            part['indices'] = faces = faces[~end]
        if part['texture'] == 'rs_floorpad':
            points += [0, 0, .006]  # They lay so close to the deck that both flickered.
        if not len(faces):
            continue
        number = carried.pieces(points, faces)
        stays, ring = np.ones(len(faces), bool), np.zeros(len(faces), bool)
        for n in np.unique(number):
            p = points[np.unique(faces[number == n])]
            low, high = p.min(0), p.max(0)
            if low[1] > 8.10 and part['texture'] in ('h2_iron', 'h2_alloy', 'h2_rim', 'h2_belt') and high[1] > 8.3:
                stays[number == n] = False  # A dark plate closed the far side of the doorway.
            elif low[1] > 7.44 and high[1] < 7.78 and low[0] > -4.1 and high[0] < 1.6 and part['texture'] not in ('h2_belt', 'rs_worn', 'rs_panels'):
                ring[number == n] = True
        out.append(part | dict(indices=faces[stays]))
        if ring.any():
            out.append(part | dict(positions=points * [1, -1, 1] + [0, 15.88, 0], normals=part['normals'] * [1, -1, 1], indices=faces[ring][:, ::-1]))
    return out


def parts():
    """Everything in the room."""
    return kept() + arches() + crate.crates() + closed() + slats() + shades() + [deck_shade()]


def lights(offset):
    """One light for every lamp that can be seen."""
    out = []

    def lamp(at, colour, radius, aim, way=(0, 0, 0), half=0.0, cone=0, air=0):
        out.append(dict(at=np.add(at, offset), colour=colour, radius=radius, aim=aim, cone=cone, way=way, half=half, air=air))

    for y, bright in zip(ARCHES, (.72, 1.0, .62)):  # The third arch stands right in front of the north wall.
        for x in (-2.0, 2.0):  # The long lamp under the arch.
            lamp((MIDDLE + x, y, 1.64), WHITE * bright, 4.4, (0, 0, -1), ACROSS, 1.7, air=.4)
        for side in (-1, 1):  # The upright lamps at the sides.
            lamp((MIDDLE + side * 4.82, y, .13), WHITE * bright, 3.2, (-side, 0, 0), UP, .55, air=.4)
    for (low, high), bright in zip(BAYS, (.26, .60, .60)):  # The strips over the consoles. They end well before the arches, so the walls fade there.
        for side in (-1, 1):
            lamp((MIDDLE + side * 5.95, (low + high) / 2, .30), WHITE * bright, 2.7, (-side * .9, 0, -.45), ALONG, .45, air=.3)
    for low, high in BAYS:  # The light that the pale deck throws back to the ceiling.
        for side in (-1, 1):
            lamp((MIDDLE + side * 3.6, (low + high) / 2, .9), WHITE * .48, 2.8, (side * .15, 0, 1), ALONG, .9)
    for y in ARCHES:  # The same light on both faces of each arch.
        for way in (-1, 1):
            if y + way * 1.9 < 7:
                lamp((MIDDLE, y + way * 1.9, 1.0), WHITE * (.80 if y == ARCHES[0] and way < 0 else .45 if way < 0 else .26), 2.8, (0, -way * .6, .8), ACROSS, 2.4)
    for y in (-5.2, -2.6, 0, 2.6, 5.2):  # The same light on the steps and the grates.
        for side in (-1, 1):
            lamp((MIDDLE + side * 2.2, y, -.85), WHITE * .16, 3.0, (side, 0, .45), ALONG, .9)
    for y in (-1.25, -.5):  # The bright bands round the foot of the table.
        for side in (-1, 1):
            lamp((MIDDLE + side * 1.10, y, -.75), WHITE * .5, 1.8, (side, 0, 0), UP, .35)
    for y in (-3.9, 2.4):  # The light that falls through the gap in the table.
        lamp((MIDDLE, y, -.62), WHITE * .32, 1.0, (0, 0, -1), ALONG, .8)
    for x in (-3.7, 1.1):  # The lamps round the north door.
        lamp((x, 7.35, .1), WHITE * .15, 2.0, (0, -1, 0), UP, .5)
        lamp((x, 8.50, .1), WHITE * .45, 2.4, (0, 1, 0), UP, .5)
    lamp((1.42, -6.0, .5), WHITE * .55, 2.8, (0, -1, .1), ACROSS, .8, .5)  # The same light on the south door.
    for x in (-.95, 3.78):  # The lamps round the south door.
        lamp((x, -7.35, .1), WHITE * .15, 2.6, (0, 1, 0), UP, .5)
    return out
