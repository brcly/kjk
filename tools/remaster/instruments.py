"""Original engraved signals for the Republic plot table and distribution panels."""

from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def orbit(d):
    """Wide amber course plot. Compensate for the 2:1 glass on the repeater."""
    rust, gold, bright = (96, 47, 13), (241, 145, 42), (255, 232, 166)
    d.rectangle((0, 0, 1023, 1023), fill=(27, 13, 6))
    for i in range(1, 16):
        d.line((64 * i, 48, 64 * i, 976), (48, 25, 9), 2)
        if i % 2 == 0:
            d.line((32, 64 * i, 992, 64 * i), (48, 25, 9), 3)
    for r in (124, 183, 190, 247, 342, 458, 590):
        d.ellipse((192 - r, 535 - 2 * r, 192 + r, 535 + 2 * r), outline=gold if r == 183 else rust, width=5)
    for i in range(-26, 27):
        a = i * pi / 56
        r = 216 if i % 4 == 0 else 206
        d.line((192 + 197 * cos(a), 535 + 394 * sin(a), 192 + r * cos(a), 535 + 2 * r * sin(a)), gold, 4)
    d.arc((87, 325, 297, 745), 207, 502, fill=bright, width=8)
    for j in range(3):
        points = [(170 + i * 8, 844 - j * 54 - 6 * i - 0.027 * i * i) for i in range(100)]
        d.line(points, bright if j == 1 else rust, 5)
        x, y = points[34 + 20 * j]
        d.polygon([(x - 18, y - 12), (x + 27, y - 31), (x - 4, y + 35), (x - 4, y + 4)], gold)
    for i in range(4):
        x = 827 + i * 36
        for j in range(10):
            y = 891 - 34 * j
            color = (244, 61, 18) if i == 1 else gold
            d.rectangle((x, y, x + 23, y + 18), fill=color if j < (8, 3, 6, 9)[i] else rust)
    for i in range(24):
        x = 36 + i * 40
        d.rectangle((x, 42, x + 27, 65), fill=bright if i in (6, 7, 16) else gold)


def alignment_scope(rgb):
    """Amber alignment trace on the small articulated workshop display."""
    canvas = Image.new('RGB', (1024, 1024), (12, 14, 12))
    d = ImageDraw.Draw(canvas)
    ink, fine = (128, 24, 8), (152, 78, 16)
    d.rectangle((23, 109, 1001, 915), fill=tuple(rgb), outline=ink, width=9)
    for x in range(70, 1000, 54):
        d.line((x, 119, x, 904), fine, 2)
    for y in range(140, 910, 74):
        d.line((32, y, 991, y), fine, 2)
    # Offset scales with a narrow sweep and a clipped trace at the right.
    for x, y, r in [(431, 510, 325), (431, 510, 286), (570, 492, 174)]:
        d.ellipse((x-r, y-1.12*r, x+r, y+1.12*r), outline=ink, width=11)
    for i in range(40):
        a = 2*pi*i/40
        r = 320 if i % 5 == 0 else 304
        d.line([(431+t*cos(a), 510+1.12*t*sin(a)) for t in (286, r)], ink, 5)
    for x in (170, 574, 820):
        d.line((x, 135, x, 892), ink, 8)
    for y in (523, 556):
        d.line((38, y, 983, y), ink, 8)
    d.line([(33, 742), (430, 521), (976, 357)], ink, 8)
    for i, height in enumerate((21, 58, 39, 68, 183, 242, 166, 101, 80, 106, 47)):
        x = 720+23*i
        d.rectangle((x, 886-height, x+13, 886), fill=ink)
    for x, y, n in [(768, 64, 2), (500, 958, 4)]:
        for i in range(n):
            u = x+67*i
            d.ellipse((u-14, y-20, u+14, y+20), (35, 82, 99))
    for i in (0, 1, 4, 5, 6):
        x = 83+40*i
        d.rectangle((x, 45, x+22, 82), fill=(158, 47, 15))
    # A dim phosphor behind scuffed glass. The bezel protects the edges
    # from wiping, leaving a little more haze at the ends of the sweep.
    from finishes import field, scratches
    rng = np.random.default_rng(1971)
    y, x = (np.indices((1024, 1024), dtype=np.float32)+.5)/1024
    haze = field(rng, 1024, 17)
    grain = field(rng, 1024, 146)
    edge = (2*x-1)**6 + (2*y-1)**6
    signal = np.asarray(canvas.filter(ImageFilter.GaussianBlur(1.8)), dtype=float)
    signal += .17*np.asarray(canvas.filter(ImageFilter.GaussianBlur(9)))
    signal *= (.97+.066*haze+.074*grain-.29*edge)[..., None]
    signal += (scratches(rng, 1024, 290)*36)[..., None]
    signal[::4] *= .83
    # The section's artwork UV runs from right to left on the near face.
    return signal[:, ::-1]


