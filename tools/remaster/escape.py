"""Endar Spire escape deck. Use the command module libraries at the upper datum."""

import argparse
from pathlib import Path

from approach import curved_wall, passage
from room_job import Job
from runs import ACROSS, ALONG, LINER_PANEL, LINER_RIB, PITCH, TURN_RADIUS, Run, shutter_slot, tracks
from upper_deck import Z, passage_finish, pressure_hatch
from transfer_layout import BAYS, RIBS
from watch import fit_transfer_deck, fit_transfers_overhead


def corridors(survey, path):
    cuts = [
        'object' + name
        for name in """
        341 1355 26 334 207 205 204 202 198 197 196 195 192 190 189 188 187
        186 185 184 183 178 177 45 44 42 39 38 36 35 746 1649 1674 1655 1658
        1583 1366 1340 1281 1272 194 328 331 333 335 336 337 338 1558 180 181
        1680 04 05 06 07 343 349 344 03 10 209 339 1289
    """.split()
    ] + ['mesh14', 'mesh303']
    job = Job(
        survey,
        'end_m01ab',
        'm01ab_09a',
        'e9',
        cuts,
        [-15.12, -22.57, -0.56],
        [20.01, 22.44, 4.13],
        [[-0.1, -7.11, 1.5], [-14.89, -22.05, -0.05], [19.46, 21.84, 3.45]],
        [0.712, 0.667],
        light_profile='strip_light',
    )
    job.clearance.update(
        transfer=[[-14.48, 15.76, 0.051], [-5.55, 18.11, 2.37]],
        trunk=[[-1.37, -21.56, 0.051], [1.18, 11.52, 2.39]],
        bend_crew=[[2.115, 8.97, 0.043], [2.31, 9.49, 0.173]],
        crossing=[[1.11, -8.35, 0.05], [9.14, -5.94, 2.38]],
        landing=[[13.32, -21.52, 0.05], [15.79, -12.56, 2.38]],
    )
    passage_finish(job)
    job.config['bounce'] = [
        [-12.79, 16.97, 1.59, 3.78, 0.52, 0.54, 0.57],
        [-1.97, 15.2, 1.62, 4.8, 0.258, 0.28, 0.31],
        [-0.1, -19.94, 1.6, 3.87, 0.397, 0.383, 0.371],
        [2.85, -7.11, 1.56, 4.15, 0.375, 0.316, 0.233],
        [14.57, -19.83, 1.56, 3.84, 0.61, 0.628, 0.662],
    ]
    pressure_hatch(job, 'end_door07', [-14.75, 16.96, -0.0425], probe_lit=True)
    pressure_hatch(job, 'end_door002', [14.569, -21.902, -0.0408], probe_lit=True)
    tracks(job, -14.75, 16.96, 0.275, 0.287, yaw=0, z=Z)
    tracks(job, -0.104, -21.819, 0, 0.347, z=Z, jammed=True)
    tracks(job, 14.569, -21.902, 0.432, 0.429, z=Z)
    # Object1340 has 22 lit lozenges. None sit on the arcs themselves.
    x, y = -.10, -7.11
    job.config['deck_datum'] = [x, y]
    del job.reflections['walk']
    first = Run(job, -14.47, 16.97, 0, 8.9, z=Z)
    spur = Run(job, x+ACROSS, y, 0, 9.1-(x+ACROSS), z=Z)
    landing = Run(job, 14.57, -21.48, 90, 8.9, z=Z)
    for run, centres in ((first, (-12.136, -7.419)), (spur, (7.212,)),
                         (landing, (-19.139, -14.421))):
        passage(run, len(centres), canopy='CanopySplit')
        for reverse in (False, True):
            ribbed_wall(run, centres, reverse)

    for name, u, v in [('entry', -5.57, 16.97), ('exit', 9.1, y)]:
        start = len(job.parts)
        bend = Run.quarter(job, u, v, 0, -TURN_RADIUS, z=Z)
        bend.protect_curve(name)
        passage(bend, 2)
        curved_wall(bend)
        # Widen only the shoulder occupied by the fallen soldiers. The
        # pre-bent drain and the rolled liner must meet along the same arc.
        for part in job.parts[start:]:
            part['shoulder'] = [u, v-TURN_RADIUS, TURN_RADIUS, .425 if name == 'entry' else -.18]

    job.clearance.update(
        entry_hand=[[-1.79, 18.8, .001], [-1.73, 18.869, .096]],
        entry_boot=[[.003, 17.54, .008], [.106, 17.63, .208]],
        exit_crew=[[10.95, -10.55, .008], [11.06, -10.47, .17]],
    )

    south = Run(job, x, -21.48, 90, y-ALONG+21.48, z=Z)
    north = Run(job, x, y+ALONG, 90, 11.5-(y+ALONG), z=Z)
    passage(south, 2, canopy='CanopySplit')
    passage(north, 3, canopy='CanopyDim')
    # Shade the deck below the failed rail and the unpowered wall bays.
    # Keep the opposite rail, lozenges and pools at the hatches independent.
    job.config['light_pockets'] += [
        [1.14, h, .41, 6.7, 8.4, 4.4, .064, .04] for h in (.25, 5.8, 11.35)
    ]
    job.config['light_pockets'] += [
        [4.18, 5.9, .67, 3.9, 8.6, 3.1, .105, .03],
        [-3.93, 8.66, .56, 4.76, 6.31, 2.7, .089, .02],
        [-.08, 5.4, 3.24, 2.12, 12.4, 1.4, .098, .05],
        [-.07, 10.9, 3.2, 2.13, 5.21, 1.5, .16, .05],
        [.96, 5., .18, 2.18, 12., 2.1, .17, .02],
        [3.62, 6., .33, 3.5, 9.2, 1.74, .26, .01],
        [-3.63, 5.05, .22, 2.84, 5.62, 1.86, .25, .03],
        [-1.38, 13.18, .31, 6.7, 5.6, 2.9, .35, .02],
        [-.09, 3.3, 3.27, 2., 7.9, 1.12, .22, .03],
        [.19, -5.95, .32, 5.52, 6.48, 3.6, .45, .01],
        [12.84, -10.31, .48, 4.9, 4.5, 2.7, .46, .02],
    ]
    # Object10 loses the east ceiling strip over the whole approach.
    # The unpowered waist strips end at different frames on each wall.
    ribbed_wall(north, (.209, 4.927, 9.644), False, outage=.209)
    ribbed_wall(south, (-19.139, -14.421), False)
    west = Run(job, x, -21.48, 90, 32.98, z=Z)
    ribbed_wall(west, (-19.139, -14.421, -9.704, -4.508, .209, 4.927, 9.644),
                True, outage=4.927)

    # Mirror the duel gallery overhead. The broader walkable shoulders
    # below need a matched deck and hull to clear the sentry on the turn.
    for part in ('DuelCeiling', 'TeeHull', 'TeeDeck'):
        job.put(part, x, y, 180, z=Z)
    job.config['deck_paths'] += [[x, y-ALONG, x, y+ALONG, 0], [x, y, x+ACROSS, y, 0]]
    job.clearance['open_crossing'] = [[1.38, -8.52, .009], [1.69, -4.65, .051]]
    job.clearance['sentry'] = [[2.71, -10.52, .035], [3.34, -9.91, 1.94]]
    job.clearance['cargo_slot'] = shutter_slot(14.569, -21.902, Z)
    job.clearance['jam_slot'] = shutter_slot(-.104, -21.819, Z)
    job.clearance['relay_slot'] = [[-14.879, 14.07, Z-1.32], [-14.621, 19.85, Z+1.58]]
    # Shorter shutter returns at the module boundary and the blind end.
    for run, depth in ((first, .28), (south, .339), (landing, .422)):
        run.place('Bulkhead', 0, scale=min(1., (depth-.142)/.273))
        run.place('Pads', 0)
    job.write(path)


