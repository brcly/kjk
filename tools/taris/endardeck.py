"""Endar Spire interior work, in metres in the original ship's local deck space.

Keep the room anchors and all interactive set pieces in the game. Positive U runs
down a passage, positive V to starboard, and H is height above its finished deck.
"""
from math import cos, sin, pi, tau


import district as d
from cantina import finish
from foundry import band, box, drum, frame, glow, metal, quad, rig, rod, shine


anchors = {
    'm01aa_08c': ('object23', 'lhr_wall01', 1286, 552, (39.4685, 130.475, 0.0)),
    'm01aa_07a': ('object60', 'lhr_wall07', 2780, 1982, (34.1285, 146.727, 0.0)),
    'm01aa_06a': ('object18', 'lhr_wall01', 3476, 1492, (22.4143, 120.742, 0.0)),
    'm01aa_08b': ('object5039', 'lhr_wall01', 1282, 544, (42.1394, 104.304, 0.0)),
    'm01aa_06b': ('object51', 'lhr_wall01', 1854, 784, (29.2351, 95.7401, 0.0)),
    'm01aa_04a': ('mesh323', 'lhr_wall07', 1630, 756, (45.16, 58.9807, 0.0)),
    'm01aa_03a': ('object36', 'lhr_wall01', 4297, 2374, (46.5585, 33.2296, 0.0)),
    'm01aa_02a': ('object257', 'lhr_wall01', 3475, 1481, (30.777, 20.707, 0.0)),
    'm01aa_01a': ('loft27', 'lhr_wall01', 792, 336, (15.7058, 22.2345, 0.0)),
    'm01aa_08a': ('mesh48', 'lhr_wall01', 1483, 653, (40.5183, 118.218, 0.0)),
    'm01aa_05a': ('object218', 'lhr_wall01', 1612, 752, (28.8011, 81.5966, 0.0)),
    'm01aa_09': ('object187', 'lhr_wall01', 1543, 893, (14.0, 90.0, 0.0)),
    'm01aa_10': ('object137', 'lhr_wall01', 1350, 801, (43.0, 80.0, 0.0)),
    'm01ab_09a': ('object03', 'lhr_wall01', 4474, 1962, (62.3161, 103.166, 0.0)),
    'm01ab_11a': ('object367', 'lhr_wall01', 3280, 1320, (80.7842, 57.6498, 0.0)),
    'm01ab_10a': ('object342', 'lhr_wall01', 2192, 952, (78.107, 73.1037, 0.0)),
    'm01ab_09b': ('object01', 'lhr_wall07', 54, 40, (46.9185, 120.136, 0.0)),
    'm01ab_12a': ('object392', 'lhr_wall09', 1334, 544, (82.1373, 39.6022, 0.0)),
}

porcelain = metal('dae0df')
bone = metal('baa995')
rib = metal('667887')
alloy = metal('97adba')
graphite = metal('293542')
seal = metal('111821')
oxide = metal('842b2a')
rust = metal('af3928')
brass = metal('c68547')
ice = glow('a1e2ff')
glass = glow('e1f4fc')
cyan = glow('47cedd')
gold = glow('ffb74d')
alarm = glow('ff3011')
mint = glow('61f7ac')
blue = [.28, .68, 1.16]
warm = [1.22, .55, .21]
cold = [.66, .86, 1.03]
red = [1.31, .102, .043]
sides = (-1, 1)


def display(x, y, z, w, h, style=0):
    """A deep bezel around an active avionics screen. Front faces local +V."""
    box(x, y, z, w, .18, h, rib, .064, .022)
    box(x, y+.094, z+.034, w-.066, .042, h-.068, seal, .014)
    p = [d.world(x+a*(w-.143), y+.118, z+.07+b*(h-.14))
         for a, b in ((-.5,0),(.5,0),(.5,1),(-.5,1))]
    d.panel(p, -59.-(.19,.57,.88)[style], [(0,0),(1,0),(1,1),(0,1)])
    for i in range(4):
        d.face(x-w*.5+.13+i*.051, y+.12, z+.042, .029, .012, gold if i==2 else ice)


def bolts(x, y, z, span):
    for i in sides:
        rod((x+i*span,y,z),(x+i*span,y+.027,z),.038,seal,6)
        rod((x+i*span,y+.026,z),(x+i*span,y+.033,z),.021,alloy,6)


def grate(x, y, z, w, h, n):
    box(x,y,z,w,.112,h,graphite,.039)
    d.face(x,y+.058,z+.04,w-.1,h-.08,seal)
    for i in range(n):
        box(x,y+.074,z+.059+i*(h-.122)/n,w-.135,.054,(h-.125)/n*.49,rib)


def lamp(x, y, z, length, tint, depth=.55):
    """A recessed light tray with shoulder clips, two lenses and a dark reveal."""
    box(x,y,z+.047,length+.19,depth+.13,.18,graphite,.089,.023)
    box(x,y,z+.016,length,depth,.08,alloy,.063)
    box(x,y,z+.009,length-.082,depth-.04,.046,seal,.04)
    for s in sides:
        box(x,y+s*depth*.18,z,length-.179,depth*.265,.028,tint,.018)
        for j in sides:
            box(x+s*(length*.5-.13),y+j*(depth*.5+.028),z+.025,.115,.11,.103,brass,.011)


