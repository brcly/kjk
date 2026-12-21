"""The first three-way ceiling junction and its two failed lighting circuits."""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_openings import sweep
from blender_passage import HALF
from blender_passage_liner import (
    GALLERY, PANEL, PITCH, check_pipe_joins, formed_skin, gallery, junction_belt, junction_section,
    pipe_bank, roll, sheet, well,
)
from blender_republic import library
from runs import LINER_RIB

# The two elbow origins are slightly farther from the trunk than from the
# branch centre. Use quarter ellipses so both tangents meet the straight runs.
EAST, NORTH = 5.04, 4.98
EDGE = 1.17
STEPS = 32


def corner(s, sign):
    def point(t, d, z):
        a = t * pi / 2
        return (EAST - (EAST-d)*cos(a), sign*(NORTH - (NORTH-d)*sin(a)), z)

    # Fill the area between the three straight cover plates and the lamp.
    arc = [point(i/STEPS, 1.164, 0)[:2] for i in range(STEPS+1)]
    outline = [(1.159, sign*1.159), *arc]
    n = len(outline)
    s.solid('Corner pressing', 'claret',
            [(x, y, z) for z in (1.908, 2.074) for x, y in outline],
            [tuple(range(n)), tuple(range(n, 2*n))] +
            [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)], .005)
    swept_gallery(s, point)


def swept_gallery(s, point, *, soffit=True, through=False):
    """Carry the light track and the adjacent service lines around the same bend."""
    def rail(label, mat, d, width, z, height, start=0., end=1., bevel=.004):
        section = [(d+width*i/2, z+height*j/2) for i, j in ((-1,-1), (1,-1), (1,1), (-1,1))]
        steps = max(2, round((end-start)*STEPS))
        rows = [[point(start+(end-start)*i/steps, u, v) for u, v in section]
                for i in range(steps+1)]
        sweep(s, label, mat, rows, bevel)

    rail('Runner', 'iron', 1.191, .079, 2.066, .328)
    rail('Recess', 'iron', 1.318, .228, 2.017, .133)
    panels = 7 if through else 5
    for i in range(panels):
        rail('Cast diffuser', 'white', 1.318, .179, 1.944, .035,
             i/panels+.003, (i+1)/panels-.003)
    if through:
        # At grazing angles the luminous sidewalls hide an empty split.
        # Bring each divider down to the face of the diffuser.
        for i in range(1, panels):
            t = i/panels
            rail('Lens divider', 'alloy', 1.318, .182, 1.938, .029,
                 t-.0027, t+.0027, .001)
    rail('Rail', 'alloy', 1.45, .049, 2.038, .247)
    if soffit:
        rail('Longeron', 'pearl', 2.477, .443, 1.978, .62)
        rail('Lip', 'locker', 2.472, .458, 1.682, .057)
    for t in (.16, .5, .84):
        rail('Hanger', 'iron', 1.854, .811, 1.993, .053, t-.008, t+.008)

    # Circular sections normal to each gallery. The end rings use exactly
    # the radii, heights and clocking of the straight twelve-sided tubes.
    for index, (centre, radius, _) in enumerate(GALLERY):
        sides = 12
        z = 2.018 + radius

        def bend(label, mat, r, start, end, steps):
            rows = []
            for i in range(steps+1):
                t = start+(end-start)*i/steps
                rows.append([point(t, centre+r*cos(j*pi/6), z+r*sin(j*pi/6)) for j in range(sides)])
            faces = []
            for i in range(steps):
                for j in range(sides):
                    a, b = i*sides+j, i*sides+(j+1)%sides
                    faces.append((a, b, b+sides, a+sides))
            faces.extend((tuple(range(sides)), tuple(range(steps*sides, (steps+1)*sides))))
            obj = s.solid(label, mat, [p for row in rows for p in row], faces, 0)
            mesh = obj.data
            uv = mesh.uv_layers.active.data
            for face in mesh.polygons:
                if len(face.vertices) != 4:
                    continue
                face.use_smooth = True
                seam = {v % sides for v in face.vertices} >= {0, sides-1}
                for loop, v in zip(face.loop_indices, face.vertices, strict=True):
                    a, b = divmod(v, sides)
                    uv[loop].uv = (a/steps * (end-start)*3, 1 if seam and not b else b/sides)

        bend('Swept line', 'mainpipe' if radius >= .075 else 'pipe', radius, 0, 1, STEPS)
        for station in (.025, .975):
            t = station + (index%3-1)*.010
            bend('Swaged end', 'alloy', radius+.006, t-.006, t+.006, 2)