def ribbed_wall(run, centres, reverse, *, outage=None):
    """Fit the sheet ends to surveyed lamp axes, keeping each cast rib rigid."""
    axis = {0: 0, 90: 1}[run.yaw]
    edge = 0.
    for centre in (*centres, None):
        at = run.length if centre is None else centre-run.start[axis]
        stop = at if centre is None else at-LINER_RIB/2
        count = max(1, round((stop-edge)/(2*LINER_PANEL)))
        span = (stop-edge)/count
        for i in range(count):
            middle = edge+(i+.5)*span
            failed = outage is not None and run.start[axis]+middle > outage
            run.place('Out' if failed else 'Half', middle, reverse,
                      span/(2*LINER_PANEL), family='Liner')
        if centre is not None:
            run.place('Frame', at, reverse, family='Liner')
            # The bezel reaches 4.511 m from the axis. Keep the glass
            # visible from the lane on both sides of every rib.
            x, y, z, _ = run.at(at)
            reach = 4.51 if reverse else -4.51
            if axis == 0:
                low, high = [x-.11, min(y, y+reach)], [x+.11, max(y, y+reach)]
            else:
                low, high = [min(x, x-reach), y-.11], [max(x, x-reach), y+.11]
            run.job.clearance[f'lens_{len(run.job.parts)}'] = [low+[z-.12], high+[z+.73]]
            edge = at+LINER_RIB/2


