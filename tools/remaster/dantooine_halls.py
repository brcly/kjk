"""The furniture of the Council chamber and the training room on Dantooine.

`dantooine_enclave.py --halls` builds the two rooms and calls `furnish`. The
seats, benches, shelves and mats keep the original's size and place. Every new
part takes its light from the original part that it replaces.
"""
import numpy as np

import dantooine_fittings as fittings
import dantooine_walls
import meshwork
from hardware import Kit, smooth_curve, unit

COUNCIL, TRAINING = 'm13aa_04a', 'm13aa_03a'
HALLS = (COUNCIL, TRAINING)
# The original's shade is this much brighter than daylight alone would make it.
LIFT = {COUNCIL: 4., TRAINING: 9.}
# The original meshes that `furnish` replaces.
SEATS, STRIPS, PILLARS = 'chair08', 'object52', 'object602'
BENCHES = ('box01', 'object19', 'object18')
SHELVES, TRAYS, MATS = 'object632', 'object633', 'object17'
NODES = {COUNCIL: (SEATS, STRIPS, PILLARS), TRAINING: (*BENCHES, SHELVES, TRAYS, MATS)}
# The Council chamber's outer walls and ceiling are flat panels that meet at
# their edges. Rounding them would open gaps to the sky.
PANELS = ('mesh07', 'mesh21', 'mesh14', 'mesh22', 'plane01', 'object37', 'object49', 'object13', 'object14', 'object5016', 'object5017', 'object5018')
# The funnel under the skylight, and the plain round floor below it.
FUNNEL, DISC = 'object42', 'object46'
# These show no joints: the round floor and the sills behind the seats.
SMOOTH = (DISC, 'mesh14', 'mesh22')
SEAT, RIM, FRAME, RIB, MAT = 'dr_seat', 'dr_seatrim', 'dr_frame', 'dr_rib', 'dr_mat'
CAST, SHAFT = 'dr_shutter', 'dr_shaft'
STEEL, DARK, BLACK = fittings.STEEL, fittings.DARK, fittings.BLACK
# The middle line of a seat, from the back of its foot to its crown: the
# distance behind its centre, the height, and half the width.
SHELL = np.array([(.300, .016, .195), (.10, .022, .262), (-.17, .022, .280), (-.245, .050, .280), (-.262, .120, .278),
                  (-.262, .280, .270), (-.243, .365, .262), (-.17, .398, .258), (.02, .392, .258), (.17, .400, .256),
                  (.243, .440, .250), (.268, .560, .243), (.285, .840, .226), (.312, 1.03, .152), (.334, 1.172, .092)])


