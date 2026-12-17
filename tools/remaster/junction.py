"""Layout of the long junction after the crew passage, using the same bay kit."""

import argparse
from pathlib import Path

from room_job import Job
from runs import Run, tracks

# Preserve floor scars, the droids, gameplay objects, collision, triggers and FX.
CUT = """
object2753 object2761 object2754 object2767 object2734 object2739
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
        beacon=dict(center=[0.016, 2.79, 1.469], range=5.4, color=[1.21, 0.15, 0.026], seconds=2.85),
    )
    put = job.put
    tracks(job, -5.758, -12.517, 0.423, 0.524, yaw=0)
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
            put('Passage' + asset, x, y, yaw, step / pitch)

    # The last lighting circuit at each blind end is out. Keep the
    # inspection tracks and overhead stays continuous through the change.
    Run(job, 0.016, -27.52, 90, 44.68).branch_deck(30.31, 4.98)
    row('Blackout', -27.52, -18.584, 2)
    row('Keel', -18.584, 17.16, 8)
    row('Deck', 5.056, 14.39, 2, 0, axis=2.79)
    row('Keel', 5.056, 9.723, 1, 0, axis=2.79)
    row('Blackout', 9.723, 14.39, 1, 0, axis=2.79)
    # Keep the frame on its panel joint and behind the first casualty.
    joint = -21.09
    for yaw in (-90, 90):
        row('Cold', -27.52, joint, 3, yaw, 2.354)
    row('Half', joint, -15.49, 2, -90, 2.354)
    row('Half', -9.54, 0.14, 4, -90, 2.354)
    row('Board', 0.14, 5.03, 1, -90)
    row('Half', 5.03, 17.16, 5, -90, 2.354)
    row('Half', joint, -15.84, 2, 90, 2.354)
    row('Half', -15.84, -13.62, 1, 90, 2.354)
    for piece in ('Steam', 'Split'):
        row(piece, -13.62, -9.18, 1)
    row('Half', -9.18, -2.19, 3, 90, 2.354)
    row('Half', 7.77, 17.16, 4, 90, 2.354)
    for y in [-24.92, joint, -15.84, -9.18, -4.69, 0.14, 5.03, 9.86, 14.79]:
        put('PassageFrame', 0.016, y, -90)
    for y in [-24.92, joint, -15.84, -9.18, -4.69, 9.86, 14.79]:
        put('PassageFrame', 0.016, y, 90)
    for yaw in (0, 180):
        row('Wall' if yaw else 'Breach', 5.056, 9.723, 1, yaw, axis=2.79)
        row('Cold', 9.723, 14.39, 2, yaw, 2.354, axis=2.79)
        put('PassageFrame', 9.723, 2.79, yaw)
    put('ConduitShoe', 8.48607, 0.33205, z=-1.15464)
    put('Turn', 5.056, -2.19)
    put('Turn', 5.056, 7.77, 90)
    put('Landing', 3.611, 2.79)
    put('Throat', -5.366, -12.515, -90)
    # Reverse face of the forward crew hatch. Land the light ring on the
    # vestibule's jambs, clear of the original sliding wings.
    put('PassageSeal', -5.24, -12.515)
    put('PassageSignal', 0.016, 2.79, 90)
    put('Rupture', 0.016, -27.51)
    put('ServiceCase', 1.975, -18.17, 43)
    put('Shutters', 14.38, 2.79, 90)
    put('PassageSill', 0.016, 17.16, -90)
    put('PassageSeal', 0.016, 17.16, -90)
    job.write(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    author(args.survey, args.out)
