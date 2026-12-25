"""Rebuild the hull of the Ebon Hawk from real plates.

The start is the original's own mesh, so the outline, the size and the place
stay the same. Every flat face is cut into hull plates with gaps between them,
and the hull's sharp edges are rounded. The original's texture decides where
each paint lies. The fittings follow the KOTOR Remake's ship.

Coordinates are metres from `MIDDLE`, with the nose towards -x.
"""
import numpy as np
from PIL import Image

from dantooine_paint import blur
from dantooine_fittings import moved
from dantooine_walls import joined, sunk, unit, weld
from hardware import Kit, smooth_curve, tilt

MIDDLE = np.array([206.5, 75.65, 16.0])
SKIN, GLASS = 'lda_ehawk01', 'lda_ehawk01a'
WHITE, PALE, SLATE, RUST, BRICK, OCHRE, METAL, HOLE = range(8)
PAINT = ('eh_white', 'eh_pale', 'eh_slate', 'eh_rust', 'eh_brick', 'eh_ochre', 'eh_metal', 'ds_black')
LIGHT, RED, DARK = range(3)
# Where the original's texture, 1024 texels wide, shows more than plates.
ROLES = dict(nozzle=[(797, 300, 1024, 500)], tube=[(575, 862, 1024, 902)], ramp=[(530, 300, 634, 460)],
             pipes=[(388, 845, 575, 1024), (575, 902, 1024, 1024), (428, 683, 632, 732), (178, 335, 214, 502),
                    (155, 498, 186, 608), (515, 462, 550, 525)], hole=[(530, 732, 592, 860)])
GAP, RAMP, DEEP = .006, .008, .016
# A rounded edge of the hull, as the distance from it and the depth there.
ROUND = np.array([[0, .034], [.018, .018], [.042, .006], [.080, 0]])
HOLLOW = np.array([[0, .008], [.016, 0]])
UNDER = .042                # How deep the black hull lies under the plates.
RIM, RIM_TILE = .11, 1.3    # As in `ebon_hawk_paint.py`.
RINGS = (4.2, 6.4, 8.5, 10.6, 12.3)
CREASE = np.cos(np.radians(20))
WIDE = 14                   # The most corners of a convex piece.
HUB = (1.4, 0.)             # The middle of the round hull, seen from above.
SECTOR = np.radians(10)
TILE = 2.6


def half(shapes, side):
    """The part of each convex piece where `side` is not negative. The last
    corner repeats to fill the row."""
    after, side_after = np.roll(shapes, -1, 1), np.roll(side, -1, 1)
    crossing = side * side_after < 0
    t = side / np.where(crossing, side - side_after, 1)
    point = shapes + (after - shapes) * t[..., None]
    both = np.stack([shapes, point], 2).reshape(len(shapes), -1, shapes.shape[-1])
    single = (shapes[..., :3] != after[..., :3]).any(-1)
    valid = np.stack([(side >= 0) & single, crossing], 2).reshape(len(shapes), -1)
    order = np.argsort(~valid, 1, kind='stable')
    last = valid.sum(1) - 1
    if last.max() >= WIDE:
        raise ValueError('A piece has too many corners')
    order = np.take_along_axis(order, np.minimum(np.arange(WIDE), last[:, None]), 1)
    return np.take_along_axis(both, order[..., None], 1)


def cut(shapes, side):
    """The pieces on the negative and on the positive side of a line."""
    side = np.where(np.abs(side) < 1e-6, 0, side)
    low, high = side.min(1), side.max(1)
    across = (low < 0) & (high > 0)
    under, over = shapes[(high <= 0) & ~across], shapes[(high > 0) & ~across]
    if across.any():
        under = np.concatenate([under, half(shapes[across], -side[across])])
        over = np.concatenate([over, half(shapes[across], side[across])])
    return under, over


def paints(picture):
    """For every texel of the original, its paint and how red it is."""
    colour = np.asarray(Image.open(picture).convert('RGB'), 'f4')
    colour = np.stack([blur(colour[..., i], 5.) for i in range(3)], -1)
    r, g, b = np.moveaxis(colour, -1, 0)
    light = colour.mean(-1)
    red = (r - b > 36) & ((r > 1.35 * g) | (light < 128))
    family = np.where(red, RED, np.where(light < 82, DARK, LIGHT))
    # Ochre is told from red by red texels alone, away from any white.
    share = blur(red.astype('f4'), 6.) + 1e-4
    rust = blur(r * red, 6.) / share > 1.30 * blur(g * red, 6.) / share
    paint = np.where(red, np.where(rust, RUST, OCHRE), np.where((b > r + 5) & (light < 185), SLATE, WHITE))
    # How red each place is, from -1 to 1. Black lines and scratches take the
    # paint around them, so the border between two paints runs smoothly.
    known = (family != DARK) + 1e-4
    field = blur(np.where(family == RED, 1., -1.) * known, 8.) / blur(known.astype('f4'), 8.)
    return paint, field.astype('f4')


def roles(uv):
    """What each triangle shows, by the place of its middle in the picture."""
    at = uv.mean(1) % 1 * 1024
    x, y = at[:, 0], 1024 - at[:, 1]
    out = np.full(len(uv), 'plate', object)
    for role, boxes in ROLES.items():
        for a, b, c, d in boxes:
            out[(x >= a) & (x <= c) & (y >= b) & (y <= d)] = role
    return out


def look(classes, uv):
    side = len(classes)
    at = uv % 1
    return classes[((1 - at[..., 1]) * side).astype(int) % side, (at[..., 0] * side).astype(int) % side]


def pieces_of(whole):
    return np.concatenate(list(whole.values()))


