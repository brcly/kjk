"""The silver tanks on the towers of the estates, and the freighter on the roof of the Sandral estate.

The tanks keep the outline of the original: a stem of pipes, a flare, a white body with a yellow band, and a cap.
The freighter keeps the shape of the original with round edges. Its hull gets a new picture with the same layout.
"""
import numpy as np

from paint import noise, tile
from vehicle import Kit

WHITE, YELLOW, DARK, BARE, HULL = 'dan_tank', 'dan_tank_y', 'dan_tank_d', 'dan_tank_m', 'dan_freighter'


def ramp(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def outline(points):
    """The rings of a tank from its foot to its top, as (height, radius)."""
    middle = (points.min(0) + points.max(0)) / 2
    far = np.linalg.norm(points[:, :2] - middle[:2], axis=1)
    out = []
    for z in np.unique(points[:, 2].round(2)):
        out.append((z, far[abs(points[:, 2] - z) < .011].max()))
    return middle, out


def tank_parts(points, seed):
    """One tank or one thin pole. The lengths are those of the original."""
    kit = Kit(None, BARE)
    middle, rings = outline(points)
    at = (middle[0], middle[1], 0)
    turned = lambda profile, paint, **more: kit.turned(profile, at, paint, axis=2, mirror=False, **more)
    if rings[-1][1] < .1:                                          # A thin pole with a round head.
        low, high = rings[0][0], rings[-1][0]
        turned([(.034, low), (.034, low + .05), (.018, low + .06), (.014, high - .10), (.05, high - .085), (.058, high - .05), (.05, high - .012), (.0, high)], BARE, sides=20, bevel=.004)
        return kit.parts
    (z0, _), (z1, stem), (z2, r2), (z3, r3), (z4, r4), (z5, r5) = rings
    rng = np.random.default_rng(seed)
    # The stem: a dark core, pipes round it and three clamps.
    turned([(stem * .66, z0 - .05), (stem * .66, z1 + .05)], DARK, sides=24, bevel=0)
    for k in range(9):
        a, thick = 2 * np.pi * k / 9 + rng.uniform(-.05, .05), stem * (.24 if k % 3 else .17)
        x, y = middle[0] + stem * .80 * np.cos(a), middle[1] + stem * .80 * np.sin(a)
        kit.pipe([(x, y, z0 - .04), (x, y, z0 * .5 + z1 * .5), (x, y, z1 + .04)], thick, BARE if k % 2 else DARK, 10, 0, mirror=False)
    for share in (.10, .52, .93):
        z = z0 + (z1 - z0) * share
        turned([(stem * .7, z - .035), (stem * 1.10, z - .035), (stem * 1.10, z + .035), (stem * .7, z + .035)], BARE, sides=36, bevel=.006)
    # The flare. Rings with grooves between them grow from the stem to the body.
    steps = max(4, int((z2 - z1) / .16) + 1)
    flare = [(stem * .7, z1 - .02)]
    for k in range(steps):
        a, b = k / steps, (k + 1) / steps
        ra, rb = (stem + (r2 - stem) * t for t in (a, b))
        za, zb = (z1 + (z2 - z1) * t for t in (a, b))
        gap = min(.018, (zb - za) * .22)
        flare += [(ra - .012, za), (ra + .004, za + gap * .2), (rb, zb - gap), (rb - .016, zb - gap * .8), (rb - .016, zb)]
    turned(flare, DARK, sides=48, bevel=.004)
    # The body. Joints divide it into plates, and the yellow band is a separate ring.
    r = lambda z: float(np.interp(z, [z2, z3, z4, z5], [r2, r3, r4, r5]))
    lift, tall = .010, z4 - z2
    band = (z2 + tall * .16, z2 + tall * (.30 if tall > 2.2 else .38))
    marks = [z2, band[0], band[1]]
    while marks[-1] < z4 - .01:
        rest = z4 - marks[-1]
        marks.append(marks[-1] + (rest if rest < .95 else max(.45, min(.85, rest * .4))))
    for a, b in zip(marks, marks[1:]):
        paint, more = (YELLOW, lift) if a == band[0] else (WHITE, 0)
        turned([(r(a) - .03, a + .004), (r(a) + more, a + .004), (r(b) + more, b - .004), (r(b) - .03, b - .004)], paint, sides=64, bevel=.007)
        turned([(r(b) - .014, b - .02), (r(b) - .014, b + .02)], DARK, sides=48, bevel=0)
    turned([(r2 - .04, z2 - .025), (r2 + .022, z2 - .025), (r2 + .022, z2 + .03), (r2 - .01, z2 + .03)], BARE, sides=64, bevel=.008)
    # The cap: a round shoulder, a ring and a valve.
    turned([(r4 - .02, z4), (r4 + .006, z4 + .01), (r4 * .97, z4 + (z5 - z4) * .5), (r5, z5 - .02), (r5 * .8, z5), (.10, z5 + .015), (.10, z5)], WHITE, sides=64, bevel=.02)
    turned([(.11, z5), (.11, z5 + .05), (.06, z5 + .06), (.06, z5 + .12), (0, z5 + .12)], BARE, sides=24, bevel=.006)
    # Two grey ducts run up the body, as the grey stripes in the original's picture. One has boxes.
    for side in (0, 1):
        a = seed * 1.7 + side * np.pi * .9
        z = np.linspace(z2 + tall * .06, z4 - tall * .06, 9)
        far = np.array([r(q) for q in z]) + .016
        line = np.stack([middle[0] + far * np.cos(a), middle[1] + far * np.sin(a), z], 1)
        kit.pipe(line, .026, BARE, 10, 0, mirror=False)
        way, over = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
        for q in (z[1], z[4], z[7]):
            c = middle * [1, 1, 0] + way * (r(q) + .012) + [0, 0, q]
            kit.block((-.030, -.055, -.05), (.030, .055, .05), DARK if q == z[4] else BARE, .008, mirror=False, place=lambda p, c=c: c + p[:, :1] * way + p[:, 1:2] * over + p[:, 2:] * [0, 0, 1.])
    # A yellow hatch on the upper part.
    a = seed * 1.7 + 1.5
    way, over = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
    q, half = z2 + tall * .72, min(.13, r(z4) * .30)
    c = middle * [1, 1, 0] + way * (r(q) - .012) + [0, 0, q]
    kit.block((-.02, -half, -.17), (.024, half, .17), YELLOW, .010, mirror=False, place=lambda p: c + (p[:, :1] - (1 - np.cos(p[:, 1:2] / r(q))) * r(q)) * way + p[:, 1:2] * over + p[:, 2:] * [0, 0, 1.])
    # Handles of a ladder.
    a = seed * 1.7 + 2.5
    way, over = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
    for q in np.arange(z2 + .2, z4 - .1, .28):
        c = middle * [1, 1, 0] + [0, 0, q]
        kit.pipe([c + way * (r(q) - .01) - over * .12, c + way * (r(q) + .06) - over * .12, c + way * (r(q) + .06) + over * .12, c + way * (r(q) - .01) + over * .12], .009, DARK, 6, 2, mirror=False)
    return kit.parts


def light_of(triangles, corners, uv2):
    """The places in the light of the original for new triangles. Each one takes them from the nearest triangle that faces the same way."""
    a, ab, ac = corners[:, 0], corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    normal = np.cross(ab, ac)
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    a, ab, ac, normal, uv2 = a[good], ab[good], ac[good], normal[good] / size[good, None], uv2[good]
    d00, d01, d11 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1)
    det = d00 * d11 - d01 * d01
    out = np.empty((len(triangles), 3, 2))

    def weights(p, k):
        w = p - a[k]
        x, y = (w * ab[k]).sum(-1), (w * ac[k]).sum(-1)
        s, t = (d11[k] * x - d01[k] * y) / det[k], (d00[k] * y - d01[k] * x) / det[k]
        s, t = np.clip(s, .02, .96), np.clip(t, .02, .96)
        more = np.maximum(s + t - .98, 0) / 2
        return s - more, t - more
    mine = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    mine /= np.maximum(np.linalg.norm(mine, axis=1), 1e-12)[:, None]
    every = np.arange(len(a))
    for first in range(0, len(triangles), 512):
        rows = slice(first, first + 512)
        middle = triangles[rows].mean(1)
        s, t = weights(middle[:, None], every[None])
        near = a[None] + s[..., None] * ab[None] + t[..., None] * ac[None]
        cost = np.linalg.norm(near - middle[:, None], axis=2) + .25 * (1 - mine[rows] @ normal.T)
        k = cost.argmin(1)
        s, t = weights(triangles[rows], k[:, None])
        out[rows] = uv2[k][:, None, 0] + s[..., None] * (uv2[k, 1] - uv2[k, 0])[:, None] + t[..., None] * (uv2[k, 2] - uv2[k, 0])[:, None]
    return out


