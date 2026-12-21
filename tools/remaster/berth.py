"""Endar Spire berth section. All dimensions are room-local metres."""
import argparse
from pathlib import Path

import numpy as np

from fixtures import CABIN_HATCH, LOCKER
from cabin_layout import (AISLE_HALF, BED_DEPTH_SCALE, BED_MOUTH, BENCH_ORIGIN,
                          DECK_X, DECK_Y, DECK_Z, DESK_Y, DESK_Z, INLAY_X, INLAY_Z,
                          LAMP_FACE, LAMP_START, PORT_INLAYS, SEAT_HALF_DEPTH, SEAT_PITCH,
                          SEAT_RADIUS, SEAT_ROLL, WALK_Z, lamp_tubes)
from kit import Kit, add_meshes, export, style, surface, unit
from quarters import fit_cabin, cabin_light, displays, chairs, chair_prop, practical_spill
from hull import (AFT, ARCH_BAYS, CX, FORE, HEIGHT, PORT_BAYS, RADIUS,
                  build_hull, hull_light, locker_banks, locker_section)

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


def desk_contacts(data, story):
    """Sample near the actual props, including the thin lead across the elbow."""
    x, y, z = data[:, :, :3].mean(axis=1).T
    skin = (z > -.001) & (data[:, :, 5].min(axis=1) > .999)
    # Use the low points of the evaluated export in desk coordinates. Keep
    # the fine samples close to the wire instead of filling its whole loop.
    with np.load(story/'Watch.npz', allow_pickle=False) as parts:
        p = np.concatenate([a[:, :, :3] for a in parts.values()]).reshape(-1, 3)
    contact = p[p[:, 2] < DESK_Z+.015, :2] - (CX, DESK_Y)
    near = np.zeros(len(data), dtype=bool)
    for a, b in np.unique(contact.round(2), axis=0):
        near |= (x-a)**2 + (y-b)**2 < .06**2
    near &= skin
    lids = (abs(x) > 1.79) & (abs(x) < 2.84) & (abs(y-.443) < .205)
    mask = lids & skin & ~near
    fine = data[mask]
    # Subdivide the contacts without moving the UVs or rolled edge normals.
    for _ in range(2):
        a, b, c = fine.transpose(1, 0, 2)
        ab, bc, ca = (a+b)*.5, (b+c)*.5, (c+a)*.5
        faces = [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        fine = np.concatenate([np.stack(row, axis=1) for row in faces])
    return np.concatenate([data[~(mask | near)], fine, light_samples(data[near], .009)])


def check_station_fit(name, data):
    """Validate the evaluated Blender triangles in station-local coordinates."""
    p = data[:, :, :3]
    lo, hi = p.min(axis=1), p.max(axis=1)
    def keep_clear(label, start, end):
        if ((hi > start).all(axis=1) & (lo < end).all(axis=1)).any():
            raise ValueError(f'{name} obstructs {label}')

    keep_clear('middle chair', (-.395,-.1,-.8), (.395,1.58,.31))
    q = p.reshape(-1,3)
    for sign, label in ((-1,'port'), (1,'starboard')):
        def opening(what, x0, x1, y0, y1, z0, z1):
            a,b = (x0,x1) if sign > 0 else (-x1,-x0)
            keep_clear(f'{label} {what}', (a,y0,z0), (b,y1,z1))

        opening('chair', 3.015,4.28,-.1,1.4,-.8,.48)
        opening('knee space', .56,2.95,.02,.94,-.8,-.13)
        opening('screen', .57,1.12,.1,1.67,.34,.69)
        opening('lower light', 1.91,3.74,1.80,2.18,-.59-DESK_Z,-.37-DESK_Z)
        # The dark case crosses in front of the upper bank. Keep the
        # recess behind the case and the two exposed margins clear.
        opening('upper light', 1.91,3.74,1.84,2.18,.29-DESK_Z,1.15-DESK_Z)
        opening('upper end', 3.02,3.74,1.70,2.18,.29-DESK_Z,1.15-DESK_Z)
        wing = q[q[:,0]*sign > 0] * (sign,1,1)
        if name == 'rs_umber':
            # The display glass begins at 1.6755. Leave 20–30 mm of reveal
            # on each mirrored casting without crowding the lamp row.
            bezel = wing[(abs(wing[:,0]-.8465)<.39) & (abs(wing[:,2]-.516)<.31)]
            if not len(bezel) or not .020 <= 1.6755-bezel[:,1].min() <= .030:
                raise ValueError(f'Check {label} screen recess')
        if name == 'rs_rim':
            for x,y in ((.85,1.421),(2.063,.443),(2.57,.443)):
                seat = wing[(abs(wing[:,0]-x)<.211) & (abs(wing[:,1]-y)<.16)]
                if not len(seat) or not .006 <= seat[:,2].max() <= .009:
                    raise ValueError(f'Check {label} access cover at {x}')
        if name == ('rs_scope' if sign < 0 else 'rs_radar'):
            if (not len(wing) or not np.allclose(wing.min(0), (.55,1.6755,.3215), atol=.004)
                    or not np.allclose(wing.max(0), (1.143,1.6965,.7105), atol=.004)):
                raise ValueError(f'Check {label} instrument glass')
        if name == 'rs_watchtube':
            for z in (-.55,-.412,.377,.611,.845,1.079):
                h = .117 if z > 0 else .069
                tube = wing[(abs(wing[:,2]+DESK_Z-z)<h) & (abs(wing[:,1]-2.193)<.009)]
                if not len(tube) or np.ptp(tube[:,0]) < 1.94 or np.ptp(tube[:,2]) < 2*h-.036:
                    raise ValueError(f'Missing {label} tube at {z}')
        if name == 'rs_top':
            if (not len(wing) or not np.allclose(wing.min(0), (.485,.06,-.009), atol=.004)
                    or not np.allclose(wing.max(0), (2.915,1.097,0), atol=.004)):
                raise ValueError(f'Check the curved {label} worktop')


def station_faces(name, data, story):
    """Sample the curved faces which aren't regular quads in the Blender export."""
    check_station_fit(name, data)
    if name not in ('rs_top','rs_umber','rs_bronze','rs_hull','rs_iron','rs_watchtube'):
        return data
    data = light_samples(data, .055 if name == 'rs_top' else .145)
    return desk_contacts(data, story) if story is not None and name == 'rs_top' else data


def light_samples(data, step):
    """Sample large faces between their shaded edges before the vertex bake."""
    done = []
    while len(data):
        p = data[:, :, :3]
        edges = np.sum((np.roll(p, -1, axis=1)-p)**2, axis=2)
        short = edges.max(axis=1) <= step**2
        done.append(data[short])
        if short.all():
            break
        longest = edges[~short].argmax(axis=1)
        split = data[~short]
        a,b,c = (split[np.arange(len(split)), (longest+i)%3] for i in range(3))
        mid = .5*(a+b)
        mid[:,3:6] = unit(mid[:,3:6])
        data = np.concatenate((np.stack((a,mid,c),1), np.stack((mid,b,c),1)))
    return np.concatenate(done)


def check_turnback(name, data):
    """The simulation can follow the rolled mattress edge below its top plane."""
    if name != 'rs_turnback':
        return data
    p = data[:, :, :3]
    q = abs(p + (0, 0, .0455)) - (.677, 1.332, .0225)
    gap = np.linalg.norm(np.maximum(q, 0), axis=2) - .023
    if gap.min() < -.0001 or gap.min() > .004 or abs(p[:, :, 0]).max() > .71:
        raise ValueError('Check the blanket against the rounded spare mattress')
    uv = data[:, :, 6:]
    if (not np.allclose(uv.min((0,1)), 0, atol=.001)
            or not np.allclose(uv.max((0,1)), 1, atol=.001)
            or p[uv[:, :, 1] < .1, 1].max() > -.2):
        raise ValueError('The light facing must turn back at the pillow end')
    return data


def add_bedding(kit, path, x, height):
    # Existing hand-edited studies use a repeating duvet and separate edging.
    with np.load(path, allow_pickle=False) as parts:
        cover = 'rs_turnback' if 'rs_turnback' in parts.files else 'rs_duvet'
    add_meshes(kit, path, (x, -5.52, height), ([-1.12, -1.30, -.48], [1.12, 1.78, .45]),
               {'rs_linen', cover}, {'rs_linen', cover, 'rs_band'}, refine=check_turnback)


def berth_frame(kit, x, side, hem):
    """Sweep the bed rail and the 101 mm stripe on object5015 together."""
    # The casting is broader at the foot than at the sides. Trace both
    # outlines counterclockwise, starting at the foot.
    def outline(half, head, foot, radius):
        arcs = []
        for i, (sx, sy) in enumerate(((1,1), (-1,1), (-1,-1), (1,-1))):
            centre = (sx*(half-radius), foot-radius if sy > 0 else head+radius)
            a = (i + np.linspace(0, 1, 10))*np.pi/2
            arc = np.column_stack((np.cos(a), np.sin(a)))
            arcs.append(centre + radius*arc)
        points, tangent = [], []
        for i, arc in enumerate(arcs):
            end = arcs[(i+1)%4][0]
            line = np.linspace(arc[-1], end, 32 if i%2 else 16, endpoint=False)
            points.extend(arc[:-1])
            points.extend(line)
            angles = (i + np.arange(9)/9)*np.pi/2
            tangent.extend(np.column_stack((-np.sin(angles), np.cos(angles))))
            tangent.extend([unit(end-arc[-1])]*len(line))
        return np.array(points), np.array(tangent)

    outer, tangent = outline(.85, -6.985, -3.727, .236)
    # The spare blanket ends 46 mm short of the occupied one. Keep the
    # footprint identical and take up that difference inside the casting.
    inner, _ = outline(.718, -6.883, hem+.012, .028)
    # Check every edge of the convex pocket, including the curved corners.
    # Use the head support and the wider hem of the made blanket.
    envelope = np.array([(sx*w, y) for sx in (-1,1)
                         for w,y in ((.695,-6.868),(.708,-5.99),(.708,hem))])
    edges = unit(np.roll(inner,-1,axis=0)-inner)
    inward = np.column_stack((-edges[:,1],edges[:,0]))
    gap = inner[:,1].max() - hem
    clearance = ((envelope[:,None]-inner)*inward).sum(axis=2)
    width = ((inner-outer)*inward).sum(axis=1)
    if clearance.min() < .003 or gap > .016 or width.min() < .05:
        raise ValueError('Check the clearances around the berth bedding')

    # Interpolate matching stations even at the inside of the broad foot.
    def sweep(mat, profile):
        blend, height, t = np.asarray(profile).T
        xy = outer + blend[:,None,None]*(inner-outer)
        p = np.dstack((xy, np.broadcast_to(height[:,None], xy.shape[:2])))
        p[...,0] += x
        # Average adjacent face directions, independent of bevel widths.
        along = np.pad(tangent, ((0,0),(0,1)))
        faces = unit(np.cross(along, np.diff(p,axis=0)))
        n = unit(np.concatenate((faces[:1], faces[1:]+faces[:-1], faces[-1:])))
        uv = np.stack(np.broadcast_arrays(distance+.19*side,t[:,None]),axis=-1)
        kit.grid(mat, np.concatenate((p,p[:,:1]),axis=1),
                 np.concatenate((n,n[:,:1]),axis=1), uv)

    distance = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(outer,axis=0,append=outer[:1]),axis=1))]
    distance *= round(distance[-1])/distance[-1]
    # Continuous gasket, opal light and rolled rail. The last column follows
    # the contact wear on the enamel texture around the two outer rolls.
    sweep('rs_rim', [(1,-1.106,0),(.16,-1.106,.08),(.11,-1.101,.1),(.11,-1.097,.12)])
    sweep('rs_white', [(.11,-1.097,0),(.085,-1.089,.08),(.085,-1.004,.92),(.11,-.996,1)])
    sweep('rs_rail', [(.11,-.996,.12),(.025,-.992,.17),(0,-.984,.205),(0,-.8,.76),
                       (.02,-.789,.795),(.08,-.783,.83),(.16,-.782,.86),(.86,-.782,1.09),
                       (.95,-.785,1.12),(1,-.792,1.15),(1,-.859,1.28)])


