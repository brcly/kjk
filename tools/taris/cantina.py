"""Upper City Cantina fittings. Metres in the existing rooms' coordinates."""
from math import cos, sin, pi, tau, radians
from pathlib import Path
import json
import district as d


def finish(rgb, family=0):
    r, g, b = (v/255 for v in bytes.fromhex(rgb))
    return (-39.-2*family-r, g, b)


# Powder coat, brushed metal, upholstery, luminous glass and polished stone.
ink = finish("181829")
marine = finish("263443")
jade = finish("285056")
claret = finish("652536")
gold = finish("c08043", 1)
bronze = finish("754538", 1)
nickel = finish("747483", 1)
wine = finish("652b32", 2)
oxblood = finish("401d25", 2)
pearl = finish("ffda98", 3)
amber = finish("f48b43", 3)
blue = finish("59bac9", 3)
stone = finish("583844", 4)
slate = finish("233340", 4)


def point(x, y, a, r, z):
    return (x+r*cos(a), y+r*sin(a), z)


def lathe(x, y, profile, n=72, start=0., end=tau, both=False):
    """Sweep a radial section. Each finish belongs to the preceding span."""
    prev = None
    for r, z, material in profile:
        row = [point(x, y, start+(end-start)*i/n, r, z) for i in range(n+1)]
        if prev is not None and material is not None:
            for i in range(n):
                d.quad(prev[i], prev[i+1], row[i+1], row[i], material, both)
        prev = row


def drum(profile, n=128, **kw):
    lathe(110., 110., profile, n, **kw)


def bottle(x, y, z, angle, height, style):
    # Differences in shoulder and neck shape distinguish the four drinks
    # even in silhouette against the backlit signs.
    body, band, shoulder, neck, sides = [
        (jade, finish("45abb5",3), .57, .32, 10),
        (claret, finish("fa6048",3), .48, .48, 12),
        (marine, finish("7c8adf",3), .72, .56, 8),
        (bronze, amber, .50, .28, 12)
    ][style]
    r = (.061,.073,.054,.059)[style] * (1 if height>.3 else .9)
    foot = .68 if style==1 else .91
    shoulder_r = 1.13 if style==1 else 1
    section = [(foot,0,None), (foot,.04,gold), (1,.115,body), (1,.154,band),
               (1,.22,body), (1,shoulder-.09,body), (shoulder_r,shoulder,body),
               (shoulder_r,shoulder+.045,band), (.94,shoulder+.085,gold),
               (neck,shoulder+.16,body), (neck,.90,body), (neck+.11,.92,gold),
               (neck+.11,.973,ink), (neck,1,gold), (0,1,body)]
    start = angle - pi/sides
    lathe(x,y,[(k*r,z+h*height,c) for k,h,c in section],sides,start,start+tau)
    # Align the enamel lozenge with the flat outward face of each bottle.
    width = .93*r*sin(pi/sides)
    for size,depth,colour in [(1,.001,gold),(.72,.002,ink),(.38,.003,band)]:
        cx,cy,cz = point(x,y,angle,r*cos(pi/sides)+depth,z+.284*height)
        def label(u,v):
            return point(cx,cy,angle+pi/2,u*size*width,cz+v*size*.104*height)
        d.quad(label(-1,0),label(0,-1),label(1,0),label(0,1),colour)


def bottle_display(lights, centre, variant):
    # Two stepped arcs of underlit bottles, with gaps between the displays
    # so the lettering behind the stock can still be seen from the tables.
    accent = blue if variant%2 else amber
    # Carry the stock on the inner drum, leaving the whole serving ledge free.
    arc = .16
    drum([(3.69,.85,None), (3.69,1.072,marine), (3.69,1.09,bronze),
          (3.24,1.09,stone)],16,start=centre-arc,end=centre+arc)
    for a in (centre-arc,centre+arc):
        d.quad(point(110,110,a,3.24,.85),point(110,110,a,3.69,.85),
               point(110,110,a,3.69,1.09),point(110,110,a,3.24,1.09),bronze,True)
    for radius, width, h, count in [(3.402,.162,.124,6), (3.585,.20,.045,5)]:
        arc = count*.026
        inner,outer = radius-width/2,radius+width/2
        top = 1.09+h
        drum([(outer,1.09,None), (outer,top-.024,marine), (outer,top-.014,accent),
              (outer,top-.007,bronze), (outer-.009,top,gold), (inner,top,ink),
              (inner,1.09,bronze)], 12,start=centre-arc,end=centre+arc)
        for a in (centre-arc,centre+arc):
            d.quad(point(110,110,a,inner,1.09),point(110,110,a,outer,1.09),
                   point(110,110,a,outer,top),point(110,110,a,inner,top),bronze,True)
        for i in range(count):
            angle = centre + (i-(count-1)/2)*.05
            style = (i+variant+count)%4
            height = (.381,.296,.348,.406)[style] * (1 if count==6 else .69)
            x,y,z = point(110,110,angle,radius,top)
            bottle(x,y,z,angle,height,style)
    light(lights,point(110,110,centre,3.76,1.48),
          [.12,.42,.5] if variant%2 else [.59,.26,.11],1.12)


def order_pad(side):
    # Turn the keypad to face the guest on each side of the bar.
    d.group(110,110,1 if side<2 else -1)
    def key(u,v,z,w,l,*args):
        if side%2:
            u,v,w,l = v,-u,l,w
        d.box(u,v,z,w,l,*args)

    key(.366,3.892,1.09,.514,.23,.012,bronze,.026,.004)
    key(.366,3.892,1.102,.49,.22,.019,ink,.02,.005)
    for i in range(5):
        key(.193+i*.087,3.969,1.121,.071,.025,.003,blue if i else amber)
        for j in range(3):
            key(.193+i*.087,3.819+j*.049,1.121,.071,.038,.005,nickel,.006,.002)