def mesh_of(name, corners, normals, uv, uv2, mesh, light=True):
    data = np.concatenate([corners, normals, uv, uv2], 2).reshape(-1, 10)
    same, index = np.unique(np.round(data, 5), axis=0, return_inverse=True)
    return dict(name=f"{name}-{mesh['node']}", texture=name, template=mesh['number'], lightmap=mesh['light'], points=same[:, :3], normals=same[:, 3:6] / np.maximum(np.linalg.norm(same[:, 3:6], axis=1), 1e-9)[:, None],
                uv=same[:, 6:8], uv2=same[:, 8:], faces=index.reshape(-1, 3))


def tanks(meshes, tiles):
    """New meshes for each room, from the original tanks in `meshes`."""
    out = {}
    for number, mesh in enumerate(meshes):
        c = mesh['corners']
        parts = tank_parts(c[..., :3].reshape(-1, 3), number)
        for paint in sorted({p['texture'] for p in parts}):
            same = [p for p in parts if p['texture'] == paint]
            corners, normals, uv = (np.concatenate([p[k][p['faces']] for p in same]) for k in ('points', 'normals', 'uv'))
            uv2 = light_of(corners, c[..., :3], c[..., 5:])
            out.setdefault(mesh['room'], []).append(mesh_of(paint, corners - mesh['offset'], normals, uv / tiles[paint], uv2, mesh))
    return out


