"""Complete fitted bridge interior, measured from the glazing and live screen planes.

The chart lobby, crossed consoles, sunken helm and tapered wheelhouse have
different sections. Only the chart projectors and live glass belong to the game.
All dimensions are metres. The origin is the centreline at deck level.
"""

from itertools import pairwise
from math import cos, pi, sin

from blender_diffuser import fit_lens, ramp_light
from blender_headwall import Section
from blender_passage import outline
from mathutils import Matrix
from runs import CHART_DROPS


def face(parent, name, point, yaw=0, rake=0):
    s = Section(parent, name, point)
    s.frame @= Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(rake, 4, 'X')
    return s


def vent(s, x, y, z, w, h):
    s.profile('Seat', 'iron', outline(w, h, 0.043, x, z), y - 0.034, y + 0.012, 0.004)
    s.profile('Opening', 'seal', outline(w - 0.051, h - 0.05, 0.027, x, z), y + 0.004, y + 0.021, 0.005)
    for j in range(4):
        s.box('Baffle', 'grate', x, y + 0.032, z + (j - 1.5) * (h - 0.08) / 4, w - 0.102, 0.043, 0.022, 0.004)


def cabinet(s, x, y, z, w, h, skin):
    """Rolled edges, recessed fingertip pull and two hinge shoes."""
    s.profile('Weather seal', 'seal', outline(w, h, 0.069, x, z), y - 0.033, y + 0.009, 0.006)
    s.profile('Drawer', skin, outline(w - 0.039, h - 0.037, 0.058, x, z), y + 0.003, y + 0.043, 0.009)
    grip = min(0.24, w * 0.51)
    s.profile('Recess', 'iron', outline(grip, 0.078, 0.023, x, z + h * 0.219), y + 0.039, y + 0.062, 0.005)
    s.box('Lift', 'rim', x, y + 0.069, z + h * 0.219 + 0.009, grip - 0.047, 0.036, 0.029, 0.005)
    for i in (-1, 1):
        s.box('Hinge', 'alloy', x + i * w * 0.292, y + 0.037, z - h * 0.396, 0.078, 0.036, 0.042, 0.004)


def chart_partition(parent):
    """The chart desk continues aft as the divider between the two hatch lanes."""
    # The island axis is offset 354 mm to port of the wheelhouse centre.
    s = Section(parent, 'Chart divider', (-0.354, 0, 0))
    b = s.box
    b('Web', 'iron', 0, -8.928, 1.684, 0.888, 3.51, 3.414, 0.028)
    b('Floor trunk', 'frame', 0, -8.924, 0.334, 1.238, 3.504, 0.682, 0.037)
    b('Foot rail', 'iron', 0, -8.934, 0.095, 1.32, 3.48, 0.19, 0.019)
    b('Crown', 'arch', 0, -8.916, 3.285, 1.236, 3.535, 0.456, 0.03)
    # Concave edge follows the end cheeks of the original double console.
    edge = [(-7.14, 0.58), (-7.14, 0.957), (-7.32, 1.335), (-7.417, 1.71),
            (-7.438, 2.071), (-7.352, 2.512), (-7.14, 3.027), (-7.14, 3.36)]
    for side in (-1, 1):
        wall = face(parent, 'Chart recess', (-0.354, -8.808, 0), -side * pi / 2)
        w = wall.box
        w('Liner', 'pearl', 0, 0.447, 1.864, 2.976, 0.093, 2.447, 0.025)
        w('Shoulder', 'belt', 1.632 * side, 0.501, 1.788, 0.399, 0.25, 3.198, 0.019)
        w('Lamp well', 'seal', 1.311 * side, 0.499, 1.868, 0.372, 0.123, 2.456, 0.018)
        for i in range(4):
            z = 0.99 + i * 0.585
            w('Socket', 'alloy', 1.31 * side, 0.564, z, 0.306, 0.044, 0.578, 0.009)
            w('Diffuser', 'guide', 1.31 * side, 0.594, z, 0.225, 0.042, 0.531, 0.015)
        for z in (0.697, 3.035):
            w('Glazing rail', 'rim', 0, 0.558, z, 2.978, 0.184, 0.058, 0.009)
        for z in (2.008, 2.591):
            w('Recess', 'iron', -0.311 * side, 0.496, z, 1.943, 0.025, 0.555, 0.008)
            w('Panel', 'frame', -0.311 * side, 0.519, z, 1.89, 0.034, 0.51, 0.009)
        vent(wall, -0.08, 0.496, 1.056, 1.972, 0.255)
        a, c = sorted((side * 0.431, side * 0.658))
        s.profile('Curved stile', 'arch', edge + [(-7.74, 3.36), (-7.74, 0.58)], a, c, 0.022, across=True)
        a, c = sorted((side * 0.647, side * 0.69))
        s.profile('Stile edge', 'alloy', edge + [(y - 0.059, z) for y, z in reversed(edge)],
                  a, c, 0.008, across=True)


