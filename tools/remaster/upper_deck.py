"""Bridge approach and two hatch-to-hatch galleries on the higher deck."""

import argparse
from pathlib import Path

from approach import passage, wall
from room_job import Job
from runs import (
    ACROSS, ALONG, LINER_PANEL, LINER_RIB, PITCH, SPUR_END, SPUR_START, THROAT_HALF,
    Run, shutter_slot, tracks,
)

Z = 1.267


def passage_finish(job):
    job.reflections.update(walk=[4.32, 0.053], hull=[4.45, 0.095], rim=[5.05, 0.024],
                           alloy=[4.54, 0.039], iron=[3.33, 0.081], ruby=[3.69, 0.083])


def pressure_hatch(job, template, anchor, *, probe_lit=False, bridge_side=None):
    """Bind one intact moving door at its surveyed room-local pivot."""
    fixture = {'model': 'dor_lhr01', 'template': template, 'anchor': anchor}
    if probe_lit:
        fixture['probe_lit'] = True
    if bridge_side is not None:
        fixture.update(model='bridge_hatch', pearl_side=bridge_side)
    job.fixtures.append(fixture)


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
    # The east rail continues uninterrupted through the fight. Only the
    # west side turns away into the passage to the damaged hatch.
    job.config['deck_datum'] = [x, y]
    for start in (-14.29, y+ALONG):
        run = Run(job, x, start, 90, trunk.length/2-ALONG, z=Z)
        passage(run, 2, canopy='CanopySplit')
        wall(run, 2, True)
    wall(trunk, 6, damage={(1, 1): 'Ding', (3, -1): 'Spall'})
    for part in ('DuelCeiling', 'DuelHull', 'DuelDeck'):
        job.put(part, x, y, z=Z)
    job.config['deck_paths'] += [[x, y-ALONG, x, y+ALONG, 0], [x-ACROSS, y, x, y, 0]]
    job.config['light_pockets'] += [
        [-9.22, y, 1.36, .78, 2.68, 1.53, 3.96, .21],
        [x, y, 0., 1.83, 1.7, 1.36, 1.73, .28],
        [x-ACROSS, y, 0., 1.56, 5.2, .84, 1.51, .1],
    ]
    for sign in (-1, 1):
        job.config['light_pockets'] += [
            [x-1.84, y+sign*1.84, Z+2.06, 3.12, 3.12, .72, 3.8, .67],
            [x+1.12, y+sign*2.38, Z+2.06, 2.1, 2.6, .72, 2.9, .55],
            [x-3.82, y+sign*3.82, Z+1.48, 2.15, 2.15, 1.22, 2.65, .24],
        ]
    job.config['air_pockets'] = [
        [4.08, 3.57, 1.83, 1.92, 2.62, 1.01, .62],
    ]
    # The landing shares the uphill hatch. Keep its four pads level.
    trunk.place('Bulkhead', 0)
    trunk.place('Pads', 0)
    trunk.place('Bulkhead', trunk.length, True)
    trunk.place('Pads', trunk.length, True)
    tracks(job, x, -14.711, 0.428, 0.43, z=Z)
    job.clearance['shutter'] = shutter_slot(x, -14.711, Z)
    tracks(job, x, 14.88, 0.427, 0.466, z=Z)
    tracks(job, -3.817, -5.503, 0, 0.251, z=Z, jammed=True)
    # Two live doors with the same model. The transverse door is a different,
    # damaged rig. Keep its arc emitters live.
    # The approach sees both leaves from beyond the reach of the local
    # lamp list. Sample the return from the two lit faces of the jamb.
    pressure_hatch(job, 'end_door16', [6.7707, -14.711, -0.0408], probe_lit=True)
    job.config['bounce'] = [
        [6.7707, -14.711 + side*.64, 1.40, 1.72, .68, .70, .72]
        for side in (-1, 1)
    ]
    # The bridge-facing leaf shares its pale enamel with the exit opposite it.
    pressure_hatch(job, 'end_door08', [6.7707, 14.88, -0.0408], bridge_side=1)
    # The cap and hatch set the rib positions independently of the ceiling
    # pitch. Terminate each pressing at the frame, including the short bays.
    hatch = -3.82
    start, end = hatch+SPUR_START, hatch+SPUR_END
    arm = Run(job, start, y, 0, end-start, z=Z)
    passage(arm, 3, deck='DuelSpur', canopy='CanopySplit')
    edge = start
    for rib in (-7.218, -2.714, None):
        stop = end if rib is None else rib-LINER_RIB/2
        count = round((stop-edge)/(2*LINER_PANEL))
        span = (stop-edge)/count
        for i in range(count):
            arm.place('Half', edge-start+(i+.5)*span, True, span/(2*LINER_PANEL), family='Liner')
        if rib is not None:
            arm.place('Frame', rib-start, True, family='Liner')
            edge = rib+LINER_RIB/2
    for sign, limit in ((-1, start), (1, end)):
        edge = hatch+sign*(THROAT_HALF+LINER_RIB)
        arm.place('Frame', edge-start-sign*LINER_RIB/2, family='Liner')
        arm.place('Half', (edge+limit)/2-start, False, abs(limit-edge)/(2*LINER_PANEL),
                  family='Liner')
    job.clearance['shutter_crew'] = [[-8.755, 1.23, 0.032], [-8.02, 2.56, 0.314]]
    job.put('PassageBlind', -9.37, y, -90)
    # The jamb lights and stops belong to the throat itself.
    job.put('EmergencyThroat', hatch, -5.26, z=Z)
    job.write(path)


