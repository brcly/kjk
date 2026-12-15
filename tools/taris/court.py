"""Davik's private collection, reception court and guest quarters."""
from math import cos, sin, pi, tau
import district as d
from foundry import (
    amber, band, box, cage, cloth, dark, drum, frame, glow, gold, metal,
    nickel, quad, rod, shadow, shine, warm, white,
)

jade = metal("183739")
onyx = metal("241c2a")
bronze = metal("995338")
wine = cloth("7c2036")
ivory = cloth("dfcda9")
opal = glow("ffcf87")
pool = (-59.30, 0., 0.)


def mural(lamps, x, y, angle, w, z=.83):
    """Split one continuous gilt panorama across three lacquer panels."""
    frame(x,y,0,angle)
    pigment = (-59.90, (y if abs(angle)==90 else x)/128, (z+1.21)/8)
    box(0,0,z-.16,w+.52,.61,2.75,onyx,.13,.043)
    box(0,.31,z-.047,w+.10,.07,2.48,gold)
    box(0,.36,z,w,.06,2.39,pigment)
    for h in [z-.26,z+2.5]:
        box(0,.14,h,w+.82,.84,.13,bronze,.06,.027)
        box(0,.54,h+.032,w+.54,.07,.036,gold)
    for s in [-1,1]:
        u = s*(w*.5+.17)
        box(s*w*.205,.392,z,.057,.041,2.39,onyx)
        box(s*w*.205,.419,z,.016,.02,2.39,gold)
        for i in range(3):
            drum(u+s*i*.105,.356,z-.08,.056,2.54,gold if i!=1 else bronze)
        drum(u,.56,z+.56,.084,1.23,opal)
        for h in [.46,.61,1.71,1.86]:
            drum(u,.56,z+h,.14,.081,bronze)
        shine(lamps,u,.81,z+1.14,warm,2.91)


def cascade(lamps):
    frame(59.237,123.13)
    # Stepped stone basin. The central fall runs behind an openwork sunburst.
    for w,v,z,h,mat in [(8.3,2.73,.01,.12,onyx),(7.98,2.54,.13,.08,gold),
                         (7.87,2.49,.21,.26,jade),(7.93,2.54,.47,.07,bronze),
                         (7.91,2.48,.54,.052,gold),(7.53,2.14,.592,.025,pool)]:
        box(0,1.04,z,w,v,h,mat,.49,.009)
    box(0,.04,.62,7.67,.65,3.35,onyx,.13,.06)
    for u,w in [(-2.37,1.29),(0,2.75),(2.37,1.29)]:
        box(u,.42,.62,w+.17,.38,3.04,bronze)
        box(u,.65,.605,w,.16,2.94,(-59.10,0.,0.))
        box(u,.59,3.49,w+.23,.68,.18,jade,.08,.03)
        box(u,.88,3.473,w+.035,.078,.045,opal)
        shine(lamps,u,1.29,.85,[.13,.76,.68],3.72)
    for s in [-1,1]:
        for i in range(5):
            u = s*(3.13+.138*i)
            drum(u,.61,.62,.12,3.13,gold if i%2 else jade)
        for h in [.61,3.56]:
            box(3.45*s,.51,h,.98,1.28,.26,bronze,.12,.036)
        for i in range(3):
            drum(s*(3.36-.078*i),1.52,.61,.25-.037*i,.14+i*.135,jade,20)
        cage(s*3.21,1.52,1.02,.24,opal,gold)
        shine(lamps,s*3.21,1.67,1.51,warm,3.26)
    for h,w,m in [(3.74,8.04,bronze),(3.87,7.87,gold),(3.93,8.26,jade)]:
        box(0,.33,h,w,1.52,.128,m,.125,.024)
    def jewel(a,r,v):
        return (cos(a)*r,v,2.05+sin(a)*r)
    for i in range(48):
        a,b = i*tau/48,(i+1)*tau/48
        for r,t in [(1.22,.037),(.94,.021),(.56,.035)]:
            rod(jewel(a,r,.92),jewel(b,r,.92),t,gold)
        rod(jewel(a,.32,.99),jewel(a,1.4 if i%2==0 else .98,.92),
            .058,gold if i%2==0 else bronze,6,.009)
    for v,r,m in [(.92,.46,bronze),(1,.395,gold),(1.08,.32,opal),(1.15,.295,jade)]:
        rod((0,v,2.05),(0,v+.09,2.05),r,m,40,r*.94)
    shine(lamps,0,1.72,2.26,warm,3.1)


