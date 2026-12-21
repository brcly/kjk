"""Build an editable forward bulkhead in Blender. +Y faces the aisle, +Z is up."""
from math import cos, pi, sin, radians
from pathlib import Path
import sys
import tomllib

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cabin_layout import (BED_DEPTH_SCALE, BED_MOUTH, LAMP_FACE, LAMP_START,
                          LOWER_WELL, UPPER_WELL, lamp_tubes)


# Material names are the bindings to the KJK finish library. Swatches are for
# the solid viewport. The two end bays share tooling but can be edited separately.
with (Path(__file__).with_name('styles') / 'republic.toml').open('rb') as source:
    SWATCHES = {
        name.removeprefix('rs_'): bytes(rgb).hex()
        for name, (rgb, *_) in tomllib.load(source)['materials'].items() if any(rgb)
    }
SWATCHES.update(pilot='f04b23', escut='778599', watchtube='defbff')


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

    def rim(self, name, mat, outer, inner, back, front, edge=.005, *, horizontal=False):
        # Two closed loops form a real opening. Its return is visible at grazing angles.
        n = len(outer)
        assert n == len(inner)
        points = [(x, y, z) for y, contour in ((back, outer), (front, outer),
                                             (front, inner), (back, inner)) for x, z in contour]
        if horizontal:
            points = [(x,z,y) for x,y,z in points]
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


def lamp_bank(section, upper, *, reflector):
    """Shared cabin bank. Local +Y runs into the well from the mouth at Y=0."""
    # Each pair is the outer edge (radius from room centre, height).
    back = UPPER_WELL if upper else LOWER_WELL
    if upper:
        mouth = [(4.29,.114),(4.29,.481),(4.22,.785),(4.061,1.111),(3.87,1.36)]
    else:
        mouth = [(3.87,-.765),(4.061,-.516),(4.22,-.19)]
    front = [(1.70,mouth[0][1]),*mouth,(1.70,mouth[-1][1])]
    recess = [(1.825,back[0][1]),*back,(1.825,back[-1][1])]
    # Build the four sides of the well with a small return into the
    # surrounding panel. Only the flared inner surfaces are visible.
    def grow(contour):
        h = (contour[0][1]+contour[-1][1])/2
        return [(x+.019*(x-3), z+.026*(z-h)) for x,z in contour]
    points = [(x,y,z) for y,ring in ((0,front),(.425,recess),
              (.428,grow(recess)),(.004,grow(front))) for x,z in ring]
    n = len(front)
    faces = []
    for k in range(4):
        a,b = k*n,(k+1)%4*n
        for i in range(n):
            j = (i+1)%n
            faces.append((a+i,a+j,b+j,b+i))
    section.solid('Recessed reflector',reflector if upper else 'iron',points,faces,.002)
    section.profile('Socket tray','seal',grow(recess),.416,.457,.003)
    # Fit the outboard sockets to the sloping cheek at the top and bottom
    # of each diffuser. A square cap leaves a staircase of black gaps.
    start = LAMP_START
    for lo,hi,a,b in lamp_tubes(upper):
        section.profile('Frosted tube','watchtube',[(start,lo),(a,lo),(b,hi),(start,hi)],
                        LAMP_FACE,LAMP_FACE+.05,.009,artwork=True)
        section.profile('Outer socket','alloy',[(a-.005,lo),(a+.018,lo),
                        (b+.018,hi),(b-.005,hi)],.365,.418,.003)
        section.box('Ceramic socket','alloy',start-.008,.392,(lo+hi)/2,.026,.059,hi-lo,.004)
    return front


def lamps(parent, side):
    bay = Section(parent, '01   /   Diffuser cassette')
    box = bay.box
    # Same opening, glass and sockets as the upper desk lights. The shallower
    # bed wall has less room behind it, so only the depth changes.
    bank = Section(bay.parts, 'Upper lights', (0, BED_MOUTH, 0))
    bank.frame @= Matrix.Diagonal((side, -BED_DEPTH_SCALE, 1, 1))
    mouth = lamp_bank(bank, True, reflector='arch')
    surround = [(1.49,.082),(4.555,.082),(4.555,.526),(4.515,.858),
                (4.39,1.167),(4.133,1.403),(1.49,1.403)]
    bay.rim('Enamel surround', 'arch', [(side*x,z) for x,z in surround],
            [(side*x,z) for x,z in mouth], .026, BED_MOUTH, .009)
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
    """A single waist rail continues from each bunk to the side wall."""
    bay = Section(parent, '02   /   Headboard and air return')
    box = bay.box
    x = side*2.737
    box('Sill','pearl',x,.078,-.851,3.733,.146,.967,.014)
    box('Toe seal','iron',x,.112,-1.264,3.726,.137,.138,.009)
    box('Waist rail','oxide',x,.108,-.147,3.746,.214,.473,.009)
    # A folded lip around each of the two rows of stamped covers.
    for i in range(4):
        dx = side*(1.34+i*.928)
        for z in (-.034,-.258):
            def opening(a,b):
                return [(dx+u,z+v) for u,v in ((-a,-b),(a,-b),(a,b),(-a,b))]
            bay.rim('Rolled lip','frame',opening(.448,.099),opening(.412,.071),.211,.246,.007)
            box('Inset','oxide',dx,.217,z,.818,.012,.136,.005)
        for s in (-1,1):
            bay.bolt(dx+s*.430,.246,-.257)
    box('Lamp guard','ruby',x,.196,.096,3.739,.104,.034,.005)
    box('Reading recess','seal',side*1.904,.191,-.384,1.341,.119,.024,.006)
    box('Under rail diffuser','cove',side*1.904,.189,-.397,1.241,.086,.015,.003)


