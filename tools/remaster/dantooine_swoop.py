"""The swoop bikes in the camps on the Matale Grounds (`plc_swpbike1`, red)
and the Sandral Grounds (`plc_swpbike2`, turquoise). Both have one shape.

It keeps the original's outline, size and paint colours. The plates, the
seat, the engine and the controls that the original only paints are real
shapes. The rider faces -y, and lengths are metres.
"""
import numpy as np

from dantooine_speeders import BLACK, DARK, FORE, GLOW, HEAT, RED, RUST, STEEL, UP, Hull, pane, panel_of_instruments
from hardware import Kit, smooth_curve, tilt

TAN, HIDE = 'ds_bone', 'ds_sable'
TRIANGLES = dict(main=1482, handles=120, pedl=48, pedr=48, screen=46)
# The names of the parts in each model, and the paint in place of the red.
MODELS = dict(plc_swpbike1=(dict(main='swbk_main04', handles='swbk_handles04', pedl='swbk_pedl04', pedr='swbk_pedr04', screen='dfghtr685590'), RED),
              plc_swpbike2=(dict(main='swbk_main03', handles='swbk_handles03', pedl='swbk_pedl03', pedr='swbk_pedr03', screen='dfghtr685589'), 'ds_aqua'))


def closed(rows):
    """A hull whose rings end where they start."""
    return Hull([y for y, _ in rows], [[*ring, ring[0]] for _, ring in rows])


def both(rows):
    """A hull with equal sides. Each row holds the height of the middle and
    the places of the right side, from the top down."""
    return Hull([row[0] for row in rows],
                [[(-x, z) for x, z in row[2][::-1]] + [(0, row[1])] + [(x, z) for x, z in row[2]] for row in rows])


def plated(kit, hull, skin, ys, ks, out, gap=.004, thick=.02, edge=None):
    for y0, y1 in zip(ys, ys[1:]):
        for k0, k1 in ks:
            grid = hull.patch(y0, y1, k0, k1, 5, .10)
            kit.plate(skin, grid, out(k0, k1), gap, .007, thick, edge)


def core(kit, hull, y0, y1, k0, k1, by=.012, skin=DARK, middle=None):
    """A dark body just under the plates, seen in the gaps between them. It
    shrinks towards `middle`, an x and z, or towards the middle of each ring."""
    grid = hull.patch(y0, y1, k0, k1, 9, .10)
    centre = grid.mean(1, keepdims=True) if middle is None else grid * [0, 1, 0] + [middle[0], 0, middle[1]]
    away = (centre - grid) * [1, 0, 1]
    far = np.maximum(np.linalg.norm(away, axis=-1, keepdims=True), 1e-6)
    grid = grid + away / far * np.minimum(by, far * .5)
    row, column = len(grid) // 2, grid.shape[1] // 2
    normals = kit.facing(grid, np.ones(3))
    if (normals[row, column] * away[row, column]).sum() > 0:
        normals = -normals
    kit.grid(skin, grid, normals)
    kit.grid(skin, grid, -normals)


def cap(kit, hull, y, way, skin=DARK, by=.0):
    """Close the end of a hull with a flat face."""
    ring = hull.line(y + by, np.arange(len(hull.rings[0])))
    centre = ring[:-1].mean(0)
    count = len(ring)
    kit.add(skin, np.concatenate([[centre], ring]), np.tile(way, (count + 1, 1)), [[0, i, i + 1] for i in range(1, count)])


