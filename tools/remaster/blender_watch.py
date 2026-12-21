"""Modular overhead service, station and transfer-table fittings for Republic support spaces."""

import sys
from math import cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_freight import canister, cassette, drum, load_drum, pallet, vent_case
from blender_headwall import Section
from blender_passage import DECK, outline, tube
from blender_props import locker
from blender_republic import library, pressed_cover
from blender_transfer import canopy, overhead, transfer_deck, transverse, wall
from transfer_layout import SOFFIT

SPAN = 3.822


def ribs(parent, suspended=False, *, illuminated=False):
    """Leave the broad oxide paint uninterrupted across the shoulders."""
    s = Section(parent, 'Transverse bent')

    def rail(name, material, profile, a, b, depth, edge, centre=0):
        # Connect corresponding stations explicitly. Triangulating a single
        # concave band can span the aisle when a flange turns under the foot.
        vertices = [
            (x + t * nx, y + centre, z + t * nz)
            for x, z, nx, nz in profile
            for t, y in ((a, -depth), (b, -depth), (b, depth), (a, depth))
        ]
        n = len(vertices)
        faces = [(0, 1, 2, 3), (n - 4, n - 3, n - 2, n - 1)]
        for i in range(0, n - 4, 4):
            for k in range(4):
                l, m = i + k, i + (k + 1) % 4
                faces.append((l, m, m + 4, l + 4))
        s.solid(name, material, vertices, faces, edge)

    side = [
        (4.53, DECK, 0.83, -0.35),
        (4.58, -1.095, 0.88, -0.28),
        (4.68, -0.529, 0.962, -0.12),
        (4.71, -0.162, 1, -0.076),
        (4.69, 0.325, 1, 0.077),
        (4.45, 0.973, 0.951, 0.422),
        (3.76, 1.395, 0.576, 0.825),
        (2.834, 1.619, 0.227, 1),
        (1.154, 1.837, 0.127, 1),
    ]
    if suspended:
        # Terminate the middle frame on wall brackets above the stowed cargo.
        side[:3] = [(4.86, -0.211, 1, 0)]
    arch = [(-x, z, -nx, nz) for x, z, nx, nz in side] + [(0, 1.855, 0, 1)] + side[::-1]
    rail('Footing', 'iron', arch, 0.015, 0.806, 0.39, 0.021)
    rail('Paint mass', 'enamel', arch, -0.031, 0.704, 0.414, 0.021)
    rail('Edge guard', 'oxide', arch, 0.603, 0.684, 0.437, 0.007)
    rail('Tip', 'ruby', arch, -0.062, 0.023, 0.428, 0.012)
    if illuminated:
        # Return the enamel around the intrados. A narrow, inward-facing
        # strip leaves the shoulders red even at a grazing angle.
        crown = arch[len(side) - 3:len(side) + 4]
        rail('Enamel return', 'enamel', arch, -0.084, -0.015, 0.424, 0.009)
        rail('Crown socket', 'iron', crown, -0.111, -0.077, 0.129, 0.006)
        rail('Opal glass', 'white', crown, -0.121, -0.102, 0.086, 0.005)
        for sign in (-1, 1):
            points = [(sign * x, z, sign * nx, nz) for x, z, nx, nz in side]
            lower = points[:-3] if suspended else points[1:-3]
            rail('Rebate', 'iron', lower, -0.121, -0.078, 0.14, 0.008)
            rail('Guide', 'guide', lower, -0.131, -0.109, 0.086, 0.006)
            for x, z, nx, nz in points[-3:]:
                clip = s.box('Retainer', 'alloy', x - nx * 0.112, 0, z - nz * 0.112,
                             0.047, 0.309, 0.056, 0.005)
                clip.rotation_euler.y = sign * 0.24
            for face in (-1, 1):
                for h in (0.52, 0.613, 0.706):
                    s.box('Dash', 'pearl', sign * 4.898, face * 0.422, h,
                          0.163, 0.025, 0.046, 0.004)
    else:
        # The white stripe crosses both cheeks and the underside. The
        # crew sees the lamp in the waist of the rib, never on its crown.
        for sign in (-1, 1):
            points = [(sign*x, z, sign*nx, nz) for x, z, nx, nz in side]
            waist = points[-6:-4]
            rail('Waist enamel', 'pearl', waist, -.078, -.015, .433, .008)
            run = points[-7:-3] if not suspended else points[:3]
            rail('Lamp bed', 'seal', run, -.091, -.049, .166, .009)
            rail('Opal', 'guide', run, -.105, -.085, .112, .004)
            for edge in (-1, 1):
                # Side bezels stand proud of the glass by 9 mm.
                rail('Bezel', 'alloy', run, -.114, -.084, .017, .003, edge*.129)
    for sign in (-1, 1):
        for x, z, nx, nz in side[-3:]:
            s.box(
                'Locking clip',
                'alloy',
                sign * (x + nx * 0.325),
                0,
                z + nz * 0.325,
                0.034,
                0.912,
                0.295,
                0.006,
            )
        # Keep the original waist stripe across the thickest part of the arch.
        rail(
            'Paint return',
            'hull',
            [(sign * x, z, sign * nx, nz) for x, z, nx, nz in side[-6:-4]],
            -0.036,
            0.692,
            0.448,
            0.01,
        )
        if suspended:
            s.box('Bracket', 'iron', sign * 5.064, 0, -0.194, 1.022, 0.859, 0.173, 0.019)
            s.box('Return', 'enamel', sign * 5.244, 0, 0.589, 1.435, 0.816, 1.47, 0.021)
            for face in (-1, 1):
                s.box('Clamp', 'alloy', sign * 5.039, face * 0.414, 0.695, 0.14, 0.052, 1.234, 0.014)
                for h in (0.181, 1.246):
                    s.knob('Fixture', 'rim', sign * 5.039, face * 0.451 - 0.025, h, 0.045, 0.05, 8)
            s.box('Marker', 'read', sign * 4.827, 0, -0.282, 0.431, 0.311, 0.042, 0.009)
            continue
        s.box('Seat', 'belt', sign * 4.831, 0, -1.184, 0.734, 0.958, 0.173, 0.018)
        rail(
            'Sill reveal',
            'seal',
            [(sign * x, z, sign * nx, nz) for x, z, nx, nz in side[:4]],
            0.234,
            0.482,
            0.433,
            0.011,
        )
        rail(
            'Sill stripe',
            'hull',
            [(sign * x, z, sign * nx, nz) for x, z, nx, nz in side[:4]],
            0.269,
            0.444,
            0.444,
            0.009,
        )
        for face in (-1, 1):
            s.box('Sill light', 'lamp', sign * 4.754, face * 0.483, -1.167, 0.346, 0.022, 0.043, 0.004)
            s.box('Collar', 'alloy', sign * 4.987, face * 0.452, 0.07, 0.177, 0.044, 0.321, 0.01)
            s.box('Index', 'oxide', sign * 4.987, face * 0.476, 0.071, 0.056, 0.012, 0.208, 0.002)
        s.box('Spine', 'ruby', sign * 5.141, 0, 0.129, 0.593, 0.621, 2.606, 0.034)


def equipment_roof(parent):
    """Pale arched ceiling and twin access housings above the island."""
    s = Section(parent, 'Service ceiling')
    b = s.box
    b('Outer skin', 'belt', 0, 0, 2.48, 12.67, SPAN, .23)
    for sign in (-1, 1):
        # Meet the glazing reveal on the same datum as the closed wall.
        profile = [(1.16, 2.176), (3.64, 2.176), (4.56, 2.019),
                   (5.16, 1.81), (5.54, 1.543), (6.25, 1.543)]
        def fold(label, slot, a, c, depth, offset, sign=sign, profile=profile):
            section = [(sign*x, z+dz) for dz, row in
                       ((offset, profile), (offset+depth, reversed(profile))) for x, z in row]
            s.profile(label, slot, section, a, c, .009)
        fold('Cove pan', 'iron', -SPAN/2, SPAN/2, .326, .041)
        for side in (-1, 1):
            y = side*SPAN/4
            fold('Pressed canopy', 'hull', y-SPAN/4+.006, y+SPAN/4-.006, .076, 0)
            b('Seal', 'belt', sign*2.681, y, 2.176, 1.43, 1.588, .047, .015)
            b('Hatch', 'pearl', sign*2.681, y, 2.155, 1.392, 1.549, .038, .01)
            for k in (-1, 1):
                b('Flush catch', 'rim', sign*3.218, y+k*.587, 2.132, .123, .043, .02)
            # The two pale electronics cassettes flank the centre feed.
            x = sign*.705
            b('Recess', 'seal', x, y, 2.302, 1.229, SPAN/2, .227)
            b('Pod', 'locker', x, y, 2.153, 1.16, SPAN/2-.023, .248, .041)
    b('Feed channel', 'iron', 0, 0, 2.238, .276, SPAN, .43)
    b('Feed cover', 'frame', 0, 0, 2.027, .191, SPAN, .073)


