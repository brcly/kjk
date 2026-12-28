"""Painted and bare metal for remaster mods, as pictures that repeat without a seam."""
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image


def noise(side, cells, seed, stretch=1):
    """Soft noise from 0 to 1 that repeats, with about `cells` spots along a side."""
    f = np.fft.fftfreq(side) * side
    r = np.hypot(f[:, None], f[None] * stretch)
    wave = np.fft.fft2(np.random.default_rng(seed).normal(size=(side, side))) * np.exp(-(r / cells) ** 2)
    x = np.fft.ifft2(wave).real
    return np.clip(0.5 + (x - x.mean()) / (5 * x.std()), 0, 1)


def tga(path, picture):
    """Writes numbers from 0 to 1, with three or four channels.

    The first row is at V = 0. The game reads the rows in the order of the file, as in
    a TPC, and ignores the direction in the header. So a picture that was read from a
    TPC is written back without turning it over. Pillow does obey the header.
    """
    p = (np.clip(picture, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w, n = p.shape
    head = bytes([0, 0, 2] + [0] * 9 + [w % 256, w // 256, h % 256, h // 256, n * 8, 0x20 | (8 if n == 4 else 0)])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(head + p[..., [2, 1, 0, 3][:n]].tobytes())


def read(path):
    """The numbers of a picture that `tga` wrote, with its rows in the same order."""
    data = Path(path).read_bytes()
    w, h, n = data[12] + 256 * data[13], data[14] + 256 * data[15], data[16] // 8
    return np.frombuffer(data, np.uint8, w * h * n, 18).reshape(h, w, n)[..., [2, 1, 0, 3][:n]] / 255


def metal(folder, name, colour, rough, metal=0.0, coat=0.0, seed=1, side=1024, tile_m=2.0, wear=0.5):
    """Smooth enamel or bare metal. The large soft changes lie in the roughness, so it stays quiet from afar."""
    large, middle, fine = noise(side, 4, seed), noise(side, 18, seed + 1), noise(side, 260, seed + 2)
    brushed = noise(side, 300, seed + 3, stretch=14)
    tone = 1 + wear * (0.10 * (large - 0.5) + 0.07 * (middle - 0.5) + 0.03 * (fine - 0.5))
    tga(f'{folder}/{name}.tga', np.asarray(colour)[None, None] * tone[..., None])
    r = rough + wear * (0.22 * (large - 0.5) + 0.16 * (middle - 0.5) + 0.05 * (brushed - 0.5))
    one = np.ones_like(r)
    tga(f'{folder}/{name}_rm.tga', np.stack([r, metal * one, one, (1 - coat) * one], -1))
    # The skin of sprayed paint, in metres.
    h = 0.00025 * middle + 0.00004 * fine
    step = tile_m / side
    dx, dy = ((np.roll(h, -1, k) - np.roll(h, 1, k)) / (2 * step) for k in (1, 0))
    n = np.stack([-dx, dy, one], -1)
    tga(f'{folder}/{name}_n.tga', n / np.linalg.norm(n, axis=-1, keepdims=True) / 2 + 0.5)


def enamel(folder, name, colour, seed, rough=.60, side=1024, tile_m=2.0, stains=1.0):
    """Hard paint that has been in use for years: soft stains, wiped streaks, and thin scratches down to the primer."""
    big, middle, fine = noise(side, 4, seed), noise(side, 20, seed + 10), noise(side, 260, seed + 20)
    wipe = noise(side, 40, seed + 30, stretch=6)
    rng = np.random.default_rng(seed)
    scratch = np.zeros((side, side))
    for _ in range(90):
        x, y = rng.uniform(0, side, 2)
        a, long = rng.uniform(0, np.pi), rng.uniform(5, 32)
        s = np.linspace(-long, long, int(long * 3))
        bend = rng.normal(0, .004) * s ** 2
        px, py = (x + s * np.cos(a) - bend * np.sin(a)).astype(int) % side, (y + s * np.sin(a) + bend * np.cos(a)).astype(int) % side
        scratch[py, px] = np.maximum(scratch[py, px], rng.uniform(.2, .8) * (1 - np.abs(s) / long))
    stain = np.clip((.6 * big + .4 * middle - .46) * 2.2, 0, 1) * stains
    tone = 1 - .16 * stain + .10 * stains * (wipe - .5) + .05 * (fine - .5)
    picture = np.asarray(colour) * tone[..., None] + (.16 * scratch)[..., None]
    tile(folder, name, (tile_m, tile_m), picture, .0003 * middle + .00004 * fine - .0002 * scratch,
         rough + .16 * stain + .10 * (wipe - .5) - .08 * scratch, cavity=1 - .10 * stain)


def lamp(folder, name, glow=(1, 1, 1), side=256):
    """The frosted glass of a lamp. V runs across it, and U runs along it. It is a little darker at its edges."""
    v = np.linspace(-1, 1, side)[:, None]
    light = (.80 + .20 * np.clip(1 - v ** 4, 0, 1)) * (1 + .05 * (noise(side, 6, 5) - .5))
    tga(f'{folder}/{name}.tga', light[..., None] * np.asarray(glow))


def cover(distance, texel):
    """1 inside a shape and 0 outside, from the distance to its edge in metres."""
    return np.clip(.5 - distance / texel, 0, 1)


def slab(x, y, wide, high, cut=0.0):
    """The distance to a rectangle round zero with half sizes `wide` and `high`, and `cut` corners."""
    a, b = abs(x) - wide, abs(y) - high
    d = np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0)
    return np.maximum(d, (a + b + cut) / np.sqrt(2)) if cut else d


def squares(size, pixels):
    """The places of the pixels of a tile in metres, with zero in the middle. `size` and `pixels` are across, down."""
    x, y = ((np.arange(n) + .5) / n * m - m / 2 for n, m in zip(pixels, size))
    return np.meshgrid(x, y)


def tile(folder, name, size, colour, height, rough, metal=0.0, coat=0.0, cavity=1.0, depth=None):
    """A painted tile that repeats. `height` is in metres. `depth` also writes a height map for parallax."""
    h = np.asarray(height, float)
    one = np.ones_like(h)
    tga(f'{folder}/{name}.tga', colour)
    tga(f'{folder}/{name}_rm.tga', np.stack([rough * one, metal * one, cavity * one, (1 - coat) * one], -1))
    down, across = size[1] / h.shape[0], size[0] / h.shape[1]
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * across)
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * down)
    n = np.stack([-dx, dy, one], -1)
    tga(f'{folder}/{name}_n.tga', n / np.linalg.norm(n, axis=-1, keepdims=True) / 2 + .5)
    if depth:
        tga(f'{folder}/{name}_h.tga', np.repeat((.5 + h / depth / 2)[..., None], 3, -1))
        Path(f'{folder}/{name}_h.txi').write_text(f'parallax_depth {depth}\n')


def pictures(source, folder, used):
    """Writes the paints of `source` that the names in `used` need as PNG files, with their companion maps and settings.

    kjk compresses the PNG files in a mod's `textures` folder when it loads the mod. It reads a PNG from the top, and
    `tga` writes the row at V = 0 first, so the rows are turned over.
    """
    folder.mkdir(parents=True)

    def one(path):
        name = re.sub('_(n|rm|h|e)$', '', path.stem)
        if path.stem not in used and name not in used:
            return 0
        if path.suffix == '.tga':
            numbers = (read(path)[::-1] * 255 + .5).astype(np.uint8)
            Image.fromarray(numbers).save(folder / f'{path.stem}.png', compress_level=4)
        else:
            (folder / path.name).write_bytes(path.read_bytes())
        return 1

    with ThreadPoolExecutor(8) as pool:
        return sum(pool.map(one, sorted(source.iterdir())))
