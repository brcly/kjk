"""Remodel the landing courtyard and the round garden of the Jedi Enclave.

The area is `danm13`. Its walls, trees, stones, lamps, doors and sky use the
same builders as the grassland outside (`dantooine_land.py`). The outline and
the collision stay the original's. `--halls` builds the Council chamber
and the training room instead. `--corridors` builds the corridors, bedrooms
and workshop. The rooms that a run does not build still stop
light in its bake.
"""
import argparse
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

import dantooine_corridors as corridors
import dantooine_fittings as fittings
import dantooine_furniture
import dantooine_halls as halls
import dantooine_land as land
import dantooine_light
import dantooine_sky
import dantooine_trees
import dantooine_walls
import ebon_hawk
import meshwork
import optimize
import packed
from meshwork import divide, face_normals, unit, vertex_normals, weld

MODULE = 'danm13'
COURT, GARDEN, SKY = 'm13aa_01a', 'm13aa_02a', 'm13aa_99z'
OPEN = (COURT, GARDEN)
STONE, TRUNK, LEAF, TURF = land.STONE, land.TRUNK, land.LEAF, land.TURF
SKINS = {STONE: 'dr_stone', TRUNK: 'dr_bark'}
LAMP = 'lda_lite01'
# The roof edge has gaps between its flat blocks, so the ivy on it stays flat.
FLAT, TOWERS = ('lda_ivy01',), ('box04', 'box299')
# The sunken ramps and the garden's basins, with thin ledges that would tear.
LEDGES = ('object729', 'object730', 'object731', 'object140', 'object143', 'object144')
# The painted sun stands in slightly different directions from the two rooms.
# This is the way between them.
SUN = dict(way=[.602, .749, .276], rgb=[2.9, 1.95, 1.15], air=1.2, reach=200)
# The high walls hide much of the sky, so the shade gets more light from it
# than the open grassland does.
BRIGHT = 1.6
# Less of it reaches the rooms indoors, through their skylights and doorways.
INDOORS = 7.
EYE = np.array([190, 75.7, 14.3])


def doors(git):
    """Every door's template and place, from `kjk show m13aa.git`."""
    found, name, at, inside = [], None, {}, False
    for row in git.read_text().splitlines():
        if row.startswith('  ') and row[2] != ' ':
            inside = row.strip().startswith('Door List')
        key, _, value = row.strip().partition(': ')
        if inside and key == 'TemplateResRef':
            name, at = value.split('"')[1], {}
        elif inside and key in 'XYZ' and value.startswith('float'):
            at[key] = float(value.split()[1])
            if len(at) == 3:
                found.append((name, (at['X'], at['Y'], at['Z'])))
    return found


def pieces(mesh):
    """The mesh's separate pieces. Faces belong together where they share a
    corner with the same place in the picture."""
    corner = np.unique(np.column_stack([mesh['points'], mesh['uv']]).round(3), axis=0, return_inverse=True)[1].ravel()
    names = corner[mesh['faces']]
    group = np.arange(names.max() + 1)
    while True:
        least = group[names].min(1)
        np.minimum.at(group, names.ravel(), np.repeat(least, 3))
        if (group[names] == least[:, None]).all():
            break
    out = []
    for value in np.unique(least):
        used, local = np.unique(mesh['faces'][least == value], return_inverse=True)
        out.append(mesh | {key: mesh[key][used] for key in ('points', 'uv', 'uv2')} | dict(faces=local.reshape(-1, 3)))
    return out


def shaped(rng, loaded, places):
    """Divide and carve the stones and trunks."""
    for kind in SKINS:
        for room, meshes in loaded.items():
            for mesh in meshes:
                if mesh['texture'] != kind:
                    continue
                count, fields = len(mesh['faces']), np.column_stack([mesh['uv'], mesh['uv2']])
                points, fields, faces, fixed = divide(mesh['points'] + places[room], fields, mesh['faces'], land.EDGE[kind])
                points, normals = land.carve(kind, points, fields[:, :2], faces, fixed, None)
                mesh.update(count=count, points=points - places[room], normals=normals, uv=fields[:, :2],
                            uv2=fields[:, 2:], faces=faces)


