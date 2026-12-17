"""Build the stationary hatch surround and six port window liners in room metres."""
from math import ceil, cos, hypot, pi, sin, sqrt, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section, SWATCHES
from blender_republic import service_port
from hull import PORT_BAYS

CY = -1.522
CZ = .084


def sweep(part, name, mat, rows, edge, closed=False, lens=False):
    """Sweep a solid four-corner section, with UVs along the length of the glass."""
    faces = []
    n = len(rows)
    for i in range(n if closed else n-1):
        a,b = i*4, ((i+1)%n)*4
        for j in range(4):
            k = (j+1)%4
            faces.append((a+j,a+k,b+k,b+j))
    if not closed:
        faces.extend([(0,1,2,3),tuple(range(n*4-4,n*4))])
    obj = part.solid(name, mat, [p for row in rows for p in row], faces, edge)
    if lens:
        mesh = obj.data
        for loop in mesh.loops:
            i,j = divmod(loop.vertex_index,4)
            mesh.uv_layers.active.data[loop.index].uv = (i/(n-1), int(j in (1,2)))
    return obj


def socket(part,x,y,z,side,r=.018):
    for name,mat,radius,depth,count in [('Screw seat','iron',r,.005,16),
                                        ('Cap','rim',r*.72,.008,12),
                                        ('Hex recess','seal',r*.36,.009,6)]:
        profile = [(y+radius*cos(i*tau/count),z+radius*sin(i*tau/count))
                   for i in range(count)]
        a,b = sorted((x-side*.003,x+side*depth))
        part.profile(name,mat,profile,a,b,.0008,across=True)


def jamb(parent, side):
    part = Section(parent,'Forward jamb' if side<0 else 'Aft jamb')
    def vertex(x,r,t):
        return x,CY+side*(1.21+r*cos(t)),CZ+r*sin(t)

    def arc(name,mat,x,depth,r,w,start,end,edge):
        n = max(2,ceil((end-start)*r/.068))
        rows = [[vertex(dx,dr,start+(end-start)*i/n) for dx,dr in
                 [(x,r-w/2),(x,r+w/2),(x+depth,r+w/2),(x+depth,r-w/2)]]
                for i in range(n+1)]
        sweep(part,name,mat,rows,edge,lens=mat in ('lens', 'guide'))

    # Transition from the straight wall to the capsule opening. The back
    # seats on the original door track, behind the visible rolled rim.
    rows = []
    for i in range(65):
        z = -1.298+i*2.804/64
        d = 1.21+sqrt(1.427**2-(z-CZ)**2)
        rows.append([(x,CY+side*v,z) for x,v in
                     [(4.95,d),(4.95,3.128),(5.28,3.128),(5.28,d)]])
    sweep(part,'Curved throat','alloy',rows,.006)
    arc('Inner gasket','seal',4.879,.161,1.468,.078,-1.156,1.194,.012)
    arc('Backing','iron',4.838,.168,1.568,.206,-1.016,1.048,.023)
    arc('Rolled edge','rim',4.812,.085,1.458,.051,-1.164,1.192,.011)
    # Continue the corridor guide on the cabin-side rolled edge, inside
    # the original alternating lamp and cooling cassettes.
    for a in (-.75, -.25, .25, .75):
        arc('Guide lens','guide',4.755,.073,1.464,.082,a-.243,a+.243,.006)
    for a in (-1., -.5, 0., .5, 1.):
        arc('Keeper','alloy',4.749,.081,1.464,.097,a-.009,a+.009,.003)
    arc('Red outer flange','frame',4.79,.109,1.657,.085,-.919,.967,.015)
    for j in range(-3,4):
        t = j*.298
        arc('Segment','hull',4.765,.096,1.558,.161,t-.143,t+.143,.018)
        if j%2 == 0:
            arc('Gasket','seal',4.746,.034,1.554,.121,t-.122,t+.122,.011)
            arc('Reflector','rim',4.733,.025,1.554,.10,t-.116,t+.116,.007)
            arc('Prism','lens',4.724,.023,1.554,.074,t-.11,t+.11,.005)
        else:
            arc('Access insert','alloy',4.751,.027,1.559,.105,t-.073,t+.073,.009)
            for k in range(4):
                h = t+(k-1.5)*.029
                arc('Cooling slot','iron',4.744,.014,1.56,.063,h-.008,h+.008,.004)
            for a in (t-.103,t+.103):
                socket(part,*vertex(4.765,1.558,a),-1,.022)
    # Each end lands on a shoe between the arch and the straight sill.
    box = part.box
    for sign in (-1,1):
        z = 1.437 if sign>0 else -1.24
        box('Shoulder','iron',4.889,CY+side*2.06,z,.212,.421,.129,.022)
        box('Clamp','oxide',4.792,CY+side*2.051,z,.102,.297,.098,.016)
        for i in range(3):
            dist = 2.517+.088*i
            h = CZ+sign*(1.244-.126*i)
            box('Corner brace','iron',4.917,CY+side*dist,h,.079,.395,.088,.015)
            box('Rib','alloy',4.876,CY+side*dist,h,.025,.342,.035,.007)
    y = CY+side*2.973
    box('Stanchion','frame',4.948,y,.118,.226,.268,2.838,.038)
    box('Facing','oxide',4.831,y,.123,.065,.168,2.659,.018)
    box('Wear rail','rim',4.787,y,.121,.061,.069,2.538,.019)
    for z in (-.955,-.519,.745,1.181):
        box('Clip','iron',4.778,y,z,.072,.174,.086,.012)
        socket(part,4.742,y,z,-1,.022)


