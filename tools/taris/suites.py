"""Occupied Upper City homes. Local +Y looks out to the skyline."""
from math import cos, sin, pi, tau, radians
import numpy as np
import haven as h
from haven import (frame, box, arch, rim, face, surface, drum, quad, pillow, chair,
                   finish, lit, cloth, alloy, hide, bronze, gold, black, lead, tin, pearl)
from cantina import light

ivory = finish('e0c5a5')
sand = finish('ba9e87')
clay = finish('987767')
walnut = alloy('60352c')
linen = cloth('f2d8bb')
opal = lit('ffe6ad')
honey = lit('ffad49')
ice = lit('84e5ea')


def envelope(w, stone, seed):
    # Rolled reveal, seal, bronze outer skin and a recessed sill.
    frame(0,14.47)
    rim(0,2.33,[(2*w+.2,6.09,.06,.11,None),(10.73,4.21,1.36,.11,sand),
                (10.63,4.11,1.31,.18,gold),(10.54,4.02,1.265,.195,clay),
                (10.44,3.92,1.215,.224,ivory),(10.29,3.77,1.14,.224,ivory),
                (10.23,3.71,1.11,.19,bronze),(10.14,3.62,1.065,.119,lead),
                (10.07,3.55,1.03,.082,honey),(9.99,3.47,.99,.009,walnut),
                (9.83,3.31,.91,-.076,bronze),(9.74,3.22,.865,-.093,black),
                (9.71,3.19,.85,-.188,gold),(9.65,3.13,.82,-.202,lead)])
    # The window shader traces beyond this plane, past the old exterior.
    face(0,-.236,.02,10.84,4.87,finish(f'{seed:02x}ffff',16))
    for s in (-1,1):
        box(s*4.,-.114,.68,.079,.195,3.31,bronze,.036,.012)
        box(s*4.,-.012,.78,.021,.019,3.09,pearl)
        box(s*2.99,.263,.073,2.87,.297,.363,walnut,.092,.031)
        box(s*2.99,.278,.437,2.915,.337,.057,gold,.067,.012)
        for j in range(22):
            face(s*2.99+(j-10.5)*.113,.415,.13,.064,.212,lead)

    # Preserve the airlock threshold and bridge its lining to the vault.
    frame(0,.683,pi)
    box(0,0,2.49,2*w+.08,.202,2.86,sand)
    for s in (-1,1):
        box(s*(w+2.24)/2,0,-.12,w-2.24,.213,2.62,sand)
        box(s*4.19,.142,.14,2.89,.126,2.62,stone,.054,.014)
        for j in range(9):
            box(s*(3.28+.19*j),.216,.28,.048,.029,2.24,bronze)
        box(s*2.74,.239,.187,.257,.232,2.638,walnut,.064,.029)
        face(s*2.74,.357,.47,.08,1.943,opal)
        face(s*2.74,.36,1.09,.208,.34,lead)
        for j in range(4):face(s*2.74,.365,1.15+.063*j,.128,.028,ice if j==3 else gold)
    for width,z,thick,d,c in [(5.22,2.929,.301,.201,clay),(5.06,2.85,.168,.32,bronze),
                              (4.921,2.779,.056,.399,opal),(4.79,2.704,.113,.36,lead)]:
        arch(0,d,.007,width,z,thick,.149,c)

    frame()
    box(0,-7.57,5.03,6.32,13.97,.154,sand)
    for s in (-1,1):
        box(s*(w+.079),-7.57,-.09,.195,13.97,5.24,clay)
        box(s*(w-.067),-7.57,.042,.174,13.87,.197,bronze)
        box(s*(w-.073),-7.57,.238,.145,13.87,.036,honey)
        # A continuous barrel vault with pressed seams and raised ribs.
        def arc(y,t,inset=0):
            return (s*(3.12+(w-3.12-inset)*cos(t)),y,2.68+(2.35-inset)*sin(t))
        for a,b,mat in [(0,.132,walnut),(.132,.161,honey),(.161,.208,bronze),
                        (.208,.75,sand),(.75,.778,clay),(.778,1.31,ivory),
                        (1.31,1.332,gold),(1.332,pi/2,sand)]:
            surface([[arc(y,t) for y in [.655,14.43][::-s]] for t in np.linspace(a,b,12)],mat)
        for y in [1.21,4.31,7.47,10.66,13.87]:
            for d1,d2,ri,ro,c in [(-.1,.1,.071,.071,bronze),(-.113,-.1,0,.071,clay),
                                  (.1,.113,.071,0,gold),(-.032,.032,.077,.077,ivory)]:
                surface([[arc(y+d,t,k) for d,k in [(d1,ri),(d2,ro)][::-s]]
                         for t in np.linspace(0,pi/2,26)],c)
        for x,z,width,height,c in [(4.88,3.02,2.26,.151,clay),(3.92,2.91,.683,.18,bronze),
                                    (3.92,2.886,.177,.035,opal),(3.62,2.88,.069,.22,gold),
                                    (4.29,2.93,.089,.13,honey),(4.97,2.983,.63,.073,lead)]:
            box(s*x,-7.55,z,width,13.76,height,c,.024,.009)
        for y in [1.18,4.33,7.47,10.68,13.81]:
            box(s*4.95,-y,2.837,2.404,.106,.326,bronze,.026,.009)
            box(s*(w-.16),-y,.037,.295,.157,2.835,walnut,.068,.021)
            box(s*(w-.324),-y,.35,.049,.064,2.201,gold)
        for j in range(4):
            y=2.79+3.15*j
            box(s*4.965,-y,2.95,1.066,.268,.036,opal,.102,.008)
        box(s*2.87,-7.52,4.94,.16,13.83,.13,bronze)
        box(s*2.87,-7.52,4.917,.068,13.83,.024,honey)

    # Layered flush light, with an inner opal lens.
    for z,r,hgt,c in [(4.978,2.56,.096,clay),(4.928,2.52,.053,gold),(4.855,2.41,.082,lead),
                      (4.826,2.35,.034,honey),(4.789,2.26,.044,sand),(4.754,2.08,.039,bronze),
                      (4.715,1.9,.059,stone),(4.678,1.57,.042,gold),(4.631,1.49,.049,opal),
                      (4.56,1.33,.078,lead),(4.51,1.18,.06,bronze),(4.433,.91,.089,opal),
                      (4.403,.69,.033,pearl),(4.375,.482,.038,honey)]:
        drum(0,-6.8,z,r,hgt,c,64)
    for i in range(24):
        t=i*tau/24
        frame(1.76*cos(t),6.8+1.76*sin(t),t)
        box(0,0,4.694,.198,.047,.028,gold if i%3 else opal)

    # Individual bevelled slabs, dark stone margin and fine metal inlay.
    frame()
    box(0,-7.5,-.12,2*w,13.93,.107,lead)
    for j in range(11):
        for i in range(9):
            c=['837578','917f78','8c7972','817576'][(i*3+j*7+j*i+seed)%4]
            box((i-4)*w/4.5,-(1.38+j*1.24),-.041,w/4.5-.006,1.234,.048,finish(c,13),.015,.006,2)
    for s in (-1,1):
        box(s*3.165,-7.51,.008,.247,13.49,.006,stone)
        for k in (-1,1):box(s*3.165+.117*k,-7.51,.014,.018,13.49,.003,gold)
        for j in range(38):
            box(s*3.165,-(1.04+.344*j),.015,.139,.042,.003,bronze)


