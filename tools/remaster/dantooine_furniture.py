"""The footlocker, locker, computer panel and power conductor of the game's
shared models, and the glowing displays on desks and canisters.

Every movable part keeps its node, so the game's own animations still open the
locker and the footlocker. The panel's screen and the conductor's lens are
animated pictures, and they stay the original's. Lengths are metres.
"""
import re

import numpy as np

from dantooine_fittings import BLACK, DARK, SPOT, STEEL, moved
from hardware import Kit, unit

CASE, TALL = 'dr_case', 'dr_locker'
KEYS, CHART, BLUE, CYAN, AMBER = 'dr_keys', 'dr_chart', 'dr_signblue', 'dr_signcyan', 'dr_signamber'
GLOW = {KEYS: (1.5, 1.5, 1.5), CHART: (1.05, 1.05, 1.05), BLUE: (.9, .9, .9), CYAN: (1.5, 1.5, 1.5), AMBER: (1.4, 1.4, 1.4), SPOT: (1.6, 1.6, 1.6)}
# The engine makes a lamp of every glowing part, however weak. The locks of
# these models would light up the floor, so they do not glow.
UNLIT = ('plc_footlker', 'plc_lockerlg')
DISPLAYS = {'lma_lite01': KEYS, 'lma_scren01': CHART}
# How the names of the templates start.
TEMPLATES = dict(footlker='plc_footlker', lockerlg='plc_lockerlg', comppnl='plc_comppnl', plc_pwrcond='plc_pwrcond')
# How many triangles the original's parts have.
MODELS = dict(plc_footlker=dict(box18=52, mesh03=28), plc_lockerlg=dict(box27=30, mesh08=44),
              plc_comppnl=dict(computer_panel=366, screens01=108),
              plc_pwrcond=dict(cylinder109=88, object130=64, object131=16, object132=16))


def solid(kit, skin, front, back, bevel=.006):
    """A body between two four-cornered faces. Corners run left to right in
    two rows, the lower row first."""
    front, back = np.asarray(front, 'f8').reshape(2, 2, 3), np.asarray(back, 'f8').reshape(2, 2, 3)
    middle = (front.mean((0, 1)) + back.mean((0, 1))) / 2
    lip = lambda face: face + (face.mean((0, 1)) - face) * np.minimum(1, bevel / np.linalg.norm(face - face.mean((0, 1)), axis=-1, keepdims=True))
    step = lambda face, other: face + unit(other - face) * bevel
    rings = [lip(front), step(front, back), step(back, front), lip(back)]
    around = [np.array([f[0, 0], f[0, 1], f[1, 1], f[1, 0]]) for f in rings]
    quads = [around[0][[0, 1, 3, 2]], around[-1][[0, 1, 3, 2]]]
    quads += [np.array([a[i], a[(i + 1) % 4], b[i], b[(i + 1) % 4]]) for a, b in zip(around, around[1:]) for i in range(4)]
    for quad in quads:
        way = np.cross(quad[1] - quad[0], quad[2] - quad[0])
        way = unit(way * np.sign(way @ (quad.mean(0) - middle)))
        kit.grid(skin, quad.reshape(2, 2, 3), np.tile(way, (2, 2, 1)))


def extruded(kit, skin, profile, x0, x1):
    """A flat outline in y and z, made solid from x0 to x1."""
    ring = np.asarray(profile, 'f8')
    middle = ring.mean(0)
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        way = np.array([0, b[1] - a[1], a[0] - b[0]])
        way = unit(way * np.sign(way[1:] @ ((a + b) / 2 - middle)))
        kit.grid(skin, np.array([[(x0, *a), (x1, *a)], [(x0, *b), (x1, *b)]]), np.tile(way, (2, 2, 1)))
    count = len(ring)
    for x, way in ((x0, -1), (x1, 1)):
        points = np.column_stack([np.full(count + 1, x), np.concatenate([ring, middle[None]])])
        kit.add(skin, points, np.tile([way, 0., 0], (count + 1, 1)), [(i, (i + 1) % count, count) for i in range(count)])


