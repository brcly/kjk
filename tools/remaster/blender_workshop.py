"""Measured in the Taris hideout plan. The bench keeps its own placeable pivot."""

from math import atan2, degrees, radians

from mathutils import Matrix

from blender_hideout_panels import field
from blender_headwall import Section
from blender_passage import outline, tube


def loft(s, name, mat, loops, edge):
    n = len(loops[0])
    faces = [tuple(range(n)), tuple(range((len(loops)-1)*n, len(loops)*n))]
    for row in range(len(loops)-1):
        for j in range(n):
            a, b = row*n+j, row*n+(j+1)%n
            faces.append((a, b, b+n, a+n))
    s.solid(name, mat, [p for ring in loops for p in ring], faces, edge)


def plate(s, name, mat, xy, base, top, edge):
    loft(s, name, mat, [[(x,y,z) for x,y in xy] for z in (base, top)], edge)


def vents(parent):
    s = Section(parent, 'Cabinet')
    s.box('Carcass', 'verdigris', 0, .072, .375, 1.80, .562, .75, .015)
    s.box('Kick', 'verdigris', 0, -.329, .038, 1.8, .24, .076, .009)
    s.box('Lintel', 'verdigris', 0, -.328, .710, 1.8, .238, .081, .009)
    left = -.9
    for a, b in [(-.82,-.404), (-.271,.239), (.351,.82)]:
        x, w = (a+b)/2, b-a
        s.box('Stile', 'verdigris', (left+a)/2, -.327, .372, a-left, .24, .598, .008)
        left = b
        s.box('Drip tray', 'iron', x, -.338, .078, w-.009, .184, .009, .003)
        for side in (-1,1):
            for offset in (.22,.30,.38):
                s.box('Raised tread', 'verdigris', x+side*offset*w, -.345, .087,
                      w*.057, .128, .014, .005)
        # Air path rises behind the inclined grille. Each lip shields a
        # recessed dark throat, visible between blades at grazing angles.
        bank = Section(parent, 'Air intake', (x,-.247,.08), rake=14)
        bank.box('Throat', 'seal', 0, .018, .304, w, .04, .615)
        for side in (-1,1):
            bank.box('Flange', 'louvre', side*(w/2-.019), -.009, .305, .038, .023, .61)
        for i in range(8):
            z = .025+i*.08
            bank.profile('Folded vane', 'louvre',
                         [(-.023,z-.016), (-.023,z+.008), (.004,z+.023), (.004,z-.016)],
                         -.5*w+.025, .5*w-.025, .004, across=True)
        for h in (.105,.613):
            s.knob('Mount', 'iron', a-.036, -.451, h, .012, .007)
    s.box('End stile', 'verdigris', .86, -.327, .372, .08, .24, .598, .008)


def instruments(parent):
    arm = Section(parent, 'Swing arm')
    arm.box('Heel', 'verdigris', -1.053, .410, .802, .183, .051, .052)
    arm.box('Stalk', 'louvre', -1.135, .41, 1.124, .028, .039, .666)
    arm.box('Crank', 'louvre', -.938, .410, 1.443, .411, .039, .028)
    for x,z in [(-1.135,.802), (-1.135,1.443), (-.754,1.443)]:
        arm.knob('Pivot', 'iron', x, .38, z, .021, .06)
        arm.knob('Pin', 'brass', x, .378, z, .008, .004)
    arm.box('Housing', 'verdigris', -.5, .422, 1.448, .5, .039, .4, .009)
    arm.rim('Bezel', 'verdigris', outline(.5,.40,.013,-.5,1.448),
            outline(.432,.33,.009,-.5,1.448), .377,.409,.004)
    arm.box('Shadow line', 'seal', -.5,.397,1.448,.452,.017,.35)
    arm.box('Reticle', 'scope', -.5,.388,1.448,.397,.005,.286,.002, artwork=True)
    for x in (-.732,-.268):
        for h in (1.268,1.628):
            arm.knob('Fixing', 'iron', x,.374,h,.006,.005)


