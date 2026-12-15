"""Abandoned stormwater works outside the Outcast settlement, in metres."""
from math import atan2, cos, degrees, hypot, pi, radians, sin, tau
from random import Random

import district as d
from foundry import (
    band, box, cable, cage, cloth, copper, dark, drum, frame, glow,
    metal, nickel, ochre, pipe, quad, red, rod, rust, save, shadow,
    shine, steel, water, worn,
)

verdigris = metal("354e4e")
chalk = metal("aaa294")
ash = metal("4b4544")
oxide = metal("88392a")
moss = cloth("46492d")
slate = cloth("25252d")
sodium = glow("f49048")
aqua = glow("73c0bc")
heat = glow("f25926")
warm = [1.21, .49, .17]
cool = [.19, .68, .73]


def span(a, b, z):
    """Orient local x along a surveyed span, with the origin at its centre."""
    x, y = b[0]-a[0], b[1]-a[1]
    frame((a[0]+b[0])/2, (a[1]+b[1])/2, z, degrees(atan2(y, x)))
    return hypot(x, y)/2


def feeder(u, v, z, length, r, mat, n):
    """Pipe run with matched gaskets and slightly offset flange pairs."""
    lo, hi = u-length/2, u+length/2
    rod((lo,v,z), (hi,v,z), r, mat, 16)
    for j in range(n):
        t = lo+length*(j+.5)/n
        for offset, width, size, col in [(-.18,.15,1.18,steel), (-.04,.08,1.12,shadow),
                                         (.04,.15,1.18,rust)]:
            x = t+r*offset
            rod((x,v,z), (x+width*r,v,z), r*size, col, 14)


def gallery(lamps, x, y, start, sweep, variant):
    # Keep the catwalk inside the flare of the old pier. Only the outer
    # sectors receive additions, leaving the inhabited faces untouched.
    frame(x,y)
    a = radians(start)
    arc = radians(sweep)
    n = round(sweep/9)
    for h, r, w, depth, mat in [
            (5.35,20.32,.24,.28,pipe), (5.64,20.36,.15,.08,rust),
            (6.46,20.59,.78,.34,verdigris), (6.81,20.38,.69,.14,copper),
            (9.74,20.7,4.72,.29,shadow), (10.04,20.76,4.83,.14,steel),
            (10.35,20.69,.18,.09,rust), (11.29,20.68,.083,.093,steel),
            (11.79,16.46,.87,.49,pipe), (13.55,16.86,.67,.24,copper)]:
        band(0,0,h,r,w,depth,mat,3*n,a,arc)
    for j in range(n+1):
        frame(x,y,0,start+j*sweep/n)
        box(20.62,0,10.17,.115,.106,1.2,steel)
        for s in (-1,1):
            rod((19.43,s*.44,7.12), (20.41,s*.44,9.83), .14, rust, 6)
            rod((16.27,s*.44,9.46), (20.51,s*.44,9.46), .143, dark, 6)
        box(20.62,0,9.49,.42,1.04,.69,worn,0,.064)
        box(20.85,0,9.72,.065,.89,.12,ochre)
        if j%3==variant%3:
            # Three exposed risers of different ages, with ferrules.
            for k,col in enumerate([worn,copper,pipe]):
                r = [.54,.34,.24][k]
                v = [-.82,.25,1.01][k]
                drum(17.19,v,9.16,r,7.78,col,12)
                for h in (10.61,13.46,15.89):
                    drum(17.19,v,h,r*1.18,.22,steel,10)
            if 0<j<n:
                cage(20.63,0,11.34,.13,red)
        if j%5==1:
            for h in (7.13,7.52,7.91):
                box(19.92,0,h,.49,1.83,.18,shadow)
            box(20.45,0,9.18,.63,2.11,.42,dark,0,.061)
            box(20.52,0,9.12,.59,1.91,.1,sodium)
            shine(lamps,21.06,0,8.91,warm,9.1)
            # Recessed marker lamps pick out the base of each pier.
            box(20.54,0,5.38,.51,2.81,.47,dark,0,.03)
            for k in range(5):
                box(20.82,(k-2)*.49,5.51,.061,.41,.17,sodium)
            shine(lamps,21.41,0,5.34,[1.26,.63,.27],7.48)
        if j<n:
            # Broken hazard paint on the apron.
            band(0,0,6.52,20.61,.08,.13,ochre if j%4 else dark,3,0,arc/n*.76)


