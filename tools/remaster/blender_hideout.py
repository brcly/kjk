"""K1 Taris hideout. Room assemblies and placeables in their original rest poses."""

from math import cos, exp, sin
from pathlib import Path
import sys

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_bunk import mesh_object
from blender_export import export
from blender_headwall import Section
from blender_hideout_chair import chair
from blender_hideout_dressing import cobweb, dust_sheet
from blender_hideout_ends import ASSEMBLIES as ENDS
from blender_hideout_entry import ASSEMBLIES as ENTRY
from blender_hideout_floor import flooring
from blender_hideout_litter import ASSEMBLIES as LITTER
from blender_hideout_table import table
from blender_hideout_upper import high_walls, ceiling
from blender_hideout_wall import ASSEMBLIES as WALLS
from blender_props import locker
from blender_republic import library
from blender_workshop import bench, light, pier, window


def cot_folds(slot, pillow, u, v, rise):
    """The narrow turnback presses both neighbouring covers into the pad."""
    if slot == 'drape':
        # Start flattening before the folded sheet overlaps the blanket.
        tuck = min(1., max(0., (u-.68)/.17))
        return rise*(1-tuck*tuck*(3-2*tuck)), 0.
    if not pillow:
        # A pair of pinches where the sheet turns down at the two sides.
        return rise+.19*exp(-3*(1-v*v))*sin(8*u+3*v), .009*sin(6*v+1.8)*u**4
    # Short fan folds at the two grasped corners, with a shallow central
    # hollow. Keep the head end still and the underside against the pad.
    along = (u+1)*.5
    across = 1-abs(v)
    pull = across - (.60 if v > 0 else .43)*along - .14*along**2
    fan = exp(-4*along-3*across) * (
        .48*sin(35*pull+.9*v) + .26*sin(53*pull-5*along))
    return rise+fan-.20*exp(-6*(u*u+v*v)), .016*sin(5*v+.2)*exp(-6*along)


def linen(parent, name, slot, bounds, z, depth, puff, phase, *, pillow=False):
    """A continuous sewn cover. Keep the rolls at the edges of the taut centre."""
    x0, x1, width = bounds
    nx = 56 if x1 - x0 > 1 else 22
    ny = 36
    cot = slot in ('percale', 'drape')
    if cot and pillow:
        nx, ny = 38, 72
    verts, faces, uv = [], [], []
    for j in range(ny + 1):
        v = 2*j/ny - 1
        for i in range(nx + 1):
            u = 2*i/nx - 1
            x = x0 + (x1-x0)*(u+1)*.5
            y = width*.5*v
            # Tension at the corners pulls folds diagonally into the cloth.
            x -= .032*u**7*v**6
            if not pillow:
                x += .009*sin(7*y+phase) + .006*v
            y -= .027*v**7*u**6
            crown = ((1-u*u)*(1-v*v))**.36
            roll = sin(13*x + 5*y + phase + 1.4*sin(8*y-3*x))
            folds = (.23*roll + .15*sin(21*y+7*x+phase)
                     + .39*sin(43*x-13*y+sin(17*y))*v**4
                     + .31*sin(32*y+10*x+phase)*u**4)
            if pillow:
                folds *= .29 if cot else .46
                folds -= .38*exp(-9*((u+.12)**2 + .5*(v-.14)**2))
                folds += .17*sin(58*y+3*u+phase)*u**6 * (v*v if cot else 1)
            rise = 1+folds
            if cot:
                rise, shift = cot_folds(slot, pillow, u, v, rise)
                x += shift
            verts.append((x, y, z + depth + puff*crown*rise))
            uv.append((.5+.47*u, .5+.47*v))
            if i < nx and j < ny:
                k = j*(nx+1)+i
                faces.append((k, k+1, k+nx+2, k+nx+1))
    # Turn the cloth over a radiused edge. Close underneath to stop light
    # passing through the unsupported foot or the mouth of a sleeping niche.
    ring = [*range(nx), *(i*(nx+1)+nx for i in range(ny)),
            *range((ny+1)*(nx+1)-1, ny*(nx+1), -1),
            *(i*(nx+1) for i in range(ny, 0, -1))]
    outline = [verts[k] for k in ring]
    border = [uv[k] for k in ring]
    for f, dr in ((.84, .005), (.60, .007), (.30, .006), (.08, .002), (0, -.005)):
        start = len(verts)
        for k, (x, y, _) in enumerate(outline):
            a, b = outline[k-1], outline[(k+1) % len(ring)]
            dx, dy = b[0]-a[0], b[1]-a[1]
            r = dr/(dx*dx+dy*dy)**.5
            verts.append((x+dy*r, y-dx*r, z+f*depth))
            u, v = border[k]
            spread = (1-f)*.025/(dx*dx+dy*dy)**.5
            uv.append((u+spread*dy, v-spread*dx))
            m = (k+1) % len(ring)
            faces.append((ring[k], start+k, start+m, ring[m]))
        ring = list(range(start, len(verts)))
    faces.append(tuple(reversed(ring)))
    mesh_object(name, verts, faces, uv, ['rs_'+slot], parent)