def forward(survey, path):
    cuts = [
        'object' + str(i)
        for i in (94, 1179, 148, 1155, 149, 1169, 1164, 3158, 3180, 3159, 23, 3154, 3162, 3155, 285)
    ]
    # plane08 carries the old red ceiling and end-wall fields across both bays.
    cuts.extend(['object01', 'object291', 'plane08'])
    gate(survey, path, '08c', 'hc', cuts, 0.09, -4.67, 9.39)


def aft(survey, path):
    cuts = [
        'object' + str(i)
        for i in (5043, 5042, 5040, 5039, 5036, 5034, 5033, 5031, 5030, 5029, 5028, 5035)
    ] + ['mesh10', 'mesh09', 'mesh11', 'plane16', 'object20']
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
    # 08b has two raised areas in the stock walkmesh below the torn covers.
    bottom = .25 if room == '08b' else .042
    job.clearance['trunk'] = [[x - 1.32, y, bottom], [x + 1.32, y + length, 2.38]]
    hall = Run(job, x, y, 90, length, z=Z)
    passage_finish(job)
    job.config['deck_datum'] = [x, y+length/2]
    del job.reflections['walk']
    # Both sides of the relay have two pairs of lozenges centred on
    # the overhead bays (object1155 forward and object5028 aft).
    passage(hall, 2, canopy='CanopySplit' if room == '08c' else 'AftRoof')
    for reverse in (False, True):
        wall(hall, 2, reverse)
    for i in range(2):
        centre = y + (i + .5) * hall.length / 2
        for label, side in (('west', -1), ('east', 1)):
            # The inset opal sits behind the bezel's 4.511 m front edge.
            tip = x + side * 4.51
            job.clearance[f'{label}_lens_{i}'] = [
                [min(x, tip), centre-.12, Z-.13], [max(x, tip), centre+.12, Z+.74]
            ]

    if room == '08c':
        forward_link(hall)
    else:
        aft_link(hall)
    job.write(path)


def aft_link(hall):
    """The two bent skins and the damaged shutter are unique to the dead end."""
    job = hall.job
    x, y, z = hall.start
    jam, relay = -5.248, 4.925
    # Keep the jamb inside the shorter return and clear of the shutter pocket.
    hall.place('AftEnd', 0, scale=(y-jam-.142)/.273)
    hall.place('AftEnd', hall.length, True)
    job.put('AftSheets', 0, 0)
    tracks(job, x, jam, 0, y-jam, z=z, jammed=True)
    tracks(job, x, relay, relay-(y+hall.length), .437, z=z)
    pressure_hatch(job, 'end_door07', [x, relay, -.0408], probe_lit=True)
    job.clearance.update(
        relay_slot=shutter_slot(x, relay, z),
        jam_slot=shutter_slot(x, jam, z),
        landing=[[-1.37, 3.24, .035], [1.63, 4.45, 2.35]],
        middle=[[-2, -2.07, .035], [2.26, .43, 2.35]],
        footing=[[-.21, -4.49, .063], [.53, -3.70, 2.18]],
    )
    job.config['bounce'] = [
        [x, relay+side*.64, 1.40, 1.72, .68, .70, .72] for side in (-1, 1)
    ]


