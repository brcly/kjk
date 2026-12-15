"""Finish the Upper City market canopies and the barrel roofs behind them."""
from math import cos, sin, pi, tau
import numpy as np

from buildings import strip
from district import (
    belt, block, brass, bronze, brushed, frame, iron, lamp, metal,
    pane, quad, rim, shade, sweep,
)
from portals import alloy, litglass, oxide, porcelain, shadow, slate

# Softer than the arcade lamps below. Keep the roof outline against the sky.
honey = lamp("e09952")
frost = lamp("81c4d2")
aubergine = metal("382f41")
gilt = metal("c3925f")
enamel = metal("736073")


def fanlights(x, y, front, width):
    """Close both ends of an arcade with a fluted fan and turned centre."""
    for end in (-1, 1):
        # End elevation in canopy coordinates. The fan shares the centre
        # and spring line of the barrel in buildings.arcade.
        def point(d, z, relief):
            return (x + front * end * (width * .5 + relief), y - front * d, z)

        def panel(a, b, c, d, colour):
            if end < 0:
                quad(a, b, c, d, colour)
            else:
                quad(d, c, b, a, colour)

        def arc(r, angle, relief):
            return point(-.84 + r*cos(angle), 3.70 + r*sin(angle), relief)

        def band(r, R, a, b, depth, colour, steps=40, slope=0.):
            for t in range(steps):
                u, v = a+(b-a)*t/steps, a+(b-a)*(t+1)/steps
                panel(arc(r,u,depth), arc(R,u,depth+slope),
                      arc(R,v,depth+slope), arc(r,v,depth), colour)

        # Recessed metal tympanum and stepped bezel. The hub laps the
        # horizontal sill and the spring line of the curved pier.
        for r, R, depth, slope, finish in [
            (0., 2.86, .136, 0., shade),
            (2.82, 3.066, .11, .036, brushed),
            (2.72, 2.82, .183, -.073, rim),
            (2.60, 2.72, .183, 0., enamel),
            (2.54, 2.60, .164, .019, brass),
            (2.49, 2.54, .17, 0., honey),
            (2.37, 2.49, .142, .028, bronze),
        ]:
            band(r, R, 0., pi/2, depth, finish, slope=slope)

        for j in range(12):
            a = j*pi/24
            b = a+pi/24
            # Dark blades with a polished leading edge. The alternate
            # insets terminate before the outer rim.
            band(.83, 2.36, a+.013, b-.023, .15, aubergine, 4, .012)
            band(.8, 2.41, a, a+.017, .19, gilt, 2, .014)
            band(.8, 2.41, a+.017, a+.036, .17, bronze, 2)
            band(1.01, 1.62+.53*(j%2), a+.057, a+.077, .171,
                 honey if j%2 else rim, 2)
        for r, R, dep, slope, finish in [
            (0., .26, .298, -.02, gilt), (.26, .32, .278, -.03, honey),
            (.32, .58, .248, 0., iron), (.58, .63, .248, 0., frost),
            (.63, .74, .248, .048, bronze), (.74, .83, .296, -.01, rim),
            (.83, .89, .286, -.146, frame),
        ]:
            band(r, R, 0., tau, dep, finish, 64, slope)
        for j in range(12):
            band(.38, .52, j*pi/6, j*pi/6+.31, .26, gilt, 3)
        for z, h, depth, finish in [
            (3.29,.27,.065,iron), (3.32,.043,.076,gilt),
            (3.50,.023,.078,honey), (3.56,.11,.131,brushed),
        ]:
            panel(point(-.71,z,depth),point(2.03,z,depth),
                  point(2.03,z+h,depth),point(-.71,z+h,depth),finish)

        # Roll the rear corner down into the supporting pier. The narrow
        # channel and its bevels stay within the existing post footprint.
        def quarter(t,r,depth):
            return point(-.84-r*cos(t), 5.46+r*sin(t), depth)

        for inner, outer, dep, finish in [
            (0.,.88,.085,frame), (.88,1.03,.095,alloy),
            (1.03,1.105,.11,bronze), (1.105,1.14,.129,honey),
            (1.14,1.28,.115,enamel),
        ]:
            for j in range(24):
                t = j*pi/48
                T = (j+1)*pi/48
                panel(quarter(t,inner,dep),quarter(T,inner,dep),
                      quarter(T,outer,dep),quarter(t,outer,dep),finish)
            panel(point(-.84-outer,3.64,dep),point(-.84-inner,3.64,dep),
                  quarter(0,inner,dep),quarter(0,outer,dep),finish)
        for d,w,dep,colour in [(-1.33,.28,.224,iron),(-1.33,.13,.233,gilt),
                               (-1.33,.047,.24,frost)]:
            panel(point(d-w/2,.33,dep),point(d+w/2,.33,dep),
                  point(d+w/2,2.79,dep),point(d-w/2,2.79,dep),colour)


