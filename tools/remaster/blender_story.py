"""Crew quarters set dressing. Positions are room-local metres, +Z up."""
from math import cos, exp, pi, sin, sqrt, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section, SWATCHES
from cabin_layout import AISLE_HALF, BENCH_ORIGIN, DESK_Z, SEAT_PITCH, SEAT_RADIUS


def group(parent, name, at=(0, 0, 0), angle=0):
    section = Section(parent.parts if isinstance(parent, Section) else parent, name)
    frame = Matrix.Translation(at) @ Matrix.Rotation(angle, 4, 'Z')
    section.frame = parent.frame @ frame if isinstance(parent, Section) else frame
    return section


def sweep(part, name, mat, rows, bevel=0, closed=False):
    """Join rings in order. Leave end caps off a closed sweep."""
    n = len(rows[0])
    m = len(rows)
    faces = []
    for i in range(m if closed else m-1):
        a, b = n*i, n*((i+1)%m)
        for j in range(n):
            k = (j+1)%n
            faces.append((a+j, a+k, b+k, b+j))
    if not closed:
        faces.extend([tuple(range(n)), tuple(range(n*(m-1), n*m))])
    obj = part.solid(name, mat, [tuple(p) for row in rows for p in row], faces, bevel)
    if not bevel:
        for face in obj.data.polygons:
            face.use_smooth = closed or face.index < len(faces)-2
    return obj


def cable(part, name, mat, path, radius, axis=(0, 0, 1)):
    pts = list(map(Vector, path))
    rows = []
    for i, p in enumerate(pts):
        t = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
        u = t.cross(Vector(axis)).normalized()
        v = t.cross(u)
        rows.append([p+radius*(u*cos(k*tau/10)+v*sin(k*tau/10)) for k in range(10)])
    return sweep(part, name, mat, rows)


def disk(part, name, mat, x, y, low, high, radius, count=32):
    row = [(x+radius*cos(tau*j/count), y+radius*sin(tau*j/count)) for j in range(count)]
    sweep(part, name, mat, [[(a, b, z) for a, b in row] for z in (low, high)],
          min(.0015, (high-low)*.22))


def kitbag(root):
    # A slack, compressed end at the foot of the spare bunk. Shape the straps
    # on the same cross sections as the bag so they follow its creases.
    bag = group(root, 'Travel kit', (-2.14, -4.854, -.753), -.184)
    def curve(a):
        return (1 if a >= 0 else -1)*abs(a)**.58

    def cloth(x, angle, extra=0):
        y, z = curve(cos(angle)), curve(sin(angle))
        end = max(0, (abs(x)-.314)/.085)
        size = sqrt(1-.46*end**2)
        crease = .006*sin(43*x+3*z)*cos(6*angle+x)+.0035*sin(78*x-4*angle)
        pinch = .013*exp(-((abs(x)-.218)/.045)**2)
        r = size*(.223+crease-pinch)+extra
        h = size*(.184+crease*.84-pinch-.012*cos(10*x))+extra
        return (x, y*r, .176+z*h+.008*sin(6*x+angle))

    def belt(name, mat, a, b, extra, thick, steps):
        rings = [(a+(b-a)*j/steps, extra) for j in range(steps+1)]
        rings += [(x, off-thick) for x, off in reversed(rings)]
        sweep(bag, name, mat, [[cloth(x, i*tau/64, offset) for i in range(64)]
                               for x, offset in rings], closed=True)

    sweep(bag, 'Waxed canvas', 'canvas',
          [[cloth(-.398+.796*j/96, i*tau/64) for i in range(64)] for j in range(97)])
    for s in (-1, 1):
        x = s*.218
        belt('Compression webbing', 'web', x-.036, x+.036, .009, .016, 12)
        for edge in (-.027, .027):
            belt('Woven selvedge', 'band', x+edge-.002, x+edge+.002, .0108, .004, 2)
        belt('Bound end', 'web', s*.374, s*.392, .006, .012, 5)
        # A low side pocket and metal keeper on the end of the roll.
        bag.box('End pocket', 'web', s*.397, 0, .171, .048, .303, .226, .022)
        bag.box('Pocket flap', 'canvas', s*.422, 0, .205, .024, .273, .128, .011)
        bag.box('Keeper', 'rim', s*.436, 0, .157, .011, .076, .036, .005)
        bag.box('Clasp', 'iron', x, .211, .187, .101, .033, .094, .012)
        bag.box('Catch', 'rim', x, .233, .193, .079, .015, .055, .006)
        bag.box('Slot', 'seal', x, .241, .201, .047, .004, .011, .0015)
        for j in range(2):
            bag.box('Rescue orange', 'signal', x, .229, .163+j*.009, .062, .005, .005, .001)
        bag.box('Lug', 'iron', x, .037, .342, .084, .075, .041, .012)
        disk(bag, 'Rivet', 'rim', x, .037, .361, .367, .014)
    # A soft folded handle with a stitched leather grip.
    rows = []
    for i in range(41):
        t = i/40
        x = (t-.5)*.432
        z = .345+.102*sin(pi*t)**.72
        y = .037+.046*sin(pi*t)
        rows.append([(x, y+u, z+v) for u,v in
                     [(-.023, -.008), (.023, -.008), (.023, .008), (-.023, .008)]])
    sweep(bag, 'Handle', 'web', rows, .003)
    bag.box('Grip', 'oxide', 0, .083, .443, .177, .063, .043, .018)
    bag.box('Document sleeve', 'web', 0, .21, .176, .298, .073, .177, .027)
    bag.box('Outer fold', 'canvas', 0, .244, .202, .275, .023, .089, .011)
    bag.box('Unit flash', 'signal', .059, .256, .203, .125, .005, .049, .002)
    for x in (.079, .096):
        bag.box('Watch stripe', 'linen', x, .259, .203, .009, .003, .044, .001)
    for x in (-.102, -.074):
        bag.knob('Snap', 'rim', x, .253, .19, .009, .007)
    for i in range(15):
        bag.box('Overstitch', 'band', -.118+i*.017, .247, .128, .01, .003, .002, .0007)