def cot(parent):
    # Local +X is the head. Both instances share the stock pivot and rig.
    s = Section(parent, 'Cantilever')
    s.profile('Folded support', 'ceramic',
              [(.463, .314), (.832, .002), (1.444, .002), (1.444, .727),
               (1.255, .727), (1.096, .482), (.463, .482)], -.569, .569, .014)
    s.profile('Heel plate', 'cast', [(.815, .039), (1.444, .039), (1.444, .002),
                                    (.833, .002)], -.570, .570, .005)
    s.box('Lower pan', 'cast', -.452, 0, .328, 1.975, 1.092, .033, .011)
    s.box('Shadow joint', 'join', -.447, 0, .357, 1.987, 1.09, .031, .007)
    s.box('Bed deck', 'ceramic', -.217, 0, .424, 2.448, 1.109, .12, .018)
    # Six pressings in the edge of the extruded tray, cut into the profile.
    for side in (-1, 1):
        # A folded rail runs back into the heel. Drop the return along
        # the original diagonal rather than stopping it at the tray edge.
        rail = [(-1.35, .315), (.459, .315), (.831, .012), (.896, .012),
                (.896, .068), (.555, .369), (-1.35, .369)]
        s.profile('Rail into heel', 'ceramic', rail, *sorted((side*.514, side*.562)), .007)
        edge = [(-1.352, .563), (-1.443, .48), (-1.443, .455), (-1.34, .526),
                (.49, .526), (.49, .563)]
        for i in range(6):
            x = .392 - i*.069
            edge.extend([(x, .563), (x-.006, .557), (x-.025, .557), (x-.031, .563)])
        s.solid('Fluted side', 'ceramic',
                [(x, side*y, h) for h in (.364, .487) for x, y in edge],
                prism(len(edge)), .003)
        s.box('Apron inset', 'cast', -.708, .564*side, .420, 1.15, .004, .071, .0015)
        s.box('Apron face', 'ceramic', -.708, .567*side, .420, 1.144, .004, .065, .0015)
    s.box('Foot return', 'ceramic', -1.427, 0, .423, .037, .95, .125, .009)
    s.box('Pad', 'seam', -.211, 0, .489, 2.37, 1.073, .037, .014)
    linen(parent, 'Tucked blanket', 'drape', (-1.394, .255, 1.09), .498, .018, .021, .8)
    linen(parent, 'Folded sheet', 'percale', (.132, .448, 1.105), .509, .022, .011, .2)
    linen(parent, 'Compressed pillow', 'percale', (.422, 1.016, 1.075), .496, .028, .043, .6, pillow=True)


def prism(n):
    return [tuple(range(n)), tuple(range(n, n*2)),
            *((k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n))]


