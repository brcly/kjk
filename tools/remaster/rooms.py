"""Plan, bake and combine static K1 environment previews. See PRODUCTION.md."""
import argparse
import json
import re
import shutil
import tempfile
import tomllib
from pathlib import Path

import clearance
import fixtures
import kit
import numpy as np
import sections


def key(value):
    if not re.fullmatch('[a-z0-9_]{1,16}', value):
        raise ValueError(f'Invalid resource name {value!r}')
    return value


def vector(value, shape=(3,)):
    v = np.asarray(value, dtype=float)
    if v.shape != shape or not np.isfinite(v).all():
        raise ValueError(f'Expected finite values of shape {shape}, got {value}')
    return v


def plan(args):
    survey = json.loads(args.survey.read_text())['facts']['room_survey']
    room, = [r for r in survey['rooms'] if r['room'] == args.room]
    selected = {}
    for node in args.node:
        matches = [m for m in room['meshes'] if m['node'] == node]
        if len(matches) != 1 or not matches[0]['static_candidate'] or node in selected:
            raise ValueError(f'Expected one stationary mesh per distinct node, check {node!r}')
        selected[node] = matches[0]
    low = np.min([m['low'] for m in selected.values()], axis=0) - .1
    high = np.max([m['high'] for m in selected.values()], axis=0) + .1
    # Bounds of a single selected panel seldom describe the enclosure.
    # Give the artist a starting volume for the probe, checked again at build.
    shell = [m for m in room['meshes'] if m['static_candidate']]
    lo = np.minimum(low, np.min([m['low'] for m in shell], axis=0))
    hi = np.maximum(high, np.max([m['high'] for m in shell], axis=0))
    config = dict(module=key(survey['module']), room=key(args.room), prefix=args.prefix,
                  style='republic', origin=room['position'], low=low.tolist(), high=high.tolist(),
                  probe=[((lo+hi)/2).tolist(), lo.tolist(), hi.tolist()], fill=[.74, .70])
    with args.out.open('x') as out:
        print('# Metres, room-local Z up. Check probe centre, enclosure and clearances.', file=out)
        for k, v in config.items():
            print(f'{k} = {json.dumps(v, allow_nan=False)}', file=out)
        print('\n[cuts]', file=out)
        for node, mesh in selected.items():
            print(f'{json.dumps(node)} = {mesh["triangles"]}', file=out)
        print('\n[[parts]]\nfile = "collection.npz"\noffset = [0, 0, 0]\nyaw = 0', file=out)


