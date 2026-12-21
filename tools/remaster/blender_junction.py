"""Quarter-turn, junction deck and pressure closures for the Republic passage kit."""

import sys
from math import atan2, cos, pi, radians, sin, sqrt
from pathlib import Path

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_casualty import ASSEMBLIES as CASUALTY
from blender_export import export
from blender_headwall import Section
from blender_openings import reveal_lights, sweep
from blender_passage import DECK, DRAIN_BAR, DRAIN_CENTER, DRAIN_PITCH, DRAIN_RAILS, roll, tube
from blender_passage_liner import fan_skin
from blender_passage_liner import roll as liner_roll
from blender_republic import library
from runs import LINER_RIB, THROAT_HALF

RADIUS = 5.04


def elbow(parent, *, damaged=False):
    """Sweep the straight liner profile around the inside of a ninety degree turn."""
    s = Section(parent, 'Turn')

    def sweep(name, mat, section, a=0.0, b=1.0, steps=18, edge=0.004):
        n = len(section)
        verts, faces = [], []
        for k in range(steps + 1):
            angle = (a + (b - a) * k / steps) * pi / 2
            for r, z in section:
                verts.append((-r * cos(angle), r * sin(angle), z))
            if k:
                for j in range(n):
                    v, w = n * k + j, n * k + (j + 1) % n
                    faces.append((v - n, w - n, w, v))
        faces.extend([tuple(range(n)), tuple(range(n * steps, n * (steps + 1)))])
        s.solid(name, mat, verts, faces, edge)

    def shell(top, a, b, depth):
        return [
            (RADIUS + y, z) for i in range(14) for y, z in [roll(top, a + (b - a) * i / 13, depth)]
        ]

    def around(u, d, z):
        angle = u*pi/2
        return (-(RADIUS-d)*cos(angle), (RADIUS-d)*sin(angle), z)

    for top in (True, False):
        sweep('Return seal', 'seal', shell(top, 0, 1, -0.025) + shell(top, 0, 1, -0.081)[::-1])
        if not damaged:
            # The drain already carries the bottom fifth of the lower sheet.
            fan_skin(s, around, top, collar=True, profile=roll, begin=0. if top else .196)
            continue
        for a, b, mat in [(0.002, 0.19, 'pearl'), (0.196, 0.748, 'hull'), (0.755, 1, 'locker')]:
            if not top and a == 0.002:
                # The curved foot panel shares the deck's drain datum.
                continue
            section = shell(top, a, b, 0) + shell(top, a, b, -0.046)[::-1]
            for i in range(4):
                if damaged and a == 0.196 and i in (1, 2):
                    continue
                sweep('Drawn quadrant', mat, section, i / 4 + 0.003, (i + 1) / 4 - 0.003, 6)
        for a, b in [(0.128, 0.139), (0.16, 0.168), (0.79, 0.812)]:
            if not top and a < 0.196:
                continue
            sweep('Wear bead', 'alloy', shell(top, a, b, 0.012) + shell(top, a, b, -0.018)[::-1])

    def rail(name, mat, r, w, z, h):
        sweep(
            name, mat, [(r, z), (r + w, z), (r + w, z + h), (r, z + h)], edge=min(0.004, r * 0.014)
        )

    rail('Post', 'iron', 0.045, 0.19, -0.151, 0.685)
    rail('Stripe', 'ruby', 0.21, 0.099, -0.126, 0.262)
    rail('Cast glass', 'iron' if damaged else 'white', 0.228, 0.086, 0.186, 0.222)
    rail('Visor', 'rim', 0.227, 0.154, 0.411, 0.053)
    rail('Duct', 'belt', 2.39, 0.278, 1.612, 0.71)
    rail('Skirt', 'pearl', 2.322, 0.322, 1.553, 0.172)
    rail('Lower lip', 'alloy', 2.447, 0.142, 1.535, 0.063)


