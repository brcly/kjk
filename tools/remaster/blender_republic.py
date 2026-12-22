"""Shared Republic fittings. Build an editable Blender library with local pivots."""
from math import cos, sin, tau
from pathlib import Path
import sys
import tomllib

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section


def pressed_cover(s, skin, x, front, z, w, h):
    """Fold a 16 mm recess into a service door, within the existing envelope."""
    from blender_passage import outline
    folds = [(0, .044, .050), (0, .044, .006), (.006, .038, 0),
             (.038, .034, 0), (.046, .029, .006), (.052, .023, .016)]
    points = [(u, front-depth, v) for inset, radius, depth in folds
              for u, v in outline(w-2*inset, h-2*inset, radius, x, z)]
    n = len(points)//len(folds)
    faces = [tuple(range(n)), tuple(range(len(points)-n, len(points)))]
    for k in range(0, len(points)-n, n):
        for i in range(n):
            a, b = k+i, k+(i+1)%n
            faces.append((a, b, b+n, a+n))
    s.solid('Rolled cover', skin, points, faces, 0)


def service_port(parent, center=(0, 0, 0), yaw=0):
    """A socket and test lamps on the fixed post, outside the door sweep."""
    post = Section(parent, 'Droid service port', center)
    post.frame @= Matrix.Rotation(yaw, 4, 'Z')
    box = post.box
    box('Mounting shoe','iron',0,.073,0,.342,.177,.876,.038)
    box('Cast cover','hull',0,.163,0,.322,.137,.838,.032)
    box('Recess','seal',0,.233,.063,.279,.037,.582,.015)
    # A keyed radial connector. The collar protects the contacts and casts
    # a shadow into the bore, even when viewed close to the deck.
    def circle(r):
        return [(r*cos(i*tau/32), .066+r*sin(i*tau/32)) for i in range(32)]
    for mat,outer,inner,back,front in [
            ('alloy',.132,.096,.246,.274), ('rim',.114,.095,.271,.29),
            ('iron',.096,.065,.248,.276), ('rim',.07,.061,.256,.268)]:
        post.rim('Contact ring',mat,circle(outer),circle(inner),back,front,.003)
    for i in range(8):
        a = tau*i/8
        key = box('Insulating key','seal',.082*cos(a),.277,.066+.082*sin(a),
                  .022,.009,.01,.002)
        key.rotation_euler.rotate_axis('Y',-a)
    post.knob('Drive spindle','alloy',0,.25,.066,.032,.017,12)
    box('Key slot','seal',0,.267,.066,.011,.005,.043,.001)
    for i in range(5):
        box('Vent','iron',0,.254,-.105-i*.022,.215,.021,.011,.002)
    for i in range(3):
        box('Status cell',('lamp','lamp','alloy')[i],.072*(i-1),.259,.281,
            .058,.029,.071,.006)
    box('Service band','ruby',0,.233,-.314,.29,.013,.095,.006)
    for i,w in enumerate((.052,.016)):
        box('Band index','hull',-.075+i*.043,.241,-.314,w,.007,.077,.001)
    for side in (-1,1):
        post.bolt(side*.12,.231,.381)
        post.bolt(side*.12,.231,-.383)


def diffuser(parent, center=(0, 0, 0), size=1):
    """A circular ventilation cassette beneath the central keel."""
    part = Section(parent, 'Air return', center)
    def lathe(name, mat, profile):
        n = 64
        points = [(r*size*cos(i*tau/n), r*size*sin(i*tau/n), -z)
                  for r, z in profile for i in range(n)]
        faces = []
        for j in range(len(profile)):
            a, b = n*j, n*((j+1)%len(profile))
            for i in range(n):
                k = (i+1)%n
                faces.append((a+i, a+k, b+k, b+i))
        part.solid(name, mat, points, faces, .003)

    lathe('Collector bell', 'alloy', [(.008,.007),(.63,.007),(.63,.066),(.565,.118),
                                      (.535,.118),(.505,.069),(.008,.069)])
    lathe('Inner baffle', 'seal', [(.021,.061),(.52,.061),(.52,.078),(.021,.078)])
    lathe('Brushed lip', 'rim', [(.554,.111),(.591,.09),(.592,.109),(.557,.129)])
    for i in range(5):
        r = .178+.067*i
        lathe('Conical louver', 'frame' if i%2 else 'alloy',
              [(r,.073),(r+.019,.073),(r+.059,.131),(r+.041,.131)])
    lathe('Hub', 'pearl', [(.006,.07),(.149,.07),(.151,.135),(.111,.16),(.006,.16)])
    lathe('Hub stripe', 'oxide', [(.069,.155),(.083,.155),(.083,.164),(.069,.164)])
    for i in range(6):
        a = i*tau/6
        x, y = .319*size*cos(a), .319*size*sin(a)
        brace = part.box('Radial stay', 'iron', x, y, -.105, .407*size, .024, .073, .006)
        brace.rotation_euler.z = a
    part.box('Spindle', 'iron', 0, 0, -.159, .065, .065, .025, .011)


def library(path, assemblies, *, style='republic'):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source = Path(__file__).with_name('styles') / (style + '.toml')
    with source.open('rb') as stream:
        for name, (rgb, roughness, metallic, _) in tomllib.load(stream)['materials'].items():
            material = bpy.data.materials.new(name)
            material.diffuse_color = (*[(v/255)**2.2 for v in rgb], 1.)
            material.roughness = roughness
            material.metallic = metallic
    for name, generate in assemblies:
        scene = bpy.data.scenes.new(name)
        scene.unit_settings.system = 'METRIC'
        collection = bpy.data.collections.new(name)
        scene.collection.children.link(collection)
        bpy.context.window.scene = scene
        generate(collection)
        bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


def build(path):
    library(path, [('ServicePort', service_port), ('AirReturn', diffuser)])


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--')+1]).resolve())
