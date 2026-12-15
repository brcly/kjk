"""Upper City North. Follow the original vaults and tower shoulders in deck space."""

from math import cos, pi, radians, sin
from random import Random

import district as d
from cantina import bronze, finish, ink, marine, nickel
import frontage
from foundry import frame, shine
from spires import spire


shell = finish("73606a")
trim = finish("574652", 1)
shadow = finish("1e202d")
gasket = finish("302939")
soft = finish("c3dfce", 3)
honey = finish("f3ae6d", 3)
mist = finish("70babc", 3)
# The same unwrapped metal finishes as the barrel vaults in Upper City South.
plating = {shell: -11.74, trim: -11.4, gasket: -11.12}


def straight(x):
    return 0.


def shoulder(x):
    # The flat central section gives way to a rounded return at the ends.
    return -max(0., abs(x)-25.7)**2*.03


def skin(left, right, profile, curve=straight):
    """Sweep a section described by (height, projection, finish up to this point)."""
    for (z, v, _), (h, w, mat) in zip(profile, profile[1:]):
        corners = [d.world(u, y+curve(u), h0)
                   for u,y,h0 in ((left,v,z),(right,v,z),(right,w,h),(left,w,h))]
        if mat in plating:
            uv = [(u+43, h0-.23*y) for u,y,h0 in
                  ((left,v,z),(right,v,z),(right,w,h),(left,w,h))]
            d.panel(corners, plating[mat], uv)
        else:
            d.quad(*corners, mat)


def clerestory(left, right, count, z, v, height, rake, curve=straight):
    """Match South's parallax glazing. Map one shader aperture to each bay."""
    step = (right-left)/count
    start = round(abs(left)*3+z)
    for i in range(count):
        a, b = left+i*step, left+(i+1)*step
        corners = [d.world(u, v+curve(u)-t*rake, z+t*height)
                   for u, t in ((a,0), (b,0), (b,1), (a,1))]
        uv = [(1.33*(start+i+k), 2.84*(t*.83+.085)) for k,t in ((0,0),(1,0),(1,1),(0,1))]
        d.panel(corners, -13.34, uv)
        # Return the jamb to the glass on each side of the raised rib.
        for u in ((a,b) if i==count-1 else (a,)):
            depth = .19 if i%4==0 else .103
            for offset, w, mat in [(depth, .046, trim), (depth+.014, .014, bronze)]:
                skin(u-w, u+w, [(z,v+offset,None),(z+height,v+offset-rake,mat)],curve)
            for side in (-.046,.046):
                y = v+curve(u)
                d.quad(d.world(u+side,y,z),d.world(u+side,y+depth,z),
                       d.world(u+side,y+depth-rake,z+height),d.world(u+side,y-rake,z+height),ink,True)


def eaves(left, right, z, v, curve=straight):
    count = round((right-left)/.49)
    for i in range(count):
        a = left+(right-left)*i/count
        b = left+(right-left)*(i+1)/count
        skin(a, b, [(z-.42, v-1.5, None), (z-.42, v-.12, gasket),
                    (z-.34, v, bronze), (z-.28, v, trim), (z-.26, v-.07, ink),
                    (z-.1, v-.07, ink), (z-.08, v, trim), (z, v, shell)], curve)
        skin(a+.033, b-.033, [(z-.24, v-.052, None), (z-.125, v-.052, soft)], curve)