def light(made, rooms, loaded, walls, places, branches, paint, art, baker, out):
    parts = []

    def add(room, mesh, albedo, normals, cover=1, lamp=False):
        parts.append(dict(points=mesh['points'] + places[room], normals=normals, uv2=mesh['uv2'], faces=mesh['faces'],
                          lightmap=mesh['lightmap'], albedo=albedo, cover=cover, lamp=lamp))
    done = {(room, mesh['node']) for room in made for mesh in walls[room]}
    for room, meshes in loaded.items():
        for mesh in meshes:
            new = (SKINS | {TURF: 'dr_ground'}).get(mesh['texture'])
            colour = dantooine_light.mean(paint / f'{new}.tga') if new else np.array([.06, .06, .015])
            normals = mesh.get('normals')
            if normals is None:
                normals = vertex_normals(mesh['points'], mesh['faces'], weld(mesh['points']))
            add(room, mesh, colour, normals, .45 if mesh['texture'] == LEAF else 1)
            done.add((room, mesh['node']))
        for mesh in walls[room]:
            plain = mesh['plain']
            add(room, plain | dict(points=plain['points'] - places[room], lightmap=mesh['lightmap']),
                dantooine_light.mean(paint / f"{mesh['skin']}.tga"), plain['normals'], .7 if mesh['skin'] == 'dr_ivy' else 1)
    for room in places:
        if room == SKY:
            continue
        facts = json.loads((rooms / f'{room}.json').read_text())['meshes']
        kinds = tuple(sorted({mesh['texture'] for mesh in facts if mesh['texture']}))
        for mesh in meshwork.read(rooms / f'{room}.glb', kinds):
            if (room, mesh['node']) in done:
                continue
            faces = mesh['faces']
            flat = np.repeat(unit(face_normals(mesh['points'], faces)), 3, 0)
            mesh.update(points=mesh['points'][faces.ravel()], uv2=mesh['uv2'][faces.ravel()],
                        faces=np.arange(faces.size).reshape(-1, 3))
            picture = art / f"{mesh['texture']}.png"
            if room not in made:
                mesh['lightmap'] = None
            add(room, mesh, dantooine_light.mean(picture) if picture.exists() else np.full(3, .2), flat,
                lamp=mesh['texture'] == LAMP and room in made)
    for room, lightmap, mesh in branches:
        add(room, dict(points=mesh['positions'], uv2=mesh['uv2'], faces=mesh['indices'].reshape(-1, 3), lightmap=None),
            dantooine_light.mean(paint / 'dr_bark.tga'), mesh['normals'])
    parts += [part for room in made if room in corridors.ROOMS for tool in [(room, rooms / f'{room}.glb', places[room])]
              for part in (*corridors.daylight(*tool), corridors.shell(*tool))]
    parts += [part for room in made if room in halls.HALLS for part in (*halls.daylight(room), halls.shell(room))]
    dome = meshwork.read(rooms / f'{SKY}.glb', dantooine_sky.NAMES)
    for mesh in dome:
        mesh['points'] = mesh['points'] + places[SKY]
    return dantooine_light.bake(baker, parts, dantooine_light.painted_sky(dome, art, EYE) * (BRIGHT if COURT in made else INDOORS * np.array([1.12, 1., .80])), SUN, art, out,
                                *((1, 1.) if COURT in made else (5, corridors.LAMPLIGHT if corridors.WORKSHOP in made else 4., halls.LIFT | corridors.LIFT)))


