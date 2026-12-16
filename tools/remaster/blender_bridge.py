"""Bridge kit. The recessed helm, lateral plots and forward glass are existing landmarks."""

import sys
from math import atan
from pathlib import Path

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_passage import outline
from blender_republic import library


def floor(parent):
    """Lay fitted treads between fixed furniture and around the sunken helm."""
    s = Section(parent, 'Flight deck')

    def plate(slot, x0, x1, a, b, z=0.003, edge=0.006):
        s.box('Plate', slot, (x0 + x1) / 2, (a + b) / 2, z - 0.044, x1 - x0, b - a, 0.088, edge)

    def lane(x0, x1, a, b, count, slot, marked=False):
        plate('seal', x0, x1, a, b, -0.027, 0.002)
        size = (b - a) / count
        for i in range(count):
            y = a + i * size
            plate(slot, x0 + 0.007, x1 - 0.007, y + 0.006, y + size - 0.006)
            if marked:
                for x in (x0 + 0.096, x1 - 0.096):
                    plate('iron', x - 0.044, x + 0.044, y + 0.064, y + 0.16, 0.006, 0.004)
                    plate('alloy', x - 0.024, x + 0.024, y + 0.108, y + 0.118, 0.008, 0.001)
                if i % 2:
                    x = (x0 + x1) * 0.5
                    plate('belt', x - 0.194, x + 0.194, y + size - 0.19, y + size - 0.058, 0.005)
                    plate('rim', x - 0.104, x + 0.104, y + size - 0.151, y + size - 0.088, 0.009)
                    plate('seal', x - 0.077, x + 0.077, y + size - 0.136, y + size - 0.105, 0.012)

    # Match the two offset doors. Leave the transverse stock step intact.
    for sign in (-1, 1):
        for i in range(7):
            x0, x1 = sorted([sign * i * 1.456, sign * (i + 1) * 1.456])
            lane(x0, x1, -10.69, -1.65, 7, 'walk' if i in (2, 3) else 'deck', i in (1, 3, 4))
        for x in (2.913, 5.824):
            for j in range(7):
                y = -10.69 + (j + 0.5) * 9.04 / 7
                xx = sign * x
                plate('oxide', xx - 0.07, xx + 0.07, y - 0.636, y + 0.636, 0.009)
                plate('rim', xx - 0.041, xx + 0.041, y - 0.613, y + 0.613, 0.012)
                if j in (0, 5, 6):
                    plate('read', xx - 0.023, xx + 0.023, y - 0.423, y + 0.423, 0.015)
    # The upper and lower deck planes never span the open control well.
    # The native control coaming is narrower than the compartment below.
    # Close the shoulders up to its lip and match the clipped aft corners.
    lane(-0.946, 0.946, -0.43, 9.394, 8, 'plate', True)
    lane(-0.946, 0.946, 12.607, 17.932, 5, 'plate', True)
    plate('border', -1.002, 1.002, 9.035, 12.639, -0.978)
    trim = Section(parent, 'Coaming returns', rake=90)
    for sign in (-1, 1):
        x0, x1 = sorted((sign * 0.529, sign * 0.946))
        lane(x0, x1, 9.394, 12.607, 4, 'border')
        trim.profile(
            'Heel',
            'iron',
            [(sign * x, -y) for x, y in ((0.36, 9.375), (0.541, 9.375), (0.541, 9.604), (0.36, 9.423))],
            -0.073,
            0.006,
            0.003,
        )
        x = sign * 0.551
        plate('alloy', x - 0.023, x + 0.023, 9.56, 12.616, 0.009, 0.003)
        for y in (9.84, 11.0, 12.17):
            x = sign * 0.741
            plate('iron', x - 0.114, x + 0.114, y - 0.109, y + 0.109, 0.006, 0.004)
            for j in range(-2, 3):
                v = y + j * 0.035
                plate('seal', x - 0.086, x + 0.086, v - 0.009, v + 0.009, 0.009, 0.002)
        for i in range(3):
            a, b = sorted([sign * (0.946 + 1.206 * i), sign * (0.946 + 1.206 * (i + 1))])
            lane(a, b, -0.43, 17.932, 15, 'walk' if i == 0 else 'deck', i == 0)
        for i, stop in enumerate((13.81, 9.51, 5.21)):
            a, b = sorted([sign * (4.564 + 0.898 * i), sign * (5.462 + 0.898 * i)])
            lane(a, b, -0.43, stop, round(stop), 'border')
        for j in range(15):
            y = -0.43 + (j + 0.5) * 18.362 / 15
            x = sign * 1.047
            plate('oxide', x - 0.083, x + 0.083, y - 0.604, y + 0.604, 0.009)
            plate('ruby', x - 0.034, x + 0.034, y - 0.585, y + 0.585, 0.012)
            if j in (0, 1, 5, 7, 10, 11, 12):
                plate('iron', x - 0.071, x + 0.071, y - 0.261, y + 0.261, 0.018)
                for offset in (-0.15, 0, 0.15):
                    plate(
                        'lamp' if j in (7, 10) else 'white',
                        x - 0.032,
                        x + 0.032,
                        y + offset - 0.057,
                        y + offset + 0.057,
                        0.022,
                        0.002,
                    )