def tower(parent):
    """Profile of object52, including the shallow toe and recessed spine."""
    wall = Section(parent, '04   /   Shared service column')
    box = wall.box
    wedge = [(0,-1.303),(2.218,-1.303),(2.218,-1.275),(1.115,-.837),
             (.605,-.398),(.271,.305),(.102,.955),(0,.955)]
    wall.profile('Console casting','pearl',wedge,-.85,.85,.012,across=True)
    box('Kick gasket','iron',0,2.138,-1.302,1.59,.156,.035,.006)
    box('Service back','alloy',0,.026,.58,1.706,.115,1.882,.01)
    for s in (-1,1):
        # The two small red pairs are all that breaks the flat service panels.
        box('Service riser','alloy',s*1.17,.091,.742,.648,.221,1.403,.011)
        box('Access face','escut',s*1.17,.204,.742,.633,.027,1.383,.006)
        for z in (.405,1.062):
            box('Tell-tale recess','iron',s*1.17,.219,z,.181,.016,.121,.005)
            for i in (-1,1):
                x = s*1.17+i*.041
                box('Socket','seal',x,.23,z,.064,.012,.097,.003)
                box('Status lens','pilot',x,.238,z,.038,.01,.069,.003)
        for z in (.104,1.377):
            for x in (.918,1.422):
                wall.bolt(s*x,.218,z)
        lo,hi = sorted((s*.162,s*.241))
        wall.profile('Lamp cheek','iron',[(.069,-.4),(.713,-.4),(.713,.96),
                     (.092,.96)],lo,hi,.006,across=True)
    box('Spine channel','seal',0,.331,.276,.332,.65,1.369,.007)
    box('Recessed spine','slat',0,.662,.279,.262,.042,1.298,.014,'vertical')
    for z in (-.383,.941):
        box('Lens keeper','alloy',0,.695,z,.343,.043,.033,.005)
        for s in (-1,1):
            wall.bolt(s*.129,.716,z)


def controls(parent):
    # A light enamel field with unequal black switch groups under the
    # centre lamp. Provide the same reach from either side of the divider.
    fascia = Section(parent, '05   /   Bedside controls', (0,.866,-.615), 49)
    box = fascia.box
    box('Panel flange','alloy',0,.002,0,1.553,.053,.561,.013)
    box('Gasket','iron',0,.033,0,1.517,.017,.53,.006)
    box('Enamel plate','pearl',0,.043,0,1.493,.012,.508,.004)
    fascia.rim('Rolled edge','alloy',
               [(-.781,-.29),(.781,-.29),(.781,.29),(-.781,.29)],
               [(-.747,-.258),(.747,-.258),(.747,.258),(-.747,.258)],.018,.073,.007)
    for s in (-1,1):
        x = s*.58
        box('Pair housing','iron',x,.05,.158,.279,.016,.116,.005)
        for j in (-1,1):
            dx = x+j*.07
            box('Flag','pilot' if j==s else 'seal',dx,.059,.158,.093,.011,.057,.003)
        for i in range(4):
            dx = x+(i-1.5)*.064
            box('Slide recess','seal',dx,.052,-.061,.046,.014,.269,.003)
            for edge in (-1,1):
                box('Runner','alloy',dx+edge*.023,.057,-.061,.009,.020,.267,.002)
            box('Slide','lamp' if i==2 else 'alloy',dx,.062,-.06,.024,.011,.224,.002)
            box('Tab','iron',dx,.075,-.109+.038*((i+int(s))%4),.054,.023,.039,.004)
        for z in (-.22,.22):
            fascia.bolt(s*.716,.05,z)
    box('Vertical strip','seal',.238,.052,0,.261,.015,.436,.003)
    for j in range(3):
        box('Interlock','alloy',.238+.073*(j-1),.065,.104,.053,.021,.136,.004)
        box('Witness','white',.238+.073*(j-1),.077,.088,.029,.006,.018,.002)
    for j in range(4):
        w = .456 if j<2 else .297
        x = .056-w/2
        box('Switch bank','seal',x,.052,.174-.113*j,w,.013,.087,.003)
        for k in range(3):
            box('Key','iron',.051-w*(k+.5)/3,.064,.174-.113*j,w/3-.013,.017,.068,.004)
    for i in range(3):
        box('Power mark','lamp' if i==0 else 'rim',-.36+.046*i,.061,-.128,.029,.014,.128,.002)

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
