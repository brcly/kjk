"""Upper City South. New landmark, south frontage and galleries."""
from portals import *
import cantina
import arena
import lower
import javyar
import flats
import upper
import frontage
import waterworks
import outcasts
import clubhouses
import command
import estate
import raceway
import endardeck
from crest import clerestory, fanlights, shoulder, vault
from math import tau
from pathlib import Path
import numpy as np

def pack_room(room,anchor,nv,nt,off,append=False):
    file=Path("pack/m02ac_"+room+".bin")
    previous=file.read_bytes() if append else None
    save(room,anchor,'lts_floor01',nv,nt,off)
    if previous:
        data=file.read_bytes()
        assert previous[:60]==data[:60]
        count=(len(previous)+len(data)-128)//108
        file.write_bytes(data[:60]+struct.pack('<I',count)+previous[64:]+data[64:])
    if batch:export(room,anchor,'lts_floor01',nv,nt,off,True)

def fountain(x,y,phase):
    group(x,y)
    def radial(a,d,z):
        return x+d*cos(a),y+d*sin(a),z
    def turn(rz,n=128):
        for (r0,h0,_),(r,h,c) in zip(rz,rz[1:]):
            if isinstance(c,tuple):
                sweep(radial,0,tau,[(r0,h0,None),(r,h,c)],n)
            else:
                strip([[(*radial(a,d,z),a*3,z) for a in np.linspace(0,tau,n+1)]
                    for d,z in [(r0,h0),(r,h)]],c)
    # The polished rim follows the old collision profile. A shallow recessed
    # light is tucked under the elliptical lip all the way around.
    turn([(4.39,-.06,None),(4.39,.083,shadow),(4.38,.105,brass),(4.38,.177,teal),
        (4.45,.192,iron),(4.5,.225,slate),(4.50,.277,slate),(4.46,.331,porcelain),
        (4.39,.355,oxide),(4.30,.391,shadow),(4.08,.52,slate),
        (3.96,.58,oxide),(3.915,.58,brass),(3.857,.639,shadow),(3.784,.674,oxide),
        (3.69,.69,porcelain),(3.64,.725,brass),(3.53,.744,porcelain),
        (3.15,.744,porcelain),(3.086,.706,brass),(3.055,.654,slate),(3.055,.611,soft),
        (3.055,.368,shadow),(3.08,.342,slate),(.01,.342,-15.4)],156)
    for i in range(48):
        a=tau*i/48
        sweep(radial,a,a+.0029,[(4.47,.339,None),(3.971,.59,iron),(3.57,.756,iron),(3.12,.756,iron)])
        sweep(radial,a+.018,a+.112,[(4.45,.35,None),(4.30,.407,bronze),(4.20,.47,brass),(4.18,.481,seal)],4)
        if i%3==0:
            sweep(radial,a+.022,a+.096,[(4.415,.372,None),(4.33,.412,soft)],3)
    # Circular weir with a sheet of water and a recessed central emitter.
    turn([(1.36,.254,None),(1.36,.405,bronze),(1.30,.45,slate),(1.30,.58,oxide),
          (1.21,.607,teal),(.977,.685,shadow),(.86,.80,slate),(.78,1.10,oxide),
          (1.16,1.28,bronze),(1.28,1.37,brass),(1.28,1.46,teal),(.045,1.46,-15.6)],96)
    turn([(1.335,.35,None),(1.321,.77,-17.2),(1.306,1.27,-17.2),(1.29,1.411,-17.2),
          (1.262,1.455,-17.2),(1.17,1.48,-17.2)],96)
    for i in range(16):
        a=i*tau/16+phase
        X,Y,_=radial(a,1.,0)
        dx,dy=X-x,Y-y
        # Constant radial speed and uniform gravity give a parabolic jet.
        # Parameter t is the fraction of its flight from nozzle to pool.
        h0=1.48; speed=2.86 if i%2==0 else 2.17
        flight=(speed+sqrt(speed**2+2*9.81*(h0-.335)))/9.81
        v=(2.91-1.102)/flight
        rows=[]
        for t in np.linspace(0,flight,30):
            distance=1.102+v*t
            z=h0+speed*t-4.905*t*t
            slope=(speed-9.81*t)/v
            k=1/sqrt(1+slope*slope)
            width=.025*sqrt(k)
            def vertex(phi):
                r=distance+width*cos(phi)*slope*k
                w=width*sin(phi)
                return (x+dx*r-dy*w,y+dy*r+dx*w,z-width*cos(phi)*k,phi*.042+a,-t*3.75)
            rows.append([vertex(phi) for phi in np.linspace(0,tau,9)])
        strip(rows,-17.3)
        drum(1.102*dx,-1.102*dy,1.463,.065,.048,brass)
        drum(1.102*dx,-1.102*dy,1.511,.04,.022,ice)
    drum(0,0,1.465,.41,.08,brass,64)
    drum(0,0,1.545,.346,.024,teal,64)
    drum(0,0,1.57,.245,.09,iron,64)
    drum(0,0,1.66,.177,.03,white,48)
    lights.append(dict(at=[x,y,2.1],colour=[.49,1.15,1.3],radius=5.3,rooms=True))
    for a in np.linspace(0,tau,4,endpoint=False):
        lights.append(dict(at=radial(a,3.75,.8),colour=[.52,.67,.76],radius=3.7,rooms=True))

