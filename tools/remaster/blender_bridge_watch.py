"""Watch furniture for the K1 bridge. Seat axes point towards the controls."""

import sys
from itertools import pairwise
from math import atan2, ceil, cos, hypot, radians, sin, tau
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section as Cabinet
from blender_republic import library
from bridge_aperture import desk_lamps, watch_faces

DEG = radians(1)


class Section(Cabinet):
    """Keep one chamfer on small controls and the rounded profile on upholstery."""

    def solid(self, name, mat, points, faces, edge=.005, artwork=False):
        # A sheared part shifts when Blender converts it to location,
        # rotation and scale. Reject it before that loses the intended fit.
        if not self.frame.to_3x3().is_orthogonal_axis_vectors:
            raise ValueError(f'{self.parts.name}: skewed {name}')
        obj = super().solid(name, mat, points, faces, edge, artwork)
        if 0 < edge <= .006:
            obj.modifiers['Rolled edge'].segments = 1
        return obj


def loft(s, name, material, rows, edge):
    """One formed shell through a sequence of (height, half-width, back, front)."""
    points = []
    faces = []
    for z, w, back, front in rows:
        i = len(points)
        points.extend([(-w, back, z), (w, back, z), (w, front, z), (-w, front, z)])
        if i:
            for a in range(4):
                b = (a+1) % 4
                faces.append((i-4+a, i-4+b, i+b, i+a))
    faces.extend([(3, 2, 1, 0), (i, i+1, i+2, i+3)])
    s.solid(name, material, points, faces, edge)


def pressing(s, name, mat, outline, project, reveal, bevel):
    """Form the narrow return, bevel and flat of a clipped-corner pressing."""
    points, faces = [], []
    n = len(outline)
    for inset, depth in ((0, -.002), (0, reveal-bevel), (bevel, reveal)):
        for x, y in outline:
            points.append(project(x-inset*(1 if x > 0 else -1),
                                  y-inset*(1 if y > 0 else -1), depth))
    for j in (0, n):
        for i in range(n):
            a, b = j+i, j+(i+1)%n
            faces.append((a, b, b+n, a+n))
    faces.extend((tuple(reversed(range(n))), tuple(range(2*n, 3*n))))
    s.solid(name, mat, points, faces, 0)


def chair_outline(bottom, top, half, cut):
    return [(-bottom+cut, -half), (bottom-cut, -half),
            (bottom, -half+cut), (top, half-cut),
            (top-cut, half), (-top+cut, half),
            (-top, half-cut), (-bottom, -half+cut)]


def inset(s, material, face, bottom, top, half, margin, radius):
    """A rolled edge and a shallow pressed field, tapered to the chair shell."""
    points, faces = [], []
    steps = 6
    n = 4*(steps+1)
    for dx, dy, r, depth in ((0, 0, .009, .006), (0, 0, .009, .017),
                             (.002, .002, .008, .019), (margin, .028, radius, .019),
                             (margin+.004, .032, radius-.004, .015)):
        start = len(points)
        for k, (side, end) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
            u = side*((bottom if end < 0 else top)-dx-r)
            v = end*(half-dy-r)
            for j in range(steps+1):
                a = (k-1+j/steps)*tau/4
                points.append(face(u+r*cos(a), v+r*sin(a), depth))
        if start:
            for i in range(n):
                a, b = start+i, start+(i+1)%n
                faces.append((a-n, b-n, b, a))
    faces.extend((tuple(range(n)), tuple(range(start, start+n))))
    s.solid('Rolled insert', material, points, faces, 0)


def seat_fixings(s, face, bottom, top, half):
    """Keep pairs of small fasteners on the flat border, clear of the rolled lip."""
    for end, width in ((-1, bottom), (1, top)):
        for side in (-1, 1):
            for offset in (.014, .029):
                x, y = side*(width-.017), end*(half-offset)
                # These heads span just 8 mm. Sink the skirt into the border.
                points = [face(x+.0045*cos(i*tau/6), y+.0045*sin(i*tau/6), .0188)
                          for i in range(6)]
                points.append(face(x, y, .0205))
                faces = [(i, (i+1)%6, 6) for i in range(6)]
                faces.append(tuple(range(6)))
                s.solid('Flush pin', 'rim', points, faces, 0)


def seat_pan(s, pad, material, half, side):
    # The front cover has two flush tabs. The rear one has a broad step.
    inset(s, material, pad, half+.006, half-.004, .13, .033, .045)
    if side > 0:
        for y in (-.007, .057):
            x, v, z = pad(0, y, .015)
            s.box('Tab socket', 'rim', x, v, z, .033, .013, .002, 0)
            s.box('Tab', material, x, v, z+.001, .026, .008, .002, 0)
    else:
        pressing(s, 'Rear seat land', material, chair_outline(.128, .131, .047, .009),
                 lambda x, y, d: pad(x, y-.043, d+.014), .005, .002)
    # Recess the knuckles at the two ends, above the live strip at the front.
    for sign in (-1, 1):
        u = sign*.091
        x, y, z = pad(u, side*.115, .019)
        s.box('Hinge seat', 'rim', x, y, z, .078, .017, .002, 0)
        s.box('Hinge leaf', material, x, y, z+.001, .069, .013, .002, 0)
    seat_fixings(s, pad, half+.006, half-.004, .13)


def backrest(s, pan):
    # Side stations measured on object60. Carry both cheeks around the
    # shoulders, past the ivory insert and into the narrow rolled crown.
    rows = [(pan, .252, -.34, -.27), (pan+.064, .254, -.347, -.274),
            (.745, .23, -.371, -.323),
            # Ease the crown forward of the original to clear both aisles.
            (1.135, .175, -.477, -.45),
            (1.235, .14, -.499, -.47), (1.26, .123, -.504, -.477),
            (1.27, .108, -.505, -.48)]
    loft(s, 'Formed back', 'bakelite', rows, .008)
    for side in (-1, 1):
        points, faces = [], []
        for z, w, back, front in rows:
            i = len(points)
            lip = .019 if z < 1.14 else .006
            for x, y in ((w*.76, back-.004), (w-.012, back-.004),
                         (w+.001, back+.007), (w+.001, front+lip-.009),
                         (w-.01, front+lip), (w*.76, front+lip)):
                points.append((side*x, y, z))
            if i:
                for k in range(6):
                    a, b = i+k, i+(k+1)%6
                    faces.append((a-6, b-6, b, a))
        faces.extend((tuple(range(6)), tuple(range(i, i+6))))
        s.solid('Shoulder return', 'bakelite', points, faces, 0)

    # Tool the recess and its cover in the local plane of each fold.
    # The rear is a quieter, uninterrupted access panel on each facet.
    for i, (lo, hi) in enumerate(pairwise(rows[1:4])):
        z0, w0, back0, front0 = lo
        z1, w1, back1, front1 = hi
        height = (z1-z0)/2
        for sign, y0, y1 in ((1, front0, front1), (-1, back0, back1)):
            def face(x, z, d, y0=y0, y1=y1, z0=z0, h=height, sign=sign):
                return x, y0+(y1-y0)*(1+z/h)/2+sign*d, z0+h+z

            a, b = w0*.752, w1*.752
            pressing(s, 'Inset gasket', 'seal', chair_outline(a, b, height-.001, .014),
                     face, .008, .002)
            if sign < 0:
                pressing(s, 'Rear cover', 'iron' if i else 'belt',
                         chair_outline(a-.008, b-.008, height-.005, .012), face, .011, .002)
                continue
            inset(s, 'bone', face, a-.002, b-.002, height-.002, .035, .051)
            seat_fixings(s, face, a-.002, b-.002, height-.002)
            # The catch sits on a fifth, narrower land above the four ribs.
            pitch = (height-.04)*.39
            for j in range(5):
                z = (2-j)*pitch
                width = .048 if j == 0 else .056
                pressing(s, 'Pressed rib', 'bone', chair_outline(width, width, pitch*.36, .005),
                         lambda x, v, d, z=z, face=face: face(x, z+v, d+.014), .006, .003)
            for name, mat, width, h, depth in (('Flush catch', 'seal', .034, .010, .022),
                                                ('Catch tongue', 'rim', .019, .004, .023)):
                pressing(s, name, mat, chair_outline(width, width, h, .002),
                         lambda x, v, d, face=face, pitch=pitch: face(x, 2*pitch+v, d+.019),
                         depth-.019, .0007)


def pedestal(s, pan):
    # The alternating faces make the aft diagonal appear open from the aisle.
    # Continue all eight from the deck shoe into the flare below the pan.
    def ring(z, front, back, width, cut, start, end):
        return [(x, y, z) for x, y in (
            (-cut, back), (cut, back), (width, start), (width, end),
            (cut, front), (-cut, front), (-width, end), (-width, start))]

    rows = [ring(.021, .189, 0, .058, .021, .04, .148),
            ring(pan-.145, .216, -.112, .103, .042, -.044, .164),
            ring(pan, .268, -.27, .197, .159, -.227, .227)]
    faces = [tuple(range(7, -1, -1)), tuple(range(16, 24))]
    for j in (0, 8):
        for i in range(8):
            a, b = j+i, j+(i+1)%8
            faces.append((a, b, b+8, a+8))
    post = s.solid('Octagonal stem', 'seal', [p for row in rows for p in row], faces, 0)
    post.data.materials.append(bpy.data.materials['rs_liner'])
    for face in list(post.data.polygons)[2::2]:
        face.material_index = 1


