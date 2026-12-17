"""Endar Spire escape deck. Use the command module libraries at the upper datum."""

import argparse
from pathlib import Path

from room_job import Job
from runs import PITCH, Run, tracks
from upper_deck import Z, passage_finish, pressure_hatch
from watch import frame


def mark_route(run, count):
    for i in range(count):
        run.place('Markers', (i + 0.5) * run.length / count)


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
        [-15.12, -22.57, -0.56],
        [20.01, 22.44, 4.13],
        [[-0.1, -7.11, 1.5], [-14.89, -22.05, -0.05], [19.46, 21.84, 3.45]],
        [0.712, 0.667],
        light_profile='low_light',
        beacon={
            'center': [-0.1, -7.11, Z + 1.469],
            'range': 6.29,
            'color': [1.39, 0.19, 0.031],
            'seconds': 2.44,
        },
    )
    job.clearance.update(
        transfer=[[-14.48, 15.76, 0.051], [-5.55, 18.11, 2.37]],
        trunk=[[-1.37, -21.56, 0.051], [1.18, 11.52, 2.39]],
        bend_crew=[[2.115, 8.97, 0.043], [2.31, 9.49, 0.173]],
        crossing=[[1.11, -8.35, 0.05], [9.14, -5.94, 2.38]],
        landing=[[13.32, -21.52, 0.05], [15.79, -12.56, 2.38]],
    )
    passage_finish(job)
    job.config['bounce'] = [
        [-12.79, 16.97, 1.59, 3.78, 0.52, 0.54, 0.57],
        [-1.97, 15.2, 1.62, 4.8, 0.258, 0.28, 0.31],
        [-0.1, -19.94, 1.6, 3.87, 0.397, 0.383, 0.371],
        [2.85, -7.11, 1.56, 4.15, 0.375, 0.316, 0.233],
        [14.57, -19.83, 1.56, 3.84, 0.61, 0.628, 0.662],
    ]
    pressure_hatch(job, 'end_door07', [-14.75, 16.96, -0.0425])
    pressure_hatch(job, 'end_door002', [14.569, -21.902, -0.0408])
    tracks(job, -14.75, 16.96, 0.275, 0.287, yaw=0, z=Z)
    tracks(job, -0.104, -21.819, 0, 0.347, z=Z, jammed=True)
    tracks(job, 14.569, -21.902, 0.432, 0.429, z=Z)
    first = Run(job, -14.47, 16.97, 0, 8.9, z=Z)
    first.line(2, frames=False)
    first.place('Web', first.length / 2)
    first.place('Sill', 0)
    first.place('Seal', 0)
    mark_route(first, 4)
    for name, x, y in [('entry', -5.57, 16.97), ('exit', 9.1, -7.11)]:
        bend = Run.quarter(job, x, y, 0, -5.47, z=Z)
        bend.protect_curve(name)
        bend.line(2, walls=False)
        mark_route(bend, 4)
        bend.row('Half', 6, True)
        bend.row('Wall', 1)
        for distance in (1.42, 5.77):
            bend.place('Frame', distance, True)
    trunk = Run(job, -0.1, -21.48, 90, 32.98, z=Z)
    # A failed section after the first turn. The wall feeds and the two
    # overhead strips go out together. Leave the floor guides powered.
    takeoff, radius = 14.37, 4.99
    trunk.branch_deck(takeoff, radius)
    step = trunk.length / 7
    for i, wall in enumerate(('Wall', 'Wall', 'Unlit', 'Used', 'Wall', 'Unlit', 'Unlit')):
        at = (i + 0.5) * step
        trunk.place('ReserveKeel' if i >= 5 else 'Keel', at, scale=step / PITCH)
        trunk.place(wall, at, True, step / PITCH)
        if i not in (1, 3, 4):
            trunk.place('Frame', at, True)
    for i in (1, 4):
        trunk.place('Web', (i + 0.5) * step)
    # The paired lamps belong on the straight shoulders. Across the takeoff
    # one of those shoulders becomes the middle of the branching walkway.
    for i in range(14):
        distance = (i + 0.5) * step / 2
        if distance - 0.336 >= takeoff + radius:
            trunk.place('Markers', distance)
    job.clearance['open_crossing'] = [[1.38, -8.52, 0.009], [1.69, -4.65, 0.051]]
    trunk.place('Sill', 0)
    trunk.place('Seal', 0)
    trunk.place('Signal', takeoff)
    for y, length, bays in [(-21.48, 9.38, ('Wall', 'Wall')),
                            (-2.12, 13.62, ('Wall', 'Unlit', 'Unlit'))]:
        wall = Run(job, -0.1, y, 90, length, z=Z)
        pitch = length / len(bays)
        for i, bay in enumerate(bays):
            wall.place(bay, (i + 0.5) * pitch, scale=pitch / PITCH)
            if bay == 'Unlit' or (y < -12 and i == 0):
                # The last shoe sits beside a fallen soldier at the bend.
                frame_type = 'RecessedFrame' if bay == 'Unlit' and i == len(bays) - 1 else 'Frame'
                wall.place(frame_type, (i + 0.5) * pitch)
    job.put('Turn', 4.94, -12.1, z=Z)
    job.put('Turn', 4.94, -2.12, 90, z=Z)
    job.put('Landing', 3.495, -7.11, z=Z)
    branch = Run(job, 4.94, -7.11, 0, 4.16, z=Z)
    branch.line(1, frames=False)
    branch.place('Web', branch.length / 2)
    mark_route(branch, 2)
    last = Run(job, 14.57, -21.48, 90, 8.9, z=Z)
    last.line(2, walls=False)
    last.row('Wall', 2, True)
    last.place('Wall', 2.225, scale=4.45 / PITCH)
    last.place('Air', 6.675, scale=4.45 / PITCH)
    last.place('Web', last.length / 2)
    mark_route(last, 4)
    last.place('Sill', 0)
    last.place('Seal', 0)
    job.write(path)


