"""Build original static room surfaces with tiled materials and baked vertex light."""
from collections import defaultdict
from pathlib import Path
import json
import shutil
import struct
import subprocess
import tomllib

import numpy as np
from PIL import Image

import alignment
import deck_light
from finishes import RELIEF_TXI, SATIN, finish


def unit(v):
    return v / np.maximum(1e-10, np.linalg.norm(v, axis=-1, keepdims=True))


class Kit:
    def __init__(self):
        self.groups = defaultdict(list)

    def grid(self, mat, p, n, uv):
        rows, cols = p.shape[:2]
        i = np.arange(rows * cols).reshape(rows, cols)[:-1, :-1].reshape(-1, 1)
        faces = i + [0, 1, cols, cols, 1, cols + 1]
        self.groups[mat].append((p.reshape(-1, 3), n.reshape(-1, 3),
                                 uv.reshape(-1, 2), faces.reshape(-1, 3)))

    def box(self, mat, center, size, bevel=.006, step=.16, tilt=0., warp=None, roll=0.,
            transform=None, mapping=None):
        """A rolled edge, with optional cloth deformation in local coordinates."""
        half = np.asarray(size) * .5
        r = min(bevel, .99 * min(half))
        core = half - r
        cs, sn = np.cos(tilt), np.sin(tilt)
        rotate = np.array([[1, 0, 0], [0, cs, sn], [0, -sn, cs]])
        if roll:
            cs, sn = np.cos(roll), np.sin(roll)
            rotate = rotate @ np.array([[cs, 0, -sn], [0, 1, 0], [sn, 0, cs]])

        def ticks(h):
            count = max(2, int(np.ceil((2 * h - 2*r) / step)) + 1)
            edge = np.array([h - r*.52, h]) if r > .013 else np.array([h])
            return np.r_[-edge[::-1], np.linspace(-h+r, h-r, count), edge]

        axes = [ticks(h) for h in half]
        for face in range(3):
            for sign in (-1, 1):
                u, v = (face+sign) % 3, (face-sign) % 3
                s, t = np.meshgrid(axes[u], axes[v])
                q = np.empty((*s.shape, 3))
                q[..., face], q[..., u], q[..., v] = sign*half[face], s, t
                base = q.clip(-core, core)
                n = unit(q-base)
                p = base + n*r
                if warp:
                    p = warp(p)
                    dt, ds = np.gradient(p, axis=(0, 1))
                    n = unit(np.cross(ds, dt))
                p = p @ rotate + center
                uv = p[..., [u, v]]
                if mat == 'rs_slat':
                    uv = .5 + (p[..., [0, 2]] - np.asarray(center)[[0, 2]]) / half[[0, 2]] * .49
                if mapping:
                    uv = mapping(p)
                n = n @ rotate
                if transform:
                    p, n = transform(p, n)
                self.grid(mat, p, n, uv)

    def dial(self, mat, x, y, z, radius, depth, count=24):
        """A circular fitting facing into the room along +Y."""
        a = np.linspace(0, -np.pi*2, count+1)
        r = np.array([.001, .86, 1., 1.])[:, None]*radius
        yoff = np.array([.5, .5, .28, -.5])[:, None]*depth
        p = np.stack(np.broadcast_arrays(x+r*np.cos(a), y+yoff, z+r*np.sin(a)), -1)
        dt, ds = np.gradient(p, axis=(0, 1))
        self.grid(mat, p[:, ::-1], unit(np.cross(dt, ds))[:, ::-1], p[:, ::-1, [0, 2]])

    def collect(self):
        for name, chunks in self.groups.items():
            vertices, normals, uv, faces = zip(*chunks, strict=True)
            starts = np.cumsum([0] + [len(v) for v in vertices[:-1]])
            yield (name, np.concatenate(vertices), np.concatenate(normals),
                   np.concatenate(uv), np.concatenate([f+i for f, i in zip(faces, starts, strict=True)]))


def style(path):
    with Path(path).open('rb') as source:
        data = tomllib.load(source)
    palette = {name: (tuple(rgb), rough, metal, glow)
               for name, (rgb, rough, metal, glow) in data['materials'].items()}
    return palette, data.get('emitters', {})


