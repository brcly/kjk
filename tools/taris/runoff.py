"""Wet infrastructure and debris in the two Taris sewer levels. Metres, Z up."""
from math import cos, pi, sin, tau
from random import Random

import district as d
from foundry import (
    amber, band, box, cable, cage, cloth, cold, copper, dark, drum, finish,
    frame, glow, ice, metal, nickel, ochre, pipe, piping, quad, red,
    rod, rust, shadow, shine, steel, warm, worn,
)

# Flow codes in the water family, decoded by sewer_water.
pool, east, north, jet, fault = [finish(f'{code:02x}6863', 10) for code in (0,1,2,3,8)]
scum = cloth("465335")
tar = cloth("24241d")
oxide = metal("80472e")
spore = glow("8bb862")


def spill(u,v,h,bottom,r,seed):
    """A lip splits the current into a core, twisting ribbons and spray."""
    rng=Random(seed)
    drum(u,v,h,r*1.36,.22,steel,20)
    drum(u,v,h-.09,r*1.19,.11,rust,20)
    drum(u,v,h-.1,r,.04,shadow,20)
    for j in range(11):
        a=j*tau/11
        size=r*rng.uniform(.047,.29)
        dx,dy=cos(a)*r,sin(a)*r
        k=rng.uniform(.41,.85)
        p=(u+dx*k,v+dy*k,h-.08)
        for m in range(1,6):
            f=m/5
            s=k+.27*f+.13*sin(12*f+j)
            q=(u+dx*s,v+dy*s,h-.08+(bottom-h)*f)
            rod(p,q,size,jet,6,size*(1.-.13*f))
            p=q
        rod((p[0],p[1],bottom-.05),
            (p[0]+dx*.79,p[1]+dy*.79,bottom+r*rng.uniform(.14,.66)),
            r*.17,jet,5,.009)
    for j in range(5):
        band(u,v,bottom+.014,r*(1.22+.31*j),r*.06,.013,jet,16,j*2.31,1.47)


def sump(lamps,x,y,z,tower=False):
    frame(x,y,z)
    if tower:
        # Turbine housing. Pleated copper panels follow the foot of the tower.
        for h,r,c in [(.39,5.91,pipe),(.62,5.97,copper),(2.96,5.4,steel),(3.19,5.43,rust)]:
            band(0,0,h,r,.44,.19,c,72)
        for i in range(32):
            frame(x,y,z,i*11.25)
            rod((0,5.85,.64),(0,5.26,3.2),.147,worn)
            box(0,5.84,.62,.53,.42,.32,steel,0,.045)
            if i%4==0:
                cage(0,5.94,.88,.16,ice)
                shine(lamps,0,6.29,1.29,cold,4.86)
            if i in (6,10,22,26):
                rod((0,5.17,3.29),(0,6.73,3.29),.36,copper,16)
                spill(0,6.65,3.14,-.21,.29,i)
        frame(x,y,z)
        band(0,0,-.184,7.35,1.66,.028,pool,96)
        return
    # The impeller remains exposed above the new circulating basin.
    drum(0,0,-1.55,7.68,.19,pool,96)
    for h,r,col in [(-1.33,2.43,ochre),(-.89,1.84,steel),(-.68,1.41,pipe),
                    (-.43,1.18,rust),(-.24,.96,copper)]:
        drum(0,0,h,r,.23,col,40)
    for j in range(24):
        frame(x,y,z,15*j)
        rod((0,.81,-.19),(.32,2.18,-1.16),.09,steel,6)
        if j%3==1:
            box(0,1.05,-.23,.3,.52,.12,amber)
        if j%6!=3:
            continue
        # Cast-iron discharge elbow, with a walkable gap below it.
        piping(-.97,.97,7.54,3.64,.265,pipe,1)
        rod((0,8.1,3.68),(0,6.32,3.68),.53,pipe,20)
        for v in [6.43,6.68,7.61]:
            rod((0,v,3.68),(0,v+.13,3.68),.66,rust,20)
        for k in range(7):
            def elbow(a):
                return (0,6.33-.64*sin(a),3.04+.64*cos(a))
            rod(elbow(k*pi/14-.042),elbow((k+1)*pi/14+.042),.53,worn,16)
        for u in [-.54,.54]:
            rod((u,6.49,3.78),(u,7.88,4.54),.097,steel)
        spill(0,5.69,2.96,-1.36,.44,j)
        shine(lamps,0,5.74,1.31,[.22,.82,.73],5.14)
        # Inspection screens on alternate upper railing bays.
        for m in [-1,1]:
            box(m*1.1,8.89,4.61,1.59,.35,.72,dark,.06,.043)
            for k in range(9):
                box(m*1.1+(k-4)*.163,9.08,4.69,.062,.084,.49,steel)


def trough(length,v,h,width,mat):
    box(0,v,h-.048,length,width,.05,mat)
    for side in (-1,1):
        box(0,v+side*width*.5,h-.065,length,.062,.092,rust)
    n=max(2,round(length/2.12))
    for j in range(n):
        u=length*((j+.5)/n-.5)
        box(u,v,h+.017,.13,width+.13,.039,steel)
        for s in (-1,1):
            drum(u,v+s*width*.46,h+.049,.033,.021,nickel,6)


