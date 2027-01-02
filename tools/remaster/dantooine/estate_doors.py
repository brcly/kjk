"""The doors, the chests, the locker and the computers of the Sandral estate, and the doors, the chairs and the repair table of the Enclave.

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
            d.line([(x * self.side, y * self.side) for x, y in line], 255, max(1, int(wide * self.side)), 'curve')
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


def pale(s, seed, colour=(.440, .440, .455)):
    """The pale metal of the chests and the computers, a little worn."""
    large, middle, fine = noise(s.side, 4, seed), noise(s.side, 30, seed + 1), noise(s.side, 420, seed + 2)
    wear = np.clip((noise(s.side, 24, seed + 3, stretch=5) + .5 * middle - .95) * 2, 0, 1)
    s.colour[:] = (np.array(colour) * (1 + .14 * (large - .5) + .09 * (middle - .5) + .05 * (fine - .5))[..., None]) * (1 - .10 * wear)[..., None]
    s.rough[:], s.metal[:] = .50 + .22 * (middle - .5) + .15 * wear, .30


def paint_on(s, where, colour, rough=None):
    s.colour = s.colour * (1 - where[..., None]) + np.array(colour, 'f4') * where[..., None]
    if rough is not None:
        s.rough = s.rough * (1 - where) + rough * where


def fields(s, at, sunk=(), dark=(), joints=(), ribs=(), keys=(), lamps=()):
    """Parts of a computer. All boxes are (left, top, right, foot). `ribs` and `keys` also hold how many there are in a row and in a column."""
    low = s.mask(*[at(box(*b)) for b in sunk], soft=3)
    s.level(low, -.006), s.shade(s.mask(*[at(box(b[0], b[1], b[2], b[1] + 5)) for b in sunk], soft=4), .45)
    plate = s.mask(*[at(box(*b)) for b in dark], soft=1.5)
    s.level(plate, -.003), paint_on(s, plate, (.050, .053, .056), .42)
    lines = [at([(a, b), (c, b), (c, d), (a, d), (a, b)]) for a, b, c, d in joints]
    line = s.mask(soft=1.2, lines=lines, wide=.0024)
    s.level(line, -.002), s.shade(line, .5)
    for a, b, c, d, n in ribs:
        w = (c - a) / n
        gaps = s.mask(*[at(box(a + w * (k + .76), b, a + w * (k + 1), d)) for k in range(n)], soft=1.5)
        s.level(gaps, -.005), s.shade(gaps, .6)
    for a, b, c, d, n, m in keys:
        w, h = (c - a) / n, (d - b) / m
        bed = s.mask(at(box(a, b, c, d)), soft=1.5)
        s.level(bed, -.002), paint_on(s, bed, (.060, .062, .060), .5)
        caps = s.mask(*[at(box(a + w * (i + .16), b + h * (j + .14), a + w * (i + .84), b + h * (j + .82))) for i in range(n) for j in range(m)], soft=2)
        s.level(caps, .003), paint_on(s, caps, (.46, .47, .42), .45)
    lit = s.mask(*[at(box(*b)) for b in lamps], soft=1.5)
    halo = s.mask(*[at(box(b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2)) for b in lamps], soft=s.side / 220)
    s.colour += .35 * halo[..., None] * np.array([.80, .48, .08])
    paint_on(s, lit, (1., .78, .25), .4)


def screen(s, at, a, b, c, d):
    """A blue screen with the two curved signs of the original."""
    frame = s.mask(at(box(a, b, c, d)), soft=1.5)
    s.level(frame, -.003)
    y = ((np.arange(s.side) + .5) / s.side * 480)[:, None]
    paint_on(s, frame, (.02, .05, .60), .25)
    s.colour += (frame * .05 * (np.sin(y * 4.2) > 0))[..., None] * np.array([.3, .6, 1.])
    w, h = c - a, d - b
    put = lambda q: at([(a + x * w, b + y_ * h) for x, y_ in q])
    thin = s.mask(soft=1, lines=[put(q) for q in ([(.05, .08), (.28, .08)], [(.05, .08), (.05, .52), (.24, .52)], [(.62, .08), (.95, .08)], [(.62, .08), (.62, .30)], [(.72, .46), (.96, .46)], [(.64, .93), (.64, .78), (.78, .78)], [(.07, .74), (.20, .74)], [(.07, .83), (.20, .83)], [(.07, .92), (.20, .92)])], wide=.0022)
    paint_on(s, thin, (.18, .55, .95))
    turn = lambda x0, y0, r, t0, t1: [(x0 + r * np.cos(t) * h / w, y0 + r * np.sin(t)) for t in np.radians(np.linspace(t0, t1, 24))]
    thick = s.mask(soft=1.5, lines=[put([(.53, .09), (.53, .24)]), put(turn(.53, .48, .24, -90, -180)), put([(.27, .51), (.41, .51)]), put([(.47, .95), (.47, .80)]), put(turn(.47, .56, .24, 90, 0)), put([(.59, .53), (.73, .53)])], wide=.0165 * (w / 138))
    paint_on(s, thick, (.05, .85, 1.))


def console(folder, side=2048):
    """The metal of the computer panel, with its slots, keys and small yellow lamps."""
    s = Sheet(folder, 1.7, side)
    at = lambda points: [(x / 480, y / 480) for x, y in points]
    pale(s, 621)
    slots = [(447, 112, 468, 158), (447, 171, 468, 235), (150, 334, 172, 398), (183, 334, 206, 398), (216, 334, 237, 398), (14, 310, 101, 381), (8, 256, 158, 292)]
    dark = [(12, 15, 22, 41), (122, 15, 154, 33), (12, 187, 144, 220), (172, 20, 192, 42), (172, 118, 192, 141), (172, 187, 192, 208), (284, 225, 361, 236), (322, 246, 368, 293), (287, 264, 323, 300), (278, 310, 334, 386), (385, 117, 416, 182), (385, 191, 416, 307), (385, 307, 416, 432), (0, 438, 133, 471), (18, 261, 118, 275)]
    joints = [(10, 12, 86, 44), (89, 12, 120, 44), (122, 12, 155, 44), (10, 63, 156, 170), (10, 184, 146, 223), (165, 445, 300, 467), (326, 457, 468, 467), (452, 259, 468, 374), (451, 402, 469, 427), (456, 22, 475, 52), (416, 137, 425, 220)]
    fields(s, at, slots, dark, joints, [(24, 14, 86, 42, 8), (122, 258, 156, 290, 5), (19, 320, 41, 352, 3), (75, 320, 97, 352, 3), (387, 312, 415, 352, 3)],
           [(90, 14, 119, 42, 3, 2), (173, 62, 192, 84, 2, 2), (173, 92, 192, 116, 2, 2), (173, 150, 192, 190, 2, 3)],
           [(14, 191, 20, 197), (23, 191, 30, 197), (14, 200, 21, 206), (24, 200, 30, 206), (51, 201, 58, 206), (94, 211, 101, 216), (104, 211, 110, 216), (112, 211, 119, 216), (121, 211, 128, 216), (131, 211, 138, 216), (395, 260, 403, 266), (405, 260, 412, 266), (393, 269, 401, 275), (404, 269, 411, 275), (390, 294, 398, 299), (401, 294, 409, 299)])
    plates = [[(223, 37), (259, 49), (259, 121), (223, 119)], [(223, 134), (259, 139), (259, 212), (223, 226)], [(278, 53), (357, 69), (357, 121), (278, 116)], [(278, 137), (357, 132), (357, 187), (278, 208)], [(262, 15), (452, 18), (452, 56), (409, 51), (277, 30)]]
    plate = s.mask(*[at(q) for q in plates], soft=2)
    s.level(plate, .004), paint_on(s, plate, (.050, .053, .056), .42)
    blue = s.mask(*[at(box(*b)) for b in ((227, 95, 259, 112), (278, 95, 355, 112), (227, 140, 259, 156), (278, 139, 355, 156), (53, 233, 198, 242), (227, 66, 236, 112), (227, 140, 236, 186))], soft=1.5)
    paint_on(s, blue, (.02, .07, .75), .3)
    light = s.mask(*[at(box(*b)) for b in ((229, 67, 235, 108), (229, 99, 244, 108), (229, 143, 235, 184), (229, 143, 244, 152))], soft=1.5, lines=[at([(297, 98), (336, 98), (336, 108), (297, 108), (297, 98)]), at([(297, 142), (336, 142), (336, 152), (297, 152), (297, 142)])], wide=.009)
    paint_on(s, light, (.05, .85, 1.), .3)
    dial = np.hypot(*(np.stack(np.meshgrid(*[(np.arange(side) + .5) / side * 480] * 2)) - np.array([304, 284])[:, None, None]))
    ring = np.clip(8 - 1.5 * abs(dial - 10), 0, 1)
    s.level(ring, .004), paint_on(s, ring, (.42, .43, .42), .4)
    screen(s, at, 14, 68, 152, 164)
    s.save('est_console', None)


def conductor(folder, side=2048):
    """The pale metal of the power units. It shows the corner of the panel's sheet with the screen, at twice the size."""
    s = Sheet(folder, .85, side)
    at = lambda points: [((x - 484) / 480, y / 480) for x, y in points]
    pale(s, 631)
    fields(s, at, [(826, 25, 866, 118), (826, 143, 866, 271)], [(506, 28, 527, 83), (729, 28, 790, 64), (507, 375, 769, 438)],
           [(501, 24, 655, 88), (659, 24, 721, 88), (725, 24, 793, 88), (502, 123, 793, 340), (502, 367, 775, 447), (908, 25, 940, 154), (910, 177, 932, 460), (943, 181, 952, 240), (943, 274, 952, 333), (919, 34, 927, 95)],
           [(530, 27, 653, 84, 8)], [(668, 31, 715, 68, 3, 2)],
           [(511, 381, 524, 393), (530, 381, 543, 393), (511, 399, 524, 411), (530, 399, 543, 411), (548, 399, 562, 411), (585, 399, 600, 411)] + [(671 + 19 * k, 420, 685 + 19 * k, 432) for k in range(5)])
    screen(s, at, 512, 136, 785, 324)
    s.save('est_conductor', None)


