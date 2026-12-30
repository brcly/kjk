"""Builds all rooms of the Endar Spire as a mod.

    build.py <export of the original> <mod folder>

`build.sh` in this folder makes the export, runs this file and bakes the light. The export holds these files.

- The rooms `m01aa_01a.glb`, `m01aa_02a.glb`, `m01aa_03a.glb`, `m01aa_04a.glb`, `m01aa_10.glb`, `m01aa_05a.glb`, `m01aa_06b.glb`, `m01aa_09.glb`, `m01aa_06a.glb`, `m01aa_07a.glb`, `m01aa_08c.glb`, `m01aa_08a.glb` and `m01aa_08b.glb`.
- The rooms of the Starboard Section, `m01ab_09a.glb`, `m01ab_09b.glb`, `m01ab_10a.glb`, `m01ab_11a.glb` and `m01ab_12a.glb`.
- The stars round the ship, `m01aa_07b.glb`.
- The models of the door, the footlocker, the chair and the pipes.

Lengths are metres.
"""
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import bays  # noqa: E402
import bedwall  # noqa: E402
import bend  # noqa: E402
import bridge  # noqa: E402
import broken  # noqa: E402
import cargo  # noqa: E402
import carried  # noqa: E402
import corridor  # noqa: E402
import crossing  # noqa: E402
import deskwall  # noqa: E402
import door  # noqa: E402
import doorframe  # noqa: E402
import east  # noqa: E402
import fittings  # noqa: E402
import furnishings  # noqa: E402
import stoppers  # noqa: E402
import hall  # noqa: E402
import junction  # noqa: E402
import lamps  # noqa: E402
import laststand  # noqa: E402
import lightmap  # noqa: E402
import north  # noqa: E402
import paint  # noqa: E402
import power  # noqa: E402
import gallery  # noqa: E402
import grate  # noqa: E402
import quarters  # noqa: E402
import redpaint  # noqa: E402
import room_file  # noqa: E402
import south  # noqa: E402
import starboard  # noqa: E402
import stars  # noqa: E402
import station  # noqa: E402
import trims  # noqa: E402
import west  # noqa: E402
from relief import Curve, Relief, box, layout, lines  # noqa: E402

