"""Build the stationary hatch surround and six port window liners in room metres."""
from math import ceil, cos, hypot, pi, sin, sqrt, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section, SWATCHES
from cabin_layout import (HATCH_Y as CY, HATCH_Z as CZ, JAMB_OFFSET,
                          LENS_ANGLES, LENS_HALF_ANGLE, LENS_RADIUS, LENS_WIDTH, LENS_X)
from hull import PORT_BAYS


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


def reveal_lights(part, vertex, center, radius, *, angles=LENS_ANGLES, half=LENS_HALF_ANGLE):
    """Inward lighting for one jamb, between the shutter track and wall lip."""
    def band(name, mat, x, depth, inner, width, start, end, bevel):
        steps = max(2, ceil((end-start)*inner/.041))
        # Sweep with V across the reveal. Bevelled edges catch a little
        # light while the front of the surrounding bulkhead stays dark.
        section = [(x,inner+width), (x+depth,inner+width), (x+depth,inner), (x,inner)]
        rows = [[vertex(dx,dr,start+(end-start)*i/steps) for dx,dr in section]
                for i in range(steps+1)]
        obj = sweep(part,name,mat,rows,bevel,lens=mat=='lens')
        if mat == 'lens':
            # The gasket supplies the dark border. Use the brighter central
            # portion of the existing ribbed glass across the whole pane.
            for loop in obj.data.uv_layers.active.data:
                u,v = loop.uv
                loop.uv = (.05+.90*u, .262+.476*v)

    # Run a single carrier past both terminal slots. The edge strips seat
    # in that carrier, covering the feet of all ten panes on this face.
    end = 1.18 if radius < 1.38 else 1.24
    band('Channel','alloy',center-.126,.252,radius+.008,.021,-end,end,.003)
    for sign in (-1,1):
        band('Retainer','rim',center+sign*.108-.018,.036,radius-.001,.02,-end,end,.002)
    for t in angles:
        a,b = t-half,t+half
        band('Glass edge','cove',center-.09,.18,radius+.003,.012,a-.004,b+.004,.002)
        band('Prism','lens',center-LENS_WIDTH/2,LENS_WIDTH,radius,.009,a,b,.002)
    # Leave the same dark seam on either side of the diagonal lamp.
    # Shorten the terminal spacer where it meets the shoe.
    mid = (angles[-2]+angles[-1])/2
    outer = angles[-1] + (angles[-1]-angles[-2])/2
    for sign in (-1,1):
        for t in (mid, outer):
            a,b = sorted((sign*(t-half), sign*min(t+half, end-.006)))
            band('Spacer','alloy',center-.09,.18,radius+.002,.013,a,b,.002)
            for offset,width in ((-.063,.012),(0,.036),(.063,.012)):
                band('Slot','iron',center+offset-width/2,width,radius,.005,
                     a+.016,b-.016,.001)


def jamb(parent, side):
    part = Section(parent,'Forward jamb' if side<0 else 'Aft jamb')
    def vertex(x,r,t):
        return x,CY+side*(JAMB_OFFSET+r*cos(t)),CZ+r*sin(t)

    def arc(name,mat,x,depth,r,w,start,end,edge):
        n = max(2,ceil((end-start)*r/.041))
        section = [(x,r-w/2),(x,r+w/2),(x+depth,r+w/2),(x+depth,r-w/2)]
        rows = [[vertex(dx,dr,start+(end-start)*i/n) for dx,dr in section]
                for i in range(n+1)]
        sweep(part,name,mat,rows,edge)

    # Transition from the straight wall to the capsule opening. The back
    # seats on the original door track, behind the visible rolled rim.
    rows = []
    for i in range(65):
        z = -1.298+i*2.804/64
        d = JAMB_OFFSET+sqrt(1.427**2-(z-CZ)**2)
        rows.append([(x,CY+side*v,z) for x,v in
                     [(4.95,d),(4.95,3.128),(5.28,3.128),(5.28,d)]])
    sweep(part,'Curved throat','alloy',rows,.006)
    # Plain maroon spandrel and a narrow pale lip on the cabin wall.
    arc('Rolled edge','hull',4.807,.153,1.455,.053,-1.22,1.22,.004)
    arc('Enamel return','pearl',4.95,.05,1.438,.045,-1.224,1.224,.004)
    arc('Track seal','seal',5.251,.029,1.429,.043,-1.23,1.23,.003)
    reveal_lights(part,vertex,LENS_X,LENS_RADIUS)
    # Each end lands on a shoe between the arch and the straight sill.
    box = part.box
    for sign in (-1,1):
        z = 1.456 if sign>0 else -1.268
        box('Channel end','alloy',5.044,CY+side*1.846,z,.468,.377,.076,.006)
    # The original maroon corners extend all the way to the ring.
    rows = []
    for i in range(57):
        z = -1.267+i*2.747/56
        d = JAMB_OFFSET+sqrt(1.473**2-(z-CZ)**2)
        rows.append([(x,CY+side*v,z) for x,v in
                     [(4.81,d),(4.81,2.971),(4.969,2.971),(4.969,d)]])
    sweep(part,'Enamel spandrel','frame',rows,.005)
    y = CY+side*2.973
    box('Stanchion','frame',4.948,y,.118,.226,.268,2.838,.038)
    box('Wear rail','pearl',4.788,y,.107,.082,.092,2.775,.009)
    box('Stripe','pearl',4.796,CY+side*2.885,.107,.044,.406,.348,.006)


