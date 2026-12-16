"""Command bridge. Keep the navigation instruments, glazing, doors and crew stations."""

import argparse
from pathlib import Path

from room_job import Job

CUT = """
object158 mesh43 object176 object170 object101 object395 object169 object156 object155 cylinder03 cylinder07 object121 object150 object152
object60 object95 object98 object11 object515 object401 object60mgd object98mgd object11mgd object401mgd object515mgd
""".split()


def author(survey, path):
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_07a',
        'h7',
        CUT,
        [-10.62, -10.88, -1.32],
        [10.97, 18.36, 4.55],
        [[0.244, 5.2, 1.58], [-5.38, -10.44, 0], [5.87, 17.76, 3.42]],
        [0.591, 0.51],
    )
    job.clearance.update(
        entry=[[-6.2, -10.65, 0.05], [-3.8, -1.67, 2.45]],
        exit=[[4.19, -10.65, 0.05], [6.6, -1.67, 2.45]],
        well=[[-0.687, 10.59, -0.93], [1.174, 11.48, -0.125]],
        opening=[[-0.281, 10.59, -0.125], [0.769, 11.48, 2.39]],
        left=[[-1.442, -0.38, 0.051], [-0.89, 13.6, 2.39]],
        right=[[1.39, -0.38, 0.051], [1.93, 13.6, 2.39]],
        fore=[[-0.21, 12.88, 0.05], [0.67, 16.72, 2.39]],
    )
    for asset in ('FlightDeck', 'FlightChart', 'FlightVault'):
        job.put(asset, 0.244, 0)
    for x, y, yaw in [
        (-0.593, 15.899, 0),
        (1.08, 15.899, 0),
        (-1.296, -2.132, -90),
        (-1.296, -4.518, -90),
        (1.08, -5.561, 90),
        (1.08, -3.174, 90),
        (-5.004, 0.926, 78.52),
        (-4.71, 2.922, 78.52),
    ]:
        job.put('FlightSeat', x, y, yaw)
    for x, y in ((2.216, 13), (2.552, 11.314), (2.892, 9.624), (4.442, 5.408)):
        for side in (-1, 1):
            job.put('FlightSeat', 0.244 + side * x, y, -78.52 * side)
    for y, yaw in ((11.902, 0), (10.162, 180)):
        job.put('FlightHelm', 0.244, y, yaw, z=-0.98)
    # Each bank follows the instrument face. The seat swivels follow the aisle.
    for sign in (-1, 1):
        for dx, y, z in ((4.062, 9.88, 1.141), (3.705, 11.56, 1.14), (3.349, 13.24, 1.139)):
            job.put('FlightScope', 0.244 + sign * dx, y, -78 * sign, z=z)
        for dx, y in ((6.179, 1.902), (5.663, 4.394)):
            job.put('WingScope', 0.244 + sign * dx, y, -78.3 * sign, z=1.0545)
        job.put('ForeScope', 0.244 + sign * 0.837, 17.036, z=1.1605)
        job.put('ForeKeys', 0.244 + sign * 0.837, 16.574, z=0.814)
        for dx, y in ((3.516, 9.765), (2.841, 13.135)):
            job.put('FlightKeys', 0.244 + sign * dx, y, -78.69 * sign, z=0.8125)
    job.write(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    author(args.survey, args.out)