def blossom(lamps,x,y,sign):
    frame(x,y)
    rod((0,0,0),(0,0,.92),.38,jade,24,.61)
    for h,r in [(.04,.43),(.69,.58),(.88,.64)]:
        drum(0,0,h,r,.071,gold,24)
    rod((0,0,.9),(sign*.24,0,1.82),.14,bronze,9,.083)
    for i in range(11):
        a = i*2.4
        r = .67+.52*sin(i*7)
        end = (cos(a)*r,sin(a)*r,2.81+.32*cos(i))
        fork = (.38*cos(a),.38*sin(a),2.17)
        rod((sign*.24,0,1.79),fork,.062,bronze,7,.038)
        rod(fork,end,.04,bronze,7,.012)
        for j in range(16):
            b = j*2.4
            u,v,h = end
            u += .31*cos(b)
            v += .29*sin(b)
            h += .23*cos(j*7+i)
            col = [wine,cloth("cc4155"),cloth("ed8861"),cloth("ae3549")][j%4]
            rod((u,v,h-.16),(u+.095*cos(b),v+.095*sin(b),h+.12),.035,col,6,.175)
            rod((u+.095*cos(b),v+.095*sin(b),h+.12),(u,v,h+.2),.175,col,6,.02)
    shine(lamps,0,.36,1.5,warm,3.68)


def decanter(u,v,z,scale,mat):
    for h,r,t,top,m in [(0,.091,.034,.09,gold),(.034,.097,.198,.093,mat),
                        (.232,.093,.075,.035,mat),(.307,.035,.106,.034,mat),
                        (.413,.042,.038,.042,gold),(.451,.026,.047,.056,mat)]:
        rod((u,v,z+h*scale),(u,v,z+(h+t)*scale),r*scale,m,10,top*scale)


def goblet(u,v,z):
    drum(u,v,z,.058,.013,gold)
    drum(u,v,z,.013,.103,gold)
    rod((u,v,z+.097),(u,v,z+.208),.027,nickel,12,.073)
    drum(u,v,z+.21,.074,.013,gold)
    drum(u,v,z+.223,.063,.002,wine)


def atrium(lamps):
    cascade(lamps)
    for s in [-1,1]:
        blossom(lamps,59.237+s*6.53,121.58,s)
        mural(lamps,59.237+s*13.38,109.75,-90*s,5.23,1.07)
        box(0,.85,.16,5.02,1.27,.26,bronze,.34,.05)
        box(0,.57,.38,4.81,.44,.69,wine,.2,.12)
        for i in range(-2,3):
            box(i*.92,1.07,.39,.92,.96,.23,wine,.104,.076)
        for j in [-1,1]:
            box(j*2.31,1.03,.36,.37,1.22,.48,wine,.18,.121)
            box(j*1.88,.9,.62,.55,.29,.43,ivory,.125,.094)
            drum(j*1.37,2.14,0,.31,.079,bronze,24)
            drum(j*1.37,2.14,.07,.118,.55,gold,16)
            drum(j*1.37,2.14,.61,.48,.088,jade,32)
            cage(j*1.37,2.14,.698,.126,opal,gold)
            goblet(j*1.37+.28,2.14,.698)
    mural(lamps,59.237,96.35,180,7.46)
    frame(59.237,109.754)
    for r,h in [(2.09,.205),(1.94,.317),(1.82,.408),(1.67,.515)]:
        band(0,0,h,r,.099,.057,gold,72,pi*.62,1.76*pi)
    for i in range(24):
        frame(59.237,109.754,0,i*15)
        box(0,2.14,2.806,.155,.49,.114,bronze)
        drum(0,2.22,2.763,.057,.07,opal)
        if i in [4,8,16,20]:
            drum(0,1.97,.22,.164,.62,onyx,16)
            cage(0,1.97,.84,.19,opal,gold)