class Hull:
    """`soup` is triangles, and `corners` holds their uv and light places."""

    def __init__(self, soup, corners, classes, role, seed=5):
        self.rng = np.random.default_rng(seed)
        (self.shades, self.classes), self.soup, self.role = classes, soup, role
        self.places = corners[..., 2:4]
        self.normal = unit(np.cross(soup[:, 1] - soup[:, 0], soup[:, 2] - soup[:, 0]))
        across = np.abs(self.normal)
        middle = soup.mean(1)
        flat = across[:, 2] > .62
        self.chart = np.where(flat, np.where(middle[:, 0] > HUB[0], 1, 0), np.where(across[:, 1] >= across[:, 0], 2, 3))
        self.borders()
        self.made, self.cells = [], []
        pieces = np.concatenate([soup, corners, np.repeat(np.arange(len(soup)), 3).reshape(-1, 3, 1)], -1)
        pieces = pieces[:, [0, 1, 2] + [2] * (WIDE - 3)]
        self.fixed = np.where(role == 'hole', HOLE, np.select([role == 'ramp', role == 'white', role == 'red'], [METAL, WHITE, RUST], -1))
        for chart, axes in enumerate(((0, 1), (0, 1), (0, 2), (1, 2))):
            some = (self.chart == chart) & (role != 'pipes')
            mine = pieces[some]
            # Opposite sides of the hull have layouts of their own.
            side = self.normal[some][:, {0: 2, 1: 2, 2: 1, 3: 0}[chart]] > 0
            for up in (False, True):
                for part in (mine[(side == up) & (self.fixed[mine[:, 0, 7].astype(int)] == k)] for k in (-1, WHITE, RUST, METAL, HOLE)):
                    if not len(part):
                        continue
                    self.axes = axes
                    self.sectors(part) if chart == 1 else self.split(part, [], np.eye(2))

    def borders(self):
        """The edges of the hull where a plate has to end."""
        name = weld(self.soup)
        ends = np.stack([name, np.roll(name, -1, 1)], -1).reshape(-1, 2)
        _, edge = np.unique(np.sort(ends, -1), axis=0, return_inverse=True)
        edge = edge.reshape(-1)
        face = np.repeat(np.arange(len(name)), 3)
        order = np.argsort(edge, kind='stable')
        groups = np.split(order, np.flatnonzero(np.diff(edge[order])) + 1)
        parent = np.arange(len(name))

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        hard = np.ones(len(edge), bool)
        for group in groups:
            if len(group) == 2:
                a, b = face[group]
                if self.normal[a] @ self.normal[b] > CREASE and self.chart[a] == self.chart[b]:
                    hard[group] = False
                    parent[root(a)] = root(b)
        self.group = np.array([root(i) for i in range(len(name))])
        start = self.soup.reshape(-1, 3)
        stop = np.roll(self.soup, -1, 1).reshape(-1, 3)
        long = np.linalg.norm(stop - start, axis=1) > 1e-5
        keep = hard & long
        self.lines = {g: [] for g in np.unique(self.group)}
        bulge = np.ones(len(edge), bool)
        bulge[[i for group in groups if len(group) == 1 for i in group]] = False
        for group in groups:
            if len(group) == 2:
                a, b = face[group]
                bulge[group] = (self.soup[b].mean(0) - self.soup[a].mean(0)) @ self.normal[a] < 1e-4
        for i in np.flatnonzero(keep):
            self.lines[self.group[face[i]]].append((start[i], stop[i], unit(np.cross(self.normal[face[i]], stop[i] - start[i])), bulge[i]))

    def flat(self, pieces):
        return pieces[..., self.axes]

    def sectors(self, pieces):
        """The round hull has plates like the slices of a cake."""
        at = self.flat(pieces) - HUB
        way = np.arctan2(at[..., 1], at[..., 0])
        for index in range(int(np.floor(way.min() / SECTOR)), int(np.ceil(way.max() / SECTOR))):
            some, sides = pieces, []
            for angle, sign in ((index * SECTOR, 1), ((index + 1) * SECTOR, -1)):
                line = np.array([-np.sin(angle), np.cos(angle)]) * sign
                line = np.append(line, -line @ HUB)
                if len(some):
                    some = cut(some, self.flat(some) @ line[:2] + line[2])[1]
                sides.append(line)
            if len(some):
                middle = (index + .5) * SECTOR
                frame = np.array([[np.cos(middle), np.sin(middle)], [-np.sin(middle), np.cos(middle)]])
                self.rings(some, sides, frame)

    def rings(self, pieces, sides, frame):
        for radius in RINGS:
            line = np.append(frame[0], -frame[0] @ HUB - radius)
            if not len(pieces):
                return
            under, pieces = cut(pieces, self.flat(pieces) @ line[:2] + line[2])
            if len(under):
                self.split(under, sides + [-line], frame)
            sides = sides + [line]
        if len(pieces):
            self.split(pieces, sides, frame)

    def split(self, pieces, sides, frame):
        """Halve a patch along the frame's axes until it has plate size."""
        at = self.flat(pieces) @ frame.T
        low, high = at.min((0, 1)), at.max((0, 1))
        size = high - low
        area = np.linalg.norm(np.cross(pieces[:, 1:-1, :3] - pieces[:, :1, :3], pieces[:, 2:, :3] - pieces[:, :1, :3]).sum(1), axis=1).sum() / 2
        limit = self.rng.uniform(2.0, 4.4), self.rng.uniform(1.1, 2.5)
        axis = int(size[1] / limit[1] > size[0] / limit[0])
        if size[axis] > limit[axis] and size[axis] > 1.3:
            t = low[axis] + size[axis] * self.rng.uniform(.34, .66)
            line = np.append(frame[axis], -t)
            under, over = cut(pieces, self.flat(pieces) @ line[:2] + line[2])
            for part, sign in ((under, -1), (over, 1)):
                if len(part):
                    self.split(part, sides + [line * sign], frame)
        elif area > 1e-5:
            self.plate(pieces, sides, frame)

    def redness(self, corners):
        """Above zero where the ship is red. The mandibles' front ends are
        red all over, also where the original's picture is torn."""
        front = np.where(np.abs(corners[..., 1]) > 8.4, np.clip((-9.6 - corners[..., 0]) * 2, -1, 1), -1)
        return np.maximum(look(self.classes, corners[..., 3:5]), front)

    def painted(self, pieces):
        """The pieces parted along the original's borders between red and
        white, as pairs of a family and its pieces."""
        out, small = {LIGHT: [], RED: []}, pieces[:0]
        for _ in range(7):
            tris = np.concatenate([pieces[:, [0, i, i + 1]] for i in range(1, WIDE - 1)])
            size = np.linalg.norm(np.cross(tris[:, 1, :3] - tris[:, 0, :3], tris[:, 2, :3] - tris[:, 0, :3]), axis=1)
            tris = tris[size > 1e-8]
            at = np.stack(np.meshgrid(np.arange(9), np.arange(9)), -1).reshape(-1, 2) / 8
            at = at[at.sum(1) <= 1]
            share = np.column_stack([1 - at.sum(1), at])
            red = self.redness(np.einsum('sk,tkc->tsc', share, tris[..., :5])) > 0
            mixed = red.any(1) & ~red.all(1)
            row = [0, 1, 2] + [2] * (WIDE - 3)
            out[RED].append(tris[red.all(1)][:, row])
            out[LIGHT].append(tris[~red.any(1)][:, row])
            tris = tris[mixed]
            if not len(tris):
                break
            long = np.linalg.norm(tris[..., :3] - np.roll(tris[..., :3], -1, 1), axis=-1).max(1)
            fine = long < .16
            small = np.concatenate([small, tris[fine][:, row]])
            a, b, c = np.moveaxis(tris[~fine], 1, 0)
            ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
            pieces = np.concatenate([np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])[:, row]
            if not len(pieces):
                break
        else:
            small = np.concatenate([small, pieces])
        if len(small):
            for family, part in zip((LIGHT, RED), cut(small, self.redness(small))):
                out[family].append(part)
        whole = {family: np.concatenate(parts) for family, parts in out.items() if sum(map(len, parts))}
        area = {f: np.linalg.norm(np.cross(p[:, 1:-1, :3] - p[:, :1, :3], p[:, 2:, :3] - p[:, :1, :3]).sum(1), axis=1).sum() for f, p in whole.items()}
        # A plate with only a sliver of another paint keeps one paint.
        most = max(area, key=area.get)
        if sum(area.values()) - area[most] < .02:
            return [(most, pieces_of(whole))]
        return list(whole.items())

    def shade(self, pieces, family):
        """The paint of one family for a whole plate."""
        seen = look(self.shades, pieces[..., 3:5].mean(1))
        chance = self.rng.uniform()
        if family == LIGHT:
            return SLATE if (seen == SLATE).mean() > .7 or chance < .02 else PALE if chance < .16 else WHITE
        return OCHRE if (seen == OCHRE).sum() > (seen == RUST).sum() else BRICK if chance < .08 else RUST

    def plate(self, pieces, sides, frame):
        rise = self.rng.choice([0., .003, .007], p=[.5, .3, .2])
        groups = np.unique(self.group[pieces[:, 0, 7].astype(int)])
        points = pieces[..., :3].reshape(-1, 3)
        low, high = points.min(0) - RIM, points.max(0) + RIM
        near = [(a, b, m, bulge, g) for g in groups for a, b, m, bulge in self.lines[g]
                if (np.minimum(a, b) < high).all() and (np.maximum(a, b) > low).all()]
        fixed = self.fixed[int(pieces[0, 0, 7])]
        parts = [(fixed, pieces)] if fixed >= 0 else self.painted(pieces)
        coats = {}
        turn, shift = self.rng.integers(0, 4), self.rng.uniform(0, 1, 2)
        far = lambda shapes, line: self.flat(shapes) @ line[:2] + line[2]
        for family, some in parts:
            paint = fixed if fixed >= 0 else coats.setdefault(family, self.shade(some, family))
            core = some
            for i, line in enumerate(sides):
                # The part of the plate that lies nearest to this side.
                mine = cut(some, far(some, line) - GAP)[1]
                core = cut(core, far(core, line) - RIM)[1]
                for j, other in enumerate(sides):
                    if j != i and len(mine):
                        gap = far(mine, other) - far(mine, line)
                        mine = cut(mine, gap)[1]
                if not len(mine):
                    continue
                mine = cut(mine, far(mine, line) - RIM)[0]
                for band in cut(mine, far(mine, line) - GAP - RAMP):
                    self.put(paint, band, near, rise, frame, turn, shift, line)
            self.put(paint, core, near, rise, frame, turn, shift, None)
            # Fittings need one flat face with one paint.
            face = self.group[some[:, 0, 7].astype(int)]
            for group in np.unique(face):
                if paint < METAL:
                    self.cells.append(dict(paint=paint, pieces=some[face == group], frame=frame, rise=rise, axes=self.axes))

    def put(self, paint, some, near, rise, frame, turn, shift, line):
        """Add a part of a plate. `line` is the side of the plate that the
        part runs along."""
        for a, b, m, bulge, group in near:
            for step in (*(ROUND if bulge else HOLLOW)[1:, 0], *([RIM] if bulge and line is None else [])):
                if len(some):
                    close = (self.group[some[:, 0, 7].astype(int)] == group) & (segment(some[..., :3], a, b).min(1) < step)
                    if close.any():
                        some = np.concatenate([some[~close], *cut(some[close], (some[close][..., :3] - a) @ m - step)])
        if not len(some):
            return
        tris = np.concatenate([some[:, [0, i, i + 1]] for i in range(1, WIDE - 1)])
        tris = tris[np.linalg.norm(np.cross(tris[:, 1, :3] - tris[:, 0, :3], tris[:, 2, :3] - tris[:, 0, :3]), axis=1) > 1e-8]
        if not len(tris):
            return
        at = self.flat(tris)
        uv = at @ frame.T / TILE
        for _ in range(turn):
            uv = np.stack([-uv[..., 1], uv[..., 0]], -1)
        uv = uv + shift
        height, kind = np.full(at.shape[:2], float(rise)), np.zeros(len(tris), int)
        if line is not None:
            away = at @ line[:2] + line[2]
            height = -DEEP + (DEEP + rise) * np.clip((away - GAP) / RAMP, 0, 1)
            uv = np.stack([at @ [-line[1], line[0]] / RIM_TILE + shift[0], .25 * np.clip(away / RIM, .01, .99)], -1)
            kind[:] = 1
        drop, best = np.zeros(at.shape[:2]), np.full(len(tris), RIM)
        for a, b, m, bulge, group in near:
            mine = self.group[tris[:, 0, 7].astype(int)] == group
            if not mine.any():
                continue
            shape, away = ROUND if bulge else HOLLOW, segment(tris[mine][..., :3], a, b)
            drop[mine] = np.maximum(drop[mine], np.interp(away, shape[:, 0], shape[:, 1]))
            if bulge and line is None:
                middle = away.mean(1)
                index = np.flatnonzero(mine)[middle < best[mine]]
                best[index] = segment(tris[index][..., :3], a, b).mean(1)
                along = (tris[index][..., :3] - a) @ unit(b - a) / RIM_TILE
                uv[index] = np.stack([along + shift[0], .5 - .25 * np.clip(segment(tris[index][..., :3], a, b) / RIM, .01, .99)], -1)
                kind[index] = 1
        self.made.append((np.full(len(tris), paint), kind, tris, np.minimum(height, rise * (drop == 0) + height * (drop > 0) - drop), uv))

    def surfaces(self):
        """One mesh for each material, with its light places."""
        paint, kind, tris, height, uv = (np.concatenate(column) for column in zip(*self.made))
        moved = sunk(tris[..., :3], -height)
        # Where faces meet at a sharp angle, a corner would run far away.
        step = moved - tris[..., :3]
        far = np.linalg.norm(step, axis=-1, keepdims=True)
        moved = tris[..., :3] + step * np.minimum(1, .075 / np.maximum(far, 1e-9))
        out = {}
        for p in range(len(PAINT)):
            for k in (0, 1):
                mine = (paint == p) & (kind == k)
                if mine.any():
                    skin = PAINT[p] + ('_rim' if k == 1 and p < METAL else '')
                    out.setdefault(skin, []).append((moved[mine], np.concatenate([uv[mine], tris[mine][..., 5:7]], -1)))
        # One dark core lies under the whole hull, also under the machinery. It
        # has no gaps and shows from both sides, so that a slit between two
        # parts never leads to the sky behind the ship.
        soup = self.soup[..., :3].round(2)
        lower = sunk(soup, np.full(soup.shape[:2], UNDER)) - soup
        far = np.linalg.norm(lower, axis=-1, keepdims=True)
        core = np.concatenate([soup + lower * np.minimum(1, .075 / np.maximum(far, 1e-9)),
                               np.concatenate([self.soup[..., :2] / TILE, self.places], -1)], -1)
        # The raised floor over the ramp only shows from above, so that a
        # player below can look up into the shaft.
        middle = soup.mean(1)
        floor = (self.normal[:, 2] > .9) & (abs(middle - [-5.8, 5.35, -1.05]) < [3.1, 1.5, .08]).all(1)
        core = np.concatenate([core[~floor], core[~floor][:, ::-1]])
        out.setdefault('ds_black', []).append((core[..., :3], core[..., 3:]))
        # Normals are found over all materials, so that no seam shows.
        made = {}
        for skin, parts in out.items():
            soup, corners = (np.concatenate(c) for c in zip(*parts))
            solid = np.linalg.norm(np.cross(soup[:, 1] - soup[:, 0], soup[:, 2] - soup[:, 0]), axis=1) > 1e-9
            made[skin] = joined(soup[solid], corners[solid], np.cos(np.radians(32)))
        return made


def segment(points, a, b):
    """The distance of points from a line between two ends."""
    way = b - a
    t = np.clip((points - a) @ way / (way @ way), 0, 1)
    return np.linalg.norm(points - a - t[..., None] * way, axis=-1)


def groups(points, faces, turn):
    """Triangles that touch, grouped where they turn by less than `turn`."""
    name = weld(points)[faces]
    normal = unit(np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]]))
    group = np.arange(len(faces))
    owner = {}
    for i, tri in enumerate(name):
        for k in range(3):
            owner.setdefault(tuple(sorted((tri[k], tri[(k + 1) % 3]))), []).append(i)
    pairs = np.array([(a, b) for t in owner.values() for a in t for b in t
                      if a < b and normal[a] @ normal[b] > turn]).reshape(-1, 2).astype(int)
    while len(pairs):
        low = np.minimum(group[pairs[:, 0]], group[pairs[:, 1]])
        before = group.copy()
        np.minimum.at(group, pairs[:, 0], low)
        np.minimum.at(group, pairs[:, 1], low)
        if (group == before).all():
            break
    return [np.flatnonzero(group == g) for g in np.unique(group)]


