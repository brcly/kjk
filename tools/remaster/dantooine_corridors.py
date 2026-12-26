"""The corridors, bedrooms and workshop of the Jedi Enclave on Dantooine.

`dantooine_enclave.py --corridors` builds these rooms. Their walls and floors
come from `dantooine_walls.py`. This file makes the skylights, the lamps on
the walls, the pipes, the seats and the light that the bake needs.
"""
import json

import numpy as np

import dantooine_fittings as fittings
import dantooine_halls as halls
import dantooine_walls
import meshwork
from hardware import Kit, unit

CORRIDORS = tuple(f'm13aa_{name}' for name in ('02b', '02c', '02d', '02e', '02f', '02g', '02h', '02i', '02j', '12a', '13a'))
BEDROOMS = ('m13aa_09a', 'm13aa_10a', 'm13aa_11a')
WORKSHOP = 'm13aa_06a'
ROOMS = (*CORRIDORS, *BEDROOMS, WORKSHOP)
LIFT = dict.fromkeys(CORRIDORS, 3.6) | dict.fromkeys(BEDROOMS, 6.) | {WORKSHOP: 5.}
SEATS, WINDOW, LAMP, BED = 'chair03', 'lda_window01', 'lda_lite01', 'lmi_bed01'
# The ceilings above the louvres where a corridor turns. They become glass.
CEILINGS = ('toolong106', 'toolong155', 'toolong166')
# The workshop's hoses are round and need no relief.
HOSES = 'loft31'
# Plain ceiling blocks on which the original's picture is stretched.
STRETCHED = ('toolong104', 'toolong115', 'toolong116', 'toolong149', 'toolong170')
GLASS, HAZE, SHEET, BLANKET = 'dr_daylight', 'dr_haze', 'dr_sheet', 'dr_blanket'
STEEL, BLACK, FRAME = fittings.STEEL, fittings.BLACK, 'dr_rail'
# The skylights are bright. The small windows beside the doorways are dim.
GLOW = fittings.GLOW | {GLASS: (1.5, 1.6, 1.5), HAZE: (.16, .24, .22)}
DAY, WARM = np.array([1., .98, .92]), np.array([1, .92, .78])
# The colour of the lamps on the walls, for the light bake only.
LAMPLIGHT = np.array([22., 10.5, 7.6])


def box(points):
    return points.min(0), points.max(0)


def loaded(path, place, kinds):
    meshes = meshwork.read(path, kinds)
    for mesh in meshes:
        mesh['points'] = mesh['points'] + place
    return meshes


def flats(mesh):
    """The mesh's pieces, divided where they bend or where the picture on
    them is cut."""
    for piece in fittings.pieces(mesh | dict(points=np.column_stack([mesh['points'], mesh['uv']]))):
        corner = mesh['points'][piece]
        ways = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
        solid = np.linalg.norm(ways, axis=1) > 1e-7
        piece, ways = piece[solid], unit(ways[solid])
        chain = (ways @ ways.T > .995).argmax(1)
        for flat in np.unique(chain):
            yield piece[chain == flat]


def shelves(path, place):
    """The lamps on trays: the tray's middle, the way out of the wall, its
    length, whether it hangs, and the original pieces that it replaces."""
    found, gone = [], {}
    frames = [(mesh, piece, *box(mesh['points'][piece].reshape(-1, 3))) for mesh in loaded(path, place, ('lda_trim03',))
              for piece in fittings.pieces(mesh)]
    frames = [f for f in frames if (f[3] - f[2]).max() < 1.05]
    for lamp in loaded(path, place, (LAMP,)):
        for piece in fittings.pieces(lamp):
            low, high = box(lamp['points'][piece].reshape(-1, 3))
            size, middle = high - low, (low + high) / 2
            if not (.7 < size.max() < 1.0 and size[2] < .15):
                continue
            near = [f for f in frames if (f[2] < high + .05).all() and (f[3] > low - .05).all()]
            tray = [f for f in near if (f[3] - f[2])[:2].max() > .8]
            foot = [f for f in frames if (f[3] - f[2])[:2].max() < .6 and tray and (f[2] < tray[0][3] + .06).all() and (f[3] > tray[0][2] - .06).all()]
            if not tray or not foot:
                continue
            side = int(size[1] < size[0])
            reach = (foot[0][2] + foot[0][3] - tray[0][2] - tray[0][3])[side] / 2
            out = np.zeros(3)
            out[side] = -np.sign(reach)
            wall = min(foot[0][2][side], tray[0][2][side]) if out[side] > 0 else max(foot[0][3][side], tray[0][3][side])
            at = middle.copy()
            at[side] = wall
            hangs = foot[0][3][2] > tray[0][3][2] + .05
            at[2] = tray[0][2][2] if hangs else tray[0][3][2]
            deep = tray[0][3][side] - wall if out[side] > 0 else wall - tray[0][2][side]
            found.append(dict(at=at, out=out, long=(tray[0][3] - tray[0][2]).max(), deep=deep, hangs=hangs))
            for mesh, faces in [(lamp, piece), *((f[0], f[1]) for f in (tray[0], foot[0]))]:
                gone.setdefault(mesh['node'], []).append(faces)
    return found, {node: np.concatenate(faces) for node, faces in gone.items()}


