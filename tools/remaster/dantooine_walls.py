"""Give the Dantooine Enclave real depth.

Every wall, floor and tower starts as the original's own mesh. Round parts
gain more sides, hard edges are bevelled, and the joints, ribs, niches and
louvres that the original only painted become real shapes. The outline and
the collision stay the original's.
"""
import subprocess
import tempfile
from collections import namedtuple
from pathlib import Path

import numpy as np

Part = namedtuple('Part', 'skin bevel')
PARTS = {
    'lda_trim01': Part('dr_trim', .022), 'lda_wall01': Part('dr_terra', .025), 'lda_wall02': Part('dr_concrete', .03),
    'lda_unwal05': Part('dr_wing', .022), 'lza_wall04': Part('dr_panel', .015), 'lda_flr01': Part('dr_pave', 0),
    'lda_flr02': Part('dr_tile', 0), 'lda_grate01': Part('dr_slats', 0), 'lda_stone02': Part('dr_slab', .02),
    'lda_ivy01': Part('dr_ivy', 0),
    # The estates' own concrete.
    'lts_unwal07': Part('dr_house', .022), 'lts_unwal02': Part('dr_house', .022),
    # These are only inside the Enclave.
    'lda_flr11': Part('dr_pebbles', 0), 'lda_flr12': Part('dr_flags', 0), 'lda_unwal07': Part('dr_cast', .022),
    'lda_trim02': Part('dr_frieze', .012), 'lda_trim03': Part('dr_frame', .006), 'lda_trim04': Part('dr_rib', .010),
    'lda_wall03': Part('dr_board', 0), 'lda_wall04': Part('dr_beam', .012),
}
# Two textures that differ only in name.
SAME = {'lda_flr11': 'lda_flr01', 'lda_flr12': 'lda_flr02'}
# How deep the painted steps of the blue frames are, from the top of the
# picture to its foot. Heights count from the foot.
FRAME = ((0, 0), (.13, 0), (.14, -.008), (.152, 0), (.29, 0), (.30, .014), (.33, .014), (.342, 0), (.35, .010), (.36, 0),
         (.37, .010), (.38, 0), (.55, 0), (.56, .026), (.585, .026), (.596, 0), (.615, 0), (.622, .022), (.642, .022),
         (.652, 0), (.705, 0), (.715, -.010), (.725, 0), (.76, 0), (.767, .022), (.785, .022), (.793, 0), (.825, 0),
         (.833, .026), (.862, .026), (.872, 0), (.918, 0), (.925, .012), (.935, 0), (1, 0))
RIB = ((0, 0), (.215, 0), (.235, .020), (.70, .020), (.79, 0), (1, 0))
MOULDING = ((0, 0), (.015, 0), (.028, .012), (.045, .010), (.105, -.012), (.118, .010), (.133, .010), (.146, -.012),
            (.215, -.012), (.235, 0), (1, 0))
# The raised trapezoids of the frieze: their middles, half their width at the
# foot, how much their sides lean, and their lower and upper edges.
BLOCKS = dict(middles=(.14, .39, .635, .89), half=.100, lean=.0973, low=.285, high=.470, slope=.010)
# Texture tiles wider than this many metres get the towers' own concrete.
FAR = 9
# Louvres with a texture tile below this many metres line the eaves.
SMALL = 2
# The towers have flat sides that meet at blunt angles.
TOWERS = ('box04', 'box30', 'box31', 'box38')
# The doors stand close behind these two walls.
THIN = ('line05', 'line26')
# Rounding only joins faces that meet at less than this angle.
SOFT = np.cos(np.radians(27))


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-12)


def weld(points):
    """A number for each distinct place, to the millimetre."""
    _, name = np.unique(np.rint(points.reshape(-1, 3) * 1000).astype('i8'), axis=0, return_inverse=True)
    return name.reshape(points.shape[:-1])


def crosses(soup):
    return np.cross(soup[:, 1] - soup[:, 0], soup[:, 2] - soup[:, 0])