def vault(x, width, bays, v, shop=False):
    """Barrel cladding over the showroom ramp and both faces of the viaduct."""
    left, right = x-width/2, x+width/2
    z = 3.67
    eaves(left, right, z, v)
    # Hold the barrel back on the steep little showroom roof.
    rake = .79 if shop else .18
    sill = v-(.82 if shop else .39)
    crown = sill-rake
    profile = [(z, v, None), (3.89, v-.04, shell), (4.03, v-.1, trim),
               (4.08, sill, shadow), (5.97, crown, shadow),
               (6.03, crown+.25, bronze), (6.16, crown+.25, trim)]
    if shop:
        profile.extend([(6.49, v-1.6, shell), (7.32, v-2.13, shell),
                        (7.42, v-2.22, gasket), (7.47, v-2.27, bronze),
                        (8.25, v-2.84, shell), (9.1, v-3.74, trim),
                        (9.21, v-3.9, gasket), (10.06, v-5.14, shell),
                        (10.57, v-6.2, shell), (11., v-7.45, trim), (11., v-9.8, ink)])
    else:
        profile.extend([(6.48, v-.34, shell), (7.5, v-.41, shell),
                        (7.59, v-.46, bronze), (7.68, v-.55, gasket),
                        (8.8, v-.74, shell), (9.93, v-.97, shell),
                        (10.17, v-1.12, trim), (10.27, v-1.27, gasket),
                        (11.82, v-1.8, shell), (12.55, v-2.21, shell),
                        (13., v-2.56, trim), (13.05, v-3.82, shadow)])
    rib = [(h, t+.13, trim) for h, t, _ in profile]
    for j in range(bays):
        a = left+j*width/bays
        b = a+width/bays
        skin(a, b, profile)
        clerestory(a+.2, b-.2, 7, 4.1, sill+.04, 1.85, rake)
        for u in (a, b-.14):
            skin(u, u+.14, rib)
            # Close the raised seam against the vault at both ends of each bay.
            for (h, t, _), (k, w, _) in zip(profile, profile[1:]):
                for edge in (u, u+.14):
                    d.quad(d.world(edge, t, h), d.world(edge, t+.13, h),
                           d.world(edge, w+.13, k), d.world(edge, w, k), trim, True)
    for u in (left, right):
        end_cap(u, profile, v-11)
    # Return the fascia under the old concrete soffit.
    d.box(x, v-1.94, 3.189, width, 3.62, .069, gasket, .03)
    for j in range(bays):
        u = left+(j+.5)*width/bays
        d.box(u, v-1.7, 3.161, width/bays-.66, 1.98, .031, trim, .17)
        d.box(u, v-.83, 3.141, width/bays-1.07, .092, .024, honey)


def end_cap(x, profile, back, curve=straight):
    for (h, t, _), (k, w, _) in zip(profile, profile[1:]):
        if k>h:
            d.quad(d.world(x, t+curve(x), h), d.world(x, back, h),
                   d.world(x, back, k), d.world(x, w+curve(x), k), gasket, True)


def wall_light(x, v, colour):
    """Small fluted panels under the eaves, set into the existing walls."""
    d.box(x, v-.42, .17, 1.84, 1.15, 2.69, trim, .13, .045)
    d.box(x, v+.14, .31, 1.55, .12, 2.41, gasket, .044)
    for s in (-1, 1):
        for i in range(4):
            d.box(x+s*(.24+.13*i), v+.216, .45, .064, .064, 2.12, bronze, .018)
    d.box(x, v+.25, .78, .28, .24, 1.48, bronze, .08, .034)
    d.box(x, v+.36, .9, .136, .066, 1.24, colour, .028)


def skyline():
    """Continue South's skyline beyond the ends of the road, clear of the sunset."""
    def ribbon(rows, mat):
        for lo, hi in zip(rows, rows[1:]):
            for i in range(len(lo)-1):
                points = lo[i], lo[i+1], hi[i+1], hi[i]
                d.panel([p[:3] for p in points], mat, [p[3:] for p in points])

    # Keep this sequence independent of the counters and the South skyline.
    rng = Random(299)
    for x,y,r,h,angle in [
            (26,47,9,49,68), (56,16,12,58,61), (86,24,7,38,95),
            (120,-19,12,65,58), (174,12,8,47,109), (184,-24,8,62,93),
            (-22,66,13,65,19), (-66,80,8,37,6), (-62,123,11,57,4),
            (7,170,12,48,-44), (34,241,13,60,-57), (82,266,8,41,-75),
            (171,257,14,55,-104), (228,256,9,64,-110),
            (285,42,9,61,157), (316,68,10,49,162), (346,86,7,42,169),
            (362,110,8,53,171), (320,133,12,59,202), (283,164,7,46,210)]:
        spire(x, y, r, h, radians(angle), False, ribbon, rng)


