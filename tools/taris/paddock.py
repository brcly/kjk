"""Swoop workshop fittings and the two teams' quarters. Metres, Z up."""
from math import cos, sin, tau
from random import Random

import district as d
from foundry import (
    amber, band, box, cable, cage, cloth, copper, dark, drum, frame, glow,
    metal, nickel, ochre, pipe, piping, quad, rod, rust, shadow, shine, steel,
    white, worn,
)

oxide = metal("7a3627")
ivory = metal("bdad81")
graphite = metal("343536")
paint = metal("a42e1e")
blue = metal("254f68")
jade = metal("3c726e")
signal = glow("e77c37")
arc = glow("8adeef")
short = glow("f52817")
blue_light = [.29,.76,.96]
work_light = [1.21,.72,.37]
alarm = [1.11,.27,.11]


def monitor(u,v,h,w,l,warm=True):
    """The last finish family carries the scan bars in pit_instrument."""
    case = (-59.94, float(warm), 0.)
    box(u,v,h,w,.25,l,graphite,.041,.05,2)
    box(u,v+.128,h+.08,w-.14,.028,l-.16,case)
    for s in (-1,1):
        box(u+s*(w*.5-.12),v+.137,h+.04,.089,.064,.034,signal if warm else arc)


def crest(u,v,h,size,team=False):
    """Brushed wing or broken claw on a painted panel. Front is +v."""
    col = ivory if team else ochre
    def mark(points, mat):
        q = [d.world(u+x*size,v,h+z*size) for x,z in points]
        quad(*q,mat,True)
    if team:
        for s in [-1,1]:
            for j in range(3):
                x = .84-.17*j
                y = .46-.24*j
                mark([(.06*s,y-.27),(x*s,y),((x-.12)*s,y-.19),(.06*s,y-.42)],col)
        mark([(0,.59),(.14,.31),(0,.22),(-.14,.31)],arc)
    else:
        rng=Random(74)
        for j in range(3):
            x = (j-1)*.38
            z = .6-abs(j-1)*.14
            mark([(x-.33,-z),(x+.04,z-.04),(x+.32,z+.1),(x-.21,-z+.15)],col)
            for i in range(6):
                a=x+rng.uniform(-.24,.22)
                b=rng.uniform(-z,z)
                box(u+size*a,v+.008,h+b*size,.024*size,.012,.06*size,col)
        mark([(-.78,.13),(.55,-.19),(.75,-.32),(-.42,-.06)],paint)


def sign(lamps,x,y,z,yaw,team=False,size=1.):
    frame(x,y,z,yaw)
    box(0,0,0,2.14*size,.154,1.83*size,blue if team else oxide,.07,.031)
    box(0,.08,.094*size,1.95*size,.044,1.63*size,graphite)
    crest(0,.109,.93*size,size,team)
    for s in [-1,1]:
        for h in [.15,1.67]:
            rod((.91*size*s,.103,h*size),(.91*size*s,.143,h*size),.04,steel,6)
    box(0,.17,size*1.84,2.21*size,.49,.14,steel,0,.026)
    box(0,.27,size*1.84-.04,1.39*size,.11,.047,arc if team else amber)
    shine(lamps,0,.67,1.72*size,blue_light if team else work_light,3.9*size)


