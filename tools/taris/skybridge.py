"""Upper City North. An open market on the bridge and a wider eastern arcade."""
from math import pi, sin, cos, tau
from pathlib import Path
import district as d
from district import box, face, drum, person, group, solid, palm, bench, stall
import frontage
from cantina import light

bone = d.metal('c6ab91')
ceramic = d.metal('704b47')
enamel = d.glass('2b3540')
copper = d.metal('c18350')
ember = d.lamp('ff9747')
opal = d.lamp('ffdd9e')
aqua = d.lamp('55d6dc')
warm = [1.24,.55,.21]
cool = [.16,.67,.91]


def span(x,lights,index):
    # A pair of swept steel ribs with deep intrados and luminous reveals.
    # Their ends meet the parapets outside the walking lanes.
    def point(t,u,r):
        arch = sin(t)
        return (x+u+.58*arch*arch,97.5+(7.46+r)*cos(t),
                1.84+(3.56+r)*arch+.57*arch**6)
    section = [(-.52,.21,bone),(-.47,.26,copper),(-.36,.26,copper),(-.36,.17,ceramic),
               (.36,.17,enamel),(.36,.26,ceramic),(.47,.26,copper),(.52,.21,copper),
               (.52,-.14,bone),(.46,-.21,copper),(.34,-.21,d.iron),(.29,-.21,opal),
               (.25,-.17,d.brass),(.25,-.13,copper),(-.25,-.13,enamel),(-.25,-.17,d.iron),
               (-.29,-.21,copper),(-.34,-.21,opal),(-.46,-.21,d.iron),(-.52,-.14,copper)]
    for j in range(60):
        a,b=pi*j/60,pi*(j+1)/60
        for k,(u,r,c) in enumerate(section):
            v,z,_=section[k-1]
            if j%10==0 and abs(u)<.27:c=copper
            d.quad(point(a,v,z),point(a,u,r),point(b,u,r),point(b,v,z),c,True)
    for s in (-1,1):
        group(x,97.5+s*7.46,s)
        solid(0,0,1.38,.764,2.24)
        for z,w,l,height,c in [(0,1.72,.97,.34,enamel),(.31,1.55,.872,.11,copper),
                              (.42,1.33,.751,1.17,bone),(1.58,1.39,.78,.071,d.brass),
                              (1.64,1.45,.794,.084,ember),(1.72,1.34,.71,.185,enamel)]:
            box(0,0,z,w,l,height,c,.164,.037)
        box(0,.414,.528,.962,.163,.971,d.iron,.066,.012)
        for k in range(7):
            face(0,.499,.614+.114*k,.699,.045,aqua if k==5 else copper)
        light(lights,d.world(0,.87,1.78),cool,3.84)
        # Twin lower fins and a coloured light at the spring of each arch.
        for sign in (-1,1):
            for j in range(24):
                a,b=j/24,(j+1)/24
                def pt(t,offset):
                    return d.world(sign*(.31+1.44*t**1.56+offset),.024+1.314*t*t,
                                   1.832+2.42*t-.55*t*t)
                for u,v,c in [(0,.135,copper),(.135,.178,opal),(.178,.277,enamel)]:
                    d.quad(pt(a,u),pt(a,v),pt(b,v),pt(b,u),c,True)
    group(x+.57,97.5)
    box(0,0,5.648,1.29,2.36,.428,enamel,.247,.086)
    box(0,0,5.578,1.16,2.155,.095,copper,.187,.023)
    box(0,0,5.532,.86,1.925,.052,opal,.154,.015)
    for j in (-1,1):
        box(0,j*.86,5.455,.968,.076,.127,d.iron)
    if index%2==0:
        # A perforated centrepiece, visible from both approaches.
        for side in (-1,1):
            def pt(a,r):
                return (x+.583+.112*side,97.5+r*cos(a),4.84+r*sin(a))
            for i in range(44):
                a,b=i*tau/44,(i+1)*tau/44
                for r,t,c in [(.714,.664,copper),(.664,.598,enamel),(.598,.564,aqua),
                              (.564,.484,enamel),(.484,.47,opal)]:
                    d.quad(pt(a,r),pt(b,r),pt(b,t),pt(a,t),c,True)
                d.quad(pt(a,.714),pt(b,.714),
                       (x+.583,97.5+.714*cos(b),4.84+.714*sin(b)),
                       (x+.583,97.5+.714*cos(a),4.84+.714*sin(a)),copper,True)
        box(0,0,5.405,.213,.146,.188,d.bronze)
        for k in range(5):
            ht=[.32,.52,.802,.52,.32][k]
            box(0,(k-2)*.152,4.84-ht/2,.132,.055,ht,opal if k==2 else aqua)
    light(lights,(x+.58,97.5,5.21),warm,7.67)


