"""New light textures for the Dantooine grassland.

The original's light textures hold the low sun as well as the sky. The
remaster has a real sun, so these textures hold only the light of the painted
sky and the sunlight that bounces off the ground and the walls. They keep the
original's layout at four times its resolution or more.
"""
import hashlib
import os
import struct
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

LAMP, LEAF = 'lza_lit01', 'lda_leaf02'
# Fewer rays give a quick, noisy preview.
RAYS = int(os.environ.get('KJK_BAKE_RAYS', 256))
# How much brighter the sky's light is than its painted colour.
SKY = 3.6
YAWS, HEIGHTS = 128, 48


def linear(colour):
    return (np.asarray(colour, 'f8') / 255) ** 2.2


def mean(path):
    """The average linear colour of a texture."""
    return linear(np.asarray(Image.open(path).convert('RGB'))).reshape(-1, 3).mean(0)


def painted_sky(meshes, art, eye):
    """The sky room's painted colours, by height and yaw, from `eye`."""
    yaw = (np.arange(YAWS) + .5) / YAWS * 2 * np.pi
    high = np.arange(HEIGHTS) / (HEIGHTS - 1) * np.pi / 2
    high[0], high[-1] = .01, np.pi / 2 - .01
    ways = np.stack([np.cos(high)[:, None] * np.cos(yaw), np.cos(high)[:, None] * np.sin(yaw),
                     np.repeat(np.sin(high)[:, None], YAWS, 1)], -1).reshape(-1, 3)
    out, best = np.zeros((len(ways), 3)), np.full(len(ways), np.inf)
    for mesh in meshes:
        picture = np.asarray(Image.open(art / f"{mesh['texture']}.png").convert('RGB').resize((64, 64), Image.BOX))
        for face in mesh['faces']:
            a, b, c = mesh['points'][face] - eye
            u, w = b - a, c - a
            p = np.cross(ways, w)
            det = p @ u
            det = np.where(np.abs(det) < 1e-9, np.inf, det)
            s = -(p @ a) / det
            q = np.cross(-a, u)
            t, far = ways @ q / det, (w @ q) / det
            hit = (s >= -1e-4) & (t >= -1e-4) & (s + t <= 1.0001) & (far > 0) & (far < best)
            uv = mesh['uv'][face]
            at = uv[0] + s[hit, None] * (uv[1] - uv[0]) + t[hit, None] * (uv[2] - uv[0])
            column = np.clip((at[:, 0] % 1 * 64).astype(int), 0, 63)
            row = np.clip(((1 - at[:, 1] % 1) * 64).astype(int), 0, 63)
            out[hit], best[hit] = linear(picture[row, column]), far[hit]
    if np.isinf(best).any():
        raise ValueError('The sky has a gap')
    return out.reshape(HEIGHTS, YAWS, 3) * SKY


def renamed(name):
    area, rest = name.split('_', 1)
    new = ('dl_' if area == 'm14aa' else f'dl{area[1:3]}_') + rest
    # The engine allows 16 characters, and `_dir` needs four of them.
    return new if len(new) <= 12 else new.replace('_lm', '_')


def write_ways(ways, path):
    """The main direction of the light at half the size of the light texture,
    in the engine's axes, where Y points up. The alpha tells how much of the
    light comes from there."""
    tall, wide = ways.shape[0] // 2, ways.shape[1] // 2
    ways = ways.reshape(tall, 2, wide, 2, 4).sum((1, 3))
    long = np.linalg.norm(ways[..., :3], axis=-1)
    way = ways[..., [0, 2, 1]] * [1, 1, -1] / np.maximum(long, 1e-9)[..., None]
    share = np.clip(long / np.maximum(ways[..., 3], 1e-9), 0, 1)
    way[long <= 0] = 0, 1, 0
    picture = np.dstack([way * .5 + .5, np.where(long > 0, share, 0)])
    Image.fromarray(np.rint(picture * 255).astype('u1')).save(path)


