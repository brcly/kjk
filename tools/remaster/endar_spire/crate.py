"""The supply crates of the transfer station, after the ones of the original: a grey frame round a sunken olive panel with dark red plates, slats on the bulging ends and three red stripes on the top.

Lengths are metres. A crate stands along X. Its middle is the zero.
"""
import numpy as np

from trims import block

PALE, OLIVE, RED, BROWN, IRON, PILL = 'rs_cratepale', 'rs_crateolive', 'rs_cratered', 'rs_cratebrown', 'h2_iron', 'h2_alloy'
PLACES = [(-3.6207, -2.4220), (-3.6207, -1.3821), (-3.6207, 3.6092), (3.7249, 2.7116), (3.7249, 3.2175), (3.7249, 4.5625)]
MIDDLE = -.9334                         # The height of a crate's middle in the room.
SIDE, EDGE, TOP = .3235, .154, .3404    # Half the height of a face, half the width of an end, and the height of the top.


def face_half(z):
    """Half the length of the long faces at a height. The crate is longest in the middle."""
    return np.interp(abs(z), [0, SIDE], [.444, .388])


def end_at(z):
    """How far the ends stand out at a height."""
    return np.interp(abs(z), [0, SIDE], [.4605, .4045])


def sheet(texture, points, way):
    """A surface from rows of points, with soft normals. `way` is roughly the direction that it faces."""
    points = np.asarray(points, float)
    rows, cols = points.shape[:2]
    n = (np.arange(rows - 1)[:, None] * cols + np.arange(cols - 1)).reshape(-1, 1)
    faces = np.concatenate([n + [0, 1, cols + 1], n + [0, cols + 1, cols]])
    flat = points.reshape(-1, 3)
    turn = np.cross(flat[faces[:, 1]] - flat[faces[:, 0]], flat[faces[:, 2]] - flat[faces[:, 0]])
    faces, turn = faces[np.linalg.norm(turn, axis=1) > 1e-10], turn[np.linalg.norm(turn, axis=1) > 1e-10]
    if turn.sum(0) @ np.asarray(way, float) < 0:
        faces, turn = faces[:, ::-1], -turn
    normals = np.zeros(flat.shape)
    for k in range(3):
        np.add.at(normals, faces[:, k], turn)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    return dict(texture=texture, lightmap=True, positions=flat, normals=normals, uv=np.delete(flat, abs(turn.sum(0)).argmax(), 1), indices=faces)


def band(texture, line, place, deep, high, turn):
    """The narrow wall along the edge of a plate. It has a hard edge wherever the line turns by more than 25 degrees.

    `turn` is 1 if the outside lies to the right of the line and -1 if it lies to the left.
    """
    line = np.asarray(line, float)
    line = line[np.r_[True, np.linalg.norm(np.diff(line, axis=0), axis=1) > 1e-5]]
    step = np.diff(line, axis=0)
    angle = np.unwrap(np.arctan2(step[:, 1], step[:, 0]))
    cuts = np.r_[0, np.flatnonzero(abs(np.diff(angle)) > .44) + 1, len(step)]
    out = []
    for a, b in zip(cuts, cuts[1:]):
        run = line[a:b + 1]
        across = turn * np.array([run[-1, 1] - run[0, 1], run[0, 0] - run[-1, 0]])
        out.append(sheet(texture, [[place(u, z, deep) for u, z in run], [place(u, z, high) for u, z in run]], place(across[0], across[1], 0) - place(0, 0, 0)))
    return out