def add_meshes(kit, path, origin, bounds, required, allowed, *, refine=None, yaw=0.0,
               length_scale=1.0, radius=0., grade=0., shoulder=None):
    """Weld Blender corners only when position, normal and UV all match."""
    if not np.isfinite([length_scale, radius, grade]).all() or length_scale <= 0:
        raise ValueError('Use finite alignment parameters and a positive length scale')
    with np.load(path, allow_pickle=False) as parts:
        missing = required.difference(parts.files)
        if missing:
            raise ValueError(f'{path} lacks required materials {sorted(missing)}')
        for name, data in parts.items():
            if name not in allowed:
                raise ValueError(f'Unexpected material {name} in {path}')
            if (data.ndim != 3 or data.shape[1:] != (3, 8) or not len(data)
                    or not np.isfinite(data).all()):
                raise ValueError(f'Bad geometry for {name}')
            if refine is not None:
                data = refine(name, data)
            if radius:
                if ((data[:,:,1]/radius >= 1).any()
                        or np.max(np.abs(data[:,:,0]))*length_scale > np.pi*abs(radius)):
                    raise ValueError('Part crosses the bend centre or wraps around it')
                # Cap the chord angle at 1.83 degrees (1.4 mm sag on
                # the outside of the Spire bends). Leave short edges alone.
                data = alignment.subdivide(data, abs(radius)*.032/length_scale)
            vertices, indices = np.unique(data.reshape(-1, 8), axis=0, return_inverse=True)
            p, n, uv = np.split(vertices, [3, 6], axis=1)
            if length_scale != 1 or radius or grade:
                alignment.align(p, n, length_scale, radius, grade)
            if yaw:
                angle = np.deg2rad(yaw)
                c, s = np.cos(angle), np.sin(angle)
                rotation = np.array([[c,s,0],[-s,c,0],[0,0,1]])
                p, n = p @ rotation, n @ rotation
            if shoulder:
                cx, cy, bend_radius, extension = shoulder
                centre = np.array([cx, cy]) - origin[:2]
                p, n = p.astype(float), n.astype(float)
                p[:, 2] += origin[2]
                alignment.ease_shoulder(p, n, centre, bend_radius, extension)
                p[:, 2] -= origin[2]
            if (np.any(p < bounds[0]) or np.any(p > bounds[1])
                    or not np.allclose(np.linalg.norm(n, axis=1), 1, atol=.001)):
                raise ValueError(f'Check clearance and normals for {name} in {path}')
            kit.groups[name].append((p.astype(float) + origin, n.astype(float),
                                     uv.astype(float), indices.reshape(-1, 3)))


def split_strips(triangles, spacing):
    """Integrate long light strips by area, even on a two-triangle face."""
    # Bisect only long edges. The fragments are for the bake alone.
    complete = []
    while len(triangles):
        lengths = np.linalg.norm(np.roll(triangles,-1,axis=1)-triangles, axis=2)
        split = lengths.max(axis=1) > spacing
        complete.append(triangles[~split])
        i = lengths[split].argmax(axis=1)
        tri = triangles[split]
        a,b,c = (tri[np.arange(len(i)),(i+j)%3] for j in range(3))
        mid = .5*(a+b)
        triangles = np.concatenate((np.stack((a,mid,c),1),np.stack((mid,b,c),1)))
    return np.concatenate(complete)


def emitters(parts, power, floor_map=False):
    """Bin emitting faces in room space, keeping opposite faces separate."""
    patches = []
    for name, p, _, _, indices in parts:
        if name not in power:
            continue
        strips = floor_map and name in ('rs_white','rs_cove')
        spacing = (.055 if name == 'rs_cove' else .09) if strips else .18
        triangles = p[indices]
        if strips:
            triangles = split_strips(triangles, spacing*.65)
        a, b, c = triangles.transpose(1,0,2)
        center = (a+b+c)/3
        normal = np.cross(b-a, c-a)*.5
        area = np.linalg.norm(normal, axis=1)
        axis = np.argmax(abs(normal), axis=1)
        direction = axis + 3*(normal[np.arange(len(axis)), axis] > 0)
        keys = np.column_stack((np.floor(center/spacing), direction))
        _, group = np.unique(keys, axis=0, return_inverse=True)
        # Area-weighted centers avoid bias toward densely tessellated bevels.
        cells = np.zeros((group.max()+1, 7))
        np.add.at(cells, group.ravel(), np.column_stack((center*area[:, None], normal, area)))
        cells = cells[cells[:, 6] > (.00036 if strips else .0015)]
        if name == 'rs_cove' and strips:
            # Only the room-facing lens is exposed on the step.
            cells = cells[cells[:, 0]*cells[:, 3] < 0]
        if not len(cells):
            continue
        weight = cells[:, 6:]
        flux = weight*power[name]
        if strips:
            center = cells[:, :3]/weight
            if name == 'rs_cove':
                flux *= 1.65
            else:
                # The seat markers are exposed. The bunk strip is
                # recessed behind a lip, with a much smaller return.
                marker = (center[:, 1] > 1.6) & (center[:, 1] < 4.1) & (center[:, 2] < -.9)
                flux[marker] *= 1.8
        patches.append(np.hstack((cells[:, :3]/weight, unit(cells[:, 3:6]), flux)))
    return np.vstack(patches) if patches else np.empty((0, 8))


def panel_frame(spec, bounds):
    """Tilt a face-up rectangle around local X, then turn around room Z (degrees)."""
    x, y, z, yaw, tilt, width, height = spec
    if min(width, height) <= 0:
        raise ValueError('Check panel dimensions')
    centre = np.array([x, y, z])
    a, b = np.radians([yaw, tilt])
    u = np.array([np.cos(a), np.sin(a), 0.])
    v = np.array([-np.sin(a)*np.cos(b), np.cos(a)*np.cos(b), np.sin(b)])
    extent = (np.abs(u)*width + np.abs(v)*height) / 2
    if np.any(centre - extent < bounds[0]) or np.any(centre + extent > bounds[1]):
        raise ValueError(f'Panel extends outside the room at {centre}')
    return centre, u, v