def rib(u,h,damaged=False):
    # Sectional liner with a separate crown and exposed screw heads.
    for s in (-1,1):
        v=s*1.77
        box(u,v,h+.03,.29,.21,1.94,worn,0,.033)
        box(u,v,h+.09,.39,.31,.37,dark,0,.043)
        if not damaged or s>0:
            rod((u,v,h+1.87),(u,.78*s,h+2.94),.166,steel,8)
            rod((u,1.64*s,h+1.84),(u,.69*s,h+2.85),.043,copper,8)
        else:
            rod((u,v,h+1.87),(u+.16,1.48*s,h+2.21),.166,oxide)
            cable((u,v,h+1.9),(u-.79,v,h+.46),.38,.027)
        box(u,1.644*s,h+1.46,.155,.075,.37,dark)
        for k in range(3):
            box(u,1.603*s,h+1.49+k*.11,.12,.046,.067,ochre)
        for z in [.21,1.21,1.94]:
            rod((u,v,h+z),(u,1.58*s,h+z),.061,nickel,6)
    box(u,0,h+2.79,.41,1.79,.24,pipe,0,.05)
    box(u,0,h+2.73,.33,.96,.098,dark)
    for k in range(4):
        box(u,(k-1.5)*.206,h+2.71,.22,.174,.049,ice if not damaged else fault)


def vent(lamps,u,v,h):
    box(u,v,h,.73,.53,.29,worn,.08,.04)
    drum(u,v,h+.22,.19,.26,rust)
    drum(u,v,h+.46,.24,.1,steel)
    drum(u,v,h+.54,.15,.037,shadow)
    for j in range(5):
        box(u+(j-2)*.054,v,h+.568,.017,.238,.023,nickel)
    shine(lamps,u,v,h+.77,[.37,.78,.73],3.83)


def gallery(lamps,x,y,z,length,yaw=0,alarm=False):
    frame(x,y,z,yaw)
    for s in (-1,1):
        trough(length,s*1.53,.047,.31,north if yaw else east)
        for j in range(round(length/1.52)):
            u=-length*.5+.79+1.52*j
            box(u,s*1.289,.036,1.37,.089,.024,steel)
            if j%3==0:
                for k in range(4):
                    box(u+.108*k,s*1.289,.063,.063,.085,.016,ochre)
    n=max(2,round(length/6.2)) if length>=7 else 1
    for j in range(n):
        u=(j-(n-1)*.5)*length/n
        # A short bay already has a full-height bracket on either side.
        if length>=7:
            rib(u,0,(alarm and j==0) or (length>20 and j==2))
        if j%2==0:
            shine(lamps,u,.08,2.48,[.27,.69,.71],4.81)
    if y<100: vent(lamps,-1.64,1.53,.068)
    if 205<y<208: vent(lamps,.67,-1.57,.068)


def coil(u,v,h,r,turns):
    for j in range(turns):
        band(u,v,h+.049*j,r+.024*sin(j*4),.053,.047,shadow,23)


def reel(u,v,h,r=.36):
    for offset in [-.3,.25]:
        rod((u+offset,v,h),(u+offset+.05,v,h),r,ochre,20)
        rod((u+offset-.02,v,h),(u+offset+.07,v,h),r*.29,pipe,12)
    for i in range(11):
        a=u-.25+.044*i
        rod((a,v,h),(a+.041,v,h),r*.79,dark,14)


def case(u,v,h,w,col):
    box(u,v,h,1.32*w,w,.69*w,col,.115*w,.051*w,2)
    for k in [-1,1]:
        box(u+k*.43*w,v,h-.012*w,.115*w,1.046*w,.753*w,steel,.026,.014,1)
        box(u+k*.43*w,v+.532*w,h+.39*w,.164*w,.047*w,.18*w,dark)
    for s in [-1,1]:
        box(u,v+s*.511*w,h+.17*w,.53*w,.046*w,.23*w,shadow)
        box(u,v+s*.542*w,h+.34*w,.47*w,.048*w,.059*w,nickel)
    box(u,v,h+.69*w,.52*w,.33*w,.017,ochre)


def trolley(lamps,x,y,z,yaw,broken):
    frame(x,y,z,yaw)
    for s in (-1,1):
        for v in [-.51,.51]:
            if broken and v>0 and s==1:
                continue
            rod((s*.73,v-.08,.235),(s*.73,v+.08,.235),.266,dark,16)
            rod((s*.73,v-.09,.235),(s*.73,v+.09,.235),.149,steel,12)
    box(0,0,.34,2.12,1.19,.24,oxide,.14,.064)
    box(0,0,.54,2.21,1.26,.084,ochre,.09,.024)
    for s in [-1,1]:
        rod((-.89,.53*s,.51),(-1.11,.53*s,1.37),.048,pipe)
    rod((-1.11,-.54,1.37),(-1.11,.54,1.37),.056,steel)
    case(-.47,0,.625,.69,worn)
    reel(.42,.12,.97)
    cage(.86,-.31,.62,.12,fault if broken else amber)
    shine(lamps,.83,.04,1.16,warm,4.53)
    if broken:
        drum(.97,1.24,.009,.24,.141,dark)
        drum(.97,1.24,.147,.14,.021,steel)
        for j in range(3):
            rod((.22+j*.23,.53,.62),(.38+j*.31,1.12,.02),.043,copper)
        coil(-.39,1.19,.02,.45,2)