def curved_drain(s, base, point, sx, sy, span, *, curb=False):
    """Carry the passage drain and foot panel around the same quarter ellipse."""
    s.frame = base

    # Follow the same cross section as the straight tread. The short axis
    # blends back to the circular liner only above the inspection strip.
    def sweep(name, slot, contour, a, b, bevel):
        n = len(contour)
        vertices, faces = [], []
        for i in range(13):
            angle = a + (b - a) * i / 12
            for inset, z, blend in contour:
                x, y = point(angle, inset)
                y -= sy * (RADIUS - span) * sin(angle) * blend
                vertices.append((x, y, z))
            if i:
                for j in range(n):
                    u, v = i * n + j, i * n + (j + 1) % n
                    faces.append((u - n, v - n, v, u))
        faces.extend([tuple(range(n)), tuple(range(12 * n, 13 * n))])
        s.solid(name, slot, vertices, faces, bevel)

    def panel(lo, hi, front, back):
        result = []
        for depth, steps in [(front, range(7)), (back, range(6, -1, -1))]:
            for i in steps:
                t = lo + (hi - lo) * i / 6
                y, z = roll(False, t, depth)
                result.append((-y, z, max(0, min(1, (t - 0.169) / 0.027))))
        return result

    for i in range(4):
        a, b = i * pi / 8, (i + 1) * pi / 8
        for y, width, top, slot in DRAIN_RAILS:
            profile = [
                (y + side * width / 2, DECK + top + dz, 0)
                for side, dz in [(-1, -0.082), (1, -0.082), (1, 0), (-1, 0)]
            ]
            sweep('Drain rail', slot, profile, a, b, 0.004)
        if curb:
            sweep('Enamel curb', 'frame',
                  [(x, DECK+z, 0) for x,z in ((2.5295,-.078), (2.6105,-.078),
                                                (2.6105,.012), (2.5295,.012))], a, b, .004)
        sweep('Foot liner', 'kick', panel(0.003, 0.196, 0, -0.055), a + 0.003, b - 0.003, 0.008)
        sweep(
            'Inspection strip',
            'alloy',
            panel(0.154, 0.169, 0.009, -0.009),
            a + 0.005,
            b - 0.005,
            0.003,
        )

    # Rotate individual bars in their own UV space to keep the perforations
    # the same size through the turn. Leave half a pitch at either end.
    count = round(pi / 2 * ((span + RADIUS) / 2 - DRAIN_CENTER) / DRAIN_PITCH)
    for i in range(count):
        t = (i + 0.5) * pi / 2 / count
        x, y = point(t, DRAIN_CENTER)
        yaw = atan2(-sy * (span - DRAIN_CENTER) * cos(t), sx * (RADIUS - DRAIN_CENTER) * sin(t))
        s.frame = base @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, 'Z')
        width, length, top, bevel = DRAIN_BAR
        s.box('Drain', 'grate', 0, 0, DECK + top - 0.041, width, length, 0.082, bevel)
    s.frame = base


