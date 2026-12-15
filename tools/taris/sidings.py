"""Side bays on the Lower City street. No additions on the central deck."""
from math import cos, sin, tau
from cantina import blue, bronze, finish, ink, marine, nickel, pearl
from foundry import box, cable, drum, frame, rod, shine
from concourse import alloy, disc, frost, rubber, rust, saffron, vent

rose = finish("ff5d83",3)
mint = finish("68ffbd",3)
ivory = finish("cdb995",1)
oxide = finish("923a26")
enamel = finish("146069",1)


def canopy(lamps, ink_light, tint):
    box(0,-.076,.053,5.31,.651,3.189,marine,.155,.049)
    for s in [-1,1]:
        u = s*2.52
        box(u,.213,.1,.383,.83,3.21,alloy,.13,.057)
        box(u,.642,.41,.146,.061,2.314,bronze)
        box(u,.673,1.199,.065,.028,1.387,ink_light)
        rod((u,.437,2.34),(u,1.301,2.978),.077,alloy)
        for h in [.11,.361,2.648]:
            box(u,.221,h,.511,.978,.154,rubber,.056,.012)
        cable((s*1.34,.341,2.782),(s*2.3,.755,2.97),.29,.021,rubber)
        shine(lamps,s*1.71,1.279,2.382,tint,4.14)
    box(0,.543,2.799,5.791,1.965,.332,alloy,.163,.051)
    box(0,.569,3.116,5.563,1.76,.127,rust,.086,.031)
    for i in range(-9,10):
        box(i*.278,1.399,2.752,.211,.296,.15,rubber,.026,.015)
    box(0,1.517,2.977,5.461,.049,.057,ink_light)
    for u in [-1.511,0,1.511]:
        box(u,.956,2.733,1.376,.343,.084,pearl,.041)
    # Counter with a kick plate, latches and a recessed strip.
    box(0,.492,0,4.803,1.176,.864,ink,.124,.047)
    for i in range(-2,3):
        box(i*.921,1.083,.094,.881,.147,.684,rust if i%2 else alloy,.055,.039)
        box(i*.921,1.165,.611,.233,.031,.071,nickel)
        for j in range(4):
            box(i*.921,1.161,.176+j*.061,.606,.038,.032,rubber)
    box(0,.605,.847,5.05,1.48,.132,nickel,.144,.038)
    box(0,1.116,.787,4.604,.083,.041,ink_light)


def lightbox(col,variant):
    # A street-facing insignia high enough to read over the counter.
    box(0,.282,3.216,3.27,.348,.976,ink,.111,.026)
    for h in [3.27,4.112]:
        box(0,.467,h,3.024,.039,.041,col)
    for s in [-1,1]:
        for i in range(4):
            x = s*(.75+i*.198)
            box(x,.489,3.541,.115,.044,.34 if i%2 else .18,col)
            box(x,.489,3.445,.115,.044,.041,col)
    disc(0,.507,3.72,.66,.099,alloy,40)
    disc(0,.613,3.72,.61,.052,col,40)
    disc(0,.669,3.72,.568,.051,ink,40)
    if variant==1:
        rod((-.361,.745,3.677),(.361,.745,3.677),.027,col)
        for s in [-1,1]:
            rod((s*.321,.745,3.644),(s*.16,.745,3.391),.029,col)
        box(0,.747,3.365,.329,.054,.051,col)
        for j in [-1,0,1]:
            def wave(t):
                return (.16*j+.043*sin(.873*t),.742,3.777+t*.05)
            for i in range(7):
                rod(wave(i),wave(i+1),.021,col,6)
    else:
        for i in range(6):
            a = i*tau/6
            rod((.208*cos(a),.747,3.72+.208*sin(a)),
                (.401*cos(a),.747,3.72+.401*sin(a)),.072,col,6)
        disc(0,.748,3.72,.282,.047,col)
        disc(0,.795,3.72,.147,.02,ink)


def canister(x,v,h,r,height,mat):
    drum(x,v,h,r,height,mat,12)
    for z in [h+.013,h+height-.038]:
        drum(x,v,z,r*1.043,.031,bronze)
    drum(x,v,h+height,r*.71,.019,nickel)


