"""Room-specific wall and service details for the inhabited districts."""
from math import sin, cos
import district as d
from foundry import (
    amber, box, cable, cage, cloth, copper, dark, drum,
    glow, ice, metal, nickel, ochre, pipe, quad, red, rod, rust, shadow,
    shine, steel, white, worn,
)

milk = metal("bdbfba")
jade = metal("2c666c")
green = glow("71ffcb")
linen = [cloth(c) for c in ('733b34','365269','806040','656358')]


def shutters(s,v,colour):
    box(s*5.81,v,.78,.22,2.56,1.35,shadow,.066,.034)
    for j in range(12):
        h = .876+.097*j
        box(s*5.68,v,h,.1,2.39,.066,steel if j%4 else worn,0,.016)
        if j%3==1:
            box(s*5.69,v,h-.022,.037,2.17,.018,colour)
    for j in [-1,1]:
        box(s*5.61,v+.92*j,.76,.076,.088,1.41,rust,0,.019)


def shelf(s, v, k):
    box(5.78*s,v,1.14,.22,2.86,1.18,pipe,.037)
    for j in range(2):
        h = 1.16+j*.51
        box(s*5.53,v,h,.71,2.84,.081,steel,.025,.012)
        box(s*5.28,v,h-.027,.053,2.53,.032,amber)
        for i in range(9):
            t = i+j*9+k
            y = v+(i-4)*.29
            if t%5<2:
                can = [nickel,copper,steel,rust][t%4]
                drum(s*5.48,y,h+.082,.104,.29,can)
                drum(s*5.48,y,h+.368,.111,.032,shadow)
            elif t%4:
                box(s*5.46,y,h+.082,.28,.213,.196+(t%3)*.043,linen[t%4],.033,.013,1)


def screen(s, v):
    box(s*5.72,v,.83,.31,2.73,1.26,pipe,.062,.041)
    box(s*5.53,v,.93,.081,2.44,1.06,shadow)
    for i in range(22):
        c = ice if i%7 else red
        box(s*5.48,v+(i-10.5)*.096,1.09,.016,.05,.24+.39*sin(i*4)**2,c)
    for j in range(4):
        box(s*5.48,v+(j-1.5)*.501,1.79,.014,.368,.037,steel)
    cable((s*5.64,v-1.23,1.28),(s*5.69,v-1.74,2.13),.73,.028)


def dry_line(s, k):
    a = s*3.46
    cable((a,8.31,3.03),(a,13.17,3.04),.34,.015)
    for i in range(4):
        v = 9.03+i*1.1
        n = 14
        def point(j, t):
            u = a+.061*sin(j*1.56)+.091*t*t
            y = v+.87*(j/n-.5)
            x = (y-8.31)/4.86
            h = 3.07-1.36*x*(1-x)
            return d.world(u,y,h-t*(.64+.159*sin(i*7)+.05*cos(j*.5)))
        for j in range(n):
            quad(point(j,0),point(j+1,0),point(j+1,1),point(j,1),linen[(i+k)%4],True)
        for j in [-1,1]:
            u,y,h = point(2 if j<0 else 12,0)
            drum(a,y,h-.04,.034,.092,steel,5)


def tenement(lamps, k):
    # The five room axes are already rotated by flats.frame.
    for s in [-1,1]:
        pick = (k+2*(s==1))%5
        for v in [1.11,7.34,14.12]:
            box(s*5.61,v,.14,.33,.23,1.61,worn,.049,.044,2)
            rod((s*5.61,v,1.71),(s*3.74,v,3.11),.192,rust if pick%2 else steel,8)
            rod((s*5.44,v,1.65),(s*3.69,v,2.97),.041,amber if pick%2 else ice)
            for h in [.26,1.46]:
                box(s*5.61,v,h,.38,.33,.15,dark,.048,.025)
        for v in [4.23,10.91]:
            rod((s*4.23,v-2.97,2.53),(s*4.23,v+2.97,2.53),.094,pipe,10)
            box(s*4.32,v,2.57,.31,5.98,.19,dark,0,.041)
            for j in range(3):
                box(s*4.31,v+(j-1)*1.93,2.534,.26,1.17,.055,
                    white if j==1 else (ice if pick in (0,2) else amber))
            shine(lamps, s*4.39,v,2.26,[.33,.51,.71] if pick in (0,2) else [.78,.4,.16],3.93)
        if pick==1:
            screen(s,3.12)
            shutters(s,6.02,amber)
        elif pick==2:
            shelf(s,4.54,k)
            shutters(s,10.04,ice)
        else:
            shutters(s,2.91,ice if pick==0 else amber)
            shelf(s,11.36,k)
        for i in range(3):
            v = 5.94+.29*i if pick!=1 else 9.04+.31*i
            drum(s*5.51,v,.31,.111,1.69,[pipe,copper,worn][i])
            for h in [.43,1.59,1.89]:
                drum(s*5.51,v,h,.134,.074,steel,10)
        if (k,s) in [(0,-1),(2,1),(3,1),(5,-1),(7,-1),(9,1)]:
            dry_line(s,k)


def viaduct(lamps, i, count, step):
    # Beyond the kerb. Bolted side rails, drains and paired power feeds
    # frame each span, stopping short of the road junctions.
    for s in [-1,1]:
        end = step/2
        box(0,3.48*s,.04,step,.23,.24,pipe,0,.026)
        for h,r,mat in [(.48,.088,rust), (.89,.073,steel)]:
            rod((-end,3.53*s,h),(end,3.53*s,h),r,mat,10)
        for j in [-1,1]:
            u = j*step*.26
            box(u,s*3.55,.12,.34,.31,1.08,dark,.049,.03)
            box(u,s*3.38,.31,.14,.051,.52,ice if i%3==1 else amber)
            cage(u,s*3.55,1.2,.077,red)
        if i not in (0,count-1):
            box(0,3.65*s,.11,.69,.48,2.81,worn,.073,.041)
            box(0,3.37*s,1.16,.47,.13,1.23,dark,.03,.028)
            for j in range(6):
                box(0,3.29*s,1.26+j*.17,.26,.041,.087,ochre if j==3 else steel)
            rod((0,3.57*s,2.09),(0,2.22*s,3.17),.23,rust,8)
            cable((-end,3.16*s,3.01),(0,3.54*s,2.71),.6,.045)
            cable((0,3.54*s,2.71),(end,3.16*s,3.01),.59,.035)
            shine(lamps,0,s*3.1,1.85,[.12,.37,.51] if i%2 else [.66,.24,.12],4)
        for j in range(21):
            box((j-10)*step/21,s*3.19,.012,.17,.34,.014,shadow)