def vault(left, right, side, bays):
    """Bay widths follow the old abutments. Two elevations share a ridge."""
    # +d projects outward from the axis of the 15 m barrel. Local u runs
    # right when seen from the street on either side of the building.
    def world(u, d, z):
        return ((left+right)*.5-side*u, 67.5+side*d, z)

    span = (right-left)/bays
    start = (left-right)*.5
    sill = 4.62
    head = 7.74
    # Shallow projection over the stock shell, a continuous drip moulding
    # and a lower band of louvres above the original retaining wall.
    profile = [
        (14.55,2.91,None), (14.98,3.02,iron), (15.06,3.14,brushed),
        (15.06,3.49,enamel), (15.08,3.55,brass), (15.08,3.64,bronze),
        (14.78,3.72,iron), (14.65,4.07,shade), (15.02,4.14,bronze),
        (15.20,4.25,alloy), (15.22,4.48,frame), (15.22,4.55,gilt),
        (15.05,sill,iron), (14.55,sill,shade),
    ]
    # Return the outer edges into the old hull. Use the same list for
    # the mullions, so raking shots can't see through the end bays.
    roof = [
        (13.11,head,None), (14.10,head,iron), (14.28,7.87,bronze),
        (14.28,7.99,rim), (14.17,8.17,alloy), (13.68,8.28,frame),
        (13.45,8.36,brass), (13.11,8.67,iron),
    ]
    # Low panels sit in the recess above the plinth. Keep their outer
    # edge inside the existing 15 m footprint even at the brass trim.
    for i in range(bays):
        a = start+i*span+.26
        b = a+span-.52
        sweep(world,a,b,[(14.0,.64,None),(14.85,.71,iron),
                         (14.85,.89,alloy),(14.73,.99,bronze),
                         (14.73,2.39,aubergine),(14.94,2.48,iron),
                         (14.94,2.74,frame),(14.69,3.15,alloy)])
        belt(world,a,b,2.62,.035,14.949,.05,gilt)
        for j in range(3):
            mid=a+(b-a)*(j+.5)/3
            hw=(b-a)/6-.094
            block(world,mid-hw,mid+hw,1.10,1.17,14.79,.12,frame)
            pane(world,mid-hw+.07,mid+hw-.07,1.18,.99,14.801,iron)
            for n in range(5):
                belt(world,mid-hw+.10,mid+hw-.10,1.24+n*.184,.082,14.86,.067,enamel)
            if j==1:
                pane(world,mid-.41,mid+.41,2.66,.052,14.958,frost)
        for u in (a,b):
            block(world,u-.112,u+.112,.86,2.18,14.99,.85,bronze)
            pane(world,u-.038,u+.038,1.52,.88,14.998,honey)

    def depth(z):
        return 14.62-.426*(z-sill)

    def jamb(t, d, z):
        return world(t,depth(z)+d,z)

    # Continuous curved roof with a raised ridge and a ventilation slot.
    def skin(lo, hi, t0, t1, radius, material, count):
        strip([[(*world(u,radius*cos(t),radius*sin(t)),u+53,15.*t)
                for u in (lo,hi)] for t in np.linspace(t0,t1,count+1)], material)

    for i in range(bays):
        a = start+i*span
        b = a+span
        sweep(world,a,b,profile)
        sweep(world,a,b,roof)
        for z in (3.76,3.87,3.98):
            belt(world,a,b,z,.037,14.92,.26,brushed)
        pane(world,a+.31,b-.31,4.32,.054,15.228,honey)
        pane(world,a+.37,b-.37,7.905,.032,14.291,frost)
        # A slightly inclined ribbon of glazing. Give each suite a stable
        # offset in the procedural window shader. Leave dark transoms.
        panes = max(3,round(span/1.35))
        pitch = (span-.48)/panes
        offset = (round(left)+i*5+2)*1.33
        strip([[(*world(u,depth(z),z),offset+(u-a-.24)*1.33/pitch,
                 .09+(z-sill)*2.66/(head-sill)) for u in (a,b)]
               for z in (sill,head)],litglass)
        for j in range(panes+1):
            u = a+.24+j*pitch
            size = .063 if j%3==0 else .038
            block(jamb,u-size,u+size,sill,head-sill,.248,.32,bronze)
            pane(jamb,u-.017,u+.017,sill,head-sill,.252,brushed)
        for z in (5.07,7.26):
            belt(jamb,a,b,z,.061,.103,.14,frame)

        skin(a,b,.577,pi/2,15.24,slate,42)
        for t0,t1,finish in [(.577,.636,oxide),(.636,.758,porcelain),
                             (.758,.808,oxide),(.808,.932,shadow),
                             (.932,1.32,porcelain),(1.32,pi/2,oxide)]:
            skin(a+.08,b-.08,t0,t1,15.34,finish,16)
        for t in np.linspace(.818,.92,7):
            skin(a+.09,b-.09,t,t+.005,15.39,oxide,2)
        for t in (.619,.757,.794,.931,1.013,1.315):
            skin(a+.08,b-.08,t,t+.008,15.405,slate,2)

    # Deep curved reveals between bays. Round off all four corners where
    # the canted glass meets the sill and lintel.
    for i in range(bays+1):
        u = start+span*i
        for sign in (-1,1):
            if (i==0 and sign<0) or (i==bays and sign>0):
                continue
            for z, dz in [(sill,1.),(head,-1.)]:
                def corner(t,r):
                    h=z+dz*(.53-r*cos(t))
                    return world(u+sign*(.68-r*sin(t)), depth(h)+.281,h)
                for j in range(12):
                    t=j*pi/24
                    for r,R,finish in [(.43,.48,rim),(.48,.54,frame)]:
                        quad(corner(t,r),corner(t,R),corner(t+pi/24,R),
                             corner(t+pi/24,r),finish,True)
        block(jamb,u-.151,u+.151,sill,head-sill,.389,.97,alloy)
        pane(jamb,u-.073,u+.073,sill,head-sill,.396,bronze)
        pane(jamb,u-.024,u+.024,sill+.18,head-sill-.36,.402,honey)
        skin(u-.125,u+.125,.577,pi/2,15.46,oxide,42)
        for f in (u-.125,u+.125):
            for j in range(40):
                def edge(k,r):
                    t=.577+(pi/2-.577)*k/40
                    return world(f,r*cos(t),r*sin(t))
                quad(edge(j,14.72),edge(j,15.46),edge(j+1,15.46),edge(j+1,14.72),frame,True)
    for u in (start,-start):
        for section in (profile,roof):
            for (d,z,_),(D,Z,_) in zip(section,section[1:]):
                quad(world(u,d,z),world(u,D,Z),world(u,D-1.24,Z),world(u,d-1.24,z),frame,True)


