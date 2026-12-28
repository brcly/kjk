"""The two curved sofas and the bedding in the crew quarters of the Endar Spire.

Each sofa is a quarter of a ring, measured from the original room. Places on it are given as
an angle in degrees, a radius in metres and a height in metres.
"""
import numpy as np
import paint
from relief import rounded

CENTRE = (.22, 1.68)
MIDDLE = -.28  # The left sofa is the mirror image of the right one at this x.
ENDS = (4.0, 18.0, 35.95, 53.85, 71.7, 86.0)  # The gaps between the cushions.
GAP = .006  # Half the width of a gap, in metres.


def ring(angle, radius, z):
    a = np.radians(angle)
    return np.stack(np.broadcast_arrays(CENTRE[0] + radius * np.cos(a), CENTRE[1] + radius * np.sin(a), z), -1)


def finish(points, faces, uv, flat, texture, out):
    """Adds the normals. `out` is a point inside the part, or a direction for each vertex."""
    c = points[faces]
    n = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
    if (n * (out[faces].mean(1))).sum() < 0:
        faces, n = faces[:, ::-1], -n
    normals = np.zeros_like(points)
    # Vertices at the same place share a normal, so that no seam shows.
    _, same = np.unique(points.round(5), axis=0, return_inverse=True)
    same = same.reshape(-1)
    total = np.zeros((same.max() + 1, 3))
    for k in range(3):
        np.add.at(total, same[faces[:, k]], n)
    normals = total[same]
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    return dict(texture=texture, lightmap='x', positions=points, normals=normals, uv=uv, indices=faces, own=flat)