def corner_normals(soup, limit):
    """Each corner's average over the faces at that place that turn less than
    `limit`, weighted by area."""
    name, area = weld(soup).ravel(), crosses(soup)
    own = np.repeat(unit(area), 3, 0)
    weight = np.repeat(area, 3, 0)
    order = np.argsort(name, kind='stable')
    starts = np.flatnonzero(np.r_[True, np.diff(name[order]) > 0])
    out = np.zeros_like(own)
    for group in np.split(order, starts[1:]):
        near = own[group] @ own[group].T > limit
        out[group] = near @ weight[group]
    bad = np.linalg.norm(out, axis=1) < 1e-12
    out[bad] = own[bad]
    bad = np.linalg.norm(out, axis=1) < 1e-12
    out[bad] = [0, 0, 1]
    return unit(out).reshape(-1, 3, 3)


def rounded(soup, corners, owner, stiff):
    """Halve the edges of curved parts until neighbours turn by less than
    five degrees. Both sides of an edge move alike, so nothing opens. Faces
    in `stiff` stay flat."""
    normals = corner_normals(soup, SOFT)
    normals[stiff] = unit(crosses(soup))[stiff][:, None]
    for _ in range(4):
        name = weld(soup)
        ends = np.stack([name, np.roll(name, -1, 1)], -1)
        a, b = soup, np.roll(soup, -1, 1)
        na, nb = normals, np.roll(normals, -1, 1)
        bend = -(((b - a) * na).sum(-1, keepdims=True) * na + ((a - b) * nb).sum(-1, keepdims=True) * nb) / 8
        turn = np.degrees(np.arccos(np.clip((na * nb).sum(-1), -1, 1)))
        want = (turn > 5) & (np.linalg.norm(b - a, axis=-1) > .25)
        key = np.sort(ends, -1).reshape(-1, 2)
        _, edge = np.unique(key, axis=0, return_inverse=True)
        edge = edge.reshape(-1)
        cut = np.zeros(edge.max() + 1, bool)
        cut[edge[want.ravel()]] = True
        if not cut.any():
            break
        # The side that bends most decides, such as the wall under a flat cap.
        size = np.where(want.ravel(), np.linalg.norm(bend, axis=-1).ravel(), 0)
        order = np.argsort(size, kind='stable')
        best = np.zeros((len(cut), 3))
        best[edge[order]] = (bend.reshape(-1, 3) * want.reshape(-1, 1))[order]
        middle = (a + b) / 2 + best[edge].reshape(-1, 3, 3)
        fields = np.concatenate([soup, corners, normals], -1)
        halves = (fields + np.roll(fields, -1, 1)) / 2
        halves[..., :3] = middle
        halves[..., -3:] = unit(halves[..., -3:])
        split = cut[edge].reshape(-1, 3)
        made, owners = [fields[~split.any(1)]], [owner[~split.any(1)]]

        def keep(rows, *triangles):
            for triangle in triangles:
                made.append(np.stack(triangle, 1))
                owners.append(owner[rows])
        for count in (1, 2, 3):
            rows = np.flatnonzero(split.sum(1) == count)
            if not len(rows):
                continue
            tri, mid, on = fields[rows], halves[rows], split[rows]
            lead = np.argmax(on, 1) if count == 1 else np.argmax(~on, 1)
            turned = ((lead[:, None] + np.arange(3)) % 3)[..., None]
            tri, mid = np.take_along_axis(tri, turned, 1), np.take_along_axis(mid, turned, 1)
            (p, q, r), (m0, m1, m2) = tri.swapaxes(0, 1), mid.swapaxes(0, 1)
            if count == 3:
                keep(rows, (p, m0, m2), (m0, q, m1), (m2, m1, r), (m0, m1, m2))
            elif count == 1:
                keep(rows, (p, m0, r), (m0, q, r))
            else:
                keep(rows, (p, q, m1), (p, m1, m2), (m2, m1, r))
        fields, owner = np.concatenate(made), np.concatenate(owners)
        soup, corners, normals = fields[..., :3], fields[..., 3:-3], fields[..., -3:]
    return soup, corners, owner


