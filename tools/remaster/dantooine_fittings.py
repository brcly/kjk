"""The Enclave's doors, lamps and doorway pipes on Dantooine, and the grass
that must not grow through floors and vehicles.

The original paints these parts on flat meshes. Here they are real shapes of
the same size in the same places. The door keeps the original's 13 moving
parts, so the game's own animation moves them.
"""
import numpy as np

import dantooine_speeders
from hardware import Kit, tilt, unit

DOOR, BASE, DARK, STEEL, BLACK = 'dr_door', 'dr_doorbase', 'ds_dark', 'ds_steel', 'ds_black'
TUBE, BACK, SPOT = 'dr_lamp', 'dr_lampback', 'dr_spot'
GLOW = {TUBE: (1.6, 1.6, 1.6), BACK: (.45, .45, .45), SPOT: (2.5, 2.5, 2.5)}
LAMP, TRIM = 'lza_lit01', 'lda_trim01'
LAMPS = (LAMP, 'lda_lite01')
DOORS = (('man14aa_door01', (98.25, 173.25, 0)), ('man14aa_door02', (108.59, 183.508, 1.5)),
         ('man14aa_door03', (108.525, 93.975, 1.5)), ('man14aa_door02', (98.25, 104.25, 0)))
TRIANGLES = dict(mesh07=16, mesh02=16, mesh03=18, object01=84, box02=54, box03=54, box04=66, box07=60, box05=60,
                 box06=66, mesh08=16, mesh09=16, mesh10=10)
MIDDLE = .024    # The two leaves meet a little beside the model's centre.


def moved(kit, turn, place):
    """The kit's parts, turned by a matrix and then moved."""
    turn, place = np.asarray(turn, 'f8'), np.asarray(place, 'f8')
    flip = np.linalg.det(turn) < 0
    for skin, parts in kit.parts.items():
        kit.parts[skin] = [(p @ turn.T + place, n @ turn.T, uv, f[:, ::-1] if flip else f) for p, n, uv, f in parts]
    return kit


def both_sides(build):
    """A part with the same front and back. `build` makes the side at -y."""
    kit = build()
    return kit.merge(moved(build(), np.diag([1, -1, 1]), (0, 0, 0)))


def upper(seed, x0, x1, face, slats, notch=None):
    """The red upper part of one leaf. `notch` is the side that the lock is
    on. Parts slide into each other, so nothing goes deeper than 8 cm."""
    kit = Kit(seed)
    z0, z1, deep, wide = .675, 2.929, .082, .085
    front, back = -face, -face + deep
    # The lock sits in a gap at the foot of the leaves' meeting edges.
    gap = 0 if notch is None else (.196 if notch < 0 else .194)
    ends = (x0 + (gap if notch == 1 else 0), x1 - (gap if notch == -1 else 0))
    kit.block(DOOR, (ends[0], front, z0), (ends[1], back, z0 + .095), .009)
    kit.block(DOOR, (x0, front, z1 - .085), (x1, back, z1), .009)
    for side, low, high in ((1, x0, x0 + wide), (-1, x1 - wide, x1)):
        kit.block(DOOR, (low, front, .938 if side == notch else z0 + .095), (high, back, z1 - .085), .009)
    left, right, foot, top = x0 + wide, x1 - wide, z0 + .095, z1 - .085
    # A thin inner frame, as in the original's picture.
    rail = (max(left, ends[0]), min(right, ends[1]))
    for low, high in (((rail[0], foot), (rail[1], foot + .035)), ((left, top - .035), (right, top)),
                      ((left, 1.0 if notch == 1 else foot + .035), (left + .035, top - .035)),
                      ((right - .035, 1.0 if notch == -1 else foot + .035), (right, top - .035))):
        kit.block(DOOR, (low[0], front + .016, low[1]), (high[0], back, high[1]), .006)
    left, right, foot, top = left + .035, right - .035, foot + .035, top - .035
    sheet = np.array([[(left, front + .062, foot), (right, front + .062, foot)], [(left, front + .062, top), (right, front + .062, top)]])
    kit.grid(BLACK, sheet, np.tile([0., -1, 0], (2, 2, 1)))
    step = (right - left) / slats
    # The lock's own frame hides the foot of the slats next to it.
    # That frame ends in the gap between two slats.
    count = None if notch is None else int(np.ceil((.36 - (wide + .035)) / step))
    reach = None if notch is None else ((right - count * step, x1) if notch < 0 else (x0, left + count * step))
    for index in range(slats):
        a, b = left + index * step + .010, left + (index + 1) * step - .010
        low = foot + .004
        if reach and b > reach[0] + .012 and a < reach[1] - .012:
            low = 1.075
        kit.block(DOOR, (a, front + .024, low), (b, front + .058, top - .004), .010)
    if reach:
        over, beside = (reach[0], reach[1]), (reach[0], x1 - gap) if notch < 0 else (x0 + gap, reach[1])
        kit.block(DOOR, (over[0], front + .006, .938), (over[1], front + .07, 1.065), .012)
        kit.block(DOOR, (beside[0], front + .006, foot - .02), (beside[1], front + .07, .950), .012)
    return kit


