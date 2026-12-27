"""Remodel the inside of the Sandral estate on Dantooine.

The area is `danm16`. Its walls, floors, windows, beds, trees and lawn use the
same builders as the Jedi Enclave (`dantooine_enclave.py`), because the
original paints both with the same materials. The outline and the collision
stay the original's.
"""
import argparse
import json
import re
import shutil
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

import dantooine_corridors as corridors
import dantooine_enclave as enclave
import dantooine_estate as estate
import dantooine_fittings as fittings
import dantooine_furniture
import dantooine_halls as halls
import dantooine_land as land
import dantooine_light
import dantooine_manor_props as props
import dantooine_trees
import dantooine_walls
import meshwork
import optimize
import packed
from hardware import Kit
from meshwork import face_normals, unit, vertex_normals, weld

MODULE, SKY = 'danm16', 'm16aa_set'
COURT, DESKS = 'm16aa_01a', 'm16aa_09a'
# The estate's names for materials that the Enclave has as well.
SAME = {'lda_flr05': 'lda_flr11', 'lda_flr09': 'lda_flr12', 'lda_grate02': 'lda_grate01', 'lda_wall05': 'lda_unwal07',
        'lts_unwal07': 'lda_unwal07', 'lda_bark04': land.TRUNK, 'lda_leaf04': land.LEAF, 'lda_grass07': land.TURF}
WALLS = ('lda_flr05', 'lda_flr09', 'lda_grate02', 'lda_wall05', 'lts_unwal07', 'lda_trim01', 'lda_trim02', 'lda_trim03',
         'lda_wall02', 'lda_wall03', 'lda_wall04', 'lda_stone02')
SHADES, IVY, WATER, BED, WINDOW, CEILING = 'lda_light03', 'lda_ivy02', 'lda_water01', 'lmi_bed01', 'lda_window01', 'lda_lite01'
# The parts of the desks, and their materials.
DESK = dict(object132='dr_plank', box06='dr_frame')
# Beams of light, falling leaves and the painted shadows of the trees.
AIR = ('lkofx_clouds', 'lda_fall', 'lda_gobo1')
SHADOWS = 'lda_gobo1'
MODELS = dict(footlker='plc_footlker', lockerlg='plc_lockerlg', comppnl='plc_comppnl', plc_pwrcond='plc_pwrcond')
# The way from the foot of each bed to its head.
HEADS = dict(m16aa_03a=(0, -1), m16aa_05a=(0, -1), m16aa_07a=(-1, 0), m16aa_10a=(1, 0), m16aa_11a=(1, 0), m16aa_12a=(0, 1))
SUN = dict(way=[.602, .749, .276], rgb=[2.9, 1.95, 1.15], air=1.2, reach=200)
EYE = np.array([45.4, 60., 9.])
# How bright the sky over the skylights is, and the lanterns, in the bake.
SKYLIGHT, LANTERN = 5. * np.array([1., 1., .90]), np.array([13., 11.2, 8.4])
LIFT = {}
# The estate's own colours for materials of the Enclave.
SKINS = dict(dr_flags='dr_inlay', dr_board='dr_plank', dr_beam='dr_post', dr_slats='dr_blind', dr_trim='dr_redtrim')


def named(mesh):
    return mesh | dict(texture=SAME.get(mesh['texture'], mesh['texture']))


def part_of(mesh, faces):
    """The mesh with only some of its faces, without unused points."""
    faces = np.asarray(faces).reshape(-1, 3)
    used, local = np.unique(faces, return_inverse=True)
    return mesh | {key: mesh[key][used] for key in ('points', 'uv', 'uv2')} | dict(faces=local.reshape(-1, 3))


def sorted_out(mesh):
    """The canisters and small steel parts of a trim mesh, and what is left
    of it for the walls."""
    if mesh['texture'] != 'lda_trim01':
        return [], [], mesh
    boxes, steel, left = list(props.canisters(mesh)), [], []
    for faces in fittings.pieces(mesh):
        if len(faces) == props.CANISTER:
            continue
        points = mesh['points'][faces].reshape(-1, 3)
        (steel if np.ptp(points, axis=0).max() < 1 and np.ptp(points[:, 2]) < .3 else left).append(faces)
    return boxes, steel, part_of(mesh, np.concatenate(left)) if left else None


