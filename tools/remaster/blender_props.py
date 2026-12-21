"""Shared Republic hatches and footlockers, in each model’s closed rest pose."""
from math import cos, pi, sin, sqrt
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import SWATCHES, Section


def corners(x, z, w, h, cut):
    return [(x+a*(w/2-dx), z+b*(h/2-dz))
            for a,b in ((1,1),(-1,1),(-1,-1),(1,-1))
            for dx,dz in ([(0,cut),(cut,0)] if a*b > 0 else [(cut,0),(0,cut)])]


def left(z):
    return -1.166+.205*(z-1.418)**2


def right(z):
    return -.31+.386*(z-1.418)**2


def outside(z):
    return 1.25+sqrt(1.51**2-(z-1.405)**2)


def strip(part, name, mat, a, b, bottom, top, y, depth, edge=.003):
    steps = max(2, round((top-bottom)*14))
    row = [bottom+(top-bottom)*i/steps for i in range(steps+1)]
    shape = [(a(z),z) for z in row]+[(b(z),z) for z in reversed(row)]
    return part.profile(name,mat,shape,y-depth/2,y+depth/2,edge)


def pressing(leaf, face, name, mat, contour, profile):
    """Loft a closed sheet from its back around the lip and into the recess."""
    points, faces = [], []
    for row, (inset, depth) in enumerate(profile):
        ring = contour(inset)
        n = len(ring)
        if len(points) != row*n or not .04 <= depth <= .085:
            raise ValueError(f'Invalid moving hatch section in {name}')
        points.extend((x, face*depth, z) for x,z in ring)
        if row:
            for i in range(n):
                a, b = row*n+i, row*n+(i+1)%n
                faces.append((a-n, b-n, b, a))
    faces.extend((tuple(range(n)), tuple(range(len(points)-n, len(points)))))
    return leaf.solid(name, mat, points, faces, 0)


def hatch_field(leaf, face, side, inner, outer, bottom, top, *, web=0):
    """Follow the stiles at the lip and round off the pressed interior."""
    steps = max(12, round((top-bottom)*26))
    def contour(inset):
        # At the sill a broad vertical web divides the two pockets. Their
        # curved sides return towards it. The top opening has a single arch.
        seat = max(0., min(1., (inset-.006)/.022))
        start = bottom+inset+seat*(.086 if top < 1.2 else .009)
        stop = top-inset-seat*(.087 if bottom > 1.6 else .009)
        left_edge, right_edge = [], []
        for j in range(steps+1):
            f = j/steps
            if top < 1.2:
                f *= f
            z = start+(stop-start)*f
            u, v = inner(z)+side*inset, outer(z)-side*inset
            if side > 0 and bottom > 2:
                # Distribute samples towards the tangent of the arch.
                z = start+(stop-start)*(1-(1-f)**2)
                u, v = inner(z)+inset, outer(z)-inset
                half = .5*(v-u)
                width = half*sqrt(1-.97*(1-(1-f)**2)**2)
                u += (half-width)*seat
                v -= (half-width)*seat
            else:
                # Ease the pocket into the deck with a radiused return.
                roll = 1 - sqrt(1 - .992*(1-f if top < 1.2 else f)**2)
                amount = (v-u)*seat*roll
                # The side against the web stays straight.
                u += amount*(.74*(web < 0) if web else .14)
                v -= amount*(.56*(web > 0) if web else .33)
            if (v-u)*side <= 0:
                raise ValueError('Hatch pocket folds across its web')
            left_edge.append((u,z))
            right_edge.append((v,z))
        return left_edge + right_edge[::-1]
    return pressing(leaf, face, 'Dished enamel', 'hull', contour, [
        (0, .043), (0, .066), (.006, .069), (.028, .069),
        (.035, .067), (.056, .049), (.064, .047),
    ])


