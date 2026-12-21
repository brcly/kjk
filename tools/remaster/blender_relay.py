"""K1 08a signal desk, repeaters and the break in the 04a hull at the side hatch."""

from math import cos, pi, sin
from pathlib import Path
import sys

from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_passage import outline
from blender_republic import library
from blender_transfer import register, stamping, transfer_deck, transverse, wall


def repeaters(parent):
    # The original square screens sit in point-up octagons, two over two.
    s = Section(parent, 'End bulkhead')
    s.box('Bulkhead', 'hull', 0, -.117, 1.488, 3.088, .219, 3.00)
    s.box('Heel', 'arch', 0, .011, .063, 3.08, .056, .126)
    s.box('Return', 'frame', 0, .006, 2.98, 3.08, .071, .062)

    def octagon(r):
        return [(r*cos(i*pi/4), r*sin(i*pi/4)) for i in range(8)]

    for i in range(4):
        p = Section(parent, 'Repeater', ((i % 2-.5)*1.358, 0, .871+1.403*(i//2)))
        p.profile('Seat', 'iron', octagon(.634), -.022, .027, .009)
        p.rim('Claret casting', 'enamel', octagon(.612), octagon(.526), .016, .113, .012)
        p.profile('Dish', 'arch', octagon(.537), .019, .057, .009)
        p.rim('Surround', 'belt', outline(.718, .747, .048),
              outline(.619, .648, .018), .049, .099)
        p.rim('Inner lip', 'alloy', outline(.625, .654, .019),
              outline(.601, .630, .016), .053, .089, .002)
        lens = p.box('Amber glass', 'relay', 0, .066, 0, .612, .022, .636, .006, artwork=True)
        for loop in lens.data.uv_layers.active.data:
            u, v = loop.uv
            loop.uv = ((i % 2+u)/2, (i//2+v)/2)
        for side in (-1, 1):
            p.box('Keeper', 'alloy', side*.456, .058, 0, .044, .018, .067)
        p.box('Index', 'iron', 0, .064, -.417, .187, .018, .033)
        p.box('Latch', 'alloy', 0, .077, -.416, .117, .014, .017, .002)


def keyplate(parent, frame, x, y, z, w, h):
    keys = Section(parent, 'Register')
    keys.frame = frame @ Matrix.Translation((x, y, z)) @ Matrix.Diagonal((w, .38, h, 1))
    register(keys, 1.106, .482)


def bank(parent, short=False):
    half, count = (1.1285, 2) if short else (1.7, 3)
    wall(parent, shell_only=True)
    if short:
        for obj in parent.all_objects:
            obj.matrix_world = Matrix.Diagonal((1, half/1.7, 1, 1)) @ obj.matrix_world
    s = Section(parent, 'Sloping cabinets')
    s.box('Curb', 'frame', 4.73, 0, -1.194, 1.14, half*2, .18)
    s.box('Sill', 'grate', 4.34, 0, -1.104, .34, half*2-.022, .014, .003)
    s.box('Nosing', 'alloy', 4.17, 0, -1.11, .036, half*2, .027, .004)
    s.profile('Carcass', 'belt', [(4.48, -1.105), (4.48, -.998), (5.163, -.10),
              (6.16, -.10), (6.16, -1.105)], -half, half)
    s.box('Maroon return', 'arch', 5.61, 0, -.048, .99, half*2, .121)
    s.box('Apron', 'arch', 4.457, 0, -1.052, .084, half*2, .094)
    for i in range(count):
        width = 2*half/count
        p = Section(parent, 'Cabinet', (4.815, -half+width*(i+.5), -.55))
        p.frame @= Matrix.Rotation(pi/2, 4, 'Z') @ Matrix.Rotation(.65, 4, 'X')
        p.box('Enamel', 'locker', 0, .007, 0, width-.011, .064, 1.137, .009)
        p.rim('Flange', 'alloy', outline(.764, .815, .038),
              outline(.712, .761, .028), .031, .063)
        p.box('Cover', 'frame', 0, .043, 0, .726, .021, .777)
        keyplate(parent, p.frame, (i-1)*.167, .073, (.186 if i == 1 else -.169), .245, .46)


def desk(parent):
    s = Section(parent, 'Terminal')
    s.box('Foot', 'belt', 0, -2.28, .055, 2.066, 2.338, .12, .015)
    s.box('Skirt', 'arch', 0, -2.28, .229, 2.15, 2.38, .283, .018)
    bed = [(-1.074, .34), (-1.074, .439), (-.417, .846),
           (.417, .846), (1.074, .439), (1.074, .34)]
    s.profile('Control bed', 'hull', bed, -3.465, -1.095, .012)
    s.profile('End cheek', 'pearl', [(-1.057, .373), (-1.057, .431), (-.409, .834),
              (.409, .834), (1.057, .431), (1.057, .373)], -3.486, -3.453, .006)
    for side in (-1, 1):
        p = Section(parent, 'Skirt cover', (side*.525, -3.464, .217))
        p.frame @= Matrix.Rotation(pi, 4, 'Z')
        p.rim('Rebate', 'frame', outline(.95, .196, .026),
              outline(.895, .143, .021), -.003, .023)
        p.box('Recess', 'arch', 0, .006, 0, .91, .013, .151)
        s.box('Rail', 'alloy', side*1.068, -2.28, .402, .03, 2.37, .047)
        for y in (-3.063, -2.281, -1.499):
            p = Section(parent, 'Key station', (side*.742, y, .645))
            p.frame @= Matrix.Rotation(-side*pi/2, 4, 'Z') @ Matrix.Rotation(1.016, 4, 'X')
            p.box('Housing', 'hull', 0, .005, 0, .769, .047, .759, .009)
            p.rim('Trim', 'alloy', outline(.469, .512, .017),
                  outline(.412, .465, .012), .024, .051, .003)
            keyplate(parent, p.frame, 0, .048, 0, .365, .91)

    # A straight-sided writing surface ending in half an ellipse, divided
    # into two removable pressings. Preserve the groove under object81.
    top = Section(parent, 'Split work surface', rake=90)

    def leaf(side, gap, radius, length):
        return [(side*radius, .17)] + [
            (side*(gap+(radius-gap)*cos(i*pi/64)), -1.648-length*sin(i*pi/64))
            for i in range(33)] + [(side*gap, .17)]

    for side in (-1, 1):
        top.profile('Rolled skirt', 'arch', leaf(side, 0, 1.104, 1.552), .431, .556, .012)
        top.profile('Shadow line', 'seal', leaf(side, .037, 1.009, 1.461), .548, .584)
        shape = leaf(side, .051, .987, 1.437)
        sheet = top.profile('Writing surface', 'crown', shape, .573, .615, .008, artwork=True)
        # The centre of an elliptical leaf is offset from its vertex mean.
        for loop, uv in zip(sheet.data.loops, sheet.data.uv_layers.active.data, strict=True):
            x, z = shape[loop.vertex_index % len(shape)]
            uv.uv = ((abs(x)-.025)/.99, (.211-z)/3.35)
        stamping(sheet, 3 if side < 0 else 7)
        s.box('Support', 'frame', side*.519, 1.26, .26, .182, 2.201, .398, .025)
        s.box('Foot', 'iron', side*.519, 1.26, .046, .236, 2.253, .098, .014)
    s.box('Cable trunk', 'arch', 0, -.519, .368, .505, 1.45, .676, .012)
    s.box('Spine', 'pearl', 0, -1.111, .737, .53, 4.687, .237, .011)
    s.box('Channel', 'arch', 0, -1.112, .852, .343, 4.656, .023)
    s.profile('Receiver', 'frame', [(1.19, .598), (1.19, .84), (1.241, .84),
              (1.666, .599)], -.241, .241, .005, across=True)
    p = Section(parent, 'Live signal', (0, 1.4785, .7175), 60.28)
    p.rim('Bezel', 'iron', outline(.419, .397, .014),
          outline(.342, .324, .006), -.028, .014, .003)
    # Light the surround of the stock moving signal. Leave its centre open.
    p.rim('Amber field', 'signal', outline(.346, .328, .008),
          outline(.216, .216, .005), -.009, .001, .001)
    for y in (-2.94, -1.835, .41):
        height = 3.316 if y > 0 else 3.825
        s.box('Feed', 'alloy', 0, y, (height+.858)/2, .061, .055, height-.858, .007)
        for z in (.91, height-.047):
            s.box('Socket', 'frame', 0, y, z, .138, .133, .106, .009)
            s.box('Collar', 'iron', 0, y, z, .156, .15, .029)


def deck(parent):
    transfer_deck(parent, pads=False)
    s = Section(parent, 'Footing', rake=90)
    # Local to the shifted deck. The side passage interrupts the centre track.
    s.box('Landing', 'passdeck', 5.212, -1.299, -2.736, 2.007, .049, 6.255)
    for pairs, rows in (
        (((-3.639, -2.84), (-2.791, -2.351)), ((-3.496, -1.218), (1.614, 3.893))),
        (((3.156, 3.595), (3.644, 4.443)), ((-3.496, -1.218),)),
        (((4.643, 5.082), (5.131, 5.93), (5.992, 6.431)),
         ((-1.112, .826), (.955, 2.892), (3.012, 4.95))),
    ):
        for a, b in pairs:
            for c, d in rows:
                if a == 4.643 and c == .955:
                    continue
                path = [(u+(a+b)/2-.349, v-(c+d)/2-.822)
                        for u, v in outline(b-a, d-c, .068)]
                s.profile('Load mat', 'loadmat', path, -1.277, -1.267, .002)


def closures(parent):
    s = Section(parent, 'Hatch returns')
    for y, a, b, x in ((-8.564, 4.398, 6.72, 1.765), (6.736, -5.91, -3.58, -.945)):
        offset = -.083 if y < 0 else .083
        s.box('Jamb', 'hull', (a+b)/2, y+offset, 1.49, b-a, .188, 3.02)
        s.box('Stripe', 'arch', (a+b)/2, y, 1.57, b-a, .036, .365)
        s.box('Lintel', 'frame', x, y+offset, 2.963, 5.32, .181, .117)
        s.box('Upper seal', 'liner', .399, y+offset, 3.436, 12.61, .178, .936)
    # On the repeater side the shell recedes a full bay behind the edge
    # of the square instrument plate. Close the entire arc to its crown.
    for y, a, b in ((-8.564, -5.96, -3.90), (6.736, 4.70, 6.76)):
        offset = -.106 if y < 0 else .106
        s.box('Recess end', 'hull', (a+b)/2, y+offset, 1.50, b-a, .191, 3.08)
    s.box('Flat crown backing', 'frame', .399, 5.886, 3.603, 8.6, 1.7, .688)
    s.box('Branch roof', 'frame', 5.57, 1.91, 3.048, 2.061, 6.252, .151)
    s.box('Transom', 'arch', 5.53, 1.91, 2.991, 1.959, 3.122, .078)
    s.box('Deck edge', 'pearl', 5.553, 1.91, .001, 1.996, 6.21, .003, .001)
    # The south reveal follows the actual short cabinet slope, then the
    # waist and soffit. A rectangular end wall hides the opening of the bay.
    end = [(4.552, -.016), (4.552, .17), (4.785, .17), (4.845, .28),
           (5.53, 1.177), (6.414, 1.177), (6.469, 1.388), (6.469, 1.756),
           (6.39, 2.06), (6.23, 2.386), (6.04, 2.635), (5.65, 2.975),
           (6.67, 2.975), (6.67, -.016)]
    s.profile('Cabinet end', 'hull', end, -1.22, -1.186, .004)
    s.box('Kick', 'arch', 5.563, -1.183, .079, 2.011, .023, .159)
    s.box('Northern reveal', 'hull', 5.608, 5.105, 1.49, 2.099, .151, 3.009)
    s.box('Sill', 'arch', 5.588, 5.021, .079, 2.063, .023, .159)
    s.box('Branch header', 'arch', 6.462, 1.91, 2.952, .208, 6.252, .106)
    for sign in (-1, 1):
        s.box('Shoulder', 'hull', 6.608, 1.91+sign*2.899, 1.487, .148, .504, 3.011)
        s.box('Reveal trim', 'pearl', 6.487, 1.91+sign*2.885, 1.465, .111, .425, 2.932)
        p = Section(parent, 'Overdoor', (6.314, 1.91+sign*.757, 2.873))
        p.frame @= Matrix.Rotation(pi/2, 4, 'Z') @ Matrix.Rotation(-.82, 4, 'X')
        p.box('Shroud', 'frame', 0, -.093, 0, 1.51, .227, .34)
        keyplate(parent, p.frame, 0, .044, 0, 1.24, .55)


ASSEMBLIES = [
    ('RelayDeck', deck),
    ('RelayJambs', closures),
    ('RelayRepeaters', repeaters),
    ('RelayDesk', desk),
    ('RelayBank', bank),
    ('RelayShortBank', lambda p: bank(p, short=True)),
    ('RelayBranchRib', lambda p: transverse(p, open_side=True)),
    ('RelayEndRib', lambda p: transverse(p, flat=True)),
]


if __name__ == '__main__':
    dest = Path(sys.argv[sys.argv.index('--')+1]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    library(dest / 'Relay.blend', ASSEMBLIES)
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=.12)