def desk(room, mesh):
    """Whether a mesh belongs to the desks. The walls' builder would carve
    louvres into their tops."""
    return room == DESKS and mesh['node'] in DESK


def flat(mesh, skin):
    """The original's shape with hard edges and another material."""
    corner = mesh['points'][mesh['faces']]
    way = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    solid = np.linalg.norm(way, axis=1) > 1e-9
    corner, way = corner[solid], unit(way[solid])
    axis = np.abs(way).argmax(1)
    uv = np.stack([corner[i][:, [k for k in range(3) if k != a]] for i, a in enumerate(axis)])
    return dict(texture=skin, lightmap=mesh['lightmap'], positions=corner.reshape(-1, 3), normals=np.repeat(way, 3, 0), uv=uv.reshape(-1, 2),
                uv2=mesh['uv2'][mesh['faces'][solid]].reshape(-1, 2), indices=np.arange(solid.sum() * 3))


def bed(room, mesh):
    points = mesh['points'][np.unique(mesh['faces'])]
    low, high = points.min(0), points.max(0)
    way = np.array([*HEADS[room], 0.])
    side = np.array([-way[1], way[0], 0])
    long, wide = abs((high - low) @ way), abs((high - low) @ side)
    kit = corridors.bed(np.array([-long / 2, -wide / 2, low[2]]), np.array([long / 2, wide / 2, high[2]]))
    return fittings.moved(kit, np.stack([way, side, [0, 0, 1.]], 1), [*(low + high)[:2] / 2, 0])


def placed(git):
    """The places of the lockers, the panel and the conductors, by template."""
    found = {}
    text = git.read_text()
    for name, rest in re.findall(r'TemplateResRef: resref "([^"]+)"(.*?)(?=TemplateResRef|\Z)', text[text.index('Placeable List'):], re.S):
        model = next((model for start, model in MODELS.items() if name.startswith(start)), None)
        if model:
            at = [float(re.search(rf'\b{axis}: float (\S+)', rest)[1]) for axis in 'XYZ']
            found.setdefault(name, (model, []))[1].append(at)
    return found