def frame(kit, skin, x0, x1, y0, y1, low, high, wide, bevel=.002):
    """Four bars round an opening. The third axis is the height."""
    for a, b, c, d in ((x0 - wide, x1 + wide, y0 - wide, y0), (x0 - wide, x1 + wide, y1, y1 + wide), (x0 - wide, x0, y0, y1), (x1, x1 + wide, y0, y1)):
        kit.block(skin, (a, c, low), (b, d, high), bevel)


def footlocker():
    base, lid = Kit(31), Kit(32)
    base.block(CASE, (-.284, -.584, .012), (.284, .584, .052), .008)
    base.block(DARK, (-.258, -.552, .050), (.258, .552, .058), .002)
    for side in (-1, 1):
        base.block(CASE, *sorted(((side * .300, -.600, .030), (side * .262, .600, .322))), .010)
        base.block(CASE, *sorted(((-.270, side * .600, .030), (.270, side * .562, .322))), .010)
        base.block(DARK, *sorted(((-.27, side * .40, .0), (.27, side * .50, .034))), .005)
        base.block(BLACK, *sorted(((side * .294, -.590, .318), (side * .268, .590, .330))), .003)
        base.block(BLACK, *sorted(((-.268, side * .594, .318), (.268, side * .568, .330))), .003)
        # A folding handle in a steel tray at each end.
        base.block(DARK, *sorted(((-.115, side * .596, .175), (.115, side * .602, .255))), .002)
        base.pipe(STEEL, [(-.085, side * .600, .235), (-.085, side * .6035, .200), (.085, side * .6035, .200), (.085, side * .600, .235)], .006, 8, 3)
        for y in (.120, .300, .480):
            # Ribs pressed into the long sides, each with a foot below it.
            for x in (-1, 1):
                base.block(CASE, *sorted(((x * .296, side * y - .030, .070), (x * .305, side * y + .030, .225))), .004)
                base.block(DARK, *sorted(((x * .290, side * y - .020, .008), (x * .304, side * y + .020, .046))), .003)
    for z in (.058, .240):
        for x in (-1, 1):
            base.block(DARK, *sorted(((x * .298, -.592, z), (x * .3012, .592, z + .004))), .0005)
    base.block(STEEL, (-.308, -.118, .200), (-.296, .118, .322), .004)
    base.block(BLACK, (-.3105, -.098, .215), (-.306, .098, .300), .002)
    for row in range(3):
        for column in range(6):
            y = -.075 + column * .030
            skin = CYAN if (row, column) in ((0, 1), (2, 4), (1, 5)) else BLUE if (row + column) % 3 == 0 else DARK
            base.block(skin, (-.3125, y - .011, .226 + row * .024), (-.3095, y + .011, .241 + row * .024), .001)
    lid.block(CASE, (-.300, -.600, .336), (.300, .600, .385), .009)
    lid.block(DARK, (-.262, -.555, .326), (.262, .555, .340), .003)
    lid.block(STEEL, (-.3085, -.080, .328), (-.298, .080, .372), .003)
    for side in (-1, 1):
        lid.block(CASE, *sorted(((-.215, side * .020, .383), (.215, side * .245, .3925))), .004)
        lid.block(DARK, *sorted(((-.175, side * .045, .3915), (.175, side * .052, .3935))), .0005)
        lid.block(CASE, *sorted(((-.255, side * .300, .383), (.255, side * .570, .390))), .004)
        lid.pipe(STEEL, [(.300, side * .30, .333), (.300, side * .46, .333)], .008, 10, 1)
        for x in (-.200, .200):
            for y in (.500, .545):
                lid.block(DARK, *sorted(((x - .026, side * y - .007, .3885), (x + .026, side * y + .007, .3915))), .001)
        lid.bolts(STEEL, [(x, side * y, .390) for x in (-.235, .235) for y in (.320, .550)], (0, 0, 1), .007)
    return dict(box18=base, mesh03=lid)


