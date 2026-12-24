"""Seams, bars and vents on the pillar behind the workbench, in metres.

The Blender model and the paint both read this file, so that wear and dirt
follow the modelled joints. X runs across the pillar and Z runs up from the floor."""

# The paint sheets cover this width. One covers the wall up to the heavy
# joint, and the other covers the rest: slot, lowest point, height.
WIDTH = 3.7
SHEETS = {'pier': (0, 6.11), 'pierhigh': (6.11, 5.2)}
JOINTS = [1.951, 3.075, 6.11]
UPRIGHT = 1.174
# Half the width of the tapered middle panel at the foot and head of each tier.
TAPER = [(1.958, 3.068, .165, .559), (3.082, 6.08, .565, 1.111), (6.14, 11.25, 1.111, 1.060)]
# Vent banks: centre, lowest slot, number of slots, width, face.
VENTS = [(1.46, 2.05, 4, .30, -.0865), (-1.46, 3.18, 3, .28, -.0865), (0, 6.72, 5, .74, -.0705)]
VENT_STEP = .062
_BARS = [(-1.45, 2.30, .40, .026), (-1.52, 2.36, .22, .026), (-.86, 2.62, .30, .022),
         (-.92, 2.14, .36, .022), (.92, 2.40, .34, .022), (1.43, 2.62, .36, .026),
         (1.49, 2.56, .24, .026), (.84, 2.08, .24, .022), (0, 3.02, .58, .022),
         (-1.44, 3.62, .30, .024), (1.47, 4.05, .24, .024), (0, 3.74, .62, .024),
         (-.36, 4.52, .30, .024), (.30, 4.86, .40, .024), (0, 5.58, 1.02, .034),
         (-1.44, 7.05, .36, .028), (1.46, 7.62, .30, .028), (-.52, 7.42, .56, .028),
         (.40, 8.10, .70, .028), (-.20, 9.30, .92, .034)]


def bars():
    """Stamped bars as X, Z, width and height."""
    for x, z, w, h in _BARS:
        # A bar over a row of light samples leaves a dark smudge around it.
        # Move each bar to the middle of the gap between two rows.
        low, high, rows = next(p for p in ((1.958, 3.068, 9), (3.082, 6.08, 23), (6.14, 11.25, 38)) if z < p[1])
        yield x, low + (int((z-low)/(high-low)*rows)+.5)*(high-low)/rows, w, h