def after_bays(parent):
    """Enclose both hatches and the two original free-standing projection planes."""
    s = Section(parent, 'Chart bulkhead')
    b = s.box
    b('Transom', 'iron', 0, -10.805, 3.182, 20.64, 0.294, 1.23, 0.013)
    b('Centre pier', 'belt', 0, -10.803, 1.361, 5.373, 0.302, 2.846, 0.009)
    b('Transverse deck', 'belt', 0, -1.037, -0.069, 20.442, 1.256, 0.129, 0.007)
    b('Overhead joint', 'iron', 0, -1.021, 3.472, 20.419, 1.526, 0.673, 0.018)
    chart_partition(parent)
    for side in (-1, 1):
        x = side * 5.187
        b('Outer return', 'iron', side * 9.004, -10.812, 1.461, 2.688, 0.324, 3.152, 0.014)
        # The fixed seal follows a circular arc around the two leaf pivots.
        for hand in (-1, 1):
            curve = [
                (x + hand * (1.045 + 1.43 * cos(a)), 1.363 + 1.43 * sin(a))
                for a in (-1.291 + 2.30 * i / 24 for i in range(25))
            ]
            s.profile(
                'Arch return',
                'belt',
                curve + [(x + hand * 2.679, 2.694), (x + hand * 2.679, -0.036)],
                -11.04,
                -10.664,
                0.005,
            )
        b('Sill', 'alloy', x, -10.901, -0.039, 4.068, 0.594, 0.085, 0.007)
        b('Hatch lintel', 'ruby', x, -10.548, 2.864, 5.412, 0.329, 0.45, 0.023)
        b('Hood', 'iron', x, -10.321, 2.786, 3.827, 0.316, 0.188, 0.028)
        for j in (-1, 0, 1):
            lens = b('Sill wash', 'lens', x + j * 1.158, -10.292, 2.686, 1.083, 0.167, 0.044, 0.008)
            fit_lens(lens, 0, 1)
        for hand in (-1, 1):
            u = x + hand * 2.835
            b('Jamb', 'arch', u, -10.561, 1.39, 0.369, 0.242, 2.765, 0.026)
            b('Plate', 'kick', u, -10.396, 1.438, 0.249, 0.129, 1.605, 0.019)
            b('Signal', 'seal', u, -10.325, 1.506, 0.157, 0.054, 0.769, 0.014)
            b('Ready', 'read', u, -10.291, 1.604, 0.089, 0.032, 0.378, 0.006)
            for j in range(4):
                b('Slot', 'alloy', u, -10.289, 1.19 + j * 0.057, 0.119, 0.041, 0.023, 0.003)
        for j in range(4):
            cabinet(s, side * 1.394 - 0.177, -10.628, 0.433 + j * 0.662,
                    1.505 if side > 0 else 1.085, 0.616, 'locker' if j else 'belt')
        # Side alcoves behind each projected chart. A rib seals the end
        # of the wider compartment where it necks down into the wheelhouse.
        b('Side shell', 'belt', side * 10.124, -6.065, 1.772, 0.326, 9.734, 3.929, 0.025)
        b('Shoulder', 'iron', side * 8.461, -1.393, 1.808, 3.813, 0.559, 3.969, 0.033)
        f = face(parent, 'Chart machinery', (side * 9.975, -6.165, 0), side * pi / 2)
        for j in range(5):
            u = (j - 2) * 1.733
            f.box('Wall', 'plate', u, 0.064, 1.662, 1.705, 0.176, 3.339, 0.024)
            f.box('Stripe', 'arch', u, 0.167, 2.477, 1.68, 0.064, 0.388, 0.012)
            vent(f, u, 0.182, 2.923, 1.497, 0.315)
            for k in (-1, 1):
                cabinet(f, u + k * 0.389, 0.161, 0.622, 0.728, 0.879, 'kick')
            f.box('Side light', 'white', u, 0.195, 1.311, 1.278, 0.057, 0.058, 0.009)
        # The projector shines down from the header. Both hatch lanes have
        # fallen crew across the ends of the projection at deck height.
        b('Emitter return', 'frame', side * 7.276, -6.476, 3.225, 0.671, 6.872, 0.208, 0.024)
        b('Emitter slot', 'band', side * 7.276, -6.476, 3.113, 0.278, 6.752, 0.046, 0.007)
        for j in range(7):
            b(
                'Projection lens',
                'lamp',
                side * 7.276,
                -6.476 + (j - 3) * 0.952,
                3.091,
                0.132,
                0.886,
                0.027,
                0.004,
            )
        for j in range(6):
            for dx in (-1, 1):
                b('Grating', 'grate', x + dx * 0.986, -1.566 + 0.202 * j, 0.01, 1.929, 0.124, 0.027, 0.003)
        b('Grate retainer', 'alloy', x, -1.032, 0.017, 0.043, 1.209, 0.034, 0.005)
        for dy in (-0.573, 0.573):
            b('Threshold', 'rim', x, -1.03 + dy, 0.014, 3.961, 0.046, 0.031, 0.004)
        # Turn the aft face of the window wall into the chart room.
        b('Quarter post', 'frame', side * 6.887, -0.723, 1.585, 1.108, 1.378, 3.448, 0.061)
        b('Return panel', 'kick', side * 6.344, -0.873, 1.685, 0.198, 1.181, 3.441, 0.037)
        b('Luminous socket', 'iron', side * 6.219, -0.891, 1.775, 0.143, 0.423, 1.366, 0.021)
        for j in (-1, 0, 1):
            lens = b(
                'Vertical slit', 'guide', side * 6.141, -0.891, 1.775 + 0.369 * j, 0.047, 0.163, 0.324, 0.019
            )
            fit_lens(lens, 2, 1)
        b('Shoulder skirt', 'plate', side * 7.314, -0.249, 1.663, 0.842, 0.686, 3.585, 0.064)
        # Two distinct views of the same shoulder.
        aft = face(parent, 'Aft shoulders', (side * 8.337, -1.661, 0), pi)
        for j in (-1, 1):
            cabinet(aft, j * 0.722, 0.024, 1.574, 1.345, 1.859, 'belt')
            vent(aft, j * 0.722, 0.021, 0.392, 1.34, 0.329)


