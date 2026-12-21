"""Editable Blender floor and transverse frames in Endar Spire room coordinates."""
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_headwall import Section, SWATCHES
from blender_lining import Bay
from hull import AFT, AFT_JAMB, ARCH_BAYS, CX, FORE, locker_banks, locker_section
from cabin_layout import DECK_X, DECK_Y, DECK_Z, INLAY_X, INLAY_Z, PORT_INLAYS, WALK_Z


def centre_deck(base):
    """The pressings repeat across the aisle, with a plain band behind the seats."""
    left, right = DECK_X
    x, width = (left+right)/2, right-left
    start, rail, aft, stop = DECK_Y
    base.box('Cross band','border',x,(rail+aft)/2,DECK_Z-.023,
             width,aft-rail,.046,.002)
    # object69 changes its UV origin and scale behind the cross band.
    # Map a two-by-two repeat so adjacent pressings have different wear.
    for name,lo,hi,u0,v0,du,dv in (
            ('Aisle',start,rail,-.543,2.858,3.125,4.808),
            ('Watch stations',aft,stop,-1.394,-.908,3.788,1.198)):
        length = hi-lo
        sheet = base.box(name,'deckpress',x,(lo+hi)/2,DECK_Z-.023,width,length,.046,.002)
        for loop in sheet.data.loops:
            a,b,_ = sheet.data.vertices[loop.vertex_index].co
            sheet.data.uv_layers.active.data[loop.index].uv = (
                (u0+du*(.5+a/width))*.5, (dv*(.5+b/length)-v0)*.5)


def inset(strip, lo, hi):
    """A pale clipped panel seated in the window walk, 9 mm above the strip."""
    x0,x1 = INLAY_X
    a,b = .062, .084 if hi < -3 else .093
    outline = [(x0,lo+b),(x0+a,lo),(x1-a,lo),(x1,lo+b),
               (x1,hi-b),(x1-a,hi),(x0+a,hi),(x0,hi-b)]
    points = [(x,y,z) for z in (WALK_Z-.005, INLAY_Z) for x,y in outline]
    faces = [tuple(range(8)),tuple(range(8,16))]
    faces.extend((i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8))
    strip.solid('Inset tread','inlay',points,faces,.003)


def shoulder(base, port, starboard):
    """A continuous mitred slope between the aisle and the raised walk."""
    left,right = DECK_X
    start,_,_,stop = DECK_Y
    lip = WALK_Z-DECK_Z
    rings = []
    for a,b,y0,y1,z in ((left,right,start,stop,DECK_Z),
                        (port,starboard,start-lip,stop+lip,WALK_Z)):
        rings.extend([(a,y0,z),(b,y0,z),(b,y1,z),(a,y1,z)])
    points = rings + [(x,y,-1.36) for x,y,_ in rings]
    faces = []
    for a,b in ((0,4),(4,12),(12,8),(8,0)):
        for i in range(4):
            j = (i+1)%4
            faces.append((a+i,a+j,b+j,b+i))
    base.solid('Deck shoulder','border',points,faces,.0015)


def grille(parent, x, y, width, length, top, *, perforated=False):
    """A removable tread with light passing between the blades to a lower mesh."""
    part = Section(parent,'Drain cassette',(x,y,top))
    if perforated:
        # Both the locker ledge and the hatch take a removable sheet.
        tread = part.box('Perforated tread','grate',0,0,-.015,width-.069,length-.091,.03,.004)
        # Twelve rows of punch holes per metre on the removable sheets.
        for loop in tread.data.uv_layers.active.data:
            loop.uv *= .75
    else:
        part.box('Perforated backing','grate',0,0,-.03,width-.025,length-.024,.015,.004)
    for sign in (-1,1):
        part.box('Stringer','rim',sign*(width-.034)/2,0,-.021,.034,length,.04,.004)
        part.box('Crosshead','alloy',0,sign*(length-.045)/2,-.023,width-.063,.045,.046,.004)
    if perforated:
        return
    for i in range(5):
        part.box('Support web','iron',(i-2)*(width-.1)/5,0,-.018,.021,length-.074,.033,.004)
    n = round((length-.088)/.053)
    for i in range(n):
        v = (i-(n-1)/2)*(length-.088)/n
        part.box('Tread bar','alloy',0,v,-.011,width-.059,.028,.022,.003)


