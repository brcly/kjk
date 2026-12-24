"""End walls, deep ribs and ceiling panels of m02af_01a.

Everything here uses the entry door's frame: +X is depth towards the beds and
+Y runs from the door to the windows. The four low niches keep the outlines of
the original `mesh563`, `mesh565` and `mesh581` to `mesh584`. The dark panels
follow the upright rails, taper and vents of `lts_pwall04`, like the pillar.
"""

from math import ceil, hypot

from mathutils import Vector

from blender_bunk import mesh_object
from blender_headwall import Section
from blender_hideout_panels import SAMPLE, bar, panel
from hideout_bays import COTS, STRIPS

FACE, BACK = .758, .417        # The entry wall and the back of its niches.
END, END_BACK = 13.751, 14.092  # The window wall and the back of its niches.


def smooth(points, steps=7):
    """A curve through four points that leaves level and arrives upright."""
    out = [points[0]]
    ax = points[1][0]-points[0][0]
    az = points[-2][1]-points[-1][1]
    ends = [(points[0][0]-ax, points[0][1]), *points, (points[-1][0], points[-1][1]-az)]
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        for i in range(1, steps+1):
            t = i/steps
            out.append(tuple(.5*(2*q+(r-p)*t+(2*p-5*q+4*r-s)*t*t+(3*q-p-3*r+s)*t**3)
                             for p, q, r, s in zip(a, b, c, d)))
    return out