fountain(90.,97.5,0.)
pack_room('02b','plane10',64,32,(52.5,90,0),True)
fountain(187.5,97.5,.18)
pack_room('02e','plane15',48,24,(202.5,97.5,0),True)

def south():
    # Re-use the gateway vocabulary facing south. Work in the western
    # portal's local frame, then rotate positions and normals together.
    terrace(90,145.54)
    spire_shell(90,143.4,14.2,19.32,86,0,0)
    for s in [-1,1]:
        spire_shell(90+s*24.05,145.42,14.8,14.2,49,s,1)
    start=len(quads)
    vestibule(90,123,0)
    # Retain the original illuminated signs above this particular door.
    quads[start:]=[q for q in quads[start:] if not (all(4.4<v[2]<10.25 and 127.08<v[1]<127.8 and abs(v[0]-90)<4.35 for v in q[:4]))]
    for q in quads:
        for i in range(4):
            a,b,c=q[i]
            q[i]=(180-a,154.5-b,c)
    for v in batch:
        v[:,:,0]=180-v[:,:,0]
        v[:,:,1]=154.5-v[:,:,1]
        v[:,:,3:5]*=-1
    save('02t','hbuild84','lts_bwall09',1232,552,(45,7.5,0))
    export('02t','hbuild84','lts_bwall09',1232,552,(45,7.5,0),True)
    for s in [-1,1]:
        lights.append(dict(at=[90+s*4.1,31.3,1.4],colour=[1.05,.63,.32],radius=4.8,rooms=True))
south()

def balustrade(x,y,angle,length,bays):
    # All projections sit inside the footprint of the existing parapet.
    def place(u,d,h):
        return x+u*cos(angle)+d*sin(angle),y+u*sin(angle)-d*cos(angle),h
    edge=length/2
    sweep(place,-edge,edge,[(-1.05,.49,None),(-1.08,.7,iron),(-1.01,.845,frame),
           (-.82,.89,brushed),(-.33,.89,brushed),(-.278,.858,rim),(-.21,.805,frame),
           (-.18,.778,bronze),(-.17,.727,iron),(-.17,.681,teal),(-.118,.647,brass),(-.063,.61,frame)])
    gap=length/bays
    for i in range(bays):
        k=-edge+(i+.5)*gap
        a=k-gap*.49;b=k+gap*.49
        block(place,a,b,.204,.444,-.015,.49,blue,1,iron)
        block(place,a+.07,b-.07,.54,.048,-.007,.12,bronze)
        block(place,k-.25,k+.25,.295,.152,.003,.087,seal)
        pane(place,k-.20,k+.20,.332,.074,.005,soft)
        for s in [-1,1]:
            block(place,k+s*.3-.014,k+s*.3+.014,.274,.201,.001,.046,brass)
        if i>0:
            block(place,a-.08,a+.08,.024,.918,-.005,1.13,alloy,1,frame)
            block(place,a-.053,a+.053,.075,.35,-.001,.076,seal)
            pane(place,a-.023,a+.023,.107,.272,.001,teal)
        for j in [-1,1]:
            u=k+j*gap*.26
            block(place,u-.33,u+.33,.894,.012,-.44,.20,iron)
            for t in range(9):
                v=u+(t-4)*.067
                block(place,v-.011,v+.011,.907,.015,-.46,.16,tin)
    for s in [-1,1]:
        block(place,s*edge-.06,s*edge+.06,.04,.872,-.05,1.01,alloy,1,frame)