def screen(name):
    """Instrument UVs occupy one panel. All marks are functional scales or traces."""
    canvas = Image.new('RGB', (1024, 1024), (7, 15, 21))
    d = ImageDraw.Draw(canvas)
    cyan, blue, ivory, amber = (125, 216, 221), (41, 90, 114), (237, 224, 183), (246, 144, 61)
    d.rounded_rectangle((46, 52, 978, 972), radius=31, outline=blue, width=4)
    for y in range(128, 931, 64):
        d.line((80, y, 944, y), (17, 35, 45), 2)
    for x in range(128, 931, 64):
        d.line((x, 84, x, 919), (17, 35, 45), 2)
    if name == 'rs_relay':
        # Four phases of one amber instrument family, packed into one atlas.
        d.rectangle((0, 0, 1024, 1024), fill=(149, 65, 4))
        gold, hot = (213, 121, 12), (255, 193, 47)
        for i in range(4):
            x, y = 256 + 512*(i % 2), 256 + 512*(i // 2)
            d.rectangle((x-217, y-217, x+217, y+217), outline=gold, width=4)
            for j in range(-5, 6):
                d.line((x-200, y+j*34, x+200, y+j*34), (173, 89, 4), 2)
                d.line((x+j*34, y-200, x+j*34, y+200), (173, 89, 4), 2)
                d.rectangle((x+j*34, y+187, x+j*34+19, y+199), fill=hot if j < i else gold)
            if i < 2:
                for r in (42, 104, 150):
                    d.ellipse((x-r, y-r, x+r, y+r), outline=gold, width=5)
                d.arc((x-166, y-166, x+166, y+166), i*130+12, i*130+109, hot, 8)
                d.line((x-191, y, x+191, y), hot, 4)
                d.line((x, y-193, x, y+168), hot, 4)
            else:
                for j in range(3):
                    v = y-126+j*118
                    d.line([(x-194+k*6, v+30*sin(k*.18*i+j)+8*sin(k*.96))
                            for k in range(65)], hot if j == i-2 else gold, 5)
    elif name == 'rs_orbit':
        orbit(d)
    elif name == 'rs_plot':
        for r in (78, 144, 210, 305, 325):
            d.ellipse((512 - r, 473 - r, 512 + r, 473 + r), outline=blue, width=3)
        for i in range(96):
            a = i * pi / 48
            r = 343 if i % 4 else 357
            d.line((512 + 331 * cos(a), 473 + 331 * sin(a), 512 + r * cos(a), 473 + r * sin(a)), cyan, 3)
        # Actual ship plan is deliberately abstract at this scale.
        hull = [
            (497, 222),
            (460, 292),
            (457, 393),
            (395, 435),
            (372, 588),
            (424, 632),
            (449, 620),
            (469, 708),
            (493, 705),
            (503, 658),
        ]
        for side in (1, -1):
            d.line([(512 + side * (x - 512), y) for x, y in hull], cyan, 5)
            for i in range(4):
                x = 512 + side * (49 + i * 12)
                d.line((x, 453, x, 552), blue, 5)
        d.line((512, 99, 512, 839), blue, 3)
        for x, y in ((469, 315), (520, 422), (422, 552)):
            d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=amber)
            d.line([(x, y), (x - 53, y - 42), (162, y - 42)], amber, 3)
        for i in range(4):
            x = 711 + i * 42
            d.rectangle((x, 702, x + 18, 793), fill=blue)
            d.rectangle((x, 737 + i * 12, x + 18, 793), fill=ivory)
        for x in (129, 817):
            d.line((x, 217, x + 57, 217), ivory, 5)
            d.line((x, 236, x + 36, 236), blue, 5)
    else:
        for i in range(9):
            x = 147 + i * 91
            for j in range(14):
                y = 754 - j * 41
                active = j < (10, 10, 9, 9, 4, 3, 7, 9, 10)[i]
                tint = (amber if i in (4, 5) else cyan) if active else blue
                d.rectangle((x, y, x + 34, y + 17), fill=tint)
        d.line(
            [(115 + i * 8, 389 + 72 * sin(i * 0.139) + 25 * sin(i * 0.293)) for i in range(101)],
            ivory,
            7,
        )
        d.line((112, 167, 903, 167), blue, 5)
    if name != 'rs_relay':
        for i in range(36):
            x = 110 + i * 22
            d.rectangle((x, 868, x + 14, 896), fill=amber if i < 6 else blue)
    blur = np.asarray(canvas.filter(ImageFilter.GaussianBlur(7)), dtype=float)
    phosphor = np.asarray(canvas, dtype=float)
    phosphor[::3] *= 0.8
    return phosphor + 0.42 * blur
