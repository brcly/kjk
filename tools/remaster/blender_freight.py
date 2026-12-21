"""Republic deck cargo. Make movable parts in their closed model coordinates."""

from math import cos, pi, sin

from blender_headwall import Section
from blender_passage import outline
from mathutils import Matrix


def circle(r, count=40):
    return [(r * cos(i * 2 * pi / count), r * sin(i * 2 * pi / count)) for i in range(count)]


def flange(s, name, mat, r, bore, z, height, sides=40):
    s.rim(name, mat, circle(r, sides), circle(bore, sides), z, z + height, 0.003)


def segment(parent, name, x, y, angle, span, radius, z, plate, *, cross=False):
    """Each blade drops below the next. Keep the raised grip inside the stroke."""
    s = Section(parent, name, (x, y, 0), 90)
    s.frame @= Matrix.Rotation(angle, 4, 'Y')

    def wedge(a, b, gap):
        angles = [gap + (span - 2 * gap) * i / 10 for i in range(11)]
        return ([(b * cos(t), -b * sin(t)) for t in angles] +
                [(a * cos(t), -a * sin(t)) for t in reversed(angles)])

    s.profile('Shutter', 'iron', wedge(0.056, radius, 0.006), z - 0.014, z, 0.002)
    s.profile('Pressed cover', plate, wedge(0.071, radius - 0.014, 0.028), z - 0.001, z + 0.007, 0.002)
    if cross:
        # Half the cross on each adjoining shutter. Keep the original
        # 10 mm travel allowance when the moving sectors stack.
        for side in (0, 1):
            rail = [(.068, -.004), (radius-.011, -.008),
                    (radius-.011, -.027), (.068, -.027)]
            if side:
                rail = [(-v, -u) for u, v in rail]
            s.profile('Index bar', 'bandcoat', rail, z+.005, z+.01, .001)
    else:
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
    """The worn eight-sided cargo case with a deep well for the sliding leaves."""
    s = Section(parent, 'cylinder21', (0, .02, 0), 90)

    def octagon(radius):
        return [(radius*cos(i*pi/4+pi/8), radius*sin(i*pi/4+pi/8)) for i in range(8)]

    s.knob('Skid', 'iron', 0, -.008, 0, .318, .057, 16)
    s.knob('Bed', 'seal', 0, .044, 0, .317, .038, 16)
    flange(s, 'Liner', 'stowage', .321, .303, .078, .57, 32)
    # Drop tray below all four nested shutter layers. Leave the rotating
    # shaft clear, with a shallow grille on either side of the hub.
    flange(s, 'Tray', 'stowage', .31, .054, .493, .022, 32)
    for side in (-1, 1):
        for i in range(3):
            s.box('Intake', 'bakelite', side*.165, .515, (i-1)*.04, .143, .006, .021, .002)
    for z, h, radius in ((.038, .072, .353), (.106, .43, .365), (.534, .091, .357)):
        s.rim('Folded shell', 'stowage', octagon(radius), octagon(.342), z, z+h, .005)
    for z in (.085, .536):
        s.rim('Fold', 'stowage', octagon(.369), octagon(.35), z, z+.019, .003)
    # The apothem, not the corner radius, must clear a 299 mm moving blade.
    s.rim('Shoulder', 'stowage', octagon(.354), octagon(.330), .613, .653, .004)
    flange(s, 'Sealing lip', 'rim', .331, .301, .642, .024, 32)
    for i in range(8):
        face = Section(s.parts, 'Recessed detail', (0, .02, 0))
        face.frame @= Matrix.Rotation(i*pi/4, 4, 'Z')
        face.box('Pressed face', 'stowage', 0, .337, .319, .253, .009, .402, .004)
        if i % 2:
            face.box('Grab socket', 'bakelite', 0, .342, .447, .132, .007, .054, .003)
            face.box('Handle', 'stowage', 0, .347, .457, .151, .013, .025, .003)
        else:
            for j in (-1, 0, 1):
                face.box('Return', 'bakelite', j*.042, .341, .294, .026, .009, .144, .003)
                face.box('Baffle', 'rim', j*.042-.007, .346, .294, .006, .004, .129, 0)
        for side in (-1, 1):
            face.knob('Rivet', 'rim', side*.097, .34, .15, .009, .004, 8)
    c = Section(parent, 'cylinder23', (0, .02, 0), 90)
    c.knob('Post', 'iron', 0, .091, 0, .048, .58, 24)
    c.knob('Lock', 'bakelite', 0, .668, 0, .067, .022, 12)
    c.knob('Release', 'rim', 0, .688, 0, .042, .011, 12)
    c.box('Slot', 'seal', 0, .699, 0, .048, .004, .012, .001)
    # The shallower pair starts next to the fixed leaves. Swapping these
    # two pairs fits the closed lid but prevents the open leaves nesting.
    for name, sectors in [('object10', [0]), ('mesh35', [1, 5]), ('object11', [2, 6]),
                          ('mesh04', [3, 7]), ('object13', [4])]:
        group = Section(parent, name)
        for a in sectors:
            segment(group.parts, 'Vane', 0, .02, a*pi/4, pi/4, .299, .665, 'stowage')


