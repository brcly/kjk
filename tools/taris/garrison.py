"""Measured fittings for both floors of the Taris garrison. Coordinates in metres."""
from math import atan2, cos, degrees, hypot, pi, sin, tau

import district as d
from foundry import (
    band, box, cable, cloth, danger, dark, drum, frame, glow, metal, quad,
    rod, shadow, shine, steel,
)

slate = metal("323c4b")
alloy = metal("69778a")
pearl = metal("b5bec9")
ink = metal("121924")
lacquer = metal("721b25")
wine = cloth("711422")
scarlet = glow("e62d24")
ice = glow("a3dbf7")
ivory = glow("f6e4c8")
aqua = glow("34bdda")
cold = [.31,.61,.98]
warm = [1.,.74,.57]


def glass(u,v,h,w,height,style=0,red=False,scale=.8):
    """Animated data, trace or sector plot. Local positive depth faces out."""
    box(u,v,h,w,.16,height,ink,.03,.03,2)
    box(u,v+.078,h+.055,w-.11,.022,height-.11,
        (-59.-(.32,.67,.95)[style],float(red),scale))
    for s in (-1,1):
        box(u+s*(w/2-.08),v+.095,h+.02,.082,.032,.027,scarlet if red else ice)


def crest(u,v,h,r,bright=False):
    """Six radial fins around a split central diamond, on the face of a standard."""
    def tile(points,mat):
        quad(*[d.world(u+a*r,v,h+b*r) for a,b in points],mat,True)
    col = ivory if bright else pearl
    for i in range(6):
        a = i*pi/3
        c,s = cos(a),sin(a)
        for shape in [[(.51,-.12),(.92,-.27),(.92,.27),(.51,.12)],
                      [(.96,-.29),(1.,-.31),(1.,.31),(.96,.29)]]:
            tile([(x*c-y*s,y*c+x*s) for x,y in shape],col)
    for s in [-1,1]:
        tile([(.042*s,.42),(.41*s,0),(.042*s,-.42),(.14*s,0)],col)


def standard(lamps,x,y,z,yaw,w,h):
    frame(x,y,z,yaw)
    # The pleats converge towards the brackets, with a pointed lower hem.
    def pt(i,t):
        a=i/24
        return d.world(w*(a-.5),.1+.041*cos(10*pi*a)*(.4+.6*t),h*t+(1-t)*abs(a-.5)*w*.41)
    for i in range(24):
        quad(pt(i,0),pt(i+1,0),pt(i+1,1),pt(i,1),ink if i in (1,22) else wine,True)
    crest(0,.15,h*.62,.37*w)
    for s in [-1,1]:
        rod((0,.154,.22),(s*.45*w,.154,.41+.16*w),.026,pearl)
        box(s*w*.42,-.02,h-.23,.19,.48,.42,slate,0,.04)
    box(0,.03,h,w+.34,.53,.17,alloy,0,.035)
    box(0,.26,h-.048,w*.78,.08,.061,ivory)
    shine(lamps,0,.68,h-.5,warm,3.74)


def pilaster(u,v,z,h,w=1.,emitter=scarlet):
    box(u,v,z,w,.54,h,ink,.074,.044)
    box(u,v+.24,z+.15,w*.8,.39,h-.3,slate,.07,.041)
    for s in [-1,1]:
        box(u+s*w*.34,v+.46,z+.17,.05,.073,h-.34,alloy)
    for i in range(3):
        box(u,v+.47,z+.47+(h-.88)*i/3,.099,.046,(h-.88)/3-.087,emitter)
    for t in [z,z+h-.34]:
        box(u,v+.03,t,w+.13,.84,.34,alloy,.054,.05)
        for i in range(3):
            box(u,v+.47,t+.052+i*.092,.59*w,.071,.041,shadow)