def locker(folder, side=2048):
    """Dark painted metal with four louvres, a row of rivets and a pad with keys. The paint has rubbed off in places."""
    s = Sheet(folder, 1.1, side)
    at = lambda points: [(x / 480, y / 480) for x, y in points]
    large, middle, fine = noise(side, 4, 641), noise(side, 26, 642), noise(side, 380, 643)
    rust = np.clip((noise(side, 60, 644) + .6 * middle - 1.08) * 5, 0, 1)
    s.colour[:] = np.array([.155, .175, .170]) * (1 + .20 * (large - .5) + .16 * (middle - .5) + .08 * (fine - .5))[..., None]
    paint_on(s, .55 * rust, (.17, .105, .075))
    s.rough[:], s.metal[:] = .52 + .22 * (middle - .5) + .22 * rust, .40
    s.high[:] = .0003 * middle - .0003 * rust
    y = ((np.arange(side) + .5) / side * 480)[:, None]
    for k in range(4):                                        # Each louvre rises to its lower edge, with an open slot below it.
        top = 72 + 24 * k
        where = s.mask(at(box(31, top, 112, top + 17)), soft=2)
        s.high = s.high * (1 - where) + np.clip((y - top) / 17, 0, 1) * .009 * where
        gap = s.mask(at(box(31, top + 17, 112, top + 22)), soft=1.5)
        s.level(gap, -.006), paint_on(s, gap, (.012, .013, .013), .8)
    for top in (20, 70, 138, 210, 267, 327, 392, 448):
        a, b = np.meshgrid(np.arange(side), np.arange(side))
        d = np.hypot(a / side * 480 - 385, b / side * 480 - top) / 4.5
        s.high += .004 * np.sqrt(np.clip(1 - d ** 2, 0, 1))
        s.shade(np.clip(1.5 - d, 0, 1) * (d > 1), .5)
    plate = s.mask(at(box(4, 388, 142, 470)), soft=2)
    s.level(plate, .004), paint_on(s, plate, (.30, .32, .31), .45)
    fields(s, at, dark=[(403, 378, 435, 480)], keys=[(20, 396, 100, 467, 3, 3)])
    s.save('est_locker', None)