# The ship shares its transverse frames between adjacent crew spaces.
def stores(survey, path):
    # object1729 shares the static crate ends and the old table pedestal.
    cuts = [
        'object' + name
        for name in """
        1749 1744 1741 1740 1734 1733 1726 302 1643 1642 1641 1639 1638
        1629 1597 1596 1595 1594 1591 1589 1588 1602 203 295 1593 1592
        342 1625 1627 1603 71 1729 297 300
    """.split()
    ] + ['plane03', 'mesh120', 'mesh116', 'mesh115', 'mesh110', 'mesh113']
    job = Job(
        survey,
        'end_m01ab',
        'm01ab_10a',
        'ea',
        cuts,
        [-6.52, -7.94, -0.54],
        [6.86, 8.23, 4.12],
        [[0.137, -.702, 1.68], [-5.73, -7.564, 0], [5.99, 7.736, 3.61]],
        [0.664, 0.61],
        light_profile='cool_shadow',
    )
    # Register the shared transfer furniture to the original 10a deck.
    # Object1629 is the 04a pressing translated up and slightly forward.
    offset = dx, dy, dz = (.082, .178, 1.275)
    x = .055 + dx
    fit_transfer_deck(job, x, offset=offset)
    # Keep the doorways and working surfaces in shadow between the light wells.
    job.config['light_pockets'] += [
        [x+side*4.63, y+dy, 1.47, 3.1, 2.26, 3.0, .53, .03]
        for y in RIBS for side in (-1, 1)
    ] + [
        [4.87, -6.28, .76, 3.53, 3.6, 2.48, .22, .01],
        [x, -.70, .79, 2.65, 6.73, 1.51, .48, .04],
        [x, -.73, 1.25, 12., 19., 8., .72, .01],
    ]
    fit_transfers_overhead(job, offset=offset)
    for i, y in enumerate(BAYS):
        y += dy
        job.put('TransferCove' if i else 'TransferAftCove', x, y, z=dz)
        job.put('TransferSwitches' if i else 'TransferLiner', x, y, 180, z=dz)
        job.put('StoresWindows' if i else 'StoresTerminal', x, y, z=dz)
        # Object1849 stays live. Check each pane separately, including
        # the view past the two outermost returns at an oblique angle.
        for j, cy in enumerate((y-.858, y+.858)):
            job.clearance[f'glass_{i}_{j}'] = [
                [4.33, cy-.674, 1.919], [6.47, cy+.674, 2.819],
            ]
        for side in (-1, 1):
            a, b = sorted((x+side*4.22, x+side*6.015))
            job.clearance[f'rail_{i}_{side}'] = [
                [a, max(-7.01, y-1.62), 1.417], [b, y+1.62, 1.728],
            ]
            if i:
                # Reach the bank from the side of the fixed cases.
                # The narrow tread behind the load stays open along its full length.
                job.clearance[f'tread_{i}_{side}'] = [
                    [a if side > 0 else x-5.19, y-1.57, .23],
                    [x+5.19 if side > 0 else b, y+1.57, 2.14],
                ]
        for side in (-1, 1):
            a, b = sorted((x+side*.20, x+side*1.93))
            job.clearance[f'overhead_{i}_{side}'] = [
                [a, max(-6.99, y-1.65), 2.8], [b, y+1.65, 3.27],
            ]
    for i, y in enumerate(RIBS):
        y += dy
        job.put('StoresEndRib' if i == 2 else 'TransferRib', x, y, z=dz)
        for side in (-1, 1):
            a, b = sorted((x+side*4.69, x+side*5.068))
            job.clearance[f'lamp_{i}_{side}'] = [[a, y-.13, 1.09], [b, y+.13, 2.038]]

    job.put('TerminalEnd', x, -7.564, z=dz)
    job.put('StoresEntry', x, 7.736, 180, z=dz)
    job.put('TerminalBase', 4.81003, -6.64446, -101.25)
    job.put('PassageTransferSeal', -1.222, 7.623, -90, z=Z)
    job.put('PassageTransferSeal', 1.495, -7.451, 90, z=Z)
    job.put('StoresTable', x, -.702, z=dz)
    job.clearance.update(
        incoming=shutter_slot(-1.222, 8.1606, Z),
        outgoing=shutter_slot(1.495, -7.9894, Z),
        port=[[-2.87, -6.48, .051], [-1.11, 7.44, 2.42]],
        starboard=[[1.35, -7.46, .051], [2.71, 6.06, 2.42]],
        fore=[[-2.74, 3.81, .051], [2.72, 5.82, 2.42]],
        aft=[[-2.72, -6.52, .051], [2.74, -5.17, 2.42]],
        drums=[[-.92, -.821, .07], [1.19, -.583, 3.05]],
        west_leaf=[[-.89, -5.09, 1.088], [.024, 3.69, 2.91]],
        east_leaf=[[.25, -5.09, 1.088], [1.17, 3.69, 2.91]],
        terminal=[[3.21, -5.65, .21], [4.41, -4.42, 2.04]],
        terminal_face=[[3.61, -7.09, .89], [5.21, -5.82, 1.73]],
        locker=[[-3.925, -.831, .01], [-3.24, .402, .932]],
        handling=[[-3.047, -2.32, .056], [-1.574, .94, 2.05]],
        crates=[[1.72, 2.76, .056], [3.298, 4.21, 2.05]],
        fallen=[[2.8, .923, .011], [4.115, 2.758, .303]],
        port_access=[[-4.92, 2.99, .205], [-2.55, 4.17, 2.12]],
        starboard_access=[[2.91, -.95, .205], [4.99, .31, 2.12]],
    )
    # The pads stand 5 mm proud of the deck. Keep the seven cases on
    # their surveyed centres, leaving the eighth space for the working locker.
    for y in (-2.152, -1.647, -1.112, .652):
        job.put('VentCase', -3.543, y, -90, z=.006)
    for y in (2.981, 3.487, 4.021):
        job.put('VentCase', 3.803, y, 90, z=.006)
    job.fixtures.extend([
        dict(model='plc_footlker', template='footlker003', anchor=[-3.58906, -.21331, 0]),
        dict(model='plc_comppnl', template='end_comp02', anchor=[4.81003, -6.64446, .18508]),
    ])
    job.write(path)