def cushion(place, wide, long, thick, crown, texture, edge=.032, corner=.05, hollow=0.0,
            rings=7, straight=6, tile=None):
    """A soft cushion. `place(a, b, h)` puts it into the room. a and b lie in its face and h points out of it.

    With `tile` the paint repeats after that many metres.
    Without it, the paint covers the cushion once.

    The light texture and the paint follow the surface outwards from the middle, so the
    cushion has no seam in either of them.
    """
    A, B = wide / 2 - edge, long / 2 - edge
    c = min(corner, A, B)
    turn = np.linspace(0, np.pi / 2, 6)
    outline, way = [], []
    for sx, sy, start in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
        a = turn + start * np.pi / 2
        corner_points = np.stack([sx * (A - c) + c * np.cos(a), sy * (B - c) + c * np.sin(a)], -1)
        outline.append(corner_points)
        way.append(np.stack([np.cos(a), np.sin(a)], -1))
    # Points along the straight sides let the cushion bend with the ring.
    line, face = [], []
    for k in range(4):
        line += list(outline[k])
        face += list(way[k])
        for w in np.linspace(0, 1, straight + 2)[1:-1]:
            line.append(outline[k][-1] * (1 - w) + outline[(k + 1) % 4][0] * w)
            face.append(way[k][-1])
    line, face = np.array(line), np.array(face)
    count = len(line)
    at, height, flat = [], [], []
    for m in np.linspace(0, 1, rings + 1)[1:]:
        at.append(line * m)
        flat.append(line * m)
        height.append(np.zeros(count))
    for a in np.radians((18, 36, 54, 74, 94)):
        at.append(line + face * edge * np.sin(a))
        flat.append(line + face * edge * a)
        height.append(np.full(count, -edge * (1 - np.cos(a))))
    side = max(thick - edge, .004)
    for d in (.5, 1.0):
        at.append(line + face * (edge - .004 * d))
        flat.append(line + face * (edge * np.radians(94) + side * d))
        height.append(np.full(count, -edge - side * d))
    at = np.concatenate([[[0, 0]], *at])
    flat = np.concatenate([[[0, 0]], *flat])
    height = np.concatenate([[0], *height])
    x, y = np.clip(at[:, 0] / (A + edge), -1, 1), np.clip(at[:, 1] / (B + edge), -1, 1)
    height = height + crown * (1 - x ** 4) * (1 - y ** 4) - hollow * np.exp(-(x ** 2 + y ** 2) * 3)
    faces = [[0, 1 + k, 1 + (k + 1) % count] for k in range(count)]
    for r in range((len(at) - 1) // count - 1):
        i, o = 1 + r * count, 1 + (r + 1) * count
        for k in range(count):
            n = (k + 1) % count
            faces += [[i + k, o + k, o + n], [i + k, o + n, i + n]]
    points = place(at[:, 0], at[:, 1], height)
    out = place(at[:, 0], at[:, 1], height + .01) - points
    half = np.abs(flat).max(0)
    uv = flat / tile if tile else flat / half / 2 + .5
    return finish(points, np.array(faces), uv, flat, texture, out)


def swept(profile, texture, low=2.4, high=87.6, steps=48, tile=1.0):
    """A profile of (radius, height) points, drawn along the ring. Corners in the profile stay sharp.

    The outside is on the left of the way from one point to the next.
    """
    profile = np.array(profile, float)
    parts = []
    angles = np.linspace(low, high, steps + 1)
    for p, q in zip(profile, profile[1:]):
        mid = (p[0] + q[0]) / 2
        r = np.repeat([p[0], q[0]], steps + 1)
        z = np.repeat([p[1], q[1]], steps + 1)
        a = np.tile(angles, 2)
        length = np.hypot(*(q - p))
        flat = np.stack([np.radians(a) * mid, np.repeat([0, length], steps + 1)], -1)
        k = np.arange(steps)
        faces = np.concatenate([np.stack([k, k + 1, k + steps + 2], -1), np.stack([k, k + steps + 2, k + steps + 1], -1)])
        points = ring(a, r, z)
        n = np.array([-(q - p)[1], (q - p)[0]])
        out = ring(a, r + n[0], z + n[1]) - points
        parts.append(finish(points, faces, flat / tile, flat, texture, out))
    return parts


def sofa():
    """The parts of the right sofa."""
    parts = []
    # The body lies behind the cushions, so only its gaps and edges show.
    body = [(1.43, -1.20), (1.43, -.885), (1.965, -.885), (2.10, -.36), (2.215, -.36), (2.215, -1.20)]
    parts += swept(body, 'rs_iron')
    parts += swept([(1.47, -1.31), (1.47, -1.19), (2.19, -1.19), (2.19, -1.31)], 'rs_seal', 5.5, 84.5)
    for low, high in zip(ENDS, ENDS[1:]):
        middle, half = np.radians((low + high) / 2), np.radians(high - low) / 2

        def angle(a, wide, radius):
            """The gap beside a cushion has the same width at every radius."""
            return np.degrees(middle + a / (wide / 2) * (half - GAP / radius))

        w = 2 * half * 1.665
        parts.append(cushion(lambda a, b, h: ring(angle(a, w, 1.665 + b), 1.665 + b, -.775 + h),
                             w, .60, .10, .030, 'rs_cushion', edge=.042, corner=.06, hollow=.010))
        # The back leans by 14 degrees, like the original's.
        lean = np.radians(14)
        wb = 2 * half * 2.0

        def back(a, b, h, wb=wb, lean=lean):
            r = 1.958 + b * np.sin(lean) - h * np.cos(lean)
            return ring(angle(a, wb, r), r, -.555 + b * np.cos(lean) + h * np.sin(lean))

        parts.append(cushion(back, wb, .50, .085, .034, 'rs_cushion', edge=.040, corner=.06))
        wf = 2 * half * 1.40
        parts.append(cushion(lambda a, b, h: ring(angle(a, wf, 1.4), 1.402 - h, -1.045 + b),
                             wf, .27, .03, .006, 'rs_cushion', edge=.016, corner=.03))
        # The outer panels at both ends reach behind the end pieces.
        first, last = low if low > ENDS[0] else 1.8, high if high < ENDS[-1] else 88.2
        centre, reach = np.radians((first + last) / 2), np.radians(last - first) / 2
        wo = 2 * reach * 2.24
        parts.append(cushion(lambda a, b, h: ring(np.degrees(centre + a / (wo / 2) * (reach - GAP / 2.24)), 2.236 + h, -.785 + b),
                             wo, .80, .03, .008, 'rs_cushion', edge=.018, corner=.04))
    # The padded roll along the top hides the upper edge of the back cushions.
    low, high = 1.7, 88.3
    around = np.linspace(0, 2 * np.pi, 25)
    angles = np.linspace(low, high, 81)
    a, t = np.meshgrid(angles, around, indexing='ij')
    soft = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .7, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .7
    dip = np.zeros_like(a)
    for end in ENDS[1:-1]:
        dip = np.maximum(dip, np.exp(-(np.radians(a - end) * 2.16 / .007) ** 2))
    r = 2.160 + (.090 - .005 * dip) * soft[0]
    z = -.322 + (.045 - .005 * dip) * soft[1]
    points = ring(a, r, z).reshape(-1, 3)
    way = (ring(a, r + soft[0], z + soft[1]) - ring(a, r, z)).reshape(-1, 3)
    along = np.concatenate([[0], np.cumsum(np.hypot(np.diff(r[0]), np.diff(z[0])))])
    flat = np.stack([np.radians(a) * 2.16, np.broadcast_to(along, a.shape)], -1).reshape(-1, 2)
    n = len(around)
    i = (np.arange(len(angles) - 1)[:, None] * n + np.arange(n - 1)).reshape(-1)
    faces = np.concatenate([np.stack([i, i + n, i + n + 1], -1), np.stack([i, i + n + 1, i + 1], -1)])
    parts.append(finish(points, faces, flat / .5, flat, 'rs_leather', way))
    return parts


def smooth(q, turns=2):
    """Takes the smallest ripples out of a cloth. Its edges stay in place."""
    for _ in range(turns):
        q = q.copy()
        q[1:-1, 1:-1] = q[1:-1, 1:-1] / 2 + (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 8
    return q


def surface(q, flat, texture, tile, away=(0, 0, 1)):
    """A grid of points in rows as a part."""
    n, m = q.shape[:2]
    k = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).reshape(-1)
    faces = np.concatenate([np.stack([k, k + 1, k + m + 1], -1), np.stack([k, k + m + 1, k + m], -1)])
    flat = flat.reshape(-1, 2)
    return finish(q.reshape(-1, 3), faces, flat / tile, flat, texture, np.tile(np.array(away, float), (n * m, 1)))


def outward(q):
    """The direction away from a cloth at each of its points."""
    n = np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0))
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    return n * np.sign(n[..., 2:].mean())


