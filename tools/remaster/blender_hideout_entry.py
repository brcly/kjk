"""K1 South Apartments. The room is on +Y, with the door pivot at the origin."""

from functools import partial
from math import cos, dist, pi, sin

from mathutils import Matrix

from blender_bunk import mesh_object
from blender_headwall import Section
from blender_hideout_wall import bend


def stations():
    # Object306. Keep the unequal radii and long flat head. Each pair
    # gives the inner point and the direction of the local outward step.
    leg = [((-2.25, -.009), (-1, 0))]
    leg.extend(((-2.25, i*.1), (-1, 0)) for i in range(1, 22))
    for i in range(1, 29):
        t = pi*i/56
        leg.append(((-1.721-.529*cos(t), 2.1+.296*sin(t)), (-cos(t), sin(t))))
    head = [((i*1.721/18, 2.396), (0, 1)) for i in range(-17,18)]
    return leg + head + [((-x,z),(-u,v)) for (x,z),(u,v) in reversed(leg)]


def sweep(parent, name, mat, section, sign=1):
    # A single datum for the seal, the recessed lamp and every casing
    # layer. Split normals at folds, preserve tangents through both bends.
    points, faces, uv = [], [], []
    n = len(section)
    length = 0
    for i, ((x,z), (u,v)) in enumerate(stations()):
        if i:
            length += dist(previous, (x,z))
        previous = x,z
        for j, (r,y) in enumerate(section):
            points.append((x+r*u, y*sign, z+r*v))
            uv.append((length/.46, j/(n-1)) if mat == 'stripglass' else (length, y+r))
            if i and j:
                k = len(points)-1
                face = (k-n-1, k-n, k, k-1)
                faces.append(face if sign == 1 else face[::-1])
    return mesh_object(name, points, faces, uv, ['rs_'+mat], parent)


def lining(parent):
    for sign in (-1,1):
        # The leaves also move 200 mm towards the apartment as they part.
        # Start the inside reveal just beyond their furthest travel.
        y = .344 if sign == 1 else .158
        sweep(parent, 'Pocket return', 'plinth', [(.40,y), (.004,y)], sign)
        sweep(parent, 'Inner edge', 'channel',
              [(.004,y), (0,y+.006), (0,.351), (.006,.357)], sign)
        # A shallow crown keeps both rows of flutes visible at the bend.
        glass = [(.006+.17*i/8-.012*sin(pi*i/8), .357+.174*i/8) for i in range(9)]
        sweep(parent, 'Bent diffuser', 'stripglass', glass, sign)
        sweep(parent, 'Outer bead', 'gasket', [(.176,.531), (.178,.54)], sign)
        sweep(parent, 'Pale return', 'ceramic', [(.178,.54), (.003,.613)], sign)
        sweep(parent, 'Inner reveal', 'plinth', [(.003,.613), (0,.617), (0,.763)], sign)
        # Paired dark clips sit at the edges of the lamp. The centre
        # remains bright at each join, as on the long wall lights.
        for side in (-1,1):
            bank = Section(parent, 'Upright clips')
            for z in (.75, 1.575):
                for r,d in ((.027,.390), (.125,.498)):
                    bank.box('Clip', 'channel', side*(2.25+r), d*sign, z, .037,.046,.042,.004)
        head = Section(parent, 'Header clips')
        for x in (-1.36,-.68,0,.68,1.36):
            for r,d in ((.027,.390), (.125,.498)):
                head.box('Clip', 'channel', x, d*sign, 2.396+r, .046,.046,.037,.004)
    # Enclose the pockets around the full opening stroke. The room has
    # no exterior wall here. At a shallow angle even a closed leaf exposes
    # the slot beyond its outer edge. Keep the lid above the sliding rails.
    pocket = Section(parent, 'Slide pockets')
    pocket.box('Cover', 'jamb', 0,.093,2.631,11.16,.554,.044,.003)
    for side in (-1,1):
        pocket.box('Stop', 'ribcoat', 5.563*side,.093,1.308,.035,.554,2.64,.004)
        pocket.box('Pocket floor', 'iron', 3.99*side,.093,-.009,3.18,.554,.016,0)
        # The angled top joins the back of the curved metal return.
        cheek = [(side*x,z) for x,z in ((2.54,-.014), (5.58,-.014),
                 (5.58,2.67), (1.704,2.67), (1.704,2.59), (2.14,2.522),
                 (2.41,2.388), (2.54,2.17))]
        for y in (-.18,.366):
            pocket.profile('Cheek', 'channel', cheek, y-.017,y+.017,.002)
    # Flush track. Nothing extends above the closed leaves' soles.
    s = Section(parent, 'Sill')
    s.box('Substrate', 'gasket', 0,0,-.010, 4.85,1.526,.014,0)
    for side in (-1,1):
        s.box('Apron', 'ribcoat', 0,.536*side,-.005, 4.51,.449,.010,.001)
        s.box('Runner', 'channel', 0,.104*side,-.006, 4.51,.204,.009,.001)
        for k in range(-2,3):
            s.box('Threshold plate', 'iron', .898*k,.256*side,-.007, .893,.098,.012,.002)
            for y in (.059, .154, .258):
                s.box('Inset', 'runner', .898*k,y*side,-.001, .872,.060,.002,.0005)


