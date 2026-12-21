"""Create an editable Blender study of the spare bunk. Run inside Blender."""
from math import cos, exp, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def mesh_object(name, vertices, faces, uv, materials, collection):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    layer = mesh.uv_layers.new(name='Cloth pattern' if 'rs_turnback' in materials else 'Cloth metres')
    for loop in mesh.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    for slot in materials:
        mesh.materials.append(bpy.data.materials[slot])
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def cushion(collection):
    # A pair of sewn panels, with puckering concentrated at the four edges.
    vertices, uv, faces = [], [], []
    nx, ny = 48, 28
    for sign in (1, -1):
        start = len(vertices)
        for j in range(ny+1):
            v = 2*j/ny - 1
            for i in range(nx+1):
                u = 2*i/nx - 1
                x = .389*u*(1-.032*(1-v*v))
                y = .226*v*(1-.065*(1-u*u))
                puff = ((1-u*u)*(1-v*v))**.36
                seam = .029 + .012*sin(5*u+v)*v**4 + .007*sin(8*v-3*u)*u**4
                if sign > 0:
                    gathers = sin(32*u + 3*v + 1.5*sin(11*u))*v**6 + sin(20*v - 4*u)*u**6
                    dent = .049*exp(-10*((u+.16)**2 + .7*v*v))
                    z = seam + .003 + puff*(.126 + .029*gathers - dent)
                else:
                    # Compress the underside against the mattress over a broad contact patch.
                    z = .0002 + (seam-.003)*(1-puff)**4
                vertices.append((x, y, z))
                uv.append((x, y))
                if i and j:
                    k = len(vertices)-1
                    faces.append((k-nx-2, k-nx-1, k, k-1)[::sign])
    # A contrasting welt follows the edge of the pillowcase.
    first = len(faces)
    ring = list(range(nx)) + [nx+j*(nx+1) for j in range(ny)]
    ring += [start-1-i for i in range(nx)] + [j*(nx+1) for j in range(ny, 0, -1)]
    for a, b in zip(ring, ring[1:]+ring[:1]):
        faces.append((a, a+start, b+start, b))
    obj = mesh_object('Linen • piped pillow', vertices, faces, uv, ['rs_linen', 'rs_band'], collection)
    for face in list(obj.data.polygons)[first:]:
        face.material_index = 1
    obj.location = (-.038, -1.028, 0)
    obj.rotation_euler.z = .046
    obj.modifiers.new('Cotton batting', 'SUBSURF').levels = 1


def blanket(collection):
    vertices, uv, faces = [], [], []
    nx, ny = 58, 74
    for j in range(ny+1):
        for i in range(nx+1):
            u = i/nx
            t = j/ny
            # A single-berth issue blanket. Keep the foot and long edges
            # inside the raised burgundy lip even after the cloth settles.
            x = 1.358*(u-.5) + .013*sin(5*t)
            # Turn the head end back diagonally over a rounded fold.
            turn = .398 + .067*x + .016*sin(4*x)
            distance = 2.36*t - turn
            radius = .065
            angle = min(pi, max(0, -distance/radius))
            y = -.661 + .015*sin(5*x) + .029*x
            y += max(0, distance) - radius*sin(angle) + max(0, -distance-pi*radius)
            z = .117 + radius*(1-cos(angle))
            z += .026*sin(8*x+5*y) + .028*sin(16*y-5*x+.8*cos(9*x))
            z += .012*sin(21*x+4*sin(4*y)) + .005*sin(29*y+9*x)
            vertices.append((x, y, z))
            # The binding, turned facing and repair follow the uncut cloth.
            uv.append((u, t))
            if i and j:
                k = len(vertices)-1
                faces.append((k-nx-2, k-nx-1, k, k-1))
    obj = mesh_object('Watch blanket • folded back', vertices, faces, uv,
                      ['rs_turnback'], collection)
    return obj


def settle(obj, scene):
    # These simplified contact guides are viewport references only.
    # Local origin at mattress top. Allow fabric to rest on the frame lip.
    for name, size, z, bevel in (('Mattress', (1.4, 2.71, .091), -.0455, .023),
                                 ('Frame', (1.70, 3.318, .142), -.1595, .056)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .134 if name == 'Frame' else 0, z))
        block = bpy.context.object
        block.name = name
        block.dimensions = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        mod = block.modifiers.new('Soft edge', 'BEVEL')
        mod.width = bevel
        mod.segments = 4
        block.modifiers.new('Contact', 'COLLISION')
        block.collision.thickness_outer = .006
        block.collision.cloth_friction = 12
        block.data.materials.append(bpy.data.materials['rs_linen' if name == 'Mattress' else 'Frame paint'])
        block.hide_render = True

    sim = obj.modifiers.new('Gravity drape', 'CLOTH')
    settings = sim.settings
    settings.quality = 10
    settings.mass = .24
    settings.bending_stiffness = .045
    settings.tension_stiffness = 35
    settings.compression_stiffness = 30
    settings.shear_stiffness = 12
    settings.air_damping = 2
    collision = sim.collision_settings
    collision.collision_quality = 4
    collision.distance_min = .012
    collision.use_self_collision = True
    collision.self_distance_min = .011
    collision.self_impulse_clamp = .05
    collision.impulse_clamp = .05
    collision.self_friction = 8
    bpy.context.view_layer.objects.active = obj
    for frame in range(1, 26):
        scene.frame_set(frame)
    # Freeze only physics. Keep the topology and UVs editable with live finishing modifiers.
    bpy.ops.object.modifier_apply(modifier=sim.name)
    scene.frame_set(1)
    relax = obj.modifiers.new('Relax small creases', 'SMOOTH')
    relax.factor = .48
    relax.iterations = 2
    obj.modifiers.new('Soften creases', 'SUBSURF').levels = 1
    shell = obj.modifiers.new('Wool thickness', 'SOLIDIFY')
    shell.thickness = .009
    # Cloth collision uses a safety distance. Close the remaining air gap
    # after the simulation, retaining the nine millimetre blanket thickness.
    shell.offset = 0
    obj.location.z = -.011
    shell.use_even_offset = False
    for block in scene.objects:
        if block.type == 'MESH' and block != obj:
            block.modifiers.remove(block.modifiers['Contact'])
            block.hide_select = True


def build(path):
    if path.exists():
        raise FileExistsError(f'Choose a new file to protect artist edits: {path}')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    if path.suffix != '.blend':
        raise ValueError('Choose a .blend output file')
    scene.unit_settings.system = 'METRIC'
    collection = bpy.data.collections.new('Bedding')
    scene.collection.children.link(collection)
    for name, color in [('rs_turnback', (.073, .113, .153)), ('rs_linen', (.62, .48, .33)),
                        ('rs_band', (.26, .15, .065)), ('Frame paint', (.19, .035, .031))]:
        material = bpy.data.materials.new(name)
        material.diffuse_color = (*color, 1.)
        material.roughness = .92
    quilt = blanket(collection)
    settle(quilt, scene)
    cushion(collection)
    bpy.ops.object.select_all(action='DESELECT')
    quilt.select_set(True)
    bpy.context.view_layer.objects.active = quilt
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.shading.color_type = 'MATERIAL'
            view.shading.show_cavity = True
            view.overlay.show_overlays = False
            view.region_3d.view_distance = 3.7
            view.region_3d.view_rotation = Vector((-2, 3, 2)).to_track_quat('Z', 'Y')
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--')+1]).resolve())
