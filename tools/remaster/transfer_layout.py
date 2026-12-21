"""K1 04a hull stations in local metres, independent of the deck tile pitch."""

# The red cheeks of object2398 flank the lit recess of object2352.
# Each wall bay is two panels wide, each structural frame one panel.
PANEL = 1.700
START = -7.742
BAYS = tuple(START + (3 * i + 1) * PANEL for i in range(3))
RIBS = tuple(y + 1.5 * PANEL for y in BAYS)
TOE = 4.160
WAIST = (.114, .481)
LENS = (-.516, .785)
HALF_LENS = .170

# object2369 and the load pads in mesh323. The main deck passes under
# the edge of the raised tread. The last row stops short of the lockers.
DECK = -1.275
PLATES_X = (-4.111, -2.069, -.012, 2.091, 4.222)
PLATES_Y = (START, -6.042, -3.917, -2.005, -.092, 1.820, 3.733, 5.858, 7.558)
PAD_ROWS = ((-2.675, -.991), (-.894, .790), (2.436, 4.120), (4.217, 5.742))
PAD_AXIS = .0505

# Centres of the two rows on each side, in room space (object2372).
# The offset of the last pair leaves a wider seam. Object2378 has
# four downward displays and four on sloping ends facing across a rib.
CEILING = (
    ((-.985, 1.069, -6.925), (-.987, 1.062, -5.254)),
    ((-.953, 1.062, -1.820), (-.953, 1.062, -.162)),
    ((-.953, 1.119, 3.262), (-.953, 1.119, 4.984)),
)
SOFFIT = 2.550