def seat(seed, tall):
    """One seat, looking towards -x, with the light on its back."""
    kit = Kit(seed)
    shell = SHELL * (1, tall / 1.18, 1)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(shell[:, :2], axis=0), axis=1))])
    line = smooth_curve(far, shell, np.linspace(0, far[-1], 72))
    along = unit(np.gradient(line[:, :2], axis=0))
    # The side that a person sits on.
    up = np.stack([-along[:, 1], np.zeros(len(line)), along[:, 0]], 1)
    up = up if up[line[:, 1].argmax()][0] < 0 else -up
    middle = np.stack([line[:, 0], np.zeros(len(line)), line[:, 1]], 1)
    # Across the shell: a raised rim, a shallow hollow and a thin crease.
    across = np.array([-1, -.985, -.94, -.88, -.84, -.5, -.03, 0, .03, .5, .84, .88, .94, .985, 1])
    front = np.array([.008, .020, .026, .020, .002, -.004, -.006, -.010, -.006, -.004, .002, .020, .026, .020, .008])
    ring = np.concatenate([np.stack([across, front], 1), [(.985, -.012), (.93, -.018), (0, -.020), (-.93, -.018), (-.985, -.012), (-1, .006)]])
    grid = middle[:, None] + up[:, None] * ring[None, :, 1:] + np.array([0, 1., 0]) * (line[:, 2:] * ring[:, 0])[..., None]
    normals = np.cross(np.gradient(grid, axis=0), np.roll(grid, -1, 1) - np.roll(grid, 1, 1))
    normals = unit(normals)
    if (normals[:, 7] * up).sum() < 0:
        normals = -normals
    uv = np.stack(np.broadcast_arrays(ring[:, 0] * .27, np.linspace(0, far[-1], len(line))[:, None]), -1)
    uv = uv + kit.rng.uniform(0, 1, 2)
    # The rim is brighter metal than the shell between it.
    for skin, low, high in ((RIM, 0, 5), (SEAT, 4, 11), (RIM, 10, 16), (SEAT, 15, 20), (RIM, 19, 21)):
        kit.grid(skin, grid[:, low:high], normals[:, low:high], uv[:, low:high])
    kit.grid(RIM, grid[:, [20, 0]], normals[:, [20, 0]], uv[:, [20, 0]])
    for end, way in ((0, -1), (-1, 1)):
        out = np.array([along[end][0], 0, along[end][1]]) * way
        kit.add(RIM, np.concatenate([grid[end], middle[end][None]]), np.tile(out, (len(ring) + 1, 1)),
                [(i, (i + 1) % len(ring), len(ring)) for i in range(len(ring))])
    # The light runs up the back between two steel rails.
    rows = np.flatnonzero((line[:, 1] > .43) & (line[:, 1] < 1.15) & (line[:, 0] > .2))
    for low, high, deep, skin in ((-.044, -.030, .012, STEEL), (.030, .044, .012, STEEL), (-.030, .030, .006, fittings.TUBE)):
        a, b = middle[rows] - up[rows] * .018, middle[rows] - up[rows] * (.020 + deep)
        side = np.array([0, 1., 0])
        strip = np.stack([a + side * low, b + side * low, b + side * high, a + side * high], 1)
        for i in range(3):
            face = strip[:, i:i + 2]
            out = -side if i == 0 else side if i == 2 else -up[rows][:, None]
            # The lamp's picture is brightest a quarter of the way around the tube.
            light = np.stack(np.broadcast_arrays(np.linspace(.2, .8, len(rows))[:, None], np.array([.14, .36])), -1) if i == 1 and skin == fittings.TUBE else None
            kit.grid(skin, face, np.broadcast_to(out, face.shape), light)
    for end in (rows[0], rows[-1]):
        kit.block(STEEL, middle[end] - up[end] * .026 - (.012, .044, .010), middle[end] - up[end] * .026 + (.012, .044, .010), .004)
    return kit


def bench(seed, long, wide, tall):
    """A low stone bench along x, on two hollow feet with steel edges."""
    kit = Kit(seed)
    x, y = long / 2, wide / 2
    foot, slab = .235, tall - .125
    kit.block(RIB, (-x + .03, -y + .075, slab), (x - .03, y - .075, tall), .022)
    for side in (-1, 1):
        # Sloping shoulders between the top and the steel edge.
        lean = [(side * (y - .078), tall - .012), (side * (y - .012), slab + .030), (side * (y - .012), slab), (side * (y - .078), slab)]
        ends = np.array([[(s * (x - .03), a, z) for a, z in lean] for s in (-1, 1)])
        out = unit(np.array([0, side * .7, .7]))
        kit.grid(RIB, ends[:, :2], np.broadcast_to(out, (2, 2, 3)))
        kit.block(RIM, (-x + .005, side * (y - .040), slab - .045), (x - .005, side * y, slab + .028), .012)
        for end in (-1, 1):
            kit.block(RIM, (end * (x - .045), side * (y - .045), 0), (end * (x - .002), side * y, slab - .045), .008)
            kit.block(RIM, (end * (x - foot), side * (y - .040), 0), (end * (x - foot + .040), side * y, slab - .045), .008)
            kit.block(RIB, (end * (x - foot + .040), side * (y - .070), .0), (end * (x - .045), side * (y - .010), slab - .040), .006)
    for end in (-1, 1):
        kit.block(BLACK, (end * (x - foot + .010), -y + .070, .01), (end * (x - .110), y - .070, slab), .004)
        for share in (-.62, -.22, .22, .62):
            kit.block(RIM, (end * (x - .110), share * y - .014, .012), (end * (x - .012), share * y + .014, slab), .006)
        for level, radius in ((.060, .016), (.120, .022), (.185, .014)):
            kit.pipe(STEEL, [(end * (x - .080), -y + .072, level), (end * (x - .080), y - .072, level)], radius, 10)
        kit.block(RIB, (end * (x - .03), -y + .075, slab), (end * (x - .008), y - .075, tall - .030), .010)
    return kit