def collar(side, shop):
    """Round the two stepped transitions between the central and outer vaults."""
    x = side*14.1
    v = 4.41 if shop else 5.19
    height = 9.27 if shop else 14.92
    # A segmented metal return follows the slope of the original roof.
    def at(t, r, a):
        return d.world(x+r*sin(a), v+r*cos(a)-t*t*(6.38 if shop else 4.9), 3.18+t*height)
    for j in range(22):
        lo, hi = j/22, (j+1)/22
        r = 1.22 if j in (0,5,12,18) else 1.14
        for i in range(-14,14):
            a, b = i*pi/21, (i+1)*pi/21
            pts = [at(lo,r,a),at(lo,r,b),at(hi,r,b),at(hi,r,a)]
            uv = [(a,lo*height),(b,lo*height),(b,hi*height),(a,hi*height)]
            code = -11.76 if abs(i+.5)>3 else -11.27
            if abs(i+.5)==3.5:
                code = -11.94
            d.panel(pts,code,uv)
            if j in (0,5,12,18):
                for t in (lo,hi):
                    d.quad(at(t,r,a),at(t,r,b),at(t,1.14,b),at(t,1.14,a),bronze,True)
        # Turn both sides of the collar back into the old shell.
        for s in (-1, 1):
            a = s*14*pi/21
            def inner(t):
                return d.world(x+s*1.02,v-5.4-t*t*(6.38 if shop else 4.9),3.18+t*height)
            d.quad(at(lo,r,a),inner(lo),inner(hi),at(hi,r,a),trim,True)
        if j==21:
            for i in range(-14,14):
                d.quad(at(hi,r,i*pi/21),at(hi,r,(i+1)*pi/21),
                       at(hi,0,0),at(hi,0,0),trim,True)
    d.box(x,v-1.51,-12.,2.25,4.86,15.34,trim,.87,.047)
    d.box(x,v+.91,.37,.85,.12,2.31,ink,.057)
    for u in (-.21,0,.21):
        d.box(x+u,v+.986,.54,.065,.063,1.99,honey,.026)



def passage():
    # The viaduct is asymmetric. Centre the visible metalwork on the actual
    # pedestrian opening on the left and stop short of the frame.
    for x in (-7.93, 4.04):
        d.box(x,-1.45,.018,.53,1.84,3.13,trim,.19,.041)
        d.box(x,-.74,.22,.38,.47,2.66,ink,.095)
        d.box(x,-.49,.48,.089,.064,2.13,soft,.027)
    d.box(-1.94,-.98,2.97,12.39,1.04,.17,bronze,.08)
    d.box(-3.71,-.45,3.,7.98,.064,.054,mist)
    for x in (-11.53, 8.86):
        d.arch(x,-1.52,.048,3.05,2.85,.21,.96,trim)
        d.arch(x,-1.01,.064,2.79,2.69,.054,.07,bronze)
        d.box(x,-1.87,.21,2.68,.42,2.34,gasket,.168)
        for j in range(10):
            h=.64+.157*j
            d.box(x,-1.58,h,2.31,.22,.105,trim,.041)
        for s in (-1,1):
            d.box(x+s*.79,-1.45,.44,.149,.17,1.89,bronze,.044)
            d.box(x+s*.79,-1.358,.65,.046,.026,1.47,honey)