def lobby(lamps):
    # Each cladding facet follows the existing counter. Leave its rear entrance open.
    rim=[(-2.43,-9.98),(-2.43,-11.38),(-1.45,-12.43),(.05,-13.02),
         (1.27,-13.02),(2.78,-12.43),(3.71,-11.38),(3.71,-9.98)]
    for i,((x,y),(a,b)) in enumerate(zip(rim,rim[1:])):
        w=hypot(a-x,b-y)
        frame((a+x)/2,(b+y)/2,0,degrees(atan2(b-y,a-x)))
        box(0,0,.044,w+.03,.18,.78,slate,0,.033)
        box(0,.071,.14,w-.14,.068,.52,ink)
        box(0,.094,.69,w,.033,.043,scarlet)
        box(0,0,.798,w+.051,.24,.08,alloy,0,.019)
        box(0,.08,.032,w,.073,.082,steel)
        if i==3:
            crest(0,.11,.406,.228,True)
        else:
            for j in range(9):
                box((j-4)*w*.086,.12,.19,.035,.036,.41,slate)
            if i in [2,4]:
                glass(0,.098,.27,.84,.276,0,i==2)
    for s in [-1,1]:
        frame(.64+s*1.99,-11.13,.861)
        box(0,0,0,.89,.45,.078,slate,.04,.018)
        drum(0,0,.07,.073,.27,steel)
        glass(0,0,.24,1.06,.54,2,s<0)
        box(0,-.099,.31,.78,.08,.33,slate)
        shine(lamps,0,.22,.59,cold,2.16)
        # The entry splays towards the lobby. Keep both side doors free.
        standard(lamps,.675+s*4.51,-4.71,.91,-20*s,2.26,4.94)
        frame(.675+s*5.69,-17.67,0,-124*s)
        for u in [-2.51,2.51]:
            pilaster(u,0,.03,4.39,.68,ice)
        box(0,0,1.,4.61,.26,2.83,slate,0,.04)
        glass(0,.2,1.3,4.22,2.31,2,s<0,.48)
        shine(lamps,0,1.11,2.77,cold,4.18)
    frame(.675,-12.946)
    # A continuous rim ties the hanging lights into the ceiling drum.
    for z,r,w,h,mat in [(3.56,2.89,.42,.12,ink),(3.68,2.91,.16,.09,alloy),
                        (3.51,2.61,.061,.056,ice),(3.49,2.84,.064,.077,scarlet)]:
        band(0,0,z,r,w,h,mat,72)
    for i in range(16):
        a=i*tau/16
        rod((2.87*cos(a),2.87*sin(a),3.68),(4.49*cos(a),4.49*sin(a),3.98),.075,steel)
    shine(lamps,.02,.22,2.92,warm,4.41)


def globe(lamps):
    # Its world centre is also the projection origin in command_glass.
    frame(-58.77,18.03,0,90)
    for z,r,h,mat in [(0,1.61,.13,ink),(.13,1.48,.12,alloy),(.25,1.34,.31,slate),
                       (.55,1.4,.071,ice),(.62,1.45,.092,ink),(.71,1.23,.021,slate)]:
        drum(0,0,z,r,h,mat,48)
    for r,mat in [(1.22,steel),(1.04,aqua),(.83,alloy),(.69,ice),(.48,aqua)]:
        band(0,0,.736,r,.042,.021,mat,64)
    for i in range(20):
        band(0,0,.742,1.153,.081,.015,aqua if i%5==0 else alloy,4,i*pi/10,.18)
    for i in range(24):
        a=i*tau/24
        band(0,0,.27,1.37,.07,.25,slate if i%3 else ice,4,a,.104)
    for z,r in [(2.77,.73),(2.86,1.04),(2.99,1.22)]:
        band(0,0,z,r,.18,.16,slate,48)
        band(0,0,z-.021,r-.081,.041,.03,ice,48)
    def point(i,j):
        a,b=tau*i/60,(j/32-.5)*pi
        return d.world(.866*cos(a)*cos(b),.866*sin(a)*cos(b),1.7+.866*sin(b))
    for i in range(60):
        for j in range(32):
            quad(point(i,j),point(i,j+1),point(i+1,j+1),point(i+1,j),(-59.07,0.,0.),True)
    for j in [-1,1]:
        def orbit(i):
            a=tau*i/84
            return 1.61*cos(a),1.14*sin(a),1.7+j*.59*cos(a+.31)
        for i in range(84):
            rod(orbit(i),orbit(i+1),.011,ice if j>0 else aqua,5)
            if (i+3*j)%21==0:
                x,y,z=orbit(i)
                drum(x,y,z-.052,.057,.104,scarlet if j>0 else ivory)
    shine(lamps,0,1.42,1.53,cold,5.27)
    shine(lamps,0,0,2.62,cold,4.8)


