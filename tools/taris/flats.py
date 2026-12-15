"""Both Lower City tenements. The door radius is shared, the furnishings aren't."""
import json
from math import cos, sin, radians, tau
from pathlib import Path

import concourse
import retrofit
import district as d
from cantina import amber, blue, bronze, finish, gold, ink, lathe, light, marine, nickel, pearl
from lower import ice, rubber

oxide = finish("80462e",1)
iron = finish("3e454b",1)
canvas = finish("b9a588",2)
paint = finish("ae692d")
moss = finish("456458",2)
rust = finish("883b28",2)
denim = finish("304960",2)
mint = finish("56e2bb",3)
red = finish("f04c2b",3)
warm = [1.18,.54,.18]
cold = [.14,.64,.99]
angles = [-45,45,135,180,225,-90]


def frame(deg, radius):
    """u runs across the doorway, v runs into the flat, z is above its floor."""
    a = radians(deg)
    c,s = cos(a),sin(a)

    def world(u,v,z):
        return (112.5+c*(radius+v)-s*u,112.5+s*(radius+v)+c*u,z)

    d.world = world


def arc(a, r, z, radius, col, half=5.625):
    # Continuous pipe following the curvature of the inner wall.
    def vertex(i,j):
        t = radians(a+half*(i/3-1))
        b = tau*j/10
        rho = r+radius*cos(b)
        return (112.5+rho*cos(t),112.5+rho*sin(t),z+radius*sin(b))
    for i in range(6):
        for j in range(10):
            d.quad(vertex(i,j),vertex(i+1,j),vertex(i+1,j+1),vertex(i,j+1),col)


def band(a, r, z, width, col, half=5.625):
    def vertex(i,w):
        t = radians(a+half*(i/4-1))
        return (112.5+(r+w)*cos(t),112.5+(r+w)*sin(t),z)
    for i in range(8):
        d.quad(vertex(i,0),vertex(i,width),vertex(i+1,width),vertex(i+1,0),col)


def lamp(lights, amber_glass):
    # Work lamps nestle just below the original ribs, with a hinged wire guard.
    core, rim, tint = (pearl,amber,warm) if amber_glass else (ice,blue,cold)
    d.box(0,0,2.91,.34,4.79,.19,iron,.041,.016)
    d.box(0,0,2.78,.78,2.16,.31,marine,.13,.034)
    d.box(0,0,2.751,.682,1.96,.063,bronze,.116,.017)
    d.box(0,0,2.712,.56,1.83,.082,core,.114)
    for i in range(-4,5):
        d.box(0,i*.19,2.687,.616,.027,.085,rubber)
    for s in (-1,1):
        d.box(.396*s,0,2.841,.026,1.68,.042,rim)
        d.box(0,s*1.24,2.84,.51,.37,.34,oxide,.057,.024)
        d.box(0,s*1.24,2.823,.23,.14,.033,rim)
        d.box(0,s*2.26,2.87,.245,.25,1.81,iron)
    light(lights,d.world(0,0,2.59),tint,5.61,[0,0,-1])


def threshold(lights,number,accent):
    # Mark the units on the lintels, leaving both door leaves free.
    d.box(0,3.453,2.713,3.85,.642,.486,iron,.081,.029)
    d.box(0,3.117,2.739,3.68,.094,.413,rubber,.035,.016)
    for s in (-1,1):
        d.box(1.56*s,3.064,2.89,.49,.031,.061,accent)
        d.box(1.18*s,3.06,2.786,.091,.079,.322,bronze)
    if number==6:
        for i in (-1,1):
            d.box(.577*i,3.053,2.864,.774,.036,.089,accent)
    else:
        for i in range(5):
            u = (i-2)*.36
            d.box(u,3.053,2.803,.19,.036,.249,accent if i<number else iron)
    d.box(0,3.46,2.689,2.284,.24,.047,pearl,.045)
    for i in range(-5,6):
        d.box(i*.351,3.24,.013,.18,.42,.009,paint)
    light(lights,d.world(0,2.75,2.48),warm,4.26)


