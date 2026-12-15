"""Taris apartment. Local +Y runs from the door to the window."""
from math import sin,cos,pi,sqrt,exp,tau
from pathlib import Path
import json, random, struct, numpy as np
rng=random.Random(188)
quads=[]
batch=[]
lights=[]
def frame(x=0,y=0,a=0):
    global world
    c,s=cos(a),sin(a)
    def world(u,d,z):return (x+c*u+s*d,y+s*u-c*d,z)
frame()
def finish(h,k=10):
    r,g,b=bytes.fromhex(h)
    return (-1-2*k-r/255,g/255,b/255)
def alloy(h):return finish(h,11)
def cloth(h):return finish(h,12)
def lit(h):return finish(h,14)
def hide(h):return finish(h,15)
stone,plaster,clay,ash,charcoal=map(finish,['91847b','b6aaa0','706462','595560','343139'])
gold,tin,lead,black,bronze,pearl,blue,red=map(alloy,['c38645','877976','43383c','18121e','69432e','d8c8b1','344957','7b4038'])
soft,hot,teal,ice,amber=map(lit,['ffb248','fff2bb','6fe9df','c6ffff','ff6d1a'])
def light(x,y,z,r,col=(1.,.61,.29)):
    lights.append(dict(at=map_point((x,y,z)).tolist(),colour=col,radius=r,rooms=True))
def map_point(p):
    u,v,z=p
    return np.array([90.75+(u-v)*.707106781,134.25+(u+v)*.707106781,z])
def surface(data,col):
    q=np.array(data)
    p=q[:,:,:3]
    n=np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0))
    n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1.e-11)
    attrs=np.broadcast_to(np.array(col),p.shape).copy()
    if q.shape[2]==5:attrs[:,:,1:]=q[:,:,3:]
    m=np.concatenate((p,n,attrs),axis=2)
    batch.append(np.stack([m[:-1,:-1],m[:-1,1:],m[1:,1:],m[:-1,:-1],m[1:,1:],m[1:,:-1]],axis=2).reshape(-1,3,9))
def export(room,node,tex,nv,nf,off,module='m02af',basis=None):
    if quads:
        v=np.asarray([q[:4] for q in quads])[:,[0,1,2,0,2,3]].reshape(-1,3,3)
        normal=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        lens=np.linalg.norm(normal,axis=1)
        mask=lens>1.e-7
        normal=normal[mask]/lens[mask,None]
        col=np.repeat(np.asarray([q[4] for q in quads]),2,axis=0)[mask]
        batch.append(np.concatenate([v[mask],np.repeat(np.column_stack([normal,col])[:,None,:],3,axis=1)],axis=2))
        quads.clear()
    data=np.concatenate(batch);batch.clear()
    if basis is None:
        rot=np.array([[1,1,0],[-1,1,0],[0,0,sqrt(2)]])/sqrt(2)
        origin=map_point((0,0,0))
    else:
        rot,origin=basis
    data[:,:,:3]=data[:,:,:3]@rot+origin-off
    data[:,:,3:6]=data[:,:,3:6]@rot
    count=len(data)
    print(room,count,'faces')
    assert np.isfinite(data).all() and count<200000
    assert np.allclose(np.linalg.norm(data[:,:,3:6],axis=2),1.)
    signature=b'ARC1' if basis is None else b'ARC2'
    hdr=struct.pack('<4s32s16sIII',signature,node.encode(),tex.encode(),nv,nf*3,count)
    Path('pack',module+'_'+room+'.bin').write_bytes(hdr+data.astype('<f4').tobytes())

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