def deck(parent):
    base = Section(parent,'Subfloor')
    mid, span = (FORE+AFT)/2, AFT-FORE
    left,right = DECK_X
    start,_,_,stop = DECK_Y
    x = (left+right)/2
    base.box('Sump','seal',CX,mid,-1.45,11.55,span+.24,.092,.01)
    base.box('Underlay','seal',x,mid,-1.365,6.32,span,.067,.006)
    centre_deck(base)
    port,starboard = -3.378,2.908
    shoulder(base,port,starboard)
    for side,inside,outside in ((-1,port,-4.439),(1,starboard,3.879)):
        strip = Section(parent,'Port walkway' if side<0 else 'Starboard walkway')
        end = (start if side<0 else stop) + side*(WALK_Z-DECK_Z)
        boundary = FORE if side<0 else AFT
        strip.box('End landing','border',(port+starboard)/2,(boundary+end)/2,WALK_Z-.035,
                  starboard-port,abs(boundary-end),.07,.002)
        strip.box('Walkway','border',(outside+inside)/2,mid,WALK_Z-.058,
                  abs(outside-inside),span,.116,.002)
        if side < 0:
            for lo,hi in PORT_INLAYS:
                inset(strip,lo,hi)
        runs = [(FORE,AFT)] if side < 0 else [(FORE,-4.50),(1.456,AFT)]
        for lo,hi in runs:
            y = (lo+hi)*.5
            x0 = outside+side*.58
            strip.box('Locker plinth','arch',x0,y,-1.26,1.167,hi-lo,.213,.009)
            strip.box('Lower rail','arch',outside+side*.025,y,-1.133,.05,hi-lo,.056,.005)
            # Fit removable grates between the rib sockets and the rear returns.
            spans = []
            cursor = lo
            for left,rib,right in ARCH_BAYS:
                if lo < rib < hi:
                    a,b = left+.026, min(right-.026,AFT_JAMB)
                    if a-cursor > .1:
                        spans.append((cursor,a))
                    cursor = b
                    strip.box('Foot landing','alloy',outside+side*.425,(a+b)/2,
                              -1.132,.799,b-a,.063,.009)
            if hi-cursor > .1:
                spans.append((cursor,hi))
            for a,b in spans:
                well = next(((lo,hi) for lo,hi in locker_banks(side)
                             if lo < (a+b)/2 < hi), None)
                width, depth = .403, .848
                if well:
                    a,b = max(a,well[0]+.027),min(b,well[1]-.027)
                    _, profile = locker_section(side, b < 0)
                    depth = abs(profile[-1]-outside)+.063
                    width = depth-.176
                center = outside + side * (.052 + width/2)
                rear = .052 + width
                strip.box('Toe board','iron',outside+side*(rear+depth)/2,(a+b)/2,
                          -1.135,depth-rear,b-a,.058,.006)
                count = max(1, round((b-a)/1.7))
                step = (b-a)/count
                for j in range(count):
                    grille(parent,center,a+(j+.5)*step,width,step-.018,-1.105,
                           perforated=well is not None and b > 0)
    base.box('Threshold bed','seal',4.435,-1.522,-1.35,1.113,5.952,.067,.008)
    grille(parent,4.435,-1.522,1.113,5.95,WALK_Z,perforated=True)


class Frame(Bay):
    def __init__(self, parent, name, side, lo, hi):
        super().__init__(parent, name, side)
        self.lo, self.hi = lo, hi

    def surface(self, s, y, d):
        # K1 separates the waist of the red casting and the lamp by
        # 255 mm along X. Thicken the cheeks, leaving the lamp bed on
        # the pressure skin and blending back into the crown and shoe.
        # Roll the broad outer edges back towards the gasket. Carry the
        # waist stripe down the same slope and keep the mounting bed fixed.
        run = np.minimum(y-self.lo, self.hi-y)
        bevel = np.clip(1-run/.14, 0, 1)
        d = d + .034*bevel*np.clip((-d-.09)/.058, 0, 1)
        p = super().surface(s,y,d)
        t = np.clip(np.minimum((s-4.55)/.89,(7.55-s)/.69),0,1)
        depth = np.clip((-d-.026)/.122,0,1)
        p[...,0] -= self.side*.123*t*t*(3-2*t)*depth
        return p


