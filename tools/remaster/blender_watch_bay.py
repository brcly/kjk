"""Fitted pressure arches and recessed instrument banks for a Republic watch."""

from math import cos, pi, radians, sin

from blender_diffuser import fit_lens, ramp_light
from blender_headwall import Section
from blender_passage import outline
from mathutils import Matrix


def pressure_arch(parent):
    """Red transverse box girder carried by the two illuminated white ribs."""
    s = Section(parent, 'Main frame')
    b = s.box
    # The two longitudinal runs telescope into the end faces of this girder.
    b('Crown', 'belt', 0, 0.063, 3.492, 11.786, 1.788, 0.525, 0.033)
    b('Web', 'oxide', 0, 0.041, 3.206, 8.448, 1.729, 0.585, 0.049)
    for side in (-1, 1):
        # Bell out at the ends to meet the curve of the ivory wall casting.
        shape = [
            (0, 2.945),
            (3.081, 2.945),
            (3.305, 2.916),
            (3.535, 2.832),
            (3.838, 2.738),
            (4.221, 2.511),
            (4.409, 2.334),
            (4.811, 2.334),
            (4.811, 3.54),
            (0, 3.54),
        ]
        s.profile('Red shoulder', 'arch', [(side * x, z) for x, z in shape], -0.692, 0.747, 0.025)
        b('Keel plate', 'ruby', side * 1.682, 0, 2.944, 2.752, 1.254, 0.072, 0.028)
        for hand in (-1, 1):
            at = hand * 0.721 + 0.025
            b('Bearing strip', 'frame', side * 1.587, at, 3.022, 3.167, 0.176, 0.273, 0.018)
            b('Roll', 'rim', side * 1.583, at + hand * 0.082, 2.937, 3.151, 0.053, 0.054, 0.007)
            b('Splice', 'iron', side * 1.589, at + hand * 0.094, 3.218, 0.744, 0.209, 0.498, 0.026)
            b('Spar socket', 'ruby', side * 1.589, at + hand * 0.135, 3.168, 0.623, 0.238, 0.339, 0.027)
        for x in (0.399, 2.938):
            b('Seam', 'frame', side * x, 0, 2.908, 0.123, 1.28, 0.058, 0.011)
            for y in (-0.43, 0.43):
                b('Pin', 'alloy', side * x, y, 2.879, 0.064, 0.129, 0.021, 0.004)
        # Light the two lanes from recessed receivers either side of the posts.
        b('Reflector', 'iron', side * 1.537, 0, 2.895, 1.47, 0.345, 0.078, 0.023)
        for j in (-1, 1):
            b('Insert', 'read', side * 1.537 + j * 0.336, 0, 2.851, 0.615, 0.159, 0.041, 0.009)
    # The signal risers are just forward of the middle of the bulkhead.
    b('Socket', 'belt', 0, 0.655, 2.976, 0.634, 1.363, 0.246, 0.027)
    b('Plate', 'arch', 0, 0.677, 2.855, 0.531, 1.211, 0.064, 0.018)
    for y in (0.499, 1.153):
        b('Collar', 'iron', 0, y, 2.812, 0.385, 0.322, 0.092, 0.023)