def compartment(job, x, y, *, terminal=False):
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
    frame(job, x, y + 1.77, Z)
    job.put('TerminalEnd' if terminal else 'WatchEnd', x, y - 7.65, z=Z)
    job.put('WatchEnd', x, y + 7.65, 180, z=Z)


def stores(survey, path):
    # object1729 shares the static crate ends and the old table pedestal.
    cuts = [
        'object' + name
        for name in """
        1749 1744 1741 1740 1734 1733 1726 302 1643 1642 1641 1639 1638
        1629 1597 1596 1595 1594 1591 1589 1588 1602 203 295 1593 1592
        342 1625 1627 1603 71 1729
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
    compartment(job, 0.135, 0.09, terminal=True)
    # Centre on the clear spans between the ribs, independently of the
    # modular wall seams. Leave the terminal and the aft hatch return free.
    for side, asset in ((-1, 'LoadPort'), (1, 'LoadStarboard')):
        a, b = sorted(0.135 + side * reach for reach in (4.134, 4.709))
        for i, y in enumerate((-0.7, 4.26)):
            job.put(asset, 0.135, y, side * 90)
            job.clearance[f'freight_{side}_{i}'] = [
                [a, y - 1.67, 0.06], [b, y + 1.67, 2.03],
            ]
    job.put('TerminalBase', 4.81003, -6.64446, -101.25)
    job.put('PassageSeal', -1.222, 7.74, -90, z=Z)
    job.put('PassageSeal', 1.495, -7.56, 90, z=Z)
    job.clearance.update(
        terminal=[[3.21, -5.65, 0.056], [4.41, -4.42, 2.04]],
        locker=[[-3.925, -.831, .01], [-3.24, .402, .932]],
        handling=[[-3.047, -2.32, .056], [-1.574, .94, 2.05]],
        crates=[[1.72, 2.76, .056], [3.298, 4.21, 2.05]],
    )
    for y in (-2.15, -1.65, -1.11, .65):
        job.put('Cassette', -3.54, y, -90)
    for y in (2.98, 3.49, 4.02):
        job.put('Cassette', 3.80, y, 90)
    job.fixtures.extend([
        dict(model='plc_footlker', template='footlker003', anchor=[-3.58906, -.21331, 0]),
        dict(model='plc_comppnl', template='end_comp02', anchor=[4.81003, -6.64446, .18508]),
    ])
    job.put('FreightTable', 0.135, -0.71, z=Z)
    job.write(path)


def maintenance(survey, path):
    cuts = [
        'object' + name
        for name in """
        354 1775 360 1764 1819 1777 1824 1820 309 1808 1806 1793 1792 1770
        1766 299 352 353 355 357 359 361 365 367 368 369 1803 1765 311
    """.split()
    ] + ['mesh123', 'y', 'object362', 'object293']
    job = Job(
        survey,
        'end_m01ab',
        'm01ab_11a',
        'eb',
        cuts,
        [-6.54, -9.16, -0.56],
        [6.97, 8.15, 4.22],
        [[0.18, -0.38, 1.71], [-5.58, -8.16, 0], [5.94, 6.93, 3.56]],
        [0.642, 0.592],
    )
    compartment(job, 0.18, -0.61)
    for template, x, y, near, far in [
        ('end_door05', -1.182, 7.465, 0.433, 0.437),
        ('end_door04', 1.535, -8.686, 0.432, 0.433),
    ]:
        pressure_hatch(job, template, [x, y, -0.0408])
        tracks(job, x, y, near, far, z=Z)
    job.put('PassageSeal', -1.182, 7.04, -90, z=Z)
    job.put('PassageSeal', 1.535, -8.26, 90, z=Z)
    job.put('CrewBank', 0.196, -0.38)
    job.fixtures.append(dict(model='plc_pwrcond', template='comppnl002', anchor=[-3.76296, -4.23464, 0]))
    job.write(path)


def lifeboats(survey, path):
    # Preserve the moving panel (mesh08/10), entry hatch and invisible boarding trigger.
    cuts = 'object1848 object314 object370 object366 object372 object371 object363 object1827 mesh229 mesh203 object356 object387 object390 plane02'.split()
    cuts += 'object377 object378 object379 object381 object382 object386 object392 mesh166 object02 object1829 object373 object374 object389'.split()
    cuts += ['object09'] + [f'mesh{i:02}' for i in (9, 13, *range(15, 24), *range(304, 316))]
    job = Job(
        survey,
        'end_m01ab',
        'm01ab_12a',
        'ec',
        cuts,
        [-5.61, -8.6, -1.52],
        [8.02, 9.78, 3.74],
        [[0.2, 1, 1.54], [-4.35, -8.26, -0.39], [4.85, 8.84, 2.93]],
        [0.68, 0.56],
    )
    job.clearance.update(
        aisle=[[-1.47, -7.99, 0.05], [1.32, 8.94, 2.42]],
        panel_approach=[[1.14, 6.27, 0.05], [1.74, 7.76, 2.34]],
        panel_travel=[[1.74, 6.57, 0.665], [2.78, 6.91, 1.75]],
        nav=[[-2.52, 4.56, 0.05], [-1.27, 6.43, 2.34]],
    )
    job.put('PodSeal', 0.182, 8.938, -90, z=Z)
    job.fixtures.append(dict(model='plc_comppnl', template='plc_comppnl', anchor=[-2.45597, 5.145, 0]))
    job.put('PodBack', 0.182, -8.326)
    job.put('PodAftReturn', 0, -7.687)
    job.put('PodForeReturn', 0, 8.026)
    job.put('PodFeeder', 0, 5.145)
    # Centre the hoop on a panel seam. The matching liner keeps the two
    # inner bays clear of access hatches on both sides of the hoop.
    for i, liner in enumerate(('PodPort', 'PodPort', 'PodStationAft', 'PodStationFore')):
        y = -8.326 + (i + 0.5) * 4.316
        job.put('PodLiner', 0, y)
        job.put(liner, .18, y, 270, 4.316 / PITCH, z=Z)
        job.put('PassageFrame', .18, y, 270, z=Z)
    pitch = 3.466
    start = -5.351 - pitch / 2
    job.put('PodButtress', 0, start + 0.208)
    for i in range(4):
        y = start + (i + 0.5) * pitch
        job.put('PodRamp', 1.629, y, grade=-0.133)
        # The sleeve centres sit 42 mm off the ramp centrelines.
        job.put('PodDocked' if i == 2 else 'PodCoupling', 0, y - 0.042)
        joint = y + pitch / 2 - 0.031
        job.put('PodWeb', 0, joint)
        if i < 3:
            job.put('PodRelease' if i == 1 else 'PodDesk', 0, joint)
        job.clearance[f'pod_{i}'] = [[1.24, y - 0.814, 0.051], [4.583, y + 0.814, 1.86]]
    for a, b in [(-8.326, start), (start + 4 * pitch, 8.938)]:
        job.put('PodEnd', 3.091, a, 90, (b - a) / 2.91)
    job.write(path)


RECIPES = {'09a': corridors, '10a': stores, '11a': maintenance, '12a': lifeboats}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('room', choices=RECIPES)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    RECIPES[args.room](args.survey, args.out)