def half(shapes, side):
    """The part of each convex shape where `side` is not negative. A shape
    is a row of corners, and its last corner repeats to fill the row."""
    after, side_after = np.roll(shapes, -1, 1), np.roll(side, -1, 1)
    crossing = side * side_after < 0
    t = side / np.where(crossing, side - side_after, 1)
    point = shapes + (after - shapes) * t[..., None]
    both = np.stack([shapes, point], 2).reshape(len(shapes), -1, shapes.shape[-1])
    # Of a repeated corner only the last copy counts.
    single = (shapes != after).any(-1)
    valid = np.stack([(side >= 0) & single, crossing], 2).reshape(len(shapes), -1)
    order = np.argsort(~valid, 1, kind='stable')
    last = valid.sum(1) - 1
    order = np.take_along_axis(order, np.minimum(np.arange(WIDEST), last[:, None]), 1)
    return np.take_along_axis(both, order[..., None], 1)


# A triangle cut by two pairs of lines has at most seven corners.
WIDEST = 8


def slice_at(shapes, axis, value, only=None, lean=0.):
    """Cut the shapes that cross `value` on one of the texture axes. The line
    leans by `lean` for each unit of height above the foot of `only`."""
    side = shapes[..., axis] - value
    if lean:
        middle = (shapes[..., 4].min(1) + shapes[..., 4].max(1)) / 2
        side = side + lean * (shapes[..., 4] - np.floor(middle)[:, None] - only[0])
    side = np.where(np.abs(side) < 1e-6, 0, side)
    crossing = (side.max(1) > 0) & (side.min(1) < 0)
    if only is not None:
        middle = (shapes[..., 4].min(1) + shapes[..., 4].max(1)) / 2 % 1
        crossing &= (middle > only[0]) & (middle < only[1])
    if not crossing.any():
        return shapes
    cut, side = shapes[crossing], side[crossing]
    return np.concatenate([shapes[~crossing], half(cut, side), half(cut, -side)])


def fans(shapes):
    """The triangles of convex shapes."""
    made = np.concatenate([shapes[:, [0, i, i + 1]] for i in range(1, WIDEST - 1)])
    return made[np.linalg.norm(crosses(made[..., :3]), axis=1) > 1e-9]


def lines(low, high, places):
    """Every repeat of `places` between `low` and `high`."""
    return [k + place for k in range(int(np.floor(low)) - 1, int(np.ceil(high)) + 1) for place in places
            if low < k + place < high]


def groove(at, places, half, lip):
    """1 inside each groove, 0 outside, with sloping sides `lip` wide."""
    away = np.full(np.shape(at), 9.)
    for place in places:
        away = np.minimum(away, np.abs((at - place + .5) % 1 - .5))
    return np.clip((half + lip - away) / lip, 0, 1)


def cuts_of(places, half, lip):
    return [(place + step) % 1 for place in places for step in (-half - lip, -half, half, half + lip)]


