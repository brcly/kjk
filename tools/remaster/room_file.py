"""Read a room that `kjk export-room` wrote, and write a mod's `rooms/<room>.glb`.

The written file hides meshes of the original room and adds new ones. The rules
of the file are at the top of `crates/game/src/replacement.rs`. Lengths are
metres in the room's own space, with Z up.
"""
import json
import struct
from pathlib import Path

import numpy as np

KINDS = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
UP = [-0.7071067690849304, 0.0, 0.0, 0.7071067690849304]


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


def write(path, hide, add):
    """Hide the original meshes numbered `hide` and add the meshes `add`.

    An added mesh has `name`, `template` (the original mesh whose node and
    settings it takes), `texture`, `points`, `normals`, `uv` and `faces`. It may
    have a `lightmap`, and then it needs `uv2`.
    """
    body = bytearray()
    views, accessors, materials, meshes, nodes = [], [], [], [], []

    def store(values, kind, name, target):
        values = np.ascontiguousarray(values, kind)
        body.extend(b'\0' * (-len(body) % 4))
        views.append(dict(buffer=0, byteOffset=len(body), byteLength=values.nbytes, target=target))
        body.extend(values.tobytes())
        fact = dict(bufferView=len(views) - 1, componentType=5125 if kind == '<u4' else 5126,
                    count=len(values), type=name)
        if name == 'VEC3' and len(values):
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
    text = json.dumps(head, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    body.extend(b'\0' * (-len(body) % 4))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'glTF' + struct.pack('<II', 2, 28 + len(text) + len(body))
                     + struct.pack('<I', len(text)) + b'JSON' + text
                     + struct.pack('<I', len(body)) + b'BIN\0' + bytes(body))