def build(args, dest):
    config = tomllib.loads(args.job.read_text())
    base = args.job.parent
    prefix = config['prefix']
    if not re.fullmatch('[a-z][a-z0-9]', prefix) or prefix == 'rs':
        raise ValueError('Use a two-character prefix such as q2. rs is reserved for the cabin.')
    family = config['style']
    style = Path(__file__).with_name('styles') / 'republic.toml' if family == 'republic' else base / family
    palette, power = kit.style(style)
    profile = config.get('light_profile', 'pearl' if family == 'republic' else 'cool')
    service_wear = config.get('service_wear', False)
    if not isinstance(service_wear, bool):
        raise ValueError('service_wear must be a boolean')
    if profile not in kit.LIGHT_PROFILES:
        raise ValueError(f'Unknown light profile {profile!r}')
    low, high = bounds = vector([config['low'], config['high']], (2, 3))
    center, lo, hi = probe = vector(config['probe'], (3, 3))
    fill = vector(config['fill'], (2,))
    if not (np.all(low < high) and np.all(lo < center) and np.all(center < hi)
            and 0 <= fill[0] <= 1.84 and 0 <= fill[1] <= 1):
        raise ValueError('Check local bounds, probe and fill')
    falloff = None
    if 'light_falloff' in config:
        x0, y0, x1, y1, level = vector(config['light_falloff'], (5,))
        start = np.array([x0, y0])
        span = np.array([x1, y1]) - start
        if span @ span < 1.e-6 or not 0 < level <= 1:
            raise ValueError('Check the length and remaining light in light_falloff')
        falloff = (start, span / (span @ span), level)
    panels = [kit.panel_lamps(vector(spec, (9,)), bounds) for spec in config.get('light_panels', [])]
    pockets = []
    for spec in config.get('light_pockets', []):
        values = vector(spec, (8,))
        location, radii = values[:3], values[3:6]
        level, cooling = values[6:]
        if (np.any(location < low) or np.any(location > high)
                or np.any(radii <= .05) or np.any(radii > 32)
                or not 0 < level <= 4 or not 0 <= cooling <= 1):
            raise ValueError('Check the center, radii, light level and cooling in light_pockets')
        pockets.append((location, radii, level, cooling))
    air = []
    for spec in config.get('air_pockets', []):
        values = vector(spec, (7,))
        location, radii, amount = values[:3], values[3:6], values[6]
        # Taper to zero inside the probe. A cut at its boundary would be
        # visible when looking into this room from a neighbouring one.
        cell = (hi-lo)/[64, 96, 24]
        if (np.any(location-radii < lo + .5*cell) or np.any(location+radii > hi - .5*cell)
                or np.any(radii < cell) or not 0 < amount <= 1):
            raise ValueError('Check the probe bounds, radii and density in air_pockets')
        air.append((location, radii, amount))
    cuts = config['cuts']
    if not cuts or any(type(n) is not int or n <= 0 for n in cuts.values()):
        raise ValueError('Cuts need positive integer triangle counts')
    scene = kit.Kit()
    # Screen artwork needs a separate authoring pass.
    allowed = palette.keys() - {'rs_keys', 'rs_scope', 'rs_radar'}
    for part in config['parts']:
        offset = vector(part['offset'])
        yaw = float(part.get('yaw', 0))
        if not np.isfinite(yaw):
            raise ValueError('Invalid yaw')
        kit.add_meshes(scene, base / part['file'], offset, bounds-offset,
                       set(), allowed, yaw=yaw, length_scale=float(part.get('length_scale', 1)),
                       radius=float(part.get('radius',0)), grade=float(part.get('grade',0)),
                       shoulder=part.get('shoulder'))
    if not scene.groups:
        raise ValueError('No geometry')
    hits = config.get('deck_hits', [])
    if hits:
        import battle_wear
        patches = battle_wear.deck_patches(scene, hits)
        palette['rs_pitted'] = palette['rs_passdeck']
    clearance.check_treads(scene, config.get('deck_paths', []))
    origin = vector(config['origin'])
    if 'deck_datum' in config:
        from runs import PITCH
        # Map after placement so the die crosses a planar junction without
        # rotating at the branch or stretching with the individual runs.
        datum = vector(config['deck_datum'], (2,))
        if 'rs_passdeck' not in scene.groups:
            raise ValueError('Missing pressed deck at the specified datum')
        for positions, _, uv, _ in scene.groups['rs_passdeck']:
            uv[:] = (positions[:, :2] - datum) / PITCH + [.25, 0]
    if service_wear:
        from runs import PITCH
        # One die grid across the seams of straight, graded and bent runs.
        # Drain strips, pads and grating retain their own directional UVs.
        for name in ('rs_walk', 'rs_liftplate'):
            for positions, _, uv, _ in scene.groups.get(name, ()):
                uv[:] = (positions[:, :2] + origin[:2]) / PITCH
    areas = config.get('clearance', {})
    # A saved interaction can put the player outside the planned aisles.
    # Work in metres from the soles, leaving room for the raised deck.
    for i, path in enumerate(getattr(args, 'pose', ())):
        facts = json.loads(path.read_text())['facts']
        if facts['scene']['name'].rsplit(' in ', 1)[-1] != config['module']:
            raise ValueError(f'{path} belongs to a different module')
        feet = vector(facts['play']['soles_m']) - origin
        if not (np.all(low <= feet) and np.all(feet <= high)):
            raise ValueError(f'{path} is outside the room bounds')
        areas[f'pose {i + 1} ({path})'] = [
            feet + [-0.28, -0.28, 0.08], feet + [0.28, 0.28, 1.90]
        ]
    plot = getattr(args, 'plot', None)
    try:
        clearance.check(scene, areas)
    except clearance.Obstruction as error:
        if plot:
            sections.write(plot, scene, config, areas, error)
        raise
    if plot:
        sections.write(plot, scene, config, areas, None)
    materials = {slot: palette[slot] for slot in scene.groups}
    covers, artwork = [], {}
    glass = [vector(spec, (7,)) for spec in config.get('instrument_glass', [])]
    if glass:
        covers.append(kit.instrument_glass(glass, bounds))
        materials['rs_pane'] = ((1, 1, 1), .09, 0, .001)
        artwork['rs_pane'] = np.ones((16, 16, 3), dtype='uint8')
    manifest = dict(version=1, module=key(config['module']), room=key(config['room']),
                    low=low.tolist(), high=high.tolist(), cuts=cuts)
    # Local diffuse return for the engine's six-direction model probes.
    for source in config.get('bounce', []):
        x, y, z, radius, *rgb = vector(source, (7,)).tolist()
        at = [x, y, z]
        if (not np.all((low <= at) & (at <= high)) or not .05 <= radius <= 12
                or not all(0 <= v <= 1 for v in rgb) or len(manifest.get('bounce', [])) >= 64):
            raise ValueError('Invalid bounce light position, radius, level or count')
        manifest.setdefault('bounce', []).append(dict(at=at, radius=radius, rgb=rgb))
    # A module may place the same rig more than once in one room.
    # Export the surfaces once and retain every instance's rest origin.
    bindings = {}
    stationary = []
    for item in config.get('fixtures', []):
        asset = fixtures.FAMILIES[key(item['model'])]
        anchor = vector(item['anchor']).tolist()
        template = key(item['template'])
        probe_lit = item.get('probe_lit', False)
        if not isinstance(probe_lit, bool):
            raise ValueError(f'Expected a boolean for probe_lit on {template}')
        side = item.get('pearl_side')
        if (side is not None or asset is fixtures.BRIDGE_HATCH) and (
                asset.model != fixtures.HATCH.model or type(side) is not int or side not in (-1, 1)):
            raise ValueError(f'Expected a hatch face of -1 or 1 for {template}')
        binding = (asset.model, template)
        if binding in bindings:
            prop, settings = bindings[binding]
            if (asset, probe_lit, side) != settings:
                raise ValueError(f'Conflicting fixture settings for {template}')
            prop['anchors'].append(anchor)
        else:
            prop = asset.bind(base, palette, template, anchor)
            if side is not None:
                asset.pearl_face(prop, side)
            if probe_lit:
                prop['probe_lit'] = True
            bindings[binding] = prop, (asset, probe_lit, side)
            manifest.setdefault('furniture', []).append(prop)
            for part in prop['rig']['parts'].values():
                for surface in part['surfaces']:
                    slot = surface['texture']
                    materials[slot] = palette[slot]
        if 'bake_nodes' in item or 'bake_yaw' in item:
            if 'bake_yaw' not in item or 'bake_nodes' not in item:
                raise ValueError(f'Expected bake_nodes and bake_yaw together for {template}')
            yaw, = vector([item['bake_yaw']], (1,))
            stationary.extend(kit.stationary_parts(prop, item['bake_nodes'], anchor, yaw, bounds))

    reflections = {}
    if 'rs_case' in materials:
        reflections['rs_case'] = fixtures.LOCKER.case_reflection
    for name, tuning in config.get('reflections', {}).items():
        slot = 'rs_' + key(name)
        gain, blur = vector(tuning, (2,))
        if (slot not in materials or (slot != 'rs_pane' and (materials[slot][3] or materials[slot][2] < .1))
                or not 0 < gain <= 8 or not .001 <= blur <= .5):
            raise ValueError(f'Invalid reflection material, gain or blur for {name}')
        reflections[slot] = (gain, blur)
    if hits and 'rs_passdeck' in reflections:
        reflections['rs_pitted'] = reflections['rs_passdeck']

    def ambient(p, n, ao):
        return np.broadcast_to(fill, (len(p), 2))

    pulse = None
    if 'beacon' in config:
        signal = config['beacon']
        reach, period = vector([signal['range'], signal['seconds']], (2,))
        center = vector(signal['center'])
        rgb = vector(signal['color'])
        if not (np.all(low <= center) and np.all(center <= high)
                and np.all(rgb >= 0) and reach > 0 and period > 0 and 'rs_alarm' in materials):
            raise ValueError('Check beacon position, color, range, period and alarm material')
        pulse = center, reach, rgb, period

    planar = None
    floor_keys = {'floor_frame', 'floor_finishes', 'floor_fill'}
    if floor_keys.intersection(config):
        import planar_light
        if not floor_keys.issubset(config) or not isinstance(config['floor_finishes'], list):
            raise ValueError('Expected floor_frame, floor_finishes and floor_fill together')
        slots = ['rs_'+key(name) for name in config['floor_finishes']]
        if any(name not in scene.groups or palette[name][3] for name in slots):
            raise ValueError('Expected stationary non-emissive floor finishes')
        planar = planar_light.Floor(vector(config['floor_frame'], (7,)), slots, config['floor_fill'])
        for name in slots:
            for vertices, _, _, _ in scene.groups[name]:
                planar.coordinates(vertices)

    if dest is None:
        print(f"{manifest['room']}: {len(config['parts'])} placements, {len(cuts)} cuts, "
              f"{len(areas)} clearances checked")
        return
    baked = battle_wear.deck_maps(patches, materials) if hits else {}
    for prop, (asset, _, _) in bindings.values():
        if isinstance(asset, fixtures.PressureHatch):
            slots = (asset.enamel, 'rs_ivory') if asset is fixtures.BRIDGE_HATCH else (asset.enamel,)
            for slot in slots:
                if slot not in baked:
                    baked[slot] = fixtures.hatch_map(prop, slot, materials[slot])
    kit.export(scene, dest, materials, ambient, manifest, args.baker.resolve(), artwork,
               covers=covers, baked_finishes=baked,
               room_position=origin, probe_box=probe, power=power,
               polish=True, air_pockets=air, prefix=prefix, pulse=pulse,
               reflection_tuning=reflections, light_profile=profile, light_falloff=falloff,
               light_pockets=pockets, light_panels=panels, service_wear=service_wear, planar=planar,
               stationary=stationary)
    if 'grime_frame' in config:
        import grime
        emissive = {name for name, value in palette.items() if value[3]}
        # The export has already renamed the lightmaps with the room's prefix.
        lightmaps = [f'{prefix}_ambient'] + ([f'{prefix}_floorlit'] if planar is not None else [])
        grime.bake(dest, scene.groups, emissive, grime.settings(config), origin, lightmaps)

