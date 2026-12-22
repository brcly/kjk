"""Litter left along the apartment walls by the tenants who fled.

Each piece rests on the floor at its own origin, with +Z up. The plan
places them in room space and checks that they stay against the walls,
out of the central lane and clear of every furniture and companion mark.
"""

from math import cos, exp, pi, sin, tau
from random import Random

from blender_bunk import mesh_object

# A sheet of flimsiplast, the printed film used in place of paper.
SHEET_WIDTH, SHEET_LENGTH = .21, .28


def ease(t):
    t = max(0., min(1., t))
    return t*t*(3-2*t)


def sheet(parent, name, shape, seed):
    """One sheet on a 14 by 19 grid. `shape` lifts or rolls it."""
    rng = Random(seed)
    across, along = 14, 19
    # Low ripples where the film has relaxed on the floor.
    waves = [(rng.uniform(8, 22), rng.uniform(8, 22), rng.uniform(0, tau), rng.uniform(.0004, .0011))
             for _ in range(4)]
    verts, uv, faces = [], [], []
    for j in range(along+1):
        v = j/along
        for i in range(across+1):
            u = i/across
            x, y = (u-.5)*SHEET_WIDTH, (v-.5)*SHEET_LENGTH
            z = .0009 + sum(a*(1+sin(fx*x+fy*y+p)) for fx, fy, p, a in waves)
            x, y, z = shape(u, v, x, y, z)
            verts.append((x, y, z))
            uv.append((u, v))
            if i and j:
                k = len(verts)-1
                faces.append((k-across-2, k-1, k, k-across-1))
    obj = mesh_object(name, verts, faces, uv, ['rs_flimsi'], parent)
    film = obj.modifiers.new('Film', 'SOLIDIFY')
    film.thickness = .0005
    film.offset = 1
    return obj


def lying(u, v, x, y, z):
    # One corner has lifted as the film dried, and an old fold across
    # the middle still stands slightly proud.
    lift = .021*ease((v-.72)/.28)**2*(.35+.65*u)
    fold = .0035*exp(-((v-.46)/.025)**2)
    return x, y, z+lift+fold


def curled(u, v, x, y, z):
    # The far end has rolled back on itself. The roll is tighter on one
    # side, so the sheet twists slightly as it curls.
    start = .52
    if v <= start:
        return x, y, z
    radius = .026*(1+.3*(u-.5))
    run = (v-start)*SHEET_LENGTH
    angle = min(run/radius, 3.9)
    extra = run-angle*radius
    y0 = (start-.5)*SHEET_LENGTH
    y = y0 + radius*sin(angle) + extra*cos(angle)
    z = z + radius*(1-cos(angle)) + extra*sin(angle)
    return x, y, z


def folded(u, v, x, y, z):
    # Folded once across the middle and dropped. The upper half has
    # sprung open to lean at about 25 degrees, and bows a little.
    if v <= .5:
        return x, y, z
    run = y
    angle = .40 + .2*run/SHEET_LENGTH
    return x, run*cos(angle), z + run*sin(angle) + .004*sin(pi*u)*run/SHEET_LENGTH


def folded_sheet(parent):
    sheet(parent, 'Folded flimsiplast', folded, 47)


def flat_sheet(parent):
    sheet(parent, 'Flimsiplast sheet', lying, 21)


def curled_sheet(parent):
    sheet(parent, 'Curled flimsiplast', curled, 34)


def crumpled_sheet(parent):
    # A sheet balled up in someone's fist, flattened a little where it
    # landed. Keep the facets hard, as creased film reads that way.
    rng = Random(55)
    rings, around = 9, 14
    bumps = [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(3, 7),
              rng.uniform(.10, .22)) for _ in range(7)]

    def surface(theta, phi):
        d = (sin(theta)*cos(phi), sin(theta)*sin(phi), cos(theta))
        r = .031*(1 + sum(a*sin(f*(d[0]*bx+d[1]*by+d[2]*bz)) for bx, by, bz, f, a in bumps))
        r *= 1 + rng.uniform(-.06, .06)
        return r*d[0]*1.12, r*d[1]*.94, r*d[2]*.78

    # A ring of vertices for each latitude, then one vertex at each pole.
    verts = [surface(pi*j/rings, tau*i/around) for j in range(1, rings) for i in range(around)]
    uv = [(i/around, j/rings) for j in range(1, rings) for i in range(around)]
    top, bottom = len(verts), len(verts)+1
    verts += [surface(0, 0), surface(pi, 0)]
    uv += [(.5, 0), (.5, 1)]
    # Wind every face outwards.
    faces = []
    for j in range(rings-2):
        for i in range(around):
            a, b = j*around+i, j*around+(i+1) % around
            faces.append((a, a+around, b+around, b))
    last = (rings-2)*around
    for i in range(around):
        faces.append((top, i, (i+1) % around))
        faces.append((bottom, last+(i+1) % around, last+i))
    low = min(z for _, _, z in verts)
    # Flatten the underside onto the floor.
    verts = [(x, y, max(z-low, .004*(1+sin(9*x+5*y)))) for x, y, z in verts]
    obj = mesh_object('Crumpled flimsiplast', verts, faces, uv, ['rs_flimsi'], parent)
    for polygon in obj.data.polygons:
        polygon.use_smooth = False


def canister(parent):
    # An empty ration canister on its side, dented where it was dropped.
    # The axis runs along local X. One profile turns from the middle of
    # one lid, out over a rolled rim, along the body and back in to the
    # middle of the other lid, so the shell is closed.
    radius, half, sides = .034, .0525, 24
    # It rests on its rims, which stand 1.5 mm proud of the body.
    axis = .0356
    left = [(-half+.003, .030), (-half, .033), (-half+.001, .0355),
            (-half+.006, .0355), (-half+.009, radius)]
    profile = left + [(-x, r) for x, r in reversed(left)]
    # Faces between profile rows. Only the middle band is the body.
    rim = set(range(len(profile)-1)) - {len(left)-1}

    def ring(x, r, k):
        a = tau*k/sides
        # The dent sits on the upper flank, away from the rims.
        dent = .0075*exp(-((x-.012)/.018)**2)*exp(-((a-2.1)/.42)**2)*(r > .0335)
        return x, (r-dent)*cos(a), axis + (r-dent)*sin(a)

    verts, uv, faces, slots = [], [], [], []
    for j, (x, r) in enumerate(profile):
        for k in range(sides):
            verts.append(ring(x, r, k))
            uv.append((k/sides, (x+half)/(2*half)))
            if j:
                a = (j-1)*sides
                faces.append((a+k, a+(k+1) % sides, a+sides+(k+1) % sides, a+sides+k))
                slots.append(int(j-1 in rim))
    for x, row, flip in ((-half+.003, 0, True), (half-.003, len(profile)-1, False)):
        centre = len(verts)
        verts.append((x, 0, axis))
        uv.append((.5, .5))
        for k in range(sides):
            tri = (centre, row*sides+k, row*sides+(k+1) % sides)
            faces.append(tri[::-1] if flip else tri)
            slots.append(1)
    obj = mesh_object('Ration canister', verts, faces, uv, ['rs_alloy', 'rs_iron'], parent)
    for polygon, slot in zip(obj.data.polygons, slots, strict=True):
        polygon.material_index = slot
        polygon.use_smooth = slot == 0


ASSEMBLIES = [('LitterSheet', flat_sheet), ('LitterCurl', curled_sheet), ('LitterFold', folded_sheet),
              ('LitterBall', crumpled_sheet), ('LitterCanister', canister)]
