"""Build editable ceiling, air returns and curved wall liners in room space."""
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section, SWATCHES
from blender_republic import diffuser
from hull import AFT, CABINET_HALF, CABINET_TOP, CX, FORE, FRAMES, PORT_BAYS, STATION, hull_surface


class Bay(Section):
    """Solid pressings developed in (section distance, length) coordinates."""

    def __init__(self, parent, name, side):
        super().__init__(parent, name)
        self.side = side

    def plate(self, name, mat, a, b, lo, hi, face, back, edge=.006, cut=0):
        # Positive face distances stand proud of the pressure skin. Follow
        # the same change of slope at each station as the structural ribs.
        def span(u, v, knots, clip=0):
            inset = max(.008, edge*1.8)
            mid = [k for k in knots if u+clip+inset < k < v-clip-inset]
            return [u, u+clip, *mid, v-clip, v] if clip else [u, *mid, v]

        if not (a < b and lo < hi and face > back and 2*cut < min(b-a, hi-lo)):
            raise ValueError(name)
        flat = (self.side < 0 and a >= CABINET_TOP
                and max(abs(lo-PORT_BAYS[1]), abs(hi-PORT_BAYS[1])) <= CABINET_HALF)
        ss = span(a, b, () if flat else STATION, cut)
        s, y, d = np.meshgrid(ss, [lo, hi], [-face, -back], indexing='ij')
        if cut:
            y[[0,-1]] = lo+cut+(y[[0,-1]]-lo)*(1-2*cut/(hi-lo))
        points, _ = hull_surface(self.side, s, y, d)
        ids = np.arange(s.size).reshape(s.shape)
        faces = []
        for axis in range(3):
            for end in (0, -1):
                grid = ids.take(end, axis)
                faces.extend(zip(grid[:-1,:-1].flat, grid[:-1,1:].flat,
                                 grid[1:,1:].flat, grid[1:,:-1].flat))
        obj = self.solid(name, mat, points.reshape(-1, 3), faces, edge)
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
                elif mat == 'lens':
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


