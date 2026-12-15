"""Upper City duel arena. All surfaces are decorative, in game metres."""
from math import cos, sin, pi, tau, radians

import district as d
from cantina import (amber, blue, bronze, claret, gold, hall_crest, ink, jade, lathe, light,
                     marine, nickel, pearl, point, roundel, slate)


def sweep(profile, count=144, start=0., end=tau):
    lathe(200,100,profile,count,start,end)


def inlay(inner, outer, z, material, count=144, start=0., end=tau):
    sweep([(outer,z,None),(inner,z,material)],count,start,end)


def mat():
    # Work with the three concentric zones already painted on the arena.
    # Keep the inlays flush and the approaches free of props or barriers.
    roundel(lambda u,v,z:(200+u,100+v,.005+z),1.59,gold,slate,36)
    for r,w,c in [(1.66,.043,bronze),(2.8,.06,bronze),(2.96,.038,gold),
                  (6.23,.033,bronze),(6.52,.064,gold),(6.62,.12,ink),
                  (7.23,.089,bronze),(7.43,.037,gold),(9.02,.047,bronze),
                  (11.67,.08,nickel),(11.83,.04,bronze)]:
        inlay(r,r+w,.016,c)
    for i in range(48):
        a = i*tau/48
        col = blue if cos(a+.02)<0 else amber
        inlay(6.766,7.18,.016,marine if i%4 else bronze,5,a+.005,a+.126)
        inlay(6.832,6.924,.019,col if i%4 else gold,4,a+.012,a+.119)
        inlay(1.795,2.62 if i%3==0 else 2.22,.008,
              gold if i%3==0 else bronze,2,a-.011,a+.011)
        if i%3==0:
            for k in range(3):
                r = 7.72+k*.29
                inlay(r,r+.119,.019,gold if k==0 else bronze,4,a-.026,a+.026)


def canopy(lights):
    # Suspended crown and segmented lighting truss below the sloping dome.
    sweep([(2.98,8.54,None),(3.32,8.45,bronze),(3.57,8.31,marine),
           (3.65,8.225,gold),(3.79,8.225,pearl),(3.95,8.24,bronze),
           (4.09,8.38,ink),(4.13,8.61,gold)])
    roundel(lambda u,v,z:(200+u,100-v,8.49-z),3.27,pearl,ink,36)
    sweep([(8.72,8.07,None),(9.12,7.76,marine),(9.16,7.35,gold),
           (9.26,7.28,bronze),(9.43,7.28,pearl),(9.54,7.31,bronze),
           (10.42,7.31,ink),(10.54,7.34,gold),(10.63,7.53,marine),
           (10.72,7.79,bronze)])
    for i in range(32):
        a = i*tau/32
        col = blue if cos(a+.09)<0 else amber
        sweep([(9.57,7.33,None),(9.63,7.23,bronze),(10.27,7.23,marine),
               (10.36,7.33,bronze)],6,a+.011,a+.185)
        for j in range(3):
            t = a+.038+j*.044
            sweep([(9.75,7.22,None),(10.13,7.22,pearl if i%4==0 else col)],2,t,t+.028)
        if i%2==0:
            sweep([(4.09,8.44,None),(8.86,7.835,bronze)],2,a-.009,a+.009)
    for i in range(4):
        a = i*pi/2
        x,y,_ = point(200,100,a,6,0)
        col = (amber,pearl,blue,pearl)[i]
        # A stepped bezel around each original lens. Keep its centre open.
        lathe(x,y,[(.427,5.682,None),(.518,5.63,col),(.653,5.63,ink),
                   (.742,5.71,gold),(.742,5.91,marine),(.762,5.96,col),
                   (.762,6.09,bronze),(.94,6.18,ink),(.96,6.26,gold),
                   (.91,6.48,marine),(.766,6.63,bronze),(.766,7.72,ink),
                   (1.11,8.05,marine),(1.13,8.17,gold),(1.06,8.47,ink)],48)
        for k in range(16):
            t = k*tau/16
            lathe(x,y,[(.782,6.66,None),(.782,7.67,bronze)],2,t,t+.108)
        tint = ([2.26,1.11,.56],[1.78,1.86,2.02],[.57,1.36,2.43],[1.88,1.82,1.55])[i]
        light(lights,(x,y,5.52),tint,9.82,[-.64*cos(a),-.58*sin(a),-1])


