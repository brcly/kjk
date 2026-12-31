"""Rounds the hard edges of many meshes. It runs in Blender.

    blender -b --factory-startup -P bevel.py -- <in.npz> <out.npz>

The file holds `corners` (triangles, 3, 7: place, picture, light), `owner` and `width` for each mesh.
"""
import sys

import bpy
import numpy as np

source, target = sys.argv[sys.argv.index('--') + 1:][:2]
data = np.load(source)
out, owner = [], []
for number, width in enumerate(data['width']):
    c = data['corners'][data['owner'] == number]
    if not len(c):
        continue
    key, index = np.unique(np.round(c[..., :3].reshape(-1, 3), 3), axis=0, return_inverse=True)
    index = index.reshape(-1, 3)
    good = (index[:, 0] != index[:, 1]) & (index[:, 1] != index[:, 2]) & (index[:, 0] != index[:, 2])
    c, index = c[good], index[good]
    mesh = bpy.data.meshes.new('m')
    mesh.from_pydata(key.tolist(), [], index.tolist())
    order = np.empty(len(mesh.loops), int)
    mesh.loops.foreach_get('vertex_index', order)
    assert (order == index.reshape(-1)).all()
    for k, name in enumerate(('picture', 'light')):
        mesh.uv_layers.new(name=name).data.foreach_set('uv', c[..., 3 + 2 * k:5 + 2 * k].reshape(-1))
    thing = bpy.data.objects.new('m', mesh)
    bpy.context.scene.collection.objects.link(thing)
    m = thing.modifiers.new('b', 'BEVEL')
    m.width, m.segments, m.limit_method, m.angle_limit, m.use_clamp_overlap = float(width), 2, 'ANGLE', np.radians(33), True
    thing.modifiers.new('t', 'TRIANGULATE')
    done = thing.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    n = len(done.loops)
    index, points = np.empty(n, int), np.empty(len(done.vertices) * 3)
    done.loops.foreach_get('vertex_index', index)
    done.vertices.foreach_get('co', points)
    part = np.empty((n, 7))
    part[:, :3] = points.reshape(-1, 3)[index]
    for k, name in enumerate(('picture', 'light')):
        uv = np.empty(n * 2)
        done.uv_layers[name].data.foreach_get('uv', uv)
        part[:, 3 + 2 * k:5 + 2 * k] = uv.reshape(-1, 2)
    out.append(part.reshape(-1, 3, 7))
    owner.append(np.full(n // 3, number))
    bpy.data.objects.remove(thing)
np.savez(target, corners=np.concatenate(out), owner=np.concatenate(owner))
