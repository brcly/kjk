"""Endar Spire port and starboard turns, central crossing and uphill gallery."""

import argparse
from pathlib import Path

from room_job import Job
from runs import PITCH, PORT_DIVIDER, Run, tracks


def liner(run, bays, reverse=False):
    """Fit intact, dark or opened bays to one side of a measured run."""
    step = run.length / len(bays)
    for i, bay in enumerate(bays):
        middle = (i + 0.5) * step
        if bay == 'Cold':
            for offset in (-0.25, 0.25):
                run.place(bay, middle + offset * step, reverse, step / PITCH)
        else:
            run.place(bay, middle, reverse, step / PITCH)
        if bay in ('Wall', 'Cold'):
            run.place('Frame', middle, reverse)


def alarm(run, distance, reach, seconds):
    """Mount a reserve lamp and take its emitter position from the same run."""
    run.place('Signal', distance)
    x, y, z, _ = run.at(distance)
    run.job.beacon = dict(
        center=[x, y, z + 1.469],
        range=reach, color=[1.21, 0.15, 0.026], seconds=seconds,
    )


def bend(survey, path):
    # Keep both sides of the original hatch, the occlusion shell and floor scorch.
    cuts = [
        'object' + str(i)
        for i in (
            129,
            1939,
            132,
            134,
            136,
            137,
            138,
            139,
            140,
            142,
            143,
            151,
            153,
            154,
            159,
            224,
            188,
            227,
            5045,
            201,
        )
    ]
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_10',
        'ha',
        cuts,
        [-10.1, -12.92, -1.77],
        [6.26, 7.2, 2.52],
        [[0.07, -2, 0.3], [-4.09, -12.58, -1.27], [5.66, 3.67, 2.17]],
        [0.713, 0.59],
    )
    job.clearance.update(
        entrance=[[-0.37, -12.54, -1.22], [2.05, -3.71, 1.17]],
        corner=[[-1.67, -3.83, -1.22], [0.72, -1.23, 1.17]],
        approach=[[-3.66, -1.45, -1.22], [-1.4, 1.1, 1.17]],
        exit=[[-8.82, 0.574, -1.22], [-3.49, 2.94, 1.17]],
    )
    straight = Run(job, 0.85, -12.61, 90, 8.89)
    straight.line(2)
    straight.place('Sill', 0)
    straight.place('Seal', 0)
    alarm(straight, 5.18, 5.6, 2.85)
    bend = Run.quarter(job, 0.85, -3.72, 90, 5.47)
    bend.protect_curve('approach')
    bend.line(2, walls=False)
    # One pair of outer liners has opened up behind the first skirmish.
    step = bend.length / 6
    for i, panel in enumerate(('Half', 'Half', 'Half', 'Cold')):
        bend.place(panel, (i + 0.5) * step, scale=2 * step / PITCH)
    bend.place('Breach', 5 * step, scale=2 * step / PITCH)
    bend.row('Wall', 1, True)
    for at in (1.432, 5.73):
        bend.place('Frame', at)
    end = Run(job, -4.62, 1.75, 180, 4.22)
    end.line(1)
    job.write(path)


def climb(survey, path):
    cuts = [
        'object' + str(i)
        for i in (37, 51, 22, 46, 43, 216, 88, 327, '02', 41, 31, 1886, 1860, 78, 144, 160)
    ] + ['patch_floor08']
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_06b',
        'hb',
        cuts,
        [-5.58, -9.18, -1.65],
        [5.47, 10.18, 3.76],
        [[-0.05, 0.13, 0.65], [-4.86, -8.99, -1.27], [4.73, 9.86, 3.34]],
        [0.626, 0.58],
    )
    ramp = Run(job, -0.05, -9, 90, 18.87, rise=1.234)
    # Carry the crossing's enamel and lamp colour onto the incline. Let
    # the working lights fall away into the first failed pair of wall strips.
    x, y, _, _ = ramp.at(0)
    u, v, _, _ = ramp.at(ramp.length * 0.31)
    job.config['light_falloff'] = [x, y, u, v, 0.32]
    ramp.line(4, walls=False)
    liner(ramp, ['Wall', 'Wall', 'Cold', 'Wall'])
    liner(ramp, ['Wall', 'Cold', 'Steam', 'Wall'], reverse=True)
    alarm(ramp, 11.81, 5.5, 3.15)
    ramp.place('Sill', 18.87, True)
    # The hatch is vertical even though the surrounding liners follow the grade.
    job.put('PassageSeal', -0.05, 9.87, -90, z=1.234)
    for i in range(12):
        _, a, z, _ = ramp.at(i * 18.87 / 12)
        _, b, w, _ = ramp.at((i + 1) * 18.87 / 12)
        job.clearance['rise' + str(i)] = [[-1.32, a, w - 1.22], [1.22, b, z + 1.18]]
    job.write(path)