def furnish(room, path, place, solid):
    """The new parts of one room with the original's light names, and the
    meshes that they replace."""
    surfaces, cuts = [], {}
    count = dict(canisters=0, shades=0, windows=0, lamps=0, beds=0, displays=0, drawers=0)

    def add(kit, sources=solid):
        for surface in kit.surfaces(corridors.GLOW | props.GLOW | dantooine_furniture.GLOW):
            surface = surface | {key: np.asarray(surface[key]) for key in ('positions', 'normals', 'uv', 'indices')}
            surfaces.extend([surface] if 'glow' in surface else halls.relight(surface, sources))
    crates = set()
    for mesh in corridors.loaded(path, place, ('lda_trim01',)):
        boxes, steel, _ = sorted_out(mesh)
        for faces, way, foot in boxes:
            middle = foot + (0, 0, .4)
            kit = props.canister(int(np.abs(middle * 977).sum()) % 100003)
            add(halls.shifted(kit, way, foot), [part_of(mesh, faces)])
            crates.add(tuple(middle))
            count['canisters'] += 1
        surfaces += [flat(part_of(mesh, faces), fittings.STEEL) for faces in steel]
    crates = np.array(sorted(crates)).reshape(-1, 3)
    for mesh in corridors.loaded(path, place, (SHADES,)):
        cuts[mesh['node']] = len(mesh['faces'])
        for faces in fittings.pieces(mesh):
            if len(faces) == props.LANTERN:
                add(props.shade(mesh['points'][faces]))
                count['shades'] += 1
            else:
                surfaces.append(flat(mesh | dict(faces=faces), props.SHADE) | dict(glow=props.GLOW[props.SHADE], lightmap=None))
    for mesh in corridors.loaded(path, place, (BED,)):
        cuts[mesh['node']] = len(mesh['faces'])
        add(bed(room, mesh), [mesh])
        count['beds'] += 1
    for mesh in corridors.loaded(path, place, (CEILING,)):
        cuts[mesh['node']] = len(mesh['faces'])
        for faces in corridors.flats(mesh):
            add(fittings.lamp(1200 + count['lamps'], mesh['points'], mesh['uv'], faces))
            count['lamps'] += 1
    for number, (mesh, faces, kind, whole) in enumerate(corridors.windows(path, place)):
        cuts[mesh['node']] = len(mesh['faces'])
        corner = mesh['points'][faces]
        if len(crates) and np.linalg.norm(crates - corner.mean((0, 1)), axis=1).min() < .55 and np.ptp(corner.reshape(-1, 3), axis=0).max() < .8:
            continue    # A canister has its own windows.
        if whole:
            add(fittings.pipes(1000 + number, mesh['points'], mesh['uv'], faces, 10) if kind == 'pipes' else
                corridors.pane(1000 + number, mesh['points'], mesh['uv'], faces, corridors.HAZE), [mesh] if mesh['lightmap'] else solid)
        else:
            surfaces.append(flat(mesh | dict(faces=faces), WINDOW) | dict(uv=mesh['uv'][faces].reshape(-1, 2)))
        count['windows'] += 1
    for mesh in corridors.loaded(path, place, (SHADOWS,)):
        cuts[mesh['node']] = len(mesh['faces'])
    for mesh in corridors.loaded(path, place, tuple(dantooine_furniture.DISPLAYS)):
        cuts[mesh['node']] = len(mesh['faces'])
        for faces in fittings.pieces(mesh):
            add(dantooine_furniture.display(mesh, faces))
            count['displays'] += 1
    for mesh in corridors.loaded(path, place, ('lda_trim03', 'lda_wall04')) if room == DESKS else ():
        if not desk(room, mesh):
            continue
        cuts[mesh['node']] = len(mesh['faces'])
        surfaces.append(flat(mesh, DESK[mesh['node']]))
        for faces in fittings.pieces(mesh):
            corner = mesh['points'][faces]
            size = np.ptp(corner.reshape(-1, 3), axis=0)
            if len(faces) == 2 and size[2] > .5 and np.hypot(*size[:2]) > 1.5:
                add(dantooine_furniture.drawers(corner), [part_of(mesh, faces)])
                count['drawers'] += 1
    print(room, count, flush=True)
    for surface in surfaces:
        surface['positions'] = surface['positions'] - place
        if not surface.get('lightmap'):
            surface.pop('uv2', None)
            surface.pop('lightmap', None)
    return fittings.merged(surfaces), cuts


def backing(solid, place, relit):
    """The original's walls, 4 centimetres further out. They close the thin
    gaps that open where edges are rounded. They are black, so that the slots
    between the slats stay dark as in the original."""
    out = []
    for mesh in solid:
        points = mesh['points'] - place
        normals = vertex_normals(points, mesh['faces'], weld(points))
        out.append(dict(texture=fittings.BLACK, lightmap=relit[mesh['lightmap']], positions=points - normals * .04, normals=normals,
                        uv=mesh['uv'], uv2=mesh['uv2'], indices=mesh['faces'].ravel()))
    return fittings.merged(out)


