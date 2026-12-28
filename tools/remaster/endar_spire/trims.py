"""Small blocks that close joints in the crew quarters, and three paints that belong to no other part."""
import numpy as np

import paint
import quarters

DESKS, MIDDLES, BEDS = quarters.SIDES[2], quarters.SIDES[1], quarters.SIDES[0]


def block(texture, low, high, front, bevel=.012):
    """A plain block. `front` is the axis (0, 1, 2) and the way (-1, 1) in which its bevelled face looks."""
    axis, way = front
    low, high = np.array(low, float), np.array(high, float)
    across = [k for k in range(3) if k != axis]
    face, back = (high[axis], low[axis]) if way > 0 else (low[axis], high[axis])

    def ring(at, inset):
        q = np.zeros((4, 3))
        q[:, axis] = at
        for i, corner in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            for k, far in zip(across, corner):
                q[i, k] = high[k] - inset if far else low[k] + inset
        return q

    rings = ring(back, 0), ring(face - way * bevel, 0), ring(face, bevel)
    quads = [rings[2]] + [np.array([a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]])
                          for a, b in zip(rings, rings[1:]) for i in range(4)]
    points, normals, uv, faces = [], [], [], []
    middle = (low + high) / 2
    for q in quads:
        n = np.cross(q[1] - q[0], q[2] - q[0])
        n /= np.linalg.norm(n)
        if n @ (q.mean(0) - middle) < 0:
            q, n = q[::-1], -n
        first = len(points)
        faces += [[first, first + 1, first + 2], [first, first + 2, first + 3]]
        points += list(q)
        normals += [n] * 4
        uv += [np.delete(p, abs(n).argmax()) for p in q]
    return dict(texture=texture, lightmap=True, positions=np.array(points), normals=np.array(normals), uv=np.array(uv), indices=np.array(faces))


def beam():
    """The panels under the box over the door. The original only paints their joints and slots."""
    # Where each panel starts and ends, and where a second joint divides it.
    rows = [(-4.488, -3.665, .5), (-3.655, -2.815, 0), (-2.805, -1.965, 0), (-1.955, -1.01, .35), (-1.0, .215, .62), (.225, 1.422, .5)]
    a, b = 3.891, 4.441
    out = []
    for y0, y1, cut in rows:
        joint = a + cut * (b - a)
        for x0, x1 in [(a, joint - .005), (joint + .005, b)] if cut else [(a, b)]:
            out.append(block('rs_beam', (x0, y0, 1.690), (x1, y1, 1.72), (2, -1), .004))
    slots = [(4.02, -4.1, .016, .16), (4.05, -4.1, .016, .16), (4.30, -3.2, .014, .30), (4.04, -2.4, .016, .14),
             (4.07, -2.4, .016, .14), (4.28, -1.45, .016, .22), (4.31, -1.45, .016, .22), (4.06, -.4, .014, .34),
             (4.34, .70, .016, .16), (4.31, .70, .016, .16), (4.02, 1.05, .014, .26)]
    for x, y, wide, long in slots:
        out.append(block('rs_iron', (x - wide / 2, y - long / 2, 1.6885), (x + wide / 2, y + long / 2, 1.70), (2, -1), .001))
    return out


