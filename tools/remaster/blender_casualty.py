"""Republic isolation equipment. Local +Y faces the surviving aisle."""

from math import cos, pi, radians, sin
from random import Random

import bpy
from blender_headwall import Section
from blender_passage import DECK, HALF, outline, pocket, raceway, sprung_leaf, tube
from mathutils import Matrix


def blackout(parent, ceiling=False):
    """Reuse the liner and its sockets, with the main lighting circuit tripped."""
    if ceiling:
        raceway(parent)
    else:
        pocket(parent, HALF)
    swaps = {'white': 'belt', 'slat': 'iron', 'hull': 'plate', 'pearl': 'belt', 'locker': 'belt'}
    for obj in parent.all_objects:
        slots = obj.data.materials
        slot = slots[0].name.removeprefix('rs_')
        if slot in swaps:
            slots[0] = bpy.data.materials['rs_' + swaps[slot]]
    if ceiling:
        return
    s = Section(parent, 'Reserve circuit')
    for x in (-0.5885, 0.5885):
        for z in (0.24, 0.30, 0.36):
            s.box('Cold filament', 'iron', x, -4.707, z, 1.008, 0.014, 0.015, 0.002)
    reserve_lamp(parent)


def reserve_lamp(parent):
    s = Section(parent, 'Reserve pilot')
    s.box('Pilot recess', 'seal', 0, -4.673, 0.278, 0.45, 0.093, 0.174, 0.012)
    for x in (-0.083, 0.083):
        s.box('Battery lamp', 'lamp', x, -4.625, 0.278, 0.143, 0.036, 0.063, 0.007)


def switchboard(parent):
    """Flush light belt interrupted by a recessed casualty board at the fork."""
    pocket(parent)
    s = Section(parent, 'Section isolators', (0, -4.19, 0.147))
    b = s.box
    s.profile('Load case', 'iron', outline(3.21, 1.707, 0.352), -0.57, -0.09, 0.023)
    s.profile('Ceramic hood', 'locker', outline(3.17, 1.665, 0.34), -0.16, -0.022, 0.018)
    s.rim('Inset bead', 'rim', outline(2.96, 1.467, 0.283), outline(2.887, 1.39, 0.251),
          -0.04, 0.019, 0.009)
    s.profile('Black glass', 'seal', outline(2.897, 1.412, 0.257), -0.035, -0.004, 0.007)
    # A physical mimic panel. The two outboard cut-outs have opened. Cool
    # bus bars join the two surviving segments. No player-facing lettering.
    for side in (-1, 1):
        x = side * 1.149
        b('Breaker box', 'belt', x, 0.037, 0.023, 0.371, 0.108, 1.104, 0.024)
        for i in range(3):
            z = 0.36 - 0.335 * i
            b('Knife well', 'seal', x, 0.096, z, 0.289, 0.034, 0.275, 0.009)
            for dx in (-0.067, 0, 0.067):
                b('Feed', 'band', x + dx, 0.116, z, 0.023, 0.015, 0.208, 0.003)
            tripped = i == (0 if side == 1 else 2)
            b('Cut-out', 'ruby' if tripped else 'pearl', x, 0.158, z + (-0.05 if tripped else 0.05),
              0.237, 0.102, 0.081, 0.014)
            b('Tell-tale', 'alarm' if tripped else 'cove', x, 0.116, z + 0.102, 0.166, 0.023, 0.02, 0.002)
        for i in range(6):
            b('Cooling grille', 'iron', side * (0.414 + 0.077 * i), 0.004, 0.523,
              0.043, 0.028, 0.15, 0.004)
        for z in (-0.64, 0.64):
            s.bolt(0.895 * side, 0.001, z)
    s.rim('Plot frame', 'plate', outline(1.802, 0.788, 0.068), outline(1.696, 0.69, 0.04),
          -0.01, 0.052, 0.007)
    for i in range(7):
        x = (i - 3) * 0.222
        z = -0.045 if i < 3 else 0.046
        c = 'alarm' if i == 6 else 'guide' if i in (0, 3) else 'cove'
        b('Bus', 'meter', x, 0.002, z, 0.205, 0.018, 0.113, 0.003)
        b('Repeater', c, x, 0.014, z, 0.145, 0.012, 0.036, 0.002)
        if i in (1, 4):
            sign = -1 if i == 1 else 1
            b('Spur', 'plot', x, 0.003, sign * 0.15, 0.078, 0.014, 0.105, 0.002)
            b('Repeater', 'alarm' if i == 4 else 'cove', x, 0.006, sign * 0.222, 0.138, 0.019, 0.039, 0.003)
        for j in range(3):
            b('Key', ('lamp' if i == 6 else 'bone') if j == 0 else 'alloy',
              x + (j - 1) * 0.06, 0.116, -0.495, 0.048, 0.047, 0.069, 0.005)
    b('Key shelf', 'iron', 0, 0.049, -0.512, 1.747, 0.113, 0.198, 0.018)
    b('Lamp visor', 'ruby', 0, 0.082, 0.694, 1.821, 0.233, 0.121, 0.024)
    b('Task light', 'read', 0, 0.119, 0.632, 1.534, 0.121, 0.027, 0.006)


