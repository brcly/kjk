"""K1 Taris hideout. Room assemblies and placeables in their original rest poses."""

from pathlib import Path
import sys

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_bunk import mesh_object
from blender_export import export
from blender_headwall import Section
from blender_hideout_chair import chair
from blender_hideout_cloth import bed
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
    bed(parent, ('drape', 'percale'), (-1.394, .10, .255, .46, 1.0), .5365, .5075, .498, 1)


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
    # Solid blocks outside the niche. Low sun came in through the open
    # joint between its end wall and its back.
    for side in (-1, 1):
        s.box('End block', 'join', 1.225*side, -.76, 1.12, .05, 1.42, 1.5, .004)
    s.box('Back block', 'join', 0, -1.45, 1.12, 2.5, .05, 1.5, .004)
    s.box('Mattress', 'seam', 0, -.677, .519, 2.29, 1.308, .047, .016)
    bed(parent, ('duvet', 'linen'), (-1.13, .42, .56, .70, 1.12), .634, .5425, .529, round(10*phase), crown=.018)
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
