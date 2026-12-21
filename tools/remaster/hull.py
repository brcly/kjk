"""Continuous pressure hull for the crew quarters, in room-local metres.

All ribs, joint covers and the ceiling share one transverse section. Positive
recess goes into the hull. Panel edges are rolled back from their visible face.
"""
import numpy as np

CX = -.28
FORE, AFT = -7.047, 8.253
PORT_BAYS = (-5.346, -.245, 4.853)
# Width of the port opening. The straight cabinet return below is for the
# procedural fallback. Blender builds recessed wells with locker_section.
CABINET_HALF = 1.695
CABINET_RETURN = .024
CABINET_SILL, CABINET_TOP = 6.794, 6.815
# Room-local Y, measured on m01aa_01a object113 and object3253.
# The final crown returns into the workstation bulkhead.
ARCH_BAYS = ((-3.660, -2.796, -1.965), (1.451, 2.304, 3.130), (6.554, 7.404, AFT))
FRAMES = tuple(center for _, center, _ in ARCH_BAYS)
AFT_JAMB = AFT-.184
LOCKER_BAY = (ARCH_BAYS[1][2]+.014, ARCH_BAYS[2][0]-.014)


def locker_banks(side):
    """Openings in the lower skin, shared by the lining, side returns and deck."""
    if side < 0:
        return [(max(FORE+.182, y-CABINET_HALF), y+CABINET_HALF) for y in PORT_BAYS]
    return [LOCKER_BAY]


def locker_section(side, berth=False):
    """Depth below datum and room X on the pale faces of m01aa_01a.

    object3275 and its surround object3279 share a section. The opposite
    bank is 1.160 m closer in, and the bunk vents follow object3249.
    """
    if berth:
        return np.array([.190, .483, .732, 1.072]), np.array([-6.285, -6.142, -5.952, -5.560])
    return (np.array([.190, .516, .765, 1.105]),
            np.array([-6.285, -6.133, -5.942, -5.551]) if side < 0
            else np.array([5.125, 4.973, 4.782, 4.391]))


# Section station, distance from center, height over room origin.
STATION, RADIUS, HEIGHT = np.array([
    [-.5, -.5, 2.13], [0, 0, 2.13], [1.64, 1.64, 2.13],
    [2.12, 2.12, 2.088], [4.00, 3.97, 1.805], [4.25, 4.21, 1.755],
    [4.51, 4.455, 1.645], [4.79, 4.69, 1.446], [5.07, 4.91, 1.18],
    [5.36, 5.09, .886], [5.72, 5.212, .559], [6.09, 5.26, .196],
    [6.38, 5.225, -.105], [6.66, 5.16, -.353], [7, 5.03, -.665],
    [7.39, 4.826, -.999], [7.9, 4.5, -1.396],
]).T
ANGLE = np.arctan2(-np.gradient(HEIGHT, STATION), np.gradient(RADIUS, STATION))


def ticks(a, b, lip, step):
    count = max(2, int(np.ceil((b-a-2*lip)/step))+1)
    main = np.linspace(a+lip, b-lip, count)
    return np.r_[a, main, b] if lip else main


def hull_surface(side, s, y, d):
    """Shared coordinates for the frame, procedural panels and Blender solids."""
    angle = np.interp(s, STATION, ANGLE)
    x = CX + side*(np.interp(s, STATION, RADIUS) + d*np.sin(angle))
    z = np.interp(s, STATION, HEIGHT) + d*np.cos(angle)
    if side < 0:
        # Keep the doors, cups and handles on parallel planes. The depth
        # clears the open footlocker lid and the lower frames end above
        # the grille. Only the backing turns at the jambs and sill.
        end = np.abs(y-PORT_BAYS[1]) - CABINET_HALF
        weight = np.clip(1-end/CABINET_RETURN, 0, 1)
        weight = weight*np.clip((s-CABINET_SILL)/(CABINET_TOP-CABINET_SILL), 0, 1)
        x = x + weight*(-5.4-d-x)
        z = z + weight*(-.492-.74*(s-CABINET_TOP)-z)
        angle = angle + weight*(np.pi/2-angle)
    return np.stack((x, y, z), -1), angle