def berth(kit, x, side, bedding, integrated=False, polish=False):
    box = kit.box
    # Drop only the spare mattress and its simulated bedding into the rail.
    # The scripted pose on the +X berth needs a flat shoulder and head area.
    occupied = side == 1
    simulated = not occupied and bedding is not None
    drop = .032 if polish and simulated else 0.
    box('rs_iron', (x,-5.39,-1.203), (1.46,2.93,.248), .042)
    if polish:
        berth_frame(kit, x, side, hem=-4.156 if simulated else -4.11)
        box('rs_iron', (x,-5.477,-1.047), (1.49,2.849,.12), .019)
    else:
        box('rs_rim', (x,-5.39,-1.105), (1.57,3.115,.027), .011)
        box('rs_white', (x,-5.39,-1.0465), (1.68,3.301,.101), .032)
        box('rs_ruby', (x,-5.386,-.925), (1.70,3.318,.142), .056,.09)
    def pad(p):
        return .5+(p[..., :2]-[x, -5.36])/[1.56, 3.09]
    box('rs_pad' if polish else 'rs_oxide', (x,-5.476,-.835-drop), (1.52,2.89,.045),
        .014,mapping=pad if polish else None)
    top = -.784 if occupied else -.71
    def binding(p):
        # One continuous pattern from the pillow support to the foot.
        return (p[..., :2]-[x-.7075, -6.868])/[1.415, 2.758]
    if occupied:
        # The pale facing ends at the shoulder seam. Leave the contact
        # surface level under the pillow and the scripted head pose.
        box('rs_issue' if polish else 'rs_duvet', (x, -6.416, -.836),
            (1.4, .904, .062), .026, .08, mapping=binding if polish else None)
    else:
        box('rs_linen', (x, -5.52, -.811-drop), (1.40, 2.71, .091), .023, .08)
    if simulated:
        add_bedding(kit, bedding, x, -.7655-drop)
    else:
        made = occupied and polish
        drape = tucked if made else cloth
        box('rs_issue' if made else 'rs_duvet', (x, -5.05, top-.037),
            (1.415, 1.88, .074), .034, .012 if made else .035,
            warp=drape, mapping=binding if made else None)
        if not occupied:
            box('rs_duvet', (x, -5.945, -.717), (1.39, .235, .099), .044, .025, warp=cloth)
        # Both ends have a dark hem. Keep it tonal against the blanket.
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


