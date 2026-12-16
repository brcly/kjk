"""Editable cabin banquettes and a single prop-space swivel seat for KJK."""
from math import ceil, cos, exp, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section, SWATCHES
from blender_leather import tooling


def cushion(section, name, place, depth, seed, compression, lumbar=False):
    """A crowned contact patch with a rolled, piped perimeter and closed skirt.

    place(u,v,h) maps a signed unit square and displacement in metres to the
    chair or curved shell. Keep the full stitch pattern on the contact face.
    """
    n = 36
    points, faces, coords = [], [], []
    def rounded(u, v):
        return u*(1-.046*v**10), v*(1-.046*u**10)

    for j in range(n+1):
        for i in range(n+1):
            u, v = i*2/n-1, j*2/n-1
            a,b = rounded(u,v)
            crown = (1-u*u)*(1-v*v)
            h = .032*crown - compression*exp(-4.6*(u-.09*sin(seed))**2-5*(v-.1)**2)
            if lumbar:
                h += .018*(1-u*u)*exp(-8*(v+.46)**2)
                h -= .009*(1-u*u)*exp(-130*(v+.05)**2)
            # A few tapered stress folds, converging toward the inside.
            for side in (-1,1):
                for k in range(3):
                    t = 1-side*u
                    offset = .59*(k-1)+.132*sin(seed+3*k+side)
                    fold = v-offset*(1-.63*t)-.031*sin(9*t+k)
                    h -= .013*exp(-4*t-210*fold**2)
                    h += .005*exp(-5*t-260*(fold-.077)**2)
                h += .0035*sin(23*u+seed+v*4)*exp(-8*(1-side*v))
            points.append(place(.886*a,.886*b,h))
            coords.append((.5+.47*u, .5+.47*v))
            k = len(points)-1
            if i and j:
                faces.append((k-n-2, k-n-1, k, k-1))
    border = list(range(n))
    border += [n+j*(n+1) for j in range(n)]
    border += [n*(n+1)+i for i in range(n,0,-1)]
    border += [j*(n+1) for j in range(n,0,-1)]
    # Integral raised welt follows both the curve and the seat's rake.
    profile = [(.933,-.003),(.968,-.011),(.982,-.02),(.983,-.026),
               (.998,-.028),(1.,-.032),(.995,-.036),(.981,-.038),
               (.979,-depth+.021),(.95,-depth+.005),(.875,-depth)]
    previous = border
    for radius,z in profile:
        ring = []
        for index in border:
            a,b = rounded(index%(n+1)*2/n-1, index//(n+1)*2/n-1)
            ring.append(len(points))
            points.append(place(a*radius,b*radius,z))
            coords.append((.5+.475*a*radius,.5+.475*b*radius))
        for j in range(len(ring)):
            faces.append((previous[j-1], previous[j], ring[j], ring[j-1]))
        previous = ring
    # A single n-gon triangulates poorly on the bent underside.
    center = len(points)
    points.append(place(0,0,-depth))
    coords.append((.5,.5))
    faces.extend((center,previous[j],previous[j-1]) for j in range(len(previous)))
    obj = section.solid(name, 'hide', points, faces, 0)
    mesh = obj.data
    mesh.materials.append(bpy.data.materials['rs_welt'])
    uv = mesh.uv_layers.active.data
    for face in mesh.polygons:
        face.use_smooth = face.loop_total == 4
        row = (face.index-n*n)//len(border)
        if 4 <= row <= 6:
            face.material_index = 1
        for k in face.loop_indices:
            idx = mesh.loops[k].vertex_index
            if face.loop_total == 3:
                uv[k].uv = points[idx][:2] if not lumbar else (points[idx][0]+points[idx][1], points[idx][2])
            elif row < 0:
                uv[k].uv = coords[idx]
            else:
                # Use an unstitched area along the sides. Map the wrap by
                # distance around the perimeter and height down the skirt.
                along = (face.index-n*n)%len(border)
                where = (idx-(n+1)**2)%len(border) if idx >= (n+1)**2 else border.index(idx)
                depth_index = (idx-(n+1)**2)//len(border) if idx >= (n+1)**2 else -1
                travel = along if where == along else along-1
                h = profile[depth_index][1] if depth_index >= 0 else 0
                uv[k].uv = (.5+((travel%n)/n-.5)*.75, .79+h*3)


def banquette(parent, side):
    # Origin centered between the ends of the two arcs. The seat faces
    # the sleeping area. Use the original 0.998 m central opening.
    def bend(angle, radius, z):
        return (side*(.499+radius*sin(angle)),radius*cos(angle),z)

    base = Section(parent, 'Lower rail and floor lighting')
    shell = Section(parent, 'Seat shell')
    endcap = Section(parent, 'End caps')
    pads = Section(parent, 'Leather inserts')
    def rail(section, name, mat, radius, z, d, h, edge, start=.024, end=pi/2-.024):
        count = max(1,ceil((end-start)*radius/.065))
        points, faces = [], []
        for i in range(count+1):
            a = start+(end-start)*i/count
            points.extend(bend(a, radius+u*d/2, z+v*h/2)
                          for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)])
            if i:
                for j in range(4):
                    a,b = (i-1)*4+j,(i-1)*4+(j+1)%4
                    faces.append((a,b,b+4,a+4))
        faces.extend([(0,1,2,3),tuple(range(count*4,count*4+4))])
        return section.solid(name, mat, points, faces, edge)

    # Seat the rubber foot on the -1.317 m plate without moving the bumper.
    rail(base,'Recessed foot','seal',1.806,-1.2585,.841,.117,.015)
    rail(base,'Chassis','iron',1.802,-1.092,.791,.195,.018)
    rail(base,'Rubber bumper','seal',1.804,-1.189,.842,.022,.006)
    rail(base,'Lower bead','rim',1.804,-1.161,.829,.016,.005)
    rail(base,'Seat tray','oxide',1.793,-.952,.913,.154,.018)
    rail(base,'Brushed edge','rim',1.792,-1.016,.924,.024,.009)
    rail(base,'Inner reveal','seal',1.354,-.907,.047,.046,.007)
    rail(shell,'Backbone','iron',2.143,-.637,.196,.686,.043)
    rail(shell,'Crown trim','rim',2.101,-.304,.282,.039,.013)
    rail(shell,'Top pad','seal',2.104,-.277,.266,.055,.024)
    rail(shell,'Crown inlay','alloy',2.106,-.249,.055,.006,.002)
    for i in range(5):
        pitch = pi/10
        mid = pitch*(i+.5)
        a,b = max(.026,i*pitch+.011),min(pi/2-.026,(i+1)*pitch-.011)
        rail(shell,'Outer raised panel','alloy',2.239,-.623,.036,.538,.015,a,b)
        rail(shell,'Rear panel inset','seal',2.257,-.622,.017,.427,.007,a+.014,b-.014)
        rail(shell,'Panel return','iron',2.266,-.571,.019,.292,.008,a+.025,b-.025)
        rail(shell,'Registration stripe','rim',2.267,-.769,.011,.018,.004,a+.031,b-.031)
        for j in range(3):
            rail(shell,'Air return','seal',2.276,-.524-.045*j,.014,.018,.005,
                 mid-.078+j*.009,mid+.078-j*.009)
        rail(base,'Kick panel','alloy',1.404,-1.09,.029,.1,.012,a,b)
        rail(base,'Shadow line','seal',1.388,-1.09,.012,.046,.005,mid-.096,mid+.096)
        if i:
            rail(shell,'Expansion rib','alloy',2.245,-.612,.056,.576,.015,
                 i*pitch-.01,i*pitch+.01)
        def seat(u,v,h):
            return bend(mid+u*(pitch/2-.003),1.633+.302*v,-.764-.012*v+h)
        def back(u,v,h):
            return bend(mid+u*(pitch/2-.0025),1.93+.047*v-h,-.562+.237*v+.08*h)
        seed = i*2.8+side*1.7
        cushion(pads,'Seat %02d'%(i+1),seat,.139,seed,.044+.008*cos(seed))
        cushion(pads,'Back %02d'%(i+1),back,.142,seed+1,.018,True)
    for end in (False,True):
        def cap(name,mat,r,z,d,h,edge,length):
            # Project each layer past its backing, stopping on the aisle boundary.
            reveal = (.063-length)*2.2
            a,b = (pi/2-.065,pi/2-reveal) if end else (reveal,.065)
            rail(endcap,name,mat,r,z,d,h,edge,a,b)
        # Keep the return behind the upright instead of sharing its end
        # plane. Terminate it inside the casting, clear of the outer skin.
        cap('End casting','hull',2.122,-.752,.265,.856,.038,.056)
        cap('Tray return','oxide',1.690,-.951,.700,.152,.014,.054)
        cap('Skid','seal',1.805,-1.256,.833,.109,.013,.056)
        cap('Light bezel','iron',2.117,-.601,.166,.517,.022,.058)
        cap('Ribbed lens','read',2.114,-.606,.091,.383,.014,.061)
        cap('End sill','iron',1.758,-1.035,.775,.258,.024,.057)
        for i in range(3):
            cap('Vent housing','alloy',1.755,-1.112+.073*i,.651,.062,.009,.06)
            cap('Marker light','white',1.755,-1.112+.073*i,.538,.029,.006,.063)


