"""Endar Spire crew quarters. Room-local dimensions, original display artwork."""
import numpy as np

from kit import Kit, surface
from hull import CX, PORT_BAYS


def chairs():
    """Compact swivel seats, in prop space. Retain the original object bearings."""
    kit = Kit()
    box = kit.box
    box('rs_iron', (0, 0, .033), (.42, .399, .083), .038)
    box('rs_rim', (0, 0, .078), (.363, .329, .042), .019)
    box('rs_seal', (0, 0, .133), (.212, .206, .094), .044)
    box('rs_rim', (0, 0, .227), (.14, .137, .201), .063)
    box('rs_iron', (0, 0, .308), (.215, .2, .11), .045)
    box('rs_hull', (-.006, 0, .379), (.464, .426, .094), .042)
    box('rs_claret', (-.019, 0, .454), (.432, .409, .098), .045)
    box('rs_iron', (.171, 0, .561), (.087, .298, .417), .038, roll=.085)
    box('rs_hull', (.188, 0, .811), (.075, .431, .42), .037, roll=.085)
    for i in (-1, 0, 1):
        box('rs_claret', (.123+.011*i, 0, .802+.127*i), (.084, .389, .131), .034, roll=.085)
    box('rs_oxide', (.231, 0, .882), (.021, .409, .058), .009, roll=.085)
    box('rs_seal', (.223, 0, .763), (.016, .194, .048), .007, roll=.085)
    return chair_prop(kit)


def chair_prop(kit):
    return dict(template='plc_chair2', anchors=[[-3.856, 6.856, -1.27], [3.254, 6.936, -1.28],
                                               [-.256, 7.306, -1.28]],
                surfaces=[surface(part) for part in kit.collect()])