def collar(parent):
    for side in (-1,1):
        jamb(parent,side)
    service_port(parent, (4.802, CY+2.95, .083), pi/2)
    head = Section(parent,'Lintel and top return')
    box = head.box
    # Return the flat header onto the rolled hull at both ends. Carry
    # the flange past the wall seam even above the last lamp cassette.
    for side in (-1, 1):
        y = CY + side*3.094
        head.profile('Header return', 'iron',
                     [(4.071,1.739),(4.444,1.519),(4.846,1.078),(5.151,.724),
                      (5.226,.724),(5.226,1.864),(4.071,1.864)],
                     y-.153, y+.153, .012)
        box('Rebate','frame',4.938,y,.159,.537,.249,2.473,.015)
    # Stop at x=5.28, clear of the upward-rotating shutter at full travel.
    box('Lintel','iron',5.0345,CY,1.619,.491,6.246,.273,.045)
    for mat,x,z,w,d,h in [('iron',4.607,1.811,1.014,6.279,.161),
                           ('alloy',4.558,1.761,.898,6.187,.121)]:
        obj = box('Angled header',mat,x,CY,z,w,d,h,.015)
        obj.rotation_euler.y = .179
    box('Fascia','frame',4.843,CY,1.675,.147,6.117,.161,.031)
    box('Top seal','seal',4.853,CY,1.545,.158,3.825,.147,.021)
    box('Top rail','rim',4.792,CY,1.495,.099,3.802,.047,.011)
    # A guarded alarm on the fixed lintel, with the lower edge above the
    # clearance arc. The two thick casting ends take the cage bars.
    box('Alarm shoe','iron',4.731,CY,1.614,.161,1.086,.269,.033)
    box('Alarm reflector','rim',4.647,CY,1.609,.071,.891,.225,.021)
    box('Alarm gasket','seal',4.609,CY,1.61,.051,.838,.189,.015)
    # Turn the local XZ artwork toward the aisle to wrap the fluted glass
    # over the full width of the lens, including its rounded ends.
    lamp = Section(parent,'Guarded alarm',(4.556,CY,1.607))
    lamp.frame @= Matrix.Rotation(pi/2, 4, 'Z')
    lamp.box('Warning lens','alarm',0,0,0,.75,.117,.146,.044,True)
    for side in (-1,1):
        box('Cast lamp end','alloy',4.595,CY+side*.428,1.61,.269,.127,.241,.029)
        socket(head,4.46,CY+side*.428,1.61,-1,.024)
        box('Lens guard','iron',4.469,CY,1.61+side*.089,.027,.847,.022,.007)
        for j in range(2):
            box('Guard stay','iron',4.469,CY+side*(.124+.17*j),1.61,.024,.019,.185,.006)
    sill = Section(parent,'Threshold')
    sill.box('Guide bed','alloy',5.126,CY,-1.32,.308,6.215,.087,.008)
    box('Header liner','alloy',5.125,CY,1.52,.309,3.192,.096,.006)
    sill.box('Track bed','iron',4.94,CY,-1.343,.142,6.247,.091,.014)
    for side in (-1,1):
        # The forward rib lands on the header between 0.88 and 1.67 m
        # from the opening center. End the grille before its mounting shoe.
        end = .837 if side<0 else 1.852
        box('Insert','hull',4.765,CY+side*(.506+end)/2,1.565,.109,end-.506,.104,.019)
        slots = (.629,.709) if side<0 else tuple(.83+.128*j for j in range(6))
        for offset in slots:
            box('Header slot','iron',4.707,CY+side*offset,1.564,.024,
                .046 if side<0 else .075,.031,.007)
        for y in ((.551,.792) if side<0 else (.608,1.747)):
            socket(head,4.711,CY+side*y,1.565,-1,.02)
        for x in (4.659,4.841):
            sill.box('Runner','rim',x,CY+side*.911,-1.273,.051,1.816,.023,.006)
        sill.box('Indicator bezel','iron',4.743,CY+side*1.923,-1.27,.268,.198,.026,.009)
        for j in (-1,0,1):
            sill.box('Amber marker','lamp',4.743+j*.067,CY+side*1.923,-1.255,
                     .038,.122,.016,.004)