def without(mesh, gone):
    """The mesh without the faces that new furniture replaces."""
    faces = gone.get(mesh['node'])
    if faces is None:
        return mesh
    names = {tuple(sorted(face)) for face in faces.tolist()}
    left = np.array([face for face in mesh['faces'].tolist() if tuple(sorted(face)) not in names], 'i8').reshape(-1, 3)
    # Points without a face have no direction, and the game refuses them.
    used, local = np.unique(left, return_inverse=True)
    return mesh | {key: mesh[key][used] for key in ('points', 'uv', 'uv2')} | dict(faces=local.reshape(-1, 3))


def pane(seed, points, uv, faces, skin):
    """A window of ribbed glass behind louvres, in a steel frame."""
    start, along, up, out, low, high = fittings.frame_of(points, uv, faces)
    x = unit(along)
    y = unit(up - x * (up @ x))
    square = np.cross(x, y)
    turn = np.stack([x, y, square if square @ out > 0 else -square], 1)
    middle = start + along * (low[0] + high[0]) / 2 + up * (low[1] + high[1]) / 2
    wide, tall = (high - low) * (np.linalg.norm(along), np.linalg.norm(up)) / 2
    kit = Kit(seed)
    sheet = np.array([[(-wide, -tall, .004), (wide, -tall, .004)], [(-wide, tall, .004), (wide, tall, .004)]])
    kit.grid(skin, sheet, np.tile([0., 0, 1], (2, 2, 1)), np.array([[(0, 0), (1, 0)], [(0, 1), (1, 1)]]))
    rim = min(.05, wide * .18, tall * .18)
    for side in (-1, 1):
        kit.block(FRAME, (-wide, side * tall, 0), (wide, side * (tall - rim), .045), .006)
        kit.block(FRAME, (side * wide, -tall + rim, 0), (side * (wide - rim), tall - rim, .045), .006)
    for at in np.linspace(-1, 1, max(int(round(2 * wide / 1.1)), 1) + 1)[1:-1] * wide:
        kit.block(FRAME, (at - rim * .4, -tall + rim, 0), (at + rim * .4, tall - rim, .040), .005)
    count = max(int(round(2 * tall / .19)), 2)
    for level in (np.arange(1, count) / count * 2 - 1) * (tall - rim):
        kit.block(STEEL, (-wide + rim, level - .008, .008), (wide - rim, level + .008, .032), .003)
    return fittings.moved(kit, turn, middle)


def windows(path, place):
    """Every flat part of the machinery texture. Its upper half shows windows
    and its lower half shows pipes."""
    for mesh in loaded(path, place, (WINDOW,)):
        if mesh['node'].startswith('clamp'):
            continue
        for faces in flats(mesh):
            _, along, up, out, low, high = fittings.frame_of(mesh['points'], mesh['uv'], faces)
            corner = mesh['points'][faces]
            area = np.linalg.norm(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]), axis=1).sum() / 2
            sides = (high - low) * (np.linalg.norm(along), np.linalg.norm(up))
            whole = area > .9 * sides[0] * sides[1] and sides.min() > .12 and abs(unit(along) @ unit(up)) < .05
            glass = (low[1] + high[1]) / 2 % 1 > .5
            yield mesh, faces, ('sky' if out[2] < -.7 else 'window') if glass else 'pipes', whole