def corridor(lights, module):
    names = ['object164','object260','object244','object228',
             'object212','object196','object180','object143']
    offsets = [(97.5,120),(105,127.5),(120,127.5),(127.5,120),
               (127.5,105),(120,97.5),(105,97.5),(97.5,105)]
    accent = amber if module=='m03ab' else mint
    units = {t%360:k for k,t in enumerate(angles,1)}
    for i,name in enumerate(names):
        for j in range(4):
            a = 135-45*i+j*11.25
            frame(a,26.25)
            for r,z,size,mat in [(24.06,2.849,.111,oxide),(24.332,2.855,.078,nickel),
                                 (24.535,2.846,.066,rubber),(28.3,2.91,.091,iron)]:
                arc(a,r,z,size,mat)
                arc(a,r,z,size+.021,bronze,.46)
            for u in (-1.45,1.45):
                d.box(u,-2.061,2.688,.17,.87,.54,marine,.053,.026)
                d.box(u,-2.061,2.677,.102,.718,.046,bronze)
                d.box(u,2.01,2.773,.169,.314,.55,oxide,.04)
            band(a,23.2,.009,.296,iron)
            band(a,23.24,.012,.037,paint)
            band(a,23.34,.014,.062,blue,1.48)
            band(a,29.06,.01,.055,paint)
            for k in range(-5,6):
                d.box(k*.131,2.52,.009,.067,.29,.008,iron)
            if j%2==0:
                if not j:
                    frame(a,25.62)
                lamp(lights,j==0)
                frame(a,26.25)
            if not j and a%360 in units:
                threshold(lights,units[a%360],accent)
            concourse.service(lights,a,i,j,module=='m03ad')
        nv,nt = (96,48)
        if i==1:
            nv,nt = (200,96) if module=='m03ab' else (98,48)
        elif i==4:
            nv = 98
        d.save('09'+'abcdefgh'[i],name,'lts_pwall01',nv,nt,(*offsets[i],0),module)


def cable(u,v,w,end,z,dip,r,mat):
    """A slack run under two supports, swept in sections along its length."""
    span = ((w-u)**2+(end-v)**2)**.5
    def p(i,j):
        t = i/16
        a = j*tau/8
        offset = r*cos(a)/span
        return d.world(u+t*(w-u)+(v-end)*offset, v+t*(end-v)+(w-u)*offset,
                       z-4*t*(1-t)*dip+r*sin(a))
    for i in range(16):
        for j in range(8):
            d.quad(p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1),mat,True)


def ceiling(lights, variant):
    # New supports sit below the two long fluorescent strips.
    for i in range(4):
        v = 2.15+3.34*i
        d.box(0,v,3.43,7.39,.29,.31,iron,.041,.031)
        d.box(0,v,3.396,4.3,.17,.056,oxide,.025)
        for s in (-1,1):
            d.box(s*1.96,v,3.342,.35,.443,.728,marine,.051,.023)
            d.box(s*1.96,v,3.306,.194,.295,.052,amber)
            d.box(s*3.41,v,3.335,.34,.44,.59,bronze,.048,.033)
        if i<3:
            for j in range(3):
                u = 1.28+j*.125
                cable(u,v,u,v+3.34,3.48,.28+.084*j+.102*((i+variant)%3),
                      .042 if j==0 else .026,oxide if j==1 else rubber)
    for s in (-1,1):
        d.box(s*3.48,7.56,3.04,.36,13.48,.511,marine,.072,.034)
        d.box(s*3.48,7.56,3.006,.39,13.46,.056,oxide,.038)
        for i in range(4):
            v = 2.15+3.34*i
            d.box(s*3.48,v,2.976,.24,2.78,.047,rubber,.037)
            d.box(s*3.48,v,2.96,.081,1.78,.031,pearl if s==1 else blue)
            if i%2 == (variant+int(s<0))%2:
                light(lights,d.world(s*3.47,v,2.74),[.9,.49,.23] if s==1 else [.18,.54,.8],4.95)
    light(lights,d.world(0,4.11,3.08),[.51,.64,.82],5.76,[0,0,-1])
    light(lights,d.world(0,9.11,3.12),[.79,.42,.23],5.98,[0,0,-1])
    light(lights,d.world(.32,3.45,1.93),[.44,.51,.62],6.25)
    light(lights,d.world(-1.86,7.23,2.01),[.36,.29,.21],4.84)