def rack(lamps,x,y,z,yaw,broken=False):
    frame(x,y,z,yaw)
    for s in [-1,1]:
        box(1.81*s,0,-.23,.24,1.12,3.37,pipe,0,.046)
        for j in range(7):
            box(1.81*s,.56,.31+.34*j,.11,.042,.08,steel)
    box(0,-.46,0,3.62,.14,2.93,dark)
    for i in range(4):
        h=.17+.91*i
        box(0,0,h,3.84,1.09,.105,worn,0,.033)
        box(0,.55,h,3.69,.063,.089,copper)
    for k in range(3):
        case(-1.12+k*1.11,.01,.277,.76,pipe if k%2 else rust)
    for i in range(9):
        h=1.197
        u=(i-4)*.371
        if broken and i>3: continue
        drum(u,0,h,.164,.54,pipe if i%3 else ochre)
        for j in [.06,.45]: drum(u,0,h+j,.176,.047,nickel)
        drum(u,0,h+.523,.091,.14,rust)
    reel(-1.18,.07,2.421,.32)
    coil(-.31,.02,2.106,.36,5)
    if not broken:
        case(.93,0,2.105,.72,worn)
    for h in [1.073,1.98,2.89]:
        box(0,.43,h-.071,2.86,.149,.061,fault if broken else amber)
    shine(lamps,0,.79,1.93,warm,4.84)


def station(lamps,x,y,z,alarm,room):
    # Keep the drops above the doors and the turns into each landing.
    overhead = {
        '02a': {(-1,-1)}, '21a': {(-1,1)},
        '18a': {(-1,-1)}, '19a': {(1,-1)},
        '09a': {(1,-1),(-1,-1),(-1,1)},
    }.get(room, ())
    frame(x,y,z)
    # Replace the empty space below the exhaust hood with a suspended
    # suction head and slotted intake at the bottom of the floor depression.
    for h,r,col in [(2.54,.87,pipe),(2.45,1.,copper),(2.34,.94,dark)]:
        band(0,0,h,r,.14,.16,col,32)
    for j in range(12):
        a=j*tau/12
        rod((cos(a)*1.26,sin(a)*1.26,3.12),(.83*cos(a),.83*sin(a),2.38),.057,steel)
    for s in [-1,1]:
        rod((s*1.41,0,3.26),(s*4.65,0,3.26),.34,worn,16)
        for i in range(4):
            u=s*(1.64+.79*i)
            rod((u,0,3.26),(u+.12*s,0,3.26),.423,copper,12)
        for v in [-1,1]:
            if (s,v) in overhead:
                drum(s*4.64,3.06*v,2.96,.21,.65,pipe)
                drum(s*4.64,3.06*v,2.92,.265,.16,copper)
                continue
            rod((s*4.64,3.06*v,3.52),(s*4.64,3.06*v,-.14),.21,pipe)
            drum(s*4.64,3.06*v,1.09,.29,.36,worn)
            cage(4.64*s,2.79*v,1.26,.14,red if alarm else ice)
    for j in range(10):
        u=.83*cos(tau*j/10)
        v=.83*sin(tau*j/10)
        if j%3==2:
            rod((u,v,2.41),(u*.91,v*.91,-.72),.012+.004*(j%4),jet,5)
    for s in [-1,1]:
        box(1.48*s,0,-.54,.15,2.76,.26,pipe)
        for i in [-1,0,1]:
            box(1.48*s,i*.68,-.28,.17,.29,.039,ochre)
    shine(lamps,0,0,.57,[.19,.69,.59],4.7)


def patch(u,v,z,r,seed):
    # Raised, ragged mats with several nested patches of rotten insulation.
    rng=Random(seed)
    for j in range(23):
        a=j*2.39996
        t=r*rng.uniform(.13,.89)
        x=u+t*cos(a)
        y=v+t*sin(a)*.73
        radius=r*rng.uniform(.086,.36)
        rod((x,y,z-.31),(x+.09,y,z+rng.uniform(.03,.19)),radius,
            rng.choice([scum,tar,oxide,dark]),6,radius*.71)
    for j in range(14):
        a=rng.random()*tau
        x=u+r*.67*cos(a)
        y=v+r*.46*sin(a)
        height=rng.uniform(.15,.57)
        rod((x,y,z-.09),(x+.09,y,z+height),.049,tar,6,.024)
        radius=rng.uniform(.068,.19)
        rod((x+.09,y,z+height-.078),(x+.09,y,z+height),radius*.49,spore,9,radius)
        rod((x+.09,y,z+height),(x+.11,y,z+height+.132),radius*1.16,scum,9,.031)
    for j in range(9):
        a=j*tau/9
        rod((u,v,z+.11),(u+r*cos(a),v+r*sin(a)*.68,z+.035),.049,tar,5,.012)