def locker():
    body, leaf = Kit(33), Kit(34)
    for low, high in (((-.176, -.211, .0), (.169, -.176, 1.948)), ((-.176, .201, .0), (.169, .236, 1.948)), ((.150, -.180, .0), (.169, .205, 1.948)),
                      ((-.176, -.180, .0), (.155, .205, .094)), ((-.176, -.180, 1.907), (.155, .205, 1.948)), ((-.122, -.180, 1.384), (.155, .205, 1.411))):
        body.block(TALL, low, high, .006)
    for y in (-.2115, .2365):
        for z in (.25, .95, 1.65):
            body.block(TALL, (-.13, y - .003, z - .14), (.12, y + .003, z + .14), .002)
    body.block(DARK, (-.178, -.150, .020), (-.174, .175, .075), .002)
    for z in (.40, 1.00, 1.60):
        body.pipe(STEEL, [(-.172, .199, z - .05), (-.172, .199, z + .05)], .007, 10, 1)
    # The leaf has a raised field between its louvres and its keypad.
    leaf.block(TALL, (-.164, -.173, .098), (-.143, .196, 1.903), .004)
    leaf.block(TALL, (-.170, -.140, 1.09), (-.162, .160, 1.42), .004)
    leaf.block(TALL, (-.170, -.140, .150), (-.162, .160, .760), .004)
    for low, high in ((1.50, 1.82), (.24, .42)):
        leaf.block(BLACK, (-.1655, -.080, low), (-.1635, .100, high), .0005)
        count = int(round((high - low) / .036))
        for k in range(count):
            z = low + (k + .5) * (high - low) / count
            leaf.block(TALL, (-.176, -.080, z - .011), (-.164, .100, z + .004), .003)
        leaf.block(TALL, (-.174, -.092, low - .010), (-.163, -.080, high + .010), .002)
        leaf.block(TALL, (-.174, .100, low - .010), (-.163, .112, high + .010), .002)
    leaf.block(STEEL, (-.173, -.140, .815), (-.163, -.035, 1.015), .003)
    leaf.block(BLACK, (-.1745, -.132, .825), (-.172, -.043, 1.005), .001)
    for row in range(4):
        for column in range(3):
            y, z = -.114 + column * .0265, .845 + row * .034
            leaf.block(CYAN if (row, column) == (3, 0) else STEEL, (-.178, y - .009, z - .011), (-.174, y + .009, z + .011), .002)
    leaf.block(AMBER, (-.1765, -.123, .978), (-.174, -.052, .994), .001)
    leaf.pipe(STEEL, [(-.163, -.005, .80), (-.186, -.005, .82), (-.186, -.005, 1.01), (-.163, -.005, 1.03)], .008, 10, 4)
    leaf.bolts(STEEL, [(-.164, y, z) for y in (-.155, .178) for z in np.arange(.16, 1.88, .215)], (-1, 0, 0), .006)
    return dict(box27=body, mesh08=leaf)


def on(kit, face, s0, s1, t0, t1, skin, low, high, bevel=.002):
    """A raised plate on a four-cornered face, placed by shares of its width
    and height."""
    face = np.asarray(face, 'f8').reshape(2, 2, 3)
    out = unit(np.cross(face[0, 1] - face[0, 0], face[1, 0] - face[0, 0]))
    at = lambda s, t: (face[0, 0] * (1 - s) + face[0, 1] * s) * (1 - t) + (face[1, 0] * (1 - s) + face[1, 1] * s) * t
    corners = np.array([[at(s0, t0), at(s1, t0)], [at(s0, t1), at(s1, t1)]])
    solid(kit, skin, corners + out * high, corners + out * low, bevel)


