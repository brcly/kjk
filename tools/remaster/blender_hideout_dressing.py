"""Dust sheets over two spare armchairs and loose silk in disused corners."""

from math import cos, exp, pi, sin, tau
from random import Random

from mathutils import Vector

from blender_bunk import mesh_object
from blender_story import sweep


def ease(t):
    t = max(0., min(1., t))
    return t*t*(3-2*t)


def profiles():
    # Paired cubic sections in chair XZ. Trace the loose apron up over
    # the seat and the left roll, then drop down the back. The different
    # path lengths pull the free edge askew around the upholstered corner.
    seat, arm = (-.611, .15), (-.63, .23)
    yield seat, arm
    for n, a, b in [
        (12, [(-.595,.29), (-.59,.399), (-.496,.407)],
             [(-.608,.377), (-.562,.596), (-.452,.681)]),
        (22, [(-.324,.423), (-.063,.401), (.085,.404)],
             [(-.353,.763), (-.269,.801), (-.16,.802)]),
        (14, [(.128,.419), (.12,.625), (.19,.722)],
             [(-.071,.803), (.039,.8), (.132,.8)]),
        (10, [(.258,.824), (.335,.787), (.434,.785)],
             [(.241,.8), (.346,.791), (.434,.785)]),
        (9, [(.557,.775), (.573,.757), (.579,.625)],
            [(.549,.787), (.582,.761), (.579,.625)]),
        (13, [(.588,.489), (.617,.357), (.61,.286)],
             [(.584,.513), (.624,.322), (.642,.202)]),
    ]:
        for k in range(1, n+1):
            t = k/n
            u = 1-t
            weights = (u**3, 3*u*u*t, 3*u*t*t, t**3)

            def point(start, controls):
                return tuple(sum(w*p[axis] for w,p in zip(weights, [start, *controls]))
                             for axis in (0,1))

            yield point(seat, a), point(arm, b)
        seat, arm = a[-1], b[-1]


def dust_sheet(parent):
    # Leave one red arm showing. Ease the sheet over the other shoulder
    # before letting it hang free. Strongest folds run down from the turns.
    rows = list(profiles())
    verts, uv, faces = [], [], []
    across = 76
    for i, (seat, arm) in enumerate(rows):
        u = i/(len(rows)-1)
        selvage = .175+.15*u+.047*sin(8*u-2)+.016*sin(23*u)
        for j in range(across+1):
            v = j/across
            y = -1.014+(selvage+1.014)*v
            arm_weight = ease((-y-.258)/.149)
            x, z = (a+(b-a)*arm_weight for a,b in zip(seat,arm))
            fall = max(0, -.61-y)
            phase = 27*y + 1.7*sin(8*u+2*y)
            pleat = .52*sin(phase)+.33*sin(48*y-4*u)+.15*sin(79*y+6*u)
            front, rear = max(0., 1-u/.18), max(0., (u-.765)/.235)
            x += (rear-front)*(.016+.044*pleat)
            z += front**2*(.078*sin(6*y+.8)-.032*pleat) + rear**2*.055*sin(8*y)
            # Long diagonal tension folds in the seat and a crease under
            # the backrest. Raise the soft ridges towards the free edge.
            fan = exp(-((u-.48)/.215)**2)
            ridge = (.5+.5*sin(39*y+13*u+2.6*sin(13*u+3*y)))**3
            z += (.002+.015*fan)*ridge + .009*v**12
            x -= fan*(1-arm_weight)*(.009+.017*ridge)
            if fall:
                # Round the shoulder, then gather the side into loose flutes.
                fold = .56*sin(34*u+5*fall) + .3*cos(71*u-3*fall) + .14*sin(120*u)
                y = -.61-.070*(1-exp(-fall/.070))-fall*(.17+.143*fold)
                z -= fall*ease(fall/.18)*(.86-.6*front-.65*rear+.092*sin(9*u)+.04*fold)
                x += fall*(.06*(rear-front)+.026*fold)
            verts.append((x,y,z))
            uv.append((.02+.96*u, .02+.96*v))
            if i and j:
                k = len(verts)-1
                faces.append((k-across-2, k-1, k, k-across-1))
    sheet = mesh_object('Dust sheet', verts, faces, uv, ['rs_holland'], parent)
    hem = sheet.modifiers.new('Turned cloth', 'SOLIDIFY')
    hem.thickness = .003
    hem.offset = 0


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
