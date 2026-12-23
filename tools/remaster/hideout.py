"""Stage a K1 hideout study from a clean tar_m02af room survey."""

import argparse
from math import sqrt
from pathlib import Path
import shutil

import numpy as np

from hideout_bays import WALL_CUTS, bays, piers
from room_job import Job


def point(depth, along, z):
    """From the door, +depth to the beds and +along to the workbench."""
    return [15.75 + (depth-along)/sqrt(2), -15.75 + (depth+along)/sqrt(2), z]


# World-space waypoints in m02af.git. The first Carth encounter has
# a different mark from the party members waiting at the hideout.
VISITS = {
    'pebn_carth': (80.45730, 134.18503),
    'pebn_bastila': (79.16953, 137.76040),
    'pebn_mission': (88.56097, 141.36920),
    'pebn_zaalbar': (91.80185, 138.16345),
    'pebn_t3m4': (86.64529, 142.95393),
    'tar02_sw02af': (88.42194, 136.20877),
    'tar02_swoopapt': (82.39352, 138.77109),
    'tar02_wpcarbascs': (82.26328, 138.65692),
}


def plan_of(x, y):
    """The depth and along of a room position, the inverse of `point`."""
    u, v = x - 15.75, y + 15.75
    return (u+v)/sqrt(2), (v-u)/sqrt(2)


def grime_plan():
    """Where dust lies, where it is worn away, and where dirt runs down.

    The tenants walk from the door to the round table, around it, and on to
    the workbench. They turn off to the cots and to the places where the
    party waits. The seating bays nobody uses keep their dust, and the
    corners gather the most. Dirt has run down the plaster under each strip
    housing on the seating side, worst under the failed strip of Cove2.
    """
    def at(depth, along):
        return point(depth, along, 0)[:2]
    ring = [at(1.95*np.sin(a), 8.10+1.95*np.cos(a)) for a in np.linspace(0, 2*np.pi, 25)]
    paths = [
        [*at(0, .9), *at(0, 6.1), 1.5, .85],
        [*np.ravel(ring), .9, .6],
        [*at(0, 10.1), *at(0, 12.9), 1.3, .8],
        *[[*at(2.0, along), *at(5.7, along), .85, .55] for along in (4.55, 9.65)],
    ]
    for position in VISITS.values():
        x, y = np.subtract(position, [75, 150])
        depth, along = plan_of(x, y)
        paths.append([x, y, 1.0, .7])
        paths.append([*at(0, along), x, y, .7, .45])
    ledges = []
    for (name, depth, start, end), amount in zip(
            (bay for bay in bays() if bay[1] < 0), (.5, .65, .95, .55)):
        # The plaster lining's face lies 540 mm into the wall from the
        # bay's line. The strip housing's lower edge is 1.35 m up.
        a, b = at(depth-.54, start+.05), at(depth-.54, end-.05)
        ledges.append([*a, *b, .09, 1.35, amount])
    # The frame and texels per metre, then the floor's film, the drifts'
    # width, the strength, and the colours of the dust and of the grime.
    return dict(grime_frame=[0, -23, 23, .2, 25, 0],
                grime_look=[.55, .24, .75, .53, .51, .47, .17, .16, .14],
                grime_paths=[[float(v) for v in path] for path in paths],
                grime_ledges=[[float(v) for v in ledge] for ledge in ledges])


def check_cot(folder):
    # Stationary room clearances do not see spawned fixtures. Check both
    # exported parts at the actual model pivot, before applying GIT bearings.
    with np.load(folder / 'cot_object02.npz') as cot, np.load(folder / 'cot_mesh10.npz') as panel:
        shell = cot['rs_ceramic'][..., :3].reshape(-1, 3)
        glass = panel['rs_opaline'][..., :3].reshape(-1, 3)
        if (not np.allclose(shell.min(0), [-1.446, -.570, 0], atol=.004)
                or not np.allclose(shell.max(0), [1.446, .570, .727], atol=.004)
                or np.any((shell[:, 2] < .30) & (shell[:, 0] < .815 - 1.2*shell[:, 2]))):
            raise ValueError('Check foot gap, height and clearance under the military cot')
        if (not np.allclose(glass.mean(0), [1.139, 0, .5965], atol=.01)
                or not np.allclose(np.ptp(glass, axis=0), [.11, 1.045, .167], atol=.006)
                or abs((glass[:, 0]-1.139)*.839 - (glass[:, 2]-.5965)*.545).max() > .005):
            raise ValueError('Check inclined head panel orientation, size and seat')