def kitchen(lamps):
    canopy(lamps,rose,[1.05,.204,.26])
    lightbox(rose,1)
    for j in range(3):
        box(-1.373,.516,1.056+j*.508,1.721,.556,.077,bronze,.041,.01)
        for i in range(5):
            canister(-1.996+i*.301,.536,1.133+j*.508,.113,
                     .246+.077*cos(i*6.75+j),[oxide,enamel,ivory][(i+j)%3])
    box(1.213,.349,1.072,1.871,.123,1.561,ink)
    for j in range(6):
        for i in range(5):
            box(.513+i*.341,.431,1.27+j*.227,.261,.059,.111,
                [saffron,rose,ivory,rust][(j+i//3)%4])
    for x in [-.211,.57]:
        drum(x,.893,.979,.342,.062,rubber,24)
        drum(x,.893,1.041,.278,.029,saffron,24)
        canister(x,.893,1.07,.268,.299,nickel)
        drum(x,.893,1.389,.062,.052,ink)
        rod((x-.357,.893,1.296),(x+.357,.893,1.296),.032,bronze)
    for x in [1.302,1.783]:
        for i in range(5):
            z = .979+i*.057
            rod((x,.894,z),(x,.894,z+.106),.107,ivory,16,.176)
            drum(x,.894,z+.106,.173,.01,ink,16)
    shine(lamps,0,1.295,1.723,[1.15,.52,.164],3.841)


def salvage(lamps):
    canopy(lamps,saffron,[1.19,.54,.121])
    lightbox(saffron,0)
    for j in range(3):
        z = 1.02+j*.54
        box(0,.475,z,4.47,.541,.069,rust,.029)
        for i in range(9):
            u = (i-4)*.474
            if (i+j)%4==1:
                canister(u,.549,z+.071,.148,.331,enamel)
            else:
                box(u,.505,z+.071,.429,.405,.372,alloy,.035,.016)
                disc(u,.711,z+.252,.156,.066,bronze,14)
                disc(u,.782,z+.252,.113,.027,rubber,14)
                disc(u,.816,z+.252,.044,.021,frost if i%3==0 else nickel)
    for i in range(3):
        x = -1.57+i*.42
        canister(x,1.022,.98,.149,.231+i*.079,bronze)
    box(1.273,1.084,.98,1.381,.437,.406,marine,.065,.036)
    for i in range(5):
        box(.779+i*.247,1.298,1.128,.131,.029,.12,[blue,mint,saffron,rust,ink][i])


def shutter(lamps, col, tint):
    box(0,-.076,.025,5.411,.672,3.908,marine,.134,.052)
    for side in [-1,1]:
        vent(side*1.066,2.797,.971,col)
        for i in range(4):
            u = side*(.344+i*.511)
            box(u,.392,.16,.483,.371,1.535,rust if i%3==0 else alloy,.062,.036)
            for j in range(5):
                box(u,.59,1.158+j*.067,.335,.037,.038,rubber)
            box(u,.586,.875,.248,.035,.077,col if i==0 else nickel)
        drum(side*2.443,.341,.014,.178,3.848,bronze)
        for z in [.32,1.249,2.631,3.61]:
            drum(side*2.443,.341,z,.209,.107,alloy)
        box(side*1.252,.412,3.94,2.417,.756,.16,nickel,.06)
        box(side*1.252,.668,3.876,2.185,.143,.072,col)
        shine(lamps,side*1.286,1.072,2.957,tint,4.41)
    box(0,.314,1.695,5.37,.891,.14,rubber)
    box(0,.745,1.723,4.131,.067,.069,bronze)


def depot(lamps):
    canopy(lamps,frost,[.166,.611,1.041])
    for i in range(-3,4):
        u = i*.615
        for j in range(3):
            z = 1.027+j*.535
            box(u,.489,z,.582,.445,.511,alloy,.044,.022)
            box(u,.731,z+.067,.457,.058,.382,enamel if (i+j)%4 else rust,.027)
            box(u,.779,z+.286,.308,.071,.057,rubber)
            box(u-.119,.776,z+.14,.072,.041,.03,frost)
    for x,w in [(-1.471,.811),(-.676,.631),(1.194,1.121)]:
        box(x,1.005,.98,w,.491,.416,bronze,.062,.02)
        for s in [-1,1]:
            box(x+s*w*.298,1.008,.978,.072,.521,.433,rubber)
        box(x,1.253,1.141,.217,.021,.152,ivory)
    for s in [-1,1]:
        for i in range(3):
            rod((s*(i*.589+.338),.453,3.193),
                (s*(i*.589+.622),.453,3.724),.077,frost)
    box(0,.246,3.115,4.139,.293,.771,marine,.071,.026)


def fit_out(lamps,x,y,angle,variant):
    a = angle*tau/360
    for s in [-1,1]:
        frame(x-s*4.68*sin(a),y+s*4.68*cos(a),8.25,angle if s>0 else angle+180)
        if s>0:
            [salvage,kitchen,depot][variant](lamps)
        else:
            shutter(lamps,[saffron,rose,frost][variant],
                    [[.99,.36,.099],[.93,.14,.238],[.141,.461,.87]][variant])
