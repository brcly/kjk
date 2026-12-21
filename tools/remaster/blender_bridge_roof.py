"""Bridge overhead fittings. Measurements are in the K1 room's local metres."""

import sys
from math import atan, cos, degrees, sin, tau
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_republic import library
from bridge_roof import CHART_X, LAMPS, SPARS, bearing_curve


def circle(x, y, radius):
    return [(x + radius * cos(i * tau / 20), y + radius * sin(i * tau / 20))
            for i in range(20)]


def bezel(s, x, y, z, outer, inner, height, metal):
    s.rim('Collar', metal, circle(x, y, outer), circle(x, y, inner),
          z, z + height, .003, horizontal=True)


def cover(s, x, y, z, width, length, paint):
    """Shallow removable face, shadow joint and two opposed release tabs."""
    s.box('Joint', 'iron', x, y, z, width, length, .024, .004)
    s.box('Pressed sheet', paint, x, y, z - .012, width - .022, length - .022, .025, .007)
    for side in (-1, 1):
        s.box('Catch', 'alloy', x, y + side * (length / 2 - .046), z - .026,
              .078, .018, .01, .002)


def chart_light(s, y):
    """Turn a continuous housing and seat two concentric panes in its lower lip."""
    def turn(name, metal, section, segments=40):
        n = len(section)
        vertices = [(CHART_X+r*cos(i*tau/segments), y+r*sin(i*tau/segments), z)
                    for i in range(segments) for r, z in section]
        faces = []
        for i in range(segments):
            a, b = i*n, (i+1) % segments*n
            for j in range(n):
                k = (j+1) % n
                faces.append((a+j, a+k, b+k, b+j))
        part = s.solid(name, metal, vertices, faces, 0)
        for edge in part.data.edges:
            a, b = edge.vertices
            edge.use_edge_sharp = a//n != b//n
        for face in part.data.polygons:
            face.use_smooth = True

    turn('Baffle', 'iron', [(.115, 3.106), (.125, 3.106), (.125, 3.445),
                            (.16, 3.445), (.165, 3.451), (.165, 3.532), (.115, 3.532)])
    for i in range(6):
        z = 3.139 + i*.051
        turn('Cooling fin', 'belt', [(.124, z), (.142, z), (.145, z+.004),
                                     (.145, z+.018), (.124, z+.019)], 24)
    turn('Lamp case', 'plate', [(.119, 2.859), (.154, 2.859), (.154, 3.071),
                                (.148, 3.081), (.145, 3.122), (.119, 3.122)])
    for z in (2.98, 3.115):
        turn('Shell joint', 'iron', [(.141, z), (.155, z), (.155, z+.007), (.141, z+.007)])
    # The old decagonal faces share meshes with the glass and door lights.
    # The lower rim turns under the old face, including its outside corners.
    turn('Lock ring', 'wine', [(.121, 2.795), (.138, 2.795), (.157, 2.852),
                               (.157, 2.862), (.15, 2.866), (.121, 2.866)])
    turn('Lens seal', 'cove', [(.119, 2.797), (.124, 2.797), (.124, 2.814), (.119, 2.814)])
    turn('Outer glass', 'white', [(.079, 2.799), (.119, 2.799), (.119, 2.815), (.079, 2.815)])
    turn('Focus ring', 'cove', [(.073, 2.8), (.079, 2.8), (.079, 2.817), (.073, 2.817)])
    disk = [(CHART_X+.073*cos(i*tau/40), y+.073*sin(i*tau/40), z)
            for z in (2.805, 2.821) for i in range(40)]
    faces = [(i, (i+1)%40, 40+(i+1)%40, i+40) for i in range(40)]
    s.solid('Inner glass', 'white', disk, faces+[tuple(range(40)), tuple(range(40, 80))], 0)


