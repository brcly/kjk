"""Endar Spire bridge deck and command well, in room-local metres."""

import sys
from math import ceil, cos, floor, hypot, sin, tau
from pathlib import Path

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_republic import library
from bridge import AXIS as CENTRE
from bridge import DECK_ORIGIN
from runs import PITCH

# The port and starboard runs converge at the bow. The well is straight,
# except for the two mitred corners at the aft instruments.
LOWER = -.979
WELL = [(-.130, 9.422), (.618, 9.422), (.780, 9.584),
        (.776, 12.612), (-.288, 12.612), (-.293, 9.584)]


# The pressed sheet repeats in world space (rooms.py). Each die has
# rectangular lift catches on either side of its transverse folds.
def catch_centres(x0, x1, y0, y1):
    step = PITCH/2
    for i in range(floor((x0+DECK_ORIGIN[0])/step), ceil((x1+DECK_ORIGIN[0])/step)):
        for sign in (-1, 1):
            x = (i+.5+sign*.333)*step-DECK_ORIGIN[0]
            for j in range(ceil((y0+DECK_ORIGIN[1])*2/step), ceil((y1+DECK_ORIGIN[1])*2/step)):
                for edge in (-1, 1):
                    yield x, (j*.5+edge*.024)*step-DECK_ORIGIN[1]


def lift_bars(s, slots):
    # Low folded pull inside the stamped recess, entirely below boot level.
    # Batch the strips so the Blender scene stays practical to edit.
    points, faces = [], []
    for x, y in slots:
        k = len(points)
        for dy in (-.004, .004):
            points.extend((x+dx, y+dy, z) for dx, z in (
                (-.047, -.008), (-.042, -.0015), (.042, -.0015), (.047, -.008)))
        faces.extend(tuple(k+i for i in f) for f in (
            (0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)))
    if faces:
        s.solid('Lift catches', 'alloy', points, faces, 0)