ROOM = quarters.ROOM
LIT, UNLIT = 59, 14  # The original meshes whose settings the new ones take, with and without baked light.
# The new room replaces every original mesh except number 0.
HIDE = list(range(1, 61))
# The same for the corridor. The scorch marks stay, and so do a few faces outside the room.
CORRIDOR_LIT, CORRIDOR_UNLIT = 30, 29
CORRIDOR_KEPT = (2, 3, 45, 47)
# The same for the crossing. The scorch marks, the darkness behind both wrecked ends and a few faces outside the room stay.
CROSSING_LIT, CROSSING_UNLIT = 41, 4
CROSSING_KEPT = (2, 7, 63, 64, 66)
CROSSING_DECK = (55, 56)
# The same for the transfer station. The backs of its lockers and the frame in the north doorway stay.
STATION_LIT, STATION_UNLIT = 3, 14
STATION_KEPT = (17, 19, 29, 32, 38)
# The same for the curved corridor. A few faces outside the room stay, and the scorch marks move to the new panels.
BEND_LIT, BEND_UNLIT = 10, 8
BEND_KEPT = (1,)
BEND_STAINS = (5, 20)
BEND_DECK = (3,)
# The same for the junction.
JUNCTION_LIT, JUNCTION_UNLIT = 4, 1
JUNCTION_KEPT = (0, 23)
JUNCTION_DECK = (21,)
JUNCTION_STAINS = 20
# The same for the north corridor.
NORTH_LIT, NORTH_UNLIT = 2, 1
NORTH_KEPT = (0,)
NORTH_DECK = (9,)
# The same for the west corridor. The glass of the windows and the dark hull behind them stay.
WEST_LIT, WEST_UNLIT = 1, 5
WEST_KEPT = (18, 22)
WEST_DECK = (20,)
# The same for the hall behind the slope.
HALL_LIT, HALL_UNLIT = 10, 5
HALL_KEPT = (0,)
HALL_DECK = (1, 29)
HALL_STAINS = 28
# The same for the bridge. The first version replaces the meshes in BRIDGE_CUT. The glass of the windows, the red hull outside, the control boards and the turning signs on the screens stay.
BRIDGE_LIT, BRIDGE_UNLIT = 25, 55
BRIDGE_KEPT = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 64, 66)
BRIDGE_CUT = (15, 16, 17, 18, 19, 20, 21, 23, 25, 31, 37, 39, 42, 47, 48, 56, 57, 60, 63, 67, 68, 69, 70, 72)
# The same for the corridor east of the bridge.
EAST_LIT, EAST_UNLIT = 1, 14
EAST_KEPT = (0,)
EAST_DECK = (6,)
# The same for the room of the last stand.
STAND_LIT, STAND_UNLIT = 21, 29
STAND_KEPT = (0,)
# The same for the corridor south of that room.
SOUTH_LIT, SOUTH_UNLIT = 6, 1
SOUTH_KEPT = (0,)
SOUTH_DECK = (12,)
# The same for the cargo hall. The stars and the dust in the light of the windows stay.
CARGO_LIT, CARGO_UNLIT = 22, 10
CARGO_KEPT = (0, 1, 2)
# The same for the power hall. A wall of the original behind the north door stays.
POWER_LIT, POWER_UNLIT = 13, 17
POWER_KEPT = (2,)
# The same for the gallery of the pods. Mesh 1 cannot be a template, because its node is turned. The two that stay are a desk with its lamps.
GALLERY_LIT, GALLERY_UNLIT = 36, 31
GALLERY_KEPT = (0, 1)
GALLERY_DECK = (36,)
HALL_SWAP = {'h2_guide': 'h2_cove', corridor.PLAIN: 'rs_worn', 'rs_floorpad': 'rs_hallpad', bridge.POLE: bridge.HALLPOLE}        # The pads on both decks are nearly black.
# The same for the corridors of the Starboard Section.
STARBOARD_LIT, STARBOARD_UNLIT = 1, 4
STARBOARD_KEPT = (0,)
STARBOARD_DECK = (30, 35, 46)
STARBOARD_STAINS = 67
PAINTS = {quarters.RED: 'rs_frame', quarters.PALE: 'rs_baypale', quarters.DARK: 'rs_iron',
          quarters.HULL: 'rs_worn', quarters.STEEL: 'rs_rim', quarters.SHADE: 'rs_shaded'}


def joined(meshes, **facts):
    """Several meshes as one."""
    first = np.cumsum([0] + [len(m['points']) for m in meshes])
    keys = [k for k in ('points', 'normals', 'uv', 'uv2') if meshes[0].get(k) is not None]
    return dict(uv2=None) | {k: np.concatenate([m[k] for m in meshes]) for k in keys} | facts | dict(
        faces=np.concatenate([m['faces'] + n for m, n in zip(meshes, first)]))


def flat_uv(points, normals, size=2):
    """A picture of `size` metres, laid on each face along its two longest directions."""
    way = abs(normals).argmax(1)[:, None]
    return np.where(way == 1, points[:, [0, 2]], np.where(way == 0, points[:, 1:], points[:, :2])) / size


def solid_parts():
    """The furniture, the arches, the walls behind the beds and the desks, and everything carried over."""
    early, late = carried.room()
    crown = corners_of(early + late, 'rs_crown')
    new = furnishings.both(*(carried.HERE / f'bed-{side}.npz' for side in ('right', 'left')))
    new += bedwall.wall() + deskwall.arches() + deskwall.wall() + deskwall.reveals() + deskwall.panes()
    new += bays.joints(crown) + bays.cheeks('rs_baydark', 'rs_cheek') + bays.bands() + bays.slats() + trims.beam() + bays.shell() + trims.strips()
    for part in new:
        if part['texture'] == 'rs_tube' and part['positions'][:, 1].max() < -6:  # The tubes behind the beds light the room less.
            part.update(texture='rs_tubesoft', uv=.03 + .44 * np.asarray(part['uv']))
        if part['texture'] in ('rs_tube', 'rs_tubesoft'):  # Glass is drawn from its outside only.
            corners = part['positions'][part['indices']]
            inward = (lightmap.cross(corners) * part['normals'][part['indices']].mean(1)).sum(1) < 0
            part['indices'][inward] = part['indices'][inward][:, ::-1]
    return early + new + late, crown


