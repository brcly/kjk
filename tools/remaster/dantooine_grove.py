"""The ruins, the reeds and the red haze of the Grove (`danm14ac`).

Juhani calls the Grove the place of their dark power. A red haze hangs over
the ruins where they stand, and the sky and the sunlight turn red with it.
The haze lasts only while Juhani is there.
"""
import numpy as np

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
