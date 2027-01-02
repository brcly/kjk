"""The doors and the chests of the Sandral estate.

    estate_doors.py paint <folder that holds est_wood and est_concrete>
    estate_doors.py models <folder of the exported original models> <mod folder>

Each door keeps its size, its sliding parts and the places of its slats, its oval ring and its lock. The sheets follow the layout of the original's
pictures, which are 512 pixels wide. They are drawn new with 4096 pixels, and the depth of each line is real in the height map.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import building  # noqa: E402
import room_file  # noqa: E402
from paint import noise, read, tga, tile  # noqa: E402

SIDE = 4096


class Sheet:
    """A sheet with its height in metres. All places are shares of its side, with Y from the top."""

    def __init__(self, folder, metres, side=SIDE):
        self.side, self.metres, self.folder = side, metres, folder
        self.high = np.zeros((side, side), 'f4')
        self.colour = np.zeros((side, side, 3), 'f4')
        self.rough = np.full((side, side), .6, 'f4')
        self.metal = np.zeros((side, side), 'f4')
        self.dark = np.ones((side, side), 'f4')

    def mask(self, *shapes, soft=1.5, lines=(), wide=.005):
        """1 inside the polygons and on the lines. The edges are `soft` pixels wide."""
        picture = Image.new('L', (self.side, self.side))
        d = ImageDraw.Draw(picture)
        for shape in shapes:
            d.polygon([(x * self.side, y * self.side) for x, y in shape], 255)
        for line in lines:
            d.line([(x * self.side, y * self.side) for x, y in line], 255, max(1, int(wide * self.side)))
        return np.asarray(picture.filter(ImageFilter.GaussianBlur(soft)), 'f4') / 255

    def material(self, name, where, strength=1.0, turn=False):
        """Lays a picture of the walls on the sheet, at its true size."""
        size = {'est_wood': 2.4, 'est_concrete': 4.0, 'est_metal': 2.0}[name]
        at = (np.arange(self.side) + .5) / self.side * self.metres / size
        c, r = (read(f'{self.folder}/{name}{x}.tga')[..., :3].astype('f4') for x in ('', '_rm'))
        k = (at * len(c)).astype(int) % len(c)
        rows = np.ix_(k, k)
        c, r = (x.transpose(1, 0, 2)[rows] if turn else x[rows] for x in (c, r))
        w = where[..., None]
        self.colour = self.colour * (1 - w) + c * strength * w
        self.rough = self.rough * (1 - where) + r[..., 0] * where
        self.metal = self.metal * (1 - where) + r[..., 1] * where

    def level(self, where, height):
        self.high = self.high * (1 - where) + height * where

    def shade(self, where, amount):
        self.colour *= (1 - amount * where)[..., None]
        self.dark *= 1 - amount * where

    def save(self, name, depth):
        """The sheet has its first row at the top, and the pictures of the remaster begin at the foot."""
        up = lambda x: x[::-1]
        tile(self.folder, name, (self.metres, self.metres), up(np.clip(self.colour, 0, 1)), up(self.high), up(self.rough), up(self.metal), cavity=up(self.dark), depth=depth)


def box(a, b, c, d):
    return [(a, b), (c, b), (c, d), (a, d)]


def lights(s, places, r, colour):
    for x, y in places:
        k = np.arange(s.side)
        a, b = (max(0, int((v - 4 * r) * s.side)) for v in (x, y))
        e, f = (min(s.side, int((v + 4 * r) * s.side)) for v in (x, y))
        d = np.hypot((k[a:e] / s.side - x)[None], (k[b:f] / s.side - y)[:, None]) / r
        glow = np.clip((1.15 - d) / .3, 0, 1) + .35 * np.exp(-(d / 1.9) ** 2)
        s.colour[b:f, a:e] += glow[..., None] * np.array(colour)


def round_door(folder):
    """The door with the oval ring. The left part has ribs for the edges, the middle part a side panel and the right part half of the door."""
    s, one = Sheet(folder, 2.92), np.ones((SIDE, SIDE), 'f4')
    at = lambda points: [(.41 + x / 2000, y / 2000) for x, y in points]
    s.material('est_wood', one)
    U = ((np.arange(SIDE) + .5) / SIDE)[None]
    # The ribs.
    ribs = s.mask(box(0, 0, .421, 1), soft=.6)
    s.material('est_concrete', ribs, .82)
    s.level(ribs, (.006 * np.clip(np.cos(U * 2 * np.pi * 38) * 2.2, -1, 1) - .006).astype('f4') * np.ones((SIDE, 1), 'f4'))
    # The concrete blocks above and below the side panels.
    for top, foot, zero in ((0, 431, 0), (1655, 2000, 1605)):
        s.material('est_concrete', s.mask(at(box(23, top, 600, foot)), soft=.8), .86)
        y = lambda *v: [(a, b + zero) for a, b in v]
        line = s.mask(soft=1.2, lines=[at(y((78, 50), (538, 50))), at(y((95, 376), (300, 376))), at(y((330, 376), (515, 376)))], wide=.0025)
        s.level(line, -.004), s.shade(line, .30)
        s.level(s.mask(at(y((95, 62), (515, 62), (515, 215), (450, 215), (450, 125), (165, 125), (165, 215), (95, 215)))), .009)
        s.level(s.mask(at(y((262, 190), (342, 190), (342, 254), (262, 254)))), .011)
    seams = s.mask(soft=1.5, lines=[at([(20, 436), (600, 436)]), at([(20, 517), (600, 517)]), at([(20, 1579), (600, 1579)]), at([(20, 1657), (600, 1657)])], wide=.004)
    s.shade(seams, .55)
    # The side panel. Its boards stand in a frame.
    for a, b in ((540, 597), (1500, 1554)):
        s.level(s.mask(at(box(80, a, 539, b)), soft=5), -.010)
    s.material('est_wood', s.mask(at(box(84, 630, 541, 1468)), soft=1), .90)
    gaps = s.mask(*[at(box(x - 9, 655, x + 9, 1446)) for x in (162, 240, 316, 392, 469)], soft=2.2)
    s.level(gaps, -.024), s.shade(gaps, .86)
    # The door itself.
    upper = [(1003, 45), (945, 112), (862, 235), (783, 425), (740, 590), (705, 730), (685, 870), (670, 1000), (662, 1150), (660, 1300), (660, 1395)]
    inner = [(1118, 45), (1118, 445), (1060, 475), (1000, 525), (935, 645), (900, 720), (870, 860), (855, 920), (845, 1050), (835, 1200), (830, 1395)]
    lower, low_in = [(665, 1487), (672, 1600), (690, 1750), (712, 1890), (730, 1950)], [(850, 1487), (862, 1560), (880, 1650), (905, 1740), (940, 1830), (985, 1910), (1020, 1950)]
    fields = [at(smooth(upper) + smooth(inner[1:])[::-1] + [inner[0]]), at(smooth(lower) + smooth(low_in)[::-1])]
    sunk = s.mask(*fields, soft=3)
    s.level(sunk, -.010)
    s.material('est_wood', s.mask(*fields, soft=1), .90)
    gaps = s.mask(*[at(box(x - 9, 30, x + 9, 1960)) for x in (707, 785, 862, 938, 1012, 1090)], soft=2.2) * np.clip(s.mask(*fields, soft=5) * 2 - 1, 0, 1)
    s.level(gaps, -.032), s.shade(gaps, .86)
    plate = s.mask(at(box(1006, 1306, 1180, 1564)), soft=3)
    s.level(plate, .008)
    s.shade(s.mask(at(box(1120, 528, 1125, 1940)), soft=3), .35)
    # The lock. Its picture lies in the corner of the sheet.
    pad = s.mask(box(0, 0, .092, .152), soft=.6)
    s.colour = s.colour * (1 - pad[..., None]) + pad[..., None] * np.array([.012, .016, .022])
    s.level(pad, 0.)
    s.rough, s.metal = s.rough * (1 - pad) + .25 * pad, s.metal * (1 - pad)
    lights(s, [(x, y) for y in (.0226, .0548, .111) for x in (.0235, .0525)], .0085, (.38, .72, 1.0))
    s.save('est_door', .05)


def smooth(points, n=12):
    """A soft curve through the points."""
    p = np.array(points, float)
    p = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return [tuple(x) for x in np.concatenate(out + [p[-2:-1]])]


def front_door(folder):
    """The door to the grounds, with two fields of boards, a slanting band and steel bars."""
    s, one = Sheet(folder, 2.55), np.ones((SIDE, SIDE), 'f4')
    at = lambda points: [(x / 620, y / 620) for x, y in points]
    s.material('est_wood', one)
    s.material('est_wood', s.mask(at([(424, -2), (502, -2), (330, 354), (330, 478), (500, 622), (425, 622), (255, 480), (199, 480), (199, 355), (254, 355)]), soft=1), .74)
    big, small = at([(52, 24), (386, 24), (236, 336), (52, 336)]), at([(48, 500), (243, 500), (345, 594), (48, 594)])
    s.level(s.mask(big, small, soft=4), -.012)
    s.material('est_wood', s.mask(big, small, soft=1), .92)
    for field, first, pitch, n in ((big, 56, 20.1, 17), (small, 56, 24.4, 13)):
        gaps = s.mask(*[at(box(first + pitch * k - 2.6, 0, first + pitch * k + 2.6, 620)) for k in range(n)], soft=2.5) * np.clip(s.mask(field, soft=5) * 2 - 1, 0, 1)
        s.level(gaps, -.034), s.shade(gaps, .86)
    lines = [at([(412 + 21.3 * k, 308 - 43 * k), (412 + 21.3 * k, 480 + 19.5 * k)]) for k in range(7)] + [at([(391, 340), (391, 365)])]
    cuts = s.mask(soft=2.2, lines=lines, wide=.0052) * (1 - s.mask(at(box(355, 360, 562, 474)), soft=2))
    s.level(cuts, -.018), s.shade(cuts, .72)
    bars = s.mask(at([(-5, 366), (170, 366), (177, 373), (177, 460), (170, 468), (-5, 468)]), at([(383, 366), (562, 366), (562, 468), (383, 468), (376, 460), (376, 373)]), soft=1.2)
    s.material('est_metal', bars, 1.15, True)
    s.level(s.mask(at([(-5, 366), (170, 366), (177, 373), (177, 460), (170, 468), (-5, 468)]), at([(383, 366), (562, 366), (562, 468), (383, 468), (376, 460), (376, 373)]), soft=3), .014)
    grooves = s.mask(soft=2, lines=[at([(a, y), (b, y)]) for y in (385, 406, 428, 449) for a, b in ((-5, 172), (381, 562))], wide=.004) * bars
    s.level(grooves, .005), s.shade(grooves, .45)
    lock = s.mask(at(box(281, 361, 353, 470)), soft=2)
    s.level(lock, .008)
    pad = s.mask(at(box(288, 370, 346, 462)), soft=.8)
    s.colour = s.colour * (1 - pad[..., None]) + pad[..., None] * np.array([.014, .018, .026])
    s.level(pad, .0), s.shade(s.mask(at(box(280, 360, 354, 471)), soft=3) - s.mask(at(box(283, 363, 351, 468)), soft=2), .3)
    screen = s.mask(at(box(293, 376, 320, 426)), soft=1)[..., None]
    rows = (.5 + .5 * np.sign(np.sin((np.arange(SIDE) + .5) / SIDE * 620 / 5.2 * 2 * np.pi)))[:, None, None]
    s.colour = s.colour * (1 - screen) + screen * (np.array([.05, .10, .42]) + rows * np.array([.18, .30, .38]))
    lights(s, at([(297, 434), (313, 434), (297, 451), (313, 451)]), .0052, (.30, .68, 1.0))
    lights(s, at([(333, 384), (333, 410)]), .0056, (.85, .14, .08)), lights(s, at([(333, 430)]), .0056, (.35, .85, .30))
    edge = s.mask(at(box(561, -5, 630, 625)), soft=1)          # The narrow side of the door.
    s.material('est_metal', edge, .62)
    rng = np.random.default_rng(601)
    for _ in range(70):
        x, y, w, h = rng.uniform(563, 612), rng.uniform(0, 610), rng.uniform(4, 16), rng.uniform(5, 40)
        s.level(s_small(s, at(box(x, y, min(x + w, 619), min(y + h, 619)))), rng.uniform(-.008, .010))
    s.save('est_frontdoor', .06)


def s_small(s, shape):
    return s.mask(shape, soft=1.5)


def chest(folder, side=2048):
    """The pale metal of the chests, with pressed fields, fine joints, two latches and a small blue screen."""
    s = Sheet(folder, .85, side)
    at = lambda points: [(x / 620, y / 620) for x, y in points]
    large, middle, fine = noise(side, 4, 611), noise(side, 30, 612), noise(side, 420, 613)
    wear = np.clip((noise(side, 24, 614, stretch=5) + .5 * middle - .95) * 2, 0, 1)
    s.colour[:] = (np.array([.440, .440, .455]) * (1 + .14 * (large - .5) + .09 * (middle - .5) + .05 * (fine - .5))[..., None]) * (1 - .10 * wear)[..., None]
    s.rough[:], s.metal[:] = .50 + .22 * (middle - .5) + .15 * wear, .30
    for a, b, c, d, h in ((26, -5, 77, 151, .003), (182, -5, 236, 151, .003), (305, 4, 407, 203, -.003), (448, 4, 550, 203, -.003)):
        s.level(s.mask(at(box(a, b, c, d)), soft=3), h)
    joints = s.mask(soft=1.2, lines=[at(x) for x in ([(0, 203), (242, 203)], [(138, 226), (250, 226)], [(207, 348), (345, 348)], [(207, 348), (207, 470)], [(138, 226), (138, 318)], [(0, 318), (138, 318)], [(64, 445), (64, 475)], [(560, 440), (560, 520)], [(283, 240), (400, 240)])], wide=.0022)
    s.level(joints, -.0022), s.shade(joints, .45)
    for x in (300, 438):
        for y in (377, 400):
            s.level(s.mask(at(box(x - 9, y - 4, x + 9, y + 4)), soft=2), .005)
            s.shade(s.mask(at(box(x - 10, y + 4, x + 10, y + 8)), soft=2), .5)
    pad = s.mask(at(box(10, 472, 97, 601)), soft=1)
    s.colour = s.colour * (1 - pad[..., None]) + pad[..., None] * np.array([.03, .035, .05])
    screen = s.mask(at(box(20, 482, 88, 591)), soft=2)[..., None]
    V = ((np.arange(side) + .5) / side * 620)[:, None, None]
    s.colour = s.colour * (1 - screen) + screen * (np.array([.02, .05, .26]) + .10 * (np.sin(V / 3.1 * np.pi) > 0) * np.array([.3, .7, 1.]))
    marks = s.mask(*[at(box(x, y, x + 9, y + 5)) for x in (30, 46, 62) for y in (492, 503, 514, 540, 560, 571)], soft=1)[..., None]
    s.colour = s.colour * (1 - marks) + marks * np.array([.30, .66, .95])
    s.level(pad, -.002)
    s.save('est_chest', None)


PAINT = dict(est_door=round_door, est_frontdoor=front_door, est_chest=chest)


def job(name, folder):
    PAINT[name](folder)
    return name


def model(export, mod, name, texture, old, bevel):
    """The old shape with rounded edges under the new sheet. Parts with another picture stay as they are."""
    hide, new = [], []
    for m in room_file.read(export / f'{name}.glb')[1]:
        if str(m['texture']).lower() != old:
            continue
        hide.append(m['kjk_index'])
        f, p = np.asarray(m['faces']), np.asarray(m['points'], float)
        c = np.concatenate([p[f], np.asarray(m['uv'], float)[f], np.zeros((len(f), 3, 2))], 2)
        c = c[building.flat_normals(c)[1] > 1e-8]
        c, _ = building.bevelled(c, np.zeros(len(c), int), [bevel])
        c = c[building.flat_normals(c)[1] > 1e-9]
        n, flat = building.smooth_normals(c, 32), np.repeat(building.flat_normals(c)[0][:, None], 3, 1)
        n = np.where(np.linalg.norm(n, axis=2, keepdims=True) < .5, flat, n)
        data = np.concatenate([c[..., :3], n, c[..., 3:5]], 2).reshape(-1, 8)
        same, index = np.unique(np.round(data, 5), axis=0, return_inverse=True)
        normal = same[:, 3:6] / np.linalg.norm(same[:, 3:6], axis=1)[:, None]
        new.append(dict(name=m['node'], texture=texture, template=m['kjk_index'], points=same[:, :3], normals=normal, uv=same[:, 6:8], faces=index.reshape(-1, 3), extras=dict(kjk_baked=True)))
    room_file.write(mod / f'models/{name}.glb', hide, new)
    return sum(len(x['faces']) for x in new)


if __name__ == '__main__':
    if sys.argv[1] == 'paint':
        with ProcessPoolExecutor(3) as pool:
            print(*pool.map(job, sys.argv[3:] or list(PAINT), [sys.argv[2]] * 9))
    else:
        for name, texture, old, bevel in (('dor_lda02', 'est_door', 'lda_dor02', .005), ('dor_lda01', 'est_frontdoor', 'lda_dor01', .005), ('plc_footlker', 'est_chest', 'plc_footlker', .007)):
            print(name, model(Path(sys.argv[2]), Path(sys.argv[3]), name, texture, old, bevel), 'triangles')
