"""Original cabin finishes. All masks are generated in surface coordinates.

The cabin deck follows the original room UVs. Stock sheet materials repeat in
metres. A chip exposes the substrate in every map at the same spot.
"""
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from cabin_layout import crown_covers
from pier_layout import JOINTS, SHEETS, TAPER, UPRIGHT, VENT_STEP, VENTS, WIDTH, bars
from runs import LINER_FIELDS, LINER_PANEL


# Taris paints under a satin coat: how much coat, and how rough it is.
# `materials` in kit.py writes the roughness beside the texture.
SATIN = {'rs_drum': (.85, .15), 'rs_slate': (.95, .09), 'rs_patina': (.60, .16),
         'rs_ribcoat': (.85, .17), 'rs_channel': (.85, .15), 'rs_pier': (.80, .18),
         'rs_pierhigh': (.80, .18)}


def saturate(x):
    return np.clip(x, 0, 1)


def rolled_edge(distance):
    """Smooth return from the stock surface to the flat bottom of a pressing."""
    u = saturate(distance)
    return u*u*(3-2*u)


# KJK reads 128 as flush. Reserve the raised range for the edge of a die.
RELIEF_MM = 10
RELIEF_TXI = (f'parallax_depth {RELIEF_MM / 1000}\n'
              'parallax_fade_near 2.5\nparallax_fade_far 6.5\n'
              'parallax_shadow 0.55\nheight_occlusion 0.65\n'
              'height_occlusion_specular 0.55\nheight_lamp_shadows 0\n')



def band(distance, width, feather=.0018):
    return saturate(.5 + (width - abs(distance))/feather)


def field(rng, dim, count):
    """Periodic low-frequency variation, resampled across the tile boundaries."""
    tile = rng.standard_normal((count, count), dtype=np.float32)
    img = Image.fromarray(np.tile(tile, (3, 3))).resize((dim*3, dim*3), Image.Resampling.BICUBIC)
    return np.asarray(img)[dim:2*dim, dim:2*dim]


def scratches(rng, dim, count, *, length_scale=1.0):
    # Sparse clusters of hairline tool marks and shorter parallel rubs.
    image = Image.new('L', (dim, dim))
    draw = ImageDraw.Draw(image)
    for _ in range(count):
        x, y = rng.uniform(0, dim, 2)
        a = rng.uniform(0, np.pi)
        dx, dy = np.cos(a), np.sin(a)
        for _ in range(rng.integers(1, 6)):
            length = dim*rng.uniform(.005, .072)*length_scale
            x, y = x+dy*rng.normal()*3, y-dx*rng.normal()*3
            draw.line((x, y, x+dx*length, y+dy*length), int(rng.uniform(40, 220)))
    return np.asarray(image, dtype=np.float32)/255


def brushed(rng, dim, width, depth):
    """Interrupted, parallel machining marks. Wrap both axes at the tile seam."""
    strip = rng.standard_normal((depth, width), dtype=np.float32)
    img = Image.fromarray(np.tile(strip, (3, 3))).resize((3*dim, 3*dim), Image.Resampling.BICUBIC)
    return np.asarray(img)[dim:2*dim, dim:2*dim]


def upholstery(rng, s, t, fine, flake):
    # Short branching creases in the hide. Compute the distance between
    # nearest and second-nearest grain centers on a periodic jittered grid.
    count = 82
    variation = rng.uniform(.09, .91, (count, count, 2)).astype('f4')
    x, y = s*count, t*count
    i, j = x.astype(int), y.astype(int)
    near = np.full_like(s, 10)
    far = near.copy()
    for u in (-1, 0, 1):
        for v in (-1, 0, 1):
            dx, dy = variation[(j+v)%count, (i+u)%count].transpose(2, 0, 1)
            d = (x-i-u-dx)**2 + (y-j-v-dy)**2
            far = np.minimum(far, np.maximum(near, d))
            near = np.minimum(near, d)
    grain = np.exp(-9*(np.sqrt(far)-np.sqrt(near)))
    return grain*saturate(.76+.24*flake+.13*fine)


def deck_pressing(rng, s, t, fine, flake, coarse, rough, *, passage=False, catches=True):
    """Shallow K1 stampings. Four repeats share one continuous field of wear."""
    dim = len(s)
    x, y = abs((2*s)%1-.5), abs((2*t)%1-.5)
    # One quadrant of the original circular pressing and its adjacent ribs.
    # Measure distance to the die line so its width survives the curved turns.
    def line(points):
        dist = np.full_like(x, np.inf)
        for (a,b),(c,d) in zip(points, points[1:]):
            u,v = c-a,d-b
            f = saturate(((x-a)*u+(y-b)*v)/(u*u+v*v))
            np.minimum(dist, (x-a-u*f)**2+(y-b-v*f)**2, out=dist)
        return np.sqrt(dist)

    radius = np.hypot(x,y)
    edge = np.where(x >= .124, abs(radius-.247), np.inf)
    neck = line([(.124,.2135),(.124,.471),(0,.471)])
    slot = line([(.124,.416),(.231,.365),(.47,.365),(.47,.429),(.124,.429)])
    # The outer edge of the tapered recess follows the circular turn.
    arc = np.where((y >= .124) & (y <= .307), abs(radius-.444), np.inf)
    wedge = line([(.426,.124),(.47,.124),(.47,.307),(.321,.307)])
    seam = np.minimum.reduce((neck,edge,slot,arc,wedge))
    # The lines nearly disappear in the grazing view. Rub the recess and
    # its lip down together so the specular pass cannot redraw a hard edge.
    patina = field(rng,dim,365)
    depth = saturate(.91+.13*flake+.18*patina+.07*fine)
    die = np.exp(-(seam/.0051)**2)
    rim = np.exp(-((seam-.008)/.0036)**2)
    groove = die*depth
    shoulder = rim*depth
    relief = ((x < .47) & (y > .124) & (y < .307) & (radius > .444))
    # Pairs of small black slots at the sides and at the ends of each die.
    dx = np.maximum(abs(x-.333)-.022,0)
    dy = np.minimum(abs(y-.024),abs(y-.476))
    catch = saturate((.006-np.hypot(dx,dy))/.0025) if catches else 0.
    mill = brushed(rng, dim, 36, 740)
    rubbed = field(rng,dim,31)
    marks = scratches(rng, dim, 680, length_scale=.55 if passage else 1.)
    pits = saturate((-patina-.68*fine-1.56)*1.6)*saturate(.69-.36*flake)
    bare = saturate(.29*marks+.10*shoulder+.25*pits)
    tone = (3.3*fine + 1.6*mill + 1.3*flake + coarse + .7*rubbed
            - 35*pits - 14*marks - 16*groove + 5*shoulder - 2*relief - 78*catch)
    height = (.017*fine + .011*mill - .15*pits - .17*marks
              - .46*groove + .08*shoulder - .065*relief - 1.3*catch)
    gloss = rough+.015*rubbed+.01*coarse+.019*flake+.07*groove+.32*catch+.18*pits
    cavity = 1-.15*groove-.21*pits-.62*catch
    coat = saturate(.07+.015*rubbed-.07*groove-.3*catch)
    if passage:
        # Raised lips catch the light on the brighter passage enamel.
        tone += 8*shoulder + 2*rubbed
        height += .07*shoulder - .12*groove
        gloss += .038*rubbed
    # A shallow tool on the walking surface. Use the clean die for displacement
    # so the pits, primer and scratches cannot swim at a grazing angle.
    land = rolled_edge(np.minimum.reduce((.47-x, y-.124, .307-y, radius-.444))/.016)
    taper = y-.416+.051*(x-.124)/.107
    throat = rolled_edge(np.minimum.reduce((.47-x, .429-y, y-.365, taper))/.012)
    pressing = 1.6*land + 1.1*throat
    height -= .37*pressing
    tone += 2*rim - 2*die - pressing
    cavity -= .025*die
    relief_mm = .24*rim - 1.1*die - pressing - 3.5*catch
    return tone, height, gloss, cavity, coat, bare, relief_mm


def deck_surface(name, rng, s, t, fine, flake, coarse, rough):
    """Match the bevel, lift sockets and diagonal locks on the Blender plates."""
    dim = len(s)
    x, y = (s-.5)*1.231, (t-.5)*1.470
    # 46 mm total inset on each axis, matching the folded tray lip.
    a, b = .5971-abs(x), .7173-abs(y)
    edge = np.minimum(np.minimum(a, b), (a+b-.046)*.7071)
    ox = field(rng, dim, 19)
    mill = brushed(rng, dim, 16, 510)
    pits = saturate((-fine-2.10)*1.8)*saturate(.41-.36*ox)
    # Directional satin on the rolled stock. A second, softer scale
    # carries the variation when the hairlines fall below a screen pixel.
    hair = scratches(rng, dim, 116)
    tone = 2.6*fine + 2.3*mill + 1.7*flake + 2.4*coarse + 1.5*ox - 23*pits
    height = .013*fine + .018*mill + .012*flake - .28*pits - .31*hair
    gloss = rough + .016*mill + .022*coarse + .032*ox + .027*flake + .23*pits
    cavity = 1-.24*pits
    # Rubber leaves short crescent-shaped drags where a boot turns.
    across = name in ('rs_crossing', 'rs_step')
    along = name == 'rs_aisle'
    u, v = (y, x) if across else (x, y)
    drag = brushed(rng, dim, 180, 8)
    if across:
        drag = drag.T
    traffic = np.exp(-((u+.019*coarse)/.354)**4) if across or along else .26
    buff = traffic*saturate(.67+.13*drag+.15*coarse+.1*ox)
    gloss -= .128*buff
    tone += 6*buff + 11*hair
    for _ in range(6 if across or along else 2):
        cx, cy = rng.uniform(-.34,.34,2)
        du, dv = u-cx, v-cy
        radius = rng.uniform(.09,.19)
        arc = np.hypot(du,dv+radius)-radius
        stroke = np.exp(-(du/.079)**4) * band(arc,.009,.013)
        rubber = stroke*saturate(.46+.21*flake+.22*fine+.17*np.sin(arc*970))
        tone -= 20*rubber
        gloss += .13*rubber
    # A thin protected oxide line and a broken reveal of bare steel.
    # Keep chips off the middle of the sheet. The actual bolts and
    # traction ribs are geometry, so there are no painted copies of them.
    rim = band(edge-.006,.005,.006)
    stain = np.exp(-np.maximum(edge,0)*48)*saturate(.61+.16*ox+.13*flake)
    wear = rim*saturate(.47+.52*ox+.35*flake)
    for side in (-1,1):
        dx, dy = x-side*.354*1.231, abs(y)-.387*1.470
        r = np.hypot(dx,dy)
        grit = np.exp(-(r/.036)**2)
        stain += .3*grit
        wear += band(r-.044,.006,.012)*saturate(.21+.44*flake+.18*fine)
        gloss -= .099*np.exp(-(r/.083)**2)
    if name == 'rs_step':
        for j in range(3):
            d = abs(x)-(.386-j*.022)*1.231
            stain += .75*band(d,.01,.011)*band(y,(.254-j*.02)*1.47,.01)
    bare = saturate(wear*(.78+.34*fine)+.32*hair)
    height += .18*rim - .23*bare
    tone += 5*rim-11*stain
    cavity -= .14*stain
    coat = saturate(.16 + .07*ox - .09*buff - .14*stain)*(1-bare)
    return tone, height, gloss, cavity, coat, bare