def vault(parent):
    """Taper overhead service runs to follow the three banks of windows."""
    s = Section(parent, 'Bridge services')
    b = s.box
    # A continuous black backing closes shadows around the existing display mounts.
    for i in range(12):
        y = -0.46 + (i + 0.5) * 1.539
        half = 7.49 - 0.206 * y
        b('Crown', 'iron', 0, y, 3.692, 2 * half, 1.539, 0.247, 0.011)
        b('Panel', 'frame', 0, y, 3.467, 2.247, 1.522, 0.311, 0.024)
        b('Shield', 'arch', 0, y, 3.313, 1.918, 1.469, 0.102, 0.017)
        b('Cartridge', 'belt', 0, y, 3.243, 1.146, 1.132, 0.113, 0.016)
        for sign in (-1, 1):
            b('Inset', 'alloy', sign * 0.431, y, 3.177, 0.121, 1.056, 0.062, 0.009)
            b('Conduit', 'rim', sign * 0.802, y, 3.267, 0.057, 1.319, 0.072, 0.011)
            b('Spar', 'belt', sign * 1.255, y, 3.417, 0.428, 1.54, 0.397, 0.017)
            b('Cove', 'seal', sign * 1.269, y, 3.215, 0.341, 1.441, 0.098, 0.009)
            b('Tube', 'slat', sign * 1.269, y, 3.158, 0.182, 1.265, 0.049, 0.011)
            for j in (-1, 0, 1):
                b('Clip', 'rim', sign * 1.269, y + j * 0.497, 3.121, 0.276, 0.029, 0.071, 0.003)
            w = half - 1.58
            b('Headliner', 'pearl', sign * (1.51 + w * 0.5), y, 3.443, w, 1.528, 0.261, 0.014)
            b('Vent frame', 'iron', sign * 1.853, y, 3.305, 0.615, 1.414, 0.134, 0.011)
            for j in range(10):
                b('Fin', 'grate', sign * 1.852, y + 0.132 * (j - 4.5), 3.226, 0.479, 0.071, 0.044, 0.006)
            b('Access', 'locker', sign * 2.819, y, 3.271, 1.12, 1.412, 0.106, 0.017)
            for dy in (-0.465, 0.465):
                b('Lift', 'alloy', sign * 2.838, y + dy, 3.216, 0.455, 0.071, 0.034, 0.006)
        for j in range(5):
            b('Slot', 'seal', 0, y + 0.144 * (j - 2), 3.181, 0.598, 0.041, 0.026, 0.004)
    for sign in (-1, 1):
        angle = sign * atan(0.206)
        for y in (2.9, 12.874):
            length = 6.914 if y < 5 else 9.764
            h = Section(parent, 'View rail', (sign * (6.702 - 0.206 * y), y, 3.021))
            h.frame @= Matrix.Rotation(angle, 4, 'Z')
            h.box('Channel', 'belt', 0, 0, 0.159, 0.621, length, 0.419, 0.022)
            h.box('Paint', 'ruby', -sign * 0.327, 0, 0.117, 0.119, length, 0.191, 0.007)
            h.box('Edge', 'rim', -sign * 0.399, 0, 0.019, 0.082, length, 0.041, 0.006)
            for j in range(5):
                h.box(
                    'Glare strip',
                    'cove',
                    0,
                    (j - 2) * length / 5,
                    -0.056,
                    0.067,
                    length / 5 - 0.119,
                    0.052,
                    0.011,
                )
    for y in (1.069, 5.674, 9.213, 13.36, 16.48):
        width = 2 * (6.686 - y * 0.206)
        b('Brace', 'iron', 0, y, 3.128, width, 0.218, 0.209, 0.021)
        b('Flange', 'rim', 0, y, 3.018, width - 0.075, 0.194, 0.038, 0.006)
        for x in (-1.95, 1.95):
            b('Lock', 'frame', x, y, 3.064, 0.383, 0.286, 0.179, 0.015)