def relief(kind, wide, tall, far, niche):
    """The texture lines to cut along, and the depth in metres. `wide` and
    `tall` are the size of one texture tile. `niche` is how deep niches go."""
    kind = SAME.get(kind, kind)
    if kind == 'lda_trim01':
        ribs, joints = (.747, .706, .665, .624, .583, .542, .506), (0, .25, .5, .75)
        rib, rib_lip, gap, lip = .013 / tall, .012 / tall, .005 / wide, .008 / wide

        def depth(u, v):
            v = (v - 1e-5) % 1
            stone = np.clip((v - .765) / .01, 0, 1) * groove(u, joints, gap, lip) * .012
            return np.where((v > .49) & (v <= .765), groove(v, ribs, rib, rib_lip) * .045, stone)
        return (cuts_of(joints, gap, lip), (.764, 1.01)), (cuts_of(ribs, rib, rib_lip) + [.765, .775], None), depth
    if kind == 'lda_wall01':
        lefts, across, step, foot, top = (.16, .665), .175, .010 / wide, .42, .885
        edges = [left + side for left in lefts for side in (-step, 0, across, across + step)]

        def depth(u, v):
            u, v = u % 1, v % 1
            inside = sum(np.clip(np.minimum(u - left + step, left + across + step - u) / step, 0, 1) for left in lefts)
            return inside * np.interp(v, (foot, top, top + .010 / tall), (0, niche, 0))
        return (edges, (foot - .01, top + .02)), ([foot, .60, .75, top, top + .010 / tall], None), depth
    if kind == 'lda_wall02':
        half, lip = (.045 / wide, .03 / wide) if far else (.010 / wide, .012 / wide)
        return (cuts_of((0,), half, lip), None), ([], None), \
            lambda u, v: groove(u, (0,), half, lip) * (.030 if far else .018)
    if kind in ('lda_flr01', 'lda_flr02'):
        joints = (0, .25, .5, .75)
        half, lip = .004 / wide, .006 / wide
        both = cuts_of(joints, half, lip)
        deep, sunk = .008, 0
        if kind == 'lda_flr02':
            sunk, inner, slope = .010, .365 / 4, .012 / wide
            both = both + [(k / 4 + .125 + s * (inner + e)) % 1 for k in range(4) for s in (-1, 1) for e in (0, slope)]

        def depth(u, v):
            joint = np.maximum(groove(u, joints, half, lip), groove(v, joints, half, lip)) * deep
            if not sunk:
                return joint
            out = np.maximum(np.abs((u % .25) - .125), np.abs((v % .25) - .125))
            return np.maximum(joint, np.clip((inner + slope - out) / slope, 0, 1) * sunk)
        return (both, None), (both, None), depth
    if kind == 'lda_grate01':
        # A louvre leans back from its lower lip, and the gap above it is dark.
        stops, deep = (0, .03, .60, .66, .97, 1), (.06, -.05, .00, .11, .11, .06)
        if tall < SMALL:
            # These stand out from the original's flat surface, which stays
            # behind them so that no light falls through the eaves.
            deep = (-.004, -.036, -.018, -.004, -.004, -.004)
        return ([], None), ([(k + s) / 6 for k in range(6) for s in stops[:-1]], None), \
            lambda u, v: np.interp((v * 6) % 1, stops, deep)
    if kind == 'lda_wall03':
        gaps, half, lip = [k / 6 for k in range(6)], .020, .010
        return (cuts_of(gaps, half, lip), None), ([], None), lambda u, v: groove(u, gaps, half, lip) * .05
    if kind in ('lda_trim03', 'lda_trim04'):
        stops, deep = zip(*(FRAME if kind == 'lda_trim03' else RIB))
        return ([], None), ([1 - y for y in stops[1:]], None), lambda u, v: np.interp(1 - v % 1, stops, deep)
    if kind == 'lda_trim02':
        stops, deep = zip(*MOULDING)
        ends, step = [side for left in (.015, .515) for side in (left, left + .008, left + .462, left + .470)], .008
        slots = [y + e for y in (.667, .543) for e in (0, step, .045 - step, .045)]
        edge = BLOCKS['slope']
        heights = [1 - y for y in stops[1:-1]] + slots + [BLOCKS['low'], BLOCKS['low'] + edge, BLOCKS['high'] - edge, BLOCKS['high']]

        def depth(u, v):
            # A corner on the edge between two tiles belongs to the foot of
            # the upper one, where nothing is carved.
            u, v = u % 1, v % 1
            across = sum(np.clip(np.minimum(u - left, left + .470 - u) / .008, 0, 1) for left in (.015, .515))
            up = sum(np.clip(np.minimum(v - low, low + .045 - v) / step, 0, 1) for low in (.667, .543))
            half = BLOCKS['half'] - BLOCKS['lean'] * (v - BLOCKS['low'])
            side = np.max([half - np.abs(u - middle) for middle in BLOCKS['middles']], 0)
            raised = np.clip(np.min([side, v - BLOCKS['low'], BLOCKS['high'] - v], 0) / edge, 0, 1)
            return np.interp(1 - v, stops, deep) + across * up * .022 - raised * .024
        return (ends, (.54, .72)), (heights, None), depth
    return None


