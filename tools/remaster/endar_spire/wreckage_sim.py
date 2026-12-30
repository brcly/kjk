"""Drops the loose parts of `wreckage.py` on the heap at both ends of the crossing, and writes where they come to rest.

    python3 wreckage.py <colliders.json>
    blender -b --factory-startup -P wreckage_sim.py -- <colliders.json> <south|east> <places.json>

A part that ends up outside the corridor, in the ceiling or beyond the reach of the heap is left out. Lengths are metres.
"""
import json
import sys

import bmesh
import bpy
import numpy as np

source, end, target = sys.argv[sys.argv.index('--') + 1:]
facts = json.load(open(source))[end]
rng = np.random.default_rng(5)
GAP, REST, REACH = 7, 700, 5.0                                            # Frames between two parts, frames to settle, and how far a part may lie from the end wall.
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.rigidbody.world_add()
world = scene.rigidbody_world
scene.collection.children.link(group := bpy.data.collections.new('bodies'))
world.collection = group
world.substeps_per_frame, world.solver_iterations = 12, 25
scene.frame_end = last = GAP * len(facts['loose']) + REST
world.point_cache.frame_end = last


def hull(name, points):
    mesh, b = bpy.data.meshes.new(name), bmesh.new()
    for p in points:
        b.verts.new(p)
    bmesh.ops.convex_hull(b, input=b.verts)
    b.to_mesh(mesh)
    thing = bpy.data.objects.new(name, mesh)
    group.objects.link(thing)
    return thing


def solid(thing, still, shape='CONVEX_HULL', weight=1.0):
    with bpy.context.temp_override(object=thing, active_object=thing, selected_objects=[thing]):
        bpy.ops.rigidbody.object_add(type='PASSIVE' if still else 'ACTIVE')
    r = thing.rigid_body
    r.collision_shape, r.friction, r.restitution, r.use_margin, r.collision_margin = shape, .95, .0, True, .004
    if not still:
        r.mass, r.linear_damping, r.angular_damping = weight, .20, .55
    return thing


def body(name, tiles, weight):
    """A loose part. A bent one is made of several solid tiles."""
    if len(tiles) == 1:
        return solid(hull(name, tiles[0]), False, weight=weight)
    thing = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    group.objects.link(thing)
    solid(thing, False, 'COMPOUND', weight)
    for k, tile in enumerate(tiles):
        solid(hull(f'{name}-{k}', tile), False).parent = thing
    return thing


for k, one in enumerate(facts['still']):
    solid(hull(f'still{k}', one), True)
# The corridor as a mould: the deck, both walls, and upright walls over them, because the parts fall from above the ceiling.
wall = facts['wall'][:max(range(len(facts['wall'])), key=lambda k: facts['wall'][k][0]) + 1]
line = [(-x, z) for x, z in wall[::-1]] + wall
blocks = [[(x, s, z) for s in (-.5, 5.4) for x, z in (a, b, (a[0] * 1.1, -3), (b[0] * 1.1, -3))] for a, b in zip(line, line[1:])]
blocks += [[(x * side, s, z) for x in (4.89, 5.6) for s in (-.5, 5.4) for z in (-3, 9)] for side in (-1, 1)]
blocks += [[(x, s, z) for x in (-6, 6) for s in ends for z in (-3, 9)] for ends in ((-.8, -.02), (5.0, 5.6))]
for k, points in enumerate(blocks):
    solid(hull(f'mould{k}', points), True)
loose = []
for k, one in enumerate(facts['loose']):
    thing = body(f'loose{k}', one['tiles'], one['weight'])
    small = one['weight'] < 7.5
    thing.location = (rng.uniform(-3.1, 3.1), rng.uniform(.5, 3.2) if small else rng.uniform(.6, 2.4), 2.6)
    thing.rotation_euler = rng.uniform(0, 2 * np.pi, 3) if small else (rng.normal(-.5, .5), rng.normal(0, .5), rng.uniform(0, 2 * np.pi))
    r = thing.rigid_body
    r.kinematic = True
    thing.keyframe_insert('rigid_body.kinematic', frame=1 + GAP * k)
    r.kinematic = False
    thing.keyframe_insert('rigid_body.kinematic', frame=6 + GAP * k)            # A few frames at rest, or else the jump would give it speed.
    # Before its turn a part waits far away, so that nothing falls on it.
    here = thing.location.copy()
    if k:
        thing.location = here + type(here)((0, 0, 40 + 3 * k))
        thing.keyframe_insert('location', frame=GAP * k)
    thing.location = here
    thing.keyframe_insert('location', frame=1 + GAP * k)
    for curve in thing.animation_data.action.layers[0].strips[0].channelbags[0].fcurves if hasattr(thing.animation_data.action, 'layers') else thing.animation_data.action.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = 'CONSTANT'
    loose.append(thing)
was = None
for frame in range(1, last + 1):
    scene.frame_set(frame)
    if frame == last - 25:
        was = [np.array(t.matrix_world) for t in loose]
out, left, moving = [], 0, 0
for thing, one, before in zip(loose, facts['loose'], was):
    m = np.array(thing.matrix_world)
    p = np.concatenate(one['tiles']) @ m[:3, :3].T + m[:3, 3]
    high = np.interp(p[:, 1], *np.array(facts['roof']).T)
    moving += abs(m - before).max() > .01
    if p[:, 1].max() > REACH or (p[:, 2] > high - .01).mean() > .12 or p[:, 2].min() < -1.6 or abs(p[:, 0]).max() > 4.9:
        out.append(None)
        left += 1
    else:
        out.append([m[:3, :3].round(5).tolist(), m[:3, 3].round(4).tolist()])
json.dump(out, open(target, 'w'))
print('SIM', end, len(out), 'parts,', left, 'left out,', moving, 'still moving')
