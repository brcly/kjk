"""Sith Base. Dark structural fins, recessed signal lights and comms arrays."""
from math import sin, cos, pi
import garrison
from foundry import (
    band, box, danger, dark, drum, frame, glow, metal, red, rig, rod,
    save, shadow, shine,
)

graphite = metal("202632")
chrome = metal("8f9db4")
signal = glow("ed211a")
frost = glow("d6efff")
fill = [.44,.58,.95]


def vault(lamps, x,y,length, yaw=90, openings=()):
    frame(x,y,0,yaw)
    count = max(2,round(length/3.88))
    for s in [-1,1]:
        v = s*2.73
        box(0, v*.74, .007, length, .63, .019, graphite)
        box(0, v*.63, .027, length, .058, .01, signal)
        box(0, v*.84, .027, length, .062, .01, chrome)
        box(0, v*.52, 3.11, length, .36, .56, dark)
        box(0, v*.52, 3.09, length-.12, .055, .044, red)
        for i in range(count):
            u = length*((i+.5)/count-.5)
            if any(abs(u+y-bay)<2.09 for bay in openings):
                continue
            box(u,v,.018,.75,.49,2.67,graphite,.08,.049)
            box(u,v-s*.263,.35,.44,.09,1.89,chrome,.032,.018)
            for j in [-1,1]:
                box(u+j*.13,v-s*.311,.58,.087,.017,1.48,frost)
            for j in range(3):
                rod((u+.21*(j-1),v,2.26),(u+.21*(j-1),s*1.71,3.23),.164,graphite,6)
                box(u+.21*(j-1),s*2.44,.157,.146,.1,.094,signal)
            box(u,v*.82,.04,.61,.89,.32,dark,0,.078)
            if s>0:
                box(u,0,3.03,.72,3.81,.66,graphite,0,.095)
                for j in range(7):
                    box(u,(j-3)*.38,2.992,.28,.27,.055,frost if j%2 else signal)
                shine(lamps,u,0,2.81,fill if i%2 else [.79,.17,.14],4.43)


def halo(lamps,x,y,r,h,drop):
    frame(x,y)
    for k in range(2):
        radius = r-.62*k
        z = h+.27*k
        band(0,0,z,radius,.51,.71,graphite,48)
        band(0,0,z-.064,radius-.093,.15,.084,signal if k==0 else frost,48)
        band(0,0,z+.4,radius+.02,.067,.047,chrome,48)
    for i in range(24):
        frame(x,y,0,i*15)
        box(0,r-.19,h+.62,.17,.29,drop,chrome)
        box(0,r-.47,h-.085,.22,1.17,.21,dark)
        for k in range(3):
            box(0,r+.019,h+.063+k*.1,.132,.059,.035,signal)
        if i%6==0:
            shine(lamps,0,r-.24,h-.3,danger,7.9)
    frame(x,y)
    for r0, mat in [(r,chrome),(r+.17,graphite),(r+.34,signal)]:
        band(0,0,.007,r0,.068,.014,mat,72)


def relay(lamps, x,y,h, yaw=0):
    frame(x,y,0,yaw)
    for s in [-1,1]:
        box(s*1.32,0,h,.33,7.01,.48,dark,0,.032)
        for i in range(4):
            box(s*1.32,(i-1.5)*1.58,h-.036,.11,1.46,.063,frost)
            box(s*1.32,(i-1.5)*1.58,h+.27,.14,.22,3.03,graphite)
    for j in range(11):
        box(0,(j-5)*.57,h+.17,2.59,.45,.18,graphite,0,.04)
        box(0,(j-5)*.57,h+.13,1.92,.115,.06,signal if j%3==1 else chrome)
    shine(lamps,0,0,h-.29,fill,6.8)


def fit_out():
    lamps=[]
    vault(lamps,.672,12.6,30.85,openings=[4.63,15.87])
    garrison.crossing(lamps)
    save('09aa_01b')
    halo(lamps,.675,-12.946,4.88,3.51,5.9)
    frame(.675,-12.946)
    for i in range(20):
        a = pi*i/10
        u,v = 2.68*cos(a), 2.68*sin(a)
        drum(u,v,3.58,.101,5.78,graphite)
        drum(u,v,3.58,.112,.42,frost)
    garrison.lobby(lamps)
    save('09aa_01a')
    for room,x,y,h,a in [
            ('02a',-13,-10,3.12,0), ('03a',11.51,11.4,3.02,0),
            ('05a',.67,35.6,3.16,90), ('06a',36.65,-7.64,4.44,0),
            ('07a',-33.14,-11.25,3.87,0), ('08a',-9.62,11.1,3.14,0),
            ('08b',-23.49,12.68,3.12,0), ('09a',24.84,12.68,3.12,0),
            ('06b',36.66,13.91,3.09,0), ('07b',-33.1,12.45,3.09,0),
            ('10b',-24.69,41.4,3.16,90)]:
        relay(lamps,x,y,h,a)
        garrison.fittings(lamps,room)
        if room=='06a':
            halo(lamps,x,y,4.14,5.39,3.04)
        save('09aa_'+room)
    halo(lamps,-50.56,18.28,7.22,6.81,6.96)
    garrison.command(lamps)
    save('09aa_10a')
    rig('09aa',lamps)
    lamps=[]
    vault(lamps,66.576,-6.78,8.66)
    save('09ab_11b')
    halo(lamps,66.574,4.68,4.21,4.69,4.01)
    garrison.governor(lamps)
    for s in [-1,1]:
        frame(66.57+s*5.97,5.08)
        for j in range(6):
            box(0,j*.54,2.89,.54,.41,5.57,graphite,0,.044)
            box(-s*.29,j*.54,3.19,.06,.071,4.18,red if j%3 else frost)
    save('09ab_11a')
    rig('09ab',lamps)
