"""The estates of the Matale and Sandral families on Dantooine: their doors,
chimneys, long windows and beacons.

The original paints these parts on simple meshes. Here they are real shapes
of the same size in the same places. The door keeps the original's three
moving parts, so the game's own animation moves them. Lengths are metres.
"""
import numpy as np

import dantooine_halls
import meshwork
from dantooine_fittings import BLACK, DARK, GLOW, SPOT, STEEL, frame_of, moved
from hardware import Kit, unit

DOOR, BAND, SCREEN, PANE, GLOBE = 'dr_gate', 'dr_band', 'dr_screen', 'dr_window', 'dr_bulb'
WHITE, YELLOW = 'dr_white', 'dr_ochre'
LIT = GLOW | {SCREEN: (1.2, 1.2, 1.2), PANE: (1.25, 1.25, 1.25), GLOBE: (2.2, 2.2, 2.2)}
TRIM, WINDOW, BULB = 'lda_trim01', 'lda_window01', 'lda_selfillum01'
# The original's own animation turns these meshes, so they stay as they are.
TURNS = 'spinnypart'
FRONT, MIDDLE = -.060, .0475    # The door's front and the middle of its thickness.


def inset(corners, by):
    """A convex outline, moved inwards by a distance."""
    ahead = unit(np.roll(corners, -1, 0) - corners)
    turn = np.sign((ahead[:, 0] * np.roll(ahead, -1, 0)[:, 1] - ahead[:, 1] * np.roll(ahead, -1, 0)[:, 0]).sum())
    inwards = np.stack([-ahead[:, 1], ahead[:, 0]], 1) * turn
    before = np.roll(inwards, 1, 0)
    return corners + (before + inwards) * (by / (1 + (before * inwards).sum(1)))[:, None]


def slab(kit, skin, corners, front, back, bevel=.008):
    """A plate that faces -y, with a chamfer round its front. `corners` hold
    x and z of a convex outline."""
    corners = np.asarray(corners, 'f8')
    count = len(corners)
    inner = inset(corners, bevel)
    at = lambda flat, y: np.column_stack([flat[:, 0], np.full(count, y), flat[:, 1]])
    kit.add(skin, at(inner, front), np.tile([0., -1, 0], (count, 1)), [[0, i, i + 1] for i in range(1, count - 1)])
    a, b, c = at(inner, front), at(corners, front + bevel), at(corners, back)
    middle = corners.mean(0)
    for i in range(count):
        j = (i + 1) % count
        along = corners[j] - corners[i]
        side = unit(np.array([along[1], 0, -along[0]]))
        if side[[0, 2]] @ (corners[i] - middle) < 0:
            side = -side
        kit.add(skin + '_edge' if skin == DOOR else skin, [a[i], a[j], b[j], b[i]],
                [(0, -1, 0)] * 2 + [side] * 2, [[0, 1, 2], [0, 2, 3]])
        kit.add(skin, [b[i], b[j], c[j], c[i]], [side] * 4, [[0, 1, 2], [0, 2, 3]])


def clipped(corners, low, high):
    """The part of a convex outline between two heights of x."""
    for value, sign in ((low, 1), (high, -1)):
        out = []
        for a, b in zip(corners, np.roll(corners, -1, 0)):
            p, q = (a[0] - value) * sign, (b[0] - value) * sign
            if p >= 0:
                out.append(a)
            if p * q < 0:
                out.append(a + (b - a) * p / (p - q))
        corners = np.array(out)
        if len(corners) < 3:
            return None
    kept = np.linalg.norm(corners - np.roll(corners, 1, 0), axis=1) > 1e-4
    return corners[kept] if kept.sum() > 2 else None


