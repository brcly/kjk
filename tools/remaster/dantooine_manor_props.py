"""The lanterns, storage canisters and oval doors inside the Sandral estate.

Every part keeps the original's size and place. The door keeps the original's
six moving parts, so the game's own animation moves them. Lengths are metres.
"""
import numpy as np

import dantooine_land as land
from dantooine_fittings import BLACK, DARK, SPOT, STEEL, moved, pieces
from hardware import Kit, unit

SHADE, OCHRE, WHITE, PANE, WOOD, GREY = 'dr_shade', 'dr_ochre', 'dr_shell', 'dr_haze', 'dr_oval', 'dr_ovalstone'
GLOW = {SHADE: (1.35, 1.35, 1.35), PANE: (.20, .27, .25), SPOT: (2.5, 2.5, 2.5)}
# The triangles of one canister and of one lantern shade in the original.
CANISTER, LANTERN = 60, 22
# A shade from its foot at the steel band to its tip: how far it stands off
# the wall and half its width.
SHELL = np.array([(0, .190, .100), (.127, .190, .100), (.40, .171, .096), (.73, .116, .081), (.94, .043, .062), (1, .004, .058)])
DEEP = .010    # The chamfer of the door's carved lines.


def shade(points):
    """One lantern shade in the place of the original's `points`."""
    points = np.unique(points.reshape(-1, 3).round(3), axis=0)
    axis = int(np.ptp(points, axis=0).argmax())
    low, high = points[:, axis].min(), points[:, axis].max()
    ends = [points[np.abs(points[:, axis] - level) < .004] for level in (low, high)]
    tip, way = (ends[1], 1) if len(ends[1]) == 2 else (ends[0], -1)
    up = np.eye(3)[axis] * way
    side = unit(tip[1] - tip[0])
    out = unit(np.cross(up, side))
    start = tip.mean(0) - up * (high - low)
    if (points.mean(0) - start) @ out < 0:
        out = -out
    t = np.linspace(0, 1, 25) ** .8
    deep, half = (np.interp(t, SHELL[:, 0], SHELL[:, k]) for k in (1, 2))
    deep = np.convolve(np.pad(deep, 2, 'edge'), np.ones(5) / 5, 'valid')
    turn = np.linspace(0, np.pi, 25)
    ring = np.stack([np.sign(np.cos(turn)) * np.abs(np.cos(turn)) ** .45, np.abs(np.sin(turn)) ** .45], 1)
    grid = start + (t[:, None, None] * (high - low)) * up + (half[:, None] * ring[:, 0])[..., None] * side + (deep[:, None] * ring[:, 1])[..., None] * out
    kit = Kit(5)
    normals = kit.facing(grid, out)
    middle = start + up * (high - low) / 2 + out * .06
    normals = normals * np.sign(((grid - middle) * normals).sum(-1, keepdims=True).mean())
    kit.grid(SHADE, grid, normals, np.stack(np.broadcast_arrays(np.linspace(0, 1, 25), t[:, None]), -1))
    rim = grid[0]
    kit.add(SHADE, np.concatenate([rim, rim.mean(0)[None]]), np.tile(-up, (26, 1)), [(i, i + 1, 25) for i in range(24)])
    # A steel foot holds the shade on its band.
    turned = np.stack([side, out, up], 1)
    foot = Kit(6)
    foot.block(STEEL, (-.106, 0, -.012), (.106, .197, .014), .004)
    return kit.merge(moved(foot, turned, start))


def outline(half, foot, knee, top, narrow):
    """A canister's outline with round corners. Every one has as many points."""
    ring = np.array([(-half, foot), (half, foot), (half, knee), (narrow, top), (-narrow, top), (-half, knee)], 'f8')
    # New points near the corners keep the long sides straight.
    ahead = np.roll(ring, -1, 0)
    size = np.linalg.norm(ahead - ring, axis=1, keepdims=True)
    step = np.minimum(.016, size * .3) * unit(ahead - ring)
    ring = np.stack([ring + step, ahead - step], 1).reshape(-1, 2)
    for _ in range(2):
        ahead = np.roll(ring, -1, 0)
        ring = np.stack([ring * .75 + ahead * .25, ring * .25 + ahead * .75], 1).reshape(-1, 2)
    return ring