def illumination(p, n, ao, *, lined=False):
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
    u = abs(abs(p[:, 0]-CX)-1.905)-.840
    v = abs(p[:, 1]+5.39)-1.6505
    edge = np.hypot(u.clip(0), v.clip(0)) + np.minimum(0, np.maximum(u, v))
    strip = np.exp(-((edge+.057)/.119)**2-((p[:, 2]+1.103)/.142)**2)
    apron = np.exp(-((edge-.074)/.34)**2-((p[:, 2]+1.31)/.081)**2) * n[:, 2].clip(0)
    light += 1.33*strip + 1.12*apron
    warm += .13*apron
    # Grazing light along the radiused edges and the return below the task shelf.
    light += .36*np.maximum(0, n[:, 1]*n[:, 2]*2)**3
    light += .23*np.exp(-((p[:, 1]+6.8)**2 + (p[:, 2]-.64)**2)*1.1)
    light += .31*np.exp(-((p[:, 0]+.28)**2 + (p[:, 2]-.42)**2)*1.3)
    light += .24*np.maximum(0,-n[:, 2])*np.exp(-((p[:, 1]+5.2)**2)*.4)
    light += .095*np.maximum(0, -n[:, 2]) + .045*np.cos(p[:, 0]*2)
    light += .19*np.exp(-((p[:, 0]+.28)**2 + (p[:, 1]+4.45)**2)*1.6)
    return hull_light(p, n, ao, cabin_light(p, n, ao, light, warm), lined=lined)


def bulkhead_light(p, n, ao, *, lined=False):
    """Soft bounce around the recessed lamps, in addition to direct light."""
    result = illumination(p, n, ao, lined=lined)
    x, y, z = p.T
    dx = abs(x-CX)
    depth = y-FORE
    casing = np.maximum(abs(dx-3.02)-1.19, 0)
    bank = np.exp(-(casing/.31)**2 - (np.maximum(abs(z-.735)-.37, 0)/.3)**2
                  - ((depth-.28)/.42)**2)
    column = np.exp(-(dx/.48)**2 - ((depth-.69)/.37)**2
                    - (np.maximum(abs(z-.279)-.59, 0)/.29)**2)
    task = np.exp(-(np.maximum(abs(dx-1.904)-.49, 0)/.39)**2
                  - ((depth-.34)/.69)**2 - ((z+.22)/.61)**2)
    # Trace the underside of the new common headboard rail.
    ledge = np.exp(-(np.maximum(abs(dx-1.904)-.5, 0)/.19)**2
                   - ((depth-.19)/.16)**2 - ((z+.423)/.22)**2)
    lip = np.exp(-((dx-.19)/.18)**2 - ((depth-.69)/.21)**2
                 - (np.maximum(abs(z-.279)-.55, 0)/.14)**2)
    # Trace the angled ends and the actual recessed face behind the headboard.
    spill = np.zeros_like(dx)
    face = BED_MOUTH - BED_DEPTH_SCALE * LAMP_FACE
    for lo, hi, a, b in lamp_tubes(True):
        end = np.interp(z, (lo, hi), (a, b))
        along = np.maximum(np.maximum(LAMP_START-dx, dx-end), 0)
        above = np.maximum(abs(z-(lo+hi)/2)-.068, 0)
        spill += np.exp(-((along/.109)**2+(above/.073)**2+((depth-face)/.132)**2))
    result[:, 0] += spill*(.58+.48*ao)
    result[:, 1] += .38*spill
    result[:, 0] += (.69*bank+.42*column+.58*task+1.12*ledge+.51*lip)*(.30+.70*ao)
    result[:, 1] += .24*bank+.18*column+.12*task+.21*ledge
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
    # The horizontal inserts are much darker than the uprights on K1's
    # blue benches. Both cuts use the same pressed grain and stitched seam.
    hide = finishes['rs_hide']
    dye = hide[''].astype(np.float32)
    dye = .78*dye + .22*palette['rs_hide'][0]

    def leather(name, tint):
        colour = np.clip(dye*np.asarray(tint, dtype=np.float32), 0, 255).round().astype('uint8')
        finishes[name] = {**hide, '': colour}
        palette[name] = (colour.mean(axis=(0,1)), *palette['rs_hide'][1:])
    leather('rs_hide', [1.21, 1.09, 1.01])
    palette['rs_welt'] = ((96, 119, 145), .55, 0, 0)
    required = {'rs_hide', 'rs_welt', 'rs_iron', 'rs_rim'}
    # Reject triangles spanning the aisle, even if their corners are outside it.
    benches = Kit()
    add_meshes(benches, source/'Banquettes.npz', (0, 0, 0),
               ([-2.79, -.001, -1.32], [2.79, 2.29, -.23]), required, set(palette) | {'rs_seat'})
    if 'rs_seat' in benches.groups:
        leather('rs_seat', [.58, .52, .50])
    for name, p, n, uv, indices in benches.collect():
        x = p[indices, 0]
        if np.any((x.min(axis=1) < AISLE_HALF-.0001) & (x.max(axis=1) > -AISLE_HALF+.0001)):
            raise ValueError('Banquette geometry enters the center aisle')
        kit.groups[name].append((p+BENCH_ORIGIN, n, uv, indices))
    palette['rs_slate'] = ((107,119,129),.68,.04,0)
    chair = Kit()
    add_meshes(chair, source/'Swivel.npz', (0, 0, 0),
               ([-.28,-.28,-.006],[.22,.28,1]), {'rs_slate','rs_alloy','rs_iron'}, palette)
    for name, p, n, uv, indices in chair.collect():
        if name == 'rs_alloy':
            for x, width in ((-.235,.55),(.17,.47)):
                foot = p[(abs(p[:,0]-x)<.045) & (p[:,2]<.01)]
                if not len(foot) or np.ptp(foot[:,1]) < width:
                    raise ValueError('Missing chair shoe')
        # Preserve open space behind the bent seat and below the back.
        lo,hi = p[indices].min(axis=1),p[indices].max(axis=1)
        if np.any((lo[:,0]<.07)&(hi[:,0]>-.11)&(lo[:,2]<.42)&(hi[:,2]>.35)):
            raise ValueError('Obstructed chair cantilever')
    return chair_prop(chair)