def long_face(way):
    """One of the two long faces, with its frame, its panel, the red plates, the latches and the five slots."""
    place = lambda x, z, deep: np.array([x, way * (.170 - deep), z])
    normal = (0, way, 0)
    loop = lambda inset: [(x * (face_half(z) - inset), z * (1 - inset / SIDE)) for x, z in ((-1, -SIDE), (1, -SIDE), (1, 0), (1, SIDE), (-1, SIDE), (-1, 0), (-1, -SIDE))]
    rings = [[place(x, z, deep) for x, z in loop(inset)] for inset, deep in ((0, 0), (.026, 0), (.032, .008))]
    out = [sheet(PALE, [rings[0], rings[1]], normal)]
    out += [sheet(PALE, [[a, b], [c, d]], normal) for a, b, c, d in zip(rings[1], rings[1][1:], rings[2], rings[2][1:])]
    z = np.array([-SIDE + .032, 0, SIDE - .032])
    out.append(sheet(OLIVE, [[place(x * (face_half(q) - .032), q, .008) for x in (-1, 1)] for q in z], normal))

    # The red plates. The numbers are the rows of a drawing with 458 at the top edge and 899 at the bottom edge.
    height = lambda row: SIDE - (row - 458) * .001468
    rows = np.unique(np.r_[500, 518, 518.01, 537, 537.01, np.linspace(545, 625, 9), 625.01, np.linspace(572, 776, 27), 724.99, np.linspace(725, 805, 9), 814.99, 815, 831.99, 832, 850])
    q = height(rows)
    inner = np.maximum(.112, .218 * np.sqrt(np.maximum(0, 1 - ((q - .0064) / .167) ** 2)))
    far = abs(rows - 675)
    outer = np.where(far > 157, .112 + np.clip(175 - far, 0, 18) / 18 * .065, face_half(q) - .036)
    corner = (far >= 50) & (far <= 137.995)
    outer = np.where(corner, .345 - .102 * (np.clip(far - 50, 0, 88) / 88) ** 1.65, outer)
    for side in (-1, 1):
        out.append(sheet(RED, [[place(side * a, h, .004), place(side * b, h, .004)] for a, b, h in zip(inner, outer, q)], normal))
        out += band(RED, np.stack([side * inner, q], 1), place, .0085, .004, side)
        out += band(RED, np.stack([side * outer, q], 1), place, .0085, .004, -side)

    def box(texture, x0, x1, row0, row1, deep, bevel=.0015):
        low, high = sorted((way * (.170 - .0085), way * (.170 - deep)))
        out.append(block(texture, (x0, low, height(row1)), (x1, high, height(row0)), (1, way), bevel))

    for side in (-1, 1):
        box(IRON, *sorted((side * .050, side * .090)), 505, 555, .005)
        box(PILL, *sorted((side * .060, side * .080)), 512, 548, .001, .003)
    box(BROWN, -.084, .084, 690, 857, .0065)
    for x in (-.084, .084):
        box(PALE, x - .004, x + .004, 688, 858, .003)
    for row in np.linspace(690, 856, 6):
        box(PALE, -.080, .080, row - 4, row + 4, .003)
    for x in (-.30, .30):
        for row in (490, 860):
            box(IRON, x - .010, x + .010, row - 3, row + 3, .0065, .0005)
    return out


def end(way):
    """One of the two ends. Eight slats lie between the two edges, and the dark one in the middle covers the bend."""
    place = lambda y, z, deep: np.array([way * (end_at(z) - deep), y, z])
    normal = (way, 0, 0)
    inside = EDGE - .015
    bend = np.array([-SIDE, 0, SIDE])
    out = [sheet(BROWN, [[place(y, z, .014) for y in (-inside, inside)] for z in bend], normal)]
    for side in (-1, 1):
        out.append(sheet(PALE, [[place(side * y, z, 0) for y in (inside, EDGE)] for z in bend], normal))
        out.append(sheet(PALE, [[place(side * inside, z, deep) for deep in (.014, 0)] for z in bend], (0, -side, 0)))
    height = lambda row: SIDE - row * .001455
    for texture, top, foot in ((PALE, 0, 28), (PALE, 33, 88), (OLIVE, 98, 140), (PALE, 150, 194), (OLIVE, 249, 290), (OLIVE, 300, 345), (PALE, 355, 395), (PALE, 402, 444.5)):
        a, b = height(foot), height(top)
        rows = [(a, .013), (a + .005, 0), (b - .005, 0), (b, .013)]
        for (z0, d0), (z1, d1) in zip(rows, rows[1:]):
            out.append(sheet(texture, [[place(y, z, d) for y in (-inside, inside)] for z, d in ((z0, d0), (z1, d1))], normal))
    return out


