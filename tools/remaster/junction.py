"""Layout of the long junction after the crew passage, using the same bay kit."""

import argparse
from pathlib import Path

from room_job import Job
from runs import Run, tracks

# Preserve floor scars, the droids, gameplay objects, collision, triggers and FX.
# Object33 wraps both sides of the entry. Leaving it behind the new return
# puts strips of the old white liner through the burgundy roll at each rib.
CUT = """
object33 object2753 object2761 object2754 object2767 object2734 object2739
object14 object28 object2603 object270 object3028 object74
object3207 object3199 object3038 object3030 object2842 object2834 object2812
object2785 object2758 object2751 mesh346 object2738 object2793 mesh354 object2727
object2693 object2664 mesh351 object2631 patch_floor14 mesh327 object30 object36
object26 object2715 object3031 object103 object99 object2611 object2835 object2712
object2688 object2615 object3196 object107 object260 object91 object2723 object96
object5027 object2749 object2607 object75 object38 object111 box108
""".split()


def author(survey, path):
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_03a',
        'h3',
        CUT,
        [-6.26, -27.92, -1.72],
        [14.85, 18.1, 2.62],
        [[0.016, 2.79, 0.14], [-4.86, -27.49, -1.27], [4.92, 17.15, 2.16]],
        [0.676, 0.63],
    )
    put = job.put
    # The south and east ends have lost their main lighting circuits.
    # Preserve the small reserve lamps and let spill fade past the last rib.
    job.config['light_pockets'] = [
        [.016, -26., .12, 22., 14., 13., .012, .89],
        [.016, -23., .12, 32., 9., 15., .018, .74],
        [13.55, 2.79, .12, 10.2, 22., 13., .019, .89],
        [11.4, 2.79, .12, 7., 32., 15., .018, .74],
    ]
    tracks(job, -5.758, -12.517, 0.423, 0.344, yaw=0)
    tracks(job, 0.016, 17.5838, 0.431, 0.485)
    # The entry hatch belongs to 02a. These are closed-model origins in
    # room space. Leave both animated status lenses with the engine.
    job.fixtures.extend([
        dict(model='dor_lhr01', template='end_door05', anchor=[0.0164, 17.5838, -1.31576]),
        dict(model='plc_pwrcond', template='plc_pwrcond', anchor=[8.13198, 5.13444, -1.275]),
        dict(model='plc_pwrcond', template='plc_pwrcond', anchor=[8.48607, 0.33205, -1.15464]),
    ])
    job.clearance.update(
        fallen=[[-2.66, -20.52, -1.24], [-1.96, -19.59, -0.96]],
        trunk=[[-1.28, -23.15, -1.224], [1.31, 17.96, 1.17]],
        side_hatch=[[-6.13, -13.66, -1.224], [-1.25, -11.37, 1.16]],
        # Sweep both side views between the stock face and the first rib.
        side_camera=[[-5.365, -15.425, -.95], [-5.01, -9.605, 1.16]],
        # Looking either way down the long run from the throat.
        junction_view=[[-4.18, -16.02, -.10], [-3.05, -9.01, .48]],
        turn=[[1.28, 1.57, -1.224], [11.55, 3.99, 1.16]],
        exit_hatch=[[-1.46, 17.06, -1.213], [1.49, 17.26, 1.41]],
        north_feed=[[7.45, 4.98, -1.224], [8.82, 5.32, -0.475]],
        raised_feed=[[7.80, 0.15, -1.139], [9.17, 0.49, -0.35]],
        droid=[[7.1, 2.14, -1.224], [8.46, 3.52, 0.97]],
    )

    def row(asset, lo, hi, count, yaw=90, pitch=4.708, axis=0.016):
        step = (hi - lo) / count
        for i in range(count):
            at = lo + (i + 0.5) * step
            x, y = (axis, at) if yaw in (-90, 90) else (at, axis)
            part = {
                'Half': 'JunctionPair', 'Cold': 'JunctionCold', 'Keel': 'JunctionRun',
                'Blackout': 'JunctionOut', 'Break': 'JunctionBreak', 'Tear': 'JunctionTear',
            }.get(asset, 'Passage' + asset)
            put(part, x, y, yaw, step / pitch)

    # The last lighting circuit at each blind end is out. Keep the
    # inspection tracks and overhead stays continuous through the change.
    Run(job, 0.016, -27.52, 90, 44.68).branch_deck(30.31, 4.98)
    row('Blackout', -27.52, -18.584, 2)
    row('Keel', -18.584, -2.19, 4)
    put('JunctionFork', 0.016, 2.79)
    row('Keel', 7.77, 17.16, 2)
    row('Deck', 5.056, 14.39, 2, 0, axis=2.79)
    row('Keel', 5.056, 9.723, 1, 0, axis=2.79)
    row('Blackout', 9.723, 14.39, 1, 0, axis=2.79)
    # Keep the frame on its panel joint and behind the first casualty.
    joint = -21.09
    for yaw in (-90, 90):
        row('Cold', -27.52, -24.92, 1, yaw, 2.354)
        row('Tear' if yaw < 0 else 'Break', -24.92, -22.84, 1, yaw, 2.354)
        row('Cold', -22.84, joint, 1, yaw, 2.354)
    row('Half', joint, -15.49, 2, -90, 2.354)
    row('Half', -9.54, 0.14, 4, -90, 2.354)
    row('Board', 0.14, 5.03, 1, -90)
    row('Half', 5.03, 17.16, 5, -90, 2.354)
    row('Half', joint, -15.84, 2, 90, 2.354)
    # The original has an uninterrupted liner opposite the entry hatch.
    row('Half', -15.84, -9.18, 3, 90, 2.354)
    row('Half', -9.18, -2.19, 3, 90, 2.354)
    row('Half', 7.77, 17.16, 4, 90, 2.354)
    for y in [-24.92, joint, -15.84, -9.18, -4.69, 0.14, 5.03, 9.86, 14.79]:
        put('JunctionDark' if y < joint else 'JunctionFrame', 0.016, y, -90)
    for y in [-24.92, joint, -15.84, -9.18, -4.69, 9.86, 14.79]:
        put('JunctionDark' if y < joint else 'JunctionFrame', 0.016, y, 90)
    for yaw in (0, 180):
        row('Half', 5.056, 9.723, 2, yaw, 2.354, axis=2.79)
        row('Break' if yaw else 'Tear', 9.723, 12.18, 1, yaw, 2.354, axis=2.79)
        row('Cold', 12.18, 14.39, 1, yaw, 2.354, axis=2.79)
        put('JunctionFrame', 9.723, 2.79, yaw)
    put('ConduitShoe', 8.48607, 0.33205, z=-1.15464)
    put('Turn', 5.056, -2.19)
    put('Turn', 5.056, 7.77, 90)
    put('Throat', -5.366, -12.515, -90)
    put('Rupture', 0.016, -27.51)
    put('ServiceCase', 1.975, -18.17, 43)
    put('Shutters', 14.38, 2.79, 90)
    put('PassageJunctionSeal', 0.016, 17.16, -90)
    job.write(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    author(args.survey, args.out)
