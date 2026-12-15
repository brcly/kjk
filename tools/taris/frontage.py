"""Street-level fixtures in the local coordinates of each Upper City frontage."""
from math import cos, sin, hypot, pi, tau
import district as d

# Animated ink in the unused material interval between the plaza sculpture
# and the apartment. The red component occupies just a fifth of a unit.
def projection(rgb):
    r, g, b = (v/255 for v in bytes.fromhex(rgb))
    return (-20.25 - .2*r, g, b)


lagoon = projection("49e8f5")
honey = projection("ffb954")
blush = projection("ff8275")
violet = projection("b394ff")
milk = projection("e2faff")
enamel = d.metal("132336")
jade = d.metal("21505a")
wine = d.metal("642836")
ivory = d.warm("dbbf91")
ink = (lagoon, honey, violet, blush)


def stroke(origin, depth, width, colour, path, both=False):
    """Bevel-free strokes on the plane in front of a projector."""
    x, z = origin
    for (a, b), (c, e) in zip(path, path[1:]):
        k = width * .5 / hypot(c-a, e-b)
        u, h = (b-e)*k, (c-a)*k
        d.quad(d.world(x+a-u, depth, z+b-h), d.world(x+c-u, depth, z+e-h),
               d.world(x+c+u, depth, z+e+h), d.world(x+a+u, depth, z+b+h),
               colour, both)


def arc(x, depth, z, radius, width, colour, start=0., end=tau, steps=48, both=False):
    def point(t, r):
        return d.world(x+r*cos(t), depth, z+r*sin(t))
    for j in range(steps):
        a = start + j*(end-start)/steps
        b = start + (j+1)*(end-start)/steps
        d.quad(point(a, radius), point(b, radius), point(b, radius-width),
               point(a, radius-width), colour, both)


def emblem(x, depth, z, r, trade):
    """An open luminous outline, readable from the opposite side of the plaza."""
    light = ink[trade]

    def draw(path, width=.084, colour=light, offset=0.):
        stroke((x, z), depth+offset, width*r, colour,
               [(a*r, b*r) for a, b in path], True)

    def ring(size, thick, colour, start=0., end=tau, offset=0.):
        arc(x, depth+offset, z, size*r, thick*r, colour, start, end, 48, True)

    ring(1., .049, light, .27, 4.47)
    ring(1., .049, light, 4.66, 6.08)
    ring(.88, .025, milk, 2.29, 3.62, .01)
    ring(.88, .025, milk, -.76, .83, .01)
    if trade == 0:
        # A turbine with a floating spindle.
        ring(.32, .122, milk, offset=.018)
        for i in range(6):
            a = tau*i/6
            draw([(s*cos(a+t), s*sin(a+t)) for s, t in
                  [(.43, 0), (.69, .24), (.66, .62)]], .109)
    elif trade == 1:
        # A footed bowl with two rising curls of steam.
        draw([(-.65, .02), (-.51, -.29), (-.26, -.46), (.26, -.46),
              (.51, -.29), (.65, .02), (-.65, .02)], .095)
        draw([(-.31, -.6), (.31, -.6)], .08, milk)
        for k in (-.19, .16):
            draw([(k+.06*sin(i*pi/5), .15+.043*i) for i in range(12)], .083, milk)
    elif trade == 2:
        ring(.54, .095, milk)
        draw([(.51, .43), (.75, .44), (.63, .24), (-.46, -.31),
              (-.75, -.36), (-.62, -.16), (-.5, -.1)], .104, light, .027)
        ring(.27, .055, light, 1.1, 2.94)
    else:
        draw([(0, .71), (.44, .19), (0, -.68), (-.44, .19), (0, .71)], .09)
        draw([(-.45, .19), (.45, .19)], .075, milk, .014)
        draw([(0, .69), (0, -.64)], .056, milk, .014)
        for side in (-1, 1):
            draw([(.54*side, -.23), (.71*side, .13)], .078)


