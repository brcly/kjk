"""Taris service infrastructure. All dimensions and locations are in game metres."""
from math import cos, sin, pi, hypot, radians, tau
from pathlib import Path
import json

import district as d
from district import box, quad
from cantina import finish, light
from sockets import anchors


def metal(col):
    return finish(col, 5)


def glow(col):
    return finish(col, 6)


def cloth(col):
    return finish(col, 11)


steel = metal("73767b")
dark = metal("282c32")
shadow = metal("11131b")
nickel = metal("b4ac96")
copper = finish("ac6142", 7)
rust = finish("674339", 7)
worn = finish("3d5154", 7)
pipe = finish("2e4049", 8)
ochre = finish("d28731", 7)
water = finish("60acc0", 10)
amber = glow("ffab54")
ice = glow("64dce2")
red = glow("f54120")
white = glow("fff3cb")
gold = finish("cb9351", 9)
warm = [1.35, .54, .17]
cold = [.19, .85, 1.05]
danger = [1.32, .16, .065]


def frame(x, y, z=0, angle=0):
    """Local X runs along a wall, positive depth faces into the room."""
    a = radians(angle)
    c, s = cos(a), sin(a)
    d.world = lambda u, v, h: (x+c*u+s*v, y+s*u-c*v, z+h)


def save(key):
    area, room = key.split('_')
    d.save(room, *anchors[key], 'm'+area)


def rig(area, lamps):
    Path('pack/depth-m'+area+'.json').write_text(json.dumps(lamps, indent=1)+'\n')


def shine(lamps, x, y, h, colour, radius):
    light(lamps, d.world(x, y, h), colour, radius)


def rod(a, b, radius, mat, sides=8, tip=None):
    """Tapered pipe with caps in the current frame."""
    x, y, z = (v-u for u, v in zip(a, b))
    size = hypot(x, y, z)
    if size < .00001:
        return
    x, y, z = x/size, y/size, z/size
    r = hypot(x, y)
    u, v = (-y/r, x/r) if r else (1, 0)

    def rim(p, length):
        for i in range(sides):
            c, s = length*cos(tau*i/sides), length*sin(tau*i/sides)
            yield d.world(p[0]+u*c+z*v*s, p[1]+v*c-z*u*s, p[2]+(y*u-x*v)*s)
    lo = list(rim(a, radius))
    hi = list(rim(b, radius if tip is None else tip))
    for i in range(sides):
        quad(lo[i-1], lo[i], hi[i], hi[i-1], mat)
    for i in range(2, sides):
        quad(lo[0], lo[i], lo[i-1], lo[0], mat)
        quad(hi[0], hi[i-1], hi[i], hi[0], mat)


def drum(u, v, z, r, h, mat, n=12):
    # Unlike the street furniture, these frames can be above ground.
    rod((u, v, z), (u, v, z+h), r, mat, n)



def cable(a, b, drop, r=.022, mat=shadow, n=10):
    p = a
    for i in range(1, n+1):
        t = i/n
        q = [x+(y-x)*t for x, y in zip(a, b)]
        q[2] -= drop*4*t*(1-t)
        rod(p, q, r, mat, 5)
        p = q


def band(x, y, z, r, width, h, mat, n=64, start=0, arc=tau):
    def section(a):
        return [d.world(x+size*cos(a), y-size*sin(a), k)
                for size, k in [(r, z), (r, z+h), (r-width, z+h), (r-width, z)]]
    a = section(start)
    for i in range(1, n+1):
        b = section(start+arc*i/n)
        for j in range(4):
            quad(a[j-1], b[j-1], b[j], a[j], mat)
        a = b


def cage(x, y, z, r=.15, col=amber, shell=dark):
    for k, size, h, mat in [(0, 1, .32, shell), (.32, .79, 1.97, col),
                            (2.29, 1.12, .3, shell), (2.59, .52, .3, shell)]:
        drum(x, y, z+r*k, size*r, h*r, mat)
    for i in range(6):
        drum(x+.88*r*cos(i*pi/3), y+.88*r*sin(i*pi/3), z+.3*r, .067*r, 2*r, shell, 5)


def piping(start, end, y, z, r, mat, stride=2.5):
    rod((start, y, z), (end, y, z), r, mat, 12)
    count = max(1, round((end-start)/stride))
    for i in range(count):
        x = start+(end-start)*(i+.5)/count
        for offset, size, tint in [(0, 1.28, dark), (-.36, 1.35, steel), (.36, 1.35, rust)]:
            u = x+offset*r
            rod((u-r*.14, y, z), (u+r*.14, y, z), size*r, tint, 10)