def nest(lamps):
    # The raiders' loading bay has been torn open along the back wall.
    rack(lamps,236.23,228.82,29.79,0,True)
    trolley(lamps,245.5,228.84,29.84,12,True)
    frame(241.72,229.04,29.79)
    for j in range(9):
        u=(j-4)*.66
        tip=1.1+.51*cos(j*7.8)
        rod((u,0,.02),(u+.46*sin(j*9),.47+.73*sin(j),tip),.11,oxide)
        rod((u,0,4.34),(u+.29*cos(j*5),.31,tip+1.1),.137,pipe)
        if j%3==1:
            cable((u,0,4.13),(u-1.2,1.6,.17),.8,.073)
    for h in [.27,3.74,4.19]:
        box(0,0,h,6.74,.3,.18,rust)
    for i in range(12):
        a=.25*i
        rod((-2.91+.47*i,.05,3.67),(-3.21+.47*i,.47,3.24-.55*sin(a)),.14,tar,6,.025)
    for i,(x,y,h,r) in enumerate([(237.14,227.15,29.72,1.43),(239.24,228.1,29.7,1.83),
                                  (242.54,228.76,29.8,1.83),(247.61,225.48,29.84,1.56),
                                  (236.46,221.12,29.87,1.41),(244.61,219.1,29.85,1.02)]):
        frame(x,y,h)
        patch(0,0,0,r,190+i)
        shine(lamps,0,0,.56,[.49,.67,.23],3.63)
    frame(241.7,223.58,29.53)
    for j in range(14):
        angle=j*tau/14
        u,v=3.48*cos(angle),3.44*sin(angle)
        rod((u,v,4.9),(u*.36,v*.36,3.29),.097,pipe)
        if j%2==0:
            cable((u,v,4.8),(u*1.91,v*1.33,3.91),1.48,.059,shadow)
    for j in range(4):
        rod((-2.74+j*.36,1.21,.13),(-1.93+j*.36,2.92,.33),.074,steel)


def cell(lamps):
    # Broken cage against the south wall. The door, prisoner and dialogue
    # positions are all in the open northern half of the room.
    frame(228.63,180.3,29.78,180)
    for u in [-3.25,.17,3.25]:
        box(u,0,-.16,.24,1.16,4.38,worn,0,.043)
        for h in [.27,2.16,3.34]:
            box(u,.58,h,.39,.23,.24,copper)
        cage(u,.74,2.91,.13,fault)
    for h in [.14,2.63,3.39]:
        box(0,.26,h,7.27,.31,.21,rust,0,.048)
    for j in range(19):
        u=(j-9)*.327
        if 2<=j<=5:
            rod((u,.32,.19),(u-.25,.61,.66+.19*j),.061,steel)
            rod((u,.32,2.62),(u+.19,.44,2.33-.09*j),.061,pipe)
        else:
            rod((u,.32,.14),(u,.32,3.41),.063,steel)
    for i in range(4):
        cable((i*.24-.9,.34,3.64),(i*.35-1.27,1.35,.04),.52,.031)
    case(-2.17,1.24,-.17,.82,pipe)
    coil(1.61,1.24,.02,.43,4)
    shine(lamps,.31,.12,1.42,[1.37,.35,.086],6.21)
    frame(232.86,186.03,29.71,-90)
    for i in [-1,0,1]:
        u=i*1.43
        drum(u,0,-.33,.59,3.74,pipe,18)
        for h in [.27,1.68,2.98]:
            drum(u,0,h,.68,.16,rust,18)
        drum(u,0,3.14,.45,1.24,steel)
        cage(u,.72,1.8,.154,amber)
    shine(lamps,0,1.13,1.7,warm,4.4)


def duct(lamps,x,y,z,length):
    frame(x,y,z,90)
    for s in (-1,1):
        trough(length,s*2.37,-.108,.64,north)
        piping(-length/2,length/2,s*2.65,.74,.19,copper)
        for i in range(5):
            u=(i-2)*length*.19
            box(u,2.67*s,-.23,.3,.41,3.85,worn,0,.069)
            rod((u,2.67*s,2.37),(u,1.36*s,4.08),.24,steel,6)
            box(u,2.42*s,1.12,.35,.22,.64,pipe)
            for j in range(4):
                box(u,2.29*s,1.19+j*.12,.24,.049,.056,ochre)
            if i==2:
                vent(lamps,u,s*2.19,-.11)


