"""Shallow, pressed Republic liners and inset lights for the first passage."""

import sys
from math import cos, pi, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_openings import sweep
from blender_passage import DECK, HALF, outline, tube, waist
from blender_passage import roll as junction_roll
from blender_republic import library
from runs import LINER_PANEL as PANEL
from runs import LINER_RIB as RIB
from runs import LINER_FIELDS, PITCH

CURB = -1.062
SHOULDER = 2.60
DRAW = .016  # Sheet setback, with 7 mm flutes as on the cabin lockers.


def roll(top, t, depth=0):
    """The two pressings share a waist but the lower one stops above the drain."""
    a = t * pi / 2
    level, rise = (0.52, 1.18) if top else (-0.145, CURB + 0.145)
    return (-SHOULDER - (2.36 - depth) * sin(a), level + (rise + (-depth if top else depth)) * cos(a))


def sheet(s, name, mat, x, w, top, begin, end, depth, gauge, edge=0.003, radius=0, *, profile=roll):
    # Sample on the same angular grid for adjacent panels and their stamped
    # fields. Rounded corners lie on the shell, including on the lower sweep.
    times = [begin, end]
    times.extend(i / 24 for i in range(1, 24) if begin + 0.002 < i / 24 < end - 0.002)
    if radius:
        for i in range(1, 5):
            t = radius * (1 - cos(i * pi / 8)) / 2.65
            times.extend((begin + t, end - t))
    rows = []
    for t in sorted(set(times)):
        h = max(0, radius - 2.65 * min(t - begin, end - t))
        span = w / 2 - radius + max(0, radius**2 - h**2) ** 0.5
        rows.append(
            [
                (x + dx, *profile(top, t, d))
                for dx, d in ((-span, depth), (span, depth), (span, depth - gauge), (-span, depth - gauge))
            ]
        )
    obj = sweep(s, name, mat, rows, edge)
    if mat == 'arch':
        # Put the paint wear at the physical rolled edges. A world-space
        # projection otherwise draws a stripe down the centre of the rib.
        rail = np.array([row[0] for row in rows])
        length = np.r_[0., np.cumsum(np.linalg.norm(np.diff(rail, axis=0), axis=1))]
        mesh = obj.data
        for loop in mesh.loops:
            row, corner = divmod(loop.vertex_index, 4)
            u = float(corner in (1, 2))
            if corner >= 2:
                u += (-1 if u else 1) * gauge/w
            mesh.uv_layers.active.data[loop.index].uv = u, length[row]


def formed_skin(s, x, top, variant, *, end=1., gauge=.048, dark=False, struck=False):
    """One continuous sheet, pressed away from the aisle. Crop it for torn ends."""
    half = (PANEL-.012)/2
    times = {0., end, *(i/24 for i in range(1, 24) if i/24 < end)}
    for a, b in LINER_FIELDS:
        for offset in (0., .004, .009, .018, .032):
            times.update(t for t in (a+offset, b-offset) if t < end)
    points, uv, faces = [], [], []
    for row, t in enumerate(sorted(times)):
        # The tool rolls off over 22 mm, including around the corners.
        distance = max(min(t-a, b-t) for a, b in LINER_FIELDS)
        fillet = max(0., 1.-max(0., distance)/.032)
        width = .438 - .083*(1.-(1.-fillet**2)**.5)
        fraction = min(1., max(0., distance/.009))
        recess = -DRAW * fraction**2 * (3-2*fraction)
        side = [(half, 0.), (width, 0.), (width-.010, recess*.52),
                (width-.022, recess), (.21, recess)]
        section = [(-u, d) for u, d in side] + [(0., recess)] + side[::-1]
        section.extend(((half, -gauge), (-half, -gauge)))
        n = len(section)
        for j, (u, d) in enumerate(section):
            points.append((x+u, *roll(top, t, d)))
            uv.append(((variant+.5+.96*u/(2*half))*.5, .01+.98*t))
            if row:
                i, k = row*n+j, row*n+(j+1)%n
                faces.append((i-n, k-n, k, i))
    faces.extend((tuple(range(n)), tuple(range(len(points)-n, len(points)))))
    mat = struck or 'liner'
    obj = s.solid('Pressed liner', 'belt' if dark else mat, points, faces, 0)
    mesh = obj.data
    # Leave the sheared edges sharp. Smooth only the continuous front sheet.
    for face in mesh.polygons:
        ids = [mesh.loops[i].vertex_index for i in face.loop_indices]
        face.use_smooth = all(i % n < n-2 for i in ids)
        for loop, i in zip(face.loop_indices, ids, strict=True):
            mesh.uv_layers.active.data[loop].uv = uv[i]


def pressing(s, x, top, *, dark=False, skirt=True, struck=False):
    """Alternate the two press tools along the rail, including half bays."""
    variant = int(x/PANEL % 2 > 1)
    formed_skin(s, x, top, variant, dark=dark, struck=struck)
    if top:
        sheet(s, 'Finger well', 'iron', x, .301, top, .068, .099, .006-DRAW, .015, .002, .025)
        sheet(s, 'Pull', 'alloy', x, .216, top, .076, .089, .014-DRAW, .011, .002)
        for i in range(4):
            # Keep the impact visible where the thin pressed cover tore away.
            if struck == 'volley' and i in (2, 3):
                continue
            t = .129 + .066*i
            sheet(s, 'Pressed flute', 'belt' if dark else 'locker', x, .455,
                  top, t, t+.05, .007-DRAW, .015, .003, .032)
    elif skirt:
        s.box('Skirt', 'claret', x, -2.654, (DECK + CURB) / 2, PANEL - .006, .135, CURB - DECK, .006)


