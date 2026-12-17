"""Bridge approach and two hatch-to-hatch galleries on the higher deck."""

import argparse
from pathlib import Path

from approach import alarm, liner
from room_job import Job
from runs import PITCH, Run, tracks
from watch import frame

Z = 1.267


def passage_finish(job):
    job.reflections.update(walk=[4.32, 0.053], hull=[4.45, 0.095], rim=[5.05, 0.024],
                           alloy=[4.54, 0.039], iron=[3.33, 0.081], ruby=[3.69, 0.083])


def pressure_hatch(job, template, anchor):
    """Bind one intact moving door at its surveyed room-local pivot."""
    job.fixtures.append({'model': 'dor_lhr01', 'template': template, 'anchor': anchor})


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
    cuts += ['mesh66', 'mesh04', 'plane22', 'object146', 'object58', 'object64']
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
    )
    job.clearance.update(
        trunk=[[5.51, -14.57, 0.04], [8.03, 14.53, 2.39]],
        spur=[[-7.58, -1.14, 0.04], [5.58, 1.31, 2.39]],
        hatch=[[-4.99, -5.22, 0.04], [-2.65, -1.03, 2.37]],
        reinforcements=[[-5.4, -1.86, 0.05], [-3.58, 1.36, 2.12]],
        blast=[[2.86, 3.54, 0.18], [3.28, 3.96, 0.58]],
    )
    # Offset from the room origin, accounting for the eye offset on camera 12.
    for number, (cx, cy, cz) in {
        10: (8.905, -4.933, 0), 11: (6.181, -3.882, 0),
        12: (10.243, -0.348, 0.693), 13: (5.145, 2.324, 0), 41: (5.684, -10.873, 0),
    }.items():
        job.clearance[f'camera{number}'] = [
            [cx - 0.21, cy - 0.21, cz + 0.06], [cx + 0.21, cy + 0.21, cz + 1.86],
        ]
    x, y = 6.77, 0.085
    trunk = Run(job, x, -14.29, 90, 28.75, z=Z)
    trunk.branch_deck(14.375, 4.975, left=True)
    trunk.row('Keel', 6)
    for at, reverse in [(0, False), (trunk.length, True)]:
        trunk.place('Sill', at, reverse)
        trunk.place('Seal', at, reverse)
    tracks(job, x, -14.711, 0.428, 0.43, z=Z)
    tracks(job, x, 14.88, 0.427, 0.466, z=Z)
    tracks(job, -3.817, -5.503, 0, 0.251, z=Z, jammed=True)
    # Two live doors with the same model. The transverse door is a different,
    # damaged rig. Keep its arc emitters live.
    for template, dy in [('end_door16', -14.711), ('end_door08', 14.88)]:
        pressure_hatch(job, template, [6.7707, dy, -0.0408])
    liner(trunk, ['Wall', 'Wall', 'Feed', 'Feed', 'Cold', 'Wall'])
    alarm(trunk, 14.375, 6.8, 2.63)
    for start, panels in [(-14.29, ['Wall', 'Cold']), (5.06, ['Breach', 'Wall'])]:
        wall = Run(job, x, start, 90, 9.4, z=Z)
        liner(wall, panels, reverse=True)
    for at in (4.79, 23.96):
        trunk.place('Keeper', at)
    job.put('Turn', 1.73, -4.89, -90, z=Z)
    job.put('FailedTurn', 1.73, 5.06, 180, z=Z)
    job.put('Landing', 3.175, y, 180, z=Z)
    arm = Run(job, -9.47, y, 0, 11.26, z=Z)
    arm.row('Keel', 3)
    Run(job, -9.47, y, 0, 11.20, z=Z).row('Deck', 3)
    # The last two half-bays share a failed return with the damaged turn.
    step = arm.length / 5
    for i, part in enumerate(('Cold', 'Half', 'Cold')):
        arm.place(part, (i + 0.5) * step, True, 2 * step / PITCH)
    arm.place('Steam', 4 * step, True, 2 * step / PITCH)
    arm.place('Frame', step, True)
    arm.place('RecessedFrame', 3 * step, True)
    for start, length in [(-9.47, 2.65), (-0.82, 2.61)]:
        wall = Run(job, start, y, 0, length, z=Z)
        wall.row('Half', 1)
        wall.place('Frame', length * 0.5)
    job.clearance['shutter_crew'] = [[-8.755, 1.23, 0.032], [-8.02, 2.56, 0.314]]
    job.put('Closure', -9.37, y, -90, z=Z)
    job.put('EmergencyThroat', -3.82, -5.26, z=Z)
    job.put('PassageSeal', -3.82, -5.26, 90, z=Z)
    job.write(path)


def forward(survey, path):
    cuts = [
        'object' + str(i)
        for i in (94, 1179, 148, 1155, 149, 1169, 1164, 3158, 3180, 3159, 23, 3154, 3162, 3155, 285)
    ]
    cuts.extend(['object01', 'object291'])
    gate(survey, path, '08c', 'hc', cuts, 0.09, -4.67, 9.39)