def bedding(u,v,width,cloth,side=0):
    # Each mattress stays on a built-in bunk. The quilt ripples across its
    # width, with a folded hem hanging slightly over the foot.
    def xy(x,y):
        return (u+side*y,v-x*side) if side else (u+x,v+y)
    def box(x,y,z,w,l,h,col,r,b):
        d.box(*xy(x,y),z,l if side else w,w if side else l,h,col,r,b)
    box(0,0,.506,width,2.41,.145,canvas,.144,.052)
    for j in range(2 if width>2 else 1):
        x = (.535 if j else -.535) if width>2 else 0
        box(x,.87,.644,.93,.481,.159,canvas,.156,.064)
        box(x,.87,.704,.94,.492,.017,bronze,.164,.006)
    box(0,-.324,.631,width+.02,1.798,.064,cloth,.07,.019)
    rows = [(-1.24,.478),(-1.24,.623),(-1.205,.705),(-1.116,.717),(-1.063,.711),
            (-1.01,.716),(-.97,.714),(-.76,.708),(-.45,.717),(-.2,.704),
            (.04,.71),(.32,.72),(.386,.76),(.51,.734),(.57,.68),(.57,.637)]
    prev = None
    for k,(y,z) in enumerate(rows):
        row = []
        for i in range(33):
            x = (i/32-.5)*(width+.077)
            h = z+.014*sin(15*x+2*y)+.009*sin(23*x-y)-.044*(abs(i-16)/16)**9
            row.append(d.world(*xy(x,y+.014*sin(6*x+y)),h))
        if prev:
            mat = canvas if k in (4,6) else cloth
            for j in range(32):
                d.quad(prev[j],prev[j+1],row[j+1],row[j],mat,True)
        prev = row


def canister(u,v,z,h,body):
    d.drum(u,v,z,.089,h,body,14)
    for a in (.1,.76,.87):
        d.drum(u,v,z+h*a,.092,.022,nickel,14)
    d.drum(u,v,z+h,.071,.035,iron,14)


def headwall(lights,variant,cloth):
    # All fittings are wall-mounted. Both desks and the puzzle floor stay clear.
    d.box(0,14.431,1.16,3.27,.216,1.84,iron,.092,.033)
    d.box(0,14.293,1.23,3.12,.108,1.66,marine,.047,.019)
    for s in (-1,1):
        d.box(1.57*s,14.261,1.13,.122,.193,1.91,oxide,.03)
        d.box(1.57*s,14.144,1.31,.063,.061,.78,amber if variant%2 else blue)
        for j in range(3):
            d.box(1.57*s,14.142,2.3+j*.126,.088,.063,.062,nickel)
    if variant%3==0:
        for i in range(9):
            d.box((i-4)*.216,14.216,2.204,.125,.076,.472,rubber,.018)
    else:
        for j in range(6):
            d.box(0,14.216,2.21+.085*j,2.18,.075,.05,rubber,.012)
    d.box(0,14.067,1.63,2.85,.61,.091,bronze,.048,.02)
    d.box(0,14.047,1.574,1.79,.267,.071,ink,.032)
    d.box(0,14.047,1.55,1.47,.173,.035,pearl,.025)
    light(lights,d.world(0,13.666,1.493),[1.17,.541,.206],3.73)
    light(lights,d.world(-1.24,13.29,2.404),[.24,.46,.63],3.63)
    # Paperbacks, folded linen and a pair of ration tins.
    for i in range(3+variant%3):
        col = [rust,marine,cloth,oxide,canvas][(i+variant)%5]
        x = -1.14+.12*i
        d.box(x,14.016,1.72,.111,.28,.257+.051*((variant+i)%3),col,.009,.008)
        d.box(x,13.869,1.783,.087,.021,.031,gold)
    for i in range(2):
        d.box(.871,14.02,1.72+i*.108,.654,.404,.108,cloth if i else canvas,.089,.044)
        canister(.067+i*.224,14.08,1.72,.265-.062*i,iron if i else oxide)