def sunk(soup, depths):
    """Move every corner inwards. Where faces meet, the corner goes to the
    place that suits them all, so that a groove turns a corner cleanly."""
    normals = unit(crosses(soup))
    name = weld(soup).ravel()
    flat = np.repeat(normals, 3, 0)
    size = np.repeat(np.linalg.norm(crosses(soup), axis=1), 3) + 1e-9
    count = name.max() + 1
    left, right = np.zeros((count, 3, 3)), np.zeros((count, 3))
    np.add.at(left, name, flat[:, :, None] * flat[:, None] * size[:, None, None])
    np.add.at(right, name, flat * (-depths.ravel() * size)[:, None])
    total = np.trace(left, axis1=1, axis2=2)[:, None, None]
    move = np.linalg.solve(left + np.eye(3) * np.maximum(total, 1e-9) * 1e-3, right[..., None])[..., 0]
    far = np.linalg.norm(move, axis=1, keepdims=True)
    deepest = np.zeros(count)
    np.maximum.at(deepest, name, np.abs(depths.ravel()))
    move *= np.minimum(1, 1.6 * deepest[:, None] / np.maximum(far, 1e-9))
    return soup + move[name].reshape(soup.shape)


def skirts(flat, moved, marks):
    """Thin strips from the old open edges to the moved ones, seen from both
    sides. Without them, light falls through where a groove meets the floor."""
    name = weld(flat)
    ends = np.stack([name, np.roll(name, -1, 1)], -1).reshape(-1, 2)
    _, edge, count = np.unique(np.sort(ends, -1), axis=0, return_inverse=True, return_counts=True)
    rows = np.concatenate([flat, moved, marks], -1)
    a, b = rows.reshape(-1, 10), np.roll(rows, -1, 1).reshape(-1, 10)
    far = np.maximum(np.linalg.norm(a[:, :3] - a[:, 3:6], axis=1), np.linalg.norm(b[:, :3] - b[:, 3:6], axis=1))
    open_ = (count[edge.reshape(-1)] == 1) & (far > 5e-4)
    a, b = a[open_], b[open_]
    old, new = [0, 1, 2, 6, 7, 8, 9], [3, 4, 5, 6, 7, 8, 9]
    p, q, r, s = a[:, old], b[:, old], b[:, new], a[:, new]
    made = np.concatenate([np.stack(t, 1) for t in ((p, q, r), (p, r, s), (r, q, p), (s, r, p))])
    return made[..., :3], made[..., 3:]


def joined(soup, corners, limit):
    """Indexed arrays with one vertex for each distinct corner."""
    normals = corner_normals(soup, limit)
    rows = np.concatenate([soup, corners, normals], -1).reshape(-1, 10)
    _, first, index = np.unique(np.rint(rows * ([1e4] * 3 + [1e5] * 4 + [1e3] * 3)), axis=0,
                                return_index=True, return_inverse=True)
    rows = rows[first]
    return dict(points=rows[:, :3], uv=rows[:, 3:5], uv2=rows[:, 5:7], normals=unit(rows[:, 7:]),
                faces=index.reshape(-1, 3))


def scales(soup, corners):
    """The metres that one texture tile covers, along u and along v."""
    a, b = soup[:, 1] - soup[:, 0], soup[:, 2] - soup[:, 0]
    s, t = corners[:, 1, :2] - corners[:, 0, :2], corners[:, 2, :2] - corners[:, 0, :2]
    det = s[:, 0] * t[:, 1] - s[:, 1] * t[:, 0]
    good = np.abs(det) > 1e-8
    a, b, s, t, det = a[good], b[good], s[good], t[good], det[good][:, None]
    area = np.linalg.norm(np.cross(a, b), axis=1)
    order = lambda values: values[np.argsort(values)][np.searchsorted(
        np.cumsum(area[np.argsort(values)]), area.sum() / 2).clip(0, len(values) - 1)]
    wide = np.linalg.norm((a * t[:, 1:] - b * s[:, 1:]) / det, axis=1)
    tall = np.linalg.norm((b * s[:, :1] - a * t[:, :1]) / det, axis=1)
    return order(wide), order(tall)


def original(mesh):
    """Whether a mesh shows the lamps and pipes in the lower half of the trim
    texture. Those few keep the original's picture."""
    if mesh['texture'] != 'lda_trim01':
        return mesh['texture'] not in PARTS
    area = np.linalg.norm(crosses(mesh['points'][mesh['faces']]), axis=1) / 2
    low = mesh['uv'][mesh['faces']][:, :, 1].mean(1) % 1 < .48
    return area[low].sum() > .3


