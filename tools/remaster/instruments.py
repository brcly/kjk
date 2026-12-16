"""Original engraved signals for the Republic plot table and distribution panels."""

from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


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
    if name == 'rs_plot':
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
    for i in range(36):
        x = 110 + i * 22
        d.rectangle((x, 868, x + 14, 896), fill=amber if i < 6 else blue)
    blur = np.asarray(canvas.filter(ImageFilter.GaussianBlur(7)), dtype=float)
    phosphor = np.asarray(canvas, dtype=float)
    phosphor[::3] *= 0.8
    return phosphor + 0.42 * blur