def charts(parent):
    """Hatch lobby. The stock holograms and door motors keep their sweep."""
    s = Section(parent, 'Chartroom')
    b = s.box
    for i in range(5):
        y = -10.69 + (i + 0.5) * 1.804
        b('Backing', 'iron', 0, y, 3.784, 20.445, 1.814, 0.412, 0.006)
        b('Spine', 'oxide', 0, y, 3.426, 2.008, 1.815, 0.325, 0.018)
        for sign in (-1, 1):
            for j in range(5):
                x = sign * (1.948 + j * 1.814)
                b('Headliner', 'hull', x, y, 3.472, 1.793, 1.781, 0.314, 0.024)
                b('Cap', 'locker', x, y, 3.319, 1.517, 1.509, 0.089, 0.009)
                for dy in (-0.477, 0.477):
                    b('Rail', 'alloy', x, y + dy, 3.263, 0.607, 0.081, 0.046, 0.005)
            for x in (2.813, 6.434):
                b('Guide', 'iron', sign * x, y, 3.191, 0.342, 1.796, 0.271, 0.017)
                b('Socket', 'rim', sign * x, y, 3.047, 0.283, 1.575, 0.097, 0.013)
                b('Lens', 'white', sign * x, y, 3.001, 0.157, 1.421, 0.039, 0.006)
            for x in (0.507, 0.752):
                b('Rail', 'alloy', sign * x, y, 3.254, 0.115, 1.805, 0.059, 0.005)
    # Flash guards accent the original chart projection without crossing the glass.
    for side in (-1, 1):
        for y in (-9.921, -2.364):
            b('Header', 'frame', side * 4.661, y, 2.862, 5.593, 0.296, 0.339, 0.023)
            b('Rabbet', 'iron', side * 4.661, y, 2.683, 4.979, 0.239, 0.112, 0.014)
            for j in (-1, 0, 1):
                b('Reflector', 'read', side * 4.661 + j * 1.482, y, 2.625, 1.359, 0.103, 0.032, 0.005)


