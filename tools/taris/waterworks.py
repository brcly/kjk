"""Drain rings, pressure galleries and the abandoned sorting hall."""
from math import pi, cos, sin
import runoff
from foundry import (
    amber, band, box, cable, cage, cold, copper, danger, dark, drum, frame, ice,
    nickel, ochre, pipe, piping, red, rig, rod, rust, save, shadow, shine, steel,
    warm, worn,
)


def pump(lamps, x, y, z, tower=False):
    # Suspended over the open octagonal well. Keep the inner lip behind
    # the grate and the overhead service deck above the falling water.
    frame(x, y, z)
    for h, r, w, t, mat in [
            (4.12, 8.92, .42, .28, rust), (4.4, 9.1, 1.82, .21, steel),
            (4.61, 8.93, 1.6, .7, worn), (5.31, 9.14, 1.8, .19, copper),
            (4.74, 8.97, .07, .075, amber), (5.1, 8.97, .07, .047, ochre),
            (5.67, 8.98, .06, .07, dark), (6.41, 8.98, .06, .07, steel)]:
        band(0, 0, h, r, w, t, mat, 80)
    if not tower:
        for h, r, width, depth, mat in [
                (-1.22, 8.02, .77, 1.24, pipe), (-.14, 8.15, .98, .27, rust),
                (.13, 8.07, .55, .14, ochre), (-.7, 8.11, .34, .12, ice),
                (1.07, 8.07, .11, .11, steel), (.57, 8.04, .06, .06, rust)]:
            band(0, 0, h, r, width, depth, mat, 80)
        # A stack of screens and radial impellers down in the sump.
        drum(0, 0, -11, 2.26, 9.7, pipe, 48)
        for h in [-6, -3.3, -1.64]:
            drum(0, 0, h, 2.62, .4, worn, 48)
            band(0, 0, h+.36, 2.54, .14, .12, ice, 48)
        drum(0, 0, -1.25, 2.35, .18, rust, 48)
        for j in range(12):
            band(0, 0, -1.09, 2.17, 1.55, .09, worn, 4, j*pi/6, .453)
        drum(0, 0, -1.15, .66, .36, copper, 24)
    for i in range(32):
        a = i*11.25
        frame(x, y, z, a)
        box(0, 8.94, 5.42, .085, .09, 1.02, dark)
        box(0, 8.71, 4.27, .22, .84, 1.27, rust, .04, .04, 1)
        for h in [4.48, 5.27]:
            rod((0, 9.08, h), (0, 9.19, h), .062, nickel, 6)
        if not tower:
            box(0, 8, .18, .11, .11, .98, worn)
            box(0, 8.04, .23, .17, .17, .2, dark)
            rod((0, 2.1, -1.9), (1.4, 7.6, -3.75), .31, steel, 6, .09)
            if i%4 == 1:
                cage(0, 8, 1.16, .11, amber)
        if i%2:
            for u, size, mat in [(-.51, .23, copper), (0, .19, pipe), (.39, .12, rust)]:
                drum(u, 12.82, -.66, size, 16, mat)
                for h in [.45, 2.78, 5.83, 8.42]:
                    drum(u, 12.82, h, size*1.28, .19, steel)
            rod((0, 8.94, 4.38), (0, 13.96, 5.74), .34, worn, 6)
            rod((0, 8.94, 5.39), (0, 13.96, 9.1), .17, dark)
            cable((.13, 9, 4.21), (.1, 13.3, 4.98), .8, .049)
            drum(0, 8.63, 3.87, .32, .45, shadow)
            cage(0, 8.63, 3.21, .24, amber if i%4==1 else ice)
            if i%4==1:
                shine(lamps, 0, 9.25, 2.95, warm, 6.1)
            else:
                shine(lamps, 0, 7.58, 2.85, cold, 7.6)
        elif i%4==0:
            drum(0, 8, 5.46, .13, 14, steel)
            box(0, 8.2, 3.86, 1.36, .65, .4, shadow, .1, .08)
            box(0, 8.54, 3.96, 1.16, .048, .12, ice)
            if not tower:
                shine(lamps, 0, 6.93, -.75, cold, 6.4)