def instrument_glass(panels, bounds):
    """Batch clear cover plates over live instruments, outside the lighting bake."""
    panes = Kit()
    uv = np.array([[[0., 0.], [1., 0.]], [[0., 1.], [1., 1.]]])
    for spec in panels:
        centre, u, v = panel_frame(spec, bounds)
        axes = np.stack((u * spec[5], v * spec[6]))
        points = centre + (uv - .5) @ axes
        panes.grid('rs_pane', points, np.broadcast_to(np.cross(u, v), points.shape), uv)
    glass = surface(next(panes.collect()))
    glass['glow'] = [.001]*3
    return glass


def panel_lamps(spec, bounds):
    """Sample a retained rectangular emitter without adding a mesh to the room.

    Share the mesh emitter units so subdividing a face preserves total flux.
    """
    centre, u, v = panel_frame(spec[:7], bounds)
    width, height, cool, warm = spec[5:]
    if min(cool, warm) < 0 or max(cool, warm) <= 0:
        raise ValueError('Check light panel cool/warm power')
    nx, ny = np.ceil(np.array([width, height]) / .18).astype(int)
    i, j = np.mgrid[:nx, :ny].reshape(2, -1, 1)
    lamps = np.empty((nx*ny, 8))
    lamps[:, :3] = (centre + ((i+.5)/nx-.5)*width*u + ((j+.5)/ny-.5)*height*v)
    lamps[:, 3:6] = np.cross(u, v)
    lamps[:, 6:] = np.array([cool, warm]) * (width*height/(nx*ny))
    return lamps


def stationary_parts(prop, nodes, anchor, yaw, bounds):
    """Place rigid fixture nodes for shadow, emitter and reflection rays only."""
    parts = prop['rig']['parts']
    if (not isinstance(nodes, list) or not nodes or any(
            not isinstance(key, str) or key not in parts for key in nodes)
            or len(set(nodes)) != len(nodes)):
        raise ValueError(f"Expected distinct stationary nodes for {prop['template']}")
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    rotation = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    for key in nodes:
        for surface in parts[key]['surfaces']:
            p = np.asarray(surface['positions']) @ rotation + anchor
            if np.any(p < bounds[0]) or np.any(p > bounds[1]):
                raise ValueError(f"Check {prop['template']} placement for the light bake")
            yield (surface['texture'], p, np.asarray(surface['normals']) @ rotation,
                   None, np.asarray(surface['indices']).reshape(-1, 3))


def visibility(parts, baker, palette, probe_box, power, floor_map=False, size=256, panels=()):
    pos = np.concatenate([p for _, p, *_ in parts])
    norm = np.concatenate([n for _, _, n, *_ in parts])
    starts = np.cumsum([0] + [len(p) for _, p, *_ in parts[:-1]])
    tri = np.concatenate([part[-1] + i for part, i in zip(parts, starts, strict=True)])
    print(f"{len(pos):,} samples, {len(tri):,} bake triangles, {len(set(p[0] for p in parts))} materials")
    lamps = emitters(parts, power, floor_map)
    if panels:
        lamps = np.vstack([lamps, *panels])
    # Reflectance is linear. The diffuse return falls off with the metal
    # fraction. The probe sees bright lamp glass but no screen artwork.
    finishes = []
    for name, p, *_ in parts:
        color, rough, metal, glow = palette[name]
        rgb = np.power(np.array(color)/255, 2.2) * (1-.68*metal)
        # The artwork is supplied separately. Use its average signal for
        # specular rays instead of the palette's black placeholder.
        if name in ('rs_radar', 'rs_scope'):
            rgb = [.135, .035, .003]
        elif name == 'rs_vitals':
            rgb = [.016, .051, .055]
        finishes.append(np.broadcast_to([*rgb, 4.5*glow], (len(p), 4)))
    header = struct.pack("=5I9f", 0x52424b33, len(pos), len(tri), len(lamps), size,
                         *np.asarray(probe_box).ravel())
    buf = (header + pos.astype("=f4").tobytes() + norm.astype("=f4").tobytes()
           + tri.astype("=u4").tobytes() + lamps.astype("=f4").tobytes()
           + np.concatenate(finishes).astype("=f4").tobytes())
    out = subprocess.run([baker], input=buf, stdout=subprocess.PIPE, check=True)
    values = np.frombuffer(out.stdout, dtype="=f4")
    grid = 24*96*64*2
    if values.size != len(pos)*6 + 2*6*size*size*3 + grid or not np.isfinite(values).all():
        raise ValueError("Invalid lighting bake. Recompile tools/remaster/occlusion.cpp")
    lighting = values[:len(pos)*6].reshape(len(pos), 6)
    probe = values[len(pos)*6:-grid].reshape(2, 6, size, size, 3)
    return np.split(lighting, starts[1:]), probe, values[-grid:].reshape(24, 96, 64, 2)


def cabin_density():
    """Fine haze near the overhead return and the two banks of bunk lights."""
    z,y,x = np.ogrid[:24,:96,:64]
    roof = np.clip(((z+.5)/24-.48)/.42,0,1)
    intake = np.exp(-((x-24)/11)**2-((y-12)/16)**2-((z-19)/5)**2)
    # Air spills down and inwards as it moves away from the forward wall.
    banks = np.exp(-((abs(x-31.5)-14)/6)**2-((y-8)/12)**2-((z+.26*y-17)/4.5)**2)
    desk = np.exp(-((x-36)/13)**2-((y-83)/9)**2-((z-14)/4.0)**2)
    draft = .15*np.sin(.17*x+.13*y+.58*z)+.08*np.sin(.27*x-.25*y)
    return np.clip(roof*(.45+draft)+.58*intake+.94*banks+.54*desk,0,1)


