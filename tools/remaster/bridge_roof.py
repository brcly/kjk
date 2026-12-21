"""Measured bridge overhead datums shared by the exporter and room checks."""

CHART_X = -.118
LAMPS = (-5.104, -4.467, -3.851, -1.76, -1.123, -.507)
# Visible contact with the underside, including the inclined centre rail.
SPARS = ((.239, 7.865, 3.711), (.239, 8.513, 3.968))


def bearing_curve(path):
    """Terminate a roof member at its bearings, tangent to both end segments."""
    from section_curves import fair_profile

    # The quadratic spans start and finish halfway between controls.
    # Mirror the first and last interior controls about the actual bearings.
    def mirror(edge, inner):
        return 2*edge[0]-inner[0], 2*edge[1]-inner[1]

    controls = [mirror(path[0], path[1]), *path[1:-1], mirror(path[-1], path[-2])]
    return [(x, z) for x, z, _, _ in fair_profile(controls)]


def check_headers(surfaces):
    """Probe the four returns between the shoulder shelf and ceiling on object170."""
    import numpy as np

    if 'rs_belt' not in surfaces:
        raise ValueError('Missing bridge header walls')
    faces = surfaces['rs_belt'][:, :, :3]
    # The beam returns rise above the header. Ignore outlet housings
    # that use the same finish and stop below the shelf.
    faces = faces[faces[:, :, 2].min(axis=1) > 3.68]
    # Project the actual triangles onto YZ for the sides, XZ for the ends.
    # Test at both seams and between the ribs, even behind the chart beam.
    for axis, lo, hi in ((0, -.22, 6.52), (1, -5.03, 5.52)):
        for side in (-1, 1):
            centre = (.244, 3.15)[axis]
            wall = faces[((faces[:, :, axis]-centre)*side > 2.9).all(axis=1)]
            plane = wall[:, :, [1-axis, 2]].astype(float)
            m = plane[:, 1:] - plane[:, :1]
            valid = abs(np.linalg.det(m)) > 1e-8
            inv = np.linalg.inv(m[valid])
            stations = np.linspace(lo, hi, 101)
            for z in (3.712, 3.91, 4.137):
                samples = np.column_stack((stations, np.full_like(stations, z)))
                delta = samples[:, None, :] - plane[valid, 0]
                uv = np.einsum('pij,ijk->pik', delta, inv)
                hit = (uv.min(axis=2) >= -1e-6) & (uv.sum(axis=2) <= 1.000001)
                if not hit.any(axis=1).all():
                    gap = stations[~hit.any(axis=1)][0]
                    raise ValueError(f'Open bridge header {axis}/{side} at {gap:.3f}, z={z}')


def check_chart_lights(surfaces):
    """Both groups of three must have actual glass below the original end caps."""
    if 'rs_white' not in surfaces:
        raise ValueError('Missing chart light lenses')
    x, y, z = surfaces['rs_white'].reshape(-1, 8)[:, :3].T
    for centre in LAMPS:
        r2 = (x-CHART_X)**2 + (y-centre)**2
        glass = (z > 2.794) & (z < 2.825)
        if not (glass & (r2 < .075**2)).any() or not (glass & (abs(r2-.119**2) < .0002)).any():
            raise ValueError(f'Incomplete chart optic at {centre}')
