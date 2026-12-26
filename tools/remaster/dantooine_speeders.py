"""The two landspeeders outside the Dantooine Enclave.

Both keep the original's outline, seats, paint and overall layout. Everything
that the original painted on its few hundred triangles is a real shape here:
hull plates, louvres, seats, instruments, pipes and engine nozzles. The noses
point towards -y. Measures come from the original meshes.
"""
import numpy as np

from hardware import Kit, sheet, smooth_curve, span, tilt, unit

RED, TAN, BLUE, NAVY = 'ds_red', 'ds_tan', 'ds_blue', 'ds_navy'
DARK, STEEL, TEAL, HIDE, BLACK, HEAT, RUST = ('ds_dark', 'ds_steel', 'ds_teal', 'ds_hide', 'ds_black', 'ds_heat',
                                              'ds_rust')
GLASS, SCREEN = 'ds_glass', 'ds_screen'
GLOW = {SCREEN: (.9, .9, .9)}
UP, DOWN, OUT, FORE, AFT = (0, 0, 1), (0, 0, -1), (1, 0, 0), (0, -1, 0), (0, 1, 0)
# Name in the game, model, place, facing, and the original's triangles per node.
PLACES = (
    dict(template='plc_lndspdr1', model='plc_lndspdr1', at=(157.40134, 127.88886, 1.5513878), bearing=.58904797,
         nodes=dict(cylinder01h01=686, object01erterw01=12)),
    dict(template='dan14aa_speeder', model='plc_lndspdr2', at=(170.05792, 150.10034, 1.7009759), bearing=.39269713,
         nodes=dict(sp02=612, frame02=98, frame03=98, glass03=21, mesh02=21, glass04=21, mesh41=21)),
)


class Hull:
    """Rings of points along y. `at(y, k)` reads between them."""

    def __init__(self, ys, rings):
        self.ys, self.rings = np.asarray(ys, 'f8'), np.asarray(rings, 'f8')

    def line(self, y, ks):
        ring = smooth_curve(self.ys, self.rings, np.array([y]))[0]
        low = np.minimum(np.floor(ks).astype(int), len(ring) - 2)
        part = (np.asarray(ks) - low)[:, None]
        flat = ring[low] * (1 - part) + ring[low + 1] * part
        return np.column_stack([flat[:, 0], np.full(len(flat), y), flat[:, 1]])

    def patch(self, y0, y1, k0, k1, across=3, length=.18):
        ks = np.linspace(k0, k1, across) if k1 - k0 <= 1 else \
            np.unique(np.concatenate([np.linspace(k0, k1, across), np.arange(np.ceil(k0), k1 + 1e-6)]))
        rows = max(int(np.ceil(abs(y1 - y0) / length)), 1) + 1
        return np.stack([self.line(y, ks) for y in np.linspace(y0, y1, rows)])


def seat(kit, x, y, floor, wide=.235, lean=16):
    """A padded bucket seat that faces -y."""
    kit.cushion(HIDE, (x, y - .20, floor + .11), (wide, .25, .085), tilt(6, 0))
    back = tilt(-lean, 0)
    foot = np.array([x, y + .04, floor + .16])
    for low, high in ((.02, .19), (.18, .35)):
        kit.cushion(HIDE, foot + back @ [0, 0, (low + high) / 2], (wide * .97, .065, (high - low) / 2 + .012), back)
    kit.cushion(HIDE, foot + back @ [0, -.005, .44], (wide * .62, .055, .075), back)
    for side in (-1, 1):
        kit.cushion(HIDE, foot + back @ [side * wide * .93, -.035, .18], (.045, .085, .17), back, .6, 12)
        kit.cushion(HIDE, (x + side * wide * .95, y - .20, floor + .15), (.045, .23, .06), tilt(6, 0), .6, 12)
    kit.block(DARK, (x - wide, y - .44, floor - .02), (x + wide, y + .04, floor + .05), .012)
    kit.block(DARK, foot + [-wide * .95, .065, -.12], foot + [wide * .95, .10, .40], .012, back, foot)


def yoke(kit, x, y, z):
    """A two-handed steering bar on its column."""
    kit.pipe(STEEL, [(x, y - .16, z - .10), (x, y, z)], .016)
    kit.pipe(DARK, [(x - .15, y - .01, z + .08), (x - .14, y, z), (x, y, z - .02), (x + .14, y, z), (x + .15, y - .01, z + .08)], .013)
    for side in (-1, 1):
        kit.pipe(HIDE, [(x + side * .152, y - .012, z + .09), (x + side * .145, y - .003, z + .02)], .019)
    kit.block(BLACK, (x - .045, y - .02, z - .05), (x + .045, y + .015, z + .02), .008)


def panel_of_instruments(kit, x0, x1, y, z0, z1, lean, seed):
    """Screens, knobs and switches on a sloping board."""
    rng = np.random.default_rng(seed)
    turn, middle = tilt(-lean, 0), np.array([(x0 + x1) / 2, y, (z0 + z1) / 2])
    kit.block(DARK, (x0, y - .03, z0), (x1, y + .02, z1), .010, turn, middle)
    wide = x1 - x0
    place = lambda u, v, lift: middle + turn @ [(u - .5) * wide, .02 + lift, (v - .5) * (z1 - z0)]
    for u, size in ((.27, .20), (.62, .12)):
        half = np.array([size * wide / 2, .004, (z1 - z0) * .30])
        at = place(u, .52, .003)
        kit.block(BLACK, at - half * [1.12, 1, 1.2], at + half * [1.12, 1, 1.2], .003, turn, at)
        kit.block(SCREEN, at - half * [1, .2, 1] + [0, .003, 0], at + half * [1, 1.6, 1], .002, turn, at)
    for u in np.linspace(.74, .94, 4):
        for v in (.32, .68):
            kit.turned(STEEL if rng.uniform() < .6 else BLACK, [(0, .010), (.012, .009), (.013, 0)], place(u, v, 0),
                       turn @ [0, 1, 0], 10)


