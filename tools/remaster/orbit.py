"""Author private orbital materials for the Endar Spire's existing animated sky."""

import argparse
import json
from functools import partial
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from bridge_aperture import BANK, BOW, WING, shoulder
from glazing import fractures
from packed import store_blob
from PIL import Image, ImageDraw


def unit(x):
    return np.clip(x, 0, 1)


def rgb(value, tint):
    return value[..., None] * np.asarray(tint, np.float32)


def image(data):
    return Image.fromarray(np.clip(data, 0, 255).astype(np.uint8))


def field(n, seed, *, start=4, falloff=0.58):
    """Octaves of bicubic noise. Seeds are per layer so bakes are independent."""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32)
    weight = 1
    while start <= n:
        noise = rng.standard_normal((start, start), dtype=np.float32)
        out += weight * np.asarray(Image.fromarray(noise).resize((n, n), Image.Resampling.BICUBIC))
        weight *= falloff
        start *= 2
    return out


def grid(n):
    axis = np.linspace(-1, 1, n, dtype=np.float32)
    return np.meshgrid(axis, axis)


def smoothstep(start, end, value):
    """Cubic blend between thresholds, including falling ramps."""
    t = unit((value - start) / (end - start))
    return t * t * (3 - 2 * t)


def taris_cirrus(u, v):
    """Shear the high clouds into a front curling towards the terminator."""
    n = len(u)
    x, y = u + 0.01, v + 0.38
    angle = -3.74 * np.exp(-13.5 * (x * x + y * y))
    c, s = np.cos(angle), np.sin(angle)
    turbulence = field(n, 166, start=10, falloff=0.67)
    high = field(n, 714, start=26, falloff=0.77)
    # Mirror the field at its edges so a long, thin wisp can cross them.
    row = 0.45 + 1.22 * (y * c - x * s) + 0.026 * turbulence + 0.0029 * high
    col = 0.54 + 0.255 * (x * c + y * s) + 0.016 * turbulence
    i = np.int32((n - 1) * np.abs((row % 2) - 1))
    j = np.int32((n - 1) * np.abs((col % 2) - 1))
    cloud = smoothstep(-0.52, 2.61, high[i, j] + 0.30 * turbulence - 0.26 * high)
    return cloud * smoothstep(-1.3, 1.12, turbulence + 0.24 * high)


def taris_districts(u, v):
    """Project a patchwork of terraces, interchanges and links onto the sphere."""
    rng = np.random.default_rng(439)
    # The atlas is an authoring tool only. The game still uses one RGB plate.
    atlas = Image.new('L', (4096, 4096), 90)
    draw = ImageDraw.Draw(atlas)
    hubs = rng.integers((205, 260), (2920, 3650), size=(1040, 2))
    for x, y in hubs:
        radius = rng.uniform(37, 126)
        angle = rng.normal(0, 0.22)
        c, s = np.cos(angle), np.sin(angle)
        if radius > 93:
            distances = ((hubs - (x, y)) ** 2).sum(axis=1)
            # Span several blocks between centres. Let roofs obscure the route.
            link = (x, y, *hubs[np.argpartition(distances, 3)[3]])
            draw.line(link, 60, 5)
            draw.line(link, 211, 2)
            start = radius * 13
            for r in (0.26 * radius, 0.33 * radius, 0.59 * radius):
                draw.arc((x - r, y - r, x + r, y + r), start, start + 196, 164, 2)

        # Each district has its own alignment. Only its facing edges glint.
        for dx, dy, w, h, tone in rng.random((68, 5)):
            a = x + radius * (2 * dx - 1)
            b = y + radius * (dy - 0.5)
            if (a - x) ** 2 + 3 * (b - y) ** 2 > radius ** 2:
                continue
            w, h = 2 + 23 * w ** 2, 2 + 22 * h ** 3
            aw, bw = a + c * w, b + s * w
            roof = [(a, b), (aw, bw), (aw - s * h, bw + c * h), (a - s * h, b + c * h)]
            draw.polygon(roof, int(13 + tone * 184))
            draw.line((roof[0], roof[-1]), 209, 2)
            draw.line(roof[1:3], 51, 2)

    # Both angles span +/- pi/2. The margins keep the last samples in bounds.
    a = np.int32(2048 + u * 1240)
    b = np.int32(2048 + v * 1240)
    return (np.asarray(atlas)[b, a].astype(np.float32) - 90) / 104