def belt(s, x, failed, *, standby=False):
    s.box('Waist channel', 'oxide', x, -4.992, 0.178, PANEL, 0.124, 0.725, 0.006)
    s.box('Kick rail', 'claret', x, -4.904, 0.015, PANEL - 0.008, 0.091, 0.328, 0.007)
    for dx in (-0.307, 0, 0.307):
        s.box('Swage', 'oxide', x + dx, -4.855, 0.024, 0.106, 0.014, 0.202, 0.004)
        s.box('Pressing', 'claret', x + dx, -4.848, 0.024, 0.075, 0.011, 0.176, 0.003)
    for z in (-0.143, 0.184, 0.474):
        s.box('Lip', 'iron', x, -4.897, z, PANEL, 0.118, 0.033, 0.005)
    s.box('Light well', 'iron', x, -4.924, 0.326, PANEL - 0.006, 0.084, 0.275, 0.008)
    lens = 'standby' if standby else 'guide'
    s.box('Diffuser', 'band' if failed else lens, x, -4.876, 0.323, PANEL - 0.049, 0.037, 0.207, 0.014, True)
    for side in (-1, 1):
        s.box('Socket', 'alloy', x + side * (PANEL / 2 - 0.016), -4.872, 0.326, 0.031, 0.061, 0.246, 0.005)


# Both the grilles and the pressed shell use these same stations.
ARC_STEPS = 64


