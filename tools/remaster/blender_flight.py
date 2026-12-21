"""Bridge fittings. +Y looks out through the glass, +Z is up."""

from math import atan2, pi

from blender_diffuser import fit_lens
from blender_headwall import Section
from blender_passage import outline
from mathutils import Matrix


def repeater(parent):
    """Two steel stanchions rise out of the existing central pedestal."""
    pole = Section(parent, 'Trunk', rake=90)
    for side in (-1, 1):
        z = side * 0.327
        for tag, slot, base, r, h in (
            ('Boot', 'iron', 0.61, 0.108, 0.123),
            ('Thrust ring', 'rim', 0.729, 0.088, 0.033),
            ('Sleeve', 'alloy', 0.753, 0.053, 1.684),
            ('Grip', 'belt', 0.777, 0.059, 0.603),
            ('Signal red', 'ruby', 1.411, 0.056, 0.128),
            ('Cap', 'iron', 2.284, 0.083, 0.185),
            ('Shoulder', 'rim', 2.272, 0.074, 0.024),
        ):
            pole.knob(tag, slot, 0, base, z, r, h, 24)
        for y in (0.767, 1.376, 1.539, 2.211):
            pole.knob('Clamp', 'rim', 0, y, z, 0.068, 0.025)
        pole.knob('Crown stem', 'kick', 0, 2.45, z, 0.065, 0.253)
        pole.knob('Ceiling ferrule', 'rim', 0, 2.639, z, 0.109, 0.069)
        pole.knob('Upper boot', 'iron', 0, 2.704, z, 0.149, 0.079)
    # Keep the view down the aisle open. Mount the course instrument on the
    # existing waist-high block where an operator can actually reach it.
    s = Section(parent, 'Fix table')
    b = s.box
    b('Base', 'belt', 0, 0, 0.338, 0.808, 1.046, 0.654, 0.048)
    b('Toe kick', 'iron', 0, 0, 0.066, 0.863, 1.098, 0.109, 0.023)
    b('Guard', 'frame', 0, 0, 0.624, 0.842, 1.088, 0.152, 0.032)
    b('Lip', 'rim', 0, 0, 0.698, 0.821, 1.064, 0.027, 0.012)
    for sign in (-1, 1):
        f = Section(parent, 'Station access', (0, sign * 0.516, 0.369))
        if sign < 0:
            f.frame @= Matrix.Rotation(pi, 4, 'Z')
        f.profile('Skirt', 'seal', outline(0.669, 0.361, 0.041), 0, 0.032, 0.005)
        f.profile('Drawer', 'locker', outline(0.637, 0.335, 0.039), 0.026, 0.056, 0.008)
        f.box('Grip', 'iron', 0, 0.055, 0.068, 0.227, 0.027, 0.073, 0.008)
        f.box('Latch', 'rim', 0, 0.073, 0.074, 0.195, 0.033, 0.029, 0.005)
        for a in (-1, 1):
            f.bolt(a * 0.27, 0.056, -0.118)
        console = Section(parent, 'Course board', (sign * 0.265, 0, 0.776))
        console.frame @= Matrix.Rotation(-sign * pi / 2, 4, 'Z') @ Matrix.Rotation(64 * pi / 180, 4, 'X')
        console.profile('Recess', 'iron', outline(0.933, 0.335, 0.039), -0.139, 0.011, 0.014)
        console.box(
            'Glass', 'orbit' if sign < 0 else 'plot', 0, 0.011, 0, 0.531, 0.018, 0.26, 0.003, artwork=True
        )
        for i in (-1, 1):
            for j in range(3):
                for k in range(2):
                    mat = 'lamp' if (j, k, i) == (2, 0, 1) else 'ruby' if k else 'alloy'
                    console.box(
                        'Key',
                        mat,
                        i * (0.319 + k * 0.065),
                        0.027,
                        (j - 1) * 0.084,
                        0.051,
                        0.037,
                        0.067,
                        0.005,
                    )
        cheek = Section(parent, 'Side casing', (sign * 0.4, 0, 0.354))
        cheek.frame @= Matrix.Rotation(-sign * pi / 2, 4, 'Z')
        cheek.box('Panel', 'arch', 0, 0.008, 0, 0.903, 0.046, 0.421, 0.013)
        cheek.box('Return', 'seal', 0, 0.041, 0, 0.645, 0.038, 0.248, 0.009)
        for j in range(5):
            cheek.box('Fin', 'alloy', 0, 0.06, (j - 2) * 0.048, 0.601, 0.041, 0.024, 0.004)