def regulator(u, s):
    # Handwheel, pressure dial and the feed from the low line.
    drum(u, s*1.87, .6, .087, .83, pipe)
    drum(u, s*1.87, 1.06, .145, .113, steel)
    def stem(h, y, depth, r, mat):
        rod((u, s*y, h), (u, s*(y-depth), h), r, mat, 16)
    stem(1.46, 1.97, .24, .147, dark)
    stem(1.46, 1.73, .015, .125, nickel)
    rod((u, 1.707*s, 1.46), (u+.075, 1.707*s, 1.5), .012, shadow, 5)
    stem(.98, 1.92, .32, .073, copper)
    for j in range(16):
        a, b = j*pi/8, (j+1)*pi/8
        p = (u+.25*cos(a), 1.6*s, .98+.25*sin(a))
        rod(p, (u+.25*cos(b), 1.6*s, .98+.25*sin(b)), .031, ochre, 6)
        if j%4==0:
            rod(p, (u, 1.61*s, .98), .026, rust, 6)



def gallery(lamps, x, y, z, length, yaw=0, alarm=False):
    frame(x, y, z, yaw)
    end = length*.5
    count = max(1, round(length/3.75))
    span = length/count
    for s in [-1, 1]:
        piping(-end, end, s*1.96, .59, .134, copper if s<0 else pipe)
        piping(-end, end, s*1.94, .91, .07, worn)
        piping(-end, end, s*1.19, 2.94, .119, rust)
        box(0, 1.86*s, .008, length, .17, .048, worn)
        for i in range(count):
            u = -end+(i+.5)*span
            box(u, s*1.845, .058, span*.81, .065, .012, ochre)
            box(u, 1.96*s, .12, .14, .17, 2.12, rust, 0, .02)
            rod((u, 1.96*s, 2.14), (u, 1.02*s, 3.19), .15, steel, 6)
            box(u, 1.895*s, .39, .22, .28, .45, dark)
            for h in [.46, .7]:
                box(u, 1.73*s, h, .12, .066, .054, nickel)
            for j in range(4):
                box(u+j*.19-.285, 1.89*s, 1.96, .039, .085, .25, dark)
            box(u, s*1.98, 1.92, 1.19, .09, .33, dark, .04, .024, 1)
            col = red if alarm else (amber if (i+s)%3 else ice)
            box(u, 1.93*s, 1.98, 1.04, .062, .18, col)
            if (i+s)%3==0:
                regulator(u+.69, s)
                box(u-.64, s*1.88, 1.02, .73, .19, .61, worn, .071, .03)
                for j in range(8):
                    box(u-.84+j*.059, s*1.77, 1.13, .029, .05, .31, shadow)
                box(u-.64, s*1.77, 1.52, .42, .04, .041, red)
                cable((u-.64, 1.83*s, 1.58), (u-1.42, 1.79*s, 2.31), .39)

            if s==1:
                box(u, 0, 2.99, .26, 2.45, .21, rust, 0, .044)
                cable((u-.38*span, -.8, 3.1), (u+.4*span, -.72, 3.09), .45+i%2*.19, .029)
                if i%2==0 or count==2:
                    shine(lamps, u, 1.44*(1-i%3), 1.89, danger if alarm else
                          (warm if col==amber else cold), 4.8)


def cross_gallery(lamps, x, y, z, length, branches):
    # The floor grates turn through 3.90 m openings on both sides. Break
    # both layers of fittings here, including the drains and arch feet.
    starts = [x - length/2] + [u + 2.5 for u in branches]
    ends = [u - 2.5 for u in branches] + [x + length/2]
    for left, right in zip(starts, ends):
        gallery(lamps, (left+right)/2, y, z, right-left)
        runoff.gallery(lamps, (left+right)/2, y, z, right-left)
    for centre in branches:
        frame(centre, y, z)
        for s in (-1, 1):
            for u in (-2.5, 2.5):
                # Turn each feed into the deck at the edge of the opening.
                drum(u, 1.96*s, .02, .146, .95, pipe)
                for h in (.06, .49, .85):
                    drum(u, 1.96*s, h, .188, .104, copper)
                drum(u, 1.96*s, .96, .15, .06, ochre)
            piping(-2.5, 2.5, 1.19*s, 2.94, .119, rust)
        shine(lamps, 0, 0, 2.65, cold, 5.45)