def loft(kit, skin, rings):
    """A skin through outlines at several places along x."""
    grid = np.stack([np.column_stack([np.full(len(ring), x), ring]) for x, ring in rings])
    grid = np.concatenate([grid, grid[:, :1]], 1)
    around = np.roll(grid[:, :-1], -1, 1) - np.roll(grid[:, :-1], 1, 1)
    around = np.concatenate([around, around[:, :1]], 1)
    normals = np.cross(np.gradient(grid, axis=0), around)
    middle = grid[:, :-1].mean((0, 1))
    if ((grid - middle) * normals).sum() < 0:
        normals = -normals
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(grid[0], axis=0), axis=1))])
    kit.grid(skin, grid, unit(normals), np.stack(np.broadcast_arrays(grid[..., 0], long[None]), -1))


def canister(seed):
    """A sealed field canister. It lies along x, its middle is at x = 0 and
    y = 0, and its foot is at z = 0."""
    kit = Kit(seed)
    body = lambda by: outline(.159 - by, by, .500, .794 - by, .0965 - by * .7)
    face = lambda by: outline(.119 - by, .039 + by, .500, .754 - by, .0665 - by * .7)
    # White plates, a yellow band and a ribbed dark one, with gaps between.
    loft(kit, BLACK, [(-.30, body(.012)), (.30, body(.012))])
    for skin, a, b in ((WHITE, -.286, -.128), (WHITE, -.122, .040), (OCHRE, .046, .112), *((DARK, .120 + k * .034, .146 + k * .034) for k in range(5))):
        for x, y, p, q in ((a, a + .005, .012, .004), (a + .005, b - .005, .004, .004), (b - .005, b, .004, .012)):
            loft(kit, skin, [(x, body(p)), (y, body(q))])
    for side in (-1, 1):
        ring = lambda rows: loft(kit, OCHRE, [(side * x, line) for x, line in rows])
        ring([(.290, body(.010)), (.293, body(0)), (.300, body(0))])
        ring([(.300, body(0)), (.335, body(.018)), (.362, face(-.004)), (.371, face(.006))])
        # The end's face, the sloping frame and the window in it.
        hole = lambda by: outline(.0795 - by, .079 + by, .500, .715 - by, .041 - by * .7)
        ring([(.371, face(.006)), (.371, hole(-.006))])
        ring([(.371, hole(-.006)), (.345, hole(.004))])
        loft(kit, DARK, [(side * .345, hole(.004)), (side * .325, hole(.008))])
        pane = hole(.008)
        points = np.column_stack([np.full(len(pane), side * .325), pane])
        kit.add(PANE, np.concatenate([points, points.mean(0)[None]]), np.tile([side, 0., 0], (len(pane) + 1, 1)),
                [(i, (i + 1) % len(pane), len(pane)) for i in range(len(pane))],
                np.concatenate([pane, pane.mean(0)[None]]) * (2, 1))
        for z in (.20, .34, .48):
            kit.block(DARK, (side * .324, -.074, z - .007), (side * .338, .074, z + .007), .002)
    # Labels and small catches on both long sides.
    for side in (-1, 1):
        for _ in range(4):
            x, z = kit.rng.uniform(-.25, -.02), kit.rng.uniform(.07, .44)
            wide, tall = kit.rng.uniform(.02, .055), kit.rng.uniform(.008, .022)
            kit.block((DARK, OCHRE, DARK)[kit.rng.integers(3)], (x - wide, side * .150, z - tall), (x + wide, side * .1575, z + tall), .001)
        kit.block(STEEL, (-.140, side * .150, .455), (-.110, side * .163, .495), .004)
    return kit


def canisters(mesh):
    """Every canister of a mesh: its faces, its long way and its foot."""
    for faces in pieces(mesh):
        if len(faces) != CANISTER:
            continue
        corner = mesh['points'][faces]
        ways = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
        level = np.abs(ways[:, 2]) < .02 * np.linalg.norm(ways, axis=1)
        # The long sides are the largest upright faces.
        side = ways[level][np.linalg.norm(ways[level], axis=1).argmax()]
        points = corner.reshape(-1, 3)
        low, high = points.min(0), points.max(0)
        yield faces, unit(np.array([-side[1], side[0], 0])), np.array([*(low + high)[:2] / 2, low[2]])