def terraces(lights):
    # The openings have different spans. Leave the crowd planes between
    # z=3.1 and z=4.7 exposed, with a fascia below and a soffit above.
    for left,right,bays in [(-50,6,7),(24,67,6),(113,156,6),(174,230,7)]:
        start,end = radians(left),radians(right)
        mid = (start+end)/2
        col,paint,tint = (amber,claret,[1.02,.52,.26]) if cos(mid)>0 else (
            blue,jade,[.32,.74,1.14])
        sweep([(14.82,3.11,None),(13.55,3.11,ink),(13.42,3.058,gold),
               (13.42,3.006,pearl),(13.49,2.91,bronze),(13.49,2.57,marine),
               (13.45,2.475,col),(13.53,2.4,gold),(14.81,2.15,ink),
               (15.18,2.11,bronze)],bays*6,start,end)
        sweep([(16.31,5.95,None),(14.03,5.67,marine),(13.68,5.47,gold),
               (13.66,4.96,ink),(13.68,4.845,col),(13.86,4.78,bronze),
               (14.32,4.78,marine),(14.48,4.78,pearl),(15.92,4.83,ink)],
              bays*6,start,end)
        step=(end-start)/bays
        for j in range(bays):
            a=start+step*j
            sweep([(13.38,2.89,None),(13.38,2.58,paint)],5,a+.005,a+step-.005)
            sweep([(13.6,5.41,None),(13.6,5.03,paint)],5,a+.005,a+step-.005)
            for k in range(-2,3):
                t=a+step/2+k*.016
                sweep([(13.53,5.34-.042*abs(k),None),(13.53,5.095,col)],
                      1,t-.0039,t+.0039)
            sweep([(13.343,2.79,None),(13.343,2.696,gold)],4,a+.021,a+step-.021)
        for a in (start,end):
            sweep([(14.02,5.73,None),(13.3,5.36,bronze),(13.3,2.53,marine),
                   (14.49,2.17,bronze)],4,a-.022,a+.022)
            sweep([(13.27,5.04,None),(13.27,2.84,col)],2,a-.006,a+.006)
        for side in (-1,1):
            t=mid+side*(end-start)*.28
            light(lights,point(200,100,t,13.09,4.02),tint,5.85)
            light(lights,point(200,100,t,11.55,2.32),
                  [v*.47 for v in tint],5.2)
    # Continuous lower rub rail. Break at the north entrance.
    start,end=radians(105),radians(435)
    sweep([(15.18,.293,None),(14.91,.222,bronze),(14.9,.141,marine),
           (14.9,.112,gold),(14.9,.021,ink)],168,start,end)
    for j in range(22):
        a=start+j*(end-start)/22
        sweep([(14.88,.204,None),(14.88,.159,amber if cos(a+.13)>0 else blue)],
              6,a+.023,a+.239)


def entrance(lights):
    d.group(200,114.04)
    d.box(0,.09,3.93,8.01,.65,1.62,marine,.28,.1)
    d.box(0,.434,4.04,7.67,.132,1.36,ink,.059,.035)
    for side,col in [(-1,blue),(1,amber)]:
        d.box(side*3.934,0,2.96,.41,.8,2.71,bronze,.14,.07)
        d.box(side*3.934,.431,3.28,.128,.09,2.03,col,.038)
        for j in range(3):
            d.face(side*2.32,.516,4.44+j*.246,2.23-.48*abs(j-1),.073,col if j==1 else gold)
        light(lights,(200+side*3.7,112.5,2.87),[1.18,.86,.61],5.2)
    roundel(lambda u,v,z:d.world(u,.54+z,4.715+v),1.09,pearl,marine,24)