def deck(parent):
    s = Section(parent, 'Pressed deck')
    # All pieces share the corridor pressing in world space. Leave the
    # transverse grille beds in the mixed light/ceiling mesh undisturbed.
    footprints = pad_shapes()
    occupied = []
    for polygon, z in footprints:
        if z == 0:
            xs, ys = zip(*polygon)
            occupied.append((min(xs), max(xs), min(ys), max(ys)))
    # The light baker samples vertices. Subdivide the tapered top faces
    # explicitly so the well and arch lights reach the middle of each span.
    def course(start, end, left, right, left_end, right_end, z=0):
        columns = ceil(max(right-left, right_end-left_end)/.18)
        rows = ceil((end-start)/.18)
        # Sample clear metal along both sides of every insert. Buried
        # vertices would spread contact shadows across the narrow reveals.
        points = []
        for row in range(rows+1):
            t = row/rows
            x0 = left + t*(left_end-left)
            x1 = right + t*(right_end-right)
            for col in range(columns+1):
                points.append((x0 + (x1-x0)*col/columns, start + (end-start)*t))
        corners = {(left, start), (right, start), (left_end, end), (right_end, end)}
        points.extend(sorted(corners))
        for shape, level in footprints:
            if level != z:
                continue
            xs, ys = zip(*shape)
            if max(ys) < start or min(ys) > end:
                continue
            low, high = min(xs)-.012, max(xs)+.012
            points = [(x, y) for x, y in points
                      if not (low < x < high and min(ys)-.012 < y < max(ys)+.012)
                      or (x, y) in corners]
            for x, y in shape:
                x += .021 if x > (low+high)/2 else -.021
                y += .021 if y > (min(ys)+max(ys))/2 else -.021
                t = (y-start)/(end-start)
                if (0 < t < 1 and left+t*(left_end-left) < x < right+t*(right_end-right)):
                    points.append((x, y))
        # Preserve the continuous die under the pads. Cut a physical
        # pocket only where the whole catch clears the sheet and the tread.
        holes, slots = [], []
        if z == 0:
            for x, y in catch_centres(min(left, left_end), max(right, right_end), start, end):
                if not start+.03 < y < end-.03:
                    continue
                t = (y-start)/(end-start)
                if not left+t*(left_end-left)+.09 < x < right+t*(right_end-right)-.09:
                    continue
                if any(a-.08 < x < b+.08 and c-.03 < y < d+.03 for a, b, c, d in occupied):
                    continue
                slots.append((x, y))
        # Keep samples and the narrow stamped boundaries apart. Append all
        # constraints after filtering, so no hole changes another's indices.
        for x, y in slots:
            points = [(a, b) for a, b in points if abs(x-a) > .078 or abs(y-b) > .026]
        for x, y in slots:
            holes.append(list(range(len(points), len(points)+4)))
            points.extend([(x-.068, y-.017), (x+.068, y-.017),
                           (x+.068, y+.017), (x-.068, y+.017)])
        verts, _, faces, sources, _, regions = delaunay_2d_cdt(
            [Vector(p) for p in points], [], holes, 0, .0001)
        # Collinear samples along the taper can create zero-area slivers.
        faces = [(a, b, c) for (a, b, c), region in zip(faces, regions)
                 if not region and (verts[b]-verts[a]).cross(verts[c]-verts[a]) > 1e-6]
        xyz = [(x, y, z) for x, y in verts]
        vertex_index = {src: i for i, ids in enumerate(sources) for src in ids}
        for (x, y), loop in zip(slots, holes):
            # The output order can change when duplicate samples are merged.
            corners = [vertex_index[i] for i in loop]
            k = len(xyz)
            xyz.extend([(x-.061, y-.010, -.008), (x+.061, y-.010, -.008),
                        (x+.061, y+.010, -.008), (x-.061, y+.010, -.008)])
            for i, corner in enumerate(corners):
                j = (i+1)%4
                faces.append((corner, corners[j], k+j, k+i))
            faces.append(tuple(range(k, k+4)))
        lift_bars(s, slots)
        obj = s.solid('Deck course', 'liftplate', xyz, faces, 0)
        # An open sheet has no inside for the shared solid builder to infer.
        if obj.data.polygons[0].normal.z < 0:
            obj.data.flip_normals()
            obj.data.update()
        # Check the result after Blender's single-precision conversion.
        expected = (end-start)*(right-left+right_end-left_end)/2
        if (any(p.normal.z < .6 for p in obj.data.polygons)
                or abs(sum(p.area*p.normal.z for p in obj.data.polygons)-expected) > .0001):
            raise ValueError(f'Incomplete or inverted bridge deck from {start} to {end}')

    def run(start, end, aft, fore):
        course(start, end, CENTRE-aft, CENTRE+aft, CENTRE-fore, CENTRE+fore)

    run(-10.69, -1.65, 10.18, 10.18)
    run(-.426, 6.75, 6.94, 5.46)
    # Leave a small return under both mixed grille faces, avoiding
    # coincident geometry while sealing the corners and mast foot.
    course(6.75, 7.373, CENTRE-5.46, CENTRE+5.46, CENTRE-5.33, CENTRE+5.33, -.009)
    run(7.373, 9.422, 5.33, 4.906)
    for i, j, k, m, a, b in ((0, 5, 1, 2, 4.906, 4.872), (5, 4, 2, 3, 4.872, 4.246)):
        x, y = WELL[i]
        u, v = WELL[j]
        course(y, v, CENTRE-a, x, CENTRE-b, u)
        course(y, v, WELL[k][0], CENTRE+a, WELL[m][0], CENTRE+b)
    run(12.612, 17.875, 4.246, 3.157)
    course(9.05, 12.617, -.692, 1.18, -.692, 1.18, LOWER)


def clipped(points):
    """Clip along the two adjacent edges, including the diagonal chart lane."""
    def cut(a, b):
        x, y = a
        dx, dy = b[0]-x, b[1]-y
        fraction = 1/hypot(dx/.093, dy/.062)
        return x + dx*fraction, y + dy*fraction
    return [cut(p, points[j]) for i, p in enumerate(points)
            for j in (i-1, (i+1) % len(points))]