def panel_run(s, *, at_fork=False, east=False):
    """Centre the three exposed bundles against the common square cover."""
    # The well starts immediately after the crossing, with the remaining
    # half cover meeting its neighbour at the next straight bay joint.
    centre = -HALF/2 if at_fork else 0
    for sign in (-1, 1):
        x = centre + sign * HALF/2
        # Butt the east crosspiece between the north and south sockets.
        # Their 72 mm half-width scales with the length of the arm.
        width = 2*EDGE - .144*(NORTH-EDGE)/PITCH if east and sign < 0 else 2.34
        s.box('Socket', 'locker', x, 0, 2.064, .144, width, .353, .006)
        s.box('Channel edge', 'locker', centre, sign*1.106, 2.062, HALF-.13, .122, .337, .005)
        if at_fork and sign < 0:
            continue
        lo, hi = sorted((x + sign*.069, sign*(HALF-.005)))
        s.box('Canopy', 'claret', (lo+hi)/2, 0, 1.991, hi-lo, 2.328, .166, .008)
    s.frame @= Matrix.Translation((centre, 0, 0)) @ Matrix.Diagonal((HALF/1.58, 1, 1, 1))
    well(s)


def straight(parent, outage=False):
    s = Section(parent, 'Straight junction run')
    s.box('Backplane', 'seal', 0, 0, 2.304, PITCH, 5.39, .145)
    for sign in (-1, 1):
        gallery(s, sign, outage=outage)
    panel_run(s)


def junction(parent):
    s = Section(parent, 'Junction cap')
    s.box('Pressure shell', 'seal', (EAST-2.695)/2, 0, 2.304, EAST+2.695, 2*NORTH, .145)
    s.box('Cover', 'claret', 0, 0, 1.991, 2.334, 2.334, .166, .009)
    for sign in (-1, 1):
        corner(s, sign)
        west = Section(parent, 'Continuous port run', (0, sign*NORTH/2, 0))
        west.frame @= Matrix.Rotation(pi/2, 4, 'Z') @ Matrix.Diagonal((NORTH/PITCH, 1, 1, 1))
        gallery(west, 1)
    for angle, length in ((0, EAST), (pi/2, NORTH), (-pi/2, NORTH)):
        branch = Section(parent, 'Radial cover')
        branch.frame = (Matrix.Rotation(angle, 4, 'Z')
                        @ Matrix.Translation(((length+EDGE)/2, 0, 0))
                        @ Matrix.Diagonal(((length-EDGE)/PITCH, 1, 1, 1)))
        panel_run(branch, at_fork=True, east=angle == 0)


def torn_web(s, top, side):
    """The last transverse web is split at the shoulder and at the sill."""
    rows = []
    # Trace the surviving flange against the pressure shell. Alternate
    # the shear points across the aisle so the silhouette varies on approach.
    if top:
        profile = ([(0, .49), (.032, .284), (.171, .268), (.302, .17), (.56, .041)]
                   if side > 0 else [(0, .08), (.116, .17), (.171, .11), (.185, .23), (.31, .049)])
    else:
        profile = ([(0, .08), (.083, .242), (.142, .163), (.161, .354), (.27, .091), (.51, .057)]
                   if side > 0 else [(0, .12), (.148, .384), (.166, .183), (.275, .136), (.41, .049)])
    # The incoming edge is directly behind the last intact frame. Let the
    # web fold out of the frame towards the aisle, ahead of the loose leaves.
    for t, reach in profile + [(.68, .054), (.86, .045), (1., .036)]:
        x = side * .786
        rows.append([(x+dx, *roll(top, t, d)) for dx, d in (
            (-.019, -.031), (.019, -.031), (.019, reach), (-.019, reach))])
    sweep(s, 'Fractured web', 'shear', rows, .002)