def pod(kit):
    """The long pod on the right side, its nose and its outer blade."""
    around = {0: (-1, 0, 0), 1: (.1, 0, 1), 2: (.4, 0, 1), 3: (1, 0, .6), 4: (1, 0, 0), 5: (0, 0, -1)}
    out = lambda k0, k1: around[int(np.floor((k0 + k1 - 1e-6) / 2))]
    fairing = closed([
        (-2.29, [(.335, .50), (.335, .735), (.46, .740), (.585, .70), (.69, .60), (.70, .50)]),
        (-1.80, [(.335, .52), (.335, .800), (.47, .805), (.620, .755), (.75, .64), (.76, .51)]),
        (-1.20, [(.335, .56), (.335, .870), (.49, .875), (.660, .81), (.82, .68), (.84, .56)]),
        (-.90, [(.335, .62), (.335, .920), (.48, .920), (.63, .86), (.72, .76), (.73, .65)]),
        (-.50, [(.335, .68), (.335, .955), (.48, .955), (.63, .90), (.74, .80), (.74, .70)]),
        (.00, [(.335, .70), (.335, .970), (.48, .965), (.63, .90), (.74, .80), (.74, .70)]),
        (.25, [(.49, .72), (.49, .950), (.55, .945), (.64, .90), (.73, .82), (.74, .71)])])
    nose = closed([
        (-3.35, [(.36, .525), (.36, .575), (.42, .580), (.47, .575), (.51, .56), (.51, .53)]),
        (-3.24, [(.335, .505), (.335, .610), (.42, .625), (.50, .61), (.57, .57), (.575, .515)]),
        (-2.55, [(.335, .475), (.335, .700), (.45, .705), (.56, .67), (.66, .58), (.665, .475)]),
        (-2.41, [(.335, .55), (.335, .720), (.44, .720), (.52, .69), (.59, .62), (.60, .55)])])
    sides = ((0, 1), (1, 3), (3, 5), (5, 6))
    for hull, y0, y1 in ((fairing, -2.285, .245), (nose, -3.345, -2.415)):
        core(kit, hull, y0, y1, 0, 6)
        cap(kit, hull, y0, FORE, by=.004)
        cap(kit, hull, y1, (0, 1, 0), by=-.004)
    plated(kit, nose, TAN, (-3.35, -3.23, -2.41), sides, out)
    # Red paint at the back, bare tan plates in front.
    plated(kit, fairing, TAN, (-2.29, -1.74, -.89), ((0, 1), (1, 3)), out)
    plated(kit, fairing, RED, (-.89, -.33, .25), ((0, 1), (1, 3)), out)
    plated(kit, fairing, TAN, (-2.29, -1.86), ((3, 5), (5, 6)), out)
    plated(kit, fairing, TAN, (-1.28, -.89, -.33, .25), ((3, 5), (5, 6)), out)
    # One side plate has broken away. Its torn rest hangs over the pipes.
    for index, (y0, y1, k0, k1) in enumerate(((-1.86, -1.70, 3, 4.6), (-1.70, -1.60, 3, 3.9), (-1.60, -1.45, 3, 3.6),
                                              (-1.45, -1.36, 3, 4.1), (-1.36, -1.28, 3, 4.7))):
        kit.plate((TAN, RUST)[index % 2], fairing.patch(y0, y1, k0, k1, 4, .05), (1, 0, .6), .0, .004, .012)
    for index, k in enumerate((3.75, 4.05, 4.35, 4.65, 4.9)):
        path = [fairing.line(y, [k])[0] + [-.004 + .008 * (index % 2), 0, -.004] for y in np.linspace(-1.84, -1.30, 6)]
        kit.pipe((STEEL, RUST, DARK)[index % 3], path, .011 + .004 * (index % 2), 8, 4)
    for y in (-1.78, -1.57, -1.36):
        kit.pipe(RUST, [fairing.line(y, [k])[0] for k in (3.2, 3.8, 4.4, 5.0)], .012, 8, 4)
    # A raised strip along the shoulder, as the original's dark line.
    for y0, y1, skin in ((-2.24, -1.78, TAN), (-1.70, -.93, TAN), (-.85, -.37, RED), (-.29, .20, RED)):
        strip = fairing.patch(y0, y1, 2.72, 2.95, 3, .08) + [.006, 0, .012]
        kit.plate(skin, strip, (.4, 0, 1), .0, .005, .016)
    for y in (-2.20, -1.82, -1.66, -.97, -.81, -.41, -.25, .16):
        kit.bolts(STEEL, [fairing.line(y, [k])[0] + [0, 0, .002] for k in (1.25, 2.3)], UP, .009)
    kit.louvres(RED, fairing.line(-.70, np.linspace(1.4, 2.4, 3)) + [0, 0, .006], fairing.line(-.52, np.linspace(1.4, 2.4, 3)) + [0, 0, .006],
                6, UP, .025)
    # The neck between the pod and its nose.
    for x, z, r in ((.40, .655, .030), (.48, .66, .036), (.555, .635, .028), (.41, .585, .026), (.49, .585, .032), (.56, .575, .022)):
        kit.pipe(DARK if r > .029 else STEEL, [(x, -2.44, z), (x, -2.26, z)], r, 14)
        for y in (-2.385, -2.35, -2.315):
            kit.turned(DARK, [(-.007, r), (-.007, r + .008), (.007, r + .008), (.007, r)], (x, y, z), (0, 1, 0), 14)
    blade = closed([
        (-1.06, [(.845, .645), (.855, .650), (.865, .635), (.855, .625)]), (-.90, [(.79, .67), (.87, .690), (.935, .625), (.86, .625)]),
        (-.60, [(.765, .69), (.89, .715), (1.00, .585), (.87, .62)]), (-.20, [(.765, .70), (.91, .730), (1.06, .575), (.89, .63)]),
        (.25, [(.775, .735), (.93, .750), (1.085, .60), (.91, .65)]), (.46, [(.785, .735), (.94, .745), (1.10, .615), (.93, .655)])])
    core(kit, blade, -1.05, .455, 0, 4, .006)
    cap(kit, blade, .455, (0, 1, 0))
    plated(kit, blade, TAN, (-1.06, .02, .46), ((0, 1), (1, 2), (2, 4)),
           lambda k0, k1: (-.1, 0, 1) if k1 == 1 else (.6, 0, 1) if k1 == 2 else (0, 0, -1), .003, .010)
    kit.bolts(STEEL, [blade.line(y, [k])[0] + [0, 0, .001] for y in (-.03, .07, .41) for k in (.5, 1.5)], (.2, 0, 1), .008)
    kit.pipe(STEEL, [(.72, -.22, .715), (.80, -.22, .705)], .035, 14)
    # The strut from the body, with a hose and two clamps.
    kit.pipe(STEEL, [(.14, -.22, .82), (.60, -.22, .82)], .046, 20)
    kit.pipe(DARK, [(.14, -.15, .84), (.24, -.13, .85), (.35, -.15, .82)], .016, 10)
    for x in (.255, .325):
        kit.turned(DARK, [(-.014, .046), (-.014, .060), (.014, .060), (.014, .046)], (x, -.22, .82), (1, 0, 0), 20)