def pack(args, dest):
    pixels = {}
    modules = {}
    binary = args.compact or args.bundle
    if binary:
        import packed
    override = dest / ('textures' if args.bundle else 'override')
    override.mkdir()
    rigs, prefixes = set(), set()
    for folder in args.rooms:
        files = list(folder.glob('*.json'))
        if len(files) != 1:
            raise ValueError(f'Expected one room manifest in {folder}')
        source = files[0]
        section = json.loads(source.read_bytes())
        module, room = key(section['module']), key(section['room'])
        target = dest / 'rooms' / module / f'{room}.json'
        if (target.exists() or target.with_suffix('.kjroom').exists()
                or source.name != target.name or section['version'] != 1):
            raise ValueError(f'Duplicate room or invalid manifest {source}')
        if section.get('window_light'):
            if module in rigs:
                raise ValueError(f'Multiple window rigs in {module}')
            rigs.add(module)
        prefix = section['surfaces'][0]['texture'][:3]
        if not re.fullmatch('[a-z][a-z0-9]_', prefix) or prefix in prefixes:
            raise ValueError(f'Invalid or reused room prefix {prefix!r}')
        prefixes.add(prefix)
        assets = {p.name: p for p in folder.iterdir() if p.suffix in {'.tga', '.txi', '.tpc'}}
        for surface in kit.surfaces(section):
            if 'detail' in surface:
                from blake3 import blake3
                digest = surface['detail']['key']
                if not re.fullmatch('[0-9a-f]{64}', digest):
                    raise ValueError(f'Bad detail key in {source}')
                data = (folder / 'detail' / (digest+'.bin')).read_bytes()
                if blake3(data).hexdigest() != digest:
                    raise ValueError(f'Bad detail data in {source}')
                detail = target.parent / 'detail'
                detail.mkdir(exist_ok=True, parents=True)
                blob = detail / (digest+'.bin')
                if not blob.exists():
                    if args.lz4:
                        packed.write_geometry(blob, data, True)
                    else:
                        blob.write_bytes(data)
            for name in (surface['texture'], surface.get('lightmap')):
                if name and name+'.tga' not in assets and name+'.tpc' not in assets:
                    raise ValueError(f'Missing surface map {name} in {folder}')
        target.parent.mkdir(exist_ok=True, parents=True)
        if binary:
            digest = packed.encode(section, target.with_suffix('.kjroom'), args.lz4)
            if args.bundle:
                entry = modules.setdefault(module, {'rooms': {}, 'textures': {}})
                entry['rooms'][room] = digest
        else:
            shutil.copyfile(source,target)
        del section
        for name, path in assets.items():
            if not key(path.stem).startswith(prefix) or (override / name).exists():
                raise ValueError(f'Unexpected or duplicate resource {path}')
            if args.bundle:
                entry['textures'][name] = packed.store_blob(path, override)
            elif args.compact:
                packed.store_map(path,override/name,pixels)
            else:
                shutil.copyfile(path, override / name)
        print(f'{module}/{room}  {prefix}  {len(assets)} resources')
    if args.bundle:
        index = dict(version=1, modules=modules)
        (dest/'pack.json').write_text(json.dumps(index, indent=2, sort_keys=True)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    p = commands.add_parser('plan', help='Create an editable job for selected whole static nodes')
    p.add_argument('survey', type=Path)
    p.add_argument('room')
    p.add_argument('--node', action='append', required=True)
    p.add_argument('--prefix', required=True)
    p.set_defaults(action=plan)
    b = commands.add_parser('build', help='Bake placed Blender collections in a fresh directory')
    b.add_argument('job', type=Path)
    b.add_argument('--baker', required=True, type=Path)
    b.set_defaults(action=build)
    check = commands.add_parser('check', help='Verify placements and clearances without baking')
    check.add_argument('job', type=Path)
    check.add_argument('--map', dest='plot', type=Path,
                       help='Write a new local HTML plan including the first obstruction, if any.')
    check.add_argument('--pose', action='append', type=Path, default=[],
                       help='Protect a player position from a gameplay dump. Repeat for more samples.')
    check.set_defaults(action=build)
    c = commands.add_parser('pack', help='Combine independent builds for a disposable game view')
    c.add_argument('rooms', nargs='+', type=Path)
    output = c.add_mutually_exclusive_group()
    output.add_argument('--compact', action='store_true', help='Use binary static meshes and link identical TPCs')
    output.add_argument('--bundle', action='store_true', help='Self-contained pack with private textures')
    c.add_argument('--lz4', action='store_true', help='Lossless mesh compression for --bundle or --compact')
    c.set_defaults(action=pack)
    for command in (p, b, c):
        command.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    if args.action is pack and args.lz4 and not (args.compact or args.bundle):
        parser.error('--lz4 requires --bundle or --compact')
    try:
        if not hasattr(args, 'out'):
            return build(args, None)
        if args.out.exists():
            raise ValueError(f'Choose a fresh destination, {args.out} exists')
        args.out.parent.mkdir(exist_ok=True, parents=True)
        if args.action is plan:
            plan(args)
        else:
            with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
                args.action(args, Path(tmp))
                Path(tmp).rename(args.out)
    except (KeyError, ValueError, OSError) as err:
        parser.error(str(err))


if __name__ == '__main__':
    main()
