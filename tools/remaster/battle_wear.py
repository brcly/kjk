"""Local heat damage on existing painted metal, in the receiving surface's UVs."""
from math import ceil, sqrt

import numpy as np

# Preserve the die's texel pitch and block compression grid. Include bleed
# for anisotropic filtering around every triangle assigned to a tile.
DIE = 1536
TILE = 352
RADIUS = 103


def deck_patches(scene, hits):
    """Move complete triangles into a sparse atlas. Never overlay the walking face."""
    sheets = scene.groups['rs_passdeck']
    side = ceil(sqrt(len(hits)))
    if not sheets or side * TILE > DIE:
        raise ValueError('Check deck and impact count')
    patches = []

    def subset(p, n, uv, faces):
        used, indices = np.unique(faces, return_inverse=True)
        return p[used], n[used], uv[used], indices.reshape(-1, 3)

    for index, hit in enumerate(hits):
        # Find the original triangle and interpolate the unwrapped die coordinates.
        # This also works when the stamping runs across the passage instead of along it.
        point = np.asarray(hit, dtype=float)
        if point.shape != (2,) or not np.isfinite(point).all():
            raise ValueError('Expected a finite XY deck position')
        for j, (p, n, uv, faces) in enumerate(sheets):
            top = (n[faces, 2] > .99).all(axis=1)
            xy = p[faces, :2]
            nearby = top & ((xy.min(1) <= point) & (point <= xy.max(1))).all(1)
            for face in faces[nearby]:
                vertices = p[face, :2]
                weights = np.linalg.solve(np.column_stack((vertices, np.ones(3))).T, [*point, 1])
                if weights.min() >= -1e-6:
                    break
            else:
                continue

            center = np.rint(weights @ uv[face] * DIE / 4).astype(int) * 4
            delta = uv * DIE - center
            corners = delta[faces]
            keep = top & ((corners.min(1) < RADIUS) & (corners.max(1) > -RADIUS)).all(1)
            if np.max(np.abs(corners[keep])) > TILE/2 - 16:
                raise ValueError(f'Insufficient texture border at {hit}')
            tile = np.array([index % side, index // side]) * TILE + TILE//2
            atlas = (delta + tile) / (TILE * side)
            scene.groups['rs_pitted'].append(subset(p, n, atlas, faces[keep]))
            sheets[j] = subset(p, n, uv, faces[~keep])
            patches.append((center, tile))
            break
        else:
            raise ValueError(f'Deck hit {hit} missed the walking face or overlaps another hit')
    return patches


def mark(color, normal, response, dx, dy, seed, size, *, glancing=False):
    """An uneven spray of ash around a few pits with raised, stripped lips."""
    rng = np.random.default_rng(seed)
    x, y = dx / size, dy / size
    grain = rng.standard_normal(x.shape, dtype=np.float32)
    angle = np.arctan2(y, x)
    radius = np.hypot(x, y)
    # Feather the outer ash independently of the dark, pitted centre.
    # Keep a quiet margin to meet the untouched paint even at grazing angles.
    edge = np.clip((1-radius)*6, 0, 1)
    fan = np.zeros_like(radius)
    for count in (11, 49, 157):
        a = angle * (count / (2*np.pi)) + .61 * radius + .1*grain
        i = np.floor(a).astype(int)
        values = rng.random(count)
        fan += values[i % count] + (a-i) * (values[(i+1) % count] - values[i % count])
    plume = 1 + .42*np.cos(angle-rng.uniform(-np.pi, np.pi))
    soot = np.clip(1-radius, 0, 1)**1.16 * np.clip((fan-.86)*plume+.17*grain, 0, 1.45)
    pits = np.zeros_like(radius)
    rim = np.zeros_like(radius)
    for i in range(rng.integers(3, 6)):
        a = i * 2.4 + seed
        d = 0 if not i else rng.uniform(.154, .325)
        r = rng.uniform(.069, .108) if not i else rng.uniform(.042, .081)
        hole = np.hypot(x-d*np.cos(a), y-d*np.sin(a)) / r + .09*grain
        pits = np.maximum(pits, np.clip((1-hole)*4, 0, 1))
        rim = np.maximum(rim, np.clip(1-abs(hole-1.12)*3.2, 0, 1))
        soot += .47*np.clip(1-.34*hole, 0, 1)
    if glancing:
        # A grazing strike lifts a long, ragged strip of enamel. Let the
        # heat fan extend past the break, with small islands of primer.
        tear = y + .12*np.sin(6*x + seed) - .21*x
        ridge = np.hypot(1.53*x, 4.2*tear) + .16*grain + .12*np.sin(29*x)
        pits = np.maximum(pits, np.clip((.78-ridge)*4, 0, 1)*edge)
        rim = np.maximum(rim, np.clip(1-abs(ridge-.85)*3, 0, 1)*edge)
        soot += np.clip(1.24-1.25*np.hypot(x, 1.4*tear)+.21*grain, 0, 1.3)
    soot = np.clip(.64*soot, 0, .9)*edge
    for pixels, ash, metal, char in (
        (color, [30, 27, 26], [138, 118, 94], [17, 16, 17]),
        (response, [213, 12, 236, 255], [108, 189, 225, 255], [228, 12, 104, 255]),
    ):
        for mask, target in ((soot, ash), (rim*.61, metal), (pits, char)):
            pixels += mask[..., None] * (target - pixels)
    # Match the baked normal convention and preserve the underlying pressed seams.
    v, u = np.gradient(.07*grain*soot + .62*rim - 2.2*pits)
    normal[..., 0] -= 254*u
    normal[..., 1] -= 254*v
    length = np.linalg.norm(normal-128, axis=2, keepdims=True)
    normal[:] = 128 + (normal-128)*127 / np.maximum(127, length)


def hull_marks(name, color, normal, response):
    """The two die halves are separate pressings, each with its own burst."""
    dim = len(color)
    # The high sheet over the canister has a single spray. At the bend
    # the group beside the flutes has several larger, closely spaced burns.
    # Centre in image coordinates, radii in metres, glancing strike.
    if name == 'rs_strike':
        burns = [(.202, .748, .365, .206, True), (.326, .713, .27, .19, False),
                 (.755, .403, .37, .34, False)]
    else:
        burns = [(.114, .711, .218, .30, False), (.254, .733, .26, .36, False),
                 (.374, .696, .20, .23, False), (.762, .71, .427, .386, True),
                 (.705, .695, .245, .238, False)]
    for seed, (x, y, width, height, glancing) in enumerate(burns):
        u, v = round(dim*x), round(dim*y)
        w, h = ceil(dim*width/2.15), ceil(dim*height/3.)
        crop = np.s_[v-h:v+h, u-w:u+w]
        dy, dx = np.mgrid[-h:h, -w:w]
        mark(color[crop], normal[crop], response[crop], dx/w, dy/h, 741+seed, 1.,
             glancing=glancing)


def deck_maps(patches, materials):
    from finishes import finish

    base = {}
    name = 'rs_passdeck'
    finish(name, *materials[name][:3], lambda k, v: base.update({k[len(name):]: v}),
           cabin_finish=True)
    side = ceil(sqrt(len(patches))) * TILE
    # Pad unused cells with the intact die so distant mips retain the
    # correct mean colour and the normal map stays in the upper hemisphere.
    # Relief is downsampled before packing. Keep exactly the same normalized
    # UVs and bleed at half resolution, including across the wrap at V=1.
    atlas = {}
    for suffix, pixels in base.items():
        scale = 2 if suffix == '_h' else 1
        dim = DIE // scale
        if pixels.shape[:2] != (dim, dim):
            raise ValueError('Deck die resolution changed')
        span = side // scale
        atlas[suffix] = pixels[:span, :span].clip(0, 255).astype(np.uint8)
    axis = np.arange(TILE) - TILE//2
    y, x = np.mgrid[-RADIUS:RADIUS, -RADIUS:RADIUS]
    crop = slice(TILE//2-RADIUS, TILE//2+RADIUS)
    for (u, v), (a, b) in patches:
        seed = int((u % DIE)*DIE + v % DIE)
        tiles = {}
        for suffix, pixels in base.items():
            if suffix == '_h':
                half = axis[::2] // 2
                sample = np.ix_((half-v//2) % (DIE//2), (half+u//2) % (DIE//2))
                atlas[suffix][np.ix_(half+(side-b)//2, half+a//2)] = pixels[sample]
                continue
            # Image rows descend from V=1.
            tiles[suffix] = pixels[np.ix_((axis-v) % DIE, (axis+u) % DIE)].copy()
        mark(*(tiles[k][crop, crop] for k in ('', '_n', '_rm')), x, y, seed, 89 + seed % 14)
        for suffix, pixels in tiles.items():
            atlas[suffix][np.ix_(axis+side-b, axis+a)] = pixels.clip(0, 255)
    return {name: base, 'rs_pitted': atlas}
