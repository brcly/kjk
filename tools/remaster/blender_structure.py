"""Editable Blender floor and transverse frames in Endar Spire room coordinates."""
from math import atan2, cos, sin, tau
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section, SWATCHES
from blender_lining import Bay
from hull import AFT, CABINET_HALF, CX, FORE, FRAMES, PORT_BAYS

LEFT, RIGHT = -3.335, 2.866
START, STOP = -5.304, 6.541
W, L = (RIGHT-LEFT)/5, (STOP-START)/8
LEVEL = -1.317


def edge_loop(w, l, cut):
    x, y = w/2, l/2
    return [(x,y-cut),(x-cut,y),(-x+cut,y),(-x,y-cut),
            (-x,-y+cut),(-x+cut,-y),(x-cut,-y),(x,-y+cut)]


def bridge(section, name, mat, loops, z, edge=0):
    """Closed sweep between matching rings. Leave the central aperture open."""
    n = len(loops[0])
    points = [(x,y,h) for loop,h in zip(loops,z,strict=True) for x,y in loop]
    faces = []
    for j in range(len(loops)):
        a, b = j*n, (j+1)%len(loops)*n
        for i in range(n):
            k = (i+1)%n
            faces.append((a+i,a+k,b+k,b+i))
    return section.solid(name, mat, points, faces, edge)


def circle(r, n=64):
    return [(r*cos(i*tau/n),r*sin(i*tau/n)) for i in range(n)]


def disk(section, name, mat, x, y, radius, z, top, edge, count=20):
    ring = [(x+u,y+v) for u,v in circle(radius,count)]
    points = [(u,v,h) for h in (z,top) for u,v in ring]
    faces = [tuple(range(count)),tuple(range(count,2*count))]
    faces.extend((i,(i+1)%count,count+(i+1)%count,count+i) for i in range(count))
    return section.solid(name,mat,points,faces,edge)


def service_cover(part, outline):
    # Match points around the clipped rectangular opening to the round rim.
    outer = []
    for i, (x,y) in enumerate(outline):
        u,v = outline[(i+1)%len(outline)]
        if i%2 == 0:
            fractions = [k/10 for k in range(10)]
        else:
            # Concentrate the bake samples at the fittings on each corner.
            ends = [k*.012 for k in range(1,8)]
            fractions = [0,*ends,*(k/10 for k in range(1,10)),*(1-t for t in reversed(ends))]
        outer.extend((x+(u-x)*t,y+(v-y)*t) for t in fractions)
    inner = [(.421*cos(atan2(y,x)),.421*sin(atan2(y,x))) for x,y in outer]
    # Sample across the top as well as around the rim. A single long quad
    # stretches the contact shadow of a fastener all the way to the ring.
    loops = [outer]
    for t in [*(j*.02 for j in range(1,14)),*(j*.1 for j in range(3,10))]:
        loops.append([(x+t*(u-x),y+t*(v-y)) for (x,y),(u,v) in zip(outer,inner)])
    skin = bridge(part,'Manhole surround','tread',[outer,*loops,inner,inner],
                  [-.032]+[0]*(len(loops)+1)+[-.032],.002)
    for name,mat,radii,heights in [
            ('Tapered seat','iron',(.425,.416,.354,.348),(-.032,-.002,-.002,-.032)),
            ('Lock ring','rim',(.403,.401,.378,.373),(-.007,.002,.002,-.009)),
            ('Elastomer seal','seal',(.375,.373,.351,.348),(-.012,-.001,-.001,-.013))]:
        bridge(part,name,mat,[circle(r) for r in radii],heights,.0015)
    disk(part,'Service cover','deck',0,0,.355,-.035,-.004,.005,64)
    for i in range(8):
        a = tau*(i+.5)/8
        x, y = .39*cos(a), .39*sin(a)
        disk(part,'Lock recess','iron',x,y,.009,.0005,.003,.0007,12)
        disk(part,'Hex drive','seal',x,y,.005,.002,.004,.0005,6)
    for sign in (-1,1):
        part.box('Lifting well','iron',sign*.285,0,-.004,.068,.163,.007,.003)
        part.box('Grip recess','seal',sign*.285,0,-.001,.043,.132,.005,.002)
        part.box('Folded bail','rim',sign*.298,0,.001,.014,.115,.006,.002)
        for i in range(3):
            part.box('Index mark','oxide',sign*(.016+i*.024),sign*.295,-.003,
                     .012,.052,.004,.001)
    return skin


