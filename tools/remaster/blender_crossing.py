"""Republic junction ceilings, deck pressings and captive drum seat."""

import sys
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_freight import flange
from blender_headwall import Section
from blender_junction_hull import EDGE, STEPS, swept_gallery
from blender_openings import sweep
from blender_passage import DECK, HALF, outline, tube
from blender_passage_liner import (
    ARC_STEPS,
    CURB,
    DECK_EDGE,
    DIE_SCALE,
    DRAIN_AXIS,
    GALLERY,
    WELL,
    check_pipe_joins,
    drain_strips,
    fan_skin,
    pipe_run,
    roll,
    well,
)
from blender_republic import library
from runs import ACROSS, ALONG, PITCH, SPUR_END, SPUR_START, THROAT_HALF, TURN_RADIUS

# The viewport and bend meet this room 4.975 m from its axis. The trunk
# continues to the uphill gallery 4.99 m from the same crossing.
BAY_END = 3.70
RIM = .14


def quadrant(s, *, through=False):
    """Meet the narrower corridor light channels at the four boundaries."""
    def point(t, d, z):
        a = t*pi/2
        if through:
            # Match the narrow tray at both tangents and the stock crown
            # halfway around. Spread the offset over the whole arc so the
            # bend stays convex, with no vertical ramp at either splice.
            d -= .206*cos(2*a)**2
            z -= .058
        else:
            # The four-way crossing widens into its central service bays.
            k = max(0., 1 - 5*min(t, 1-t))
            k = k*k*(3-2*k)
            d -= .206*k
            z -= .058*k
        return (ACROSS-(ACROSS-d)*cos(a), ALONG-(ALONG-d)*sin(a), z)

    # CrossHull supplies the raised return and the lip under this sweep.
    swept_gallery(s, point, soffit=False, through=through)
    # In the original, the triangular pockets beside the square are service
    # lines parallel to the trunk. Cut each tube back to the curved runner.
    arc = [point(i/STEPS, 1.19, 0) for i in range(STEPS+1)]
    xs, ys, _ = zip(*arc)
    for i, (x, r) in enumerate(((1.234,.048), (1.36,.062), (1.545,.097),
                                (1.71,.047), (1.814,.034), (1.942,.067),
                                (2.13,.099), (2.31,.058), (2.44,.049),
                                (2.585,.078), (2.758,.061), (2.89,.044))):
        z = 1.996+r
        pts = []
        for end in (False, True):
            for j in range(16):
                u = x+r*cos(j*pi/8)
                v = np.interp(u, xs, ys)
                pts.append((u, v if end else EDGE-.02, z+r*sin(j*pi/8)))
        faces = [(j, (j+1)%16, (j+1)%16+16, j+16) for j in range(16)]
        faces += [tuple(range(16)), tuple(range(16,32))]
        obj = s.solid('Branch line', 'mainpipe' if r >= .075 else 'pipe', pts, faces, 0)
        for face in obj.data.polygons:
            if len(face.vertices) == 4:
                face.use_smooth = True
        if i in (2, 5, 6):
            y = 1.56 if i == 5 else 1.82
            tube(s, 'Ferrule', 'alloy', [(x, y-.025, z), (x, y+.025, z)], r+.006, 16)


