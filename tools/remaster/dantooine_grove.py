"""The ruins, the reeds and the red haze of the Grove (`danm14ac`).

Juhani calls the Grove the place of their dark power. A red haze hangs over
the ruins where they stand, and the sky and the sunlight turn red with it.
The haze lasts only while Juhani is there.
"""
import numpy as np

from dantooine_trees import LEAVES, spread, tube
from meshwork import average, borders, divide, face_normals, lattice, smooth, unit, vertex_normals, weld

RUINS = {'lda_rock07': 'dr_ruin', 'lda_rock08': 'dr_ruin'}
REEDS = 'lda_bush03'
TILE = 2.4      # The width of the stone's picture, in metres.
STEP = .085     # The longest edge of a carved block, in metres.
MOOD = dict(at=(432, 384, 61.5), inner=34., outer=74., height=8., density=.036, distance=.0040,
            haze=(.100, .012, .011), glow=(1.10, .30, .18), shade=(.40, .165, .130),
            sky=((.070, .016, .017), (.42, .085, .060), (1.45, .58, .37)), creature='dan14_juhani')


def mood(place):
    """The entry for a room file. `place` is the room's own offset."""
    return MOOD | dict(at=(np.array(MOOD['at']) - place).round(3).tolist())


def ruin(mesh, place):
    """Wear down a block of the ruins. Its corners are rounded and chipped,
    and its faces are uneven. Open edges below the ground stay in place."""
    faces = mesh['faces']
    points = mesh['points'][faces.ravel()] + place
    flat = np.repeat(unit(face_normals(mesh['points'], faces)), 3, 0)
    # The picture lies upright on every side, at one scale.
    level = np.abs(flat[:, 2]) > .8
    side = np.where(level[:, None], np.array([1., 0, 0]), np.column_stack([-flat[:, 1], flat[:, 0], np.zeros(len(flat))]))
    side = unit(side - (side * flat).sum(1)[:, None] * flat)
    up = np.cross(flat, side)
    uv = np.column_stack([(points * side).sum(1), (points * up).sum(1)]) / TILE
    corners = np.arange(faces.size).reshape(-1, 3)
    points, fields, made, _ = divide(points, np.column_stack([uv, mesh['uv2'][faces.ravel()], flat]), corners, STEP)
    name = weld(points)
    fixed = borders(made, name)
    total = average(name, np.column_stack([fields[:, 4:7], np.ones(len(points))]))
    middle = total[:, :3] / total[:, 3:]
    length = np.linalg.norm(middle, axis=1)
    edge = smooth(.02, .25, 1 - length)
    chip = smooth(.12, .42, lattice(points * 1.9, 41)) * .055 + smooth(.25, .5, lattice(points * 4.7, 43)) * .025
    move = edge * -(.014 + chip) + .012 * lattice(points * 1.3, 47) + .008 * lattice(points * 5.1, 53)
    move[fixed] = 0
    points = points + middle / np.maximum(length, .2)[:, None] * move[:, None]
    return dict(points=points - place, normals=vertex_normals(points, made, name), uv=fields[:, :2], uv2=fields[:, 2:4],
                faces=made, count=len(faces))


def reeds(rng, mesh, kinds):
    """Clumps of tall grass where the original has a painted bush."""
    low, high = mesh['points'].min(0), mesh['points'].max(0)
    middle, half = (low + high) / 2, (high - low) / 2
    out = []
    for _ in range(26):
        turn, far = rng.uniform(0, 2 * np.pi), np.sqrt(rng.uniform()) * .95
        foot = middle + [np.cos(turn) * far * half[0], np.sin(turn) * far * half[1], 0]
        out.append(dict(foot=[*foot[:2], low[2] + .25], normal=[0., 0, 1], size=round(float(rng.uniform(1.1, 1.75) * (1.15 - .45 * far)), 2),
                        kind=int(rng.choice(kinds)), lightmap_uv=[0, 0]))
    return out


FALLS = 'lda_waterfall'
WALL = 'fall01'     # The rock wall behind the waterfall.
FOOT = 58.53        # The height of the pool under the waterfall, just above the river.
POOL = (351, 443)   # The middle of that pool.