def frame():
    """The moulded shell of the right bed. The mattress lies in a well in it."""
    outer, away = rounded(-.85, .85, -1.625, 1.625, .20, 10)
    inner = outer.copy()
    # Both outlines have the same number of points, so that lines run from one to the other.
    corner = np.clip(outer, [-.65, -1.425], [.65, 1.425])
    inner = corner / [.65, 1.425] * [.665, 1.285] + (outer - corner) / .20 * .10 + [0, -.0625]
    rows = [(outer, 0, -1.000), (outer, 0, -.822), (outer - away * .004, .012, -.805), (outer - away * .014, .025, -.791), (outer - away * .030, .042, -.783)]
    start = outer - away * .030
    for t, z in ((.40, -.779), (.415, -.784), (.445, -.784), (.46, -.779), (.88, -.777), (.96, -.779), (1, -.787)):
        rows.append((start * (1 - t) + inner * t, None, z))
    for z in (-.80, -.93):
        rows.append((inner, None, z))
    points, flat = [], []
    for k, (line, _, z) in enumerate(rows):
        points.append(np.column_stack([line, np.full(len(line), z)]))
        drop = {0: .21, 1: .03, 2: .012, 3: .002}.get(k, 0)
        deep = {len(rows) - 2: .013, len(rows) - 1: .143}.get(k, 0)
        flat.append(line + away * (drop - deep))
    points = np.array(points) + [1.63, -5.355, 0]
    n, m = points.shape[:2]
    way = np.array([away] * n)
    out = np.dstack([way * np.array([1, 1, .9, .6, .2] + [0] * (n - 7) + [-1, -1])[:, None, None], np.array([0, 0, .4, .8, 1] + [1] * (n - 7) + [0, 0])[:, None] * np.ones((n, m))])
    part = surface(points, np.array(flat), 'rs_shell', 1.0)
    c = part['positions'][part['indices']]
    face = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
    if (face * out.reshape(-1, 3)[part['indices']].mean(1)).sum() < 0:
        part['indices'], part['normals'] = part['indices'][:, ::-1], -part['normals']
    return part


