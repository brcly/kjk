"""Make a resident base and independent close-up meshes from an optimized room."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import tempfile

from blake3 import blake3
import numpy as np

from optimize import simplify


def clusters(centers, indices, limit, span):
    """Split along the longest axis before reduction so shared seams are borders."""
    if len(indices) <= limit and (not span or len(indices) < 8000):
        yield indices
        return
    layer = centers[indices]
    extents = np.ptp(layer, axis=0)
    axis = extents.argmax()
    if len(indices) <= limit and extents[axis] <= span:
        yield indices
        return
    order = indices[np.argsort(layer[:, axis], kind='stable')]
    for group in np.array_split(order, 2):
        yield from clusters(centers, group, limit, span)


def detail_indices(indices):
    """Restore vertex locality after the spatial split, keeping each face intact."""
    # optimize.simplify numbers vertices by first use in cache-friendly order.
    # np.unique preserves that numbering, but clusters orders faces by position.
    # Group faces by the last vertex they require, keeping ties deterministic.
    faces = indices.reshape(-1, 3)
    return faces[np.argsort(faces.max(axis=1), kind='stable')].ravel()


def stream(part, folder, reducer, error, limit, span):
    # Only opaque static surfaces with a complete secondary light UV set.
    if not part.get('lightmap') or any(part.get('glow', [])) or len(part['indices']) < 12000:
        yield part
        return
    names = ('positions', 'normals', 'uv', 'uv2')
    vertices = np.column_stack([part[k] for k in names]).astype('<f4')
    faces = np.asarray(part['indices'], dtype='<u4').reshape(-1, 3)
    centers = vertices[faces, :3].mean(axis=1)
    pieces = []
    for group in clusters(centers, np.arange(len(faces)), limit, span):
        selected, local = np.unique(faces[group].ravel(), return_inverse=True)
        local = local.ravel().astype('<u4')
        near = vertices[selected]
        # Equivalent Blender exports can disagree on the sign bit of zero.
        # Canonicalize it before deriving content keys for the detail store.
        near[near == 0] = 0
        coarse = dict(part, indices=local.tolist())
        for name in names:
            coarse[name] = [part[name][v] for v in selected]
        simplify(coarse, reducer, error)
        # A second draw and a disk read must buy a meaningful reduction.
        if len(coarse['indices']) > .85 * len(local):
            pieces.append(None)
            continue
        data = (struct.pack('<4sII', b'KJD1', len(near), len(local))
                + near.tobytes() + detail_indices(local).tobytes())
        key = blake3(data).hexdigest()
        coarse['detail'] = dict(key=key, low=near[:, :3].min(0).tolist(),
                                high=near[:, :3].max(0).tolist(), triangles=len(local)//3)
        pieces.append((coarse, data))
    # Keep an unsplit surface when only some pieces would benefit.
    if any(piece is None for piece in pieces):
        yield part
        return
    for coarse, data in pieces:
        (folder / (coarse['detail']['key']+'.bin')).write_bytes(data)
        yield coarse


def build(source, dest, reducer, error, limit, span):
    path, = source.glob('*.json')
    manifest = json.loads(path.read_bytes())
    parts = manifest['surfaces']
    if manifest['version'] != 1 or any('detail' in p for p in parts):
        raise ValueError('Use a version 1 room without existing detail layers')
    detail = dest / 'detail'
    detail.mkdir()
    base = [piece for part in parts for piece in stream(part, detail, reducer, error, limit, span)]
    manifest['surfaces'] = base
    (dest / path.name).write_text(json.dumps(manifest, separators=(',', ':'), allow_nan=False))
    for file in source.iterdir():
        if file.suffix in ('.tpc', '.tga', '.txi'):
            shutil.copyfile(file, dest / file.name)
    print(f"{sum('detail' in p for p in base)} streamed groups, "
          f"{sum(len(p['indices']) for p in base)//3:,} base triangles, "
          f"{sum(len(p['indices']) for p in parts)//3:,} at full detail")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--reducer', required=True, type=Path)
    parser.add_argument('--error-mm', default=8.0, type=float)
    parser.add_argument('--group-triangles', default=60000, type=int)
    parser.add_argument('--span', default=0., type=float,
                        help='Target extent of a group in metres for long runs, zero disables')
    args = parser.parse_args()
    if not 0 <= args.span < float('inf'):
        parser.error('Use a non-negative finite span')
    if args.out.exists() or not 0 < args.error_mm <= 20 or not 10000 <= args.group_triangles <= 100000:
        parser.error('Use a new destination, error in (0, 20] mm and 10000–100000 triangles')
    args.out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        build(args.source, Path(temp), args.reducer.resolve(), args.error_mm/1000,
              args.group_triangles, args.span)
        Path(temp).rename(args.out)


if __name__ == '__main__':
    main()
