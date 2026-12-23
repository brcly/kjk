"""Both Taris drums use the same revolved section and clocking."""

from math import cos, sin, tau

import bpy


def table(parent, *, lid='slate'):
    # Follow one continuous skin from the sole to the upper face. The
    # original skirt is open underneath. Carry its load back to the foot.
    # Each row gives radius, height and the finish going to the next row.
    foot, skirt, joint, inlay = 'plinth', 'drum', 'join', 'brass'
    rows = [
        (.557, 0, joint), (.578, .002, joint), (.578, .012, joint),
        (.591, .012, foot), (.597, .016, foot), (.5985, .022, foot),
        (.5985, .110, foot), (.5985, .20, foot), (.5985, .266, foot), (.596, .274, foot),
        (.591, .277, joint), (.580, .277, joint), (.580, .289, joint),
        (.609, .289, foot), (.622, .294, foot), (.631, .300, joint),
        (.735, .300, joint), (.845, .300, joint), (.955, .300, joint),
        (1.065, .300, joint), (1.175, .300, joint), (1.201, .300, skirt),
        (1.217, .300, skirt), (1.224, .303, skirt), (1.268, .346, skirt),
        (1.2714, .353, skirt), (1.2714, .465, skirt), (1.2714, .584, skirt),
        (1.2714, .695, skirt), (1.268, .703, skirt), (1.224, .746, skirt),
        (1.217, .74875, skirt), (1.202, .74875, skirt), (1.199, .746, joint),
        (1.197, .742, joint), (1.191, .742, joint), (1.189, .746, lid),
        (1.185, .74875, lid),
    ]
    # One narrow metal inlay catches the light. The rest of the top stays plain.
    rows.extend([(1.140, .74875, lid), (1.068, .74875, lid), (1.0615, .74875, lid), (1.060, .74875, joint), (1.0585, .7465, joint),
                 (1.0565, .7465, inlay), (1.0555, .7488, inlay), (1.0455, .7488, inlay),
                 (1.0445, .7465, joint), (1.0425, .7465, joint), (1.041, .74875, lid),
                 (1.0395, .74875, lid), (1.033, .74875, lid)])
    rows.extend((i*.19, .74875, lid) for i in range(5, 0, -1))

    # Twelve recessed seams around the rim, as on the original wrapping.
    divisions = 12
    samples = [(0, .006), (.004, .006), (.007, .001), (.011, 0)]
    samples += [(i/16, 0) for i in range(1, 16)]
    samples += [(1-u, depth) for u, depth in reversed(samples[1:4])]
    around = [(i+u, depth) for i in range(divisions) for u, depth in samples]
    count = len(around)
    verts, faces, slots, uvs = [], [], [], []
    for r, z, _ in rows:
        for i, (u, depth) in enumerate(around):
            if r < .65 and z <= .30:
                u = divisions*i/count
            a = tau*u/divisions
            # Fade each recess into both rolled edges of the casing.
            recess = depth*min(1, max(0, (r-1.202)/.015))
            verts.append(((r-recess)*cos(a), (r-recess)*sin(a), z))
    for j, (_, _, mat) in enumerate(rows[:-1]):
        for i, (u, _) in enumerate(around):
            a, b = j*count+i, j*count+(i+1)%count
            v = around[i+1][0] if i+1 < count else divisions
            faces.append((a, b, b+count, a+count))
            slots.append(mat)
            # Keep a continuous grain over four repeats. The seam wraps
            # per loop so even the last sector has a full-width UV span.
            if mat == lid:
                uv = [(.5+verts[k][0]/2.44, .5+verts[k][1]/2.44) for k in faces[-1]]
            elif mat == joint and rows[j][1] == rows[j+1][1]:
                uv = [verts[k][:2] for k in faces[-1]]
            else:
                repeats = 4 if mat == skirt else 2
                if mat == skirt:
                    uv = [(t*repeats/divisions, (verts[k][2]-.30)/.44875)
                          for t, k in zip((u,v,v,u), faces[-1])]
                else:
                    uv = [(t*repeats/count, verts[k][2])
                          for t, k in zip((i,i+1,i+1,i), faces[-1])]
            uvs.extend(uv)
    for row, mat, direction in [(0, joint, -1), (len(rows)-1, lid, 1)]:
        center = len(verts)
        verts.append((0, 0, rows[row][1]))
        for i in range(count):
            faces.append((center, row*count+i, row*count+(i+direction)%count))
            uvs.extend((.5+verts[k][0]/2.44, .5+verts[k][1]/2.44) for k in faces[-1])
            slots.append(mat)

    mesh = bpy.data.meshes.new('Pedestal, return and rolled shell')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    layer = mesh.uv_layers.new(name='Turned surfaces')
    for loop, uv in zip(layer.data, uvs, strict=True):
        loop.uv = uv
    finishes = [foot, skirt, lid, joint, inlay]
    for mat in finishes:
        mesh.materials.append(bpy.data.materials['rs_'+mat])
    for face, mat in zip(mesh.polygons, slots, strict=True):
        face.material_index = finishes.index(mat)
        face.use_smooth = True
    obj = bpy.data.objects.new('Round table', mesh)
    parent.objects.link(obj)
