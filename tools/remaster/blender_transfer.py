"""Blender sections for the three recessed equipment bays of K1 04a."""

from math import cos, pi, sin
import bpy
from mathutils import Matrix

from blender_headwall import Section
from blender_passage import outline
from transfer_layout import (
    DECK, HALF_LENS, LENS, PAD_AXIS, PAD_ROWS, PANEL, PLATES_X, PLATES_Y, SOFFIT, TOE, WAIST,
)


# Measured from the room axis, along the inside of the red leg. Both
# the stock white stripe and the opal pocket break at these folds.
LEG = [(TOE, -1.105), (4.551, -.765), (4.742, LENS[0]), (4.901, -.190),
       (4.971, WAIST[0]), (4.971, WAIST[1]), (4.901, LENS[1]),
       (4.742, 1.111), (4.551, 1.360), (TOE, 1.700)]


def strip(s, name, mat, path, a, b, front, back, bevel=.005, *, roof=False, mapped=False):
    """Extrude along Y. Positive offsets always go away from the aisle."""
    vertices = []
    for x, z in path:
        for y, d in ((a, front), (b, front), (b, back), (a, back)):
            vertices.append((x, y, z+d) if roof else (x+d, y, z))
    n = len(vertices)
    faces = [(0, 1, 2, 3), (n-4, n-3, n-2, n-1)]
    for i in range(0, n-4, 4):
        for k in range(4):
            l, r = i+k, i+(k+1)%4
            faces.append((l, r, r+4, l+4))
    obj = s.solid(name, mat, vertices, faces, bevel)
    if mapped:
        # Register a single pressing or a single fluted diffuser to the
        # whole curved part, even where the dominant face normal changes.
        m = obj.data
        axis = 0 if roof else 2
        lo, hi = vertices[0][axis], vertices[-1][axis]
        for loop in m.loops:
            p = vertices[loop.vertex_index]
            u, v = (p[1]-a)/(b-a), (p[axis]-lo)/(hi-lo)
            if roof:
                u, v = v, u
            m.uv_layers.active.data[loop.index].uv = (.01+.98*u, .01+.98*v)
    return obj


def pressing(leg, a, b, path):
    """Fold a shallow field into the same sheet as the surrounding enamel."""
    # The pressed floor is only 4 mm behind the cheek. A second sheet
    # behind it at this distance creates a false dark halo in the AO bake.
    # Carry the original fold stations through the reveal and the field.
    margin = .071
    lip = .009
    columns = (a, a+margin, a+margin+lip, b-margin-lip, b-margin, b)
    rows = [path[0]]
    for i, j in ((0, 1), (-1, -2)):
        x, z = path[i]
        u, v = path[j]
        for t in ((margin, margin+lip) if i == 0 else (margin+lip, margin)):
            f = t / abs(v-z)
            rows.append((x+f*(u-x), z+f*(v-z)))
        if i == 0:
            rows.extend(path[1:-1])
    rows.append(path[-1])
    n = len(columns)
    points = [(x+(.004 if 2 <= r < len(rows)-2 and c in (2, 3) else 0), y, z)
              for r, (x, z) in enumerate(rows) for c, y in enumerate(columns)]
    faces = [(k, k+1, k+n+1, k+n)
             for k in range(len(points)-n) if k%n != n-1]
    # Bridge around the perimeter to a continuous back, without internal
    # faces between the recess and the flat landing.
    for row in range(len(rows)):
        x, z = rows[row]
        k, h = row*n, len(points)
        points.extend(((x+.058, a, z), (x+.058, b, z)))
        if row:
            faces.extend(((h-2, h-1, h+1, h), (k-n, k, h, h-2),
                          (k-1, k+n-1, h+1, h-1)))
        if row in (0, len(rows)-1):
            faces.append((*range(k, k+n), h+1, h))
    leg.solid('Pressed cheek', 'enamel', points, faces, 0)
    # Short dark witness marks in the flat margins double as latch indices.
    for y in (a+.119, b-.119):
        x, z = path[0]
        u, v = path[1]
        leg.box('Lock tab', 'frame', x+.039*(u-x)/(v-z), y, z+.039,
                .010, .049, .009, .001)