def panel():
    post, keys = Kit(35), Kit(36)
    # The foot leans forward at the top to carry the desk.
    side = [(.024, 0), (.030, .800), (.030, .870), (.080, .955), (.150, 1.120), (.300, 1.160), (.286, .865), (.270, .619), (.288, 0)]
    core = [(.058, 0), (.058, .800), (.075, .900), (.150, 1.100), (.270, 1.120), (.262, .865), (.250, .619), (.266, 0)]
    extruded(post, CASE, side, -.145, -.080)
    extruded(post, CASE, side, .048, .113)
    extruded(post, DARK, core, -.082, .050)
    post.block(DARK, (-.158, .010, 0), (.126, .300, .030), .008)
    for x in (-.1455, .1135):
        for z0, z1 in ((.08, .36), (.42, .60)):
            post.block(CASE, (x - .003, .085, z0), (x + .003, .235, z1), .002)
        for k in range(7):
            post.block(BLACK, (x - .002, .100, .655 + k * .022), (x + .002, .225, .664 + k * .022), .0005)
    post.block(CASE, (-.074, .046, .050), (.042, .060, .380), .005)
    for z in (.12, .20, .28):
        post.block(DARK, (-.050, .044, z), (.018, .048, z + .035), .002)
    # The column of switches on the foot.
    keys.block(BLACK, (-.074, .050, .410), (.042, .062, .785), .003)
    for z in (.715, .625):
        keys.turned(STEEL, [(0, .034), (.008, .034), (.010, .028)], (-.016, .052, z), (0, -1, 0), 6)
        keys.turned(DARK, [(.008, .022), (.020, .020), (.022, .012), (.014, .010), (.014, 0)], (-.016, .052, z), (0, -1, 0), 24)
    for row in range(4):
        for column in range(3):
            lit = (row * 5 + column * 3) % 4 != 1
            keys.block(AMBER if lit else DARK, (-.062 + column * .033, .046, .435 + row * .030), (-.034 + column * .033, .052, .457 + row * .030), .002)
    # The desk lies back by 35 degrees. Here x runs to the right, y up the
    # desk and z out of it. Its animated screen lies 10 millimetres deep, and
    # the strip of lights below it 4 millimetres deep.
    up, out = np.array([0, .574, .819]), np.array([0, -.819, .574])
    turn, zero = np.stack([[1., 0, 0], up, out], 1), up * 1.0967 + out * .5829
    desk, more = Kit(37), Kit(38)
    desk.block(CASE, (-.288, -.230, -.098), (.304, .230, -.020), .010)
    desk.block(BLACK, (-.275, -.232, -.021), (.140, .100, -.013), .001)
    for low, high in (((-.288, -.230, -.024), (-.265, .230, .006)), ((-.288, -.158, -.024), (.150, -.098, .006)), ((-.288, .083, -.024), (.150, .230, .006)),
                      ((-.268, -.105, -.024), (-.249, .090, .006)), ((.116, -.105, -.024), (.150, .090, .006)), ((.132, -.230, -.024), (.150, -.150, .006))):
        desk.block(CASE, low, high, .004)
    desk.block(CASE, (.156, -.222, -.024), (.300, .222, -.002), .005)
    frame(more, STEEL, -.245, .112, -.0926, .0775, -.012, .008, .005)
    more.block(DARK, (-.262, .104, .004), (-.060, .206, .008), .002)
    for k in range(13):
        more.block(CASE, (-.254 + k * .0148, .110, .007), (-.246 + k * .0148, .200, .012), .002)
    more.block(BLACK, (-.046, .104, .004), (.044, .206, .008), .002)
    for row in range(3):
        for column in range(3):
            more.block((STEEL, CASE, STEEL)[column], (-.040 + column * .0285, .112 + row * .031, .007), (-.018 + column * .0285, .136 + row * .031, .013), .002)
    more.block(BLACK, (.056, .104, .004), (.138, .206, .008), .002)
    more.block(BLUE, (.063, .160, .007), (.131, .198, .009), .0005)
    more.block(CYAN, (.070, .176, .0088), (.112, .180, .0096), .0002)
    for x in (.063, .099):
        more.block(DARK, (x, .112, .007), (x + .032, .150, .012), .003)
    for low, high, rows in ((.110, .205, 3), (-.005, .092, 3), (-.200, -.028, 6)):
        more.block(BLACK, (.180, low, -.004), (.276, high, .001), .002)
        for row in range(rows):
            y = low + (row + .5) * (high - low) / rows
            for column in range(3):
                skin = AMBER if (row * 7 + column * 5 + rows) % 9 == 0 else CYAN if (row * 5 + column) % 11 == 3 else STEEL
                more.block(skin, (.187 + column * .029, y - .010, 0), (.211 + column * .029, y + .010, .005), .002)
    more.bolts(STEEL, [(x, y, .005) for x in (-.277, .142) for y in (-.215, -.128, .216)], (0, 0, 1), .005)
    post.merge(moved(desk, turn, zero))
    keys.merge(moved(more, turn, zero))
    # Two wings at each side. Their near ends sit lower than the desk.
    middle = .0063
    front = np.array([[(.325, -.012, 1.030), (.479, .001, 1.075), (.813, -.023, 1.173)], [(.325, .274, 1.439), (.479, .236, 1.411), (.813, .146, 1.415)]])
    back = np.array([[(.348, .092, .957), (.497, .087, 1.015), (.845, .003, 1.144)], [(.348, .379, 1.366), (.497, .322, 1.351), (.845, .172, 1.386)]])
    for side_ in (-1, 1):
        flip = (lambda a: a * [side_, 1, 1] + [middle, 0, 0])
        for k in range(2):
            order = [0, 1] if side_ > 0 else [1, 0]
            face, rear = (flip(a[:, k:k + 2])[:, order] for a in (front, back))
            solid(post, CASE, face, rear, .008)
            for t0, t1 in ((.09, .47), (.53, .91)):
                on(keys, face, .12, .88, t0, t1, BLACK, -.004, .003)
                on(keys, face, .085, .12, t0 - .02, t1 + .02, STEEL, -.004, .005)
                on(keys, face, .88, .915, t0 - .02, t1 + .02, STEEL, -.004, .005)
                near = t0 > .5
                low = t0 + .02 if near else t1 - .16
                on(keys, face, .14, .86, low, low + .14, BLUE, .001, .004, .0005)
                if k:
                    a, b, c, d = .30, .70, low + .035, low + .105
                    for bar in ((a, b, c, c + .018), (a, b, d - .018, d), (a, a + .035, c, d), (b - .035, b, c, d)):
                        on(keys, face, *bar, CYAN, .003, .005, .0003)
                else:
                    inner = (.62, .74) if side_ < 0 else (.26, .38)
                    far = t1 - .04 if near else t0 + .04
                    on(keys, face, *inner, *sorted((far, low + .07)), CYAN, .003, .005, .0003)
                    on(keys, face, *((.36, .74) if side_ < 0 else (.26, .64)), low + .045, low + .095, CYAN, .003, .005, .0003)
                rest = (low + .18, t1 - .03) if near else (t0 + .03, low - .04)
                if k:
                    for row in range(2):
                        for column in range(8):
                            s, step = .17 + column * .085, (rest[1] - rest[0]) / 2
                            lit = (column * 3 + row * 5 + k) % 7
                            on(keys, face, s, s + .060, rest[0] + row * step + .01, rest[0] + (row + 1) * step - .01, AMBER if lit == 0 else CYAN if lit == 4 else DARK, .001, .007, .0015)
            on(post, face, .02, .98, .485, .515, DARK, -.002, .002, .0005)
    # The arms between the desk and the wings.
    for side_ in (-1, 1):
        for z in (1.08, 1.28):
            y = .11 + (z - 1.) * .62
            post.pipe(STEEL, [(middle + side_ * .27, y, z), (middle + side_ * .36, y, z)], .016, 12, 1)
    return dict(computer_panel=post, screens01=keys)


