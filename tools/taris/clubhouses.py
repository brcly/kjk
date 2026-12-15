"""Clubhouses, machine rooms and trackside maintenance."""
from math import sin, cos, pi, tau
import paddock
from foundry import (
    amber, band, box, cable, cloth, cold, copper, dark, danger, drum, frame,
    glow, metal, nickel, ochre, pipe, piping, red, rig, rod, save,
    shadow, shine, steel, warm, white,
)

navy = metal("284962")
blood = metal("8a3029")
teal = glow("45bcff")
brass = metal("bc905d")
bek = (navy, teal, cold)
vulkar = (blood, red, danger)


def ribbed(lamps, team, x, y, z, length, angle=90, width=3.31, tall=3.14, openings=()):
    shell, neon, hue = team
    frame(x, y, z, angle)
    end = length/2
    n = max(2, round(length/4.05))
    for s in [-1, 1]:
        v = width*s
        box(0, v*.65, .011, length, .19, .012, dark)
        box(0, v*.65, .023, length, .039, .006, neon)
        piping(-end, end, s*1.48, tall+.07, .113, copper if team==vulkar else steel, 3.8)
        for i in range(n):
            u = -end+(i+.5)*length/n
            if any(abs(u-bay)<2.05 for bay in openings):
                continue
            box(u, v, .03, .59, .41, tall-.69, shell, .074, .059, 2)
            box(u, v-s*.22, .64, .38, .21, 1.78, dark, .05, .04, 1)
            for j in range(4):
                box(u, v-s*.327, .8+j*.389, .21, .036, .27, neon if j<3 else white)
            for j, mat in enumerate([steel, dark, shell]):
                b = u+(j-1)*.19
                rod((b, v, tall-.94), (b, s*1.8, tall), .133, mat, 6)
                rod((b, v, .81), (b, v*.74, .08), .127, mat, 6)
            for j in range(5):
                box(u+.39+j*.19, v*.76, .016, .096, .42, .011, ochre if team==vulkar else steel)
            if s>0:
                box(u, 0, tall-.081, .78, 3.87, .32, shadow, .14, .037)
                box(u, 0, tall-.119, .31, 3.34, .043, neon, .091)
                for j in range(7):
                    box(u, (j-3)*.453, tall-.137, .62, .04, .042, dark)
                shine(lamps, u, 0, tall-.32, hue if i%2 else warm, 5.01)


