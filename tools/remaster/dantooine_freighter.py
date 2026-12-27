"""The freighter on the roof of the Sandral estate (`danm14ad`).

The start is the original's own mesh, so the outline, the size and the place
stay the same. `ebon_hawk.py` cuts it into hull plates and adds the fittings.
The original's texture decides which plates are yellow, and where the ship
has machinery, windows and engines. The glowing plates in the engines are
still the original's.

Coordinates are metres. The ship lies along x with the nose towards -x.
"""
import numpy as np
from PIL import Image

import ebon_hawk
from dantooine_paint import blur
from ebon_hawk import OCHRE, PALE, RED, SLATE, WHITE, Hull, moved
from hardware import Kit, tilt
from meshwork import unit

SKIN, GLOW, BODY = 'lda_freightl01', 'engine', 'i-wing'
# The middle of the ship, and the way from its nose to its engines.
MIDDLE, AFT = np.array([340.032, 120.128, 66.629]), np.array([-.25682, -.96646, 0])
TURN = np.stack([AFT, np.cross([0, 0, 1], AFT), [0, 0, 1]])
# The Ebon Hawk's round hull and engines lie at places above x = 1.4. This
# ship is built far away from them, so that none of their rules apply to it.
AWAY = np.array([-100., 0, 0])
GLASS = 'ds_glass'


def paints(picture):
    """For every texel of the original, its paint and how yellow it is."""
    colour = np.asarray(Image.open(picture).convert('RGB').resize((1024, 1024), Image.LANCZOS), 'f4')
    r, g, b = (blur(colour[..., i], 4.) for i in range(3))
    yellow = blur(np.clip((r - b - 55) / 40, -1, 1).astype('f4'), 3.)
    paint = np.where(yellow > 0, OCHRE, np.where((b > r + 6) & (r > 60) | (blur(colour.mean(-1), 16.) < 116), SLATE, WHITE))
    return (paint, yellow.astype('f4')), colour.mean(-1), yellow


def roles(soup, uv, light, yellow):
    """What each triangle shows. Black ones are windows and engine mouths,
    and dark ones with strong contrast are machinery."""
    at = np.stack(np.meshgrid(np.arange(1, 9), np.arange(1, 9)), -1).reshape(-1, 2) / 10
    at = at[at.sum(1) < .95]
    share = np.column_stack([1 - at.sum(1), at])
    seen = np.einsum('sk,tkc->tsc', share, uv)
    shade = ebon_hawk.look(light, seen)
    plain = (ebon_hawk.look(yellow, seen) < 0).mean(1) > .6
    out = np.full(len(uv), 'plate', object)
    middle = np.median(shade, 1)
    dark, dim = plain & ((middle < 78) | (middle < 98) & (shade.std(1) > 20)), plain & (middle < 104)
    # Both halves of one flat face show the same thing.
    normal = unit(np.cross(soup[:, 1] - soup[:, 0], soup[:, 2] - soup[:, 0]))
    owner = {}
    for index, tri in enumerate(soup.round(2) + 0.):
        ends = [tuple(corner) for corner in tri.tolist()]
        for k in range(3):
            owner.setdefault(tuple(sorted((ends[k], ends[(k + 1) % 3]))), []).append(index)
    pairs = [t for t in owner.values() if len(t) == 2 and normal[t[0]] @ normal[t[1]] > .995]
    for a, b in pairs:
        if dark[a] and dim[b] or dark[b] and dim[a]:
            out[[a, b]] = 'pipes'
    out[dark] = 'pipes'
    out[np.percentile(shade, 80, 1) < 22] = 'hole'
    return out


class Freighter(Hull):
    def sectors(self, pieces):
        self.split(pieces, [], np.eye(2))

    def redness(self, corners):
        return ebon_hawk.look(self.classes, corners[..., 3:5])

    def shade(self, pieces, family):
        if family == RED:
            return OCHRE
        seen = ebon_hawk.look(self.shades, pieces[..., 3:5].mean(1))
        chance = self.rng.uniform()
        return SLATE if (seen == SLATE).mean() > .6 or chance < .06 else PALE if chance < .30 else WHITE


