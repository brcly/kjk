"""Abandoned apartment flooring. X points to the cots, Y to the windows."""

from bisect import bisect_right

from blender_bunk import mesh_object

# The narrow longitudinal borders and the broader outer bands have
# different widths. Both turn on the same joint near the workshop.
AISLE, INNER, FIELD, OUTER = 2.254, 2.7045, 5.409, 5.909
TURN, CROSS = 11.6205, 12.0467
FINISHES = ['rs_flag', 'rs_sage', 'rs_ink']


def course(x, y):
    if x < AISLE or x > OUTER:
        return 0
    if x > FIELD:
        return 2
    if y > CROSS:
        return 0
    if x < INNER or y > TURN:
        return 2
    return 1


def samples(stops, joints):
    # The extra flat run outside each lip keeps its smoothed normals off
    # the broad flats. The lightmap samples those surfaces independently.
    sites = set(stops)
    for c in joints:
        sites.update(c+i for i in (-.010,-.006,-.002,.002,.006,.010))
    return sorted(sites)


def flooring(parent):
    # Share the grid at every boundary, including where the border turns
    # through 90 degrees. One continuous surface with no raised overlays.
    joints = [0, AISLE, INNER, FIELD, OUTER, 7.424]
    xs = sorted({sign*x for x in joints for sign in (-1,1)})
    rows = [3.522, 6.0795, 8.637, TURN, CROSS]
    grid = samples([*xs,-9.424,9.424], xs)
    levels = samples([.7605,*rows,10.512,13.764,13.837], rows)

    def half_tile(value, stops):
        index = min(len(stops)-2, max(0, bisect_right(stops, value)-1))
        return .5*(index+(value-stops[index])/(stops[index+1]-stops[index]))

    def panel(name, across, along, passage=False):
        vertices, uv, faces, slots = [], [], [], []
        for j,y in enumerate(along):
            for i,x in enumerate(across):
                d = abs(x)
                # The centre seam and the faint transverse joins are
                # shallow enough to pass under a chair or pedestal.
                gap = d
                if not passage:
                    gap = min(gap, abs(d-AISLE), abs(d-FIELD), abs(d-OUTER), abs(d-7.424))
                    if y <= CROSS:
                        gap = min(gap, abs(d-INNER))
                    if AISLE <= d <= FIELD:
                        gap = min(gap, abs(y-TURN))
                    if d <= FIELD or d >= OUTER:
                        gap = min(gap, abs(y-CROSS))
                    gap = min(gap, *(abs(y-a) for a in rows[:3]))
                z = -.00120*max(0, 1-gap/.006)**2
                # Carry the outer floor behind the skirting. Leave the
                # central aisle flush against the edge of the door apron.
                edge = .747 if not passage and not j and d >= INNER else y
                vertices.append((x,edge,z))
                # Align the four quadrants of the finish with the broad
                # slab joints, despite the unequal measured course lengths.
                if passage:
                    u = (y+2.7235)*.25
                else:
                    u = half_tile(y, [.7605,*rows[:3],CROSS,13.837])
                v = half_tile(d, [0,AISLE,FIELD,7.424,9.424])
                uv.append((u, v if x > 0 else -v))
                if not i or not j:
                    continue
                u, v = abs((across[i-1]+x)/2), (along[j-1]+y)/2
                if not passage:
                    if u > 7.424 and not 3.522 < v < 10.512:
                        continue
                    if u > FIELD and v > 13.764:
                        continue
                k = len(vertices)-1
                faces.append((k-len(across)-1,k-len(across),k,k-1))
                slots.append(0 if passage else course(u,v))
        mesh = mesh_object(name, vertices, faces, uv, FINISHES, parent).data
        mesh.polygons.foreach_set('material_index', slots)
        # The last sage course stops one border-width early. Split its
        # UVs at the turn without splitting the shared geometry.
        layer = mesh.uv_layers.active.data
        for face in mesh.polygons:
            if face.material_index == 1:
                for corner in face.loop_indices:
                    row = mesh.loops[corner].vertex_index // len(across)
                    layer[corner].uv.x = half_tile(along[row], [.7605,*rows[:3],TURN])

    panel('Apartment', grid, levels)
    # The aprons of DoorLining extend 0.7605 m each side of each pivot.
    panel('Between doors', samples([-AISLE,0,AISLE], [0]), [-2.7235,-.7605], True)
