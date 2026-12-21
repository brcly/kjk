"""Build editable paired Endar Spire terminals. Run inside Blender."""
from math import cos, sin, pi
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section, SWATCHES, lamp_bank
from blender_worktop import WIDTH, DEPTH, build_tooling
from cabin_layout import DESK_Z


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
    """Object47 has a 60 mm edge around a continuous curved return."""
    # Two radii share tangents with the long counter and short wall return.
    def outline(inset, end):
        def curve(x, y, r, a, delta):
            return [(x+r*cos(a+delta*i/16), y+r*sin(a+delta*i/16)) for i in range(17)]
        return ([(.425+inset,end)] + curve(1.275,.85,.85-inset,pi,pi/2)
                + [(2.975-inset,inset),(2.975-inset,.85-inset)]
                + curve(1.522,1.097,.247+inset,-pi/2,-pi/2) + [(1.275-inset,end)])

    horizontal(section,'Rolled perimeter','umber',outline(0,1.783),-.046,-.004,.007)
    horizontal(section,'Underside','iron',outline(.081,1.79),-.068,-.045,.006)
    # Hide the cantilever spar in the shallow undertray. Stop it short of
    # the outer chair. The gussets bear against the display's wall channel.
    horizontal(section,'Load rail','seal',outline(.169,1.794),-.098,-.067,.009)
    for x in (.643,1.057):
        section.profile('Knee brace','iron',[(1.18,-.096),(1.789,-.096),
                        (1.789,-.39),(1.62,-.39)],x-.038,x+.038,.01,across=True)

    skin = horizontal(section,'Inlaid counter','top',outline(.060,1.096),-.009,0,.003)
    # Project the Cycles tooling once, in plan, to avoid stretching the
    # grain around the elbow. The wall return has a separate service cover.
    for loop in skin.data.loops:
        a,b,_ = skin.matrix_world @ skin.data.vertices[loop.vertex_index].co
        skin.data.uv_layers.active.data[loop.index].uv = (
            (abs(a)-.425)/WIDTH, .05+(b-.060)*.90/DEPTH)
    box = section.box
    box('Service cover','alloy',.85,1.438,-.005,.73,.675,.011,.003)
    # The face lifts clear of the worktop by only 3 mm. Form a rolled
    # surround with an open centre so the lid and latch sit down inside it.
    for x,y,w,d in ((.85,1.421,.405,.314),(2.063,.443,.412,.296),
                    (2.57,.443,.38,.296)):
        def lip(inset):
            return clipped(x,y,w-2*inset,d-2*inset,.025-inset*.5)
        horizontal(section,'Cover gasket','seal',lip(0),-.002,.0016,.001)
        horizontal(section,'Recessed lid','alloy',lip(.019),.001,.003,.0008)
        section.rim('Lid seat','rim',lip(.002),lip(.015),.001,.008,.002,horizontal=True)
        box('Release slot','seal',x,y-d/2+.042,.003,.102,.022,.003,.001)
        box('Latch lip','iron',x,y-d/2+.049,.005,.092,.01,.004,.001)


