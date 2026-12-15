"""The swoop mezzanines and course. The racing line remains clear."""
from foundry import (
    amber, box, cage, cold, dark, frame, glow, ice, metal,
    ochre, red, rig, rod, save, shadow, shine, steel, warm, white,
)
from clubhouses import board, bek, vulkar

blue = glow("378be8")
maroon = metal("812831")


def platform(lamps,x,y,side):
    z = 8.25
    frame(x,y,z)
    for s in [-1,1]:
        box(0,s*2.44,.012,41.2,.16,.016,steel)
        box(0,s*2.44,.028,41.2,.044,.013,ice if s==side else amber)
        box(0,s*5.71,3.55,43,.52,.53,dark,0,.064)
        box(0,s*5.72,3.51,43,.18,.065,amber if s==side else blue)
    for i in range(7):
        u = (i-3)*6.29
        box(u,0,3.63,.89,14.86,.43,steel,0,.058)
        for s in [-1,1]:
            v = s*6.99
            box(u,v,.02,.59,.64,3.88,dark,.083,.042,2)
            for j in [-1,1]:
                rod((u+j*.19,v,2.27), (u+j*.19,s*4.81,3.83), .136,ochre,6)
            box(u,v-s*.346,.41,.23,.089,1.78,white)
            for j in range(6):
                box(u-1.28+j*.46,s*2.87,.01,.18,.48,.014,ochre)
        box(u,0,3.35,.6,7.19,.37,dark,.06,.029)
        for j in range(13):
            box(u,.51*(j-6),3.297,.24,.43,.064,ice if i%2 else white)
        shine(lamps,u,0,3.06,warm if i%2 else cold,6.68)
    for j in range(3):
        board(lamps,bek if j==1 else vulkar,x+(j-1)*12.5,y+7.04*side,z,
              0 if side==1 else 180,9.75)


def course(lamps):
    # Place the trusses above the deck, including over the high speed pads.
    # Open sections get independent, longer suspension rods.
    for i, y in enumerate([23,54,86,117]+list(range(166,4290,83))):
        frame(100,y,0)
        col = amber if i%5==0 else ice
        open_air = 3360<y<3910
        for s in [-1,1]:
            u = s*16.9
            box(u,0,0,1.61,1.51,8.81,dark,0,.21)
            box(u-s*.89,0,.42,.25,1.37,5.34,col)
            for j in [-1,1]:
                rod((u,j*.47,4.3), (s*12,j*.47,7.61), .46, steel,6)
            box(s*10.41,0,7.41,.66,1.81,23 if open_air else 2.21,steel)
            for j in range(5):
                box(s*(5.4+j*1.54),0,6.14,.99,1.53,.16,white if j%2 else col)
        box(0,0,6.45,34.6,2.35,1.41,maroon if i%5==0 else dark,0,.22)
        box(0,0,6.23,27,1.81,.33,steel,0,.08)
        for j in range(9):
            box((j-4)*.91,0,6.01,.66,1.58,.31,col if j%3 else white)
        for s in [-1,1]:
            box(0,s*1.21,6.79,25,.091,.36,col)
            box(0,s*1.27,6.78,8.31,.13,.7,shadow)
            for j in range(11):
                box((j-5)*.69,s*1.34,6.89,.33,.047,.47,red if j%2 else amber)
        if i<5 or i%2==0:
            shine(lamps,0,0,5.59,warm if i%5==0 else cold,13.8)
    for i in range(86):
        frame(100,25+i*50)
        for s in [-1,1]:
            box(s*9.42,0,.019,.22,43,.024,blue if i%4 else amber)
            for j in range(4):
                box(s*9.04,j*10-15,.018,.34,4.71,.024,white if i%5 else red)


def fit_out():
    lamps=[]
    platform(lamps,226.88,221.25,1)
    save('03af_01a')
    platform(lamps,168.4,174.98,-1)
    save('03af_03a')
    frame(162.4,231.82,7.59)
    for u in [-9,-3,3,9]:
        cage(u,2.7,.02,.24,red)
        shine(lamps,u,2.7,1.48,warm,5.61)
    save('03af_02a')
    rig('03af',lamps)
    lamps=[]
    course(lamps)
    save('03mg_01a')
    rig('03mg',lamps)
