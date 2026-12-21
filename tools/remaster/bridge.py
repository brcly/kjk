"""Command bridge. Keep live signals, glazing, door rigs and the two exterior returns."""

import argparse
from math import atan, cos, degrees, radians, sin
from pathlib import Path

from bridge_aperture import BANK, BOW, WING, desk_lamps, watch_faces
from bridge_roof import CHART_X, LAMPS, SPARS
from room_job import Job
from runs import shutter_slot

AXIS = 0.2436
DECK_ORIGIN = (34.128502, 146.727005)
# object174 contains just the two wing reveals. The forward trim also
# owns ceiling faces and parents the glass, so use its existing rebate.
# Only the flat deck and insert groups are exclusive to the floor. The
# grilles, station walls and instruments share nodes with other fittings.
CUT = ['object174', 'object158', 'mesh43', 'object152']
# Only the eight upper shafts. The lower sockets share the divider mesh.
CUT += ['object84']
# The four chart trays and two tapered pilot lamps have their own meshes.
CUT += ['object397', 'object398']
# Dedicated forward webs and the two pairs of curved duct casings.
# The overhead instruments remain attached to shared moving surfaces.
CUT += ['object101', 'object155', 'object156']
# Standalone service bays, middle roof ribs and chart lamp barrels.
# The live chart beam, glazed faces and the common ceiling stay in place.
CUT += ['object176', 'cylinder03', 'cylinder07', 'object170', 'object169']
# The seat skins of object11 share the roof and door jamb. The separate
# indicators on object100 must stay registered to the edge of every pan.
CUT += ['object60', 'object95', 'object98', 'object515', 'object401',
        'object60mgd', 'object98mgd', 'object515mgd', 'object401mgd']


def station_seat(job, name, x, y, yaw, *, helm=False):
    """Reserve room for a seated operator, including space under the worktop."""
    chair = 'WatchChair'
    if helm:
        chair = 'WellChairFore' if yaw == 0 else 'WellChair'
    job.put(chair, x, y, yaw, z=-.979 if helm else 0)
    floor = -0.98 if helm else 0
    cushion = floor + (0.387 if helm else 0.49)
    # In seat space +Y faces the controls. Keep the legs separate so
    # projecting the angled seats to XY clears the sloped status strip.
    c, s = cos(radians(yaw)), sin(radians(yaw))
    # Narrow optical strip on object100, just below the seat cushion.
    u, v = x-.354*s, y+.354*c
    dx, dy = .085*abs(c)+.007*abs(s), .007*abs(c)+.085*abs(s)
    job.clearance[f'{name}_strip'] = [
        [u-dx, v-dy, cushion-.054], [u+dx, v+dy, cushion-.022],
    ]
    for part, reach, width, depth, bottom, top in (
        ('boots', 0.546, 0.16, 0.096, floor + 0.049, floor + 0.154),
        ('shins', 0.49, 0.065, 0.055, floor + 0.15, cushion + 0.04),
        ('knees', 0.353, 0.17, 0.156, cushion + 0.034, cushion + 0.128),
        ('head', 0.092, 0.14, 0.114, cushion + 0.565, cushion + 0.899),
    ):
        dx = width * abs(c) + depth * abs(s)
        dy = depth * abs(c) + width * abs(s)
        for side in (-1, 1) if part == 'shins' else (0,):
            u = x - reach * s + side * 0.103 * c
            v = y + reach * c + side * 0.103 * s
            key = f'{name}_{part}_{side}' if side else f'{name}_{part}'
            job.clearance[key] = [[u - dx, v - dy, bottom], [u + dx, v + dy, top]]


def cover_plates():
    # Stand clear of the rotating overlays on the crest screens. The
    # overlap under the pressure strip keeps the glass edge out of sight.
    for side in (-1, 1):
        for _, (x, y, z, yaw, tilt, w, h) in watch_faces(side):
            a, b = radians(yaw), radians(tilt)
            d = .008
            yield [x+d*sin(a)*sin(b), y-d*cos(a)*sin(b), z+d*cos(b),
                   yaw, tilt, w-.004, h-.004]