def viaduct(lights, rear):
    frame(112.5, 142.5 if rear else 120, 0, 180 if rear else 0)
    vault(0, 26.45, 5, 1.26)
    passage()
    # Follow the long stepped shoulder visible west of the junction.
    vault(58.74 if rear else -58.74, 41.98, 8, 5.41)
    # Both passages are offset to the left when viewed from the street.
    wall_light(5.68, -2.13, mist)
    wall_light(-8.86, -1.54, mist)
    for s in (-1, 1):
        # Keep the higher flanks, with their second row of clerestories.
        x = s*26.25
        vault(x, 22.34, 4, 5.36)
        collar(s, False)
        shine(lights, s*4.4, 1.02, 3.04, [.7, .46, .28], 6.6)


def parts_window(side, lights):
    """Recessed parts showroom on the two blind walls beside the ramp."""
    x = side*5.84
    d.box(x,-2.93,.03,4.16,.88,3.08,trim,.21,.038)
    d.box(x,-2.48,.18,3.89,.21,2.74,ink,.09)
    d.arch(x,-2.33,.07,4.08,2.94,.16,.29,bronze)
    d.arch(x,-2.174,.09,3.87,2.81,.044,.061,soft)
    d.box(x,-2.02,.064,3.94,.92,.67,gasket,.16,.046)
    d.box(x,-2.03,.68,4.02,.96,.106,bronze,.11,.018)
    for j in range(3):
        h = .798+.604*j
        d.box(x,-2.11,h,3.47,.51,.062,bronze,.026)
        d.box(x,-2.11,h+.512,3.24,.06,.044,honey)
        for i in range(7):
            u = x+(i-3)*.464
            if (i+j)%3==0:
                d.box(u,-2.09,h+.063,.364,.31,.265,d.brushed,.036,.015)
                d.face(u,-1.927,h+.123,.29,.123,ink)
                d.face(u-.075,-1.919,h+.149,.074,.042,mist)
            else:
                d.can(u,-2.077,h+.064,.14,.27+.068*((i+j)%3),d.copper if i%2 else d.brushed,i%3==0)
    for i in range(9):
        d.face(x+(i-4)*.38,-1.551,.225,.29,.265,trim)
    for i in (-1,1):
        d.box(x+i*1.75,-2.09,.78,.1,.56,1.82,trim,.035)
    shine(lights,x,-1.38,2.,[1.03,.44,.16],4.63)



def showroom(lights):
    frame(112.5, 74.5, 0, 180)
    vault(0, 26.27, 5, 1.12, True)
    vault(58.74, 41.98, 8, 5.51, True)
    for s in (-1, 1):
        vault(s*26.25, 22.34, 4, 5.14, True)
        collar(s, True)
        parts_window(s, lights)
        shine(lights, s*3.93, 1., 3., [.83, .46, .23], 6.1)
        frame(112.5-s*5.84, 71.03, -.117, 180)
        frontage.nameplate(4.18, 0 if s<0 else 3)
        frame(112.5, 74.5, 0, 180)
    d.arch(0, -2.96, .035, 7.54, 3.044, .163, .61, trim)
    d.arch(0, -2.632, .053, 7.32, 2.91, .05, .074, honey)