def bed(x,y,a,width,silk):
    frame(x,y,a)
    for z,w,l,height,c in [(.031,width-.17,2.37,.384,lead),(.123,width-.092,2.434,.044,honey),
                           (.313,width+.056,2.53,.17,walnut),(.48,width+.08,2.55,.043,gold),
                           (.516,width,2.47,.192,linen)]:
        box(0,0,z,w,l,height,c,.154,.03,6)
    box(0,-1.177,.42,width+.026,.143,.653,walnut,.059,.017)
    for k in range(9):
        box(k*(width-.13)/9-4*(width-.13)/9,-1.071,.57,(width-.18)/9,.077,.445,silk,.029,.013)
    for k in (-1,1):
        pillow(k*width*.232,-.746,.689,width*.45,.618,.213,linen)
        face(k*width*.235,1.268,.346,width*.4,.076,bronze)
        face(k*width*.235,1.272,.375,.201,.013,gold)
    # Rolled hem and a woven coverlet folded over the end.
    def vertex(u,t,lift=0):
        drape=max(0.,t-1.)
        side=max(0.,abs(u)-.91)
        ripple=.018*sin(9*u+t*4)+.013*sin(17*u-3*t)+.006*cos(29*u+5*t)
        z=.788+.069*np.exp(-((t-.05)/.057)**2)+ripple-.172*(side/.14)**2-.391*(drape/.25)**1.52
        return h.world(.5*width*u,-.455+1.656*min(t,1.)+.126*sin(drape*6.28),z+lift)
    grid=np.linspace(-1.05,1.05,36)
    surface([[vertex(u,t) for u in grid] for t in np.linspace(1.25,0,42)],silk)
    for start,span in [(.13,.014),(.795,.092),(.912,.017),(1.139,.016)]:
        surface([[vertex(u,t,.005) for u in grid] for t in np.linspace(start+span,start,5)],cloth('d9ab76'))


