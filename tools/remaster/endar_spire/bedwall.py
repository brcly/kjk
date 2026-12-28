"""The wall behind the beds in the crew quarters of the Endar Spire.

All sizes come from the original room. Only the right half is described here. The left half is its mirror image.
"""
import numpy as np
import paint
from furnishings import MIDDLE, finish
from relief import rounded

WALL = -7.05
RED, TAUPE, PALE, DARK, STEEL = 'rs_wallred', 'rs_walltaupe', 'rs_wallpale', 'rs_walldark', 'rs_wallsteel'
GLOW, SIGNAL = 'rs_tube', 'rs_redlight'
# The opening of the big lamps, and the front of the middle column as (y, z).
OPENING = [(1.47, .16), (4.63, .16), (4.63, .50), (4.56, .78), (4.41, 1.08), (4.24, 1.31), (1.47, 1.31)]
COLUMN = [(-6.44, -.40), (-6.78, .31), (-6.95, .98), (-7.05, 1.70)]


def on_wall(y=WALL):
    return lambda a, b, h: np.stack(np.broadcast_arrays(a, y + h, b), -1)


def loft(outline, profile, texture, place, cap=True, turns=(.5, 0)):
    """Runs a profile of (metres away from the outline, height) round an outline. `cap` closes the middle."""
    p, n = outline
    way = np.r_[0, np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(profile, profile[1:])])]
    on = [p + n * o for o, _ in profile]
    flat = [on[-1] + n * (way[-1] - w) for w in way]
    high = [h for _, h in profile]
    if cap:
        middle = (on[-1].min(0) + on[-1].max(0)) / 2
        half = np.ptp(on[-1], axis=0) / 2
        core = np.clip(on[-1] - middle, -(half - half.min()), half - half.min())
        last = on[-1]
        for size in turns:
            on.append(middle + core + (last - middle - core) * size)
            flat.append(on[-1])
            high.append(high[-1])
    rows, m = len(on), len(p)
    on, flat, high = np.array(on), np.array(flat), np.repeat(high, m)
    a, b = on.reshape(-1, 2).T
    points = place(a, b, high)
    k = (np.arange(rows - 1)[:, None] * m + np.arange(m - 1)).reshape(-1)
    faces = np.concatenate([np.stack([k, k + 1, k + m + 1], -1), np.stack([k, k + m + 1, k + m], -1)])
    c = points[faces]
    faces = faces[np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1) > 1e-10]
    flat = flat.reshape(-1, 2)
    out = place(a, b, high + .01) - points
    part = finish(points, faces, flat, flat, texture, out)
    if cap:
        # The flat middle stays flat, so that the round edge does not bend the light on it.
        part['normals'][-(len(turns) + 1) * m:] = out[-(len(turns) + 1) * m:] / .01
    # Small and narrow parts get more of the light texture, whose texels are 2 cm wide.
    small = np.ptp(p, axis=0).min() if cap else .15
    part['own'] = flat * np.clip(.30 / small, 1, 4)
    return part


def plate(x0, x1, z0, z1, high, texture, place, radius=.02, sunk=0.0):
    """A raised plate with round corners. `sunk` lowers its middle, like a drawer front."""
    e = min(.005, high / 2, radius / 4)
    wide = max(x1 - x0, z1 - z0)
    if wide < .03:                       # A screw.
        return loft(rounded(x0, x1, z0, z1, radius, 1), [(0, 0), (0, high)], texture, place, turns=(0,))
    if min(x1 - x0, z1 - z0) < .03:      # A slot or a handle.
        return loft(rounded(x0, x1, z0, z1, radius, 2), [(0, 0), (-e * .5, high)], texture, place, turns=(0,))
    profile = [(0, 0), (0, high - e), (-e * .3, high - e * .3), (-e, high)]
    if not sunk:
        profile.append((-min(.016, radius * .8), high))
    if sunk:
        # The inner edge stays inside the round corner, or the corner would fold over itself.
        s = min(.035, radius * .9)
        profile += [(-.8 * s, high), (-.9 * s, high - sunk * .3), (-s, high - sunk)]
    part = loft(rounded(x0, x1, z0, z1, radius, 4), profile, texture, place)
    # The sides stand in the dark groove. They and the edge take the light from 16 mm further in, or dark texels
    # would smear over the face.
    m, last = len(part['own']) // (len(profile) + 2), 3 if sunk else 4
    for row in range(last):
        part['own'][row * m:(row + 1) * m] = part['own'][last * m:(last + 1) * m]
    return part