def wing(scene, side, *, damage=None):
    # The two backing tongues each have a short stroke independent of the wing.
    neg = side < 0
    rail = left if neg else right
    leaf = Section(scene,'object04' if neg else 'object01')
    tongue = Section(scene,'mesh01' if neg else 'mesh02')
    def middle(z):
        return (left(z)+right(z))*.5
    def outer(z):
        return side*outside(z)
    # The tongue slides into a channel between two skins. Offset their
    # meeting edges in depth so the centre stays light-tight at rest.
    strip(tongue,'Sliding tongue','seal' if damage else 'iron',lambda z: rail(z)+side*.018,
          lambda z: middle(z)-side*.008,-.045,2.85,side*.013,.024)
    if not damage:
        # These stiffeners are exposed when the red shutters part. Both
        # faces stay between the two pressure skins at |Y| = 27 mm.
        for z in (.36,.82,1.28,1.74,2.20):
            strip(tongue,'Slider web','belt',rail,lambda h: middle(h)+side*.022,
                  z,z+.055,side*.013,.026,.002)
    if damage:
        for z in (0.339, 0.808, 1.277, 1.746):
            strip(tongue, "Exposed rib", "iron", rail, middle, z, z+.063, -.042, .026)
        strip(tongue, "Guide", "belt", middle, lambda z: middle(z)+side*.065, .148, 2.06, -.049, .031)
    strip(leaf,'Outer web','iron',lambda z: outer(z)-side*.049,outer,-.045,2.85,0,.064)
    for face in (-1,1):
        skin = strip(leaf,'Pressure plate','iron',rail,outer,-.045,2.85,face*.036,.018,.004)
        def band(title,mat,a,b,z0,z1,lo,hi):
            return strip(leaf,title,mat,a,b,z0,z1,face*(lo+hi)/2,hi-lo)
        def plate(title,mat,x,z,w,h,cut,lo,hi):
            leaf.profile(title,mat,corners(side*x,z,w,h,cut),
                         *sorted([face*lo,face*hi]),min(.003,(hi-lo)*.3))
        def lip(z):
            return rail(z)+side*.185
        def rim(z):
            return outer(z)-side*.148
        band('Guide shoe','rim',rail,lambda z: rail(z)+side*.046,-.04,2.846,.044,.063)
        band('Crescent stile','hull',lambda z: rail(z)+side*.054,lip,-.04,2.846,.044,.067)
        band('Perimeter shoe','alloy',lambda z: rim(z)+side*.01,outer,-.04,2.846,.044,.066)
        # Both models use one die. Cut the localised ruptures through the
        # same two sheets, leaving the rear and the adjacent web intact.
        def inner(z):
            return lip(z)+side*.004

        def border(z):
            return rim(z)-side*.11

        band('Rolled border','pearl',border,rim,-.038,2.84,.044,.071)
        lower = hatch_field(leaf, face, side, inner, border if neg else lambda z: 1.273,
                            -.035, 1.184, web=0 if neg else -1)
        if not neg:
            hatch_field(leaf, face, side, lambda z: 1.651, border, .165, 1.184, web=1)
            band('Web foot','pearl',lambda z: 1.651,border,.055,.165,.044,.068)
            plate('Web','pearl',1.462,.57,.377,1.21,.012,.044,.072)
            band('Vent bridge','hull',inner,border,1.678,2.104,.044,.059)
            band('Vent shoulder','pearl',inner,lambda z: inner(z)+.055,1.679,2.066,.058,.07)
            band('Vent shoulder','pearl',lambda z: border(z)-.055,border,1.679,2.066,.058,.07)
            band('Vent return','pearl',inner,border,2.066,2.105,.058,.07)
        upper = hatch_field(leaf, face, side, inner, border, 1.678 if neg else 2.107, 2.838)
        if damage and face < 0:
            damage(leaf, skin, upper if neg else lower)
        band('Lock transom','pearl',rail,outer,1.186,1.676,.044,.069)

        def light(x, z, radius, mat):
            lens = [(side*x+radius*cos(i*pi/8), z+radius*sin(i*pi/8)) for i in range(16)]
            leaf.profile('Indicator', mat, lens, *sorted([face*.08,face*.084]), .001)

        if damage and neg:
            # object05 remains live on both faces of object04. Its glazed
            # area is 377 x 200 mm, 80 mm below the intact latch centre.
            # Seat a single bezel just behind that glass at |Y| = 122 mm.
            x, z = 1.4235, 1.348
            plate('Signal seat','rim',x,z,.437,.260,.021,.062,.109)
            plate('Signal gasket','seal',x,z,.399,.222,.009,.108,.120)
        elif neg:
            # The tiny amber telltale and its two pilots sit opposite the
            # register. Keep its mask on the lens, inside the sliding cover.
            plate('Latch surround','rim',1.468,1.428,.434,.227,.009,.067,.076)
            plate('Latch well','seal',1.468,1.428,.405,.208,.008,.075,.081)
            plate('Amber lens','lamp',1.404,1.428,.174,.116,.004,.08,.082)
            def aperture(r):
                return [(side*1.404+r*cos(i*pi/12),1.428+r*sin(i*pi/12)) for i in range(24)]

            leaf.rim('Lens mask','oxide',aperture(.044),aperture(.035),
                     *sorted([face*.081,face*.084]),.0006)
            for sign in (-1,1):
                plate('Lens index','oxide',1.404+sign*.046,1.428,.028,.013,.002,.081,.085)
            light(1.583,1.395,.018,'lamp')
            light(1.583,1.461,.017,'white')
        else:
            for i in range(4):
                xx = .688+.387*i

                def mouth(d):
                    return corners(xx,1.893,.336-2*d,.127-2*d,.011-d*.20)

                pressing(leaf,face,'Vent throat','pearl',mouth,[
                    (0,.057), (0,.073), (.008,.081), (.022,.081),
                    (.026,.079), (.033,.063),
                ])
                plate('Intake','iron',xx,1.893,.272,.061,.005,.062,.064)
                plate('Intake shadow','seal',xx,1.901,.264,.038,.003,.063,.065)

            # A single sunk tray with three unequally populated registers.
            plate('Latch surround','rim',.91,1.428,.782,.238,.009,.067,.076)
            plate('Latch tray','alloy',.91,1.428,.751,.201,.005,.075,.079)
            for i, xx in enumerate((.679,.91,1.141)):
                plate('Register','seal',xx,1.428,.176,.149,.005,.078,.081)
                light(xx,1.453,.021,'white' if i == 1 else 'lamp')
                if i != 1:
                    light(xx,1.398,.02,'white')
            plate('Release rim','rim',.05,1.428,.712,.224,.012,.068,.074)
            plate('Release grille','iron',.05,1.428,.679,.198,.006,.073,.076)
            for i in range(5):
                plate('Grille vane','pearl',.05,1.358+i*.035,.65,.022,.003,.075,.082)
            for xx in (-.113,.217):
                plate('Grille stay','alloy',xx,1.428,.012,.18,.003,.081,.085)
            for z in (1.382,1.476):
                plate('Catch seat','alloy',1.433,z,.085,.038,.006,.068,.075)
                plate('Catch','pearl',1.433,z,.071,.022,.004,.074,.082)

        # Four small red strikes on the vent side, one broad strike on
        # the narrow side. The fixed reveal masks their outer edges.
        pads = [(2.158, .408)] if neg else [(1.641+i*.251, .198) for i in range(4)]
        for x, width in pads:
            plate('Strike liner','oxide',x,1.461,width+.022,.258,.009,.068,.073)
            plate('Strike pad','ruby',x,1.461,width,.232,.007,.072,.079)