def wall(points, faces, x, z):
    """How far south the rock wall reaches at each place, and its top."""
    a, b, c = np.moveaxis(points[faces], 1, 0)
    area = (b[:, 0] - a[:, 0]) * (c[:, 2] - a[:, 2]) - (c[:, 0] - a[:, 0]) * (b[:, 2] - a[:, 2])
    a, b, c, area = (part[np.abs(area) > 1e-9] for part in (a, b, c, area))
    x, z = x[..., None], z[..., None]
    s = ((x - a[:, 0]) * (c[:, 2] - a[:, 2]) - (c[:, 0] - a[:, 0]) * (z - a[:, 2])) / area
    t = ((b[:, 0] - a[:, 0]) * (z - a[:, 2]) - (x - a[:, 0]) * (b[:, 2] - a[:, 2])) / area
    y = a[:, 1] + s * (b[:, 1] - a[:, 1]) + t * (c[:, 1] - a[:, 1])
    return np.where((s >= 0) & (t >= 0) & (s + t <= 1), y, np.inf).min(-1)


def falls(meshes, rock, place):
    """The waterfall. The original has two flat sheets. The new one falls in
    the same place, along the rock wall (`rock`) behind it. It stacks three
    sheets in front of each other, with foam on the pool. The shader (`fall`
    in `odyssey_water.wesl`) moves the water. U holds the number of the sheet
    and the metres across, and V holds the metres that the water has fallen.
    Both are divided by 4."""
    old = np.concatenate([mesh['points'] for mesh in meshes]) + place
    left, right = old[:, 0].min() + .3, old[:, 0].max() - .3
    wide, tall = 61, 57
    s = np.linspace(0, 1, wide)
    x = left + s * (right - left)
    heights = np.linspace(68.6, FOOT - .3, 80)
    front = wall(rock, np.arange(len(rock)).reshape(-1, 3), *np.meshgrid(x, heights, indexing='ij'))
    # The top of the rock slopes back for metres. The water falls from its
    # front edge.
    solid = np.isfinite(front) & (front < front[:, 15:40].min(1, keepdims=True) + 1.3)
    lip = np.array([heights[row.argmax()] for row in solid])
    lip = np.lib.stride_tricks.sliding_window_view(np.pad(lip, 3, 'edge'), 7).min(1) - .12
    lip = np.convolve(np.pad(lip, 3, 'edge'), np.ones(7) / 7, 'valid')
    # Water cannot fall back towards the rock, so it keeps its farthest reach.
    reach = np.minimum.accumulate(np.where(solid, front, np.inf), 1)
    reach = np.where(np.isfinite(reach), reach, front.min(1, keepdims=True, where=solid, initial=460))
    for _ in range(6):
        padded = np.pad(reach, 1, 'edge')
        reach = np.minimum(reach, (padded[:-2, 1:-1] + padded[2:, 1:-1] + padded[1:-1, :-2] + padded[1:-1, 2:]) / 4)
    out = []

    def sheet(number, points, across, along, shares):
        wide, tall = points.shape[:2]
        corner = (np.arange(tall - 1) + np.arange(wide - 1)[:, None] * tall).ravel()
        faces = np.concatenate([np.stack([corner, corner + tall, corner + 1], -1),
                                np.stack([corner + 1, corner + tall, corner + tall + 1], -1)])
        flat = points.reshape(-1, 3)
        normals = vertex_normals(flat, faces, np.arange(len(flat)))
        # The sheets look south or up, towards the player.
        if (normals @ [0, -1, 1]).mean() < 0:
            faces, normals = faces[:, ::-1], -normals
        out.append(dict(texture='dr_fall', lightmap='dr_fall_lm', positions=flat - place, normals=normals,
                        uv=np.stack([number * 16 + across / 4, along / 4], -1).reshape(-1, 2),
                        uv2=shares.reshape(-1, 2), indices=faces.ravel()))

    for number, ahead in enumerate((.10, .26, .50)):
        path = np.zeros((wide, tall, 3))
        for i in range(wide):
            # The first rows run level from the river above to the lip.
            z = np.concatenate([np.full(8, lip[i]), np.linspace(lip[i], FOOT - .25, tall - 8)])
            y = np.interp(-z, -heights, reach[i])
            d = np.clip((lip[i] - z) / (lip[i] - FOOT), 0, 1)
            bulge = np.sin(x[i] * 1.31 + number * 2.1) * .14 + np.sin(x[i] * 2.87 + number + z * .23) * .08
            z = z + .10 * np.clip(1 - d / .15, 0, 1)
            # The rim of the carved rock bulges forward.
            y = y - .32 * np.clip(1.6 - d / .10, 0, 1)
            y = y - ahead * np.clip(d * 6 + .7, 0, 1) - (bulge + .1) * np.clip(d * 4, 0, 1) - .35 * d ** 2
            y[:8] += np.linspace(.3, .0, 8)
            path[i] = np.column_stack([np.full(tall, x[i]), y, z])
        # Round the lip off.
        for _ in range(1):
            path[:, 1:-1, 1:] = (path[:, :-2, 1:] + 2 * path[:, 1:-1, 1:] + path[:, 2:, 1:]) / 4
        step = np.linalg.norm(np.diff(path, axis=1), axis=2)
        run = np.concatenate([np.zeros((wide, 1)), np.cumsum(step, 1)], 1)
        fallen = np.maximum(run - run[:, 7:8], 0) + np.minimum(run - run[:, 7:8], 0) * 1.5 + .75
        share = np.clip((lip[:, None] - path[..., 2]) / (lip - FOOT)[:, None], 0, 1)
        sheet(number, path, np.repeat((x - left)[:, None], tall, 1), fallen, np.stack([np.repeat(s[:, None], tall, 1), share], -1))
    # The foam spreads from the foot of the fall over the pool.
    s, d = np.meshgrid(np.linspace(0, 1, 61), np.linspace(0, 1, 17), indexing='ij')
    x = left - .5 + s * (right - left + 1)
    y = np.interp(x[:, 0], np.linspace(left, right, wide), reach[:, -1])[:, None] - .2 - d * 8.
    sheet(3, np.stack([x, y, np.full_like(x, FOOT)], -1), x - x.min(), d * 8., np.stack([s, d], -1))
    return out