def clerestory(left, right, side):
    """A low, bowed upper storey between the two higher barrel roofs."""
    mid = (left+right)*.5
    half = (right-left)*.5
    # The ends curve back into the abutments. Taper each band towards
    # the crown to leave the silhouette of the towers unobstructed.
    def wall(u,d,z):
        bow = 1.28*(1.-(u/half)**2)
        return (mid-side*u,67.5+side*(d+bow),z)

    profile = [
        (6.4,8.25,None),(8.21,8.64,shadow),(8.45,8.93,slate),
        (8.48,9.14,oxide),(8.40,9.28,porcelain),(7.94,9.38,shadow),
        (7.94,10.97,litglass),(8.21,11.02,shadow),(8.18,11.19,oxide),
        (8.04,11.36,porcelain),(7.72,11.51,porcelain),(7.07,11.58,oxide),
        (6.92,11.68,shadow),(6.72,11.76,slate),(5.14,11.87,slate),
        (3.12,11.77,oxide),(.0,11.62,shadow),
    ]
    bays = round(half/2.)
    pitch = 2*half/bays
    for i in range(bays):
        l = -half+pitch*i
        r = l+pitch
        for (d,z,_),(D,Z,finish) in zip(profile,profile[1:]):
            strip([[(*wall(u,q,h),u+mid,(h-9.38)*1.33+.36)
                    for u in np.linspace(l,r,9)] for q,h in ((d,z),(D,Z))],finish)
        for j in range(3):
            u=l+pitch*j/3
            block(wall,u-.044,u+.044,9.37,1.61,8.062,.16,bronze)
        belt(wall,l+.14,r-.14,9.03,.053,8.50,.072,honey,8)
        belt(wall,l+.14,r-.14,11.086,.031,8.23,.064,gilt,8)
    for u in np.linspace(-half,half,bays+1):
        block(wall,u-.114,u+.114,9.26,1.79,8.31,.46,alloy)
        pane(wall,u-.038,u+.038,9.46,1.31,8.32,iron)
    # Close the ends with broad returns against the abutments.
    for u in (-half,half):
        for (d,z,_),(D,Z,_) in zip(profile,profile[1:]):
            quad(wall(u,d,z),wall(u,D,Z),wall(u,0.,Z),wall(u,0.,z),frame,True)