def lower_room(room,lamps,x,y,z,alarm):
    station(lamps,x,y,z,alarm,room)
    if room=='02a':
        rack(lamps,286.15,83.92,21.96,0)
        trolley(lamps,287.34,82.49,21.86,-8,False)
        frame(294.95,82.6,21.72)
        case(0,0,0,1.34,pipe)
        case(0,0,.94,.91,ochre)
        case(1.41,0,.11,.69,worn)
        coil(-1.75,.32,0,.53,3)
        vent(lamps,-10.33,-.02,.18)
    elif room=='21a':
        nest(lamps)
    elif room=='19a':
        cell(lamps)
    elif room=='18a':
        rack(lamps,245.95,186.81,29.72,-90)
        frame(237.42,185.67,29.69,90)
        for j in [-1,0,1]:
            u=1.64*j
            drum(u,0,-.24,.64,3.84,worn,20)
            for h in [.18,.93,2.12,3.26]:
                drum(u,0,h,.73,.172,rust,20)
            cage(u,.63,1.41,.19,ice)
            drum(u,0,3.31,.36,2.87,pipe)
        shine(lamps,0,1.11,1.61,cold,5.1)
    elif room=='03a':
        rack(lamps,278.23,65.61,21.72,-90,True)
        frame(x,y,20.98)
        spill(0,0,2.86,0,.65,72)
        shine(lamps,0,0,1.12,cold,4.47)
    else:
        frame(x,y,27.86)
        for s in (-1,1):
            for j in range(8):
                box(-2.69+j*.82,s*4.42,.04,.62,.147,.072,ochre)
        # Solid rear edge between the two branches of the grated catwalk.
        rack(lamps,290.26,155.53,27.99,0)
        vent(lamps,-.92,-.57,.13)


def slope(lamps):
    frame(215.437,342.588,26.893,90)
    # The grating slopes 1:5. Sleeve each cut to keep the headroom constant.
    for j in range(7):
        u = (j-3)*4.3
        rib(u,u*.2,j==1)
    for s in [-1,1]:
        for j in range(10):
            u=(j-4.5)*2.9
            z=.20*u
            for v,r,col in [(1.34,.046,steel),(1.72,.066,copper)]:
                rod((u-1.45,s*v,z-.237),(u+1.45,s*v,z+.343),r,col)
            points = [d.world(u+du,s*v,z+du*.2+.067) for du,v in
                      [(-1.45,1.37),(1.45,1.37),(1.45,1.68),(-1.45,1.68)]]
            quad(*points,north,True)
            box(u,s*1.53,z+.064,.092,.45,.052,dark)
    vent(lamps,1.81,-1.54,.448)
    # A torn hose hangs along the wall above the abandoned tool roll.
    for j in range(4):
        cable((-12.9,1.68,.06+.11*j),(-4.3,1.68,1.4+.07*j),.89+.26*j,.03)


def bypass(lamps):
    # The original blank panels are recessed behind four pairs of bays.
    frame(152.94,390.47,29.9)
    for i in range(4):
        u=(i-2)*10.
        for s in [-1,1]:
            frame(152.94,390.47-s*3.12,29.9)
            box(u,s*2.24,.17,2.67,.24,2.42,dark,0,.06)
            box(u,s*2.08,1.3,2.58,.081,1.11,worn,0,.026)
            for j in range(7):
                box(u,s*2.03,1.39+j*.141,2.14,.17,.064,steel)
            for k in [-1,1]:
                box(u+k*1.21,s*1.95,1.32,.09,.11,1.13,copper)
                for h in [1.46,1.88,2.28]:
                    box(u+k*1.21,s*1.88,h,.076,.071,.09,nickel)
            box(u,s*1.825,2.23,1.86,.22,.13,amber if i<3 else fault)
            shine(lamps,u,s*1.54,1.94,warm,3.8)
    frame(152.94,390.47,29.9)
    for u in [-15,15]:
        for s in [-1,1]:
            box(u,1.74*s,.09,.69,.31,2.36,pipe,0,.046)
            cage(u,1.57*s,1.83,.162,red if u>0 else ice)
        box(u,0,2.61,1.31,3.1,.29,dark,0,.061)
        for i in range(3):
            box(u-.39+.39*i,0,2.58,.15,2.36,.04,ochre)
        shine(lamps,u,0,2.41,warm,5.46)
    vent(lamps,-12.97,1.53,.068)
    vent(lamps,14.13,-1.55,.068)