balustrade(82.52,42.65,pi/2,20.25,6)
balustrade(97.48,42.65,-pi/2,20.25,6)
pack_room('02k','mesh176',64,32,(75,37.5,0))
balustrade(150,104.98,0,44.67,12)
balustrade(150,90.02,pi,44.67,12)
pack_room('02d','plane02',96,48,(142.5,112.5,0))

# Deep window bays and a rolling roof, shared by the north and south faces
# of the public passage. The underside stays above the original ceiling.
def gallery(x,y,s,width,count,tall=False):
    group(x,y,s)
    fn=art.world
    L,R=-width*.5,width*.5
    step=width/count
    base=3.9 if not tall else 4.63
    # Built-up cornice and under-lit soffit.
    box(0,-.67,base-.52,width,4.74,.59,frame,.225,.057,7)
    box(0,1.55,base-.363,width-.21,.31,.333,seal,.092,.025)
    box(0,1.63,base-.506,width-.16,.186,.062,brass,.042,.016)
    for col in range(count*16):
        u=L+(col+.5)*step/16
        face(u,1.715,base-.318,step/16-.06,.219,led("b2dcca"))
    for i in range(count):
        mid=L+(i+.5)*step
        box(mid,.41,base-.551,step-.36,1.56,.04,seal,.12,.009)
        box(mid,1.,base-.579,step-.77,.083,.046,soft,.034,.01)
        for k in [-1,1]:
            box(mid+.33*k*step,.21,base-.59,.47,.67,.068,brushed,.07,.016)
            box(mid+.33*k*step,.21,base-.627,.36,.56,.034,soft,.043,.006)
    # Continuous shoulder. Vary profile and depth at each change of material.
    if tall:
        pr=[(1.57,0,None),(1.67,.17,oxide),(1.67,.57,porcelain),
           (1.58,.76,slate),(.45,.87,shadow),(.45,3.53,litglass),
           (1.23,3.62,shadow),(1.34,3.83,oxide),(1.23,4.3,porcelain),
           (.99,4.72,oxide),(.56,5.18,slate),(.3,5.31,shadow),(.27,5.52,shadow),
           (-.14,5.96,oxide),(-1.4,7.21,porcelain),(-2.83,8.28,oxide),(-4.83,9.62,slate),
           (-6.54,10.18,shadow),(-8.77,10.64,oxide),(-12.1,10.89,slate)]
    else:
        pr=[(1.56,0,None),(1.64,.118,slate),(1.64,.297,oxide),(1.57,.424,porcelain),
            (1.43,.471,shadow),(1.21,.475,shadow),(1.21,1.951,litglass),
            (1.46,2.026,shadow),(1.48,2.224,slate),(1.43,2.491,oxide),(1.26,2.83,porcelain),
            (1.04,3.22,porcelain),(.55,3.71,oxide),(.27,3.92,slate),(-.05,4.04,shadow),
            (-.11,4.23,shadow),(-.44,4.45,oxide),(-1.73,4.88,porcelain),(-3.48,5.02,slate),(-5.35,4.99,slate)]
    for j in range(count):
        l=L+j*step;r=l+step
        for (d,h,_),(D,H,c) in zip(pr,pr[1:]):
            strip([[(*fn(u,v,base+z),u+43,z-(.87 if tall else .475)+.19) for u in [l,r]]
                    for v,z in [(d,h),(D,H)]],c)
        for f in np.linspace(l+.08,r-.08,6):
            if tall:
                block(fn,f-.047,f+.047,base+.76,2.86,.89,.55,bronze)
            else:
                block(fn,f-.036,f+.036,base+.45,1.56,1.389,.23,bronze)
    for j in range(count+1):
        u=L+j*step
        for (d,h,_),(D,H,c) in zip(pr,pr[1:]):
            for k in [-1,1]:
                U=u+k*.118
                off=-.14 if j not in [0,count] else -2.72
                quad(fn(U,d+off,base+h),fn(U,d+.12,base+h),fn(U,D+.12,base+H),fn(U,D+off,base+H),frame,True)
            quad(fn(u-.118,d+.12,base+h),fn(u+.118,d+.12,base+h),fn(u+.118,D+.12,base+H),fn(u-.118,D+.12,base+H),brushed)
    if not tall:return
    # Stock the display bays across the gap from the pedestrian bridge.
    for i in range(count):
        u=L+(i+.5)*step
        box(u,.02,.04,step,1.09,4.35,frame,.104,.016)
        box(u,.612,.21,step-.21,.18,3.76,glass("311e23"),.056,.017)
        arch(u,1.025,.04,step-.03,4.03,.31,.81,brushed)
        arch(u,1.447,.081,step-.41,3.787,.046,.046,teal if i%3!=1 else soft)
        box(u,1.01,.14,step-.46,.956,.64,frame,.094,.016)
        if i in (1,4):
            # Lounge behind the display glass. Curved banquette and a pair
            # of pendant lights reinforce the depth of the window recess.
            box(u,.90,.77,step-.71,.37,.88,ruby,.12,.04)
            box(u,1.09,.79,step-.78,.46,.18,bronze,.085,.036)
            for a in [u-1.25,u+1.25]:
                drum(a,1.18,.78,.066,.51,brass)
                drum(a,1.18,1.29,.36,.057,bronze,24)
                drum(a,1.18,1.35,.055,.19,soft)
                drum(a,1.04,2.64,.031,.91,bronze)
                drum(a,1.04,2.55,.33,.122,brass,24)
                drum(a,1.04,2.51,.28,.043,soft,24)
            for sign in [-1,1]:
                for k in range(5):
                    pos=u+sign*(2.02+k*.12)
                    box(pos,.875,1.71,.057,.13,1.33,soft if k%2 else brass,.019,.009)
        if i==3:
            # Small repair bay with wheel assemblies, motors and charging lights.
            for k in range(2):
                for j in range(4):
                    pos=u+(j-1.5)*1.14
                    h=.79+k*1.22
                    box(pos,1.02,h,1.11,.73,.08,brass)
                    box(pos,1.05,h+.18,.64,.53,.59,brushed if j%2 else ochre,.12,.071,4)
                    box(pos,1.05,h+.72,.78,.51,.28,alloy,.111,.055,5)
                    for s in [-1,1]:
                        box(pos+s*.299,1.09,h+.081,.127,.49,.26,seal,.054,.03)
                        face(pos+s*.231,1.329,h+.33,.06,.17,bronze)
                    face(pos,1.317,h+.8,.18,.11,ice)
                    for t in range(4):face(pos,1.325,h+.26+t*.064,.222,.025,iron)
        for k in (range(6) if i in (0,2,5) else []):
            box(u,1.04,.84+k*.51,step-.67,.66,.064,bronze,.027,.008)
            face(u,1.38,.849+k*.51,step-.75,.031,soft)
            for j in range(10):
                a=u+(j-4.5)*(step-.96)/10
                mat=rng.choice([ochre,patina,copper,bronze,iron,brass,buff])
                if (i+j+k)%3==0:
                    drum(a,1.13,.91+k*.51,.137,.31,mat,8)
                    drum(a,1.13,1.22+k*.51,.102,.062,brass,8)
                else:
                    box(a,1.06,.91+k*.51,.38,.34,rng.uniform(.21,.41),mat)
                    face(a,1.234,.99+k*.51,.175,.051,tin if j%4 else soft)
        for k in [-1,0,1]:
            box(u+k*(step-.67)*.25,1.417,.72,.055,.138,3.01,iron)