def light(rooms, loaded, walls, places, branches, paint, art, baker, out):
    parts = []

    def add(room, mesh, albedo, normals, cover=1, **more):
        parts.append(dict(points=mesh['points'] + places[room], normals=normals, uv2=mesh['uv2'], faces=mesh['faces'],
                          lightmap=mesh['lightmap'], albedo=albedo, cover=cover, lamp=False) | more)
    for room in walls:
        for mesh in loaded[room]:
            new = (enclave.SKINS | {land.TURF: 'dr_ground'}).get(mesh['texture'])
            colour = dantooine_light.mean(paint / f'{new}.tga') if new else np.array([.06, .06, .015])
            normals = mesh.get('normals')
            add(room, mesh, colour, vertex_normals(mesh['points'], mesh['faces'], weld(mesh['points'])) if normals is None else normals,
                .45 if mesh['texture'] == land.LEAF else 1)
        for mesh in walls[room]:
            plain = mesh['plain']
            add(room, plain | dict(points=plain['points'] - places[room], lightmap=mesh['lightmap']),
                dantooine_light.mean(paint / f"{mesh['skin']}.tga"), plain['normals'])
    for room in places:
        if room == SKY:
            continue
        facts = json.loads((rooms / f'{room}.json').read_text())['meshes']
        kinds = {mesh['texture'] for mesh in facts if mesh['texture']} - set(AIR) - {'lda_bark04', 'lda_leaf04', 'lda_grass07'}
        for mesh in meshwork.read(rooms / f'{room}.glb', tuple(sorted(kinds))):
            if mesh['texture'] in WALLS:
                boxes, steel, _ = sorted_out(mesh)
                kept = [faces for faces, _, _ in boxes] + steel
                if not dantooine_walls.original(named(mesh)) and not desk(room, mesh):
                    if not kept:
                        continue
                    mesh = part_of(mesh, np.concatenate(kept))
            faces = mesh['faces']
            ways = np.repeat(unit(face_normals(mesh['points'], faces)), 3, 0)
            mesh.update(points=mesh['points'][faces.ravel()], uv2=mesh['uv2'][faces.ravel()], faces=np.arange(faces.size).reshape(-1, 3))
            thin = mesh['texture'] in (IVY, WATER)
            more = dict(glow=LANTERN) if mesh['texture'] == SHADES else dict(glow=LANTERN * .5) if mesh['texture'] == CEILING else {}
            add(room, mesh, dantooine_light.mean(art / f"{mesh['texture']}.png") * (0 if thin else 1), ways, 0 if thin else 1, **more)
    for room, lightmap, mesh in branches:
        add(room, dict(points=mesh['positions'], uv2=mesh['uv2'], faces=mesh['indices'].reshape(-1, 3), lightmap=None),
            dantooine_light.mean(paint / 'dr_bark.tga'), mesh['normals'])
    # The original has a dark box around all rooms.
    for mesh in meshwork.read(rooms / f'{SKY}.glb', ('lda_trim03',)):
        add(SKY, mesh | dict(lightmap=None), np.full(3, .1), vertex_normals(mesh['points'], mesh['faces'], weld(mesh['points'])))
    dome = meshwork.read(rooms / f'{SKY}.glb', tuple(f'lda_smallsky{k}' for k in range(1, 6)))
    for mesh in dome:
        mesh['points'] = mesh['points'] + places[SKY]
    return dantooine_light.bake(baker, parts, dantooine_light.painted_sky(dome, art, EYE) * SKYLIGHT, SUN, art, out, 5, 1., LIFT, directed=True)


def grown(rng, rooms, art, loaded, places):
    """The two trees of the courtyard with real branches."""
    picture = np.asarray(Image.open(art / 'lda_leaf04.png').convert('RGBA')).astype('f4')
    side = len(picture)
    rows, columns = np.nonzero(picture[..., 3] > 128)
    leaves = np.stack([(columns + .5) / side, 1 - (rows + .5) / side], 1)
    leaves = leaves[(leaves[:, 1] > .42) | (np.abs(leaves[:, 0] - .38) > .16) & (leaves[:, 1] > .06)]
    leaves = leaves[rng.choice(len(leaves), min(len(leaves), 60000), replace=False)]
    trunks = [mesh for mesh in loaded if mesh['texture'] == land.TRUNK]
    cards = [card for mesh in loaded if mesh['texture'] == land.LEAF for card in enclave.pieces(mesh)]
    print(len(trunks), 'trunks', len(cards), 'pictures of leaves', flush=True)
    # Leaves take the light of the nearest place on their trunk. Its undersides
    # are dark, so only the upper sides of the thick branches count.
    lit = []
    for trunk in trunks:
        up = (trunk['normals'][:, 2] > .45) & (trunk['points'][:, 2] > np.median(trunk['points'][:, 2]))
        lit.append(trunk | dict(points=trunk['points'][up], uv2=trunk['uv2'][up]))
    return list(zip(trunks, dantooine_trees.trees(rng, lit, cards, leaves)))