def cabin_motes(folder):
    """Anchors in open air. Only the GPU expands them into visible quads."""
    rng = np.random.default_rng(4813)
    # Bounds leave clearance for drift at the headwall and above the desk.
    fields = [
        (70, (-3.8,-5.52,-.22), (-.82,-3.36,1.10)),
        (62, (.32,-5.52,-.22), (3.02,-3.36,1.10)),
        (78, (-2.40,4.45,.06), (2.96,6.26,1.13)),
        (32, (-4.08,-2.85,.17), (-2.99,3.37,1.03)),
        (34, (-2.26,-3.15,.49), (2.00,4.24,1.22)),
    ]
    anchors = np.concatenate([rng.uniform(lo,hi,(count,3)) for count,lo,hi in fields])
    count = len(anchors)
    p = anchors.repeat(4,axis=0)
    n = np.tile([0.,0.,1.],(4*count,1))
    uv = np.tile([[0.,0.],[1.,0.],[1.,1.],[0.,1.]],(count,1))
    faces = 4*np.arange(count)[:,None] + [0,1,2,0,2,3]
    entry = surface(('rs_motes',p,n,uv,faces))
    entry['lightmap'] = 'rs_ambient'
    entry['uv2'] = rng.random((count,2)).round(5).repeat(4,axis=0).tolist()
    entry['glow'] = [.001]*3  # Exclude the anchors from shadow geometry.
    Image.new('RGB',(8,8)).save(folder/'rs_motes.tga')
    (folder/'rs_motes.txi').write_text('blending additive\nair_motes 1\n',encoding='ascii')
    return entry


def air_density(probe, pockets):
    """Sample room-local concentrations at the centres of the irradiance voxels."""
    _, lo, hi = np.asarray(probe)
    z, y, x = np.ogrid[:24, :96, :64]
    xyz = [a + (b-a)*(i+.5)/i.size for i, a, b in zip((x, y, z), lo, hi, strict=True)]
    density = np.zeros((24, 96, 64))
    for centre, radii, amount in pockets:
        distance2 = sum(((v-c)/r)**2 for v, c, r in zip(xyz, centre, radii, strict=True))
        density += amount * np.maximum(0., 1.-distance2)**3
    return density.clip(0, 1)


def atmosphere(folder, air, world_box, density=None, strength=(.013, 1.65)):
    """Store cool and warm irradiance in a shared lightmap companion."""
    # Suppress isolated bright voxels at the emitter faces. Soften the
    # shadow transitions over one cell without wrapping across the room.
    # Keep the long aisle clear. Emphasize local light around the actual
    # emitters over the broad, low-intensity contribution of distant lamps.
    field = air.clip(0, 4)
    field *= .32 + .68*field/(.24+field)
    for axis in range(3):
        padded = np.pad(np.moveaxis(field, axis, 0), ((1, 1), (0, 0), (0, 0), (0, 0)), mode='edge')
        field = np.moveaxis(.2*padded[:-2]+.6*padded[1:-1]+.2*padded[2:], 0, axis)
    tiles = field.reshape(4, 6, 96, 64, 2).transpose(0, 2, 1, 3, 4)
    atlas = np.zeros((384, 384, 3), dtype='uint8')
    atlas[..., :2] = np.rint(255*np.sqrt(tiles.reshape(384, 384, 2)/4))
    if density is not None:
        slices = density.reshape(4,6,96,64).transpose(0,2,1,3)
        atlas[..., 2] = np.rint(255*slices.reshape(384,384))
    # KJK uploads TGA rows bottom first.
    Image.fromarray(atlas[::-1]).save(folder / 'rs_ambient_air.tga')
    settings = ''.join(f'air_{side}_{axis} {value:.5f}\n'
                       for side, point in zip(('min', 'max'), world_box[1:], strict=True)
                       for axis, value in zip('xyz', point, strict=True))
    (folder / 'rs_ambient_air.txi').write_text(
        settings+'air_extinction %g\nair_intensity %g\n' % strength, encoding='ascii')


