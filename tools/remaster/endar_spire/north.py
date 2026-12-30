"""The north corridor of the Endar Spire (`m01aa_06b` in `end_m01aa`), which climbs from the junction to the next round door.

The brief is docs/remaster/endar-spire-north.md. The original is a level corridor whose points were pushed up along the way.
The builder does the same. It builds a level corridor in the frame of straight.py and raises everything at the end. Lengths
are metres.
"""
import numpy as np

import bend
import corridor
import crossing
import paint
import straight
from corridor import LOWER, PLAIN, UPPER
from fittings import dimmed, veil

ROOM = 'm01aa_06b'
LEVEL = .49                         # The brightness of the whole room.
MIDDLE = -.051                      # The middle of the corridor on the X of the room. X of the frame is Y of the room.
ENDS = (-9.004, 9.866)
RISE = 1.235 / 18.87                # The floor climbs by this share of the way.
STRETCHES = [(ENDS[0], -6.840, 2), (-6.410, -2.120, 4), (-1.690, 2.600, 4), (3.020, 7.320, 4), (7.740, ENDS[1], 2)]
RIBS = [(-6.840, -6.410), (-2.120, -1.690), (2.600, 3.020), (7.320, 7.740)]
WELLS = [(-7.90, -5.35), (-3.18, -.63), (1.54, 4.09), (6.25, 8.80)]
SWAP = crossing.SWAP | {'h2_frame': 'h2_redwall'}


def dead(kind, side, x):
    """The lamps that are out. They lie near the south end, and there are more of them on the west side, which is side 1."""
    if kind == 'ceiling':
        return -6.62 < x < -1.91
    if kind == 'line':
        return -6.41 < x < (2.60 if side > 0 else -2.12)
    return kind == 'small' and -2.12 < x < -1.69


def gives_no_light(kind, side, x):
    """The tall lamps of the second rib still glow, but the original's walls round them are dark."""
    return dead(kind, side, x) or kind == 'tall' and -2.12 < x < -1.69


# The share of its brightness that each surface keeps, as places along the corridor and shares. The lamps that are out leave
# the south half dark. The numbers were measured on the original.
DECK = [-9.0, -7.6, -6.5, -5.7, -4.9, -3.0, -2.5, -1.7, -.9, 0], [1, .97, .80, .58, .42, .36, .40, .58, .80, 1]
WALLS = {1: ([-5.4, -4.1, -3.3, -2.5, -1.7, -.9, 0, .7, 1.5, 2.3, 3.0], [1, .98, .70, .42, .40, .46, .55, .64, .78, .93, 1]),
         -1: ([-5.7, -4.9, -4.1, -3.3, -2.5, -1.7, -.9, 0, .7, 1.5, 2.3], [1, .92, .81, .58, .44, .56, .63, .79, .86, .95, 1])}


def shades():
    """The dark deck and the dark walls of the south half."""
    x, d = np.meshgrid(np.arange(-9.0, .05, .15), np.linspace(-2.12, 2.12, 30), indexing='ij')
    keeps = 1 - (1 - np.interp(x, *DECK)) * (1 - .78 * np.exp(-(d / .55) ** 4) - .20 * np.clip((abs(d) - 1.4) / .5, 0, 1))       # The strip in the middle and the edges stay paler.
    keeps *= 1 - .32 * np.clip(-d / .7, 0, 1) * np.exp(-((x + 4.0) / 2.2) ** 4)       # The east half is darker.
    n = (np.arange(x.shape[0] - 1)[:, None] * 30 + np.arange(29)).reshape(-1, 1)
    out = [dict(texture='rs_deepshade', lightmap=False, new=True, positions=np.stack([x, d, np.full(x.shape, -1.2695)], -1).reshape(-1, 3), normals=np.tile([0.0, 0, 1], (x.size, 1)),
                uv=np.c_[np.full(x.size, .5), np.clip(dimmed(keeps), .02, .98).ravel()], indices=np.concatenate([n + [0, 30, 31], n + [0, 31, 1]]))]
    for side, keeps in WALLS.items():
        for a, b, _ in STRETCHES[1:3]:
            for line, more in ((UPPER, .08), (LOWER, 0)):
                dark = lambda share, s: np.clip(dimmed(np.minimum(1, np.interp(a + (b - a) * share, *keeps) + more)), .02, .98) * np.ones(np.shape(s))
                out.append(veil(line, side, a, b, dark, .075, 'rs_deepshade', .16))     # It lies over the raised vents and over the shadow of `straight.shades`.
    return out


def in_the_dark(part):
    """The black housings and frames of the lamps in the dark stretch. The part lies in the level room."""
    corners = part['positions'][part['indices']]
    middle, normal = corners.mean(1), part['normals'][part['indices']].mean(1)
    second = abs(middle[:, 1] + 1.905) < .5
    black = second | (abs(middle[:, 1] + 6.625) < .5) & (normal[:, 1] > .2) | (abs(middle[:, 1] - 2.81) < .5) & (normal[:, 1] < -.2) & (middle[:, 0] < 0)
    dim = ~black & ((abs(middle[:, 1] + 6.625) < .5) | (abs(middle[:, 1] - 2.81) < .5) & (middle[:, 0] < 0))
    return [part | dict(texture=texture, indices=part['indices'][keep]) for texture, keep in ((part['texture'], ~black & ~dim), ('rs_louvre', dim), ('rs_iron', black)) if keep.any()]