gallery(90,77.73,-1,21.77,3)
pack_room('02b','plane10',64,32,(52.5,90,0),True)
gallery(90,57.27,1,21.77,3)
pack_room('02k','mesh176',64,32,(75,37.5,0),True)

gallery(187.5,77.72,-1,21.69,3)
pack_room('02e','plane15',48,24,(202.5,97.5,0),True)
gallery(141,82.51,-1,38.48,6,True)
pack_room('02d','plane02',96,48,(142.5,112.5,0),True)

# A second recess under the canopy frames the offset passage. The returns
# sit over the existing jambs at x=88 and x=97.5.
def passage(y,s):
    group(92.75,y,s)
    arch(0,0.,.0,10.08,3.32,.265,.36,alloy)
    arch(0,.193,.04,9.84,3.214,.059,.053,teal)
    arch(0,.176,.05,10.015,3.281,.04,.042,brass)
    for j in [-1,1]:
        box(j*4.93,.172,.02,.193,.123,.52,seal,.056,.016)
        face(j*4.93,.24,.18,.096,.22,soft)
    for j in [-1,0,1]:
        box(j*2.9,.47,2.898,1.97,1.04,.095,brushed,.121,.027)
        box(j*2.9,.47,2.875,1.77,.73,.037,seal,.11,.012)
        for k in [-1,1]:
            box(j*2.9,.47+k*.212,2.845,1.55,.136,.054,soft,.063,.01)
    # Side bank in the existing solid wall.
    u=-7.5*s
    box(u,.02,.2,4.49,.215,2.57,frame,.094,.037)
    arch(u,.17,.14,4.36,2.58,.139,.12,brushed)
    for i in range(4):
        v=u+(i-1.5)*.966
        box(v,.14,.32,.87,.16,2.03,seal,.041,.021)
        for j in range(7):
            box(v,.22,.41+.25*j,.75,.07,.174,alloy,.021,.012)
            face(v-.217,.259,.455+.25*j,.19,.044,soft if (j+i)%3 else ice)
    for dx in [-2.78,2.78]:
        lights.append(dict(at=[92.75+dx,y-s*.53,2.44],colour=[1.24,.73,.39],radius=4.82,rooms=True))
    lights.append(dict(at=[92.75,y+s*2.58,2.43],colour=[.56,.49,.42],radius=5.5,rooms=True))
