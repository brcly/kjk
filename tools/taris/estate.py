"""The Exchange residence. Brass filigree, garnet wool and hanging gardens."""
from math import cos, sin, pi, tau
import district as d
import court
import drydock
from foundry import (
    amber, band, box, cage, cloth, dark, drum, frame, glow, gold, metal, nickel,
    quad, rig, rod, save, shine, warm, white,
)

brass = metal("8c5641")
onyx = metal("262332")
opal = glow("ffe4a3")
redwood = metal("633138")
garnet = cloth("742238")
honey = [.93, .58, .27]


def garden(lamps, u, v, z=0):
    rod((u,v,z), (u,v,z+.67), .33, onyx, 24, .47)
    for h, r in [(0,.39),(.13,.4),(.61,.49),(.69,.46)]:
        drum(u,v,z+h,r,.052,gold,24)
    drum(u,v,z+.745,.41,.04,dark,24)
    for i in range(21):
        a = i*2.4
        size = .29+(i%5)*.13
        h = 1.2+sin(i*23)*.19+(i%4)*.206
        col = metal(['486048','385249','6a7547'][i%3])
        def leaf(t, s):
            r = size*(.17+t*t)
            w = s*.095*sin(t*pi)
            return d.world(u+cos(a)*r-sin(a)*w, v+sin(a)*r+cos(a)*w,
                           z+.74+h*(1.58*t-.68*t*t)-.04*abs(s))
        for j in range(7):
            a0, b = j/7, (j+1)/7
            for s in [-1, 1]:
                quad(leaf(a0,0),leaf(b,0),leaf(b,s),leaf(a0,s),col,True)
    shine(lamps, u, v, z+1.12, honey, 3.49)


def crystal(lamps, x, y, z, r, large=False):
    frame(x, y, z)
    n = 48 if large else 24
    for h, dr, w, t, mat in [
            (.12,0,.24,.24,onyx), (.34,.05,.3,.044,gold),
            (.105,.05,.28,.048,gold), (.02,-.04,.092,.093,opal),
            (-.29,-.37,.13,.097,gold), (-.37,-.4,.052,.091,amber)]:
        band(0,0,h,r+dr,w,t,mat,72)
    for i in range(n):
        a = i*tau/n
        u,v = (r-.23)*cos(a), (r-.23)*sin(a)
        if i%4==0:
            drum(u,v,.22,.045,4 if not large else 16,brass)
            shine(lamps, u,v,-.45,honey,5 if not large else 8.1)
        drop = .49+.15*cos(a*6)
        rod((u,v,-drop), (u,v,.19), .046 if large else .028,
            opal if i%2 else gold, 8, .081 if large else .052)
        drum(u,v,-drop-.039,.062,.079,brass,8)
        rod((u,v,.26), (cos(a)*(r-.45),sin(a)*(r-.45),-.29), .027, brass,6)


def fluted(u, v, h, r):
    drum(u, v, .04, r, h, redwood, 20)
    for i in range(16):
        a = i*pi/8
        drum(u+r*cos(a), v+r*sin(a), .23, r*.136, h-.52, brass if i%2 else gold, 7)
    for k in [.04,.21,h-.32,h-.17]:
        drum(u, v, k, 1.24*r, .122, gold if k in (.21,h-.32) else onyx, 24)


def runner(length, w):
    box(0,0,.008,w,length,.013,garnet,.04)
    for s in [-1, 1]:
        for i in [0,1]:
            box(s*(w*.5-.12-i*.19),0,.021,.036,length-.125,.005,gold)
        for i in range(round(length/1.05)):
            v = i*1.05-length*.5+.52
            band(s*(w*.5-.213), v, .022, .127, .032, .007, brass, 4)
    for k in range(3):
        band(0,0,.022,.56+k*.099,.021,.008,gold,32)


