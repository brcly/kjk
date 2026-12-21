"""Endar Spire hatch tracks and the damaged variant of the Republic door."""

import sys
from functools import partial
from math import cos, sin, sqrt
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_openings import sweep
from blender_props import left, right, strip, wing
from blender_republic import library
from hatch_damage import LOWER, UPPER


def reveal(parent):
    """One cheek from the sliding slot out to the luminous ring. +X faces the room."""
    s = Section(parent, 'Hatch liner')
    # Width and height remain fixed. Scale only the depth to the measured
    # gap between the closed leaf and the ring in each compartment.
    for side in (-1, 1):
        rows = []
        for i in range(65):
            z = -1.301 + 2.852 * i / 64
            d = 1.045 + sqrt(max(0.508**2, 1.385**2 - (z - 0.096)**2))
            rows.append([(x, side * y, z) for x, y in
                         ((0, d), (0, 2.933), (0.32, 2.933), (0.32, d))])
        sweep(s, 'Cast return', 'iron', rows, 0.008)
        for name, slot, a, b, radius in (
            ('Wiper', 'seal', 0.003, 0.065, 1.36),
            ('Track', 'alloy', 0.061, 0.119, 1.369),
            ('Hem', 'rim', 0.243, 0.273, 1.372),
        ):
            rows = []
            for i in range(57):
                t = (i / 28 - 1) * 1.178
                rows.append([(x, side * (1.045 + r * cos(t)), 0.096 + r * sin(t))
                             for x, r in ((a, radius), (a, 1.411), (b, 1.411), (b, radius))])
            sweep(s, name, slot, rows, 0.004)
        s.box('Corner casting', 'belt', 0.241, side * 2.413, -1.158,
              0.185, 1.16, 0.262, 0.017)
    b = s.box
    b('Head return', 'iron', 0.16, 0, 1.563, 0.321, 5.798, 0.262, 0.009)
    b('Threshold', 'alloy', 0.16, 0, -1.313, 0.321, 5.791, 0.109, 0.006)
    for z in (-1.259, 1.433):
        b('Rubber strip', 'seal', 0.038, 0, z, 0.059, 3.335, 0.022, 0.003)
        b('Runner', 'rim', 0.097, 0, z, 0.038, 3.297, 0.02, 0.003)


def chase(parent):
    """Blackened returns well behind the travelling shutters."""
    b = Section(parent, 'Track pit').box
    b('Sump', 'iron', 0, 0, -1.381, 0.323, 6.074, 0.045, 0.004)
    b('Motor housing', 'seal', 0, 0, 1.691, 0.314, 6.061, 0.102, 0.008)
    for side in (-1, 1):
        b('Pocket', 'seal', 0, side * 2.999, 0.141, 0.311, 0.161, 3.126, 0.011)


def breach(hit, leaf, skin, insert):
    """Cut the two front skins. Keep the back of the shutter sealed."""
    bottom, top = (1.678, 2.838) if hit is UPPER else (-.035, 1.184)
    # The damaged model is mirrored after assembly. Work in the same
    # coordinates as the paint masks and invert X when placing the cuts.
    for i, path in enumerate(hit.openings()):
        outline = [(-x, z) for x, z in path]
        if any(not bottom < z < top for x, z in path):
            raise ValueError('Hatch tear crosses an enamel joint')
        cutter = leaf.profile('Tear cutter', 'iron', outline, -.075, -.019, edge=0)
        cutter.hide_render = True
        cutter.display_type = 'WIRE'
        for layer in (skin, insert):
            cut = layer.modifiers.new('Missing pressure skin', 'BOOLEAN')
            cut.operation = 'DIFFERENCE'
            cut.solver = 'EXACT'
            cut.object = cutter
            layer.modifiers.move(len(layer.modifiers) - 1, 0)
        # A dark liner behind each cut stops the opposite face showing
        # through the pressure vessel at oblique angles.
        leaf.profile('Inner lining', 'seal', outline, -.017, -.012, edge=0)
        # Fold short sections of torn metal back over the painted edge.
        # A continuous shiny outline would read as another machined hole.
        for j, ((x, z), (u, v)) in enumerate(zip(outline, outline[1:] + outline[:1])):
            length = sqrt((u-x)**2 + (v-z)**2)
            if length < .012 or (j*7 + i) % 11 < 5:
                continue
            # Both main tear outlines wind anticlockwise after mirroring.
            # The circular satellite pits are wound in the opposite sense.
            w = min(.016, length*.41) * (-1 if i else 1)
            dx, dz = (v-z)*w/length, (x-u)*w/length
            fold = -.055 - .002*(j%5)
            a = (x+.14*(u-x), z+.14*(v-z))
            b = (u+.13*(x-u), v+.13*(z-v))
            points = [(a[0], -.037, a[1]), (b[0], -.037, b[1]),
                      (b[0]+dx, fold, b[1]+dz), (a[0]+dx*.42, fold-.004, a[1]+dz*.42)]
            leaf.solid('Torn edge', 'rim' if j%3 else 'alloy', points,
                       [(0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)], 0)
        if i:
            continue
        for j, (lo, hi, level, height) in enumerate(hit.webs):
            # Sheared strips still fixed at one end, sagging at the break.
            face = (-.034, -.043, -.03)[j % 3]
            drop = (.003, -.008, .011, -.004)[j % 4]
            z = level - height / 2
            shape = [(lo, z), (hi, z + drop), (hi - .012, z + drop + height),
                     (lo + .007, z + height)]
            leaf.profile('Sheared web', 'alloy' if j % 3 == 1 else 'iron',
                         [(-hit.x - x, hit.z + y) for x, y in shape],
                         face, face + .009, edge=.001)


def wreck(parent):
    # The damaged rig reverses handedness. Keep the native signal lens,
    # emitter hierarchy and blackout plane. Each replacement uses its own node.
    for side, hit in ((-1, UPPER), (1, LOWER)):
        wing(parent, side, damage=partial(breach, hit))
    for top in (True, False):
        panel = Section(parent, 'object02' if top else 'object03')
        lo, hi = (1.973, 2.848) if top else (-0.044, 0.179)
        for margin, slot, depth in ((0, 'iron', 0.091), (0.023, 'rim', 0.098),
                                    (0.042, 'oxide', 0.104), (0.069, 'ruby', 0.112)):
            strip(panel, 'Sheared shutter', slot, lambda z, m=margin: left(z) + m,
                  lambda z, m=margin: right(z) - m, lo + margin, hi - margin,
                  -depth, 0.012)
    bpy.context.view_layer.update()
    for collection in parent.children:
        for obj in collection.all_objects:
            obj.matrix_world = Matrix.Scale(-1, 4, (1, 0, 0)) @ obj.matrix_world


if __name__ == '__main__':
    dest = Path(sys.argv[sys.argv.index('--')+1]).resolve()
    library(dest / 'Doorway.blend', [('Reveal', reveal), ('Chase', chase), ('Damaged', wreck)])
    for part in ('Reveal', 'Chase'):
        export(dest / (part + '.npz'), part, panel_spacing=0.095)
    for part in bpy.data.collections['Damaged'].children:
        export(dest / ('jammed_' + part.name + '.npz'), part.name)