def chair(parent, *, low=False, insert='bone'):
    s = Section(parent, 'Watch chair')
    # The seats below deck have a shorter pedestal. Their crowns reach the
    # same height above the local floor as the seats on the watch deck.
    drop = .104 if low else 0
    pan = .435-drop
    loft(s, 'Anchor plate', 'kick', [(.002, .166, -.245, .281),
                                     (.023, .147, -.224, .26)], .006)
    loft(s, 'Stem socket', 'iron', [(.022, .097, -.046, .24),
                                    (.037, .082, -.027, .22)], .004)
    for side in (-1, 1):
        for y in (-.184, .222):
            s.box('Deck fixing', 'iron', side*.115, y, .023, .018, .018, .004, .002)
    pedestal(s, pan)
    loft(s, 'Seat pan', 'seal', [(pan-.047, .165, -.244, .248),
                                 (pan, .235, -.32, .257),
                                 (pan+.042, .252, -.341, .259)], .007)
    # object11 also owns door and roof faces. Enclose its surviving seat
    # skin and leave the separate live readout below the leading edge.
    # The surviving seat skin slopes down towards the instruments.
    # Sink the two individual inserts between the side rails above it.
    def surface(x, y, d):
        return x, y, pan+.052-.025*y+d

    pressing(s, 'Seat gasket', 'seal', chair_outline(.205, .184, .273, .012),
             surface, .011, .003)
    for side in (-1, 1):
        def pad(x, y, d, side=side):
            return surface(x, y+.131*side, d)
        half = .187 if side < 0 else .178
        seat_pan(s, pad, insert, half, side)
        s.profile('Edge guard', 'bakelite',
                  [(-.264, pan+.023), (.27, pan+.023), (.27, pan+.045),
                   (.243, pan+.059), (-.264, pan+.072)],
                  side*.193, side*.245, .006, across=True)
        s.profile('Face cheek', 'iron', [(.245, pan-.014), (.356, pan-.083),
                                          (.371, pan-.052), (.27, pan+.041)],
                  side*.19, side*.218, .004, across=True)
    # Back the sloped status strip without a shelf cutting through it.
    s.profile('Display mount', 'seal',
              [(.226, pan-.071), (.369, pan-.071), (.369, pan-.055),
               (.262, pan+.042), (.226, pan+.042)],
              -.196, .196, .003, across=True)
    backrest(s, pan)


def standard(parent):
    chair(parent)


def recessed(parent):
    chair(parent, low=True)


def recessed_fore(parent):
    chair(parent, low=True, insert='seal')


def station(parent, name, x, y, z, yaw, slope):
    s = Section(parent, name)
    s.frame = (Matrix.Translation((x, y, z))
               @ Matrix.Rotation(yaw * DEG, 4, 'Z')
               @ Matrix.Rotation(slope * DEG, 4, 'X'))
    return s


def surround(s, width, height, edge, metal='iron'):
    """An open bezel. Its local Z points out from the live display."""
    def loop(extra):
        x, y = width/2+extra, height/2+extra
        return [(-x, -y), (x, -y), (x, y), (-x, y)]

    s.rim('Display bezel', metal, loop(edge), loop(.002), -.023, .016,
          .004, horizontal=True)
    s.rim('Glazing seal', 'seal', loop(.004), loop(-.005), -.005, .008,
          .002, horizontal=True)


def monitor(s, width, height):
    surround(s, width, height, .027, 'bakelite')
    # Keep the broad paired burgundy ears visible against the dark glass.
    # The hood projects towards the watchkeeper, clear of the live face.
    for side in (-1, 1):
        x = side*(width/2+.079)
        s.box('Pivot', 'oxide', x, 0, -.016, .119, height*.64, .122, .012)
        for lane in (-1, 1):
            s.box('Cheek', 'arch', x+lane*.026, 0, .048,
                  .043, height*.535, .026, .005)
        s.box('Keeper', 'rim', x, 0, .047, .006, height*.415, .008, .001)
        lo, hi = sorted((side*(width/2+.006), side*(width/2+.023)))
        s.profile('Side shade', 'iron',
                  [(-height*.405, .011), (height/2+.016, .011),
                   (height/2+.016, .088), (height*.26, .081), (-height*.405, .029)],
                  lo, hi, .004, across=True)
    s.box('Glare hood', 'wine', 0, height/2+.022, .039, width+.059, .024, .127, .005)
    s.box('Hood return', 'iron', 0, height/2+.012, .094, width+.053, .011, .02, .002)


def display_trim(s, width, height, layout, hand):
    """Pressings over the dark parts of the original face. Leave its lights visible."""
    def rail(y, x, w, h, mat='iron'):
        s.box('Retainer', mat, x*width, y*height, .012, w*width, h*height,
              .009, .002)

    if layout == 'pair':
        # Two charts under one sheet, divided by a narrow spline.
        surround(s, width, height, .016)
        rail(0, 0, .016, .982)
        s.box('Spline', 'seal', 0, 0, .017, .006, .918*height, .004, .001)
        for x in (-.478, -.026, .026, .478):
            rail(-.437, x, .011, .046, 'rim')
        return
    if layout == 'wing':
        # The task lamp and tube meet at 927 mm. Keep their shared edge
        # clear and fold a thin U-channel over the remaining three edges.
        for side in (-1, 1):
            s.box('Edge', 'iron', side*width/2, 0, .001, .014, height, .021, .002)
        s.box('Lip', 'wine', 0, height/2+.008, .018, width+.032, .024, .083, .004)
        for side in (-1, 1):
            s.box('Wing cheek', 'oxide', side*(width/2+.022), .004, .002,
                  .036, height-.021, .072, .005)
            s.box('Latch', 'rim', side*(width/2+.022), .029, .04,
                  .016, .072, .009, .002)
        return
    monitor(s, width, height)

    # The crest has a thicker border than the orbital plot and ship plan.
    w, h = (.426, .379) if layout == 'crest' and width < .7 else (.445, .397)
    for sign in (-1, 1):
        rail(0, sign*(w+.009), .018, 2*h+.036)
        # Only the plot has an uninterrupted upper border. All three
        # designs have indicators along the lower edge.
        if sign > 0 and layout == 'orbit':
            rail(h+.009, 0, 2*w, .018)
        for end in (-1, 1):
            rail(end*.438, sign*.467, .023, .045, 'rim')

    # Locations of the key groups between the lit jewels, in face widths.
    groups = {
        'crest': ((1, (-.33, -.27, .218, .278, .338)), (-1, (-.295, -.235, .235, .295))),
        'orbit': ((-1, (-.229, -.169, .335, .395)),),
        'plan': ((-1, (-.286, -.213, .095, .158, .224, .29, .356)),),
    }
    for row, positions in groups[layout]:
        for pos in positions:
            x = pos*hand
            r = row*.424
            rail(r, x, .046, .058, 'seal')
            s.box('Key', 'iron', x*width, r*height, .018,
                  .036*width, .042*height, .009, .002)


def watch_glass(parent, wing):
    for side in (-1, 1):
        for layout, (x, y, z, yaw, slope, w, h) in watch_faces(side):
            if (layout == 'wing') == wing:
                frame = station(parent, 'Readout', x, y, z, yaw, slope)
                # The opposite bank mirrors the hardware strip and its lamps.
                hand = -side if layout == 'orbit' else side
                display_trim(frame, w, h, layout, hand)


def end_caps(s, half, profile):
    """Radiused cheeks over the faceted ends of the original side units."""
    for sign in (-1, 1):
        a, b = sorted((sign*(half-.006), sign*.499))
        s.profile('End cap', 'bakelite', profile, a, b, .008, across=True)
        # Small metal inspection plug seated in the outboard face.
        cy, cz = .199, 1.128
        for radius, depth, material in ((.046, .505, 'iron'), (.029, .509, 'alloy')):
            ring = [(cy+radius*cos(i*tau/12), cz+radius*sin(i*tau/12)) for i in range(12)]
            lo, hi = sorted((sign*.496, sign*depth))
            s.profile('Plug', material, ring, lo, hi, .002, across=True)
        s.box('Keyway', 'seal', sign*.51, cy, cz, .005, .009, .037, .002)


