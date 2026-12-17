"""Original cabin finishes. All masks are generated in surface coordinates.

The deck and access doors use a full UV square per part. Stock sheet materials
repeat in metres. A chip exposes the substrate in every map at the same spot.
"""
import zlib

import numpy as np
from PIL import Image, ImageDraw


def saturate(x):
    return np.clip(x, 0, 1)


def band(distance, width, feather=.0018):
    return saturate(.5 + (width - abs(distance))/feather)


def field(rng, dim, count):
    """Periodic low-frequency variation, resampled across the tile boundaries."""
    tile = rng.standard_normal((count, count), dtype=np.float32)
    img = Image.fromarray(np.tile(tile, (3, 3))).resize((dim*3, dim*3), Image.Resampling.BICUBIC)
    return np.asarray(img)[dim:2*dim, dim:2*dim]


def scratches(rng, dim, count):
    # Sparse clusters of hairline tool marks and shorter parallel rubs.
    image = Image.new('L', (dim, dim))
    draw = ImageDraw.Draw(image)
    for _ in range(count):
        x, y = rng.uniform(0, dim, 2)
        a = rng.uniform(0, np.pi)
        dx, dy = np.cos(a), np.sin(a)
        for _ in range(rng.integers(1, 6)):
            length = dim*rng.uniform(.005, .072)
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


def deck_surface(name, rng, s, t, fine, flake, coarse, rough):
    """Match the bevel, lift sockets and diagonal locks on the Blender plates."""
    dim = len(s)
    x, y = (s-.5)*1.231, (t-.5)*1.470
    a, b = .5701-abs(x), .6828-abs(y)
    edge = np.minimum(np.minimum(a, b), (a+b-.099)*.7071)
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
        grit = np.exp(-(r/.057)**2)
        stain += .85*grit
        wear += band(r-.044,.006,.012)*saturate(.21+.44*flake+.18*fine)
        gloss -= .099*np.exp(-(r/.083)**2)
    if name == 'rs_step':
        for j in range(3):
            d = abs(x)-(.386-j*.022)*1.231
            stain += .75*band(d,.01,.011)*band(y,(.254-j*.02)*1.47,.01)
    bare = saturate(wear*(.78+.34*fine)+.32*hair)
    height += .18*rim - .23*bare
    tone += 8*rim-20*stain
    cavity -= .30*stain
    coat = saturate(.16 + .07*ox - .09*buff - .14*stain)*(1-bare)
    return tone, height, gloss, cavity, coat, bare


def woven(name, rng, s, t, fine, flake, coarse, rough):
    """Dyed yarn in the bedding, coarser basket weave on the kit bag."""
    dim = len(s)
    web = name in ('rs_canvas', 'rs_web')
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
    if name == 'rs_issue':
        # UVs span the made blanket. Two rows of contrasting topstitch
        # follow the folded binding around its perimeter.
        u, v = (s-.5)*1.415, (t-.5)*1.88
        a, b = .7075-abs(u), .94-abs(v)
        d = np.minimum(a,b)
        run = np.where(a<b,v,u)
        piping = band(d-.043,.003,.005)
        thread = (band(d-.033,.0013,.0017)+band(d-.053,.0013,.0017))
        thread *= saturate(1.16+np.cos(2*np.pi*run/.010))
        ridge += .45*thread-.57*piping
        tone += 46*thread-19*piping-11*saturate((.042-d)*480)
        cavity -= .22*piping
    return tone, ridge, gloss, cavity