class Patch:
    """A flat patch of the hull with a frame: x along it and z outwards."""

    def __init__(self, tris):
        area = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        self.out = unit(area.sum(0))
        points = tris.reshape(-1, 3)
        self.middle = points.mean(0)
        flat = points - self.middle
        flat = flat - (flat @ self.out)[:, None] * self.out
        # The longest edge gives a better direction than the spread does.
        # Only edges of one triangle count, because the others are diagonals.
        ends = np.stack([tris, np.roll(tris, -1, 1)], 2).reshape(-1, 2, 3)
        key = [tuple(sorted(map(tuple, e))) for e in (ends.round(2) + 0.).tolist()]
        edges = np.array([e[1] - e[0] for e, k in zip(ends, key) if key.count(k) == 1] or ends[:, 1] - ends[:, 0])
        x = unit(edges[np.linalg.norm(edges, axis=1).argmax()])
        x = unit(x - (x @ self.out) * self.out)
        self.turn = np.stack([x, np.cross(self.out, x), self.out], 1)
        self.tris = (tris - self.middle) @ self.turn
        self.low, self.high = self.tris.min((0, 1)), self.tris.max((0, 1))

    def runs(self, y):
        """Where the line at `y` lies on the patch."""
        found = []
        for tri in self.tris:
            side = tri[:, 1] - y
            if side.min() >= 0 or side.max() <= 0:
                continue
            xs = [tri[i, 0] + (tri[j, 0] - tri[i, 0]) * side[i] / (side[i] - side[j])
                  for i, j in ((0, 1), (1, 2), (2, 0)) if side[i] * side[j] < 0]
            xs += [tri[i, 0] for i in range(3) if side[i] == 0]
            found.append((min(xs), max(xs)))
        out = []
        for a, b in sorted(found):
            if out and a <= out[-1][1] + .01:
                out[-1][1] = max(out[-1][1], b)
            else:
                out.append([a, b])
        return out

    def holds(self, low, high):
        """Whether a rectangle lies on the patch."""
        for y in np.linspace(low[1], high[1], 4):
            if not any(a <= low[0] and b >= high[0] for a, b in self.runs(y)):
                return False
        return True


def teeth(kit, starts, wide, y0, y1, high):
    """A row of plain ribs without undersides."""
    for x in starts:
        a, b = x + wide, (y0, y1)
        for corners, out in (([(x, b[0], high), (a, b[0], high), (a, b[1], high), (x, b[1], high)], (0, 0, 1)),
                             ([(x, b[0], 0), (x, b[0], high), (x, b[1], high), (x, b[1], 0)], (-1, 0, 0)),
                             ([(a, b[0], 0), (a, b[0], high), (a, b[1], high), (a, b[1], 0)], (1, 0, 0)),
                             ([(x, b[0], 0), (a, b[0], 0), (a, b[0], high), (x, b[0], high)], (0, -1, 0)),
                             ([(x, b[1], 0), (a, b[1], 0), (a, b[1], high), (x, b[1], high)], (0, 1, 0))):
            kit.add('eh_metal', corners, [out] * 4, [[0, 1, 2], [0, 2, 3]])


def louvre(kit, at, size, high, skin='eh_metal', count=6):
    """A grey block with slanted teeth, as on the Remake's nose."""
    x, y, z = at
    kit.block('ds_dark', (x - size[0] / 2 - .02, y - size[1] / 2 - .02, z - .01), (x + size[0] / 2 + .02, y + size[1] / 2 + .02, z + .015), .005)
    step = size[0] / count
    for index in range(count):
        a = x - size[0] / 2 + index * step
        kit.block(skin, (a + step * .10, y - size[1] / 2, z), (a + step * .80, y + size[1] / 2, z + high), high * .22,
                  turn=tilt(-9, 1), middle=(a + step / 2, y, z))


def conduit(kit, at, long, z, rng):
    """Two rods between end boxes, held by clamps."""
    x, y = at
    for side in (-.045, .045):
        kit.turned('eh_gun', [(0, .022), (long, .022)], (x - long / 2, y + side, z + .045), (1, 0, 0), 8)
    for t in (-.5, .5):
        crate(kit, 'eh_metal', (x + long * t - .09, y - .10, z - .01), (x + long * t + .09, y + .10, z + .09), .018)
    for t in np.arange(-long / 2 + .3, long / 2 - .25, .42):
        crate(kit, 'eh_metal', (x + t - .025, y - .085, z - .01), (x + t + .025, y + .085, z + .078), .008)
    if rng.uniform() < .6:
        crate(kit, 'eh_metal', (x - long * .22, y - .075, z + .02), (x + long * .12, y + .075, z + .115), .016)


def hatch(kit, at, radius, z, coat):
    kit.turned(coat, [(0, radius * 1.18), (.022, radius * 1.18), (.030, radius * 1.13), (.030, radius * 1.02), (.008, radius)], (*at, z), (0, 0, 1), 36)
    kit.turned('eh_metal', [(.008, radius), (.040, radius * .94), (.050, radius * .88), (.050, radius * .70), (.034, radius * .66), (.034, 0)],
               (*at, z), (0, 0, 1), 36)
    for side in (-.28, .28):
        crate(kit, 'eh_metal', (at[0] - radius * .5, at[1] + side * radius - .022, z + .02), (at[0] + radius * .5, at[1] + side * radius + .022, z + .062), .008)


def crate(kit, skin, low, high, bevel=.008, edge=None):
    """A chamfered box that stands on a surface, so it has no underside."""
    low, high = np.minimum(low, high).astype('f8'), np.maximum(low, high).astype('f8')
    bevel = min(bevel, (high - low).min() * .45)
    around = np.array([[0, 0], [1, 0], [1, 1], [0, 1]])
    outer = low[:2] + around * (high - low)[:2]
    inner = low[:2] + bevel + around * ((high - low)[:2] - 2 * bevel)
    ring = lambda flat, z: np.column_stack([flat, np.full(4, z)])
    top, rim, foot = ring(inner, high[2]), ring(outer, high[2] - bevel), ring(outer, low[2])
    kit.add(skin, top, np.tile([0., 0, 1], (4, 1)), [[0, 1, 2], [0, 2, 3]])
    out = np.array([[0., -1, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0]])
    after = [1, 2, 3, 0]
    quads = np.arange(16).reshape(4, 4)
    faces = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    side = np.stack([foot, foot[after], rim[after], rim], 1).reshape(-1, 3)
    kit.add(skin, side, np.repeat(out, 4, 0), faces)
    lean = np.repeat(out, 4, 0) + np.tile([[0., 0, 0], [0, 0, 0], [0, 0, 1.6], [0, 0, 1.6]], (4, 1))
    kit.add(edge or skin, np.stack([rim, rim[after], top[after], top], 1).reshape(-1, 3), lean, faces)


def raised(kit, low, high, z, thick, coat, rng, notch=True):
    """A thin plate over a dark joint. Mostly one corner is stepped."""
    low, high = np.asarray(low), np.asarray(high)
    size = high - low
    crate(kit, 'ds_dark', (*(low - .009), z - .01), (*(high + .009), z + .003), .003)
    edge = coat + '_edge' if coat in PAINT[:6] else coat
    if notch and size.min() > .22 and rng.uniform() < .7:
        bite = size * rng.uniform(.25, .45, 2)
        flip = rng.integers(0, 2, 2)
        a = [low.copy(), high.copy()]
        b = [low.copy(), high.copy()]
        if flip[0]:
            a[0][0] += bite[0]
            b[1][0] = a[0][0]
        else:
            a[1][0] -= bite[0]
            b[0][0] = a[1][0]
        if flip[1]:
            b[0][1] += bite[1]
        else:
            b[1][1] -= bite[1]
        for part in (a, b):
            crate(kit, coat, (*part[0], z - .005), (*part[1], z + thick), .006, edge=edge)
    else:
        crate(kit, coat, (*low, z - .005), (*high, z + thick), .006, edge=edge)


def dress(kit, patch, coat, z, rng, dense=1.):
    """Panels and fittings spread over a flat patch, without overlaps."""
    low, high = patch.low[:2] + .10, patch.high[:2] - .10
    size = high - low
    taken = []

    def place(half_):
        for _ in range(14):
            if (size <= 2 * half_).any():
                return None
            at = rng.uniform(low + half_, high - half_)
            if all((np.abs(at - o) > half_ + h + .03).any() for o, h in taken) and patch.holds(at - half_ - .03, at + half_ + .03):
                taken.append((at, half_))
                return at
        return None
    area = max(size[0], 0) * max(size[1], 0)
    for _ in range(int(np.ceil(area * .75 * dense))):
        half_ = np.array([rng.uniform(.22, .62), rng.uniform(.14, .36)])
        half_ = half_[::rng.choice([1, -1])]
        at = place(half_)
        if at is not None:
            thick = rng.choice([.010, .016, .026])
            raised(kit, at - half_, at + half_, z, thick, coat, rng)
            if half_.min() > .24 and rng.uniform() < .55:
                small = half_ * rng.uniform(.3, .5)
                raised(kit, at - small, at + small, z + thick, .012, coat if rng.uniform() < .7 else 'eh_metal', rng, False)
    for _ in range(int(np.ceil(area * 1.5 * dense))):
        kind = rng.uniform()
        if kind < .16:
            half_ = np.array([rng.uniform(.18, .32), rng.uniform(.10, .16)])
            at = place(half_)
            if at is not None:
                louvre(kit, (*at, z), half_ * 2, .055, rng.choice(['eh_metal', coat]), rng.integers(4, 8))
        elif kind < .28:
            half_ = np.array([rng.uniform(.35, .85), .11])
            at = place(half_)
            if at is not None:
                conduit(kit, at, half_[0] * 1.8, z, rng)
        elif kind < .34:
            radius = rng.uniform(.13, .24)
            at = place(np.array([radius, radius]) * 1.2)
            if at is not None:
                hatch(kit, at, radius, z, coat)
        elif kind < .41:
            # A sunk opening with parts inside, in a thin frame.
            half_ = np.array([rng.uniform(.15, .34), rng.uniform(.09, .16)])
            at = place(half_)
            if at is not None:
                crate(kit, 'ds_black', (*(at - half_), z - .01), (*(at + half_), z + .004), .002)
                for a, b in (((-1, -1), (1, -.80)), ((-1, .80), (1, 1)), ((-1, -.8), (-.90, .8)), ((.90, -.8), (1, .8))):
                    crate(kit, coat, (*(at + half_ * a), z - .005), (*(at + half_ * b), z + .030), .006, edge=coat + '_edge' if coat in PAINT[:6] else coat)
                for x in np.arange(-half_[0] * .72, half_[0] * .66, .085):
                    crate(kit, rng.choice(['eh_gun', 'eh_metal']), (at[0] + x, at[1] - half_[1] * rng.uniform(.3, .65), z),
                              (at[0] + x + .055, at[1] + half_[1] * rng.uniform(.3, .65), z + rng.uniform(.010, .024)), .004)
        elif kind < .70:
            half_ = np.array([rng.uniform(.05, .20), rng.uniform(.03, .07)])[::rng.choice([1, -1])]
            at = place(half_)
            if at is not None:
                crate(kit, 'eh_metal', (*(at - half_), z - .005), (*(at + half_), z + rng.uniform(.02, .06)), .010)
        else:
            count = rng.integers(3, 6)
            half_ = np.array([count * .030, .055])
            at = place(half_)
            if at is not None:
                for index in range(count):
                    x = at[0] + (index - (count - 1) / 2) * .056
                    crate(kit, coat, (x - .015, at[1] - .05, z - .005), (x + .015, at[1] + .05, z + .022), .006, edge='eh_metal')