def sorting_hall(lamps):
    # Raise the gantries above the encounter and leave the bait pile clear.
    frame(237,310.6,23.96)
    for s in [-1,1]:
        for j in range(3):
            piping(-17,17,s*(9+j*.87),11.54+j*.58,.38,[copper,worn,rust][j],5)
    for i,u in enumerate([-15,-7,1,9,17]):
        box(u,0,12.67,.88,32,1.16,rust,0,.14)
        for s in [-1,1]:
            rod((u,s*8,12.83),(u,s*15.6,8.91),.26,steel)
            cable((u,s*8,12.61),(u,s*.3,12.5),1.74 if i==2 else 1.23,.063)
            for k in [-.84,.84]:
                drum(u+k,s*6,8.69,.068,4.48,shadow,6)
            box(u,s*6,8.46,2.61,.96,.51,dark,.14,.09)
            box(u,s*6,8.37,2.33,.88,.19,red if i==2 else amber)
            shine(lamps,u,s*6,8.21,[1.08,.32,.18] if i==2 else [1.03,.64,.34],12.7)
    runoff.hall(lamps)


def auxiliary(lamps, x, y, z, warning=False):
    # Suspended extraction hood with a recessed impeller and radial guards.
    frame(x,y,z)
    for h, r, w, t, mat in [
            (2.94,1.61,.17,.13,steel), (3.07,1.54,.36,.19,ochre),
            (3.26,1.44,.19,.081,red if warning else ice), (3.34,1.44,.23,.88,pipe),
            (2.99,1.27,.049,.074,rust), (2.99,.81,.041,.065,rust)]:
        band(0,0,h,r,w,t,mat,40)
    drum(0,0,3.71,1.25,.39,shadow,32)
    drum(0,0,2.96,.34,.88,worn)
    drum(0,0,2.91,.21,.09,ochre)
    for i in range(12):
        frame(x,y,z,30*i)
        rod((0,.12,3.01),(0,1.56,3.01),.038,steel,6)
        rod((0,.31,3.29),(.31,1.21,3.53),.161,worn,5,.24)
        if i%3==0:
            rod((0,1.49,3.12),(0,2.21,4.73),.076,dark)
            cage(0,1.42,2.58,.137,red if warning else amber)
    shine(lamps,0,0,2.58,danger if warning else cold,5.65)


def lifting_station(lamps,x,y,z,alarm):
    frame(x,y,z)
    for s in [-1,1]:
        piping(-5.62,5.62,3.44*s,3.59,.31,copper if s<0 else pipe)
        for i in [-1,0,1]:
            u = i*4.19
            drum(u,s*3.52,3.63,.127,2.92,rust)
            cable((u,s*3.5,3.58),(u,0,3.61),.64,.043)
            box(u,s*2.37,3.55,.41,4.94,.26,dark,0,.058)
            box(u,s*2.16,3.43,.24,2.65,.134,red if alarm else amber)
            shine(lamps,u,s*2.16,3.16,danger if alarm else warm,5.42)
    auxiliary(lamps,x,y,z,alarm)


