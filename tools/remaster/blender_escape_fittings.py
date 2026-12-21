"""Shared escape deck hardware. Keep the live computer display in its original plane."""

from math import pi, radians
from mathutils import Matrix

from blender_headwall import Section
from blender_passage import outline, skin


def terminal_post(post):
    """A recessed service strip between the two folded uprights."""
    b = post.box
    b('Spine', 'iron', 0, -.171, .491, .224, .233, .962, .009)
    b('Rear cover', 'nickel', 0, -.285, .515, .232, .026, .958, .009)
    b('Shoe', 'belt', 0, -.158, .014, .265, .275, .031, .005)
    for side in (-1, 1):
        b('Upright', 'nickel', side*.093, -.161, .493, .072, .256, .958, .011)
        b('Edge', 'alloy', side*.069, -.034, .493, .013, .014, .942, .003)
        for z in (.313, .716):
            b('Service hatch', 'belt', side*.129, -.166, z, .007, .188, .354, .003)
            b('Skin', 'nickel', side*.132, -.166, z, .004, .178, .344, .002)
        for i in range(8):
            b('Intake', 'iron', side*.134, -.166, .56+i*.022, .004, .133, .011, .002)

    b('Cable access', 'seal', 0, -.055, .505, .119, .019, .964, .004)
    b('Panel divider', 'nickel', 0, -.038, .804, .122, .026, .027, .003)
    for z, h in ((.144, .211), (.896, .186)):
        b('Blank', 'iron', 0, -.045, z, .105, .012, h, .003)
    for i in (-1, 0, 1):
        b('Flute', 'belt', i*.031, -.044, .336, .015, .013, .122, .003)
    for z in (.675, .756):
        post.knob('Socket nut', 'hatch', 0, -.048, z, .036, .014, 6)
        post.knob('Jack', 'seal', 0, -.035, z, .026, .006, 24)
        post.knob('Contact', 'rim', 0, -.031, z, .015, .004, 20)
        post.knob('Bore', 'seal', 0, -.028, z, .011, .003, 20)
    for row in range(5):
        z = .436 + row*.041
        b('Lamp holder', 'iron', 0, -.045, z, .104, .015, .035, .003)
        for side in (-1, 1):
            b('Tell-tale', 'lamp' if row in (0, 2, 3) else 'seal',
              side*.023, -.035, z, .032, .008, .015, .002)
    b('Neck', 'belt', 0, -.188, .991, .238, .228, .119, .012)
    b('Cradle', 'iron', 0, -.229, 1.052, .395, .236, .125, .013)


def terminal_wing(parent, frame, side):
    """Two folded facets. Keep each mask flush with its own inset glass."""
    # Distances along the face, measured from the centred casting.
    for inner, start, depth, angle, width, h0, h1 in (
        (True, .344, .025, .102, .151, .222, .203),
        (False, .492, .040, .222, .347, .204, .148),
    ):
        wing = Section(parent, 'Inner display' if inner else 'Outer display')
        wing.frame = (frame @ Matrix.Translation((side*start, depth, -.003))
                      @ Matrix.Rotation(side*angle, 4, 'Z'))
        def quad(a, b, lo, hi):
            return [(side*a, -lo), (side*b, -hi), (side*b, hi), (side*a, lo)]

        # The rear edge of the outer cheek is clipped back into the casting.
        wing.profile('Housing', 'belt', quad(0, width-.016, h0-.006, h1-.006),
                     -.102, -.021, .006)
        wing.rim('Bezel', 'nickel', quad(0, width, h0, h1),
                 quad(.018, width-.021, h0-.026, h1-.021), -.035, .012, .004)
        wing.profile('Smoked glass', 'seal', quad(.012, width-.015, h0-.017, h1-.014),
                     -.024, .001, .003)
        wing.box('Divider', 'nickel', side*width/2, .006, 0, width, .012, .020, .002)
        for x, h in ((.012, h0), (width-.014, h1)):
            wing.box('Glass stop', 'belt', side*x, .012, 0, .005, .004, h*1.76, .001)
        for row in (-1, 1):
            z = row*.052
            if inner:
                # The two right angles face the centre, mirrored on each wing.
                for mat, y, inset in [('ultra', .002, 0), ('ion', .005, .008)]:
                    path = [(side*u, row*v) for u, v in (
                        (.028+inset, .022+inset), (.107-inset, .022+inset),
                        (.107-inset, .064-inset), (.063-inset, .064-inset),
                        (.063-inset, .143-inset), (.028+inset, .143-inset))]
                    wing.profile('Elbow', mat, path, y-.002, y+.001, .001)
            else:
                x = side*.151
                wing.box('Blue strip', 'ultra', x, .002, z, .249, .004, .049, .002)
                wing.rim('Status loop', 'ion', outline(.164, .036, .017, x, z),
                         outline(.116, .014, .006, x, z), .003, .006, .001)


