"""Build editable paired Endar Spire terminals. Run inside Blender."""
from math import cos, sin, pi, radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section, SWATCHES
from blender_worktop import WIDTH, DEPTH, build_tooling


def clipped(x, z, w, h, cut):
    a, b = w/2, h/2
    return [(x+u,z+v) for u,v in [(-a+cut,-b),(a-cut,-b),(a,-b+cut),(a,b-cut),
                                    (a-cut,b),(-a+cut,b),(-a,b-cut),(-a,-b+cut)]]


def horizontal(section, name, mat, outline, low, high, edge):
    n = len(outline)
    return section.solid(name, mat, [(x,y,z) for z in (low,high) for x,y in outline],
                         [tuple(range(n)), tuple(range(n,2*n))] +
                         [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)], edge)


def deck(section):
    box = section.box
    x = 1.714
    for dx in (.438, 2.957):
        section.profile('Swept pedestal', 'iron',
                        [(.039,-.77),(.773,-.77),(.94,-.079),(.092,-.079),
                         (.092,-.212),(.243,-.36),(.221,-.61),(.039,-.695)],
                        dx-.095, dx+.095, .029, across=True)
        box('Foot', 'seal', dx,.403,-.756,.235,.77,.067,.024)
        box('Ankle band','rim',dx,.47,-.691,.212,.538,.032,.01)
        box('Column fairing','alloy',dx,.55,-.443,.215,.49,.407,.036)
        # Vent the side covers. Keep the opening under the angled knee brace.
        for s in (-1,1):
            box('Intake gasket','seal',dx+s*.107,.548,-.449,.019,.396,.304,.009)
            for i in range(6):
                box('Return louvre','iron',dx+s*.12,.548,-.563+.046*i,
                    .031,.361,.026,.008)
        box('Column joint','seal',dx,.219,-.472,.123,.053,.214,.012)
        for i in range(3):
            box('Cooling fin','alloy',dx,.19,-.533+.061*i,.106,.032,.021,.005)
    box('Core', 'seal', x,.527,-.106,2.734,.99,.114,.041)
    box('Impact rail', 'iron', x,.508,-.067,2.798,1.058,.093,.03)
    box('Folded lip', 'rim', x,.515,-.031,2.762,1.051,.035,.014)
    top = box('Brushed work surface', 'top', x,DEPTH/2,-.012,WIDTH,DEPTH,.024,.008)
    for face in top.data.polygons:
        if face.normal.z > .9:
            for k in face.loop_indices:
                a,b,_ = top.data.vertices[top.data.loops[k].vertex_index].co
                top.data.uv_layers.active.data[k].uv = (.5+a/WIDTH,.5+b/DEPTH)
    box('Rear infill', 'iron', .875,1.265,-.079,1.043,.485,.152,.032)
    box('Rear plate', 'alloy', .875,1.26,-.019,1.017,.457,.036,.012)
    box('Front gasket', 'seal',x,-.021,-.076,2.546,.019,.05,.008)
    box('Guide strip','led',x,-.033,-.076,.605,.009,.018,.004)
    for s in (-1,1):
        box('Buffer', 'oxide', x+s*1.211,-.024,-.077,.17,.056,.099,.015)
        for i in range(3):
            box('Flute','iron',x+s*(.386+.048*i),-.031,-.075,.022,.015,.035,.006)


def fastener(section, x, y, z):
    section.knob('Captive stud','rim',x,y-.006,z,.014,.009,16)
    section.knob('Socket','seal',x,y-.007,z,.006,.003,6)


