"""Upper City stalls and seating. Author dimensions in metres."""
from math import sin,cos,pi,sqrt,exp
from pathlib import Path
import random, struct, numpy as np

def metal(hexcode,kind=0):
    rgb=tuple(v/255 for v in bytes.fromhex(hexcode))
    return (-1-kind*2-rgb[0],*rgb[1:])
def lamp(h): return metal(h,2)
def glass(h): return metal(h,1)
black,iron,blue,tin,pearl,brass,bronze=map(metal,('131622','29303d','41454a','5c5a56','888375','906039','593e33'))
ice,gold,white,red=map(lamp,('90c2d3','ffb965','fff2c3','ff6b3a'))
dark=glass('101929')
rng=random.Random(17)
quads=[]
# Parametric South street finishes carry unwrapped metres in the two
# colour channels after the material code. Only textured panels need them.
panel_uv = {}


def panel(corners, code, uv):
    panel_uv[len(quads)] = uv
    quads.append([*corners, (code, 0., 0.)])



def sweep(fn,l,r,profile,n=1):
    # Each entry specifies the finish of the surface leading to that point.
    path=[fn(l,d,h) for d,h,_ in profile]
    for i in range(n):
        new=[fn(l+(r-l)*(i+1)/n,d,h) for d,h,_ in profile]
        for k in range(1,len(path)):
            c=profile[k][2]
            if c is not None: quads.append([path[k-1],new[k-1],new[k],path[k],c])
        path=new
def belt(fn,l,r,z,h,d,t,c,n=1,edge=None):
    edge=edge or iron
    sweep(fn,l,r,[(d-t,z,None),(d,z,edge),(d,z+h,c),(d-t,z+h,edge)],n)
def pane(fn,l,r,z,h,d,c,n=1):
    sweep(fn,l,r,[(d,z,None),(d,z+h,c)],n)
def cap(fn,l,r,z,h,d,t,c,n=1,b=.05):
    sweep(fn,l,r,[(d-t,z,None),(d-b,z,iron),(d,z+b,c),(d,z+h-b,c),(d-b,z+h,pearl),(d-t,z+h,tin)],n)
def close(fn,x,profile,side):
    a=[fn(x,d,z) for d,z,*_ in profile]
    if side<0:a.reverse()
    for i in range(1,len(a)-1): quads.append([a[0],a[i],a[i+1],a[0],iron])
def block(fn,l,r,z,h,d,t,c,n=1,edge=iron):
    belt(fn,l,r,z,h,d,t,c,n,edge)
    for a,b in [(l,1),(r,-1)]:
        u=[fn(a,d-t,z),fn(a,d,z),fn(a,d,z+h),fn(a,d-t,z+h)]
        if b<0:u.reverse()
        quads.append(u+[edge])
def save(room,node,tex,nv,nt,off,module='m02ac'):
    p=np.array([q[:4] for q in quads],dtype=np.float32)-np.array(off,dtype=np.float32)
    c=np.array([q[4] for q in quads],dtype=np.float32)
    xyz=p[:,[0,1,2,0,2,3]].reshape(-1,3,3)
    normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    mag=np.linalg.norm(normal,axis=1)
    use=mag>1.e-6
    xyz=xyz[use]
    normal=normal[use]/mag[use,None]
    assert 0<len(xyz)<200000 and np.isfinite(xyz).all()
    attr=np.concatenate((normal,np.repeat(c,2,axis=0)[use]),axis=1)
    buf=np.concatenate((xyz,np.repeat(attr[:,None,:],3,axis=1)),axis=2)
    if panel_uv:
        # Match the triangulation and degenerate face mask used for positions.
        corners=np.broadcast_to(c[:,None,1:],(len(quads),4,2)).copy()
        for i,uv in panel_uv.items():
            corners[i]=uv
        buf[:,:,7:9]=corners[:,[0,1,2,0,2,3]].reshape(-1,3,2)[use]
        panel_uv.clear()
    target=Path('pack')/(module+'_'+room+'.bin')
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(struct.pack('<4s32s16sIII',b'ARC1',node.encode(),tex.encode(),nv,nt*3,len(xyz))+buf.astype('<f4').tobytes())
    print(target,len(xyz),'triangles')
    quads.clear()