def board(lamps, team, x, y, z, angle, w=5.84):
    # Layered wall-mounted race timing display. Rows are graphic marks.
    shell, neon, hue = team
    frame(x, y, z, angle)
    box(0, 0, .34, w, .52, 2.85, shell, .13, .09)
    # Kick plate and posts support both freestanding and wall-side units.
    box(0,0,.008,w+.16,.72,.19,dark,.053,.023)
    for s in [-1,1]:
        box(s*(w*.5-.19),0,.16,.26,.39,.38,steel,0,.024)
    box(0, .25, .59, w-.42, .17, 2.31, shadow, .062, .04)
    for i in range(12):
        u = (i-5.5)*w/13.5
        box(u, .341, 2.52, w/16, .032, .17, neon if i<8 else amber)
        for j in range(7):
            if (i+j*2)%7==0:
                continue
            for k in range(2):
                box(u+k*.043, .342, .82+j*.223+k*.076,
                    w/22*(.76+.23*cos(17*i+41*j+k)), .027, .039,
                    [neon, white, steel, shell][(j*2+i//4+k)%4])
    for s in [-1, 1]:
        box(w*.48*s, .24, .66, .114, .31, 2.1, steel)
        box(w*.48*s, .41, .8, .067, .043, 1.82, neon)
    shine(lamps, 0, .89, 2.38, hue, 5.6)


def crown(lamps, team, x, y, z, r, height):
    shell, neon, hue = team
    frame(x, y, z)
    for k in range(2):
        radius = r-k*.79
        h = height+k*.18
        band(0, 0, h, radius, .5, .41, shell)
        band(0, 0, h-.044, radius-.09, .26, .062, neon if k==0 else white)
        band(0, 0, h+.16, radius+.043, .09, .051, brass)
    for i in range(16):
        a = i*tau/16
        frame(x, y, z, i*22.5)
        u = r-.25
        box(u-.39, 0, height+.28, 1.59, .162, .24, steel)
        drum(u, 0, height+.42, .058, 2.47, dark)
        box(u+.27, 0, height-.05, .19, .21, .58, dark, .03, .01, 1)
        if i%4==0:
            shine(lamps, u, 0, height-.26, hue, 6.8)
        # Floor registration marks, broken into arcs to match the gantry.
        frame(x, y, z)
        band(0, 0, .012, r+.12, .086, .006, steel, 7, a, .366)
        band(0, 0, .012, r, .038, .006, neon, 6, a+.017, .21)


def flag(team, x, y, z, yaw):
    frame(x, y, z, yaw)
    cloth_mat = cloth("7f2626" if team==vulkar else "1d4354")
    rod((-1.13,0,3.61), (1.13,0,3.61), .061, steel)
    for i in range(18):
        u = (i-8.5)*.1
        h = .45+abs(u)*.72
        v = .06*cos(i*1.57)
        box(u, v, h, .103, .087, 3.59-h, cloth_mat)
        for j in range(2):
            box(u, v+.051, h+.34+j*.19, .103, .031, .089, brass)
        if abs(u)<.63:
            box(u, v+.051, 2.61-abs(u)*.69, .108, .031, .29, nickel)


def pit(lamps, team, x, y, z, w, length, h, yaw=0):
    # A pair of travelling chain hoists. Nothing reaches into the bike,
    # workshop staff or the garage lift.
    shell, neon, hue = team
    frame(x, y, z, yaw)
    for s in [-1, 1]:
        v = w*.39*s
        box(0, v, h, length, .48, .53, dark, 0, .049)
        box(0, v, h-.09, length, .59, .12, ochre)
        box(0, v, h-.116, length-.16, .068, .031, neon)
        for i in range(6):
            drum((i-2.5)*length/6, v, h+.31, .083, 2.68, steel)
        box(0, v*.76, .022, length-.44, .12, .013, ochre)
    for i, u in enumerate([-length*.265, length*.265]):
        box(u, 0, h-.43, .66, w*.88, .46, shell, .07, .043)
        for s in [-1, 1]:
            v = s*w*.256
            box(u, v, h-.56, .98, .91, .49, dark, .09, .031)
            for j in [-1, 1]:
                drum(u+j*.31, v, h-1.04, .03, .59, nickel, 6)
            box(u, v, h-1.13, .94, .44, .23, ochre, .049, .041)
            box(u, v, h-1.16, .81, .38, .067, white)
            cable((u, v, h-.48), (u+s*1.59, v*1.53, h), .94, .047)
            shine(lamps, u, v, h-1.27, warm if i else hue, 1.55*h)


def bunk(lamps, team, x, y, z, a=0, length=9, h=3.18):
    frame(x, y, z, a)
    shell, neon, hue = team
    for s in [-1, 1]:
        box(s*1.61, 0, h, .47, length, .29, shell, .11, .054)
        box(s*1.61, 0, h-.029, .09, length-.23, .063, neon)
        for i in range(4):
            v = length*(i-1.5)/4
            box(s*1.61, v, h-.053, .56, .14, .39, dark)
            box(s*1.61, v, h+.25, .18, .14, 1.63, dark)
    for v in [-length*.31, length*.31]:
        box(0, v, h-.07, 3.8, .54, .18, dark, .053, .04)
        box(0, v, h-.096, 2.57, .23, .053, white)
        shine(lamps, 0, v, h-.22, hue if v<0 else warm, 5.67)


def equipment(lamps, team, x, y, yaw, z, n):
    # A bay of ventilated lockers with an open cubby above the doors.
    frame(x,y,z,yaw)
    mat, neon, hue = team
    width = n*.94
    box(0,0,.008,width+.23,.64,.131,shadow,.04,.018)
    box(0,0,.08,width+.19,.54,2.93,dark,.096,.062)
    box(0,.23,2.77,width+.31,.51,.21,steel,.061,.038)
    box(0,.39,2.68,width,.09,.12,neon)
    for i in range(n):
        u = .94*(i+.5-n/2)
        box(u,.306,.23,.902,.131,1.74,mat,.047,.031)
        for h in [.34,1.61]:
            for j in range(4):
                box(u,.387,h+.068*j,.58,.051,.043,shadow)
        box(u-.34,.406,.94,.069,.092,.37,steel,.034)
        box(u+.23,.385,1.42,.16,.053,.049,amber if i%3 else neon)
        box(u,.274,2.04,.84,.29,.051,brass)
        for j in [-1,0,1]:
            drum(u+j*.23,.369,2.1,.096,.31+.08*cos(i+j),copper if j else nickel)
            drum(u+j*.23,.369,2.4+.08*cos(i+j),.072,.063,shadow)
        if i%4==1:
            shine(lamps,u,.91,2.5,hue,4.96)



def fit_out():
    def dress(key):
        paddock.detail(lamps,key)
        save(key)

    lamps = []
    ribbed(lamps, bek, 70.57, 28.4, 0, 24.56, width=2.86)
    dress('11aa_02b')
    crown(lamps, bek, 70.55, 60.94, 0, 6.67, 2.99)
    crown(lamps, bek, 63.85, 76.1, .12, 3.04, 2.81)
    # Leave space between the pennants for the track map.
    for i in [-1, 1]:
        flag(bek, 64+i*4.34, 79.88, 0, 0)
    equipment(lamps,bek,80.48,80.02,0,0,6)
    dress('11aa_02a')
    board(lamps, bek, 101.5, 73.46, 0, -90)
    bunk(lamps, bek, 98.4, 74.11, 0, length=19, h=3.74)
    dress('11aa_03a')
    crown(lamps, bek, 70.48, 99.34, 0, 7.63, 3.02)
    # The north side opens onto the lift. Keep the door and its approach clear.
    equipment(lamps,bek,81.99,113.84,0,0,4)
    dress('11aa_08a')
    for room, x, y, h in [('02c',96,60,3), ('04a',32.1,82,4), ('05a',96,95,3.58),
                            ('06a',43,96,3), ('07a',40,115,3.68), ('01a',47.8,50,3.3)]:
        bunk(lamps, bek, x, y, 0, h=h)
        dress('11aa_'+room)
    rig('11aa', lamps)
    lamps = []
    crown(lamps, bek, 23.12, 22.5, 2.25, 3.7, 3.35)
    # The route display is part of the team fittings.
    for s in [-1, 1]:
        flag(bek, 23.1+s*3.64, 16.64, 2.25, 180)
    dress('11ab_09a')
    rig('11ab', lamps)

    lamps = []
    ribbed(lamps, vulkar, 153.23, 57.61, 2.25, 24.5, width=3.06)
    dress('10aa_01b')
    for x in [142, 164]:
        bunk(lamps, vulkar, x, 92, 2.25, length=18, h=3)
    equipment(lamps,vulkar,143.5,109.61,0,2.25,7)
    equipment(lamps,vulkar,163.9,79.64,180,2.25,7)
    dress('10aa_01a')
    board(lamps, vulkar, 144.91, 139.43, 2.25, 0)
    crown(lamps, vulkar, 144.73, 134.96, 2.25, 3.62, 3.36)
    dress('10aa_09a')
    crown(lamps, vulkar, 185.25, 96.26, 2.25, 2.65, 3.18)
    dress('10aa_03a')
    for room, x, y, a in [('01c',196,98,0), ('01d',113,94,0), ('02a',175,94,0),
                          ('04a',175,108,0), ('05a',166,122,90), ('06a',173,133,0),
                          ('07a',184,133,0), ('08a',196,134,0), ('10a',103,129,0),
                          ('11a',130,85,0), ('12a',107,98,90)]:
        bunk(lamps, vulkar, x, y, 2.25, a)
        dress('10aa_'+room)
    rig('10aa', lamps)
    lamps = []
    for room, x, y in [('13a',67,73), ('14a',78.2,73), ('15a',89.46,73), ('16a',100.7,73),
                       ('17a',112,72), ('19a',125.8,123), ('20a',114.5,123),
                       ('21a',103.3,123), ('22a',91.8,123), ('25a',64.43,110)]:
        bunk(lamps, vulkar, x, y, 0, length=12, h=3.55)
        dress('10ab_'+room)
    for room, x, y, length in [('13b',85.3,85.7,59), ('19b',104,110.1,48)]:
        doors = [67.22,78.47,89.72,100.97,112.22] if room=='13b' else [91.79,103.05,114.3,125.55]
        ribbed(lamps, vulkar, x, y, 0, length, 0, width=3.44, openings=[v-x for v in doors])
        dress('10ab_'+room)
    for room, x, y in [('23a',49.7,117), ('24a',41,78), ('18a',139,94)]:
        pit(lamps, vulkar, x,y,0,6,10,4.16,90)
        dress('10ab_'+room)
    rig('10ab', lamps)
    lamps = []
    for room, x, y, z in [('32a',71.54,54,.79), ('33a',60.2,54,.79),
                          ('27a',48,104.4,.96), ('31a',100,56,.79)]:
        pit(lamps, vulkar, x, y, z, 7.85, 10, 3.63, 90)
        dress('10ac_'+room)
    pit(lamps, vulkar, 82.23, 81.4, 3.75, 24.7, 42, 7.48)
    frame(82.23, 81.4, 3.75)
    for s in [-1, 1]:
        for j in range(3):
            piping(-20,20,s*(11.57+j*.58),5.64,.24,copper if j==0 else pipe)
        for i in range(7):
            box((i-3)*5.41,s*8.29,.018,4.33,.14,.013,amber)
    dress('10ac_35a')
    for room, x, y, a in [('28a',51,91,0), ('34b',61,39,90), ('34c',100,41,90)]:
        bunk(lamps, vulkar, x,y,.79,a)
        dress('10ac_'+room)
    rig('10ac', lamps)
