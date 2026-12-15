"""Upper City residences and the north street. Coordinates in original room space."""
from math import sin, cos, tau
from pathlib import Path
import json

import concourse
import district as d
from cantina import amber, blue, bronze, finish, gold, ink, lathe, light, marine, pearl
from flats import angles, arc, band, frame
import suites
import northfront
import skybridge
import clinic
import workshop

ivory = finish('e2c5a2',4)
brass = finish('e7b96f',1)
opal = finish('fff1cc',3)
cedar = finish('783f32',4)
onyx = finish('242339',4)
jade = finish('266367',4)
warm = [1.19,.65,.31]
mist = [.32,.62,.91]


def medallion(u,v,z,r,colour):
    x,y,_ = d.world(u,v,z)
    lathe(x,y,[(r,z,None),(.97*r,z,gold),(.86*r,z,colour),(.81*r,z,brass),
               (.64*r,z,onyx),(.62*r,z,brass),(0,z,colour)],48)
    for k in range(16):
        a = k*tau/16
        def pt(angle,rho):
            return x+r*rho*cos(angle),y+r*rho*sin(angle),z+.001
        d.quad(pt(a,.29),pt(a-.095,.67),pt(a,.79),pt(a+.095,.67),brass)


def ceiling_lamp(lights,u,v,z):
    for h,r,b,c in [(0,.47,.045,brass),(.044,.64,.066,opal),(.11,.75,.045,gold),
                    (.155,.89,.094,onyx),(.249,.94,.048,brass),(.296,.87,.14,marine)]:
        d.drum(u,v,z+h,r,b,c,40)
    d.drum(u,v,z-.014,.34,.02,pearl,40)
    light(lights,d.world(u,v,z-.12),warm,4.85)


def corridor(lights,module):
    north = module=='m02ad'
    names = [165,261,245,229 if north else 228,213,196,181,143 if north else 144]
    origins = [(97.5,120),(105,127.5),(120,127.5),(127.5,120),
               (127.5,105),(120,97.5),(105,97.5),(97.5,105)]
    stone = jade if north else cedar
    for i,name in enumerate(names):
        for j in range(4):
            a = 135-45*i+j*11.25
            frame(a,26.25)
            for s in (-1,1):
                for offset,z,r,c in [(1.67,3.084,.097,onyx),(1.56,3.075,.038,brass),
                                     (1.41,3.096,.042,pearl),(1.32,3.115,.026,gold)]:
                    arc(a,26.25+s*offset,z,r,c)
                band(a,26.25+2.04*s-.167,.006,.334,stone)
                for k in (-1,1):
                    band(a,26.25+2.04*s+.146*k-.012,.009,.024,brass)
                band(a,26.25+1.692*s,.006,.043,gold)
                d.box(1.86*s,0,3.112,.105,2.59,.135,brass,.032,.012)
            if j%2==0:
                ceiling_lamp(lights,0,0,2.862)
            else:
                d.box(0,0,3.161,3.02,1.24,.09,onyx,.57,.021,6)
                d.box(0,0,3.14,2.86,1.08,.036,brass,.51,.01,6)
                d.box(0,0,3.119,2.713,.956,.025,stone,.47,.009,6)
                d.box(0,0,3.108,2.24,.079,.024,pearl,.039)
            if not j and a%360 in [t%360 for t in angles]:
                medallion(0,0,.009,1.384,stone)
                for s in (-1,1):
                    d.box(s*2.54,3.343,.061,.208,.198,2.47,onyx,.055,.024)
                    d.box(s*2.54,3.234,.17,.104,.045,2.231,brass,.021)
                    d.box(s*2.54,3.204,.42,.047,.027,1.738,opal)
                light(lights,d.world(0,2.93,2.28),mist,3.48)
            concourse.gallery(lights,a,i,j,north)
        count = 198 if i in (1,4) else 96 if north and i==7 else 196
        d.save('09'+chr(97+i),'object'+str(name),'lts_pwall01i',count,48 if count==96 else 96,
               (*origins[i],0),module)


def pendant(lights,v,ceiling=11.25):
    x,y,_ = d.world(0,v,0)
    for r,z in [(1.68,3.85),(1.31,3.57),(.81,3.29)]:
        lathe(x,y,[(r-.16,z,None),(r,z,brass),(r,z+.047,bronze),
                   (r,z+.159,pearl),(r,z+.204,brass),(r-.16,z+.204,gold),
                   (r-.16,z+.159,gold),(r-.16,z+.047,opal),(r-.16,z,bronze)],64)
        for k in range(6):
            a = k*tau/6
            d.drum((r-.06)*cos(a),v+(r-.06)*sin(a),z+.201,.019,ceiling-z-.201,brass)
    d.drum(0,v,3.004,.033,ceiling-3.004,brass)
    d.drum(0,v,2.983,.229,.409,opal,32)
    d.drum(0,v,2.967,.24,.048,brass,32)
    light(lights,d.world(0,v,2.92),warm,7.2)




def residences(lights,module):
    north = module=='m02ad'
    corridor(lights,module)
    suites.build(lights,module,angles)
    frame(-90,30.76)
    medallion(0,5.2,.009,1.94,jade if north else cedar)
    for s in (-1,1):
        d.box(s*2.52,5.23,.006,.117,6.07,.005,brass)
        d.box(s*2.49,5.23,3.07,.135,5.97,.25,bronze)
        d.box(s*2.49,5.23,3.042,.113,5.96,.051,pearl)
    pendant(lights,5.2,17.25)
    node = ('hll02d','lts_pwall01i',56,28) if north else ('hll25','lts_floor01',48,24)
    d.save('06a',*node,(112.5,60,0),module)