def chart(parent):
    s = Section(parent, 'Chart gallery')
    for y in LAMPS:
        chart_light(s, y)
    # Leave the support sockets and the fourth lamp's cross-brace clear.
    for a, b in ((-7.108, -6.91), (-6.707, -5.81), (-5.597, -3.424), (-3.204, -2.317),
                 (-2.097, -1.899), (-1.537, -.29)):
        s.box('Lamp rail', 'arch', CHART_X, (a+b)*.5, 3.518, .56, b-a, .036, .006)
    for x in (-2.064, -1.578, 1.714, 2.2):
        # Shared object543 runs through one deep box. Expose the two
        # short lengths between housings, with glands seated at the ends.
        for a, b in ((-6.282, -5.81), (-4.54, -3.79)):
            pipe = s.profile('Duct', 'plate', circle(x, 3.984, .13), a, b, 0)
            for face in pipe.data.polygons:
                face.use_smooth = abs(face.normal.y) < .01
            for u in (a+.055, b-.055):
                s.profile('Socket', 'iron', circle(x, 3.984, .143), u-.024, u+.024, .003)
                s.profile('Band', 'rim', circle(x, 3.984, .145), u-.006, u+.006, 0)
    for side in (-1, 1):
        x = CHART_X + side * .593
        s.box('Rolled edge', 'wine', x, -3.85, 3.511, .073, 6.78, .056, .009)
        for y, length in ((-6.19, 2.02), (-4.399, 1.53), (-2.57, 2.07), (-.99, 1.03)):
            cover(s, x - side * .174, y, 3.524, .25, length, 'arch')
    gallery_cases(s)