def check_locker_fit(material, points):
    """Reject a flat replacement or a short grate under any recessed bank."""
    x, y, z = points.T
    for side in (-1, 1):
        for lo, hi in locker_banks(side):
            depth, curve = locker_section(side, hi < 0)
            inside = (side*x > 3.8) & (y >= lo) & (y <= hi)
            label = f'Locker bank at X={curve[0]}, Y={lo:.3f}'
            if material == 'rs_grate':
                grate = inside & (z > -1.16) & (z < -1.10)
                if not np.any(grate & (abs(x-curve[-1]) < .11)):
                    raise ValueError(f'{label} needs a deeper grate. Regenerate Deck.')
                continue
            # Allow for rolled edges and the thickness behind the painted face.
            if np.any(abs(x[inside]-np.interp(-z[inside], depth, curve)) > .038):
                raise ValueError(f'{label} has the wrong recess. Regenerate Lining.')
            edges = np.linspace(lo, hi, 5)
            for a,b in zip(edges, edges[1:]):
                door = inside & (y > a) & (y < b)
                if not np.any(door) or np.ptp(z[door]) < .68:
                    raise ValueError(f'{label} missing lower door at Y={a:.3f}')
                # Only the front field should land here. The back sheet is
                # deeper, and a flat door has no shoulder between the two.
                field = door & (abs(y-(a+b)/2) < .22) & (abs(z+.65) < .16)
                inset = side*(x[field]-np.interp(-z[field], depth, curve))
                pressed = (inset > .012) & (inset < .020)
                if not pressed.any() or np.ptp(y[field][pressed]) < .20:
                    raise ValueError(f'{label} missing pressed field at Y={a:.3f}')


def add_lining(kit, path, palette):
    palette['rs_belt'] = ((110, 52, 70), .48, .14, 0)
    palette['rs_crown'] = ((166,186,218), .52, .12, 0)
    palette['rs_ivory'] = ((249,247,238), .39, .025, 0)
    palette['rs_conduit'] = ((157,177,202), .445, .35, 0)
    lining = Kit()
    add_meshes(lining, path, (0, 0, 0), ([-6.42, FORE-.18, -1.46], [5.27, AFT+.18, 2.32]),
               {'rs_locker', 'rs_kick', 'rs_crown', 'rs_cove', 'rs_pearl',
                'rs_belt', 'rs_conduit'}, palette)
    for name, p, n, uv, indices in lining.collect():
        if name == 'rs_kick':
            check_locker_fit(name, p)
        # Test triangle extents, including panels bridging the entire opening.
        tri = p[indices]
        if name in ('rs_locker', 'rs_crown', 'rs_conduit') and p[:, 1].max() > ARCH_BAYS[-1][0]:
            raise ValueError(f'{name} runs into the workstation arch. Regenerate Lining.')
        if name == 'rs_conduit':
            radius = abs(p[:, 0]-CX)
            if (radius.min() < 5.09 or radius.max() > 5.197
                    or p[:, 2].min() < .076 or p[:, 2].max() > .397):
                raise ValueError('Conduits must remain behind the tray lips and clear of the backing')
        if name == 'rs_crown':
            # The thin returns use metre UVs. Broad faces (over 0.2 m²)
            # must stay inside one cell of the 3×3 ceiling atlas.
            area2 = np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1)
            faces = 3 * uv[indices[area2 > .4]]
            cell = np.floor(faces.mean(axis=1, keepdims=True))
            if np.any((cell < 0) | (cell > 2)) or np.any(abs(faces-cell-.5) > .5001):
                raise ValueError('Ceiling UVs cross atlas cells. Regenerate and export Lining.')
        lo, hi = tri.min(axis=1), tri.max(axis=1)
        if np.any((hi[:, 0] > 3.75) & (lo[:, 2] < 1.49)
                  & (lo[:, 1] < 1.35) & (hi[:, 1] > -4.395)):
            raise ValueError(f'{name} enters the hatch opening')
        kit.groups[name].append((p, n, uv, indices))


def check_lamp_sightlines(kit, *, arches=True, headwall=True):
    """Verify the first visible surface in the assembled cabin, including liners."""
    targets = []
    if arches:
        for i, (_,center,_) in enumerate(ARCH_BAYS):
            for side in (-1,1):
                if not i and side > 0:
                    continue  # the short saddle over the hatch
                samples = [(center+y,z) for y in (-.12,0,.12) for z in np.linspace(-.44,.71,12)]
                targets.append((0,side,CX+side*4.45,'rs_lens',samples))
    if headwall:
        points = [(CX+x,z) for x in (-.08,0,.08) for z in np.linspace(-.29,.85,10)]
        targets.append((1,-1,FORE+1.05,'rs_slat',points))
        banks = [(CX+side*x,(lo+hi)/2) for side in (-1,1)
                 for lo,hi,a,b in lamp_tubes(True) for x in (1.93,2.75,(a+b)/2-.04)]
        targets.append((1,-1,FORE+1.05,'rs_watchtube',banks))

    results = [(np.full(len(samples),np.inf), np.full(len(samples),'empty',dtype=object))
               for *_,samples in targets]
    for name, vertices, _, _, indices in kit.collect():
        tri = vertices[indices]
        low,high = tri.min(axis=1),tri.max(axis=1)
        for (axis,sign,start,_,samples),(depth,nearest) in zip(targets,results):
            # In the plane perpendicular to the ray, interpolate the
            # depth of each covering triangle from barycentric coordinates.
            h = 1-axis
            (u0,z0),(u1,z1) = np.min(samples,axis=0),np.max(samples,axis=0)
            pick = ((high[:,h]>=u0)&(low[:,h]<=u1)&(low[:,2]<=z1)&(high[:,2]>=z0))
            pick &= (high[:,axis]>=start if sign>0 else low[:,axis]<=start)
            if not pick.any():
                continue
            a,b,c = tri[pick].transpose(1,0,2)
            u,v = b-a,c-a
            det = u[:,h]*v[:,2]-u[:,2]*v[:,h]
            valid = abs(det)>1e-10
            if not valid.any():
                continue
            a,u,v,det = (arr[valid] for arr in (a,u,v,det))
            pos = np.array(samples)
            y = pos[:,0,None]-a[:,h]
            z = pos[:,1,None]-a[:,2]
            s = (y*v[:,2]-z*v[:,h])/det
            t = (u[:,h]*z-u[:,2]*y)/det
            x = sign*(a[:,axis]-start+s*u[:,axis]+t*v[:,axis])
            dist = np.where((s>=-1e-6)&(t>=-1e-6)&(s+t<=1.000001)&(x>0),
                            x,np.inf).min(axis=1)
            closer = dist<depth
            nearest[closer] = name
            depth[closer] = dist[closer]
    for (*_,glass,samples),(_,nearest) in zip(targets,results):
        bad = np.flatnonzero(nearest!=glass)
        if len(bad):
            j = bad[0]
            raise ValueError(f'{glass} obscured by {nearest[j]} at {samples[j]}')


