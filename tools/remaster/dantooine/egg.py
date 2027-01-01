"""The kinrath egg (`plc_knrthegg`).

    egg.py <exported original model> <folder of the paints> <mod folder>

The original is a dome of olive leather with ring marks near its foot, and a ribbed red-brown collar holds it to the ground. The new egg
keeps its size, its outline and its colours. All eggs of the game share this model.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import land  # noqa: E402
import near  # noqa: E402
import paint  # noqa: E402
import room_file  # noqa: E402

AROUND = 44


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def lathe(radius, height, left, warp):
    """A round skin. `radius` and `height` go from the foot to the top, and the paint is mirrored, so that it has no seam."""
    turn = np.linspace(0, 2 * np.pi, AROUND + 1)
    r, t = np.meshgrid(radius, turn, indexing='ij')
    z = np.repeat(height[:, None], AROUND + 1, 1)
    p = np.stack([r * np.cos(t), r * np.sin(t), z], -1).reshape(-1, 3)
    p = warp(p, t.reshape(-1))
    along = np.concatenate([[0], np.cumsum(np.hypot(np.diff(radius), np.diff(height)))])
    u = 1 - abs(t / np.pi % 2 - 1)
    uv = np.stack([left + .02 + .46 * u, np.repeat((.02 + .96 * along / along[-1])[:, None], AROUND + 1, 1)], -1).reshape(-1, 2)
    i, j = np.meshgrid(np.arange(len(radius) - 1), np.arange(AROUND), indexing='ij')
    a = (i * (AROUND + 1) + j).reshape(-1)
    b, c, d = a + 1, a + AROUND + 1, a + AROUND + 2
    f = np.concatenate([np.stack([a, b, c], 1), np.stack([b, d, c], 1)])
    x, y, w = (p[f[:, k]] for k in range(3))
    f = f[np.linalg.norm(np.cross(y - x, w - x), axis=1) > 1e-10]
    key, same = np.unique(np.round(p / 1e-5).astype(np.int64), axis=0, return_inverse=True)
    same = same.reshape(-1)
    place = np.zeros((len(key), 3))
    place[same] = p
    n = land.normals_of(place, same[f])[same]
    return p, n / np.linalg.norm(n, axis=1)[:, None], uv, f


def build(export, mod):
    original = room_file.read(export)[1][0]
    top, wide = original['points'][:, 2].max(), abs(original['points'][:, :2]).max()
    h = np.linspace(0, 1, 26)
    body = .335 * np.clip(1 - h ** 2.3, 0, 1) ** .62 * (1 + .05 * np.sin(np.pi * h))

    def dent(p, t):
        way = p * [1, 1, .55]
        sag = .012 * land.lumps(way, .30, 3) + .006 * land.lumps(way, .11, 5)
        sag += .006 * np.cos(5 * t + 2.2 * land.lumps(p, .5, 7)) * (1 - p[:, 2] / top)            # Soft folds run up from the collar.
        out = p * [1, 1, 0] / (np.linalg.norm(p[:, :2], axis=1)[:, None] + 1e-6)
        return p + out * np.where(np.linalg.norm(p[:, :2], axis=1) > .01, sag, 0)[:, None] + np.array([.018, .008, 0]) * (p[:, 2:] / top) ** 2

    s = np.linspace(0, 1, 15)                                 # The collar swells, folds over and grips the ground with uneven toes.
    ring = np.interp(s, [0, .18, .42, .68, .88, 1], [wide * 1.02, wide * 1.0, wide * .98, wide * .955, wide * .90, .318])
    high = np.interp(s, [0, .18, .42, .68, .88, 1], [-.03, .015, .075, .120, .135, .115])

    def toes(p, t):
        low = 1 - smooth(-.03, .10, p[:, 2])
        rib = (.007 * np.cos(13 * t + 2.5 * np.sin(3 * t)) + .005 * np.cos(29 * t + 2 * np.sin(5 * t))) * (1 - .4 * low)
        toe = .035 * low * np.clip(np.cos(7 * t + 1.3 * np.sin(2 * t)), -.3, 1) + .010 * land.lumps(p, .16, 9)
        out = np.stack([np.cos(t), np.sin(t), 0 * t], 1)
        return p + out * (rib + toe)[:, None] + np.stack([0 * t, 0 * t, .012 * land.lumps(p, .2, 11) * (1 - low)], 1)

    meshes = []
    for name, (p, n, uv, f) in dict(egg=lathe(body, h * top, 0., dent), collar=lathe(ring, high, .5, toes)).items():
        meshes.append(dict(name=name, template=original['kjk_index'], texture='cav_egg', points=p, normals=n, uv=uv, faces=f, extras=dict(kjk_baked=True)))   # Classic lighting shows the original.
    room_file.write(mod / 'models/plc_knrthegg.glb', [original['kjk_index']], meshes)
    print(sum(len(m['faces']) for m in meshes), 'triangles')


def paints(folder):
    size = 1024
    f = lambda a, b, seed: near.field(a, b, seed, size)
    mix = lambda a, b, t: a * (1 - t[..., None]) + np.array(b, float) * t[..., None]
    v = ((np.arange(size) + .5) / size)[:, None] * np.ones((size, size))
    u = (np.arange(size) + .5)[None] / size * np.ones((size, size))
    right = u > .5
    edge, _ = near.cells(size, 96, 5, [(f(60, 60, k) - .5) * 1.1 for k in (3, 4)])
    pore = np.clip(1 - edge / .40, 0, 1) * smooth(.30, .60, f(7, 7, 21))                      # Small scales of leather.
    vein = near.valley(f(5, 9, 6) + .10 * (f(30, 30, 7) - .5), .010) * smooth(.9, .2, v)
    rings, rng = np.zeros((size, size)), np.random.default_rng(8)
    for x, y, r in zip(rng.uniform(.03, .47, 46), .02 + .42 * rng.uniform(0, 1, 46) ** 1.5, rng.uniform(.010, .026, 46)):
        rings = np.maximum(rings, np.exp(-((np.hypot(u - x, (v - y) * 1.0) - r) / .0035) ** 2))
    skin = mix(np.ones((size, size, 3)) * [.300, .280, .150], [.480, .410, .205], smooth(.1, .95, v + .5 * (f(6, 6, 9) - .5)))
    skin = mix(skin, [.24, .25, .13], .55 * rings + .35 * vein) * (1 + .30 * (f(110, 110, 10) - .5) + .22 * (f(18, 18, 12) - .5) - .10 * pore + .30 * (f(300, 300, 22) - .5))[..., None]
    strand = f(4, 150, 13) * .6 + f(9, 60, 23) * .4                                          # Strands of muscle run down the collar.
    fibre = smooth(.22, .78, strand)
    flesh = mix(np.ones((size, size, 3)) * [.20, .095, .060], [.46, .235, .130], fibre * (.35 + .75 * f(20, 20, 14))) * (1 + .5 * (f(40, 12, 15) - .5))[..., None]
    height = np.where(right, .0035 * fibre + .003 * f(40, 12, 15), .0012 * (1 - pore) + .0040 * f(18, 18, 12) + .0008 * f(160, 160, 24) + .0025 * rings + .0025 * vein)
    rough = np.where(right, .42 + .2 * f(20, 20, 14), .46 + .16 * pore + .14 * (f(9, 9, 16) - .5))
    paint.tile(folder, 'cav_egg', (.9, .9), np.where(right[..., None], flesh, skin), height, rough, cavity=np.where(right, .6 + .4 * fibre, 1 - .35 * pore))


if __name__ == '__main__':
    paints(Path(sys.argv[2]))
    build(Path(sys.argv[1]), Path(sys.argv[3]))
