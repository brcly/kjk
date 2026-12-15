"""Avenue. Dimensions and mesh coordinates use the game's Z-up space."""
from district import *
import district as shop
from math import radians
from spires import spire
# Keep the tower strips indexed until export to smooth the silhouettes.
batch=[]
def strip(rows,mat):
    a=np.array(rows)
    xyz=a[:,:,:3]
    du=np.gradient(xyz,axis=1)
    dv=np.gradient(xyz,axis=0)
    normal=np.cross(du,dv)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    attrs=np.concatenate([xyz,normal,np.full((*xyz.shape[:2],1),mat),a[:,:,3:]],axis=2)
    batch.append(np.stack([attrs[:-1,:-1],attrs[:-1,1:],attrs[1:,1:],attrs[:-1,:-1],attrs[1:,1:],attrs[1:,:-1]],axis=2).reshape(-1,3,9))

def export(room,anchor,tex,nv,nt,off,append=False):
    buf=np.concatenate(batch).astype('<f4')
    batch.clear()
    buf[:,:,:3]-=off
    target=Path('pack/m02ac_'+room+'.bin')
    hdr=struct.pack('<4s32s16sII',b'ARC1',anchor.encode(),tex.encode(),nv,nt*3)
    old=b''
    if append:
        prev=target.read_bytes()
        assert prev[:60]==hdr
        old=prev[64:]
    size=len(buf)+len(old)//108
    assert 0<size<200000 and np.isfinite(buf).all()
    target.write_bytes(hdr+struct.pack('<I',size)+old+buf.tobytes())
    print(target,size,'triangles')

# South's skyline keeps its original procedural sequence.
rng.seed(64)
centres=[]
def add(x,y,r,h,a=0,near=True):
    if any((x-X)**2+(y-Y)**2 < (r+R+3)**2 for X,Y,R in centres):return
    centres.append((x,y,r))
    spire(x,y,r,h,radians(a),near,strip,rng)

for args in [(1,25,13,68,14),(0,50,7,40,23),(-75,85,7,29,10),(-107,106,11,52,19),(-6,73,10.5,49,4),(11,126,11.4,49,-23),
    (13,165,15,78,-21),(-43,57,12,77,3),(-53,113,8,44,-13),(-33,150,11,49,-7),
    (301,51,14,68,-16),(292,135,13,72,4),(319,88,9,51,2),(339,113,13,83,-3),
    (155,191,11,62,72),(192,179,9,47,74),(94,176,12,69,81),(77,9,11,60,78)]:
    add(*args)
for _ in range(205):
    x=rng.uniform(-196,-36); y=rng.uniform(-82,275)
    if abs((y-105)/(89-x)+.068)<.075:continue
    add(x,y,rng.uniform(5,12),rng.uniform(22,86),rng.randrange(-50,40),False)
for _ in range(150):
    x,y=rng.choice([(rng.uniform(295,460),rng.uniform(-33,244)),(rng.uniform(-30,292),rng.uniform(195,320)),(rng.uniform(-16,303),rng.uniform(-161,-53))])
    if len(centres)<154:add(x,y,rng.uniform(6,16),rng.uniform(27,102),rng.randrange(181),False)
print(len(centres),'spires')
export('02q','hbuild438','lts_bwall09',782,344,(0,60,0))

