"""Four rescue lanes in Escape.blend. X increases down the ramp, Z is deck height."""

from math import atan, cos, pi, sin, tau

from mathutils import Matrix

from blender_headwall import Section


def face(parent, name, x, y, z, pitch=0):
    """Local +Y faces the approaching crew. Positive pitch tips the face up."""
    s = Section(parent, name, (x, y, z))
    s.frame @= Matrix.Rotation(pi / 2, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'X')
    return s


def sleeve(s, circle, docked):
    """Three seal stations on the empty sleeves. Only the inner one on the pod."""
    depth = .324 if docked else 2.04
    lining = 'iron' if docked else 'seal'
    back = -depth
    s.rim('Launch tube', lining, circle(1.043), circle(.998), back-.06, .003)
    for d in ((.066,) if docked else (.066, .944, 1.821)):
        s.rim('Coupling', 'belt', circle(1.008), circle(.955), -d-.092, -d+.035)
        s.rim('Glass seat', 'alloy', circle(.973), circle(.941), -d-.077, -d+.016, .002)
        s.rim('Continuous diffuser', 'guide', circle(.959), circle(.936), -d-.046, -d+.022, .002)
    if not docked:
        for i in range(6):
            rail = Section(s.parts, 'Launch slide')
            rail.frame = s.frame @ Matrix.Rotation(tau*i/6, 4, 'Y')
            for start in (.16, 1.038):
                rail.box('Wear shoe', 'belt', 0, -start-.362, .993, .115, .724, .035, .006)
                rail.box('Runner', 'alloy', 0, -start-.362, .977, .032, .707, .012, .003)

    # Mesh23 has six tapered tongues. The hub is split on the same six
    # radii as the outer leaves. Carry their joints right across the face.
    s.profile('Pressure plate', 'seal', circle(1.01), back-.067, back)
    s.rim('Seat', 'belt', circle(.996), circle(.905), back-.019, back+.041)
    s.rim('Bead', 'alloy' if docked else 'seal', circle(.924), circle(.899), back+.031, back+.052, .003)
    s.knob('Lock well', 'oxide', 0, back, 0, .284, .037, 60)
    paint = 'frame' if docked else 'seal'
    light = 'hull' if docked else 'seal'

    def fan(r0, r1, a, b):
        return [(r*sin(t), r*cos(t)) for r, h, sign in ((r0, a, 1), (r1, b, -1))
                for t in (sign*h*(j/8-1) for j in range(17))]

    for i in range(6):
        blade = Section(s.parts, 'Shutter sector')
        blade.frame = s.frame @ Matrix.Rotation(tau*i/6, 4, 'Y')
        blade.profile('Leaf', paint, fan(.269, .914, .508, .518), back-.005, back+.026, .004)
        blade.profile('Guide slot', 'seal', fan(.267, .879, .102, .155), back+.017, back+.032, .002)
        blade.profile('Sliding tongue', 'hatch' if docked else 'oxide',
                      fan(.282, .852, .077, .133), back+.028, back+.055, .004)
        blade.box('Keeper', 'iron', 0, back+.055, .778, .107, .007, .014, .002)
        blade.frame @= Matrix.Rotation(pi/6, 4, 'Y')
        blade.profile('Lock segment', light, fan(.012, .243, .36, .493), back+.03, back+.057, .002)
        blade.profile('Porcelain insert', light, fan(.535, .897, .382, .357), back+.024, back+.046, .004)
        blade.profile('Inner shoulder', 'arch' if docked else 'belt',
                      fan(.292, .512, .402, .39), back+.024, back+.037, .003)
        if docked:
            for x in (-.128, .128):
                blade.bolt(x, back+.046, .791)
            blade.box('Catch', 'alloy', 0, back+.046, .827, .146, .008, .025, .002)