def print_value(face, text):
    """Convert Blender's built-in numerals to a thin, opaque inlay in the window."""
    font = bpy.data.curves.new('Pazaak value', 'FONT')
    font.body = text
    font.resolution_u = 5
    font.fill_mode = 'FRONT'
    obj = bpy.data.objects.new('Numeral tooling', font)
    face.parts.objects.link(obj)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.curves.remove(font)
    coords = [v.co.copy() for v in mesh.vertices]
    low, high = [Vector([op(p[i] for p in coords) for i in range(3)]) for op in (min, max)]
    scale = min(.038/(high.x-low.x), .019/(high.y-low.y))
    for v in mesh.vertices:
        v.co = (v.co-(low+high)*.5)*scale
    uv = mesh.uv_layers.new(name='Inlay')
    for loop in mesh.loops:
        uv.data[loop.index].uv = mesh.vertices[loop.vertex_index].co.xy
    mesh.materials.append(bpy.data.materials['rs_bone'])
    label = bpy.data.objects.new('Value '+text, mesh)
    face.parts.objects.link(label)
    label.matrix_world = face.frame @ Matrix.Translation((0, .006, .0062))


def pazaak_card(game, x, y, angle, value=None, *, side=False, z=.0021):
    """K1's main, fixed-sign and reverse faces in the physical travel set."""
    face = group(game, 'Pazaak card', (x, y, z), angle)
    back = value is None
    ink = 'iron' if back else 'chartreuse'
    if side:
        ink = 'cobalt' if value > 0 else 'crimson'
    face.box('Rolled frame', 'alloy', 0, 0, .0015, .076, .103, .003, .0013)
    face.box('Enamel panel', ink, 0, .004, .0029, .056, .071, .0013, .0005)
    face.box('Lower panel', ink, 0, -.043, .003, .056, .014, .0014, .0006)
    # Diamond tips peeking out behind the central black value window.
    logo = group(face, 'Diamond', (0, .006, 0), pi/4)
    logo.box('Pressed foil', 'pearl', 0, 0, .003675, .038, .038, .00105, .0003)
    face.box('Value bezel', 'rim', 0, .006, .00435, .048, .032, .0011, .0004)
    face.box('Value window', 'pearl' if back else 'seal',
             0, .006, .005, .044, .027, .0011, .0003)
    disk(face, 'Corner badge', ink, .024, .039, .003, .0043, .009, 16)
    if side:
        # A separate sign badge keeps the modifier legible at a shallow angle.
        badge = group(face, 'Sign', (.024, .039, .00425), 0)
        sign = [(-5,-1), (5,-1), (5,1), (-5,1)]
        if value > 0:
            sign = [(-5,-1), (-1,-1), (-1,-5), (1,-5), (1,-1), (5,-1),
                    (5,1), (1,1), (1,5), (-1,5), (-1,1), (-5,1)]
        sweep(badge, 'Polarity', 'bone',
              [[(u*.001, v*.001, h) for u,v in sign] for h in (0, .00085)], .0002)
    if not back:
        print_value(face, f'{value:+}' if side else str(value))



