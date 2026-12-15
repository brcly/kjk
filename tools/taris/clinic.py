"""Local fittings for the clinic, recovery ward and South shop."""
from foundry import (
    amber, band, box, cable, dark, drum, frame, gold, ice, metal, nickel, pipe,
    rod, shadow, shine, steel, white,
)
from retrofit import milk, jade, green

peach = [.78,.52,.33]
clean = [.22,.62,.77]


def monitor(x, y, h, scale):
    box(x,y,h,1.28*scale,.14,.79*scale,dark,.049,.024)
    box(x,y+.073,h+.055*scale,1.12*scale,.043,.66*scale,shadow)
    last = None
    for i, level in enumerate([0,0,.04,0,.01,-.09,.29,-.11,.01,.0,.081,.018,0,0]):
        p = x+(i-6.5)*.071*scale, y+.103, h+(.32+level)*scale
        if last:
            rod(last,p,.012,green,6)
        last = p
    for j in range(4):
        box(x+(.32-j*.16)*scale,y+.105,h+.114*scale,.129*scale,.018,.039*scale,ice if j<3 else amber)


def tank(lamps,x,y,a):
    frame(x,y,0,a)
    for h,r,t,mat in [(0,1.11,.15,pipe),(.15,1.14,.07,milk),(.22,1.09,.038,ice),
                      (2.14,1.04,.057,green),(2.2,1.12,.25,milk),(2.45,1.04,.39,jade)]:
        band(0,0,h,r,.16,t,mat,40)
    for s in [-1,1]:
        box(s,.27,.21,.18,.23,2.12,steel,.073,.036)
        box(s,.39,.33,.071,.038,1.71,green)
        rod((s*1.01,.27,2.28),(s*.63,.79,2.87),.088,jade)
    monitor(1.58,.62,1.16,.71)
    box(1.58,.47,.02,.36,.27,2.54,milk,.081,.038)
    shine(lamps,0,1.26,2.14,clean,3.78)


def ward(lamps):
    for x in (174.75,178.50,182.25):
        tank(lamps,x,60.71,180)
    for x in (175.5,178.5,181.5):
        frame(x,72.21)
        box(0,0,.79,1.71,.37,1.33,milk,.088,.044)
        monitor(0,.23,1.15,1)
        for s in [-1,1]:
            box(.89*s,.9,2.26,.17,2.68,.31,jade,.074,.03)
            drum(.89*s,1.92,2.44,.062,.63,steel)
            cable((.79*s,.39,2.34),(.77*s,1.91,2.41),.33,.021,pipe)
        box(0,1.87,2.21,1.97,.57,.22,milk,.083,.044)
        box(0,1.87,2.17,1.56,.31,.068,white,.084,.013)
        shine(lamps,0,1.87,1.94,[.48,.63,.72],3.06)
    # Instrument rail suspended over the island.
    frame(180.37,66.375)
    for s in [-1,1]:
        box(0,.41*s,2.21,6.09,.18,.22,jade,.06,.031)
        box(0,.41*s,2.18,5.84,.061,.053,white)
        for j in [-1,1]:
            drum(2.72*j,.41*s,2.41,.034,.61,nickel)
    for x in [-2.63,2.63]:
        drum(x,0,.75,.048,.46,steel)
        monitor(x,0,1.01,.73)
        shine(lamps,x,0,1.91,clean,3.32)


def shop(lamps):
    frame(65.28,67.5)
    for r, w, h, t, mat in [
            (3.06,.41,2.94,.23,dark), (3.09,.14,3.06,.044,gold),
            (2.99,.14,2.91,.053,amber), (2.43,.29,3.31,.22,pipe),
            (2.41,.17,3.28,.043,white), (3.31,.056,.009,.013,gold),
            (3.46,.13,.009,.013,pipe)]:
        band(0,0,h,r,w,t,mat,64)
    for i in range(16):
        frame(65.28,67.5,0,22.5*i)
        box(0,2.68,3.11,.156,.93,.33,nickel,.044,.022)
        drum(0,2.8,3.3,.039,1.33,gold)
        if i%4==0:
            shine(lamps,0,2.63,2.82,peach,5.08)
    for x,s in [(59.72,1),(70.85,-1)]:
        frame(x,67.5)
        for j in [-1,1]:
            u,v = 0,j*3.71
            box(u,v,.044,.49,.61,3.63,dark,.095,.047)
            for k in [-1,1]:
                box(u+k*.153,v-j*.312,.38,.074,.052,2.74,amber)
            rod((u,v,2.64),(u,j*2.42,3.69),.19,gold,8)
        box(0,0,3.57,.47,5.61,.39,dark,.091,.036)
        box(0,0,3.54,.26,4.76,.07,white)
        shine(lamps,s*.66,0,3.02,peach,5.53)
    # Brass drawer banks in the rear alcove.
    frame(52.32,67.53,0,90)
    for j in range(5):
        u = (j-2)*.91
        box(u,0,1.02,.91,.43,1.69,pipe,.042,.022)
        for k in range(5):
            h = 1.11+k*.307
            box(u,.23,h,.83,.13,.27,metal('6f5147'),.039,.024,2)
            box(u,.32,h+.091,.28,.07,.052,gold,.018)
            box(u+.29,.301,h+.158,.071,.023,.049,ice if k%2 else amber)
    box(0,0,2.73,4.81,.93,.18,dark,.068,.029)
    box(0,.37,2.68,4.57,.13,.061,amber)
    shine(lamps,0,1.17,2.53,peach,4.46)


def fit_out(room,lamps):
    if room=='02j':
        shop(lamps)
    elif room=='02g':
        ward(lamps)
    else:
        for x in (156,159.75,163.5,167.25):
            tank(lamps,x,61.65,180)
            tank(lamps,x,71.24,0)
        frame(161.62,66.375)
        for s in [-1,1]:
            box(0,s*2.79,.012,14.67,.16,.012,jade)
            box(0,s*2.79,.024,14.57,.054,.007,green)
