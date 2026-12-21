"""Transfer station with offset hatches and two distinct cargo lanes."""

import argparse
from pathlib import Path

from room_job import Job
from runs import PITCH, shutter_slot, tracks
from transfer_layout import BAYS, CEILING, DECK, HALF_LENS, RIBS, TOE, WAIST

CUT = """
plane03 object08 object2402 object2350 object2401 mesh323 mesh312 object2361
object2403 object2353 object2356 object2364 mesh311 object2366 object2371
object2373 object2374 object2378 object2384 object2385 object2389 object2396
object2398 object2407 object2408 object2369 object2372 object2352 object2394 object2409
mesh06 object27 box107 object5018
""".split()


def fit_equipment_bays(job, x, centre, cells, frames, z=0):
    """Register the deck seams and the indicator faces to the same four bays."""
    pitch = 3.822 / 2
    occupied = set()
    for cell in cells:
        if cell not in range(8) or cell in occupied:
            raise ValueError(f'Invalid ceiling bay {cell}')
        occupied.add(cell)
        y = centre + (cell - 3.5) * pitch
        # Half the 518 mm gasket, 458 mm arch cheek and 20 mm for service.
        if any(abs(y - frame_y) < .259 + .458 + .020 for frame_y in frames):
            raise ValueError(f'Ceiling bay {cell} obscured by a transverse frame')
        job.put('WatchInstruments', x, y, z=z)
    job.reflections['passdeck'] = [1.63, .119]
    job.config['deck_datum'] = [x, centre]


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


def fit_transfer_deck(job, x, *, offset=(0, 0, 0)):
    dx, dy, dz = offset
    job.put('TransferDeck', dx, dy, z=dz)
    job.reflections['passdeck'] = [1.25, .135]
    # Centre a row of dies on the split between the first two pads.
    job.config['deck_datum'] = [x, BAYS[1] + dy + PITCH/4]
    # Two boot tracks per aisle and across the turn at either offset hatch.
    job.config['deck_paths'] = [
        [cx+dx, -7.42+dy, cx+dx, 7.18+dy, DECK+dz] for cx in (-1.93, 2.04)
    ] + [[-2.65+dx, cy+dy, 2.75+dx, cy+dy, DECK+dz] for cy in (-6.41, 5.99)]

    # In the original the end doors sit above a pool of shadow. The
    # lamps on the two drums pick out the deck between the loaded bays.
    job.config['light_pockets'] = [
        [x, -6.08, DECK, 10.6, 5.75, 2.85, .064, .50],
        [x, 5.36, DECK, 10.2, 5.72, 2.70, .09, .46],
        [x, -.88, DECK, 5.25, 7.1, 2.0, .18, .23],
        [x, -.88, .46, 10.8, 14.4, 4.0, .64, .05],
    ]
    job.config['bounce'] = []
    job.config['air_pockets'] = []
    for side in (-1, 1):
        # Keep the bright return local to the four exposed opal strips.
        cx = x + side*1.62
        job.config['light_pockets'].append([cx, -.88, DECK, 1.52, 1.66, .86, 3.78, 0])
        for y, level in ((-5.63, .46), (4.95, .58)):
            job.config['light_pockets'].append([x+side*2.14, y, DECK, 3.42, 3.53, 1.2, level, .19])
        job.config['bounce'].append([cx, -.88, -.72, 1.46, .098, .10, .102])
        for y in BAYS:
            # Feather the wall light into the recess, clear of the aisle.
            job.config['air_pockets'].append([x+side*4.85, y, .34, .79, 1.46, 1.36, .16])


    # The light centres already use the room's transverse axis x.
    if dy or dz:
        for field in ('light_pockets', 'bounce', 'air_pockets'):
            for row in job.config[field]:
                row[1] += dy
                row[2] += dz