passage(76.68,-1)
pack_room('02b','plane10',64,32,(52.5,90,0),True)
passage(58.32,1)
pack_room('02k','mesh176',64,32,(75,37.5,0),True)
upper.south_interiors(lights)
Path('pack/lights.json').write_text(json.dumps(lights,indent=1))

# Curved roof wings. Keep the inserts in the same visibility groups as
# the adjacent shops, including the reverse elevation on the south bridge.
frontage.marquee(75, 110.86, 1, 5.15, 0)
frontage.beacon(70.04, 110.07, 0)
frontage.service(78.72, 110.86, 0)
frontage.display_pair(78.25, 84.05, 0)
fanlights(77.81,110.86,1,14.78)
fanlights(78.25,84.05,-1,6.35)
vault(52.55,74.96,1,3)
clerestory(74.87,105.48,1)
shoulder(75.,1,1)
pack_room('02b','plane10',64,32,(52.5,90,0),True)
frontage.marquee(109, 110.87, 1, 4.68, 1)
frontage.beacon(113.24, 110.54, 1)
frontage.service(112.83, 110.87, 1)
frontage.display_pair(105.37, 84.12, 1)
fanlights(107.36,110.87,1,15.72)
fanlights(105.37,84.12,-1,6.35)
vault(105.37,121.49,1,2)
shoulder(105.,-1,1)
pack_room('02c','plane07',64,32,(120,120,0),True)
frontage.marquee(181.96, 76.22, -1, 3.32, 2)
frontage.marquee(193.02, 76.22, -1, 3.32, 3)
frontage.threshold()
vault(160.31,172.12,1,2)
vault(206.57,246.99,1,5)
clerestory(172.0,206.68,1)
shoulder(172.5,1,1)
shoulder(206.25,-1,1)
pack_room('02e','plane15',48,24,(202.5,97.5,0),True)
vault(52.55,74.96,-1,3)
clerestory(74.87,105.48,-1)
shoulder(75.,1,-1)
shoulder(105.,-1,-1)
vault(105.37,121.49,-1,2)
pack_room('02k','mesh176',64,32,(75,37.5,0),True)

cantina.fit_out(upper.foyer(arena.fit_out()))
lower.fit_out()
javyar.fit_out()
flats.fit_out()
upper.fit_out()
waterworks.fit_out()
outcasts.fit_out()
clubhouses.fit_out()
command.fit_out()
estate.fit_out()
raceway.fit_out()
endardeck.fit_out()