def chart_casings(parent):
    """Twin sloped desks on the keel, and a transverse station above the step."""
    for cross in (False, True):
        centre = (2.309, 1.03, 0) if cross else (-0.354, -3.809, 0)
        angle = 0 if cross else pi / 2
        width = 2.716 if cross else 6.73
        s = face(parent, 'Signal island', centre, angle)
        b = s.box
        b('Kick', 'iron', 0, 0, 0.097, width - 0.179, 1.039, 0.197, 0.036)
        b('Enamel', 'ruby', 0, 0, 0.398, width - 0.267, 0.946, 0.624, 0.037)
        b('Waist', 'belt', 0, 0, 0.704, width - 0.067, 1.501, 0.115, 0.019)
        b('Spine', 'frame', 0, 0, 1.047, width, 0.275, 0.109, 0.016)
        b('Canopy', 'iron', 0, 0, 3.081, width + 0.036, 0.641, 0.368, 0.033)
        b('Lamp rail', 'ruby', 0, 0, 2.895, width + 0.049, 0.46, 0.13, 0.018)
        for sign in (-1, 1):
            u = width * 0.5 * sign
            # A recessed cooling intake at each exposed end of the pedestal.
            trim = face(parent, 'Pedestal', centre, angle - sign * pi / 2)
            vent(trim, 0, width / 2 - 0.124, 0.363, 0.698, 0.287)
            for hand in (-1, 1):
                b('Rub strip', 'frame', u - sign * 0.128, hand * 0.406, 0.361, 0.052, 0.049, 0.432, 0.012)
            b('Rail', 'rim', 0, sign * 0.474, 0.191, width - 0.402, 0.037, 0.042, 0.007)
            for j in range(2 if cross else 5):
                n = 2 if cross else 5
                x = (width - 0.39) * ((j + 0.5) / n - 0.5)
                b(
                    'Door gasket',
                    'iron',
                    x,
                    sign * 0.471,
                    0.417,
                    (width - 0.39) / n - 0.014,
                    0.044,
                    0.387,
                    0.018,
                )
                b(
                    'Access door',
                    'ruby',
                    x,
                    sign * 0.491,
                    0.417,
                    (width - 0.39) / n - 0.048,
                    0.03,
                    0.344,
                    0.011,
                )
                b('Catch', 'alloy', x, sign * 0.512, 0.531, 0.157, 0.029, 0.039, 0.006)
            s.profile(
                'Return',
                'kick',
                [
                    (-0.856, 0.728),
                    (-0.856, 0.768),
                    (-0.094, 1.106),
                    (0.094, 1.106),
                    (0.856, 0.768),
                    (0.856, 0.728),
                ],
                u - 0.042,
                u + 0.042,
                0.007,
                across=True,
            )
            b('Lower lip', 'alloy', 0, sign * 0.829, 0.728, width - 0.004, 0.113, 0.09, 0.011)
            b('Foot light', 'read', 0, sign * 0.676, 0.641, width - 0.113, 0.071, 0.021, 0.004)
            # The slope stops behind the existing animated graphics.
            t = face(parent, 'Communication board', centre, angle)
            if sign > 0:
                t.frame @= Matrix.Rotation(pi, 4, 'Z')
            t.frame @= Matrix.Translation((0, -0.47, 0.899)) @ Matrix.Rotation(0.418, 4, 'X')
            # Hold the top plane under the live graphics and take
            # thickness out of the underside over the seated operator.
            t.box('Cast face', 'iron', 0, 0, -0.052, width - 0.039, 0.849, 0.091, 0.012)
            for j in range(2 if cross else 5):
                n = 2 if cross else 5
                x = width * ((j + 0.5) / n - 0.5)
                t.box('Grain', 'belt', x, 0, -0.004, width / n - 0.016, 0.771, 0.008, 0.002)
                t.box('Bus', 'rim', x, 0.33, 0.005, width / n - 0.052, 0.044, 0.018, 0.003)
                if not cross:
                    # The longitudinal station's indicators live on its repeaters.
                    continue
                t.box('Status strip', 'seal', x, 0.255, 0.013, 0.788, 0.095, 0.022, 0.004)
                for k in range(7):
                    t.box(
                        'Marker',
                        'lamp' if k in (1, 2, 5) else 'alloy',
                        x + 0.097 * (k - 3),
                        0.255,
                        0.026,
                        0.071,
                        0.069,
                        0.016,
                        0.002,
                    )
        # Original flat display faces rise above the work surface on wedges.
        locations = (
            (((3.562, 0.516), (1.55, 1.543)),)
            if cross
            else (((-0.604, -6.65), (0.383, -4.239)), ((-0.604, -3.151), (0.385, -0.842)))
        )
        for j, pair in enumerate(locations):
            for k, (x, y) in enumerate(pair):
                yaw = (0 if k == 0 else pi) if cross else (-pi / 2 if k == 0 else pi / 2)
                f = face(parent, 'Signal receiver', (x - 0.244, y, 0.985), yaw, 0.665)
                w = 0.489 if cross else 0.948 if j == 0 and k == 0 else 0.724
                f.box('Monitor', 'frame', 0, 0, -0.069, w + 0.053, 0.578, 0.127, 0.018)
                for i in (-1, 1):
                    f.box('Grip', 'ruby', i * (w / 2 + 0.021), 0, 0.007, 0.036, 0.544, 0.047, 0.008)
        # Light the spans between the ChartDrop sockets, including the
        # two short outer work bays. The clamp plate carries each conduit.
        supports = (-1.134, 1.134) if cross else tuple(y - centre[1] for y in CHART_DROPS)
        for x in supports:
            b('Socket', 'iron', x, 0, 2.802, 0.309, 0.342, 0.096, 0.022)
            b('Collar', 'alloy', x, 0, 2.756, 0.223, 0.251, 0.057, 0.013)
        for a, end in pairwise(supports):
            count = 2 if end - a > 1.9 else 1
            step = (end - a - 0.383) / count
            for j in range(count):
                x = a + 0.1915 + step * (j + 0.5)
                b('Socket', 'seal', x, 0, 2.818, step - 0.017, 0.283, 0.052, 0.009)
                fit_lens(b('Reading lamp', 'lens', x, 0, 2.789,
                           step - 0.082, 0.199, 0.026, 0.006), 0, 1)
        if cross:
            for x in (-1.134, 1.134):
                b('Stanchion', 'belt', x, 0, 1.982, 0.128, 0.144, 1.92, 0.015)
                for z in (1.204, 1.551, 2.788):
                    b('Clamp', 'rim', x, 0, z, 0.168, 0.181, 0.089, 0.009)

    # The main lamp packs straddle the two console rakes beside the live displays.
    for x, y, yaw in (
        (-0.578, -5.805, -pi / 2),
        (-0.578, -1.46, -pi / 2),
        (0.358, -4.971, pi / 2),
        (0.358, -1.585, pi / 2),
        (3.03, 0.562, 0),
        (2.079, 1.498, pi),
    ):
        lamp = face(parent, 'Task lamp', (x - 0.244, y, 0.934), yaw, 0.418)
        lamp.box('Casting', 'frame', 0, -0.038, -0.009, 0.376, 0.731, 0.058, 0.011)
        lamp.box('Diffuser bed', 'seal', 0, -0.042, 0.022, 0.335, 0.639, 0.023, 0.009)
        for j in (-1, 0, 1):
            lamp.box('Strip', 'white', j * 0.101, -0.052, 0.041, 0.073, 0.54, 0.026, 0.005)
        for end in (-0.369, 0.283):
            lamp.box('Clamp', 'rim', 0, end, 0.022, 0.354, 0.041, 0.031, 0.005)