def tucked(q):
    """Keeps the hanging edge of a blanket inside the well of the frame."""
    at = q[..., :2]
    core = np.clip(at, [-.655, -1.275], [.655, 1.275])
    off = at - core
    far = np.linalg.norm(off, axis=-1, keepdims=True)
    held = core + off * np.minimum(1, .098 / np.maximum(far, 1e-9))
    low = np.clip((-.004 - q[..., 2:]) / .02, 0, 1)
    return np.concatenate([q[..., :2] * (1 - low) + held * low, q[..., 2:]], -1)


def fold_paint(folder, name, simulated, colour=(.265, .285, .32), side=1024):
    """The paint of one blanket. The folds of the simulation are light on their backs and dark in their valleys.

    The baked light is too coarse for folds of this size.
    """
    from PIL import Image
    q = smooth(np.load(simulated)['blanket|p'])
    z = np.clip(q[..., 2], -.03, None)

    def blur(a, size):
        n = int(3 * size) + 1
        w = np.exp(-.5 * (np.arange(-n, n + 1) / size) ** 2)
        for axis in (0, 1):
            pad = [(n, n) if k == axis else (0, 0) for k in (0, 1)]
            a = np.apply_along_axis(np.convolve, axis, np.pad(a, pad, 'edge'), w / w.sum(), 'valid')
        return a

    back = np.tanh((z - blur(z, 6)) / .006)
    slope = np.tanh(outward(q)[..., 1] / .35)
    shade = blur(.30 * back + .22 * slope, .7)
    shade = np.asarray(Image.fromarray(shade.astype('f4')).resize((side, side), Image.BICUBIC))
    threads = np.sin(np.arange(side) * 2 * np.pi * 256 / side)
    cloth = .5 + .25 * (threads[None] + threads[:, None])
    grain, big = paint.noise(side, 260, 521), paint.noise(side, 6, 522)
    tone = (1 + shade) * (1 + .12 * (cloth - .5) + .08 * (grain - .5) + .10 * (big - .5))
    paint.tile(folder, name, (1.61, 2.04), np.array(colour) * tone[..., None], .0003 * cloth + .0002 * grain, 1.0, cavity=.6)


def bedding(simulated, name):
    """The right bed. `simulated` is what bedding_sim.py wrote, and `name` is the paint of the blanket."""
    d = np.load(simulated)
    top = np.array([1.63, -5.42, -.742])  # The middle of the mattress.
    blanket = tucked(smooth(d['blanket|p']))
    pillow = smooth(d['pillow|p'], 1)
    away = outward(blanket)
    # A second ground just under the rim closes the well at the corners, where the blanket is pulled in.
    ground = np.array([1.63, -5.4175, -.799])
    parts = [frame(), cushion(lambda a, b, h: np.stack([a, b, h], -1) + ground, 1.526, 2.766, .05, .0, 'rs_shell', edge=.004, corner=.095, tile=1.0),
             cushion(lambda a, b, h: np.stack([a, b, h], -1) + top, 1.44, 2.68, .14, .0, 'rs_mattress', edge=.045, corner=.06, tile=.5),
             surface(pillow + top, d['pillow|rest'], 'rs_sheet', .5)]
    cover = surface(blanket + top, d['blanket|rest'], name, 1)
    rest = cover['own']
    cover['uv'] = (rest - rest.min(0)) / np.ptp(rest, axis=0)
    parts.append(cover)
    # The sheet is turned down over the blanket and follows its folds.
    rows = slice(0, 19)
    band, up, rest = blanket[rows], away[rows], d['blanket|rest'][rows]
    lift = np.full(19, .017)
    lift[[0, 1, -2, -1]] = 0, .012, .012, .0
    slide = np.zeros((19, 1, 3))
    slide[0, 0, 1], slide[-1, 0, 1] = -.004, -.008
    q = band + up * lift[:, None, None] + slide
    under = q[:1] + [0, .01, -.03]
    parts.append(surface(np.concatenate([under, q]) + top, np.concatenate([rest[:1] - [0, .03], rest]), 'rs_sheet', .5))
    return parts


