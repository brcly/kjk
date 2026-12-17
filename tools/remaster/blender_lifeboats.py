"""Four rescue lanes in Escape.blend. X increases down the ramp, Z is deck height."""

from math import atan, cos, pi, sin, tau

from mathutils import Matrix

from blender_headwall import Section
from blender_passage import tube


def face(parent, name, x, y, z, pitch=0):
    """Local +Y faces the approaching crew. Positive pitch tips the face up."""
    s = Section(parent, name, (x, y, z))
    s.frame @= Matrix.Rotation(pi / 2, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'X')
    return s


def sleeve(s, circle, docked):
    """The boarded pod seals at the mouth. Vacant lanes seal at the outer hull."""
    depth = 0.38 if docked else 2.10
    back = -depth
    s.rim('Pressure hull', 'iron', circle(1.055), circle(0.984), back - 0.04, 0.01)
    rings = [-0.105] if docked else [-0.15, -0.94, -1.73]
    for y in rings:
        s.rim('Compression band', 'belt', circle(1.003), circle(0.925), y - 0.083, y + 0.04)
        s.rim('Seat', 'rim', circle(0.937), circle(0.912), y - 0.073, y - 0.057, 0.003)
        s.rim('Sleeve light', 'guide' if docked else 'cove',
              circle(0.931), circle(0.916), y - 0.042, y + 0.016, 0.003)
    if not docked:
        # Guide rails terminate behind the compression bands.
        for i in range(8):
            rail = Section(s.parts, 'Slide')
            rail.frame = s.frame @ Matrix.Rotation(tau * i / 8, 4, 'Y')
            rail.box('Way', 'frame', 0, -1.05, 0.97, 0.136, 2.04, 0.047, 0.008)
            rail.box('Runner', 'alloy', 0, -1.05, 0.947, 0.053, 2.04, 0.017, 0.004)

    # Each blade follows the neighbouring blade's skew from hub to rim.
    s.profile('Pressure plate', 'seal', circle(1.016), back - 0.075, back)
    s.rim('Stop', 'ruby', circle(0.996), circle(0.84), back - 0.008, back + 0.076)
    s.rim('Stop bead', 'alloy', circle(0.876), circle(0.836), back + 0.067, back + 0.088)
    for i in range(8):
        blade = Section(s.parts, 'Iris')
        blade.frame = s.frame @ Matrix.Rotation(tau * i / 8, 4, 'Y')
        step = tau / 8
        shape = [(r * sin(a), r * cos(a)) for r, a in
                 [(0.191, -0.24), (0.191, step - 0.295)] +
                 [(0.831, 0.007 + (step - 0.014) * j / 8) for j in range(8, -1, -1)]]
        blade.profile('Shutter', 'hatch' if docked else 'frame', shape, back - 0.006, back + 0.043)
        blade.frame @= Matrix.Rotation(step / 2, 4, 'Y')
        blade.box('Catch', 'belt', 0, back + 0.047, 0.721, 0.19, 0.025, 0.065)
        blade.box('Detent', 'rim', 0, back + 0.061, 0.721, 0.133, 0.014, 0.023, 0.003)
        blade.knob('Dog', 'iron', 0, back + 0.072, 0.919, 0.029, 0.017, 8)
    s.knob('Hub', 'belt', 0, back, 0, 0.229, 0.073, 32)
    s.knob('Lock', 'ruby', 0, back + 0.067, 0, 0.202, 0.033, 32)
    s.knob('Boss', 'rim', 0, back + 0.095, 0, 0.114, 0.03, 8)
    s.box('State', 'seal', 0, back + 0.126, 0, 0.16, 0.028, 0.07)
    for i in range(-1, 2):
        s.box('Contact', 'led' if docked else 'oxide', 0.043 * i, back + 0.142, 0,
              0.025, 0.009, 0.038, 0.002)