def champions(lights):
    # The long south wall faces the entrance. Reuse the club's two bird
    # crests here, each in its own colours and facing the central cup.
    a = -pi/2
    sweep([(15.,5.86,None),(13.36,5.69,ink),(13.28,5.59,bronze),
           (13.28,5.51,gold),(13.36,5.39,ink),(13.36,2.78,marine),
           (13.29,2.75,bronze),(13.29,2.6,gold),(13.54,2.51,ink),
           (14.85,2.26,bronze)],72,a-.642,a+.642)
    for side,col,panel in [(-1,amber,claret),(1,blue,jade)]:
        t = a-side*.325
        sweep([(13.28,5.35,None),(13.28,2.84,panel)],25,t-.239,t+.239)
        sweep([(13.23,5.23,None),(13.23,2.96,ink)],25,t-.221,t+.221)
        for j in range(-2,3):
            m=t+j*.081
            sweep([(13.2,5.17,None),(13.2,3.02,panel)],4,m-.034,m+.034)
        for z in (2.77,5.376):
            sweep([(13.19,z+.053,None),(13.19,z,col)],24,t-.205,t+.205)

        def plaque(u,depth,z):
            # Tangent plane set inside the curve, including at the wing tips.
            r=13.42-depth
            x=(u-4.18*side)*1.15
            return (200+r*cos(t)+x*sin(t),100+r*sin(t)-x*cos(t),z+.10)
        hall_crest(side,col,plaque)
        light(lights,point(200,100,t,12.12,3.98),
              [1.02,.54,.27] if side<0 else [.34,.63,1.18],4.65)
        for j in range(3):
            u=a-side*(.532+j*.038)
            sweep([(13.14,5.29-j*.21,None),(13.14,2.91+j*.21,col if j==0 else gold)],
                  2,u-.005,u+.005)

    # Hammered brass cup with a cut-out handle on each side.
    d.group(200,87.04,-1)
    d.box(0,0,2.53,3.38,.31,3.13,bronze,.145,.061)
    d.box(0,.18,2.64,3.16,.12,2.91,ink,.05,.022)
    d.face(0,.27,3.014,1.21,.128,gold)
    d.face(0,.27,3.21,.79,.073,pearl)
    d.face(0,.27,3.27,.18,.52,gold)
    d.face(0,.27,4.95,1.68,.086,pearl)
    for s in (-1,1):
        def piece(x0,x1,z0,x2,x3,z1,c,y=.28):
            d.quad(d.world(s*x0,y,z0),d.world(s*x1,y,z0),
                   d.world(s*x3,y,z1),d.world(s*x2,y,z1),c,True)
        piece(.0,.25,3.63,.0,.59,4.05,bronze)
        piece(.0,.59,4.05,.0,.737,4.87,gold)
        piece(.18,.39,4.05,.27,.48,4.87,pearl,.29)
        piece(.09,.125,3.67,.18,.39,4.05,amber,.29)
        piece(.55,.77,4.03,1.12,1.26,4.64,gold)
        piece(.76,1.26,4.64,.76,1.26,4.76,gold)


def dividers():
    # Vertical ribs between the four spectator bays.
    for a,col in [(radians(15),amber),(radians(165),blue)]:
        sweep([(14.86,5.99,None),(13.52,5.67,bronze),(13.37,5.47,gold),
               (13.36,2.62,marine),(13.51,2.44,bronze),(15.12,2.04,ink)],
              14,a-.138,a+.138)
        sweep([(13.32,5.37,None),(13.32,2.73,ink)],12,a-.103,a+.103)
        for j in range(-2,3):
            t=a+j*.025
            sweep([(13.235,5.19-.27*abs(j),None),(13.235,2.95+.27*abs(j),col)],
                  2,t-.004,t+.004)


def fit_out():
    lights = []
    mat()
    canopy(lights)
    terraces(lights)
    champions(lights)
    dividers()
    entrance(lights)
    # The starting marks are under the balcony lip. Light faces from
    # the ring so that the two coloured rims stay on the shoulders.
    for side in (-1,1):
        light(lights,(200+10.7*side,100.45,2.91),[.83,.76,.69],5.91,[side,0,-.4])
    d.save('07a','ngon64','lts_floor02',160,72,(200,70,0),'m02ae')
    return lights