def sky():
    # Sunset painted in the shader by viewing direction.
    quad((-360,125,-130),(360,125,-130),(360,125,155),(-360,125,155),finish('ffffff',16),True)
    for s in [-1,1]:
        quad((s*360,125,-130),(s*360,1,-130),(s*360,1,155),(s*360,125,155),finish('ffffff',16),True)
    taken=[]
    def tower(x,y,r,h,turn,sign):
        if any((x-a)**2+(y-b)**2<(r+c+.9)**2 for a,b,c in taken):return
        taken.append((x,y,r))
        h=min(h*.52+1.1,1.46+(y-15)*rng.uniform(.135,.314))*(1+.29*min(1.,abs(x/y)))
        r*=.63 if y>41 else .615
        if x>0 and y<38:h*=.733
        base=rng.uniform(.4,.85)
        levels=[-33/h,0.,.28,.46,.58,.67,.76,.84,.9,.945,.971,.988,.998,1.]
        for j in range(2):
            for lo,hi,d,e,k,col in [(0.,.48,.92,.92,5,-37.2),(.48,.515,.92,.99,1,-35.1),
                (.515,.56,.99,1.,2,-35.95),(.56,pi-.19,1.,1.,17,-35.-base),
                (pi-.19,pi-.17,1.,.98,1,-35.2),(pi-.17,pi-.089,.98,.98,1,-37.4),(pi-.089,pi,1.,.92,2,-35.55)]:
                rows=[]
                for t in levels:
                    a=turn+j*pi+sign*max(0,t-.18)**1.85*1.84
                    R=r*sqrt(max(.00015,1.-max(t,0.)**3.1))
                    def point(f):
                        b=lo+(hi-lo)*f
                        return (x+R*(d+(e-d)*f)*cos(a+b),y+R*(d+(e-d)*f)*sin(a+b),h*t,r*(b+j*pi),t*h)
                    rows.append([point(i/k) for i in range(k+1)])
                surface(rows,(col,0,0))
    for args in [(-11,29,3.33,17,-1.7,1),(7,34,3.73,15,-2.14,-1),(-1.4,44,2.81,12,-1.81,1),
       (16,31,3.12,21,-2.2,1),(-15,39,3.06,21,-1.67,1),(-2.1,29,1.46,5.42,-1.88,-1)]:
        tower(*args)
    for j in range(345):
        x=rng.uniform(-85,85);y=rng.uniform(28,110)
        if len(taken)>103 or abs(x/y+.203)<.049:continue
        tower(x,y,rng.uniform(1.58,4.5),rng.uniform(6.,32.),-1.91-0.51*x/y,rng.choice([1,-1]))
    # Sparse transit silhouettes between the window and the far skyline.
    for x,y,z,d in [(-6.2,28.,3.32,.68),(-4.89,29.,3.48,.52),(5.64,29.9,3.965,.816)]:
        frame(x,y,-.069)
        box(0,0,z,.917*d,.351*d,.103*d,lead,.044,.014,2)
        box(-.033,0,z+.101*d,.562*d,.247*d,.092*d,tin,.036,.012,2)
        face(.021,.18*d,z+.023*d,.302*d,.035*d,soft)
        box(-.461*d,0,z+.019*d,.03*d,.307*d,.061*d,ice)
    frame()
    print(len(taken),'towers')
    export('02a','mrg_blds128','lts_bwall09',1095,479,(20,20,0))
if __name__=='__main__':sky()

# Dead diffusers in the vacant suite. Keep the skyline's lights.
soft,hot=alloy('524c47'),finish('796f65')


def roundrect(x,d,z,w,h,r,N=16):
    return [world(x+i*(w*.5-r)+r*cos(t),d,z+j*(h*.5-r)+r*sin(t)) for i,j,a in
        [(1,1,0),(-1,1,1),(-1,-1,2),(1,-1,3)] for t in np.linspace(a*pi/2,(a+1)*pi/2,N+1)]
def rim(x,z,parts):
    last=None
    for w,h,r,d,c in parts:
        row=roundrect(x,d,z,w,h,r)
        if last:
            for k in range(len(row)):quad(last[k-1],last[k],row[k],row[k-1],c)
        last=row