def corners_of(parts, texture):
    return np.concatenate([part['positions'][part['indices']] for part in parts if part['texture'] == texture])


LAYERS = 'rs_shadow', 'rs_deepshade'


def layer(mesh, room, template, texture='rs_shadow'):
    """A mesh of soft shadows. All its points share one texel of the room's light texture, because black paint shows no light.

    The bake takes a layer without a light texture for a solid sheet. It then stores black light behind the layer, which
    shows when ray tracing is off.
    """
    return mesh | dict(name=f'side-{texture}', template=template, texture=texture, lightmap=f'{room}_cab', uv2=np.zeros((len(mesh['points']), 2)))


def solid_meshes(parts, room=ROOM, templates=(LIT, UNLIT)):
    """One mesh for each part that was carried over. New parts of one material are one mesh. Parts with another `sheet` have a light texture of their own."""
    lit = [part for part in parts if part.get('lightmap')]
    for sheet in sorted({part.get('sheet', '') for part in lit}):
        lightmap.unwrap([part for part in lit if part.get('sheet', '') == sheet])
    meshes, groups = [], {}
    for part in parts:
        light = bool(part.get('lightmap'))
        corner = part['corner'] if light else np.arange(len(part['positions']))
        normals = part['normals'][corner]
        long = np.linalg.norm(normals, axis=1, keepdims=True)
        mesh = dict(points=part['positions'][corner], normals=np.where(long > 1e-6, normals / np.maximum(long, 1e-6), [0, 0, 1]),
                    uv=part['uv'][corner], uv2=part['uv2'] if light else None, faces=part['faces'] if light else part['indices'])
        if 'own' in part or 'new' in part:
            groups.setdefault((part['texture'], light, part.get('sheet', '')), []).append(mesh)
        else:
            meshes.append((part['texture'], light, part.get('sheet', ''), mesh))
    meshes += [(*key, joined(group)) for key, group in groups.items()]
    return [layer(mesh, room, templates[0], texture) | dict(name=f'cab-{n}-{texture}') if texture in LAYERS else
            mesh | dict(name=f'cab-{n}-{texture}', template=templates[0 if light else 1], texture=texture, lightmap=f'{room}_cab{sheet}' if light else None)
            for n, (texture, light, sheet, mesh) in enumerate(meshes)]


def side_walls():
    """The lockers, doors and windows along both sides of the room."""
    # The wall between the round door and the beds is flat, with three doors above and three below.
    bay = (-7.05, -4.50)
    at = [float(x) for x in np.linspace(*bay, 4)]
    out = quarters.upper_wall(Curve([(4.99, 1.70), (4.99, -.19)]), bay, [('door', .50, 1.67, a + .012, b - .012) for a, b in zip(at, at[1:])], at)
    out += quarters.lockers(Curve([(4.99, -.17), (4.99, -1.10)]), bay, 3, .03, 'louvred')
    # The strip of ceiling over it, with two joints.
    top, half = Curve([(3.60, 1.70), (4.99, 1.70)]), (bay[1] - bay[0]) / 2
    seams = [(x - .006, x + .006) for x in (-half / 3, half / 3)]
    out.append(Relief(top, sum(bay) / 2, lines(0, top.length, .1, (.79, .80), (.812, .822)), lines(-half, half, .1, *seams),
                      lambda s, v: -.014 * np.maximum(sum(box(v, a, b, .005) for a, b in seams), box(s, .80, .812, .005)),
                      lambda s, v: np.full(np.broadcast(s, v).shape, quarters.PALE)))
    # The window alcove beside the left bed.
    bay = quarters.SIDES[0]
    middle = sum(bay) / 2
    at = [float(x) for x in np.linspace(*bay, 5)]
    windows = [('window', .57, 1.60, bay[0] + .09, middle - .10), ('window', .57, 1.60, middle + .10, bay[1] - .09)]
    out += quarters.upper_wall(Curve([(x - .85, z) for x, z in quarters.WALL], round_m=.03), bay, windows, at)
    out += quarters.lockers(Curve(quarters.LOCKERS, round_m=.03), bay, 4, .03, 'louvred')
    return out + bays.bays() + fittings.red_strips()