def command(lamps):
    globe(lamps)
    frame(-60.57,18.03,0,90)
    box(0,0,0,5.23,.43,3.01,slate,0,.048)
    for s in [-1,1]:
        glass(1.29*s,.22,.52,2.39,2.23,2,False,.49)
        pilaster(2.58*s,0,0,3.18,.46,ice)
        # Vertical backlit channels carry the raised gallery down to the deck.
        frame(-58.94,18.03+s*5.56,0,90)
        for u in [-1.74,1.74]:
            pilaster(u,0,-.06,3.48,.61,scarlet)
        box(0,-.1,0,3.04,.46,3.41,ink,0,.065)
        glass(0,.21,.57,2.89,1.81,2,True,.51)
        glass(0,.21,2.42,2.89,.81,0,False,.68)
        shine(lamps,0,.92,2.82,danger,4.47)
        frame(-50.5,18.03+s*10.66,0)
        for j in [-1,1]:
            u=j*3.26
            box(u,0,5.34,.45,7.24,.73,slate,0,.077)
            box(u,0,5.29,.19,6.92,.076,ice)
            for v in [-2.88,2.88]:
                drum(u,v,5.81,.086,7.91,alloy)
                box(u,v,5.14,.67,.39,1.,ink,0,.041)
            shine(lamps,u,0,5.01,cold,7.52)
        box(0,-s*3.04,5.46,7.15,.37,.53,slate,0,.057)
        box(0,-s*3.04,5.41,6.24,.16,.09,scarlet)
        standard(lamps,-55.27,18.03+s*16.34,1.62,0 if s>0 else 180,2.93,7.84)
    frame(-50.51,18.03,0)
    for s in [-1,1]:
        for j in range(14):
            box(j*.91-5.96,s*1.63,.013,.72,.054,.009,ice if j%4==1 else steel)
        for i in [-1,1]:
            box(i*2.74,s*4.38,.011,.056,4.64,.012,scarlet)
    # Crown the opening without lowering the sightline to the projection.
    for u in [-2.13,2.13]:
        box(u,0,3.14,.47,5.29,.42,slate,0,.059)
        box(u,0,3.11,.21,4.65,.045,ice)
    for j in range(11):
        box(0,(j-5)*.43,3.24,4.17,.27,.25,ink,0,.035)
        box(0,(j-5)*.43,3.19,1.48,.12,.076,scarlet if j%3==1 else alloy)


def governor(lamps):
    # Deep fluted backdrop behind the raised floor, clear of the centre encounter.
    frame(66.57,10.33,0)
    box(0,0,.01,6.67,.58,8.73,ink,0,.08)
    for s in [-1,1]:
        for i in range(4):
            u=s*(1.81+.4*i)
            box(u,.38,.19,.34,.57,8.36,alloy if i==0 else slate,0,.045)
            box(u,.688,.44,.079,.068,7.59,scarlet if i!=3 else ivory)
        box(2.32*s,.66,.07,1.97,.56,.61,slate,.074,.066)
        glass(2.33*s,.78,.83,1.43,.92,0,True)
        shine(lamps,2.71*s,1.51,3.82,[.85,.16,.11],4.34)
    for j in range(4):
        box(0,.73-.14*j,.06+.15*j,3.28,.68,.17,slate,0,.037)
        box(0,1.08-.14*j,.13+.15*j,3.04,.041,.025,alloy)
    standard(lamps,66.57,9.93,.64,0,3.14,4.61)
    for s in [-1,1]:
        frame(66.57+s*3.97,7.67,0,-58*s)
        for j in [-1,1]:
            pilaster(j*2.29,0,2.87,5.67,.42,ice)
        box(0,0,3.08,4.56,.51,3.87,ink,0,.074)
        glass(0,.28,3.41,3.98,2.37,2,True,.51)
        for j in range(12):
            box((j-5.5)*.33,.29,6.02,.19,.12,.59,alloy)
        shine(lamps,0,1.06,3.27,cold,4.63)
    frame(66.57,4.68)
    for i in range(32):
        a=i*tau/32
        band(0,0,.03,3.72,.26,.013,slate,5,a,.181)
        band(0,0,.045,3.56,.036,.011,ivory if i%4==0 else alloy,5,a,.16)
        rod((3.97*cos(a),3.97*sin(a),5.2),(2.44*cos(a),2.44*sin(a),6.72),.11,slate,6)
    band(0,0,6.61,2.63,.48,.62,ink)
    band(0,0,6.52,2.43,.17,.12,scarlet)
    shine(lamps,0,.76,4.32,[.66,.76,.96],6.66)