def both(right_bed, left_bed):
    """Both sofas and both beds. The beds take the files that bedding_sim.py wrote."""
    right = sofa()
    left = []
    for s in right + bedding(left_bed, 'rs_woolleft'):
        p, n = s['positions'] * [-1, 1, 1] + [2 * MIDDLE, 0, 0], s['normals'] * [-1, 1, 1]
        left.append(dict(s, positions=p, normals=n, indices=s['indices'][:, ::-1]))
    return right + bedding(right_bed, 'rs_woolright') + left


def paints(folder, colour=(.36, .43, .52)):
    """The fabrics. `rs_cushion` covers one cushion. The others repeat every 50 cm.

    Fabric is as rough as the engine allows, and the blue channel of its `_rm` map takes away part of the shine.
    """
    side = 1024
    big, mid, grain = paint.noise(side, 5, 501), paint.noise(side, 22, 502), paint.noise(side, 260, 503)
    u = (np.arange(side) + .5) / side
    x, y = np.meshgrid(u, u)

    def weave(threads):
        """Threads that cross each other, from 0 (between them) to 1."""
        wave = .5 + .5 * np.sin(np.arange(side) * 2 * np.pi * threads / side)
        step = side // threads
        over = np.add.outer(np.arange(side) // step, np.arange(side) // step) % 2 == 0
        return np.where(over, wave[None], wave[:, None])

    soft = dict(cavity=.60)
    fine = weave(128)
    edge = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    across = np.where(np.minimum(x, 1 - x) < np.minimum(y, 1 - y), y, x)
    worn = np.clip((.6 * big + .4 * mid - .48) * 2, 0, 1)
    for name, seam, size in (('rs_cushion', True, .62), ('rs_leather', False, .5)):
        tone = 1 + .16 * (fine - .5) + .10 * (big - .5) + .08 * (grain - .5) + .08 * worn
        height, thread = .00022 * fine + .0001 * grain, np.zeros((side, side))
        if seam:
            # One seam runs round the face of the cushion.
            groove = np.exp(-((edge - .157) / .0055) ** 2)
            thread = np.clip(1.6 - np.abs(edge - .168) / .0016, 0, 1) * (((across * 62) % 1) < .68)
            height = height - .0016 * groove + .0004 * thread
            tone = tone * (1 - .28 * groove)
        picture = np.array(colour) * tone[..., None]
        picture = picture * (1 - .6 * thread[..., None]) + .6 * np.array([.36, .42, .50]) * thread[..., None]
        paint.tile(folder, name, (size, size), picture, height, 1.0, **soft)
    cloud = np.clip((.6 * big + .4 * mid - .42) * 2.2, 0, 1)
    for name, base, threads, light in (('rs_sheet', (.60, .64, .69), fine, .06),
                                      ('rs_mattress', (.36, .12, .165), fine, .12)):
        tone = 1 + .20 * (threads - .5) + light * (cloud - .35) + .08 * (grain - .5)
        paint.tile(folder, name, (.5, .5), np.array(base) * tone[..., None], .0003 * threads + .0002 * grain, 1.0, **soft)
    paint.metal(folder, 'rs_shell', (.33, .10, .145), .58, 0, 0, 66, wear=.35, tile_m=1.0)