def rail(path,r,c,n=7):
    for a,b in zip(path,path[1:]):
        rod(a,b,r,c,n)


def rib_section(x, sign, major):
    """Follow the rolled return of a corridor from its kick plate to the crown."""
    curve=[(2.66,.015),(2.97,.149),(3.26,.27),(3.7,.445),(4.02,.67),
           (4.23,.88),(4.34,1.17),(4.38,1.54),(4.31,1.99),(4.12,2.34),
           (3.83,2.62),(3.45,2.85),(2.98,3.04),(2.31,3.16),(1.05,3.16)]
    def section(v,h,t):
        return v+t*(v-1.6)*.26, h+t*(h-1.64)*.38
    band=[(-.325,.7,None),(-.325,.01,seal),(-.28,-.041,alloy),
          (-.226,-.041,oxide),(-.2,-.021,seal),(-.19,.031,graphite),
          (-.145,.031,graphite),(-.126,-.108,alloy),(-.094,-.15,rib),
          (.094,-.15,oxide if major else graphite),(.126,-.108,rib),
          (.145,.031,alloy),(.19,.031,graphite),(.2,-.021,seal),
          (.226,-.041,oxide),(.28,-.041,alloy),(.325,.01,rib),(.325,.7,seal)]
    def at(i, u, t):
        v,h = section(*curve[i],t)
        return d.world(x+u,sign*v,h)
    for i in range(1,len(curve)):
        for (a,v,_),(b,w,c) in zip(band,band[1:]):
            quad(at(i-1,a,v),at(i-1,b,w),at(i,b,w),at(i,a,v),c,True)
        if i in (3,4,7,8,11,12,13):
            col=gold if major else ice
            quad(at(i-1,-.033,-.161),at(i-1,.033,-.161),
                 at(i,.033,-.161),at(i,-.033,-.161),col,True)
    box(x,sign*4.21,1.24,.39,.29,.6,graphite,.069,.032)
    for j in range(4):
        box(x,sign*4.058,1.36+j*.088,.2,.041,.039,alarm if major and j==1 else alloy)


def spine(length, i, broken):
    """Overhead service spine, with breaks between the illuminated trays."""
    centre=length/2
    box(centre,0,2.934,length,2.24,.32,graphite,.11)
    for s in sides:
        box(centre,s*1.142,2.792,length,.285,.48,rib,.085,.021)
        box(centre,s*1.138,2.777,length-.11,.126,.023,seal)
        box(centre,s*1.138,2.765,length-.34,.062,.018,ice if not broken else alarm)
        for k,c in enumerate((brass,graphite,alloy)):
            v=s*(1.46+k*.204)
            rod((0,v,3.026),(length,v,3.026),.087 if k!=1 else .123,c)
        for f in (.07,.93):
            box(length*f,s*1.56,2.86,.122,.85,.38,alloy,.034)
        # Close off the bundle at a service bulkhead instead of bare pipe ends.
        for stop in (.042,length-.042):
            box(stop,s*1.598,2.886,.094,.812,.546,graphite,.032)
    if not broken:
        lamp(centre,0,2.805,length*.55,glass if i%3 else ice,.96)
    else:
        box(centre,0,2.89,length*.79,1.74,.1,seal)
        for u in range(9):
            y=(u-4)*.18
            rod((.28,y,2.861),(length-.28,y,2.861),.041,rib,6)
        for j,c in enumerate((rust,seal,brass,graphite)):
            rail([(.33+(length-.66)*k/10,-.68+.29*j+.14*sin(k*.52),
                   2.87-(.27+.061*j)*sin(k*pi/10)) for k in range(11)],.027+.005*j,c)
    for s in sides:
        for k in range(5):
            box(centre+s*(length*.28+.13*k),0,2.882,.079,1.25,.076,
                rib if k!=4 else oxide)


def run(lights, x, y, z, angle, length, bays, broken=(), grade=0., open_sides=()):
    """Straight portions only. Leave all junctions, cutscene axes and ramps open."""
    step=length/bays
    for i in range(bays):
        u=step*i
        a=angle*pi/180
        frame(x+u*cos(a),y+u*sin(a),z+u*grade,angle)
        # Put every vertex in the same inclined frame, including the brackets
        # and rib feet. The ramp deck is a single plane between the hatches.
        if grade:
            flat=d.world
            d.world=lambda along,across,h: flat(along,across,h+grade*along)
        damaged=i in broken
        spine(step,i,damaged)
        for s in sides:
            if (i,s) not in open_sides:
                rib_section(step*.5,s,damaged or i==0)
                # Staggered conduits below the red wall stripe and the light shelf.
                for v,h,r,c in [(3.47,.42,.067,graphite),(3.65,.53,.053,brass),
                                (3.78,.64,.084,rib),(4.29,2.19,.055,alloy)]:
                    rod((.112,s*v,h),(step-.112,s*v,h),r,c)
                for off in (.103,step-.103):
                    box(off,s*3.66,.227,.18,.629,.515,graphite,.04)
                    box(off,s*4.492,2.103,.146,.609,.189,rib,.024)
                    box(off,s*4.685,1.161,.156,.76,.342,graphite,.027)
                box(step*.5,s*4.402,1.17,step,.28,.29,oxide,.041)
                box(step*.5,s*4.24,1.255,step,.055,.076,seal)
                for j in range(5):
                    box(step*(j+.5)/5,s*4.203,1.277,step*.158,.025,.029,alarm if damaged else cyan)
            for v,w,c in [(1.665,.164,seal),(1.594,.02,alloy),(1.75,.042,brass)]:
                quad(*[d.world(xx,s*v+dv,.012) for xx,dv in
                       ((0,-w/2),(step,-w/2),(step,w/2),(0,w/2))],c,True)
            for j in range(4):
                ux=(j+.5)*step/4
                box(ux,s*1.674,.014,step*.085,.05,.009,
                    gold if damaged or j==0 else ice)
        shine(lights,step*.5,0,2.56,red if damaged else (cold if i%2 else blue),6.1)