def fit_transfers_overhead(job, *, offset=(0, 0, 0)):
    dx, dy, dz = offset
    # Each pair reads left to right looking toward the forward hatch.
    # Only the two wedges on the forward bank point back down the room.
    fittings = (
        (('Cover', 'Cover'), ('Cover', 'Panel')),
        (('Panel', 'Wedge'), ('Panel', 'Wedge')),
        (('Wedge', 'Panel'), ('Wedge', 'Cover')),
    )
    for i, rows in enumerate(CEILING):
        for (left, right, y), pair in zip(rows, fittings[i], strict=True):
            for cx, kind in zip((left, right), pair, strict=True):
                reverse = i == 2 and kind == 'Wedge'
                job.put('Transfer'+kind, cx+dx, y+dy, 180 if reverse else 0, z=dz)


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
        [.664, .61],
        light_profile='cool_shadow',
    )
    tracks(job, -1.302, 7.9827, 0.478, 0.435)
    job.clearance['shutter'] = shutter_slot(-1.302, 7.9827)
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
    fit_transfer_deck(job, x)
    for i, y in enumerate(BAYS):
        job.put('TransferAftCove' if i == 0 else 'TransferCove', x, y)
        for side in (-1, 1):
            job.put('TransferSwitches' if i else 'TransferLiner', x, y, 180 if side < 0 else 0)
            # Protect the full height on the tread, plus the approach
            # between the fixed cases. The middle port bay holds live bins.
            start = max(-7.19, y-1.56)
            a, b = sorted((x + side*2.82, x + side*(5.19 if i else 5.09)))
            if i == 1 and side < 0:
                job.clearance['above_bins'] = [[a, start, -.19], [b, y+1.56, .927]]
            elif i == 2:
                c, d = sorted((x+side*4.22, x+side*5.19))
                job.clearance[f'operator_{i}_{side}'] = [[c, start, -1.032], [d, y+1.56, .927]]
                e, f = (3.82, 5.68) if side < 0 else (3.42, 4.36)
                job.clearance[f'approach_{i}_{side}'] = [[a, e, -1.032], [b, f, .927]]
            else:
                job.clearance[f'operator_{i}_{side}'] = [[a, start, -1.032], [b, y+1.56, .927]]
            a, b = sorted((x + side*4.22, x + side*6.015))
            job.clearance[f'wall_light_{i}_{side}'] = [
                [a, max(-7.19, y-1.646), WAIST[0]+.028], [b, y+1.646, WAIST[1]-.028],
            ]
    fit_transfers_overhead(job)
    for i in range(len(CEILING)):
        # Protect the central chase and the space below the sloping ends.
        # The pair of risers still has to reach the lining in the middle bay.
        for side in (-1, 1):
            a, b = sorted((x+side*.20, x+side*1.93))
            job.clearance[f'ceiling_{i}_{side}'] = [
                [a, max(-7.18, BAYS[i]-1.65), 1.53], [b, BAYS[i]+1.65, 2.005]]
        job.clearance[f'chase_{i}'] = [
            [x-.085, BAYS[i]-.152, 2.08], [x+.085, BAYS[i]+.152, 2.532]]
    for i, y in enumerate(RIBS):
        job.put('TransferEndRib' if i == 2 else 'TransferRib', x, y)
        job.clearance[f'crown_{i}'] = [[x-1.95, y-.177, 1.58], [x+1.95, y+.177, 2.04]]
        for side in (-1, 1):
            a, b = sorted((x + side*2.67, x + side*(TOE-.026)))
            # The forward frame dies into the locker bulkhead, whose
            # handles and hatch controls project into the last panel.
            # At the two storage ribs test above the cases. The east/west
            # volumes run past them at full player height down to the deck.
            base = -1.21 if i == 2 else -.19
            job.clearance[f'frame_{i}_{side}'] = [[a, y-.84, base], [b, min(7.035, y+.84), .75]]
            a, b = sorted((x + side*4.69, x + side*5.068))
            job.clearance[f'recess_{i}_{side}'] = [
                [a, y-HALF_LENS+.04, -.184], [b, y+HALF_LENS-.04, .763],
            ]
    # Keep the slot between the illuminated drums open through the base.
    # The twin risers straddle it. No overhead screen masks the far hatch.
    job.clearance.update(
        drum_gap=[[x-1.09, -.999, -1.195], [x+1.09, -.761, -.38]],
        drum_sightline=[[x-1.05, -.994, -.19], [x+1.05, -.766, 1.775]],
        post_left=[[x-.91, -1.492, -.192], [x-.113, -.271, 1.78]],
        post_right=[[x+.113, -1.492, -.192], [x+.91, -.271, 1.78]],
    )
    job.put('TransferTable', x, -0.88)
    # Keep the reader below the raised spine and reserve the opposite
    # work surface for cargo. Leave the room's end-to-end view open.
    job.clearance['reader_height'] = [[x+.38, -3.96, -.32], [x+.99, -2.58, .26]]
    job.clearance['clear_aft'] = [[x-.97, -4.78, -.46], [x-.40, -1.90, .26]]
    job.clearance['clear_forward'] = [[x-.97, .14, -.46], [x-.40, 3.02, .26]]
    job.put('WatchEnd', x, -7.74)
    job.put('WatchEnd', x, 7.56, 180)
    # Align the enamel with the locker wall, ahead of its dark backing.
    job.put('PassageTransferSeal', 1.415, -7.625, 90)
    job.put('PassageTransferSeal', -1.302, 7.445, -90)
    # Each group of fixed cases replaces part of the same two room meshes.
    for y in (-2.422, -1.382, 3.609):
        job.put('VentCase', -3.62, y, -90, z=-1.267)
    for y in (2.712, 3.218):
        job.put('VentCase', 3.725, y, 90, z=-1.267)
    # The outboard edge of the last case must miss the soldier's boot.
    job.put('VentCase', 3.405, 4.563, 90, z=-1.267)
    # The grating already supports the raised row. Leave the tread clear
    # of a second platform occupying the same space.
    job.clearance['locker_use'] = [[2.92, 1.31, -1.22], [3.36, 2.51, .75]]
    job.clearance['trunk_use'] = [[-3.15, -3.65, -1.22], [-2.79, -2.86, .75]]
    # 03a owns the aft door. Keep the new cargo registered to each live
    # instance, including the usable trunk that shares a model with two props.
    for model, template, anchor in [
        ('dor_lhr01', 'end_door012_2', [-1.302, 7.9827, -1.31576]),
        ('plc_footlker', 'footlker003', [3.70618, 1.90836, -1.275]),
        ('plc_metalbox', 'metalbox001', [-3.57513, -3.24335, -1.275]),
        ('plc_metalbox', 'plc_metalbox', [-4.83030, -0.67514, -1.09502]),
        ('plc_metalbox', 'plc_metalbox', [-4.04734, -0.46573, -1.275]),
        ('load_drum', 'plc_plstccrt', [-3.60666, -1.91859, -1.2665]),
        ('load_drum', 'plc_plstccrt', [-4.64582, -2.19062, -1.105]),
        ('load_drum', 'plc_plstccrt', [-4.47739, -1.44203, -1.105]),
        ('load_drum', 'plc_plstccrt', [-4.47739, 0.20487, -1.105]),
    ]:
        fixture = dict(model=model, template=template, anchor=anchor)
        if model != 'dor_lhr01':
            fixture['probe_lit'] = True
        job.fixtures.append(fixture)
    job.write(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    author(args.survey, args.out)