def shell():
    frame(0,14.33)
    # Window reveal, dark compression gaskets, brass and luminous lip.
    rim(0,2.31,[(24.,7.15,.06,.17,None),(12.6,4.46,1.48,.17,stone),
        (12.52,4.38,1.44,.175,bronze),(12.44,4.30,1.40,.209,ash),
        (12.31,4.17,1.35,.257,plaster),(12.22,4.08,1.30,.267,plaster),
        (11.86,3.72,1.16,.267,stone),(11.8,3.66,1.13,.255,tin),
        (11.68,3.54,1.07,.216,clay),(11.52,3.38,.99,.117,ash),
        (11.47,3.33,.965,.03,bronze),(11.41,3.27,.935,-.021,black),
        (11.365,3.225,.913,-.035,teal),(11.274,3.134,.86,-.066,tin),
        (11.22,3.08,.85,-.115,black),(11.2,3.06,.84,-.416,bronze),
        (11.15,3.01,.82,-.445,gold),(11.1,2.96,.8,-.477,lead)])
    for x in [-4,4]:
        box(x,-.445,.77,.078,.075,3.1,bronze,.035,.016)
        box(x,-.40,.78,.028,.032,3.06,pearl)
    for i in [-1,1]:
        box(i*3.47,.325,.094,2.59,.17,.297,lead,.05,.012)
        face(i*3.47,.415,.13,2.47,.178,black)
        for j in range(36):face(i*3.47+(j-17.5)*.068,.423,.13,.016,.178,tin)
        box(i*5.14,.53,.07,.51,.34,.31,bronze,.09,.018)
        face(i*5.14,.705,.224,.327,.055,hot)


    # A barrel-vault ceiling with successive recessed cove reveals.
    # Full side wall begins beyond the old sleeping and equipment recesses.
    frame()
    box(0,-7.26,5.08,10.15,14.42,.24,stone)
    for s in (-1,1):
        box(11.63 if s==1 else -10.15,-7.14,-.18,.31,14.36,5.56,clay)
        box(s*9.61,-7.26,2.94,5.25,14.,.35,clay)
        box(s*9.62,-7.31,3.12,5.1,14.26,2.14,stone)
        for y in [.94,3.62,7.01,10.42,13.64]:
            box(s*8.51,-y,.006,2.44,.173,3.15,ash,.059,.02)
            box(s*7.38,-y,.013,.19,.226,2.95,tin,.06,.02)
        def wall(u,r,t):return (s*(4.95+r*cos(t)),u,2.81+2.27*sin(t))
        for k in range(9):
            l=.56+k*1.523;r=l+1.525
            for a,b,rad,mat in [(.0,.182,2.4,ash),(.182,.211,2.43,soft),(.211,.247,2.41,bronze),(.247,.86,2.4,stone),
                                (.86,.891,2.406,lead),(.891,1.265,2.4,clay),(1.265,1.28,2.4,bronze),(1.28,pi/2,2.4,stone)]:
                surface([[wall(u,rad,t) for u in [l,r][::-s]] for t in np.linspace(a,b,8)],mat)
        box(s*5.21,-7.3,3.054,.64,14.05,.116,lead,.03,.014)
        box(s*5.18,-7.3,3.02,.127,14.,.056,soft)
        box(s*5.53,-7.3,2.879,.26,14.28,.23,ash,.046,.043)
        box(s*6.43,-7.3,2.968,1.69,14.1,.25,stone)
        box(s*5.79,-7.24,2.917,.076,14.,.061,hot)
    # Original airlock opening
    frame(0,.64,pi)
    box(0,.0,2.66,22,.24,3.1,clay)
    for s in [-1,1]:
        box(s*6.99,0,-.1,9.1,.24,3.04,stone)
        box(s*4.75,.18,.12,3.91,.165,2.83,clay,.063,.017)
    arch(0,.255,0,5.12,2.95,.28,.42,ash)
    arch(0,.469,0,4.96,2.83,.04,.062,soft)
    # Tiled floor. Narrow dark borders separate the centre and work areas.
    frame()
    box(0,-7.3,-.18,23.6,14.25,.153,lead)
    for i in range(-7,9):
        for j in range(11):
            col=rng.choice(['837574','776f70','857975','847672','756969'])
            box(1.36*i,-(.75+(j+.5)*1.24),-.056,1.354,1.234,.063,finish(col,13),.013,.006,2)
    for s in [-1,1]:
        box(s*4.75,-7.35,.008,.159,13.24,.004,lead)
        for i in [-1,1]:
            box(s*4.75+i*.091,-7.35,.009,.009,13.24,.004,gold)
        for j in range(82):
            box(s*4.75,-.928-j*.157,.012,.122,.067,.003,black)