def housing(x,y,z,yaw,r,depth,lit=False):
    """Flanged drive, open end facing the viewer. Only the inset spins."""
    frame(x,y,z,yaw)
    def lathe(a,b,radius,mat,n=32):
        rod((0,a,0),(0,b,0),radius,mat,n)
    lathe(-depth,-.17*r,.86*r,graphite)
    for t,w,k,mat in [
            (0,.16,.94,worn),(.19,.044,.94,nickel),(.27,.23,.93,oxide),
            (.51,.06,.97,steel),(.62,.14,.92,pipe),(.8,.13,1.,dark)]:
        lathe(-depth+t*depth,-depth+(t+w)*depth,r*k,mat)
    for i in range(7):
        start=-depth*(.43+.032*i)
        lathe(start,start+.041*r,.953*r,dark)
    lathe(-.28*r,0,1.067*r,steel)
    lathe(-.036*r,.041*r,1.019*r,oxide)
    lathe(.041*r,.076*r,.948*r,nickel)
    lathe(.076*r,.095*r,.914*r,shadow)
    # Radius and the centre in the plane of rotation, decoded in odyssey.
    centre=x if yaw%180==0 else y
    lathe(.095*r,.102*r,.87*r,(-59.-.435*r,centre/256,z/16),48)
    lathe(.102*r,.19*r,.32*r,steel)
    lathe(.19*r,.24*r,.224*r,dark)
    lathe(.24*r,.265*r,.123*r,arc if lit else amber)
    for i in range(24):
        a=tau*i/24
        u,h=r*cos(a),r*sin(a)
        rod((u*.978,0,h*.978),(u*.978,.09*r,h*.978),.039*r,nickel,6)
        if i%4==0:
            rod((u*.27,.125*r,h*.27),(u*.92,.122*r,h*.92),.035*r,graphite,6)
        if i%2==0:
            rod((u*.84,-depth,h*.84),(u*.95,-.22*r,h*.95),.059*r,copper if i%3 else steel)
            rod((u*.95,-.35*r,h*.95),(u*1.11,-.38*r,h*1.11),.086*r,pipe)
    for s in (-1,1):
        cable((.81*s*r,-.46*r,-.55*r),(.64*s*r,-depth+.11,-.39*r),.86*r,.058*r)
        cable((.83*s*r,-.69*r,-.42*r),(.73*s*r,-depth+.22,-.26*r),.73*r,.039*r,copper)


def hoisted(lamps,x,y,yaw):
    housing(x,y,8.36,yaw,1.15,3.56)
    for v in [-2.87,-.57]:
        box(0,v,-1.28,3.24,.31,.23,dark,0,.04)
        for s in [-1,1]:
            rod((s*1.38,v,-1.09),(s*.94,v,1.65),.096,ochre)
            drum(s*.94,v,1.65,.048,1.74,steel)
            box(s*1.36,v,-1.3,.32,.39,.32,ochre,0,.03)
        box(0,v,1.59,2.52,.48,.25,oxide,0,.041)
        box(0,v,3.18,2.68,.74,.57,graphite,0,.06)
        box(0,v,3.08,2.1,.25,.104,white)
    shine(lamps,0,.86,-.24,work_light,6.33)


def spool(u,v,h,r=.36):
    for y,rad,mat in [(-.24,r,ochre),(.24,r,ochre),(0,.31*r,pipe)]:
        span = .046 if y else .66
        rod((u,v+y-span*.5,h),(u,v+y+span*.5,h),rad,mat,18)
    for j in range(8):
        y=v-.217+j*.054
        rod((u,y,h),(u,y+.046,h),r*.81,copper,16)


def case(u,v,h,w,mat):
    box(u,v,h,w,.68*w,.61*w,mat,.07,.032,1)
    box(u,v,h+.56*w,w+.05,.71*w,.08*w,steel,.04,.032,1)
    for s in [-1,1]:
        box(u+.33*w*s,v,h+.04,.07*w,.716*w,.577*w,dark)
        box(u+.33*w*s,v+.37*w,h+.36*w,.11*w,.05,.08,nickel)
    box(u,v+.35*w,h+.29*w,.24*w,.032,.078,ivory)


def bench(lamps,x,y,z,yaw,style=0):
    """A recessed parts counter with hanging drivers, loose rotors and cables."""
    frame(x,y,z,yaw)
    box(0,0,.03,3.77,1.03,.88,worn,.051,.042)
    box(0,0,.91,3.94,1.22,.14,steel,.07,.038)
    box(0,-.46,1.01,3.91,.18,1.82,dark,.05,.024)
    for s in [-1,1]:
        box(s*1.87,-.36,.12,.15,.42,2.84,blue if style else oxide)
        for h in [.12,.38,.64]:
            box(s*.79,.53,h,1.36,.084,.212,steel)
            box(s*.79,.59,h+.08,.38,.089,.049,shadow)
    for j in range(10):
        u=.27*j-1.12
        h=1.63+.15*cos(j*2.)
        rod((u,-.31,h),(u,-.31,2.34),.03,nickel,6)
        rod((u,-.31,h),(u,-.31,h+.26),.062,oxide if j%2 else steel)
        rod((u,-.385,2.34),(u,-.22,2.34),.075,copper)
    box(0,-.06,2.76,4.03,1.09,.164,dark,.101,.022)
    box(0,.27,2.705,3.42,.17,.071,white if style else amber)
    for v in [-.19,.19]:
        for i in range(4):
            u=.34*i+.31
            h=.15+.17*sin(i+v)**2
            drum(u,v,1.05,.13,h,pipe,14)
            drum(u,v,1.05+h,.118,.046,nickel)
            drum(u,v,1.09+h,.071,.07,copper)
    spool(-1.16,.13,1.42)
    for i in range(3):
        band(-.29,.24,1.06+.036*i,.22,.039,.029,graphite,16)
    cage(1.62,.23,1.05,.137,arc if style else signal)
    shine(lamps,0,.64,2.41,[.91,1.,1.04] if style else work_light,5.2)