def cabinet(x, v, width, floor=.18):
    # Recessed service cabinet with two latches, vents and a replaceable hatch.
    box(x,v-.19,floor,width,.47,2.56,graphite,.094,.039)
    for s in sides:
        box(x+s*(width/2-.066),v+.09,floor+.09,.11,.14,2.36,alloy,.03)
        box(x+s*(width/2-.066),v+.169,floor+.27,.038,.029,.41,ice)
    box(x,v+.061,floor+.095,width-.35,.095,1.63,porcelain,.033,.024)
    box(x,v+.137,floor+1.21,width-.31,.079,.21,oxide,.029)
    box(x,v+.175,floor+.68,.14,.082,.43,graphite,.035)
    box(x,v+.213,floor+.762,.053,.042,.26,brass)
    grate(x,v+.07,floor+1.82,width-.36,.54,7)
    bolts(x,v+.12,floor+.25,width*.29)


def case(x, v, z, w, h):
    box(x,v,z,w,w*.68,h,graphite,.071,.027)
    box(x,v,z+h*.86,w+.028,w*.68+.04,h*.15,alloy,.049,.021)
    for s in sides:
        box(x+s*w*.32,v,z,.064,w*.68+.073,h+.045,oxide,.023)
    box(x,v+w*.343,z+h*.4,w*.37,.064,h*.32,seal,.012)
    for k in range(4):
        d.face(x+(k-1.5)*.039,v+w*.343+.034,z+h*.54,.018,.028,mint if k==0 else gold)


def quilt(x, v, h):
    # Stitch a draped thermal blanket to the mattress, including the end roll.
    fabric=finish('344760',11)
    seam=finish('788896',11)
    def vertex(i,j):
        u=i/24
        t=j/28
        # Start the turn outside the mattress. The corner hangs one fold
        # deep even where the side hem meets the foot of the blanket.
        edge=max(0.,(abs(u-.5)-.44)/.06)
        fall=max(0.,(t-.934)/.066)
        fold=.008*sin(u*32+sin(9*t))+.006*sin(t*21+u*9)
        return d.world(x+1.402*(u-.5),v+1.605*t-.056*fall,
                       h+fold-.126*max(edge,fall)**2+.011*sin(pi*u))
    for j in range(28):
        for i in range(24):
            material=seam if j in (19,21) or i in (0,23) else fabric
            quad(vertex(i,j),vertex(i,j+1),vertex(i+1,j+1),vertex(i+1,j),material,True)


