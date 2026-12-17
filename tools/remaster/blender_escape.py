"""Crew seating, freight controls and lifeboat fittings for a Republic service deck."""

import sys
from math import pi
from pathlib import Path

from mathutils import Matrix
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_export import export
from blender_headwall import Section
from blender_escape_fittings import feeder, terminal, terminal_base
from blender_lifeboats import backstop, dispatch, divider, end_liner, end_web, socket
from blender_passage import outline, pocket, pressure_seal
from blender_republic import library
from blender_watch import bank, endwall, table


def freight_table(parent):
    """A load-rated sorting table with a pair of deck-bolted weigh cells."""
    table(parent, transfer=True)
    s = Section(parent, 'Weigh cells', (0, 0, -1.267))
    for sign in (-1, 1):
        y = 2.91 * sign
        b = s.box
        b('Foot', 'iron', 0, y, 0.055, 1.38, 0.73, 0.106, 0.022)
        b('Cushion', 'belt', 0, y, 0.137, 1.19, 0.612, 0.083, 0.015)
        b('Column', 'ruby', 0, y, 0.338, 1.102, 0.535, 0.357, 0.04)
        b('Bearer', 'frame', 0, y, 0.561, 1.548, 0.787, 0.118, 0.021)
        for side in (-1, 1):
            b('Cheek', 'hatch', side * 0.549, y, 0.336, 0.076, 0.461, 0.258, 0.018)
            b('Status', 'belt', side * 0.59, y, 0.35, 0.015, 0.298, 0.113, 0.005)
            b('Scale', 'read', side * 0.6, y, 0.35, 0.009, 0.205, 0.029, 0.002)
            b('Cap', 'iron', side * 0.446, y, 0.335, 0.069, 0.553, 0.349)
            b('Runner', 'alloy', side * 0.713, sign * 2.25, 0.595, 0.138, 3.197, 0.051)
        b('Load recess', 'seal', 0, y + sign * 0.269, 0.328, 0.642, 0.028, 0.224, 0.008)
        for j in range(4):
            b('Slat', 'rim', 0, y + sign * 0.288, 0.254 + j * 0.049, 0.579, 0.025, 0.016, 0.003)


def load_station(parent, *, outboard):
    """An inventory repeater flanked by the two load isolators, below the light rail."""
    bay = Section(parent, 'Cargo handling')
    bay.box('Backplate', 'iron', 0, -5.136, 0.743, 3.588, 0.253, 0.8, 0.019)
    for i in (-1, 0, 1):
        # Rake the control surface up towards a standing crew member. The
        # wall runners terminate behind the cheek of each equipment rack.
        x = i * 1.182
        bay.profile('Console', 'frame', [(-5.177, 0.33), (-4.834, 0.33),
                    (-4.834, 0.438), (-5.051, 1.121), (-5.184, 1.121)],
                    x - 0.584, x + 0.584, 0.019, across=True)
        s = Section(parent, 'Distribution', (x, -4.937, 0.763), 17.6)
        b = s.box
        b('Rim', 'rim', 0, 0.012, 0, 1.129, 0.041, 0.697, 0.014)
        b('Hood', 'wine', 0, 0.041, 0, 1.097, 0.04, 0.663, 0.015)
        if i:
            # Leave the outer shoulders free of controls beside the frame.
            dx = -i * 0.082
            b('Face', 'locker', dx, 0.064, 0, 0.519, 0.042, 0.609, 0.011)
            b('Relay', 'seal', dx, 0.086, 0.128, 0.43, 0.031, 0.238, 0.009)
            for j in range(3):
                z = 0.059 + j * 0.068
                b('Meter', 'rim', dx, 0.107, z, 0.37, 0.021, 0.041, 0.005)
                b('Indicator', ('belt', 'lamp', 'led')[j if i > 0 else 2 - j],
                  dx + 0.137, 0.121, z, 0.062, 0.013, 0.026, 0.002)
                u = dx + (j - 1) * 0.14
                b('Track', 'iron', u, 0.085, -0.14, 0.093, 0.024, 0.218, 0.006)
                b('Slot', 'seal', u, 0.099, -0.14, 0.039, 0.012, 0.179, 0.002)
                b('Switch', 'ruby' if j == 1 else 'alloy', u, 0.121,
                  -0.161 if outboard and j == 1 else -0.084, 0.108, 0.057, 0.057, 0.007)
            for sign in (-1, 1):
                s.bolt(i * 0.479, 0.062, sign * 0.258)
        else:
            b('Face', 'locker', 0, 0.064, 0, 0.958, 0.047, 0.608, 0.014)
            b('Bezel', 'seal', 0, 0.096, 0.067, 0.863, 0.057, 0.389, 0.015)
            b('Tally', 'plot' if outboard else 'meter', -0.062, 0.13, 0.068,
              0.637, 0.018, 0.312, 0.004, artwork=True)
            for j in range(3):
                b('Select', ('lamp', 'iron', 'kick')[j], 0.346, 0.14, 0.166 - j * 0.098,
                  0.101, 0.04, 0.058, 0.006)
            b('Keyboard', 'iron', 0, 0.092, -0.203, 0.861, 0.031, 0.107, 0.007)
            for j in range(9):
                b('Key', 'led' if j == 2 else 'kick', (j - 4) * 0.088, 0.119,
                  -0.203, 0.066, 0.037, 0.046, 0.004)