def overhead_controls(parent):
    """Fit the faces between ribs, independent of the roof bay pitch."""
    b = Section(parent, 'Ceiling instruments').box
    for sign in (-1, 1):
        x = sign*.705
        y = 0
        b('Face gasket', 'iron', x, y, 2.035, .879, .518, .051, .019)
        b('Porcelain face', 'pearl', x, y, 2.012, .837, .481, .038, .014)
        for i in range(5):
            b('Breaker', 'iron', x+sign*(.045+i*.065), y, 1.989, .041, .338, .022, .004)
        for i in (-1, 0, 1):
            b('Index', 'read' if i == 0 else 'belt', x-sign*.192,
              y+i*.104, 1.989, .257, .061, .02, .004)


def ceiling(parent, *, transfer=False):
    s = Section(parent, 'Headliner')
    box = s.box
    box('Shadow return', 'seal', 0, 0, 2.509, 12.74, SPAN, 0.202, 0.005)
    for sign in (-1, 1):
        box('Rafter', 'belt', sign * 4.044, 0, 2.106, 0.617, SPAN, 0.79, 0.018)
        box('Soffit', 'pearl', sign * 4.951, 0, 1.658, 1.925, SPAN, 0.181, 0.027)
        box('Hood', 'iron', sign * 4.234, 0, 1.515, 0.488, SPAN, 0.141, 0.011)
        for y in (-0.953, 0.953):
            box('Paint', 'hull', sign * 2.519, y, 2.303, 2.351, 1.876, 0.294, 0.024)
            box('Trap', 'iron', sign * 3.29, y, 2.152, 0.489, 1.495, 0.044, 0.016)
            for k in range(7):
                box(
                    'Vent fin',
                    'grate',
                    sign * 3.29,
                    y + (k - 3) * 0.186,
                    2.123,
                    0.396,
                    0.054,
                    0.049,
                    0.005,
                )
            box('Shoulder', 'alloy', sign * 1.27, y, 2.249, 0.091, 1.876, 0.338, 0.012)
            box('Luminaire', 'iron', sign * 0.944, y, 2.314, 0.502, 1.871, 0.296, 0.027)
            box('Ceramic', 'hull', sign * 0.944, y, 2.154, 0.434, 1.686, 0.054, 0.012)
            box('Glass', 'slat', sign * 0.944, y, 2.111, 0.264, 1.46, 0.062, 0.014)
            for j in (-1, 0, 1):
                box('Bridge', 'alloy', sign * 0.944, y + j * 0.568, 2.076, 0.383, 0.029, 0.04, 0.003)
    box('Spine', 'iron', 0, 0, 2.336, 1.287, SPAN, 0.215, 0.027)
    for i in (-1, 0, 1):
        box('Service route', 'alloy' if i else 'band', i * 0.287, 0, 2.213, 0.107, SPAN, 0.116, 0.021)
    for y in (-1.456, 1.456):
        box('Cross member', 'belt', 0, y, 2.133, 1.47, 0.122, 0.097, 0.011)
    if transfer:
        for sign in (-1, 1):
            for x, r, mat in ((2.21, 0.081, 'belt'), (2.405, 0.056, 'alloy')):
                path = [(x * sign, y, 2.084) for y in (-SPAN / 2, SPAN / 2)]
                tube(s, 'Return main', mat, path, r, 16)
                for a in (-1.32, 1.32):
                    tube(s, 'Swage', 'rim', [(sign * x, a + j, 2.084) for j in (-0.043, 0.043)],
                         r + 0.011, 16)
            for y in (-1.417, 1.417):
                box('Clamp', 'iron', sign * 2.302, y, 2.071, 0.473, 0.089, 0.23, 0.019)
            box('Access well', 'iron', sign * 1.646, 0, 2.147, 0.447, 2.21, 0.084, 0.018)
            for j in range(8):
                box('Cap', 'ruby', sign * 1.646, (j - 3.5) * 0.259, 2.103,
                    0.372, 0.239, 0.068, 0.011)


def deck(parent):
    s = Section(parent, 'Load deck')

    def tile(name, mat, x, y, w, h, d=0, edge=0.007):
        s.box(name, mat, x, y, DECK + d - 0.046, w, h, 0.092, edge)

    tile('Substrate', 'seal', 0, 0, 12.23, SPAN, -0.042, 0.002)
    for sign in (-1, 1):
        for j in range(3):
            y = (j - 1) * SPAN / 3
            tile('Center', 'passdeck', sign * 0.644, y, 1.273, SPAN / 3 - 0.016)
            tile('Paved aisle', 'passdeck', sign * 2.175, y, 1.749, SPAN / 3 - 0.016)
            tile('Band', 'passdeck', sign * 3.168, y, 0.207, SPAN / 3 - 0.014, -0.003)
            tile('Load zone', 'matting', sign * 3.762, y, .95, SPAN/3-.035, -.001, .013)
        tile('Cable tray', 'iron', sign * 5.143, 0, 1.83, SPAN, -0.019)
        for x in (4.303, 4.981, 5.611):
            tile('Grip strip', 'alloy', sign * x, 0, 0.077, SPAN, -0.004)
        for k in range(28):
            tile('Louver', 'grate', sign * 4.662, (k - 13.5) * SPAN / 28, 0.533, 0.065, -0.007, 0.002)


def keys(p, x, z, n):
    box = p.box
    box('Contact block', 'seal', x, 0.021, z, 0.062 * n + 0.06, 0.056, 0.133, 0.007)
    for i in range(n):
        tint = ('hull', 'iron', 'hull', 'band', 'lamp', 'iron', 'led')[i % 7]
        box('Plunger', tint, x + (i - (n - 1) * 0.5) * 0.062, 0.058, z, 0.047, 0.038, 0.081, 0.008)


def upper_liner(parent):
    """Return the plain wall above the opal strip into the folded ceiling."""
    s = Section(parent, 'Rolled shoulder')
    s.frame @= Matrix.Rotation(pi / 2, 4, 'Z')
    # The back of the lamp box and the underside of the cove pan
    # establish the two tangents. Press the inset from the same section.
    curve = [(-5.731, .539), (-5.704, .879), (-5.645, 1.138),
             (-5.540, 1.374), (-5.391, 1.570), (-5.112, 1.851)]

    def sweep(label, mat, points, centre, width, back, front, bevel):
        section = [(y + offset, z) for offset, row in
                   ((back, points), (front, reversed(points))) for y, z in row]
        s.profile(label, mat, section, centre-width/2, centre+width/2, bevel)

    sweep('Bed', 'iron', curve, 0, SPAN, -.221, -.034, .005)
    for i in (-1, 0, 1):
        x = i * SPAN / 3
        sweep('Enamel', 'hull', curve, x, SPAN/3-.013, -.067, 0, .008)
        sweep('Rabbet', 'rim', curve[1:5], x, .948, -.012, .012, .007)
        sweep('Access plate', 'pearl', curve[1:5], x, .911, .006, .025, .006)