def repair(lamps):
    """The weld at the tip of the arm coincides with the arc in pit_air."""
    housing(82.23,90.62,5.85,0,1.02,1.83,True)
    frame(82.23,90.45,3.75)
    box(.87,-.79,0,6.23,2.63,.32,dark,.18,.06)
    box(.87,-.79,.32,6.09,2.52,.097,steel,.17,.031)
    for s in [-1,1]:
        u=s*1.62
        box(u,-1.79,.31,.49,.68,4.35,oxide,.081,.056)
        box(u,-1.42,.76,.31,.13,2.61,graphite)
        box(u,-1.34,.89,.086,.08,2.34,amber)
        rod((u,-1.31,3.06),(s*.79,-1.29,4.62),.16,steel)
        for v in [-1.72,-.23]:
            box(.68*s,v,.41,.37,.36,.94,ochre,0,.074)
            drum(.68*s,v,1.30,.123,.39,nickel)
            box(.68*s,v,1.49,.49,.53,.21,dark,0,.04)
        for j in range(5):
            box(s*(.28+j*.24),.531,.074,.12,.027,.167,ochre)
    box(0,-1.74,4.5,4.12,.79,.37,pipe,0,.068)
    for i in range(4):
        drum(3.22,-.35,.41+i*.18,.51-.06*i,.184,[steel,graphite,ochre,pipe][i],24)
    joints=[(3.22,-.35,1.1),(3.4,-.35,2.86),(2.26,.16,3.37),(1.59,.25,2.43)]
    for j,(x,y,z) in enumerate(joints):
        if j:
            a=joints[j-1]
            rod(a,(x,y,z),.246-j*.036,ochre,8)
            rod((a[0],a[1]+.172,a[2]),(x,y+.172,z),.049,nickel)
            cable((a[0],a[1]-.19,a[2]),(x,y-.16,z),.41,.049)
        for r,w,mat in [(.34,.26,graphite),(.24,.29,steel),(.16,.31,oxide),(.077,.32,nickel)]:
            rod((x,y-w,z),(x,y+w,z),r*(1-.1*j),mat,14)
    rod(joints[-1],(1.23,.08,2.23),.13,copper,12,.089)
    rod((1.23,.08,2.23),(1.02,0,2.1),.072,nickel,12,.02)
    drum(1.02,0,2.075,.034,.058,arc)
    shine(lamps,1.04,.22,2.13,[.36,.76,1.36],3.07)
    for s in [-1,1]:
        u=s*5.55
        box(u,-1.73,3.53,6.3,.36,2.23,oxide,0,.06)
        if s<0:
            monitor(u,-1.46,3.67,5.96,1.95)
        else:
            monitor(u-1.21,-1.46,3.67,3.42,1.95,False)
            for j in range(8):
                box(u+1.78,-1.43,3.79+.21*j,1.98,.31,.125,pipe,0,.029)
            box(u+2.87,-1.44,3.73,.11,.27,1.84,short)
        for j in range(3):
            cable((u-2.84,-1.52,3.6),(u+1.97,-1.61,3.6),.26+.17*j,.047,pipe)
        piping(1.92*s,8.54*s,-1.62,6.13,.17,worn)
    sign(lamps,82.23,91.62,8.29,0,size=1.8)


def rings(x,y,z,r,mat):
    band(x,y,z,r,.06,.016,steel,80)
    for j in range(12):
        band(x,y,z+.002,r-.14,.087,.017,mat,6,j*tau/12,.41)


