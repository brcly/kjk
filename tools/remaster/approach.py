"""Endar Spire port and starboard turns, central crossing and uphill gallery."""

import argparse
from pathlib import Path

from room_job import Job
from runs import LINER_PANEL, LINER_RIB, PITCH, PORT_DIVIDER, TURN_RADIUS, Run, shutter_slot, tracks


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


def wall(run, count, reverse=False, *, standby=(), windows=False, damage=None, step_down=()):
    """Fill the spaces between frames with two pressed sheets on either side."""
    step = run.length / count
    if step <= LINER_RIB or run.radius:
        raise ValueError('Frames need a clear straight span')
    for i in range(count):
        # Give the shallow lower pressing a longer run beside the blast camera.
        shift = .20 if (i, -1) in step_down else 0.
        at = (i + .5) * step + shift
        low = i in standby
        frame = 'ReserveFrame' if low else 'Frame'
        run.place(frame, at, reverse, family='Liner')
        panel = 'Sill' if windows else 'Half'
        for side in (-1, 1):
            # The ramp loses one circuit on each wall. The lamps still glow.
            part = 'Reserve' if low else panel
            if damage:
                part = damage.get((i, side), part)
            if (i, side) in step_down:
                part = 'Step'
            span = (step-LINER_RIB)/2 - side*shift
            centre = at + side*(span+LINER_RIB)/2
            run.place(part, centre, reverse, span/(2*LINER_PANEL), family='Liner')


def curved_wall(run, *, trim=0, struck=False):
    """Small-radius inside skin and a longer, continuously lit outer sweep."""
    outside = run.radius < 0
    run.place('Inside', run.length/2, not outside, run.length/(4*LINER_PANEL), family='Liner')
    step = (run.length - trim) / 6
    for i in range(6):
        part = 'Bow' if i in (1, 4) else 'Half'
        if struck:
            part = {2: 'Scuff', 3: 'Strike', 4: 'BowHit', 5: 'Spall'}.get(i, part)
        run.place(part, (i+.5)*step, outside, step/(2*LINER_PANEL), family='Liner')


def passage(run, count, *, deck=None, canopy='Canopy'):
    """Fit the overhead and the walking surface to the same surveyed run."""
    run.row('CanopyTurn' if run.radius else canopy, count)
    run.job.config['light_profile'] = 'strip_light'
    run.job.reflections.update(passdeck=[1.63, .119], arch=[6.4, .086], iron=[5.1, .073])
    if deck:
        run.place(deck, 0, family='')
    elif run.radius:
        # Start at the opposite end for the clockwise port bend.
        reverse = run.radius < 0
        x, y, z, yaw = run.at(run.length if reverse else 0)
        run.job.put('BendDeck', x, y, yaw + (180 if reverse else 0), z=z)
    else:
        step = run.length/count
        for i in range(count):
            run.place('Track', (i+.5)*step, scale=step/PITCH, family='Liner')

    paths = run.job.config.setdefault('deck_paths', [])
    segments = 24 if run.radius else 1
    for i in range(segments):
        x, y, z, _ = run.at(run.length*i/segments)
        u, v, w, _ = run.at(run.length*(i+1)/segments)
        paths.append([x, y, u, v, z-1.267, w-1.267])

    # Local return inside each framed recess. Follow the deck grade and
    # retain the room-wide falloff and the standby lights on the ramp.
    if not run.radius:
        run.job.reflections.update(mainpipe=[6.2, .052], pipe=[5.4, .081])
        pockets = run.job.config.setdefault('light_pockets', [])
        for i in range(count):
            x, y, z, _ = run.at((i+.5)*run.length/count)
            pockets.append([x, y, z+2.06, 2.1, 2.1, .72, 2.9, .55])