def chest(folder, side=2048):
    """The pale metal of the chests, with pressed fields, fine joints, two latches and a small blue screen."""
    s = Sheet(folder, .85, side)
    at = lambda points: [(x / 620, y / 620) for x, y in points]
    pale(s, 611)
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


def inner_door(folder):
    """The sliding door of the Enclave. Boards stand in three wooden frames, above a foot of concrete with pressed fields."""
    s, one = Sheet(folder, 3.4), np.ones((SIDE, SIDE), 'f4')
    at = lambda points: [(x / 1000, y / 1000) for x, y in points]
    s.material('est_wood', one, .92)
    foot = s.mask(at(box(-5, 818, 1005, 1005)), soft=.8)
    s.material('est_concrete', foot, .74)
    step = s.mask(at(box(-5, 812, 1005, 819)), soft=2)
    s.level(step, -.008), s.shade(step, .55)
    # The narrow sides of the door show the long mouldings at the top of the sheet.
    bars = s.mask(at(box(204, 76, 1005, 142)), soft=.8)
    s.material('est_concrete', bars, .70)
    lines = s.mask(*[at(box(204, y, 1005, y + 5)) for y in (22, 44, 66, 73, 92, 118, 141)], soft=2)
    s.level(lines, -.007), s.shade(lines, .55)
    # The frames and their boards.
    boards = [[(30, 205), (337, 205), (337, 770), (101, 770), (101, 700), (30, 700)], box(399, 205, 632, 755), box(690, 205, 912, 755)]
    rims = [[(8, 169), (370, 169), (370, 797), (80, 797), (80, 731), (8, 731), (8, 169)], box(383, 169, 655, 801) + [(383, 169)], box(668, 169, 950, 801) + [(668, 169)]]
    rim = s.mask(soft=2, lines=[at(x) for x in rims], wide=.0028)
    s.level(rim, -.004), s.shade(rim, .50)
    sunk = s.mask(*[at(x) for x in boards], soft=5)
    s.level(sunk, -.008)
    s.material('est_wood', s.mask(*[at(x) for x in boards], soft=1), 1.04)
    places = (50, 90, 128, 166, 204, 242, 280, 319, 433, 472, 511, 549, 590, 628, 704, 743, 781, 820, 857, 893)
    gaps = s.mask(*[at(box(x - 2.8, 150, x + 2.8, 800)) for x in places], soft=2.2) * np.clip(sunk * 2 - 1, 0, 1)
    s.level(gaps, -.028), s.shade(gaps, .88)
    joints = s.mask(*[at(box(x - 2.5, 145, x + 2.5, 1005)) for x in (378, 662)], soft=2.5)
    s.level(joints, -.012), s.shade(joints, .7)
    # The foot, with its pressed fields, small plates, slots and the latch.
    pressed = s.mask(*[at(box(a, 852, b, 973)) for a, b in ((105, 337), (400, 632), (690, 912))], soft=5)
    s.level(pressed, -.008), s.shade(pressed, .10)
    plates = [at(box(121, y, 179, y + 17)) for y in (870, 902, 934)]
    s.level(s.mask(*plates, soft=3), -.003)
    slots = s.mask(*[at(box(x + 22 * k, y, x + 22 * k + 13, y + 3.4)) for x, y in ((228, 880), (487, 880), (489, 949), (748, 949)) for k in range(3)], at(box(738, 876, 898, 879.5)), *[at(box(161, y, 173, y + 3)) for y in (875, 907, 939)], soft=1.5)
    s.level(slots, -.013), s.shade(slots, .7)
    latch = s.mask(at(box(17, 851, 61, 970)), soft=1.5)
    s.material('est_metal', latch, .55), s.level(latch, -.006)
    rods = s.mask(*[at(box(x, 851, x + 8, 970)) for x in (25, 45)], *[at(box(20, y, 58, y + 11)) for y in (876, 930)], soft=3)
    s.material('est_metal', rods, 1.05), s.level(rods, .004)
    # The lock.
    lock = s.mask(at(box(-5, -5, 203, 143)), soft=.8)
    s.material('est_wood', lock, .92), s.level(lock, .0)
    edge = s.mask(soft=2, lines=[at(box(24, 18, 168, 124) + [(24, 18)])], wide=.0025)
    s.level(edge, -.003), s.shade(edge, .5)
    for a, b, c, d in ((46, 72, 67, 124), (85, 72, 106, 124)):
        hole, lever = s.mask(at(box(a, b, c, d)), soft=1.5), s.mask(at(box(a + 5, b + 8, c - 5, d - 14)), soft=2)
        s.level(hole, -.006), paint_on(s, hole, (.030, .026, .024), .5), s.material('est_metal', lever, .80), s.level(lever, .004)
    bar = s.mask(at(box(35, 42, 162, 70)), soft=1)
    s.level(bar, -.002), paint_on(s, bar, (.012, .014, .018), .22)
    lights(s, at([(57, 56), (94, 56)]), .0075, (.38, .72, 1.0))
    s.save('est_inner', .05)
    lit = np.clip((s.colour.max(2) - .5) * 4, 0, 1) * bar
    tga(f'{folder}/est_inner_e.tga', np.clip(s.colour * lit[..., None], 0, 1)[::-1])