def sheet(x0, x1, z0, z1, texture, place, high=0.0):
    a, b = np.array([x0, x1, x1, x0], float), np.array([z0, z0, z1, z1], float)
    points = place(a, b, np.full(4, high))
    flat = np.stack([a, b], -1)
    return finish(points, np.array([[0, 1, 2], [0, 2, 3]]), flat, flat, texture, place(a, b, np.full(4, high + .01)) - points)


def pipe(a, b, radius, texture, detail=16, glow=False):
    """A straight round pipe from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    t = np.linspace(0, 2 * np.pi, detail + 1)
    away = np.cos(t)[:, None] * u + np.sin(t)[:, None] * v
    points = np.concatenate([a + away * radius, b + away * radius])
    length = np.linalg.norm(b - a)
    flat = np.concatenate([np.stack([np.zeros_like(t), t * radius], -1), np.stack([np.full_like(t, length), t * radius], -1)])
    k, m = np.arange(detail), detail + 1
    faces = np.concatenate([np.stack([k, k + 1, k + m + 1], -1), np.stack([k, k + m + 1, k + m], -1)])
    part = finish(points, faces, flat, flat, texture, np.concatenate([away, away]))
    if glow:
        part.update(lightmap=None, glow=[1] * 3)
        part['uv'] = flat / flat.max(0)
    return part


def soft(points, size=.035, step=.02):
    """The outline of a polygon with its corners rounded off, and the directions away from it."""
    p = np.array(points + points[:1], float)
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = int(way[-1] / step)
    s = np.arange(n) * way[-1] / n
    q = np.stack([np.interp(s, way, p[:, k]) for k in (0, 1)], -1)
    freq = np.fft.fftfreq(n, way[-1] / n)
    q = np.fft.ifft(np.fft.fft(q, axis=0) * np.exp(-2 * (np.pi * freq * size) ** 2)[:, None], axis=0).real
    t = np.roll(q, -1, 0) - np.roll(q, 1, 0)
    out = np.stack([t[:, 1], -t[:, 0]], -1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    return np.concatenate([q, q[:1]]), np.concatenate([out, out[:1]])


def lamps(wall, opening=OPENING, low=(1.42, .11), high=(4.99, 1.36), count=4, centre=(3.0, .74), frame=TAUPE, field=RED):
    """Tubes in a deep recess, and the wall round it from `low` to `high`."""
    outline = soft(opening)
    p, n = outline
    parts = [loft(outline, [(.054, 0), (.044, .012), (.034, .016), (.012, .016), (.004, .013), (0, .008)], frame, wall, cap=False),
             loft(outline, [(0, .008), (-.012, -.10), (-.012, -.115), (-.018, -.115), (-.018, -.130), (-.012, -.130), (-.055, -.40)],
                  frame, wall, cap=False),
             loft(outline, [(-.055, -.40), (-.070, -.40), (-.070, -.44)], STEEL, wall)]
    # The field between the opening and its rectangle.
    low, high, centre = np.array(low), np.array(high), np.array(centre)
    ring = p + n * .050
    d = ring - centre
    with np.errstate(divide='ignore'):
        reach = np.min(np.where(d > 0, (high - centre) / d, np.where(d < 0, (low - centre) / d, 1e9)), axis=1)
    edge = centre + d * reach[:, None]
    for corner in ((low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1])):
        edge[np.linalg.norm(edge - corner, axis=1).argmin()] = corner
    edge[-1] = edge[0]
    m = len(p)
    flat = np.concatenate([ring, edge])
    k = np.arange(m - 1)
    faces = np.concatenate([np.stack([k, k + 1, k + m + 1], -1), np.stack([k, k + m + 1, k + m], -1)])
    points = wall(flat[:, 0], flat[:, 1], np.zeros(len(flat)))
    away = wall(flat[:, 0], flat[:, 1], np.ones(len(flat))) - points
    around = finish(points, faces, flat, flat, field, away)
    around['normals'] = away
    parts.append(around)
    inner = p - n * .075
    bottom, top = inner[:, 1].min() + .02, inner[:, 1].max() - .02
    each = (top - bottom) / count
    at = lambda x, z: wall(np.array([x]), np.array([z]), np.array([-.355]))[0]
    for i in range(count):
        z = bottom + each * (i + .5)
        # The tube ends at the upright sides of the recess.
        near = inner[(np.abs(inner[:, 1] - z) < each * .5) & (np.abs(n[:, 0]) > .5)]
        x0, x1 = near[near[:, 0] < centre[0]][:, 0].max() + .035, near[near[:, 0] > centre[0]][:, 0].min() - .035
        parts.append(pipe(at(x0 + .05, z), at(x1 - .05, z), each * .36, GLOW, 20, glow=True))
        for a, b in ((x0, x0 + .055), (x1 - .055, x1)):
            parts.append(pipe(at(a, z), at(b, z), each * .42, STEEL, 20))
            for x in (a, b):
                parts.append(disc(at(x, z), each * .42, 1 if x == b else -1, STEEL))
    return parts


def disc(at, radius, way, texture, detail=20):
    t = np.linspace(0, 2 * np.pi, detail + 1)[:-1]
    flat = np.concatenate([[[0, 0]], np.stack([np.cos(t), np.sin(t)], -1) * radius])
    points = np.array(at) + np.stack([np.zeros(len(flat)), flat[:, 0], flat[:, 1]], -1)
    k = np.arange(detail)
    faces = np.stack([np.zeros(detail, int), 1 + k, 1 + (k + 1) % detail], -1)
    return finish(points, faces, flat, flat, texture, np.tile([way, 0, 0], (len(flat), 1)))


def fixings(x0, x1, z0, z1, place, inset=.035):
    """A screw in each corner of a panel."""
    return [plate(x - .008, x + .008, z - .008, z + .008, .0025, STEEL, place, .0079) for x in (x0 + inset, x1 - inset) for z in (z0 + inset, z1 - inset)]


def column():
    """The leaning middle column with its upright lamp."""
    parts = []
    # Its side runs down to the floor beside the console and the slope.
    side = [(WALL - .02, -1.29), (-4.90, -1.29), (-5.95, -.865), (-6.385, -.50), (-6.41, -.47)] + COLUMN + [(WALL - .02, 1.70)]
    flat = np.array(side)
    k = np.arange(1, len(side) - 1)
    points = np.stack([np.full(len(side), .579), flat[:, 0], flat[:, 1]], -1)
    parts.append(finish(points, np.stack([np.zeros_like(k), k, k + 1], -1), flat, flat, TAUPE, np.tile([1.0, 0, 0], (len(side), 1))))
    for (y0, z0), (y1, z1), kind in zip(COLUMN, COLUMN[1:], (PALE, PALE, TAUPE)):
        length = np.hypot(y1 - y0, z1 - z0)
        t, n = np.array([y1 - y0, z1 - z0]) / length, np.array([z1 - z0, y0 - y1]) / length

        def place(a, b, h, y0=y0, z0=z0, t=t, n=n):
            return np.stack(np.broadcast_arrays(a, y0 + b * t[0] + h * n[0], z0 + b * t[1] + h * n[1]), -1)

        parts.append(sheet(MIDDLE, .579, 0, length, TAUPE, place))
        if kind == PALE:
            parts.append(plate(-.085, .545, .012, length - .006, .020, PALE, place, .025))

            def above(a, b, h, place=place):
                return place(a, b, h + .020)

            parts += fixings(-.085, .545, .012, length - .006, above)
            parts.append(plate(.30, .50, .09, .20, .006, PALE, above, .012, .003))
        else:
            parts.append(plate(-.265, .545, .02, length - .02, .010, TAUPE, place, .025))
    # A steel strip closes the gap between the console and the column.
    parts.append(sheet(MIDDLE, .575, -6.50, -6.34, STEEL, lambda a, b, h: np.stack([a, b, -.428 + h], -1)))
    # The lamp stands upright in front. It is drawn whole, so it is not mirrored.
    front = on_wall(-6.33)
    lamp = [loft(rounded(-.44, -.12, -.40, .96, .02, 4), [(0, -.62), (0, -.012), (-.004, -.004), (-.012, 0), (-.034, 0), (-.038, -.004), (-.040, -.05)],
                 PALE, front),
            pipe((-.28, -6.365, -.29), (-.28, -6.365, .85), .075, GLOW, 24, glow=True)]
    for a, b in ((-.355, -.285), (.845, .915)):
        lamp.append(pipe((-.28, -6.365, a), (-.28, -6.365, b), .082, STEEL, 24))
    return parts, lamp


def wall():
    """All parts of the wall."""
    on = on_wall()
    parts = [sheet(.57, 4.99, -1.29, -1.10, RED, on, .004)]
    # The pale wall behind the pillows.
    parts.append(sheet(.57, 4.99, -1.10, -.40, DARK, on))
    for a, b in zip((.575, 2.055, 3.535), (2.045, 3.525, 4.985)):
        parts.append(plate(a, b, -1.092, -.41, .014, PALE, on, .018))
        parts += fixings(a, b, -1.092, -.41, on_wall(WALL + .014))
    # The dark red band with its two rows of drawers.
    parts.append(sheet(.57, 4.99, -.40, .11, RED, on, .020))
    band = on_wall(WALL + .020)
    x = .590
    for w in (.26, .55, .26, .55, .26, .55, .26, .55, .26, .55):
        w = min(w, 4.975 - x)
        parts.append(plate(x, x + w, -.095, .085, .012, RED, band, .030, .004))
        if w < .3:
            parts += [plate(x + .06 + k * .034, x + .075 + k * .034, -.045, .035, .009, DARK, band, .006) for k in range(5)]
        else:
            parts.append(plate(x + w / 2 - .055, x + w / 2 + .055, -.018, .008, .013, STEEL, band, .008, .004))
        x += w + .026
    each = (4.985 - .590) / 6
    for i in range(6):
        a, b = .590 + each * i, .590 + each * (i + 1) - .020
        parts.append(plate(a, b, -.380, -.125, .012, RED, band, .035, .004))
        parts.append(plate((a + b) / 2 - .07, (a + b) / 2 + .07, -.180, -.150, .013, STEEL, band, .010, .005))
    # The pale panel with the red signal lights.
    parts.append(sheet(.57, 1.42, .11, 1.36, DARK, on))
    parts.append(plate(.578, 1.412, .118, .735, .016, PALE, on, .025))
    parts.append(plate(.578, 1.412, .745, 1.352, .016, PALE, on, .025))
    face = on_wall(WALL + .016)
    for a, b in ((.118, .735), (.745, 1.352)):
        parts += fixings(.578, 1.412, a, b, face)
        parts += [plate(.64, .78, a + .16 + k * .030, a + .174 + k * .030, .003, DARK, face, .005) for k in range(6)]
        parts.append(plate(1.17, 1.35, b - .15, b - .06, .006, PALE, face, .012, .003))
    for z in (.395, 1.085):
        parts.append(plate(.885, 1.055, z - .062, z + .062, .010, STEEL, face, .014, .006))
        for x in (.942, .998):
            light = plate(x - .021, x + .021, z - .032, z + .032, .009, SIGNAL, face, .006)
            light.update(lightmap=None, glow=[1] * 3)
            parts.append(light)
    parts += lamps(on)
    # The recess with the pipes.
    parts.append(loft(rounded(.615, 4.945, 1.405, 1.655, .012, 3), [(.045, 0), (.045, .010), (.040, .014), (.006, .014), (0, .008), (-.004, -.13)], PALE, on))
    for z, y, r, kind in ((1.440, -.075, .024, STEEL), (1.490, -.060, .016, RED), (1.535, -.070, .022, PALE), (1.583, -.055, .014, STEEL), (1.622, -.075, .020, DARK)):
        parts.append(pipe((.62, WALL + y, z), (4.94, WALL + y, z), r, kind, 14))
    deep = on_wall(WALL - .10)
    for x in np.arange(.95, 4.9, .72):
        parts.append(plate(x, x + .05, 1.412, 1.648, .085, DARK, deep, .006))
    # The wall above it, up to the ceiling.
    parts.append(sheet(MIDDLE, 3.90, 1.70, 2.40, DARK, on))
    parts.append(plate(MIDDLE + .006, 1.795, 1.706, 2.39, .012, PALE, on, .02))
    parts.append(plate(1.807, 3.89, 1.706, 2.39, .012, PALE, on, .02))
    side, lamp = column()
    parts += side
    left = [dict(s, positions=s['positions'] * [-1, 1, 1] + [2 * MIDDLE, 0, 0], normals=s['normals'] * [-1, 1, 1], indices=s['indices'][:, ::-1]) for s in parts]
    return parts + left + lamp


def paints(folder):
    for name, colour, rough, metal, wear, seed in ((RED, (.33, .10, .145), .60, 0, .35, 61), (TAUPE, (.44, .36, .345), .66, 0, .35, 62),
                                                   (PALE, (.56, .635, .70), .56, 0, .40, 63), (DARK, (.085, .095, .115), .62, .2, .3, 64),
                                                   (STEEL, (.34, .37, .40), .46, .7, .4, 65)):
        paint.metal(folder, name, colour, rough, metal, 0, seed, wear=wear + .3, tile_m=1.0)
    paint.tga(f'{folder}/{SIGNAL}.tga', np.ones((16, 16, 1)) * np.array([.85, .10, .05]))