def framed(kit, outer, inner, count):
    """A sloping frame round a dark hollow with upright slats."""
    outer, inner = np.array(outer, 'f8'), np.array(inner, 'f8')
    for i in range(len(outer)):
        j = (i + 1) % len(outer)
        slab(kit, DOOR, [outer[i], outer[j], inner[j], inner[i]], FRONT, MIDDLE, .018)
    kit.add(BLACK, np.column_stack([inner[:, 0], np.full(len(inner), FRONT + .098), inner[:, 1]]),
            np.tile([0., -1, 0], (len(inner), 1)), [[0, i, i + 1] for i in range(1, len(inner) - 1)])
    low, high = inner[:, 0].min(), inner[:, 0].max()
    step = (high - low) / count
    for index in range(count):
        part = clipped(inner, low + index * step + .020, low + (index + 1) * step - .012)
        if part is not None and np.ptp(part[:, 1]) > .06 and np.ptp(part[:, 0]) > .03:
            slab(kit, DOOR, part, FRONT + .045, FRONT + .090, .011)


def band(kit, low, high):
    """The blue steel band with its four raised lines."""
    slab(kit, BAND, [(low, .705), (high, .705), (high, 1.180), (low, 1.180)], FRONT - .026, FRONT + .01, .014)
    for z in (.83, .925, 1.02, 1.115):
        kit.block(STEEL, (low + .03, FRONT - .036, z - .008), (high - .03, FRONT - .020, z + .008), .004)


def leaf():
    """`box04`: the two slatted panels, and the arm between them."""
    kit = Kit(610)
    framed(kit, [(-1.14, 1.23), (.045, 1.23), (.88, 2.90), (-1.14, 2.90)], [(-.89, 1.33), (-.05, 1.33), (.66, 2.77), (-.89, 2.77)], 13)
    framed(kit, [(-1.14, 0), (.88, 0), (.045, .68), (-1.14, .68)], [(-.90, .14), (.50, .14), (-.03, .57), (-.90, .57)], 12)
    slab(kit, DOOR, [(-1.14, .68), (-.215, .68), (-.215, 1.23), (-1.14, 1.23)], FRONT + .006, MIDDLE, .006)
    band(kit, -1.136, -.285)
    return kit


def post():
    """`mesh01`: the planks beside the slats, the boards and the lock's frame."""
    kit = Kit(611)
    slab(kit, DOOR, [(.045, 1.23), (.335, 1.23), (1.105, 2.90), (.88, 2.90)], FRONT, MIDDLE, .008)
    slab(kit, DOOR, [(.045, .68), (.88, 0), (1.14, 0), (.40, .68)], FRONT, MIDDLE, .008)
    slab(kit, DOOR, [(.135, .68), (1.14, .68), (1.14, 1.23), (.135, 1.23)], FRONT + .004, MIDDLE, .006)
    for outline in ([(.335, 1.23), (1.14, 1.23), (1.14, 2.90), (1.105, 2.90)], [(.40, .68), (1.14, 0), (1.14, .68)]):
        outline = np.array(outline)
        kit.add(BLACK, np.column_stack([outline[:, 0], np.full(len(outline), FRONT + .065), outline[:, 1]]),
                np.tile([0., -1, 0], (len(outline), 1)), [[0, i, i + 1] for i in range(1, len(outline) - 1)])
        for index in range(9):
            part = clipped(outline, .335 + index * .0894 + .005, .335 + (index + 1) * .0894 - .005)
            if part is not None and np.ptp(part[:, 1]) > .03 and np.ptp(part[:, 0]) > .02:
                slab(kit, DOOR, part, FRONT + .028, FRONT + .062, .009)
    outer = [(-.212, .682), (.135, .682), (.135, 1.228), (-.212, 1.228)]
    inner = [(-.140, .730), (.130, .730), (.130, 1.170), (-.140, 1.170)]
    for i in range(4):
        slab(kit, DOOR, [outer[i], outer[(i + 1) % 4], inner[(i + 1) % 4], inner[i]], FRONT - .012, MIDDLE, .010)
    band(kit, .270, 1.136)
    return kit