def arm(s, length, *, straight=0):
    """A framed well with its conduits running towards the central cover."""
    mid = (EDGE+BAY_END)/2
    span = BAY_END-EDGE
    # The uninterrupted gallery has a narrower flange than a swept return.
    shift = -straight*(EDGE-COVER)/2
    for sign in (-1, 1):
        s.box('Header', 'locker', mid+sign*(span-RIM)/2, shift, 2.058,
              RIM, 2*(EDGE-abs(shift)), .35, .005)
        s.box('Cheek', 'locker', mid, sign*(COVER-.064 if sign == straight else 1.106), 2.058,
              span-2*RIM, .128, .35, .005)
        if sign == straight:
            continue
        # Close the two cable trays at their change of section. The narrow
        # joint sits between the diffusers and the outside hull return.
        s.box('Cable socket', 'iron', length-.048, sign*1.845, 2.05,
              .096, 1.196, .42, .008)
        s.box('Rail shoe', 'alloy', length-.023, sign*1.109, 1.943,
              .046, .315, .198, .004)
    s.box('End cover', 'canopy', (BAY_END+length)/2, 0, 1.998,
          length-BAY_END-.01, 1.898, .167, .008)
    # The surveyed ramp starts 3.5 mm beyond the shell. Back each joint
    # with a recessed seal, above the conduits and clear of the lens faces.
    s.box('Expansion seal', 'seal', length, 0, 2.235, .066, 5.39, .058, .003)
    s.frame @= Matrix.Translation((mid, shift, 0)) @ Matrix.Diagonal(
        ((span-2*RIM+.012)/1.58, (1.042-abs(shift))/1.042, 1, 1))
    well(s)


def cross_ceiling(parent, *, branch=False):
    s = Section(parent, 'Crossing')
    end = 2.695 if branch else ACROSS
    right = COVER if branch else EDGE
    s.box('Pressure shell', 'seal', (end-ACROSS)/2, 0, 2.304, ACROSS+end, 2*ALONG, .145)
    s.box('Centre cover', 'canopy', (right-EDGE)/2, 0, 1.986, EDGE+right-.012, 2*EDGE-.012, .17, .009)
    if branch:
        for side in (-1, 1):
            run = Section(parent, 'Through gallery', (0, side*ALONG/2, 0))
            run.frame @= Matrix.Rotation(pi/2, 4, 'Z') @ Matrix.Diagonal((ALONG/PITCH, 1, 1, 1))
            gallery_run(parent, run, -1, divided=True)
    for i in range(1 if branch else 0, 4):
        run = Section(parent, 'Service bay')
        run.frame = Matrix.Rotation(i*pi/2, 4, 'Z')
        arm(run, ALONG if i%2 else ACROSS, straight=i-2 if branch else 0)
        if branch and i < 2:
            continue
        bend = Section(parent, 'Light return')
        bend.frame = Matrix.Diagonal((1 if i < 2 else -1, (-1)**i, 1, 1))
        quadrant(bend, through=branch)


def check_duel_bends(glass):
    """Both legs can meet the straight lights even when the middle bows."""
    radii = np.array([ACROSS, ALONG])
    for side in (-1, 1):
        arc = glass[(glass[:, 0] < 0) & (glass[:, 1]*side > 0)]
        centre = (radii-np.abs(arc[:, :2]))/(radii-TRACK)
        # Check the level and both edges of the exported 179 mm lenses.
        # Allow for the bevel and the 15 mm difference between the axes.
        angles = np.arctan2(centre[:, 1], centre[:, 0])
        offset = (np.linalg.norm(centre, axis=1)-1)*(radii.mean()-TRACK)
        offset += .206*np.sin(2*angles)**2
        if not len(arc) or np.any(abs(arc[:, 2]-LENS_Z) > .018) or np.any(abs(offset) > .091):
            raise ValueError(f'Duel light left its level track at {side=}')
        for station in np.linspace(0, pi/2, 29):
            edges = offset[abs(angles-station) < .031]
            if not len(edges) or edges.min() > -.086 or edges.max() < .086:
                raise ValueError(f'Duel light narrowing or missing at {side=}, {station=}')


