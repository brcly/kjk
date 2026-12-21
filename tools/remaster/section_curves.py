"""Sample a pressed profile once for all its parallel skins. Units are metres."""

from itertools import pairwise
from math import ceil, hypot, radians, sqrt

MAX_TURN = radians(3)


def fair_profile(controls, *, tolerance=.00035, turn=MAX_TURN):
    """Tangent-continuous quadratic spans through consecutive edge midpoints.

    Use fitted_profile to retain end positions, or supply external tangent
    handles for a smooth join to a straight run. Returns x, z and left normal.
    Offsetting these samples keeps every swept ring on the same stations.
    """
    if len(controls) < 3 or tolerance <= 0 or turn <= 0:
        raise ValueError('Expected three or more controls and positive limits')
    result = []
    for i, ((a, b), (x, z), (c, d)) in enumerate(zip(controls, controls[1:], controls[2:])):
        # Derivative v(t) = v0 + t*dv. Maximum angular speed occurs at
        # minimum |v|. Linear interpolation error is bounded by |dv|/8n².
        u, v = x-a, z-b
        du, dv = c-x-u, d-z-v
        acc = hypot(du, dv)
        t = min(1, max(0, -(u*du + v*dv)/acc**2)) if acc else 0
        speed = hypot(u+t*du, v+t*dv)
        if speed < 1e-9:
            raise ValueError('Coincident or reversing profile controls')
        rate = abs(u*dv-v*du)/speed**2
        steps = max(1, ceil(rate/turn), ceil(sqrt(acc/(8*tolerance))))
        for j in range(int(i != 0), steps+1):
            t = j/steps
            vx, vz = u+t*du, v+t*dv
            length = hypot(vx, vz)
            result.append(((a+x+t*(u+vx))/2, (b+z+t*(v+vz))/2, -vz/length, vx/length))
    return result


def fitted_profile(points):
    """Keep the measured end points and continue the first and last tangents."""
    def extend(a, b):
        return 2*a[0]-b[0], 2*a[1]-b[1]

    controls = [extend(points[0], points[1]), *points, extend(points[-1], points[-2])]
    return [(x, z) for x, z, _, _ in fair_profile(controls)]


def height_band(profile, low, high):
    """Trim an increasing (x, height) profile exactly at two seam heights."""
    def at(z):
        for (x, a), (y, b) in pairwise(profile):
            if a <= z <= b:
                return x + (y-x)*(z-a)/(b-a), z
        raise ValueError('Seam outside profile')

    return [at(low), *((x, z) for x, z in profile if low < z < high), at(high)]