def side_meshes(groups, paints, room=ROOM, template=LIT):
    """One mesh for each paint. All walls share a light texture. Each group has its walls and the way that brings a mesh to its place."""
    walls = [wall for group, _ in groups for wall in group]
    way = {id(wall): move for group, move in groups for wall in group}
    own = [wall for wall in walls if wall.host is None]
    places = dict(zip(map(id, own), layout([wall.size for wall in own], .09)))
    for wall in walls:
        if wall.host is not None:  # A small part shares the place of the door on which it sits.
            places[id(wall)] = lambda s, v, p=places[id(wall.host)], d=wall.low - wall.host.low: p(s + d[0], v + d[1])
    # The first triangle on a texel gives it its light. The uppermost parts come first, or the hidden metal under
    # them would make the texel black.
    walls = [wall for wall in walls if wall.host is not None][::-1] + own
    out = []
    for number, texture in paints.items():
        tile = 1.04 if number == corridor.PERFORATED else 1.0
        meshes = [way[id(wall)](mesh) for wall in walls if (mesh := wall.mesh(number, places[id(wall)], tile_m=tile))]
        if meshes:
            out.append(joined(meshes, name=f'side-{texture}', template=template, texture=texture, lightmap=f'{room}_side'))
    return out


def shadows(soft, crown):
    """The soft shadows that the original paints round its panels, and the one on the ceiling before the bed wall."""
    meshes = [part.mesh(quarters.SHADOW, None) for part in soft] + [bays.ceiling_shade(crown)]
    return layer(joined(meshes), ROOM, LIT)


def original_faces(original):
    """Flat faces of the original that keep their shape and take a new paint. They are read from the player's game."""
    alcove = lambda low, high: low[0] < -4.4 and high[1] < -3.5
    beside_door = lambda low, high: low[0] > 3.87 and low[1] > 1.40 and high[1] < 1.50
    out = []
    for number, texture, test in (
            (57, 'rs_alloy', lambda low, high: alcove(low, high) and low[2] < 1.5),
            (51, 'rs_alloy', alcove), (31, 'rs_alloy', alcove), (23, 'rs_alloy', alcove),
            (58, 'rs_alloy', lambda low, high: alcove(low, high) and high[2] < -1.0),
            (49, 'rs_alloy', lambda low, high: high[0] < -4.4),
            (58, 'rs_alloy', lambda low, high: low[0] > 4.95 and low[1] > -4.51 and high[1] < 1.47),
            (53, 'rs_frame', lambda low, high: low[0] > 3.5 and low[1] > -4.51 and high[1] < 1.47),
            (31, 'rs_iron', lambda low, high: low[0] > 3.85 and low[1] > -4.51 and high[1] < 1.6),
            (57, 'rs_alloy', beside_door), (19, 'rs_alloy', beside_door)):
        mesh = quarters.kept(original[number], f'kept-{number}-{len(out)}', test, single=True)
        corners = mesh['points'][mesh['faces']]
        if corners[:, :, 0].max() < 0 or corners[:, :, 1].min() > 1.4:  # New walls stand at the ends of the alcove and beside the door.
            mesh['faces'] = mesh['faces'][np.ptp(corners[:, :, 1], axis=1) >= .05]
        if not len(mesh['faces']):
            continue
        if test is beside_door:  # In front of the cut edge of the arch.
            mesh['points'] = mesh['points'] - np.array([0, .012, 0], 'f4')
        if texture == 'rs_alloy' and mesh['points'][:, 0].max() < 0:
            texture = 'rs_archpale'
        out.append(mesh | dict(texture=texture, uv=flat_uv(mesh['points'], mesh['normals'])))
    return out