def check_ceiling(path, *, branch=False):
    """Check all eight light ends and both sockets of each conduit bay."""
    with np.load(path) as data:
        glass = data['rs_white'][:, :, :3].reshape(-1, 3)
        if branch:
            check_duel_bends(glass)
        pipes = np.concatenate([data[k][:, :, :3].reshape(-1, 3)
                                for k in ('rs_mainpipe', 'rs_pipe')])
        for axis, length in enumerate((ACROSS, ALONG)):
            for sign in (-1, 1):
                if branch and axis == 0 and sign > 0:
                    continue
                # Compare the actual diffuser centre with PassageCanopy, allowing
                # the same dark joint as the straight lens separators.
                near = glass[glass[:, axis]*sign > length-.03]
                for side in (-1, 1):
                    end = near[near[:, 1-axis]*side > 0]
                    yz = end[:, [1-axis, 2]]
                    if not len(yz) or not np.allclose(
                        (yz.max(0)+yz.min(0))/2, [side*1.112, 1.886], atol=.003
                    ):
                        raise ValueError(f'Misaligned diffuser at {axis=}, {sign=}, {side=}')
                for station in (EDGE+RIM-.006, BAY_END-RIM+.006):
                    ends = pipes[np.abs(pipes[:, axis]-sign*station)<.001]
                    for offset, _, _ in WELL:
                        lateral = sign * (-1 if axis else 1) * offset
                        if branch and axis:
                            inset = (EDGE-COVER)/2
                            lateral = lateral*(1-inset/1.042)-inset
                        if not np.any(np.isclose(ends[:, 1-axis], lateral, atol=.001)
                                      & np.isclose(ends[:, 2], 1.965, atol=.001)):
                            raise ValueError(f'Missing pipe at {axis=}, {sign=}, {station=}, {offset=}')


# Match the section of the crossing at the tangent, where the corner rails
# narrow and drop to meet the lower ceiling in the adjoining passages.
TRACK = 1.112
LENS_Z = 1.886
COVER = .949


def gallery_run(parent, s, sign, *, divided=False, failed=False):
    def rail(label, slot, y, z, w, h, edge=.004, *, side=sign):
        s.box(label, slot, 0, side*y, z, PITCH, w, h, edge)

    rail('Runner', 'iron', .985, 2.008, .079, .328)
    rail('Light recess', 'iron', TRACK, 1.959, .228, .133)
    rail('Outer trim', 'alloy', 1.244, 1.98, .049, .247)
    rail('Tray return', 'iron', 2.099, 2.067, .10, .355)
    rail('Hull flange', 'pearl', 2.419, 1.955, .557, .595, .012)
    rail('Rolled edge', 'locker', 2.421, 1.662, .563, .05)
    for i in range(4):
        x = (i-1.5)*PITCH/4
        s.box('Diffuser', 'band' if failed else 'white', x, sign*TRACK, LENS_Z,
              PITCH/4-.035, .179, .035, .005)
    if divided:
        # Half dividers at each end meet the next straight lens or shoe.
        for i in range(5):
            w = .016 if i in (0, 4) else .032
            x = (i-2)*PITCH/4
            if i in (0, 4):
                x += (1 if i == 0 else -1)*w/2
            s.box('Lens divider', 'alloy', x, sign*TRACK, LENS_Z-.006,
                  w, .182, .029, .001)
    for x in (-1.73, 1.73):
        s.box('Strap', 'iron', x, sign*1.658, 1.935, .078, .811, .053, .005)
    lines = Section(parent, 'Service lines', (0, -sign*.206, -.058))
    lines.frame = s.frame @ lines.frame
    pipe_run(lines, GALLERY, side=sign)


def canopy(parent, *, turn=False, divided=False, failed_side=None):
    """A continuous service tray with removable covers between pipe wells."""
    s = Section(parent, 'Approach ceiling')
    s.box('Pressure shell', 'seal', 0, 0, 2.304, PITCH, 5.39, .145)
    for sign in (-1, 1):
        gallery_run(parent, s, sign, divided=divided, failed=sign == failed_side)

    if turn:
        # The stock turn carries the burgundy skin right around the bend.
        s.box('Curved cover', 'canopy', 0, 0, 1.998, PITCH-.009, 2*COVER, .167, .006)
        return

    span = HALF
    for sign in (-1, 1):
        s.box('Cover', 'canopy', sign*(PITCH+span)/4, 0, 1.998,
              (PITCH-span)/2-.009, 2*COVER, .167, .006)
        s.box('Header', 'locker', sign*(span-RIM)/2, 0, 2.058,
              RIM, 2*COVER, .35, .005)
        s.box('Cheek', 'locker', 0, sign*(COVER-.06), 2.058,
              span-2*RIM, .12, .35, .005)
    s.frame @= Matrix.Diagonal(((span-2*RIM+.012)/1.58, (COVER-.12)/1.042, 1, 1))
    well(s)


