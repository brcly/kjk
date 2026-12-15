"""Private landing bay. The floor is at zero, with the ship facing north."""
from math import cos, sin, tau
from foundry import (
    box, cable, dark, drum, frame, glow, metal, rod, shadow, shine, steel,
)

iron = metal("313740")
enamel = metal("783c35")
titanium = metal("90949a")
paint = metal("b48143")
ivory = glow("ffe1b7")
blue = glow("64d4de")
warning = glow("ff7239")
warm = [1.12,.62,.31]
work = [.39,.81,.99]
chase = (-59.48,0.,0.)


def console(u,v,h,w,height,orange=False):
    box(u,v,h,w,.26,height,iron,.063,.044)
    box(u,v+.134,h+.08,w-.18,.019,height-.16,(-59.69,float(orange),0.))
    for s in [-1,1]:
        box(u+s*(w/2-.16),v+.148,h+.036,.143,.046,.04,blue)


def crate(u,v,z,w,finish):
    box(u,v,z,w,.81*w,.75*w,finish,.086,.052,1)
    for h in [0,.71*w]:
        box(u,v,z+h,w+.074,.86*w,.087,iron,.064,.02,1)
    for s in [-1,1]:
        box(u+s*w*.34,v,z+.063,.12,.87*w,.68*w,steel)
        box(u+s*w*.34,v+.46*w,z+.49*w,.18,.084,.18,shadow)
    box(u,v+.41*w,z+.39*w,w*.32,.05,.139,titanium)
    box(u,v+.45*w,z+.21*w,.246,.034,.051,paint)


def service(lamps,x,y,yaw,wide=False):
    """Stock and pressure reels are parked against the side wall."""
    frame(x,y,0,yaw)
    box(0,0,0,5.56,1.45,.23,iron,.104,.065)
    box(0,-.39,.23,5.23,.38,3.97,dark,.08,.043)
    for s in [-1,1]:
        box(s*2.61,0,.01,.29,1.42,4.29,steel,0,.055)
        box(s*2.61,.75,.41,.067,.058,3.29,ivory)
    if wide:
        for j in range(3):
            for i in range(4):
                u=(i-1.5)*1.17
                crate(u,.27,.23+1.19*j,1.08,[iron,enamel,steel,paint][(i+j*3)%4])
            box(0,.19,1.29+j*1.19,5.07,1.41,.13,iron,0,.03)
    else:
        for i in range(3):
            u=-1.93+1.13*i
            for h,r,l,mat in [(.21,.51,.24,iron),(.45,.44,2.82,steel),
                              (.69,.47,.14,paint),(2.62,.46,.22,enamel),
                              (3.23,.42,.21,iron),(3.43,.19,.22,titanium)]:
                drum(u,.34,h,r,l,mat,18)
            cable((u,.34,3.64),(1.96,-.09,3.24),.56+.19*i,.048)
            box(u,.784,1.79,.19,.041,.46,iron)
            box(u,.818,1.88,.078,.041,.26,blue)
        console(1.52,.07,1.93,1.6,1.03)
        for v,r,mat in [(.01,.68,enamel),(.36,.55,iron),(.73,.68,enamel)]:
            rod((1.53,v,.99),(1.53,v+.096,.99),r,mat,24)
        for i in range(8):
            v=.09+.08*i
            rod((1.53,v,.99),(1.53,v+.067,.99),.54,steel,18)
        rod((1.53,.01,.99),(1.53,.89,.99),.19,titanium,12)
    box(0,.17,4.14,5.94,1.93,.33,iron,.09,.053)
    box(0,.87,4.07,4.92,.29,.09,ivory)
    shine(lamps,0,1.42,3.55,warm,5.37)


def gantry(lamps,x,y,yaw):
    """Retracted loading arm and counterweight on a suspended carriage."""
    frame(x,y,0,yaw)
    for s in [-1,1]:
        box(s*1.16,0,10.83,.78,4.66,.82,iron,0,.11)
        for v in [-1.37,1.37]:
            drum(s*1.16,v,11.61,.134,2.13,titanium)
            box(s*1.16,v,10.24,.57,.51,.69,paint,0,.052)
    box(0,0,9.86,3.96,4.72,.64,enamel,0,.126)
    box(0,2.38,10.07,3.21,.13,.16,warning)
    a=(-.04,0,9.88)
    b=(.03,2.95,7.65)
    c=(.11,4.72,8.21)
    for p,q in [(a,b),(b,c)]:
        for s in [-1,1]:
            rod((p[0]+.48*s,*p[1:]),(q[0]+.48*s,*q[1:]),.32,paint,8)
        rod(p,q,.23,titanium,12)
        for u in [-.26,.26]:
            cable((u,p[1],p[2]),(u,q[1],q[2]),.68,.078)
    for u,v,h in [a,b,c]:
        for length,r,mat in [(1.,.59,iron),(1.08,.44,steel),(1.12,.28,enamel),(1.16,.14,ivory)]:
            rod((-length,v,h),(length,v,h),r,mat,20)
    box(0,4.83,7.54,3.14,.81,.49,iron,0,.071)
    box(0,4.83,7.46,2.71,.49,.112,ivory)
    shine(lamps,0,4.72,7.21,warm,8.31)