# Original sign strokes, laid out on a four by five grid. Each trader uses
# the same alphabet, proportions and punctuation with a different name.
letters = (
    (((0, 0), (0, 4), (3, 4), (3, 2), (1.5, 2)), ((3, 1), (3, 0))),
    (((0, 4), (0, 2), (3, 2), (3, 0), (0, 0)), ((1.5, 4), (3, 4))),
    (((0, 0), (0, 3), (1, 4), (3, 4), (3, 0)), ((1.5, 3), (1.5, 1))),
    (((0, 4), (3, 4), (1.5, 2), (3, 0), (0, 0)),),
    (((0, 4), (0, 0), (3, 0), (3, 3)), ((1.5, 4), (1.5, 1.5))),
    (((0, 4), (3, 4), (3, 0)), ((0, 3), (0, 1), (1, 0))),
    (((0, 0), (3, 0), (3, 4), (0, 4), (0, 2), (1.5, 2)),),
    (((0, 0), (0, 4), (3, 1), (3, 4)),),
)


def lettering(x, depth, z, h, name, colour):
    unit = h/4
    for j, letter in enumerate(name):
        centre = x + (j-(len(name)-1)/2)*unit*5.35
        for path in letters[letter]:
            stroke((centre, z), depth, unit*.68, colour,
                   [((a-1.5)*unit, b*unit) for a, b in path])



def casing(x, z, radius):
    """A closed, chamfered brass case for the luminous medallion."""
    profile = ((1.267, radius-.009), (1.288, radius+.028), (1.421, radius+.028),
               (1.437, radius+.038), (1.47, radius+.038), (1.48, radius+.014))

    def point(i, depth, r):
        a = tau*i/48
        return d.world(x+r*cos(a), depth, z+r*sin(a))

    for (back, r), (front, s) in zip(profile, profile[1:]):
        for i in range(48):
            d.quad(point(i, back, r), point(i+1, back, r), point(i+1, front, s),
                   point(i, front, s), d.brass if back >= 1.421 else d.blue)
    for i in range(48):
        d.quad(point(i+1, *profile[0]), point(i, *profile[0]),
               d.world(x, 1.267, z), d.world(x, 1.267, z), d.frame)
    arc(x, 1.48, z, radius+.014, radius+.014, enamel)


def side_panel(width, light):
    """Order lists visible along the covered walk, in the end panel recess."""
    for side in (-1, 1):
        def bar(u, z, width, height, material):
            def at(a, b):
                return d.world(side*edge, -.14-side*a, b)
            l, r = u-width/2, u+width/2
            d.quad(at(l,z), at(r,z), at(r,z+height), at(l,z+height), material)

        edge = width/2+.046
        bar(0, 1.423, 1.194, .624, enamel)
        edge += .006
        bar(-.369, 1.49, .314, .491, jade)
        bar(-.143, 1.49, .014, .491, d.brass)
        edge += .005
        for j in range(3):
            bar(-.368, 1.578+j*.113, .219-.04*j, .047, light)
        for j, span in enumerate((.295, .326, .205, .281, .384)):
            z = 1.534+j*.095
            bar(span/2-.067, z, span, .024, d.soft if j == 4 else d.rim)
            bar(.436, z-.003, .136 if j%2 else .084, .03, light)


def nameplate(width, trade):
    light = ink[trade]
    big = width > 4.
    z = 2.8 if big else 2.52
    w = width*.73
    radius = .43 if big else .355
    # Keep the sign shallow beneath the curved awning. An inset enamel
    # nameplate meets a spun brass boss at its left end.
    d.box(0, 1.30, z-.25, w, .23, .5, d.bronze, .095, .037)
    d.box(0, 1.408, z-.21, w-.09, .085, .42, enamel, .035, .014)
    u = -.5*w+.18
    casing(u, z, radius)
    emblem(u, 1.52, z, radius-.043, trade)
    name = ((3, 6, 2, 4, 0, 7), (0, 7, 4, 1, 5), (2, 5, 1, 6), (6, 1, 7, 3))[trade]
    centre = .27 if big else .235
    h = .244 if big else .203
    lettering(centre, 1.478, z, h, name, light)
    for side in (-1, 1):
        for k in range(3):
            d.face(centre+side*(len(name)*.67*h+.044+k*.073), 1.468,
                   z-.08+.03*k, .034, .16-.06*k, d.soft)
    d.face(centre, 1.463, z-.178, w-1.03, .015, d.brass)