def pane(kit, grid, out):
    """Glass with an inner face, so that it also shows from the seats."""
    normals = kit.facing(grid, np.asarray(out))
    kit.grid(GLASS, grid, normals)
    kit.grid(GLASS, grid - normals * .008, -normals)


def pod(kit, x, z):
    """One of the red speeder's two long engines."""
    start = (x, 0, z)
    turned = lambda skin, profile, sides=40: kit.turned(skin, profile, start, AFT, sides)
    ring = lambda y, r, w=.035, skin=STEEL: turned(skin, [(y, r - .02), (y, r), (y + .006, r + .010), (y + w - .006, r + .010),
                                                        (y + w, r), (y + w, r - .02)])
    turned(DARK, [(.60, .0), (.60, .15), (.95, .185), (1.30, .27), (1.33, .285), (1.42, .285), (1.43, .245), (1.78, .245),
                  (1.80, .285), (2.74, .285), (2.76, .25), (2.95, .25), (2.97, .285), (3.55, .285)])
    for y in np.arange(1.46, 1.77, .045):
        ring(y, .245, .022, DARK)
    ring(1.35, .285, .05)
    ring(1.86, .285, .03)
    ring(2.66, .285, .05)
    for y in (2.79, 2.84, 2.89):
        ring(y, .25, .026)
    # Pipes and long covers run along the barrel.
    rng = np.random.default_rng(31)
    for index, turn in enumerate(np.arange(0, 360, 30) + 15):
        way = np.array([np.cos(np.radians(turn)), 0, np.sin(np.radians(turn))])
        across = np.array([-way[2], 0, way[0]])
        at = lambda y, r, s=0: np.array([x, y, z]) + way * r + across * s
        if index % 3 == 0:
            matrix = np.stack([across, [0, 1, 0], way], 1)
            for y0, y1 in ((1.92, 2.22), (2.26, 2.62), (3.03, 3.45)):
                middle = at((y0 + y1) / 2, .295)
                half = np.array([.052, (y1 - y0) / 2, .022])
                kit.block(DARK, middle - half, middle + half, .008, matrix, middle)
                kit.bolts(STEEL, [at(y0 + .03, .317, s) for s in (-.03, .03)] + [at(y1 - .03, .317, s) for s in (-.03, .03)], way, .006)
        elif index % 3 == 1:
            kit.pipe(STEEL if rng.uniform() < .4 else RUST, [at(1.44, .262), at(1.75, .262), at(1.83, .305), at(2.70, .305), at(2.78, .268),
                                                         at(2.92, .268), at(3.0, .305), at(3.5, .305)], .013, 8)
        else:
            kit.pipe(DARK, [at(1.88, .297), at(2.3, .30), at(2.65, .297)], .020, 8)
            kit.pipe(STEEL, [at(3.0, .297), at(3.5, .297)], .010, 8)
    # The nozzle: a ring of plates round a ribbed, burnt throat.
    turned(STEEL, [(3.50, .285), (3.52, .325), (3.60, .325), (3.61, .305), (4.24, .305), (4.27, .30)])
    for turn in np.arange(0, 360, 22.5):
        way = np.array([np.cos(np.radians(turn)), 0, np.sin(np.radians(turn))])
        across = np.array([-way[2], 0, way[0]])
        matrix = np.stack([across, [0, 1, 0], way], 1) @ tilt(-1.2, 0)
        middle = np.array([x, 3.94, z]) + way * .312
        kit.block(DARK, middle - [.053, .33, .010], middle + [.053, .33, .012], .006, matrix, middle)
    throat = [(4.27, .30)]
    for index, y in enumerate(np.linspace(4.24, 3.66, 12)):
        r = .292 - .0135 * index
        throat += [(y, r), (y - .012, r - .012), (y - .034, r - .012)]
    turned(HEAT, throat + [(3.60, .10), (3.60, 0)])
    kit.turned(HEAT, [(4.02, 0), (3.90, .05), (3.70, .085), (3.58, .09)][::-1], start, AFT, 24)


