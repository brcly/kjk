"""Round the hard edges of the Enclave's meshes.

blender -b --factory-startup -P blender_dantooine_bevel.py -- in.npz out.npz

Each mesh keeps its own texture and light coordinates on every corner.
"""
import sys
from math import radians

import bmesh
import bpy
import numpy as np

source, target = sys.argv[sys.argv.index('--') + 1:]
data, out = np.load(source), {}
for key in data['names']:
    points, faces, corners = (data[f'{key}_{part}'] for part in ('points', 'faces', 'corners'))
    width, turn = data[f'{key}_bevel']
    mesh = bmesh.new()
    spots = [mesh.verts.new(p) for p in points]
    layers = [mesh.loops.layers.uv.new(name) for name in ('art', 'light')]
    for face, values in zip(faces.tolist(), corners):
        try:
            made = mesh.faces.new([spots[i] for i in face])
        except ValueError:
            continue    # The original has a few doubled triangles.
        for loop, value in zip(made.loops, values):
            loop[layers[0]].uv, loop[layers[1]].uv = value[:2], value[2:]
    mesh.normal_update()
    bmesh.ops.dissolve_limit(mesh, angle_limit=radians(.6), use_dissolve_boundaries=False,
                             verts=mesh.verts, edges=mesh.edges, delimit={'UV'})
    sharp = [edge for edge in mesh.edges if edge.is_manifold and edge.calc_face_angle(0) > radians(turn)
             and edge.calc_length() > width * 2]
    bmesh.ops.bevel(mesh, geom=sharp, offset=width, offset_type='OFFSET', segments=2, profile=.5,
                    affect='EDGES', clamp_overlap=True, loop_slide=True)
    bmesh.ops.triangulate(mesh, faces=mesh.faces)
    mesh.verts.index_update()
    out[f'{key}_points'] = np.array([v.co for v in mesh.verts], 'f8')
    out[f'{key}_faces'] = np.array([[loop.vert.index for loop in face.loops] for face in mesh.faces])
    out[f'{key}_corners'] = np.array([[(*loop[layers[0]].uv, *loop[layers[1]].uv) for loop in face.loops]
                                      for face in mesh.faces], 'f8')
    mesh.free()
np.savez(target, **out)