def bend(survey, path):
    # Replace the fixed enamel and livery here. The adjacent room owns the
    # tracks and sliding leaves. Keep the occlusion shell and both strikes.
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
            173,
            177,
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
        shutter=shutter_slot(.858, -13.0366),
        entrance=[[-0.37, -12.54, -1.22], [2.05, -3.71, 1.17]],
        exit=[[-8.82, 0.574, -1.22], [-3.49, 2.94, 1.17]],
    )
    straight = Run(job, 0.85, -12.61, 90, 8.89)
    passage(straight, 2)
    wall(straight, 2, damage={(0, 1): 'Scuff', (1, 1): 'Strike'})
    wall(straight, 2, True, damage={(1, -1): 'Strike'})
    straight.place('Bulkhead', 0)
    # Object159 has just three octagonal pads. Leave the fourth space bare.
    straight.place('ThreePads', 0)
    bend = Run.quarter(job, 0.85, -3.72, 90, TURN_RADIUS)
    # Follow the party around the bend. Diagonal shortcuts through the
    # inside of the turn used to force a flat spot in the hull.
    bend.protect_curve('approach', half_width=1.72)
    passage(bend, 2)
    job.config['light_pockets'] += [
        [2.82, 2.76, .24, 7.9, 7.7, 4., .076, .48],
        [-2.03, 5.56, 1.24, 5.8, 4.3, 3.55, .065, .5],
        # The outer elbow is between two lit ribs. Keep the cool shadow
        # beneath the strike clear of the walking lane and its casualties.
        [2.26, 3.15, -.54, 4.32, 4.32, 1.64, .37, .15],
        [1.83, 1.37, -1.27, 6.2, 5.3, 1.58, .32, .12],
        [.85, -6.32, -1.27, 3.22, 4.95, 1.18, .52, .36],
        [-6.15, 1.75, -1.27, 3.6, 3.4, 1.1, .61, .27],
        [-1.5, 5.21, -.87, 5.9, 3.85, 1.64, .18, .18],
        [.4, 1.25, -1.26, 5.3, 5.7, 1.5, .59, .14],
    ]
    # Fine residue caught in the light over the battered outer liner.
    job.config['air_pockets'] = [
        [3.18, -.62, 1.22, 2.24, 3.62, .86, .82],
        [1.08, 1.79, 1.57, 2.96, 1.75, .51, .50],
    ]
    curved_wall(bend, struck=True)
    end = Run(job, -4.62, 1.75, 180, 4.22)
    passage(end, 1)
    # The original crossing's decal mesh reaches into both adjoining rooms.
    # Place the clusters on the actual receiving deck, clear of its joints.
    job.config['deck_hits'] = [
        [-8.47, 3.55], [-7.23, .14], [-7.23, 3.00], [-4.99, 2.39], [-6.01, 1.42],
    ]
    wall(end, 1, damage={(0, -1): 'Salvo', (0, 1): 'Spall'})
    wall(end, 1, True)
    job.write(path)