def coupe(x,y,trim):
    lathe(x,y,[(.063,1.104,None),(.063,1.114,gold),(.024,1.13,bronze),
               (.024,1.164,nickel),(.049,1.178,gold),(.069,1.218,marine),
               (.07,1.229,trim),(.07,1.244,gold),(.063,1.244,bronze),
               (.061,1.233,ink),(0,1.233,trim)],20)


def service(lights):
    for side in range(4):
        order_pad(side)

    # A pair of drinks ready to collect beside the bartender.
    d.group(110,110)
    d.box(-.566,3.858,1.09,.5,.189,.014,ink,.064,.004)
    for u,trim in [(-.675,amber),(-.494,blue)]:
        coupe(110+u,106.14,trim)
    # Individual coasters at two of the collection points.
    for angle,trim in [(-9,blue),(99,amber),(102,amber)]:
        x,y,z = point(110,110,radians(angle),3.9,1.09)
        lathe(x,y,[(.089,z,None),(.089,1.1,bronze),(.084,1.104,gold),(0,1.104,ink)],24)
        coupe(x,y,trim)
    light(lights,(109.66,105.43,1.86),[1.34,.89,.62],2.45)
    light(lights,(110.49,105.86,1.31),[.14,.38,.57],1.31)


def back_bar():
    # Stop the inner shelf at the two bottle displays. The opening spans
    # 28 of the ring's 256 segments, centred on the bartender's mark.
    half = 14*tau/256
    left, right = -pi/2-half, -pi/2+half
    drum([(3.74,.85,None), (3.59,.85,marine), (3.59,1.038,marine),
          (3.573,1.061,bronze), (3.543,1.061,gold), (3.24,1.061,slate),
          (3.24,.85,ink)], 228, start=right, end=left+tau)
    for angle in (left,right):
        def end(r,z):
            return point(110,110,angle,r,z)
        d.quad(end(3.24,.85),end(3.59,.85),end(3.59,1.038),end(3.24,1.038),marine,True)
        d.quad(end(3.24,1.038),end(3.59,1.038),end(3.573,1.061),end(3.24,1.061),bronze,True)



def counter(lights):
    # One continuous 34 cm ledge. Keep the outer radius below the nearest
    # chair back (4.12 m) and recess the apron at the height of the tables.
    drum([(4.17,.018,None), (4.206,.045,bronze), (4.206,.113,ink),
          (4.195,.128,blue), (4.195,.212,bronze), (3.966,.388,marine),
          (3.893,.606,marine), (3.906,.645,gold), (3.891,.676,ink),
          (3.861,.718,bronze), (3.834,.88,claret), (3.85,.904,bronze),
          (3.862,.936,amber), (4.048,.976,bronze), (4.08,1.003,gold),
          (4.08,1.057,stone), (4.05,1.084,gold), (4.,1.09,stone),
          (3.978,1.09,gold), (3.756,1.09,stone), (3.74,1.076,bronze),
          # Line the inside down to the attendant's floor, then return to
          # the base of the existing illuminated drum.
          (3.74,.85,ink), (3.8,.808,bronze), (3.8,.122,marine),
          (3.166,.122,ink), (3.166,.806,marine), (3.172,.821,bronze),
          (3.172,.858,ink), (3.16,.868,gold), (3.08,.868,bronze)], 256)
    back_bar()
    for i in range(120):
        a = tau*i/120
        drum([(4.178,.233,None),(3.975,.388,ink),(3.909,.586,ink if i%5 else bronze)],
             2, start=a-.007, end=a+.007)
    for i in range(24):
        a = tau*i/24
        drum([(3.865,.738,None), (3.845,.858,ink)], 6, start=a-.116, end=a+.116)
        drum([(3.86,.782,None), (3.854,.815,bronze)], 4, start=a-.074, end=a+.074)

    service(lights)
    for i,offset in enumerate([30,67,141,214,291,330]):
        bottle_display(lights,radians(offset-90),i)

    # A fluted canopy stepped in from the edge of the serving surface.
    drum([(3.06, 2.015, None), (3.31, 2.016, bronze), (3.48, 2.048, gold),
          (3.57, 2.076, pearl), (3.654, 2.103, bronze), (3.69, 2.15, gold),
          (3.69, 2.196, marine), (3.581, 2.26, bronze), (3.515, 2.26, amber),
          (3.49, 2.315, ink), (3.49, 2.901, marine), (3.55, 2.962, bronze),
          (3.75, 3.008, gold), (3.84, 3.008, amber), (3.99, 3.036, ink),
          (4.12, 3.074, bronze), (4.16, 3.15, marine), (4.16, 3.216, gold)], 192)
    for i in range(72):
        a = tau*i/72
        drum([(3.506, 2.31, None), (3.568, 2.37, bronze),
              (3.568, 2.828, jade if i%3 else claret), (3.502, 2.904, bronze)],
             3, start=a-.036, end=a+.036)
        for side in (-1, 1):
            t = a+side*.035
            d.quad(point(110,110,t,3.48,2.31), point(110,110,t,3.568,2.37),
                   point(110,110,t,3.568,2.828), point(110,110,t,3.48,2.904), bronze, True)
        drum([(3.575, 2.465, None), (3.575, 2.733 if i%3 else 2.808,
              gold if i%3 else amber)], 2, start=a-.009, end=a+.009)