def trunk(lamps, a, b, z, style):
    # The service bridge takes its weight on the existing two columns.
    half = span(a,b,z)
    n = round(half/2.86)
    for v, h, r, material in [
            (-1.43,.85,.75,pipe), (.0,.89,.46,copper), (1.06,1.03,.39,worn),
            (1.15,.31,.18,rust)]:
        feeder(0,v,h,2*half,r,material,n)
    for s in (-1,1):
        v = s*2.21
        for h in (-.4,1.89):
            box(0,v,h,2*half,.31,.28,dark)
            box(0,v,h+.28,2*half,.39,.071,steel)
        for i in range(n):
            u = half*((2*i+1)/n-1)
            sign = (-1)**i
            rod((u-half/n,v,.86-sign*.98), (u+half/n,v,.86+sign*.98), .18, worn, 6)
    for i in range(n+1):
        u = half*(2*i/n-1)
        box(u,0,-.34,.56,4.96,.44,rust,0,.081)
        for s in [-1,1]:
            box(u,s*2.19,-.32,.33,.41,2.51,steel)
        if i%3==style and i<n:
            box(u,0,-.53,1.09,2.88,.31,shadow,0,.053)
            box(u,0,-.59,.64,2.56,.083,aqua)
            shine(lamps,u,0,-.86,cool,12.9)
        if i%4==1:
            for s in [-1,1]:
                rod((u,s*1.86,1.91),(u,s*2.18,9.7),.134,copper)
    for j in range(3):
        cable((-half,1.34+j*.25,-.22),(half,1.34+j*.25,-.22),
              1.05+style*.43+j*.57,.068+.034*j,shadow if j!=1 else rust,18)


def skyline(lamps):
    # Service tiers follow the exposed arcs of the old load-bearing piers.
    for pier in [
            (260.49,260.89,182,179,1), (307.59,209.46,65,256,2),
            (305.97,114.42,15,167,0), (210.51,210.58,-10,155,1),
            (161.65,260.35,193,165,0), (112.1,213.08,-48,107,2)]:
        gallery(lamps,*pier)
    trunk(lamps,(271.3,248.4),(296.3,221.7),11.73,2)
    trunk(lamps,(308.1,193.8),(307.6,130.1),14.21,0)
    trunk(lamps,(222.4,222.2),(248.6,248.94),13.03,1)
    trunk(lamps,(149.3,248.1),(124.3,225.2),12.31,0)
    # Farther than the retaining walls, silhouettes break up the black gap
    # between the concrete lip and the underside of the next city level.
    random = Random(109)
    for a,b in [((125,271),(335,271)), ((354,251),(354,113)),
                ((243,85),(337,85)), ((108,174),(106,255))]:
        half = span(a,b,0)
        for j in range(round(half/6)):
            u = -half+6+12*j
            r = random.uniform(1.6,4.9)
            h = random.uniform(9.4,19)
            v = -random.uniform(0,9)
            drum(u,v,0,r,h,ash if j%2 else dark,10)
            for k in range(3):
                drum(u,v,h-1-k*.57,r+.21,.22,pipe if k else rust,10)
            for k in range(3):
                height = random.uniform(2.3,7)
                drum(u+k-1,v,h-.05,.36,height,pipe,8)
                if k==0:
                    drum(u-1,v,h+height-.29,.39,.11,red,8)
    save('04aa_04z')


def cladding(x0, x1, r0, r1, lo, hi, mat, steps=12, depth=.063):
    """An open section of a flared drum around the local x axis."""
    def section(a):
        return [d.world(x,r*cos(a),r*sin(a))
                for x,r in [(x0,r0),(x1,r1),(x1,r1-depth),(x0,r0-depth)]]
    p = section(lo)
    quad(*p,mat,True)
    for j in range(steps):
        q = section(lo+(hi-lo)*(j+1)/steps)
        for i in range(4):
            quad(p[i-1],p[i],q[i],q[i-1],mat,True)
        p=q
    quad(*p,mat,True)


def pitched(x,y,z,yaw,angle):
    frame(x,y,z,yaw)
    flat = d.world
    c,s = cos(radians(angle)), sin(radians(angle))
    d.world = lambda u,v,h: flat(u*c+h*s,v,h*c-u*s)


