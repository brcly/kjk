"""Rebuild the Taris skyline outside the apartment windows (room m02af_02a).

The nearby buildings keep their original shapes. The flat skyline cards become
domed towers with real depth, under one continuous dusk sky.

BioWare's Taris towers follow one rule, both here and in the Upper City. The
walls are smooth and carry no windows. A single recessed channel runs down
from the crown. Its top is bare metal, and all the lights sit below that.

    python3 -B taris_city.py survey.json m02af_02a.glb out
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOM = 'm02af_02a'
# Between the two apartment windows, in this room's coordinates.
EYE = np.array([60., 125., 1.6])
FACING = 135.
# A low sun in the gap between the towers. The engine traces its light and
# shadows through the apartment windows. Bearing and height in degrees, linear
# colour, the share of the usual haze it raises in the air, and how many metres
# from the camera that haze reaches.
SUN = (152., 11., [5.1, 1.8, .6], 6.5, 36.)
# The plane of the window glass: its outward normal and its distance along it.
# The haze stops there, so the view of the city stays clear.
GLASS = [-.5**.5, .5**.5, 0., 46.62]
SPAN = 230.   # Degrees of sky painted around FACING.
LOW, HIGH = -40., 75.
# The apartment is dim. Hold the city at a dusk level so that the room stays
# the brighter of the two. Windows sit a little above the sky.
DUSK, LAMPS = .60, .95
# The air is gold around the sun and violet away from it. Each shell takes one
# of BANDS tints, chosen by its bearing.
HAZE = np.array([[70, 66, 96.], [116, 74, 62.]])
BANDS = 8
FAR = 175.    # Beyond this many metres a tower uses the hazy, plainer sheets.
STREET = -170.
# The air traffic repeats after this many seconds. Each lane gives its nearest
# and farthest distance, its height, how many vehicles it has, their speed in
# metres a second, their flights in one timetable and whether they fly back.
# Every lane stays below the sun, so no vehicle throws a shadow into the room.
TIMETABLE = 120.
LANES = ((66, 90, -5.5, 4, 21., 4, False), (55, 95, -9., 4, 19., 3, True),
         (95, 180, 1., 6, 27., 2, False), (95, 180, -5., 6, 25., 2, True),
         (190, 330, 9., 9, 32., 1, False))


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def noise(rng, h, w, rows, cols):
    tile = rng.standard_normal((rows, cols), dtype=np.float32)
    return np.asarray(Image.fromarray(tile).resize((w, h), Image.Resampling.BICUBIC))


def save(folder, name, rgb, txi=None):
    Image.fromarray(np.clip(rgb, 0, 255).round().astype('u1')).save(folder/(name+'.tga'))
    if txi:
        (folder/(name+'.txi')).write_text(txi, encoding='ascii')


def sky(folder, rng):
    """The sunset over the Upper City: gold low down, slate above, and broken
    clouds in one flat layer, lit from the side and from below."""
    w, h = 4096, 2048
    elevation = np.linspace(HIGH, LOW, h, dtype=np.float32)[:, None]
    bearing = (FACING + SPAN*(.5-np.linspace(0, 1, w, dtype=np.float32)))[None, :]
    e, turn = np.radians(elevation), np.radians(bearing-SUN[0])
    sun = np.radians(SUN[1])
    # The angle from the sun, in degrees.
    away = np.degrees(np.arccos(np.clip(
        np.sin(e)*np.sin(sun)+np.cos(e)*np.cos(sun)*np.cos(turn), -1, 1)))
    warm = np.exp(-(away/46)**2)
    low = np.exp(-np.maximum(0, elevation)/13)
    high = smooth(4, 50, elevation)[..., None]
    rgb = np.array([112, 80, 96.])*(1-high) + np.array([46, 52, 82.])*high
    amber = low*(.34+.66*warm)
    rgb = rgb + amber[..., None]*(np.array([228, 116, 70.])-rgb)*.86
    rgb = rgb + (np.exp(-(away/13)**2)*.72)[..., None]*(np.array([255, 150, 92.])-rgb)
    rgb = rgb + (np.exp(-(away/4.5)**2)*.80)[..., None]*(np.array([255, 196, 142.])-rgb)
    rgb = rgb + (np.exp(-(away/1.7)**2)*.80)[..., None]*(np.array([255, 232, 206.])-rgb)

    # The cloud layer seen from below. X runs away from the viewer towards the
    # sun, so rows of cloud close up towards the horizon as real ones do.
    reach = 1/(np.sin(np.maximum(e, 0))+.075)
    x, y = reach*np.cos(e)*np.cos(turn), reach*np.cos(e)*np.sin(turn)
    tile = rng.standard_normal((256, 256)).astype(np.float32)

    def cover(x, y):
        total = 0
        for scale, gain in ((.42, 1.), (.93, .62), (2.1, .40), (4.7, .25), (10.5, .15), (23, .08)):
            u, v = x*scale*.62+scale*7.1, y*scale+scale*3.7
            i, j = np.floor(u).astype(int), np.floor(v).astype(int)
            s, t = u-i, v-j
            s, t = s*s*(3-2*s), t*t*(3-2*t)
            at = lambda a, b: tile[(i+a) % 256, (j+b) % 256]
            total = total + gain*((at(0, 0)*(1-s)+at(1, 0)*s)*(1-t)+(at(0, 1)*(1-s)+at(1, 1)*s)*t)
        return total
    warp = .22*cover(x*.5+40, y*.5+11)
    thick = smooth(.02, 1.25, cover(x+warp, y-warp*.6))
    # Light reaches a point through the cloud between it and the sun.
    path = .5*smooth(.02, 1.25, cover(x+warp+.34, y-warp*.6)) + .5*smooth(.02, 1.25, cover(x+warp+.8, y-warp*.6))
    lit = np.exp(-2.1*path)*(1-.55*thick)
    near = np.exp(-(away/38)**2)
    glow = (np.array([214, 104, 62.])*(1-near[..., None]) + np.array([255, 160, 98.])*near[..., None])
    shade = np.array([58, 52, 66.])*(1-.35*high)
    bright = np.clip(lit*(.42+.85*low+.55*near), 0, 1)[..., None]
    cloud = shade + bright*(glow-shade)
    # Thin edges shine when the sun stands behind them.
    rim = 4*thick*(1-thick)*np.exp(-(away/20)**2)
    cloud = cloud + (.7*rim)[..., None]*(np.array([255, 226, 168.])-cloud)
    fade = smooth(.5, 6, elevation)*(1-.35*smooth(48, 75, elevation))
    rgb = rgb + (np.minimum(1, 1.25*thick)*.90*fade)[..., None]*(cloud-rgb)
    down = smooth(2.5, -8, elevation)[..., None]
    rgb = rgb*(1-down) + 1.15*(HAZE[0]+(HAZE[1]-HAZE[0])*warm[..., None])*down
    save(folder, 'tc_sky', rgb + rng.normal(0, 1.1, (h, w, 1)))


def disc(city):
    """The sun itself, in the gap between the towers. Its halo is painted."""
    a, e = np.radians(SUN[:2])
    way = np.array([np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)])
    side = np.array([-np.sin(a), np.cos(a), 0])
    up = np.cross(way, side)
    t = np.linspace(0, 2*np.pi, 49)[:-1]
    # Flattened a little by the thick air near the horizon.
    ring = EYE + way*625 + 9.5*(np.cos(t)[:, None]*side + .93*np.sin(t)[:, None]*up)
    p = np.vstack((EYE+way*625, ring))
    k = np.arange(48)
    tri = np.column_stack((np.zeros(48, int), 1+(k+1) % 48, 1+k))
    if np.cross(p[tri[0, 1]]-p[0], p[tri[0, 2]]-p[0]) @ way > 0:
        tri = tri[:, ::-1]
    city.add('tc_sun', p, np.repeat(-way[None], 49, 0), np.full((49, 2), .5), tri, glow=6.)


def strips(folder, rng, name, rows, tints, odds, floor, widths=(12, 60)):
    """Dense broken rows of small lights on near black glass."""
    n = 1024
    rgb = np.full((n, n, 3), floor, np.float32)
    pitch = n/rows
    for row in range(rows):
        x = int(rng.integers(0, 40))
        while x < n-16:
            for _ in range(rng.integers(3, 10)):
                wide = int(rng.integers(*widths))
                tint = np.array(tints[rng.choice(len(tints), p=odds)])
                y, tall = int((row+.32)*pitch), int(pitch*rng.uniform(.26, .40))
                rgb[y:y+tall, x:min(x+wide, n-4)] = tint*rng.uniform(.35, 1)
                x += wide+int(rng.integers(5, 14))
            x += int(rng.integers(20, 130))
    save(folder, name, rgb)


def cladding(folder, rng):
    """Weathered shells with thin ledges and plate seams, without any windows.

    The original towers look smooth from the apartment, so the joints are thin
    and faint. The far sheet keeps only a trace of them.
    """
    n = 2048
    v = (np.arange(n)+.5)/n
    tall = np.zeros((n, n), np.float32)
    tint = np.zeros((n, n), np.float32)
    dirt = np.zeros((n, n), np.float32)
    rows = 8
    # Vertical joints line up from course to course, as cladding does. Joints
    # that step sideways on each course look like brickwork.
    grid = np.linspace(0, n, 13).astype(int)[:-1]
    for row in range(rows):
        top, split, end = (int(n*(row+f)/rows) for f in (0, .72, 1))
        for k, a in enumerate(grid):
            columns = np.arange(a, a+n//12) % n
            tint[top:end, columns] += rng.normal(0, 1.5)
            if k % 3 == 0 or rng.random() < .16:
                tall[top:end, np.arange(a, a+3) % n] = -.8
            # A few small plates and hatches in the narrow course.
            if rng.random() < .16:
                tall[split+8:end-4, columns[8:-8]] = rng.choice([-.3, .4])
                tint[split+8:end-4, columns[8:-8]] += rng.normal(0, 3)
        # Every fourth course carries a ledge. The others are thin joints.
        deep = row % 4 == 0
        tall[top:top+(12 if deep else 3)] = 1.5 if deep else -.7
        if deep:
            streak = np.clip(noise(rng, n, 1, 1, 170)[0]+.35*noise(rng, n, 1, 1, 600)[0], 0, 2)
            dirt[top:end] += np.exp(-np.arange(end-top)/110)[:, None]*streak
            dirt[top+12:top+20] += .8
    stain = 5*noise(rng, n, n, 9, 9) + 2.4*noise(rng, n, n, 6, 90) + 2*noise(rng, n, n, 90, 90)
    height = tall + .05*noise(rng, n, n, 260, 260)
    # Two strengths, so that the seams still shade when seen from far away.
    slope = [(np.roll(height, k, axis=i)-np.roll(height, -k, axis=i))*g
             for i in (1, 0) for k, g in ((2, .34),)]
    norm = np.sqrt(1+slope[0]**2+slope[1]**2)
    normal = 128+127*np.stack((slope[0]/norm, slope[1]/norm, 1/norm), -1)
    seam = np.clip(-1.8*tall-.8, 0, 1)   # The joints, not the lower plates.
    grain = rng.standard_normal((n, n))
    for name, colour in (('tc_shell', [122, 114, 131.]), ('tc_far', [122, 114, 131.]), ('tc_rust', [142, 92, 98.]),
                         ('tc_rib', [66, 66, 88.])):
        tone = stain + 2*grain + tint - 24*seam - 10*dirt + 6*np.clip(tall, 0, 1.6)
        rough = .50+.03*noise(rng, n, n, 40, 40)+.10*np.clip(dirt, 0, 1)
        sheets = {'': np.array(colour) + tone[..., None]*(.35 if name == 'tc_far' else 1), '_n': normal,
                  '_rm': 255*np.stack((rough, np.full_like(rough, .04), 1-.35*seam), -1)}
        if name == 'tc_far':
            sheets['_n'] = 128+(normal-128)*[.3, .3, 1]
        for kind, sheet in sheets.items():
            # The far towers and the narrow ribs need only half the detail.
            if name in ('tc_far', 'tc_rib'):
                sheet = sheet.reshape(n//2, 2, n//2, 2, 3).mean((1, 3))
            save(folder, name+kind, sheet)


def tubes(folder):
    """The original light strips: one amber row above four cyan rows."""
    n = 512
    t = (np.arange(n)+.5)/n*5
    core = np.exp(-(((t % 1)-.5)/.27)**4)[:, None]
    edge = np.where((t < 1)[:, None], [176, 104, 44], [30, 124, 150])
    rgb = edge*.55 + core*(np.where((t < 1)[:, None], [255, 226, 176], [222, 250, 255])-edge*.55)
    save(folder, 'tc_tube', np.repeat(rgb[:, None], 64, axis=1))
    for name, tint in (('tc_beacon', [255, 58, 40]), ('tc_sun', [255, 226, 170])):
        save(folder, name, np.full((16, 16, 3), tint, float))
    # Head lamps, tail lamps and cabin windows of the air traffic.
    lamps = np.repeat(np.array([[214, 236, 255], [255, 70, 40], [255, 214, 150.]]), 16, 0)
    save(folder, 'tc_lamp', np.repeat(lamps[None], 16, 0))


def ambient(folder):
    """Across: light on the surface, from violet shade to a warm glow. Down:
    one block of haze for each bearing, from violet air to gold."""
    level = np.linspace(0, 1, 256)[None, :, None]
    haze = np.linspace(0, 1, 32)[:, None, None]
    shade = np.array([76, 68, 100.])*level**.9*1.25 + np.array([120, 52, 24.])*smooth(.62, 1, level)
    blocks = [shade*(1-haze) + 2.7*haze*(HAZE[0]+(HAZE[1]-HAZE[0])*k/(BANDS-1)) for k in range(BANDS)]
    save(folder, 'tc_ambient', np.concatenate(blocks)*DUSK)


def dusk(p, n):
    """Light level and haze for each vertex. The engine traces the sun itself,
    so this holds only the light of the sky. The sun stands behind the towers,
    and the sides that face the apartment are in shade."""
    a = np.radians(SUN[0])
    sun = n @ [np.cos(a)*.98, np.sin(a)*.98, .2]
    level = .14 + .34*(.5+.5*n[:, 2])**1.3 + .13*np.maximum(0, -sun) + .42*np.maximum(0, sun)**1.5
    d = np.linalg.norm(p-EYE, axis=1)
    far = 1-np.exp(-np.maximum(0, d-75)/230)   # Clear of the nearby buildings.
    deep = smooth(-24, STREET, p[:, 2])*.9
    haze = (1-(1-far)*(1-deep)).clip(.02, .98)
    x, y = (p[:, :2].min(0)+p[:, :2].max(0))/2-EYE[:2]
    off = (np.degrees(np.arctan2(y, x))-SUN[0]+180) % 360-180
    band = round((BANDS-1)*np.exp(-(off/34)**2))
    # Stay half a sample inside the block, so that two tints never mix.
    return np.column_stack((level.clip(.01, .99), (band+(.5+31*haze)/32)/BANDS))


class City:
    def __init__(self):
        self.parts = {}

    def add(self, texture, p, n, uv, tri, *, lit=False, glow=0., uv2=None):
        """Merge everything which shares a material into one draw."""
        entry = self.parts.setdefault(texture, dict(p=[], n=[], uv=[], uv2=[], i=[], count=0,
                                                    lit=lit, glow=glow))
        n = n/np.maximum(1e-9, np.linalg.norm(n, axis=1, keepdims=True))
        entry['p'].append(p); entry['n'].append(n); entry['uv'].append(uv)
        entry['uv2'].append(dusk(p, n) if lit else np.zeros((len(p), 2)))
        entry['i'].append(np.asarray(tri).reshape(-1)+entry['count'])
        entry['count'] += len(p)

    def manifest(self, cuts):
        surfaces = []
        for texture, e in self.parts.items():
            s = dict(texture=texture, positions=np.concatenate(e['p']).round(4).tolist(),
                     normals=np.concatenate(e['n']).round(5).tolist(),
                     uv=np.concatenate(e['uv']).round(5).tolist(),
                     indices=np.concatenate(e['i']).tolist())
            if e['lit']:
                s.update(lightmap='tc_ambient', uv2=np.concatenate(e['uv2']).round(5).tolist())
            else:
                s['glow'] = [e['glow']*(DUSK if texture == 'tc_sky' else LAMPS)]*3
            surfaces.append(s)
        return dict(version=1, module='tar_m02af', room=ROOM, low=[-900.]*3, high=[900.]*3,
                    cuts=cuts, surfaces=surfaces)


def shell(city, x, y, radius, top, kind, phase=None, collar=None):
    """Turn one smooth shell. `phase` cuts the light channel at that bearing."""
    shoulder = top - radius*{'spire': 5.2, 'bullet': 2.9, 'dome': 1.25}[kind]
    crown = shoulder+(top-shoulder)*np.sin(np.linspace(0, np.pi/2, 9))
    # The upper shell overhangs the lower one with a crisp lip.
    collar = shoulder-radius*.8 if collar is None else collar
    lit = shoulder+.42*(top-shoulder)
    z = np.unique(np.r_[np.linspace(STREET, collar, 4), collar+.02, collar+.03*radius, crown, lit])
    t = np.clip((z-shoulder)/(top-shoulder), 0, 1)
    r = radius*np.sqrt(np.maximum(0, 1-t**{'spire': 1.5, 'bullet': 1.9, 'dome': 2.2}[kind]))
    r = r*np.where(z > collar+.01, 1., .93)
    # Columns around the shell: bearing and how far the column stands out.
    # Pairs of columns at one bearing give the channel and the ribs hard sides.
    half = .31
    if phase is None:
        ribs = [(1.0, .09), (2.6, .09), (4.2, .09)]
        columns = []
        start = 0.
    else:
        ribs = [(half+.085, .085), (1.45, .10), (np.pi, .13), (2*np.pi-1.45, .10), (2*np.pi-half-.085, .085)]
        columns = [(b, -.10) for b in np.linspace(-half, half, 5)]
        start = half
    for middle, wide in ribs:
        columns += [(b, 0.) for b in np.arange(start, middle-wide, .29)]
        columns += [(middle-wide, 0.), *((middle+k*wide, .055) for k in (-1, 0, 1)), (middle+wide, 0.)]
        start = middle+wide
    stop = 2*np.pi-(0 if phase is None else half)
    columns += [(b, 0.) for b in np.arange(start+.29, stop-.02, .29)] + [(stop, 0.)]
    if phase is None:
        columns.insert(0, (0., 0.))
    else:
        columns.append((stop, -.10))
    a, out = np.array(columns).T
    a = a+(phase or 0)
    # The ribs run over the crown and end at the lip. The channel goes on down.
    step = np.where(out > 0, out*smooth(collar, collar+.05*radius, z)[:, None], out)
    rr = r[:, None]*(1+step)
    p = np.stack((x+rr*np.cos(a), y+rr*np.sin(a), np.repeat(z[:, None], len(a), 1)), -1)
    slope = np.clip(-np.gradient(np.where(z > collar+.01, r, r/.93), z), 0, 30)[:, None]
    n = np.stack(np.broadcast_arrays(np.cos(a)[None], np.sin(a)[None], slope), -1)
    i = np.arange(p[..., 0].size).reshape(len(z), -1)
    quads = np.stack((i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]), -1)
    metres = np.stack((np.broadcast_to(a*radius, rr.shape), np.repeat(z[:, None], len(a), 1)), -1)
    # A step between two columns at one bearing faces along the wall.
    jump = np.abs(np.diff(a)) < 1e-6
    channel = np.zeros(len(a)-1, bool)
    if phase is not None:
        channel[:4] = True
    glass = (z[1:] <= lit+1e-6)

    distant = np.hypot(x-EYE[0], y-EYE[1]) > FAR
    wall, lamps = ('tc_far', 'tc_strip_far') if distant else ('tc_shell', 'tc_strip')

    def put(name, faces, scale, turn=None, **settings):
        q = faces.reshape(-1, 4)[:, [0, 1, 2, 0, 2, 3]]
        used, q = np.unique(q, return_inverse=True)
        normals, uv = n.reshape(-1, 3)[used], metres.reshape(-1, 2)[used]
        if turn is not None:
            normals = np.repeat(turn[None], len(used), 0)
            uv = np.column_stack((np.hypot(*(p.reshape(-1, 3)[used, :2]-[x, y]).T), uv[:, 1]))
        city.add(name, p.reshape(-1, 3)[used], normals, uv/scale, q, **settings)

    put(wall, quads[:, ~channel & ~jump], 26, lit=True)
    for k in np.flatnonzero(jump):
        # Rising steps face back along the wall, falling steps face forwards.
        sign = -1. if out[k+1] > out[k] else 1.
        put(wall, quads[:, k], 26, lit=True,
            turn=sign*np.array([-np.sin(a[k]), np.cos(a[k]), 0.]))
    if phase is not None:
        put('tc_rust', quads[~glass][:, channel], 16, lit=True)
        put(lamps, quads[glass][:, channel], [14, 40], glow=1.)


def mast(city, x, y, low, high, width):
    """A thin aerial on a crown, with four flat sides."""
    corner = np.array([[1, 0], [0, 1], [-1, 0], [0, -1]])*width
    for k in range(4):
        u, v = corner[k], corner[(k+1) % 4]
        p = np.array([[x+c[0]*g, y+c[1]*g, z] for c, g, z in
                      ((u, 1, low), (v, 1, low), (v, .35, high), (u, .35, high))])
        face = np.array([*(u+v), 0.])
        city.add('tc_rust', p, np.repeat(face[None], 4, 0), p[:, [0, 2]]/16, [[0, 1, 2, 0, 2, 3]], lit=True)


def tower(city, rng, x, y, radius, top, kind):
    """One lit channel per tower, with lower shells leaning on its flanks."""
    phase = np.arctan2(EYE[1]-y, EYE[0]-x) + rng.uniform(-.8, .8)
    shell(city, x, y, radius, top, kind, phase)
    seen = top+30
    for side in rng.permutation([-1, 1])[:rng.integers(1, 3)]:
        b = phase+side*rng.uniform(1.25, 1.9)
        shell(city, x+.60*radius*np.cos(b), y+.60*radius*np.sin(b), radius*rng.uniform(.50, .66),
              top-seen*rng.uniform(.28, .52), kind)
    # Aerials like those over the Upper City. The tallest carries the marker.
    tip = top
    for k in range(rng.integers(0, 4)):
        b, d = rng.uniform(0, 2*np.pi), .16*radius*k
        rise = radius*rng.uniform(.45, 1.1)*(1 if k == 0 else .6)
        mast(city, x+d*np.cos(b), y+d*np.sin(b), top-.35*radius, top+rise, .035*radius)
        tip = max(tip, top+rise) if k == 0 else tip
    if rng.random() < .75:
        beacon(city, [x, y, tip+.4],
               .0030*np.hypot(x-EYE[0], y-EYE[1]))


def beacon(city, at, size):
    p = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1.]])
    tri = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]]
    city.add('tc_beacon', p*size+at, p, np.full((6, 2), .5), tri, glow=1.4)


def model(path):
    """Yield each original mesh in room coordinates."""
    data = path.read_bytes()
    start = 20+struct.unpack_from('<I', data, 12)[0]
    j = json.loads(data[20:start])

    def read(index):
        a = j['accessors'][index]
        v = j['bufferViews'][a['bufferView']]
        kind = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
        width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.frombuffer(data, kind, a['count']*width, start+8+v.get('byteOffset', 0)
                             + a.get('byteOffset', 0)).reshape(-1, width)

    for node in j['nodes']:
        if 'mesh' not in node:
            continue
        x, y, z, w = node.get('rotation', [0, 0, 0, 1])
        turn = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                         [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                         [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        for part in j['meshes'][node['mesh']]['primitives']:
            at = part['attributes']
            p = read(at['POSITION']) @ turn.T + node.get('translation', [0, 0, 0])
            n = read(at['NORMAL']) @ turn.T
            # The converter stores Y up. The game has Z up.
            p, n = (np.column_stack((v[:, 0], -v[:, 2], v[:, 1])) for v in (p, n))
            yield (node['name'], j['materials'][part['material']]['name'], p, n,
                   read(at['TEXCOORD_0']), read(part['indices']).reshape(-1, 3).astype(int))


def refine(meshes, parts=4):
    """Round off the original meshes. Each triangle becomes a curved patch that
    follows the original smooth shading, so flat walls stay flat.

    Every edge gets one curve, shared by all the faces on it, also between two
    meshes. That keeps the joints closed. Hard edges follow the line where the
    two faces meet.
    """
    corner = np.concatenate([p[tri] for p, n, uv, tri in meshes])
    shade = np.concatenate([n[tri] for p, n, uv, tri in meshes])
    shade = shade/np.maximum(1e-9, np.linalg.norm(shade, axis=2, keepdims=True))
    face = np.cross(corner[:, 1]-corner[:, 0], corner[:, 2]-corner[:, 0])
    face /= np.maximum(1e-9, np.linalg.norm(face, axis=1, keepdims=True))
    # A few boxes are shaded as if they were round. Leave those flat.
    stray = np.einsum('tkc,tc->tk', shade, face) < .64
    bend = np.where(stray[..., None], face[:, None], shade)
    _, ids = np.unique((corner.reshape(-1, 3)/.004).round().astype(np.int64), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    around = {}
    for f, tri in enumerate(ids):
        for k in range(3):
            for a, b in ((k, (k+1) % 3), (k, (k+2) % 3)):
                around.setdefault((tri[a], tri[b]), []).append((bend[f, a], corner[f, a], corner[f, b]))
    pull = {}
    for key, sides in around.items():
        a, b = sides[0][1:]
        way = b-a
        normals = [sides[0][0]]
        for s in sides[1:]:
            if all(s[0] @ m < .985 for m in normals):
                normals.append(s[0])
        if len(normals) == 2:
            line = np.cross(*normals)
            line /= np.linalg.norm(line)
            step = line*(way @ line)
        elif len(normals) == 1:
            step = way-normals[0]*(way @ normals[0])
        else:
            step = way
        # A step far off the edge means that the shading is no guide here.
        long = np.linalg.norm(way)
        if long < 1e-6 or step @ way < .72*long*max(1e-9, np.linalg.norm(step)):
            step = way
        pull[key] = a+step/3
    w = np.array([(parts-i-j, i, j) for i in range(parts+1) for j in range(parts+1-i)])/parts
    at = {tuple(x): i for i, x in enumerate((w*parts).round().astype(int))}
    small = []
    for i in range(parts):
        for j in range(parts-i):
            k = parts-i-j
            small.append((at[k, i, j], at[k-1, i+1, j], at[k-1, i, j+1]))
            if i+j < parts-1:
                small.append((at[k-1, i+1, j], at[k-2, i+1, j+1], at[k-1, i, j+1]))
    small = np.array(small)
    done = 0
    for p, n, uv, tri in meshes:
        q, m, st = [], [], []
        for f in range(done, done+len(tri)):
            c, v = corner[f], ids[f]
            point = (w**3) @ c
            edges = np.zeros(3)
            for a, b in ((0, 1), (1, 0), (1, 2), (2, 1), (2, 0), (0, 2)):
                hold = pull[v[a], v[b]]
                edges = edges+hold
                point = point+3*(w[:, a]**2*w[:, b])[:, None]*hold
            middle = edges/6+(edges/6-c.mean(0))/2
            q.append(point+6*w.prod(1)[:, None]*middle)
            m.append(w @ shade[f])
            st.append(w @ uv[tri[f-done]])
        done += len(tri)
        steps = np.arange(len(tri))[:, None, None]*len(w)
        yield np.concatenate(q), np.concatenate(m), np.concatenate(st), (small+steps).reshape(-1, 3)


def building(p, n, tri):
    """Lay cladding on one original mesh, measured in metres."""
    q, m = p[tri].reshape(-1, 3), n[tri].reshape(-1, 3)
    a, b, c = p[tri].transpose(1, 0, 2)
    face = np.cross(b-a, c-a)
    face /= np.maximum(1e-9, np.linalg.norm(face, axis=1, keepdims=True))
    centre = (p.min(0)+p.max(0))/2
    radius = np.ptp(p[:, :2], axis=0).mean()/2
    flat = (np.abs(m.reshape(-1, 3, 3)-face[:, None]).max((1, 2)) < .08)
    level = np.abs(face[:, 2]) > .7
    side = np.column_stack((-face[:, 1], face[:, 0]))
    side /= np.maximum(1e-6, np.linalg.norm(side, axis=1, keepdims=True))
    straight = np.einsum('tkc,tc->tk', q.reshape(-1, 3, 3)[..., :2], side)
    angle = np.arctan2(*(q-centre)[:, [1, 0]].T).reshape(-1, 3)
    angle = angle[:, :1] + (angle-angle[:, :1]+np.pi) % (2*np.pi) - np.pi
    u = np.where(flat[:, None], straight, angle*radius).reshape(-1)
    uv = np.column_stack((u, q[:, 2]))
    roof = np.repeat(level, 3)
    uv[roof] = q[roof][:, :2]
    return q, m, uv/13, np.arange(len(q)).reshape(-1, 3)


def dome(city):
    bearings = np.radians(FACING + SPAN*(.5-np.linspace(0, 1, 73)))
    heights = np.radians(np.linspace(HIGH, LOW, 37))
    e, b = np.meshgrid(heights, bearings, indexing='ij')
    v = np.stack((np.cos(e)*np.cos(b), np.cos(e)*np.sin(b), np.sin(e)), -1)
    s, t = np.meshgrid(np.linspace(0, 1, 73), np.linspace(1, 0, 37))
    i = np.arange(73*37).reshape(37, 73)
    # Face inwards.
    tri = np.stack((i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]), -1).reshape(-1, 4)[:, [0, 1, 2, 0, 2, 3]]
    city.add('tc_sky', (EYE+v*640).reshape(-1, 3), -v.reshape(-1, 3),
             np.stack((s, t), -1).reshape(-1, 2), tri, glow=1.)


def skyline(city, rng, taken):
    """Rings of towers. Leave clear sky between them for the low sun."""
    placed, built = [], []
    for near, far, count, sizes in ((95, 165, 9, (7, 12)), (180, 300, 16, (10, 19)), (320, 520, 26, (14, 30))):
        tries = 0
        while count and tries < 4000:
            tries += 1
            bearing, d = np.radians(FACING+rng.uniform(-98, 98)), rng.uniform(near, far)
            x, y = EYE[:2] + d*np.array([np.cos(bearing), np.sin(bearing)])
            radius = rng.uniform(*sizes)
            if any(np.hypot(x-u, y-v) < radius+r+6 for u, v, r in placed+taken):
                continue
            kind = rng.choice(['spire', 'bullet', 'dome'], p=[.34, .42, .24])
            rise = {'spire': rng.uniform(.13, .34), 'bullet': rng.uniform(.02, .20),
                    'dome': rng.uniform(-.09, .05)}[kind]
            # Keep the sun and the brightest sky clear from both windows.
            off = abs(np.degrees(bearing)-SUN[0])-np.degrees(np.arctan(radius*1.6/d))
            if off < 7:
                kind, rise = 'dome', rng.uniform(-.06, .03)
            wide = radius*{'spire': .62, 'bullet': 1., 'dome': 1.5}[kind]
            tower(city, rng, x, y, wide, EYE[2]+d*rise, kind)
            placed.append((x, y, radius*1.5))
            # The lower shells reach up to 1.26 times as far as the tower.
            built.append((x, y, wide*1.26))
            count -= 1
        if count:
            raise ValueError(f'{count} towers did not fit between {near} and {far} m')
    return built


def hull(stations, sides=14):
    """Loft one closed body along +X. Each station gives x, half width, the
    height of its middle, its half height and how square its section is."""
    a = np.linspace(0, 2*np.pi, sides, endpoint=False)
    rings = []
    for x, wide, middle, tall, square in stations:
        c, s = np.cos(a), np.sin(a)
        rings.append(np.column_stack((np.full(sides, x), wide*np.sign(c)*np.abs(c)**square,
                                      middle+tall*np.sign(s)*np.abs(s)**square)))
    p = np.concatenate(rings)
    i = np.arange(len(p)).reshape(-1, sides)
    j = np.roll(i, -1, axis=1)
    tri = np.stack((i[:-1], i[1:], j[1:], j[:-1]), -1).reshape(-1, 4)[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
    face = np.cross(p[tri[:, 1]]-p[tri[:, 0]], p[tri[:, 2]]-p[tri[:, 0]])
    if (face*(p[tri].mean(1)-p.mean(0))).sum() < 0:
        tri, face = tri[:, ::-1], -face
    n = np.zeros_like(p)
    for k in range(3):
        np.add.at(n, tri[:, k], face)
    return p, n/np.maximum(1e-9, np.linalg.norm(n, axis=1, keepdims=True)), tri


def craft(kind):
    """Our own simple vehicles: an open speeder and a long air bus. The nose
    points along +X. Returns the pale hull, the dark trim and the lamps. Each
    lamp has its colour and its three half sizes."""
    if kind == 'speeder':
        pale = [hull([(3.0, .03, .02, .02, 1), (2.5, .42, .04, .13, .8), (1.3, .80, .10, .27, .7),
                      (-.6, .92, .16, .36, .7), (-2.0, .78, .20, .32, .7), (-2.5, .55, .22, .20, .8),
                      (-2.55, .03, .22, .03, 1)])]
        dark = [hull([(.95, .05, .40, .04, 1), (.45, .52, .50, .24, .8), (-.45, .58, .56, .30, .8),
                      (-1.4, .30, .48, .16, .9), (-1.7, .03, .44, .03, 1)])]
        pod, wide = [(.2, .05, .2, .05, 1), (0, .26, .2, .26, 1), (-2.4, .30, .24, .30, 1),
                     (-3.0, .20, .24, .20, 1), (-3.02, .03, .24, .03, 1)], 1.18
        lamps = [((2.45, y, .06), 0, (.22, .13, .10)) for y in (-.36, .36)]
        lamps += [((-3.1, y, .24), 1, (.34, .19, .19)) for y in (-wide, wide)]
    else:
        pale = [hull([(5.4, .06, -.1, .06, 1), (5.0, .8, .0, .45, .7), (3.7, 1.2, .15, .85, .55),
                      (-4.0, 1.25, .2, .95, .55), (-5.0, .9, .3, .6, .7), (-5.3, .06, .4, .06, 1)], 16)]
        # A raised spine, and a dark band that holds the cabin windows.
        dark = [hull([(2.6, .05, 1.0, .03, 1), (2.0, .4, 1.0, .22, .8), (-3.8, .45, 1.1, .3, .8), (-4.6, .05, 1.0, .05, 1)]),
                hull([(3.6, .8, .42, .2, .5), (3.2, 1.235, .42, .2, .3), (-3.7, 1.285, .44, .2, .3), (-4.1, .8, .44, .2, .5)])]
        pod, wide = [(1.0, .06, -.6, .06, 1), (.5, .36, -.6, .34, .9), (-4.2, .4, -.55, .4, .9),
                     (-5.0, .26, -.5, .26, 1), (-5.02, .04, -.5, .04, 1)], 1.55
        lamps = [((4.95, y, -.05), 0, (.2, .2, .12)) for y in (-.5, .5)]
        lamps += [((-5.1, y, -.5), 1, (.4, .25, .25)) for y in (-wide, wide)]
        lamps += [((x, side*1.26, .43), 2, (.27, .06, .1)) for side in (-1, 1) for x in np.arange(-3.3, 3, .72)]
    for side in (-1, 1):
        p, n, tri = hull(pod, 10)
        dark.append((p+[0, side*wide, 0], n, tri))
    return pale, dark, lamps


def lamp(at, tint, half, boxy):
    """One glowing solid, a lozenge for a lamp or a flat box for a window."""
    x, y, z = half
    square = .15 if boxy else 1
    p, n, tri = hull([(x*s, y*w, 0, z*w, square) for s, w in ((1, .5), (.8, 1), (-.8, 1), (-1, .5))], 8)
    return p+at, n, np.full((len(p), 2), [(tint+.5)/3, .5]), tri


def lane(rng, taken, near, far, level):
    """The smoothest course round the view that keeps clear of every tower."""
    off = np.radians(np.arange(-100, 100.1, 2))
    reach = np.arange(near, far+.1, 1.)
    b = np.radians(FACING)+off
    x = EYE[0]+reach[:, None]*np.cos(b)
    y = EYE[1]+reach[:, None]*np.sin(b)
    room = np.min([np.hypot(x-u, y-v)-r for u, v, r in taken], axis=0)
    cost = np.maximum(0, 7-room)**2 + 1e4*(room < 2)
    # Walk across the bearings and move up to 4 steps nearer or farther.
    total, back = cost[:, 0], []
    steps = np.arange(-4, 5)
    for k in range(1, len(off)):
        came = np.clip(np.arange(len(reach))[:, None]+steps, 0, len(reach)-1)
        price = total[came]+.6*steps**2
        pick = price.argmin(1)
        back.append(came[np.arange(len(reach)), pick])
        total = price.min(1)+cost[:, k]
    path = [int(total.argmin())]
    for step in reversed(back):
        path.append(int(step[path[-1]]))
    d = np.pad(reach[path[::-1]], 6, mode='edge')
    soft = np.exp(-(np.arange(-6, 7)/2.5)**2)
    d = np.convolve(d, soft/soft.sum(), mode='valid')
    x, y = EYE[0]+d*np.cos(b), EYE[1]+d*np.sin(b)
    room = min((np.hypot(x-u, y-v)-r).min() for u, v, r in taken)
    if room < 3:
        raise ValueError(f'No clear course between {near} and {far} m, best {room:.1f} m')
    return np.column_stack((x, y, level+.6*np.sin(3*off+rng.uniform(0, 6))))


def flights(course, speed, every, phase):
    """Keys for one vehicle that flies `course` every `every` seconds. Between
    its flights it waits far below the city."""
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(course, axis=0), axis=1))]
    spent = length[-1]/speed
    if spent > every-1:
        raise ValueError(f'A flight of {spent:.0f} s does not fit in {every} s')
    way = np.gradient(course, axis=0)
    yaw = np.unwrap(np.arctan2(way[:, 1], way[:, 0]))
    bank = np.clip(-np.gradient(yaw)/np.gradient(length)*speed*speed/9.8, -.45, .45)

    def pose(t):
        t = (t+phase) % every
        if t > spent:
            return [*course[0][:2], -600.], [0., 0., 0., 1.]
        s = t*speed
        place = [np.interp(s, length, course[:, k]) for k in range(3)]
        y, b = np.interp(s, length, yaw)/2, np.interp(s, length, bank)/2
        # The bank turns about the nose first, then the heading about Z.
        return place, [np.cos(y)*np.sin(b), np.sin(y)*np.sin(b), np.sin(y)*np.cos(b), np.cos(y)*np.cos(b)]

    times = set(np.arange(0, TIMETABLE+.5, 1.).tolist())
    for k in range(int(TIMETABLE/every)+2):
        for edge in (k*every-phase, k*every-phase+spent):
            times |= {edge-.002, edge+.002}
    keys, last = [], None
    for t in sorted(x for x in times if 0 <= x <= TIMETABLE):
        place, turn = pose(t if t < TIMETABLE else 0.)
        # A turn and its negative are the same. Keep neighbours close.
        if last is not None and np.dot(turn, last) < 0:
            turn = [-v for v in turn]
        last = turn
        keys.append(dict(at=round(float(t), 4), place=[round(float(v), 4) for v in place],
                         turn=[round(float(v), 6) for v in turn]))
    return keys


def surface(texture, pieces, **settings):
    count, out = 0, dict(texture=texture, positions=[], normals=[], uv=[], indices=[], **settings)
    for p, n, uv, tri in pieces:
        out['positions'] += np.round(p, 4).tolist()
        out['normals'] += np.round(n, 5).tolist()
        out['uv'] += np.round(uv, 4).tolist()
        out['indices'] += (tri.reshape(-1)+count).tolist()
        count += len(p)
    return out


def traffic(rng, taken):
    """Air traffic between the towers. The Upper City plays the sound of it."""
    movers, ahead = [], np.array([np.cos(np.radians(FACING)), np.sin(np.radians(FACING))])
    for near, far, level, count, speed, times, back in LANES:
        course = lane(rng, taken, near, far, level)
        course = course[::-1] if back else course
        every = TIMETABLE/times
        slots = (np.arange(count)+rng.uniform(.15, .75, count))/count*every
        # Farther vehicles are a little larger, or they would be mere specks.
        size, glare = (1.1, 1.) if near < 90 else (1.4, 1.5) if near < 190 else (1.5, 3.)
        for k, phase in enumerate(slots):
            pale, dark, lamps = craft('bus' if k % 4 == 3 else 'speeder')
            surfaces = []
            # Beyond 190 metres only the lamps are large enough to see.
            for sheet, parts in (('tc_shell', pale), ('tc_rust' if k % 4 == 1 else 'tc_rib', dark)) if near < 190 else ():
                body = surface(sheet, [(p*size, n, p[:, [0, 2]]/9+[k*.13, .2], tri) for p, n, tri in parts],
                               lightmap='tc_ambient')
                # One haze for the whole vehicle, as thick as on the towers
                # behind it. With less, a hull in shade looks brown.
                normals = np.concatenate([n for _, n, _ in parts])
                middle = np.repeat((EYE+[*(near+90)*ahead, level])[None], len(normals), 0)
                # A little extra light keeps the hull apart from the towers.
                shade = dusk(middle, normals)+[.22, 0]
                body['uv2'] = shade.clip(.01, .99).round(5).tolist()
                surfaces.append(body)
            lights = [lamp(np.array(at)*size, tint, np.array(half)*size*(1 if tint == 2 else glare), tint == 2)
                      for at, tint, half in lamps]
            surfaces.append(surface('tc_lamp', lights, glow=[2.6]*3))
            movers.append(dict(surfaces=surfaces, keys=flights(course, speed, every, phase)))
    return dict(seconds=TIMETABLE, movers=movers)


def build(survey, glb, dest):
    dest.mkdir(parents=True)
    room, = [r for r in json.loads(survey.read_text())['facts']['room_survey']['rooms'] if r['room'] == ROOM]
    cuts = {}
    for mesh in room['meshes']:
        cuts[mesh['node']] = cuts.get(mesh['node'], 0)+mesh['triangles']
    rng = np.random.default_rng(21505)
    city, taken, found = City(), [], {}
    dome(city)
    disc(city)
    near, sheets = [], []
    for name, texture, p, n, uv, tri in model(glb):
        found[name] = found.get(name, 0)+len(tri)
        if texture.startswith(('lts_sky', 'lts_bsky')):
            continue
        if texture == 'lts_lite08':
            city.add('tc_tube', p, n, uv, tri, glow=1.)
        elif texture == 'lmi_lite04':
            # The original window strips, on their original coordinates. The new
            # tile holds 16 rows where the old one held 4.
            near.append((p, n, uv/4, tri))
            sheets.append(('tc_window', dict(glow=1.)))
        else:
            near.append(building(p, n, tri))
            # The crowns are raised plates over a dark inner shell, which shows
            # between them as a Y. A dark rib runs above each light channel.
            rib = (texture, len(tri)) in (('lts_pwall01i', 72), ('lts_bwall04i', 48))
            sheets.append(('tc_rib' if rib else 'tc_shell', dict(lit=True)))
        middle, half = (p.min(0)+p.max(0))/2, np.ptp(p[:, :2], axis=0).max()/2
        taken.append((*middle[:2], half))
    if found != cuts:
        raise ValueError('The model does not match the survey')
    for (sheet, settings), (p, n, uv, tri) in zip(sheets, refine(near)):
        city.add(sheet, p, n, uv, tri, **settings)
    towers = skyline(city, rng, taken)
    sky(dest, rng)
    strips(dest, rng, 'tc_strip', 16, [[96, 168, 255], [120, 224, 240], [226, 238, 255], [150, 124, 240]],
           [.42, .30, .20, .08], [16, 13, 20.])
    strips(dest, rng, 'tc_strip_far', 16, [[96, 168, 255], [120, 224, 240], [226, 238, 255], [150, 124, 240]],
           [.42, .30, .20, .08], [46, 36, 48.])
    strips(dest, rng, 'tc_window', 16, [[255, 246, 230], [226, 200, 164], [190, 204, 222]],
           [.62, .22, .16], [9, 9, 12.], (8, 30))
    cladding(dest, rng)
    tubes(dest)
    ambient(dest)
    manifest = city.manifest(cuts)
    bearing, height, colour, air, reach = SUN
    a, e = np.radians([bearing, height])
    way = [np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)]
    manifest['traffic'] = traffic(np.random.default_rng(7), taken+towers)
    manifest['sun'] = dict(way=[float(v) for v in way], rgb=colour, air=air, reach=reach, glass=GLASS)
    (dest/f'{ROOM}.json').write_text(json.dumps(manifest))
    print({s['texture']: len(s['indices'])//3 for s in manifest['surfaces']})


if __name__ == '__main__':
    build(*map(Path, sys.argv[1:4]))
