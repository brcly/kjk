"""Endar Spire hatch tracks and the damaged variant of the Republic door."""

import sys
from math import cos, pi, sin, sqrt
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_openings import sweep
from blender_props import left, right, strip, wing
from blender_republic import library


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


def scar(panel, x, z, size):
    """Burnt rims, exposed ribs and recessed wiring on the disabled leaves."""
    def edge(rx, rz):
        points = []
        for i in range(36):
            t = i * pi / 18
            r = size * (1 + 0.093 * sin(7*t) + 0.052 * cos(13*t))
            points.append((x + rx*r*cos(t), z + rz*r*sin(t)))
        return points

    for depth, slot, rx, rz in ((0.07, 'belt', 0.51, 0.234),
                                (0.077, 'iron', 0.446, 0.199),
                                (0.083, 'seal', 0.365, 0.143)):
        panel.profile('Spalled enamel', slot, edge(rx, rz), -depth, -0.055, 0.003)
    for i in (-1, 0, 1):
        panel.box('Exposed conduit', 'band' if i == 0 else 'alloy',
                  x, -0.088, z + size*i*0.061, size*(0.607 - abs(i)*0.133), 0.017, 0.019, 0.004)
    for i in (-1, 1):
        panel.box('Broken clip', 'iron', x + i*size*0.184, -0.098, z,
                  0.028, 0.019, size*0.218, 0.005)
        panel.knob('Scorch', 'iron', x - i*size*0.167, -0.083, z + i*size*0.184,
                   size*0.079, 0.022, 14)
        panel.knob('Pit', 'seal', x - i*size*0.167, -0.088, z + i*size*0.184,
                   size*0.054, 0.009, 12)


def wreck(parent):
    # The damaged rig reverses handedness. Keep the native signal lens,
    # emitter hierarchy and blackout plane. Each replacement uses its own node.
    for side in (-1, 1):
        wing(parent, side, damaged=True)
    bpy.context.view_layer.update()
    for collection in parent.children:
        if collection.name == 'object01':
            scar(Section(collection, "Damage"), 1.139, 0.764, 1.0)
        if collection.name == 'object04':
            scar(Section(collection, "Damage"), -1.531, 2.024, 0.613)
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