def bake(baker, parts, sky, sun, old, out, bounces=1, lamps=1., lift={}, soft=None, directed=False, spots=()):
    """`parts` hold points, normals, uv2, faces, lightmap, albedo, cover and
    whether they are lamps, all in the area's own coordinates. Writes one
    texture for each lightmap and gives the new names. Rooms indoors need more
    `bounces` than open ground, and stronger `lamps`.
    `lift` brightens the shade of a room and leaves its bright spots alone.
    Light above `soft`, from 0 to 1, is dimmed evenly in all its colours, so
    that strong coloured light keeps its colour.
    `directed` also writes the main direction of the light as `<name>_dir`, so
    that the engine can light the fine relief of the surfaces.
    `spots` are lamps that shine down: place, colour, radius and the power of
    the cone. The light at a distance d is the colour divided by d squared."""
    names = sorted({p['lightmap'] for p in parts if p['lightmap']})
    originals = {name: Image.open(old / f'{name}.png').convert('RGB') for name in names}
    sizes = {name: tuple(side * (4 if max(image.size) >= 128 else 8) for side in image.size)
             for name, image in originals.items()}
    points, normals, uvs, faces, skins, start = [], [], [], [], [], 0
    kind = np.dtype([('albedo', '<f4', 3), ('glow', '<f4', 3), ('cover', '<f4'), ('map', '<i4')])
    for part in parts:
        count = len(part['points'])
        points.append(part['points'])
        normals.append(part['normals'])
        uvs.append(np.column_stack([part['uv2'][:, 0], 1 - part['uv2'][:, 1]]))
        faces.append(part['faces'] + start)
        skin = np.zeros(len(part['faces']), kind)
        skin['albedo'], skin['cover'] = part['albedo'], part['cover']
        skin['map'] = names.index(part['lightmap']) if part['lightmap'] else -1
        if part['lamp']:
            skin['glow'] = np.array(part['albedo']) * [.55, .95, 1.0] * lamps
        if 'glow' in part:
            skin['glow'] = part['glow']
        skins.append(skin)
        start += count
    points, faces, skins = np.concatenate(points), np.concatenate(faces), np.concatenate(skins)
    data = b''.join([
        struct.pack('<8I', 0x32594b53, len(points), len(faces), len(names), sky.shape[1], sky.shape[0], RAYS, bounces | 256 * directed | 512 * bool(spots)),
        np.array([*(np.array(sun['way']) / np.linalg.norm(sun['way'])), *sun['rgb']], '<f4').tobytes(),
        sky.astype('<f4').tobytes(), np.array([sizes[n] for n in names], '<u4').tobytes(),
        points.astype('<f4').tobytes(), np.concatenate(normals).astype('<f4').tobytes(),
        np.concatenate(uvs).astype('<f4').tobytes(), faces.astype('<u4').tobytes(), skins.tobytes(),
        struct.pack('<I', len(spots)) + np.array([(*at, *rgb, radius, narrow) for at, rgb, radius, narrow in spots], '<f4').tobytes() if spots else b''])
    # KJK_BAKE_CACHE names a folder for raw results, so that a new `lift`
    # does not need a new bake.
    cache = os.environ.get('KJK_BAKE_CACHE')
    kept = Path(cache) / hashlib.sha256(Path(baker).read_bytes() + data).hexdigest() if cache else None
    if kept and kept.exists():
        result = np.fromfile(kept, '<f4')
    else:
        result = np.frombuffer(subprocess.run([str(baker)], input=data, stdout=subprocess.PIPE, check=True).stdout, '<f4')
        if kept:
            result.tofile(kept)
    at = 0
    for name in names:
        wide, tall = sizes[name]
        light = result[at:at + wide * tall * 4].reshape(tall, wide, 4)
        at += wide * tall * 4
        colour, more = np.clip(light[..., :3], 0, None), lift.get(name.rsplit('_', 1)[0], 1)
        if soft is not None:
            peak = np.maximum(colour.max(-1, keepdims=True), 1e-9)
            dimmed = soft + (1 - soft) * (1 - np.exp((soft - peak) / (1 - soft)))
            colour = colour * np.where(peak > soft, dimmed / peak, 1)
        stored = np.clip(colour * more / (1 + (more - 1) * colour), 0, 1) ** (1 / 2.2)
        used = light[..., 3] > 0
        print(name, (wide, tall), 'filled', used.mean().round(2), 'median', np.median(stored[used], 0).round(2), flush=True)
        # Texels that nothing uses stay grey, for the smaller mip levels.
        stored[~used] = np.median(stored[used], 0)
        Image.fromarray(np.rint(stored * 255).astype('u1')).save(out / f'{renamed(name)}.tga')
        if directed:
            ways = result[at:at + wide * tall * 4].reshape(tall, wide, 4)
            at += wide * tall * 4
            write_ways(ways, out / f'{renamed(name)}_dir.tga')
    return {name: renamed(name) for name in names}