def check_workshop(folder):
    # Fixture limits are local to each moving model. Also verify their
    # clearance from the wall and hood in the shared plan coordinates.
    with np.load(folder / 'bench_box155698.npz') as bench, np.load(
            folder / 'bench_object5048.npz') as lamp, np.load(folder / 'Pier.npz') as pier:
        parts = np.concatenate([v.reshape(-1, 8)[:, :3] for v in bench.values()])
        panel = bench['rs_scope'][..., :3].reshape(-1, 3)
        # The polished patches are under the loose tools in the bench's local frame.
        plate = bench['rs_worktop'].reshape(-1, 8)
        top = plate[plate[:, 5] > .999]
        if (not len(top) or not np.allclose(np.ptp(top[:, :2], axis=0), [1.771, .807], atol=.002)
                or not np.allclose(top[:, 2], .800, atol=.0003)
                or not np.allclose(top[:, 6:], .5 + (top[:, :2] + [0, .058]) / [1.82, .85], atol=.0001)):
            raise ValueError('Check worktop height, footprint and alignment of wear with tools')
        rim = lamp['rs_task'][..., :3].reshape(-1, 3)
        wall = pier['rs_pier'][..., :3].reshape(-1, 3)
        hood = pier['rs_hood'][..., :3].reshape(-1, 3)
        lower = wall[wall[:, 2] < 2, 1]
        if 13.22037 + parts[:, 1].max() + .003 > 13.751 + lower.min():
            raise ValueError('Bench or display intrudes into pier')
        if (panel[:, 0].max()-.27724 > hood[:, 0].min()-.05
                or parts[parts[:, 0] > -.2, 2].max() > hood[:, 2].min()-.30):
            raise ValueError('Check hood clearance over worktop and beside display')
        if (not np.allclose(rim.min(0), [-.927, -.4805, .794], atol=.002)
                or not np.allclose(rim.max(0), [.927, .38, .846], atol=.002)
                or np.any((abs(rim[:, 0]) < .895) & (rim[:, 1] < .35))):
            raise ValueError('Check three-sided task light and open front edge')


def closed_mesh(parts, name):
    # Weld material and UV splits by position and require one reverse
    # partner for every directed edge, including along the binding.
    p = np.concatenate([v[:, :, :3] for v in parts.values()])
    edges = np.concatenate((p, np.roll(p, -1, axis=1)), axis=2).reshape(-1, 6)
    if (len(np.unique(edges, axis=0)) != len(edges)
            or len(np.unique(np.vstack((edges, np.roll(edges, 3, axis=1))), axis=0)) != len(edges)):
        raise ValueError(f'Open or duplicated hideout {name} faces')
    return p.reshape(-1, 3)


def check_chair(folder, name, height):
    with np.load(folder / (name + '.npz')) as chair:
        p = closed_mesh(chair, name)
        if (not np.allclose(p.min(0), [-.574, -.659, 0], atol=.002)
                or not np.allclose(p.max(0), [.574, .659, .798], atol=.002)):
            raise ValueError(f'Check {name} envelope and floor contact')
        seat = p[(abs(p[:, 0]+.16) < .025) & (abs(p[:, 1]) < .05)]
        if not len(seat) or abs(seat[:, 2].max()-height) > .005:
            raise ValueError(f'Check {name} seat height')
        if np.any((p[:, 0] < .08) & (abs(p[:, 1]) < .37) & (p[:, 2] > height+.02)):
            raise ValueError(f'Obstructed {name} seat')
        trim = chair['rs_binding'].reshape(-1, 8)[:, :3]
        for side in (-1, 1):
            edge = trim[(side*trim[:, 1] > .63) & (trim[:, 2] > .30)]
            if not len(edge) or np.ptp(edge[:, 0]) < .98:
                raise ValueError(f'Check {name} shoulder binding')
        return p[p[:, 2] >= .30, :2]


def check_table(folder):
    with np.load(folder / 'RoundTable.npz') as table:
        closed_mesh(table, 'table')
        for mat, radius, bottom, top in [('plinth', .631, .012, .300),
                                         ('drum', 1.2714, .300, .74875),
                                         ('slate', 1.189, .746, .74875)]:
            p = table['rs_' + mat].reshape(-1, 8)[:, :3]
            r = np.linalg.norm(p[:, :2], axis=1)
            if mat == 'plinth' and abs(r[p[:, 2] < .27].max() - .5985) > .0005:
                raise ValueError('Check pedestal width below collar')
            if not np.allclose([r.max(), p[:, 2].min(), p[:, 2].max()],
                               [radius, bottom, top], atol=.0005):
                raise ValueError(f'Check hideout table {mat} section')
            if mat == 'drum':
                # Also reject a coarse polygon with the right bounding box.
                angles = np.arctan2(p[r > 1.270, 1], p[r > 1.270, 0]) % (2*np.pi)
                if np.diff(np.sort(angles), append=angles.min()+2*np.pi).max() > .034:
                    raise ValueError('Faceted hideout table rim')