def instrument_case(s, section, half, shelf_end=None):
    """Wrap the stock wedge, keeping its front glass and the side pods live.

    Section runs from the foot of the bezel over the crown to the heel.
    All dimensions are in the horizontal station frame, +Y towards glass.
    """
    s.profile('Receiver', 'oxide', section, -half, half, .009, across=True)
    # A folded dorsal cover follows the taper. Its raised hems terminate
    # either side of the screen, below the sightline through the window.
    spine = section[1:-1]
    lid = [(y-.004, z-.006) for y, z in spine]
    lid += [(y+.009, z+.012) for y, z in reversed(spine)]
    s.profile('Service cover', 'wine', lid, -.88*half, .88*half, .004, across=True)
    # Fit the outlet onto a real facet so the slots follow the curve.
    a, b = max(pairwise(spine), key=lambda p: p[0][1]-p[1][1])
    length = hypot(b[0]-a[0], b[1]-a[1])
    frame = s.frame
    s.frame = (frame @ Matrix.Translation((0, (a[0]+b[0])/2, (a[1]+b[1])/2))
               @ Matrix.Rotation(atan2(b[1]-a[1], b[0]-a[0]), 4, 'X'))
    s.box('Outlet', 'seal', 0, 0, .015, half*1.34, length*.73, .011, .004)
    for i in (-1, 0, 1):
        s.box('Louvre', 'iron', 0, i*length*.17, .023, half*1.28,
              min(.012, length*.1), .012, .002)
    for sign in (-1, 1):
        s.box('Lock', 'rim', sign*half*.78, 0, .015, .019, .038, .01, .002)

    s.frame = frame
    if shelf_end is None:
        return
    # Removable cable trunk lid. The flight and pilot decks climb
    # towards the window by about 63 mm per metre.
    heel, z = section[-1]
    reach = shelf_end-heel
    s.frame = (frame @ Matrix.Translation((0, heel, z))
               @ Matrix.Rotation(3.6*DEG, 4, 'X'))
    s.box('Lead tray', 'iron', 0, reach/2, .004, half*1.68, reach+.018, .024, .005)
    s.box('Tray lid', 'bakelite', 0, reach/2, .017, half*1.56, reach-.022, .017, .004)
    s.box('Finger slot', 'seal', 0, reach-.044, .026, .092, .012, .006, .002)
    s.frame = frame


def reserve(s, name, x, y, w, h):
    """Check whole control footprints in desk space before applying rake or mirror."""
    width, height = s.panel_size
    if abs(x)+w/2 > width/2 or abs(y)+h/2 > height/2:
        raise ValueError(f'{name} outside {width} × {height} insert')
    for other, u, v, a, b in s.controls:
        if abs(x-u) < (w+a)/2+.002 and abs(y-v) < (h+b)/2+.002:
            raise ValueError(f'{name} at {x, y} crowds {other} at {u, v} on {width} × {height}')
    s.controls.append((name, x, y, w, h))


def readout(s, x, y, width, vertical=False):
    if vertical:
        reserve(s, 'vertical readout', x, y, .139, width+.04)
    else:
        reserve(s, 'readout', x, y, width+.018, .12)
    # Small paired red segmented telltales on the black strips. No text or
    # extra amber screens competing with the ship's animated signals.
    w, h = (.102, width) if vertical else (width, .102)
    s.box('Optic bed', 'iron', x, y, .018, w+.018, h+.018, .015, .004)
    s.box('Glass', 'seal', x, y, .026, w, h, .009, .003)
    for side in (-1, 1):
        cx = x + side*.016
        for dy in (-.019, .019):
            s.box('Segment', 'alarm', cx, y+dy, .034, .017, .005, .006, 0)
        for dx, dy in ((-.01, .01), (.01, .01), (.01, -.01), (-.01, -.01)):
            s.box('Segment', 'alarm', cx+dx, y+dy, .034, .005, .015, .006, 0)
        s.box('Index', 'read', cx, side*.007+y, .033, .009, .011, .003, 0)
        for i in range(2):
            d = side*(width/2-.025-.033*i)
            if abs(d) < .038:
                continue
            s.box('Pilot jewel', 'cove' if i == 0 else 'reserve',
                  x if vertical else x+d, y+d if vertical else y,
                  .033, .017, .02, .007, .002)


def control_ring(s, x, y, w, h, inset, low, high, mat='alloy'):
    """Rolled surround with an open centre. All dimensions in the raked face."""
    def rectangle(d):
        a, b = w/2-d, h/2-d
        return [(x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b)]
    s.rim('Rebate', mat, rectangle(0), rectangle(inset), low, high,
          min(.003, inset*.28), horizontal=True)


def faders(s, x, y, w, h):
    # A captured lever rides above the slot. The end stops share the
    # pressed guide, with the travel limits marked on the outer land.
    pitch = min(w/4, .071)
    reserve(s, 'sliders', x, y, 4.2*pitch+.012, h)
    for i, position in enumerate((.21, .02, .21, -.18)):
        u = x+(i-1.5)*pitch
        v = y+h*position
        s.box('Runner', 'rim', u, y, .022, pitch*.84, h, .014, .003)
        s.box('Slot', 'seal', u, y, .029, .014, h-.025, .005, 0)
        s.box('Slide', 'iron', u, v, .038, pitch*.68, .041, .021, .003)
        s.box('Grip', 'alloy' if i != 1 else 'bakelite', u, v, .055,
              pitch*.92, .035, .025, .005)
        s.box('Witness', 'lamp' if i == 1 else 'pearl', u, v, .067,
              pitch*.72, .005, .002, 0)
    for i in range(7):
        s.box('Division', 'iron', x-2.09*pitch, y+h*(i-3)*.14, .017,
              .012 if i%3 == 0 else .006, .003, .003, 0)


def switches(s, x, y, w, h):
    """Three horizontal switch recesses with a raised protective comb."""
    reserve(s, 'switches', x, y, w+.012, h+.012)
    s.box('Switch bed', 'seal', x, y, .02, w, h, .012, .003)
    control_ring(s, x, y, w+.012, h+.012, .011, .015, .045, 'pearl')
    for j in (-1, 1):
        s.box('Guard', 'pearl', x, y+j*h/6, .034, w-.006, .012, .024, .002)
    for i in range(3):
        v = y+(i-1)*h/3
        side = 1 if i != 1 else -1
        s.box('Rocker', 'iron', x+side*w*.26, v, .035, w*.24, h*.19, .023, .004)
        s.box('Grip edge', 'alloy', x+side*w*.26, v-.014, .047, w*.19, .005, .004, 0)
        s.box('Contact', 'cove' if i == 1 else 'rim', x-side*w*.33, v, .027,
              .015, .014, .006, 0)


def rotary(s, x, y, angle):
    reserve(s, 'dial', x, y, .074, .074)
    f = s.frame
    s.frame = f @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(angle*DEG, 4, 'Z')
    for name, mat, radius, lo, hi in (('Seat', 'iron', .037, .015, .026),
                                     ('Drum', 'alloy', .029, .025, .058),
                                     ('Cap', 'bakelite', .026, .057, .062)):
        ring = [(radius*cos(tau*i/20), radius*sin(tau*i/20)) for i in range(20)]
        s.solid(name, mat, [(a, b, z) for z in (lo, hi) for a, b in ring],
                [tuple(range(20)), tuple(range(20, 40)),
                 *((i, (i+1)%20, (i+1)%20+20, i+20) for i in range(20))], 0)
    s.box('Pointer', 'bone', 0, .012, .063, .004, .021, .003, 0)
    s.frame = f


def rockers(s, x, y, w, h, count):
    reserve(s, 'rockers', x, y, w, h)
    s.box('Selector bed', 'iron', x, y, .021, w, h, .012, .003)
    pitch = (w-.01)/count
    for i in range(count):
        u = x+pitch*(i-(count-1)/2)
        z = .034 if i == 1 else .041
        s.box('Selector', 'pearl', u, y, z, pitch-.005, h-.011, .027, .004)
        s.box('Index', 'iron' if i != 1 else 'standby', u, y+h*.19, z+.014,
              pitch*.46, .006, .003, 0)


def signal_bridge(s, x, y, w):
    reserve(s, 'housing', x, y, w, .15)
    # An inclined black signal strip sits above the switch wells. The
    # wedge closes both ends and throws a real shadow across the panel.
    frame = s.frame
    s.frame = frame @ Matrix.Translation((x, y, 0))
    s.profile('Canted housing', 'iron',
              [(-.071, .014), (-.071, .021), (.06, .041), (.074, .036), (.074, .014)],
              -w/2, w/2, .004, across=True)
    # A local tilt after non-uniform depth scaling would shear the glass.
    # Blender decomposes object transforms on save, twisting the ends into
    # the desk. Tilt in physical space using the scaled rise of the wedge.
    depth = frame.to_3x3().col[2].length
    angle = atan2(.020*depth, .131)
    s.frame = ((s.frame @ Matrix.Translation((0, 0, .015))).normalized()
               @ Matrix.Rotation(angle, 4, 'X') @ Matrix.Diagonal((1, 1, depth, 1)))
    # Object541 has a short pair of pilot lights, then two horizontal
    # tracks with a pale paddle at the inboard end of each.
    s.box('Signal bed', 'iron', 0, 0, .018, w-.008, .12, .015, .003)
    s.box('Glass', 'seal', 0, 0, .026, w-.026, .102, .009, .002)
    s.box('Partition', 'bone', -.355*w, 0, .032, .007, .109, .009, .001)
    s.box('Track edge', 'rim', .07*w, 0, .032, .812*w, .005, .007, 0)
    for side in (-1, 1):
        s.box('Paddle', 'bone', -.285*w, .024*side, .036, .049, .030, .013, .002)
        s.box('Signal', 'cove', -.42*w+side*.016, .019, .033, .017, .024, .009, .002)
    for u in (-.131, .31, .369):
        s.box('Signal', 'cove', u*w, .022, .033, .014, .022, .009, .002)
    s.box('Contact', 'rim', -.134*w, -.024, .033, .012, .012, .006, 0)
    chart_pair(s, .155*w, 0)
    s.box('Shade', 'rim', 0, .061, .028, w, .009, .027, .002)
    s.frame = frame