def quarters(lights):
    frame(15.43,15.19,-1.275,180)
    # Retain the two mattress positions and the footlocker interaction.
    for s in sides:
        x=1.91*s
        box(x,1.48,.444,1.265,2.55,.102,bone,.096,.032)
        box(x,.45,.54,1.05,.55,.18,finish('d1c8ae',11),.2,.063,6)
        quilt(x,1.28,.563)
        # Leave the stock wraparound light visible along the entire foot.
        for k in sides:
            post=x+k*.792
            box(post,.19,.14,.153,.36,2.76,alloy,.049,.015)
            box(post,.384,.84,.09,.052,1.38,graphite)
            box(post,.414,.93,.034,.019,1.18,ice)
            rail([(post,.29,2.12),(post,.41,2.42),(post,.61,2.65),
                  (post,.96,2.82),(post,2.57,2.82)],.074,rib)
            rod((post,.87,2.73),(post,2.4,2.73),.028,gold)
        box(x,.147,2.38,1.56,.48,.35,oxide,.081,.025)
        lamp(x,.56,2.365,1.19,gold,.3)
        shine(lights,x,1.,2.19,warm,4.6)
        cabinet(s*3.966,.22,1.87,.011)
        case(s*3.91,.943,.011,1.03,.548)
    # Fold-down flight status screen between the two bunks.
    # The original vertical light projects 0.67 m out of the bulkhead.
    # Seat the monitor over it, just above the sloping control console.
    box(0,.396,.873,1.46,.702,1.949,graphite,.064)
    box(0,.758,.917,1.31,.048,.078,rib,.018)
    display(0,.792,1.48,1.38,1.15)
    for j in range(7):
        box((j-3)*.166,.771,1.167,.113,.095,.107,alarm if j==2 else ice,.018)
    shine(lights,0,1.06,1.56,blue,3.7)
    # A layered ceiling with two separate illuminated bays.
    for j,y in enumerate((2.,5.55,9.4,12.85)):
        box(0,y,2.953,5.91,3.11,.499,alloy,.27,.046)
        box(0,y,2.91,4.55,2.54,.13,graphite,.325,.037,5)
        box(0,y,2.861,3.59,1.93,.14,seal,.29,.042)
        for i in range(12):
            box((i-5.5)*.243,y,2.833,.148,1.53,.107,rib,.051)
        for s in sides:
            lamp(0,y+s*.979,2.778,3.17,ice if j%2 else glass,.288)
            box(s*2.347,y,2.81,.49,2.77,.219,oxide,.081,.023)
        shine(lights,0,y,2.61,cold,6.14)
    for s in sides:
        for i in range(4):
            v=2.68+.215*i
            rod((s*v,.29,2.86),(s*v,14.61,2.86),.092,brass if i==2 else graphite)
        for y in (1.,3.62,5.88,8.07,10.6,13.74):
            box(s*2.97,y,2.7,1.,.18,.47,alloy,.062,.028)
    # Window side. Keep the floor around the locker and the exit uncluttered.
    for y in (4.16,5.72,7.41,10.41,12.09,13.78):
        box(5.19,y,1.19,.36,.129,1.54,graphite,.049)
        box(4.997,y,1.35,.052,.056,1.01,ice)
    # Below the portholes, two banks of recessed filters and a handrail.
    for x,angle,points in [(10.66,90,(19.43,24.02,26.,27.98)),
                           (20.2,-90,(24.02,26.,27.98))]:
        for y in points:
            frame(x,y,-1.275,angle)
            box(0,-.23,.304,1.956,.46,.739,graphite,.109,.027)
            grate(0,.022,.422,1.51,.42,6)
            for s in sides:
                box(.837*s,.074,.411,.097,.135,.539,alloy,.021)
                bolts(.837*s,.147,.877,.012)
            rod((-.971,.14,1.045),(.971,.14,1.045),.053,rib,12)
            box(0,.075,.337,1.392,.051,.032,ice)
    frame(15.43,15.19,-1.275,180)
    for s in sides:
        # Feed the bundle into a ceiling socket above the cabinet.
        box(s*3.746,2.261,2.711,1.316,.342,.693,graphite,.073,.031)
        box(s*3.746,.209,2.282,1.304,.208,.255,rib,.042)
        for j in range(4):
            x=s*(3.26+.324*j)
            rod((x,.24,2.394),(x,1.59,2.394),.092,seal if j%2 else brass)
            rail([(x,1.59,2.394),(x,1.89,2.48),(x,2.234,2.825)],.091,rib)
        box(s*3.94,.493,1.219,1.567,.462,1.137,graphite,.057)
        display(3.94*s,.797,1.602,1.192,.728,1 if s<0 else 2)
        for j in range(3):
            box(s*(3.44+.489*j),.733,1.34,.361,.055,.157,rib,.022)
            for k in range(4):
                box(s*(3.31+.489*j+.083*k),.768,1.392,.056,.026,.052,mint if k==0 else seal)
        # Steel inspection covers along the aisle and flush latches.
        for j in range(3):
            x=s*(1.52+1.62*j)
            # The inner pair are on the sunken deck, the third on the raised lip.
            h=-.043 if j==0 else 0.
            box(x,3.689,h-.004,1.532,.427,.013,graphite,.05)
            for k in range(15):
                box(x+(k-7)*.095,3.689,h+.008,.048,.334,.009,rib)
            box(x,3.883,h+.009,.982,.026,.009,gold if j==0 else ice)
    frame(15.43,30.49,-1.275)
    for s in sides:
        x=s*2.34
        box(x,.018,1.343,2.452,.302,.996,graphite,.057)
        display(x,.256,1.28,2.684,1.107,0 if s<0 else 2)
        box(x,.124,2.468,2.91,.681,.27,oxide,.05,.028)
        lamp(x,.42,2.387,2.17,ice,.22)
        shine(lights,x,.918,1.85,blue,4.81)
    grate(0,.26,1.07,1.08,1.37,12)
    # The existing central divan has two circular backrests.
    for s in sides:
        box(s*2.01,5.44,.062,.88,1.47,.31,graphite,.119,.05)
        box(s*2.01,5.44,.34,.874,1.42,.133,finish('57272e',11),.11,.04)
        box(s*2.01,6.187,.166,.593,.05,.042,gold)
        # Mill the luminous seat ends down to a pair of narrow reading lamps.
        box(s*2.314,6.54,-.043,.906,.112,.44,graphite,.052,.027)
        box(s*2.593,6.54,.361,.339,.128,.623,rib,.052,.022)
        grate(s*2.312,6.611,.103,.615,.234,4)
        for k in range(4):
            box(s*2.593,6.617,.481+.088*k,.212,.018,.039,ice if k!=1 else gold)
        for k in range(4):
            box(s*(.819+.369*k),4.684,.451,.354,.328,.563,finish('552930',11),.081,.054)
        box(s*1.41,5.304,.387,1.597,.84,.119,finish('783938',11),.123,.047)
        rod((s*.63,5.716,.455),(s*2.123,5.716,.455),.018,bone)
    # A small slate left on the inner cushion.
    box(-1.22,5.413,.502,.412,.31,.042,seal,.031,.008)
    box(-1.236,5.417,.545,.348,.254,.006,graphite)
    for j in range(5):
        box(-1.28+.012*j,5.335+.038*j,.552,.211+j*.022,.011,.004,cyan if j else gold)
    drum(0,5.442,2.534,.684,.43,graphite,40)
    drum(0,5.442,2.501,.578,.052,ice,40)
    drum(0,5.442,2.463,.448,.064,alloy,40)
    for i in range(7):
        a=i*tau/7
        drum(.31*cos(a),5.442+.31*sin(a),2.441,.047,.049,glass)
    # The doorway itself is perpendicular to the long axis of the cabin.
    portal(20.698,20.71,-1.275,-90,mint)


