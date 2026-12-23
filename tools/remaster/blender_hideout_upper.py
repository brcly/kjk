"""High plaster fields of m02af_01a, in the entry door's coordinate frame."""

from math import ceil, hypot

from blender_bunk import mesh_object
from blender_headwall import Section
from blender_hideout_panels import field
from hideout_bays import COTS, STRIPS, bays


def entry_field(parent):
    # A single plaster return around the top of the blue casing. Preserve
    # the short diagonals below the shoulders without splitting the face
    # into separate slabs that cast shadows on one another.
    half = [.18,.28,.32,.47,.66,.85,1.04,1.23,1.42,1.61,1.725,1.89,2.06,2.25]
    xs = [-x for x in reversed(half)] + [0] + half
    points, faces, uv = [], [], []
    for j in range(43):
        for i,x in enumerate(xs):
            low = 2.692+.23*max(0,abs(x)-1.725)/.525
            z = low+(11-low)*j/42
            y = .759-.011*max(0,abs(x)-1.725)/.525
            points.append((x,y,z))
            uv.append((x*.55,z*.55))
            if i and j:
                k = len(points)-1
                faces.append((k-len(xs)-1,k-1,k,k-len(xs)))
    mesh_object('Spine field', points, faces, uv, ['rs_celadon'], parent)


def high_walls(parent):
    s = Section(parent, 'Bay infill')
    for name, depth, a, b in bays():
        # Return just behind the lip of the cove. Keep the subtle change of
        # plane at 4.80 m continuous across the different depths of each bay.
        sign = 1 if depth > 0 else -1
        wall = depth - sign*1.973
        mid = (a+b)/2
        width = b-a+.018
        for z0, z1, step in [(3.144, 4.797, 0), (4.803, 11.00, .006)]:
            s.box(name+' field', 'bluelime', wall+sign*(.039+step), mid, (z0+z1)/2,
                  .078, width, z1-z0, .007)
        # Raised panels over the plain field. Their level band sits on the
        # original change of plane at 4.80 m.
        def place(x, z, out, wall=wall, sign=sign, mid=mid):
            return wall-sign*out, mid+x, z
        field(s.parts, 'bluelime', width/2-.004, 3.19, 10.95, (4.45, 5.15), (3.80, 5.85, 8.10),
              place, courses=(9.5,), flip=name in ('Cove1', 'Cove3', 'Sleep0', 'Sleep2'))
        s.box(name+' joint', 'bluelime', wall+sign*.039, mid, 4.8, .034, width, .034, 0)

    s = Section(parent, 'Door wall')
    entry_field(parent)
    for side in (-1, 1):
        def face(label, mat, outline, front=.758, edge=.003):
            s.profile(label, mat, [(side*x,z) for x,z in outline], .695, front, edge)

        # Plane74 also framed the two low recesses beside the entrance.
        # Keep their depth and run the base back into the coved side walls.
        face('Spandrel', 'ribcoat', [(1.709,2.674),(2.25,2.529),(2.552,2.09),
             (2.552,2.946),(2.23,2.946),(1.709,2.713)], .746, 0)
        face('End field', 'ribcoat', [(2.246,2.922),(5.493,2.922),
                                     (5.493,11),(2.246,11)], .760)
        face('Cove spring', 'ribcoat', [(5.49,2.92),(6.506,2.92),(6.836,2.791),
             (7.195,2.492),(7.315,2.246),(7.315,.218),(7.987,.218),
             (7.987,2.27),(7.42,2.27),(7.24,2.57),(6.88,2.88),
             (6.52,3.032),(6.24,3.10),(5.49,3.18)], .759, .001)
        s.box('Skirting', 'ribcoat', side*5.266, .726, .108, 5.442,.069,.242,.004)


def ceiling(parent):
    # Plane01 passes through the wall heads. Roll the same sheet down
    # against the plaster, including the two staggered deep bays. Taking
    # distance to the corners keeps the soffit continuous around the webs.
    def distance(x, y):
        near, far = (STRIPS if x < 0 else COTS)[2:6:3]
        side = 5.442-abs(x)
        end = min(y-near, far-y)
        if end > 0:
            side = min(side+2, hypot(max(side, 0), end))
        return min(y-.758, 13.751-y, side)

    def samples(low, high, edges):
        # Concentrate samples at the roll and leave the field sparse.
        stops = [low, high]
        for edge in edges:
            stops.extend(edge+i*.063 for i in range(-5,6) if low < edge+i*.063 < high)
        stops = sorted(set(stops))
        yield low
        for a, b in zip(stops, stops[1:]):
            n = ceil((b-a)/.21)
            for i in range(1,n+1):
                yield a+(b-a)*i/n

    xs = list(samples(-7.796, 7.705, [-7.442,-5.442,5.442,7.442]))
    ys = list(samples(.549, 14.05, [.758,STRIPS[2],COTS[2],COTS[5],13.751]))
    points, faces, uv = [], [], []
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):
            f = max(0, 1-max(0,distance(x,y))/.315)
            points.append((x,y,10.906-.084*f*f))
            uv.append((x*.40,y*.40))
            if i and j:
                k = len(points)-1
                faces.append((k-len(xs)-1,k-1,k,k-len(xs)))
    mesh_object('Continuous plaster', points, faces, uv, ['rs_skimming'], parent)