def forward_link(hall):
    """The bridge and relay share a bright two-bay pressure compartment."""
    job = hall.job
    x, y, z = hall.start
    # Object3180 has seven clipped treads. The relay has one bare corner.
    hall.place('Bulkhead', 0)
    hall.place('RelayPads', 0)
    hall.place('CabinSeal', hall.length, True)
    relay, bridge = -5.096, 5.146
    tracks(job, x, relay, .428, y-relay, z=z)
    tracks(job, x, bridge, bridge-(y+hall.length), .465, z=z)
    job.clearance['relay_slot'] = shutter_slot(x, relay, z)
    job.clearance['bridge_slot'] = shutter_slot(x, bridge, z)
    # Door 15 already belongs to the bridge. Only bind the relay leaf.
    pressure_hatch(job, 'end_door19', [x, relay, -.0408], probe_lit=True)
    job.config['bounce'] = [
        [x, relay + side*.64, 1.40, 1.72, .68, .70, .72] for side in (-1, 1)
    ]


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
        [.664, .61],
        light_profile="cool_shadow",
    )
    job.clearance.update(
        east=[[1.55, -8.52, 0.048], [3.17, 4.36, 2.39]],
        west=[[-2.35, -6.9, 0.048], [-0.75, 6.72, 2.39]],
        entry=[[-2.27, -6.42, 0.048], [3.22, -3.61, 2.39]],
        aft=[[-2.33, 3.31, 0.048], [3.17, 5.62, 2.39]],
        side=[[3.05, 0.79, 0.048], [9.27, 3.08, 2.39]],
    )
    passage_finish(job)
    job.reflections.pop('walk')
    job.reflections.pop('ruby')
    job.reflections['passdeck'] = [1.63, .119]
    job.config['deck_datum'] = [.399, -.914]
    job.config['deck_paths'] = [
        [x, -7.98, x, 6.09, 0] for x in (-1.49, 2.41)
    ] + [[2.4, 1.91, 6.32, 1.91, 0]]
    job.config['light_pockets'] = [
        [.399, -.88, 0, 10.5, 15.8, 3.1, .24, .27],
        [.399, -.88, 2.03, 10.8, 14.4, 4, .52, .05],
        [-2.403, -7.58, 0, 3.5, 2.47, 1.57, 3.5, 0],
        [3.201, 5.84, 0, 3.5, 2.47, 1.57, 3.5, 0],
        [.41, 1.67, .617, 1.48, 1.47, .74, 1.92, 0],
    ]
    job.config['bounce'] = [
        [-2.403, -7.74, 1.51, 2.85, .57, .395, .114],
        [3.201, 5.98, 1.51, 2.85, .57, .395, .114],
        [5.37, 1.91, 1.57, 3.95, .26, .25, .24],
        [.41, 1.64, .77, .91, .63, .391, .099],
    ]
    for template, dx in [('end_door011', 6.899), ('end_door013', 8.914)]:
        pressure_hatch(job, template, [dx, 1.908, -.0425], probe_lit=True)
    tracks(job, 6.899, 1.908, .336, .409, yaw=0, z=Z)
    tracks(job, 8.914, 1.908, .409, .333, yaw=0, z=Z)
    for dx, dy, yaw in [(-.945, 6.736, -90), (1.765, -8.564, 90), (6.56, 1.91, 180)]:
        job.put('PassageTransferSeal', dx, dy, yaw, z=Z)
    job.put('Throat', 9.24, 1.91, 90, z=Z)
    job.put('RelayJambs', 0, 0)
    job.put('RelayRepeaters', -2.403, -8.564)
    job.put('RelayRepeaters', 3.201, 6.736, 180)
    job.put('RelayDeck', .349, -.822, z=1.275)
    job.put('RelayDesk', .41, 0)
    job.clearance.update(
        signal=[[.31, 1.497, .708], [.51, 1.549, .85]],
        casualty=[[-4.771, -7.31, .192], [-3.852, -5.41, .322]],
        near_bank=[[-3.67, -8.43, .26], [-1.12, -7.41, 2.81]],
        far_bank=[[1.93, 5.67, .26], [4.47, 6.60, 2.81]],
    )

    # The bay pitch matches 04a. Only the middle frame has a through route.
    x = .399
    for i, y in enumerate((-6.864, -1.764, 3.336)):
        job.put('TransferAftCove' if i == 0 else 'TransferCove', x, y, z=1.275)
        job.put('RelayBank' if i else 'TransferLiner', x, y, 180, z=1.275)
        job.put(('TransferRib', 'RelayBranchRib', 'RelayEndRib')[i], x, y+2.55, z=1.275)
    job.put('TransferLiner', x, -6.864, z=1.275)
    job.put('RelayShortBank', x, -2.3355, z=1.275)
    # object265 occupies four of the twelve overhead plates.
    rows = [(-.641, 1.412, -7.746), (-.644, 1.405, -6.075),
            (-.611, 1.405, -2.642), (-.611, 1.405, -.984),
            (-.611, 1.462, 2.441), (-.611, 1.462, 4.163)]
    for i, (left, right, y) in enumerate(rows):
        for j, cx in enumerate((left, right)):
            panel = (i, j) in {(1, 1), (2, 0), (3, 0), (4, 1)}
            job.put('TransferPanel' if panel else 'TransferCover', cx, y, z=1.275)
    job.write(path)


RECIPES = {'06a': command, '08c': forward, '08b': aft, '08a': relay}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('room', choices=RECIPES)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    RECIPES[args.room](args.survey, args.out)
