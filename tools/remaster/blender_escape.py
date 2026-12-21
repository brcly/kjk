"""Crew seating, freight controls and lifeboat fittings for a Republic service deck."""

import sys
from math import atan2, cos, pi, sin
from pathlib import Path

from mathutils import Matrix
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_escape_fittings import feeder, terminal, terminal_base
from blender_lifeboats import dispatch, divider, end_liner, gallery_end, instrument, socket, wing
from blender_passage import outline, passage_bulkhead, skin
from blender_passage_liner import check_liners, deep_bay
from blender_republic import library
from blender_watch import bank, endwall, transfer_island
from blender_transfer import LEG, PANEL, canopy, porthole, strip, transverse, wall


def jump_seat(parent, side, y):
    """An outward-facing seat cantilevered from the centre frame."""
    seat = Section(parent, 'Crew seat', (0, y, 0))
    seat.frame @= Matrix.Rotation(-side * pi / 2, 4, 'Z')
    b = seat.box
    b('Closed pedestal', 'belt', 0, .773, .195, .58, .33, .388, .016)
    for sign in (-1, 1):
        x = sign * 0.203
        seat.profile('Knee brace', 'iron', [(0.53, 0.102), (0.657, 0.102),
                     (1.23, 0.303), (1.23, 0.389), (0.53, 0.389)],
                     x - 0.038, x + 0.038, 0.012, across=True)
        b('Lug', 'rim', x, 0.65, 0.215, 0.124, 0.092, 0.237, 0.016)
    # Broad rolled nose, narrowing to the heel of the backrest.
    pan = Section(parent, 'Seat pan')
    pan.frame = seat.frame @ Matrix.Rotation(pi / 2, 4, 'X')
    pan.profile('Shell', 'pearl', [
        (-0.274, -0.61), (-0.296, -1.413), (-0.269, -1.544), (0.269, -1.544),
        (0.296, -1.413), (0.274, -0.61)], 0.378, 0.451, 0.028)
    b('Edge strip', 'rim', 0, 1.543, 0.409, 0.413, 0.009, 0.032)
    b('Cushion', 'seal', 0, 1.125, .452, .498, .625, .032, .018)
    b('Seat pad', 'loadmat', 0, 1.125, .468, .481, .606, .036, .016)
    back = Section(parent, 'Seat back')
    back.frame = seat.frame @ Matrix.Translation((0, 0.792, 0.44)) @ Matrix.Rotation(0.179, 4, 'X')
    back.profile('Shell', 'pearl', [(-0.285, -0.055), (-0.277, 0.555), (-0.217, 0.625),
                 (0.217, 0.625), (0.277, 0.555), (0.285, -0.055)], -0.167, 0.035, 0.022)
    for name, slot, w, h, r, lo, hi in (
        ('Welt', 'seal', .517, .556, .096, .025, .065),
        ('Padded insert', 'loadmat', .493, .534, .091, .053, .088),
    ):
        back.profile(name, slot, outline(w, h, r, 0, .302), lo, hi, .014)


