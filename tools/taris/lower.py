"""Lower City main street. Overhead fittings, deck lights and recessed traders."""
import json
from math import cos, radians, sin, tau
from pathlib import Path

import sidings
import retrofit
import district as d
from cantina import amber, blue, bronze, finish, gold, ink, light, marine, nickel, pearl

sodium = [1.49, .57, .16]
arc = [.22, .81, 1.15]
rose = [1.21, .135, .49]
pink = finish("ff527e", 3)
ice = finish("c4faff", 3)
paint = finish("bf793f")
rubber = finish("10141c")


def frame(x, y, heading=0):
    """Run along the street, right across it, up from the walking surface."""
    a = radians(heading)
    c, s = cos(a), sin(a)

    def world(u, v, h):
        return (x+c*u+s*v, y+s*u-c*v, 8.25+h)

    d.world = world


def save(room, node, vertices, faces, x, y):
    d.save(room+'a', node, 'lts_loflr04', vertices, faces, (x,y,0), 'm03aa')


def pipe(u, v, z, length, r, metal):
    # Circular cross-section along the ceiling, with the ends inside couplers.
    def at(x, i):
        a = tau*i/12
        return d.world(x, v+r*cos(a), z+r*sin(a))
    for i in range(12):
        x, y = u-length/2, u+length/2
        d.quad(at(x,i), at(y,i), at(y,i+1), at(x,i+1), metal)


def strip(u, v, length, w, col, h=.012):
    a,b = u-length/2,u+length/2
    l,r = v-w/2,v+w/2
    d.quad(d.world(a,r,h), d.world(b,r,h), d.world(b,l,h), d.world(a,l,h), col)


def edge(length, side, col):
    v = side*3.06
    strip(0,v,length,.24,marine)
    strip(0,v-side*.16,length,.035,paint)
    strip(0,v+side*.08,length,.021,nickel,.015)
    strip(0,v,.93,.052,col,.017)
    for i in range(4):
        u = -.26+i*.18
        d.quad(*(d.world(u+x, v+side*y,.014) for x,y in
                 [(0,.19),(.095,.19),(.26,.43),(.165,.43)]),paint,True)


def beam(lights, z, warm):
    """A recessed work light, louvres and a pair of circuit indicators."""
    col, core, tint = (amber, pearl, sodium) if warm else (blue, ice, arc)
    d.box(0,0,z+.13,.46,6.84,.23,marine,.06,.032)
    d.box(0,0,z+.044,.69,2.84,.23,ink,.14,.042)
    d.box(0,0,z+.02,.58,2.62,.07,nickel,.09,.018)
    d.box(0,0,z,.45,2.46,.05,core,.07)
    for i in range(-5,6):
        d.box(0,i*.218,z-.026,.55,.026,.06,ink)
    for s in (-1,1):
        d.box(0,s*2.63,z+.08,.57,.44,.31,bronze,.05,.02)
        d.box(0,s*2.63,z+.06,.42,.22,.026,col)
        d.box(0,s*1.92,z+.115,.32,.87,.021,col)
        for t in (-1,1):
            d.box(t*.35,s*.93,z+.103,.018,.58,.055,col)
            for j in range(3):
                d.box(t*.235,s*(2.92+j*.13),z+.18,.015,.068,.109,col)
    light(lights,d.world(0,0,z-.14),tint,6.35,[0,0,-1])


def bridge(lights, x, y, span, count):
    step = span/count
    for i in range(count):
        frame(x+step*(i+.5),y)
        warm = i%3 != 1
        z = 2.95
        beam(lights,z,warm)
        retrofit.viaduct(lights,i,count,step)
        for s in (-1,1):
            edge(step,s,amber if warm else blue)
            d.box(0,s*2.64,z+.25,.29,.29,1.74,ink)
            # Small lamps under alternate brackets pick out the edges over the void.
            if i%2 == (s+1)//2:
                d.box(0,s*3.13,z-.47,.36,.51,.64,marine,.08,.037)
                d.box(0,s*3.13,z-.52,.43,.57,.093,bronze,.08,.021)
                for k in range(4):
                    d.box(0,s*3.13,z-.392+k*.094,.383,.529,.048,blue,.079)
                light(lights,d.world(0,s*3.13,z-.58),[.095,.41,.61],4.65)
            for v,r,col in [(2.11,.102,bronze),(2.35,.071,nickel),(2.83,.084,rubber)]:
                pipe(0,s*v,z+.16,step,r,col)
                if i:
                    pipe(-step*.5,s*v,z+.16,.15,r+.022,marine)
                for t in (-1,1):
                    pipe(t*.42,s*v,z+.16,.074,r+.014,gold)
            if i in (0,count-1):
                d.box((-1 if i==0 else 1)*step*.5,s*2.49,z-.035,.22,1.12,1.98,marine,.05,.022)