def enamel_face(s, w, h, depth, pitch, *, folded=False, finish='bone'):
    # Controls sit centimetres apart. The broad panel grid used on the hull
    # would let one buried lighting sample darken an entire row of keys.
    columns, rows = ceil(w/pitch), ceil(h/pitch)
    points, faces = [], []
    for row in range(rows+1):
        for col in range(columns+1):
            x, y = w*(col/columns-.5), h*(row/rows-.5)
            points.append((x, y, depth))
            if row and col:
                i = len(points)-1
                faces.append((i-columns-2, i-columns-1, i, i-1))
    if folded:
        # Carry the same perimeter down into the bedding, including on
        # the shallow panels under the overhang. No second face behind it.
        stride = columns+1
        loop = [*range(columns), *(r*stride+columns for r in range(rows)),
                *(rows*stride+c for c in range(columns, 0, -1)),
                *(r*stride for r in range(rows, 0, -1))]
        base = len(points)
        points.extend((*points[k][:2], 0) for k in loop)
        for i, k in enumerate(loop):
            j = (i+1)%len(loop)
            faces.append((k, base+i, base+j, loop[j]))
    obj = s.solid('Enamel face', finish, points, faces, 0)
    if obj.data.polygons[0].normal.z < 0:
        obj.data.flip_normals()
        obj.data.update()


def indices(s, x, y, height):
    reserve(s, 'marks', x, y, .037, height)
    for offset in (-.013, .013):
        s.box('Index stripe', 'lamp', x+offset, y, .017, .011, height, .003, 0)


def chart_pair(s, x, y):
    """Paired ruby indicators, with the short warm bar below each."""
    for side in (-1, 1):
        u = x+side*.025
        s.box('Tube recess', 'iron', u, y, .03, .046, .092, .008, .002)
        s.box('Ruby glass', 'alarm', u, y+.007, .035, .032, .062, .009, .003)
        s.box('Bridge', 'seal', u-side*.006, y+.009, .04, .021, .012, .003, 0)
        s.box('Filament', 'read', u+side*.006, y+.026, .04, .006, .014, .002, 0)
        s.box('Base', 'lamp', u, y-.034, .036, .03, .006, .004, 0)


def chart_strip(s, x, width, h, *, left=False):
    """Upright repeater with three signal windows on the port instrument."""
    reserve(s, 'repeater', x, 0, width, h)
    control_ring(s, x, 0, width, h, .011, .014, .035)
    s.box('Face', 'seal', x, 0, .022, width-.014, h-.014, .013, .003)
    if left:
        chart_pair(s, x+.015, h*.216)
        s.box('Header', 'alloy', x, .337*h, .031, width-.019, .008, .009, 0)
        for i in (-1, 0, 1):
            s.box('Indicator', 'cove', x+i*.039, -.142*h, .031, .021, .028, .007, .003)
    else:
        chart_pair(s, x, h*.312)
        s.box('Divider', 'rim', x, 0, .029, .006, h-.02, .009, 0)
        s.box('Indicator', 'cove', x+.024, -.38*h, .031, .02, .028, .007, .002)


def chart_course(s, w, h):
    """Three course stations and the shorter aft-facing return."""
    # The long horizontal glass carries two channels with pale tabs.
    # The ruby pair is to one side of the channels, clear of the centre.
    a, b = -.473*w, .088*w
    y = .272*h
    reserve(s, 'signal rail', (a+b)/2, y, b-a, .328*h)
    control_ring(s, (a+b)/2, y, b-a, .328*h, .011, .014, .037)
    s.box('Face', 'seal', (a+b)/2, y, .022, b-a-.015, .328*h-.016, .012, .003)
    chart_pair(s, a+.073, y)
    for u in (a+.137, a+.222):
        s.box('Partition', 'rim', u, y, .03, .009, .328*h-.02, .009, .001)
    for sign in (-1, 1):
        v = y+sign*.071*h
        s.box('Tab', 'bone', a+.27, v, .033, .052, .041, .016, .004)
        s.box('Channel', 'iron', (a+b+.293)/2, v-.026, .03, b-a-.34, .005, .005, 0)
    for u in (a+.163, a+.196, a+.36, b-.115, b-.073):
        s.box('Signal', 'cove', u, y+.042, .031, .018, .026, .009, .002)

    switches(s, -.008*w, -.16*h, .181*w, .477*h)
    # Low toggles above the four and two groups. Each shallow rebate
    # follows one serviceable unit, leaving an unbroken palm rest between.
    control_ring(s, -.29*w, -.153*h, .34*w, .525*h, .006, .016, .023, 'iron')
    for x, count in ((-.372*w, 4), (-.171*w, 2)):
        trim_slides(s, x, -.229*h, count, .313*h)
        reserve(s, 'toggle bank', x, .042*h, count*.043, .027)
        for i in range(count):
            u = x+(i-(count-1)/2)*.043
            s.box('Socket', 'iron', u, .042*h, .02, .026, .027, .012, .003)
            s.box('Lever', 'alloy', u, .042*h, .037, .011, .013, .032, .002)
            s.box('Tip', 'bakelite', u, .042*h, .055, .018, .024, .014, .003)

    signal_well(s, .172*w, .146*w, .864*h)
    rockers(s, .323*w, .218*h, .135*w, .387*h, 5)
    rockers(s, .284*w, -.066*h, .056*w, .126*h, 2)
    rotary(s, .291*w, -.227*h, -52)
    indices(s, .362*w, -.208*h, .27*h)
    chart_strip(s, .442*w, .136, .864*h)


def chart_board(s, w, h):
    """Port station nearest the hatch. Three slots above a split trim bank."""
    faders(s, -.373*w, .044*h, .161*w, .684*h)
    chart_strip(s, -.206*w, .12*w, .864*h, left=True)
    switches(s, -.038*w, .214*h, .196*w, .424*h)
    trim_slides(s, -.105*w, -.233*h, 2, .344*h)
    trim_slides(s, .009*w, -.233*h, 1, .344*h)
    key(s, -.041*w, -.332*h)

    # The short double recess and its six keys stop above a smaller
    # inspection slot. Leave room between the two banks for a hand.
    for y in (.337, .141):
        slot(s, .131*w, y*h, .097*w, ())
    rockers(s, .289*w, .244*h, .185*w, .342*h, 6)
    slot(s, .157*w, -.104*h, .135*w, ())
    rockers(s, .174*w, -.313*h, .105*w, .175*h, 4)
    trim_slides(s, .298*w, -.234*h, 2, .326*h)
    chart_strip(s, .436*w, .134, .864*h)
    control_ring(s, -.041*w, -.235*h, .18*w, .399*h, .006, .016, .023, 'iron')
    control_ring(s, .149*w, -.235*h, .16*w, .399*h, .006, .016, .023, 'iron')


def trim_slides(s, x, y, count, height, *, graduated=False):
    """Trim banks with a clear resting place for the hand between groups."""
    cap = .034 if graduated else 0
    reserve(s, 'trim bank', x, y+cap/2, count*.043, height+.01+cap)
    for i in range(count):
        u = x+(i-(count-1)/2)*.043
        v = y+(.025 if i < 2 else -.014)
        s.box('Travel guide', 'rim', u, y, .019, .034, height, .011, .003)
        if graduated:
            # Ivory rails, amber travel marks and dark stops above the pilot slides.
            s.box('Runner', 'bone', u, y, .025, .026, height-.008, .005, .001)
            s.box('Track', 'seal', u, y, .028, .007, height-.017, .004, 0)
            if count == 4 and i >= 2:
                s.box('Travel mark', 'reserve', u, v+.027, .031, .023, .068, .004, 0)
            s.box('Stop socket', 'rim', u, y+height/2+.019, .020, .024, .018, .012, 0)
            s.box('Stop', 'bakelite', u, y+height/2+.023, .031, .011, .022, .016, .002)
        else:
            s.box('Track', 'seal', u, y, .025, .013, height-.022, .004, .001)
        s.box('Shoe', 'iron', u, v, .032, .023, .054, .014, .003)
        s.box('Slide', 'bakelite', u, v, .045, .039, .036, .024, .005)
        s.box('Witness', 'lamp' if count == 4 and i in (1, 2) else 'pearl',
              u, v, .057, .027, .006, .002, 0)
    for i in range(-3, 4):
        s.box('Division', 'iron', x+count*.0215+.007, y+i*height*(.029/.224),
              .017, .013 if i == 0 else .007, .003, .003, 0)


def signal_well(s, x, w, h, *, course=False):
    """Recessed dark register with a shade above three cyan points."""
    reserve(s, 'signal well', x, 0, w, h)
    s.box('Well', 'seal', x, 0, .019, w-.009, h-.01, .009, .003)
    control_ring(s, x, 0, w, h, .011, .015, .036)
    s.box('Shade', 'iron', x, .32*h, .032, w-.018, .011, .024, .002)
    # Stop the guide above the broad twin socket on the narrow course boards.
    low = -.302*h+.054 if course else -.475*h
    high = .325*h
    s.box('Guide', 'iron', x+.335*w, (high+low)/2, .028, .007, high-low, .013, .002)
    for i in range(-1, 2):
        s.box('Telltale', 'cove', x+i*.222*w, .214*h, .025, .017, .031, .006, .002)
    if course:
        s.box('Socket', 'iron', x, -.302*h, .026, .103, .099, .006, 0)
        chart_pair(s, x, -.302*h)