def reading_lamp(x,y,z):
    frame(x,y)
    for dz,r,height,c in [(0,.172,.057,bronze),(.05,.046,.31,walnut),(.25,.211,.038,gold),
                          (.28,.186,.278,opal),(.555,.203,.027,bronze),(.578,.099,.024,honey)]:
        drum(0,0,z+dz,r,height,c,24)
    for i in range(8):
        t=tau*i/8
        drum(.19*cos(t),.19*sin(t),z+.28,.01,.28,bronze,6)


def plant(x,y,z,size):
    frame(x,y)
    for r,height,dz,c in [(.215,.128,0,bronze),(.235,.259,.12,ivory),(.271,.231,.37,ivory),
                          (.274,.044,.56,gold),(.252,.019,.601,lead)]:
        drum(0,0,z+dz*size,r*size,height*size,c,24)
    for i in range(22):
        t=i*2.4
        def leaf(u,v):
            r=.067+(.189+.111*(i%5))*u
            width=.093*sin(u*pi)*v
            height=.601+(1.143-.146*(i%5))*u*(2.2-1.19*u)-abs(width)*.47
            return h.world(size*(r*cos(t)-width*sin(t)),size*(r*sin(t)+width*cos(t)),z+size*height)
        for side in [-1,1]:
            for j in range(7):
                a,b=j/7,(j+1)/7
                quad(leaf(a,0),leaf(a,side),leaf(b,side),leaf(b,0),finish(['297066','56856b','304d47'][i%3]),True)


def table(x,y,r,z,stone,party=False):
    frame(x,y)
    for dz,rho,height,c in [(.021,.47,.079,bronze),(.096,.383,.051,gold),(.145,.282,z-.27,walnut),
                            (.179,.296,.032,honey),(z-.14,.86,.068,lead),(z-.085,1.,.046,gold),
                            (z-.043,.983,.035,stone),(z-.009,.897,.009,clay)]:
        drum(0,0,dz,r*rho,height,c,48)
    for i in range(18):
        a=tau*i/18
        drum(r*.289*cos(a),r*.289*sin(a),.229,.013,z-.371,bronze,6)
    if party:return
    plant(x-.26,y+.19,z,.41)
    frame(x+.211,y-.114,-.21)
    for i in range(2):
        drum(i*.249,.039*i,z,.083,.138,ivory,24)
        drum(i*.249,.039*i,z+.138,.084,.012,gold,24)
        drum(i*.249,.039*i,z+.15,.074,.002,walnut,24)
    box(.019,.303,z,.323,.169,.027,lead,.02,.007)
    box(.019,.303,z+.027,.254,.128,.005,ice,.01)