def capsule(lamps):
    # Match the attitude of the existing wreck. Leave its side hatch and
    # the original smoke emitter visible between the broken skin sections.
    pitched(318.04,252.64,3.89,-7,25)
    for x,r,w,mat in [(-2.71,.97,.14,ash),(-2.56,1.06,.115,steel),
                      (-2.15,1.27,.18,pipe),(-1.93,1.32,.065,oxide),
                      (.58,1.68,.12,dark),(.74,1.74,.063,nickel),
                      (2.22,1.59,.238,oxide),(2.45,1.54,.094,copper)]:
        cladding(x,x+w,r,r,0,tau,mat,36,.138)
    for i in range(16):
        a = i*pi/8
        col = [chalk,ash,steel,chalk][i%4]
        if i not in (0,1,2,3,15):
            cladding(-1.87,.57,1.28,1.66,a+.016,a+.38,col,5)
            cladding(-1.79,-1.64,1.32,1.34,a+.02,a+.37,oxide,4)
        if i not in (1,3,6):
            cladding(.87,2.26,1.71,1.54,a+.012,a+.373,col,4)
            cladding(1.82,2.09,1.63,1.6,a+.017,a+.366,oxide,4)
        for x, r in [(-2.08,1.264),(.63,1.694),(2.34,1.563)]:
            rod((x,r*cos(a),r*sin(a)),(x,(r+.051)*cos(a),(r+.051)*sin(a)),.044,nickel,6)
        # Charred rear vent. Recessed hot strips stay behind the slats.
        cladding(-2.84,-2.48,.92,1.03,a+.039,a+.18,pipe,3,.16)
        u,v = .59*cos(a),.59*sin(a)
        rod((-2.79,u,v),(-2.62,u,v),.069,heat if i%3 else dark,8)
    for j in range(4):
        cable((-.96+.13*j,.36,1.47),(-2.19,.98,.65+j*.11),
              .25+j*.08,.029,copper if j%2 else shadow)
    for j in (0,1,2):
        cable((1.03,1.56,.55),(.21,1.38,.21+j*.2),.34+j*.14,.038,shadow)
    shine(lamps,-3.05,.25,.29,[1.18,.28,.059],5.89)
    shine(lamps,.11,2.11,1.75,[.45,.69,.92],6.79)


def pylon(lamps,x,y,z,angle,broken=False):
    # Casings fitted around the existing masonry stumps.
    frame(x,y,z,angle)
    for s in [-1,1]:
        box(s*1.59,0,.03,.55,3.38,4.68,pipe,0,.108)
        box(s*1.62,1.75,.14,.28,.33,3.94,rust,0,.07)
        for j in range(6):
            box(s*1.62,1.96,1.34+j*.42,.28,.088,.113,steel)
        rod((s*1.68,1.44,3.81),(s*2.07,1.44,5.83),.171,steel)
    box(0,0,4.46,4.46,4.07,.636,verdigris,0,.098)
    box(0,0,5.11,4.73,4.31,.21,rust,0,.043)
    box(0,1.93,4.26,2.81,.59,.53,dark,0,.059)
    for i in range(9):
        box((i-4)*.276,2.252,4.37,.198,.16,.23,sodium if i!=2 else shadow)
    for j in range(3):
        height = [1.58,.63,1.13][j] if broken else 2.86
        rod((j-1,0,5.19), (j-1+.16*height,.21,height+5.19), .36, pipe,10)
        rod((j-1+.16*height,.21,height+5.15), (j-1+.16*height,.21,height+5.34), .395, steel,10)
    shine(lamps,0,2.73,4.11,warm,7.9)