def engine(kit):
    """The motor under the seat, and the grey hull that carries the tail."""
    # The upright grille in the nose.
    low = np.array([(-.085, -.735, .47), (0, -.745, .455), (.085, -.735, .47)])
    kit.louvres(STEEL, low, low + [0, .01, .35], 9, FORE, .06)
    for side in (-1, 1):
        kit.block(RED, (side * .088, -.750, .45), (side * .135, -.60, .84), .012)
    kit.block(RUST, (-.130, -.735, .42), (.130, -.60, .462), .012)
    trough = both([(-.62, .60, ((.10, .60), (.150, .58), (.140, .45), (.06, .425))), (-.30, .60, ((.10, .60), (.185, .58), (.165, .43), (.06, .40))),
                   (.40, .60, ((.10, .60), (.205, .58), (.180, .42), (.06, .38))), (1.00, .70, ((.10, .70), (.200, .66), (.180, .44), (.06, .40))),
                   (1.52, .90, ((.10, .90), (.235, .85), (.210, .50), (.06, .42)))])
    core(kit, trough, -.62, 1.52, 0, 8, .012)
    for side in ((5, 7), (1, 3)):
        way = (1 if side[0] == 5 else -1, 0, -.2)
        for y0, y1, skin in ((-.60, -.12, RUST), (-.12, .42, RUST), (.42, .86, RUST), (.86, 1.20, RUST), (1.20, 1.50, RUST)):
            kit.plate(skin, trough.patch(y0, y1, *side, 5, .12), way, .006, .008, .02)
            kit.bolts(STEEL, [trough.line(y, [k])[0] for y in (y0 + .04, y1 - .04) for k in (side[0] + .55, side[1] - .3)], way, .007)
    # The belly: a ribbed tube between bundles of pipes.
    kit.turned(DARK, [(-.42, .02), (-.40, .062), (1.46, .062), (1.48, .02)], (0, 0, .425), (0, 1, 0), 24)
    for index, y in enumerate(np.arange(-.36, 1.44, .06)):
        wide = .078 + .010 * (index % 4 == 0)
        kit.turned(STEEL if index % 4 == 0 else DARK, [(y - .012, .06), (y - .012, wide), (y + .012, wide), (y + .012, .06)], (0, 0, .425), (0, 1, 0), 24)
    rng = np.random.default_rng(640)
    for side in (-1, 1):
        for index in range(6):
            x, z = side * (.085 + .016 * index), .372 + .014 * index
            ys = np.linspace(-.40 + .05 * index, 1.45, 7)
            path = np.column_stack([x + rng.normal(0, .005, 7), ys, z + rng.normal(0, .006, 7)])
            kit.pipe((STEEL, DARK, RUST)[index % 3], path, (.013, .009, .011)[index % 3], 8, 3)
        for y in (-.20, .28, .74, 1.12):
            kit.block(DARK, (side * .05, y - .02, .355), (side * .185, y + .02, .46), .008)
        for y in (.05, .52, 1.32):
            kit.turned(STEEL, [(-.045, .0), (-.045, .038), (.045, .038), (.045, 0)], (side * .150, y, .40), (0, 1, 0), 18)
    hull = both([(1.50, .905, ((.20, .905), (.285, .88), (.275, .70), (.17, .53), (.03, .475))),
                 (2.10, .905, ((.20, .905), (.275, .88), (.265, .70), (.17, .53), (.03, .470))),
                 (2.48, .900, ((.13, .900), (.205, .88), (.195, .70), (.12, .55), (.03, .490))),
                 (2.79, .895, ((.06, .895), (.095, .88), (.090, .74), (.06, .68), (.02, .660)))])
    core(kit, hull, 1.51, 2.78, 0, 10)
    cap(kit, hull, 1.512, FORE)
    cap(kit, hull, 2.778, (0, 1, 0))
    for sign, pairs in ((1, ((6, 8), (8, 9), (9, 10))), (-1, ((2, 4), (1, 2), (0, 1)))):
        plated(kit, hull, DARK, (1.50, 1.92, 2.38, 2.79), pairs,
               lambda k0, k1: (sign, 0, {8: -.1, 9: -.8, 10: -3, 4: -.1, 2: -.8, 1: -3}[k1]), .005, .02, 'ds_steel_edge')
    for side in (-1, 1):
        kit.turned(STEEL, [(-.006, .030), (.006, .030), (.010, .022), (.010, .0)], (side * .279, 1.66, .60 + .05), (side, 0, -.3), 20)
        for index in range(4):
            kit.block(BLACK, (side * .262, 1.76 + .035 * index, .68), (side * .290, 1.778 + .035 * index, .78), .003)
        kit.pipe(RUST, [(side * .283, 1.54, .845), (side * .288, 1.90, .845), (side * .262, 2.25, .845), (side * .19, 2.55, .845)], .012, 8)
        # Two thin red vanes on each side.
        for z in (.782, .702):
            ys = np.linspace(1.51, 3.05, 12)
            wide = np.interp(ys, (1.5, 2.1, 2.5, 3.05), (.325, .322, .235, .135))
            inside = np.interp(ys, (1.5, 2.1, 2.5, 2.8, 3.05), (.25, .24, .17, .07, .06))
            grid = np.stack([np.column_stack([side * inside, ys, np.full(12, z + .014)]),
                             np.column_stack([side * wide, ys, np.full(12, z + .014)])], 1)
            kit.plate(RED, grid, UP, .0, .004, .012)
            kit.plate(RED, grid - [0, 0, .028], (0, 0, -1), .0, .004, .012)
        kit.turned(STEEL, [(2.76, .030), (2.76, .040), (2.92, .036), (2.92, .028)], (side * .042, 0, .80), (0, 1, 0), 20)
        kit.turned(HEAT, [(2.92, .028), (2.80, .020), (2.79, 0)], (side * .042, 0, .80), (0, 1, 0), 20)


