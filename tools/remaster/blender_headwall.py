"""Build an editable forward bulkhead in Blender. +Y faces the aisle, +Z is up."""
from math import cos, pi, sin, radians
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector


# Material names are the bindings to the KJK finish library. Swatches are for
# the solid viewport. The two end bays share tooling but can be edited separately.
SWATCHES = {
    'hull': 'c1c0b2', 'ruby': '823631', 'oxide': '502724', 'pearl': 'b6bfc1',
    'seal': '20242a', 'iron': '444c56', 'rim': 'a39988', 'alloy': '737e86',
    'slat': 'dbfaff', 'read': 'ffd897', 'led': '68e3c7', 'lamp': 'ed952e',
    'grate': '44454b', 'vitals': '16404a', 'locker': 'c9c6b6', 'escut': '9da6ae',
}


class Section:
    """Place parts in a local coordinate system, including the raked control deck."""

    def __init__(self, parent, name, center=(0, 0, 0), rake=0):
        self.parts = bpy.data.collections.new(name)
        parent.children.link(self.parts)
        self.frame = Matrix.Translation(center) @ Matrix.Rotation(radians(rake), 4, 'X')

    def solid(self, name, mat, points, faces, edge=.005, artwork=False):
        origin = sum((Vector(p) for p in points), Vector()) / len(points)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([Vector(p)-origin for p in points], [], faces)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh.materials.append(bpy.data.materials['rs_'+mat])
        uv = mesh.uv_layers.new(name='Artwork' if artwork else 'Panel metres')
        if artwork:
            w = max(p[0] for p in points)-min(p[0] for p in points)
            h = max(p[2] for p in points)-min(p[2] for p in points)
        for face in mesh.polygons:
            axis = max(range(3), key=lambda i: abs(face.normal[i]))
            a, b = [(1, 2), (0, 2), (0, 1)][axis]
            for k in face.loop_indices:
                index = mesh.loops[k].vertex_index
                p = points[index]
                if artwork:
                    x, _, z = mesh.vertices[index].co
                    u, v = -.98*x/w, .98*z/h
                    if artwork == 'vertical':
                        u, v = v, u
                    uv.data[k].uv = (.5+u, .5+v)
                else:
                    uv.data[k].uv = (p[a], p[b])
            face.use_smooth = bool(edge)
        obj = bpy.data.objects.new(name, mesh)
        self.parts.objects.link(obj)
        obj.matrix_world = self.frame @ Matrix.Translation(origin)
        if edge:
            bevel = obj.modifiers.new('Rolled edge', 'BEVEL')
            bevel.width = edge
            bevel.segments = 3 if edge >= .009 else 2
            bevel.angle_limit = radians(22)
            bevel.harden_normals = True
            obj.modifiers.new('Face weighting', 'WEIGHTED_NORMAL').keep_sharp = True
        return obj

    def profile(self, name, mat, outline, low, high, edge=.005, across=False, artwork=False):
        points = [(d, a, b) if across else (a, d, b)
                  for d in (low, high) for a, b in outline]
        n = len(outline)
        faces = [tuple(range(n)), tuple(range(n, 2*n))]
        faces += [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)]
        return self.solid(name, mat, points, faces, edge, artwork)

    def box(self, name, mat, x, y, z, w, d, h, edge=.005, artwork=False):
        outline = [(x+a*w/2, z+b*h/2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return self.profile(name, mat, outline, y-d/2, y+d/2, edge, artwork=artwork)

    def rim(self, name, mat, outer, inner, back, front, edge=.005):
        # Two closed loops form a real opening. Its return is visible at grazing angles.
        n = len(outer)
        assert n == len(inner)
        points = [(x, y, z) for y, contour in ((back, outer), (front, outer),
                                             (front, inner), (back, inner)) for x, z in contour]
        faces = []
        for row in range(4):
            for i in range(n):
                a, b = row*n, ((row+1)%4)*n
                j = (i+1)%n
                faces.append((a+i, a+j, b+j, b+i))
        return self.solid(name, mat, points, faces, edge)

    def knob(self, name, mat, x, y, z, r, d, count=20):
        circle = [(x+r*cos(i*2*pi/count), z+r*sin(i*2*pi/count)) for i in range(count)]
        return self.profile(name, mat, circle, y, y+d, min(d*.22, r*.13))

    def bolt(self, x, y, z):
        self.knob('Captive fastener', 'rim', x, y-.002, z, .014, .006, 12)
        self.knob('Hex recess', 'seal', x, y+.003, z, .006, .002, 6)


def lamps(parent, side):
    bay = Section(parent, '01   /   Diffuser cassette')
    box = bay.box

    def outline(inset):
        # The outer cheek follows the hull down to the waist rail.
        left, right = 1.49+inset, 4.555-inset
        low, high = .082+inset, 1.403-inset
        arc = [(right-(.525-inset)*(1-cos(a)), high-(.877-inset)*(1-sin(a)))
               for a in (i*pi/32 for i in range(17))]
        contour = [(left, low+.077), (left+.077, low), (right-.056, low),
                   (right, low+.056), *arc, (left+.077, high), (left, high-.077)]
        return [(side*x, z) for x, z in contour]

    bay.profile('Recess pan', 'iron', outline(0), .026, .137, .019)
    for name, mat, lo, hi, back, front, edge in [
        ('Clamshell', 'iron', .004, .196, .128, .274, .018),
        ('Enamel surround', 'pearl', .014, .132, .267, .332, .015),
        ('Fine reveal', 'rim', .13, .152, .272, .315, .004),
        ('Light trap', 'seal', .15, .215, .128, .277, .009),
    ]:
        bay.rim(name, mat, outline(lo), outline(hi), back, front, edge)
    # Four tapered lengths echo the original fixture. Each has an individual
    # diffuser, ceramic end sockets and a projecting metal visor.
    for i, end in enumerate((4.321, 4.301, 4.227, 4.079)):
        z = .399+i*.227
        x, width = side*(end+1.74)/2, end-1.74
        box('Lamp trough', 'alloy', x, .149, z, width+.05, .036, .202, .01)
        glass = 'alloy' if side < 0 and i == 2 else 'slat'
        box('Fluted opal glass', glass, x, .20, z, width-.066, .093, .181, .025, True)
        box('Cutoff blade', 'iron', x, .217, z+.102, width+.014, .146, .022, .006)
        box('Polished leading edge', 'rim', x, .29, z+.10, width, .01, .012, .003)
        for sign in (-1, 1):
            dx = x+sign*(width/2-.011)
            box('End socket', 'iron', dx, .207, z, .073, .114, .176, .017)
            box('Ferrule', 'rim', dx-sign*.034, .214, z, .019, .087, .16, .004)
            bay.knob('Socket screw', 'alloy', dx, .264, z, .018, .009, 8)
    for dx in (1.9, 3.925):
        for z in (.082+.071, 1.403-.071):
            box('Keeper', 'alloy', side*dx, .333, z, .158, .026, .085, .009)
            for sign in (-1, 1):
                bay.bolt(side*dx+.047*sign, .346, z)
    for x, z in ((1.56, .234), (1.56, 1.246), (4.475, .238), (4.09, 1.33)):
        bay.bolt(x*side, .332, z)
    # The upper crossmember captures the ends of the ceiling rails.
    box('Lintel', 'iron', side*2.908, .144, 1.479, 3.178, .295, .151, .024)
    box('Lintel return', 'oxide', side*2.92, .284, 1.477, 3.148, .08, .097, .013)
    for i in range(2):
        box('Seam', 'alloy', side*(2.51+1.255*i), .324, 1.478, 1.19, .012, .016, .003)
    box('Track shoe', 'pearl', side*1.804, .185, 1.743, .337, .329, .523, .026)
    box('Track lock', 'ruby', side*1.804, .215, 1.662, .351, .313, .117, .016)

def headrail(parent, side):
    bed = Section(parent, '02   /   Bunk recess', (side*(1.897 if side < 0 else 1.913), 0, 0))
    box = bed.box
    box('Recess', 'oxide', 0, .087, -.316, 1.764, .109, .794, .023)
    for j in range(6):
        box('Padded bolster', 'iron', (j-2.5)*.244, .144, -.384, .23, .099, .63, .03)
    box('Reading ledge', 'ruby', 0, .176, .012, 1.785, .218, .11, .022)
    box('Downlight recess', 'seal', 0, .196, -.045, 1.368, .144, .026, .009)
    box('Task light', 'read', 0, .191, -.058, 1.283, .103, .021, .008)
    box('Switch plinth', 'seal', side*.786, .169, -.271, .123, .124, .359, .022)
    for j, name in enumerate(('lamp', 'rim', 'led')):
        bed.knob('Reading control', name, side*.786, .23, -.171-j*.093, .028, .019)

    bay = Section(parent, '03   /   Service lockers')
    box = bay.box
    x = side*3.729
    box('Kick recess', 'iron', x, .111, -1.224, 1.695, .192, .184, .029)
    box('Floor light', 'read', x, .205, -1.19, .803, .024, .019, .007)
    box('Locker surround', 'iron', x, .076, -.775, 1.695, .141, .806, .026)
    for sign in (-1, 1):
        dx = x+sign*.413
        box('Access hatch', 'locker', dx, .14, -.78, .802, .118, .742, .028, True)
        box('Handle recess', 'seal', dx, .199, -.56, .325, .019, .097, .009)
        box('Flush pull', 'alloy', dx, .215, -.545, .249, .041, .049, .009)
        box('Grip', 'rim', dx, .237, -.539, .193, .009, .014, .003)
        for j in range(3):
            box('Stamping', 'hull', dx, .202, -.827-j*.061, .486, .012, .022, .005)
        for s in (-1, 1):
            bay.bolt(dx+s*.316, .199, -1.07)
    box('Waist rail', 'oxide', x, .107, -.171, 1.736, .203, .495, .024)
    for j in range(3):
        dx = x+(j-1)*.562
        box('Shutoff cover', 'ruby', dx, .222, -.166, .549, .096, .431, .017)
        box('Louver pocket', 'oxide', dx, .269, -.132, .439, .021, .204, .009)
        for i in range(3):
            box('Return louver', 'ruby', dx, .285, -.063-i*.067, .414, .056, .038, .008)
        box('Latch', 'alloy', dx, .27, -.305, .098, .035, .038, .006)


def tower(parent):
    spine = Section(parent, '04   /   Distribution column')
    box = spine.box
    # The column and the wedge share a continuous silhouette in side elevation.
    outline = [(0, -1.332), (2.204, -1.332), (2.204, -1.202), (1.68, -.784),
               (1.23, -.35), (.73, .098), (.53, .729), (.445, 1.437), (.29, 1.56), (0, 1.56)]
    spine.profile('Console casting', 'iron', outline, -.814, .814, .037, across=True)
    base = [(1.002, -1.285), (2.214, -1.285), (2.214, -1.2), (1.691, -.761),
            (1.64, -.76), (1.04, -.87)]
    spine.profile('Toe guard', 'hull', base, -.836, .836, .02, across=True)
    box('Recessed foot', 'seal', 0, 2.208, -1.29, 1.508, .027, .077, .01)
    box('Guide light', 'read', 0, 2.225, -1.283, .674, .018, .015, .005)
    rail = [(.318, .1), (.792, .097), (.622, .754), (.57, 1.246), (.318, 1.246)]
    for s in (-1, 1):
        box('Shoulder fairing', 'alloy', s*.929, .185, .857, .342, .359, 1.352, .036)
        box('Vertical flange', 'rim', s*.96, .356, .863, .055, .04, 1.189, .01)
        box('Service channel', 'iron', s*1.288, .12, .709, .386, .211, 1.406, .029)
        for j in range(2):
            z = .404+j*.634
            box('Panel door', 'escut', s*1.288, .242, z, .355, .113, .619, .019, True)
            if j:
                # The air manifold takes up the inboard half of this panel.
                box('Manifold backing strip','iron',s*1.364,.301,z,.123,.029,.429,.012)
                for i in range(7):
                    box('Cooling fin','alloy',s*1.364,.321,z+(i-3)*.055,.105,.043,.025,.004)
                continue
            box('Pair of fuses', 'seal', s*1.288, .30, z+.152, .151, .026, .149, .01)
            for sign in (-1, 1):
                dx = s*1.288+sign*.033
                box('Fuse', 'oxide', dx, .319, z+.152, .048, .039, .109, .008)
                box('Amber flag', 'lamp', dx, .338, z+.158, .017, .008, .059, .003)
            for i in range(5):
                box('Bleed slot', 'seal', s*1.288, .300, z-.071-i*.036, .214, .004, .016, .001)
        for z in (1.293, .66):
            for sign in (-1, 1):
                spine.bolt(s*1.288+sign*.115, .298, z)
        lo, hi = sorted((s*.254, s*.791))
        spine.profile('Cheek', 'pearl', rail, lo, hi, .022, across=True)
        # Sweep the side armor along the same rake as the spine.
        wing = [(.329, -.78), (1.62, -.78), (1.652, -.745), (1.255, -.35), (.781, .098), (.33, .098)]
        lo, hi = sorted((s*.777, s*.875))
        spine.profile('Console side rail', 'ruby', wing, lo, hi, .019, across=True)
        box('Spine stringer', 'alloy', s*.196, .617, .788, .057, .36, 1.359, .016)
        # A replacement breaker block on the port side interrupts the
        # original matched covers. Keep the common mounting flange.
        access = Section(parent, 'Column hatch', (s*.522, .702, .445), 14.5)
        access.box('Panel seam', 'iron', 0, .009, 0, .391, .023, .549, .009)
        if s < 0:
            access.box('Replacement tray','seal',0,.033,0,.373,.042,.528,.011)
            for j in range(3):
                x = (j-1)*.105
                access.box('Ceramic block','alloy',x,.067,.026,.095,.046,.377,.009)
                access.box('Breaker slot','iron',x,.09,.009,.079,.021,.274,.004)
                access.box('Flag','lamp' if j != 1 else 'oxide',x,.093,.181,.061,.017,.034,.003)
                access.box('Paddle','hull' if j != 1 else 'ruby',x,.12,
                           .06 if j != 1 else -.068,.063,.081,.094,.012)
            access.box('Bus clamp','rim',0,.079,-.211,.312,.063,.042,.004)
            for x in (-.124,.124):
                access.bolt(x,.11,-.211)
        else:
            access.box('Actuator cover', 'escut', 0, .026, 0, .371, .021, .524, .008, True)
            access.box('Pull tab', 'alloy', 0, .044, .137, .2, .032, .045, .008)
            access.box('Registration', 'oxide', 0, .039, -.146, .21, .009, .038, .003)
            for i in range(5):
                access.box('Service marking', 'rim', (i-2)*.034, .044, -.146,
                           .012 if i%2 else .021, .004, .018, .001)
        # Twin banding terminates in the sloped side rail.
        for j in range(2):
            stripe = [(.458, -.597+j*.114), (1.285-j*.145, -.597+j*.114),
                      (1.195-j*.145, -.536+j*.114), (.458, -.536+j*.114)]
            lo, hi = sorted((s*.871, s*.881))
            spine.profile('Recess bead', 'oxide', stripe, lo, hi, .003, across=True)
    # A narrow vertical diffuser and its protective cage anchor the centerline.
    box('Center channel', 'seal', 0, .57, .783, .398, .339, 1.366, .026)
    box('Reflector', 'rim', 0, .736, .78, .295, .053, 1.305, .012)
    box('Glass spine', 'slat', 0, .772, .78, .228, .085, 1.228, .025, 'vertical')
    for z in (.183, 1.377):
        for s in (-1, 1):
            spine.bolt(s*.102, .829, z)
        box('Lamp cap', 'iron', 0, .788, z, .31, .082, .066, .012)
    box('Equipment crown', 'iron', 0, .409, 1.517, 1.721, .257, .199, .031)
    box('Cooling mesh', 'grate', 0, .541, 1.518, 1.471, .023, .142, .01)
    for i in range(21):
        box('Intake vane', 'alloy', (i-10)*.069, .56, 1.516, .028, .044, .137, .005)


def controls(parent):
    # Local +Y is the outward normal, +Z points up the slope.
    fascia = Section(parent, '05   /   Sloping instrument deck', (0, 1.455, -.567), 46)
    box = fascia.box
    box('Armored bezel', 'hull', 0, .012, 0, 1.765, .118, .652, .025)
    box('Gasket', 'seal', 0, .073, 0, 1.653, .033, .566, .015)
    box('Brushed escutcheon', 'alloy', 0, .091, 0, 1.603, .023, .522, .01)
    box('Glass recess', 'iron', 0, .106, .047, .802, .046, .372, .012)
    box('Instrument glass', 'seal', 0, .13, .047, .758, .025, .34, .009)
    box('Berth diagnostics', 'vitals', 0, .144, .047, .723, .01, .305, .004, True)
    for i in range(11):
        x = (i-5)*.068
        box('Mode socket', 'seal', x, .114, -.191, .061, .026, .075, .006)
        box('Mode key', 'rim' if i%4 else 'oxide', x, .138, -.19, .05, .029, .061, .005)
        box('Index', 'led' if i in (2, 3, 6) else 'iron', x, .154, -.174, .03, .005, .009, .002)
    for s in (-1, 1):
        x = s*.58
        box('Control field', 'seal', x, .109, 0, .304, .024, .457, .009)
        for i, mat in enumerate(('lamp', 'lamp', 'iron', 'led', 'iron')):
            dx = x+s*(i-2)*.054
            box('Telltale', 'alloy', dx, .124, .174, .04, .018, .074, .004)
            box('Lens', mat, dx, .134, .174, .027, .012, .057, .004)
        fascia.knob('Selector ring', 'rim', x, .12, .01, .108, .026, 40)
        fascia.knob('Detent track', 'seal', x, .145, .01, .095, .019, 40)
        fascia.knob('Selector', 'alloy', x, .161, .01, .077, .066, 28)
        fascia.knob('Inset grip', 'iron', x, .225, .01, .055, .01, 28)
        for j in range(24):
            a = pi*j/12
            fascia.knob('Grip flute', 'iron', x+.076*cos(a), .174, .01+.076*sin(a), .004, .044, 8)
        for j in range(-4, 5):
            a = j*pi/6
            fascia.knob('Scale division', 'rim', x+.12*sin(a), .118, .01+.12*cos(a),
                        .0055 if j%2 else .008, .006, 8)
        a = -.52 if s < 0 else 1.047
        pointer = box('Pointer', 'read', x+.044*sin(a), .236, .01+.044*cos(a), .009, .005, .041, .002)
        pointer.matrix_world = pointer.matrix_world @ Matrix.Rotation(a, 4, 'Y')
        for i in range(3):
            dx = x+(i-1)*.087
            box('Rocker', 'ruby' if i==1 else 'pearl', dx, .142, -.162, .071, .051, .083, .008)
        for j in (-1, 1):
            fascia.bolt(s*.766, .103, j*.21)
    # Secondary upper panel and the lower vent follow the two adjacent planes.
    upper = Section(parent, '06   /   Upper grille', (0, .98, -.126), 48)
    upper.box('Sloping collar', 'alloy', 0, .017, 0, 1.584, .07, .67, .019)
    upper.box('Inset pocket', 'iron', 0, .056, 0, 1.422, .024, .46, .01)
    upper.box('Black screen', 'grate', 0, .07, 0, 1.328, .015, .38, .006)
    for i in range(6):
        upper.box('Cooling fin', 'alloy', 0, .092, (i-2.5)*.063, 1.34, .052, .026, .005)
    lower = Section(parent, '07   /   Toe plate', (0, 1.95, -.981), 50)
    lower.box('Knee panel', 'escut', 0, .011, 0, 1.57, .043, .56, .016, True)
    lower.box('Toe vent', 'iron', 0, .034, -.064, 1.258, .018, .177, .008)
    for s in (-1, 1):
        lower.bolt(s*.689, .032, .169)
        lower.bolt(s*.689, .032, -.169)
    for i in range(23):
        lower.box('Vent bar', 'alloy', (i-11)*.052, .052, -.064, .022, .036, .158, .005)

def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    root = bpy.data.collections.new('Headwall')
    scene.collection.children.link(root)
    for mat, code in SWATCHES.items():
        material = bpy.data.materials.new('rs_'+mat)
        color = [(int(code[i:i+2], 16)/255)**2.2 for i in (0, 2, 4)]
        material.diffuse_color = (*color, 1.)
    for side, label in ((-1, 'Spare berth'), (1, 'Occupied berth')):
        wing = bpy.data.collections.new(label)
        root.children.link(wing)
        lamps(wing, side)
        headrail(wing, side)
    tower(root)
    controls(root)
    bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.shading.color_type = 'MATERIAL'
            view.shading.show_cavity = True
            view.overlay.show_overlays = False
            view.region_3d.view_distance = 8
            view.region_3d.view_location = (0, .71, .19)
            view.region_3d.view_rotation = Vector((2, 10, 2)).to_track_quat('Z', 'Y')
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--')+1]).resolve())