def panel(kit, side, mat, a, b, y0, y1, depth, lip=.016, step=.19, return_depth=0):
    """Sweep a facing sheet along the section. The inner face looks into the room."""
    # Keep every nested surface on the same bends, even where a small
    # handle crosses a change in slope. Give raised trim a solid shoulder.
    lip = min(lip, .009, (b-a)*.24, (y1-y0)*.24)
    sections = ticks(a, b, lip, min(step, .095) if b > 4.15 else step)
    bends = STATION[(STATION > a+lip+.001) & (STATION < b-lip-.001)]
    for bend in bends:
        if np.min(abs(sections-bend)) > .001:
            sections = np.sort(np.append(sections, bend))
    rows = ticks(y0, y1, lip, step)
    if side < 0 and b > CABINET_SILL:
        # Sample both edges of the returns, even on long backing sheets.
        for sign in (-1, 1):
            for offset in (CABINET_HALF, CABINET_HALF+CABINET_RETURN):
                knot = PORT_BAYS[1]+sign*offset
                if y0 < knot < y1 and np.min(abs(rows-knot)) > .001:
                    rows = np.sort(np.append(rows, knot))
    s, y = np.meshgrid(sections, rows)
    rim = ((s == a) & (a != 0)) | (s == b) | (y == y0) | (y == y1)
    d = depth + np.where(rim, lip, 0)
    if lip and not return_depth and mat not in ('rs_read', 'rs_cove', 'rs_white', 'rs_lens'):
        return_depth = .034
    p, angle = hull_surface(side, s, y, d)
    # The orientation of each grid also determines the normal used for baking.
    def sheet(pos, tex):
        if side > 0:
            pos, tex = pos[:, ::-1], tex[:, ::-1]
        dv, du = np.gradient(pos, axis=(0, 1))
        n = np.cross(du, dv)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        kit.grid(mat, pos, n, tex)

    if mat == 'rs_arch':
        uv = np.stack(((y-y0)/(y1-y0), s/1.53), -1)
    elif mat in ('rs_locker', 'rs_kick', 'rs_belt'):
        uv = np.stack(((y-y0)/(y1-y0), (s-a)/(b-a)), -1)
    elif mat == 'rs_lens':
        uv = np.stack(((s-a)/(b-a), (y-y0)/(y1-y0)), -1)
    else:
        uv = np.stack((s, y), -1)
    sheet(p, uv)
    if return_depth:
        # Join the rolled face to its substrate at all four edges. Each strip
        # gets a separate normal so the face stays flat at the shoulder.
        down = np.stack((side*np.sin(angle), np.zeros_like(s), np.cos(angle)), -1)
        base = p + (return_depth-lip)*down
        for i in (0, -1):
            order = 1 if i == -1 else -1
            edge = np.stack((p[i], base[i]))[::order]
            tex = np.stack((np.tile(s[i], (2, 1)), edge[..., 1]), -1)
            sheet(edge, tex)
            if i == 0 and a == 0:
                continue  # Seam between the two halves of the crown.
            edge = np.stack((p[:, i], base[:, i]), 1)[:, ::order]
            tex = np.stack((np.tile([0, return_depth], (len(edge), 1)), edge[..., 1]), -1)
            sheet(edge, tex)