def carved(skins, height, x0, x1, front, step=.0065, tall=2.925):
    """A carved face of the door. `height` gives how far each place stands
    out, and `skins` pairs each material with its places."""
    x = np.linspace(x0, x1, int(round((x1 - x0) / step)) + 1)
    z = np.linspace(0, tall, int(round(tall / step)) + 1)
    x, z = np.meshgrid(x, z, indexing='ij')
    out = height(x, z)
    grid = np.stack([x, -front - out, z], -1)
    normals = np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1))
    normals = unit(normals * np.where(normals[..., 1:2] > 0, -1, 1))
    at = np.arange(x.size).reshape(x.shape)
    a, b, c, d = at[:-1, :-1], at[1:, :-1], at[1:, 1:], at[:-1, 1:]
    middle = lambda values: (values[:-1, :-1] + values[1:, 1:]) / 2
    kind = np.zeros(a.shape, int)
    for number, (_, where) in enumerate(skins):
        kind[where(middle(x), middle(z), middle(out))] = number
    made = []
    for number, (skin, _) in enumerate(skins):
        some = kind == number
        faces = np.concatenate([np.stack([a[some], b[some], c[some]], 1), np.stack([a[some], c[some], d[some]], 1)])
        if not len(faces):
            continue
        used, local = np.unique(faces, return_inverse=True)
        made.append((skin, grid.reshape(-1, 3)[used], normals.reshape(-1, 3)[used], np.stack([x, z], -1).reshape(-1, 2)[used], local.reshape(-1, 3)))
    return made


def ramp(distance):
    """0 outside, 1 inside, with a chamfer."""
    return np.clip(distance / DEEP + .5, 0, 1)


def rect(x, z, a, b, c, d):
    return np.minimum(np.minimum(x - a, b - x), np.minimum(z - c, d - z))


def slats(x, start, wide, gap=.012):
    return ramp(np.abs((x - start + wide / 2) % wide - wide / 2) - gap)


def side_panel(x0, x1):
    """The outer panels: grey carved stone below and above, red slats between."""
    middle, half = (x0 + x1) / 2, (x1 - x0) / 2

    def height(x, z):
        out = np.zeros(x.shape)
        for low, high in ((.0, .60), (2.30, 2.925)):
            inner = rect(x, z, x0, x1, low, high)
            out = np.where(inner > 0, .010 * ramp(inner - .012), out)
            # A square line with a step in its middle, and a bar inside it.
            centre = (low + high) / 2
            box = rect(x, z, x0 + .10, x1 - .10, low + .13, high - .13)
            step = rect(x, z, middle - half * .45, middle + half * .45, low + .07, high - .07)
            line = np.maximum(box, step)
            out = out + .016 * (ramp(line) - ramp(line - .035))
            out = out + .016 * ramp(rect(x, z, middle - half * .42, middle + half * .42, centre - .055, centre + .055))
        frame = rect(x, z, x0, x1, .62, 2.28)
        hollow = rect(x, z, x0 + .12, x1 - .12, .85, 1.94)
        lines = ramp(rect(x, z, x0 + .12, x1 - .12, .70, .78)) + ramp(rect(x, z, x0 + .12, x1 - .12, 2.02, 2.13))
        red = .022 * ramp(frame - .004) - .018 * lines - ramp(hollow) * (.066 - .036 * slats(x, x0 + .12, (x1 - x0 - .24) / 6))
        return np.where(frame > 0, red, out)
    return height


def arch(z, foot, top, wide, belly=.46):
    """Half the width of a pointed oval at a height."""
    t = np.clip((z - foot) / (top - foot), 0, 1)
    t = np.where(t < belly, .5 * t / belly, .5 + .5 * (t - belly) / (1 - belly))
    return wide * np.sin(np.pi * t) ** .72


def leaf_face(x, z):
    """The middle leaves, with an oval of slats round a plain oval shield.
    x counts from where the leaves meet."""
    x = np.abs(x)
    outer = arch(z, .12, 2.86, .672) - x
    outer = np.where((z > .12) & (z < 2.86), outer, -1)
    inner = arch(z, .28, 2.24, .43) - x
    inner = np.where((z > .28) & (z < 2.24), inner, -1)
    # The ring round the shield, and the bars that hold it.
    ring = np.maximum(inner + .075, np.maximum(rect(x, z, -1, 1, .70, .90), .052 - x))
    well = np.minimum(outer, -ring)
    out = .012 * ramp(rect(x, z, -.9, .834, .01, 2.915))
    out = out - ramp(well) * (.062 - .036 * slats(x, .0, .098))
    out = out + .014 * ramp(inner) + .010 * ramp(inner - .11) * ramp(.30 - x)
    return out


def tidy(made, reducer):
    """Fewer triangles where the carving is flat."""
    out = []
    for skin, points, normals, uv, faces in made:
        surface = dict(texture=skin, lightmap='-', positions=points, normals=normals, uv=uv, uv2=np.zeros((len(points), 2)), indices=faces.ravel())
        land.SLACK['manor'] = .0004
        surface['texture'] = 'manor'
        for _ in range(4):
            land.reduce(surface, reducer)
        out.append((skin, surface['positions'], surface['normals'], surface['uv'], np.asarray(surface['indices']).reshape(-1, 3)))
    return out


