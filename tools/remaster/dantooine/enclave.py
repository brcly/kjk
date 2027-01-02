"""Builds the rooms inside the Jedi Enclave, `danm13`, and writes their lamps.

    enclave.py <export of the original rooms> <mod folder> [the ends of room names, such as 03a 09a]

The Enclave is made of the same parts as the Sandral estate, so `estate.py` does the work. `courtyard.py` adds the trees, the rocks, the grass and the
Ebon Hawk of the courtyard. The round garden has its own builder, `build.py`.
"""
import sys
from pathlib import Path

import numpy as np

import estate

ROOMS = ('01a', '02b', '02c', '02d', '02e', '02f', '02g', '02h', '02i', '02j', '03a', '04a', '06a', '09a', '10a', '11a', '12a', '13a')
# The original has an even, dim light in its corridors that comes from no lamp. Soft lamps below the ceiling stand for it. Each line is the way
# from one end to the other, with the height of the floor at both ends, and the strength.
WAYS = [((49, 92.6, 7.3), (62, 92.6, 5.2), 1.), ((43.4, 82.5, 8.6), (43.4, 94, 7.6), 1.), ((43, 59, 8.75), (43, 79, 8.75), 1.1), ((63, 60.2, 5), (76, 60.2, 5), 1.), ((82.2, 58, 5), (82.2, 72, 5), 1.),
        ((89.5, 60.2, 5), (95, 60.2, 5), 1.), ((103, 92.3, 5.2), (123.5, 92.3, 7.5), 1.1), ((121.2, 82, 7.5), (121.2, 86.5, 7.5), 1.1), ((119, 75.8, 7.5), (140, 75.8, 9.8), 1.1), ((168.9, 107, 12.63), (168.9, 119, 12.63), 1.5),
        ((82.2, 113.5, 5), (82.2, 125, 5), 1.), ((82.2, 130, 5), (82.2, 142, 5), 1.)]
# Light that falls through the shafts of the training room, the Council and the three bedrooms. The numbers are the place, the strength, the reach and the width.
SHAFTS = [((x, 46.3, 9.6), .55, 13., .2) for x in (62., 68.5, 75.)] + [((x, 46.3, 7.2), .22, 11., -1.) for x in (58.5, 68.5, 78.5)] + [((101., 36.4, 9.6), .2, 11., .8), ((109.6, 27.8, 13.5), .28, 11., .3)] + [((x, y, 9.5), .07, 12., -1.) for x, y in ((90, 48.), (98, 38.), (103, 47.), (90, 41.))]
SHAFTS += [((x, y, 12.6), .3, 7., .1) for y in (61.5, 69., 76.5) for x in (51.8, 54.6)]
# The original's picture of the doors shows a soft light round the lock. Each line is the place of a door and whether it stands across the X axis.
DOORS = [(47.9, 76.5, 8.75, 1), (47.9, 69., 8.75, 1), (47.9, 61.5, 8.75, 1), (82.2, 127.6, 5., 0), (100.7, 92.6, 5., 1), (141.8, 75.5, 10., 1), (168.9, 104.7, 12.63, 0), (82.2, 74.1, 5., 0), (63.7, 92.6, 5., 1), (65.3, 55.7, 5., 0), (91.5, 55.7, 5., 0)]
SOFT = np.array([.40, .385, .33])
# The picture of the lamps, the place, the distance, the strength and the reason.
CHANGES = [('lda_lite01', (90, 80, 8), 130, .55, 'The light strips drowned the walls beside them in white.'), ('lda_window01', (90, 80, 8), 130, .40, 'The windows drowned the walls beside them in white.'),
           ('lda_lite01', (101, 36, 5.5), 24, .5, 'The strips behind the seats of the Council drowned the seats in white.')]
CHANGES += [('lda_lite01', (54.5, y, 9.95), 2.5, .15, 'The hidden strips of the bedrooms drowned the benches in white.') for y in (57.8, 65.3, 72.8, 80.2)]


def lamps(mod):
    text = '# The lamps inside the Jedi Enclave. Written by tools/remaster/dantooine/enclave.py.\n'
    for texture, near, within, strength, reason in CHANGES:
        text += f'\n[[change]]\ntexture = "{texture}"\nnear = {[float(x) for x in near]}\nwithin = {float(within)}\nstrength = {strength}\nreason = "{reason}"\n'
    places = []
    for a, b, power in WAYS:
        a, b = np.array(a, float), np.array(b, float)
        n = max(1, round(np.linalg.norm(b - a) / 4.5))
        places += [(a + (b - a) * (k + .5) / n + [0, 0, 2.9], power * .13, 6.5, -1.) for k in range(n)]
    places += [((x + 1.5 * side * across, y + 1.5 * side * (1 - across), z + 1.5), .17, 2.8, -1.) for x, y, z, across in DOORS for side in (-1, 1) if x != 47.9 or side < 0]                # The bedrooms have enough light of their own.
    for at, power, reach, cone in places + SHAFTS:
        text += f'\n[[placed]]\nat = {np.round(at, 2).tolist()}\ncolour = {np.round(SOFT * power, 3).tolist()}\nradius = {reach}\naim = [0.0, 0.0, -1.0]\ncone = {cone}\nair = 0.3\nreason = "Soft light from above."\n'
    path = Path(mod) / 'lights/danm13.toml'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(len(places) + len(SHAFTS), 'soft lamps')


if __name__ == '__main__':
    lamps(sys.argv[2])
    if sys.argv[3:] != ['lamps']:
        estate.build(sys.argv[1], sys.argv[2], sys.argv[3:] or ROOMS, 'm13aa_*.glb')