def pier(leg, side, setback):
    """Finish the two exposed returns between an arch and its deeper bays."""
    def cover(label, mat, row, start, end, inner, outer):
        shape = [(x+d, z) for d, line in ((inner, row), (outer, row[::-1]))
                 for x, z in line]
        a, b = sorted((side*start, side*end))
        obj = leg.profile(label, mat, shape, a, b, .004)
        # Map across the web and along the curve, never through the leg.
        # The ends of each panel meet at the same folds as the waist stripe.
        n = len(row)
        for loop in obj.data.loops:
            j = loop.vertex_index % (2*n)
            k = min(j, 2*n-1-j)
            v = (row[k][1]-row[0][1]) / (row[-1][1]-row[0][1])
            obj.data.uv_layers.active.data[loop.index].uv = (.01 if j < n else .99, .01+.98*v)

    half = PANEL/2
    # Break at the lower lamp sill so a returned foot cannot twist the
    # face of the lining above it.
    # The end return also changes rake at the top of the console.
    # Keep that break in the facing and backing alike. A single ngon
    # across it folds through the ceramic and leaves a dark triangle.
    middle = (LEG[2:4], LEG[3:5]) if setback else (LEG[2:5],)
    for section in (LEG[:3], *middle, LEG[5:]):
        cover('Edge seal', 'belt', section, half-.023, half+.006, .026, 1.124)
        cover('Side lining', 'liner', section, half+.002, half+.019, .035, 1.116)
    cover('Waist return', 'pearl', LEG[4:6], half-.002, half+.018, .035, 1.116)
    # A stepped shoe takes the inclined side down to the flat grating.
    a, b = sorted((side*(half-.038), side*(half+.024)))
    leg.profile('Shoe', 'iron', [(TOE, -1.109), (5.34, -1.109),
                                 (5.34, -1.025), (4.265, -1.025)], a, b, .005)
    leg.box('Foot flange', 'alloy', 4.771, side*(half+.024), -1.082,
            1.094, .014, .025, .003)


def transfer_deck(parent, *, pads=True):
    """Continuous pressed steel below two interrupted rows of rubber pads."""
    s = Section(parent, 'Load deck')
    length = PLATES_Y[-1] - PLATES_Y[0]
    s.box('Backing', 'seal', PAD_AXIS, (PLATES_Y[0]+PLATES_Y[-1])/2, DECK-.071,
          12.23, length, .090, .002)
    # object2366 drops into the two corners opposite the hatch openings.
    # Keep the full perimeter of steel. A single sheet spans each well,
    # so neither a plate seam nor half a row of holes crosses the centre.
    last = len(PLATES_Y)-2
    for i, (a, b) in enumerate(zip(PLATES_X, PLATES_X[1:])):
        for j, (c, d) in enumerate(zip(PLATES_Y, PLATES_Y[1:])):
            if (j == 0 and i < 2) or (j == last and i >= 2):
                continue
            s.box('Pressed steel', 'passdeck', (a+b)/2, (c+d)/2, DECK-.024,
                  b-a-.004, d-c-.004, .048, .002)

    for a, b, c, d in ((PLATES_X[0], PLATES_X[2], *PLATES_Y[:2]),
                       (PLATES_X[2], PLATES_X[-1], *PLATES_Y[-2:])):
        x, y = (a+b)/2, (c+d)/2
        width, length = b-a-.086, d-c-.086
        def rectangle(w, h):
            return [(x+u*w/2, y+v*h/2) for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))]

        outer = rectangle(b-a-.004, d-c-.004)
        inner = rectangle(width, length)
        s.rim('Recess', 'passdeck', outer, inner, DECK-.048, DECK, .002, horizontal=True)
        s.box('Drain sheet', 'grate', x, y, DECK-.012, width-.006, length-.006, .021, .002)

    if not pads:
        return
    # The clipped corners have a longer run along the aisle. The 49 mm
    # gutter between the narrow and wide pads reveals the same steel.
    pads = Section(parent, 'Loading pads', rake=90)
    for side in (-1, 1):
        for a, b, dx, dy in ((2.7445, 3.1835, .058, .088), (3.2325, 4.0315, .062, .094)):
            left, right = sorted((PAD_AXIS + side*a, PAD_AXIS + side*b))
            for start, end in PAD_ROWS:
                corners = ((left+dx, start), (right-dx, start),
                           (right, start+dy), (right, end-dy),
                           (right-dx, end), (left+dx, end),
                           (left, end-dy), (left, start+dy))
                pads.profile('Inboard' if a < 3 else 'Outboard', 'loadmat',
                             [(x, -y) for x, y in corners], DECK-.002, DECK+.005, .002)