def body(kit):
    """The red shell in front of and behind the seat, and the pointed tail."""
    front = both([(-.72, .905, ((.09, .900), (.135, .86), (.140, .70))), (-.55, .945, ((.10, .940), (.158, .88), (.165, .62))),
                  (-.25, 1.035, ((.12, 1.02), (.215, .92), (.215, .62))), (.00, 1.10, ((.14, 1.08), (.235, .95), (.235, .60))),
                  (.16, 1.08, ((.14, 1.06), (.235, .94), (.238, .57)))])
    rear = both([(1.26, 1.13, ((.13, 1.125), (.230, 1.03), (.235, .80))), (1.69, 1.14, ((.18, 1.13), (.300, 1.03), (.305, .87)))])
    tail = both([(1.75, 1.135, ((.20, 1.13), (.315, 1.0), (.315, .915))), (2.10, 1.12, ((.19, 1.11), (.300, .99), (.300, .912))),
                 (2.70, 1.04, ((.11, 1.03), (.185, .95), (.185, .902))), (3.10, .965, ((.05, .955), (.080, .93), (.080, .902))),
                 (3.34, .918, ((.008, .916), (.015, .912), (.015, .905)))])
    way = lambda k0, k1: (0, 0, 1) if (k0, k1) == (2, 4) else (np.sign(k0 + k1 - 6) or 0, 0, .5)
    parts = ((2, 4), (4, 5), (1, 2), (5, 6), (0, 1))
    for hull, ys in ((front, (-.72, -.27, .16)), (rear, (1.26, 1.69)), (tail, (1.75, 2.02, 2.86, 3.34))):
        core(kit, hull, ys[0], ys[-1], 0, 6)
        plated(kit, hull, RED, ys, parts, way)
    cap(kit, tail, 1.752, FORE)
    cap(kit, rear, 1.688, (0, 1, 0))
    cap(kit, front, .158, (0, 1, 0))
    cap(kit, front, -.718, FORE)
    # Vents, raised plates and bolts.
    kit.louvres(RED, front.line(-.50, np.linspace(2.55, 3.45, 3)) + [0, 0, .006], front.line(-.34, np.linspace(2.55, 3.45, 3)) + [0, 0, .006], 5, UP, .03)
    kit.turned(DARK, [(0, .036), (.010, .036), (.014, .028), (.014, 0)], front.line(-.27, [3])[0] + [0, .02, .002], (0, -.3, 1), 24)
    kit.plate(RED, tail.patch(2.05, 2.83, 2.25, 3.75, 5, .1) + [0, 0, .012], UP, .0, .010, .03)
    for side in (-1, 1):
        k = lambda v: [3 + side * v]
        for index in range(4):
            y = 2.27 + .035 * index
            kit.block(BLACK, tail.line(y, k(1.35))[0] - [.012, .008, .025], tail.line(y, k(1.35))[0] + [.012, .008, .025], .003)
        kit.bolts(STEEL, [hull.line(y, k(v))[0] for hull, ys in ((front, (-.66, -.31, -.22, .11)), (rear, (1.31, 1.64)), (tail, (1.80, 1.97, 2.91)))
                          for y in ys for v in (1.45, 2.5)], (side, 0, .5), .008)
        kit.plate(RED, rear.patch(1.42, 1.63, *sorted((3 + side * 1.15, 3 + side * 1.85)), 3, .08) + [side * .008, 0, .006], (side, 0, .6), .0, .006, .02)
        # The narrow waist beside the seat.
        skirt = Hull((.15, .35, .60, 1.00, 1.16, 1.27),
                     [[(side * x, z) for x, z in ring] for ring in (
                         [(.225, .95), (.237, .80), (.238, .57)], [(.200, .87), (.222, .76), (.225, .55)], [(.187, .845), (.207, .72), (.207, .55)],
                         [(.200, .85), (.216, .75), (.216, .62)], [(.208, .95), (.225, .80), (.222, .68)], [(.215, 1.10), (.235, .93), (.235, .79)])])
        core(kit, skirt, .15, 1.27, 0, 2, middle=(0, .75))
        plated(kit, skirt, RED, (.15, .42, 1.02, 1.27), ((0, 1), (1, 2)), lambda k0, k1: (side, 0, 0))
        rim = [skirt.line(y, [0])[0] + [-side * .012, 0, .002] for y in np.linspace(.16, 1.26, 12)]
        kit.pipe(DARK, rim, .012, 8, 3)
        kit.bolts(STEEL, [skirt.line(y, [v])[0] for y in (.19, .38, .46, .98, 1.06, 1.23) for v in (.25, 1.8)], (side, 0, 0), .007)
    # The dark gap behind the seat, with pipes in it.
    for turn in np.linspace(-1.2, 1.2, 9):
        kit.pipe(STEEL, [(np.sin(turn) * .24, 1.67, .93 + np.cos(turn) * .17), (np.sin(turn) * .24, 1.77, .93 + np.cos(turn) * .17)], .012, 8)
    kit.block(DARK, (-.19, .14, .56), (.19, 1.28, .80), .02)