def lower(seed, x0, x1, face, side=None):
    """The grey foot of one leaf. `side` is where its locking bolt stands."""
    kit = Kit(seed)
    z0, z1, deep = .036, .672, .075
    front, back = -face, -face + deep
    kit.block(BASE, (x0, front, z0), (x1, back, z0 + .10), .010)
    kit.block(BASE, (x0, front, z1 - .11), (x1, back, z1), .010)
    bolt = None if side is None else sorted((MIDDLE + side * .055, MIDDLE + side * .235))
    ends = [x0 + .10, x1 - .10]
    if bolt:
        ends = [x0 + .10, bolt[0] - .07] if side < 0 else [bolt[1] + .07, x1 - .10]
    posts = [(x0, ends[0]), (ends[1], x1)]
    for low, high in posts:
        cuts = [(low, high)]
        if bolt and low < bolt[0] and high > bolt[1]:
            cuts = [(low, bolt[0]), (bolt[1], high)]
        for a, b in cuts:
            if b - a > .012:
                kit.block(BASE, (a, front, z0 + .10), (b, back, z1 - .11), .008)
    kit.block(BASE, (ends[0], front + .028, z0 + .10), (ends[1], back, z1 - .11), .004)
    middle = (ends[0] + ends[1]) / 2
    for z in (.24, .46):
        for index in (-1, 0, 1):
            kit.pipe(STEEL, [(middle + index * .075 - .022, front + .027, z), (middle + index * .075 - .014, front + .010, z),
                             (middle + index * .075 + .014, front + .010, z), (middle + index * .075 + .022, front + .027, z)], .006, 8, 4)
    if bolt:
        # Three small covers, and the bolt that holds the leaves together.
        near = ends[1] - .15 if side < 0 else ends[0] + .15
        for z in (.19, .32, .45):
            kit.block(BASE, (near - .10, front + .012, z), (near + .10, front + .036, z + .075), .008)
            kit.block(DARK, (near - .03, front + .008, z + .028), (near + .07, front + .016, z + .045), .003)
        x, y = sum(bolt) / 2, front + .046
        wall = np.array([[(bolt[0], back - .004, z0 + .1), (bolt[1], back - .004, z0 + .1)],
                         [(bolt[0], back - .004, z1 - .11), (bolt[1], back - .004, z1 - .11)]])
        kit.grid(BLACK, wall, np.tile([0., -1, 0], (2, 2, 1)))
        kit.turned(STEEL, [(.14, 0), (.14, .022), (.24, .022), (.245, .036), (.29, .036), (.295, .024), (.40, .024), (.405, .040),
                           (.44, .040), (.445, .020), (.56, .020)], (x, y, 0), (0, 0, 1), 18)
        for off in (-.052, .052):
            kit.pipe(DARK, [(x + off, y + .006, .14), (x + off, y + .006, .56)], .011, 8)
        for z in (.20, .345, .50):
            kit.block(DARK, (bolt[0] + .008, front + .020, z), (bolt[1] - .008, front + .050, z + .025), .005)
    return kit


def lock():
    """The box over the joint, with its two blue lights."""
    kit = Kit(75)
    x0, x1, z0, z1, front = -.175, .222, .673, .933, -.136
    kit.block(DOOR, (x0, front, z0), (x1, front + .13, z0 + .045), .010)
    kit.block(DOOR, (x0, front, z1 - .05), (x1, front + .13, z1), .010)
    for low, high in ((x0, x0 + .05), (x1 - .05, x1)):
        kit.block(DOOR, (low, front, z0 + .045), (high, front + .13, z1 - .05), .010)
    kit.block(DARK, (x0 + .05, front + .034, z0 + .045), (x1 - .05, front + .13, z1 - .05), .003)
    kit.block(BLACK, (x0 + .06, front + .026, .795), (x1 - .06, front + .040, .872), .004)
    for x in (-.075, .018):
        kit.turned(STEEL, [(0, .024), (.008, .024), (.010, .017)], (x, front + .026, .834), (0, -1, 0), 20)
        kit.turned(SPOT, [(0, .017), (.007, .015), (.011, .008), (.012, 0)], (x, front + .026, .834), (0, -1, 0), 20)
        kit.block(BLACK, (x - .022, front + .022, .722), (x + .022, front + .036, .785), .003)
        for z in (.732, .752, .772):
            kit.block(STEEL, (x - .015, front + .014, z - .005), (x + .015, front + .026, z + .005), .002)
    kit.block(DOOR, (.105, front + .020, .728), (.145, front + .036, .768), .006)
    return kit