def berth(lamps,x,y,angle,fabric,private=True):
    """Keep the bedding inside the old mattress footprint, head at +u."""
    frame(x,y,0,angle)
    box(0,0,.12,2.53,1.5,.216,onyx,.14,.058)
    box(0,0,.32,2.56,1.51,.055,bronze,.13,.018)
    box(-.07,0,.37,2.4,1.465,.174,ivory,.15,.076)
    box(.96,0,.39,.32,1.56,.86,fabric,.139,.099)
    for s in [-1,1]:
        box(.582,s*.327,.54,.45,.633,.191,ivory,.15,.084)
        drum(.98,.759*s,.24,.062,1.11,gold)
    # Folded coverlet drapes down the sides and follows the curve of the roll.
    def fold(u,j):
        a = max(0,abs(j)-6)*pi/7
        h = .583-.144*(1-cos(a))+.014*sin(14*u+j*.57)+.009*cos(j*2.41)
        v = .108*min(6,abs(j))+.126*sin(a)
        return d.world(u,v if j>0 else -v,h)
    for i in range(20):
        u = -1.214+i*.075
        for j in range(-11,11):
            quad(fold(u,j),fold(u+.075,j),fold(u+.075,j+1),fold(u,j+1),
                 gold if i in [2,15] else fabric,True)
    box(.243,0,.572,.192,1.46,.093,fabric,.073,.042)
    if private:
        box(1.057,0,1.18,.37,2.14,1.43,onyx,.11,.059)
        for i in range(-4,5):
            box(.864,i*.217,1.28,.15,.205,1.23,fabric,.067,.04)
        for h in [1.22,2.49]:
            box(.81,0,h,.15,2.13,.066,gold)
        for s in [-1,1]:
            box(.984,s*.971,.68,.49,.33,.09,bronze,.062,.028)
            cage(.93,s*.97,.77,.135,opal,gold)
        shine(lamps,.54,.62,1.24,warm,2.36)


def tray(x,y,z,variant):
    frame(x,y,z)
    drum(0,0,0,.64,.028,bronze,32)
    drum(0,0,.028,.608,.013,jade,32)
    decanter(-.23,.16,.041,1.16,[jade,bronze,wine][variant%3])
    for s in [-1,1]:
        goblet(.23,s*.29,.041)
    if variant%2:
        cage(-.14,-.23,.041,.142,opal,bronze)
    else:
        for i in range(5):
            box(.12+i*.078,.044-.047*i,.043+i*.003,.153,.106,.003,
                ivory if i%2 else wine,.014)