def reflections(folder, palette, probe, world_box, sides, polish, tuning=None):
    """Uncompressed RGB TPC with six faces, each followed by its mip chain."""
    for name, cube in zip(('rs_gloss', 'rs_satin'), probe, strict=True):
        size = cube.shape[1]
        header = struct.pack('<IfHHBB', 0, 0, size, 6*size, 2, size.bit_length())
        with (folder / (name+'.tpc')).open('wb') as stream:
            stream.write(header.ljust(128, b'\0'))
            for face in cube:
                # Preserve the contrast between strip lights and dimmer panels.
                # The per-material gain restores the energy in linear space.
                linear = face * 1.05
                while True:
                    stream.write((255*linear.clip(0, 1)**(1/2.2)).round().astype('u1').tobytes())
                    if len(linear) == 1:
                        break
                    half = len(linear)//2
                    linear = linear.reshape(half, 2, half, 2, 3).mean(axis=(1, 3))
    settings = ''.join(f'{prefix}_{axis} {value:.5f}\n'
                       for prefix, point in zip(('probe', 'probe_min', 'probe_max'), world_box, strict=True)
                       for axis, value in zip('xyz', point, strict=True))
    for i, (x, z) in enumerate(sides):
        settings += f'probe_side_x{i} {x:.7f}\nprobe_side_z{i} {z:.7f}\n'
    if polish:
        # Reflect the cabin on the instrument glass without changing a
        # pixel of the emissive artwork. Only the viewport is transparent.
        covers = {'rs_pane': (.037,.006), 'rs_radar': (.023,.011),
                  'rs_scope': (.023,.011), 'rs_vitals': (.019,.013),
                  'rs_meter': (.024,.012), 'rs_plot': (.039,.014),
                  'rs_orbit': (.032,.012), 'rs_relay': (.032,.012)}
        for name, (f0, blur) in covers.items():
            if name not in palette:
                continue
            pane = name == 'rs_pane'
            gain = .76 if pane else 1
            if pane and tuning and name in tuning:
                gain, blur = tuning[name]
            flags = 'blending additive\n' if pane else ''
            (folder/(name+'.txi')).write_text(flags+'envmaptexture rs_gloss\n', encoding='ascii')
            Image.new('RGB', (16,16), (24,0,255)).save(folder/(name+'_rm.tga'))
            (folder/(name+'_rm.txi')).write_text(
                settings+f'probe_gain {gain}\nprobe_fresnel {f0}\nprobe_blur {blur}\n', encoding='ascii')
    for name, (_, rough, metal, glow) in palette.items():
        leather = name in ('rs_hide', 'rs_seat')
        if not glow and (metal >= .10 or leather):
            alloy = polish and name == 'rs_alloy'
            cube = 'rs_gloss' if rough < .39 or alloy else 'rs_satin'
            if tuning and name in tuning:
                gain, blur = tuning[name]
                cube = 'rs_gloss' if blur < .06 else 'rs_satin'
                (folder / (name+'.txi')).write_text(f'envmaptexture {cube}\n', encoding='ascii')
                (folder / (name+'_rm.txi')).write_text(
                    settings+f'probe_gain {gain:g}\nprobe_blur {blur:g}\n', encoding='ascii')
                continue
            (folder / (name+'.txi')).write_text(f'envmaptexture {cube}\n', encoding='ascii')
            gain = 3.0 if leather else (3.7 if metal >= .3 else 6.4)
            if polish and name == 'rs_rim':
                gain = 4.65
            finish = 'probe_gain 4.3\nprobe_blur 0.043\n' if alloy else f'probe_gain {gain}\n'
            (folder / (name+'_rm.txi')).write_text(settings+finish, encoding='ascii')


# Illuminance exponent, cool hull bounce, warm practical bounce. The
# default also matches the separate planar deck lightmap in the berth.
PEARL = (.85, [202, 236, 255], [255, 192, 130])
LIGHT_PROFILES = {
    # Blue-green reflected skylight with isolated amber instrument spill.
    'watch': (.92, [157, 216, 241], [255, 191, 91]),
    'cool': (1., [164, 209, 255], [255, 172, 96]),
    # Cool diffuse return in the quarters. Keep the work lights warm and
    # let the blue upholstery stand out from the painted hull and deck.
    'quarters': (.96, [189, 215, 241], [255, 172, 96]),
    'pearl': PEARL,
    # Pale enamel under continuous strip lighting. Retain the green in
    # the blue-grey deck without tinting the white lamp surfaces.
    'strip_light': (.83, [202, 239, 255], [255, 198, 144]),
    'cool_shadow': PEARL,
    'low_light': (1.18, [161, 205, 232], [221, 157, 93]),
}


