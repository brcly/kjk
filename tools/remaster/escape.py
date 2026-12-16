"""Endar Spire escape deck. Use the command module libraries at the upper datum."""

import argparse
from pathlib import Path

from room_job import Job
from runs import Run
from upper_deck import Z
from watch import frame


def corridors(survey, path):
    cuts = [
        'object' + name
        for name in """
        341 1355 26 334 207 205 204 202 198 197 196 195 192 190 189 188 187
        186 185 184 183 178 177 45 44 42 39 38 36 35 746 1649 1674 1655 1658
        1583 1366 1340 1281 1272 194 328 331 333 335 336 337 338 1558 180 181
        1680 04 05 06 07 343 349 344 03 10
    """.split()
    ] + ['mesh14', 'mesh303']
    job = Job(
        survey,
        'end_m01ab',
        'm01ab_09a',
        'e9',
        cuts,
        [-14.96, -22.57, -0.56],
        [20.01, 22.44, 4.13],
        [[-0.1, -7.11, 1.5], [-4.93, -21.31, 0], [4.72, 16.84, 3.45]],
        [0.634, 0.602],
        beacon={
            'center': [-1.23, -7.12, 2.72],
            'range': 6.29,
            'color': [1.39, 0.19, 0.031],
            'seconds': 2.44,
        },
    )
    job.clearance.update(
        transfer=[[-14.48, 15.76, 0.051], [-5.55, 18.11, 2.37]],
        trunk=[[-1.37, -21.56, 0.051], [1.18, 11.52, 2.39]],
        crossing=[[1.11, -8.35, 0.05], [9.14, -5.94, 2.38]],
        landing=[[13.32, -21.52, 0.05], [15.79, -12.56, 2.38]],
    )
    first = Run(job, -14.47, 16.97, 0, 8.9, z=Z)
    first.line(2)
    first.place('Sill', 0)
    for name, x, y in [('entry', -5.57, 16.97), ('exit', 9.1, -7.11)]:
        bend = Run.quarter(job, x, y, 0, -5.47, z=Z)
        bend.protect_curve(name)
        bend.line(2, walls=False)
        bend.row('Half', 6, True)
        bend.row('Wall', 1)
        for distance in (1.42, 5.77):
            bend.place('Frame', distance, True)
    trunk = Run(job, -0.1, -21.48, 90, 32.98, z=Z)
    trunk.line(7, walls=False)
    trunk.place('Sill', 0)
    trunk.place('Signal', 14.37)
    trunk.row('Wall', 7, True)
    for i in range(7):
        trunk.place('Frame', (i + 0.5) * 32.98 / 7, True)
    for y, length, count in [(-21.48, 9.38, 2), (-2.12, 13.62, 3)]:
        wall = Run(job, -0.1, y, 90, length, z=Z)
        wall.row('Wall', count)
        for i in range(count):
            wall.place('Frame', (i + 0.5) * length / count)
    job.put('Turn', 4.94, -12.1, z=Z)
    job.put('Turn', 4.94, -2.12, 90, z=Z)
    job.put('Landing', 3.495, -7.11, z=Z)
    Run(job, 4.94, -7.11, 0, 4.16, z=Z).line(1)
    last = Run(job, 14.57, -21.48, 90, 8.9, z=Z)
    last.line(2)
    last.place('Sill', 0)
    job.write(path)


def compartment(job, x, y):
    job.clearance.update(
        port=[[x - 2.87, y - 5.68, 0.061], [x - 1.574, y + 7.66, 2.42]],
        starboard=[[x + 1.574, y - 7.66, 0.061], [x + 2.87, y + 5.72, 2.42]],
        aft=[[x - 2.65, y - 6.48, 0.061], [x + 2.72, y - 5.36, 2.42]],
        fore=[[x - 2.65, y + 4.66, 0.061], [x + 2.72, y + 5.81, 2.42]],
    )
    for i in range(4):
        at = y + (i - 1.5) * 3.822
        for name in ('WatchFloor', 'WatchRoof'):
            job.put(name, x, at, z=Z)
        job.put('FreightBank', x, at, -90, z=Z)
        job.put('WatchGlass', x, at, 90, z=Z)
    for dy in (-3.35, 6.57):
        frame(job, x, y + dy, Z)
    frame(job, x, y + 1.77, Z, suspended=True)
    job.put('WatchEnd', x, y - 7.65, z=Z)
    job.put('WatchEnd', x, y + 7.65, 180, z=Z)