def tools(parent):
    pad = Section(parent, 'Pad', (-.527,-.126,.800))
    pad.frame @= Matrix.Rotation(radians(-46), 4, 'Z')
    pad.box('Base', 'seal', 0,0,.008,.15,.237,.016,.005)
    pad.box('Frame', 'iron', 0,0,.017,.142,.229,.008,.003)
    for i in (-1,0,1):
        pad.box('Contact', 'alloy', .043*i,.043,.022,.039,.11,.005,.002)
    for i in range(4):
        pad.box('Slot', 'seal', 0,-.038-i*.019,.021,.123,.012,.004,.001)
    s = Section(parent, 'Leads and hand tools')
    tube(s, 'Flex', 'seal', [(-.454,-.052,.809),(-.42,.006,.807),(-.39,.035,.806),
                            (-.35,.056,.806),(-.30,.059,.806),(-.19,.03,.806),
                            (-.156,.03,.806),(-.11,.041,.806),(-.052,.085,.81),
                            (-.01,.106,.819),(.04,.125,.825)], .006)
    tube(s, 'Handpiece', 'iron', [(.024,.123,.825),(.184,.079,.825)],.025,20)
    tube(s, 'Collar', 'brass', [(.027,.122,.825),(.042,.118,.825)],.027,20)
    tube(s, 'Barrel', 'alloy', [(.18,.08,.825),(.341,.006,.811)],.01)
    tube(s, 'Tip', 'brass', [(.337,.008,.811),(.47,-.052,.804)],.004)
    tube(s, 'Pick', 'alloy', [(.673,-.175,.811),(.775,.105,.811)],.011)
    tube(s, 'Point', 'brass', [(.650,-.25,.803),(.675,-.171,.811)],.003)


def bench(parent):
    vents(parent)
    instruments(parent)
    s = Section(parent, 'Work surface')
    s.box('Lip', 'verdigris', 0,-.052,.772,2,.987,.044,.009)
    s.box('Bed gasket', 'seal', 0,-.059,.795,1.805,.842,.008,.003)
    # Map the one-piece plate in bench coordinates so the contact marks
    # follow the pad, cord and handpiece. Leave a margin at the rolled lip.
    plate_top = s.box('Replaceable work plate', 'worktop', 0,-.058,.796,1.777,.813,.008,.003)
    for loop in plate_top.data.uv_layers.active.data:
        x, y = loop.uv
        loop.uv = (.5+x/1.82, .5+(y+.058)/.85)
    s.rim('Guard', 'verdigris', outline(2,.987,.021,0,-.052),
          outline(1.853,.862,.021,0,-.05),.787,.850,.003,horizontal=True)
    for side in (-1,1):
        s.box('End cap', 'iron', .94*side,-.512,.8,.03,.072,.102,.003)
        for i in range(5):
            x = side*(.094+.187*i)
            plate(s, 'Recess', 'seal', outline(.021,.021,.009,x,-.437),.798,.8005,.0004)
            plate(s, 'Captive head', 'alloy', outline(.014,.014,.006,x,-.437),.8,.802,.0005)
        s.box('Lip wear strip', 'louvre', .52*side,-.545,.800,.755,.004,.018,.001)
    tools(parent)
    # One repeat of the worn paint covers 1.8 m, so no chip shows twice along
    # the front. Preserve the monitor's dedicated UVs.
    for obj in parent.all_objects:
        if obj.active_material.name == 'rs_verdigris':
            for loop in obj.data.uv_layers.active.data:
                loop.uv.x *= .55
                loop.uv.y *= .55


def light(parent):
    s = Section(parent, 'Recessed lamp')
    for side in (-1,1):
        s.box('End strip', 'task', side*.913,-.062,.820,.028,.837,.052,.003)
    s.box('Rear strip', 'task', 0,.367,.820,1.798,.026,.052,.003)


def window(parent):
    s = Section(parent, 'Splayed opening')
    s.box('Upper wall', 'celadon', 0,.044,7.16,3.607,.088,8.18,.007)
    field(s.parts, 'celadon', 1.798, 3.10, 11.2, (4.50, 5.25), (3.82, 5.98, 8.60),
          lambda x, z, out: (x, -out, z), courses=(9.9,))
    s.profile('Soffit', 'jamb', [(0,3.075),(.086,3),(2.14,3),(2.14,3.09),(0,3.09)],
              -1.805,1.805,.006,across=True)
    for sign in (-1,1):
        profile = [(1.803,0),(1.533,1.279),(1.533,2.14),(1.585,2.14),
                   (1.585,1.284),(1.849,.036)]
        plate(s,'Return','jamb',[(x*sign,y) for x,y in profile],0,3.076,.006)
    # Stop at the retained glazing. A compressible seal closes the gap
    # between the painted return and the narrow metal stop.
    for mat, width, y, d in [('iron',.039,2.013,.048), ('seal',.053,2.058,.073)]:
        s.rim('Window stop',mat,outline(3.084,2.27,.066,0,1.875),
              outline(3.066-2*width,2.25-2*width,.038,0,1.875),y,y+d,.004)
    # Keep this ledge below the top of the slope. At .750 m its sunlit top
    # showed from the entry as a strip one pixel tall, which flickered.
    s.box('Lower return','fold',0,1.669,.640,3.091,.95,.078,.006)
    s.box('Frame skirt','iron',0,2.036,.716,3.091,.040,.096,.004)
    # Sill base is a tapered wedge, flush with the floor at the front.
    loft(s,'Plinth','fold',[
        [(-w,y,0),(w,y,0),(w,y,h),(-w,y,h)]
        for w,y,h in [(1.808,0,.067),(1.538,1.236,.789),(1.539,1.278,.679)]], .006)
    rake = degrees(atan2(.667,1.137))
    slope = Section(parent, 'Sill panels', (0,.024,.104), rake=rake)
    for sign in (-1,1):
        def panel(name, shape, mat='sill', top=0):
            plate(slope,name,mat,[(x*sign,y) for x,y in shape],-.033,top,.004)
        panel('Bed',[(.078,-.011),(1.711,-.011),(1.47,1.331),(.078,1.331)],'join',-.014)
        panel('Apron',[(.09,0),(.48,0),(.779,.37),(.09,.37)])
        panel('Wing',[(.495,0),(1.698,0),(1.63,.37),(.794,.37)])
        panel('Slope',[(.09,.383),(1.628,.383),(1.456,1.318),(.09,1.318)])
    plate(slope,'Keel','fold',[(0,-.049),(.087,0),(.087,1.354),(-.087,1.354),
                               (-.087,0)],-.032,.008,.007)