def collar(parent, docked):
    s = face(parent, 'Pressure coupling', 5.346, 0, 0.598, atan(0.531))

    def circle(r):
        return [(r * cos(tau * i / 64), r * sin(tau * i / 64)) for i in range(64)]

    sleeve(s, circle, docked)
    for name, mat, inner, outer, back, front in [
        ('Socket', 'iron', 0.982, 1.196, -0.018, 0.088),
        ('Throat', 'alloy', 0.962, 1.014, 0.015, 0.131),
        ('Lip seal', 'seal', 0.965, 1.029, 0.128, 0.157),
        ('Clamp track', 'frame', 1.012, 1.176, 0.08, 0.143),
        ('Witness rim', 'rim', 1.163, 1.193, 0.082, 0.162),
    ]:
        s.rim(name, mat, circle(outer), circle(inner), back, front, 0.005)

    # Keep the lower sector smooth at the sill. The lenses show continuity
    # on the occupied coupling, with only pilot lights on empty sleeves.
    for i in range(-2, 7):
        angle = pi * i / 8

        def arc(label, mat, r0, r1, half, z0, z1, angle=angle):
            angles = [angle + half * (j / 4 - 1) for j in range(9)]
            s.profile(
                label,
                mat,
                [
                    (r * cos(a), r * sin(a))
                    for r, seq in ((r0, angles), (r1, reversed(angles)))
                    for a in seq
                ],
                z0,
                z1,
                0.004,
            )

        arc('Clamp shoe', 'hatch', 1.036, 1.152, 0.175, 0.138, 0.174)
        arc('Recess', 'seal', 1.059, 1.128, 0.148, 0.171, 0.182)
        arc(
            'Latch telltale',
            'guide' if docked else 'cove',
            1.076,
            1.111,
            0.134 if docked else 0.048,
            0.179,
            0.19,
        )
        s.knob(
            'Keeper', 'rim', 1.09 * cos(angle + 0.195), 0.14, 1.09 * sin(angle + 0.195), 0.017, 0.012, 10
        )


def canopy(parent, docked):
    """Close the diagonal overhead between the cabin liner and pressure socket."""
    s = face(parent, 'Launch recess', 4.995, 0, 2.25, atan(0.531) - pi / 2)
    b = s.box
    b('Insulation', 'iron', 0, -0.055, 0, 2.48, 0.168, 1.83, 0.014)
    b('Liner', 'locker', 0, 0.035, 0, 2.411, 0.058, 1.754, 0.014)
    b('Service stripe', 'wine', 0, 0.068, 0.427, 2.38, 0.042, 0.48, 0.012)
    b('Luminaire', 'seal', 0, 0.096, 0.435, 1.929, 0.082, 0.287, 0.031)
    for side in (-1, 1):
        b('Tube', 'lens', side * 0.46, 0.14, 0.436, 0.891, 0.029, 0.173, 0.01)
        b('Catch', 'rim', side * 1.086, 0.091, 0.428, 0.068, 0.023, 0.143, 0.005)
        for i in range(6):
            b('Vent', 'iron', side * 0.927, 0.065, -0.173 - i * 0.052, 0.283, 0.02, 0.024, 0.004)
    b('Overhead annunciator', 'belt', 0, 0.08, -0.297, 1.367, 0.098, 0.484, 0.024)
    b('Mask', 'seal', 0, 0.131, -0.297, 1.248, 0.035, 0.387, 0.014)
    for i, slot in enumerate(('orbit', 'meter' if docked else 'plot')):
        b(
            'Launch telemetry',
            slot,
            (i - 0.5) * 0.604,
            0.152,
            -0.297,
            0.567,
            0.016,
            0.314,
            0.004,
            artwork=True,
        )

    brow = face(parent, 'Boarding header', 3.675, 0, 2.742)
    b = brow.box
    b('Header', 'frame', 0, 0, 0, 2.518, 0.392, 0.333, 0.033)
    b('Enamel', 'ruby', 0, 0.191, 0, 2.341, 0.045, 0.26, 0.015)
    b('Rail', 'alloy', 0, 0.196, -0.138, 2.406, 0.066, 0.036, 0.007)
    b('Bank', 'seal', 0, 0.218, 0.008, 1.068, 0.036, 0.154, 0.018)
    for i in range(5):
        slot = 'led' if docked else ('lamp' if i == 2 else 'iron')
        b('Dock status', slot, (i - 2) * 0.197, 0.241, 0.008, 0.155, 0.024, 0.079, 0.009)
    for sign in (-1, 1):
        for i, w in enumerate((0.054, 0.102)):
            b('Registration', 'kick', sign * (0.929 + 0.108 * i), 0.216, 0.008, w, 0.012, 0.185, 0.003)


