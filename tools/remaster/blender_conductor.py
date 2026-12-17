"""Republic power conductor. Local +Y faces the aisle on the original placed model."""

from math import cos, pi, sin, tau

from blender_headwall import Section

Y = -0.020
Z = 0.625


def sleeve(s, label, mat, x, z, radius, length, *, horizontal=False, count=24):
    """Turn the shoulders of the ferrule instead of faceting a painted cylinder."""
    bevel = min(radius * .11, length * .20, .006)
    vertices = []
    for d, r in ((-length / 2, radius - bevel), (-length / 2 + bevel, radius),
                 (length / 2 - bevel, radius), (length / 2, radius - bevel)):
        for i in range(count):
            a = tau * i / count
            u, v = r * cos(a), r * sin(a)
            vertices.append((x + d, Y + u, z + v) if horizontal else (x + u, Y + v, z + d))
    faces = [tuple(range(count)), tuple(range(3 * count, 4 * count))]
    for j in range(3):
        for i in range(count):
            a, b = j * count + i, j * count + (i + 1) % count
            faces.append((a, b, b + count, a + count))
    obj = s.solid(label, mat, vertices, faces, 0)
    if count > 12:
        for face in obj.data.polygons:
            # Keep the end caps flat and the machined nuts faceted.
            face.use_smooth = face.loop_total == 4


def elbow(s, side):
    x = side * .51
    s.box('Recessed shoe', 'seal', x, Y, .012, .318, .306, .043, .012)
    s.box('Foot casting', 'iron', x, Y, .044, .301, .298, .042, .012)
    sleeve(s, 'Insulating boot', 'oxide', x, .081, .132, .043, count=12)
    sleeve(s, 'Lock collar', 'rim', x, .108, .123, .024)
    sleeve(s, 'Downpipe', 'iron', x, .298, .093, .373)
    sleeve(s, 'Porcelain jacket', 'hull', x, .28, .107, .317)
    for z, mat, h in ((.149, 'alloy', .015), (.36, 'ruby', .05), (.399, 'ruby', .012),
                      (.445, 'seal', .025), (.468, 'rim', .026)):
        sleeve(s, 'Jacket band', mat, x, z, .113, h)
    s.box('Access cover', 'alloy', x, .086, .25, .107, .029, .125, .011)
    s.box('Inset', 'iron', x, .101, .25, .083, .011, .094, .005)
    for z in (.232, .251, .27):
        s.box('Cooling fin', 'rim', x, .109, z, .065, .01, .006, .001)

    # Tangent to both axes. The two insulating castings stop at the joint nuts.
    points, faces = [], []
    n = 24
    for step in range(13):
        angle = step * pi / 24
        for i in range(n):
            a = tau * i / n
            r = .153 + .107 * cos(a)
            points.append((side * (.357 + r * cos(angle)), Y + .107 * sin(a),
                           Z - .153 + r * sin(angle)))
            if step:
                a0, b0 = step * n + i, step * n + (i + 1) % n
                faces.append((a0 - n, b0 - n, b0, a0))
    faces.extend((tuple(range(n)), tuple(range(12 * n, 13 * n))))
    casting = s.solid('Swept elbow', 'hull', points, faces, 0)
    for face in casting.data.polygons:
        face.use_smooth = face.loop_total == 4
    s.knob('Inspection cap', 'alloy', side * .465, .065, .576, .061, .034)
    s.knob('Cap recess', 'seal', side * .465, .098, .576, .042, .006)
    s.knob('Square drive', 'rim', side * .465, .102, .576, .026, .008, 6)
    sleeve(s, 'Union', 'iron', side * .353, Z, .119, .036, horizontal=True, count=12)


def conductor(parent):
    barrel = Section(parent, 'cylinder109')
    elbow(barrel, 1)
    elbow(Section(parent, 'object130'), -1)
    sleeve(barrel, 'Bus', 'iron', 0, Z, .094, .716, horizontal=True)
    sleeve(barrel, 'Instrument housing', 'alloy', -.154, Z, .112, .373, horizontal=True)
    sleeve(barrel, 'Optic well', 'seal', .193, Z, .102, .297, horizontal=True)
    for x in (.052, .306):
        sleeve(barrel, 'Compression nut', 'rim', x, Z, .118, .029, horizontal=True)
    for i in range(6):
        sleeve(barrel, 'Heat sink', 'alloy', .163 + .021 * i, Z, .111, .011, horizontal=True)
    for i in range(3):
        barrel.box('Witness slit', 'lamp', .109, .081, Z + (i - 1) * .032, .044, .01, .015, .003)
    barrel.box('Front plate', 'iron', -.164, .09, .616, .29, .045, .112, .019)
    for i in range(5):
        barrel.box('Louvre', 'alloy', -.164, .114, .579 + .018 * i, .154, .018, .008, .002)
    for x in (-.28, -.048):
        barrel.bolt(x, .113, .616)

    # Seat the original animated lens pair on the sloped top of the bus.
    # Keep the reveal clear so the blue display can switch off independently.
    lens = Section(barrel.parts, 'Indicator frame', (-.1769, .04645, .74425), 67.5)
    lens.box('Ceramic support', 'iron', 0, -.043, 0, .386, .042, .152, .009)
    for sign in (-1, 1):
        lens.box('Long rail', 'rim', 0, -.008, sign * .068, .388, .037, .021, .003)
        lens.box('Display cheek', 'alloy', sign * .182, -.009, 0, .025, .036, .118, .004)

    for node, x, r in [('object131', -.175, .029), ('object132', .026, .053)]:
        s = Section(parent, node)
        sleeve(s, 'Return', 'iron', x, .293, r, .552, count=16)
        sleeve(s, 'Ferrule', 'rim', x, .06, r + .012, .09, count=12)
        sleeve(s, 'Deck gland', 'seal', x, .019, r + .023, .051)
        sleeve(s, 'Jack', 'alloy', x, .488, r + .014, .103, count=12)
        for z in (.13, .36, .412):
            sleeve(s, 'Insulator', 'hull', x, z, r + .004, .022, count=16)
