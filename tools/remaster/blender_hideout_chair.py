"""South Apartments seating. Local -X looks out of the chair."""

from math import cos, dist, exp, pi, sin

from blender_bunk import mesh_object


def loft(parent, name, rings, binding, axis, *, roll=False):
    """Close a stack of cross sections. The narrow binding is part of the skin."""
    n = len(rings[0])
    vertices = [p for row in rings for p in row]
    faces, uv = [], []
    arc = [0.]
    for a, b in zip(rings[0], rings[0][1:]):
        arc.append(arc[-1] + dist(a, b))
    for j, row in enumerate(rings):
        for i, p in enumerate(row):
            uv.append((arc[i], p[axis]))
            if j:
                a = (j-1)*n+i
                b = (j-1)*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
    skin = len(faces)
    for direction, start in [(-1, 0), (1, len(vertices)-n)]:
        rim = list(range(start, start+n))[::direction]
        if roll:
            # Support the side panel with its own geometry and lighting
            # samples. A single fan from the shoulder smears contact into
            # the exposed inner arm above the seat.
            outline = [vertices[k] for k in rim]
            for scale in (.97, .88, .74, .57, .38, .18):
                inner = list(range(len(vertices), len(vertices)+n))
                for i, (x, y, z) in enumerate(outline):
                    # Ease outward from the tapered edge, staying inside
                    # the widest point of the foot even at the centre.
                    swell = (.658-abs(y) if direction*y > 0 else .0015)*(1-scale**2)
                    vertices.append((x*scale, y+direction*swell, .41+(z-.41)*scale))
                    uv.append((0, 0))
                    faces.append((rim[i-1], rim[i], inner[i], inner[i-1]))
                rim = inner
        faces.append(tuple(rim))
    obj = mesh_object(name, vertices, faces, uv, ['rs_oxblood', 'rs_binding'], parent)
    mesh = obj.data
    layer = mesh.uv_layers.active.data
    for f in mesh.polygons:
        if f.index >= skin:
            for k in f.loop_indices:
                p = vertices[mesh.loops[k].vertex_index]
                layer[k].uv = p[0], p[3-axis]
            continue
        j, i = divmod(f.index, n)
        if binding(j, i):
            f.material_index = 1
        if i == n-1:
            # Place the UV cut underneath, or down the rear corner of the base.
            for k in f.loop_indices:
                if mesh.loops[k].vertex_index % n == 0:
                    layer[k].uv.x = arc[-1]+dist(rings[0][-1], rings[0][0])


def foot(parent):
    # The two fine lines at the bottom of lts_rwall01 fall about 86 mm apart.
    rows = [(0, -.020), (.006, -.006), (.010, -.002), (.016, 0),
            (.021, -.002), (.081, -.003), (.087, -.001), (.096, -.002),
            (.100, -.006), (.102, -.016)]
    rings = []
    for z, d in rows:
        ring = []
        for i, (sx, sy) in enumerate([(1,1), (-1,1), (-1,-1), (1,-1)]):
            for k in range(9):
                angle = (i+k/8)*pi/2
                ring.append((sx*.515+(.059+d)*cos(angle), sy*.600+(.059+d)*sin(angle), z))
            x, y, _ = ring[-1]
            for k in range(1, 12):
                ring.append((x-sx*1.030*k/12 if i%2 == 0 else x,
                             y-sy*1.200*k/12 if i%2 else y, z))
        rings.append(ring)
    loft(parent, 'Bound foot', rings, lambda j, i: j in (2, 6), 2)