def canopy(s, width, depth, count, span):
    """Canted ivory valance with a shaded work light over each bay."""
    b = s.box
    pitch = width / count

    def profile(label, mat, points, x, w):
        s.profile(label, mat, points, x - w / 2, x + w / 2, 0.011, across=True)

    profile(
        'Box rail',
        'iron',
        [
            (0.01, 3.249),
            (-depth, 3.249),
            (-depth, 2.91),
            (-depth + 0.192, 2.73),
            (-0.179, 2.73),
            (0.01, 2.861),
        ],
        0,
        width,
    )
    # The outer shoes continue back into the rounded shoulders of the glass.
    # The longitudinal vent above the reflector is common to all three spans.
    b('Header', 'iron', 0, -depth + 0.064, 3.204, span, 0.271, 0.258, 0.022)
    b('Air slot', 'seal', 0, -depth - 0.082, 3.176, width, 0.071, 0.159, 0.011)
    for z in (3.136, 3.188, 3.24):
        b('Vane', 'grate', 0, -depth - 0.126, z, width, 0.053, 0.021, 0.005)
    end = (span - width) / 2
    for hand in (-1, 1):
        x = hand * (width + end) / 2
        profile(
            'Socket',
            'belt',
            [
                (-depth - 0.169, 3.313),
                (-depth - 0.169, 2.947),
                (-depth + 0.119, 2.674),
                (-0.032, 2.674),
                (-0.032, 3.313),
            ],
            x,
            end + 0.017,
        )
        b('Stop', 'kick', hand * (width / 2 + 0.057), -depth - 0.171, 3.109, 0.095, 0.062, 0.354, 0.012)
        b('Band', 'frame', x, -depth - 0.18, 3.005, end - 0.027, 0.042, 0.083, 0.009)
    for i in range(count):
        x = (i - (count - 1) / 2) * pitch
        profile(
            'Liner',
            'hull',
            [
                (-depth - 0.012, 3.141),
                (-depth - 0.046, 2.899),
                (-depth + 0.154, 2.692),
                (-depth + 0.209, 2.704),
                (-depth + 0.18, 3.104),
            ],
            x,
            pitch - 0.03,
        )
        b('Brow', 'frame', x, -depth - 0.046, 3.031, pitch - 0.042, 0.057, 0.151, 0.014)
        b('Drip rail', 'alloy', x, -depth + 0.155, 2.699, pitch - 0.035, 0.055, 0.055, 0.009)
        b('Well', 'seal', x, -depth + 0.359, 2.721, pitch - 0.126, 0.341, 0.065, 0.014)
        for j in (-1, 0, 1):
            lens = b(
                'Task diffuser',
                'lens',
                x + (pitch - 0.25) * j / 3,
                -depth + 0.359,
                2.686,
                (pitch - 0.25) / 3 - 0.039,
                0.219,
                0.031,
                0.006,
            )
            fit_lens(lens, 0, 1)
        for sign in (-1, 1):
            b('Dog', 'iron', x + sign * (pitch / 2 - 0.083), -depth - 0.061, 2.99, 0.077, 0.084, 0.211, 0.011)


def desk(s, width, y, count):
    """Carry the rim on the sloping casting, above the seated knee line."""
    b = s.box
    pitch = width / count
    b('Deck frame', 'iron', 0, y + 0.045, 0.676, width, 0.166, 0.084, 0.012)
    b('Rail', 'rim', 0, y - 0.037, 0.708, width, 0.041, 0.023, 0.005)
    b('Guard', 'frame', 0, y - 0.029, 0.641, width, 0.055, 0.025, 0.005)
    for i in range(count):
        x = (i - (count - 1) / 2) * pitch
        b('Enamel', 'arch', x, y - 0.042, 0.675, pitch - 0.021, 0.033, 0.044, 0.006)
        b('Downlight', 'white', x, y + 0.028, 0.632, pitch * 0.49, 0.034, 0.011, 0.003)
        for sign in (-1, 1):
            b('Clip', 'belt', x + sign * (pitch / 2 - 0.051), y - 0.054, 0.676, 0.04, 0.03, 0.065, 0.005)


def coupler(s, x, y, z):
    """Physical selector, segmented indicator, vents and a recessed drum."""
    b = s.box
    b('Foot', 'iron', x, y + 0.133, 0.94, 0.349, 0.31, 0.135, 0.012)
    b('Bridge module', 'frame', x, y + 0.131, z, 0.383, 0.329, 0.286, 0.024)
    b('Faceplate', 'kick', x, y - 0.038, z, 0.328, 0.032, 0.238, 0.009)
    b('Lens well', 'seal', x, y - 0.061, z + 0.052, 0.291, 0.029, 0.079, 0.008)
    for j in range(6):
        mat = ('read', 'lamp', 'lamp', 'band', 'iron', 'iron')[j]
        b('Range flag', mat, x + (j - 2.5) * 0.044, y - 0.078, z + 0.052, 0.031, 0.012, 0.045, 0.003)
    for j in range(3):
        b('Louvre', 'iron', x + 0.061, y - 0.061, z - 0.024 - j * 0.027, 0.151, 0.016, 0.014, 0.002)
    s.knob('Base', 'iron', x - 0.084, y - 0.082, z - 0.05, 0.049, 0.034, 16)
    s.knob('Wheel', 'rim', x - 0.084, y - 0.111, z - 0.05, 0.036, 0.033, 16)
    s.knob('Grip', 'belt', x - 0.084, y - 0.115, z - 0.05, 0.029, 0.007, 16)