def junction_deck(parent):
    """Continuous treads. In room space the branch runs east and the trunk north."""
    s = Section(parent, 'Junction deck')
    # Author along local X so the trunk length can be fitted without
    # stretching the branch. The room jobs rotate this back through 90°.
    base = Matrix.Rotation(-pi / 2, 4, 'Z')
    s.frame = base
    half = 1.224  # half the clear tread, including half a panel seam
    span = 4.99

    def plate(name, slot, x, y, w, h, top=0, bevel=0.006):
        s.box(name, slot, x, y, DECK + top - 0.041, w, h, 0.082, bevel)

    def sheet(name, slot, points, top=0, bevel=0.004):
        s.frame = base @ Matrix.Rotation(-pi / 2, 4, 'X')
        s.profile(name, slot, points, -DECK - top, -DECK + 0.077, bevel)
        s.frame = base

    # Buried backing stops light leaks through the expansion joints.
    plate('Trunk pan', 'seal', 0, 0, half * 2, span * 2, -0.038)
    branches = (1,)
    for side in branches:
        plate('Branch pan', 'seal', side * (RADIUS + half) / 2, 0, RADIUS - half, half * 2, -0.038)

    for sx in (-1, 1):
        for sy in (-1, 1):
            plate('Hub', 'walk', sx * half / 2, sy * half / 2, half - 0.014, half - 0.014)

    # Match the paired corridor plates, inset catches and centre seam.
    for along, length, sides in [(True, span, (-1, 1)), (False, RADIUS, branches)]:

        def place(name, slot, u, v, w, h, top=0, edge=0.006, along=along):
            args = (v, u, h, w) if along else (u, v, w, h)
            plate(name, slot, *args, top, edge)

        pitch = (length - half) / 2
        for direction in sides:
            for i in range(2):
                at = direction * (half + (i + 0.5) * pitch)
                for side in (-1, 1):
                    place('Tread', 'walk', at, side * half / 2, pitch - 0.014, half - 0.014)
                    for d in (-1, 1):
                        u = at + d * (pitch / 2 - 0.107)
                        for v in (0.093, 1.11):
                            place('Lock', 'iron', u, side * v, 0.084, 0.042, 0.002, 0.002)
                            place('Pin', 'rim', u, side * v, 0.019, 0.03, 0.004, 0.001)

    # The load strip and paint turn with the drain around each elbow.
    for sx in branches:
        for sy in (-1, 1):

            def point(angle, inset, sx=sx, sy=sy):
                return (
                    sx * (RADIUS - (RADIUS - inset) * cos(angle)),
                    sy * (span - (span - inset) * sin(angle)),
                )

            curved_drain(s, base, point, sx, sy, span)

            def band(name, slot, inner, outer, a, b, top, bevel=0.003):
                angles = [a + (b - a) * i / 12 for i in range(13)]
                path = [point(t, inner) for t in angles] + [
                    point(t, outer) for t in reversed(angles)
                ]
                sheet(name, slot, path, top, bevel)

            for i in range(4):
                a, b = i * pi / 8, (i + 1) * pi / 8
                band('Shoulder', 'border', half + 0.007, 2.13, a + 0.002, b - 0.002, -0.001)
                band('Guide stripe', 'oxide', 2.0805, 2.1215, a + 0.006, b - 0.006, 0.001, 0.001)
                band('Joint bed', 'seal', half - 0.018, 2.165, a, b, -0.038)
            # Two fan-shaped treads close the gap to the straight plates.
            for i in range(2):
                arc = [point((i + j / 16) * pi / 4, half) for j in range(17)]
                sheet('Corner tread', 'walk', [(sx * half, sy * half), *arc])
                sheet('Corner pan', 'seal', [(sx * half, sy * half), *arc], -0.038)

    # Continuous service strip along the wall opposite the branch.
    plate('Side pan', 'seal', -1.947, 0, 1.446, span * 2, -0.038)
    for x, width, top, slot in DRAIN_RAILS:
        plate('Drain rail', slot, -x, 0, width, span * 2, top)
    count = 2 * round(span / DRAIN_PITCH)
    width, length, top, bevel = DRAIN_BAR
    for i in range(count):
        y = (i + 0.5 - count / 2) * (2 * span / count)
        plate('Drain', 'grate', -DRAIN_CENTER, y, length, width, top, bevel)
    for i in range(4):
        y = (i - 1.5) * span / 2
        plate('Load strip', 'border', -1.681, y, 0.899, span / 2 - 0.014, -0.001)
        plate('Edge paint', 'oxide', -2.101, y, 0.041, span / 2 - 0.035, 0.001, 0.001)
        for j in range(8):
            plate('Grip', 'grate', -1.928, y + (j - 3.5) * 0.112, 0.181, 0.069, 0.002, 0.003)
        for dy in (-0.858, 0.858):
            plate('Flush lift', 'iron', -1.45, y + dy, 0.063, 0.215, 0.0015, 0.003)
            plate('Hand slot', 'seal', -1.45, y + dy, 0.031, 0.138, 0.0035, 0.002)


