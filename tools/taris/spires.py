"""Shared Upper City skyline geometry, with a caller-provided mesh writer and seed."""
from math import cos, pi, sin, sqrt


def spire(x,y,r,top,turn,near,strip,rng):
    # Each tip comprises two overlapping curved leaves and a recessed
    # window well. The well sweeps around the top third of the shell.
    tone=rng.uniform(.43,.86)
    base=rng.uniform(21,127)
    steps=[-125/top,-.3,0,.24,.4,.505,.61,.7,.78,.84,.9,.94,.97,.99,.998,1.]
    if not near:steps=[-125/top,0,.41,.59,.75,.86,.945,.985,1.]
    style=int(abs(x*8+y*17))%4
    twist=[1.37,.82,-.96,1.61][style]
    thickness=[.97,.79,.85,.83][style]
    r*=thickness
    for side in range(2):
        def course(part,t):
            a=turn+side*pi
            k=max(0.,(t-.33)/.67)
            radius=r*sqrt(max(.0004,1.-max(t,0.)**[3.4,4.8,2.4,3.1][style]))*(1.-.023*t)
            a+=k*k*(3.-2.*k)*twist
            w=.51+.16*sin(2*pi*k)-.32*k+.05*style
            # Integrate the reveals into the shell instead of wrapping bands around it.
            def point(angle,depth):
                theta=a+angle
                R=radius*depth
                z=top*t
                return (x+R*cos(theta),y+R*sin(theta),z,r*(angle+pi*side)+base,z+base)
            (l,dl),(h,dh),div=part(w)
            return [point(l+(h-l)*j/div,dl+(dh-dl)*j/div) for j in range(div+1)]
        for part,col in [
          (lambda w:((0.,.926),(w,.926),5 if near else 2),-9.2),
          (lambda w:((w,.926),(w+.013,.99),1),-7.02),
          (lambda w:((w+.013,.99),(w+.038,1.),1),-7.97),
          (lambda w:((w+.038,1.),(w+.18,1.),2 if near else 1),-7.-min(tone+.16,.99)),
          (lambda w:((w+.18,1.),(w+.193,.979),1),-7.05),
          (lambda w:((w+.193,.979),(w+.21,1.),1),-7.02),
          (lambda w:((w+.21,1.),(pi-.20,1.),17 if near else 6),-7.-tone),
          (lambda w:((pi-.20,1.),(pi-.185,.964),1),-7.08),
          (lambda w:((pi-.185,.964),(pi-.064,.964),1),-9.32 if style!=2 else -7.16),
          (lambda w:((pi-.064,.964),(pi-.035,1.),1),-7.94),
          (lambda w:((pi-.035,1.),(pi,.926),1),-7.36)]:
            strip([course(part,t) for t in steps],col)