def return_cabinet(parent, side):
    """Clad the low, squared-off plenum at the end of each watch station."""
    s = Section(parent, 'Return cabinet', (side * 2.9, 7.948, 0))
    s.frame @= Matrix.Rotation(side * 0.202, 4, 'Z')
    b = s.box
    b('Foot', 'iron', 0, 0, 0.069, 0.837, 1.065, 0.122, 0.018)
    b('Lining', 'belt', 0, 0.012, 0.383, 0.818, 1.036, 0.602, 0.021)
    b('Frame', 'frame', 0, 0.028, 0.704, 0.863, 1.102, 0.127, 0.027)
    b('Service rim', 'alloy', 0, 0.551, 0.345, 0.767, 0.083, 0.593, 0.017)
    b('Return', 'seal', 0, 0.594, 0.349, 0.694, 0.046, 0.536, 0.012)
    for j in range(8):
        b('Fin', 'grate', 0, 0.625, 0.135 + j * 0.061, 0.632, 0.073, 0.029, 0.005)
    b('Tie', 'iron', 0, 0.659, 0.35, 0.042, 0.022, 0.507, 0.004)
    # The top slopes toward the centre aisle.
    lid = Section(parent, 'Filter access', (side * 2.9, 7.948, 0.837))
    lid.frame @= Matrix.Rotation(side * 0.202, 4, 'Z') @ Matrix.Rotation(-side * 0.109, 4, 'Y')
    lid.box('Shell', 'iron', 0, 0.044, -0.032, 0.901, 1.006, 0.148, 0.025)
    lid.box('Insert', 'hull', 0, 0.044, 0.053, 0.824, 0.945, 0.037, 0.014)
    lid.box('Label', 'ruby', 0, 0.437, 0.075, 0.802, 0.11, 0.017, 0.004)
    lid.box('Slide', 'seal', 0, 0.093, 0.076, 0.548, 0.337, 0.018, 0.007)
    for j in (-1, 0, 1):
        lid.box('Vent', 'grate', 0, 0.093 + 0.102 * j, 0.094, 0.483, 0.052, 0.035, 0.006)
    lid.box('Well', 'belt', 0, -0.247, 0.076, 0.272, 0.105, 0.026, 0.008)
    lid.box('Catch', 'rim', 0, -0.244, 0.096, 0.214, 0.036, 0.036, 0.006)
    cheek = Section(parent, 'Filter seal')
    cheek.frame = s.frame @ Matrix.Rotation(side * pi / 2, 4, 'Z')
    # A guard over the intake protects the duct where boots pass it.
    cheek.box('Bezel', 'alloy', 0, 0.417, 0.381, 0.921, 0.067, 0.483, 0.023)
    cheek.box('Throat', 'seal', 0, 0.445, 0.381, 0.82, 0.05, 0.376, 0.018)
    for j in range(5):
        cheek.box('Vane', 'grate', 0, 0.478, 0.238 + 0.069 * j, 0.772, 0.059, 0.032, 0.006)
    cheek.box('Tie', 'belt', 0, 0.502, 0.378, 0.048, 0.028, 0.379, 0.006)
    for a in (-1, 1):
        cheek.bolt(0.434 * a, 0.451, 0.224)

    # Rolled fascia on the raised shelf leading into the original rib.
    b('Shelf edge', 'frame', side * 0.907, -0.51, 0.784, 1.081, 0.134, 0.204, 0.017)
    b('Bead', 'alloy', side * 0.907, -0.583, 0.871, 1.058, 0.037, 0.037, 0.004)
    b('Stripe', 'ruby', side * 0.907, -0.587, 0.78, 1.014, 0.038, 0.111, 0.008)
    # A sloping inlet meets the filter at the end of each watch desk.
    heel = [
        (-1.454, -0.006),
        (-1.421, 0.063),
        (-1.167, 0.135),
        (-0.918, 0.289),
        (-0.732, 0.521),
        (-0.653, 0.704),
        (-0.487, 0.746),
        (-0.407, 0.622),
        (-0.407, -0.006),
    ]
    s.profile('Scoop', 'alloy', heel, -0.404, 0.404, 0.021, across=True)
    for hand in (-1, 1):
        x = hand * 0.354
        s.profile(
            'Cheek',
            'belt',
            [(y, z + 0.028 if z > 0 else z) for y, z in heel],
            x - 0.059,
            x + 0.059,
            0.017,
            across=True,
        )
    ramp_light(s, heel[1:6], 0.243)