def gallery(lamps):
    # The rear bulkhead faces the player on the return view from the ship.
    frame(61.86,76.19,0)
    box(0,-.02,.04,33.2,.94,8.41,iron,.24,.092)
    for s in [-1,1]:
        for i in range(3):
            u=s*(5.61+i*4.41)
            box(u,.52,.34,4.21,.47,3.6,steel,0,.075)
            box(u,.76,.46,3.94,.21,3.24,dark)
            for j in range(7):
                box(u,.88,.69+.4*j,3.78,.15,.29,iron,0,.04)
            box(u,.47,4.49,4.23,.56,3.16,shadow,0,.12)
            console(u,.87,5.23,3.74,1.89,i==1)
            box(u,.84,7.51,4.39,1.34,.32,steel,0,.058)
            box(u,1.24,7.44,3.83,.34,.091,ivory)
            box(u+s*2.1,.57,.04,.36,.86,8.61,enamel,0,.052)
            shine(lamps,u,1.53,6.96,work,6.86)
        box(s*3.28,1.02,0,.52,1.84,8.55,paint,0,.069)
        box(s*3.28,1.96,.62,.17,.072,6.54,ivory)
        for i in range(3):
            cable((s*3.21,.94,8.21),(s*16.51,.92,8.43),1.11+.24*i,.063)
    # Annular vent with a stationary protective grille.
    for v,r,mat in [(.42,3.13,steel),(.61,2.96,enamel),(.74,2.74,iron),
                    (.88,2.61,blue),(.93,2.52,shadow),(1.18,.67,steel),(1.39,.41,iron)]:
        rod((0,.16,4.46),(0,v,4.46),r,mat,48)
    for j in range(24):
        a=j*tau/24
        rod((.45*cos(a),1.03,4.46+.45*sin(a)),
            (2.41*cos(a+.39),1.04,4.46+2.41*sin(a+.39)),.057,steel,6,.187)
    for j in range(8):
        a=j*tau/8
        rod((.49*cos(a),1.32,4.46+.49*sin(a)),(2.77*cos(a),1.32,4.46+2.77*sin(a)),.065,iron)
    shine(lamps,0,2.57,4.84,work,7.28)


def hangar(lamps):
    gallery(lamps)
    for s in [-1,1]:
        yaw = -90*s
        gantry(lamps,61.86+s*21.67,52.94,yaw)
        for y in [24.8,33.64,55.89,63.51]:
            service(lamps,61.86+s*21.57,y,yaw,y in (24.8,63.51))
    frame(61.86,0)
    for s in [-1,1]:
        # Inset chase lights and individual tread plates on the apron, at deck height.
        for i in range(18):
            y=-19.09-i*3.07
            box(s*18.86,y,.008,3.17,3.01,.019,iron,.079)
            for j in [-1,1]:
                box(s*18.86+j*1.39,y,.028,.087,2.87,.018,paint)
                box(s*18.86+j*1.14,y,.028,.12,2.68,.019,chase)
            for k in range(6):
                box(s*18.86,y+(k-2.5)*.476,.029,1.82,.072,.013,steel)
        for i in range(9):
            y=-(20.7+i*6.42)
            u=s*22.02
            if not (s<0 and abs(y+69.53)<3.38):
                box(u,y,0,.82,1.46,10.64,iron,.13,.092)
                box(u-.43*s,y,1.48,.11,.32,6.87,ivory)
                for z in [.13,.6,4.7,7.84]:
                    box(u,y,z,1.11,1.74,.26,enamel,0,.049)
            rod((u,y,8.6),(s*16.44,y,12.21),.49,steel)
            rod((u,y,8.13),(s*16.44,y,11.91),.12,paint)
            box(s*18,y,10.94,2.89,.93,.48,dark,.15,.06)
            box(s*18,y,10.87,2.7,.81,.12,ivory)
            shine(lamps,s*18.4,y,8.1,warm,10.35)
        box(s*18,-46.4,11.42,.61,55,1.37,iron)
        # Twin markings flank the original loading lane without a raised threshold.
        for i in range(10):
            y=-54.25-i*2.08
            box(s*10.13,y,.012,.19,1.88,.018,iron)
            box(s*10.38,y,.014,.088,1.87,.017,chase)
            for j in range(5):
                box(s*10.83,y+(j-2)*.31,.014,.44,.18,.014,paint)
    for v in [-26.,-41.1,-53.32]:
        for z in [9.78,11.38]:
            box(0,v,z,36.27,.68,.32,iron,0,.046)
        for j in range(24):
            u=-18.+1.5*j
            h=9.92 if j%2==0 else 11.56
            rod((u,v,h),(u+1.5,v,21.48-h),.14,paint,6)
        for j in range(-3,4):
            box(j*4.93,v,9.42,4.51,1.09,.51,steel,0,.074)
            box(j*4.93,v,9.38,3.94,.67,.08,ivory)
            drum(j*4.93,v,11.6,.117,2.16,titanium)
        for s in [-1,1]:
            cable((0,v+.37,11.52),(s*17.92,v+.37,11.62),2.34,.077,shadow,16)
            shine(lamps,9.22*s,v,9.13,work,10.09)
    # Illuminated edge to the existing low safety rails.
    for s in [-1,1]:
        box(s*20,-47.19,3.94,7.,.26,.097,blue)
        for i in range(6):
            box(s*(16.81+1.27*i),-47.19,3.86,.22,.39,.23,iron)