def shelf(seed, long, deep=.195):
    """A lit tray on a tapered bracket. The wall is at x = 0, the tray's
    middle at y = 0 and its top at z = 0."""
    kit = Kit(seed)
    y = long / 2
    kit.block(FRAME, (0, -y, -.030), (deep, y, -.012), .005)
    for low, high in (((0, -y, -.030), (.020, y, .012)), ((deep - .020, -y, -.030), (deep, y, .012)),
                      ((.020, -y, -.030), (deep - .020, -y + .020, .012)), ((.020, y - .020, -.030), (deep - .020, y, .012))):
        kit.block(FRAME, low, high, .005)
    for x in (deep * .34, deep * .66):
        kit.pipe(fittings.TUBE, [(x, -y + .035, .0), (x, y - .035, .0)], .018, 14)
        for end in (-1, 1):
            kit.turned(STEEL, [(0, .021), (.024, .021), (.027, .017)], (x, end * (y - .021), 0), (0, -end, 0), 14)
    kit.block(BLACK, (.020, -y + .020, -.014), (deep - .020, y - .020, -.010), .001)
    # The bracket narrows towards its foot.
    top, foot = [(.0, -.21), (.15, -.21), (.15, .21), (.0, .21)], [(.0, -.14), (.055, -.14), (.055, .14), (.0, .14)]
    rings = np.array([[(*p, z) for p in ring] for ring, z in ((top, -.030), (top, -.075), (foot, -.50))])
    rows = np.concatenate([rings[:1], rings[1] + (rings[2] - rings[1]) * np.linspace(0, 1, 9)[:, None, None]])
    for i in range(3):
        a, b = rows[:, i], rows[:, i + 1]
        face = a[:, None] + (b - a)[:, None] * np.linspace(0, 1, 7)[None, :, None]
        kit.grid(FRAME, face, kit.facing(face, [(0, -1, 0), (1, 0, -.2), (0, 1, 0)][i]))
    kit.add(FRAME, rings[-1], np.tile([0., 0, -1], (4, 1)), [(0, 1, 2), (0, 2, 3)])
    for side in (-1, 1):
        kit.bolts(STEEL, [(.10, side * .10, -.17), (.075, side * .085, -.36)], (1, 0, -.2), .010)
    return kit


def mats(meshes):
    """The four panels of the training mat, as padded cloth with piping."""
    kit = Kit(41)
    for mesh in meshes:
        for piece in fittings.pieces(mesh):
            low, high = mesh['points'][piece].min((0, 1)), mesh['points'][piece].max((0, 1))
            n = 41
            s = np.linspace(-1, 1, n)
            s = np.sign(s) * (1 - (1 - np.abs(s)) ** 1.8)
            edge = np.minimum(1 - np.abs(s)[:, None], 1 - np.abs(s)[None]) * (high - low)[0] / 2
            # It swells to just under the frame, and the seam dips.
            z = low[2] - .030 + .050 * np.sqrt(np.clip(edge / .055, 0, 1)) - .010 * np.exp(-((edge - .13) / .012) ** 2)
            x = (low[0] + high[0]) / 2 + s * (high[0] - low[0]) / 2
            y = (low[1] + high[1]) / 2 + s * (high[1] - low[1]) / 2
            grid = np.stack([*np.meshgrid(x, y, indexing='ij'), z], -1)
            kit.grid(MAT, grid, kit.facing(grid, (0, 0, 1)), grid[..., :2] / 1.6)
    return kit