def pillow(pos,y,z,w,h,bump,material):
    def point(a,b):
        dip=(1-abs(a)**2.9)*(1-abs(b)**2.9)
        return world(pos+.5*w*a*(1-.097*b*b),y+.5*h*b*(1-.07*a*a),z+bump*dip**.42+.008*sin(a*23+b*11)*b**4)
    surface([[point(a,b) for a in np.linspace(-1,1,36)] for b in np.linspace(1,-1,25)],material)
def bunks():
    for j,mid in enumerate((5.33,8.74)):
        frame(11.42,mid,-pi/2)
        cover=cloth("585568")
        box(0,0,.008,3.38,.21,3.1,ash)
        box(0,1.,2.41,3.39,1.91,.67,stone,.16,.043,7)
        box(0,.91,.02,3.34,1.82,.36,ash,.175,.049,6)
        for side in [-1,1]:
            box(side*1.43,.92,.23,.47,1.88,2.62,clay,.12,.039,5)
            box(side*1.43,1.86,.56,.325,.08,1.34,bronze,.034,.018)
            for k in range(14):
                face(side*1.43,1.907,.65+.084*k,.234,.034,lead if k%6 else soft)
        arch(0,1.759,.04,3.35,2.802,.174,.40,clay)
        arch(0,1.958,.04,3.108,2.646,.065,.044,tin)
        box(0,.2,1.78,2.44,.34,.46,lead,.067,.026)
        for t in range(4):
            u=(t-1.5)*.563
            box(u,.367,1.811,.531,.102,.351,clay,.043,.017)
            face(u,.422,1.91,.194,.022,gold)
        box(0,.475,1.738,2.21,.235,.042,soft if j else lit("ffbc61"))
        box(0,.792,2.327,1.24,.32,.035,hot)
        if not j:light(10.61,mid,1.65,2.08,(.87,.46,.22))
        box(0,.211,.92,1.86,.34,.71,hide('733e2f'),.07,.043)
        for k in range(2):
            box((k-.5)*1.141,1.754,.124,1.09,.28,.261,bronze,.056,.022)
            face((k-.5)*1.141,1.898,.246,.334,.043,black)
        frame(9.32,[5.309,8.877][j],pi)
        box(.044,0,.013,3.41,1.86,.488,lead,.151,.064,6)
        box(.047,0,.454,3.46,1.917,.077,bronze,.15,.021,6)
        box(.08,0,.526,3.46,1.884,.215,cloth("ab9b89"),.139,.088,7)
        if j:
            for t in range(11):
                box(-1.41+t*.297,0,.738,.012,1.727,.004,cloth('786959'))
        else:
            frame(9.32,5.309,.17+pi)
            pillow(-1.07,.077,.727,.739,1.43,.239,cloth("c0ad98"))
        frame(7.543,[5.309,8.877][j],-pi/2)
        for k in [-1,1]:
            box(k*.443,.004,.135,.847,.108,.278,ash,.035,.018)
            face(k*.443,.061,.235,.324,.045,black)
            face(k*.443,.063,.261,.26,.009,gold)
        face(0,.049,.067,1.44,.022,soft)
        if j:continue
        frame(9.32,[5.309,8.877][j],pi)
        # Fold the quilt down the front of the mattress with a round hem.
        def drape(a,t):
            end=max(0.,a-.903)
            u=-.548+2.47*min(a,.903)+.181*sin(end*15.85)+.116*sin(6*t+a*2)*(1.-a)
            folds=.061*sin(13*a+3*t)+.03*cos(26*a+7*t)+.018*sin(32*a-5*t)+.007*cos(70*a-9*t)
            ridge=.174*exp(-((a-.084-.064*sin(7*t))/.068)**2)
            edge=max(0,t-1)
            y=-.945+1.88*min(t,1.)+.126*sin(min(edge*8,1.57))+folds*edge*.9
            z=.852+folds+ridge-.42*edge**1.45-.69*edge-.296*(end/.097)**1.95
            return world(u,y,z)
        aa=np.linspace(0,1,69)
        surface([[drape(a,t) for a in aa] for t in np.linspace(1.37,.012,51)],cover)
        for k in [1.31,1.335]:
            surface([[np.array(drape(a,t))+[ -.004,0,.001] for a in aa] for t in [k+.008,k]],cloth('be9375'))
        for a in [.927,.947,.953]:
            surface([[(np.array(drape(u,t))+[-.003,0,.004]) for u in [a,a+.0045]] for t in np.linspace(1.368,.012,49)],cloth('cd996b'))
        for a in [0.,1.]:
            for t in np.linspace(.015,1.355,45):
                a0=drape(a,t);a1=drape(a,t+.031)
                quad(a0,a1,(*a1[:2],min(.715,a1[2]-.022)),(*a0[:2],min(.715,a0[2]-.022)),cover,True)
        # A folded edge drops over the room-facing side.
        surface([[np.array(drape(a,.012))+[.0,-f*.079,-f*f*.27] for a in aa[::-1]] for f in np.linspace(0,1,12)],cover)
        frame(11.42,mid,-pi/2)
        # Vent and a small charging station on the back wall.
        box(.32,.135,.78,1.27,.086,.69,bronze,.033,.01)
        for k in range(13):face(.32,.181,.845+k*.041,1.073,.017,black)
        for k in range(3):face(-.84+k*.114,.114,1.471,.059,.049,teal if k==1 else amber)