def vault():
    # Eight radial ribs frame a recessed lantern. Preserve the perimeter
    # sign frieze above the four doors and the existing ceiling supports.
    drum([(4.07, 3.114, None), (4.38, 3.114, ink), (4.445, 3.14, gold),
          (4.55, 3.19, amber), (4.62, 3.27, bronze), (4.83, 3.43, marine),
          (5.49, 4.074, ink), (5.62, 4.107, bronze), (5.72, 4.107, pearl),
          (5.78, 4.107, gold), (7.42, 4.155, marine), (7.51, 4.13, bronze),
          (7.64, 4.13, amber), (7.71, 4.155, gold), (8.34, 4.175, ink),
          (8.45, 4.146, bronze), (9.63, 4.13, marine)], 192)
    for i in range(32):
        a = tau*i/32
        drum([(5.868, 4.096, None), (6.036, 4.00, bronze), (7.17, 4.036, claret),
              (7.352, 4.097, bronze)], 6, start=a+.008, end=a+.187)
        if i%4 in (1,2):
            drum([(6.36, 3.991, None), (6.78, 4.012, amber)], 6,
                 start=a+.028, end=a+.168)
        for r in (7.92,8.12,8.69,9.32):
            drum([(r, 4.054, None), (r+.042, 4.054, gold)], 6, start=a, end=a+tau/32)
    for i in range(8):
        a = tau*i/8
        # Inlays on the underside of the original beams.
        def rib(u, r, z):
            return (110+r*cos(a)-u*sin(a), 110+r*sin(a)+u*cos(a), z)
        for u, w, z, material in [(0,.51,3.149,marine),(-.237,.039,3.137,gold),
                                  (.237,.039,3.137,gold),(0,.104,3.127,pearl)]:
            for j in range(4):
                r = 4.56+j*1.304
                d.quad(rib(u-w/2,r,z),rib(u+w/2,r,z),rib(u+w/2,r+1.255,z),
                       rib(u-w/2,r+1.255,z),material)
    drum([(10.95,3.175,None),(11.05,3.133,gold),(11.13,3.133,amber),
          (11.23,3.145,bronze),(11.75,3.155,marine),(11.79,3.194,gold)],192)


def table(x, y, r, *, raised=False):
    # The main hall's bevelled tops break through a flat lip at grazing angles.
    # Keep the lower lounge trims clear of the original card-table props.
    z = .779 if raised else .761
    lip = [(r-.159,.767,bronze), (r-.159,.745,ink)] if raised else [(r-.159,.751,bronze)]
    lathe(x, y, [(r-.20,.393,None), (r+.01,.403,ink), (r+.029,.441,bronze),
                 (r+.029,.476,gold), (r+.029,.649,marine), (r+.036,.659,bronze),
                 (r+.036,.681,amber), (r+.057,.704,bronze), (r+.057,.741,slate),
                 (r+.038,z,gold), (r-.051,z,slate), (r-.068,z,gold),
                 (r-.14,z,slate), *lip], 64)
    foot = .59 if r > 1 else .45
    lathe(x, y, [(foot+.08,.022,None), (foot+.08,.082,ink), (foot+.03,.12,bronze),
                 (foot+.03,.325,marine), (foot+.09,.35,gold), (foot+.09,.41,ink)], 40)


def booth(x, y, heading, h, high=False):
    # The high chairs have narrow backs. Use shallower wings on those
    # so that the ends don't intrude over adjacent seats.
    a = radians(heading)
    radius, arc = (.624, 1.14) if high else (.85, 1.56)
    low = -.47 if high else .04-h
    def shell(profile, n=32, left=-arc, right=arc):
        lathe(x, y, [(radius+u,h+z,c) for u,z,c in profile], n, a+left, a+right)

    shell([(-.28,low,None), (.006,low,ink), (.018,low+.062,bronze),
           (.018,low+.084,gold), (.018,-.145,oxblood), (.018,-.106,bronze),
           (.018,.15,oxblood), (.024,.176,bronze), (.024,.195,gold),
           (.01,.224,ink), (-.018,.245,wine), (-.213,.245,wine),
           (-.245,.206,oxblood), (-.245,low,oxblood)])
    for i in range(8):
        left = arc*(i/4-1)
        shell([(-.237,.189,None),(-.27,.171,oxblood),(-.286,.125,wine),
               (-.286,-.258,wine),(-.237,-.295,oxblood)], 4, left+.01, left+arc/4-.01)
    for t in (a-arc, a+arc):
        def end(u, z):
            return point(x,y,t,radius+u,h+z)
        d.quad(end(-.245,low),end(.017,low),end(.017,.213),end(-.245,.213),oxblood,True)
        d.quad(end(-.245,.213),end(.017,.213),end(-.018,.245),end(-.213,.245),wine,True)
    shell([(.022,.087,None), (.022,.103,bronze)])


def light(lights, pos, colour, radius, aim=None):
    lamp = dict(at=[round(v,3) for v in pos], colour=colour, radius=radius, rooms=True)
    if aim is not None:
        lamp.update(aim=aim, cone=.94)
    lights.append(lamp)


def stage_lights(lights):
    # Fixed keys below the moving pools and shafts in odyssey.wesl.
    light(lights,(108.54,134.44,3.45),[.29,.61,1.36],4.48,[.46,.39,-1])
    light(lights,(111.46,134.44,3.45),[1.13,.31,.68],4.48,[-.46,.39,-1])
    light(lights,(110,138.32,3.46),[1.39,.84,.49],4.56,[0,-.17,-1])
    # Front fill for faces, plus light reflected off the back wall.
    light(lights,(110,133.41,2.26),[.81,.62,.48],4.95,[0,1,0])
    for side in (-1,1):
        light(lights,(110+side*2.92,139.61,1.16),
              [.34,.83,1.61] if side>0 else [1.23,.25,.73],4.08)


