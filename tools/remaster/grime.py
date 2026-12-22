"""Bake a room's grime map, the top-down companion of its lightmaps.

The engine reads it as `material_maps::Grime` and draws it in
`odyssey_grime.wesl`. Each texel covers one square of the floor plan:

- Red is how much dust lies on the floor. A thin film covers the whole
  floor, drifts gather along the walls and thickest in the corners, and the
  routes people walk are worn through it.
- Green is how dirty the foot of a wall standing there is. The feet of the
  walls are found from the room's own geometry.
- Blue is how strongly dirt runs down a wall from a ledge above it, and
  alpha is the height of that ledge, 4 metres above the floor at 255.

The TXI beside the map gives its frame in module metres and the colours of
the dust and of the grime.
"""

import numpy as np
from PIL import Image

LEDGE_SCALE = 4.0
# The height above the floor where a wall's foot is found.
FOOT_CUT = .03


def segment_distance(points, a, b):
    """The distance from each of `points` to the segment from `a` to `b`."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    t = np.clip(((points - a) @ d) / max(d @ d, 1e-12), 0, 1)
    return np.linalg.norm(points - (a + t[..., None]*d), axis=-1)


def blur(field, sigma):
    """A separable Gaussian blur, `sigma` in texels, with the edges clamped."""
    radius = max(1, int(np.ceil(3*sigma)))
    x = np.arange(-radius, radius+1)
    kernel = np.exp(-.5*(x/sigma)**2)
    kernel /= kernel.sum()
    for axis in (0, 1):
        padded = np.pad(field, [(radius, radius) if a == axis else (0, 0) for a in (0, 1)],
                        mode='edge')
        size = field.shape[axis]
        field = sum(w*np.take(padded, range(i, i+size), axis=axis)
                    for i, w in enumerate(kernel))
    return field


def value_noise(shape, cell, seed):
    """Smooth noise from 0 to 1 with features `cell` texels across."""
    rng = np.random.default_rng(seed)
    h, w = shape
    grid = rng.random((int(h/cell)+3, int(w/cell)+3))
    y, x = np.mgrid[:h, :w] / cell
    i, j = y.astype(int), x.astype(int)
    fy, fx = y-i, x-j
    fy, fx = fy*fy*(3-2*fy), fx*fx*(3-2*fx)
    top = grid[i, j]*(1-fx) + grid[i, j+1]*fx
    bottom = grid[i+1, j]*(1-fx) + grid[i+1, j+1]*fx
    return top*(1-fy) + bottom*fy


def wall_feet(groups, floor, emissive):
    """The segments where vertical faces meet the floor, FOOT_CUT above it."""
    cut = floor + FOOT_CUT
    segments = []
    for name, chunks in groups.items():
        if name in emissive:
            continue
        for p, _, _, faces in chunks:
            tri = p[faces]
            normal = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
            length = np.linalg.norm(normal, axis=1)
            keep = (length > 1e-9) & (np.abs(normal[:, 2]) < .35*np.maximum(length, 1e-9))
            z = tri[..., 2]
            keep &= (z.min(1) <= cut) & (z.max(1) > cut)
            for t in tri[keep]:
                ends = []
                for a, b in ((0, 1), (1, 2), (2, 0)):
                    za, zb = t[a, 2], t[b, 2]
                    if (za - cut)*(zb - cut) < 0:
                        s = (cut - za)/(zb - za)
                        ends.append(t[a, :2] + s*(t[b, :2] - t[a, :2]))
                if len(ends) == 2:
                    segments.append(ends)
    return np.asarray(segments).reshape(-1, 2, 2)


def splat(segments, low, rate, shape):
    """A mask of the texels the segments pass through."""
    mask = np.zeros(shape)
    if not len(segments):
        return mask
    a, b = segments[:, 0], segments[:, 1]
    counts = np.ceil(np.linalg.norm(b-a, axis=1)*rate*2).astype(int) + 1
    s = np.concatenate([np.linspace(0, 1, c) for c in counts])
    owner = np.repeat(np.arange(len(segments)), counts)
    points = a[owner] + s[:, None]*(b-a)[owner]
    ij = np.floor((points - low)*rate).astype(int)
    inside = (ij >= 0).all(1) & (ij[:, 0] < shape[1]) & (ij[:, 1] < shape[0])
    mask[ij[inside, 1], ij[inside, 0]] = 1
    return mask


def settings(config):
    """The grime settings a room job keeps as flat lists of numbers."""
    x0, y0, x1, y1, rate, floor = config['grime_frame']
    film, drift, strength, *colours = config['grime_look']
    if len(colours) != 6 or not all(0 <= c <= 1 for c in colours):
        raise ValueError('Expected the grime look as film, drift, strength and two colours')
    return dict(low=[x0, y0], high=[x1, y1], rate=rate, floor=floor, film=film, drift=drift,
                strength=strength, dust=colours[:3], soot=colours[3:],
                paths=config.get('grime_paths', []), ledges=config.get('grime_ledges', []))


def bake(folder, groups, emissive, config, room_position, names):
    """Write `<name>_dirt.tga` and `.txi` for each lightmap in `names`."""
    low = np.asarray(config['low'], float)
    high = np.asarray(config['high'], float)
    rate = float(config['rate'])
    floor = float(config['floor'])
    shape = tuple(np.round((high - low)*rate).astype(int)[::-1])
    if (not np.all(high - low > .5) or not 4 <= rate <= 64
            or min(shape) < 4 or max(shape) > 2048):
        raise ValueError('Check the grime frame and its texels per metre')
    y, x = np.mgrid[:shape[0], :shape[1]]
    plan = low + (np.stack((x, y), axis=-1) + .5)/rate

    feet = splat(wall_feet(groups, floor, emissive), low, rate, shape)
    if feet.sum() < rate:
        raise ValueError('Found no walls standing on the grime frame\'s floor')
    # A straight line of the mask blurs to this peak.
    narrow_sigma = .04*rate
    narrow = blur(feet, narrow_sigma) * np.sqrt(2*np.pi)*narrow_sigma
    wide_sigma = config.get('drift', .22)*rate
    drift = blur(feet, wide_sigma) * np.sqrt(2*np.pi)*wide_sigma
    patches = value_noise(shape, .45*rate, 11)
    green = np.clip(narrow*1.2, 0, 1) * (.7 + .3*value_noise(shape, .6*rate, 12))

    # The film covers the floor. The drifts reach about twice their width
    # from a wall, and a corner, where two walls add up, gathers the most.
    film = config.get('film', .35)
    red = film*(.75 + .5*patches) + .55*np.clip(drift, 0, 1.6)
    wear = np.zeros(shape)
    for path in config.get('paths', []):
        *points, width, amount = path
        points = np.asarray(points, float).reshape(-1, 2)
        if len(points) == 1:
            d = np.linalg.norm(plan - points[0], axis=-1)
        else:
            d = np.min([segment_distance(plan, a, b) for a, b in zip(points, points[1:])], axis=0)
        # The middle 40% of the width is worn evenly, then the wear eases out.
        w = np.clip((1 - d/(width/2))/.6, 0, 1)
        wear = np.maximum(wear, amount * w*w*(3 - 2*w))
    # Feet scuff the middle of a path bare. Its edges keep some dust.
    wear = blur(wear, .08*rate) * (.85 + .3*value_noise(shape, .25*rate, 13))
    red = np.clip(red*(1 - np.clip(wear, 0, .95)), 0, 1)

    blue = np.zeros(shape)
    alpha = np.zeros(shape)
    for x0, y0, x1, y1, half, height, amount in config.get('ledges', []):
        if not 0 < height < LEDGE_SCALE or not 0 < amount <= 1 or half <= 0:
            raise ValueError('Check the grime ledges\' heights, widths and strengths')
        d = segment_distance(plan, (x0, y0), (x1, y1))
        near = d < half
        blue[near] = np.maximum(blue[near], amount)
        alpha[near] = height/LEDGE_SCALE

    rgba = np.stack((red, green, blue, alpha), axis=-1)
    pixels = np.rint(255*np.clip(rgba, 0, 1)).astype('uint8')
    world_low = low + room_position[:2]
    world_high = low + np.asarray(shape[::-1])/rate + room_position[:2]
    dust, soot = config['dust'], config['soot']
    settings = ''.join(f'grime_{k} {v:.5f}\n' for k, v in [
        ('min_x', world_low[0]), ('min_y', world_low[1]),
        ('max_x', world_high[0]), ('max_y', world_high[1]),
        ('floor', floor + room_position[2]),
        *zip(('dust_r', 'dust_g', 'dust_b'), dust),
        *zip(('soot_r', 'soot_g', 'soot_b'), soot),
        ('strength', config.get('strength', .6))])
    for name in names:
        # KJK uploads TGA rows bottom first.
        Image.fromarray(pixels[::-1], 'RGBA').save(folder/f'{name}_dirt.tga')
        (folder/f'{name}_dirt.txi').write_text(settings, encoding='ascii')
    return pixels