def swivel(parent):
    base = Section(parent,'Gimbal and skid')
    shell = Section(parent,'Bent shell')
    pads = Section(parent,'Chair pads')
    box = shell.box
    base.box('Mounting plate','iron',0,0,.03,.419,.396,.074,.029)
    def circular(name,mat,r,z,h,edge):
        count = 32
        points = [(r*cos(i*pi*2/count),r*sin(i*pi*2/count),level)
                  for level in (z,z+h) for i in range(count)]
        faces = [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
        faces += [tuple(range(count)),tuple(range(count,2*count))]
        base.solid(name,mat,points,faces,edge)
    circular('Turntable','alloy',.187,.059,.042,.009)
    circular('Isolator','seal',.151,.092,.054,.011)
    circular('Swivel shaft','rim',.073,.113,.201,.007)
    for i in range(4):
        circular('Gaiter','seal',.099,.126+i*.021,.019,.006)
    circular('Collar','iron',.132,.273,.073,.013)
    circular('Bearing','rim',.137,.318,.018,.005)
    box('Cushion pan','hull',-.006,0,.373,.464,.423,.091,.038)
    box('Lower bead','iron',-.011,0,.404,.449,.421,.03,.013)
    box('Hinge post','iron',.168,0,.521,.082,.287,.353,.026)
    box('Return','rim',.208,0,.532,.021,.206,.222,.009)
    box('Upright','hull',.19,0,.803,.078,.428,.444,.038)
    box('Back insert','oxide',.228,0,.814,.027,.347,.322,.012)
    box('Access cover','iron',.241,0,.802,.016,.289,.227,.007)
    for i in range(4):
        box('Slot','seal',.249,0,.76+i*.032,.008,.207,.016,.003)
    for sign in (-1,1):
        box('Hinge lug','alloy',.157,sign*.158,.53,.096,.057,.218,.016)
        for name,mat,r,length in [('Pivot','iron',.04,.017),('Retainer','rim',.026,.021)]:
            base.knob(name,mat,.157,sign*.18-(length if sign<0 else 0),.507,r,length,24)
    def seat(u,v,h):
        return (-.037+.201*v,.201*u,.495+h)
    def back(u,v,h):
        return (.084+.016*v+.019*(1-u*u)-h,.198*u,.806+.199*v)
    cushion(pads,'Seat insert',seat,.101,.8,.032)
    cushion(pads,'Lumbar pad',back,.081,2.3,.013,True)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Cabin seats'
    scene.unit_settings.system = 'METRIC'
    for name, code in {**SWATCHES, 'hide':'495d75', 'welt':'394859','white':'c7e4eb'}.items():
        mat = bpy.data.materials.new('rs_'+name)
        mat.diffuse_color = (*[(v/255)**2.2 for v in bytes.fromhex(code)],1.)
    seats = bpy.data.collections.new('Banquettes')
    scene.collection.children.link(seats)
    for side,label in [(-1,'Port'),(1,'Starboard')]:
        parent = bpy.data.collections.new(label)
        seats.children.link(parent)
        banquette(parent,side)
    # A separate scene keeps the chair at the original prop origin. KJK
    # instances it at three existing anchors with their own orientations.
    prop = bpy.data.scenes.new('Desk chair')
    prop.unit_settings.system = 'METRIC'
    chair = bpy.data.collections.new('Swivel')
    prop.collection.children.link(chair)
    swivel(chair)
    tooling()
    bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.shading.color_type = 'MATERIAL'
            view.shading.show_cavity = True
            view.overlay.show_overlays = False
            view.region_3d.view_distance = 5.4
            view.region_3d.view_location = (0,1.18,-.72)
            view.region_3d.view_rotation = Vector((1,-6,3)).to_track_quat('Z','Y')
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--')+1]))
