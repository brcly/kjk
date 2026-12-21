"""Build editable ceiling instruments and curved wall liners in room space."""
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section, SWATCHES
from cabin_layout import INSTRUMENTS, crown_covers
from hull import (AFT, ARCH_BAYS, CX, FORE, LOCKER_BAY, STATION, hull_surface,
                  locker_banks, locker_section)


class Bay(Section):
    """Solid pressings developed in (section distance, length) coordinates."""

    def __init__(self, parent, name, side):
        super().__init__(parent, name)
        self.side = side

    knots = STATION

    def surface(self, s, y, d):
        return hull_surface(self.side, s, y, d)[0]

    def plate(self, name, mat, a, b, lo, hi, face, back, edge=.006, cut=0, *, pitch=None):
        # Positive face distances stand proud of the pressure skin. Follow
        # the same change of slope at each station as the structural ribs.
        def span(u, v, knots, clip=0):
            inset = max(.008, edge*1.8)
            mid = [k for k in knots if u+clip+inset < k < v-clip-inset]
            return [u, u+clip, *mid, v-clip, v] if clip else [u, *mid, v]

        if not (a < b and lo < hi and face > back and 2*cut < min(b-a, hi-lo)):
            raise ValueError(name)
        ss = span(a, b, self.knots, cut)
        # Exposed arches need lighting samples away from their buried seams.
        def samples(knots):
            if not pitch or cut:
                return knots
            result = [knots[0]]
            for u,v in zip(knots, knots[1:]):
                n = max(1, round((v-u)/pitch))
                result.extend(u+(v-u)*i/n for i in range(1,n+1))
            return result
        ss, yy = samples(ss), samples([lo, hi])
        # Match the radiused fields in finishes.py. Sample their shoulders
        # in door UV space, retaining every structural change of slope.
        pressed = mat in ('locker','kick')
        if pressed:
            # Section distance increases down the door, texture t increases up.
            aspect, cy, rx, ry, radius = ((1.03,1-.446,.189,.207,.154) if mat == 'kick'
                                           else (1,.5,.174,.212,.133))

            def shoulder(knots, start, length, center, half, scale):
                result = list(knots)
                for sign in (-1,1):
                    for inset in (0,.013,.028,.049,.077,.11,radius):
                        u = center+sign*(half+radius-inset)/scale
                        k = start+u*length
                        if min(abs(v-k) for v in result) > .005:
                            result.append(k)
                return sorted(result)

            ss = shoulder(ss, a, b-a, cy, ry, 1)
            yy = shoulder(yy, lo, hi-lo, .5, rx, aspect)
        s, y, d = np.meshgrid(ss, yy, [-face, -back], indexing='ij')
        if pressed:
            xdist = np.maximum(abs((y[:,:,0]-lo)/(hi-lo)-.5)*aspect-rx,0)
            ydist = np.maximum(abs((s[:,:,0]-a)/(b-a)-cy)-ry,0)
            roll = np.clip((radius-np.hypot(xdist,ydist))/.028,0,1)
            d[:,:,0] += .016*roll**2*(3-2*roll)
        if cut:
            y[[0,-1]] = lo+cut+(y[[0,-1]]-lo)*(1-2*cut/(hi-lo))
        points = self.surface(s, y, d)
        ids = np.arange(s.size).reshape(s.shape)
        faces = []
        for axis in range(3):
            for end in (0, -1):
                grid = ids.take(end, axis)
                faces.extend(zip(grid[:-1,:-1].flat, grid[:-1,1:].flat,
                                 grid[1:,1:].flat, grid[1:,:-1].flat))
        obj = self.solid(name, mat, points.reshape(-1, 3), faces, edge)
        if pressed:
            # The press is already rolled. Only bevel the outside of the door.
            for mod in obj.modifiers:
                if mod.type == 'BEVEL':
                    mod.angle_limit = np.deg2rad(65)
        mesh = obj.data
        uv = mesh.uv_layers.active.data
        # Unroll the visible skin in metres. The authored locker textures
        # span one complete door, independent of the bay width.
        for poly in mesh.polygons:
            if len({v%2 for v in poly.vertices}) > 1:
                continue
            for index in poly.loop_indices:
                k = mesh.loops[index].vertex_index
                u, v = s.flat[k], y.flat[k]
                if mat == 'arch':
                    uv[index].uv = ((v-lo)/(hi-lo), u/1.53)
                elif mat in ('lens', 'diffuser'):
                    uv[index].uv = ((u-a)/(b-a), (v-lo)/(hi-lo))
                elif mat in ('locker', 'belt', 'kick'):
                    uv[index].uv = ((v-lo)/(hi-lo), (u-a)/(b-a))
                else:
                    uv[index].uv = (u, v)
        return obj

    def stud(self, s, y, base, r=.019):
        # A dark hexagonal socket inside a turned metal collar.
        for mat, n, radius, z in [('rim', 12, r, base+.008), ('seal', 6, r*.49, base+.010)]:
            outline = [(s+radius*cos(tau*i/n), y+radius*sin(tau*i/n),
                        -depth) for depth in (base-.002, z) for i in range(n)]
            points, _ = hull_surface(self.side, *np.array(outline).T)
            faces = [tuple(range(n)), tuple(range(n, n*2))]
            faces += [(j, (j+1)%n, (j+1)%n+n, j+n) for j in range(n)]
            self.solid('Socket' if n == 6 else 'Captive screw', mat, points, faces, .0016)