def screens(room, place):
    """Plain walls behind the thin walls on the sun's side. The player never
    sees them. Without them the low sun shines on the edges of the louvres.
    They leave out the places where corridors join."""
    turn = lambda low, high, middle, wide, deep: [
        (middle[0] + wide * np.cos(a), middle[1] + deep * np.sin(a)) for a in np.radians(np.linspace(low, high, 13))]
    if room == COURT:
        line, foot, top = turn(13, 88, (220, 75.7), 25, 30.5) + [(177, 106.2)], 12, 19.2
    else:
        line, foot, top = turn(18, 72, (82.2, 92.6), 19.5, 19.5), 5, 11.2
    line = np.array(line)
    points = np.concatenate([np.column_stack([line, np.full(len(line), z)]) for z in (foot, top)]) - place
    a = np.arange(len(line) - 1)
    b, c, d = a + 1, a + len(line) + 1, a + len(line)
    faces = np.concatenate([np.stack(t, 1) for t in ((a, b, c), (a, c, d))])
    out = unit(vertex_normals(points, faces, weld(points)))
    count = len(points)
    return dict(texture='dr_cast', positions=np.tile(points, (2, 1)), normals=np.concatenate([out, -out]),
                uv=np.tile(points[:, [0, 2]] / 3.4, (2, 1)), indices=np.concatenate([faces, faces[:, ::-1] + count]).ravel())


def ship(rooms, art, place, relit):
    """The Ebon Hawk's new surfaces, and the cuts for the original's."""
    meshes = meshwork.read(rooms / f'{COURT}.glb', (ebon_hawk.SKIN, ebon_hawk.GLASS))
    for mesh in meshes:
        mesh['points'] = mesh['points'] + place
    room = meshwork.read(rooms / f'{ebon_hawk.COCKPIT}.glb', ebon_hawk.COCKPIT_SKINS)
    for mesh in room:
        mesh['points'] = mesh['points'] + json.loads((rooms / f'{ebon_hawk.COCKPIT}.json').read_text())['room_offset']
    return ([part | dict(positions=part['positions'] - place, lightmap=relit.get(part['lightmap'], part['lightmap'])) if part.get('lightmap')
             else part | dict(positions=part['positions'] - place) for part in ebon_hawk.build(meshes, art, room)],
            {mesh['node']: len(mesh['faces']) for mesh in meshes if mesh['node'] in ebon_hawk.REPLACED})


def lawn(rng, mesh):
    return land.scatter(rng, mesh, np.full(len(mesh['points']), 2.2), lambda rng, uv, normal: (
        land.standing(rng, len(uv)), np.where(normal[:, 2] > .3, rng.uniform(.5, .85, len(uv)), 0)))