def marquee(x, y, front, width, trade):
    d.group(x, y, front)
    nameplate(width, trade)
    light = ink[trade]
    # Service tickets, a tray, and a short row of indicators below the lip.
    for j in range(3):
        a = width*(.031 + j*.039)
        d.box(a, 1.024, 1.017, .114, .155, .009, ivory if j != 1 else d.patina)
        d.face(a, 1.106, .934, .061, .017, light)
    d.box(-width*.215, .81, 1.015, .74, .357, .017, d.bronze, .052)
    for j in range(3):
        d.face((j-1)*.146, 1.154, .221, .086, .026, light if j != 1 else milk)
    side_panel(width, light)


def beacon(x, y, trade):
    """A hovering outline above the ordering terminal, with a lens below."""
    d.group(x, y)
    accent = ink[trade]
    d.drum(0, .17, 1.65, .221, .051, d.brass, 24)
    d.drum(0, .17, 1.698, .17, .027, enamel, 24)
    d.drum(0, .17, 1.725, .136, .012, accent, 24)
    for j, r in enumerate((.122, .162, .21)):
        high = 1.771 + .063*j
        for k in range(28):
            def point(t):
                return d.world(r*cos(t), .17+r*sin(t), high)
            a, b = k*tau/28, (k+1)*tau/28
            p, q = point(a), point(b)
            d.quad(p, q, (*q[:2], high+.014), (*p[:2], high+.014), accent, True)
    emblem(0, .18, 2.438, .458, trade)
    # A separate, broken orbit gives the projection depth in profile.
    for j in range(60):
        if j%10 == 9:
            continue
        def orbit(k, radius):
            a = tau*k/60
            return d.world(radius*cos(a), .17+radius*sin(a), 2.434+.225*cos(a))
        d.quad(orbit(j,.541), orbit(j+1,.541), orbit(j+1,.511), orbit(j,.511), milk, True)


def service(x, y, trade):
    """A closed stock cabinet in the bay behind each counter's service end."""
    d.group(x, y)
    colour = (jade, wine)[trade]
    d.box(0, -.965, .09, 1.82, .24, 2.38, enamel, .067, .019)
    d.arch(0, -.765, .07, 1.91, 2.41, .148, .31, d.brushed)
    d.arch(0, -.594, .09, 1.82, 2.331, .027, .025, d.brass)
    for side in (-1, 1):
        u = side*.384
        d.box(u, -.826, .103, .736, .081, 2.083, colour, .026, .012)
        d.box(u, -.774, .176, .587, .043, 1.832, d.frame, .02)
        d.face(u, -.749, 1.493, .519, .385, enamel)
        for j in range(4):
            d.face(u, -.738, 1.536+j*.086, .428, .03, d.brass if j else ink[trade])
        d.box(side*.109, -.718, .987, .049, .097, .364, d.brass, .022, .008)
        for j in range(3):
            d.face(u, -.74, .292+.076*j, .411, .037, d.iron)
    d.box(0, -.607, 2.118, 1.003, .129, .171, enamel, .044)
    lettering(0, -.537, 2.203, .097, (4, 0, 6, 7), d.soft)


def display_pair(x, y, trade):
    """Two inset exhibition bays behind the south seating."""
    d.group(x, y, -1)
    for side in (-1, 1):
        u = side*1.5875
        colour = ink[trade]
        d.box(u, -.954, 1.108, 2.09, .185, 1.314, d.bronze, .03, .024)
        d.face(u, -.855, 1.151, 1.979, 1.219, enamel)
        for j in range(9):
            d.face(u+(j-4)*.219, -.85, 1.176, .023, 1.164, d.blue)
        for k in (-1, 1):
            d.box(u+k*.978, -.717, 1.136, .057, .348, 1.232, d.brass)
        d.box(u, -.71, 1.118, 2.05, .46, .091, d.brushed, .039, .014)
        d.box(u, -.692, 2.294, 2.05, .41, .078, d.brass, .035, .014)
        d.face(u, -.476, 1.165, 1.817, .017, colour)
        d.face(u, -.478, 2.311, 1.794, .024, d.soft)
        if side == 1:
            # Cylindrical dispensers with sight windows and offset valves.
            for j, h in enumerate((.62, .794, .68)):
                a = u + (j-1)*.535
                d.drum(a, -.662, 1.208, .166, h, (d.copper, jade, wine)[j], 20)
                for z in [1.21, 1.252+h*.25, 1.166+h]:
                    d.drum(a, -.662, z, .177, .039, d.brass, 20)
                d.drum(a, -.662, 1.208+h, .092, .068, ivory)
                d.face(a, -.492, 1.316+h*.25, .04, h*.48, d.soft)
                d.face(a+.077, -.507, 1.312+h*.25, .044, .039, colour)
        else:
            # Low stacks of ware beside an illuminated price board.
            for j in range(3):
                a = u + (j-1)*.55
                for k in range((2, 4, 3)[j]):
                    d.drum(a, -.68, 1.209+.067*k, .158, .068, ivory, 18)
                    d.drum(a, -.68, 1.251+.067*k, .171, .018, d.copper, 18)
            lettering(u, -.799, 2.047, .197, (0, 3, 2, 5, 6), colour)
            for j in range(4):
                d.face(u-.22, -.802, 1.649+j*.073, 1.019-.102*(j%2), .019, d.rim)
                d.face(u+.61, -.802, 1.643+j*.073, .231, .028, d.soft)


