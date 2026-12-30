"""The cargo hall of the Endar Spire (`m01ab_10a` in `end_m01ab`), south of the long starboard corridor.

The brief is docs/remaster/endar-spire-cargo.md. The original is a copy of the transfer station with three windows in the east
wall and seven crates in other places. station.py builds what both rooms share. Lengths are metres.
"""
import numpy as np

import carried
import corridor
import crate
import deskwall
import laststand
import station
import trims

ROOM = 'm01ab_10a'
SHIFT = np.array([.080, .179, 1.27])       # From the space of the transfer station to the space of this room.
MIDDLE = station.MIDDLE + SHIFT[0]
LEVEL = .38                                # The brightness of the whole room.
CRATES = [(3.803, 2.9813), (3.803, 3.4872), (3.803, 4.0212), (-3.5425, -2.1524), (-3.5425, -1.6465), (-3.5425, -1.1125), (-3.5425, .6522)]


def moved(part):
    texture = laststand.PALE if part['texture'] == deskwall.ARCH_PALE else part['texture']       # The bands on the arches are nearly white here.
    return part | dict(texture=texture, positions=np.asarray(part['positions'], float) + SHIFT)


def shared():
    """The parts of the transfer station that this room has too. The corridor in the north brings the lamps of that doorway."""
    out = []
    for part in station.kept() + station.arches() + station.closed(False) + station.slats() + station.shades() + [station.deck_shade()]:
        points, faces = part['positions'], part['indices']
        number = carried.pieces(points, faces)
        stays = np.ones(len(faces), bool)
        for n in np.unique(number):
            p = points[np.unique(faces[number == n])]
            low, high = p.min(0), p.max(0)
            window = low[0] > 5.2 and part['texture'] == 'rs_shadow'
            stays[number == n] = not (low[1] > 7.90 or window)
        middle = points[faces].mean(1)
        if part['texture'] in ('rs_panels', 'rs_umber', 'rs_roof', 'h2_iron', 'h2_belt'):      # The upper panels of the east wall.
            stays &= ~((middle[:, 0] > 5.1) & (middle[:, 2] > .52) & (middle[:, 2] < 1.90) & np.any([(middle[:, 1] > low + .02) & (middle[:, 1] < high - .02) for low, high in station.BAYS], 0))
        if stays.any():
            out.append(part | dict(indices=faces[stays]))
    return [moved(part) for part in out]


def parts():
    """Everything in the room that is not a curved wall."""
    heads = [trims.block('h2_iron', (5.36, low + SHIFT[1], 2.965), (5.52, high + SHIFT[1], 3.10), (0, 1)) | dict(new=True) for low, high in station.BAYS]     # They close the walls over the windows.
    return shared() + heads + [moved(part) for part in station.corners()] + crate.crates([(x - SHIFT[0], y - SHIFT[1]) for x, y in CRATES], SHIFT) + carried.corridor('cargo')


def groups():
    return [(walls, lambda mesh, way=way: moved_mesh(way(mesh))) for walls, way in station.groups()]


def moved_mesh(mesh):
    return mesh | dict(points=mesh['points'] + SHIFT)


def lights(offset):
    """The lamps are those of the transfer station. The corridor in the north lights its own doorway."""
    return [lamp for lamp in station.lights(np.add(offset, SHIFT)) if lamp['at'][1] - offset[1] - SHIFT[1] < 8]


# Where the original's own lamps go dark.
DARKENED = [(corridor.SHIP_LAMPS + ('lhr_wall07',), (MIDDLE + x, y, 1.57), 3.9) for x in (-3.1, 0, 3.1) for y in (-4.7, -1.5, 1.8, 4.7)]
