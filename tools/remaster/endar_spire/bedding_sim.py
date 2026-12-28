"""Drapes the bedding of the crew quarters with Blender's cloth simulation.

    blender -b --factory-startup -P bedding_sim.py -- <out.npz> <seed> [<slack> <stiffness> <air>]

Lengths are metres. The middle of the bed is 0, the head is at -Y, and the top of the mattress is 0.
Every cloth is a grid of points in rows, so the result keeps its rows.
"""
import sys

import bpy
import numpy as np

out, seed, *more = sys.argv[sys.argv.index('--') + 1:]
seed = int(seed)
GROW, STIFF, AIR = map(float, more or (.10, 6, 14))  # Slack of the blanket, its stiffness, and the air in the pillow.
rng = np.random.default_rng(seed)
WIDE, LONG, ROUND = .72, 1.34, .045  # Half the size of the mattress and the radius of its edge.
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_end = 70


def add(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(p) for p in points], [], [tuple(f) for f in faces])
    mesh.update()
    thing = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(thing)
    return thing


def solid(name, half, middle, bevel):
    x, y, z = half
    corners = [(sx * x + middle[0], sy * y + middle[1], sz * z + middle[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    thing = add(name, corners, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    b = thing.modifiers.new('b', 'BEVEL')
    b.width, b.segments = bevel, 5
    thing.modifiers.new('c', 'COLLISION')
    thing.collision.thickness_outer = .004
    thing.collision.cloth_friction = 25
    return thing


def grid(xs, ys):
    n, m = len(ys), len(xs)
    k = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).reshape(-1)
    return np.stack([k, k + 1, k + m + 1, k + m], -1)


def cloth(thing, grow, pins=None, pressure=None, stiff=8):
    c = thing.modifiers.new('cloth', 'CLOTH')
    s = c.settings
    s.quality, s.mass, s.shrink_min = 8, .35, -grow
    s.tension_stiffness = s.compression_stiffness = 18
    s.shear_stiffness, s.bending_stiffness, s.air_damping = 8, stiff, 2
    if pins is not None:
        g = thing.vertex_groups.new(name='pin')
        g.add([int(i) for i in pins], 1, 'REPLACE')
        s.vertex_group_mass = 'pin'
    if pressure:
        s.use_pressure, s.uniform_pressure_force = True, pressure
    c.collision_settings.collision_quality = 4
    c.collision_settings.distance_min = .004
    c.collision_settings.use_self_collision = pressure is None
    c.collision_settings.self_distance_min = .004
    c.point_cache.frame_end = scene.frame_end


solid('mattress', (WIDE, LONG, .10), (0, 0, -.10), ROUND)


def draped(low, high, nx, ny, lift, grow, foot):
    """A cloth across the bed, tucked in at both sides, and at the foot if `foot` is set."""
    xs, ys = np.linspace(-1, 1, nx), np.linspace(low, high, ny)
    X, Y = np.meshgrid(xs, ys)
    reach = WIDE + .085
    x = X * reach
    over = np.clip(np.abs(x) - (WIDE - .02), 0, None)
    z = lift - over * 1.0
    x = np.sign(x) * np.minimum(np.abs(x), WIDE + .016 + lift * .3)
    y = Y.copy()
    if foot:
        past = np.clip(Y - (LONG - .02), 0, None)
        z -= past
        y = np.minimum(Y, LONG + .016)
    wave = sum(rng.normal(0, 1) * np.sin(rng.normal(0, 4) * X + rng.normal(0, 5) * Y + rng.uniform(0, 6)) for _ in range(14))
    z = z + .010 * np.abs(wave) * (np.abs(X) < .85)
    pins = (np.abs(X) > .985)
    if foot:
        pins |= Y > ys[-1] - .02
    return np.stack([x, y, z], -1), pins, np.stack([X * reach, Y], -1)


things = {}
for name, low, high, nx, ny, lift, grow, foot in (('blanket', -.62, LONG + .08, 96, 122, .012, GROW, True),):
    p, pins, rest = draped(low, high, nx, ny, lift, grow, foot)
    thing = add(name, p.reshape(-1, 3), grid(np.arange(nx), np.arange(ny)))
    cloth(thing, grow, np.nonzero(pins.reshape(-1))[0], stiff=STIFF)
    things[name] = thing, rest, (ny, nx)

# The pillow is a flat bag that is blown up.
nx, ny = 64, 40
X, Y = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny))
wide, long = .40, .235
# The sides of the bag curve inwards a little, which leaves the corners pointed.
px = X * wide * (1 - .05 * (1 - Y ** 2)) + rng.uniform(-.03, .03)
py = Y * long * (1 - .07 * (1 - X ** 2)) - 1.05
rim = (np.abs(X) > .999) | (np.abs(Y) > .999)
top = np.stack([px, py, np.where(rim, .05, .056)], -1).reshape(-1, 3)
low = np.stack([px, py, np.where(rim, .05, .044)], -1).reshape(-1, 3)
index = np.arange(nx * ny)
under = np.where(rim.reshape(-1), index, 0)
under[~rim.reshape(-1)] = nx * ny + np.arange((~rim).sum())
faces = grid(np.arange(nx), np.arange(ny))
pillow = add('pillow', np.concatenate([top, low[~rim.reshape(-1)]]), np.concatenate([faces, under[faces][:, ::-1]]))
cloth(pillow, .02, pressure=AIR, stiff=.5)
things['pillow'] = pillow, np.stack([X * wide, Y * long], -1), (ny, nx)

for f in range(1, scene.frame_end + 1):
    scene.frame_set(f)
deps = bpy.context.evaluated_depsgraph_get()
result = {}
for name, (thing, rest, shape) in things.items():
    mesh = thing.evaluated_get(deps).to_mesh()
    q = np.zeros(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get('co', q)
    q = q.reshape(-1, 3)[:shape[0] * shape[1]].reshape(*shape, 3)
    print('SIM', name, q.reshape(-1, 3).min(0).round(3), q.reshape(-1, 3).max(0).round(3))
    result[name + '|p'], result[name + '|rest'] = q, rest
np.savez(out, **result)