def seats(mesh):
    """A new seat for each of the original's, and where its light comes from."""
    for number, points in enumerate(clusters(mesh, .33)):
        z = points[:, 2] - points[:, 2].min()
        # The back leans away from the middle of the foot.
        back, foot = (np.unique(points[band].round(3), axis=0)[:, :2].mean(0) for band in (z > .8, z < .1))
        way = unit(back - foot)
        # The shell's front edge is .285 before its centre.
        reach = points[:, :2] @ way
        side = np.array([-way[1], way[0]])
        over = points[:, :2] @ side
        centre = way * (reach.min() + .285) + side * (over.min() + over.max()) / 2
        near = np.linalg.norm(mesh['points'][mesh['faces']].mean(1)[:, :2] - centre, axis=1) < .6
        yield (shifted(seat(500 + number, z.max()), way, (*centre, points[:, 2].min())), [mesh | dict(faces=mesh['faces'][near])])


def shifted(kit, forward, place):
    """The kit with its x axis along `forward`, at `place`."""
    x = unit(np.array([forward[0], forward[1], 0.]))
    return fittings.moved(kit, np.stack([x, np.cross([0, 0, 1], x), [0, 0, 1]], 1), place)


def relight(surface, sources):
    """Give each face the light of the nearest original triangle that faces
    the same way. Gives one surface for each light texture."""
    corner = np.concatenate([mesh['points'][mesh['faces']] for mesh in sources])
    marks = np.concatenate([mesh['uv2'][mesh['faces']] for mesh in sources])
    names = np.concatenate([[mesh['lightmap']] * len(mesh['faces']) for mesh in sources])
    a, u, v = corner[:, 0], corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]
    flat = np.cross(u, v)
    solid = np.linalg.norm(flat, axis=1) > 1e-7
    a, u, v, flat, marks, names, corner = (x[solid] for x in (a, u, v, unit(flat), marks, names, corner))
    uu, uv, vv = (u * u).sum(1), (u * v).sum(1), (v * v).sum(1)

    def shares(points, pick):
        """How much each corner of a triangle counts at the nearest place."""
        gap = points - a[pick]
        du, dv = (gap * u[pick]).sum(-1), (gap * v[pick]).sum(-1)
        size = (uu * vv - uv * uv)[pick]
        s, t = (vv[pick] * du - uv[pick] * dv) / size, (uu[pick] * dv - uv[pick] * du) / size
        share = np.clip(np.stack([1 - s - t, s, t], -1), 0, None)
        return share / share.sum(-1, keepdims=True)
    faces = surface['indices'].reshape(-1, 3)
    middle, way = surface['positions'][faces].mean(1), unit(surface['normals'][faces].sum(1))
    # The two halves of a square share their longest edge. They must take
    # their light from the same place, or the border between two places is jagged.
    ends = np.stack([surface['positions'][faces], np.roll(surface['positions'][faces], -1, 1)], 2).round(4)
    longest = np.linalg.norm(ends[:, :, 0] - ends[:, :, 1], axis=2).argmax(1)
    edge = ends[np.arange(len(faces)), longest].sum(1).round(3)
    pair = np.unique(edge, axis=0, return_inverse=True)[1].ravel()
    count = np.bincount(pair)[:, None]
    middle, way = (np.stack([np.bincount(pair, x[:, k]) for k in range(3)], 1)[pair] / count[pair] for x in (middle, way))
    way = unit(way)
    best = np.empty(len(faces), int)
    for i in range(0, len(faces), 256):
        some = slice(i, i + 256)
        share = shares(middle[some, None], np.arange(len(a))[None])
        gap = np.linalg.norm((share[..., None] * corner[None]).sum(2) - middle[some, None], axis=-1)
        best[some] = (gap + .3 * (1 - way[some] @ flat.T)).argmin(1)
    # Each face keeps its own corners, because its neighbour may take its
    # light from another place in the texture.
    share = shares(surface['positions'][faces], np.repeat(best[:, None], 3, 1))
    rows = np.concatenate([surface[key][faces] for key in ('positions', 'normals', 'uv')] + [(share[..., None] * marks[best][:, None]).sum(2)], -1)
    out = []
    for name in np.unique(names[best]):
        mine = rows[names[best] == name].reshape(-1, 10)
        _, first, index = np.unique(mine.round(5), axis=0, return_index=True, return_inverse=True)
        mine = mine[first]
        out.append({key: surface[key] for key in surface if key not in ('positions', 'normals', 'uv', 'indices')}
                   | dict(positions=mine[:, :3], normals=mine[:, 3:6], uv=mine[:, 6:8], uv2=mine[:, 8:], lightmap=str(name), indices=index.reshape(-1)))
    return out