def bank(parent, *, glazing=False, freight=False, dispatch=False, setback=0, failed=False, station=None, wall_only=False, rail=False):
    """A wardrobe-sized plug-in distribution cabinet, facing local +Y."""
    s = Section(parent, 'Wall plenum')
    b = s.box
    if glazing:
        b('Lower sill', 'iron', 0, -6.034, 0.395, SPAN, 0.479, 0.396, 0.014)
        b('Reveal', 'pearl', 0, -5.985, 0.568, SPAN, 0.607, 0.159, 0.018)
        b('Edge', 'alloy', 0, -5.664, 0.535, SPAN, 0.058, 0.125, 0.011)
        b('Upper reveal', 'iron', 0, -5.463, 1.684, SPAN, 1.102, 0.224, 0.009)
        b('Coaming', 'rim', 0, -5.214, 1.571, SPAN, 0.453, 0.163, 0.016)
        for sign in (-1, 1):
            b(
                'Weather strip',
                'seal',
                sign * SPAN * 0.25,
                -5.879,
                0.644,
                SPAN * 0.49,
                0.184,
                0.051,
                0.008,
            )
            b('Lock', 'ruby', sign * SPAN * 0.25, -5.696, 0.601, 0.568, 0.232, 0.101, 0.021)
    elif wall_only or rail:
        upper_liner(parent)
    else:
        b('Backing', 'iron', 0, -6.151, 0.181, SPAN, 0.25, 3.046)
        b('Fascia', 'hull', 0, -6.003, 0.941, SPAN - 0.01, 0.143, 1.49, 0.019)
        b('Return', 'iron', 0, -5.859, 1.423, SPAN, 0.358, 0.129, 0.021)
        for i in range(3):
            x = (i - 1) * SPAN / 3
            if failed and i == 0:
                b('Recess', 'seal', x, -5.906, 0.957, 1.225, 0.088, 0.796, 0.021)
                for j in range(6):
                    dx = x + (j - 2.5) * 0.183
                    b('Rectifier', 'belt', dx, -5.821, 0.932, 0.157, 0.125, 0.655, 0.017)
                    b('Plug', 'alloy', dx, -5.737, 1.162, 0.11, 0.064, 0.133, 0.012)
                    b('Trip', 'lamp' if j < 3 else 'iron', dx, -5.697, 1.166, 0.061, 0.03, 0.043, 0.004)
                for j in range(3):
                    tube(s, 'Jumper', ('oxide', 'iron', 'band')[j], [
                        (x - 0.454 + j * 0.183, -5.746, 1.115),
                        (x - 0.451 + j * 0.181, -5.523, 0.915),
                        (x - 0.331 + j * 0.15, -5.474, 0.788 - j * 0.041),
                        (x - 0.141 + j * 0.151, -5.512, 0.747 - j * 0.038),
                        (x + 0.036 + j * 0.171, -5.615, 0.889),
                        (x + 0.091 + j * 0.183, -5.743, 1.113)], 0.022)
                continue
            b('Seal', 'belt', x, -5.929, .951, SPAN/3-.019, .062, .823, .018)
            pressed_cover(s, 'locker', x, -5.868, .951, SPAN/3-.027, .809)
            b('Cam seat', 'belt', x, -5.882, .67, .303, .014, .107, .006)
            b('Cam', 'alloy', x, -5.868, .666, .225, .029, .063, .008)
            for dx in (-0.584, 0.584):
                s.bolt(x + dx, -5.868, 1.217)
    if station:
        # Raise the light belt clear of the standing console.
        s.frame @= Matrix.Translation((0, -0.21 if station == 'dispatch' else -0.064, 0.386))
    b('Box', 'seal', 0, -5.872, 0.221, SPAN, 0.398, 0.663, 0.018)
    b('Header', 'ruby', 0, -5.642, -0.074, SPAN, 0.234, 0.185, 0.011)
    for k in (-1, 1):
        x = k * SPAN / 4
        b('Lamp bed', 'alloy', x, -5.667, 0.232, SPAN / 2 - 0.033, 0.163, 0.483, 0.018)
        b('Gasket', 'seal', x, -5.575, 0.223, SPAN / 2 - 0.082, 0.092, 0.353, 0.013)
        for z in (0.152, 0.294):
            mat = 'belt' if failed and (k < 0 or z > 0.2) else 'white'
            b('Fluorescent', mat, x, -5.522, z, SPAN/2-.142, .035, .115, .009)
        for z in (.067, .223, .379):
            b('Lens stop', 'iron', x, -5.511, z, SPAN/2-.087, .061, .026, .004)
    if station:
        transfer_desk(parent, station)
        return
    b('Slab', 'belt', 0, -5.784 - setback, -0.68, SPAN, 0.597, 1.178, 0.024)
    if wall_only:
        return
    b('Toe', 'oxide', 0, -5.333 - setback, -1.099, SPAN, 0.696, 0.302, 0.026)
    b('Kick', 'rim', 0, -4.962 - setback, -1.012, SPAN, 0.08, 0.068, 0.007)
    if dispatch:
        distribution(parent)
        return
    if rail:
        # A fixed load rail can continue into a frame or behind a live crate.
        # Keep releases on the accessible faces of the cargo.
        b('Liner', 'locker', 0, -5.366, -.534, SPAN, .297, .846, .018)
        for z in (-.782, -.321):
            b('Runner', 'iron', 0, -5.179, z, SPAN, .11, .132, .012)
            b('Rub strip', 'wine', 0, -5.117, z, SPAN, .038, .072, .005)
            for i in range(12):
                x = (i - 5.5) * SPAN / 12
                b('Tie slot', 'seal', x, -5.096, z, .157, .012, .035, .005)
        return
    if freight:
        # Flush restraints leave space for the original containers and crew.
        for i in range(4):
            x = (i - 1.5) * SPAN / 4
            p = Section(parent, 'Cargo restraint', (x, -5.298 - setback, -0.596), 29)
            panel = p.box
            panel('Bay', 'oxide', 0, -0.121, 0, 0.95, 0.369, 0.974, 0.017)
            panel('Enamel', 'locker', 0, 0.043, 0.023, 0.883, 0.078, 0.818, 0.018)
            panel('Track', 'belt', 0, 0.089, 0.081, 0.609, 0.028, 0.185, 0.014)
            panel('Saddle', 'seal', 0, 0.103, 0.083, 0.435, 0.027, 0.153, 0.009)
            panel('Grip', 'rim', 0, 0.133, 0.086, 0.277, 0.031, 0.051, 0.009)
            for sign in (-1, 1):
                panel('Pivot', 'iron', sign * 0.144, 0.13, 0.084, 0.045, 0.063, 0.112, 0.006)
                panel('Tab', 'ruby', sign * 0.251, 0.109, 0.084, 0.036, 0.024, 0.117, 0.004)
            for dx in (-0.15, 0, 0.15):
                panel('Bumper', 'iron', dx, 0.091, -0.223, 0.098, 0.034, 0.188, 0.008)
        return
    analogue(parent, failed=failed)


def relay_plinth(parent):
    """Only the toe rail stretches to the distance between two pressure frames."""
    b = Section(parent, 'Relay foundation').box
    b('Toe', 'oxide', 0, -5.333, -1.099, 1, 0.696, 0.302, 0.016)
    b('Kick', 'rim', 0, -4.962, -1.012, 1, 0.08, 0.068, 0.006)