def hood_room(lamps,area,room,x,y,z):
    if area=='05ab':
        if room in ('12a','15a'):
            # Diagonal walkways. Keep both ladder landings clear.
            angle = -45 if room=='12a' else 45
            frame(x,y,z,angle)
            for s in [-1,1]:
                piping(-4.4,4.4,1.76*s,.87,.129,oxide)
                piping(-4.4,4.4,1.52*s,2.45,.19,pipe)
                for u in [-4.1,-2.61,2.61,4.1]:
                    box(u,1.75*s,.09,.19,.32,2.42,steel,0,.036)
                    cage(u,1.56*s,1.13,.14,fault)
            shine(lamps,3.16,1.29,1.65,warm,4.88)
        elif room=='14b':
            gallery(lamps,215.44,362.65,29.9,8.8,90)
        elif room=='11c':
            gallery(lamps,122.92,390.46,29.9,8.79)
    if room=='10a':
        gallery(lamps,294.26,174.82,27.9,25.2,90)
    if room=='22b':
        gallery(lamps,211.74,223.42,29.9,17.8)
    if room=='07a':
        frame(x,y,z)
        for s in [-1,1]:
            piping(-3.66,3.31,1.79*s,1.09,.164,copper)
            trough(7.1,1.46*s,.04,.42,east)
        coil(-.9,1.16,.081,.39,3)
    # The hoods are fixed to overhead saddles, with a duct clipped to
    # the crowns of the original pipe intersections.
    frame(x,y,z)
    for k in [-1,1]:
        box(0,k*.68,3.21,4.07,.41,.39,steel,0,.053)
        for s in [-1,1]:
            rod((1.79*s,.68*k,3.31),(1.68*s,.68*k,2.41),.083,copper)
            box(1.68*s,.68*k,2.36,.33,.32,.35,dark,0,.036)
            cage(1.68*s,.68*k,2.12,.102,amber)
    for s in [-1,1]:
        for i in range(4):
            h=3.37+i*.17
            rod((s*1.35,-1.01,h),(s*1.35,1.01,h),.074,worn)
    if room in ['11c','14b','06b','09b','05b','03b']:
        for j in range(4):
            frame(x,y,z,90*j)
            box(0,1.54,2.68,.79,.25,.24,oxide,0,.033)
            box(0,1.38,2.69,.61,.12,.098,ice)


def flange(v,h,r,thick,depth,col,steps=40,a=0,arc=tau):
    """Open ring in the vertical plane of the flood door."""
    def edge(t):
        return [d.world(size*cos(t),v+dv,h+size*sin(t)) for size,dv in
                [(r,0),(r,depth),(r-thick,depth),(r-thick,0)]]
    p=edge(a)
    for i in range(steps):
        q=edge(a+(i+1)*arc/steps)
        for j in range(4):
            quad(p[j-1],q[j-1],q[j],p[j],col)
        p=q


def headgate(lamps,x,y,yaw,failed):
    # Intake screens recessed behind twin concentric rims. The grille on
    # the ruptured side has been ripped open below the central crosspiece.
    frame(x,y,23.98,yaw)
    h=5.87
    box(0,-.27,.46,11.06,1.41,11.12,pipe,0,.26)
    rod((0,.29,h),(0,.61,h),4.52,shadow,48)
    for v,r,t,w,c in [(.31,5.15,.73,.71,oxide),(.91,5.27,.21,.29,steel),
                       (.96,4.84,.36,.39,worn),(1.18,4.62,.17,.19,copper),
                       (.75,3.31,.14,.43,steel)]:
        flange(v,h,r,t,w,c)
    for j in range(32):
        a=j*tau/32
        u=4.983*cos(a)
        k=h+4.983*sin(a)
        rod((u,.81,k),(u,1.29,k),.134,nickel,6)
        if j%4!=0 and (not failed or j<17):
            flange(1.32,h,4.78,.09,.07,fault if failed else ice,4,a,.181)
        if j%4==0:
            rod((0,.75,h),(4.51*cos(a),.78,h+4.51*sin(a)),.177,rust,8)
    for j in range(-10,11):
        u=.405*j
        length=(4.51**2-u*u)**.5
        if failed and abs(j)<6:
            rod((u,1.,h+length),(u+.43*cos(11*j),1.79,h-1.3+.8*sin(j)),.091,steel)
            rod((u,1.,h-length),(u+.24,1.49,h-length+.7+.31*cos(j)),.12,worn)
        else:
            rod((u,1.,h-length),(u,1.,h+length),.097,steel)
    rod((0,.67,h),(0,1.41,h),1.08,pipe,24)
    flange(1.39,h,.91,.21,.21,copper,32)
    rod((0,1.29,h),(0,1.64,h),.49,worn,16)
    for s in (-1,1):
        u=5.51*s
        box(u,.52,.13,1.31,2.27,13.8,worn,0,.22)
        drum(u,1.66,-.17,.41,13.41,oxide)
        for k in range(6):
            drum(u,1.66,1.5+k*1.94,.57,.23,steel)
        box(u,2.01,3.72,.96,.44,3.89,shadow,0,.066)
        for k in range(6):
            box(u,2.28,4.+.55*k,.48,.18,.35,amber if failed else ice)
    box(0,1.24,11.77,12.71,2.32,.61,steel,0,.14)
    for j in range(-6,7):
        box(j,2.29,12.22,.102,.12,1.47,oxide)
    for k in [12.97,13.61]:
        rod((-6.4,2.29,k),(6.4,2.29,k),.063,copper)
    shine(lamps,0,2.62,6.16,[1.65,.42,.11] if failed else [.36,1.05,1.27],11.3)
    if failed:
        # The split main feeds the open race below the damaged screen.
        rod((0,1.26,3.19),(0,5.16,3.19),.81,pipe,20)
        for v in [2.11,3.54,4.96]:
            rod((0,v,3.19),(0,v+.21,3.19),.996,copper,20)
        rod((0,5.33,3.25),(0,5.86,2.77),.76,worn,18)
        spill(0,5.88,2.53,.038,.66,27)
        shine(lamps,0,5.61,1.1,cold,6.71)


