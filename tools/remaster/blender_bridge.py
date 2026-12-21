"""Endar Spire bridge, pressure glazing and the two curved bulkhead faces."""

import sys
from itertools import pairwise
from math import cos, dist, sin
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_openings import reveal_lights
from blender_props import hatch
from blender_republic import library
from bridge_aperture import BANK, BOW, WING, shoulder
from section_curves import fitted_profile, height_band


def glazing(parent, span):
    """Roll painted metal into a dark, stepped seal at the live glass plane."""
    s = Section(parent, 'Window pressing')
    n = 2 * len(shoulder(span))

    def sweep(name, slot, section, bevel=0, *, smooth_rows=()):
        # Every lip and the scatter on the live pane use the same tangents.
        points = [(sign*(span/2-d), depth, z) for depth, offset in section
                  for sign in (1, -1) for d, z in shoulder(span, offset)[::sign]]
        faces = []
        for j in range(len(section)):
            start = j * n
            end = (j + 1) % len(section) * n
            for i in range(n):
                k = (i + 1) % n
                faces.append((start + i, start + k, end + k, end + i))
        obj = s.solid(name, slot, points, faces, bevel)
        # Unroll the reveal along its arc instead of switching projection
        # axes at 45 degrees. Keep face-on enamel in the panel plane.
        path = points[:n]
        length = [0.]
        for a, b in pairwise(path + path[:1]):
            length.append(length[-1] + dist(a, b))
        uv = obj.data.uv_layers.active.data
        for face in obj.data.polygons:
            if abs(face.normal.y) > .7:
                continue
            start = face.index % n
            for k in face.loop_indices:
                index = obj.data.loops[k].vertex_index
                u = length[start + (index % n != start)]
                uv[k].uv = (u, points[index][1])
        if bevel:
            obj.modifiers['Face weighting'].mode = 'CORNER_ANGLE'
            obj.modifiers['Rolled edge'].segments = 1
        else:
            # The little steps are already modelled in cross-section. Split
            # the normals across them, never along the length of a bend.
            for face in obj.data.polygons:
                face.use_smooth = True
            for edge in obj.data.edges:
                a, b = edge.vertices
                edge.use_edge_sharp = a//n == b//n and (a//n) not in smooth_rows

    # A single broad contact flange. The long edge dies below the service
    # trough, leaving the original continuous dark console ledge clear.
    sweep('Enamel return', 'hull',
          [(0.012, 0.039), (-0.01, 0.039), (-0.018, 0.029), (-0.021, 0.016),
           (-0.018, 0.004), (0.005, -0.009), (0.043, -0.009), (0.043, 0.012)], 0.002)
    sweep('Compression line', 'iron',
          [(-0.005, 0.04), (-0.005, 0.046), (0.008, 0.046), (0.008, 0.04)])
    # A machined step between the painted mouth and the deep rubber bed.
    # Keep the dark break continuous through all four shoulder bends.
    sweep('Glazing channel', 'rim',
          [(.029, -.005), (.029, -.011), (.051, -.019), (.065, -.019),
           (.074, -.010), (.074, .006), (.05, .006)])
    sweep('Compression bed', 'seal',
          [(.066, -.008), (.081, -.014), (.132, -.014), (.144, -.009),
           (.144, .004), (.066, .004)])
    sweep('Pressure ring', 'iron',
          [(.107, -.011), (.115, -.022), (.145, -.022), (.158, -.017),
           (.158, .006), (.107, .006)], .0015)
    sweep('Packing', 'seal',
          [(.148, -.016), (.157, -.025), (.175, -.025),
           (.175, .002), (.157, .002)])
    # Continuous rows across the sleeve prevent the panel light sampler
    # from leaving a T-junction halfway round a bend on the wider quads.
    sweep('Outer sleeve', 'pearl',
          [(.173, -.016), (.248, -.016), (.324, -.016), (.4, -.016),
           (.4, .009), (.324, .009), (.248, .009), (.173, .009)],
          smooth_rows=(1, 2, 5, 6))

    # Flush bronze witness strip between the two pressure rings. Follow
    # the jamb even here so its ends cannot stand proud of the seal.
    for side in (-1, 1):
        low, high = (1.867, 2.082) if span == BOW else (1.845, 2.061)
        strip = height_band(shoulder(span, -.017), low, high)
        loop = [(side*(span/2-d), z) for d, z in strip]
        loop += [(x+side*.006, z) for x, z in reversed(loop)]
        s.profile('Retaining strip', 'band', loop, .084, .105, .001)