def socket(parent, docked=False):
    collar(parent, docked)
    canopy(parent, docked)
    s = Section(parent, 'Ramp handholds')
    # Use the ramp pitch for the grip too. Return both ends into the liner
    # so that a sleeve cannot catch on the way through.
    for sign in (-1, 1):

        def at(x, width, sign=sign):
            return (x, width * sign, 0.947 - 0.133 * (x - 1.629))

        panel = [
            (3.195, -0.091),
            (3.195, 1.046),
            (3.477, 1.569),
            (4.503, 1.569),
            (4.707, 1.256),
            (4.707, -0.409),
            (3.39, -0.235),
        ]
        lo, hi = sorted([sign * 1.121, sign * 1.265])
        s.profile('Kick shield', 'hatch', panel, lo, hi, 0.027)
        # Recess the shoe under the shield and carry it down to the sloping deck.
        foot = [(3.147, -0.229), (3.147, -0.052), (3.314, 0.093), (4.703, -0.092), (4.703, -0.436)]
        s.profile('Ramp shoe', 'iron', foot, *sorted((sign * 1.096, sign * 1.32)), 0.013)
        b = s.box
        b(
            'Scuff rail', 'belt', 3.952, sign * 1.11, 0.132, 1.325, 0.056, 0.105, 0.011
        ).rotation_euler.rotate_axis('Y', atan(0.133))
        for x in (3.347, 4.512):
            for z in (0.325, 0.94):
                b('Keeper', 'belt', x, sign * 1.12, z, 0.061, 0.019, 0.029, 0.005)
        b('Reveal', 'iron', 3.943, sign * 1.116, 1.201, 1.018, 0.044, 0.21, 0.015)
        b('Service band', 'wine', 3.943, sign * 1.092, 1.201, 0.972, 0.016, 0.159, 0.006)
        b('Light', 'white', 3.943, sign * 1.078, 1.173, 0.691, 0.016, 0.036, 0.005)
        tube(
            s,
            'Grab bar',
            'rim',
            [
                at(x, w)
                for x, w in [
                    (3.357, 1.137),
                    (3.357, 1.016),
                    (3.39, 0.966),
                    (3.446, 0.943),
                    (4.358, 0.943),
                    (4.414, 0.966),
                    (4.447, 1.016),
                    (4.447, 1.137),
                ]
            ],
            0.032,
            16,
        )
        for x in (3.357, 4.447):
            b('Anchor', 'frame', *at(x, 1.1), 0.162, 0.084, 0.22, 0.022)
            b('Socket', 'iron', *at(x, 1.051), 0.111, 0.06, 0.135, 0.018)
        for x in (3.762, 4.08):
            b('Grip', 'oxide', *at(x, 0.943), 0.3, 0.071, 0.073, 0.025).rotation_euler.rotate_axis(
                'Y', atan(0.133)
            )


def divider(parent):
    """A continuous rib between neighbouring ramps with a recessed service chase."""
    s = Section(parent, 'Load web')
    p = s.profile
    # Sweep the inner edge away from the operator, then return into the header.
    edge = [
        (2.559, -0.17),
        (2.619, 0.23),
        (2.934, 0.78),
        (3.182, 1.109),
        (3.383, 1.527),
        (3.437, 1.924),
        (3.399, 2.214),
        (3.279, 2.534),
        (3.16, 2.728),
        (3.16, 2.978),
    ]
    p(
        'Web',
        'iron',
        edge + [(3.883, 2.978), (4.627, 2.42), (4.848, 1.37), (4.369, -0.392), (3.01, -0.392)],
        -0.374,
        0.374,
        0.023,
    )
    for sign in [-1, 1]:

        def band(name, mat, front, back, width, sign=sign):
            profile = [(x + front, z) for x, z in edge] + [(x + back, z) for x, z in reversed(edge)]
            lo, hi = sorted([sign * (0.396 - width / 2), sign * (0.396 + width / 2)])
            p(name, mat, profile, lo, hi, 0.012)

        band('Flange', 'hatch', -0.048, 0.423, 0.132)
        band('Backing', 'frame', 0.419, 0.619, 0.115)
        band('Wear strip', 'rim', -0.071, -0.036, 0.096)
    b = s.box
    b('Canopy return', 'wine', 3.9, 0, 2.78, 1.02, 0.959, 0.355, 0.024)
    b('Footing', 'border', 2.674, 0, -0.126, 1.661, 0.785, 0.315, 0.032)
    b('Bumper', 'iron', 1.951, 0, 0.054, 0.336, 0.746, 0.132, 0.028)
    b('Shoe', 'rim', 1.785, 0, 0.062, 0.026, 0.645, 0.051, 0.007)
    # Top of the console is set below the original hinged control surface.
    p(
        'Pedestal',
        'frame',
        [(1.927, 0.016), (2.285, 0.632), (2.87, 0.632), (2.865, 0.013)],
        -0.302,
        0.302,
        0.028,
    )
    p(
        'Chin',
        'locker',
        [(1.923, 0.111), (2.233, 0.6), (2.367, 0.6), (2.046, 0.111)],
        -0.254,
        0.254,
        0.009,
    )
    b('Bearing', 'iron', 2.573, 0, 0.614, 0.759, 0.52, 0.05, 0.012)
    p(
        'Riser',
        'seal',
        [(1.95, 0.176), (2.139, 0.474), (2.248, 0.474), (2.056, 0.176)],
        -0.168,
        0.168,
        0.006,
    )
    for i in range(4):
        b('Return grille', 'alloy', 1.957 + 0.038 * i, 0, 0.208 + 0.06 * i, 0.035, 0.302, 0.023, 0.004)
    for sign in [-1, 1]:
        b('Side trim', 'ruby', 2.638, sign * 0.302, 0.328, 0.368, 0.031, 0.451, 0.01)
        for i in range(4):
            b('Slit', 'seal', 2.661, sign * 0.319, 0.234 + 0.055 * i, 0.205, 0.022, 0.022, 0.003)
    p(
        'Feed',
        'belt',
        [(2.794, 0.521), (2.864, 0.942), (3.24, 1.109), (3.067, 0.542)],
        -0.263,
        0.263,
        0.016,
    )