def transfer(parent):
    """The ceiling links the branch to the main overhead services."""
    s = Section(parent, 'Junction')
    s.box('Link', 'belt', 0, 0, 2.286, 3.191, 9.981, 0.208, 0.01)
    for i in range(3):
        s.box(
            'Return pipe',
            ('iron', 'alloy', 'band')[i],
            0,
            (i - 1) * 0.286,
            2.106,
            3.01,
            0.146,
            0.157,
            0.032,
        )
    for i in (-1, 1):
        s.box('Guide frame', 'iron', 0, i * 1.12, 1.967, 3.08, 0.326, 0.195, 0.013)
        s.box('Way light', 'slat', 0, i * 1.12, 1.862, 3.04, 0.158, 0.032, 0.009)
        s.box('Gasket', 'belt', 0, i * 1.423, 1.993, 3.08, 0.206, 0.417, 0.012)
        for j in range(6):
            s.box('Fill', 'grate', 0, i * (1.701 + j * 0.263), 2.157, 3.078, 0.232, 0.17, 0.008)


def isolation(parent):
    """Shut pressure barrier at an impassable end. The seal is under strain."""
    s = Section(parent, 'Isolated compartment')
    box = s.box
    box('Spall shield', 'seal', 0, -0.095, 0.41, 10.448, 0.223, 3.92, 0.01)
    box('Bulkhead', 'iron', 0, 0.021, 0.112, 8.92, 0.121, 3.49, 0.01)
    for i in range(9):
        x = (i - 4) * 0.851
        box('Shutter', 'belt', x, 0.096, 0.125, 0.823, 0.154, 2.844, 0.021)
        box('Strengthener', 'iron', x, 0.18, 0.125, 0.136, 0.071, 2.816, 0.018)
    for side in (-1, 1):
        x = side * 2.34
        box('Coupler', 'oxide', x, 0.27, 0.194, 0.482, 0.296, 3.262, 0.028)
        box('Service rail', 'ruby', x, 0.444, 0.223, 0.346, 0.121, 3.173, 0.026)
        for z in (0.41, 0.59, 0.77):
            box('Trip indicator', 'lamp', x, 0.513, z, 0.198, 0.045, 0.081, 0.008)
        for z in (-0.92, 1.3):
            box('Keeper', 'alloy', x, 0.503, z, 0.526, 0.113, 0.111, 0.009)
    for i, z in enumerate([-0.629, 0.102, 1.051]):
        rail = box('Racked brace', 'iron', 0, 0.624, z, 5.187, 0.135, 0.287, 0.024)
        rail.rotation_euler.y = radians(2 - i * 2)
    # Break up the regular mass behind the smoke without moving its source.
    for i in range(4):
        tube(
            s,
            'Displaced conduit',
            'band' if i == 2 else 'iron',
            [
                (-3.65, 0.285, 1.41 - i * 0.107),
                (-2.21, 0.764, 1.201 - i * 0.121),
                (-0.8, 1.211, 0.936 - i * 0.129),
                (0.186, 1.313, 0.788 - i * 0.161),
                (1.335, 0.863, 1.162 - i * 0.101),
                (3.49, 0.266, 1.365 - i * 0.086),
            ],
            0.044,
        )
    # The two port shutters remain secured above the fallen crew member.
    # Only the centre and starboard plates have kicked out across the floor.
    for i in range(2, 5):
        x = (i - 2) * 1.06
        panel = box(
            'Dislodged plate', 'kick' if i % 2 else 'belt', x, 0.861, -0.85, 1.245, 0.146, 0.988, 0.034
        )
        panel.rotation_euler.x = radians(19 + i * 6)
        panel.rotation_euler.z = radians(6 - 3 * i)