def garage(lamps):
    repair(lamps)
    for x in [76.5,88.8]:
        bench(lamps,x,92.,3.73,0)
    for x,yaw in [(71.1,90),(93.35,-90)]:
        hoisted(lamps,x,81.9,yaw)
    # Stanchions and hose reels outside the two ends of the service grate.
    for x,yaw in [(72.05,90),(90.36,-90)]:
        frame(x,85.87,3.75,yaw)
        box(0,0,0,1.47,1.07,.26,steel,.12,.05)
        box(0,0,.26,1.18,.81,.91,oxide,.06,.04)
        box(0,0,1.17,.33,.32,.51,steel)
        monitor(0,.17,1.45,1.52,.89)
        spool(0,.61,.77)
        cable((.29,.37,1.51),(.57,.13,.31),.49,.04)
        shine(lamps,0,.86,1.7,work_light,2.6)
    frame(82.23,81.4,3.75)
    for s in [-1,1]:
        box(0,3.66*s,.011,17.12,.091,.011,ochre)
        for j in range(28):
            box(j*.58-7.91,3.81*s,.013,.37,.13,.015,graphite)
        for i in [-1,1]:
            band(8.56*i,3.19*s,.012,.52,.09,.017,ochre,10,
                 (0 if i==1 else tau/4) if s==1 else (tau*.75 if i==1 else tau*.5),tau/4)
        for j in range(3):
            cable((0,5.8,7.56),(s*9,5.8,7.56),2.34-.37*j,.057,pipe)
        box(5.76*s,5.8,3.85,5.71,1.14,.31,oxide,.082,.063)
        box(5.76*s,5.8,3.78,5.37,.69,.082,white)
        for u in [3.43,8.08]:
            drum(u*s,5.8,4.12,.057,3.43,steel)
        shine(lamps,5.76*s,5.42,3.56,work_light,5.38)
    sign(lamps,82.23,75.71,7.32,180,size=1.73)


def accelerator(lamps):
    # Retain the original pickup and its approach from the east.
    frame(90.04,59.95,.79,90)
    rings(0,0,.011,1.18,signal)
    for j in range(3):
        band(0,0,2.96+.133*j,1.19-.08*j,.17,.12,[dark,arc,steel][j],56)
    for s in [-1,1]:
        box(1.31*s,-1.22,0,.32,.47,3.53,oxide,0,.053)
        box(1.31*s,-.97,.29,.077,.07,2.33,signal)
        rod((1.31*s,-1.15,2.56),(.85*s,-.69,3.1),.081,steel)
        drum(.73*s,.34,3.28,.065,.48,pipe)
        monitor(s*.57,-1.19,.93,1.01,1.23,False)
    box(0,-1.38,.11,2.56,.27,2.81,graphite)
    piping(-1.39,1.39,-1.19,2.63,.124,copper)
    shine(lamps,0,.19,2.46,[.47,1.25,1.52],4.5)
    shine(lamps,0,.98,.5,blue_light,2.39)
    bench(lamps,97,62.55,.79,0)
    sign(lamps,101.04,63.09,1.61,0,size=1.21)


def stall(lamps,x):
    bench(lamps,x+4.18,55.5,.79,-90)
    frame(x-.53,53.9,.79)
    for s in [-1,1]:
        u=1.76*s
        box(u,0,.014,.16,6.21,.041,ochre)
        for v in [-1.41,1.41]:
            box(u,v,.035,.62,1,.28,graphite,.07,.042)
            box(u,v,.306,.41,.77,.73,oxide,0,.035)
            drum(u,v,1.03,.12,.45,nickel)
            box(u,v,1.43,.6,.37,.21,steel,0,.031)
            box(u,v+.19,.81,.21,.074,.108,signal)
        cable((u,-1.41,1.31),(u,1.41,.81),.77,.044)
    housing(x-4.32,55.43,2.66,90,.83,.82)
    shine(lamps,0,1.11,.29,work_light,4.11)


def bottle(u,v,h,r,mat):
    drum(u,v,h,r,r*2.68,mat)
    drum(u,v,h+.67*r,r*1.02,r*.93,ivory)
    rod((u,v,h+r*2.68),(u,v,h+r*3.44),r,mat,12,r*.43)
    drum(u,v,h+3.44*r,r*.43,r,nickel)
    drum(u,v,h+4.31*r,r*.54,.034,copper)