def crossing(survey, path):
    cuts = [
        'object' + str(i)
        for i in (
            230,
            45,
            56,
            218,
            42,
            240,
            2218,
            2267,
            253,
            2332,
            3118,
            223,
            247,
            2035,
            213,
            243,
            2219,
            5046,
        )
    ] + ['patch_floor09', 'plane21', 'object2338']
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_05a',
        'h5',
        cuts,
        [-6.62, -14.98, -1.79],
        [10.15, 5.44, 2.68],
        [[0.384, 0.155, 0.26], [-4.59, -14.19, -1.27], [5.36, 5.14, 2.19]],
        [0.665, 0.61],
        beacon=dict(center=[0.384, 0.15, 1.46], range=6.2, color=[1.18, 0.16, 0.021], seconds=3.4),
    )
    job.clearance.update(
        trunk=[[-0.89, -14.23, -1.22], [1.66, 5.14, 1.17]],
        aisle=[[-4.59, -1.11, -1.22], [5.36, 1.42, 1.17]],
        blast_camera=[[-3.02, -7.95, -1.02], [-2.54, -7.44, 1.16]],
        drum=[[-2.05, -9.83, -1.15], [-1.34, -9.11, -0.30]],
    )
    tracks(job, 0.384, -14.575, 0, 0.333, jammed=True)
    stem = Run(job, 0.384, -14.25, 90, 9.41)
    stem.line(2, walls=False)
    liner(stem, ['Cold', 'Wall'])
    liner(stem, ['Breach', 'Cold'], reverse=True)
    stem.place('Sill', 0)
    stem.place('Seal', 0)
    # Only the socket belongs to the static deck. The drum has its own death animation.
    anchor = [-1.6949, -9.4669, -1.1546]
    job.put('DrumSocket', *anchor[:2])
    job.fixtures.append(dict(model='plc_plstccrt', template='end_explosion', anchor=anchor))
    center = Run(job, 0.384, -4.84, 90, 9.98)
    center.row('Keel', 2)
    job.put('CrossDeck', 0.384, 0.15, 90)
    # Leave the removable centre cover clear of the fixed tread checks.
    job.config['deck_paths'] = [
        [0.384 + 1.22 * dx, 0.15 + 1.22 * dy, 0.384 + 5 * dx, 0.15 + 4.96 * dy, -1.267]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
    ]
    job.put('Distributor', 0.384, 0.15)
    job.put('DeckAccess', 0.384, 0.15)
    for sign in (-1, 1):
        job.put('Landing', 0.384 + sign * 3.595, 0.15, 0 if sign == 1 else 180)
        for up in (-1, 1):
            yaw = {(1, -1): 0, (1, 1): 90, (-1, 1): 180, (-1, -1): 270}[sign, up]
            job.put('Turn', 0.384 + sign * 5.04, 0.15 + up * 4.99, yaw)
    job.write(path)


def viewports(survey, path):
    cuts = [
        'object' + str(i)
        for i in (
            180,
            182,
            183,
            185,
            196,
            186,
            187,
            190,
            192,
            193,
            195,
            200,
            44,
            59,
            55,
            179,
            245,
            202,
            228,
            254,
            '05',
            '06',
        )
    ]
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_09',
        'h9',
        cuts,
        [-4.92, -13.53, -1.68],
        [10.46, 11.47, 2.54],
        [[0.51, 2.36, 0.3], [-4.32, -8.29, -1.27], [5.37, 10.84, 2.16]],
        [0.679, 0.62],
    )
    job.clearance.update(
        entry=[[5.85, -9.45, -1.22], [10.2, -7.07, 1.17]],
        corner=[[3.72, -8.66, -1.22], [6.02, -6.22, 1.17]],
        turn=[[0.81, -6.52, -1.22], [3.98, -4.21, 1.17]],
        deck=[[-0.68, -4.5, -1.22], [1.71, 10.83, 1.17]],
    )
    entry = Run(job, 10.21, -8.25, 180, 4.23)
    entry.line(1, walls=False)
    liner(entry, ['Cold'])
    liner(entry, ['Steam'], reverse=True)
    entry.place('Split', 2.115, True, entry.length / PITCH)
    corner = Run.quarter(job, 5.98, -8.25, 180, -5.47)
    corner.protect_curve('gallery')
    corner.line(2, walls=False)
    # Stop the outer liner at the first glazing return. Its outside edge
    # sweeps a larger radius than the centreline of the curved deck.
    first = -3.264
    trim = (-2.78 - first) * abs(corner.radius) / (abs(corner.radius) + 4.88)
    step = (corner.length - trim) / 6
    for i in range(6):
        corner.place('Half', (i + .5) * step, True, step / (PITCH / 2))
    corner.row('Wall', 1)
    for at in (1.432, 5.73):
        corner.place('Frame', at, True)
    gallery = Run(job, 0.51, -2.78, 90, 13.63)
    tracks(job, 0.512, 11.271, 0.429, 0, jammed=True)
    gallery.line(3, walls=False)
    liner(gallery, ['Cold', 'Wall', 'Wall'])
    # Surveyed win_side01 starts inside the turn. Keep its unscaled bays
    # independent of the shortened deck and protect each view to the glass.
    windows = Run(job, 0.51, first, 90, 3 * PITCH)
    windows.row('Ports', 3, True)
    for i in range(3):
        at = (i + .5) * PITCH
        y = first + at
        windows.place('Frame', at, True)
        for sign in (-1, 1):
            windows.place('Mullion', at + sign * PORT_DIVIDER, True)
        if i:
            windows.place('Mullion', i * PITCH, True)
        # Independent aperture centres from the original pane edges.
        for j, delta in enumerate((-1.82, -.734, .734, 1.82)):
            # The terminal hatch return occupies the last 326 mm.
            end = min(y + delta + .385, 10.85 - .33)
            job.clearance[f'pane_{i}_{j}'] = [
                [-4.65, y + delta - .385, .70], [-2.65, end, 1.43]
            ]
        job.clearance[f'rib_light_{i}'] = [
            [-3.99, y - .135, .51], [-3.55, y + .135, .72]
        ]
    gallery.place('Sill', 13.63, True)
    gallery.place('Seal', 13.63, True)
    alarm(gallery, 1.21, 5.4, 2.85)
    job.write(path)


RECIPES = {'10': bend, '05a': crossing, '06b': climb, '09': viewports}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('room', choices=RECIPES)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    RECIPES[args.room](args.survey, args.out)
