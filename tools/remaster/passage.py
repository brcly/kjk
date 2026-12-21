"""Fit the passage library to the first casualty compartment using a local survey."""

import argparse
from pathlib import Path

from room_job import Job
from runs import LINER_PANEL, PITCH, tracks

# Select only the faces we replace. Retain original hatches, curved end closures,
# floor scars, effects, moving parts and the visibility mesh.
CUT = """
object3006 object141 object93 object89 object3057 object3002 object3061 object3116 object3112 object3099
object3086 object3081 object3068 object3062 object3055 object2896 object2894
object261 object2882 object2875 object2863 object2891 object3005 object3001
object2986 object2892 mesh17 object257 object3076 mesh150 object203 object2879
object3091 object2890 object3110 object24 patch_floor15 object3103 object86 object2886
""".split()


def author(survey, path):
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_02a',
        'h2',
        CUT,
        [-10.01, -5.5, -1.68],
        # The recessed jamb extends beyond the 9.602 m wall face. Stop
        # before the near edge of door 02's slot at 10.023 - 0.130 m.
        [9.89, 5.5, 2.61],
        [[0.19, 0.01, 0.12], [-9.22, -4.82, -1.27], [9.6, 4.83, 2.11]],
        [0.79, 0.739],
        light_profile='cool_shadow',
    )
    job.config['service_wear'] = True
    job.reflections.update(passdeck=[1.25, .135], arch=[6.4, .086], iron=[5.1, .073], rim=[5.4, .052])

    # The shared cabin hatch is owned by 01a. The other shutter sits beyond
    # the room cut box, on the original transition plane to the junction.
    job.fixtures.extend([
        dict(model='dor_lhr01', template='end_door02', anchor=[10.023, 0.006, -1.31576]),
        dict(model='plc_pwrcond', template='plc_pwrcond', anchor=[1.54517, 2.44698, -1.275]),
    ])
    job.clearance['aisle'] = [[-9.35, -1.35, -1.224], [9.69, 1.36, 1.19]]
    job.clearance['conductor_approach'] = [[0.48, 1.37, -1.224], [1.74, 2.34, 0.82]]
    # The placed conductor faces the aisle at 180 degrees. Include both
    # deck glands and the back of the elbows, beyond the approach volume.
    job.clearance['conductor'] = [[.86, 2.29, -1.224], [2.23, 2.64, -.475]]
    job.clearance['repair_droid'] = [[1.74, 1.37, -1.224], [3.21, 2.31, 0.82]]
    for label, x in [('aft_hatch', -9.22), ('forward_hatch', 9.602)]:
        job.clearance[label] = [[x - 0.1, -1.48, -1.213], [x + 0.1, 1.48, 1.41]]

    # The cabin supplies the opposite return. The next door is lined by 03a.
    tracks(job, -9.6545, 0.006, 0, 0.434, yaw=0)
    x0 = .186
    # Center, radii (m), remaining linear light and cool shift. Let the
    # two intact ends recover fully outside the damaged pair of bays.
    job.config['light_pockets'] = [
        [x0, .006, -1.16, 5.35, 6.8, 2.85, .23, .89],
        [x0 - .5*PITCH, 3.24, .08, 3.30, 3.7, 2.70, .22, .72],
        # Keep the contact shadow low enough to miss the raised sheet faces.
        [x0, 1.91, -1.27, 2.65, 1.22, .20, .07, .82],
        [x0, -1.90, -1.27, 2.70, 1.19, .20, .065, .82],
    ]
    for i in range(4):
        x = x0 + (i - 1.5) * PITCH
        job.put('LinerDeck', x, .006)
        job.put('LinerKeel', x, .006)
    for end, angle in ((-1, 0), (1, 180)):
        job.put('PassageCabinSeal', x0 + end * 2 * PITCH, .006, angle)
    # The two half bays finish against the hatches. Reserve exactly half
    # a frame on the other side of each pressing.
    for yaw in (0, 180):
        for end in (-1, 1):
            job.put('LinerHalf', x0 + end * (2 * PITCH - LINER_PANEL), .006, yaw)
            job.put('LinerWall', x0 + end*PITCH, .006, yaw)
        job.put('LinerSteam' if yaw else 'LinerBreach', x0, .006, yaw)
        for i in range(4):
            failed = yaw == 180 and i == 1
            job.put('LinerDarkFrame' if failed else 'LinerFrame', x0 + (i - 1.5) * PITCH, .006, yaw)
    job.write(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    author(args.survey, args.out)
