"""Upper City droid workshop. The merchant, stock and active droids stay put."""
from foundry import (
    amber, box, cable, cold, copper, dark, drum, frame, glow, gold, ice, metal,
    nickel, pipe, rod, shadow, shine, steel, warm, white, worn,
)

ivory = metal('d6ceb7')
orange = metal('c66528')
blue = metal('376293')
lens = glow('76acff')


def optical(u, v, h, radius):
    for offset, r, mat in [(0, 1, shadow), (.34, .79, steel), (.56, .58, dark), (.75, .45, lens)]:
        a = v+offset*radius
        rod((u, a, h), (u, a+.38*radius, h), r*radius, mat, 16)


def rover(u, v, h, style):
    # Stubby shop inspection units on roller bogies. Footprint 48 x 37 cm.
    body, trim = [(ivory, blue), (orange, ivory), (blue, nickel)][style%3]
    box(u, v, h+.059, .34, .28, .32, body, .056, .032, 2)
    for s in [-1, 1]:
        x = u+s*.165
        for r, depth, mat in [(.116, .083, shadow), (.083, .096, steel), (.048, .1, trim)]:
            rod((x, v, h+.116), (x+s*depth, v, h+.116), r, mat, 14)
        box(u+s*.139, v+.14, h+.13, .034, .016, .159, trim)
    for j in range(4):
        box(u, v+.142, h+.127+j*.029, .129, .018, .014, dark)
    drum(u, v, h+.379, .112, .054, dark)
    box(u, v, h+.416, .428, .33, .119, trim, .052, .024, 2)
    box(u, v, h+.51, .38, .3, .054, body, .044, .018, 2)
    optical(u+.057, v+.16, h+.48, .069)
    box(u-.106, v+.17, h+.465, .069, .012, .032, shadow)


def parts(u, v, h, style):
    for z, r, height, mat in [(0,.126,.05,steel), (.045,.104,.27,dark),
                              (.315,.129,.038,nickel), (.35,.074,.053,copper)]:
        drum(u, v, z+h, r, height, mat)
    for j in range(5):
        drum(u, v, h+.08+.041*j, .113, .019, [gold, steel, worn][style%3])
    optical(u, v+.094, h+.206, .056)


def rack(lamps, x, y, angle, width, rows=3, spares=False):
    frame(x, y, 0, angle)
    box(0, 0, .01, width, .23, 2.71, pipe, .083, .045)
    for s in [-1, 1]:
        u = s*(width*.5-.08)
        box(u, .3, .016, .18, .71, 2.67, steel, .055, .04)
        box(u, .653, .32, .043, .028, 2.13, ice)
    for i in range(rows):
        h = 2.47-.73*(i+1)
        box(0, .3, h, width-.19, .71, .085, nickel, .035, .019, 2)
        n = int((width-.3)/(.392 if spares else .677))
        for j in range(n):
            u = (j+.5-n/2)*(width-.33)/n
            (parts if spares else rover)(u, .38, h+.089, i+j*2)
        box(0, .49, h+.682, width-.19, .13, .041, amber)
    box(0, .3, 2.456, width, .83, .26, dark, .078, .062)
    shine(lamps, 0, .92, 2.07, warm, 3.6)


def task_light(lamps, x, y, angle, w, h):
    frame(x, y, 0, angle)
    for s in [-1, 1]:
        u = s*(w*.5-.19)
        drum(u, 0, h+.15, .034, 3.02-h, dark, 8)
        drum(u, 0, h+.16, .055, .17, gold, 8)
    box(0, 0, h, w, .49, .204, dark, .089, .04)
    box(0, 0, h+.051, w+.012, .51, .041, gold, .07)
    box(0, 0, h-.014, w-.14, .39, .071, white, .048, .013)
    for j in range(7):
        box((j-3)*(w-.21)/6, 0, h-.022, .022, .424, .016, steel)
    shine(lamps, 0, 0, h-.19, warm, 4.32)


def fit_out(lamps):
    # West counter and stocked display to its right.
    rack(lamps, 97.22, 67.04, 90, 3.16)
    rack(lamps, 120.22, 64.73, -90, 5.77, 3, True)
    rack(lamps, 117.05, 56.8, 180, 4.46, 2)
    frame(96.75, 62.625, 0, 90)
    box(0, -.16, .04, 3.82, .38, .72, pipe, .15, .044)
    box(0, -.38, .737, 4.01, 1.045, .145, nickel, .228, .035)
    for h in [.12, .68]:
        box(0, .055, h, 3.65, .082, .043, gold)
    for j in range(18):
        u = (j-8.5)*.188
        box(u, .053, .16, .11, .047, .43, dark, .011)
        if j%3:
            box(u, .081, .47, .044, .012, .069, ice)
    for s in [-1, 1]:
        u = s*1.86
        box(u, -.27, .84, .15, .33, 1.49, steel, .068, .027)
        box(u, -.097, 1, .062, .025, 1.2, ice)
    box(0, -.18, 2.24, 4.04, .53, .32, dark, .14, .056)
    box(0, .094, 2.32, 3.59, .027, .05, ice)
    box(0, -.19, 2.21, 3.22, .26, .065, amber)
    rover(1.29, -.19, .885, 1)
    parts(-1.49, -.26, .886, 2)
    parts(-1.08, -.22, .886, 1)
    shine(lamps, 0, -.35, 2.07, [.44, .33, .24], 3.15)
    # Slotted back board, grips, patch leads and spares behind Janice.
    frame(93.64, 62.625, 0, 90)
    box(0, .02, .55, 3.42, .13, 1.37, dark, .06)
    for j in range(29):
        box((j-14)*.11, .092, .65, .022, .016, 1.12, steel)
    for i in range(9):
        u = (i-7)*.17
        rod((u,.16,1.21+.058*(i%4)), (u,.16,1.7), .029, nickel)
        drum(u, .16, 1.12+.058*(i%4), .056, .18, copper)
    for i in range(3):
        cable((.46+i*.1,.16,1.7), (1.09+i*.19,.16,1.7), .41+.12*i, .02, orange)
    # Trim the existing demonstration bays and edge the service island.
    frame(103.5, 57.03, 0, 180)
    for x in [-3.75, 0, 3.75]:
        for s in [-1, 1]:
            u = x+s*1.17
            box(u, .22, .09, .21, .53, 2.48, pipe, .081, .031)
            box(u, .49, .36, .057, .035, 1.87, ice)
        box(x, .24, 2.43, 2.57, .6, .25, steel, .096, .04)
        box(x, .47, 2.375, 2.1, .17, .063, amber)
        shine(lamps, x, .79, 2.12, cold, 3.8)
    for x in [100.45, 105.4, 111.74, 115.2]:
        task_light(lamps, x, 62.625, 0, 2.29, 2.41)
    frame(112.72, 62.625)
    for s in [-1, 1]:
        box(0, s*.62, .151, 6.66, .078, .42, dark, .027, .019)
        box(0, s*.67, .189, 6.48, .027, .056, amber)
        for i in range(22):
            box((i-10.5)*.29, s*.67, .277, .05, .033, .29, copper)
    # Lay a close-fitting grid of bevelled metal plates in the centre aisle.
    for i in range(15):
        for j in range(3):
            box(-14.94+i*1.49, (j-1)*1.405, .002, 1.476, 1.391, .012,
                metal(['39373b', '403e40', '423e42'][(i*i+j)%3]), .021, .005, 1)