def window_return(x, y, yaw, span, *, planet_offset=None):
    """Bake the bright lip of the retained glass and the broad light on the port bow."""
    # Stay inside the straight part of the opening. Place the samples in
    # the clear sleeve so the real sill, desk and jambs shadow the return.
    a = radians(yaw)
    x -= .19*sin(a)
    y += .19*cos(a)
    for z in (1.045, 2.87):
        yield [x, y, z, yaw, 90, span-1.72, .075, 1.16, .17]
    if planet_offset is not None:
        # A diffuse average across the part of the pane facing the bright
        # limb. Keep the live exterior, its parallax and the glass untouched.
        yield [x+planet_offset*cos(a), y+planet_offset*sin(a), 1.95,
               yaw, 90, 2.8, 1.64, .205, .068]


def instrument_lights():
    """Lit areas inside the retained glass, in room metres. Exclude the bezels."""
    # object100 and its animated overlays. One average return per tube.
    for x, y, width in ((-.604, -6.65, .84), (-.604, -3.151, .63),
                        (.383, -4.24, .63), (.385, -.843, .65)):
        yield [x, y, .993, -90 if x < 0 else 90, 37.6, width, .43, .012, .24]
    for x, y, yaw in ((3.562, .517, 0), (1.55, 1.544, 180)):
        yield [x, y, .984, yaw, 38.1, .41, .41, .012, .24]
    # Integrate each triple lens as one area just above the three crowns.
    for bank in ('WatchGallery', 'WatchWings', 'WatchFlight'):
        for (x, y, z, yaw, slope), pitch, length in desk_lamps(bank):
            a, b = radians(yaw), radians(slope)
            # Retain the softer output of the longer chart lamps.
            width, run, power = ((.36, .76, .58) if bank == 'WatchGallery'
                                 else (3*pitch-.035, length-.055, .73))
            yield [x+.015*sin(a)*sin(b), y-.015*cos(a)*sin(b), z+.015*cos(b),
                   yaw, slope, width, run, power, .04]

    for side in (-1, 1):
        # Only the traces on the two large transparent charts emit.
        # Integrate their sparse lines as a low-power area facing the aisle.
        yield [AXIS+side*7.234, -6.135, 1.85, -90*side, 90, 5.48, 3.21, .021, .058]
        # The angled wings carry a mix of tube screens and three-bar task lamps.
        for dx, y in ((6.18, 1.902), (5.664, 4.394)):
            yield [AXIS+side*dx, y, 1.055, -side*78.31, 68.1, .4, .21, .015, .58]
        for i, (dx, y) in enumerate(((4.062, 9.879), (3.705, 11.56), (3.349, 13.24))):
            yield [AXIS+side*dx, y, 1.141-i*.001, -side*78.28, 71.2, .54, .32, .014, .54]
        yield [AXIS+side*.837, 17.036, 1.161, 0, 90, .64, .35, .014, .83]
        # Emitting centres of the two shallow lenses at mid-length.
        for dx, z in ((1.65, .850), (1.779, .859)):
            yield [AXIS+side*dx, 16.574, z, 0, 16, .108, .53, .68, .04]

        # Opposing rows sit at different depths. Keep the return below the lip.
        for y in (11.614, 12.315):
            yield [AXIS+side*.53, y, -.354, -90*side, 90, .45, .17, .01, .42]
        for dx, y in ((.906, 9.851), (.918, 10.658)):
            yield [AXIS+side*dx, y, -.791, -90*side, 90, .67, .17, .01, .48]
        yield [AXIS+side*.266, 12.61, -.354, 0, 90, .35, .16, .01, .42]
    yield [AXIS, 9.572, .248, 0, 53, .62, .39, .01, .31]