def seat(folder, side=2048):
    """The chair. One half of the sheet is pale green metal and the other half is woven cloth."""
    s = Sheet(folder, 1.0, side)
    at = lambda points: [(x / 1000, y / 1000) for x, y in points]
    pale(s, 651, (.385, .425, .390))
    joint = s.mask(soft=1.2, lines=[at(x) for x in ([(820, 160), (820, 678), (1000, 678)], [(880, 160), (880, 678)])], wide=.0024)
    s.level(joint, -.002), s.shade(joint, .5)
    slots = s.mask(*[at(box(884, 170 + 35.4 * k, 1005, 177 + 35.4 * k)) for k in range(8)], soft=1.5)
    s.level(slots, -.005), s.shade(slots, .7)
    k = (np.arange(side) + .5) / side * 2 * np.pi * 260
    weave, large = np.sin(k)[None] * np.sin(k)[:, None], noise(side, 5, 655)
    cloth = s.mask(at(box(-5, -5, 500, 1005)), soft=1)
    paint_on(s, cloth, (.215, .240, .222), .94)
    s.colour *= (1 + cloth * (.12 * weave + .18 * (large - .5)))[..., None]
    s.high += cloth * .0005 * weave
    s.metal *= 1 - cloth
    lamp = s.mask(at(box(500, -5, 1005, 157)), soft=1)
    paint_on(s, lamp, (.30, .33, .31), .5)
    s.save('est_seat', None)