def hoop(kit, y, at_door=False):
    """Deep returning arches with a metallic arris, red spars and an inset race."""
    for side in (-1, 1):
        short = side == 1 and at_door
        end = 4.435 if short else 7.87

        def layer(mat, width, depth, offset=0, start=0, stop=end, edge=.014, back=0):
            panel(kit, side, mat, start, stop, y+offset-width/2, y+offset+width/2,
                  depth, edge, .09, back)

        layer('rs_seal', .838, -.075, back=.13)
        layer('rs_alloy', .752, -.109, back=.044)
        layer('rs_frame', .667, -.15, back=.06)
        layer('rs_oxide', .24, -.162)
        layer('rs_rim', .143, -.178)
        layer('rs_pearl', .093, -.186)
        for sign in (-1, 1):
            layer('rs_arch', .172, -.163, sign*.221)
        for i in (1.788, 3.853):
            layer('rs_iron', .678, -.202, start=i-.155, stop=i+.155)
            layer('rs_rim', .593, -.212, start=i-.095, stop=i+.095)
            layer('rs_frame', .489, -.228, start=i-.046, stop=i+.046)
        if short:
            # The last cross section lands on a stepped shoe over the collar.
            for mat, z, width, length, high in (
                    ('rs_iron', 1.614, .794, .886, .187),
                    ('rs_frame', 1.542, .653, .811, .103),
                    ('rs_alloy', 1.491, .292, .718, .044)):
                kit.box(mat, (4.405, y, z), (length, width, high), .018, roll=.052)
            continue
        layer('rs_rim', .411, -.203, start=5.309, stop=6.969, back=.069)
        layer('rs_iron', .346, -.227, start=5.37, stop=6.911)
        layer('rs_seal', .271, -.24, start=5.438, stop=6.847)
        for i in range(3):
            layer('rs_lens', .132, -.259, start=5.493+i*.439, stop=5.875+i*.439, edge=.004)
        for s in (5.225, 7.013):
            layer('rs_frame', .425, -.216, start=s-.054, stop=s+.054, back=.08)
            layer('rs_rim', .308, -.221, start=s-.009, stop=s+.009, edge=.004)
        layer('rs_iron', .814, -.197, start=7.345, stop=7.865, back=.16)
        layer('rs_rim', .829, -.202, start=7.398, stop=7.457)


def vault(kit):
    """The roof crown, recessed service channels and uninterrupted side coves."""
    for side in (-1, 1):
        def run(mat, u, v, d, lip=.012):
            panel(kit, side, mat, u, v, FORE-.15, AFT+.15, d, lip)

        run('rs_seal', -.045, 4.57, .137, 0)
        run('rs_iron', 0, 4.517, .056, 0)
        run('rs_alloy', 0, .239, -.019)
        run('rs_seal', .058, .187, -.027)
        run('rs_rim', .184, .231, -.04)
        run('rs_seal', 1.486, 2.133, -.008)
        run('rs_alloy', 1.514, 1.696, -.037)
        run('rs_rim', 1.638, 1.72, -.051)
        run('rs_alloy', 1.918, 2.111, -.037)
        run('rs_rim', 1.893, 1.96, -.06)
        run('rs_seal', 3.748, 4.062, -.036)
        run('rs_cove', 3.81, 3.866, -.041)
        run('rs_alloy', 3.892, 4.022, -.067)
        run('rs_rim', 4.021, 4.081, -.074)
        # The terminal frame occupies the end of the last bay.
        for lo, hi in zip((FORE, *FRAMES[:-1]), (*FRAMES[:-1], AFT)):
            length = (hi-lo)/3
            for i in range(3):
                y0 = lo+i*length+.013
                y1 = lo+(i+1)*length-.013
                def slab(mat, a, b, d, inset=0, lip=.022):
                    panel(kit, side, mat, a, b, y0+inset, y1-inset, d, lip, .15, .084 if mat in ('rs_pearl', 'rs_hull') else 0)
                slab('rs_pearl', .253, 1.48, -.015)
                slab('rs_hull', 2.141, 3.74, -.017)
                slab('rs_alloy', 4.09, 4.503, -.03)
                light_start = y0+(.461 if i == 0 else .134)
                light_end = y1-(.461 if i == 2 else .134)
                panel(kit, side, 'rs_white', 1.753, 1.853, light_start, light_end, -.017, .011)
                for y in (y0+.12, y1-.12):
                    panel(kit, side, 'rs_iron', 1.708, 1.913, y-.042, y+.042, -.042)
                    panel(kit, side, 'rs_alloy', 3.323, 3.568, y-.027, y+.027, -.037)
                if i == 1:
                    slab('rs_alloy', .292, 1.427, -.039, .124)
                    slab('rs_seal', .374, 1.343, -.05, .194)
                    for j in range(14):
                        y = y0+.24+j*(length-.503)/13
                        panel(kit, side, 'rs_iron', .411, 1.315, y-.022, y+.022, -.072, .01)
                    slab('rs_rim', .781, .846, -.087, .142)
                else:
                    slab('rs_alloy', 2.439, 3.457, -.031, .252)
                    slab('rs_pearl', 2.463, 3.433, -.049, .276)
                    slab('rs_rim', .289, .333, -.045, .104)
        for y in (FORE+.086, AFT-.112):
            panel(kit, side, 'rs_frame', 0, 4.517, y-.106, y+.106, -.105)
            panel(kit, side, 'rs_rim', 0, 4.517, y-.022, y+.022, -.135)
