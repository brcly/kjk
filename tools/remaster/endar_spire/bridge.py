"""The bridge, room `m01aa_07a`.

The brief is docs/remaster/endar-spire-bridge.md. The desks, the chairs, the pits, the round frames, the windows and the ribs of
the ceiling are carried over from the first version. The flat faces between them keep the shape of the original and take new
paints. Lengths are metres.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import bend
import carried
import corridor
import paint
import station
import trims
from lamps import ACROSS, ALONG, UP

ROOM = 'm01aa_07a'
LEVEL = .277                               # The brightness of the whole room.
WHITE = bend.WHITE
AMBER, CHART = np.array([1.0, .55, .08]), np.array([.55, .66, .34])
DECKS = (25, 63)                           # The original meshes of the deck.
PIPES = 41                                 # The original mesh of the dark pipes at the steps.
MIDDLE = .24                               # The room is the same on both sides of this line.
ZONES = (-1.2, 7.6)                        # Where the three light textures of the room meet.

RED, DARKRED, BROWN, PAD, DECK, ROOF, WHITEROOF, PANEL, REDPANEL, BANK, SCREEN, LIT = (
    'rs_bridgered', 'rs_bridgewine', 'rs_deskbrown', 'rs_deckpad', 'rs_bridgedeck', 'rs_greyroof', 'rs_paleroof', 'rs_palepanel', 'rs_redpanel', 'rs_tubebank', 'rs_screens', 'rs_amberlit')
CHAIR, DARKCHAIR, CHARTWALL = 'rs_chairback', 'rs_darkchair', 'rs_chartwall'
POLE, POLEDARK, HALLPOLE = 'rs_polepale', 'rs_poledark', 'rs_hallpole'      # The poles in the halls are greyer than those on the bridge.
OLIVE = (0, 1, 4, 8, 10, 12, 14)           # The chairs with olive backs, in the order of the original's pieces. The other nine look dark grey.
SEATS = (21, 70)                           # The original meshes of the pale chair backs.
# The paint for each picture of the original, and how it lies: 'box' has 2 metres to a picture, 'lines' has the lines of the ceiling, and 'own' keeps the original's place.
FACES = {'lhr_wall07': (BROWN, 'box'), 'lhr_wall09': (ROOF, 'lines'), 'lhr_wall08': (WHITEROOF, 'lines'), 'lhr_trim01': (REDPANEL, 'box'), 'lhr_red01': (RED, 'box'), 'lhr_red02': (RED, 'box'),
         'lhr_trim04': ('rs_worn', 'box'), 'lhr_wall01': ('rs_worn', 'box'), 'lhr_wall05': (PANEL, 'half'), 'lhr_wall06': (PANEL, 'own'), 'lhr_wall04': (PANEL, 'half'), 'lhr_tech01': ('h2_iron', 'box'),
         'lhr_trim02': ('h2_rim', 'box'), 'lhr_trim03': ('h2_rim', 'box'), 'lhr_pipe01': ('h2_rim', 'box'), 'lhr_flr01': (DECK, 'box'), 'lhr_lit01': (BANK, 'own'), 'lhr_panl02': (SCREEN, 'own')}


def pieces(original):
    """The parts of the first version. Its red ribs become pale and the walls beside the charts get pressed panels, as in the original. So do the olive grey panels in the backs of the chairs."""
    out = []
    backs = []
    for number in SEATS:
        mesh = original[number]
        points, triangles = np.asarray(mesh['points'], float), np.asarray(mesh['faces']).reshape(-1, 3)
        apart = carried.pieces(points, triangles)
        for n in np.unique(apart):
            p = points[np.unique(triangles[apart == n])]
            if .45 < p[:, 2].min() < .55 and np.ptp(p[:, 2]) > .6:
                backs.append((p.min(0) - .08, p.max(0) + .08))
    for part in carried.corridor('bridge'):
        points, faces = part['positions'], part['indices']
        if part['texture'] in ('h2_iron', 'h2_belt'):
            middle = points[faces].mean(1)
            inside = np.array([((middle > low) & (middle < high)).all(1) for low, high in backs])
            seat, olive = inside.any(0), inside[list(OLIVE)].any(0)
            out += [part | dict(texture=CHAIR, indices=faces[olive]), part | dict(texture=DARKCHAIR, indices=faces[seat & ~olive])]
            part = part | dict(indices=faces[~seat])
        if part['texture'] == 'h2_ruby':
            part = part | dict(texture=RED)
        if part['texture'] == 'h2_hull':
            up = part['normals'][faces].mean(1)
            wall = (points[faces][:, :, 1].max(1) < -1.6) & (abs(up[:, 2]) < .3)
            flat = np.where(abs(part['normals'][:, :1]) > .7, points[:, 1:], points[:, [0, 2]])
            out.append(part | dict(texture=CHARTWALL, uv=flat / 3.6, indices=faces[wall]))
            part = part | dict(indices=faces[~wall])
        if part['texture'] not in ('h2_arch', DARKRED):
            out.append(on_original(part, original) if part['texture'] == DECK else part)
            continue
        number = carried.pieces(points, faces)
        other = np.zeros(len(faces), bool)
        for n in np.unique(number):
            p = points[np.unique(faces[number == n])]
            low, high = p.min(0), p.max(0)
            other[number == n] = low[2] > 3.3 and high[1] - low[1] > 5 if part['texture'] == 'h2_arch' else low[2] > 3 or high[2] < .2
        for chosen, texture in ((~other, RED if part['texture'] == 'h2_arch' else DARKRED), (other, 'h2_pearl' if part['texture'] == 'h2_arch' else BROWN)):
            if chosen.any():
                out.append(part | dict(texture=texture, indices=faces[chosen]))
    return out


def on_original(part, original):
    """The deck with its signs where the original has them. Each triangle takes its place in the picture from the original's deck."""
    corners, places = [], []
    for number in DECKS:
        mesh = original[number]
        triangles = np.asarray(mesh['faces']).reshape(-1, 3)
        corners.append(np.asarray(mesh['points'], float)[triangles])
        places.append(np.asarray(mesh['uv'], float)[triangles])
    corners, places = np.concatenate(corners), np.concatenate(places)
    flat = abs(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])[:, 2]) > 1e-4
    corners, places = corners[flat], places[flat]
    way = np.linalg.solve(np.concatenate([corners[..., :2], np.ones((*corners.shape[:2], 1))], -1), places)          # From a place on the deck to one in the picture.
    a, b, c = (corners[:, k, :2] for k in range(3))
    area = lambda p, q, r: (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])
    points = part['positions'][part['indices']]
    middle = points.mean(1)
    here = np.zeros(len(points), int)
    for n, p in enumerate(middle):
        whole = area(a, b, c)
        least = np.min([area(p[:2], b, c) / whole, area(a, p[:2], c) / whole, area(a, b, p[:2]) / whole], 0)
        here[n] = (least - abs(corners[:, :, 2].mean(1) - p[2]) * .5).argmax()
    uv = np.einsum('nkj,nji->nki', np.concatenate([points[..., :2], np.ones((*points.shape[:2], 1))], -1), way[here]) / 2
    level = part['normals'][part['indices']].mean(1)[:, 2] > .7
    keep = part['uv'][part['indices']]
    uv = np.where(level[:, None, None], uv, keep)
    return part | dict(positions=points.reshape(-1, 3), normals=part['normals'][part['indices']].reshape(-1, 3), uv=uv.reshape(-1, 2), indices=np.arange(3 * len(points)).reshape(-1, 3))


