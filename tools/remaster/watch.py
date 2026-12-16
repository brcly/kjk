"""Offset two-hatch compartment. Retain the native door frames and cargo."""

import argparse
from pathlib import Path

from room_job import Job

CUT = """
plane03 object08 object2402 object2350 object2401 mesh323 mesh312 object2361
object2403 object2353 object2356 object2364 mesh311 object2366 object2371
object2373 object2374 object2378 object2384 object2385 object2389 object2396
object2398 object2407 object2408 object2369 object2372 object2352 object2394 object2409
""".split()


def frame(job, x, y, z=0, *, suspended=False):
    """Place at a measured narrowing in the original walkmesh."""
    count = len(job.parts)
    # Protect both side aisles at player height, including the space near
    # the jambs where a companion may stop while the leader uses a panel.
    for side in (-1, 1):
        a, b = sorted((x + side * 2.67, x + side * 4.37))
        job.clearance[f'frame_{count}_{"left" if side < 0 else "right"}'] = [
            [a, y - 0.53, z - 1.21],
            [b, y + 0.53, z + 0.75],
        ]
    job.put('WatchCorbel' if suspended else 'WatchArch', x, y, z=z)


def author(survey, path):
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_04a',
        'h4',
        CUT,
        [-6.55, -8.04, -1.84],
        [6.59, 8.4, 2.79],
        [[0.055, -1.9, 0.38], [-5.77, -7.74, -1.27], [5.89, 7.56, 2.32]],
        [0.72, 0.59],
    )
    x = 0.055
    job.clearance.update(
        east=[[1.23, -7.85, -1.224], [2.91, 5.91, 1.23]],
        west=[[-2.78, -6.41, -1.224], [-1.11, 7.99, 1.23]],
        cargo=[[3.17, -2.59, -1.22], [4.19, 4.73, -0.39]],
        stores=[[-4.08, -2.59, -1.22], [-3.08, 4.73, -0.39]],
        entry=[[-2.64, -7.19, -1.224], [2.71, -5.32, 1.23]],
        exit=[[-2.68, 3.59, -1.224], [2.71, 5.82, 1.23]],
    )
    for i in range(4):
        y = -0.09 + (i - 1.5) * 3.822
        for name in ('Floor', 'Roof'):
            job.put('Watch' + name, x, y)
        for yaw in (-90, 90):
            job.put('WatchBank', x, y, yaw)
    frame(job, x, 1.752, suspended=True)
    for y in (-3.48, 6.51):
        frame(job, x, y)
    job.put('WatchTable', x, -0.88)
    job.put('WatchEnd', x, -7.74)
    job.put('WatchEnd', x, 7.56, 180)
    job.write(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    author(args.survey, args.out)
