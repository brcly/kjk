"""Standalone clearance plots from the fitted room triangles, in metres."""
import json
from pathlib import Path

import numpy as np


def section(triangles, height):
    """Intersect a horizontal plane, counting a shared vertex on its upper side."""
    start = triangles
    end = np.roll(triangles, -1, axis=1)
    cut = (start[:, :, 2] < height) != (end[:, :, 2] < height)
    a, b = start[cut], end[cut]
    t = (height - a[:, 2]) / (b[:, 2] - a[:, 2])
    points = a[:, :2] + (b[:, :2] - a[:, :2]) * t[:, None]
    lines = np.rint(1000 * points).astype(np.int64).reshape(-1, 4)
    return lines[np.any(lines[:, :2] != lines[:, 2:], axis=1)].ravel().tolist()


def write(path, scene, config, boxes, obstacle):
    low, high = np.asarray([config['low'], config['high']], dtype=float)
    labels = list(boxes)
    bounds = np.array(list(boxes.values()), dtype=float).reshape(-1, 2, 3)
    # Include a slice through the reported face, even for a very thin fitting.
    target = (low[2] + high[2]) / 2
    blocked = None
    if obstacle:
        blocked = labels.index(obstacle.name)
        z = np.clip(obstacle.face[:, 2], *bounds[blocked, :, 2])
        target = (z.min() + z.max()) / 2
    elif labels:
        pose = next((i for i, name in enumerate(labels) if name.startswith('pose ')), None)
        target = (np.median(bounds[:, :, 2]) if pose is None
                  else np.mean(bounds[pose, :, 2]))
    target = float(np.clip(target, low[2], high[2]))
    levels = sorted(set([target, *np.linspace(low[2], high[2], 19)[1:-1]]))
    slices = [[] for _ in levels]
    for parts in scene.groups.values():
        for positions, _, _, indices in parts:
            triangles = positions[indices]
            bottom = triangles[:, :, 2].min(axis=1)
            top = triangles[:, :, 2].max(axis=1)
            for lines, height in zip(slices, levels, strict=True):
                mask = (bottom < height) & (height <= top)
                if mask.any():
                    lines.extend(section(triangles[mask], height))
    data = dict(
        room=config['room'], origin=config['origin'], low=low.tolist(), high=high.tolist(),
        labels=[name.partition(' (')[0] if name.startswith('pose ') else name for name in labels],
        boxes=bounds.tolist(), levels=levels, selected=levels.index(target), lines=slices,
        blocked=blocked, material=obstacle.material if obstacle else '',
        face=obstacle.face.tolist() if obstacle else [],
    )
    page = Path(__file__).with_name('sections.html').read_text(encoding='utf-8')
    payload = json.dumps(data, allow_nan=False, separators=(',', ':')).replace('<', r'\u003c')
    with path.open('x', encoding='utf-8') as out:
        out.write(page.replace('/* DATA */', payload))