def dispatch(parent, occupied=False):
    """A hooded screen over a physical row of controls, facing into the aisle."""
    mount = Section(parent, 'Console socket')
    mount.profile(
        'Plinth',
        'belt',
        [(2.189, 0.616), (2.186, 0.665), (2.602, 0.976), (2.912, 0.876), (2.914, 0.62)],
        -0.26,
        0.26,
        0.019,
    )
    mount.box('Rear duct', 'iron', 2.866, 0, 0.751, 0.322, 0.402, 0.205, 0.018)
    s = face(parent, 'Release desk', 2.344, 0, 0.895, pi * 0.306)
    b = s.box
    b('Console', 'hatch', 0, 0, 0, 0.823, 0.233, 0.668, 0.044)
    b('Edge', 'wine', 0, 0.111, 0.002, 0.782, 0.061, 0.621, 0.021)
    b('Faceplate', 'iron', 0, 0.148, 0, 0.706, 0.033, 0.559, 0.015)
    b('Bezel', 'seal', 0, 0.168, 0.082, 0.64, 0.048, 0.342, 0.019)
    b(
        'Pressure readout',
        'orbit' if occupied else 'plot',
        -0.075,
        0.193,
        0.082,
        0.449,
        0.014,
        0.268,
        0.004,
        artwork=True,
    )
    for i in range(4):
        b(
            'Stack',
            'led' if occupied and i < 3 else 'belt',
            0.223,
            0.194,
            0.184 - i * 0.068,
            0.103,
            0.017,
            0.033,
            0.004,
        )
    b('Interlock', 'seal', -0.055, 0.17, -0.171, 0.531, 0.04, 0.112, 0.009)
    for i, mat in enumerate(('kick', 'belt', 'lamp', 'kick', 'iron', 'ruby')):
        b('Key', mat, (i - 2.5) * 0.083 - 0.055, 0.196, -0.171, 0.068, 0.042, 0.077, 0.006)
    s.knob('Selector', 'seal', 0.244, 0.159, -0.165, 0.075, 0.044)
    s.knob('Knurl', 'rim', 0.244, 0.199, -0.165, 0.059, 0.045)
    b('Index', 'frame', 0.244, 0.242, -0.165, 0.017, 0.01, 0.091, 0.002)
    for x in (-0.318, 0.318):
        s.bolt(x, 0.164, 0.245)