def clusters(mesh, gap):
    """The centres and sizes of a mesh's separate objects."""
    points = mesh['points'][np.unique(mesh['faces'])]
    group = np.arange(len(points))
    pairs = np.argwhere(np.linalg.norm(points[:, None, :2].astype('f4') - points[None, :, :2].astype('f4'), axis=2) < gap)
    while True:
        least = group.copy()
        np.minimum.at(least, pairs[:, 0], group[pairs[:, 1]])
        np.minimum.at(least, pairs[:, 1], group[pairs[:, 0]])
        if (least == group).all():
            break
        group = least
    return [points[group == g] for g in np.unique(group)]


def daylight(room):
    """Soft lights under a room's skylight, for the light bake only. The
    original lights these rooms far more than the sky above them could."""
    turn = np.linspace(0, 2 * np.pi, 33)
    ring = lambda radius, z: np.stack([101 + radius * np.cos(turn), 36.4 + radius * np.sin(turn), np.full(33, z)], 1)
    flat = lambda x0, y0, x1, y1, z: np.array([[(x0, y0, z), (x1, y0, z)], [(x0, y1, z), (x1, y1, z)]])
    warm = np.array([1, .92, .78])
    if room == COUNCIL:
        # A dark tube gathers the light into a pool on the floor.
        lights = [(np.stack([ring(.01, 8.6), ring(2.6, 8.6)]), 9 * warm), (np.stack([ring(2.7, 8.6), ring(2.7, 6.3)]), 0 * warm),
                  (np.stack([ring(2.9, 8.3), ring(4.4, 8.3)]), .9 * warm)]
    else:
        lights = [(flat(60.5, 44.7, 76.6, 48, 7.26), .85 * warm)]
        # These reach the red walls and the floor along them.
        lights += [(flat(57.5, y, 79.5, y + .6, 7.45), 1.5 * warm) for y in (42.9, 49.2)]
    parts = []
    for sheet, glow in lights:
        kit = Kit(1)
        kit.grid(BLACK, sheet, np.tile([0., 0, 1], (*sheet.shape[:2], 1)))
        points, normals, _, faces = kit.parts[BLACK][0]
        parts.append(dict(points=points, normals=normals, uv2=np.zeros((len(points), 2)), lightmap=None, cover=1, lamp=False,
                          faces=faces, albedo=np.zeros(3), glow=glow))
    return parts


def beam(place):
    """The shaft of daylight under the Council chamber's skylight: upright
    see-through sheets that share one axis, so that it is soft from any side.
    It fades out above the heads of the people on the floor. Someone inside it
    would look through every sheet at once and see only white."""
    sheets, low, high = 14, 6.5, 9.6
    kit = Kit(3)
    for angle in np.arange(sheets) * np.pi / sheets:
        way = np.array([np.cos(angle), np.sin(angle), 0])
        grid = np.array([[(101, 36.4, z) + way * side * wide for side in (-1, 1)] for z, wide in ((low, 3.1), (high, 2.7))])
        kit.grid(SHAFT, grid, np.tile([way[1], -way[0], 0], (2, 2, 1)), np.array([[(0, 0), (1, 0)], [(0, 1), (1, 1)]]))
    made = fittings.merged(kit.surfaces({SHAFT: (1., 1., 1.)}))[0]
    return made | dict(positions=np.asarray(made['positions']) - place)


