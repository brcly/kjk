"""Quarter-turn, junction deck and pressure closures for the Republic passage kit."""

import sys
from math import atan2, cos, pi, radians, sin
from pathlib import Path

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_casualty import ASSEMBLIES as CASUALTY
from blender_export import export
from blender_headwall import Section
from blender_passage import DECK, DRAIN_BAR, DRAIN_CENTER, DRAIN_PITCH, DRAIN_RAILS, roll, tube
from blender_republic import library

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

    for top in (True, False):
        sweep('Return seal', 'seal', shell(top, 0, 1, -0.025) + shell(top, 0, 1, -0.081)[::-1])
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


def curved_drain(s, base, point, sx, sy, span):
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


def junction_deck(parent, *, cross=False):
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
    branches = (-1, 1) if cross else (1,)
    for side in branches:
        plate('Branch pan', 'seal', side * (RADIUS + half) / 2, 0, RADIUS - half, half * 2, -0.038)

    for sx in (-1, 1):
        for sy in (-1, 1):
            if cross:
                # Cut the four surrounding plates to the actual service ring.
                arc = [
                    (sx * 1.197 * cos(i * pi / 36), sy * 1.197 * sin(i * pi / 36))
                    for i in range(19)
                ]
                end = half - 0.007
                sheet(
                    'Cover quadrant',
                    'walk',
                    arc + [(0, sy * end), (sx * end, sy * end), (sx * end, 0)],
                )
            else:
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

    if not cross:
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


def vestibule(parent):
    """Short threshold between the transverse hatch and the deck. +Y leads in."""
    s = Section(parent, 'Entry throat')
    b = s.box
    b('Frame', 'iron', 0, 1.504, DECK - 0.059, 5.995, 3.021, 0.099, 0.004)
    for side in (-1, 1):
        x = side * 2.254
        b('Side plate', 'plate', x, 1.51, DECK - 0.029, 1.436, 2.969, 0.056, 0.008)
        for j in range(3):
            y = 0.53 + j * 0.965
            b('Light well', 'seal', x, y, DECK - 0.018, 1.129, 0.723, 0.047, 0.009)
            for k in range(4):
                b(
                    'Deck light',
                    'cove',
                    x,
                    y + (k - 1.5) * 0.144,
                    DECK + 0.006,
                    0.881,
                    0.082,
                    0.016,
                    0.004,
                )
            for dx in (-0.379, 0.379):
                b('Reinforcement', 'rim', x + dx, y, DECK + 0.012, 0.029, 0.704, 0.012, 0.002)
        b('Guard', 'ruby', side * 1.59, 1.494, DECK - 0.014, 0.107, 2.948, 0.049, 0.005)
        b('Brace', 'belt', side * 2.822, 1.295, 1.391, 0.267, 2.522, 0.285, 0.031)
        b('Fairlead', 'hull', side * 2.811, 1.482, 1.262, 0.238, 2.576, 0.113, 0.022)
        for x in (side * 2.194, side * 1.589):
            b('Sleeve', 'iron', x, 1.32, 1.577, 0.119, 2.659, 0.155, 0.012)
    for j in range(3):
        y = 0.529 + j * 0.965
        b('Tread', 'walk', 0, y, DECK - 0.026, 3.047, 0.942, 0.052, 0.009)
        for side in (-1, 1):
            for i in range(5):
                b(
                    'Grip',
                    'grate',
                    side * 1.215,
                    y + (i - 2) * 0.118,
                    DECK + 0.001,
                    0.348,
                    0.044,
                    0.005,
                    0.002,
                )
    # End the liner against a continuous reveal. Corner panels stop light
    # leaks around the circular portal without touching the moving door.
    for sign in (-1, 1):
        b('Jamb', 'iron', sign * 2.966, 1.322, 0.13, 0.154, 2.782, 3.04, 0.008)
        b('Cheek', 'hull', sign * 2.874, 1.29, 0.13, 0.131, 2.53, 2.752, 0.012)
        b('Stripe', 'ruby', sign * 2.793, 1.295, 0.059, 0.057, 2.577, 0.605, 0.006)
        b('Bumper', 'alloy', sign * 2.757, 1.295, -0.247, 0.048, 2.55, 0.077, 0.006)
        b('Arch stop', 'frame', sign * 2.679, 0.036, 0.141, 0.678, 0.157, 2.972, 0.018)
        b('Reveal', 'alloy', sign * 2.472, 0.117, 0.073, 0.081, 0.08, 2.569, 0.009)
        for z in (-0.76, 0.902):
            b('Catch', 'iron', sign * 2.749, 0.426, z, 0.115, 0.316, 0.173, 0.018)
            b('Check', 'lamp', sign * 2.684, 0.42, z, 0.025, 0.183, 0.071, 0.005)
    b('Lid', 'belt', 0, 1.267, 1.631, 5.89, 2.746, 0.14, 0.014)
    for x in (-0.946, 0.946):
        b('Cap', 'pearl', x, 1.294, 1.564, 1.812, 2.545, 0.096, 0.015)
        b('Recess', 'iron', x, 1.305, 1.513, 0.46, 1.727, 0.04, 0.01)
        b('Fixture', 'seal', x, 1.305, 1.482, 0.31, 1.586, 0.039, 0.009)
        b('Exit lamp', 'white', x, 1.305, 1.461, 0.178, 1.483, 0.019, 0.006)


ASSEMBLIES = [
    ('Turn', elbow),
    ('Landing', transfer),
    ('BranchDeck', junction_deck),
    ('CrossDeck', lambda p: junction_deck(p, cross=True)),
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
