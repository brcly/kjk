"""Dust sheets over two spare armchairs and loose silk in disused corners."""

from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Vector

from blender_hideout_chair import chair
from blender_hideout_cloth import drape
from blender_story import sweep


def dust_sheet(parent):
    """Leave one red arm showing. The other three sides carry loose folds."""
    form = bpy.data.collections.new('Covered chair')
    chair(form)
    bodies = [([tuple(v.co) for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons])
              for o in form.objects]
    for obj in list(form.objects):
        bpy.data.objects.remove(obj)
    bpy.data.collections.remove(form)
    drape(parent, bodies)


def cobweb(section, x, y, z, width, height, depth):
    """An irregular tangle in a disused corner, not a tidy orb.

    A few long sagging carriers run from the two walls and the ceiling.
    Shorter threads then join random points on earlier threads, so every
    strand ends on silk or on a wall. Older threads near the corner are
    slightly thicker where dust has settled on them.
    """
    rng = Random(round(1000*(x+y+z)))

    def pin(u, v, d):
        return Vector((x-u*width, y+d*depth, z-v*height))

    threads = []

    def span(a, b, sag, radius):
        count = max(3, int((b-a).length/.025))
        path = []
        for i in range(count+1):
            t = i/count
            p = a.lerp(b, t)
            p.z -= 4*sag*t*(1-t)
            path.append(p)
        rings = []
        for i, p in enumerate(path):
            tangent = (path[min(i+1,count)]-path[max(0,i-1)]).normalized()
            side = tangent.cross(Vector((0,1,0)))
            if side.length < 1e-4:
                side = tangent.cross(Vector((1,0,0)))
            u = side.normalized()
            v = tangent.cross(u)
            rings.append([p+radius*(cos(k*tau/3)*u+sin(k*tau/3)*v) for k in range(3)])
        sweep(section, 'Silk', 'silk', rings)
        threads.append(path)

    def anchor():
        # Pick a point on the upright face or under the head return.
        if rng.random() < .5:
            return pin(0, rng.uniform(.05, 1), rng.uniform(.02, 1))
        return pin(rng.uniform(.05, 1), 0, rng.uniform(.02, 1))

    def on_silk():
        path = rng.choice(threads)
        return path[rng.randrange(1, len(path)-1)]

    for _ in range(5):
        a, b = anchor(), anchor()
        if (a-b).length > .12:
            span(a, b, rng.uniform(.006, .03), rng.uniform(.0008, .00105))
    for _ in range(16):
        a = on_silk()
        b = on_silk() if rng.random() < .7 else anchor()
        if (a-b).length > .03:
            span(a, b, rng.uniform(.0, .012)*(a-b).length/.1, rng.uniform(.00055, .0008))