def lantern(side):
    """A vertical window well between the existing upper leaves of the tower."""
    # Measured shoulder in elevation. Each row gives height, inside and outside
    # edges, then the setbacks at those edges, narrowing with the host shell.
    levels = [(15.,11.7,22.,-5.91,-5.9), (19.,11.25,22.4,-5.91,-5.9),
              (26.,10.1,22.6,-5.92,-5.91), (34.,9.1,22.25,-5.92,-5.91),
              (42.,8.45,21.53,-5.92,-6.07), (49.,7.72,20.12,-5.92,-6.43),
              (57.,6.41,18.05,-5.98,-7.76), (65.,5.27,15.24,-6.41,-8.89),
              (74.,4.18,11.2,-7.7,-10.42), (82.,3.1,6.51,-9.5,-11.01),
              (86.,2.54,3.27,-10.8,-11.32)]
    # Fold the brushed metal edges into the wall on both sides of the glass.
    courses = [(-.135,-1.47,None),(-.115,.64,-7.41),(-.068,.93,-7.86),
               (-.039,.94,-7.24),(-.026,.89,-7.78),(0,.46,-7.11),
               (.5,.47,-13.2),(1,.46,-13.2),(1.025,.94,-7.13),
               (1.064,.98,-7.76),(1.098,.82,-7.43),(1.15,-1.65,-7.22)]
    def vertex(row, t, depth):
        h, l, r, a, b = row
        x = l+(r-l)*t
        v = a+(b-a)*t+depth+.88*t*(1.-t)
        return d.world(side*x, v, h), (t*(r-l)+(48 if side>0 else 27), h-14.9)
    for bottom, top in zip(levels, levels[1:]):
        for (a,v,_), (b,w,code) in zip(courses, courses[1:]):
            verts = [vertex(bottom,a,v),vertex(bottom,b,w),vertex(top,b,w),vertex(top,a,v)]
            if side<0:
                verts.reverse()
            p, uv = zip(*verts)
            d.panel(p, code, uv)
    for row in (levels[0],levels[-1]):
        for (a,v,_), (b,w,_) in zip(courses, courses[1:]):
            d.quad(vertex(row,a,v)[0], vertex(row,b,w)[0],
                   vertex(row,b,-2.)[0], vertex(row,a,-2.)[0], trim, True)


def reveal(rim):
    """Carry the entrance ribs back to the old lintel like the South plaza."""
    for k in range(4):
        depth = -.44-k*1.16
        radius = 4.96-.164*k
        height = 6.94-.44*k
        for side in (-1,1):
            def pt(t, r, y):
                return d.world(side*(radius+r)*cos(t), depth+y, 5.83+(height+r)*sin(t))
            bands = [(.46,.12,None),(.08,.12,trim),(-.02,.04,bronze),
                     (-.04,-.045,rim),(.02,-.17,bronze),(.22,-.21,trim),
                     (.22,-1.11,gasket)]
            for (a,v,_),(b,w,c) in zip(bands,bands[1:]):
                p, q = pt(0,a,v), pt(0,b,w)
                d.quad(d.world(side*(radius+a),depth+v,.008),
                       d.world(side*(radius+b),depth+w,.008),q,p,c,True)
                for i in range(1,33):
                    r, t = pt(i*pi/64,a,v),pt(i*pi/64,b,w)
                    d.quad(p,q,t,r,c,True)
                    p,q=r,t



def portal(lights, lift):
    # Splay the ribs around the original pointed opening. The front edge
    # follows the arch in elevation, then recedes along the crown.
    rim = mist if lift else honey
    reveal(rim)
    course = [(0, -.17, None), (.02, .14, gasket), (.09, .22, bronze),
              (.18, .25, trim), (.23, .2, shadow), (.27, .2, rim),
              (.31, .29, bronze), (.53, .37, shell), (.85, .36, shell),
              (.95, .27, trim), (1., .14, bronze), (1.06, -.27, gasket)]
    for s in (-1, 1):
        def section(t, r, v):
            return d.world(s*(4.98+r)*cos(t), v, 6.03+(7.06+r)*sin(t))
        for (r, v, _), (q, w, mat) in zip(course, course[1:]):
            a, b = section(0, r, v), section(0, q, w)
            d.quad(d.world(s*(4.98+r), v, .01), d.world(s*(4.98+q), w, .01),
                   b, a, mat, True)
            for i in range(1, 33):
                c, e = section(i*pi/64, r, v), section(i*pi/64, q, w)
                d.quad(a, b, e, c, mat, True)
                a, b = c, e
        # Narrow fluted inset echoes the metalwork above the South plaza.
        for i in range(6):
            h = 6.34-.21*i-.087*i*i
            x = s*(.24+i*.46)
            # The recess steps out above the lintel. Keep the feet seated.
            d.box(x, -4.94, 4.09, .42, .57, .15, bronze, .052)
            d.box(x, -4.91, 4.23, .37, .46, h, trim, .09)
            d.face(x, -4.66, 4.36, .19, h-.27, ink)
            d.face(x, -4.65, 4.55, .048, h-.62, rim)
        shine(lights, s*4.46, .67, 2.29, [.24, .54, .64] if lift else [.9, .52, .24], 6.6)