def stores(survey, path):
    # Preserve both starfields, cargo, window surrounds and original doors.
    cuts = [
        'object' + name
        for name in """
        1749 1744 1741 1740 1734 1733 1726 302 1643 1642 1641 1639 1638
        1629 1597 1596 1595 1594 1591 1589 1588 1602 203 295 1593 1592
        342 1625 1627 1603
    """.split()
    ] + ['plane03', 'mesh120', 'mesh116', 'mesh115', 'mesh110']
    job = Job(
        survey,
        'end_m01ab',
        'm01ab_10a',
        'ea',
        cuts,
        [-6.52, -7.94, -0.54],
        [6.86, 8.23, 4.12],
        [[0.135, -0.71, 1.68], [-5.54, -7.47, 0], [5.71, 7.65, 3.49]],
        [0.675, 0.564],
    )
    compartment(job, 0.135, 0.09)
    job.clearance.update(
        terminal=[[3.21, -5.65, 0.056], [4.41, -4.42, 2.04]],
        crates=[[3.25, -2.26, 0.056], [4.29, 4.21, 0.825]],
        containers=[[-4.02, -2.26, 0.056], [-3.0, 4.21, 0.825]],
    )
    job.put('WatchTable', 0.135, -0.71, z=Z)
    job.write(path)


def maintenance(survey, path):
    cuts = [
        'object' + name
        for name in """
        354 1775 360 1764 1819 1777 1824 1820 309 1808 1806 1793 1792 1770
        1766 299 352 353 355 357 359 361 365 367 368 369 1803 1765 311
    """.split()
    ] + ['mesh123', 'y']
    job = Job(
        survey,
        'end_m01ab',
        'm01ab_11a',
        'eb',
        cuts,
        [-6.54, -8.62, -0.56],
        [6.97, 8.15, 4.22],
        [[0.18, -0.38, 1.71], [-5.58, -8.16, 0], [5.94, 6.93, 3.56]],
        [0.642, 0.592],
    )
    compartment(job, 0.18, -0.61)
    job.put('ServiceBench', 0.19, -0.38)
    job.write(path)


def lifeboats(survey, path):
    # Retain the four pod sleeves, ramps' control stands, iris, stock
    # evacuation signs, entry and aft door. Match the drop under the iris.
    cuts = 'object370 object366 object372 object371 object363 object1827 mesh229 mesh203 object356 object387 object390 plane02'.split()
    job = Job(
        survey,
        'end_m01ab',
        'm01ab_12a',
        'ec',
        cuts,
        [-5.61, -8.6, -0.84],
        [6.48, 9.51, 3.74],
        [[0.2, 1, 1.54], [-4.35, -8.26, -0.39], [4.85, 8.84, 2.93]],
        [0.68, 0.56],
    )
    job.clearance.update(
        aisle=[[-1.47, -7.99, 0.05], [1.32, 8.94, 2.42]],
        panel=[[1.14, 6.27, 0.05], [3.12, 7.76, 2.34]],
        nav=[[-2.52, 4.56, 0.05], [-1.27, 6.43, 2.34]],
    )
    wall = Run(job, 0.18, -8.326, 90, 17.264, z=Z)
    wall.row('Wall', 4, True)
    for i in range(4):
        job.put('PodLiner', 0, -8.326 + (i + 0.5) * 4.316)
        wall.place('Frame', (0.69 + i * 4.316 if i < 3 else 15.66), True)
        y = -5.351 + i * 3.466
        job.put('PodRamp', 1.629, y, grade=-0.133)
        job.clearance[f'pod_{i}'] = [[1.24, y - 0.714, 0.051], [4.583, y + 0.714, 1.764]]
    for start, end in [(-8.326, -6.65), (6.31, 8.938)]:
        job.put('PodEnd', 2.639, start, 90, (end - start) / 2.91)
    job.write(path)


RECIPES = {'09a': corridors, '10a': stores, '11a': maintenance, '12a': lifeboats}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('room', choices=RECIPES)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    RECIPES[args.room](args.survey, args.out)