def bend(lights, x, y, radius, turn):
    # Short tangent lengths meet inside the collars of each service rack.
    n = 20
    da = 90/n
    for i in range(n):
        a = (90 if turn<0 else 180)+turn*(i+.5)*da
        frame(x+radius*cos(radians(a)),y+radius*sin(radians(a)),a+turn*90)
        for s in (-1,1):
            step = radians(da)*(radius+turn*s*3.06)
            if i%2:
                edge(step,s,blue)
            else:
                strip(0,s*3.06,step,.24,marine)
            for v,r,metal in [(1.63,.102,bronze),(1.88,.076,nickel),(2.07,.058,rubber)]:
                pipe(0,s*v,3.065,radians(da)*(radius+turn*s*v)+.026,r,metal)
            seam = radians(da)*(radius+turn*s*1.83)/2
            d.box(seam,s*1.83,2.91,.19,.73,.34,marine,.04,.023)
            d.box(seam,s*1.83,2.90,.096,.5,.022,bronze)
            if not i:
                d.box(-seam,s*1.83,2.91,.19,.73,.34,marine,.04,.023)
        if i%4 == 2:
            warm = i in (6,18)
            beam(lights,2.82,warm)
            d.box(0,0,3.11,.32,4.57,.22,ink)


def beacon(lights, u, v, z, roof, skin, tint):
    """A double-sided enamel sign. Amber chevrons mark the junctions."""
    d.box(u,v,z,.22,1.18,.71,marine,.08,.03)
    for sign in (-1,1):
        d.box(u,v+sign*.38,z+.68,.082,.082,roof-z-.68,nickel,.041)
        d.box(u+sign*.114,v,z+.04,.03,1.11,.62,rubber)
        d.box(u+sign*.133,v,z+.07,.02,.98,.019,skin)
        if skin == amber:
            for i in range(3):
                for side in (-1,1):
                    def tip(y,h):
                        return d.world(u+sign*.14,v+.29*(i-1)+y,z+.37+side*h)
                    d.quad(tip(-.14,.21),tip(-.041,.21),tip(.14,0),tip(.041,0),skin,True)
            continue
        for i in range(24):
            if i in (0,11,12,23):
                continue
            def point(j,r):
                a = tau*j/24
                return d.world(u+sign*.14,v-.256+r*cos(a),z+.369+r*sin(a))
            d.quad(point(i,.22),point(i+1,.22),point(i+1,.177),point(i,.177),skin,True)
        for offset,h,w,l in [(-.256,.37,.087,.25),(.08,.41,.047,.28),
                             (.21,.52,.28,.056),(.325,.41,.05,.18),
                             (.275,.3,.15,.045),(.415,.37,.035,.37)]:
            d.box(u+sign*.14,v+offset,z+h,.019,w,l,skin)
    light(lights,d.world(u,v,z-.13),tint,4.7)


def hall(lights,x,y,yaw,skin,tint):
    frame(x,y,yaw)
    beacon(lights,-.77,2.47,2.58,5.3,skin,tint)
    for s in (-1,1):
        edge(10.8,s,skin)
        # Stacked decorative collars around the shaft pendant.
        v = -2.72
        for z,r,h,material in [(3.04,.27,.096,bronze),(3.13,.21,.39,ice),
                               (3.51,.29,.14,marine),(3.65,.16,.15,nickel),
                               (3.8,.069,1.8,ink)]:
            d.box(s*3,v,z,2*r,2*r,h,material,r,n=5)
        for a in range(8):
            d.box(s*3+.22*cos(a*tau/8),v+.22*sin(a*tau/8),3.12,.036,.036,.4,marine)
        light(lights,d.world(s*3,v,2.97),arc,6.45)
    light(lights,d.world(0,0,3.53),[.49,.68,.79],6.9,[0,0,-1])


def crossing(lights,x,y):
    frame(x,y)
    for s in (-1,1):
        beacon(lights,3.1*s,2.74*s,2.41,3.67,amber,sodium)
    light(lights,d.world(0,0,3.17),[.32,.76,1.14],6.9,[0,0,-1])


def fit_out():
    lights = []
    bridge(lights,202,221.25,50.5,6)
    save('01','mesh1082',228,94,100,300)
    crossing(lights,259,221.25)
    save('02','mesh183',64,32,130,300)
    bridge(lights,267.2,221.25,32.4,4)
    save('04','mesh157',64,32,190,300)
    crossing(lights,307.12,221.25)
    light(lights,(307.12,210.3,10.79),sodium,5)
    save('05','mesh1240',176,88,220,300)
    hall(lights,320.5,221.25,0,amber,sodium)
    sidings.fit_out(lights,320.5,221.25,0,0)
    save('06','object15',24,12,250,300)
    bend(lights,328.25,194.72,26.53,-1)
    light(lights,(357.9,197.55,10.56),arc,4.75)
    save('07','mesh375',128,64,280,300)
    hall(lights,354.78,185.27,-90,pink,rose)
    sidings.fit_out(lights,354.78,185.27,-90,1)
    save('08','mesh1855',24,12,310,300)
    bend(lights,381.68,176.84,26.94,1)
    frame(354.78,176.84,-90)
    beacon(lights,1.11,2.76,2.4,3.45,pink,rose)
    light(lights,(351.76,173.57,10.87),rose,5.65)
    save('09','mesh2298',128,64,330,70)
    hall(lights,389.05,149.87,0,blue,arc)
    crossing(lights,402.58,149.87)
    sidings.fit_out(lights,389.05,149.87,0,2)
    save('10','mesh2071',104,52,400,70)
    bridge(lights,410,149.87,50,6)
    save('13','plane85',276,118,550,70)
    Path("pack/lower.json").write_text(json.dumps(lights,indent=1))