def winch(lamps,x,y,yaw,fallen):
    # Twin chain falls and a battered clamshell bucket over the outside lane.
    frame(x,y,23.98,yaw)
    box(0,0,11.48,3.54,2.41,1.39,oxide,0,.16)
    for s in (-1,1):
        box(1.32*s,0,11.24,.36,2.41,1.96,ochre,0,.09)
        rod((1.1*s,-1.14,12.3),(1.1*s,1.29,12.3),.47,steel,18)
        for j in range(3):
            rod((.94*s,-.53+.43*j,11.59),(.94*s,-.49+.43*j,11.59),.38,dark,12)
        cage(1.28*s,1.24,11.51,.23,red)
    height=1.24 if fallen else 4.72
    for s in (-1,1):
        x0=.93*s
        stop=height+1.65 if not fallen or s<0 else 7.39
        rod((x0,0,11.56),(x0,0,stop),.071,dark)
        for k in range(int((11.41-stop)/.296)):
            h=11.38-.296*k
            axis=(.115,0) if k%2 else (0,.115)
            for sign in [-1,1]:
                u,v=sign*axis[0],sign*axis[1]
                rod((x0+u,v,h),(x0+u,v,h-.28),.046,steel,5)
                rod((x0+u,v,h-.28),(x0,0,h-.351),.046,rust,5)
        rod((x0,0,height+1.71),(s*1.98,0,height+.02),.16,steel)
        for v in (-.77,.77):
            box(s*1.41,v,height-.32,1.16,.13,.91,oxide,0,.042)
            rod((s*1.86,v,height+.31),(.91*s,v,height-1.04),.21,ochre,6)
            rod((s*1.97,v,height+.41),(s*.81,v,height+1.68),.094,pipe)
        for k in range(6):
            v=(k-2.5)*.274
            rod((s*1.85,v,height+.18),(.89*s,v,height-.94),.176,worn,6)
            rod((s*.89,v,height-.94),(.39*s,v,height-1.21),.14,steel,5,.046)
    box(0,0,height+1.31,2.91,1.47,.61,ochre,0,.12)
    for j in range(7):
        box((j-3)*.35,.77,height+1.47,.22,.09,.24,dark)
    shine(lamps,0,1.08,height+1.76,warm,6.7)


def race(lamps,x,y,yaw,broken):
    # Open channels along the two side walls, beyond the original central
    # grate and the entire footprint of the bait pile.
    frame(x,y,23.998,yaw)
    trough(29.34,0,.024,2.57,east)
    for s in [-1,1]:
        box(0,s*1.41,-.04,29.36,.22,.24,worn,0,.041)
        for j in range(-7,8):
            u=1.96*j
            box(u,s*1.41,.2,1.81,.12,.026,ochre if j%3==1 else steel)
            if j%3==0 and s<0:
                cage(u,s*1.41,.21,.14,amber)
    for j in range(-7,8):
        u=j*1.96
        if (broken and -2<=j<=2) or (not broken and j in [4,5]):
            continue
        rod((u,1.38,.11),(u,1.38,1.09),.062,oxide)
        drum(u,1.38,.16,.135,.26,steel)
        if j<7 and not (broken and j==-3) and not (not broken and j==3):
            for h in [.61,1.05]:
                rod((u,1.38,h),(u+1.96,1.38,h),.052,ochre)
        elif j<7:
            rod((u,1.38,1.05),(u+1.42,1.48,.14),.066,ochre)
    for u in [-12.23,11.31]:
        for j in range(12):
            box(u+.17*j,0,.11,.124,3.11,.09,dark)
        for s in [-1,1]:
            box(u+1.,1.36*s,.16,2.32,.31,.13,steel,0,.035)
        shine(lamps,u,0,.89,cold,5.9)

def portal(lamps,x,y,angle):
    # Tall frame over the main grate, with a second, inset pressure seal.
    frame(x,y,23.77,angle)
    for side in [-1,1]:
        u=side*4.31
        box(u,0,-.2,1.22,2.32,7.42,pipe,0,.21)
        rod((u,0,6.7),(side*2.52,0,9.28),.69,steel,8)
        for k in [-1,1]:
            v=k*1.13
            rod((u,v,-.11),(u,v,6.94),.29,oxide)
            rod((u,v,6.94),(side*2.45,v,9.31),.29,copper)
            for i in range(6):
                drum(u,v,.71+i*1.08,.414,.23,dark,10)
                box(u,v*1.31,.99+i*1.08,.27,.14,.49,ice if i%4 else amber)
        for height in [1.02,4.14]:
            box(u,0,height,1.54,2.91,.33,rust,0,.07)
        shine(lamps,u,2.,4.36,[.23,1.01,1.38],11.4)
    box(0,0,8.79,5.51,2.62,1.21,pipe,0,.19)
    for k in range(12):
        box((k-5.5)*.431,1.37,9.09,.257,.13,.42,amber)
    for i in range(4):
        cable((-3.36,.37*i,8.31),(3.29,.39*i,8.26),.56+.23*i,.077,dark)