def gallery(lights, x, y, length, width, bays, north=False, accent=amber):
    # Flank the tall recess, leaving the original hanging fixtures clear.
    d.group(x,y)

    def trim(u, v, z, w, depth, h, material, r=.0, bevel=.0):
        if north:
            d.box(v,-u,z,depth,w,h,material,r,bevel)
        else:
            d.box(u,-v,z,w,depth,h,material,r,bevel)

    span = length/bays
    for sign in (-1,1):
        v = sign*width
        trim(0,v,2.915,length,.81,.24,marine,.10,.036)
        trim(0,v,2.888,length,.89,.058,bronze,.08,.018)
        trim(0,v-sign*.36,2.872,length,.051,.095,gold)
        trim(0,v,3.15,length,.64,1.38,ink)
        trim(0,v,4.49,length,.86,.143,bronze,.055,.026)
        trim(0,v,4.63,length,.81,.041,accent)
        for i in range(bays):
            u = (i+.5)*span-length/2
            trim(u,v,2.858,span-.19,.525,.061,ink,.18)
            trim(u,v,2.849,span-.405,.115,.023,pearl,.05)
            trim(u,v-sign*.357,3.12,span-.097,.14,1.22,claret,.049,.025)
            trim(u,v-sign*.437,3.196,span-.205,.077,1.055,marine,.034,.029)
            trim(u,v-sign*.49,3.32,span-.33,.06,.039,accent)
            for j in range(-2,3):
                trim(u+j*.21,v-sign*.48,3.62,.078,.075,.43-.095*abs(j),gold)
            if i%2==0:
                pos = (x+v,y+u,2.63) if north else (x+u,y+v,2.63)
                light(lights,pos,[.92,.44,.23] if accent==amber else [.32,.58,.92],4.25)


def gaming_table():
    # Round over the long sides without covering the lighted playing field.
    d.group(132.25,110)
    for sign in (-1,1):
        d.box(0,sign*.964,.495,7.47,.118,.224,marine,.052,.032)
        d.box(0,sign*.963,.716,7.46,.13,.054,gold,.056,.016)
        d.box(0,sign*1.019,.599,7.28,.027,.037,blue)
        for r,z,h,c in [(1.025,.496,.218,marine),(1.03,.714,.056,gold),(1.033,.599,.037,blue)]:
            a = 0 if sign>0 else pi
            lathe(132.25+sign*3.68,110,[(r,z,None),(r,z+h,c)],32,a-pi/2,a+pi/2)



def patrons():
    # Seat centres from the existing chairs. The seated animation puts the
    # hips behind the origin. Place the root half a metre forward to match.
    # Opposite cue signs pair the speakers without affecting conversation logic.
    seats = [
        (191,108.13,114.43,29,1), (185,111.65,114.47,160,-1),
        (17,115.79,108.76,-93,2), (188,113.63,106.34,12,-2),
        (192,114.76,119.55,-50,0), (186,104.38,100.13,133,0),
        (190,88.52,108.36,90,3), (187,88.64,111.64,-90,-3),
        (193,137.85,104.66,62,4), (189,139.67,106.82,-150,-4)]
    cast = []
    def seat(row,x,y,angle,cue=0):
        u,v,z = point(x,y,radians(angle),.508,0.)
        cast.append(f'{row} {u:.4f} {v:.4f} {z:.3f} {angle} animloop01 {cue}\n')

    for guest in seats:
        seat(*guest)
    cast.append('187 110 106.51 .122 -90 serve\n')
    # Face the stage from the existing chairs. Keep the aisle and the
    # standing audience available for conversations.
    seat(192,106.75,129.07,74)
    seat(186,112.43,130.9,92)
    seat(191,113.91,125.4,108)
    seat(189,115.28,131.87,141)
    Path('pack/patrons.txt').write_text(''.join(cast))


def tumbler(x,y,trim):
    # Short, double-walled cup on a dark coaster.
    lathe(x,y,[(.089,.75,None),(.089,.758,ink),(.082,.763,bronze),
               (.045,.763,ink),(.052,.778,gold),(.054,.794,ink),
               (.057,.801,trim),(.061,.888,marine),(.066,.901,gold),
               (.058,.901,bronze),(.056,.881,ink),(0,.881,claret)],24)


def flask(x,y,body):
    lathe(x,y,[(.085,.749,None),(.085,.765,bronze),(.073,.771,gold),
               (.073,.8,ink),(.077,.814,body),(.077,.986,body),
               (.069,1.01,gold),(.033,1.064,body),(.033,1.122,marine),
               (.041,1.129,nickel),(.041,1.145,gold),(.027,1.15,ink),
               (0,1.15,nickel)],28)
    for i in range(3):
        lathe(x,y,[(.078,.851+i*.022,None),(.078,.862+i*.022,bronze)],28)


def table_lamp(lights,x,y):
    # Shielded pool of warm light below the guests' eyelines.
    lathe(x,y,[(.151,.75,None),(.151,.77,ink),(.139,.784,gold),
               (.096,.796,bronze),(.085,.824,marine),(.094,.838,gold),
               (.079,.86,amber),(.079,1.025,pearl),(.095,1.042,amber),
               (.101,1.058,bronze),(.087,1.074,gold),(.041,1.087,marine),
               (0,1.087,bronze)],36)
    for i in range(6):
        a = i*tau/6
        lathe(x,y,[(.089,.837,None),(.092,1.054,bronze)],2,a-.073,a+.073,True)
    light(lights,(x,y,1.12),[.83,.49,.265],3.17)


def card_game(x,y):
    # The neighbouring table already has scripted players and a deck.
    # Keep this second game entirely on the unused centre of the booth.
    d.group(x,y)
    d.box(0,0,.75,.81,.68,.012,bronze,.083)
    d.box(0,0,.762,.786,.656,.007,jade,.073)
    for side,colour in [(-1,claret),(1,marine)]:
        for i in (-1,0,1):
            u,v=i*.162,side*.155
            d.box(u,v,.769,.131,.199,.007,nickel,.014)
            d.box(u,v,.776,.115,.181,.004,colour,.009)
            for j in range(i+2):
                d.box(u,v+.034*(j-i*.5-.5),.78,.061,.014,.003,gold,.005)
        for k in range(3):
            for j in range((2,4,3)[k]):
                z=.751+j*.016
                lathe(x+.49*side,y+.12*(k-1),[(.048,z,None),(.048,z+.012,colour),
                      (.046,z+.016,gold),(0,z+.016,colour)],16)


