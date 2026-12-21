"""Fitted metalwork for the command bridge, in K1 room-local metres."""

import sys
from itertools import pairwise
from math import atan2, cos, degrees, dist, pi, sin, sqrt
from pathlib import Path

from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_bridge_roof import circle
from blender_bridge_watch import Section, station
from blender_export import export
from blender_republic import library
from bridge_aperture import BANK, BOW, shoulder, shoulder_controls
from section_curves import fitted_profile, height_band


def post(s, name, finish, x, y, radius, bottom, top):
    ring = circle(x, y, radius)
    if radius < .05:
        ring = ring[::2]
    n = len(ring)
    vertices = [(u, v, z) for z in (bottom, top) for u, v in ring]
    faces = [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    faces += [tuple(range(n)), tuple(range(n, 2*n))]
    obj = s.solid(name, finish, vertices, faces, 0)
    for face in obj.data.polygons:
        face.use_smooth = abs(face.normal.z) < .01


def supports(parent):
    """The eight slim columns follow the dogleg, with three different ceiling heights."""
    s = Section(parent, 'Plot desk standards')
    # The lower socket belongs to the cabinet. Replace the octagonal shafts
    # above its shoulder, preserving the pale centre and dark upper ferrule.
    for x, y, top in (
        (-.109, -6.812, 3.528), (-.111, -5.705, 3.528),
        (-.111, -3.314, 3.528), (-.109, -2.207, 3.528),
        (.084, -.045, 3.528), (.941, .815, 4.137),
        (2.318, 1.032, 3.839), (3.433, 1.03, 3.839),
    ):
        post(s, 'Socket', 'iron', x, y, .064, 1.404, 1.459)
        post(s, 'Retainer', 'rim', x, y, .056, 1.459, 1.477)
        post(s, 'Sleeve', 'pearl', x, y, .041, 1.477, 2.755)
        post(s, 'Union', 'alloy', x, y, .049, 2.755, 2.793)
        post(s, 'Upright', 'iron', x, y, .039, 2.793, top-.076)
        post(s, 'Ferrule', 'rim', x, y, .052, top-.076, top-.041)
        post(s, 'Bearing', 'iron', x, y, .078, top-.041, top+.007)

    # The original thin divider across the bar meets the fourth lamp.
    # Give it two folded returns and a seat around the back of the socket.
    for hand in (-1, 1):
        u = -.112+hand*.39
        s.box('Ballast case', 'wine', u, -1.65, 3.264, .512, .116, .514, .006)
        for direction in (-1, 1):
            v = -1.65+direction*.061
            s.box('Service lid', 'iron', u, v, 3.261, .436, .018, .415, .006)
            for i in range(5):
                s.box('Louvers', 'rim', u, v+direction*.013, 3.16+i*.047,
                      .295, .024, .019, .003)
    s.box('Socket seat', 'iron', -.112, -1.614, 3.256, .292, .096, .507, .006)


def run(parent, name, start, end):
    """Local X along a measured edge, local +Y towards the operator."""
    x, y = start
    u, v = end
    return (station(parent, name, (x+u)/2, (y+v)/2, 0,
                    degrees(atan2(v-y, u-x)), 0), dist(start, end))


def trim(parent, start, end, height, finish):
    s, length = run(parent, 'Rolled desk return', start, end)
    s.box('Back fold', 'iron', 0, -.009, height-.002, length, .045, .038, .006)
    s.box('Wrist edge', finish, 0, .01, height+.005, length-.004, .018, .025, .006)


def pan(parent, contour, bottom, top, *, name='Pan', material='belt', edge=.003):
    n = len(contour)
    vertices = [(x, y, z) for z in (bottom, top) for x, y in contour]
    faces = [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    faces += [tuple(range(n)), tuple(range(n, 2*n))]
    Section(parent, 'Console underside').solid(name, material, vertices, faces, edge)


def service_lid(s, x, w, vent):
    """Pressed perimeter around a recessed centre, kept behind the chair envelope."""
    def loop(inset):
        a, b = w/2-inset, .236-inset
        c = .058-inset*.43
        return [(x+u, .465+v) for u, v in (
            (-a, -b), (a, -b), (a, b-c), (a-c, b), (-a+c, b), (-a, b-c))]

    s.profile('Inset', 'wine', loop(.019), .009, .034, .005)
    s.rim('Rolled pressing', 'arch', loop(0), loop(.041), .012, .049, .005)
    for side in (-1, 1):
        u = x+side*(w/2-.132)
        s.box('Latch cup', 'seal', u, .034, .607, .111, .012, .046, .005)
        s.box('Lift tab', 'alloy', u, .045, .615, .082, .018, .018, .003)
        s.box('Hinge', 'belt', u, .054, .249, .115, .019, .029, .003)
    if vent:
        length = min(w*.57, .62)
        s.box('Air return', 'seal', x, .035, .376, length, .009, .126, .004)
        for i in (-1, 0, 1):
            z = .377+i*.037
            s.profile('Vane', 'iron', [(.038, z+.014), (.059, z),
                                       (.059, z-.008), (.038, z+.004)],
                      x-length/2+.012, x+length/2-.012, 0, across=True)


def bearer(s, x, depth, top):
    """Cantilever off a chassis joint, with a folded flange under the pan."""
    web = [(.012, top), (depth, top), (depth, top-.036),
           (.124, top-.092), (.012, top-.092)]
    s.profile('Shelf web', 'belt', web, x-.024, x+.024, .005, across=True)
    s.box('Flange', 'alloy', x, depth/2, top-.008, .086, depth, .023, .005)


def plinth(parent, path):
    """Offset both faces along each joint bisector so no stock corners show."""
    normals = [((y-v)/dist((x, y), (u, v)), (u-x)/dist((x, y), (u, v)))
               for (x, y), (u, v) in pairwise(path)]
    joins = []
    for (ax, ay), (bx, by) in pairwise([normals[0], *normals, normals[-1]]):
        scale = 1+ax*bx+ay*by
        joins.append(((ax+bx)/scale, (ay+by)/scale))

    def rail(name, mat, inner, outer, low, high, edge):
        ring = [(x+d*u, y+d*v) for d, direction in ((outer, 1), (inner, -1))
                for (x, y), (u, v) in zip(path[::direction], joins[::direction], strict=True)]
        pan(parent, ring, low, high, name=name, material=mat, edge=edge)

    rail('Kick plate', 'hull', .044, .095, .014, .215, .01)
    rail('Skirt', 'iron', .065, .102, .004, .039, .004)
    rail('Fold', 'alloy', .012, .103, .199, .219, .004)


def island(parent):
    path = [(-.537, -7.105), (-.537, -.244), (1.166, 1.455), (3.455, 1.455),
            (3.455, .605), (1.167, .605), (.316, -.245), (.316, -7.105)]
    plinth(parent, path)
    for (a, b), bays in zip(pairwise(path), (4, 2, 2, 1, 2, 1, 4), strict=True):
        s, length = run(parent, 'Chart cabinet', a, b)
        s.box('Chassis', 'iron', 0, .001, .469, length, .03, .508, .004)
        w = length/bays
        for i in range(bays):
            x = (i+.5)*w-length/2
            service_lid(s, x, w-.017, i == 0 and bays > 1)
            if i:
                bearer(s, x-w/2, .284, .714)

    outer, inner = (
        ((-.961, -7.22), (-.961, -.3), (-.918, -.203),
         (1.126, 1.841), (1.23, 1.88), (3.88, 1.88)),
        ((3.88, 1.88), (3.88, .18), (1.231, .18), (1.125, .138),
         (.787, -.2), (.741, -.31), (.741, -7.22)),
    )
    # The old control faces have no underside. One continuous folded pan
    # closes the sightline across the overhang, including the mitres.
    pan(parent, outer + inner[1:], .711, .738)
    for path in (outer, inner):
        for a, b in pairwise(path):
            trim(parent, a, b, .74, 'wine')

    # The wide diagonal infill is a plain sloping surface in the source.
    # Keep it clear of controls. The two halves lift out around the posts.
    corner = station(parent, 'Corner infill', .104, .818, .765, -135,
                     degrees(atan2(.34, .237*sqrt(2))))
    for hand in (-1, 1):
        for offset, z, finish in ((.012, 0, 'iron'), (.027, .009, 'wine')):
            loop = [(hand*u, v) for u, v in (
                (offset, offset), (1.415-2*offset, offset),
                (.858-offset, .45-offset), (offset, .45-offset))]
            pts = [(u, v, d) for d in (z-.015, z+.007) for u, v in loop]
            corner.solid('Hinged insert', finish, pts, [
                (0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
                (2, 3, 7, 6), (3, 0, 4, 7)], .004)
        for u in (.13, .73):
            corner.box('Keeper', 'rim', u*hand, .376, .018, .103, .033, .014, .002)


def underbank(s, length, bays, reach):
    """Two rows of pale access covers between the sill webs."""
    s.box('Chassis', 'iron', 0, .005, .345, length, .025, .677, .003)
    s.box('Foot rail', 'belt', 0, .033, .041, length, .064, .074, .005)
    s.box('Upper return', 'iron', 0, .031, .639, length, .066, .093, .005)
    w = length/bays
    for i in range(bays):
        x = (i+.5)*w-length/2
        if i:
            bearer(s, x-w/2, reach, .682)
        for z, h in ((.216, .268), (.473, .23)):
            a = w/2-.023
            b = h/2
            # K1 has stepped corners, reversed at the centre seam.
            sign = 1 if z > .34 else -1
            path = [(x+u, z+sign*v) for u, v in (
                (-a, -b), (a, -b), (a, b-.061), (a-.061, b),
                (-a+.061, b), (-a, b-.061))]
            s.profile('Cover', 'pearl', path, .014, .049, .006)
            s.box('Finger pocket', 'iron', x, .049, z+sign*.041, .17, .01, .033, .003)
            s.box('Pull', 'alloy', x, .055, z+sign*.046, .134, .009, .012, .002)


def pilot_return(parent):
    """Close the underside from the two side trays through the shared register."""
    s = Section(parent, 'Pilot sill')
    # object114 ends at 685 mm. The sloping top of object03 is one-sided.
    # Carry a continuous bottom skin around the outside of both doglegs.
    right = [(1.462, 16.281), (1.823, 16.172), (3.73, 16.172),
             (3.412, 17.706), (3.247, 17.862)]
    path = right + [(mirror(u, -1), v) for u, v in reversed(right)]
    pan(parent, path, .681, .699)
    for side in (-1, 1):
        # Backstop below the cream end lamps and the angled corner.
        start, end = [(mirror(x, side), y) for x, y in
                      ((1.462, 16.276), (1.823, 16.172))]
        section, width = run(parent, 'Lamp shoe', start, end)
        section.box('Fold', 'alloy', 0, 0, .698, width, .024, .034, .005)

    # Follow the stock front edge under the full width of the two keyboards.
    # The narrow register between them stands proud of the recessed dark slots.
    s.box('Centre lip', 'rim', .2436, 16.289, .7, .415, .024, .036, .004)
    s.box('Loom', 'bakelite', .2436, 17.157, .785, 4.09, .8, .193, .006)
    sill, length = run(parent, 'Bow lockers', (3.245, 17.862), (-2.758, 17.862))
    underbank(sill, length, 4, .57)
    for side in (-1, 1):
        # End of the straight chassis to the canted bank.
        a, b = [(mirror(x, side), y) for x, y in ((3.245, 17.862), (3.414, 17.702))]
        fold, width = run(parent, 'Bow heel', a, b)
        fold.box('Post', 'belt', 0, 0, .348, width+.018, .116, .684, .009)


def wings(parent):
    pilot_return(parent)
    for side in (-1, 1):
        def point(x, y, side=side):
            return .2436+side*(.2436-x), y

        # These are two separate stations divided by the arch. The
        # forward edge follows the keyboard slope, not the window plane.
        for edge, back in (
            ([(-5.828, -.605), (-5.335, 1.779), (-4.819, 4.27), (-4.308, 6.74)],
             [(-5.196, 6.74), (-6.675, -.405)]),
            ([(-3.234, 8.609), (-2.794, 10.813), (-2.56, 11.979),
              (-2.118, 14.183), (-1.806, 15.726), (-1.608, 15.992), (-1.336, 16.172)],
             [(-3.243, 16.172), (-4.809, 8.609)]),
        ):
            pan(parent, [point(*p) for p in edge + back], .678, .697)
            for a, b in pairwise(edge):
                start, end = point(*a), point(*b)
                if side < 0:
                    start, end = end, start
                trim(parent, start, end, .698, 'hull')

        # The pale hull behind the operators has two rows of covers.
        for first, last, bays in ((-.405, 6.741, 4), (7.363, 17.702, 6)):
            def base(y):
                return point(-6.591+.207*y, y)
            a, b = base(first), base(last)
            if side < 0:
                a, b = b, a
            s, length = run(parent, 'Hull lockers', a, b)
            underbank(s, length, bays, .396 if first < 0 else .58)


def access(s, x, y, z, w, h, paint):
    """Recessed gasket, pressed corners and a captive quarter-turn latch."""
    u, v = w/2, h/2
    outline = [(x+dx, z+dz) for dx, dz in (
        (-u, -v), (u, -v), (u, v-.079), (u-.079, v),
        (-u+.079, v), (-u, v-.079))]
    s.profile('Removable skin', paint, outline, y-.023, y, .005)
    s.box('Catch', 'rim', x, y+.002, z+h*.175, .081, .013, .025, .003)
    s.box('Recess', 'iron', x, y+.009, z+h*.175, .061, .005, .008, .001)
    for hand in (-1, 1):
        s.box('Hinge', 'alloy', x+hand*.318*w, y, z-v+.012, .065, .014, .019, 0)


def pressure_plate(s, x, z, width, height, *, catches=False, split=False):
    """Stamp the aft hatch lining into the 20 mm between face and backing."""
    points, faces = [], []

    def loop(outline, depth, previous=None):
        ring = list(range(len(points), len(points)+len(outline)))
        points.extend((x+u, -10.624-depth, z+v) for u, v in outline)
        if previous is not None:
            for i in range(len(ring)):
                faces.append((previous[i-1], previous[i], ring[i], ring[i-1]))
        return ring

    def sheet(border, cuts):
        # All openings sit inside a convex border. Keep shared vertices on
        # the rolled shoulders, including the two ends of the stepped joint.
        ids = border.copy()
        holes = []
        for cut in cuts:
            holes.append(list(range(len(ids), len(ids)+len(cut))))
            ids.extend(cut)
        coords = [Vector((points[i][0], points[i][2])) for i in ids]
        _, _, tris, source, _, regions = delaunay_2d_cdt(coords, [], holes, 0, .00001)
        if len(source) != len(ids) or any(len(src) != 1 for src in source):
            raise ValueError('Overlapping aft lining pressings')
        # A reversed cut silently fills the opening and buries the stamped detail.
        # With no interior points, V boundary vertices and H holes give V+2H-2 triangles.
        if len(tris)-sum(bool(r) for r in regions) != len(ids)+2*len(cuts)-2:
            raise ValueError('Uncut opening in aft lining')
        faces.extend(tuple(ids[source[i][0]] for i in tri)
                     for tri, region in zip(tris, regions, strict=True) if not region)

    def rectangle(w, h):
        return [(-w, -h), (w, -h), (w, h), (-w, h)]

    a, b = width/2-.002, height/2-.002
    back = loop(rectangle(a, b), .0205)
    faces.append(back)
    edge = loop(rectangle(a, b), .002, back)
    face = loop(rectangle(a-.002, b-.002), 0, edge)
    cuts = []
    # Lower and alternate jamb plates have the joint at the foot.
    sign = -1 if split else 1

    def lip(offset):
        # Offset the two shoulders inwards to keep an 8 mm joint on the turns.
        top = .411*height+offset
        heel = .345*height+offset
        left = -.36*width+offset
        right = -.15*width-offset
        half = [(-.46*width, top), (left, top), (left, heel), (right, heel), (right, top)]
        return [(u, sign*v) for u, v in half]+[(-u, sign*v) for u, v in reversed(half)]

    score = lip(0)+lip(.008)[::-1]
    if split:
        score.reverse()  # CDT expects counterclockwise cut boundaries after reflection.
    cuts.append(loop(score, 0))
    faces.append(loop(score, .005, cuts[-1]))

    # Leave a flat web between the two fields of a split pressing.
    fields = [(-.275, .061, .10, .027), (.17, .414, .027, .10)] if split else [
        (-.414, .287, .10, .10)]

    def contour(field, inset):
        low, high, lower, upper = field
        corners = [(1, low*height+lower, lower, -1), (1, high*height-upper, upper, 0),
                   (-1, high*height-upper, upper, 1), (-1, low*height+lower, lower, 2)]
        return [(side*(.376*width-r)+(r-inset)*cos((quarter+i/6)*pi/2),
                 cy+(r-inset)*sin((quarter+i/6)*pi/2))
                for side, cy, r, quarter in corners for i in range(7)]

    for field in fields:
        cuts.append(loop(contour(field, 0), 0))
        slope = loop(contour(field, .011), .010, cuts[-1])
        bed = loop(contour(field, .019), .013, slope)
        if not catches:
            faces.append(bed)
            continue
        slots = []
        for v in (.13*height, -.112*height):
            slots.append(loop([(u, v+t) for u, t in rectangle(.046, .015)], .013))
            faces.append(loop([(u, v+t) for u, t in rectangle(.043, .012)], .019, slots[-1]))
            s.box('Captive tab', 'pearl', x, -10.640, z+v, .074, .009, .015, .001)
        sheet(bed, slots)

    sheet(face, cuts)
    s.solid('Split pressing' if split else 'Hatch pressing', 'pearl', points, faces, 0)
    for hand in (-1, 1):
        for u, v in ((.437, .451), (.437, .48), (.213, -.455)):
            s.box('Lining stud', 'rim', x+hand*u*width, -10.624, z+sign*v*height,
                  .014, .003, .009, 0)


def gallery(parent):
    s = Section(parent, 'Aft pressure wall')
    for hand, x in ((-1, -4.945), (1, 5.429)):
        # Eight plates share the top edge of the ruby casting at z=2.965.
        # The alternating tabs start on opposite ends of the two runs.
        s.box('Lintel seam', 'alloy', x, -10.664, 3.33, 5.952, .039, .730, .001)
        for i in range(8):
            paired = i%2 == (1 if hand < 0 else 0)
            pressure_plate(s, x+(i-3.5)*.744, 3.33, .744, .730, catches=paired)
        s.box('Joint', 'alloy', x, -10.648, 2.967, 5.946, .038, .004, .001)
        returns = [(x+hand*3.331, .710)]
        if hand == 1:
            returns.append((2.106, .694))
        else:
            s.box('Inboard jamb', 'alloy', -1.919, -10.667, 1.85, .109, .054, 3.694, .004)
        for u, width in returns:
            s.box('Return', 'alloy', u, -10.663, 1.85, width, .037, 3.69, .001)
            for i in range(5):
                split = i in (0, 2)
                pressure_plate(s, u, (i+.5)*.739, width, .739, catches=not split, split=split)

    # Two differently sized pipe chases straddle the offset centre wall.
    # Keep the stock back sheet to close the recess behind the pipe runs.
    for a, b in ((-1.782, -.939), (.716, 1.651)):
        w = b-a
        x = (a+b)/2
        s.box('Chase shadow', 'seal', x, -10.782, 1.83, w, .022, 3.298, .004)
        for side in (-1, 1):
            s.box('Retaining angle', 'wine', x+side*(w/2+.028), -10.714, 1.83,
                  .064, .142, 3.33, .005)
        for i in range(8):
            u = x+(i-3.5)*w/8
            r = (.027, .038, .031, .042)[i%4]
            post(s, 'Line', ('iron', 'alloy', 'rim', 'iron')[i%4],
                 u, -10.722, r, .188, 3.474)
            for z in (.48, 1.536, 2.956):
                post(s, 'Crimp', 'rim', u, -10.722, r+.006, z-.043, z+.043)
        for z in (.189, .48, 1.536, 2.956, 3.47):
            s.box('Clamp', 'iron', x, -10.671, z, w+.04, .049, .046, .004)
            for side in (-1, 1):
                s.box('Bolt', 'alloy', x+side*(w/2-.028), -10.645, z,
                      .021, .009, .021, .002)

    for side in (-1, 1):
        # Face the inset on each side of the divider. Leave the original
        # bright jamb at the aft end and the flared leading edge free.
        face = station(parent, 'Divider', -.1115+side*.046, -9.202, 0, -side*90, 0)
        face.box('Gasket', 'iron', 0, .006, 2.013, 1.998, .028, 2.582, .005)
        # Match the two original burgundy inserts on the forward half.
        # Leave the pale field beside the lamp continuous up to the top.
        for bottom, top in pairwise((.723, 1.296, 1.87, 2.105, 2.704, 3.304)):
            for col in (-1, 1):
                finish = 'wine' if bottom >= 2.105 and col == -side else 'pearl'
                access(face, col*.5, .041, (bottom+top)/2, .988, top-bottom-.012, finish)
        for z in (.717, 3.31):
            face.box('Rail', 'alloy', 0, .024, z, 2.014, .079, .026, .004)

        # The transparent plots are free-standing. The image ends in a
        # narrow projector slot in the floor and a receiver at the ceiling.
        u = .2436+side*7.234
        for z, sign in ((.171, -1), (3.542, 1)):
            s.box('Optical slot', 'seal', u, -6.135, z+sign*.009, .155, 5.61, .026, .005)
            for edge in (-1, 1):
                s.box('Housing', 'wine', u+edge*.106, -6.135, z+sign*.068,
                      .071, 5.638, .147, .006)
                s.box('Lip', 'rim', u+edge*.085, -6.135, z+sign*.004,
                      .018, 5.62, .026, .003)
            for end in (-1, 1):
                s.box('End stop', 'iron', u, -6.135+end*2.831, z+sign*.072,
                      .281, .049, .15, .006)


def mirror(x, side):
    return .2436 + side*(x-.2436)


def chart_return(parent, side):
    """The short wall between the gallery arch and the chart recess."""
    s = Section(parent, 'Plot bulkhead')
    # End at the original three chamfers of the burgundy access covers.
    def plate(x0, x1, z0, z1, paint, cut):
        points = [(x0+cut, z0), (x1-cut, z0), (x1, z0+cut), (x1, z1-cut),
                  (x1-cut, z1), (x0+cut, z1), (x0, z1-cut), (x0, z0+cut)]
        s.profile('Coaming', 'belt', [(mirror(x, side), z) for x, z in points],
                  -1.679, -1.644, .005)
        x, z = (x0+x1)/2, (z0+z1)/2
        points = [(mirror(x+(u-x)*(1-.044/(x1-x0)), side), z+(v-z)*(1-.044/(z1-z0)))
                  for u, v in points]
        s.profile('Cover', paint, points, -1.689, -1.664, .006)
        s.box('Turn catch', 'iron', mirror(x, side), -1.691, z1-.072, .069, .008, .017, .002)

    for z in (.537, 1.478):
        plate(7.555, 8.354, z, z+.888, 'wine', .093)
    plate(8.404, 8.959, .54, 1.156, 'oxide', .064)
    plate(8.404, 9.731, 1.187, 2.366, 'hull', .035)
    plate(8.995, 9.731, .54, 1.156, 'hull', .035)
    for a, b in ((7.52, 8.64), (8.65, 9.731)):
        plate(a, b, 2.387, 3.674, 'hull', .032)
    s.box('Kick strip', 'oxide', mirror(8.627, side), -1.659, .229, 2.25, .034, .443, .005)
    s.box('Edge', 'alloy', mirror(8.627, side), -1.668, .454, 2.25, .027, .018, .004)

    # Rolled end of the arch. The original four fields have a straight
    # outside seam and a changing inside edge around the light.
    profile = [(5.514, .012), (5.896, .357), (6.18, .829), (6.349, 1.314),
               (6.421, 1.817), (6.348, 2.351), (6.189, 2.798),
               (5.913, 3.291), (5.493, 3.7)]
    for i in range(0, 8, 2):
        band = profile[i:i+3]
        lo, hi = band[0][1]+.004, band[-1][1]-.004
        # The panel ends short of the roll. Leave the outside corner intact.
        loop = [(u+.026, z) for u, z in band] + [(7.41, hi), (7.41, lo)]
        s.profile('Return', 'hull', [(mirror(u, side), min(hi, max(lo, z))) for u, z in loop],
                  -1.668, -1.642, .006)
        s.box('Release', 'alloy', mirror(7.295, side), -1.669, lo+.11, .084, .008, .024, .002)


CHANNEL_ROWS = [
    (.464, -6.053, -4.884, -2.304, -1.955),
    (.928, -6.222, -5.062, -2.434, -1.956),
    (1.392, -6.441, -5.29, -2.61, -2.109),
    (1.856, -6.69, -5.544, -2.828, -2.319),
    (2.32, -7.046, -5.878, -3.088, -2.579),
    (2.784, -7.491, -6.284, -3.431, -2.92),
    (3.248, -8.028, -6.732, -3.885, -3.377),
    (3.712, -8.627, -7.343, -4.479, -4.004),
]


def chart_chases(parent, side):
    """Follow both curved channels in object532 behind the plot."""
    s = Section(parent, 'Plot conduit recess')
    # At each height the two edges move by different amounts. Leave
    # the width changes to the gutters, keeping the pipes parallel.
    rows = CHANNEL_ROWS
    for channel, count, pitch, radius in ((1, 7, .131, .053), (3, 3, .09, .033)):
        path = [((row[channel]+row[channel+1])/2, row[0]) for row in rows]
        depth = 10.403-radius-.02
        for i in range(count):
            offset = (i-(count-1)/2)*pitch
            points = []
            for j, (y, z) in enumerate(path):
                start = path[max(0, j-1)]
                end = path[min(j+1, len(path)-1)]
                c = (end[1]-start[1])/dist(start, end)
                d = (end[0]-start[0])/dist(start, end)
                for x, v in circle(depth, 0, radius)[::2]:
                    points.append((mirror(x, side), y+offset+v*c, z-v*d))
            faces = []
            for j in range(0, len(points)-10, 10):
                for t in range(10):
                    a, b = j+t, j+(t+1)%10
                    faces.append((a, b, b+10, a+10))
            faces += [tuple(range(9, -1, -1)), tuple(range(len(points)-10, len(points)))]
            obj = s.solid('Line', 'iron' if i % 3 else 'alloy', points, faces, 0)
            for face in list(obj.data.polygons)[:-2]:
                face.use_smooth = True
        for j in (0, 2, 5, 7):
            y, z = path[j]
            # The terminal blocks enclose the angled ends and seat into
            # the plinth and header. Two shallow clamps tie into the back.
            height = .176 if j in (0, 7) else .052
            s.box('Cleat', 'belt', mirror(depth, side), y, z, radius*2+.056,
                  pitch*count+.04, height, .005)
            s.box('Strap', 'rim', mirror(depth-radius-.029, side), y, z,
                  .009, pitch*count+.028, height*.46, .002)


def bank_frame(parent, side, centre, name):
    slope = atan2(.207, 1)
    x = .2436 + side*(6.693*cos(slope)-centre*sin(slope))
    y = 6.693*sin(slope)+centre*cos(slope)
    return station(parent, name, x, y, 0, -side*(90-degrees(slope)), 0)


def header_pipe(s, z, length, radius, metal, joints, fall=0):
    """Round pipe and swaged couplings on a common centre line."""
    frame = s.frame
    s.frame = frame @ Matrix.Translation((0, .115, z)) @ Matrix.Rotation(fall, 4, 'Y')
    try:
        def tube(name, finish, x, width, r):
            part = s.profile(name, finish, circle(0, 0, r), x-width/2, x+width/2, 0, across=True)
            for face in part.data.polygons:
                face.use_smooth = abs(face.normal.x) < .01

        tube('Line', metal, 0, length, radius)
        for x in joints:
            tube('Union', 'rim', x, .092, radius+.005)
            for sign in (-1, 1):
                tube('Crimp', 'iron', x+sign*.038, .011, radius+.008)
    finally:
        s.frame = frame


def wing_lines(parent, side):
    # The aft bay has staggered hangers on three shelves. Keep the fine
    # lower lines distinct from the heavier supply across the top.
    s = bank_frame(parent, side, 1.856, 'Window service trough')
    s.box('Bed', 'seal', 0, .216, 3.324, 7.14, .087, .614, .005)
    for z, r, metal in ((3.088, .022, 'plate'), (3.146, .022, 'alloy'),
                        (3.232, .032, 'iron'), (3.316, .035, 'plate'),
                        (3.405, .017, 'rim'), (3.513, .064, 'shear')):
        header_pipe(s, z, 7.106, r, metal, (-2.39, -.81, .81, 2.39))
    for z in (3.04, 3.185, 3.448, 3.607):
        s.box('Shelf', 'iron', 0, .098, z, 7.14, .203, .026, .004)
    for row, (a, b) in enumerate(((3.05, 3.175), (3.195, 3.438), (3.458, 3.597))):
        for i in range(-2, 3):
            x = side*(1.42*i + (.29 if row == 1 else -.29))
            s.box('Strap', 'belt', x, .019, (a+b)/2, .044, .041, b-a, .004)
    for sign in (-1, 1):
        s.box('End socket', 'iron', sign*3.527, .107, 3.323, .064, .215, .592, .004)

    # In the forward channel the lower pipe is level. The other falls
    # 85 mm between bulkheads. The upper reveal itself tapers by 264 mm.
    s = bank_frame(parent, side, 11.7375, 'Forward service trough')
    a, b = side*4.88, -side*4.88
    s.profile('Liner', 'seal', [(a, 3.021), (b, 3.021), (b, 3.364), (a, 3.628)],
              .199, .217, 0)
    s.profile('Sloping seat', 'belt', [(a, 3.628), (b, 3.364),
                                       (b, 3.348), (a, 3.612)], .004, .21, .002)
    s.box('Drain lip', 'rim', 0, .101, 3.026, 9.752, .207, .014, .002)
    for z, slope, metal in ((3.104, 0, 'plate'), (3.316, -side*.0087, 'shear')):
        header_pipe(s, z, 9.736, .066, metal, (-3.25, -1.63, 0, 1.63, 3.25), slope)
        for sign in (-1, 1):
            x = sign*4.82
            s.box('Gland', 'belt', x, .116, z-x*slope, .102, .178, .153, .009)
    for x in (-4.055, -.809, 2.432):
        u = side*x
        top = 3.465 + x*.027
        s.box('Yoke', 'alloy', u, .028, (3.033+top)/2, .033, .022, top-3.033, .003)
        for h in (3.104, 3.316+x*.0087):
            s.box('Clip', 'iron', u, .044, h, .059, .019, .039, .003)


def bow_header(parent):
    """Shallow paired pressings in the quiet wine strip over the pilot glass."""
    s = station(parent, 'Bow header', .2436, 17.862, 0, 0, 0)
    s.box('Bed', 'belt', 0, .182, 3.182, 5.89, .15, .373, .003)
    for i in range(6):
        x = (i-2.5)*.978
        for z in (3.096, 3.27):
            def loop(w, h, r, x=x, z=z):
                return [(x+u*(w-dx), z+v*(h-dz))
                        for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))
                        for dx, dz in ([(0, r), (r, 0)] if u == v else [(r, 0), (0, r)])]

            s.rim('Rolled seam', 'arch', loop(.486, .086, .017), loop(.43, .053, .021),
                  .121, .052, .002)
            s.box('Stamp', 'arch', x, .098, z, .88, .046, .126, .008)


def bow_return(parent, side):
    """Two aperture profiles meet at a folded, three-facet corner."""
    bow = station(parent, 'Bow jamb', .2436, 17.862, 0, 0, 0)
    bank = bank_frame(parent, side, 11.7375, 'Forward jamb')
    # The window roll extends 46 mm past the live aperture. Leave
    # normal clearance even on the steepest part of each shoulder.
    for s, span, hand, end in ((bow, BOW, side, 2.999), (bank, BANK, -side, 4.952)):
        widths = [(span/2-d, z) for d, z in shoulder(span, .055)]
        seams = [shoulder_controls(span)[i][1] for i in (0, 2, 4, 5, 7, 9)]
        for start, stop in pairwise(seams):
            lo, hi = start+.004, stop-.004
            loop = height_band(widths, lo, hi) + [(end, hi), (end, lo)]
            s.profile('Formed skirt', 'hull',
                      [(hand*u, z) for u, z in loop], -.021, .006, .005)
        for z in (1.27, 2.664):
            s.box('Tab', 'alloy', hand*(end-.103), -.023, z, .069, .009, .014, .002)

    s = Section(parent, 'Bow splice')
    outside = [(3.242, 17.868), (3.326, 17.844), (3.388, 17.783), (3.42, 17.703)]
    inside = [(3.242, 17.831), (3.309, 17.812), (3.356, 17.766), (3.384, 17.697)]
    contour = [(mirror(u, side), v) for u, v in outside+inside[::-1]]
    for lo, hi in pairwise((.982, 1.368, 2.351, 2.938, 3.358)):
        # Horizontal stack, continuous through the corner.
        verts = [(u, v, z) for z in (lo+.002, hi-.002) for u, v in contour]
        faces = [(i, (i+1)%8, (i+1)%8+8, i+8) for i in range(8)]
        faces += [tuple(range(8)), tuple(range(8, 16))]
        s.solid('Splice', 'pearl', verts, faces, .004)

    # Rebuild the long pale inlay of object166 as the removable cover
    # for the window run. Corresponding rails follow different slopes
    # where the two sills meet. Keep the empty work area alongside it.
    rails = [
        ((2.035, 16.851, .918), (2.035, 17.247, .942)),
        ((2.42, 16.823, .920), (2.555, 17.253, .943)),
        ((2.59, 16.677, .918), (2.731, 17.181, .941)),
        ((2.69, 16.44, .916), (2.87, 17.062, .940)),
        ((2.717, 16.371, .917), (2.978, 16.918, .941)),
        ((2.765, 16.082, .917), (3.12, 16.152, .940)),
        ((3.151, 14.317, .919), (3.503, 14.385, .941)),
    ]

    def strip(name, material, margin, low, high):
        verts, faces = [], []
        for left, right in rails:
            u = margin / dist(left, right)
            a = len(verts)
            for z, f in ((low, u), (low, 1-u), (high, 1-u), (high, u)):
                x, y, h = (p+f*(q-p) for p, q in zip(left, right))
                verts.append((mirror(x, side), y, h+z))
            if a:
                for i in range(4):
                    j = (i+1) % 4
                    faces.append((a+i, a+j, a+j-4, a+i-4))
        faces += [(3, 2, 1, 0), tuple(range(a, a+4))]
        s.solid(name, material, verts, faces, .003)

    strip('Window race', 'iron', 0, -.013, .009)
    strip('Enamel lid', 'rim', .021, .004, .015)
    for x, y, z, angle in ((2.227, 17.018, .929, 0), (3.189, 14.976, .93, -78.3)):
        latch = station(parent, 'Sill fastener', mirror(x, side), y, z, angle*side, 3.6)
        latch.box('Housing', 'iron', 0, 0, .016, .128, .041, .009, .004)
        latch.box('Lift', 'rim', 0, 0, .021, .089, .012, .006, .002)


def recess_plates(parent, side):
    """Form the enamel right up to the turned lips of both conduit slots."""
    s = Section(parent, 'Gallery wall linings')

    def skin(x, left, right, start, finish='bone'):
        # Each row follows the sill of the recess. Two or three courses
        # share a removable panel, with a hairline gap at each break.
        lo, hi = sorted((mirror(x-.024, side), mirror(x+.004, side)))
        bands = [*range(0, len(left)-1, 2), len(left)-1]
        for a, b in pairwise(bands):
            z0, z1 = start+a*.464+.005, start+b*.464-.005
            path = [(left[i]+.005, min(z1, max(z0, start+i*.464))) for i in range(a, b+1)]
            path += [(right[i]-.005, min(z1, max(z0, start+i*.464))) for i in range(b, a-1, -1)]
            s.profile('Skin', finish, path, lo, hi, .005, across=True)
            if x > 9.5 and b-a == 2:
                # Flush service cover and short twin slots. Size these
                # to the usable span inside each taper.
                y0, y1 = max(left[a:b+1]), min(right[a:b+1])
                if y1-y0 > .48:
                    w = min(.5, (y1-y0)*.4)
                    y, z = y0+w*.62, z0+.297
                    s.box('Rebate', 'belt', mirror(x-.025, side), y, z, .009, w, .414, .004)
                    s.box('Cover', finish, mirror(x-.029, side), y, z, .013, w-.014, .398, .004)
                    for dz in (-.018, .018):
                        s.box('Catch', 'iron', mirror(x-.037, side), y, z+.114+dz,
                              .005, .118, .014, .002)

    # Landing, centre and forward land of object163. The leading slot
    # runs out in the radius next to the bulkhead near deck level.
    landing = [-6.275, -6.453, -6.681, -6.935, -7.323, -7.794, -8.364, -8.983]
    centre = [-4.665, -4.832, -5.05, -5.299, -5.615, -6., -6.434, -6.996]
    inner = [-2.524, -2.658, -2.841, -3.068, -3.336, -3.702, -4.183, -4.854]
    nose = [-1.882, -2.083, -2.333, -2.655, -3.08, -3.652]
    skin(9.128, [-9.576]*8, landing, .464)
    skin(9.978, centre, inner, .464)
    skin(9.978, nose, [-1.845]*6, 1.392)

    # Carry the edge around the curved reveal. Half the lateral change
    # occurs at the mouth, the other half at the back of the channel.
    for column, border in enumerate((landing, centre, inner, nose), 1):
        x = 9.128 if column == 1 else 9.978
        points, faces = [], []
        if column == 4:
            # The short slot terminates against the round wall corner.
            # Its last two rows have no flat land on the forward side.
            border = [-1.845, -1.845, *border]
        for y, row in zip(border, CHANNEL_ROWS[-len(border):], strict=True):
            d = row[column]-y
            turn = [(x-.027, y-.02*d), (x-.018, y+.26*d),
                    (x+.035, y+.51*d), (x+.099, y+.61*d),
                    (10.297, y+.61*d), (10.357, y+.77*d),
                    (10.384, y+d)]
            if column == 4 and row[0] < 1:
                turn = [(x-.027, -1.821), (x-.018, -1.836), (x+.035, -1.854),
                        (x+.099, -1.866), (10.297, -1.866),
                        (10.357, -1.902), (10.384, -1.96)]
            back = [(u+.029, v-.14*d) for u, v in reversed(turn)]
            points.extend((mirror(u, side), v, row[0]) for u, v in turn+back)
        size = len(turn)*2
        for j in range(0, len(points)-size, size):
            for t in range(size):
                a, b = j+t, j+(t+1)%size
                faces.append((a, b, b+size, a+size))
        faces += [tuple(range(size)), tuple(range(len(points)-size, len(points)))]
        s.solid('Rolled return', 'alloy', points, faces, 0)
    # Continue the roll around the forward corner into the short wall.
    edge = [(9.722, -1.672), (9.782, -1.672), (9.854, -1.704),
            (9.924, -1.776), (9.961, -1.854)]
    for a, b in pairwise(edge):
        trim, length = run(parent, 'Corner', (mirror(a[0], side), a[1]),
                           (mirror(b[0], side), b[1]))
        trim.box('Corner fold', 'hull', 0, 0, 2.08, length+.005, .034, 3.225, .003)
    # Keep the raised sector on the landing side. Its curved edge
    # follows the outside of the cable run on a tighter radius.
    path = [(-9.305, .594), (-7.317, .594), (-7.424, .873), (-7.561, 1.153),
            (-7.714, 1.432), (-7.948, 1.711), (-8.232, 1.991), (-8.575, 2.27),
            (-8.948, 2.55), (-9.305, 2.55)]
    lo, hi = sorted((mirror(9.019, side), mirror(9.049, side)))
    s.profile('Sector', 'hull', path, lo, hi, .007, across=True)


def wing_ends(parent, side):
    """End returns of the two frames immediately beside each watch bank."""
    s = Section(parent, 'Bank ends')
    # Measured at the cheeks on the two sides of the wing. The aft
    # return faces +Y. The forward one is wider below the worktop.
    for y, direction, end, edge in (
        (-.407, 1, 7.162, [5.492, 5.887, 6.17, 6.338, 6.411, 6.338, 6.18, 5.9, 5.479]),
        (6.741, -1, 5.683, [4.082, 4.464, 4.748, 4.917, 4.989, 4.916, 4.757, 4.481, 4.061]),
        (7.984, 1, 5.426, [4.089, 4.471, 4.754, 4.923, 4.996, 4.923, 4.764, 4.483, 4.073]),
    ):
        z = (.008, .36, .831, 1.314, 1.817, 2.351, 2.796, 3.283, 3.71)
        a, b = sorted((y-direction*.006, y+direction*.021))
        face = fitted_profile([(x+.019, h) for x, h in zip(edge, z)])
        for i in range(0, 8, 2):
            low, high = z[i]+.004, z[i+2]-.004
            loop = height_band(face, low, high) + [(end-.007, high), (end-.007, low)]
            s.profile('End plate', 'hull', [(mirror(u, side), v) for u, v in loop], a, b, .005)
            if i in (2, 4):
                s.box('Thumb latch', 'alloy', mirror(end-.142, side), y+direction*.022,
                      (low+high)/2, .085, .009, .017, .002)

    # The flat end of the flight console runs into the arch at mid-depth.
    # The worktop rises 62 mm per metre outboard. Roll its exposed end,
    # short of the lamp, and provide a metal edge for the tray behind it.
    s.profile('End fold', 'oxide',
              [(mirror(x, side), z) for x, z in
               ((3.638, .686), (3.638, .839), (3.973, .88),
                (4.716, .927), (4.715, .688))], 7.346, 7.374, .005)
    s.profile('End bead', 'rim',
              [(mirror(x, side), z) for x, z in
               ((3.645, .836), (3.966, .871), (4.657, .914),
                (4.657, .931), (3.965, .889), (3.645, .854))], 7.338, 7.371, .004)

    # Follow the full transverse tray, including the bare strip beyond
    # the raised inlay. The central insert stands 16 mm above the tray.
    tray = [(2.864, 7.363, .754), (3.968, 7.363, .87),
            (3.721, 8.609, .87), (2.672, 8.397, .759)]
    stripe = [(2.881, 7.632, .779), (3.638, 7.632, .858),
              (3.468, 8.486, .858), (2.736, 8.319, .779)]
    worktop = [(3.993, 7.39, .884), (4.628, 7.39, .923),
               (4.821, 8.815, .951), (3.75, 8.58, .882)]
    for name, material, path in (('Tray', 'bakelite', tray), ('Inlay', 'hull', stripe),
                                 ('Worktop', 'bakelite', worktop)):
        for f, lift, paint in ((1, 0, 'iron'), (.976, .004, material)):
            centre = tuple(sum(p)/4 for p in zip(*path, strict=True))
            tops = [(mirror(centre[0]+(x-centre[0])*f, side), centre[1]+(y-centre[1])*f,
                     centre[2]+(z-centre[2])*f+lift) for x, y, z in path]
            points = [(x, y, z+dz) for dz in (-.009, .006) for x, y, z in tops]
            faces = [(j, (j+1)%4, (j+1)%4+4, j+4) for j in range(4)]
            s.solid(name, paint, points, [*faces, (3, 2, 1, 0), (4, 5, 6, 7)], .002)


def linings(parent):
    bow_header(parent)
    for side in (-1, 1):
        chart_return(parent, side)
        chart_chases(parent, side)
        recess_plates(parent, side)
        wing_ends(parent, side)
        wing_lines(parent, side)
        bow_return(parent, side)


ASSEMBLIES = [('PlotStandards', supports), ('PlotCabinet', island),
              ('WatchRails', wings), ('GalleryReturns', gallery),
              ('BridgeLinings', linings)]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'BridgeFittings.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Supply a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=.19)