def warm(hex):return metal(hex,1)
def led(hex):return lamp(hex)
teal=led("78ded9"); soft=led("ffc272"); amber=led("f58a35")
brushed=metal("747078"); frame=metal("443e48"); rim=metal("a99579")
copper=warm("a46232"); ochre=warm("c07636"); buff=warm("c8ad84")
ruby=metal("633839"); patina=metal("345255"); shade=metal("14121d")
people=[]
clips=[]
def group(x,y,front=1):
    global world
    def world(u,d,z):return (x+front*u,y-front*d,z)

# Opposite signs of a cue take turns speaking. For browse, cue is the
# distance along the display, measured in metres to the shopper's right.
def person(i,x,y,a,pose='idle',z=0,cue=None):
    if pose=="animloop01":
        x+=.508*cos(a*pi/180); y+=.508*sin(a*pi/180)
    suffix = '' if cue is None else f' {cue}'
    people.append(f'{i} {x:.4f} {y:.4f} {z:.4f} {a} {pose}{suffix}')
def solid(u,d,w,l,h):
    a=world(u-w/2,d-l/2,-.06);b=world(u+w/2,d+l/2,h)
    clips.append("box fixture%d "%len(clips)+" ".join("%.4f"%v for v in [*np.minimum(a,b),*np.maximum(a,b)]))

def quad(a,b,c,d,col,both=False):
    quads.append([a,b,c,d,col])
    if both:quads.append([d,c,b,a,col])
def face(u,d,z,w,h,c):
    quad(world(u-w/2,d,z),world(u+w/2,d,z),world(u+w/2,d,z+h),world(u-w/2,d,z+h),c)

def ring(u,d,w,l,z,r,n):
    r=min(r,w*.4999,l*.4999)
    if r<=0:return [world(u+i*w/2,d+j*l/2,z) for i,j in [(-1,1),(1,1),(1,-1),(-1,-1)]]
    return [world(u+i*(w/2-r)+r*cos((t-k/n)*pi/2),d+j*(l/2-r)+r*sin((t-k/n)*pi/2),z)
        for i,j,t in [(-1,1,2),(1,1,1),(1,-1,0),(-1,-1,-1)] for k in range(n+1)]

def box(u,d,z,w,l,h,c,r=0,b=0,n=3,top=None):
    b=min(b,h*.42,w*.24,l*.24)
    def level(z1,t):return ring(u,d,w-2*t,l-2*t,z1,max(.0001,r-t) if r else 0,n)
    base=level(z,b);roof=level(z+h,b)
    rows=[base,level(z+b,0),level(z+h-b,0),roof] if b else [base,roof]
    for lower,upper in zip(rows,rows[1:]):
        for i in range(len(lower)):quad(lower[i-1],lower[i],upper[i],upper[i-1],c)
    for i in range(2,len(base)):
        quad(base[0],base[i],base[i-1],base[0],c)
        quad(roof[0],roof[i-1],roof[i],roof[0],top or c)
def drum(u,d,z,r,h,c,n=12):
    pts=[world(u+r*cos(i*2*pi/n),d-r*sin(i*2*pi/n),z) for i in range(n)]
    upper=[(x,y,z+h) for x,y,_ in pts]
    for i in range(n):quad(pts[i-1],pts[i],upper[i],upper[i-1],c)
    for i in range(2,n):
        quad(upper[0],upper[i-1],upper[i],upper[0],c)
        quad(pts[0],pts[i],pts[i-1],pts[0],c)

def can(u,d,z,r,h,c,lit=False):
    drum(u,d,z,r,h*.85,c,10)
    for k in (.06,.73):drum(u,d,z+h*k,r*1.04,h*.07,brushed,10)
    drum(u,d,z+h*.85,r*.78,h*.15,bronze,10)
    if lit:face(u,d+r+.003,z+h*.36,r*.69,h*.19,soft)