def collar(parent, docked):
    s = face(parent, 'Pressure coupling', 5.346, 0, .598, atan(.531))

    def circle(r):
        return [(r*cos(tau*i/96), r*sin(tau*i/96)) for i in range(96)]

    # Join the bored socket to the entire raked pressure wall. Rays along
    # the 45 degree diagonals land on its corners, including below the sill.
    wall = [(1.251*x/max(abs(x), abs(z)), (1.516 if z > 0 else 1.132)*z/max(abs(x), abs(z))) for x, z in circle(1)]
    s.rim('Pressure bulkhead', 'bandcoat', wall, circle(1.012), -.089, -.008, .003)
    sleeve(s, circle, docked)
    for name, mat, outer, inner, rear, front in (
        ('Socket', 'iron', 1.102, .998, -.033, .017),
        ('Outer bead', 'rim', 1.107, 1.082, .008, .028),
        ('Seat', 'belt', 1.046, .974, .013, .034),
        ('Lip', 'alloy', 1.019, .978, .025, .046),
    ):
        s.rim(name, mat, circle(outer), circle(inner), rear, front, .003)
    for i in range(18):
        a = tau*(i+.5)/18
        s.knob('Dog', 'rim', 1.063*cos(a), .015, 1.063*sin(a), .013, .008, 8)


def instrument(s, x, y, z, width, *, lit=True):
    """Cream control strip shared between the raked brow and the consoles."""
    b = s.box
    b('Face', 'pearl', x, y, z, width, .033, .257, .006)
    b('Keybed', 'seal', x-width*.107, y+.017, z+.039, width*.565, .012, .128, .003)
    for i in range(3):
        b('Slider', 'alloy', x-width*.108, y+.024, z+i*.037, width*.446, .009, .012, .002)
    for i in range(4):
        b('Index', 'iron', x+(i-1.5)*.078, y+.018, z-.081, .051, .007, .016, .001)
    b('Gauge', 'iron', x+width*.311, y+.018, z+.01, .144, .012, .187, .003)
    for i in range(4):
        b('State', ('lamp' if i < 2 else 'white') if lit else 'belt',
          x+width*.311, y+.026, z+.071-i*.04, .088, .008, .016, .001)
    for dx in (-.459, .454):
        s.bolt(x+width*dx, y+.017, z+.087)