def dull(part, x):
    """The glass of a lamp that is out, and the black frames of the second rib."""
    if part['texture'] == 'rs_dim':
        return part | dict(texture='rs_faint' if abs(x + 1.905) > .3 or part['positions'][:, 2].min() < 1 or abs(part['positions'][:, 1]).max() < 2 else 'rs_yellow')
    if part['texture'] == 'h2_ruby' and abs(x + 1.905) < .3:
        return part | dict(texture='rs_iron')
    return part


def raised(part, way=1):
    """Pushes a part up along the corridor. With `way` = -1 it brings the original down to a level floor."""
    key = 'positions' if 'positions' in part else 'points'
    p, n = np.array(part[key], float), np.array(part['normals'], float)
    p[:, 2] += way * RISE * (p[:, 1] - ENDS[0])
    n[:, 1] -= way * RISE * n[:, 2]
    return part | {key: p, 'normals': n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)}


def placed(part):
    """A part from the level frame in its place in the room."""
    key = 'positions' if 'positions' in part else 'points'
    turn = lambda v: np.stack([-v[:, 1], v[:, 0], v[:, 2]], -1)
    return raised(part | {key: turn(np.asarray(part[key], float)) + [MIDDLE, 0, 0], 'normals': turn(np.asarray(part['normals'], float))})


def groups():
    """All curved shapes, with the way that brings their meshes to their place."""
    rng, pipes = np.random.default_rng(61), []
    for a, b in WELLS:
        pipes += bend.pale_pipes(corridor.well_pipes(rng, a, b))
    for side in (-1, 1):
        for y, radius in corridor.CHANNEL:
            pipes += corridor.pipe(rng, *ENDS, side * y, 2.35 - radius, radius, corridor.DARK, corridor.DARK)
    return [(bend.straight_walls(STRETCHES, RIBS, [ENDS]) + pipes, lambda mesh: placed(corridor.turned(mesh)))]


def flat(original):
    """All flat parts, in the room. `original` holds the meshes of the original room."""
    level = [raised(mesh, -1) if len(mesh['points']) and mesh.get('normals') is not None else mesh for mesh in original]
    boxes, stand = corridor.housings(level, [(side, a, b) for side in (-1, 1) for a, b in RIBS], (
        lambda p: np.c_[p[:, 1], MIDDLE - p[:, 0], p[:, 2]], lambda p: np.c_[MIDDLE - p[:, 1], p[:, 0], p[:, 2]]))
    parts = corridor.red_plates(ENDS, WELLS) + straight.ceiling_end(ENDS[1], -1) + straight.ceiling(ENDS, STRETCHES, RIBS, WELLS)
    parts += straight.grates(ENDS) + straight.shades(STRETCHES) + shades()
    parts += [dull(part, np.mean([part['positions'][:, 0].min(), part['positions'][:, 0].max()])) for part in straight.lamps(ENDS, STRETCHES, RIBS, stand, dead)]
    boxes = [new for part in boxes for new in (in_the_dark(part) if part['texture'] == PLAIN else [part])]
    height = RISE * (ENDS[1] - ENDS[0])
    door = []
    for part in straight.door_end(both=False):         # The door stands level, but the plates in front of it lie on the sloping deck.
        p = part['positions'].copy()
        if p[:, 2].max() < -1.2:
            p[:, 2] += RISE * p[:, 1]
        door.append(part | dict(positions=p + [MIDDLE, ENDS[1], height]))
    return [raised(part) for part in boxes] + [placed(part) for part in parts] + door


def lights(offset):
    """One light for every lamp that burns."""
    out = []
    turn = lambda v: np.array([-v[1], v[0], v[2]], float)

    def lamp(x, d, z, colour, radius, aim, way=(1, 0, 0), half=0.0, air=0):
        out.append(dict(at=turn((x, d, z + RISE * (x - ENDS[0]))) + [MIDDLE, 0, 0] + offset, colour=colour, radius=radius, aim=turn(aim), cone=0, way=turn(way), half=half, air=air))

    straight.lights(lamp, ENDS, STRETCHES, RIBS, gives_no_light)
    straight.door_lights(lambda x, d, z, colour, *rest: lamp(x, d, z, colour * .72, *rest), ENDS[1], -1)
    for a, b in WELLS[1:]:                          # The deck throws light up into the openings of the ceiling.
        lamp((a + b) / 2, 0, -.9, straight.WHITE * .17, 3.6, (0, 0, 1), half=.8)
    return out


def paints(folder):
    """The glass of the lamps that are out. The original's are a dull yellow here."""
    v = abs(np.linspace(-1, 1, 64))[:, None]
    for name, colour in (('rs_faint', (.60, .60, .53)), ('rs_yellow', (.76, .74, .62))):
        glass = np.array(colour) * ((1 - .15 * v ** 4) * np.ones((1, 64)))[..., None]
        paint.tga(f'{folder}/{name}.tga', glass)
        paint.tga(f'{folder}/{name}_e.tga', glass)          # They still show a weak glow.
        with open(f'{folder}/{name}_e.txi', 'w') as f:
            f.write('emissive_strength 0.35\n')


# Where the original's own lamps go dark.
DARKENED = [(corridor.SHIP_LAMPS, (MIDDLE, y, .3 + RISE * (y - ENDS[0])), 5.9) for y in (-6.0, 0, 6.0)]