def display(u,d,z,w,h):
    box(u,d,z,w,.13,h,frame,.025,.017)
    face(u,d+.066,z+.026,w-.05,h-.05,metal("193d51"))
    for i in range(5):
        face(u-w*.12,d+.068,z+h*(.21+i*.135),w*rng.uniform(.15,.48),.009,teal if i%3 else white)
    for i in range(3):face(u+.29*w,d+.068,z+h*(.22+i*.23),w*.09,h*.14,teal if i else amber)

def arch(u,d,z,w,h,t,l,c):
    # A radiused head returns into two matching uprights.
    r=min(.56,h*.28,w*.22)
    box(u,d,z+h-t,w-2*r,l,t,c)
    for s in (-1,1):
        box(u+s*(w-t)/2,d,z,t,l,h-r,c,.025,.009)
        def point(i,rr,v):
            a=i*pi/24
            return world(u+s*(w/2-r+rr*cos(a)),d+v,z+h-r+rr*sin(a))
        for i in range(12):
            for v in (-l/2,l/2):
                quad(point(i,r-t,v),point(i,r,v),point(i+1,r,v),point(i+1,r-t,v),c,True)
            for rr in (r,r-t):quad(point(i,rr,-l/2),point(i,rr,l/2),point(i+1,rr,l/2),point(i+1,rr,-l/2),c,True)

def stall(x,y,w,style=0,front=1):
    group(x,y,front)
    h=3.04 if w>4 else 2.77
    edge=w/2
    solid(0,0,w-.02,2.12,h)
    box(0,0,0,w,2.26,.105,black,.23,.029)
    box(0,-.99,.085,w-.05,.21,h-.22,frame,.1,.03)
    box(0,-.84,.12,w-.48,.12,h-.55,warm('59372a'))
    box(0,-.76,.46,w-.57,.088,1.97,warm('342632'))
    for j in range(3):
        # Stock bays, each with a different arrangement.
        size=(w-.72)/3
        bx=(j-1)*size
        box(bx,-.67,2.32,size-.06,.31,.078,bronze)
        box(bx,-.58,2.30,size-.12,.085,.023,soft)
        for layer in range(3):
            z=.99+layer*.46
            box(bx,-.60,z,size-.025,.42,.062,brass,.024,.012)
            if layer:box(bx,-.424,z-.025,size-.15,.032,.024,soft)
            count=max(2,int(size/.27))
            for k in range(count):
                a=bx+((k+.5)/count-.5)*size
                col=rng.choice([copper,brushed,ochre,buff,warm('704943'),warm('516571')])
                if (layer+j+k+style)%4==0:
                    box(a,-.57,z+.064,.206,.215,.22,col,.026,.014)
                    face(a,-.46,z+.15,.14,.025,iron)
                    face(a,-.456,z+.16,.045,.013,teal)
                else:
                    can(a,-.575,z+.064,rng.uniform(.069,.099),rng.uniform(.17,.36),col,k%3==2)
    for s in (-1,1):
        u=s*(edge-.164)
        box(u,-.18,.1,.26,1.83,h-.28,blue,.11,.026)
        box(u,.71,.13,.285,.29,2.13,brushed,.077,.027)
        for k in range(6):face(u,.859,.54+k*.24,.094,.158,bronze)
    box(0,0,h-.32,w+.13,2.55,.28,blue,.29,.052)
    box(0,0,h-.054,w+.21,2.66,.091,brass,.24,.026)
    box(0,-.08,h+.037,w-.18,2.39,.102,frame,.23,.043)
    arch(0,1.024,.08,w,h-.11,.203,.40,brushed)
    arch(0,1.239,.09,w-.16,h-.21,.057,.039,bronze)
    arch(0,1.264,.12,w-.22,h-.273,.024,.022,teal if style!=1 else soft)
    # Slung downlights and a glowing strip under the projecting cornice.
    for k in (-1,1):
        u=k*w*.205
        for v in (-1,1):drum(u+v*w*.104,.23,h-.55,.018,.28,brass)
        box(u,.23,h-.64,w*.287,.37,.102,copper,.06,.02)
        box(u,.23,h-.664,w*.253,.29,.026,white,.039)
    # Fluted counter, inlaid service panel and terminal.
    box(0,.801,.10,w-.38,.65,.83,frame,.136,.055)
    box(0,.8,.879,w-.25,.778,.136,buff,.167,.028)
    box(0,.815,.196,w-.31,.688,.087,copper,.137,.018)
    face(0,1.13,.396,w-.77,.386,iron)
    for j in range(int(w*5)-5):
        u=(j-(int(w*5)-6)/2)*.19
        face(u,1.135,.415,.085,.318,brass if j%6 else brushed)
    face(0,1.144,.782,w-.71,.035,soft)
    display(w*.23,.86,1.017,.42,.35)
    for j in range(3):can(-w*.24+.205*j,.79,1.017,.085,.15+.082*j,buff if j==2 else copper,True)
    # A recessed grille and service hatch on both ends of the unit.
    for side in (-1,1):
        u=side*(edge-.026)
        box(u,-.17,.143,.05,1.5,2.15,iron,.022,.009)
        box(u+.023*side,-.14,.22,.053,1.32,1.009,frame,.019,.013)
        for j in range(9):box(u+.053*side,-.14,.379+j*.078,.041,1.10,.043,brushed,.01)
        box(u+.034*side,-.14,1.38,.056,1.29,.71,brass,.016)
        # Trim pressed into the roof and rear service panel.
        for j in range(3):box(u-(.14+.14*j)*side,-.12,h+.135,.11,1.98,.051,blue,.031)
    for j in range(4):
            box((j-1.5)*w*.218,-1.109,.37,w*.192,.058,1.93,blue,.026,.018)
            box((j-1.5)*w*.218,-1.149,2.01,w*.159,.024,.029,soft)
    if style==0:
        # Raised service lift for the small maintenance droid.
        box(1.67,.10,.096,.94,.80,.421,iron,.096,.042)
        box(1.67,.10,.512,.97,.79,.168,brass,.098,.025)
        box(1.67,.10,.674,1.,.84,.054,tin,.091,.015)
        display(-.20,-.323,1.156,.59,.326)
        for a in [-.52,.53]:
            for i in range(3):
                box(a+i*.095,.97,1.018,.062,.13,.07,brushed,.012,.005)
    if style==1:
        for u in [-.34,.14]:
            drum(u,.78,1.022,.139,.194,brass)
            drum(u,.78,1.201,.151,.035,pearl)
            drum(u,.78,1.226,.129,.125,copper)
            drum(u,.78,1.348,.082,.04,tin)
            face(u,.915,1.259,.116,.027,white)
        for k in range(4):
            box(-.25,.987,1.019+.027*k,.182,.136,.025,buff,.021)
    # Thin casings and a drawer bank divide the cabinet into service bays.
    for k in [-1,1]:
        box(k*(w-.72)/6,-.578,1.018,.047,.402,1.29,bronze,.017)
        box(k*(edge-.35),.02,.27,.031,1.09,1.97,brass,.012)
    for j in range(4):
        u=(j-1.5)*(w-.87)/4
        face(u,1.148,.32,(w-.99)/4,.028,brushed)
        face(u,1.149,.331,.118,.017,amber)