def skylight(corner):
    """A large flat skylight as four-cornered parts: glass along its middle
    and pipes on both sides. The original paints them on one sheet."""
    low, high = box(corner.reshape(-1, 3))
    size = high - low
    long = int(size[1] > size[0])
    wide = 1 - long
    parts = []
    for a, b, kind in ((0, .22, 'pipes'), (.22, .78, 'sky'), (.78, 1, 'pipes')):
        points = np.tile(low, (4, 1))
        points[[1, 2], long] = high[long]
        points[:2, wide], points[2:, wide] = low[wide] + a * size[wide], low[wide] + b * size[wide]
        faces = np.array([(0, 1, 2), (0, 2, 3)])
        if np.cross(points[1] - points[0], points[2] - points[0])[2] > 0:
            faces = faces[:, ::-1]
        parts.append((points, np.array([(0., 0), (1, 0), (1, 1), (0, 1)]), faces, kind))
    return parts


def gone(room, path):
    """The original meshes that `furnish` replaces completely."""
    names = {mesh['node'] for mesh in meshwork.read(path, (WINDOW,)) if not mesh['node'].startswith('clamp')}
    names |= {mesh['node'] for mesh in meshwork.read(path, (LAMP,))}
    names |= {mesh['node'] for mesh in meshwork.read(path, (BED,))}
    return names | {mesh['node'] for mesh in meshwork.read(path, ('lda_trim03', 'lda_unwal07')) if mesh['node'] in (SEATS, *CEILINGS)}


def daylight(room, path, place):
    """Sheets of light under the skylights, for the light bake only."""
    parts = []
    glass = [mesh['points'][faces] for mesh, faces, kind, _ in windows(path, place) if kind == 'sky']
    glass += [mesh['points'][mesh['faces']] for mesh in loaded(path, place, ('lda_unwal07',)) if mesh['node'] in CEILINGS]
    glow = 1.35 * DAY
    if room in BEDROOMS:
        low, high = box(np.concatenate([mesh['points'] for mesh in loaded(path, place, ('lda_unwal07',)) if mesh['node'].startswith('skylight')]))
        (a, b), (c, d), z = (low[0] + 1.4, high[0] - 1.4), (low[1] + .3, high[1] - .3), low[2] - .03
        glass, glow = [np.array([[(a, c, z), (b, d, z), (b, c, z)], [(a, c, z), (a, d, z), (b, d, z)]])], 3.2 * WARM
    for corner in glass:
        corner = corner.reshape(-1, 3) - (0, 0, .03)
        parts.append(dict(points=corner, normals=np.tile([0., 0, -1], (len(corner), 1)), uv2=np.zeros((len(corner), 2)), lightmap=None,
                          cover=1, lamp=False, faces=np.arange(len(corner)).reshape(-1, 3), albedo=np.zeros(3), glow=glow))
    return parts


def shell(room, path, place, seen=False):
    """Dark sheets around a room. The original has such a box around most
    rooms, but it does not show it, so the sky shines through thin gaps. The
    bedrooms get one with a hole for their skylight."""
    if room not in BEDROOMS:
        meshes = [mesh for mesh in loaded(path, place, (None,)) if mesh['node']]
        corner = np.concatenate([mesh['points'][mesh['faces']] for mesh in meshes]).reshape(-1, 3)
    else:
        solid = loaded(path, place, tuple(dantooine_walls.PARTS))
        low, high = box(np.concatenate([mesh['points'] for mesh in solid]))
        low, high = low - .06, high + (.06, .06, .02)
        a, b = box(np.concatenate([mesh['points'] for mesh in solid if mesh['node'].startswith('skylight')]))
        sheets = [((low[0], low[1], z), (high[0], high[1], z)) for z in (low[2],)]
        # The door is at the low x. It is closed in the bake.
        sheets += [((x, low[1], low[2]), (x, high[1], high[2])) for x in ((high[0],) if seen else (low[0], high[0]))]
        sheets += [((low[0], y, low[2]), (high[0], y, high[2])) for y in (low[1], high[1])]
        top = high[2]
        sheets += [((low[0], low[1], top), (a[0], high[1], top)), ((b[0], low[1], top), (high[0], high[1], top)),
                   ((a[0], low[1], top), (b[0], a[1], top)), ((a[0], b[1], top), (b[0], high[1], top))]
        corner = []
        for p, q in np.array(sheets):
            thin = np.argmin(q - p)
            j, k = [axis for axis in range(3) if axis != thin]
            r, s = p.copy(), p.copy()
            r[j], s[k] = q[j], q[k]
            corner += [p, r, q, p, q, s]
        corner = np.array(corner)
    return dict(points=corner, normals=np.tile([0., 0, 1], (len(corner), 1)), uv2=np.zeros((len(corner), 2)), lightmap=None, cover=1,
                lamp=False, faces=np.arange(len(corner)).reshape(-1, 3), albedo=np.full(3, .1))