def reveal(variant):
    """Stepped liner between the outer tower and the existing doorway.

    Local depth runs back into the wall. Only the soffit spans the
    walking line, with the pilasters on the original returns.
    """
    accent = (lagoon, honey)[variant]
    # Continuous folded metal soffit, curving down into the jambs.
    def profile(depth, radius):
        u, spring = 2.11, 1.33
        points = [d.world(-u-radius, depth, .026)]
        for side in (-1, 1):
            for i in range(25):
                a = (i if side < 0 else 24-i)*pi/48
                points.append(d.world(side*(u+radius*cos(a)), depth,
                                      spring+radius*sin(a)))
        return points+[d.world(u+radius, depth, .026)]

    def liner(steps):
        edge = profile(*steps[0])
        for depth, r, material in steps[1:]:
            nxt = profile(depth, r)
            for i in range(1, len(edge)):
                d.quad(edge[i-1], edge[i], nxt[i], nxt[i-1], material, True)
            edge = nxt

    liner([(-4.29, 1.93), (-4.18, 1.89, d.brass), (-3.98, 1.89, d.blue),
           (-3.96, 1.90, d.brass), (-3.86, 1.90, accent), (-3.84, 1.89, d.brass),
           (-3.22, 1.89, enamel), (-3.13, 1.83, d.brushed), (-2.91, 1.83, d.frame),
           (-2.83, 1.89, d.brass), (-2.27, 1.89, enamel), (-2.19, 1.88, d.soft),
           (-2.14, 1.83, d.brass), (-1.95, 1.83, d.blue), (-1.87, 1.94, d.brushed),
           (-1.87, 2.08, d.frame), (-1.9, 2.13, d.brass), (-1.99, 2.16, d.frame),
           (-4.34, 2.23, d.blue)])
    for s in (-1, 1):
        u = 4.351*s
        d.box(u, -3.07, .04, .475, 2.12, 1.68, d.frame, .068, .042)
        d.box(u, -2.058, .159, .434, .237, 1.44, enamel, .054, .018)
        for j in range(4):
            d.face(u, -1.931, .303+.097*j, .251, .038, d.brass)
        d.face(u, -1.93, .82, .111, .595, accent)
        # Enamel wayfinding tablets in the outer alcoves.
        a = 5.98*s
        d.box(a, -.16, 1.278, .701, .25, 1.902, d.iron, .089, .034)
        d.box(a, -.018, 1.336, .614, .093, 1.778, enamel, .038, .015)
        lettering(a, .041, 2.669, .183, (2, 7 if variant else 4), accent)
        for k in range(3):
            z = 1.675+k*.223
            stroke((a, z), .042, .066,
                   (d.brass, accent, milk)[k],
                   [(-.171, -.05), (0, .05), (.171, -.05)])


def threshold():
    """The pair of smaller stalls flanks a lower, square-cut entrance."""
    d.group(187.5, 76.22, -1)
    for width, h, depth, lip, length, finish in [
            (7.61, 2.863, -.49, .252, 1.263, d.frame),
            (7.45, 2.809, .188, .161, .119, d.brushed),
            (7.298, 2.747, .257, .05, .041, d.soft),
            (7.154, 2.691, .181, .071, .193, d.bronze)]:
        d.arch(0, depth, .007, width, h, lip, length, finish)
    for s in (-1, 1):
        d.box(s*3.674, .258, .018, .343, .183, .425, enamel, .053, .023)
        d.face(s*3.674, .352, .241, .191, .052, lagoon)