def air_main(parent, side):
    """A replaceable supply line in each ceiling bay, feeding the bunk manifold."""
    x = CX + side*1.036
    part = Section(parent, 'Port air supply' if side < 0 else 'Starboard return')
    z = 1.864
    # A sweep in the YZ plane. Each station carries its own tangent so the
    # elbow and swaged couplings share a circular bore at their joins.
    def pipe(name, mat, path, offset=0, count=24):
        points, faces = [], []
        for j, (y, h, pitch, r) in enumerate(path):
            for i in range(count):
                a = tau*i/count
                points.append((x+offset+r*cos(a), y-r*sin(a)*sin(pitch),
                               h+r*sin(a)*cos(pitch)))
                if j:
                    u = (j-1)*count+i
                    v = (j-1)*count+(i+1)%count
                    faces.append((u, v, v+count, u+count))
        faces += [tuple(range(count)), tuple(range(len(points)-count, len(points)))]
        part.solid(name, mat, points, faces, .002)

    def sleeve(y, radius, length, mat, name):
        bevel = min(.009, length*.22)
        pipe(name, mat, [(y+d, z, 0, r) for d, r in [
            (-length/2, radius-.008), (-length/2+bevel, radius),
            (length/2-bevel, radius), (length/2, radius-.008)]])

    radius = .119 if side < 0 else .102
    bend = .256
    start = FORE+.61
    elbow = [(start, 1.223, tau/4, radius)]
    for angle in np.linspace(0, tau/4, 13):
        elbow.append((start+bend*(1-cos(angle)), z-bend+bend*sin(angle),
                      tau/4-angle, radius))
    pipe('Cast elbow', 'alloy', elbow+[(start+.41,z,0,radius)])
    # Rib seats hide the pipe ends. The exposed straight sections have
    # intermediate rings so the baked lighting can vary along the run.
    for i, (a,b) in enumerate(zip((start+.39,*FRAMES), (*FRAMES,AFT-.078))):
        skin = 'hull' if side < 0 else 'iron'
        pipe('Insulated trunk', skin, [(y,z,0,radius) for y in np.linspace(a,b,27)])
        for y in (a+.54, b-.54):
            sleeve(y, radius+.024, .134, 'iron', 'Flanged joint')
            for d in (-.052, .052):
                sleeve(y+d, radius+.031, .019, 'rim', 'Compression ring')
        # Paired bands identify the supply side on both the castings and hoses.
        if side < 0:
            for d, width in ((.696,.078), (.785,.036)):
                sleeve(a+d, radius+.004, width, 'ruby', 'Supply band')
        if i == 0:
            sleeve(a+.016, radius+.021, .092, 'rim', 'Elbow coupling')
        for y in ((a+b)/2, b):
            part.box('Suspension shoe','iron',x,y,2.013,.353,.166,.196,.021)
            sleeve(y,radius+.025,.101,'alloy','Suspension strap')
            part.box('Strap catch','rim',x,y,z-radius-.024,.089,.078,.024,.006)
        # The return carries the thin pressure sensing line on a separate clip.
        if side > 0:
            pipe('Pressure line','rim',[(y,z-.039,0,.027) for y in np.linspace(a,b,24)],
                 .189, 12)
            for y in (a+.54, (a+b)/2, b-.54):
                part.box('Side clip','alloy',x+.159,y,z-.039,.142,.063,.083,.012)
    if side > 0:
        part.box('Pressure tap','iron',x+.143,start+.43,z-.039,.165,.133,.111,.017)

    # A socket mounted on the shoulder of the original distribution column.
    part.box('Manifold seat','iron',x,FORE+.432,1.045,.385,.373,.592,.039)
    part.box('Filter housing','pearl',x,FORE+.61,1.034,.356,.338,.539,.041)
    part.box('Service recess','seal',x,FORE+.778,1.043,.257,.032,.385,.021)
    for j in range(5):
        part.box('Filter vane','alloy',x,FORE+.799,.942+j*.053,.207,.066,.026,.006)
    for i in range(3):
        part.box('Test window','lamp' if i == 0 and side < 0 else 'rim',
                 x+(i-1)*.061,FORE+.801,.889,.039,.022,.024,.004)
    for h, r, mat in [(1.307,radius+.031,'iron'), (1.36,radius+.025,'rim'),
                      (1.415,radius+.013,'ruby' if side < 0 else 'seal')]:
        pipe('Bend collar',mat,[(start,h+d,tau/4,r) for d in (-.019,.019)])


