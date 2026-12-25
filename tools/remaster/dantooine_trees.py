"""Branches and leaves for Dantooine's trees.

The original hangs flat pictures of a small tree on the arms of each trunk.
Here every picture becomes a real branch. Its twigs end where the picture
has leaves, so the tree keeps its outline.
"""
import numpy as np

LEAVES = 5
STEM = np.array([.36, .02])  # Where the picture's stem starts, from the foot.


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-9)


def lift(card, uv):
    """The places on the picture's mesh at `uv`. Points outside it move to
    its nearest triangle."""
    corners, places = card['uv'][card['faces']], card['points'][card['faces']]
    a, b, c = corners[:, 0], corners[:, 1], corners[:, 2]
    u, w = b - a, c - a
    area = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]
    good = np.abs(area) > 1e-6
    a, u, w, area, places = a[good], u[good], w[good], area[good], places[good]
    d = uv[:, None] - a[None]
    s = (d[..., 0] * w[:, 1] - d[..., 1] * w[:, 0]) / area
    t = (u[:, 0] * d[..., 1] - u[:, 1] * d[..., 0]) / area
    share = np.stack([1 - s - t, s, t], -1)
    best = np.maximum(-share, 0).sum(-1).argmin(1)
    rows = np.arange(len(uv))
    share = np.clip(share[rows, best], 0, 1)
    share /= share.sum(1, keepdims=True)
    return (places[best] * share[..., None]).sum(1)


def spread(rng, spots, count):
    """`count` of the spots, each far from the ones before."""
    chosen = [spots[rng.integers(len(spots))]]
    away = np.linalg.norm(spots - chosen[0], axis=1)
    for _ in range(count - 1):
        chosen.append(spots[(away * rng.uniform(.75, 1, len(away))).argmax()])
        away = np.minimum(away, np.linalg.norm(spots - chosen[-1], axis=1))
    return np.array(chosen)


def tube(path, radii, sides=6):
    """A closed-off round branch along `path`: places, normals, faces, uv."""
    path, radii = np.asarray(path), np.asarray(radii)
    along = unit(np.gradient(path, axis=0))
    first = unit(np.cross(along, [.31, .17, .93]))
    second = np.cross(along, first)
    turn = np.linspace(0, 2 * np.pi, sides + 1)
    out = first[:, None] * np.cos(turn)[None, :, None] + second[:, None] * np.sin(turn)[None, :, None]
    places = path[:, None] + out * radii[:, None, None]
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    # The bark's plain part lies between these heights. It runs up and down.
    wave = np.abs((far * .16) % 2 - 1)
    uv = np.stack(np.broadcast_arrays(np.linspace(0, .16, sides + 1)[None], (.70 + .25 * wave)[:, None]), -1)
    row = np.arange(len(path) - 1)[:, None] * (sides + 1) + np.arange(sides)[None]
    row = row.ravel()
    faces = np.concatenate([np.stack([row, row + 1, row + sides + 1], 1),
                            np.stack([row + 1, row + sides + 2, row + sides + 1], 1)])
    return places.reshape(-1, 3), out.reshape(-1, 3), faces, uv.reshape(-1, 2)