def head_panel(parent):
    # Mesh10 slopes 191 mm up and 124 mm back. +Y is the face normal.
    s = Section(parent, 'Inclined head panel')
    a = .124 / (.191**2+.124**2)**.5
    b = .191 / (.191**2+.124**2)**.5
    s.frame = Matrix(((0, -b, a, 1.139), (1, 0, 0, 0), (0, a, b, .5965), (0, 0, 0, 1)))
    s.box('Head casting', 'ceramic', 0, -.051, 0, 1.136, .09, .246, .009)
    s.box('Violet gasket', 'blueglass', 0, -.006, 0, 1.084, .014, .232, .005)
    s.rim('Glass seat', 'blueglass', rectangle(1.082, .23), rectangle(1.032, .193),
          -.004, .009, .003)
    s.box('Prismatic face', 'opaline', 0, .002, 0, 1.045, .004, .198, .0015, artwork=True)


def rectangle(width, height):
    return [(x*width/2, z*height/2) for x, z in ((-1,-1), (1,-1), (1,1), (-1,1))]


def recess(parent, phase, *, web=False):
    # Local +X runs along the wall. The old line195 slopes down at the back.
    s = Section(parent, 'Sleeping recess')
    s.box('Underside', 'join', 0, -.675, .485, 2.332, 1.359, .034, .006)
    s.box('Sill', 'plaster', 0, -.014, .495, 2.346, .062, .058, .009)
    for side in (-1, 1):
        s.box('Jamb', 'plaster', 1.166*side, -.024, 1.112, .052, .085, 1.246, .009)
    s.box('Head return', 'plaster', 0, -.025, 1.72, 2.344, .084, .057, .009)
    if web:
        cobweb(s, 1.143, -.045, 1.694, .407, .251, .049)
    s.box('Backing', 'plaster', 0, -1.339, .86, 2.33, .031, .75, .007)
    s.box('Mattress', 'seam', 0, -.677, .519, 2.29, 1.308, .047, .016)
    linen(parent, 'Recess blanket', 'duvet', (-1.13, .68, 1.284), .529, .023, .024, phase)
    linen(parent, 'Turned edge', 'linen', (.503, .687, 1.287), .548, .018, .009, phase)
    linen(parent, 'Recess pillow', 'linen', (.682, 1.126, 1.19), .528, .033, .058, phase, pillow=True)
    for obj in parent.objects:
        obj.location.y -= .676


ASSEMBLIES = [('Footlocker', locker), ('Pier', pier), ('Window', window), ('RoundTable', table),
              ('Armchair', chair), ('HighSeat', lambda p: chair(p, .467)),
              ('DustSheet', dust_sheet), ('SideTable', lambda p: table(p, lid='patina')),
              ('bench_box155698', bench), ('bench_object5048', light),
              ('cot_object02', cot), ('cot_mesh10', head_panel),
              ('NearRecess', lambda p: recess(p, 1.2, web=True)), ('FarRecess', lambda p: recess(p, 3.7)),
              *WALLS, *ENTRY, ('HighWalls', high_walls), ('Ceiling', ceiling), *ENDS,
              ('Floor', flooring), *LITTER]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Hideout.blend', ASSEMBLIES, style='taris')
    elif args[1:] != ['--export-only']:
        raise ValueError('Supply a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        for node in (('box18', 'mesh03') if name == 'Footlocker' else (name,)):
            # The chairs already sample the long runs of their closed skins.
            spacing = None if node in ('Armchair', 'HighSeat', 'DustSheet', 'huba166', 'huba168', 'Floor') else .135
            if node.startswith('Litter'):
                # The litter grids are already finer than the light samples.
                spacing = None
            if node in ('HighWalls', 'Ceiling', 'EndWalls', 'Ribs', 'CeilingPanels'):
                spacing = .225
            # The pillar's tall panels taper, so they need samples of their own.
            export(dest / (node + '.npz'), node, panel_spacing=spacing, tapers=node == 'Pier')