def jump_seat(parent, side, y):
    """An outward-facing seat cantilevered from the centre frame."""
    seat = Section(parent, 'Crew seat', (0, y, 0))
    seat.frame @= Matrix.Rotation(-side * pi / 2, 4, 'Z')
    b = seat.box
    for sign in (-1, 1):
        x = sign * 0.203
        seat.profile('Knee brace', 'iron', [(0.53, 0.102), (0.657, 0.102),
                     (1.23, 0.303), (1.23, 0.355), (0.53, 0.355)],
                     x - 0.038, x + 0.038, 0.012, across=True)
        b('Lug', 'rim', x, 0.65, 0.215, 0.124, 0.092, 0.237, 0.016)
    # Broad rolled nose, narrowing to the heel of the backrest.
    pan = Section(parent, 'Seat pan')
    pan.frame = seat.frame @ Matrix.Rotation(pi / 2, 4, 'X')
    pan.profile('Shell', 'locker', [
        (-0.29, -0.61), (-0.354, -1.413), (-0.269, -1.544), (0.269, -1.544),
        (0.354, -1.413), (0.29, -0.61)], 0.342, 0.443, 0.028)
    b('Edge strip', 'rim', 0, 1.543, 0.385, 0.413, 0.009, 0.032)
    b('Cushion', 'wine', 0, 1.127, 0.458, 0.573, 0.699, 0.061, 0.024)
    b('Seat pad', 'claret', 0, 1.128, 0.482, 0.539, 0.665, 0.047, 0.019)
    back = Section(parent, 'Seat back')
    back.frame = seat.frame @ Matrix.Translation((0, 0.74, 0.44)) @ Matrix.Rotation(0.179, 4, 'X')
    back.profile('Shell', 'locker', [(-0.338, -0.055), (-0.29, 0.555), (-0.217, 0.625),
                 (0.217, 0.625), (0.29, 0.555), (0.338, -0.055)], -0.167, 0.035, 0.022)
    back.box('Welt', 'wine', 0, 0.045, 0.311, 0.515, 0.067, 0.53, 0.026)
    for z, h in ((0.157, 0.201), (0.413, 0.29)):
        back.box('Pad', 'claret', 0, 0.08, z, 0.488, 0.081, h, 0.033)
    back.box('Head roll', 'wine', 0, 0.119, 0.468, 0.384, 0.041, 0.12, 0.019)


