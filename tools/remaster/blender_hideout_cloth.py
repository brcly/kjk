"""Bedding and dust sheets settled with Blender's cloth solver.

The solver runs in a scene of its own. Only the settled shape goes into the
library, so the library holds plain meshes. Settled shapes are also kept in
the system's temporary folder, because the solver takes about ten seconds for
each cover. A change to any input settles the cloth again.
"""

from hashlib import sha256
import json
from math import hypot
from pathlib import Path
from random import Random
import tempfile

import bpy
from mathutils import Vector, noise

from blender_bunk import mesh_object


def settle(verts, faces, colliders, *, targets=None, frames=70, moving=26, pressure=0.,
           mass=.35, bending=.25, stiffness=18., gravity=1., gap=.003, own=False, friction=18.):
    """Drop a cloth on the colliders and return where its vertices come to rest.

    `targets` maps a held vertex to its final place. Held vertices travel there
    over the first `moving` frames and drag the rest of the cloth along.
    """
    inputs = [bpy.app.version_string, Path(__file__).read_text().partition('\ndef mattress')[0],
              verts, faces, colliders, sorted((targets or {}).items()), frames, moving, pressure,
              mass, bending, stiffness, gravity, gap, own, friction]
    kept = Path(tempfile.gettempdir()) / 'kjk-cloth' / (
        sha256(json.dumps(inputs).encode()).hexdigest()[:24] + '.json')
    if kept.exists():
        return [tuple(p) for p in json.loads(kept.read_text())]
    home = bpy.context.window.scene
    scene = bpy.data.scenes.new('Cloth study')
    bpy.context.window.scene = scene
    scene.frame_start, scene.frame_end = 1, frames
    scene.render.fps = 25
    made = []

    def add(name, points, polygons):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points, [], polygons)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        made.append(obj)
        return obj

    for i, (points, polygons) in enumerate(colliders):
        body = add(f'Body {i}', points, polygons)
        body.modifiers.new('Collision', 'COLLISION')
        body.collision.thickness_outer = gap
        body.collision.thickness_inner = .02
        body.collision.cloth_friction = friction

    cloth = add('Cloth', verts, faces)
    if targets:
        held = cloth.vertex_groups.new(name='Held')
        held.add(list(targets), 1., 'REPLACE')
        cloth.shape_key_add(name='Basis')
        key = cloth.shape_key_add(name='Tucked')
        for k, place in targets.items():
            key.data[k].co = place
        key.value = 0
        key.keyframe_insert('value', frame=1)
        key.value = 1
        key.keyframe_insert('value', frame=moving)
    modifier = cloth.modifiers.new('Cloth', 'CLOTH')
    s = modifier.settings
    s.quality = 10
    s.mass = mass
    s.tension_stiffness = s.compression_stiffness = stiffness
    s.shear_stiffness = stiffness*.4
    s.bending_stiffness = bending
    s.tension_damping = s.compression_damping = 8
    s.shear_damping = 6
    s.bending_damping = .6
    s.air_damping = 1
    s.effector_weights.gravity = gravity
    if targets:
        s.vertex_group_mass = 'Held'
    if pressure:
        s.use_pressure = True
        s.uniform_pressure_force = pressure
    c = modifier.collision_settings
    c.collision_quality = 5
    c.distance_min = gap
    c.use_self_collision = own
    c.self_distance_min = gap
    modifier.point_cache.frame_start, modifier.point_cache.frame_end = 1, frames
    for frame in range(1, frames+1):
        scene.frame_set(frame)
    done = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get())
    result = [tuple(cloth.matrix_world @ v.co) for v in done.data.vertices]

    bpy.context.window.scene = home
    for obj in made:
        mesh = obj.data
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(mesh)
    bpy.data.scenes.remove(scene)
    if any(abs(c) > 4 for p in result for c in p):
        raise ValueError('The cloth left the room while settling')
    kept.parent.mkdir(exist_ok=True)
    kept.write_text(json.dumps(result))
    return result


def mattress(x0, x1, half, z, crown, seed, step=.045):
    """The slept-in top of a thin mattress, a little proud in the middle.

    Returns the body for the solver and the height of its top at a point.
    """
    def height(x, y):
        u = min(1., abs(2*(x-x0)/(x1-x0)-1))
        v = min(1., abs(y/half))
        lump = 1+.45*noise.noise(Vector((2.6*x+seed, 2.6*y, seed)))
        return z+crown*lump*((1-u**6)*(1-v**6))**.6

    nx, ny = round((x1-x0)/step), round(2*half/step)
    points = [(x, y, height(x, y)) for y in (half*(2*j/ny-1) for j in range(ny+1))
              for x in (x0+(x1-x0)*i/nx for i in range(nx+1))]
    return (points, grid(nx, ny)), height


