"""Shared escape deck hardware. Keep the live computer display in its original plane."""

from math import pi, radians
from mathutils import Matrix

from blender_headwall import Section
from blender_passage import outline, skin


def terminal(parent):
    """Local -Y faces the operator. Leave object55/56 to the game's status animations."""
    post = Section(parent, 'computer_panel')
    post.frame @= Matrix.Rotation(pi, 4, 'Z')
    b = post.box
    b('Deck socket', 'iron', 0, -0.154, 0.048, 0.422, 0.378, 0.105, 0.023)
    b('Flange', 'rim', 0, -0.153, 0.108, 0.365, 0.327, 0.036, 0.007)
    b('Cable duct', 'oxide', 0, -0.159, 0.509, 0.269, 0.258, 0.781, 0.027)
    b('Service panel', 'hatch', 0, -0.032, 0.49, 0.224, 0.052, 0.638, 0.014)
    b('Intake', 'seal', 0, -0.002, 0.318, 0.17, 0.023, 0.202, 0.008)
    for i in range(5):
        b('Fin', 'iron', 0, 0.01, 0.245 + i * 0.035, 0.134, 0.021, 0.016, 0.003)
    for side in (-1, 1):
        b('Slide', 'alloy', side * 0.139, -0.163, 0.5, 0.043, 0.176, 0.748, 0.009)
        post.bolt(side * 0.079, -0.004, 0.751)
    b('Joint', 'belt', 0, -0.174, 0.884, 0.422, 0.274, 0.17, 0.027)
    b('Yoke', 'frame', 0, -0.202, 0.953, 0.789, 0.251, 0.13, 0.021)
    # The live screen centre sits at (-.0665, .156, 1.221) in model space.
    # Recess the black bed behind both layers of glass.
    desk = Section(parent, 'screens01')
    desk.frame = (
        Matrix.Translation((-0.0665, 0.156, 1.221))
        @ Matrix.Rotation(pi, 4, 'Z')
        @ Matrix.Rotation(radians(35), 4, 'X')
    )
    b = desk.box
    b('Cabinet', 'wine', 0, -0.108, -0.064, 0.704, 0.132, 0.568, 0.032)
    b('Casting', 'hatch', 0, -0.044, -0.061, 0.646, 0.051, 0.524, 0.019)
    b('Well', 'seal', 0, -0.018, 0.011, 0.456, 0.018, 0.242, 0.006)
    desk.rim(
        'CRT surround',
        'iron',
        outline(0.462, 0.261, 0.022, 0, 0.012),
        outline(0.39, 0.199, 0.011, 0, 0.012),
        -0.025,
        0.016,
        0.006,
    )
    for i in range(9):
        b('Exhaust', 'belt', 0.036 * (i - 4), -0.015, 0.17, 0.021, 0.018, 0.039, 0.004)
    for side in (-1, 1):
        b('Bus', 'belt', side * 0.27, -0.013, 0.033, 0.058, 0.033, 0.287, 0.006)
        for i in range(4):
            b(
                'Pilot',
                'lamp' if i == 0 else 'iron',
                side * 0.27,
                0.005,
                0.113 - i * 0.054,
                0.032,
                0.013,
                0.024,
                0.003,
            )
    # Keep the small lower display clear of the keys too.
    b('Switch bed', 'seal', 0, -0.017, -0.271, 0.538, 0.033, 0.076, 0.007)
    for i in range(9):
        b(
            'Key',
            ('belt', 'ruby', 'kick', 'lamp', 'iron', 'iron', 'kick', 'led', 'belt')[i],
            0.056 * (i - 4),
            0.006,
            -0.271,
            0.044,
            0.027,
            0.045,
            0.005,
        )
    for side in (-1, 1):
        deck = Section(post.parts, 'wing')
        deck.frame = (
            desk.frame
            @ Matrix.Translation((side * 0.513, -0.019, -0.041))
            @ Matrix.Rotation(side * 0.205, 4, 'Z')
        )
        b = deck.box
        b('Flank', 'frame', 0, -0.077, 0, 0.357, 0.155, 0.434, 0.021)
        b('Bumper', 'alloy', side * 0.164, -0.057, 0, 0.039, 0.159, 0.448, 0.009)
        b('Recess', 'iron', -0.006 * side, 0, 0, 0.301, 0.041, 0.402, 0.012)
        b('Screen bed', 'seal', 0, 0.026, 0.043, 0.282, 0.025, 0.247, 0.009)
        b(
            'Repeater',
            'plot' if side < 0 else 'meter',
            0,
            0.04,
            0.043,
            0.25,
            0.012,
            0.214,
            0.003,
            artwork=True,
        )
        for i in range(4):
            b(
                'Function key',
                ('kick', 'iron', 'led', 'belt')[i],
                (i - 1.5) * 0.066,
                0.033,
                -0.132,
                0.052,
                0.044,
                0.059,
                0.006,
            )


def terminal_base(parent):
    """The cargo terminal retains its original raised walkmesh datum."""
    b = Section(parent, 'Terminal footing').box
    b('Plinth', 'iron', 0, 0.104, 0.068, 0.674, 0.582, 0.158, 0.027)
    b('Foot', 'belt', 0, 0.104, 0.023, 0.739, 0.633, 0.068, 0.018)
    b('Landing', 'hatch', 0, 0.104, 0.16, 0.654, 0.561, 0.051, 0.013)
    b('Marker', 'read', 0, -0.19, 0.108, 0.323, 0.017, 0.032, 0.004)


def feeder(parent):
    """Continue the deck terminal's cable duct into the curved return behind it."""
    # Two removable intake screens follow the same ellipse as the adjacent
    # pressings. Each lifts clear without disconnecting the central feed.
    grille = Section(parent, 'Equipment cooling', (0.18, 0, 1.267))
    grille.frame @= Matrix.Rotation(-pi / 2, 4, 'Z')
    # Local X points aft. End on the panel seam at Y 3.543 and leave
    # removal clearance at the next hoop (Y 6.780).
    for side, end in ((1, 1.596), (-1, 1.304)):
        width = end - 0.27
        x = side * (end - width / 2)
        skin(grille, 'Flange', 'belt', x, width, False, 0.017, 0.609, 0.032, 0.063)
        skin(grille, 'Recess', 'seal', x, width - 0.1, False, 0.042, 0.573, 0.042, 0.023)
        for i in range(13):
            t = 0.058 + 0.039 * i
            skin(grille, 'Louvre', 'iron', x, width - 0.14, False, t, t + 0.019, 0.061, 0.031, 0.003)
        skin(grille, 'Spine', 'alloy', x, 0.029, False, 0.038, 0.578, 0.069, 0.044)
        skin(grille, 'Witness', 'rim', x, width - 0.09, False, 0.589, 0.598, 0.044, 0.016, 0.003)
    s = Section(parent, 'Nav feed')
    s.profile(
        'Duct',
        'belt',
        [(-2.62, 0), (-2.62, 0.21), (-3.65, 0.432), (-3.89, 0.371), (-3.83, 0.019)],
        -0.262,
        0.262,
        0.019,
    )
    s.box('Plinth', 'iron', -2.648, 0, 0.013, 0.507, 0.585, 0.041, 0.014)
    for y in (-0.175, 0.175):
        t = s.box('Channel', 'rim', -3.134, y, 0.329, 1.028, 0.043, 0.036, 0.006)
        t.rotation_euler.y = 0.211
