"""Command bridge. Keep live signals, glazing, door rigs and the two exterior returns."""

import argparse
from math import cos, radians, sin
from pathlib import Path

from room_job import Job
from runs import CHART_DROPS

CUT = """
object158 mesh43 object176 object170 object101 object395 object169 object156 object155 cylinder03 cylinder07 object121 object150 object152
object60 object95 object98 object11 object515 object401 object60mgd object98mgd object11mgd object401mgd object515mgd
object123 plane04 object122 object84 object553 object162 object03 object13 object167
object73 object545 object687 object171 object163 object399 object398 object175 object168
object166 object164 object157 object16 object15 object543 object532 object118 object105
object541 object114 object397 object400 object172 object87 object77 object174
""".split()


def station_seat(job, name, x, y, yaw, *, helm=False):
    """Reserve room for a seated operator, including space under the worktop."""
    floor = -0.98 if helm else 0
    cushion = floor + (0.387 if helm else 0.49)
    job.put('FlightHelm' if helm else 'FlightSeat', x, y, yaw, z=floor)
    # In seat space +Y faces the controls. Keep the legs separate so
    # projecting the angled seats to XY clears the sloped status strip.
    c, s = cos(radians(yaw)), sin(radians(yaw))
    for part, reach, width, depth, bottom, top in (
        ('boots', 0.546, 0.16, 0.096, floor + 0.049, floor + 0.154),
        ('shins', 0.49, 0.065, 0.055, floor + 0.15, cushion + 0.04),
        ('knees', 0.353, 0.17, 0.156, cushion + 0.034, cushion + 0.128),
        ('head', 0.092, 0.14, 0.114, cushion + 0.565, cushion + 0.899),
    ):
        dx = width * abs(c) + depth * abs(s)
        dy = depth * abs(c) + width * abs(s)
        for side in (-1, 1) if part == 'shins' else (0,):
            u = x - reach * s + side * 0.103 * c
            v = y + reach * c + side * 0.103 * s
            key = f'{name}_{part}_{side}' if side else f'{name}_{part}'
            job.clearance[key] = [[u - dx, v - dy, bottom], [u + dx, v + dy, top]]