def enamel(folder, name, colour, seed, side=2048, metres=2.0, wear=1.0):
    """Old enamel on steel. Rain has drawn streaks along it (U runs along a tank), and it chips down to the metal."""
    large, middle, small, fine = noise(side, 3, seed), noise(side, 14, seed + 1), noise(side, 70, seed + 2), noise(side, 420, seed + 3)
    run = noise(side, 90, seed + 4, 14)                                 # Long along one side of the picture.
    chip = ramp(.83, .87, middle * .45 + small * .45 + fine * .18 + .03 * wear)
    rim = np.clip(ramp(.79, .86, middle * .45 + small * .45 + fine * .18 + .03 * wear) - chip, 0, 1)
    dirt = np.clip((run - .52) * 1.8, 0, 1) * (.35 + .65 * large)
    c = np.array(colour) * (1 + .10 * (large - .5) + .10 * (middle - .5) + .06 * (fine - .5))[..., None]
    c = c * (1 - .42 * dirt)[..., None] + np.array([.16, .125, .085]) * (.42 * dirt)[..., None]
    c = c * (1 - .35 * rim)[..., None] + np.array([.55, .50, .42]) * (.35 * rim)[..., None]
    rust = np.array([.33, .29, .25]) * (.7 + .6 * fine)[..., None]
    c = c * (1 - chip)[..., None] + rust * chip[..., None]
    tile(folder, name, (metres, metres), np.clip(c, 0, 1), .0006 * middle + .00010 * fine - .0007 * chip, np.clip(.42 + .16 * (large - .5) + .25 * dirt + .30 * chip, .2, 1), metal=.45 * chip, cavity=1 - .3 * dirt)


