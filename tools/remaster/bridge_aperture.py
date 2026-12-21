"""Clear dimensions of the three bridge window types, in metres."""

from itertools import pairwise
from math import atan2, cos, pi, radians, sin

from section_curves import MAX_TURN, fair_profile

WING = 6.912
BANK = 9.537
BOW = 5.714


def shoulder_controls(span):
    """Distance from the end jamb and height above the deck, sill to head."""
    if span == BOW:
        return [(0.715, 0.979), (0.412, 1.168), (0.218, 1.368), (0.083, 1.598),
                (0, 1.847), (0, 2.102), (0.083, 2.351), (0.218, 2.581),
                (0.412, 2.781), (0.664, 2.938)]
    else:
        return [(0.764, 0.979), (0.493, 1.116), (0.262, 1.314), (0.097, 1.553),
                (0, 1.817), (0, 2.089), (0.096, 2.351), (0.262, 2.592),
                (0.493, 2.790), (0.786, 2.938)]


def shoulder(span, offset=0):
    """Continuous jamb from the flat sill to the head, positive offset outboard."""
    controls = shoulder_controls(span)
    a, b = controls[0]
    c, d = controls[-1]
    curve = fair_profile([(a+.26, b), *controls, (c+.26, d)])
    return [(x+offset*nx, z+offset*nz) for x, z, nx, nz in curve]


def check_reveal(name, surfaces):
    """Check the actual exported sleeve against the aperture used by the glass."""
    span = {'CommandWing': WING, 'CommandBank': BANK, 'CommandBow': BOW}[name]
    curve = shoulder(span)
    angles = [atan2(z1-z0, x1-x0) for (x0, z0), (x1, z1) in pairwise(curve)]
    if any(abs(a-b) > MAX_TURN for a, b in pairwise([pi, *angles, 0])):
        raise ValueError(f'{name}: faceted shoulder or abrupt join to straight run')

    # Both ends of the sleeve must follow the packing to within 0.1 mm.
    vertices = surfaces['rs_pearl'].reshape(-1, 8)[:, :3]
    for depth in (.173, .4):
        plane = vertices[abs(vertices[:, 1]-depth) < .0001]
        for side in (-1, 1):
            for d, z in shoulder(span, -.016):
                x = side*(span/2-d)
                if not ((plane[:, 0]-x)**2 + (plane[:, 2]-z)**2 < .0001**2).any():
                    raise ValueError(f'{name}: sleeve diverges from seal at height {z:.3f}')


def check_arch_lights(name, surfaces):
    """Clearance alone passes an empty recess with the old lamp visible."""
    if 'rs_slat' not in surfaces:
        raise ValueError(f'{name}: missing arch diffusers')
    glass = surfaces['rs_slat'][:, :, :3]
    crown = {'CommandCheek': 4.737, 'GalleryCheek': 6.176}[name]
    for side in (-1, 1):
        # Check each tube separately, including the gap for the divider.
        y = side * glass[:, :, 1]
        tube = glass[(y > 0).all(axis=1)]
        if not len(tube) or abs(tube[:, :, 1]).min() < .010 or abs(tube[:, :, 1]).max() > .136:
            raise ValueError(f'{name}: missing or misplaced diffuser on side {side}')
        # Follow the luminous face from shoe to shoe. A flat card at the
        # back of the pocket cannot follow the arch's 60 mm return.
        centre = tube[abs(tube[:, :, 1] - side*.073) < .0001]
        rows = sorted({(z, x) for x, _, z in centre})
        if (not rows or abs(rows[0][0]-1.351) > .001 or abs(rows[-1][0]-2.314) > .001
                or any(b[0]-a[0] > .09 for a, b in pairwise(rows))
                or abs(max(x for _, x in rows)-crown) > .002
                or max(rows[0][1], rows[-1][1]) > crown-.05):
            raise ValueError(f'{name}: incomplete or flat diffuser on side {side}')