def crew_bank(parent):
    """Keep the ten outward-facing places, luminous dividers and overhead feeds."""
    b = Section(parent, 'Crew bank').box
    b('Deck channel', 'iron', 0, 0, 0.061, 1.316, 5.1, 0.122, 0.024)
    b('Seat bearer', 'belt', 0, 0, 0.518, 1.239, 5.025, 0.849, 0.038)
    b('Cap', 'rim', 0, 0, 0.959, 1.201, 5.04, 0.105, 0.023)
    pitch = 0.935
    for i in range(-2, 3):
        y = i * pitch
        b('Crown', 'hatch', 0, y, 1.011, 1.153, pitch - 0.014, 0.082, 0.02)
        for side in (-1, 1):
            jump_seat(parent, side, y)
    for i in (-1.5, -0.5, 0.5, 1.5):
        y = i * pitch
        for side in (-1, 1):
            b('Lamp body', 'iron', side * 0.653, y, 0.566, 0.209, 0.249, 0.838, 0.026)
            for j in (-1, 0, 1):
                b('Flute', 'lens', side * 0.76, y + 0.065 * j, 0.582, 0.033, 0.053, 0.713, 0.012)
            b('Strap', 'alloy', side * 0.765, y, 0.42, 0.047, 0.227, 0.028, 0.006)
    for side in (-1, 1):
        cap = Section(parent, 'Rounded end', (0, side * 3.081, 0), 90)
        for name, slot, w, h, z, top in (
            ('Foot', 'iron', 2.033, 1.519, 0.002, 0.101),
            ('Apron', 'oxide', 1.986, 1.505, 0.095, 0.381),
            ('Band', 'rim', 2.016, 1.511, 0.372, 0.425),
            ('Lens', 'slat', 1.927, 1.46, 0.419, 0.903),
            ('Hood', 'wine', 1.96, 1.498, 0.896, 1.005),
            ('Cover', 'locker', 1.878, 1.47, 0.998, 1.051),
        ):
            cap.profile(name, slot, outline(w, h, 0.439), z, top, 0.014)
        for i in range(1, 4):
            z = 0.42 + i * 0.12
            cap.profile('Guard', 'rim', outline(1.94, 1.471, 0.439), z, z + 0.017, 0.004)
    b('Feed spine', 'frame', 0, 0, 1.094, 0.423, 5.245, 0.122, 0.026)
    b('Bus cover', 'ruby', 0, 0, 1.173, 0.352, 5.182, 0.082, 0.019)
    for y in (-2.25, 2.25):
        b('Footing', 'alloy', 0, y, 1.227, 0.277, 0.276, 0.064, 0.009)
    for y in (-2.25, 2.25):
        b('Drop', 'belt', 0, y, 2.373, 0.125, 0.139, 2.303, 0.018)
        b('Sleeve', 'rim', 0, y, 1.597, 0.161, 0.189, 0.489, 0.024)
        b('Conductor', 'alloy', -0.077, y, 2.473, 0.039, 0.058, 2.054, 0.007)
        for z in (1.311, 1.926, 3.029):
            b('Socket', 'iron', 0, y, z, 0.228, 0.233, 0.137, 0.017)
    b('Gantry', 'oxide', 0, 0, 3.312, 0.564, 5.118, 0.198, 0.028)
    for y, d in [(-1.433, 1.115), (-0.404, 0.851), (1.608, 0.702)]:
        b('Inset', 'belt', 0, y, 3.173, 0.481, d, 0.175, 0.017)
        b('Work light', 'slat', 0, y, 3.062, 0.266, d - 0.081, 0.067, 0.009)


def pod_liner(parent):
    """Offset the central raceway to leave room for the inclined pod struts."""
    b = Section(parent, 'Rescue gallery').box
    length = 4.316
    b('Vault', 'seal', 0.5, 0, 3.21, 6.4, length, 0.267)
    b('Abutment', 'iron', -2.403, 0, 3.01, 0.347, length, 0.307)
    b('Canopy', 'belt', 2.327, 0, 3.043, 2.854, length, 0.16)
    for x in (-1.939, 0.455):
        b('Recess', 'seal', x, 0, 3.073, 0.653, length, 0.141)
        for side in (-1, 1):
            b('Reveal', 'alloy', x + side * 0.298, 0, 2.986, 0.082, length, 0.235)
            b('Heat sink', 'iron', x + side * 0.209, 0, 3.016, 0.106, length, 0.152)
        for i in range(4):
            y = length / 4 * (i - 1.5)
            b('Diffuser', 'slat', x, y, 2.992, 0.295, length / 4 - 0.049, 0.065, 0.01)
            b('Cage', 'rim', x, y - 0.469, 2.941, 0.363, 0.046, 0.069, 0.006)
    b('Mount', 'iron', -0.742, 0, 3.026, 1.771, length, 0.149)
    b('Pressure rib', 'frame', -0.742, -2.061, 2.912, 3.747, 0.191, 0.169, 0.026)
    for i in range(2):
        y = length / 2 * (i - 0.5) + 0.093
        b('Spine', 'ruby', -0.742, y, 2.967, 1.729, 1.931, 0.123, 0.021)
        b('Access', 'oxide', -0.742, y, 2.908, 1.571, 1.728, 0.041, 0.013)
        for x in (-1.406, -0.078):
            for dy in (-0.716, 0.716):
                b('Strike', 'kick', x, y + dy, 2.882, 0.162, 0.053, 0.03)
        for x, width in [(1.402, 1.001), (2.509, 1.16), (3.402, 0.557)]:
            b('Underside', 'locker', x, y, 2.986, width, 2.106, 0.165, 0.016)
        b('Plenum', 'seal', 1.894, y, 2.905, 0.68, 1.833, 0.08, 0.017)
        for j in range(16):
            b('Return', 'grate', 1.894, y + 0.106 * (j - 7.5), 2.855, 0.619, 0.057, 0.067, 0.009)
    b('Trunk', 'iron', -0.038, 0, -0.083, 2.663, length, 0.077)
    b('Foundation', 'seal', -1.284, 0, -0.091, 3.18, length, 0.109)
    for i in range(2):
        y = length / 2 * (i - 0.5)
        for x, width, slot in [
            (-2.361, 0.426, 'grate'),
            (-1.615, 0.977, 'border'),
            (-0.536, 1.154, 'walk'),
            (0.62, 1.129, 'walk'),
        ]:
            b('Tile', slot, x, y, -0.041, width, length / 2 - 0.015, 0.082, 0.007)
            for sign in (-1, 1):
                dx = x + sign * (width / 2 - 0.084)
                for dy in (-0.933, 0.933):
                    b('Dog', 'iron', dx, y + dy, -0.005, 0.067, 0.058, 0.015, 0.003)
        for j in range(20):
            b('Tread', 'alloy', -2.325, y + (j - 9.5) * 0.105, -0.014, 0.338, 0.047, 0.032, 0.003)
        for j in range(7):
            b('Wear strip', 'grate', -1.689, y + (j - 3) * 0.137, -0.016, 0.562, 0.059, 0.037, 0.004)
    b('Pod sill', 'iron', 1.24, 0, -0.042, 0.106, length, 0.079)
    b('Sightline', 'rim', 1.239, 0, -0.012, 0.038, length, 0.028, 0.003)
    b('Apron', 'border', 1.461, 0, -0.046, 0.336, length, 0.09, 0.003)
    b('Breakover', 'alloy', 1.606, 0, -0.01, 0.046, length, 0.022, 0.003)