def cheek(parent, *, gallery=False):
    """Pressed pale skin follows the bearing surface around the original light."""
    s = Section(parent, 'Pressure frame')
    # The bearing and both recessed lights share one curved profile.
    profile = [(3.817, 0.001), (4.211, 0.362), (4.49, 0.833), (4.658, 1.314),
               (4.731, 1.817), (4.658, 2.351), (4.501, 2.794),
               (4.223, 3.281), (3.804, 3.71)]
    if gallery:
        # The gallery casting has the same lamp, but opens 1.44 m
        # farther outboard. Measure the changing radius at each crease.
        profile = [(5.256, .001), (5.646, .36), (5.929, .831),
                   (6.096, 1.314), (6.17, 1.817), (6.096, 2.351),
                   (5.94, 2.796), (5.66, 3.284), (5.24, 3.71)]

    # Continue the end tangents to the deck and crown. Split the skin
    # at the measured edges of the recessed lamp, independent of sampling.
    low, high = profile[3][1], profile[5][1]
    profile = fitted_profile(profile)

    def shell(name, slot, section, y0, y1, front, back, bevel):
        path = [(x - front, z) for x, z in section]
        path.extend((x - back, z) for x, z in reversed(section))
        s.profile(name, slot, path, y0, y1, bevel, across=False)

    def face_at(z):
        for (x0, z0), (x1, z1) in pairwise(profile):
            if z0 <= z <= z1:
                return x0 + (x1 - x0) * ((z - z0) / (z1 - z0))
        raise ValueError('Stamp outside casting')

    def pressing(side):
        # Two shallow pressed fields wrap into the lamp recess. Each row
        # follows the same continuous sweep as the lamp lip.
        rows = [(z, 0.32, 0.0) for _, z in profile]
        for lower, upper in ((1.066, 1.744), (1.907, 2.624)):
            rows = [(z, 0.428, 0.013) if lower < z < upper else (z, y, d)
                    for z, y, d in rows
                    if not (lower-.003 < z < lower+.13 or upper-.13 < z < upper+.003)]
            for edge, direction in ((lower, 1), (upper, -1)):
                for dz, width, depth in (
                    (0, 0.296, 0), (0.009, 0.339, 0.006), (0.021, 0.369, 0.013),
                    (0.044, 0.4, 0.013), (0.079, 0.421, 0.013), (0.126, 0.428, 0.013),
                ):
                    rows.append((edge + direction * dz, width, depth))
        vertices, faces = [], []
        rows.sort()
        for z, width, depth in rows:
            x = face_at(z)
            # Form a constant lip around the glass. Turn the two stampings
            # back up to the lip before the side wall, keeping the deep
            # corner's occlusion off the broad, pale face.
            section = [(0.163, 0), (.183, 0), (.197, depth),
                       (width, depth), (width + 0.018, 0),
                       (0.554, 0), (0.554, 0.048), (0.163, 0.048)]
            vertices.extend((x - 0.036 + d, side * y, z) for y, d in section)
        n = len(section)
        for a in range(0, len(vertices) - n, n):
            for i in range(n):
                b = a + (i + 1) % n
                faces.append((a + i, b, b + n, a + i + n))
        faces.extend((tuple(range(n)), tuple(range(len(vertices) - n, len(vertices)))))
        # Use the actual bevel of the die as the darker perimeter.
        # Delimit the two returns so simplification preserves their edges.
        cheek = s.solid('Stamped cheek', 'pearl', vertices, faces, .002)
        mesh = cheek.data
        mesh.materials.append(bpy.data.materials['rs_kick'])
        for j, face in enumerate(mesh.polygons[:-2]):
            row, edge = divmod(j, n)
            if edge in (1, 3) and max(rows[row][2], rows[row+1][2]) > 0:
                face.material_index = 1

        # Paired release tabs are seated inside each recessed field.
        for centre in (1.372, 2.296):
            for z in (centre - 0.018, centre + 0.018):
                s.box('Keeper', 'alloy', face_at(z) - 0.025, side * 0.256,
                      z, 0.015, 0.042, 0.013, 0.002)
        for z in (.742, .78, 1.789, 1.863, 2.911, 2.949):
            s.box('Splice', 'rim', face_at(z) - 0.036, side * 0.479,
                  z, 0.01, .074 if 1 < z < 2 else .043, .012, 0.002)

    # The narrow shadow lines separate three removable skins. The outer
    # edges turn back into the bearing, clear of the curved aisle lamps.
    for side in (-1, 1):
        def band(name, slot, section, a, b, front, back, bevel, side=side):
            lo, hi = sorted((side * a, side * b))
            shell(name, slot, section, lo, hi, front, back, bevel)

        band('Folded edge', 'rim', profile, 0.556, 0.572, 0.028, -0.014, 0.003)
        pressing(side)
        band('Crown infill', 'pearl', height_band(profile, high, profile[-1][1]),
             0.042, 0.159, 0.035, -0.009, 0.005)
    shell('Apron', 'pearl', height_band(profile, profile[0][1], low),
          -0.159, 0.159, 0.035, -0.008, 0.006)

    # The luminous surface on object105 sits 132 mm behind the original
    # opening. Close the entire well in front of it, including the two ends.
    well = height_band(profile, low, high)
    shell('Reflector pan', 'alloy', well, -.156, .156, -.074, -.101, .003)
    shell('Lamp divider', 'cove', well, -.009, .009, -.025, -.08, .003)
    shell('Crown spline', 'iron', height_band(profile, high, profile[-1][1]),
          -.043, .043, .032, -.012, .003)
    for z0, z1 in ((low-.006, low+.041), (high-.041, high+.006)):
        shell('Lamp end shoe', 'kick', height_band(profile, z0, z1),
              -.16, .16, .025, -.087, .004)

    def diffuser(side):
        # Keep the fluting continuous down the curved face. The white core
        # and cyan jacket use the same glass as the ship's other paired tubes.
        start, end = low+.037, high-.037
        path = height_band(profile, start, end)
        section = [(-.061, .073), (-.061, .052), (-.052, .036), (-.034, .027),
                   (0, .024), (.034, .027), (.052, .036), (.061, .052), (.061, .073)]
        n = len(section)
        vertices = [(x+d, side*.073+y, z) for x, z in path for y, d in section]
        faces = []
        for i in range(0, len(vertices)-n, n):
            for j in range(n):
                a, b = i+j, i+(j+1)%n
                faces.append((a, b, b+n, a+n))
        faces.extend((tuple(range(n)), tuple(range(len(vertices)-n, len(vertices)))))
        mesh = s.solid('Fluted diffuser', 'slat', vertices, faces, 0).data
        uv = mesh.uv_layers.active.data
        for loop in mesh.loops:
            _, y, z = vertices[loop.vertex_index]
            uv[loop.index].uv = ((z-start)/(end-start), .5+(y-side*.073)/.124)
        for face in mesh.polygons:
            face.use_smooth = True

    for side in (-1, 1):
        diffuser(side)
        for bottom, top in ((low+.033, low+.052), (high-.052, high-.033)):
            a, b = sorted((side*.011, side*.137))
            shell('Diffuser seat', 'cove', height_band(profile, bottom, top),
                  a, b, -.018, -.061, .002)
        a, b = sorted((side*.136, side*.158))
        shell('Lamp reveal', 'cove', well, a, b, .03, -.085, .004)
        a, b = sorted((side*.134, side*.167))
        shell('Rebate', 'kick', well, a, b, .039, .022, .003)


