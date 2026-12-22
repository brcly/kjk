"""Offline optimization of a generated room. Input stays editable and untouched."""
import argparse
import io
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

import numpy as np
from PIL import Image


def mip_chain(image):
    """Match KJK's bottom-up TGA mip generation including independent alpha."""
    pixels = np.asarray(image.transpose(Image.Transpose.FLIP_TOP_BOTTOM))
    while True:
        yield Image.fromarray(pixels)
        h, w, channels = pixels.shape
        if (h, w) == (1, 1):
            return
        if min(h, w) == 1:
            pixels = np.repeat(pixels, 2, axis=0 if h == 1 else 1)
        h, w = max(h // 2, 1), max(w // 2, 1)
        quads = pixels[:2*h, :2*w].reshape(h, 2, w, 2, channels)
        pixels = ((quads.sum(axis=(1, 3), dtype=np.uint16) + 2) // 4).astype(np.uint8)


def blocks(image, normal):
    """Generate a BC1 or BC3 mip in memory. Discard the legacy DDS header."""
    if normal:
        x, y, _ = image.split()
        image = Image.merge('RGBA', (Image.new('L', image.size, 255), y,
                                     Image.new('L', image.size, 0), x))
    output = io.BytesIO()
    bc3 = image.mode == 'RGBA'
    image.save(output, 'DDS', pixel_format='DXT5' if bc3 else 'DXT1')
    data = output.getvalue()
    count = ((image.width+3)//4) * ((image.height+3)//4)
    if data[84:88] != (b'DXT5' if bc3 else b'DXT1') or len(data) != 128 + count * (16 if bc3 else 8):
        raise ValueError('Expected Pillow with legacy DXT1 and DXT5 encoding support')
    return data[128:]


def compress(path, dest, normal):
    with Image.open(path) as image:
        w, h = image.size
        if (w % 4 or h % 4 or h == 6*w or min(w, h) < 64
                or image.mode not in ('RGB', 'RGBA') or (normal and image.mode != 'RGB')):
            return False
        if normal and image.getextrema()[2][0] < 127:
            return False
        mips = [blocks(level, normal) for level in mip_chain(image)]
        encoding = 4 if normal or image.mode == 'RGBA' else 2
    header = struct.pack('<IfHHBB', len(mips[0]), 0, w, h, encoding, len(mips))
    (dest / (path.stem+'.tpc')).write_bytes(header.ljust(128, b'\0') + b''.join(mips))
    if normal:
        (dest / (path.stem+'.txi')).write_text('normal_dxt5 1\n', encoding='ascii')
    return True


def textures(source, dest):
    # Only material sets produced by our baker. Preserve lightmaps, probe
    # cubes, grids, screen artwork and unpaired images byte for byte.
    files = [p for p in source.iterdir() if p.suffix in ('.tpc', '.tga', '.txi')]
    if any(p.with_suffix('.tpc').exists() for p in files if p.suffix == '.tga'):
        raise ValueError('Mixed source and cooked textures. Use a fresh bake.')
    sets = {p.stem[:-2] for p in files if p.name.endswith('_n.tga')
            and (source / (p.stem[:-2]+'_rm.tga')).is_file()}
    eligible = {name+suffix for name in sets for suffix in ('', '_rm', '_n')}
    count = 0
    for path in files:
        normal = path.stem.endswith('_n')
        if (path.suffix == '.tga' and path.stem in eligible
                and not (normal and path.with_suffix('.txi').exists())
                and compress(path, dest, normal)):
            count += 1
        else:
            shutil.copyfile(path, dest / path.name)
    before = sum(p.stat().st_size for p in files)
    after = sum(p.stat().st_size for p in dest.iterdir())
    print(f'{count} maps compressed, texture files {before/2**20:.1f} -> {after/2**20:.1f} MiB')

def simplify(part, reducer, error):
    # Leave animated attachments, transparent panels, motes and emissive
    # geometry alone. Only large opaque lightmapped surfaces qualify.
    if not part.get('lightmap') or any(part.get('glow', [])) or len(part['indices']) < 3000:
        return
    columns = ('positions', 'normals', 'uv', 'uv2')
    vertices = np.column_stack([part[name] for name in columns]).astype('=f4')
    indices = np.asarray(part['indices'], dtype='=u4')
    if vertices.shape[1] != 10 or indices.ndim != 1:
        raise ValueError(f"Unexpected mesh layout for {part['texture']}")
    header = struct.pack('=IIf', len(vertices), len(indices), error)
    result = subprocess.run([reducer], input=header+vertices.tobytes()+indices.tobytes(),
                            stdout=subprocess.PIPE, check=True)
    reduced = np.frombuffer(result.stdout, dtype='=u4')
    if (not reduced.size or reduced.size > indices.size or reduced.size % 3
            or reduced.max() >= len(vertices)):
        raise ValueError('Invalid optimized index buffer')
    # Keep the original precision while reordering by first use.
    remap = dict.fromkeys(reduced.tolist())
    for key in columns:
        part[key] = [part[key][i] for i in remap]
    for index, old in enumerate(remap):
        remap[old] = index
    part['indices'] = [remap[i] for i in reduced.tolist()]


def geometry(path, dest, reducer, error, preserve=()):
    if not reducer:
        shutil.copyfile(path, dest / path.name)
        return
    manifest = json.loads(path.read_bytes())
    if manifest['version'] != 1:
        raise ValueError('Expected a version 1 room manifest')
    parts = manifest['surfaces']
    missing = set(preserve) - {part['texture'] for part in parts}
    if missing:
        raise ValueError(f'No static surfaces for {sorted(missing)}')

    def counts():
        return (sum(len(p['positions']) for p in parts),
                sum(len(p['indices']) for p in parts) // 3)

    before = counts()
    for part in parts:
        if part['texture'] not in preserve:
            simplify(part, reducer, error)
    after = counts()
    print(f'Room vertices {before[0]:,} -> {after[0]:,}, triangles {before[1]:,} -> {after[1]:,}')
    (dest / path.name).write_text(json.dumps(manifest, separators=(',', ':'), allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Fresh generated room directory')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--reducer', type=Path, help='Optional compiled reduce.cpp helper')
    parser.add_argument('--error-mm', type=float, default=1.5,
                        help='Absolute meshoptimizer error target, in millimetres')
    parser.add_argument('--preserve-material', action='append', default=[], metavar='TEXTURE',
                        help='Keep full geometry for this static material in the near mesh (repeatable)')
    args = parser.parse_args()
    manifests = list(args.source.glob('*.json'))
    if len(manifests) != 1 or args.out.exists() or not 0 < args.error_mm <= 10:
        parser.error('Use one room build, a new output folder and an error in (0, 10] mm')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        dest = Path(tmp)
        textures(args.source, dest)
        geometry(manifests[0], dest, args.reducer and args.reducer.resolve(),
                 args.error_mm/1000, args.preserve_material)
        dest.rename(args.out)


if __name__ == '__main__':
    main()