def lock():
    """`object01`: the panel with its screen, four lit buttons and a dial."""
    kit = Kit(612)
    y = FRONT + .026
    kit.block(BLACK, (-.139, y, .731), (.129, MIDDLE, 1.169), .004)
    kit.block(DARK, (-.128, y - .008, .905), (.030, y + .01, 1.155), .005)
    sheet = np.array([[(-.118, y - .0085, .915), (.020, y - .0085, .915)], [(-.118, y - .0085, 1.145), (.020, y - .0085, 1.145)]])
    kit.grid(SCREEN, sheet, np.tile([0., -1, 0], (2, 2, 1)), np.array([[(0, 0), (1, 0)], [(0, 1), (1, 1)]]))
    for x in (-.090, -.018):
        for z in (.785, .855):
            kit.turned(STEEL, [(0, .021), (.006, .021), (.008, .015)], (x, y, z), (0, -1, 0), 16)
            kit.turned(SPOT, [(0, .014), (.006, .012), (.009, 0)], (x, y, z), (0, -1, 0), 16)
    kit.turned(STEEL, [(0, .030), (.012, .030), (.016, .024), (.026, .022), (.028, 0)], (.082, y, .875), (0, -1, 0), 24)
    for z in (.955, 1.000, 1.045, 1.090, 1.135):
        kit.block(STEEL, (.052, y - .007, z - .012), (.112, y + .004, z + .012), .003)
    return kit


def door():
    """Every part of `dor_lda01`, with the same front and back."""
    made = {}
    for node, build, count in (('box04', leaf, 148), ('mesh01', post, 100), ('object01', lock, 4)):
        kit = build().merge(moved(build(), np.diag([1, -1, 1]), (0, 2 * MIDDLE, 0)))
        made[node] = dict(triangles=count, surfaces=kit.surfaces(LIT))
    return made