def woven(name, rng, s, t, fine, flake, coarse, rough):
    """Dyed yarn in the bedding, coarser basket weave on the kit bag."""
    dim = len(s)
    web = name in ('rs_canvas', 'rs_web', 'rs_holland')
    count = 118 if web else 208
    # Distort the weave with yarn tension. Avoid the old broad, dark
    # crosshatch which looked like brushed metal at the bunk camera.
    x = s*count+.06*flake+.21*coarse
    y = t*count+.06*field(rng,dim,60)+.19*field(rng,dim,11)
    warp = np.cos(2*np.pi*x)
    weft = np.cos(2*np.pi*y)
    over = np.cos(np.pi*x)*np.cos(np.pi*y) if web else np.sin(np.pi*(x+y)*.5)
    twill = .5*((1+over)*warp+(1-over)*weft)
    nap = field(rng,dim,186)
    dye = 2.5*coarse+2*flake+2.7*nap+2.8*fine
    ridge = .16*twill+.043*nap+.019*fine
    tone = dye+6*twill
    gloss = rough-.035*nap-.055*twill
    cavity = .986+.014*twill
    if name == 'rs_holland':
        # Coarse, sun-faded dust sheet. Stitch the double hem in the
        # pattern plane so its spacing survives the fall over the chair.
        x = (np.minimum(s, 1-s)-.02)*2.42
        y = (np.minimum(t, 1-t)-.02)*1.37
        edge = np.minimum(x, y)
        seam = band(edge-.022, .0026, .002)
        stitch = band(edge-.017, .0015, .002)*saturate(.55+np.sin(890*s+520*t))
        grime = saturate(.62-.3*coarse+.22*flake-1.6*edge)
        crease = field(rng, dim, 17)+.27*flake
        pulls = np.exp(-3.5*abs(crease))*(.3+.7*np.exp(-9*abs(edge)))
        tone += 4*coarse - 31*grime - 14*pulls - 16*seam + 7*stitch
        ridge += .25*crease - .45*pulls - .59*seam + .32*stitch
        cavity -= .14*seam + .08*pulls
    if name in ('rs_drape', 'rs_percale'):
        # Cot fabric. Gather at the tucked sides, then let the fabric
        # relax towards the middle. UVs leave 3% for the rolled edge.
        u, v = s-.5, t-.5
        edge = .47-np.maximum(abs(u), abs(v))
        # Creases of three sizes that branch and fade like slept-in linen.
        pull = .7*field(rng, dim, 9)
        strain = field(rng, dim, 14) + .4*field(rng, dim, 33) + .13*flake
        small = field(rng, dim, 27) + .35*flake
        gathers = np.exp(-6*abs(strain))*saturate(1.1-3*edge) + .55*np.exp(-7*abs(small))*saturate(.6+pull)
        hem = band(edge-.014, .0017, .0018)
        stitch = band(edge-.019, .001, .001)*saturate(.78+np.cos(2*np.pi*(u+v)*137))
        tone += 4*pull + 2*strain - 4*gathers - 18*hem + 25*stitch
        ridge += .30*strain - .34*gathers - .48*hem + .52*stitch
        cavity -= .03*gathers + .14*hem
        gloss -= .045*pull
    if name == 'rs_pillow':
        # Piped edge on the bunk pillow, visible in the wake-up close-up.
        u, v = (s-.5)*.73, (t-.5)*.44
        a, b = .365-abs(u), .22-abs(v)
        d = .073-np.hypot(np.maximum(.073-a,0),np.maximum(.073-b,0))
        run = np.where(a<b,v,u)
        piping = band(d-.029,.0035,.002)
        stitch = band(d-.041,.0012,.001)*saturate(.95+np.cos(2*np.pi*run/.006))
        tone += 14*piping - 31*saturate((.037-d)*580) + 32*stitch
        ridge += .62*piping+.36*stitch-.43*band(d-.037,.0016,.002)
        cavity -= .24*band(d-.037,.002,.004)
    if name in ('rs_issue', 'rs_turnback'):
        # One cut piece per UV island. The spare has more cloth in the
        # turnback. The made berth keeps the scripted shoulder line flat.
        spare = name == 'rs_turnback'
        width, length = (1.358, 2.36) if spare else (1.415, 2.758)
        u, v = (s-.5)*width, (1-t)*length
        a, b = .5*width-abs(u), np.minimum(v, length-v)
        d = np.minimum(a,b)
        run = np.where(a<b,v,u)
        # Keep the narrow foot binding dark against the burgundy frame.
        hem = band(d-.044,.003,.004)
        thread = band(d-.033,.0014,.0017)+band(d-.054,.0014,.0017)
        thread *= saturate(.87+np.cos(2*np.pi*run/.010))
        fold = v-(.344+.063*u if spare else .896+.004*np.sin(11*u))
        crease = band(fold,.004,.009)
        cuff = saturate(.5-fold/.008)
        seam = band(fold+.017,.0016,.0019)*saturate(.92+np.cos(2*np.pi*u/.009))
        if not spare:
            head = v-.523
            cuff *= saturate(.5+head/.010)
            crease += band(head,.003,.005)
            seam += band(head-.015,.0017,.002)*saturate(.92+np.cos(2*np.pi*u/.009))
        # Worn nap catches light in patches across the long creases.
        grain = field(rng,dim,23)
        rub = np.sin(18*u+9*v+.92*coarse+.4*grain)
        wear = saturate(.49+.32*rub+.13*flake+.12*grain)
        tone += 4*coarse+3*grain+13*wear+nap
        gloss -= .18*wear+.03*grain
        tone += cuff*(81+3*nap)-22*crease+34*seam
        ridge += .51*thread-.49*hem+.32*seam-.72*crease+.18*grain
        tone += 46*thread-19*hem-16*saturate((.043-d)*360)
        cavity -= .22*hem+.28*crease
        if spare:
            # Hand repair near the foot. Patch and stitches follow the
            # drape, even where the corner rolls over the mattress.
            x, y = u-.437, v-2.064
            x, y = x+.083*y, y-.083*x
            dx, dy = abs(x)-.102, abs(y)-.063
            edge = np.maximum(dx,dy)+.001*flake
            patch = saturate(.5-edge/.002)
            needle = np.where(dx>dy,y,x)
            stitch = band(edge+.009,.002,.002)*saturate(.8+np.cos(2*np.pi*needle/.011))
            ridge += .81*patch+.54*stitch-.36*band(edge,.002,.003)
            tone += 21*patch + 43*stitch - 22*band(edge,.003,.003)
            cavity -= .20*band(edge,.002,.005)
            gloss += .07*patch
    return tone, ridge, gloss, cavity