def monitor(section, side):
    """One dark, swept housing from the screen to the clipped outer cap."""
    box = section.box
    # Work in room heights for the wall profiles. X is distance from the
    # cabin centre. The screen opening is 649 by 496 mm on object10.
    profile = [(.418,-.542),(1.275,-.542),(1.275,.868),(2.891,.868),
               (2.995,.973),(2.995,1.462),(2.891,1.567),(1.275,1.567),
               (.907,1.514),(.742,1.435),(.566,1.273),(.474,1.114),(.418,.868)]
    section.profile('Bent instrument case','umber',profile,1.727,1.832,.012)
    # A folded return surrounds the removable end of the dark overhead arm.
    # The relief stays within the original clipped outline, clear of the tubes.
    def cap(d):
        return [(1.711+d,.882+d),(2.882-d*.4,.882+d),(2.977-d,.979+d*.4),
                (2.977-d,1.456-d*.4),(2.882-d*.4,1.553-d),(1.711+d,1.553-d)]
    section.profile('Cover seal','seal',cap(0),1.721,1.731,.003)
    section.rim('Case return','umber',cap(.004),cap(.055),1.693,1.725,.008)
    section.profile('Access panel','umber',cap(.062),1.714,1.724,.004)
    for x in (1.741,2.821):
        for z in (.912,1.523):
            section.knob('Counterbore','seal',x,1.690,z,.015,.005,12)
            section.knob('Quarter turn','iron',x,1.688,z,.011,.004,12)
    for i in range(7):
        box('Cooling slit','seal',1.858+i*.065,1.777,.867,.043,.049,.004,.001)

    x = .8465
    box('Glass seat','seal',x,1.712,.516,.674,.04,.522,.014)
    section.rim('Cast surround','umber',clipped(x,.516,.759,.608,.045),
                clipped(x,.516,.652,.498,.016),1.649,1.739,.012)
    section.rim('Retainer','iron',clipped(x,.516,.657,.502,.016),
                clipped(x,.516,.591,.386,.012),1.656,1.702,.005)
    section.rim('Glass seal','seal',clipped(x,.516,.594,.389,.012),
                clipped(x,.516,.578,.374,.01),1.669,1.678,.002)
    box('Amber glass','radar' if side>0 else 'scope',x,1.686,.516,.593,.021,.389,.004,True)
    # One recessed lamp row, with only a few live telltales.
    for i in range(12):
        dx = x+(i-5.5)*.047
        box('Lamp recess','seal',dx,1.655,.737,.039,.009,.032,.004)
        if i in (3,4,8):
            box('Signal','lamp' if i<6 else 'led',dx,1.650,.737,.015,.004,.018,.002)
        box('Select key','seal',dx,1.651,.295,.036,.017,.029,.004)


def station_lamps(wall, upper):
    section = Section(wall.parts, 'Upper lights' if upper else 'Lower lights')
    section.frame = wall.frame @ Matrix.Translation((0, 1.822, -DESK_Z))
    mouth = lamp_bank(section, upper, reflector='bronze')[1:-1]
    # Close the area between the curved outside of the opening and the arch.
    section.profile('Outer cheek', 'hull', mouth+[(4.39,mouth[-1][1]),(4.39,mouth[0][1])],
                    0, .048, .002)


def lining(section):
    """A quiet pale centre between the two housings, continuous to the arch."""
    def sheet(a,b,lo,hi):
        section.box('Liner','hull',(a+b)/2,1.848,(lo+hi)/2,b-a,.052,hi-lo,.003)
    sheet(0,1.7,-.78,1.96)
    sheet(1.7,4.39,-.78,-.202)
    sheet(1.7,4.39,.373,.677)
    sheet(1.7,4.39,1.923,1.96)
    # Short service covers pick up the marks on the original hull. Nothing
    # on the centre strip should suggest an illuminated third terminal.
    for x,z,w,h in ((.233,1.579,.311,.374),
                    (1.493,.55,.25,.391),(2.28,.524,.798,.199),(3.486,.524,1.34,.199)):
        section.box('Panel seam','iron',x,1.821,z,w,.006,h,.002)
        section.box('Flush panel','hull',x,1.818,z,w-.006,.006,h-.006,.002)
        section.box('Catch','alloy',x,1.812,z-h*.29,.084,.008,.015,.002)
    station_lamps(section, True)
    station_lamps(section, False)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Crew stations'
    scene.unit_settings.system = 'METRIC'
    root = bpy.data.collections.new('Stations')
    scene.collection.children.link(root)
    for name, hexcode in {**SWATCHES,'top':'7b8187','umber':'473840','bronze':'967769',
                          'radar':'d08832','scope':'e88928'}.items():
        mat = bpy.data.materials.new('rs_'+name)
        mat.diffuse_color = (*[(v/255)**2.2 for v in bytes.fromhex(hexcode)],1.)
    for side, name in [(-1,'Telemetry'),(1,'Navigation')]:
        wing = bpy.data.collections.new(name)
        root.children.link(wing)
        for label, make in [('Cantilever',deck),('Display',monitor),('Lamp wells',lining)]:
            section = Section(wing,label)
            section.frame = Matrix.Diagonal((side,1,1,1))
            if make == monitor:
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