def monitor(section, side):
    box = section.box
    x = .854
    box('Wall liner','iron',x,1.692,.406,1.079,.307,2.091,.057)
    box('Backplane','hull',x,1.536,.411,.988,.181,1.971,.054)
    section.profile('Instrument cavity','oxide',clipped(x,.483,.963,.886,.116),1.376,1.501,.024)
    box('Lower rack','iron',x,1.315,.103,.933,.17,.161,.025)
    for i in range(13):
        box('Cooling slot','seal',x+(i-6)*.061,1.225,.11,.035,.035,.088,.007)
    section.rim('Ceramic surround','pearl',clipped(x,.5,.946,.697,.096),
                clipped(x,.5,.834,.588,.075),1.266,1.407,.014)
    section.rim('Screen retainer','rim',clipped(x,.5,.84,.593,.075),
                clipped(x,.5,.767,.522,.06),1.248,1.366,.009)
    section.profile('Glazing gasket','seal',clipped(x,.5,.807,.564,.066),1.27,1.396,.016)
    screen = box('Instrument glass','radar' if side>0 else 'scope',x,1.261,.5,
                 .696,.022,.435,.009,True)
    if side > 0:
        for item in screen.data.uv_layers.active.data:
            item.uv.x = 1-item.uv.x
    for s in (-1,1):
        for z in (.295,.705):
            fastener(section,x+s*.44,1.266,z)
        box('Side return','iron',x+s*.42,1.387,.965,.109,.233,.321,.028)
        for i in range(3):
            box('Rib','alloy',x+s*.42,1.266,.908+.058*i,.083,.072,.024,.008)
    box('Telltale tray','iron',x,1.371,.976,.61,.161,.149,.026)
    for i in range(9):
        box('Relay','seal',x+(i-4)*.059,1.284,.973,.044,.034,.083,.006)
        if i in (0,1,6,8):
            box('Link light','led' if i>3 else 'lamp',x+(i-4)*.059,1.264,.97,.024,.009,.038,.003)


def hood(section):
    # The outer shoulder narrows toward the aisle. Tubes sit behind a
    # rolled retaining lip, nested inside the shell at the two cheek plates.
    box = section.box
    outline = [(.261,1.57),(.261,1.045),(.37,.846),(2.594,.846),
               (2.833,1.071),(2.965,1.572)]
    horizontal(section, 'Hood liner','seal',outline,1.123,1.329,.04)
    horizontal(section, 'Upper shell','ruby',[(x,y-.026) for x,y in outline],1.279,1.503,.05)
    horizontal(section, 'Crown','oxide',[(x,y+.03) for x,y in outline],1.469,1.529,.021)
    section.profile('Valance','iron',clipped(1.474,1.238,2.24,.247,.07),.789,.929,.024)
    box('Light trough','rim',1.47,.922,1.113,2.155,.242,.052,.021)
    box('Frosted lamp','read',1.47,.919,1.076,2.066,.193,.035,.012)
    for x in (.45,1.077,1.854,2.49):
        box('Lamp clip','iron',x,.913,1.077,.029,.207,.056,.006)
    for i in range(16):
        x = 1.397+.067*i
        box('Vent','seal',x,.784,1.237,.046,.031,.121,.008)
        box('Fin','alloy',x-.024,.767,1.237,.012,.016,.112,.004)
    box('Bus','oxide',.842,.783,1.236,.719,.059,.178,.022)
    for i in range(5):
        box('Fuse','seal',.617+.11*i,.744,1.236,.086,.052,.109,.012)
        box('Fuse indicator','read' if i<3 else 'alloy',.617+.11*i,.714,1.236,.046,.016,.068,.006)
    for x in (.418,1.278,2.502):
        fastener(section,x,.789,1.237)
    for x in (.382,2.554):
        box('Lock strap','rim',x,.94,1.392,.054,.23,.225,.015)


