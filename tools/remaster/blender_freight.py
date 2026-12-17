"""Republic deck cargo. Make movable parts in their closed model coordinates."""

from math import cos, pi, sin

from blender_headwall import Section
from blender_passage import outline
from mathutils import Matrix


def circle(r, count=40):
    return [(r * cos(i * 2 * pi / count), r * sin(i * 2 * pi / count)) for i in range(count)]


def flange(s, name, mat, r, bore, z, height, sides=40):
    s.rim(name, mat, circle(r, sides), circle(bore, sides), z, z + height, 0.003)


def segment(parent, name, x, y, angle, span, radius, z, plate):
    """Each blade drops below the next. Keep the raised grip inside the stroke."""
    s = Section(parent, name, (x, y, 0), 90)
    s.frame @= Matrix.Rotation(angle, 4, 'Y')

    def wedge(a, b, gap):
        angles = [gap + (span - 2 * gap) * i / 10 for i in range(11)]
        return ([(b * cos(t), -b * sin(t)) for t in angles] +
                [(a * cos(t), -a * sin(t)) for t in reversed(angles)])

    s.profile('Shutter', 'iron', wedge(0.056, radius, 0.006), z - 0.014, z, 0.002)
    s.profile('Pressed cover', plate, wedge(0.071, radius - 0.014, 0.028), z - 0.001, z + 0.007, 0.002)
    s.profile('Index', 'rim', wedge(radius - 0.062, radius - 0.04, 0.084), z + 0.005, z + 0.01, 0.001)


def drum(parent):
    """Round insulated canister with four rotating shutters and guarded handles."""
    s = Section(parent, 'cylinder42', (0.01, 0.01, 0), 90)
    s.knob('Foot', 'iron', 0, -0.009, 0, 0.301, 0.06, 32)
    flange(s, 'Sleeve', 'kick', 0.302, 0.267, 0.037, 0.736)
    for z in (0.044, 0.126, 0.512, 0.738):
        flange(s, 'Band', 'alloy', 0.316, 0.295, z, 0.039)
        flange(s, 'Rolled bead', 'rim', 0.319, 0.31, z + 0.012, 0.009)
    flange(s, 'Shoulder', 'oxide', 0.31, 0.297, 0.552, 0.184)
    flange(s, 'Paint return', 'bone', 0.312, 0.307, 0.574, 0.018)
    flange(s, 'Crimp', 'iron', 0.321, 0.253, 0.769, 0.039)
    flange(s, 'Bright lip', 'rim', 0.319, 0.275, 0.806, 0.013)
    for i in range(8):
        # Rotate the fittings around the same axis as the cylinder.
        s.frame @= Matrix.Rotation(pi / 4, 4, 'Y')
        s.box('Flute', 'alloy', 0, 0.338, 0.301, 0.082, 0.33, 0.019, 0.006)
        if i % 2:
            s.box('Catch', 'belt', 0, 0.681, 0.309, 0.122, 0.115, 0.033, 0.009)
            s.box('Pull', 'rim', 0, 0.681, 0.328, 0.081, 0.051, 0.022, 0.004)
            s.knob('Rivet', 'iron', 0, 0.817, 0.291, 0.011, 0.005, 10)
    c = Section(parent, 'cylinder43', (0.01, 0.01, 0), 90)
    c.knob('Spindle', 'iron', 0, 0.026, 0, 0.052, 0.79, 24)
    c.knob('Filler', 'alloy', 0, 0.809, 0, 0.063, 0.022, 16)
    c.box('Groove', 'seal', 0, 0.83, 0, 0.086, 0.006, 0.019, 0.002)
    for i, name in enumerate(('object18', 'mesh13', 'object16', 'object17')):
        segment(parent, name, 0.01, 0.01, i * pi / 2, pi / 2, 0.251, 0.799, 'kick')