def bed(low, high):
    """A bed that hangs from the wall at its head, which is at the high x."""
    kit = Kit(77)
    (x0, y0, z0), (x1, y1, z1) = low, high
    middle, half = (y0 + y1) / 2, (y1 - y0) / 2
    kit.block(halls.RIM, (x0 + .03, y0 + .03, z0 - .02), (x1, y1 - .03, z0 + .045), .012)
    kit.block(SHEET, (x0 + .02, y0 + .02, z0 + .045), (x1 - .02, y1 - .02, z1 - .05), .045)

    def cloth(skin, a, b, top, drop, fold):
        """A sheet from a to b along the bed that hangs over both sides."""
        x = np.linspace(a, b, max(int((b - a) / .025), 8))
        s = np.linspace(-1, 1, 81)
        reach = half + drop
        over = np.clip(np.abs(s) * reach - (half - .035), 0, None)
        turn = np.clip(over / .055, 0, 1) * np.pi / 2
        y = np.sign(s) * (np.minimum(np.abs(s) * reach, half - .035) + .035 * np.sin(turn) + .004)
        z = top - .035 * (1 - np.cos(turn)) - np.clip(over - .055, 0, None)
        u, v = np.meshgrid(x, s * reach, indexing='ij')
        wave = np.sin(9 * u + 5 * v + 1.3 * np.sin(4 * v)) + .7 * np.sin(17 * u - 11 * v + 2 * np.sin(3 * u)) + .4 * np.sin(31 * v + 6 * u)
        lift = fold * (wave + 1.2)
        out = np.stack([np.zeros(81), np.sign(s) * np.sin(turn), np.cos(turn)], 1)
        grid = np.stack([u, np.broadcast_to(y + middle, u.shape), np.broadcast_to(z, u.shape)], -1) + out[None] * lift[..., None]
        normals = unit(np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1)))
        kit.grid(skin, grid, normals * np.sign((normals * out[None]).sum(-1).mean()), np.stack([u, v], -1))
    cloth(BLANKET, x0 - .005, x1 - .78, z1 - .035, z1 - z0 - .10, .0045)
    cloth(SHEET, x1 - .86, x1 - .64, z1 - .022, z1 - z0 - .13, .0030)
    # The blanket's end at the foot of the bed.
    y, z = np.linspace(y0 + .01, y1 - .01, 41), np.linspace(z1 - .035, z0 + .05, 9)
    end = np.stack(np.broadcast_arrays(x0 - .008 - .006 * np.sin(y * 23)[:, None] * np.linspace(0, 1, 9), y[:, None], z[None]), -1)
    kit.grid(BLANKET, end, kit.facing(end, (-1, 0, 0)), end[..., 1:])
    # The pillow is full in the middle and flat at its corners.
    a, b = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(-1, 1, 57), indexing='ij')
    full = (np.clip(1 - np.abs(a) ** 3.2, 0, 1) * np.clip(1 - np.abs(b) ** 4, 0, 1)) ** .45
    crease = .006 * np.sin(14 * b + 5 * a) * (1 - full) + .004 * np.sin(9 * a - 7 * b)
    pinch = 1 - .05 * (a * b) ** 2
    for side, tall in ((1, .105), (-1, .02)):
        grid = np.stack([x1 - .33 + .26 * a * pinch, middle + (half - .13) * b * pinch, z1 - .015 + side * tall * full + crease * full], -1)
        kit.grid(SHEET, grid, kit.facing(grid, (0, 0, side)), np.stack([grid[..., 0], grid[..., 1]], -1))
    return kit