def shell(points, radii, first, wide, middle, paint, count=28):
    """A round shape about an upright line. `points` are heights and `radii` go with them. It covers `wide` degrees from `first`."""
    turn = np.radians(first + np.linspace(0, wide, count + 1))
    out = np.stack([np.cos(turn), np.sin(turn)], 1)
    where, normals, uv, faces = [], [], [], []
    for (z0, z1), (r0, r1) in zip(zip(points, points[1:]), zip(radii, radii[1:])):
        start, slope = len(where), np.array([z1 - z0, r0 - r1]) / max(np.hypot(z1 - z0, r0 - r1), 1e-9)
        for z, r in ((z0, r0), (z1, r1)):
            where += [(*(middle + side * r), z) for side in out]
            normals += [(*(side * slope[0]), slope[1]) for side in out]
            uv += [(a * .06 / 2, z / 2) for a in turn]
        for n in range(count):
            a, b, c, d = start + n, start + n + 1, start + count + 1 + n, start + count + 2 + n
            faces += [(a, b, d), (a, d, c)]
    return dict(texture=paint, lightmap=True, new=True, positions=np.array(where, float), normals=np.array(normals, float), uv=np.array(uv), indices=np.array(faces))


def poles(original, parts):
    """The poles on the consoles of the bridge and of the halls. A pale shell goes all the way round the foot. Higher up it covers only one side of a dark core, as in the original."""
    found, cores = [], []
    for mesh in original:
        if mesh['texture'] not in ('lhr_wall07', 'lhr_wall08'):
            continue
        points, faces = np.asarray(mesh['points'], float), np.asarray(mesh['faces']).reshape(-1, 3)
        apart = carried.pieces(points, faces)
        for n in np.unique(apart):
            p = points[np.unique(faces[apart == n])]
            low, high = p.min(0), p.max(0)
            if max(high[:2] - low[:2]) > .15 or high[2] - low[2] < 1.5:
                continue
            middle = (low + high)[:2] / 2
            if mesh['texture'] == 'lhr_wall07':
                cores.append((middle, low[2], high[2]))
                continue
            corners = points[faces[apart == n]]
            normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])[:, :2]
            away = corners.mean(1)[:, :2] - middle
            side = normal[(np.ptp(corners[:, :, 2], 1) > .8) & ((normal * away).sum(1) > 0) & (np.hypot(*away.T) > .035)].sum(0)
            found.append((middle, np.degrees(np.arctan2(*side[::-1])), low[2], high[2]))
    new, kept = [], []
    for middle, side, low, high in found:
        core = [(a, b) for at, a, b in cores if np.hypot(*(at - middle)) < .06]
        top = max([b for _, b in core] or [high])
        foot = min([a for a, _ in core] or [1.435]) + .005                                        # Here the shell opens.
        around = lambda heights, radii, paint: new.append(shell(heights, radii, 0, 360, middle, paint))
        around((low, foot - .015, foot, foot), (.058, .058, .052, .040), POLE)
        around((foot - .010, top), (.040, .040), POLEDARK)
        for radius, turned in ((.058, 1), (.050, -1)):                                           # Both sides of the shell.
            part = shell((foot, high), (radius, radius), side - 100, 200, middle, POLE)
            new.append(part if turned > 0 else part | dict(normals=-part['normals'], indices=part['indices'][:, ::-1]))
        for z, turned in ((high, 1), (foot + .0001, -1)):                                               # Its upper and lower edge.
            part = shell((z, z), (.058, .050), side - 100, 200, middle, POLE)
            new.append(part | dict(normals=np.tile([0., 0, turned], (len(part['normals']), 1)), indices=part['indices'] if turned > 0 else part['indices'][:, ::-1]))
        for z in np.arange(low + .30, high - .1, .52):                                            # The thin joints.
            for x in (z, z + .035):
                new.append(shell((x, x + .006), (.0586, .0586), 0 if x < foot - .01 else side - 100, 360 if x < foot - .01 else 200, middle, POLEDARK))
    places = np.array([middle for middle, *_ in found])
    for part in parts:                                                                            # The poles of the first version go.
        points, faces = part['positions'], part['indices']
        apart, stays = carried.pieces(points, faces), np.ones(len(faces), bool)
        far = np.hypot(*(points[:, None, :2] - places[None]).transpose(2, 0, 1))
        for n in np.unique(apart):
            used = np.unique(faces[apart == n])
            if (far[used].max(0) < .125).any() and points[used, 2].min() > .60 and points[used, 2].min() < 3.0:
                stays[apart == n] = False
        kept.append(part | dict(indices=faces[stays]))
    return [part for part in kept if len(part['indices'])] + new