def end_liner(parent, *, forward):
    """Roll the hull all the way from the landing into the overhead vault.

    The final divider and the blind buttress have different depths. Fit two
    equal pressings between each post and its bulkhead, keeping the fasteners
    and pressure gauges full size on the narrower aft pair.
    """
    side = 1 if forward else -1
    half = 0.912 if forward else 0.639
    s = face(parent, 'Reserve hull', 3.32, 0, 1.49)

    def roll(name, mat, x, width, lo, hi, inset, depth):
        steps = max(3, round(24 * (hi - lo)))
        angles = [(lo + (hi - lo) * i / steps) * pi / 2 for i in range(steps + 1)]
        contour = []
        for r, arc in ((inset, angles), (inset - depth, reversed(angles))):
            contour.extend(((r - 1.39) * cos(a), (1.49 - r) * sin(a)) for a in arc)
        s.profile(name, mat, contour, x - width / 2, x + width / 2, 0.004, across=True)

    roll('Inner frame', 'iron', 0, 2 * half + 0.038, -1, 1, 0, 0.156)
    for sign in (-1, 1):
        x = sign * half * 0.5
        for lo, hi, mat in ((-1, -0.73, 'kick'), (-0.724, -0.229, 'hull'),
                            (-0.222, 0.222, 'ruby'), (0.229, 0.724, 'hull'),
                            (0.73, 1, 'pearl')):
            roll('Hull pressing', mat, x, half - 0.013, lo, hi, 0.047, 0.059)
        b = s.box
        b('Waist rail', 'arch', x, -1.284, 0, half - 0.012, 0.186, 0.414, 0.028)
        b('Light well', 'seal', x, -1.184, 0.052, half - 0.034, 0.042, 0.198, 0.014)
        b('Strip', 'white', x, -1.158, 0.055, half - 0.085, 0.024, 0.106, 0.007)
        b('Lip', 'rim', x, -1.189, -0.165, half - 0.044, 0.029, 0.021)
        for dx in (-0.37 * half, 0.37 * half):
            s.bolt(x + dx, -1.192, -0.105)
        # These instruments sit below the strip on separate tangent planes.
        # The old panel sat at ankle height and faced the ceiling.
        for top in (-1, 1):
            a = 0.691 * top
            panel = face(parent, 'Reserve station', 3.32 + 1.343 * cos(a),
                         x, 1.49 + 1.443 * sin(a), -a)
            p = panel.box
            w = half - 0.112
            p('Gasket', 'seal', 0, 0, 0, w, 0.072, 0.452, 0.026)
            p('Pressing', 'locker', 0, 0.035, 0, w - 0.033, 0.041, 0.411, 0.018)
            if top > 0:
                p('Intake', 'iron', 0, 0.059, 0, w - 0.142, 0.026, 0.233, 0.012)
                for i in range(5):
                    p('Blade', 'rim', 0, 0.079, (i - 2) * 0.042, w - 0.177, 0.024, 0.017, 0.003)
            else:
                p('Instrument', 'belt', 0, 0.059, 0.034, w - 0.076, 0.041, 0.255, 0.012)
                p('Accumulator', 'orbit' if sign == side else 'meter', 0, 0.081, 0.035,
                  w - 0.127, 0.011, 0.208, 0.003, artwork=True)
                for i in range(4):
                    p('Breaker', ('lamp', 'belt', 'iron', 'iron')[i], (i - 1.5) * 0.075,
                      0.071, -0.136, 0.054, 0.044, 0.038, 0.005)
            for dx in (-w * 0.38, w * 0.38):
                panel.bolt(dx, 0.056, 0.17)
    # A recessed bulkhead cheek closes the corner up to the hatch surround.
    # The rib covers the curved joint with the projection of the flat panel.
    edge = side * half
    s.box('End cheek', 'hatch', edge, -0.359, 0, 0.103, 1.628, 2.95, 0.014)
    s.box('Stripe', 'ruby', edge - side * 0.052, -0.359, 0, 0.027, 1.627, 0.431)
    s.box('Post', 'iron', edge - side * 0.058, 0.345, 0, 0.093, 0.14, 2.929, 0.013)
    roll('End rib', 'wine', edge - side * 0.058, 0.102, -1, 1, 0.111, 0.134)