def backbar(lamps,x,y,z,yaw,team=False):
    frame(x,y,z,yaw)
    rng=Random(99)
    box(0,-.22,0,4.57,.13,2.39,graphite)
    for s in [-1,1]:
        box(2.23*s,0,0,.14,.57,2.46,blue if team else oxide,0,.032)
    for j in range(4):
        h=.78*j
        box(0,0,h,4.53,.67,.11,steel,.047,.019)
        if j:
            box(0,.26,h-.044,4.19,.084,.06,arc if team else signal)
        if j==3:
            continue
        for i in range(14):
            if rng.random()<.15:
                continue
            u=(i-6.5)*.29
            mat=rng.choice([copper,oxide,jade,ochre,blue])
            bottle(u,.047+rng.uniform(-.05,.08),h+.11,rng.uniform(.066,.113),mat)
    shine(lamps,0,.82,1.76,blue_light if team else work_light,3.71)


def card_game(lamps,x,y,z,team=False):
    frame(x,y,z)
    drum(0,0,0,.49,.076,steel,20)
    drum(0,0,.07,.18,.62,pipe)
    drum(0,0,.68,.94,.13,graphite,32)
    band(0,0,.79,.944,.067,.04,copper,48)
    drum(0,0,.811,.875,.012,cloth("29514f"),40)
    rng=Random(38)
    for j in range(4):
        a=j*tau/4+.36
        c,s=cos(a),sin(a)
        r=1.35 if j!=1 else 1.63
        for h,rad,thick,mat in [(0,.31,.07,dark),(.07,.086,.37,nickel),
                                (.38,.34,.107,steel),(.487,.36,.106,cloth("3b5468" if team else "5e2d24"))]:
            drum(r*c,r*s,h,rad,thick,mat,18)
        for i in range(3):
            u=.49*c+.145*s*(i-1)
            v=.49*s-.145*c*(i-1)
            col=blue if (i+j)%2 else paint
            box(u,v,.824,.11 if j%2 else .17,.17 if j%2 else .11,.008,ivory)
            box(u,v,.832,.083,.083,.006,col)
            for k in range(rng.randint(1,6)):
                drum(.68*c+.103*s*i,.68*s-.103*c*i,.823+.018*k,.047,.017,ochre if i else jade)
    cage(0,0,.823,.123,amber)
    bottle(.71,-.32,.823,.071,jade)
    drum(0,0,2.61,.58,.16,graphite,24)
    drum(0,0,2.58,.48,.05,amber,24)
    drum(0,0,2.77,.037,2.41,pipe)
    shine(lamps,0,0,2.28,work_light,4.18)
    shine(lamps,0,.09,1.18,[.94,.5,.18],1.96)


def vulkar(lamps):
    # Reinforced lift core. Set the intakes into the existing plinth.
    sign(lamps,153.23,86.29,2.88,0,size=1.39)
    frame(153.23,86.3,2.25)
    for s in [-1,1]:
        for j in range(3):
            u=s*(1.89+.46*j)
            drum(u,.22,.41,.18,2.97,copper if j==1 else pipe,14)
            for h in [.72,1.13,2.46,3.18]:
                drum(u,.22,h,.216,.089,steel)
        u=s*2.92
        box(u,.45,.34,1.07,.77,.42,graphite,.074,.04)
        for j in range(7):
            box(u+(j-3)*.123,.65,.76,.052,.49,.048,nickel)
        box(u,.21,2.85,1.43,.79,.28,steel,0,.049)
        box(u,.57,2.871,1.16,.18,.132,short)
        shine(lamps,u,1.08,2.72,alarm,4.29)
        rod((s*3.74,0,.5),(s*3.33,.56,3.64),.16,ochre,6)
        for j in range(3):
            cable((1.33*s,.31,3.53),(3.61*s,.48,2.86),.38+j*.18,.039)
    for side,x,yaw in [(-1,148.84,-90),(1,157.61,90)]:
        frame(x,90.6,2.25,yaw)
        box(0,0,.14,7.04,.46,3.31,graphite,.15,.048)
        box(0,.26,.34,6.71,.16,2.77,oxide)
        monitor(1.36,.42,1.27,2.86,1.43)
        for k in [-1,1]:
            box(k*3.11,.47,.16,.32,.49,3.33,steel,0,.047)
            box(k*3.11,.734,.78,.096,.064,1.91,signal)
        for h in [.62,.87,3.23]:
            piping(-3.08,3.08,.51,h,.109,pipe)
        for i in range(3):
            cable((-.51,.53,3.41),(2.63,.51,2.84),.43-.12*i,.033)
        shine(lamps,-1.52,1.56,2.33,work_light,4.23)
        housing(x+.66*side,90.6-1.54*side,4.21,yaw,1.01,1.07)
    # Scavenged spares in the unused corners. Keep the middle lanes open.
    for x,y,yaw in [(139.1,82,90),(167.72,83.62,-90)]:
        frame(x,y,2.25,yaw)
        case(0,0,0,1.38,oxide)
        case(-.12,0,.883,.86,graphite)
        case(1.47,.19,0,1.32,steel)
        spool(1.41,.18,1.28,.44)
    card_game(lamps,164.2,108.13,2.25)
    sign(lamps,164.2,110.25,3.24,0,size=1.49)
    bench(lamps,138.1,100.94,2.25,90)