def materials(folder, palette, displays, baked_finishes, polish=False, *, light_profile='cool',
              service_wear=False):
    """Tileable paint, brushed metal and cloth. Companion maps use KJK conventions."""
    dim = 512
    yy, xx = np.indices((dim, dim))

    def save(name, pixels):
        Image.fromarray(pixels.clip(0, 255).astype('uint8')).save(folder / (name+'.tga'))
        if name.endswith('_h'):
            (folder / (name+'.txi')).write_text(RELIEF_TXI, encoding='ascii')

    for name, (rgb, rough, metal, glow) in palette.items():
        if name in baked_finishes:
            for suffix, pixels in baked_finishes[name].items():
                save(name+suffix, pixels)
            continue
        if name in displays:
            save(name, displays[name])
            continue
        if name in ('rs_meter','rs_plot','rs_orbit','rs_relay'):
            from instruments import screen
            save(name, screen(name))
            continue
        if name == 'rs_stripglass':
            # Twin hot cores under one pressed, fluted diffuser per cell.
            s, t = (xx+.5)/dim, (yy+.5)/dim
            r = np.abs(t-.5)
            rim = np.clip((.50-r)/.125, 0, 1)
            cores = np.exp(-((r-.105)/.074)**4)
            prism = np.cos(24*np.pi*s)**6
            light = rim*(.84+.16*cores-.28*prism*(1-cores))
            # The original glass is deep cyan at the edges. The tubes and a
            # broad glow around them are white.
            jacket = np.array([64, 172, 196])
            glow_width = np.maximum(cores, .85*np.exp(-(r/.29)**4))
            glass = jacket + glow_width[..., None]*(np.array(rgb)-jacket)
            body = [9, 74, 104] + light[..., None]*(glass-[9, 74, 104])
            save(name, body+cores[..., None]*[115,23,0])
            continue
        if name == 'rs_alarm':
            # Red glass around a hotter inner tube. Broad falloff at the
            # ferrules keeps the lamp ends readable at the hatch camera.
            s, t = (xx+.5)/dim, (yy+.5)/dim
            edge = np.minimum.reduce([4.9*s,4.9*(1-s),t,1-t])
            rim = np.clip((edge-.016)/.226, 0, 1)
            flutes = 1-.18*np.cos(28*np.pi*s)**8-.058*np.cos(6*np.pi*t)**6
            core = np.exp(-((t-.5)/.146)**2)*np.clip(edge*3.1,0,1)
            body = [69,9,5]+(rim*flutes)[...,None]*[163,36,10]
            save(name, body+(core*flutes)[...,None]*[48,94,43])
            continue
        if name in ('rs_slat','rs_watchtube'):
            # A warm-white tube behind fluted blue glass. Round the ends of
            # the lit area and let the sockets shade the last few centimetres.
            s, t = (xx+.5)/dim, (yy+.5)/dim
            end = np.minimum(s, 1-s)*14
            radius = np.hypot(t-.5, np.maximum(.39-end, 0))
            edge = np.clip((.495-radius)/.15, 0, 1)
            edge = edge*edge*(3-2*edge)
            tube = np.exp(-(radius/.265)**2)*(1-.46*np.exp(-end/.22))
            ribs = 1-.092*np.cos(2*np.pi*t*6)**8-.016*np.cos(2*np.pi*s*52)
            # Tint the fluted jacket with the family glass, leaving a
            # nearly white core where the lamp is visible through it.
            jacket = np.array(rgb) * [.58, .68, .72]
            glass = jacket + tube[..., None]*([255, 253, 255] - jacket)
            save(name, [30, 43, 48]+(edge*ribs)[..., None]*(glass-[30, 43, 48]))
            continue
        if name == 'rs_scope':
            from instruments import alignment_scope
            save(name, alignment_scope(rgb))
            continue
        if name == 'rs_opaline':
            # Taris cot. Mottled opal glass, violet edge and a soft falloff
            # under the inclined bezel. No individual tubes are visible.
            rng = np.random.default_rng(21505)
            s, t = (xx+.5)/dim, (yy+.5)/dim
            edge = np.minimum(5.3*np.minimum(s, 1-s), np.minimum(t, 1-t))
            fade = np.clip((edge-.015)/.20, 0, 1)
            veil = np.zeros_like(s)
            for rows, amount in ((5, .046), (17, .027), (42, .015)):
                speckle = rng.standard_normal((rows, 5*rows), dtype=np.float32)
                veil += amount*np.asarray(Image.fromarray(speckle).resize((dim, dim), Image.Resampling.BICUBIC))
            gain = (.68+.32*fade) * (1.04-.22*t+veil)
            save(name, gain[..., None]*rgb + (1-fade[..., None])*[8, 0, 24])
            continue
        if name == 'rs_guide':
            # The inner diffuser is also visible from inside the threshold.
            # Keep a cool illuminated edge on the return under the lip.
            s, t = (xx+.5)/dim, (yy+.5)/dim
            socket = np.clip(np.minimum(s, 1-s)*42, 0, 1)
            core = np.exp(-((t-.5)/.38)**2)
            ribs = 1-.064*np.cos(12*np.pi*t)**8
            gain = (.72+.28*socket)*(.67+.33*core)*ribs
            save(name, gain[..., None]*rgb)
            continue
        if name == 'rs_lens':
            s, t = (xx+.5)/dim, (yy+.5)/dim
            length = 3
            edge = np.minimum(np.minimum(s, 1-s)*length, np.minimum(t, 1-t))
            envelope = np.clip((edge-.033)/.157, 0, 1)
            filament = .36+.64*np.exp(-((t-.5)/.305)**2)
            prism = 1-.093*np.cos(2*np.pi*s*length*6)**6-.075*np.cos(2*np.pi*t*11)
            light = envelope*filament*prism
            save(name, np.array([40, 49, 54])+light[..., None]*(np.array(rgb)-[40, 49, 54]))
            continue
        if glow:
            save(name, np.full((16, 16, 3), rgb))
            continue
        finish(name, rgb, rough, metal, save, cabin_finish=polish, service_wear=service_wear)
        if name in SATIN and metal < .10:
            # From .10 metal up `reflections` writes this file instead.
            (folder / (name+'_rm.txi')).write_text(
                f'clear_coat_roughness {SATIN[name][1]:g}\n', encoding='ascii')
    # Horizontal coordinate is illuminance. The vertical coordinate blends
    # between cool hull bounce and practical warm light.
    value = np.linspace(0, 1, 256)[None, :, None]
    mix = np.linspace(0, 1, 128)[:, None, None]
    exponent, cool, warm = LIGHT_PROFILES[light_profile]
    if light_profile == 'cool_shadow':
        # Keep the same pearl enamel under the strips. Let the cool return
        # shift toward steel blue where direct illumination is lost.
        shade = np.clip((.87-value)/.52, 0., 1.)
        cool = cool - shade*shade*(3.-2.*shade)*[34, 21, 0]
    save('rs_ambient', value**exponent * ((1-mix)*cool + mix*warm))