def check_approaches(dest):
    """Keep the light, pipe and cover profiles continuous at both ends."""
    for name in ('PassageCanopy', 'PassageCanopyTurn', 'PassageCanopySplit'):
        path = dest / (name+'.npz')
        check_pipe_joins(path)
        with np.load(path) as data:
            glass = data['rs_white'][:, :, :3].reshape(-1, 3)
            for sign in (-1, 1):
                end = glass[glass[:, 0]*sign > HALF-.03]
                for side in (-1, 1):
                    yz = end[end[:, 1]*side > 0, 1:]
                    if not len(yz) or not np.allclose(
                        (yz.max(0)+yz.min(0))/2, [side*TRACK, LENS_Z], atol=.003
                    ):
                        raise ValueError(f'Misaligned light at {name} {sign=} {side=}')
            cover = data['rs_canopy'][:, :, :3].reshape(-1, 3)
            if not np.allclose(cover.max(0), [HALF-.0045, COVER, 2.0815], atol=.001):
                raise ValueError(f'Incomplete end cover in {name}')


# At the starboard junction the stock walkable shoulder reaches farther
# under each return. Carry the same offset through the toe, grate and deck.
TEE_SETBACK = .22


def cross_hull(parent, *, branch=False, struck=False, setback=0.):
    """Sweep each waist continuously between approach rails at the four noses."""
    for sx in ((-1,) if branch else (-1, 1)):
        for sy in (-1, 1):
            s = Section(parent, 'Crossing return')
            s.frame = Matrix.Diagonal((sx, sy, 1, 1))
            corner_skin(s, struck=struck and sy > 0, setback=setback)