# The return takes over from the sloping desk at the end of the handrail.
RETURN_START = 1.66
BANK_ANGLE = radians(78.3)


def pilot_return(s, side):
    """Return from the angled desk to the bow. Rounded end caps echo the cockpit glazing."""
    b = s.box
    x = -side * 2.462
    b('End frame', 'belt', x, -1.459, 0.572, 1.564, 0.149, 0.689, 0.022)
    b('Undertray', 'iron', x, -1.486, 0.31, 1.578, 0.149, 0.146, 0.012)
    b('Task light', 'read', x, -1.503, 0.233, 1.234, 0.068, 0.024, 0.005)
    b('Service hatch', 'hull', x, -1.553, 0.583, 1.513, 0.057, 0.441, 0.022)
    b('Red trim', 'ruby', x, -1.589, 0.75, 1.459, 0.035, 0.076, 0.009)
    b('Bead', 'rim', x, -1.56, 0.861, 1.568, 0.068, 0.033, 0.006)
    b('Buffer', 'frame', x, -1.548, 0.889, 1.582, 0.099, 0.077, 0.014)
    for j in range(3):
        u = x + (j - 1) * 0.473
        b('Air return', 'iron', u, -1.586, 0.54, 0.429, 0.041, 0.219, 0.009)
        for k in range(3):
            b('Louvre', 'seal', u, -1.609, 0.483 + k * 0.056, 0.367, 0.013, 0.027, 0.003)
    # Carry the return down to the footing, behind the removable vent panel.
    b('Service trunk', 'iron', -side * 2.914, -0.403, 0.45, 2.516, 0.868, 0.84, 0.018)
    b('Hatch recess', 'seal', x, -1.195, 0.552, 1.55, 0.453, 0.599, 0.014)
    # A recessed bank of trim wheels set into the forward half of the ledge.
    x -= side * 0.268
    b('Bed', 'iron', x, -0.91, 0.962, 0.667, 0.479, 0.032, 0.008)
    b('Inset', 'kick', x, -0.91, 0.976, 0.619, 0.428, 0.027, 0.008)
    for j in range(3):
        u = x + (j - 1) * 0.183
        b('Socket', 'seal', u, -0.93, 0.989, 0.126, 0.274, 0.02, 0.006)
        b('Switch', 'ruby' if j == 1 else 'alloy', u, -0.931, 1.015, 0.093, 0.154, 0.057, 0.012)
        b('Marker', 'read' if j == 0 else 'iron', u, -0.751, 0.991, 0.094, 0.041, 0.016, 0.004)


def demister(parent, sign):
    """One worktop from the diagonal side bank to the base of the forward window."""
    # Map the two edges of the angled desk into the bow's local coordinates.
    # The return butts against the glazing plinth at y=-.851. Its entire
    # grille must be on the crew side of that face, including the fasteners.
    c, s = cos(BANK_ANGLE), sin(BANK_ANGLE)

    def edge(run, depth):
        return 4.17 - c * run - s * depth, -5.01 + s * run - c * depth

    outer = 0.333
    sill = (5.01 - 0.851 + c * outer) / s
    boundary = [edge(RETURN_START, outer), edge(sill, outer),
                (1.673, -0.851), (1.673, -1.587),
                edge(3.254, 1.525), edge(RETURN_START, 1.525)]
    cap = Section(parent, 'Window return')
    cap.frame @= Matrix.Rotation(-pi / 2, 4, 'X')
    cap.profile('Return casting', 'belt', [(sign * x, y) for x, y in boundary],
                -0.952, -0.693, 0.018)
    x, y = sign * 2.294, -1.254
    cap.profile('Vent bed', 'seal', outline(0.925, 0.533, 0.071, x, y),
                -0.957, -0.947, 0.003)
    cap.rim('Vent bezel', 'alloy', outline(0.91, 0.515, 0.063, x, y),
            outline(0.766, 0.422, 0.04, x, y), -0.981, -0.954, 0.005)
    for row in range(6):
        blade = cap.box('Louvre', 'grate', x, -0.965, y + (row - 2.5) * 0.062,
                        0.736, 0.03, 0.021, 0.004)
        blade.rotation_euler.x += 0.38
    for hand in (-1, 1):
        for offset in (-0.161, 0.161):
            u = x + hand * 0.417
            cap.knob('Captive fastener', 'rim', u, -0.985, y + offset, 0.014, 0.008, 12)
            cap.knob('Hex recess', 'seal', u, -0.986, y + offset, 0.006, 0.002, 6)