def table(lights,u,v,variant,oval=False):
    x,y,_ = d.world(u,v,0)
    lathe(x,y,[(.524,.012,None),(.524,.082,iron),(.496,.119,oxide),
               (.489,.29,marine),(.557,.381,bronze),(.629,.432,iron)],44)
    if not oval:
        lathe(x,y,[(1.147,.412,None),(1.195,.459,oxide),(1.195,.65,iron),
                   (1.203,.681,bronze),(1.202,.706,ink),(1.21,.737,oxide),
                   (1.197,.76,nickel),(1.106,.76,marine),(1.103,.747,iron)],48)
    # A shielded task lamp with a wire cage and warm light across the table.
    lathe(x,y,[(.173,.747,None),(.173,.786,ink),(.143,.81,bronze),
               (.095,.843,iron),(.093,1.078,pearl),(.127,1.09,oxide),
               (.119,1.129,iron),(.06,1.144,nickel),(0,1.144,bronze)],24)
    for i in range(6):
        a = i*tau/6
        d.drum(u+.1*cos(a),v+.1*sin(a),.832,.012,.262,iron,6)
    light(lights,(x,y,1.18),[.96,.483,.19],3.93)
    canister(u-.445,v+.115,.75,.348,oxide)
    canister(u-.495,v-.123,.75,.213,marine)
    if variant%2:
        d.box(u+.439,v,.754,.393,.531,.046,ink,.034,.016)
        d.box(u+.439,v,.801,.334,.418,.012,marine,.024)
        for i in range(5):
            d.box(u+.403,v-.135+i*.061,.814,.207-.027*(i%3),.02,.007,blue)
    else:
        x,y,_ = d.world(u+.436,v,.75)
        lathe(x,y,[(.095,.75,None),(.11,.781,iron),(.17,.897,oxide),
                   (.17,.918,bronze),(.151,.918,nickel),(.121,.846,iron),(0,.835,ink)],24)


def runner(cloth):
    # A low woven mat. The puzzle and the scarred floors are left exposed.
    def weave(x,y,w,h,z,mat):
        d.quad(d.world(x-w,y+h,z),d.world(x+w,y+h,z),
               d.world(x+w,y-h,z),d.world(x-w,y-h,z),mat)
    warp = finish("582f2a",2) if cloth==rust else cloth
    weft = finish("a67444",2)
    weave(0,8.9,1.62,2.284,.009,warp)
    for y in (7.79,8.9,10.01):
        for i in range(-2,3):
            x = i*.533
            # Narrow diamonds with a contrasting stepped border.
            for j in range(-7,8):
                w = .016+.029*(7-abs(j))
                weave(x,y+j*.058,w,.029,.012,weft)
                if abs(j)<6:
                    weave(x,y+j*.058,w-.057,.029,.015,warp)
                if abs(j)<3:
                    weave(x,y+j*.058,.019+.029*(2-abs(j)),.029,.018,canvas)
    for s in (-1,1):
        for v in (1.43,1.495):
            weave(s*v,8.9,.017,2.28,.012,canvas)
        for k in range(3):
            weave(0,8.9+s*(1.83+.091*k),1.36,.021,.012,canvas)
        for i in range(-18,19):
            weave(i*.085,8.9+s*2.313,.021,.05+.013*sin(i*3),.01,canvas)


def planter(u,v):
    d.drum(u,v,1.621,.125,.187,oxide)
    d.drum(u,v,1.772,.143,.046,bronze)
    d.drum(u,v,1.818,.125,.008,rubber)
    for j in range(17):
        a = j*2.4
        h = .28+.19*sin(j*1.23)
        length = .179+.112*cos(j*.63)
        def leaf(t,b):
            w = b*.056*sin(t*3.14159)
            r = .023+length*t*t
            return d.world(u+r*cos(a)-w*sin(a),v+r*sin(a)+w*cos(a),
                           1.82+h*(1.78*t-t*t)+.28*abs(w))
        for k in range(5):
            t = k/5
            d.quad(leaf(t,-1),leaf(t,1),leaf(t+.2,1),leaf(t+.2,-1),
                   moss if j%2 else finish("769451"),True)