def door():
    """Every part of `dor_lda03` by its node."""
    leaf = lambda *facts: both_sides(lambda: upper(*facts))
    foot = lambda *facts: both_sides(lambda: lower(*facts))
    made = dict(box02=leaf(61, -3.369, -2.224, .282, 6), box03=leaf(62, -2.222, -1.262, .214, 6),
                box04=leaf(63, -1.259, MIDDLE - .002, .122, 8, -1), box06=leaf(64, MIDDLE + .002, 1.307, .122, 8, 1),
                box05=leaf(65, 1.310, 2.269, .214, 6), box07=leaf(66, 2.271, 3.417, .282, 6),
                mesh07=foot(67, -3.369, -2.224, .281), mesh02=foot(68, -2.222, -1.262, .213),
                mesh03=foot(69, -1.259, MIDDLE - .002, .121, -1), mesh10=foot(70, MIDDLE + .002, 1.307, .121, 1),
                mesh09=foot(71, 1.310, 2.269, .213), mesh08=foot(72, 2.271, 3.417, .281), object01=both_sides(lock))
    for name, low, high in (('box04', -1.25, MIDDLE - .004), ('box06', MIDDLE + .004, 1.30)):
        made[name].block(DARK, (low, -.042, .04), (high, .042, 2.92), .004)
    return {node: dict(triangles=TRIANGLES[node], surfaces=kit.surfaces(GLOW)) for node, kit in made.items()}


def furniture(place, doors=DOORS):
    """The entries for a room file. `place` is the room's own offset."""
    parts = door()
    print('dor_lda03', sum(len(s['indices']) // 3 for part in parts.values() for s in part['surfaces']), 'triangles', flush=True)
    names = sorted({name for name, _ in doors})
    return [dict(template=name, anchors=[(np.array(at) - place).round(4).tolist() for other, at in doors if other == name],
                 rig=dict(model='dor_lda03', parts=parts)) for name in names]


def pieces(mesh):
    """The triangles of a mesh in groups that share corners."""
    name = np.unique(mesh['points'].round(2), axis=0, return_inverse=True)[1].ravel()[mesh['faces']]
    group = np.arange(len(name))
    while True:
        # Each corner takes the lowest number of its triangles, and back.
        least = np.full(name.max() + 1, len(name))
        np.minimum.at(least, name.ravel(), np.repeat(group, 3))
        lower = least[name].min(1)
        if (lower == group).all():
            break
        group = lower
    return [mesh['faces'][group == g] for g in np.unique(group)]


def frame_of(points, uv, faces):
    """Where a flat picture lies: its corner, and its steps along u and v."""
    corners, at = points[faces].reshape(-1, 3), uv[faces].reshape(-1, 2)
    start, along, up = np.linalg.lstsq(np.column_stack([np.ones(len(at)), at]), corners, rcond=None)[0]
    out = unit(np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]]).sum(0))
    return start, along, up, out, at.min(0), at.max(0)