def throat_side(s, sign, *, duel=False):
    """Wrap the end of the long passage liner around the open side of the hatch."""
    # The longitudinal wall ends 3.33 m either side of the hatch axis.
    # Follow its two rolls back to the waist, leaving the cross view open.
    face, edge = [], []
    for top in (False, True):
        for i in range(25):
            t = (24-i if top else i) / 24
            if duel:
                # The duel jamb is capped by a complete pressed rib. Back
                # that rib up to the shutter without burying the lamp face.
                y, z = liner_roll(top, t, -.06)
                near = THROAT_HALF-.012
                outer = THROAT_HALF+LINER_RIB-.008
                face.append([(sign*x, depth, z) for x, depth in
                             ((near, -.054), (outer, -.054),
                              (outer, y+5.345), (near, y+5.345))])
                inner_y, inner_z = liner_roll(top, t, .012)
                edge.append([(sign*x, depth, h) for x, depth, h in
                             ((near-.008, y+5.327, z), (near+.026, y+5.327, z),
                              (near+.026, inner_y+5.345, inner_z), (near-.008, inner_y+5.345, inner_z))])
                continue
            y, z = roll(top, t, .076)
            inner_y, inner_z = roll(top, t, .190)
            if top:
                # The transverse ceiling is lower than the main run.
                z = .51 + .90 * (z - .51)
                inner_z = .51 + .90 * (inner_z - .51)
            y += 5.366
            inner_y += 5.366
            face.append([(sign * x, depth, z) for x, depth in
                         ((2.947, -.054), (3.37, -.054), (3.37, y), (2.947, y))])
            edge.append([(sign * x, d, h) for x, d, h in
                         ((2.923, y-.012, z), (3.36, y-.012, z),
                          (3.36, inner_y, inner_z), (2.923, inner_y, inner_z))])
    # Continue behind the deck and overhead liner at the ends of the roll.
    face.insert(0, [(x, y, DECK-.02) for x, y, _ in face[0]])
    if not duel:
        face.append([(x, y, 1.64) for x, y, _ in face[-1]])
    # Both ends sit under the trim. Add samples across the exposed enamel
    # so the bake does not stretch the contact shadow over the whole face.
    for row in face:
        x, y, z = row[3]
        row.extend((x, y + (-.054-y)*i/18, z) for i in range(1, 18))
    n = len(face[0])
    last = (len(face)-1)*n
    faces = [tuple(range(n)), tuple(range(last, last+n))]
    for a in range(0, last, n):
        for j in range(n):
            k = (j+1) % n
            faces.append((a+j, a+k, a+n+k, a+n+j))
    s.solid('Liner return', 'hull', [p for row in face for p in row], faces, .003)
    sweep(s, 'Rolled edge', 'claret', edge, .003 if duel else .005)
    if duel:
        s.box('Waist stripe', 'claret', sign*2.931, .23, .18, .019, .428, .63, .003)
        return
    s.box('Waist stripe', 'claret', sign * 2.944, .269, .18, .018, .576, .66, .004)