def steel(folder, name, base, seed, side=1024, metres=1.0):
    large, middle, fine, brushed = noise(side, 3, seed), noise(side, 18, seed + 1), noise(side, 300, seed + 2), noise(side, 220, seed + 3, 12)
    oil = np.clip((middle + large - 1.0) * 3, 0, 1)
    c = np.array(base) * (1 + .4 * (middle - .5) + .25 * (brushed - .5) + .14 * (fine - .5) - .4 * oil)[..., None]
    tile(folder, name, (metres, metres), np.clip(c, 0, 1), .0003 * middle + .00008 * brushed, np.clip(.46 + .25 * (large - .5) + .2 * oil, .2, 1), metal=.80 - .3 * oil)


def paint_all(folder):
    enamel(folder, WHITE, (.66, .67, .66), 2100)
    enamel(folder, YELLOW, (.62, .40, .13), 2110, wear=1.4)
    steel(folder, DARK, (.13, .135, .14), 2120)
    steel(folder, BARE, (.42, .42, .41), 2130)
    freighter_paint(folder)


# The freighter's picture. Places are in units of the original's 512 texels, from the left and from the top.
PLAIN = [('dark', 0, 122, 52, 312), ('black', 0, 0, 43, 58), ('black', 484, 0, 512, 103), ('black', 475, 103, 512, 152), ('black', 465, 272, 477, 391), ('dark', 74, 3, 99, 72), ('grey', 43, 0, 74, 78), ('dark', 184, 42, 273, 115), ('dark', 273, 76, 332, 116), ('dark', 198, 126, 231, 160),
         ('grey', 105, 168, 160, 254), ('grey', 0, 364, 104, 512), ('grey', 334, 128, 370, 168), ('dark', 332, 229, 361, 258), ('dark', 385, 325, 422, 350), ('dark', 229, 387, 256, 422),
         ('grey', 300, 392, 474, 441), ('grey', 477, 340, 512, 386), ('glass', 320, 352, 423, 389), ('dark', 182, 346, 226, 432), ('dark', 240, 446, 456, 490), ('grey', 478, 259, 512, 341), ('dark', 55, 289, 74, 330)]
YELLOWS = [[(238, 38), (252, 0), (279, 0), (279, 75), (246, 68)], [(366, 0), (443, 0), (443, 46), (390, 36), (373, 57), (364, 128), (332, 128), (336, 75), (343, 52), (366, 28)],
           [(231, 153), (336, 153), (336, 162), (231, 162)], [(104, 332), (107, 332), (172, 484), (110, 484), (104, 430)], [(58, 351), (104, 351), (104, 361), (58, 361)], [(296, 415), (452, 415), (452, 427), (296, 427)],
           [(17, 58), (25, 58), (25, 101), (0, 101), (0, 91), (17, 91)], [(107, 484), (115, 484), (115, 512), (107, 512)]]
STRIPES = [[(103, 0), (117, 0), (203, 166), (209, 210), (189, 214), (184, 168), (118, 38), (103, 38)], [(105, 256), (123, 256), (212, 430), (219, 473), (197, 479), (190, 428), (124, 288), (105, 288)]]
PIPES = [(279, 0, 364, 51), (450, 13, 468, 108), (286, 56, 318, 71), (424, 113, 469, 165), (434, 80, 447, 108), (236, 427, 452, 440), (174, 490, 455, 512), (253, 200, 298, 219), (116, 485, 171, 512)]
LINES = [(53, 167, 203, 167), (204, 117, 332, 117), (225, 163, 335, 163), (247, 169, 247, 300), (105, 168, 104, 254), (166, 306, 292, 306), (175, 318, 175, 343), (229, 306, 229, 380), (292, 308, 292, 340), (229, 349, 318, 349),
         (102, 428, 213, 428), (419, 168, 419, 292), (340, 168, 419, 168), (360, 223, 419, 223), (0, 442, 61, 442), (373, 86, 424, 86), (364, 128, 370, 168), (276, 118, 276, 163), (249, 118, 249, 163), (303, 118, 303, 163),
         (318, 118, 318, 163), (279, 374, 279, 422), (279, 398, 300, 398), (474, 385, 512, 385), (472, 445, 512, 445), (478, 259, 512, 259), (502, 259, 502, 341), (240, 446, 455, 446), (240, 488, 455, 488), (322, 446, 322, 488)]