def north_street(lights,module):
    def axes(x,y):
        d.world = lambda u,v,z: (x+u,y-v,z)

    # Twin inlaid navigation strips along the spans between the existing
    # raised centre lights. Break them at the cross streets and lift.
    for room,name,nv,nt,origin,start,end,lamps in [
        ('02g','mesh773',203,97,(97.5,82.5),93.75,127.5,[99.375]),
        ('02d','mesh02',96,48,(150,82.5),127.5,172.5,[129.375,148.125,166.875]),
        ('02e','line02',292,140,(247.5,97.5),172.5,220.5,[185.625,204.375])]:
        axes(0,97.5)
        for s in (-1,1):
            d.box((start+end)/2,s*3.516,.005,end-start,.152,.004,bronze)
            d.box((start+end)/2,s*3.466,.009,end-start,.026,.003,brass)
            for j in range(int((end-start)/3.75)):
                x = start+1.875+3.75*j
                d.box(x,s*3.516,.01,1.15,.065,.012,blue if j%3 else pearl)
        for x in lamps:
            light(lights,(x,97.5,.48),mist,4.35)
        if room=='02g':
            for y in (89,106):
                light(lights,(105.86,y,2.38),mist,6.3)
        skybridge.fit(room,lights)
        northfront.fit(room,lights)
        d.save(room,name,'lts_pwall01' if room!='02e' else 'lts_bwall04',nv,nt,(*origin,0),module)

    # Each street elevation sets its own local frame.
    for room,name,nv,nt,origin,start,end in [
        ('03a','mesh487',90,42,(135,112.5),120,142.5),
        ('01a','object32',407,180,(75,172.5),142.5,217.5)]:
        axes(112.5,0)
        for s in (-1,1):
            d.box(s*3.52,-(start+end)/2,.006,.16,end-start,.006,marine)
            for i in range(int((end-start)/3.75)):
                d.box(s*3.52,-start-1.875-i*3.75,.013,.062,1.35,.012,amber)
        if room=='03a':
            light(lights,(112.5,131.25,5.2),mist,8.7)
        northfront.fit(room,lights)
        d.save(room,name,'lts_pwall01',nv,nt,(*origin,0),module)

    # The droid showroom is recessed below the sunlit street.
    axes(0,62.625)
    for s in (-1,1):
        d.box(109.5,s*2.158,.007,19.5,.222,.005,onyx)
        d.box(109.5,s*2.158,.012,19.5,.039,.004,brass)
        for i in range(5):
            x = 101.25+4.125*i
            d.box(x,s*2.48,2.819,2.88,.26,.12,marine,.115,.021)
            d.box(x,s*2.48,2.791,2.594,.146,.035,blue if s>0 else pearl,.062,.013)
            light(lights,d.world(x,s*2.48,2.54),mist if s>0 else warm,4.81)
    workshop.fit_out(lights)
    d.save('01b','drdst042','lts_bwall04',72,36,(105,45,0),module)


def south_interiors(lights):
    # Stay above the treatment tables, tanks, merchant counter and doors.
    for room,node,nv,nt,ox,x,y,span,z in [
        ('02g','object28',88,44,195,184.5,66.375,18.,2.84),
        ('02h','object30',48,22,180,161.625,66.375,14.,2.84),
        ('02j','object40',40,20,45,65.25,67.5,10.,3.52)]:
        shop = room=='02j'
        d.world = lambda u,v,h: (x+u,y-v,h)
        for s in (-1,1):
            d.box(0,s*2.48,z,.98*span,.247,.175,marine,.117,.032)
            d.box(0,s*2.48,z-.032,.96*span,.141,.044,brass if shop else blue,.065)
            for k in (-1,0,1):
                u = span*.34*k
                d.box(u,s*2.48,z-.069,1.94,.146,.051,pearl if shop else opal,.054)
                if shop:
                    for t in (-.79,.79):
                        d.drum(u+t,s*2.48,z+.132,.025,1.22,bronze)
                source = warm if shop or s<0 else mist
                light(lights,d.world(u,s*2.48,z-.22),source,5.06)
            d.box(0,s*3.26,.008,span,.09,.006,brass if shop else marine)
        clinic.fit_out(room,lights)
        d.save(room,node,'lts_pwall01' if shop else 'lts_bwall04',nv,nt,
               (ox,67.5 if shop else 52.5,0))


def foyer(lights):
    d.world = lambda u,v,h: (146.22+u,110-v,h)
    medallion(0,0,.012,2.13,cedar)
    for s in (-1,1):
        d.box(0,s*2.46,.009,7.41,.105,.006,brass)
        d.box(0,s*2.46,2.92,6.124,.16,.41,bronze,.049,.02)
        d.box(0,s*2.46,2.887,6.113,.078,.042,amber)
        light(lights,d.world(0,s*2.43,2.6),warm,4.5)
    concourse.foyer(lights)
    d.save('05a','hll25','lts_floor02',48,24,(154,120,0),'m02ae')
    return lights



def fit_out():
    for module in ('m02aa','m02ad','m02ab'):
        lights = []
        if module=='m02ab':
            north_street(lights,module)
        else:
            residences(lights,module)
        Path('pack/upper-'+module[-2:]+'.json').write_text(json.dumps(lights,indent=1))