def pane_point(center, y, z, depth, reach):
    """Follow the curved hull at the sill and flare out to the original glass."""
    f = max(0,-depth)/reach
    z += .183*f*(z-.58)
    y += .053*f*(y-center)
    x = -5.481+.25*(z-.58)+.525*(z-.58)**2
    # Above the sill the frame turns in towards the crown.
    slope = .25+1.05*(z-.58)
    offset = max(0,depth)/hypot(1,slope)
    return (x+min(depth,0)-.127*f*(z-.58)+offset, y, z-offset*slope)


def window(parent, center, y, reach):
    part = Section(parent,'Window insert')
    def bezel(name,mat,width,height,rounding,lip,front,back,edge):
        def sample(u,v,depth):
            return pane_point(center,y+u,1.066+v,depth,reach)
        # All layers use a rounded rectangle in developed space. Sample the
        # straight sides too, so the recess follows the changing hull slope.
        w,h = width/2-rounding,height/2-rounding
        rows = []
        for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            def corners(a,b,t):
                return [sample(a+r*cos(t),b+r*sin(t),d) for r,d in
                        [(rounding,front),(rounding-lip,front),
                         (rounding-lip,back),(rounding,back)]]
            for j in range(9):
                rows.append(corners(sx*w,sy*h,(i+j/8)*pi/2))
            for j in range(1,16):
                u,v = sx*w,sy*h
                if i%2:
                    v *= 1-j/8
                else:
                    u *= 1-j/8
                rows.append(corners(u,v,(i+1)*pi/2))
        sweep(part,name,mat,rows,edge,closed=True)

    bezel('Flared reveal','iron',1.624,1.069,.184,.108,.008,-reach,.007)
    bezel('Inner rebate','seal',1.507,.965,.137,.061,.042,-.061,.007)
    bezel('Glazing bead','rim',1.455,.922,.124,.031,.075,.023,.005)
    bezel('Ceramic surround','hull',1.631,1.072,.197,.069,.123,-.014,.012)
    bezel('Window trim','alloy',1.574,1.012,.169,.048,.136,.057,.007)
    bezel('Dark seal','seal',1.519,.958,.146,.026,.118,.047,.005)
    if reach > 1:
        bezel('Return stiffener','alloy',1.453,.9,.102,.061,-.564,-.603,.006)
    # A louvered heater and a shielded lamp below each pane.
    box = part.box
    box('Lower sill','iron',-5.412,y,.421,.283,1.621,.191,.038)
    box('Sill pad','frame',-5.312,y,.433,.142,1.52,.109,.019)
    box('Brushed cap','rim',-5.29,y,.49,.131,1.456,.032,.01)
    box('Recess','seal',-5.422,y,.223,.228,1.598,.234,.029)
    box('Lamp casing','alloy',-5.308,y,.339,.118,1.194,.052,.009)
    box('Warm lens','read',-5.246,y,.335,.027,1.067,.022,.005)
    for i in range(4):
        z = .145+i*.043
        slat = box('Canted blade','alloy',-5.303,y,z,.079,1.443,.016,.004)
        slat.rotation_euler.y = -.238
    for j in (-1,0,1):
        box('Blade support','iron',-5.282,y+j*.684,.21,.053,.026,.17,.005)
    for sign in (-1,1):
        socket(part,-5.241,y+sign*.664,.433,1,.02)
        box('Stop','oxide',-5.286,y+sign*.774,.231,.113,.067,.219,.012)


def windows(parent):
    for i,center in enumerate(PORT_BAYS):
        reach = 1.165 if i==0 else .315
        bay = bpy.data.collections.new('Port bay %d'%(i+1))
        parent.children.link(bay)
        for sign in (-1,1):
            window(bay,center,center+sign*.86,reach)
        part = Section(bay,'Center mullion')
        for name,mat,width,low,high,front,back in [
                ('Divider','iron',.193,.479,1.605,.14,-reach),
                ('End cap','hull',.131,.513,1.603,.193,.116),
                ('Spine','rim',.056,.568,1.559,.21,.179)]:
            rows = [[pane_point(center,center+s*width/2,low+(high-low)*k/22,d,reach)
                     for s,d in [(-1,front),(1,front),(1,back),(-1,back)]] for k in range(23)]
            sweep(part,name,mat,rows,.009)
        for z in (.668,1.423):
            x,y0,z0 = pane_point(center,center,z,.209,reach)
            part.box('Mullion ferrule','iron',x,y0,z0,.064,.117,.064,.011)
            socket(part,x+.032,y0,z0,1,.019)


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
    for name,generate in [('Collar',collar),('Windows',windows)]:
        group = bpy.data.collections.new(name)
        scene.collection.children.link(group)
        generate(group)
    bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.shading.color_type = 'MATERIAL'
            view.shading.show_cavity = True
            view.region_3d.view_distance = 12
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--')+1]).resolve())