def course_board(s, w, h):
    """The full-length port and starboard boards carry a second upright register."""
    wide = w > 1.5
    readout(s, -.431*w, .277*h, .092)
    control_ring(s, -.431*w, .277*h, .135, .15, .01, .014, .038)
    end = .08*w if wide else .29*w
    start = -.431*w+.083
    signal_bridge(s, (start+end)/2, .277*h, end-start)
    switches(s, end-.108*w, -.17*h, .195*w, .465*h)
    trim_slides(s, -.37*w, -.213*h, 4, .411*h, graduated=True)
    trim_slides(s, end-.274*w, -.213*h, 2, .411*h, graduated=True)
    if wide:
        signal_well(s, .176*w, .151*w, .86*h)
        rockers(s, .329*w, .182*h, .126*w, .39*h, 5)
        rotary(s, .304*w, -.206*h, -52)
        indices(s, .36*w, -.206*h, .27*h)
        end_strip = min(.45*w, w/2-.076)
        readout(s, end_strip, 0, .803*h, vertical=True)
        control_ring(s, end_strip, 0, .138, .803*h+.035, .011, .014, .036)
    else:
        signal_well(s, .397*w, .154*w, .87*h, course=True)


def paired_selectors(s, x, y, w, h, columns=4):
    """Two rows of small guarded switches, with the short insulated tip uppermost."""
    reserve(s, 'selector block', x, y, w, h)
    s.box('Selector seat', 'iron', x, y, .02, w, h, .011, .002)
    pitch = w/columns
    for i in range(columns):
        u = x+(i-(columns-1)/2)*pitch
        for row in (-1, 1):
            v = y+row*h*.25
            s.box('Tile', 'bone', u, v, .027, pitch-.004, h/2-.004, .009, .001)
            s.box('Socket', 'rim', u, v, .034, pitch*.49, h*.241, .009, 0)
            s.box('Tip', 'alloy', u, v+row*.004, .042, pitch*.27, .014, .015, .001)


def flight_board(s, w, h):
    # The port orbital station and the broad opposing end panels share
    # a vertical register beside a pair of smaller inspection windows.
    readout(s, -.286*w, .241*h, .158*w)
    paired_selectors(s, -.063*w, -.17*h, .184*w, .294*h)
    x = .151*w
    chart_strip(s, x, .141, .824*h)
    for sign in (-1, 1):
        paired_selectors(s, x+.106, sign*.224*h, .058, .318*h, columns=2)
    trim_slides(s, .38*w, .002, 3, .72*h)
    x, y = -.286*w, -.241*h
    reserve(s, 'inspection window', x, y, .187*w, .128)
    control_ring(s, x, y, .187*w, .128, .011, .015, .036)
    s.box('Inspection glass', 'seal', x, y, .022, .187*w-.014, .114, .012, .002)
    for i in (-1, 0, 1):
        s.box('Point', 'cove', x+i*.042, y+.022, .032, .015, .026, .009, .002)
    rockers(s, -.063*w, .234*h, .193*w, .219*h, 2)
    rockers(s, -.44*w, 0, .077*w, .67*h, 2)


def slot(s, x, y, length, lights):
    reserve(s, 'recess', x, y, length, .075)
    control_ring(s, x, y, length, .075, .009, .015, .032)
    s.box('Inspection glass', 'seal', x, y, .023, length-.012, .063, .011, .002)
    for offset in lights:
        s.box('Jewel', 'cove', x+offset*length, y, .029, .017, .024, .004, .001)


def key(s, x, y):
    reserve(s, 'ochre key', x, y, .093, .099)
    s.box('Seat', 'iron', x, y, .021, .093, .099, .015, .003)
    s.box('Ochre key', 'reserve', x, y, .032, .077, .082, .012, .003)
    if s.chart:
        s.box('Amber index', 'lamp', x, y+.018, .039, .052, .012, .004, .001)


def wing_end_board(s, w, h):
    """Short return with a separate indicator rail and two staggered slots."""
    slot(s, -.27*w, .345*h, .396*w, (-.4, -.36))
    slot(s, .052*w, .345*h, .223*w, (.08, .17, .31, .4))
    trim_slides(s, -.389*w, -.15*h, 4, .51*h)
    if s.chart:
        reserve(s, 'return indicators', -.252*w, -.029*h, .149, .176)
        control_ring(s, -.252*w, -.029*h, .149, .176, .01, .014, .036)
        s.box('Recess', 'seal', -.252*w, -.029*h, .023, .131, .158, .012, .003)
        chart_pair(s, -.252*w, .006*h)
        for i in (-1, 0, 1):
            s.box('Signal', 'cove', -.252*w+.034*i, -.106*h, .031, .016, .022, .008, .002)
    else:
        readout(s, -.252*w, -.029*h, .112*w)
    slot(s, -.252*w, -.32*h, .125*w, ())
    rockers(s, .026*w, .105*h, .264*w, .176*h, 8)
    slot(s, .068*w, -.121*h, .19*w, ())
    slot(s, .081*w, -.348*h, .166*w, (-.38,))
    key(s, -.079*w, -.29*h)
    trim_slides(s, .333*w, 0, 2, .69*h)
    rockers(s, .239*w, .133*h, .063*w, .273*h, 2)
    rockers(s, .429*w, -.152*h, .079*w, .38*h, 2)


def shared_board(s, w, h):
    """The pilot divider carries a narrow dual register and transverse trim keys."""
    x = .225*w
    reserve(s, 'twin register', x, 0, .14, .9*h)
    control_ring(s, x, 0, .14, .90*h, .007, .014, .035)
    s.box('Glass', 'seal', x, 0, .023, .13, .90*h-.009, .014, .002)
    s.box('Centre rail', 'rim', x, .084*h, .031, .003, .692*h, .007, 0)
    for y in (-.26, -.342):
        s.box('Divider', 'alloy', x, y*h, .032, .13, .005, .008, 0)
    chart_pair(s, x, .086*h)
    for side in (-1, 1):
        u = x+side*.029
        s.box('Key', 'bone', u, -.196*h, .035, .031, .033, .014, .002)
        s.box('Witness', 'cove', u, -.055*h, .033, .015, .013, .008, .001)
        s.box('Paired bar', 'alarm', x, -.39*h+side*.010, .034, .051, .007, .009, 0)
        for y in (.349, -.30):
            s.box('Pilot', 'cove', x+.029, y*h+side*.009, .033, .016, .008, .008, 0)

    # Three upright slots, then two short keys and a bank of four.
    for i in range(3):
        u = -.386*w+i*.157*w
        reserve(s, 'slot', u, .277*h, .13*w, .332*h)
        s.box('Slot lip', 'rim', u, .277*h, .019, .13*w, .332*h, .009, .002)
        s.box('Dark slot', 'seal', u, .277*h, .026, .13*w-.009, .332*h-.01, .009, .001)
    for y, count in ((.063, 2), (-.222, 4)):
        for i in range(count):
            u, v = -.299*w, y*h-.021*i
            reserve(s, 'transverse key', u, v, .294*w, .018)
            s.box('Key slot', 'rim', u, v, .021, .294*w, .018, .013, 0)
            s.box('Key', 'bone', u, v, .032, .294*w-.008, .014, .014, .002)
            if count == 4 and i < 2:
                s.box('Index', 'lamp', u+.014, v, .040, .041, .009, .004, 0)
            s.box('Stop', 'iron', -.102*w, v, .019, .009, .011, .009, 0)


def vent_board(s, w, h):
    # Two rows of openings either side of the three centre switches.
    for side in (-1, 1):
        y = side*h*.266
        control_ring(s, 0, y, w*.861, h*.302, .013, .015, .044, 'pearl')
        for d in (-1, 1):
            v = y+d*h*.059
            s.box('Vent throat', 'seal', 0, v, .018, w*.668, .042, .012, .002)
            s.box('Baffle', 'alloy', 0, v+.021, .027, w*.679, .009, .024, .002)
    rockers(s, 0, 0, .41*w, .083, 3)


def relay_board(s, w, h):
    readout(s, 0, .297*h, .78*w)
    rockers(s, .25*w, -.045*h, .35*w, .289*h, 2)
    for i in range(3):
        x = (i-1)*.256*w
        s.box('Latch bed', 'seal', x, -.322*h, .022, .217*w, .131, .013, .002)
        s.box('Latch', 'iron', x, -.373*h, .034, .179*w, .021, .018, .002)
    for i in (-1, 0, 1):
        s.box('Selector', 'pearl', -.177*w, i*.041, .022, .402*w, .033, .019, .003)


