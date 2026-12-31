"""Builds the rooms of Dantooine as a mod.

    build.py <export of the original rooms> <mod folder>
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import garden  # noqa: E402
import lightmap  # noqa: E402
import materials  # noqa: E402
import room_file  # noqa: E402

GLOW = {'dan_lamp'}          # Paints that shine by themselves and take no baked light.


def joined(meshes, **facts):
    first = np.cumsum([0] + [len(m['points']) for m in meshes])
    return {k: np.concatenate([m[k] for m in meshes]) for k in ('points', 'normals', 'uv', 'uv2')} | dict(
        faces=np.concatenate([m['faces'] + n for m, n in zip(meshes, first)])) | facts


def room(export, mod, place):
    """Writes one room. New parts of one paint become one mesh, and all of them share one light texture."""
    old = room_file.read(export / f'{place.ROOM}.glb')[1]
    number = {mesh['node']: mesh['kjk_index'] for mesh in old}
    parts = place.parts()
    lightmap.unwrap([part for part in parts if part['texture'] not in GLOW])
    groups = {}
    for part in parts:
        corner = part.get('corner', np.arange(len(part['positions'])))
        groups.setdefault(part['texture'], []).append(dict(points=part['positions'][corner], normals=part['normals'][corner],
                                                           uv=part['uv'][corner] / materials.TILE[part['texture']], uv2=part.get('uv2', np.zeros((len(corner), 2))), faces=part.get('faces', part['indices'])))
    meshes = [lightmap.slim(joined(group, name=f'new-{texture}', texture=texture, template=number[place.UNLIT if texture in GLOW else place.LIT],
                                   lightmap=None if texture in GLOW else f'{place.ROOM}_new')) for texture, group in groups.items()]
    path = mod / 'rooms' / f'{place.ROOM}.glb'
    room_file.write(path, [mesh['kjk_index'] for mesh in old if mesh['node'] not in place.KEEP], meshes, small=True)
    print(place.ROOM, sum(len(mesh['faces']) for mesh in meshes), 'triangles,', round(path.stat().st_size / 1e6, 1), 'MB')


if __name__ == '__main__':
    room(Path(sys.argv[1]), Path(sys.argv[2]), garden)