def canister(parent):
    """Octagonal locking trunk. Leave a deep open well below the sliding leaves."""
    s = Section(parent, 'cylinder21', (0, 0.02, 0), 90)
    s.knob('Bumper', 'iron', 0, -0.008, 0, 0.357, 0.081, 16)
    s.knob('Bed', 'seal', 0, 0.071, 0, 0.317, 0.038, 16)
    flange(s, 'Liner', 'iron', 0.326, 0.303, 0.041, 0.586, 32)
    for z in (0.06, 0.504, 0.597):
        flange(s, 'Chine', 'belt', 0.36, 0.32, z, 0.057, 16)
        flange(s, 'Binding', 'rim', 0.365, 0.353, z + 0.013, 0.014, 16)
    flange(s, 'Identifier', 'ruby', 0.349, 0.321, 0.558, 0.048, 16)
    flange(s, 'Coaming', 'alloy', 0.352, 0.301, 0.645, 0.032, 32)
    for i in range(8):
        s.frame @= Matrix.Rotation(pi / 4, 4, 'Y')
        s.box('Moulding', 'plate', 0, 0.308, 0.311, 0.249, 0.418, 0.046, 0.012)
        s.box('Face', 'kick', 0, 0.304, 0.334, 0.201, 0.344, 0.015, 0.006)
        if i % 2:
            s.box('Hand well', 'iron', 0, 0.396, 0.343, 0.156, 0.102, 0.021, 0.008)
            s.box('Grab', 'rim', 0, 0.402, 0.355, 0.167, 0.031, 0.019, 0.006)
            for k in (-1, 0, 1):
                s.box('Louvre', 'belt', k * 0.044, 0.231, 0.342, 0.017, 0.118, 0.007, 0.002)
        else:
            s.box('Runner', 'alloy', 0, 0.293, 0.343, 0.071, 0.397, 0.015, 0.004)
            s.box('Clip', 'ruby', 0, 0.465, 0.35, 0.104, 0.101, 0.021, 0.006)
        s.knob('Fastener', 'iron', 0, 0.674, 0.326, 0.012, 0.008, 10)
    c = Section(parent, 'cylinder23', (0, 0.02, 0), 90)
    c.knob('Post', 'iron', 0, 0.091, 0, 0.048, 0.58, 24)
    c.knob('Lock', 'alloy', 0, 0.668, 0, 0.067, 0.022, 12)
    c.knob('Release', 'ruby', 0, 0.688, 0, 0.042, 0.014, 12)
    # Opposed vanes move together. Only the last pair have independent pivots.
    # The shallower pair starts next to the fixed leaves. Swapping these
    # two pairs fits the closed lid but prevents the open leaves nesting.
    for name, sectors in [('object10', [0]), ('mesh35', [1, 5]), ('object11', [2, 6]),
                          ('mesh04', [3, 7]), ('object13', [4])]:
        group = Section(parent, name)
        for a in sectors:
            segment(group.parts, 'Vane', 0, 0.02, a * pi / 4, pi / 4, 0.299, 0.665, 'pearl')


def cassette(parent):
    """Low strapped deck case. Local +Y faces the aisle."""
    s = Section(parent, 'Freight cassette')
    b = s.box
    s.profile('Shell', 'plate', outline(0.298, 0.598, 0.041, 0, 0.33), -0.418, 0.418, 0.011)
    for sign in (-1, 1):
        z = 0.33 + sign * 0.267
        b('Cap', 'pearl', 0, 0, z, 0.313, 0.847, 0.074, 0.009)
        b('Dog', 'iron', 0, 0.428, z, 0.132, 0.025, 0.047, 0.004)
        b('Panel', 'ruby', 0.151 * sign, 0, 0.33, 0.011, 0.808, 0.379, 0.004)
        b('Inlay', 'hull', 0.158 * sign, 0, 0.33, 0.008, 0.374, 0.338, 0.003)
        for y in (-0.336, 0.336):
            b('Rail', 'iron', 0, y, 0.33 + sign * 0.301, 0.327, 0.119, 0.071, 0.008)
            b('Strap', 'alloy', 0.149 * sign, y, 0.33, 0.031, 0.098, 0.561, 0.006)
        b('Guard', 'locker', sign * 0.13, 0.418, 0.33, 0.057, 0.058, 0.555, 0.009)
    b('Face', 'seal', 0, 0.425, 0.33, 0.244, 0.031, 0.469, 0.012)
    for i in range(6):
        b('Flute', 'kick', 0, 0.445, 0.17 + i * 0.064, 0.202, 0.025, 0.037, 0.006)
    b('Hasp', 'ruby', 0, 0.447, 0.514, 0.122, 0.033, 0.042, 0.005)


def pallet(parent):
    """Raised strap-down bed under the rear row of drums."""
    s = Section(parent, 'Strap bed')
    s.box('Footing', 'iron', 0, 0, 0.073, 0.759, 3.141, 0.183, 0.015)
    s.box('Rail', 'alloy', 0, 0, 0.152, 0.78, 3.144, 0.023, 0.005)
    for i in range(20):
        s.box('Slot', 'seal', 0.381, (i - 9.5) * 0.146, 0.087, 0.018, 0.089, 0.046, 0.003)