def main_tables(lights):
    table_lamp(lights,109.91,115.47)
    tumbler(109.024,114.91,amber)
    tumbler(110.83,115.02,blue)
    flask(110.36,115.64,jade)
    table_lamp(lights,115.73,106.54)
    tumbler(115.54,107.8,amber)
    tumbler(114.59,106.48,blue)
    flask(114.99,107.13,claret)
    tumbler(115.32,118.76,amber)
    flask(115.96,118.33,marine)
    tumbler(103.75,101.04,blue)
    table_lamp(lights,103.2,101.82)


def fit_out(arena_lights):
    lights = []
    patrons()
    counter(lights)
    vault()
    for i in range(8):
        a = i*tau/8
        light(lights, point(110,110,a,4.41,2.32),
              [.41,.53,.98] if i%2==0 else [.94,.41,.46], 4.35)
        light(lights, point(110,110,a,9.58,2.79),
              [.46,.56,.88] if i%2==0 else [1.28,.77,.48], 5.05)
        if i%2:
            light(lights,point(110,110,a,7.57,2.6),[.62,.51,.48],3.88)

    for x,y in [(114.06,103.57),(115.53,106.86),(119.5,115),(116.06,118.2),
                (109.91,115.28),(104.9,119.59),(100.74,115.87),(99.72,106.27),
                (105.73,106.78),(103.26,101.67)]:
        table(x,y,1.25,raised=True)
        light(lights,(x,y,2.43),[.78,.52,.29],3.05,[0,0,-1])
    for x,y,a in [(100.34,104.42,-60),(112.1,103.32,-161),(115.2,105.05,56),
                  (104.38,100.13,-54),(118.8,116.64,125),(115.79,108.76,136),
                  (113.63,106.34,136),(120.61,113.3,-19),(114.76,119.55,118),
                  (106.55,120.75,126),(104.88,108.77,100),(99.67,114.32,121),
                  (107.4,105.58,37),(108.13,114.43,-96),(111.65,114.47,-56)]:
        booth(x,y,a,1.06,True)
    main_tables(lights)
    d.save('09a', 'mesh25', 'lts_floor02', 48, 24, (110,110,0), 'm02ae')
    lounges(lights)
    stage_lights(lights)
    lights.extend(arena_lights)
    Path('pack/cantina.json').write_text(json.dumps(lights,indent=1))


# The south hall is the meeting room. The match itself is in another room.
# Project the club's sunburst onto the wall, central walkway and light housing.
def roundel(project, radius, colour, ground, ticks):
    def arc(r1, r2, z, c, start=0., stop=tau, n=72):
        def pos(r, a):
            return project(radius*r*cos(a), radius*r*sin(a), z)
        for i in range(n):
            a = start+(stop-start)*i/n
            b = start+(stop-start)*(i+1)/n
            d.quad(pos(r1,a),pos(r2,a),pos(r2,b),pos(r1,b),c)

    arc(0,1,.000,ground)
    arc(.953,1,.003,gold)
    arc(.915,.94,.004,colour)
    arc(.708,.746,.005,bronze)
    arc(.635,.66,.006,gold)
    for i in range(ticks):
        a = tau*i/ticks
        arc(.75 if i%3 else .70,.886,.007,colour if i%3==0 else bronze,
            a-.027,a+.027,2)
    for i in range(8):
        a = tau*i/8
        def tip(r, t):
            return project(radius*r*cos(t),radius*r*sin(t),.009)
        d.quad(tip(.13,a),tip(.275,a-pi/8),tip(.674 if i%2==0 else .49,a),
               tip(.275,a+pi/8),colour if i%2==0 else gold)
    arc(.022,.118,.011,colour,n=8)


def hall_floor():
    # Stay just above the original 75 mm inset, inside its octagonal bevel.
    cx, cy = 110, 86.335
    roundel(lambda u,v,z:(cx+u,cy+v,.079+z),1.51,gold,slate,36)
    for i in range(12):
        a = i*tau/12
        lathe(cx,cy,[(1.785,.081,None),(1.74,.081,bronze),
                     (1.635,.081,marine),(1.614,.081,gold)],8,a+.022,a+tau/12-.022)
    outline = [(1.98,5.08),(-1.98,5.08),(-3.79,2.42),(-3.79,-2.42),
               (-1.98,-5.08),(1.98,-5.08),(3.79,-2.42),(3.79,2.42)]
    def inset(pt, scale):
        return (cx+scale*pt[0],cy+scale*pt[1],.081)
    for i,b in enumerate(outline):
        a = outline[i-1]
        for s,t,col in [(1,.987,gold),(.987,.951,ink),(.951,.942,bronze),
                        (.917,.911,bronze)]:
            d.quad(inset(a,s),inset(b,s),inset(b,t),inset(a,t),col)
    # Split-colour markings line up with the two ends of the light housing.
    for side,col in [(-1,amber),(1,blue)]:
        for j in range(5):
            y = cy+side*(2.26+j*.48)
            for sign in (-1,1):
                x = cx+sign*1.48
                d.quad((x,y,.081),(x+sign*.085,y,.081),
                       (x+sign*.085,y+side*.30,.081),(x,y+side*.30,.081),
                       col if j==2 else gold,True)