def backstop(parent):
    """Blanked-off aft bulkhead. Preserve the stepped red tongue and continuous seal."""
    s = Section(parent, 'Aft pressure wall')
    # Fit the relief inside the stock tongue depth and keep the aisle clear.
    s.frame @= Matrix.Diagonal((1, 0.74, 1, 1))
    b = s.box
    # Close the crescent between the old end wall and the longer curved liner.
    b('Port return', 'belt', -4.01, -0.118, 1.48, 2.22, 0.064, 3.016, 0.006)

    def race(scale):
        half = [
            (0, 1.36),
            (1.7, 1.36),
            (2.01, 1.16),
            (2.318, 0.89),
            (2.52, 0.56),
            (2.62, 0.19),
            (2.62, 0),
        ]
        right = half + [(x, -z) for x, z in half[-2::-1]]
        return [(x * scale, 1.36 + z * scale) for x, z in right + [(-x, z) for x, z in right[-2:0:-1]]]

    b('Carrier', 'locker', 0, -0.061, 1.465, 6.012, 0.155, 2.977, 0.014)
    s.profile('Backing', 'iron', race(0.972), 0.014, 0.087, 0.015)
    for name, mat, outer, inner, rear, front in [
        ('Apron', 'wine', 1, 0.904, 0.015, 0.149),
        ('Shoe', 'rim', 0.925, 0.89, 0.105, 0.178),
        ('Rebate', 'seal', 0.892, 0.713, 0.071, 0.167),
        ('Guide', 'alloy', 0.863, 0.831, 0.164, 0.19),
        ('Diffuser', 'cove', 0.816, 0.783, 0.163, 0.181),
        ('Liner', 'iron', 0.756, 0.697, 0.112, 0.213),
    ]:
        s.rim(name, mat, race(outer), race(inner), rear, front, 0.006)
    s.profile('Backing plate', 'hatch', race(0.703), 0.084, 0.134, 0.012)
    right = [
        (1.694, 2.729),
        (1.694, 2.505),
        (1.278, 2.054),
        (1.075, 1.823),
        (1.029, 1.31),
        (0.94, 1.205),
    ]
    s.profile('Shoulder', 'frame', right + [(-x, z) for x, z in reversed(right)], 0.021, 0.275, 0.027)
    right = [(1.569, 2.67), (1.569, 2.544), (1.182, 2.111), (0.989, 1.862), (0.931, 1.331)]
    s.profile('Apron', 'ruby', right + [(-x, z) for x, z in reversed(right)], 0.269, 0.309, 0.014)
    b('Heat exchanger', 'seal', 0, 0.309, 2.269, 2.073, 0.042, 0.316, 0.014)
    for i in range(5):
        b('Fin', 'iron', 0, 0.335, 2.157 + 0.056 * i, 1.965, 0.043, 0.021, 0.005)
    b('Band', 'oxide', 0, 0.313, 1.67, 1.875, 0.042, 0.189, 0.013)
    for side in (-1, 1):
        b('Slide', 'iron', side * 0.735, 0.334, 1.661, 0.23, 0.028, 0.066, 0.009)
        for i in range(3):
            b('Witness', 'kick', side * (0.059 + i * 0.074), 0.341, 1.669, 0.046, 0.018, 0.099, 0.004)
        b('Cover', 'belt', side * 0.641, 0.142, 0.827, 1.237, 0.046, 0.448, 0.016)
        b('Cover face', 'kick', side * 0.641, 0.17, 0.827, 1.18, 0.021, 0.395, 0.009)
        b('Flush latch', 'iron', side * 0.641, 0.179, 0.918, 0.191, 0.018, 0.067, 0.006)
        b('Rail', 'wine', side * 2.784, 0.036, 1.392, 0.291, 0.118, 2.796, 0.017)
        b('Mount', 'iron', side * 2.784, 0.102, 1.47, 0.249, 0.097, 1.369, 0.016)
        for i in range(3):
            b('Strip', 'lens', side * 2.784, 0.161, 1.081 + i * 0.389, 0.12, 0.044, 0.325, 0.012)


def end_web(parent):
    """The blind end of the row has no neighbouring dispatch desk."""
    s = Section(parent, 'End buttress')
    edge = [
        (3.02, -0.331),
        (3.02, 0.448),
        (3.073, 0.949),
        (3.298, 1.597),
        (3.297, 2.2),
        (3.099, 2.752),
        (3.099, 2.975),
    ]
    s.profile(
        'End post',
        'frame',
        edge + [(3.775, 2.975), (4.31, 2.598), (4.71, 1.373), (4.224, -0.39)],
        -0.192,
        0.202,
        0.021,
    )
    strip = [(x - 0.034, z) for x, z in edge] + [(x + 0.135, z) for x, z in reversed(edge)]
    s.profile('Edge', 'hatch', strip, -0.17, 0.18, 0.015)
    b = s.box
    b('Shoe', 'iron', 3.151, 0, -0.045, 0.476, 0.433, 0.451, 0.022)
    b('Bumper', 'wine', 2.914, 0, 0.077, 0.08, 0.411, 0.166, 0.017)
    b('Sconce', 'iron', 3.268, 0, 1.809, 0.2, 0.292, 0.886, 0.021)
    for z in (1.64, 1.994):
        b('Lens', 'lens', 3.16, 0, z, 0.04, 0.142, 0.297, 0.009)
