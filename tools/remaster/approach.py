"""Endar Spire port and starboard turns, central crossing and uphill gallery."""

import argparse
from pathlib import Path

from room_job import Job
from runs import Run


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
    straight.place('Signal', 5.18)
    bend = Run.quarter(job, 0.85, -3.72, 90, 5.47)
    bend.protect_curve('approach')
    bend.line(2, walls=False)
    bend.row('Half', 6)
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
    ramp.line(4)
    ramp.place('Sill', 18.87, True)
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
    ] + ['patch_floor09', 'plane21']
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_05a',
        'h5',
        cuts,
        [-6.62, -14.53, -1.79],
        [10.15, 5.44, 2.68],
        [[0.384, 0.155, 0.26], [-4.59, -14.19, -1.27], [5.36, 5.14, 2.19]],
        [0.665, 0.61],
        beacon=dict(center=[1.6, -0.96, 1.45], range=6.2, color=[1.18, 0.16, 0.021], seconds=3.4),
    )
    job.clearance.update(
        trunk=[[-0.89, -14.23, -1.22], [1.66, 5.14, 1.17]],
        aisle=[[-4.59, -1.11, -1.22], [5.36, 1.42, 1.17]],
    )
    stem = Run(job, 0.384, -14.25, 90, 9.41)
    stem.line(2)
    stem.place('Sill', 0)
    center = Run(job, 0.384, -4.84, 90, 9.98)
    center.line(2, walls=False)
    center.place('Signal', 4.65)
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
        [10.46, 11.38, 2.54],
        [[0.51, 2.36, 0.3], [-4.32, -8.29, -1.27], [5.37, 10.84, 2.16]],
        [0.679, 0.62],
    )
    job.clearance.update(
        entry=[[5.85, -9.45, -1.22], [10.2, -7.07, 1.17]],
        corner=[[3.72, -8.66, -1.22], [6.02, -6.22, 1.17]],
        turn=[[0.81, -6.52, -1.22], [3.98, -4.21, 1.17]],
        deck=[[-0.68, -4.5, -1.22], [1.71, 10.83, 1.17]],
    )
    Run(job, 10.21, -8.25, 180, 4.23).line(1)
    corner = Run.quarter(job, 5.98, -8.25, 180, -5.47)
    corner.protect_curve('gallery')
    corner.line(2, walls=False)
    corner.row('Half', 6, True)
    corner.row('Wall', 1)
    for at in (1.432, 5.73):
        corner.place('Frame', at, True)
    gallery = Run(job, 0.51, -2.78, 90, 13.63)
    gallery.line(3, walls=False)
    gallery.row('Wall', 3)
    gallery.row('Ports', 3, True)
    for distance in (1.872, 6.58, 11.288):
        gallery.place('Frame', distance)
        gallery.place('Frame', distance, True)
    gallery.place('Sill', 13.63, True)
    job.write(path)


RECIPES = {'10': bend, '05a': crossing, '06b': climb, '09': viewports}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('room', choices=RECIPES)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    RECIPES[args.room](args.survey, args.out)