def hall_lantern(lights):
    d.group(110,86.335)
    d.box(0,0,4.022,2.19,11.16,.145,ink,.58,.033,6)
    for side in (-1,1):
        d.box(side*1.049,0,4.006,.085,10.45,.12,bronze,.034,.014)
        d.box(side*.89,0,3.997,.075,10.19,.049,pearl,.033,.009)
        for j in range(4):
            y = side*(1.49+j*1.09)
            d.box(0,y,3.965,1.49,1.016,.105,marine,.14,.025)
            d.box(0,y,3.933,1.27,.71,.058,bronze,.095,.014)
            d.box(0,y,3.926,1.21,.64,.031,ink,.083)
            for k in range(-1,2):
                d.box(0,y+.16*k,3.909,1.05-.18*abs(k),.076,.035,
                      pearl if k==0 else (blue if side<0 else amber),.034)
        light(lights,(110,86.335+side*3.19,3.77),
              [1.84,1.07,.52] if side<0 else [.59,1.29,1.97],6.56,[0,0,-1])
    roundel(lambda u,v,z:(110+u,86.335-v,3.98-z),.84,pearl,marine,24)
    light(lights,(110,86.335,3.68),[1.21,1.17,1.09],5.52,[0,0,-1])


def hall_crest(side, col, project):
    # Facing bird profiles, in cut metal over the two banks of vertical fins.
    def panel(points, mat, depth=.37):
        def corner(a):
            x,z = a
            return project(side*(4.18+x),depth,4.01+z)
        for i in range(1,len(points)-1):
            a,b,c = map(corner,[points[0],points[i],points[i+1]])
            d.quad(a,b,c,c,mat,True)

    for i in range(3):
        y = .67-.32*i
        panel([(.18,y-.32),(1.15,y+.15),(1.99-.16*i,y+.15),
               (1.27-.16*i,y-.13),(.18,y-.44)],gold if i else col)
    panel([(-1.52,.09),(-.74,.77),(.23,.91),(.81,.65),(.25,.21),(-.53,.07)],col,.39)
    panel([(-1.52,.04),(-.91,.04),(-1.15,-.33),(-1.6,-.56)],gold,.39)
    panel([(-.78,-.05),(.28,.14),(.87,-.28),(-.4,-.96)],col,.39)
    panel([(-.68,-.25),(-.16,-.19),(-.57,-.92)],gold,.397)
    panel([(-.97,.35),(-.09,.54),(-.54,.195)],ink,.405)
    panel([(-.76,.34),(-.32,.449),(-.535,.29)],pearl,.415)
    for j in range(3):
        x = .43+j*.29
        panel([(x,-.63),(x+.19,-.56),(x+.46,-.86),(x+.26,-.86)],bronze)


def hall_portal(lights):
    # The two recessed panels face back into the room. Leave the door
    # opening, interactive terminals and their approach clear.
    d.group(110,95.87)
    for side,col in [(-1,amber),(1,blue)]:
        x = side*4.63
        d.box(x,0,.53,3.85,.15,2.19,marine,.066,.04)
        d.box(x,.081,.665,3.59,.08,1.92,ink,.035,.014)
        for k in range(-2,3):
            d.face(x+side*k*.649,.131,.86,.059,1.5,bronze)
        for z in (.7,2.49):
            d.face(x,.138,z,3.42,.047,col)
        roundel(lambda u,v,z:d.world(x+u,.152+z,1.63+v),.826,col,marine,24)
        d.box(side*2.41,.041,.05,.29,.34,2.97,bronze,.095,.045)
        d.box(side*2.41,.224,.26,.093,.039,2.47,pearl,.017)
        light(lights,(110+side*2.72,94.74,2.21),[.81,.64,.43],3.42)
    d.box(0,0,2.82,5.14,.48,.38,marine,.13,.061)
    d.box(0,.25,2.946,4.68,.043,.075,gold,.02)
    for i in range(-3,4):
        d.face(i*.42,.274,3.078,.162,.096,pearl if i==0 else amber)


def hall_backdrop(lights):
    # The organiser is framed by the lower half of the wall. The crest
    # sits below the sightline of the suspended housing from the door.
    d.group(110,73.84,-1)
    d.box(0,0,2.065,13.53,.27,4.11,marine,.12,.08)
    d.box(0,.135,2.223,13.07,.2,3.76,ink,.095,.052)
    for z in (2.06,5.91):
        d.box(0,.21,z,13.64,.43,.164,bronze,.09,.035)
        d.box(0,.439,z+.054,13.21,.033,.041,amber,.015)
    d.box(0,.214,1.99,4.14,.12,3.95,claret,.057,.032)
    roundel(lambda u,v,z:d.world(u,.312+z,3.946+v),1.64,pearl,ink,36)
    for side,col,panel in [(-1,amber,claret),(1,blue,jade)]:
        for i in range(4):
            x = side*(2.56+i*1.08)
            d.box(x,.23,2.39,.98,.121,3.32,panel,.05,.022)
            d.box(x,.296,2.526,.868,.047,2.98,ink,.021,.009)
            d.face(x,.329,2.796,.618,.043,gold)
            d.face(x,.329,5.256,.618,.043,col)
            for j in range(3):
                d.face(x+(j-1)*.19,.329,3.057,.105,.135,bronze)
        hall_crest(side,col,d.world)
        d.box(side*6.63,.12,1.92,.29,.58,4.42,gold,.109,.04)
        d.box(side*6.63,.423,2.34,.086,.041,3.59,col,.019)
        # Wall washers and soft cross-light from the two seating bays.
        light(lights,(110-side*4.58,74.68,2.39),
              [1.58,.63,.22] if side<0 else [.3,.92,1.54],4.09)
        light(lights,(110+side*2.5,76.92,2.87),
              [.62,.93,1.2] if side<0 else [1.38,.85,.52],4.82)
    light(lights,(110,77.84,2.47),[1.54,1.16,.94],4.94,[0,-1,-.46])


def south_hall(lights):
    hall_floor()
    hall_lantern(lights)
    hall_portal(lights)
    hall_backdrop(lights)
    for side in (-1,1):
        for y in (81.7,86.33,90.97):
            light(lights,(110+side*5.12,y,2.8),
                  [1.01,.74,.51] if side<0 else [.67,.85,1.07],4.72)


