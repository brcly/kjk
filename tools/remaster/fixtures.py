"""Bind rigid Blender collections to verified model nodes in their closed rest pose."""

from dataclasses import dataclass, replace

import numpy as np

import kit


@dataclass(frozen=True)
class Fixture:
    model: str
    bounds: tuple
    # Original triangle count and a required finish per exported collection.
    nodes: dict
    prefix: str = ""

    def surface(self, part):
        return kit.surface(part)

    def bind(self, folder, palette, template, anchor):
        parts = {}
        for name, (triangles, required) in self.nodes.items():
            geometry = kit.Kit()
            kit.add_meshes(geometry, folder / (self.prefix + name + '.npz'), (0, 0, 0), self.bounds,
                           {required}, palette)
            surfaces = []
            for part in geometry.collect():
                entry = self.surface(part)
                if glow := palette[entry['texture']][3]:
                    entry['glow'] = [glow] * 3
                surfaces.append(entry)
            parts[name] = dict(triangles=triangles, surfaces=surfaces)
        return dict(template=template, anchors=[anchor], rig=dict(model=self.model, parts=parts))


def check_hatch_travel(parts):
    """Check rest-space Y on the six sliding parts before splitting the paint."""
    # Tongues run inside the leaf skins with 1 mm to spare. Outside the
    # fittings the red shutters need another 6 mm. Allow for export rounding.
    for keys, low, high in ((('mesh01', 'mesh02'), 0, .026),
                            (('object01', 'object04'), .027, .085),
                            (('object02', 'object03'), .091, .122)):
        for key in keys:
            for entry in parts[key]['surfaces']:
                depth = abs(np.asarray(entry['positions'])[:, 1])
                if depth.min() < low-1e-5 or depth.max() > high+1e-5:
                    raise ValueError(f'{key} outside hatch travel clearance')


@dataclass(frozen=True)
class PressureHatch(Fixture):
    enamel: str = 'rs_leaf'

    def bind(self, folder, palette, template, anchor):
        prop = super().bind(folder, palette, template, anchor)
        # The failed variant is fixed, with exposed ribs and a live lens
        # inside the volume normally swept by the two moving shutters.
        if self.model == 'dor_lhr01':
            check_hatch_travel(prop['rig']['parts'])
        return prop

    def pearl_face(self, prop, side):
        """Finish only the selected local Y side of the moving enamel."""
        finishes = ({'rs_opal': 'rs_ivory', 'rs_wine': 'rs_garnet'}
                    if self is BRIDGE_HATCH else {self.enamel: 'rs_pearl'})
        for part in prop['rig']['parts'].values():
            for skin in list(part['surfaces']):
                if skin['texture'] not in finishes:
                    continue
                faces = np.asarray(skin['indices']).reshape(-1, 3)
                depth = side * np.asarray(skin['positions'])[faces, 1]
                selected = (depth > 0).all(axis=1)
                if not selected.any() or selected.all() or (depth[~selected] > 0).any():
                    raise ValueError('Expected separate enamel faces on both sides of the hatch')
                # Both surfaces keep the closed-pose UVs and the same controller.
                pearl = dict(skin, texture=finishes[skin['texture']])
                for surface, group in ((skin, faces[~selected]), (pearl, faces[selected])):
                    keep, indices = np.unique(group.ravel(), return_inverse=True)
                    surface['indices'] = indices.tolist()
                    for key in ('positions', 'normals', 'uv'):
                        surface[key] = [surface[key][i] for i in keep]
                part['surfaces'].append(pearl)

    def surface(self, part):
        # Map the enamel in the closed model's XZ plane before the engine
        # converts each rigid part into its own animation coordinates.
        slot, p, n, uv, faces = part
        if slot in ('rs_hull', 'rs_pearl', 'rs_ruby'):
            slot = 'rs_wine' if slot == 'rs_ruby' else self.enamel
            projected = p[:, [0, 2]] - [0, 1.41]
            # Register both moving faces to the same die. The quarters
            # have separate inward and outward finishes in berth.py.
            if self is CABIN_HATCH or (slot == 'rs_wine' and self is not BRIDGE_HATCH):
                projected += p[:, 1:2] * [.09, .06]
            uv = projected / [5.7, 3.0] + .5
        return kit.surface((slot, p, n, uv, faces))