def corner_skin(s, *, struck=False, setback=0.):
    # Use the same quarter ellipse as the ceiling. The pressure skin gets
    # very tight at the waist, so stop the backing before the centre of
    # curvature. Keep the toe above the drain in CrossDeck.
    def point(a, d, z):
        if setback and z < -.145:
            weight = min(1., (z+.145)/(CURB+.145))
            d += setback * weight**2 * sin(2*a)**2
        if struck and DECK < z < -.145:
            # The scripted blast starts 18 cm above the deck. Lower the
            # apron and flatten the foot of this sweep together, easing
            # back to the standard pressing at both tangent joints.
            weight = (z-DECK)/(CURB-DECK) if z < CURB else ((z+.145)/(CURB+.145))**2
            z -= .145 * weight * sin(2*a)**2
        return ACROSS-(ACROSS-d)*cos(a), ALONG-(ALONG-d)*sin(a), z

    def rail(label, mat, d, z, width, height):
        section = [(d+i*width/2, z+j*height/2) for i, j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        # Smooth around the bend only. Beveling each station leaves a row
        # of alternating shadows on the flange above the enamel.
        steps = ARC_STEPS//2 if d > 4.8 else ARC_STEPS
        rows = [[point(i*pi/(2*steps), u, v) for u, v in section] for i in range(steps+1)]
        obj = sweep(s, label, mat, rows, 0, lens=mat == 'guide')
        for face in obj.data.polygons:
            face.use_smooth = True
        for edge in obj.data.edges:
            i, j = edge.vertices
            end_cap = i//4 == j//4 and i//4 in (0, steps)
            edge.use_edge_sharp = end_cap or i%4 == j%4

    rail('Apron', 'claret', 2.654, (DECK+CURB)/2, .135, CURB-DECK)
    rail('Carrier', 'oxide', 4.946, .178, .054, .725)
    rail('Belt', 'claret', 4.904, .015, .091, .328)
    rail('Light well', 'iron', 4.924, .326, .084, .275)
    rail('Wraparound diffuser', 'guide', 4.876, .323, .037, .207)
    for z in (-.143, .184, .474):
        rail('Lip', 'iron', 4.897, z, .118, .033)
    rail('Hull flange', 'pearl', 2.419, 1.96975, .557, .5655)
    rail('Rolled edge', 'locker', 2.421, 1.662, .563, .05)

    for top in (True, False):
        strike = (2 if top else 1, 'volley') if struck else None
        fan_skin(s, lambda u, d, z: point(u*pi/2, d, z), top, collar=True, strike=strike)

        # Tuck a return behind the panel seams, including the start of
        # the surveyed ramp 3.5 mm beyond the crossing.
        for at in (0, pi/2):
            rows = []
            for i in range(25):
                row = []
                for depth, lap in ((-.004,-.022),(-.004,.022),(-.011,.022),(-.011,-.022)):
                    d, z = roll(top, i/24, depth)
                    x, y, z = point(at, -d, z)
                    row.append((x+lap*sin(at), y-lap*cos(at), z))
                rows.append(row)
            sweep(s, 'Rebate', 'iron', rows, 0)


def check_hull(path, *, branch=False):
    """Check the actual exported corners against the straight wall profile."""
    with np.load(path) as data:
        shell = data['rs_liner'][:, :, :3].reshape(-1, 3)
        glass = data['rs_guide'][:, :, :3].reshape(-1, 3)
    for axis, length in enumerate((ACROSS, ALONG)):
        for sign in (-1, 1):
            for side in (-1, 1):
                if branch and (sign if axis == 0 else side) > 0:
                    continue
                def section(points, axis=axis, length=length, sign=sign, side=side):
                    at = np.abs(points[:, axis]-sign*length) < .0001
                    face = points[at & (points[:, 1-axis]*side > 0)]
                    return face[:, [1-axis, 2]] * [side, 1]

                end = section(shell)
                for top in (False, True):
                    for t in (0., .5, 1.):
                        d, z = roll(top, t)
                        if not np.any(np.all(np.abs(end-[-d, z]) < .0001, axis=1)):
                            raise ValueError(f'Missing wall return at {axis=} {sign=} {side=}')
                lens = section(glass)
                if not len(lens) or not np.allclose(lens.mean(0), [4.876, .323], atol=.001):
                    raise ValueError(f'Broken light belt at {axis=} {sign=} {side=}')


def curved_strainers(s, point, radius):
    """Count whole drain pairs along the slot centre, independently on each bank."""
    count = round(radius * pi / 2 / (PITCH / 9))
    for name, slot, a, b, top, d, width, edge in drain_strips(count, reinforced=True):
        steps = max(1, round((b-a)*ARC_STEPS))
        rows = []
        for i in range(steps+1):
            t = a + (b-a)*i/steps
            rows.append([(*point(t, d+side*width/2), DECK+top+z)
                         for side, z in ((-1, 0), (1, 0), (1, -.036), (-1, -.036))])
        sweep(s, name, slot, rows, edge)


def pressing(s, rows):
    """Grid the walking face for the light bake, keeping a single continuous die."""
    n = len(rows[0])
    vertices, uv, faces = [], [], []
    for row in rows:
        for j, (x, y, u, v) in enumerate(row):
            i = len(vertices)
            if i >= n and j:
                faces.append((i-n-1, i-1, i, i-n))
            vertices.append((x, y, DECK))
            uv.append((u, v))
    # Close the perimeter below the recessed grilles. Keep the underside
    # unsampled so the bake spends its budget on the visible face.
    end = len(vertices)
    rim = [*range(0, end-n, n), *range(end-n, end-1), *range(end-1, n-1, -n), *range(n-1, 0, -1)]
    for j, k in enumerate(rim):
        x, y, _ = vertices[k]
        vertices.append((x, y, DECK-.044))
        uv.append(uv[k])
        faces.append((rim[j-1], k, end+j, end+(j-1)%len(rim)))
    faces.append(tuple(range(end, len(vertices))))
    obj = s.solid('Pressed sheet', 'passdeck', vertices, faces, 0)
    for loop in obj.data.loops:
        obj.data.uv_layers.active.data[loop.index].uv = uv[loop.vertex_index]


def bend_deck(parent):
    """One quarter turn. Enter at the other end for the opposite hand."""
    s = Section(parent, 'Turning deck')

    def point(t, d):
        a = t*pi/2
        return (TURN_RADIUS-d)*sin(a), TURN_RADIUS-(TURN_RADIUS-d)*cos(a)

    rows = []
    for i in range(ARC_STEPS+1):
        t = i/ARC_STEPS
        rows.append([(*point(t, d), .25 + DIE_SCALE*d, -2*t)
                     for d in np.linspace(-DECK_EDGE, DECK_EDGE, 33)])
    pressing(s, rows)
    for side in (-1, 1):
        curved_strainers(s, lambda t, d, side=side: point(t, side*d), TURN_RADIUS-side*DRAIN_AXIS)


def straight_strainers(s, start, end, side, *, along_y=False):
    length = end-start
    count = round(9*length/PITCH)
    for name, slot, a, b, top, d, width, edge in drain_strips(count, reinforced=True):
        xy = (start+(a+b)*length/2, side*d)
        size = (length*(b-a), width)
        if along_y:
            xy, size = xy[::-1], size[::-1]
        s.box(name, slot, *xy, DECK+top-.018, *size, .036, edge)


def spur_deck(parent):
    """Run the south drain up to each jamb, leaving the lit apron clear."""
    s = Section(parent, 'Spur tread')
    length = SPUR_END-SPUR_START
    rows = [[(x, y, .25+DIE_SCALE*y, -3*x/length)
             for y in np.linspace(-DECK_EDGE, DECK_EDGE, 33)]
            for x in np.linspace(0, length, 81)]
    pressing(s, rows)
    straight_strainers(s, 0, length, 1)
    straight_strainers(s, 0, -THROAT_HALF-SPUR_START, -1)
    straight_strainers(s, THROAT_HALF-SPUR_START, length, -1)


def cross_deck(parent, *, branch=False, setback=0.):
    """Object243 carries the same stamping straight through all four islands."""
    s = Section(parent, 'Crossing deck')

    def point(t, d):
        a = t*pi/2
        d += setback * sin(2*a)**2
        return ACROSS-(ACROSS-d)*cos(a), ALONG-(ALONG-d)*sin(a)

    # Sample the exact same perimeter on the grilles and the enamel.
    half = [(x, ALONG) for x in np.linspace(0, DECK_EDGE, 17)[:-1]]
    half.extend(point(i/ARC_STEPS, DECK_EDGE) for i in range(ARC_STEPS+1))
    rows = []
    right = [(x, ALONG) for x in np.linspace(0, DECK_EDGE, 17)] if branch else half
    for x, height in [(-x, y) for x, y in half[:0:-1]] + right:
        rows.append([(x, y, .25 + DIE_SCALE*y, -x/ACROSS)
                     for y in np.linspace(-height, height, 65)])
    pressing(s, rows)
    for sx in ((-1,) if branch else (-1, 1)):
        for sy in (-1, 1):
            s.frame = Matrix.Diagonal((sx, sy, 1, 1))
            curved_strainers(s, point, (ACROSS+ALONG)/2-DRAIN_AXIS)

    # Support the change of direction from below. A lip above the sheet
    # occludes the last row of light samples across the entire approach.
    # The surveyed ramp starts 3.5 mm beyond the upper joint.
    s.frame = Matrix.Identity(4)
    if branch:
        straight_strainers(s, -ALONG, ALONG, 1, along_y=True)
    for side in (-1, 1):
        if not branch or side < 0:
            s.box('Side backing', 'seal', side*ACROSS, 0, DECK-.041, .09, 5.28, .026, 0)
        s.box('Expansion joint', 'iron', 0, side*ALONG, DECK-.012, 2*DECK_EDGE, .038, .021, .001)
        s.box('Backing', 'seal', 0, side*ALONG, DECK-.041, 5.28, .09, .026, 0)


def check_decks(dest):
    """Check the walking area, drain seats and profile at every approach."""
    r = TURN_RADIUS
    w = DECK_EDGE
    hub = 4*ACROSS*ALONG - pi*(ACROSS-w)*(ALONG-w)
    bend = pi*r*w  # Quarter annulus bounded by r-w and r+w.
    # Integrate the two extra strips along the eased quarter ellipses.
    tee = hub/2 + 2*w*ALONG + pi*TEE_SETBACK*((ACROSS+ALONG-2*w)/4 - 3*TEE_SETBACK/16)
    for name, expected, ends in (
        ('CrossDeck', hub, [(0, sx*ACROSS, 0) for sx in (-1, 1)] +
                           [(1, sy*ALONG, 0) for sy in (-1, 1)]),
        ('DuelDeck', hub/2 + 2*w*ALONG, [(0, -ACROSS, 0), (1, -ALONG, 0), (1, ALONG, 0)]),
        ('TeeDeck', tee, [(0, -ACROSS, 0), (1, -ALONG, 0), (1, ALONG, 0)]),
        ('DuelSpur', 2*w*(SPUR_END-SPUR_START), [(0, 0, 0), (0, SPUR_END-SPUR_START, 0)]),
        ('BendDeck', bend, [(0, 0, 0), (1, r, r)]),
    ):
        with np.load(dest / f'{name}.npz') as data:
            sheet = data['rs_passdeck']
            alloy = data['rs_alloy'].reshape(-1, 8)
        if name == 'DuelSpur':
            # Check the complete width of each strainer, not just its ends.
            south = alloy[alloy[:, 1] < 0, 0] + SPUR_START
            if np.any(abs(south) < THROAT_HALF-.001):
                raise ValueError('Drain crosses the damaged hatch apron')
            for side in (-1, 1):
                if not np.any(abs(south-side*THROAT_HALF) < .001):
                    raise ValueError('Drain stops short of the hatch jamb')
        if name == 'BendDeck':
            # Sample the exported inside edge, including the bisector. Endpoints
            # and convexity alone also pass a nearly straight chamfer.
            xy = sheet[:, :, :2].reshape(-1, 2)
            a = np.linspace(0, pi/2, ARC_STEPS+1)
            rim = np.column_stack(((r-w)*np.sin(a), r-(r-w)*np.cos(a)))
            for station in rim:
                if not np.any(np.linalg.norm(xy-station, axis=1) < .0001):
                    raise ValueError(f'Missing circular deck edge at {station}')
        top = sheet[(sheet[:, :, 5] > .999).all(axis=1)]
        a, b, c = top[:, :, :3].transpose(1, 0, 2)
        area = np.cross(b-a, c-a)[:, 2].sum()/2
        if not np.isclose(area, expected, rtol=.0002) or not np.allclose(top[:, :, 2], DECK):
            raise ValueError(f'{name} pressing area or height mismatch: {area}, expected {expected}')
        for axis, at, centre in ends:
            for group, width, z in ((top.reshape(-1, 8), w, DECK), (alloy, w+.022, DECK-.001)):
                for side in (-1, 1):
                    joint = group[np.isclose(group[:, axis], at, atol=.002)]
                    along = side*(joint[:, 1-axis]-centre)
                    if not np.any((abs(along-width) < .023) & (abs(joint[:, 2]-z) < .001)):
                        raise ValueError(f'{name} missing deck or bead at {axis=} {at=} {side=}')


def socket(parent):
    """The canister foot is 9 mm below its origin. Support it at deck +103 mm."""
    s = Section(parent, 'Tie down', (0, 0, DECK), 90)
    s.profile('Bed', 'iron', outline(0.873, 0.873, 0.168), -0.04, 0.067, 0.011)
    s.profile('Receiver', 'kick', outline(0.836, 0.836, 0.174), 0.05, 0.096, 0.009)
    s.knob('Rubber pad', 'seal', 0, 0.083, 0, 0.337, 0.021, 40)
    flange(s, 'Foot ring', 'rim', 0.366, 0.339, 0.087, 0.022)
    for _ in range(4):
        s.frame @= Matrix.Rotation(pi / 2, 4, 'Y')
        s.box('Locator', 'oxide', 0, 0.084, 0.398, 0.306, 0.045, 0.053, 0.006)
        for x in (-0.234, 0.234):
            s.bolt(x, 0.096, 0.32)


def mullion(parent):
    """Roll the pressure web back from the existing sill to the lintel."""
    s = Section(parent, 'Port divider')
    # The glass curves away from the inner lip. Keep a deep web behind
    # the frame so the stars cannot show through at grazing angles.
    path = [(-4.36, 0.54), (-4.30, 0.76), (-4.16, 1.01),
            (-3.96, 1.24), (-3.72, 1.47), (-3.43, 1.66)]

    def rail(name, slot, x, width, back, front, edge):
        contour = [(y + front, z) for y, z in path]
        contour.extend((y + back, z) for y, z in reversed(path))
        s.profile(name, slot, contour, x - width / 2, x + width / 2, edge, across=True)

    rail('Glazing rubber', 'seal', 0, 0.218, -0.765, -0.072, 0.012)
    rail('Web', 'alloy', 0, .190, -.118, .006, .01)
    rail('Thermal break', 'iron', 0, .177, -.015, .025, .005)
    rail('Pressure bar', 'pearl', 0, .153, .011, .051, .006)
    s.box('Shoe', 'belt', 0, -4.318, 0.609, 0.272, 0.224, 0.127, 0.013)
    s.box('Keeper', 'kick', 0, -4.203, 0.612, 0.22, 0.057, 0.096, 0.008)
    for x in (-0.072, 0.072):
        s.bolt(x, -4.174, 0.613)
    s.box('Header clip', 'belt', 0, -3.734, 1.462, 0.248, 0.318, 0.102, 0.012)


ASSEMBLIES = [
    ('CrossHull', cross_hull),
    ('DuelSpur', spur_deck),
    ('PassageCanopySplit', lambda p: canopy(p, divided=True)),
    ('DuelHull', lambda p: cross_hull(p, branch=True, struck=True)),
    ('TeeHull', lambda p: cross_hull(p, branch=True, setback=TEE_SETBACK)),
    ('TeeDeck', lambda p: cross_deck(p, branch=True, setback=TEE_SETBACK)),
    ('PassageCanopyDim', lambda p: canopy(p, divided=True, failed_side=-1)),
    ('DuelCeiling', lambda p: cross_ceiling(p, branch=True)),
    ('DuelDeck', lambda p: cross_deck(p, branch=True)),
    ('CrossCeiling', cross_ceiling), ('CrossDeck', cross_deck), ('BendDeck', bend_deck),
    ('PassageCanopy', canopy), ('PassageCanopyTurn', lambda p: canopy(p, turn=True)),
    ('DrumSocket', socket), ('PassageMullion', mullion),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Crossing.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Use a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.12)
    check_ceiling(dest / 'CrossCeiling.npz')
    check_hull(dest / 'CrossHull.npz')
    check_hull(dest / 'DuelHull.npz', branch=True)
    check_hull(dest / 'TeeHull.npz', branch=True)
    with np.load(dest / 'PassageCanopyDim.npz') as data:
        for sign, slot in ((-1, 'rs_band'), (1, 'rs_white')):
            lens = data[slot][:, :, :3].reshape(-1, 3)
            if not np.allclose(lens[:, 1] * sign, TRACK, atol=.091):
                raise ValueError('Interrupted ceiling circuit on the wrong side')
    check_ceiling(dest / 'DuelCeiling.npz', branch=True)
    check_approaches(dest)
    check_decks(dest)