def workbench(folder, side=SIDE):
    """The repair table. Worn pale metal with a grille, a light field, an orange screen and open works."""
    s = Sheet(folder, 1.9, side)
    at = lambda points: [(x / 1000, y / 1000) for x, y in points]
    pale(s, 661, (.350, .375, .345))
    large, middle, fine = noise(side, 7, 665), noise(side, 46, 666), noise(side, 300, 667)
    rubbed = np.clip((large + .55 * middle + .2 * fine - .98) * 2.6, 0, 1)
    s.colour = s.colour * (1 - .40 * rubbed[..., None]) + .40 * rubbed[..., None] * np.array([.085, .125, .155], 'f4')
    s.level(rubbed, -.0006)
    rivet = lambda x, y: np.hypot((np.arange(side) + .5)[None] / side * 1000 - x, (np.arange(side) + .5)[:, None] / side * 1000 - y)
    # The two large plates and the small door with its louvres.
    lines = s.mask(soft=1.5, lines=[at(x) for x in (box(514, 48, 968, 940) + [(514, 48)], box(76, 556, 428, 1003) + [(76, 556)], [(500, -5), (500, 1005)], [(-5, 500), (500, 500)], [(500, 962), (1005, 962)])], wide=.004)
    s.level(lines, -.005), s.shade(lines, .6)
    for x, ys in ((559, (82, 232, 363, 628, 908)), (949, (82, 232, 363, 515, 628, 908)), (61, (532, 604, 722, 777, 970)), (453, (534, 604, 722, 777, 970))):
        for y in ys:
            d = rivet(x, y) / 5
            s.high += .003 * np.sqrt(np.clip(1 - d ** 2, 0, 1))
            s.shade(np.clip(1.5 - d, 0, 1) * (d > 1), .45)
    for y in (628, 662, 696, 832, 866, 900):
        fin, gap = s.mask(at(box(219, y, 281, y + 20)), soft=3), s.mask(at(box(219, y + 19, 281, y + 24)), soft=1.5)
        s.level(fin, .006), s.level(gap, -.005), s.shade(gap, .8)
    for a, b, c, d in ((966, 220, 1005, 276), (966, 716, 1005, 782)):
        cut = s.mask(at(box(a, b, c, d)), soft=2)
        s.level(cut, -.010), s.shade(cut, .55)
    # The grille.
    slots = s.mask(*[at(box(12 + 38.6 * k, 32, 29 + 38.6 * k, 216)) for k in range(7)], soft=3) * s.mask(at(box(-5, -5, 249, 250)), soft=.6)
    s.level(slots, -.014), s.shade(slots, .88)
    # The open works.
    works = s.mask(at(box(250, 250, 499, 498)), soft=1)
    s.level(works, -.008), paint_on(s, works, (.060, .064, .066), .55)
    rng = np.random.default_rng(671)
    parts = [(x, y, x + w, y + h) for x, y, w, h in zip(rng.uniform(254, 340, 34), rng.uniform(254, 480, 34), rng.uniform(8, 34, 34), rng.uniform(5, 16, 34))]
    for k, b in enumerate(parts):
        part = s.mask(at(box(*b)), soft=2)
        s.level(part, rng.uniform(-.006, .002)), paint_on(s, part, np.array([.20, .21, .20]) * rng.uniform(.4, 1.5), .45)
    pipes = s.mask(*[at(box(388 + 18 * k, 250, 399 + 18 * k, 498)) for k in range(6)], soft=5)
    s.level(pipes, .004), paint_on(s, pipes, (.17, .18, .18), .4)
    # The orange screen with its circles.
    frame, glass = s.mask(at(box(-5, 250, 249, 499)), soft=1), s.mask(at(box(10, 284, 238, 467)), soft=1.5)
    paint_on(s, frame, (.030, .036, .046), .45), paint_on(s, glass, (.95, .42, .030), .25)
    turn = lambda x, y, r: at([(x + r * np.cos(t), y + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 72)])
    red = s.mask(soft=1.2, lines=[turn(126, 380, 84), turn(126, 380, 76), turn(126, 380, 36), at([(12, 381), (236, 381)]), at([(134, 286), (134, 465)]), at([(168, 296), (232, 296)]), at([(168, 296), (168, 372)])], wide=.0022) * glass
    graph = s.mask(*[at(box(190 + 6 * k, 452 - h, 194 + 6 * k, 452)) for k, h in enumerate((12, 25, 18, 34, 28, 40, 22))], soft=1)
    paint_on(s, np.maximum(red, graph), (.62, .060, .012))
    lights(s, at([(183, 262), (200, 262), (121, 478), (138, 478), (156, 478), (177, 478)]), .0022, (.10, .40, .9)), lights(s, at([(27, 271), (64, 271), (73, 271)]), .003, (.9, .05, .02))
    # The light field in the table.
    lamp = s.mask(at(box(250, -5, 499, 250)), soft=1)
    paint_on(s, lamp, (.36, .20, .070), .5)
    field = s.mask(at(box(252, 28, 498, 216)), soft=2)
    ribs = np.clip(1.15 - .8 * np.abs(np.sin((np.arange(side) + .5) / side * 1000 / 19.2 * np.pi)) ** 14, 0, 1)[None]
    paint_on(s, field, (.80, .76, .66), .4)
    s.colour *= (1 - field * (1 - ribs))[..., None]
    s.save('est_bench', None)
    glow = s.colour * np.clip(field * ribs * .9 + glass * .45, 0, 1)[..., None]
    tga(f'{folder}/est_bench_e.tga', np.clip(glow, 0, 1)[::-1])