def ceiling(parent):
    center = Section(parent, 'Center conduit')
    center.box('Keel', 'iron', CX, .603, 2.138, .325, 15.43, .114, .018)
    spans = []
    for i, (start, stop) in enumerate(zip((FORE, *FRAMES), (*FRAMES, AFT))):
        lo = start+(.215 if i == 0 else .436)
        hi = stop-(.23 if i == 2 else .436)
        mid = (lo+hi)/2
        spans.append((lo, hi, mid))
        size = min(1, (hi-lo)/4.21)
        diffuser(parent, (CX, mid, 2.13), size)
        # Stop the raised trim at the outside of each conical bell.
        for a, b in ((start, mid-.622*size), (mid+.622*size, stop)):
            center.box('Raceway', 'alloy', CX, (a+b)/2, 2.083, .196, b-a-.012, .037, .014)
            center.box('Keyway', 'seal', CX, (a+b)/2, 2.057, .091, b-a-.028, .024, .008)
    for side in (-1, 1):
        air_main(parent, side)
        frame = Bay(parent, 'Longitudinal stringers', side)
        p = frame.plate
        p('Roof liner', 'iron', .104,4.537,FORE-.1,AFT+.1,-.049,-.125,.012)
        p('Lamp recess', 'seal', 1.471,2.131,FORE,AFT,.004,-.07)
        p('Cove', 'iron', 3.699,4.162,FORE,AFT,.032,-.067)
        p('Side wash', 'cove', 3.793,3.863,FORE,AFT,.049,.022,.007)
        p('Valance', 'rim', 3.885,3.963,FORE,AFT,.081,.013,.012)
        p('Window header', 'frame', 4.085,4.533,FORE,AFT,.046,-.064,.016)
        for y in (FORE+.082,AFT-.101):
            p('End flange','frame',.01,4.526,y-.114,y+.114,.107,-.057,.015)
            p('Polished bead','rim',.015,4.532,y-.024,y+.024,.135,.097,.008)
        for i, (lo, hi, mid) in enumerate(spans):
            bay = Bay(parent, 'Ceiling bay %d'%(i+1), side)
            p = bay.plate
            for j in range(3):
                a = lo+j*(hi-lo)/3+.009
                b = lo+(j+1)*(hi-lo)/3-.009
                p('Crown', 'pearl', .178,1.465,a,b,.018,-.063,.017,.059)
                p('Shoulder', 'hull', 2.137,3.691,a,b,.025,-.058,.021,.094)
                p('Lamp cradle','alloy',1.493,2.105,a,b,.034,-.013,.013,.035)
                p('Gasket','seal',1.626,1.977,a+.037,b-.037,.048,.026,.008,.051)
                p('Opal lens','white',1.719,1.888,a+.086,b-.086,.059,.035,.01,.032)
                for s in (1.656,1.951):
                    p('Reflector','rim',s-.019,s+.019,a+.06,b-.06,.078,.033,.008)
                for y in (a+.151,b-.151):
                    p('Lens clip','frame',1.588,2.014,y-.025,y+.025,.088,.028,.007)
                    bay.stud(1.629,y,.088,.015)
                p('Inspection hatch frame','alloy',2.318,3.482,a+.137,b-.137,.044,.014,.01,.097)
                p('Pressure seal','seal',2.35,3.45,a+.169,b-.169,.052,.034,.006,.08)
                if j == 1:
                    for k in range(11):
                        s = 2.407+.094*k
                        p('Exhaust slat','iron',s,s+.056,a+.211,b-.211,.102,.041,.011)
                    p('Vent brace','rim',2.361,3.45,mid-.022,mid+.022,.114,.047,.009)
                else:
                    p('Chamfered cover','pearl',2.37,3.43,a+.191,b-.191,.066,.042,.01,.073)
                    for y in (a+.264,b-.264):
                        p('Pressed flute','alloy',2.528,3.257,y-.022,y+.022,.079,.055,.006,.009)
                    p('Release','iron',3.279,3.38,(a+b)/2-.105,(a+b)/2+.105,.082,.056,.01,.023)
                    p('Latch','rim',3.297,3.33,(a+b)/2-.08,(a+b)/2+.08,.103,.077,.007)
                for y in (a+.089,b-.089):
                    for s in (.324,1.322,2.288,3.525):
                        bay.stud(s,y,.018 if s<2 else .025,.023)
                p('Header insert','alloy',4.143,4.445,a+.019,b-.019,.062,.034,.008,.045)
                for k in range(3):
                    s = 4.192+k*.067
                    p('Header slot','iron',s,s+.037,a+.112,b-.112,.074,.053,.004,.009)