def sheets(parts):
    """The parts in three stretches of the room. Each stretch has a light texture of its own, so that the shadows stay sharp."""
    out = []
    for part in parts:
        if not part['lightmap']:
            out.append(part)
            continue
        points, faces = part['positions'], part['indices']
        number = np.unique(carried.pieces(points, faces), return_inverse=True)[1].reshape(-1)
        middle = np.bincount(number, points[faces][:, :, 1].mean(1)) / np.bincount(number)
        zone = np.digitize(middle, ZONES)[number]
        out += [part | dict(indices=faces[zone == n], sheet=str(n + 1)) for n in np.unique(zone)]
    return out


def faces(original, cut):
    """The flat faces of the original that the first version left in place, with new paints. `cut` holds the numbers of the meshes that are gone."""
    out = []
    for mesh in original:
        if mesh['kjk_index'] in cut or mesh['texture'] not in FACES:
            continue
        texture, lay = FACES[mesh['texture']]
        points, normals = np.asarray(mesh['points'], float), np.asarray(mesh['normals'], float)
        way = abs(normals).argmax(1)[:, None]
        flat = np.where(way == 1, points[:, [0, 2]], np.where(way == 0, points[:, 1:], points[:, :2]))
        uv = {'box': flat / 2, 'lines': flat * station.LINES, 'half': np.asarray(mesh['uv'], float) / 2}.get(lay, np.asarray(mesh['uv'], float))
        out.append(dict(texture=texture, lightmap=texture not in (BANK, SCREEN), positions=points, normals=normals, uv=uv, indices=np.asarray(mesh['faces']).reshape(-1, 3), new=True))
    return out


