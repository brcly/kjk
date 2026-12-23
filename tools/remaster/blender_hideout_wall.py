"""Taris apartment side walls. Local +Y is into each bay."""

from functools import partial
from math import ceil, dist, hypot, sin, pi

import bpy
from mathutils import Matrix

from blender_bunk import mesh_object
from blender_headwall import Section
from blender_hideout_dressing import cobweb
from blender_hideout_panels import bar, panel
from hideout_bays import bays


def bend(start, c1, c2, end, steps):
    for i in range(1, steps+1):
        t = i/steps
        u = 1-t
        yield tuple(u**3*a + 3*u*u*t*b + 3*u*t*t*c + t**3*d
                    for a, b, c, d in zip(start, c1, c2, end))


def skin(parent, name, slot, left, right, path, *, lamp=False):
    """Continuous normals and arc-length UVs, including the grazing underside."""
    n = ceil((right-left)/.128)
    vertices, faces, uv = [], [], []
    distance = 0
    for j, (y,z) in enumerate(path):
        if j:
            distance += dist(path[j-1], (y,z))
        for i in range(n+1):
            x = left+(right-left)*i/n
            vertices.append((x,y,z))
            uv.append((i/n, j/(len(path)-1)) if lamp else (x, distance))
            if i and j:
                k = len(vertices)-1
                faces.append((k-n-2, k-n-1, k, k-1))
    return mesh_object(name, vertices, faces, uv, ['rs_'+slot], parent)


def turn(parent, s, half, lit):
    # Preserve the four original chord landmarks while easing into the
    # upright and the rolled metal return under the projecting upper wall.
    path = [(0,2.184 if lit else 2.25)]
    path.extend(bend(path[-1], (-.017,2.42), (-.256,2.71), (-.541,2.85), 16))
    path.extend(bend(path[-1], (-.826,2.99), (-1.05,3.062), (-1.623,3.075), 19))
    skin(parent, 'Coved plaster', 'soffit' if lit else 'vault', -half, half, path)
    # Two joints divide the plain cove, each a little proud of the plaster.
    seam = []
    for a, b, c in zip([path[0], *path], path, [*path[1:], path[-1]]):
        y, z = c[0]-a[0], c[1]-a[1]
        seam.append((b[0]-.003*z/hypot(y, z), b[1]+.003*y/hypot(y, z)))
    for x in (-half/3, half/3):
        skin(parent, 'Cove joint', 'gasket', x-.007, x+.007, seam)
    s.profile('Crown return', 'channel',
              [(-1.62,3.071), (-1.71,2.999), (-1.805,2.999), (-1.983,3.148),
               (-1.983,3.16), (-1.62,3.16)], -half, half, .003, across=True)


def web(extension, parent, *, end=False):
    # A single structural cheek from floor to high wall. At each step
    # the cheek also closes the two-metre difference in bay depths.
    s = Section(parent, 'Divider')
    # The deck terminates at the wall datum. Sink each bevel below that
    # plane to avoid exposing the exterior at a grazing angle.
    front = [(-.090,-.012), (-.090,2.19)]
    front.extend(bend(front[-1], (-.112,2.40), (-.34,2.66), (-.613,2.798), 18))
    front.extend(bend(front[-1], (-.754,2.869), (-.839,2.925), (-1.066,2.925), 12))
    if end:
        # The retained window reveals terminate in straight chords.
        # Seat the curve inside their edge through the full turn.
        front = [(y-.051*min(1, max(0, (z-2.19)/.24)), z) for y,z in front]
    front += [(-1.883,2.925), (-2.074,3.075), (-2.074,11.25)]
    back = .565 + extension
    s.profile('Continuous rib', 'ribcoat', front+[(back,11.25), (back,-.012)],
              -.08525, .08525, .002 if end else .009, across=True)
    if end:
        s.profile('Window wall return', 'ribcoat',
                  [(-.09,2.25),(-.275,2.51),(-.617,2.80),(-.949,2.927),
                   (-1.906,2.927),(-2.08,3.08),(-2.08,3.14),(0,3.14),(0,2.25)],
                  -.089,.089,0,across=True)


