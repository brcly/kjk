"""The grates beside the decks of the Endar Spire.

They follow the pattern of the original (the lowest row of `lhr_trim03`). Every 0.6 m, two dark slots come first, and then a
pale plate with two raised fields. Thin pipes run along the corridor under the slots. The frame is that of corridor.py. X runs
along the corridor and Y is the distance from its middle. Lengths are metres.
"""
import numpy as np

import trims

PLATE, PIPE, DEEP = 'h3_grate', 'h2_alloy', 'h2_iron'
PERIOD = .60
IN, OUT = 2.204, 2.486               # The two long edges, as distances from the middle.
TOP = -1.276
SOLID = [(.1875, .2375), (.4250, 1.0)]          # The parts of one period that are closed, as shares of it. The rest are the slots.
RAISED = [(.545, .755), (.800, .970)]           # The raised fields on the wide plate.
PIPES = [(2.224, .010), (2.254, .014), (2.292, .009), (2.319, .011), (2.352, .015), (2.389, .009), (2.415, .012), (2.446, .010), (2.469, .008)]
UP = (2, 1)


def strip(a, b, scale=1.0, floor=False):
    """The grate between two places, at positive Y. On a bend, X counts metres on the middle line, and `scale` tells how many of them make one metre on the grate."""
    count = max(1, round((b - a) / scale / PERIOD))
    long, out = (b - a) / count, []
    for x in a + np.arange(count) * long:
        out += [trims.block(PLATE, (x + s * long, IN, TOP - .045), (x + e * long, OUT, TOP), UP, .003) for s, e in SOLID]
        out += [trims.block(PLATE, (x + s * long, IN + .020, TOP - .001), (x + e * long, OUT - .020, TOP + .0045), UP, .004) for s, e in RAISED]
        # The pipes end under the plates, so that no face lies hidden along the whole corridor.
        for s, e in ((-.03, .215), (.21, .455)):
            out += [trims.block(PIPE, (x + s * long, d - r, -1.343), (x + e * long, d + r, -1.343 + 1.7 * r), UP, .7 * r) for d, r in PIPES]
    if floor:
        out.append(trims.block(DEEP, (a, 2.142, -1.378), (b, 2.62, -1.345), UP, .003))
    return [part | dict(new=True) for part in out]


def on_side(part, side):
    """A part of `strip` on one side of the corridor."""
    return part if side > 0 else part | dict(positions=part['positions'] * [1, -1, 1], normals=part['normals'] * [1, -1, 1], indices=part['indices'][:, ::-1])
