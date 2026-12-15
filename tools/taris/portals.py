"""Two Upper City towers, authored in room space. Run in a fresh work directory."""
from buildings import *
import district as art
import frontage
from math import atan2
# Stone, glazing and various shades of anodized nickel.
slate,porcelain,shadow,oxide,litglass=-7.33,-7.83,-7.04,-7.53,-13.45
cream=metal('a59790'); alloy=metal('7a7074'); seal=metal('211e29')
def spire_shell(x,y,z,r,height,hand,variant):
    # Shell and window recess share a profile. Flutes curve out towards
    # the edge of the crown while the lower residential floors stay level.
    def section(t):
        shift=max(0.,(t-.28)/.72)
        bend=shift**2*(3.-2.*shift)
        radius=sqrt(max(.00002,1-t**(2.65 if hand else 3.5)))
        shift_x=hand*r*(.12-.18*bend)
        depth=radius*(.96 if hand else .92)
        def vertex(a,m):
            phi=a+(.28*hand*t if hand else .03)
            return (x+shift_x+r*radius*m*sin(phi),y-r*depth*m*cos(phi),
                    z+t*height,r*a+32,z+t*height+.7+variant*17.04)
        w=.195+.16*bend+.035*cos(t*pi*3.)
        centre=.51+(.77 if variant else .92)*bend
        if not hand:
            centre=.37+.77*bend;w=.167+.13*sin(pi*t)
            if variant:centre=.49+.45*bend; w*=.8
        outline=[(0.,1.015,0,None),
                (.031,1.015,2,slate),(.051,.996,1,shadow),
                (centre-w-.043,.996,7,porcelain), (centre-w-.029,.994,1,oxide),
                (centre-w-.018,.982,1,slate),(centre-w-.013,.91,1,shadow),
                (centre-w,.91,1,oxide),(centre+w,.91,11,-9.27 if variant and hand else litglass),
                (centre+w+.009,.915,1,shadow),(centre+w+.015,1.,1,slate),
                (centre+w+.034,1.01,1,porcelain),(centre+w+.066,1.01,2,oxide),
                (centre+w+.074,1.,1,shadow),(2.27,1.,18,-7.65 if hand else -7.72),
                (2.29,.96,1,shadow),(2.61,.96,7,litglass),(2.63,1.,1,slate),
                (pi,1.,7,oxide)]
        return vertex,outline
    levels=np.r_[np.linspace(0,.90,27),.93,.96,.978,.989,.996,.999,1.]
    bands=[section(t) for t in levels]
    for k in range(1,len(bands[0][1])):
        _,_,n,material=bands[0][1][k]
        for sign in (-1,1):
            rows=[]
            for v,b in bands:
                l,d,*_=b[k-1];h,e,*_=b[k]
                row=[v(sign*(l+(h-l)*i/n),d+(e-d)*i/n) for i in range(n+1)]
                rows.append(row[::sign])
            strip(rows,material)
    # The crown aperture and inset top cap are above all walkable views.
    group(x-.06*hand*r,y)
    drum(0,0,z+height-.045,.19,.07,iron,24)