def well_steps(s):
    """Hang two treads between the live side displays, under the port ledge."""
    b = s.box
    # The port monitor ends at 11.022 and the next face starts at 11.373.
    # Fit a pair of single-foot steps in that strip. Put the grab bar in the
    # open space to aft, so a hand never has to reach across a screen.
    y = 11.187
    for side in (-1, 1):
        at = y + 0.147 * side
        b('Stringer', 'iron', -0.641, at, -0.378, 0.152, 0.022, 0.544, 0.005)
        for z in (-0.191, -0.582):
            b('Stand-off', 'belt', -0.833, at, z, 0.245, 0.024, 0.062, 0.005)
            b('Flange', 'iron', -0.933, at, z, 0.036, 0.077, 0.143, 0.006)
    for z in (-0.316, -0.626):
        b('Tread', 'alloy', -0.634, y, z - 0.018, 0.192, 0.276, 0.036, 0.006)
        b('Toe stop', 'belt', -0.721, y, z + 0.009, 0.019, 0.264, 0.033, 0.004)
        for stripe in range(4):
            b('Grip strip', 'seal', -0.572 - stripe * 0.036, y, z + 0.001, 0.018, 0.248, 0.007, 0.002)
        b('Nosing', 'bone', -0.539, y, z - 0.018, 0.009, 0.244, 0.017, 0.002)
    for z in (-0.169, -0.48):
        b('Backing', 'iron', -0.932, 10.783, z, 0.043, 0.117, 0.096, 0.008)
        b('Return', 'rim', -0.738, 10.783, z, 0.394, 0.039, 0.041, 0.006)
    b('Handhold', 'rim', -0.56, 10.783, -0.324, 0.038, 0.038, 0.307, 0.011)
    b('Grip', 'ruby', -0.56, 10.783, -0.324, 0.05, 0.05, 0.222, 0.012)