def finish(name, color, rough, metal, save, cabin_finish=False):
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    tread = name in ('rs_tread', 'rs_tread2', 'rs_tread3', 'rs_step', 'rs_aisle', 'rs_crossing')
    deck = name in ('rs_plate', 'rs_access')
    door = name == 'rs_locker'
    kick = name == 'rs_kick'
    belt = name == 'rs_belt'
    floor = deck or name in ('rs_deck', 'rs_walk', 'rs_border')
    dim = 1024 if tread or deck or name in ('rs_hull', 'rs_iron', 'rs_ruby', 'rs_alloy', 'rs_locker',
                                    'rs_duvet', 'rs_linen', 'rs_claret', 'rs_escut') else 512
    if cabin_finish and name in ('rs_rim', 'rs_frame', 'rs_iron', 'rs_arch', 'rs_ruby', 'rs_pearl'):
        dim = 1024
    if name in ('rs_kick', 'rs_band', 'rs_canvas', 'rs_web', 'rs_rail', 'rs_pillow'):
        dim = 1024
    if name in ('rs_walk', 'rs_border', 'rs_spall', 'rs_hatch', 'rs_wine', 'rs_matting'):
        dim = 1024
    if name in ('rs_issue', 'rs_pad'):
        dim = 1536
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

    if tread:
        tone, height, gloss, cavity, coat, bare = deck_surface(
            name, rng, s, t, fine, flake, coarse, rough)
    elif name == 'rs_matting':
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
    elif name in ('rs_linen', 'rs_duvet', 'rs_band', 'rs_canvas', 'rs_web', 'rs_issue', 'rs_pillow'):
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
                          'rs_spall', 'rs_hatch', 'rs_wine')
        hair = scratches(rng, dim, 360 if floor else 86)
        grain = brushed(rng, dim, 9, dim//2)*metal
        polish = brushed(rng, dim, 17, 91)
        # Metal grain runs in short overlapping strokes. Grease disrupts
        # the reflection before it visibly discolors the surface.
        smear = saturate(.43+.25*coarse+.24*field(rng, dim, 21)+.11*flake)
        height += .042*grain - .43*hair + .013*polish
        tone += 7*grain + 24*hair + 2.1*polish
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
                # Fine seam and a worn patch around the recessed handle.
                touch = np.exp(-((t-.195)/.127)**2-(x/.227)**2)
                gloss -= .116*touch
                edge += .47*touch
                for i in range(3):
                    groove += band(y-.264+i*.038, .008)*band(x-.348, .033)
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
                # Fingers burnish the enamel just below the latch. Dust
                # gathers beneath the recess and breaks up around the grip.
                touch = np.exp(-((t-.676)/.079)**2-(x/.17)**2)
                gloss -= .13*touch*saturate(.79+.19*mottling)
                dirt += .59*band(t-.699,.011,.015)*band(x,.174,.043)
                bare += .6*band(t-.701,.006,.006)*band(x,.14,.02)*saturate(.45+flake)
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
            marks = band(y-.366, .01)*band(x-.27, .072)*((x*78)%1 < .56)
            tone -= 62*marks
        if name == 'rs_arch':
            # Narrow red spars roll into a bare edge at the frame joints.
            d = np.minimum(s, 1-s)
            edge = saturate((.098-d)*11)
            seam = band(d-.142, .012)
            tone -= 25*seam
            height -= .44*seam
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
                    # Accumulation under the inset grip and near the lower
                    # seal. The wider patch is dulled by the crew's boots.
                    u = s-.5
                    center = .695 if kick else .21
                    r = np.hypot(np.maximum(abs(u)-.137,0)*1.14,t-center)
                    contact = np.exp(-((r-.088)/.049)**2)
                    dust = saturate(.42+.16*coarse+.13*flake+.13*peel)
                    scuff = np.exp(-((t-.154)/.113)**2)*dust if kick else 0
                    tone -= 22*contact*dust+25*scuff
                    gloss += .15*scuff-.135*contact*(1-dust)
                    bare += .84*band(r-.088,.009,.015)*saturate(.42+.58*flake+.23*peel)
                    edge *= .65
                # Let the primer show through at chipped edges before
                # the full depth of the coating has been abraded.
                primer = saturate((edge+.66*hair)*(.68+.47*flake+.14*fine)-.26)
                tone -= 34*primer
                height -= .14*primer
                gloss += .12*primer
        bare = saturate(bare+edge*(.48+.46*flake+.21*fine)+.84*hair-.37)
        if floor:
            bare *= .57+.43*edge
        height -= .33*bare
        coat *= 1-bare

    albedo = np.array(color, dtype=np.float32) + tone[..., None]
    substrate = [157, 161, 162] if tread else [201, 199, 188]
    albedo += bare[..., None]*(substrate-albedo)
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
        edge = .25*shoulder+.12*recess+.13*web+.17*well
        albedo *= 1-edge[..., None]
        albedo += wear[..., None]*([157, 155, 147]-albedo)*.46
        height -= .12*web+.15*wear
        gloss += .064*recess-.13*wear
        cavity *= 1-.42*edge
        bare = np.maximum(bare, .59*wear)
        coat *= 1-.55*wear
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
    save(name, albedo)
    u, v = (np.roll(height, 1, axis=i)-np.roll(height, -1, axis=i) for i in (1, 0))
    norm = np.sqrt(1+u*u+v*v)
    save(name+'_n', 128+127*np.stack((u/norm, v/norm, 1/norm), -1))
    rm = (gloss*(1-bare)+.27*bare, metal+(.87-metal)*bare, cavity, 1-coat)
    save(name+'_rm', 255*np.stack(rm, -1))