def red_speeder(stripes=()):
    """`stripes` are painted along the hood, as shares of its half width."""
    half, whole = Kit(41), Kit(42)
    # The hood: one long red shell with a rounded nose.
    rows = np.array([(-3.56, .02, .800, .800), (-3.53, .13, .808, .803), (-3.45, .235, .826, .812), (-3.24, .37, .865, .83),
                     (-2.96, .52, .93, .87), (-2.43, .69, 1.04, .94), (-1.70, .715, 1.135, 1.04), (-1.0, .72, 1.215, 1.13),
                     (-.52, .73, 1.245, 1.215)])

    def hood(y0, y1, t0=-1., t1=1., across=17, sink=0.):
        """Between two shares of the hood's half width."""
        ys = np.unique(np.concatenate([np.linspace(y0, y1, max(int((y1 - y0) / .09), 1) + 1),
                                       rows[(rows[:, 0] > y0) & (rows[:, 0] < y1), 0]]))
        wide, top, side = smooth_curve(rows[:, 0], rows[:, 1:], ys).T
        t = np.linspace(t0, t1, across)
        return np.stack([np.stack([w * t, np.full(across, y), c - (c - s) * np.abs(t) ** 2.4 - sink], 1)
                         for y, w, c, s in zip(ys, wide, top, side)])
    whole.plate(RED, hood(-3.56, -1.86), UP, .003, .010, .045)
    whole.plate(RED, hood(-1.86, -1.14), UP, .005, .008, .03)
    for t0, t1 in stripes:
        for y0, y1 in ((-3.30, -1.872), (-1.848, -1.15)):
            stripe = hood(y0, y1, t0, t1, 5, -.0015)
            whole.grid('dr_white', stripe, whole.facing(stripe, np.array(UP)))
    under = hood(-3.50, -.55, -.97, .97, sink=.05)
    whole.grid(DARK, under, whole.facing(under, np.array(DOWN)))
    whole.grid(DARK, under, whole.facing(under, np.array(UP)))
    for t0, t1 in ((-.93, -.36), (-.30, .30), (.36, .93)):
        # The three vents below the windscreen have upright slats.
        field = hood(-1.08, -.78, t0, t1, 9)
        whole.louvres(RED, field[:, 0], field[:, -1], 14, UP, .04)
    for t0, t1 in ((-1, -.94), (-.35, -.31), (.31, .35), (.94, 1)):
        whole.plate(RED, hood(-1.12, -.74, t0, t1, 2), UP, .002, .004)
    whole.plate(RED, hood(-1.14, -1.09), UP, .002, .005)
    whole.plate(TAN, hood(-.74, -.53), UP, .004, .007)
    whole.block(BLACK, (-.11, -1.30, 1.180), (.11, -1.22, 1.205), .008)
    whole.block(STEEL, (-.07, -1.285, 1.195), (.07, -1.235, 1.216), .006)

    # The tan flanks.
    flank = Hull([-2.38, -1.70, -.97, -.50, -.02, .92, 1.90, 2.66],
                 [[(.70, .925), (1.00, .80), (1.08, .55)], [(.722, 1.03), (1.12, .775), (1.25, .55)],
                  [(.73, 1.12), (1.13, .83), (1.28, .55)], [(.745, 1.205), (1.08, .90), (1.29, .55)],
                  [(.79, 1.20), (1.00, .95), (1.29, .55)], [(.81, 1.19), (.98, .95), (1.20, .55)],
                  [(.76, 1.16), (.93, .90), (1.05, .55)], [(.66, 1.14), (.86, .90), (.96, .55)]])
    for (y0, y1), k in [((a, b), k) for a, b in ((-2.38, -1.72), (-1.72, -.62), (-.62, .24), (.24, 1.10), (1.10, 1.96), (1.96, 2.66))
                        for k in (0, 1)]:
        half.plate(TAN, flank.patch(y0, y1, k, k + 1), (1, 0, .5 - k * .4), .004, .008)
    inner = flank.patch(-2.36, 2.64, 0, 2, 5) - [.022, 0, .01]
    half.grid(BLACK, inner, half.facing(inner, np.array(OUT)))
    for y0, y1 in ((-1.60, -1.05), (-.95, -.68)):
        low, high = flank.line(y0, [1.35, 1.62]), flank.line(y1, [1.35, 1.62])
        half.louvres(TAN, np.stack([low[0], high[0]]) + [.008, 0, 0], np.stack([low[1], high[1]]) + [.008, 0, 0], 4, (1, 0, .3), .03)
    half.bolts(STEEL, [flank.line(y, [k])[0] for y in (-2.30, -1.80, -1.64, -.70, 1.18, 1.88) for k in (.12, .88, 1.12, 1.88)],
               (1, 0, .4), .010)
    # Bulkheads at the front and the back, and the floor.
    for y, way in ((-2.36, FORE), (2.64, AFT)):
        line = flank.line(y, [0, 1, 2])
        wall = sheet(line * [0, 1, 1], line, 2)
        half.grid(DARK, wall, half.facing(wall, np.array(way)))
    floor = sheet([(0, y, .56) for y in np.linspace(-2.38, 2.66, 12)], [flank.line(y, [2])[0] for y in np.linspace(-2.38, 2.66, 12)])
    half.grid(DARK, floor, half.facing(floor, np.array(DOWN)))
    for x, y in ((.35, -1.4), (.35, .1), (.35, 1.6)):
        half.turned(STEEL, [(0, .20), (.05, .19), (.05, .14), (.03, .13), (.03, 0)], (x, y, .56), DOWN, 28)

    # The two forward blades, on arms below the hood.
    t = np.linspace(0, 1, 25)
    inside = smooth_curve([0, .34, .72, .86, 1], [(.82, -4.28, .49), (.47, -3.54, .755), (.72, -2.63, .88), (1.04, -2.47, .72),
                                                 (1.13, -1.92, .68)], t)
    outside = smooth_curve([0, .28, .55, .80, 1], [(.84, -4.27, .485), (1.17, -3.70, .485), (1.25, -3.05, .485), (1.29, -2.40, .485),
                                                  (1.31, -1.89, .485)], t)
    blade = np.stack([outside * (1 - s) + inside * s + [0, 0, .05 * np.sin(np.pi * s)] * np.sin(np.pi * t)[:, None]
                      for s in np.linspace(0, 1, 9)], 1)
    half.plate(TAN, blade[:13], UP, .003, .010, .04)
    half.plate(TAN, blade[12:], UP, .003, .010, .04)
    low = blade - [0, 0, .045]
    half.grid(DARK, low, half.facing(low, np.array(DOWN)))
    lid = blade[6:21, 2:7] + [0, 0, .010]
    half.plate(TAN, lid, UP, .01, .008, .02)
    half.pipe(DARK, [(.80, -2.62, .62), (.84, -2.35, .63), (.84, -2.0, .66), (.72, -1.0, .69)], .045, 14)
    half.pipe(STEEL, [(.93, -2.45, .58), (.94, -2.2, .62), (.90, -1.8, .66)], .022)

    # The side vanes.
    vane = sheet(span((.80, -.87, .945), (.80, .25, .945), 5), span((1.44, -.61, .945), (1.44, -.01, .945), 5), 5)
    half.plate(RED, vane, UP, .0, .012, .055)
    half.grid(DARK, vane - [0, 0, .055], half.facing(vane, np.array(DOWN)))
    # The engine's intake box, with teal louvres on three sides.
    half.block(TEAL, (.82, -.46, .75), (1.38, .28, .87), .015)
    half.block(TEAL, (.82, -.46, .96), (1.38, .28, 1.09), .015)
    half.louvres(TEAL, [(1.392, -.40, .77), (1.392, .22, .77)], [(1.392, -.40, 1.05), (1.392, .22, 1.05)], 7, OUT, .05)
    half.louvres(TEAL, [(.88, -.468, .77), (1.33, -.468, .77)], [(.88, -.468, 1.06), (1.33, -.468, 1.06)], 7, FORE, .06)
    half.louvres(TEAL, [(.90, -.36, 1.10), (1.32, -.36, 1.10)], [(.90, .18, 1.10), (1.32, .18, 1.10)], 9, UP, .04)
    half.block(DARK, (.86, .26, .79), (1.31, .92, 1.05), .02)
    for y in np.arange(.34, .86, .075):
        half.block(STEEL, (.845, y, .775), (1.325, y + .028, 1.065), .006)
    pod(half, 1.11, .92)
    for y in (1.6, 2.35):
        half.block(DARK, (.70, y, .84), (.95, y + .16, 1.0), .015)
    # A long tan fairing covers the inner side of each engine.
    fairing = np.stack([[(.62, 2.0, 1.165), (.74, 2.0, 1.11), (.86, 2.0, .98)], [(.70, 2.7, 1.155), (.78, 2.7, 1.11), (.87, 2.7, 1.02)],
                        [(.80, 3.3, 1.145), (.83, 3.3, 1.12), (.865, 3.3, 1.075)], [(.845, 3.77, 1.137), (.85, 3.77, 1.130), (.86, 3.77, 1.12)]])
    fine = smooth_curve([0, 1, 2, 3], fairing, np.linspace(0, 3, 13))
    half.plate(TAN, fine, (.4, 0, 1), .0, .006, .03)
    half.grid(DARK, fine - [0, 0, .03], half.facing(fine, np.array(DOWN)))

    # The rear deck, with ten slats on each side.
    deck = Hull([.95, 1.20, 2.40, 2.68], [[(0, 1.435), (.17, 1.43), (.58, 1.395), (.80, 1.20)], [(0, 1.42), (.18, 1.415), (.59, 1.375), (.795, 1.195)],
                                        [(0, 1.31), (.24, 1.305), (.585, 1.255), (.70, 1.16)], [(0, 1.275), (.25, 1.27), (.58, 1.22), (.655, 1.145)]])

    def across(y0, y1):
        side = deck.patch(y0, y1, 0, 1, 3)
        return np.concatenate([side[:, :0:-1] * [-1, 1, 1], side], 1)
    whole.plate(RED, across(.95, 1.10), UP, .003, .008)
    strip = across(1.10, 1.36)
    whole.louvres(RED, strip[0][[0, -1]], strip[-1][[0, -1]], 4, UP, .04)
    whole.plate(RED, across(1.36, 2.68), UP)
    half.plate(RED, deck.patch(.95, 1.16, 1, 2), UP)
    field = deck.patch(1.16, 2.24, 1.06, 1.94, 3, .5)
    half.louvres(RED, field[0], field[-1], 10, UP, .055)
    for k0, k1 in ((1, 1.06), (1.94, 2)):
        half.plate(RED, deck.patch(1.16, 2.24, k0, k1, 2), UP, .002, .003)
    half.plate(RED, deck.patch(2.24, 2.68, 1, 2), UP)
    for y0, y1 in ((.95, 1.9), (1.9, 2.68)):
        half.plate(TAN if y0 > 1 else RED, deck.patch(y0, y1, 2, 3), (1, 0, .6))
    below = deck.patch(.97, 2.66, 0, 3, 7) - [0, 0, .06]
    half.grid(BLACK, below, half.facing(below, np.array(UP)))
    half.block(TAN, (0, 2.66, 1.10), (.60, 2.72, 1.21), .012)
    half.louvres(STEEL, [(.06, 2.665, .66), (.56, 2.665, .66)], [(.06, 2.665, 1.04), (.56, 2.665, 1.04)], 7, AFT, .08)
    half.pipe(STEEL, [(.60, 2.60, .72), (.60, 2.80, .72), (.72, 2.9, .75), (.86, 2.95, .80)], .03)

    # The cockpit.
    tub = [(-.74, -.30, 1.20), (-.72, -.30, .80), (.72, -.30, .80), (.74, -.30, 1.20)]
    wall = np.stack([np.asarray(tub), np.asarray(tub) + [0, 1.25, 0]])
    for index in range(3):
        side = wall[:, index:index + 2]
        whole.grid(DARK, side, whole.facing(side, np.array([(1, 0, 0), UP, (-1, 0, 0)][index])))
    rear = np.array([[(-.76, .95, .80), (.76, .95, .80)], [(-.72, .95, 1.41), (.72, .95, 1.41)]])
    whole.grid(DARK, rear, whole.facing(rear, np.array(FORE)))
    whole.block(STEEL, (-.74, .90, 1.37), (.74, .965, 1.432), .014)
    half.cushion(HIDE, (.765, .22, 1.205), (.045, .70, .030), power=.5, sides=14)
    seat(half, .41, .66, .82)
    whole.block(STEEL, (-.105, -.26, .80), (.105, .86, 1.10), .018)
    whole.block(DARK, (-.080, -.20, 1.095), (.080, .30, 1.112), .006)
    whole.cushion(HIDE, (0, .58, 1.115), (.09, .22, .035), sides=14)
    for y, x in ((-.10, -.035), (-.02, .035)):
        whole.pipe(STEEL, [(x, y, 1.10), (x, y - .03, 1.19)], .008)
        whole.cushion(BLACK, (x, y - .032, 1.20), (.018, .018, .022), sides=8)
    whole.block(SCREEN, (-.055, .08, 1.110), (.055, .20, 1.1165), .003)
    whole.block(DARK, (-.72, -.46, 1.02), (.72, -.22, 1.175), .03)
    whole.cushion(BLACK, (0, -.33, 1.185), (.72, .15, .035), sides=16)
    for x in (-.41, .41):
        panel_of_instruments(whole, x - .25, x + .25, -.215, 1.0, 1.15, 14, int(x * 100) + 90)
    yoke(whole, -.41, -.06, 1.12)

    # The windscreen.
    t = np.linspace(-1, 1, 33)
    foot = np.stack([.785 * np.sign(t) * np.abs(t) ** .85, -.03 - .50 * (1 - np.abs(t) ** 3.2), 1.215 + .035 * (1 - t * t)], 1)
    crown = np.stack([.77 * np.sign(t) * np.abs(t) ** 1.12, -.02 - .10 * (1 - np.abs(t) ** 4), 1.225 + .235 * (1 - np.abs(t) ** 5)], 1)
    screen = Kit(43)
    pane(screen, sheet(foot, crown, 6), FORE)
    screen.pipe(STEEL, foot, .013, 8, 1)
    screen.pipe(DARK, crown, .011, 8, 1)
    for index in (9, 23):
        screen.pipe(DARK, span(foot[index], crown[index], 2), .009, 8)
    return dict(cylinder01h01=whole.merge(half.mirrored()), object01erterw01=screen)