def service_rail(kit, side, lo, hi, count):
    """Long pressed covers bridging adjacent locker bays."""
    a, b = (6.264, 6.628) if side < 0 else (6.219, 6.595)
    pitch = (hi-lo)/count
    for i in range(count):
        left, right = lo+pitch*i+.012, lo+pitch*(i+1)-.012
        panel(kit, side, 'rs_oxide', a, b, left, right, -.032, .007)
        panel(kit, side, 'rs_belt', a+.016, b-.016, left+.013, right-.013, -.046, .007)
        for y in (left+.066, right-.066):
            panel(kit, side, 'rs_iron', a+.113, b-.113, y-.019, y+.019, -.052, .004)
            panel(kit, side, 'rs_rim', a+.138, b-.138, y-.009, y+.009, -.057, .003)




def sidewalls(kit, custom_lining=False, recessed_frames=False):
    # The port piers close the difference in depth between armor and glass.
    for center in FRAMES[:-1]:
        panel(kit, -1, 'rs_iron', 4.42, 7.9, center-.903, center+.903, .035, 0)
        for sign in (-1, 1):
            y = center+sign*.595
            panel(kit, -1, 'rs_frame', 4.426, 7.84, y-.233, y+.233, -.028)
            panel(kit, -1, 'rs_oxide', 4.824, 7.35, y-.117, y+.117, -.042)
            panel(kit, -1, 'rs_ruby', 4.876, 7.314, y-.091, y+.091, -.058)
            panel(kit, -1, 'rs_rim', 4.429, 7.82, y+.183*sign-.026, y+.183*sign+.026, -.06)

    def wall(mat, a, b, y0, y1, d=.04, lip=.018):
        panel(kit, -1, mat, a, b, y0, y1, d, lip,
              return_depth=.088 if lip and mat in ('rs_pearl', 'rs_frame') else 0)

    # Leave the recessed locker wells open below the waist trim. Their
    # backs, jambs and soffits are part of the Blender lining.
    def skirt(side, mat, a, b, lo, hi, depth, lip=0):
        if custom_lining:
            for start, end in locker_banks(side):
                if start >= hi or end <= lo:
                    continue
                if lo < start:
                    panel(kit, side, mat, a, b, lo, start, depth, lip)
                panel(kit, side, mat, a, 6.475, max(lo,start), min(hi,end), depth, lip)
                lo = end
        if lo < hi:
            panel(kit, side, mat, a, b, lo, hi, depth, lip)

    skirt(-1, 'rs_seal', 5.68, 7.9, FORE-.12, AFT+.12, .115)
    wall('rs_seal', 4.43, 4.63, FORE-.12, AFT+.12, .036, 0)
    wall('rs_iron', 4.43, 5.753, 6.527, AFT+.1, .03, 0)
    if recessed_frames:
        # Leave the lamp pocket open on the last port frame.
        for a,b in ((6.571, FRAMES[-1]-.18), (FRAMES[-1]+.18, AFT)):
            wall('rs_frame', 4.52, 7.75, a, b, -.015)
    else:
        wall('rs_frame', 4.52, 7.75, 6.571, AFT, -.015)
    for center in PORT_BAYS:
        lo, hi = max(center-CABINET_HALF, FORE+.182), center+CABINET_HALF
        # Each pair of panes shares a narrow curved mullion. The original
        # glazing sits farther outboard in the first bay.
        for shift in (-1.665, 0, 1.665):
            wall('rs_iron', 4.465, 5.814, center+shift-.071, center+shift+.071, -.033)
        wall('rs_iron', 5.681, 6.282, lo, hi, .026)
        if custom_lining:
            continue
        wall('rs_frame', 6.214, 6.736, lo, hi, -.019)
        wall('rs_alloy', 6.677, 6.741, lo, hi, -.054)
        wall('rs_seal', 6.731, CABINET_SILL, lo, hi, -.04)
        wall('rs_read', 6.749, 6.771, lo+.078, hi-.078, -.055, .004)
        wall('rs_iron', 6.763, 7.844, lo, hi, .032)
        service_rail(kit, -1, lo, hi, 2)
        pitch = (hi-lo)/4
        for i in range(4):
            y = lo+(i+.5)*pitch
            wall('rs_pearl', 6.812, 7.758, y-pitch/2+.009, y+pitch/2-.009, -.014)
            wall('rs_alloy', 6.904, 7.521, y-.314, y+.314, -.037)
            wall('rs_kick', 6.931, 7.494, y-.288, y+.288, -.053)
            wall('rs_seal', 7.035, 7.147, y-.134, y+.134, -.064)
            wall('rs_rim', 7.052, 7.098, y-.099, y+.099, -.087, .008)

    # The starboard bulkhead breaks around the rectangular hatch assembly.
    for lo, hi in ((FORE-.1, -4.415), (1.373, AFT+.1)):
        skirt(1, 'rs_seal', 4.404, 7.9, lo, hi, .104)
        skirt(1, 'rs_iron', 4.472, 7.834, lo, hi, .034)
        if not custom_lining or lo < 0:
            panel(kit, 1, 'rs_frame', 6.163, 6.672, lo, hi, -.017)
            panel(kit, 1, 'rs_alloy', 6.647, 6.712, lo, hi, -.043)
        # Set a solid jamb against the hatch and start full doors past the rib.
        if lo > 0:
            spans = [(1.465, ARCH_BAYS[1][2])]
            if recessed_frames:
                spans = [(1.465,FRAMES[1]-.18), (FRAMES[1]+.18,ARCH_BAYS[1][2])]
            for a,b in spans:
                panel(kit, 1, 'rs_frame', 4.465, 7.79, a,b, -.036, return_depth=.081)
            lo, hi = LOCKER_BAY
        else:
            lo, hi = FORE+.182, -4.575
        if custom_lining:
            continue
        count = round((hi-lo)/.87)
        pitch = (hi-lo)/count
        for i in range(count):
            y = lo+(i+.5)*pitch
            def tile(mat, a, b, d, inset=.012):
                back = .075 if mat in ('rs_pearl', 'rs_hull') else .039
                panel(kit, 1, mat, a, b, y-pitch/2+inset, y+pitch/2-inset, d,
                      return_depth=back)
            tile('rs_pearl', 4.548, 6.127, -.013)
            tile('rs_rim', 4.622, 4.695, -.046, .06)
            tile('rs_hull', 6.712, 7.793, -.012)
            tile('rs_alloy', 6.833, 7.57, -.029, .1)
            tile('rs_kick', 6.858, 7.543, -.054, .121)
            tile('rs_seal', 6.952, 7.098, -.072, .243)
            tile('rs_rim', 6.97, 7.02, -.092, .265)
            tile('rs_alloy', 4.915, 5.931, -.048, .069)
            tile('rs_locker', 4.951, 5.898, -.07, .094)
            for j in range(3):
                tile('rs_iron', 5.131+j*.072, 5.168+j*.072, -.093, .177)
            tile('rs_seal', 5.65, 5.79, -.096, .262)
            tile('rs_rim', 5.659, 5.71, -.11, .281)
            # Alternating latch indicators and paired fasteners break up the row.
            for sign in (-1, 1):
                edge = y+sign*(pitch/2-.153)
                panel(kit, 1, 'rs_iron', 5.791, 5.843, edge-.025, edge+.025, -.089, .01)
            panel(kit, 1, 'rs_iron', 5.493, 5.572, y-.14, y+.14, -.09)
            for j in range(4):
                u = y-.103+j*.057
                mat = 'rs_rim' if j != i%4 else ('rs_lamp' if i%3 else 'rs_led')
                panel(kit, 1, mat, 5.508, 5.552, u, u+.035, -.103, .006)
        service_rail(kit, 1, lo, hi, max(1, count//2))
        panel(kit, 1, 'rs_seal', 6.693, 6.752, lo, hi, -.037)
        panel(kit, 1, 'rs_read', 6.704, 6.726, lo+.078, hi-.078, -.052, .004)


def threshold(kit):
    """A lined opening from the new pressure collar to the door track."""
    box = kit.box
    cy = -1.522
    # Fill to either side of the elliptical ends, leaving the interior empty.
    for side in (-1, 1):
        def cheek(p, n):
            x, y, z = np.moveaxis(p, -1, 0)
            r = np.sqrt(np.maximum(0, 1.427**2 - (z-.084)**2))
            inside = 1.21+r
            dist = inside+y*(3.128-inside)
            q = np.stack((x, cy+side*dist, z), -1)
            if side < 0:
                q = q[:, ::-1]
            dv, du = np.gradient(q, axis=(0, 1))
            normal = np.cross(du, dv)
            normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
            return q, normal
        box('rs_alloy', (5.151, .5, .104), (.403, 1, 2.804), .008, .075, transform=cheek)
        for sign in (-1, 1):
            # Triangular infill, recessed beyond the rolled edge.
            for i in range(3):
                box('rs_iron', (4.944, cy+side*(2.499+.071*i), .097+sign*(1.279-.117*i)),
                    (.045, .514, .074), .017)
        y = cy+side*2.963
        box('rs_frame', (4.96, y, .118), (.241, .269, 2.838), .049)
        box('rs_rim', (4.825, y, .118), (.073, .106, 2.713), .031)
    box('rs_iron', (5.054, cy, 1.619), (.53, 6.246, .273), .053)
    box('rs_frame', (4.843, cy, 1.675), (.147, 6.117, .161), .044)
    box('rs_seal', (4.796, cy, 1.662), (.076, 3.674, .091), .02)
    box('rs_alloy', (4.748, cy, 1.654), (.035, 3.34, .038), .016)
    box('rs_iron', (4.94, cy, -1.343), (.142, 6.247, .091), .014)
    # Continuous overhead return. The wall above the door recedes into
    # this sloped length before reaching the ceiling.
    box('rs_iron', (4.607, cy, 1.811), (1.014, 6.279, .161), .018, roll=.179)
    box('rs_alloy', (4.558, cy, 1.761), (.898, 6.187, .121), .016, roll=.179)


def ends(kit, custom_stations=False):
    """Aft wall carries the desks. Forward ribs seat the two berth alcoves."""
    box = kit.box
    for y, sign in ((FORE, 1), (AFT, -1)):
        if sign < 0 and custom_stations:
            # The recessed lamp trays project 457 mm behind the face.
            # Keep the end seal against the arch outside their span.
            box('rs_iron', (CX, y+.56, .42), (11.4, .13, 3.716), .019, .35)
            for side in (-1,1):
                box('rs_iron', (CX+side*5.025, y+.27, .42), (1.35,.49,3.716), .012,.35)
        else:
            box('rs_iron', (CX, y-.125*sign, .42), (11.4, .202, 3.716), .019, .35)
        for side in (-1, 1):
            # Terminate both banks against a formed corner. A rectangular
            # upright would poke through the curved lower doors and windows.
            for mat, reach, depth in (('rs_iron', .179, -.068), ('rs_alloy', .141, -.084),
                                      ('rs_frame', .112, -.096)):
                lo, hi = sorted((y-.042*sign, y+sign*reach))
                panel(kit, side, mat, 4.428, 7.849, lo, hi, depth, .008,
                      return_depth=.15 if mat == 'rs_iron' else .031)
            box('rs_alloy', (CX+side*4.686, y+.012*sign, .107),
                (.794, .167, 2.953), .038)
            # Recessed fascia above each equipment stack.
            box('rs_alloy', (CX+side*2.206, y, 1.803), (4.429, .166, .627), .045)
            box('rs_hull', (CX+side*1.015, y+.078*sign, 1.767), (1.959, .119, .461), .046)
            box('rs_iron', (CX+side*3.066, y+.067*sign, 1.691), (2.011, .137, .274), .051)
            for i in range(3):
                box('rs_rim', (CX+side*3.061, y+.137*sign, 1.625+.061*i),
                    (1.833, .051, .022), .009)
            if sign < 0:
                box('rs_frame', (CX+side*2.185, y+.136*sign, 1.435), (4.344, .249, .167), .031)
                box('rs_rim', (CX+side*2.19, y+.279*sign, 1.432), (3.977, .069, .047), .019)
            else:
                box('rs_frame', (CX+side*2.247, y-.004, -.155), (4.575, .129, .467), .027)
                box('rs_alloy', (CX+side*2.41, y, .815), (4.268, .075, 1.591), .027)
                box('rs_pearl', (CX+side*2.397, y, -.865), (4.384, .098, .926), .027)
    # Crest over the center divider and the central seam between the terminals.
    box('rs_frame', (CX, FORE+.105, 1.477), (2.765, .213, .156), .042)
    if custom_stations:
        return
    box('rs_iron', (CX, AFT-.115, .202), (.602, .251, 2.535), .064)
    box('rs_pearl', (CX, AFT-.203, .253), (.521, .249, 2.179), .058)
    box('rs_frame', (CX, AFT-.326, .257), (.209, .11, 2.071), .043)
    for z in (.282, .916):
        box('rs_read', (CX, AFT-.382, z), (.045, .019, .501), .009)


def perimeter(kit):
    """Seat the shell on the existing walk heights, including the locker plinth."""
    box = kit.box
    mid = (FORE+AFT)/2
    span = AFT-FORE
    box('rs_seal', (CX, mid, -1.45), (11.55, span+.24, .092), .01, .42)
    for side, inside, outside in ((-1, -3.378, -4.439), (1, 2.908, 3.879)):
        x = (inside+outside)/2
        width = abs(outside-inside)
        box('rs_iron', (x, mid, -1.344), (width+.025, span+.128, .108), .01, .32)
        box('rs_rim', (inside+side*.041, mid, -1.297), (.079, span+.102, .044), .009)
        for i in range(12):
            y = FORE+(i+.5)*span/12
            box('rs_deck', (x+side*.043, y, -1.298),
                (width-.094, span/12-.013, .046), .014)
        runs = [(FORE, AFT)] if side == -1 else [(FORE, -4.496), (1.453, AFT)]
        for lo, hi in runs:
            y = (lo+hi)/2
            box('rs_iron', (outside+side*.592, y, -1.248), (1.197, hi-lo, .236), .028)
            box('rs_alloy', (outside+side*.585, y, -1.139), (1.181, hi-lo, .043), .015)
            count = round((hi-lo)/1.7)
            for i in range(count):
                box('rs_grate', (outside+side*.458, lo+(i+.5)*(hi-lo)/count, -1.117),
                    (.814, (hi-lo)/count-.026, .024), .009)
            box('rs_rim', (outside+side*.021, y, -1.123), (.048, hi-lo, .038), .01)
            box('rs_seal', (outside, y, -1.192), (.021, hi-lo-.08, .074), .009)
            for center in PORT_BAYS:
                if lo < center < hi:
                    box('rs_cove', (outside-side*.013, center, -1.19), (.012, 1.921, .028), .005)
    # Clear the full width of the hatch, including the swept corners.
    box('rs_iron', (4.421, -1.522, -1.348), (1.122, 6.106, .092), .016)
    for i in range(6):
        box('rs_grate', (4.429, -1.522+(i-2.5)*.991, -1.298), (1.104, .978, .046), .013)


def build_hull(kit, custom_lining=False, custom_structure=False, custom_openings=False,
               custom_stations=False):
    if not custom_lining:
        vault(kit)
    if not custom_structure:
        for i, y in enumerate(FRAMES):
            hoop(kit, y, at_door=i == 0)
    sidewalls(kit, custom_lining, custom_structure)
    ends(kit, custom_stations)
    if not custom_openings:
        threshold(kit)
    if not custom_structure:
        perimeter(kit)


def hull_light(p, n, ao, uv, *, lined=False):
    """Local spill from the frame lights, sill recesses and seat ends."""
    x, y, z = p.T
    radius = abs(x-CX)
    frame = sum(np.exp(-((y-center)/.74)**2) for center in FRAMES[1:])
    frame += (x < CX)*np.exp(-((y-FRAMES[0])/.74)**2)
    wash = frame * np.exp(-((radius-4.94)/1.08)**2 - ((z-.053)/1.21)**2)
    sill = np.exp(-((radius-5.09)/.75)**2 - ((z+.43)/.48)**2)
    sill *= (x < CX) if lined else ((x < CX) | (abs(y+1.522) > 2.98))
    # Soft pools on upward faces under the frames and the curved seat lamps.
    # Distance to a quarter annulus, including the light at each end.
    dx, dy = abs(x+.269)-.499, y-1.686
    radius_seat = np.hypot(np.maximum(0, dx), np.maximum(0, dy))
    gap = np.maximum(abs(radius_seat-1.805)-.417, 0)
    dist2 = gap**2 + np.minimum(0, dx)**2 + np.minimum(0, dy)**2
    pool = np.exp(-dist2/.097 - ((z+1.31)/.21)**2)*np.maximum(0, n[:, 2])
    if lined:
        # The face of each pressing catches the wall light. The return
        # facing the opposite way stays in the shadow of the rolled edge.
        roof = np.exp(-((z-2.02)/.65)**2)
        grazing = np.clip(.54+1.85*n[:, 0]*np.sign(x-CX), 0, 1)
        bounce = np.exp(-((radius-2.55)/1.75)**2) * (.21+.83*frame)
        spill = (.17 + grazing*(.57+bounce))*roof + .63*wash + .24*sill + .25*pool
        # The concealed lamps light the tops of the doors, fading back
        # into the cool cabin fill at the deck and the ends of each run.
        for side in (-1, 1):
            for lo, hi in locker_banks(side):
                across = np.clip(np.minimum(y-lo, hi-y)/.15, 0, 1)
                top = locker_section(side)[1][0]
                beam = np.exp(-((x-top)/.44)**2 - ((z+.28)/.38)**2)
                spill += 2.3*across*beam*np.clip(-side*n[:, 0]+.35*n[:, 2], 0, 1)
                uv[:, 1] += .22*across*np.exp(-((x-top)/.81)**2-((z+.77)/.49)**2)
        # Cool reflected light on the exposed side of the recessed pipes.
        tray = np.exp(-((radius-5.15)/.086)**4 - ((z-.237)/.205)**6)
        port = (x < CX) & (y < 6.55)
        lockers = (y > LOCKER_BAY[0]) & (y < LOCKER_BAY[1])
        tray *= port | ((x > CX) & ((y < -4.66) | lockers))
        spill += tray*(.27 + .52*np.maximum(0, -n[:, 0]*np.sign(x-CX)))
        uv[:, 1] += .12*wash + .12*roof - .12*sill + .12*tray
    else:
        crown = np.exp(-((radius-1.806)/.61)**2 - ((z-2.08)/.76)**2)
        cove = np.exp(-((radius-3.82)/.54)**2 - ((z-1.81)/.59)**2)
        channel = np.exp(-((radius-1.806)/.21)**2 - ((z-2.08)/.16)**2)
        spill = .32*crown + .99*channel + .45*cove + .46*wash + .38*sill + .37*pool
        uv[:, 1] += .09*cove + .12*wash - .44*sill - .31*pool
    uv[:, 0] += spill*(.22+.78*ao)
    return uv