def lamp(seed, points, uv, faces):
    """One lamp. The picture holds four tubes, a quarter of its height each."""
    start, along, up, out, low, high = frame_of(points, uv, faces)
    x, tall = unit(along), np.linalg.norm(up)
    long = np.linalg.norm(along)
    y = unit(up - x * (up @ x))
    square = np.cross(x, y)
    turn = np.stack([x, y, square if square @ out > 0 else -square], 1)
    middle = start + along * (low[0] + high[0]) / 2 + up * (low[1] + high[1]) / 2
    wide, high_ = (high - low) * (long, tall) / 2
    kit = Kit(seed)
    rim = min(.028, high_ * .3)
    back = np.array([[(-wide, -high_, .003), (wide, -high_, .003)], [(-wide, high_, .003), (wide, high_, .003)]])
    kit.grid(BACK, back, np.tile([0., 0, 1], (2, 2, 1)), np.array([[(0, 0), (1, 0)], [(0, 1), (1, 1)]]))
    for side in (-1, 1):
        kit.block(STEEL, (-wide, side * high_, -.01), (wide, side * (high_ - rim), .036), .006)
        kit.block(STEEL, (side * wide, -high_ + rim, -.01), (side * (wide - rim), high_ - rim, .036), .006)
    count = max(int(round((high[1] - low[1]) / .25)), 1)
    lengths = max(int(round(high[0] - low[0])), 1)
    radius = min((high_ - rim) / count * .55, .045)
    for row in range(count):
        level = (high_ - rim) * ((2 * row + 1) / count - 1)
        for index in range(lengths):
            a = -wide + rim + (2 * wide - 2 * rim) * index / lengths + .006
            b = -wide + rim + (2 * wide - 2 * rim) * (index + 1) / lengths - .006
            around = np.linspace(0, 2 * np.pi, 17)
            ring = np.stack([np.zeros(17), np.cos(around), np.sin(around)], 1)
            line = np.stack([ring * radius + (s, level, radius * .9) for s in (a + .03, b - .03)])
            kit.grid(TUBE, line, np.stack([ring, ring]), np.stack([np.stack([np.full(17, s), around / (2 * np.pi)], 1) for s in (0, 1)]))
            for s, way in ((a, 1), (b, -1)):
                kit.turned(STEEL, [(0, radius * 1.12), (.032, radius * 1.12), (.036, radius)], (s, level, radius * .9), (way, 0, 0), 16)
    return moved(kit, turn, middle)


def pipes(seed, points, uv, faces, sides=20):
    """The pocket in a doorway, with pipes from the floor to the ceiling."""
    start, along, up, out, low, high = frame_of(points, uv, faces)
    z = unit(along)
    if z[2] < 0:
        z = -z
    x = unit(up - z * (up @ z))
    square = np.cross(x, z)
    out = square if square @ out > 0 else -square
    middle = start + along * (low[0] + high[0]) / 2 + up * (low[1] + high[1]) / 2
    tall, wide = np.linalg.norm(along) * (high[0] - low[0]) / 2, np.linalg.norm(up) * (high[1] - low[1]) / 2
    kit = Kit(seed)
    back = np.array([[(-wide, 0, -tall), (wide, 0, -tall)], [(-wide, 0, tall), (wide, 0, tall)]])
    kit.grid(BLACK, back, np.tile([0., 1, 0], (2, 2, 1)))
    for share, radius, skin in ((-.74, .030, STEEL), (-.38, .044, STEEL), (.02, .024, DARK), (.24, .018, 'ds_rust'), (.60, .050, STEEL)):
        kit.turned(skin, [(-tall, radius), (tall, radius)], (share * wide, radius + .004, 0), (0, 0, 1), sides)
        for level in (-.55, .25, .72):
            kit.turned(DARK, [(-.03, radius), (-.03, radius + .007), (.03, radius + .007), (.03, radius)],
                       (share * wide, radius + .004, level * tall), (0, 0, 1), sides)
    for level in (-.86, -.30, .02, .48, .90):
        kit.block(DARK, (-wide, .002, level * tall - .02), (wide, .030, level * tall + .02), .006)
    turn = np.stack([x, out, z], 1)
    return moved(kit, turn, middle)


def nearest_light(walls, at):
    """The light texture and its coordinates on the wall nearest to a place."""
    best = None
    for mesh in walls:
        if not mesh['lightmap']:
            continue
        corner = mesh['points'][mesh['faces']]
        away = np.linalg.norm(corner.mean(1) - at, axis=1)
        # Large triangles have far centres, so count from their edges.
        away = np.minimum(away, np.linalg.norm(corner - at, axis=2).min(1))
        index = away.argmin()
        if best is None or away[index] < best[0]:
            best = away[index], mesh['lightmap'], mesh['uv2'][mesh['faces'][index]].mean(0)
    return best[1:]