def analogue(parent, *, count=3, failed=False, rake=27):
    b = Section(parent, 'Console cheeks').box
    for i in range(count):
        x = (i - (count - 1) / 2) * 0.982
        p = Section(parent, 'Analogue distribution', (x, -5.327, -0.579), rake)
        box = p.box
        box('Cabinet', 'frame', 0, -0.161, 0, 0.975, 0.285, 0.975, 0.019)
        box('Inset', 'seal', 0, -0.009, 0.017, 0.861, 0.063, 0.829, 0.014)
        box('Enamel', 'hull', 0, 0.029, 0.023, 0.807, 0.061, 0.767, 0.019)
        if i != 1:
            box('Bezel', 'belt', 0, 0.066, 0.127, 0.666, 0.049, 0.453, 0.013)
            box('Return', 'seal', 0, 0.094, 0.127, 0.584, 0.037, 0.38, 0.009)
            box('Load plot', 'iron' if failed else 'meter', 0, 0.114, 0.127,
                0.504, 0.008, 0.31, 0, artwork=True)
        else:
            for k in range(6):
                dx = (k - 2.5) * 0.113
                box('Socket', 'iron', dx, 0.061, 0.128, 0.088, 0.035, 0.399, 0.008)
                box('Track', 'seal', dx, 0.082, 0.128, 0.019, 0.017, 0.374, 0.003)
                box(
                    'Toggle',
                    'oxide' if k == 3 else 'alloy',
                    dx,
                    0.115,
                    0.236 if k != 3 else 0.027,
                    0.081,
                    0.089,
                    0.079,
                    0.008,
                )
        p.frame @= Matrix.Translation((0, 0.052, 0))
        keys(p, 0, -0.236, 10)
    for k in (-1, 1):
        x = 0.566 + (count - 1) * 0.491
        b('Cheek', 'oxide', k * x, -5.442, -0.605, 0.151, 0.648, 0.899, 0.021)


def endwall(parent, *, thermal=False, terminal=False, stores=False):
    """The opening is offset to the right, facing into the compartment."""
    s = Section(parent, 'Offset bulkhead')
    box = s.box
    for x, w in [(-3.802, 5.132), (5.174, 2.421)]:
        if terminal and x > 0:
            # Return to the rolled reveal of the last pane, behind the tread.
            wing = [(3.963, -1.29), (6.14, -1.29), (6.14, .481)]
            for i in range(25):
                t = i*1.219/24
                wing.append((6.093 - .168*t - .41*t*t, .481+t))
            s.profile('Window return', 'hull', wing+[(3.963, 1.7)], -.122, .012, .005)
            continue
        box('Back', 'belt', x, -0.022, 0.271, w, 0.198, 3.602, 0.011)
        box('Wing', 'hull', x, 0.063, 0.142, w - 0.024, 0.159, 2.823, 0.017)
        box('Stripe', 'ruby', x, 0.157, 0.283, w - 0.009, 0.072, 0.687, 0.012)
    # Leave the terminal-side window reveal clear above the end of the wing.
    if terminal:
        box('Forehead', 'iron', -.537, -.034, 1.967, 11.466, .268, 1.02, .015)
    else:
        box('Forehead', 'iron', 0, .035, 1.967, 12.54, .268, 1.02, .015)
    for sign in (-1, 1):
        for top in (False, True):
            center = 1.355
            outer = [
                (1.51, 1.53),
                (2.75, 1.53),
                (2.75, 0.027),
                (2.444, 0.027),
                (2.315, 0.611),
                (2.086, 1.054),
                (1.738, 1.369),
            ]
            s.profile(
                'Door return',
                'iron',
                [(center + sign * x, 0.081 + (z if top else -z)) for x, z in outer],
                -0.135,
                0.017,
                0.004,
            )
    if not (stores or terminal):
        box('Sunshade', 'oxide', 1.355, 0.221, 1.641, 5.478, 0.279, 0.284, 0.025)
        for i in (-1, 0, 1):
            box('Hood', 'iron', 1.355 + i * 1.577, 0.325, 1.642, 1.511, 0.327, 0.19, 0.014)
            box('Downlight', 'read', 1.355 + i * 1.577, 0.342, 1.541, 1.417, 0.19, 0.037, 0.005)
    if thermal:
        radiator(parent)
        return
    # Twin stowage doors fill the blind side of the opening.
    for i in (-1, 1):
        x = -2.817 + i * 0.704
        s.profile('Pan', 'iron', outline(1.379, 2.518, 0.16, x, 0.116), 0.163, 0.251, 0.019)
        s.profile('Rebate', 'seal', outline(1.303, 2.426, 0.136, x, 0.116), 0.233, 0.276, 0.011)
        s.profile('Skin', 'locker', outline(1.249, 2.366, 0.137, x, 0.116), 0.266, 0.322, 0.023)
        box('Band', 'oxide', x, 0.319, 0.363, 1.219, 0.03, 0.166, 0.003)
        box('Rail', 'alloy', x, 0.338, 0.399, 1.179, 0.031, 0.034, 0.005)
        box('Pull', 'iron', x - i * 0.458, 0.38, 0.012, 0.078, 0.106, 0.328, 0.013)
        for j in range(4):
            box('Return', 'belt', x, 0.335, -0.553 - j * 0.078, 0.859, 0.026, 0.035, 0.006)


