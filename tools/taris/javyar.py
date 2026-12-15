"""Javyar's Cantina. Fit the original counters, card tables and occupied stage."""
import json
from math import cos, sin, tau
from pathlib import Path

import cantina as c
import district as d
from cantina import amber, blue, bronze, finish, gold, ink, marine, nickel, point
from lower import ice, pink, rubber

oxide = finish("663733", 1)
petrol = finish("21434a", 1)
raspberry = finish("a42d51", 3)
deep = finish("12212b", 4)
teal = [.085,.71,.92]
ruby = [1.12,.107,.32]
warm = [1.07,.52,.19]


def island(lights):
    # The original plinth has a 4.19 m corner radius. Keep the continuous
    # counter lip inside its footprint and below the animated sign band.
    c.drum([(4.03,.04,None),(4.2,.076,ink),(4.2,.124,bronze),(4.175,.148,blue),
            (4.175,.204,ink),(4.14,.227,nickel),(3.79,.624,petrol),
            (3.79,.685,oxide),(3.81,.709,gold),(3.81,.894,marine),
            (3.83,.923,pink),(3.878,.945,bronze),(3.878,1.016,ink),
            (3.91,1.034,gold),(3.91,1.071,bronze),(3.888,1.09,nickel),
            (3.82,1.09,deep),(3.805,1.09,amber),(3.77,1.09,deep),
            (3.75,1.09,bronze),(3.28,1.09,deep),(3.26,1.09,blue),
            (3.203,1.09,marine),(3.18,1.11,bronze),(3.04,1.11,ink)],n=144)

    # Broad hood with stepped cooling fins. Leave the old animated tube visible.
    c.drum([(3.,1.995,None),(3.29,1.995,ink),(3.33,1.976,ice),
            (3.62,1.976,bronze),(3.69,2.02,ink),(3.69,2.075,pink),
            (3.72,2.097,bronze),(3.72,2.19,oxide),(3.51,2.28,marine),
            (3.51,2.96,rubber),(3.79,3.035,bronze),(3.8,3.087,blue),
            (3.88,3.12,marine),(3.92,3.25,ink)],n=144)
    for i in range(24):
        a = i*tau/24
        side = tau/48
        c.drum([(3.5,2.245,None),(3.655,2.32,marine),(3.655,2.39,bronze),
                (3.62,2.42,ink),(3.62,2.845,petrol),(3.69,2.876,ink),
                (3.69,2.91,gold),(3.51,2.965,marine)],8,start=a-.121,end=a+.121)
        for j in range(-3,4):
            b = a+.031*j
            rad = 3.665
            h = .137+.155*cos(j*.52)**2
            col = (blue if i%6 in (2,3,4) else pink) if j%2==0 else bronze
            c.drum([(3.61,2.63-h*.5,None),(rad,2.63-h*.5,ink),
                    (rad,2.63+h*.5,col),(3.61,2.63+h*.5,ink)],2,start=b-.008,end=b+.008)
        c.drum([(3.491,2.17,None),(3.74,2.23,ink),(3.74,2.29,nickel),
                (3.702,2.34,bronze),(3.702,2.955,oxide),(3.57,3.02,ink)],
               2,start=a+side-.013,end=a+side+.013)
        c.drum([(4.148,.23,None),(4.17,.25,ink),(3.84,.623,oxide),
                (3.806,.64,bronze)],6,start=a-.087,end=a+.087)
        for k in range(3):
            r = 4.088-.066*k
            h = .342+.076*k
            c.drum([(r,h,None),(r-.04,h+.045,rubber)],4,start=a-.061,end=a+.061)
        if i%3 == 0:
            c.light(lights,point(110,110,a,4.43,1.93),teal if i%6 else ruby,4.12)
            c.light(lights,point(110,110,a,8.15,2.94),[.32,.4,.59],5.54)
        if i%2 == 0:
            x,y,z = point(110,110,a+.1,3.48,1.09)
            c.bottle(x,y,z,a,.34+.031*(i%3),(i//2)%4)
            x,y,z = point(110,110,a+.161,3.51,1.09)
            c.lathe(x,y,[(.068,z,None),(.061,z+.13,petrol),(.062,z+.147,gold),
                         (.054,z+.147,nickel),(.052,z+.125,ink),(0,z+.125,amber)],14)

    for i in range(8):
        a = tau*i/8
        for r,h,col in [(5.13,3.47,bronze),(5.34,3.53,blue),(7.85,4.1,oxide)]:
            c.drum([(r-.04,h+.22,None),(r-.04,h,ink),(r+.055,h,col),
                    (r+.055,h+.23,marine)],16,start=a+.037,end=a+tau/8-.037,both=True)
        for j in range(3):
            r = 5.95+.56*j
            c.drum([(r,3.17,None),(r+.34,3.17,amber)],4,start=a-.013,end=a+.013,both=True)


def booths(lights, centres, radius=.94):
    # Preserve the inset tops and all card, glass and food placeables.
    for i,(x,y) in enumerate(centres):
        col = blue if i%3==1 else raspberry
        r = radius
        c.lathe(x,y,[(r-.17,.392,None),(r+.024,.405,ink),(r+.034,.454,oxide),
                     (r+.026,.493,bronze),(r+.026,.637,petrol),(r+.031,.67,col),
                     (r+.054,.697,ink),(r+.05,.731,oxide),(r+.031,.757,nickel),
                     (r-.048,.757,deep),(r-.062,.757,gold),(r-.084,.757,deep),
                     (r-.084,.694,ink)],56)
        c.lathe(x,y,[(.48,.012,None),(.48,.073,bronze),(.444,.11,ink),
                     (.432,.36,marine),(.49,.401,bronze)],32)
        if (x,y) not in [(91.48,110.),(127.94,114.26)]:
            c.table_lamp(lights,x,y)
            if i%2==0:
                c.tumbler(x+.31,y-.22,blue)
            else:
                c.bottle(x-.32,y+.19,.75,-1,.32,i%4)


def rotunda(lights):
    island(lights)
    booths(lights,[(114.06,103.57),(115.53,106.86),(119.5,115.),(116.06,118.2),
                   (109.91,115.28),(104.9,119.59),(100.74,115.87),(99.72,106.27),
                   (105.73,106.78),(103.26,101.67)],1.25)
    for i in range(8):
        a = (i+.5)*tau/8
        c.light(lights,point(110,110,a,10.49,2.91),teal if i%2 else ruby,4.85)
    d.save('09a','mesh25','lts_floor02',48,24,(110,110,0),'m03ae')


def rails(lights, x, y, span, width, bays, col, tint, north=False):
    """Bolt shallow lighting trays under the tall gallery walls."""
    d.group(x,y)

    def tray(u,v,z,w,l,h,material):
        if north:
            d.box(v,-u,z,l,w,h,material,.036,.013)
        else:
            d.box(u,-v,z,w,l,h,material,.036,.013)

    step = span/bays
    for sign in (-1,1):
        v = sign*width
        tray(0,v,2.88,span,.62,.48,ink)
        tray(0,v,2.83,span,.69,.09,bronze)
        tray(0,v,2.817,span,.45,.04,col)
        tray(0,v,3.36,span,.54,.69,marine)
        tray(0,v,4.05,span,.71,.084,oxide)
        for i in range(bays):
            u = (i+.5)*step-span/2
            tray(u,v,2.801,step-.35,.53,.038,rubber)
            tray(u,v,2.773,step*.55,.106,.049,ice if col==blue else amber)
            tray(u,v-sign*.23,3.32,step-.14,.23,.71,petrol)
            tray(u,v-sign*.35,3.42,step-.25,.06,.059,col)
            for j in (-1,0,1):
                tray(u+j*.16,v-sign*.35,3.54,.068,.08,.34,bronze)
            if i%2==0:
                pos = d.world(v,-u,2.59) if north else d.world(u,-v,2.59)
                c.light(lights,pos,tint,4.67)


def disc(x,y,z,r,col):
    # A split neon disc like the blade sign outside the club.
    def at(a,radius):
        return (x+radius*cos(a),y,z+radius*sin(a))
    for i in range(64):
        if i%32 in (0,31):
            continue
        a,b = i*tau/64,(i+1)*tau/64
        d.quad(at(a,r),at(b,r),at(b,r*.90),at(a,r*.90),col,True)
    d.group(x,y)
    for j in range(-1,2):
        d.box(0,0,z+.23*j*r,.97*r,.046,.093*r,col)


def stage(lights):
    booths(lights,[(113.385,126.845),(113.62,132.11),(106.35,126.43),(106.85,130.9)])
    rails(lights,110,132.27,16.1,4.34,7,blue,[.09,.45,.75],True)
    # Follow the projecting tongue of the stage, clear of both dancers.
    rim = [(0,134.31),(.3,134.31),(.9,134.75),(1.3,135.38),(1.52,136.1),
           (1.63,136.76),(1.685,137.28),(1.7,137.72),(2.42,137.76),
           (3.06,137.92),(3.82,138.36),(4.47,139.06),(4.73,140.35)]
    for s,col,tint in [(-1,blue,teal),(1,pink,ruby)]:
        for (x,y),(u,v) in zip(rim,rim[1:]):
            for z,w,mat in [(.537,.104,oxide),(.542,.044,col)]:
                def p(a,b,k):
                    return (110+s*(a+k*w),b-k*w,z)
                d.quad(p(x,y,-1),p(x,y,1),p(u,v,1),p(u,v,-1),mat,True)
        x = 110+s*2.35
        c.lathe(x,135.61,[(0,3.52,None),(.196,3.52,ice),(.238,3.53,col),
                          (.256,3.57,nickel),(.253,3.67,ink),(.281,3.702,col),
                          (.276,3.79,bronze),(.22,4.12,marine)],32)
        c.light(lights,(x,135.61,3.38),tint,5.7,[-s*.57,.35,-1])
        c.light(lights,(110+2.7*s,138.49,2.55),tint,3.81)
    c.light(lights,(110,134.49,2.93),[1.03,.62,.42],4.8,[0,.57,-1])
    # Back wall starts behind the original musicians.
    d.group(110,140.39)
    d.box(0,0,.41,8.48,.19,4.58,ink,.084,.028)
    for i in range(-13,14):
        x = i*.306
        d.box(x,.104,.51,.26,.091,4.35,petrol,.02)
        if abs(i)>=5:
            h = 1.21+.46*cos(i*1.82)+.48*sin(i*.54)
            d.box(x,.158,2.54-h*.5,.075,.045,h,pink if i>0 else blue)
        d.box(x,.167,4.54,.194,.056,.057,amber)
    disc(110,140.2,3.05,.81,pink)
    d.save('02a','ngon17','lts_bwall04i',34,14,(110,145,0),'m03ae')


def cards(lights):
    mint = finish("42e6b0",3)
    booths(lights,[(127.94,114.26),(138.,106.21),(138.77,113.86)])
    rails(lights,132,110,15.8,4.34,7,mint,[.11,.67,.52])
    # Keep the original playing surface, chips, seats and overhead light.
    d.group(132.25,110)
    for s in (-1,1):
        d.box(0,s*.92,.552,7.76,.137,.19,petrol,.052,.023)
        d.box(0,s*.989,.631,7.48,.023,.04,mint)
        d.box(0,s*.92,.733,7.72,.124,.034,bronze,.04)
        d.box(0,s*.827,2.224,7.8,.226,.32,marine,.061,.023)
        d.box(0,s*.947,2.297,7.77,.029,.038,mint)
        for i in range(-5,6):
            d.box(i*.69,s*.84,2.196,.064,.32,.45,oxide)
            d.box(i*.69,s*.924,.76,.282,.069,.018,gold,.028)
        for z,h,r,metal in [(.57,.15,1.,petrol),(.723,.036,.98,gold),
                            (.627,.047,1.01,mint),(2.22,.18,.959,marine),
                            (2.29,.047,.963,mint)]:
            a = 0 if s>0 else tau/2
            c.lathe(132.25+s*3.73,110,[(r,z,None),(r,z+h,metal),(r-.23,z+h,metal)],
                    32,a-tau/4,a+tau/4,True)
        c.light(lights,(132.25+s*3.86,110,2.11),[.1,.67,.52],4.7)
    c.light(lights,(129.56,112.65,2.03),warm,3.49)
    d.save('01a','plane54','lts_gwall01',48,24,(140,120,0),'m03ae')


def taproom(lights):
    rails(lights,87.,110.,17.45,3.57,8,pink,[.74,.13,.29])
    booths(lights,[(87.72,105.73),(88.52,110.),(91.48,110.),(83.4,114.09)])
    # Two ranks of bottles tucked around the existing pillar behind the taps.
    d.group(80.33,110)
    d.box(0,0,.82,.24,2.38,1.6,petrol,.035,.023)
    for i in range(3):
        z = .86+i*.492
        d.box(.249,0,z,.44,2.48,.064,bronze,.04,.016)
        d.box(.47,0,z+.017,.019,2.32,.024,amber)
        d.box(.122,0,z+.113,.026,2.23,.268,raspberry if i==1 else blue)
        for j in range(-5,6):
            if (j+2*i)%7!=4:
                c.bottle(80.64,110+j*.2,z+.064,0,.295+.055*((i+j)%3),(i+j)%4)
    for s in (-1,1):
        d.box(.315,s*1.212,.83,.211,.062,1.51,oxide,.02)
        d.box(1.1,s*2.016,.664,6.15,.072,.107,bronze,.022)
        d.box(1.1,s*2.056,.705,6.13,.026,.026,amber)
        d.box(1.1,s*2.07,2.97,6.38,.116,.154,petrol,.031)
        d.box(1.1,s*2.137,3.02,6.06,.025,.037,pink)
        for i in range(5):
            c.bottle(80.52+i*.39,110+s*1.79,.82,s*tau/4,.31+.043*(i%3),i%4)
    c.light(lights,(81.8,110,1.64),warm,4.32)
    c.light(lights,(85.73,110,2.34),[.18,.63,.95],4.48)
    c.light(lights,(92.17,110,2.55),warm,4.71,[0,0,-1])
    d.save('04a','ngon32','lts_bwall04i',30,14,(75,110,0),'m03ae')


def bounty(lights):
    rails(lights,110,84.81,21.41,7.17,9,amber,[.82,.33,.11],True)
    booths(lights,[(103.08,88.15)],1.25)
    # Hang the exchanger off the original ceiling block. The raised floor
    # remains empty for the arrival camera, conversations and walk routes.
    x,y = 110,86.34
    d.group(x,y)
    for s in (-1,1):
        for v in (-2.51,2.51):
            d.box(s*1.58,v,3.56,.18,.18,1.48,oxide,.055)
        d.box(0,s*2.13,3.52,4.09,.33,.21,marine,.041,.026)
        for u in (-1.58,1.58):
            d.box(u,s*2.33,3.5,.22,.72,.23,bronze,.038,.019)
        for i in range(-5,6):
            d.box(s*3.974,.884*i,.076,.089,.658,.012,amber)
    c.lathe(x,y,[(1.97,3.42,None),(2.14,3.415,bronze),(2.19,3.468,amber),
                 (2.24,3.48,oxide),(2.28,3.52,petrol),(2.31,3.71,marine),
                 (2.33,3.78,gold),(2.21,3.82,bronze),(2.09,3.73,ink),
                 (1.97,3.42,marine)],96,both=True)
    for i in range(32):
        a = tau*i/32
        c.lathe(x,y,[(2.17,3.38,None),(2.39,3.48,bronze),(2.399,3.79,oxide),
                     (2.23,3.855,gold)],4,a-.035,a+.035,True)
    for i in range(4):
        a = i*tau/4
        c.light(lights,point(x,y,a,2.12,3.28),warm,6.19,[.22*cos(a),.22*sin(a),-1])
        for r,mat in [(2.175,bronze),(2.22,amber),(2.283,oxide)]:
            c.lathe(x,y,[(r,.081,None),(r+.025,.081,mat)],28,a+.036,a+tau/4-.036,True)
    # Raked brass fins frame the end of the hall behind Zax.
    d.group(110,73.82)
    d.box(0,0,1.02,11.46,.19,5.,ink,.058)
    for s in (-1,1):
        d.box(5.62*s,-.104,1.02,.39,.39,5.07,petrol,.069,.036)
        d.box(5.62*s,-.316,1.34,.079,.046,4.31,blue)
        c.light(lights,(110+s*3.15,75.44,3.03),[.49,.26,.14],4.91)
    for h in (1.04,5.88):
        d.box(0,-.16,h,11.46,.45,.24,bronze,.055,.029)
        d.box(0,-.396,h+.098,11.29,.035,.052,gold)
    for i in range(-16,17):
        h = 1.07+2.99*(1-abs(i)/17)**1.6
        d.box(i*.32,-.13,1.48,.245,.19,h,oxide,.043,.013)
        d.box(i*.32,-.24,1.54,.063,.046,h-.1,amber if i%3==0 else gold)
    c.light(lights,(110,76.56,2.25),[1.41,.78,.36],5.45)
    c.light(lights,(109.55,78.96,2.43),[.28,.55,.79],4.7)
    for s in (-1,1):
        c.light(lights,(110+4.28*s,76.18,2.41),teal,5.2)
    d.save('03a','mesh557','lts_bwall04i',48,24,(110,70,0),'m03ae')


def entrance(lights):
    d.group(146.23,110)
    for s in (-1,1):
        d.box(0,s*2.83,2.694,6.92,.521,.57,marine,.089,.035)
        for i in range(-2,3):
            d.box(i*1.34,s*2.83,2.656,1.19,.39,.079,bronze,.052)
            d.box(i*1.34,s*2.83,2.637,1.02,.065,.034,pink)
        c.light(lights,(146,110+s*2.42,2.42),ruby,4.59)
    c.light(lights,(143.15,110,2.44),teal,4.85)
    d.save('05a','hll25','lts_floor02',48,24,(154,120,0),'m03ae')



def fit_out():
    lights = []
    rotunda(lights)
    cards(lights)
    stage(lights)
    taproom(lights)
    bounty(lights)
    entrance(lights)
    Path('pack/javyar.json').write_text(json.dumps(lights,indent=1))