def bench(x,y,s=1,color=ruby):
    group(x,y,s)
    solid(0,-.02,3.19,.714,.935)
    box(0,-.04,.02,3.24,.67,.304,iron,.106,.041)
    box(0,-.01,.285,3.34,.819,.106,brushed,.155,.03)
    box(0,-.33,.318,3.35,.218,.656,blue,.09,.038)
    box(0,-.32,.917,3.31,.246,.082,brass,.11,.021)
    for k in range(4):
        u=(k-1.5)*.738
        box(u,.076,.37,.72,.612,.125,color,.072,.044)
        box(u,-.204,.451,.718,.117,.446,color,.056,.033)
    face(0,.297,.163,2.38,.035,soft)
    for u in [-1.57,1.57]:
        box(u,0,.345,.202,.744,.309,blue,.09,.04)
        box(u,.016,.636,.204,.739,.06,brass,.074,.02)
        face(u,.376,.455,.112,.042,teal)
def light(x,y):
    group(x,y)
    solid(0,0,.39,.39,1.14)
    drum(0,0,.002,.278,.128,iron)
    drum(0,0,.11,.195,.778,blue)
    drum(0,0,.85,.21,.099,brass)
    drum(0,0,.946,.179,.40,soft)
    drum(0,0,1.335,.222,.077,bronze)
    for k in range(6):drum(.19*sin(k*pi/3),.19*cos(k*pi/3),.941,.019,.423,iron,6)