def collar(parent):
    for side in (-1,1):
        jamb(parent,side)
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
    # Keep the fixed pale surround clear of the two travelling shutters.
    box('Header moulding','pearl',4.735,CY,1.569,.148,6.011,.115,.01)
    box('Lintel gasket','seal',4.723,CY,1.656,.112,6.01,.059,.006)
    sill = Section(parent,'Threshold')
    sill.box('Guide bed','alloy',5.126,CY,-1.32,.308,6.215,.087,.008)
    box('Header liner','alloy',5.125,CY,1.52,.309,3.192,.096,.006)
    sill.box('Track bed','iron',4.94,CY,-1.343,.142,6.247,.091,.014)
    for side in (-1,1):
        sill.box('Runner','rim',5.021,CY+side*.948,-1.269,.056,1.89,.023,.005)
        sill.box('Threshold trim','pearl',4.981,CY+side*2.328,-1.267,
                 .092,.857,.026,.006)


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
    def bezel(name, mat, outer, inner, back, edge, *, throat=None):
        # Develop both edges separately. The lower corners have a short
        # diagonal flat, while the top corners roll into the crown.
        def contour(w, h, radius, depth):
            points = []
            def point(u, v):
                return pane_point(center, y+u, 1.066+v, depth, reach)
            for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
                r = radius if sy < 0 else radius*.58
                a,b = sx*(w-r),sy*(h-r)
                start = i*pi/2
                end = start+pi/2
                for j in range(9):
                    t = j/8
                    def arc(f):
                        curve = f(start+t*pi/2)
                        if sy > 0:
                            return curve
                        chord = (1-t)*f(start)+t*f(end)
                        return .15*curve+.85*chord
                    points.append(point(a+r*arc(cos), b+r*arc(sin)))
                for j in range(1,16):
                    t = j/16
                    if i%2:
                        other = radius if sy > 0 else radius*.58
                        points.append(point(sx*w, b*(1-t)-sy*(h-other)*t))
                    else:
                        points.append(point(a*(1-2*t), sy*h))
            return points
        rows = list(zip(contour(*outer), contour(*inner),
                        contour(*(throat or inner[:3]),back), contour(*outer[:3],back)))
        sweep(part,name,mat,rows,edge,closed=True)

    # Half width, half height, corner cut and stand-off in developed metres.
    # The return steps down into a gasket, then a narrow bead at the glass.
    # Splay the deep forward tunnel towards the glass to retain the view
    # from the opposite bunk. Keep the outer skin within the arch returns.
    bezel('Flared reveal','iron',(.829,.536,.117,.010),(.687,.410,.080,.010),-reach,.006,
          throat=(.802,.509,.106) if reach > 1 else None)
    bezel('Ceramic surround','hull',(.840,.551,.119,.097),(.798,.508,.110,.125),-.018,.006)
    bezel('Sloped return','pearl',(.803,.513,.112,.127),(.733,.450,.094,.063),.018,.005)
    bezel('Pressure seal','seal',(.741,.459,.101,.069),(.710,.428,.085,.058),-.043,.004)
    bezel('Glazing bead','frit',(.713,.431,.085,.055),(.682,.405,.076,.025),-.025,.003)
    if reach > 1:
        bezel('Return stiffener','alloy',(.777,.489,.102,-.564),(.733,.446,.092,-.564),-.603,.005)


def windows(parent):
    for i,center in enumerate(PORT_BAYS):
        reach = 1.165 if i==0 else .315
        bay = bpy.data.collections.new('Port bay %d'%(i+1))
        parent.children.link(bay)
        for sign in (-1,1):
            window(bay,center,center+sign*.86,reach)
        part = Section(bay,'Paired window frame')
        # One continuous sill carries both panes and the centre post.
        part.box('Sill bed','iron',-5.458,center,.481,.233,3.34,.085,.008)
        part.box('Sill facing','pearl',-5.342,center,.478,.033,3.316,.066,.006)
        for dy in (-1.537,-.183,.183,1.537):
            socket(part,-5.326,center+dy,.478,1,.012)
        for name,mat,width,low,high,front,back in [
                ('Divider','iron',.188,.518,1.605,.090,-reach),
                ('Mullion cap','pearl',.144,.531,1.603,.132,.072)]:
            rows = [[pane_point(center,center+s*width/2,low+(high-low)*k/22,d,reach)
                     for s,d in [(-1,front),(1,front),(1,back),(-1,back)]] for k in range(23)]
            sweep(part,name,mat,rows,.008)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Crew quarters'
    scene.unit_settings.system = 'METRIC'
    for mat, color in dict(SWATCHES, frit='aec5e6').items():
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
