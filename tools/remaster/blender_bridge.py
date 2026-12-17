"""Bridge kit. The recessed helm, lateral plots and forward glass are existing landmarks."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_bridge_shell import ASSEMBLIES as SHELL
from blender_diffuser import fit_lens
from blender_export import export
from blender_flight import ASSEMBLIES as FLIGHT
from blender_headwall import Section
from blender_passage import outline
from blender_republic import library
from blender_watch_bay import ASSEMBLIES as BAYS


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

    # The transverse landing between these doors is part of the new hull.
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
    # The control coaming is narrower than the compartment below.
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
        # The centre of the port ledge is the landing for the well ladder.
        # Continue its tread pattern up to the deck, between the two vents.
        if sign < 0:
            plate('iron', -0.91, -0.596, 11.023, 11.351, 0.007, 0.005)
            for i in range(6):
                u = -0.647 - i * 0.042
                plate('seal', u - 0.011, u + 0.011, 11.052, 11.322, 0.011, 0.002)
            for y in (10.975, 11.399):
                plate('bone', -0.846, -0.597, y - 0.017, y + 0.017, 0.007, 0.003)
        for y in ((9.84, 12.17) if sign < 0 else (9.84, 11.0, 12.17)):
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

    # The older red islands at the consoles are inset anti-slip mats.
    # Leave the polished traffic lanes, grilles and the entire well exposed.
    for side in (-1, 1):
        for x, y, w, d in (
            (3.486, 3.054, 1.762, 2.683),
            (3.369, 5.224, 1.546, 1.395),
            (1.504, 7.453, 0.774, 2.295),
            (1.493, 10.956, 0.777, 3.813),
            (1.489, 14.456, 0.79, 1.346),
        ):
            for label, mat, inset, base, top in (
                ('Sill', 'iron', 0, 0.002, 0.014),
                ('Tread', 'matting', 0.042, 0.012, 0.018),
            ):
                a, h = w / 2 - inset, d / 2 - inset
                points = [
                    (a - 0.136, h),
                    (a, h - 0.136),
                    (a, -h + 0.136),
                    (a - 0.136, -h),
                    (-a + 0.136, -h),
                    (-a, -h + 0.136),
                    (-a, h - 0.136),
                    (-a + 0.136, h),
                ]
                trim.profile(label, mat, [(side * x + u, v - y) for u, v in points], base, top, 0.002)


def vault(parent):
    """The transverse frame separates the watch gallery from the conning well."""
    s = Section(parent, 'Deckhead')
    b = s.box
    # Break the fore-and-aft stringers at the deep red frame. The aft end
    # carries the projection gallery. The narrower forward run feeds the helm.
    for aft, fore, stations, helm in ((-0.71, 6.62, 4, False), (8.26, 18.17, 6, True)):
        length = fore - aft
        mid = (fore + aft) / 2
        pitch = length / stations
        b('Duct roof', 'iron', 0, mid, 3.818, 3.963, length, 0.267, 0.013)
        b('Centre keel', 'belt', 0, mid, 3.586, 1.051, length, 0.325, 0.013)
        for side in (-1, 1):
            x = side * 0.905
            b('Air return', 'seal', x, mid, 3.653, 0.893, length, 0.258, 0.018)
            for dx in (0.519, 1.302):
                b('Spar', 'alloy', side * dx, mid, 3.512, 0.094, length, 0.422, 0.012)
                b('Welt', 'rim', side * dx, mid, 3.298, 0.063, length, 0.052, 0.008)
            # Slotted return in the shadow of the lower stringer.
            for k in range(4):
                b('Duct vane', 'iron', side * (0.619 + 0.188 * k), mid, 3.519, 0.073, length, 0.112, 0.014)
            b('Keel bead', 'rim', side * 0.336, mid, 3.362, 0.047, length, 0.156, 0.007)
            b('Beam web', 'oxide', side * 1.591, mid, 3.427, 0.508, length, 0.628, 0.028)
            b('I beam', 'frame', side * 1.592, mid, 3.143, 0.637, length, 0.172, 0.021)
            b('Inboard shoe', 'alloy', side * 1.32, mid, 3.067, 0.092, length, 0.087, 0.01)
            b('Outboard shoe', 'rim', side * 1.862, mid, 3.064, 0.073, length, 0.064, 0.008)
            b('Red skin', 'ruby', side * 1.586, mid, 3.065, 0.426, length, 0.069, 0.009)
        for i in range(stations):
            y = aft + (i + 0.5) * pitch
            # One clipped panel per central service opening. The amber pair
            # belongs to the sunk helm and is visible along its two sightlines.
            b('Spine plate', 'hull', 0, y, 3.41, 0.586, pitch - 0.034, 0.15, 0.015)
            if helm and i == 1:
                for side in (-1, 1):
                    x = side * 0.187
                    b('Conning lamp', 'iron', x, y, 3.288, 0.367, 0.854, 0.169, 0.023)
                    b('Reflector', 'band', x, y, 3.215, 0.313, 0.786, 0.093, 0.011)
                    for j in (-1, 0, 1):
                        b('Amber lens', 'lamp', x, y + j * 0.223, 3.166, 0.239, 0.183, 0.041, 0.006)
            else:
                b('Rebate', 'kick', 0, y, 3.33, 0.362, pitch - 0.413, 0.047, 0.014)
            for side in (-1, 1):
                x = side * 0.904
                # Each full cassette can be withdrawn between the transverse ties.
                b('Louvre backing', 'belt', x, y, 3.488, 0.709, pitch - 0.169, 0.055, 0.007)
                for j in range(12):
                    b(
                        'Louvre',
                        'alloy',
                        x,
                        y + (j - 5.5) * (pitch - 0.234) / 12,
                        3.447,
                        0.689,
                        0.043,
                        0.075,
                        0.005,
                    )
                for j in (-1, 1):
                    b('End plate', 'kick', x, y + j * (pitch / 2 - 0.054), 3.419, 0.708, 0.081, 0.235, 0.009)
                b('Clip', 'plate', side * 1.592, y - pitch / 2 + 0.057, 3.089, 0.663, 0.101, 0.17, 0.012)
                # Protected downlights along the inside of each girder. Leave
                # a long unlit interval between the two crew positions.
                for j in (-1, 1):
                    at = y + j * 0.203 * pitch
                    b('Light trap', 'seal', side * 1.582, at, 3.024, 0.288, pitch * 0.394, 0.057, 0.012)
                    lens = b(
                        'Inset lens', 'lens', side * 1.582, at, 2.994, 0.161, pitch * 0.357, 0.032, 0.006
                    )
                    fit_lens(lens, 1, 0)
                # The shell tapers along its length. Each frame ends in the
                # canopy above the glass instead of poking through the window.
                far = 7.23 - 0.207 * y
                end = far - (1.53 if helm else 1.139)
                start = 1.792
                edge = max(end - 0.461, start + 0.219)
                path = [
                    (start, 3.517),
                    (edge, 3.517),
                    (edge + 0.157, 3.493),
                    (edge + 0.306, 3.425),
                    (edge + 0.449, 3.302),
                    (edge + 0.554, 3.145),
                    (far + 0.261, 3.145),
                    (far + 0.261, 3.897),
                    (start, 3.897),
                ]
                s.profile(
                    'Pressed liner',
                    'hull',
                    [(side * u, z) for u, z in path],
                    y - pitch / 2 + 0.007,
                    y + pitch / 2 - 0.007,
                    0.014,
                )
                span = edge - start
                if span > 0.705:
                    pos = side * (start + span * 0.52)
                    b('Panel joint', 'belt', pos, y, 3.52, span * 0.79, pitch - 0.314, 0.055, 0.017)
                    b(
                        'Insulated skin',
                        'locker',
                        pos,
                        y,
                        3.491,
                        span * 0.79 - 0.058,
                        pitch - 0.37,
                        0.064,
                        0.016,
                    )
                    # Narrow paired intakes above each outboard station.
                    for j in (-1, 1):
                        b(
                            'Slot',
                            'iron',
                            pos,
                            y + j * 0.108,
                            3.457,
                            min(0.705, span * 0.558),
                            0.09,
                            0.043,
                            0.012,
                        )
                        b(
                            'Inlet',
                            'seal',
                            pos,
                            y + j * 0.108,
                            3.437,
                            min(0.629, span * 0.469),
                            0.051,
                            0.016,
                            0.004,
                        )
                if i:
                    # Radial knees tie the sloping outside coaming to the
                    # straight girders. The full bulkhead takes the end loads.
                    join = end + 0.175
                    shape = [
                        (1.745, 3.204),
                        (1.99, 3.208),
                        (2.237, 3.332),
                        (join - 0.377, 3.332),
                        (join - 0.217, 3.269),
                        (join + 0.084, 2.991),
                        (join + 0.344, 2.991),
                        (join + 0.344, 3.703),
                        (1.745, 3.703),
                    ]
                    if join > 2.705:
                        for label, mat, w, drop in (
                            ('Knee', 'iron', 0.213, 0),
                            ('Flange', 'kick', 0.152, 0.03),
                        ):
                            s.profile(
                                label,
                                mat,
                                [(side * u, z - drop) for u, z in shape],
                                y - pitch / 2 - w / 2,
                                y - pitch / 2 + w / 2,
                                0.013,
                            )
    # Continuous high skin over the joint. The pressure rib closes below.
    b('Frame backing', 'iron', 0, 7.451, 3.726, 12.22, 1.907, 0.434, 0.024)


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
    back.profile('Return', 'kick', outline(0.439, 0.619, 0.073, 0, 0.346), -0.099, -0.078, 0.008)
    back.profile('Inset', 'iron', outline(0.316, 0.373, 0.057, 0, 0.283), -0.108, -0.091, 0.006)
    back.profile('Casing', 'ruby', outline(0.288, 0.338, 0.044, 0, 0.283), -0.123, -0.1, 0.007)
    for j in range(4):
        back.box('Slot', 'frame', 0, -0.126, 0.211 + 0.037 * j, 0.158, 0.011, 0.019, 0.004)
    back.box('Badge', 'rim', 0, -0.131, 0.386, 0.104, 0.019, 0.032, 0.003)
    back.box('Harness slot', 'seal', 0, -0.099, 0.558, 0.267, 0.025, 0.047, 0.009)
    back.box('Release', 'ruby', 0, -0.115, 0.558, 0.163, 0.016, 0.024, 0.003)
    for i in (-1, 1):
        back.box('Rib', 'alloy', i * 0.174, -0.104, 0.275, 0.018, 0.024, 0.321, 0.006)
        back.box('Wing', 'oxide', i * 0.209, 0.025, 0.36, 0.074, 0.106, 0.514, 0.028)
    for j in range(3):
        back.box('Upholstery', 'claret', 0, 0.044, 0.168 + j * 0.152, 0.359, 0.125, 0.15, 0.031)
    back.box('Headrest', 'oxide', 0, 0.043, 0.629, 0.434, 0.174, 0.156, 0.043)


def scope(parent, width, height, rake):
    """Seat an open two-piece surround around the native luminous screen."""
    s = Section(parent, 'Bridge repeater', rake=rake)
    s.profile('Receiver', 'frame', outline(width + 0.076, height + 0.075, 0.056), 0.012, 0.172, 0.009)
    s.box('Trunk', 'belt', 0, 0.098, -height / 2, width * 0.862, 0.154, 0.159, 0.019)
    s.box('Hood', 'iron', 0, 0.089, height / 2 + 0.023, width + 0.034, 0.151, 0.048, 0.008)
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


def chart_terminal(parent, signal):
    """Compact angled repeater above the keys, below the shared projection."""
    controls(parent, 23.94, 0.778, 0.657)
    # A tapered foot sits on the same rake as the keyboard. The sightline
    # between operators stays clear above the low hood.
    foot = Section(parent, 'Chart terminal')
    foot.profile('Wedge', 'iron', [(0.038, -0.019), (0.32, 0.106),
                 (0.32, 0.203), (0.133, 0.203), (0.038, 0.083)],
                 -0.338, 0.338, 0.009, across=True)
    face = Section(parent, 'Chart repeater', (0, 0.122, 0.209), -23)
    b = face.box
    b('Case', 'frame', 0, 0.041, 0, 0.716, 0.112, 0.351, 0.023)
    b('Rim', 'alloy', 0, -0.014, 0, 0.686, 0.024, 0.326, 0.011)
    b('Bezel', 'seal', 0, -0.029, 0, 0.661, 0.018, 0.306, 0.008)
    b('Glass', signal, -0.044, -0.04, 0, 0.527, 0.009, 0.263, 0.002, artwork=True)
    b('Hood', 'iron', 0, -0.025, 0.171, 0.679, 0.114, 0.023, 0.005)
    for i in range(4):
        b('Range', 'read' if i == 1 else 'belt', 0.273, -0.05, 0.113 - 0.041 * i,
          0.067, 0.038, 0.022, 0.003)
    face.knob('Dial', 'rim', 0.273, -0.075, -0.081, 0.041, 0.043, 16)
    face.knob('Grip', 'iron', 0.273, -0.082, -0.081, 0.032, 0.011, 16)
    b('Index', 'locker', 0.273, -0.085, -0.064, 0.005, 0.008, 0.019, 0.001)


ASSEMBLIES = [
    *SHELL,
    *BAYS,
    *FLIGHT,
    ('ChartCourse', lambda parent: chart_terminal(parent, 'orbit')),
    ('ChartLoad', lambda parent: chart_terminal(parent, 'meter')),
    ('ChartKeys', lambda parent: controls(parent, 23.94, 1.026, 0.657)),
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