def arch(parent, bay, side, short):
    lo, y, hi = bay
    # Leave room for the window returns and the trim at the rear bulkhead.
    lo, hi = lo+.033, min(hi-.033, AFT_JAMB)
    part = Frame(parent, 'Port frame' if side < 0 else 'Starboard frame', side, lo, hi)
    end = 4.184 if short else 7.667
    plate = part.plate

    def band(name, mat, a, b, width, face, back, edge=.008, offset=0):
        u = y+offset
        return plate(name,mat,a,b,u-width/2,u+width/2,face,back,edge,pitch=.20)

    # The return on either edge belongs to the arch. Keep the painted face
    # broad all the way around the bend and leave a well for the unlit glass.
    # The side lamp is a pocket through the casting. Split the backing
    # as well as the paint so neither can cross the glass at the bend.
    top, bottom = 5.453, 6.85
    def casting(name, mat, a, b, l, r, face, back, edge):
        if short:
            plate(name,mat,a,b,l,r,face,back,edge,pitch=.16)
            return
        for u,v in ((l,y-.17),(y+.17,r)):
            plate(name,mat,a,b,u,v,face,back,edge,pitch=.16)
        for u,v in ((a,top),(bottom,b)):
            plate(name,mat,u,v,y-.17,y+.17,face,back,edge,pitch=.16)

    casting('Hull gasket','seal',0,end,lo-.025,hi+.025,.074,-.076,.008)
    casting('Frame casting','alloy',0,end-.006,lo-.012,hi+.012,.088,.053,.007)
    for a,b in ((lo,y-.244),(y+.244,hi)):
        plate('Enamel cheek','arch',0,end-.017,a,b,.148,.066,.009,pitch=.16)
    casting('Shoulder','arch',4.044,end-.017,y-.244,y+.244,.148,.07,.006)
    band('Light trough','iron',0,4.044,.492,.096,.072,.006)
    for sign in (-1,1):
        band('Rolled bezel','alloy',0,4.046,.022,.141,.084,.004,sign*.234)
        band('Lens gasket','seal',0,4.044,.009,.119,.092,.002,sign*.220)

    # Four shallow fluted lenses span the crown. The side lamps have power,
    # these lenses only reflect the light in the room. Split at the change
    # of slope and at the centreline, with a slim retainer over each joint.
    for start,stop in ((.022,2.056),(2.104,4.015)):
        band('Frosted backing','diffuser',start,stop,.441,.109,.092,.004)
        for i in range(-2,3):
            band('Prismatic glass','diffuser',start+.003,stop-.003,
                 .084,.111+.006*(1-abs(i)/2),.105,.002,i*.086)
    for start,stop in ((0,.022),(2.056,2.104),(4.015,4.044)):
        band('Lens retainer','pearl',start,stop,.452,.125,.091,.003)
        if start:
            for sign in (-1,1):
                part.stud((start+stop)/2,y+sign*.191,.125,.009)

    if short:
        # Land on the dark sloping header, inboard of the shutter and
        # clear of the guarded alarm and its end caps on the fixed lintel.
        shoe = part.box('Door saddle','iron',4.074,y,1.684,.348,hi-lo,.132,.016)
        shoe.rotation_euler.y = .179
        return

    # object3240 / object3246. The white band turns into the reveals,
    # never across the lamp. Carry the hairline up to the crown trough.
    for a,b in ((lo+.009,y-.17),(y+.17,hi-.009)):
        plate('Waist stripe','pearl',5.82,6.21,a,b,.153,.129,.003,pitch=.12)
    band('Upper stripe','pearl',4.048,top,.068,.153,.131,.003)
    band('Lamp bed','iron',top-.012,bottom+.012,.371,-.028,-.058,.005)
    band('Frosted glass','lens',top+.012,bottom-.012,.329,.016,-.035,.006)
    for sign in (-1,1):
        # A stepped return leads into the fixed glass. Keep the open
        # aperture clear of the casting even where the frame turns.
        band('Return','arch',top,bottom,.028,.148,-.045,.007,sign*.18)
        band('Lens seat','alloy',top+.012,bottom-.012,.016,.057,.018,.003,sign*.164)
        band('Paint return','pearl',5.82,6.21,.021,.152,-.012,.003,sign*.175)
        band('Rolled lip','rim',top+.014,bottom-.014,.012,.026,.002,.002,sign*.158)
        band('Lower stripe','pearl',bottom,7.598,.136,.153,.129,.003,sign*.102)
    for s in (top,bottom):
        band('End casting','arch',s-.012,s+.012,.344,.147,-.044,.004)
        band('Lamp stop','rim',s-.016,s+.016,.324,.03,.003,.003)
    part.box('Socket','iron',CX+side*4.665,(lo+hi)/2,-1.087,.346,hi-lo,.065,.011)
    plate('Shoe','arch',7.592,7.660,lo+.005,hi-.005,.164,.032,.007,pitch=.12)


def arches(parent):
    for i, bay in enumerate(ARCH_BAYS):
        for side in (-1,1):
            arch(parent,bay,side,i == 0 and side == 1)


def build(path):
    if path.exists() or path.suffix != '.blend':
        raise ValueError('Supply a new .blend path to protect existing edits')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Crew quarters'
    scene.unit_settings.system = 'METRIC'
    for mat, color in dict(SWATCHES, diffuser='b1b4bf', deckpress='5c6875', inlay='c3cfda').items():
        surface = bpy.data.materials.new('rs_'+mat)
        surface.diffuse_color = (*[(v/255)**2.2 for v in bytes.fromhex(color)],1.)
    for name,generate in [('Deck',deck),('Arches',arches)]:
        group = bpy.data.collections.new(name)
        scene.collection.children.link(group)
        generate(group)
    bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.shading.color_type = 'MATERIAL'
            view.shading.show_cavity = True
            view.region_3d.view_distance = 14
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


if __name__ == '__main__':
    build(Path(sys.argv[sys.argv.index('--')+1]).resolve())
