"""Bake edge fractures into a pressure pane's additive finish."""

from itertools import pairwise

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# The bridge has two long side lights per flank and a single pilot's view.
# Anchor paths in the full opening, including the part hidden behind its seal.
# Thickness is relative to the primary break. Negative weights taper to a point.
BRIDGE = (
    (
        (1, (0.12, 1), (0.165, 0.67), (0.18, 0.47), (0.225, 0.24), (0.24, 0)),
        (-0.78, (0.18, 0.47), (0.218, 0.55), (0.262, 0.76), (0.287, 0.8)),
        (-0.58, (0.262, 0.76), (0.296, 0.645), (0.34, 0.58)),
        (-0.58, (0.225, 0.24), (0.20, 0.19), (0.17, 0.14)),
        (-0.76, (0.95, 0), (0.902, 0.38), (0.878, 0.5), (0.862, 0.8)),
        (-0.54, (0.902, 0.38), (0.944, 0.53), (1, 0.67)),
    ),
    (
        (-0.57, (0.2, 0), (0.15, 0.2), (0.122, 0.41), (0.066, 0.66)),
        (-0.49, (0.15, 0.2), (0.19, 0.34), (0.24, 0.38)),
        (0.91, (0.68, 1), (0.731, 0.7), (0.802, 0.46), (0.863, 0.19), (0.88, 0)),
        (-0.64, (0.731, 0.7), (0.676, 0.55), (0.622, 0.54)),
        (-0.76, (0.802, 0.46), (0.875, 0.53), (0.935, 0.73)),
    ),
    (
        (0.82, (0.055, 0.9), (0.13, 0.56), (0.175, 0.42), (0.208, 0.09), (0.23, 0)),
        (-0.61, (0.175, 0.42), (0.218, 0.53), (0.245, 0.67)),
        (-0.43, (0.13, 0.56), (0.11, 0.32), (0.085, 0.25)),
        (0.97, (0.74, 0), (0.79, 0.27), (0.83, 0.43), (0.868, 0.72), (0.926, 1)),
        (-0.74, (0.83, 0.43), (0.801, 0.56), (0.753, 0.65), (0.73, 0.9)),
        (-0.49, (0.753, 0.65), (0.679, 0.5)),
    ),
    (
        (1, (0.18, 0), (0.23, 0.22), (0.262, 0.55), (0.31, 0.82), (0.328, 1)),
        (-0.7, (0.262, 0.55), (0.198, 0.705), (0.105, 0.75)),
        (-0.6, (0.23, 0.22), (0.292, 0.29), (0.324, 0.24)),
        (-0.55, (0.93, 0.95), (0.84, 0.7), (0.785, 0.51), (0.745, 0.21)),
    ),
    (
        (1, (0.057, 0.89), (0.109, 0.68), (0.157, 0.498), (0.185, 0.29), (0.245, 0)),
        (0.79, (0.157, 0.498), (0.194, 0.632), (0.218, 0.755), (0.242, 1)),
        (-0.66, (0.218, 0.755), (0.263, 0.68), (0.292, 0.61)),
        (-0.46, (0.157, 0.498), (0.146, 0.437), (0.103, 0.391)),
        (-0.56, (0.185, 0.29), (0.157, 0.21), (0.113, 0.185)),
        (0.92, (0.766, 0.02), (0.791, 0.26), (0.837, 0.406), (0.895, 0.626), (0.975, 0.785)),
        (-0.78, (0.837, 0.406), (0.793, 0.51), (0.751, 0.709), (0.74, 0.91)),
        (-0.6, (0.751, 0.709), (0.718, 0.655), (0.676, 0.64)),
        (-0.48, (0.895, 0.626), (0.921, 0.49), (0.951, 0.47)),
    ),
)