def taris(n=2048):
    """Taris before the bombardment. See TARIS.md for sightlines and palette."""
    x, y = grid(n)
    r = np.hypot(x, y)
    radius = 0.985
    z = np.sqrt(unit(1 - (r / radius) ** 2))
    u = np.arctan2(x, radius * z)
    v = np.arcsin(np.clip(y / radius, -1, 1))

    # The model mirrors the plate. The sunward edge is on the left here.
    sun = 0.157 * z - x - 0.17 * y - 0.054
    day = smoothstep(-0.223, 0.211, sun)
    haze = field(n, 84, start=6, falloff=0.66)
    detail = field(n, 33, start=42, falloff=0.76)
    ivory = smoothstep(0.368, 0.57, -y + 0.565 * (1 - z) + 0.038 * haze)
    shade = smoothstep(-0.012, 1, y + 0.05 * (1 - z))
    air = smoothstep(0.475, 0.87, sun - 0.22 * y)
    ground = rgb(1 - shade, (157, 176, 124)) + rgb(shade, (67, 86, 92))
    ground += rgb(ivory, (51, 24, 49)) + rgb(haze, (3, 3, 4))
    ground += rgb(air * (1 - ivory) * (1 - shade), (35, 21, 63))
    ground += rgb(1 - z, (-10, 0, 18))

    # From the bridge the broken blue-green mark sits below centre and
    # narrows into night. Its geography is unknown. Build the city separately.
    city = taris_districts(u, v)
    spread = smoothstep(0.12, -0.35, x)
    bend = 0.12 + 0.11 * spread - 0.11 * (1 - z) ** 1.55 + 0.009 * np.sin(9 * x)
    width = 0.016 + 0.082 * spread + 0.048 * smoothstep(0.71, 0.97, -x)
    distance = np.abs(y - bend + 0.005 * haze) - 0.004 * haze
    band = smoothstep(0.009, -0.006, distance - width - 0.008 * detail - 0.033 * city)
    deep = rgb(1 + 0.058 * haze + 0.048 * detail, (76, 110, 116))
    deep += rgb((1 - z) ** 1.5, (0, 19, 47))
    pole = smoothstep(0.725, 0.767, y - 0.95 * (x + 0.67) ** 2 + 0.013 * detail)
    ground += (rgb(0.73 + 0.28 * detail, (16, 57, 68)) - ground) * pole[..., None]
    ground += rgb(smoothstep(-0.34, 0.08, y) * smoothstep(0.51, 0.12, y), (1, 7, 21))
    ground += (deep - ground) * band[..., None]

    # Let the city resolve in patches through the haze, including a second,
    # fainter opening in the daylight above the band.
    clear = smoothstep(0.27, 0.034, distance)
    clear *= smoothstep(-0.74, 1.45, detail * 0.29 - haze + 0.66)
    ground += rgb(detail * (2.9 + band * 4.5), (1.12, 1, 0.83))
    ground += rgb(city * (4 + 35 * clear + 26 * band + 27 * pole), (1.21, 1, 0.76))
    gap = y - 0.116 * u + 0.037 * u ** 2 - 0.006 * haze + 0.05
    streak = smoothstep(0.022, 0, np.abs(gap + 0.005 * detail))
    streak *= smoothstep(0.03, -0.43, x) * z
    ground += rgb(streak * (city + 0.36 * detail - 0.34), (53, 42, 25))
    ground += rgb(pole * smoothstep(0.97, 0.85, r) * unit(city + 0.3 * detail), (16, 85, 94))

    # High, ivory cloud casts a slight offset shadow. The receding limb
    # takes on more of the atmosphere's colour before it falls into darkness.
    veil = taris_cirrus(u, v) * (0.56 - 0.43 * shade) * (1 - 0.49 * band)
    shadow = np.roll(veil, (round(n * 0.001), round(n * 0.00155)), (0, 1))
    ground *= 1 - 0.17 * shadow[..., None]
    ground += (rgb(1 - shade * 0.52, (252, 245, 221)) - ground) * veil[..., None]
    ground -= rgb(smoothstep(0.41, -0.03, sun) * (1 - ivory * 0.5), (16, 7, 5))
    ground += rgb((1 - z) * smoothstep(-0.45, -0.84, y), (10, 5, -9))
    limb = smoothstep(0.59, 0.05, z) * smoothstep(-0.43, 0.36, y)
    ground += (rgb(1 - shade ** 1.6, (77, 122, 154)) - ground) * limb[..., None] * 0.81
    ground *= day[..., None] ** np.array([1.34, 1.07, 1.03], np.float32)

    # Just a few cool glints remain legible well into the dark.
    sparks = smoothstep(0.19, 1.63, field(n, 58, start=419) + city)
    ground += rgb((1 - day) * band * smoothstep(0.72, 0.26, x) * sparks, (44, 143, 156))
    ground += rgb((1 - z) ** 5 * day, (7, 16, 34))
    return image(ground * smoothstep(0.993, 0.974, r)[..., None])


