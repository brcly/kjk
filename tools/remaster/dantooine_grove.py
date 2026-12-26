"""The ruins, the reeds and the red haze of the Grove (`danm14ac`).

Juhani calls the Grove the place of their dark power. A red haze hangs over
the ruins where they stand, and the sky and the sunlight turn red with it.
The haze lasts only while Juhani is there.
"""
import numpy as np

from meshwork import average, borders, divide, face_normals, lattice, smooth, unit, vertex_normals, weld

RUINS = {'lda_rock07': 'dr_ruin', 'lda_rock08': 'dr_ruin'}
REEDS = 'lda_bush03'
TILE = 2.4      # The width of the stone's picture, in metres.
STEP = .085     # The longest edge of a carved block, in metres.
MOOD = dict(at=(432, 384, 61.5), inner=34., outer=74., height=8., density=.036, distance=.0040,
            haze=(.100, .012, .011), glow=(1.10, .30, .18), shade=(.40, .165, .130),
            sky=((.070, .016, .017), (.42, .085, .060), (1.45, .58, .37)), creature='dan14_juhani')


def mood(place):
    """The entry for a room file. `place` is the room's own offset."""
    return MOOD | dict(at=(np.array(MOOD['at']) - place).round(3).tolist())


def ruin(mesh, place):
    """Wear down a block of the ruins. Its corners are rounded and chipped,
    and its faces are uneven. Open edges below the ground stay in place."""
    faces = mesh['faces']
    points = mesh['points'][faces.ravel()] + place
    flat = np.repeat(unit(face_normals(mesh['points'], faces)), 3, 0)
    # The picture lies upright on every side, at one scale.
    level = np.abs(flat[:, 2]) > .8
    side = np.where(level[:, None], np.array([1., 0, 0]), np.column_stack([-flat[:, 1], flat[:, 0], np.zeros(len(flat))]))
    side = unit(side - (side * flat).sum(1)[:, None] * flat)
    up = np.cross(flat, side)
    uv = np.column_stack([(points * side).sum(1), (points * up).sum(1)]) / TILE
    corners = np.arange(faces.size).reshape(-1, 3)
    points, fields, made, _ = divide(points, np.column_stack([uv, mesh['uv2'][faces.ravel()], flat]), corners, STEP)
    name = weld(points)
    fixed = borders(made, name)
    total = average(name, np.column_stack([fields[:, 4:7], np.ones(len(points))]))
    middle = total[:, :3] / total[:, 3:]
    length = np.linalg.norm(middle, axis=1)
    edge = smooth(.02, .25, 1 - length)
    chip = smooth(.12, .42, lattice(points * 1.9, 41)) * .055 + smooth(.25, .5, lattice(points * 4.7, 43)) * .025
    move = edge * -(.014 + chip) + .012 * lattice(points * 1.3, 47) + .008 * lattice(points * 5.1, 53)
    move[fixed] = 0
    points = points + middle / np.maximum(length, .2)[:, None] * move[:, None]
    return dict(points=points - place, normals=vertex_normals(points, made, name), uv=fields[:, :2], uv2=fields[:, 2:4],
                faces=made, count=len(faces))


def reeds(rng, mesh, kinds):
    """Clumps of tall grass where the original has a painted bush."""
    low, high = mesh['points'].min(0), mesh['points'].max(0)
    middle, half = (low + high) / 2, (high - low) / 2
    out = []
    for _ in range(26):
        turn, far = rng.uniform(0, 2 * np.pi), np.sqrt(rng.uniform()) * .95
        foot = middle + [np.cos(turn) * far * half[0], np.sin(turn) * far * half[1], 0]
        out.append(dict(foot=[*foot[:2], low[2] + .25], normal=[0., 0, 1], size=round(float(rng.uniform(1.1, 1.75) * (1.15 - .45 * far)), 2),
                        kind=int(rng.choice(kinds)), lightmap_uv=[0, 0]))
    return out