def machinery(tris, seed, scale=1.25, hoses=True):
    """Pipes, valves, ribs and boxes on a patch where the original paints
    them. Frames part it into bays, and each bay has parts of its own. A
    larger `scale` gives fewer and larger parts."""
    patch = Patch(tris / scale)
    kit, rng = Kit(seed), np.random.default_rng(seed)
    size = patch.high - patch.low
    tall = size[1]
    x = patch.low[0]
    while x < patch.high[0] - .12:
        end = min(x + rng.uniform(.55, 1.5), patch.high[0])
        middle = (x + end) / 2
        kind = rng.uniform()
        rows = np.arange(patch.low[1] + .07, patch.high[1] - .05, rng.choice([.10, .13, .17]))
        for number, y in enumerate(rows):
            for a, b in patch.runs(y):
                a, b = max(a, x) + .03, min(b, end) - .03
                if b - a < .12:
                    continue
                role = rng.uniform() if kind < .55 else kind
                if role < .40:
                    radius = rng.choice([.020, .030, .045])
                    level = radius + rng.uniform(0, .05)
                    skin = rng.choice(['eh_metal', 'eh_gun', 'eh_burnt', 'eh_pale'], p=[.45, .30, .15, .10])
                    kit.turned(skin, [(0, 0), (0, radius), (b - a, radius), (b - a, 0)], (a, y, level), (1, 0, 0), 8)
                    for t in (a + .04, b - .07):
                        kit.turned('eh_metal', [(0, radius), (0, radius * 1.35), (.03, radius * 1.35), (.03, radius)], (t, y, level), (1, 0, 0), 8)
                elif role < .62:
                    teeth(kit, np.arange(a, b - .04, .070), .040, y - .040, y + .040, rng.uniform(.04, .11))
                elif role < .80:
                    # A row of round valves.
                    for t in np.arange(a + .06, b - .05, .19):
                        kit.turned('eh_metal', [(0, .056), (.05, .056), (.062, .046), (.045, .034), (.045, .0)], (t, y, 0), (0, 0, 1), 12)
                        kit.turned('eh_gun', [(.045, .024), (.075, .020), (.075, 0)], (t, y, 0), (0, 0, 1), 8)
                else:
                    t = a
                    while t < b - .06:
                        w = min(rng.uniform(.06, .30), b - t)
                        crate(kit, rng.choice(['eh_metal', 'eh_gun', 'eh_pale'], p=[.6, .28, .12]), (t, y - .05, 0), (t + w - .015, y + .05, rng.uniform(.03, .14)), .010, edge='eh_metal')
                        t += w
        # A bracket between two bays.
        for a, b in patch.runs(patch.low[1] + tall * .5):
            if a < end < b - .1:
                for lo, hi, high in ((.02, .98, .06), (.10, .24, .16), (.76, .90, .16)):
                    crate(kit, 'eh_metal', (end - .028, patch.low[1] + tall * lo, 0), (end + .028, patch.low[1] + tall * hi, high), .008)
        x = end
    for _ in range(int(size[0] * .8) if hoses else 0):
        # Hoses cross the bays.
        y0, y1 = rng.uniform(patch.low[1] + tall * .15, patch.high[1] - tall * .15, 2)
        a = rng.uniform(patch.low[0], patch.high[0])
        b = a + rng.uniform(.5, 1.3)
        if patch.holds((a, min(y0, y1) - .03), (b, max(y0, y1) + .03)):
            kit.pipe(rng.choice(['eh_gun', 'eh_metal']), [(a, y0, .02), (a + .10, y0, .13), ((a + b) / 2, (y0 + y1) / 2, .16), (b - .10, y1, .13), (b, y1, .02)],
                     rng.choice([.014, .022]), 8, 4)
    for skin, parts in kit.parts.items():
        kit.parts[skin] = [(points * scale, *rest) for points, *rest in parts]
    return moved(kit, patch.turn, patch.middle * scale)


def fitted(cells):
    """Panels and fittings on the plates."""
    out = Kit(9)
    for number, cell in enumerate(cells):
        pieces = cell['pieces']
        if cell['paint'] in (METAL, HOLE) or covered(pieces[..., :3]).any():
            continue
        tris = np.concatenate([pieces[:, [0, i, i + 1], :3] for i in range(1, WIDE - 1)])
        area = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        size = np.linalg.norm(area, axis=1)
        tris, area, size = tris[size > 1e-7], area[size > 1e-7], size[size > 1e-7]
        # On a plate that bends, the fittings go on its largest face.
        face = unit(area)
        alike = face @ face.T > .9995
        same = alike[(alike * size).sum(1).argmax()]
        tris, area, size = tris[same], area[same], size[same]
        if size.sum() / 2 < .3:
            continue
        up = unit(area.sum(0))
        i, j = cell['axes']
        x = np.zeros(3)
        x[[i, j]] = cell['frame'][0]
        x = unit(x - (x @ up) * up)
        patch = Patch(tris)
        patch.turn = np.stack([x, np.cross(up, x), up], 1)
        patch.tris = (tris - patch.middle) @ patch.turn
        patch.low, patch.high = patch.tris.min((0, 1)), patch.tris.max((0, 1))
        kit = Kit(4000 + number)
        # The belly is seen from far less often than the top and the sides.
        dress(kit, patch, PAINT[cell['paint']], cell['rise'], np.random.default_rng(4000 + number), .5 if up[2] < -.6 else 1.)
        if kit.parts:
            out.merge(moved(kit, patch.turn, patch.middle))
    return out


def above(tris, x, y):
    """The highest place of the hull over a point, or None."""
    a, b, c = (tris[:, i, :2] for i in range(3))
    across = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
    at = np.array([x, y])
    whole = across(b - a, c - a)
    good = np.abs(whole) > 1e-9
    whole = np.where(good, whole, 1)
    u, v = across(at - a, c - a) / whole, across(b - a, at - a) / whole
    good &= (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
    if not good.any():
        return None
    return float((tris[:, 0, 2] + u * (tris[:, 1, 2] - tris[:, 0, 2]) + v * (tris[:, 2, 2] - tris[:, 0, 2]))[good].max())


def traced(tris, path):
    """The parts of a path over the hull that meet no step or housing."""
    out, part = [], []
    for x, y in path:
        z = above(tris, x, y)
        point = None if z is None or z < -.2 or covered(np.array([x, y, z])) else np.array([x, y, z])
        if point is None or (part and abs(point[2] - part[-1][2]) > .12):
            out.append(part)
            part = []
        if point is not None:
            part.append(point)
    out.append(part)
    return [np.array(p) for p in out if len(p) > 6]


def rails(tris):
    """Rails along the seams of the round hull, and the thick beam with
    collars along its front edge."""
    kit, rng = Kit(28), np.random.default_rng(28)
    for side in (-1, 1):
        for part in traced(tris, [(1.50, side * y) for y in np.arange(2.75, 13.9, .12)]):
            part = part + [-.02, 0, .02]
            kit.pipe('eh_white', part[::4], .15, 18, 4)
            far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(part, axis=0), axis=1))])
            for t in np.arange(.5, far[-1] - .2, 1.35):
                at = np.array([np.interp(t, far, part[:, i]) for i in range(3)])
                way = unit(np.array([np.interp(t + .05, far, part[:, i]) for i in range(3)]) - at)
                kit.turned('eh_metal', [(-.10, .15), (-.10, .185), (-.03, .185), (-.03, .172), (.03, .172), (.03, .185), (.10, .185), (.10, .15)], at, way, 24)
        for angle in np.arange(10, 90, 10):
            way = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle)) * side])
            start = rng.choice([3.2, 4.2, 6.4])
            for part in traced(tris, [HUB + way * r_ for r_ in np.arange(start, 12.6, .15)]):
                kit.pipe('eh_metal', part[::4] + [0, 0, .012], .017, 6, 3)
                for at in part[4::9]:
                    crate(kit, 'eh_metal', at - [.035, .035, .01], at + [.035, .035, .038], .008)
        for radius in (6.4, 10.6):
            arc = np.radians(np.arange(3, 90, .9))
            for part in traced(tris, np.array(HUB) + radius * np.stack([np.cos(arc), np.sin(arc) * side], 1)):
                kit.pipe('eh_metal', part[::3] + [0, 0, .012], .020, 6, 3)
        # Handrails stand on the white outer ring.
        for angle in (14, 33, 52, 71):
            arc = np.radians(np.linspace(angle, angle + 7, 9))
            for part in traced(tris, np.array(HUB) + 11.4 * np.stack([np.cos(arc), np.sin(arc) * side], 1)):
                up = np.array([0, 0, .11])
                kit.pipe('eh_metal', np.concatenate([part[:1], part[:1] + up * .8, part[1:-1] + up, part[-1:] + up * .8, part[-1:]]), .026, 10, 4)
                for at in (part[0], part[-1]):
                    crate(kit, 'eh_metal', at - [.07, .07, .01], at + [.07, .07, .04], .012)
    return kit