def pedestal(parent):
    s = Section(parent, 'Raised conduit shoe')
    s.box('Foot', 'iron', 0, 0, -0.094, 1.541, 0.398, 0.116, 0.015)
    s.box('Plinth', 'plate', 0, 0, -0.023, 1.482, 0.387, 0.047, 0.009)
    for i in range(13):
        s.box('Drain', 'seal', (i - 6) * 0.079, 0.198, -0.08, 0.047, 0.013, 0.055, 0.003)
    for x in (-0.654, 0.654):
        s.box('Stop', 'ruby', x, 0.204, -0.072, 0.184, 0.042, 0.089, 0.008)
        s.box('Insert', 'rim', x, 0.226, -0.072, 0.111, 0.012, 0.022, 0.002)


def fragments(parent, reach, seed):
    """Small irregular pieces of insulation and broken trim, flat on the treads."""
    rng = Random(seed)
    for _ in range(36):
        x = rng.uniform(-1.91, 1.91)
        y = rng.uniform(1.36, reach)
        r = rng.uniform(0.03, 0.168) * (1.18 - 0.51 * (y - 1.36) / (reach - 1.36))
        s = Section(parent, 'Spall', (x, y, DECK - 0.004))
        s.frame @= Matrix.Rotation(rng.random() * pi, 4, 'Z') @ Matrix.Rotation(pi / 2, 4, 'X')
        points = [(cos(a * pi / 3) * r * rng.uniform(0.55, 1.3),
                   sin(a * pi / 3) * r * rng.uniform(0.25, 0.75)) for a in range(6)]
        s.profile('Flake', rng.choice(('iron', 'seal', 'kick', 'ruby', 'belt')), points, 0,
                  rng.uniform(0.016, 0.049), 0.002)