def checking_kit(parent):
    """One interrupted load check, reachable from the east aisle of 04a."""
    # Work in the tabletop's XZ drawing plane. Local +Y is height and
    # +Z faces the operator. Keep the parts clear of the spine and rim.
    def placed(name, x, y, turn):
        item = Section(parent, name, (x, y, -.487))
        item.frame @= Matrix.Rotation(pi/2 + turn, 4, 'Z') @ Matrix.Rotation(pi/2, 4, 'X')
        return item

    pad = placed('Load reader', .694, -2.661, -.154)
    pad.profile('Rubber boot', 'seal', outline(.338, .218, .027), 0, .018, .003)
    pad.profile('Die casting', 'alloy', outline(.352, .228, .031), .012, .041, .006)
    pad.profile('Faceplate', 'iron', outline(.343, .218, .028), .037, .047, .002)
    pad.rim('Display surround', 'seal', outline(.237, .175, .018, -.017, -.006),
            outline(.212, .148, .01, -.017, -.006), .045, .055, .002)
    pad.box('Load trace', 'meter', -.017, .048, -.006, .215, .004, .151, 0, artwork=True)
    for side in (-1, 1):
        pad.box('Edge protector', 'frame', side*.166, .03, 0, .029, .046, .158, .005)
        for z in (-.061, .061):
            pad.knob('Stud', 'rim', side*.166, .052, z, .004, .002, 8)
    pad.box('Cartridge well', 'seal', -.017, .047, .089, .102, .003, .031, .001)
    pad.box('Spring flap', 'belt', -.017, .049, .089, .089, .002, .023, .001)
    pad.knob('Selector ring', 'seal', .126, .046, -.063, .021, .006)
    pad.knob('Thumb dial', 'rim', .126, .052, -.063, .016, .008)
    pad.box('Index', 'frame', .126, .06, -.07, .004, .001, .012, 0)
    for i, mat in enumerate(('kick', 'kick', 'oxide')):
        pad.box('Rocker', mat, .126, .051, -.012 + .034*i, .032, .011, .024, .002)

    def cartridge(part, band):
        part.profile('Data block', 'kick', outline(.086, .116, .008, 0, .066),
                     0, .026, .002)
        part.box('Contact shoe', 'iron', 0, .013, .006, .072, .031, .012, .001)
        for i in range(5):
            part.box('Contact', 'rim', (i-2)*.012, .0285, .004, .007, .002, .008, 0)
        part.box('Pull tab', band, 0, .013, .111, .088, .031, .027, .003)
        part.box('Recess', 'seal', 0, .026, .064, .059, .002, .036, .001)
        part.box('Label strip', 'alloy', 0, .027, .065, .049, .002, .025, .001)

    rack = placed('Cartridge carrier', .587, -2.116, .052)
    rack.profile('Rubber base', 'seal', outline(.196, .133, .016), 0, .012, .003)
    rack.rim('Retainer', 'iron', outline(.201, .138, .017), outline(.161, .095, .007),
             .009, .063, .001)
    for x in (-.027, .027):
        rack.box('Divider', 'alloy', x, .035, 0, .017, .051, .098, .002)
    # Two blocks remain upright. The third sits beside the reader,
    # lying on its thicker pull tab and shoe.
    for x, band in ((0, 'oxide'), (.054, 'iron')):
        block = Section(rack.parts, 'Filed cartridge')
        block.frame = rack.frame @ Matrix.Translation((x-.013, .012, 0)) @ Matrix(
            ((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
        cartridge(block, band)
    loose = placed('Withdrawn cartridge', .754, -2.296, -.51)
    loose.frame @= Matrix.Rotation(pi/2, 4, 'Y')
    loose.frame @= Matrix.Translation((0, .0025, -.062))
    cartridge(loose, 'frame')


def transfer_island(parent, *, checking=True):
    """The split leaves meet two independent transverse drums."""
    if checking:
        checking_kit(parent)
    for sign in (-1, 1):
        drum = Section(parent, 'Island coupling')
        if sign < 0:
            drum.frame @= Matrix.Rotation(pi, 4, 'Z')
        # The ends roll down nearly to the deck. The two lens strips on
        # each cheek stop under the top rebate and return at the foot.
        def cheek(radius, side):
            return [(side * (.644 + radius * sin(pi * i / 24)),
                     -.765 + (radius + .124) * cos(pi * i / 24)) for i in range(25)]

        def shell(radius):
            return cheek(radius, 1) + cheek(radius, -1)[::-1]

        drum.profile('Drum', 'oxide', shell(.357), .145, .584, .012)
        drum.profile('Folded end', 'oxide', shell(.337), .573, .592, .008)
        drum.box('Heel', 'iron', 0, .364, -1.248, 1.352, .415, .059, .008)
        for side in (-1, 1):
            for y in (.261, .468):
                for mat, half, r0, r1 in (('seal', .096, .340, .373),
                                           ('rim', .076, .370, .383),
                                           ('white', .060, .380, .386)):
                    arc = cheek(r0, side)[4:21] + cheek(r1, side)[20:3:-1]
                    drum.profile('Diffuser' if mat == 'white' else 'Cradle',
                                 mat, arc, y-half, y+half, .003)
        for y in (.157, .572):
            drum.rim('End bead', 'rim', shell(.371), shell(.349), y-.008, y+.008, .003)

        # Both posts seat in the narrow centre channel in the ceiling.
        # Their axis runs along the split, leaving a clear view of the door.
        post = Section(drum.parts, 'Feed', (0, sign * .364, 0), 90)
        post.knob('Sleeve', 'pearl' if checking else 'alloy', 0, -.249, 0, .048, 1.748, 24)
        post.knob('Riser', 'iron', 0, 1.492, 0, .032, SOFFIT-1.53, 24)
        for z, h in ((-.287, .078), (SOFFIT-.074, .078)):
            post.knob('Socket', 'iron', 0, z, 0, .085, h, 24)
            post.knob('Collar', 'rim', 0, z+.024, 0, .089, .014, 24)

        # Local XZ is the top plane. The two skins are separate all the
        # way around the elliptical nose, including the open slot at its tip.
        top = Section(drum.parts, 'Split surface', rake=90)
        if sign > 0:
            top.frame @= Matrix.Rotation(pi, 4, 'Y')
        top.profile('Spine', 'oxide', outline(.593, 1.866, .236, 0, 1.431),
                    -.584, -.322, .017)
        top.box('Spar', 'iron', 0, -.552, 1.573, .514, .157, 2.05, .019)
        for z in (1.126, 2.268):
            top.box('Wing support', 'iron', 0, -.591, z, 1.672, .067, .103, .009)
        for side in (-1, 1):
            def leaf(inset, side=side):
                r = 1.028 - inset
                split = .041 + inset
                nose = 1.533 - inset
                end = pi / 2 - split / r
                return ([(side*r, .948+inset)] +
                        [(side*r*cos(end*i/24), 2.848+nose*sin(end*i/24))
                         for i in range(25)] +
                        [(side*split, 2.535+inset), (side*(.320+inset), 2.535+inset),
                         (side*(.320+inset), .948+inset)])

            top.profile('Return', 'iron', leaf(.009), -.573, -.533, .007)
            top.rim('Rolled edge', 'oxide', leaf(0), leaf(.053),
                    -.556, -.478, .006)
            top.profile('Pan', 'seal', leaf(.049), -.544, -.501, .005)
            skin = top.profile('Inlaid skin', 'plate' if checking else 'crown',
                               leaf(.062), -.516, -.487, .004)
            uv = skin.data.uv_layers.active.data
            if checking:
                for loop in uv:
                    loop.uv.y = (loop.uv.y - .99) / 1.12
            else:
                # One shallow pressing per leaf, avoiding a repeating grid.
                local = top.frame.inverted() @ skin.matrix_world
                for loop in skin.data.loops:
                    p = local @ skin.data.vertices[loop.vertex_index].co
                    uv[loop.index].uv = (((side > 0) + .04 + (abs(p.x)-.1)*1.04)/3,
                                         ((sign < 0) + .04 + (p.z-1.01)*.278)/3)
            for z in (1.093, 2.42, 3.075):
                top.bolt(side * .911, -.487, z)


def table(parent, *, transfer=False):
    """Two broad radiused leaves around a fixed power and data pedestal."""
    s = Section(parent, 'Power drum')
    box = s.box
    for side in (-1, 1):
        x = side * 0.564
        s.knob('Hub', 'belt', x, -0.509, -0.85, 0.387, 1.018, 32)
        for j in (-1, 1):
            s.knob('Recess', 'iron', x, j * 0.518 - 0.037, -0.85, 0.32, 0.074, 32)
            s.knob('Axle', 'alloy', x, j * 0.569 - 0.017, -0.85, 0.194, 0.034, 32)
        box('Support', 'frame', x, 0, -0.882, 0.697, 1.145, 0.777, 0.081)
        for dx in (-0.207, 0, 0.207):
            box('Rib', 'read' if dx else 'lamp', x + dx, 0, -0.901, 0.124, 1.18, 0.551, 0.029)
    box('Foot', 'iron', 0, 0, -1.207, 2.022, 1.253, 0.137, 0.027)
    box('Top rail', 'oxide', 0, 0, -0.533, 2.037, 1.395, 0.218, 0.044)
    for sign in (-1, 1):
        # Positive side of a local XZ panel is rotated onto the top of the desk.
        f = Section(parent, 'Plotting leaf', (0, sign * 2.178, -0.537), 90)
        f.frame @= Matrix.Rotation(pi if sign < 0 else 0, 4, 'Y')
        for mat, y, r, w, h in [
            ('iron', -0.114, 0.799, 2.01, 4.351),
            ('rim', -0.016, 0.774, 1.993, 4.333),
            ('frame', 0.007, 0.758, 1.948, 4.292),
            ('access', 0.04, 0.72, 1.839, 4.206),
        ]:
            f.profile(
                'Cantilever', mat, outline(w, h, r), y, y + (0.102 if mat == 'iron' else 0.047), 0.011
            )
        f.box('Backbone', 'oxide', 0, 0.092, 0.117, 0.242, 0.069, 3.553, 0.022)
        for side in (-1, 1):
            x = side * 0.454
            f.box('Bay', 'belt', x, 0.096, -0.33, 0.558, 0.034, 1.624, 0.015)
            f.box('Insert', 'kick', x, 0.109, -0.33, 0.496, 0.018, 1.533, 0.011)
            for j in range(4):
                f.box('Rail', 'alloy', x, 0.12, -0.877 + j * 0.118, 0.403, 0.015, 0.014, 0.003)
            f.box('Recess', 'seal', x, 0.119, 0.064, 0.351, 0.027, 0.071, 0.004)
            f.box('Lift tab', 'rim', x, 0.135, 0.064, 0.227, 0.028, 0.042, 0.005)
        f.box('Meter case', 'belt', 0, 0.122, 0.898, 1.622, 0.158, 0.856, 0.031)
        f.box('Counterbore', 'seal', 0, 0.204, 0.907, 1.459, 0.033, 0.736, 0.017)
        f.box('Readout', 'plot', 0, 0.224, 0.908, 1.097, 0.009, 0.64, 0, artwork=True)
        for x in (-0.658, 0.658):
            for j in range(5):
                f.box(
                    'Key',
                    'lamp' if j == 3 else 'hull',
                    x,
                    0.232,
                    0.69 + j * 0.112,
                    0.085,
                    0.051,
                    0.063,
                    0.007,
                )
        if transfer:
            load_station(f, sign)
            continue
        # Physical attestation tabs on one leaf, absent at the other watch.
        if sign < 0:
            for j in range(3):
                x = -0.337 + j * 0.144
                obj = f.box(
                    'Test slug',
                    'alloy' if j != 1 else 'band',
                    x,
                    0.119,
                    -1.559,
                    0.109,
                    0.065,
                    0.359,
                    0.017,
                )
                obj.rotation_euler.rotate_axis('Y', j * 0.076)
                f.box('Cap', 'seal', x, 0.119, -1.38, 0.094, 0.059, 0.062, 0.009)
    for side in (-1, 1):
        x = side * 0.512
        box('Stanchion', 'iron', x, 0, 0.957, 0.123, 0.147, 2.89, 0.017)
        box('Feed', 'alloy', x, -0.081, 1.007, 0.047, 0.039, 2.679, 0.006)
        for z in (-0.246, 0.006, 1.833):
            box('Cuff', 'rim', x, 0, z, 0.179, 0.21, 0.119, 0.009)
    box('Overhead', 'belt', 0, 0, 2.006, 1.825, 0.384, 0.287, 0.034)
    for z in (-0.264, 1.89):
        box('Tie', 'ruby', 0, 0, z, 1.074, 0.153, 0.114, 0.009)
    box('Task lamp', 'read', 0, 0, 1.813, 0.823, 0.132, 0.045, 0.012)
    if transfer:
        scanner(parent)


def radiator(parent):
    """Four octagonal heat exchangers take the place of the storage doors."""
    s = Section(parent, 'Thermal shutters')
    b = s.box
    b('Stand', 'belt', -2.954, 0.215, 0.101, 3.137, 0.226, 2.787, 0.024)
    b('Bed', 'seal', -2.954, 0.336, 0.092, 3.006, 0.045, 2.691, 0.009)
    for sx in (-1, 1):
        x = -2.954 + sx * 0.701
        for sz in (-1, 1):
            z = 0.111 + sz * 0.64
            for slot, w, y, depth in [
                ('iron', 1.24, 0.352, 0.131),
                ('enamel', 1.177, 0.468, 0.064),
                ('rim', 0.889, 0.516, 0.04),
                ('seal', 0.805, 0.554, 0.028),
                ('lamp', 0.692, 0.581, 0.017),
            ]:
                points = [
                    (x + a * w * 0.5, z + c * w * 0.5)
                    for a, c in (
                        (1, 0.5),
                        (0.5, 1),
                        (-0.5, 1),
                        (-1, 0.5),
                        (-1, -0.5),
                        (-0.5, -1),
                        (0.5, -1),
                        (1, -0.5),
                    )
                ]
                s.profile('Octagon', slot, points, y, y + depth, 0.009)
            for k in range(-3, 4):
                b(
                    'Louvre',
                    'oxide',
                    x,
                    0.608,
                    z + k * 0.085,
                    0.72 - max(abs(k) - 2, 0) * 0.186,
                    0.033,
                    0.028,
                    0.004,
                )
            for side in (-1, 1):
                b('Stay', 'iron', x + side * 0.185, 0.631, z, 0.027, 0.041, 0.548, 0.004)
                s.bolt(x + side * 0.522, 0.534, z)
    b('Conduit', 'iron', -2.953, 0.457, -1.183, 3.247, 0.516, 0.207, 0.018)
    for j in range(15):
        b('Radiator fin', 'rim', -2.953 + (j - 7) * 0.198, 0.657, -1.181, 0.042, 0.164, 0.13, 0.005)


def comm_panel(parent, x, y, sign):
    """Raked selector tray on the existing side rail. Keep the centre display clear."""
    p = Section(parent, 'Channel selector')
    p.frame = (Matrix.Translation((x, y, 0.754)) @ Matrix.Rotation(-sign * pi / 2, 4, 'Z')
               @ Matrix.Rotation(1.057, 4, 'X'))
    p.profile('Cast pan', 'iron', outline(1.019, 0.603, 0.078), -0.221, 0.006, 0.016)
    p.rim('Gunwale', 'ruby', outline(1.048, 0.632, 0.085),
          outline(0.944, 0.529, 0.054), -0.065, 0.033, 0.008)
    p.profile('Switch plate', 'plate', outline(0.917, 0.502, 0.042), 0, 0.017)
    p.box('Scope well', 'seal', -0.123, 0.025, 0.085, 0.598, 0.029, 0.279)
    p.box('Signal', 'meter', -0.123, 0.042, 0.086, 0.559, 0.014, 0.241, 0.003, artwork=True)
    for z in (-0.13, 0.115):
        p.knob('Socket', 'seal', 0.311, 0.015, z, 0.102, 0.034)
        p.knob('Dial', 'alloy', 0.311, 0.048, z, 0.073, 0.051, 16)
        p.box('Pointer', 'bone', 0.311, 0.103, z + 0.027, 0.016, 0.014, 0.054, 0.002)
    keys(p, -0.121, -0.152, 9)



def relay(parent):
    """Two opposed plotting stations. Keep the native animated indicator at the north end."""
    s = Section(parent, 'Signal desk')
    b = s.box
    for y in (-1.921, 1.613):
        b('Foot', 'belt', 0, y, 0.066, 1.259, 0.606, 0.13, 0.021)
        b('Skirt', 'iron', 0, y, 0.231, 1.036, 0.509, 0.373, 0.024)
        b('Supply', 'ruby', 0, y, 0.284, 1.092, 0.254, 0.188, 0.013)
        for sign in (-1, 1):
            b('Latch', 'rim', sign * 0.56, y, 0.287, 0.03, 0.142, 0.067, 0.006)
    f = Section(parent, 'Signal spine', (0, -0.146, 0), 90)
    for mat, z, w, h in [
        ('iron', 0.394, 2.001, 6.567),
        ('oxide', 0.463, 2.042, 6.571),
        ('alloy', 0.501, 1.996, 6.493),
        ('kick', 0.522, 1.954, 6.434),
    ]:
        f.profile('Leaf', mat, outline(w, h, 0.826), z, z + (0.097 if mat == 'iron' else 0.057), 0.012)
    f.box('Return', 'belt', 0, 0.59, 0, 0.461, 0.054, 5.936, 0.018)
    for i in (-1, 1):
        x = 0.583 * i
        for k in range(4):
            y = (k - 1.5) * 1.238
            f.box('Access', 'iron', x, 0.582, y, 0.59, 0.017, 1.201, 0.006)
            f.box('Face', 'locker', x, 0.595, y, 0.566, 0.017, 1.162, 0.005)
            f.box('Rail', 'rim', x, 0.605, y + 0.37, 0.442, 0.014, 0.04, 0.003)
            for j in range(5):
                f.box('Grille', 'belt', x, 0.606, y - 0.37 + j * 0.071, 0.311, 0.013, 0.022, 0.003)
        f.box('Bar', 'frame', i * 0.18, 0.626, 0, 0.056, 0.064, 3.23, 0.009)
    # The switch travels with its original game material. A dark bezel sits behind it.
    for sign in (-1, 1):
        origin = (0, -0.126 + sign * 1.60, 0.717)
        station = Section(parent, 'Signal hatch', origin, 58)
        if sign < 0:
            station.frame = (
                Matrix.Translation(origin) @ Matrix.Rotation(pi, 4, 'Z') @ Matrix.Rotation(1.012, 4, 'X')
            )
        box = station.box
        box('Board', 'iron', 0, -0.114, 0, 0.403, 0.191, 0.363, 0.014)
        box('Frame', 'frame', 0, -0.024, 0, 0.329, 0.032, 0.299, 0.007)
        box('Seal', 'seal', 0, -0.007, 0, 0.271, 0.015, 0.255, 0.005)
        if sign < 0:
            box('Scope', 'meter', 0, 0.006, 0, 0.247, 0.009, 0.224, 0.002, artwork=True)
    for sign in (-1, 1):
        for y in (0.246, -1.18):
            for dy in (-0.411, 0.411):
                b('Stanchion', 'iron', sign * 0.92, y + dy, 0.623, 0.083, 0.103, 0.189, 0.018)
            tube(s, 'Grab rail', 'alloy', [(sign * 0.92, y + dy, 0.713)
                                          for dy in (-0.44, 0.44)], 0.032, 16)
    for y in (-2.919, 0.419):
        b('Feed', 'pearl', 0, y, 1.893, .092, .098, 2.621, .013)
        b('Core', 'alloy', -.043, y, 1.961, .032, .061, 2.61, .007)
        for z in (0.733, 1.823, 3.103):
            b('Collar', 'rim', 0, y, z, 0.185, 0.213, 0.115, 0.009)
        b('Socket', 'iron', 0, y, 3.246, 0.549, 0.42, 0.439, 0.035)
        b('Cap', 'pearl', 0, y, 3.089, 0.432, 0.374, 0.174, 0.022)
    b('Binnacle', 'ruby', 0, -1.196, 0.709, 0.321, 3.369, 0.157, 0.022)


def station_tread(step, rise):
    """Match the rolled edge and raised work area of the native deck."""
    h = DECK + rise
    step.profile('Raised tread', 'iron', [(-4.015, DECK - 0.004), (-4.382, h),
                 (-5.938, h), (-5.938, -1.298), (-4.015, -1.298)],
                 -1.372, 1.372, 0.007, across=True)
    step.box('Tread', 'grate', 0, -5.09, h, 2.668, 1.374, 0.009, 0.002)
    for x in (-1.332, 1.332):
        step.box('Edging', 'alloy', x, -5.108, h, 0.057, 1.408, 0.016, 0.004)
    step.box('Nosing', 'rim', 0, -4.405, h + 0.002, 2.676, 0.04, 0.014, 0.003)


def tripped_bank(parent):
    # This tread runs to the last rib and starts earlier than the control
    # panel centre. The soldier at this station rests at Z -1.105.
    bank(parent, freight=True, failed=True, setback=0.422)
    station_tread(Section(parent, 'Emergency tread', (-0.188, 0, 0)), 0.156)


def transfer_desk(parent, station):
    """Keep the shelf a forearm's reach beyond the stock standing position."""
    dispatch = station == 'dispatch'
    depth, rise = {'aft': (0.48, 0.181), 'dispatch': (0.827, 0.168), 'control': (-0.142, 0)}[station]
    step = Section(parent, 'Station footing')
    if rise:
        station_tread(step, rise)
    step.box('Backplate', 'belt', 0, -6.172, -0.501, SPAN, 0.116, 1.587, 0.01)
    for sign in (-1, 1):
        step.box('Service return', 'oxide', sign * 1.249, -5.622 - depth / 2,
                 -0.53, 0.079, 1.03 - depth, 1.384, 0.013)
    s = Section(parent, 'Transfer pedestal', (0, -depth, rise))
    s.box('Toe', 'oxide', 0, -5.315, -1.123, 2.411, 0.529, 0.331, 0.017)
    # The outer 0.6 m of each bay is reserved for structure. All controls
    # sit within the central 2.2 m, including the outboard handles.
    s.box('Plinth', 'iron', 0, -5.319, -0.759, 2.414, 0.528, 0.627, 0.036)
    s.box('Base seam', 'alloy', 0, -5.04, -0.959, 2.332, 0.052, 0.039, 0.005)
    for sign in (-1, 1):
        x = sign * 0.562
        s.profile('Service door', 'locker', outline(1.079, 0.365, 0.049, x, -0.721),
                  -5.076, -5.035, 0.008)
        for i in range(3):
            s.box('Return vent', 'belt', x, -5.032, -0.784 + i * 0.061, 0.755, 0.014, 0.029, 0.004)
        s.box('Return cheek', 'oxide', sign * 1.166, -5.336, -0.234, 0.126, 0.683, 0.598, 0.023)
    p = Section(parent, 'Load station', (0, -5.241 - depth, -0.201 + rise), 19)
    p.box('Case', 'frame', 0, -0.133, 0, 2.238, 0.382, 0.63, 0.028)
    for sign in (-1, 1):
        x = sign * 0.834
        p.box('Breaker bank', 'seal', x, 0.062, 0, 0.46, 0.069, 0.506, 0.012)
        for i in range(3):
            dx = x + (i - 1) * 0.139
            p.box('Recess', 'iron', dx, 0.101, 0, 0.121, 0.022, 0.421, 0.011)
            p.box('Slot', 'seal', dx, 0.117, -0.048, 0.032, 0.016, 0.225, 0.004)
            p.box('Switch', 'ruby' if i == 2 else 'alloy', dx, 0.155, 0.034 - i * 0.07,
                  0.089, 0.082, 0.066, 0.009)
            p.box('Pilot', 'lamp' if i else 'led', dx, 0.116, 0.146, 0.074, 0.016, 0.046, 0.004)
    p.profile('Bezel', 'belt', outline(1.155, 0.54, 0.075), 0.041, 0.121, 0.01)
    p.profile('Recess', 'seal', outline(1.079, 0.466, 0.059), 0.117, 0.139, 0.005)
    p.box('Load plot', 'plot' if dispatch else 'meter', 0, 0.14, 0, 0.796, 0.009, 0.414, 0, artwork=True)
    for sign in (-1, 1):
        for i in range(4):
            p.box('Select', 'read' if i == 1 else 'iron', sign * 0.469, 0.15, (i - 1.5) * 0.093,
                  0.084, 0.031, 0.059, 0.005)
    shelf = Section(parent, 'Key shelf', (0, -4.883 - depth, -0.408 + rise), 71)
    shelf.box('Keyboard', 'iron', 0, -0.039, 0, 2.37, 0.097, 0.319, 0.024)
    shelf.box('Wrist bar', 'rim', 0, 0.012, -0.133, 2.205, 0.044, 0.046, 0.01)
    keys(shelf, 0, 0.02, 14)
    for sign in (-1, 1):
        for i in range(3):
            shelf.knob('Dial', 'alloy', sign * (0.641 + i * 0.161), 0, 0.021, 0.049, 0.058, 16)



def distribution(parent):
    """Two feeder racks and one recessed load panel with a shared key shelf."""
    for side in (-1, 1):
        p = Section(parent, 'Breakers', (side * 1.173, -5.353, -0.591), 27)
        p.box('Cabinet', 'frame', 0, -0.119, 0, 0.847, 0.344, 1.031, 0.024)
        p.box('Gasket', 'seal', 0, 0.053, 0, 0.774, 0.083, 0.933, 0.014)
        for i in range(3):
            x = (i - 1) * 0.222
            p.box('Module', 'belt', x, 0.098, 0.096, 0.203, 0.076, 0.624, 0.015)
            p.box('Slot', 'seal', x, 0.14, 0.184, 0.161, 0.033, 0.351, 0.006)
            for j in range(4):
                mat = 'lamp' if side == -1 and i == 2 else 'cove' if j <= i else 'iron'
                p.box('Bar', mat, x, 0.16, 0.065 + j * 0.077, 0.116, 0.019, 0.044, 0.005)
            p.knob('Isolator', 'rim', x, 0.124, -0.106, 0.073, 0.073, 16)
            p.box('Fin', 'ruby', x, 0.206, -0.106, 0.038, 0.045, 0.119, 0.004)
        for i in range(4):
            p.box('Grille', 'alloy', 0, 0.101, -0.381 + i * 0.039, 0.57, 0.043, 0.013, 0.003)
    p = Section(parent, 'Dispatch', (0, -5.315, -0.557), 28)
    p.box('Body', 'locker', 0, -0.127, 0, 1.47, 0.441, 1.01, 0.036)
    p.profile('Rubber', 'iron', outline(1.331, 0.695, 0.112, 0, 0.104), 0.081, 0.144, 0.009)
    p.profile('Recess', 'seal', outline(1.254, 0.621, 0.092, 0, 0.104), 0.14, 0.17, 0.006)
    p.box('Dispatch plot', 'plot', 0, 0.171, 0.102, 0.923, 0.013, 0.558, 0.003, artwork=True)
    for x in (-0.54, 0.54):
        for i in range(5):
            p.box('Select', 'read' if i == 2 else 'kick', x, 0.176, 0.102 + (i - 2) * 0.106,
                  0.083, 0.058, 0.056, 0.005)
    p.frame @= Matrix.Translation((0, 0.092, 0))
    keys(p, 0, -0.364, 14)


def load_station(f, sign):
    """The starboard tray is packed. A loose check plate is still on the other leaf."""
    for side in (-1, 1):
        x = side * 0.864
        f.box('Guard', 'alloy', x, 0.109, -0.127, 0.063, 0.054, 2.941, 0.009)
        for i in range(8):
            z = (i - 3.5) * 0.347
            f.box('Guide', 'iron', x, 0.137, z, 0.047, 0.021, 0.228, 0.004)
            f.box('Lock', 'rim', x, 0.139, z + 0.151, 0.029, 0.016, 0.064, 0.003)
        for j in range(3):
            f.box('Mark', 'ruby', side * (0.57 + j * 0.047), 0.091, -1.581,
                  0.021, 0.01, 0.231, 0.002)
    if sign < 0:
        for j in range(3):
            slot = Section(f.parts, 'Check plate')
            slot.frame = f.frame @ Matrix.Translation((-0.384 + j * 0.193, 0.088, -1.55))
            slot.frame @= Matrix.Rotation(-0.29 if j == 0 else 0.021, 4, 'Y')
            slot.box('Reader', 'rim', 0, 0.017, 0, 0.139, 0.036, 0.321, 0.009)
            slot.box('Insert', 'belt', 0, 0.036, 0, 0.11, 0.009, 0.277, 0.004)
            slot.box('Tab', 'band' if j else 'ruby', 0, 0.043, -0.085, 0.102, 0.012, 0.073, 0.003)
            for k in range(5):
                slot.box('Contact', 'rim', 0, 0.045, k * 0.023, 0.077, 0.012, 0.011, 0.002)
        # A coiled test lead, still connected to a hand-held reader.
        f.box('Dock', 'iron', 0.486, 0.154, -0.763, 0.422, 0.065, 0.528, 0.016)
        f.box('Scanner', 'locker', 0.486, 0.21, -0.763, 0.264, 0.112, 0.441, 0.023)
        f.box('Meter', 'meter', 0.486, 0.269, -0.71, 0.181, 0.013, 0.148, 0.003, artwork=True)
        for x in (0.421, 0.479, 0.537):
            f.box('Button', 'ruby', x, 0.273, -0.861, 0.036, 0.029, 0.037, 0.004)
        tube(f, 'Link', 'seal', [(0.48, 0.212, -0.94), (0.472, 0.21, -1.064),
             (0.344, 0.185, -1.185), (0.234, 0.164, -1.164), (0.149, 0.143, -1.043),
             (0.129, 0.143, -0.614), (0.15, 0.163, -0.411), (0.241, 0.184, -0.361),
             (0.324, 0.172, -0.411), (0.351, 0.158, -0.546)], 0.014)
    else:
        f.box('Tray', 'iron', -0.463, 0.16, -0.633, 0.561, 0.077, 0.937, 0.017)
        for i in range(3):
            z = -0.897 + i * 0.264
            f.box('Socket', 'seal', -0.463, 0.204, z, 0.492, 0.032, 0.225, 0.006)
            if i == 1:
                continue
            tube(f, 'Cell', 'pearl', [(-0.661, 0.295, z), (-0.265, 0.295, z)], 0.082, 20)
            for x in (-0.635, -0.292):
                tube(f, 'Crimp', 'band', [(x - 0.024, 0.295, z), (x + 0.024, 0.295, z)], 0.09, 16)


def scanner(parent):
    s = Section(parent, 'Transfer bridge')
    b = s.box
    b('Cross strap', 'iron', 0, 0, 0.911, 1.241, 0.195, 0.193, 0.013)
    for sign in (-1, 1):
        for z in (0.149, 1.379):
            b('Clutch', 'plate', 0.512 * sign, 0, z, 0.207, 0.25, 0.334, 0.026)
            b('Keeper', 'ruby', 0.512 * sign, 0, z, 0.227, 0.259, 0.129, 0.013)
        b('Boom', 'iron', 0, sign * 0.735, 1.725, 0.211, 1.506, 0.13, 0.023)
        b('Trunnion', 'alloy', 0, sign * 0.123, 1.788, 0.318, 0.249, 0.297, 0.018)
        b('Lamp', 'ruby', 0, sign * 1.374, 1.603, 1.30, 0.259, 0.179, 0.031)
        b('Shade', 'seal', 0, sign * 1.374, 1.52, 1.233, 0.247, 0.068, 0.019)
        b('Glass', 'read', 0, sign * 1.374, 1.484, 1.141, 0.152, 0.041, 0.008)
        for x in (-0.411, 0.411):
            b('Bar', 'alloy', x, sign * 1.374, 1.476, 0.041, 0.208, 0.039, 0.004)
        p = Section(parent, 'Weighing head', (0, sign * 0.129, 0.74))
        if sign == -1:
            p.frame @= Matrix.Rotation(pi, 4, 'Z')
        p.profile('Housing', 'hull', outline(0.847, 0.476, 0.08), -0.06, 0.072, 0.014)
        p.profile('Gasket', 'seal', outline(0.775, 0.384, 0.073), 0.061, 0.116, 0.009)
        p.box('Gauge', 'meter', -0.086, 0.119, 0, 0.493, 0.015, 0.279, 0.003, artwork=True)
        for j in range(3):
            p.box('Bar', ('iron', 'read', 'lamp')[j], 0.253, 0.128, 0.085 - j * 0.082,
                  0.124, 0.031, 0.042, 0.003)


FITTINGS = [('FreightDrum', drum), ('MetalCanister', canister), ('DeckLocker', locker),
            ('LoadDrum', load_drum)]


ASSEMBLIES = [
    ('Relay', relay),
    ('ThermalEnd', lambda parent: endwall(parent, thermal=True)),
    ('WatchArch', ribs),
    ('WatchCorbel', lambda parent: ribs(parent, True)),
    ('RelayWall', lambda p: bank(p, wall_only=True)),
    ('RelayPlinth', relay_plinth),
    ('RelayConsole', analogue),
    ('RelayPair', lambda p: analogue(p, count=2)),
    ('RelayRaisedPair', lambda p: analogue(p, count=2, rake=13)),
    ('RelayTread', lambda p: station_tread(Section(p, 'Relay tread'), 0.17)),
    ('RelayMeter', lambda p: analogue(p, count=1)),
    ('RelayDistribution', distribution),
    ('WatchBank', bank),
    ('WatchFloor', deck),
    ('WatchRoof', equipment_roof),
    ('WatchInstruments', overhead_controls),
    ('WatchEnd', endwall),
    ('WatchTable', table),
    ('TransferArch', lambda p: ribs(p, illuminated=True)),
    ('TransferDeck', transfer_deck),
    ('TransferRib', transverse),
    ('TransferEndRib', lambda p: transverse(p, forward=True)),
    ('TransferCove', canopy),
    ('TransferAftCove', lambda p: canopy(p, aft=True)),
    ('TransferCover', overhead),
    ('TransferPanel', lambda p: overhead(p, panel=True)),
    ('TransferWedge', lambda p: overhead(p, wedge=True)),
    ('TransferLiner', lambda p: wall(p, blank=True)),
    ('TransferSwitches', wall),
    ('TransferAft', lambda p: bank(p, station='aft')),
    ('TransferControl', lambda p: bank(p, station='control')),
    ('TransferDispatch', lambda p: bank(p, station='dispatch')),
    ('TransferTable', transfer_island),
    ('TransferRoof', lambda p: ceiling(p, transfer=True)),
    ('Dispatch', lambda p: bank(p, dispatch=True)),
    ('TrippedBank', tripped_bank),
    ('TieDown', lambda p: bank(p, freight=True, setback=0.422)),
    ('Cassette', cassette),
    ('VentCase', vent_case),
    ('StrapBed', pallet),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Watch.blend', ASSEMBLIES + FITTINGS)
    elif args[1:] != ['--export-only']:
        raise ValueError('Supply a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.12)
    for name, _ in FITTINGS:
        for group in bpy.data.collections[name].children:
            export(dest / (group.name + '.npz'), group.name)
