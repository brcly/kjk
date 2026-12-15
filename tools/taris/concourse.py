"""Fitted wall bays for the two residential rings on each level of Taris."""
from math import cos, pi, radians, sin, tau
import district as d
from cantina import bronze, finish, gold, ink, marine, nickel, pearl
from foundry import box, drum, frame, quad, rod, shine

slate = finish("17202b", 4)
bone = finish("ecd1a4", 1)
saffron = finish("f79043", 3)
frost = finish("86ecf1", 3)
rubber = finish("12141b")
rust = finish("83442f", 1)
alloy = finish("47545c", 1)
leaf = [finish(c,2) for c in ("215044", "417254", "74804b", "1d4141")]


def disc(u, v, h, r, depth, mat, n=24):
    rod((u,v,h),(u,v+depth,h),r,mat,n)


def rosette(u, v, h, r, colour):
    for j,mat in enumerate([gold,slate,colour]):
        disc(u,v+j*.021,h,r*(1-j*.17),.022,mat,32)
    for i in range(12):
        a = i*tau/12
        rod((u,v+.069,h),(u+.76*r*cos(a),v+.069,h+.76*r*sin(a)),
            r*.065,bone,5,.009)
    disc(u,v+.067,h,r*.31,.04,gold)


def skyline(lamps, index, north):
    """Layered metal relief, with each tower proud of the backing plate."""
    stone = finish("15464b" if north else "632f37",4)
    box(0,.068,.63,4.14,.45,2.04,slate,.097,.039)
    box(0,.306,.731,3.91,.069,1.82,stone)
    for h in [.69,2.542]:
        box(0,.369,h,4.21,.126,.074,gold,.027,.012)
    sun = (1 if index%2 else -1)*.76
    for i,col in enumerate([bronze,gold,slate,frost if north else saffron]):
        disc(sun,.35+.019*i,1.817,.595-.037*i,.02,col,48)
    for j in range(2):
        for i in range(19):
            u = (i-9)*.2+j*.052
            v = .447+j*.121
            t = i*17.81+index*1.716+j*7.41
            h = (.79+.36*cos(t)+.135*sin(3*t))*(1-.43*j)
            if abs(u-sun)<.48:
                h *= .67
            mat = [bronze, gold, bone][i%3] if j==0 else slate
            box(u,v,.77,.146,.076,h,mat)
            rod((u,v,.765+h),(u,v,1.01+h-.11*j),.083,mat,7,.009)
            for k in range(2 if h<.54 else 4):
                if (k+i+index)%3:
                    box(u,v+.041,.85+k*.115,.069,.018,.024,pearl)
    for s in [-1,1]:
        for j in range(3):
            drum(s*(1.99+j*.083),.378,.583,.049,2.06,gold if j==0 else bronze)
        box(s*1.92,.412,1.17,.044,.05,.94,pearl)
    box(0,.44,.57,4.52,.66,.165,stone,.073,.026)
    box(0,.734,.727,4.32,.069,.049,gold)
    box(0,.38,2.61,4.47,.64,.154,slate,.07,.027)
    box(0,.649,2.581,3.85,.062,.039,pearl)
    shine(lamps,0,.92,2.44,[.9,.62,.3],3.34)


def conservatory(lamps, index, north):
    """Fan trellis above a trough of folded leaves."""
    colour = finish("285456" if north else "723934",4)
    box(0,.125,.59,3.48,.43,2.03,colour,.104,.041)
    box(0,.347,.79,3.24,.053,1.71,slate)
    for s in [-1,1]:
        drum(1.61*s,.388,.73,.035,1.81,gold)
        for i in range(7):
            u = s*i*.234
            if not i and s<0:
                continue
            h = 2.41-.54*(i/6)**2
            rod((0,.414,.76),(u,.414,h),.022,gold)
            disc(u,.4,h,.041,.04,pearl,10)
    rosette(0,.447,1.76,.416,colour)
    for h,w,depth,t,mat in [(.07,3.82,1.02,.13,bronze),(.196,3.71,.96,.444,colour),
                            (.449,3.74,.98,.041,bronze),(.602,3.83,1.04,.073,gold),
                            (.671,3.54,.819,.024,ink)]:
        box(0,.576,h,w,depth,t,mat,.22,.011)
    for j in range(8):
        for k in range(8):
            a = 2.4*k+j*.4+index
            height = .375+.34*sin(a)**2+.172*cos(j*1.31)
            def point(t,side):
                offset = .084*side*sin(t*pi)
                u = (j-3.5)*.399+.3*cos(a)*t+offset*sin(a)
                v = .638+.315*sin(a)*t-offset*cos(a)
                return d.world(u,v,.67+height*t*(1.72-t)-.041*abs(side))
            for i in range(4):
                a0,b = i/4,(i+1)/4
                for s in [-1,1]:
                    quad(point(a0,0),point(b,0),point(b,s),point(a0,s),leaf[(k+j)%4],True)
    for s in [-1,1]:
        drum(1.68*s,.86,.694,.082,.296,pearl)
        drum(1.68*s,.86,.99,.094,.038,gold)
    shine(lamps,0,.92,1.33,[.36,.74,.59] if north else [.78,.48,.23],3.21)