def shoulder(x, inward, side):
    """Turn the 15 m roof down into the smaller vault over the passage."""
    # Axial displacement from the old end wall, radius in metres, finish.
    # A rounded lip and an inset brass ring cover the stepped end faces.
    rings = [
        (-.16, 14.71, None), (-.16, 15.39, slate),
        (-.06, 15.48, oxide), (.08, 15.47, porcelain),
        (.23, 15.36, porcelain), (.34, 15.18, oxide), (.40, 14.93, slate),
        (.48, 14.86, slate), (.49, 14.81, shadow), (.63, 14.68, shadow),
        (.74, 14.66, oxide), (.88, 14.53, porcelain), (1.17, 14.18, oxide),
        (1.32, 13.96, slate), (1.45, 13.82, slate), (1.62, 13.67, oxide),
        (1.86, 13.54, porcelain), (2.05, 13.39, porcelain),
        (2.09, 13.27, shadow), (2.19, 13.16, shadow),
        (2.31, 13.12, oxide), (3.49, 12.04, slate),
        (3.61, 12.05, oxide), (3.81, 12., oxide), (3.91, 11.06, shadow),
    ]
    angles = np.linspace(.251, pi/2, 48)

    def vertex(u,r,t):
        return (x+inward*u,67.5+side*r*cos(t),r*sin(t))

    for lower, upper in zip(rings,rings[1:]):
        pair = (lower,upper) if side*inward<0 else (upper,lower)
        strip([[(*vertex(u,r,t),r+u,t*13.) for u,r,_ in pair]
               for t in angles],upper[2])
        u,r,_ = lower
        v,R,_ = upper
        quad(vertex(u,r,angles[0]),vertex(v,R,angles[0]),
             vertex(v,R-1.,angles[0]),vertex(u,r-1.,angles[0]),iron,True)
    for u,r,w,colour in [(.64,14.73,.05,honey),(1.19,14.24,.09,gilt)]:
        for t,T in zip(angles,angles[1:]):
            quad(vertex(u,r,t),vertex(u,r+w,t),
                 vertex(u,r+w,T),vertex(u,r,T),colour,True)