def rail(start,end,s):
    group((start+end)/2,97.5+s*7.43,s)
    length=end-start
    for z,depth,height,c in [(.602,.21,.156,enamel),(.748,.17,.038,ember),
                            (.786,.212,.074,copper),(.861,.127,.04,bone)]:
        box(0,0,z,length,depth,height,c)
    n=round(length/2.72)
    for i in range(n):
        u=length*((i+.5)/n-.5)
        box(u,.023,.116,.127,.273,.802,d.iron,.034)
        box(u,.013,.903,.166,.292,.049,copper,.041)
        face(u,.169,.428,.062,.31,opal)


def gallery(x,s,lights,index):
    # A scalloped bronze soffit. The inner and outer rails terminate
    # against the rising spring of each arch. Leave the central vista open.
    length=18.75
    colour = aqua if (index+s)%3==0 else opal
    def canopy(t,a,z=0.):
        bow=sin(t*pi)
        depth=6.58+.89*bow+.16*index
        radius=1.17+.859*bow
        return (x+length*t,97.5+s*(depth+radius*cos(a)),
                3.816+.54*bow+.369*sin(a)+z)
    def skin(t,u,a,b,z,c):
        d.quad(canopy(t,a,z),canopy(u,a,z),canopy(u,b,z),canopy(t,b,z),c,True)
    for j in range(48):
        a,b=j/48,(j+1)/48
        for k in range(12):
            material=[copper,enamel,d.iron,ceramic,ceramic,d.iron][k%6]
            if k in (1,10) and j%12 not in (0,11):material=colour
            skin(a,b,k*pi/12,(k+1)*pi/12,0.,material)
        for angle in (0,pi):
            for high,low,c in [(0,-.104,copper),(-.104,-.195,enamel),
                               (-.195,-.247,colour),(-.247,-.33,d.brass)]:
                d.quad(canopy(a,angle,high),canopy(b,angle,high),
                       canopy(b,angle,low),canopy(a,angle,low),c,True)
        if j%4==0:
            for k in range(16):
                skin(a,min(1.,a+.0054),k*pi/16,(k+1)*pi/16,-.064,copper)
    for t in (.25,.75):
        px,py,pz=canopy(t,pi)
        group(px,py,s)
        box(0,0,pz-.63,.086,.092,.51,d.bronze)
        drum(0,0,pz-.857,.154,.328,colour,18)
        drum(0,0,pz-.562,.209,.057,copper,18)
        drum(0,0,pz-.915,.182,.057,enamel,18)
        light(lights,(px,py,pz-.932),warm if colour==opal else cool,4.375)
    # The rear edge is cantilevered over the existing parapet.
    for t in (0.,1.):
        side=1. if t==0. else -1.
        group(x+t*length,97.5+s*7.46,s)
        for j in range(2):
            box(side*s*.14,j*.364,1.81,.213,.169,2.047,enamel,.073,.021)
            box(side*s*.146,j*.364,3.57,.44,.301,.263,copper,.059,.016)