def bar(lamps):
    backbar(lamps,190.39,105.84,2.994,-90)
    backbar(lamps,190.39,110.79,2.994,-90)
    frame(187.86,106.23,3.,-90)
    for j in range(6):
        u=-3.36+j*1.41
        bottle(u,.19,0,.069,jade if j%2 else copper)
        for i in range(3):
            drum(u+.29,.14,.09*i,.075,.13,steel)
    sign(lamps,190.81,96.21,3.17,-90,size=1.37)
    card_game(lamps,182.83,108.09,2.24)
    frame(185.71,101.15,2.25)
    for j in range(5):
        cable((-2.21,1.71,3.84),(2.29,1.43,3.98),.41+j*.107,.028,pipe)


def galley(lamps):
    frame(178.15,113.91,2.993)
    for j in range(6):
        x=.55*(j-2.5)
        drum(x,0,0,.23,.65,pipe,14)
        drum(x,0,.64,.25,.09,nickel,14)
        drum(x,0,.73,.08,.06,oxide)
    for j in range(3):
        piping(-1.94,1.94,-.15,1.21+.29*j,.11,pipe)
    box(0,0,2.14,4.23,1.3,.21,steel,0,.06)
    box(0,.44,2.083,3.69,.12,.058,white)
    shine(lamps,0,.82,1.83,work_light,4.11)


def annex(lamps,key):
    # The annex alternates between sleeping galleries and parts stores.
    for i,x in enumerate([67.22,78.47,89.72,100.97,112.22,125.55,114.3,103.05,91.79]):
        number = 13+i if i<5 else 14+i
        if key!=f'10ab_{number}a':
            continue
        y,yaw=(65.78,180) if i<5 else (130.09,0)
        if i==8:
            # Existing locker bank runs along the back and side walls.
            sign(lamps,x-1.,y,2.38,yaw,size=1.03)
        elif i in [3,4,7]:
            bench(lamps,x,y,0,yaw)
        else:
            sign(lamps,x,y,1.22,yaw,size=1.37)
            frame(x,y,0,yaw)
            for j in [-1,1]:
                case(1.86*j,.12,0,1.42,oxide if j>0 else steel)
                if (i+j)%3:
                    case(1.92*j,.13,.91,1.07,pipe)
            cage(-.8,.14,0,.18,signal)
        frame(x,y,0,yaw)
        for j in range(3):
            cable((-3.51,2.48,3.96),(3.07,2.02,3.96),.51+.32*j,.041)
        for j in range(3):
            v=3.1+.83*j
            box(0,v,3.74,2.57,.49,.17,dark,.04,.024)
            box(0,v,3.68,1.76,.22,.08,short if (i+j)%5==0 else amber)
            for s in [-1,1]:
                drum(s*1.03,v,3.89,.043,.99,pipe)
        shine(lamps,0,4.19,3.38,work_light,5.14)
    if key=='10ab_25a':
        bench(lamps,68.54,110.35,0,-90)
    elif key=='10ab_23a':
        housing(46.22,119.66,2.44,90,1.33,1.58)
        shine(lamps,0,1.68,0,work_light,5.4)
    elif key=='10ab_24a':
        bench(lamps,40.12,67.42,0,180)
    elif key=='10ab_18a':
        sign(lamps,146.76,93.87,1.18,-90,size=1.56)