def grilles(original, count=9, thick=.021, detail=8):
    """Round bars over the dark sides of the two steps, where the original paints pipes. `original` holds the meshes of the original room."""
    mesh = original[PIPES]
    corners = np.asarray(mesh['points'], float)[np.asarray(mesh['faces']).reshape(-1, 3)]
    middle = corners.mean(1)
    here = (middle[:, 1] > 7.4) & (middle[:, 1] < 8.4) & (middle[:, 2] < .7)
    out = []
    for side in (-1, 1):
        q = np.unique(corners[here & ((middle[:, 0] - MIDDLE) * side > 0)].reshape(-1, 3).round(4), axis=0)
        y0, y1 = q[:, 1].min() + .03, q[:, 1].max() - .03
        foot, head = (q[abs(q[:, 2] - z) < .02][:, 0].mean() for z in (q[:, 2].min(), q[:, 2].max()))
        way = np.array([-side, 0, 0])
        for t in (np.arange(count) + .5) / count:
            centre = np.array([foot + (head - foot) * t, 0, q[:, 2].min() + np.ptp(q[:, 2]) * t]) + way * .012
            turn = np.linspace(0, 2 * np.pi, detail + 1)
            round_ = np.stack([np.cos(turn), 0 * turn, np.sin(turn)], 1)
            points = np.concatenate([centre + round_ * thick + [0, y, 0] for y in (y0, y1)])
            k = np.arange(detail)
            faces = np.concatenate([np.stack([k, k + 1, k + detail + 2], 1), np.stack([k, k + detail + 2, k + detail + 1], 1)])
            flat = np.stack([points[:, 1], np.tile(turn * thick, 2)], 1)
            if (np.cross(points[faces[0, 1]] - points[faces[0, 0]], points[faces[0, 2]] - points[faces[0, 0]]) @ round_[0]) < 0:
                faces = faces[:, ::-1]
            out.append(dict(texture='h2_rim', lightmap=True, positions=points, normals=np.tile(round_, (2, 1)), uv=flat, indices=faces, new=True))
    return out