def shutters(scene):
    # The two painted lips separate with the shutters. A single stripe
    # across them would hang in space during the first part of opening.
    for top in (False, True):
        part = Section(scene, 'object02' if top else 'object03')
        sign = 1 if top else -1
        for face in (-1, 1):
            def contour(margin, start, length):
                row = []
                for i in range(33):
                    t = start + (length-start)*i/32
                    z = 1.689 + sign*t
                    slope = .051*(1-t/(1.162 if top else 1.734))
                    row.append(((left(z)+margin, z+slope), (right(z)-margin, z-slope)))
                return [a for a,b in row]+[b for a,b in reversed(row)]

            def vane(title, mat, margin, back, front, start, length):
                part.profile(title, mat, contour(margin, start, length),
                             *sorted((face*back, face*front)), .002)

            length = 1.162 if top else 1.734
            vane('Shutter track', 'oxide', 0, .091, .101, .005, length)
            vane('Painted lip', 'hull', .002, .100, .11, .005, .047)
            # Form the red return around a sunken panel. The narrow dark
            # reveal below the lip belongs to this shutter on both faces.
            part.rim('Shutter lip', 'ruby', contour(.016, .048, length-.012),
                     contour(.091, .122, length-.087),
                     *sorted((face*.099, face*.119)), .003)
            vane('Crimson armour', 'ruby', .103, .100, .106, .134, length-.099)
            # Two small tabs at the lower shutter's leading edge.
            if not top:
                for z in (1.41, 1.49):
                    part.box('Tab', 'oxide', left(z)+.059, face*.1195, z, .053, .003, .021, .001)