def door(reducer):
    """Every part of `dor_lda02`, with the same front and back."""
    red = lambda x, z, out: np.full(x.shape, True)
    grey = lambda x, z, out: (z < .61) | (z > 2.29)
    dark = lambda x, z, out: out < -.030
    made = {}

    def both(node, count, x0, x1, front, faces, extra, mirror=False):
        kit = Kit(900 + count)
        faces = tidy(faces, reducer)
        for turn in ((1, 1, 1), (1, -1, 1)):
            part = Kit(1)
            for skin, points, normals, uv, corner in faces:
                part.add(skin, points, normals, corner, uv)
            extra(part)
            kit.merge(moved(part, np.diag(np.array(turn, 'f8')), (0, 0, 0)))
        kit.block(DARK, (x0, -front + .070, 0), (x1, front - .070, 2.925), .002)
        # The panel's own edges.
        for x, way in ((x0, -1), (x1, 1)):
            edge = np.array([[(x, -front, 0), (x, front, 0)], [(x, -front, 2.925), (x, front, 2.925)]])
            kit.grid(WOOD, edge, np.tile([way, 0., 0], (2, 2, 1)))
        for z, way in ((0, -1), (2.925, 1)):
            edge = np.array([[(x0, -front, z), (x1, -front, z)], [(x0, front, z), (x1, front, z)]])
            kit.grid(WOOD, edge, np.tile([0., 0, way], (2, 2, 1)))
        made[node] = dict(triangles=count, surfaces=kit.surfaces(GLOW))
    for node, count, x0, x1, front, lap in (('box22', 72, -2.508, -1.672, .143, None), ('box21', 136, -1.670, -.836, .204, (-1.86, -1.67)),
                                             ('box18', 72, 1.672, 2.508, .146, None), ('box19', 136, .836, 1.670, .207, (1.67, 1.86))):
        def clamps(kit, front=front, lap=lap):
            # Steel clamps slide over the next panel.
            for z in (.585, 2.225) if lap else ():
                kit.block(STEEL, (lap[0], -front + .022, z - .045), (lap[1], -front + .060, z + .045), .008)
                for step in (-.022, .0, .022):
                    kit.block(DARK, (lap[0] + .02, -front + .016, z + step - .004), (lap[1] - .02, -front + .026, z + step + .004), .002)
        both(node, count, x0, x1, front, carved([(WOOD, red), (GREY, grey), (BLACK, dark)], side_panel(x0, x1), x0, x1, front - .012), clamps)
    for node, count, side in (('box02', 388, -1), ('box20', 292, 1)):
        x0, x1 = sorted((0, side * .834))

        def fittings(kit, side=side):
            # The curved steel handle, and clamps over the next panel.
            turn = np.linspace(-1.02, 1.02, 15)
            reach = arch(1.26 + turn * .93, .28, 2.24, .43)
            kit.pipe(STEEL, np.stack([side * (reach + .036), np.full(15, -.268), 1.26 + turn * .93], 1), .017, 10, 2)
            for level in (.33, 1.26, 2.19):
                near = float(arch(np.array(level), .28, 2.24, .43)) + .036
                kit.block(STEEL, (side * near - .022, -.262, level - .03), (side * near + .022, -.236, level + .03), .005)
            for z in (.585, 2.225):
                kit.block(STEEL, (side * .79, -.216, z - .045), (side * 1.02, -.180, z + .045), .008)
            if side > 0:
                return
            # The lock sits over the joint and moves with one leaf.
            kit.block(WOOD, (-.150, -.290, .710), (.150, -.246, .890), .012)
            kit.block(BLACK, (-.110, -.293, .735), (.110, -.280, .865), .004)
            for x in (-.070, -.030, .030, .070):
                for z in (.778, .822):
                    kit.turned(STEEL, [(0, .015), (.004, .015), (.005, .011)], (x, -.292, z), (0, -1, 0), 14)
                    kit.turned(SPOT, [(0, .010), (.005, .008), (.007, 0)], (x, -.292, z), (0, -1, 0), 14)
        both(node, count, x0, x1, .262, carved([(WOOD, red), (BLACK, dark)], leaf_face, x0, x1, .250), fittings)
    return made


def furniture(doors, place, reducer):
    parts = door(reducer)
    print('dor_lda02', sum(len(s['indices']) // 3 for part in parts.values() for s in part['surfaces']), 'triangles', flush=True)
    return [dict(template=name, anchors=[(np.array(at) - place).round(4).tolist() for at in places],
                 rig=dict(model='dor_lda02', parts=parts)) for name, places in doors.items()]