def write_models(export, mod):
    """The door has new faces. The footlocker, the chair and the lamps of the door were carried over."""
    leaves = door.leaves()
    for model, nodes in (carried.models() | {'dor_lhr02': broken.nodes()}).items():
        if model == 'dor_lhr01':
            nodes = {node: door.surfaces(node)[0] + nodes.get(node, []) for node in sorted(leaves)} | {
                node: parts for node, parts in nodes.items() if node not in leaves}
        _, original = room_file.read(export / f'{model}.glb')
        number = {mesh['node'].lower(): mesh['kjk_index'] for mesh in original}
        meshes = []
        for node, parts in nodes.items():
            for n, part in enumerate(parts):
                meshes.append(dict(name=f'{node}-{n}', template=number[node], texture=part['texture'], points=part['positions'],
                                   normals=part['normals'], uv=part['uv'], faces=part['indices'], extras=dict(kjk_baked=True)))       # Classic lighting shows the original.
        room_file.write(mod / 'models' / f'{model}.glb', [number[node] for node in nodes] + [number[node] for node in ('object05',) if model == 'dor_lhr02'], meshes)     # The new leaf has its own screen.


def write_paints(folder):
    folder.mkdir(parents=True)
    carried.paints(folder)
    trims.paints(folder)
    furnishings.paints(folder)
    for side in ('left', 'right'):
        furnishings.fold_paint(folder, f'rs_wool{side}', carried.HERE / f'bed-{side}.npz')
    bedwall.paints(folder)
    deskwall.paints(folder)
    door.paints(folder)
    corridor.paints(folder)
    crossing.paints(folder)
    station.paints(folder)
    bend.paints(folder)
    junction.paints(folder)
    broken.paints(folder)
    north.paints(folder)
    hall.paints(folder)
    bridge.paints(folder)
    east.paints(folder)
    laststand.paints(folder)
    south.paints(folder)
    starboard.paints(folder)
    power.paints(folder)
    gallery.paints(folder)
    redpaint.paints(folder)
    redpaint.dark(folder)
    stars.paints(folder)


def finish(mod):
    """Moves the paints that a room or a model uses into `textures`, where kjk compresses them."""
    used = {name for path in [*(mod / 'rooms').glob('*.glb'), *(mod / 'models').glob('*.glb')] for name in room_file.textures(path)}
    shutil.rmtree(mod / 'textures', ignore_errors=True)
    print(paint.pictures(mod / 'override', mod / 'textures', used), 'files of paints')
    shutil.rmtree(mod / 'override')


def passage(export, mod, room, templates, kept, parts, groups, swap, stained=None, coarse={}, light=None, **slim):
    """A room with curved walls. `swap` names the paints that this room has instead of others. `parts` lie in the room, and each group has its walls and the way to their place. `stained` is the original mesh whose settings the moved scorch marks take. `coarse` has the paints whose meshes may be simplified more, each with its limit in metres. Returns the place of the room in the area."""
    facts, original = room_file.read(export / f'{room}.glb')
    parts = [part | dict(texture=swap.get(part['texture'], part['texture'])) for part in parts] + stoppers.plates(room)
    meshes = [mesh | dict(template=stained) if mesh['texture'].startswith('lhr_blst') else mesh for mesh in solid_meshes(parts, light or room, templates)]
    soft = [way(wall.mesh(quarters.SHADOW, None)) for walls, way in groups for wall in walls if wall.uvs is not None]
    if soft:
        meshes.append(layer(joined(soft), room, templates[0]))
    paints = PAINTS | {quarters.HULL: corridor.PLAIN, corridor.PERFORATED: 'rs_perforated', corridor.MAROON: 'rs_maroon', bend.PIPE: 'rs_pipe', bend.PALEPIPE: 'rs_palepipe', corridor.THICKPIPE: 'rs_thickpipe', hall.UMBER: 'rs_hatchband', hall.SHUT: 'rs_shutter'}
    paints = {kind: swap.get(name, name) for kind, name in paints.items()}
    if groups:
        meshes += side_meshes([([wall for wall in walls if wall.uvs is None], way) for walls, way in groups], paints, room, templates[0])
    meshes = [lightmap.slim(mesh, **slim | ({'limit': coarse[mesh['texture']]} if mesh['texture'] in coarse else {})) for mesh in meshes]
    hide = [mesh['kjk_index'] for mesh in original if mesh['kjk_index'] not in kept]
    room_file.write(mod / 'rooms' / f'{room}.glb', hide, meshes, small=True)
    print(sum(len(mesh['faces']) for mesh in meshes), 'triangles in the', len(meshes), 'meshes of', room)
    return facts['room_offset']