def hatch_map(prop, slot, material):
    """Bake contact in the two mirrored pressings from the moving mesh."""
    from finishes import finish
    from PIL import Image, ImageDraw, ImageFilter

    # Only the back of each well can see its own lip. Project the actual
    # flat bottoms (47 mm) and the shallower bed of the vent bank (59 mm).
    # Never project a shutter, latch or stationary jamb onto another node.
    layers = {}
    finish(slot, *material[:3], lambda k, v: layers.update({k[len(slot):]: v}))
    dim = layers[''].shape[0]
    mask = Image.new('L', (dim, dim))
    draw = ImageDraw.Draw(mask)
    for node in ('object01', 'object04'):
        for skin in prop['rig']['parts'][node]['surfaces']:
            if skin['texture'] != slot:
                continue
            faces = np.asarray(skin['indices']).reshape(-1, 3)
            depth = abs(np.asarray(skin['positions'])[faces, 1])
            uv = np.asarray(skin['uv']) * [dim, -dim] + [0, dim]
            for level, value in ((.047, 255), (.059, 155)):
                for tri in faces[np.isclose(depth, level).all(axis=1)]:
                    draw.polygon(uv[tri].ravel().tolist(), fill=value)
    if not mask.getbbox():
        raise ValueError(f'Missing pressed hatch fields for {slot}')

    def blur(mm):
        return np.asarray(mask.filter(ImageFilter.GaussianBlur(
            (dim*mm/5700, dim*mm/3000))), dtype=np.float32) / 255

    # Fade from the rolled return into the well, leaving its centre
    # open to the room probe. Duller paint just beneath the rolled lip.
    inset = blur(9)
    contact = np.maximum(0, blur(12) - blur(47)) * inset
    # The broader return catches less of the deck light than the raised
    # rail. Preserve that separation even opposite a bright hatch lamp.
    layers[''] *= (1 - .085*inset - .40*contact)[..., None]
    layers['_rm'][..., 0] += 255*(.058*inset + .19*contact)
    layers['_rm'][..., 2] *= 1 - .16*inset - .65*contact
    return layers


class Footlocker(Fixture):
    case_reflection = (6.8, .089)

    def surface(self, part):
        """Unfold both rigid nodes in the closed pose for case_wear."""
        slot, p, n, _, faces = part
        if slot != 'rs_case':
            return super().surface(part)
        # Choose the bevel projection in the same five-decimal rest pose
        # as the cabin export. Subpixel differences can flip a 45° facet.
        p = p.round(5).astype(np.float64)
        n = n.round(5).astype(np.float64)
        faces = faces.reshape(-1, 3)
        # Split only along projection changes. A shared bevel vertex
        # can use two coordinates without splitting its smooth normal.
        a, b, c = p[faces].transpose(1, 0, 2)
        axis = np.abs(np.cross(b-a, c-a)).argmax(axis=1)
        keys = np.column_stack((faces.ravel(), np.repeat(axis, 3)))
        unique, index = np.unique(keys, axis=0, return_inverse=True)
        source, axis = unique.T
        x, y, z = p[source].T
        u = np.where(axis == 1, np.copysign(.999-z, y), y)
        v = np.where(axis == 0, np.copysign(.70-z, x), x)
        # The back has no lock or stamped feet. Give it a clean island.
        v = np.where((axis == 0) & (x > 0), .98-.60*z, v)
        # Keep the inner tray and lid lining clear of the exterior
        # latch, lift points and fastener marks when the locker opens.
        liner = ((.055 < z) & (z < .083)) | ((.325 < z) & (z < .34))
        inside = (abs(x) < .2635) & (abs(y) < .5585) & liner
        u = np.where(inside, y, u)
        v = np.where(inside, .85+.47*x, v)
        uv = .5 + .5*np.column_stack((u, v))
        return kit.surface((slot, p[source], n[source], uv, index.reshape(-1, 3)))