def fan_skin(s, point, top, panels=4, *, collar=False, profile=roll, begin=0., strike=None):
    """One closed pressing. Split UVs at the joints, never the shading normals."""
    # Keep every seam, toe and lamp seat on the survey. Draw the skin
    # inward only within the pressed field, easing out at both tangents.
    rows = {j/24 for j in range(25)}
    for a,b in LINER_FIELDS:
        rows.update((a, a+.009, b-.009, b))
    times = sorted({begin} | {t for t in rows if t > begin})
    sections = len(times)-1
    stride = 2*(sections+1)
    vertices, faces = [], []
    for i in range(ARC_STEPS+1):
        for j in range(stride):
            t = times[min(j, stride-1-j)]
            u = i/ARC_STEPS
            seam = abs(panels*u-round(panels*u))
            if collar and t >= 11/24:
                seam = min(u, 1-u)
            seat = max(min(t-a, b-t) for a,b in LINER_FIELDS)
            # The second field wraps the very tight inner radius as one
            # piece. Fade its draw as the radius collapses under the belt.
            blend = min(1., max(0., (seam-.075)/.085), max(0., seat/.009))
            blend *= min(1., (t-begin)*50)
            if collar:
                blend *= min(1., (1-t)*3)
            d, z = profile(top, t, -DRAW*blend if j <= sections else -.025)
            vertices.append(point(i/ARC_STEPS, -d, z))
            if i:
                n = i*stride+j
                m = i*stride+(j+1)%stride
                faces.append((n-stride, m-stride, m, n))
    faces.extend((tuple(range(stride)), tuple(range(len(vertices)-stride, len(vertices)))))
    mesh = s.solid('Fan pressing', 'liner', vertices, faces, 0).data
    if strike:
        # Keep one continuous normal field across the damaged panel.
        mesh.materials.append(bpy.data.materials['rs_' + strike[1]])
        joint = times.index(11/24)
    for face in mesh.polygons:
        face.use_smooth = all(v%stride <= sections for v in face.vertices)
        panel = min(v//stride for v in face.vertices)*panels//ARC_STEPS
        if strike and panel == strike[0] and max(v % stride for v in face.vertices) <= joint:
            face.material_index = 1
        for loop in face.loop_indices:
            i, j = divmod(mesh.loops[loop].vertex_index, stride)
            t = times[min(j, stride-1-j)]
            u = i/ARC_STEPS
            # End the four full-width dies at the horizontal panel joint.
            # A single narrower return wraps the tight radius under the belt.
            if collar and min(times[min(v%stride, stride-1-v%stride)] for v in face.vertices) >= 11/24:
                x = .25 + .48*(u-.5)*(.08+.92*((1-t)*24/13)**2)
            else:
                x = .5*(panel%2+.02+.96*(panels*u-panel))
            mesh.uv_layers.active.data[loop].uv = (x, .01+.98*t)


def inner_sill(s, count):
    """Keep a level claret riser under the elbows and the blast camera bay."""
    def point(u, d, z):
        x = (u-.5)*count*PANEL
        if count == 4:
            # Pull both rolls just clear of the retained inner hull at
            # the bisector. Keep the joint hidden under the belt lip.
            k = min(1., max(0., (d-4.25)/.71))
            d -= .090*sin(pi*u)**2*k*k*(3-2*k)
        elif z > CURB:
            # The low blast shot needs a shallower flare behind the drum.
            # Ease into the neighbouring pressings without dropping the sill.
            k = min(1., min(u, 1-u)*11)
            z -= .65*k*k*(3-2*k)*(z-CURB)*max(0., (-.145-z)/.917)**2
        return x, -d, z

    fan_skin(s, point, False, count)
    if count == 4:
        fan_skin(s, point, True, count)
    rows = [[point(i/ARC_STEPS, d, z) for d, z in
             ((2.5865, DECK), (2.7215, DECK), (2.7215, CURB), (2.5865, CURB))]
            for i in range(ARC_STEPS+1)]
    sweep(s, 'Skirt', 'claret', rows, .003)


def liner(parent, count=4, *, standby=False, window=False, impacts=None,
          bow=False, inside=False, failed=False):
    s = Section(parent, 'Intact pressings')
    rolls = (False,) if window else (True, False)
    for i in range(count):
        x = (i - (count - 1) / 2) * PANEL
        if window:
            # Same pressed shoulder as the opposite wall, cut at the lintel.
            formed_skin(s, x, True, int(x < 0), end=.37)
            for j in range(4):
                t = .105 + .058*j
                sheet(s, 'Shoulder flute', 'locker', x, .435, True, t, t+.04, .007-DRAW, .014, .003, .03)
        for top in rolls:
            if inside and (count == 4 or not top):
                continue
            if bow and not top:
                # The curve has a lower strap but no upright lamp or upper rib.
                # Make room for the strap between the two lower sheets.
                half = Section(parent, 'Shortened pressing')
                offset = RIB/2 if x > 0 else -RIB/2
                half.frame @= Matrix.Translation((offset, 0, 0)) @ Matrix.Diagonal(
                    (1-RIB/(2*PANEL), 1, 1, 1))
                pressing(half, x, top, struck=impacts and impacts.get((top, i)))
            else:
                pressing(s, x, top, struck=impacts and impacts.get((top, i)))
        belt(s, x, failed, standby=standby)
    if bow:
        sheet(s, 'Lower strap', 'arch', 0, RIB-.006, False, 0, 1, .002, .05)
        s.box('Strap return', 'arch', 0, -2.66, (CURB+DECK)/2, RIB, .158, CURB-DECK, .004)
    # A dark backing closes service seams without a second coincident skin.
    for top in rolls:
        if not inside or (top and count == 2):
            sheet(s, 'Inner shell', 'iron', 0, count * PANEL, top, 0, 1, -0.030, 0.053)
    if inside:
        inner_sill(s, count)


def junction_section(parent, top):
    """Map the same press tool to the junction's deeper quarter ellipse."""
    s = Section(parent, 'Junction return')
    y, z = roll(top, 0)
    dy, dz = roll(top, 1)
    a, b = junction_roll(top, 0)
    c, d = junction_roll(top, 1)
    s.frame = (Matrix.Translation((0, a, b))
               @ Matrix.Diagonal((HALF/(2*PANEL), (c-a)/(dy-y), (d-b)/(dz-z), 1))
               @ Matrix.Translation((0, -y, -z)))
    return s


def junction_pair(parent, outage=False):
    """The deeper shell ends at the deck, with no raised skirt at the drain."""
    for top in (False, True):
        s = junction_section(parent, top)
        for sign in (-1, 1):
            pressing(s, sign*PANEL/2, top, skirt=False)
        sheet(s, 'Inner shell', 'iron', 0, 2*PANEL, top, 0, 1, -.030, .053)
    junction_belt(parent, outage)


def deep_bay(parent, width=PITCH, *, outage=False, pod=False, feed_bay=None):
    """Carry the cabin stampings around the deeper roll on the upper deck."""
    count = round(4*width/PITCH)
    if count not in (2,4) or abs(count*PITCH/4-width) > .001:
        raise ValueError('A deep bay needs one or two complete liner pairs')
    for top in (False, True):
        s = junction_section(parent, top)
        for i in range(count):
            x = (i-(count-1)/2)*PANEL
            if i == feed_bay and not top:
                # The pod terminal has a separate conduit shoe. No moving
                # cover or pull where its conduit enters the lower hull.
                sheet(s, 'Feed landing', 'pearl', x, PANEL-.012, top, 0, 1, 0, .048)
            else:
                pressing(s, x, top, skirt=False)
        sheet(s, 'Inner shell', 'iron', 0, count*PANEL, top, 0, 1, -.030, .053)
    if not pod:
        waist(parent, width=width, outage=outage)
        return
    # The rescue gallery has an unlit pressed rub rail. The light and the
    # release controls belong on the boarding side of the aisle.
    s = Section(parent, 'Rescue belt')
    s.box('Channel', 'iron', 0, -4.953, .18, width, .175, .74, .005)
    for i in range(count):
        x = (i-(count-1)/2)*width/count
        s.box('Enamel', 'frame', x, -4.831, .18, width/count-.009, .1, .657, .008)
        for z in (.025,.329):
            s.rim('Swage', 'arch', outline(.915,.21,.035,x,z),
                  outline(.870,.169,.026,x,z), -4.798,-4.762,.004)


def junction_belt(parent, outage):
    waist(parent, width=HALF, outage=outage)
    if outage:
        # Keep the same socket pitch. Only a strip of each lens has power.
        s = Section(parent, 'Standby circuit')
        for sign in (-1, 1):
            s.box('Reserve diffuser', 'reserve', sign*HALF/4, -4.699, .30,
                  HALF/2-.109, .012, .132, .003)


def rib(parent, dead=False, *, standby=False):
    """White lozenges on cast red cheeks. Only the failed face loses power."""
    s = Section(parent, 'Flush transverse frame')
    for top in (True, False):
        sheet(s, 'Web', 'seal', 0, RIB, top, 0, 1, -0.016, 0.098)
        for side in (-1, 1):
            sheet(s, 'Edge', 'alloy', side * 0.202, 0.016, top, 0, 1, 0.003, 0.036, 0.002)
        # Closely spaced lines continue behind the light carrier.
        for i in range(-2, 3):
            sheet(
                s,
                'Feed',
                'grate' if i % 2 else 'iron',
                i * 0.074,
                0.049,
                top,
                0 if top else 0.758,
                0.99,
                0.008,
                0.038,
                0.008,
            )
    sheet(s, 'Enamel strap', 'arch', 0, 0.396, False, 0, 0.768, 0.011, 0.041, 0.006)
    for i in range(3):
        for dx in (-0.09, 0.09):
            t = 0.027 + i * 0.24
            sheet(s, 'Stiffener', 'frame', dx, 0.16, False, t, t + 0.217, 0.017, 0.016, 0.002)
            sheet(s, 'Inset', 'arch', dx, 0.14, False, t + 0.007, t + 0.205, 0.021, 0.009, 0.002)
    s.box('Strap return', 'arch', 0, -2.66, (CURB + DECK) / 2, RIB, 0.158, CURB - DECK, 0.004)
    lamp = 'standby' if standby else 'white'
    for i in (-1, 0, 1):
        sheet(
            s,
            'Shoulder lamp',
            'band' if dead else lamp,
            i * 0.119,
            0.106,
            True,
            0.219,
            0.369,
            0.024,
            0.025,
            0.004,
        )
    for t in (0.202, 0.369):
        sheet(s, 'Clamp', 'alloy', 0, RIB, True, t, t + 0.017, 0.029, 0.045, 0.003)

    lozenge(s, dead, standby=standby)


def junction_frame(parent, outage=False):
    """Bear on the deeper roll all the way to the drain, clear of the aisle."""
    s = Section(parent, 'Junction strap')
    for top in (True, False):
        sheet(s, 'Bearing', 'iron', 0, RIB, top, 0, 1, .014, .063, profile=junction_roll)
        for side in (-1, 1):
            sheet(s, 'Ferrule', 'alloy', side*.201, .015, top, 0, 1, .019, .017, profile=junction_roll)
    for i in range(-2, 3):
        sheet(s, 'Feed', 'grate' if i % 2 else 'iron', i*.074, .049, True,
              0, .99, .025, .025, .005, profile=junction_roll)
    if not outage:
        for i in range(-1, 2):
            sheet(s, 'Shoulder lamp', 'white', i*.119, .106, True, .219, .369,
                  .036, .024, .004, profile=junction_roll)
    sheet(s, 'Enamel strap', 'arch', 0, .386, False, 0, 1, .023, .024, profile=junction_roll)
    for i in range(3):
        for sign in (-1, 1):
            t = .027+i*.24
            sheet(s, 'Inset', 'frame', sign*.09, .161, False, t, t+.217,
                  .027, .013, profile=junction_roll)
            sheet(s, 'Swage', 'arch', sign*.09, .14, False, t+.007, t+.205,
                  .031, .012, profile=junction_roll)
    lozenge(s, outage)


def lozenge(s, dead, *, standby=False):
    # The end cap is set into a flared metal saddle, without a guard across
    # the lit face. The two shallow facets are legible from either hatch.
    def lens(w, h):
        return [
            (w * u, 0.307 + h * v)
            for u, v in (
                (-1, -0.21),
                (-0.29, -1),
                (0.29, -1),
                (1, -0.21),
                (1, 0.21),
                (0.29, 1),
                (-0.29, 1),
                (-1, 0.21),
            )
        ]

    s.profile('Carrier', 'iron', lens(0.207, 0.555), -5.017, -4.563, 0.009)
    s.rim('Enamel bezel', 'ruby', lens(0.192, 0.53), lens(0.142, 0.468), -4.607, -4.511, 0.007)
    s.rim('Lip', 'alloy', lens(0.142, 0.468), lens(0.134, 0.456), -4.552, -4.519, 0.002)
    lamp = 'standby' if standby else 'guide'
    s.profile('Opal', 'belt' if dead else lamp, lens(0.139, 0.46), -4.56, -4.532, 0.005, artwork='vertical')
    for side in (-1, 1):
        s.box('Mount', 'belt', side * 0.182, -4.776, 0.225, 0.059, 0.356, 0.681, 0.007)

    s.box('Post', 'iron', 0, -4.983, 0.17, RIB, 0.149, 0.72, 0.006)


# (transverse centre, outside radius, joint offset), in metres. The stock
# recess groups narrow lines in the valleys between much larger pipes.
WELL = (
    (-0.950, 0.064, -0.38),
    (-0.728, 0.126, -0.38),
    (-0.524, 0.047, 0.24),
    (-0.418, 0.033, 0.24),
    (-0.306, 0.054, -0.09),
    (-0.110, 0.113, 0.41),
    (0.078, 0.048, -0.21),
    (0.187, 0.033, -0.21),
    (0.299, 0.052, 0.12),
    (0.510, 0.128, -0.31),
    (0.741, 0.075, 0.37),
    (0.928, 0.081, 0.37),
)
GALLERY = (
    (1.539, 0.042, -0.45),
    (1.684, 0.078, 0.34),
    (1.826, 0.035, -0.06),
    (1.919, 0.030, -0.06),
    (2.021, 0.047, 0.47),
    (2.161, 0.070, -0.32),
)
# Three sleeve intervals per bay. UVs meet at every module boundary.
SLEEVE_PITCH = PITCH / 3


def pipe_run(s, rows, *, side=0):
    """Fit one bundle to the rail and align the metal finish with its joints."""
    low, high = (1.475, 2.244) if side else (-1.045, 1.045)
    half = HALF if side else 0.79
    for i, (centre, r, joint) in enumerate(rows):
        # Include the sleeve lips in the fit, even for adjacent paired lines.
        bottom = 2.018 if side else 1.965
        if centre - r - 0.008 < low or centre + r + 0.008 > high or bottom + 2 * r + 0.008 > 2.2315:
            raise ValueError(f'Pipe sleeve outside its channel at {centre}')
        low = centre + r + 0.008
        y = (side or 1) * centre
        if side:
            joint *= side
        z = bottom + r
        sides = 20 if r >= 0.095 else 12
        finish = 'mainpipe' if r >= 0.075 else 'pipe'
        obj = tube(s, 'Service line', finish, [(-half, y, z), (half, y, z)], r, sides)
        # Unwrap the circular section once. Leave the caps flat, and vary
        # the angular start so neighbouring lines never share the same streak.
        mesh = obj.data
        uv = mesh.uv_layers.active.data
        for face in mesh.polygons:
            if len(face.vertices) != 4:
                continue
            face.use_smooth = True
            angles = [j % sides for j in face.vertices]
            wraps = max(angles) - min(angles) > 1
            for k, a in zip(face.loop_indices, angles, strict=True):
                x = mesh.vertices[mesh.loops[k].vertex_index].co.x
                v = 1 if wraps and a == 0 else a / sides
                uv[k].uv = ((x - joint) / SLEEVE_PITCH + 0.5, v + (i * 0.379 + side * 0.23) % 1)
        for n in range(-1, 2) if side else (0,):
            x = joint + n * SLEEVE_PITCH
            tube(s, 'Sleeve', 'iron', [(x - 0.023, y, z), (x + 0.023, y, z)], r + 0.006, sides)
            if r >= 0.07:
                tube(s, 'Lip', 'alloy', [(x + 0.014, y, z), (x + 0.022, y, z)], r + 0.008, sides)


def check_pipe_joins(path):
    """The same keel repeats end to end. Check the exported sides, excluding flat end caps."""
    with np.load(path) as data:
        for slot in ('rs_pipe', 'rs_mainpipe'):
            mesh = data[slot]
            sides = mesh[np.abs(mesh[:, :, 3]).max(axis=1) < 0.01]
            if not len(sides) or np.ptp(sides[:, :, 7], axis=1).max() > 1 / 12 + 1e-4:
                raise ValueError(f'Broken cylindrical wrap on {slot}')
            vertices = sides.reshape(-1, 8)
            ends = []
            for x in (-HALF, HALF):
                edge = vertices[np.isclose(vertices[:, 0], x), 1:].copy()
                # Compare YZ, normals and periodic UVs at the next bay.
                edge[:, 5:] %= 1
                ends.append(np.unique(edge.round(4), axis=0))
            if not len(ends[0]) or not np.array_equal(*ends):
                raise ValueError(f'Discontinuous {slot} across keel joint')


def raceway(parent, *, outage=False):
    """A red spine separated from the broad pale shoulders by two galleries."""
    s = Section(parent, 'Ceiling service galleries')
    box = s.box
    box('Backplane', 'seal', 0, 0, 2.304, PITCH, 5.39, 0.145)
    for sign in (-1, 1):
        gallery(s, sign, outage=outage)
    spine(s)


def gallery(s, sign, *, outage=False):
    box = s.box
    box('Longeron', 'pearl', 0, sign * 2.477, 1.978, PITCH, 0.443, 0.62, 0.012)
    box('Lower lip', 'locker', 0, sign * 2.472, 1.682, PITCH, 0.458, 0.057, 0.008)
    box('Runner', 'iron', 0, sign * 1.191, 2.066, PITCH, 0.079, 0.328, 0.007)
    for i in range(4):
        x = (i - 1.5) * PITCH / 4
        box('Recess', 'iron', x, sign * 1.318, 2.017, PITCH / 4, 0.228, 0.133)
        box('Opal', 'reserve' if outage else 'white', x, sign * 1.318, 1.944, PITCH / 4 - 0.031, 0.179, 0.035, 0.008)
        box('Joint', 'kick', x, sign * 2.244, 1.938, 0.018, 0.034, 0.516, 0.003)
    pipe_run(s, GALLERY, side=sign)
    box('Rail', 'alloy', 0, sign * 1.45, 2.038, PITCH, 0.049, 0.247, 0.004)
    for x in (-1.73, 1.73):
        box('Hanger', 'iron', x, sign * 1.854, 1.993, 0.078, 0.811, 0.053, 0.006)


def spine(s):
    box = s.box
    for sign in (-1, 1):
        x = sign * 1.584
        box('Canopy', 'claret', x, 0, 1.991, 1.53, 2.328, 0.166, 0.009)
        for y in (-0.583, 0.583):
            box('Seam', 'oxide', x, y, 1.906, 1.371, 1.015, 0.009, 0.002)
            box('Pressing', 'claret', x, y, 1.901, 1.351, 0.996, 0.01, 0.003)
            for dx in (-0.57, 0.57):
                box('Latch', 'belt', x + dx, y, 1.894, 0.063, 0.021, 0.008, 0.002)
        box('Socket', 'alloy', sign * 0.822, 0, 2.069, 0.114, 2.34, 0.33, 0.005)
        box('Pipe rail', 'iron', 0, sign * 1.106, 2.115, 1.602, 0.122, 0.232, 0.005)
    well(s)


def well(s):
    box = s.box
    pipe_run(s, WELL)
    # Partial retaining straps sit under the runs, clear of the luminous rails.
    for x, y0, y1, gaps in ((0.249, -0.127, 0.525, (5, 8)), (-0.512, -0.769, -0.30, (1, 3))):
        box('Strap', 'belt', x, (y0 + y1) / 2, 1.948, 0.067, y1 - y0, 0.035, 0.004)
        for gap in gaps:
            left, r0, _ = WELL[gap]
            right, r1, _ = WELL[gap + 1]
            y = (left + r0 + right - r1) / 2
            box('Backplane tie', 'iron', x, y, 2.099, 0.028, 0.012, 0.271, 0.002)
            box('Tie head', 'alloy', x, y, 1.928, 0.031, 0.031, 0.009, 0.003)


def pulled_fasteners(part, end, lifted):
    """The same keeper spacing as an intact lower skin, with one torn tongue."""
    for sign in (-1, 1):
        x = sign * .479
        # The far pair stayed in their seats. At the free end the tab
        # pulled through on one side and peeled back on the other.
        sheet(part, 'Keeper', 'belt', x, .037, False, end-.03, end-.021, .005, .009, .001)
        sheet(part, 'Bare seat', 'alloy', x, .048, False, .047, .066, .003, .006, .001)
        sheet(part, 'Keyway', 'seal', x, .029, False, .051, .062, .005, .004, .001)
        if sign != lifted:
            continue
        rows = []
        for t, depth in ((.057, .001), (.054, .014), (.041, .031), (.029, .030), (.018, .016)):
            rows.append([(x + dx, *roll(False, t, depth + dz))
                         for dx, dz in ((-.018, 0), (.018, 0), (.018, -.005), (-.018, -.005))])
        sweep(part, 'Peeled keeper', 'rim', rows, .001)
        # Exposed metal follows the direction the tab was dragged.
        for dx, length in ((-.012, .028), (.007, .037)):
            sheet(part, 'Scrape', 'alloy', x+dx, .004, False, .047-length, .048, .002, .004, .0006)


def fallen_end(parent, x, yaw):
    """A snapped end resting on the floor and the edge of the raised curb."""
    loose = Section(parent, 'Dropped end')
    loose.frame = (
        Matrix.Translation((x, -1.56, DECK + 0.061))
        @ Matrix.Rotation(yaw, 4, 'Z')
        @ Matrix.Rotation(-0.151, 4, 'X')
        @ Matrix.Translation((0, SHOULDER, -CURB))
    )
    formed_skin(loose, 0, False, 1, end=.424, gauge=.063)
    pulled_fasteners(loose, .416, 1 if yaw < 0 else -1)
    for dx in (-0.406, 0.406):
        sheet(loose, 'Channel', 'iron', dx, 0.032, False, 0.043, 0.417, -0.058, 0.024)


def sprung_panel(parent, steam):
    """Reuse the wall curvature. Expose a perforated channel on the torn edge."""
    leaf = Section(parent, 'Released panel')
    if steam:
        # Slide the loose edge away from the conductor and cant it towards
        # the fragment. Both high corners are left clear of the working area.
        base, turn, cant = (0.433, -2.328, -0.743), -0.66, 0.094
    else:
        # The other sheet lies across the drain, with its long edge exposed.
        base, turn, cant = (-2.283, -2.04, -0.748), 1.436, -0.041
    leaf.frame = (
        Matrix.Translation(base)
        @ Matrix.Rotation(turn, 4, 'Z')
        @ Matrix.Rotation(cant, 4, 'Y')
        @ Matrix.Rotation(0.239, 4, 'X')
        @ Matrix.Translation((0, SHOULDER, -CURB))
    )
    width = PANEL - 0.012
    formed_skin(leaf, 0, False, 0, end=.654, gauge=.061)
    pulled_fasteners(leaf, .626, -1 if steam else 1)
    for sign in (-1, 1):
        x = sign * (width / 2 - 0.024)
        sheet(leaf, 'Return', 'iron', x, 0.047, False, 0.003, 0.652, -0.055, 0.088)
        for i in range(17):
            t = 0.008 + i * 0.038
            y, z = roll(False, t, -0.101)
            for dz in (-0.019, 0.019):
                leaf.box('Perforation', 'seal', sign * width / 2, y, z + dz, 0.009, 0.055, 0.022, 0.003)
    leaf.box('Folded end', 'iron', 0, -2.621, CURB - 0.095, width, 0.05, 0.083, 0.004)
    for i in range(-5, 6):
        leaf.box('Drain slot', 'seal', i * 0.09, -2.593, CURB - 0.096, 0.052, 0.011, 0.039, 0.005)
    # Attach to the service bed using the transformed underside. Keep both
    # legs on the hull side of the drain, out of the space under the free lip.
    for offset in (-0.218, 0.218):
        x, t = (offset, 0.337) if steam else (-0.421, 0.345 + offset * 0.52)
        tx, ty, tz = leaf.frame @ Vector((x, *roll(False, t, -0.052)))
        s = Section(parent, 'Bent support')
        s.box('Web', 'iron', tx, ty, (tz + DECK) / 2, 0.051, 0.078, tz - DECK, 0.004)


def pipe_bank(s, centre, half_span, top):
    """Fit lines between the pressure shell and a closed, removable pressing."""
    if top:
        # Carry one line behind each slot in the surviving screen.
        layout = [(i/10 + .081, .036, 'alloy' if i % 3 else 'kick') for i in range(10)]
    else:
        # t along the liner, bore radius in metres, existing ship finish.
        # Narrow pairs in the gaps between mains sit closer to the skin.
        layout = [
            (.109, .021, 'alloy'), (.128, .021, 'kick'), (.168, .043, 'iron'),
            (.208, .026, 'rim'), (.232, .026, 'alloy'), (.274, .048, 'kick'),
            (.311, .017, 'oxide'), (.329, .017, 'alloy'), (.371, .046, 'band'),
            (.409, .021, 'iron'), (.432, .021, 'rim'), (.477, .043, 'alloy'),
            (.525, .027, 'kick'), (.557, .027, 'belt'), (.608, .041, 'iron'),
            (.661, .021, 'alloy'), (.692, .021, 'oxide'), (.754, .035, 'alloy'),
        ]
    # Test the full fitting envelopes in cross section. A nominal radial
    # offset overstates the room available on the flatter part of the roll.
    skins = np.array([roll(top, t, depth) for depth in (-.061, -.265)
                      for t in np.linspace(0, 1, 501)])
    runs = []
    for i, (t, r, mat) in enumerate(layout):
        depth = -.161 if r > .03 else -.134
        yz = np.array(roll(top, t, depth))
        collar = r + (.013 if r > .03 else .008)
        if (np.linalg.norm(skins-yz, axis=1).min() < collar+.003
                or any(np.linalg.norm(previous-yz) < reach+collar+.003 for previous, reach in runs)):
            raise ValueError(f'Pipe fitting fouls adjacent run or liner at {top=}, {t=}')
        runs.append((yz, collar))

        def sleeve(label, finish, offset, length, radius, sides=10):
            x = centre + offset
            tube(s, label, finish, [(x-length/2, *yz), (x+length/2, *yz)], radius, sides)

        sleeve('Feed' if top else 'Service line', mat, 0, 2*half_span, r, 12 if r > .03 else 8)
        if top:
            continue

        # Rubber isolators sit on the common rail, with a crimp at each
        # bulkhead. Offset the unions so a spanner can reach the larger nuts.
        for offset in (-half_span+.069, 0, half_span-.069):
            sleeve('Isolator', 'iron', offset, .072, collar-.003)
            sleeve('Ferrule', 'rim' if i % 3 else 'belt', offset, .026, collar)
        if r > .03:
            nut = -.61 if i % 2 else -.38
            sleeve('Union', 'belt', nut, .15, r+.005)
            sleeve('Hex nut', 'rim', nut-.027, .063, collar, 6)
            sleeve('Witness band', 'claret' if i % 2 else 'kick', nut+.052, .021, r+.009)
            sleeve('Line ID', 'kick', .58, .046, r+.002)
        else:
            sleeve('Crimp', 'belt', .31, .05, collar)


def repair(parent, steam=False):
    """Lift two lower pressings from their seats, keeping the service lines inboard of the backing."""
    s = Section(parent, 'Damaged bay')
    for top in (False, True):
        sheet(s, 'Pressure hull', 'iron', 0, 4 * PANEL, top, 0, 1, -0.265, 0.042)
    for i in range(4):
        x = (i - 1.5) * PANEL
        if not steam and i >= 2:
            belt(s, x, False)
            pressing(s, x, True)
            pressing(s, x, False)
            continue
        belt(s, x, True)
        if i in (1, 2):
            pressing(s, x, True, dark=True)
        else:
            if steam and i == 0:
                sheet(s, 'Droid recess', 'kick', x, PANEL - 0.012, False, 0.061, 1, 0, 0.055)
            elif steam:
                pressing(s, x, False)
            else:
                sheet(s, 'Root', 'kick', x, PANEL - 0.02, False, 0.553, 1, 0, 0.043)
            # The exposed upper tray has slotted ribs. Lines run behind
            # the grille and are supported on the edges of the opening.
            pipe_bank(s, x, .492, True)
            for sign in (-1, 1):
                sheet(s, 'Suspension', 'iron', x + sign * 0.492, 0.073, True, 0, 1, -0.045, 0.225)
            for j in range(10):
                t = j / 10
                sheet(s, 'Slotted tray', 'belt', x, 0.969, True, t, t + 0.062, -0.019, 0.038)
            for j in range(-3, 4):
                sheet(s, 'Stringer', 'belt', x + j * 0.137, 0.05, True, 0, 1, -0.015, 0.026)
    # Align the run with the missing pressings. Sink both ends into the
    # jambs so an oblique sightline cannot see a pipe ending in mid-air.
    centre = 0 if steam else -PANEL
    for x in (centre - PANEL, centre + PANEL):
        sheet(s, 'Jamb', 'iron', x, 0.085, False, 0.053, 1, -0.041, 0.24)
    sheet(s, 'Clamp rail', 'iron', centre, .064, False, .077, .80, -.159, .116)
    pipe_bank(s, centre, PANEL, False)
    sprung_panel(parent, steam)
    if steam:
        sheet(s, 'Root', 'belt', -PANEL / 2, PANEL - 0.02, False, 0.68, 1, 0, 0.043)
        sheet(s, 'Broken return', 'belt', PANEL / 2, PANEL - 0.02, False, 0.432, 1, 0, 0.061)
        s.box('Fractured curb', 'iron', PANEL / 2, -2.66, DECK + 0.096, PANEL, 0.136, 0.192, 0.007)
        fallen_end(parent, 1.708, -0.229)
    else:
        pressing(s, -PANEL / 2, False)
        fallen_end(parent, 3.611, 0.355)


DECK_EDGE = 2.179
DIE_SCALE = .92907 / (2 * DECK_EDGE)
DRAIN_AXIS = 2.402


def drain_strips(count, *, reinforced=False):
    """Profile in metres, stations as fractions of the complete run."""
    yield 'Gutter', 'seal', 0., 1., -.021, 2.397, .45, 0
    yield 'Edge bead', 'alloy', 0., 1., -.001, DECK_EDGE+.022, .044, .001
    yield 'Curb seat', 'iron', 0., 1., -.003, 2.598, .032, .001
    for i in range(count):
        def strip(name, slot, offset, width, top, y=DRAIN_AXIS, span=.36, bevel=.002, i=i):
            x = i + .5 + offset * 9 / PITCH
            half = width * 4.5 / PITCH
            return name, slot, (x-half)/count, (x+half)/count, top, y, span, bevel

        yield strip('Divider', 'alloy', 0, .038, -.003)
        for hand in (-1, 1):
            yield strip('Flute', 'alloy', hand * .192, .124, -.002)
            if reinforced:
                # Narrow central brace over the blades, still below the tread.
                yield strip('Brace', 'iron', hand * .074, .012, -.002, bevel=0)
            for j in range(8):
                yield strip('Strainer', 'alloy' if reinforced else 'iron', hand * .074,
                            .111, -.005 if reinforced else -.007,
                            DRAIN_AXIS + (j - 3.5) * .044, .026, 0)


def pressed_deck(parent, *, reinforced=False):
    """A full-width sheet and the paired strainers under the red curbs."""
    s = Section(parent, 'Passage tread')
    # LHR_flr01 on object3005, 3086, 3055 and 2891. Keep the central
    # roundels on the passage axis. Complete two repeats per bay so the
    # necks meet across the original mesh boundaries without a UV jump.
    sheet = s.box('Pressing', 'passdeck', 0, 0, DECK - .022, PITCH, 2 * DECK_EDGE, .044, 0)
    for loop in sheet.data.loops:
        x, y, _ = sheet.data.vertices[loop.vertex_index].co
        sheet.data.uv_layers.active.data[loop.index].uv = (.25 + DIE_SCALE*y, -x / PITCH)

    for sign in (-1, 1):
        for name, slot, a, b, top, y, span, edge in drain_strips(9, reinforced=reinforced):
            s.box(name, slot, (a+b-1)*HALF, sign*y, DECK+top-.018, (b-a)*PITCH, span, .036, edge)


def check_deck_joins(path):
    """Reject a step, a missing strip or a shifted die across a bay join."""
    with np.load(path) as data:
        sheet = data['rs_passdeck']
    top = sheet[(sheet[:, :, 5] > .999).all(axis=1)]
    a, b, c = top[:, :, :3].transpose(1, 0, 2)
    area = np.cross(b - a, c - a)[:, 2].sum() / 2
    if not np.isclose(area, PITCH * 2 * DECK_EDGE) or not np.allclose(top[:, :, 2], DECK):
        raise ValueError('Passage pressing must cover the full bay at deck height')
    vertices = top.reshape(-1, 8)
    ends = []
    for x in (-HALF, HALF):
        edge = vertices[np.isclose(vertices[:, 0], x), 1:].copy()
        # Position along the joint, height, normal and wrapped die coordinates.
        edge[:, 5:] %= 1
        ends.append(np.unique(edge.round(4), axis=0))
    if not len(ends[0]) or not np.array_equal(*ends):
        raise ValueError('Discontinuous passage pressing across deck joint')


def check_approach_liners(dest):
    """Require the belt, toe and header to register across end-to-end swaps."""
    for model in ('Half', 'Strike', 'Spall', 'Scuff', 'Ding', 'Salvo', 'BowHit',
                  'Reserve', 'Out', 'Sill', 'Bow', 'Inside', 'Step'):
        with np.load(dest / f'Liner{model}.npz') as data:
            half = PANEL * (2 if model == 'Inside' else 1)
            lens = {'Reserve': 'rs_standby', 'Out': 'rs_band'}.get(model, 'rs_guide')
            glass = data[lens][:, :, :3].reshape(-1, 3)
            extent = np.array([half-.0245, -4.8575, .4265])
            if not np.allclose(glass.max(axis=0), extent, atol=.001):
                raise ValueError(f'{model} has a misplaced waist light')
            points = data['rs_liner'][:, :, :3].reshape(-1, 3)
            if model in ('Inside', 'Step'):
                # Inspect the exported face along the entire run. Matching
                # just the two ends missed both a sunken toe and a gap above.
                for top in (False, True):
                    z = roll(top, 0)[1]
                    rim = points[np.isclose(points[:, 2], z, atol=.0001)]
                    if top and model == 'Step':
                        continue  # Standard pair of separate upper pressings.
                    u = np.linspace(0, 1, ARC_STEPS+1)
                    d = np.full_like(u, SHOULDER)
                    expected = np.column_stack(((2*u-1)*half, -d))
                    edge = np.unique(rim[:, :2], axis=0)
                    if edge.shape != expected.shape or not np.allclose(edge, expected, atol=.0001):
                        raise ValueError(f'{model} loses its seat at {top=}')
            for name in ('rs_strike', 'rs_volley'):
                if name in data:
                    points = np.vstack((points, data[name][:, :, :3].reshape(-1, 3)))
            for sign in (-1, 1):
                end = points[sign*points[:, 0] > half-.008, 1:]
                for top in (False, True):
                    if not np.any(np.all(np.abs(end-roll(top, 0)) < .002, axis=1)):
                        raise ValueError(f'{model} misses the adjacent pressing at {sign=}, {top=}')


def check_liners(dest, names, *, deep=False):
    """Check both tools, including the offcuts, before the room bake."""
    for name in names:
        with np.load(dest / (name+'.npz')) as assembly:
            corners = assembly['rs_liner']
        uv = corners[:, :, 6:]
        right = uv[:, :, 0] > .5
        if not np.isfinite(corners).all() or uv.min() <= 0 or uv.max() >= 1:
            raise ValueError(f'{name}: wrapped or invalid liner coordinates')
        if not np.array_equal(right.any(axis=1), right.all(axis=1)):
            raise ValueError(f'{name}: triangle crosses the two press patterns')
        if name in ('LinerSteam', 'LinerBreach'):
            continue
        # The centreline at each end of a roll is independent of the
        # panel pitch. A scaled panel must still land on the local rail.
        roll_at = junction_roll if deep else roll
        yz = corners[:, :, 1:3].reshape(-1, 2)
        for top in (False, True):
            # Both dies must retain their draw after fitting the deeper
            # ellipse. Check the landed vertices, independently of Blender.
            start = np.array(roll(top, 0))
            scale = np.subtract(roll_at(top, 1), roll_at(top, 0)) / (roll(top, 1)-start)
            for t in (.25, .75):
                center = roll_at(top, 0) + (roll(top, t, -DRAW)-start)*scale
                if not np.any(np.all(np.abs(yz-center) < .0001, axis=1)):
                    raise ValueError(f'{name}: flat liner at {top=}, {t=}')
            for end in (0, 1):
                if not np.any(np.all(np.abs(yz-roll_at(top, end)) < .0001, axis=1)):
                    raise ValueError(f'{name}: liner misses its rail at {top=}, {end=}')


ASSEMBLIES = [
    ('JunctionPair', junction_pair),
    ('JunctionCold', lambda p: junction_pair(p, True)),
    ('JunctionFrame', junction_frame),
    ('JunctionDark', lambda p: junction_frame(p, True)),
    ('LinerWall', liner),
    ('LinerHalf', lambda p: liner(p, 2)),
    ('LinerSill', lambda p: liner(p, 2, window=True)),
    ('LinerBow', lambda p: liner(p, 2, bow=True)),
    ('LinerInside', lambda p: liner(p, inside=True)),
    ('LinerStep', lambda p: liner(p, 2, inside=True)),
    ('LinerStrike', lambda p: liner(p, 2, impacts={(False, 0): 'volley'})),
    ('LinerSpall', lambda p: liner(p, 2, impacts={(True, 1): 'volley'})),
    ('LinerScuff', lambda p: liner(p, 2, impacts={(False, 1): 'strike'})),
    ('LinerDing', lambda p: liner(p, 2, impacts={(True, 0): 'strike'})),
    ('LinerSalvo', lambda p: liner(p, 2, impacts={(True, 0): 'volley', (False, 1): 'strike'})),
    ('LinerBowHit', lambda p: liner(p, 2, bow=True,
                                   impacts={(True, 1): 'volley', (False, 0): 'volley'})),
    ('LinerReserve', lambda p: liner(p, 2, standby=True)),
    ('LinerOut', lambda p: liner(p, 2, failed=True)),
    ('LinerReserveFrame', lambda p: rib(p, standby=True)),
    ('LinerFrame', rib),
    ('LinerDarkFrame', lambda p: rib(p, True)),
    ('LinerDeck', pressed_deck),
    ('LinerTrack', lambda p: pressed_deck(p, reinforced=True)),
    ('LinerKeel', raceway),
    ('LinerSteam', lambda p: repair(p, True)),
    ('LinerBreach', repair),
]


if __name__ == '__main__':
    dest = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    library(dest / 'Liner.blend', ASSEMBLIES)
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.16)
    check_pipe_joins(dest / 'LinerKeel.npz')
    check_deck_joins(dest / 'LinerDeck.npz')
    check_deck_joins(dest / 'LinerTrack.npz')
    check_liners(dest, ('LinerWall', 'LinerHalf', 'LinerSteam', 'LinerBreach'))
    check_liners(dest, ('JunctionPair', 'JunctionCold'), deep=True)
    check_approach_liners(dest)
