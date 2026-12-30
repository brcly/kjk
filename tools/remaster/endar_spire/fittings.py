"""The fine parts of the wall lockers and the pipes between them.

The original paints all of this. Its lockers have three kinds of doors, and its walls have one band with many thin pipes.
"""
import numpy as np
from quarters import DARK, HULL, MIDDLE, PALE, RED, SHADE, SHADOW, SIDES, STEEL, span
from relief import Curve, Relief, Rim, lines, rounded


def on_door(part, plate):
    """The part takes its light from the place of the door on which it sits. Alone it would be smaller than one texel."""
    part.host = plate
    return part


def light_from(curve, screen):
    """The way (up the wall, along Y) from which the painted light of the original comes. `screen` is 'left' or 'right' for a person who faces the wall."""
    up = 1 if curve.q[-1, 1] > curve.q[0, 1] else -1
    right = 1 if curve.inside[len(curve.inside) // 2, 0] > 0 else -1
    return np.array([.80 * up, .60 * right * (1 if screen == 'right' else -1)])


def shadow(curve, y, outline, profile, light, sunk, weakest):
    """A strip of soft shadow along an outline. It is strongest where the edge looks away from the light.

    `profile` has (metres away from the outline, height, share of the full darkness). `weakest` is the share on the side with the light, so that an outline never stops halfway.
    """
    ring = Rim(curve, y, outline, [(o, h, SHADOW) for o, h, _ in profile])
    turned = np.clip((outline[1] @ light) * (1 if sunk else -1), 0, 1) ** .7
    dark = (weakest + (1 - weakest) * turned)[:, None] * np.array([d for *_, d in profile])
    ring.uvs = np.stack([np.zeros_like(dark), .02 + .96 * dark], -1)
    return ring


def red_fields(curve, y, s0, s1, v0, v1, base, across=.85, radius=.03):
    """Two rows of raised fields on a red plate that is `base` high, each with its shadow."""
    out, count = [], round((v1 - v0) / across)
    each, light = (v1 - v0) / count, light_from(curve, 'left')
    for n in range(count):
        for low, high in ((.05, .46), (.54, .95)):
            a, b = s0 + low * (s1 - s0), s0 + high * (s1 - s0)
            line = rounded(a, b, v0 + (n + .07) * each, v0 + (n + .93) * each, radius, 4)
            out.append(Rim(curve, y, line, [(.004, base - .0005, RED), (0, base + .003, RED), (-.006, base + .012, RED), (-.012, base + .014, RED)], RED))
            out.append(shadow(curve, y, line, [(.020, base + .0015, 0), (.004, base + .0015, .8), (-.004, base + .011, .8), (-.010, base + .0155, 0)], light, False, .12))
    return out


def red_strips():
    """The red strips under the three shelves. Each has two plates with a pale joint between them, as on the original."""
    out = []
    for side, bay in ((-1, SIDES[1]), (-1, SIDES[2]), (1, SIDES[2])):
        line = [(MIDDLE + side * 5.150, -.175), (MIDDLE + side * 5.168, .040)]
        curve = Curve(line if side < 0 else line[::-1])
        y, half = sum(bay) / 2, (bay[1] - bay[0]) / 2 - .008
        flat = lambda d: lambda s, v: np.full(np.broadcast(s, v).shape, d)
        out.append(Relief(curve, y, lines(0, curve.length, .06), lines(-.05, .05, .05), flat(-.035), lambda s, v: np.full(np.broadcast(s, v).shape, PALE)))
        seen = sorted((float(np.interp(z, *(x[::1 if side < 0 else -1] for x in (curve.q[:, 1], curve.s)))) for z in (-.148, .026)))
        for v0, v1 in ((-half, -.022), (.022, half)):
            e = .006
            # The plate's sides reach back at the joint.
            deep = lambda s, v, v0=v0, v1=v1: -.040 * np.clip(1 - np.minimum(v - v0, v1 - v) / e, 0, 1)
            out.append(Relief(curve, y, lines(0, curve.length, .06), lines(v0, v1, .2, (v0, v0 + e), (v1 - e, v1), detail=1), deep, lambda s, v: np.full(np.broadcast(s, v).shape, RED)))
            out += red_fields(curve, y, *seen, v0 + .02, v1 - .02, 0, .82, .016)
    return out


class Door:
    """A door of a locker. Places on it are shares of its width and metres from its upper edge."""

    def __init__(self, curve, y, low, high, v0, v1, light='right'):
        self.light = light_from(curve, light)
        self.curve, self.y, self.v0, self.wide = curve, y, v0, v1 - v0
        a, b = span(curve, low, high)
        z = lambda s: curve.at(s)[1]
        self.up = 1 if z(b) > z(a) else -1
        self.top, self.tall = (b if self.up > 0 else a), b - a
        self.plate = Rim(curve, y, rounded(a, b, v0, v1, .014, 3, .05), [(0, -.004, HULL), (0, .012, HULL), (-.003, .017, HULL), (-.008, .020, HULL)], HULL, 8)
        self.parts = [self.plate]

    def patch(self, down, tall, left, right, h0, h1, kind=HULL, edge=SHADE, e=.006, base=.0195):
        """A plate that is `h0` high at its upper end and `h1` at its lower end. The two sides that look away from the light are dark and throw a soft shadow."""
        s = np.array([down, down + e, down + tall - e, down + tall])
        v = self.v0 + self.wide * left + np.array([0, e, self.wide * (right - left) - e, self.wide * (right - left)])
        high = np.array([base, h0, h1, base])
        s = self.top - self.up * s
        if self.up > 0:
            s, high = s[::-1], high[::-1]
        d = np.minimum(high[:, None], np.array([base, 9, 9, base])[None])
        m = np.full((3, 3), edge)
        m[1, 1] = kind
        if edge == SHADE:
            m[2 if self.up > 0 else 0], m[:, 2 if self.light[1] > 0 else 0] = HULL, HULL
            m[1, 1] = kind
            line = rounded(s[0], s[-1], v[0], v[-1], .003, 2)
            wide = .010 + .5 * (max(h0, h1) - .022)
            self.parts.append(shadow(self.curve, self.y, line, [(wide, .0213, 0), (wide * .4, .0213, .45), (-.001, .0213, 1)], self.light, False, .10))
        part = Relief(self.curve, self.y, s, v, lambda S, V: d, lambda S, V: m)
        # The narrow sides take the light of the face. Their own would spread over the door, because a texel is wider than they are.
        part.flat = part.flat[np.ix_([1, 1, 2, 2], [1, 1, 2, 2])]
        self.parts.append(on_door(part, self.plate))

    def field(self, down, tall, left, right, radius):
        """A low ridge with a shaded inner side round a field. `radius` is for the corners upper right, upper left, lower left and lower right."""
        a, b = sorted((self.top - self.up * down, self.top - self.up * (down + tall)))
        ur, ul, ll, lr = radius
        r = (ur, lr, ll, ul) if self.up > 0 else (lr, ur, ul, ll)
        # rounded() takes the corners (s1, v1), (s0, v1), (s0, v0) and (s1, v0).
        outline = rounded(a, b, self.v0 + self.wide * left, self.v0 + self.wide * right, r, 5)
        ridge = Rim(self.curve, self.y, outline, [(.014, .0195, HULL), (.004, .0235, HULL), (0, .0235, HULL), (-.010, .0195, HULL)])
        flat = self.curve.normal(outline[0][:, 0])
        flat = np.stack([flat[:, 0], np.zeros(len(flat)), flat[:, 1]], -1)[:, None]
        ridge.normals = .45 * ridge.normals + .55 * flat
        ridge.normals /= np.linalg.norm(ridge.normals, axis=-1, keepdims=True)
        self.parts.append(on_door(ridge, self.plate))
        self.parts.append(shadow(self.curve, self.y, outline, [(.0035, .0250, 0), (0, .0250, .9), (-.010, .0214, .75), (-.018, .0213, .35), (-.030, .0213, 0)], self.light, True, .30))

    def bolt(self, down, at):
        """A small bolt. `at` is in metres from the left edge."""
        x = at / self.wide
        self.patch(down, .013, x - .012 / self.wide, x + .012 / self.wide, .024, .031, PALE, DARK, .003)

    def bolts(self):
        """Two bolts at each corner, and three in the middle of the upper and the lower edge."""
        for side in (.045, self.wide - .045):
            for down in (.040, .068, self.tall - .081, self.tall - .053):
                self.bolt(down, side)
        for down in (.045, self.tall - .058):
            for k in (-1, 0, 1):
                self.bolt(down, self.wide / 2 + k * .036)

    def handle(self, down, middle, wide=.11, tall=.034, high=.027):
        """A small sunk handle in a dark frame."""
        half = wide / 2 / self.wide
        self.patch(down, tall, middle - half, middle + half, high, high, HULL, DARK, .005, high - .008)
        self.patch(down + .012, tall - .024, middle - half * .7, middle - half * .3, high + .0015, high + .0015, DARK, DARK, .002, high)


def louvred(curve, y, low, high, v0, v1, more=0):
    """The door with a dark slot and five slats, each of which stands out at its lower edge. `more` metres are added to that."""
    d = Door(curve, y, low, high, v0, v1, 'left')
    t = d.tall
    d.field(.155 * t, .70 * t, .14, .86, (.13, .13, .05, .11))
    for n in range(5):
        d.patch((.25 + .117 * n) * t, .088 * t, .315, .685, .022, .041 + more)
    d.patch(.268 * t, .042 * t, .39, .61, .036 + more, .040 + more, DARK, STEEL, .004, .025)      # The slot in the uppermost slat.
    for x in (.41, .57):
        d.patch(.281 * t, .012 * t, x, x + .02, .042 + more, .042 + more, PALE, STEEL, .002, .037)
    d.bolts()
    return d.parts


def hinged(curve, y, low, high, v0, v1):
    """The door under a shelf, with two hinges and two small handles."""
    d = Door(curve, y, low, high, v0, v1)
    t = d.tall
    for a, b in ((.17, .37), (.63, .83)):
        d.patch(.085 * t, .062 * t, a, b, .023, .040)
        d.patch(.105 * t, .062 * t, a + .06, b - .06, .040, .046, HULL, DARK, .004)
    d.field(.23 * t, .67 * t, .15, .85, (.12, .12, .05, .11))
    d.handle(.36 * t, .5)
    d.handle(.60 * t, .5)
    d.bolts()
    return d.parts


def service(curve, y, low, high, v0, v1):
    """The door beside the round door, with three boxes, two slots and three small handles."""
    d = Door(curve, y, low, high, v0, v1)
    t = d.tall
    d.field(.075 * t, .86 * t, .15, .85, (.13, .07, .05, .12))
    d.patch(.18 * t, .115 * t, .21, .75, .026, .031)
    for x in (.37, .62):
        d.patch(.305 * t, .125 * t, x, x + .014, .021, .021, DARK, DARK, .002)
    d.patch(.44 * t, .235 * t, .20, .77, .026, .031)
    d.patch(.715 * t, .115 * t, .20, .77, .026, .031)
    for n in range(3):
        d.handle((.728 + .033 * n) * t, .48, .105, .021, .036)
    for down in (.462, .492):
        d.bolt(down * t, .27 * d.wide)
    d.bolts()
    return d.parts


KINDS = dict(louvred=louvred, hinged=hinged, service=service)


class Band:
    """Many thin pipes, joints and clamps on a dark ground. `on(a, y, h)` gives the point at height `a`, `h` before the ground."""

    def __init__(self, on, seed):
        self.on, self.rng = on, np.random.default_rng(seed)
        self.sheets = {'light': [], 'dark': []}
        self.rails = []

    def quad(self, kind, corners, normals):
        self.sheets[kind].append((np.array(corners, float), np.array(normals, float)))

    def pipe(self, a, y0, y1, r, h, upright=False):
        """Half a pipe with three sides. The side away from the light is dark. An upright pipe runs from height `y0` to `y1` at the place `a`."""
        turn = np.array([-90, -35, 35, 90]) * np.pi / 180
        off, out = r * np.sin(turn), h + r * np.cos(turn)
        for k in range(3):
            q = [(a + off[k], y0, out[k]), (a + off[k], y1, out[k]), (a + off[k + 1], y1, out[k + 1]), (a + off[k + 1], y0, out[k + 1])]
            n = [(np.sin(turn[j]), 0, np.cos(turn[j])) for j in (k, k, k + 1, k + 1)]
            if upright:
                q, n = [(b, c, d) for c, b, d in q], [(b, c, d) for c, b, d in n]
            self.quad('dark' if k == 0 else 'light', q, n)

    def box(self, a0, a1, y0, y1, h0, h1, kind='light'):
        """A block with a slanted edge. Its lower side is dark."""
        e = min(.0035, (a1 - a0) / 4, (y1 - y0) / 4)
        outer, inner = [(a0, y0), (a0, y1), (a1, y1), (a1, y0)], [(a0 + e, y0 + e), (a0 + e, y1 - e), (a1 - e, y1 - e), (a1 - e, y0 + e)]
        self.quad(kind, [(*p, h1) for p in inner], [(0, 0, 1)] * 4)
        for k, n in enumerate(((-.8, 0, .6), (0, .8, .6), (.8, 0, .6), (0, -.8, .6))):
            j = (k + 1) % 4
            self.quad('dark' if k in (0, 1) else kind, [(*outer[k], h0), (*outer[j], h0), (*inner[j], h1), (*inner[k], h1)], [n] * 4)

    def fill(self, a0, a1, y0, y1):
        """Fills the space between two heights. Pipes run along the wall, and at uneven steps a bundle crosses them."""
        rng, count = self.rng, 11
        step = (a1 - a0) / count
        rows = a0 + step * (np.arange(count) + .5)
        for n, a in enumerate(rows):
            y, r = y0, [.0095, .006, .0075][n % 3]
            while y < y1 - .05:
                end = min(y + rng.uniform(.22, .75), y1)
                h = rng.uniform(.004, .016)
                self.pipe(a, y, end, r, h)
                for c in rng.uniform(y + .02, end - .02, rng.integers(1, 3)):      # Sleeves.
                    long = rng.uniform(.010, .035)
                    self.box(a - r - .003, a + r + .003, max(c - long, y0), min(c + long, y1), h, h + r + .004)
                if rng.random() < .5 and end < y1 - .1 and n < count - 1:            # A bend up to the next row.
                    self.pipe(end, a, a + step, r, h, True)
                    self.box(a - r - .002, a + r + .002, end - r - .002, end + r + .002, h, h + r + .003)
                y = end + rng.uniform(.012, .045)
        middle = y0 + rng.uniform(.10, .22)
        while middle < y1 - .06:
            for _ in range(rng.integers(4, 7)):
                y = np.clip(middle + rng.normal(0, .045), y0 + .015, y1 - .015)
                i = rng.integers(0, count - 3)
                j = min(i + rng.integers(2, 7), count - 1)
                r = rng.choice([.005, .0065, .009])
                h = rng.uniform(.018, .028)
                self.pipe(y, rows[i], rows[j], r, h, True)
                for a in (rows[i], rows[j]):
                    self.box(a - .011, a + .011, y - r - .007, y + r + .007, .006, h + r + .004)
            if rng.random() < .7:                                                    # A flat case.
                a, long = rows[rng.integers(1, count - 3)], rng.uniform(.03, .06)
                y = np.clip(middle + rng.uniform(-.1, .1), y0 + long, y1 - long)
                self.box(a, a + step * 1.6, y - long, y + long, .006, .034)
                self.box(a + step * .4, a + step * 1.2, y - long * .6, y + long * .2, .034, .037, 'dark')
            middle += rng.uniform(.30, .48)

    def rail(self, a0, a1, y0, y1, high, bolts=True):
        """A flat rail with two small bolts every 34 cm."""
        self.rails.append(len(self.sheets['light']))
        self.box(a0, a1, y0, y1, 0, high)
        if not bolts:
            return
        count = max(1, round((y1 - y0) / .34))
        for y in y0 + (y1 - y0) / count * (np.arange(count) + .5):
            for k in (-.013, .013):
                self.box((a0 + a1) / 2 - .006, (a0 + a1) / 2 + .006, y + k - .008, y + k + .008, high, high + .007, 'light')

    def parts(self, light, dark):
        out = []
        for name, texture in (('light', light), ('dark', dark)):
            q, n = (np.array(x) for x in zip(*self.sheets[name]))
            if name == 'light':
                order = self.rails + [k for k in range(len(q)) if k not in self.rails]
                q, n = q[order], n[order]
            flat = q[..., [1, 0]].reshape(-1, 2)
            own = flat.copy()
            if name == 'light':
                # The first triangle on a texel gives it its light. The two rails come first and fill the whole place of the band,
                # so the pipes take the even light of the rails and not that of the small dark corners between them.
                low, high = own[:, 1].min(), own[:, 1].max()
                for k in range(2):
                    side = flat[4 * k:4 * k + 4, 1] > flat[4 * k:4 * k + 4, 1].mean()
                    own[4 * k:4 * k + 4, 1] = low + (high - low) * (k + side) / 2
            points = self.on(*q.reshape(-1, 3).T)
            tip = self.on(*(q + n * 1e-3).reshape(-1, 3).T) - points
            normals = tip / np.linalg.norm(tip, axis=1, keepdims=True)
            k = np.arange(len(q))[:, None] * 4
            faces = np.stack([k + [0, 1, 2], k + [0, 2, 3]], 1).reshape(-1, 3)
            c = points[faces]
            back = (np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]) * normals[faces].mean(1)).sum(1) < 0
            faces[back] = faces[back][:, ::-1]
            # All pieces share one place on the light texture, which is the band as seen from the front.
            out.append(dict(texture=texture, lightmap='x', positions=points, normals=normals, uv=flat, indices=faces, own=own))
        return out