def terrace(x,y):
    # Rounded continuous podium with the centre cut out for the hallway.
    # The rear arc lies beyond the corridor. Do not cap the route at grade.
    straight=23.3
    radius=16.5
    total=straight+pi*radius
    def path(u,d,z):
        s=1 if u>0 else -1
        a=(abs(u)-straight)/radius
        if a<0:return (x+u,y-radius-d,z)
        if a>pi:return (x+s*(straight-(a-pi)*radius),y+radius+d,z)
        return (x+s*(straight+(radius+d)*sin(a)),y-(radius+d)*cos(a),z)
    def course(a,b,profile,n):
        for (d,z,_),(D,Z,m) in zip(profile,profile[1:]):
            strip([[(*path(u,v,h),u+114,h+.49) for u in np.linspace(a,b,n+1)] for v,h in [(d,z),(D,Z)]],m)
    profile=[(-.65,-105,None),(-.65,-4.2,litglass),(-.48,-3.99,shadow),
             (.03,-3.63,oxide),(.1,-1.3,slate),(.13,-.75,shadow),(.85,-.4,porcelain),
             (1.04,-.12,oxide),(1.04,.23,slate),(.38,.35,shadow),
             (.38,3.59,litglass),(.78,3.61,shadow),(1.49,3.82,oxide),
             (1.64,4.04,porcelain),(1.64,4.48,slate),(1.52,4.52,shadow),
             (1.52,4.7,shadow),(1.63,4.72,oxide),(1.63,5.7,porcelain),
             (1.58,5.86,oxide),(1.42,6.,slate),(.27,6.24,shadow),
             (.27,9.58,litglass),(.42,9.6,shadow),(1.44,9.87,slate),
             (1.6,10.18,porcelain),(1.6,10.36,oxide),(1.53,10.41,shadow),
             (1.53,10.52,shadow),(1.61,10.56,oxide),(1.61,11.69,porcelain),
             (1.42,11.96,oxide),(.8,12.51,slate),(.81,13.53,litglass),
             (1.06,13.6,shadow),(1.27,13.82,oxide),(1.29,14.31,porcelain),
             (.55,15.04,oxide),(-.5,15.22,slate),(-5.,15.22,shadow)]
    for s in [-1,1]:
        a,b=sorted((s*8.,s*(total+16.45)))
        course(a,b,profile,116)
        for j in range(23):
            u=s*(9.45+3.46*j)
            for low,h in [(.31,3.31),(6.11,3.54)]:
                block(path,u-.077,u+.077,low,h,.76,.52,iron)
                block(path,u-.041,u+.041,low+.12,h-.21,.80,.06,brass)
            # Baked-in footlighting, below the stone lip.
            block(path,u-1.55,u+1.55,3.5,.063,.72,.19,soft,4)
            block(path,u-1.55,u+1.55,9.48,.07,.71,.18,soft,4)
            for k in range(4):
                start=u-1.665+.85*k
                pane(path,start,start+.73,4.535,.149,1.57,led('a6ded8'),2)
        for u in [a,b]:
            for (d,z,_),(D,Z,_) in zip(profile,profile[1:]):
                quad(path(u,d,z),path(u,D,Z),path(u,-7,Z),path(u,-7,z),frame,True)
    # Base and top surfaces bridge the two curved sides.
    group(x,y)
    box(0,0,13.2,76.,31.96,1.99,frame,11.7,.25,24)
    box(0,0,-102,64.,31.6,101.71,iron,10.,.08,20)