def maintenance(survey, path):
    cuts = [
        'object' + name
        for name in """
        354 1775 360 1764 1819 1777 1824 1820 309 1808 1806 1793 1792 1770
        1766 299 352 353 355 357 359 361 365 367 368 369 1803 1765 311
    """.split()
    ] + ['mesh123', 'y', 'object362', 'object293']
    job = Job(
        survey,
        'end_m01ab',
        'm01ab_11a',
        'eb',
        cuts,
        [-6.54, -9.16, -0.56],
        [6.97, 8.15, 4.22],
        [[0.18, -0.38, 1.71], [-5.58, -8.16, 0], [5.94, 6.93, 3.56]],
        [0.642, 0.592],
        light_profile='cool_shadow',
    )
    # The 10a and 11a shells share their tooling. Object1760 places only
    # the pair nearest the pods at full depth, 850 mm beyond the others.
    offset = dx, dy, dz = (.1215, -.518, 1.275)
    axis = .055 + dx
    fit_transfer_deck(job, axis, offset=offset)
    fit_transfers_overhead(job, offset=offset)
    for i, row in enumerate(BAYS):
        y = row + dy
        job.put('PowerCove' if i else 'TransferAftCove', axis, y, z=dz)
        job.put('PowerLiner' if i else 'PowerDeep', axis, y, 180, z=dz)
        job.put('PowerGlass' if i else 'PowerEndGlass', axis, y, z=dz)
        for j, cy in enumerate((y-.858, y+.858)):
            job.clearance[f'glass_{i}_{j}'] = [
                [4.32, cy-.674, 1.919], [5.61 if i else 6.47, cy+.674, 2.819],
            ]
        for side in (-1, 1):
            a, b = sorted((axis+side*4.24, axis+side*(5.12 if i else 5.965)))
            job.clearance[f'pipe_{i}_{side}'] = [
                [a, max(-8.005, y-1.6), 1.42], [b, y+1.6, 1.717],
            ]
            a, b = sorted((axis+side*.20, axis+side*1.93))
            job.clearance[f'overhead_{i}_{side}'] = [
                [a, max(-7.89, y-1.65), 2.80], [b, y+1.65, 3.27],
            ]
    for i, row in enumerate(RIBS):
        y = row+dy
        job.put('StoresEndRib' if i == 2 else 'TransferRib', axis, y, z=dz)
        for side in (-1, 1):
            a, b = sorted((axis+side*4.69, axis+side*5.068))
            job.clearance[f'lamp_{i}_{side}'] = [[a, y-.13, 1.09], [b, y+.13, 2.038]]
    job.put('TerminalEnd', axis, -8.26, z=dz)
    job.put('StoresEntry', axis, 7.04, 180, z=dz)
    # Keep the actual door nodes, conduit and casualty poses. The clear
    # channel beside each seat also serves the encounter in this room.
    job.clearance.update(
        incoming=shutter_slot(-1.182, 7.465, Z),
        outgoing=shutter_slot(1.535, -8.686, Z),
        port=[[-2.99, -6.37, .051], [-1.53, 5.74, 2.36]],
        starboard=[[1.92, -6.37, .051], [3.28, 5.74, 2.36]],
        fore=[[-2.64, 3.62, .051], [2.83, 5.33, 2.36]],
        aft=[[-2.68, -6.82, .051], [2.8, -4.37, 2.36]],
        conductor=[[-3.943, -4.922, .022], [-3.43, -3.55, .931]],
        access=[[-3.42, -4.79, .038], [-2.29, -3.64, 2.084]],
        port_body=[[-3.68, .012, .011], [-2.25, 1.78, .302]],
        # The straight leg disappears under the continuous rib foot as in K1.
        window_body=[[2.81, -5.045, .011], [4.31, -3.875, .302]],
        sight=[[-.72, -4.32, 1.205], [.091, 3.55, 2.803]],
    )
    for i in range(-2, 3):
        y = -.38+i*.935
        for side in (-1, 1):
            a, b = sorted((.196+side*.95, .196+side*1.80))
            job.clearance[f'occupant_{i}_{side}'] = [[a, y-.253, .5], [b, y+.253, 1.63]]
    # The bench lights do the work here. Keep the wall pipe runs dark.
    job.config['light_pockets'] = [
        [axis, -.38, 1.27, 12., 19., 8., .63, .01],
        [axis, -.38, 1., 4.3, 8.2, 2.02, .51, .02],
        *[[axis, y, .27, 9., 5.2, 3., .21, .28] for y in (-6.98, 6.07)],
        *[[axis+side*4.61, row+dy, 1.5, 3.02, 2.4, 3.2, .57, .02]
          for row in RIBS for side in (-1, 1)],
    ]
    job.config['bounce'] = [
        [.196, y, .742, 2.06, .18, .216, .233] for y in (-4.01, 3.24)
    ] + [
        [.196+side*.967, -.38+i*.935, .558, 1.12, .078, .095, .112]
        for side in (-1, 1) for i in (-1.5, -.5, .5, 1.5)
    ]
    for template, x, y, near, far in [
        ('end_door05', -1.182, 7.465, 0.433, 0.437),
        ('end_door04', 1.535, -8.686, 0.432, 0.433),
    ]:
        pressure_hatch(job, template, [x, y, -0.0408])
        tracks(job, x, y, near, far, z=Z)
    # Same opposed pressings as the stores, 113 mm ahead of the backing.
    job.put('PassageTransferSeal', -1.182, 6.927, -90, z=Z)
    job.put('PassageTransferSeal', 1.535, -8.147, 90, z=Z)
    job.put('CrewBank', 0.196, -0.38)
    job.fixtures.append(dict(model='plc_pwrcond', template='comppnl002', anchor=[-3.76296, -4.23464, 0]))
    job.write(path)