def well_instruments(s, side):
    """Frame the original glass on object100. Both sides use the same apertures."""
    b = s.box
    for station, length in ((9.952, 1.115), (11.969, 1.246)):
        b('Wall', 'frame', side * 0.657, station, -0.289, 0.228, length, 0.391, 0.012)
        b('Strip', 'read', side * 0.566, station, -0.191, 0.066, length - 0.036, 0.026, 0.004)
        b('Coffer', 'plate', side * 0.756, station, -0.556, 0.387, length, 0.163, 0.012)
        b('Guide', 'lamp', side * 0.56, station, -0.547, 0.022, length - 0.177, 0.033, 0.004)
    # Only the aft banks have switches here. The forward pair already
    # carry a pair of readouts just proud of the pressure lining.
    for y in (9.713, 10.229):
        b('Isolation bank', 'kick', side * 0.541, y, -0.342, 0.042, 0.451, 0.187, 0.009)
        for i in range(4):
            mat = 'arch' if i == 1 else 'iron'
            b('Key', mat, side * 0.516, y + (i - 1.5) * 0.095, -0.354, 0.042, 0.067, 0.092, 0.004)
    for y in (11.615, 12.315):
        b('Receiver', 'seal', side * 0.54, y, -0.354, 0.014, 0.518, 0.231, 0.003)
        for z in (-0.469, -0.24):
            b('Bezel', 'iron', side * 0.539, y, z, 0.024, 0.518, 0.02, 0.003)
        for end in (-1, 1):
            b('End', 'iron', side * 0.539, y + end * 0.253, -0.354, 0.024, 0.016, 0.211, 0.003)
    # Lower monitors taper toward the stern just inside the side skin.
    b('Monitor bed', 'seal', side * 0.941, 10.254, -0.791, 0.025, 1.599, 0.258, 0.005)
    for z in (-0.91, -0.672):
        b('Trim', 'iron', side * 0.925, 10.254, z, 0.055, 1.599, 0.022, 0.004)
    for y in (9.469, 10.254, 11.04):
        b('End', 'iron', side * 0.925, y, -0.791, 0.055, 0.025, 0.22, 0.004)