def passages(room, lights):
    # Each entry stops short of the transverse door, bend or intersection.
    if room=='02a':
        run(lights,21.67,20.713,-1.275,0,18.61,4,(1,))
    elif room=='03a':
        run(lights,46.575,6.08,-1.275,90,9.41,2,(0,))
        run(lights,46.575,25.93,-1.275,90,5.04,1)
        run(lights,46.575,41.08,-1.275,90,9.21,2,(0,))
        run(lights,51.73,35.96,-1.275,0,8.78,2,(1,))
    elif room=='05a':
        run(lights,29.185,67.54,-1.275,90,7.91,2,(1,))
        run(lights,29.185,76.,-1.275,90,3.08,1,open_sides=((0,1),(0,-1)))
        rotor(lights,29.185,81.747,-1.275)
        for x in (24.2,31.834):
            run(lights,x,81.747,-1.275,0,2.34,1,open_sides=((0,1),(0,-1)))
    elif room=='06b':
        run(lights,29.185,86.736,-1.275,90,18.87,4,(2,),1.235/18.87)
    elif room=='06a':
        run(lights,29.185,106.48,0,90,8.79,2,(1,))
        run(lights,29.185,115.34,0,90,2.84,1,open_sides=((0,-1),))
        rotor(lights,29.185,120.827,0,True)
        run(lights,29.185,123.51,0,90,2.87,1,open_sides=((0,-1),))
        run(lights,29.185,126.43,0,90,8.68,2)
        run(lights,13.28,120.827,0,0,10.77,2,(0,),open_sides=((0,1),(1,1)))
    elif room=='08b':
        run(lights,42.276,99.56,0,90,9.,2,(0,))
    elif room=='08c':
        run(lights,39.56,125.93,0,90,9.07,2)
    elif room=='09':
        run(lights,14.512,86.16,-1.275,90,14.52,3,(0,))
        run(lights,18.36,81.747,-1.275,0,5.84,1,(0,))
    elif room=='10':
        run(lights,43.858,67.61,-1.275,90,8.02,2)
        run(lights,34.17,81.747,-1.275,0,5.85,1)
    elif room=='09a':
        run(lights,48.05,120.125,0,0,10.82,2,(1,))
        # Centre the cross-passage on the level deck, between the wall returns.
        run(lights,62.212,101.09,0,90,13.91,3,(0,))
        run(lights,62.212,81.83,0,90,9.21,2)
        run(lights,67.24,96.06,0,0,4.62,1)
        run(lights,76.885,81.7,0,90,9.34,2,(1,))


def portal(x,y,z,a,tint,short=False):
    """Sweep the trim around the asymmetric-radius hatch, flush to its reveal."""
    frame(x,y,z,a)
    # Half-profile from the shared doorway, from sill to lintel. Use the
    # same vertices on the other side so the light follows the original rim.
    path=[(1.704,0),(2.012,.200),(2.320,.471),(2.525,.803),(2.628,1.17),
          (2.628,1.55),(2.525,1.917),(2.320,2.249),(2.012,2.52),(1.704,2.72)]
    section=[(-.015,-.047,None),(-.015,.048,seal),(.023,.088,rib),
             (.061,.088,alloy),(.072,.071,graphite),(.089,.073,seal),
             (.096,.081,tint),(.133,.081,tint),(.141,.072,seal),
             (.178,.072,graphite),(.202,.052,rib),(.202,-.048,seal)]
    start=4 if short else 0
    for s in sides:
        def pt(i,offset,depth):
            w,h=path[i]
            return d.world(s*(w+offset*(w-1.12)/1.51),depth,h+offset*(h-1.36)/1.51)
        for i in range(start,9):
            for (r,v,_),(rr,vv,col) in zip(section,section[1:]):
                quad(pt(i,r,v),pt(i+1,r,v),pt(i+1,rr,vv),pt(i,rr,vv),col,True)
        for i in (start,6):
            w,h=path[i]
            centre=s*(w+.104)
            box(centre,.052,max(.006,h-.105),.316,.176,.212,graphite,.041,.017)
            bolts(centre,.141,max(.11,h),.081)
    box(0,.026,2.697,3.68,.207,.231,graphite,.059,.016)
    box(0,.131,2.744,3.348,.018,.052,tint)
    lamp(0,.051,2.666,2.31,tint,.22)