def pad_shapes():
    shapes = []

    def mat(left, right, start, end, taper=0):
        shape = [(left, start+max(0, -taper)), (right, start+max(0, taper)),
                 (right, end), (left, end)]
        rubber(shape)

    def rubber(shape):
        shapes.append((clipped(shape), 0))

    # Chart gallery. The two doors have shorter staggered pads, and the
    # return at the partition stops one pad short of the opposite row.
    for x in (-7.302, 7.166):
        mat(x, x+.624, -9.228, -3.042)
    for left, right in ((-5.513, -4.748), (4.513, 5.644)):
        for a, b in ((-8.187, -6.794), (-6.67, -4.978), (-4.853, -3.537)):
            mat(left, right, a, b)
    for left, right in ((-6.443, -5.618), (-4.643, -3.512), (.803, 1.934),
                        (2.04, 2.892), (3.276, 4.407), (5.749, 6.88)):
        mat(left, right, -8.187, -6.283)
        mat(left, right, -5.229, -3.537)
    mat(-3.128, -2.275, -8.187, -6.283)
    mat(-2.17, -1.039, -8.187, -6.283)
    mat(-3.128, -1.812, -5.229, -3.537)

    # A diagonal channel turns around the transverse console.
    mat(-1.184, -.222, .848, 2.85)
    mat(-1.194, .201, 2.956, 4.86)
    rubber([(-.1, .848), (1.118, 1.976), (1.118, 2.85), (-.1, 2.85)])
    rubber([(.275, 2.954), (.625, 2.954), (2.419, 4.857), (.275, 4.857)])
    rubber([(1.878, 4.06), (3.542, 4.06), (3.542, 4.859), (2.621, 4.859)])
    mat(-3.047, -1.28, 1.175, 1.974)
    mat(-3.047, -1.28, 4.06, 4.859)
    for side in (-1, 1):
        def pair(distance, width, start, end, taper=0, side=side):
            x = CENTRE + distance*side
            mat(x-width/2, x+width/2, start, end, side*taper)
        pair(3.853, .962, 1.181, 1.98)
        pair(5.331, 1.818, 1.182, 1.982, .254)
        pair(4.274, 1.818, 4.067, 4.866, .254)
        pair(2.676, 1.268, 3.182, 3.982)
        for a, b in ((4.966, 6.644), (7.518, 9.422), (9.48, 9.92),
                     (9.969, 10.768), (11.316, 11.755), (11.804, 12.604)):
            pair(1.041, .962, a, b)
        for start in (9.969, 11.806):
            pair(2.45, 1.716, start, start+.799, .253)
    for start in (12.63, 13.126, 13.633, 14.14, 14.654, 15.177, 15.688):
        mat(-.288, .78, start, start+.439)
    shapes.append((clipped([(-.287, 9.43), (.772, 9.43),
                            (.772, 11.298), (-.287, 11.298)]), LOWER))
    return shapes


def inset_loop(shape, distance):
    """Intersect parallel offsets so diagonal cuts keep the same lip width."""
    loop = []
    for i, p in enumerate(shape):
        prev = Vector(p)-Vector(shape[i-1])
        after = Vector(shape[(i+1)%len(shape)])-Vector(p)
        a, b = prev.normalized(), after.normalized()
        bisector = (a+b)/(1+a.dot(b))
        loop.append((p[0]-distance*bisector.y, p[1]+distance*bisector.x))
    for i, p in enumerate(loop):
        if (Vector(p)-Vector(loop[i-1])).dot(Vector(shape[i])-Vector(shape[i-1])) <= 0:
            raise ValueError('Tread edge collapsed on a short corner')
    return loop


def tread_band(s, shape, level, name, mat, sections, cap=False):
    n = len(shape)
    points = [(x, y, level+z) for inset, z in sections
              for x, y in inset_loop(shape, inset)]
    faces = [(k+i, k+(i+1)%n, k+n+(i+1)%n, k+n+i)
             for k in range(0, len(points)-n, n) for i in range(n)]
    if cap:
        faces.append(tuple(range(len(points)-n, len(points))))
    obj = s.solid(name, mat, points, faces, 0)
    if obj.data.polygons[-1].normal.z < 0:
        obj.data.flip_normals()
        obj.data.update()


def pads(parent):
    s = Section(parent, 'Non-slip inserts')
    for shape, level in pad_shapes():
        # A flexible black perimeter, a smooth wear strip and a finely
        # moulded centre. Share the loops so there are no stacked tops.
        tread_band(s, shape, level, 'Seat', 'seal', [(0, -.002), (.002, .002), (.005, .002)])
        tread_band(s, shape, level, 'Pressed border', 'bakelite',
                   [(.005, .002), (.007, .0035), (.014, .0035), (.016, .0025)])
        tread_band(s, shape, level, 'Rubber insert', 'finetread',
                   [(.016, .0025), (.019, .004)], True)


def grating(s, left, right, y, length, rows):
    """A cassette between two bearings. Z=0 is the surviving mixed mesh."""
    x, width = (left+right)/2, right-left
    rail = .095 if rows == 6 else .048
    pitch = (length-2*rail)/rows
    lo, hi = left+.035, right-.035
    # Clear the retained 2 mm paint stripe on object03 under the aft sill.
    s.box('Backing', 'seal', x, y, -.003, width, length, .012, 0)
    for u in (left+.0175, right-.0175):
        s.box('End frame', 'alloy', u, y, .002, .035, length, .009, .001)
    for sign in (-1, 1):
        v = y+sign*(length-rail)/2
        s.box('Sill', 'alloy', x, v, .002, hi-lo, rail, .006, .001)
        s.box('Rub strip', 'pearl', x, v-sign*.18*rail, .005, hi-lo, .42*rail, .003, .001)
    # Leave daylight between each narrow rib and the rolled centre.
    # Cross ties pick up all three, with the polished strip on the crown.
    count = ceil((hi-lo)/.49)
    for i in range(1, count):
        u = lo+i*(hi-lo)/count
        s.box('Bearer', 'iron', u, y, .003, .042, length-2*rail, .003, 0)
    for i in range(rows):
        v = y+pitch*(i+.5-rows/2)
        profile = [(v+pitch*t, h) for t, h in (
            (-.171, .004), (-.14, .006), (-.083, .008),
            (.083, .008), (.14, .006), (.171, .004))]
        s.profile('Rolled bar', 'alloy', profile, lo, hi, 0, across=True)
        s.box('Wear face', 'pearl', x, v, .008, hi-lo, .164*pitch, .002, 0)
        for side in (-1, 1):
            s.box('Channel rib', 'belt', x, v+side*.293*pitch, .005,
                  hi-lo, .126*pitch, .003, 0)


