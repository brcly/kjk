"""Measured landmarks for the K1 crew quarters, in room-local metres."""
from math import pi

# Window-side tread insets on object3230. The arch feet interrupt the
# run and the last panel stops short of the workstation. Metres along Y.
PORT_INLAYS = ((-6.914, -5.391), (-5.304, -3.781), (-1.979, -.295),
               (-.198, 1.486), (3.132, 4.816), (4.913, 6.439))
INLAY_X = (-4.286, -3.487)
DECK_X = (-3.335, 2.866)
DECK_Y = (-5.304, 4.088, 4.428, 6.541)
DECK_Z = -1.317
WALK_Z = -1.275
INLAY_Z = -1.266

# Section through the first hatch. The lights face across the passage,
# between the cabin wall (X=4.992) and the shutter envelope (X>=5.292).
# Each jamb has a central triplet and one light beyond each dark slot.
HATCH_Y, HATCH_Z = -1.522, .084
JAMB_OFFSET = 1.21
LENS_X, LENS_WIDTH, LENS_RADIUS = 5.125, .158, 1.411
LENS_ANGLES = (-.704, -.232, 0., .232, .704)
LENS_HALF_ANGLE = .108

# The narrower passage curve has a longer run of glass up the shoulders.
# The three central panes span about 150 px at the pod inspection camera.
PASSAGE_ANGLES = (-.817, -.277, 0., .277, .817)
PASSAGE_HALF_ANGLE = .128


def check_hatch_lenses(collection, surfaces):
    """Test the cabin return and recessed corridor hatchways before placement."""
    import numpy as np

    if collection != 'Collar':
        # The tightest full-depth return has 421 mm to the pivot.
        # Check shorter scaled returns again in the placed shutter slot.
        if any(part[:, :, 0].min() <= -(0.421 - 0.130) for part in surfaces.values()):
            raise ValueError('Passage return intrudes into the shutter slot')
    if 'rs_lens' not in surfaces:
        raise ValueError(f'{collection} has no hatchway lights')
    if collection == 'Collar':
        depth, cy, cz, offset, radius = LENS_X, HATCH_Y, HATCH_Z, JAMB_OFFSET, LENS_RADIUS
    else:
        depth, cy, cz, offset, radius = -.147, 0., .096, 1.045, 1.347
    tri = surfaces['rs_lens'][:, :, :3]
    x, y, z = tri.mean(axis=1).T
    dy = abs(y-cy)-offset
    angle = np.arctan2(z-cz,dy)
    r = np.hypot(dy,z-cz)
    if (np.any(abs(tri[:,:,0]-depth) > LENS_WIDTH/2+.002)
            or np.any(abs(r-radius) > .016)):
        raise ValueError(f'{collection} has glass outside the hatchway')
    # Project the glass area onto the inside of the curved jamb. A thin
    # wall-facing strip can match the front view but fails this test.
    a,b,c = tri.transpose(1,0,2)
    area = np.cross(b-a,c-a)*.5
    inward = -(area[:,1]*np.sign(y-cy)*dy + area[:,2]*(z-cz))/r
    angles, half = LENS_ANGLES, LENS_HALF_ANGLE
    if collection in ('PassageCabinSeal', 'PassageJunctionSeal', 'PassageBulkhead', 'PassageTransferSeal', 'PodSeal'):
        angles, half = PASSAGE_ANGLES, PASSAGE_HALF_ANGLE
    for side in (-1,1):
        for t in angles:
            pane = ((y-cy)*side > 0) & (abs(angle-t) <= half+.002) & (r < radius+.004)
            expected = LENS_WIDTH*radius*2*half
            if inward[pane].clip(0).sum() < .86*expected:
                raise ValueError(f'{collection} missing inward-facing glass at {side}, {t}')



# Banquette pivot, radial centre of a seat and pitch of its five inserts.
BENCH_ORIGIN = (-.269, 1.686, 0)
AISLE_HALF = .499
SEAT_RADIUS = 1.633
SEAT_HALF_DEPTH = .302
SEAT_ROLL = .022
SEAT_PITCH = pi / 10

