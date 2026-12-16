"""Layout of the long junction after the crew passage, using the same bay kit."""

import argparse
from pathlib import Path

from room_job import Job

# Keep hatch geometry, consoles, floor scars, loose debris, collision, triggers and FX.
CUT = """
object2753 object2761 object2754 object2767 object2734 object2739
object14 object28 object2603 object270 object3028 object74
object3207 object3199 object3038 object3030 object2842 object2834 object2812
object2785 object2758 object2751 mesh346 object2738 object2793 mesh354 object2727
object2693 object2664 mesh351 object2631 patch_floor14 mesh327 object30 object36
object26 object2715 object3031 object103 object99 object2611 object2835 object2712
object2688 object2615 object3196 object107 object260 object91 object2723 object96
object75 object38 object111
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
        beacon=dict(center=[-1.26, 2.79, 1.48], range=5.4, color=[1.21, 0.15, 0.026], seconds=2.85),
    )
    put = job.put
    job.clearance.update(
        trunk=[[-1.28, -23.15, -1.224], [1.31, 17.96, 1.17]],
        side_hatch=[[-6.13, -13.66, -1.224], [-1.25, -11.37, 1.16]],
        turn=[[1.28, 1.57, -1.224], [11.55, 3.99, 1.16]],
    )

    def row(asset, lo, hi, count, yaw=90, pitch=4.708, axis=0.016):
        step = (hi - lo) / count
        for i in range(count):
            at = lo + (i + 0.5) * step
            x, y = (axis, at) if yaw in (-90, 90) else (at, axis)
            put('Passage' + asset, x, y, yaw, step / pitch)

    # Continue the central line through both intersections. Crossings
    # interrupt the liner only on the side that opens onto another run.
    for piece in ('Deck', 'Keel'):
        row(piece, -27.52, 17.16, 10)
        row(piece, 5.056, 14.39, 2, 0, axis=2.79)
    for lo, hi, n in [(-27.52, -15.49, 5), (-9.54, 17.16, 11)]:
        row('Half', lo, hi, n, -90, 2.354)
    for lo, hi, n in [(-27.52, -2.19, 11), (7.77, 17.16, 4)]:
        row('Half', lo, hi, n, 90, 2.354)
    for y in [-24.92, -20.32, -15.84, -9.18, -4.69, 0.14, 5.03, 9.86, 14.79]:
        put('PassageFrame', 0.016, y, -90)
    for y in [-24.92, -20.32, -15.84, -9.18, -4.69, 9.86, 14.79]:
        put('PassageFrame', 0.016, y, 90)
    for yaw in (0, 180):
        row('Wall', 5.056, 14.39, 2, yaw, axis=2.79)
        for x in (7.389, 12.06):
            put('PassageFrame', x, 2.79, yaw)
    put('Turn', 5.056, -2.19)
    put('Turn', 5.056, 7.77, 90)
    put('Landing', 3.611, 2.79)
    put('Throat', -5.366, -12.515, -90)
    put('PassageSignal', 0.016, 2.79, 90)
    put('Scuttle', 0.016, -27.51)
    put('Closure', 14.38, 2.79, 90)
    put('PassageSill', 0.016, 17.16, -90)
    job.write(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    author(args.survey, args.out)