def controls(section, side):
    box = section.box
    x = .864
    section.profile('Raked keyboard chassis','iron',[(.362,0),(.993,0),(.993,.168),
                    (.931,.185),(.422,.075),(.362,.04)],x-.431,x+.431,.016,across=True)
    panel = Section(section.parts,'Key matrix', (x,.682,.131),12.2)
    panel.frame = section.frame @ panel.frame
    panel.box('Key well','seal',0,0,.001,.781,.439,.028,.014)
    for j in range(4):
        for i in range(8):
            u,v = (i-3.5)*.085,(j-1.5)*.088
            mat = ('ruby' if i==7 and j<2 else 'pearl' if i==0 or j==3 else 'alloy')
            panel.box('Rocker',mat,u,v,.027,.071,.071,.036,.009)
            code = (i*3+j*7+side)%11
            panel.box('Inlay', ('led' if code==2 else 'lamp' if code<2 else 'seal'),
                      u,v+.007,.045,.037,.009,.003,.001)
    for s in (-1,1):
        panel.box('End stop','rim',s*.411,0,.014,.033,.47,.051,.009)
    # One bay holds trim sliders, the other a bank of rotary encoders.
    box('Instrument rail','iron',2.031,.797,.029,1.241,.428,.065,.023)
    box('Faceplate','alloy',2.031,.797,.061,1.188,.391,.023,.011)
    for i in range(6):
        dx=1.578+.181*i
        box('Tile','seal',dx,.789,.075,.161,.33,.019,.009)
        if side > 0:
            box('Track','iron',dx,.803,.086,.047,.256,.018,.006)
            level = .792+.086*cos(i*1.77)
            box('Trim cap','pearl' if i!=2 else 'ruby',dx,level,.109,.103,.052,.054,.009)
            box('Index','seal',dx,level,.137,.058,.009,.004,.001)
            for j in range(6):
                box('Scale','read' if j==0 else 'rim',dx-.054,.703+.037*j,.087,.021,.008,.005,.001)
        else:
            for j in range(2):
                y=.723+.143*j
                for mat,r,low,high in [('rim',.062,.082,.101),('iron',.051,.099,.148),
                                       ('ruby' if i==1 else 'alloy',.046,.147,.16)]:
                    grip = mat == 'iron'
                    count = 48 if grip else 24
                    ring = []
                    for k in range(count):
                        angle = k*2*pi/count
                        radius = r-.004 if grip and k%2 else r
                        ring.append((dx+radius*cos(angle),y+radius*sin(angle)))
                    horizontal(section,'Encoder',mat,ring,low,high,.0007 if grip else .003)
                angle = 1.97*sin(4*i+j+.6)
                pointer = box('Pointer','bone',dx-.022*sin(angle),y+.022*cos(angle),
                              .161,.008,.033,.004,.001)
                pointer.matrix_world = pointer.matrix_world @ Matrix.Rotation(angle,4,'Z')
        box('Channel','lamp' if i in (1,4) else 'led',dx,.645,.088,.062,.012,.006,.002)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Crew stations'
    scene.unit_settings.system = 'METRIC'
    root = bpy.data.collections.new('Stations')
    scene.collection.children.link(root)
    for name, hexcode in {**SWATCHES,'bone':'ebe4cc','top':'a39e94',
                          'radar':'d08832','scope':'e88928'}.items():
        mat = bpy.data.materials.new('rs_'+name)
        mat.diffuse_color = (*[(v/255)**2.2 for v in bytes.fromhex(hexcode)],1.)
    for side, name in [(-1,'Telemetry'),(1,'Navigation')]:
        wing = bpy.data.collections.new(name)
        root.children.link(wing)
        for label,make in [('Plinths and rail',deck),('Display',monitor),
                           ('Task lighting',hood),('Controls',controls)]:
            section = Section(wing,label)
            section.frame = Matrix.Diagonal((side,1,1,1))
            if make in (controls, monitor):
                make(section,side)
            else:
                make(section)
    build_tooling()
    bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.shading.color_type = 'MATERIAL'
            view.shading.show_cavity = True
            view.overlay.show_overlays = False
            view.region_3d.view_distance = 5.7
            view.region_3d.view_location = (0,.75,.43)
            view.region_3d.view_rotation = Vector((2,-9,3)).to_track_quat('Z','Y')
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--')+1]))
