"""Finds the middle lines of a tree's trunk and arms in a room that `kjk export-room` wrote. `grow-crown` grows a crown from them.

    python3 limbs.py <room.glb> <node of the trunk> <tree.limbs.json> [step in metres]

The surface is sorted by its way along the bark from the foot. Each connected ring at one distance becomes one point of a line, with the ring's mean radius.
"""
import heapq
import json
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
import room_file  # noqa: E402


def welded(points, faces, near=.004):
    _, first, same = np.unique(np.round(points / near).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    faces = same.reshape(-1)[faces]
    return points[first], faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]


def finer(points, faces, longest):
    """Halves edges until none is longer than `longest`. Neighbours halve a shared edge at the same place, so the surface stays closed."""
    while True:
        edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
        edges, which = np.unique(edges, axis=0, return_inverse=True)
        cut = np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]], axis=1) > longest
        if not cut.any():
            return points, faces
        new = np.full(len(edges), -1)
        new[cut] = len(points) + np.arange(cut.sum())
        points = np.concatenate([points, points[edges[cut]].mean(1)])
        ab, bc, ca = new[which.reshape(3, -1)]
        out = []
        for (a, b, c), x, y, z in zip(faces, ab, bc, ca):
            ring = [p for p in (a, x, b, y, c, z) if p >= 0]
            start = 1 if x >= 0 else 3 if y >= 0 and len(ring) == 4 else 0
            if len(ring) == 6:
                out += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
                continue
            start = ring.index(next((p for p in (x, y, z) if p >= 0), a))
            ring = ring[start:] + ring[:start]
            out += [(ring[0], ring[k], ring[k + 1]) for k in range(1, len(ring) - 1)]
        faces = np.array(out)


def limbs(points, faces, step=.28):
    points, faces = finer(*welded(points, faces), .12)
    near = [{} for _ in points]
    for a, b in np.unique(np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1), axis=0):
        near[a][b] = near[b][a] = float(np.linalg.norm(points[a] - points[b]))
    far = np.full(len(points), np.inf)
    queue = [(0.0, int(k)) for k in np.flatnonzero(points[:, 2] < points[:, 2].min() + .25)]
    for _, k in queue:
        far[k] = 0
    while queue:
        d, k = heapq.heappop(queue)
        if d > far[k]:
            continue
        for other, length in near[k].items():
            if d + length < far[other] - 1e-9:
                far[other] = d + length
                heapq.heappush(queue, (d + length, other))
    ring = np.where(np.isfinite(far), far / step, -1).astype(int)
    group, nodes = np.full(len(points), -1), []
    for start in np.argsort(far):
        if group[start] >= 0 or ring[start] < 0:
            continue
        part, todo = [], [int(start)]
        group[start] = len(nodes)
        while todo:
            k = todo.pop()
            part.append(k)
            for other in near[k]:
                if group[other] < 0 and ring[other] == ring[k]:
                    group[other] = len(nodes)
                    todo.append(other)
        at = points[part].mean(0)
        before = [group[o] for k in part for o in near[k] if ring[o] == ring[start] - 1 and group[o] >= 0]
        nodes.append(dict(at=at, radius_m=float(np.linalg.norm(points[part] - at, axis=1).mean()), count=len(part), ring=int(ring[start]),
                          parent=int(np.bincount(before).argmax()) if before else -1))
    return tidy(nodes)


def tidy(nodes):
    """Leaves out splinters, which are ends with few points, and joins several feet into one."""
    keep = np.ones(len(nodes), bool)
    for _ in range(4):
        children = np.bincount([n['parent'] for n, k in zip(nodes, keep) if k and n['parent'] >= 0], minlength=len(nodes))
        for k, n in enumerate(nodes):
            if keep[k] and not children[k] and (n['count'] < 5 or n['parent'] < 0):
                keep[k] = False
    feet = [k for k, n in enumerate(nodes) if keep[k] and n['parent'] < 0]
    main = max(feet, key=lambda k: nodes[k]['count'])
    number, out = {}, []
    for k, n in enumerate(nodes):
        if keep[k]:
            number[k] = len(out)
            parent = number.get(n['parent'], number.get(main, -1) if k != main else -1)
            before = out[parent] if parent >= 0 else None
            # An arm's middle stands back from its first ring, so the line is smoothed a little.
            at = n['at'] if before is None or n['ring'] < 2 else n['at'] * .8 + np.array(before['at']) * .2
            out.append(dict(at=[round(float(x), 4) for x in at], radius_m=round(n['radius_m'], 4), parent=parent))
    return out


def mesh(path, node):
    found = [m for m in room_file.read(path)[1] if m['node'].lower() == node.lower()]
    assert found, f'{path} has no mesh {node}.'
    used, faces = np.unique(np.asarray(found[0]['faces']), return_inverse=True)            # Half a mesh still has the points of the other half.
    return np.asarray(found[0]['points'], float)[used], faces.reshape(-1, 3)


if __name__ == '__main__':
    room, node, target = sys.argv[1:4]
    nodes = limbs(*mesh(room, node), *map(float, sys.argv[4:5]))
    Path(target).write_text(json.dumps(dict(seed=sum(map(ord, node)) % 1000, nodes=nodes)))
    ends = set(range(len(nodes))) - {n['parent'] for n in nodes}
    print(f'{node}: {len(nodes)} points, {len(ends)} ends, radius {max(n["radius_m"] for n in nodes):.2f} to {min(n["radius_m"] for n in nodes):.2f} m, up to {max(n["at"][2] for n in nodes):.1f} m')