def wing(parent):
    """Two fixed scopes with one shared operator between the outboard stations."""
    s = Section(parent, 'Watch desk', rake=20.7)
    dial = Section(parent, 'Trim wheel', rake=110.7)
    b = s.box

    def tray(x, width):
        b('Tray', 'iron', x, 0, -0.003, width, 0.602, 0.046, 0.012)
        b('Enamel', 'arch', x, -0.264, 0.018, width - 0.027, 0.061, 0.034, 0.006)
        b('Turnback', 'rim', x, -0.29, 0.033, width - 0.015, 0.025, 0.019, 0.004)
        b('Inlay', 'kick', x, 0.017, 0.021, width - 0.052, 0.456, 0.029, 0.008)

    def wheel(x):
        dial.knob('Rim', 'rim', x, 0.033, 0.043, 0.087, 0.033)
        dial.knob('Wheel', 'iron', x, 0.066, 0.043, 0.073, 0.039)
        dial.box('Index', 'bone', x, 0.105, 0.084, 0.009, 0.005, 0.044, 0.001)

    def keys(x):
        for i in range(5):
            for j in range(3):
                mat = ('locker', 'belt', 'ruby')[j] if i == 0 else ('kick' if i == 4 else 'alloy')
                b('Key', mat, x + i * 0.058, -0.121 + j * 0.074, 0.069, 0.05, 0.058, 0.042, 0.006)

    def faders(x):
        for j, y in enumerate((-0.082, 0.009, -0.031, -0.073)):
            at = x + j * 0.116
            b('Gate', 'seal', at, -0.04, 0.052, 0.054, 0.246, 0.02, 0.006)
            b('Stem', 'alloy', at, y, 0.085, 0.027, 0.047, 0.065, 0.005)
            b('Fader', 'ruby' if j == 3 else 'rim', at, y, 0.12, 0.092, 0.048, 0.031, 0.006)

    def indicators(x, count):
        for j in range(count):
            mat = 'lamp' if j in (0, 2) else 'iron'
            b('Index', mat, x + j * 0.073, 0.138, 0.058, 0.049, 0.039, 0.03, 0.004)

    # Keep the original three slats below each amber scope. Vent the
    # hot instruments on their flanks, away from the seated hand.
    tray(0, 2.128)
    for sign in (-1, 1):
        x = sign * 1.272
        b('Lamp housing', 'iron', x, 0, -0.024, 0.404, 0.611, 0.077, 0.011)
        for i in (-1, 0, 1):
            b('Recessed slat', 'white', x + i * 0.111, 0, 0.018, 0.091, 0.471, 0.021, 0.006)
        tray(sign * 2.136, 1.31)
        for side in (-1, 1):
            b('Strip guard', 'rim', x + side * 0.187, 0.002, 0.028, 0.014, 0.568, 0.023, 0.003)
            u = x + side * 0.442
            b('Socket', 'iron', u, 0.025, 0.041, 0.343, 0.388, 0.022, 0.006)
            for j in range(7):
                b('Slit', 'seal', u, -0.106 + j * 0.044, 0.055, 0.279, 0.021, 0.014, 0.004)
        centre = sign * 2.334
        b('Switch well', 'belt', centre, -0.002, 0.038, 0.789, 0.381, 0.019, 0.005)
        indicators(centre - 0.329, 10)
        if sign < 0:
            wheel(centre - 0.206)
            keys(centre + 0.016)
        else:
            faders(centre - 0.249)

    # A central selector and level controls share the two adjacent feeds.
    b('Selector well', 'belt', 0, -0.002, 0.038, 1.136, 0.381, 0.019, 0.005)
    wheel(-0.432)
    keys(-0.262)
    faders(0.124)
    indicators(-0.49, 14)