def desk_lamps(collection):
    """Measured centres and slope of each three-lens desktop opening."""
    if collection == 'WatchGallery':
        # The four faces of object397 are staggered on opposite slopes.
        # The second pair is narrower across the rake by about 3 mm.
        for x, y, span in ((-.5794, -5.8059, .7673), (-.5776, -2.4201, .7662),
                           (.357, -4.9709, .7639), (.359, -1.5862, .7656)):
            slope = atan2(.34, span)*180/pi
            length = (.34**2 + span**2)**.5
            yield (x, y, .935, -90 if x < 0 else 90, slope), .425/3, length
        return

    # Object105 also carries lights elsewhere. Only cover the desk faces.
    if collection == 'WatchWings':
        stations = ((5.854, 1.835), (5.3383, 4.3268))
        pitch, length, z, angle, slope = .111, .601, .8208, 78.31, 20.68
    elif collection == 'WatchFlight':
        stations = ((3.3346, 10.6741), (2.6582, 14.0439))
        pitch, length, z, angle, slope = .128, .564, .8128, 78.49, 20.4
    else:
        raise ValueError(collection)
    for side in (-1, 1):
        for dx, y in stations:
            yield (.2436+side*dx, y, z, -side*angle, slope), pitch, length


def check_desk_lamps(collection, surfaces):
    """Follow the three individual crowns, their rebates and the two separating gaps."""
    if 'rs_slat' not in surfaces:
        raise ValueError(f'{collection}: missing desk glass')
    points = surfaces['rs_slat'][:, :, :3].reshape(-1, 3)
    for (x, y, z, angle, slope), pitch, length in desk_lamps(collection):
        a, b = radians(angle), radians(slope)
        dx, dy, dz = (points - (x, y, z)).T
        u = dx*cos(a)+dy*sin(a)
        run = dy*cos(a)-dx*sin(a)
        v = run*cos(b)+dz*sin(b)
        depth = dz*cos(b)-run*sin(b)
        for lane in (-1, 0, 1):
            crown = abs(u-lane*pitch) < .001
            for end in (-1, 1):
                row = crown & (abs(v-end*(length/2-.012)) < .001)
                if not row.any() or abs(depth[row].max()-.014) > .001:
                    raise ValueError(f'{collection}: missing desk lens at {x}, {y}, lane {lane}')
        between = abs(abs(u)-pitch/2) < .003
        if (between & (abs(v)<length/2)).any():
            raise ValueError(f'{collection}: merged desk lenses at {x}, {y}')


def check_pilot_lights(surfaces):
    """Keep four fluted lenses in the measured openings of the two desk ends."""
    if 'rs_slat' not in surfaces:
        raise ValueError('Missing pilot lamps')
    glass = surfaces['rs_slat'][:, :, :3].reshape(-1, 3)
    # Crown samples at the clips and middle. Both pairs narrow and turn
    # towards the helm at the far clip. Heights differ across the slope.
    for side in (-1, 1):
        x = .2436+side*(glass[:, 0]-.2436)
        for y, inner, outer in (
            (16.297, (1.893, .775), (2.023, .793)),
            (16.574, (1.893, .849), (2.023, .858)),
            (16.850, (1.881, .924), (1.987, .924)),
        ):
            for u, z in (inner, outer):
                row = glass[(abs(x-u) < .003) & (abs(glass[:, 1]-y) < .002)]
                if not len(row) or abs(row[:, 2].max()-z) > .002:
                    raise ValueError(f'Pilot lamp missing or misaligned at {side}, {u}, {y}')


def watch_faces(side):
    """Local centre, yaw, pitch and full size of each retained instrument face."""
    for x, y in ((6.18, 1.902), (5.664, 4.394)):
        yield 'wing', (.2436+side*x, y, 1.055, -side*78.31, 68.1, .475, .275)
    for i, (x, y) in enumerate(((4.062, 9.879), (3.705, 11.56), (3.349, 13.24))):
        yield ('orbit', 'crest', 'plan')[i], (
            .2436+side*x, y, 1.141-i*.001, -side*78.04, 71.2, .628, .407)
    yield 'pair', (.2436+side*3.202, 11.454, .899, -side*78.5, 3.6, 1.158, .543)
    yield 'orbit' if side < 0 else 'crest', (
        .2436+side*.837, 17.036, 1.161, 0, 90, .733, .443)