def watch_game(root):
    # The two neighbours look along the bench, across the second cushion.
    # Keep the draw pile towards the open floor, within reach of either hand.
    angle = 1.5*SEAT_PITCH
    r = SEAT_RADIUS-.047
    at = (BENCH_ORIGIN[0]+AISLE_HALF+r*sin(angle), BENCH_ORIGIN[1]+r*cos(angle), -.713)
    game = group(root, 'Unfinished hand', at, -pi/2-angle)
    # Soft felt beds into the leather. Keep the rigid leaves clear of its crown.
    game.box('Felt base', 'web', 0, 0, -.046, .408, .368, .048, .018)
    for s in (-1, 1):
        game.box('Folding leaf', 'oxide', 0, s*.103, -.012, .45, .202, .024, .008)
        game.box('Baize', 'duvet', 0, s*.099, -.001, .42, .182, .006, .002)
        game.box('Corner binding', 'band', 0, s*.187, .002, .396, .005, .003, .001)
        for x in (-.215, .215):
            game.box('Edge binding', 'rim', x, s*.100, -.002, .011, .177, .012, .004)
            disk(game, 'Stud', 'rim', x, s*.165, .003, .005, .0035, 12)
        for x in (-.137, .137):
            game.box('Latch', 'rim', x, s*.205, -.014, .042, .009, .016, .003)
    # Alternating knuckles around a single pin on the fold line.
    game.box('Spine', 'seal', 0, 0, -.012, .435, .012, .020, .003)
    for i in range(-3,4):
        x = i*.061
        cable(game, 'Hinge', 'rim' if i%2 else 'iron', [(x-.03,0,0), (x+.03,0,0)], .005)
    for s in (-1,1):
        disk(game, 'Pivot', 'alloy', s*.216, 0, -.005, .004, .006, 12)

    # Near player stands on 19 after the second draw. The far player draws
    # a third main card, plays -4 to get back under 20 and can still draw.
    # Each row reads left to right from its owner's edge of the board.
    pazaak_card(game, -.141, -.087, -.043, 9)
    pazaak_card(game, -.053, -.086, .036, 8)
    pazaak_card(game, .035, -.089, -.081, 2, side=True)
    pazaak_card(game, .133, .092, pi+.033, 10)
    pazaak_card(game, .044, .088, pi-.018, 5)
    pazaak_card(game, -.044, .089, pi+.053, 8)
    pazaak_card(game, -.134, .082, pi-.117, -4, side=True)

    # Two short sprung retainers leave the sides open to lift the next card.
    for s in (-1, 1):
        game.box('Deck stop', 'rim', .143, -.088+s*.056, .015, .049, .005, .027, .002)
    game.box('Main deck', 'alloy', .143, -.088, .016, .076, .103, .028, .003)
    for i in range(5):
        game.box('Deck edge', 'iron', .143, -.088, .006+i*.005, .078, .105, .0016, .0006)
    pazaak_card(game, .143, -.088, -.038, z=.0301)
    # Two filled set markers each. The third socket is still empty.
    for s in (-1, 1):
        for i in range(3):
            x, y = s*(i-1)*.033, -s*.165
            disk(game, 'Score socket', 'iron', x, y, .0019, .004, .013, 16)
            disk(game, 'Set marker', 'ochre' if i < 2 else 'seal', x, y, .0039, .0053, .009, 16)



def station(root):
    phone = group(root, 'Watch headset', (1.173, 6.717, DESK_Z), -.33)
    # The earpads rest on the desk. The bow sits between the two yokes.
    for s in (-1, 1):
        x = .101*s
        disk(phone, 'Cushion', 'web', x, -.04, 0, .03, .059)
        disk(phone, 'Ear shell', 'iron', x, -.04, .029, .056, .062)
        disk(phone, 'Bead', 'rim', x, -.04, .055, .062, .053)
        disk(phone, 'Watch colour', 'signal', x, -.04, .061, .068, .048)
        disk(phone, 'End cap', 'seal', x, -.04, .067, .073, .033, 16)
        for i in range(4):
            phone.box('Slot', 'alloy', x, -.055+i*.01, .073, .037, .004, .003, .001)
        phone.box('Slide', 'rim', .117*s, .036, .039, .036, .09, .017, .006)
        phone.box('Band socket', 'seal', .117*s, .068, .04, .045, .055, .029, .007)
    for name, mat, radius, width, height in [('Spring', 'rim', .117, .026, .009),
                                            ('Padding', 'web', .113, .039, .025)]:
        rows = []
        for i in range(33):
            a = (.185+.63*i/32 if mat == 'web' else i/32)*pi
            rows.append([((radius+u*width)*cos(a), .067+(radius+u*width)*sin(a), .04+v*height)
                         for u,v in [(-.5,-.5), (.5,-.5), (.5,.5), (-.5,.5)]])
        sweep(phone, name, mat, rows, .003)
    cable(phone, 'Boom', 'iron', [(-.137,-.05,.044), (-.16,-.088,.04),
                                    (-.144,-.131,.03), (-.095,-.166,.022),
                                    (-.032,-.178,.016)], .006)
    phone.box('Pickup', 'seal', -.026, -.178, .017, .058, .027, .028, .01)
    phone.box('Live', 'led', -.014, -.183, .031, .012, .006, .003, .001)
    for y in (-.049, -.036):
        phone.box('Watch stripe', 'bone', .062, y, .068, .011, .007, .003, .001)