def table(x,y):
    frame(x,y)
    for z,r,h,c in [(.009,.615,.082,lead),(.09,.556,.052,bronze),(.14,.402,.51,tin),(.201,.414,.036,black),
            (.542,.425,.037,gold),(.57,.68,.046,lead),(.61,1.12,.078,bronze),(.671,1.245,.029,gold),
            (.7,1.249,.062,ash),(.761,1.24,.017,bronze),(.777,1.223,.013,gold),(.789,1.201,.011,clay),
            (.799,1.061,.004,bronze),(.803,1.052,.003,ash)]:
        drum(0,0,z,r,h,c,72)
    for i in range(32):
        a=tau*i/32
        drum(.405*cos(a),.405*sin(a),.25,.011,.275,soft if i%8 in [0,1,2] else bronze,7)
    if x<0:
        frame(x+.32,y+.21,.34)
        box(0,0,.806,.693,.417,.213,ash,.032,.012)
        box(0,0,1.019,.714,.439,.047,bronze,.032,.012)
        return
    # Ease the hanging folds out from the rolled rim of the dust cover.
    def fold(a,t):
        fluting=sin(19*a+.7*t)+.42*sin(31*a-t)+.22*sin(54*a)
        if t<=0:
            r=1.266*(1+t)
            z=.824+.003*sin(12*r*cos(a)+3*r*sin(a))+.008*(1+t)**6*abs(fluting)
        else:
            r=1.266+.039*sin(min(1.,t*6)*pi/2)+t*(.12+.071*fluting)
            z=.824+.008*abs(fluting)-(.523+.146*sin(a)+.061*cos(5*a)+.034*sin(13*a))*t
        return (x+r*cos(a),y+r*sin(a),z)
    rings=[*np.linspace(-.999,0,14),*np.linspace(.025,.89,13),.91,.928,.943,.955,1.]
    rows=[[fold(a,t) for a in np.linspace(tau,0,193)] for t in rings]
    for k in range(1,len(rows)):
        surface(rows[k-1:k+1],cloth('786e67' if k in (28,30) else 'b6ab9b'))




def chair(x,y,a):
    # Splayed club chairs with an upholstered curved back.
    frame(x,y,a)
    drum(0,0,.008,.56,.13,lead,36)
    drum(0,0,.131,.575,.027,gold,36)
    ox=hide('4a3335')
    leather=hide('694b47')
    box(0,0,.154,1.35,1.22,.21,ox,.354,.064,7)
    box(0,.116,.32,1.059,1.019,.204,leather,.213,.089,6)
    box(0,.117,.429,1.067,1.03,.014,hide('cc9164'),.195,.005,6)
    def wrap(a,r,z):
        return world((r+.011*z)*sin(a),.069-(r+.054*z)*cos(a),
            .19+z*(.47+.51*(.5+.5*cos(a*1.65))))
    for z,w,c in [(.0,.21,ox),(.21,.237,bronze),(.237,.97,ox),(.97,1.,leather)]:
        surface([[wrap(a,.704,t) for a in np.linspace(1.955,-1.955,61)] for t in [z,w]],c)
    for l in range(13):
        angles=np.linspace((l-6.5)*.3,(l-5.5)*.3,9)
        rows=[]
        for r,z in [(.692,0),(.517,.08),(.495,.5),(.504,.916),(.52,.965),(.549,.996),(.628,1.012),(.667,1.007),(.705,1.),(.706,.98)]:
            rows.append([wrap(a,r+.03*cos(pi*k/4),z-.008*cos(pi*k/4)) for k,a in enumerate(angles)])
        surface(rows,leather if l%3 else ox)
    for a in [-1.95,1.95]:
        quad(wrap(a,.5,0),wrap(a,.71,0),wrap(a,.71,1),wrap(a,.5,1),ox,True)