def fittings(room, meshes, walls, place, plain='dr_concrete'):
    """The lamps and pipe pockets of one room, in the area's coordinates.
    Gives the room file's surfaces with the original's light names, and the
    cuts for the meshes that they replace."""
    surfaces, cuts = [], {}

    def add(kit, light):
        for surface in kit.surfaces(GLOW):
            for name in ('positions', 'normals', 'uv'):
                surface[name] = np.asarray(surface[name])
            surface['indices'] = np.asarray(surface['indices'])
            surface['positions'] = surface['positions'] - place
            if 'glow' not in surface:
                surface.update(lightmap=light[0], uv2=np.tile(light[1], (len(surface['positions']), 1)))
            surfaces.append(surface)
    for number, mesh in enumerate(meshes):
        faces, uv = mesh['faces'], mesh['uv']
        cuts[mesh['node']] = len(faces)
        if mesh['texture'] in LAMPS:
            for index, piece in enumerate(pieces(mesh)):
                kit = lamp(200 + number * 20 + index, mesh['points'], uv, piece)
                add(kit, nearest_light(walls, mesh['points'][piece].mean((0, 1))))
            continue
        shown = (uv[faces][:, :, 1] % 1).mean(1) < .3
        kept = faces[~shown]
        skin = 'dr_trim'
        if len(faces) < 8:
            # The end of the bridge shows a stretched picture of the whole
            # trim. It gets the bridge's own concrete, `plain`.
            kept, shown, skin = faces, np.zeros(len(faces), bool), plain
            uv = mesh['points'][:, [0, 2]] / 3
        spot = mesh['points'][kept].reshape(-1, 3)
        flat = unit(np.cross(spot[1::3] - spot[::3], spot[2::3] - spot[::3]))
        surfaces.append(dict(texture=skin, lightmap=mesh['lightmap'], positions=spot - place, normals=np.repeat(flat, 3, 0),
                             uv=uv[kept].reshape(-1, 2), uv2=mesh['uv2'][kept].reshape(-1, 2), indices=np.arange(len(spot))))
        if shown.any():
            for index, piece in enumerate(pieces(mesh | dict(faces=faces[shown]))):
                add(pipes(300 + number * 20 + index, mesh['points'], uv, piece),
                    (mesh['lightmap'], mesh['uv2'][piece].mean((0, 1))))
    return merged(surfaces), cuts


def merged(surfaces):
    """One surface for each material and light texture."""
    groups = {}
    for surface in surfaces:
        groups.setdefault((surface['texture'], surface.get('lightmap')), []).append(surface)
    out = []
    for parts in groups.values():
        starts = np.cumsum([0] + [len(part['positions']) for part in parts])
        columns = [name for name in ('positions', 'normals', 'uv', 'uv2') if name in parts[0]]
        out.append(parts[0] | {name: np.concatenate([part[name] for part in parts]) for name in columns}
                   | dict(indices=np.concatenate([part['indices'] + start for part, start in zip(parts, starts)])))
    return out


def covers(walls, speeders=True):
    """Triangles that no grass may grow through, in the area's coordinates:
    the walls and floors of the Enclave and the two speeders."""
    out = [mesh['plain']['points'][mesh['plain']['faces']] for mesh in walls]
    if not speeders:
        return np.concatenate(out)
    for facts, build in zip(dantooine_speeders.PLACES, (dantooine_speeders.red_speeder, dantooine_speeders.blue_speeder)):
        turn = tilt(np.degrees(facts['bearing']), 2)
        for kit in build().values():
            for parts in kit.parts.values():
                out += [(p @ turn.T + facts['at'])[f] for p, _, _, f in parts]
    return np.concatenate(out)


def covered(feet, triangles, height=1.1):
    """Which feet have a triangle less than `height` above them."""
    order = np.argsort(feet[:, 0])
    feet = feet[order]
    hidden = np.zeros(len(feet), bool)
    low, high = triangles.min(1), triangles.max(1)
    starts, ends = np.searchsorted(feet[:, 0], low[:, 0]), np.searchsorted(feet[:, 0], high[:, 0])
    a = triangles[:, 0]
    u, v = triangles[:, 1] - a, triangles[:, 2] - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    for i in np.flatnonzero((ends > starts) & (np.abs(det) > 1e-7)):
        some = slice(starts[i], ends[i])
        near = feet[some]
        if near[:, 2].min() > high[i, 2]:
            continue
        d = near[:, :2] - a[i, :2]
        s = (d[:, 0] * v[i, 1] - d[:, 1] * v[i, 0]) / det[i]
        t = (u[i, 0] * d[:, 1] - u[i, 1] * d[:, 0]) / det[i]
        gap = a[i, 2] + s * u[i, 2] + t * v[i, 2] - near[:, 2]
        hidden[some] |= (s >= 0) & (t >= 0) & (s + t <= 1) & (gap > .03) & (gap < height)
    out = np.empty(len(feet), bool)
    out[order] = hidden
    return out