def nose():
    """The rounded edges of the nose, its front, and the silver plates."""
    kit, rng = Kit(29), np.random.default_rng(29)
    r_ = .31
    arc = np.radians(np.linspace(0, 90, 10))

    def bar(coat, start, stop, first, second, joints):
        """A quarter of a round bar, in lengths with gaps between them."""
        start, stop, first, second = (np.asarray(v, 'f8') for v in (start, stop, first, second))
        ring = np.cos(arc)[:, None] * first + np.sin(arc)[:, None] * second
        kit.grid('ds_black', np.stack([start + ring * (r_ - .025), stop + ring * (r_ - .025)]), np.stack([ring] * 2))
        for edge, way in ((first, -second), (second, -first)):
            back = np.stack([np.stack([start, start + edge * r_]), np.stack([stop, stop + edge * r_])])
            kit.grid(coat, back, np.broadcast_to(way, back.shape))
        for end, way in ((start, unit(start - stop)), (stop, unit(stop - start))):
            fan = np.concatenate([[end], end + ring * r_])
            kit.add(coat, fan, np.tile(way, (len(fan), 1)), [[0, i, i + 1] for i in range(1, len(ring))])
        ts = np.concatenate([[0], joints, [1]])
        for a, b in zip(ts[:-1], ts[1:]):
            ends = [start + (stop - start) * t for t in (a, b)]
            kit.plate(coat, np.stack([end + ring * r_ for end in ends]), unit(first + second), .007, .012, .03)
    for y, side in ((-1.34, -1), (1.36, 1)):
        out = (0, side, 0)
        bar('eh_rust', (-16.04, y, 3.68), (-9.0, y, 3.68), out, (0, 0, 1), [.17, .42, .70])
        bar('eh_rust', (-8.68, y, 3.68), (-1.9, y, 3.68), out, (0, 0, 1), [.26, .55, .80])
        bar('eh_rust', (-16.04, y, 1.45), (-16.04, y, 3.68), (-1, 0, 0), out, [.45])
        # The round corner where three edges meet.
        a, b = np.meshgrid(arc, arc, indexing='ij')
        ball = np.stack([-np.cos(a) * np.cos(b), side * np.cos(a) * np.sin(b), np.sin(a)], -1)
        kit.grid('eh_rust', np.array([-16.04, y, 3.68]) + ball * r_, ball)
        # A mirror-bright plate wraps the side near the nose.
        shape = np.array([[[-16.0, 0, 3.10], [-15.30, 0, 3.10]], [[-16.0, 0, 2.52], [-15.30, 0, 2.52]], [[-15.86, 0, 2.18], [-15.44, 0, 2.18]]])
        for grid in (shape[:2], shape[1:]):
            kit.plate('eh_chrome', grid + [0, y + side * (r_ + .045), 0], out, .0, .014, .06)
        for x, z in ((-15.92, 3.02), (-15.38, 3.02), (-15.92, 2.60), (-15.38, 2.60)):
            kit.bolts('eh_gun', [(x, y + side * (r_ + .045), z)], out, .022)
        for z in (1.55, 1.80):
            crate(kit, 'eh_chrome', (-15.98, y + side * (r_ - .02), z - .018), (-15.50, y + side * (r_ + .06), z + .018), .008)
    bar('eh_rust', (-16.04, -1.34, 3.68), (-16.04, 1.36, 3.68), (-1, 0, 0), (0, 0, 1), [.5])
    # The nose's front has nested raised panels on both sides of the middle.
    face = Kit(30)
    for a, b, thick, coat in (((-1.20, .10), (-.86, 1.05), .030, 'eh_rust'), ((-1.20, -.98), (-.92, -.02), .022, 'eh_rust'), ((-.74, .52), (-.12, 1.05), .040, 'eh_rust'),
                              ((-.62, .62), (-.30, .94), .062, 'eh_rust'), ((-.74, -.20), (-.42, .40), .028, 'eh_rust'), ((-.32, -.36), (-.05, .40), .046, 'eh_rust'),
                              ((-.80, -1.05), (-.10, -.48), .034, 'eh_rust'), ((-.62, -.92), (-.26, -.62), .058, 'eh_rust'), ((-1.12, .66), (-1.0, .92), .055, 'eh_metal'),
                              ((-1.10, -.66), (-.99, -.46), .050, 'eh_metal')):
        for side in (-1, 1):
            low, high = np.array([a[0] * side, a[1]]), np.array([b[0] * side, b[1]])
            raised(face, np.minimum(low, high), np.maximum(low, high), 0, thick, coat, rng, False)
    for y, long in ((1.16, 2.2), (-1.14, 2.2), (.46, .9)):
        face.block('eh_metal', (-long / 2, y - .014, 0), (long / 2, y + .014, .035), .006)
    kit.merge(moved(face, np.array([[0, 0, -1.], [-1, 0, 0], [0, 1, 0]]), np.array([-16.34, .01, 2.42])))
    # The block below the window.
    face = Kit(31)
    raised(face, (-1.05, -.34), (-.30, .34), 0, .030, 'eh_rust', rng)
    raised(face, (.25, -.30), (.62, .34), 0, .034, 'eh_ochre', rng, False)
    raised(face, (.74, -.34), (1.10, .10), 0, .024, 'eh_rust', rng, False)
    face.bolts('eh_metal', [(1.0, .26, 0), (-.18, .28, 0), (-.18, -.28, 0)], (0, 0, 1), .032)
    kit.merge(moved(face, np.array([[0, 0, -1.], [-1, 0, 0], [0, 1, 0]]), np.array([-16.34, .01, -1.05])))
    return kit


def nozzles():
    """The two main engines, dark green and burnt as in the original."""
    kit = Kit(21)
    for side in (-1, 1):
        at = np.array([14.36, side * 4.05, 1.125])
        kit.turned('eh_green', [(0, 2.20), (.52, 2.19), (.56, 2.23), (.68, 2.23), (.72, 2.17), (1.05, 2.05), (1.16, 1.97), (1.18, 1.90),
                                (1.14, 1.84), (.95, 1.80)], at, (1, 0, 0), 72)
        kit.turned('eh_burnt', [(.95, 1.80), (.50, 1.70), (.48, 1.62), (.12, 1.55)], at, (1, 0, 0), 72)
        kit.turned('ds_dark', [(.12, 1.55), (.12, 1.20), (.20, 1.16), (.20, .74), (.10, .70), (.10, .0)], at, (1, 0, 0), 72)
        kit.turned('eh_metal', [(.10, .62), (.34, .52), (.52, .30), (.58, .0)], at, (1, 0, 0), 40)
        kit.turned('eh_white', [(-.55, 2.20), (-.50, 2.32), (.10, 2.32), (.14, 2.29), (.14, 2.18)], at, (1, 0, 0), 72)
        for t, wide in ((.58, .08), (.90, .05)):
            size = 2.24 if t < .6 else 2.14
            kit.turned('eh_metal', [(t, size - .10), (t, size + .035), (t + wide, size + .035), (t + wide, size - .10)], at, (1, 0, 0), 72)
        for index in range(48):
            rib = Kit(600 + index)
            rib.block('eh_gun' if index % 4 else 'eh_metal', (.20, -.055, 2.16), (.57, .055, 2.240), .012)
            kit.merge(moved(rib, tilt(index * 7.5, 0), at))
        for index in range(36):
            turn = tilt(index * 10, 0)
            petal = Kit(300 + index)
            petal.block('eh_burnt', (.52, -.115, 1.60), (1.02, .115, 1.71), .010)
            kit.merge(moved(petal, turn, at))
            if index % 3 == 0:
                clamp = Kit(400 + index)
                clamp.block('eh_metal', (.10, -.10, 2.17), (.46, .10, 2.25), .014)
                clamp.block('ds_dark', (.18, -.05, 2.24), (.38, .05, 2.28), .008)
                kit.merge(moved(clamp, turn, at))
            vane = Kit(500 + index)
            vane.block('eh_metal', (.13, -.02, .74), (.24, .02, 1.50), .006, turn=tilt(28, 2), middle=(.18, 0, 1.1))
            kit.merge(moved(vane, turn, at))
    return kit


# The engine housings: x, and the middle's y and z and the radius there.
HOUSING = np.array([[4.2, 2.50, 2.75, .80], [4.6, 2.55, 2.70, 1.10], [5.5, 2.75, 2.65, 1.32], [7.5, 3.02, 2.30, 1.56],
                    [9.5, 3.38, 1.95, 1.82], [11.5, 3.76, 1.62, 2.08], [13.5, 4.03, 1.30, 2.27], [14.34, 4.05, 1.16, 2.27]])


def housing(x):
    return np.stack([np.interp(x, HOUSING[:, 0], HOUSING[:, i]) for i in (1, 2, 3)], -1)


def covered(points):
    """Whether points lie inside one of the engine housings."""
    y, z, radius = np.moveaxis(housing(points[..., 0]), -1, 0)
    inside = np.hypot(np.abs(points[..., 1]) - y, points[..., 2] - z) < radius + .12
    return inside & (points[..., 0] > 4.2) & (points[..., 0] < 14.4)


def housings():
    """Two ringed tubes, from the turret to the engines."""
    kit, rng = Kit(23), np.random.default_rng(23)

    def shell(x0, x1, a0, a1, grow, count=2):
        x, a = np.linspace(x0, x1, count), np.radians(np.linspace(a0, a1, max(3, int(abs(a1 - a0) / 5))))
        y, z, radius = np.moveaxis(housing(x), -1, 0)
        radius = radius + grow
        return np.stack([np.repeat(x[:, None], len(a), 1), y[:, None] + radius[:, None] * np.cos(a),
                         z[:, None] + radius[:, None] * np.sin(a)], -1)
    stops = np.concatenate([[4.2, 4.6, 5.5], np.linspace(6.5, 10.6, 5), [11.5, 12.5, 13.5, 14.34]])
    for number, (x0, x1) in enumerate(zip(stops[:-1], stops[1:])):
        coat = 'eh_rust' if x1 < 10.7 else 'eh_ochre' if x1 < 13.4 else 'eh_white'
        cuts = [-40, *(np.array([18, 58, 100, 142]) + rng.uniform(-9, 9, 4)), 220]
        kit.grid('ds_black', shell(x0, x1, -40, 220, -.02), kit.facing(shell(x0, x1, -40, 220, -.02), (0, 0, 1)))
        for a0, a1 in zip(cuts[:-1], cuts[1:]):
            grid = shell(x0, x1, a0, a1, .012)
            out = np.array([0, np.cos(np.radians((a0 + a1) / 2)), np.sin(np.radians((a0 + a1) / 2))])
            kit.plate(coat, grid, out, .008, .010, .03)
        if number > 1 and number % 2 == 0:
            # A raised band covers every second joint.
            for a0, a1 in ((-40, 90), (90, 220)):
                out = np.array([0, np.cos(np.radians((a0 + a1) / 2)), np.sin(np.radians((a0 + a1) / 2))])
                kit.plate('eh_metal', shell(x0 - .07, x0 + .07, a0, a1, .05), out, .004, .014, .06)
        if 1 < number < 9:
            for _ in range(2):
                a, x = rng.uniform(40, 130), rng.uniform(x0 + .25, x1 - .25)
                out = np.array([0, np.cos(np.radians(a)), np.sin(np.radians(a))])
                kit.plate(rng.choice(['eh_metal', coat]), shell(x - rng.uniform(.10, .2), x + rng.uniform(.10, .2), a - 5, a + 5, .06),
                          out, .004, .010, .06)
    y, z, radius = housing(4.2)
    kit.turned('eh_rust', [(0, 0), (0, radius)], (4.2, y, z), (1, 0, 0), 48)
    return both(kit)


def both(kit):
    """The same parts again on the ship's other side."""
    for skin, parts in kit.parts.items():
        kit.parts[skin] = parts + [(p * [1, -1, 1], n * [1, -1, 1], uv + [.37, .21], f[:, ::-1]) for p, n, uv, f in parts]
    return kit