def check_bay(folder, name, depth, start, end):
    """Check the exported geometry, including contact at the retained shell."""
    half = (end-start)/2
    with np.load(folder / (name + '.npz')) as parts:
        faces = np.concatenate([v[:, :, :3] for v in parts.values()])
        a, b, c = faces.transpose(1, 0, 2)
        area = np.linalg.norm(np.cross(b-a, c-a), axis=1)
        if not np.all(area > 1.e-9):
            raise ValueError(f'Degenerate faces in {name}')
        vertices = faces.reshape(-1, 3)
        for z, y in [(-.012, 0), (3.15, -1.983)]:
            row = vertices[(abs(vertices[:, 2]-z) < .008) & (abs(vertices[:, 1]-y) < .014)]
            if not len(row) or row[:, 0].min() > -half+.006 or row[:, 0].max() < half-.006:
                raise ValueError(f'{name} misses floor or crown')
        # Detect lost sections and coarse flat facets on the rolled surface.
        slot = 'rs_soffit' if depth < 0 else 'rs_vault'
        curve = parts[slot].reshape(-1, 8)
        curve = curve[curve[:, 2] > 2.26]
        if (not len(curve) or np.ptp(curve[:, 1]) < 1.59
                or np.diff(np.unique(curve[:, 1])).max() > .102):
            raise ValueError(f'Check {name} upper curve')
        if depth < 0:
            # The dead section of Cove2 is still part of the lens run.
            dead = parts['rs_deadglass'].reshape(-1, 8) if 'rs_deadglass' in parts else np.zeros((0, 8))
            if (len(dead) > 0) != (name == 'Cove2') or (len(dead) and np.ptp(dead[:, 0]) > .65):
                raise ValueError(f'Only one section of Cove2 should be dead, not {name}')
            lens = np.vstack((parts['rs_stripglass'].reshape(-1, 8), dead))
            if (abs(lens[:, 0].min()+half) > .04 or abs(lens[:, 0].max()-half) > .04
                    or np.diff(np.unique(lens[:, 0])).max() > .13
                    or np.any(lens[:, 5] > -.85)
                    or np.max(abs(lens[:, 2]+lens[:, 1]*.15/.361-1.50)) > .017):
                raise ValueError(f'Check {name} light coverage and rake')
        elif depth > 9:
            # line195 contains the ends of the recess as well as the wall.
            # Probe both side returns through the depth of the sleeping bay.
            middle = (start+end)/2 - (5.337 if name == 'Sleep1' else 8.740)
            for side in (-1, 1):
                limit = middle + side*1.16
                wall = faces[np.all(abs(faces[:, :, 0]-limit) < .04, axis=1)]
                for height in (.58, .90, 1.18):
                    edges = np.roll(wall, 1, axis=1)
                    cut = (wall[:, :, 2] < height) != (edges[:, :, 2] < height)
                    u, v = wall[cut], edges[cut]
                    y = u[:, 1]+(v[:, 1]-u[:, 1])*(height-u[:, 2])/(v[:, 2]-u[:, 2])
                    spans = np.sort(y.reshape(-1, 2), axis=1)
                    reach = .60
                    for low, high in spans[spans[:, 0].argsort()]:
                        if low > reach+.001:
                            break
                        reach = max(reach, high)
                    if reach < 1.87:
                        raise ValueError(f'Open end on {name} at {height} m')


def check_entry(folder):
    """Check both lit faces, the shared track and the pockets behind each jamb."""
    def load(name):
        with np.load(folder / (name + '.npz')) as parts:
            return {slot: faces[:, :, :3] for slot, faces in parts.items()}

    for side, node in [(1,'huba166'), (-1,'huba168')]:
        leaf = load(node)
        points = np.concatenate(list(leaf.values())).reshape(-1,3)
        # The rest poses meet at x=0. A swapped leaf looks right shut,
        # but would drive through its neighbour on the first opening key.
        points[:, 0] *= side
        if (not np.allclose(points.min(0), [0,-.112,.001], atol=.001)
                or not np.allclose(points.max(0), [2.528,.112,2.587], atol=.001)):
            raise ValueError(f'Check {node} bind pose, thickness and meeting edge')
        arc = leaf['rs_olive'].reshape(-1,3)
        if any(not np.any((arc[:, 0]*side > 1.9) & (arc[:, 1]*face > .1))
               for face in (-1,1)):
            raise ValueError(f'Check {node} outer arcs on both faces')

    lining = load('DoorLining')
    # Include both GIT offsets, the 3 m lateral stroke and 200 mm offset
    # towards the apartment. Clearance to the underside is under 1 mm.
    faces = np.concatenate(list(lining.values()))
    if np.any(np.all((faces.max(1) > [-5.53,-.118,.0005]) &
                     (faces.min(1) < [ 5.53, .324,2.597]), axis=1)):
        raise ValueError('Obstruction in sliding door track')
    glass = lining['rs_stripglass'].reshape(-1,3)
    for side in (-1,1):
        # Each stroke has a full-height end stop. Without it one can
        # see the skyline through the wall at the reveal camera.
        stop = faces[np.all(faces[:,:,0]*side > 5.53, axis=1)]
        # Count only the inward face inside the slot. The ends of the
        # floor and lid can have the same combined bounds as a full stop.
        stop = stop[np.all((stop[:,:,0]*side < 5.55), axis=1)]
        a,b,c = stop.transpose(1,0,2)
        area = -side*np.cross(b-a,c-a)[:,0].sum()/2
        if area < 2.60*.53:
            raise ValueError('Unsealed door pocket')
        for face in (-1,1):
            # Measure the inner edge of the actual luminous surface.
            lip = glass[(glass[:,0]*side >= -.001) & (abs(glass[:,1]*face-.357) < .001)]
            x,z = abs(lip[:,0]), lip[:,2]
            shoulder = (x >= 1.72) & (z >= 2.099)
            angle = np.arctan2((z[shoulder]-2.1)/.302, (x[shoulder]-1.721)/.535)
            if (not len(lip) or z.min() > 0 or abs(z.max()-2.402) > .001
                    or abs(x.max()-2.256) > .001 or np.unique(x).size < 2 or np.diff(np.unique(x)).max() > .1
                    or np.diff(np.unique(np.maximum(0,z))).max() > .101
                    or np.diff(np.sort(np.r_[0,angle,np.pi/2])).max() > .058):
                raise ValueError('Broken door light or faceted shoulder')


