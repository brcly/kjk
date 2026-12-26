"""Paint a sharper evening sky for Dantooine.

The original's five sky pictures fix the layout: the place of the sun, the
two moons, each bank of cloud, the pink horizon and the flat-topped hills.
Their broad colours are kept. The fine structure of the clouds, the moons,
the hills and the plain below them are drawn new, four times as fine.

Everything is drawn by the direction of view, so the five pictures join.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from dantooine_paint import blur, noise, smooth

NAMES = [f'lda_sky000{i}' for i in range(1, 6)]
SIDE = 2048
# The horizon's row in the original's side pictures.
HORIZON = 270 / 512
SUN = ('lda_sky0002', .789, .581)
# Each moon: its picture, its middle, and its radius in picture widths.
MOONS = ((.1746, .6809, .0365), (.3699, .6195, .0372))
MOON_FACE = 'lda_sky0004'
# Hills on the horizon: picture, middle, half width, height in degrees.
HILLS = (('lda_sky0002', .11, .085, .75), ('lda_sky0002', .42, .080, .95), ('lda_sky0002', .80, .045, .55),
         ('lda_sky0001', .04, .030, .60), ('lda_sky0001', .42, .160, .38), ('lda_sky0001', .95, .060, .45),
         ('lda_sky0003', .45, .120, .30), ('lda_sky0003', .72, .060, .24), ('lda_sky0004', .11, .110, .60),
         ('lda_sky0004', .36, .120, .85), ('lda_sky0004', .78, .100, .62))


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


class Box:
    """The sky's five flat pictures around the eye."""

    def __init__(self, meshes, art):
        self.faces, self.pictures, self.grids = {}, {}, {}
        for mesh in meshes:
            spots, points = mesh['uv'], mesh['points']
            ends = (np.abs(spots - .5) > .495).all(1)
            grid = np.column_stack([spots, np.ones(len(spots))])
            self.faces[mesh['texture']] = np.linalg.lstsq(grid[ends], points[ends], rcond=None)[0]
            # Each picture hangs on a grid of four by four that bulges outwards.
            bulge = np.zeros((5, 5, 3))
            row, column = np.rint(spots[:, 1] * 4).astype(int), np.rint(spots[:, 0] * 4).astype(int)
            bulge[row, column] = points - grid @ self.faces[mesh['texture']]
            self.grids[mesh['texture']] = bulge
        sides = [f for name, f in self.faces.items() if name != NAMES[4]]
        self.eye = np.mean([f[2] + f[0] / 2 for f in sides], 0)
        self.eye[2] = np.mean([f[2][2] + f[1][2] * (1 - HORIZON) for f in sides])
        for name in NAMES:
            picture = np.asarray(Image.open(art / f'{name}.png').convert('RGB'), 'f4')
            if name == MOON_FACE:
                picture = without_moons(picture)
            self.pictures[name] = np.stack([soft(picture[..., c]) for c in range(3)], -1)

    def place(self, name, u, v):
        """The place of a point of a picture."""
        across, up, start = self.faces[name]
        x, y = np.clip(u, 0, 1) * 4, np.clip(v, 0, 1) * 4
        i, j = np.minimum(x.astype(int), 3), np.minimum(y.astype(int), 3)
        fx, fy = (x - i)[..., None], (y - j)[..., None]
        bulge = self.grids[name]
        out = ((bulge[j, i] * (1 - fx) + bulge[j, i + 1] * fx) * (1 - fy)
               + (bulge[j + 1, i] * (1 - fx) + bulge[j + 1, i + 1] * fx) * fy)
        return u[..., None] * across + v[..., None] * up + start + out

    def flat(self, name, ways):
        """Where directions cross a picture's flat frame, and how far away."""
        across, up, start = self.faces[name]
        coded = ways @ np.linalg.inv(np.stack([across, up, start - self.eye], 0))
        far = 1 / np.where(np.abs(coded[:, 2]) < 1e-9, 1e-9, coded[:, 2])
        return coded[:, 0] * far, coded[:, 1] * far, far

    def ways(self, name, side):
        """The direction of every texel of one picture."""
        at = (np.arange(side) + .5) / side
        u, v = np.meshgrid(at, 1 - at)
        return unit(self.place(name, u, v) - self.eye).astype('f4')

    def way(self, name, u, v):
        return unit(self.place(name, np.array(u), np.array(v)) - self.eye)

    def look(self, ways):
        """The original's soft colours along `ways`."""
        flat = ways.reshape(-1, 3).astype('f8')
        out, total = np.zeros_like(flat), np.zeros((len(flat), 1))
        for name in self.faces:
            u, v, far = self.flat(name, flat)
            # Neighbouring pictures fade into each other across their seam.
            miss = np.maximum(np.abs(u - .5), np.abs(v - .5))
            hit = (far > 0) & (miss < .95)
            part = np.clip((.54 - miss[hit]) / .08, 1e-6, 1)[:, None]
            picture = self.pictures[name]
            wide, tall = np.clip(u[hit], 0, 1), np.clip(v[hit], 0, 1)
            p, q = wide, tall
            for _ in range(4):
                now = self.flat(name, self.place(name, p, q) - self.eye)
                p, q = np.clip(p + wide - now[0], 0, 1), np.clip(q + tall - now[1], 0, 1)
            x, y = p * 512 - .5, (1 - q) * 512 - .5
            i, j = np.floor(x).astype(int), np.floor(y).astype(int)
            fx, fy = (x - i)[:, None], (y - j)[:, None]
            take = lambda a, b: picture[np.clip(a, 0, 511), np.clip(b, 0, 511)]
            out[hit] += part * ((take(j, i) * (1 - fx) + take(j, i + 1) * fx) * (1 - fy)
                        + (take(j + 1, i) * (1 - fx) + take(j + 1, i + 1) * fx) * fy)
            total[hit] += part
        if (total == 0).any():
            raise ValueError('The sky has a gap')
        return (out / total).reshape(ways.shape).astype('f4')