def stage_rim():
    # Follow the two folds of the apron around the thrust and both wings.
    # The upper seam returns under the existing deck at z=.45.
    foot = [(0,133.675),(.5,133.675),(1.364,134.301),(1.877,135.121),
            (2.157,135.963),(2.262,136.75),(2.297,137.02),(2.311,137.115),(2.535,137.133),
            (3.319,137.329),(4.313,137.926),(4.931,138.75),(5.235,139.561),(5.329,140.5)]
    lip = [(0,133.9),(.427,133.9),(1.197,134.458),(1.672,135.218),(1.937,136.014),
           (2.035,136.75),(2.1,137.235),(2.1,137.323),(2.498,137.356),
           (3.232,137.54),(4.16,138.096),(4.732,138.859),(5.014,139.612),(5.103,140.5)]
    top = [(0,134.2),(.33,134.2),(.973,134.666),(1.398,135.346),(1.644,136.082),
           (1.733,136.75),(1.8,137.255),(1.8,137.599),(2.449,137.653),
           (3.116,137.82),(3.955,138.323),(4.466,139.004),(4.72,139.681),(4.802,140.5)]
    deck = [(0,134.5),(.225,134.5),(.75,134.875),(1.125,135.475),(1.35,136.15),
            (1.44,136.818),(1.5,137.275),(1.5,137.875),(2.4,137.95),
            (3.,138.1),(3.75,138.55),(4.2,139.15),(4.425,139.75),(4.5,140.5)]
    # Round the joins with the same short quadratic curve on every rail.
    # Leave the middle of each facet flat for the recessed lights.
    def rounded(path):
        yield path[0]
        for a,b,c in zip(path,path[1:],path[2:]):
            for j in range(5):
                t = j/4
                yield tuple(y+.12*((1-t)**2*(x-y)+t*t*(z-y)) for x,y,z in zip(a,b,c))
        yield path[-1]

    for side in (-1,1):
        def strip(path,other,section):
            prev = None
            for t,z,col in section:
                row = [(110+side*(x+(u-x)*t),y+(v-y)*t,z)
                       for (x,y),(u,v) in zip(rounded(path),rounded(other),strict=True)]
                if prev:
                    for i in range(len(row)-1):
                        a,b = (i,i+1) if side>0 else (i+1,i)
                        d.quad(prev[a],prev[b],row[b],row[a],col)
                prev = row
        strip(foot,lip,[(-.27,0,None),(-.27,.047,ink),(-.08,.066,bronze),
                        (0,.075,gold),(.06,.102,amber),(.17,.138,bronze),
                        (.75,.302,marine),(.84,.34,ink),(1,.375,gold)])
        strip(lip,top,[(0,.375,None),(.06,.394,bronze),(.22,.421,ink),
                       (.34,.441,blue),(.46,.456,bronze),(.89,.519,slate),(1,.525,gold)])
        strip(top,deck,[(0,.525,None),(.18,.525,bronze),(.29,.525,gold),
                        (.74,.525,stone),(.82,.525,gold),(1,.448,ink),(1.12,.426,marine)])

        # Inset strips follow the slope of the metalwork, below the upper rail.
        for i in (1,2,3,4,8,9,10,11):
            def panel(u,t):
                x,y = foot[i]
                a,b = foot[i+1]
                p,q = lip[i]
                r,s = lip[i+1]
                x,y,p,q = x+u*(a-x),y+u*(b-y),p+u*(r-p),q+u*(s-q)
                return (110+side*(x+t*(p-x)),y+t*(q-y),.1+.282*t)
            for j in range(7):
                u = .135+j*.11
                d.quad(panel(u,.26),panel(u+.07,.26),panel(u+.07,.68),panel(u,.68),
                       blue if i in (2,9) else bronze,True)


def stage_backdrop():
    # Brass fan behind the trio. Keep the lower half dark so the players'
    # silhouettes read against the illuminated ribs.
    d.group(110,140.44)
    d.box(0,.065,.45,8.42,.12,2.61,ink,.044,.02)
    d.box(0,.14,.49,8.32,.066,.18,bronze,.02,.01)
    d.box(0,.145,2.99,8.37,.06,.052,gold)
    d.box(0,.16,2.935,8.37,.045,.024,amber)
    for side in (-1,1):
        shade = finish("db598b",3) if side<0 else blue
        for i in range(10):
            u = side*(1.33+.28*i)
            h = 1.04+.092*i
            d.box(u,.145,.68,.236,.047,2.21,claret if side<0 else jade,.015,.007)
            d.box(u,.196,.69,.121,.066,h,bronze,.02,.012)
            d.box(u,.232,.76,.047,.016,h-.11,shade if i%3==0 else gold)
            d.box(u,.217,.745+h,.126,.047,.047,gold,.01)
        for i in range(3):
            d.box(side*2.64,.193,2.755+i*.061,2.82,.024,.019,gold)

    def arc(inner,outer,start,end,colour,depth):
        def pos(r,a):
            return (110+r*cos(a),140.44-depth,1.65+r*sin(a))
        for i in range(64):
            a = start+(end-start)*i/64
            b = start+(end-start)*(i+1)/64
            d.quad(pos(inner,a),pos(outer,a),pos(outer,b),pos(inner,b),colour)
    for r,c,w in [(1.22,gold,.045),(1.105,amber,.025),(.975,bronze,.086),
                  (.827,gold,.025),(.59,amber,.046)]:
        arc(r-w,r,0,pi,c,.19)
    for i in range(17):
        a = pi*(i+.5)/17
        def ray(r,t):
            return (110+r*cos(t),140.228,1.65+r*sin(t))
        d.quad(ray(.64,a-.045),ray(1.04,a-.022),ray(1.04,a+.022),ray(.64,a+.045),
               pearl if i%4==0 else gold)
    for i in range(5):
        d.box(0,.213,1.65+.1*i,.96-.042*i*i,.027,.065,amber,.012)
    for side in (-1,1):
        for i in range(4):
            d.box(side*(1.198-.13*i),.19,.69,.042,.051,.96,gold)