def rotor(lights, x, y, z, broken=False):
    """Exhaust impeller below the main plenum at a passage junction."""
    frame(x,y,z)
    drum(0,0,2.9,2.68,.804,seal,56)
    for r,w,h,c in [(2.71,.19,2.79,rib),(2.43,.064,2.81,alarm if broken else ice),
                    (2.28,.115,2.754,graphite),(1.83,.183,2.77,alloy),
                    (1.61,.047,2.786,brass),(.71,.21,2.706,oxide)]:
        band(0,0,h,r,w,3.-h,c)
    for j in range(30):
        a=j*tau/30
        rod((.54*cos(a),.54*sin(a),2.84),(1.64*cos(a+.32),1.64*sin(a+.32),2.84),
            .047,rib,5,.118)
        if j%5:
            band(0,0,2.826,2.12,.13,.092,oxide if broken else rib,4,a,.184)
    drum(0,0,2.694,.56,.256,seal,32)
    drum(0,0,2.68,.27,.025,alarm if broken else glass,32)
    shine(lights,0,0,2.36,red if broken else cold,6.48)
    if broken:
        for j,c in enumerate((seal,brass,rust,graphite,seal)):
            rail([(1.67-.059*i,.78+.081*j-.26*sin(.31*i),
                   2.92-(.42+.021*j)*sin(pi*i/17)) for i in range(18)],.03,c)


def bays(room,lights):
    x,y,z={'04a':(45.216,58.88,-1.275),'08a':(40.918,117.305,0),
           '10a':(78.244,73.18,0),'11a':(80.961,57.035,0)}[room]
    colour={'04a':gold,'08a':alarm,'10a':ice,'11a':cyan}[room]
    frame(x,y,z,90)
    for s in sides:
        for j in range(5):
            u=3.02*(j-2)
            box(u,s*2.63,2.835,2.96,1.12,.75,graphite,.201,.054)
            box(u,s*2.63,2.77,2.63,.873,.23,oxide if j in (1,3) else rib,.149,.038)
            lamp(u,s*2.63,2.699,2.282,colour if (j==2 or room=='08a' and j==4) else glass,.351)
            for k in sides:
                box(u+k*1.12,s*3.53,2.789,.181,1.44,.58,alloy,.051)
            for k in range(7):
                box(u+(k-3)*.33,s*1.24,3.081,.201,.894,.327,graphite,.074)
        for k,c in enumerate((rib,brass,seal,rust)):
            v=s*(3.36+k*.233)
            rod((-7.52,v,2.978),(7.52,v,2.978),.102,c,12)
        for j in range(14):
            u=j-6.5
            v=s*2.74-u*.165
            # Guide strips drift across the offset hatches, clear of the centre island.
            for b,w,c in [(0,.084,graphite),(.064,.021,brass)]:
                quad(*[d.world(u+i,v+b+t-i*.165,.012)
                       for i,t in [(-.5,-w/2),(-.5,w/2),(.5,w/2),(.5,-w/2)]],c,True)
            box(u,v,.014,.149,.034,.007,colour)
    for u in (-5.,0.,5.):
        box(u,0,3.087,4.96,4.11,.857,seal,.18)
        # The centre stations have upright struts on the longitudinal axis.
        # Carry them into a solid socket between separate strips.
        box(u,0,2.928,4.82,1.636,.49,rib,.168,.041)
        for s in sides:
            lamp(u,.512*s,2.866,4.16,ice if u else colour,.372)
        if room!='11a' and u==0:
            box(0,0,2.71,4.53,.422,.323,graphite,.072,.031)
        shine(lights,u,-1.42,2.46,warm if room=='04a' else cold,6.4)
        shine(lights,u,1.42,2.46,red if room=='08a' or u==0 else blue,5.6)
    portal(x+1.36,y-7.643,z,180,colour)
    portal(x-1.36,y+7.643,z,0,ice)
    # Wall equipment sits above the original cases, computer and casualties.
    for s in sides:
        frame(x+s*4.82,y,z,-s*90)
        for j in range(4):
            u=(j-1.5)*3.54
            if s>0 and room=='08a' and u<0:
                continue
            if s>0 and room in ('10a','11a'):
                # Individual window mullions, with an illuminated overhead return.
                box(u,.011,2.55,3.45,.62,.295,graphite,.097,.034)
                lamp(u,.29,2.53,2.671,ice,.283)
                continue
            if room=='04a':
                box(u,-.135,1.39,3.46,1.329,.17,rib,.06,.023)
                box(u,-.34,1.504,3.437,.137,1.196,graphite,.041)
                for k in range(3):
                    case(u+.98*(k-1),.041,1.56,.891,.6+.163*((j+k)%2))
                for k in sides:
                    box(u+k*1.548,.196,1.315,.14,.696,1.428,graphite,.035)
                    box(u+k*1.548,.559,1.74,.084,.044,.44,gold)
                rod((u-1.49,.48,1.732),(u+1.49,.48,1.732),.039,brass)
            elif (j%2==0 or room=='10a') and room!='08a':
                box(u,-.346,1.492,3.15,.76,1.201,graphite,.114,.034)
                display(u,.1,1.54,2.077,1.052,0 if j%2 else 2)
                for k in sides:
                    grate(u+k*1.273,.126,1.53,.394,1.,11)
            else:
                for k in range(9):
                    v=u+.323*(k-4)
                    rod((v,-.109,1.31),(v,-.109,2.831),.137,rib if k%3 else brass,10)
                for h in (1.32,2.331):
                    box(u,.11,h,3.29,.449,.168,oxide,.038)
                    box(u,.339,h+.076,2.75,.021,.038,colour)
            box(u,0,2.625,3.42,1.046,.51,graphite,.113,.047)
            lamp(u,.42,2.561,2.69,gold if room=='04a' else ice,.271)
    if room=='08a':
        portal(46.984,120.13,z,-90,cyan)