def around(middle, radius, outline, count=48):
    """A flat ring between a circle and an outline of points round it."""
    turn = np.linspace(0, 2 * np.pi, count + 1)
    way = np.stack([np.cos(turn), np.sin(turn)], 1)
    a, b = np.asarray(outline) - middle, np.roll(outline, -1, 0) - np.asarray(middle)
    far = np.full(len(way), np.inf)
    for p, q in zip(a, b):
        run = q - p
        det = way[:, 0] * -run[1] + way[:, 1] * run[0]
        det = np.where(np.abs(det) < 1e-12, 1e-12, det)
        s = (p[0] * -run[1] + p[1] * run[0]) / det
        u = (way[:, 0] * p[1] - way[:, 1] * p[0]) / det
        far = np.where((s > 1e-6) & (u >= -1e-6) & (u <= 1 + 1e-6), np.minimum(far, s), far)
    return np.asarray(middle) + way * radius, np.asarray(middle) + way * far[:, None]


def beam(kit, section, cuts, skins, y_tip):
    """A long bar of plates. `section` is its outline in x and z."""
    section = np.asarray(section, 'f8')
    middle = section.mean(0)
    for index, (a, b) in enumerate(zip(section, np.roll(section, -1, 0))):
        run = b - a
        out = np.array([run[1], 0, -run[0]])
        if (out[[0, 2]] * ((a + b) / 2 - middle)).sum() < 0:
            out = -out
        out = unit(out)
        for piece, (y0, y1) in enumerate(zip(cuts, cuts[1:])):
            line = lambda p: np.stack([(p[0], y, p[1]) for y in np.linspace(y0, y1, 3)])
            kit.plate(skins(index, piece), sheet(line(a), line(b)), out, .004, .007, .02)
    core = middle + (section - middle) * .90
    loop = np.concatenate([core, core[:1]])
    grid = np.stack([[(p[0], y, p[1]) for p in loop] for y in (cuts[0] + .01, cuts[-1] - .01)])
    kit.grid(BLACK, grid, np.stack([[(p[0] - middle[0], 0, p[1] - middle[1]) for p in loop]] * 2))
    cap = np.stack([[(p[0], y_tip, p[1]) for p in np.concatenate([section, section[:1]])],
                    [(middle[0], y_tip, middle[1])] * (len(section) + 1)])
    kit.grid(NAVY, cap, np.tile(np.array(FORE, 'f8'), cap.shape[:2] + (1,)))