def climb(survey, path):
    cuts = [
        'object' + str(i)
        for i in (37, 51, 22, 46, 43, 216, 88, 327, '02', 41, 31, 1886, 1860, 78, 144, 160, 214, 5022)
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
    job.config['light_falloff'] = [x, y, u, v, .33]
    # Cool return from the last lit span before the failed lamps. The
    # moving crew pick up a little light from below the overhead shadow.
    job.config['bounce'] = [[-.05, -5.6, .46, 3.65, .19, .215, .24]]
    passage(ramp, 4)
    # The dim run in object144 falls across the central two bays.
    # Lose the reflected light here but retain the pale standby lamps.
    for at, across in ((.19, 2.6), (.378, -2.6)):
        x, y, z, _ = ramp.at(ramp.length*at)
        job.config['light_pockets'].append([x+across, y, z, 7., 6., 4., .055, .06])
    job.config['light_pockets'] += [
        [-.05, -3.1, .38, 7., 6.6, 4., .08, .1],
        [-.05, -3.52, -.87, 5.9, 4.2, 2.8, .36, .04],
        # Bring the uphill landing back into the working circuit. Spread
        # this over the door surround and both illuminated side walls.
        [-.05, 6.86, 1.1, 10.6, 8.25, 6.2, 3.45, .17],
        [-.05, 2.27, -.47, 4.35, 4.45, 2.5, 2.10, .16],
    ]
    wall(ramp, 4, standby=(0,))
    wall(ramp, 4, True, standby=(1,))
    ramp.place('Pads', ramp.length, True)
    # The hatch is vertical even though the surrounding liners follow the grade.
    job.put('PassageBulkhead', -0.05, 9.87, -90, z=1.234)
    job.clearance['shutter'] = shutter_slot(-.05, 10.291, 1.234)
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
    ] + ['patch_floor09', 'plane21', 'object2338', 'object83', 'plain']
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
    )
    job.clearance.update(
        trunk=[[-0.89, -14.23, -1.22], [1.66, 5.14, 1.17]],
        aisle=[[-4.59, -1.11, -1.22], [5.36, 1.42, 1.17]],
        blast_camera=[[-3.02, -7.95, -1.02], [-2.54, -7.44, 1.16]],
        drum=[[-2.05, -9.83, -1.15], [-1.34, -9.11, -0.30]],
    )
    tracks(job, 0.384, -14.575, 0, 0.333, jammed=True)
    job.clearance['shutter'] = shutter_slot(.384, -14.575)
    stem = Run(job, 0.384, -14.25, 90, 9.41)
    passage(stem, 2)
    wall(stem, 2)
    # Ease the shell behind the charge for the low blast camera, keeping the curb level.
    wall(stem, 2, True, damage={(0, 1): 'Ding'}, step_down=((1, -1),))
    # Object 5046. Leave the central shadow and the lane by the drum quiet.
    job.config['deck_hits'] = [
        [-.04, -1.46], [-.04, 1.4], [1.83, -12.47], [-1.03, -12.47],
        [-1.73, -6.84], [1.83, -5.46], [-1.03, -5.46], [-.42, -2.96],
        [.55, -4.24], [-2.39, -.57], [-3.67, .65],
    ]
    # The failed shutter is only 325 mm behind this wall. Reserve 130 mm
    # for the leaf and 12 mm of clearance, shortening only the return depth.
    stem.place('Bulkhead', 0, scale=(.325 - .130 - .012) / .273)
    stem.place('ShortPads', 0)
    # Only the socket belongs to the static deck. The drum has its own death animation.
    anchor = [-1.6949, -9.4669, -1.1546]
    job.put('DrumSocket', *anchor[:2])
    job.fixtures.append(dict(model='plc_plstccrt', template='end_explosion', anchor=anchor))
    # A single four-way run owns the ceiling up to all four passage joints.
    job.put('CrossCeiling', 0.384, 0.15)
    # Cool return from the curved perimeter strips into the recessed lines.
    # Confine it to the ceiling and fade it before the neighbouring modules.
    job.config['light_pockets'] += [
        [0.384 + dx*1.84, 0.15 + dy*1.84, 2.06, 3.12, 3.12, .72, 3.8, .67]
        for dx in (-1, 1) for dy in (-1, 1)
    ]
    # The covered centre loses the direct wash. Blend back to the straight
    # bays at the side joints where the light bake stops at the room cuts.
    job.config['light_pockets'] += [
        [.384, .15, -1.27, 1.83, 1.7, 1.36, 1.73, .28],
        [.384, -8.7, -1.27, 3.25, 5.2, 1.2, .54, .22],
        [-4.59, .15, -1.27, 1.56, 5.2, .84, 1.51, .1],
        [5.36, .15, -1.27, 1.56, 5.2, .84, 1.55, .08],
    ]
    # Reflected light from the paired strips reaches the underside of
    # each shoulder. Fade before the neighbouring straight bays.
    job.config['light_pockets'] += [
        [.384 + sx*3.82, .15 + sy*3.82, 1.48, 2.15, 2.15, 1.22, 2.65, .24]
        for sx in (-1, 1) for sy in (-1, 1)
    ]
    # Leave a soft return in the middle under the ring, visible between
    # the two groups of pits. Keep the floor shadow off the wall liners.
    job.config['light_pockets'] += [
        [.384 + dx, .15 + dy, -1.27, rx, ry, 1.38, level, .24]
        for sign in (-1, 1)
        for dx, dy, rx, ry, level in (
            (sign*2.27, 0, 2.04, 1.82, .18),
            (0, sign*1.92, 1.83, 2.52, .23),
            (sign*1.22, 1.17, 1.79, 1.68, .26),
            (sign*1.22, -1.17, 1.79, 1.68, .26),
        )
    ]
    job.config['air_pockets'] = [
        [-2.65, -11.35, 1.15, 1.82, 2.6, .96, .88],
        [-1.03, -10.28, 1.59, 2.9, 3.62, .51, .48],
    ]
    job.put('CrossDeck', 0.384, 0.15)
    job.config['deck_paths'] += [
        [-4.591, .15, 5.359, .15, -1.267],
        [.384, -4.84, .384, 5.14, -1.267],
    ]
    job.put('CrossHull', 0.384, 0.15)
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
            197,
            198,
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
        deck=[[-0.68, -4.5, -1.22], [1.71, 10.83, 1.17]],
    )
    entry = Run(job, 10.21, -8.25, 180, 4.23)
    passage(entry, 1)
    job.config['deck_hits'] = [[8.85, -10.02], [9.55, -8.97], [9.86, -6.47]]
    for reverse in (False, True):
        wall(entry, 1, reverse)
    corner = Run.quarter(job, 5.98, -8.25, 180, -TURN_RADIUS)
    corner.protect_curve('gallery', half_width=1.72)
    passage(corner, 2)
    # Stop the outer liner at the first glazing return. Its outside edge
    # sweeps a larger radius than the centreline of the curved deck.
    first = -3.264
    trim = (-2.78 - first) * abs(corner.radius) / (abs(corner.radius) + 4.88)
    curved_wall(corner, trim=trim)
    gallery = Run(job, 0.51, -2.78, 90, 13.63)
    tracks(job, 0.512, 11.271, 0.429, 0, jammed=True)
    job.clearance['shutter'] = shutter_slot(.512, 11.271)
    passage(gallery, 3)
    job.config['light_pockets'] += [
        [-.65, -8.41, -1.27, 5.4, 5.6, 1.55, .26, .28],
        [.51, 3.87, -1.27, 3.62, 7.9, 1.27, .70, .37],
        [-3.72, 3.87, .9, 3.31, 8.9, 2.45, .82, .45],
        [.51, 10.76, -1.27, 4.3, 4.65, 1.41, .24, .06],
    ]
    job.config['air_pockets'] = [
        [.57, 8.70, 1.47, 3.4, 2., .6, .68],
    ]
    wall(gallery, 3)
    # Surveyed win_side01 starts inside the turn. Keep its unscaled bays
    # independent of the shortened deck and protect each view to the glass.
    windows = Run(job, 0.51, first, 90, 3 * PITCH)
    windows.row('Ports', 3, True)
    wall(windows, 3, True, windows=True)
    for i in range(3):
        at = (i + .5) * PITCH
        y = first + at
        # The central lamp and outer glazing bars have separate stations.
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
    gallery.place('Bulkhead', gallery.length, True)
    gallery.place('Pads', gallery.length, True)
    job.write(path)


RECIPES = {'10': bend, '05a': crossing, '06b': climb, '09': viewports}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('room', choices=RECIPES)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    RECIPES[args.room](args.survey, args.out)