# The desk outline is relative to object47's work surface, while the
# heights of the light wells on object3282 are relative to the room.
DESK_Y = 6.431
DESK_Z = -.563

# Both end walls use the same upper bank. Only the desks have a lower pair.
UPPER_WELL = ((4.165,.238),(4.165,.467),(4.102,.743),(3.954,1.045),(3.809,1.235))
LOWER_WELL = ((3.809,-.64),(3.954,-.45),(4.02,-.315))
LAMP_START = 1.852
LAMP_FACE = .371
BED_MOUTH, BED_DEPTH_SCALE = .332, .60


def lamp_tubes(upper):
    """Glass limits in the wall plane, including the angled ends at the sockets."""
    back = UPPER_WELL if upper else LOWER_WELL
    rows = (.377,.611,.845,1.079) if upper else (-.55,-.412)
    half = .114 if upper else .066

    def end(z):
        for (xa,za),(xb,zb) in zip(back,back[1:]):
            if za <= z <= zb:
                return xa+(xb-xa)*(z-za)/(zb-za)-.018
        raise ValueError('Tube outside light well')

    for z in rows:
        lo, hi = z-half, z+half
        yield lo, hi, end(lo), end(hi)


# Reading from the desks towards the bunks. Each item records the face type,
# centre X/Y and short span. Both faces read towards -X, with -Y on the right.
# Keep these independent of the procedural ceiling grid. The original middle
# pair is staggered and the seams do not divide the room into equal lengths.
INSTRUMENTS = (
    ('A', -1.320,  3.9760, .642),
    ('B', -1.320,   .6080, .638),
    ('A',   .7595, -1.1000, .666),
    ('B', -1.320, -4.5355, .679),
)


def crown_covers(tile):
    """Service cover bounds in hundredths of a sheet, top left origin."""
    if tile in (0, 5):
        return ((44, 19, 77, 36), (44, 43, 77, 60))
    if tile in (1, 3):
        return ((56, 18, 88, 76),)
    if tile in (2, 4):
        return ((50, 42, 83, 59),)
    return ()  # The last row carries instruments instead.


def check_instruments(group, graph):
    """Check the actual Blender meshes before exporting a room for baking."""
    from mathutils import Vector

    def bounds(obj):
        mesh = obj.evaluated_get(graph)
        points = [mesh.matrix_world @ Vector(v) for v in mesh.bound_box]
        return Vector(tuple(map(min, zip(*points)))), Vector(tuple(map(max, zip(*points))))

    def name(obj):
        return obj.name.partition('.')[0]

    visible = [obj for obj in group.all_objects if obj.type == 'MESH' and not obj.hide_render]
    plates = [obj for obj in visible if name(obj).startswith('Face plate ')]
    if len(plates) != len(INSTRUMENTS):
        raise ValueError(f'Expected {len(INSTRUMENTS)} ceiling instruments, found {len(plates)}')

    # World-space bounds catch a displaced parent, a flipped face, or a
    # duplicate at the expense of a missing panel, even after manual edits.
    for pattern, x, y, width in INSTRUMENTS:
        label = f'Ceiling {pattern} at ({x}, {y})'
        matches = []
        for obj in plates:
            lo, hi = bounds(obj)
            center = (lo + hi) / 2
            if name(obj) == 'Face plate ' + pattern and (center.xy - Vector((x, y))).length < .005:
                matches.append(obj)
                if abs(lo.z - 2.036) > .004 or ((hi - lo).xy - Vector((1.36, width))).length > .005:
                    raise ValueError(f'{label} has the wrong recess or span')
        if len(matches) != 1:
            raise ValueError(f'{label} missing or misplaced')

        # An off-centre feature on each face fixes both axes under rotation.
        key, u, v = ('Upper port', .127, .514) if pattern == 'A' else ('Interlock pair', .12, -.58)
        expected = Vector((x-v, y-u*width/.635))
        for obj in visible:
            if name(obj) == key:
                lo, hi = bounds(obj)
                if (((lo+hi)/2).xy - expected).length < .01 and lo.z < 2.036:
                    break
        else:
            raise ValueError(f'{label} lacks its correctly oriented {key}')
