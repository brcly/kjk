"""Endar Spire berth section. All dimensions are room-local metres."""
import argparse
from pathlib import Path

import numpy as np

from kit import Kit, add_meshes, export, style, surface, unit
from quarters import fit_cabin, cabin_light, displays, chairs, chair_prop, practical_spill
from hull import AFT, CX, FORE, HEIGHT, PORT_BAYS, RADIUS, build_hull, hull_light

# Albedo, roughness, metallic fraction, self-illumination.
PALETTE, EMITTERS = style(Path(__file__).with_name('styles') / 'republic.toml')

# The stock shell shares nodes across multiple bays. Require the complete
# set of triangle counts before replacing it. Keep the original glazing.
SECTION = dict(version=1, module="end_m01aa", room="m01aa_01a",
               low=[-7, -8, -2], high=[6, 9, 3],
               cuts=dict(plane02=6, plane18=6, plane19=6, object10=4, object3248=2,
                         object76=20, object3224=168, object3227=144, object3230=36,
                         object3231=12, object3232=76, mesh373=42, object3239=120,
                         object3240=24, object3244=18, object3246=16, object3250=6,
                         object3251=4, object3254=74, object3255=60, object3256=6,
                         object3260=24, object3261=32, object3270=64, object3271=24,
                         object3275=72, object3279=192, object3280=36, object47=246,
                         object52=48, object57=52, object69=24, object68=16,
                         object5013=116, object5015=36, object113=214, object3282=128,
                         object12=270, object5017=172, loft27=336, object07=76,
                         mesh05=28, mesh07=2, mesh13=8, mesh12=8, object102=12,
                         mesh374=28, mesh376=2, mesh377=8, mesh375=8, line01=14,
                         object3253=240, object115=110, object3245=220, object09=44,
                         object54=12, object3258=596, object05=170,
                         object3242=202, object3249=14))


def cloth(p):
    x, y, z = p.transpose(2, 0, 1)
    crest = np.sin(21*y + 3*np.cos(5*x)) + .5*np.cos(30*x + 13*y)
    z += .006*crest + .005*np.sin(11*x + 7*y) - .009*np.exp(-7*x*x)
    z += .005*np.cos(44*y + 8*x) * np.exp(-80*(np.abs(x)-.64)**2)
    return p


def tucked(p):
    """Shape the edges of the made bunk, leaving the scripted pose clear."""
    rest = p[..., 2].copy()
    cloth(p)
    x, y, z = p.transpose(2, 0, 1)
    # Compression gathers along the two sides. Each crease has a broad
    # shoulder and a narrower valley that fades out towards the sleeper.
    side = np.clip((abs(x)-.30)/.34,0,1)
    foot = np.clip((y-.37)/.47,0,1)
    for sign, pos, slope, width in [(-1,.17,-.58,.046), (1,.31,.53,.035),
                                     (-1,-.52,.33,.032), (1,-.24,-.82,.054),
                                     (-1,.64,.82,.031), (1,.69,-.48,.058)]:
        u = sign*x
        d = (y-pos-slope*(u-.64)-.035*np.sin(11*u))/width
        crest = .035*np.exp(-.26*d*d)-.045*np.exp(-1.82*(d-.35)**2)
        z += crest*side*(u>0)
    z += foot*(.009*np.sin(14*x+5*y)+.004*np.cos(26*x-13*y))
    d = np.minimum(.7075-abs(x),.94-abs(y))
    z -= .006*np.exp(-((d-.043)/.008)**2)
    z += .003*np.exp(-((d-.023)/.012)**2)
    # Leave at least 7 mm of loft above the liner in the deepest trough.
    z[:] = rest + .004*np.logaddexp((z-rest)/.004, -.023/.004)
    return p


def pillow(p):
    x, y, z = p.transpose(2, 0, 1)
    z += .055*np.cos(x*3)*np.cos(y*4) - .07*np.exp(-20*(x*x+y*y))
    z += .004*np.sin(44*x + 3*np.sin(7*y))
    return p


def pillow_case(p):
    """Gather the cloth at its seams, outside the original head contact."""
    pillow(p)
    x, y, z = p.transpose(2, 0, 1)
    a, b = .365-abs(x), .22-abs(y)
    d = np.minimum(a, b)
    free = np.clip((np.hypot(x/.168, y/.145)-1)*2,0,1)
    z += free*(.006*np.exp(-((d-.025)/.009)**2) - .005*np.exp(-((d-.04)/.007)**2))
    for sign in (-1,1):
        for end in (-1,1):
            # Narrow pleats fan in from each corner of the sewn case.
            u, v = .365-sign*x, .22-end*y
            for slope, offset in ((.54,.016),(1.23,-.019),(1.72,.009)):
                r = (v-slope*u+offset+.008*np.sin(u*44+sign))/.015
                z += free*np.exp(-42*(u*u+v*v))*(.010*np.exp(-.14*r*r)-.020*np.exp(-r*r))
    # Taper the corner pulls to zero on both centerlines.
    p[..., 0] += free*(x/.365)*(.004*np.sin(37*y+4*x)-.013*np.exp(-b*32))
    p[..., 1] += free*(y/.22)*(.005*np.sin(22*x+3*y)-.013*np.exp(-a*32))
    return p