def load_drum(parent):
    """White freight drum with a broad insulated band and cross-parting cap."""
    s = Section(parent, 'load_cylinder42', (.01, .01, 0), 90)
    s.knob('Foot', 'iron', 0, -.009, 0, .302, .046, 32)
    flange(s, 'Insulation', 'pearl', .315, .27, .025, .41)
    flange(s, 'Jacket', 'bandcoat', .313, .27, .426, .326)
    for z, mat in ((.032, 'hull'), (.385, 'bandcoat'), (.43, 'pearl'), (.746, 'pearl')):
        flange(s, 'Rolled binding', mat, .323, .293, z, .033, 32)
    flange(s, 'Seating', 'iron', .309, .253, .764, .037)
    flange(s, 'Porcelain lip', 'pearl', .32, .257, .789, .028)
    for i in range(4):
        s.frame @= Matrix.Rotation(pi/2, 4, 'Y')
        s.box('Closure', 'bakelite', 0, .599, .313, .059, .28, .009, .003)
        for j in range(9):
            s.box('Crimp', 'rim', 0, .486+j*.028, .318, .073, .01, .007, .001)
    c = Section(parent, 'load_cylinder43', (.01, .01, 0), 90)
    c.knob('Pin', 'iron', 0, .026, 0, .052, .79, 20)
    c.knob('Plug', 'bandcoat', 0, .809, 0, .06, .011, 16)
    for i, name in enumerate(('object18', 'mesh13', 'object16', 'object17')):
        segment(parent, 'load_'+name, .01, .01, i*pi/2, pi/2, .251, .799, 'pearl', cross=True)


def vent_case(parent):
    """Fixed ribbed case. The grille, side pressings and top tracks wrap the shell."""
    s = Section(parent, 'Freight case')
    s.box('Outer shell', 'hull', 0, 0, .337, .322, .896, .67, .014)
    for side in (-1, 1):
        face = Section(parent, 'End guards')
        if side < 0:
            face.frame @= Matrix.Rotation(pi, 4, 'Z')
        face.box('Well', 'seal', 0, .447, .337, .296, .013, .61, .005)
        for i in range(6):
            z = .104+i*.094
            face.box('Vent', 'bone' if i != 3 else 'rim', 0, .454, z, .278, .014, .064, .004)
            face.box('Lip', 'alloy', 0, .461, z+.026, .278, .006, .009, .001)
        # The two curved shoulders frame the round centre of the side plate.
        face.frame @= Matrix.Rotation(pi/2, 4, 'Z')
        face.box('Side panel', 'bone', 0, .16, .337, .818, .009, .612, .004)
        for sign in (-1, 1):
            arc = [(sign*.212*cos(a*pi/24), .337+.206*sin(a*pi/24)) for a in range(-9, 10)]
            contour = [(sign*x, .337+z) for x,z in
                       ((.105, .278), (.383, .278), (.383, .246), (.286, .246),
                        (.39, .081), (.39, -.081), (.286, -.246), (.383, -.246),
                        (.383, -.278), (.105, -.278))]
            face.profile('Pressed cheek', 'frame', contour+arc, .164, .169, .002)
            face.box('Clip', 'iron', sign*.066, .166, .556, .028, .008, .079, .002)
            face.knob('Pin', 'rim', sign*.066, .17, .567, .01, .004, 8)
        face.box('Air return', 'bakelite', 0, .166, .163, .155, .01, .242, .004)
        for i in range(5):
            face.box('Louvre', 'rim', 0, .171, .071+i*.044, .141, .009, .009, .001)
    for i in (-1, 0, 1):
        s.box('Track', 'alloy', i*.076, 0, .671, .038, .777, .006, .002)
        s.box('Stripe', 'frame', i*.076, .187, .674, .027, .368, .004, .001)
        s.box('Slide', 'bone', i*.076, -.19, .674, .027, .373, .004, .001)
    for x in (-.133, .133):
        s.box('Runner', 'iron', x, 0, .004, .045, .822, .022, .004)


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
