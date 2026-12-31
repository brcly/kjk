"""Draws the leaves of the plants of Dantooine and builds their shapes.

    plants.py <flora folder of the mod>

The game wants metres with Z up. A cluster of ivy grows along Y and shows its face to Z.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BIG = 2048


def ivy_leaf(seed, colour):
    """One leaf with five points, drawn large and made smaller. The stalk is at the bottom."""
    rng = np.random.default_rng(seed)
    tips = [(0, 1.0, 1.0), (52, .74, 1), (118, .50, 1)]
    a = np.linspace(-np.pi, np.pi, 721)
    r = np.full_like(a, .30)
    for degrees, long, _ in tips:
        for way in ((1, -1) if degrees else (1,)):
            d = np.degrees(a) - way * (degrees + rng.uniform(-6, 6))
            r = np.maximum(r, long * rng.uniform(.92, 1.06) * np.exp(-(abs(d) / 27) ** 1.35))
    x, y = np.sin(a) * r, np.cos(a) * r
    scale, middle = BIG * .60, (BIG / 2, BIG * .665)
    at = lambda px, py: (middle[0] + px * scale, middle[1] - py * scale)
    shape = Image.new('L', (BIG, BIG))
    draw = ImageDraw.Draw(shape)
    draw.polygon([at(p, q) for p, q in zip(x, y)], 255)
    draw.line([at(0, 0), at(.02, -.52)], 255, 26)
    veins = Image.new('L', (BIG, BIG))
    lines = ImageDraw.Draw(veins)
    for degrees, long, _ in tips:
        for way in ((1, -1) if degrees else (1,)):
            t = np.radians(way * degrees)
            end = np.array([np.sin(t), np.cos(t)]) * long * .9
            lines.line([at(0, 0), at(*end)], 255, 13)
            for k in np.linspace(.25, .8, 4):
                for side in (-1, 1):
                    u = t + side * .75
                    p = end * k
                    lines.line([at(*p), at(*(p + np.array([np.sin(u), np.cos(u)]) * .22 * long * (1 - k * .6)))], 150, 6)
    lines.line([at(0, 0), at(.02, -.52)], 255, 20)
    veins = np.asarray(veins.filter(ImageFilter.GaussianBlur(4)), float) / 255
    inside = np.asarray(shape, float) / 255
    edge = np.asarray(shape.filter(ImageFilter.GaussianBlur(60)), float) / 255
    spots = np.asarray(Image.fromarray((rng.random((24, 24)) * 255).astype('u1')).resize((BIG, BIG), Image.BICUBIC), float) / 255
    tone = (.80 + .28 * edge + .26 * (spots - .5))[..., None]
    picture = np.asarray(colour) * tone * (1 - .10 * (1 - edge)[..., None]) + np.array([.20, .20, .10]) * veins[..., None]
    return np.concatenate([np.clip(picture, 0, 1), inside[..., None]], -1), veins, edge


def leaves(folder):
    """One picture with four leaves: two green ones, a yellow one and a dry one."""
    colours = [(.255, .315, .125), (.300, .335, .140), (.470, .400, .150), (.390, .255, .120)]
    sheet, bump = np.zeros((2 * BIG, 2 * BIG, 4)), np.zeros((2 * BIG, 2 * BIG))
    for k, colour in enumerate(colours):
        leaf, veins, edge = ivy_leaf(k + 3, colour)
        rows, columns = slice(k // 2 * BIG, (k // 2 + 1) * BIG), slice(k % 2 * BIG, (k % 2 + 1) * BIG)
        # The colour runs on outside the leaf, so its rim does not get dark when the picture is made smaller.
        leaf[..., :3] = np.where(leaf[..., 3:] > .5, leaf[..., :3], np.asarray(colour))
        sheet[rows, columns], bump[rows, columns] = leaf, .7 * edge - .5 * veins
    small = Image.fromarray((sheet * 255).astype('u1')).resize((1024, 1024), Image.LANCZOS)
    small.save(folder / 'ivy.png')
    h = np.asarray(Image.fromarray((np.clip(bump + .5, 0, 1.5) / 1.5 * 255).astype('u1')).resize((1024, 1024), Image.LANCZOS), float) / 255
    dx, dy = (np.roll(h, 1, k) - np.roll(h, -1, k) for k in (1, 0))
    n = np.stack([dx * 2.2, -dy * 2.2, np.ones_like(h)], -1)
    Image.fromarray(((n / np.linalg.norm(n, axis=-1, keepdims=True) / 2 + .5) * 255).astype('u1')).save(folder / 'ivy_n.png')


def write_obj(path, variants):
    """`variants` maps a name to a list of (points, uvs, normals, faces)."""
    text, first = [], 1
    for name, pieces in variants.items():
        text.append(f'o {name}')
        for points, uvs, normals, faces in pieces:
            text += ['v %.5f %.5f %.5f' % tuple(p) for p in points] + ['vt %.4f %.4f' % tuple(p) for p in uvs] + ['vn %.4f %.4f %.4f' % tuple(p) for p in normals]
            text += ['f ' + ' '.join(f'{first + k}/{first + k}/{first + k}' for k in face) for face in faces]
            first += len(points)
    path.write_text('\n'.join(text) + '\n')


def leaf_piece(at, grow, face, size, cell):
    """A leaf of two halves that are folded a little and hang down at the tip. `cell` is its number on the picture."""
    grow = grow / np.linalg.norm(grow)
    side = np.cross(grow, face)
    side /= np.linalg.norm(side)
    face = np.cross(side, grow)
    u0, v0 = cell % 2 * .5, .5 - cell // 2 * .5
    points, uvs, normals = [], [], []
    for v in (0, .5, 1):
        for u in (0, .5, 1):
            x, y = u - .5, v - .165
            lift = .16 * (1 - abs(x) * 2) - .30 * max(y, 0) ** 2
            points.append(at + size * (x * side + y * grow + lift * face))
            uvs.append((u0 + .5 * u, v0 + .5 * v))
            n = face - .30 * np.sign(x) * side * -1 + .35 * max(y, 0) * grow
            normals.append(n / np.linalg.norm(n))
    faces = [(r * 3 + c, r * 3 + c + 1, r * 3 + c + 4, r * 3 + c + 3) for r in (0, 1) for c in (0, 1)]
    return np.array(points), np.array(uvs), np.array(normals), faces


def ivy(folder):
    """Six clusters for hanging strands and five cushions for the edge of the roof."""
    rng, clusters, cushions = np.random.default_rng(7), {}, {}
    pick = lambda: int(rng.choice(4, p=[.46, .36, .13, .05]))
    for k in range(6):
        pieces = []
        for _ in range(rng.integers(6, 9)):
            at = np.array([rng.normal(0, .045), rng.uniform(-.06, .12), rng.uniform(.0, .05)])
            way = np.array([rng.normal(0, .55) + at[0] * 6, rng.uniform(.5, 1.0), rng.uniform(-.1, .25)])
            pieces.append(leaf_piece(at, way, np.array([rng.normal(0, .35), rng.normal(0, .25), 1.0]), rng.uniform(.085, .145), pick()))
        clusters[f'ivy_{k}'] = pieces
    for k in range(5):
        pieces = []
        for _ in range(26):
            a, r = rng.uniform(0, 2 * np.pi), .27 * np.sqrt(rng.random())
            at = np.array([r * np.cos(a), r * np.sin(a), .10 * (1 - (r / .27) ** 2) + rng.uniform(0, .04)])
            way = np.array([np.cos(a), np.sin(a), rng.uniform(-.2, .5)])
            pieces.append(leaf_piece(at, way, np.array([rng.normal(0, .35), rng.normal(0, .35), 1.0]), rng.uniform(.09, .15), pick()))
        cushions[f'mat_{k}'] = pieces
    write_obj(folder / 'ivy_strand.obj', clusters)
    write_obj(folder / 'ivy_mat.obj', cushions)


if __name__ == '__main__':
    to = Path(sys.argv[1]) / 'hanging'
    to.mkdir(parents=True, exist_ok=True)
    leaves(to)
    ivy(to)