def check_upper(folder):
    """Check coverage in the exported door frame, before the room rotation."""
    with np.load(folder / 'Ceiling.npz') as ceiling:
        skin = ceiling['rs_skimming']
        a, b, c = skin[:, :, :3].astype(float).transpose(1, 0, 2)
        area = np.cross(b-a, c-a)[:, 2] / 2
        z = skin[:, :, 2]
        if (np.any(area >= 0) or np.any(skin[:, :, 5] > -.8)
                or abs(area.sum()+15.501*13.501) > .0001
                or abs(z.max()-10.906) > .001 or abs(z.min()-10.822) > .001):
            raise ValueError('Check ceiling coverage, winding and rolled edge')

    def covers(faces, axis, lo, hi, u, z, name):
        # Project only the faces in the expected depth range. A backing
        # wall behind the next bay must not hide a missing return.
        depth = faces[:, :, axis]
        p = faces[(depth.min(1) >= lo) & (depth.max(1) <= hi)][:, :, [1-axis,2]]
        edge = np.roll(p, -1, axis=1)-p
        for height in z:
            row = (p[:, :, 1].min(1) <= height) & (p[:, :, 1].max(1) >= height)
            du, dz = edge[row].transpose(2, 0, 1)
            for at in u:
                cross = du*(height-p[row,:,1])-dz*(at-p[row,:,0])
                if not np.any((cross.min(1) >= -1e-7) | (cross.max(1) <= 1e-7)):
                    raise ValueError(f'Open {name} at {at:.3f}, {height:.3f}')

    with np.load(folder / 'HighWalls.npz') as walls:
        fields = walls['rs_bluelime']
        for name, depth, start, end in bays():
            x = depth-np.sign(depth)*1.983
            covers(fields, 0, x-.055, x+.055, [start+.004,(start+end)/2,end-.004],
                   [3.156,4.79,4.80,4.81,8,10.90], name)
        covers(walls['rs_celadon'], 1, .74, .77, [-2.24,-1.725,0,1.725,2.24],
               [2.929,6,10.91], 'door wall')
        for side in (-1,1):
            covers(walls['rs_ribcoat'], 1, .74, .77, [side*x for x in (2.56,4.55,7.3,7.96)],
                   [.005,.22], 'entry skirting')
            covers(walls['rs_ribcoat'], 1, .74, .77, [side*x for x in (2.26,4.55,5.43)],
                   [2.932,3.15,10.91], 'entry panel')


def check_floor(folder):
    """Check the exported slab in the apartment frame before room rotation."""
    with np.load(folder / 'Floor.npz') as floor:
        if set(floor.files) != {'rs_flag', 'rs_sage', 'rs_ink'}:
            raise ValueError('Missing apartment floor finish')
        parts = {name: floor[name] for name in floor.files}
    for name, faces in parts.items():
        if not len(faces) or not np.isfinite(faces).all() or np.any(faces[..., 5] < .90):
            raise ValueError(f'Check {name} floor normals and UVs')
        x, y = faces[..., :2].mean(axis=1).T
        d = abs(x)
        green = (d > 2.7045) & (d < 5.409) & (y < 11.6205)
        band = ((d > 2.254) & (d < 5.909) & ~green
                & ((y < 12.0467) | (d > 5.409)))
        if not {'rs_flag': ~(green | band), 'rs_sage': green, 'rs_ink': band}[name].all():
            raise ValueError(f'Check {name} border turns and aisle width')

    p = np.concatenate([v[..., :3] for v in parts.values()]).astype(float)
    a, b, c = p.transpose(1, 0, 2)
    area = np.cross(b-a, c-a)[:, 2] / 2
    passage = a[:, 1] < 0
    # The two wings widen by 2 m between the piers. Allow the narrow
    # returns under the entry skirting and beyond the last window pier.
    room = (14.848*(13.764-.747) + 4*(10.512-3.522)
            + 10.818*(13.837-13.764) - 5.409*(.7605-.747))
    if (np.any(area <= 0) or abs(area[passage].sum()-4.508*1.963) > .0001
            or abs(area[~passage].sum()-room) > .0001
            or abs(p[..., 2].min()+.0012) > .00001 or abs(p[..., 2].max()) > .00001):
        raise ValueError('Check floor footprint, winding and joint depth')

    # Only the two outer perimeters may have unmatched edges. Weld in
    # XYZ so a vertical split along a material change also fails.
    vertices, index = np.unique(p.reshape(-1, 3), axis=0, return_inverse=True)
    index = index.reshape(-1, 3)
    edges = np.stack((index, np.roll(index, -1, axis=1)), axis=-1).reshape(-1, 2)
    pairs, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    boundary = vertices[pairs[counts == 1], :2]
    length = np.linalg.norm(boundary[:, 1]-boundary[:, 0], axis=1).sum()
    # Includes two short diagonal edges beneath the skirting.
    perimeter = 2*(18.848+13.837-.747 + 4.508+1.963 + np.hypot(.0135,.002)-.002)
    if np.any(counts > 2) or abs(length-perimeter) > .0001:
        raise ValueError('Open or overlapping apartment floor joints')