def seat(parent, *, helm=False):
    """Forward is +Y. The upper shell stays the same on the low helm pedestal."""
    s = Section(parent, 'Seat pedestal')
    z = 0.387 if helm else 0.49
    b = s.box
    ring = Section(parent, 'Seat swivel', (0, 0, 0), 90)
    ring.knob('Base', 'iron', 0, 0.004, 0, 0.223, 0.043, 24)
    ring.knob('Lock', 'rim', 0, 0.044, 0, 0.171, 0.032, 24)
    ring.knob('Slide', 'belt', 0, 0.074, 0, 0.104, z - 0.182, 16)
    for i in (-1, 1):
        b('Stay', 'alloy', i * 0.109, 0.009, z * 0.5, 0.031, 0.185, z - 0.178, 0.009)
    b('Tray', 'belt', 0, 0, z - 0.126, 0.466, 0.476, 0.086, 0.026)
    b('Channel', 'iron', 0, -0.013, z - 0.094, 0.485, 0.528, 0.059, 0.021)
    b('Cushion', 'claret', 0, 0.023, z - 0.045, 0.413, 0.448, 0.097, 0.039)
    for sign in (-1, 1):
        b('Bolster', 'oxide', sign * 0.205, 0.021, z - 0.023, 0.079, 0.471, 0.107, 0.033)
        b('Rail', 'rim', sign * 0.226, 0.008, z - 0.086, 0.047, 0.411, 0.031, 0.006)
        b('Pivot', 'iron', sign * 0.218, -0.188, z + 0.004, 0.047, 0.134, 0.222, 0.016)
    # Back the original sloped status strip under the front edge of each
    # seat, including the two lower seats. Keep the emissive face exposed.
    b('Apron', 'iron', 0, 0.249, z - 0.132, 0.406, 0.103, 0.11, 0.018)
    strip = Section(parent, 'Seat telemetry', (0, 0.321, z - 0.059), -42.85)
    strip.box('Status backing', 'seal', 0, 0, -0.035, 0.408, 0.185, 0.056, 0.008)
    for side in (-1, 1):
        strip.box('Edge guard', 'rim', side * 0.197, 0, -0.007, 0.016, 0.171, 0.026, 0.004)
    strip.box('Sill', 'belt', 0, 0.085, -0.006, 0.382, 0.022, 0.023, 0.004)
    back = Section(parent, 'Crew shell', (0, -0.215, z), 5)
    back.profile('Back', 'frame', outline(0.519, 0.739, 0.102, 0, 0.331), -0.069, 0.012, 0.016)
    back.profile('Frame', 'rim', outline(0.468, 0.644, 0.082, 0, 0.346), -0.083, -0.061, 0.006)
    back.profile('Return', 'locker', outline(0.439, 0.619, 0.073, 0, 0.346), -0.099, -0.078, 0.008)
    back.box('Harness slot', 'seal', 0, -0.099, 0.558, 0.267, 0.025, 0.047, 0.009)
    back.box('Release', 'ruby', 0, -0.115, 0.558, 0.163, 0.016, 0.024, 0.003)
    for i in (-1, 1):
        back.box('Rib', 'alloy', i * 0.125, -0.104, 0.235, 0.023, 0.024, 0.301, 0.006)
        back.box('Wing', 'oxide', i * 0.209, 0.025, 0.36, 0.074, 0.106, 0.514, 0.028)
    for j in range(3):
        back.box('Upholstery', 'claret', 0, 0.044, 0.168 + j * 0.152, 0.359, 0.125, 0.15, 0.031)
    back.box('Headrest', 'oxide', 0, 0.043, 0.629, 0.434, 0.174, 0.156, 0.043)


def scope(parent, width, height, rake):
    """Seat an open two-piece surround around the native luminous screen."""
    s = Section(parent, 'Bridge repeater', rake=rake)
    s.rim(
        'Recess liner',
        'seal',
        outline(width + 0.049, height + 0.046, 0.043),
        outline(width - 0.015, height - 0.014, 0.022),
        -0.016,
        0.009,
        0.003,
    )
    s.rim(
        'Cast bezel',
        'iron',
        outline(width + 0.103, height + 0.098, 0.057),
        outline(width + 0.019, height + 0.018, 0.029),
        -0.041,
        0.023,
        0.007,
    )
    # The hood and two cheeks face the seated operator along local -Y.
    b = s.box
    b('Shade', 'belt', 0, -0.051, height / 2 + 0.032, width + 0.029, 0.107, 0.033, 0.008)
    b('Rolled lip', 'alloy', 0, -0.104, height / 2 + 0.032, width, 0.012, 0.021, 0.004)
    for sign in (-1, 1):
        x = sign * (width / 2 + 0.029)
        b('Cheek', 'frame', x, -0.044, 0, 0.034, 0.043, height - 0.031, 0.006)
        b('Index', 'ruby', x, -0.066, height * 0.14, 0.019, 0.005, height * 0.23, 0.001)
        for z in (-0.35, 0.35):
            s.knob('Stud', 'rim', x, -0.071, height * z, 0.008, 0.009, 8)
        if not rake:
            continue
        x = sign * (width / 2 - 0.056)
        s.knob('Bushing', 'rim', x, -0.056, -height / 2 - 0.028, 0.019, 0.021, 12)
        s.knob('Trim', 'seal', x, -0.078, -height / 2 - 0.028, 0.014, 0.025, 12)
    if not rake:
        return
    z = -height / 2 - 0.029
    b('Selector', 'seal', 0, -0.042, z, 0.193, 0.009, 0.032, 0.003)
    for i, mat in enumerate(('oxide', 'alloy', 'locker', 'ruby', 'alloy')):
        b('Selector key', mat, (i - 2) * 0.035, -0.05, z, 0.029, 0.013, 0.018, 0.002)