def wall_bay(s,y,w,mode,stone,silk):
    frame(s*(w-.068),y,-s*pi/2)
    arch(0,.115,.033,3.033,2.81,.138,.208,bronze)
    arch(0,.226,.079,2.854,2.641,.046,.048,gold)
    box(0,.139,2.425,2.438,.322,.184,stone,.063,.023)
    box(0,.269,2.391,1.931,.107,.041,opal,.043)
    if mode=='cabinet':
        box(0,.098,.076,2.716,.31,2.36,walnut,.108,.047)
        for k in [-1,1]:
            x=.657*k
            box(x,.291,.182,1.279,.179,2.127,stone,.084,.028)
            face(x,.385,.289,1.041,1.92,sand)
            for j in range(6):
                face(x,.39,1.78+.054*j,.682,.024,walnut)
                face(x,.39,.374+.049*j,.7,.013,bronze)
            box(.172*k,.43,.924,.077,.146,.68,gold,.031,.013)
            face(.172*k,.509,1.007,.04,.464,ice)
    elif mode=='shelf':
        face(0,.051,.13,2.65,2.238,walnut)
        box(0,.236,.096,2.61,.491,.801,stone,.048,.016)
        for k in range(3):
            face((k-1)*.852,.487,.207,.787,.568,sand)
            face((k-1)*.852,.492,.636,.204,.037,bronze)
        for k in range(3):
            z=.892+.489*k
            box(0,.229,z,2.59,.484,.063,bronze,.029,.009)
            face(0,.475,z+.02,2.427,.018,honey)
            for j in range(4+k):
                height=.173+((k*7+3*j)%5)*.044
                x=-1.073+.165*j if k%2 else 1.061-.165*j
                box(x,.271,z+.063,.149,.269,height,[tin,stone,walnut,ivory][(j+k)%4],.009)
                face(x,.408,z+.132,.106,.017,gold)
            for j in range(3):
                x=(.978-.248*j)*(1 if k%2 else -1)
                drum(x,.257,z+.063,.107,.213+.044*j,ivory if j%2 else stone,16)
                drum(x,.257,z+.256+.044*j,.113,.027,gold,16)
    else:
        # A backlit relief with overlapping orbital bands.
        rim(0,1.36,[(2.643,1.916,.349,.123,None),(2.527,1.804,.296,.173,bronze),
                    (2.49,1.773,.281,.167,honey),(2.418,1.701,.24,.081,lead)])
        face(0,.07,.505,2.423,1.713,stone)
        if mode=='frieze':
            # Raised fan of gilded reeds over dark ribbed ceramic.
            for k in range(-9,10):
                z=1.24-.889*abs(k/10)**1.49
                x=.114*k
                box(x,.091,.686,.081,.033,z,bronze,.014)
                face(x,.109,.691,.041,z-.012,gold)
                face(x,.11,.694+z,.066,.052,honey if k%3==0 else pearl)
            return
        if mode=='garden':
            # A shallow planter in the niche. No pots on the walking route.
            box(0,.229,.544,2.158,.372,.29,walnut,.117,.023)
            box(0,.229,.786,2.169,.388,.053,gold,.126,.014)
            for k in range(41):
                x=(k%13-6)*.139
                size=.359+.813*(.5+.5*sin(7.63*k))
                for side in (-1,1):
                    def pt(t,dx):
                        return h.world(x+.175*t*cos(k)+dx,.176+.042*(k%3)+.121*t*t,
                                       .83+size*t*(1.64-.698*t)-.51*abs(dx))
                    quad(pt(0,0),pt(.61,side*.071),pt(1.,0),pt(.61,0),
                         finish(['285151','547859','7c8c58'][k%3]),True)
            return
        if mode=='screen':
            for k in range(-8,9):
                x=k*.123
                box(x,.096,.641,.047,.054,1.448,bronze,.015,.008)
                face(x,.127,1.31+.235*cos(k*.49),.027,.343,ice if k%4==0 else pearl)
            for k in (-1,1):
                box(0,.152,1.326+k*.516,2.168,.049,.032,gold)
            return
        for k in range(5):
            def arc(t,r):
                return h.world(-.36+.18*k+r*cos(t),.084+.004*k,1.346+r*sin(t))
            for j in range(48):
                a,b=tau*j/48,tau*(j+1)/48
                radius=.678-.107*k
                quad(arc(a,radius),arc(b,radius),arc(b,radius-.037),arc(a,radius-.037),
                     gold if k%2 else pearl,True)