def route(lamps,x,y,z,yaw):
    """The Beks plot a racing line on a recessed relief map."""
    frame(x,y,z,yaw)
    box(0,0,.06,5.87,.33,3.31,blue,.11,.072)
    box(0,.19,.47,5.45,.12,2.63,shadow,.04,.04)
    for i in range(-8,9):
        box(.29*i,.26,.61,.013,.024,2.35,pipe)
    for j in range(8):
        box(0,.26,.7+.3*j,4.86,.026,.015,pipe)
    points=[(-2.23,1.01),(-1.73,1.16),(-1.23,1.17),(-.84,1.48),
            (-.22,1.44),(.36,2.11),(.86,2.12),(1.04,2.41),(1.59,2.65),(2.17,2.64)]
    for j,(u,h) in enumerate(points):
        if j:
            a,b=points[j-1]
            for t,mat in [(-.06,steel),(.05,arc)]:
                rod((a,.31,b+t),(u,.31,h+t),.028,mat)
        if j%3==0:
            rod((u,.29,h),(u,.41,h),.119,ochre,12)
            rod((u,.41,h),(u,.44,h),.071,amber,12)
    monitor(1.67,.33,.77,1.69,.85,False)
    crest(-1.63,.34,2.32,.89,True)
    for s in [-1,1]:
        box(2.69*s,.32,.48,.16,.19,2.62,steel,0,.03)
        box(2.69*s,.42,.77,.053,.043,2.05,arc)
        box(1.35*s,.23,.14,2.56,.38,.24,graphite,.061,.026)
        box(1.35*s,.44,.23,2.24,.08,.049,copper)
    box(0,.15,3.18,5.73,.66,.17,steel,0,.041)
    box(0,.39,3.12,4.83,.14,.08,white)
    shine(lamps,0,.77,2.71,blue_light,4.2)


def trophies(lamps,x,y,z,yaw):
    frame(x,y,z,yaw)
    box(0,0,0,6.17,1.22,.97,graphite,.16,.054)
    box(0,-.44,.82,6.14,.31,2.37,blue,0,.055)
    box(0,.04,.94,6.28,1.29,.17,nickel,.18,.04)
    box(0,.11,3.09,6.28,1.28,.18,steel,.18,.046)
    for s in [-1,1]:
        box(3*s,0,.81,.23,1.08,2.4,copper,.084,.037)
        box(2.98*s,.56,1.32,.086,.074,1.59,arc)
    for j in range(-2,3):
        u=1.14*j
        h=1.28-abs(j)*.24
        mat=[ochre,nickel,copper][abs(j)]
        drum(u,.21,1.11,.41,.19,dark,18)
        drum(u,.21,1.29,.33,.1,mat,18)
        box(u,.596,1.139,.36,.046,.117,ivory)
        rod((u,.21,1.38),(u,.21,1.38+h*.49),.21,mat,16,.089)
        rod((u,.21,1.38+h*.49),(u,.21,1.38+h*.92),.09,mat,20,.36)
        band(u,.21,1.38+h*.92,.36,.042,.087,mat,24)
        for s in [-1,1]:
            rod((u+s*.13,.21,1.38+h*.57),(u+s*.46,.21,1.38+h*.84),.04,mat)
            rod((u+s*.46,.21,1.38+h*.84),(u+s*.3,.21,1.38+h*.84),.04,mat)
        drum(u,.25,3.03,.24,.07,amber,16)
        box(u,.61,.51,.82,.037,.049,arc)
    for s in [-1,1]:
        shine(lamps,1.32*s,1.02,2.76,work_light,3.76)