def corridor_room(export, mod):
    boxes, stand = corridor.housings(room_file.read(export / f'{corridor.ROOM}.glb')[1], [(side, a, b) for side in (-1, 1) for a, b in corridor.RIBS], (lambda p: p, lambda p: p))
    flat = [part | dict(new=True) for part in corridor.ceiling() + corridor.cheeks() + corridor.hatch() + corridor.shades()]
    groups = [(corridor.walls() + corridor.ribs() + corridor.pipes(), corridor.turned)]
    groups += [(shapes, lambda mesh, turn=turn, shift=shift: corridor.moved(mesh, turn, shift)) for shapes, turn, shift in corridor.loose()]
    return passage(export, mod, corridor.ROOM, (CORRIDOR_LIT, CORRIDOR_UNLIT), CORRIDOR_KEPT, corridor.on_ribs(carried.corridor(), stand) + boxes + flat, groups, corridor.SWAP)


def passage_deck(original, numbers=CROSSING_DECK):
    """The deck keeps the flat faces of the original and takes the paint of the first corridor's deck, which has the same signs twice across."""
    out = []
    for number in numbers:
        mesh = original[number]
        out.append(dict(texture='h2_passdeck', lightmap=True, positions=np.asarray(mesh['points'], float), normals=np.asarray(mesh['normals'], float),
                        uv=np.asarray(mesh['uv'], float) / 2, indices=np.asarray(mesh['faces']).reshape(-1, 3)))
    return out


def crossing_room(export, mod):
    original = room_file.read(export / f'{crossing.ROOM}.glb')[1]
    flat = [part | dict(new=True) for part in crossing.flat(original) + passage_deck(original) + crossing.shades()]
    return passage(export, mod, crossing.ROOM, (CROSSING_LIT, CROSSING_UNLIT), CROSSING_KEPT, [part for part in carried.corridor('crossing') if part['texture'] != grate.PLATE] + flat, crossing.groups(), crossing.SWAP,
                   limit=.001, edges=False)  # Otherwise the file is too large for a mod package.


def station_room(export, mod):
    return passage(export, mod, station.ROOM, (STATION_LIT, STATION_UNLIT), STATION_KEPT, station.plain_strips(station.parts()), station.groups(), {corridor.PLAIN: 'rs_worn', 'h2_guide': 'h2_cove'})


def bend_room(export, mod):
    original = room_file.read(export / f'{bend.ROOM}.glb')[1]
    flat = [part | dict(new=True) for part in bend.flat(original) + passage_deck(original, BEND_DECK) + bend.stains([original[n] for n in BEND_STAINS])]
    return passage(export, mod, bend.ROOM, (BEND_LIT, BEND_UNLIT), BEND_KEPT, flat, bend.groups(), bend.SWAP, BEND_STAINS[0], limit=.001, edges=False)


def junction_room(export, mod):
    original = room_file.read(export / f'{junction.ROOM}.glb')[1]
    flat = [part | dict(new=True) for part in junction.flat(original) + passage_deck(original, JUNCTION_DECK) + junction.stains(original[JUNCTION_STAINS])]
    return passage(export, mod, junction.ROOM, (JUNCTION_LIT, JUNCTION_UNLIT), JUNCTION_KEPT, flat, junction.groups(), junction.SWAP, JUNCTION_KEPT[1], limit=.001, edges=False)


def north_room(export, mod):
    original = room_file.read(export / f'{north.ROOM}.glb')[1]
    flat = [part | dict(new=True) for part in north.flat(original) + passage_deck(original, NORTH_DECK)]
    return passage(export, mod, north.ROOM, (NORTH_LIT, NORTH_UNLIT), NORTH_KEPT, flat, north.groups(), north.SWAP, limit=.001, edges=False)