def vestibule(parent, *, duel=False):
    """Short threshold between the transverse hatch and the deck. +Y leads in."""
    s = Section(parent, 'Entry throat')
    b = s.box
    b('Frame', 'iron', 0, 1.504, DECK - 0.059, 5.995, 3.021, 0.099, 0.004)
    for side in (-1, 1):
        throat_side(s, side, duel=duel)
        for x in (side * 2.194, side * 1.589):
            b('Sleeve', 'iron', x, 1.32, 1.577, 0.119, 2.659, 0.155, 0.012)
        b('Margin', 'iron', side * 2.625, 1.49, DECK-.023, .728, 2.98, .044, .004)
        b('Guard', 'rim', side * 2.257, 1.49, DECK-.012, .024, 2.98, .029, .003)
        for y, length in ((.349, .68), (1.397, 1.387), (2.536, .865)):
            b('Mat', 'matting', side * 1.925, y, DECK-.018, .636, length, .041, .006)
        for y in (.72, 2.073):
            b('Tie', 'alloy', side * 2.63, y, DECK-.003, .67, .102, .016, .003)
            for dx in (-.218, .218):
                b('Recess', 'seal', side * 2.63 + dx, y, DECK+.005, .083, .035, .004, .001)
    # Object2761 locates the two ties either side of the luminous crossing.
    # Keep the central tread flush with the rubber strips and the shutter.
    for y, length in ((.349, .68), (2.536, .865)):
        b('Apron', 'oxide', 0, y, DECK-.018, 3.194, length, .041, .005)
    b('Bed', 'seal', 0, 1.397, DECK-.013, 3.192, 1.388, .033, .004)
    for x in (-1.05, 0, 1.05):
        if duel:
            for y in (1.02, 1.774):
                b('Prism rim', 'alloy', x, y, DECK+.002, 1.046, .532, .009, .003)
                prism = b('Deck prism', 'lens', x, y, DECK+.006, 1.022, .485, .009, .003)
                for loop in prism.data.uv_layers.active.data:
                    u, v = loop.uv
                    loop.uv = (.5+.86*(u-x), .5+.91*(v-y))
            b('Divider', 'oxide', x, 1.397, DECK+.001, 1.037, .212, .018, .003)
        else:
            for i in range(4):
                y = 1.397 + (i-1.5) * .33
                b('Deck prism', 'guide', x, y, DECK+.004, 1.008, .273, .012, .003)
                b('Cross strap', 'alloy', x, y, DECK+.009, .035, .298, .005, .001)
    # The side camera rides the original throat wall. Keep the lights in
    # the 262 mm reveal between the door slot and the face of object2746.
    for sign in (-1, 1):
        def point(depth, radius, angle, sign=sign):
            return sign * (1.045 + radius * cos(angle)), depth, .096 + radius * sin(angle)

        reveal_lights(s, point, -.134, 1.347)
        # The pale waist crosses the burgundy corners on both sides.
        for low, high, mat in ((-1.28, -.245, 'frame'), (-.245, .362, 'hull'), (.362, 1.55, 'frame')):
            rows = []
            for i in range(33):
                z = low + (high - low) * i / 32
                u = 1.045 + sqrt(max(.508**2, 1.37**2 - (z - .096)**2))
                rows.append([(sign * x, y, z) for x, y in
                             ((u, -.060), (3.01, -.060), (3.01, -.004), (u, -.004))])
            if duel:
                # The track ends 8 mm in front of the nominal wall plane.
                rows = [[(x, y+.048, z) for x, y, z in row] for row in rows]
            sweep(s, 'Hatch corner', mat, rows, .003)
    b('Header', 'hull', 0, .014 if duel else -.034, 1.505, 3.15, .045, .157, .004)
    b('Lid', 'belt', 0, 1.267, 1.631, 5.89, 2.746, 0.14, 0.014)
    if duel:
        # Meet the pressing at the cut ends of the two strainers.
        b('Apron lip', 'oxide', 0, 3.067, DECK-.019, 5.894, .198, .038, .002)
        # The disabled hatch is lit from below. The ceiling carries three
        # transverse painted bands between two rows of ventilation slots.
        b('Cap', 'pearl', 0, 1.294, 1.564, 3.035, 2.545, .096, .015)
        for y in (.87, 1.294, 1.718):
            b('Band', 'wine', 0, y, 1.514, 2.97, .136, .012, .003)
        for y in (.361, 2.227):
            for row in (-1, 1):
                for i in range(-9, 10):
                    b('Slot', 'seal', i*.152, y+row*.069, 1.513, .094, .054, .013, .005)
        return
    for x in (-0.946, 0.946):
        b('Cap', 'pearl', x, 1.294, 1.564, 1.812, 2.545, 0.096, 0.015)
        b('Recess', 'iron', x, 1.305, 1.513, 0.46, 1.727, 0.04, 0.01)
        b('Fixture', 'seal', x, 1.305, 1.482, 0.31, 1.586, 0.039, 0.009)
        b('Exit lamp', 'white', x, 1.305, 1.461, 0.178, 1.483, 0.019, 0.006)


ASSEMBLIES = [
    ('Turn', elbow),
    ('Landing', transfer),
    ('BranchDeck', junction_deck),
    ('Closure', isolation),
    ('Throat', vestibule),
    *CASUALTY,
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Junction.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Use a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.12)