def build(rooms, paint, art, git, baker, reducer, out):
    rng = np.random.default_rng(16)
    facts = {path.stem: json.loads(path.read_text()) for path in sorted(rooms.glob('m16aa_*.json'))}
    places = {room: np.array(fact['room_offset'], 'f8') for room, fact in facts.items() if fact['meshes']}
    made = [room for room in places if room != SKY]
    loaded = {room: [named(mesh) for mesh in meshwork.read(rooms / f'{room}.glb', ('lda_bark04', 'lda_leaf04', 'lda_grass07'))] for room in made}
    for mesh in loaded[COURT]:
        if mesh['texture'] == land.TRUNK:
            # The original's bark lies on its side.
            mesh['uv'] = mesh['uv'][:, ::-1]
    enclave.shaped(rng, loaded, places)
    trees = grown(rng, rooms, art, loaded[COURT], places)
    branches = [(COURT, trunk['lightmap'], tree['mesh']) for trunk, tree in trees if tree['mesh']]
    every, solid = [], {room: [] for room in made}
    for room in made:
        for mesh in corridors.loaded(rooms / f'{room}.glb', places[room], WALLS):
            mesh = named(mesh) | dict(room=room, count=len(mesh['faces']), stiff=True, bare=False)
            if mesh['lightmap']:
                solid[room].append(mesh)
            if dantooine_walls.original(mesh) or desk(room, mesh):
                continue
            left = sorted_out(mesh)[2]
            if left:
                every.append(left)
    walls = {room: [] for room in made}
    for mesh in dantooine_walls.remodel(every):
        mesh['skin'] = SKINS.get(mesh['skin'], mesh['skin'])
        walls[mesh['room']].append(mesh)
    tops = np.concatenate([mesh['plain']['points'][mesh['plain']['faces']] for wall in walls.values() for mesh in wall])
    target = out / 'rooms' / MODULE
    target.mkdir(parents=True)
    maps = out / 'light'
    maps.mkdir()
    relit = light(rooms, loaded, walls, places, branches, paint, art, baker, maps)
    index, used = dict(rooms={}, textures={}, finishes={}), {'dr_ground', 'dr_watersky'}
    doors = {}
    for name, at in enclave.doors(git):
        doors.setdefault(name, []).append(at)
    front = {name: doors.pop(name) for name in ('dan16_door03', 'dan16_door004', 'dan16_door005')}
    for room in made:
        surfaces, cuts, plants, joined = [], {}, [], {}
        for mesh in loaded[room]:
            if mesh['texture'] == land.LEAF:
                cuts[mesh['node']] = len(mesh['faces'])
            elif mesh['texture'] == land.TRUNK:
                cuts[mesh['node']] = mesh['count']
                surfaces.append(dict(texture='dr_bark', lightmap=relit[mesh['lightmap']], positions=mesh['points'], normals=mesh['normals'],
                                     uv=mesh['uv'], uv2=mesh['uv2'], indices=mesh['faces'].ravel()))
            else:
                mesh['normals'] = vertex_normals(mesh['points'], mesh['faces'], weld(mesh['points']))
                plants.append(dict(lightmap=relit[mesh['lightmap']], fill=True, clumps=enclave.lawn(rng, mesh)))
        for trunk, tree in trees if room == COURT else ():
            if tree['mesh']:
                surfaces.append(dict(texture='dr_bark', lightmap=relit[trunk['lightmap']], **tree['mesh']))
                plants.append(dict(lightmap=relit[trunk['lightmap']], fill=False, clumps=tree['clumps']))
        for mesh in walls[room]:
            if mesh['skin'] == 'dr_cast':
                mesh['made'] = halls.metres(room, mesh['node'], mesh['made'])
            mesh['skin'] = {'dr_cast': halls.CAST, halls.FRAME: corridors.FRAME}.get(mesh['skin'], mesh['skin'])
            cuts[mesh['node']] = mesh['count']
            joined.setdefault((mesh['skin'], mesh['lightmap']), []).append(mesh['made'])
        for (skin, lightmap), parts in joined.items():
            starts = np.cumsum([0] + [len(m['points']) for m in parts])
            columns = {new: np.concatenate([m[old] for m in parts]) for new, old in
                       (('positions', 'points'), ('normals', 'normals'), ('uv', 'uv'), ('uv2', 'uv2'))}
            columns['positions'] = columns['positions'] - places[room]
            surface = dict(texture=skin, **columns, indices=np.concatenate([m['faces'] + s for m, s in zip(parts, starts)]).ravel())
            if lightmap:
                surfaces.append(surface | dict(lightmap=relit[lightmap]))
            else:
                surface.pop('uv2')
                near = [mesh | dict(points=mesh['points'] - places[room]) for mesh in solid[room]]
                surfaces += [s | dict(lightmap=relit[s['lightmap']]) for s in halls.relight(surface, near)]
        for mesh in corridors.loaded(rooms / f'{room}.glb', places[room], ('lda_trim01',)):
            if not dantooine_walls.original(mesh) or sorted_out(mesh)[0]:
                cuts[mesh['node']] = len(mesh['faces'])
        extra, gone = furnish(room, rooms / f'{room}.glb', places[room], solid[room])
        cuts.update(gone)
        surfaces += [s | dict(lightmap=relit[s['lightmap']]) if s.get('lightmap') else s for s in extra]
        surfaces += backing(solid[room], places[room], relit)
        for mesh in meshwork.read(rooms / f'{room}.glb', (WATER,)):
            cuts[mesh['node']] = len(mesh['faces'])
            surfaces.append(dict(texture='dr_water', lightmap=relit[mesh['lightmap']], positions=mesh['points'], normals=np.tile([0., 0, 1], (len(mesh['points']), 1)),
                                 uv=mesh['points'][:, [1, 0]] / 4, uv2=mesh['uv2'], indices=mesh['faces'].ravel()))
        for mesh in corridors.loaded(rooms / f'{room}.glb', places[room], (IVY,)):
            if mesh['lightmap']:
                mesh['normals'] = vertex_normals(mesh['points'], mesh['faces'], weld(mesh['points']))
                plants.append(dict(lightmap=relit[mesh['lightmap']], fill=False, clumps=land.creeper(rng, mesh, places[room])))
        index['finishes'][room] = {'lda_grass07': 'dr_ground'} | {old: new for old, new in relit.items() if old.startswith(room + '_')}
        for patch in plants:
            if patch['fill']:
                hidden = fittings.covered(np.array([clump['foot'] for clump in patch['clumps']]) + places[room], tops)
                patch['clumps'] = [c for c, gone in zip(patch['clumps'], hidden) if not gone]
        section = dict(version=1, module=MODULE, room=room, low=[-9000] * 3, high=[9000] * 3, cuts=cuts,
                       surfaces=surfaces, plants=[patch for patch in plants if patch['clumps']])
        if room == COURT:
            # The engine only draws added plants in an area with a sun. The bake
            # already holds the sunlight, and a live sun would shine through the
            # gaps between the original's walls. This one is almost dark.
            section['sun'] = SUN | dict(rgb=[.001] * 3, air=0)
            section['furniture'] = estate.furniture(front, places[room]) + props.furniture(doors, places[room], reducer)
            section['furniture'] += dantooine_furniture.furniture(placed(git), places[room])
            used |= {s['texture'] for entry in section['furniture'] for part in entry['rig']['parts'].values() for s in part['surfaces']}
        for surface in surfaces:
            land.reduce(surface, reducer)
            used.add(surface['texture'])
            if np.abs(np.linalg.norm(surface['normals'], axis=1) - 1).max() > .01:
                raise ValueError(f"{room}: {surface['texture']} has normals that are not of length 1")
        triangles = sum(len(s['indices']) // 3 for s in surfaces)
        index['rooms'][room] = packed.encode(section, target / f'{room}.kjroom', True)
        print(room, len(surfaces), 'surfaces', triangles, 'triangles',
              sum(len(p['clumps']) for p in plants), 'clumps', flush=True)
    store = out / 'textures'
    store.mkdir()
    with tempfile.TemporaryDirectory() as cooked:
        cooked = Path(cooked)
        land.shrink(paint, thin := cooked / 'thin', used)
        optimize.textures(thin, cooked)
        shutil.rmtree(thin)
        for path in maps.iterdir():
            shutil.move(path, cooked / path.name)
        maps.rmdir()
        for path in sorted(cooked.iterdir()):
            index['textures'][path.name] = packed.store_blob(path, store)
    (out / 'pack.json').write_text(json.dumps(dict(version=1, modules={MODULE: index}), indent=1) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('rooms', 'paint', 'art', 'git', 'baker', 'reducer', 'out'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True)
    build(args.rooms, args.paint, args.art, args.git, args.baker, args.reducer.resolve(), args.out)


if __name__ == '__main__':
    main()