def postboxes(north):
    enamel = finish("1a4145" if north else "4a2731",4)
    box(0,.097,.616,3.84,.54,1.984,slate,.139,.044)
    for i in range(-3,4):
        for j in range(4):
            u = i*.504
            h = .797+j*.409
            box(u,.387,h,.481,.112,.383,enamel,.049,.023)
            box(u,.445,h+.211,.338,.028,.079,ink)
            box(u,.461,h+.253,.34,.031,.025,gold)
            box(u-.08,.461,h+.076,.17,.036,.06,bone)
            disc(u+.146,.47,h+.11,.025,.023,pearl if (i+j)%5==0 else bronze,8)
    for h in [.617,2.472]:
        box(0,.362,h,3.98,.721,.121,bronze,.057,.021)
        box(0,.721,h+.042,3.55,.028,.032,gold)
    for s in [-1,1]:
        drum(s*1.811,.447,.714,.051,1.753,pearl)


def wings(north):
    enamel = finish("164445" if north else "702835",4)
    box(0,.108,.66,4.28,.504,1.974,slate,.103,.046)
    for s in [-1,1]:
        for i in range(6):
            x = 1.97-i*.119
            h = 2.316-i*.232
            rod((s*.361,.411,1.68-i*.101),(x*s,.411,h),.076,gold,7,.024)
            disc(x*s,.426,h,.057,.043,pearl,12)
        for i in range(2):
            drum(s*(2.055+i*.114),.385,.612,.059,2.01,bronze)
    for h in [.569,2.55]:
        box(0,.301,h,4.49,.638,.113,enamel,.054,.02)
        box(0,.613,h+.04,4.282,.052,.027,gold)
    rosette(0,.512,1.591,.737,enamel)



def gallery(lamps, angle, index, bay, north):
    a = radians(angle)
    frame(112.5+21.67*cos(a),112.5+21.67*sin(a),0,angle+90)
    # The north block has an existing power conduit against this bay.
    if north and index==7 and bay==2:
        return
    if bay==0:
        if index in (1,5):
            postboxes(north)
        elif index in (3,7):
            wings(north)
        else:
            skyline(lamps,index,north)
    elif bay==2:
        conservatory(lamps,index,north)
    else:
        box(0,.168,.519,.662,.53,2.21,slate,.115,.022)
        for s in [-1,1]:
            drum(s*.26,.412,.62,.045,1.98,gold)
        drum(0,.461,1.032,.118,1.26,pearl,16)
        for h in [.96,1.12,2.19,2.31]:
            drum(0,.461,h,.17,.062,bronze,16)


def vent(u, h, r, accent):
    """A recessed impeller and a wire guard on the service side of the wall."""
    for j,mat in enumerate([bronze,alloy,rubber]):
        disc(u,.334+.039*j,h,r*(1-.093*j),.041,mat,36)
    for i in range(11):
        a = i*tau/11
        def blade(t,angle,v):
            return d.world(u+r*t*cos(angle),v,h+r*t*sin(angle))
        quad(blade(.19,a,.477),blade(.787,a+.28,.47),
             blade(.74,a+.655,.535),blade(.19,a+.51,.51),alloy,True)
    disc(u,.51,h,.227*r,.077,bronze)
    disc(u,.59,h,.126*r,.028,accent)
    for i in range(-4,5):
        w = r*(.81**2-(i*.17)**2)**.5
        rod((u-w,.626,h+i*.17*r),(u+w,.626,h+i*.17*r),.014,rubber,6)