def check_frame_fit(material, points):
    """Validate each surveyed bay even when a cached export skips Blender."""
    x, y, z = points.T
    for i, (left, center, right) in enumerate(ARCH_BAYS):
        inside = (y >= left) & (y <= right)
        label = f'Arch {i+1} at Y={center}'
        if material == 'rs_diffuser':
            if np.any(inside & ((abs(y-center) > .24) | (z < 1.64))):
                raise ValueError(f'{label} has glass outside the crown recess')
            for side in (-1, 1):
                for distance in (1.0, 3.0):
                    patch = inside & (abs(x-CX-side*distance) < .15)
                    if not patch.any() or np.ptp(y[patch]) < .40:
                        raise ValueError(f'{label} needs a full-width unlit diffuser on both shoulders')
        elif material == 'rs_lens':
            for side in (-1, 1):
                lamp = inside & ((x-CX)*side > 4.6)
                if i == 0 and side > 0:
                    if lamp.any():
                        raise ValueError('No arch lamp at the hatch')
                elif not lamp.any() or np.ptp(z[lamp]) < 1.26 or np.any(abs(y[lamp]-center) > .17):
                    raise ValueError(f'{label} missing or misplaced side lamp')
                else:
                    waist = lamp & (abs(z-.196)<.04)
                    if not waist.any() or (abs(x[waist]-CX)<5.22).any():
                        raise ValueError(f'{label} side glass outside the pocket')
                    if np.ptp(y[waist]) < .31:
                        raise ValueError(f'{label} side glass too narrow')
        elif material == 'rs_arch':
            crown = inside & (abs(x-CX) < .3)
            if not crown.any() or np.ptp(y[crown]) < 1.40:
                raise ValueError(f'{label} missing its broad painted crown')


def check_deck_fit(material, top):
    """Check exported tread faces against the original, including the break behind the seats."""
    if material == 'rs_inlay':
        width, spans, height = INLAY_X, PORT_INLAYS, INLAY_Z
    elif material == 'rs_deckpress':
        width, spans, height = DECK_X, (DECK_Y[:2], DECK_Y[2:]), DECK_Z
    elif material == 'rs_grate':
        top = top[top[:, 2] < -1.2]
        width, spans, height = (3.913, 4.957), ((-4.451, 1.407),), WALK_Z
    else:
        return
    if not np.allclose(top[:, 2], height, atol=.0003):
        raise ValueError(f'{material} has the wrong deck height')
    remaining = np.ones(len(top), dtype=bool)
    for lo, hi in spans:
        inside = (top[:, 1] >= lo-.001) & (top[:, 1] <= hi+.001)
        xy = top[inside, :2]
        # Allow for the rolled edge of each sheet.
        if (not len(xy) or not np.allclose(xy.min(0), (width[0], lo), atol=.005)
                or not np.allclose(xy.max(0), (width[1], hi), atol=.005)):
            raise ValueError(f'Missing or misplaced {material} between {lo} and {hi}')
        remaining &= ~inside
    if remaining.any():
        raise ValueError(f'{material} extends outside the measured deck')


def add_structure(kit, folder, palette):
    """Keep the original walk planes and the full door sweep clear."""
    for floor in (True, False):
        part = Kit()
        if floor:
            path = folder/'Deck.npz'
            bounds = ([-6.08, FORE-.14, -1.51], [5.54, AFT+.14, -1.097])
            palette.update(rs_deckpress=((86,103,126),.61,.23,0),
                           rs_grate=((105,119,135),.52,.57,0),
                           rs_inlay=((205,218,228),.57,.10,0),
                           rs_border=((71,52,64),.62,.23,0))
            required = {'rs_deckpress', 'rs_inlay', 'rs_border', 'rs_arch', 'rs_grate', 'rs_seal'}
        else:
            path = folder/'Arches.npz'
            bounds = ([-5.7, ARCH_BAYS[0][0], -1.41], [5.12, AFT, 2.25])
            palette['rs_diffuser'] = ((177,180,191), .41, 0, 0)
            required = {'rs_lens', 'rs_diffuser', 'rs_arch', 'rs_iron', 'rs_rim'}
        add_meshes(part, path, (0, 0, 0), bounds, required, palette)
        for name, p, n, uv, indices in part.collect():
            if not floor:
                check_frame_fit(name, p)
            else:
                check_deck_fit(name, p[n[:, 2] > .99])
                if name == 'rs_grate':
                    check_locker_fit(name, p)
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


def jamb_faces(name, data):
    """Sample the exposed paint between the two heavily occluded ends."""
    if name != 'rs_frame':
        return data
    # Only the broad faces looking into the cabin need interior samples.
    front = data[:, :, 3].mean(axis=1) < -.99
    if not front.any():
        return data
    return np.concatenate((data[~front], light_samples(data[front], .145)))


def add_openings(kit, folder, palette):
    """Reject even a single long triangle across the door or a window."""
    palette['rs_frit'] = ((174,197,230), .35, 0, .55)
    for hatch in (True, False):
        part = Kit()
        if hatch:
            path = folder/'Collar.npz'
            bounds = ([4.05,-4.79,-1.42], [5.37,1.74,1.99])
            required = {'rs_seal','rs_lens','rs_hull','rs_frame','rs_pearl'}
        else:
            path = folder/'Windows.npz'
            bounds = ([-6.94,-7.22,.065], [-4.28,6.74,1.88])
            required = {'rs_rim','rs_frit','rs_seal','rs_hull','rs_iron'}
        add_meshes(part, path, (0, 0, 0), bounds, required, palette,
                   refine=jamb_faces if hatch else None)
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
                        if name == 'rs_frit':
                            bead = p[abs(p[:,1]-y) < .86]
                            if (not len(bead) or np.ptp(bead[:,1]) < 1.40
                                    or np.ptp(bead[:,2]) < .84):
                                raise ValueError(f'Incomplete glazing bead at Y={y:.3f}')
                        blocked |= ((hi[:,1] > y-.59) & (lo[:,1] < y+.59)
                                    & (hi[:,2] > .709) & (lo[:,2] < 1.405))
            if blocked.any():
                raise ValueError(f'{name} in {path} obstructs the clear opening')
            kit.groups[name].append((p, n, uv, indices))