def panel(s, w, h, layout, *, mirror=False):
    """Rebuild the insert as removable plates on a common desk casting."""
    if mirror:
        s.frame @= Matrix.Diagonal((-1, 1, 1, 1))
    s.box('Mount', 'bakelite', 0, 0, -.007, w, h, .03, .006)
    control_ring(s, 0, 0, w-.004, h-.004, .017, .003, .032, 'rim')
    # Rolled edge on the operator side. Return it over the front of the
    # existing rake without extending into the knees or neighbouring lamps.
    a = -h/2
    s.profile('Palm rail', 'wine', [(a-.012, -.028), (a-.012, .021),
              (a, .038), (a+.029, .038), (a+.043, .024), (a+.043, -.017)],
              -.5*w+.004, .5*w-.004, .006, across=True)
    s.box('Polished arris', 'alloy', 0, a+.005, .036, w-.036, .009, .008, .002)
    w, h = w-.046, h-.081
    s.frame @= Matrix.Translation((0, .014, 0))
    enamel_face(s, w-.004, h, .016, .043, folded=True)
    for side in (-1, 1):
        s.box('Quarter turn', 'alloy', side*(w/2-.015), side*(h/2-.012),
              .017, .017, .015, .004, .001)
    s.panel_size = w, h
    s.controls = []
    layout(s, w, h)


def gallery(parent):
    task_lights(parent, 'WatchGallery')
    # Read each panel from its operator's seat. The port aft panel and
    # the short return have their own layouts. The return faces away
    # from the matching panel on the starboard wing.
    for x, y, yaw, width, layout in (
        (-.579, -4.657, -90, 1.735, chart_board),
        (-.577, -1.26, -90, 1.758, chart_course),
        (.358, -6.232, 90, 1.959, chart_course),
        (.358, -2.734, 90, 1.733, chart_course),
        (2.026, .563, 0, 1.447, wing_end_board),
        (3.086, 1.498, 180, 1.451, chart_course),
    ):
        desk_insert(station(parent, 'Plot board', x, y, .935, yaw, 23.96),
                    width-.012, .693, layout, layout == wing_end_board, chart=True)
    for x, y, yaw, width in ((-.604, -6.65, -90, .948), (-.604, -3.151, -90, .723),
                             (.383, -4.24, 90, .723), (.385, -.843, 90, .748)):
        surround(station(parent, 'Chart tube', x, y, .993, yaw, 37.6), width, .538, .023)
    for x, y, yaw in ((3.031, .563, 0), (2.079, 1.498, 180)):
        desk_insert(station(parent, 'Chart returns', x, y, .935, yaw, 23.96),
                    .406, .817, vent_board, False)
    for x, y, yaw in ((3.562, .517, 0), (1.55, 1.544, 180)):
        surround(station(parent, 'End tube', x, y, .984, yaw, 38.1), .49, .52, .022)


def task_lights(parent, name):
    """Three ribbed lenses, a recessed bed and a common lip against the sill."""
    for pose, pitch, length in desk_lamps(name):
        s = station(parent, 'Task light', *pose)
        width = 3*pitch+.017
        s.box('Bed', 'iron', 0, 0, -.004, width, length+.007, .02, .003)
        control_ring(s, 0, 0, width, length+.006, .013, .002, .014, 'alloy')
        flat = name == 'WatchGallery'
        for sign in (-1, 1):
            s.box('Spline', 'rim', sign*pitch/2, 0, .008, .007 if flat else .01,
                  length-.016, .011, .002)
        # The fluted jacket has its own UV along the slope. Keep its edge
        # just under the metal channel so a grazing view cannot see through.
        half = pitch/2-(.0032 if flat else .004)
        run = length/2-.012
        shoulder = .0138 if flat else .012
        edge = .002 if flat else .005
        ribs = [(-half, .004), (-half, .008), (-half+edge, shoulder),
                (0, .014), (half-edge, shoulder), (half, .008), (half, .004)]
        n = len(ribs)
        faces = [tuple(range(n)), tuple(range(n, 2*n))]
        faces += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
        for lane in (-1, 0, 1):
            points = [(lane*pitch+x, y, d) for y in (-run, run) for x, d in ribs]
            mesh = s.solid('Reeded glass', 'slat', points, faces, 0).data
            uv = mesh.uv_layers.active.data
            # The island uses flatter lenses. Keep the darker rolled edges
            # under the splines so the three panes read as one broad light.
            border = .055 if flat else 0
            for loop in mesh.loops:
                row, i = divmod(loop.vertex_index, n)
                uv[loop.index].uv = (border+row*(1-2*border), .5+(.49-border)*ribs[i][0]/half)
            for face in mesh.polygons:
                face.use_smooth = not flat


def desk_insert(s, width, height, layout, mirror, *, chart=False):
    # Match the low rake and relief of the pilot register. Keep each
    # complete switch mechanism rigid when mirroring it across the aisle.
    s.chart = chart
    s.frame @= Matrix.Diagonal((1, 1, .43 if chart else .53, 1))
    panel(s, width, height, layout, mirror=mirror)


def wings(parent):
    task_lights(parent, 'WatchWings')
    watch_glass(parent, wing=True)
    for side in (-1, 1):
        def wing(x, y, z, slope, side=side):
            return station(parent, 'Wing', .2436+side*(.2436-x), y, z, -side*78.31, slope)
        for x, y, width in ((-5.856, .647, 1.988), (-5.352, 3.081, 2.107),
                            (-4.832, 5.596, 2.155)):
            if y > 5 and side > 0:
                layout, mirrored = wing_end_board, False
            elif y > 5 or (y < 1 and side > 0):
                layout, mirrored = flight_board, side < 0
            else:
                layout, mirrored = course_board, side > 0
            desk_insert(wing(x, y, .821, 20.68), width-.006, .504, layout, mirrored)
        for x, y in ((-5.936, 1.902), (-5.42, 4.394)):
            # The tall end of this wedge already meets the window
            # opening. Only the vented foot fits below its clear sill.
            instrument_case(wing(x, y, 0, 0),
                            [(.181, .965), (.181, 1.04), (.203, 1.04),
                             (.253, .992), (.253, .977)], .233)
def pilot_board(s, w, h):
    """One cream panel per operator. X increases towards the window corner."""
    # The upper register divides into a short inboard pair and a long
    # canted strip. Leave the pale hand rest between the two slide banks.
    readout(s, -.431, .149, .092)
    control_ring(s, -.431, .149, .135, .15, .01, .014, .038)
    signal_bridge(s, -.056, .149, .585)
    switches(s, .114, -.101, .204, .272)
    trim_slides(s, -.415, -.112, 4, .224, graduated=True)
    trim_slides(s, -.09, -.112, 2, .224, graduated=True)
    signal_well(s, .339, .192, .482)
    rockers(s, .484, .135, .078, .182, 2)
    rotary(s, .484, -.041, -23)


def pilot_lamp(parent, side):
    """Twisted, clipped end of the desk measured on the five corners of object398."""
    s = Section(parent, 'Pilot task light')
    if side < 0:
        s.frame = Matrix.Translation((.4872, 0, 0)) @ Matrix.Diagonal((-1, 1, 1, 1))

    # Seat the two lenses on the same roll. The outer edge rises another
    # 39 mm at the palm rest, then turns in below the ledge at the far end.
    def point(u, t, d):
        bend = max(0, (t-.88)/.12)
        x = 1.821+u*(.274-.070*bend)
        return x, 16.275+.597*t, .744+.171*t+.039*u*(1-t)+.52*d

    def extrusion(name, mat, start, end, section, edge=0):
        steps = [start, *(t for t in (.25, .50, .75, .88) if start < t < end), end]
        vertices = [point(u, t, d) for t in steps for u, d in section]
        n = len(section)
        faces = [tuple(range(n)), tuple(range(len(vertices)-n, len(vertices)))]
        for i in range(0, len(vertices)-n, n):
            for j in range(n):
                a, b = i+j, i+(j+1)%n
                faces.append((a, b, b+n, a+n))
        return s.solid(name, mat, vertices, faces, edge).data, steps

    extrusion('Lamp shoe', 'iron', 0, 1, [(0, -.044), (0, .012), (1, .012), (1, -.044)])
    for u, width in ((0, .049), (.478, .044), (.951, .049)):
        extrusion('Lens channel', 'rim', 0, 1, [(u, .008), (u, .027),
                  (u+width, .027), (u+width, .008)], .002)
    for start, end in ((0, .039), (.961, 1)):
        extrusion('End clip', 'alloy', start, end, [(.04, .008), (.04, .03),
                  (.96, .03), (.96, .008)], .002)
    for centre in (.264, .736):
        ribs = [(-1, .009), (-1, .019), (-.92, .024), (-.65, .027),
                (0, .028), (.65, .027), (.92, .024), (1, .019), (1, .009)]
        mesh, steps = extrusion('Fluted glass', 'slat', .037, .963,
                                [(centre+u*.215, d) for u, d in ribs])
        uv = mesh.uv_layers.active.data
        for loop in mesh.loops:
            row, col = divmod(loop.vertex_index, len(ribs))
            uv[loop.index].uv = (steps[row], .5+.49*ribs[col][0])
        for face in mesh.polygons:
            face.use_smooth = True


def pilot_station(parent, side):
    # Use the same shallow casting for the two pilots and central register.
    # The sill rises about 30 mm towards the outboard end of each board.
    x = .2436+side*1.0164
    s = station(parent, 'Pilot controls', x, 16.588, .833, 0, 16)
    s.frame @= Matrix.Diagonal((1, 1, .53, 1))
    panel(s, 1.122, .61, pilot_board, mirror=side < 0)
    pilot_lamp(parent, side)


