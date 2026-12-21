"""Editable cabin banquettes and the formed crew chair in prop space."""
from math import ceil, cos, exp, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section, SWATCHES
from blender_leather import tooling
from cabin_layout import AISLE_HALF, SEAT_HALF_DEPTH, SEAT_PITCH, SEAT_RADIUS, SEAT_ROLL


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
    obj = section.solid(name, 'hide' if lumbar else 'seat', points, faces, 0)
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


def armrest(section, side, outside):
    """Wrap one continuous bent glass panel inside a rolled metal shell.

    The cross-section is in radial distance and height. The face sits on
    the end plane of the arc, so both aisle ends stop at the same clearance.
    """
    outline = []
    def curve(a, b, c, d, count=8):
        a,b,c,d = map(Vector, (a,b,c,d))
        for i in range(count):
            t = i/count
            u = 1-t
            p = u**3*a + 3*t*u*u*b + 3*t*t*u*c + t**3*d
            tangent = (u*u*(b-a) + 2*u*t*(c-b) + t*t*(d-c)).normalized()
            outline.append((p, Vector((-tangent.y, tangent.x))))

    # Follow the foot, rolled top and lumbar hollow in one sweep.
    curve((1.44,-1.259),(1.61,-1.259),(1.91,-1.259),(2.09,-1.259),2)
    curve((2.09,-1.259),(2.208,-1.259),(2.263,-1.186),(2.263,-1.06))
    curve((2.263,-1.06),(2.263,-.87),(2.256,-.607),(2.243,-.427))
    curve((2.243,-.427),(2.226,-.205),(1.983,-.198),(1.938,-.399),14)
    curve((1.938,-.399),(1.92,-.48),(1.913,-.543),(1.892,-.636))
    curve((1.892,-.636),(1.849,-.825),(1.786,-.864),(1.626,-.864),12)
    curve((1.626,-.864),(1.55,-.864),(1.501,-.857),(1.43,-.857),3)
    curve((1.43,-.857),(1.331,-.857),(1.293,-.914),(1.293,-1.031))
    curve((1.293,-1.031),(1.293,-1.175),(1.33,-1.259),(1.44,-1.259))

    def point(p, d):
        r, z = p
        x,y = (r,d) if outside else (d,r)
        return side*(AISLE_HALF+x),y,z

    # The cap is a single bent lens captured *behind* the lip. Sweep real
    # openings around it so no part of the trim fills the illuminated face.
    n = len(outline)
    def surround(label, mat, section_points):
        points = [point(p+normal*inset,d) for inset,d in section_points for p,normal in outline]
        faces = []
        for i in range(len(points)):
            j = i+1 if (i+1)%n else i+1-n
            faces.append((i,j,(j+n)%len(points),(i+n)%len(points)))
        section.solid(label,mat,points,faces,0)

    surround('Bent shell','rim',[(0,.097),(0,.027),(.004,.014),(.015,.006),
                                 (.03,.006),(.037,.014),(.037,.097)])
    surround('Porcelain lip','pearl',[(.013,.013),(.017,.002),(.032,.002),
                                      (.044,.012),(.047,.026),(.027,.026)])
    surround('Glazing channel','iron',[(.035,.045),(.035,.019),(.045,.018),
                                       (.052,.025),(.052,.045)])
    # The steel pan closes the rear of the glazing between the cushions.
    back = [p+normal*.023 for p,normal in outline]
    pan = [point(p,d) for d in (.059,.078) for p in back]
    profile = [p+normal*.049 for p,normal in outline]
    points = [point(p,d) for d in (.035,.062) for p in profile]
    faces = [tuple(range(n)), tuple(range(n,2*n))]
    faces.extend((j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n))
    section.solid('Reflector pan','iron',pan,faces,.003)
    mesh = section.solid('Opal return','opal',points,faces,.003).data
    for k,loop in enumerate(mesh.loops):
        r,z = profile[loop.vertex_index%n]
        mesh.uv_layers.active.data[k].uv = (r-1.28,z+1.26)


