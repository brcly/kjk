"""The short corridor of the Endar Spire (`m01aa_08c` in `end_m01aa`) between the east door of the bridge and the room of Trask's last stand.

The brief is docs/remaster/endar-spire-east.md. Everything is built in the frame of straight.py. X of that frame is Y of the
room, and side 1 is the west wall. Lengths are metres.
"""
import numpy as np

import bend
import bridge
import corridor
import hall
import straight
import trims
from crossing import to_main

ROOM = 'm01aa_08c'
LEVEL = .514                         # The brightness of the whole room.
PLACE = np.array([.090, 0, 1.27])   # The middle of the corridor on the X of the room, and the height of the frame over the deck.
ENDS = (-4.671, 4.721)
STRETCHES = [(ENDS[0], -2.550, 2), (-2.120, 2.170, 4), (2.600, ENDS[1], 2)]
RIBS = [(-2.550, -2.120), (2.170, 2.600)]
WELLS = [(-3.610, -1.060), (1.110, 3.660)]
# The reds are duller than in the other corridors, and the pipes are nearly black, as in the original.
SWAP = hall.SWAP | {'h2_frame': 'rs_eastred', 'rs_frame': 'rs_eastred', 'rs_maroon': bridge.DARKRED, 'h2_passdeck': 'rs_eastdeck', 'rs_pipe': 'rs_blackpipe', 'rs_palepipe': 'rs_greypipe'}
WARM = np.array([1.03, 1.0, .93])   # The walls look a little warmer here than in the other corridors.
AMBER = np.array([1.0, .62, .22])


def placed(part):
    """A part from the frame of straight.py in its place in the room."""
    key = 'positions' if 'positions' in part else 'points'
    return part | {key: to_main(np.asarray(part[key], float)) + PLACE, 'normals': to_main(np.asarray(part['normals'], float))}


def groups(openings=WELLS):
    """All curved shapes, with the way that brings their meshes to their place. The openings of the ceiling show pipes."""
    rng, pipes = np.random.default_rng(83), []
    for a, b in openings:
        pipes += bend.pale_pipes(corridor.well_pipes(rng, a, b))
    for side in (-1, 1):
        for y, radius in corridor.CHANNEL:
            pipes += bend.pale_pipes(corridor.pipe(rng, *ENDS, side * y, 2.35 - radius, radius, corridor.DARK, corridor.DARK))
    return [(bend.straight_walls(STRETCHES, RIBS, [ENDS]) + pipes, lambda mesh: placed(corridor.turned(mesh)))]


def cavities():
    """Dark boxes behind both end walls, round the slots of the doors. They close the hairlines between the walls and the doorways."""
    out = []
    for y0, y1 in ((4.78, 5.22), (-5.36, -4.78)):
        for x0, x1, z0, z1 in ((-2.95, 2.95, 2.90, 3.02), (-2.95, -2.80, -.12, 3.02), (2.80, 2.95, -.12, 3.02)):
            out.append(trims.block('rs_iron', (PLACE[0] + x0, y0, z0), (PLACE[0] + x1, y1, z1), (0, 1), .003))
        out.append(trims.block('rs_iron', (PLACE[0] - 3.3, y0 - .4, -.12), (PLACE[0] + 3.3, y1, -.03), (0, 1), .003))      # Under the sill.
    return out


def flat(original, openings=WELLS, end=None):
    """All flat parts, in the room. `original` holds the meshes of the original room, and `end` the wall round a door."""
    turn = to_main(np.eye(3))                     # The rows are the turned axes, so its transpose turns back.
    boxes, stand = corridor.housings(original, [(side, a, b) for side in (-1, 1) for a, b in RIBS], (lambda p: (p - PLACE) @ turn.T, lambda p: to_main(p) + PLACE))
    parts = corridor.red_plates(ENDS, WELLS) + straight.ceiling_end(ENDS[0], 1) + straight.ceiling_end(ENDS[1], -1) + straight.ceiling(ENDS, STRETCHES, RIBS, openings)
    parts += straight.grates(ENDS) + straight.shades(STRETCHES) + straight.lamps(ENDS, STRETCHES, RIBS, stand)
    north = south = end or straight.door_end(both=False)             # The bridge and the room in the south bring their own halves of the doorways.
    about = [-1, -1, 1]
    doors = [part | dict(positions=part['positions'] + PLACE + [0, ENDS[1], 0]) for part in north]
    doors += [part | dict(positions=part['positions'] * about + PLACE + [0, ENDS[0], 0], normals=part['normals'] * about) for part in south]
    boxes = [part | dict(texture='rs_iron') if part['texture'] == corridor.PLAIN else part for part in boxes]      # The original shows a black recess round the small lamps.
    return boxes + [placed(part) for part in parts] + doors + cavities()


def lights(offset, openings=WELLS, amber=True):
    """One light for every lamp. `amber` adds the glow in the corner beside the south door."""
    out = []

    def lamp(x, d, z, colour, radius, aim, way=(1, 0, 0), half=0.0, air=0):
        if aim == (0, -np.sign(d) * .5, -.87):      # The lines of lamps throw less light on the lower walls than in the other corridors.
            colour = colour * .4
        out.append(dict(at=to_main(np.array([x, d, z], float)) + PLACE + offset, colour=colour * WARM, radius=radius, aim=to_main(np.array(aim, float)), cone=0, way=to_main(np.array(way, float)), half=half, air=air))

    straight.lights(lamp, ENDS, STRETCHES, RIBS)
    faint = lambda x, d, z, colour, *rest: lamp(x, d, z, colour * (.42 if d else 1.25), *rest)      # The walls beside the doors are darker than the doors.
    straight.door_lights(faint, ENDS[0], 1)
    straight.door_lights(faint, ENDS[1], -1)
    for a, b in openings:                           # The deck throws light up into the openings of the ceiling.
        lamp((a + b) / 2, 0, -.9, straight.WHITE * .17, 3.6, (0, 0, 1), half=.8)
    for d, z, aim in ((-3.7, .9, (.55, -.6, .5)), (-3.6, -.1, (.55, -.6, -.6))) if amber else ():
        lamp(-4.6, d, z, AMBER * .45, 2.6, aim)
    return out


def paints(folder):
    """The dark pipes over the ceiling, and the deck and the red in the duller tones of this corridor."""
    corridor.tinted(folder, 'h2_passdeck', 'rs_eastdeck', (.91, .90, .90))
    corridor.tinted(folder, 'rs_frame', 'rs_eastred', (1.25, 1.96, 1.50))
    corridor.tinted(folder, 'rs_shaded', 'rs_blackpipe', (.92, .90, .85))
    corridor.tinted(folder, 'rs_shaded', 'rs_greypipe', (.98, .95, .89))


# Where the original's own lamps go dark.
DARKENED = [(corridor.SHIP_LAMPS, (PLACE[0] + x, y, z), 2.6) for x in (-3.9, -1.3, 1.3, 3.9) for y in (-2.55, 0, 2.55) for z in (.8, 2.5)]
DARKENED += [(corridor.SHIP_LAMPS, (PLACE[0], y, 1.4), 1.6) for y in (-4.9, 4.9)]       # Blue lamps in the frames of both doors.
