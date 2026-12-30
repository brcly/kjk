"""The lamps of the crew quarters, and the light file that puts them into the mod."""
import json
from pathlib import Path

import numpy as np

from quarters import ARCHES, MIDDLE, ROOM, SIDES

BLUE, COOL, CLEAR, WARM, AMBER = (np.array(c) for c in ([.40, .62, 1], [.62, .82, 1], [.84, .95, 1], [1, .86, .64], [1, .48, .10]))
ACROSS, ALONG, UP = (1, 0, 0), (0, 1, 0), (0, 0, 1)
LEVEL = .405  # The brightness of the whole room.
# For some rooms, one factor for the level and one for the strength of each lamp, in the order of the room's `lights`. They were solved
# from pictures of the original and of ours. A room whose lamps change in number must be solved again or taken out of the file.
# `doors` are soft lamps in front of the doors that were too dark. They stand in the coordinates of the area.
BALANCE = json.loads((Path(__file__).parent / 'balance.json').read_text())


def lights(offset):
    """One light for every lamp that can be seen. Each lights its own surroundings, so the room keeps dark places."""
    out = []

    def lamp(at, colour, radius, aim, way=(0, 0, 0), half=0.0, cone=0, air=0):
        """`way` and `half` are the direction and half the length of a tube. `air` is its share in the haze."""
        out.append(dict(at=np.add(at, offset), colour=colour, radius=radius, aim=aim, cone=cone, way=way, half=half, air=air))

    # The arches, overhead and at the sides.
    for y, end in ARCHES:
        for x in (-2.2, 1.6):
            lamp((x, y, 1.80), BLUE * (.06 if y > 7 else .95), 4.2, (0, 0, -1), ACROSS, 1.6, air=.5)
        for side in (-1,) if end is not None else (-1, 1):
            lamp((MIDDLE + side * 4.70, y, .13), CLEAR * .65, 2.6, (-side, 0, 0), UP, .5, air=.5)
    # The lamps under the shelves, and the same lamps on the side walls.
    for side, bay in ((-1, SIDES[1]), (-1, SIDES[2]), (1, SIDES[2])):
        for y in np.linspace(*bay, 5)[1::2]:
            lamp((-5.63 if side < 0 else 2 * MIDDLE + 5.58, y, -.24), (WARM * .35 + CLEAR * .65) * .34, 1.7, (side * .35, 0, -.94), ALONG, .6, air=.2)
        for y, way in ((bay[0] + .42, -1), (bay[1] - .42, 1)):
            lamp((-5.60 if side < 0 else 2 * MIDDLE + 5.55, y, -.27), (WARM * .75 + CLEAR * .25) * .50, 1.6, (0, way * .8, -.6), cone=.2)
    # The tubes behind the beds and the desks.
    for x in (-3.2, 2.65):
        lamp((x, -7.12, .73), CLEAR * 1.2, 3.0, (0, .45, -.89), ACROSS, .8, cone=.45, air=.5)
        lamp((x + .15, 8.0, .72), CLEAR * .5, 3.0, (0, -1, 0), ACROSS, .7, cone=.2, air=.5)
        lamp((x + .15, 8.0, -.30), CLEAR * .7, 1.8, (0, -1, 0), ACROSS, .7, cone=.2, air=.5)
    # Their light on their own recesses, on the wall over the pillows, and on the lockers beside both beds.
    for x in (-3.2, 2.65):
        lamp((x, -6.99, .73), (WARM * .4 + CLEAR * .6) * .9, 1.5, (0, -1, 0), ACROSS, 1.0)
        lamp((x, 8.22, .72), (WARM * .4 + CLEAR * .6) * .9, 1.5, (0, 1, 0), ACROSS, 1.0)
    for x in (-2.1, 1.55):
        lamp((x, -6.55, -.45), CLEAR * .75, 1.5, (0, -1, 0), ACROSS, .45)
    lamp((3.85, -5.75, 1.05), COOL * .60, 2.2, (1, 0, 0), ALONG, .9)
    lamp((-5.0, -5.4, -.05), COOL * .45, 2.2, (-1, 0, -.4), ALONG, 1.0)
    # The lamp of the column between the beds.
    lamp((MIDDLE, -6.0, .45), CLEAR * 1.1, 2.2, (0, .55, -.83), UP, .3, cone=.45, air=.5)
    # The strips of light round the feet of the beds.
    for x in (-2.18, 1.63):
        lamp((x, -3.36, -1.12), CLEAR * 1.2, 1.9, (0, 1, 0), ACROSS, .7)
        for side in (-1, 1):
            lamp((x + side * 1.12, -5.0, -1.12), CLEAR * .8, 1.4, (side, 0, 0), ALONG, 1.1)
    # The bright ends of the sofas, the screens of the desks and the sides of the round door.
    for x in (-2.75, 2.2):
        lamp((x, 1.40, -.95), CLEAR * 1.1, 1.8, (0, -1, 0))
    for x in (-1.13, .57):
        lamp((x, 7.85, -.05), AMBER * .75, 2.0, (0, -1, 0), air=.3)
    for y in (-3.3, -1.52, .25):
        lamp((4.75, y, .08), COOL * .6, 1.8, (-1, 0, 0), UP, .5, air=.2)
    # The alcove beside the left bed, and the windows.
    lamp((-4.75, -5.35, 1.45), (COOL * .5 + CLEAR * .5) * 1.0, 3.0, (-.5, 0, -.86), ALONG, 1.1)
    for bay in SIDES[1:]:
        lamp((-4.15, sum(bay) / 2, 1.25), COOL * .2, 2.4, (-1, 0, -.2), ALONG, 1.2)
    # The light of the arches that the ceiling throws back. The original's ceiling is a clear blue.
    for y, share in ((-4.45, 1.05), (-2.0, .45), (1.4, .70), (3.6, .75), (6.2, .25)):
        for x in (-2.4, 1.84):
            lamp((x, y, .35), (BLUE * .55 + COOL * .22) * share, 2.6 if y < -4 else 3.6, (0, 0, 1), ACROSS, 1.2)
    return out