def fillers():
    """Dark blocks inside the south wall. They close the slits round both doors, where the halves of the doorway meet."""
    out = []
    for x in (-4.94, 5.43):
        for low, high in (((-2.9, -11.0, 2.755), (2.9, -10.67, 3.02)), ((-3.3, -11.02, -.12), (3.3, -10.45, -.03)),
                          ((-2.95, -11.02, -.12), (-2.83, -10.82, 3.02)), ((2.83, -11.02, -.12), (2.95, -10.82, 3.02))):
            out.append(trims.block('rs_iron', np.add(low, (x, 0, 0)), np.add(high, (x, 0, 0)), (0, 1), .003))
    return out


def lights(offset):
    """One light for every lamp and every screen that can be seen."""
    out = []

    def lamp(at, colour, radius, aim, way=(0, 0, 0), half=0.0, cone=0, air=0):
        out.append(dict(at=np.add(at, offset), colour=colour, radius=radius, aim=aim, cone=cone, way=way, half=half, air=air))

    for side in (-1, 1):
        at = lambda x, y, z: (MIDDLE + side * x, y, z)
        lamp(at(8.95, -10.13, 1.86), WHITE * .75, 6.0, (-side, 0, 0), UP, 1.6, air=.3)                    # The tall lamps beside the doors.
        lamp(at(4.95, -8.7, 1.55), WHITE * 2.7, 3.2, (0, -1, .10), ACROSS, 1.0, cone=.45)                               # Their light on the doors.
        lamp(at(6.10, -1.04, 1.83), WHITE * .9, 4.0, (-side, 0, 0), UP, .5, air=.3)                       # The lamps in the round frames.
        lamp(at(4.66, 7.35, 1.83), WHITE * .9, 4.0, (-side, 0, 0), UP, .5, air=.3)
        for x, y in ((5.72, 1.83), (5.20, 4.33), (3.20, 10.67), (2.52, 14.04), (1.60, 16.62)):            # The strips between the control boards.
            lamp(at(x, y, .98), WHITE * (.38 if y < 5 else .42), 2.6, (-side * .25, 0, .97), ACROSS, .25, air=.2)
        for x, y, z in ((6.05, 1.90, 1.10), (5.53, 4.39, 1.10), (3.90, 9.88, 1.2), (3.55, 11.56, 1.2), (3.18, 13.24, 1.2)):       # The screens of the desks.
            lamp(at(x, y, z), AMBER * .32, 1.8, (-side * .85, -.2, .3), ALONG, .2)
        for y in (-8.2, -6.2, -4.2):                                                                      # The star charts throw their light on the deck and the ceiling.
            lamp(at(6.0, y, 1.3), CHART * .20, 4.6, (0, 0, 0), UP, .6)
        for x, y in ((5.6, 3.0), (3.4, 11.5)):                                                            # The desks throw light up to the ceiling.
            lamp(at(x - .4, y, 1.3), WHITE * (.25 if y < 5 else .55), 4.2, (0, 0, 1), ALONG, 2.0)
    for x in (-.46, .23):                                                                                 # The lamps in the shaft.
        lamp((x, -10.1, 2.04), WHITE * .7, 3.4, (0, 1, 0), UP, 1.2)
    for y in (-5.1, -4.47, -3.85, -1.76, -1.12, -.51):                                                    # The cans over the middle desk.
        lamp((-.12, y, 2.80), WHITE * .7, 3.0, (0, 0, -1), cone=.4, air=.4)
    for x, y, way in ((-.58, -5.81, -1), (-.58, -2.42, -1), (.36, -4.97, 1), (.36, -1.59, 1)):            # The strips on the middle desk.
        lamp((x, y, 1.10), WHITE * .5, 2.4, (way * .4, 0, .9), ACROSS, .3, air=.2)
    for x in (-2.76, .25, 3.25):                                                                          # The lamps in the steps.
        lamp((x, 6.84, .42), WHITE * .5, 2.4, (0, -.4, .9), ALONG, .3, air=.2)
    for x in (-.55, 1.03):                                                                                # The pit.
        for y in (10.25, 11.95):
            lamp((x, y, -.45), AMBER * .8, 1.7, (.24 - x, 0, .2), ALONG, .5)
    for x in (-.59, 1.08):                                                                                # The two screens under the front window.
        lamp((x, 16.9, 1.2), AMBER * .4, 2.0, (0, -1, 0), ACROSS, .3)
    for x in (-.15, .62):                                                                                 # The two screens overhead.
        lamp((x, 15.15, 3.75), AMBER * .3, 2.0, (0, -.6, -.8), ACROSS, .2)
    for y, x in ((-6.5, 4.2), (-6.5, -3.7), (-.2, 3.2), (-.2, -2.7), (3.5, .24), (6.2, .24), (10.5, .24), (14.5, .24)):     # The light that the deck throws back.
        lamp((x, y, .9), WHITE * (.95 if y > 8 else .15 if y < -5 else .7 if y > 5 else .34), 4.6, (0, 0, 1), ACROSS, 1.6)
        lamp((x, y, 2.9), WHITE * (.10 if y < -5 else .16 if y > 8 else .32), 4.2, (0, 0, -1), ACROSS, 1.6)
    return out