def neon(parent, s, half, count, dead=()):
    # The lens begins behind the lower lip of the fascia. Its plane
    # drops 150 mm over a run of 361 mm. Keep both end cheeks opaque.
    # The sections listed in `dead` have failed. Their glass gives no
    # light, so the bake and the live bounce light leave them out too.
    length = .391
    light = Section(parent, 'Lamp cassette', (0,0,1.5), rake=-22.62)
    light.box('Back pan', 'ribcoat', 0, length/2, .051, 2*half, length, .038, .005)
    for y,z in [(.012,.013), (length-.012,.028)]:
        light.box('Rolled lip', 'channel', 0, y, z, 2*half, .026, .054, .004)
    for side in (-1,1):
        light.box('Socket', 'ribcoat', side*(half-.017), length/2, .019,
                  .035, length-.045, .059, .004)
    width = (2*half-.06)/count
    for i in range(count):
        x = -half+.03+i*width
        # A shallow bowed lens supplies both visible light and the bake.
        # Run from the far edge towards the lip so the normals face down.
        profile = [(.37-.349*k/10, .014-.014*sin(pi*k/10)) for k in range(11)]
        glass = skin(parent, 'Dead glass' if i in dead else 'Fluted glass',
                     'deadglass' if i in dead else 'stripglass', x, x+width, profile, lamp=True)
        glass.matrix_world = light.frame
        if i:
            # The original clips grip the outer flutes while the paired
            # cores pass straight through the joint.
            for y in (.062, length-.062):
                light.box('Retainer', 'channel', x, y, -.002, .053, .093, .017, .004)
            light.box('Joint', 'channel', x, length/2, 0, .027, .030, .009, .002)
    s.box('Lamp reveal', 'ribcoat', 0, .445, 1.366, 2*half, .196, .034, .004)
    s.box('Apron', 'ribcoat', 0, .019, 1.572, 2*half, .05, .165, .005)


def fascia(s, half, split):
    # Three pressings. One vertical joint and one short diagonal, mirrored
    # by the original wall atlas across the central pier.
    s.box('Shadow behind cover', 'gasket', 0,.036,1.922, 2*half,.035,.555, .002)
    def panel(points):
        s.profile('Cover', 'soffit', [(split*x,z) for x,z in points], 0,.026, .006)
    joint = -.29*half
    panel([(-half,1.653), (joint-.006,1.653), (joint-.006,2.05), (-half,2.05)])
    panel([(joint+.006,1.653), (half,1.653), (half,1.703),
           (half-.50,2.05), (joint+.006,2.05)])
    panel([(half,1.72), (half,2.05), (half-.48,2.05)])
    s.profile('Brow', 'soffit', [(.003,2.064),(-.015,2.076),(-.015,2.165),
              (.001,2.19),(.04,2.19),(.04,2.064)], -half,half,.004,across=True)
    s.profile('Lower fold', 'soffit', [(-.012,1.65),(-.012,1.679),(.002,1.693),
              (.012,1.693),(.012,1.65)], -half,half,.003,across=True)
    s.box('Edge seat', 'channel', 0,-.007,1.645, 2*half,.021,.012,.002)