def saddle(kit):
    kit.cushion(HIDE, (0, .62, .838), (.182, .36, .052), tilt(1.5, 0), .5, 24)
    kit.cushion(HIDE, (0, 1.045, .885), (.176, .12, .055), tilt(28, 0), .55, 20)
    kit.cushion(HIDE, (0, 1.205, 1.015), (.166, .055, .135), tilt(-32, 0), .5, 20)
    for y in (.42, .62, .82):
        kit.pipe(BLACK, [(-.165, y, .872), (-.09, y, .888), (.09, y, .888), (.165, y, .872)], .005, 6, 4)
    kit.block(DARK, (-.17, .15, .78), (.17, .30, .93), .02)
    panel_of_instruments(kit, -.115, .115, .205, .965, 1.055, 35, 77)
    for x in (-.10, .10):
        kit.pipe(STEEL, [(x, .20, .86), (x * .8, .19, 1.00)], .012, 8)


def handles():
    kit = Kit(645)
    for side in (-1, 1):
        kit.pipe(DARK, [(0, .10, 1.050), (side * .09, .105, 1.062), (side * .20, .15, 1.075), (side * .335, .24, 1.092)], .014, 12)
        kit.pipe(HIDE, [(side * .235, .173, 1.080), (side * .335, .24, 1.092)], .021, 14)
        for t in (.0, .25, .5, .75, 1):
            at = np.array([side * .235, .173, 1.080]) * (1 - t) + np.array([side * .335, .24, 1.092]) * t
            kit.turned(BLACK, [(-.004, .02), (-.004, .025), (.004, .025), (.004, .02)], at, (side * .10, .067, .012), 14)
        kit.pipe(STEEL, [(side * .205, .13, 1.078), (side * .27, .155, 1.088), (side * .325, .20, 1.098)], .006, 8)
        kit.block(BLACK, (side * .185, .125, 1.055), (side * .225, .175, 1.098), .008)
    kit.block(STEEL, (-.045, .075, 1.030), (.045, .130, 1.075), .010)
    return kit