def relaxed(points, faces, passes):
    """Even out the single-cell kinks the solver leaves along tight folds."""
    near = [set() for _ in points]
    for f in faces:
        for a, b in zip(f, f[1:]+f[:1]):
            near[a].add(b)
            near[b].add(a)
    for _ in range(passes):
        points = [tuple(.5*p[a]+.5*sum(points[k][a] for k in ring)/len(ring) for a in range(3))
                  for p, ring in zip(points, near)]
    return points


def grid(nx, ny):
    w = nx+1
    return [(j*w+i, j*w+i+1, (j+1)*w+i+1, (j+1)*w+i) for j in range(ny) for i in range(nx)]


def border(nx, ny):
    w = nx+1
    return [*range(nx), *(j*w+nx for j in range(ny)), *range(ny*w+nx, ny*w, -1),
            *(j*w for j in range(ny, 0, -1))]


def finish(parent, name, slot, points, nx, ny, z, spread=.006):
    """Turn the settled cover under at its edge and close it underneath."""
    faces = grid(nx, ny)
    verts = list(points)
    uv = [(.03+.94*i/nx, .03+.94*j/ny) for j in range(ny+1) for i in range(nx+1)]
    ring = border(nx, ny)
    outline, edge = [verts[k] for k in ring], [uv[k] for k in ring]
    n = len(ring)
    for f, dr in ((.82, .8), (.55, 1.), (.25, .8), (.05, .2), (0, -.8)):
        start = len(verts)
        for k, (x, y, top) in enumerate(outline):
            a, b = outline[k-2], outline[(k+2) % n]
            dx, dy = b[0]-a[0], b[1]-a[1]
            r = 1/max(1e-6, hypot(dx, dy))
            verts.append((x+dy*r*dr*spread, y-dx*r*dr*spread, z+f*(top-z)))
            uv.append((edge[k][0]+(1-f)*.02*dy*r, edge[k][1]-(1-f)*.02*dx*r))
            m = (k+1) % n
            faces.append((ring[k], start+k, start+m, ring[m]))
        ring = list(range(start, start+n))
    faces.append(tuple(reversed(ring)))
    mesh_object(name, verts, faces, uv, ['rs_'+slot], parent)
    return verts, faces


def cover(parent, name, slot, bounds, base, top, colliders, seed, *, slack=(.03, .05), step=.015):
    """A cover cut a little too large and tucked in unevenly by hand.

    The spare cloth has to buckle, which leaves wrinkles that start at the
    tucks and fade towards the middle. `top` gives the height it lies at.
    """
    x0, x1, width = bounds
    nx, ny = round((x1-x0)/step), round(width/step)
    rng = Random(seed)
    shift = Vector([rng.uniform(-50, 50) for _ in range(3)])
    verts, targets = [], {}
    for j in range(ny+1):
        v = 2*j/ny-1
        for i in range(nx+1):
            u = 2*i/nx-1
            x, y = (x0+x1)/2+(x1-x0)/2*u, width/2*v
            # A few millimetres of unevenness decide where the folds begin.
            lift = .012*noise.noise(Vector((x*5, y*5, 0))+shift)
            verts.append(((x0+x1)/2+(x-(x0+x1)/2)*(1+slack[0]), y*(1+slack[1]), top(x, y)+.022+lift))
            side, end = j in (0, ny), i in (0, nx)
            if side or end:
                # Each handful pulls the cloth along the edge as well as in.
                grip = noise.noise(Vector((x*7, y*7, 3))+shift)
                pull = .020*grip
                targets[j*(nx+1)+i] = (x+(pull if side and not end else 0),
                                       y+(pull if end and not side else 0), top(x, y)+.003)
    points = settle(verts, grid(nx, ny), colliders, targets=targets, mass=.06, bending=.35, stiffness=70)
    points = relaxed(points, grid(nx, ny), 1)
    return finish(parent, name, slot, points, nx, ny, base)