def well_keys(s):
    """An angled keypad below the aft repeater and short throws above the bow displays."""
    b = s.box
    b('Receiver mount', 'belt', 0, 9.379, -0.073, 0.756, 0.215, 0.145, 0.014)
    for side in (-1, 1):
        b('Pivot', 'iron', side * 0.282, 9.424, 0.029, 0.111, 0.113, 0.094, 0.011)
        b('Bracket', 'iron', side * 0.253, 9.509, -0.315, 0.046, 0.242, 0.133, 0.009)
        x = side * 0.263
        b('Trim bank', 'belt', x, 12.583, -0.162, 0.393, 0.082, 0.128, 0.008)
        for i, mat in enumerate(('ruby', 'iron', 'rim', 'iron', 'rim', 'iron')):
            u = x + side * (i - 2.5) * 0.059
            b('Rocker', mat, u, 12.528, -0.169, 0.044, 0.037, 0.066, 0.005)
    # The tray clears the seat's knee envelope even at its lowest edge.
    tray = Section(s.parts, 'Course entry', (0, 9.56, -0.241), -14)
    tray.box('Housing', 'iron', 0, 0, 0, 0.69, 0.355, 0.05, 0.011)
    tray.box('Panel', 'kick', 0, 0, 0.027, 0.635, 0.311, 0.022, 0.007)
    for i in range(6):
        u = (i - 2.5) * 0.059
        for j in range(3):
            mat = ('ruby', 'iron', 'alloy')[j] if i == 0 else 'belt'
            tray.box('Key', mat, u, (j - 1) * 0.061, 0.05, 0.049, 0.051, 0.033, 0.004)
    for side in (-1, 1):
        x = side * 0.241
        tray.box('Gate', 'seal', x, 0, 0.041, 0.055, 0.228, 0.017, 0.005)
        tray.box('Slide', 'rim', x, side * 0.039, 0.068, 0.085, 0.036, 0.055, 0.005)