def pier(parent):
    s = Section(parent, 'Work wall')
    # Long flanking chamfers and the large recessed taper above the hood.
    plate(s,'Backing','join',[(-1.803,0),(-1.724,-.062),(1.724,-.062),
                               (1.803,0),(1.803,.047),(-1.803,.047)],0,11.25,.003)
    s.box('Lower panel','pier',0,-.070,.972,2.332,.03,1.944)
    for sign in (-1,1):
        for z0,z1 in [(0,1.945),(1.958,3.068),(3.082,6.08),(6.14,11.25)]:
            plate(s,'Edge return','pier',[(sign*x,y) for x,y in
                  [(1.18,-.085),(1.712,-.085),(1.803,-.001),(1.79,.016),(1.18,-.05)]],
                  z0,z1,.005)
        # The outer diagonal converges with the inner pair at the deep
        # transverse joint. Leave a small shadow gap at both fold lines.
        s.profile('Diagonal fold','pier',[(sign*x,z) for x,z in
                  [(1.18,3.08),(1.70,3.08),(1.19,6.08),(1.18,6.08)]],-.099,-.08,.003)
        for z0,z1,w0,w1 in [(1.958,3.068,.18,.574),(3.082,6.08,.58,1.126),
                             (6.14,11.25,1.126,1.075)]:
            s.profile('Cheek','pier',[(sign*x,z) for x,z in
                      [(w0,z0),(1.167,z0),(1.167,z1),(w1,z1)]],-.085,-.055,.005)
    for z0,z1,w0,w1 in [(1.958,3.068,.15,.544),(3.082,6.08,.55,1.096),
                         (6.14,11.25,1.096,1.045)]:
        s.profile('Inset','pier',[(-w0,z0),(w0,z0),(w1,z1),(-w1,z1)],-.069,-.054,.004)
    for sign in (-1,1):
        # Raised rails cover the upright joints, as on the original sheet.
        # They stop above the bench, which stands a few millimetres clear.
        for z0,z1 in [(2.01,3.060),(3.090,6.00),(6.22,11.2)]:
            s.box('Upright rail','pier',sign*1.174,-.104,(z0+z1)/2,.066,.044,z1-z0,.007)
        # A rolled lip catches the light along the outside of the taper.
        for z0,z1,w0,w1 in [(2.01,3.068,.198,.574),(3.082,6.03,.58,1.117)]:
            s.profile('Taper lip','pier',[(sign*x,z) for x,z in
                      [(w0,z0),(w0+.034,z0),(w1+.034,z1),(w1,z1)]],-.103,-.08,.006)
    # The heavy transverse joint sits between two folded lips.
    s.box('Transverse joint','join',0,-.088,6.11,3.40,.010,.13,.002)
    for z in (6.03,6.19):
        s.box('Joint lip','pier',0,-.1,z,3.40,.040,.044,.007)
    # Stamped bars and shallow pressings, placed as the original sheet has
    # them. The two sides are deliberately not mirror images.
    for i,(x,z,w,h) in enumerate([(-1.45,2.30,.40,.026),(-1.52,2.36,.22,.026),(-.86,2.62,.30,.022),
                    (-.92,2.14,.36,.022),(.92,2.40,.34,.022),(1.43,2.62,.36,.026),
                    (1.49,2.56,.24,.026),(.84,2.08,.24,.022),(0,3.02,.58,.022),
                    (-1.44,3.62,.30,.024),(1.47,4.05,.24,.024),(0,3.74,.62,.024),
                    (-.36,4.52,.30,.024),(.30,4.86,.40,.024),(0,5.58,1.02,.034),
                    (-1.44,7.05,.36,.028),(1.46,7.62,.30,.028),(-.52,7.42,.56,.028),
                    (.40,8.10,.70,.028),(-.20,9.30,.92,.034)]):
        # A bar over a row of light samples leaves a dark smudge around it.
        # Move each bar to the middle of the gap between two rows.
        low, high, rows = next(p for p in ((1.958,3.068,9),(3.082,6.08,23),(6.14,11.25,38)) if z < p[1])
        z = low + (int((z-low)/(high-low)*rows)+.5)*(high-low)/rows
        inset = abs(x) < .15 + .55*(z-1.958)/1.6 or z > 6.14 and abs(x) < 1.0
        # Every second one is a dark recess, so few edges catch the light.
        s.box('Stamped bar','join' if i%2 else 'pier',x,-.066 if inset else -.082,z,w,.018,h,.004)
    # Two banks of slots breathe for the plant behind the wall.
    for x,z0,count,w,y in [(1.46,2.05,4,.30,-.0865),(-1.46,3.18,3,.28,-.0865),(0,6.72,5,.74,-.0705)]:
        for i in range(count):
            s.box('Vent slot','join',x,y,z0+.062*i,w,.006,.026,.002)
            s.box('Vent hood','pier',x,y-.007,z0+.062*i+.020,w+.022,.022,.014,.004)
    for i in range(5):
        s.box('Recessed catch','join',0,-.072,2.17+.152*i,.086,.008,.048,.003)
    for z in (6.38,10.98):
        s.box('Shadow joint','join',0,-.073,z,1.134,.01,.129)
        s.box('Cover','pier',0,-.081,z,1.103,.016,.098)
    hood(parent)


