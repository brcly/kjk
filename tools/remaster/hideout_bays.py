"""Measured stations along the two sides of m02af_01a, from the entry wall."""

# Widths differ. Even the first end pier is 170 mm further along on the cot side.
STRIPS = (.7575, 3.5220, 3.6925, 6.9318, 7.1023, 10.3416, 10.5122, 13.5809)
COTS = (.7575, 3.6925, 3.8630, *STRIPS[3:])

WALL_CUTS = dict(
    mesh549=4, mesh550=8, mesh551=16, mesh552=8, mesh553=12, mesh567=4,
    mesh572=16, mesh573=4, mesh575=8, mesh576=40, mesh577=12, mesh578=4,
    box239=258, box225=258, line195=84, mesh558=20, mesh560=20,
    mesh568=16, mesh569=16, object380=2, object381=2, object382=10, object384=10,
)


def bays():
    # In each assembly +Y goes into the wall, -Y faces the room.
    for prefix, sign, stops in [('Cove', -1, STRIPS), ('Sleep', 1, COTS)]:
        for i, (a, b) in enumerate(zip(stops[::2], stops[1::2])):
            yield prefix+str(i), sign*(9.409 if i in (1, 2) else 7.409), a, b


def piers():
    for sign, stops in [(-1, STRIPS), (1, COTS)]:
        for i, a in enumerate(stops[1::2]):
            yield ('PierWeb', 'CentreWeb', 'PierWeb', 'EndWeb')[i], sign*(
                9.409 if i == 1 else 7.409), a+.08525