def conduit(u, z, end, mat):
    rod((u,.392,z),(u,.392,end),.105,mat,12)
    for h in [z+.097,end-.18]:
        drum(u,.392,h,.138,.091,alloy)
        drum(u,.392,h+.025,.144,.029,rubber)


def service(lamps, angle, index, bay, east):
    a = radians(angle)
    frame(112.5+21.67*cos(a),112.5+21.67*sin(a),0,angle+90)
    accent = frost if east else saffron
    if bay%2:
        for s in [-1,1]:
            conduit(.128*s,.57,2.71,rust if s==1 else rubber)
        for h in [.71,2.42]:
            box(0,.216,h,.748,.702,.12,alloy,.049,.018)
        box(0,.52,1.64,.49,.19,.524,marine,.023)
        for i in range(3):
            box(0,.622,1.713+i*.122,.36,.033,.047,accent if i!=index%3 else bronze)
        return
    box(0,.079,.59,3.77,.476,2.036,marine,.122,.035)
    box(0,.31,.719,3.53,.061,1.778,rubber)
    for s in [-1,1]:
        box(s*1.776,.438,.67,.102,.253,1.91,alloy,.041)
        for h in [.685,2.466]:
            disc(s*1.77,.565,h,.052,.031,nickel,6)
    for h in [.563,2.524]:
        box(0,.38,h,3.973,.654,.138,alloy,.067,.026)
        box(0,.683,h+.039,3.561,.067,.046,rust)
    if (index+bay)%4==2:
        for i in range(-2,3):
            u = i*.619
            drum(u,.471,.81,.244,1.432,alloy if i%2 else rust,12)
            for h in [.769,1.194,2.13,2.241]:
                drum(u,.471,h,.257,.096,rubber,12)
            for j in range(2):
                box(u,.717,1.753+j*.133,.174,.048,.091,accent if i!=1 else bronze)
        for h in [1.04,1.461]:
            box(0,.771,h,3.424,.088,.078,alloy)
    elif (bay==0) != (index%3==1):
        for s in [-1,1]:
            vent(s*.829,1.62,.786,accent)
        box(0,.494,2.383,1.55,.162,.069,accent)
    else:
        # A heat exchanger with strapped lines and an analogue instrument stack.
        for i in range(11):
            box(-.543,.53,.863+i*.143,1.961,.36,.083,alloy,.016,.012)
        for u in [-1.35,.2]:
            box(u,.693,.736,.085,.083,1.72,bronze)
        box(-.55,.739,1.354,.876,.059,.323,rust)
        for i in range(5):
            u = -.864+i*.151
            rod((u,.779,1.416),(u+.094,.779,1.603),.032,bone,5)
        for u in [.615,1.546]:
            conduit(u,.713,2.489,rust)
        box(1.068,.399,.832,.663,.404,1.535,alloy,.071,.025)
        for h in [1.286,1.957]:
            disc(1.064,.597,h,.247,.074,bronze)
            disc(1.064,.67,h,.205,.017,bone)
            t = index+3.46*h
            rod((1.064,.697,h),(1.064+cos(t)*.161,.697,h+sin(t)*.161),.019,ink)
        box(1.064,.606,.913,.406,.05,.052,accent)
    shine(lamps,0,1.06,2.31,[.14,.48,.61] if east else [.78,.31,.09],2.92)


def foyer(lamps):
    """A pair of illuminated soundwave panels just inside the cantina."""
    for s in [-1,1]:
        frame(146.22,110+s*3.85,0,0 if s==1 else 180)
        box(0,-.226,.225,5.712,.973,2.512,slate,.13,.06)
        box(0,.263,.57,5.044,.055,1.96,finish("531b33",4))
        for i in range(-23,24):
            u = i*.103
            h = .21+.31*cos(i*.4+s)**2+.715*cos(i*.235)**4+.19*sin(i*.82)**2
            box(u,.325,1.505-h*.5,.067,.071,h,gold)
            box(u,.364,1.516-h*.5,.027,.017,h-.022,pearl if i%4 else saffron)
        for side in [-1,1]:
            drum(2.534*side,.341,.351,.142,2.29,bronze,16)
            drum(2.534*side,.477,.727,.049,1.525,pearl)
            shine(lamps,side*2.38,.78,1.66,[1.11,.388,.213],3.43)
        for h in [.42,2.488]:
            box(0,.186,h,5.73,.924,.143,bronze,.07,.022)
            box(0,.641,h+.041,5.32,.058,.037,gold)
        rosette(0,.506,1.532,.636,slate)