def detention(lamps):
    # Each pod keeps its own emitter, energy field and interaction point.
    cells=[(7.05,39.11),(9.72,37.98),(12.34,36.76),(15.02,35.51)]
    for i,(x,y) in enumerate(cells):
        frame(x,y,0,-25)
        for h,r,w,t,mat in [(2.81,1.12,.24,.23,slate),(3.04,1.15,.24,.082,alloy),
                             (3.12,1.09,.14,.16,ink),(3.26,1.08,.16,.064,ice)]:
            band(0,0,h,r,w,t,mat,32)
        for s in [-1,1]:
            box(.72*s,0,3.21,.29,.46,1.63,ink,0,.047)
            box(.72*s,.22,3.46,.092,.046,1.08,aqua)
            rod((s*.76,0,3.48),(s*.46,-.49,4.81),.104,alloy)
        box(0,.41,3.52,1.28,.51,.83,slate,.04,.04)
        glass(0,.7,3.6,1.17,.64,1,i==2)
        for j in range(i+1):
            box((j-i/2)*.17,1.09,2.89,.093,.098,.107,scarlet)
        for j in range(8):
            band(0,0,.013,1.14,.11,.014,ice if i==2 else alloy,5,j*pi/4,.61)
        shine(lamps,0,1.41,3.11,cold,3.78)
    frame(11.02,37.344,0,-25)
    box(0,0,4.66,12.16,1.52,.7,ink,0,.086)
    box(0,.77,4.88,11.84,.12,.103,scarlet)
    for i in range(8):
        u=(i-3.5)*1.46
        box(u,0,5.29,.33,.53,7.98,slate,0,.04)
        box(u,.29,5.61,.069,.062,3.08,ice)
    # The five switches belong to the level. The rail runs above them.
    frame(10.95,29.31,0,180)
    for s in [-1,1]:
        pilaster(s*3.92,0,0,4.73,.64,ice)
    box(0,0,2.54,7.36,.54,1.96,slate,0,.084)
    box(0,.28,2.59,7.01,.11,.089,scarlet)
    for i in range(5):
        glass((i-2)*1.36,.29,2.98,1.29,1.12,1)
    shine(lamps,0,.83,2.63,cold,4.91)
    for i in [-1,1]:
        frame(.67+i*3.07,40.69,0)
        pilaster(0,0,0,7.53,.84)
        rod((0,.26,4.13),(-i*1.51,.26,5.55),.18,alloy)
    frame(.67,40.69,0)
    box(0,0,5.43,5.78,.79,.68,ink,0,.05)
    box(0,.38,5.51,5.33,.096,.096,scarlet)
    shine(lamps,0,.43,4.73,danger,5.72)
    standard(lamps,-6.14,40.12,1.16,25,2.68,5.44)
    frame(-9.52,29.45,0,180)
    for s in [-1,1]:
        pilaster(s*3.26,0,0,5.3,.73,ice)
    box(0,0,0,6.14,.66,4.67,slate,0,.062)
    glass(0,.36,1.1,5.55,2.94,2,True,.47)
    shine(lamps,0,1.21,2.87,cold,4.29)


