"""Optional compact room transport, after Blender processing and optimization."""

import json
import struct

import numpy as np
from blake3 import blake3


def encode(section, target):
    """Write static geometry as f32/u32 columns. Keep rigged props in JSON."""
    body = bytearray()
    for part in section['surfaces']:
        vertices, indices = len(part['positions']), len(part['indices'])
        if not vertices or not indices or indices % 3:
            raise ValueError('Empty or incomplete surface')
        body.extend(struct.pack('<II', vertices, indices))
        for name, width in (('positions', 3), ('normals', 3), ('uv', 2), ('uv2', 2)):
            values = part.get(name, [])
            if name == 'uv2' and part.get('lightmap') is None:
                if values:
                    raise ValueError('Unbound light UVs')
                continue
            column = np.asarray(values, dtype='<f4')
            if column.shape != (vertices, width) or not np.isfinite(column).all():
                raise ValueError(f'Invalid {name} array')
            column[column == 0] = 0  # Canonical signed zero, as in stream.py.
            body.extend(column.tobytes())
            part[name] = []
        faces = np.asarray(part['indices'])
        if faces.ndim != 1 or faces.dtype.kind not in 'iu' or faces.min() < 0 or faces.max() >= vertices:
            raise ValueError('Invalid surface indices')
        body.extend(faces.astype('<u4').tobytes())
        part['indices'] = []
    metadata = json.dumps(section, separators=(',', ':'), allow_nan=False).encode()
    header = struct.pack('<I', len(metadata)) + metadata
    digest = blake3(header).update(body).digest()
    with target.open('xb') as out:
        out.write(b'KJR1')
        out.write(digest)
        out.write(header)
        out.write(body)
    return digest.hex()


def store_blob(source, folder):
    """One copy per byte sequence. Names and material settings remain per room."""
    data = source.read_bytes()
    digest = blake3(data).hexdigest()
    path = folder / digest
    if not path.exists():
        path.write_bytes(data)
    return digest


def store_map(source, dest, pixels):
    """Link identical pixels within this new pack only. Never link to author files."""
    import shutil

    if source.suffix == '.tpc':
        digest = blake3(source.read_bytes()).digest()
        if digest in pixels:
            try:
                dest.hardlink_to(pixels[digest])
                return
            except OSError:
                # FAT and some mounted volumes do not support hard links.
                pass
        pixels[digest] = dest
    shutil.copyfile(source, dest)