def transverse(parent, *, forward=False, open_side=False, flat=False):
    """Two legs with deep light wells and a folded, continuous crown."""
    s = Section(parent, 'Transverse beam')
    half = PANEL/2
    crown = 1.67 if flat else 2.125
    if flat:
        # Close the step down from the arched overhead to the entry rib.
        s.profile('Crown return', 'enamel',
                  [(-4.16, 1.67), (4.16, 1.67), (2.08, 2.144), (-2.08, 2.144)],
                  -.858, -.82, .003)
    shape = [(-4.30, 1.67), (-2.08, crown), (2.08, crown), (4.30, 1.67)]
    strip(s, 'Crown web', 'frame', shape, -.824, .824, .067, .422, roof=True)
    for sign in (-1, 1):
        a, b = sorted((sign*.222, sign*(half-.008)))
        strip(s, 'Crown cheek', 'enamel', shape, a, b, -.085, .112, .008, roof=True)
        a, b = sorted((sign*.193, sign*.229))
        strip(s, 'Glazing lip', 'alloy', shape, a, b, -.076, .012, roof=True)
    strip(s, 'Crown pocket', 'iron', shape, -.222, .222, -.019, .105, roof=True)
    for (x, z), (u, h) in zip(shape, shape[1:]):
        strip(s, 'Crown glass', 'guide', [(x, z), (u, h)], -.19, .19,
              -.052, -.014, .004, roof=True, mapped=True)
    for x in (-2.08, 0, 2.08):
        s.box('Glass joint', 'alloy', x, 0, crown-.058, .024, .397, .025, .003)

    for sign in (-1, 1):
        if open_side and sign > 0:
            continue
        leg = Section(parent, 'Rib return')
        if sign < 0:
            leg.frame @= Matrix.Rotation(pi, 4, 'Z')
        # Solid pale returns close the entire 1 m step into each bay.
        # Continue the tangent of the top facet past the beam's cheek.
        # A square end here exposes a wedge at the edge of every bay.
        x0, z0 = LEG[-2]
        x1, z1 = LEG[-1]
        def shoulder(z):
            return (x1 + (x1-x0)*(z-z1)/(z1-z0), z)

        leg.profile('Shoulder return', 'pearl',
                    [shoulder(z1), (5.38, z1), (5.38, 1.734),
                     shoulder(1.976)], -half, half, .004)
        strip(leg, 'Web', 'pearl', LEG, -half, half, .317, 1.207, .008)
        leg.box('Plinth', 'frame', 5.015, 0, -1.193, 1.71, PANEL, .184, .009)
        leg.box('Bearing', 'iron', 4.732, 0, -1.104, 1.153, PANEL-.015, .022, .004)
        for side in (-1, 1):
            pier(leg, side, forward and sign > 0 and side < 0)
            a, b = sorted((side*HALF_LENS, side*half))
            strip(leg, 'Cheek return', 'pearl', LEG, a, b, .039, .351, .006)
            a, b = sorted((side*HALF_LENS, side*(half-.018)))
            strip(leg, 'Waist paint', 'pearl', LEG[4:6], a, b, 0, .058, .005)
            for section in (LEG[:3], LEG[2:5], LEG[5:8], LEG[7:]):
                pressing(leg, a, b, section)
            a, b = sorted((side*.141, side*.172))
            strip(leg, 'Window stop', 'alloy', LEG[2:7], a, b, .199, .269, .004)
            a, b = sorted((side*.037, side*.171))
            strip(leg, 'Sill return', 'pearl', LEG[:3], a, b, .006, .325)
        strip(leg, 'Drain', 'iron', LEG[:3], -.04, .04, .034, .332)
        strip(leg, 'Lamp bed', 'seal', LEG[2:7], -.17, .17, .245, .349)
        strip(leg, 'Opal', 'guide', LEG[2:7], -.144, .144, .220, .255, mapped=True)
        for x, z in (LEG[2], LEG[6]):
            leg.box('Lens seat', 'alloy', x+.145, 0, z, .261, .356, .033, .005)
        strip(leg, 'Upper bridge', 'arch', LEG[6:], -.17, .17, .009, .331)
        strip(leg, 'Splice', 'alloy', LEG[6:], -.028, .028, .003, .018, .002)
        if forward and sign > 0:
            # Return the cheek into the raised tread beyond the fallen
            # soldier's boot. Keep the lamp axis and crown on their datum.
            for obj in leg.parts.objects:
                for vertex in obj.data.vertices:
                    _, y, z = obj.matrix_world @ vertex.co
                    if y < -.6:
                        vertex.co.y += .153 * min(1, max(0, (-.19-z)/.326))
                obj.data.update()
            # Continue the tread under the setback. The upper plane
            # stays level with the adjacent grating under the boot.
            leg.box('Tread extension', 'grate', 4.74, -half+.082, -1.104,
                    1.104, .183, .014, .003)
            leg.box('Edge extension', 'alloy', 4.17, -half+.082, -1.11,
                    .036, .165, .027, .004)