def rupture(parent):
    """Compression failure. The deckhead and two jacket leaves have folded apart."""
    s = Section(parent, 'Open return')
    b = s.box
    b('Rear wall', 'seal', 0, -0.093, 0.391, 10.25, 0.22, 3.94, 0.01)
    for side in (-1, 1):
        x = side * 2.964
        b('Return cheek', 'belt', x, 0.185, 0.168, 2.418, 0.391, 3.035, 0.023)
        b('Return stripe', 'oxide', x, 0.384, 0.029, 2.401, 0.052, 0.368, 0.008)
        b('Post', 'iron', side * 1.972, 0.469, 0.144, 0.321, 0.467, 3.359, 0.031)
        for i in range(6):
            b('Sink', 'alloy', side * 2.345, 0.411, 0.499 + i * 0.109, 0.319, 0.122, 0.051, 0.006)
    for i in range(5):
        x = (i - 2) * 0.675
        drum = Section(parent, 'Coolant reservoir', (x, 0.468, 0.21), 90)
        drum.knob('Barrel', 'iron' if i % 2 else 'alloy', 0, -1.52, 0, 0.307, 3.04, 24)
        for z in (-0.945, -0.69, 0.439, 0.597, 1.111):
            drum.knob('Collar', 'belt', 0, z, 0, 0.329, 0.107, 24)
            drum.knob('Band', 'rim', 0, z, 0, 0.335, 0.028, 24)
        b('Sight glass', 'seal', x, 0.77, 0.104, 0.229, 0.061, 0.822, 0.02)
        for j in range(7):
            lit = (i in (2, 3) and j < 6) or (i == 1 and j < 2)
            b('Heat tell-tale', 'reserve' if lit else 'belt', x, 0.802, -0.179 + 0.094 * j,
              0.132, 0.021, 0.062, 0.007)
    b('Fractured header', 'iron', 0, 0.798, 1.564, 4.137, 0.51, 0.392, 0.024)
    b('Emergency wash', 'reserve', 0.52, 0.935, 1.353, 1.891, 0.29, 0.056, 0.011)
    for x in (-1.69, 1.69):
        b('Header flange', 'iron', x, 0.96, 0.254, 0.251, 0.262, 2.419, 0.019)
        for i in range(4):
            b('Emergency wash', 'reserve', x, 1.095, i * 0.319, 0.116, 0.065, 0.239, 0.013)
    for i in range(4):
        z = i * 0.084
        tube(s, 'Stripped loom', ('seal', 'band', 'oxide', 'iron')[i], [
            (-2.16, 0.384, 1.52 - z), (-1.81, 1.178, 1.308 - z),
            (-1.431, 1.449, 0.614 - z), (-1.047, 1.603, 0.26 - z),
            (-0.64, 1.639, 0.174 - z), (-0.17, 1.602, 0.283 - z),
            (0.671, 1.346, 0.816 - z), (1.47, 1.073, 1.28 - z),
            (2.0, 0.593, 1.512 - z)], 0.034)
    # A sheared roof stay is still pinned at the port end, the other end
    # resting on the deck. Both edges and the broken light follow the stay.
    brace = Section(parent, 'Dropped deck beam', (0.026, 2.08, 0.156))
    brace.frame @= Matrix.Rotation(radians(28), 4, 'Y')
    brace.box('Spine', 'iron', 0, 0, 0, 5.728, 0.279, 0.27, 0.031)
    brace.box('Web', 'ruby', 0, 0.145, 0, 5.609, 0.065, 0.163, 0.011)
    for z in (-0.126, 0.126):
        brace.box('Flange', 'alloy', 0, 0.146, z, 5.698, 0.083, 0.037, 0.006)
    for i in range(8):
        x = (i - 3.5) * 0.684
        brace.box('Cradle', 'seal', x, 0.187, 0, 0.552, 0.037, 0.115, 0.009)
        brace.box('Broken strip', 'reserve' if i in (1, 2, 6) else 'plate', x, 0.208, 0,
                  0.482, 0.017, 0.062, 0.004)
    b('Hanger', 'iron', -2.436, 2.08, 1.622, 0.292, 0.4, 0.528, 0.023)
    for x, path in [
        (-1.558, [(0.487, -0.349), (0.943, -0.683), (1.582, -1.006),
                  (2.024, -1.067), (2.412, -1.01), (2.781, -0.874), (3.03, -0.679)]),
        (-0.283, [(0.487, -0.418), (0.942, -0.494), (1.297, -0.688),
                  (1.737, -0.975), (2.12, -1.142), (2.639, -1.162)]),
    ]:
        sprung_leaf(parent, x, 1.223, path)
    fragments(parent, 4.04, 702)