def vestibule(x,y,variant):
    group(x,y)
    fn=art.world
    # Radiused portal. Distance along the inner arch is used as texture U.
    spring=5.8
    def path(a,r,d):
        return fn(r*sin(a),d,spring+r*cos(a))
    def skin(a,b,pr,n):
        for (r,d,_),(R,D,m) in zip(pr,pr[1:]):
            # Positive sweep traverses the arch from left to right.
            if isinstance(m,tuple):
                for i in range(n):
                    p=a+(b-a)*i/n;q=a+(b-a)*(i+1)/n
                    quad(path(p,r,d),path(q,r,d),path(q,R,D),path(p,R,D),m,True)
            else:
                strip([[(*path(t,r0,d0),t*8+12,r0+d0) for t in np.linspace(a,b,n+1)] for r0,d0 in [(r,d),(R,D)]],m)
    # Centreline to outside. The soffit folds into a cove at the street face.
    pr=[(5.03,-5.21,None),(5.03,-3.31,slate),(5.03,-3.19,soft),
        (5.03,-2.21,oxide),(5.03,-2.15,shadow),(5.03,-1.18,slate),
        (5.03,-1.10,soft),(5.03,-.64,shadow),(5.09,-.41,slate),
        (5.19,-.29,oxide),(5.29,-.24,porcelain),(5.42,-.25,slate),
        (5.45,-.32,shadow),(5.46,-.47,shadow),(5.61,-.47,teal if not variant else soft),
        (5.65,-.30,oxide),(5.76,-.18,porcelain),(6.10,-.18,oxide),
        (6.17,-.23,slate),(6.17,-.42,shadow),(6.24,-.48,shadow),
        (6.31,-.45,brass),(6.33,-.35,cream),(6.74,-.35,slate),
        (6.82,-.46,shadow),(6.89,-.59,shadow),(7.06,-.64,slate),
        (7.15,-.52,porcelain),(7.42,-.38,oxide),(7.69,-.34,slate),
        (8.13,-.43,oxide),(8.95,-.78,porcelain),(9.56,-1.29,porcelain),
        (10.31,-2.17,oxide),(10.87,-3.22,oxide),(11.17,-4.31,oxide),
        (11.31,-5.68,slate),(11.34,-10.,slate)]
    skin(-pi/2,pi/2,pr,96)
    for s in (-1,1):
        for (a,b,_),(c,d,col) in zip(pr,pr[1:]):
            if isinstance(col,tuple):
                quad(fn(s*a,b,-.18),fn(s*c,d,-.18),fn(s*c,d,spring),fn(s*a,b,spring),col,True)
            else:
                strip([[(*fn(s*u,v,z),u+v,z-spring) for u,v in [(a,b),(c,d)][::s]] for z in [-.18,spring]],col)
        # Tile returns and back fill, set behind the entrance arch.
        box(s*8.51,-6.09,-.52,6.48,1.62,13.07,frame,.46,.04,8)
        box(s*8.43,-4.5,-94,5.5,8.1,94.02,alloy,2.5,.3,12)
        for z in [.55,.62,4.77,4.83,5.5]:
            for (a,b,_),(c,d,col) in zip(pr[16:],pr[17:]):
                quad(fn(s*a,b+.009,z),fn(s*c,d+.009,z),fn(s*c,d+.009,z+.028),fn(s*a,b+.009,z+.028),iron,True)
        # Recessed pair of warm sconces at pedestrian height.
        u=s*6.53
        box(u,-.251,1.05,.32,.28,2.40,bronze,.11,.041,6)
        box(u,-.089,1.22,.165,.134,2.06,soft,.06,.036,5)
        for z in [1.25,1.39,3.08,3.21]:
            box(u,-.086,z,.215,.16,.028,brass,.062,.007,4)
        # Slender amber fins sit in the shadow gap and terminate in the crown.
        for i in range(10):
            q=.12+i*.142
            a,b=sorted((s*q,s*(q+.0035)))
            skin(a,b,[(7.46,-.321,None),(8.14,-.415,iron),(8.95,-.77,iron),(9.57,-1.28,iron),(10.32,-2.16,iron),(10.87,-3.21,iron)],1)
        for j in range(20):
            a,b=sorted((s*(j+.08)*pi/40,s*(j+.92)*pi/40))
            skin(a,b,[(6.92,-.55,None),(7.015,-.55,soft if j%4 else white)],4)
    # Vaulted inset behind the main span. Wrap the old doorway itself.
    box(0,-6.35,10.9,16.6,2.04,4.17,frame,.5,.069,7)
    arch(0,-4.87,.02,9.46,4.32,.383,.64,alloy)
    arch(0,-4.526,.04,9.32,4.24,.067,.05,soft)
    arch(0,-4.535,.06,9.05,4.11,.064,.075,brass)
    # The inner rounded reveal follows the existing angled stone head.
    for s in [-1,1]:
        for ra,rb,v,col in [(1.91,2.26,-4.32,frame),(1.98,2.015,-4.31,brass),
                    (2.04,2.085,-4.302,soft if not variant else teal),(2.15,2.23,-4.31,brushed)]:
            def piece(t,r):return fn(s*(2.11+r*sin(t)),v,1.33+r*cos(t))
            for i in range(30):
                a=i*pi/60;b=a+pi/60
                quad(piece(a,ra),piece(a,rb),piece(b,rb),piece(b,ra),col,True)
            face(s*(2.11+(ra+rb)/2),v,.0,rb-ra,1.33,col)
            face(s*1.055,v,1.33+ra,2.11,rb-ra,col)
        box(s*4.33,-3.63,.04,.51,.45,.26,seal,.07,.039,6)
        face(s*4.33,-3.402,.13,.30,.067,soft)
        # Columns return around the edges into a lower boot of dark metal.
        for a,b,d in [(5.04,5.31,-.223),(5.8,6.12,-.16),(6.34,6.73,-.31)]:
            face(s*(a+b)/2,d,.04,b-a,.39,iron)
            face(s*(a+b)/2,d+.01,.43,b-a,.022,brass)
    # Stem and lancets above the doorway.
    for j in range(-3,4):
        h=(5.3-.74*abs(j)) if not variant else 4.93-.26*j*j
        u=j*1.13
        box(u,-4.535,4.51,.99,.375,h,seal,.15,.042,6)
        box(u,-4.30,4.62,.81,.15,h-.21,bronze,.07,.012)
        for k in range(5):
            w=.094 if j==0 or k!=2 else .069
            box(u+(k-2)*.144,-4.196,4.74,w,.09,h-.51,brass if (k+j)%3 else (soft if not variant else ice),.031,.012)
        face(u,-4.14,4.63,.68,.043,teal)
    # Throat of the arch transitions into a recessed curtain wall.
    def curve(a,r):
        return fn(r*sin(a),-4.62,spring+r*cos(a))
    for i in range(40):
        a=(i-20)*pi/40;b=a+pi/40
        quad(curve(a,5.16),curve(b,5.16),curve(b,3.76),curve(a,3.76),frame,True)