# Extruded vaults above the public walkway. Spring points are over
# the counters and the parapet, away from the movement lanes.
def arcade(x,y,s,w,n,high=3.19):
    group(x,y,s)
    fn=shop.world
    l,r=-w/2,w/2
    start=high+.51
    def vault(a,b,radius,col,begin=0,end=pi/2,steps=36):
        def loc(t,u):
            d=-.84+radius*cos(t)
            z=start+radius*sin(t)
            return (*fn(u,d,z),u+17,radius*t+2)
        strip([[loc(t,u) for u in (a,b)] for t in np.linspace(begin,end,steps+1)],col)
    # Solid backing for the recessed galleries
    box(0,-1.68,.01,w,.80,high+2.48,frame,.29,.04,7)
    box(0,.12,high,w,3.96,.51,frame,.20,.045,7)
    box(0,.18,high+.054,w+.045,3.99,.049,brushed,.22,.01,7)
    box(0,1.89,high+.156,w-.08,.51,.291,black,.08,.024)
    count=int(w/.365)
    for i in range(count):
        u=l+(i+.5)*w/count
        face(u,2.151,high+.2,w/count-.054,.18,led("c3f0bc"))
    box(0,2.115,high+.46,w-.13,.18,.079,rim,.03,.009)
    # Barrel vault and glazed inset with inclined dark fins.
    vault(l,r,2.855,-11.39)
    for j in range(n):
        a=l+j*w/n+.11;b=l+(j+1)*w/n-.11
        vault(a,b,2.946,-11.77,0,.565)
        vault(a,b,2.946,-11.73,1.006,pi/2)
        vault(a,b,2.875,-11.02,.565,1.006)
        for t in [.035,.107,.54,.555,1.006,1.027,1.427]:
            vault(a,b,2.96,-11.19,t,t+.009,2)
        def roof(t,rho,u):
            return fn(u,-.84+rho*cos(t),start+rho*sin(t))
        for t in [.565,1.006]:
            quad(roof(t,2.85,a),roof(t,3.,a),roof(t,3.,b),roof(t,2.85,b),brushed,True)
        for u in np.arange(a+.05,b-.05,.149):
            aa=.567;bb=1.009
            for k in range(10):
                q=aa+(bb-aa)*k/10;q2=q+(bb-aa)/10
                quad(roof(q,2.996,u),roof(q,2.996,u+.037),roof(q2,2.996,u+.037),roof(q2,2.996,u),iron)
                quad(roof(q,2.87,u-.023),roof(q,2.996,u),roof(q2,2.996,u),roof(q2,2.87,u-.023),black,True)
        # Internal ceiling and recessed brass uplights
        box((a+b)/2,.18,high-.045,b-a-.15,3.29,.049,shade,.12,.01,4)
        box((a+b)/2,1.66,high-.07,b-a-.58,.117,.04,soft,.034,.01)
    for u in np.linspace(l,r,n+1):
        vault(u-.113,u+.113,3.07,-11.54)
        for v in [u-.113,u+.113]:
            for k in range(32):
                t=k*pi/64
                quad(roof(t,2.84,v),roof(t,3.07,v),roof(t+pi/64,3.07,v),roof(t+pi/64,2.84,v),frame,True)
    for u in (l,r):
        for t in np.arange(0,32):
            quad(fn(u,-.84,start),roof(t*pi/64,2.87,u),roof((t+1)*pi/64,2.87,u),fn(u,-.84,start),frame,True)
        box(u,-1.33,0,.43,.7,start+.013,brushed,.13,.03,7)
        # Radius at the junction between the canopy and back wall.
        # Keep the legs inside the planter line at pavement level.
        box(u,-.97,0,.49,.72,high,brushed,.17,.042,7)
        face(u,-.605,.29,.096,1.94,teal)
        for i in range(23):
            def abut(i,e):
                angle=i*pi/46
                return fn(u+e,.96-1.57*cos(angle),high-1.57+1.57*sin(angle))
            quad(abut(i,-.245),abut(i,.245),abut(i+1,.245),abut(i+1,-.245),brushed,True)
            for e in [-.245,.245]:
                quad(abut(i,e),abut(i+1,e),fn(u+e,-.62,high),fn(u+e,-.62,high),brushed,True)
    # Rounded piers and the continuous back wall
    for j in range(n):
        u=l+(j+.5)*w/n
        box(u,-1.22,.18,w/n-.21,.22,high-.1,blue,.08,.036)
        arch(u,-1.055,.04,w/n-.16,high-.09,.147,.33,brushed)
        arch(u,-.883,.05,w/n-.37,high-.22,.032,.025,teal)
        for k in range(5):
            face(u,-1.095,1.22+.34*k,w/n-.62,.013,iron)
        box(u,-1.029,2.48,w/n-.83,.31,.146,shade,.053,.02)
        face(u,-.862,2.515,w/n-1.04,.036,soft)
        # Recessed domestic showcases, with storage and ceramic vessels.
        if n==3 and ((x<90 and j==2) or (x>90 and j==0)):
            width=w/n-1.45
            box(u,-1.043,1.35,width,.105,1.06,bronze,.046,.028)
            face(u,-.982,1.42,width-.115,.923,glass("341d1a"))
            for layer in range(2):
                z=1.423+layer*.47
                box(u,-.87,z,width-.1,.31,.042,brass,.018,.006)
                face(u,-.709,z+.016,width-.23,.014,soft)
                for k in range(12):
                    pos=u+(k-5.5)*(width-.31)/12
                    colour=rng.choice([ochre,copper,brass,patina,buff,iron])
                    height=rng.uniform(.12,.345)
                    if (k+layer)%4==0:
                        box(pos,-.85,z+.042,.195,.18,height,colour,.02,.008)
                        face(pos,-.754,z+.094,.103,.022,brass)
                    else:
                        drum(pos,-.852,z+.042,.082,height*.76,colour,12)
                        drum(pos,-.852,z+.042+height*.76,.044,height*.24,brass,12)
                box(u,-.805,z+.414,width-.25,.098,.019,soft)
            for dx in [-.49,-.17,.17,.49]:
                box(u+width*dx,-.69,1.382,.033,.055,.991,brushed)
        for sign in (-1,1):
            col=u+sign*(w/n*.5-.49)
            box(col,-1.07,1.22,.18,.15,.92,frame,.046,.014)
            face(col,-.989,1.29,.081,.78,soft)

def join(room,anchor,off):
    f=Path('pack/m02ac_'+room+'.bin')
    prefix=f.read_bytes()
    save(room,anchor,'lts_floor01',64,32,off)
    new=f.read_bytes()
    assert prefix[:60]==new[:60]
    f.write_bytes(prefix[:60]+struct.pack('<I',(len(prefix)+len(new)-128)//108)+prefix[64:]+new[64:])
    export(room,anchor,'lts_floor01',64,32,off,True)

arcade(77.81,110.86,1,14.78,3)
arcade(78.25,84.05,-1,6.35,2)
join('02b','plane10',(52.5,90,0))
arcade(107.36,110.87,1,15.72,3)
arcade(105.37,84.12,-1,6.35,2)
join('02c','plane07',(120,120,0))

# New walls occupy the strip immediately behind the existing stalls.
for x,y,s,w in [(77.81,110.86,1,14.78),(78.25,84.05,-1,6.35),(107.36,110.87,1,15.72),(105.37,84.12,-1,6.35)]:
    group(x,y,s)
    solid(0,-1.4,w,.99,3.15)
    for u in [-w/2,w/2]:solid(u,-1.,.48,.74,3.15)
Path('pack/furniture.clip').write_text('\n'.join(clips)+'\n')