def palm(x,y,scale=1.):
    group(x,y)
    solid(0,0,.84,.84,.74)
    drum(0,0,.002,.54,.137,iron,24)
    drum(0,0,.085,.467,.556,brushed,24)
    drum(0,0,.545,.481,.051,brass,24)
    drum(0,0,.615,.51,.09,blue,24)
    drum(0,0,.702,.427,.016,shade,24)
    for i in range(19):
        a=i*2.399
        h=scale*rng.uniform(.90,1.62);reach=rng.uniform(.49,1.01)
        left=rng.choice([metal('4b6a47'),metal('395447'),metal('657247'),metal('355447')])
        right=rng.choice([metal('738355'),metal('596d44'),metal('416653')])
        def leaf(t,v):
            w=.127*sin(t*pi)**.66*v
            s=.05+reach*t**1.48
            return world(s*cos(a)+w*sin(a),s*sin(a)-w*cos(a),.714+h*(1.58*t-(reach*.86)*t*t)-abs(w)*.45)
        for j in range(6):
            t=j/6;u=(j+1)/6
            for v,c in [(-1,left),(1,right)]:quad(leaf(t,0),leaf(t,v),leaf(u,v),leaf(u,0),c,True)

def order(x,y,front=1):
    group(x,y,front)
    solid(0,0,1.03,.68,1.451)
    box(0,0,.005,1.11,.717,.171,iron,.158,.03)
    box(0,0,.149,.756,.48,.942,blue,.146,.029)
    box(0,0,.936,.941,.644,.19,brass,.139,.026)
    display(0,.196,1.111,.844,.541)
    for i in range(5):face(0,.243,.47+i*.052,.43,.022,bronze)
    face(0,.244,.75,.43,.042,teal)
def supplies(x,y):
    group(x,y)
    solid(0,0,1.36,.786,.764)
    for j,(u,d,z) in enumerate([(-.31,0,.02),(.34,-.033,.02),(.25,-.034,.492)]):
        box(u,d,z,.623,.70,.466,brushed if j<2 else brass,.052,.028)
        face(u,d+.353,z+.061,.485,.338,frame)
        face(u,d+.357,z+.176,.238,.085,black)
        # Delivery seals and packing slips on the freight by the stock hatch.
        face(u-.047,d+.362,z+.087,.154,.068,buff)
        for k in range(5):
            face(u-.105+k*.027,d+.366,z+.095,.011 if k%2 else .018,.048,iron)
        face(u+.093,d+.361,z+.30,.108,.032,ochre)
        for v in (-1,1):
            box(u+v*.195,d,z,.054,.738,.479,iron,.018)
            face(u+v*.195,d+.37,z+.32,.041,.049,amber)
def table(x,y):
    group(x,y)
    solid(0,0,.745,.745,.81)
    drum(0,0,.005,.338,.115,blue,24)
    drum(0,0,.092,.119,.604,iron,12)
    drum(0,0,.664,.463,.092,brass,26)
    drum(0,0,.752,.481,.075,brushed,32)
    for u in (-.24,.195):can(u,.05,.83,.058,.124,copper)
    drum(0,-.07,.827,.105,.079,bronze)
    # A shallow lunch dish and a pair of utensils between the cups.
    drum(0,.169,.828,.117,.026,buff,20)
    drum(0,.169,.855,.091,.011,ochre,20)
    for k in range(2):
        box(.009,.15+.034*k,.868,.268,.011,.01,brass)

