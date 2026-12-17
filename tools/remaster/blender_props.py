"""Blender source for the crew quarters' articulated props, in model rest space."""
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
    part.profile(name,mat,shape,y-depth/2,y+depth/2,edge)


def wing(scene, side, *, damaged=False):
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
    strip(tongue,'Sliding tongue','iron',lambda z: rail(z)+side*.018,
          lambda z: middle(z)-side*.008,-.045,2.85,side*.013,.024)
    if damaged:
        for z in (0.339, 0.808, 1.277, 1.746):
            strip(tongue, "Exposed rib", "alloy", rail, middle, z, z+.063, -.042, .026)
        strip(tongue, "Guide", "belt", middle, lambda z: middle(z)+side*.065, .148, 2.06, -.049, .031)
    strip(leaf,'Outer web','iron',lambda z: outer(z)-side*.049,outer,-.045,2.85,0,.064)
    for face in (-1,1):
        strip(leaf,'Pressure plate','iron',rail,outer,-.045,2.85,face*.036,.018,.004)
        def band(title,mat,a,b,z0,z1,lo,hi):
            strip(leaf,title,mat,a,b,z0,z1,face*(lo+hi)/2,hi-lo)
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
        for z0,z1 in ((-.038,.247),(.26,1.174),(1.689,2.17),(2.184,2.84)):
            band('Enamel insert','hull',lambda z: lip(z)+side*.012,rim,z0,z1,.044,.058)
        band('Lock transom','pearl',rail,outer,1.186,1.676,.044,.069)
        for z0,z1 in ((1.19,1.216),(1.642,1.67)):
            band('Machined line','rim',lambda z: lip(z)+side*.012,rim,z0,z1,.068,.074)
        # The tall divider and the inset arrays pick up the unequal spacing
        # of the original cast panels. Keep their faces below the shutter.
        x = 1.967 if neg else 1.624
        plate('Web seam','alloy',x,.716,.133,.914,.035,.057,.062)
        plate('Web','pearl',x,.716,.107,.89,.031,.061,.068)
        plate('Inspection bezel','rim',x,.473,.069,.234,.017,.067,.072)
        plate('Inspection slot','iron',x,.473,.043,.194,.01,.071,.075)
        for i in range(4):
            plate('Fins','alloy',x,.413+i*.04,.037,.014,.004,.074,.078)
        for i in range(7):
            plate('Sill scoops','iron',.971+i*.093 if not neg else 1.2+i*.086,
                  .142,.053,.059,.011,.057,.064)
        for z in (.35,1.09,1.765,2.09,2.262):
            for x in (abs(lip(z))+.074,abs(rim(z))-.059):
                disk = [(x*side+.024*cos(i*pi/5),z+.024*sin(i*pi/5)) for i in range(10)]
                leaf.profile('Captive socket','alloy',disk,*sorted((face*.057,face*.062)),.001)
                plate('Drive','seal',x,z,.024,.008,.002,.061,.064)
        x = 1.468 if neg else .91
        w = .427 if neg else .78
        plate('Latch surround','rim',x,1.428,w+.045,.265,.034,.067,.076)
        plate('Latch well','seal',x,1.428,w,.226,.027,.075,.079)
        if neg:
            plate('Amber lens','lamp',1.407,1.428,.173,.109,.013,.078,.081)
            for i in range(3):
                plate('Lens fluting','oxide',1.365+.041*i,1.428,.009,.074,.003,.080,.083)
            for z,mat in ((1.39,'lamp'),(1.47,'white')):
                plate('Witness light',mat,1.583,z,.041,.036,.009,.078,.081)
        else:
            for i in range(4):
                xx = .688+.387*i
                plate('Vent rim','rim',xx,1.893,.338,.109,.02,.057,.072)
                plate('Intake','seal',xx,1.895,.286,.064,.012,.071,.076)
            for xx in (.681,.91,1.139):
                plate('Lock segment','alloy',xx,1.428,.155,.16,.017,.078,.081)
                plate('Register','seal',xx,1.428,.12,.122,.011,.080,.083)
                for z,mat in ((1.458,'white'),(1.396,'lamp' if xx != .91 else 'iron')):
                    plate('Status',mat,xx,z,.056,.021,.005,.082,.085)
            plate('Release grille','seal',.052,1.428,.68,.21,.022,.068,.073)
            for i in range(5):
                plate('Grille vane','alloy',.052,1.36+i*.034,.644,.014,.005,.072,.081)
            for xx in (-.113,.217):
                plate('Grille stay','rim',xx,1.428,.016,.19,.003,.079,.083)
        for i in range(3 if neg else 4):
            xx = (1.987 if neg else 1.628)+i*.228
            plate('Strike liner','oxide',xx,1.43,.198,.294,.024,.068,.073)
            plate('Strike pad','ruby',xx,1.43,.164,.247,.019,.072,.079)