def sill(parent, s, half, count, index):
    # Deep rectangular pockets in the kick, with a sloped rear surface.
    s.profile('Recess backing', 'gasket',
              [(.007,0), (.124,.188), (.16,.188), (.045,0)],
              -half, half, .002, across=True)
    s.profile('Toe', 'channel', [(-.009,-.012), (.008,.035), (.065,.035), (.052,-.012)],
              -half, half, .003, across=True)
    s.profile('Lip', 'channel', [(.036,.153), (.045,.190), (.16,.19), (.145,.153)],
              -half, half, .003, across=True)
    step = 2*half/count
    s.box('Sill hem', 'channel', 0,.036,.176, 2*half,.021,.021,.003)
    for i in range(count):
        x = -half+i*step
        s.profile('Raked baffle', 'cast',
                  [(.02,.033),(.046,.086),(.077,.086),(.078,.033)],
                  x+.074, x+step-.074, .005, across=True)
    for i in range(count+1):
        x = -half+i*step
        s.profile('Web', 'ribcoat', [(.007,.034),(.036,.154),(.144,.154),(.058,.034)],
                  max(-half,x-.045), min(half,x+.045), .007, across=True)
    ledge = s.profile('Folded ledge', 'channel',
              [(.045,.188),(0,.225),(0,.4125),(.045,.45),(.55,.45),
               (.55,.421),(.071,.389),(.071,.188)], -half,half,.008,across=True)
    # Give each horizontal top one quarter of a shared dust map. Keep
    # the original channel material on the vertical and underside faces.
    mesh = ledge.data
    mesh.materials.append(bpy.data.materials['rs_ledge'])
    for face in mesh.polygons:
        if face.normal.z > .999:
            face.material_index = 1
            for k in face.loop_indices:
                x,y,_ = ledge.matrix_world @ mesh.vertices[mesh.loops[k].vertex_index].co
                mesh.uv_layers.active.data[k].uv = .5+.48*x/half, (index+.05+.90*(y-.045)/.505)/4
    # The joints line up with the outer clips of the light strip above.
    joints = (-half+.03+(2*half-.06)/count, half-.03-(2*half-.06)/count)
    for x in joints:
        s.profile('Ledge joint', 'gasket',
                  [(-.0012,.228),(-.0012,.413),(.0445,.4512),(.545,.4512),
                   (.545,.445),(.05,.445),(.005,.410),(.005,.228)],
                  x-.004, x+.004, 0, across=True)
    s.box('Recess lining', 'join', 0,.563,.900, 2*half,.046,.907, .004)
    backrest(parent, half, joints, index)


def backrest(parent, half, joints, index):
    """Fitted panels between the bench and the light strip.

    The middle pair closes towards a throat, like the sheets in the corner
    niches. The original wall is one plain field, so the seams stay few.
    """
    def at(x, z, out):
        return x, .540-out, z

    low, waist, neck, high = .452, .800, .930, 1.352
    left, right = joints
    mid, width = (left+right)/2, (right-left)/2
    a, b, c, d = mid-.62*width, mid+.62*width, mid-.50*width, mid+.50*width
    for x0, x1 in ((-half, left), (right, half)):
        panel(parent, 'Side panel', 'limewash', [(x0,low),(x1,low),(x1,high),(x0,high)],
              at, .020, sample=.13, gap=.0065)
    panel(parent, 'Back foot', 'limewash',
          [(left,low),(right,low),(right,waist),(b,waist),(d,neck),(c,neck),(a,waist),(left,waist)],
          at, .024, sample=.13, gap=.0065)
    panel(parent, 'Back sheet', 'limewash',
          [(left,waist),(a,waist),(c,neck),(d,neck),(b,waist),(right,waist),(right,high),(left,high)],
          at, .015, sample=.13, gap=.0065)
    side = -1 if index % 2 else 1
    for x, z, w, rows in [(.80, .70, .22, (low, waist)), (-.80, 1.06, .18, (neck, high))]:
        bar(parent, 'join', mid+side*x*width, z, w*width, .020, at, .030 if z < waist else .021, rows,
            sample=.13, gap=.0065)