def branch(rng, card, leaves):
    """One picture's tubes and leaf clumps. `leaves` are the picture's leafy
    places as u and v."""
    size = np.linalg.norm(np.ptp(card['points'], axis=0)) / 1.6
    flat = card['points'][card['faces']]
    normal = unit(np.abs(np.cross(flat[:, 1] - flat[:, 0], flat[:, 2] - flat[:, 0])).sum(0))
    ends = spread(rng, leaves, 18)
    places = lift(card, ends) + normal * rng.normal(0, .15 * size, 18)[:, None]
    root = lift(card, STEM[None])[0]
    inward = unit(root - places.mean(0))
    nodes, parent = [root + inward * .22 * size, root], [-1, 0]
    reach = [0., .2 * size]
    for end in places[np.linalg.norm(places - root, axis=1).argsort()]:
        known = np.array(nodes)
        cost = np.linalg.norm(known - end, axis=1) + .35 * np.array(reach)
        cost[0] = np.inf
        start = int(cost.argmin())
        # Two bends on the way, which also give later twigs a place to fork.
        long = np.linalg.norm(end - known[start])
        for share in (.36, .70, 1.):
            at = known[start] + (end - known[start]) * share
            at = at + rng.normal(0, .055 * long, 3) * (share < 1) + [0, 0, -.10 * long * share * (1 - share)]
            parent.append(start if share == .36 else len(nodes) - 1)
            reach.append(reach[parent[-1]] + long / 3)
            nodes.append(at)
    nodes = np.array(nodes)
    load = np.zeros(len(nodes))
    for index in range(len(nodes) - 1, 0, -1):
        load[index] += 1
        load[parent[index]] += load[index]
    thick = np.maximum(.0052 * size * load ** .62, .004)
    children = {}
    for index, up in enumerate(parent):
        children.setdefault(up, []).append(index)
    tubes, thin = [], []
    starts = [(0, None)]
    while starts:
        at, before = starts.pop()
        path, radii = ([nodes[before]] if before is not None else []), ([thick[at]] if before is not None else [])
        while True:
            path.append(nodes[at])
            radii.append(thick[at])
            next_ = sorted(children.get(at, []), key=lambda i: -load[i])
            if not next_:
                break
            starts += [(other, at) for other in next_[1:]]
            at = next_[0]
        if len(path) > 1:
            radii[-1] = .003
            fine = np.linspace(0, len(path) - 1, (len(path) - 1) * 2 + 1)
            smooth = np.stack([np.interp(fine, range(len(path)), np.array(path)[:, i]) for i in range(3)], 1)
            smooth[1:-1] = (smooth[:-2] + 2 * smooth[1:-1] + smooth[2:]) / 4
            slim = np.interp(fine, range(len(path)), radii)
            thin.append(smooth[1:-1][slim[1:-1] < .035 * size])
            tubes.append(tube(smooth, np.interp(fine, range(len(path)), radii), 7 if radii[0] > .03 else 5))
    # Leaves at the ends of the twigs, and more along the thin branches. Each
    # bunch sits on a branch, because its own small twigs start there.
    thin = np.concatenate(thin)
    more = spread(rng, thin, min(16, len(thin)))
    feet = np.concatenate([places, more])
    ways = unit(feet - root + [0, 0, .15 * size])
    spans = rng.uniform(.20, .32, len(feet)) * size
    return tubes, feet, ways, spans


def trees(rng, trunks, cards, leaves):
    """Every picture's branch, bound to the nearest trunk for its light. Gives
    for each trunk its joined tubes and its clumps."""
    grown = [dict(tubes=[], clumps=[]) for _ in trunks]
    for card in cards:
        middle = card['points'].mean(0)
        away = [np.linalg.norm(trunk['points'] - middle, axis=1) for trunk in trunks]
        index = int(np.argmin([a.min() for a in away]))
        trunk = trunks[index]
        light = trunk['uv2'][away[index].argmin()]
        tubes, feet, ways, spans = branch(rng, card, leaves)
        grown[index]['tubes'] += [(*t, light) for t in tubes]
        grown[index]['clumps'] += [
            dict(foot=f.round(3).tolist(), normal=w.round(4).tolist(), size=round(float(s), 3), kind=LEAVES,
                 lightmap_uv=light.round(5).tolist()) for f, w, s in zip(feet, ways, spans)]
    for tree in grown:
        parts, start = tree.pop('tubes'), 0
        if not parts:
            tree['mesh'] = None
            continue
        faces = []
        for places, _, f, _, _ in parts:
            faces.append(f + start)
            start += len(places)
        tree['mesh'] = dict(positions=np.concatenate([p[0] for p in parts]),
                            normals=np.concatenate([p[1] for p in parts]),
                            uv=np.concatenate([p[3] for p in parts]),
                            uv2=np.concatenate([np.tile(p[4], (len(p[0]), 1)) for p in parts]),
                            indices=np.concatenate(faces).ravel())
    return grown
