"""Pressed wall panels for the tall plaster fields of m02af_01a.

The seams follow the hourglass on the original Taris wall sheets
(`lts_bwall02i` and `lts_pwall04`): two lines fall from the upper corners to a
narrow neck, spread to a level band across the wall, and close again below it.
"""

from math import ceil, cos, hypot, pi, sin

from mathutils import Vector

from blender_bunk import mesh_object

GAP = .011      # Half the width of a seam.
EDGE = .008     # Radius of the rolled edge around each panel.
SAMPLE = .22    # Longest side of a face, for the light baked at its corners.


def inset(outline, amount):
    """Move every edge of a counterclockwise outline inwards."""
    points, n = [], len(outline)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = outline[i-1], outline[i], outline[(i+1) % n]
        ux, uy, vx, vy = bx-ax, by-ay, cx-bx, cy-by
        lu, lv = hypot(ux, uy), hypot(vx, vy)
        ux, uy, vx, vy = ux/lu, uy/lu, vx/lv, vy/lv
        cross = ux*vy-uy*vx
        if abs(cross) < 1e-6:
            points.append((bx-uy*amount, by+ux*amount))
            continue
        # Where the two shifted edges meet.
        t = amount*((vx-ux)*vx + (vy-uy)*vy)/cross
        points.append((bx-uy*amount-ux*t, by+ux*amount-uy*t))
    return points


def spans(outline, z, below):
    """Where an outline is filled just above or just below z, left to right."""
    z += -2e-5 if below else 2e-5
    hits = []
    for (ax, az), (bx, bz) in zip(outline, outline[1:]+outline[:1]):
        if (az < z) != (bz < z):
            hits.append(ax+(bx-ax)*(z-az)/(bz-az))
    hits.sort()
    return list(zip(hits[::2], hits[1::2]))


def panel(parent, name, slot, outline, place, front, back=-.004, sample=SAMPLE, gap=GAP):
    """One raised panel. `place(x, z, out)` maps it onto the wall."""
    outline = inset(outline, gap)
    points, faces, uv = [], [], []

    def quad(corners):
        k = len(points)
        for x, z, out in corners:
            points.append(place(x, z, out))
            uv.append((x, z))
        faces.append((k, k+1, k+2, k+3))

    rings = [(outline, back)]
    for i in range(4):
        a = i*pi/6
        rings.append((inset(outline, EDGE*(1-cos(a))), front-EDGE*(1-sin(a))))
    # Each strip of the rolled edge shares its corners along the section only,
    # so that the edge shades smoothly and the face stays flat.
    for e in range(len(outline)):
        f = (e+1) % len(outline)
        n = ceil(hypot(outline[f][0]-outline[e][0], outline[f][1]-outline[e][1])/sample)
        k = len(points)
        for ring, out in rings:
            (ax, az), (bx, bz) = ring[e], ring[f]
            for i in range(n+1):
                x, z = ax+(bx-ax)*i/n, az+(bz-az)*i/n
                points.append(place(x, z, out))
                uv.append((x, z))
        for j in range(len(rings)-1):
            for i in range(n):
                a = k+j*(n+1)+i
                faces.append((a, a+1, a+n+2, a+n+1))
    face = rings[-1][0]
    levels = sorted({round(z, 5) for _, z in face})
    for z0, z1 in zip(levels, levels[1:]):
        if z1-z0 < 1e-4:
            continue
        for (l0, r0), (l1, r1) in zip(spans(face, z0, False), spans(face, z1, True), strict=True):
            n, m = ceil(max(r0-l0, r1-l1)/sample), ceil((z1-z0)/sample)

            def at(i, j):
                left, right = l0+(l1-l0)*j/m, r0+(r1-r0)*j/m
                return left+(right-left)*i/n, z0+(z1-z0)*j/m, front
            for j in range(m):
                for i in range(n):
                    quad((at(i, j), at(i+1, j), at(i+1, j+1), at(i, j+1)))
    # Turn every face towards the room, whichever way `place` runs.
    a, b, c = (Vector(points[i]) for i in faces[-1][:3])
    out = Vector(place(0, 0, 1))-Vector(place(0, 0, 0))
    if (b-a).cross(c-a).dot(out) < 0:
        faces = [f[::-1] for f in faces]
    return mesh_object(name, points, faces, uv, ['rs_'+slot], parent)


def bar(parent, slot, x, z, w, h, place, front, rows, *, sample=SAMPLE, gap=GAP):
    # A bar over a row of light samples leaves a dark smudge around it.
    # `rows` is the part of the wall it stands on. Move it between two rows.
    # `sample` and `gap` must match the panel behind it.
    low, high = rows[0]+gap+EDGE, rows[1]-gap-EDGE
    count = ceil((high-low)/sample)
    z = low+(int((z-low)/(high-low)*count)+.5)*(high-low)/count
    outline = [(x-w/2, z-h/2), (x+w/2, z-h/2), (x+w/2, z+h/2), (x-w/2, z+h/2)]
    outline = inset(outline, -GAP)
    panel(parent, 'Stamped bar', slot, outline, place, front, front-.012)


def field(parent, slot, half, low, high, band, neck, place, *, courses=(), flip=False):
    """Fill one tall field. `band` is the level strip between the two throats.

    `neck` gives the heights of the lower and the upper throat, and the foot
    of the plain sheets above the pattern.
    """
    s1, s2 = band
    n0, n1, top = neck
    n, m = .17*half, .40*half
    parts = [
        # The tall wedge sits deepest, as on the pillar beside it.
        ('Wedge', .012, [(-n, n1), (n, n1), (half, top), (-half, top)]),
        ('Right wing', .024, [(m, s2), (half, s2), (half, top), (n, n1)]),
        ('Left wing', .024, [(-half, s2), (-m, s2), (-n, n1), (-half, top)]),
        ('Belt', .034, [(-half, s1), (-m, s1), (-n, n0), (n, n0), (m, s1), (half, s1),
                        (half, s2), (m, s2), (n, n1), (-n, n1), (-m, s2), (-half, s2)]),
        ('Foot', .024, [(-half, low), (half, low), (half, s1), (m, s1), (n, n0),
                        (-n, n0), (-m, s1), (-half, s1)]),
    ]
    stops = [top, *courses, high]
    parts += [('Sheet', .020, [(-half, a), (half, a), (half, b), (-half, b)])
              for a, b in zip(stops, stops[1:])]
    for name, front, outline in parts:
        panel(parent, name, slot, outline, place, front)
    # Small stampings, placed as on the original sheets. They are not
    # symmetrical, and every second field is turned around.
    side = -1 if flip else 1
    for i in range(5):
        bar(parent, 'join', 0, n1+.30+.21*i, .10*half+.02*i, .030, place, .019, (n1, top))
    upper, lower = (s2, n1), (n0, s1)
    for x, z, w, rows in [(.70, s2+.15, .30, upper), (.76, s2+.36, .18, upper),
                          (.74, s1-.12, .34, lower), (-.70, s1-.34, .28, lower)]:
        bar(parent, 'join', side*x*half, z, w*half, .024, place, .030, rows)