def retaining_wall(lamps, x,y, angle, bays):
    # Drainage screens and a row of buttresses below the district silos.
    # One wide, double-height vent per bay with a pipe chase across the top.
    frame(x,y,3.34,angle)
    width = 6.44
    length = bays*width
    for z,r,mat in [(6.23,.44,pipe),(6.93,.16,copper)]:
        feeder(0,.02,z,length,r,mat,bays*2)
    for i in range(bays+1):
        u = i*width-length*.5
        box(u,.19,-.09,.78,1.08,7.53,pipe,0,.12)
        box(u,.18,6.97,1.06,1.31,.32,rust,0,.06)
        rod((u,.84,.13),(u,.68,4.32),.23,copper,8)
        for h in (1.39,1.69,3.46,3.75):
            box(u,.66,h,1.08,.83,.14,steel,0,.049)
        if i==bays:
            break
        u += width*.5
        box(u,0,1.32,5.92,.34,4.57,shadow)
        box(u,.23,1.22,5.82,.52,.24,steel,0,.048)
        for s in (-1,1):
            box(u+s*2.37,.4,1.26,.17,.32,4.5,worn)
            for j in range(3):
                box(u+s*(1.43+j*.27),.27,1.39,.09,.18,4.32,rust)
        for j in range(13):
            box(u,.27,1.52+j*.318,4.64,.25,.13,dark if j%3 else pipe)
        box(u,.39,5.62,5.93,1.21,.29,worn,0,.055)
        for j in range(3):
            cable((u-3.13,.61,5.76),(u+3.13,.53,5.73),
                  .4+.29*j+.36*sin(27*i),.042+.023*j,shadow)
        if i%2==0:
            box(u,.92,5.26,2.34,.46,.42,dark,0,.061)
            for k in range(4):
                box(u+.52*(k-1.5),1.17,5.34,.42,.09,.16,aqua)
            shine(lamps,u,1.63,4.89,[.35,1.05,1.26],7.24)
        else:
            cage(u-2.14,.82,1.49,.17,sodium)
            shine(lamps,u-2.14,1.37,2.03,warm,5.47)


def wreck(lamps):
    retaining_wall(lamps,329.5,245.85,-90,3)
    retaining_wall(lamps,301.52,263.3,0,6)
    capsule(lamps)
    # The old main stops at the ruined tower. Peel back individual plates
    # around the break and expose the corroded tubes inside.
    pylon(lamps,323.24,254.52,3.38,-24,True)
    pylon(lamps,296.95,245.15,3.15,20,True)
    pitched(297.11,245.32,8.88,19,-8)
    cladding(-12,5.37,1.45,1.45,0,tau,pipe,30,.134)
    for i in [-10,-6,-2,2,5]:
        cladding(i,i+.29,1.59,1.59,0,tau,rust,32,.22)
    for j in range(15):
        a = j*tau/15
        if j%4:
            cladding(5.32,6.11+.55*sin(9*j),1.45,1.72,a,a+.39,steel,3)
        y,h = .99*cos(a),.99*sin(a)
        rod((5.31,y,h),(6.5+.82*sin(j*4),y,h),.12,copper if j%2 else dark)
        if j in (1,5,8):
            cable((5.18,y,h),(8.57+j*.34,.27*j,-7.25),1.58,.072,shadow)
    # At the surviving end, the pipe disappears into the retaining wall.
    pitched(324.4,256.1,9.66,53,-10)
    cladding(-1.46,14,1.37,1.53,0,tau,worn,32,.13)
    for i in [-1.39,1,5,9]:
        cladding(i,i+.28,1.69,1.69,0,tau,copper,32,.29)
    for j in range(8):
        t=j*pi/4
        rod((-1.48,1.02*cos(t),1.02*sin(t)),(-1.93,.93*cos(t),.93*sin(t)),.15,steel)
    frame(318,252.1,3.36,-8)
    for i in range(3):
        cable((5,-3,6.06), (1.4,1.38,.08), .69+i*.61, .049, shadow)
    frame(285.87,241.44,3,19)
    for side in (-1,1):
        drum(0,side*1.23,.37,.64,.83,dark)
        drum(0,side*1.23,1.52,.36,2.8,pipe)
        rod((0,side*1.23,1.35),(1.73,side*.8,3.13),.18,rust)
    box(.28,0,2.84,1.93,3.66,.51,worn,.15,.06)
    pitched(297.11,245.32,8.88,19,-8)
    cladding(-12.13,-11.72,1.68,1.68,0,tau,rust,32,.33)
    rod((-12,0,0),(-11.77,0,0),1.48,dark,32)
    # Heights sampled along opposite lips of the impact furrow.
    random = Random(462)
    for i,(x,y,h) in enumerate([
            (308,242,2.43),(309,243,1.98),(310,244,1.53),(311,245,1.16),
            (312,246,1.51),(313,247,1.7),(314,248,1.79),(315,249,2.14),
            (316,250,2.38),(317,251,2.65),(311,242,2.32),(312,243,1.87),
            (313,244,1.54),(314,245,1.35),(315,246,1.36),(316,247,2.21),
            (317,248,2.54),(318,249,2.82)]):
        frame(x,y,h,43)
        scree(random,0,0,0,random.uniform(.36,.77))
        if i%3:
            side = -1 if i<10 else 1
            rod((0,0,-.32),(-.27,side*.36,.53+.3*cos(i*23)),.27,
                [dark,rust][i%2],5,.11)
            rod((-.13,side*.21,.02),(-.23,side*.25,.37),.038,heat,6)
        if i in (4,14,17):
            shine(lamps,0,0,.47,[.93,.236,.068],3.76)
    # Low side light over the survivor, well away from the dialogue mark.
    frame(326.7,238.1,3.35,-34)
    box(0,0,0,.72,.49,.31,dark,0,.06)
    box(0,0,.26,.68,.46,.14,ochre,0,.031)
    drum(0,0,.37,.089,.65,pipe)
    cage(0,0,.95,.17,sodium)
    for s in [-1,1]:
        rod((s*.28,0,.23),(s*.16,0,1.47),.036,steel,6)
    shine(lamps,0,0,1.29,[1.96,.71,.24],7.6)
    frame(321,240,3.36)
    shine(lamps,0,0,2.51,[.98,1.27,1.43],6.93)


