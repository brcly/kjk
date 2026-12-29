"""The stars round the Endar Spire (`m01aa_07b` in `end_m01aa`), as the windows show them.

The original paints every star as one dot of a picture with 512 dots on a side. Smooth edges over time average such dots
away. This picture has the same number of stars and the same colours. It has 2048 dots on a side, its stars are round, and
they glow. The planet, the fighters and the clouds of the original stay.
"""
import numpy as np

import paint

ROOM = 'm01aa_07b'
SPHERE = 10     # The original mesh that carries the stars.
SIZE = 2048


def mesh(original):
    """The sphere with the new picture."""
    old = original[SPHERE]
    return {key: old[key] for key in ('points', 'normals', 'uv', 'faces')} | dict(uv2=None, name='stars', template=SPHERE, texture='rs_stars', lightmap=None)


def paints(folder):
    """The picture repeats, so a star at one edge goes on at the other."""
    rng, count = np.random.default_rng(71), 11400
    sky = np.zeros((SIZE, SIZE, 3))
    # The brightness of the stars follows the original. Half of them are brighter than .33, and one in a hundred is brighter than .9.
    bright = np.interp(rng.random(count), [0, .25, .44, .85, .98, .991, 1], [.10, .20, .30, .50, .70, .90, 1])
    colour = np.where(rng.random((count, 1)) < .75, [.72, .73, 1.0], [.96, .94, .90])
    wide = np.where(bright > .9, 1.75, np.where(bright > .7, 1.45, 1.15))
    near = np.arange(-6, 7)
    for (x, y), b, c, w in zip(rng.random((count, 2)) * SIZE, bright, colour, wide):
        i, j = near + int(y), near + int(x)
        spot = np.exp(-((i - y)[:, None] ** 2 + (j - x)[None] ** 2) / (2 * w * w))
        sky[np.ix_(i % SIZE, j % SIZE)] += b * spot[..., None] * c
    sky = np.clip(sky, 0, 1)
    paint.tga(f'{folder}/rs_stars.tga', sky)
    paint.tga(f'{folder}/rs_stars_e.tga', sky)
    with open(f'{folder}/rs_stars_e.txi', 'w') as f:
        f.write('emissive_strength 5.0\n')