def pilot_register(parent):
    s = station(parent, 'Shared register', .2436, 16.588, .833, 0, 16)
    s.frame @= Matrix.Diagonal((1, 1, .53, 1))
    panel(s, .415, .61, shared_board)
    # Two pairs of shallow pressings in each wine strip on object541.
    # Keep the open hand rests between the three sets of controls.
    rail = Section(parent, 'Pilot rail')
    rail.profile('Sill fold', 'alloy', [(16.278, .69), (16.278, .741),
                 (16.882, .915), (16.882, .898), (16.312, .691)],
                 -1.334, 1.821, .004, across=True)
    for side in (-1, 1):
        x = .2436+side*.332
        s = station(parent, 'Pilot divider', x, 16.588, .833, 0, 16)
        s.box('Seat', 'bakelite', 0, -.008, -.005, .249, .613, .021, .004)
        s.box('Stamping', 'wine', 0, -.007, .004, .241, .608, .012, .005)
        for y in (-.145, .136):
            for dx in (-.053, .053):
                s.box('Land', 'oxide', dx, y, .01, .094, .258, .006, .003)
                s.box('Pressing', 'wine', dx, y, .013, .086, .249, .005, .002)
        for dx in (-.092, .092):
            s.box('Fixing', 'iron', dx, -.005, .011, .009, .009, .004, .001)


def divider(s, sign):
    """Burgundy divider with four shallow stamped pads between inserts."""
    x = sign*.616
    s.box('Cover', 'wine', x, 0, -.002, .229, .56, .023, .004)
    for i in (-1, 1):
        for j in (-1, 1):
            u, v = x+i*.048, j*.124
            s.box('Stamping', 'wine', u, v, .01, .084, .235, .009, .003)
            s.box('Stud', 'iron', u, j*.259, .01, .012, .012, .004, .001)


def forward(parent):
    task_lights(parent, 'WatchFlight')
    watch_glass(parent, wing=False)
    pilot_register(parent)
    for side in (-1, 1):
        def flight(x, y, z, slope, side=side):
            angle = 78.49 if slope else 78.28
            return station(parent, 'Flight', .2436+side*(.2436-x), y, z, -side*angle, slope)
        for x, y in ((-3.818, 9.879), (-3.461, 11.56), (-3.105, 13.24)):
            back = flight(x, y, 0, 0)
            end_caps(back, .342, [(.033, 1.014), (.117, 1.273), (.192, 1.273),
                                  (.251, 1.245), (.291, 1.2), (.313, 1.134), (.313, 1.033)])
            instrument_case(back,
                            [(.089, .94), (.089, 1.365), (.204, 1.365),
                             (.294, 1.324), (.359, 1.25), (.397, 1.151),
                             (.397, .959)], .342, .577)
        for x, y in ((-3.273, 9.765), (-2.597, 13.135)):
            layout = flight_board if y < 11 and side < 0 else course_board
            face = flight(x, y, .813, 20.4)
            for sign in (-1, 1):
                divider(face, sign)
            desk_insert(face, .992, .552, layout, layout == course_board and side < 0)
        for x, y in ((-3.454, 8.855), (-2.78, 12.226)):
            desk_insert(flight(x, y, .813, 20.4), .379, .552, relay_board, side > 0)
        pilot = .2436+side*.837
        back = station(parent, 'Pilot back', pilot, 17.036, 0, 0, 0)
        end_caps(back, .39, [(.112, 1.017), (.112, 1.231), (.216, 1.205),
                             (.284, 1.164), (.32, 1.1), (.32, 1.03)])
        instrument_case(back,
                        [(.013, .928), (.013, 1.404), (.124, 1.388),
                         (.27, 1.332), (.382, 1.25), (.446, 1.118),
                         (.446, .955)], .39, .625)
        pilot_station(parent, side)


class InstrumentTray:
    """Shallow removable cream panels. All controls are measured from the face."""

    def __init__(self, s, width, height, relief=1, *, finish='bone'):
        s.panel_size = width-.024, height-.026
        s.controls = []
        self.s = s
        self.relief = relief
        # Keep a dark seam under the enamel and fold the edge over the lip.
        s.box('Bedding', 'bakelite', 0, 0, -.003, width, height, .009, .002)
        enamel_face(s, width-.009, height-.009, .009*relief, .024, folded=True, finish=finish)
        for sign in (-1, 1):
            self.part('Fold', 'rim', 0, sign*(height/2-.009), width-.014, .006,
                      .008, .012, .001)

    def part(self, name, mat, x, y, w, h, bottom, top, edge=0):
        return self.s.box(name, mat, x, y, self.relief*(bottom+top)/2,
                          w, h, self.relief*(top-bottom), edge*self.relief)

    def keys(self, x, y, width, height, count, *, orange=False, toggles=False):
        reserve(self.s, 'keyway', x, y, width, height)
        pitch = width/count
        self.part('Keyway', 'iron', x, y, width, height, .008, .011, .001)
        for i in range(count):
            u = x+pitch*(i-(count-1)/2)
            top = .014 if i == 1 else .016
            self.part('Rocker', 'bone', u, y, pitch-.003, height-.004, .010, top, .0015)
            if toggles:
                self.part('Socket', 'iron', u, y, pitch*.52, height*.45, top-.001, top+.002)
                self.part('Tip', 'alloy', u, y-.05*height, pitch*.32, height*.25,
                          top+.001, top+.006)
            elif orange and i == count//2:
                self.part('Index', 'lamp', u, y, pitch-.004, height*.52, top-.001, top+.001)
            elif height > .035:
                self.part('Witness', 'alloy', u, y+.27*height, pitch*.42, .002, top-.001, top+.001)
                if height > .12:
                    # Shallow ridges on the finger end of the aft paddles.
                    for offset in (-.042, -.036, -.030):
                        self.part('Finger rib', 'alloy', u, y+offset, pitch*.56, .002,
                                  top-.001, top+.001, .0005)

    def window(self, x, y, w, h):
        reserve(self.s, 'register', x, y, w, h)
        lip = min(.004, w*.09, h*.11)
        control_ring(self.s, x, y, w, h, lip, .008*self.relief, .015*self.relief, 'rim')
        self.part('Dark insert', 'seal', x, y, w-lip, h-lip, .008, .012)

    def points(self, x, y, pitch, count, size):
        for i in range(count):
            self.part('Telltale', 'cove', x+pitch*(i-(count-1)/2), y,
                      size*.81, size*1.25, .011, .015)

    def ruby_pair(self, x, y, pitch, height):
        for side in (-1, 1):
            u = x+side*pitch*.5
            self.part('Ruby glass', 'alarm', u, y, pitch*.67, height, .011, .015)
            self.part('Filament', 'read', u+side*.13*pitch, y+.15*height,
                      pitch*.14, height*.28, .014, .016)
            self.part('Bridge', 'seal', u, y-.08*height, pitch*.55, .002, .014, .016)
            self.part('Base', 'lamp', u, y-.38*height, pitch*.46, .002, .014, .016)

    def register(self, x, y, w, h, hand):
        # Split the two long dark tracks just like the larger chart desk.
        self.window(x, y, w, h)
        u = x-hand*.09*w
        self.part('Guide', 'alloy', x+hand*.30*w, y, .004, h-.009, .011, .017)
        self.part('Shade', 'bone', u, y+.316*h, .77*w, .006, .011, .018)
        self.points(u, y+.218*h, w*.19, 3, min(.012, w*.11))

    def slots(self, x, y, w, h, count):
        reserve(self.s, 'slots', x, y, w, h)
        pitch = h/count
        for i in range(count):
            v = y+(i-(count-1)/2)*pitch
            self.part('Slot', 'seal', x, v, w, pitch-.005, .008, .010)
            self.part('Lower edge', 'alloy', x, v-pitch/2+.004, w, .004, .009, .014)
            for side in (-1, 1):
                self.part('Recessed paddle', 'iron', x+side*.218*w, v+.001, .39*w,
                          .44*pitch, .009, .012)

    def dial(self, x, y):
        reserve(self.s, 'dial', x, y, .028, .028)
        # Its spindle points out of the raked face, along local Z.
        for name, mat, r, lo, hi in (('Collar', 'iron', .014, .008, .014),
                                    ('Knob', 'iron', .010, .013, .024),
                                    ('Cap', 'alloy', .009, .023, .026)):
            circle = [(x+r*cos(i*tau/16), y+r*sin(i*tau/16)) for i in range(16)]
            self.s.solid(name, mat, [(u, v, d*self.relief) for d in (lo, hi) for u, v in circle],
                         [tuple(range(16)), tuple(range(16, 32)),
                          *((i, (i+1)%16, (i+1)%16+16, i+16) for i in range(16))], .001)
        self.part('Pointer', 'cove', x, y+.003, .003, .011, .025, .027)