def scree(random, x, y, h, size):
    # A chipped slab with uneven corners embedded in the slope.
    col = random.choice([ash, slate, moss, shadow, dark])
    sides = random.randrange(5,9)
    r = size*random.uniform(.44,.89)
    lean = random.uniform(-.27,.27)
    points = []
    for j in range(sides):
        a = j*tau/sides
        u,v = size*cos(a)*random.uniform(.73,1.), r*sin(a)
        dh = size*random.uniform(.21,.51)+lean*u
        points.append((d.world(x+u,y+v,h-size*.64),
                       d.world(x+u,y+v,h+.48*dh),
                       d.world(x+.81*u,y+.81*v,h+dh)))
    for j in range(sides):
        a,b = points[j-1],points[j]
        for k in [0,1]:
            quad(a[k],a[k+1],b[k+1],b[k],col)
        quad(a[2],d.world(x,y,h+.33*size),b[2],b[2],col)


def reeds(random, u, v, s):
    # Wet growth sprouts in seams, in clumps of mixed ages.
    for i in range(13):
        a=random.random()*tau
        radius=random.uniform(.11,.59)*s
        height=random.uniform(.53,1.57)*s
        tint=random.choice([cloth("566148"), cloth("344536"), moss, cloth("703f31")])
        def leaf(t,edge):
            r=radius*(.28+1.72*t*t)
            w=.081*s*edge*(1-t*t)
            x,y=u+r*cos(a)-w*sin(a), v+r*sin(a)+w*cos(a)
            return d.world(x,y,height*(t-.39*t**3)-.087-.019*abs(edge))
        for j in range(4):
            for side in [-1,1]:
                t=j*.25
                quad(leaf(t,0),leaf(t,side),leaf(t+.25,side),leaf(t+.25,0),tint,True)


def fungus(random, x, y, s):
    # Flared, fluted caps with a dim band under the lip.
    a = random.uniform(0,tau)
    h = random.uniform(.4,.84)*s
    r = random.uniform(.16,.36)*s
    u,v = x+h*.21*cos(a), y+h*.21*sin(a)
    rod((x,y,-.12),(u,v,h),r*.29,cloth("756247"),7,r*.14)
    head = random.choice([cloth("9e6534"),cloth("7c4026"),cloth("a48852")])
    gill = glow("689484") if random.random()<.33 else cloth("967e59")
    for i in range(9):
        def row(j):
            theta = tau*j/9
            f = 1+.14*sin(theta*3)
            return [d.world(u+radius*r*cos(theta),v+radius*r*sin(theta),h+r*dh)
                    for radius,dh in [(.0,-.18),(f,-.22),(.91*f,-.07),(.39,.39),(0,.48)]]
        p,q=row(i),row(i+1)
        for k,mat in enumerate([gill,gill,head,head]):
            quad(p[k],p[k+1],q[k+1],q[k],mat)