def locker(lights,variant):
    # The rear recesses have sloping sills, with storage containers below.
    u = 2.84 if variant%2 else -2.84
    if variant==6:
        u = 2.84  # Opposite the puzzle terminal.
    d.box(u,15.02,1.51,1.58,1.96,1.275,marine,.083,.033)
    d.box(u,14.015,1.568,1.49,.083,1.157,iron,.036,.018)
    d.box(u,13.845,1.527,1.62,.452,.094,bronze,.022,.016)
    d.box(u,13.805,1.507,1.14,.138,.039,blue)
    for i in (-1,1):
        d.box(u+.377*i,13.934,2.337,.708,.11,.318,oxide,.038,.019)
        d.box(u+.377*i,13.862,2.491,.208,.055,.043,ink)
    if variant in (1,3,5,8):
        planter(u-.447,13.805)
    else:
        for i in range(2):
            canister(u-.545+.254*i,13.786,1.621,.35+.07*i,oxide if i else marine)
    for i in range(3):
        d.box(u+.326,13.807,1.621+i*.124,.54,.31,.124,
              [rust,denim,canvas][(i+variant)%3],.064,.023)
    light(lights,d.world(u,13.61,1.41),[.115,.49,.75],3.68)



def apartments(lights,module):
    east = module=='m03ad'
    layouts = [
        ('mesh472',150,75,[(-3.54,11.915)] if east else [(-4.30,12.095)]),
        ('mesh517',150,150,[]),
        ('mesh543',75,150,[(3.98,3.96)] if east else [(3.98,3.96),(-3.65,6.85)]),
        ('mesh19',60,112.5,[(-4.11,4.36)] if east else [(-4.09,4.265)]),
        ('mesh427',75,75,[(4.165,7.96)] if east else [(4.195,7.88)])]
    for i,(node,x,y,tables) in enumerate(layouts):
        frame(angles[i],30.76)
        variant = i+5*int(east)
        cloth = [denim,rust,moss][variant%3]
        ceiling(lights,variant)
        retrofit.tenement(lights,variant)
        headwall(lights,variant,cloth)
        locker(lights,variant)
        if variant in (1,2,5,8,9):
            runner(cloth)
        if not east or i in (2,3):
            bedding(0,13.205,2.37 if i==3 else 1.394,cloth)
        if i==0:
            bedding(4.54,12.59,1.324,denim,1)
            if not east:
                bedding(4.54,9.48,1.324,moss,1)
        if i==4:
            bedding(-4.54,9.48,1.324,rust,-1)
            bedding(-4.54,12.59,1.324,denim,-1)
        for j,(u,v) in enumerate(tables):
            table(lights,u,v,variant+j,i==3)
        verts = 56 if i==3 else 64
        tex = 'lts_nwall04' if east and i in (1,2,3) else 'lts_gwall01'
        if i==4:
            tex = 'lts_bwall04'
        d.save(f'0{i+1}a',node,tex,verts,verts//2,(x,y,0),module)


def lift(lights,module):
    frame(-90,30.76)
    for s in (-1,1):
        d.box(s*3.15,5.9,2.783,.661,6.5,.56,marine,.11,.034)
        for i in range(5):
            v = 3.52+i*1.18
            d.box(s*3.15,v,2.753,.47,1.06,.121,bronze,.058)
            d.box(s*3.15,v,2.731,.16,.915,.043,blue)
        light(lights,d.world(s*2.73,5.92,2.56),cold,4.87)
    light(lights,d.world(0,2.,2.59),warm,4.38)
    d.save('06a','hll25','lts_floor01',48,24,(112.5,60,0),module)



def fit_out():
    for module in ('m03ab','m03ad'):
        lights = []
        corridor(lights,module)
        apartments(lights,module)
        lift(lights,module)
        Path('pack/flats-'+module[-2:]+'.json').write_text(json.dumps(lights,indent=1))