def filter_deck_light(positions, normals, faces, light):
    """Prevent one buried sample under a flush fitting from shading a whole triangle fan."""
    top = normals[:, 2] > .98
    edges = faces[top[faces].all(axis=1)]
    neighbors = defaultdict(set)
    for a, b, c in edges:
        neighbors[a].update((b, c))
        neighbors[b].update((a, c))
        neighbors[c].update((a, b))
    # Read the original field throughout. Require a bright majority on the
    # same plate, so seams, sustained shadow and the hardware stay intact.
    result = light.copy()
    for i, adjacent in neighbors.items():
        if light[i, 0] >= .4:
            continue
        ids = np.array(sorted(adjacent))
        delta = positions[ids] - positions[i]
        ids = ids[np.sum(delta * delta, axis=1) < .24**2]
        lit = ids[light[ids, 0] > light[i, 0] * 2]
        if len(lit) >= 3 and len(lit) * 2 > len(ids):
            result[i] = np.median(light[lit], axis=0)
    return result


def surface(part):
    name, p, n, uv, faces = part
    return dict(texture=name, positions=p.round(5).tolist(), normals=n.round(5).tolist(),
                uv=uv.round(5).tolist(), indices=faces.flatten().tolist())


def surfaces(manifest):
    """Static panels and model-bound surfaces share one room's texture namespace."""
    yield from manifest['surfaces']
    for item in manifest.get('furniture', []):
        yield from item.get('surfaces', [])
        for part in item.get('rig', {}).get('parts', {}).values():
            yield from part['surfaces']
    for mover in (manifest.get('traffic') or {}).get('movers', []):
        yield from mover['surfaces']


def namespace(folder, manifest, prefix):
    """Keep shader companion suffixes and room-specific probe references together."""
    def rename(name):
        if not name.startswith('rs_'):
            raise ValueError(f'Unknown material slot {name!r}')
        return prefix + name[2:]

    for surface in surfaces(manifest):
        for field in ('texture', 'lightmap'):
            if surface.get(field):
                surface[field] = rename(surface[field])
    for path in list(folder.iterdir()):
        if path.suffix == '.txi':
            data = path.read_text('ascii').replace('envmaptexture rs_', f'envmaptexture {prefix}_')
            path.write_text(data, encoding='ascii')
        if path.suffix != '.json':
            path.rename(folder / (rename(path.stem) + path.suffix))