def ceiling():
    frame(0,8.1)
    for z,r,h,mat in [(4.953,2.98,.145,ash),(4.918,2.881,.036,gold),(4.864,2.819,.06,clay),
                       (4.851,2.58,.027,soft),(4.758,2.532,.105,bronze),(4.723,2.39,.041,lead),
                       (4.718,2.27,.014,gold),(4.708,2.24,.012,ash),(4.688,1.99,.027,bronze),
                       (4.68,1.854,.011,hot),(4.644,1.773,.039,clay),(4.612,1.35,.044,gold),
                       (4.609,1.28,.016,lead),(4.566,1.021,.048,ash),(4.54,.69,.028,bronze),
                       (4.534,.58,.015,soft)]:
        drum(0,0,z,r,h,mat,88)


    for i in range(24):
        a=tau*i/24
        frame(2.129*cos(a),8.1+2.129*sin(a),a)
        box(0,0,4.698,.206,.036,.018,hot if i%3==1 else tin)
    frame()
    for s in [-1,1]:
        box(s*4.3,-7.2,4.957,.12,14.01,.136,lead)
        box(s*4.29,-7.2,4.95,.037,13.978,.01,soft)
        for j in range(9):
            box(s*3.71,-(1.475+j*1.5),5.012,.91,1.482,.072,ash,.069,.02)
            for i in range(11):
                box(s*3.704,-(.886+i*.118+j*1.5),5.006,.714,.046,.01,lead)
        for j in [1.64,6.93,12.94]:
            box(s*5.42,-j,2.884,.161,.58,.17,bronze,.044,.013)
            box(s*5.42,-j,2.878,.091,.454,.011,hot)


        for j in [1.12,6.95,13.93]:
            def rib(t,y,r):return (s*(4.95+r*cos(t)),y,2.81+r*.945*sin(t))
            ts=np.linspace(.078,pi/2,31)
            for r1,d1,r2,d2,c in [(2.41,-.14,2.32,-.14,lead),(2.32,-.14,2.295,-.11,bronze),(2.295,-.11,2.295,.11,clay),
                               (2.295,.11,2.32,.14,gold),(2.32,.14,2.41,.14,lead)]:
                surface([[rib(t,j+d,r) for t in ts[::s]] for r,d in [(r1,d1),(r2,d2)]],c)



def components(u,d,z,k):
    # Stacked power cells with an illuminated charge gauge.
    c=[tin,bronze,red,blue,pearl][k%5]
    h=.154+.054*(k%4)
    for r,o,v,m in [(.116,0,.034,lead),(.106,.032,h,c),(.11,h+.031,.022,bronze),
                (.089,h+.052,.017,tin),(.052,h+.068,.036,lead),(.104,h*.7,.023,gold)]:
        drum(u,d,z+o,r,v,m,14)
    for j in range(3):
        face(u,d+.108,z+.054+.026*j,.051,.012,teal if (j+k)%4==0 else black)
def crate(u,d,z,w,c):
    box(u,d,z,w,.404,.281,c,.043,.014,2)
    box(u,d,z+.228,w+.012,.421,.044,lead,.026,.008,2)
    for k in [-1,1]:
        box(u+w*.31*k,d,z+.019,.054,.427,.274,tin)
    face(u,d+.207,z+.103,.209,.077,black)
    face(u,d+.209,z+.112,.149,.048,gold)