def veil(line, side, a, b, dark, above=.022, texture='rs_shadow', step=.05):
    """A soft shadow over a stretch of wall between two places along the room. The original paints such shadows into its light.

    `line` goes up the wall as (distance from the middle, height). `dark` gives the darkness from 0 to 1 for a share of the
    way from `a` to `b` and a length up the line. The part has the room's length as X and its width as Y.
    """
    curve = Curve(line, round_m=.05)
    along = np.linspace(0, curve.length, 25)
    slope = np.gradient(curve.at(along), along, axis=0)
    inward = np.stack([-abs(slope[:, 1]), slope[:, 0] * np.where(slope[:, 1] < 0, -1, 1)], -1)  # Down from an upper wall, up from a lower one.
    points = curve.at(along) + inward * above
    count = max(2, round(abs(b - a) / step)) if abs(b - a) < 1 or step != .05 else 9
    share, k = np.meshgrid(np.linspace(0, 1, count), np.arange(25))
    place = np.stack([a + (b - a) * share, side * points[k, 0], points[k, 1]], -1).reshape(-1, 3)
    normals = np.stack([0 * share, side * inward[k, 0], inward[k, 1]], -1).reshape(-1, 3)
    n = (np.arange(24)[:, None] * count + np.arange(count - 1)).reshape(-1, 1)
    faces = np.concatenate([n + [0, 1, count + 1], n + [0, count + 1, count]])
    turn = np.cross(place[faces[:, 1]] - place[faces[:, 0]], place[faces[:, 2]] - place[faces[:, 0]])
    back = (turn * normals[faces[:, 0]]).sum(1) < 0
    faces[back] = faces[back][:, ::-1]
    v = np.clip(dark(share, along[k]) * np.ones(share.shape), .02, .98).ravel()
    return dict(texture=texture, lightmap=False, new=True, positions=place, normals=normals, uv=np.c_[np.full(len(v), .5), v], indices=faces)