def gallery_case(s, xl, xr, aft, fore, z, hinge):
    """Pressed underside with a sunken inspection panel and captive pull."""
    x, y = (xl+xr)/2, (aft+fore)/2
    w, d = xr-xl-.032, fore-aft-.032
    # The pull is in the fixed surround. Reverse the cover on the next bay.
    hand = 1 if x < 0 else -1
    u, v = x-hand*w*.14, y+hinge*d*.218
    a, b = w*.44, d*.435

    def outline(cx, cy, width, length):
        return [(cx+i*width/2, cy+j*length/2)
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    # Keep the original casting as the backing. Only the exposed edge
    # and the rebate around the lid need a return to it.
    s.rim('Folded flange', 'belt', outline(x, y, w, d),
          outline(x, y, w-.054, d-.054), z-.023, z+.004, 0, horizontal=True)
    s.rim('Lid seat', 'belt', outline(u, v, a+.024, b+.024),
          outline(u, v, a-.04, b-.04), z-.024, z+.003, 0, horizontal=True)
    paint = 'bone' if abs(x) > 5 else 'hull'
    s.rim('Pressed casing', paint, outline(x, y, w-.026, d-.026),
          outline(u, v, a, b), z-.044, z-.014, .006, horizontal=True)
    s.box('Access lid', paint, u, v, z-.024, a-.016, b-.016, .023, .004)
    s.box('Release', 'alloy', u, v-hinge*(b/2-.037), z-.037, .091, .024, .012, .003)
    for j in (-1, 1):
        s.box('Latch recess', 'iron', x, y-hinge*d*.084+j*.024, z-.044,
              .19, .021, .008, .002)
    s.box('Cross latch', 'plate', x-hand*.071, y-hinge*d*.084, z-.049,
          .023, .084, .009, .002)
    # Short, staggered witness lines run into the free edge, clear of
    # the access lid. The larger castings have a second narrow knockout.
    if w > 1.2:
        for i in (-1, 1):
            s.box('Edge seam', 'belt', x+hand*w*(.265+i*.082), y-hinge*(d*.354-.008),
                  z-.044, .008, d*.292-.044, .004, 0)
        s.box('End seam', 'belt', x+hand*w*.265, y-hinge*(d*.208+.014),
              z-.044, .164*w-.008, .008, .004, 0)
    s.box('Split', 'alloy', x-hand*(w*.343-.009), y-hinge*d*.144,
          z-.044, w*.314-.022, .007, .004, 0)


def gallery_cases(s):
    # Horizontal faces of objects 171 and 687, ordered aft to fore, from
    # the lamp aisle out to the hull. The inner banks are asymmetric.
    rows = (
        (-10.112, -8.869, 3.627, -2.604, -.977, 1.246, 2.873),
        (-8.307, -6.281, 3.797, -2.604, -.977, .863, 3.036),
        (-5.836, -4.528, 3.627, -2.404, -1.162, 1.288, 2.786),
        (-3.792, -1.65, 3.797, -2.604, -.977, .863, 2.49),
        (-10.112, -8.539, 3.797, -4.726, -2.835, 3.069, 4.959),
        (-8.337, -6.79, 3.797, -4.762, -3.319, 3.806, 5.249),
        (-6.05, -4.023, 3.797, -4.726, -2.835, 3.132, 5.022),
        (-3.451, -1.981, 3.627, -4.726, -2.835, 3.115, 5.006),
    )
    for i, (a, b, z, l0, l1, r0, r1) in enumerate(rows):
        for x0, x1 in ((l0, l1), (r0, r1)):
            gallery_case(s, x0, x1, a, b, z, (-1)**i)

    # The outboard covers are mirrored about the room centre, including
    # the narrower row visible behind the transparent chart screens.
    outer = (
        (-6.686, -4.957, -10.112, -8.539, 3.797),
        (-6.469, -5.082, -8.363, -6.594, 3.627),
        (-6.469, -5.082, -6.05, -4.023, 3.797),
        (-6.686, -4.957, -3.792, -1.65, 3.797),
        (-8.517, -7.295, -10.118, -8.533, 3.797),
        (-8.407, -7.295, -8.313, -6.275, 3.797),
        (-8.322, -7.429, -5.768, -3.967, 3.627),
        (-8.413, -7.446, -3.518, -1.65, 3.797),
        (-9.282, -8.626, -8.082, -6.275, 3.627),
        (-9.282, -8.626, -6.056, -4.018, 3.797),
        (-9.282, -8.626, -3.486, -1.65, 3.627),
    )
    for i, (x0, x1, a, b, z) in enumerate(outer):
        for lo, hi in ((x0, x1), (.4872-x1, .4872-x0)):
            gallery_case(s, lo, hi, a, b, z, (-1)**i)


def long_rib(s, x, path):
    """Sweep one folded section. Keep sharp folds across the rib and smooth bends along it."""
    section = [(-.117, None), (-.117, .002), (-.122, -.005), (-.122, -.027),
               (-.115, -.033), (-.105, -.033), (-.105, -.027),
               (.105, -.027), (.105, -.033), (.115, -.033), (.122, -.027),
               (.122, -.005), (.117, .002), (.117, None)]
    n = len(section)
    points = [(x+u, y, z+dz if dz is not None else 4.148)
              for y, z in path for u, dz in section]
    faces = [(a+j, a+(j+1)%n, a+(j+1)%n+n, a+j+n)
             for a in range(0, len(points)-n, n) for j in range(n)]
    faces.extend((tuple(range(n)), tuple(range(len(points)-n, len(points)))))
    mesh = s.solid('Folded rib', 'arch', points, faces, 0).data
    for metal in ('bandcoat', 'alloy'):
        mesh.materials.append(bpy.data.materials['rs_'+metal])
    for i, face in enumerate(mesh.polygons[:-2]):
        edge = i % n
        face.material_index = 1 if edge == 6 else 2 if 3 <= edge <= 9 else 0
        face.use_smooth = True
    for edge in mesh.edges:
        a, b = edge.vertices
        edge.use_edge_sharp = a//n != b//n or a//n in (1, len(path)-2)


def crossing(parent):
    s = Section(parent, 'Transverse frame')
    # At either end the flange finishes inside the curved bearing.
    # The pole on the aft side lands in the bar. Its partner lands
    # beyond the bar, higher up on the raked ceiling.
    for y in (6.77, 7.94):
        s.box('Flange', 'wine', .244, y, 3.69, 8.45, .081, .067, .008)
    for side in (-1, 1):
        for offset, width in ((.532, 1.017), (1.595, .662), (2.611, .789), (3.606, .61)):
            x = .244 + side * offset
            for y in (7.083, 7.625):
                cover(s, x, y, 3.711, width, .507, 'arch')
        # Sample just the knees. Keep the five-metre span straight.
        bend = bearing_curve([(-.398, 3.4), (-.246, 3.4), (-.085, 3.624),
                              (.138, 3.777), (.421, 3.838), (.586, 3.838)])
        for offset in (1.12, 2.072, 3.15, 4.274):
            x = .244 + side * offset
            path = [(-1.526, 3.714), (-1.232, 3.4), *bend,
                    *((6.319-y, z) for y, z in reversed(bend))]
            if offset < 4:
                path.extend([(7.551, 3.4), (7.845, 3.714)])
            else:
                path.append((6.75, 3.4))
            long_rib(s, x, path)
    for x, y, z in SPARS:
        bezel(s, x, y, z - .062, .061, .033, .08, 'iron')
        bezel(s, x, y, z - .08, .049, .032, .024, 'alloy')


def flange(s, path, center, width, paint, *, across=False):
    """Extend the underside of a structural web, keeping the original bends."""
    outline = [(a, z - .028) for a, z in path] + [(a, z + .011) for a, z in reversed(path)]
    s.profile('Web return', paint, outline, center - width / 2, center + width / 2,
              .005, across=across)


def pipe_row(s, x, start, stop, z, step, radius, count):
    for i in range(count):
        cx = x + (i - (count - 1) / 2) * step
        # Narrow secondary lines leave a dark channel between runs.
        r = radius * (.57 if i % 2 == 0 and count == 3 else 1)
        metal = 'shear' if count == 3 and i == 1 else 'plate'
        s.profile('Line', metal, circle(cx, z, r), start, stop, .002)
        if stop - start > 2.5:
            for y in (start + .185, start + 1.17, (start + stop) / 2, stop - 1.17, stop - .185):
                s.profile('Sleeve', 'alloy', circle(cx, z, r + .006),
                          y - .014, y + .014, .003)
    # Dark tray behind the lines. The end clamps close into both walls.
    s.box('Tray', 'seal', x, (start + stop) / 2, z + .018,
          step * count, stop - start, .026, .003)
    for y in (start + .027, stop - .027):
        s.box('Keeper', 'plate', x, y, z - radius, step * count, .04, .027, .003)
        for side in (-1, 1):
            s.box('Anchor', 'iron', x + side * (step * count / 2 - .008), y,
                  z - radius / 2, .016, .04, radius + .035, .003)


def wings(parent):
    s = Section(parent, 'Wing bays')
    # Object170 also closed the four walls between the header shelf
    # and the higher ceiling, plus the three sides of the chart beam.
    def perimeter(d):
        return [(.244+side*(width+d), y+sign*d)
                for side, width, y, sign in ((-1, 6.716, -.251, -1), (1, 6.716, -.251, -1),
                                             (1, 5.306, 6.553, 1), (-1, 5.306, 6.553, 1))]

    s.rim('Header wall', 'belt', perimeter(.043), perimeter(-.009),
          3.696, 4.149, .003, horizontal=True)
    s.rim('Lower fold', 'rim', perimeter(.012), perimeter(-.021),
          3.708, 3.733, .003, horizontal=True)
    s.box('Beam core', 'arch', -.111, .735, 3.919, 1.283, 2.337, .459, .007)
    # Leave the centre clear up to the end of the hanging chart beam.
    for i, (a, b) in enumerate(((1.914, 3.137), (3.157, 4.836), (4.856, 6.521))):
        for side in (-1, 1):
            leaf(s, .244+side*.487, (a+b)/2, 4.092, .952, b-a,
                 'hull', hand=side, split=i != 1)
    for side in (-1, 1):
        for y in (.952, 3.042, 5.126):
            overhead_vent(s, .244 + side*4.897, y, wing=True)
        for i, (a, b) in enumerate(((-.219, .394), (.425, 2.484),
                                     (2.516, 4.576), (4.608, 6.529))):
            pipe_row(s, .244 + side*2.597, a, b, 4.096, .162, .049, 5)
            for offset, width in ((1.597, .688), (3.71, .863)):
                leaf(s, .244+side*offset, (a+b)/2, 4.092, width, b-a,
                     'pearl', hand=side, split=i == 2 and offset > 3)

        # The outboard skin tapers to the angled hull above the headers.
        root = .244 + side*4.39
        for a, b in ((-.23, .15), (.416, 2.24), (2.51, 4.33), (4.603, 6.52)):
            points = [(root + side*(2.26-.207*y)*u, y, z)
                      for u in (0, 1) for y, z in ((a, 4.106), (b, 4.106),
                                                   (b, 4.14), (a, 4.14))]
            s.solid('Lining', 'hull', points,
                    [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
                     (2, 3, 7, 6), (3, 0, 4, 7)], .004)
        for y in (.283, 2.375, 4.466):
            span = 2.22-.207*y
            path = [(root+side*u, z) for u, z in
                    ((0, 3.884), (span-.39, 3.884), (span-.2, 3.854), (span, 3.709))]
            flange(s, bearing_curve(path), y, .251, 'pearl')
    for obj in s.parts.objects:
        bevel = obj.modifiers.get('Rolled edge')
        if bevel and bevel.width < .009:
            bevel.segments = 1

def leaf(s, x, y, z, width, length, paint, *, hand=1, split=True):
    """Closed perimeter, rebated lid and offset access plate. z is the visible plane."""
    # The clipped corners seat the cover inside the outer casting. Make the
    # shadow line with a gap above the dark backing, including the short ends.
    w, d = width/2, length/2

    def loop(gap):
        a, b = w-gap, d-gap
        r = .024
        return [(x+u, y+v) for u, v in ((-a+r, -b), (a-r, -b), (a, -b+r),
                                        (a, b-r), (a-r, b), (-a+r, b),
                                        (-a, b-r), (-a, -b+r))]

    s.box('Lid bed', 'iron', x, y, z+.032, width, length, .035, .005)
    s.rim('Rolled border', paint, loop(0), loop(.024), z+.019, z, .003, horizontal=True)
    s.box('Inset leaf', paint, x, y, z+.016, width-.061, length-.061, .023, .008)
    if split:
        # Mirror the small step in the panel drawing across the centre rail.
        # The side access cover overlaps the long seam, clear of the latch.
        cx, cy = x+hand*w*.36, y-d*.19
        s.box('Inspection joint', 'belt', cx, cy, z+.003, w*.79, d*.98, .006, .002)
        s.box('Inspection plate', paint, cx, cy, z-.001, w*.79-.013, d*.98-.013, .009, .003)
        s.box('Hinge setback', 'belt', x-hand*w*.6, y+d*.21, z+.004,
              .009, d*1.12, .006, 0)
    for sign in (-1, 1):
        s.box('Release', 'alloy', x-hand*w*.30, y+sign*(d-.059), z+.003,
              .045, .013, .009, .002)


def curved_duct(s, x, start, stop):
    # The original burgundy jackets wrap over the silver runs. Carry the
    # edges back to the roof rather than leaving the casing open at the top.
    def arc(r):
        return [(x+r*cos(i*tau/64), -.012-(r+.035)*sin(i*tau/64)) for i in range(33)]

    def jacket(name, paint, r, a, b):
        profile = arc(r) + arc(r-.022)[::-1]
        obj = s.profile(name, paint, profile, a, b, 0)
        for face in obj.data.polygons:
            face.use_smooth = abs(face.normal.y) < .1
        # Lay the enamel along the curve. A projected texture changes
        # direction abruptly on the two shoulders.
        mesh = obj.data
        for loop in mesh.loops:
            k = loop.vertex_index % len(profile)
            u = min(k, len(profile)-1-k)
            mesh.uv_layers.active.data[loop.index].uv = (
                x+u*r*tau/64, a if loop.vertex_index < len(profile) else b)

    jacket('Formed duct', 'wine', .301, start, stop)
    for y in (start+.037, stop-.037):
        jacket('Ferrule', 'bandcoat', .308, y-.017, y+.017)
    # End wall closes the annulus where the lines enter the casing.
    y = stop-.009 if start < 1 else start+.009
    s.profile('Tube sheet', 'iron', arc(.297), y-.008, y+.008, 0)


def overhead_vent(s, x, y, *, wing=False):
    """A single cast face, with two long recessed slots in the shared pressing."""
    # The same twin pressing on a larger, deeper housing amidships.
    scale = 1.29 if wing else 1
    base = 3.649 if wing else -.324
    top = 4.141 if wing else -.018
    s.box('Outlet duct', 'belt', x, y, (top+base)*.5, .612*scale, .635*scale, top-base, .017)
    s.box('Recess', 'seal', x, y, base, .576*scale, .602*scale, .029, .009)
    for side in (-1, 1):
        # The inside edges meet at the centreline. Round only the two
        # exposed corners of each half and line both throats in metal.
        def contour(a, b, r, side=side):
            return [(x+side*scale*(.129+offset+cos(i*tau/32)*r), y+scale*(dy+sin(i*tau/32)*r))
                    for j, (offset, dy) in enumerate(((a-r, b-r), (-a+r, b-r),
                                                      (-a+r, -b+r), (a-r, -b+r)))
                    for i in range(8*j, 8*j+9, 2)]
        outer = contour(.129, .275, .063)
        outer = [(x if abs(u-x)<.074 else u, v) for u, v in outer]
        s.rim('Outlet casting', 'hull' if wing else 'pearl', outer, contour(.055, .219, .033),
              base-.006, base-.033, .002, horizontal=True)
        s.rim('Beaded edge', 'alloy', contour(.054, .218, .032),
              contour(.039, .204, .026), base-.008, base-.027, .002, horizontal=True)


def slotted_bay(s, x, start, stop, count):
    """Bridge the dark void with webs. Leave paired openings either side."""
    y, length = (start+stop)/2, stop-start
    s.box('Duct floor', 'seal', x, y, -.014, .58, length, .036, 0)
    s.box('Cover spine', 'kick', x, y, -.064, .234, length, .091, .006)
    for side in (-1, 1):
        s.box('Slot edge', 'liner', x+side*.271, y, -.064, .053, length, .09, .004)
    pitch = (length-.04)/count
    for i in range(count+1):
        s.box('Slotted return', 'kick', x, start+.02+pitch*i, -.067,
              .496, .04, .078, .002)


def hose_pair(s, x):
    """Turn two continuous sheathed lines out of the deckhead into the junction box."""
    # object175 shares unrelated machinery with the four old hose cores.
    # Follow the bend and enclose each one up to the lip of its gland.
    for dx in (-.119, .119):
        points, faces = [], []
        path = [(4.526, -.008, 0), (4.526, -.035, 0)]
        for j in range(1, 13):
            theta = j*tau/48
            path.append((4.62-.094*cos(theta), -.035-.094*sin(theta), theta))
        path.append((4.818, -.129, tau/4))
        for y, z, theta in path:
            k = len(points)
            for i in range(16):
                a = i*tau/16
                points.append((x+dx+.048*cos(a), y+.048*sin(a)*cos(theta),
                               z+.048*sin(a)*sin(theta)))
                if k:
                    u, v = k+i, k+(i+1)%16
                    faces.append((u-16, v-16, v, u))
        faces.extend((tuple(range(16)), tuple(range(k, k+16))))
        obj = s.solid('Hose elbow', 'iron', points, faces, 0)
        for face in list(obj.data.polygons)[:-2]:
            face.use_smooth = True
        for y in (4.659, 4.755):
            s.profile('Swage', 'rim', circle(x+dx, -.129, .052), y, y+.017, .002)
        bezel(s, x+dx, 4.526, -.061, .069, .049, .024, 'alloy')


def side_bay(s, root, side, index):
    """Carry the narrowing roof skins to the inside of each window header."""
    y0 = .04 if not index else 1.219+(index-1)*1.195
    y1 = .964+index*1.195 if index < 7 else 9.50

    def edge(y):
        return root + side*(2.002-.2066*y)

    outline = [(y0, -.038), (y1, -.038), (y1, .006), (y0, .006)]
    points = [(edge(y) if outer else root-side*.01, y, z)
              for outer in (False, True) for y, z in outline]
    s.solid('Tapered lining', 'liner', points,
            [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
             (2, 3, 7, 6), (3, 0, 4, 7)], .005)
    # Leave the full footprint of each projecting outlet free.
    span = abs(edge(y1)-root) - (.75 if index in (1, 3, 4) else 0)
    if span > .35:
        width = min(.66, span-.12)
        leaf(s, edge(y1)-side*(.057+width/2), (y0+y1)*.5, -.084,
             width, y1-y0-.06, 'pearl', hand=side, split=False)


def spine(s):
    # The two raised centre cases have different lengths. Keep the step at
    # the forward end of the starboard cover and the paired hose couplings.
    for x, hand in ((-.158, -1), (.633, 1)):
        for lo, hi in ((.48, 1.212), (2.368, 3.586), (5.81, 6.27), (7.97, 8.689)):
            leaf(s, x, (lo+hi)/2, -.048, .686, hi-lo, 'pearl', hand=hand, split=False)
        for lo, hi, z in ((1.31, 2.267, -.302), (3.713, 5.565 if hand < 0 else 4.821, -.299),
                          (7.32, 7.824, -.309)):
            s.box('Cover skirt', 'belt', x, (lo+hi)/2, z/2, .61, hi-lo, -z-.042, .011)
            leaf(s, x, (lo+hi)/2, z, .592, hi-lo-.01, 'pearl', hand=hand, split=hi-lo>.85)
        if hand > 0:
            leaf(s, x, 5.249, -.053, .672, .763, 'pearl', hand=hand, split=False)
        # Return the plain pair of notches on the plate before the display.
        s.box('Monitor access', 'pearl', x, 6.65, -.027, .695, .52, .064, .005)
        s.box('Monitor slot', 'belt', x+hand*.198, 6.627, -.06, .024, .437, .008, .002)
        # The sloping live face rises through the roof at y=6.978.
        # Neither the edge frame nor the skirt may cross this opening.
        for side in (-1, 1):
            s.box('Display return', 'iron', x+side*.312, 7.129, -.132, .046, .323, .272, .006)
        s.box('Display sill', 'rim', x, 7.295, -.273, .636, .042, .039, .004)
    for x in (-.916, 1.378):
        s.box('Hose drawer', 'belt', x, 5.236, -.139, .497, .805, .267, .013)
        leaf(s, x, 5.236, -.291, .478, .787, 'kick', split=False)
        s.box('Hose backplate', 'pearl', x, 4.233, -.017, .57, 1.14, .048, .005)
        hose_pair(s, x)
        for dx in (-.119, .119):
            s.box('Hose socket', 'iron', x+dx, 4.815, -.093, .134, .043, .159, .009)
    for y in (1.267, 2.325, 3.628, 5.761, 6.349, 7.925, 8.78):
        # Cross ties between the rails, with an actual vertical return.
        for a, b in ((-1.255, -.62), (-.492, .18), (.305, .974), (1.1, 1.65)):
            s.box('Tie', 'alloy', (a+b)*.5, y, -.091, b-a, .085, .181, .004)


def forward(parent):
    # Forward crown drops 275 mm over 9.56 m. The black bays, the rails
    # and both console-side returns share the rake. The panes stay level.
    s = Section(parent, 'Forward services', (0, 8.15, 4.196), -degrees(atan(.02875)))
    for x in (-2.722, -2.049, -1.321, -.556, .242, 1.037, 1.71, 2.439, 3.203):
        path = [(0, -.49), (.13, -.309), (.285, -.23), (.612, -.175),
                (8.973, -.175), (9.28, -.222), (9.424, -.299), (9.554, -.49)]
        if x == .242:
            # The forward riser passes through this rail.
            path = [(.48, -.192), *path[3:]]
        flange(s, path, x, .089, 'pearl', across=True)
    for x in (-.916, 1.378):
        for start, stop, count in ((6.405, 7.865, 7), (7.979, 8.68, 3), (8.845, 9.372, 2)):
            slotted_bay(s, x, start, stop, count)
        for a, b in ((.19, 1.215), (1.31, 2.265), (2.375, 3.58)):
            pipe_row(s, x, a, b, -.06, .116, .035, 5)
    spine(s)
    for side in (-1, 1):
        x = 3.667 if side > 0 else -3.185
        for y in (1.639, 4.055, 5.26):
            overhead_vent(s, x, y)
        root = 3.252 if side > 0 else -2.765
        for i in range(8):
            side_bay(s, root, side, i)
        # The short knees turn down earlier. Keep a 50 mm foot above
        # the window header even where the horizontal run disappears.
        bends = (
            ((.921, -.175), (1.275, -.206), (1.432, -.259)),
            ((.786, -.175), (1.103, -.211), (1.256, -.271)),
            ((.652, -.175), (.894, -.204), (1.043, -.27)),
            ((.518, -.175), (.704, -.201), (.844, -.278)),
            ((.383, -.175), (.591, -.228)),
            ((.249, -.175), (.32, -.199), (.435, -.305)),
            ((.073, -.199), (.188, -.305)),
        )
        for i, bend in enumerate(bends):
            length = 1.782 - i * .247
            path = [(root + side * u, z) for u, z in (
                (0, -.175), *bend, (length - .05, -.438), (length, -.445))]
            y = 1.093 + 1.195 * i
            curve = bearing_curve(path)
            s.profile('Tapered frame', 'liner',
                      curve+[(curve[-1][0], -.009), (root, -.009)],
                      y-.12, y+.12, .007)
            flange(s, curve, y, .253, 'pearl')
            if i < 6:
                span = bend[0][0]
                if span > .38:
                    for u in (.073, span-.083):
                        s.box('Web joint', 'belt', root+side*u, y, -.203,
                              .009, .168, .008, 0)
                    s.box('Web inset', 'kick', root+side*span*.5, y, -.204,
                          span-.185, .132, .01, .003)
                for edge in (-.081, .081):
                    s.box('Rolled seam', 'plate', root + side * span * .5, y + edge,
                          -.203, span - .058, .013, .009, .002)
    for x in (-2.385, -1.689, 2.066, 2.834):
        # Only expose the silver pipes in the middle two bays.
        for a, b in ((.018, 2.494), (7.202, 9.533)):
            curved_duct(s, x, a, b)
        pipe_row(s, x, 2.477, 7.224, -.341, .124, .061, 3)

    # Keep the curvature of the actual sections. Spend fewer triangles on
    # tiny bevels and on the hidden side of flat covers high above the deck.
    for obj in s.parts.objects:
        bevel = obj.modifiers.get('Rolled edge')
        if bevel and bevel.width < .009:
            bevel.segments = 1


ASSEMBLIES = [('CommandGallery', chart), ('CommandFrame', crossing),
              ('CommandWings', wings), ('CommandCrown', forward)]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'BridgeRoof.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Supply a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=.235 if name == 'CommandCrown' else .165)