def canopy_share(y):
    """How far a canopy has opened from its nose to its full width."""
    return smooth_curve([-.78, -.60, -.25, .13, .50, .85], [0, .30, .72, .965, 1, 1], np.clip(y, -.78, .85))


def blue_speeder():
    half, whole = Kit(51), Kit(52)
    rng = np.random.default_rng(53)

    def mixed(index=0, piece=0):
        return NAVY if rng.uniform() < .2 else BLUE
    # The four long beams. The upper pair is a blade, the lower pair has a keel.
    beam(half, [(1.06, 1.03), (1.37, 1.03), (1.365, 1.10), (1.235, 1.46), (1.195, 1.46), (1.065, 1.10)],
         [-4.90, -4.50, -3.55, -2.45, -1.60], lambda i, p: NAVY if p == 0 or (p == 2 and i in (2, 4)) else BLUE, -4.90)
    beam(half, [(1.06, .67), (1.06, .39), (1.215, .22), (1.37, .39), (1.37, .67)],
         [-4.90, -4.45, -3.30, -2.30, -1.62], lambda i, p: NAVY if p == 0 or i == 4 else mixed(), -4.90)
    for x0, x1 in ((1.06, 1.10), (1.33, 1.37)):
        half.block(BLUE, (x0, -4.90, .66), (x1, -1.65, .715), .010)
    half.block(BLUE, (1.06, -4.90, .66), (1.37, -4.83, .715), .010)
    for y in np.arange(-4.78, -1.75, .115):
        half.block(RUST, (1.105, y, .675), (1.325, y + .075, .695), .006)
    for z in (.50, 1.10):
        half.block(BLACK, (1.13, -4.915, z), (1.30, -4.89, z + .10), .008)
        half.block(STEEL, (1.15, -4.925, z + .02), (1.28, -4.90, z + .08), .008)
    for y in (-4.1, -2.75):
        # Clamps with small machinery on the outer side.
        half.block(DARK, (1.045, y, 1.06), (1.385, y + .10, 1.13), .010)
        half.block(DARK, (1.372, y - .02, .42), (1.392, y + .12, .64), .008)
        half.pipe(STEEL, [(1.395, y + .02, .44), (1.40, y + .05, .53), (1.395, y + .08, .62)], .012)
    half.bolts(STEEL, [(1.3705, y, z) for y in (-4.44, -3.36, -3.24, -2.36, -2.24, -1.70) for z in (.43, .63)], OUT, .009)
    # The joint that carries both beams.
    beam(half, [(1.05, .39), (1.05, 1.35), (1.17, 1.47), (1.25, 1.47), (1.38, 1.35), (1.38, .39), (1.215, .22)],
         [-1.62, -1.10], lambda i, p: BLUE, -1.62)
    back = np.array([[(1.05, -1.10, .39), (1.38, -1.10, .39)], [(1.05, -1.10, 1.35), (1.38, -1.10, 1.35)]])
    half.grid(DARK, back, half.facing(back, np.array(AFT)))
    half.block(DARK, (1.03, -1.12, .50), (1.41, -.74, 1.21), .03)
    for y in np.arange(-1.06, -.80, .062):
        half.block(STEEL, (1.02, y, .49), (1.425, y + .026, 1.22), .008)
    half.turned(STEEL, [(0, .13), (.05, .125), (.055, .10), (.075, .10), (.08, .06), (.10, .055), (.10, 0)], (1.38, -1.36, .85), OUT, 28)
    half.turned(DARK, [(0, .17), (.025, .165), (.025, .12)], (1.38, -1.36, .85), OUT, 28)
    for way in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        way = np.array(way)
        middle = np.array([1.415, -1.36, .85])
        half.pipe(STEEL, [middle + way * .10, middle + way * .25], .016)
        half.pipe(DARK, [middle + way * .20, middle + way * .37], .026)

    # The nose between the beams: an orange deck with worn paint.
    deck = lambda x0, x1, y0, y1, z0, z1, n=2: sheet(span((x0, y0, z0), (x1, y0, z0), 3), span((x0, y1, z1), (x1, y1, z1), 3), n)
    for x0, x1, skin in ((.21, .62, RED), (.62, 1.04, RED)):
        half.plate(skin, deck(x0, x1, -1.33, -.90, .97, 1.22), (0, -.5, 1))
        half.plate(BLUE, deck(x0, x1, -1.18, -1.33, .735, .97), FORE)
    half.plate(NAVY, deck(.0, 1.04, -.90, -1.18, .49, .735), (0, -1, -1))
    half.louvres(STEEL, [(.30, -1.262, .85), (.95, -1.262, .85)], [(.30, -1.315, .935), (.95, -1.315, .935)], 3, (0, -1, -.4), .03)
    # Machinery lies open in the channel between the seats.
    trough = [(-.21, 1.22), (-.21, .93), (.21, .93), (.21, 1.22)]
    side = np.stack([[(x, y, z) for x, z in trough] for y in (-1.22, .12)])
    for index, way in enumerate((OUT, UP, (-1, 0, 0))):
        whole.grid(BLACK, side[:, index:index + 2], whole.facing(side[:, index:index + 2], np.array(way)))
    whole.block(BLUE, (-.21, -1.25, .78), (.21, -1.20, 1.0), .012)
    for x in (-.09, .09):
        whole.turned(STEEL, [(-1.10, 0), (-1.10, .045), (-1.06, .062), (-.72, .062), (-.70, .045), (-.62, .045), (-.60, .066),
                             (-.24, .066), (-.22, .03), (.02, .03)], (x, 0, 1.06), AFT, 20)
        for y in (-1.0, -.90, -.80, -.52, -.42, -.32):
            whole.turned(DARK, [(y, .06), (y, .074), (y + .03, .074), (y + .03, .06)], (x, 0, 1.06), AFT, 20)
    whole.pipe(RUST, [(-.17, -1.15, 1.0), (-.17, -.6, 1.02), (-.02, -.3, 1.14), (.0, .0, 1.12)], .014)
    whole.pipe(DARK, [(.17, -1.15, 1.0), (.18, -.7, 1.04), (.17, -.1, 1.05)], .017)
    whole.block(NAVY, (-.10, -.16, 1.10), (.10, .90, 1.325), .018)
    for y in np.arange(-.06, .30, .07):
        whole.block(STEEL, (-.075, y, 1.32), (.075, y + .035, 1.334), .005)

    # The deck round the two canopies.
    # Its edges follow the canopies, whose frames cover the joint.
    ys = np.unique(np.concatenate([np.linspace(-.90, -.77, 3), np.linspace(-.77, .87, 15)]))
    share = canopy_share(ys)
    rim = lambda x, way: np.column_stack([x + way * share, ys, np.where(ys < -.78, 1.22, 1.250 + .068 * share)])
    centre = np.column_stack([np.interp(ys, [-.1, .12], [.21, .105]), ys, np.interp(ys, [-.9, .87], [1.22, 1.30])])
    outer = np.column_stack([np.full(len(ys), 1.04), ys, np.interp(ys, [-.9, .13], [1.22, 1.265])])
    for first, second in ((centre, rim(.45, -.30)), (rim(.57, .31), outer)):
        for skin, part in ((RED, slice(0, 5)), (BLUE, slice(4, None))):
            half.plate(skin, sheet(first[part], second[part], 3), UP, .003, .005)
    half.plate(BLUE, deck(.43, .60, -.90, -.775, 1.22, 1.235), UP, .002, .004)
    for y0, y1, skin in ((-.78, -.12, BLUE), (-.12, .42, NAVY), (.42, .87, BLUE)):
        half.plate(skin, sheet(span((1.04, y0, 1.265), (1.04, y1, 1.265), 3), span((1.42, y0, 1.215), (1.42, y1, 1.215), 3), 3), (.2, 0, 1))
        half.plate(BLUE if skin != BLUE else NAVY, sheet(span((1.42, y0, 1.215), (1.42, y1, 1.215), 3), span((1.42, y0, .99), (1.42, y1, .99), 3)), OUT)
        half.plate(BLUE, sheet(span((1.42, y0, .67), (1.42, y1, .67), 3), span((1.40, y0, .49), (1.40, y1, .49), 3)), OUT)
    half.block(BLUE, (1.40, -.62, .67), (1.54, .87, .99), .022)
    for z in (.755, .865):
        half.block(RED, (1.535, -.40, z), (1.548, .78, z + .045), .005)
    half.bolts(STEEL, [(1.541, y, z) for y in (-.56, .82) for z in (.71, .95)], OUT, .011)
    wall = np.array([[(1.41, -.78, .49), (1.41, -.78, 1.21)], [(1.0, -.78, .49), (1.0, -.78, 1.21)]])
    half.grid(DARK, wall, half.facing(wall, np.array(FORE)))
    floor = sheet(span((0, -.90, .49), (0, 1.68, .49), 4), span((1.41, -.90, .49), (1.41, 1.68, .49), 4))
    half.grid(DARK, floor, half.facing(floor, np.array(DOWN)))

    # The cockpits.
    tub = [(.115, 1.22), (.13, .72), (.90, .72), (.92, 1.20)]
    side = np.stack([[(x, y, z) for x, z in tub] for y in (-.70, 1.66)])
    for index, way in enumerate((OUT, UP, (-1, 0, 0))):
        half.grid(DARK, side[:, index:index + 2], half.facing(side[:, index:index + 2], np.array(way)))
    half.block(DARK, (.13, -.72, .72), (.90, .10, 1.20), .03)
    panel_of_instruments(half, .26, .78, .14, 1.02, 1.19, 14, 77)
    half.cushion(BLACK, (.515, .06, 1.215), (.33, .11, .030), sides=14)
    seat(half, .515, 1.36, .74, .25)
    for x in (.16, .87):
        half.block(STEEL, (x - .025, .20, .98), (x + .025, 1.1, 1.02), .010)
    half.cushion(HIDE, (.925, 1.28, 1.285), (.035, .38, .026), sides=12)
    whole.block(STEEL, (-.11, .88, .72), (.11, 1.62, 1.02), .015)
    whole.cushion(HIDE, (0, 1.25, 1.03), (.10, .30, .03), sides=14)
    whole.block(SCREEN, (-.06, .93, 1.018), (.06, 1.0, 1.0255), .003)
    # The steel ribs beside the seats join the two halves of the hull.
    for z0, z1, x in ((1.06, 1.24, 1.41), (.86, 1.02, 1.43), (.66, .82, 1.43), (.50, .62, 1.41)):
        half.block(BLUE, (.95, .86, z0), (x, 1.70, z1), .020)
    half.block(BLACK, (.95, .87, .50), (1.38, 1.69, 1.21), .01)

    # The engines at the back.
    ring = lambda *points: [(x, z) for x, z in points]
    stern = Hull([1.68, 2.41, 2.79, 3.30, 3.57], [
        ring((0, 1.37), (.13, 1.36), (.19, 1.50), (.33, 1.575), (.49, 1.60), (.65, 1.575), (.82, 1.50), (.93, 1.29), (1.43, 1.22), (1.54, .97), (1.54, .73), (1.43, .47), (0, .49)),
        ring((0, 1.26), (.13, 1.25), (.19, 1.42), (.33, 1.52), (.49, 1.555), (.65, 1.52), (.82, 1.42), (.92, 1.29), (1.35, 1.22), (1.46, .97), (1.46, .73), (1.34, .48), (0, .49)),
        ring((0, 1.24), (.14, 1.24), (.20, 1.38), (.33, 1.475), (.49, 1.505), (.65, 1.475), (.82, 1.39), (.92, 1.27), (1.28, 1.20), (1.39, .97), (1.39, .73), (1.27, .48), (0, .48)),
        ring((0, 1.22), (.18, 1.23), (.22, 1.31), (.34, 1.38), (.49, 1.41), (.65, 1.38), (.79, 1.31), (.88, 1.22), (1.02, 1.16), (1.12, .97), (1.12, .73), (1.0, .51), (0, .46)),
        ring((0, 1.215), (.20, 1.22), (.23, 1.265), (.35, 1.315), (.49, 1.34), (.63, 1.315), (.76, 1.265), (.82, 1.19), (.86, 1.13), (.95, .97), (.95, .73), (.83, .55), (0, .44))])
    for y0, y1 in ((1.68, 1.84), (2.62, 3.10), (3.10, 3.57)):
        half.plate(BLUE, stern.patch(y0, y1, 2, 6, 9), UP)
    for k0, k1 in ((2, 2.7), (5.3, 6)):
        half.plate(BLUE, stern.patch(1.84, 2.62, k0, k1), UP)
    vent = stern.patch(1.84, 2.62, 2.7, 5.3, 7, .5)
    half.louvres(RUST, vent[0], vent[-1], 9, UP, .055)
    for y0, y1, skins in ((1.68, 2.41, (NAVY, BLUE, BLUE)), (2.41, 3.05, (BLUE, NAVY, BLUE)), (3.05, 3.57, (BLUE, BLUE, BLUE))):
        half.plate(NAVY, stern.patch(y0, y1, 1, 2), (-1, 0, .6))
        half.plate(BLUE, stern.patch(y0, y1, 6, 7), (1, 0, .6))
        if y0 > 2:
            half.plate(skins[0], stern.patch(y0, y1, 7, 8), (.2, 0, 1))
        half.plate(skins[1], stern.patch(y0, y1, 8, 9), (1, 0, .5))
        half.plate(skins[2], stern.patch(y0, y1, 10, 11), (1, 0, -.5))
        half.plate(NAVY, stern.patch(y0, y1, 11, 12), DOWN)
    # An open hatch shows pipes on the shoulder.
    hatch = stern.patch(1.80, 2.32, 7.15, 7.9, 3, .3)
    half.grid(BLACK, hatch - [0, 0, .13], half.facing(hatch, np.array(UP)))
    for y0, y1, k0, k1 in ((1.68, 1.80, 7, 8), (2.32, 2.41, 7, 8), (1.80, 2.32, 7, 7.15), (1.80, 2.32, 7.9, 8)):
        half.plate(NAVY, stern.patch(y0, y1, k0, k1), (.2, 0, 1), .002, .005, .08)
    for x, skin, r in ((1.03, STEEL, .020), (1.10, RUST, .014), (1.17, STEEL, .026), (1.26, DARK, .022)):
        half.pipe(skin, [(x, 1.80, 1.235 - .08 * (x - 1.03)), (x + .01, 2.0, 1.245 - .08 * (x - 1.03)), (x - .01, 2.32, 1.225 - .08 * (x - 1.03))], r)
    for y in (1.90, 2.14):
        half.block(DARK, (.98, y, 1.17), (1.32, y + .045, 1.215), .006)
    # Three long slots on each side of the hull.
    half.plate(BLUE, stern.patch(1.68, 1.86, 9, 10), OUT)
    half.plate(BLUE, stern.patch(3.20, 3.57, 9, 10), OUT)
    slot = stern.patch(1.86, 3.20, 9, 10, 2, .15)
    half.louvres(NAVY, slot[:, 1], slot[:, 0], 4, OUT, .05)
    # The middle channel and the front wall behind the seats.
    strip = stern.patch(1.68, 3.57, 0, 1, 2)
    strip = np.concatenate([strip[:, :0:-1] * [-1, 1, 1], strip], 1)
    whole.plate(NAVY, strip[:6], UP)
    whole.plate(BLUE, strip[5:], UP)
    line = stern.line(1.69, np.arange(0, 13))
    wall = sheet(line, line * [0, 1, 0] + [0, 0, .85], 2)
    half.grid(DARK, wall, half.facing(wall, np.array(FORE)))
    inner = stern.patch(1.69, 3.55, 0, 12, 13)
    core = np.array([.62, 0, .85])
    inner = core * [1, 0, 1] + (inner - core) * [.965, 1, .95]
    half.grid(BLACK, inner, unit(inner - core * [1, 0, 1] - inner * [0, 1, 0] + 1e-9))
    # The two nozzles.
    middle = np.array([.49, .86])
    outline = stern.line(3.57, np.arange(0, 13))[:, [0, 2]]
    circle, rim = around(middle, .335, outline)
    put = lambda flat, y: np.column_stack([flat[:, 0], np.full(len(flat), y), flat[:, 1]])
    back = sheet(put(circle, 3.555), put(rim, 3.565))
    half.grid(DARK, back, half.facing(back, np.array(AFT)))
    turned = lambda skin, profile, sides=48: half.turned(skin, profile, (.49, 0, .86), AFT, sides)
    turned(STEEL, [(3.50, .345), (3.60, .345), (3.625, .335), (3.63, .315), (3.60, .300)])
    throat = [(3.60, .300)]
    for index, y in enumerate(np.linspace(3.57, 2.98, 13)):
        r = .296 - .0125 * index
        throat += [(y, r), (y - .012, r - .013), (y - .032, r - .013)]
    turned(HEAT, throat + [(2.90, .10), (2.90, 0)])
    half.turned(HEAT, [(2.92, .10), (3.05, .09), (3.24, .05), (3.34, 0)], (.49, 0, .86), AFT, 24)
    for turn in np.arange(0, 360, 60) + 30:
        way = np.array([np.cos(np.radians(turn)), 0, np.sin(np.radians(turn))])
        half.pipe(DARK, [np.array([.49, 3.22, .86]) + way * .04, np.array([.49, 3.30, .86]) + way * .235], .012, 8)
    whole.block(STEEL, (-.075, 3.55, .62), (.075, 3.60, 1.10), .015)
    for x in (-.03, .03):
        whole.pipe(DARK, [(x, 3.605, .66), (x, 3.615, .86), (x, 3.605, 1.06)], .012)

    # The canopies, each with its frame. They hang on the original's nodes.
    ring = np.array([(.14, 1.335), (.165, 1.43), (.215, 1.50), (.36, 1.575), (.515, 1.592), (.665, 1.575), (.815, 1.50), (.865, 1.43), (.89, 1.335)])
    nose = np.array([(.44, 1.27), (.443, 1.285), (.447, 1.30), (.47, 1.318), (.51, 1.325), (.55, 1.318), (.573, 1.30), (.577, 1.285), (.58, 1.27)])
    ys = np.array([-.78, -.60, -.25, .13, .50, .85])
    fine = np.linspace(ys[0], ys[-1], 17)
    part = canopy_share(fine)
    shell = np.stack([np.column_stack([(nose * (1 - s) + ring * s)[:, 0], np.full(9, y), (nose * (1 - s) + ring * s)[:, 1]])
                      for y, s in zip(fine, part)])
    ks = np.linspace(0, 8, 25)
    shell = np.stack([smooth_curve(np.arange(9), row, ks) for row in shell])
    normals = half.facing(shell, np.array(UP, 'f8'))
    glass, frame, lining = Kit(54), Kit(55), Kit(56)
    glass.grid(GLASS, shell, normals)
    lining.grid(GLASS, shell - normals * .008, -normals)
    for line in (shell[:, 0], shell[:, -1]):
        frame.pipe(BLUE, line, .019, 8, 1)
    frame.pipe(STEEL, shell[-1], .020, 10, 1)
    frame.pipe(DARK, shell[-1] - [0, .03, 0], .014, 8, 1)
    frame.pipe(DARK, shell[10], .009, 8, 1)
    frame.pipe(DARK, shell[:, 12], .009, 8, 1)
    frame.block(BLUE, (.43, -.84, 1.225), (.59, -.76, 1.285), .014)
    flip = lambda kit: {skin: [(p * [-1, 1, 1], n * [-1, 1, 1], uv, f[:, ::-1]) for p, n, uv, f in parts]
                        for skin, parts in kit.parts.items()}
    other = lambda kit: setattr(copy := Kit(0), 'parts', flip(kit)) or copy
    return dict(sp02=whole.merge(half.mirrored()), frame03=frame, frame02=other(frame), glass03=glass, mesh02=lining,
                glass04=other(glass), mesh41=other(lining))