def dome():
    """The turret's glass, in a rusty ring with ribs."""
    kit, middle, size = Kit(24), np.array([.45, 0, 4.22]), np.array([1.12, 1.30, .72])

    def shell(a0, a1, b0, b1, grow=0., count=9):
        a, b = np.radians(np.linspace(a0, a1, count)), np.radians(np.linspace(b0, b1, 9))
        way = np.stack([np.cos(b)[:, None] * np.cos(a), np.cos(b)[:, None] * np.sin(a), np.repeat(np.sin(b)[:, None], count, 1)], -1)
        return middle + way * (size + grow), unit(way / size)
    kit.grid('ds_black', *shell(0, 360, 0, 90, -.10, 49))
    kit.grid('ds_glass', *shell(0, 360, 0, 90, 0., 73))
    for a in range(0, 360, 45):
        grid, normal = shell(a - 2.6, a + 2.6, 2, 74, .022, 3)
        kit.plate('eh_rust', grid, normal.mean((0, 1)), .001, .008, .03)
    for b0, b1, grow in ((72, 82, .03), (-14, 7, .07)):
        for a in range(0, 360, 45):
            grid, normal = shell(a, a + 45, b0, b1, grow)
            kit.plate('eh_rust', grid, normal.mean((0, 1)), .003, .010, .05)
    kit.grid('eh_metal', *shell(0, 360, 80, 90, .035, 33))
    return kit


def tops():
    """Parts that the original leaves open, because nobody sees them from the
    ground: the top of the nose and the mandibles' slots. `caps` closes the rest."""
    kit, rng = Kit(27), np.random.default_rng(27)

    def lid(x0, x1, y0, y1, z, size):
        kit.grid('ds_black', np.array([[[x0, y0, z - .02], [x0, y1, z - .02]], [[x1, y0, z - .02], [x1, y1, z - .02]]]), np.tile([0., 0, 1], (2, 2, 1)))
        stops = np.linspace(x0, x1, max(2, round((x1 - x0) / size) + 1))
        for a, b in zip(stops[:-1], stops[1:]):
            parts = [y0, y1] if rng.uniform() < .4 else [y0, y0 + (y1 - y0) * rng.choice([.3, .5, .7]), y1]
            for c, d in zip(parts[:-1], parts[1:]):
                kit.plate('eh_rust', np.array([[[a, c, z], [a, d, z]], [[b, c, z], [b, d, z]]]), (0, 0, 1), .007, .010, .03)

    def box(skin, x, y, w, d, high, z=3.98, bevel=.012):
        kit.block(skin, (x - w / 2, y - d / 2, z - .005), (x + w / 2, y + d / 2, z + high), bevel)

    def vent(x, y, count=6, z=3.98):
        for index in range(count):
            box('eh_metal', x + (index - (count - 1) / 2) * .10, y, .06, .34, .09, z, .015)
    lid(-16.04, -8.99, -1.34, 1.36, 3.98, 1.7)
    lid(-8.69, -.80, -1.34, 1.36, 3.98, 1.7)
    # The Remake's fittings, from the front to the back.
    rails_ = np.random.default_rng(271)
    louvre(kit, (-12.0, .85, 3.98), (.75, .34), .12)
    louvre(kit, (-8.0, -.85, 3.98), (.80, .34), .12)
    louvre(kit, (-6.9, .85, 3.98), (.80, .34), .12)
    for x, y, long in ((-13.2, -.95, 1.6), (-9.95, -.95, 1.5), (-4.6, .92, 2.0), (-3.0, -.9, 1.6), (-5.9, -.92, 1.5)):
        conduit(kit, (x, y), long, 3.98, rails_)
    hatch(kit, (-9.9, .15), .40, 3.98, 'eh_rust')
    hatch(kit, (-13.1, .35), .34, 3.98, 'eh_rust')
    for x0, x1, y in ((-15.5, -10.6, -.42), (-8.5, -5.6, .42), (-5.2, -2.0, .0)):
        kit.block('ds_dark', (x0, y - .022, 3.97), (x1, y + .022, 3.988), .003)
        kit.pipe('eh_gun', [(x0, y, 3.99), ((x0 + x1) / 2, y, 4.0), (x1, y, 3.99)], .014, 6, 2)
    box('eh_metal', -14.9, 0, .55, 1.7, .035)
    box('eh_pale', -14.9, 0, .35, 1.45, .05)
    for x, y, w, d in ((-10.2, 0, .7, .55), (-5.2, -.1, .8, .45)):
        box('eh_metal', x, y, w, d, .04)
        box('ds_dark', x, y, w * .75, d * .7, .045)
        box('eh_metal', x + w * .1, y, w * .3, d * .35, .10)
    for index in range(54):
        x, y = rng.uniform(-15.6, -2.4), rng.choice([-1.1, 1.1]) + rng.uniform(-.1, .1)
        box(rng.choice(['eh_metal', 'eh_rust', 'eh_pale']), x, y, rng.uniform(.1, .45), rng.uniform(.06, .16), rng.uniform(.03, .08))
    for side in (-1, 1):
        lid(-8.99, -4.04, *sorted((side * 8.84, side * 9.97)), 3.19, 1.4)
        vent(-5.0, side * 9.4, 5, 3.19)
        box('ds_dark', -7.2, side * 9.4, 1.9, .30, .03, 3.19)
        box('eh_metal', -7.2, side * 9.33, 1.7, .06, .09, 3.19)
        box('eh_metal', -6.9, side * 9.48, 1.0, .06, .07, 3.19)
    return kit


# The rounded fronts of the mandibles, as x and z. They lie just outside the
# original's flat faces and stop at its slot.
UPPER = [(-12.54, .56), (-12.53, 1.2), (-12.37, 1.85), (-12.02, 2.5), (-11.50, 2.98), (-10.85, 3.19), (-10.0, 3.20), (-8.98, 3.20)]
LOWER = [(-12.53, -.15), (-12.40, -.75), (-12.10, -1.32), (-11.72, -1.76), (-11.24, -1.99), (-10.70, -2.04)]


def fronts():
    """Rounded strips with vents on the mandibles, and lamps inside them."""
    kit, lips = Kit(25), []
    for path, vent in ((UPPER, (.12, .30)), (LOWER, (.18, .42))):
        path = np.array(path)
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])

        def line(t, y, lift=0.):
            at = smooth_curve(far, path, np.atleast_1d(t) * far[-1])
            after = smooth_curve(far, path, np.clip(np.atleast_1d(t) + .004, 0, 1) * far[-1])
            before = smooth_curve(far, path, np.clip(np.atleast_1d(t) - .004, 0, 1) * far[-1])
            way = unit(after - before)
            out = np.stack([way[:, 1], -way[:, 0]], -1)
            out *= -np.sign(out[0, 0])
            at = at + out * lift
            return np.stack([at[:, 0], np.full(len(at), y), at[:, 1]], -1), np.stack([out[:, 0], 0 * out[:, 0], out[:, 1]], -1)
        lips += [line(np.linspace(0, 1, 14), y, .03)[0] for y in (8.80, 10.01)]
        stops = [0, vent[0], vent[1], .52, .76, 1]
        for index, (t0, t1) in enumerate(zip(stops[:-1], stops[1:])):
            t = np.linspace(t0, t1, 9)
            out = line(np.array([(t0 + t1) / 2]), 0)[1][0]
            strips = ((8.80, 8.99), (9.82, 10.01)) if index == 1 else ((8.80, 10.01),)
            for y0, y1 in strips:
                grid = np.stack([line(t, y, .03)[0] for y in np.linspace(y0, y1, 3)])
                kit.plate('eh_rust', grid, out, .006, .018, .16)
            for y, way in ((8.80, -1), (10.01, 1)):
                side = np.stack([line(t, y, lift)[0] for lift in (.018, -.55)])
                kit.grid('eh_rust', side, np.broadcast_to(np.array([0., way, 0.]), side.shape))
            if index == 1:
                kit.grid('ds_black', np.stack([line(t, y, -.03)[0] for y in (8.95, 9.85)]), np.stack([line(t, 0)[1]] * 2))
                for slat in np.linspace(t0, t1, 10)[:-1]:
                    a, b = line(np.array([slat + .002, slat + (t1 - t0) * .075]), 0, .05)[0]
                    kit.plate('eh_metal', np.array([[a + (0, 8.99, 0), a + (0, 9.82, 0)], [b + (0, 8.99, 0), b + (0, 9.82, 0)]]), out, .002, .008, .07)
            elif index > 1:
                # Rails and a dark slot, as on the remake's strips.
                t = np.linspace(t0 + (t1 - t0) * .2, t1 - (t1 - t0) * .2, 7)
                for y, half_, skin, lift in ((9.40, .15, 'ds_dark', .038), (9.30, .035, 'eh_metal', .075), (9.50, .035, 'eh_metal', .075)):
                    kit.plate(skin, np.stack([line(t, v, lift)[0] for v in (y - half_, y + half_)]), out, .002, .008, .05)
    lean = np.arctan2(.20, .98)
    row = Kit(26)
    row.block('ds_dark', (-.84, -.15, 0), (.84, .15, .07), .02)
    for x in np.linspace(-.68, .68, 6):
        row.turned('eh_metal', [(.06, .125), (.15, .125), (.16, .112), (.12, .10), (.12, .0)], (x, 0, 0), (0, 0, 1), 24)
        row.turned('eh_white', [(.12, .098), (.135, .07), (.142, .0)], (x, 0, 0), (0, 0, 1), 20)
    out = np.array([0, -np.cos(lean), np.sin(lean)])
    turn = np.stack([[1, 0, 0], np.cross(out, [1, 0, 0]), out], 1)
    # Pipes and a valve box under the lamps, as in the reference.
    row.pipe('eh_gun', [(-1.15, .02, .05), (-1.0, -.02, .09), (-.85, -.28, .09), (-.35, -.34, .09), (.1, -.42, .09), (.75, -.42, .09)], .045, 10, 5)
    row.pipe('eh_gun', [(-1.0, -.10, .05), (-.95, -.45, .08), (-.55, -.52, .08), (.55, -.56, .08)], .030, 10, 5)
    for x, y, w, h in ((-1.2, .05, .13, .13), (.18, -.34, .10, .15), (.82, -.42, .06, .09), (-.35, -.34, .05, .08)):
        row.block('eh_metal', (x - w, y - h, 0), (x + w, y + h, .13), .018)
    # Raised arcs around the front end, and seams that lead away from them.
    for radius in (1.15, 1.85):
        a = np.radians(np.linspace(4, 176, 30))
        row.pipe('eh_rust', np.stack([-1.95 - radius * np.cos(a) * .8, -1.15 + radius * np.sin(a), 0 * a + .005], 1), .035, 8, 2)
    kit.merge(moved(row, turn, np.array([-8.3, 8.72, 2.52])))
    # A segmented grey tube lies between the deck and the mandible.
    for x in np.arange(-9.0, -1.2, .78):
        kit.turned('eh_pale', [(0, .20), (.02, .27), (.05, .29), (.70, .29), (.73, .27), (.75, .20)], (x, 8.12, 1.22), (1, 0, 0), 28)
    kit.turned('ds_dark', [(0, 0), (0, .22), (7.9, .22), (7.9, 0)], (-9.05, 8.12, 1.22), (1, 0, 0), 20)
    for lip in lips:
        kit.pipe('eh_rust', lip, .038, 10, 3)
    return both(kit)