def stack(lamps,x,y,yaw,h=3.9,red=False):
    """Recessed vertical data cabinet and removable server trays."""
    frame(x,y,0,yaw)
    box(0,0,0,2.67,.64,h,ink,.11,.05,2)
    for s in [-1,1]:
        box(1.22*s,.34,.14,.18,.17,h-.25,alloy,.05,.03,1)
        box(1.22*s,.451,.5,.053,.056,h-.95,scarlet if red else ice)
    for i in range(8):
        z=.19+.224*i
        box(0,.35,z,2.15,.19,.198,slate,0,.022)
        box(0,.452,z+.04,1.37,.029,.106,shadow)
        for s in [-1,1]:
            box(.89*s,.47,z+.056,.18,.042,.056,scarlet if (i+s)%3==1 else pearl)
        for j in range(i%4+1):
            box(-.49+.147*j,.477,z+.077,.072,.039,.04,ice)
    glass(0,.38,2.14,2.1,h-2.48,0,red)
    box(0,.12,h-.17,2.8,1.03,.17,alloy,0,.036)
    shine(lamps,0,.97,2.59,danger if red else cold,3.72)


def charger(lamps,x,y,yaw):
    """Fan-cooled service cabinet with three ceramic insulators."""
    frame(x,y,0,yaw)
    box(0,0,0,3.46,.81,3.44,ink,.091,.057)
    for h in [.08,2.82]:
        box(0,.19,h,3.61,1.33,.49,slate,.081,.062)
        for j in range(10):
            box((j-4.5)*.31,.87,h+.11,.19,.045,.26,shadow)
    for i in [-1,0,1]:
        u=i*.94
        drum(u,.47,.46,.34,2.46,alloy,18)
        for j in range(11):
            drum(u,.47,.64+j*.19,.391,.127,ink,18)
        for h in [.57,2.61]:
            drum(u,.47,h,.409,.094,aqua,18)
        for s in [-1,1]:
            drum(u+s*.26,.83,.47,.041,2.47,pearl,8)
        cable((u,.64,3.27),(1.42,.13,4.37+i*.18),.41,.051)
    box(1.42,0,3.27,.31,.34,1.46,alloy)
    shine(lamps,0,1.18,2.04,cold,4.74)


def medical(lamps):
    # Work directly over the four original bed alcoves, below the low ceiling.
    for i,y in enumerate([6.14,9.51,12.88,15.88]):
        frame(-15.06,y,0,90)
        box(0,0,.66,1.73,.25,1.13,slate,.07,.04)
        glass(0,.16,.92,1.48,.61,1,False,1.)
        box(0,1.18,1.72,1.68,2.58,.13,alloy,.063,.032)
        box(0,1.18,1.68,1.47,2.42,.053,ivory)
        for s in [-1,1]:
            box(s*.66,1.17,.52,.081,2.63,.11,slate,0,.015)
            box(s*.66,1.17,.62,.059,2.28,.043,aqua)
            for v in [.24,2.18]:
                drum(s*.67,v,.57,.038,.29,pearl)
            rod((s*.67,.24,.86),(s*.67,2.18,.86),.036,pearl)
            rod((s*.67,2.18,.86),(s*.67,2.38,.63),.036,pearl)
        box(0,.51,.621,.87,.52,.142,cloth("d0d3ce"),.16,.065)
        box(0,1.61,.591,1.09,1.44,.133,cloth("426980"),.11,.054)
        for v in [1.06,1.15,2.17]:
            box(0,v,.722,.97,.044,.012,cloth("95aebd"))
        box(0,2.47,.19,1.37,.18,.54,slate,.042,.039)
        glass(0,2.59,.29,.84,.36,0)
        if i%2==0:
            shine(lamps,0,1.93,1.49,[.39,.76,.81],3.17)
    # Shallow shelves over the existing counter.
    frame(-4.74,11.49,.65,-90)
    for j in range(2):
        h=j*.53+.08
        box(0,.17,h,4.47,.68,.09,slate,.03,.024)
        for i in range(14):
            u=(i-6.5)*.294
            if (i+j)%5==0:
                continue
            height=.19+.12*(i%3)/2
            drum(u,.17,h+.09,.115,height,pearl)
            drum(u,.17,h+.09+height,.101,.063,aqua if i%3==1 else ink)
            drum(u,.17,h+.14,.116,.074,slate)
    shine(lamps,0,.74,1.12,cold,3.29)
    frame(-9.48,20.39,0)
    for s in [-1,1]:
        box(s*1.45,0,2.21,.14,4.21,.61,slate,0,.049)
        box(s*1.45,0,2.18,.069,3.96,.051,ice)
    shine(lamps,0,.39,2.39,cold,4.48)