def conductor():
    """Two thick pipes that meet in a bridge, with two thin ones below it."""
    foot, bridge, thin, wide = Kit(39), Kit(40), Kit(41), Kit(42)
    y, r = -.020, .121

    def leg(kit, x, way):
        bend = [(x + way * .159 * (1 - np.cos(a)), y, .466 + .159 * np.sin(a)) for a in np.linspace(0, np.pi / 2, 9)]
        kit.pipe(CASE, [(x, y, 0), (x, y, .25)], r, 32, 1)
        kit.pipe(CASE, [(x, y, .24), *bend], r, 32, 2)
        kit.turned(DARK, [(0, .125), (.030, .125), (.036, .119)], (x, y, 0), (0, 0, 1), 32)
        kit.turned(STEEL, [(-.012, .118), (-.010, .1245), (.010, .1245), (.012, .118)], (x, y, .440), (0, 0, 1), 32)
        for z in (.120, .260):
            kit.turned(DARK, [(-.006, .118), (-.005, .1228), (.005, .1228), (.006, .118)], (x, y, z), (0, 0, 1), 32)
        kit.turned(AMBER, [(-.005, .118), (-.004, .1225), (.004, .1225), (.005, .118)], (x, y, .350), (0, 0, 1), 32)
        for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
            out = np.array([np.cos(a), np.sin(a), 0])
            kit.bolts(STEEL, [np.array([x, y, .190]) + out * .120], out, .007)
    leg(foot, -.512, 1)
    leg(bridge, .510, -1)
    bridge.pipe(CASE, [(-.356, y, .625), (.354, y, .625)], r, 32, 1)
    for x in (-.340, .010, .340):
        bridge.turned(STEEL, [(-.014, .118), (-.012, .1255), (.012, .1255), (.014, .118)], (x, y, .625), (1, 0, 0), 32)
    # A small screen looks out on each side of the bridge.
    for way in (-1, 1):
        lean = np.deg2rad(48)
        out = np.array([0, way * np.cos(lean), np.sin(lean)])
        right = np.array([-way, 0., 0])
        turn = np.stack([right, np.cross(out, right), out], 1)
        face = Kit(43)
        face.block(DARK, (-.130, -.062, -.030), (.130, .062, .010), .006)
        frame(face, STEEL, -.118, .030, -.048, .048, .006, .014, .004)
        face.block(BLUE, (-.118, -.048, .006), (.030, .048, .0105), .0005)
        for a, b, c, d in ((-.100, -.040, .022, .030), (-.048, -.040, -.028, .030), (-.048, .012, -.034, -.026), (-.100, -.080, -.030, -.012)):
            face.block(CYAN, (a, c, .010), (b, d, .0112), .0002)
        for row in range(3):
            for column in range(3):
                lit = (row * 3 + column) % 4 == 0
                face.block(AMBER if lit else STEEL, (.046 + column * .026, -.046 + row * .033, .009), (.066 + column * .026, -.022 + row * .033, .015), .002)
        bridge.merge(moved(face, turn, np.array([.180, y, .625]) + out * .118))
    for kit, x, radius in ((thin, -.175, .029), (wide, .026, .058)):
        kit.pipe(STEEL if radius < .04 else CASE, [(x, y, 0), (x, y, .56)], radius, 20, 1)
        for z in (.0, .20, .48):
            kit.turned(DARK, [(0, radius * 1.05), (.002, radius * 1.18), (.028, radius * 1.18), (.030, radius * 1.05)], (x, y, z), (0, 0, 1), 20)
    return dict(cylinder109=bridge, object130=foot, object131=thin, object132=wide)