def author(survey, path):
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_07a',
        'h7',
        CUT,
        [-10.62, -11.22, -1.32],
        [10.97, 18.36, 4.55],
        [[0.244, 5.2, 1.58], [-7.72, -11.22, -0.04], [8.208, 17.76, 3.42]],
        [0.765, 0.69],
        light_profile='low_light',
    )
    # Reflected light from the jambs, chart displays and forward stations.
    # Local metres, falloff radius and RGB levels for moving models.
    job.config['bounce'] = [
        [-4.945, -9.32, 1.61, 3.65, 0.717, 0.731, 0.742],
        [5.429, -9.32, 1.61, 3.65, 0.619, 0.639, 0.667],
        [0.244, 12.38, 1.54, 4.92, 0.443, 0.407, 0.342],
        [0.244, 16.75, 2.33, 4.72, 0.297, 0.376, 0.444],
    ]
    for sign in (-1, 1):
        job.config['bounce'].extend(
            [
                [0.244 + sign * 4.68, -5.61, 2.43, 5.17, 0.342, 0.294, 0.229],
                [0.244 + sign * 5.33, 3.19, 1.97, 5.19, 0.281, 0.335, 0.384],
                [0.244 + sign * 1.54, 7.18, 2.18, 4.76, 0.458, 0.416, 0.354],
                [0.244 + sign * 3.57, 11.44, 1.65, 4.32, 0.336, 0.39, 0.437],
            ]
        )
    # Narrow reflections on hand-polished edges, broader on painted skins.
    job.reflections.update(
        rim=[5.15, 0.024],
        alloy=[4.55, 0.036],
        iron=[3.27, 0.082],
        plate=[4.37, 0.047],
        walk=[4.12, 0.051],
        deck=[3.36, 0.086],
        ruby=[4.85, 0.075],
        hull=[4.24, 0.096],
        pearl=[4.68, 0.063],
        hatch=[4.94, 0.073],
        wine=[5.21, 0.058],
    )
    job.clearance.update(
        entry=[[-6.2, -10.65, 0.05], [-3.8, -1.67, 2.45]],
        exit=[[4.19, -10.65, 0.05], [6.6, -1.67, 2.45]],
        port_partition=[[-3.77, -9.97, 0.055], [-1.17, -7.32, 2.26]],
        starboard_partition=[[0.93, -9.97, 0.055], [4.11, -7.32, 2.26]],
        # Keep the full opening through to the floor. Below the overhang
        # the access ladder faces an open shoulder pocket on starboard.
        opening=[[-0.281, 10.59, -0.125], [0.769, 11.48, 2.39]],
        well=[[-0.281, 10.59, -0.93], [0.769, 11.48, -0.125]],
        shoulder=[[0.769, 10.59, -0.65], [1.174, 11.34, -0.125]],
        foot_space=[[-0.644, 10.59, -0.93], [1.132, 11.48, -0.674]],
        left=[[-1.442, -0.38, 0.051], [-0.89, 13.6, 2.39]],
        # The original transverse station occupies y = .13 to 1.88.
        # Its through route passes on the inboard side, then turns right.
        right=[[1.39, 1.97, 0.051], [1.93, 13.6, 2.39]],
        chart_turn=[[0.34, -0.29, 0.051], [0.79, 2.54, 2.39]],
        chart_crossing=[[0.6, 2.08, 0.051], [2.14, 2.55, 2.39]],
        fore=[[-0.21, 12.88, 0.05], [0.67, 16.72, 2.39]],
        watch=[[-1.25, 8.84, 0.05], [-0.76, 9.33, 2.13]],
        forward_crew=[[0.79, 14.45, 0.05], [1.28, 14.96, 2.13]],
        pilot_footwell=[[-2.375, 14.91, 0.034], [-2.075, 15.275, 0.218]],
        fore_camera=[[0.63, 13.25, 1.23], [0.94, 13.59, 1.83]],
    )
    # Leave space for a boot on each tread and for fingers behind the grip.
    job.clearance['grip'] = [[-0.497, 10.726, -0.441], [-0.354, 10.84, -0.204]]
    for step, z in enumerate((-0.316, -0.626)):
        job.clearance[f'tread_{step}'] = [
            [-0.461, 11.074, z + 0.008], [-0.192, 11.3, z + 0.172],
        ]
    for sign in (-1, 1):
        # The twelve fixed screens of object100 span both sides and ends
        # of the control well. Protect each face from ladder and switch parts.
        for name, x0, x1, y0, y1, z0, z1 in (
            ('side_aft', 0.344, 0.532, 11.373, 11.856, -0.454, -0.254),
            ('side_fore', 0.344, 0.532, 12.073, 12.556, -0.454, -0.254),
            # Leave the 0.25 m seat half-width out of the lower sightlines.
            ('low_aft', 0.258, 0.925, 9.487, 10.215, -0.895, -0.687),
            ('low_fore', 0.258, 0.925, 10.294, 11.022, -0.895, -0.687),
            ('bow', 0.07, 0.462, 12.477, 12.612, -0.445, -0.262),
            ('stern', 0.212, 0.495, 9.056, 9.323, -0.779, -0.626),
        ):
            a, b = sorted((0.244 + sign * x0, 0.244 + sign * x1))
            job.clearance[f'well_{name}_{sign}'] = [[a, y0, z0], [b, y1, z1]]
        emitter = 0.244 + sign * 7.276
        job.clearance[f'chart_deck_{sign}'] = [
            [emitter - 0.41, -10.02, 0.021], [emitter + 0.41, -3.01, 0.48],
        ]
    for asset in (
        'FlightDeck',
        'FlightChart',
        'FlightVault',
        'FilterCabinets',
        'AfterBays',
        'ChartCasings',
        'ControlWell',
        'BridgeShell',
        'BridgeWalk',
    ):
        job.put(asset, 0.244, 0)
    # The ramp owns the port hatch motor. The other one belongs to this room.
    for x in (-4.945, 5.429):
        job.put('PassageSeal', x, -10.65, 90, z=1.267)
    job.fixtures.append(dict(model='dor_lhr01', template='end_door15', anchor=[5.429, -11.109, -0.0408]))
    job.put('CourseRepeater', 0.241, 8.186)
    job.put('HelmTrim', 0.244, 9.572, z=0.248)
    job.put('WatchRib', 0.244, 7.36)
    job.put('WatchRib', 0.244, 7.36, 180)
    for y in CHART_DROPS:
        job.put('ChartDrop', -0.11, y)
    # Keep the original seat telemetry registered. Each seat, key tray and
    # repeater share one centreline, with consoles on opposite faces.
    for seat, desk, yaw, positions in (
        (-1.296, -0.578, -90, (-4.518, -2.132)),
        (1.08, 0.358, 90, (-5.561, -3.174)),
    ):
        for y, terminal in zip(positions, ('ChartCourse', 'ChartLoad'), strict=True):
            station_seat(job, f'{terminal}_{yaw}', seat, y, yaw)
            job.put(terminal, desk, y, yaw, z=0.935)
            # Keep the view from the seat to the display clear of lamps and posts.
            a, b = sorted((seat, desk))
            job.clearance[f'chart_view_{yaw}_{terminal}'] = [
                [a, y - 0.29, 1.064], [b, y + 0.29, 1.345],
            ]
    job.put('ChartKeys', 2.024, 0.562, z=0.935)
    job.put('ChartKeys', 3.085, 1.498, 180, z=0.935)
    job.put('BowGlass', 0.244, 17.86, z=1.96)
    job.put('BowDesk', 0.244, 17.86)
    job.put('TrunkArch', 0.244, 7.36)
    for name, x, y, yaw in (
        ('pilot_port', -0.593, 15.899, 0),
        ('pilot_starboard', 1.08, 15.899, 0),
        ('wing_aft', -5.004, 0.926, 78.52),
        ('wing_centre', -4.71, 2.922, 78.52),
    ):
        station_seat(job, name, x, y, yaw)
    for name, x, y in (
        ('forward', 2.216, 13),
        ('plot', 2.552, 11.314),
        ('aft', 2.892, 9.624),
        ('wing_fore', 4.442, 5.408),
    ):
        for side in (-1, 1):
            station_seat(job, f'{name}_{side}', 0.244 + side * x, y, -78.52 * side)
    for y, yaw in ((11.902, 0), (10.162, 180)):
        station_seat(job, f'helm_{yaw}', 0.244, y, yaw, helm=True)
    # Each bank follows the instrument face. The seat swivels follow the aisle.
    for sign in (-1, 1):
        # Reserve the space directly above the grille, including its screw heads.
        x = 0.244 + sign * 2.294
        job.clearance[f'demister_{sign}'] = [
            [x - 0.463, 16.339, 0.991], [x + 0.463, 16.873, 1.16],
        ]
        job.put('BankGlass', 0.244 + sign * 4.17, 12.85, -78.3 * sign, z=1.96)
        job.put('WingGlass', 0.244 + sign * 6.245, 3.189, -78.3 * sign, z=1.96)
        job.put('WingDesk', 0.244 + sign * 6.178, 3.175, -78.3 * sign)
        job.put('RightDesk' if sign > 0 else 'LeftDesk', 0.244 + sign * 4.17, 12.85, -78.3 * sign)
        # A common switchboard spans the two original scopes. The three
        # control positions line up with the wing's selector modules.
        job.put('WingKeys', 0.244 + sign * 5.5955, 3.081, -78.3 * sign, z=0.821)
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