def build(made, rooms, paint, art, git, baker, reducer, out):
    picture = np.asarray(Image.open(art / 'lda_leaf02.png').convert('RGBA')).astype('f4')
    side = len(picture)
    rows, columns = np.nonzero(picture[..., 3] > 128)
    leaves = np.stack([(columns + .5) / side, 1 - (rows + .5) / side], 1)
    leaves = leaves[(leaves[:, 1] > .42) | (np.abs(leaves[:, 0] - .38) > .16) & (leaves[:, 1] > .06)]
    rng = np.random.default_rng(13)
    places = {path.stem: np.array(json.loads(path.with_suffix('.json').read_text())['room_offset'], 'f8')
              for path in sorted(rooms.glob('m13aa_*.glb'))}
    places = {room: at for room, at in places.items() if json.loads((rooms / f'{room}.json').read_text())['meshes']}
    loaded = {room: meshwork.read(rooms / f'{room}.glb', (*SKINS, LEAF, TURF)) for room in made}
    shaped(rng, loaded, places)
    grown, branches = {}, []
    for room, meshes in loaded.items():
        trunks = [mesh for mesh in meshes if mesh['texture'] == TRUNK]
        cards = [card for mesh in meshes if mesh['texture'] == LEAF for card in pieces(mesh)]
        print(room, len(trunks), 'trunks', len(cards), 'pictures of leaves', flush=True)
        grown[room] = list(zip(trunks, dantooine_trees.trees(rng, trunks, cards, leaves)))
        branches += [(room, trunk['lightmap'], tree['mesh']) for trunk, tree in grown[room] if tree['mesh']]
    walls = {room: [] for room in made}
    every = [(room, mesh) for room in made for mesh in meshwork.read(rooms / f'{room}.glb', tuple(dantooine_walls.PARTS))
             if mesh['node'] not in halls.NODES.get(room, ())]
    for room in made:
        if room in corridors.ROOMS:
            path = rooms / f'{room}.glb'
            whole, part = corridors.gone(room, path), corridors.shelves(path, places[room])[1]
            every = [(r, mesh if r != room else corridors.without(mesh, part) | dict(count=len(mesh['faces'])))
                     for r, mesh in every if r != room or mesh['node'] not in whole and not mesh['node'].startswith('clamp')]
    every = [(room, mesh) for room, mesh in every if len(mesh['faces'])]
    for room, mesh in every:
        if room in corridors.CORRIDORS:
            mesh['texture'] = 'lda_unwal07' if mesh['node'] in corridors.STRETCHED else mesh['texture']
        mesh.update(room=room, points=mesh['points'] + places[room], count=mesh.get('count', len(mesh['faces'])),
                    stiff=mesh['texture'] in FLAT or mesh['node'] in TOWERS + LEDGES + halls.PANELS or room in corridors.CORRIDORS,
                    bare=mesh['node'] == corridors.HOSES or room in OPEN and mesh['texture'] == 'lda_wall02' and mesh['node'] not in TOWERS)
    for mesh in dantooine_walls.remodel([mesh for _, mesh in every]):
        walls[mesh['room']].append(mesh)
    hull = [mesh['points'][mesh['faces']] + places[COURT] for mesh in meshwork.read(rooms / f'{COURT}.glb', ('lda_ehawk01',))] if COURT in made else []
    tops = np.concatenate([mesh['plain']['points'][mesh['plain']['faces']] for wall in walls.values() for mesh in wall] + hull)
    target = out / 'rooms' / MODULE
    target.mkdir(parents=True)
    maps = out / 'light'
    maps.mkdir()
    relit = light(made, rooms, loaded, walls, places, branches, paint, art, baker, maps)
    index = dict(rooms={}, textures={}, finishes={})
    used = {'dr_ground', 'dr_watersky'}
    if COURT in made:
        ebon_hawk.daylight(maps / f'{ebon_hawk.CABIN}.tga')
        index['finishes'][SKY] = {n: n.replace('lda_sky000', 'dr_sky') for n in dantooine_sky.NAMES}
    for room, meshes in loaded.items():
        surfaces, cuts, plants, joined = [], {}, [], {}
        for mesh in meshes:
            if mesh['texture'] == LEAF:
                cuts[mesh['node']] = len(mesh['faces'])
            elif mesh['texture'] in SKINS:
                cuts[mesh['node']] = mesh['count']
                surfaces.append(dict(texture=SKINS[mesh['texture']], lightmap=relit[mesh['lightmap']], positions=mesh['points'],
                                     normals=mesh['normals'], uv=mesh['uv'], uv2=mesh['uv2'], indices=mesh['faces'].ravel()))
            else:
                mesh['normals'] = vertex_normals(mesh['points'], mesh['faces'], weld(mesh['points']))
                plants.append(dict(lightmap=relit[mesh['lightmap']], fill=True, clumps=lawn(rng, mesh)))
        for trunk, tree in grown[room]:
            if tree['mesh']:
                surfaces.append(dict(texture='dr_bark', lightmap=relit[trunk['lightmap']], **tree['mesh']))
                plants.append(dict(lightmap=relit[trunk['lightmap']], fill=False, clumps=tree['clumps']))
        for mesh in walls[room]:
            if room in corridors.ROOMS and mesh['skin'] == halls.FRAME:
                mesh['skin'] = corridors.FRAME
            if room not in OPEN and mesh['skin'] == 'dr_cast':
                mesh['made'] = halls.metres(room, mesh['node'], mesh['made'])
                mesh['skin'] = 'dr_cast' if mesh['node'] in halls.SMOOTH else halls.CAST
            cuts[mesh['node']] = mesh['count']
            joined.setdefault((mesh['skin'], mesh['lightmap']), []).append(mesh['made'])
            if mesh['skin'] == 'dr_ivy':
                plants.append(dict(lightmap=relit[mesh['lightmap']], fill=False,
                                   clumps=land.creeper(rng, mesh['made'], places[room])))
        loose = []
        for (skin, lightmap), parts in joined.items():
            starts = np.cumsum([0] + [len(m['points']) for m in parts])
            columns = {new: np.concatenate([m[old] for m in parts]) for new, old in
                       (('positions', 'points'), ('normals', 'normals'), ('uv', 'uv'), ('uv2', 'uv2'))}
            columns['positions'] = columns['positions'] - places[room]
            surface = dict(texture=skin, **columns, indices=np.concatenate([m['faces'] + s for m, s in zip(parts, starts)]).ravel())
            (surfaces if lightmap else loose).append(surface | (dict(lightmap=relit[lightmap]) if lightmap else {}))
        lamps = meshwork.read(rooms / f'{room}.glb', (LAMP,))
        solid = [mesh for mesh in meshwork.read(rooms / f'{room}.glb', tuple(dantooine_walls.PARTS)) if mesh['lightmap']]
        for surface in loose:
            # The original gives these parts no light texture of their own.
            surface.pop('uv2')
            surfaces += [s | dict(lightmap=relit[s['lightmap']]) for s in halls.relight(surface, solid)]
        for mesh in lamps + solid:
            mesh['points'] = mesh['points'] + places[room]
        extra, gone = (fittings.fittings(room, lamps, solid, places[room]) if room in OPEN
                       else (corridors if room in corridors.ROOMS else halls).furnish(room, rooms / f'{room}.glb', places[room]))
        cuts.update(gone)
        surfaces += [s | dict(lightmap=relit[s['lightmap']]) if s.get('lightmap') else s for s in extra]
        if room in OPEN:
            surfaces.append(screens(room, places[room]))
        else:
            path, kept = rooms / f'{room}.glb', lambda mesh: mesh
            if room in corridors.ROOMS:
                whole, part = corridors.gone(room, path), corridors.shelves(path, places[room])[1]
                kept = lambda mesh: mesh | dict(faces=mesh['faces'][:0]) if mesh['node'] in whole else corridors.without(mesh, part)
            surfaces += halls.backing(room, path, relit, kept)
        if room == COURT:
            extra, gone = ship(rooms, art, places[room], relit)
            surfaces += extra
            cuts.update(gone)
        index['finishes'][room] = {TURF: 'dr_ground'} | {old: new for old, new in relit.items() if old.startswith(room + '_')}
        for patch in plants:
            feet = np.array([clump['foot'] for clump in patch['clumps']]) + places[room]
            hidden = fittings.covered(feet, tops)
            patch['clumps'] = [c for c, gone in zip(patch['clumps'], hidden) if not gone or c['kind'] > land.HANGING]
        section = dict(version=1, module=MODULE, room=room, low=[-9000] * 3, high=[9000] * 3, cuts=cuts,
                       surfaces=surfaces, plants=[patch for patch in plants if patch['clumps']])
        if room == COURT:
            section.update(sun=SUN, furniture=fittings.furniture(places[room], doors(git)) +
                           dantooine_furniture.furniture(dantooine_furniture.placed(git), places[room]))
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
    parser.add_argument('--halls', action='store_true', help='build the Council chamber and the training room')
    parser.add_argument('--corridors', action='store_true', help='build the corridors, bedrooms and workshop')
    args = parser.parse_args()
    if args.out.exists():
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True)
    build(corridors.ROOMS if args.corridors else halls.HALLS if args.halls else OPEN, args.rooms, args.paint, args.art, args.git, args.baker, args.reducer.resolve(), args.out)


if __name__ == '__main__':
    main()