def stars(n=1536):
    x, y = grid(n)
    dust = field(n, 46, start=7, falloff=0.71)
    fade = unit(6 * (1 - np.maximum(abs(x), abs(y))))
    cloud = np.exp(-4 * abs(y + 0.39 * x + 0.16 * dust))
    sky = rgb(fade * cloud * unit(0.6 + 0.28 * dust), (14, 19, 36)) + [1, 2, 5]
    rng = np.random.default_rng(130)
    dx, dy = grid(15)
    d = (dx * dx + dy * dy) * 49
    for _ in range(3800):
        u, v = rng.integers(7, n - 7, 2)
        intensity = rng.power(0.82)
        size = 0.46 + intensity**9 * 1.28
        tint = (205, 223, 255) if rng.random() < 0.79 else (255, 214, 174)
        psf = np.exp(-d / size) + 0.114 * intensity**4 * np.exp(-d / (9 * size))
        sky[u - 7 : u + 8, v - 7 : v + 8] += rgb(psf * intensity, tint)
    return image(sky)


# Columns, rows, pixels per opening and the first seed. The bridge's
# mirrored half-panes unfold into five complete lights in the room loader.
PANES = {
    'orb_helm': (1, 5, 1536, 384, 200),
    'orb_walk': (4, 3, 256, 320, 300),
    'orb_hold': (4, 3, 320, 320, 400),
    'orb_berth': (3, 2, 320, 320, 500),
}


def bridge_scatter(x, y, index):
    """Light scattered in the glass close to the seal, before surface damage."""
    # The connected panes alternate long and short, ending at the bow.
    # panel_uv in room_art/finishes.rs reserves 1/64 on each edge.
    span = (BANK, WING, BANK, WING, BOW)[index]
    width, height = {BANK: (9.852, 2.03), WING: (7.02, 2.03), BOW: (5.83, 1.975)}[span]
    u = np.abs(x * width * (16 / 31) - (0 if span == BOW else 0.035))
    z = 1.964 - y * height * (16 / 31)
    # Distance to the head, sill and the nearer of the two pressed ends.
    # The scatter follows the opening even though the pane is rectangular.
    end = shoulder(span)
    distance = np.minimum(z - end[0][1], end[-1][1] - z)
    for (a, za), (b, zb) in pairwise(end):
        rise = zb - za
        run = b - a
        d = ((span / 2 - a - u) * rise - (z - za) * run) / np.hypot(run, rise)
        distance = np.minimum(distance, d)
    # The bright outer sleeve shows through the glass. Limit the additive
    # layer on the metal and feather its reflection into the clear pane.
    depth = np.maximum(distance, 0)
    halo = np.exp(-((depth - 0.046) / 0.129) ** 2)
    return 0.74 * halo * (0.22 + 0.78 * unit(depth / 0.072))