def desk_contacts(data):
    """Refine the flat worktop under the headset and cup for vertex lighting."""
    x, y, z = data[:, :, :3].mean(axis=1).T
    # These coordinates precede the station's placement in the room.
    headset = (x > 1.19) & (x < 1.71) & (y < .51)
    drink = (x > 2.32) & (x < 2.85) & (y < .51)
    mask = (headset | drink) & (z > -.001) & (data[:, :, 5].min(axis=1) > .999)
    fine = data[mask]
    # The station export samples this planar patch every 4 cm. Subdivide
    # to 5 mm without moving its boundary, UVs or rolled edge normals.
    for _ in range(3):
        a, b, c = fine.transpose(1, 0, 2)
        ab, bc, ca = (a+b)*.5, (b+c)*.5, (c+a)*.5
        faces = [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        fine = np.concatenate([np.stack(row, axis=1) for row in faces])
    return np.concatenate([data[~mask], fine])


def refine_worktop(name, data):
    return desk_contacts(data) if name == 'rs_top' else data


def add_bedding(kit, path, x):
    add_meshes(kit, path, (x, -5.52, -.7655), ([-1.12, -1.30, -.48], [1.12, 1.78, .45]),
               {'rs_linen', 'rs_duvet'}, {'rs_linen', 'rs_duvet', 'rs_band'})


def berth(kit, x, side, bedding, integrated=False, polish=False):
    box = kit.box
    # The original sleeping surface is 0.50 m above the deck. Keep both
    # the upper surface and the footprint aligned to the opening scene.
    box('rs_iron', (x, -5.45, -1.203), (1.41, 2.91, .251), .045)
    box('rs_iron', (x, -5.42, -1.085), (1.53, 3.03, .085), .03)
    box('rs_white', (x, -5.39, -1.04), (1.555, 3.10, .045), .02)
    box('rs_oxide', (x, -5.37, -.99), (1.62, 3.17, .08), .033)
    def rail(p):
        # The enamel wraps over a rolled edge. Spread the upper/lower
        # returns into the UVs so they never sample a single line.
        u, v, h = (p-[x, -5.36, -.925]).transpose(2, 0, 1)
        d = np.minimum(.845-abs(u), 1.61-abs(v))
        return np.stack((u+v+.19*side, .5+h/.2+np.sign(h)*.135*d/(.08+d)), -1)
    box('rs_rail' if polish else 'rs_ruby', (x, -5.36, -.925), (1.69, 3.22, .142),
        .054, .09, mapping=rail if polish else None)
    box('rs_rim', (x, -5.36, -.854), (1.60, 3.13, .017), .007)
    def pad(p):
        return .5+(p[..., :2]-[x, -5.36])/[1.56, 3.09]
    box('rs_pad' if polish else 'rs_oxide', (x, -5.36, -.833), (1.56, 3.09, .038),
        .014, mapping=pad if polish else None)
    # Foot-end servicing access. Keep the channels behind their trim.
    box('rs_oxide', (x, -3.747, -.924), (.91, .021, .078), .01)
    for s in (-1, 1):
        box('rs_rim', (x+s*.51, -3.759, -.925), (.057, .04, .108), .014)
        kit.dial('rs_seal', x+s*.51, -3.737, -.92, .011, .007)
        for i in range(5):
            box('rs_seal', (x+s*(.22+i*.045), -3.733, -.925), (.025, .009, .04), .004)
    box('rs_read', (x, -3.733, -.925), (.20, .008, .012), .003)
    # The scripted pose on the +X berth needs a flat shoulder and head area.
    occupied = side == 1
    top = -.784 if occupied else -.71
    if occupied:
        box('rs_duvet', (x, -6.416, -.836), (1.4, .904, .062), .026, .08)
    else:
        box('rs_linen', (x, -5.52, -.811), (1.40, 2.71, .091), .023, .08)
    if not occupied and bedding is not None:
        add_bedding(kit, bedding, x)
    else:
        made = occupied and polish
        drape = tucked if made else cloth
        def binding(p):
            # Keep the topstitching on the face as the hem rolls over.
            return .5 + (p[..., :2] - [x, -5.05]) / [1.415, 1.88]
        box('rs_issue' if made else 'rs_duvet', (x, -5.05, top-.037),
            (1.415, 1.88, .074), .034, .012 if made else .035,
            warp=drape, mapping=binding if made else None)
        if not occupied:
            box('rs_duvet', (x, -5.945, -.717), (1.39, .235, .099), .044, .025, warp=cloth)
        for y, width in [(-4.29, .054), (-4.36, .019)]:
            def trim(p):
                p[..., 1] += y + 5.05
                return drape(p)
            box('rs_band', (x, -5.05, top+.001), (1.31 if made else 1.35, width, .008),
                .003, .009 if made else .025, warp=trim)
        if made:
            def case_uv(p):
                return .5+(p[..., :2]-[x-.048, -6.557])/[.73, .44]
            box('rs_pillow', (x-.048, -6.557, -.802), (.73, .44, .082), .04, .006,
                warp=pillow_case, mapping=case_uv)
        elif occupied:
            box('rs_linen', (x-.048, -6.557, -.802), (.73, .44, .082), .04, .034, warp=pillow)
        else:
            box('rs_linen', (x, -6.43, -.681), (1.09, .57, .182), .085, .034, .13, pillow)
    if integrated:
        return
    # Head rail, warm task lighting and small, individually framed switches.
    box('rs_oxide', (x, -6.965, -.39), (1.65, .164, .88), .06)
    for i in range(-3, 4):
        box('rs_iron', (x+i*.201, -6.87, -.397), (.192, .075, .722), .027)
    # Stop at the cable chase rather than crossing its raised covers.
    box('rs_ruby', (x+side*.109, -6.91, .018), (1.482, .279, .093), .029)
    box('rs_read', (x, -6.801, -.035), (1.15, .047, .024), .011)
    box('rs_seal', (x+side*.69, -6.814, -.235), (.109, .05, .248), .016)
    for i, name in enumerate(('rs_lamp', 'rs_rim', 'rs_led')):
        kit.dial(name, x+side*.69, -6.781, -.158-i*.073, .021, .018)


def light_bank(kit, x, side):
    box = kit.box
    # Each fin has depth, a shadowed underside and its own pale lip.
    box('rs_iron', (x, -6.94, .735), (2.84, .196, 1.32), .091)
    box('rs_hull', (x, -6.866, .735), (2.777, .195, 1.256), .091)
    box('rs_rim', (x, -6.818, .735), (2.564, .164, 1.118), .079)
    box('rs_seal', (x, -6.777, .735), (2.507, .162, 1.071), .072)
    for row in range(5):
        z = .735 + (row-2)*.19
        width = 2.335 - (.084 if row in (0, 4) else 0)
        box('rs_slat', (x, -6.707, z), (width, .066, .125), .018)
        box('rs_alloy', (x, -6.663, z+.083), (width+.043, .121, .024), .009, tilt=.095)
        for end in (-1, 1):
            box('rs_rim', (x+end*(width/2-.027), -6.672, z), (.032, .034, .126), .005)
        for s in (-1, 1):
            box('rs_iron', (x+s*(width*.5+.019), -6.67, z), (.055, .094, .117), .018)
    for s in (-1, 1):
        for z in (.235, 1.235):
            kit.dial('rs_iron', x+s*1.298, -6.758, z, .027, .017)
            kit.dial('rs_rim', x+s*1.298, -6.748, z, .017, .01)
    # Maintenance covers beside the lamps.
    x += side*1.68
    box('rs_iron', (x, -7.009, .721), (.51, .099, 1.26), .037)
    box('rs_hull', (x, -6.987, .721), (.48, .105, 1.227), .035)
    for i in range(6):
        box('rs_seal', (x, -6.929, 1.15-i*.056), (.29, .019, .035), .008)
        box('rs_rim', (x, -6.914, 1.166-i*.056), (.306, .035, .013), .005)
    box('rs_ruby', (x, -6.927, .349), (.483, .023, .086), .008)


def console(kit):
    box = kit.box
    x = -.28
    box('rs_hull', (x, -7.031, .12), (2.497, .099, 2.79), .04)
    box('rs_iron', (x, -6.84, .172), (1.38, .42, 2.42), .11)
    box('rs_hull', (x, -6.578, .18), (1.29, .281, 2.34), .102)
    box('rs_iron', (x, -6.392, .149), (.433, .168, 1.74), .066)
    box('rs_seal', (x, -6.331, .15), (.325, .121, 1.573), .051)
    box('rs_white', (x, -6.291, .151), (.196, .084, 1.466), .038)
    for z in (-.442, .745):
        box('rs_rim', (x, -6.256, z), (.34, .048, .024), .008)
    for s in (-1, 1):
        box('rs_bone', (x+s*.442, -6.427, .179), (.352, .132, 2.011), .055)
        for z in (-.144, .869):
            box('rs_iron', (x+s*.449, -6.353, z), (.165, .054, .244), .024)
            for i in range(3):
                box('rs_lamp' if i==0 else 'rs_seal', (x+s*.449, -6.32, z+.052-i*.052),
                    (.097, .022, .023), .008)
        # Narrow cable chase fills the gap between the spine and light bank.
        box('rs_oxide', (x+s*1.018, -6.946, .217), (.665, .121, 1.986), .042)
        for i in range(3):
            box('rs_hull', (x+s*(.78+i*.189), -6.832, .462), (.155, .17, 1.753), .049)
    box('rs_iron', (x, -6.476, 1.196), (.988, .234, .262), .049)
    for i in range(-7, 8):
        box('rs_seal', (x+i*.056, -6.346, 1.196), (.031, .035, .13), .014)
    # Console plinth tapers toward the deck, inside the existing footprint.
    box('rs_iron', (x, -5.864, -1.168), (1.61, 2.07, .326), .047)
    box('rs_hull', (x, -5.971, -.96), (1.556, 1.896, .318), .095)
    box('rs_rim', (x, -6.16, -.793), (1.593, 1.61, .071), .027)
    box('rs_hull', (x, -6.377, -.633), (1.698, 1.216, .397), .091)
    box('rs_iron', (x, -5.821, -.58), (1.504, .182, .32), .054)
    box('rs_seal', (x, -5.733, -.58), (1.424, .065, .256), .025)
    for i in range(-5, 6):
        mat = ('rs_led', 'rs_read', 'rs_lamp', 'rs_iron')[i%4]
        box(mat, (x+.045*i, -5.689, -.576), (.027, .026, .095 if i%3 else .064), .009)
    for s in (-1, 1):
        for j in range(2):
            dx = x+s*(.382+j*.177)
            kit.dial('rs_rim', dx, -5.685, -.58, .078, .06)
            kit.dial('rs_iron', dx, -5.65, -.58, .059, .048)
            box('rs_read', (dx, -5.624, -.55), (.009, .012, .041), .003)
        box('rs_ruby', (x+s*.697, -5.072, -.954), (.105, .176, .211), .035)
    for j in range(12):
        box('rs_iron', (x+(j-5.5)*.078, -5.022, -.953), (.053, .034, .127), .012)
    box('rs_read', (x, -4.837, -1.107), (.758, .037, .026), .01)


def deck(kit):
    """Recessed deck plates and the sloped trim meeting the raised side strips."""
    box = kit.box
    x0, x1 = -3.335, 2.866
    y0, y1 = -5.304, 6.541
    middle = (x0+x1)/2
    width = x1-x0
    box('rs_seal', (middle, .61, -1.359), (6.31, 15.31, .062), step=.4)
    box('rs_deck', (middle, 7.425, -1.31), (6.298, 1.68, .07), .005)
    box('rs_rim', (middle, 6.565, -1.304), (6.28, .064, .021), .004, tilt=.79)
    box('rs_deck', (middle, -6.20, -1.31), (6.298, 1.72, .07), .005)
    box('rs_rim', (middle, -5.324, -1.304), (6.28, .064, .021), .004, tilt=-.79)
    for side in (-1, 1):
        box('rs_rim', (middle+side*(width*.5+.021), (y0+y1)*.5, -1.306),
            (.063, y1-y0, .02), .004, roll=-side*.79)
    for row in range(8):
        length = (y1-y0)/8
        y = y0 + (row+.5)*length
        for col in range(5):
            w = width/5
            x = middle + (col-2)*w
            # Use the full UV square on each cover. Alternate orientation to
            # vary wear while keeping the two lifting points aligned.
            mat = 'rs_access' if col == 2 and row in (1, 4, 6) else 'rs_plate'
            direction = 1 if (col+row)%2 else -1
            box(mat, (x, y, -1.348), (w-.009, length-.011, .062), .01, step=.092,
                mapping=lambda p: .5+direction*(p[..., :2]-[x, y])/[w-.009, length-.011])
            for side in (-1, 1):
                # Two flush lift points on each cover.
                dx = x + side*(w*.5-.115)
                dy = y + side*(length*.5-.103)
                box('rs_iron', (dx, dy, -1.318), (.113, .057, .006), .002)
                box('rs_seal', (dx, dy, -1.315), (.070, .021, .003), .001)
        for side in (-1, 1):
            dx = middle + side*(width*.5-.072)
            box('rs_iron', (dx, y, -1.318), (.087, length-.03, .008), .003)
            for i in range(12):
                box('rs_seal', (dx, y+(i-5.5)*.112, -1.314), (.049, .072, .004), .001)


def headwall_cabinets(kit, side):
    box = kit.box
    # Maintenance cabinets beneath the light banks.
    x = -.28 + side*3.883
    for s in (-1, 1):
        dx = x + s*.373
        box('rs_iron', (dx, -6.999, -.797), (.739, .124, .782), .049)
        box('rs_hull', (dx, -6.947, -.788), (.716, .091, .725), .043)
        box('rs_seal', (dx, -6.898, -.578), (.27, .023, .075), .011)
        box('rs_rim', (dx, -6.875, -.574), (.21, .035, .032), .014)
        for t in (-1, 1):
            kit.dial('rs_iron', dx+t*.279, -6.898, -1.066, .022, .012)
    box('rs_oxide', (x, -6.964, -.188), (1.61, .196, .533), .052)
    box('rs_ruby', (x, -6.892, -.188), (1.588, .109, .474), .049)
    for i in range(4):
        dx = x + (i-1.5)*.367
        box('rs_oxide', (dx, -6.832, -.193), (.316, .022, .196), .011)
        box('rs_ruby', (dx, -6.82, -.199), (.256, .016, .131), .007)
    box('rs_iron', (x, -6.949, -1.214), (1.639, .223, .195), .039)
    box('rs_white', (x, -6.843, -1.165), (.714, .028, .019), .008)
    # The upper edge follows the angle of the original vaulted ceiling.
    x = -.28 + side*3.026
    box('rs_iron', (x, -6.92, 1.475), (3.208, .304, .182), .044)
    box('rs_oxide', (x, -6.851, 1.48), (3.11, .22, .123), .028)
    for s in (-1, 1):
        box('rs_rim', (x+s*.928, -6.735, 1.476), (1.114, .017, .023), .006)
    # The continuous light tracks meet these brackets on the end wall.
    dx = -.28 + side*1.804
    box('rs_hull', (dx, -6.856, 1.666), (.337, .334, .655), .054)
    box('rs_ruby', (dx, -6.822, 1.663), (.351, .343, .127), .037)


def illumination(p, n, ao):
    # Store intensity and color temperature on a shared irradiance ramp.
    light = .31 + .18*n[:, 2] + .10*n[:, 1] + .14*(n[:, 0]+.1)**2
    warm = np.zeros(len(p))
    for x in (-2.177, 1.633):
        for source, strength, amber in [
                ((x, -6.42, .71), .85, False),
                ((x, -6.12, -.115), .41, True),
                ((x, -3.68, -1.09), .16, False),
                ((x, -4.33, 1.64), .84, False)]:
            delta = source-p
            irradiance = strength*np.maximum(0, (unit(delta)*n).sum(1)) / (.42+(delta*delta).sum(1))
            light += irradiance
            if amber:
                warm += irradiance
    # Give each low strip a return on the plinth and a narrow pool on
    # the deck. Measure from the edge of its rectangular diffuser.
    u = abs(abs(p[:, 0]-CX)-1.905)-.778
    v = abs(p[:, 1]+5.39)-1.55
    edge = np.hypot(u.clip(0), v.clip(0)) + np.minimum(0, np.maximum(u, v))
    strip = np.exp(-((edge+.027)/.119)**2-((p[:, 2]+1.04)/.115)**2)
    apron = np.exp(-((edge-.035)/.215)**2-((p[:, 2]+1.31)/.081)**2)
    light += 1.33*strip + .75*apron*n[:, 2].clip(0)
    # Grazing light along the radiused edges and the return below the task shelf.
    light += .36*np.maximum(0, n[:, 1]*n[:, 2]*2)**3
    light += .23*np.exp(-((p[:, 1]+6.8)**2 + (p[:, 2]-.64)**2)*1.1)
    light += .31*np.exp(-((p[:, 0]+.28)**2 + (p[:, 2]-.42)**2)*1.3)
    light += .24*np.maximum(0,-n[:, 2])*np.exp(-((p[:, 1]+5.2)**2)*.4)
    light += .095*np.maximum(0, -n[:, 2]) + .045*np.cos(p[:, 0]*2)
    light += .19*np.exp(-((p[:, 0]+.28)**2 + (p[:, 1]+4.45)**2)*1.6)
    return hull_light(p, n, ao, cabin_light(p, n, ao, light, warm))


def diagnostics():
    """Amber pulse trace and twin cyan load scales behind the console glass."""
    y, x = np.indices((384, 896))
    rgb = np.zeros((*x.shape, 3), dtype=float)
    amber, teal = (246, 156, 63), (93, 203, 203)
    rgb[:] = (8, 19, 23)
    screen = (x > 32) & (x < 864) & (y > 33) & (y < 351)
    rgb[screen & ((x % 36 < 2) | (y % 36 < 2))] = (17, 45, 48)
    rgb[screen & ((abs(y-192) > 153) | (abs(x-448) > 410))] = teal
    rgb[screen & (abs(y-79) < 2)] = teal
    rgb[(x < 257) & (x > 58) & (x % 17 < 12) & (abs(y-58) < 8)] = amber
    rgb[(x > 694) & (x < 843) & (x % 34 < 24) & (abs(y-58) < 7)] = teal
    t = ((x-71) % 167)-84
    wave = 188-79*np.exp(-(t/7)**2)+37*np.exp(-((t-10)/8)**2)-14*np.exp(-((t+34)/14)**2)
    trace = (x > 61) & (x < 560)
    rgb += (trace*np.exp(-((y-wave)/12)**2))[...,None] * [72, 39, 9]
    rgb[trace & (abs(y-wave) < 4)] = amber
    rgb[trace & (abs(y-275) < 6) & (x % 14 < 4)] = teal
    rgb[trace & (abs(y-307) < 9) & (x % 80 < 63)] = (74, 104, 103)
    for i, height in enumerate((167, 127, 193, 146, 94, 181)):
        bar = (abs(x-619-41*i) < 14) & (y < 311) & (y % 14 < 9)
        rgb[bar & (y > 102)] = (33, 56, 62)
        rgb[bar & (y > 311-height)] = amber if i == 4 else teal
    return rgb*(1-.18*(y % 4 == 0))[...,None]


def bulkhead_light(p, n, ao):
    """Soft bounce around the recessed lamps, in addition to direct light."""
    result = illumination(p, n, ao)
    x, y, z = p.T
    dx = abs(x-CX)
    depth = y-FORE
    casing = np.maximum(abs(dx-3.02)-1.19, 0)
    bank = np.exp(-(casing/.31)**2 - (np.maximum(abs(z-.735)-.37, 0)/.3)**2
                  - ((depth-.28)/.42)**2)
    column = np.exp(-(dx/.48)**2 - ((depth-.78)/.37)**2
                    - (np.maximum(abs(z-.78)-.49, 0)/.29)**2)
    task = np.exp(-(np.maximum(abs(dx-1.904)-.49, 0)/.39)**2
                  - ((depth-.34)/.69)**2 - ((z+.22)/.61)**2)
    # Grazing spill along the inside edges of the housings, and a warm
    # strip of light just under the shade on each padded headboard.
    ledge = np.exp(-(np.maximum(abs(dx-1.904)-.5, 0)/.19)**2
                   - ((depth-.19)/.16)**2 - ((z+.122)/.22)**2)
    lip = np.exp(-((dx-.22)/.18)**2 - ((depth-.72)/.21)**2
                 - (np.maximum(abs(z-.78)-.55, 0)/.14)**2)
    # Each glass edge softly lights the adjacent blade and the sockets.
    # Keep the short-range spill on the cassette, away from the bedding.
    spill = np.zeros_like(dx)
    for i, end in enumerate((4.321, 4.301, 4.227, 4.079)):
        if i == 2:
            # The spare berth has one unpowered tube.
            active = x > CX
        else:
            active = 1.
        along = np.maximum(np.maximum(1.773-dx, dx-end+.033), 0)
        above = np.maximum(abs(z-(.399+.227*i))-.068, 0)
        spill += active*np.exp(-((along/.109)**2+(above/.073)**2+((depth-.243)/.132)**2))
    result[:, 0] += spill*(.58+.48*ao)
    result[:, 1] += .38*spill
    result[:, 0] += (.69*bank+.42*column+.58*task+1.12*ledge+.51*lip)*(.30+.70*ao)
    result[:, 1] += .24*bank+.18*column-.46*task-.76*ledge
    return result


def baked_maps(path, name, shape):
    with np.load(path, allow_pickle=False) as data:
        maps = {suffix: data[name+suffix] for suffix in ('', '_n', '_rm')}
    for pixels in maps.values():
        if pixels.dtype != np.uint8 or pixels.shape != (*shape, 3):
            raise ValueError(f'Invalid Cycles {name} map in {path}')
    return maps


def install_finish(finishes, palette, name, path, shape):
    maps = baked_maps(path, name, shape)
    finishes[name] = maps
    color = maps[''].mean(axis=(0, 1))
    rough, metal, _ = maps['_rm'].mean(axis=(0, 1))/255
    palette[name] = (color, rough, metal, 0)


def add_seats(kit, source, palette, finishes):
    install_finish(finishes, palette, 'rs_hide', source/'hide.npz', (1536, 1536))
    palette['rs_welt'] = ((57, 72, 89), .55, 0, 0)
    required = {'rs_hide', 'rs_welt', 'rs_iron', 'rs_rim'}
    # Reject triangles spanning the aisle, even if their corners are outside it.
    benches = Kit()
    add_meshes(benches, source/'Banquettes.npz', (0, 0, 0),
               ([-2.79, -.001, -1.32], [2.79, 2.29, -.23]), required, palette)
    for name, p, n, uv, indices in benches.collect():
        x = p[indices, 0]
        if np.any((x.min(axis=1) < .4989) & (x.max(axis=1) > -.4989)):
            raise ValueError('Banquette geometry enters the center aisle')
        kit.groups[name].append((p+[-.269, 1.686, 0], n, uv, indices))
    chair = Kit()
    add_meshes(chair, source/'Swivel.npz', (0, 0, 0),
               ([-.24, -.218, -.01], [.255, .218, 1.03]), required, palette)
    return chair_prop(chair)


def add_lining(kit, path, palette):
    lining = Kit()
    add_meshes(lining, path, (0, 0, 0), ([-5.94, FORE-.18, -1.46], [5.12, AFT+.18, 2.32]),
               {'rs_locker', 'rs_kick', 'rs_white', 'rs_cove', 'rs_pearl', 'rs_belt'}, palette)
    for name, p, n, uv, indices in lining.collect():
        # Test triangle extents, including panels bridging the entire opening.
        tri = p[indices]
        lo, hi = tri.min(axis=1), tri.max(axis=1)
        if np.any((hi[:, 0] > 3.75) & (lo[:, 2] < 1.49)
                  & (lo[:, 1] < 1.35) & (hi[:, 1] > -4.395)):
            raise ValueError(f'{name} enters the hatch opening')
        kit.groups[name].append((p, n, uv, indices))


def add_structure(kit, folder, palette):
    """Keep the original walk planes and the full door sweep clear."""
    palette.update(rs_tread=((92,103,117), .42,.49,0),
                   rs_tread2=((90,101,115), .44,.49,0),
                   rs_tread3=((96,107,119), .40,.49,0),
                   rs_step=((99,109,120), .39,.49,0),
                   rs_aisle=((96,107,120), .37,.49,0),
                   rs_crossing=((100,110,123), .37,.49,0))
    for floor in (True, False):
        part = Kit()
        if floor:
            path = folder/'Deck.npz'
            bounds = ([-6.08, FORE-.14, -1.51], [5.54, AFT+.14, -1.097])
            required = {'rs_tread', 'rs_deck', 'rs_seal', 'rs_cove', 'rs_rim'}
        else:
            path = folder/'Arches.npz'
            bounds = ([-5.7, -3.23, -1.41], [5.12, 2.74, 2.25])
            required = {'rs_lens', 'rs_arch', 'rs_iron', 'rs_rim'}
        add_meshes(part, path, (0, 0, 0), bounds, required, palette)
        for name, p, n, uv, indices in part.collect():
            tri = p[indices]
            lo, hi = tri.min(axis=1), tri.max(axis=1)
            door = (hi[:, 0] > 3.86) & (lo[:, 1] < 1.45) & (hi[:, 1] > -4.493)
            if floor:
                center = ((hi[:, 0] > -3.303) & (lo[:, 0] < 2.834)
                          & (hi[:, 1] > -5.26) & (lo[:, 1] < 6.5))
                blocked = (door & (hi[:, 2] > -1.272)) | (center & (hi[:, 2] > -1.31))
            else:
                blocked = (door & (lo[:, 2] < 1.44)) | (
                    (lo[:, 0] < 3.81) & (hi[:, 0] > -4.37) & (lo[:, 2] < 1.415))
            if blocked.any():
                raise ValueError(f'{name} in {path} intrudes into the walkway or hatch')
            kit.groups[name].append((p, n, uv, indices))


def add_openings(kit, folder, palette):
    """Reject even a single long triangle across the door or a window."""
    for hatch in (True, False):
        part = Kit()
        if hatch:
            path = folder/'Collar.npz'
            bounds = ([4.05,-4.68,-1.42], [5.37,1.62,1.99])
            required = {'rs_seal','rs_lens','rs_hull','rs_frame','rs_lamp'}
        else:
            path = folder/'Windows.npz'
            bounds = ([-6.94,-7.22,.065], [-4.28,6.74,1.88])
            required = {'rs_rim','rs_read','rs_seal','rs_hull','rs_iron'}
        add_meshes(part, path, (0, 0, 0), bounds, required, palette)
        for name, p, n, uv, indices in part.collect():
            tri = p[indices]
            lo, hi = tri.min(axis=1), tri.max(axis=1)
            if hatch:
                # Distance from each projected triangle box to the axis
                # segment of the rounded opening, above the two sill rails.
                dy = np.maximum(0, np.maximum(lo[:,1]+.312,-2.732-hi[:,1]))
                dz = np.maximum(0, np.maximum(lo[:,2]-.084,.084-hi[:,2]))
                blocked = (hi[:,2] > -1.24) & (np.hypot(dy,dz) < 1.38)
            else:
                blocked = np.zeros(len(lo), dtype=bool)
                for center in PORT_BAYS:
                    for y in (center-.86, center+.86):
                        blocked |= ((hi[:,1] > y-.59) & (lo[:,1] < y+.59)
                                    & (hi[:,2] > .709) & (lo[:,2] < 1.405))
            if blocked.any():
                raise ValueError(f'{name} in {path} obstructs the clear opening')
            kit.groups[name].append((p, n, uv, indices))


def add_story(kit, folder, palette):
    """Keep dressing inside the spare berth, one bench pad and the near worktop."""
    palette.update(rs_canvas=((137, 134, 106), .87, 0, 0),
                   rs_web=((54, 57, 52), .81, 0, 0),
                   rs_signal=((211, 106, 50), .43, .14, 0),
                   rs_cobalt=((24, 56, 175), .37, .05, 0),
                   rs_crimson=((184, 30, 25), .37, .05, 0),
                   rs_chartreuse=((167, 162, 20), .37, .05, 0),
                   rs_ochre=((204, 145, 67), .38, .29, 0),
                   rs_caf=((64, 35, 17), .105, .12, 0))
    for name, low, high, materials in [
        ('BerthKit', [-2.78, -5.38, -.8], [-1.55, -4.43, -.22], {'rs_canvas', 'rs_web'}),
        ('Cards', [.62, 2.81, -.805], [1.31, 3.44, -.64],
         {'rs_chartreuse', 'rs_cobalt', 'rs_crimson', 'rs_bone'}),
        ('Watch', [.98, 6.50, -.5191], [2.6, 7.03, -.31], {'rs_signal', 'rs_caf'}),
    ]:
        add_meshes(kit, folder/(name+'.npz'), (0, 0, 0), (low, high), materials, palette)



def mechanisms(folder, palette):
    """Each collection uses metres in model space at rest. KJK supplies the pivots."""
    hatch = {'object01': 44, 'object02': 12, 'object03': 16, 'object04': 32,
             'mesh01': 38, 'mesh02': 42}
    locker = {'box18': 52, 'mesh03': 28}
    for template, model, anchor, nodes, bounds in [
        ('sw_door_test001', 'dor_lhr01', [5.414, -1.525, -1.32], hatch,
         ([-2.77, -.122, -.048], [2.77, .122, 2.853])),
        ('footlker001', 'plc_footlker', [-4.906, -.365, -1.1], locker,
         ([-.321, -.601, -.001], [.301, .601, .404])),
    ]:
        parts = {}
        for name, triangles in nodes.items():
            kit = Kit()
            required = 'rs_ruby' if name.startswith('object') else 'rs_iron'
            add_meshes(kit, folder/(name+'.npz'), (0, 0, 0), bounds, {required}, palette)
            surfaces = []
            for part in kit.collect():
                entry = surface(part)
                if glow := palette[part[0]][3]:
                    entry['glow'] = [glow]*3
                surfaces.append(entry)
            parts[name] = dict(triangles=triangles, surfaces=surfaces)
        yield dict(template=template, anchors=[anchor], rig=dict(model=model, parts=parts))



def inner_glazing():
    """Six clear, sloped sheets seated inside the flared port reveals."""
    panes = Kit()
    for center in PORT_BAYS:
        for offset in (-.86,.86):
            # The glazing spans the chord of the opening. Its edges extend
            # under the reveal so a side view cannot see a floating edge.
            z = np.linspace(.594,1.56,33)
            v = np.maximum(abs(z-1.077)-.35,0.)
            half = .61 + np.sqrt(np.maximum(.14**2-v*v,0.))
            y = center + offset + half[:,None]*np.linspace(-1,1,17)
            h = z[:,None]-.58
            x = -5.528+.484*h+.022*(h-.5)**2
            p = np.stack(np.broadcast_arrays(x,y,z[:,None]),-1)
            dz,dy = np.gradient(p,axis=(0,1))
            panes.grid('rs_pane',p,unit(np.cross(dy,dz)),p[...,1:])
    glass = surface(next(panes.collect()))
    # The original exterior and dust layer remain visible through this
    # additive pass. Keep the sheets out of shadow and reflection bakes.
    glass['glow'] = [.001]*3
    return glass


def build(out, baker, bedding=None, headwall=None, stations=None, worktop=None, seating=None,
          lining=None, structure=None, openings=None, polish=False, moving=None, story=None):
    if (stations is None) != (worktop is None):
        raise ValueError('Supply --stations and --worktop together')
    kit = Kit()
    palette = PALETTE.copy()
    artwork = displays()
    if headwall is None:
        console(kit)
    else:
        palette['rs_vitals'] = ((0, 0, 0), .3, 0, 1.18)
        palette['rs_escut'] = ((157, 166, 174), .427, .44, 0)
        artwork['rs_vitals'] = diagnostics()
        add_meshes(kit, headwall, (CX, FORE, 0), ([-4.65, -.04, -1.34], [4.65, 2.25, 2.02]),
                   {'rs_slat', 'rs_vitals', 'rs_hull', 'rs_ruby', 'rs_iron'}, palette)
    if structure is None:
        deck(kit)
    else:
        add_structure(kit, structure, palette)
    if lining is not None:
        add_lining(kit, lining, palette)
    if openings is not None:
        add_openings(kit, openings, palette)
    build_hull(kit, custom_lining=lining is not None, custom_structure=structure is not None,
               custom_openings=openings is not None)
    for side, x in ((-1, -2.177), (1, 1.633)):
        if headwall is None:
            headwall_cabinets(kit, side)
            light_bank(kit, -.28+side*2.946, side)
        berth(kit, x, side, bedding, integrated=headwall is not None, polish=polish)
    finishes = {}
    if stations is not None:
        install_finish(finishes, palette, 'rs_top', worktop, (768, 2048))
        add_meshes(kit, stations, (CX, 6.478, -.519),
                   ([-3.15, -.07, -.8], [3.15, 1.88, 1.57]),
                   {'rs_top', 'rs_radar', 'rs_scope', 'rs_read', 'rs_iron'}, palette,
                   refine=refine_worktop if story is not None else None)
    if story is not None:
        if bedding is None or seating is None or stations is None:
            raise ValueError('--story needs the Blender bedding, seating and workstations')
        add_story(kit, story, palette)
    prop = chairs() if seating is None else add_seats(kit, seating, palette, finishes)
    fit_cabin(kit, custom_stations=stations is not None, custom_seats=seating is not None,
              custom_openings=openings is not None)
    base_light = bulkhead_light if headwall is not None else illumination
    if polish:
        # Broad, cool enamel fields leave the rib paint and local task
        # lights legible even at the opening camera distance.
        palette.update(rs_cove=((154,198,218),.3,0,.83),
                       rs_issue=((78,91,101),.87,0,0),
                       rs_pillow=((89,127,199),.9,0,0),
                       rs_pad=((83,46,40),.65,0,0),
                       rs_rail=((138,50,44),.38,.14,0),
                       rs_pearl=((164,174,178),.45,.19,0),
                       rs_iron=((67,73,79),.445,.64,0),
                       rs_rim=((156,151,135),.36,.76,0),
                       rs_alloy=((111,120,124),.435,.55,0),
                       rs_frame=((94,39,38),.435,.16,0),
                       rs_lens=((216,237,248),.3,0,1.38),
                       rs_read=((255,182,104),.3,0,1.02))

    def light(p, n, ao):
        uv = base_light(p, n, ao)
        return practical_spill(p, n, ao, uv) if polish else uv
    # Probe origin and the inner hull envelope, in room-local metres.
    probe_box = ((CX, 0, .34), (CX-5.35, FORE-.12, -1.46), (CX+5.35, AFT+.12, 2.18))
    # Support planes touch the outermost station at each slope. Leave
    # clearance for the panel returns, measured along the plane normal.
    slopes = np.array([[.15, 1], [.81, 1], [1, .39], [1, -.48]])
    section = np.column_stack((RADIUS, HEIGHT-(probe_box[1][2]+probe_box[2][2])/2))
    limits = (slopes @ section.T).max(axis=1)+.05*np.linalg.norm(slopes, axis=1)
    sides = slopes/limits[:, None]
    furniture = [prop]
    if moving is not None:
        furniture.extend(mechanisms(moving, palette))
    covers = []
    if polish and openings is not None:
        covers.append(inner_glazing())
        palette['rs_pane'] = ((1,1,1),.09,0,.001)
        artwork['rs_pane'] = np.ones((16,16,3),dtype='uint8')
    manifest = dict(SECTION, furniture=furniture)
    if covers:
        # The trio on the port side of the exterior room, in passing order
        # from last to first. Follow its actual poses on the room clock.
        manifest['window_light'] = dict(
            model='m01aa_07b', nodes=['m','m01','m02'],
            center=[10.42, 22.2345+PORT_BAYS[1], 1.08],
            pitch=(PORT_BAYS[2]-PORT_BAYS[0])/2)
    export(kit, out, palette, light, manifest, baker, artwork,
           room_position=(15.7058, 22.2345, 0), probe_box=probe_box, probe_sides=sides,
           power=EMITTERS, local_density=polish, probe_size=256 if polish and structure is not None else 128,
           baked_finishes=finishes, polish=polish,
           floor_map=polish and structure is not None,
           covers=covers,
           pulse=((4.39, -1.522, 1.60), 4.35, (1.42, .092, .018), 2.85)
           if polish and openings is not None else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("baker", type=Path)
    parser.add_argument("--bedding", type=Path, help="Optional Blender export for the spare berth")
    parser.add_argument("--headwall", type=Path, help="Optional Blender export for the forward wall")
    parser.add_argument("--stations", type=Path, help="Blender export for both rear workstations")
    parser.add_argument("--worktop", type=Path, help="Cycles maps baked from the stations file")
    parser.add_argument("--seating", type=Path, help="Directory with Banquettes, Swivel and hide NPZs")
    parser.add_argument("--lining", type=Path, help="Blender ceiling and wall panel export")
    parser.add_argument("--structure", type=Path, help="Directory with Deck and Arches NPZs")
    parser.add_argument("--openings", type=Path, help="Directory with Collar and Windows NPZs")
    parser.add_argument("--moving", type=Path, help="Directory of hatch and locker node NPZs")
    parser.add_argument("--story", type=Path, help="Directory of BerthKit, Cards and Watch NPZs")
    parser.add_argument("--polish", action="store_true", help="Cabin finishes and localized lamp spill")
    args = parser.parse_args()
    build(args.out, args.baker.resolve(), args.bedding, args.headwall, args.stations,
          args.worktop, args.seating, args.lining, args.structure, args.openings, args.polish,
          args.moving, args.story)