def bridge(lights):
    # The projection is centred on the fixed command table, below the ceiling drum.
    for x in (29.18,39.56):
        portal(x,136.046,0,180,ice,short=True)
    frame(34.37,142.19,0)
    for s in sides:
        box(5.16*s,1.59,3.216,7.27,2.613,1.03,graphite,.39,.091)
        for k in range(14):
            box(5.16*s+(k-6.5)*.449,1.59,3.097,.298,2.411,.221,rib,.064)
        for v in (.44,2.79):
            lamp(5.16*s,v,3.04,6.39,glass,.324)
        shine(lights,s*5.,1.7,2.88,cold,7.3)
        for k in range(5):
            v=-2.63+k*.25
            rod((s*2.12,v,3.342),(s*9.58,v,3.342),.106,brass if k==1 else rib,12)
        for k in range(3):
            u=s*(3.56+2.27*k)
            box(u,-2.317,3.092,.26,.436,.96,graphite,.041)
            display(u,-2.03,2.43,2.17,.856,(k+1)%3)
            shine(lights,u,-1.69,2.4,blue if k%2 else warm,4.)
    drum(0,0,3.27,2.688,.91,graphite,64)
    for r,w,h,c in [(2.61,.164,3.07,alloy),(2.48,.074,3.105,ice),
                    (2.29,.134,3.12,oxide),(1.78,.343,2.903,graphite),
                    (1.624,.075,2.87,cyan),(1.18,.11,2.935,brass),(.58,.27,2.79,rib)]:
        band(0,0,h,r,w,3.37-h,c,80)
    for j in range(20):
        a=tau*j/20
        band(0,0,2.977,2.066,.28,.32,seal,6,a,.276)
        band(0,0,2.96,2.069,.136,.023,gold if j%5==0 else ice,6,a,.201)
    shine(lights,0,0,2.61,blue,6.)
    # Latitude rings and intercept tracks follow the sphere rather than billboards.
    for i in range(-5,6):
        band(0,0,1.815+.101*i,(.573**2-(.101*i)**2)**.5,.009,.011,cyan,48)
    for j in range(9):
        a=j*pi/9
        rail([(.574*cos(i*tau/32)*cos(a),.574*cos(i*tau/32)*sin(a),
               1.82+.574*sin(i*tau/32)) for i in range(33)],.006,ice,4)
    for i in range(3):
        phase=i*1.927
        def orbit(a):
            return (.867*cos(a),.867*sin(a),1.78+.31*sin(a*2+phase))
        rail([orbit(k*tau/48) for k in range(49)],.008,ice if i else gold,4)
        u,v,h=orbit(phase)
        drum(u,v,h-.042,.047,.088,alarm)
    for r in (.234,.54,.73):
        band(0,0,1.072,r,.035,.019,cyan)
    # Tapered flight deck. Keep each sightline through the front and side glass.
    frame(34.37,145.18,0,90)
    for s in sides:
        for k,c in enumerate((graphite,rib,brass,graphite,alloy)):
            u=6.51-k*.19
            rod((0,s*u,3.17),(18.87,s*(u-3.74),3.17),.094,c,10)
        for j in range(6):
            u=j*3.08
            v=6.12-.2*u
            rod((u,s*v,2.974),(u+3.,s*(v-.6),2.974),.109,graphite,10)
            rod((u,s*v,2.897),(u+2.87,s*(v-.574),2.897),.058,gold if j==2 else ice)
            box(u,s*v,2.81,.25,1.29,.998,rib,.095,.036)
            rod((u,.71*s,3.448),(u,s*v,3.2),.14,oxide,10)
            rod((u,1.09*s,3.331),(u,(v-.73)*s,3.11),.034,cyan)
        # Keep the deck strip between the command island and the helm.
        for j in range(4,16):
            u=j+.52
            box(u,s*1.69,.007,.967,.087,.008,graphite)
            box(u,s*1.69,.016,.35,.034,.006,gold if j%3 else ice)
    for j in range(4):
        x=2.59+4.56*j
        box(x,0,3.259,4.52,2.42,.981,graphite,.277,.072)
        box(x,0,3.187,4.19,1.76,.121,rib,.156,.032)
        for i in range(15):
            box(x+.239*(i-7),0,3.136,.127,1.24,.087,seal,.047)
        for s in sides:
            lamp(x,s*.93,3.068,3.92,glass,.354)
        shine(lights,x,0,2.861,blue if j%2 else cold,6.2)
    # Fit the displays between the last overhead spars rather than behind them.
    frame(34.37,163.84)
    box(0,-.092,2.896,5.78,.269,.844,graphite,.067)
    for s in sides:
        display(s*1.856,.076,2.951,1.124,.696,2)
    shine(lights,0,1.,2.43,warm,5.4)