def pod_ramp(parent):
    """Drop from the lip at 1.63 to the stock sliding door at 4.55."""
    b = Section(parent, 'Ramp').box
    b('Bed', 'seal', 1.46, 0, -0.074, 2.934, 3.466, 0.114, 0.004)
    for sign in (-1, 1):
        b('Skirt', 'border', 1.46, sign * 1.28, -0.034, 2.927, 0.904, 0.065)
        b('Slide', 'iron', 1.46, sign * 0.848, -0.012, 2.923, 0.101, 0.032, 0.004)
        b('Trim', 'rim', 1.46, sign * 0.812, -0.003, 2.916, 0.017, 0.022, 0.002)
        for j in range(3):
            x = 0.49 + j * 0.976
            b('Board', 'walk', x, sign * 0.403, -0.029, 0.963, 0.781, 0.058)
            for i in range(4):
                b(
                    'Grip',
                    'grate',
                    x + 0.201 * (i - 1.5),
                    sign * 0.427,
                    -0.007,
                    0.082,
                    0.568,
                    0.023,
                    0.004,
                )
        for i in range(5):
            b('Guide', 'lamp', 0.196 + i * 0.344, sign * 0.906, -0.007, 0.118, 0.035, 0.021, 0.004)


def pod_end(parent):
    b = Section(parent, 'Terminal landing').box
    b('Landing', 'border', 1.455, 0, -0.043, 2.91, 2.924, 0.082)
    for side in (-1, 1):
        b('Return', 'iron', 1.455 + side * 1.415, 0, -0.265, 0.08, 2.924, 0.39)
    for j in range(3):
        b('Insert', 'kick', 1.455, (j - 1) * 0.587, -0.007, 2.841, 0.566, 0.014, 0.004)


ASSEMBLIES = [
    ('FreightTable', freight_table),
    ('LoadPort', lambda p: load_station(p, outboard=False)),
    ('LoadStarboard', lambda p: load_station(p, outboard=True)),
    ('CrewBank', crew_bank),
    ('WatchGlass', lambda p: bank(p, glazing=True, rail=True)),
    ('FreightBank', lambda p: bank(p, rail=True)),
    ('PodLiner', pod_liner),
    ('PodPort', lambda p: pocket(p, centre_rib=True)),
    ('PodStationAft', lambda p: pocket(p, centre_rib=True, feed_bay=0)),
    ('PodStationFore', lambda p: pocket(p, centre_rib=True, feed_bay=3)),
    ('PodFeeder', feeder),
    ('PodForeReturn', lambda p: end_liner(p, forward=True)),
    ('TerminalBase', terminal_base),
    ('TerminalEnd', lambda p: endwall(p, terminal=True)),
    ('PodRamp', pod_ramp),
    ('PodCoupling', socket),
    ('PodDocked', lambda p: socket(p, docked=True)),
    ('PodWeb', divider),
    ('PodAftReturn', lambda p: end_liner(p, forward=False)),
    ('PodBack', backstop),
    ('PodButtress', end_web),
    ('PodDesk', dispatch),
    ('PodRelease', lambda p: dispatch(p, occupied=True)),
    ('PodEnd', pod_end),
    ('PodSeal', lambda p: pressure_seal(p, short_stops=True)),
]


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1 :]
    dest = Path(args[0]).resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if len(args) == 1:
        library(dest / 'Escape.blend', ASSEMBLIES + [('EscapeTerminal', terminal)])
    elif args[1:] != ['--export-only']:
        raise ValueError('Supply a new directory or --export-only with an open library')
    for name, _ in ASSEMBLIES:
        export(dest / (name + '.npz'), name, panel_spacing=0.125)
    for group in bpy.data.collections['EscapeTerminal'].children:
        export(dest / (group.name + '.npz'), group.name)