def watch_lead(root):
    """Run from the outer ear shell to a right-angle plug on the return."""
    desk = group(root, 'Comms lead', (0, 0, DESK_Z))
    jack = group(desk, 'Recessed jack', (.604, 7.351, 0))
    disk(jack, 'Rebate', 'iron', 0, 0, 0, .004, .034)
    disk(jack, 'Ferrule', 'rim', 0, 0, .003, .007, .028, 12)
    disk(jack, 'Socket', 'seal', 0, 0, .006, .009, .021)
    disk(jack, 'Elbow', 'iron', 0, 0, .008, .037, .016, 16)
    disk(jack, 'Cap', 'alloy', 0, 0, .036, .039, .012, 16)
    jack.box('Angle', 'iron', 0, -.017, .023, .026, .036, .024, .006)
    for i in range(5):
        y = -.034 - .005*i
        cable(jack, 'Boot', 'signal' if i == 0 else 'seal',
              [(0, y, .023), (0, y-.004, .023)], .011-.001*i)

    # Tangent joins, with the slack resting on the desk between the ends.
    r = .0045
    path = []
    def bend(a, b, c, d):
        a, b, c, d = map(Vector, (a, b, c, d))
        for i in range(0 if not path else 1, 17):
            t = i/16
            u = 1-t
            path.append(a*u**3 + b*(3*t*u*u) + c*(3*t*t*u) + d*t**3)

    bend((1.306, 6.645, .042), (1.371, 6.623, .042),
         (1.427, 6.631, r), (1.445, 6.724, r))
    bend(path[-1], (1.481, 6.910, r), (1.238, 7.094, r), (1.005, 7.003, r))
    bend(path[-1], (.772, 6.912, r), (.604, 7.041, r), (.604, 7.184, r))
    bend(path[-1], (.604, 7.239, r), (.604, 7.261, .023), (.604, 7.295, .023))
    cable(desk, 'Flexible lead', 'seal', path, r)
    cable(desk, 'Ear strain relief', 'iron', path[:3], .009)
    cable(desk, 'Crimp', 'rim', path[2:4], .007)


def side_deck(root):
    """Spare cards in a pocket case beside the other terminal."""
    case = group(root, 'Side deck case', (-1.921, 6.865, DESK_Z), .21)
    box = case.box
    box('Shell', 'oxide', 0, 0, .005, .212, .139, .010, .004)
    box('Lining', 'web', 0, 0, .010, .202, .130, .004, .001)
    for side in (-1, 1):
        box('Cheek', 'oxide', side*.102, 0, .022, .008, .139, .028, .002)
        box('Lip', 'rim', 0, side*.066, .022, .197, .007, .028, .002)
        box('Hinge', 'band', side*.069, .069, .040, .044, .013, .014, .005)
        # Thin dividers keep a thumb gap either side of the stacks.
        x = side*.046
        for i in range(3):
            box('Card edge', 'alloy', x, 0, .014+i*.004, .076, .103, .004, .0009)
        face_up = side < 0
        pazaak_card(case, x, 0, 0, -3 if face_up else None, side=face_up, z=.024)
        # Webbing slips down the clearance at the sides of each stack.
        path = [(-.041,.011,-.002,0), (-.041,.024,-.002,.001),
                (-.038,.028,-.001,.002), (.038,.028,.001,.002),
                (.041,.024,.002,.001), (.041,.011,.002,0)]
        sweep(case, 'Deck strap', 'web',
              [[(x+u, -.048, h), (x+u, -.033, h),
                (x+u+dx, -.033, h+dz), (x+u+dx, -.048, h+dz)]
               for u,h,dx,dz in path], .0005)
    box('Divider', 'iron', 0, 0, .021, .004, .125, .021, .001)
    box('Catch', 'band', 0, -.070, .024, .033, .010, .023, .003)
    box('Release', 'seal', 0, -.075, .023, .019, .004, .009, .001)

    # The lining clears the straps with the lid folded down. The hinge
    # holds the cover partway open, leaving just one coloured face visible.
    lid = group(case, 'Open lid', (0, .069, .041))
    lid.frame @= Matrix.Rotation(1.90, 4, 'X')
    lid.box('Cover', 'oxide', 0, .069, 0, .212, .138, .010, .004)
    lid.box('Binding', 'rim', 0, .069, .005, .193, .122, .002, .0008)
    lid.box('Padded lining', 'duvet', 0, .069, .007, .187, .116, .003, .001)
    lid.box('Tongue', 'band', 0, .139, .008, .026, .009, .012, .002)