def furniture(doors, place):
    """The entries for a room file. `doors` pairs a name with places."""
    parts = door()
    print('dor_lda01', sum(len(s['indices']) // 3 for part in parts.values() for s in part['surfaces']), 'triangles', flush=True)
    return [dict(template=name, anchors=[(np.array(at) - place).round(4).tolist() for at in places],
                 rig=dict(model='dor_lda01', parts=parts)) for name, places in doors.items()]


def shell(kit, skin, line, low, high, a, b, thick=.03):
    """A curved plate on a round body between two heights and two angles.
    `line` gives the radius at a height."""
    turn, tall = np.linspace(a, b, 9), np.linspace(low, high, 4)
    r = line(tall)[:, None]
    grid = np.stack([np.cos(turn) * r, np.sin(turn) * r, np.repeat(tall[:, None], 9, 1)], -1)
    middle = (a + b) / 2
    kit.plate(skin, grid, (np.cos(middle), np.sin(middle), 0), .006, .010, thick, edge=skin)


def chimney(seed, mesh):
    """A tank on a pipe: a layered dark cone, a yellow band, white plates
    and a cap. The heights and widths are the original's."""
    points = mesh['points'][np.unique(mesh['faces'])]
    centre = (points.min(0) + points.max(0)) / 2
    away = np.hypot(*(points - centre)[:, :2].T)
    z = np.unique(points[:, 2].round(2))
    r = np.array([away[np.abs(points[:, 2] - level) < .011].max() for level in z])
    z = z - z[0]
    kit = Kit(seed)
    line = lambda height: np.interp(height, z[:5], r[:5])
    up = (0, 0, 1)
    foot, cone, belt, top = z[1], z[2], z[3], z[4]
    kit.turned(DARK, [(-.05, r[0] * .8), (foot + .05, r[0] * .8)], (0, 0, 0), up, 24)
    kit.turned(STEEL, [(-.05, r[0] + .10), (.05, r[0] + .10), (.07, r[0] + .07), (.07, r[0] * .7)], (0, 0, 0), up, 24)
    for level in np.arange(.22, foot, .24):
        kit.turned(STEEL, [(level - .03, r[0] * .8), (level - .03, r[0]), (level + .03, r[0]), (level + .03, r[0] * .8)], (0, 0, 0), up, 24)
    for turn in np.arange(5) * 2 * np.pi / 5 + .4:
        way = np.array([np.cos(turn), np.sin(turn), 0])
        kit.pipe(STEEL, [way * (r[0] + .03) + [0, 0, -.02], way * (r[0] + .03) + [0, 0, foot],
                         way * (line(foot + .3 * (cone - foot)) + .01) + [0, 0, foot + .3 * (cone - foot)]], .024, 8, 4)
    # The cone is a stack of rings, dark and bright in turn.
    levels = np.linspace(foot, cone, 9 if cone - foot > .6 else 5)
    for index, (a, b) in enumerate(zip(levels, levels[1:])):
        ra, rb, gap = line(a), line(b), .16 * (b - a)
        kit.turned((DARK, STEEL)[index % 2], [(a, ra * .82), (a + gap, ra), (b - gap, rb), (b, rb * .86)], (0, 0, 0), up, 32)
    kit.turned(BLACK, [(cone - .02, line(cone) - .035), (belt, line(belt) - .035), (top, line(top) - .035)], (0, 0, 0), up, 32)
    sides = 5 if r[2] < .7 else 7
    turns = np.linspace(0, 2 * np.pi, sides + 1) + kit.rng.uniform(0, 2)
    rows = np.linspace(belt, top, max(int(round((top - belt) / .62)), 2) + 1)
    patch = kit.rng.integers(sides)
    for index in range(sides):
        a, b = turns[index:index + 2]
        shell(kit, YELLOW, line, cone, cone + .42 * (belt - cone), a, b)
        for row, (low, high) in enumerate(zip(np.r_[cone + .42 * (belt - cone), rows[1:-1]], rows[1:])):
            marked = index == patch and row == len(rows) - 2
            shell(kit, YELLOW if marked else WHITE, line, low, high, a, b)
            if kit.rng.uniform() < .30 and not marked:
                # A small service box with a grille.
                turn, level = (a + b) / 2, low + (high - low) * .5
                spin = np.array([[-np.sin(turn), np.cos(turn), 0], [np.cos(turn), np.sin(turn), 0], [0, 0, 1]]).T
                box = Kit(seed * 31 + index * 7 + row)
                box.block(WHITE, (-.10, -.02, -.13), (.10, .035, .13), .008)
                for step in (-.07, -.025, .02, .065):
                    box.block(DARK, (-.07, .030, step), (.07, .040, step + .022), .003)
                kit.merge(moved(box, spin, np.array([np.cos(turn), np.sin(turn), 0]) * (line(level) - .01) + [0, 0, level]))
    for level in (cone, *rows[1:-1]):
        kit.turned(STEEL, [(level - .018, line(level) - .03), (level - .018, line(level) + .012), (level + .018, line(level) + .012),
                           (level + .018, line(level) - .03)], (0, 0, 0), up, 32)
    rim, lid = line(top), z[5]
    kit.turned(WHITE, [(top - .02, rim - .03), (top, rim), (top + .4 * (lid - top), rim - .015), (lid, r[5] * .92), (lid, .12)], (0, 0, 0), up, 32)
    kit.turned(DARK, [(lid - .01, .13), (lid + .03, .13), (lid + .04, .10), (lid + .04, 0)], (0, 0, 0), up, 20)
    return moved(kit, np.eye(3), [centre[0], centre[1], points[:, 2].min()])


def beacon(seed, mesh):
    points = mesh['points']
    centre, half = (points.min(0) + points.max(0)) / 2, np.ptp(points[:, 2]) / 2
    kit = Kit(seed)
    turn = np.linspace(-np.pi / 2, np.pi / 2, 13)
    kit.turned(GLOBE, np.stack([np.sin(turn) * half, np.cos(turn) * half], 1), centre, (0, 0, 1), 20, .5)
    kit.turned(STEEL, [(-half - .52, .020), (-half - .02, .020), (-half - .02, .045), (-half + .03, .055), (-half + .03, .03)], centre, (0, 0, 1), 16)
    for level in (-.42, -.22):
        kit.turned(DARK, [(level - .02, .02), (level - .02, .034), (level + .02, .034), (level + .02, .02)], centre, (0, 0, 1), 14)
    return kit


def windows(seed, mesh):
    """The long lit windows below the roof. Each tile of the original's
    picture is one window with two panes behind thin blinds."""
    kit = Kit(seed)
    flat = unit(meshwork.face_normals(mesh['points'], mesh['faces']))
    for way in np.unique(flat.round(2), axis=0):
        faces = mesh['faces'][(flat @ unit(way)) > .99]
        start, along, up, out, low, high = frame_of(mesh['points'], mesh['uv'], faces)
        x, y = unit(along), unit(up - unit(along) * (up @ unit(along)))
        square = np.cross(x, y)
        # The picture may be mirrored, so take the side that the faces show.
        turn = np.stack([x, y, square if square @ out > 0 else -square], 1)
        wide, tall = np.linalg.norm(along), np.linalg.norm(up) * (high[1] - low[1])
        own = Kit(seed + len(kit.parts))
        for tile in range(int(round(low[0])), int(round(high[0]))):
            a, b = tile * wide, (tile + 1) * wide
            for p, q in ((a + .10, (a + b) / 2 - .025), ((a + b) / 2 + .025, b - .10)):
                pane = np.array([[(p, .08, .012), (q, .08, .012)], [(p, tall - .08, .012), (q, tall - .08, .012)]])
                own.grid(PANE, pane, np.tile([0., 0, 1], (2, 2, 1)), np.array([[(0, 0), (1, 0)], [(0, 1), (1, 1)]]))
                for z in np.linspace(.08, tall - .08, 9)[1:-1]:
                    own.block(STEEL, (p, z - .008, .03), (q, z + .008, .055), .003)
            own.block(DARK, (a - .10, .07, 0), (a + .10, tall - .07, .085), .012)
            own.block(STEEL, ((a + b) / 2 - .025, .08, 0), ((a + b) / 2 + .025, tall - .08, .070), .006)
        for foot, head in ((0, .08), (tall - .08, tall)):
            own.block(DARK, (low[0] * wide, foot, 0), (high[0] * wide, head, .095), .012)
        kit.merge(moved(own, turn, start + up * low[1]))
    return kit


def ours(mesh):
    """Whether this module rebuilds a mesh."""
    if mesh['texture'] in (WINDOW, BULB):
        return True
    return mesh['texture'] == TRIM and (len(mesh['faces']) == 144 and mesh['uv'][:, 1].max() < .3 and np.ptp(mesh['points'][:, 2]) > 2
                                        or len(mesh['faces']) == 16 and np.ptp(mesh['points'][:, :2], 0).max() < .2)


def fittings(room, meshes, walls, place):
    """The surfaces and cuts of one room. `meshes` and `walls` are in the
    area's own coordinates."""
    surfaces, cuts = [], {}
    for number, mesh in enumerate(sorted(filter(ours, meshes), key=lambda mesh: mesh['node'])):
        cuts[mesh['node']] = len(mesh['faces'])
        seed = 700 + number
        if mesh['texture'] == TRIM and len(mesh['faces']) == 16:
            continue    # `beacon` builds the mast as well.
        build = {WINDOW: windows, BULB: beacon}.get(mesh['texture'], chimney)
        kit = build(seed, mesh)
        sources = [mesh] if mesh['lightmap'] and mesh['texture'] == TRIM else [
            w for w in walls if (np.abs(w['points'].mean(0) - mesh['points'].mean(0))[:2] < 40).all()]
        for surface in kit.surfaces(LIT):
            surface.update({key: np.asarray(surface[key]) for key in ('positions', 'normals', 'uv', 'indices')})
            parts = [surface] if 'glow' in surface else dantooine_halls.relight(surface, sources)
            surfaces += [part | dict(positions=part['positions'] - place) for part in parts]
    return surfaces, cuts