def casing(parent):
    # Object135 rolls out of the wall, then back towards the lamp.
    sweep(parent, 'Inner fillet', 'channel', [(0,.762), (.022,.897), (.026,.907)])
    sweep(parent, 'Throat', 'ribcoat', [(.026,.907), (.090,.94), (.103,.944)])
    sweep(parent, 'Rolled surround', 'jamb',
          [(.103,.944), (.114,.942), (.247,.871), (.263,.862)])
    sweep(parent, 'Outer rim', 'ribcoat', [(.263,.862), (.272,.853), (.31,.742)])
    # Close the transition to the straight chords of the retained wall.
    sweep(parent, 'Bedding', 'ribcoat', [(.31,.742), (.43,.742)])
    s = Section(parent, 'Spine')
    s.profile('Spine base', 'gasket',
              [(-.15,2.775),(.15,2.775),(.3,3.375),(.3,11.25),(-.3,11.25),(-.3,3.375)],
              .741,.785,.007)
    s.profile('Tapered end', 'channel',
              [(-.111,2.839),(.111,2.839),(.229,3.375),(.229,5.246),(-.229,5.246),(-.229,3.375)],
              .779,.833,.009)
    s.profile('Foot of spine', 'jamb',
              [(-.091,2.875),(.091,2.875),(.194,3.352),(-.194,3.352)],
              .829,.844,.004)
    s.box('Upper spline', 'jamb', 0,.804,8.252,.458,.058,6,.008)
    s.box('Joint', 'iron', 0,.834,3.393,.438,.008,.024,.003)
    for side in (-1,1):
        s.box('Spine return', 'ribcoat', .214*side,.833,7.308,.024,.021,7.88,.004)
    s.box('Plate', 'jamb', 0,.835,4.110,.389,.010,1.372,.003)
    s.box('Joining plate', 'iron', 0,.835,5.038,.388,.010,.452,.003)
    s.box('Reveal', 'ribcoat', 0,.841,4.874,.105,.010,.156,.004)


def rectangle(x0, x1, z0, z1):
    return [(x0,z0), (x1,z0), (x1,z1), (x0,z1)]


def press(s, name, outside, inside):
    # Sloped pressed returns, not a second plate over the well.
    loops = [(outside,.067), (outside,.112), (inside,.077), (inside,.067)]
    p = [(x,y,z) for loop,y in loops for x,z in loop]
    n = len(outside)
    faces = [(k*n+i, k*n+(i+1)%n, (k+1)%4*n+(i+1)%n, (k+1)%4*n+i)
             for k in range(4) for i in range(n)]
    s.solid(name, 'indigo', p, faces, .004)


def arc(inner, outer, start=0, end=1):
    # Preserve the straight foot of the quarter sweep. Continue its
    # tangent up to the shoulder beside the tall rectangular stamping.
    def point(radius, t):
        a = t*pi/2
        return 1.302+radius*cos(a), 1.481+radius*.949*sin(a)
    ts = [start+(end-start)*i/24 for i in range(25)]
    return [point(outer,t) for t in ts] + [point(inner,t) for t in ts[::-1]]