def instrument_bed(parent, s, kind, side):
    """Full desk carcasses. The underside steps back for the operators' knees."""
    b = s.box
    if kind == 'bow':
        # The centre notch is open all the way up to the raised nose console.
        b('Pilots bulkhead', 'belt', 0, -0.374, 0.482, 5.954, 0.954, 1.022, 0.036)
        b('Bow trunk', 'frame', 0, -0.601, 0.846, 3.332, 0.635, 0.164, 0.019)
        b('Bellmouth', 'iron', 0, -0.944, 0.572, 0.896, 0.258, 0.732, 0.032)
        b('Intake', 'seal', 0, -1.076, 0.541, 0.795, 0.039, 0.483, 0.017)
        s.rim(
            'Collar',
            'ruby',
            outline(0.861, 0.566, 0.083, 0, 0.541),
            outline(0.684, 0.407, 0.047, 0, 0.541),
            -1.124,
            -1.054,
            0.009,
        )
        s.rim(
            'Lip',
            'rim',
            outline(0.706, 0.428, 0.05, 0, 0.541),
            outline(0.648, 0.371, 0.036, 0, 0.541),
            -1.133,
            -1.087,
            0.005,
        )
        for j in range(7):
            b('Fin', 'grate', 0, -1.102, 0.388 + j * 0.051, 0.658, 0.049, 0.021, 0.004)
        # Bridge the bevel between the bow desk and the sloping side runs.
        for sign in (-1, 1):
            p = [(-1.602, 0.652), (-1.602, 0.702), (-0.98, 0.902), (-0.665, 0.914), (-0.665, 0.634)]
            x = sign * 1.071
            s.profile('Pilot desk', 'belt', p, x - 0.603, x + 0.603, 0.014, across=True)
            b('Cross support', 'iron', sign * 1.745, -1.148, 0.362, 0.306, 0.829, 0.698, 0.037)
            b('Trim', 'ruby', sign * 1.745, -1.56, 0.375, 0.309, 0.108, 0.524, 0.018)
            demister(parent, sign)
            bank = Section(parent, 'Pilot board', (sign * 1.443, -1.284, 0.815), 18.55)
            bank.box('Lamp rail', 'frame', 0, 0, -0.011, 0.389, 0.633, 0.093, 0.008)
            for j in (-1, 0, 1):
                bank.box('Slat', 'white', 0.097 * j, 0, 0.044, 0.071, 0.501, 0.031, 0.006)
        return
    wing = kind == 'wing'
    y = -0.877 if wing else -1.534
    span = 6.603 if wing else 9.063
    # End the full sloping section at the service hatch. The base and
    # window sill continue behind it, with separate lengths below.
    ends = (-span / 2, span / 2) if wing else sorted((-side * RETURN_START, side * span / 2))
    s.profile(
        'Desk casting',
        'belt',
        [
            (y, 0.652),
            (y, 0.697),
            (y + 0.533, 0.893),
            (-0.108, 0.907),
            (0.118, 0.876),
            (0.118, 0.071),
            (y + 0.573, 0.071),
            (y + 0.548, 0.432),
            (y + 0.393, 0.637),
        ],
        *ends,
        0.014,
        across=True,
    )
    b('Sill', 'iron', 0, -0.129, 0.925, span, 0.421, 0.144, 0.019)
    # Recess the toe rail beneath both pilot returns, where the crew have
    # fallen. Keep its rear face seated beneath the main casting.
    inset = 0 if wing else 0.21
    b('Footing', 'iron', 0, y + 0.601 + inset, 0.066, span, 0.298, 0.144, 0.019)
    b('Rub strip', 'alloy', 0, y + 0.449 + inset, 0.104, span - 0.06, 0.041, 0.05, 0.009)
    if wing:
        for sign in (-1, 1):
            # Carry the cabinet ends behind the outer operators' heels.
            b('Service end', 'kick', sign * 3.044, -0.461, 0.353, 0.411, 0.327, 0.674, 0.046)
            b('Corner shoe', 'plate', sign * 3.043, -0.516, 0.699, 0.456, 0.642, 0.134, 0.029)
    else:
        # One live two-up horizontal monitor and two strips flank the native
        # raised scopes. Recess their backs into the work surface.
        s.profile(
            'Plot wedge',
            'iron',
            [(-1.54, 0.655), (-1.54, 0.877), (-0.94, 0.912), (-0.94, 0.81)],
            side * 1.17 - 0.611,
            side * 1.17 + 0.611,
            0.011,
            across=True,
        )
        b('Plot trim', 'frame', side * 1.17, -1.543, 0.781, 1.18, 0.03, 0.127, 0.011)
        for j in range(7):
            b(
                'Signal',
                'lamp' if j in (1, 4) else 'rim',
                side * (0.729 + j * 0.08),
                -1.561,
                0.806,
                0.052,
                0.023,
                0.029,
                0.004,
            )
        for x in (0.376, 3.817):
            field = Section(parent, 'Hand light', (x * side, -1.248, 0.821), 20.43)
            field.box('Housing', 'iron', 0, 0, -0.002, 0.403, 0.563, 0.069, 0.012)
            for j in (-1, 0, 1):
                lens = field.box('Diffuser', 'lens', j * 0.109, 0, 0.04, 0.081, 0.437, 0.017, 0.004)
                fit_lens(lens, 1, 0)
        b('Aft support', 'frame', side * 4.258, -1.117, 0.447, 0.585, 0.777, 0.871, 0.039)
        b('Undertray', 'iron', side * 3.047, -0.847, 0.803, 2.877, 0.61, 0.189, 0.031)
    for j in range(5):
        x = (j - 2) * span / 5
        b('Stiffener', 'iron', x, y + 0.523, 0.344, 0.086, 0.198, 0.635, 0.012)
        b('Channel', 'ruby', x, y + 0.404, 0.391, 0.082, 0.054, 0.429, 0.008)