def vaulted(lamps, x, y, length, angle=90, openings=()):
    frame(x, y, 0, angle)
    n = round(length/4)
    for s in [-1,1]:
        box(0,s*1.43,.013,length,.1,.021,gold)
        box(0,s*1.63,.014,length,.038,.012,brass)
        box(0,s*1.53,3.12,length,.26,.81,onyx,.08,.035)
        box(0,s*1.53,3.092,length,.049,.037,opal)
    for i in range(n):
        u = length*((i+.5)/n-.5)
        for s in [-1,1]:
            if any(abs(u+(x if angle==0 else y)-p)<1.98 for p in openings):
                continue
            fluted(u, 2.86*s, 2.74, .212)
            rod((u,2.84*s,2.29), (u,1.61*s,3.22), .185, brass, 10)
            rod((u,2.71*s,2.19), (u,1.58*s,3.04), .039, amber, 8)
            cage(u,2.54*s,1.35,.171,opal,gold)
        box(u,0,3.12,.42,3.26,.53,onyx,.045,.038)
        box(u,0,3.09,.083,2.93,.045,gold)
        shine(lamps,u,(-1)**i*1.96,2.03,honey,4.61)


def guest(lamps, x, y, orientation, variant):
    frame(x, y, 0, orientation)
    runner(12.3, 2.43)
    for s in [-1, 1]:
        for v in [-4.82,-.88,3.21]:
            cage(s*3.71, v, 2.24, .156, opal, brass)
        box(s*3.67,0,2.69,.61,14.31,.39,onyx,.096,.033)
        box(s*3.46,0,2.661,.063,14.05,.041,amber)
        if variant!=3 and s<0:
            garden(lamps,s*3.46,5.38)
    for i in [-1,1]:
        shine(lamps, i*3.22, -4.78, 2.13, warm, 5.25)
    crystal(lamps, x, y, 3.36, 1.57)


def atrium(lamps):
    x, y = 59.237, 109.754
    crystal(lamps,x,y,4.37,6.18,True)
    crystal(lamps,x,y,6.63,4.54,True)
    frame(x,y)
    for h,r,w,t,mat in [
            (.11,2.11,.32,.091,brass), (2.91,2.48,.64,.21,onyx),
            (3.12,2.56,.81,.093,gold), (3.21,2.38,.35,.073,amber),
            (3.28,2.51,.57,.15,brass)]:
        band(0,0,h,r,w,t,mat,72)
    for r in [4.49, 4.59, 8.3, 8.55]:
        band(0,0,.009,r,.043,.015,gold,96)
    for i in range(32):
        frame(x,y,0,11.25*i)
        drum(0,1.43,3.29,.073,5.31,amber if i%3==0 else brass)
        if i%8 in [2,3,5,6]:
            fluted(0,11.88,4.86,.32)
            cage(0,11.36,1.44,.245,opal,gold)
            shine(lamps,0,10.93,2.06,warm,5.08)
            if i%8 in [2,6]:
                garden(lamps,0,10.55)
        if i%8 in [3,4,5]:
            for j in range(6):
                u = (j-2.5)*.37
                drum(u,12.01+.085*cos(j*2.1),5.62,.243,12.48,garnet,10)
                drum(u,12.01+.085*cos(j*2.1),6.13,.251,.122,gold,10)


def fit_out():
    lamps = []
    atrium(lamps)
    court.atrium(lamps)
    save('08aa_16a')
    for i,(x,y) in enumerate([(81.376,113.33),(92.61,113.33),(81.35,85.97),(92.6,85.97)]):
        guest(lamps,x,y,0 if i<2 else 180,i)
        court.suite(lamps,x,y,i)
        save(f'08aa_0{i+2}a')
    for room,x,y,l,a in [
            ('01e',87,99.65,18,0), ('01c',105.14,112.85,13.1,90),
            ('09c',13.66,84.54,33.2,90), ('09e',27.96,58.64,14.71,0),
            ('15a',40.3,116.49,21.66,90), ('15b',46.68,131.66,18.6,0)]:
        doors = {'01e':(81.36,92.61), '09e':(28.48,), '15a':(108.62,119.87)}
        vaulted(lamps,x,y,l,a,doors.get(room,()))
        save('08aa_'+room)
    for room,x,y in [
            ('01b',57,90.82), ('01d',103.42,101.33), ('06a',105.15,130.55),
            ('07a',69.36,132.64), ('08a',82.86,135.34), ('09a',28.49,88.1),
            ('09b',28.48,72.14), ('09d',15.44,61.26), ('11a',26.61,119.89),
            ('12a',26.61,132.28), ('13a',21.36,107.88), ('14a',48.37,146.1)]:
        if room not in ('13a','14a'):
            crystal(lamps,x,y,3.26 if room!='06a' else 4,2.24)
        court.detail(lamps,room)
        save('08aa_'+room)
    drydock.hangar(lamps)
    save('08aa_10a')
    rig('08aa', lamps)