def hood(parent):
    """The casing over the bench, on the exact corners of the original
    `mesh540`. It is one closed shape with a flat underside."""
    s = Section(parent, 'Hood')
    half = [(.18,-.169,1.95), (.18,-.065,1.95), (.425,-.169,1.272), (.425,-.065,1.272),
            (.36,-.169,1.2), (.36,-.065,1.2), (.377,-.204,1.231), (.27,-.254,1.275),
            (.135,-.425,1.5), (.27,-.425,1.275), (.135,-.595,1.463), (.225,-.595,1.275),
            (.045,-.766,1.35), (.09,-.723,1.275)]
    n = len(half)
    points = half + [(-x,y,z) for x,y,z in half]
    # Faces of one side, then those that cross the middle.
    side = [(0,2,3,1), (2,4,5,3), (0,2,6,7), (0,7,8), (2,4,6), (7,8,9),
            (8,10,11,9), (11,13,12), (12,10,11)]
    across = [(0,1), (0,8), (4,5), (4,6), (6,7), (8,10), (10,12), (12,13)]
    faces = side + [tuple(k+n for k in face) for face in side]
    faces += [(a,b,b+n,a+n) for a,b in across]
    under, back = (7,9,11,13), (1,3,5)
    faces += [under+tuple(k+n for k in reversed(under)), back+tuple(k+n for k in reversed(back))]
    s.solid('Casing','hood',points,faces,.007)
    # An air intake in the flat underside: a dark throat, a frame and slats.
    s.box('Throat','seal',0,-.440,1.2735,.40,.270,.004,.001)
    s.rim('Intake frame','iron',outline(.44,.31,.030,0,-.440),outline(.396,.266,.018,0,-.440),
          1.262,1.276,.003,horizontal=True)
    for i in range(7):
        s.box('Intake slat','iron',0,-.550+.0367*i,1.268,.40,.010,.008,.002)
    # A clamp holds the neck to the wall plate.
    s.box('Neck clamp','iron',0,-.124,1.925,.412,.118,.026,.004)
    for x in (-.15,-.05,.05,.15):
        s.knob('Clamp fixing','alloy',x,-.186,1.925,.007,.008)

    def slope(u, v, out):
        """The front of the neck: across it, down it, and out of it."""
        run, drop = .4902, .8691
        return (u, -.169-run*v-drop*out, 1.95-drop*v+run*out)

    def cover(name, mat, contour, low, high, edge):
        loft(s,name,mat,[[slope(u,v,h) for u,v in contour] for h in (low, high)],edge)

    # A service plate with four slots follows the taper of the neck.
    cover('Service plate','hood',[(-.128,.085),(.128,.085),(.110,.420),(-.110,.420)],-.004,.007,.003)
    for i in range(4):
        w, v = .078-.0015*i, .165+.036*i
        cover('Plate slot','seal',[(-w,v),(w,v),(w,v+.013),(-w,v+.013)],.004,.0076,.0006)
        cover('Slot hood','hood',[(-w-.006,v-.009),(w+.006,v-.009),(w+.006,v+.001),(-w-.006,v+.001)],.006,.014,.002)
    for sign in (-1,1):
        for u, v in ((.112,.103), (.097,.402)):
            cover('Plate fixing','iron',outline(.015,.015,.004,sign*u,v),.006,.0105,0)