def section(arm, height, inset):
    """Clockwise XZ pattern, turned under at both ends of the padded roll."""
    path = []
    d = inset
    x = -.569 + d
    p = (x+.024, .100)

    def curve(count, a, b, end):
        nonlocal p
        for i in range(count):
            t = i/count
            u = 1-t
            path.append(tuple(u**3*p[k]+3*u*u*t*a[k]+3*u*t*t*b[k]+t**3*end[k]
                              for k in (0,1)))
        p = end

    curve(4, (x+.008,.100), (x,.106), (x,.125))
    if arm:
        curve(6, (x-.003,.193), (x,.295), (x+.008,.362))
        curve(18, (x+.034,.572-d), (-.365,.791-d), (-.155,.791-d))
        curve(10, (.012,.791-d), (.26,.795-d), (.43-d,.775-d))
    else:
        # The front and the seat are upholstered in one sweep. Keep the
        # same back rake and tuck depth even on the higher seat by the door.
        h = height-d
        curve(6, (x-.003,.208), (x,h-.115), (x+.018,h-.061))
        curve(7, (x+.028,h-.022), (x+.048,h), (-.45+d,h))
        curve(19, (-.31,h+.017), (-.096,h-.007), (.089+d,h-.010))
        curve(5, (.127+d,h-.011), (.132+d,h-.003), (.135+d,h+.039))
        curve(13, (.144+d,h+.106), (.209+d,.708-d), (.271+d,.759-d))
        curve(7, (.305+d,.786-d), (.368,.782-d), (.43-d,.775-d))
    rear = .568-d
    curve(8, (.533-d,.763-d), (rear-.008,.766-d), (rear-.005,.659-d))
    curve(9, (rear,.51), (rear,.283), (rear,.125))
    curve(4, (rear,.106), (rear-.006,.100), (rear-.024,.100))
    path.append(p)
    return path


def padding(parent, side, height):
    arm = side != 0
    width = .126 if arm else .398
    radius = .052 if arm else .031
    # Cross the shoulder through a quarter circle, carrying the outer
    # binding over the high point and down the rake on the back.
    hem = [(1-cos(i*pi/16), 1-sin(i*pi/16)) for i in range(8)]
    rows = [(-width+radius*a, b) for a,b in hem]
    samples = 8 if arm else 32
    rows += [((2*i/samples-1)*(width-radius), 0) for i in range(samples+1)]
    rows += [(width-radius*a, b) for a,b in reversed(hem)]
    rings = []
    for offset, inset in rows:
        y = .525*side+offset
        t = offset/width
        ring = []
        for x, z in section(arm, height, radius*inset):
            # Pull the inner rolls tight at the apron. Let the seam
            # open up again above the seating surface.
            if x < -.38 and (not arm or side*t < 0):
                apron = max(0, min(1, (height+.04-z)/.16))
                x -= (radius-.009)*inset*apron
            # The original narrows a little towards the top. Leave a
            # small seam between the seat and each of the two arm rolls.
            if arm:
                taper = max(0, min(1, (z-.10)/.28))
                v = y + side*(.005-.010*taper)*(1+side*t)/2
                # Tuck the cover just inside the stitched shoulder line.
                v -= side*.003*exp(-((side*t-.972)/.016)**2)
                z += .007*(1-t*t)**2*max(0, (z-.36)/.44)
            else:
                v = y
                # Slight set in the seat and small diagonal pulls where
                # the cover is tucked along the inner corners.
                roll = exp(-((z-height)/.078)**2)
                gather = sin(62*x+5*t+2*sin(16*x-t))*t**6
                z += roll*(.006*(1-t*t) - .013*exp(-33*(x+.082)**2-5*t*t)
                           + .004*gather)
                x -= exp(-((x-.19)/.125)**2-((z-.615)/.128)**2)*(
                    .024*(1-t*t)+.005*sin(56*z+7*t)*t**6)
            ring.append((x,v,z))
        rings.append(ring)
    stripe = 1 if side < 0 else len(rows)-3
    # Run the binding from the rising arm into the rear turn, tapering
    # both ends into the cover over two rows of the pattern.
    front, rear = 10, 43
    if arm:
        for i, mix in [(front,.42), (front+1,.14), (rear-1,.14), (rear,.42)]:
            a, b = rings[stripe][i], rings[stripe+1][i]
            for j, weight in [(stripe, mix), (stripe+1, 1-mix)]:
                rings[j][i] = tuple(u+(v-u)*weight for u,v in zip(a,b))
    loft(parent, 'Rolled arm' if arm else 'Seat and back', rings,
         lambda j, i: arm and j == stripe and front <= i < rear, 1, roll=arm)


def chair(parent, height=.399):
    foot(parent)
    for side in (-1,0,1):
        padding(parent, side, height)