def bek(lamps,key):
    if key=='11aa_02a':
        route(lamps,63.99,80.14,0,0)
        trophies(lamps,85.04,58.11,0,-90)
        bench(lamps,79.56,50.92,0,180,1)
        sign(lamps,55.69,57.25,1.12,90,True,1.31)
        frame(70.55,60.94,0)
        # Concentric track markings and radial timing gates under the existing ring.
        rings(0,0,.015,5.87,copper)
        band(0,0,.016,5.53,.03,.012,steel,96)
        for i in range(36):
            a=tau*i/36
            band(0,0,.016,5.44,.14 if i%3==0 else .061,.013,arc if i%3==0 else ivory,2,a,.017)
        for i in range(8):
            a=tau*(i+.5)/8
            u,v=6.48*cos(a),6.48*sin(a)
            drum(u,v,3.24,.091,1.84,pipe)
            drum(u,v,3.34,.19,.38,copper)
            rod((u,v,3.56),(.68*u,.68*v,4.16),.108,steel)
            rod((u,v,3.56),(1.27*u,1.27*v,4.11),.119,blue)
            if i%2==0:
                shine(lamps,u,v,2.94,[.43,.56,.68],5.11)
        # Suspended timing stations and a flush wing inlay, clear down to 2.6 m.
        for s in [-1,1]:
            for j in range(3):
                w=2.83-.51*j
                h=1.44-.69*j
                q=[d.world(s*u,v,.035) for u,v in
                   [(.1,h-.76),(w,h),(w-.32,h-.54),(.1,h-1.26)]]
                quad(*q,ivory if j!=1 else copper,True)
        for i in [-1,1]:
            for j in [-1,1]:
                frame(70.55+i*6.77,60.94+j*6.77,0,(45*i if j>0 else 180-45*i))
                box(0,0,3.02,3.38,.51,1.08,blue,.07,.05)
                for s in [-1,1]:
                    drum(1.42*s,0,4.03,.07,1.24,nickel)
                    box(0,s*.27,3.13,2.92,.062,.82,graphite)
                    box(0,s*.31,3.22,2.77,.031,.65,(-59.94,0.,0.))
                    box(1.57*s,0,2.98,.18,.63,1.18,copper,0,.038)
                box(0,0,2.94,2.96,.34,.09,white)
                shine(lamps,0,.11,2.83,[.61,.78,.89],5.43)
        sign(lamps,58.44,50.46,.65,180,True,1.48)
    elif key=='11aa_08a':
        route(lamps,70.47,90.96,0,0)
        for x in [64.64,76.3]:
            bench(lamps,x,113.54,0,0,1)
        sign(lamps,70.5,113.9,.45,0,True,1.72)
    elif key=='11aa_04a':
        backbar(lamps,27.69,79.21,.8,90,True)
        sign(lamps,32.4,66.55,2.42,180,True,1.62)
        trophies(lamps,29.02,93.53,0,90)
    elif key=='11aa_03a':
        bench(lamps,92.54,77.36,0,0,1)
    elif key=='11ab_09a':
        route(lamps,23.1,16.31,2.25,180)
        for x,yaw in [(18.75,90),(27.46,-90)]:
            sign(lamps,x,21.63,3.37,yaw,True,1.22)
            frame(x,22.53,2.25,yaw)
            for u in [-3.17,3.17]:
                box(u,0,0,.57,.55,3.7,blue,.093,.06)
                box(u,.29,.63,.32,.14,2.46,steel,0,.039)
                box(u,.38,.87,.088,.05,1.97,arc)


def detail(lamps,key):
    if key=='10ac_35a':
        garage(lamps)
    elif key=='10ac_31a':
        accelerator(lamps)
    elif key in ('10ac_32a','10ac_33a'):
        stall(lamps,71.54 if key=='10ac_32a' else 60.2)
    elif key=='10ac_27a':
        sign(lamps,44.24,108.51,1.54,0,size=1.28)
        frame(43.22,101.22,.96,180)
        case(0,0,0,1.43,oxide)
        case(.13,0,.91,.94,pipe)
        case(-1.5,0,0,1.14,ochre)
    elif key=='10aa_01a':
        vulkar(lamps)
    elif key=='10aa_03a':
        bar(lamps)
    elif key=='10aa_04a':
        galley(lamps)
    elif key=='10aa_02a':
        sign(lamps,179.92,94.23,3.26,-90,size=1.25)
    elif key=='10aa_12a':
        housing(106.12,108.17,4.02,0,1.17,1.22)
        shine(lamps,0,1.4,.04,alarm,5.33)
    elif key=='10aa_11a':
        sign(lamps,130.36,77.45,3.24,180,size=1.3)
    elif key.startswith('10ab_'):
        annex(lamps,key)
    elif key.startswith('11'):
        bek(lamps,key)