def freighter_paint(folder, side=4096):
    """The hull of the freighter: pale plates, yellow marks, grey stripes, and open parts with pipes."""
    from PIL import Image, ImageDraw
    k = side / 512
    rng = np.random.default_rng(2140)
    large, middle, small, fine = noise(side, 5, 2141), noise(side, 30, 2142), noise(side, 160, 2143), noise(side, 900, 2144)
    run, cross = noise(side, 200, 2145, 14), noise(side, 200, 2146, 14).T
    kind = Image.new('L', (side, side), 0)
    draw = ImageDraw.Draw(kind)
    number = dict(white=0, grey=1, dark=2, glass=3, yellow=4, stripe=5, pipes=6, black=7)
    for what, a, b, c, d in PLAIN:
        draw.rectangle([a * k, b * k, c * k, d * k], fill=number[what])
    for shapes, what in ((STRIPES, 'stripe'), (YELLOWS, 'yellow')):
        for shape in shapes:
            draw.polygon([(x * k, y * k) for x, y in shape], fill=number[what])
    for a, b, c, d in PIPES:
        draw.rectangle([a * k, b * k, c * k, d * k], fill=number['pipes'])
    kind = np.asarray(kind)
    # Plates of many sizes. Each one has its own tone and stands a little higher or lower.
    tone, step = np.zeros((side, side), 'f4'), np.zeros((side, side), 'f4')
    joint = Image.new('L', (side, side), 0)
    j = ImageDraw.Draw(joint)

    def split(a, b, c, d, level):
        wide, high = c - a, d - b
        if level and max(wide, high) > 150 and (max(wide, high) > 760 or rng.random() < .80):
            share = rng.choice([.33, .5, .5, .62, .72])
            if wide * rng.uniform(.7, 1.4) > high:
                m = int(a + wide * share)
                split(a, b, m, d, level - 1)
                split(m, b, c, d, level - 1)
            else:
                m = int(b + high * share)
                split(a, b, c, m, level - 1)
                split(a, m, c, d, level - 1)
            return
        tone[b:d, a:c] = rng.normal(0, 1)
        step[b:d, a:c] = rng.choice([0, 0, 0, 1, -1])
        j.line([(a, d), (a, b), (c, b)], fill=int(rng.choice([45, 70, 100, 170])), width=3)
        if min(wide, high) > 90 and rng.random() < .30:                # A row of rivets, a small hatch or a vent.
            if rng.random() < .5:
                for x in range(a + 16, c - 10, 22):
                    for y in (b + 14, d - 14):
                        j.ellipse([x - 3, y - 3, x + 3, y + 3], fill=110)
            else:
                x, y = rng.uniform(a + 20, c - 60), rng.uniform(b + 20, d - 50)
                w, h = rng.uniform(26, 48), rng.uniform(18, 40)
                for q in np.arange(y, y + h, 9):
                    j.rectangle([x, q, x + w, q + 3], fill=210)
    split(0, 0, side, side, 16)
    for a, b, c, d in LINES:
        j.line([a * k, b * k, c * k, d * k], fill=255, width=9)
    x, y = 328 * k, 205 * k                                            # The round hatch with eight parts.
    for r in (22, 6):
        j.ellipse([x - r * k, y - r * k, x + r * k, y + r * k], outline=255, width=9)
    for a in np.arange(8) * np.pi / 4:
        j.line([x + 6 * k * np.cos(a), y + 6 * k * np.sin(a), x + 22 * k * np.cos(a), y + 22 * k * np.sin(a)], fill=255, width=7)
    joint = np.asarray(joint, 'f4') / 255
    is_ = {name: kind == n for name, n in number.items()}
    edge = np.zeros((side, side), bool)
    edge[1:] |= kind[1:] != kind[:-1]
    edge[:, 1:] |= kind[:, 1:] != kind[:, :-1]
    near = lambda x, times: np.asarray(Image.fromarray((x * 255).astype('u1')).resize((side // times,) * 2, Image.BOX).resize((side,) * 2, Image.BICUBIC), 'f4') / 255
    corner = np.clip(near(np.maximum(joint > .5, edge), 8) * 2.2, 0, 1)
    colours = dict(white=(.60, .595, .565), grey=(.33, .33, .32), dark=(.150, .152, .150), glass=(.030, .042, .055), yellow=(.63, .40, .115), stripe=(.44, .46, .43), pipes=(.16, .145, .13), black=(.022, .022, .024))
    colour = np.zeros((side, side, 3), 'f4')
    for name, c in colours.items():
        colour[is_[name]] = c
    painted = is_['white'] | is_['yellow'] | is_['stripe'] | is_['grey']
    chip = ramp(.76, .80, middle * .42 + small * .42 + fine * .14 + .16 * corner) * painted
    rim = np.clip(ramp(.71, .78, middle * .42 + small * .42 + fine * .14 + .16 * corner) * painted - chip, 0, 1)
    dirt = np.clip((run - .55) * 1.6 + (cross - .62) * 1.2 + .5 * corner * middle, 0, 1) * ~is_['glass']
    burnt = np.clip((large - .62) * 3, 0, .5) * painted
    colour *= (1 + .10 * tone * painted + .20 * (middle - .5) + .10 * (small - .5) + .10 * (fine - .5))[..., None]
    colour = colour * (1 - .55 * dirt - .4 * burnt)[..., None] + np.array([.125, .095, .065]) * (.55 * dirt + .2 * burnt)[..., None]
    colour = colour * (1 - .5 * rim)[..., None] + np.array([.56, .52, .45]) * (.5 * rim)[..., None]
    rusty = np.clip((small + large - .95) * 4, 0, 1)[..., None]
    colour = colour * (1 - chip)[..., None] + (np.array([.33, .32, .31]) * (1 - rusty) + np.array([.27, .15, .085]) * rusty) * chip[..., None]
    height = .0016 * step * painted + .0010 * middle - .0012 * chip + .00015 * fine
    # Pipes lie along the longer side of each open part.
    metal, rough = .55 * chip, .44 + .18 * (large - .5) + .25 * dirt + .12 * (middle - .5) + .15 * chip
    for a, b, c, d in PIPES:
        rows, columns = slice(int(b * k), int(d * k)), slice(int(a * k), int(c * k))
        shape = colour[rows, columns].shape[:2]
        along_x = shape[1] > shape[0]
        n, m = (shape[0], shape[1]) if along_x else (shape[1], shape[0])
        at, high, shade = 0, np.zeros((n, m)), np.zeros((n, m))
        while at < n:
            w = int(rng.uniform(9, 30))
            q = (np.arange(min(w, n - at)) + .5) / w * 2 - 1
            on = np.ones(m)
            for _ in range(3):
                s = rng.integers(0, m)
                on[s:s + int(rng.uniform(.03, .15) * m)] = 0
            high[at:at + w] = np.sqrt(np.clip(1 - q ** 2, 0, 1))[:, None] * w * on
            shade[at:at + w] = rng.uniform(.6, 2.2) * (.25 + .75 * np.sqrt(np.clip(1 - q ** 2, 0, 1)))[:, None] * (.25 + .75 * on)
            for _ in range(max(1, m // 260)):
                s = rng.integers(0, m)
                high[at:at + w, s:s + 10] += 5
            at += w + int(rng.integers(0, 5))
        if not along_x:
            high, shade = high.T, shade.T
        colour[rows, columns] *= shade[..., None]
        height[rows, columns] += high * .00016
        metal[rows, columns], rough[rows, columns] = .7, .48 + .2 * dirt[rows, columns]
    joint = joint * ~is_['glass'] * ~is_['pipes']
    colour *= (1 - .72 * joint * ~is_['black'])[..., None]
    height -= .0035 * joint
    rough = np.where(is_['glass'], .10 + .3 * np.clip(run - .5, 0, 1), rough)
    metal = np.where(is_['dark'], .55, metal)
    flip = lambda x: x[::-1]                                            # The first row lies at V = 0.
    tile(folder, HULL, (14, 14), np.clip(flip(colour), 0, 1), flip(height), np.clip(flip(rough), .06, 1), metal=flip(metal), cavity=1 - .6 * flip(joint) - .25 * flip(dirt))