def repeater(s, x, y, z, index, width=.596, height=.302, *, lit=True):
    b = s.box
    b('Bezel', 'belt', x, y, z, width, .042, height, .009)
    glass = b('Repeater', 'relay' if lit else 'bandcoat', x, y+.021, z,
              width-.052, .013, height-.045, .004, artwork=True)
    if lit:
        for uv in glass.data.uv_layers.active.data:
            uv.uv = ((uv.uv.x+index%2)/2, (uv.uv.y+index//2)/2)


def canopy(parent):
    """Two pairs of status lamps below an instrument strip on the sloped roof."""
    # This plane meets the top of the socket at (6.06, 1.94).
    s = face(parent, 'Overhead', 5.2, 0, 2.39, atan(.531)-pi/2)
    b = s.box
    b('Ceiling', 'oxide', 0, -.062, 0, 2.498, .127, 2.011, .007)
    b('Cassette', 'iron', 0, .013, .565, 2.466, .048, .333, .009)
    for i in range(3):
        instrument(s, (i-1)*.813, .045, .565, .801)
    instrument(s, 0, .022, -.171, 1.216)
    for side in (-1, 1):
        repeater(s, side*.309, .026, -.48, int(side > 0))
    # Short return into the overhead carries one broad fluted light.
    s = face(parent, 'Brow', 3.978, 0, 2.884, atan(.403)-pi/2)
    s.box('Header', 'frame', 0, -.048, 0, 2.53, .262, .924, .01)
    s.box('Pocket', 'belt', 0, .081, 0, 1.944, .052, .347, .016)
    for i in (-1, 1):
        s.box('Opal', 'guide', i*.46, .108, 0, .909, .019, .246, .007, artwork=True)


def strut(parent, sign):
    """Follow object363 and object377 from the ramp socket to the overhead."""
    y = sign*1.044
    s = Section(parent, 'Light post', (2.635, y, 0), 90)
    for name, slot, z, h, r in (
        ('Foot', 'iron', -.149, .087, .103), ('Upright', 'wine', -.071, .456, .061),
        ('Lower collar', 'alloy', .341, .039, .072), ('Sleeve', 'guide', .379, .669, .046),
        ('Upper collar', 'alloy', 1.037, .052, .068), ('Head', 'wine', 1.082, .047, .061),
    ):
        s.knob(name, slot, 0, z, 0, r, h, 24)
    post = Section(parent, 'Strut', (2.635, y, 1.089))
    post.frame @= Matrix.Rotation(atan(.445), 4, 'Y') @ Matrix.Rotation(pi/2, 4, 'X')
    post.knob('Brace', 'wine', 0, -.018, 0, .059, 2.128, 24)
    post.knob('Collar', 'rim', 0, 1.94, 0, .064, .037, 24)
    post.box('Seat', 'frame', 0, 2.058, 0, .194, .167, .206, .011)


def socket(parent, docked=False):
    collar(parent, docked)
    canopy(parent)
    # Half shells beside the launch port. They meet the next bay behind
    # the waist-high partition, so the crew can see over the dividers.
    s = Section(parent, 'Vault return')
    s.box('Sill', 'iron', 4.729, 0, -.429, .379, 2.482, .079, .004)
    arc = [(3.649+1.208*cos(a), 1.487+1.416*sin(a))
           for a in ((i/32-.5)*pi for i in range(33))]
    shape = [(3.578, -.42)] + arc + [(3.59, 3.146), (4.42, 3.146),
             (6.235, 2.123), (6.235, -.469)]
    for sign in (-1, 1):
        lo, hi = sorted((sign*1.233, sign*1.733))
        # The rolled lining ends at the two jambs. Carry the edge strip
        # along the opening only, clear of the adjacent lane's profile.
        s.profile('Coaming', 'locker', shape, lo, hi, .006)
        lip = [(x-.014, z) for x, z in arc] + [(x+.068, z) for x,z in reversed(arc)]
        a, b = sorted((sign*1.216, sign*1.274))
        s.profile('Lip', 'rim', lip, a, b, .003)
        for i in (6, 15, 25):
            x, z = arc[i]
            s.box('Key', 'iron', x+.039, sign*1.215, z, .044, .009, .018, .002)
        strut(parent, sign)


def divider(parent):
    """Low partition between stations. Keep sightlines between the slim posts."""
    s = Section(parent, 'Boarding partition')
    s.profile('Sidewall', 'hull', [(2.32, -.144), (3.066, .898), (4.746, .898),
              (4.39, -.393), (3.698, -.393), (3.605, -.309)], -.272, .272, .012)
    s.box('Channel', 'wine', 3.858, 0, .901, 1.768, .541, .044, .008)
    s.box('Grip', 'bandcoat', 3.859, 0, .927, 1.751, .513, .023, .006)
    for sign in (-1, 1):
        y = sign*.274
        s.box('Trim', 'rim', 3.845, y, .836, 1.716, .016, .022, .003)
        s.box('Access', 'locker', 3.64, y, .378, 1.04, .018, .518, .009)
        for x in (3.209, 4.062):
            s.box('Catch', 'iron', x, y+sign*.011, .579, .082, .009, .017, .002)
    s.profile('Pedestal', 'pearl', [(2.206, -.093), (2.284, .074), (2.702, .633),
              (2.847, .659), (2.905, -.19)], -.298, .298, .01)
    for sign in (-1, 1):
        s.box('Base shoe', 'alloy', 2.527, sign*.186, -.047, .688, .203, .16, .008)
    s.box('Pivot', 'iron', 2.921, 0, .752, .241, .274, .187, .01)


def dispatch(parent):
    """The sloping keyboard faces along the aisle. Its paired monitors face out."""
    s = Section(parent, 'Launch console', (2.314, 0, .765), 66)
    s.box('Case', 'wine', 0, 0, 0, 1.118, .075, .368, .012)
    instrument(s, 0, .048, 0, .953)
    # The sloped instrument pivots from the top of the low partition.
    s.box('Cast tray', 'iron', 0, -.055, 0, .969, .058, .322, .009)
    foot = Section(parent, 'Console bracket')
    foot.profile('Yoke', 'alloy', [(2.031, .683), (2.048, .722),
                 (2.693, .716), (2.919, .801), (2.925, .603), (2.67, .533)],
                 -.063, .063, .008)
    for i in (-1, 1):
        s.box('Lip', 'rim', i*.533, .039, 0, .016, .016, .324, .002)


def wing(parent, lit=False):
    """Side monitor, also used beside the animated console at the entrance."""
    s = face(parent, 'Wing hinge', 2.992, .542, .794, atan(.423))
    s.box('Back', 'iron', 0, -.012, 0, .55, .081, .288, .01)
    s.box('Pin', 'alloy', -.282, -.044, 0, .087, .093, .155, .005)
    s.box('Swing arm', 'iron', -.174, -.076, -.081, .478, .08, .071, .009)
    s.box('Hinge shoe', 'rim', -.33, -.075, -.082, .092, .147, .113, .014)
    for i in (-1, 1):
        repeater(s, i*.128, .035, 0, 2+int(i > 0), .255, .257, lit=lit)


def end_liner(parent, *, forward):
    """Pair of unlit belt panels and low amber repeaters at each end."""
    half = 1.105 if forward else .602
    s = face(parent, 'End lining', 3.32, 0, 1.49)

    def roll(name, mat, x, width, lo, hi, inset, depth):
        steps = max(4, round(32*(hi-lo)))
        angles = [(lo+(hi-lo)*i/steps)*pi/2 for i in range(steps+1)]
        contour = []
        for r, arc in ((inset, angles), (inset-depth, reversed(angles))):
            contour.extend(((r-1.39)*cos(a), (1.49-r)*sin(a)) for a in arc)
        s.profile(name, mat, contour, x-width/2, x+width/2, .004, across=True)

    roll('Backing', 'iron', 0, 2*half+.022, -1, 1, 0, .141)
    for sign in (-1, 1):
        x = sign*half*.5
        for lo, hi, mat in ((-1, -.72, 'hull'), (-.719, -.13, 'pearl'),
                            (-.128, .128, 'frame'), (.13, .72, 'pearl'), (.721, 1, 'hull')):
            roll('Skin', mat, x, half-.008, lo, hi, .038, .049)
        for z in (-.13, .13):
            s.box('Rub strip', 'wine', x, -1.34, z, half-.029, .037, .179, .009)
            s.box('Pressing', 'frame', x, -1.324, z, half-.079, .019, .123, .009)
        a = .655
        g = face(parent, 'Reserve', 3.32+1.339*cos(a), x, 1.49-1.439*sin(a), a)
        repeater(g, 0, .032, 0, 2+int(sign > 0), half-.066, .314)
    # At the entrance the full pressure wall closes the roll. A second
    # cheek here would run through the recessed lamps on the pod side.
    if forward:
        return
    side = -1
    s.box('End cheek', 'pearl', side*half, -.219, 0, .066, 2.386, 2.982, .005)
    s.box('Stripe', 'frame', side*(half-.041), -.371, 0, .019, 1.931, .434, .003)


def backstop(parent, *, passage=False):
    """Blanked-off aft bulkhead. Preserve the stepped red tongue and continuous seal."""
    s = Section(parent, 'Aft pressure wall')
    # Fit the relief inside the stock tongue depth and keep the aisle clear.
    s.frame @= Matrix.Diagonal((1, 0.74, 1, 1))
    b = s.box
    if passage:
        b('Bulkhead', 'hull', 0, -.209, 1.507, 10.26, .222, 3.608, .012)
        for side in (-1, 1):
            b('Wing', 'pearl', side*3.965, -.071, 1.514, 1.94, .158, 3.039)
            b('Belt return', 'wine', side*4.007, .026, 1.166, 1.893, .069, 1.083)
            s.profile('Spandrel', 'frame', [(side*x, z) for x, z in
                      ((3.076, 1.815), (3.695, 1.815), (3.076, 2.475))], .002, .048)
    else:
        # Close the crescent between the end wall and the longer curved liner.
        b('Port return', 'belt', -4.01, -.118, 1.48, 2.22, .064, 3.016, .006)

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
        ('Rebate', 'pearl' if passage else 'seal', 0.892, 0.713, 0.071, 0.167),
        ('Guide', 'alloy', 0.863, 0.831, 0.164, 0.19),
        ('Diffuser', 'kick' if passage else 'cove', 0.816, 0.783, 0.163, 0.181),
        ('Liner', 'iron', 0.756, 0.697, 0.112, 0.213),
    ]:
        s.rim(name, mat, race(outer), race(inner), rear, front, 0.006)
    if not passage:
        s.profile('Backing plate', 'hatch', race(0.703), 0.084, 0.134, 0.012)
    else:
        # Carry the corners under the rebate. A quad gives the light bake
        # interior samples instead of interpolating across the dark seal.
        b('Backing plate', 'pearl', 0, .109, 1.36, 3.68, .05, 1.91, .004)
        # Narrow ribs follow the nested seal around the solid pressure plate.
        for scale in (.881, .869, .826, .774, .762):
            s.rim('Seal rib', 'iron', race(scale), race(scale-.007), .164, .178, .001)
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
    if passage:
        # Solid painted tongue above a pale U-shaped liner in the duel hall.
        return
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


def gallery_end(parent):
    """Smooth U-shaped race around the broad, solid red tongue of object389."""
    s = Section(parent, 'Gallery end')
    b = s.box
    b('Wall', 'hull', 0, -.07, 1.485, 9.84, .193, 3.006)
    for side in (-1, 1):
        b('Belt', 'frame', side*3.743, .038, 1.067, 1.876, .046, .971)
        s.profile('Spandrel', 'frame', [(side*x, z) for x, z in
                  ((2.805, 1.822), (3.91, 1.822), (2.805, 2.55))], .017, .072)

    def race(r):
        return [(side*1.324 + r*cos(t), 1.362+r*sin(t))
                for side in (1, -1) for t in (i*pi/40+(0 if side > 0 else pi)
                                               for i in range(-20, 21))]

    s.profile('Field', 'pearl', race(1.297), .024, .065, .013)
    for name, slot, r, inner, front in (
        ('Apron', 'wine', 1.354, 1.202, .11), ('Lip', 'rim', 1.208, 1.178, .118),
        ('Seat', 'belt', 1.183, .708, .093), ('Outer ring', 'iron', 1.123, 1.05, .126),
        ('Gasket', 'alloy', 1.012, .983, .115), ('Race', 'iron', .91, .794, .118),
        ('Inner ring', 'rim', .769, .716, .127),
    ):
        s.rim(name, slot, race(r), race(inner), .04, front, .004)
    half = [(1.697, 2.73), (1.697, 2.503), (1.036, 1.816), (1.015, 1.314), (.94, 1.202)]
    shape = half+[(-x, z) for x, z in reversed(half)]
    s.profile('Base', 'oxide', shape, .046, .204, .015)
    s.profile('Apron', 'frame', [(x*.975, 2+(z-2)*.952) for x, z in shape],
              .196, .238, .011)
    b('Access seam', 'oxide', 0, .237, 1.568, 1.872, .008, .019, .002)
    for side in (-1, 1):
        for x in (.793, 1.083):
            s.bolt(side*x, .238, 2.293)