def stamping(obj, die):
    """Register one of the quarters' nine pressings to the whole sheet."""
    row, col = divmod(die, 3)
    for loop in obj.data.uv_layers.active.data:
        u, v = loop.uv
        loop.uv = ((col+u)/3, (row+v)/3)


def canopy(parent, *, aft=False, inset=0):
    """Carry the two folds of the arch across the full width of the bay."""
    s = Section(parent, 'Ceiling lining')
    path = [(0, SOFFIT), (2.08, SOFFIT), (TOE, 2.125), (5.265-inset, 1.70)]
    for sign in (-1, 1):
        run = [(sign*x, z) for x, z in path]
        strip(s, 'Backing', 'belt', run, -PANEL, PANEL, .042, .125, roof=True)
        for i, (start, end) in enumerate(zip(run, run[1:])):
            for side in (-1, 1):
                y = side*PANEL/2
                skin = strip(s, 'Folded lining', 'crown', [start, end],
                             y-.844, y+.844, 0, .064, .004, roof=True, mapped=True)
                stamping(skin, 3*i + (sign+side) // 2 + 1)
        # Close the otherwise exposed end of the lining above each leg.
        # Stop at the window reveal in the shorter power room bays.
        end = 5.40-inset if inset else 6.27
        strip(s, 'Springing', 'iron', [(sign*(5.24-inset), 1.70), (sign*end, 1.70)],
              -PANEL, PANEL, .008, .148, roof=True)
        # Between the blue-grey shoulders and the beam the roof drops
        # 425 mm. The return must also close the outer triangular section.
        for side in (-1, 1):
            a, b = sorted((side*(PANEL-.009), side*(PANEL+.016)))
            # The entrance bulkhead stays pale. All other faces turn
            # down into the red transverse beam, including its shoulders.
            finish = 'pearl' if aft and side < 0 else 'enamel'
            strip(s, 'Beam lining', finish, run[:3], a, b, -.419, .052, roof=True)
            s.profile('Fold return', finish,
                      [(sign*TOE, 1.70), (sign*(5.29-inset), 1.70), (sign*TOE, 2.148)],
                      a, b, .003)


def register(s, width, height):
    """A recessed, two-row service panel. Its local +Y points into the room."""
    s.rim('Retainer', 'pearl', outline(width+.048, height+.048, .012),
          outline(width-.012, height-.012, .009), -.046, -.002, 0)
    s.box('Gasket', 'seal', 0, -.032, 0, width, .017, height, .003)
    # The end registers are wide and narrow. Keep the switches the same
    # size and extend the dark scale instead of stretching every fitting.
    half = width/2-.019
    pitch = (height-.046)/2
    for side in (-1, 1):
        z = side*pitch/2
        s.box('Legend', 'legend', 0, -.020, z, half*2, .012, pitch-.008, .003)
        for i in range(3):
            s.box('Scale', 'seal', -.8*half, -.012, z+(i-1)*.048, .35*half, .005, .029, 0)
            s.box('Division', 'pearl', -.86*half+i*.035, -.009, z+.047, .011, .003, .012, 0)
        x = (.73 if side > 0 else .21)*half
        s.box('Indicator well', 'seal', x, -.012, z, .112, .005, pitch-.038, .002)
        for i, mat in enumerate(('led', 'iron', 'lamp')):
            s.box('Tell-tale', mat, x+(i-1)*.031, -.007, z-.033, .019, .006, .020, 0)
        s.box('Divider', 'alloy', x, -.008, z+.028, .078, .004, .009, 0)
    s.box('Bus', 'seal', 0, -.012, pitch/2-.038, 1.10*half, .005, .077, .002)
    for i in range(7):
        s.box('Index', 'pearl', (i-3)*half*.142, -.008, pitch/2-.04, .031, .004, .008, 0)
    for i in range(3):
        s.box('Slot', 'seal', -.30*half, -.012, pitch/2+.018+i*.024, .46*half, .005, .014, 0)
        s.box('Fuse', 'rim', .256*half+i*.036, -.009, pitch/2+.038, .022, .01, .062, .002)
    for start, count, mat in ((-.5, 5, 'pearl'), (.52, 3, 'iron')):
        for i in range(count):
            x = start*half+i*.061
            s.box('Keyway', 'belt', x, -.012, -pitch/2, .049, .005, .123, 0)
            s.box('Key', mat, x, -.007, -pitch/2, .037, .009, .099, .002)


def overhead(parent, *, panel=False, wedge=False):
    """One housing. The folded version presents its register to the aisle."""
    s = Section(parent, 'Service cassette')
    half = .904
    if wedge:
        # Set the front facet from the endpoints of the inclined lip.
        # The reverse bank uses this same fitting turned through 180°.
        s.profile('Hood', 'hull', [(-.711, SOFFIT+.01), (-.711, 2.295),
                                   (-.636, 2.23), (.412, 2.039),
                                   (.522, 2.071), (.715, SOFFIT+.01)],
                  -half, half, .012, across=True)
        top = Section(parent, 'Inclined cover', (0, -.112, 2.115), -100.33)
        skin = top.box('Lower skin', 'crown', 0, -.023, 0, 1.663, .046, 1.067,
                       .009, artwork=True)
        stamping(skin, 4)
        register(Section(parent, 'End panel', (0, .643, 2.31), -21.55), 1.74, .438)
    else:
        top = Section(parent, 'Underside', (0, 0, 2.21), -90)
        top.box('Casing', 'hull', 0, -.223, 0, 2*half, .254, 1.422, .017)
        # Form a chamfer around the whole cover and recess the instrument
        # behind the cut edge. No overlapping white faces at the rebate.
        loops = [outline(w, h, .022, 0, z) for w, h, z in
                 [(1.805, 1.418, 0), (1.658, 1.272, 0), (1.161, .537, -.081)]]
        n = len(loops[0])
        points = [(x, d, z) for contour, d in
                  [(loops[0], -.121), (loops[0], -.084), (loops[1], 0), (loops[1], -.121)]
                  for x, z in contour]
        faces = []
        for row in range(4):
            a, b = row*n, ((row+1)%4)*n
            for i in range(n):
                j = (i+1)%n
                faces.append((a+i, a+j, b+j, b+i))
        top.solid('Bevel', 'hull', points, faces, .003)
        if panel:
            cover = top.rim('Rebated lid', 'crown', loops[1], loops[2], -.101, 0, .002)
            for loop in cover.data.loops:
                p = cover.data.vertices[loop.vertex_index].co
                x, _, z = top.frame.inverted() @ cover.matrix_world @ p
                cover.data.uv_layers.active.data[loop.index].uv = (.5-x/1.69, .5+z/1.30)
            register(Section(parent, 'Flush panel', (0, -.081, 2.21), -90), 1.106, .482)
            stamping(cover, 1)
        else:
            cover = top.profile('Lid', 'crown', loops[1], -.098, 0, .003, artwork=True)
            stamping(cover, 6)
    for sign in (-1, 1):
        for side in (-1, 1):
            top.box('Captive catch', 'alloy', sign*.702, .001, side*.437,
                    .112, .007, .036, .002)
            top.box('Notch', 'iron', sign*.702, .005, side*.437, .082, .003, .009, 0)


def porthole(s, centre, *, surround='arch'):
    """Roll the reveal and seals into the hull, leaving the original glass live.

    The clear width follows the six panes on object1849. Sample the vertical
    edges too, so the glancing highlight turns continuously up each jamb.
    """
    def loop(w, h, r, depth):
        points = []
        for i, (u, v) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(9):
                angle = i*pi/2 + j*pi/16
                points.append((u*(w/2-r)+r*cos(angle), v*(h/2-r)+r*sin(angle)))
            if i in (1, 3):
                for j in range(1, 24):
                    points.append((u*w/2, v*(h/2-r)*(1-2*j/24)))
        result = []
        for y, z in points:
            dz = z+(1.7-WAIST[1])/2
            x = 6.077 - .168*dz - .41*dz*dz
            result.append((x+depth, centre+y, WAIST[1]+dz))
        return result

    def mould(name, material, outer, inner, front, back):
        points = []
        for shape, depth in ((outer, front), (inner, front), (inner, back), (outer, back)):
            points.extend(loop(*shape, depth))
        n = len(points)//4
        faces = []
        for i in range(4):
            a, b = i*n, (i+1)%4*n
            for j in range(n):
                k = (j+1)%n
                faces.append((a+j, a+k, b+k, b+j))
        s.solid(name, material, points, faces, .002)

    aperture = (1.466, 1.031, .123)
    mould('Window liner', surround, (PANEL, 1.7-WAIST[1], .003), (1.54, 1.11, .16), 0, .073)
    mould('Frame', 'iron', (1.567, 1.137, .174), (1.498, 1.068, .138), -.017, .121)
    mould('Glass stop', 'pearl', (1.515, 1.085, .145), aperture, .017, .051)
    mould('Compression seal', 'seal', (1.491, 1.056, .135), aperture, .046, .169)


def wall(parent, *, blank=False, shell_only=False, glazed=False):
    """A two-panel bay facing -X. The aft pair has plain lower liners."""
    s = Section(parent, 'Inset shell')
    upper = [(x+1.105, z) for x, z in LEG[5:]]
    lower = [(x+1.123, z) for x, z in LEG[:5]]
    if glazed:
        strip(s, 'Shell', 'belt', lower+upper[:1], -PANEL, PANEL, .042, .201)
        s.box('Window ledge', 'iron', 6.177, 0, WAIST[1]+.011, .219, PANEL*2, .028, .004)
    else:
        strip(s, 'Shell', 'belt', lower+upper, -PANEL, PANEL, .042, .201)
        strip(s, 'Shadow band', 'seal', upper[-2:], -PANEL, PANEL, -.013, .067)
    strip(s, 'Lower rail', 'arch', lower[-2:], -PANEL, PANEL, -.018, .082)
    for sign in (-1, 1):
        y = sign*PANEL/2
        if glazed:
            porthole(s, y)
        else:
            strip(s, 'Soffit', 'liner', upper[:-1], y-.841, y+.841, 0, .068, .008, mapped=True)
        if blank:
            strip(s, 'Lower cove', 'hull', lower[:-1], y-.842, y+.842, 0, .068, .007)
        for j in (-1, 1):
            mid = y+j*.425
            if blank:
                strip(s, 'Service cover', 'locker', lower[:-1], mid-.396, mid+.396,
                      -.013, .008, .006, mapped=True)
                for index, (x, z) in enumerate(lower[1:3]):
                    s.box('Flute', 'kick', x-.011, mid, z, .048, .407, .037, .006)
                    if index:
                        s.box('Handhold', 'iron', x-.034, mid, z, .012, .171, .025, .003)
            for z in (.218, .378):
                strip(s, 'Opal tube', 'guide', [(6.108, z-.072), (6.108, z+.072)],
                      mid-.409, mid+.409, -.029, .029, .009, mapped=True)
        s.box('Light well', 'cove', 6.149, y, .2975, .071, PANEL, .374, .006)
    for z in WAIST:
        s.box('Retaining rim', 'cove', 6.067, 0, z, .084, PANEL*2, .035, .003)
    s.box('Centre seam', 'cove', 6.085, 0, .298, .071, PANEL*2, .021, .003)
    for i in range(-2, 3):
        s.box('Clamp', 'cove', 6.086, i*.842, .298, .086, .039, .347, .004)
        for z in (.221, .377):
            s.box('Cool joint', 'led', 6.039, i*.842, z, .012, .025, .065, .002)
    if shell_only:
        return
    # Continue the raised steel deck all the way into the return.
    s.box('Curb', 'frame', 4.727, 0, -1.194, 1.134, PANEL*2, .18, .006)
    if blank and glazed:
        # Solid tread and plinth under the security terminal (object1627).
        s.box('Sill', 'oxide', 4.448, 0, -1.104, .522, PANEL*2-.022, .014, .003)
        for x in (4.256, 4.435, 4.614):
            s.box('Grip', 'seal', x, 0, -1.097, .035, PANEL*2-.062, .005, .002)
        s.box('Plinth', 'hull', 5, 0, -1.104, .58, PANEL*2-.022, .014, .003)
    else:
        s.box('Grate', 'grate', 4.739, 0, -1.104, 1.104, PANEL*2-.022, .014, .003)
    s.box('Nosing', 'alloy', 4.17, 0, -1.11, .036, 2*PANEL, .027, .004)
    if not blank:
        consoles(parent)


def controls(panel, centre, mirror):
    """A wide readout and two upright switch strips, read from the tread."""
    # The two end instruments have opposite orientations. Keep the
    # indicators at the lower left and upper right ends of the bank.
    if not centre:
        panel.frame @= Matrix.Rotation((-1 if mirror else 1)*pi/2, 4, 'Y')
    b = panel.box
    b('Porcelain', 'legend', 0, .153, 0, .674, .012, .319, .003)
    # The status strip and the manual row are separate assemblies.
    b('Register', 'seal', 0, .161, .076, .642, .006, .118, .002)
    for x in (.231, .154, -.162):
        b('Stop', 'alloy', x, .165, .076, .009, .005, .116, 0)
    for i in range(2):
        x = .262+i*.036
        b('Pilot', 'lamp', x, .167, .084, .019, .007, .053, .002)
        b('Mask', 'iron', x, .172, .084, .021, .004, .009, 0)
        b('Repeater', 'white', .177+.033*i, .166, .109, .013, .004, .015, 0)
        b('Slide', 'rim', .094, .169, .054+i*.048, .079, .013, .023, .002)
    for i in range(3):
        b('Notch', 'pearl', -.232, .166, .04+i*.034, .126, .004, .009, 0)
        b('Scale', 'seal', -.213, .161, -.026-i*.043, .192, .007, .03, .001)
        b('Tick', 'alloy', -.056+i*.029, .162, -.103, .012, .007, .046, 0)
    for i in range(5):
        x = .046+i*.052
        b('Rebate', 'belt', x, .161, -.066, .042, .005, .118, .002)
        b('Breaker', 'pearl', x, .172, -.066, .033, .021, .099, .004)
        if i in (1, 2):
            b('Witness', 'lamp', x, .184, -.045, .029, .004, .021, 0)


def consoles(parent):
    """The three faceplates sit in tapered wine-coloured housings."""
    s = Section(parent, 'Instrument plenum')
    s.profile('Pedestal', 'iron', [(5.307, -1.113), (5.37, -1.024), (5.99, -.149),
                                  (6.144, -.149), (6.144, -1.113)], -PANEL, PANEL)
    s.box('Lower reveal', 'belt', 5.326, 0, -1.047, .084, 3.34, .103, .006)
    for i in (-1, 0, 1):
        panel = Section(parent, 'Switchboard', (5.657, i*1.16, -.635))
        panel.frame @= Matrix.Rotation(pi/2, 4, 'Z') @ Matrix.Rotation(.65, 4, 'X')
        # The centre facing continues below the readout as a service door.
        # Folding straight toward the readout would remove this entire panel.
        w, h = (.70, .774) if i == 0 else (.379, .701)
        outer = outline(1.048 if i else 1.108, 1.036, .022)
        inner = outline(w+.023, h+.023, .018)
        rings = [(x, depth, z) for row, depth in
                 ((outer, -.072), (outer, .046), (inner, .149), (inner, -.072))
                 for x, z in row]
        n = len(outer)
        faces = []
        for row in range(4):
            a, b = row*n, (row+1)%4*n
            for j in range(n):
                k = (j+1)%n
                faces.append((a+j, a+k, b+k, b+j))
        # Expose metal at the four rolled corners of the actual pressing.
        # Identify the short edges by position on each arc of the outline.
        slope = panel.solid('Slope', 'bakelite', rings, faces, .003)
        slope.data.materials.append(bpy.data.materials['rs_pearl'])
        arc_size = n//4
        for face in slope.data.polygons:
            ids = [k for k in face.vertices if n <= k < 2*n]
            if (len(ids) == 2 and max(face.vertices) >= 2*n
                    and (ids[0]-n)//arc_size == (ids[1]-n)//arc_size):
                face.material_index = 1
        panel.rim('Inset flange', 'alloy', outline(w+.039, h+.039, .014),
                  outline(w-.003, h-.003, .009), .139, .155, .002)
        panel.box('Bed', 'seal', 0, .096, 0, w+.025, .099, h+.025, .004)
        if not i:
            skin = panel.box('Removable cover', 'crown', 0, .149, -.166,
                             .687, .017, .423, .003, artwork=True)
            stamping(skin, 3)
            panel.box('Pull slot', 'belt', 0, .157, -.312, .165, .006, .031, .002)
            panel.box('Pull', 'alloy', 0, .164, -.307, .136, .014, .014, .002)
            panel.frame @= Matrix.Translation((0, 0, .217))
        controls(panel, i == 0, i < 0)