def workshop(v,j):
    frame(-10.,v,pi/2)
    box(0,.35,.018,3.26,.75,2.943,ash)
    box(0,.931,.023,3.208,.54,.887,lead,.04,.017)
    for col in range(4):
        x=(col-1.5)*.773
        for row in range(3):
            z=.126+.241*row
            box(x,1.231,z,.752,.114,.223,blue if j==0 else clay,.034,.01,2)
            face(x,1.294,z+.093,.27,.046,black)
            face(x,1.296,z+.122,.229,.014,gold)
            face(x-.295,1.294,z+.133,.042,.033,amber if row==col else tin)
    box(0,1.091,.845,3.29,.808,.09,bronze,.08,.019)
    box(0,1.101,.935,3.31,.82,.032,tin,.06,.012)
    box(0,1.4,.069,3.06,.025,.021,soft)
    box(0,1.011,2.115,3.26,.628,.071,bronze,.05,.01)
    box(0,1.20,2.084,2.741,.138,.031,hot)
    box(0,.999,2.639,3.27,.613,.253,clay,.06,.017)
    arch(0,1.42,.02,3.233,2.887,.145,.193,ash)
    arch(0,1.519,.02,3.106,2.816,.042,.017,gold)
    for u in [-1.421,1.421]:face(u,1.466,1.151,.023,.73,soft)
    if j:
        box(.133,.804,1.205,2.073,.129,.776,lead,.027,.006)
        for i in range(12):
            box(-.714+i*.157,.903,1.803,.087,.073,.055,bronze)
        crate(-.949,1.036,2.187,.858,ash)
    else:
        for row in range(2):
            box(.19,1.015,1.292+.401*row,2.165,.53,.057,bronze)
        crate(.74,1.141,.967,.742,lead)


def locker(s,v,w,t):
    frame(s*8.975,v,-s*pi/2)
    box(0,-.538,.005,w,3.,3.001,ash)
    box(0,.973,.063,w-.108,.223,2.69,lead,.084,.032)
    for k in [-1,1]:
        x=k*(w*.239)
        box(x,1.077,.171,w*.458,.139,2.445,clay if t else ash,.046,.013)
        face(x,1.15,.356,w*.397,2.131,stone if t else clay)
        for row in range(7):
            face(x,1.155,2.047+row*.043,.548,.022,lead)
            face(x,1.155,.539+row*.043,.548,.022,ash)
        box(k*.118,1.197,1.088,.071,.104,.603,bronze,.02,.011)
        face(k*.118,1.25,1.167,.032,.384,teal if t else gold)
        face(x,1.156,1.68,.321,.211,bronze)
        for y in range(4):face(x,1.157,1.706+y*.048,.197-(y%2)*.071,.014,pearl)
    box(0,1.069,2.633,w-.151,.295,.208,ash,.023,.007)
    face(0,1.22,2.672,w*.65,.035,hot)



