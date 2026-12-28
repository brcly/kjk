"""Read a room that `kjk export-room` wrote, and write a mod's `rooms/<room>.glb`.

The written file hides meshes of the original room and adds new ones. The rules
of the file are at the top of `crates/game/src/replacement.rs`. Lengths are
metres in the room's own space, with Z up.
"""
import json
import struct
from pathlib import Path

import numpy as np

KINDS = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
CODES = {kind: code for code, kind in KINDS.items()}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
UP = [-0.7071067690849304, 0.0, 0.0, 0.7071067690849304]
STEP = 2.0 ** -12  # A packed file places all points on one grid of 0.24 mm, so that edges that meet still meet.


def textures(path):
    """The names of the paints that a room or a model uses."""
    data = Path(path).read_bytes()
    head = json.loads(data[20:20 + struct.unpack_from('<I', data, 12)[0]])
    return {material['name'].split('|')[0] for material in head['materials']}


def read(path):
    """The room's facts, and its meshes with `points`, `normals`, `uv`, `uv2` and `faces`."""
    data = Path(path).read_bytes()
    size = struct.unpack_from('<I', data, 12)[0]
    head, body = json.loads(data[20:20 + size]), data[28 + size:]

    def values(number):
        a = head['accessors'][number]
        view = head['bufferViews'][a['bufferView']]
        start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
        width = WIDTH[a['type']]
        flat = np.frombuffer(body, KINDS[a['componentType']], a['count'] * width, start)
        return flat.reshape(-1, width) if width > 1 else flat

    meshes = []
    for node in head['nodes']:
        if 'mesh' not in node or 'kjk_index' not in node.get('extras', {}):
            continue
        part = head['meshes'][node['mesh']]['primitives'][0]
        a = part['attributes']
        meshes.append(node['extras'] | dict(
            points=values(a['POSITION']), normals=values(a['NORMAL']),
            uv=values(a['TEXCOORD_0']) if 'TEXCOORD_0' in a else None,
            uv2=values(a['TEXCOORD_1']) if 'TEXCOORD_1' in a else None,
            faces=values(part['indices']).reshape(-1, 3)))
    return head['asset']['extras'], meshes


def packed(mesh):
    """The mesh in pieces that fit 16-bit numbers. Each piece is at most 16 m long and has at most 65,535 corners.

    Longer triangles get pieces of their own, which keep 32-bit places.
    """
    points, normals = np.asarray(mesh['points'], float), np.asarray(mesh['normals'], float)
    lit = bool(mesh.get('lightmap'))
    grid = np.round(points / STEP).astype('i4')
    columns = [grid, np.round(normals * 127).astype('i4'), np.round(np.asarray(mesh['uv'], float) * 4096).astype('i4')]
    if lit:
        columns.append(np.round(np.clip(mesh['uv2'], 0, 1) * 65535).astype('i4'))
    rows, same = np.unique(np.concatenate(columns, 1), axis=0, return_inverse=True)
    faces = same.reshape(-1)[np.asarray(mesh['faces']).reshape(-1, 3)]
    a, b, c = (rows[faces[:, n], :3].astype(float) for n in range(3))
    faces = faces[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 0]  # Triangles that shrank to a line.
    long = np.ptp(rows[faces, :3], 1).max(1) > 65000
    out, waiting = [], [part for part in (faces[~long], faces[long]) if len(part)]
    while waiting:
        part = waiting.pop()
        used, new = np.unique(part, return_inverse=True)
        low, high = rows[used, :3].min(0), rows[used, :3].max(0)
        wide = (high - low).max() > 65000
        if len(used) > 65535 or wide and not np.ptp(rows[part, :3], 1).max() > 65000:
            middle = rows[part, :3].sum(1)
            along = middle[:, np.argmax(np.ptp(middle, 0))]
            first = along < np.median(along)
            if not first.any():
                first = np.arange(len(part)) < len(part) // 2
            waiting += [part[~first], part[first]]
            continue
        centre = 0 * low if wide else (low + high) // 2
        out.append(dict(wide=wide, points=rows[used, :3] - centre, centre=centre * STEP, normals=rows[used, 3:6], uv=rows[used, 6:8] / 4096,
                        uv2=rows[used, 8:10] if lit else None, faces=new.reshape(-1, 3)))
    return out