def furnish(room, path, place):
    """The new parts of one room, and the cuts for the original's."""
    solid = [mesh for mesh in loaded(path, place, tuple(dantooine_walls.PARTS)) if mesh['lightmap']]
    surfaces, replaced = [], gone(room, path)

    def add(kit, sources=solid):
        for surface in kit.surfaces(GLOW):
            surface = surface | {key: np.asarray(surface[key]) for key in ('positions', 'normals', 'uv', 'indices')}
            surfaces.extend([surface] if 'glow' in surface else halls.relight(surface, sources))
    trays, _ = shelves(path, place)
    for number, tray in enumerate(trays):
        kit = halls.shelf(900 + number, tray['long'], tray['deep'])
        if tray['hangs']:
            fittings.moved(kit, np.diag([1., -1, -1]), (0, 0, 0))
        near = [mesh for mesh in solid if mesh['texture'] in ('lda_wall02', 'lda_trim01', 'lda_unwal07')] or solid
        add(halls.shifted(kit, tray['out'], tray['at']), near)
    dark = []
    count = dict(sky=0, window=0, pipes=0, kept=0)
    for number, (mesh, faces, kind, whole) in enumerate(windows(path, place)):
        sources = [mesh] if mesh['lightmap'] else solid
        size = np.ptp(mesh['points'][faces].reshape(-1, 3), 0)
        if kind == 'sky' and size[2] < .1 and size[:2].min() > 1.5:
            for points, uv, part, name in skylight(mesh['points'][faces]):
                add(fittings.pipes(1000 + number, points, uv, part, 10) if name == 'pipes' else pane(1000 + number, points, uv, part, GLASS), sources)
            count[kind] += 1
        elif whole:
            add(fittings.pipes(1000 + number, mesh['points'], mesh['uv'], faces, 10) if kind == 'pipes' else
                pane(1000 + number, mesh['points'], mesh['uv'], faces, GLASS if kind == 'sky' else HAZE), sources)
            count[kind] += 1
        else:
            corner = mesh['points'][faces]
            normal = np.repeat(unit(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])), 3, 0)
            surfaces.extend(halls.relight(dict(texture=WINDOW, positions=corner.reshape(-1, 3), normals=normal, uv=mesh['uv'][faces].reshape(-1, 2),
                                               indices=np.arange(faces.size)), sources))
            count['kept'] += 1
        # Nothing may show between the pipes or behind the glass.
        corner = mesh['points'][faces]
        back = np.repeat(unit(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])), 3, 0)
        dark.append((corner.reshape(-1, 3) - back * .015, back))
    sheets = shell(room, path, place, True)
    corner = sheets['points'][sheets['faces']]
    normal = np.repeat(unit(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])), 3, 0)
    dark += [(corner.reshape(-1, 3), normal), (corner[:, ::-1].reshape(-1, 3), -normal)]
    points, normals = (np.concatenate(x) for x in zip(*dark))
    surfaces.extend(halls.relight(dict(texture=BLACK, positions=points, normals=normals, uv=points[:, :2], indices=np.arange(len(points))), solid))
    for mesh in loaded(path, place, ('lda_unwal07',)):
        if mesh['node'] in CEILINGS:
            corner = mesh['points'][mesh['faces']].reshape(-1, 3)
            surfaces.append(dict(texture=GLASS, glow=GLOW[GLASS], positions=corner, normals=np.tile([0., 0, -1], (len(corner), 1)),
                                 uv=corner[:, :2] / 1.5, indices=np.arange(len(corner))))
    for mesh in loaded(path, place, (BED,)):
        # The light of the flat parts. The original's folds have hard edges.
        corner = mesh['points'][mesh['faces']]
        level = np.abs(unit(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]) + 1e-9)[:, 2])
        add(bed(*box(mesh['points'])), [mesh | dict(faces=mesh['faces'][(level > .95) | (level < .3)])])
    on_shelf = [tray['at'] for tray in trays]
    lamps = 0
    for mesh in loaded(path, place, (LAMP,)):
        if room == 'm13aa_02g' and mesh['node'] == 'chair04':
            continue
        for faces in flats(mesh):
            spot = mesh['points'][faces].mean((0, 1))
            if on_shelf and np.linalg.norm(np.array(on_shelf) - spot, axis=1).min() < .4:
                continue
            add(fittings.lamp(1200 + lamps, mesh['points'], mesh['uv'], faces))
            lamps += 1
    chairs = [mesh for mesh in loaded(path, place, ('lda_trim03',)) if mesh['node'] == SEATS]
    for mesh in chairs:
        for kit, sources in halls.seats(mesh):
            add(kit, sources)
    print(room, len(trays), 'trays', lamps, 'lamps', count, len(chairs), 'groups of seats', flush=True)
    for surface in surfaces:
        surface['positions'] = surface['positions'] - place
    facts = json.loads(path.with_suffix('.json').read_text())['meshes']
    return fittings.merged(surfaces), {mesh['node']: mesh['tris'] for mesh in facts if mesh['node'] in replaced}