def panel(s):
    # Inside and outside faces share the same pressed fields. Highest
    # points are 112 mm either side of the centerline on the original.
    for x0,x1 in ((.062,.214), (.968,1.119), (1.169,2.513)):
        s.box('Stile', 'indigo', (x0+x1)/2,.083,1.295,x1-x0,.027,2.582,.004)
    for z0,z1 in ((.004,.298),(.854,1.207),(2.341,2.586)):
        s.box('Cross rail', 'indigo', .591,.083,(z0+z1)/2,.754,.027,z1-z0,.003)
    s.box('Meeting rail', 'blueblack', .037,.079,1.295,.065,.013,2.569,.003)
    for z in (.205,.89,1.574,2.295):
        s.box('Rail joint', 'slate', .041,.086,z,.048,.006,.021,.002)

    for lower,upper in ((.298,.854), (1.207,2.341)):
        press(s, 'Recess', rectangle(.214,.968,lower,upper),
              rectangle(.289,.892,lower+.076,upper-.076))
        # Set the bed below the rolled lip. The upper tint only occupies
        # the top portion of the tall inset in the shipped doorway.
        s.box('Recess lining', 'blueblack', .5905,.075,(lower+upper)/2,
              .599,.004,upper-lower-.155,.001)
    for x in (.441,.74):
        s.box('Patinated cap', 'olive', x,.078,2.115,.293,.008,.292,.003)
        s.box('Pressed face', 'umber', x,.082,2.108,.257,.007,.258,.003)
    for z,h in ((1.911,.105),(1.791,.12)):
        s.box('Recess band', 'umber', .591,.078,z,.595,.006,h,.0015)
    for x in (.33,.85):
        s.box('Groove', 'gasket', x,.077,.56,.018,.004,.282,.001)
    for z in (.512,.576,.64):
        s.box('Flute', 'slate', .59,.077,z,.407,.005,.013,.001)

    # Segmented olive rib, its pale arris and the exposed return below.
    s.profile('Shadow of arc', 'blueblack', arc(.375,.844), .091,.099,.002)
    s.profile('Outer return', 'blueblack', [(2.076,.636),(2.145,.492),
              (2.145,1.481),(2.076,1.481)], .091,.099,.002)
    s.profile('Top relief', 'blueblack',
              [(1.287,2.14),(1.528,2.133),(1.611,2.211),(1.253,2.351)],
              .094,.098,.001)
    s.profile('Inner margin', 'olive', arc(.419,.558), .095,.102,.003)
    s.profile('Fine rim', 'bright', arc(.771,.796), .098,.112,.002)
    for a,b in ((0,.325),(.338,.664),(.677,.986)):
        s.profile('Arc segment', 'olive', arc(.577,.768,a,b), .097,.112,.004)
    s.profile('Inner rim', 'bright', arc(.553,.569), .098,.110,.002)
    s.profile('Knee', 'olive', [(1.879,.855),(2.07,.643),(2.07,1.481),(1.879,1.481)],
              .093,.111,.003)
    s.profile('Return', 'umber', [(1.721,1.053),(1.86,.88),(1.86,1.481),(1.721,1.481)],
              .092,.105,.003)
    # Swept rail and lower inset with the same three tangent points as
    # the low-poly shoulder. Keep the dark cut inside it.
    top = [(1.2,1.208)]
    top.extend(bend(top[0], (1.72,1.208), (2.033,.722), (2.308,.3), 30))
    bottom = [(1.911,.3)]
    bottom.extend(bend(bottom[0], (1.778,.67), (1.505,.847), (1.2,.854), 26))
    s.profile('Swept rail', 'indigo', top+bottom, .094,.108,.005)
    s.profile('Heel', 'blueblack', [(1.346,.298),(1.881,.298),(1.745,.515),
              (1.573,.69),(1.346,.814)], .094,.101,.003)
    # The rail has a narrow burnished upper arris and a dark lower cut.
    s.profile('Rail arris', 'flank', top+[(x,z-.056) for x,z in reversed(top)],
              .105,.112,.001)
    s.profile('Pressing below rail', 'blueblack',
              [(x,z+.022) for x,z in bottom]+bottom[::-1], .106,.111,.001)
    s.box('Rail seam', 'blueblack', 1.539,.108,.903,.569,.005,.012,.001)
    s.box('Return joint', 'blueblack', 1.978,.109,1.044,.17,.007,.014,.001)
    s.profile('Outer arris', 'bright', [(2.073,.64),(2.096,.613),
              (2.096,1.481),(2.073,1.481)], .098,.111,.002)
    # Paired narrow bright strokes tucked behind the foot of the curve.
    s.box('Service recess', 'gasket', 1.629,.099,1.33,.132,.01,.402,.004)
    for x in (1.601,1.658):
        s.box('Link', 'alloy', x,.105,1.334,.019,.01,.322,.002)
        for z in (1.224,1.418):
            s.box('Ferrule', 'bright', x,.108,z,.036,.008,.065,.002)
    for x0,x1 in ((.079,.189), (.994,1.104)):
        for z in (.838,1.278,1.795,2.241):
            s.box('Stile band', 'jamb', (x0+x1)/2,.097,z,x1-x0,.004,.016,.001)
    s.box('Upright bead', 'blueblack', .999,.10,1.964,.013,.009,.539,.001)
    s.box('Shoulder trim', 'flank', 1.726,.098,2.283,.852,.006,.016,.001)
    for z in (.274,.918,1.17,2.35):
        s.box('Joint', 'blueblack', .59,.098,z,1.049,.006,.011,.001)
        if z in (.274,.918,2.35):
            s.box('Outer joint', 'blueblack', 1.821,.098,z,1.289,.006,.012,.001)
    for x in (1.202, 1.236):
        s.box('Narrow pressing', 'blueblack', x,.097,1.763,.013,.005,1.08,.001)
    for z in (.254,1.166,2.315):
        for x in (.157,1.039):
            s.box('Tab', 'channel', x,.10,z,.048,.008,.023,.002)


def leaf(side, parent):
    s = Section(parent, 'Sliding leaf')
    s.frame = Matrix.Diagonal((side,1,1,1))
    s.box('Core', 'gasket', 1.264,0,1.294,2.528,.149,2.586,.001)
    for face in (-1,1):
        s.frame = Matrix.Diagonal((side,face,1,1))
        panel(s)


ASSEMBLIES = [('DoorLining', lining), ('DoorCasing', casing),
              ('huba166', partial(leaf, 1)), ('huba168', partial(leaf, -1))]