def check_watch_fit(name, data):
    """Keep both personal effects within the flat skin, away from the three lids."""
    x, y, z = (data[:, :, :3] - (CX, DESK_Y, DESK_Z)).transpose(2, 0, 1)

    # Whole triangles must fit on a single desk. The cable may follow the
    # elbow back to the monitor, but cannot bridge the cut-out behind it.
    case = ((x > -1.80) & (x < -1.49) & (y > .26) & (y < .63) & (z < .18)).all(1)
    phone = ((x > .70) & (x < 1.80) & (y > .09) & (y < .99) & (z < .09)).all(1)
    if not (case | phone).all() or z.min() < -.0001:
        raise ValueError(f'{name} leaves its work surface')
    if ((x.max(1) > 1.21) & (y.max(1) > .785)).any():
        raise ValueError(f'{name} crosses the curved return')
    if name in ('rs_oxide', 'rs_web', 'rs_iron'):
        placement = {'rs_oxide': case, 'rs_web': phone, 'rs_iron': phone & (y.min(1) > .85)}
        if not (abs(z[placement[name]]) < .0001).any():
            raise ValueError(f'Floating case, ear pads or jack on {name}')
    return data


def check_game_fit(game, kit):
    """Test the travel set in the frame of the second starboard cushion."""
    angle = 1.5*SEAT_PITCH
    s, c = np.sin(angle), np.cos(angle)

    def local(points):
        x, y, z = (points-BENCH_ORIGIN).T
        x = x-AISLE_HALF
        return s*x+c*y, c*x-s*y, z

    # Each row faces a seated neighbour. A board facing the floor and
    # backrest can fit the bounding box but puts a hand against the wall.
    for name, direction in [('rs_cobalt', -1), ('rs_crimson', 1)]:
        _, along, _ = local(game.groups[name][0][0])
        if (direction*along < .025).any():
            raise ValueError('Turn the Pazaak hands towards the adjacent seats')
    radial, along, height = local(np.vstack([p for parts in game.groups.values()
                                             for p, *_ in parts]))
    if radial.min() < SEAT_RADIUS-SEAT_HALF_DEPTH+SEAT_ROLL:
        raise ValueError('Travel set extends past the rolled front of the seat')
    if (abs(along) > radial*np.tan(SEAT_PITCH/2-.0025)).any():
        raise ValueError('Travel set crosses a cushion seam')

    # Project the actual rigid leaves into the seat and backrest meshes.
    bottom = game.groups['rs_oxide'][0][0][:, 2].min()
    felt = game.groups['rs_web'][0][0][:, 2].min()

    def under_board(name):
        depth, width, z = local(kit.groups[name][0][0])
        mask = ((depth >= radial.min()-.005) & (depth <= radial.max()+.005)
                & (abs(width) <= abs(along).max()+.005))
        return z[mask]

    leather = under_board('rs_hide')
    if ((leather > bottom) & (leather <= height.max()+.005)).any():
        raise ValueError('Travel set intersects the upholstered back')
    pad = under_board('rs_seat') if 'rs_seat' in kit.groups else leather
    if not len(pad) or not felt < pad.max() < bottom:
        raise ValueError('Only the felt underside should meet the seat')


def add_story(kit, folder, palette):
    """Dress the two crew desks and a single bench cushion."""
    palette.update(rs_canvas=((137, 134, 106), .87, 0, 0),
                   rs_web=((54, 57, 52), .81, 0, 0),
                   rs_signal=((211, 106, 50), .43, .14, 0),
                   rs_cobalt=((24, 56, 175), .37, .05, 0),
                   rs_crimson=((184, 30, 25), .37, .05, 0),
                   rs_chartreuse=((167, 162, 20), .37, .05, 0),
                   rs_ochre=((204, 145, 67), .38, .29, 0),
                   rs_caf=((64, 35, 17), .105, .12, 0))
    game = Kit()
    add_meshes(game, folder/'Cards.npz', (0,0,0), ([.62, 2.79, -.805], [1.31, 3.44, -.64]),
               {'rs_chartreuse', 'rs_cobalt', 'rs_crimson', 'rs_bone', 'rs_oxide', 'rs_web'}, palette)
    check_game_fit(game, kit)
    for material, parts in game.groups.items():
        kit.groups[material].extend(parts)
    add_meshes(kit, folder/'Watch.npz', (0,0,0),
               ([CX-1.80, 6.50, DESK_Z-.0001], [1.52, 7.43, DESK_Z+.18]),
               {'rs_signal', 'rs_web', 'rs_iron', 'rs_oxide', 'rs_pearl', 'rs_crimson'},
               palette, refine=check_watch_fit)



def strip_pair(folder, materials, center, offset, length, width, reach, rgb,
               *, facing=(0., 0.), diffuse=1.):
    """Two parallel diffusers with explicit receivers, in module metres."""
    keys = ('x', 'y', 'z', 'dx', 'dy', 'length', 'width', 'range', 'r', 'g', 'b',
            'face_x', 'face_y', 'diffuse')
    values = (*center, *offset, length, width, reach, *rgb, *facing, diffuse)
    settings = ''.join(f'strip_{k} {v:.6f}\n' for k, v in zip(keys, values, strict=True))
    for name in materials:
        path = Path(folder)/(name+'.txi')
        base = ''.join(line for line in path.read_text('ascii').splitlines(True)
                       if not line.startswith('strip_'))
        path.write_text(base+settings, encoding='ascii')


PASSAGE_PAINT = {'rs_hatch': 'rs_aftwhite', 'rs_wine': 'rs_aftwine'}


def passage_enamel(palette, finishes, polish):
    """Keep the shared paint and normal maps. Shade the outer track in the cavity channel."""
    from finishes import finish

    for paint, outer in PASSAGE_PAINT.items():
        palette[outer] = palette[paint]
        rgb, rough, metal, _ = palette[paint]
        maps = {}

        def collect(slot, pixels):
            maps[slot.removeprefix(paint)] = pixels.clip(0, 255).astype('uint8')

        finish(paint, rgb, rough, metal, collect, cabin_finish=polish)
        finishes[paint] = maps
        rm = maps['_rm'].copy()
        # The two leaves translate horizontally. The header and sill stay at
        # the same heights throughout the stroke in PressureHatch's 3 m UVs.
        height = abs((np.arange(len(rm)) + .5) / len(rm) - .5) * 3
        shade = np.clip((height - .38) / 1.07, 0., 1.)
        rm[..., 2] = rm[..., 2] * (.67 - .38 * shade**2 * (3 - 2*shade))[:, None]
        finishes[outer] = {**maps, '_rm': rm}
        if paint == 'rs_hatch':
            # The moving leaves cannot use the static room's occlusion bake.
            # Carry the sheltered enamel under the lip with its original grain.
            palette['rs_dish'] = palette[paint]
            cavity = maps['_rm'].copy()
            cavity[..., 2] = cavity[..., 2] * .72
            finishes['rs_dish'] = {
                **maps, '': (maps[''] * .88).astype('uint8'), '_rm': cavity,
            }