# Where the original's own lamps go dark.
DARKENED = [(corridor.SHIP_LAMPS + ('lhr_panl02', 'lhr_panl03', 'plc_map01'), at, 7.0) for at in ((-6.5, -7, 1.8), (7, -7, 1.8), (.24, -7, 1.8), (-4, 1.5, 1.8), (4.5, 1.5, 1.8), (-2.5, 9, 1.8), (3, 9, 1.8), (.24, 15, 1.8))]


def bank_picture(size=1024):
    """Four clear glass tubes with a bright wire, one above the other."""
    y, x = np.mgrid[0:size, 0:size] / size
    row = (y * 4) % 1
    round_ = np.clip(1 - ((row - .5) / .46) ** 2, 0, 1) ** .5
    end = np.clip(np.minimum(x, 1 - x) / .05, 0, 1)
    glow = round_ * (.55 + .45 * end)
    wire = np.exp(-((row - .5) / .13) ** 2) * np.clip(np.minimum(x, 1 - x) / .10, 0, 1)
    body = (abs(x - .5) < .15) & (abs(row - .5) < .20)
    edge = (abs(abs(x - .5) - .15) < .004) & (abs(row - .5) < .20) | (abs(abs(row - .5) - .20) < .012) & (abs(x - .5) < .15)
    light = np.clip(.18 + .72 * glow + .25 * wire + .06 * body - .16 * edge, 0, 1)
    cap = np.minimum(x, 1 - x) < .035
    light = np.where(cap, .30 + .30 * round_, light)
    tint = np.stack([.70 + .30 * light, .88 + .12 * light, np.ones_like(light)], -1)
    return light[..., None] * tint