# Litter the tenants left behind, in plan coordinates: template, depth,
# along and room yaw in degrees. Every piece lies against a wall, out of
# the central lane and away from the furniture and the companions' marks.
LITTER = [
    # Under the dead lens section of the third seating strip.
    ('LitterSheet', -8.95, 9.30, 163),
    ('LitterFold', -8.62, 9.74, 212),
    ('LitterBall', -9.15, 9.98, 70),
    # In the deep corner behind the sheeted chair.
    ('LitterCurl', -9.05, 6.45, 121),
    ('LitterSheet', -8.70, 6.02, 96),
    # Beside the entry wall on the seating side.
    ('LitterSheet', -3.25, 1.05, 200),
    ('LitterFold', -3.80, 1.30, 251),
    # In the first sleeping bay, by the high seat.
    ('LitterCurl', 7.05, 3.15, -12),
    ('LitterBall', 7.22, 2.62, 15),
    # Against the end wall of the bay nearest the windows.
    ('LitterCanister', 7.34, 11.25, -39),
]


def wall_depth(depth, along):
    """How far the wall behind a point stands from the lane's centre line."""
    from hideout_bays import COTS, STRIPS
    stops = STRIPS if depth < 0 else COTS
    for i, (a, b) in enumerate(zip(stops[::2], stops[1::2])):
        if a+.12 <= along <= b-.12:
            return 9.409 if i in (1, 2) else 7.409
    raise ValueError(f'Litter at along {along:.2f} is not inside a wall bay')


def check_litter(folder, obstacles):
    # Pieces in a cluster lie side by side. None rests on another.
    for i, (_, d0, a0, _) in enumerate(LITTER):
        for _, d1, a1, _ in LITTER[i+1:]:
            if np.hypot(d1-d0, a1-a0) < .4:
                raise ValueError(f'Litter at along {a0} and {a1} overlaps')
    for template, depth, along, yaw in LITTER:
        with np.load(folder / (template + '.npz')) as parts:
            p = np.concatenate([v[:, :, :3].reshape(-1, 3) for v in parts.values()])
        if p[:, 2].min() < 0 or p[:, 2].max() > .09:
            raise ValueError(f'{template} must rest on the floor and stay low')
        a = np.radians(yaw)
        c, s = np.cos(a), np.sin(a)
        x, y, _ = point(depth, along, 0)
        room = p[:, :2] @ [[c, s], [-s, c]] + [x, y]
        # Back into plan coordinates to test the wall, lane and entry wall.
        d = ((room[:, 0]-15.75) + (room[:, 1]+15.75))/sqrt(2)
        u = ((room[:, 1]+15.75) - (room[:, 0]-15.75))/sqrt(2)
        if np.abs(d).max() > wall_depth(depth, along)-.02:
            raise ValueError(f'{template} at along {along} cuts into the wall')
        if np.abs(d).min() < 2.254+.25 or u.min() < .7605+.05:
            raise ValueError(f'{template} at along {along} lies in the lane or the entry wall')
        for name, (ox, oy, reach) in obstacles.items():
            if np.hypot(room[:, 0]-ox, room[:, 1]-oy).min() < reach:
                raise ValueError(f'{template} at along {along} is too close to {name}')