def shutters(parent):
    """Armoured fire curtain dropped across the east run with torn wiring."""
    s = Section(parent, 'Crash shutter')
    b = s.box
    b('Seal', 'seal', 0, -0.1, 0.41, 10.32, 0.211, 3.92)
    for i in range(10):
        z = -1.142 + i * 0.31
        b('Slat', 'plate', 0, 0.131, z, 7.92, 0.292, 0.302, 0.025)
        b('Return', 'iron', 0, 0.278, z - 0.103, 7.894, 0.037, 0.055, 0.008)
    for side in (-1, 1):
        x = side * 2.267
        # Carry the red waist band around into the recessed end stops.
        b('Wing', 'belt', side * 4.152, 0.093, 0.174, 1.752, 0.394, 2.94, 0.022)
        b('Belt', 'ruby', side * 4.236, 0.314, -0.026, 1.437, 0.074, 0.188, 0.011)
        b('Hydraulic housing', 'iron', side * 3.38, 0.372, 0.181, 0.732, 0.387, 2.794, 0.04)
        b('Access', 'hull', side * 3.38, 0.551, 0.187, 0.619, 0.129, 2.276, 0.027)
        b('Recess', 'seal', side * 3.38, 0.612, 0.187, 0.388, 0.104, 1.786, 0.021)
        for i in range(7):
            b('Louvre', 'alloy', side * 3.38, 0.665, -0.578 + i * 0.093,
              0.303, 0.069, 0.038, 0.006)
        b('Reserve light', 'reserve', side * 3.38, 0.662, 0.533, 0.213, 0.061, 0.813, 0.013)
        for i in range(4):
            b('Cage', 'iron', side * 3.38, 0.708, 0.239 + i * 0.196,
              0.41, 0.097, 0.026, 0.004)
        b('Guide', 'oxide', x, 0.315, 0.154, 0.547, 0.399, 3.081, 0.039)
        b('Track', 'iron', x, 0.512, 0.154, 0.356, 0.075, 2.996, 0.017)
        for z in (-0.842, -0.416, 0.919, 1.352):
            b('Collet', 'alloy', x, 0.573, z, 0.479, 0.173, 0.158, 0.014)
            s.bolt(x, 0.657, z)
        for i in range(4):
            b('Stop lamp', 'alarm', x, 0.571, 0.079 + i * 0.132, 0.231, 0.079, 0.079, 0.012)
        for z in (-0.522, 0.817):
            b('Stay', 'iron', side * 1.025, 0.366, z, 2.011, 0.171, 0.178, 0.014)
        # Offset pivots on a pair of raked hydraulic locking arms.
        arm = Section(parent, 'Locking arm', (1.143 * side, 0.765, 0.103))
        arm.frame @= Matrix.Rotation(radians(-side * 30), 4, 'Y')
        arm.box('Backbone', 'iron', 0, 0, 0, 2.764, 0.302, 0.389, 0.026)
        arm.box('Guard', 'ruby', 0, 0.167, 0, 2.648, 0.103, 0.319, 0.021)
        arm.box('Inlay', 'oxide', 0, 0.227, 0, 1.839, 0.043, 0.181, 0.009)
        for i in range(5):
            arm.box('Witness', 'bone', (i - 2) * 0.327, 0.251, 0, 0.169, 0.018, 0.086, 0.005)
        for u in (-1.028, 1.028):
            arm.knob('Bearing', 'belt', u, 0.219, 0, 0.226, 0.106)
            arm.knob('Bush', 'rim', u, 0.319, 0, 0.139, 0.042)
            arm.knob('Axle', 'iron', u, 0.355, 0, 0.099, 0.039)
    b('Shoe', 'iron', 0, 0.498, -0.637, 0.728, 0.485, 1.317, 0.032)
    b('Shroud', 'belt', 0, 1.036, -0.551, 1.136, 0.241, 0.617, 0.03)
    b('Cover', 'ruby', 0, 1.167, -0.551, 0.983, 0.079, 0.47, 0.019)
    for i in range(5):
        b('Vent', 'iron', (i - 2) * 0.129, 1.209, -0.551, 0.064, 0.022, 0.253, 0.005)
    b('Headbox', 'iron', 0, 0.511, 1.547, 4.032, 0.486, 0.343, 0.021)
    b('Safety wash', 'reserve', 0, 0.614, 1.359, 2.593, 0.201, 0.063, 0.009)
    for i in range(3):
        tube(s, 'Pulled lead', ('iron', 'seal', 'band')[i], [
            (-3.169, 0.228, 1.472), (-2.118, 0.706, 1.368 - i * 0.083),
            (-1.358, 1.034, 0.927 - i * 0.098), (-1.047, 1.19, 0.593 - i * 0.101),
            (-0.701, 1.203, 0.154 - i * 0.109), (-0.656, 1.249, -0.142 - i * 0.111),
            (-0.586, 1.268, -0.28 - i * 0.117)], 0.034)
    sprung_leaf(parent, 1.27, 1.124, [(0.246, -0.39), (0.704, -0.518), (1.055, -0.817),
                                    (1.37, -1.106), (1.795, -1.163), (2.191, -1.067)])
    fragments(parent, 2.568, 813)