def bank(x,y,z,angle,length,seed,scale=1):
    # Stay within a narrow strip adjoining rubble or a retaining wall.
    random=Random(seed)
    frame(x,y,z,angle)
    for _ in range(round(length*4)):
        u=random.uniform(-length*.5,length*.5)
        v=random.uniform(-.8,.8)
        scree(random,u,v,0,random.uniform(.083,.48)*scale)
    for j in range(round(length*.82)):
        u=random.uniform(-length*.48,length*.48)
        v=random.uniform(-.68,.68)
        reeds(random,u,v,random.uniform(.48,1.26)*scale)
        if j%2:
            for _ in range(5):
                fungus(random,u+random.uniform(-.6,.6),v+random.uniform(-.6,.6),
                       random.uniform(.51,1.18)*scale)
    for j in range(3):
        cable((-length*.48,-.53+j*.46,.03),(length*.48,.45-j*.39,.04),
              -.11-j*.074,.054 if j!=2 else .078,cloth("564030"),12)


def rotor(lamps,x,y,z,yaw,pitch,r,broken):
    # Neglected air handler. Its damaged outer barrel encloses individual
    # twisted blades, a recessed hub and a broken front grille.
    pitched(x,y,z,yaw,pitch)
    for a,b,w,mat in [(-.53,.49,.98,pipe),(-.53,-.41,1.08,rust),(.34,.44,1.06,steel),
                      (-.58,-.54,1.017,ochre),(-.47,.02,.83,dark)]:
        cladding(a*r,b*r,w*r,w*r,0,tau,mat,36,.12*r)
    rod((-.15*r,0,0),(.31*r,0,0),.84*r,shadow,32)
    for j in range(18):
        angle=j*tau/18
        c,s=cos(angle),sin(angle)
        def point(dx,dr,tangent):
            return d.world(dx*r,r*(c*dr-s*tangent),r*(s*dr+c*tangent))
        if j not in broken:
            cladding(-.37*r,.31*r,1.013*r,1.03*r,angle+.016,angle+.335,
                     worn if j%4 else copper,4,.067*r)
            for k in range(4):
                def blade(t,edge):
                    return point(-.29+.061*t+.054*edge,.19+.632*t,.17*t*t+(.049+.063*t)*edge)
                a=k/4
                quad(blade(a,-1),blade(a,1),blade(a+.25,1),blade(a+.25,-1),
                     steel if j%3 else copper,True)
        if j%3==0 and j not in broken:
            rod((-.52*r,0,0),(-.52*r,.95*r*c,.95*r*s),r*.026,ash,6)
        rod((-.551*r,r*c,r*s),(-.608*r,r*c,r*s),r*.031,nickel,6)
    for dr in [.38,.57,.78]:
        cladding(-.517*r,-.49*r,dr*r,dr*r,.24,5.58,steel,30,.014*r)
    for a,b,size,mat in [(-.55,-.19,.251,pipe),(-.58,-.54,.223,copper),(-.62,-.57,.153,ash)]:
        rod((a*r,0,0),(b*r,0,0),r*size,mat,16)
    for k in range(4):
        y0=(k-1.5)*r*.29
        cable((-.51*r,y0,.58*r),(-.86*r,y0+.31,-r*.69),.15*k,.048,shadow)
    shine(lamps,-.98*r,.33*r,.74*r,[.38,.73,.78],r*2.69)


def spillway(lamps):
    # A fallen fan on the granite ledge faces the village gate.
    rotor(lamps,267.34,219.19,5.93,42,13,2.51,[1,2,6,7,10,14])
    frame(264.39,216.15,3)
    cage(0,0,.36,.18,sodium)
    drum(0,0,0,.24,.37,pipe)
    shine(lamps,0,.31,1.17,[1.98,.74,.24],6.98)
    pylon(lamps,273.68,209.93,3,45,True)
    pylon(lamps,252.67,227.93,3,40)
    half=span((252.67,227.93),(273.68,209.93),9.47)
    # The missing centre section makes a clear break above the failed fan.
    for s,length in [(-1,9.46),(1,5.84)]:
        u=s*(half-length*.5)
        box(u,0,.12,length,2.91,.35,verdigris,0,.051)
        feeder(u,-.83,1.09,length,.59,copper,3)
        for j in range(4):
            at=u+length*(j-1.5)/4
            box(at,0,.02,.18,3.17,.68,steel)
            box(at,1.38,.31,.11,.11,1.19,rust)
        rod((u-length*.5,1.38,1.39),(u+length*.5,1.38,1.39),.073,steel)
        rod((s*half,.0,-1.67),(u,.0,.2),.26,worn,8)
        cage(u,1.38,1.39,.17,sodium)
    for j in range(5):
        cable((-half+.47,1.23-j*.54,.09),(half-.65,1.07-j*.53,.11),
              1.13+j*.45,.089 if j%2 else .056,shadow if j%2 else pipe,20)
    for j in range(4):
        cable((-half+9.27,-.29*j,.18),(-1.96+.32*j,.24*j,-5.23),
              .52+j*.36,.073,shadow if j!=2 else rust,14)
    shine(lamps,-4,.62,-.91,warm,7.65)
    for args in [(264.08,217.24,3,123,5.9,12),(270.23,222.87,3,12,6.46,14),
                 (272.71,212.39,3,27,4.37,71),(252.51,225.31,3,-15,6.71,24),
                 (279.2,224.8,3,52,7.77,26)]:
        bank(*args)