def hatch(scene):
    for side in (-1, 1):
        wing(scene, side)
    shutters(scene)


def locker(scene):
    """Standard plc_footlker, with a single central lock."""
    base = Section(scene,'box18')
    lid = Section(scene,'mesh03')
    base.box('Floor','iron',0,0,.037,.573,1.175,.062,.013)
    base.box('Liner','case',0,0,.069,.526,1.116,.026,.011)
    for s in (-1,1):
        base.box('Skid','iron',0,.451*s,.013,.531,.098,.026,.005)
        base.box('Case','case',s*.282,0,.182,.036,1.19,.291,.008)
        base.box('End wall','case',0,s*.579,.181,.532,.042,.292,.007)
        base.box('Recessed handle','iron',0,s*.597,.233,.25,.007,.052,.002)
        base.box('Gasket','seal',s*.28,0,.329,.031,1.153,.01,.002)
        base.box('End gasket','seal',0,.575*s,.329,.536,.033,.01,.002)
        for u in (.109,.293,.484):
            base.box('Foot recess','alloy',-.299,s*u,.093,.005,.046,.127,.002)
            base.box('Stamped rib','case',-.302,s*u,.096,.004,.039,.119,.001)
            base.box('Heel','iron',-.294,s*u,.032,.018,.035,.024,.002)
        base.box('Hinge seat','iron',.282,.383*s,.301,.032,.148,.053,.005)
    base.box('Keeper','alloy',-.301,0,.276,.012,.229,.102,.004)
    base.box('Lock slot','seal',-.308,0,.283,.007,.182,.077,.003)
    for i in range(5):
        for j in range(3):
            base.box('Code key','keyglass' if (i,j) in ((1,0),(4,1)) else 'alloy',
                     -.313,.027*(i-2),.283+.018*(j-1),.006,.019,.011,.001)
    lid.box('Seal plate','iron',0,0,.342,.579,1.178,.016,.004)
    lid.box('Inner skin','case',0,0,.332,.491,1.096,.013,.004)
    lid.box('Lid pressing','case',0,0,.372,.60,1.2,.054,.009)
    lid.box('Catch','case',-.301,0,.356,.012,.222,.042,.003)
    for s in (-1,1):
        lid.box('Hinge knuckle','alloy',.276,.383*s,.351,.044,.154,.044,.006)
        for x in (-.195,.195):
            for offset in (.511,.553):
                lid.box('Fastener seat','iron',x,s*offset,.399,.049,.018,.003,.001)
                lid.box('Fastener','alloy',x,s*offset,.401,.032,.007,.002,.0007)
        # Two separate shallow pressings across the lid. The centre bridge
        # remains painted to match the broad plain sides of the original.
        lid.box('Rebate','alloy',s*.114,0,.399,.190,.30,.003,.0008)
        lid.box('Access cover','case',s*.114,0,.401,.183,.294,.003,.0008)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for mat, color in dict(SWATCHES,case='a6afc1',keyglass='5274db').items():
        surface = bpy.data.materials.new('rs_'+mat)
        surface.diffuse_color = (*[(v/255)**2.2 for v in bytes.fromhex(color)],1.)
    door = bpy.context.scene
    door.name = 'Hatch'
    for scene,generate in [(door,hatch),
                           (bpy.data.scenes.new('Footlocker'),locker)]:
        bpy.context.window.scene = scene
        scene.unit_settings.system = 'METRIC'
        generate(scene.collection)
        bpy.context.view_layer.update()
    bpy.context.window.scene = door
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.shading.color_type = 'MATERIAL'
            view.shading.show_cavity = True
            view.region_3d.view_distance = 6
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--')+1]).resolve())