def kiosk(x,y,s,width,trade,who,cue,lights):
    stall(x,y,width,trade,s)
    frontage.marquee(x,y,s,width,trade)
    group(x,y,s)
    # An extended curved sail in slats, with illuminated brass ends.
    for j in range(14):
        def pt(t,z):
            return d.world((t-.5)*(width+.62),z,3.527-.36*(2*t-1)**2+.067*cos(z*1.7))
        a,b=j/14,(j+1)/14
        for v,w,c in [(-1.1,1.96,ceramic if j%2 else enamel),(1.96,2.026,copper),
                      (2.026,2.062,opal)]:
            d.quad(pt(a,v),pt(b,v),pt(b,w),pt(a,w),c,True)
    for sign in (-1,1):
        box(sign*(width/2-.22),-.76,2.262,.086,.133,1.013,copper)
        box(sign*(width/2-.22),1.051,2.484,.084,.089,.834,d.brass)
    light(lights,d.world(0,1.33,2.36),warm if trade%2 else cool,4.789)
    light(lights,d.world(0,.093,2.13),warm,3.17)
    person(who,x-.44*s,y-.112*s,-s*86,'listen',.107,cue)
    person([190,269,185,186][trade],x-.594*s,y-1.972*s,s*84,'listen',cue=-cue)
    person([191,188,17,192][trade],x+.367*s,y-2.21*s,s*90,'browse',cue=1.037)


def seating(x,y,s,lights):
    bench(x,y,s,d.ruby if s>0 else d.patina)
    palm(x-2.358,y,.92)
    palm(x+2.358,y,1.16)
    d.table(x,y-s*1.31)
    person(191,x-.76,y-s*.011,-s*77,'animloop01')
    person(185,x+.76,y-s*.01,-s*112,'animloop01')
    d.light(x+3.345,y-s*.33)
    light(lights,(x+3.345,y-s*.33,1.296),warm,2.97)


def fit(room,lights):
    if room=='02g':
        # New lists so the southern export retains its own actors and clip.
        d.people=[]
        d.clips=[]
        d.rng.seed(953)
        for y in [91.46,103.54]:
            palm(125.25,y,1.18)
            d.light(126.363,y)
            light(lights,(126.363,y,1.39),warm,3.6)
    elif room=='02d':
        for j,x in enumerate([133.125,151.875,170.625]):
            span(x,lights,j)
        for s in (-1,1):
            rail(127.5,172.5,s)
            gallery(133.125,s,lights,0)
            gallery(151.875,s,lights,1)
        kiosk(141.07,91.306,-1,4.48,1,270,1,lights)
        kiosk(159.94,103.698,1,4.792,0,185,2,lights)
        palm(137.856,91.16,1.23)
        palm(144.395,91.11,.87)
        palm(156.521,103.85,.83)
        palm(163.44,103.823,1.29)
        seating(138.02,104.271,1,lights)
        seating(159.07,90.724,-1,lights)
        d.order(166.18,104.169)
        person(186,166.19,103.326,90,'usecomplp')
        person(189,151.364,91.237,27,'listen',cue=6)
        person(17,152.512,91.911,-151,'listen',cue=-6)
    else:
        for j,x in enumerate([189.375,208.125]):
            span(x,lights,3+j)
        for s in (-1,1):
            gallery(170.625,s,lights,2)
            gallery(189.375,s,lights,3)
        kiosk(181.41,104.979,1,5.09,2,233,3,lights)
        kiosk(196.72,90.148,-1,4.822,0,185,4,lights)
        kiosk(201.19,104.898,1,5.213,1,270,5,lights)
        seating(182.04,90.44,-1,lights)
        for x,y in [(177.84,104.72),(185.11,104.61),(193.29,90.26),
                    (200.23,90.19),(197.404,104.899),(204.979,104.762)]:
            palm(x,y,1.149)
        d.supplies(186.773,105.16)
        d.order(191.814,90.015,-1)
        person(186,191.817,90.917,-90,'usecomplp')
        person(189,195.112,104.24,32,'listen',cue=7)
        person(17,196.312,104.949,-148,'listen',cue=-7)
        # Start is path distance. Negative phases use the inner return lane.
        for row,phase in [(191,2),(189,18),(17,43),(186,62),(256,88),(188,109),
                          (190,142),(187,-13),(14,-32),(24,-67),(193,-106),(270,-133)]:
            person(row,173.5,97.5,phase,'cross')
        Path('pack/north-people.txt').write_text('\n'.join(d.people)+'\n')
        Path('pack/north-furniture.clip').write_text('\n'.join(d.clips)+'\n')
