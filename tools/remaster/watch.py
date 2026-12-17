"""Transfer station with offset hatches and two distinct cargo lanes."""

import argparse
from pathlib import Path

from room_job import Job
from runs import tracks

CUT = """
plane03 object08 object2402 object2350 object2401 mesh323 mesh312 object2361
object2403 object2353 object2356 object2364 mesh311 object2366 object2371
object2373 object2374 object2378 object2384 object2385 object2389 object2396
object2398 object2407 object2408 object2369 object2372 object2352 object2394 object2409
mesh06 object27 box107 object5018
""".split()


def frame(job, x, y, z=0, *, suspended=False, illuminated=False):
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
    prefix = 'Transfer' if illuminated else 'Watch'
    job.put(prefix + ('Corbel' if suspended else 'Arch'), x, y, z=z)


def author(survey, path):
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_04a',
        'h4',
        CUT,
        [-6.55, -8.24, -1.84],
        [6.59, 8.51, 2.79],
        [[0.055, -1.9, 0.38], [-5.77, -7.74, -1.27], [5.89, 7.56, 2.32]],
        [0.68, 0.59],
    )
    tracks(job, -1.302, 7.9827, 0.478, 0.435)
    x = 0.055
    job.clearance.update(
        east=[[1.23, -7.85, -1.224], [2.91, 5.91, 1.23]],
        west=[[-2.78, -6.41, -1.224], [-1.11, 7.99, 1.23]],
        locker=[[3.37, 1.281, -1.22], [4.05, 2.527, -0.288]],
        metalbox=[[-3.99, -3.64, -1.22], [-3.17, -2.84, -0.36]],
        rear_bin=[[-5.20, -1.028, -1.08], [-4.45, -0.28, -0.38]],
        aft_drum=[[-4.97, -2.52, -1.081], [-4.30, -1.83, -0.261]],
        drums=[[-4.81, -1.78, -1.081], [-4.14, 0.548, -0.261]],
        front_drum=[[-3.96, -2.23, -1.22], [-3.23, -1.574, -0.38]],
        inbound=[[-0.06, -7.83, -1.21], [2.88, -7.56, 1.395]],
        outbound=[[-2.76, 7.33, -1.21], [0.16, 7.69, 1.395]],
        entry=[[-2.64, -7.19, -1.224], [2.71, -5.32, 1.23]],
        exit=[[-2.68, 3.59, -1.224], [2.71, 5.82, 1.23]],
        # Local bounds of the fallen Republic soldier on the high tread.
        # Include the boot against the near post and the knee under the rack.
        fallen=[[3.90, 4.06, -1.09], [5.25, 5.96, -0.788]],
    )
    # Use restraints behind the containers. The forward rib lands beside
    # the raised tread, leaving the full width of its edge clear.
    pitch = 3.822
    banks = (
        ('TransferAft', 'TransferAft'),
        ('TieDown', 'TransferDispatch'),
        ('TieDown', 'TieDown'),
        ('TransferControl', 'TrippedBank'),
    )
    for i, pair in enumerate(banks):
        y = -0.09 + (i - 1.5) * pitch
        job.put('WatchFloor', x, y)
        job.put('TransferRoof', x, y)
        for sign, bank in zip((-1, 1), pair, strict=True):
            job.put(bank, x, y, sign * 90)
            # The native walkmesh steps up at the aft pair and at dispatch.
            # Protect the approach, operator and headroom above each tread.
            reach = {'TransferAft': 5.09, 'TransferControl': 4.41, 'TransferDispatch': 5.46}
            if bank in reach:
                a, b = sorted((x + sign * 2.82, x + sign * reach[bank]))
                job.clearance[f'operator_{i}_{sign}'] = [
                    [a, y - 1.165, -1.032], [b, y + 1.165, 0.927],
                ]
    for y in (-0.09 - pitch, 3.54):
        frame(job, x, y, illuminated=True)
    job.put('TransferTable', x, -0.88)
    job.put('WatchEnd', x, -7.74)
    job.put('WatchEnd', x, 7.56, 180)
    job.put('PassageSeal', 1.415, -7.693, 90)
    job.put('PassageSeal', -1.302, 7.511, -90)
    # Each group of fixed cases replaces part of the same two room meshes.
    for y in (-2.422, -1.382, 2.831):
        job.put('Cassette', -3.62, y, -90, z=-1.267)
    for y in (0.573, 1.012, 2.829):
        job.put('Cassette', 3.725, y, 90, z=-1.267)
    job.put('StrapBed', -4.664, -1.015, z=-1.267)
    # 03a owns the aft door. Keep the new cargo registered to each live
    # instance, including the usable trunk that shares a model with two props.
    for model, template, anchor in [
        ('dor_lhr01', 'end_door012_2', [-1.302, 7.9827, -1.31576]),
        ('plc_footlker', 'footlker003', [3.70618, 1.90836, -1.275]),
        ('plc_metalbox', 'metalbox001', [-3.57513, -3.24335, -1.275]),
        ('plc_metalbox', 'plc_metalbox', [-4.83030, -0.67514, -1.09502]),
        ('plc_metalbox', 'plc_metalbox', [-4.04734, -0.46573, -1.275]),
        ('plc_plstccrt', 'plc_plstccrt', [-3.60666, -1.91859, -1.2665]),
        ('plc_plstccrt', 'plc_plstccrt', [-4.64582, -2.19062, -1.105]),
        ('plc_plstccrt', 'plc_plstccrt', [-4.47739, -1.44203, -1.105]),
        ('plc_plstccrt', 'plc_plstccrt', [-4.47739, 0.20487, -1.105]),
    ]:
        job.fixtures.append(dict(model=model, template=template, anchor=anchor))
    job.write(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    author(args.survey, args.out)
