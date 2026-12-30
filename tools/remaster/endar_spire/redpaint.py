"""The red paint of the Endar Spire's ceilings and fallen plates.

The original's red has a fine brushed grain, groups of small chips, and on the ceilings low plates with thin shadows. The patterns
here are new. Lengths are metres.
"""
import numpy as np

import paint

SIDE, TILE = 1024, 2.0


def chips(seed, share=1.0):
    """Groups of small chips in the paint. Returns how deep they are, from 0 to 1."""
    groups = paint.noise(SIDE, 7, seed) * .6 + paint.noise(SIDE, 19, seed + 1) * .4
    small = paint.noise(SIDE, 90, seed + 2) * .65 + paint.noise(SIDE, 200, seed + 3) * .35
    return np.clip((small - .60) * 9, 0, 1) * np.clip((groups - .50) * 7, 0, 1) * share


def plates(seed, count=26):
    """Low plates as a height from 0 to 1, and the thin shadow at two of their edges. The tile repeats without a seam."""
    rng, texel = np.random.default_rng(seed), TILE / SIDE
    place = (np.arange(SIDE) + .5) * texel
    high, shade = np.zeros((SIDE, SIDE)), np.zeros((SIDE, SIDE))
    taken = np.zeros((SIDE, SIDE), bool)
    for _ in range(count * 6):
        wide, tall = rng.choice([.16, .22, .30, .44, .62], p=[.25, .25, .22, .18, .10]), rng.choice([.14, .20, .28, .40], p=[.25, .3, .25, .2])
        x, y = np.round(rng.uniform(0, TILE, 2) / .04) * .04
        dx, dy = ((place - x + TILE / 2) % TILE - TILE / 2)[None, :], ((place - y + TILE / 2) % TILE - TILE / 2)[:, None]
        inside = (abs(dx) < wide / 2 + .02) & (abs(dy) < tall / 2 + .02)
        if (taken & inside).any():
            continue
        taken |= inside
        d = paint.slab(dx, dy, wide / 2, tall / 2)
        high = np.maximum(high, np.clip(.5 - d / .006, 0, 1))
        low_edge = (abs(d) < .004) & ((dy > tall / 2 - .008) | (dx > wide / 2 - .008))
        shade = np.maximum(shade, low_edge * rng.uniform(.55, 1))
        if rng.random() < .3:                                             # Two short slots beside some of the plates.
            for k in (0, 1):
                slot = paint.slab(dx - wide * .2, dy + tall * .1 - k * .03, .022, .004)
                shade = np.maximum(shade, np.clip(.5 - slot / texel, 0, 1))
    return high, shade


def red(folder, name, colour, seed, lines):
    """One red paint. `colour` is its mean colour from 0 to 255, and `lines` adds the low plates."""
    chip, grain = chips(seed), paint.noise(SIDE, 170, seed + 5, stretch=9)
    fine, worn = paint.noise(SIDE, 300, seed + 6), paint.noise(SIDE, 5, seed + 7)
    high, shade = plates(seed + 8) if lines else (np.zeros((SIDE, SIDE)),) * 2
    down = np.roll(chip, 2, 0)                                            # Each chip has a light upper edge and a dark lower one.
    edge = np.clip(chip - down, 0, 1), np.clip(down - chip, 0, 1)
    tone = 1 + .09 * (grain - .5) + .06 * (fine - .5) + .07 * (worn - .5) + .05 * high - .42 * shade + .22 * edge[0] - .20 * edge[1]
    picture = tone[..., None] * np.ones(3) + chip[..., None] * [.05, .085, .06]
    picture *= np.asarray(colour) / 255 / picture.mean((0, 1))
    paint.tile(folder, name, (TILE, TILE), picture, .0022 * high - .0006 * chip + .00006 * grain, .66 + .10 * chip + .05 * (grain - .5), cavity=1 - .3 * shade)


def dark(folder):
    """The closed doorway in the south of the gallery has the same reds as the one in the hall, and stands in deep shadow."""
    import corridor
    corridor.tinted(folder, 'rs_shutter', 'rs_galshutter', .58)
    corridor.tinted(folder, 'rs_frame', 'rs_galframe', .62)


def paints(folder):
    """The reds of the first version had dark blotches. They get this paint and keep their mean colour."""
    for seed, (name, lines) in enumerate((('rs_redplate', True), ('rs_bendplate', True), ('rs_galred', True), ('rs_redpanel', True), ('rs_rosered', True), ('rs_standred', True), ('rs_shutter', True), ('rs_fallenred', False))):
        red(folder, name, paint.read(folder / f'{name}.tga')[..., :3].mean((0, 1)) * 255, 50 + 10 * seed, lines)