def strips():
    """The red strips round the door, and the metal that closes the joints between the walls, the arches and the ceiling."""
    down, left, front = (2, -1), (0, -1), (1, -1)
    out = [block('rs_archred', (3.755, -4.50, 1.692), (3.882, -3.675, 1.90), down, .008),
           block('rs_archred', (3.755, -1.945, 1.692), (3.882, 1.432, 1.90), down, .008),
           block('rs_archred', (3.868, 1.418, -1.365), (5.04, 1.475, -1.094), front, .006)]
    # Over the ends of the side walls.
    out += [block('rs_iron', (x0, a, 1.716), (x1, b, 1.83), down, .001) for a, b in (MIDDLES, DESKS) for x0, x1 in ((-4.302, -4.268), (3.708, 3.742))]
    out += [block('rs_baypale', (x0, y - .06, 1.735), (x1, y + .06, 1.83), down, .004) for y in (-.235, 4.865) for x0, x1 in ((-4.27, -4.20), (3.64, 3.71))]
    # Over the lockers on the right, and in the corner beside the right bed.
    out += [block('rs_iron', (4.838, 3.152, .40), (4.97, 6.538, .468), left, .004),
            block('rs_iron', (4.972, -4.510, -1.09), (5.02, -4.488, 1.69), left, .002),
            block('rs_iron', (4.385, -4.515, 1.692), (5.02, -4.465, 1.74), down, .002),
            block('rs_iron', (4.962, -7.036, 1.673), (5.02, -4.512, 1.725), left, .004)]
    # Where the step under an arch meets the floor of the bay beside it.
    for x0, x1, y, way in ((-5.66, -4.466, -1.95, 1), (-5.66, -4.466, 1.43, -1), (-5.66, -4.466, 3.15, 1), (-5.66, -4.466, 6.54, -1),
                           (3.906, 5.10, 3.15, 1), (3.906, 5.10, 6.54, -1)):
        out.append(block('rs_alloy', (x0, min(y, y + way * .093), -1.165), (x1, max(y, y + way * .093), -1.0935), (2, 1), .004))
    # Behind the feet of the lockers.
    out += [block('rs_iron', (-5.66, a, -1.165), (-5.545, b, -1.09), (0, 1), .004) for a, b in (BEDS, MIDDLES, DESKS)]
    return out + [block('rs_iron', (4.985, 3.16, -1.165), (5.10, 6.53, -1.09), left, .004)]


def grid(wide, high, side=1024):
    """The places of the pixels of a picture in metres."""
    at = (np.arange(side) + .5) / side
    return np.meshgrid(at * wide, at * high)


def worn_paint(folder, side=1024, name='rs_worn', base=(.70, .74, .75)):
    """The pale enamel of the lockers, with dirt, dull patches and scratches down to the metal."""
    big, middle, fine = paint.noise(side, 5, 201), paint.noise(side, 24, 202), paint.noise(side, 280, 203)
    wipe = paint.noise(side, 60, 204, stretch=5)
    rng = np.random.default_rng(7)
    scratch = np.zeros((side, side))
    for _ in range(70):
        x, y = rng.uniform(0, side, 2)
        a = rng.normal(0, .5) + (np.pi / 2 if rng.random() < .3 else 0)
        long = rng.uniform(8, 45)
        s = np.linspace(-long, long, int(long * 2))
        px, py = (x + s * np.cos(a)).astype(int) % side, (y + s * np.sin(a)).astype(int) % side
        scratch[py, px] = np.maximum(scratch[py, px], rng.uniform(.3, 1) * (1 - abs(s) / long))
    dirt = np.clip((.55 * big + .45 * middle - .46) * 2.2, 0, 1) * .20
    tone = 1 - .20 * dirt + .06 * (wipe - .5) + .06 * (fine - .5)
    colour = np.array(base) * tone[..., None] * (1 - dirt[..., None] * np.array([.0, .02, .05]))
    colour = colour + (scratch * .22)[..., None]
    paint.tile(folder, name, (1, 1), colour, .0004 * middle - .0002 * scratch,
               .46 + .26 * dirt + .14 * (middle - .5) - .12 * scratch, metal=.5 * scratch, cavity=1 - .15 * dirt)