class Instrument(Section):
    """Use the same face layout across the four slightly different socket widths."""

    def __init__(self, parent, pattern, x, y, width):
        super().__init__(parent, 'Instrument '+pattern, (x, y, 2.036), rake=-90)
        self.frame = self.frame @ Matrix.Rotation(-tau/4, 4, 'Y')
        self.scale = width/.635

    def solid(self, name, mat, points, faces, edge=.005, artwork=False):
        # Seen from the aisle, up is -X and right is -Y. Reflect the layout
        # before Section calculates outward normals and bevels.
        points = [(-u*self.scale, depth, v) for u, depth, v in points]
        return super().solid(name, mat, points, faces, edge, artwork)


def instrument(parent, pattern, x, y, width):
    panel = Instrument(parent, pattern, x, y, width)
    box = panel.box
    box('Face plate '+pattern, 'ivory', 0,-.021,0,.635,.042,1.36,.008)
    for sign in (-1, 1):
        box('Runner', 'alloy', sign*.288,.004,0,.022,.018,1.346,.004)
        box('Rolled rail', 'pearl', sign*.301,.012,0,.021,.032,1.34,.005)
        for z in (-.633,.633):
            panel.bolt(sign*.26, 0, z)

    def window(name, u, v, w, h):
        # Seat the dark face behind a raised lip with an actual opening.
        def rect(d):
            return [(u+a*(w/2+d), v+b*(h/2+d))
                    for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
        panel.rim('Window bezel', 'alloy', rect(.010), rect(0), -.003,.017,.003)
        box(name, 'seal', u,.004,v,w+.004,.014,h+.004,.003)

    def pilot(u, v):
        panel.knob('Pilot collar', 'iron', u,.010,v,.021,.007,10)
        panel.knob('Pilot glass', 'cove', u,.016,v,.014,.007,10)

    def tab(u, v, amber=False):
        box('Spring clip', 'iron', u,.003,v,.17,.011,.036,.004)
        box('Release', 'pearl', u,.011,v,.155,.016,.026,.004)
        if amber:
            box('Amber insert', 'lamp', u+.016,.019,v,.067,.006,.021,.002)

    if pattern == 'A':
        window('Split display', -.008,-.151,.475,.223)
        box('Display mullion', 'alloy', .163,.014,-.151,.013,.015,.224,.003)
        for u,v in ((-.104,-.069),(-.104,-.114),(.2,-.232)):
            pilot(u, v)
        for i in range(3):
            u = .005+i*.089
            window('Indicator column', u,.216,.059,.314)
            if i < 2:
                pilot(u,.344)
        pilot(.005,.253)
        window('Upper port', .127,.514,.17,.152)
        box('Partition', 'pearl', .158,.014,.514,.012,.017,.154,.003)
        window('Keyway', -.113,.514,.042,.151)
        for i in range(4):
            panel.bolt(-.225,0,.63-i*.052)
        box('Access lid', 'hull', -.145,.007,.321,.207,.02,.135,.006)
        box('Amber flag', 'lamp', -.195,.003,.139,.048,.013,.072,.004)
        for v in (.216,.068,.018):
            tab(-.149,v)
        for i in range(3):
            v = -.342-i*.074
            box('Pull socket','alloy',-.008,.004,v,.401,.014,.063,.005)
            box('Handle recess','seal',-.008,.013,v,.161,.012,.042,.004)
            panel.bolt(.147,.011,v)
        for v in (-.587,-.638):
            tab(.097,v)
            panel.bolt(-.092,0,v)
    elif pattern == 'B':
        window('Upper display', -.008,.54,.439,.217)
        box('Header', 'pearl', -.008,.012,.591,.44,.018,.013,.003)
        box('Divider', 'alloy', .148,.012,.507,.014,.018,.155,.003)
        for v in (.56,.508,.456):
            pilot(.093,v)
        for i in range(3):
            window('Indicator column', -.201+i*.085,.205,.053,.315)
        window('Tall display', .12,.002,.171,.728)
        for v in (.274,.22,-.13):
            pilot(.16,v)
        for u in (.083,.158):
            box('Reset key','pearl',u,.017,-.29,.036,.019,.065,.005)
        window('Pilot pair', .12,-.439,.171,.092)
        for v in (-.418,-.461):
            pilot(.16,v)
        window('Interlock pair', .12,-.58,.171,.126)
        for v in (-.554,-.607):
            box('Interlock','enamel',.12,.015,v,.088,.017,.034,.006)
            box('Key slot','seal',.12,.024,v,.036,.006,.01,.002)
        for v in (-.04,-.087,-.365,-.412,-.459,-.506):
            tab(-.163,v,v in (-.365,-.412))
        for v in (-.04,-.093,-.146,-.555,-.608):
            panel.bolt(-.056,0,v)
    else:
        raise ValueError(pattern)


def inset_covers(points, coords, faces, tile):
    """Cut the front skin and follow its plane, even on the sloped shoulders."""
    # Derive the plane from the actual lip corners. Projecting the centres
    # onto the curved hull instead would bow the rigid lids off their seats.
    rim = [8, 9, 10, 11]
    p, q, _, r = (Vector(points[i]) for i in rim)
    origin, u, _, v = (Vector(coords[i]) for i in rim)
    across = (q-p)/(u.y-origin.y)
    along = (r-p)/(v.x-origin.x)
    inward = across.cross(along).normalized()
    if inward.z < 0:
        inward.negate()
    row, col = divmod(tile, 3)
    holes = []
    for left, top, right, bottom in crown_covers(tile):
        # Cross-section in mm from the painted shoulder to the bottom of
        # the joint, then back to a recessed lid with a rolled edge.
        previous = None
        for offset, depth in ((-10, 0), (-4, 4), (-2, 15), (2, 15), (3, 9), (7, 6)):
            # Convert mm to hundredths of a tile across the 3×3 atlas.
            du = offset * .3 / along.length
            dv = offset * .3 / across.length
            x0, x1 = left+du, right-du
            y0, y1 = top+dv, bottom-dv
            cut = 2 - .3*(du+dv)
            ring = []
            for x, y in ((x0,y0), (x1-cut,y0), (x1,y0+cut), (x1,y1), (x0,y1)):
                uv = Vector(((col+x/100)/3, 1-(row+y/100)/3))
                a, b = uv-origin
                if not (0 < a/(v.x-origin.x) < 1 and 0 < b/(u.y-origin.y) < 1):
                    raise ValueError('Ceiling cover crosses the sheet bevel')
                ring.append(len(points))
                coords.append(tuple(uv))
                points.append(tuple(p + along*a + across*b + inward*(depth*.001)))
            if previous is None:
                holes.append(ring)
            else:
                for j in range(len(ring)):
                    faces.append((previous[j-1], previous[j], ring[j], ring[j-1]))
            previous = ring
        faces.append(ring)

    # Triangulate only the surrounding sheet. Share the boundary vertices
    # with the returns so no coplanar face remains across the opening.
    ids = rim + [i for hole in holes for i in hole]
    loops = [[ids.index(i) for i in reversed(hole)] for hole in holes]
    _, _, tris, sources, _, inside = delaunay_2d_cdt(
        [Vector(coords[i]) for i in ids], [], loops, 0, 1e-7)
    if any(len(s) != 1 for s in sources) or len(sources) != len(ids):
        raise ValueError('Intersecting ceiling cover rims')
    for tri, owner in zip(tris, inside):
        if not owner:
            faces.append(tuple(ids[sources[i][0]] for i in tri))


def pressing(bay, name, start, stop, lo, hi, tile, socket=None):
    """Press each sheet into a broad chamfer, then back up to the instrument."""
    def contour(a, b, left, right):
        return [(a,left), (b,left), (b,right), (a,right)]

    side = bay.side
    border = .065
    outer = contour(start, stop, lo, hi)
    lip = contour(start+border, stop-border, lo+border, hi-border)
    rings = [(outer,-.027), (outer,.043), (lip,.164)]
    if socket:
        x, y, width = socket
        offset = abs(x-CX)
        half = width/2+.006
        if not (start+border < offset-.686 < offset+.686 < stop-border
                and lo+border < y-half < y+half < hi-border):
            raise ValueError('Instrument crosses crown seam')
        inner = contour(offset-.686, offset+.686, y-half, y+half)
        rings.extend(((inner,.077), (inner,-.027)))
        bay.box('Socket backing', 'iron', x,y,2.089,1.42,width+.055,.058,.006)

    points, coords = [], []
    for i, (ring, depth) in enumerate(rings):
        for s, v in ring:
            # Carry both outer edges into the curved shoulders. The socket
            # itself stays planar, so the rigid plate clears all four cheeks.
            if i < 3:
                p, _ = hull_surface(side, s, v, -depth)
                points.append(p)
            else:
                points.append((CX+side*s, v, 2.13-depth))
            # Atlas read from the aisle looking up, with the bunks on the
            # right. All the dies face the same way across the centre seam.
            u = (hi-v)/(hi-lo)
            t = (s-start)/(stop-start)
            row, col = divmod(tile, 3)
            coords.append(((col+u)/3, 1-(row+(t if side > 0 else 1-t))/3))
    faces = []
    for i in range(len(rings) if socket else len(rings)-1):
        a, b = i*4, (i+1)%len(rings)*4
        for j in range(4):
            k = (j+1)%4
            faces.append((a+j,a+k,b+k,b+j))
    if not socket:
        faces.append((0,1,2,3))
        inset_covers(points, coords, faces, tile)
    obj = bay.solid(name, 'crown', points, faces, .007)
    if not socket:
        # The seam profile already has its own millimetre-scale bevels.
        outer = obj.vertex_groups.new(name='Sheet edges')
        outer.add(list(range(12)), 1, 'REPLACE')
        bevel = obj.modifiers['Rolled edge']
        bevel.limit_method = 'VGROUP'
        bevel.vertex_group = outer.name
    mesh = obj.data
    # One continuous stamp per panel. Keep the depth UV on vertical returns.
    uv = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        if len({coords[k] for k in poly.vertices}) < 3:
            continue
        poly.use_smooth = False
        for index in poly.loop_indices:
            uv[index].uv = coords[mesh.loops[index].vertex_index]


def ceiling(parent):
    """Three pressure bays supported by the burgundy transverse frames."""
    for side in (-1, 1):
        frame = Bay(parent, 'Roof liner', side)
        p = frame.plate
        p('Backing', 'alloy', 0,4.537,FORE-.1,AFT+.1,-.012,-.106,.004)
        p('Window header', 'frame', 4.085,4.533,FORE,AFT,.046,-.064,.016)
        for y in (FORE+.082,AFT-.101):
            p('End flange','frame',0,4.526,y-.114,y+.114,.107,-.057,.015)
            p('Rolled lip','rim',0,4.532,y-.024,y+.024,.125,.097,.008)

    # The arch collection owns the entire painted span and light well.
    # Keep the four ceiling instruments in their surveyed sockets.
    first, middle, last = ARCH_BAYS
    spans = ((FORE+.197,-5.411,first[0]), (first[2],-.235,middle[0]),
             (middle[2],4.822,last[0]))
    # Dies follow the original alternation across the aisle. Reserve the
    # last atlas row for cutouts, with no seams across the opening.
    remaining = list(INSTRUMENTS)
    for i, seams in enumerate(spans):
        for side in (-1, 1):
            bay = Bay(parent, 'Ceiling bay %d'%(i+1), side)
            for j, (left,right) in enumerate(zip(seams,seams[1:])):
                a,b = left+.018,right-.018
                column = (j + i - 1) % 3
                outside = column + (3 if side < 0 else 0)
                pressing(bay,'Shoulder liner',2.098,4.078,a,b,outside)
                fitted = [item for item in remaining
                          if (item[1]-CX)*side > 0 and a < item[2] < b]
                if fitted:
                    (pattern,x,y,width), = fitted
                    pressing(bay,'Sloped instrument seat',.018,2.062,a,b,6+i,(x,y,width))
                    instrument(parent,pattern,x,y,width)
                    remaining.remove(fitted[0])
                else:
                    inner = column + (3 if side > 0 else 0)
                    pressing(bay,'Crown panel',.018,2.062,a,b,inner)
    if remaining:
        raise ValueError('Unplaced instruments: %s' % remaining)


def service_run(bay, lo, hi):
    """A single recessed pipe tray between structural frames, across the panel seams."""
    side = bay.side
    span = hi-lo
    center = (lo+hi)/2
    box = bay.box
    # Work in radius from the aisle. The front of the retaining lips is
    # at 5.09 m, with the pipes behind them and the skin at 5.22 m.
    def x(radius):
        return CX + side*radius

    box('Service well','seal',x(5.231),center,.238,.068,span,.422,.006)
    for z in (.052,.421):
        box('Folded return','iron',x(5.165),center,z,.135,span,.035,.004)
        box('Tray lip','alloy',x(5.102),center,z,.024,span,.048,.004)
    for y in (lo+.033,hi-.033):
        box('Feedthrough','iron',x(5.17),y,.237,.147,.068,.342,.008)

    def tube(name, mat, y0, y1, z, radius, depth):
        if not (lo < y0 < y1 < hi and .076 < z-radius and z+radius < .397
                and 5.125 < depth-radius and depth+radius < 5.185):
            raise ValueError(f'{name} outside service tray')
        # The feeds hide both ends. Give the vertex bake exposed samples
        # along the barrel, including the middle of each sleeve.
        rows = np.linspace(y0, y1, max(2 if name == 'Ferrule' else 3, 1+round((y1-y0)/.11)))
        facets = 10 if name == 'Conduit' else 8
        ring = [(x(depth)+radius*cos(a*tau/facets), z+radius*sin(a*tau/facets))
                for a in range(facets)]
        points = [(u,y,v) for y in rows for u,v in ring]
        faces = [list(range(facets)), list(range(len(points)-facets, len(points)))]
        for base in range(0, len(points)-facets, facets):
            for a in range(facets):
                i, j = base+a, base+(a+1)%facets
                faces.append((i, j, j+facets, i+facets))
        obj = bay.solid(name, mat, points, faces, 0)
        for face in obj.data.polygons:
            face.use_smooth = abs(face.normal.y) < .5

    # The original has alternating diameters and clustered joints. Centre
    # the supports on the continuous run, independent of the door pitch.
    count = max(3, round(span/.55))
    pitch = (span-.14)/count
    for j in range(1,count):
        y = lo+.07+j*pitch
        box('Saddle','iron',x(5.19),y,.237,.034,.056,.337,.004)
        # Short offset straps retain groups of lines. Leave the service
        # joints exposed rather than putting a full-height bar over them.
        for k,(z,h) in enumerate(((.129,.103),(.242,.103),(.351,.096))):
            offset = (-.013,.012,-.006)[k]
            box('Keeper','alloy',x(5.136),y+offset,z,.014,.015,h,.003)
            for end in (-1,1):
                box('Return lug','iron',x(5.16),y+offset,z+end*(h/2-.003),
                    .058,.015,.006,.001)
        for z in (.052,.421):
            bay.profile('Keeper screw','iron',
                        [(y+.009*cos(a*tau/8), z+.009*sin(a*tau/8)) for a in range(8)],
                        x(5.09)-.004,x(5.09)+.004,0,across=True)
    # Fine lines and heavier feeds share the tray. Vary sleeve spacing in
    # small clusters as in the original detail. Diameters are inferred.
    lines = ((.094,.009), (.124,.011), (.158,.012), (.209,.010),
             (.239,.011), (.271,.009), (.317,.008), (.345,.010), (.378,.012))
    for i,(z,r) in enumerate(lines):
        depth = 5.158 + (i%2)*.003
        tube('Conduit','alloy' if i in (1,5) else 'conduit',lo+.043,hi-.043,z,r,depth)
        for j in range(count):
            if (j+i)%3 == 1 and i not in (2,6):
                continue
            y = lo+.07 + (j+(.21,.25,.78,.72,.24,.32,.76,.68,.26)[i])*pitch
            tube('Union','iron' if i%3 else 'alloy',y-.037,y+.037,z,r+.002,depth)
            for q in (y-.032,y+.032):
                tube('Ferrule','conduit',q-.005,q+.005,z,r+.003,depth)

    # A pair of short cross-feeds joins the runs in front of the pipes.
    # Seat both ends in fittings, with room behind for the unbroken lines.
    for j in range(count):
        for first,last,phase in ((0,3,.46),(4,8,.54)):
            y = lo+.07+(j+phase)*pitch
            bottom,top = lines[first][0],lines[last][0]
            for z in (bottom,top):
                box('Takeoff','alloy',x(5.145),y,z,.051,.038,.026,.004)
                box('Nut','conduit',x(5.121),y,z,.015,.024,.018,.002)
            ring = [(x(5.128)+.007*cos(a*tau/8), y+.007*sin(a*tau/8)) for a in range(8)]
            points = [(u,v,w) for w in (bottom,(bottom+top)/2,top) for u,v in ring]
            faces = [tuple(range(8)), tuple(range(16,24))]
            for i in range(16):
                k = i+1 if i%8 != 7 else i-7
                faces.append((i,k,k+8,i+8))
            branch = bay.solid('Cross feed','conduit',points,faces,0)
            for face in branch.data.polygons:
                face.use_smooth = abs(face.normal.z) < .5


class LockerWell(Bay):
    """A separate section outboard of the ribs, with a horizontal light shelf."""

    def __init__(self, parent, side, lo, hi, berth):
        super().__init__(parent, 'Recessed locker bank', side)
        self.knots, self.x = locker_section(side, berth)
        # Run the backing below the grating, including at the raised bunk end.
        self.plate('Backing','iron',.174,1.16,lo,hi,-.025,-.066,.005,pitch=.18)
        front = -5.397 if side < 0 else 4.837
        rear = self.x[0]+side*.081
        span = hi-lo
        mid = (hi+lo)/2
        self.box('Soffit','frame',(front+rear)/2,mid,-.16,
                 abs(rear-front),span,.066,.006)
        self.box('Drip edge','alloy',front,mid,-.18,.055,span,.049,.006)
        lamp = front + side*(.223 if side < 0 else .092)
        self.box('Lamp channel','iron',lamp,mid,-.201,.134,span-.114,.025,.005)
        self.box('Downlight','read',lamp,mid,-.215,.085,span-.185,.012,.004)
        # Return each cut end to the inside curve of the pier. The exposed
        # cheeks close the full distance from that curve to the back sheet.
        outline = [(rear,-.135),(front,-.135),
                   (front-side*.073,-.516),(front-side*.203,-.765),
                   (front-side*.419,-1.154),(rear,-1.154)]
        for end in (lo,hi):
            points = [(x,end+offset,z) for offset in (-.024,.024) for x,z in outline]
            n = len(outline)
            faces = [tuple(range(n)),tuple(range(n,2*n))]
            faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
            self.solid('Pier return','pearl',points,faces,.004)

    def surface(self, s, y, d):
        # Positive plate thickness projects into the room. Keep the door
        # skin on the measured curve, including across both changes of rake.
        x = np.interp(s, self.knots, self.x) + self.side*(d+.048)
        return np.stack((x,y,-s),-1)


def lockers(parent, side, lo, hi, count, *, berth=False):
    bay = Bay(parent, 'Lockers' if side > 0 else 'Window cabinets', side)
    p = bay.plate
    service_run(bay, lo, hi)
    pitch = (hi-lo)/count
    well = LockerWell(parent, side, lo, hi, berth) if (lo,hi) in locker_banks(side) else None
    for j in range(count):
        y = lo+(j+.5)*pitch
        a, b = y-pitch/2+.012, y+pitch/2-.012
        # The waist band ends at the light shelf over each recess.
        end = min(b+pitch,hi-.012)
        if well:
            if j%2 == 0:
                p('Waist rail','oxide',6.23,6.465,a,end,.052,-.068,.008,.012)
            for t in (6.246,6.362):
                p('Enamel rib','belt',t,t+.086,a+.061,b-.061,.075,.04,.005,.012)
            lower = well.plate
            s, sill = .19, well.knots[-1]-.061
            lower('Plinth','iron',s,well.knots[-1]+.013,a,b,.016,-.033,.01,.016)
            lower('Lower flange','alloy',s+.09,sill,a+.087,b-.087,.023,.006,.008,.018)
            lower('Lower door','kick',s+.104,sill-.013,a+.102,b-.102,.048,.017,.009,.018)
        else:
            if j%2 == 0:
                p('Waist rail','oxide',6.23,6.68,a,end,.052,-.029,.009,.023)
            for t in (6.269,6.47):
                p('Enamel rib','belt',t,t+.168,a+.061,b-.061,.075,.04,.012,.024)
            lower = p
            s, sill = 6.776, 7.397
            lower('Plinth','frame',s,7.766,a,b,.016,-.056,.014,.036)
            lower('Lower flange','alloy',s+.054,sill,a+.063,b-.063,.023,.006,.008,.024)
            lower('Lower door','kick',s+.068,sill-.013,a+.078,b-.078,.048,.017,.009,.024)
        if berth:
            # Beside the bunks the vented doors repeat below the windows.
            # Keep the pulls visible below the shelf from the central aisle.
            lower('Latch pocket','iron',s+.244,s+.306,y-.103,y+.103,.041,.024,.004,.014)
            lower('Pull','rim',s+.255,s+.281,y-.074,y+.074,.051,.036,.004)
            for row in range(4):
                h = s+.333+row*.107
                lower('Pressed rib','pearl',h,h+.069,y-.145,y+.145,.039,.025,.005,.011)
        else:
            for t in ((s+.312,s+.523) if well else (s+.211,s+.395)):
                lower('Recess','iron',t,t+.043,y-.052,y+.052,.039,.024,.004,.008)
                lower('Flush catch','alloy',t+.01,t+.038,y-.043,y+.043,.047,.035,.003)
        if side < 0:
            continue

        # Each pair has one shallow six-part pressing between the locker
        # cases and the ceiling. Keep a narrow shadow line around it.
        if j%2 == 0:
            end = min(b+pitch,hi-.012)
            p('Locker header','pearl',4.095,4.523,a,end,.070,.031,.007,.017)
            width = end-a
            for u,v in ((.025,.222),(.246,.754),(.778,.975)):
                for t in (4.132,4.326):
                    p('Header stamping','pearl',t,t+.151,a+width*u,a+width*v,
                      .079,.064,.004,.021)
            for v in (a+.058,end-.058):
                for t in (4.114,4.5):
                    bay.stud(t,v,.070,.009)
        # The wide upper doors follow the shell and end above the tray.
        p('Casing','alloy',4.534,5.839,a,b,.012,-.058,.01,.024)
        p('Upper door','locker',4.551,5.824,a+.016,b-.016,.031,.004,.011,.025)
        half = pitch*.173
        p('Latch cup','iron',4.807,4.926,y-half,y+half,.027,.009,.007,.024)
        p('Cup lining','seal',4.82,4.913,y-half+.014,y+half-.014,.034,.021,.004,.013)
        p('Folding pull','rim',4.835,4.876,y-half+.041,y+half-.041,.051,.028,.007)
        for row in range(4):
            t = 4.985+row*.145
            p('Pressed rib','pearl',t,t+.095,y-half-.012,y+half+.012,.022,.009,.005,.016)
        for v in (a+.065,b-.065):
            for t in (4.62,5.743):
                bay.stud(t,v,.031,.013)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Crew quarters'
    scene.unit_settings.system = 'METRIC'
    for mat, color in dict(SWATCHES, crown='a6bada', ivory='f9f7ee', conduit='9db1ca').items():
        surface = bpy.data.materials.new('rs_'+mat)
        surface.diffuse_color = (*[(c/255)**2.2 for c in bytes.fromhex(color)],1.)
    group = bpy.data.collections.new('Lining')
    scene.collection.children.link(group)
    ceiling(group)
    for i,(lo,hi) in enumerate(locker_banks(-1)):
        lockers(group, -1, lo, hi, 4, berth=i == 0)
    lockers(group, 1, FORE+.182, -4.66, 2)
    lockers(group, 1, *LOCKER_BAY, 4)
    bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.shading.color_type = 'MATERIAL'
            view.shading.show_cavity = True
            view.region_3d.view_distance = 14
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--')+1]).resolve())