def selector_pair(s, w, hand):
    """Mirrored grey switch plates under the rim at both ends of the well."""
    tray = InstrumentTray(s, w, .194, relief=.78, finish='alloy')
    u = hand*w
    tray.window(-.024*u, 0, .13*w, .146)
    tray.ruby_pair(-.024*u, .048, .043*w, .032)
    tray.points(-.05*u, -.055, 0, 1, .007)
    tray.points(-.05*u, -.028, 0, 1, .007)
    for sign in (-1, 1):
        for row in (.027, .055):
            tray.keys(.086*u, sign*row, .068*w, .025, 2, toggles=True)
        tray.keys(-.194*u, -.041+sign*.014, .16*w, .025, 4, toggles=True)
        v = sign*.042
        reserve(s, 'cover', -.389*u, v, .138*w, .064)
        tray.part('Gasket', 'iron', -.389*u, v, .138*w, .064, .008, .011)
        tray.part('Cover', 'bone', -.389*u, v, .138*w-.005, .059, .010, .014, .001)
    tray.keys(-.152*u, .036, .082*w, .064, 2)
    tray.keys(.18*u, 0, .059*w, .146, 1)
    tray.keys(.425*u, -.04, .071*w, .065, 2)
    for i in range(2):
        x = u*(.252+i*.069)
        tray.window(x, 0, .056*w, .146)
        tray.part('Slider', 'bone', x, .031+i*.008, .043*w, .061, .011, .020, .001)
        tray.part('Grip', 'rim', x, .009+i*.008, .044*w, .008, .019, .024)


def aft_watch(parent):
    # The measured face drops 139.6 mm across 300.8 mm of run.
    rake = atan2(.1396, .3008)/DEG
    s = station(parent, 'Aft controls', .2436, 9.612, -.3214, 180, rake)
    tray = InstrumentTray(s, .681, .329)
    tray.window(0, .095, .104, .092)
    tray.points(0, .114, .019, 3, .010)
    tray.part('Readout', 'iron', 0, .075, .074, .017, .011, .014)
    tray.slots(0, -.047, .095, .177, 3)
    for sign in (-1, 1):
        tray.register(sign*.111, 0, .106, .282, sign)
        x = sign*.298
        tray.window(x, 0, .059, .282)
        tray.part('Partition', 'bone', x, 0, .004, .275, .011, .019)
        tray.ruby_pair(x, .105, .024, .047)
        tray.keys(sign*.217, .072, .093, .132, 5)
        tray.keys(sign*.188, -.034, .036, .062, 2, toggles=True)
        tray.dial(sign*.188, -.099)
        for u in (.231, .25):
            reserve(s, 'index', sign*u, -.065, .012, .111)
            tray.part('Index stripe', 'lamp', sign*u, -.065, .009, .099, .008, .010)
        s.box('Cheek', 'oxide', sign*.346, 0, .001, .014, .329, .03, .004)
    s.box('Palm edge', 'wine', 0, -.17, .002, .706, .019, .035, .005)


def repeater(tray, width, height, hand, y=0):
    """One horizontal signal strip and the short selectors below the scale."""
    u = hand*width
    h = height
    v = y+.257*h
    tray.window(-.111*u, v, .72*width, .408*h)
    tray.ruby_pair(-.413*u, v, .043*width, .208*h)
    for k in (-.352, -.263):
        tray.part('Divider', 'bone', k*u, v, .004, .372*h, .011, .018)
    tray.points(-.307*u, v+.061*h, .038*width, 2, .008)
    for sign in (-1, 1):
        t = v+sign*.077*h
        tray.part('Scale tab', 'bone', -.224*u, t, width*.052, .093*h, .011, .017)
        tray.part('Scale', 'iron', .018*u, t-.025*h, .418*width, .003, .011, .014)
    tray.points(-.12*u, v+.081*h, 0, 1, .008)
    tray.points(.178*u, v+.081*h, .036*width, 2, .008)
    tray.register(.366*u, y, width*.207, h*.92, hand)
    tray.keys(-.318*u, y-.284*h, .142*width, h*.34, 4, orange=True)
    tray.keys(-.053*u, y-.284*h, .067*width, h*.34, 2)
    for k, count in ((-.436, 2), (-.074, 3)):
        tray.keys(k*u, y-.034*h, .033*count*width, h*.111, count, toggles=True)
    tray.slots(.125*u, y-.211*h, .226*width, h*.489, 3)


def bow_return(s, hand, relief):
    # Two rows fit below the amber screens. Keep a single face and
    # shallow switches beside the chair, with no raised lip between rows.
    tray = InstrumentTray(s, .627, .269, relief)
    repeater(tray, .627, .115, hand, -.061)
    tray.keys(-.242*hand, .061, .091, .103, 2)
    tray.window(-.091*hand, .084, .189, .057)
    tray.points(-.142*hand, .092, 0, 1, .009)
    tray.slots(-.091*hand, .031, .189, .038, 1)
    tray.keys(.061*hand, .086, .09, .057, 4)
    tray.keys(.061*hand, .031, .09, .036, 4, toggles=True)
    tray.keys(.157*hand, .061, .071, .103, 1)
    tray.window(.246*hand, .061, .081, .103)
    tray.ruby_pair(.246*hand, .089, .031, .023)


def fore_watch(parent):
    # The lower cream bank wraps three walls. Its end face is symmetric
    # about the ship's axis, with two louvres outboard of the signal wells.
    s = station(parent, 'Forward controls', .2436, 12.612, -.651, 0, 90)
    tray = InstrumentTray(s, 1.047, .269)
    tray.keys(0, .055, .203, .092, 7)
    tray.part('Index', 'lamp', 0, -.041, .012, .064, .008, .010)
    for side in (-1, 1):
        tray.keys(side*.078, -.026, .06, .05, 2, toggles=True)
        tray.dial(side*.078, -.081)
        tray.register(side*.211, 0, .163, .209, side)
        tray.window(side*.398, .062, .168, .083)
        tray.points(side*.398, .076, .038, 2, .012)
        tray.slots(side*.398, -.049, .167, .117, 3)
        selector_pair(station(parent, 'Bow selectors', .2436+side*.266, 12.612, -.122,
                              0, 90), .48, -side)
        for i, y in enumerate((11.637, 12.274)):
            bank = station(parent, 'Side controls', .2436+side*.533, y, -.651, -90*side, 90)
            # The bank beside the chair back sits almost flush to the lining.
            bow_return(bank, side if i else -side, 1 if i else .25)
        # Stop the quiet removable kick panels short of the console corners.
        for u in (.125, .383):
            s.box('Kick plate', 'liner', side*u, -.231, .001, .246, .18, .012, .003)
    s.box('Lower rail', 'rim', 0, -.137, .004, 1.041, .012, .016, .002)
    # The dark central foot pad on the original extends past the front pedestal.
    deck = Section(parent, 'Helm footing')
    deck.box('Foot pad', 'footing', .2436, 12.395, -.978, .336, .407, .012, .004)


def side_watch(parent):
    # The lower wall widens behind the seats. Follow the splay to the
    # mitred corners rather than letting the switches drift off the wall.
    for side in (-1, 1):
        for y in (10.028, 10.858):
            frame = station(parent, 'Under coaming', .2436+side*.536, y, -.122,
                            -side*90, 90)
            repeater(InstrumentTray(frame, .828, .201, .4, finish='alloy'), .828, .167, -side)
        for i in range(3):
            y = 9.747+i*.616
            x = .2436+side*(.9028+.015*(y-9.4325))
            strip = station(parent, 'Lower repeater', x, y, -.517, -side*90.858, 90)
            # The shoulder passage starts halfway along the middle plate.
            # Limit toggle projection there to 11 mm from the mounting plane.
            tray = InstrumentTray(strip, .614, .176, .5 if i == 1 else .6)
            repeater(tray, .614, .142, side if i == 1 else -side)
        joint = station(parent, 'Mitre', .2436+side*.714, 9.244, -.517, -side*135, 90)
        repeater(InstrumentTray(joint, .507, .176), .507, .142, -side)
        strip = station(parent, 'Stern repeater', .2436+side*.258, 9.055, -.517, 180, 90)
        repeater(InstrumentTray(strip, .515, .176), .515, .142, -side)
        surround(station(parent, 'Stern display', .2436+side*.3536, 9.059,
                         -.703, 180, 90), .3, .166, .012)


def helm(parent):
    aft_watch(parent)
    fore_watch(parent)
    side_watch(parent)
    # The well has vertical signal bays above the sloped controls. Leave
    # the recess on the port side open and the illuminated faces intact.
    for side in (-1, 1):
        yaw = -90*side
        x = .244+side*.535
        for y in (11.614, 12.315):
            surround(station(parent, 'Inset', x, y, -.354, yaw, 90), .502, .222, .017)
        for y in (9.851, 10.658):
            u = .244+side*(.905 if y < 10 else .917)
            surround(station(parent, 'Low inset', u, y, -.791, yaw, 90),
                     .753, .23, .014)
        selector_pair(station(parent, 'Aft selectors', .2436+side*.177, 9.422, -.122,
                              180, 90), .321, side)
    for x in (-.022, .51):
        surround(station(parent, 'Bow inset', x, 12.61, -.354, 0, 90),
                 .413, .205, .014)
    surround(station(parent, 'Upper display', .244, 9.572, .248, 0, 53), .695, .455, .019)


ASSEMBLIES = [('WatchChair', standard), ('WellChair', recessed),
              ('WellChairFore', recessed_fore),
              ('WatchGallery', gallery), ('WatchWings', wings),
              ('WatchFlight', forward), ('WatchHelm', helm)]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'BridgeWatch.blend', ASSEMBLIES)
    elif args[1:] != ['--export-only']:
        raise ValueError('Supply a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=.19)
