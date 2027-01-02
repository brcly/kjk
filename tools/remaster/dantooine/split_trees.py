"""Splits meshes that hold two trees, so that each tree can grow a crown of its own.

    split_trees.py <room.glb> <new.glb> <axis, 0 or 1> <place on the axis in the room> <node> [<node> ...]

The part beyond the place keeps the node's name, and the part before it gets the name with `_b` at the end.
"""
import copy
import json
import struct
import sys
from pathlib import Path

import numpy as np

path, to, axis, place, names = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), sys.argv[5:]
data = Path(path).read_bytes()
size = struct.unpack_from('<I', data, 12)[0]
head, body = json.loads(data[20:20 + size]), bytearray(data[28 + size:])


def column(number, width):
    a = head['accessors'][number]
    start = head['bufferViews'][a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(bytes(body), {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']], a['count'] * (width if a['type'] == 'VEC3' else 1), start).reshape(-1, width)


def stored(faces):
    body.extend(b'\0' * (-len(body) % 4))
    head['bufferViews'].append(dict(buffer=0, byteOffset=len(body), byteLength=faces.size * 4))
    body.extend(faces.astype('<u4').tobytes())
    head['accessors'].append(dict(bufferView=len(head['bufferViews']) - 1, componentType=5125, count=faces.size, type='SCALAR'))
    return len(head['accessors']) - 1


roots = next(nodes for nodes in [s['nodes'] for s in head['scenes']] + [n.get('children', []) for n in head['nodes']] if any(head['nodes'][k].get('extras', {}).get('node') in names for k in nodes))
for node in list(head['nodes']):
    name = node.get('extras', {}).get('node')
    if name not in names:
        continue
    mesh = head['meshes'][node['mesh']]
    part = mesh['primitives'][0]
    faces, points = column(part['indices'], 3), column(part['attributes']['POSITION'], 3)
    far = points[faces][..., axis].mean(1) > place
    other, twin = copy.deepcopy(mesh), copy.deepcopy(node)
    part['indices'], other['primitives'][0]['indices'] = stored(faces[far]), stored(faces[~far])
    for thing in (other, twin):
        if 'name' in thing:
            thing['name'] = thing['name'].replace(name, name + '_b')
        if 'node' in thing.get('extras', {}):
            thing['extras']['node'] = name + '_b'
    twin['mesh'] = len(head['meshes'])
    head['meshes'].append(other)
    roots.append(len(head['nodes']))
    head['nodes'].append(twin)
    print(name, far.sum(), (~far).sum(), 'triangles')
head['buffers'][0]['byteLength'] = len(body)
text = json.dumps(head).encode()
text += b' ' * (-len(text) % 4)
body += b'\0' * (-len(body) % 4)
Path(to).write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(body)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(body), b'BIN\0') + body)
