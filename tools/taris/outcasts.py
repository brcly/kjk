"""The lift settlement, quarantine and the broken perimeter of the Undercity."""
from math import sin, cos, pi
import district as d
import wilds
from foundry import (
    amber, box, cable, cage, cloth, cold, copper, danger, dark, drum, frame,
    ice, nickel, ochre, pipe, quad, red, rig, rod, rust, save, shadow, shine,
    steel, warm, worn,
)

canvas = [cloth(c) for c in ('90462c', '655138', '753229', '56503b', '304449')]


def brazier(lamps, u, v):
    drum(u, v, 0, .41, .13, dark)
    drum(u, v, .11, .34, .6, rust, 20)
    for h in (.2, .46, .66):
        drum(u, v, h, .369, .046, steel)
    drum(u, v, .71, .31, .34, amber, 20)
    for i in range(15):
        a = 2*pi*i/15
        h = .43+.11*sin(i*27)
        drum(u+.34*sin(a), v+.34*cos(a), .69, .046, h, shadow, 5)
    drum(u, v, 1.03, .38, .088, dark)
    drum(u, v, 1.11, .31, .027, amber)
    shine(lamps, u, v, 1.38, warm, 6.8)


def cloth_roof(style, w):
    # Individually cut strips with droop, lapped seams and a torn valance.
    def point(s, t):
        h = 4.14-1.07*t-.44*sin(pi*t)-.24*cos(s*pi)+.043*sin(39*s+2*t)
        return d.world(w*s, 3.86*t-.41, h)
    for i in range(36):
        a, b = i/36-.5, (i+1)/36-.5
        col = canvas[(style+(i//9==1)+2*(i//6==5))%5]
        for j in range(8):
            t = j/8
            quad(point(a,t), point(b,t), point(b,t+.125), point(a,t+.125), col, True)
        def flap(x):
            u, v, h = point(x, 1)
            return u, v, h-.19-.16*cos(x*41)**2-.22*sin(72*x)**4
        quad(point(a,1), point(b,1), flap(b), flap(a), col, True)


def shelter(lamps, x, y, angle, style, z=1.5, dealer=False):
    frame(x, y, z, angle)
    w = 6.28 if dealer else 5.24
    cloth_roof(style, w)
    for s in [-1, 1]:
        u = s*(w*.5-.06)
        for v, h in [(0, 4.3), (3.37, 3.29)]:
            drum(u, v, -.19, .075, h+.18, worn)
            for k in [.12, 1.98, h-.46, h-.28]:
                drum(u, v, k, .11, .105, copper, 8)
            rod((u, v, h-.8), (u-.81*s, v, h-.29), .043, rust)
        rod((u, 0, 4.1), (u, 3.39, 3.06), .06, dark)
        cable((u, 3.38, 3.11), (u+.54*s, 1, .2), .23)
    rod((-w*.5, 3.38, 3.07), (w*.5, 3.38, 3.07), .04, nickel)
    for i in range(13):
        cx = w*((i+.5)/13-.5)
        box(cx, 0, -.16, w/13+.016, .18, 3.86+.18*sin(i*4), (rust, worn, pipe)[i%3])
        for j in range(3):
            box(cx+(j-1)*w/39, .105, .08, .04, .035, 3.5, steel if i%5==1 else dark)
    for h in [.35, 2.26, 3.55]:
        box(0, .16, h, w, .15, .12, dark)
    cable((-w*.49, 3.4, 3.1), (w*.49, 3.4, 3.1), .59, .018)
    for i in [-1, 0, 1]:
        cage(i*w*.31, 3.4, 2.18+.22*abs(i), .12, ice if dealer else amber)
    shine(lamps, 0, 2.81, 2.23, cold if dealer else warm, 5.9)
    for u in [-w*.41, w*.41]:
        box(u, .8, 0, .81, 1.03, .71, worn, .09, .047, 2)
        for k in [-.29, .29]:
            box(u+k, .8, .012, .057, 1.07, .74, ochre)
    if dealer:
        for h in [.79, 1.56, 2.19]:
            box(0, .41, h, 5.85, .64, .09, dark, .028, .018)
            box(0, .672, h-.032, 5.51, .06, .038, amber)
            for i in range(18):
                u = (i-8.5)*.302
                size = .25+.16*sin(i*13+h*8)
                drum(u, .48, h+.091, .117, size, [copper, nickel, worn][i%3])
                drum(u, .48, h+.091+size, .089, .053, dark)
        shine(lamps, 0, .96, 1.8, warm, 4.4)
    else:
        box(0, .88, .09, 2.92, 1.46, .25, dark, .22, .081)
        box(0, .88, .32, 2.87, 1.42, .19, canvas[style], .21, .074)
        box(-1, .93, .48, .58, 1.03, .19, canvas[1], .23, .078)
        brazier(lamps, w*.44, 2.74)


def line(lamps, p, q, sag, warn=False):
    frame(0, 0)
    cable(p, q, sag, .044, dark, 18)
    cable((p[0], p[1], p[2]-.18), q, sag*.59, .019, rust, 18)
    for i in range(1, 10):
        t = i/10
        u, v, h = (a+(b-a)*t for a,b in zip(p,q))
        h -= 4*sag*t*(1-t)
        drum(u, v, h-.14, .033, .18, shadow, 5)
        cage(u, v, h-.44, .113, red if warn else (ice if i%3==1 else amber))
        if i in (2, 5, 8):
            shine(lamps, u, v, h-.48, danger if warn else warm, 6.9)


def stack(lamps, x, y, z, height):
    frame(x, y, z)
    for i in range(4):
        s = 1 if i%2 else -1
        t = 1 if i<2 else -1
        rod((s*1.38,t*1.38,-1), (s*.96,t*.96,height), .137, rust)
        rod((s*1.32,t*1.32,.34), (s*.98,-t*.98,height*.68), .076, worn)
    for k, mat in enumerate([pipe, copper, worn]):
        drum((k-1)*.57, 0, -1, .26, height, mat, 10)
    drum(0, 0, height*.58, 1.91, .39, dark, 24)
    drum(0, 0, height*.6, 1.53, height*.4, rust, 24)
    for j in range(6):
        drum(0, 0, height*(.62+j*.067), 1.61, .104, ochre if j==4 else steel, 24)
    for k in range(8):
        u,v = 1.66*sin(k*pi/4),1.66*cos(k*pi/4)
        drum(u, v, height*.58, .059, height*.44, dark)
        if k%2==0:
            cage(u, v, height*1.01, .17, red)
    drum(.43, .62, height, .057, 3.67, nickel)
    cage(.43, .62, height+3.65, .083, red)
    shine(lamps, 0, 0, height*.53, cold, 9)


def fit_out():
    lamps = []
    # Keep the main approach to the lift, gate and quest actors open.
    shelter(lamps, 180, 173.1, 87, 1)
    shelter(lamps, 195, 186.2, -21, 2)
    shelter(lamps, 203.4, 164, -90, 0)
    stack(lamps, 205, 172, 1.5, 9.4)
    line(lamps, (180,-172,5.74), (204,-171,8.52), 1.78)
    line(lamps, (180,-163,5.84), (203,-165,5.62), .84)
    line(lamps, (195,-186,5.71), (205,-172,8.45), 1.51)
    save('04aa_04a')
    shelter(lamps, 229.85, 184.46, -44, 4, dealer=True)
    shelter(lamps, 219, 167, 90, 2)
    shelter(lamps, 224.6, 139.1, 162, 1)
    stack(lamps, 217, 156, 1.5, 7.44)
    line(lamps, (205,-172,9.4), (230,-184.5,5.72), 2.13)
    line(lamps, (217,-156,7.3), (229,-184,5.7), 1.62)
    line(lamps, (217,-156,7.25), (225,-139,5.68), 1.49)
    save('04aa_04b')
    shelter(lamps, 202.7, 134.6, 188, 3)
    shelter(lamps, 180, 141, 67, 2, 1.875)
    stack(lamps, 188, 128, 1.875, 6.51)
    line(lamps, (188,-128,7.5), (180,-141,6.02), 1.48, True)
    line(lamps, (203,-135,5.6), (204,-155,6.1), 1.17)
    save('04aa_04d')
    stack(lamps, 237.6, 189.3, 2.4, 10.53)
    line(lamps, (228,-198,6.38), (237.6,-189.3,9.67), .91)
    save('04aa_04r')
    wilds.fit_out(lamps)
    rig('04aa', lamps)