def west_room(export, mod):
    original = room_file.read(export / f'{west.ROOM}.glb')[1]
    flat = [part | dict(new=True) for part in west.flat(original) + passage_deck(original, WEST_DECK)]
    return passage(export, mod, west.ROOM, (WEST_LIT, WEST_UNLIT), WEST_KEPT, flat, west.groups(), west.SWAP, limit=.001, edges=False)


def hall_room(export, mod):
    original = room_file.read(export / f'{hall.ROOM}.glb')[1]
    flat = [part | dict(new=True) for part in hall.flat(original) + passage_deck(original, HALL_DECK) + junction.stains(original[HALL_STAINS])]
    return passage(export, mod, hall.ROOM, (HALL_LIT, HALL_UNLIT), HALL_KEPT, flat, hall.groups(), hall.SWAP, HALL_STAINS, limit=.001, edges=False)


def bridge_room(export, mod):
    original = room_file.read(export / f'{bridge.ROOM}.glb')[1]
    return passage(export, mod, bridge.ROOM, (BRIDGE_LIT, BRIDGE_UNLIT), BRIDGE_KEPT, bridge.sheets(bridge.poles(original, bridge.pieces(original) + bridge.fillers() + bridge.grilles(original) + bridge.faces(original, BRIDGE_CUT + BRIDGE_KEPT))), [], {})


def east_room(export, mod):
    original = room_file.read(export / f'{east.ROOM}.glb')[1]
    flat = [part | dict(new=True) for part in east.flat(original) + passage_deck(original, EAST_DECK)]
    return passage(export, mod, east.ROOM, (EAST_LIT, EAST_UNLIT), EAST_KEPT, flat, east.groups(), east.SWAP, limit=.001, edges=False)


def stand_room(export, mod):
    original = room_file.read(export / f'{laststand.ROOM}.glb')[1]
    return passage(export, mod, laststand.ROOM, (STAND_LIT, STAND_UNLIT), STAND_KEPT, bridge.poles(original, station.plain_strips(laststand.parts(original))), laststand.groups(), {corridor.PLAIN: 'rs_worn', 'h2_guide': 'h2_cove', bridge.POLE: bridge.HALLPOLE})


def south_room(export, mod):
    original = room_file.read(export / f'{south.ROOM}.glb')[1]
    flat = [part | dict(new=True) for part in south.flat(original) + passage_deck(original, SOUTH_DECK)]
    return passage(export, mod, south.ROOM, (SOUTH_LIT, SOUTH_UNLIT), SOUTH_KEPT, flat, south.groups(), south.SWAP, limit=.001, edges=False)


def starboard_room(export, mod):
    original = room_file.read(export / f'{starboard.ROOM}.glb')[1]
    flat = [part | dict(new=True) for part in starboard.flat(original) + passage_deck(original, STARBOARD_DECK) + junction.stains(original[STARBOARD_STAINS])]
    return passage(export, mod, starboard.ROOM, (STARBOARD_LIT, STARBOARD_UNLIT), STARBOARD_KEPT, flat, starboard.groups(), starboard.SWAP, STARBOARD_STAINS, limit=.0012, edges=False,
                   coarse={'rs_shadow': .006, 'rs_iron': .003, 'h2_iron': .003, 'h2_alloy': .003, 'rs_louvre': .003, 'rs_gratepale': .003, bridge.DARKRED: .003, 'rs_starpipe': .002, 'rs_starpipe2': .002})     # The game loads at most two million triangles from one file.


def cargo_room(export, mod):
    return passage(export, mod, cargo.ROOM, (CARGO_LIT, CARGO_UNLIT), CARGO_KEPT, bridge.poles(room_file.read(export / f'{cargo.ROOM}.glb')[1], station.plain_strips(cargo.parts())), cargo.groups(), HALL_SWAP)


def power_room(export, mod):
    return passage(export, mod, power.ROOM, (POWER_LIT, POWER_UNLIT), POWER_KEPT, bridge.poles(room_file.read(export / f'{power.ROOM}.glb')[1], power.parts()), power.groups(), HALL_SWAP | {'rs_maroon': station.RED})