def grille(tris):
    """Upright ribs over black, as on the front of the deck."""
    kit, patch = Kit(32), Patch(tris)
    # The ribs stand across the longer side.
    if patch.high[1] - patch.low[1] > patch.high[0] - patch.low[0]:
        patch.turn = patch.turn @ np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]])
        patch.tris = (tris - patch.middle) @ patch.turn
        patch.low, patch.high = patch.tris.min((0, 1)), patch.tris.max((0, 1))
    kit.add('ds_black', patch.tris.reshape(-1, 3), np.tile([0., 0, 1], (len(tris) * 3, 1)), np.arange(len(tris) * 3).reshape(-1, 3))
    rows = np.linspace(patch.low[1] + .01, patch.high[1] - .01, 24)
    runs = [patch.runs(y) for y in rows]
    for x in np.arange(patch.low[0] + .03, patch.high[0] - .07, .115):
        inside = [y for y, found in zip(rows, runs) if any(a <= x and b >= x + .06 for a, b in found)]
        if len(inside) > 3:
            crate(kit, 'eh_metal', (x, inside[0], 0), (x + .062, inside[-1], .055), .014)
    return moved(kit, patch.turn, patch.middle)


def tubes(points, faces):
    """Gun barrels and the pistons of the landing gear, round where the
    original has a few flat sides."""
    kit = Kit(22)
    for group in groups(points, faces, -1.1):
        tri = points[faces[group]]
        if np.ptp(tri.reshape(-1, 3), 0).min() < .02:
            kit.merge(grille(tri))
            continue
        spot = np.unique(tri.reshape(-1, 3).round(4), axis=0)
        axis = 0 if np.ptp(spot[:, 0]) > 2 else 2
        ends = [spot[spot[:, axis] < spot[:, axis].min() + .12].mean(0), spot[spot[:, axis] > spot[:, axis].max() - .12].mean(0)]
        long = np.linalg.norm(ends[1] - ends[0])
        if long < .3 or np.ptp(spot[:, 1]) > 1:
            continue
        if axis == 0:
            # The thick part lies at the muzzle: in front on the side guns
            # and behind on the turret.
            muzzle, way = (ends[0], 1) if ends[0][0] < 0 else (ends[1], -1)
            along = np.array([way, 0, 0])
            kit.turned('eh_gun', [(.02, 0), (.02, .05), (.0, .06), (.16, .15), (.20, .165), (1.02, .165), (1.08, .13), (1.12, .085), (long + .1, .085)],
                       muzzle, along, 6, .95)
            kit.turned('eh_metal', [(1.0, .10), (long + .1, .10)], muzzle, along, 24)
            for t in (.30, .86, 1.16, long - .55, long - .25):
                wide = .185 if t < 1 else .125
                kit.turned('eh_metal', [(t, wide * .8), (t, wide), (t + .05, wide), (t + .05, wide * .8)], muzzle, along, 6 if t < 1 else 24, .95)
            if ends[0][0] < 0:
                # A dish and a cable where the rod leaves the gun.
                base = muzzle + along * (long + .02)
                kit.turned('eh_metal', [(-.22, .12), (-.20, .19), (-.06, .21), (.0, .19), (.02, .12)], base, along, 28)
                kit.pipe('eh_gun', [base + [-.02, 0, .10], base + [-.35, 0, .22], base + [-.75, 0, .15], base + [-.95, 0, .10]], .022, 8, 4)
        else:
            low, high = ends
            way = unit(high - low)
            flat = spot - low - ((spot - low) @ way)[:, None] * way
            radius = np.median(np.linalg.norm(flat, axis=1))
            ribbed = (low[2] < -2.6)
            kit.turned('ds_steel' if ribbed else 'ds_dark', [(-.04, radius), (long + .05, radius)], low, way, 20)
            for t in np.arange(.06, long - .04, .075 if ribbed else .42):
                kit.turned('eh_metal', [(t, radius), (t, radius * 1.16), (t + .03, radius * 1.16), (t + .03, radius)], low, way, 20)
    return kit


# The game's own cockpit, one room of the area inside the ship.
COCKPIT, CABIN = 'm12aa_01p', 'eh_cabin'
COCKPIT_SKINS = ('leh_wall01', 'leh_blwall05', 'leh_brwall03', 'leh_grwall01', 'leh_pipewall', 'leh_floor05', 'leh_light01', 'leh_panel01',
                 'leh_scre01', 'leh_scre02', 'leh_scre03')
# The window's frame, which `frames` makes, and lights that only show at times.
UNSEEN = ('object125', 'cockpit03', 'mesh108', 'mesh109', 'mesh111', 'mesh113', 'mesh123', 'object188')
SEAT = ('cockpit_chair', 'ck_scush', 'ck_sbase')
SEATS = np.array([[50.40, 77.36], [55.0, 77.36], [51.08, 80.4], [54.32, 80.4]])


def beam(kit, skin, start, stop, out, wide, high, bevel=.008):
    """A chamfered bar from `start` to `stop` that stands up along `out`."""
    start, stop = np.asarray(start, 'f8'), np.asarray(stop, 'f8')
    along = unit(stop - start)
    out = unit(np.asarray(out, 'f8') - along * np.dot(out, along))
    bar = Kit(int(abs(start).sum() * 1000))
    long = np.linalg.norm(stop - start)
    bar.block(skin, (0, -wide / 2, 0), (long, wide / 2, high), bevel)
    kit.merge(moved(bar, np.stack([along, np.cross(out, along), out], 1), start))


def frames():
    """Seals round the cockpit's panes, and brackets where the red struts meet
    the hull."""
    kit = Kit(41)
    for side in (-1, 1):
        at = lambda x, z, y=1.425: np.array([x, side * y, z])
        out = (0, side, 0)
        edge = [at(-15.87, -.02), at(-12.49, -.02), at(-12.49, .54), at(-12.20, .96), at(-12.60, .85), at(-15.35, .84), at(-15.87, .62)]
        for a, b in zip(edge, edge[1:] + edge[:1]):
            beam(kit, 'eh_gun', a, b, out, .055, .035, .010)
        # Thin seals run beside every strut.
        for x, wide in ((-13.25, .062), (-14.235, .075)):
            for way in (-1, 1):
                beam(kit, 'eh_gun', at(x + way * (wide + .012), -.02), at(x + way * (wide + .012), .85), out, .026, .022, .006)
            for z0, z1 in ((-.045, .055), (.765, .865)):
                kit.block('eh_metal', (x - wide - .035, side * 1.42, z0), (x + wide + .035, side * 1.535, z1), .012)
                kit.bolts('eh_gun', [(x - .055, side * 1.535, (z0 + z1) / 2), (x + .055, side * 1.535, (z0 + z1) / 2)], out, .016)
        a, b = at(-15.80, -.02), at(-14.37, .84)
        over = unit(np.cross(b - a, out))
        for way in (-1, 1):
            beam(kit, 'eh_gun', a + over * way * .062, b + over * way * .062, out, .026, .022, .006)
        # The front pane leans, so its frame leans too.
        pane = lambda y, z: np.array([-15.89 - .25 * (z + .04) - .004, y, z])
        lean = (-.97, 0, -.24)
        for a, b in (((side * 1.38, -.02), (0, -.02)), ((side * 1.24, .54), (0, .54)), ((side * 1.38, -.02), (side * 1.24, .54))):
            beam(kit, 'eh_gun', pane(*a), pane(*b), lean, .045, .030, .008)
        kit.block('eh_metal', (-16.10, side * .38 - .07, .26), (-16.02, side * .38 + .07, .40), .014)
        kit.bolts('eh_gun', [(-16.10, side * .38 + y, .33) for y in (-.04, .04)], (-1, 0, 0), .014)
    return kit


def inside(place):
    """Where a point of the game's own cockpit lies in the hull. The windows of
    the two match, but the area inside is about twice as large."""
    return np.stack([-16. + (83.75 - place[..., 1]) * .62, (place[..., 0] - 52.7) * .376, -.04 + (place[..., 2] - 2.61) * .5], -1)


def daylight(path):
    """The cockpit's light map. The room is dark, as in the game, and the sky
    brightens it towards the window. It runs from the doorway to the nose."""
    ramp = np.linspace(0, 1, 64)[:, None]
    colour = np.array([58, 58, 58]) * (1 - ramp) + np.array([142, 134, 126]) * ramp
    Image.fromarray(np.tile(np.rint(colour).astype('u1'), (8, 1, 1))).save(path)


def cockpit(points, faces, room, light, lightmap):
    """The window's clear panes, and behind them the cockpit that the player
    walks through in the game. The shapes come from that area's own room. Its
    textures are only named here, so that the game loads the player's."""
    corners = points[faces]
    flat = np.repeat(unit(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])), 3, 0)
    still = lambda soup: np.broadcast_to(light, soup.shape[:2] + (2,))
    shaded = lambda soup: np.stack([np.clip((-9.3 - soup[..., 0]) / 6.7, .01, .99), np.full(soup.shape[:2], .5)], -1)
    found = {('ds_glass', lightmap): [(corners, corners[..., [0, 2]] / TILE, still(corners))]}
    for mesh in room:
        if mesh['node'] in UNSEEN or mesh['texture'] == SKIN:
            continue
        soup, uv = (mesh[name][mesh['faces']] for name in ('points', 'uv'))
        if mesh['node'].startswith(SEAT):
            # Seats keep their proportions.
            size = soup.reshape(-1, 3)
            middle = SEATS[np.linalg.norm(SEATS - (size.min(0) + size.max(0))[:2] / 2, axis=1).argmin()]
            middle = np.array([*middle, 1.8])
            away = soup - middle
            soup = inside(middle) + np.stack([-away[..., 1], away[..., 0], away[..., 2]], -1) * .5
        else:
            soup = inside(soup)
        found.setdefault((mesh['texture'], mesh['lightmap'] and CABIN), []).append((soup, uv, shaded(soup)))
    # The hull above the panes, seen from the inside.
    walls = [[(-16.03, -1.4, .57), (-16.03, 1.4, .57), (-16.03, 1.4, 1.4), (-16.03, -1.4, 1.4)]]
    walls += [[(-16.03, y, .88), (-12.1, y, .88), (-12.1, y, 1.4), (-16.03, y, 1.4)][::way] for y, way in ((-1.4, -1), (1.4, 1))]
    for wall in np.array(walls):
        soup = wall[[[0, 1, 2], [0, 2, 3]]]
        found['leh_wall01', CABIN].append((soup, soup[..., :2] * .5, shaded(soup)))
    # Darkness ends the corridor behind the doorway.
    end = np.array([(-9.05, 1.4, -.6), (-9.05, -1.4, -.6), (-9.05, -1.4, 1.5), (-9.05, 1.4, 1.5)])[[[0, 1, 2], [0, 2, 3]]]
    found['ds_black', CABIN] = [(end, end[..., 1:], shaded(end))]
    out = []
    for (skin, shade), parts in found.items():
        soup, uv, uv2 = (np.concatenate(c) for c in zip(*parts))
        solid = np.linalg.norm(np.cross(soup[:, 1] - soup[:, 0], soup[:, 2] - soup[:, 0]), axis=1) > 1e-9
        made = joined(soup[solid], np.concatenate([uv, uv2], -1)[solid], np.cos(np.radians(32)))
        part = dict(texture=skin, positions=made['points'] + MIDDLE, normals=made['normals'], uv=made['uv'], indices=made['faces'].ravel())
        if shade is None:
            part['glow'] = [4., 4., 4.] if skin == 'leh_light01' else [1.5] * 3
        else:
            part.update(lightmap=shade, uv2=made['uv2'])
        out.append(part)
    return out