def metres(room, node, made):
    """Texture places in metres for plain concrete. The original's are
    stretched on tall walls. The round funnel is measured around its axis."""
    faces = made['faces']
    corner, normal = made['points'][faces], made['normals'][faces]
    out = np.round(unit(normal.sum(1)), 1)
    along = np.cross([0, 0, 1.], out)
    level = np.linalg.norm(along, axis=1) < .35
    along[level] = [1., 0, 0]
    along = unit(along)
    up = np.where(level[:, None], [0, 1., 0], unit(np.cross(out, along) + 1e-9))
    uv = np.stack([(corner * along[:, None]).sum(2), (corner * up[:, None]).sum(2)], 2) / 3.4
    if room == COUNCIL and node == FUNNEL:
        away = corner[..., :2] - (101, 36.4)
        angle = np.arctan2(away[..., 1], away[..., 0])
        angle = angle[:, :1] + (angle - angle[:, :1] + np.pi) % (2 * np.pi) - np.pi
        uv = np.stack([angle / (2 * np.pi) * 12, np.hypot(np.linalg.norm(away, axis=2), corner[..., 2]) / 3.4], 2)
    index = faces.ravel()
    return dict(points=made['points'][index], normals=made['normals'][index], uv=uv.reshape(-1, 2), uv2=made['uv2'][index],
                faces=np.arange(len(index)).reshape(-1, 3))


def shell(room):
    """Dark sheets around a room, for the light bake only. The original's
    walls have gaps behind their boards and frames, and the sky must not
    shine in there. The doors count as closed. Skylights and alcoves stay open."""
    if room == COUNCIL:
        turn = np.linspace(0, 2 * np.pi, 49)
        ring = np.stack([np.cos(turn), np.sin(turn), np.zeros(49)], 1)
        sheets = [np.stack([ring * r + (101, 36.4, 15.) for r in (9.5, 15.2)])]
        boxes = [((80, 40, 17.4), (101.5, 58, 17.4)), ((80, 57, 9.6), (101.5, 57, 17.4)), ((80, 55.5, 4), (101.5, 55.5, 9.6)),
                 ((82.6, 30, 4), (82.6, 42.1, 17.4)), ((82.6, 36.4, 4), (85.1, 36.4, 17.4)), ((81.3, 40, 9.8), (81.3, 58, 17.4)), ((101.5, 51.5, 4), (101.5, 58, 17.4))]
    else:
        sheets = []
        boxes = [((55, 37.3, 4), (82, 37.3, 17.3)), ((55.2, 37, 4), (55.2, 56, 17.3)), ((55, 55.6, 9.6), (82, 55.6, 17.3)),
                 ((55, 55.5, 4), (82, 55.5, 9.6)), ((55, 37, 17.2), (82, 43.8, 17.2)),
                 ((55, 48.9, 17.2), (82, 56, 17.2)), ((55, 43.8, 17.2), (58.6, 48.9, 17.2)), ((78.5, 43.8, 17.2), (82, 48.9, 17.2)),
                 ((81.6, 37, 9.8), (81.6, 56, 17.3))]
    for low, high in np.array(boxes, 'f8'):
        thin = np.argmin(high - low)
        j, k = [axis for axis in range(3) if axis != thin]
        sheet = np.tile(low, (2, 2, 1))
        sheet[1, :, j], sheet[:, 1, k] = high[j], high[k]
        sheets.append(sheet)
    kit = Kit(1)
    for sheet in sheets:
        kit.grid(BLACK, sheet, np.tile([0., 0, 1], (*sheet.shape[:2], 1)))
    made = [(p, f) for p, _, _, f in kit.parts[BLACK]]
    starts = np.cumsum([0] + [len(p) for p, _ in made])
    points = np.concatenate([p for p, _ in made])
    return dict(points=points, normals=np.tile([0., 0, 1], (len(points), 1)), uv2=np.zeros((len(points), 2)), lightmap=None, cover=1,
                lamp=False, faces=np.concatenate([f + start for (_, f), start in zip(made, starts)]), albedo=np.full(3, .1))