def gallery_room(export, mod):
    original = room_file.read(export / f'{gallery.ROOM}.glb')[1]
    flat = gallery.parts() + [gallery.aisle(part) for part in passage_deck(original, GALLERY_DECK)]
    return passage(export, mod, gallery.ROOM, (GALLERY_LIT, GALLERY_UNLIT), GALLERY_KEPT, flat, gallery.groups(), HALL_SWAP | {'h2_passdeck': 'rs_galdeck', 'rs_maroon': station.RED, 'rs_palepipe': 'rs_galpipe', 'rs_shutter': 'rs_galshutter', 'rs_frame': 'rs_galframe'})


def frame_room(export, mod):
    original = room_file.read(export / f'{doorframe.ROOM}.glb')[1]
    return passage(export, mod, doorframe.ROOM, (0, 0), (), doorframe.parts(original), [], {}, light=f'{doorframe.ROOM}_lm')      # The bake takes the name of the room from the part before `_lm`. The original frame has no light texture that could tell it.


STARBOARD_SECTION = ((starboard, starboard_room), (cargo, cargo_room), (power, power_room), (gallery, gallery_room), (doorframe, frame_room))      # The rooms of the second area, `end_m01ab`.


def section_lights(mod, places):
    """The light file of the second area."""
    (mod / 'lights').mkdir(exist_ok=True)
    text = lamps.rooms([(module.ROOM, module.LEVEL, place, module.lights(place), module.DARKENED) for module, place in places])
    # The bake usually weighs each place by the light of the original's texture there. The new textures have none, so every place counts the same.
    bake = '\n[bake]\nshare = 0.95\nof = "original"\nleast = 0.2\nmost = 2.5\n'
    (mod / 'lights/end_m01ab.toml').write_text('# Written by tools/remaster/endar_spire/lamps.py.\n' + bake + text)


def build(export, mod):
    facts, original = room_file.read(export / f'{ROOM}.glb')
    for name in ('rooms', 'models', 'override', 'textures', 'lights'):  # Nothing of an older build stays.
        shutil.rmtree(mod / name, ignore_errors=True)
    parts, crown = solid_parts()
    walls = side_walls()
    meshes = solid_meshes(parts + stoppers.plates(ROOM))
    meshes.append(shadows([wall for wall in walls if wall.uvs is not None], crown))
    meshes += original_faces(original)
    meshes += side_meshes([([wall for wall in walls if wall.uvs is None], lambda mesh: mesh)], PAINTS)
    meshes = [lightmap.slim(mesh) for mesh in meshes]
    room_file.write(mod / 'rooms' / f'{ROOM}.glb', HIDE, meshes, small=True)
    write_models(export, mod)
    write_paints(mod / 'override')
    places = [(module, one(export, mod)) for module, one in ((corridor, corridor_room), (crossing, crossing_room), (station, station_room), (bend, bend_room), (junction, junction_room), (north, north_room), (west, west_room), (hall, hall_room), (bridge, bridge_room), (east, east_room), (laststand, stand_room), (south, south_room))]
    lamps.light_file(mod / 'lights/end_m01aa.toml', facts['room_offset'],
                     [(module.ROOM, module.LEVEL, place, module.lights(place), module.DARKENED) for module, place in places])
    section_lights(mod, [(module, one(export, mod)) for module, one in STARBOARD_SECTION])
    sky = room_file.read(export / f'{stars.ROOM}.glb')[1]
    room_file.write(mod / 'rooms' / f'{stars.ROOM}.glb', [sky[stars.SPHERE]['kjk_index']], [stars.mesh(sky) | dict(extras=dict(kjk_baked=True))], small=True)
    (mod / 'lighting').mkdir(exist_ok=True)
    shutil.copyfile(HERE / 'kinds.toml', mod / 'lighting/kinds.toml')
    shutil.copytree(HERE / 'mod', mod, dirs_exist_ok=True)  # The description of the mod, its page and its list of changes.
    finish(mod)
    print(sum(len(mesh['faces']) for mesh in meshes), 'triangles in', len(meshes), 'meshes')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build(Path(sys.argv[1]), Path(sys.argv[2]))