def lit(kit, points, faces, uv2, lightmap):
    """A kit's surfaces. Each part takes the light of the hull beside it."""
    middle, light = points[faces].mean(1), uv2[faces].mean(1)
    out = []
    sorted_ = {}
    for skin, parts in kit.parts.items():
        # Bare metal has no worn edge of its own.
        plain = skin.removesuffix('_edge')
        sorted_.setdefault(skin if plain in PAINT[:6] else plain, []).extend(parts)
    for skin, parts in sorted_.items():
        starts = np.cumsum([0] + [len(p[0]) for p in parts])
        near = [light[np.linalg.norm(middle - p[0].mean(0), axis=1).argmin()] for p in parts]
        out.append(dict(texture=skin, lightmap=lightmap, positions=np.concatenate([p[0] for p in parts]) + MIDDLE,
                        normals=np.concatenate([p[1] for p in parts]), uv=np.concatenate([p[2] for p in parts]),
                        uv2=np.concatenate([np.tile(n, (len(p[0]), 1)) for n, p in zip(near, parts)]),
                        indices=np.concatenate([p[3] + s for p, s in zip(parts, starts)]).ravel()))
    return out


def clipped(flat):
    """Triangles that fill a loop of points which runs to the left."""
    left, out = list(range(len(flat))), []
    turn = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(left) > 2:
        best = None
        for i in range(len(left)):
            a, b, c = left[i - 1], left[i], left[(i + 1) % len(left)]
            size = turn(flat[a], flat[b], flat[c])
            if size < -1e-9:
                continue
            inside = any(min(turn(flat[a], flat[b], flat[k]), turn(flat[b], flat[c], flat[k]), turn(flat[c], flat[a], flat[k])) > 1e-9
                         for k in left if k not in (a, b, c))
            long = np.linalg.norm(flat[a] - flat[c])
            if not inside and (best is None or (size < 1e-9, long) < best[0]):
                best = (size < 1e-9, long), i, (a, b, c)
        if best is None:
            break
        out.append(best[2])
        left.pop(best[1])
    return out


def caps(points, faces):
    """Covers for the places that the original leaves open. Returns their
    triangles and what they show. The ramp's doorway and the cockpit's window
    stay open, and `tops` covers the nose and the mandibles."""
    key, name = np.unique(points.round(2) + 0., axis=0, return_inverse=True)
    tris = name.ravel()[faces]
    tris = tris[(tris != np.roll(tris, 1, 1)).all(1)]
    count = {}
    for tri in tris.tolist():
        for i in range(3):
            edge = tri[i], tri[(i + 1) % 3]
            count[edge] = count.get(edge, 0) + 1
    after = {}
    for (a, b), many in count.items():
        if count.get((b, a), 0) < many:
            after.setdefault(b, []).append(a)
    loops = []
    for start in list(after):
        path = [start]
        while after.get(path[-1]):
            path.append(after[path[-1]].pop())
            if path[-1] in path[:-1]:
                i = path.index(path[-1])
                loops.append(path[i:-1])
                path = path[:i + 1]
    made, shows = [], []
    for loop in loops:
        ring = key[loop]
        area = np.cross(ring, np.roll(ring, -1, 0)).sum(0) / 2
        low, high = ring.min(0), ring.max(0)
        doorway = abs(area[2] + 8.55) < .1
        window = high[0] < -12 and high[2] < 1.1
        lids = area[2] > 7 and (high[0] < -.7 and low[2] > 3)
        if np.linalg.norm(area) < .002 or doorway or window or lids:
            continue
        up = unit(area)
        x = unit(np.cross([0, 1, 0] if abs(up[1]) < .9 else [1, 0, 0], up))
        for tri in clipped(ring @ np.stack([x, np.cross(up, x)], 1)):
            made.append(ring[list(tri)])
            # The band behind the turret and the well between the engines
            # hold machinery.
            band = up[2] > .9 and low[0] > -.7 and high[0] < 1.35 and high[2] < 2.4
            well = up[2] > .9 and low[0] > 6.9 and high[0] < 12.6 and high[2] < 2.5
            shows.append('pipes' if band or well else 'red' if high[0] < -14.5 else 'white')
    return np.array(made), np.array(shows, object)


def trim(points, faces, lining):
    """Round rails along the edges where the lining of the mandibles' slots
    meets the hull. They cover the seam between the two."""
    kit, seen = Kit(43), {}
    for index, tri in enumerate(points[faces].round(2) + 0.):
        for a, b in zip(tri.tolist(), np.roll(tri, -1, 0).tolist()):
            seen.setdefault(tuple(sorted((tuple(a), tuple(b)))), []).append(lining[index])
    for (a, b), kinds in seen.items():
        a, b = np.array(a), np.array(b)
        if any(kinds) and not all(kinds) and abs(a[1]) > 8 and np.linalg.norm(b - a) > .1:
            kit.pipe('eh_metal', [a, b], .042, 10)
    return kit


def backed(skin, made):
    """Thin parts get a back: the lips of the slots, the mounts of the side guns
    and the tops of the landing legs."""
    x, y, z = made['points'][made['faces']].mean(1).T
    y = abs(y)
    thin = (x > .9) & (x < 2.1) & (y > 14.2) | (x > -9) & (x < -8) & (y > 8.9) & (y < 9.8) & (z < -2.6)
    if skin == 'eh_metal':
        thin[:] = True
    count, back = len(made['points']), made['faces'][thin][:, ::-1]
    return dict(points=np.tile(made['points'], (2, 1)), normals=np.concatenate([made['normals'], -made['normals']]),
                uv=np.tile(made['uv'], (2, 1)), uv2=np.tile(made['uv2'], (2, 1)), faces=np.concatenate([made['faces'], back + count])) if thin.any() else made


REPLACED = ('ebonhawkbody', 'rmesh01', 'rmesh02', 'ebonhawkglass')


def build(meshes, art, room):
    """The surfaces for a room file, in the area's coordinates."""
    classes, out = paints(art / f'{SKIN}.png'), []
    for mesh in meshes:
        if mesh['node'] not in REPLACED or mesh['texture'] == GLASS:
            continue
        points, faces = mesh['points'] - MIDDLE, mesh['faces']
        soup = points[faces]
        solid = np.linalg.norm(np.cross(soup[:, 1] - soup[:, 0], soup[:, 2] - soup[:, 0]), axis=1) > 1e-6
        faces = faces[solid]
        role = roles(mesh['uv'][faces])
        role[(role == 'nozzle') & (points[faces][:, :, 0].min(1) < 14.3)] = 'plate'
        if mesh['node'] == 'ebonhawkbody':
            extra, shows = caps(points, mesh['faces'])
            # A cover takes the light of the nearest corner of the hull.
            near = [np.linalg.norm(points - tri.mean(0), axis=1).argmin() for tri in extra]
            mesh = mesh | dict(uv=np.concatenate([mesh['uv'], np.repeat(mesh['uv'][near], 3, 0)]),
                               uv2=np.concatenate([mesh['uv2'], np.repeat(mesh['uv2'][near], 3, 0)]))
            faces = np.concatenate([faces, np.arange(len(extra) * 3).reshape(-1, 3) + len(points)])
            points, role = np.concatenate([points, extra.reshape(-1, 3)]), np.concatenate([role, shows])
            soup = points[faces]
            # The original's black box behind the window makes room for the
            # new cockpit.
            middle = points[faces].mean(1)
            box = (role == 'hole') & (middle[:, 0] < -11.8) & (middle[:, 2] > -.1) & (middle[:, 2] < 1.2)
            panes = [m for m in meshes if m['texture'] == GLASS][0]
            out += cockpit(panes['points'] - MIDDLE, panes['faces'], room, mesh['uv2'][faces[box]].mean((0, 1)), mesh['lightmap'])
            faces, role = faces[~box], role[~box]
            soup = points[faces]
        # The dark parts of the slots and of the ramp's shaft become bare metal.
        # The ends of the gun barrels go, because `tubes` makes new ones.
        ends = (role == 'hole') & (abs(points[faces].mean(1)[:, 1]) > 15.3)
        faces, role = faces[~ends], role[~ends]
        # The nose is red all over. Its small corner faces lie on a white part
        # of the original's texture.
        role[(role == 'plate') & (points[faces][:, :, 0].max(1) < -15.7) & (points[faces][:, :, 2].max(1) < -.05)] = 'red'
        trims = trim(points, faces, role == 'hole')
        role[role == 'hole'] = 'ramp'
        main = np.isin(role, ('nozzle', 'tube'))
        corners = np.concatenate([mesh['uv'], mesh['uv2']], 1)
        made = Hull(points[faces[~main]], corners[faces[~main]], classes, role[~main])
        for skin, m in made.surfaces().items():
            m = backed(skin, m)
            out.append(dict(texture=skin, lightmap=mesh['lightmap'], positions=m['points'] + MIDDLE, normals=m['normals'], uv=m['uv'],
                            uv2=m['uv2'], indices=m['faces'].ravel()))
        kit = fitted(made.cells)
        kit.merge(trims)
        pipes = faces[role == 'pipes']
        if len(pipes):
            tris = points[pipes]
            flat = np.repeat(unit(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])), 3, 0)
            # Sections that lie mostly inside an engine housing get no pipes.
            # Hull paint covers what still shows of them.
            under = np.zeros(len(tris), bool)
            for number, group in enumerate(groups(points, pipes, np.cos(np.radians(8)))):
                patch = Patch(tris[group])
                size = patch.high - patch.low
                if covered(patch.middle) or covered(tris[group].mean(1)).all():
                    under[group] = True
                elif size[0] > .3 and size[1] > .12:
                    # The strip above the cockpit window is seen from close by.
                    lip = patch.middle[0] < -12 and .8 < patch.middle[2] < 1.2
                    kit.merge(machinery(tris[group], 600 + number, .42, False) if lip else machinery(tris[group], 600 + number))
            for group in groups(points, pipes, np.cos(np.radians(8))):
                kit.add('eh_white' if under[group].all() else 'eh_gun', tris[group].reshape(-1, 3),
                        flat.reshape(-1, 3, 3)[group].reshape(-1, 3), np.arange(len(group) * 3).reshape(-1, 3))
        if mesh['node'] == 'ebonhawkbody':
            for part in (nozzles(), housings(), dome(), fronts(), tops(), nose(), frames(), rails(soup)):
                kit.merge(part)
            kit.merge(tubes(points, faces[role == 'tube']))
        out += lit(kit, points, faces, mesh['uv2'], mesh['lightmap'])
    return out