def top():
    """The top, one half olive and one half pale, with three red stripes on the pale half."""
    out = []
    flat = lambda texture, x0, x1, y0, y1, z: out.append(sheet(texture, [[(x, y, z) for x in (x0, x1)] for y in (y0, y1)], (0, 0, 1)))
    x, y, deep = .386 - .016, EDGE - .012, TOP - .004
    for side in (-1, 1):                # The edge, which stands 4 mm over the field.
        flat(PALE, *sorted((side * x, side * .386)), -EDGE, EDGE, TOP)
        flat(PALE, -x, x, *sorted((side * y, side * EDGE)), TOP)
        out.append(sheet(PALE, [[(side * x, v, h) for h in (deep, TOP)] for v in (-y, y)], (-side, 0, 0)))
        out.append(sheet(PALE, [[(u, side * y, h) for h in (deep, TOP)] for u in (-x, x)], (0, -side, 0)))
    flat(PALE, -x, 0, -y, y, deep)
    flat(OLIVE, 0, x, -y, y, deep)
    raised = lambda texture, x0, x1, y0, y1, high, bevel: out.append(block(texture, (x0, y0, deep - .002), (x1, y1, deep + high), (2, 1), bevel))
    for low, high in ((.0583, .0837), (-.0163, .0103), (-.0917, -.0650)):
        raised(RED, -.320, -.017, low, high, .002, .0008)
        raised(IRON, -.355, .355, high + .001, high + .005, .0012, .0004)
    for low in (.0200, -.0580):
        raised(IRON, .283, .322, low, low + .029, .002, .0008)
        raised(PILL, .290, .315, low + .008, low + .021, .005, .002)
    return out


def edges():
    """The cut edges between the faces."""
    out = []
    bend = (-SIDE, 0, SIDE)
    for x in (-1, 1):
        for y in (-1, 1):
            out.append(sheet(PALE, [[(x * face_half(z), y * .170, z), (x * end_at(z), y * EDGE, z)] for z in bend], (x, y, 0)))
            for z in (-1, 1):           # The small triangle at each corner.
                out.append(sheet(PALE, [[(x * .388, y * .170, z * SIDE)] * 2, [(x * .386, y * EDGE, z * TOP), (x * .4045, y * EDGE, z * SIDE)]], (x, y, z)))
    for z in (-1, 1):
        for way in (-1, 1):
            out.append(sheet(PALE, [[(x * .388, way * .170, z * SIDE), (x * .386, way * EDGE, z * TOP)] for x in (-1, 1)], (0, way, z)))
            out.append(sheet(PALE, [[(way * .4045, y, z * SIDE), (way * .386, y, z * TOP)] for y in (-EDGE, EDGE)], (way, 0, z)))
    return out


def crates(places=PLACES, by=(0, 0, 0)):
    """All crates of a room. `places` are in the space of the transfer station, and `by` moves them into another room."""
    one = [part for way in (-1, 1) for part in long_face(way) + end(way)] + top() + edges()
    return [part | dict(new=True, positions=part['positions'] + [x, y, MIDDLE] + np.asarray(by, float)) for x, y in places for part in one]


def inside(points):
    """Which of these points lie in one of the crates. The first version had put the last one 31 cm too far to the side."""
    out = np.zeros(len(points), bool)
    for x, y in PLACES + [(3.414, 4.5625)]:
        out |= (abs(points - [x, y, MIDDLE]) < [.475, .183, .347]).all(1)
    return out