def write(path, hide, add, small=False):
    """Hide the original meshes numbered `hide` and add the meshes `add`.

    An added mesh has `name`, `template` (the original mesh whose node and
    settings it takes), `texture`, `points`, `normals`, `uv` and `faces`. It may
    have a `lightmap`, and then it needs `uv2`. A `small` file holds 16-bit and
    8-bit numbers (`KHR_mesh_quantization`) and has about half the size.
    """
    body = bytearray()
    views, accessors, materials, meshes, nodes = [], [], [], [], []

    def store(values, kind, name, target, whole=False):
        values = np.ascontiguousarray(values, kind)
        if values.ndim == 2 and values.itemsize * values.shape[1] % 4:  # Each corner begins at a multiple of 4 bytes.
            values = np.pad(values, ((0, 0), (0, 1)))
        body.extend(b'\0' * (-len(body) % 4))
        views.append(dict(buffer=0, byteOffset=len(body), byteLength=values.nbytes, target=target))
        body.extend(values.tobytes())
        if values.ndim == 2:
            views[-1]['byteStride'] = values.itemsize * values.shape[1]
        fact = dict(bufferView=len(views) - 1, componentType=CODES[kind], count=len(values), type=name)
        if whole:
            fact['normalized'] = True
        if name == 'VEC3' and len(values):
            values = values[:, :3]
            fact |= dict(min=values.min(0).tolist(), max=values.max(0).tolist())
        accessors.append(fact)
        return len(accessors) - 1

    # The game skips a mesh without a primitive and says nothing, so a hidden mesh
    # has one primitive with one corner and an empty triangle list.
    corner = store([[0, 0, 0]], '<f4', 'VEC3', 34962) if len(hide) else None
    none = store([], '<u4', 'SCALAR', 34963) if len(hide) else None
    for number in hide:
        nodes.append(dict(name=f'hide-{number}', extras=dict(kjk_index=int(number)), mesh=len(meshes)))
        meshes.append(dict(name=f'hide-{number}', primitives=[dict(attributes=dict(POSITION=corner), indices=none, mode=4)]))
    for mesh in add:
        points, normals = np.asarray(mesh['points'], 'f4'), np.asarray(mesh['normals'], 'f4')
        if not np.allclose(np.linalg.norm(normals, axis=1), 1, atol=1e-3):
            raise ValueError(f"{mesh['name']}: a normal does not have a length of 1")
        if len(mesh['texture']) > 16:
            raise ValueError(f"{mesh['texture']}: a texture name has at most 16 characters")
        if small:
            material = len(materials)
            materials.append(dict(name=f"{mesh['texture']}|{mesh.get('lightmap') or ''}"))
            for number, part in enumerate(packed(mesh)):
                a = dict(POSITION=store(part['points'] * STEP, '<f4', 'VEC3', 34962) if part['wide'] else store(part['points'], '<i2', 'VEC3', 34962, True),
                         NORMAL=store(part['normals'], 'i1', 'VEC3', 34962, True),
                         TEXCOORD_0=store(part['uv'], '<f4', 'VEC2', 34962))
                if part['uv2'] is not None:
                    a['TEXCOORD_1'] = store(part['uv2'], '<u2', 'VEC2', 34962, True)
                faces = store(part['faces'].reshape(-1), '<u2', 'SCALAR', 34963)
                name = f"{mesh['name']}-{number}" if number else mesh['name']
                nodes.append(dict(name=name, mesh=len(meshes), scale=[1 if part['wide'] else 32767 * STEP] * 3, translation=part['centre'].tolist(),
                                  extras=dict(kjk_add=True, template=int(mesh['template'])) | mesh.get('extras', {})))
                meshes.append(dict(name=name, primitives=[dict(attributes=a, indices=faces, material=material, mode=4)]))
            continue
        a = dict(POSITION=store(points, '<f4', 'VEC3', 34962), NORMAL=store(normals, '<f4', 'VEC3', 34962),
                 TEXCOORD_0=store(mesh['uv'], '<f4', 'VEC2', 34962))
        if mesh.get('lightmap'):
            a['TEXCOORD_1'] = store(mesh['uv2'], '<f4', 'VEC2', 34962)
        faces = store(np.asarray(mesh['faces']).reshape(-1), '<u4', 'SCALAR', 34963)
        materials.append(dict(name=f"{mesh['texture']}|{mesh.get('lightmap') or ''}"))
        nodes.append(dict(name=mesh['name'], mesh=len(meshes),
                          extras=dict(kjk_add=True, template=int(mesh['template'])) | mesh.get('extras', {})))
        meshes.append(dict(name=mesh['name'], primitives=[
            dict(attributes=a, indices=faces, material=len(materials) - 1, mode=4)]))
    root = dict(name='KJK_ZUP_ROOT', rotation=UP, children=list(range(1, len(nodes) + 1)))
    head = dict(asset=dict(version='2.0', generator='kjk remaster'), scene=0, scenes=[dict(nodes=[0])],
                nodes=[root, *nodes], meshes=meshes, materials=materials, accessors=accessors,
                bufferViews=views, buffers=[dict(byteLength=len(body))])
    if small:
        head |= dict(extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'])
    text = json.dumps(head, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    body.extend(b'\0' * (-len(body) % 4))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'glTF' + struct.pack('<II', 2, 28 + len(text) + len(body))
                     + struct.pack('<I', len(text)) + b'JSON' + text
                     + struct.pack('<I', len(body)) + b'BIN\0' + bytes(body))