def control_well(parent):
    """Line the full width below the coaming and step back at shoulder height."""
    s = Section(parent, 'Sunken control well')
    b = s.box
    well_steps(s)
    well_keys(s)
    for side in (-1, 1):
        b('Pressure side', 'belt', side * 1.031, 11, -0.508, 0.164, 3.784, 1.01, 0.009)
        b('Overhang', 'iron', side * 0.772, 11.017, -0.061, 0.484, 3.338, 0.099, 0.011)
        b('Lip', 'rim', side * 0.569, 11.019, -0.075, 0.071, 3.156, 0.046, 0.006)
        well_instruments(s, side)
    for y in (8.953, 12.727):
        b('Foot wall', 'belt', 0, y, -0.497, 2.08, 0.176, 0.984, 0.011)
    b('Bow wall', 'iron', 0, 12.631, -0.285, 1.076, 0.035, 0.478, 0.008)
    b('Stern wall', 'iron', 0, 9.191, -0.283, 1.13, 0.405, 0.568, 0.011)
    # The guide lamps follow the slope all the way to the navigation trunk.
    slope = [(6.27, 0.007), (6.54, 0.06), (6.862, 0.201), (7.13, 0.438), (7.35, 0.601), (7.754, 0.601)]
    s.profile('Spine', 'ruby', slope + [(7.754, 0.007)], -0.404, 0.404, 0.022, across=True)
    ramp_light(s, slope[1:5], 0.246)
    for side in (-1, 1):
        for j in range(3):
            b('Fairlead', 'rim', side * 0.419, 7.277 + j * 0.138, 0.211, 0.063, 0.047, 0.313, 0.005)


def walk(parent):
    """Transverse air returns and paired tread rails follow the two safe lanes."""
    s = Section(parent, 'Walkway')
    b = s.box
    for y in (2.819, 5.816, 13.475):
        b('Plenum', 'iron', 0, y, 0.007, 4.19, 0.441, 0.014, 0.003)
        for side in (-1, 1):
            x = side * 1.052
            b('Well', 'seal', x, y, 0.018, 2.043, 0.359, 0.014, 0.002)
            for j in range(8):
                b('Grate', 'grate', x, y + (j - 3.5) * 0.043, 0.028, 2.001, 0.022, 0.015, 0.002)
            for j in (-1, 0, 1):
                b('Join', 'rim', x + j * 0.905, y, 0.033, 0.036, 0.371, 0.016, 0.002)
    for side in (-1, 1):
        for j in range(11):
            y = 2.325 + j * 1.148
            if min(abs(y - a) for a in (2.819, 5.816, 13.475)) < 0.579:
                continue
            b('Shoe', 'belt', 2.114 * side, y, 0.013, 0.169, 0.79, 0.017, 0.003)
            b('Rib', 'iron', 2.114 * side, y, 0.021, 0.102, 0.741, 0.014, 0.002)
            for k in (-1, 1):
                b('Witness', 'cove', 2.114 * side, y + k * 0.238, 0.031, 0.063, 0.168, 0.011, 0.002)
    # The access to the greater width of the chart lobby is flush.
    b('Landing', 'plate', 0, -1.039, 0.001, 5.812, 1.23, 0.017, 0.003)
    for i in range(5):
        b('Joint', 'iron', (i - 2) * 1.122, -1.039, 0.012, 0.031, 1.189, 0.011, 0.002)


def shell(parent):
    """Continuous pressure shell outside the rib faces and inside the original glass."""
    s = Section(parent, 'Wheelhouse')
    b = s.box
    # Each window is a real opening in one heavy casting. Terminate the side
    # walls inside the corner pillars, where the ship changes direction.
    for side in (-1, 1):
        b('Column', 'iron', side * 5.384, 7.323, 1.731, 1.008, 1.783, 3.653, 0.061)
        # The illuminated casting on the watch frame closes over this web.
        b('Pad', 'belt', side * 4.979, 7.36, 1.724, 0.446, 1.246, 3.646, 0.049)
        b('Fore corner', 'frame', side * 3.072, 17.603, 1.726, 0.805, 0.918, 3.674, 0.067)
        b('Buttress', 'kick', side * 2.822, 17.434, 1.868, 0.324, 0.528, 2.448, 0.054)
        b('Inboard seal', 'iron', side * 2.723, 17.247, 1.884, 0.256, 0.32, 1.867, 0.029)
        x = side * 2.603
        s.profile('Guide housing', 'rim', outline(0.216, 1.209, 0.086, x, 1.897), 16.993, 17.156, 0.009)
        s.profile('Guide tray', 'iron', outline(0.171, 1.154, 0.064, x, 1.897), 16.973, 17.024, 0.007)
        for j in (-1, 0, 1):
            b('Guide glass', 'white', x, 16.963, 1.897 + j * 0.351, 0.078, 0.052, 0.283, 0.008)
        b('Aft rib', 'plate', side * 6.814, -0.246, 1.743, 0.592, 0.679, 3.683, 0.064)
        b('Deck backing', 'iron', side * 4.015, 8.546, -0.157, 5.954, 18.967, 0.203, 0.012)
    b('Bow wall', 'belt', 0, 17.953, 0.537, 6.277, 0.445, 1.156, 0.017)
    b('Bow roof', 'belt', 0, 17.937, 3.378, 6.709, 0.598, 1.173, 0.019)