def cellar(lamps,x,y,angle):
    frame(x,y,0,angle)
    box(0,.17,.04,5.26,.58,3.39,onyx,.127,.036)
    box(0,.48,.08,5.38,1.08,.91,jade,.146,.053)
    for i in range(-2,3):
        box(i,.997,.22,.918,.098,.65,bronze,.047,.019)
        box(i,1.05,.28,.806,.044,.54,onyx)
        box(i,1.09,.622,.27,.083,.049,gold)
    for i in [-3,-1,1,3]:
        box(i*.837,.54,1.04,.124,.68,2.29,bronze,.04,.019)
        box(i*.837,.884,1.06,.035,.032,2.21,gold)
    for j in range(4):
        z = .986+j*.761
        box(0,.58,z,5.5,.97,.117,bronze,.071,.023)
        box(0,.87,z-.039,4.92,.107,.041,opal)
        if j<3:
            for k in range(3):
                for i in range(5):
                    u = 1.674*(k-1)+.272*(i-2)
                    size = 1+.16*sin(31*i+8*j+k)
                    decanter(u,.731,z+.118,size,[jade,bronze,wine,nickel][(i//2+j+k)%4])
    for u in [-1.63,0,1.63]:
        shine(lamps,u,1.2,2.28,warm,3.13)


def suite(lamps,x,y,i):
    if i==3:
        cellar(lamps,x,78.85,180)
        for j,v in enumerate([81.45,85.96,90.03]):
            tray(x,v,.74,j)
        return
    facing = 0 if i<2 else 180
    sign = 1 if i<2 else -1
    fabric = [wine,cloth("245255"),cloth("573567")][i]
    for v in [1.88,-1.88,-5.63]:
        berth(lamps,x+sign*3.76,y-sign*v,facing,fabric)
    mural(lamps,x-sign*4.51,y+sign*(1.52 if i<2 else .42),sign*90,4.93)
    if i<2:
        tray(x-2.29,113.28,.744,i)
        tray(x+2.675,108.18,.744,i+1)
    else:
        tray(78.98,91.11,.744,1)
        tray(83.42,87.56,.668,2)
    # Silk canopy and gathered ends above the lockboxes.
    frame(x,y,0,facing)
    for s in [-1,1]:
        for j in range(12):
            u = s*(.21+j*.302)
            end = 3.06-.68*sin(j*pi/11)
            drum(u,-6.86+.064*sin(j*2.76),end,.179,3.68-end,fabric)
            drum(u,-6.86+.064*sin(j*2.76),end,.182,.047,gold)
    box(0,-6.86,3.596,7.71,.65,.172,bronze,.067,.03)

def banquet(lamps,x,y,z,angle,colour):
    frame(x,y,z,angle)
    box(0,0,.001,.61,4.43,.009,colour)
    for s in [-1,1]:
        box(s*.264,0,.012,.022,4.39,.005,gold)
        for j in range(-1,2):
            u,v = .472*s,j*1.386
            drum(u,v,0,.195,.021,nickel,24)
            band(u,v,.021,.203,.024,.016,gold,24)
            box(u,v,.026,.205,.091,.032,ivory,.026,.01)
            goblet(s*.369,v+.34*s,0)
            for side in [-1,1]:
                box(u,v+side*.246,0,.276,.023,.014,gold)
        cage(0,s*1.88,.011,.142,opal,gold)
        shine(lamps,0,s*1.88,.49,warm,2.3)
        decanter(0,s*.966,.011,1.03,jade)
    rod((0,0,.01),(0,0,.161),.127,bronze,24,.347)
    band(0,0,.155,.364,.039,.037,gold,32)
    for j in range(3):
        for i in range(10-j*4):
            a = i*tau/(10-j*4)+j*.34
            u,v = (.254-j*.089)*cos(a),(.254-j*.089)*sin(a)
            def fruit(t):
                return (u,v,.226+j*.127-.092*cos(pi*t/5))
            for k in range(5):
                rod(fruit(k),fruit(k+1),.093*sin(pi*k/5),
                    [wine,metal("d48726"),metal("92a449")][(i+j)%3],9,.093*sin(pi*(k+1)/5))


def baths(lamps):
    for y in [124.46,127.34,130.21]:
        frame(109.62,y,0,-90)
        box(0,1.412,.111,1.49,2.79,.01,pool)
        for s in [-1,1]:
            box(.80*s,1.42,.231,.087,2.81,.022,gold)
            drum(.576*s,.17,.123,.088,.33,bronze)
            cage(.576*s,.17,.453,.13,opal,gold)
        box(0,.001,.15,1.73,.28,2.69,jade,.092,.04)
        for i in range(-3,4):
            drum(i*.217,.167,.14,.076,2.65,bronze if i%2 else gold)
        for h in [1.51,2.81]:
            box(0,.206,h,1.87,.54,.104,bronze,.091,.036)
            box(0,.43,h-.034,1.59,.052,.039,opal)
        box(0,.251,.117,.667,.071,1.404,(-59.10,0.,0.))
        shine(lamps,0,.81,.78,[.14,.72,.69],3.07)
    for y in [134.52,137.4]:
        for x,angle in [(101.35,180),(108.92,0)]:
            berth(lamps,x,y,angle,cloth("396262"),False)


def passage(lamps):
    # Long central axis, between the hangar approach and the guest wing.
    frame(52,90.82,0,90)
    box(0,0,.01,2.19,32,.009,wine)
    for s in [-1,1]:
        for u in [.904,1.041]:
            box(s*u,0,.02,.026,31.96,.006,gold)
        for v in [-12,-4,4,12]:
            box(s*3.961,v,.08,.667,.704,3.49,onyx,.12,.056)
            for j in range(-2,3):
                drum(s*3.617,v+j*.132,.192,.071,3.368,bronze if j%2 else gold)
            cage(s*3.453,v,1.49,.167,opal,gold)
            shine(lamps,s*3.197,v,1.81,warm,4.05)
    for x,side in [(44,1),(52,-1),(60,1)]:
        mural(lamps,x,90.82+side*4.041,0 if side==1 else 180,5.23)


def utility(lamps,room):
    # Service conduits run high across the cargo hold and detention wing.
    x,y,length,angle,h = {
        '13a':(22.45,108.62,18.22,0,3.47),
        '14a':(48.37,145.6,12.1,90,4.56),
    }[room]
    frame(x,y,0,angle)
    # Suspended work lights above the centre aisle, clear of the cages.
    top = 9 if room=='14a' else 5.25
    for u in [-length*.279,0,length*.279]:
        for j in [-1,1]:
            rod((u+j*1.08,0,h),(u+j*1.08,0,top),.044,shadow)
            box(u+j*1.08,0,h,.154,1.46,.27,bronze,.06,.025)
        box(u,0,h-.29,2.91,1.37,.345,dark,.129,.061)
        box(u,0,h-.34,2.76,1.17,.081,bronze,.082,.031)
        box(u,0,h-.48,2.41,.94,.147,opal,.04,.027)
        for j in range(-6,7):
            box(u+j*.191,0,h-.515,.037,1.025,.082,shadow)
        for j in [-1,1]:
            box(u,j*.528,h-.517,2.57,.092,.228,dark)
        shine(lamps,u,0,h-.692,[.88,.62,.46],5.95)
    for s in [-1,1]:
        v = s*3.49
        box(0,v,h,length,.92,.197,dark)
        for j in range(-1,2):
            rod((-length*.5,v+j*.236,h),(length*.5,v+j*.236,h),.111,
                bronze if j==0 else shadow,12)
        for i in range(-2,3):
            u = i*length*.203
            box(u,v,h-.25,1.34,.805,.18,shadow,.077,.027)
            box(u,v,h-.28,1.13,.534,.042,amber)
            for k in range(-3,4):
                box(u+k*.148,v,h-.302,.027,.668,.034,dark)
            shine(lamps,u,v,h-.439,warm,4.86)
            box(u,v,h+.129,.194,.308,4.39 if room=='14a' else 1.74,dark)


def detail(lamps,room):
    tables = {
        '07a': (69.362,131.504,.754,0,wine),
        '08a': (82.862,135.341,.759,90,cloth("195250")),
        '09a': (28.494,86.957,.754,0,cloth("37344e")),
    }
    if room in tables:
        banquet(lamps,*tables[room])
        if room=='08a':
            cellar(lamps,82.86,140.01,0)
    elif room=='06a':
        baths(lamps)
    elif room=='11a':
        for x in [20.98,24.74,28.49]:
            berth(lamps,x,123.66,90,cloth("344356"),False)
    elif room=='12a':
        berth(lamps,22.61,132.279,180,wine)
        tray(29.891,133.78,.756,1)
    elif room=='01b':
        passage(lamps)
    elif room=='01d':
        mural(lamps,109.17,101.22,-90,4.78)
    elif room in ('13a','14a'):
        utility(lamps,room)