def backing(room, path, relit, kept=lambda mesh: mesh):
    """The original's walls, 5 centimetres further out. They close the thin
    gaps that open at the joints when edges are rounded."""
    meshes = [kept(mesh) for mesh in meshwork.read(path, tuple(dantooine_walls.PARTS))
              if mesh['lightmap'] and mesh['node'] not in NODES.get(room, ())]
    meshes = [mesh for mesh in meshes if len(mesh['faces'])]
    starts = np.cumsum([0] + [len(mesh['points']) for mesh in meshes])
    points = np.concatenate([mesh['points'] for mesh in meshes])
    normals = meshwork.vertex_normals(points, np.concatenate([mesh['faces'] + start for mesh, start in zip(meshes, starts)]), meshwork.weld(points))
    return fittings.merged([dict(texture='dr_cast', lightmap=relit[mesh['lightmap']], positions=(points - normals * .05)[a:b], normals=normals[a:b],
                                 uv=mesh['uv'], uv2=mesh['uv2'], indices=mesh['faces'].ravel())
                            for mesh, a, b in zip(meshes, starts, starts[1:])])


def furnish(room, path, place):
    """The new furniture of one room, with the original's light names, and
    the cuts for the meshes that it replaces."""
    kinds = ('lda_trim03', 'lda_trim04', 'lda_lite01', 'lda_window01', 'lda_wall04')
    found = {}
    for mesh in meshwork.read(path, (*kinds, *dantooine_walls.PARTS)):
        mesh['points'] = mesh['points'] + place
        found.setdefault(mesh['node'], mesh)
    old = {node: found[node] for node in NODES[room]}
    surfaces = []

    def add(kit, sources):
        for surface in kit.surfaces(fittings.GLOW):
            surface = surface | {key: np.asarray(surface[key]) for key in ('positions', 'normals', 'uv', 'indices')}
            surfaces.extend([surface] if 'glow' in surface else relight(surface, sources))
    if room == COUNCIL:
        for kit, sources in seats(old[SEATS]):
            add(kit, sources)
        lit, middles = old[STRIPS], np.array([p[:, :2].mean(0) for p in clusters(old[SEATS], .33)])
        solid = [found[n] for n in found if n not in NODES[room] and found[n]['lightmap']]
        number = 0
        for piece in fittings.pieces(lit):
            spot = lit['points'][piece].mean((0, 1))
            if len(piece) == 4 and np.linalg.norm(middles - spot[:2], axis=1).min() < .6:
                continue
            # A curved strip is a chain of flat lamps.
            corner = lit['points'][piece]
            ways = unit(np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]))
            chain = (ways @ ways.T > .999).argmax(1)
            for flat in np.unique(chain):
                number += 1
                add(fittings.lamp(700 + number, lit['points'], lit['uv'], piece[chain == flat]), solid)
        for number, piece in enumerate(fittings.pieces(old[PILLARS])):
            build = fittings.lamp if old[PILLARS]['uv'][piece][..., 1].mean() > .5 else fittings.pipes
            add(build(800 + number, old[PILLARS]['points'], old[PILLARS]['uv'], piece), [old[PILLARS]])
    else:
        stone = old['box01']
        high = stone['points'][stone['faces']][..., 2].min(1) > stone['points'][:, 2].min() + .25
        tops = fittings.pieces(stone | dict(faces=stone['faces'][high]))
        print(room, len(tops), 'benches', flush=True)
        for number, piece in enumerate(tops):
            points = old['box01']['points'][piece].reshape(-1, 3)
            low, high = points.min(0), points.max(0)
            low[2] = old['box01']['points'][:, 2].min()
            size, middle = high - low, (low + high) / 2
            along = (1, 0) if size[0] > size[1] else (0, 1)
            add(shifted(bench(600 + number, max(size[:2]) + .05, min(size[:2]) + .05, size[2]), along, (*middle[:2], low[2])),
                [old[node] for node in BENCHES])
        for number, piece in enumerate(fittings.pieces(old[TRAYS])):
            points = old[TRAYS]['points'][piece].reshape(-1, 3)
            add(shifted(shelf(650 + number, np.ptp(points[:, 1]) + .10), (1, 0), (55.63, points[:, 1].mean(), points[:, 2].max())),
                [old[SHELVES]])
        add(mats([old[MATS]]), [old[MATS]])
    for surface in surfaces:
        surface['positions'] = surface['positions'] - place
    if room == COUNCIL:
        surfaces.append(beam(place))
    return fittings.merged(surfaces), {node: len(mesh['faces']) for node, mesh in old.items()}