def jamb(parent):
    """Bridge end of the shared track. Local X points into the gallery."""
    s = Section(parent, 'Bridge hatch')
    for side in (-1, 1):
        def point(depth, radius, angle, side=side):
            return depth, side*(1.045 + radius*cos(angle)), .096 + radius*sin(angle)

        reveal_lights(s, point, -.147, 1.347)
        # Return the original burgundy pressing over the dark track casting.
        # The glass faces across the opening, behind the metal keeper.
        def arc(r, side=side):
            return [(side*(1.045+r*cos(t)), .096+r*sin(t))
                    for t in (i*1.18/32 for i in range(-32, 33))]

        outer = [(side*1.60, -1.262)] + arc(1.452) + [(side*1.60, 1.452)]
        inner = [(side*1.56, -1.241)] + arc(1.354) + [(side*1.56, 1.354)]
        panel = outer + [(side*2.964, 1.452), (side*2.964, -1.262)]
        s.profile('End pressing', 'ruby', panel, -.022, .014, .006, across=True)
        s.profile('Keeper', 'pearl', inner + outer[::-1], -.04, .023, .004, across=True)
        # The lamp channel ends 115 mm above deck. A tapered return
        # seats its exposed end on the sill, clear of the moving leaves.
        toe = [(1.446, -1.241), (1.558, -1.145), (1.586, -1.179),
               (1.563, -1.259), (1.446, -1.259)]
        s.profile('Track shoe', 'pearl', [(side*y, z) for y, z in toe],
                  -.277, -.023, .003, across=True)
    s.box('Sill return', 'pearl', -.151, 0, -1.25, .253, 2.893, .018, .003)
    for i in range(4):
        s.box('Guide channel', 'rim', -.147, (i-1.5)*.706, -1.24,
              .047, .639, .005, .001)
    s.box('Header', 'ruby', -.004, 0, 1.575, .036, 5.928, .246, .005)
    for name, base, top in (('Header lip', 1.452, 1.354), ('Sill', -1.262, -1.241)):
        s.profile(name, 'pearl', [(-1.60, base), (1.60, base), (1.56, top), (-1.56, top)],
                  -.04, .023, .003, across=True)
    # Keep the curve of the glass, with just one chamfer on its fine edges.
    for obj in s.parts.objects:
        obj.modifiers['Rolled edge'].segments = 1


ASSEMBLIES = [
    ('BridgeJamb', jamb),
    ('CommandBow', lambda p: glazing(p, BOW)),
    ('CommandWing', lambda p: glazing(p, WING)),
    ('CommandBank', lambda p: glazing(p, BANK)),
    ('CommandCheek', cheek),
    ('GalleryCheek', lambda p: cheek(p, gallery=True)),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Bridge.blend', ASSEMBLIES + [('BridgeHatch', hatch)])
    elif args[1:] != ['--export-only']:
        raise ValueError('Supply a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.148)
    # Leave the six moving collections in the original model's rest space.
    for part in bpy.data.collections['BridgeHatch'].children:
        export(dest / ('bridge_' + part.name + '.npz'), part.name)