def bench_end(parent, side):
    """Half-elliptical lamp wrapping the end of the seat bank (object1819)."""
    end = Section(parent, 'End diffuser')
    if side < 0:
        end.frame @= Matrix.Rotation(pi, 4, 'Z')

    def loop(width, reach):
        return ([(-width, 2.158)] +
                [(width*sin(i*pi/48), 2.73 + reach*cos(i*pi/48))
                 for i in range(-24, 25)] + [(width, 2.158)])

    def shell(name, material, bottom, top, edge):
        verts = [(x, y, z) for w, r, z in (bottom, top) for x, y in loop(w, r)]
        n = len(verts)//2
        faces = [tuple(range(n)), tuple(range(n, 2*n))]
        for i in range(n):
            j = (i+1) % n
            faces.append((i, j, j+n, i+n))
        obj = end.solid(name, material, verts, faces, edge)
        if material == 'guide':
            # Unwrap the whole arc. Box projection splits the lamp at its apex.
            mesh = obj.data
            for loop_uv in mesh.loops:
                row, k = divmod(loop_uv.vertex_index, n)
                mesh.uv_layers.active.data[loop_uv.index].uv = (.04+.92*k/(n-1), .13+.74*row)
        return obj

    shell('Shoe', 'iron', (1.029, 1.112, .001), (1.029, 1.112, .056), .009)
    shell('Skirt', 'frame', (1.051, 1.135, .043), (1.051, 1.135, .429), .009)
    # Two rows of recessed ventilation slots follow the rolled apron.
    for i in range(-3, 4):
        a = i*pi/8
        vent = Section(end.parts, 'Skirt vent')
        vent.frame = (end.frame @ Matrix.Translation((1.051*sin(a), 2.73+1.135*cos(a), 0))
                      @ Matrix.Rotation(-a, 4, 'Z'))
        for z in (.113, .347):
            vent.box('Return', 'oxide', 0, 0, z, .173, .013, .04, .004)
            vent.box('Slot', 'seal', 0, .006, z, .144, .006, .018, .002)
    shell('Lower seal', 'belt', (1.041, 1.123, .425), (.992, 1.078, .521), .006)
    # A single fluted lens with narrow vertical joints around its turn.
    def ring(t):
        return (.992-.207*t, 1.078-.322*t, .510+.462*t)
    shell('Diffuser', 'guide', ring(0), ring(1), .004)
    for i in (-18, -6, 6, 18):
        seam = []
        for t in (0, 1):
            w, r, z = ring(t)
            for d, k in ((-.004, -.09), (-.004, .09), (.006, .09), (.006, -.09)):
                a = (i+k)*pi/48
                seam.append(((w+d)*sin(a), 2.73+(r+d)*cos(a), z))
        end.solid('Joint', 'glassclip', seam, [(0, 1, 2, 3), (4, 5, 6, 7),
                  (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], .001)
    shell('Gasket', 'belt', (.803, .77, .966), (.789, .753, .991), .004)
    shell('Lip', 'wine', (.799, .769, .984), (.757, .723, 1.083), .009)
    shell('Access lid', 'hatch', (.694, .66, 1.079), (.694, .66, 1.098), .008)


def seat_divider(parent, y):
    """Carry three light strips over the spine and down between the seats."""
    s = Section(parent, 'Light bridge')
    path = [(-.883, .012, -1, 0), (-.883, .415, -1, 0)]
    for a in range(11):
        t = a*pi/20
        path.append((-.524-.158*cos(t), .774+.158*sin(t), -cos(t), sin(t)))
    path += [(-x, z, -nx, nz) for x, z, nx, nz in reversed(path)]

    def sweep(name, mat, centre, width, low, high):
        verts = [(x+nx*d, centre+dy*width/2, z+nz*d)
                 for x, z, nx, nz in path for d, dy in ((low,-1),(low,1),(high,1),(high,-1))]
        n = len(verts)
        faces = [(0, 1, 2, 3), (n-4, n-3, n-2, n-1)]
        for i in range(0, n-4, 4):
            for j in range(4):
                a, b = i+j, i+(j+1)%4
                faces.append((a, b, b+4, a+4))
        mesh = s.solid(name, mat, verts, faces, .003).data
        if mat == 'guide':
            for loop_uv in mesh.loops:
                i, corner = divmod(loop_uv.vertex_index, 4)
                uv = (.04+.92*i/(len(path)-1), .04 if corner in (0, 3) else .96)
                mesh.uv_layers.active.data[loop_uv.index].uv = uv

    sweep('Carrier', 'glassclip', y, .336, -.088, .001)
    for i in (-1, 0, 1):
        sweep('Lamp', 'guide', y+i*.108, .099, -.004, .019)
    for side in (-1, 1):
        # Two transverse joints in each three-lamp divider. Seat the upper
        # joint in the inclined face, following the slope of the carrier.
        for i, z in enumerate((.137, .585)):
            x0, z0, _, _ = path[i]
            x1, z1, _, _ = path[i+1]
            x = .019 - x0 - (x1-x0)*(z-z0)/(z1-z0)
            rake = atan2(x0-x1, z1-z0)
            joint = Section(s.parts, 'Lamp joint', (side*x, y, z))
            joint.frame @= Matrix.Rotation(side*rake, 4, 'Y')
            joint.box('Retainer', 'glassclip', 0, 0, 0, .012, .334, .018, .002)
            for dy in (-.054, .054):
                joint.box('Clip', 'glassclip', side*.003, dy, 0, .015, .018, .051, .003)
        s.box('Cap joint', 'alloy', side*.428, y, .948, .018, .337, .012, .002)


def crew_bank(parent):
    """Five outward seats on each side. Keep the low open silhouette."""
    b = Section(parent, 'Crew bank').box
    b('Deck channel', 'iron', 0, 0, .046, 1.29, 4.338, .092, .012)
    b('Bearer', 'belt', 0, 0, .436, 1.24, 4.337, .826, .019)
    pitch = .935
    for i in range(-2, 3):
        y = i*pitch
        b('Seat rail', 'rim', 0, y, .882, 1.164, .591, .094, .009)
        b('Cover', 'crown', 0, y, .927, 1.137, .579, .021, .005, artwork=True)
        for side in (-1, 1):
            jump_seat(parent, side, y)
        if i < 2:
            seat_divider(parent, y+pitch/2)
    for side in (-1, 1):
        bench_end(parent, side)
        b('Socket block', 'belt', 0, side*2.782, 1.119, .218, .61, .06, .013)
        # Three feeds land in the narrow centre seam between overhead
        # instruments. The fourth meets the lower beam on the pod side.
        for i, distance in enumerate((2.585, 2.98)):
            y = side*distance
            top = 3.314 if i and side < 0 else 3.825
            post = Section(parent, 'Riser', (0, y, 0), 90)
            post.knob('Feed', 'frame', 0, 1.135, 0, .04, top-1.135, 24)
            post.knob('Sleeve', 'alloy', 0, 1.144, 0, .057, 1.16, 24)
            for z, h, r in ((1.14, .086, .073), (1.687, .022, .061),
                            (2.284, .041, .061), (top-.064, .068, .068)):
                post.knob('Ferrule', 'iron', 0, z, 0, r, h, 24)


def locker_face(s, mid):
    """Fold the four shallow flutes into one sheet to avoid false shadows."""
    path = [(x+1.105, z) for x, z in LEG[5:-1]]
    levels = (.611, .737, .863, .989)

    def face_x(z):
        for (a, lo), (b, hi) in zip(path, path[1:]):
            if z <= hi:
                return a+(z-lo)*(b-a)/(hi-lo)-.024
        raise ValueError(z)

    rows = sorted([z for _, z in path] + [z+d for z in levels for d in (-.016, -.007, .007, .016)])
    columns = (-.396, -.17, -.16, .16, .17, .396)
    n = len(columns)
    points = []
    for z in rows:
        groove = any(abs(z-h) < .01 for h in levels)
        for y in columns:
            depth = .009 if groove and abs(y) <= .16 else 0
            points.append((face_x(z)+depth, mid+y, z))
    faces = [(i, i+1, i+n+1, i+n) for i in range(len(points)-n) if (i+1)%n]
    # Return the edges to the backing. The door shares its rake with the hull.
    for i, z in enumerate(rows):
        a, b = i*n, len(points)
        points.extend((face_x(z)+.037, mid+y, z) for y in (columns[0], columns[-1]))
        if i:
            faces.extend(((b-2, b, a, a-n), (b-1, a-1, a+n-1, b+1), (b-2, b-1, b+1, b)))
        if i in (0, len(rows)-1):
            faces.append((*range(a, a+n), b+1, b))
    s.solid('Overhead door', 'pearl', points, faces, 0)
    strip(s, 'Latch', 'iron', [(face_x(z), z) for z in (1.214, 1.246)],
          mid-.094, mid+.094, -.008, .008, .003)


def power_liner(parent, *, glazed=False, deep=False):
    """Lower storage, pipe chase and glazing share one surveyed module."""
    s = Section(parent, 'Power room bay')
    inset = 0 if deep else .85
    reach = 6.075-inset
    upper = Section(parent, 'Upper return', (-inset, 0, 0))
    # The lower lockers stay back below the projecting pipe chase.
    lower = [(x+1.123, z) for x, z in LEG[:4]]
    strip(s, 'Back', 'belt', lower, -PANEL, PANEL, .011, .14)
    s.box('Step', 'frame', 4.727, 0, -1.194, 1.134, PANEL*2, .18, .006)
    if deep:
        s.box('Landing', 'plate', 4.739, 0, -1.105, 1.104, PANEL*2-.022, .014, .003)
        for x in (4.235, 4.409, 4.581):
            s.box('Grip', 'frame', x, 0, -1.097, .129, PANEL*2-.025, .009, .003)
    else:
        s.box('Grate', 'grate', 4.739, 0, -1.104, 1.104, PANEL*2-.022, .014, .003)
    s.box('Edge', 'alloy', 4.17, 0, -1.11, .036, 2*PANEL, .027, .004)
    s.box('Overhang', 'belt', (6.17+reach)/2, 0, -.16, 6.19-reach, 3.4, .084, .004)
    s.box('Pipe bed', 'seal', reach+.105, 0, .171, .211, PANEL*2, .618, .005)
    s.box('Header', 'iron', reach+.05, 0, .49, .17, PANEL*2, .042, .004)
    for side in (-1, 1):
        y = side*PANEL/2
        s.box('Access strip', 'frame', reach-.029, y, -.052, .09, 1.69, .289, .006)
        for z in (-.114, .004):
            s.box('Pressed reveal', 'oxide', reach-.075, y, z, .012, 1.574, .09, .004)
            s.box('Insert', 'enamel', reach-.080, y, z, .007, 1.538, .066, .002)
        if glazed:
            porthole(upper, y, surround='pearl')
        else:
            strip(upper, 'Liner', 'liner', [(x+1.105, z) for x, z in LEG[5:]],
                  y-.85, y+.85, 0, .108, .003, mapped=True)
        strip(s, 'Locker bed', 'frame' if not deep else 'belt', lower,
              y-.85, y+.85, -.025, .052, .005)
        for j in (-1, 1):
            mid = y+j*.425
            strip(s, 'Door', 'locker', lower, mid-.366, mid+.366, -.044, -.012,
                  .006, mapped=True)
            if not glazed:
                locker_face(upper, mid)
    for i in range(6):
        z = .142+i*.06
        s.knob('Line', 'alloy' if i in (1, 4) else 'belt', reach-.027, -PANEL, z, .023, 3.4, 16)
        for y in (-1.21, .28, 1.08):
            s.knob('Union', 'rim', reach-.027, y+(i%3)*.068, z, .028, .048, 16)
    for y in (-1.65, -.85, 0, .85, 1.65):
        s.box('Retainer', 'iron', reach-.054, y, .297, .018, .031, .358, .003)


def pod_frame(parent):
    """Wide service chase across the port belt, capped at deck and crown."""
    s = Section(parent, 'Rescue riser')
    for top in (False, True):
        skin(s, 'Pipe bed', 'belt', 0, .803, top, 0, 1, .024, .066)
        for side in (-1, 1):
            skin(s, 'Lip', 'wine', side*.373, .044, top, .09, 1, .083, .067)
            skin(s, 'Wear edge', 'alloy', side*.343, .023, top, .09, 1, .084, .062)
        for i in range(-4, 5):
            radius = .029 if i%3 else .036
            x = i*.072
            skin(s, 'Line', 'pipe' if i%2 else 'alloy', x, 2*radius,
                 top, .095, 1, .094, .084, .024)
            t = .32+(i%3)*.048
            skin(s, 'Union', 'iron', x, 2*radius+.006, top, t, t+.043, .099, .072, .007)
        for t in (.127, .639, .927):
            skin(s, 'Keeper', 'iron', 0, .708, top, t, t+.019, .111, .03)
        skin(s, 'Threshold', 'frame', 0, .824, top, 0, .099, .037, .081)
    s.box('Saddle', 'belt', 0, -4.801, .184, .811, .201, .747, .009)
    for i in range(-4, 5):
        s.box('Riser', 'pipe' if i%2 else 'alloy', i*.072, -4.673, .184,
              .063, .067, .696, .028)
    for z in (-.137, .507):
        s.box('Ferrule', 'iron', 0, -4.737, z, .82, .248, .078, .011)


def pod_liner(parent):
    """The four transverse lights sit between the red ceiling recesses."""
    s = Section(parent, 'Boarding canopy')
    b = s.box
    span = 3.466
    b('Roof', 'belt', .534, 0, 3.251, 6.372, span, .135, .005)
    b('Port return', 'pearl', -2.571, 0, 3.076, .31, span, .248, .007)
    b('Side rail', 'alloy', -2.426, 0, 3.031, .071, span, .169, .006)
    b('Canopy', 'canopy', -.743, 0, 3.164, 3.39, span-.012, .085, .008)
    # A broad perforated heat shield over each pair of boarding uprights.
    b('Casing', 'pearl', 2.316, 0, 3.143, 2.73, span, .217, .006)
    b('Rail', 'iron', .981, 0, 3.054, .119, span, .197, .006)
    b('Frame', 'iron', 2.337, 0, 3.017, 2.536, 2.515, .111, .012)
    b('Intake', 'grate', 2.524, 0, 2.987, 2.066, 2.433, .084, .009)
    for side in (-1, 1):
        b('Keeper', 'alloy', 2.515, side*1.213, 2.946, 2.063, .03, .042, .004)
        for x in (1.587, 2.552, 3.468):
            b('Pin', 'belt', x, side*1.213, 2.922, .033, .028, .013, .003)
    keys = Section(parent, 'Ceiling registers', (1.278, 0, 2.958))
    keys.frame @= Matrix.Rotation(pi/2, 4, 'Z') @ Matrix.Rotation(-pi/2, 4, 'X')
    for i in (-1, 0, 1):
        instrument(keys, .799*i, 0, 0, .783)
    for sign in (-1, 1):
        b('Trim', 'oxide', -.71, sign*1.184, 3.114, 3.287, .043, .042, .004)
        for x in (-2.182, .72):
            b('Catch', 'iron', x, sign*1.049, 3.114, .105, .041, .022, .003)


def pod_light(parent):
    s = Section(parent, 'Rescue lamp', (-.884, 0, 2.975), -90)
    b = s.box
    b('Spar', 'pearl', 0, -.108, 0, 3.681, .252, .942, .009)
    b('Reveal', 'iron', 0, .012, 0, 3.37, .057, .697, .017)
    b('Seat', 'rim', 0, .04, 0, 3.324, .033, .661, .008)
    for side in (-1, 1):
        b('Fluted lens', 'guide', side*.816, .054, 0, 1.615, .028, .596, .008, artwork=True)
        b('Strap', 'pearl', side*.817, .069, 0, .019, .012, .599, .002)
        for z in (-.353, .353):
            s.bolt(side*1.726, .02, z)


def pod_floor(parent):
    """One two-by-two LHR_flr01 pressing per 4.316 m hull bay."""
    s = Section(parent, 'Aisle')
    b = s.box
    width = 4.316
    sheet = b('Deck', 'passdeck', -.884, 0, -.028, 4.304, width, .056, 0)
    for loop in sheet.data.loops:
        x, y, _ = sheet.data.vertices[loop.vertex_index].co
        sheet.data.uv_layers.active.data[loop.index].uv = (.25+x/4.304, y/width)
    b('Belt', 'frame', 1.31, 0, -.032, .086, width, .064, .001)
    b('Edge', 'rim', 1.36, 0, -.025, .018, width, .05, .001)
    b('Apron', 'pearl', 1.499, 0, -.033, .26, width, .066, .002)


def pod_ramp(parent):
    """Leave the swept landing clear between the two columns of lights."""
    s = Section(parent, 'Ramp')
    b = s.box
    b('Bed', 'iron', 1.461, 0, -.066, 2.928, 3.466, .105, .003)
    b('Gangway', 'deck', 1.461, 0, -.024, 2.923, 2.412, .048, .002)
    for side in (-1, 1):
        b('Flange', 'pearl', 1.461, side*1.459, -.029, 2.926, .548, .059, .003)
        b('Rail', 'rim', 1.464, side*1.189, 0, 2.917, .034, .009, .002)
        plate = Section(parent, 'Grip')
        plate.frame @= Matrix.Rotation(pi/2, 4, 'X')
        for name, mat, w, h, z in (('Seat', 'seal', .75, 1.083, .005),
                                    ('Pad', 'loadmat', .712, 1.047, .011)):
            plate.profile(name, mat, outline(w, h, .047, .85, side*.586), -.003, z, .003)
    for i in range(3):
        b('Tread', 'footing', .112+.13*i, 0, .001, .092, 2.321, .012, .003)
    b('Threshold', 'iron', 2.236, 0, 0, .236, 2.322, .009, .003)
    for side in (-1, 1):
        b('Footlight', 'guide', 2.231, side*.537, .006, .132, 1.052, .01, .003)
    b('Drain', 'belt', 2.643, 0, .003, .53, 2.329, .014, .002)
    for i in range(3):
        b('Perforated plate', 'footing', 2.47+i*.171, 0, .012, .158, 2.301, .014, .003)


def pod_end(parent):
    """Level walkable strip at either end of the tray."""
    b = Section(parent, 'Terminal landing').box
    b('Landing', 'passdeck', 1.455, 0, -.041, 2.91, 2.924, .082)
    for side in (-1, 1):
        b('Return', 'iron', 1.455+side*1.415, 0, -.265, .08, 2.924, .39)


def pod_cap(parent):
    s = Section(parent, 'Gallery end ceiling')
    s.box('Closure', 'locker', 0, 0, 3.101, 1, 6.4, .264, .004)
    for y in (-.451, 2.956):
        s.box('Rail', 'alloy', 0, y, 2.967, 1, .062, .038, .004)



def check_terminal(path):
    """Reserve the live object55/56 openings in the 35 degree instrument plane."""
    s, c = np.sin(np.deg2rad(35)), np.cos(np.deg2rad(35))
    local = np.array([[-1, 0, 0], [0, -c, s], [0, s, c]])
    # Measured glass extents relative to the main blue screen. Keep even
    # the back of the replacement casting at least 1 mm behind the glass.
    openings = [('screen', -.1886, .1887, -.095, .094),
                ('status strip', -.195, .1965, -.228, -.153)]
    with np.load(path) as parts:
        for material, triangles in parts.items():
            p = (triangles[:, :, :3] - [-.0665, .156, 1.221]) @ local
            low, high = p.min(axis=1), p.max(axis=1)
            for name, left, right, bottom, top in openings:
                if np.any((high[:, 1] > -.001) & (high[:, 0] > left) & (low[:, 0] < right)
                          & (high[:, 2] > bottom) & (low[:, 2] < top)):
                    raise ValueError(f'{path.name} {material} covers the computer {name}')


ASSEMBLIES = [
    ('StoresTable', lambda p: transfer_island(p, checking=False)),
    ('StoresEntry', lambda p: endwall(p, stores=True)),
    ('StoresEndRib', lambda p: transverse(p, flat=True)),
    ('StoresWindows', lambda p: wall(p, glazed=True)),
    ('StoresTerminal', lambda p: wall(p, glazed=True, blank=True)),
    ('CrewBank', crew_bank),
    ('PowerCove', lambda p: canopy(p, inset=.85)),
    ('PowerLiner', power_liner),
    ('PowerGlass', lambda p: power_liner(p, glazed=True)),
    ('PowerDeep', lambda p: power_liner(p, deep=True)),
    ('PowerEndGlass', lambda p: power_liner(p, deep=True, glazed=True)),
    ('WatchGlass', lambda p: bank(p, glazing=True, rail=True)),
    ('FreightBank', lambda p: bank(p, rail=True)),
    ('PodLiner', pod_liner),
    ('PodFrame', pod_frame),
    ('PodPort', lambda p: deep_bay(p, pod=True)),
    ('PodStationAft', lambda p: deep_bay(p, pod=True, feed_bay=0)),
    ('PodStationFore', lambda p: deep_bay(p, pod=True, feed_bay=3)),
    ('PodFeeder', feeder),
    ('PodForeReturn', lambda p: end_liner(p, forward=True)),
    ('TerminalBase', terminal_base),
    ('TerminalEnd', lambda p: endwall(p, terminal=True)),
    ('PodRamp', pod_ramp),
    ('PodCoupling', socket),
    ('PodDocked', lambda p: socket(p, docked=True)),
    ('PodWeb', divider),
    ('PodAftReturn', lambda p: end_liner(p, forward=False)),
    ('PodBack', gallery_end),
    ('PodLight', pod_light),
    ('PodFloor', pod_floor),
    ('PodCap', pod_cap),
    ('PodWing', wing),
    ('PodReadout', lambda p: wing(p, lit=True)),
    ('PodRelease', dispatch),
    ('PodEnd', pod_end),
    ('PodSeal', lambda p: passage_bulkhead(p, low_ceiling=True)),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Escape.blend', ASSEMBLIES + [('EscapeTerminal', terminal)])
    elif args[1:] != ['--export-only']:
        raise ValueError('Supply a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.125)
    check_liners(dest, ('PodPort', 'PodStationAft', 'PodStationFore'), deep=True)
    for group in bpy.data.collections['EscapeTerminal'].children:
        path = dest / (group.name + '.npz')
        export(path, group.name)
        check_terminal(path)