def build(x,y,variant):
    terrace(x,y+22.54)
    for s in [-1,1]:
        spire_shell(x+22.64*s,y+22.18,14.84,15.9,48+(s*9-3 if variant else -s*6),s,variant)
    spire_shell(x,y+20.48,13.93,18.47,82.-variant*6,0,variant)
    vestibule(x,y,variant)
    frontage.reveal(variant)
    room,node,nv,nt,off=[('02n','object63',1162,520,(75,120,0)),('02f','object73',1304,584,(232.5,135,0))][variant]
    save(room,node,'lts_bwall09',nv,nt,off)
    export(room,node,'lts_bwall09',nv,nt,off,True)
build(90,123,0)
build(187.5,111,1)

# Ground the entrance with warm, localised lighting and a shallower light
# at the back of the arch. These use KJK's normal area-light path.
for x,y in [(90.,123.),(187.5,111.)]:
    for side in [-1,1]:
        lights.append(dict(at=[x+4.27*side,y+.62,1.22],colour=[1.18,.64,.28],radius=4.42,rooms=True))
    lights.append(dict(at=[x,y+3.75,2.74],colour=[.76,.58,.43],radius=4.17,rooms=True))
Path('pack/lights.json').write_text(json.dumps(lights,indent=1))

# The two gallery backs flank the western bridge. Finish them from the
# returning player's point of view, contained behind the existing rails.
def gallery_return(x,y,w,room,node,off):
    group(x,y,-1)
    fn=art.world
    l=-w/2+.08; r=-l
    def roof(a,b,material,offset=0):
        def course(t):
            q=2.23+offset
            d=.19+q*cos(t)
            h=4.56+2.2*sin(t)
            return [(*fn(u,d,h),u+11,2.2*t) for u in (l,r)]
        strip([course(t) for t in np.linspace(a,b,29)],material)
    roof(0,1.32,porcelain)
    roof(.155,.46,shadow,.016)
    for k in range(6):
        roof(.178+k*.048,.19+k*.048,oxide,.03)
    for u in (l,r):
        for k in range(28):
            def corner(j):
                t=1.32*j/28
                return fn(u,.19+2.23*cos(t),4.56+2.2*sin(t))
            quad(corner(k),corner(k+1),fn(u,.81,4.51),fn(u,.81,4.51),alloy,True)
        box(u,1.47,3.27,.29,1.49,2.45,alloy,.088,.034)
        box(u,1.18,5.51,.27,1.06,.68,alloy,.072,.027)
        box(u,2.15,0,.3,.58,4.65,brushed,.14,.036,6)
    box(0,2.17,.01,w-.22,.36,4.62,frame,.12,.047,5)
    box(0,2.32,4.01,w-.26,.25,.61,brushed,.11,.035,5)
    for k in range(39):
        face((k-19)*(w-.53)/39,2.452,4.19,(w-.62)/39-.056,.2,led("c3f0bc"))
    half=(w-.64)/3
    for j in [-1,0,1]:
        u=half*j
        box(u,2.355,.32,half-.09,.12,3.51,blue,.04,.02)
        arch(u,2.448,.36,half-.15,3.44,.169,.167,alloy)
        arch(u,2.537,.38,half-.41,3.26,.027,.032,teal)
        strip([[(*fn(a,2.439,h),a+7.2,(h-.66)*.91+.165) for a in [u-half/2+.35,u+half/2-.35]] for h in [.66,3.31]],litglass)
        for k in (-1,0,1):
            pos=u+k*(half-.6)*.25
            box(pos,2.487,.64,.048,.11,2.77,bronze)
        box(u,2.466,.31,half-.22,.19,.39,frame,.05,.025)
        box(u,2.487,3.36,half-.69,.17,.052,soft)
    join(room,node,off)
gallery_return(77.81,110.86,14.78,'02b','plane10',(52.5,90,0))
gallery_return(107.36,110.87,15.72,'02c','plane07',(120,120,0))