def shutters(scene):
    # Overlap the guides in projection only. Keep the swept faces above the fittings.
    for top in (False,True):
        part = Section(scene,'object02' if top else 'object03')
        for face in (-1,1):
            def vane(title,mat,margin,y0,y1):
                row = []
                for i in range(25):
                    f = i/24
                    end = 2.851-margin if top else -.045+margin
                    split = 1.689+(.009+margin)*(1 if top else -1)
                    z = split+(end-split)*f
                    row.append(((left(z)+margin,z+.051*(1-f)),(right(z)-margin,z-.051*(1-f))))
                outline = [a for a,b in row]+[b for a,b in reversed(row)]
                part.profile(title,mat,outline,*sorted((face*y0,face*y1)),.002)
            vane('Shutter track','oxide',0,.091,.101)
            vane('Burnished flange','rim',.033,.100,.105)
            vane('Recess','oxide',.052,.104,.108)
            vane('Crimson armour','ruby',.085,.107,.117)
            z = 1.886 if top else 1.483
            for x in (left(z)+.14,right(z)-.14):
                part.box('Key','rim',x,face*.117,z,.066,.005,.019,.002)


def hatch(scene):
    for side in (-1,1):
        wing(scene,side)
    shutters(scene)


def locker(scene):
    base = Section(scene,'box18')
    lid = Section(scene,'mesh03')
    base.box('Skid','iron',0,0,.039,.58,1.19,.064,.019)
    base.box('Lined floor','seal',0,0,.076,.493,1.09,.035,.014)
    for s in (-1,1):
        base.box('Shell','alloy',s*.26,0,.187,.046,1.153,.253,.01)
        base.box('End wall','iron',0,s*.565,.189,.562,.055,.262,.009)
        base.box('Weather seal','seal',s*.259,0,.319,.033,1.105,.016,.004)
        base.box('End gasket','seal',0,s*.564,.321,.535,.036,.012,.004)
        base.box('Inset grip','seal',0,s*.593,.214,.312,.009,.077,.004)
        base.box('Handhold','rim',0,s*.595,.245,.269,.009,.024,.004)
        base.box('Divider','iron',0,s*.304,.149,.474,.019,.135,.008)
        for x in (-.218,.218):
            base.box('Corner foot','seal',x,.487*s,.022,.136,.195,.043,.012)
        for x in (-.28,.28):
            base.box('End guard','rim',x,.53*s,.175,.037,.111,.299,.012)
            for z in (.075,.268):
                base.box('Tie','iron',x*1.058,.53*s,z,.006,.076,.014,.002)
        base.box('Latch shoe','iron',-.287,.36*s,.19,.023,.108,.251,.007)
        base.box('Latch bed','seal',-.296,.36*s,.235,.009,.08,.144,.004)
        base.box('Kick strip','rim',-.295,.36*s,.108,.01,.068,.065,.004)
        for j in range(3):
            base.box('Recess','seal',-.284,s*(.159+j*.049),.146,.007,.028,.125,.003)
            base.box('Flute','iron',-.289,s*(.159+j*.049),.138,.008,.014,.093,.003)
        base.box('Transport flange','iron',.266,s*.398,.298,.067,.164,.055,.008)
        lid.box('Hinge leaf','alloy',.254,s*.398,.356,.085,.155,.05,.007)
    base.box('Lock casting','rim',-.284,0,.221,.019,.235,.164,.008)
    base.box('Lock recess','seal',-.294,0,.221,.011,.207,.137,.005)
    for i in range(4):
        for j in range(3):
            base.box('Stud','alloy' if i else 'lamp',-.301,.003+i*.026,.19+.03*j,
                     .006,.02,.016,.002)
    for i in range(3):
        base.box('Tumbler','led' if i == 1 else 'iron',-.301,-.047,.19+.03*i,
                 .006,.066,.014,.002)
    lid.box('Lid pan','iron',0,0,.344,.588,1.189,.032,.009)
    lid.box('Inner liner','seal',0,0,.33,.459,1.053,.012,.005)
    lid.box('Lid pressing','alloy',0,0,.37,.565,1.152,.035,.009)
    for x in (-.166,.166):
        lid.box('Top rib','rim',x,0,.388,.038,.546,.014,.005)
    for s in (-1,1):
        lid.box('Corner cap','rim',0,s*.543,.373,.593,.11,.057,.012)
        lid.box('Latch strap','iron',0,s*.36,.391,.577,.102,.019,.005)
        # The buckle sits 2 mm above the strap, including when the lid swings.
        lid.box('Buckle','rim',-.279,s*.36,.376,.047,.084,.053,.006)
        lid.box('Catch','rim',-.307,s*.36,.302,.012,.072,.109,.005)
        lid.box('Thumb tab','ruby',-.315,s*.36,.284,.009,.05,.046,.003)
        lid.box('Inlaid stripe','ruby',0,s*.444,.388,.524,.049,.009,.003)
        for x in (-.166,.166):
            lid.box('Fastener','seal',x,s*.36,.4,.027,.024,.005,.002)
    lid.box('Label recess','seal',0,0,.388,.193,.477,.009,.003)
    lid.box('ID plate','rim',0,-.067,.394,.156,.303,.01,.003)
    for i,w in enumerate((.088,.057,.11,.072,.115)):
        lid.box('Etching','iron',-.059+w/2,-.181+.019*i,.399,w,.007,.002,.0008)
    for y in (.134,.167,.2):
        lid.box('Latch indicator','lamp' if y == .134 else 'iron',0,y,.395,.106,.016,.008,.003)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for mat, color in SWATCHES.items():
        surface = bpy.data.materials.new('rs_'+mat)
        surface.diffuse_color = (*[(v/255)**2.2 for v in bytes.fromhex(color)],1.)
    door = bpy.context.scene
    door.name = 'Hatch'
    for scene,generate in [(door,hatch),(bpy.data.scenes.new('Footlocker'),locker)]:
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