def overflow(lamps):
    # Damaged outfall behind the old gate. Keep enough space on both
    # sides for the patrol and the way back to the lower sewers.
    frame(311.28,161.63,3,94)
    for s in [-1,1]:
        drum(s*1.19,0,-.12,.56,7.12,pipe,14)
        for k in range(5):
            drum(s*1.19,0,1.18*k+.88,.66,.15,rust,14)
    box(0,0,6.91,4.37,3.73,.65,dark,0,.17)
    for h in (7.12,7.38):
        box(0,0,h,4.54,3.91,.13,steel)
    for j in range(8):
        u=(j-3.5)*.43
        box(u,1.88,7.02,.24,.28,.21,aqua)
    shine(lamps,0,2.29,6.7,cool,9.05)
    rotor(lamps,311.84,161.71,6.72,155,9,1.86,[5,11,14])
    bank(312.24,165.51,3,28,6.4,52)
    bank(312.5,156.46,3,-18,4.4,53)
    bank(330.17,148.28,3,67,8.1,54)
    frame(316.49,129.07,3,180)
    for s in [-1,1]:
        box(2.83*s,0,-.14,.39,.83,4.16,steel,0,.066)
        cage(2.83*s,.51,2.24,.18,sodium)
    box(0,0,3.84,6.31,1.21,.61,pipe,0,.07)
    box(0,.63,4.01,4.63,.06,.13,ochre)
    shine(lamps,0,1.17,3.44,warm,6.76)


def lowlands(lamps):
    # Extractor built into the wall, behind the fallen light fixture.
    frame(258.85,126.6,1.45,90)
    box(0,0,0,7.16,1.41,7.36,pipe,0,.19)
    for s in [-1,1]:
        box(3.13*s,.75,.11,.44,.63,7.26,rust,0,.08)
        cage(3.13*s,.94,7.39,.18,sodium)
    box(0,.41,7.26,7.83,2.51,.48,worn,0,.09)
    rotor(lamps,259.44,126.6,5.04,180,0,2.85,[0,2,6,7,11,12])
    bank(266.84,120.31,1.5,-9,6.73,61)
    bank(281.67,107.78,1.5,12,6.56,62)
    bank(260.17,124.28,1.5,87,8.87,63)
    # A split duct with thin streams falling into the sump.
    frame(259.29,119.7,1.5,0)
    feeder(.16,0,5.36,7.19,.92,worn,3)
    for v in [-.92,.92]:
        drum(.29,v,-.03,.28,5.41,pipe)
        rod((.29,v,2.16),(3.11,v*.63,5.1),.14,copper)
        for h in [.05,3.36,4.69]:
            drum(.29,v,h,.44,.27,steel)
    rod((3.81,0,5.34),(3.91,0,4.34),.817,rust,16)
    drum(3.91,0,4.27,.92,.19,steel,18)
    # Uneven streams break outwards where they hit the sump.
    for j in range(17):
        a=j*2.4
        c,s=cos(a),sin(a)
        r=.54+.13*sin(j*14)
        col=water if j%3 else slate
        point=(3.91+(r+.23)*c,(r+.23)*s,.035)
        rod((3.91+r*c,r*s,4.37),point,.029+.018*(j%3),col,6,.022)
        rod(point,(point[0]+.24*c,point[1]+.24*s,.12+.12*sin(j)),.065,water,5,.012)
    for j in range(11):
        band(3.91,0,.009,.94+.34*(j%3),.031,.009,water,12,j*2.4,.47+.39*cos(j))
    shine(lamps,4.39,.31,2.91,cool,6.1)