def stripped(parent, mirror=False):
    """Open one bay at the failure, preserving the original curved cut edges."""
    side = -1 if mirror else 1
    for top in (True, False):
        s = junction_section(parent, top)
        sheet(s, 'Secondary shell', 'seal', 0, 2*PANEL, top, 0, 1, -.265, .045)
        for sign in (-1, 1):
            x = sign*(PANEL-.039)
            sheet(s, 'Return web', 'iron', x, .078, top, 0, 1, 0, .269)
            sheet(s, 'Sheared rim', 'locker', x, .079, top, 0, 1, .009, .026)
            sheet(s, 'Exposed edge', 'pearl', x-sign*.036, .026, top, 0, 1, .008, .181)
        pipe_bank(s, 0, PANEL-.061, top)
        sheet(s, 'Pipe support', 'iron', 0, .061, top, .065, .951, -.157, .114)
        torn_web(s, top, side)
        # Land the moving edge on the shoulder, above the deck and clear
        # of the rib. Both fragments retain the parent pressing's UVs.
        x = side * (.19 if top else -.295)
        end = (.345 if mirror else .416) if top else (.236 if mirror else .303)
        hinge = (0, *roll(top, 0))
        s.frame @= (Matrix.Translation(hinge)
                    @ Matrix.Rotation(radians((32 if mirror else 22) if top else -16), 4, 'X')
                    @ Matrix.Translation(tuple(-d for d in hinge)))
        formed_skin(s, x, top, int(x < 0), end=end)
        sheet(s, 'Folded lip', 'shear', x, PANEL-.014, top, end-.008, end+.002, .002, .105)
        for offset in (-.512, .512):
            sheet(s, 'Torn return', 'shear', x+offset, .032, top, 0, end, -.035, .078)
        for offset in (-.422, .422):
            sheet(s, 'Rear stiffener', 'alloy', x+offset, .044, top, .014, end-.004, -.043, .034)
    junction_belt(parent, True)


ASSEMBLIES = [
    ('JunctionFork', junction),
    ('JunctionRun', straight),
    ('JunctionOut', lambda p: straight(p, True)),
    ('JunctionBreak', stripped),
    ('JunctionTear', lambda p: stripped(p, True)),
]


def check_fork(path):
    """All four sets of bent tubes must land on the straight gallery sockets."""
    with np.load(path) as data:
        for d, r, _ in GALLERY:
            vertices = data['rs_mainpipe' if r >= .075 else 'rs_pipe'][:, :, :3].reshape(-1, 3)
            for sign in (-1, 1):
                for i in range(12):
                    u = d + r*cos(i*pi/6)
                    z = 2.018+r+r*sin(i*pi/6)
                    for p in ((u, sign*NORTH, z), (EAST, sign*u, z)):
                        if not np.any(np.all(np.abs(vertices-p) < .0001, axis=1)):
                            raise ValueError(f'Open gallery end at {p}')


def check_edges(path):
    """Check both lifted skins even on the shorter south wall station."""
    span = 24.92 - 22.84
    with np.load(path) as data:
        offset = np.max(np.abs(data['rs_liner'][:, :, 0])) * span / HALF
    if offset + LINER_RIB/2 + .01 > span/2:
        raise ValueError(f'{path.stem}: sprung panel reaches the pressure frame')


if __name__ == '__main__':
    dest = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    library(dest / 'JunctionHull.blend', ASSEMBLIES)
    for name, _ in ASSEMBLIES:
        export(dest / (name+'.npz'), name, panel_spacing=.16)
    check_fork(dest / 'JunctionFork.npz')
    check_pipe_joins(dest / 'JunctionRun.npz')
    check_pipe_joins(dest / 'JunctionOut.npz')
    for part in ('JunctionBreak', 'JunctionTear'):
        check_edges(dest / (part+'.npz'))