def service_case(parent):
    """Interrupted repair. A work lamp in the lid and an empty third clip."""
    s = Section(parent, 'Portable test set', (0, 0, DECK))
    b = s.box
    b('Feet', 'seal', 0, 0, 0.024, 0.682, 0.391, 0.062, 0.012)
    b('Tub', 'ruby', 0, 0, 0.105, 0.763, 0.468, 0.156, 0.026)
    b('Seal', 'iron', 0, 0, 0.182, 0.781, 0.481, 0.051, 0.012)
    b('Lining', 'seal', 0, 0, 0.205, 0.708, 0.405, 0.036, 0.011)
    for x in (-0.277, 0.277):
        b('Latch', 'rim', x, 0.244, 0.139, 0.073, 0.029, 0.111, 0.005)
        b('Handle foot', 'alloy', x * 0.51, 0.271, 0.103, 0.03, 0.092, 0.04, 0.004)
    b('Grip', 'iron', 0, 0.314, 0.103, 0.319, 0.042, 0.044, 0.009)
    for i in range(3):
        x = 0.159 - i * 0.137
        for y in (-0.096, 0.096):
            b('Clip', 'belt', x, y, 0.233, 0.112, 0.037, 0.044, 0.006)
        if i != 1:
            s.knob('Spare', 'pearl', x, -0.135, 0.259, 0.047, 0.27)
            for y in (-0.151, 0.124):
                s.knob('Terminal', 'band', x, y, 0.259, 0.052, 0.031)
    lid = Section(parent, 'Lamp', (0, -0.216, DECK + 0.192), 19)
    lid.box('Shell', 'ruby', 0, -0.034, 0.238, 0.769, 0.089, 0.479, 0.023)
    lid.box('Recess', 'iron', 0, 0.009, 0.239, 0.687, 0.049, 0.381, 0.012)
    lid.box('Valance', 'seal', 0, 0.034, 0.321, 0.569, 0.037, 0.133, 0.011)
    lid.box('Inspection strip', 'read', 0, 0.057, 0.321, 0.498, 0.028, 0.083, 0.009)
    for x in (-0.205, -0.102, 0, 0.102, 0.205):
        lid.box('Guard', 'iron', x, 0.065, 0.321, 0.012, 0.029, 0.144, 0.003)
    for i in range(4):
        lid.knob('Socket', 'rim', (i - 1.5) * 0.091, 0.025, 0.15, 0.031, 0.041)
        lid.knob('Pin', 'seal', (i - 1.5) * 0.091, 0.064, 0.15, 0.022, 0.008)


ASSEMBLIES = [
    ('ServiceCase', service_case),
    ('PassageCold', blackout),
    ('PassageBlackout', lambda parent: blackout(parent, ceiling=True)),
    ('PassageBoard', switchboard),
    ('ConduitShoe', pedestal),
    ('Shutters', shutters),
    ('Rupture', rupture),
]