def mess(lamps,x,east):
    # Personal mess tins, datapads and cup stacks on the original long table.
    frame(x,12.61,.65,0 if east else 180)
    for j in [-1,0,1]:
        v=j*1.26
        u=.16 if j==0 else -.16
        box(u,v,.004,.62,.47,.039,ink,.056,.011)
        box(u,v,.042,.51,.33,.02,slate,.03,.009)
        for i in range(3):
            box(u,v+.09*(i-1),.063,.33-.078*i,.033,.009,ice if i else scarlet)
        for i in range(1+(j+1)%3):
            drum(-u*1.5,v+.26,.012+i*.114,.082,.152,alloy)
            drum(-u*1.5,v+.26,.161+i*.114,.086,.021,pearl)
    for s in [-1,1]:
        box(0,1.13*s,1.87,1.29,1.87,.22,ink,.11,.041)
        box(0,1.13*s,1.82,.93,1.54,.059,ivory)
        for u in [-.47,.47]:
            drum(u,1.13*s,2.08,.042,4.72,alloy)
    shine(lamps,0,.49,1.63,warm,4.76)
    # End wall cabinets and overhead unit colours.
    stack(lamps,21.32 if east else -19.97,16.29,90 if east else -90,3.57,True)
    standard(lamps,21.55 if east else -20.2,11.54,2.62,90 if east else -90,2.64,3.57)


def flank(lamps,x):
    # Portal frames inside the long side corridors. Leave the side branches open.
    frame(x,0)
    for y in [3.37,6.91,15.48,22.38,25.64]:
        box(0,-y,3.12,6.36,.72,.71,ink,0,.089)
        box(0,-y,3.04,3.58,.23,.094,ice)
        for s in [-1,1]:
            pilaster(s*3.29,-y,.01,3.6,.56,scarlet)
            rod((s*3.17,-y,2.56),(s*2.13,-y,3.48),.16,alloy,6)
        shine(lamps,0,-y,2.83,[.37,.49,.63],4.86)
    for s in [-1,1]:
        box(s*2.57,-14.2,.009,.13,26.67,.014,ink)
        for i in range(17):
            box(s*2.57,-1.68-i*1.55,.022,.043,1.37,.012,scarlet if i%4==2 else alloy)


def gallery(lamps,x,y,yaw,panels):
    """An overhead conduit spine over the straight runs before a corner."""
    frame(x,y,0,yaw)
    for u in [-1.14,-.77,.77,1.14]:
        rod((u,-3.24,3.39),(u,3.24,3.39),.14,alloy,12)
    for v in [-2.37,0,2.37]:
        box(0,v,3.06,5.66,.7,.33,slate,0,.056)
        box(0,v,2.98,3.53,.27,.092,ice)
        for s in [-1,1]:
            rod((s*2.27,v,3.23),(s*3.68,v,2.38),.157,alloy,6)
            box(s*2.32,v,2.94,.4,.79,.51,ink,0,.054)
            box(s*2.32,v,2.91,.23,.61,.06,scarlet)
            drum(s*2.34,v,3.26,.091,5.37,steel)
    if panels:
        for s in [-1,1]:
            box(3.51*s,0,.11,.28,5.32,2.69,slate,0,.059)
            for i in range(9):
                v=(i-4)*.559
                box(3.34*s,v,.42,.11,.45,2.14,ink)
                box(3.27*s,v,.6,.079,.064,1.87,scarlet if i%4==0 else alloy)
    shine(lamps,0,0,2.69,cold,4.18)