def displays():
    """Two amber diagnostic displays and one inset control pad."""
    y, x = np.indices((384, 640))
    u, v = (x-244)/165, (y-192)/165
    r = np.hypot(u, v)
    a = np.arctan2(v, u)
    grid = (x % 32 < 2) | (y % 32 < 2)
    line = (x > 455) & (x < 586) & (y > 56) & (y < 330)
    bars = line & (y % 18 < 8) & ((x-455) < 71+58*np.sin(y//18*4.5))
    edge = (abs(x-320) < 290) & (abs(y-192) < 163)
    trim = edge & ((abs(x-320) > 286) | (abs(y-192) > 159))
    header = (x > 64) & (x < 250) & (x % 14 < 10) & (y > 32) & (y < 46)
    base = (23 + 49*np.exp(-r*r) + 15*grid + 109*(trim | bars | header)
            + 130*((x > 427) & (x < 432) & edge))
    ticks = (r > .69) & (r < .83) & (np.cos(a*48) > .73)
    radar = ((abs(r-.865) < .013) | (abs(r-.628) < .009) | ticks
             | ((abs(v) < .006) & (r < 1)) | ((abs(u) < .006) & (r < 1))
             | (abs(np.hypot(u-.36, v+.2)-.065) < .02)
             | ((abs(u-.35*v) < .017) & (v > -.16) & (r < .83)))
    wave = np.cos(9*u) * np.exp(-np.square(u*2)) + .21*np.sin(27*u)
    scope = (abs(u) < 1) & (abs(v) < .83) & (
        (abs(v-.57*wave) < .022) | (abs(abs(v)-.79) < .01)
        | ((x % 16 < 5) & (v < -.58) & (v > -.70+.05*np.sin(12*u)))
        | ((y % 24 < 2) & (abs(u) > .84)))
    keys = (x % 80 > 7) & (x % 80 < 73) & (y % 96 > 9) & (y % 96 < 86)
    lights = ((x//80)*17 + (y//96)*31) % 7
    codes = np.array([[96, 107, 113], [57, 69, 79], [236, 130, 45], [39, 46, 45],
                      [131, 198, 190], [40, 58, 69], [96, 98, 92]])
    result = {'rs_keys': 8 + codes[lights]*keys[..., None]}
    for name, mark in [('rs_radar', radar), ('rs_scope', scope)]:
        value = (base + mark*188)*(1-.16*(y % 4 == 0))
        result[name] = np.stack((value*1.4, value*.72, value*.19), -1)
    return result


def terminal(kit, side, custom):
    """Independent cowls, monitor glass, light strips and worktops."""
    box = kit.box
    # The original hood formed part of the pressure wall. Close its recess
    # before placing the instrument chassis and the outer light housing.
    box('rs_iron', (-.28+side*1.667, 8.275, -.04), (3.327, .161, 2.51), .019, step=.32)
    box('rs_hull', (-.28+side*1.65, 8.167, .367), (3.252, .109, 2.022), .045)
    if not custom:
        desk(kit, side)
    backlights(kit, side)


def desk(kit, side):
    box = kit.box
    x = -.28 + side*.854
    outer = x + side*1.068
    box('rs_iron', (x, 8.168, -.135), (1.074, .296, 2.08), .069)
    box('rs_hull', (x, 8.02, -.119), (.992, .186, 1.994), .058)
    box('rs_oxide', (x, 7.95, -.055), (.932, .159, .844), .052)
    box('rs_rim', (x, 7.886, -.041), (.883, .126, .681), .059)
    box('rs_seal', (x, 7.834, -.041), (.803, .084, .60), .037)
    # Orient the artwork toward the aisle, which lies along -Y.
    def display_uv(p):
        return .5 + (p[..., [0, 2]] - [x, -.041])/[.682, .428]*.98
    box('rs_scope' if side < 0 else 'rs_radar', (x, 7.789, -.041),
        (.682, .023, .428), .01, mapping=display_uv)
    for i in range(5):
        box('rs_lamp' if i == 0 else 'rs_iron', (x-.232+.069*i, 7.782, .211),
            (.049, .02, .017), .004)
    for s in (-1, 1):
        box('rs_iron', (x+s*.411, 7.856, .528), (.088, .195, .48), .036)
        box('rs_seal', (x+s*.411, 7.741, .525), (.038, .05, .28), .016)
        for i in range(3):
            box('rs_iron', (x+s*.382, 7.742, .424+.11*i), (.115, .077, .031), .011)

    # A broad curved hood casts over the matching return of the desk.
    center = x + side*.855
    def chamfer(p):
        p[..., 0] -= side*.32*np.maximum(0, p[..., 2])
        return p
    box('rs_seal', (center, 7.811, .781), (2.616, .787, .433), .092, warp=chamfer)
    box('rs_ruby', (center, 7.779, .923), (2.645, .83, .217), .073, warp=chamfer)
    box('rs_iron', (center, 7.417, .716), (2.513, .18, .22), .055)
    box('rs_rim', (center, 7.393, .623), (2.47, .155, .045), .018)
    box('rs_read', (center, 7.418, .588), (2.247, .109, .031), .014)
    for i in range(9):
        box('rs_seal', (center+side*(.268+i*.096), 7.325, .725),
            (.055, .023, .112), .009)
    box('rs_oxide', (center-side*.861, 7.33, .735), (.538, .048, .161), .017)
    for i in range(3):
        box('rs_read', (center+side*(-1.023+.098*i), 7.303, .734), (.055, .02, .052), .009)

    # Two welded surfaces. The outer section leaves the backlight visible.
    for name, z, w, h in [('rs_iron', -.645, 2.815, .14),
                           ('rs_rim', -.57, 2.85, .045), ('rs_deck', -.54, 2.816, .041)]:
        box(name, (center+side*.025, 6.994, z), (w-.078, 1.032, h), min(h*.41, .056))
    box('rs_iron', (x, 7.766, -.626), (1.047, .587, .163), .047)
    box('rs_deck', (x, 7.771, -.548), (1.04, .62, .063), .027)
    for s in (-1, 1):
        box('rs_seal', (center+s*1.275, 7.121, -.984), (.195, .711, .654), .048)
        box('rs_hull', (center+s*1.275, 7.049, -.988), (.167, .665, .556), .041)
    box('rs_seal', (center, 6.477, -.639), (2.496, .041, .062), .016)
    box('rs_led', (center, 6.45, -.643), (.571, .014, .021), .005)
    box('rs_iron', (outer, 7.165, -.51), (1.29, .462, .043), .017)
    for i in range(7):
        box('rs_seal', (outer+side*(i-3)*.146, 7.16, -.486), (.082, .365, .021), .008)
    box('rs_seal', (x, 7.189, -.474), (.773, .458, .129), .043, tilt=.12)
    def pad_uv(p):
        return .5 + (p[..., :2]-[x, 7.18])/[.58, .289]*.98
    box('rs_keys', (x, 7.18, -.399), (.58, .289, .018), .006, tilt=.12, mapping=pad_uv)
    for i in range(3):
        box('rs_ruby' if i == 0 else 'rs_hull', (x+side*.335, 7.07+.103*i, -.413+.012*i),
            (.056, .076, .04), .011)


def backlights(kit, side):
    box = kit.box
    # Segmented service recess and short horizontal light under the shelf.
    back = -.28+side*2.97
    box('rs_iron', (back, 8.179, .027), (3.097, .216, 2.378), .058)
    box('rs_hull', (back, 8.122, .283), (3.055, .205, 2.201), .061)
    box('rs_ruby', (back, 8.022, .156), (3.036, .092, .192), .031)
    for z, height, rows in ((-.347, .649, 3), (.795, 1.01, 5)):
        box('rs_rim', (back, 8.004, z), (2.86, .142, height), .057)
        box('rs_seal', (back, 7.953, z), (2.736, .126, height-.065), .056)
        for i in range(rows):
            width = 2.57 - .11*abs(i-rows//2)**2
            level = z+(i-rows//2)*.168
            box('rs_slat', (back, 7.905, level), (width, .055, .115), .019)
            # The end caps and guard rails fix the lenses to their backing.
            for sign in (-1, 1):
                box('rs_alloy', (back+sign*(width/2-.017), 7.878, level),
                    (.047, .041, .121), .007)
            box('rs_iron', (back, 7.888, level+.069), (width+.042, .061, .018), .006)
    # Worn identification plates and line switches.
    for i in range(5):
        dx = back + side*(.164+i*.219)
        box('rs_oxide', (dx, 7.972, .154), (.194, .026, .11), .012)
        box('rs_iron', (dx, 7.954, .154), (.104, .048, .052), .012)
        box('rs_lamp' if i==2 else 'rs_read', (dx, 7.929, .154), (.043, .012, .016), .005)

def bench(kit, side):
    """A quarter-circle banquette on the stock seat footprint."""
    cx, cy = -.269+side*.499, 1.686

    def curve(p, n):
        # A straight strip bent in plan. Rotate positions and normals together.
        u, v, z = np.moveaxis(p, -1, 0)
        a = u/2
        c, s = np.cos(a), np.sin(a)
        pos = np.stack((cx+side*v*s, cy+v*c, z), -1)
        nu, nv, nz = np.moveaxis(n, -1, 0)
        norm = np.stack((side*(nu*c+nv*s), -nu*s+nv*c, nz), -1)
        if side < 0:
            return pos[:, ::-1], norm[:, ::-1]
        return pos, norm

    def rail(mat, h, z, depth, radius, span=np.pi, mid=np.pi/2, bevel=.018):
        kit.box(mat, (mid, radius, z), (span, depth, h), bevel, .087, transform=curve)

    rail('rs_iron', .416, -1.114, .781, 1.814)
    rail('rs_seal', .112, -1.255, .848, 1.806)
    rail('rs_read', .022, -1.184, .834, 1.805)
    rail('rs_rim', .047, -.993, .919, 1.788)
    rail('rs_oxide', .149, -.946, .918, 1.788)
    rail('rs_iron', .697, -.655, .219, 2.142, bevel=.054)
    rail('rs_ruby', .438, -.594, .162, 2.17, bevel=.044)
    rail('rs_rim', .048, -.351, .261, 2.107)
    rail('rs_seal', .095, -.37, .193, 1.999, bevel=.031)
    for i in range(5):
        center = (i+.5)*np.pi/5
        rail('rs_claret', .137, -.845, .71, 1.69, .615, center, .055)
        rail('rs_claret', .499, -.593, .183, 1.996, .602, center, .063)
        # Two narrow piped seams pick out the rolled upholstery edge.
        for z in (-.391, -.773):
            rail('rs_oxide', .012, z, .021, 1.906, .562, center, .005)
        rail('rs_oxide', .009, -.825, .022, 1.339, .553, center, .004)
        rail('rs_rim', .316, -1.097, .033, 2.205, .038, center)
    for end in (.054, np.pi-.054):
        rail('rs_hull', .766, -.789, .273, 2.106, .126, end, .046)
        rail('rs_iron', .289, -1.04, .769, 1.751, .115, end)
        for i in range(3):
            rail('rs_alloy', .062, -1.111+.076*i, .627, 1.761, .135, end, .009)
            rail('rs_white', .032, -1.111+.076*i, .534, 1.761, .143, end, .005)
        rail('rs_read', .371, -.656, .11, 2.078, .137, end)


def hatch(kit):
    """Stationary pressure collar outside the game's moving hatch leaves."""
    box = kit.box
    cy = -1.522
    for side in (-1, 1):
        def arch(p, n):
            # The curved jambs stop at the level sill and lintel.
            x, radius, angle = np.moveaxis(p, -1, 0)
            a = angle/1.68
            c, s = np.cos(a), np.sin(a)
            pos = np.stack((x, cy+side*(1.21+radius*c), .084+radius*s), -1)
            nx, nr, na = np.moveaxis(n, -1, 0)
            norm = np.stack((nx, side*(nr*c-na*s), nr*s+na*c), -1)
            if side < 0:
                return pos[:, ::-1], norm[:, ::-1]
            return pos, norm

        def band(mat, x, radius, depth, width, span, mid=0., bevel=.014):
            box(mat, (x, radius, mid), (depth, width, span),
                bevel, .064, transform=arch)
        band('rs_iron', 4.957, 1.546, .177, .196, 3.89, bevel=.049)
        band('rs_rim', 4.871, 1.477, .064, .089, 3.927, bevel=.022)
        band('rs_oxide', 4.875, 1.611, .071, .086, 3.79)
        for i in range(-3, 4):
            mid = i*.512
            band('rs_hull', 4.838, 1.567, .087, .182, .49, mid, .027)
            if i in (-2, 0, 2):
                band('rs_seal', 4.782, 1.556, .043, .125, .411, mid)
                band('rs_white', 4.755, 1.556, .023, .064, .354, mid)
        for sign in (-1, 1):
            box('rs_iron', (4.913, cy+side*1.732, .093+sign*1.424),
                (.201, .572, .129), .047)
    box('rs_iron', (4.964, cy, 1.541), (.171, 3.488, .167), .045)
    box('rs_hull', (4.883, cy, 1.543), (.149, 3.432, .117), .037)
    box('rs_oxide', (4.804, cy, 1.543), (.077, .819, .118), .027)
    box('rs_read', (4.759, cy, 1.544), (.03, .46, .036), .013)
    for side in (-1, 1):
        for i in range(2):
            box('rs_rim', (4.659+.182*i, cy+side*1.056, -1.273),
                (.047, 1.933, .023), .007)
        box('rs_lamp', (4.693, cy+side*1.905, -1.264), (.127, .179, .023), .006)


def windows(kit):
    """Recessed liners on the port windows. Keep the locker side of the sill clear."""
    box = kit.box
    # Each opening follows the tumblehome of the hull. The face normal of
    # each strip turns with the local slope.
    def hull(p, n):
        x, y, z = np.moveaxis(p, -1, 0)
        slope = .25+1.05*(z-.58)
        tilt = np.arctan(slope)
        c, s = np.cos(tilt), np.sin(tilt)
        shell = -5.481 + .25*(z-.58) + .525*(z-.58)**2
        pos = np.stack((shell+x*c, y, z-x*s), -1)
        nx, ny, nz = np.moveaxis(n, -1, 0)
        return pos, np.stack((c*nx+s*nz, ny, -s*nx+c*nz), -1)
    for center in PORT_BAYS:
        # Return the liner to the glass. The forward pair sits 85 cm deeper
        # than the others, with the same opening at the inner surface.
        depth = 1.165 if center == PORT_BAYS[0] else .315

        def reveal(p, n):
            x, y, z = np.moveaxis(p, -1, 0)
            # Splay the opening toward the outer pane so the return never
            # masks the upper part of the view from a low berth.
            f = -x/depth
            z = z+.183*f*(z-.58)
            shell = -5.481+.25*(z-.58)+.525*(z-.58)**2
            y = y+.053*f*(y-center)
            q = np.stack((shell+x-.127*f*(z-.58), y, z), -1)
            dv, du = np.gradient(q, axis=(0, 1))
            normal = np.cross(du, dv)
            normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
            return q, normal

        for shift in (-1.594, 0, 1.594):
            box('rs_iron', (-depth/2, center+shift, 1.07),
                (depth+.054, .296 if shift == 0 else .163, 1.039), .012, .086, transform=reveal)
        for delta in (-.86, .86):
            y = center+delta
            for z in (.561, 1.556):
                box('rs_iron', (-depth/2, y, z), (depth+.065, 1.47, .067),
                    .012, .104, transform=reveal)
            for s in (-1, 1):
                box('rs_seal', (.03, y+s*.739, 1.07), (.081, .117, 1.006),
                    .027, .052, transform=hull)
                box('rs_rim', (.081, y+s*.767, 1.069), (.073, .064, 1.032),
                    .022, .052, transform=hull)
                box('rs_hull', (.114, y+s*.799, 1.062), (.092, .052, 1.07),
                    .012, .052, transform=hull)
                z = 1.066 + s*.505
                box('rs_seal', (.035, y, z), (.123, 1.505, .088), .026, transform=hull)
                box('rs_rim', (.098, y, z), (.092, 1.533, .041), .018, transform=hull)
            # Preserve the dark view outside, with a shielded sill light.
            box('rs_iron', (-5.416, y, .445), (.228, 1.578, .155), .044)
            box('rs_frame', (-5.393, y, .46), (.224, 1.452, .062), .015)
            box('rs_read', (-5.354, y, .36), (.082, .87, .016), .006)
            box('rs_seal', (-5.465, y, .235), (.175, 1.558, .216), .034)
            for i in range(4):
                box('rs_rim', (-5.372, y, .164+.046*i), (.048, 1.474, .019), .008)
        box('rs_iron', (.106, center, 1.066), (.123, .127, 1.074),
            .035, .052, transform=hull)
        box('rs_hull', (.168, center, 1.066), (.072, .074, 1.026),
            .026, .052, transform=hull)


def instruments(kit, custom):
    """A portable reader at one station and nested sample spools at the other."""
    def turn(p, n):
        s, c = np.sin(.26), np.cos(.26)
        r = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        return p @ r + [1.75, 6.764, -.519], n @ r

    box = kit.box
    box('rs_oxide', (0, 0, .023), (.529, .319, .047), .019, transform=turn)
    box('rs_iron', (0, 0, .047), (.512, .299, .031), .015, transform=turn)
    box('rs_seal', (-.034, 0, .064), (.402, .277, .018), .007, transform=turn)
    box('rs_scope', (-.034, 0, .072), (.359, .226, .009), .004,
        mapping=lambda p: .5+(p[..., :2]+[.034, 0])/[.373, .24], transform=turn)
    for i in range(3):
        box('rs_rim' if i else 'rs_led', (.208, (i-1)*.074, .066),
            (.036, .056, .016), .007, transform=turn)

    def lathe(mat, x, y, profile):
        a = np.linspace(0, 2*np.pi, 33)
        r, h = np.array(profile).T[..., None]
        p = np.stack(np.broadcast_arrays(x+r*np.cos(a), y+r*np.sin(a), h), -1)
        dr, dh = np.gradient(r, axis=0), np.gradient(h, axis=0)
        n = np.stack(np.broadcast_arrays(dh*np.cos(a), dh*np.sin(a), -dr), -1)
        n /= np.maximum(1e-8, np.linalg.norm(n, axis=-1, keepdims=True))
        uv = np.stack(np.broadcast_arrays(a/np.pi, h), -1)
        kit.grid(mat, p, n, uv)

    for x, y, h in [(-2.665, 6.677, .164), (-2.45, 6.739, .103), (-2.166, 6.692, .164)]:
        top = -.519+h
        lathe('rs_rim', x, y, [(.071,-.52), (.084,-.509), (.084,top-.009),
                                (.075,top), (.01,top), (.001,top-.01)])
        lathe('rs_oxide', x, y, [(.084,top-.079), (.087,top-.076), (.087,top-.023), (.084,top-.02)])
        lathe('rs_iron', x, y, [(.055,top), (.055,top+.009), (.047,top+.016), (.001,top+.016)])

    if custom:
        return
    # A bank of analog level controls on each desk.
    for side in (-1, 1):
        for i in range(-3, 4):
            x = -.28+side*(1.922+i*.146)
            y = 7.16+.117*np.cos(i*1.77+side)
            box('rs_rim', (x, y, -.456), (.094, .058, .04), .012)
            box('rs_lamp' if i == 2 else 'rs_bone', (x, y, -.435), (.046, .017, .007), .003)



def fit_cabin(kit, custom_stations=False, custom_seats=False, custom_openings=False):
    for side in (-1, 1):
        terminal(kit, side, custom_stations)
        if not custom_seats:
            bench(kit, side)
    if not custom_openings:
        hatch(kit)
        windows(kit)
    instruments(kit, custom_stations)


def practical_spill(p, n, ao, uv):
    """Short-range fill from the sill, header, collar and station lamps."""
    x,y,z = p.T
    # Approximate the exposed lengths of the six recessed lamps. Keep
    # reflected warmth below the glass and the cool return on the frame.
    along = np.minimum.reduce([abs(y-c) for c in PORT_BAYS])
    dy = np.maximum(abs(along-.86)-.534, 0)
    sill = np.exp(-((x+5.27)/.31)**2-((z-.33)/.194)**2-(dy/.17)**2)
    reveal = np.exp(-((x+5.03)/.71)**2-((z-1.07)/.66)**2
                    -(np.maximum(along-1.41,0)/.37)**2)
    # Evaluate distance to each lit segment along the curved pressure collar.
    u = abs(y+1.522)-1.21
    radius = np.hypot(u,z-.084)
    angle = np.arctan2(z-.084,u)
    gap = np.maximum(np.minimum.reduce([abs(angle-t) for t in (-.596,0,.596)])-.11,0)
    ring = np.exp(-((x-4.75)/.32)**2-((radius-1.554)/.228)**2-(gap/.17)**2)
    head = np.exp(-((x-4.56)/.49)**2-((z-1.61)/.31)**2
                  -(np.maximum(abs(y+1.522)-.375,0)/.36)**2)
    desk = np.exp(-((y-7.1)/.84)**2-((abs(x-CX)-1.69)/1.04)**2-((z+.23)/.81)**2)
    # The warm and cool ramps are mixed by irradiance in the room bake.
    # Limit fill inside contacts, especially between the heater blades.
    warm = .86*sill+.82*head+.20*desk
    cool = .63*ring+.41*reveal
    uv[:,0] += (cool+warm)*(.32+.68*ao)*(.76+.24*abs(n[:,0]))
    uv[:,1] += .21*cool-.62*warm
    return uv


def cabin_light(p, n, ao, light, warm):
    x, y, z = p.T
    # Keep the original blue fill in the aisle. Localized warmer pools come
    # from the display hoods and the recesses under the window rails.
    light += .21*np.clip((y-1.7)/2, 0, 1) * (.6-.4*n[:, 1])
    light += .12*np.abs(n[:, 0])
    for side in (-1, 1):
        task = np.exp(-.73*(x+.28-1.68*side)**2 - (y-7.26)**2 - .57*(z+.34)**2)
        warm += task * .56
        light += task * .37
        light += .18*np.exp(-((y+1.52-side*2.69)**2+(x-4.78)**2))
    light += .16*np.exp(-((y-2.55)**2)*.36)
    window = np.exp(-np.square(x+5.15)*1.8 - np.square(z-.48)*1.5)
    light += .37*window
    warm += .29*window*np.exp(-((z-.21)**2)*10)
    return np.column_stack(((.39+.61*ao) * light, .94 - 1.5*warm))