def pillow(parent, name, slot, bounds, base, colliders, seed, *, pressure=3.9, step=.014, puff=.05):
    """A filled pillowcase. The fuller case wrinkles in from the four seams."""
    x0, x1, width = bounds
    nx, ny = round((x1-x0)*1.05/step), round(width*1.03/step)
    w = nx+1
    ring = set(border(nx, ny))
    shift = Vector((seed*3.1, seed*1.7, 0))
    verts, uv, faces = [], [], []
    low, targets = {}, {}
    for layer in (1, -1):
        for j in range(ny+1):
            for i in range(nx+1):
                k = j*w+i
                if layer < 0 and k in ring:
                    low[k] = k
                    continue
                u, v = 2*i/nx-1, 2*j/ny-1
                x = (x0+x1)/2+(x1-x0)*.525*u*(1-.03*(1-v*v))
                y = width*.515*v*(1-.02*(1-u*u))
                rise = ((1-u*u)*(1-v*v))**.4
                dent = 1+.35*noise.noise(Vector((x*4, y*4, layer))+shift)
                if layer < 0:
                    low[k] = len(verts)
                z = base+.036+(puff*rise*dent if layer > 0 else -.022*rise)
                if layer > 0 and k in ring:
                    # The filling draws the seams in, more in some places.
                    grip = .945+.03*noise.noise(Vector((x*8, y*8, 5))+shift)
                    targets[k] = ((x0+x1)/2+(x-(x0+x1)/2)*grip, y*(grip+.02),
                                  base+.022+.008*noise.noise(Vector((x*6, y*6, 9))+shift))
                verts.append((x, y, z))
                uv.append((.03+.94*i/nx, .03+.94*j/ny))
    faces += grid(nx, ny)
    faces += [tuple(low[k] for k in reversed(f)) for f in grid(nx, ny)]
    points = settle(verts, faces, colliders, targets=targets, pressure=pressure, mass=.08, bending=.12,
                    stiffness=60, frames=60)
    points = relaxed(points, faces, 1)
    mesh_object(name, points, faces, uv, ['rs_'+slot], parent)
    return points, faces


def bed(parent, slots, ends, half, z, base, seed, *, crown=.022):
    """Undersheet, blanket, turned-down sheet and pillow, in that order.

    `ends` holds the foot, the turn-down, the end of the blanket, the start of
    the pillow and the head, all along the bed.
    """
    blanket, sheet = slots
    foot, turn, under, rest, head = ends
    body, top = mattress(foot-.006, head+.03, half, z, crown, seed)
    # The fitted sheet shows in the gap beside the pillow.
    x0, x1, nx, ny = turn+.04, head+.02, 24, 28
    fitted = [(x0+(x1-x0)*i/nx, half*(2*j/ny-1)*.985,
               top(x0+(x1-x0)*i/nx, half*(2*j/ny-1)*.985)+.0005)
              for j in range(ny+1) for i in range(nx+1)]
    finish(parent, 'Fitted sheet', sheet, fitted, nx, ny, base)
    lower = cover(parent, 'Tucked blanket', blanket, (foot, under, 2*half+.016), base, top, [body], seed)
    upper = cover(parent, 'Folded sheet', sheet, (turn, rest-.012, 2*half+.031), base,
                  lambda x, y: top(x, y)+.006, [body, lower], seed+1, slack=(.05, .04))
    pillow(parent, 'Pillow', sheet, (rest, head, 2*half-.045), z+crown, [body, upper], seed+2)


def drape(parent, bodies):
    """A dust sheet dropped over one shoulder of a chair."""
    step = .019
    x0, x1, y0, y1 = -1.13, 1.17, -1.42, .235
    nx, ny = round((x1-x0)/step), round((y1-y0)/step)
    verts, uv, targets = [], [], {}
    a = .11
    for j in range(ny+1):
        for i in range(nx+1):
            x, y = x0+(x1-x0)*i/nx, y0+(y1-y0)*j/ny
            lift = .02*noise.noise(Vector((3*x, 3*y, 1.3)))
            # Thrown on slightly askew.
            verts.append((x-a*(y+.45), y+a*x, .845+lift))
            uv.append((.02+.96*i/nx, .02+.96*j/ny))
            # Two pushes of a hand settle the sheet into the seat. Without
            # them it hangs across the arm and the back like a hammock.
            u, v, _ = verts[-1]
            if -.30 < u < .06 and min(abs(v+.27), abs(v+.02)) < .05:
                targets[len(verts)-1] = (u, v, .410)
    floor = ([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [(0, 1, 2, 3)])
    points = settle(verts, grid(nx, ny), [*bodies, floor], targets=targets, frames=120, moving=45, mass=.3, bending=.3,
                    stiffness=22, own=True, gap=.004, friction=9)
    points = relaxed(points, grid(nx, ny), 2)
    sheet = mesh_object('Dust sheet', points, grid(nx, ny), uv, ['rs_holland'], parent)
    hem = sheet.modifiers.new('Turned cloth', 'SOLIDIFY')
    hem.thickness = .003
    hem.offset = 0
    return points