def quiet_wall(s, half, opening):
    # The curved plaster continues over the cots without a bright lens.
    s.profile('Upper rail', 'channel',
              [(0,2.251),(.09,2.175),(.45,2.10),(.54,2.024),(.565,2.024),
               (.565,2.25),(.07,2.27)], -half,half,.004,across=True)
    for i in range(-2,3):
        s.profile('Rail splice', 'gasket', [(.094,2.168),(.446,2.095),
                  (.446,2.114),(.094,2.187)], i*half/2.6-.008,i*half/2.6+.008,
                  .002,across=True)
    s.profile('Shoe', 'ribcoat',
              [(-.002,-.012),(-.09,.075),(-.09,.113),(.271,.338),(.32,.338),(.32,-.012)],
              -half,half,.004,across=True)
    # Folded plates above the shoe follow its rake on both sides of each bed.
    frame = s.frame
    s.frame = Matrix.Translation((0,-.09,.113)) @ Matrix.Rotation(
        -1.0135, 4, 'X')
    for i in range(3):
        x = (i-1)*(2*half/3)
        w = half/3-.008
        s.profile('Skirting inset', 'channel', [(x-w,.012),(x+w,.012),
                  (x+w,.323),(x+w-.112,.409),(x-w+.112,.409),(x-w,.323)],
                  -.011,.003,.004)
    s.frame = frame
    if opening is None:
        s.profile('Low upstand', 'ribcoat',
                  [(.271,.3375),(.207,.375),(.207,.398),(.333,.60),
                   (.360,.60),(.45,.375),(.45,.3375)], -half,half,.004,across=True)
        s.box('Recess lining', 'vault', 0,.563,1.2, 2*half,.046,1.66,.003)
        s.box('Concealed foot channel', 'channel', 0,.495,.368, 2*half,.098,.016,.002)
        s.box('Concealed lens', 'wash', 0,.495,.377, 2*half-.05,.072,.006,0)
    else:
        # Existing jambs, mattress, sill and rear lining are in the
        # separate recess assembly. Meet them at the original opening.
        s.profile('Inclined threshold', 'channel',
                  [(.271,.3375),(.542,.50),(.57,.50),(.57,.321),(.271,.321)],
                  -half,half,.003,across=True)
        s.box('Lintel', 'vault', 0,.567,1.876, 2*half,.052,.308,.003)
        for a,b in [(-half,opening-1.162),(opening+1.162,half)]:
            s.box('Cheek', 'vault', (a+b)/2,.567,1.111, b-a,.052,1.233,.004)
        for sign in (-1, 1):
            s.profile('Inner end', 'plaster',
                      [(.565,.486),(1.89,.486),(1.89,1.246),(.565,1.735)],
                      *sorted(opening+sign*x for x in (1.16,1.191)), .003, across=True)
        s.profile('Soffit of recess', 'plaster',
                  [(.54,1.725),(1.893,1.225),(1.893,1.277),(.54,1.777)],
                  opening-1.169, opening+1.169, .003, across=True)


def bay(index, depth, a, b, parent):
    s = Section(parent, 'Wall bay')
    half = (b-a)/2+.003
    turn(parent, s, half, depth < 0)
    if index == 0:
        # Overlap the original faceted end return behind the new sweep.
        edge = -half if depth < 0 else half
        s.profile('Entry wall return', 'ribcoat',
                  [(-.046,2.238),(-.201,2.523),(-.56,2.815),(-.928,2.978),
                   (-1.62,3.037),(-2,3.037),(-2,3.17),(.03,3.17),(.03,2.238)],
                  edge-.014,edge+.014,.003,across=True)
    if depth < 0:
        fascia(s, half, 1 if index%2 == 0 else -1)
        # One section of the third strip has died and nobody replaced it.
        neon(parent, s, half, 4 if index == 0 else 5, dead={3} if index == 2 else ())
        sill(parent, s, half, 4 if index == 0 else 5, index)
        if index == 1:
            # Between the opaque rear lip of the light housing and the divider.
            cobweb(s, half, .496, 1.352, .477, .318, .043)
    else:
        opening = (a+b)/2 - (5.337 if index == 1 else 8.740) if index in (1,2) else None
        quiet_wall(s, half, opening)


ASSEMBLIES = [(name, partial(bay, int(name[-1]), depth, a, b))
              for name, depth, a, b in bays()]
ASSEMBLIES += [('PierWeb', partial(web, 2)), ('CentreWeb', partial(web, 0)),
               ('EndWeb', partial(web, 0, end=True))]
