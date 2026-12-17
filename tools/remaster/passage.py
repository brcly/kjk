"""Fit the passage library to the first casualty compartment using a local survey."""

import argparse
from pathlib import Path

from room_job import Job
from runs import tracks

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
        [9.71, 5.5, 2.61],
        [[0.19, 0.01, 0.12], [-9.22, -4.82, -1.27], [9.6, 4.83, 2.11]],
        [0.72, 0.645],
        beacon=dict(center=[0.186, 0.006, 1.469], range=4.82, color=[1.19, 0.143, 0.026], seconds=2.85),
    )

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

    def put(asset, x, yaw=0):
        job.put('Passage' + asset, x, 0.006, yaw)

    # The cabin supplies the opposite return. The next door is lined by 03a.
    tracks(job, -9.6545, 0.006, 0, 0.434, yaw=0)
    x0, pitch = 0.186, 4.708
    for i in range(4):
        x = x0 + (i - 1.5) * pitch
        put('Deck', x)
        put('Keel', x)
    for end, angle in ((-1, 0), (1, 180)):
        put('Sill', x0 + end * 2 * pitch, angle)
        put('Seal', x0 + end * 2 * pitch, angle)
    for yaw in (0, 180):
        for i in range(-2, 3):
            # End panels use half bays, trimmed at the end stations.
            if abs(i) == 2:
                put('Half', x0 + i * pitch * 0.875, yaw)
            else:
                bay = 'Steam' if yaw else 'Breach'
                put('Wall' if i else bay, x0 + i * pitch, yaw)
        for i in range(4):
            put('Frame', x0 + (i - 1.5) * pitch, yaw)
    put('Signal', x0)
    put('Peel', x0)
    put('Split', x0, 180)
    job.write(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    author(args.survey, args.out)