def port(rng, i):
    """Vary the stress at each small frame. Leave some almost unmarked."""
    x, y = rng.uniform((0.18, 0.24), (0.45, 0.57))
    root = (x, y)
    hinge = (x * 0.53, y + 0.29)
    lines = [
        (1, (x + 0.27, -0.02), (x + 0.14, y * 0.52), root, hinge, (-0.02, y + 0.42)),
        (-0.74, root, (x + 0.18, y + 0.12), (x + 0.37, y + 0.41)),
        (-0.48, hinge, (x * 0.61, y + 0.49), (x * 0.48, y + 0.63)),
    ]
    if i % 3 == 0:
        lines.append((-0.59, (x + 0.18, y + 0.12), (x + 0.34, y + 0.06), (x + 0.44, y - 0.08)))
    if i % 3 == 1:
        lines = [
            (-1, (0, 0.1), root, (x + 0.21, y + 0.14), (x + 0.34, y + 0.46)),
            (-0.7, root, (x - 0.067, y + 0.2), (x - 0.3, y + 0.4)),
        ]
    flip_x, flip_y = rng.integers(0, 2, 2)
    return [
        (weight, *((1 - u if flip_x else u, 1 - v if flip_y else v) for u, v in points))
        for weight, *points in lines
    ]


def facets(a, b, rng):
    """Break a long run into near-straight facets, then nick the edges."""
    delta = b - a
    if delta @ delta < 58:
        yield a
        return
    normal = np.array([-delta[1], delta[0]])
    pivot = a + rng.uniform(0.33, 0.67) * delta + rng.normal(0, 0.029) * normal
    yield from facets(a, pivot, rng)
    yield from facets(pivot, b, rng)


def fractures(width_px, height_px, index, seed, *, bridge):
    """Additive light caught by one pane, in top-down texture coordinates."""
    rng = np.random.default_rng(seed)
    scale = 4
    mask = Image.new('L', (width_px * scale, height_px * scale))
    edge = ImageDraw.Draw(mask)
    stress = BRIDGE[index] if bridge else port(rng, index)
    power = (
        (0.79, 0.67, 0.76, 0.7, 0.8)[index]
        if bridge
        else (0.87, 0.65, 0.87, 0.69, 0.54, 0.91)[index % 6]
    )

    def line(a, b, bright, width):
        edge.line(
            tuple(np.r_[a, b] * scale),
            fill=min(255, round(power * bright)),
            width=max(1, round(width * scale)),
        )

    # Flecks are confined to the crack. Chisel-like splits peel away and
    # rejoin it, with a few bright facets facing the cabin lights.
    for weight, *anchors in stress:
        points = np.asarray(anchors) * [width_px, height_px]
        path = [p for a, b in pairwise(points) for p in facets(a, b, rng)]
        path.append(points[-1])
        for k, (a, b) in enumerate(pairwise(path)):
            fade = 1 if weight > 0 else 1 - k / (len(path) - 1)
            width = abs(weight) * fade**0.48
            delta = b - a
            ortho = np.array([-delta[1], delta[0]])
            tone = abs(weight) ** 0.5 * fade**0.36 * rng.uniform(0.55, 1.14)
            line(a, b, 91 * tone, 1.47 * width)
            if rng.random() < 0.26:
                line(a + 0.12 * delta, a + rng.uniform(0.45, 1) * delta, 177 * tone, 0.74 * width)
            if rng.random() < 0.12 and k + 3 < len(path):
                c = b + rng.uniform(-0.75, 0.75) * ortho
                line(a, c, 114 * width, 0.76 * width)
                line(c, path[k + 3], 65 * width, 0.67 * width)
            if rng.random() < 0.105:
                tip = b + delta * rng.uniform(0.4, 2.8) + ortho * rng.uniform(-2.4, 2.4)
                line(a, tip, 76 * tone, 0.54)
                line(a, a + 0.3 * (tip - a), 110 * tone, 0.76)
        if weight < 0:
            a = points[0]
            for _ in range(rng.integers(1, 4)):
                b = a + rng.normal(0, 6, 2)
                line(a, b, 102, 0.64)
                line(a, a + 0.23 * (b - a), 157, 0.96)
    mask = mask.resize((width_px, height_px), Image.Resampling.LANCZOS)
    return np.asarray(mask, dtype=np.float32) + 0.29 * np.asarray(
        mask.filter(ImageFilter.GaussianBlur(1.45))
    )