def slope_paint(folder, side=1024):
    """The plate between the beds, 1.68 m wide and 1.18 m long.

    It has a frame, three service panels with screws, a vent, and shoe marks at the foot.
    """
    wide, long = 1.676, 1.176
    u, v = grid(wide, long, side)
    texel = wide / side
    height, dark = np.zeros((side, side)), np.zeros((side, side))
    panels = ((.36, .25), (.838, .18), (1.316, .25))  # The middle and half the width of each service panel.
    for x, y, w, h, cut in ((.838, .588, .79, .54, .05), (.36, .66, .25, .38, .04), (.838, .66, .18, .38, .03),
                            (1.316, .66, .25, .38, .04), (.838, .155, .70, .07, .02)):
        e = abs(paint.slab(u - x, v - y, w, h, cut))
        height = np.minimum(height, -.0025 * np.clip(1 - e / .005, 0, 1))
        dark = np.maximum(dark, .62 * np.clip(1 - e / .0035, 0, 1) + .14 * np.clip(1 - e / .022, 0, 1))
    for k in range(9):
        slot = paint.cover(paint.slab(u - .838, v - (.46 + k * .05), .12, .011, .008), texel * 1.5)
        height = height - .004 * slot
        dark = np.maximum(dark, .80 * slot)
    for x, w in panels:
        for way in (-1, 1):
            for y in (.32, 1.0):
                a, b = u - x - way * (w - .035), v - y
                d = np.hypot(a, b)
                height = height + .0010 * paint.cover(d - .010, texel)
                dark = np.maximum(dark, .45 * np.clip(1 - abs(d - .0105) / .0025, 0, 1) + .5 * paint.cover(paint.slab(a, b, .006, .0015), texel))
    big, middle, fine = paint.noise(side, 5, 301), paint.noise(side, 26, 302), paint.noise(side, 300, 303)
    brushed = paint.noise(side, 90, 304, stretch=8)
    foot = np.clip(1 - v / .55, 0, 1) ** 1.5
    dirt = np.clip((.5 * big + .5 * middle - .50 + .34 * foot) * 1.2, 0, 1) * .6
    rng = np.random.default_rng(31)
    scuff = np.zeros((side, side))
    for _ in range(60):
        cx, cy = rng.uniform(.05, 1.62), abs(rng.normal(0, .30))
        a, l = rng.normal(0, .45), rng.uniform(.02, .10)
        x = (u - cx) * np.cos(a) + (v - cy) * np.sin(a)
        y = -(u - cx) * np.sin(a) + (v - cy) * np.cos(a)
        scuff = np.maximum(scuff, rng.uniform(.25, .8) * np.clip(1 - abs(x) / l, 0, 1) * np.clip(1 - abs(y) / rng.uniform(.0015, .004), 0, 1))
    tone = 1 + .07 * (brushed - .5) + .05 * (fine - .5) - .20 * dirt
    colour = np.array([.76, .79, .80]) * (tone * (1 - dark) * (1 - .30 * scuff))[..., None]
    paint.tile(folder, 'rs_slope', (wide, long), colour, height + .00012 * brushed,
               .50 + .24 * dirt + .10 * (middle - .5), metal=.05, cavity=1 - .5 * dark)


def plate_paint(folder, side=1024):
    """The pale floor plates. They have rough paint in small raised dots, which is worn off where people walk."""
    size = .5
    u, v = grid(size, size, side)
    step = size / 20
    row = np.floor(v / step)
    r = np.hypot((u + .5 * step * (row % 2)) % step - step / 2, v % step - step / 2)
    dot = np.clip(1 - r / .0065, 0, 1) ** .6
    big, middle, fine = paint.noise(side, 4, 401), paint.noise(side, 18, 402), paint.noise(side, 260, 403)
    worn = np.clip((.8 * big + .2 * middle - .40) * 1.6, 0, 1)
    tone = 1 - .05 * worn + .05 * (fine - .5) - .10 * np.clip(1 - abs(r - .0075) / .002, 0, 1)
    paint.tile(folder, 'rs_inlay', (size, size), np.array([.62, .67, .72]) * tone[..., None],
               .0011 * dot * (1 - .5 * worn), .62 + .14 * worn - .10 * dot, cavity=1 - .12 * worn)


def lamp_paints(folder):
    """The glass of the lamps, and the black gaps between the slats."""
    paint.tga(folder / 'rs_shade.tga', np.full((8, 8, 3), .02))
    paint.lamp(folder, 'rs_doorlamp', (.95, .52, .06))
    paint.lamp(folder, 'rs_archglow', (.36, .36, .36))
    paint.tga(folder / 'rs_archglow_rm.tga', np.ones((16, 16, 4)) * [.98, 0, 1, 1])
    paint.lamp(folder, 'rs_tube', (.93, .98, 1))
    # The tubes behind the beds look as bright, but light the room less, because three quarters of their picture are black.
    glass = paint.read(folder / 'rs_tube.tga')
    dark = np.zeros_like(glass)
    dark[:len(dark) // 2, :len(dark) // 2] = glass[::2, ::2]
    paint.tga(folder / 'rs_tubesoft.tga', dark)


def paints(folder):
    lamp_paints(folder)
    worn_paint(folder)
    slope_paint(folder)
    plate_paint(folder)