def tower(lights, lift):
    frame(221.25, 126 if lift else 67.5, 0, 0 if lift else 180)
    portal(lights, lift)
    # The broad unbroken surfaces of the upper towers stay exposed.
    profile = [(2.86, -3.04, None), (3.25, -3.08, trim), (3.35, -3.19, bronze),
               (3.45, -3.21, shell), (5.1, -3.21, shell), (5.23, -3.28, gasket),
               (5.34, -3.3, trim), (5.57, -3.42, shell), (6.44, -4.13, shell),
               (6.56, -4.26, bronze), (6.68, -4.38, ink), (8.74, -6.43, gasket),
               (8.81, -6.36, bronze), (9., -6.41, shell), (9.31, -6.82, trim),
               (9.41, -7.02, gasket), (9.49, -7.52, ink)]
    brow = [(11.51, -8.12, None), (11.74, -6.17, shadow),
            (11.89, -5.94, bronze), (12.06, -5.91, shell), (12.19, -6.26, trim),
            (13.86, -6.26, shadow), (13.93, -5.95, bronze), (14.57, -5.57, shell),
            (14.74, -5.56, trim), (14.89, -6.57, gasket)]
    for s in (-1, 1):
        lantern(s)
        a, b = sorted([s*11.02, s*37.])
        eaves(a, b, 2.86, -3.04, shoulder)
        end_cap(37*s, [(2.44, -3.14, None), *profile], -16, shoulder)
        end_cap(37*s, brow, -15, shoulder)
        clerestory(a, b, 26, 12.2, -6.21, 1.64, 0, shoulder)
        for i in range(6):
            left = a+(b-a)*i/6
            right = left+(b-a)/6
            for j in range(5):
                u = left+j*(right-left)/5
                skin(u, u+(right-left)/5, profile, shoulder)
                skin(u, u+(right-left)/5, brow, shoulder)
            skin(left, left+.135, [(z, v+.103, trim) for z, v, _ in profile], shoulder)
            for j in range(12):
                x = left+.22+j*(right-left-.34)/12
                skin(x, x+.085, [(6.73, -4.26, None), (8.67, -6.2, trim)], shoulder)


def checkpoint(lights):
    # The three blue seals and the slit lights remain the focus of the base.
    frame(112.5, 217.5)
    for s in (-1, 1):
        for i in range(3):
            u = s*(8.39+i*2.16)
            d.box(u, -.08, -.21, 1.82, 1.49, 14.47, marine, .36, .1)
            d.box(u, .59, 1.24, .83, .26, 11.51, shadow, .1)
            for j in range(6):
                d.face(u, .74, 1.47+j*.25, .63, .092, nickel)
            d.face(u, .738, 10.13, .16, 2.35, mist)
        for j in range(4):
            x = s*(20.25+10.5*j)
            clerestory(x-5.21, x+5.21, 11, 9.7, 4.14, 1.27, .03)
            for z in (9.48, 11.04):
                d.box(x, 3.89, z, 10.49, 1.69, .23, marine, .09)
        shine(lights, s*5.32, 1.11, 3., [.19, .44, .63], 6.)
    d.box(0, .47, 3.19, 15.57, 2.38, .42, marine, .19, .043)
    d.box(0, 1.5, 3.15, 13.92, .105, .09, soft)


def fit(room, lights):
    if room=='02g':
        showroom(lights)
        viaduct(lights, False)
    elif room=='02d':
        skyline()
    elif room=='02e':
        tower(lights, False)
        tower(lights, True)
    elif room=='03a':
        viaduct(lights, True)
    elif room=='01a':
        checkpoint(lights)