def rolled_port(parent, width, *, wing=False):
    """Pressed inner hull, stepped reveal and two compressible glass seals."""
    s = Section(parent, 'Deep window landing')
    half = width * 0.5

    def loop(w, h, r):
        return [
            (sx * (w / 2 - r) + r * cos(a), sz * (h / 2 - r) + r * sin(a))
            for i, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
            for a in (i * pi / 2 + j * pi / 24 for j in range(13))
        ]

    def seal(d):
        return loop(width - 0.394 + 2 * d, 1.57 + 2 * d, 0.604 + d)

    s.rim('Pressure wall', 'iron', loop(width + 0.345, 3.63, 0.165), seal(0.075), -0.045, 0.207, 0.012)
    s.rim('Liner', 'hull', loop(width + 0.268, 2.876, 0.371), seal(0.162), -0.153, -0.042, 0.017)
    s.rim('Enamel', 'arch', seal(0.216), seal(0.105), -0.218, -0.134, 0.009)
    s.rim('Handle bead', 'rim', seal(0.124), seal(0.087), -0.229, -0.166, 0.005)
    s.rim('Canted return', 'belt', seal(0.091), seal(0.042), -0.183, 0.095, 0.008)
    s.rim('Isolation', 'seal', seal(0.047), seal(-0.002), -0.111, 0.174, 0.005)
    s.rim('Glazing stop', 'band', seal(0.004), seal(-0.021), 0.078, 0.174, 0.004)
    for side in (-1, 1):
        for z in (-0.317, 0, 0.317):
            x = side * (half - 0.019)
            s.box('Cinch', 'iron', x, -0.215, z, 0.204, 0.076, 0.169, 0.021)
            s.box('Saddle', 'ruby', x, -0.262, z, 0.158, 0.053, 0.129, 0.014)
            for hand in (-1, 1):
                s.knob('Lock', 'rim', x + 0.043 * hand, -0.303, z, 0.017, 0.018, 8)
    s.box('Chine', 'belt', 0, 0.027, -1.651, width + 0.278, 0.297, 0.951, 0.028)
    # Curve a broad lintel into the canopy, using separate service cartridges.
    n = round((width - 1.52) / 1.43)
    pitch = (width - 1.524) / n
    for j in range(n):
        x = (j - (n - 1) / 2) * pitch
        s.box('Brow', 'frame', x, -0.256, 0.987, pitch - 0.013, 0.387, 0.193, 0.026)
        if not wing:
            s.box('Foot rail', 'rim', x, -0.264, -0.841, pitch - 0.006, 0.135, 0.047, 0.006)
        for side in (-1, 1):
            s.box('Join', 'iron', x + side * (pitch / 2 - 0.068), -0.312, 0.924, 0.083, 0.281, 0.176, 0.012)


ASSEMBLIES = [
    ('BridgeShell', shell),
    ('BridgeWalk', walk),
    ('AfterBays', after_bays),
    ('ControlWell', control_well),
    ('ChartCasings', chart_casings),
    ('BowGlass', lambda parent: rolled_port(parent, 5.71)),
    ('BankGlass', lambda parent: rolled_port(parent, 9.536)),
    ('WingGlass', lambda parent: rolled_port(parent, 6.91, wing=True)),
]