def aft(survey, path):
    cuts = [
        'object' + str(i)
        for i in (5043, 5042, 5040, 5039, 5036, 5034, 5033, 5031, 5030, 5029, 5028, 5035)
    ] + ['mesh10', 'mesh09', 'mesh11']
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
        [[x, 0.05, 1.52], [x - 4.87, y - 0.47, -0.05], [x + 4.87, y + length + 0.47, 3.41]],
        [0.747, 0.673],
    )
    job.clearance['trunk'] = [[x - 1.32, y, 0.042], [x + 1.32, y + length, 2.38]]
    hall = Run(job, x, y, 90, length, z=Z)
    passage_finish(job)
    if room == '08c':
        tracks(job, x, -5.096, 0.428, 0.435, z=Z)
        tracks(job, x, 5.146, 0.433, 0.465, z=Z)
    else:
        tracks(job, x, -5.248, 0, 0.365, z=Z, jammed=True)
        tracks(job, x, 4.925, 0.432, 0.437, z=Z)
    # The bridge owns door 15. The far end of 08b has a damaged rig.
    template, dy = ('end_door19', -5.096) if room == '08c' else ('end_door07', 4.925)
    pressure_hatch(job, template, [x, dy, -0.0408])
    job.config['bounce'] = [
        [x, y + d, 1.63, 3.82, 0.48, 0.506, 0.54] for d in (1.56, length - 1.56)
    ]
    hall.line(2, frames=False)
    hall.place('Web', length / 2)
    for start, reverse in [(0, False), (length, True)]:
        hall.place('Sill', start, reverse)
        hall.place('Seal', start, reverse)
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
    cuts += ['mesh02', 'mesh19', 'mesh48', 'mesh64', 'object1203']
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_08a',
        'h8',
        cuts,
        [-6.36, -8.98, -0.56],
        [9.54, 7.18, 4.24],
        [[0.41, -1.11, 1.55], [-5.31, -8.98, -0.05], [9.27, 7.18, 3.55]],
        [0.763, 0.681],
    )
    job.clearance.update(
        east=[[1.55, -8.52, 0.048], [3.17, 4.36, 2.39]],
        west=[[-2.35, -6.9, 0.048], [-0.75, 6.72, 2.39]],
        entry=[[-2.27, -6.42, 0.048], [3.22, -3.61, 2.39]],
        aft=[[-2.33, 3.31, 0.048], [3.17, 5.62, 2.39]],
        side=[[3.05, 0.79, 0.048], [9.27, 3.08, 2.39]],
    )
    passage_finish(job)
    job.config['bounce'] = [
        [-0.94, 4.92, 1.62, 3.79, 0.527, 0.537, 0.56],
        [1.766, -6.81, 1.51, 3.82, 0.51, 0.527, 0.56],
        [5.37, 1.91, 1.57, 3.95, 0.531, 0.55, 0.59],
        [0.41, 1.67, 1.58, 3.85, 0.358, 0.285, 0.201],
    ]
    for template, dx in [('end_door011', 6.899), ('end_door013', 8.914)]:
        pressure_hatch(job, template, [dx, 1.908, -0.0425])
    tracks(job, 6.899, 1.908, 0.336, 0.409, yaw=0, z=Z)
    tracks(job, 8.914, 1.908, 0.409, 0.333, yaw=0, z=Z)
    for dx, dy, yaw in [(-0.945, 6.74, -90), (1.765, -8.56, 90), (6.569, 1.91, 180)]:
        job.put('PassageSeal', dx, dy, yaw, z=Z)
    x = 0.41
    for i in range(4):
        y = -0.91 + (i - 1.5) * 3.822
        job.put('WatchFloor', x, y, z=Z)
        job.put('TransferRoof', x, y, z=Z)
        job.put('RelayWall', x, y, -90, z=Z)
    for a, b in [(-8.56, -4.865), (-4.865, -1.17), (4.99, 6.74)]:
        job.put('RelayWall', x, (a + b) * 0.5, 90, (b - a) / 3.822, Z)
    first, second, last = -4.42, -1.94, 5.63
    for y in (first, second, last):
        frame(job, x, y, Z, illuminated=True)

    # The lamp/plenum pitch is independent of the load-bearing ribs. Leave
    # the narrow returns beside the cross-passage free of instruments.
    widths = {'RelayConsole': 3.247, 'RelayPair': 2.265, 'RelayRaisedPair': 2.265, 'RelayMeter': 1.283, 'RelayDistribution': 3.193}

    def fit_bay(side, lo, hi, *units):
        raised = 'RelayRaisedPair' in units
        span = hi - lo
        yaw = 90 * side
        # The port soldier and broken droid both rest on a 175 mm step.
        # Recess the plinth and leave room under the two control panels.
        setback = 0.34 if raised else 0
        job.put('RelayPlinth', x + side * setback, (lo + hi) / 2, yaw, span, Z)
        if raised:
            job.put('RelayTread', x, (lo + hi) / 2, yaw, z=Z)
            job.clearance['relay_crew'] = [[-4.78, -7.32, 0.19], [-3.85, -5.40, 0.322]]
        gap = (span - sum(widths[u] for u in units)) / (len(units) + 1)
        if gap < 0.02:
            raise ValueError(f'Relay controls overrun frame clearance at {lo}..{hi}')
        start = lo + gap
        for unit in units:
            end = start + widths[unit]
            job.put(unit, x, (start + end) / 2, yaw, z=Z)
            a, b = sorted((x + side * 3.54, x + side * 4.89))
            job.clearance[f'console_{len(job.parts)}'] = [
                [a, start, 0.21 if raised else 0.065], [b, end, 2.035],
            ]
            start = end + gap

    # A shoe extends 494 mm either side of a frame centre, including its lamp.
    margin = 0.51
    for side in (-1, 1):
        # The thermal shutters on the end wall project past the liner.
        fit_bay(side, -7.79, first - margin, 'RelayRaisedPair' if side == -1 else 'RelayPair')
        fit_bay(side, first + margin, second - margin, 'RelayMeter')
    fit_bay(-1, second + margin, last - margin, 'RelayDistribution', 'RelayConsole')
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