def stage_speaker(x):
    # Recessed two-way monitor with a slatted grille and rolled surrounds.
    d.group(x,139.84)
    d.box(0,0,.45,.66,.51,1.29,marine,.084,.024)
    d.box(0,.256,.511,.579,.058,1.16,ink,.03,.013)
    for z in [.482,1.661]:
        d.box(0,0,z,.68,.528,.045,bronze,.08,.01)
    for z,radius in [(.899,.244),(1.435,.137)]:
        def cone(r,t,depth):
            return (x+r*radius*cos(t),139.55-depth,z+r*radius*sin(t))
        prev = None
        for r,depth,material in [(1,0,None),(.94,.032,gold),(.84,.034,ink),(.79,.03,blue),
                                 (.42,.009,marine),(.34,.035,bronze),(0,.049,nickel)]:
            row = [cone(r,tau*i/32,depth) for i in range(32)]
            if prev:
                for i in range(32):
                    d.quad(prev[i-1],prev[i],row[i],row[i-1],material)
            prev = row
    for i in range(3):
        d.box(0,.289,1.17+i*.036,.39,.019,.017,bronze)


def stage(lights):
    stage_rim()
    stage_backdrop()
    # Lens housings at the three beam origins under the existing canopy.
    for x,y,lens in [(108.54,134.44,blue),(111.46,134.44,finish("f281be",3)),
                     (110,138.32,pearl)]:
        lathe(x,y,[(0,3.421,None),(.115,3.436,lens),(.143,3.43,ink),
                   (.161,3.43,gold),(.176,3.466,marine),(.205,3.486,bronze),
                   (.214,3.506,lens),(.235,3.517,ink),(.235,3.584,marine)],32)
    for side in (-1,1):
        stage_speaker(110+side*3.82)
        # Small footlights outboard of the dancers, on the return of each wing.
        for i in range(3):
            x,y = 110+side*(1.76+.244*i),137.975+.048*i
            lathe(x,y,[(.098,.45,None),(.101,.515,ink),(.091,.543,gold),
                       (.073,.548,bronze),(.053,.564,pearl),(0,.57,amber)],16)
        light(lights,(110+side*2,137.97,.72),[.48,.26,.13],1.52)
        light(lights,(110+side*3.35,131.5,2.13),
              [.58,.21,.39] if side>0 else [.19,.31,.64],3.28)
    table_lamp(lights,106.81,130.95)
    tumbler(106.65,130.28,blue)
    tumbler(113.04,131.76,amber)
    flask(113.83,132.04,marine)
    tumbler(113.46,126.45,blue)


def lounges(lights):
    def booth_table(x,y,r=.94):
        table(x,y,r)
        # Light reflected from the rim onto the upholstery and nearby patrons.
        light(lights,(x,y,1.21),[.61,.26,.12],2.89)

    for x,y in [(138,106.22),(127.94,114.26),(138.81,113.77)]:
        booth_table(x,y)
    for x,y,a in [(127.76,104.76,-94),(139.47,115.25,65),(126.18,115.02,132),
                  (129.65,115.05,60),(139.67,106.82,-3),(136.11,105.5,-150),
                  (137.85,104.66,-88),(131.88,104.96,-90)]:
        booth(x,y,a,.93)
    table_lamp(lights,137.99,106.48)
    tumbler(137.86,105.62,blue)
    tumbler(138.63,106.39,amber)
    flask(138.32,105.93,jade)
    gaming_table()
    gallery(lights,132.25,110,16.45,4.3,6)
    d.save('01a','plane54','lts_gwall01',48,24,(140,120,0),'m02ae')

    for x,y in [(113.39,126.85),(113.62,132.11),(106.35,126.44),(106.85,130.91)]:
        booth_table(x,y)
    for x,y,a in [(105.8,132.16,125),(106.75,129.07,-102),(113.01,133.76,89),
                  (115.28,131.87,0),(112.43,130.9,-141),(115.2,127.23,-4),
                  (112.78,128.5,89),(113.91,125.4,-69)]:
        booth(x,y,a,.85)
    stage(lights)
    gallery(lights,110,132.25,16.45,4.3,6,north=True,accent=blue)
    d.save('02a','ngon17','lts_bwall04i',34,14,(110,145,0),'m02ae')

    booth_table(103.085,88.145,1.26)
    south_hall(lights)
    for x,y,a in [(101.33,86.51,171),(101.35,89.68,171),(105.8,74.51,-64),
                  (112.57,75.37,-115),(113.98,74.46,-91),(107.21,75.42,-91)]:
        booth(x,y,a,.99)
    gallery(lights,110,84.96,22.,7.18,7,north=True)
    d.save('03a','mesh557','lts_bwall04i',48,24,(110,70,0),'m02ae')

    for x,y in [(91.48,110),(88.51,110),(83.4,114.09),(87.72,105.76)]:
        booth_table(x,y)
    for x,y,a in [(81.33,114.53,107),(88.52,108.36,-92),(86.64,114.51,90),
                  (91.61,108.35,-90),(85.18,114.54,82),(88.64,111.64,78),
                  (91.54,111.59,91)]:
        booth(x,y,a,.93)
    card_game(88.51,110)
    tumbler(88.78,109.46,amber)
    tumbler(88.22,110.56,blue)
    table_lamp(lights,89.115,110.22)
    gallery(lights,86.98,110,17.95,3.54,6)
    d.save('04a','ngon32','lts_bwall04i',30,14,(75,110,0),'m02ae')