def glass(name):
    """Keep the centre clear as the animated sky moves behind the glass."""
    cols, rows, w, h, seed = PANES[name]
    sheet = Image.new('RGB', (cols * w, rows * h))
    x, y = np.meshgrid(
        np.linspace(-1, 1, w, dtype=np.float32), np.linspace(-1, 1, h, dtype=np.float32)
    )
    d = np.maximum(abs(x), abs(y))
    reflection = np.exp(-110 * (y - 0.66 + x * 0.1) ** 2)
    for i in range(cols * rows):
        frost = field(h, seed + i, start=13, falloff=0.78)
        frost = np.asarray(Image.fromarray(frost).resize((w, h), Image.Resampling.BICUBIC))
        dust = unit(0.08 + frost * 0.15) * 0.14
        glint = np.exp(-12 * (1 - d)) * unit(0.63 + 0.105 * frost)
        plate = rgb(glint + dust + 0.08 * reflection, (64, 84, 99))
        if name == 'orb_helm':
            scatter = bridge_scatter(x, y, i) * (1 + 0.09 * frost)
            plate += rgb(scatter, (151, 147, 143))
        cracks = fractures(w, h, i, seed + i, bridge=name == 'orb_helm')
        if name == 'orb_helm':
            cracks = cracks * 0.64
        pane = image(plate + rgb(cracks, (0.954, 0.983, 1)))
        sheet.paste(pane, (i % cols * w, i // cols * h))
    return sheet


def nebula(n=1024):
    x, y = grid(n)
    shape = field(n, 337, start=6, falloff=0.73)
    d = y + x * 0.37 + shape * 0.11
    fade = unit(1 - x * x - y * y) ** 2
    plume = unit(0.51 + shape * 0.27) * np.exp(-4 * abs(d))
    return image(
        rgb(fade * plume, (62, 89, 148)) + rgb(fade * np.exp(-16 * abs(d + 0.09)), (86, 43, 31))
    )


def flight_skin():
    """Small near-pass atlas. The drive and canopy use the original UV islands."""
    base = Image.new('RGB', (512, 512), '#697383')
    d = ImageDraw.Draw(base)
    for x, y, w, h in [
        (0, 0, 248, 72),
        (256, 0, 258, 72),
        (0, 82, 86, 73),
        (408, 82, 102, 76),
        (382, 170, 121, 102),
        (386, 287, 124, 112),
        (245, 304, 100, 208),
        (107, 353, 74, 163),
    ]:
        d.rounded_rectangle((x, y, x + w, y + h), 6, '#232432', '#a3afbb', 2)
        d.rounded_rectangle((x + 6, y + 6, x + w - 6, y + h - 6), 4, '#778292', '#434957', 3)
        for k in range(10, h - 13, 8):
            d.rectangle((x + 10, y + k, x + w // 3, y + k + 4), '#2a2c37')
        d.line((x + w - 15, y + 11, x + w - 15, y + h - 10), '#abb5bf', 4)
    d.polygon([(84, 86), (398, 86), (398, 135), (315, 157), (162, 157), (84, 133)], '#101824')
    for x in (157, 241, 324):
        d.line((x, 84, x, 157), '#838995', 6)
    for scale, c in [(61, '#262635'), (48, '#435165'), (34, '#234cff'), (24, '#cadcff')]:
        d.regular_polygon((58, 230, scale), 6, rotation=30, fill=c)
    for x in (172, 214, 256):
        d.line((x, 178, x + 34, 178), '#8a4148', 6)
    d.line([(122, 227), (189, 238), (411, 451), (509, 451)], '#292a35', 10)
    d.line([(122, 223), (189, 234), (411, 447), (509, 447)], '#c6cbd2', 3)
    return image(np.asarray(base) + rgb(field(512, 7, start=96), (7, 7, 8)))


def formation():
    """Far flyby cards. The left half is a cutout, the right half is the FX swatch."""
    sheet = Image.new('RGBA', (512, 512))
    d = ImageDraw.Draw(sheet)
    d.rectangle((256, 0, 511, 511), fill=(255, 20, 49))
    for side in (1, -1):

        def plate(coords, tint, side=side):
            d.polygon([(128 + side * x, y) for x, y in coords], tint)

        plate([(0, 203), (80, 198), (85, 224), (0, 218)], '#7c8389')
        plate([(43, 212), (19, 169), (49, 145), (48, 184), (68, 209)], '#92979e')
        plate([(50, 220), (71, 185), (93, 207), (75, 352), (59, 284)], '#555f73')
        plate([(53, 225), (71, 192), (71, 328)], '#bfc4ca')
        plate([(56, 224), (78, 209), (69, 273)], '#383848')
        plate([(57, 222), (80, 217), (80, 225), (60, 230)], '#ee7565')
    d.polygon([(104, 196), (128, 173), (152, 196), (128, 260)], '#535968')
    d.ellipse((110, 186, 146, 218), '#212330', '#ccd8e1', 3)
    d.ellipse((120, 197, 136, 209), '#788dff')
    return sheet


# Remap only named meshes' materials in surveyed rooms. The binding is on the
# original mesh, so a moving ship, glass pane or backdrop keeps its animation.
SKY = {'lsp_stars02': 'orb_stars'}
BINDINGS = {
    'end_m01aa': {
        'm01aa_01a': {'lhr_dust01': 'orb_berth'},
        'm01aa_09': {'lhr_dust01': 'orb_walk'},
        'm01aa_07a': {'lhr_dust': 'orb_helm'},
        'm01aa_07b': SKY
        | {
            'lsp_nebula01': 'orb_cloud',
            'lhr_planet': 'orb_taris',
            'lhr_sithfighter': 'orb_skin',
            'lhr_sithfighter1': 'orb_wing',
        },
    },
    'end_m01ab': {'m01ab_10a': SKY | {'lhr_dust01': 'orb_hold'}},
}

LAYERS = {
    **{name: (partial(glass, name), 'blending additive') for name in PANES},
    'orb_stars': (stars, ''),
    'orb_cloud': (nebula, 'blending additive\r\ndecal 1'),
    'orb_taris': (taris, ''),
    'orb_skin': (flight_skin, ''),
    'orb_wing': (formation, ''),
}


def finish(name):
    if name in PANES:
        return {'texture': name, 'panels': PANES[name][:2]}
    return name


def install(bundle):
    """Publish the index last so incomplete bakes leave the last pack usable."""
    index = bundle / 'pack.json'
    pack = json.loads(index.read_bytes())
    with TemporaryDirectory() as tmp:
        for module, candidates in BINDINGS.items():
            area = pack['modules'].get(module)
            if not area:
                continue
            bindings = {
                room: mapping for room, mapping in candidates.items() if room in area['rooms']
            }
            if not bindings:
                continue
            # The command deck owns a shared sky model outside the room recipes.
            if module == 'end_m01aa':
                bindings['m01aa_07b'] = candidates['m01aa_07b']
            finishes = area.setdefault('finishes', {})
            for room, mapping in bindings.items():
                finishes[room] = {source: finish(name) for source, name in mapping.items()}
            for name in sorted(
                {name for mapping in bindings.values() for name in mapping.values()}
            ):
                bake, txi = LAYERS[name]
                for ext in ('tga', 'txi') if txi else ('tga',):
                    path = Path(tmp) / f'{name}.{ext}'
                    if not path.exists():
                        if ext == 'txi':
                            path.write_bytes((txi + '\r\n').encode('ascii'))
                        else:
                            bake().save(path)
                    area['textures'][path.name] = store_blob(path, bundle / 'textures')
    pending = index.with_suffix('.tmp')
    pending.write_text(json.dumps(pack, indent=2, sort_keys=True))
    pending.replace(index)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('bundle', type=Path)
    install(cli.parse_args().bundle)