def caf(root):
    table = group(root, 'Spilled caf', (2.405, 6.886, DESK_Z), -.52)
    cup = group(table, 'Tipped beaker', (0, 0, .066))
    cup.frame @= Matrix.Rotation(pi/2, 4, 'X')

    def lathe(name, mat, profile):
        sweep(cup, name, mat, [[(r*cos(tau*i/48), r*sin(tau*i/48), z) for i in range(48)]
                               for r,z in profile], .0007, closed=True)

    lathe('Double wall', 'rim', [(.055,0), (.061,.007), (.064,.164),
                               (.065,.17), (.059,.17), (.058,.013), (.055,.01)])
    disk(cup, 'Bottom', 'iron', 0, 0, .002, .011, .057)
    lathe('Heel', 'iron', [(.058,.004), (.066,.005), (.066,.018), (.059,.02)])
    lathe('Lip', 'alloy', [(.063,.155), (.066,.157), (.066,.17), (.063,.169)])
    lathe('Insulated grip', 'oxide', [(.06,.036), (.064,.038), (.065,.127), (.061,.129)])
    for i in range(7):
        z = .043+i*.012
        lathe('Knurl', 'ruby', [(.063,z), (.0657,z+.001), (.0657,z+.007), (.063,z+.008)])
    # A shallow remnant inside the cup follows the low side of the rim.
    cup.box('Last sip', 'caf', 0, -.057, .085, .039, .009, .152, .004)

    # An uneven meniscus, a narrow runnel and isolated droplets, all above
    # the desk skin. The larger pool meets the underside of the rolled lip.
    def drop(x, y, rx, ry, skew=0):
        rows = []
        for scale, z in ((1,.00012), (.975,.00066), (.93,.00112), (.72,.00128), (.32,.00133)):
            row = []
            for i in range(44):
                a = tau*i/44
                r = scale*(1+.09*sin(5*a)+.062*cos(7*a)+.12*sin(3*a))
                row.append((x+rx*r*cos(a)+skew*r*sin(a), y+ry*r*sin(a), z))
            rows.append(row)
        sweep(table, 'Caf', 'caf', rows)
    drop(-.039,-.239,.108,.092,.035)
    for x,y,r in [(.087,-.265,.008), (.063,-.273,.004), (-.149,-.172,.014),
                  (-.125,-.154,.006), (-.18,-.205,.005), (.029,-.339,.009),
                  (.006,-.36,.004), (.129,-.217,.013), (-.067,-.352,.006)]:
        drop(x, y, r, r*.77)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Crew quarters'
    scene.unit_settings.system = 'METRIC'
    swatches = dict(SWATCHES, canvas='89866a', web='363934', signal='d36a32',
                    bone='ebe4cc', duvet='364562', linen='b9b7b0', band='ab8350',
                    cobalt='1838af', crimson='b81e19', chartreuse='a7a214',
                    ochre='cc9143', caf='562c17')
    for mat, color in swatches.items():
        surface = bpy.data.materials.new('rs_'+mat)
        surface.diffuse_color = (*[(v/255)**2.2 for v in bytes.fromhex(color)], 1.)
    for name, makers in [('BerthKit', [kitbag]), ('Cards', [watch_game]),
                         ('Watch', [station, watch_lead, side_deck]), ('Spare props', [caf])]:
        collection = bpy.data.collections.new(name)
        collection.hide_viewport = collection.hide_render = name == 'Spare props'
        scene.collection.children.link(collection)
        for make in makers:
            make(collection)
    bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.color_type = 'MATERIAL'
            area.spaces.active.shading.show_cavity = True
            area.spaces.active.region_3d.view_distance = 11
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--')+1]).resolve())
