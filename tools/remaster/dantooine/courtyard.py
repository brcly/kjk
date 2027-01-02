"""The open courtyard of the Enclave, room `m13aa_01a`: its trees, rocks, grass and ivy, and the Ebon Hawk. Also the two trees of the Council, `m13aa_04a`.

`estate.py` builds the walls, the paving and the planters, and calls `parts` for the rest. The folder of the exported rooms also needs
`m12aa_01p.glb` and its `.json`, which is the cockpit of the module `ebo_m12aa`, and `lda_ehawk01.png`, the original picture of the hull.
"""
import numpy as np

import hawk
import land
import lightmap
import room_file
import wild

ROOM, COUNCIL = 'm13aa_01a', 'm13aa_04a'
COCKPIT_LIGHT = ROOM + '_cab'       # The cockpit gets a light picture of its own.
# The original pictures, the new paint, the longest edge in metres and how round the faces become.
GROWN = {'lda_rock06': ('dan_lichen', .16, .55), 'lda_bark04': ('dan_bark', .15, .7), 'lda_grass07': ('dan_meadow', 1.0, .75)}


def mesh_of(name, template, light, points, normals, uv, uv2):
    return dict(name=name, texture=name.split('-')[0], template=template, lightmap=light, data=np.concatenate([points, normals, uv, uv2], -1).reshape(-1, 10))


def grown(export, room, offset):
    """The trunks, the rocks and the ground under the grass."""
    out, hide = [], []
    for picture, (paint, limit, round_) in GROWN.items():
        points, faces, extra, owner, meshes = land.gather(export, room, picture)
        points, faces, extra, owner, rim = land.divide(points, faces, extra, owner, limit, round_, lambda p: np.zeros(len(p), bool), None)
        if paint != 'dan_meadow':
            points = land.shaped(paint, points, faces, extra, owner, rim)
        normals = land.normals_of(points, faces)
        e, corners = extra.reshape(len(faces), 3, 7), points[faces]
        uv = corners[..., :2] / 3 if paint == 'dan_meadow' else e[..., :2]
        if paint == 'dan_lichen':
            axis, p = abs(e[..., 4:]).argmax(-1)[..., None], corners / wild.STONE[0]
            uv = np.where(axis == 0, p[..., [1, 2]], np.where(axis == 1, p[..., [0, 2]] + .37, p[..., :2] + .61))
        for k, m in enumerate(meshes):
            rows = owner == k
            hide.append(m['number'])
            out.append(mesh_of(f"{paint}-{m['node']}", m['number'], m['light'], corners[rows] - offset, normals[faces[rows]], uv[rows], e[rows][..., 2:4]))
    return out, hide


def ivy(m, offset):
    """The slanted edge of the roof becomes moss, and the engine grows real ivy from it. The flat picture of ivy in front of the wall goes."""
    f = np.asarray(m['faces'])
    p, uv2 = np.asarray(m['points'], float)[f], np.asarray(m['uv2'], float)[f]
    flat = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    flat /= np.linalg.norm(flat, axis=1)[:, None] + 1e-12
    top = flat[:, 2] > .3
    p, uv2, flat = p[top], uv2[top], flat[top]
    return mesh_of('dan_yardmoss-roof', m['kjk_index'], m['lightmap'], p, np.repeat(flat[:, None], 3, 1), (p + offset)[..., :2] / 2, uv2)


def ship(export, all_, offset):
    """The Ebon Hawk, and the numbers of the original's meshes that it replaces."""
    def simple(m, place):
        return dict(node=m['node'].split(':')[-1], texture=str(m['texture']).lower(), lightmap=m['lightmap'], points=np.asarray(m['points'], float) + place, uv=np.asarray(m['uv'], float),
                    uv2=np.asarray(m['uv2'], float) if m['uv2'] is not None else np.zeros((len(m['points']), 2)), faces=np.asarray(m['faces'], int))
    old = [m for m in all_ if m['node'].split(':')[-1] in hawk.REPLACED]
    head, room = room_file.read(export / f'{hawk.COCKPIT}.glb')
    room = [simple(m, head['room_offset']) for m in room if str(m['texture']).lower() in hawk.COCKPIT_SKINS and len(m['faces'])]
    made = hawk.build([simple(m, offset) for m in old], export, room)
    number = {m['node'].split(':')[-1]: m['kjk_index'] for m in old}
    cabin = [part for part in made if part.get('lightmap') == hawk.CABIN]
    for part in cabin:
        part['indices'] = part['indices'].reshape(-1, 3)
    lightmap.unwrap(cabin, 1024)
    out = []
    for part in made:
        faces = part.get('faces', part['indices']).reshape(-1, 3)
        corner = part.get('corner', np.arange(len(part['positions'])))[faces]
        light = COCKPIT_LIGHT if 'corner' in part else part.get('lightmap')
        uv2 = part['uv2'][faces] if light else np.zeros((len(faces), 3, 2))
        node = 'ebonhawkglass' if part['texture'] == 'eh_glass' else 'ebonhawkbody'
        out.append(mesh_of(f"{part['texture']}-ship", number[node], light, part['positions'][corner] - offset, part['normals'][corner], part['uv'][corner], uv2))
    return out, list(number.values())


def parts(export, all_, offset):
    out, hide = grown(export, ROOM, offset)
    leaf = next(m for m in all_ if m['texture'] == 'lda_ivy01')
    out.append(ivy(leaf, offset))
    more, gone = ship(export, all_, offset)
    return out + more, hide + gone + [leaf['kjk_index']]