def splay(parent, inner, outer, place, depth):
    """Ruled returns between the back of a niche and the face of the wall.

    Both loops run foot, upright, head and curve, upright. The corners stay
    crisp and the curve shades smoothly."""
    n = len(inner)
    centre = Vector(place(sum(x for x, _ in inner)/n, 1.6, depth))
    for start, stop in [(0, 1), (1, 2), (2, n-1), (n-1, n)]:
        points, faces, uv, run = [], [], [], 0
        columns = []
        for k in range(start, stop):
            a, b = (inner[k], outer[k]), (inner[(k+1) % n], outer[(k+1) % n])
            m = ceil(max(hypot(b[i][0]-a[i][0], b[i][1]-a[i][1]) for i in (0, 1))/SAMPLE)
            columns += [[tuple(p+(q-p)*i/m for p, q in zip(a[j], b[j])) for j in (0, 1)]
                        for i in range(m)]
        columns.append([inner[stop % n], outer[stop % n]])
        for c, (low, high) in enumerate(columns):
            if c:
                run += hypot(low[0]-columns[c-1][0][0], low[1]-columns[c-1][0][1])
            for j in range(4):
                t = j/3
                points.append(place(low[0]+(high[0]-low[0])*t, low[1]+(high[1]-low[1])*t, depth*t))
                uv.append((run, .55*t))
                if c and j:
                    i = len(points)-1
                    faces.append((i-5, i-4, i, i-1))
        a, b, c = (Vector(points[i]) for i in faces[len(faces)//2][:3])
        if (b-a).cross(c-a).dot(centre-a) < 0:
            faces = [f[::-1] for f in faces]
        mesh_object('Splay', points, faces, uv, ['rs_celadon'], parent)


def sheet(parent, slot, outline, place, out):
    """The plain wall behind the panels, seen through their seams."""
    points = [place(x, z, out) for x, z in outline]
    a, b, c = (Vector(p) for p in points[:3])
    if (b-a).cross(c-a).dot(Vector(place(0, 0, 1))-Vector(place(0, 0, 0))) < 0:
        points, outline = points[::-1], outline[::-1]
    mesh_object('Backing', points, [tuple(range(len(points)))], outline, ['rs_'+slot], parent)


def niche(parent, side, inside, outside, curves, place, flip):
    """`inside` and `outside` give the straight edge of the back and the face."""
    curve_in, curve_out = map(smooth, curves)
    inner = [(curve_in[-1][0], .75), (inside, .75), (inside, 2.625), *curve_in]
    outer = [(curve_out[-1][0], .225), (outside, .225), (outside, 2.925), *curve_out]
    deep = abs(END_BACK-END)

    def at(x, z, out):
        return place(side*x, z, out)
    splay(parent, inner, outer, at, deep)
    sheet(parent, 'join', inner, at, .001)
    # Counterclockwise in x and z. The band between the two sheets closes
    # towards the middle, like the throat on the original wall sheets.
    left, right = inside, curve_in[-1][0]
    mid, half = (left+right)/2, (right-left)/2
    a, b = mid-.42*half, mid+.42*half
    c, d = mid-.19*half, mid+.19*half
    throat = [(b, 1.20), (d, 1.42), (c, 1.42), (a, 1.20)]
    panel(parent, 'Niche foot', 'limewash',
          [(left, .75), (right, .75), (right, 1.20), *throat, (left, 1.20)], at, .020)
    panel(parent, 'Niche sheet', 'limewash',
          [(left, 1.20), *throat[::-1], (right, 1.20), *curve_in[::-1], (left, 2.625)], at, .013)
    turn = -1 if flip else 1
    for x, z, w, rows in [(.70, 1.09, .34, (.75, 1.20)), (-.72, 1.32, .28, (1.20, 1.42)),
                          (-.66, 2.28, .20, (1.42, 2.175))]:
        bar(parent, 'join', mid+turn*x*half, z, w*half, .020, at, .026 if z < 1.2 else .019, rows)


def end_walls(parent):
    s = Section(parent, 'Sun block')
    # The sun also stands behind the seating side. It reached the edges of the
    # ribs through the hollow behind the curved plaster. The blocks touch the
    # backs of the ribs, because even a narrow gap lets a spot of sun through.
    for depth, a, b in [(-7.995, .55, 3.70), (-9.995, 3.50, 10.55), (-7.995, 10.30, 13.85)]:
        s.box('Cove block', 'ribcoat', depth, (a+b)/2, 5.6, .05, b-a, 11.2, 0)
    # Low sun also came in above the ceiling panels and lit their seams. The
    # lines were one pixel tall, and they flickered.
    s.box('Ceiling block', 'ribcoat', 0, 7.25, 11.03, 14.6, 13.7, .22, 0)
    for side in (-1, 1):
        # The low sun stands behind the window wall. Close the space behind
        # both niches and the open joint where the last rib meets the wall.
        s.box('Niche block', 'ribcoat', side*6.50, 14.18, 1.55, 2.15, .10, 3.1, 0)
        s.box('Joint block', 'ribcoat', side*7.46, 13.93, 1.55, .40, .34, 3.1, 0)
        def entry(x, z, out):
            return x, BACK+out, z

        def window(x, z, out):
            return x, END_BACK-out, z

        def face(x, z, out):
            return side*x, FACE+out, z
        niche(parent, side, 5.001, 4.550,
              ([(6.417, 2.625), (6.688, 2.55), (6.868, 2.40), (6.958, 2.175)],
               [(6.507, 2.925), (6.839, 2.795), (7.199, 2.496), (7.319, 2.25)]), entry, side < 0)
        niche(parent, side, 5.860, 5.409,
              ([(6.327, 2.625), (6.598, 2.55), (6.778, 2.40), (6.868, 2.175)],
               [(6.417, 2.925), (6.749, 2.795), (7.109, 2.496), (7.229, 2.25)]), window, side > 0)
        # The flat piece between the door casing and the niche.
        sheet(parent, 'join', [(2.55, .225), (4.55, .225), (4.55, 2.925), (2.55, 2.925)], face, 0)
        # One quiet sheet, closed towards the middle like the tall fields.
        # Level seams from edge to edge look like drawers here.
        l, r, mid, half = 2.690, 4.55, 3.62, .93
        a, b, c, d = mid-.40*half, mid+.40*half, mid-.17*half, mid+.17*half
        low, high, waist, neck = .235, 2.93, 1.02, 1.42
        panel(parent, 'Lower sheet', 'celadon',
              [(l, low), (r, low), (r, waist), (b, waist), (d, neck), (c, neck), (a, waist),
               (l, waist)], face, .024)
        panel(parent, 'Wedge', 'celadon', [(c, neck), (d, neck), (r, high), (l, high)], face, .010)
        panel(parent, 'Wing', 'celadon', [(b, waist), (r, waist), (r, high), (d, neck)], face, .017)
        panel(parent, 'Wing', 'celadon', [(l, waist), (a, waist), (c, neck), (l, high)], face, .017)
        for i in range(4):
            bar(parent, 'join', mid, 1.92+.21*i, .16+.02*i, .024, face, .016, (neck, high))


def dark_field(parent, x0, x1, low, place, *, flip=False):
    """Tall dark sheeting: two upright rails, a taper and a heavy joint."""
    mid, half = (x0+x1)/2, (x1-x0)/2
    rail = min(.30, .16*half+.06)
    a, b = x0+rail, x1-rail
    n = .22*(b-a)/2
    joints = [low, 6.11, 8.70, 10.86]
    for z0, z1 in zip(joints, joints[1:]):
        for l, r in ((x0, a), (b, x1)):
            panel(parent, 'Rail', 'ribcoat', [(l, z0), (r, z0), (r, z1), (l, z1)], place, .040)
    neck = low+.42
    panel(parent, 'Taper', 'ribcoat', [(mid-n, neck), (mid+n, neck), (b, 6.11), (a, 6.11)],
          place, .010)
    panel(parent, 'Wings', 'ribcoat', [(a, low), (b, low), (b, 6.11), (mid+n, neck),
                                        (mid-n, neck), (a, 6.11)], place, .024)
    for z0, z1 in zip(joints[1:], joints[2:]):
        panel(parent, 'Sheet', 'ribcoat', [(a, z0), (b, z0), (b, z1), (a, z1)], place, .018)
    # A bank of vents above the joint and two stamped bars, never mirrored.
    turn = -1 if flip else 1
    wide = b-a
    for i in range(5):
        bar(parent, 'join', mid, 6.66+.22*i, .40*wide, .030, place, .024, (6.11, 8.70))
    for x, z, w, rows in [(.24, 8.32, .34, (6.11, 8.70)), (.30, 8.05, .20, (6.11, 8.70)),
                          (-.22, 9.35, .36, (8.70, 10.86))]:
        bar(parent, 'join', mid+turn*x*wide, z, w*wide, .026, place, .024, rows)


def ribs(parent):
    for side in (-1, 1):
        def entry(x, z, out):
            return side*x, .760+out, z
        dark_field(parent, 2.290, 5.395, 2.95, entry, flip=side < 0)
        stops = STRIPS if side < 0 else COTS
        # The two broad cheeks where the wall steps back 2 m. One faces the
        # windows and the other faces the door.
        for wall, way in ((stops[2], 1), (stops[5], -1)):
            def cheek(x, z, out):
                return side*x, wall+way*out, z
            dark_field(parent, 5.390, 7.405, 3.13, cheek, flip=way < 0)
            # Below, a cot stands against the cheek on the sleeping side.
            # Everything stays above its head and clear of the coved front.
            for name, end, z0, z1, front in [('Dado', 9.36, .82, 2.02, .009),
                                             ('Head', 8.86, 2.02, 2.58, .013)]:
                panel(parent, name, 'ribcoat',
                      [(7.42, z0), (end, z0), (end, z1), (7.42, z1)], cheek, front)
            for i in range(3):
                bar(parent, 'join', 8.42, 2.12+.16*i, .52, .028, cheek, .019, (2.02, 2.58))
            bar(parent, 'join', 7.80, 1.82, .36, .024, cheek, .015, (.82, 2.02))


def ceiling_panels(parent):
    """A dropped border around a pale centre, where the original is brightest."""
    def place(x, y, out):
        return x, y, 10.906-out

    def add(name, outline, front):
        panel(parent, name, 'skimming', outline, place, front)
    x0, x1, y0, y1, u0, u1 = 3.55, 5.26, 2.75, 11.75, .98, 13.53
    border = .115
    add('Border', [(-x1, u0), (x1, u0), (x0, y0), (-x0, y0)], border)
    add('Border', [(-x0, y1), (x0, y1), (x1, u1), (-x1, u1)], border)
    middle = 7.017
    for side in (-1, 1):
        def ring(points):
            points = [(side*x, y) for x, y in points]
            return points if side > 0 else points[::-1]
        add('Border', ring([(x0, y0), (x1, u0), (x1, middle), (x0, middle)]), border)
        add('Border', ring([(x0, middle), (x1, middle), (x1, u1), (x0, y1)]), border)
        # The two deep bays on each side carry a shallower sheet.
        for a, b in ((4.10, middle), (middle, 10.10)):
            add('Wing', ring([(5.56, a), (7.18, a), (7.18, b), (5.56, b)]), .050)
        # The centre plate is a long octagon held between two half frames.
        add('Field', ring([(0, y0), (x0, y0), (x0, y1), (0, y1), (0, 10.35), (1.15, 10.35),
                           (2.10, 9.25), (2.10, 5.25), (1.15, 4.15), (0, 4.15)]), .022)
    add('Centre', [(-1.15, 4.15), (1.15, 4.15), (2.10, 5.25), (2.10, 9.25),
                   (1.15, 10.35), (-1.15, 10.35), (-2.10, 9.25), (-2.10, 5.25)], .044)


ASSEMBLIES = [('EndWalls', end_walls), ('Ribs', ribs), ('CeilingPanels', ceiling_panels)]