def bulkhead(parent):
    """Two clamshells around a continuous curved web and recessed cabin light."""
    s = Section(parent, 'Watch frame')
    # Local X is distance from the centre. The foot sweeps out of the aisle
    # and back over the station, following the original broad C silhouette.
    path = [
        (3.662, 0.002),
        (3.902, 0.219),
        (4.122, 0.49),
        (4.29, 0.811),
        (4.411, 1.156),
        (4.482, 1.513),
        (4.505, 1.752),
        (4.486, 1.966),
        (4.419, 2.214),
        (4.301, 2.433),
        (4.133, 2.644),
        (3.923, 2.824),
        (3.708, 2.962),
        (3.456, 3.064),
    ]

    def edge(offset):
        return [(x + offset, z) for x, z in path]

    def skin(name, slot, lo, hi, y, w, bevel):
        s.profile(name, slot, edge(lo) + edge(hi)[::-1], y - w / 2, y + w / 2, bevel)

    skin('Web', 'belt', -0.116, 0.523, 0, 1.284, 0.028)
    skin('Light trough', 'iron', -0.174, -0.064, 0, 0.473, 0.018)
    # The cheek plates fold over the ends of the web. The painted red line
    # is confined to the connection between the two halves of the shell.
    for hand in (-1, 1):
        skin('Backing', 'frame', -0.16, 0.327, hand * 0.405, 0.486, 0.019)
        skin('Cast liner', 'hull', -0.229, 0.281, hand * 0.436, 0.441, 0.023)
        skin('Lip', 'rim', -0.213, -0.107, hand * 0.191, 0.055, 0.007)
        skin('Joint', 'iron', -0.188, 0.289, hand * 0.625, 0.108, 0.011)
        skin('Outer flange', 'pearl', -0.147, 0.231, hand * 0.676, 0.052, 0.008)
        for idx in (2, 4, 8, 10, 12):
            x, z = path[idx]
            x0, z0 = path[idx - 1]
            x1, z1 = path[idx + 1]
            splice = Section(parent, 'Casting seam', (x, hand * 0.422, z))
            splice.frame @= Matrix.Rotation(atan2(x1 - x0, z1 - z0), 4, 'Y')
            splice.box('Joint', 'kick', -0.118, 0, 0, 0.254, 0.426, 0.047, 0.006)
            splice.box('Lip', 'alloy', -0.24, 0, 0.01, 0.024, 0.293, 0.012, 0.002)
            for y in (-0.137, 0.137):
                splice.box('Dog', 'rim', -0.241, y, 0.024, 0.027, 0.051, 0.052, 0.005)
    # Close the centre of the casting in the same enamel above and below
    # the lamp. Follow the curve through both reveals, including the split.
    for section in (path[:5], path[8:]):
        profile = ([(x - 0.227, z) for x, z in section]
                   + [(x - 0.137, z) for x, z in reversed(section)])
        s.profile('Centre skin', 'hull', profile, -0.209, 0.209, 0.009)
    arc = path[4:9]
    # The cheeks stand 229 mm proud of the web datum. The two lenses sit
    # 26 mm behind that face, with a narrow reveal on all four sides.
    for label, slot, lo, hi, y, w in (
        ('Gasket', 'seal', -0.184, -0.145, 0, 0.348),
        ('Reflector', 'alloy', -0.193, -0.179, 0, 0.291),
        ('Fore lens', 'guide', -0.203, -0.19, 0.066, 0.109),
        ('Aft lens', 'guide', -0.203, -0.19, -0.066, 0.109),
        ('Spline', 'iron', -0.209, -0.188, 0, 0.021),
    ):
        profile = [(x + lo, z) for x, z in arc] + [(x + hi, z) for x, z in reversed(arc)]
        part = s.profile(label, slot, profile, y - w / 2, y + w / 2, 0.003)
        if slot == 'guide':
            fit_lens(part, 2, 1)
    for i in (4, 8):
        x, z = path[i]
        x0, z0 = path[i - 1]
        x1, z1 = path[i + 1]
        stop = Section(parent, 'Ferrule', (x - 0.197, 0, z))
        stop.frame @= Matrix.Rotation(atan2(x1 - x0, z1 - z0), 4, 'Y')
        stop.box('Cap', 'rim', 0, 0, 0, 0.048, 0.329, 0.042, 0.006)


def sleeve(parent):
    """Fittings for the narrow power drops behind the chart desk."""
    s = Section(parent, 'Power drop', rake=90)
    for mat, base, radius, height in (
        ('iron', 1.087, 0.089, 0.106),
        ('band', 1.189, 0.078, 0.033),
        ('belt', 1.216, 0.068, 1.879),
        ('ruby', 1.27, 0.071, 0.302),
        ('alloy', 1.613, 0.072, 0.76),
        ('iron', 2.695, 0.085, 0.194),
        ('frame', 2.885, 0.12, 0.171),
    ):
        s.knob('Conduit', mat, 0, base, 0, radius, height, 16)
    for z in (1.249, 1.573, 2.366, 2.602, 2.878):
        s.knob('Collar', 'rim', 0, z, 0, 0.09, 0.024, 16)


def pit(parent):
    """The single raised, two-panel display on the aft lip of the well."""
    s = Section(parent, 'Lower helm repeater', rake=-37)
    s.rim(
        'Perimeter', 'iron', outline(0.768, 0.528, 0.032), outline(0.702, 0.464, 0.013), -0.041, 0.028, 0.006
    )
    s.box('Divider', 'belt', 0, 0.014, 0, 0.011, 0.034, 0.462, 0.002)
    for sign in (-1, 1):
        x = sign * 0.361
        s.box('Corner guard', 'ruby', x, 0.027, 0, 0.019, 0.027, 0.327, 0.003)
        for z in (-0.211, 0.211):
            s.bolt(x, 0.029, z)
        for j in range(3):
            s.box(
                'Telltale',
                'lamp' if j == 2 else 'seal',
                sign * (0.235 + j * 0.037),
                0.031,
                0.245,
                0.024,
                0.013,
                0.013,
                0.002,
            )
    back = Section(parent, 'Console rear', rake=-37)
    back.box('Backplate', 'belt', 0, -0.062, 0, 0.677, 0.072, 0.443, 0.013)
    back.box('Access panel', 'plate', 0, -0.099, 0, 0.619, 0.012, 0.381, 0.004)
    for i in range(5):
        back.box('Slot', 'seal', 0, -0.108, 0.053 + i * 0.029, 0.406, 0.009, 0.016, 0.002)
    back.box('Service latch', 'iron', 0, -0.114, -0.104, 0.219, 0.025, 0.069, 0.006)
    back.box('Catch', 'rim', 0, -0.129, -0.104, 0.169, 0.022, 0.029, 0.004)


ASSEMBLIES = [
    ('WatchRib', bulkhead),
    ('ChartDrop', sleeve),
    ('HelmTrim', pit),
    ('CourseRepeater', repeater),
    ('WingKeys', wing),
]