GREAT = 'bendytree44'   # The big tree behind the ruins.
HEIGHTS = ('object04', 'object05', 'mesh03', 'mesh07')    # The lawns on top of the cliffs around the ruins.
HEART = np.array([437., 382.])  # The middle of the ruins.
CLEAR = 2.4         # How far above the ground every vine ends, in metres.
FLOORS = ('room05floor', 'room04floor')     # The ground where people walk.


def limb(rng, start, way, radius, length, out, sag=0., depth=0):
    """A dead, gnarled branch and its forks. Adds (path, radii) to `out`."""
    steps = max(int(length / .28), 4)
    path, radii, way = [np.array(start, 'f8')], [radius], unit(np.array(way, 'f8'))
    aim, bend = way, rng.normal(0, .3, 3)
    for step in range(1, steps + 1):
        # A gnarled branch turns sharply now and then, but keeps its aim.
        if rng.uniform() < .45:
            bend = rng.normal(0, .42, 3)
        way = unit(.45 * way + .55 * aim + bend + [0, 0, -sag * step / steps])
        path.append(path[-1] + way * length / steps)
        share = step / steps
        radii.append(radius * (1 - .80 * share) * rng.uniform(.90, 1.12))
        if depth < 3 and share > .18 and rng.uniform() < (.55, .45, .30)[depth]:
            side = unit(np.cross(way, rng.normal(0, 1, 3)))
            limb(rng, path[-1], aim * .8 + side * .8 + [0, 0, .20 - sag], radii[-1] * rng.uniform(.50, .72),
                 length * (1 - share * .55) * rng.uniform(.38, .62), out, sag, depth + 1)
    radii[-1] = .004
    out.append((np.array(path), np.maximum(radii, .004)))


def dead_tree(rng, foot, lean):
    """A dead tree on top of the cliffs, without leaves."""
    limbs, tall = [], rng.uniform(2.4, 4.2)
    base = np.array(foot, 'f8') - [0, 0, .5]
    turns, path = rng.normal(0, .13, (9, 3)), [base]
    for turn in turns:
        path.append(path[-1] + unit(np.array([*lean * .35, 1.]) + turn * [1.6, 1.6, 0]) * tall / 9)
    path = np.array(path)
    limbs.append((path, np.linspace(1, .52, 10) ** 1.3 * rng.uniform(.36, .52)))
    for angle in np.linspace(0, 2 * np.pi, 5, endpoint=False) + rng.uniform(0, 1):
        side = np.array([np.cos(angle), np.sin(angle), 0])
        # Roots at the foot, and arms at the top.
        limbs.append((np.array([path[2] + side * .05, path[1] + side * .38, base + side * .75 + [0, 0, .32], base + side * 1.25]), np.array([.15, .13, .08, .03])))
        limb(rng, path[rng.integers(6, 10)], side + [*lean * .5, rng.uniform(.45, 1.5)], rng.uniform(.13, .22), rng.uniform(3.0, 5.2), limbs, sag=.12)
    return limbs


def vine(rng, top, length, push=(0, 0)):
    """A thin strand that hangs down, and the places of its few leaves."""
    drop = np.linspace(0, 1, 7)
    sway = rng.normal(0, .05, (7, 2)).cumsum(0) * drop[:, None]
    path = np.column_stack([top[0] + sway[:, 0] + push[0] * np.sqrt(drop), top[1] + sway[:, 1] + push[1] * np.sqrt(drop), top[2] - drop * length])
    return path, path[rng.random(7) < .5]