def terminal(parent):
    """Fit plc_comppnl around the untouched object55/56 animated displays."""
    post = Section(parent, 'computer_panel', (-.016, 0, 0))
    post.frame @= Matrix.Rotation(pi, 4, 'Z')
    terminal_post(post)

    # The 1.689 m head is centred at model X +.0063, but its CRT is at
    # -.0665. The space beside it belongs to the vertical bank of keys.
    desk = Section(parent, 'screens01')
    desk.frame = (Matrix.Translation((-.0665, .156, 1.221))
                  @ Matrix.Rotation(pi, 4, 'Z') @ Matrix.Rotation(radians(35), 4, 'X'))
    b = desk.box
    b('Chassis', 'belt', -.073, -.067, -.003, .697, .112, .498, .012)
    b('Face casting', 'nickel', -.073, -.019, -.003, .692, .026, .495, .007)
    for side in (-1, 1):
        terminal_wing(post.parts, desk.frame @ Matrix.Translation((-.073, 0, 0)), side)
        b('End rail', 'nickel', -.073+side*.331, .01, -.003, .029, .041, .498, .005)

    # The blue display and annunciators are separate planes on the live model.
    desk.rim('Display bezel', 'nickel', outline(.427, .232, .011, 0, 0),
             outline(.384, .197, .005, 0, 0), -.012, .017, .004)
    desk.rim('Status bezel', 'nickel', outline(.427, .107, .012, 0, -.19),
             outline(.399, .082, .006, 0, -.19), -.009, .014, .002)
    b('Vent bed', 'iron', .113, -.002, .179, .187, .014, .079, .003)
    for i in range(10):
        b('Vent fin', 'nickel', .032+i*.018, .006, .179, .012, .012, .078, .002)
    # The top bank and the right-hand column have a raised metal lip
    # protecting the small keys. Preserve the quiet gaps between groups.
    for x, z, w, h, count in ((-.043, .179, .073, .076, 3),
                              (-.148, .179, .111, .076, 1),
                              (-.267, .151, .084, .122, 2),
                              (-.267, .01, .084, .100, 2),
                              (-.267, -.139, .084, .157, 2)):
        desk.rim('Key guard', 'alloy', outline(w, h, .008, x, z),
                 outline(w-.012, h-.012, .005, x, z), -.009, .010, .001)
        b('Switch well', 'seal', x, -.005, z, w-.008, .012, h-.008, .002)
        pitch = (w-.017)/count
        for row in (-1, 1):
            for i in range(count):
                b('Selector', 'belt', x+pitch*(i-(count-1)/2), .002, z+row*.012,
                  pitch-.004, .009, .019, .002)
    for z in (.193, -.19):
        b('Blank key', 'iron', -.267, .002, z, .056, .008, .023, .002)
    desk.knob('Fastener', 'hatch', .194, .009, .179, .008, .004, 12)


def terminal_base(parent):
    """Thin mounting gasket at the raised stores datum."""
    s = Section(parent, 'Terminal footing')
    s.box('Deck gasket', 'iron', -.016, .158, .181, .292, .301, .012, .004)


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