def remodel(meshes, blender=Path(__file__).with_name('blender_dantooine_bevel.py')):
    """`meshes` are the original's, in the area's own coordinates. Each gains
    `made`, its finished surface, and `plain`, the same without relief, which
    the light is baked on. A `bare` mesh keeps its edges and gets no relief."""
    meshes = [mesh for mesh in meshes if not original(mesh)]
    soup = np.concatenate([mesh['points'][mesh['faces']] for mesh in meshes])
    corners = np.concatenate([np.concatenate([mesh['uv'], mesh['uv2']], 1)[mesh['faces']] for mesh in meshes])
    owner = np.repeat(np.arange(len(meshes)), [len(mesh['faces']) for mesh in meshes])
    solid = np.linalg.norm(crosses(soup), axis=1) > 1e-7
    soup, corners, owner = soup[solid], corners[solid], owner[solid]
    towers = [index for index, mesh in enumerate(meshes) if mesh.get('stiff', mesh['node'] in TOWERS)]
    soup, corners, owner = rounded(soup, corners, owner, np.isin(owner, towers))
    work, tiles = {}, {}
    for index, mesh in enumerate(meshes):
        mine = owner == index
        mesh['plain'] = joined(soup[mine], corners[mine], SOFT)
        tiles[index] = scales(soup[mine], corners[mine])
        part = PARTS[mesh['texture']]
        far = mesh['texture'] == 'lda_wall02' and max(tiles[index]) > FAR
        mesh['skin'] = 'dr_concrete2' if far else part.skin
        if part.bevel and not mesh.get('bare'):
            name = weld(soup[mine])
            _, first = np.unique(name, return_index=True)
            work[f'm{index}'] = dict(points=soup[mine].reshape(-1, 3)[first], faces=name, corners=corners[mine],
                                     bevel=[.10 if far else part.bevel, 30])
    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder) / 'in.npz', Path(folder) / 'out.npz'
        np.savez(source, names=list(work), **{f'{k}_{n}': v for k, w in work.items() for n, v in w.items()})
        subprocess.run(['blender', '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(blender), '--',
                        str(source), str(target)], check=True, stdout=subprocess.DEVNULL)
        bevelled = dict(np.load(target))
    for index, mesh in enumerate(meshes):
        key = f'm{index}'
        if key in work:
            shape = bevelled[f'{key}_points'][bevelled[f'{key}_faces']]
            marks = bevelled[f'{key}_corners']
        else:
            shape, marks = soup[owner == index], corners[owner == index]
        plan = relief(mesh['texture'], *tiles[index], mesh['skin'] == 'dr_concrete2',
                      .012 if mesh['node'] in THIN else .075)
        if plan and not mesh.get('bare'):
            across, up, depth = plan
            fields = np.concatenate([shape, marks], -1)[:, [0, 1, 2] + [2] * (WIDEST - 3)]
            for axis, (places, only) in ((4, up), (3, across)):
                for value in lines(fields[..., axis].min(), fields[..., axis].max(), places):
                    fields = slice_at(fields, axis, value, only)
            if mesh['texture'] == 'lda_trim02':
                band = BLOCKS['low'], BLOCKS['high']
                for side in (-1, 1):
                    places = [m + side * (BLOCKS['half'] - inset) for m in BLOCKS['middles'] for inset in (0, BLOCKS['slope'])]
                    for value in lines(fields[..., 3].min() - .1, fields[..., 3].max() + .1, places):
                        fields = slice_at(fields, 3, value, band, side * BLOCKS['lean'])
            fields = fans(fields)
            shape, marks = fields[..., :3], fields[..., 3:]
            flat = shape
            shape = sunk(shape, depth(marks[..., 0], marks[..., 1]))
            edges = skirts(flat, shape, marks)
            if mesh['texture'] == 'lda_grate01' and tiles[index][1] < SMALL:
                shape, marks = np.concatenate([shape, flat]), np.concatenate([marks, marks])
            shape, marks = np.concatenate([shape, edges[0]]), np.concatenate([marks, edges[1]])
        solid = np.linalg.norm(crosses(shape), axis=1) > 1e-8
        mesh['made'] = joined(shape[solid], marks[solid], np.cos(np.radians(33)))
    return meshes
