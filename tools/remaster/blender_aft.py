"""08b. Two missing overhead skins expose the perforated backing in this passage."""

from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_crossing import COVER, gallery_run
from blender_export import export
from blender_headwall import Section
from blender_passage import passage_bulkhead
from blender_republic import library
from runs import PITCH


def perforated_sheet(s):
    """One metal pressing. Connect the drawn lips to a common sheet and dark plenum."""
    # Ten holes across, twelve along, with a folded joint between each pair of rows.
    vertices, faces, indices = [], [], {}

    def point(x, y, z):
        key = (round(x, 6), round(y, 6), z)
        if key not in indices:
            indices[key] = len(vertices)
            vertices.append(key)
        return indices[key]

    nx, ny = 12, 10
    dx, dy = 2.336/nx, 1.884/ny
    circle = [(cos(i*pi/8), sin(i*pi/8)) for i in range(16)]
    for i in range(nx):
        x = (i-(nx-1)/2)*dx
        for j in range(ny):
            y = (j-(ny-1)/2)*dy
            # Adjacent cells share their perimeter. Use the same progression
            # on the drawn edge to avoid sliver triangles near the corners.
            last = [point(x+dx*u/(2*max(abs(u), abs(v))),
                          y+dy*v/(2*max(abs(u), abs(v))), 1.706) for u, v in circle]
            for radius, z in ((.062, 1.706), (.056, 1.712), (.055, 1.74)):
                row = [point(x+radius*u, y+radius*v, z) for u, v in circle]
                for k in range(len(row)):
                    faces.append((last[k-1], last[k], row[k], row[k-1]))
                last = row
    # The outer edge lands in the retaining channel. The dark plate is
    # recessed so that a raking view sees the turned wall of each hole.
    sheet = s.solid('Drawn perforations', 'alloy', vertices, faces, 0)
    if sheet.data.polygons[0].normal.z > 0:
        sheet.data.flip_normals()
    s.box('Baffle', 'seal', 0, 0, 1.756, 2.37, 1.92, .033)
    for i in range(-2, 3):
        s.box('Joint', 'belt', i*2*dx, 0, 1.704, .019, 1.876, .011, .002)


def roof(parent):
    s = Section(parent, 'Open cover bay')
    s.box('Backing', 'seal', 0, 0, 2.304, PITCH, 5.39, .145)
    for side in (-1, 1):
        gallery_run(parent, s, side, divided=True)
        cover = s.box('Red skin', 'arch', side*(PITCH+2.39)/4, 0, 1.801,
                      (PITCH-2.39)/2-.009, 2*COVER, .174, .007)
        # Register the enamel wear along the rails, not across the field.
        for loop, uv in zip(cover.data.loops, cover.data.uv_layers.active.data, strict=True):
            x, y, _ = cover.data.vertices[loop.vertex_index].co
            uv.uv = (.5 + y/(2*COVER), x)
        s.box('Clamp', 'locker', side*1.176, 0, 1.795, .059, 1.93, .211)
        s.box('Long return', 'iron', 0, side*.963, 1.834, PITCH, .042, .282)
        s.box('Punched edge', 'locker', 0, side*.939, 1.743, 2.322, .032, .09)
    perforated_sheet(s)


# Two centre creases and two independent lifted corners on object5035.
# The walkmesh carries both ridges and only the taller corner. Use its
# actual triangles underneath the actor path. Keep the free curl at the
# blind end, just outside the tread. Coordinates are local to the room.
SHEETS = (
    ((-1.329, -3.471, .156), (
        (-2.435, -2.623, 0), (-2.205, -3.649, 0), (-1.966, -4.679, .168),
        (-1.097, -4.427, 0), (.264, -4.118, 0), (.026, -3.146, 0),
        (-.222, -2.128, 0), (-1.58, -2.432, 0))),
    ((.925, 1.824, .134), (
        (-.48, 1.154, 0), (.618, .813, 0), (1.715, .468, 0),
        (2.019, 1.477, 0), (2.251, 2.463, .228), (1.231, 2.843, 0),
        (.13, 3.187, 0), (-.171, 2.17, 0))),
)


def debris(parent):
    """Closed bent skins with a narrow folded hem and a visible bare cut edge."""
    for (centre, edges), creased in zip(SHEETS, ({4}, {0, 2, 6}), strict=True):
        s = Section(parent, 'Dislodged cover')
        hub = Vector(centre)
        points = [hub + Vector((0, 0, .004))]
        faces = []
        # Go around the eight edge stations. Alternating diagonals are
        # important here: a fan from the high point would raise flat feet.
        # Keep the hem within the last centimetre. A wider inset would
        # bridge the diagonal valley beneath the raised outer corner.
        folds = ((.993, .004), (.996, .002), (.998, .005),
                 (1, .003), (1, -.010), (.995, -.014))
        for scale, lift in folds:
            for edge in edges:
                p = hub.lerp(Vector(edge), scale)
                p.z += lift
                points.append(p)
        points.append(hub - Vector((0, 0, .012)))
        for i in range(0, 8, 2):
            a, b, c = i or 8, i+1, i+2
            if i in creased:
                faces.extend([(0, a, b), (0, b, c)])
            else:
                faces.extend([(a, b, c), (0, a, c)])
        bottom = len(points)-1
        underside = bottom-1-len(edges)
        faces.extend([tuple(bottom if k == 0 else k+underside for k in reversed(face))
                      for face in faces[:8]])
        for j in range(len(folds)-1):
            for i in range(8):
                a, b = 1+8*j+i, 1+8*j+(i+1)%8
                faces.append((a, b, b+8, a+8))
        skin = s.solid('Bowed enamel', 'arch', points, faces, 0)
        # Follow each sheet's own edges through the bends. A projection
        # in room metres repeats the chipped seam through the middle.
        for loop, uv in zip(skin.data.loops, skin.data.uv_layers.active.data, strict=True):
            index = loop.vertex_index
            if index in (0, bottom):
                uv.uv = (.5, .5)
            else:
                row, station = divmod(index-1, 8)
                direction = station*pi/4 - pi/4
                u, v = cos(direction), sin(direction)
                radius = .5*folds[row][0] / max(abs(u), abs(v))
                uv.uv = (.5+u*radius, .5+v*radius)
        # Preserve a quiet face. Expose metal only along the thickness.
        skin.data.materials.append(bpy.data.materials['rs_alloy'])
        for face in skin.data.polygons:
            if min(face.vertices) >= 25 and max(face.vertices) <= 40:
                face.material_index = 1


ASSEMBLIES = [
    ('PassageAftRoof', roof),
    ('PassageAftEnd', lambda p: passage_bulkhead(p, pale_lower=True)),
    ('AftSheets', debris),
]


if __name__ == '__main__':
    dest = Path(sys.argv[sys.argv.index('--')+1]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    library(dest / 'Aft.blend', ASSEMBLIES)
    for name, _ in ASSEMBLIES:
        export(dest / (name+'.npz'), name, panel_spacing=.12)