def bank(parent, kind, side=1):
    """Use the measured shallow wing, angled bank and square bow profiles."""
    main = kind == 'bank'
    wing = kind == 'wing'
    w, depth, count, y, rail, n = {
        'bank': (8.083, 1.229, 5, -1.54, 6.412, 5),
        'wing': (5.036, 0.892, 3, -0.876, 5.68, 4),
        'bow': (4.713, 1.121, 3, -1.59, 2.478, 2),
    }[kind]
    s = Section(parent, 'Instrument bay')
    instrument_bed(parent, s, kind, side)
    canopy(s, w, depth, count, {'bank': 9.108, 'wing': 6.67, 'bow': 5.423}[kind])
    if kind == 'bow':
        # Two individual ledges with the gangway open between them.
        for x in (-0.86, 0.86):
            desk(Section(parent, 'Pilot ledge', (x, 0, 0)), 0.75, y, 1)
    else:
        if main:
            rail = 4.029 - RETURN_START
        lip = Section(parent, 'Desk edge', (side * (4.029 - rail / 2) if main else 0, 0, 0))
        desk(lip, rail, y, n)
    b = s.box
    # The recess between the equipment and the sill shelters the wiring run.
    if wing:
        # The glass nearly touches the screens on the shallow wing desk.
        coupler(s, 0, -0.392, 1.128)
        for x in (-2.196, 2.196):
            coupler(s, x, -0.398, 1.128)
        return
    length = 6.933 if main else 3.35
    b('Cable trough', 'belt', 0, -0.19, 0.953, length, 0.319, 0.142, 0.013)
    b('Top cover', 'ruby', 0, -0.194, 1.021, length, 0.268, 0.051, 0.009)
    b('Rub rail', 'rim', 0, -0.34, 1.022, length, 0.035, 0.043, 0.006)
    if main:
        pilot_return(s, side)
        for x in (0.311, 2.027, 3.72):
            coupler(s, x * side, -0.749, 1.119)
    else:
        coupler(s, 0, -0.835, 1.122)
        for x in (-1.45, 1.45):
            coupler(s, x, -0.781, 1.115)


ASSEMBLIES = [
    ('FilterCabinets', lambda parent: [return_cabinet(parent, sign) for sign in (-1, 1)]),
    ('TrunkArch', pressure_arch),
    ('BowDesk', lambda parent: bank(parent, 'bow')),
    ('RightDesk', lambda parent: bank(parent, 'bank')),
    ('LeftDesk', lambda parent: bank(parent, 'bank', -1)),
    ('WingDesk', lambda parent: bank(parent, 'wing')),
]