def ship_top(line, k):
    """A two-seated fighter from above, as thin lines. `line` draws points between -1 and 1."""
    for s in (-1, 1):
        line([(0, -.92), (s * .05, -.80), (s * .09, -.45), (s * .13, -.12), (s * .15, .20), (s * .11, .42), (0, .47)], k)
        line([(s * .13, -.12), (s * .34, .02), (s * .72, .10), (s * .74, .26), (s * .36, .27), (s * .15, .20)], k)
        line([(s * .26, .27), (s * .26, .52), (s * .36, .55), (s * .40, .27)], k)
        line([(s * .72, .10), (s * .72, -.30)], k)
        line([(s * .69, -.02), (s * .75, -.02)], k)
        line([(s * .34, .02), (s * .36, .27)], 1)
        line([(s * .52, .06), (s * .54, .265)], 1)
        line([(0, -.40), (s * .055, -.34), (s * .06, -.10), (0, -.04)], k)
        line([(0, -.24), (s * .06, -.24)], 1)


def ship_side(line, k):
    """The same fighter from the side."""
    line([(-.92, .05), (-.62, -.02), (-.30, -.08), (-.16, -.20), (.10, -.21), (.24, -.10), (.60, -.08), (.70, .02), (.66, .12), (.10, .16), (-.50, .13), (-.92, .05)], k)
    line([(-.30, -.08), (.24, -.10)], 1)
    line([(-.02, -.21), (.00, -.09)], 1)
    line([(.20, .02), (.78, .02), (.82, .06), (.78, .11), (.20, .11), (.20, .02)], k)
    line([(.30, .15), (.42, .42), (.62, .42), (.60, .13)], k)
    line([(-.10, .42), (.62, .42)], k)
    line([(.34, -.09), (.50, -.38), (.66, -.38), (.62, -.08)], k)


def screens_picture(size=2048):
    """The four amber screens: a clear one, a fighter from above, the same fighter from the side, and a scope. The places are those of the original."""
    big, h = size, size // 2
    picture = Image.new('RGB', (big, big), (13, 17, 23))
    draw = ImageDraw.Draw(picture)
    rng = np.random.default_rng(907)
    line_of, faint = (255, 214, 40), (232, 150, 22)
    glow = np.zeros((h, h, 3))
    y, x = np.mgrid[0:h, 0:h] / h
    middle = np.exp(-(((x - .5) / .62) ** 2 + ((y - .5) / .62) ** 2) * 1.2)
    glass = np.stack([.42 + .42 * middle, .215 + .235 * middle, .004 + .02 * middle], -1) * (1 - .035 * (np.arange(h) % 4 < 2))[:, None, None]
    for n, (left, top) in enumerate(((0, 0), (h, 0), (0, h), (h, h))):
        a, b, c, d = left + .045 * h, top + (.10 if n < 2 else .05) * h, left + .955 * h, top + (.92 if n < 2 else .87) * h
        draw.rounded_rectangle((left + 6, top + 6, left + h - 6, top + h - 6), 26, fill=(24, 30, 38), outline=(58, 68, 80), width=3)
        draw.rounded_rectangle((a - 9, b - 9, c + 9, d + 9), 20, fill=(5, 7, 10))
        mask = Image.new('L', (h, h))
        ImageDraw.Draw(mask).rounded_rectangle((a - left, b - top, c - left, d - top), 14, fill=255)
        picture.paste(Image.fromarray((glass * 255).astype('u1')), (left, top), mask)
        cx, cy, r = (a + c) / 2, (b + d) / 2, (d - b) / 2
        lines = Image.new('RGB', (big, big))
        pen = ImageDraw.Draw(lines)
        put = lambda points, k=3: pen.line([(cx + px * r * .98, cy + py * r * .98) for px, py in points], fill=line_of if k > 1 else faint, width=5 if k > 1 else 3, joint='curve')
        if n == 1:
            ship_top(put, 3)
        elif n == 2:
            ship_side(put, 3)
        elif n == 3:
            for k in (.30, .55, .80):
                pen.ellipse((cx - r * k * 1.15, cy - r * k, cx + r * k * 1.15, cy + r * k), outline=line_of if k == .55 else faint, width=5 if k == .55 else 3)
            put([(-1.02, 0), (1.02, 0)]), put([(0, -.94), (0, .94)])
            put([(-.95, .72), (-.40, -.10), (.30, -.62), (1.0, -.80)], 1), put([(-.9, -.8), (.0, .30), (.95, .62)], 1)
            pen.rectangle((cx - .13 * r, cy - .13 * r, cx + .13 * r, cy + .13 * r), outline=line_of, width=5)
            for k in range(16):
                pen.rectangle((cx + (.62 + .025 * k) * r, cy + (.90 - .30 * rng.random()) * r, cx + (.635 + .025 * k) * r, cy + .90 * r), fill=line_of)
        if n in (1, 2):                                                                                   # Small tables and marks in the corners.
            for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                for k in range(4):
                    if rng.random() < .8:
                        x0 = cx + sx * r * .99 - (0 if sx < 0 else r * .30)
                        y0 = cy + sy * r * .80 + k * r * .045
                        pen.line((x0, y0, x0 + r * rng.uniform(.10, .30), y0), fill=faint, width=5)
                pen.line([(cx + sx * r * .78, cy + sy * r * .92), (cx + sx * r * 1.02, cy + sy * r * .92), (cx + sx * r * 1.02, cy + sy * r * .74)], fill=faint, width=3)
            put([(-1.02, 0), (-.92, 0)], 1), put([(1.02, 0), (.92, 0)], 1)
        whole = np.asarray(picture, float) + .55 * np.asarray(lines.filter(ImageFilter.GaussianBlur(9)), float)
        drawn = np.asarray(lines, float)
        picture = Image.fromarray(np.where(drawn.max(-1, keepdims=True) > 8, drawn, np.minimum(whole, 255)).astype('u1'))
        draw = ImageDraw.Draw(picture)
        strip = top + (.05 if n < 2 else .935) * h                                                        # The buttons in the frame.
        for k in range(9):
            colour = [(40, 48, 58), (70, 150, 255), (255, 214, 60)][int(rng.choice(3, p=(.6, .2, .2)))]
            draw.rounded_rectangle((a + (.06 + .10 * k) * h - 12, strip - 9, a + (.06 + .10 * k) * h + 12, strip + 9), 5, fill=colour)
    return np.asarray(picture, float) / 255