def soft(channel):
    """A light blur that does not wrap round the edge."""
    padded = np.pad(channel, 32, mode='edge')
    return blur(padded, 1.3)[32:-32, 32:-32]


def without_moons(picture):
    """Fill the moons with the sky around them."""
    rows, columns = np.indices(picture.shape[:2])
    hide = np.zeros(picture.shape[:2], bool)
    for u, v, radius in MOONS:
        hide |= np.hypot(columns + .5 - u * 512, rows + .5 - (1 - v) * 512) < (radius + .006) * 512
    picture = picture.copy()
    picture[hide] = picture[~hide & (np.abs(rows - 175) < 40) & (columns < 260)].mean(0)
    for _ in range(3000):
        around = (np.roll(picture, 1, 0) + np.roll(picture, -1, 0) + np.roll(picture, 1, 1) + np.roll(picture, -1, 1)) / 4
        picture[hide] = around[hide]
    return picture


class Field:
    """Tiling noise that is read at any place and at any fineness."""

    def __init__(self, rng, scale, power, stretch=(1, 1), side=2048):
        self.levels = [noise(rng, (side, side), scale, power, stretch)]
        while len(self.levels[-1]) > 4:
            a = self.levels[-1]
            self.levels.append((a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4)

    def at(self, x, y, wide):
        """`x` and `y` count tiles. `wide` is what one texel covers of them."""
        level = np.clip(np.log2(np.maximum(wide * len(self.levels[0]), 1)), 0, len(self.levels) - 1.001)
        low = level.astype(int)
        out = np.zeros(x.shape, 'f4')
        for index in range(len(self.levels)):
            for step in (0, 1):
                mine = low + step == index
                if not mine.any():
                    continue
                weight = np.abs(1 - step - (level[mine] - low[mine]))
                a = self.levels[index]
                n = len(a)
                p, q = x[mine] % 1 * n, y[mine] % 1 * n
                i, j = np.floor(p).astype(int), np.floor(q).astype(int)
                fx, fy = p - i, q - j
                value = ((a[j % n, i % n] * (1 - fx) + a[j % n, (i + 1) % n] * fx) * (1 - fy)
                         + (a[(j + 1) % n, i % n] * (1 - fx) + a[(j + 1) % n, (i + 1) % n] * fx) * fy)
                out[mine] += weight * value
        return out


def turned(ways, up, side):
    """Tilt directions by small angles, in degrees."""
    level = unit(np.stack([-ways[..., 1], ways[..., 0], np.full(ways.shape[:2], 1e-6)], -1))
    high = np.cross(ways, level)
    return unit(ways + np.radians(side)[..., None] * level + np.radians(up)[..., None] * high)


def paint(box, name, side, fields):
    ways = box.ways(name, side)
    texel = 1.0 / side
    height = np.degrees(np.arcsin(np.clip(ways[..., 2], -1, 1)))
    yaw = np.degrees(np.arctan2(ways[..., 1], ways[..., 0]))
    sun = box.way(*SUN)
    from_sun = np.degrees(np.arccos(np.clip(ways @ sun, -1, 1)))
    # Clouds lie on a layer overhead, so they grow thin towards the horizon.
    lift = np.maximum(ways[..., 2], 0) + .055
    x, y = ways[..., 0] / lift, ways[..., 1] / lift
    span = texel * 1.6 / lift
    bend, curl, wisps, fine, plain, tufts = fields
    calm = smooth(.4, 3., height) * smooth(.8, 4., from_sun)
    tilt = [(.75 * bend.at(x * .16 + s, y * .16 + s, span * .16) + .30 * curl.at(x * .5 + s, y * .5, span * .5)
             + .09 * fine.at(x * 1.3 + s, y * 1.3, span * 1.3)) * calm for s in (0, .37)]
    thin = np.clip(height / 14, .10, 1)
    colour = box.look(turned(ways, tilt[0] * thin, tilt[1]))
    # What differs from the clear sky at the same height is cloud.
    ring = [box.look(turned(ways, np.zeros_like(height), np.full_like(height, s))) for s in (-24, -12, 12, 24)]
    clear = np.median(np.stack([colour, *ring]), 0)
    cloud = smooth(4, 26, np.abs(colour - clear).mean(-1)) * calm
    bright = smooth(-6, 14, (colour - clear).mean(-1))
    strands = wisps.at(x * .34, y * .34, span * .34) + .55 * fine.at(x * 1.1, y * 1.1, span * 1.1)
    colour = colour * (1 + (.075 * cloud + .012 * calm) * strands)[..., None]
    # Lit edges are warm and the shaded undersides are blue.
    colour += (cloud * np.clip(strands, 0, 2) * bright * 5)[..., None] * np.array([1.2, 1, .6], 'f4')
    # The sun: a small disc with a glow that the thin cloud spreads.
    glow = np.exp(-from_sun / .40)[..., None] * np.array([90, 82, 58], 'f4') \
        + np.exp(-from_sun / 3.2)[..., None] * np.array([18, 12, 4], 'f4')
    colour = colour + glow
    disc = (1 - smooth(.24, .36, from_sun))[..., None]
    colour = colour * (1 - disc) + np.array([255, 250, 226], 'f4') * disc
    if name == MOON_FACE:
        colour = moons(colour, side, fields, cloud)
    return ground(box, colour, ways, height, yaw, from_sun, side, fields)


def moons(colour, side, fields, cloud):
    at = (np.arange(side, dtype='f4') + .5) / side
    u, v = np.meshgrid(at, 1 - at)
    seas, _, _, pits, _, _ = fields
    for index, (mu, mv, radius) in enumerate(MOONS):
        x, y = (u - mu) / radius, (v - mv) / radius
        away = np.hypot(x, y)
        near = away < 1.02
        z = np.sqrt(np.clip(1 - away ** 2, 0, 1))
        light = unit(np.array([(-.93, .30, -.05), (-.90, .36, .02)][index]))
        rough = np.zeros_like(x)
        wide = np.full(near.sum(), 1 / side / radius * .11)
        rough[near] = pits.at(x[near] * .11 + index * .4, y[near] * .11, wide)
        maria = np.zeros_like(x)
        maria[near] = seas.at(x[near] * .10 + index * .3, y[near] * .10, wide)
        lit = np.clip((x * light[0] + y * light[1] + z * light[2] + .035 * rough) * 1.25, 0, 1) ** .8
        rim = 1 - smooth(1 - 1.5 / side / radius, 1 + 1.5 / side / radius, away)
        face = lit * (1 - .22 * smooth(-.2, 1.2, maria) + .06 * rough) * rim * (1 - .75 * cloud)
        colour = colour + face[..., None] * np.array([46, 45, 44], 'f4') * (.35 + .65 * smooth(-1.1, .5, y))[..., None]
    return colour


def ground(box, colour, ways, height, yaw, from_sun, side, fields):
    """The far hills and the rolling plain, in the haze of the evening."""
    _, curl, _, fine, plain, tufts = fields
    pixel = 62 / side
    flat = np.stack([ways[..., 0], ways[..., 1], np.full(height.shape, np.sin(np.radians(1.7)))], -1)
    haze = box.look(unit(flat))
    # Below the clouds only the smooth colour of the horizon stays.
    low = 1 - smooth(1.0, 2.2, height)
    rise = np.clip(height / 1.7, 0, 1)[..., None]
    base = haze * (.90 + .10 * rise) * np.array([.98, .95, 1.0], 'f4')
    colour = colour * (1 - low[..., None]) + base * low[..., None]
    line_ = np.full(yaw.shape, -.2, 'f4')
    turn = yaw / 360
    rough = curl.at(turn * 3, np.full_like(turn, .2), np.full_like(turn, pixel / 360 * 3))
    crag = fine.at(turn * 6, np.full_like(turn, .7), np.full_like(turn, pixel / 360 * 6))
    for face, u, half, tall in HILLS:
        middle = box.way(face, u, 1 - HORIZON)
        middle = np.degrees(np.arctan2(middle[1], middle[0]))
        off = np.abs((yaw - middle + 180) % 360 - 180) / (half * 90)
        # Flat tops with worn shoulders.
        shape = (1 - smooth(.35, 1., off + .06 * rough)) * tall * (1 + .05 * rough + .012 * crag)
        line_ = np.maximum(line_, shape)
    line_ = np.maximum(line_, .10 + .05 * rough)
    hill = 1 - smooth(line_ - pixel / 2, line_ + pixel / 2, height)
    stripe = tufts.at(turn * 9, height * .12, np.full_like(turn, pixel / 360 * 9))
    side_lit = np.clip(from_sun / 120, 0, 1)
    tone = base * np.array([.62, .60, .82], 'f4') * (1 + .05 * stripe * (height > 0) + .05 * crag * side_lit)[..., None]
    fade = np.clip(height / np.maximum(line_, .15), 0, 1)[..., None]
    tone = tone * (.55 + .45 * fade) + base * (.45 - .45 * fade)
    colour = colour * (1 - hill[..., None]) + tone * hill[..., None]
    # The plain, as seen from 30 metres above it.
    below = np.maximum(-height, .02)
    far = 30 / np.tan(np.radians(below))
    x, y = far * ways[..., 0], far * ways[..., 1]
    deep = np.radians(pixel) * far * np.clip(far / 30, 1, 14)
    patches = plain.at(x / 9000, y / 9000, deep / 9000)
    swell = curl.at(x / 5200 + .3, y / 5200, deep / 5200)
    brush = tufts.at(x / 420, y / 420, deep / 420)
    gold, green, russet = (np.array(c, 'f4') for c in ((122, 95, 52), (100, 84, 48), (112, 78, 52)))
    mix = smooth(-.5, 1.4, patches)[..., None]
    land = gold * (1 - mix) + green * mix
    warm = smooth(.5, 1.6, swell)[..., None] * .55
    land = land * (1 - warm) + russet * warm
    land = land * (1 + .10 * swell + .13 * brush - .10 * patches)[..., None]
    land = land * np.array([1.08, .98, .94], 'f4')
    land = land * (1 + .22 * np.exp(-from_sun / 25))[..., None]
    air = (1 - np.exp(-far / 2600))[..., None] * .92
    land = land * (1 - air) + base * .98 * air
    seen = smooth(-pixel, 0, -height)[..., None]
    return colour * (1 - seen) + land * seen


def paint_all(meshes, art, out):
    rng = np.random.default_rng(1600)
    box = Box(meshes, art)
    fields = (Field(rng, 3, 1.7), Field(rng, 5, 1.5), Field(rng, 5, 1.35, (1, .45)), Field(rng, 8, 1.15),
              Field(rng, 5, 1.5), Field(rng, 40, .9))
    for name in NAMES:
        side = SIDE // 2 if name == NAMES[4] else SIDE
        colour = paint(box, name, side, fields)
        # A little grain hides the steps between the 256 levels.
        colour = colour + rng.uniform(-.5, .5, colour.shape)
        Image.fromarray(np.rint(np.clip(colour, 0, 255)).astype('u1')).save(out / f"{name.replace('lda_sky000', 'dr_sky')}.tga")
        print('painted', name, flush=True)


# The directions of a cube map's six faces: ahead, to the right and down.
CUBE = (((1, 0, 0), (0, 0, -1), (0, -1, 0)), ((-1, 0, 0), (0, 0, 1), (0, -1, 0)), ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
        ((0, -1, 0), (1, 0, 0), (0, 0, -1)), ((0, 0, 1), (1, 0, 0), (0, -1, 0)), ((0, 0, -1), (-1, 0, 0), (0, -1, 0)))


def mirror(meshes, art, out, side=256):
    """The sky as a cube map, which the river reflects, and the river's own
    settings."""
    box = Box(meshes, art)
    at = (np.arange(side) + .5) / side * 2 - 1
    x, y = np.meshgrid(at, at)
    faces = []
    for ahead, right, down in np.array(CUBE, 'f4'):
        ways = unit(ahead + x[..., None] * right + y[..., None] * down)
        # Below the horizon the map repeats the horizon.
        ways[..., 2] = np.maximum(ways[..., 2], .02)
        faces.append(box.look(unit(ways)))
    # Classic lighting blends the picture by its alpha. The river's shader
    # does not read the alpha.
    sky = np.concatenate(faces)
    sky = np.dstack([sky, np.full(sky.shape[:2], 115)])
    Image.fromarray(np.rint(np.clip(sky, 0, 255)).astype('u1')).save(out / 'dr_watersky.tga')
    (out / 'dr_watersky.txi').write_text('cube 1\n')
    Image.new('RGB', (64, 64), (60, 80, 80)).save(out / 'dr_water.tga')
    (out / 'dr_water.txi').write_text('wateralpha 0.75\nbumpyshinytexture dr_watersky\nbumpmaptexture lda_water03b\nriverflow 0.9\n')
    Image.new('RGB', (64, 64), (190, 200, 200)).save(out / 'dr_fall.tga')
    (out / 'dr_fall.txi').write_text('wateralpha 0.75\nbumpyshinytexture dr_watersky\nbumpmaptexture lda_water03b\nfallflow 1.4\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rooms', type=Path)
    parser.add_argument('art', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    from dantooine_land import read
    sky = read(next(args.rooms.glob('*_01h.glb')), NAMES)
    paint_all(sky, args.art, args.out)
    mirror(sky, args.art, args.out)


if __name__ == '__main__':
    main()