def light_file(path, offset, others=()):
    """The light of the first area. `others` are its rooms besides the crew quarters, as in `rooms`."""
    line = lambda v: '[' + ', '.join(f'{x:.3f}' for x in v) + ']'
    text = f'# Written by tools/remaster/endar_spire/lamps.py.\n\n[[level]]\nroom = "{ROOM}"\nlevel = {LEVEL}\n'
    # The original's lamps in this room go dark. So do the lamps that it hides behind its walls, which would shine
    # through the gaps of the new ones, and the white light of the small red signals.
    both = (-3.6, 4.6)
    for texture, places in (('lhr_lit01', both), ('lhr_lit02', both), ('lhr_red01', both), ('lhr_trim03', (-3.6,)),
                            ('lhr_wall01', both), ('lhr_panl01', both), ('hidden lamp', both)):
        for y in places:
            text += (f'\n[[change]]\ntexture = "{texture}"\nnear = {line(np.add((-.5, y, .3), offset))}\nwithin = 6.2\n'
                     'strength = 0.0\nreason = "The new room has lamps of its own."\n')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + rooms(others, lights(offset)))


def rooms(others, first=()):
    """The lines for several rooms, each with its name, its level, its offset, its lamps and the places where the original's go dark. `first` holds lamps that come before those of the rooms."""
    line = lambda v: '[' + ', '.join(f'{x:.3f}' for x in v) + ']'
    text, balanced = '', []
    for room, level, at, own, darkened in others:
        fit = BALANCE.get(room, dict(level=1, lamps=[1] * len(own)))
        assert len(fit['lamps']) == len(own), f'balance.json has {len(fit["lamps"])} lamps for {room}, and the room has {len(own)}.'
        balanced += [lamp | dict(colour=np.multiply(lamp['colour'], k)) for lamp, k in zip(own, fit['lamps'])]
        balanced += fit.get('doors', [])
        text += f'\n[[level]]\nroom = "{room}"\nlevel = {round(level * fit["level"], 4)}\n'
        for textures, near, within in darkened:
            for texture in textures:
                text += (f'\n[[change]]\ntexture = "{texture}"\nnear = {line(np.add(near, at))}\nwithin = {within}\n'
                         'strength = 0.0\nreason = "The new room has lamps of its own."\n')
    for lamp in [*first] + balanced:
        text += '\n[[placed]]\n' + ''.join(f'{k} = {line(v) if np.ndim(v) else round(float(v), 3)}\n' for k, v in lamp.items())
        text += 'reason = "A lamp of the new room."\n'
    return text