def furnish(north,i,w,stone,silk):
    # Keep the centre open for the original dialogue and approach points.
    mid=13.03 if north else 12.31
    width=1.992 if not north and i in (3,4) else 1.693
    bed(0,mid,0,width,silk)
    if i in (1,3):
        # An opaline pendant below the ceiling rose in the reception rooms.
        frame(0,6.8)
        for j in range(3):
            radius=1.283-.303*j
            z=3.86-.266*j
            def point(k,r,height):
                a=k*tau/56
                return h.world(r*cos(a),r*sin(a),z+height)
            for k in range(56):
                for r1,z1,r2,z2,c in [(radius,0,radius,.108,opal if j%2 else honey),
                    (radius,.108,radius-.149,.108,gold),(radius-.149,.108,radius-.149,0,opal),
                    (radius-.149,0,radius,-.008,bronze)]:
                    quad(point(k,r1,z1),point(k+1,r1,z1),point(k+1,r2,z2),point(k,r2,z2),c,True)
            for k in range(6):
                a=k*tau/6
                drum((radius-.076)*cos(a),(radius-.076)*sin(a),z+.105,.012,4.63-z,bronze,8)
    if i in (0,2,3):
        # A short hand-bound runner inside the entry.
        frame(0,3.687)
        for z,wid,length,c in [(.009,2.541,4.318,walnut),(.013,2.489,4.252,silk),
                (.016,2.228,4.003,cloth('ce9e68')),(.019,2.167,3.94,silk)]:
            box(0,0,z,wid,length,.003,c,.31,0,9)
        for j in range(-4,5):
            for s in [-1,1]:
                box(s*1.029,.339*j,.023,.037,.217,.002,cloth('b78f69'))
    for s in (-1,1):
        x=s*(width*.5+.362)
        frame(x,mid+.56)
        box(0,0,.021,.676,.77,.541,walnut,.11,.042)
        box(0,0,.548,.687,.786,.057,gold,.115,.014)
        face(0,.394,.151,.47,.28,stone)
        face(0,.4,.29,.178,.016,gold)
        reading_lamp(x,mid+.56,.605)
        for j,y in enumerate([2.76,5.91,9.075,12.24]):
            mode=['shelf','art','cabinet','garden'][(i+j+(1 if s>0 else 0)+north)%4]
            if (i==0 and s<0 or i==4 and s>0) and j>=2:mode='frieze' if j==3 else 'screen'
            elif north and s<0 and i==4 and j==2:mode='garden'
            elif mode=='art' and s>0:mode='screen' if i%2 else 'frieze'
            wall_bay(s,y,w,mode,stone,silk)
    if i in (0,4):
        s=-1 if i==0 else 1
        for y in ((9.53,12.49) if north else (8.98,11.76)):
            bed(s*(4.544 if north else 4.103),y,-s*pi/2,1.37,silk)
    if i==0:
        table(4.24 if north else 3.72,12.02 if north else 11.26,1.103,.75,stone)
        chair(4.58,9.61 if north else 9.18,pi)
        chair(4.37,7.93 if north else 7.61,2.53)
        chair(-4.11,1.747,-.18)
        plant(-5.01,5.37,.022,.91)
    elif i==1:
        if north:
            # Keep the bottles on the floor and the party visitors clear.
            for y in (9.59,11.14,12.68):chair(-4.23,y,pi/2)
            chair(-2.395,13.123,.22)
            table(-2.719,10.47,.69,.592,stone)
            chair(4.39,5.56,-1.22)
            plant(5.1,12.79,.016,1.28)
        else:
            for x,y,a in [(-4.44,8.77,1.67),(-4.39,10.63,1.49),(-4.49,12.59,1.09),
                          (-2.33,12.69,.32),(4.39,4.42,3.31),(3.392,6.212,-1.26)]:
                chair(x,y,a)
            table(-3.21,9.73,.751,.562,stone)
            plant(4.97,10.42,.018,1.13)
    elif i==2:
        table(3.71,6.79,1.122,.75,stone)
        table(-4.02,3.89,1.119,.75,stone)
        for x,y,a in [(4.72,4.83,-2.18),(-4.84,2.03,2.64),(-4.84,5.75,.64),
                      (-2.,6.096,-1.21),(-5.,8.72,1.33),(4.71,13.22,.31)]:
            chair(x,y,a)
    elif i==3:
        table(2.175 if north else 2.664,6.31 if north else 5.23,1.217 if north else .926,
              .75,stone,party=north)
        for x,y,a in ([(2.46,4.1,pi),(4.44,6.21,-1.51),(2.69,8.46,-.34),(4.61,11.3,-1.71)]
                      if north else [(2.906,3.354,pi),(4.407,5.21,-1.59),(3.034,7.04,-.34),(4.61,9.38,-1.45)]):
            chair(x,y,a)
        plant(-4.79,6.11,.02,1.17)
        plant(4.54,13.349,.02,.96)
    else:
        table(.13,4.864 if north else 4.605,1.123,.75 if north else .73,stone)
        for s in [-1,1]:chair(s*(2.282 if north else 1.957),4.563,-s*pi/2)
        chair(-2.35,13.17,.37)
        plant(-4.539,10.82,.016,1.07)


def build(lights,module,angles):
    north=module=='m02ad'
    width=6.43 if north else 5.94
    anchors=['mesh472','mesh517','mesh543','mesh19','mesh427']
    for i,offset in enumerate([(150,75),(150,150),(75,150),(60,112.5),(75,75)]):
        if i==2 and not north:continue
        a=radians(angles[i])
        c,s=cos(a),sin(a)
        rot=np.array([[s,-c,0],[c,s,0],[0,0,1]])
        origin=np.array([112.5+c*30.76,112.5+s*30.76,0])
        stone=alloy(['28434b','743b32','3a3754','663b42','3b5053'][i])
        silk=cloth(['376467','924e3c','494879','884f63','435b73'][i])
        envelope(width,stone,22+41*i+19*north)
        furnish(north,i,width,stone,silk)
        for x,y,z,r,col in [(0,6.8,4.07,7.37,[1.14,.66,.35]),(0,13.31,2.88,6.21,[1.,.51,.34]),
                            (-3.93,5.1,2.62,4.71,[.69,.52,.47]),(3.93,8.62,2.62,4.71,[.77,.47,.24])]:
            light(lights,(np.array([x,y,z])@rot+origin).tolist(),col,r)
        h.export(f'0{i+1}a',anchors[i],'lts_nwall04i',64,32,(*offset,0),module,(rot,origin))