def hall(lamps):
    for y,yaw in [(323.68,0),(297.52,180)]:
        for x in [229.2,244.2]:
            headgate(lamps,x,y,yaw,(x>240)==(y<310))
        race(lamps,239.5,y-5.87 if yaw==0 else y+5.87,yaw,yaw==180)
    # The travelling crane is jammed at the north wall. One bucket has
    # fallen off a chain on the opposite side.
    winch(lamps,230,318.95,0,False)
    winch(lamps,250,302.41,180,True)
    portal(lamps,260.84,310.6,-90)
    portal(lamps,211.93,310.6,90)
    # Reinforced edges to the original central grate and recessed side
    # channels. Stop at the seam of the lower bridge across the outflow.
    frame(230.45,310.596,23.8)
    for s in [-1,1]:
        box(0,s*2.45,0,41.86,.22,.071,worn,0,.02)
        for i in range(19):
            u=2.19*(i-9)
            box(u,s*2.43,.071,1.79,.097,.031,oxide if i%3 else ochre)
            for k in [-1,1]:
                drum(u+.81*k,s*2.43,.097,.036,.017,nickel,6)
            if i%2==0:
                box(u,0,.016,.13,4.86,.021,pipe)
                for k in range(3):
                    box(u+.25+.22*k,s*2.18,.017,.124,.27,.012,ochre)
    # Emergency scuppers outside the grating. Keep the western pile untouched.
    frame(241.4,310.596,23.997)
    for s in [-1,1]:
        for j in range(8):
            u=(j-3.5)*3.11
            box(u,s*3.41,0,2.95,.52,.026,dark)
            for k in range(15):
                box(u+.195*(k-7),s*3.41,.027,.081,.49,.041,worn)
            if j%3==0:
                box(u,s*3.81,.006,1.89,.134,.034,ochre)
    frame(259.14,310.596,23.71)
    for s in [-1,1]:
        box(0,s*2.26,-.8,14.38,.24,.77,pipe)
        box(0,s*2.89,-.62,14.31,1.07,.052,east)
        for j in range(7):
            box((j-3)*2.1,s*2.69,-.31,.11,1.41,.117,oxide)
    frame(237,310.6,23.99)
    for s in [-1,1]:
        for h in [12.91,13.67]:
            box(0,s*8.15,h,43,.57,.34,copper,0,.071)
        for j in range(9):
            u=j*4.81-19.2
            drum(u,s*8.17,13.38,.21,14.11,dark,8)
            for k in [-1,1]:
                rod((u,s*8.1,14.89),(u+k*2.46,s*8.1,13.21),.124,steel)
            cage(u,s*8.46,13.41,.21,red)
        for j in range(4):
            u=-13.7+j*8.84
            cable((u,s*8.77,12.83),(u+8.8,s*8.77,12.79),1.35+j*.45,.119,shadow)
    # Frame the far side in cooler light, with raking amber spill at the west.
    shine(lamps,14.77,0,5.36,[.47,1.13,1.54],12.88)
    shine(lamps,5.18,1.21,5.69,[1.12,.98,.83],11.81)
    shine(lamps,9.82,-4.06,5.46,[.36,1.06,1.34],9.87)
    # Damaged loading pallets. Keep the central passage and all interactions open.
    trolley(lamps,217.74,300.28,23.98,-18,True)
    rack(lamps,219.14,296.64,23.97,180,True)
    frame(218.61,299.14,23.97,-7)
    case(-2.66,.81,0,1.19,rust)
    case(-2.47,.79,.846,.77,worn)
    case(1.66,.43,.012,.87,ochre)
    frame(254.6,317.68,23.99,0)
    vent(lamps,0,0,.07)
    for i in range(9):
        a=i*.49
        rod((.31,1.01,.47),(2.13*cos(a),1.1+.97*sin(a),.12),.095,oxide,6)
    frame(263.7,307.22,23.74)
    box(0,0,-.43,2.44,1.97,.57,pipe,0,.086)
    for s in [-1,1]:
        rod((s*.88,.73,.02),(s*.88,-1.74,-.7),.15,steel)
    vent(lamps,0,0,.14)
    # Scraped plates, shorn pipes and a dragged section of chain at the margins.
    for i,(x,y,yaw) in enumerate([(226.63,315.85,-19),(236.72,301.77,16),(253.65,304.11,74),
                                 (214.18,303.51,-43),(247.81,320.56,42)]):
        frame(x,y,23.998,yaw)
        for k in range(3):
            rod((-1.81+.27*k,k*.24,.09),(1.18+k*.35,.23*k,.073),.073,steel if k%2 else oxide,7)
        for j in range(9):
            band(-1.01+.19*j,.67+.23*sin(.5*j),.021+.019*(j%2),.142,.032,.032,pipe,9)
        patch(1.21,.97,0,.72,417+i)