def west(lamps):
    # Shuttered water collectors on the old foundations.
    for i,(x,y) in enumerate([(168.75,204.75),(158.25,216.75),(168.75,216.75)]):
        frame(x,y,1.5,0)
        box(0,0,3.07,5.02,7.96,.45,pipe,0,.063)
        for j in [-1,1]:
            u=j*1.17
            drum(u,0,3.51,.94,2.64+.54*i,rust if i%2 else worn,14)
            for h in [3.63,4.22,5.81+.54*i]:
                drum(u,0,h,1.03,.121,steel,14)
            for s in [-1,1]:
                box(j*2.38,s*3.52,.06,.45,.64,3.45,dark,0,.068)
        for j in range(13):
            box(0,3.78,.3+j*.19,4.31,.211,.124,steel)
        box(0,3.87,2.88,3.82,.11,.135,sodium)
        shine(lamps,0,4.34,2.61,warm,6.56)
    for x in [161,164,166]:
        bank(x,219.84,1.5,0,3.15,x,.83)
    bank(147.23,195.34,1.5,8,6.6,72)
    bank(137.83,223.49,1.5,45,5.7,73)


def north(lamps):
    pylon(lamps,189.83,237.86,3,-61)
    frame(189.83,237.86,9.43,24)
    feeder(9.63,0,.26,21.56,.58,copper,5)
    feeder(9.63,.87,.41,21.56,.21,worn,5)
    # The far end turns up into the ceiling between two hanging ties.
    for v,h,r,col in [(0,.26,.58,copper),(.87,.41,.21,worn)]:
        bend=1.56
        def elbow(t):
            return (20.41+bend*sin(t),v,h+bend*(1-cos(t)))
        for j in range(8):
            rod(elbow((j-.17)*pi/16),elbow((j+1.17)*pi/16),r,col,16)
        drum(21.97,v,h+bend-.04,r,14,col,16)
        for at in (2.04,2.27,6.42,9.53):
            drum(21.97,v,at,r*1.19,.14,steel,14)
    box(19.13,0,-.74,1.41,2.9,.36,dark,0,.064)
    box(19.13,0,-.79,.78,2.38,.16,aqua)
    shine(lamps,19.13,0,-1.1,cool,9.3)
    for u in (4.13,9.13,14.13,19.13):
        box(u,0,-.5,.42,2.84,.42,steel)
        for s in [-1,1]:
            drum(u,s*1.16,-.38,.082,12.64,pipe)
    for j in range(3):
        cable((0,.03,-.39),(19.13,.12+j*.43,-.46),.75+j*.73,.061)
    bank(190.81,240.65,3,-22,5.29,81)
    bank(184.01,224.76,3,-21,6.83,82)
    bank(232.26,234.4,3,13,5.31,83)
    bank(208.21,246.53,3,-8,7.69,84)
    # Light the sewer access from above without narrowing the opening.
    frame(241.66,256.83,3)
    box(0,0,3.68,5.42,.86,.45,worn,0,.081)
    box(0,.26,3.58,2.31,.21,.14,aqua)
    for s in [-1,1]:
        box(2.22*s,0,0,.31,.36,3.8,rust)
        box(2.22*s,.21,.56,.16,.054,1.44,ochre)
    shine(lamps,0,.74,3.26,cool,6.3)


def passage(lamps):
    bank(263.7,184.35,3,-47,5.43,94,1.28)
    bank(285.73,202.74,3,-64,8.71,95,1.15)
    bank(278.27,167.42,3,118,8.32,96,1.18)
    bank(300.17,188.73,3,-11,7.11,97)
    # Drainage flutes down the east face of the gate pier.
    for j in range(5):
        frame(257.25,162.41,0,58+j*9)
        drum(0,20.45,2.67,.66,.81,dark)
        rod((0,20.45,3.16),(0,20.45,7.25),.32,pipe)
        rod((0,20.45,7.25),(0,16,10.97),.32,copper)
        for h in [3.81,5.81,6.88]:
            drum(0,20.45,h,.42,.23,rust)
        if j in (1,4):
            cage(0,20.51,7.22,.21,sodium)
            shine(lamps,0,21.2,6.94,warm,5.83)


def fit_out(lamps):
    skyline(lamps)
    for room,build in [('04f',wreck),('04c',spillway),('04e',north),('04l',overflow),
                       ('04p',passage),('04j',west),('04n',lowlands)]:
        build(lamps)
        save('04aa_'+room)