def banquette(parent, side):
    # Origin centered between the ends of the two arcs. The seat faces
    # the sleeping area. Use the original 0.998 m central opening.
    def bend(angle, radius, z):
        return (side*(AISLE_HALF+radius*sin(angle)),radius*cos(angle),z)

    base = Section(parent, 'Lower rail and floor lighting')
    shell = Section(parent, 'Seat shell')
    endcap = Section(parent, 'End caps')
    pads = Section(parent, 'Leather inserts')
    def rail(section, name, mat, radius, z, d, h, edge, start=.024, end=pi/2-.024):
        # Trim the support to the inside of the bent shell. The distance
        # to the end plane depends on the inner radius of each rail.
        stop = .056/(radius-d/2)
        start, end = max(start, stop), min(end, pi/2-stop)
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
    rail(shell,'Rolled top','welt',2.145,-.317,.208,.119,.053)
    rail(shell,'Rear piping','rim',2.253,-.365,.019,.018,.008)
    rail(base,'Shoe trim','rim',1.344,-1.242,.06,.018,.008)
    for i in range(5):
        pitch = SEAT_PITCH
        mid = pitch*(i+.5)
        a,b = max(.022,i*pitch+.003),min(pi/2-.022,(i+1)*pitch-.003)
        rail(shell,'Upholstered return','welt',2.245,-.631,.066,.576,.028,a,b)
        rail(base,'Kick panel','welt',1.35,-1.081,.092,.342,.036,a,b)
        rail(base,'Back skirt','welt',2.254,-1.084,.049,.339,.021,a,b)

        def angle(u):
            # Set the outer cushions into the moulding. The centre three
            # keep their full width, including the pad under the travel set.
            low = .069 if i == 0 else i*pitch+.0025
            high = pi/2-.069 if i == 4 else (i+1)*pitch-.0025
            return low+(high-low)*(.5+.5*u)

        def seat(u,v,h):
            roll = max(0, -v)**6
            return bend(angle(u),SEAT_RADIUS+SEAT_HALF_DEPTH*v+SEAT_ROLL*roll*u*u,
                        -.764-.012*v+h-.039*roll-.013*u**6)

        def back(u,v,h):
            # Gently scalloped bolsters with one compressed horizontal seam.
            seam = exp(-230*(v-.076-.025*cos(pi*u))**2)
            loft = .042*(1-u*u)*(1-v*v)-.022*seam
            z = -.553+.253*v+.08*h-.029*u**4*max(v,0)
            return bend(angle(u),1.93+.067*v-h-loft,z)
        seed = i*2.8+side*1.7
        cushion(pads,'Seat %02d'%(i+1),seat,.139,seed,.044+.008*cos(seed))
        cushion(pads,'Back %02d'%(i+1),back,.142,seed+1,.018,True)
    for outside in (False, True):
        armrest(endcap, side, outside)


def crew_chair(parent):
    """K1 plc_chair2. Keep the transverse feet and open diagonal web."""
    foot = Section(parent, 'Deck bracket')
    foot.box('Front shoe','alloy',-.236,0,.143,.079,.556,.288,.009)
    foot.box('Rear shoe','alloy',.17,0,.03,.062,.478,.062,.007)
    foot.profile('Diagonal web','alloy',[(-.203,.28),(.144,.004),(.144,.062),
                                         (-.2,.346),(-.263,.346),(-.263,.28)],-.151,.151,.006)
    foot.box('Seat isolator','iron',-.232,0,.349,.068,.303,.012,.003)
    for side in (-1,1):
        foot.box('Toe pad','iron',-.236,side*.211,.008,.081,.112,.018,.003)
        foot.box('Heel pad','iron',.17,side*.183,.006,.064,.091,.014,.003)
    # Sweep both radii of the S through ninety degrees. The contact face
    # is a thin bonded liner, with the pale laminate visible at both ends.
    shell = Section(parent, 'Formed seat')
    def path(thickness):
        front = [(-.166-(.033+thickness)*cos(a),.392+(.033+thickness)*sin(a))
                 for a in (pi*i/24 for i in range(13))]
        rear = [(.085+(.13-thickness)*sin(a),.555-(.13-thickness)*cos(a))
                for a in (pi*i/24 for i in range(13))]
        return [(-.199-thickness,.347),*front,*rear,(.215-thickness,.69)]
    for name,mat,a,b,half in [('Seat shell','alloy',0,.063,.242),
                               ('Seat lining','slate',.062,.075,.235)]:
        shell.profile(name,mat,path(a)+path(b)[::-1],-half,half,.004)
    shell.box('Back tenon','iron',.175,0,.713,.066,.166,.065,.004)
    shell.box('Backrest','alloy',.18,0,.865,.066,.484,.258,.013)
    # The narrow bonded pad rolls over the front edge of the pressed back.
    # Leave the reveal around the insert and the tenon visible from behind.
    shell.box('Back gasket','iron',.146,0,.865,.012,.46,.235,.005)
    sections = [(-.222,.112),(-.213,.111),(-.192,.115),(-.146,.121),
                (-.083,.126),(0,.128),(.083,.126),(.146,.121),
                (.192,.115),(.213,.111),(.222,.112)]
    curve = [(x,y) for y,x in sections] + [(.143,.222),(.143,-.222)]
    points = [(x,y,z) for z in (.756,.974) for x,y in curve]
    count = len(curve)
    faces = [tuple(range(count)),tuple(range(count,2*count))]
    faces.extend((i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count))
    shell.solid('Contoured back lining','slate',points,faces,.006)
    shell.box('Back facing','slate',.213,0,.865,.008,.443,.218,.003)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Cabin seats'
    scene.unit_settings.system = 'METRIC'
    for name, code in dict(SWATCHES, hide='6884a6', seat='343f50', welt='607791', opal='edece8', slate='536276').items():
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
    crew_chair(chair)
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