def paints(folder):
    """The paints that only this room has. The numbers are the mean colours of the original's pictures."""
    for source, name, colour in (('rs_crown', POLE, (226, 219, 202)), ('rs_crown', HALLPOLE, (168, 182, 190)), ('rs_worn', POLEDARK, (52, 44, 46)), ('h2_passdeck', DECK, (109, 117, 118)), ('rs_tread', PAD, (74, 66, 67)), ('rs_desk', BROWN, (90, 78, 80)), ('rs_frame', RED, (140, 85, 93)), ('h2_oxide', DARKRED, (92, 66, 71)),
                                 ('rs_crown', ROOF, (170, 176, 177)), ('rs_crown', WHITEROOF, (218, 225, 226)), ('rs_tread', CHAIR, (134, 137, 120)), ('rs_tread', DARKCHAIR, (84, 90, 89)), ('rs_panels', PANEL, (215, 221, 221)), ('rs_panels', CHARTWALL, (135, 159, 161)), ('rs_panels', REDPANEL, (158, 95, 104))):
        station.tinted(folder, source, name, colour)
    corridor.pale_fields(folder, DECK, 1.07)                                                              # The original's signs shine, so they look paler than the deck round them.
    for name, picture, strength in ((BANK, bank_picture(), .7), (SCREEN, screens_picture(), .8), (LIT, np.ones((16, 16, 3)) * [1.0, .72, .34], .5)):
        paint.tga(folder / f'{name}.tga', picture[::-1])
        paint.tga(folder / f'{name}_e.tga', picture[::-1])
        (folder / f'{name}_e.txi').write_text(f'emissive_strength {strength}\n')