PAINT = dict(est_inner=inner_door, est_seat=seat, est_bench=workbench, est_door=round_door, est_frontdoor=front_door, est_chest=chest, est_console=console, est_conductor=conductor, est_locker=locker)


def job(name, folder):
    PAINT[name](folder)
    return name


def model(export, mod, name, texture, old, bevel, keep=()):
    """The old shape with rounded edges under the new sheet. Parts with another picture stay as they are, and so do the parts in `keep`."""
    hide, new = [], []
    for m in room_file.read(export / f'{name}.glb')[1]:
        if str(m['texture']).lower() != old or m['node'].split(':')[-1] in keep:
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
            print(*pool.map(job, sys.argv[3:] or list(PAINT), [sys.argv[2]] * len(PAINT)))
    else:
        for name, texture, old, bevel, keep in (('dor_lda02', 'est_door', 'lda_dor02', .005, ()), ('dor_lda01', 'est_frontdoor', 'lda_dor01', .005, ()), ('plc_footlker', 'est_chest', 'plc_footlker', .007, ()),
                                               ('plc_comppnl', 'est_console', 'plc_comppnl', .004, ('screens01', 'object55', 'object56')), ('plc_pwrcond', 'est_conductor', 'plc_comppnl2', .003, ()), ('plc_lockerlg', 'est_locker', 'plc_locker', .008, ()),
                                               ('dor_lda03', 'est_inner', 'lda_dor04', .005, ()), ('plc_chair1', 'est_seat', 'plc_bed1', .006, ()), ('plc_reptab1', 'est_bench', 'plc_reptab', .005, ()), ('plc_reptab2', 'est_bench', 'plc_reptab2', .005, ())):
            print(name, model(Path(sys.argv[2]), Path(sys.argv[3]), name, texture, old, bevel, keep), 'triangles')