def cabin_strips(folder, origin, *, hatch, deck, desks):
    """Approximate each recessed row by its effective lit length and output."""
    from cabin_layout import (HATCH_Y, HATCH_Z, JAMB_OFFSET, LENS_ANGLES,
                              LENS_HALF_ANGLE, LENS_RADIUS, LENS_WIDTH, LENS_X)
    if hatch:
        height = 2*LENS_RADIUS*np.sin(max(LENS_ANGLES)+LENS_HALF_ANGLE)
        span = JAMB_OFFSET + LENS_RADIUS*np.mean(np.cos(LENS_ANGLES))
        # Only the moving enamel sees the lights inside the opening.
        strip_pair(folder, ('rs_hatch', 'rs_wine', 'rs_dish'), np.add(origin, (LENS_X, HATCH_Y, HATCH_Z)),
                   (0., span), height, LENS_WIDTH, 2.9, (.057, .070, .084))
        # PassageCabinSeal's recessed prisms are on the other side of the
        # track. Use their world position throughout the opening animation.
        radius = 1.347
        strip_pair(folder, PASSAGE_PAINT.values(), np.add(origin, (5.414+.434-.147, HATCH_Y, .096)),
                   (0., 1.045 + radius*np.mean(np.cos(LENS_ANGLES))),
                   height*radius/LENS_RADIUS, LENS_WIDTH, 2.55, (.070, .134, .205))
    if deck:
        # The deck already has a diffuse bake. Catch the short, room-facing
        # return under each bed without relighting the plinth behind it.
        strip_pair(folder, ('rs_deckpress',), np.add(origin, (-.272, -3.7395, -1.0465)),
                   (1.905, 0.), 1.616, .101, 1.74, (.148, .184, .216),
                   facing=(0., 1.), diffuse=.065)
    if desks:
        # Upper tubes seen past the hoods. Leave the dark knees in shadow.
        strip_pair(folder, ('rs_top',), np.add(origin, (CX, DESK_Y+2.193, .728)),
                   (2.96, 0.), 2.17, .65, 3.7, (.30, .51, .72),
                   facing=(0., -1.), diffuse=0.)


def cabin_hatch(hatch):
    """Separate the two lighting environments of the shared moving enamel.

    Only the diffuse return travels with the paint. The direct light
    and specular response come from the fixed strips in cabin_strips.
    Model +Y faces the bunks. Split at the back of the enamel, keeping all
    faces on their animated nodes, including the unlit edges in the pocket.
    """
    from deck_light import subset
    for key, node in hatch['rig']['parts'].items():
        # The smaller leaf sits on the shaded side beside the bunks.
        fill = [.015, .046, .098] if key == 'object04' else [.064, .126, .188]
        surfaces = []
        for entry in node['surfaces']:
            name = entry['texture']
            if name not in ('rs_hatch', 'rs_wine'):
                surfaces.append(entry)
                continue
            p, n, uv = (np.asarray(entry[key]) for key in ('positions','normals','uv'))
            faces = np.asarray(entry['indices']).reshape(-1, 3)
            part = name, p, n, uv, faces
            inward = (p[faces, 1].min(axis=1) > .02) & (n[faces, 1].mean(axis=1) > .15)
            outward = (p[faces, 1].max(axis=1) < -.02) & (n[faces, 1].mean(axis=1) < -.15)
            # The lip screens the pressed floor and its steep inner wall
            # from part of the broad cabin return. Keep the direct lighting.
            # The vent bed is at 59 mm, the broad pockets at 47 mm.
            recessed = inward & (name == 'rs_hatch') & (p[faces, 1].min(axis=1) < .060)
            slope = recessed & (n[faces, 1].mean(axis=1) < .87)
            for mask, texture, gain in ((~(inward | outward), name, 0),
                                        (outward, PASSAGE_PAINT[name], 0),
                                        (slope, 'rs_dish', 0),
                                        (recessed & ~slope, 'rs_dish', .55),
                                        (inward & ~recessed, name, 1)):
                if mask.any():
                    panel = surface(subset(part, mask)[0])
                    panel['texture'] = texture
                    if gain:
                        panel['glow'] = [gain*c for c in fill]
                    surfaces.append(panel)
        node['surfaces'] = surfaces
    return hatch