def escape(lights):
    """Four umbilical cradles. Only the third leads to the playable pod."""
    portal(82.32,48.531,0,0,ice)
    for j,y in enumerate((34.21,37.667,41.13,44.606)):
        live=j==2
        c=mint if live else alarm
        frame(84.51,y,0,-90)
        # The existing struts slant into the room. Hang each clamp above them.
        box(0,.074,2.537,3.423,.974,.65,graphite,.121,.058)
        box(0,.57,2.597,3.29,.147,.41,oxide,.075,.025)
        lamp(0,.355,2.469,2.67,c,.32)
        for s in sides:
            box(1.446*s,.552,2.396,.272,.341,.609,rib,.061,.039)
            bolts(s*1.446,.728,2.713,.071)
            # Return the light into a shoe on the existing sloping pod strut.
            # Leave the launch control and the gap between cradles exposed.
            rail([(s*1.155,-.183,1.032),(s*1.257,-.201,1.518),
                  (s*1.413,-.176,1.94),(s*1.449,.02,2.269),
                  (s*1.348,.154,2.604)],.083,rib,10)
            rail([(s*1.155,-.103,1.082),(s*1.257,-.121,1.518),
                  (s*1.413,-.096,1.94),(s*1.449,.1,2.269),
                  (s*1.348,.234,2.604)],.028,c,8)
            box(s*1.159,-.26,.938,.232,.358,.176,graphite,.044,.018)
            for k in range(3):
                v=1.55-.119*k
                rail([(s*v,.968,3.037),(s*v,.669,2.679),(s*v,.308,2.713),
                      (s*v,-.22,2.88)],.038,brass if k==0 else seal)
        for k in range(4):
            box((k-1.5)*.409,.654,2.711,.314,.045,.133,c if k<=j else seal,.018)
        shine(lights,0,1.,2.21,[.23,1.24,.92] if live else red,4.47)
        frame(82.32,y,0,90)
        box(0,-.198,2.857,3.43,3.67,.49,graphite,.104,.033)
        for k in range(12):
            box((k-5.5)*.251,-.335,2.785,.14,2.41,.087,rib,.04)
        for s in sides:
            lamp(0,s*1.354-.198,2.71,2.905,c if s==1 else ice,.463)
            for k in range(4):
                u=(k-1.5)*.84
                box(u,s*1.25,.009,.8,.134,.012,seal)
                box(u,s*1.25,.023,.53,.054,.006,c if live else gold)
        if live:
            for v in (-.72,-.06,.6):
                for s in sides:
                    quad(*[d.world(s*du,v+dv,.019)
                           for du,dv in [(0,.11),(.64,-.23),(.64,-.12),(0,.22)]],mint,True)
        shine(lights,0,-1.32,2.583,cold,5.31)
        frame(78.08,y,0,90)
        box(0,0,2.341,3.427,.659,.637,rib,.059,.039)
        lamp(0,.306,2.273,2.43,glass,.295)
        if j!=3:
            box(0,-.36,.745,3.27,1.1,1.684,graphite,.13,.042)
            box(0,.213,.861,1.486,.154,1.232,seal,.049)
            for s in sides:
                grate(s*1.125,.282,1.,.75,1.199,14)
            display(0,.295,1.107,1.395,.919,2 if j!=2 else 0)
            for k in range(10):
                box((k-4.5)*.122,.305,.923,.073,.064,.057,c if k%2 else brass)
    frame(82.32,31.52,0,180)
    for s in sides:
        cabinet(s*2.14,.06,1.517,.008)
    display(0,.24,1.16,2.38,1.232,2)
    shine(lights,0,1.42,1.92,warm,4.49)



def fit_out():
    for module, rooms in [('m01aa','01a 02a 03a 04a 05a 06b 06a 07a 08a 08b 08c 09 10'),
                          ('m01ab','09a 10a 11a 12a')]:
        lights=[]
        for room in rooms.split():
            if room=='01a':
                quarters(lights)
            elif room=='07a':
                bridge(lights)
            elif room=='12a':
                escape(lights)
            elif room in ('04a','08a','10a','11a'):
                bays(room,lights)
            else:
                passages(room, lights)
                for x,y,z,broken in {
                    '03a':[(46.575,20.71,-1.275,False),(46.575,35.96,-1.275,True)],
                    '09a':[(62.21,120.,0,True),(62.21,96.06,0,False),(76.885,96.06,0,True)]
                }.get(room,()):
                    rotor(lights,x,y,z,broken)
            d.save(room,*anchors[module+'_'+room],module)
        rig(module[1:],lights)
