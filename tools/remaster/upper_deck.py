"""Bridge approach and two hatch-to-hatch galleries on the higher deck."""

import argparse
from pathlib import Path

from room_job import Job
from runs import Run
from watch import frame

Z = 1.267


def command(survey, path):
    cuts = [
        'object' + str(n)
        for n in (
            1051,
            978,
            110,
            955,
            1131,
            5024,
            282,
            66,
            1124,
            278,
            912,
            119,
            17,
            322,
            62,
            19,
            18,
            272,
            21,
            71,
            1122,
            135,
        )
    ]
    cuts += ['mesh66', 'mesh04', 'plane22']
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_06a',
        'h6',
        cuts,
        [-9.98, -15.44, -0.62],
        [12.29, 15.61, 3.88],
        [[6.77, 0.085, 1.44], [1.89, -14.29, 0], [11.63, 14.46, 3.45]],
        [0.7, 0.64],
        beacon=dict(center=[6.73, 0.25, 2.78], range=6.8, color=[1.35, 0.192, 0.056], seconds=2.63),
    )
    job.clearance.update(
        trunk=[[5.51, -14.57, 0.04], [8.03, 14.53, 2.39]],
        spur=[[-7.58, -1.14, 0.04], [5.58, 1.31, 2.39]],
        hatch=[[-4.99, -5.22, 0.04], [-2.65, -1.03, 2.37]],
    )
    x, y = 6.77, 0.085
    trunk = Run(job, x, -14.29, 90, 28.75, z=Z)
    trunk.line(6, walls=False)
    trunk.place('Sill', 0)
    trunk.place('Sill', 28.75, True)
    trunk.row('Wall', 6)
    for i in range(6):
        trunk.place('Frame', (i + 0.5) * 28.75 / 6)
    trunk.place('Signal', 14.375)
    for start in (-14.29, 5.06):
        wall = Run(job, x, start, 90, 9.4, z=Z)
        wall.row('Wall', 2, True)
        for d in (2.35, 7.05):
            wall.place('Frame', d, True)
    job.put('Turn', 1.73, -4.89, -90, z=Z)
    job.put('Turn', 1.73, 5.06, 180, z=Z)
    job.put('Landing', 3.175, y, 180, z=Z)
    arm = Run(job, -9.47, y, 0, 11.26, z=Z)
    arm.line(3, walls=False)
    arm.row('Half', 5, True)
    for d in (2.28, 6.83, 10.51):
        arm.place('Frame', d, True)
    for start, length in [(-9.47, 2.65), (-0.82, 2.61)]:
        wall = Run(job, start, y, 0, length, z=Z)
        wall.row('Half', 1)
        wall.place('Frame', length * 0.5)
    job.put('Closure', -9.37, y, -90, z=Z)
    job.put('Throat', -3.82, -5.26, z=Z)
    job.write(path)


def forward(survey, path):
    cuts = [
        'object' + str(i)
        for i in (94, 1179, 148, 1155, 149, 1169, 1164, 3158, 3180, 3159, 23, 3154, 3162, 3155, 285)
    ]
    gate(survey, path, '08c', 'hc', cuts, 0.09, -4.67, 9.39)


def aft(survey, path):
    cuts = [
        'object' + str(i)
        for i in (5043, 5042, 5040, 5039, 5036, 5034, 5033, 5031, 5030, 5029, 5028, 5035)
    ] + ['mesh10']
    gate(survey, path, '08b', 'hd', cuts, 0.135, -4.89, 9.39)


def gate(survey, path, room, prefix, cuts, x, y, length):
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_' + room,
        prefix,
        cuts,
        [-5.36, -5.74, -0.46],
        [5.58, 5.79, 3.94],
        [[x, 0.05, 1.52], [x - 4.87, y, 0], [x + 4.87, y + length, 3.41]],
        [0.653, 0.626],
    )
    job.clearance['trunk'] = [[x - 1.32, y, 0.042], [x + 1.32, y + length, 2.38]]
    hall = Run(job, x, y, 90, length, z=Z)
    hall.line(2)
    for start, reverse in [(0, False), (length, True)]:
        hall.place('Sill', start, reverse)
    job.write(path)


def relay(survey, path):
    # The small animated display stays live on the forward end of the desk.
    cuts = [
        'object' + str(i)
        for i in (
            82,
            85,
            321,
            265,
            80,
            306,
            72,
            312,
            305,
            319,
            313,
            310,
            308,
            307,
            304,
            269,
            199,
            40,
            1187,
            252,
            244,
            325,
            320,
            1185,
            275,
            1199,
            79,
            303,
            1200,
        )
    ]
    cuts += ['mesh02', 'mesh19', 'mesh48', 'mesh64']
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_08a',
        'h8',
        cuts,
        [-6.36, -8.98, -0.56],
        [9.54, 7.18, 4.24],
        [[0.41, -1.11, 1.55], [-5.31, -8.41, 0], [6.12, 6.65, 3.55]],
        [0.705, 0.61],
    )
    job.clearance.update(
        east=[[1.55, -8.52, 0.048], [3.17, 4.36, 2.39]],
        west=[[-2.35, -6.9, 0.048], [-0.75, 6.72, 2.39]],
        entry=[[-2.27, -6.42, 0.048], [3.22, -3.61, 2.39]],
        aft=[[-2.33, 3.31, 0.048], [3.17, 5.62, 2.39]],
        side=[[3.05, 0.79, 0.048], [9.27, 3.08, 2.39]],
    )
    x = 0.41
    for i in range(4):
        y = -0.91 + (i - 1.5) * 3.822
        for name in ('Floor', 'Roof'):
            job.put('Watch' + name, x, y, z=Z)
        job.put('WatchBank', x, y, -90, z=Z)
    for a, b in [(-8.56, -4.865), (-4.865, -1.17), (4.99, 6.74)]:
        job.put('WatchBank', x, (a + b) * 0.5, 90, (b - a) / 3.822, Z)
    for y in (-4.42, -1.94, 5.63):
        frame(job, x, y, Z)
    job.put('Throat', 9.24, 1.91, 90, z=Z)
    job.put('Relay', x, 0)
    job.put('ThermalEnd', x, -8.56, z=Z)
    job.put('WatchEnd', x, 6.74, 180, z=Z)
    job.write(path)


RECIPES = {'06a': command, '08c': forward, '08b': aft, '08a': relay}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('room', choices=RECIPES)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    RECIPES[args.room](args.survey, args.out)