def mechanisms(folder, palette):
    yield cabin_hatch(CABIN_HATCH.bind(folder, palette, 'sw_door_test001', [5.414, -1.525, -1.32]))
    yield LOCKER.bind(folder, palette, 'footlker001', [-4.906, -.365, -1.1])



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
    # The cabin exporter bakes the entire palette, including unused maps.
    if moving is None:
        del palette['rs_case'], palette['rs_keyglass']
    artwork = displays(standby=stations is not None)
    power = EMITTERS.copy()
    if polish:
        # The inset strips and milky seat ends are cool diffusers.
        power.update(rs_read=(1.00,.052), rs_lens=(4.66,.20), rs_slat=(2.14,.19),
                     rs_white=(2.66,.62))
    if seating is not None:
        # A fine square diffuser grid stays legible near the seats without
        # turning the end panels into a stack of separate light strips.
        y, x = (np.indices((512,512))+.5)/512
        grid = np.minimum(abs((x*5)%1-.5), abs((y*5)%1-.5))
        # Diffusion falls off towards the edge of each leg of the curved
        # return. Leave the glazing grid visible up close.
        lamp = np.maximum(np.exp(-((y-.195)/.143)**2),np.exp(-((x-.84)/.129)**2))
        glass = (.72+.28*lamp)*(1-.17*np.exp(-(grid/.022)**2))
        glass *= 1-.031*np.cos(75*np.pi*x)**6
        artwork['rs_opal'] = glass[...,None]*[221,235,248]
        palette['rs_opal'] = ((221,235,248),.31,0,1.04)
        power['rs_opal'] = (1.68,.09)
    if headwall is not None or stations is not None:
        palette['rs_watchtube'] = ((218,245,252),.30,0,1.78)
        power['rs_watchtube'] = (.70,.052)
    if headwall is None:
        console(kit)
    else:
        palette['rs_pilot'] = ((243,57,26),.36,0,.85)
        palette['rs_escut'] = ((128,144,164),.46,.32,0)
        add_meshes(kit, headwall, (CX, FORE, 0), ([-4.65, -.04, -1.34], [4.65, 2.25, 2.02]),
                   {'rs_slat', 'rs_watchtube', 'rs_pilot', 'rs_pearl', 'rs_ruby', 'rs_iron', 'rs_cove'}, palette)
    if structure is None:
        deck(kit)
    else:
        add_structure(kit, structure, palette)
    if lining is not None:
        add_lining(kit, lining, palette)
    if openings is not None:
        add_openings(kit, openings, palette)
    build_hull(kit, custom_lining=lining is not None, custom_structure=structure is not None,
               custom_openings=openings is not None, custom_stations=stations is not None)
    for side, x in ((-1, -2.177), (1, 1.633)):
        if headwall is None:
            headwall_cabinets(kit, side)
            light_bank(kit, -.28+side*2.946, side)
        berth(kit, x, side, bedding, integrated=headwall is not None, polish=polish)
    if 'rs_turnback' in kit.groups:
        palette['rs_turnback'] = ((69,75,81),.84,0,0)
        palette['rs_linen'] = ((160,170,181),.91,0,0)
    finishes = {}
    if stations is not None:
        install_finish(finishes, palette, 'rs_top', worktop, (768, 2048))
        # The coating on the K1 work surfaces is cooler and darker than
        # the bare tooling. Retain the baked grain and the machining relief.
        coat = finishes['rs_top'][''] * [.67,.74,.82]
        finishes['rs_top'][''] = coat.round().astype('uint8')
        palette['rs_top'] = (coat.mean(axis=(0,1)), *palette['rs_top'][1:])
        palette.update(rs_umber=((77,58,65),.57,.16,0),
                       rs_bronze=((131,102,93),.52,.26,0))
        add_meshes(kit, stations, (CX, DESK_Y, DESK_Z),
                   ([-4.40, -.01, -.79], [4.40, 2.29, 1.97]),
                   {'rs_top', 'rs_radar', 'rs_scope', 'rs_watchtube', 'rs_umber', 'rs_bronze'}, palette,
                   refine=lambda name, data: station_faces(name, data, story))
    prop = chairs() if seating is None else add_seats(kit, seating, palette, finishes)
    if story is not None:
        if bedding is None or seating is None or stations is None:
            raise ValueError('--story needs the Blender bedding, seating and workstations')
        add_story(kit, story, palette)
    fit_cabin(kit, custom_stations=stations is not None, custom_seats=seating is not None,
              custom_openings=openings is not None)
    if structure is not None or headwall is not None:
        check_lamp_sightlines(kit, arches=structure is not None, headwall=headwall is not None)
    if seating is not None:
        for mat in ('rs_hide', 'rs_opal'):
            points = np.concatenate([p for p, *_ in kit.groups[mat]])
            if not (points[:,0].min() < CX-.5 and points[:,0].max() > CX+.5):
                raise ValueError(f'Missing banquette material {mat} on one side of aisle')
    base_light = bulkhead_light if headwall is not None else illumination
    if polish:
        # The cabin shares ship paint, including both faces of the first
        # hatch. Retain its own clear coat and local task lighting.
        # Keep the original cool blue through the aisle and the hatch
        # approach. Wear changes the sheen more than the value of a plate.
        palette.update(rs_deck=((105,125,149),.55,.29,0),
                       rs_tread=((102,121,146),.54,.32,0),
                       rs_tread2=((101,120,145),.55,.32,0),
                       rs_tread3=((104,123,148),.53,.32,0),
                       rs_aisle=((103,122,147),.51,.32,0),
                       rs_crossing=((103,122,147),.51,.32,0),
                       rs_step=((104,123,148),.52,.32,0),
                       rs_arch=((121,59,76),.46,.14,0),
                       rs_cove=((154,198,218),.3,0,.66),
                       rs_issue=((73,78,82),.83,0,0),
                       rs_duvet=((72,77,82),.85,0,0),
                       rs_band=((71,76,81),.86,0,0),
                       rs_radar=((0,0,0),.3,0,1.06),
                       rs_scope=((0,0,0),.3,0,1.06),
                       rs_pillow=((179,185,193),.9,0,0),
                       rs_pad=((80,39,57),.65,0,0),
                       rs_rail=((112,51,69),.43,.12,0),
                       rs_pearl=(palette['rs_pearl'][0],.45,.19,0),
                       rs_iron=(palette['rs_iron'][0],.445,.64,0),
                       rs_rim=((156,151,135),.36,.76,0),
                       rs_alloy=(palette['rs_alloy'][0],.435,.55,0),
                       rs_frame=(palette['rs_frame'][0],.435,.16,0),
                       rs_lens=((193,238,255),.3,0,1.68),
                       rs_read=((197,225,251),.3,0,.81))

    def light(p, n, ao):
        uv = base_light(p, n, ao, lined=lining is not None)
        return practical_spill(p, n, ao, uv, stations is not None) if polish else uv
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
        palette.update(rs_hatch=((216,218,204),.47,.12,0),
                       rs_wine=((138,62,78),.42,.14,0))
        passage_enamel(palette, finishes, polish)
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
    origin = (15.7058, 22.2345, 0)
    # Keep wider, soft reflections on painted metal and a tighter lobe on
    # the machined returns. The probe is shared across the cabin.
    sheen = dict(rs_deckpress=(7.1,.094), rs_frame=(7.4,.083), rs_crown=(6.8,.108),
                 rs_arch=(7.4,.086), rs_hatch=(7.0,.073), rs_dish=(7.0,.073), rs_wine=(7.0,.073),
                 rs_case=LOCKER.case_reflection, rs_iron=(5.1,.073), rs_rim=(5.4,.052),
                 rs_aftwhite=(2.6,.11), rs_aftwine=(3.8,.098),
                 rs_rail=(7.6,.076), rs_hide=(4.1,.13), rs_seat=(3.1,.14), rs_top=(6.6,.09))
    export(kit, out, palette, light, manifest, baker, artwork,
           room_position=origin, probe_box=probe_box, probe_sides=sides,
           power=power, local_density=polish, probe_size=256 if polish and structure is not None else 128,
           baked_finishes=finishes, polish=polish, service_wear=polish,
           light_profile='quarters' if polish else 'cool',
           floor_map=polish and structure is not None,
           covers=covers, reflection_tuning=sheen if polish else None)
    if polish:
        cabin_strips(out, origin, hatch=openings is not None and moving is not None,
                     deck=structure is not None, desks=stations is not None)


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
    parser.add_argument("--story", type=Path, help="Directory of Cards and Watch NPZs")
    parser.add_argument("--polish", action="store_true", help="Cabin finishes and localized lamp spill")
    args = parser.parse_args()
    build(args.out, args.baker.resolve(), args.bedding, args.headwall, args.stations,
          args.worktop, args.seating, args.lining, args.structure, args.openings, args.polish,
          args.moving, args.story)