def placed(git):
    """The places of the lockers, the panel and the conductors, by template."""
    found = {}
    text = git.read_text()
    for name, rest in re.findall(r'TemplateResRef: resref "([^"]+)"(.*?)(?=TemplateResRef|\Z)', text[text.index('Placeable List'):], re.S):
        model = next((model for start, model in TEMPLATES.items() if name.startswith(start)), None)
        if model:
            at = [float(re.search(rf'\b{axis}: float (\S+)', rest)[1]) for axis in 'XYZ']
            found.setdefault(name, (model, []))[1].append(at)
    return found


def furniture(places, place):
    """The entries for a room file. `places` holds the model and the places of
    every template, and `place` is the room's own offset."""
    made = {}
    wanted = {model for model, _ in places.values()}
    for model, build in (('plc_footlker', footlocker), ('plc_lockerlg', locker), ('plc_comppnl', panel), ('plc_pwrcond', conductor)):
        if model not in wanted:
            continue
        glow = {} if model in UNLIT else GLOW
        parts = {node: dict(triangles=MODELS[model][node], surfaces=kit.surfaces(glow)) for node, kit in build().items()}
        made[model] = dict(model=model, parts=parts)
        print(model, sum(len(s['indices']) // 3 for part in parts.values() for s in part['surfaces']), 'triangles', flush=True)
    return [dict(template=name, anchors=[(np.array(at) - place).round(4).tolist() for at in spots], rig=made[model])
            for name, (model, spots) in places.items()]


def display(mesh, faces):
    """A framed display in the place of one flat glowing picture."""
    corner, uv = mesh['points'][faces].reshape(-1, 3), mesh['uv'][faces].reshape(-1, 2)
    spread, *_ = np.linalg.lstsq(np.column_stack([uv, np.ones(len(uv))]), corner, rcond=None)
    low, high = uv.min(0), uv.max(0)
    at = lambda u, v: np.array([u, v, 1]) @ spread
    a, b, c = at(low[0], low[1]), at(high[0], low[1]), at(low[0], high[1])
    right, up = unit(b - a), unit(c - a)
    way = np.cross(corner[1] - corner[0], corner[2] - corner[0])
    out = unit(way)
    wide, tall = np.linalg.norm(b - a), np.linalg.norm(c - a)
    kit = Kit(int(abs(a.sum()) * 1000) % 9999)
    local = Kit(1)
    local.block(BLACK, (.002, .002, -.006), (wide - .002, tall - .002, .0055), .0005)
    frame(local, DARK, .006, wide - .006, .006, tall - .006, -.004, .012, .010, .003)
    turn = np.stack([right, up, out], 1)
    kit.merge(moved(local, turn, a))
    glass = np.array([[a + right * .006 + up * .006, b - right * .006 + up * .006], [c + right * .006 - up * .006, b + c - a - right * .006 - up * .006]]) + out * .0065
    share = np.array([.006 / wide, .006 / tall]) * (high - low)
    lo, hi = low + share, high - share
    kit.grid(DISPLAYS[mesh['texture']], glass, np.tile(out, (2, 2, 1)), np.array([[(lo[0], lo[1]), (hi[0], lo[1])], [(lo[0], hi[1]), (hi[0], hi[1])]]))
    return kit


def drawers(corner):
    """Drawers and a vent on the upright front of a desk."""
    points = corner.reshape(-1, 3)
    low, high = points.min(0), points.max(0)
    out = unit(np.cross(corner[0, 1] - corner[0, 0], corner[0, 2] - corner[0, 0]))
    up = np.array([0, 0, 1.])
    right = np.cross(up, out)
    long = abs((high - low) @ right)
    start = (low + high) / 2 - right * long / 2
    start[2] = low[2]
    kit = Kit(int(abs(start.sum()) * 1000) % 9999)
    wide = (long - .16) / 3
    for k in range(3):
        x = .08 + k * wide
        if k == 1:
            kit.block(BLACK, (x + .03, .16, .002), (x + wide - .03, .49, .006), .001)
            for row in range(8):
                kit.block(STEEL, (x + .03, .168 + row * .040, .004), (x + wide - .03, .186 + row * .040, .018), .004)
            frame(kit, DARK, x + .03, x + wide - .03, .16, .49, .0, .020, .016, .004)
            continue
        for z in (.15, .33):
            kit.block(DARK, (x + .015, z, .0), (x + wide - .015, z + .170, .014), .005)
            kit.block(BLACK, (x + wide / 2 - .10, z + .105, .0125), (x + wide / 2 + .10, z + .140, .0150), .001)
            kit.pipe(STEEL, [(x + wide / 2 - .085, z + .122, .012), (x + wide / 2 - .075, z + .122, .030), (x + wide / 2 + .075, z + .122, .030), (x + wide / 2 + .085, z + .122, .012)], .006, 8, 3)
        kit.block(CYAN, (x + wide - .055, .345, .0135), (x + wide - .035, .352, .0155), .0005)
    return moved(kit, np.stack([right, up, out], 1), start)