def azure_speeder(at, place):
    """`plc_lndspdr3`: the red speeder's twin, with blue paint and three
    white stripes. Gives its entry for a room file."""
    made, parts = red_speeder(((-.40, -.17), (-.115, .115), (.17, .40))), {}
    for node, old, count in (('cylinder0ggh02', 'cylinder01h01', 688), ('object01erterw02', 'object01erterw01', 12)):
        surfaces = made[old].surfaces(GLOW)
        for surface in surfaces:
            surface['texture'] = surface['texture'].replace(RED, 'ds_azure').replace(TAN, 'ds_azure')
        parts[node] = dict(triangles=count, surfaces=surfaces)
    return dict(template='lndspdr004', anchors=[(np.array(at) - place).round(4).tolist()], rig=dict(model='plc_lndspdr3', parts=parts))


def furniture(place):
    """The entries for a room file. `place` is the room's own offset."""
    out = []
    for facts, build in zip(PLACES, (red_speeder, blue_speeder)):
        made = build()
        parts = {node: dict(triangles=count, surfaces=made[node].surfaces(GLOW)) for node, count in facts['nodes'].items()}
        size = sum(len(s['indices']) // 3 for part in parts.values() for s in part['surfaces'])
        print(facts['model'], size, 'triangles', flush=True)
        out.append(dict(template=facts['template'], anchors=[(np.array(facts['at']) - place).round(4).tolist()],
                        rig=dict(model=facts['model'], parts=parts)))
    return out