def plan(survey, dest):
    check_floor(dest)
    check_upper(dest)
    check_entry(dest)
    check_cot(dest)
    check_workshop(dest)
    check_table(dest)
    expected = dict(mesh507=19, mesh580=19, mesh546=48, plane76=44,
                    box238=4, box229=12, mesh540=48, object385=4,
                    cylinder13=16, mesh589=96, ngon21=14, cylinder12=16, mesh570=96, ngon20=14,
                    box230=158, box228=158, box227=158, box234=158, **WALL_CUTS,
                    object376=16, mesh557=16, plane01=2, plane74=64, mesh561=14,
                    mesh543=32, plane72=16, mesh585=12, mesh586=18, mesh587=18, mesh588=12,
                    object01=8,
                    object133=32, object135=96, object306=48, line170=48, mesh547=152,
                    box223=20, object386=32, object387=48, line199=48, mesh579=128,
                    mesh563=20, mesh565=58, mesh581=10, mesh582=23, mesh583=10, mesh584=23)
    job = Job(survey, 'tar_m02af', 'm02af_01a', 'ta', expected,
              [0, -23, -.02], [23, .2, 11.4],
              [point(0, 9, 1.4), [0, -23, 0], [23, .2, 11.4]],
              [.34, .83], style='taris.toml', light_profile='watch')
    if job.cuts != expected or job.config['origin'] != [75, 150, 0]:
        raise ValueError(f'Unexpected hideout shell or room origin, found {job.cuts}')
    job.put('DoorCasing', *point(0, 0, 0)[:2], yaw=45)
    # The two inner inlays of mesh547 are part of the floor now.
    job.put('Floor', *point(0, 0, 0)[:2], yaw=45)
    job.put('HighWalls', *point(0, 0, 0)[:2], yaw=45)
    for name in ('Ceiling', 'CeilingPanels', 'EndWalls', 'Ribs'):
        job.put(name, *point(0, 0, 0)[:2], yaw=45)
    # The second instance closes the short passage beyond the party
    # selection door. Both keep the original GIT bearings and pivots.
    for template, along, anchor in [
            ('tar02_aptdoor', 0, [15.7445,-15.744,0]),
            ('sw_door_taris004', -3.484, [18.208,-18.208,0])]:
        job.put('DoorLining', *point(0, along, 0)[:2], yaw=45)
        job.fixtures.append(dict(model='dor_lts02', template=template, anchor=anchor))
        for i in range(-4,5):
            x,y,_ = point(i*.449, along, 0)
            job.clearance[f'{template}_opening{i+4}'] = [[x-.28,y-.28,.015], [x+.28,y+.28,2.09]]
        for side in (-1,1):
            x,y,_ = point(0, along+side*.81, 0)
            job.clearance[f'{template}_use{side+1}'] = [[x-.32,y-.32,.01], [x+.32,y+.32,2.18]]
    # Both UV wraps start at 70 degrees in room space. Protect the
    # original knee recess at either set of seats and the clear top.
    for name, x, y in [('centre', 10.03365, -10.00982), ('side', 8.78801, -17.29172)]:
        job.put('RoundTable' if name == 'centre' else 'SideTable', x, y, yaw=70)
        job.clearance[name] = [[x-.85, y-.85, .752], [x+.85, y+.85, 1.9]]
        for i, (dx, dy) in enumerate([(1, 0), (-1, 0), (0, -1), (0, 1)]):
            u, v = x+.92*dx, y+.92*dy
            job.clearance[f'{name}_foot{i}'] = [[u-.2, v-.2, .01], [u+.2, v+.2, .29]]
    job.clearance['carth_scene'] = [[8.28, -11.62, .01], [8.88, -11.02, 1.9]]
    # Reserve room for idle turns and a tall companion's shoulders.
    for mark, position in VISITS.items():
        x, y = np.subtract(position, job.config['origin'][:2]).tolist()
        job.clearance[mark] = [[x-.46, y-.46, .01], [x+.46, y+.46, 2.25]]
    lower = check_chair(dest, 'Armchair', .399)
    check_chair(dest, 'HighSeat', .467)
    for node, x, y, yaw in [('box230', 9.82847, -19.16853, 231),
                            ('box228', 6.68527, -18.37418, 231),
                            ('box227', 18.68287, -10.32484, 332.5),
                            ('box234', 11.23878, -2.30362, 90)]:
        high = node == 'box227'
        job.put('HighSeat' if high else 'Armchair', x, y, yaw=yaw)
        # Sheets cover the two chairs nobody has used since the tenants
        # left. The party uses the open seat beside the side table.
        if node in ('box228', 'box234'):
            job.put('DustSheet', x, y, yaw=yaw)
        a = np.radians(yaw)
        c, s = np.cos(a), np.sin(a)
        if node in ('box230', 'box228'):
            delta = lower @ [[c, s], [-s, c]] + [x-8.78801, y+17.29172]
            if np.linalg.norm(delta, axis=1).min() < 1.2714+.085:
                raise ValueError(f'{node} too close to table rim')
        u, v = x-.17*c, y-.17*s
        job.clearance[node] = [[u-.17, v-.17, .50 if high else .43], [u+.17, v+.17, 1.7]]
    job.put('Pier', *point(0, 13.751, 0)[:2], yaw=45)
    # The task rim and inclined cot lights are part of their fixtures.
    # Only the two window returns need separate area sources.
    job.config['light_panels'] = []
    # Local light for moving characters and rigged objects. The probes
    # sample at body height. Keep each return on its own side of the room.
    job.config['bounce'] = [
        # The two inclined cot lights face towards the gap at the feet.
        *[[*point(8.16, y, .97), 2.55, .36, .395, .33] for y in (4.55, 9.65)],
        [*point(6.55, 6.86, 1.38), 3.95, .30, .33, .305],
        # Cool reflected light over the table, then warm light returning
        # from the window slopes onto the aisle and the bench operator.
        [*point(3.12, 7.44, 1.62), 4.35, .33, .315, .29],
        [*point(-.28, 12.65, 1.22), 2.2, .21, .225, .18],
        [*point(4.05, 10.95, 1.70), 3.75, .30, .225, .16],
        [*point(-3.72, 11.35, 1.70), 3.1, .21, .155, .105],
    ]
    # Slight scattering immediately below the strips and inside the
    # window returns. Leave the long view across the room clear.
    job.config['air_pockets'] = [
        *[[*point(x, 13.52, 1.49), 2.25, 2.25, 1.19, .65] for x in (-3.606, 3.606)],
        [*point(-.28, 13.03, 1.18), 1.55, 1.55, .80, .30],
        [*point(0, .65, 1.76), 3.18, 3.18, 1.49, .35],
    ]
    for name, depth, start, end in bays():
        check_bay(dest, name, depth, start, end)
        job.put(name, *point(depth, (start+end)/2, 0)[:2], yaw=135 if depth < 0 else -45)
        # The front opening and the original uninterrupted ledge must
        # stay clear along the run, especially beside the two armchairs.
        if depth < 0:
            lamp = point(depth+.55, (start+end)/2, 1.34)
            job.config['air_pockets'].append([*lamp, 2.10, 2.10, 1.04, .52])
            job.config['bounce'].append([*lamp, 2.85, .09, .145, .16])
            for i, along in enumerate(np.linspace(start+.24, end-.24, 8)):
                x,y,_ = point(depth-.265, along, 0)
                job.clearance[f'{name}_{i}'] = [[x-.145,y-.145,.455],[x+.145,y+.145,1.34]]
    for name, depth, along in piers():
        job.put(name, *point(depth, along, 0)[:2], yaw=135 if depth < 0 else -45)
    # A common floor lightmap carries the broad colour changes across
    # every joint. Keep the warm sill returns separate from the blue pool
    # ahead of the drum. The same neutral material receives both.
    job.config.update(grime_plan())
    job.config['floor_frame'] = [*point(0, 5.5, 0), 45, 20, 18, 24]
    job.config['floor_finishes'] = ['flag', 'sage', 'ink']
    job.config['floor_fill'] = [
        [0, 0, 25, 25, 54, 65, 68],
        [0,-7.22, 3.5, 1.95, 118, 149, 153],
        [0,-3.14, 3.2, 2.42, 166, 204, 208],
        *[[x,-4.52, 1.41, 1.84, 102, 130, 144] for x in (-1.65,1.65)],
        [0, .08, 3.6, 4.5, 134, 163, 214],
        [0, 5.42, 2.30, 1.76, 106, 101, 85],
        [0, 2.6, 1.8, 2.2, 146, 166, 184],
        *[[x, 2.52, 1.8, 2.1, 83, 104, 120] for x in (-1.24,1.24)],
        *[[x, 7.18, 2.66, 1.75, 199, 182, 158] for x in (-3.9,3.9)],
        *[[x, 4.86, 2.78, 3.41, 100, 107, 91] for x in (-3.86,3.86)],
        [-3.81, .55, 3.1, 6.15, 108, 124, 116],
        [ 3.81, 1.2, 2.67, 5.96, 86, 112, 97],
        [-4.44,-2.12, 2.32, 2.02, 83, 111, 116],
        [ 6.41, 4.97, 2.12, 3.36, 46, 69, 73],
    ]
    job.config['light_pockets'] = [
        # Broad reflected light overhead, fading before the ground floor.
        [*point(0, 6.5, 8.3), 17, 17, 6.3, 3.95, .06],
        [*point(0, 4.8, 10.91), 8.1, 8.1, 3.1, 2.05, .20],
        *[[*point(x, 6.65, 10.91), 6.4, 6.4, 2.6, 2.18, .14] for x in (-3.55, 3.55)],
        [*point(0, 9.8, 10.91), 5.9, 5.9, 2.8, 2.02, .21],
        # The projecting heads shelter the edges from the high return.
        *[[*point(x, y, 10.91), 4.9, 4.9, 1.85, .29, 0]
          for x in (-6.2, 6.2) for y in (2.0, 6.6, 11.15)],
        [*point(0, 13.60, 10.91), 5.7, 5.7, 2.15, .19, .14],
        [*point(0, .86, 7.65), 6.4, 6.4, 5.6, 3.45, .24],
        [*point(0, 13.68, 6.45), 5.9, 5.9, 3.9, 1.65, .09],
        *[[*point(x, 2.7, 7.8), 3.4, 3.4, 4.4, 3.75, .12] for x in (-5.4, 5.4)],
        # Cool indirect light reflected from the pale return and the sill.
        *[[*point(x, .74, 1.62), 2.84, 2.84, 2.74, 3.85, .85] for x in (-2.1, 2.1)],
        [*point(0, .70, 3.4), 3.5, 3.5, 6.4, 3.8, .72],
        # The low walls beside the door keep the green cast of the original.
        *[[*point(x, .75, 1.6), 3.2, 3.2, 2.3, 1.3, .9] for x in (-4.9, 4.9)],
        [*point(0, .42, .05), 3.1, 3.1, 1.5, 3.7, .83],
        [*point(0, 13.75, 6.3), 7, 7, 5.5, 3.3, 0],
        # The central drum sits in the blue pool along the entry lane.
        # The second shares the dimmer green cast of the wall seating.
        [*point(.0166, 8.101, .34), 3.7, 3.7, 1.9, 2.95, .48],
        [*point(-5.85, 3.833, .78), 2.56, 2.56, 1.65, 2.05, .26],
        # The pale base catches cool reflected light from the floor.
        [*point(-6.013, 3.833, .08), 1.78, 1.78, .5, 3.45, .84],
        # The pale walls return diffuse light across the tops of the arms.
        [*point(-6.60, 1.76, 1.1), 1.95, 1.95, 1.22, 3.4, .42],
        [*point(-8.26, 4.55, 1.1), 1.95, 1.95, 1.22, 3.4, .42],
        [*point(5.91, 1.76, 1.1), 1.95, 1.95, 1.22, 3.2, .46],
        [*point(6.32, 12.69, 1.1), 1.95, 1.95, 1.22, 3.6, .14],
        # The return off the lit wall catches the plaster above each
        # strip and fades into the cool upper wall at the crown.
        *[[*point(depth+.57, (start+end)/2, 2.26), 2.82, 2.82, 1.75, 3.05, .08]
          for _,depth,start,end in bays() if depth < 0],
        *[[*point(depth, (start+end)/2, 1.05), 2.45, 2.45, .81, 2.25, .16]
          for _,depth,start,end in bays() if depth < 0],
        # The lit heads of the two cots reach the recesses behind them.
        *[[*point(10.0, y, 1.05), 2.1, 2.1, 1.3, 3.9, .16] for y in (5.337, 8.740)],
        *[[*point(8.5, y, 1.25), 1.5, 1.5, 1.6, 3.9, .22] for y in (3.95, 10.25)],
        # The dark sheets by the door and on the deep ribs stay readable.
        *[[*point(x, .76, 5.8), 1.8, 1.8, 5.6, 2.5, .16] for x in (-3.85, 3.85)],
        *[[*point(side*6.4, y, 6.2), 1.25, 1.25, 5.2, 2.8, .16]
          for side in (-1, 1) for y in (3.75, 10.34)],
        # The original washes the tall walls with upright bands of light.
        # Dim each green field a little, then lift a band down its middle.
        *[pocket for x in (-3.55, 3.45) for pocket in (
            [*point(x, 13.72, 7.0), 3.4, 3.4, 9.5, .80, .06],
            [*point(x, 13.72, 6.4), 1.05, 1.05, 8.5, 1.95, .06])],
        *[[*point(x, .76, 6.2), .75, .75, 6.5, 1.5, .08] for x in (-1.35, 1.35)],
        # Light climbs the blue bays from the covers and fades by 7 m.
        *[[*point(depth-np.sign(depth)*1.93, (start+end)/2, 3.5), 1.75, 1.75, 4.2, 2.1, .22]
          for _,depth,start,end in bays()],
        # A soft lift keeps the relief on the pillar readable.
        [*point(0, 13.68, 5.0), 2.6, 2.6, 5.4, 2.1, .06],
        [*point(-.28, 13.53, 1.23), 1.93, 1.93, 1.54, 1.85, .04],
        [*point(0, 13.68, 3.34), 3.65, 3.65, 3.26, 1.57, .06],
        *[[*point(depth, (start+end)/2, .31), 2.2, 2.2, .79, 2.3, .16]
          for _,depth,start,end in bays()],
    ]
    # The original glazing holds back about 96% of the light from the city.
    # Two clear panes sit just inside its plane, behind the seals.
    job.config['instrument_glass'] = [
        [*point(bay, 15.862, 1.875), 45, 90, 3.03, 2.22] for bay in (-3.606, 3.606)]
    # A faint, soft reflection. A crisp one looks like a second doorway outside.
    job.reflections['pane'] = [.42, .03]
    for bay in (-3.606, 3.606):
        job.put('Window', *point(bay, 13.751, 0)[:2], yaw=45)
        # Separate the broad, cool sky return from the narrower shaft of
        # light falling across the ochre sill in the original lightmap.
        job.config['light_panels'].extend([
            [*point(bay, 15.85, 1.8), 45, 90, 2.84, 1.97, .043, .013],
            [*point(bay, 14.60, 1.20), 45, 154, .85, .44, .89, .96],
        ])
        for i in range(-3, 4):
            x,y,_ = point(bay+.39*i, 15.37, 0)
            job.clearance[f'pane_{int(bay+4)}_{i+3}'] = [[x-.19,y-.19,.83],[x+.19,y+.19,2.92]]
    job.fixtures.extend([
        dict(model='plc_reptab2', template='reptab002', anchor=[6.20575,-6.59782,0],
             bake_yaw=45, bake_nodes=['box155698', 'object5048']),
        # Only the lower body stays in place when the locker opens.
        dict(model='plc_footlker', template='footlker001', anchor=[8.42661,-4.3771,0],
             bake_yaw=135, bake_nodes=['box18']),
    ])
    for name, along in [('NearRecess', 5.337), ('FarRecess', 8.740)]:
        x, y, _ = point(9.951, along, 0)
        job.put(name, x, y, yaw=135)
        mid = point(10.53, along, 0)
        job.clearance[name] = [[mid[0]-.35, mid[1]-.35, .65], [mid[0]+.35, mid[1]+.35, 1.23]]
    # Original placeables, room-local. Both point outwards. The built-in
    # sleeping recesses above deliberately share a single orientation.
    for yaw, anchor in [(135, [15.60188, -3.34221, 0]), (-45, [18.114044, -5.87726, 0])]:
        job.fixtures.append(dict(model='plc_bed1', template='plc_bed1', anchor=anchor,
                                 bake_yaw=yaw, bake_nodes=['object02', 'mesh10']))
    job.clearance['entry'] = [[15.9, -6.8, .05], [16.54, -6.14, 1.9]]
    job.clearance['carth'] = [[12.58, -6.36, .05], [13.24, -5.70, 1.9]]
    # Keep litter off the furniture and at least 0.2 m outside each
    # companion's reserved square.
    obstacles = {mark: (*np.subtract(position, job.config['origin'][:2]), .46*sqrt(2)+.2)
                 for mark, position in VISITS.items()}
    obstacles.update({
        'armchair box230': (9.82847, -19.16853, .95), 'armchair box228': (6.68527, -18.37418, .95),
        'high seat box227': (18.68287, -10.32484, .95), 'armchair box234': (11.23878, -2.30362, .95),
        'centre table': (10.03365, -10.00982, 1.5), 'side table': (8.78801, -17.29172, 1.5),
        'workbench': (6.20575, -6.59782, 1.3), 'footlocker': (8.42661, -4.3771, 1.0),
        'cot by the door': (15.60188, -3.34221, 1.3), 'cot by the window': (18.114044, -5.87726, 1.3),
    })
    check_litter(dest, obstacles)
    for template, depth, along, yaw in LITTER:
        job.put(template, *point(depth, along, 0)[:2], yaw=yaw)
    shutil.copyfile(Path(__file__).with_name('styles') / 'taris.toml', dest / 'taris.toml')
    job.write(dest / 'hideout.toml')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    plan(args.survey, args.dest)