def dress():
    # A pair of shallow reading consoles share the footprint of the old bed terminals.
    for i,y in [(-1,5.309),(1,8.877)]:
        frame(8.64,y+i*1.184,-pi/2)
        box(0,0,.016,.491,2.427,.771,ash,.092,.04)
        box(0,.026,.777,.513,2.471,.057,bronze,.082,.017)
        box(0,.024,.835,.458,2.394,.031,tin,.048,.01)
        for k in range(6):
            face(0,1.216,.184+k*.055,.274,.022,lead)
        face(0,1.216,.608,.28,.077,black)
        face(0,1.219,.629,.16,.03,soft)
    # Leave the usable bench, screen and locker intact.
    frame(-.277,13.218)
    for i in [-1,1]:
        box(i*1.046,.031,.015,.294,1.167,.799,lead,.079,.031)
        box(i*1.046,.03,.803,.318,1.19,.072,bronze,.076,.023)
        face(i*1.046,.618,.103,.181,.609,tin)
        face(i*1.046,.62,.18,.081,.457,black)
        for j in range(11):face(i*1.046,.622,.207+j*.038,.06,.019,soft if j<4 else bronze)
        components(i*1.046,-.326,.875,3-i)
    light(-.32,12.35,1.49,2.104,(.26,.59,.7))
    # Inside of entry. A ribbed return at the airlock, utility panels and light boxes.
    frame(0,.64,pi)
    for i in [-1,1]:
        arch(4.72*i,.299,.001,3.838,2.889,.159,.128,ash)
        for k in range(3):
            x=i*(3.69+1.028*k)
            box(x,.337,.226,.983,.109,2.184,ash,.05,.018)
            face(x,.395,.339,.823,1.994,clay)
            for j in range(11):
                face(x,.399,.464+j*.049,.666,.022,lead)
            face(x,.4,1.834,.527,.046,bronze)
            face(x,.4,1.895,.387,.029,tin)
        box(2.693*i,.382,.138,.347,.182,2.622,bronze,.061,.016)
        face(2.693*i,.477,.431,.172,1.935,black)
        face(2.693*i,.479,.517,.082,1.756,soft)


    box(0,.207,3.044,9.62,.26,1.978,ash)
    for i in range(17):
        x=(i-8)*.533
        box(x,.363,3.285,.492,.11,1.44,clay,.031,.009)
        for j in range(12):face(x,.423,3.417+j*.098,.369,.052,lead)
    box(0,.638,2.968,9.69,1.045,.305,stone,.14,.055)
    box(0,.809,2.934,7.581,.175,.046,hot)
    for i in [-1,1]:
        for y in [.94,3.62,7.01,10.42,13.64]:
            frame(i*7.28,y,-i*pi/2)
            box(0,.004,.028,.291,.137,2.857,bronze,.048,.014)
            face(0,.075,.181,.17,2.411,lead)
            face(0,.077,.482,.046,1.827,soft)
            for z in [.214,2.45]:
                face(0,.077,z,.087,.072,gold)
        frame(0,14.33)
        box(6.42*i,.364,.027,.562,.325,2.936,clay,.074,.023)
        face(6.42*i,.53,.347,.25,2.132,bronze)
        face(6.42*i,.534,.449,.079,1.946,soft)



def finishing():
    # Accessible workbench with inset channels. The original animated locker stands clear.
    frame(-.277,13.218)
    box(0,.534,.013,1.93,.251,.795,ash,.064,.019)
    box(0,.642,.032,1.907,.123,.109,bronze,.051,.023)
    box(0,.649,.741,1.958,.11,.088,tin,.032,.016)
    for g in range(3):
        u=(g-1)*.604
        box(u,.661,.176,.584,.075,.53,bronze,.031,.013)
        face(u,.704,.206,.526,.463,lead)
        for j in range(9):
            z=.227+j*.047
            box(u,.707,z,.451,.034,.023,tin,.009,.005,1)
            if g==1 and j in [3,4,5]:face(u,.708,z+.024,.318,.01,teal)
    face(0,.707,.084,1.536,.022,soft)
    for i,y in [(-1,5.309),(1,8.877)]:
        frame(8.715,y-i*1.149,-pi/2)
        box(0,0,.019,.465,2.666,.671,ash,.074,.032)
        box(0,0,.69,.481,2.702,.067,bronze,.063,.016)
        box(0,0,.758,.449,2.649,.026,tin,.044,.009)
        face(0,1.336,.152,.318,.398,lead)
        for k in range(7):face(0,1.339,.184+.045*k,.228,.021,bronze)
        face(0,1.338,.597,.198,.018,soft)
    # Faded sheets near the emptied shelving, clear of the walkway.
    for x,y,a in [(-7.52,6.1,.59),(-7.17,6.01,-.12),(-7.79,5.59,1.14),(-6.97,5.45,-.28)]:
        frame(x,y,a)
        box(0,0,.016,.217,.304,.002,cloth('ad9d86'))
        box(0,.108,.018,.168,.031,.001,ash)
        for j in range(6):
            box(0,.061-.022*j,.018,.154 if j!=5 else .081,.005,.001,clay)
if __name__=='__main__':
    shell()
    bunks()
    table(.01,8.10)
    table(-6.015,3.837)
    for args in [(-6.6,1.76,2.48),(-8.26,4.55,.34),(5.91,1.76,-1.12),(6.31,12.68,-.86)]:
        chair(*args)
    ceiling()
    workshop(5.307,0)
    workshop(8.732,1)
    for s in [1,-1]:
        locker(s,2.261,2.443,0)
        locker(s,12.051,3.07,1)
    dress()
    finishing()
    export('01a','mesh543','lts_nwall04i',64,32,(75,150,0))
    Path("pack/haven.json").write_text(json.dumps(lights,indent=1))