rng.seed(236)
# West kiosk and rest area along the northern rail.
stall(75,110.86,5.15)
palm(71.55,110.9);supplies(78.56,110.43)
bench(81.62,111.03);palm(84.22,111.14,.81)
light(79.72,111.05);order(70.04,110.07);light(72.26,109.0)
person(185,74.08,110.65,-77,'listen',.107,1)
person(57,76.67,110.76,-104,'idle',.728)
person(190,74.49,108.98,104,'listen',cue=-1)
person(39,77.86,108.38,129,'idle')
person(14,72.52,108.12,42,'listen',cue=2)
person(63,73.28,108.80,-139,'listen',cue=-2)
person(231,78.43,109.36,-104)
person(191,81.27,110.96,-74,'animloop01',cue=-3)
person(185,82.72,110.96,-108,'animloop01')
person(17,82.03,109.21,110,'listen',cue=3)
person(186,70.11,109.35,90,'usecomplp')
bench(78.25,84.18,-1,patina);palm(80.76,84.03);palm(75.76,84.08,.86);light(76.26,85.43)
table(78.26,85.36)
person(17,77.88,84.24,81,'animloop01',cue=-4)
person(188,79.27,84.24,108,'animloop01')
person(24,78.36,86.57,-87,'listen',cue=4)
person(187,81.87,85.31,37,'listen',cue=5)
person(193,82.8,86.13,-134,'listen',cue=-5)
save('02b','plane10','lts_floor01',64,32,(52.5,90,0))
# The east arcade.
stall(109,110.87,4.68,1)
order(113.24,110.54);palm(114.86,110.59)
light(112.07,109.72);palm(105.76,110.92,.95);bench(102.83,111.,1,patina)
person(270,108.05,110.76,-84,'listen',.107,6)
person(185,108.31,108.94,98,'listen',cue=-6)
person(258,107.32,108.36,68,'idle')
person(232,112.7,109.48,93,'idle')
person(189,113.23,109.78,88,'usecomplp')
person(192,102.45,110.96,-72,'animloop01',cue=-7)
person(14,103.32,109.21,124,'listen',cue=7)
person(270,104.32,109.65,-152,'listen')
bench(105.37,84.15,-1)
light(107.29,84.21);palm(102.92,84.24)
person(186,105.73,84.22,104,'animloop01',cue=8)
person(234,105.03,85.84,-65,'listen',cue=-8)
save('02c','plane07','lts_floor01',64,32,(120,120,0))
# Counter bays on both sides of the eastern entrance.
stall(181.96,76.22,3.32,1,-1);stall(193.02,76.22,3.32,2,-1)
person(17,181.98,76.37,93,'listen',.107,9)
person(269,182.12,78.05,-94,'listen',cue=-9)
person(57,181.37,78.23,-44,'idle')
person(233,193.1,76.41,84,'listen',.107,-10)
person(186,193.53,78.12,-112,'listen',cue=10)
person(192,192.19,78.51,-68,'listen')
save('02e','plane15','lts_floor01',48,24,(202.5,97.5,0))
# Browse two sections of each display without crossing the queue.
person(188,75.52,109.05,90,'browse',cue=1.33)
person(191,109.30,109.03,90,'browse',cue=1.35)
# Two counter-circulating pedestrian lanes, distances measured along the loop.
for row,phase in [(17,2),(191,6),(48,23),(189,37),(256,55),(188,62),(14,80),(186,96),(24,-8),(190,-25),(270,-53),(193,-73),(187,-90)]:
    person(row,90,91,phase,'walk')
Path('pack/people.txt').write_text('\n'.join(people)+'\n')
Path('pack/furniture.clip').write_text('\n'.join(clips)+'\n')
print(len(people),'residents',len(clips),'solids')

import json
lights=[]
for x,y,s in [(75,109.4,-1),(109,109.35,-1),(181.96,77.69,1),(193.02,77.69,1)]:
    lights.append(dict(at=[x,y,2.28],colour=[1.32,.77,.4],radius=4.95,rooms=True))
    lights.append(dict(at=[x,y+2.17*s,1.83],colour=[.62,.46,.41],radius=3.4,rooms=False))
for x,y in [(79.72,111.05),(76.26,85.43),(112.07,109.72),(107.29,84.21),(72.26,109)]:
    lights.append(dict(at=[x,y,1.16],colour=[.83,.46,.24],radius=2.62,rooms=True))
for x,y in [(81.6,109.5),(78,85.67),(102.7,109.7),(105.3,85.7)]:
    lights.append(dict(at=[x,y,1.94],colour=[.56,.42,.38],radius=3.4,rooms=False))
Path('pack/lights.json').write_text(json.dumps(lights,indent=1))