def crossing(lamps):
    # Mount signs in the two clear stretches between the side doors.
    for s in [-1,1]:
        x=.67+s*3.65
        for y in [10.52,21.94]:
            frame(x,y,0,-90*s)
            box(0,0,.73,2.58,.34,1.78,slate,0,.042)
            glass(0,.19,1.06,2.18,1.22,2 if y>20 else 0,s>0)
            box(0,.17,.81,1.63,.17,.066,ice)
            shine(lamps,0,.81,2.16,cold,2.73)
    for y in [1.46,17.81,25.83]:
        frame(.67,y)
        box(0,0,2.72,2.68,.32,.54,slate,.057,.044)
        for s in [-1,1]:
            box(1.18*s,0,2.71,.16,.34,.51,scarlet)
            for j in range(5):
                box((j-2)*.39,s*.168,2.91,.24,.068,.089,ice if j<3 else alloy)


def machinery(lamps):
    # Segmented casing up both sides of the arch above the elevator door.
    frame(36.65,-12.17,0,180)
    box(0,0,4.59,6.79,.74,.83,ink,0,.094)
    for i in range(11):
        u=(i-5)*.56
        box(u,.36,4.72,.42,.15,.54,slate,0,.037)
        box(u,.45,4.87,.31,.12,.11,scarlet if i%3 else ice)
    for s in [-1,1]:
        for i in range(2):
            u=s*(3.34+.34*i)
            drum(u,-.15,1.07,.119,3.69,alloy)
            for h in [1.26,2.01,2.84,3.48,4.13]:
                drum(u,-.15,h,.174,.11,ink)
        box(s*3.45,0,.11,1.02,.91,1.17,slate,.13,.063)
    shine(lamps,0,.37,4.34,danger,4.11)


def fittings(lamps,room):
    if room=='05a':
        detention(lamps)
    elif room=='08a':
        medical(lamps)
    elif room in ('08b','09a'):
        east=room=='09a'
        mess(lamps,25.86 if east else -24.51,east)
    elif room=='03a':
        charger(lamps,9.49,-3.14,180)
        stack(lamps,5.94,20.39,90,3.16)
        stack(lamps,18.35,19.21,-90,3.62,True)
        frame(10.65,24.01,0)
        box(0,0,1.71,7.48,.62,3.33,slate,0,.06)
        glass(-1.18,.37,2.09,4.42,2.57,2)
        glass(2.27,.37,2.09,2.21,2.57,0,True)
        shine(lamps,0,1.36,3.07,cold,5.16)
    elif room=='02a':
        stack(lamps,-11.59,-15.22,180,3.52,True)
        standard(lamps,-11.52,-4.93,.83,0,2.38,4.86)
        frame(-17.46,-10.01,0,90)
        box(0,0,1.74,4.78,.31,2.26,slate,0,.062)
        glass(0,.18,1.95,4.31,1.83,2,True,.68)
        shine(lamps,0,.88,2.89,danger,3.87)
    elif room=='06a':
        machinery(lamps)
        charger(lamps,43.14,-6.66,-90)
        stack(lamps,30.14,-5.93,90,4.29,True)
        for s in [-1,1]:
            standard(lamps,36.65+s*3.99,-1.99,1.55,0,2.4,5.28)
            frame(36.65+s*3.24,-12.03,0,180)
            pilaster(0,0,0,5.13,.74,ice)
            rod((0,0,4.52),(s*1.46,0,5.85),.16,alloy)
    elif room=='07a':
        stack(lamps,-27.41,-16.82,-90,3.27)
        stack(lamps,-31.11,-20.36,180,3.27,True)
        charger(lamps,-39.06,-6.33,90)
    elif room in ('06b','07b'):
        flank(lamps,36.66 if room=='06b' else -35.32)
        gallery(lamps,25.4 if room=='06b' else -24.06,31.87,90,True)
    elif room=='10b':
        frame(-22.19,46.42,0)
        for i in range(3):
            u=(i-1)*3.1
            box(u,0,3.56,1.11,6.91,.49,slate,0,.04)
            for s in [-1,1]:
                box(u+s*.34,0,3.51,.099,6.36,.069,ice)
                rod((u,2.05*s,3.76),(u,3.52*s,2.34),.17,alloy,6)
        shine(lamps,0,0,3.46,cold,5.51)