HATCH = PressureHatch(
    'dor_lhr01',
    ([-2.77, -.122, -.048], [2.77, .122, 2.853]),
    dict(object01=(44, 'rs_ruby'), object02=(12, 'rs_ruby'), object03=(16, 'rs_ruby'),
         object04=(32, 'rs_ruby'), mesh01=(38, 'rs_iron'), mesh02=(42, 'rs_iron')),
)
JAMMED = PressureHatch(
    'dor_lhr02', HATCH.bounds,
    dict(object01=(44, 'rs_ruby'), object02=(12, 'rs_ruby'), object03=(30, 'rs_ruby'),
         object04=(28, 'rs_ruby'), mesh01=(38, 'rs_iron'), mesh02=(42, 'rs_iron')),
    prefix='jammed_', enamel='rs_burn',
)
LOCKER = Footlocker(
    'plc_footlker',
    ([-.321, -.601, -.001], [.301, .601, .404]),
    dict(box18=(52, 'rs_iron'), mesh03=(28, 'rs_iron')),
)
# The two overlapping status lenses (cylinder110/111) have separate animation
# and alpha controllers. Only replace the opaque shell and its two downleads.
CONDUCTOR = Fixture(
    'plc_pwrcond',
    ([-.675, -.18, -.012], [.675, .148, .79]),
    dict(cylinder109=(88, 'rs_hull'), object130=(64, 'rs_hull'),
         object131=(16, 'rs_iron'), object132=(16, 'rs_iron')),
)
CANISTER = Fixture(
    'plc_metalbox',
    ([-.37, -.35, -.012], [.37, .39, .71]),
    dict(cylinder21=(126, 'rs_iron'), cylinder23=(96, 'rs_iron'), mesh04=(24, 'rs_iron'),
         mesh35=(24, 'rs_iron'), object10=(12, 'rs_iron'), object13=(12, 'rs_iron'),
         object11=(22, 'rs_iron')),
)
DRUM = Fixture(
    'plc_plstccrt',
    ([-.335, -.335, -.012], [.355, .355, .84]),
    dict(cylinder42=(334, 'rs_iron'), cylinder43=(28, 'rs_iron'), object18=(16, 'rs_iron'),
         mesh13=(16, 'rs_iron'), object16=(16, 'rs_iron'), object17=(16, 'rs_iron')),
)
TERMINAL = Fixture(
    'plc_comppnl',
    ([-.84, -.14, -.012], [.85, .48, 1.5]),
    dict(computer_panel=(366, 'rs_iron'), screens01=(108, 'rs_hatch')),
)
COT = Fixture(
    'plc_bed1',
    ([-1.447, -.571, -.001], [1.447, .571, .728]),
    dict(object02=(92, 'rs_ceramic'), mesh10=(2, 'rs_opaline')),
    prefix='cot_',
)
BENCH = Fixture(
    'plc_reptab2',
    ([-1.16, -.55, -.001], [1.001, .454, 1.651]),
    dict(box155698=(285, 'rs_verdigris'), object5048=(16, 'rs_task')),
    prefix='bench_',
)
class ApartmentDoor(Fixture):
    def surface(self, part):
        slot, p, n, uv, faces = part
        if slot in ('rs_indigo', 'rs_olive', 'rs_blueblack', 'rs_umber', 'rs_flank'):
            # Register the pressings to each moving leaf. Preserve the same
            # height on both faces and wrap the bevels without a zero-area UV.
            uv = (np.abs(p[:, [0, 2]]) + .04 + p[:, 1:2]*[.07, .05])/2.68
        return kit.surface((slot, p, n, uv, faces))


APARTMENT_DOOR = ApartmentDoor(
    'dor_lts02',
    ([-2.529, -.113, -.005], [2.529, .113, 2.594]),
    dict(huba166=(240, 'rs_indigo'), huba168=(240, 'rs_indigo')),
)
FAMILIES = {asset.model: asset for asset in (
    HATCH, JAMMED, LOCKER, CONDUCTOR, CANISTER, DRUM, TERMINAL, COT, BENCH, APARTMENT_DOOR)}
# Alternate skins share all rig checks and the original model identifier.
FAMILIES['load_drum'] = replace(DRUM, prefix='load_')
CABIN_HATCH = replace(HATCH, enamel='rs_hatch')
BRIDGE_HATCH = replace(HATCH, prefix='bridge_', enamel='rs_opal')
FAMILIES['bridge_hatch'] = BRIDGE_HATCH