def pedal(side):
    kit = Kit(646)
    kit.pipe(RUST, [(side * .12, 1.41, .600), (side * .515, 1.41, .600)], .018, 12)
    kit.turned(STEEL, [(-.03, .0), (-.03, .045), (.02, .045), (.03, .03), (.03, 0)], (side * .20, 1.41, .60), (1, 0, 0), 20)
    turn = tilt(-38, 0)
    middle = np.array([side * .405, 1.41, .590])
    for index in range(6):
        y = 1.41 - .105 + .042 * index
        kit.block(DARK, (side * .305, y - .014, .572), (side * .505, y + .014, .612), .006, turn, middle)
    for x in (.315, .495):
        kit.block(STEEL, (side * x - .008, 1.295, .566), (side * x + .008, 1.525, .600), .004, turn, middle)
    return kit


def screen():
    """The curved windscreen in front of the handles."""
    kit = Kit(647)
    t, a = np.linspace(0, 1, 7), np.linspace(-1, 1, 15)
    at = lambda values: smooth_curve((0, .45, 1), values, t)[:, None]
    grid = np.stack([a * at((.120, .175, .185)), np.repeat((-.02 + .27 * t)[:, None], 15, 1) + .02 * a ** 2 * t[:, None],
                     at((1.110, 1.165, 1.208)) - np.abs(a) ** 2.2 * at((.020, .065, .070))], -1)
    pane(kit, grid, UP)
    for row in (grid[0], grid[-1]):
        kit.pipe(DARK, row, .006, 8, 2)
    for column in (0, -1):
        kit.pipe(DARK, grid[:, column], .006, 8, 2)
    return kit


def furniture(at, place, model='plc_swpbike1'):
    """The entry for a room file. `at` holds the place of each bike, and
    `place` is the room's own offset."""
    names, paint = MODELS[model]
    half, whole = Kit(641), Kit(642)
    pod(half)
    engine(whole)
    body(whole)
    saddle(whole)
    kits = dict(main=whole.merge(half.mirrored()), handles=handles(), pedl=pedal(-1), pedr=pedal(1), screen=screen())
    parts = {names[part]: dict(triangles=TRIANGLES[part], surfaces=[s | dict(texture=s['texture'].replace(RED, paint)) for s in kit.surfaces(GLOW)])
             for part, kit in kits.items()}
    print(model, sum(len(s['indices']) // 3 for part in parts.values() for s in part['surfaces']), 'triangles', flush=True)
    return dict(template='swpbike003', anchors=[(np.array(one) - place).round(4).tolist() for one in at], rig=dict(model=model, parts=parts))