def turbines():
    """The parts inside the two engine mouths."""
    kit = Kit(61)
    for side in (-1, 1):
        at = np.array([11.24, side * 3.70, -.17])
        kit.turned('eh_burnt', [(0, .86), (.13, .84), (.15, .80), (.13, .76), (.02, .72)], at, (1, 0, 0), 56)
        kit.turned('ds_dark', [(.02, .73), (.03, .30), (.03, 0)], at, (1, 0, 0), 56)
        kit.turned('eh_metal', [(.02, .30), (.10, .28), (.17, .18), (.20, 0)], at, (1, 0, 0), 40)
        for index in range(24):
            vane = Kit(800 + index)
            vane.block('eh_metal', (.05, -.012, .27), (.10, .012, .74), .004, turn=tilt(28, 2), middle=(.07, 0, .5))
            kit.merge(moved(vane, tilt(index * 15, 0), at))
    return moved(kit, np.eye(3), AWAY)


def build(meshes, art):
    """The surfaces for a room file. `meshes` are in the area's coordinates."""
    classes, light, yellow = paints(art / f'{SKIN}.png')
    out = []
    for mesh in meshes:
        points = (mesh['points'] - MIDDLE) @ TURN.T + AWAY
        soup = points[mesh['faces']]
        faces = mesh['faces'][np.linalg.norm(np.cross(soup[:, 1] - soup[:, 0], soup[:, 2] - soup[:, 0]), axis=1) > 1e-5]
        soup = points[faces]
        # The landing legs are bare metal.
        role = roles(soup, mesh['uv'][faces], light, yellow) if mesh['node'] == BODY else np.full(len(faces), 'ramp', object)
        window = (role == 'hole') & (soup.mean(1)[:, 0] - AWAY[0] < 0)
        role[window] = 'pipes'
        corners = np.concatenate([mesh['uv'], mesh['uv2']], 1)
        made = Freighter(soup, corners[faces], classes, role)
        for skin, m in made.surfaces().items():
            if skin == 'eh_metal' and mesh['node'] != BODY:
                m = ebon_hawk.backed(skin, m)
            out.append(dict(texture=skin, lightmap=mesh['lightmap'], positions=m['points'], normals=m['normals'], uv=m['uv'],
                            uv2=m['uv2'], indices=m['faces'].ravel()))
        kit = ebon_hawk.fitted(made.cells)
        flat = unit(np.cross(soup[:, 1] - soup[:, 0], soup[:, 2] - soup[:, 0]))
        kinds = (GLASS, window), ('eh_gun', (role == 'pipes') & ~window)
        for skin, mine in kinds:
            if mine.any():
                kit.add(skin, soup[mine].reshape(-1, 3), np.repeat(flat[mine], 3, 0), np.arange(mine.sum() * 3).reshape(-1, 3))
        bays = faces[kinds[1][1]]
        for number, group in enumerate(ebon_hawk.groups(points, bays, np.cos(np.radians(8))) if len(bays) else []):
            patch = ebon_hawk.Patch(points[bays[group]])
            size = patch.high - patch.low
            if size[0] > .3 and size[1] > .15:
                kit.merge(ebon_hawk.machinery(points[bays[group]], 700 + number, 1.1))
        if mesh['node'] == BODY:
            kit.merge(turbines())
        out += [part | dict(positions=part['positions'] - ebon_hawk.MIDDLE) for part in ebon_hawk.lit(kit, points, faces, mesh['uv2'], mesh['lightmap'])]
    for part in out:
        part.update(positions=(part['positions'] - AWAY) @ TURN + MIDDLE, normals=part['normals'] @ TURN,
                    texture=part['texture'].replace('eh_ochre', 'fr_gold'))
    print('freighter', sum(len(part['indices']) // 3 for part in out), 'triangles', flush=True)
    return out