def export(kit, folder, palette, light, manifest, baker, displays, *, room_position, probe_box, power,
           probe_sides=(), baked_finishes=None, polish=False, pulse=None, floor_map=False,
           covers=(), probe_size=256, local_density=False, prefix='rs', reflection_tuning=None,
           light_profile='cool', light_falloff=None, light_pockets=(), air_pockets=(), service_wear=False,
           light_panels=(), planar=None, stationary=()):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    parts = list(kit.collect())
    manifest['surfaces'] = []
    # Fixtures keep their own runtime lighting and animation. Their fixed
    # parts participate in the bake but never become static room surfaces.
    scene = [*parts, *stationary]
    if planar is not None:
        if floor_map:
            raise ValueError('Only one floor lightmap can be active')
        scene.append(planar.samples())
    elif floor_map:
        scene.extend(deck_light.cast_furniture(manifest['furniture']))
        scene.append(deck_light.samples())
    lighting, probe, air = visibility(scene, baker, palette, probe_box, power, floor_map, probe_size,
                                      light_panels)
    if planar is not None:
        planar.write(folder, lighting[-1], LIGHT_PROFILES[light_profile])
    elif floor_map:
        deck_light.write(folder, scene[-1], lighting[-1], light, LIGHT_PROFILES[light_profile])
    lighting = lighting[:len(parts)]
    for part, samples in zip(parts, lighting, strict=True):
        if floor_map:
            top = deck_light.receivers(part)
            if top is not None and top.any():
                plane, _ = deck_light.subset(part, top)
                entry = surface(plane)
                entry['lightmap'] = deck_light.MAP
                entry['uv2'] = deck_light.coordinates(plane[1]).round(6).tolist()
                manifest['surfaces'].append(entry)
                if top.all():
                    continue
                part, keep = deck_light.subset(part, ~top)
                samples = samples[keep]
        name, p, n, _, _ = part
        glow = palette[name][3]
        entry = surface(part)
        if planar is not None and name in planar.slots:
            entry['lightmap'] = deck_light.MAP
            entry['uv2'] = planar.coordinates(p).round(7).tolist()
        elif glow:
            entry['glow'] = [glow]*3
        else:
            entry['lightmap'] = 'rs_ambient'
            ao, cool, warm, sky_bounce, lamp_bounce, contact = samples.T
            uv = light(p, n, ao)
            # Combine in linear light. The authored ramp supplies low-frequency
            # fill. The ray-traced channels provide local contrast and color.
            fill = (.46*uv[:, 0].clip(0, 1.84))**2 * (.54+.46*ao)
            tint = uv[:, 1].clip(0, 1)
            # The lamp rays already include occlusion. Only darken the broad
            # fill and bounced light at joints and under furniture.
            shelter = (1-.84*contact)**2
            blue = (fill*tint + 2.5*sky_bounce)*shelter + 3.65*cool
            amber = (fill*(1-tint) + 2.5*lamp_bounce)*shelter + 4.65*warm
            radiance = blue+amber
            balance = blue/np.maximum(radiance, 1e-6)
            if light_profile == 'strip_light' and name in (
                'rs_liner', 'rs_strike', 'rs_volley', 'rs_locker', 'rs_arch',
            ):
                # The belt's upper lip cuts the wash as the hull rolls
                # overhead. Feather in the pressing's own frame so a ramp
                # or curved bay gets the same cool shade as its neighbour.
                under = np.clip(-n[:, 2], 0., 1.)
                cover = under*under*(3.-2.*under)
                # Protect the indirect return on the darker side of a seam.
                # Subtract only the excess so brighter samples stay brighter
                # even under full cover (.26 + .45/.66 < 1).
                wash = np.clip((radiance-.18)/.66, 0., radiance)
                radiance -= cover*(.26*radiance + .45*wash)
                balance += .22*cover*(1. - balance)
            if light_falloff is not None:
                # Fade the steady light in linear space before tone mapping.
                # Keep lens emission, the alarm pulse and hue independent.
                start, axis, level = light_falloff
                t = np.clip((p[:, :2] - start) @ axis, 0., 1.)
                radiance *= 1. - (1. - level) * t*t*(3. - 2.*t)
            # Scale the steady light up to two stops either side of a seam.
            # A level below one dims the return. Emissive lenses stay independent.
            for center, radii, level, cooling in light_pockets:
                t = np.maximum(0., 1. - np.linalg.norm((p-center)/radii, axis=1))
                weight = t*t*(3. - 2.*t)
                # A bare cut face catches light from the surviving run.
                # Retain the directional bake and contact shadow on that
                # narrow surface when fading the failed banks around it.
                if name == 'rs_shear':
                    weight *= .15
                radiance *= 1. - (1. - level)*weight
                balance += (1. - balance)*cooling*weight
            total = (radiance/(.45+.85*radiance))**(1/2.2)
            baked = np.column_stack((total, balance))
            if name in ('rs_walk', 'rs_liftplate', 'rs_border'):
                baked = filter_deck_light(p, n, part[-1], baked)
            entry['uv2'] = baked.clip(.005, .995).round(5).tolist()
        manifest['surfaces'].append(entry)
    manifest['surfaces'].extend(covers)
    materials(folder, palette, displays, baked_finishes or {}, polish, light_profile=light_profile,
              service_wear=service_wear)
    world_box = np.asarray(probe_box) + room_position
    reflections(folder, palette, probe, world_box, probe_sides, polish, reflection_tuning)
    if local_density:
        atmosphere(folder, air, world_box, cabin_density(), (.018, 3.65))
    else:
        density = air_density(probe_box, air_pockets) if air_pockets else None
        atmosphere(folder, air, world_box, density)
    if polish and covers and local_density:
        manifest['surfaces'].append(cabin_motes(folder))
    if floor_map or planar is not None:
        for suffix in ('_air.txi', '_air.tga'):
            shutil.copyfile(folder/('rs_ambient'+suffix), folder/(deck_light.MAP+suffix))
    if pulse and 'rs_alarm' in kit.groups:
        center, reach, rgb, seconds = pulse
        xyz = np.asarray(center) + room_position
        keys = ('x','y','z','range','r','g','b','seconds')
        values = (*xyz, reach, *rgb, seconds)
        config = ''.join(f'pulse_{k} {v:.6f}\n' for k,v in zip(keys,values,strict=True))
        for name, (_, _, _, glow) in palette.items():
            if (glow and name != 'rs_alarm') or name == 'rs_pane':
                continue
            # Keep reflection bindings on receivers. The emitter only
            # needs the clock and has no baked lightmap of its own.
            path = folder / (name+'.txi')
            base = path.read_text('ascii') if path.exists() else ''
            base = ''.join(line for line in base.splitlines(True) if not line.startswith('pulse_'))
            path.write_text(base+config, encoding='ascii')
    if 'window_light' in manifest:
        for name, (_, _, _, glow) in palette.items():
            if glow and name != 'rs_pane':
                continue
            path = folder / (name+'.txi')
            base = path.read_text('ascii') if path.exists() else ''
            base = ''.join(line for line in base.splitlines(True) if not line.startswith('window_gain '))
            gain = .65 if name == 'rs_pane' else .88
            path.write_text(base+f'window_gain {gain}\n', encoding='ascii')
    if prefix != 'rs':
        namespace(folder, manifest, prefix)
    target = folder / (manifest['room']+'.json')
    target.write_text(json.dumps(manifest, separators=(',', ':'), allow_nan=False))
