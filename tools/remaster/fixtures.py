"""Bind rigid Blender collections to verified model nodes in their closed rest pose."""

from dataclasses import dataclass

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


class PressureHatch(Fixture):
    def surface(self, part):
        # Map the enamel in the closed model's XZ plane before the engine
        # converts each rigid part into its own animation coordinates.
        slot, p, n, uv, faces = part
        if slot in ('rs_hull', 'rs_pearl', 'rs_ruby'):
            slot = 'rs_wine' if slot == 'rs_ruby' else 'rs_hatch'
            uv = (p[:, [0, 2]] - [0, 1.41] + p[:, 1:2] * [.09, .06]) / [5.7, 3.0] + .5
        return kit.surface((slot, p, n, uv, faces))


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
    prefix='jammed_',
)
LOCKER = Fixture(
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
FAMILIES = {asset.model: asset for asset in (HATCH, JAMMED, LOCKER, CONDUCTOR, CANISTER, DRUM, TERMINAL)}