def dimmed(share):
    """How dark `rs_deepshade` must be, so that a surface keeps this share of its brightness on the screen."""
    return (1 - np.asarray(share, float) ** 2.2) / .90


def soft(line, along, place, keep, texture='rs_deepshade', above=.045):
    """A layer of soft shadow over a surface. `line` has the points across it as (distance, height), and `along` the places on the way.

    `place` turns distances, places and heights into points. `keep` gives the share of the light that stays, for the places and the heights or distances."""
    curve = Curve(line[::-1], round_m=.05)       # In this order its clean side looks into the room.
    s = np.linspace(0, curve.length, max(3, round(curve.length / .09) + 1))
    q = curve.at(s) + curve.normal(s) * above
    x, d = np.meshgrid(np.asarray(along, float), q[:, 0], indexing='ij')
    z = np.broadcast_to(q[:, 1], x.shape)
    points, (n, m) = place(d, x, z), x.shape
    normals = np.cross(np.gradient(points, axis=0), np.gradient(points, axis=1))
    normals /= np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-9)
    k = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).reshape(-1, 1)
    faces = np.concatenate([k + [0, m, m + 1], k + [0, m + 1, 1]])
    if normals[n // 2, m // 2] @ (place(d + curve.normal(s)[:, 0] * .05, x, z + curve.normal(s)[:, 1] * .05) - points)[n // 2, m // 2] < 0:
        normals, faces = -normals, faces[:, ::-1]
    shade = np.clip((1 - keep(x, d, z)) / .90, .02, .98)        # The paint covers 90% at its darkest end.
    return dict(texture=texture, lightmap=False, new=True, positions=points.reshape(-1, 3), normals=normals.reshape(-1, 3), uv=np.c_[np.full(x.size, .5), shade.ravel()], indices=faces)


def over_faces(part, facing, keep, above=.012, longest=.16):
    """A layer of soft shadow over the faces of a part that look one way. `keep` gives the share of the brightness on the screen that stays at each point."""
    c, facing = part['positions'][part['indices']], np.asarray(facing, float)
    turn = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
    area = np.linalg.norm(turn, axis=1)
    c = c[(area > 1e-9) & (turn @ facing > .7 * area)]
    done = []
    while len(c):                                               # Large faces are cut into halves, because the shadow lies in their corners.
        edge = np.linalg.norm(c - np.roll(c, -1, 1), axis=2)
        long = edge.max(1) > longest
        done.append(c[~long])
        c, k = c[long], edge[long].argmax(1)
        c = np.stack([np.take_along_axis(c, ((k + n) % 3)[:, None, None], 1)[:, 0] for n in range(3)], 1)
        middle = (c[:, 0] + c[:, 1]) / 2
        c = np.concatenate([np.stack([c[:, 0], middle, c[:, 2]], 1), np.stack([middle, c[:, 1], c[:, 2]], 1)])
    points = np.concatenate(done).reshape(-1, 3)
    shade = np.clip(dimmed(keep(points)), .02, .98)
    return dict(texture='rs_deepshade', lightmap=False, new=True, positions=points + facing * above, normals=np.tile(facing, (len(points), 1)),
                uv=np.c_[np.full(len(points), .5), shade], indices=np.arange(len(points)).reshape(-1, 3))


def over_lamps(line, sides, broken):
    """The shadow on the upper wall right over the line of lamps, on every stretch with whole panels.

    `sides` has the side and the ends and the number of panels of each stretch. `broken` tells whether a panel is gone.
    """
    parts = []
    for side, a, b, count in sides:
        at = np.linspace(a, b, count + 1)
        run = []
        for x0, x1 in [*zip(at, at[1:]), (None, None)]:
            if x0 is not None and not broken(side, x0):
                run += [x0, x1]
            elif run:
                parts.append(veil(line, side, run[0] + .01, run[-1] - .01, lambda share, s: .92 * np.interp(s, [0, .12, .45, .85], [1, .97, .62, 0]), .045))
                run = []
    return parts