def side_rooms(area, lamps):
    if area=='05aa':
        stations = [
            ('19a',228.61,186.67,29.59,True), ('18a',241.73,186.66,29.58,False),
            ('03a',273.94,65.64,21.55,False), ('02a',290.51,77.74,21.79,False),
            ('21a',241.73,225.82,29.73,True), ('09a',288.57,148.21,27.85,False)]
        hoods = [
            ('07a',188,172.15,29.89), ('10a',294.26,174.82,27.89),
            ('06b',194.33,187.33,29.89), ('22b',200.53,221.92,29.89),
            ('09b',271.87,129.43,26.89), ('05c',218.14,146.72,28.89),
            ('05b',236.02,131.53,26.89), ('03b',265.51,87.1,23.89)]
        ducts = [('20a',241.72,205.93,29.04,17.1), ('08a',250.98,155.68,29.04,17.1),
                 ('04a',273.94,49.78,21.02,10.4)]
    else:
        stations, ducts = [], []
        hoods = [('11c',113.62,390.46,29.89), ('14b',215.43,371.43,29.89),
                 ('12a',114.08,350.85,29.89), ('15a',213.81,409.48,29.89)]
        # A six-metre fall along the inclined bypass.
        frame(215.437,342.588,26.893,90)
        for s in [-1,1]:
            for h, r in [(.68,.09), (1.04,.057), (2.41,.156)]:
                v = 1.92*s
                rod((-14.61,v,h-2.98),(14.61,v,h+2.98),r,pipe if h>1 else copper)
            for j in range(9):
                u = (j-4)*3.37
                h = u*.204
                box(u,s*1.92,h+.12,.163,.184,2.42,worn,0,.021)
                cage(u,s*1.81,h+1.34,.135,amber if j%3 else ice)
                rod((u,s*1.92,h+2.42),(u,s*.92,h+3.06),.086,steel)
                if j%3==0:
                    shine(lamps,u,s*1.58,h+1.63,warm if s>0 else cold,4.9)
        runoff.slope(lamps)
        save('05ab_14c')
    for room,x,y,z,alarm in stations:
        lifting_station(lamps,x,y,z,alarm)
        runoff.lower_room(room,lamps,x,y,z,alarm)
        save(area+'_'+room)
    for room,x,y,z in hoods:
        auxiliary(lamps,x,y,z)
        runoff.hood_room(lamps,area,room,x,y,z)
        save(area+'_'+room)
    for room,x,y,z,length in ducts:
        frame(x,y,z,90)
        for s in [-1,1]:
            piping(-length*.5,length*.5,2.41*s,3.2,.158,pipe)
            for i in range(4):
                u = (i-1.5)*length/4
                box(u,s*2.41,2.6,.64,.54,.59,copper,.061,.032)
                box(u,s*2.25,2.62,.41,.31,.29,amber)
                shine(lamps,u,s*1.91,2.62,warm,4.01)
                rod((u,s*2.39,3.02),(u,s*1.29,4.13),.096,worn)
        runoff.duct(lamps,x,y,z,length)
        save(area+'_'+room)



def fit_out():
    for area, rooms in [
            ('05ab', {'11a': (95.066, 369.84, 29.343), '14a': (194.816, 390.468, 29.343)}),
            ('05aa', {'05a': (254.99, 112.51, 25.344), '22a': (178.856, 202.796, 29.343),
                      '06a': (209.527, 172.15, 29.61, True)})]:
        lamps = []
        for room, point in rooms.items():
            pump(lamps, *point)
            runoff.sump(lamps,*point)
            save(area+'_'+room)
        if area=='05ab':
            sorting_hall(lamps)
            save('05ab_16a')
            runs = {
                '11b': (73.19, 369.84, 29.9, 9.3),
                '11d': (152.94, 390.47, 29.9, 49.1),
                '17a': (278.44, 310.6, 23.7, 19.2, 0, True)}
        else:
            runs = {
                '01a': (290.51, 93.14, 21.9, 9.34, 90),
                '06c': (241, 172.16, 29.9, 29.2),
                '22c': (226.74, 206.43, 29.9, 19.24, 90),
                '23b': (156.98, 202.79, 29.9, 9.36),
                '09c': (291.35, 128.51, 27.9, 9.4, 0, True)}
        for room, run in runs.items():
            if room=='11d':
                cross_gallery(lamps, *run, (132.94,142.94,152.94,162.94))
                runoff.bypass(lamps)
            elif room=='06c':
                cross_gallery(lamps, *run, (241,251))
                frame(241,172.16,29.9)
                runoff.vent(lamps,-6,1.54,.068)
            else:
                gallery(lamps, *run)
                runoff.gallery(lamps, *run)
            save(area+'_'+room)
        side_rooms(area, lamps)
        # The old access lights have yellowed diffusers. Keep the red alarms
        # and blue pump lamps distinct without flooding the bays with colour.
        for lamp in lamps:
            r, g, b = lamp['colour']
            fill = .30*r + .59*g + .11*b
            lamp['colour'] = [.58*r+.29*fill, .58*g+.32*fill, .58*b+.24*fill]
        rig(area, lamps)