def author(survey, path):
    job = Job(
        survey,
        'end_m01aa',
        'm01aa_07a',
        'h7',
        CUT,
        [-10.62, -11.22, -1.32],
        [10.97, 18.36, 4.55],
        [[0.244, 5.2, 1.58], [-7.72, -11.22, -0.04], [8.208, 17.76, 3.42]],
        [0.77, 0.89],
        light_profile='watch',
    )
    # Catch pockets in BridgeDeck are cut to the world-space die.
    if any(abs(a-b) > .0001 for a, b in zip(job.config['origin'], DECK_ORIGIN)):
        raise ValueError('Bridge deck no longer registered to the sheet pressing')
    # Keep the projection lobby in shadow. Fade back to the wheelhouse
    # exposure before the control well, preserving the displays themselves.
    job.config['light_falloff'] = [0, 7.5, 0, -4.0, .305]
    job.config['light_panels'] = list(instrument_lights())
    job.config['instrument_glass'] = list(cover_plates())
    # Faint scattering in front of the chart lamps and the paired arch
    # recesses. Keep the axis to the bow and both hatch routes clear.
    job.config['air_pockets'] = [
        [CHART_X, -3.0, 2.28, 1.50, 4.25, .98, .56],
        *[[AXIS+side*4.15, 7.346, 1.83, 1.75, 2.30, 1.38, .84] for side in (-1, 1)],
        *[[AXIS+side*5.64, -1.044, 1.83, 1.30, 1.90, 1.34, .52] for side in (-1, 1)],
        # Slight scattering over the instrument banks, strongest on the
        # planet side. Keep the chart traces and command well clear.
        *[[AXIS+side*3.49, 11.66, 1.89, 2.18, 4.38, 1.36,
           .72 if side < 0 else .34] for side in (-1, 1)],
    ]
    # Reflected light from the jambs, chart displays and forward stations.
    # Local metres, falloff radius and RGB levels for moving models.
    job.config['bounce'] = [
        [-4.945, -9.32, 1.61, 3.65, 0.85, 0.88, 0.91],
        [5.429, -9.32, 1.61, 3.65, 0.85, 0.88, 0.91],
        [0.244, 12.38, 1.54, 4.92, 0.443, 0.407, 0.342],
        [0.244, 16.75, 2.33, 4.72, 0.341, 0.434, 0.509],
    ]
    for sign in (-1, 1):
        job.config['bounce'].extend(
            [
                [0.244 + sign * 4.68, -5.61, 2.43, 5.17, 0.342, 0.294, 0.229],
                [0.244 + sign * 5.33, 3.19, 1.97, 5.19, 0.426, 0.462, 0.498],
                [0.244 + sign * 1.54, 7.18, 2.18, 4.76, 0.458, 0.416, 0.354],
                [0.244 + sign * 3.57, 11.44, 1.65, 4.32, 0.446, 0.51, 0.57],
            ]
        )
    # The paired lamps spill onto the inside face of the pale arch.
    job.config['light_pockets'] = [
        [AXIS + side * 4.7, 7.346, 1.831, 1.66, 1.4, 3.2, 2.16, .55]
        for side in (-1, 1)
    ]
    # The second pair is inside the chart gallery's darker exposure.
    # Carry its cool edge down the uprights and onto the aft grille.
    job.config['light_pockets'] += [
        [AXIS + side*6.17, -1.044, 1.83, 1.72, 1.47, 3.35, 2.63, .54]
        for side in (-1, 1)
    ]
    # Keep the cool return from the glazing on the overhead metal.
    job.config['light_pockets'] += [
        # The burgundy crossmember sits below the high ceiling wash.
        # Return the two arch lamps along its underside, easing out before
        # the silver shoulders and the rows of dark window conduits.
        [AXIS, 7.346, 3.66, 5.65, 1.15, .54, 3.52, .08],
        [AXIS, 12.95, 3.88, 6.1, 8.6, .81, 2.34, .40],
        [AXIS, 3.83, 3.94, 7.5, 7.6, 1.02, 2.56, .55],
        [CHART_X, -4.21, 3.6, 4.1, 4.3, .95, 1.15, .29],
        # Grazing spill under the arch toes and the chart lamp rail.
        *[[AXIS+side*2.14, 7.28, .14, 2.5, 1.78, .78, 1.47, .28] for side in (-1, 1)],
        [CHART_X, -.87, .09, 3.55, 1.78, .72, 2.12, .13],
        # Low cool spill across the grilles and between the dark treads.
        # Keep the amber light under the coaming local to the instruments.
        [AXIS, 6.98, 0, 23, 23, .72, .70, .33],
        [AXIS, 14.5, 0, 9, 8, .65, .90, .29],
        # Confine reflected light from the amber signal banks to the
        # selectors and the short desk below the aft cluster.
        [AXIS, 9.57, -.31, 1.92, 1.67, .71, 3.5, .12],
        [AXIS, 12.44, -.39, 1.88, 1.78, .93, 2.64, .04],
    ]
    # Return from the white bars and amber tubes at the sloped ivory panels. Limit its vertical reach
    # so the watch banks stay distinct from the warm amber screens.
    job.config['light_pockets'] += [
        [-.11, -4.05, .84, 3.6, 6.8, .81, 4, .24],
        # Downlight under each bank of three chart optics, reaching the
        # pale backs and shoe plates without flattening the dark aisle.
        *[[CHART_X, y, 1.28, 2.97, 2.48, 1.95, 2.38, .05] for y in (LAMPS[1], LAMPS[4])],
        # Reflected chart light across the burgundy inspection doors.
        # Keep this below the overhang and off the projection wall.
        [-.11, -3.62, .407, 1.88, 5.67, .37, 3.52, .13],
        [1.71, .74, .41, 3.37, 1.8, .38, 3.18, .18],
        [2.51, 1.03, .935, 3.33, 1.64, .65, .66, .33],
        [AXIS, 16.56, .8, 4, 2.65, .69, 4, .21],
    ]
    for side in (-1, 1):
        job.config['light_pockets'] += [
            # Limit the chart spill across the cases and treads.
            [AXIS+side*6.73, -6.13, 3.68, 4.15, 7.28, .86, .66, .16],
            # Keep the yellow chart traces legible above the dark mat run.
            [AXIS+side*6.42, -6.14, .02, 3.15, 6.43, .64, .70, .14],
            [AXIS+side*5.52, 3.25, .81, 3.3, 6.91, .92, 4, .36],
            [AXIS+side*3.18, 11.58, .82, 2.65, 5.81, .76, 4, .34],
            # Carry the window return across the shoulder of each station.
            [AXIS+side*4.56, 3.26, 1.25, 2.12, 3.73, 1.63, 2.1, .42],
            [AXIS+side*2.64, 11.77, 1.15, 1.79, 3.75, 1.46, 2.45, .28],
            [AXIS+side*.837, 15.95, 1.12, 1.4, 1.7, 1.42, 3.12, .045],
        ]
    job.reflections.update(
        rim=[4.7, 0.038], alloy=[4.25, 0.048], hull=[3.6, 0.105],
        liftplate=[4.05, .091], pane=[.39, .014],
        bone=[3.43, .068], iron=[4.04, .055],
    )
    # Keep the low transverse sills and bars under a boot sole,
    # including the two different returns at the chart cabinet.
    for hand in (-1, 1):
        a, b = sorted((AXIS+hand*1.15, AXIS+hand*3.48))
        job.clearance[f'gallery_grille_{hand}'] = [[a, -1.645, .011], [b, -.43, .042]]
        job.clearance[f'wing_grille_{hand}'] = [[a, 6.751, .011], [b, 7.369, .042]]
    job.clearance['bow_treads'] = [[-.28, 12.64, .007], [.77, 16.12, .033]]
    job.clearance.update(
        entry=[[-6.2, -10.65, 0.05], [-3.8, -1.67, 2.45]],
        exit=[[4.19, -10.65, 0.05], [6.6, -1.67, 2.45]],
        port_partition=[[-3.77, -9.97, 0.055], [-1.17, -7.32, 2.26]],
        starboard_partition=[[0.93, -9.97, 0.055], [4.11, -7.32, 2.26]],
        # Keep the full opening through to the floor. Below the overhang
        # both shoulder pockets must stay clear of the instrument panels.
        opening=[[-0.281, 10.59, .30], [0.769, 11.48, 2.39]],
        # The original backrests reach y=10.742 and y=11.321 below this height.
        well=[[-0.281, 10.742, -0.93], [0.769, 11.321, .30]],
        # object03 turns in at z=-.245 and object168 closes the wide
        # pockets at y=11.302. Trace the undercut separately from the
        # narrow opening above and the boot space between the bulkheads.
        throat=[[-.281, 10.59, -.245], [.769, 11.302, -.125]],
        shoulder=[[.769, 10.59, -.65], [1.149, 11.302, -.245]],
        foot_space=[[-.644, 10.59, -.93], [1.132, 11.302, -.674]],
        fore_boot_space=[[-.281, 11.302, -.93], [.769, 11.48, -.674]],
        # Keep a boot clear over each tread and a hand behind the grip.
        # The upper part of the ladder stays out of the full central well.
        # The lower brackets return towards the flared edge of the seat.
        # Check the narrow gap at each shoulder as well as the middle.
        bracket_port=[[.044, 10.514, -.646], [.077, 10.518, -.622]],
        bracket_starboard=[[.41, 10.514, -.646], [.444, 10.518, -.622]],
        well_lower_step=[[.084, 10.553, -.633], [.404, 10.742, -.485]],
        well_upper_step=[[.084, 10.572, -.309], [.404, 10.742, -.157]],
        well_grip=[[.125, 10.645, .017], [.362, 10.693, .121]],
        aft_wrist=[[-.085, 9.505, -.236], [.573, 9.779, -.167]],
        fore_rail=[[-.247, 12.406, -.767], [.734, 12.58, -.535]],
        left=[[-1.442, -.09, .051], [-.89, 13.6, 2.39]],
        left_return=[[-1.56, -.38, .051], [-1.0, -.09, 2.39]],
        # The original transverse station occupies y = .13 to 1.88.
        # Its through route passes on the inboard side, then turns right.
        right=[[1.39, 1.97, 0.051], [1.93, 13.6, 2.39]],
        # The stock diagonal desk extends into this turn. Measure the
        # clear aisle beyond the outside corner, plus the overhead reach.
        chart_turn=[[.34, 1.59, .051], [.79, 2.54, 2.39]],
        chart_reach=[[.34, -.29, 1.21], [.79, 2.54, 2.39]],
        chart_crossing=[[0.6, 2.08, 0.051], [2.14, 2.55, 2.39]],
        # The centre panel of object87 spans x=.031..456 and rises from
        # y=16.276, z=.714 to y=16.872, z=.914. Protect the approach up
        # to that edge and the leg and view volumes either side of the rake.
        fore=[[-.21, 12.88, .05], [.67, 16.276, 2.39]],
        shared_legs=[[-.21, 16.276, .05], [.67, 16.72, .678]],
        shared_view=[[-.21, 16.276, .97], [.67, 16.872, 2.39]],
        bow_knees=[[-1.285, 16.724, .08], [1.77, 17.71, .514]],
        bow_sightline=[[.02, 16.88, .98], [.46, 17.69, 1.65]],
        watch=[[-1.25, 8.84, 0.05], [-0.76, 9.33, 2.13]],
        forward_crew=[[0.79, 14.45, 0.05], [1.28, 14.96, 2.13]],
        pilot_footwell=[[-2.375, 14.91, 0.034], [-2.075, 15.275, 0.218]],
        fore_camera=[[0.63, 13.25, 1.23], [0.94, 13.59, 1.83]],
    )
    # The two burgundy hand rests on object541 are now formed parts.
    # Protect their full slope above the sill and the leg space below it.
    for name, left, right in (('port', -.21, .031), ('starboard', .456, .67)):
        for i in range(8):
            y = 16.276+i*.075
            job.clearance[f'hand_rest_{name}_{i}'] = [
                [left, y, .789+i*.0215], [right, y+.075, .97],
            ]
    # A projecting step here masks the port instruments in seated views.
    job.clearance['port_recess'] = [[-.657, 10.59, -.65], [-.281, 11.302, -.245]]
    for sign in (-1, 1):
        # The twelve fixed screens of object100 span both sides and ends
        # of the control well. Protect each face from ladder and switch parts.
        for name, x0, x1, y0, y1, z0, z1 in (
            ('side_aft', 0.344, 0.532, 11.373, 11.856, -0.454, -0.254),
            ('side_fore', 0.344, 0.532, 12.073, 12.556, -0.454, -0.254),
            # Leave the 0.25 m seat half-width out of the lower sightlines.
            ('low_aft', 0.258, 0.925, 9.487, 10.215, -0.895, -0.687),
            ('low_fore', 0.258, 0.925, 10.294, 11.022, -0.895, -0.687),
            ('bow', 0.07, 0.462, 12.477, 12.612, -0.445, -0.262),
            ('stern', 0.212, 0.495, 9.056, 9.323, -0.779, -0.626),
        ):
            a, b = sorted((0.244 + sign * x0, 0.244 + sign * x1))
            job.clearance[f'well_{name}_{sign}'] = [[a, y0, z0], [b, y1, z1]]
        # Stay above the gallery headroom and leave the stepped gaps
        # between the chart-side housings open to the original pipework.
        for i, (x0, x1, y0, y1, top) in enumerate((
            (1.66, 6.76, -9.94, -1.78, 3.56),
            (5.48, 6.63, -6.54, -6.11, 3.79),
            (5.48, 6.63, -3.98, -3.84, 3.79),
        )):
            a, b = sorted((AXIS + sign*x0, AXIS + sign*x1))
            job.clearance[f'gallery_cases_{sign}_{i}'] = [[a, y0, 3.46], [b, y1, top]]
        emitter = AXIS + sign * 7.234
        job.clearance[f'chart_glass_{sign}'] = [
            [emitter-.068, -8.92, .18], [emitter+.068, -3.35, 3.53],
        ]
        for edge in (-1, 1):
            a, b = sorted((edge*.149, edge*.45))
            job.clearance[f'chart_deck_{sign}_{edge}'] = [
                [emitter+a, -10.02, .021], [emitter+b, -3.01, .48],
            ]
    # Keep the clear area above each chart lamp free of controls and poles.
    # Step along the slope so the volumes stay close to the lens throughout.
    for i, (pose, pitch, length) in enumerate(desk_lamps('WatchGallery')):
        x, y, z, yaw, slope = pose
        sign = 1 if yaw < 0 else -1
        run = .47*length*cos(radians(slope))
        rise = .47*length*sin(radians(slope))
        for step in range(8):
            t = step/4 - 1
            a, b = sorted((x+sign*t*run, x+sign*(t+.25)*run))
            top = z+(t+.25)*rise+.021
            job.clearance[f'chart_tray_{i}_{step}'] = [
                [a, y-1.4*pitch, top], [b, y+1.4*pitch, top+.085],
            ]
    # Keep the original seat telemetry registered. Each seat, key tray and
    # repeater share one centreline, with consoles on opposite faces.
    for seat, desk, yaw, positions in (
        (-1.296, -0.578, -90, (-4.518, -2.132)),
        (1.08, 0.358, 90, (-5.561, -3.174)),
    ):
        for y, terminal in zip(positions, ('ChartCourse', 'ChartLoad'), strict=True):
            station_seat(job, f'{terminal}_{yaw}', seat, y, yaw)
            # Keep the view from the seat to the display clear of lamps and posts.
            a, b = sorted((seat, desk))
            job.clearance[f'chart_view_{yaw}_{terminal}'] = [
                [a, y - 0.29, 1.064], [b, y + 0.29, 1.345],
            ]
    for name, x, y, yaw in (
        ('pilot_port', -0.593, 15.899, 0),
        ('pilot_starboard', 1.08, 15.899, 0),
        ('wing_aft', -5.004, 0.926, 78.52),
        ('wing_centre', -4.71, 2.922, 78.52),
    ):
        station_seat(job, name, x, y, yaw)
    for name, x, y in (
        ('forward', 2.216, 13),
        ('plot', 2.552, 11.314),
        ('aft', 2.892, 9.624),
        ('wing_fore', 4.442, 5.408),
    ):
        for side in (-1, 1):
            station_seat(job, f'{name}_{side}', 0.244 + side * x, y, -78.52 * side)
    for y, yaw in ((11.902, 0), (10.162, 180)):
        station_seat(job, f'helm_{yaw}', 0.244, y, yaw, helm=True)
    # The stock door and glass rigs, charts and loose fittings stay live.
    # Retain the hatch motor assignment shared with the passage kit.
    job.fixtures.append({
        'model': 'bridge_hatch', 'template': 'end_door15',
        'anchor': [5.429, -11.109, -0.0408], 'pearl_side': -1,
    })
    for name, x in (('landing', -4.945), ('escape', 5.429)):
        job.put('BridgeJamb', x, -10.643, 90, z=1.267)
        job.clearance[name+'_slot'] = shutter_slot(x, -11.109, 1.267)
        # Return light to the fixed keeper and moving leaves separately.
        job.config['light_pockets'].append([x, -10.66, 1.36, 5.5, .77, 4.3, 3.95, .26])
        # The moving enamel samples the room probe near the sill. Catch
        # the return from both jambs at shin height as well as eye level.
        job.config['bounce'].append([x, -10.08, .60, 2.65, .87, .91, .97])
        for side in (-1, 1):
            job.config['bounce'].append([x+side*1.43, -10.19, 1.22, 3.64, .94, .97, 1.])
    job.put('CommandBow', AXIS, 17.862)
    job.config['light_panels'].extend(window_return(AXIS, 17.862, 0, BOW, planet_offset=-.46))
    job.clearance['bow_glazing'] = [[AXIS - 2.16, 17.77, 1.06], [AXIS + 2.16, 18.21, 2.85]]
    a = atan(0.207)
    for side in (-1, 1):
        # Measure distance along and normal to the inclined window plane.
        # Project short sections of the sightline to the job's world axes.
        def station(t, depth=6.693, side=side):
            return (AXIS + side * (depth * cos(a) - t * sin(a)),
                    depth * sin(a) + t * cos(a))

        for asset, centre, span in (('CommandWing', 1.856, WING),
                                    ('CommandBank', 11.7375, BANK)):
            yaw = -side * (90 - degrees(a))
            job.put(asset, *station(centre), yaw)
            job.config['light_panels'].extend(window_return(
                *station(centre), yaw, span,
                planet_offset=1.92 if side < 0 and span == BANK else None,
            ))
            for i in range(9):
                f = i / 8 - 0.5
                x, y = station(centre + f * (span - 1.94), 6.87)
                # The shoulders curve into the last section at both ends.
                low, high = (1.23, 2.68) if i in (0, 8) else (1.077, 2.836)
                job.clearance[f'{asset}_{side}_{i}'] = [
                    [x - 0.24, y - 0.36, low], [x + 0.24, y + 0.36, high],
                ]
        job.put('CommandCheek', AXIS, 7.346, 0 if side > 0 else 180)
        job.put('GalleryCheek', AXIS, -1.044, 0 if side > 0 else 180)
        # Guard both mouths up to the inset glass. The new tubes occupy
        # the last part of the former empty well, behind the rolled lip.
        for key, y, depth in (('gallery', -1.044, 6.096), ('arch', 7.346, 4.658)):
            near, far = sorted((AXIS+side*(depth-.40), AXIS+side*(depth+.004)))
            job.clearance[f'{key}_lens_{side}'] = [[near, y-.131, 1.36], [far, y+.131, 2.304]]
        # Guard the narrowest portion of both panes at the forward turn.
        # The keeper and its pressure pad leave 2.811 m either side of centre.
        x = AXIS + side * 2.735
        job.clearance[f'bow_corner_{side}'] = [
            [x-.06, 17.742, 1.87], [x+.06, 17.92, 2.075],
        ]
        # Clear the exposed cable paths behind both free-standing charts.
        x = AXIS + side * 8.1
        job.clearance[f'chart_service_{side}'] = [
            [x-.48, -8.84, .14], [x+.48, -3.36, 3.33],
        ]
    for asset in ('CommandGallery', 'CommandFrame', 'CommandWings', 'CommandCrown'):
        job.put(asset, 0, 0)
    for asset in ('CommandDeck', 'CommandTreads', 'CommandGrilles', 'CommandWell'):
        job.put(asset, 0, 0)
    for asset in ('WatchGallery', 'WatchWings', 'WatchFlight', 'WatchHelm'):
        job.put(asset, 0, 0)
    for asset in ('PlotStandards', 'PlotCabinet', 'WatchRails', 'GalleryReturns', 'BridgeLinings'):
        job.put(asset, 0, 0)
    # Central sightlines through the hooded displays, independent of
    # the station spacing along the tapered banks.
    for side in (-1, 1):
        x = AXIS + side*.837
        job.clearance[f'pilot_tube_{side}'] = [[x-.32, 16.94, .99], [x+.32, 17.04, 1.33]]
        # The status lamps are outside the nominal amber picture. A rail
        # across the bottom of the plot would pass the tube test above.
        if side < 0:
            job.clearance['pilot_orbit_amber'] = [
                [x-.283, 17.001, .964], [x-.221, 17.037, .989],
            ]
            job.clearance['pilot_orbit_blue'] = [
                [x-.024, 17.001, .964], [x+.171, 17.037, .989],
            ]
        else:
            job.clearance['pilot_crest_amber'] = [
                [x+.038, 17.001, 1.332], [x+.123, 17.037, 1.363],
            ]
            job.clearance['pilot_crest_blue'] = [
                [x-.168, 17.001, 1.332], [x-.045, 17.037, 1.363],
            ]
        for i, (offset, y) in enumerate(((6.18, 1.902), (5.664, 4.394),
                                         (4.062, 9.879), (3.705, 11.56), (3.349, 13.24))):
            x = AXIS + side*offset
            z = 1.055 if i < 2 else 1.14
            job.clearance[f'watch_tube_{side}_{i}'] = [
                [x-.04, y-.17, z-.083], [x+.04, y+.17, z+.083],
            ]
    for i, y in enumerate(LAMPS):
        job.clearance[f'chart_optic_{i}'] = [
            [CHART_X - .096, y - .096, 2.51], [CHART_X + .096, y + .096, 2.794],
        ]
    for i, (x, y, z) in enumerate(SPARS):
        job.clearance[f'mast_{i}'] = [[x - .021, y - .021, 2.5], [x + .021, y + .021, z - .12]]
    for i, x in enumerate((-.147, .624)):
        job.clearance[f'overhead_display_{i}'] = [
            [x - .264, 15.09, 3.11], [x + .264, 15.405, 3.985],
        ]
    job.write(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    author(args.survey, args.out)