def cover(parent, row, column):
    x, y = LEFT+(column+.5)*W, START+(row+.5)*L
    part = Section(parent,'Deck %02d-%d'%(row+1,column+1),(x,y,LEVEL))
    access = column == 2 and row in (1,4,6)
    outer = edge_loop(W-.008,L-.009,.024)
    lip = edge_loop(W-.08,L-.093,.09)
    bridge(part,'Tray lip','alloy',[outer,outer,lip,lip],[-.037,-.003,-.003,-.037],.004)
    outline = edge_loop(W-.1,L-.115,.099)
    if access:
        skin = service_cover(part,outline)
    else:
        # Split the broad face into quads for the baked lighting samples.
        xx, yy = (W-.1)/2, (L-.115)/2
        rows = [(-yy,xx-.099),(-yy+.099,xx),(yy-.099,xx),(yy,xx-.099)]
        points = [(u,v,z) for z in (-.036,0) for v,r in rows for u in (-r,r)]
        faces = [(2*i+j,2*i+1+j,2*i+3+j,2*i+2+j) for j in (0,8) for i in range(3)]
        border = [0,1,3,5,7,6,4,2]
        faces += [(a,b,b+8,a+8) for a,b in zip(border,border[1:]+border[:1])]
        # Stagger resurfaced panels. Keep the lifting slots and retainers
        # in register when the plate is turned through 180 degrees.
        finish = ('tread', 'tread2', 'tread3')[(row + 2*column + row//3) % 3]
        if column == 4 and row in (1,2,3):
            finish = 'step'
        elif row == 2 and column >= 2:
            finish = 'crossing'
        elif column == 2:
            finish = 'aisle'
        skin = part.solid('Deck plate',finish,points,faces,.005)
    # Preserve the wear, brushed direction and corner recesses of the finish.
    direction = 1 if (row+column)%2 else -1
    for loop in skin.data.loops:
        u,v,_ = skin.data.vertices[loop.vertex_index].co
        skin.data.uv_layers.active.data[loop.index].uv = (.5+direction*u/(W-.009),
                                                          .5+direction*v/(L-.011))
    for sign in (-1,1):
        u, v = sign*.354*(W-.009), sign*.387*(L-.011)
        part.box('Flush lift plate','iron',u,v,0,.107,.056,.006,.0025)
        part.box('Lift socket','seal',u,v,.003,.069,.025,.004,.0015)
        disk(part,'Retainer','rim',-u,v,.026,-.005,.003,.002,16)
        slot = part.box('Drive slot','iron',-u,v,.003,.036,.006,.003,.001)
        slot.rotation_euler.z = sign*.73
    # Traction belongs by the hatch. Keep the central aisle uninterrupted.
    if column == 4 and row in (1,2,3):
        for sign in (-1,1):
            for j in range(3):
                part.box('Raised tread','alloy',sign*(.386-j*.022)*(W-.009),0,
                         .0005,.009,.741-j*.058,.004,.0016)

def grille(parent, x, y, width, length, top):
    """A removable tread with light passing between the blades to a lower mesh."""
    part = Section(parent,'Drain cassette',(x,y,top))
    part.box('Perforated backing','grate',0,0,-.03,width-.025,length-.024,.015,.004)
    for sign in (-1,1):
        part.box('Stringer','rim',sign*(width-.034)/2,0,-.021,.034,length,.04,.004)
        part.box('Crosshead','alloy',0,sign*(length-.045)/2,-.023,width-.063,.045,.046,.004)
    for i in range(5):
        part.box('Support web','iron',(i-2)*(width-.1)/5,0,-.018,.021,length-.074,.033,.004)
    n = round((length-.088)/.053)
    for i in range(n):
        v = (i-(n-1)/2)*(length-.088)/n
        part.box('Tread bar','alloy',0,v,-.011,width-.059,.028,.022,.003)


def deck(parent):
    base = Section(parent,'Subfloor')
    mid, span = (FORE+AFT)/2, AFT-FORE
    x = (LEFT+RIGHT)/2
    base.box('Sump','seal',CX,mid,-1.45,11.55,span+.24,.092,.01)
    base.box('Underlay','seal',x,mid,-1.365,6.32,span,.067,.006)
    for row in range(8):
        for column in range(5):
            cover(parent,row,column)
    for side,inside,outside in ((-1,-3.378,-4.439),(1,2.908,3.879)):
        strip = Section(parent,'Port walkway' if side<0 else 'Starboard walkway')
        # Each end and side ramps from the cabin datum to the higher walk strip.
        edge, end = (LEFT,START) if side<0 else (RIGHT,STOP)
        boundary = FORE if side<0 else AFT
        bar = strip.box('End ramp','rim',x,end+side*.02,-1.304,6.21,.065,.019,.004)
        bar.rotation_euler.x = side*.79
        strip.box('End landing','deck',x,(boundary+end)/2+side*.019,-1.31,
                  6.297,abs(boundary-end)-.038,.07,.006)
        bar = strip.box('Side ramp','rim',edge+side*.02,(START+STOP)/2,-1.305,
                        .064,STOP-START,.019,.004)
        bar.rotation_euler.y = -side*.79
        v = (outside+inside)/2
        w = abs(outside-inside)
        strip.box('Side rail','iron',v,mid,-1.349,w+.023,span+.064,.115,.007)
        strip.box('Sill lip','rim',inside+side*.041,mid,-1.297,.079,span+.082,.044,.006)
        for i in range(12):
            y = FORE+(i+.5)*span/12
            strip.box('Sill plate','deck',v+side*.043,y,-1.298,w-.094,span/12-.013,.046,.009)
            for j in range(3):
                strip.box('Guide groove','iron',inside+side*(.13+j*.028),y,-1.276,
                          .011,span/12-.131,.005,.002)
            for sign in (-1,1):
                strip.box('End key','alloy',outside-side*.085,y+sign*.51,-1.278,
                          .078,.052,.01,.004)
        runs = [(FORE,AFT)] if side<0 else [(FORE,-4.50),(1.456,AFT)]
        for lo,hi in runs:
            y = (lo+hi)*.5
            x0 = outside+side*.58
            strip.box('Locker plinth','iron',x0,y,-1.26,1.167,hi-lo,.213,.012)
            strip.box('Lower rail','rim',outside+side*.025,y,-1.133,.046,hi-lo,.056,.009)
            strip.box('Recess','seal',outside-.007*side,y,-1.192,.021,hi-lo-.07,.079,.007)
            for c in PORT_BAYS:
                if lo < c < hi:
                    a, b = max(c-.96,lo+.084), min(c+.96,hi-.084)
                    strip.box('Step light','cove',outside-.021*side,(a+b)/2,-1.19,
                              .012,b-a,.027,.005)
            # Fit removable grates between rib sockets. Only the flat
            # footlocker bay can carry a deep grate under the cabinet.
            spans = []
            start = lo
            for rib in FRAMES:
                if lo < rib < hi:
                    spans.append((start,rib-.455))
                    start = rib+.455
                    strip.box('Foot landing','alloy',outside+side*.425,rib,-1.132,.799,.905,.063,.009)
            spans.append((start,hi))
            if side < 0:
                for edge_y in (PORT_BAYS[1]-CABINET_HALF, PORT_BAYS[1]+CABINET_HALF):
                    spans = [piece for a,b in spans for piece in
                             ([(a,edge_y),(edge_y,b)] if a < edge_y < b else [(a,b)])]
            for a,b in spans:
                flat = side < 0 and abs((a+b)/2-PORT_BAYS[1]) < CABINET_HALF
                width = .79 if flat else .403
                center = outside + side * (.052 + width/2)
                rear = .052 + width
                strip.box('Toe board','iron',outside+side*(rear+.848)/2,(a+b)/2,
                          -1.135,.848-rear,b-a,.058,.006)
                count = max(1, round((b-a)/1.7))
                step = (b-a)/count
                for j in range(count):
                    grille(parent,center,a+(j+.5)*step,width,step-.018,-1.105)
    base.box('Threshold bed','seal',4.421,-1.522,-1.35,1.12,6.08,.067,.008)
    for i in range(6):
        grille(parent,4.429,-1.522+(i-2.5)*.991,1.094,.976,-1.275)


def arch(parent, y, side, short):
    part = Bay(parent, 'Port frame' if side<0 else 'Starboard frame', side)
    end = 4.427 if short else 7.436
    def band(name, mat, a, b, width, face, back, edge=.008, offset=0, cut=0):
        u = y+offset
        return part.plate(name,mat,a,b,u-width/2,u+width/2,face,back,edge,cut)

    # A central shoe covers the joint between the two halves of the frame.
    band('Hull gasket','seal',.008,end,.838,.071,-.078,.015)
    band('Rolled flange','alloy',.014,end-.009,.767,.105,.048,.017)
    band('Box section','frame',.021,end-.017,.686,.148,.086,.019)
    band('Central chase','seal',.03,end-.032,.206,.156,.129)
    band('Crown inlay','rim',.034,end-.041,.143,.17,.145)
    band('Center stripe','pearl',.038,end-.055,.09,.182,.162,.006)
    for sign in (-1,1):
        band('Outer bead','rim',.03,end-.028,.031,.129,.088,.006,sign*.359)
        for a,b in [(0.25,1.63),(1.946,3.703),(4.008,end-.102)]:
            band('Clad spar','arch',a,b,.183,.166,.132,.011,sign*.222,.052)
        band('Joint key','oxide',.295,1.545,.029,.172,.155,.004,sign*.223)
    for s in (1.788,3.853):
        # Two cast saddles carry the lamp channels over each arch.
        band('Saddle','iron',s-.167,s+.167,.709,.192,.087,.014,cut=.054)
        band('Raised cheek','alloy',s-.123,s+.123,.638,.211,.177,.012,cut=.041)
        band('Joint recess','seal',s-.088,s+.088,.389,.223,.194,.009,cut=.028)
        for i in range(5):
            band('Joint fin','rim',s-.076,s+.076,.023,.237,.216,.005,(i-2)*.068)
        for sign in (-1,1):
            part.stud(s,y+sign*.255,.211,.031)
    if short:
        for mat,z,w,length,h in [('iron',1.614,.794,.886,.187),
                                 ('frame',1.542,.653,.811,.103),
                                 ('alloy',1.491,.292,.718,.044)]:
            obj = part.box('Door saddle',mat,4.405,y,z,length,w,h,.017)
            obj.rotation_euler.y = .052
        return

    # The light follows the changing slope of the curved frame. The
    # shadow gap around each lens remains visible from oblique angles.
    band('Lamp escutcheon','rim',5.267,6.972,.439,.196,.131,.013,cut=.084)
    band('Lamp surround','iron',5.309,6.933,.38,.217,.181,.012,cut=.073)
    band('Light recess','seal',5.375,6.867,.299,.232,.203,.01,cut=.057)
    for j in range(3):
        a = 5.425+.467*j
        band('Reflector','alloy',a,a+.447,.208,.247,.223,.007,cut=.032)
        band('Frosted glass','lens',a+.024,a+.423,.149,.261,.237,.009,cut=.029)
    for s in (5.169,7.069):
        band('Conduit collar','iron',s-.099,s+.099,.604,.202,.141,.013,cut=.052)
        band('Polished rib','rim',s-.04,s+.04,.327,.217,.189,.01,cut=.017)
        for sign in (-1,1):
            part.stud(s,y+sign*.231,.202,.028)
    for sign in (-1,1):
        for s in (4.403,4.53,4.657,4.784):
            band('Expansion slot','iron',s,s+.069,.116,.184,.151,.009,sign*.222,.018)
        for s in (5.55,6.12,6.69):
            part.stud(s,y+sign*.264,.166,.023)
    part.box('Socket','iron',CX+side*4.675,y,-1.052,.517,.86,.135,.016)
    start, stop = 7.182, 7.404
    band('Foot','iron',start,stop,.814,.199,.027,.016,cut=.04)
    band('Kick guard','alloy',start+.025,stop-.029,.723,.218,.181,.012,cut=.028)
    band('Boot insert','frame',start+.045,stop-.049,.652,.239,.203,.011,cut=.021)
    for i in range(3):
        a = start+.061+i*(stop-start-.14)/2
        band('Foot rib','iron',a,a+.021,.444,.254,.225,.004)


def arches(parent):
    for i, y in enumerate(FRAMES):
        for side in (-1,1):
            arch(parent,y,side,i == 0 and side == 1)
        part = Section(parent,'Center coupling',(CX,y,2.13))
        part.box('Socket','iron',0,0,-.103,.476,.807,.188,.031)
        part.box('Keystone','frame',0,0,-.189,.417,.707,.062,.021)
        part.box('Inlay','alloy',0,0,-.218,.281,.565,.031,.012)
        for j in range(4):
            part.box('Slot','seal',0,(j-1.5)*.109,-.233,.175,.048,.015,.006)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Crew quarters'
    scene.unit_settings.system = 'METRIC'
    for mat, color in SWATCHES.items():
        surface = bpy.data.materials.new('rs_'+mat)
        surface.diffuse_color = (*[(v/255)**2.2 for v in bytes.fromhex(color)],1.)
    for name,generate in [('Deck',deck),('Arches',arches)]:
        group = bpy.data.collections.new(name)
        scene.collection.children.link(group)
        generate(group)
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