def thresholds(parent):
    s = Section(parent, 'Recessed gratings')
    # The chart cabinet is off axis. Stop each run against its own toe
    # and the inside of the swept jamb, clear of the sloping lamp returns.
    grating(s, CENTRE-5.21, -.642, -1.037, 1.226, 6)
    grating(s, .421, CENTRE+5.21, -1.037, 1.226, 6)
    for side in (-1, 1):
        a, b = sorted((CENTRE+side*.378, CENTRE+side*3.77))
        grating(s, a, b, 7.061, .636, 4)


def well_access(parent):
    """Two deck-supported footholds inside the shadow of the aft chair."""
    s = Section(parent, 'Well access', center=(CENTRE, 10.5, 0))

    # The opening is tightest between the two chair crowns. Keep the frame
    # aft of y=10.742, with the sides outside the hand and boot holds.
    upright = [(-.012, -.953), (.045, -.953), (.045, -.707), (.078, -.35),
               (.086, -.126), (.231, .052), (.231, .078), (.216, .093),
               (.193, .093), (.073, -.113), (.041, -.338), (.019, -.645),
               (-.012, -.71)]
    for side in (-1, 1):
        x = side*.183
        s.box('Deck shoe', 'iron', x, .010, -.963, .078, .144, .029, .005)
        for y in (-.045, .064):
            s.box('Anchor', 'alloy', x, y, -.947, .021, .019, .006, .002)
        s.profile('Bent standard', 'bakelite', upright, x-.014, x+.014, .004, across=True)
        # Return the edge of each step into the standard. Keep the material
        # below the shoe's contact line and out of the space behind the rung.
        for level, root in ((-.638, .030), (-.314, .055)):
            cheek = [(root, level-.020), (.216, level-.020), (.226, level-.010),
                     (.226, level+.008), (.216, level+.014), (root, level+.014)]
            s.profile('Tread cheek', 'iron', cheek, x-.015, x+.015, .003, across=True)
            s.box('Lock plate', 'alloy', x, .226, level-.004, .020, .005, .012, .001)
    for level in (-.638, -.314):
        s.box('Tread fold', 'alloy', 0, .184, level-.016, .344, .087, .023, .005)
        s.box('Tread inset', 'finetread', 0, .184, level-.004, .33, .075, .009, .003)
        for i in (-1, 0, 1):
            s.box('Grip rib', 'seal', 0, .184+i*.021, level, .321, .009, .005, .002)

    # Rounded grip with bare end collars. The middle clears the chair back
    # so fingers can wrap under the bar without touching the back cover.
    def bar(name, finish, radius, a, b):
        section = [(.215+radius*cos(i*tau/24), .070+radius*sin(i*tau/24)) for i in range(24)]
        s.profile(name, finish, section, a, b, .001, across=True)

    bar('Handhold', 'iron', .016, -.194, .194)
    bar('Sleeve', 'seal', .019, -.122, .122)
    for a, b in ((-.169, -.12), (.12, .169)):
        bar('Ferrule', 'alloy', .018, a, b)


def station(parent):
    well_access(parent)
    s = Section(parent, 'Instrument well')
    # Folded return follows the seam between the opening and the mats.
    # A narrow reveal leaves the entire instrument fascia below it visible.
    offsets = [(-.41, -1), (.41, -1), (1, -.41), (1, 1), (-1, 1), (-1, -.41)]

    def outline(offset):
        return [(x+dx*offset, y+dy*offset) for (x, y), (dx, dy) in zip(WELL, offsets)]

    s.rim('Rolled coaming', 'wine', outline(.016), outline(-.006),
          -.021, .009, .003, horizontal=True)
    s.rim('Edge guard', 'rim', outline(.005), outline(-.002),
          .007, .011, .001, horizontal=True)


ASSEMBLIES = [('CommandDeck', deck), ('CommandTreads', pads),
              ('CommandGrilles', thresholds), ('CommandWell', station)]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'BridgeDeck.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Supply a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=.60 if name == 'CommandGrilles' else None)