def ground(floor, at):
    """The height of the ground under a place."""
    a, b, c = np.moveaxis(floor, 1, 0)
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    a, b, c, area = (part[np.abs(area) > 1e-6] for part in (a, b, c, area))
    s = ((at[0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (at[1] - a[:, 1])) / area
    t = ((b[:, 0] - a[:, 0]) * (at[1] - a[:, 1]) - (at[0] - a[:, 0]) * (b[:, 1] - a[:, 1])) / area
    z = a[:, 2] + s * (b[:, 2] - a[:, 2]) + t * (c[:, 2] - a[:, 2])
    # The ground runs on for a little way under the foot of the cliffs.
    return z[(s >= -.1) & (t >= -.1) & (s + t <= 1.1)].max(initial=62.)


def tangle(rng, trunk, turfs, floor, place):
    """Dead trees on the cliffs around the ruins, dead arms on the big tree,
    and vines. All of it is out of reach of people. Everything takes the light
    of the big tree's trunk. Gives a mesh and leaf clumps, as `trees` does."""
    crown = trunk['points'] + place
    limbs, vines, leaves = [], [], []
    ends = spread(rng, crown[crown[:, 2] > 67.6], 9)
    for end in ends:
        towards = unit(np.append(HEART - end[:2], 0) + rng.normal(0, 2.5, 3) * [1, 1, 0])
        limb(rng, end - towards * .1, towards + [0, 0, .15], rng.uniform(.13, .20), rng.uniform(5.5, 8.5), limbs, sag=.06)
    corners = np.concatenate([mesh['points'][mesh['faces']] for mesh in turfs])
    flat = unit(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]))
    middle = corners.mean(1)
    away = np.linalg.norm(middle[:, :2] - HEART, axis=1)
    spots = middle[(np.abs(flat[:, 2]) > .8) & (middle[:, 2] > 65.5) & (away > 10) & (away < 34)]
    for foot in spread(rng, spots, 13):
        limbs += dead_tree(rng, foot, unit(HEART - foot[:2]))
    # Vines on the branches that are high enough above the ground.
    for path, radii in list(limbs):
        for at, thick in zip(path[1:], radii[1:]):
            if thick < .07 and rng.uniform() < .07:
                room = at[2] - ground(floor, at) - CLEAR
                if room > .4:
                    vines.append(vine(rng, at, min(rng.uniform(.5, 2.4), room)))
    # Vines over the lip of the cliffs.
    names = weld(corners.reshape(-1, 3)).reshape(-1, 3)
    ends_ = np.sort(np.concatenate([names[:, [0, 1]], names[:, [1, 2]], names[:, [2, 0]]]), 1)
    sides = np.concatenate([corners[:, [0, 1]], corners[:, [1, 2]], corners[:, [2, 0]]])
    _, first, uses = np.unique(ends_, axis=0, return_index=True, return_counts=True)
    for a, b in sides[first[uses == 1]]:
        inward = HEART - (a + b)[:2] / 2
        if not 8 < np.linalg.norm(inward) < 28 or min(a[2], b[2]) < 64.6:
            continue
        for _ in range(rng.poisson(np.linalg.norm(b - a) * 1.1)):
            top = a + (b - a) * rng.uniform() + [0, 0, .05]
            push = unit(inward) * rng.uniform(.12, .40)
            room = top[2] - max(ground(floor, top), ground(floor, top[:2] + push)) - CLEAR
            if room > .3:
                vines.append(vine(rng, top, min(rng.uniform(.6, 2.6), room), push))
    light = trunk['uv2'][crown[:, 2].argmax()]
    parts = [tube(path, radii, 7 if radii[0] > .10 else 5) for path, radii in limbs]
    for path, spots in vines:
        parts.append(tube(path, np.linspace(.016, .005, len(path)), 3))
        leaves += [dict(foot=(at - place).round(3).tolist(), normal=[0., 0., -1.], size=round(float(rng.uniform(.13, .22)), 3), kind=LEAVES,
                        lightmap_uv=light.round(5).tolist()) for at in spots]
    starts = np.cumsum([0] + [len(part[0]) for part in parts])
    mesh = dict(positions=np.concatenate([part[0] for part in parts]) - place, normals=np.concatenate([part[1] for part in parts]),
                uv=np.concatenate([part[3] for part in parts]), uv2=np.tile(light, (starts[-1], 1)),
                indices=np.concatenate([part[2] + start for part, start in zip(parts, starts)]).ravel())
    print('dead limbs', len(limbs), 'vines', len(vines), 'triangles', len(mesh['indices']) // 3, flush=True)
    return mesh, leaves