def crown_pressings(dim):
    """Nine dies keyed to the ceiling UVs. Draw the seam and both rolled lips."""
    groove = np.zeros((dim, dim), np.float32)
    lip = np.zeros_like(groove)
    shadow = np.zeros_like(groove)
    size = dim // 3
    # Coordinates in hundredths of a panel. The long side is about 2 m.
    y, x = (np.indices((size, size), dtype=np.float32)+.5)*(100/size)

    def score(weight, *points):
        distance = np.full_like(x, 100)
        for (a,b),(c,d) in zip(points, points[1:]):
            dx, dy = c-a, d-b
            t = saturate(((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy))
            distance = np.minimum(distance, (x-a-dx*t)**2+(y-b-dy*t)**2)
        r = np.sqrt(distance)
        width = .20 + .34*weight
        # The enamel rounds over the pressing before falling into the joint.
        for target, mask in ((groove, band(r,width,.29)),
                             (lip, band(r-width-.25,.135,.23)),
                             (shadow, np.exp(-r/1.37))):
            part = target[row:row+size, col:col+size]
            np.maximum(part, weight*mask, out=part)

    for tile in range(9):
        row, col = (i*size for i in divmod(tile,3))
        # Two unequal edge keys carry through the outer band on each sheet.
        k = (32, 31, 69)[tile%3]
        score(1, (k,4),(k,14))
        score(.44, (k+2,4),(k+2,23),(k+5,23))
        score(.53, (k,92),(k,96))
        if tile >= 6:
            # Leave an uninterrupted flange around the instrument cutout.
            for sign in (-1,1):
                x0 = 50 + sign*28
                score(.72,(x0,26),(x0,65),(x0+sign*4,69),(x0+sign*13,69))
                score(.43,(x0+sign*4,69),(x0+sign*4,85))
                score(.48,(x0,39),(x0+sign*16,39))
            continue

        score(.47,(5,25),(31,25),(31,19))
        score(.48,(6,36),(24,36),(30,46))
        score(.38,(19,36),(19,61))
        # The stepped joint is modelled. Keep the paint darkening light
        # enough for the rolled edge to pick up the cabin lamps.
        for left, top, right, base in crown_covers(tile):
            score(.48, (left,top),(right-2,top),(right,top+2),(right,base),(left,base))
            score(.28, (left,base),(left,top))
        if tile in (0, 5):
            for _, top, _, _ in crown_covers(tile):
                score(.46,(44,top+2),(74,top+2),(74,top+14))
                score(.38,(60,top+2),(60,top+17))
            score(.84,(51,71),(77,71),(77,95))
            score(.37,(56,71),(68,83),(77,83))
            score(.52,(84,18),(84,31),(95,31))
        elif tile in (1, 3):
            score(.49,(55,73),(85,73),(85,48))
            score(.52,(65,94),(65,84),(88,84))
            score(.43,(38,36),(62,36),(62,57),(48,57))
        else:
            score(.8,(51,17),(75,17),(75,9))
            score(.72,(51,64),(83,64))
            score(.48,(74,42),(74,59))
            score(.43,(86,14),(86,29),(94,29))
    return groove, lip, shadow



def liner_finish(rng, s, t, fine, flake, coarse, rough):
    """Two tools on one sheet. Coordinates follow formed_skin around the roll."""
    dim = len(t)
    x = abs(((2*s) % 1 - .5)/.96)
    # Blender UVs run up from the toe. The saved texture starts at the waist.
    y = (.99-t)/.98
    # Follow the actual die on both curves. Only the inside of the rolled
    # edge collects residue. The highlight stays on the outer shoulder.
    distance = np.maximum.reduce([np.minimum(y-a, b-y) for a, b in LINER_FIELDS])
    fillet = saturate(1.-distance/.032)
    width = .438 - .083*(1.-np.sqrt(1.-fillet**2))
    rim = np.minimum(width-x*(LINER_PANEL-.012), distance*2.6)
    trough = np.exp(-((rim-.019)/.014)**2)
    shoulder = np.exp(-((rim+.003)/.009)**2)
    stain = saturate(.62+.16*coarse+.13*flake+.12*fine)
    # Two jogs in the end seam for the locating tabs. Keep the small
    # fasteners outside the pressed fields and away from the torn keeper.
    end = np.minimum(y, 1-y)
    tab = abs(x-.277) - .084
    seam = np.minimum(abs(end-np.where(tab < 0, .032, .009)),
                      np.maximum(abs(tab)*.42, abs(end-.0205)-.0115))
    cut = .72*band(seam, .0017, .002)
    lip = band(seam-.0034, .0014)
    studs = np.zeros_like(x)
    for u, v in ((.409, .054), (.244, .429), (.409, .944)):
        radius = np.hypot((x-u)*.43, abs(y-v)-.007)
        studs = np.maximum(studs, band(radius, .004, .002))
    # One pattern carries three punched fingers. Its neighbour has the
    # wider transverse step instead. Interrupt the strokes at the returns.
    slit = np.maximum(.42*(x-.058), np.minimum.reduce([abs(y-v) for v in (.531,.556,.581)])-.006)
    notch = np.maximum(.42*(x-.376), abs(y-.60)-.055)
    # The torn sheets keep the same UVs as the wall. Keep the grouped
    # slots below the tear and leave space for the keeper above them.
    slots = np.maximum(.43*(x-.066), abs(abs(y-.224)-.025)-.005)
    slots = np.minimum(slots, np.maximum(.43*(x-.066), abs(y-.224)-.005))
    keeper = np.maximum(.43*(x-.053), abs(y-.327)-.008)
    detail = np.where(s > .5, slit, notch)
    detail = np.where(y < .404, np.where(s > .5, slots, keeper), detail)
    cut += band(detail, .0018)*.56
    lip += band(detail+.004, .0016)*.73
    # The areas nearest the light rail sit in its shadow. The exposed
    # heel catches a little rubbed primer along the removable edge.
    shadow = np.exp(-np.maximum(0, 1-y)*7.5)
    grime = np.exp(-abs(seam)*45)*saturate(.5+.24*flake+.16*coarse)
    rub = brushed(rng, dim, 23, 159)
    chips = saturate((.35*flake+.22*fine+.135*rub+.37*grime-1.06)*2)
    tone = (3*fine + 3*flake + 3.8*coarse + 2.4*rub - 33*shadow - 21*grime
            - 79*cut + 34*lip - 99*studs - 61*chips)
    tone += 11*shoulder - 43*trough*stain - 6*saturate(rim*50)
    height = .021*fine + .018*rub - .72*cut + .18*lip - .82*studs - .23*chips
    height += .21*shoulder - .36*trough
    gloss = rough + .038*coarse + .029*rub + .10*grime + .12*cut - .072*lip
    gloss += .078*trough - .055*shoulder
    cavity = 1 - .23*cut - .19*studs - .12*shadow - .12*trough
    bare = .46*studs + .23*chips
    coat = saturate(.54 + .11*coarse - .28*grime - bare)
    # The large curves are already in the mesh. Form the return just inside
    # their rolled edge and sink the small finger tabs into the same sheet.
    # Round the inside corners of the reveal without moving the outer lip
    # away from the existing geometry on the straight runs and the bends.
    side = np.maximum(.438 - x*(LINER_PANEL-.012), 0)
    end = np.maximum(distance*2.6, 0)
    corner = np.maximum(.115-side, 0)**2 + np.maximum(.115-end, 0)**2
    seat = np.minimum(rim, .115-np.sqrt(corner))
    inset = rolled_edge((seat-.002)/.029)
    fingers = rolled_edge(-detail/.005)
    pressing = 5.5*inset + 3.8*fingers
    # Occlusion falls away from the inside corner. Leave the broad centre
    # clean, with more shadow in the small, narrow slots than the wide step.
    inside = inset*np.exp(-np.maximum(seat-.028, 0)/.015)
    slot = (s > .5) | (y < .404)
    pocket = fingers*np.where(slot, .76, .18 + .5*np.exp(detail.clip(-1, 0)/.009))
    tone += 12*shoulder - 24*inside - 58*pocket
    cavity -= .21*inside + .32*pocket
    gloss += .06*inside + .13*pocket
    height -= .47*pressing
    relief_mm = .85*shoulder + .45*lip - pressing - 2.6*cut - 1.7*studs
    return tone, height, gloss, cavity, coat, bare, relief_mm


def case_wear(s, t, flake, fine, coarse):
    """Distances on the unfolded case in metres. See fixtures.Footlocker.surface."""
    u, v = 2*abs(s-.5), 2*abs(t-.5)
    z = .70-v
    top = (v <= .30) & (u <= .60)
    front = (v > .30) & (v <= .70) & (u <= .60)
    # The lid lip, exposed upper corners and the seam of the removable plate.
    lip = np.minimum(abs(u-.60), abs(v-.30))
    inset = np.maximum(u-.15, abs(v-.114)-.095)
    seat = np.maximum(abs(abs(u-.532)-.021)-.009, abs(v-.195)-.0245)
    inset = np.minimum(inset, seat)
    edge = np.where(top, np.minimum(lip, abs(inset)), lip)
    foot = np.minimum.reduce([abs(u-a) for a in (.109, .293, .484)])
    rib = np.maximum(foot-.022, abs(z-.096)-.060)
    lock = np.maximum(u-.115, abs(z-.276)-.051)
    grip = np.maximum(v-.125, abs(.999-u-.233)-.026)
    joint = np.where(top, abs(inset), np.where(front, np.minimum(abs(rib), abs(lock)), abs(grip)))
    edge = np.minimum(edge, joint)
    edge = np.minimum(edge, np.where(front, abs(z-.345), 1.))
    # Keep recesses dark and polish the exposed metal just outside them.
    contact = np.exp(-joint/.0045)
    rub = np.exp(-edge/.024)
    shoe = front * np.exp(-((z-.046)/.045)**2)
    palm = np.where(top, np.hypot(u, v-.28), np.where(front, lock, grip))
    wiped = np.exp(-(palm/.078)**2)
    wear = saturate(.41+.31*flake+.22*coarse+.16*fine)
    chip = saturate(1.5*rub+wear+.25*shoe-1.62)
    return contact, rub, shoe, wiped, chip


def hatch_scars(dim, fine, flake):
    """Project the openings onto the closed leaves, in hatch UV space."""
    from PIL import ImageFilter

    from hatch_damage import LOWER, UPPER

    # Draw in physical units so the fine heat rings stay round on the
    # wide shutter. Use the actual cutters rather than two ellipse stamps.
    scale = dim / 3
    mask = Image.new('L', (round(5.7 * scale), dim))
    ink = ImageDraw.Draw(mask)
    for hit in (LOWER, UPPER):
        for path in hit.openings():
            # The TGA rows run down from the top of the projected hatch.
            ink.polygon([((x + 2.85) * scale, (2.91 - z) * scale) for x, z in path], fill=255)

    def spread(radius):
        blur = mask.filter(ImageFilter.GaussianBlur(radius * scale))
        return np.asarray(blur.resize((dim, dim), Image.Resampling.LANCZOS), dtype=np.float32) / 255

    # A dark narrow split, blistered primer and diffuse soot. Each cluster
    # has its own spray direction along the torn edge.
    rim = spread(.009)
    heat = spread(.027)
    ash = spread(.106)
    t, s = (np.indices((dim, dim), dtype=np.float32) + .5) / dim
    rays = np.zeros_like(ash)
    rng = np.random.default_rng(381)
    for hit, size, u, v, slope in ((LOWER, .52, -.16, -.12, .72),
                                  (UPPER, .43, .05, -.056, -.82)):
        dx = (s - .5) * 5.7 - hit.x - u
        dz = 2.91 - t * 3 - hit.z - v
        angle = (np.arctan2(dz, dx) + np.pi) / (2 * np.pi)
        radius = np.hypot(dx, dz)
        fan = np.zeros_like(radius)
        for n in (67, 183, 473):
            grain = rng.random(n).astype(np.float32)
            at = angle * n + radius * 1.7
            i = at.astype(int)
            fan += grain[i % n] * (1 - (at - i)) + grain[(i+1) % n] * (at - i)
        bias = saturate(.54 + (slope * dx - dz * .28) / (radius + .02))
        rays += saturate(1.09 - radius / size)**2 * saturate(fan - .74) * bias
    rough = .11 * fine + .19 * flake
    soot = saturate((ash * 2.45 + rays * .52) * (1 + rough))
    primer = saturate(heat * (2.6 + rough) - rim * 2.5)
    chips = saturate(rim * 3.2) * saturate(.49 + .38 * fine + .33 * flake)
    return soot, primer, chips


def periodic_spots(rng, dim, s, t, count, radius, coarse, flake):
    """Soft round marks that wrap across the tile edges, plus their rims."""
    body = np.zeros_like(s)
    rim = np.zeros_like(s)
    for _ in range(count):
        cx, cy = rng.uniform(0, 1, 2)
        size = rng.uniform(*radius)
        squash = rng.uniform(.75, 1.3)
        dx = (s-cx+.5) % 1-.5
        dy = ((t-cy+.5) % 1-.5)*squash
        # Bend the outline with both noise scales so no stain reads as a circle.
        r = np.hypot(dx, dy)/size + .22*coarse + .16*flake
        strength = rng.uniform(.45, 1)
        body = np.maximum(body, strength*(1-rolled_edge((r-.4)/.6)))
        rim = np.maximum(rim, strength*band(r-1, .03, .12)*saturate(.55+.45*flake))
    return body, rim


def neglected_floor(name, rng, dim, s, t, coarse, flake, albedo, gloss, height, cavity):
    """Months without cleaning on the apartment's mineral floor.

    Fine dust greys and dulls the polish. Grit packs into the slab joints.
    Dried spills leave faint blotches with a darker tide line, and boots
    leave short black heel marks. One texture covers four slabs, so every
    mark stays small and no single mark stands out.
    """
    drift = field(rng, dim, 5)
    grit = field(rng, dim, 210)
    film = saturate(.30 + .13*drift + .07*coarse + .06*grit + .03*flake)
    packed = np.zeros_like(s)
    if name != 'rs_ink':
        ds = np.abs((s+.25) % .5-.25)
        dt = np.abs((t+.25) % .5-.25)
        d = np.minimum(ds, dt) if name == 'rs_flag' else ds
        packed = np.exp(-(d/.0019)**2)*saturate(.7+.3*grit)
    blot, tide = periodic_spots(rng, dim, s, t, 6, (.014, .05), coarse, flake)
    heel = scratches(rng, dim, 24, length_scale=.42)
    heel = np.asarray(Image.fromarray((heel*255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(1.3)), dtype=np.float32)/255
    heel = saturate(heel*2.2)*saturate(.6+.4*coarse)
    specks = saturate((grit-2.05)*1.6)
    dust = np.array([148, 141, 126], dtype=np.float32)
    albedo += (.56*film)[..., None]*(dust-albedo)
    albedo += (.20*blot)[..., None]*([171, 163, 146]-albedo)
    albedo += (.2*tide)[..., None]*([96, 88, 76]-albedo)
    albedo += (.3*packed)[..., None]*([84, 78, 69]-albedo)
    albedo += (.38*heel)[..., None]*([52, 49, 46]-albedo)
    albedo += (.3*specks)[..., None]*([70, 66, 60]-albedo)
    gloss = gloss + (.93-gloss)*saturate(.34*film+.7*packed+.45*blot+.3*tide)
    gloss = gloss - .07*heel
    height = height + .05*film*grit - .09*packed + .04*tide
    cavity = cavity - .12*packed
    return albedo, gloss, height, cavity


def neglected_plaster(rng, dim, coarse, flake, albedo, gloss, height, tall=False):
    """Stale air and lamp heat on painted plaster. The tile repeats every
    metre, so broad grime stays soft and the sparse mould specks stay tiny.
    On the tall fields even soft blotches show as a repeating pattern from
    across the room, so their grime is even but for faint vertical runs."""
    if tall:
        grime = saturate(.40+.07*brushed(rng, dim, 90, 5))
    else:
        grime = saturate(.45+.16*field(rng, dim, 9)+.14*field(rng, dim, 23)+.1*coarse)
    mould = saturate((field(rng, dim, 260)-2.15)*1.4)*saturate(grime+.2)
    albedo += (.27*grime)[..., None]*([84, 82, 72]-albedo)
    albedo += (.5*mould)[..., None]*([58, 60, 50]-albedo)
    gloss = gloss + (.95-gloss)*.25*grime
    height = height + .02*mould*flake
    return albedo, gloss, height


def chipped_paint(name, rng, s, t, albedo, gloss, height, cavity):
    """Old grey-green paint over blue primer and dark steel, as on the original
    sheet `PLC_RepTab2`. The paint has worn thin in wide patches, flaked off in
    ragged chips and cracked. The worktop is mapped in metres, so its border,
    rivets and torn patch stay in place."""
    dim, top = len(s), name == 'rs_worktop'
    hood = name == 'rs_hood'
    wide, deep = (1.82, .85) if top else (1, 1) if hood else (1.8, 1.8)

    def noise(per_metre):
        return brushed(rng, dim, max(2, round(per_metre*wide)), max(2, round(per_metre*deep)))

    def rough_edge(first, octaves, fall=.62):
        total = sum(fall**k*noise(first*2**k) for k in range(octaves))
        return total/np.sqrt(sum(fall**(2*k) for k in range(octaves)))

    broad = rough_edge(2.4, 7)
    ragged = rough_edge(9, 6, .74)
    grit = noise(190)
    x, y = (s-.5)*1.82, (.5-t)*.85-.058   # Metres on the bench, for the worktop.
    amount = {'rs_verdigris': 0, 'rs_worktop': -.05, 'rs_louvre': -.75, 'rs_hood': -1.1}[name]
    thin = saturate((broad+.42*ragged+.22*grit+amount-.42)*1.7)
    flaked = ragged+.42*broad+amount-1.62
    # Handled edges and the sweep of the right hand are rubbed smooth.
    rub = np.zeros_like(s)
    patch = np.zeros_like(s)
    seam = np.zeros_like(s)
    lip = np.zeros_like(s)
    rivet = np.zeros_like(s)
    if top:
        rub = np.exp(-((x-.33)/.44)**2-((y+.126)/.26)**2)
        # A square of newer paint. Two sides still follow the masking tape.
        # The other two have torn away.
        tape = np.minimum(.497-x, y+.142)
        torn = np.minimum(x-.055-.05*ragged-.05*broad, .150-y+.05*ragged+.05*broad)
        patch = saturate(np.minimum(tape/.0015, torn/.003))
        lip = band(tape, .003, .002)*saturate(torn/.01)
        thin *= 1-.8*patch
        flaked = flaked-.55*patch-.45*rub
        # The pressed border steps round two clips on the front edge.
        cx, cy = abs(x), y+.058
        # The guard hides the front of the plate, so the border sits further in.
        inset = np.minimum(.8885-cx, np.minimum(.4065-cy, .376+cy))
        clip = (abs(cx-.47) < .085) & (cy < 0)
        line = np.where(clip, inset-.062, inset-.042)
        ends = np.where(cy < 0, np.maximum(abs(abs(cx-.47)-.085), np.maximum(.042-inset, inset-.062)), 9)
        seam = np.maximum(band(line, .0022, .0018), band(ends, .0022, .0018))
        lip = np.maximum(lip, .6*band(line-.006, .002, .002))
        for u in (-.79, -.47, -.158, .158, .47, .79):
            for v in (-.287, .317):
                hole = np.hypot(cx*np.sign(x)-u, cy-v)
                rivet = np.maximum(rivet, saturate((.0062-hole)/.0015))
                seam = np.maximum(seam, .7*band(hole-.0078, .0012, .0012))
        thin = saturate(thin+.5*saturate((.05-inset)/.05))
        flaked = np.maximum(flaked, ragged+.9*saturate((.03-inset)/.03)-1.35)
    chip = saturate(9*flaked)
    # Hairline cracks follow the contours of two slow fields.
    crack = np.zeros_like(s)
    for k in range(2):
        slow = rough_edge(2.6, 6, .5)
        slope = np.hypot(*np.gradient(slow))+1e-4
        crack = np.maximum(crack, saturate(1.35-abs(slow)/slope)*saturate(noise(5)*1.6-.95))
    crack *= 1-chip
    grime = saturate(.34+.30*rough_edge(1.7, 5))
    if hood:
        # Soot has settled above the lower lip, 1.2 m from the floor.
        up = 1-t-.2
        soot = saturate((.30-up+.03*ragged+.05*broad)/.22)*(up > -.02)
        grime = saturate(grime+.75*soot)
    if name == 'rs_verdigris':
        grime = saturate(grime+.17*brushed(rng, dim, 120, 5))
    albedo = albedo+(6*broad+8*ragged+5*grit)[..., None]
    # Only the bench has blue primer. The hood is plain grey under its paint.
    primer = np.array([88, 84, 79] if hood else [74, 88, 93])
    # Fine speckles where the top coat has worn through to the primer.
    fleck = saturate(1.1*noise(75)+.5*ragged-.85)*(1-.6*patch)
    albedo += (.38*fleck)[..., None]*(primer+8-albedo)
    albedo += patch[..., None]*[24, 25, 20]+(13*rub*(1-chip))[..., None]
    albedo += (.78*thin)[..., None]*(primer+(9*grit)[..., None]-albedo)
    albedo += (.30*grime*(1-.6*rub))[..., None]*([60, 68, 60]-albedo)
    # Dirt collects against the raised edge of every flake.
    rim = Image.fromarray((255*chip).astype('u1')).filter(ImageFilter.GaussianBlur(dim/420))
    rim = np.asarray(rim, dtype=np.float32)/255
    rim = saturate(4*rim*(1-rim))*(1-chip)
    albedo += (.30*rim)[..., None]*([46, 48, 42]-albedo)
    albedo += (.93*chip)[..., None]*(np.array([44, 48, 50])+(7*ragged)[..., None]-albedo)
    rust = saturate(noise(34)*.9-.75)*chip
    albedo += (.55*rust)[..., None]*([92, 63, 42]-albedo)
    albedo += (.6*crack)[..., None]*([38, 41, 38]-albedo)
    albedo += (.82*seam)[..., None]*([30, 33, 32]-albedo)
    albedo += (18*lip)[..., None]+(16*rivet)[..., None]
    score = scratches(rng, dim, 150, length_scale=.5)
    bare = saturate(.30*score*(.35+rub)+.20*saturate(4*chip*(1-chip))+.18*rivet)
    height = height+.10*patch-.42*chip-.30*crack-.75*seam+.25*lip+.5*rivet-.05*score+.02*grit*(1-chip)
    gloss = gloss+.07*grime+.05*thin-.13*chip-.13*rub+.22*rust
    cavity = cavity-.30*chip*rim-.35*crack-.5*seam
    return albedo, gloss, height, cavity.clip(.2, 1), bare



def pier_plates(name, rng, s, t, albedo, gloss, height, cavity):
    """Brushed blue-grey plates, as on the original sheet `lts_pwall04`. It has
    thin horizontal score lines and a bright edge beside every dark seam. The
    dust, the runs under the vents and the bare edges are our own additions."""
    dim = len(s)
    low, tall = SHEETS[name[3:]]
    x, z = (s-.5)*WIDTH, low+(1-t)*tall
    ax = abs(x)

    def noise(across, up):
        """Grain with this many cells per metre."""
        return brushed(rng, dim, max(2, round(across*WIDTH)), max(2, round(up*tall)))

    broad = .7*noise(.9, .7)+.5*noise(2.3, 1.7)+.3*noise(6, 5)
    ragged = .6*noise(18, 14)+.5*noise(45, 36)+.4*noise(110, 90)
    drawn = .6*noise(130, 1.6)+.5*noise(60, .8)     # Vertical brushing.
    # Signed distance to the taper. It is positive on the outer plates.
    taper = np.full_like(s, 9)
    for z0, z1, w0, w1 in TAPER:
        slope = (w1-w0)/(z1-z0)
        tier = (z > z0-.01) & (z < z1+.01)
        taper = np.where(tier, (ax-w0-(z-z0)*slope)/np.hypot(1, slope), taper)
    joints = np.min([abs(z-j)-(.10 if j == 6.11 else 0) for j in JOINTS], axis=0)
    upright = np.where(z > 1.951, abs(ax-UPRIGHT)-.033, 9)
    corner = np.where(z > 1.951, abs(ax-1.712), 9)
    seam = np.min([abs(taper), abs(joints), abs(upright), corner], axis=0)
    # Each plate took the paint slightly differently.
    tier = np.searchsorted(JOINTS, z.ravel()).reshape(z.shape)
    column = np.where(taper < 0, 0, np.where(ax < UPRIGHT, 1, 2))*np.where(x < 0, -1, 1)+2
    shade = rng.uniform(-1, 1, (len(JOINTS)+1, 5))[tier, column]
    # The original scatters dark and light score lines over every plate.
    dark, light = np.zeros_like(s), np.zeros_like(s)
    for i in range(round(16*tall)):
        length, thick = rng.uniform(.08, .52), rng.uniform(.0022, .0042)
        u, v = rng.uniform(-1.75, 1.75), low+rng.uniform(0, tall)
        a, b = (int(np.clip(k, 0, dim)) for k in ((u/WIDTH+.5)*dim, ((u+length)/WIDTH+.5)*dim))
        c, d = (int(np.clip(k, 0, dim)) for k in ((1-(v+.03-low)/tall)*dim, (1-(v-.03-low)/tall)*dim))
        line = band(z[c:d, a:b]-v, thick, .003)*rng.uniform(.35, 1)
        part = (dark if i % 3 else light)[c:d, a:b]
        np.maximum(part, line, out=part)
    clear = saturate((seam-.02)/.02)
    dark, light = dark*clear, light*clear
    # Dust and damp run down from the joints, the bars and the vents.
    runs = np.zeros_like(s)
    thread = saturate(.45+.55*noise(48, .5)+.35*noise(17, .4))
    for j in JOINTS:
        drop = j-z
        runs = np.maximum(runs, .55*(drop > 0)*np.exp(-drop/(.16+.22*thread)))
    marks = [(u, v, w, .55, .20) for u, v, w, _ in bars()]
    marks += [(u, v+VENT_STEP*(n-1), w, 1, .48) for u, v, n, w, _ in VENTS]
    for u, v, w, amount, reach in marks:
        drop = v-z
        side = saturate((w/2+.02+.012*ragged-abs(x-u))/.06)
        runs = np.maximum(runs, amount*side*(drop > 0)*np.exp(-np.maximum(drop, 0)/(reach*(.4+thread))))
    runs *= saturate(1.5*thread-.25+.2*ragged)
    dirt = saturate(np.exp(-seam/.030)*(.62+.25*ragged+.2*broad))
    # Handling polishes the wall beside the bench, up to head height.
    rub = saturate((2.0-z)/.5)*saturate((z-.7)/.4)*saturate(.4+.35*broad+.2*ragged)
    # Paint has worn off the folded edges in short, broken lengths.
    edge = np.exp(-(seam/.011)**2)*saturate(.35+.6*ragged+.6*noise(5, 4))
    chip = saturate(6*(ragged+.6*broad-1.9))*saturate(1.2-seam/.16)

    albedo = albedo+(4.5*shade+4*broad+3.2*drawn+2.2*ragged)[..., None]
    albedo += (.30*saturate(.25+.5*broad))[..., None]*([84, 93, 110]-albedo)
    albedo += (.52*dark)[..., None]*([44, 45, 54]-albedo)
    albedo += (.42*light)[..., None]*([158, 158, 168]-albedo)
    albedo += (.50*runs)[..., None]*([57, 53, 54]-albedo)
    albedo += (.55*dirt)[..., None]*([46, 44, 47]-albedo)
    albedo += (.55*chip)[..., None]*([62, 64, 70]-albedo)
    albedo += (.55*edge)[..., None]*([138, 141, 150]-albedo)
    bare = saturate(.16*edge+.10*light)
    height = height-.55*dark+.22*light-.22*chip-.10*edge+.05*drawn
    gloss = gloss+.13*runs+.15*dirt-.12*rub+.03*broad-.03*drawn+.05*chip
    cavity = cavity-.22*dark-.22*dirt
    return albedo, gloss, height, cavity.clip(.3, 1), bare


def finish(name, color, rough, metal, save, cabin_finish=False, *, service_wear=False):
    # Start with exactly the same enamel grain on serviceable and failed doors.
    scorched = name == 'rs_burn'
    output = name
    bridge_skin = name in ('rs_ivory', 'rs_opal', 'rs_garnet', 'rs_leaf')
    if scorched or bridge_skin:
        name = 'rs_wine' if name == 'rs_garnet' else 'rs_hatch'
    stock = 'rs_liner' if name in ('rs_strike', 'rs_volley') else name
    if name == 'rs_liftplate':
        stock = 'rs_walk'
    rng = np.random.default_rng(zlib.crc32(stock.encode()))
    tread = name in ('rs_tread', 'rs_tread2', 'rs_tread3', 'rs_step', 'rs_aisle', 'rs_crossing')
    deck = name in ('rs_plate', 'rs_access')
    door = name == 'rs_locker'
    kick = name == 'rs_kick'
    belt = name == 'rs_belt'
    floor = deck or name in ('rs_deck', 'rs_walk', 'rs_border')
    dim = 1024 if tread or deck or name in ('rs_hull', 'rs_iron', 'rs_ruby', 'rs_alloy', 'rs_locker',
                                    'rs_turnback', 'rs_duvet', 'rs_linen', 'rs_claret', 'rs_escut') else 512
    if cabin_finish and name in ('rs_rim', 'rs_frame', 'rs_iron', 'rs_arch', 'rs_ruby', 'rs_pearl'):
        dim = 1024
    if name in ('rs_kick', 'rs_band', 'rs_canvas', 'rs_web', 'rs_rail', 'rs_pillow', 'rs_drape',
                'rs_percale', 'rs_holland', 'rs_patina', 'rs_ledge'):
        dim = 1024
    if name in ('rs_walk', 'rs_border', 'rs_spall', 'rs_hatch', 'rs_wine', 'rs_matting', 'rs_footing'):
        dim = 1024
    pressed_walk = service_wear and stock == 'rs_walk'
    if name in ('rs_issue', 'rs_pad', 'rs_crown', 'rs_deckpress', 'rs_passdeck') or pressed_walk:
        dim = 1536
    liner = stock == 'rs_liner'
    if name in ('rs_worktop', 'rs_pier', 'rs_pierhigh'):
        dim = 2048
    if liner or (service_wear and name == 'rs_case') or name in (
            'rs_verdigris', 'rs_louvre', 'rs_hood', 'rs_drum', 'rs_slate', 'rs_flag', 'rs_sage', 'rs_ink'):
        dim = 1024
    t, s = (np.indices((dim, dim), dtype=np.float32)+.5)/dim
    fine = rng.standard_normal(s.shape, dtype=np.float32)
    coarse = field(rng, dim, 7)
    flake = field(rng, dim, 72)
    if belt:
        # Keep the paint grain round on the wide horizontal service covers.
        coarse = field(rng, dim, 29)*.74
        flake = field(rng, dim, 160)
    tone = 3.1*fine + 1.9*flake + 1.55*coarse
    height = .009*fine + .013*flake
    gloss = rough + .017*fine + .021*coarse + .019*flake
    cavity = np.ones_like(s)
    coat = np.zeros_like(s)
    bare = np.zeros_like(s)
    edge = np.zeros_like(s)
    relief_mm = None

    if liner:
        tone, height, gloss, cavity, coat, bare, relief_mm = liner_finish(
            rng, s, t, fine, flake, coarse, rough)
    elif name in ('rs_limewash', 'rs_soffit', 'rs_vault', 'rs_bluelime', 'rs_skimming', 'rs_celadon'):
        # Mineral infill with a fine pitted skin and broader wiped patches.
        wipe = brushed(rng, dim, 24, 93)
        pores = saturate((-fine-.95)*.88)*saturate(flake+.5)
        tone += 1.3*coarse + 1.7*wipe - 9*pores
        height += .028*coarse + .025*wipe - .17*pores
        gloss += .017*wipe + .054*pores
        if name in ('rs_bluelime', 'rs_skimming', 'rs_celadon'):
            # The original sheets have a fine upright grain. Anything broader
            # than a few centimetres shows as a repeat on these tall fields.
            grit = field(rng, dim, 124)
            # The ceiling is seen from far below, where long strokes look
            # like streaks on the picture. Keep only a trace of them.
            drag = brushed(rng, dim, 170, 11)*(.35 if name == 'rs_skimming' else 1)
            tone += 1.7*grit + 2.9*drag - 2.7*coarse
            height += .012*grit + .024*drag - .036*coarse
            gloss += .018*grit + .02*drag - .02*coarse
    elif name in ('rs_indigo', 'rs_olive', 'rs_blueblack', 'rs_umber', 'rs_flank', 'rs_bright'):
        # Short rubs on the anodised stiles and inset arc of the sliding doors.
        grain = brushed(rng, dim, 24, 164)
        mark = scratches(rng, dim, 96, length_scale=.36)
        tone += 3*grain + 10*mark + 2.1*coarse
        gloss += .024*coarse - .038*grain + .056*mark
        height += .021*grain - .12*mark
    elif name == 'rs_silk':
        # Fine fibres pick up the wall lights. No self illumination.
        tone = 6*coarse + 2*flake
    elif name == 'rs_flimsi':
        # One printed sheet of flimsiplast per texture. Lines of type sit
        # inside wide margins, in paragraphs of six lines, with word gaps
        # and ragged line ends. Light and grime have faded the print and
        # yellowed the film, and an old spill has left a tide mark.
        n = 34
        row = np.minimum((t*n).astype(int), n-1)
        phase = rng.uniform(0, 1, n).astype(np.float32)[row]
        length = rng.uniform(.55, .92, n).astype(np.float32)[row]
        line = band((t*n) % 1-.5, .16, .05)
        words = saturate(((s*11+phase) % 1-.13)/.03)
        inside = band(s-.5, .4, .004)*band(t-.5, .4, .004)*saturate((.1+.8*length-s)/.004)
        ink = line*words*inside*(row % 7 != 6)*saturate(.62+.22*coarse+.12*flake)
        stain = np.hypot(s-.68, t-.31)+.012*coarse
        tide = band(stain-.125, .005, .006)
        tone = 2*coarse + 1.2*flake - 40*ink - 14*tide - 5*(stain < .125) - 6*saturate(.4+.5*coarse)
        gloss += .05*tide - .03*ink
    elif name == 'rs_deadglass':
        # A failed lens section. The tube behind it blackened at both ends
        # before it died, and dust has settled on the cold glass.
        ends = np.exp(-(s/.07)**2) + np.exp(-((1-s)/.07)**2)
        soot = saturate(ends*(.75+.35*flake))
        dust = saturate(.45+.18*coarse+.1*flake)
        tone = 3*coarse + 2*flake - 62*soot - 9*dust
        gloss += .22*dust + .08*soot
    elif name in ('rs_ribcoat', 'rs_channel', 'rs_ledge'):
        drag = brushed(rng, dim, 33, 152)
        buff = saturate(.29*drag-.26*coarse)
        tone += 2.8*drag + 4*buff
        height += .013*drag
        gloss -= .11*buff
    elif name == 'rs_oxblood':
        # Soft mottling on the large panels, finer broken grain in the nap.
        grain = upholstery(rng, s, t, fine, flake)
        nap = field(rng, dim, 44)
        tone += 4*coarse + 2*nap - 12*grain
        height += .022*nap - .12*grain
        gloss += .032*nap + .13*grain
    elif name == 'rs_drum':
        # Three pressings per wrap, clocked to the longitudinal seams.
        # The taper only crosses the sloping 50 mm returns at either edge.
        x = (s*3) % 1
        y = np.minimum(t, 1-t)
        shoulder = rolled_edge((.119-y)/.012)
        taper = band(abs(x-.5)-(.111+.62*y), .006, .005)*shoulder
        ticks = band(x-.5, .022)*band(y-.041, .004, .003)*shoulder
        ticks += band(x-.5, .022)*band(y-.075, .004, .003)*shoulder
        step = band(x-.184, .173, .005)*band(y-.199, .004, .003)
        step += band(x-.354, .005, .004)*band(y-.213, .018, .004)
        cut = saturate(taper + .56*ticks + .48*step)
        lip = band(abs(x-.5)-(.124+.62*y), .005, .005)*shoulder
        wipe = brushed(rng, dim, 18, 144)
        edge = np.exp(-np.minimum(x, 1-x)*55)
        polish = saturate((.47+.31*coarse+.14*flake)*(shoulder+.53*edge))
        roll = band(y-.109, .010, .012)
        seat = 1 - rolled_edge(y/.045)
        tone += 2.7*wipe + 2*coarse + 14*polish - 38*cut + 16*lip - 11*edge + 12*roll - 21*seat
        gloss += .027*wipe - .15*polish + .12*cut - .104*roll
        height += .017*wipe - .85*cut + .12*lip
        relief_mm = -1.65*cut + .16*lip
        cavity -= .32*cut + .16*edge
    elif name in ('rs_flag', 'rs_sage', 'rs_ink'):
        # Fine aggregate in soft mineral flooring. The two polished
        # finishes share a wipe direction with the more diffuse infill.
        flecks = field(rng, dim, 268)
        wipe = brushed(rng, dim, 28, 140)
        pores = saturate(-flecks-1.32)*saturate(.58-.5*fine)
        polish = saturate(.42+.21*coarse+.19*wipe+.16*flake)
        tone += 1.6*flecks + 1.9*wipe - 7*pores
        height += .012*flecks + .016*wipe - .05*pores
        gloss += .04*pores - (.043 if name == 'rs_sage' else .105)*polish
        if name != 'rs_ink':
            # The worked edges catch a little light next to the recessed
            # joint. Two courses per repeat prevent identical adjacent slabs.
            ds = np.abs((s+.25) % .5-.25)
            dt = np.abs((t+.25) % .5-.25)
            d = np.minimum(ds,dt) if name == 'rs_flag' else ds
            joint = np.exp(-(d/.00092)**2)
            lip = np.exp(-((d-.0017)/.0012)**2)
            tone += 6*lip - 27*joint + 1.6*np.sign((s-.5)*(t-.5))
            gloss += .085*joint - .032*lip
    elif name in ('rs_slate', 'rs_patina'):
        # One unbroken dark insert. Polish from hands and wiping fades
        # before the centre, beyond reach from the adjacent seats.
        r = np.hypot(s-.5, t-.5)
        reach = rolled_edge((r-.265)/.19)
        grain = field(rng, dim, 145)
        rub = reach*saturate(.46+.15*coarse+.11*flake+.14*grain)
        hair = scratches(rng, dim, 200, length_scale=.38)*reach
        tone += 1.85*grain + 4*rub + 14*hair
        gloss += .023*grain - .13*rub + .04*hair
        height += .01*grain - .055*hair
    elif name == 'rs_plinth':
        # Brushed sleeve and a slightly burnished lower edge.
        grain = brushed(rng, dim, 29, 416)
        rub = band(t-.039, .022, .033)*saturate(.46+.28*coarse+.16*flake)
        tone += 1.6*grain + 6*rub
        gloss -= .012*grain + .075*rub
        height += .008*grain
    elif name in ('rs_pipe', 'rs_mainpipe'):
        # The wrap follows the bore. U = .5 sits under the coupling.
        # Faint tool rubs beside the nut cut through the dull surface film.
        main = name == 'rs_mainpipe'
        draw = brushed(rng, dim, 14, 114)
        stain = brushed(rng, dim, 42, 16)
        film = saturate(.34 + .24*coarse + .23*stain + .16*flake)
        shoulder = abs(s-.5)
        grime = band(shoulder, .024, .017) * saturate(.78+.25*stain+.14*flake)
        rub = band(shoulder-.032, .006, .009) * saturate(.48+.39*draw+.15*flake)
        tone += 6*draw + 5*stain + 5*coarse - 32*film - 36*grime + 12*rub
        gloss += .17*film + .08*grime - .12*rub - .047*draw
        height += .028*draw + .038*film - .024*rub
        cavity -= .18*grime
        bare = .21*rub
        if main:
            # Patchy dulling on the larger jackets. Broken circumferential
            # wipe marks remain where a sleeve was slid back for servicing.
            bloom = brushed(rng, dim, 65, 34)
            patch = saturate(.45 + .36*coarse + .25*stain)
            oxide = patch*saturate(.68*bloom+.21*flake-.14)
            wipe = band(s-.409, .011, .012)*saturate(.5+.46*coarse+.13*flake)
            grain = brushed(rng, dim, 135, 18)
            tone += 4*bloom + 2*grain - 25*oxide + 12*wipe - 5
            height += .023*oxide + .009*grain
            gloss += .10*oxide - .12*wipe
            bare += .24*wipe
    elif name in ('rs_deckpress', 'rs_passdeck') or pressed_walk:
        tone, height, gloss, cavity, coat, bare, relief_mm = deck_pressing(
            rng, s, t, fine, flake, coarse, rough, passage=name != 'rs_deckpress',
            catches=name != 'rs_liftplate')
        if name == 'rs_passdeck':
            # The original passage exposes reddish primer and pale flecks.
            # Leave the isolated blast scars to the existing room decals.
            drag = scratches(rng, dim, 940, length_scale=.36)
            primer = saturate(1.16 * drag + .13 * flake + .08 * fine - .25)
            height -= .25 * primer
            gloss += .09 * primer
    elif name == 'rs_inlay':
        # Pale satin strips are passive. Leave only faint shoe wear in the finish.
        drag = brushed(rng,dim,22,165)
        tone += 1.8*drag
        gloss += .046*drag+.04*flake
        height += .016*drag
    elif tread:
        tone, height, gloss, cavity, coat, bare = deck_surface(
            name, rng, s, t, fine, flake, coarse, rough)
    elif name == 'rs_diffuser':
        # Stepped mould lines run along the edges of each frosted flute.
        # The fine lines modulate the glass without adding any emission.
        step = saturate((np.abs(s-.5)-.22)*48)
        distance = np.minimum(t,1-t) - (.105+.115*step)
        groove = band(distance, .028, .048)
        height -= .15*groove
        tone += 2*coarse - 26*groove
        gloss += .034*groove
        coat.fill(.16)
    elif name == 'rs_loadmat':
        # Worn flat by sliding cases. Only fine grain and broken rub
        # marks survive on the dusty surface of the loading pads.
        rub = brushed(rng, dim, 41, 206)
        scuff = scratches(rng, dim, 120, length_scale=.35)
        tone += 1.2*coarse + 1.9*rub + 7*scuff
        height += .013*rub - .033*scuff
        gloss += .027*coarse - .034*rub - .13*scuff
    elif name == 'rs_finetread':
        # Low-profile rubber. The fine moulded grain catches light at
        # grazing angles while the field stays quiet at standing height.
        x = (s*48 + .5*(np.floor(t*48) % 2)) % 1 - .5
        y = (t*48) % 1 - .5
        crown = saturate((.46-np.hypot(x, y))*5)
        polish = crown*saturate(.51+.22*coarse+.16*flake)
        height += .048*crown-.012*polish
        gloss -= .078*polish
        tone += 2*crown+1.2*polish-1.8
    elif name in ('rs_matting', 'rs_footing'):
        # Pressed rubber, one metre repeat. Boot traffic smooths the raised
        # pads while dust stays in the channels between them.
        x = (s*24 + .5*(np.floor(t*24) % 2)) % 1 - .5
        y = (t*24) % 1 - .5
        radius = np.hypot(x, y)
        pad = saturate((.414-radius)*11)
        polish = pad*saturate(.46+.27*coarse+.12*flake)
        seam = band(radius-.413, .026, .073)
        height += .33*pad-.081*seam-.071*polish
        gloss += .059*(1-pad)-.185*polish
        cavity -= .19*seam
        tone += 5*pad-11*seam+3*polish
    elif name in ('rs_linen', 'rs_turnback', 'rs_duvet', 'rs_band', 'rs_canvas', 'rs_web', 'rs_issue',
                  'rs_pillow', 'rs_drape', 'rs_percale', 'rs_holland'):
        tone, height, gloss, cavity = woven(name, rng, s, t, fine, flake, coarse, rough)
    elif name == 'rs_pad':
        # A fitted oxblood vinyl pad over the painted bunk tray. Pressed
        # grain, an edge welt and a stitch ditch replace metal scratches.
        u, v = (s-.5)*1.56, (t-.5)*3.09
        a, b = .78-abs(u), 1.545-abs(v)
        corner = np.hypot(np.maximum(.076-a,0),np.maximum(.076-b,0))
        d = np.where(np.minimum(a,b)<.076, .076-corner, np.minimum(a,b))
        run = np.where(a<b,v,u)
        piping = band(d-.025,.005,.009)
        seam = band(d-.043,.004,.005)
        stitches = seam*saturate(.62+np.cos(2*np.pi*run/.013))
        # Scale the pebbled grain in metres on this nearly 2:1 pad.
        grain = upholstery(rng,s*2,t*4,fine,flake)
        tone = 2.1*fine + 2.6*coarse + 2*flake - 7*grain + 12*piping-22*seam+43*stitches
        height = .030*fine-.12*grain+.74*piping-.52*seam+.39*stitches
        gloss = rough-.11*piping+.06*grain+.037*coarse
        cavity -= .078*grain+.16*seam
    elif name == 'rs_claret':
        grain = upholstery(rng, s, t, fine, flake)
        height += -.21*grain + .024*fine
        tone += 3*flake - 14*grain
        gloss += .12*grain - .095 + .03*coarse
        cavity -= .18*grain
    elif name == 'rs_caf':
        # The meniscus is modelled. Keep the liquid smooth under the task lamp.
        tone += 4*coarse
        gloss += .01*coarse
        coat.fill(.94)
    elif name == 'rs_grate':
        u = (s*16+np.floor(t*16)*.5)%1-.5
        v = (t*16)%1-.5
        r = np.hypot(u, v)
        pit = saturate((.32-r)*16)
        height -= 2*pit
        tone += 29*band(r-.33, .025, .06) - 107*pit
        cavity -= .86*pit
        gloss += .43*pit
    else:
        enamel = name in ('rs_hull', 'rs_pearl', 'rs_bone', 'rs_frame', 'rs_ruby',
                          'rs_oxide', 'rs_locker', 'rs_arch', 'rs_kick', 'rs_belt', 'rs_rail', 'rs_enamel',
                          'rs_spall', 'rs_hatch', 'rs_wine', 'rs_canopy', 'rs_crown')
        hair = scratches(rng, dim, 360 if floor else 86)
        if name in ('rs_jamb', 'rs_sill', 'rs_fold'):
            # Low sun rakes across the window returns and picks out every mark.
            hair *= .12
        elif name in ('rs_pier', 'rs_pierhigh'):
            # The bench lamp does the same to the wall behind it.
            hair *= .25
        grain = brushed(rng, dim, 9, dim//2)*metal
        polish = brushed(rng, dim, 17, 91)
        # Metal grain runs in short overlapping strokes. Grease disrupts
        # the reflection before it visibly discolors the surface.
        smear = saturate(.43+.25*coarse+.24*field(rng, dim, 21)+.11*flake)
        height += .042*grain - .43*hair + .013*polish
        tone += 7*grain + 24*hair + 2.1*polish
        if name == 'rs_stowage':
            # Oxide gathers in handling scratches and along the base where
            # the old cases slide on the deck. UVs use metres on each flat.
            grit = field(rng, dim, 74)
            drag = field(rng, dim, 24)
            scuff = saturate(.38*drag + .21*grit + .13*fine + .42*smear)
            foot = saturate((.16-t)*7)
            rub = saturate(.4*scuff + .38*hair + .42*foot + .16*grain)
            tone += 18*drag + 9*grit + 6*flake - 54*scuff - 32*rub
            gloss += .085*scuff - .19*rub
            height += .047*grit - .17*scuff - .18*hair
        gloss += .17*hair - .032*polish + .12*(smear-.5)
        if enamel:
            clear = .53 if name in ('rs_arch', 'rs_ruby', 'rs_frame', 'rs_belt') else .25
            coat = saturate(clear+.034*coarse-.27*hair-.16*smear)
            gloss -= .055
            mottling = field(rng, dim, 94 if belt else 43)
            gloss += .024*mottling + .016*flake
            tone += 1.3*mottling - 3.2*smear
            height += .029*mottling + .012*fine
        if floor:
            # Scuffing changes the reflected image across a plate. Leave
            # darker oxide in pits surrounded by brighter exposed metal.
            wear = field(rng, dim, 32)
            scuff = .5*wear + .35*field(rng, dim, 68) + .15*polish
            pits = saturate((-fine-2.04)*1.7)*saturate(.33-.39*wear)
            gloss += .085*scuff + .032*coarse - .095 + .24*pits
            tone += 4*scuff - 32*pits + 5*smear
            height += .019*scuff - .26*pits
            cavity -= .4*pits
            coat = saturate(.21+.06*scuff-.23*hair-.1*smear)
            # Compress the extremes of the microfinish before cutting in the
            # machined features. Tiny chips should not read as polished holes.
            gloss = .29 + .71*(gloss-.29)
            height *= .72
            tone -= 1.7*fine + 6*hair
        if deck or door:
            # Folded rim, gasket and recessed panel with clipped corners.
            x, y = abs(s-.5), abs(t-.5)
            corner = np.minimum(.5-np.maximum(x, y), (.926-x-y)*.707)
            edge = band(corner-.048, .012, .013)
            groove = band(corner-.036, .0036)
            lip = band(corner-.043, .002)
            inset = saturate((corner-.048)*210)
            if deck:
                # Quarter-turn locks opposite the two physical lifting slots.
                bx, by = .405, .43
                bolt = np.hypot((x-bx)*1.23, (y-by)*1.47)
                ring = band(bolt-.022, .003)
                drive = band(bolt, .012)*band(x-y+(by-bx), .002)
                groove += ring + drive
                lip += band(bolt-.026, .0018)
                edge += band(bolt-.021, .006)
                if name == 'rs_access':
                    # Round service covers echo the silhouette of the original deck.
                    r = np.hypot(x*1.23, y*1.47)
                    groove += band(r-.363, .005) + band(r-.405, .002)
                    lip += band(r-.374, .004)
                    edge += band(r-.383, .019)
                    tone += 11*band(r-.385, .018) - 13*band(r, .356)
                    slots = band(x-.322, .008)*band(y, .041)
                    groove += slots
                else:
                    # Pressed traction strips set inside the corner fasteners.
                    for i in range(3):
                        strip = band(x-.386+i*.022, .004)*band(y, .254-i*.02)
                        height += .56*strip
                        tone -= 22*strip
            if door:
                # The original pressings sit inside a broad, radiused reveal.
                # Leave the field around the high pull and four ribs quiet.
                inset_edge = np.hypot(np.maximum(x-.174,0),np.maximum(y-.212,0))
                groove = .71*band(inset_edge-.133,.004,.005) + .35*groove
                lip += .74*band(inset_edge-.144,.006,.006)
                inset = saturate((.135-inset_edge)*145)
                screws = np.hypot(x-.434,y-.38)
                groove += .85*band(screws-.009,.003,.004)
                for k in (-1,0,1):
                    groove += .84*band(s-.5+k*.034,.009)*band(y-.439,.008)
                tone += 2.7*mottling + 2.1*flake
                if service_wear:
                    inset = rolled_edge((.135-inset_edge)/.029)
                    pressing = 7.2*inset
                    inside = inset*np.exp(-np.maximum(.106-inset_edge, 0)/.019)
                    height -= .66*pressing
                    tone += 13*lip - 34*inside
                    cavity -= .27*inside
                    gloss += .08*inside
                    relief_mm = .75*lip - 3.3*groove - pressing
            # Preserve the service plate hardware. Repeating dark graphics
            # on every aisle tile compete with the actual gaps between them.
            if cabin_finish and name == 'rs_plate':
                groove *= .42
                lip *= .48
            groove = saturate(groove)
            height += .55*lip - 1.37*groove - .41*inset
            tone += 26*lip - 58*groove - 9*(1-inset)
            cavity -= .46*groove
            gloss += .22*groove - .083*edge
        if belt or kick:
            # Rolled seam, countersunk quarter-turn screws and a small
            # inspection marking. The kick plates collect dirt at deck level.
            aspect = 4.85 if belt else 1.03
            x, y = abs(s-.5)*aspect, abs(t-.5)
            dx = aspect*.5-x
            d = np.minimum(dx, .5-y)
            rim = band(d-.059, .007, .009)
            bead = band(d-.074, .006, .008)
            r = np.hypot(dx-.118, y-.383)
            head = band(r, .023, .006)
            slot = band(r-.024, .004, .005)+band(dx-.118, .004)*band(r, .014)
            dirt = saturate(.6+coarse*.17+flake*.09)*np.exp(-d*18)
            if kick:
                dirt += saturate(.5+.24*mottling)*np.exp(-t*6)
                # Upper folded tabs and a soft reveal around the catches.
                d2 = np.hypot(np.maximum(x-.189,0),np.maximum(abs(t-.446)-.207,0))
                rim += .73*band(d2-.154,.005,.005)
                bead += .70*band(d2-.163,.004,.006)
                rim += band(t-.831,.005,.005)*band(x-.244,.108)
                rim += band(x-.137,.005,.004)*band(t-.868,.038)
                rim += band(x-.35,.004,.004)*band(t-.868,.038)
                tone += 3.3*mottling + 2.4*flake
            else:
                # Pressed channels leave room around the two catches.
                line = band(y-.229, .012, .009)*saturate((dx-.35)*22)
                height -= .37*line
                tone -= 13*line
                mark = band(s-.175, .049)*band(t-.512, .042)
                tone += mark*(14+19*(np.cos(490*s)>0))*saturate(.72+.5*flake)
            tone += 17*bead-33*rim-21*dirt-65*slot
            cavity -= .23*rim+.34*slot
            height += .27*bead-.71*rim-.86*slot-.25*head
            if service_wear:
                if kick:
                    recess = rolled_edge((.154-d2)/.029)
                    pressing = 6.4*recess
                    inside = recess*np.exp(-np.maximum(.125-d2, 0)/.021)
                    tone += 15*bead - 34*inside
                    cavity -= .28*inside
                    gloss += .09*inside
                else:
                    pressing = 1.6*line
                height -= .67*pressing
                relief_mm = .55*bead - 2.3*rim - 1.8*slot - .85*head - pressing
            edge = .81*bead+.63*saturate(1-d*28)
            bare += .73*head
        if name == 'rs_escut':
            # Stamped equipment covers with a recessed perimeter, engraved
            # registration lines and a worn lip around the pressed edge.
            x, y = abs(s-.5), abs(t-.5)
            d = np.minimum(.5-np.maximum(x, y), (.932-x-y)*.707)
            channel = band(d-.066, .006)
            ridge = band(d-.082, .003)
            edge = .72*band(d-.048, .022) + .58*ridge
            tone += 17*ridge - 51*channel - 13*saturate((.074-d)*110)
            height += .48*ridge - 1.24*channel
            cavity -= .45*channel
            gloss += .14*channel - .062*edge
            pressing = 3.4*rolled_edge((d-.068)/.022)
            height -= .62*pressing
            relief_mm = .6*ridge - 2.8*channel - pressing
            marks = band(y-.366, .01)*band(x-.27, .072)*((x*78)%1 < .56)
            tone -= 62*marks
        if name == 'rs_crown':
            # Three rows of complementary stampings in one material. Use
            # the same masks for the paint, surface normals and roughness.
            groove, lip, shadow = crown_pressings(dim)
            edge_dist = .5-np.maximum(abs((3*s)%1-.5), abs((3*t)%1-.5))
            reveal = np.exp(-edge_dist*36)
            fold = band(edge_dist-.06,.0025,.003)
            bloom = field(rng, dim, 176)
            fleck = field(rng, dim, 391)
            pits = saturate((fleck+.32*bloom+.12*fine-1.59)*1.7)
            rub = saturate(.76+.21*bloom+.15*flake+.14*fine)
            wear = pits*(.64+.36*shadow)
            height += .55*lip - 1.08*groove - .38*fold - .24*wear + .046*fleck
            relief_mm = .68*lip - 3.6*groove - 1.55*fold - 1.3*shadow
            height -= .48*shadow
            cavity -= .07*shadow
            tone += 8*lip - 9*shadow
            tone += (25*lip - 64*groove - 17*shadow)*rub - 19*fold
            tone += 4*coarse + 4.7*bloom + 3.4*fleck - 46*wear - 38*reveal
            cavity -= .23*groove + .115*shadow + .10*fold + .27*reveal
            gloss += .14*groove - .085*lip + .052*shadow + .092*wear + .03*bloom
        if name == 'rs_arch':
            # The rolled edge is modelled. Avoid a second dark line down
            # the middle of the enamel where the cheek meets the lamp.
            d = np.minimum(s, 1-s)
            edge = saturate((.040-d)*21)
        if cabin_finish:
            # Interrupt the regular brush grain with broad overlapping wipe
            # marks. Most of the variation belongs in the reflected light.
            if metal > .3:
                wipe = field(rng, dim, 13)
                rubbed = saturate(.27*wipe+.18*coarse+.06*grain+.42)
                satin = brushed(rng, dim, 31, dim//2)
                gloss += .065*(.5-rubbed)+.021*satin
                height += .018*satin
                tone += 2.3*satin-1.7*wipe
                if floor:
                    gloss -= .033*rubbed
                    coat = saturate(coat+.079*rubbed)
            if enamel:
                # Fine dimpling under the clear coat and exposed edges
                # where the lacquer is worn through around seams.
                peel = field(rng, dim, dim//3)
                height += .041*peel
                gloss += .016*peel-.021*edge
                coat = saturate(coat+.058*peel-.18*edge)
                tone += 1.5*peel
                # The enamel has a cloudy satin reflection. A wiped area
                # is glossier than the intact paint around it.
                wipe = field(rng,dim,9)
                haze = saturate(.43 + .18*wipe + .14*coarse + .09*flake)
                gloss += .102*(haze-.65)
                coat *= 1-.34*haze
                tone += 3.2*wipe-3.4*haze
                if name == 'rs_rail':
                    # Contact is concentrated where feet rub the roll.
                    # Keep intact paint between clusters of short chips.
                    roll = np.exp(-((abs(t-.5)-.295)/.064)**2)
                    rub = brushed(rng,dim,24,52)
                    edge = roll*saturate(.22+.33*rub+.16*flake+.13*coarse)
                    bare += edge*(.64+.57*peel)
                    gloss -= .10*roll
                    tone += 10*roll
                if kick or door:
                    # Burnish the high pull. The lower inspection covers
                    # collect scuffing close to the foot of the hull.
                    u = s-.5
                    center = .72 if kick else .75
                    r = np.hypot(np.maximum(abs(u)-.137,0)*1.14,t-center)
                    contact = np.exp(-((r-.088)/.049)**2)
                    dust = saturate(.42+.16*coarse+.13*flake+.13*peel)
                    scuff = np.exp(-((t-.154)/.113)**2)*dust if kick else 0
                    tone -= 25*scuff
                    gloss += .15*scuff
                    if door:
                        gloss -= .135*contact*(1-dust)
                        bare += .84*band(r-.088,.009,.015)*saturate(.42+.58*flake+.23*peel)
                    edge *= .65
                # Let the primer show through at chipped edges before
                # the full depth of the coating has been abraded.
                primer = saturate((edge+.66*hair)*(.68+.47*flake+.14*fine)-.26)
                tone -= 34*primer
                height -= .14*primer
                gloss += .12*primer
        if service_wear and name in ('rs_alloy', 'rs_iron', 'rs_rim'):
            # Interrupted passes of a finishing wheel. Retain a broad satin
            # response at a distance and put fine tool marks in the normals.
            lines = brushed(rng, dim, 12, dim//2)
            pass_mask = saturate(.53+.25*field(rng, dim, 11)+.16*coarse)
            grain = lines*(.32+.68*pass_mask)
            height += .042*grain
            tone += 5.4*grain + 3.2*coarse
            gloss += .048*grain + .135*(.39-pass_mask)
            if name == 'rs_rim':
                gloss += .041  # Keep the narrow roll from flashing white.
        if service_wear and name in ('rs_arch', 'rs_frame', 'rs_pearl', 'rs_hull', 'rs_locker', 'rs_case'):
            # Overlapping wiped areas break up the reflection across enamel.
            # Keep the colour field much quieter than the clear coat.
            drag = brushed(rng, dim, 8, 43)
            haze = saturate(.48+.24*coarse+.22*drag+.19*flake)
            gloss += .16*(haze-.65)
            tone += 4.4*drag - 3.8*haze
            height += .023*drag
            coat = saturate(coat+.21*(1-haze))
            if name == 'rs_case':
                contact, rub, shoe, palm, chip = case_wear(s, t, flake, fine, coarse)
                tone += 16*rub - 46*contact - 21*shoe
                height -= .24*contact + .23*chip
                gloss += .17*contact + .075*shoe - .15*palm - .062*rub
                cavity *= 1-.48*contact
                bare += chip
            elif door:
                # The dies already define the lip and recessed hardware.
                cavity *= 1-.28*groove
                tone += 8*lip - 12*groove
                gloss -= .09*lip
            elif name == 'rs_arch':
                bare += edge*saturate(.24+.29*flake+.12*fine)
        bare = saturate(bare+edge*(.48+.46*flake+.21*fine)+.84*hair-.37)
        if floor:
            bare *= .57+.43*edge
        height -= .33*bare
        coat *= 1-bare

    albedo = np.array(color, dtype=np.float32) + tone[..., None]
    if name in ('rs_ledge', 'rs_patina'):
        # Loose dust softens reflections and collects against returns.
        # Only the side table has sat idle. A single disturbed sweep at
        # the exposed seat and a faint clean ring break up its surface.
        haze = .085*coarse+.052*flake+.049*fine
        if name == 'rs_ledge':
            inset = np.minimum(s, 1-s)-.02
            back = .95-(4*t % 1)
            film = .15 + .30*np.exp(-19*inset) + .29*np.exp(-3*back) + haze
            film *= rolled_edge((4*t % 1)/.28)
        else:
            x, y = s-.5, t-.5
            film = .23+.16*rolled_edge((r-.39)/.093)+haze
            sweep = np.hypot(x+.31, y+.57)+.006*coarse
            wipe = band(sweep-.31,.052,.044)*rolled_edge((-x-.01)/.23)
            ring = np.hypot(x+.31, y-.115)
            film *= 1-.85*wipe-.74*band(ring-.034,.003,.003)-.24*band(ring,.031,.006)
        film = saturate(film)
        albedo += film[..., None]*([165, 151, 127]-albedo)
        gloss += (.95-gloss)*film
        metal *= 1-film
        height += .15*film
    if name in ('rs_flag', 'rs_sage', 'rs_ink'):
        albedo, gloss, height, cavity = neglected_floor(name, rng, dim, s, t, coarse, flake,
                                                        albedo, gloss, height, cavity)
        metal = metal*(1-.6*saturate(gloss-rough))
        # The floor was sealed to a polish. The seal carries the traced
        # reflections. Traffic has thinned it in broad, soft patches, and it
        # never drops below half, where the reflection would break up.
        worn = field(rng, dim, 4)
        coat = np.clip((.80 if name == 'rs_sage' else .95) - .10*np.maximum(worn, -.5), .55, 1)
        # The seal also fills the pores. Keep the surface exactly flat: the
        # normal map is compressed, and its smallest step already breaks the
        # reflection of a narrow light into specks. The joints are modelled.
        height *= 0
    elif name in SATIN:
        # Satin paint. The coat carries soft traced reflections, thinner
        # where hands and dust have dulled it.
        coat = np.clip(SATIN[name][0] - .04*np.maximum(coarse, -.6), .5, 1)
        height *= .55
    elif name in ('rs_limewash', 'rs_bluelime', 'rs_skimming', 'rs_celadon', 'rs_plaster'):
        albedo, gloss, height = neglected_plaster(
            rng, dim, coarse, flake, albedo, gloss, height,
            tall=name in ('rs_bluelime', 'rs_skimming', 'rs_celadon'))
    if name in ('rs_jamb', 'rs_sill', 'rs_fold'):
        height *= .22
    if name in ('rs_indigo', 'rs_olive', 'rs_blueblack', 'rs_umber', 'rs_flank'):
        # The moving blue panels retain their darker kick plates. Wear
        # breaks up the finish along the two stepped shoulders.
        x, z = 2.68*s-.04, 2.68*(1-t)-.04
        apron = rolled_edge((1.29-z)/.96)
        cap = rolled_edge((z-1.27)/.95)
        rim = rolled_edge((x-1.62)/.67)
        albedo *= (1-.25*apron+.19*cap+.14*cap*rim)[..., None]
        gloss += .072*apron - .055*cap
        if name == 'rs_indigo':
            fold = band(x-.141,.015)*band(z-1.558,.257)
            fold += band(x-1.063,.011)*band(z-.541,.198)
            fold += band(x-1.965,.284)*band(z-2.24,.009)
            fold += band(x-.587,.316)*band(z-1.04,.008)
            height -= .68*fold
            cavity -= .32*fold
            albedo *= (1-.36*fold)[..., None]
            gloss += .09*fold
    if name in ('rs_verdigris', 'rs_worktop', 'rs_louvre', 'rs_hood'):
        albedo, gloss, height, cavity, bare = chipped_paint(name, rng, s, t, albedo, gloss, height, cavity)
    if name in ('rs_pier', 'rs_pierhigh'):
        albedo, gloss, height, cavity, bare = pier_plates(name, rng, s, t, albedo, gloss, height, cavity)
    substrate = [157, 161, 162] if tread else [201, 199, 188]
    albedo += bare[..., None]*(substrate-albedo)
    if name == 'rs_passdeck':
        albedo += primer[..., None] * ([114, 66, 66] - albedo) * .58
    if name in ('rs_hatch', 'rs_wine'):
        # Recessed stampings, dirt in the rolled reveal, a rubbed bright
        # edge at the centre lock. These masks travel with the moving metal.
        x, z = (s-.5)*5.7, abs(t-.5)*3
        radius = np.hypot(np.maximum(abs(x)-1.045, 0), z)
        shoulder = saturate((radius-.86)/.57)
        recess = saturate((radius-1.22)/.21)
        arc = np.minimum(abs(x+1.166-.205*z*z), abs(x+.31-.386*z*z))
        web = band(z-.25, .013, .046)*saturate((abs(x)-.42)*4)
        well = saturate((.18-arc)/.17)
        lip = band(arc-.084, .01, .016)
        wear = lip*saturate(.43+.31*flake+.28*fine)
        if bridge_skin:
            # The dished leaves have physical returns at the lock rail.
            # Keep the rub at the sliding edges, without a second stamped line.
            web = 0
            # The quarters' tighter grain helps the rubbed enamel read at
            # arm's length. Keep the shutter edges softer than the seal.
            grain = field(rng, dim, 163)
            albedo += (1.65*flake + 2.1*grain + 1.8*fine - 1.2*smear)[..., None]
            gloss += .027*grain + .013*flake
            height += .022*grain
            shoulder = rolled_edge((np.hypot(.55*x, z)-.56)/.99)
            edge = .32*shoulder+.08*recess+.095*well
            name = output
        else:
            edge = .25*shoulder+.12*recess+.13*web+.17*well
        albedo *= 1-edge[..., None]
        albedo += wear[..., None]*([157, 155, 147]-albedo)*.46
        height -= .12*web+.15*wear
        gloss += .064*recess-.13*wear
        cavity *= 1-.42*edge
        bare = np.maximum(bare, .59*wear)
        coat *= 1-.55*wear
        if scorched:
            name = 'rs_burn'
            soot, primer, chips = hatch_scars(dim, fine, flake)
            albedo += soot[..., None] * ([27, 25, 25] - albedo)
            albedo += primer[..., None] * ([86, 55, 36] - albedo)
            albedo += chips[..., None] * ([159, 151, 136] - albedo)
            height += .09 * fine * soot - .38 * primer - .78 * chips
            gloss += .28 * soot + .13 * primer
            cavity *= 1 - .32 * soot
            coat *= (1 - soot) * (1 - primer)
            bare = np.maximum(chips, bare * (1 - soot))
    if name == 'rs_spall':
        # The UV runs from the clamped heel to the free edge. Stamp the
        # enamel before applying the heat stain and the exposed fracture.
        x, y = np.abs(s-.5), np.abs(t-.5)
        border = np.maximum(np.maximum(x-.397, y-.40), (x+y-.72)*.707)
        fold = band(border, .003, .006)
        fastener = np.hypot(x-.431, (y-.344)*1.4)
        recess = band(fastener-.016, .002, .003) + band(fastener, .006, .003)
        height -= 1.6*fold + 2.1*recess
        cavity -= .35*fold + .47*recess
        albedo -= (52*fold+80*recess)[..., None]
        lane = t-.831+.22*np.maximum(x-.32, 0)
        paint = (band(lane, .024)+band(lane+.047, .007))*saturate(1.48+.42*flake-.8*hair)
        albedo += paint[..., None]*([138, 63, 78]-albedo)
        plume = np.hypot((s-.72+.36*(1-t))*1.43, (1-t)*1.08)
        heat = saturate(1.39-2.45*plume+.083*coarse+.032*flake)
        ash = saturate(heat*1.73-.64+.09*flake+.06*fine)
        chip = saturate((t-.968)*54+.44*flake+.18*fine)*saturate(1.25-.62*ash)
        albedo *= 1-heat[..., None]*[.39, .54, .63]
        albedo += ash[..., None]*([37, 32, 31]-albedo)
        albedo += chip[..., None]*(substrate-albedo)
        height += .081*ash*flake-.37*chip
        gloss += .28*ash
        coat *= (1-heat)*(1-chip)
        bare = np.maximum(chip, bare*(1-ash))
    u, v = (np.roll(height, 1, axis=i)-np.roll(height, -1, axis=i) for i in (1, 0))
    norm = np.sqrt(1+u*u+v*v)
    normals = 128+127*np.stack((u/norm, v/norm, 1/norm), -1)
    rm = (gloss*(1-bare)+.27*bare, metal+(.87-metal)*bare, cavity, 1-coat)
    response = 255*np.stack(rm, -1)
    if name in ('rs_strike', 'rs_volley'):
        from battle_wear import hull_marks
        hull_marks(name, albedo, normals, response)
    if relief_mm is not None:
        # Only the broad shapes need parallax. Keep the fine normal and paint
        # maps at full resolution and quarter the height map preparation cost.
        if dim >= 1024:
            relief_mm = relief_mm.reshape(dim//2, 2, dim//2, 2).mean(axis=(1, 3))
        code = np.rint(128 + relief_mm*(128/RELIEF_MM)).clip(0, 160)
        save(name+'_h', np.repeat(code[..., None], 3, axis=-1))
    save(name, albedo)
    save(name+'_n', normals)
    save(name+'_rm', response)