def lockers(parent, side, lo, hi, count):
    bay = Bay(parent, 'Lockers' if side > 0 else 'Window cabinets', side)
    p = bay.plate
    pitch = (hi-lo)/count
    top, bottom = (6.25,6.602) if side > 0 else (6.272,6.627)
    if side > 0:
        p('Toe light seal','seal',6.693,6.752,lo,hi,.037,-.041)
        p('Toe light','read',6.704,6.726,lo+.078,hi-.078,.052,.028,.004)
    for j in range(count):
        y = lo+(j+.5)*pitch
        a, b = y-pitch/2+.012, y+pitch/2-.012
        if j%2 == 0:
            end = min(b+pitch,hi-.012)
            p('Crash rail','oxide',top,bottom,a,end,.039,-.03,.011,.042)
            p('Enamel insert','belt',top+.026,bottom-.026,a+.019,end-.019,.058,.029,.01,.033)
            for k in (a+.084,end-.084):
                p('Splice','iron',top+.086,bottom-.086,k-.028,k+.028,.069,.052,.005,.015)
                bay.stud((top+bottom)/2,k,.069,.017)
        s = CABINET_TOP if side < 0 else 6.776
        p('Plinth','hull',s,7.766,a,b,.016,-.056,.014,.05)
        p('Lower frame','alloy',s+.091,7.58,a+.084,b-.084,.038,.006,.011,.063)
        p('Lower door','kick',s+.117,7.554,a+.109,b-.109,.054,.029,.009,.051)
        p('Inset grip','seal',s+.202,s+.335,y-.136,y+.136,.068,.042,.006,.027)
        p('Handle','rim',s+.223,s+.27,y-.102,y+.102,.094,.061,.01)
        if side < 0:
            continue
        p('Casing','pearl',4.557,6.147,a,b,.019,-.057,.018,.073)
        p('Upper molding','alloy',4.653,4.814,a+.068,b-.068,.042,.008,.01,.037)
        p('Vent','iron',4.689,4.774,a+.111,b-.111,.056,.033,.008,.024)
        p('Gasket','seal',4.888,6.021,a+.05,b-.05,.049,.009,.014,.083)
        p('Rolled lip','alloy',4.909,6.001,a+.071,b-.071,.071,.041,.012,.076)
        p('Recessed door','locker',4.941,5.969,a+.098,b-.098,.084,.063,.009,.064)
        for row in range(4):
            h = 5.061+row*.074
            p('Vent throat','seal',h,h+.052,a+.176,b-.176,.094,.075,.006,.019)
            p('Vent hood','pearl',h-.007,h+.022,a+.167,b-.167,.119,.08,.005,.007)
        p('Latch cup','iron',5.638,5.861,y-.165,y+.165,.096,.072,.01,.044)
        p('Cup lining','seal',5.657,5.842,y-.141,y+.141,.105,.088,.007,.036)
        for sign in (-1,1):
            v = y+sign*.108
            p('Pivot','alloy',5.682,5.795,v-.021,v+.021,.145,.095,.009)
            bay.stud(5.919,y+sign*.191,.084,.016)
        p('Folding handle','rim',5.691,5.743,y-.12,y+.12,.159,.126,.012)
        p('Indicator well','iron',5.424,5.534,y-.17,y+.17,.101,.079,.009,.026)
        for k in range(4):
            v = y+(k-1.5)*.072
            color = ('led' if j%3 == 0 else 'lamp') if k == j%4 else 'alloy'
            p('Status lens',color,5.452,5.506,v-.023,v+.023,.113,.091,.005)
        for h in (5.083,5.674):
            p('Hinge','iron',h,h+.176,a+.054,a+.123,.104,.063,.012)
            p('Barrel','rim',h+.023,h+.153,a+.068,a+.101,.122,.091,.009)
        for v in (a+.084,b-.084):
            bay.stud(4.603,v,.019)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Crew quarters'
    scene.unit_settings.system = 'METRIC'
    swatches = dict(SWATCHES, frame='454955', white='daf6fe', cove='a2e7ff',
                    kick='b0aea2', belt='842c29')
    for mat, color in swatches.items():
        surface = bpy.data.materials.new('rs_'+mat)
        surface.diffuse_color = (*[(c/255)**2.2 for c in bytes.fromhex(color)],1.)
    group = bpy.data.collections.new('Lining')
    scene.collection.children.link(group)
    ceiling(group)
    for y in PORT_BAYS:
        lockers(group, -1, max(FORE+.182, y-CABINET_HALF), y+CABINET_HALF, 4)
    for lo, hi in ((FORE+.182,-4.575), (FRAMES[1]+.424,AFT-.182)):
        lockers(group, 1, lo, hi, round((hi-lo)/.87))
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