def controls(parent, rake, width, depth):
    """The near half of a station, clear of the original lit indicators above."""
    s = Section(parent, 'Navigation keyboard', rake=rake)
    b = s.box
    # Replace the printed lower switch field to the panel seams. The
    # original telltales start at +0.06 along the slope.
    start = -depth / 2
    b('Pan', 'iron', 0, (start + 0.036) / 2, -0.008, width, 0.036 - start, 0.032, 0.007)
    b('Edge', 'alloy', 0, start + 0.009, 0.003, width - 0.01, 0.023, 0.035, 0.005)
    b('Seal', 'seal', 0, -0.14, 0.004, 0.728, 0.217, 0.019, 0.004)
    b('Faceplate', 'locker', 0, -0.14, 0.014, 0.715, 0.197, 0.019, 0.005)
    for side in (-1, 1):
        x = side * 0.19
        b('Vent', 'seal', x, 0.001, 0.009, 0.35, 0.042, 0.011, 0.002)
        for i in range(8):
            b('Vane', 'rim', x + (i - 3.5) * 0.043, 0.001, 0.016, 0.012, 0.039, 0.011, 0.002)
        if width > 0.9:
            b('Fuse cover', 'belt', side * 0.43, -0.12, 0.013, 0.109, 0.252, 0.02, 0.005)
            b('Grip', 'alloy', side * 0.43, -0.195, 0.025, 0.073, 0.021, 0.022, 0.004)
    b('Key bed', 'iron', -0.039, -0.142, 0.024, 0.343, 0.169, 0.012, 0.003)
    for row in range(3):
        for col in range(7):
            mat = 'alloy' if col in (0, 6) else 'belt'
            if row == 0 and col in (2, 3):
                mat = 'oxide'
            if row == 2 and col == 5:
                mat = 'lamp'
            b('Key', mat, -0.177 + 0.046 * col, -0.192 + 0.05 * row, 0.038, 0.039, 0.039, 0.021, 0.003)
    # Three short-travel sliders sit beside the key bed.
    for col in range(3):
        x = 0.18 + col * 0.058
        y = (-0.154, -0.111, -0.139)[col]
        b('Gate', 'seal', x, -0.14, 0.024, 0.033, 0.16, 0.008, 0.002)
        b('Slider', 'alloy', x, y, 0.038, 0.016, 0.031, 0.034, 0.003)
        b('Lever', 'ruby' if col == 2 else 'iron', x, y, 0.059, 0.048, 0.038, 0.019, 0.003)
    # Rotation about X puts the dial spindle perpendicular to the sloped fascia.
    dial = Section(parent, 'Course adjustment', rake=90 + rake)
    dial.knob('Dial ring', 'iron', -0.276, 0.02, 0.14, 0.051, 0.014, 20)
    dial.knob('Dial', 'rim', -0.276, 0.033, 0.14, 0.041, 0.036, 20)
    dial.knob('Grip', 'belt', -0.276, 0.067, 0.14, 0.036, 0.005, 20)
    dial.box('Witness mark', 'locker', -0.276, 0.072, 0.162, 0.007, 0.004, 0.024, 0.001)


ASSEMBLIES = [
    ('FlightKeys', lambda parent: controls(parent, 20.43, 1.002, 0.563)),
    ('ForeKeys', lambda parent: controls(parent, 18.55, 0.763, 0.628)),
    ('FlightScope', lambda parent: scope(parent, 0.628, 0.407, -18.75)),
    ('WingScope', lambda parent: scope(parent, 0.475, 0.275, -21.8)),
    ('ForeScope', lambda parent: scope(parent, 0.733, 0.443, 0)),
    ('FlightDeck', floor),
    ('FlightVault', vault),
    ('FlightChart', charts),
    ('FlightSeat', seat),
    ('FlightHelm', lambda parent: seat(parent, helm=True)),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Bridge.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Supply a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.148)