def lifeboats(survey, path):
    # Object385 is the old fixed entry wall. The power room owns the
    # moving hatch and tracks. Leave mesh08/10 and the boarding trigger live.
    cuts = 'object1848 object314 object370 object366 object372 object371 object363 object1827 mesh229 mesh203 object356 object387 object390 plane02'.split()
    cuts += 'object377 object378 object379 object381 object382 object385 object386 object392 mesh166 object02 object1829 object373 object374 object389'.split()
    cuts += 'object1832 object1847 mesh225 mesh234 mesh195 object375 object380 object384 object388 object394 object345'.split()
    cuts += ['object09'] + [f'mesh{i:02}' for i in (9, 13, *range(15, 24), *range(304, 316))]
    job = Job(
        survey,
        'end_m01ab',
        'm01ab_12a',
        'ec',
        cuts,
        [-5.61, -8.6, -1.52],
        [8.02, 9.80, 3.74],
        [[0.2, 1, 1.54], [-4.35, -8.26, -0.39], [4.85, 8.84, 2.93]],
        [0.51, 0.56],
        light_profile='cool_shadow',
    )
    job.clearance.update(
        incoming=shutter_slot(.182, 9.362, Z),
        aisle=[[-1.47, -7.99, 0.05], [1.32, 8.94, 2.42]],
        panel_approach=[[1.14, 6.27, 0.05], [1.74, 7.76, 2.34]],
        panel_travel=[[1.74, 6.57, 0.665], [2.78, 6.91, 1.75]],
        nav=[[-2.52, 4.56, 0.05], [-1.27, 6.43, 2.34]],
    )
    job.put('PodSeal', 0.182, 8.938, -90, z=Z)
    job.fixtures.append(dict(model='plc_comppnl', template='plc_comppnl', anchor=[-2.45597, 5.145, 0]))
    job.put('PodBack', 0.182, -8.326)
    job.put('PodAftReturn', 0, -7.724)
    job.put('PodForeReturn', 0, 7.833)
    job.put('PodFeeder', 0, 5.145)
    # Keep the pipe saddle on the seam, clear of the pulls on either side.
    for i, liner in enumerate(('PodPort', 'PodPort', 'PodStationAft', 'PodStationFore')):
        y = -8.326 + (i + 0.5) * 4.316
        job.put('PodFloor', 0, y)
        job.put(liner, .18, y, 270, 4.316 / PITCH, z=Z)
        job.put('PodFrame', .18, y, 270, z=Z)
    pitch = 3.466
    start = -5.351 - pitch / 2
    # Diffuse return on the one capsule sitting flush at the collar.
    # The three vacant tubes stay dark beyond the guide rings.
    job.config['light_falloff'] = [4.68, 0, 6.38, 0, .014]
    job.config['light_pockets'] = [
        [5.23, start + 2.5*pitch - .042, .69, 1.56, 1.91, 1.92, .61, .75],
    ]
    job.config['bounce'] = []
    for a, b in [(-8.326, start-.042), (start+4*pitch-.042, 8.938)]:
        job.put('PodCap', .53, (a+b)/2, 90, b-a)
    for i in range(4):
        y = start + (i + 0.5) * pitch
        job.put('PodLiner', 0, y-.042)
        job.put('PodRamp', 1.629, y, grade=-0.133)
        # The sleeve centres sit 42 mm off the ramp centrelines.
        job.put('PodDocked' if i == 2 else 'PodCoupling', 0, y - 0.042)
        joint = y + pitch / 2 - 0.031
        job.put('PodWeb', 0, joint)
        job.put('PodLight', 0, joint)
        job.put('PodReadout' if i >= 2 else 'PodWing', 0, joint)
        if i == 2:
            job.put('PodRelease', 0, joint)
        job.config['bounce'].append([-.69, joint, 1.34, 2.57, .13, .157, .176])
        # Check the passage at the ramp toe as well as the air above it.
        job.clearance[f'toe_{i}'] = [[3.68, y-.762, -.226], [4.55, y+.762, .174]]
        job.clearance[f'boarding_{i}'] = [[4.1, y-.74, .18], [4.85, y+.74, 1.19]]
        job.clearance[f'pod_{i}'] = [[1.24, y - 0.814, 0.051], [4.583, y + 0.814, 1.86]]
    for a, b in [(-8.326, start), (start + 4 * pitch, 8.938)]:
        job.put('PodEnd', 3.091, a, 90, (b - a) / 2.91)
    job.write(path)


RECIPES = {'09a': corridors, '10a': stores, '11a': maintenance, '12a': lifeboats}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('room', choices=RECIPES)
    parser.add_argument('survey', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    RECIPES[args.room](args.survey, args.out)
