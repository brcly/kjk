"""Planar lightmap for the Endar Spire deck and its raised side walks."""
import numpy as np
from PIL import Image


# 64 samples per metre, with padding beyond the limits of the walkways.
SIZE = (768, 1024)
LOW = (-6., -7.375)
RATE = 64
MAP = 'rs_floorlit'


def receivers(part):
    """Route only the flat top faces to the planar map. Preserve all bevels."""
    name, p, n, _, faces = part
    if name in ('rs_aisle', 'rs_crossing', 'rs_step', 'rs_tread', 'rs_tread2', 'rs_tread3'):
        plane = abs(p[:, 2]+1.317) < .0003
    elif name == 'rs_deck':
        plane = abs(p[:, 2]+1.275) < .0003
    elif name in ('rs_alloy', 'rs_rim'):
        # Grille blades, stringers and walk strips. Avoid other props
        # made from the same stock, in particular the end stops.
        plane = ((abs(p[:, 0]+.25) > 4.12) & (abs(p[:, 2]+1.1055) < .0008))
        plane |= (abs(p[:, 0]+.25) > 3.08) & (abs(p[:, 2]+1.275) < .0003)
        plane |= abs(p[:, 2]+1.317) < .0003
    else:
        return None
    return (plane & (n[:, 2] > .98))[faces].all(axis=1)


def subset(part, select):
    name, p, n, uv, faces = part
    keep, index = np.unique(faces[select].ravel(), return_inverse=True)
    return (name, p[keep], n[keep], uv[keep], index.reshape(-1, 3)), keep


def coordinates(p):
    uv = (p[:, :2]-LOW)*RATE/SIZE
    if np.any((uv <= 0) | (uv >= 1)):
        raise ValueError('Deck outside floor lightmap')
    return uv


def samples():
    """Extra Embree ray origins only. No triangles reach the renderer."""
    w, h = SIZE
    y, x = np.indices((h,w),dtype=np.float32)
    x = LOW[0]+(x+.5)/RATE
    y = LOW[1]+(y+.5)/RATE
    center = (x > -3.335) & (x < 2.866) & (y > -5.304) & (y < 6.541)
    raised = (x < -4.439) | ((x > 3.879) & ((y < -4.50) | (y > 1.456)))
    z = np.where(center, -1.317, np.where(raised, -1.105, -1.275))
    p = np.column_stack((x.ravel(), y.ravel(), z.ravel()))
    n = np.broadcast_to([0., 0., 1.], p.shape)
    return 'rs_iron', p, n, None, np.empty((0,3),dtype=np.int64)


def cast_furniture(furniture):
    """Include stationary meshes at their module transforms, never moving pieces."""
    # Positions relative to m01aa_01a and bearings from end_m01aa.
    chairs = [(-3.85388,6.85066,-1.275,2.55253), (3.25545,6.93417,-1.275,.98172),
              (-.25793,7.30324,-1.275,1.37445)]
    for prop in furniture:
        if prop['template'] == 'footlker001':
            placed = [(-4.90986,-.36421,-1.105,3.14145)]
            surfaces = prop['rig']['parts']['box18']['surfaces']
        elif prop['template'] == 'plc_chair2':
            placed, surfaces = chairs, prop['surfaces']
        else:
            continue
        for anchor, (x,y,z,angle) in zip(prop['anchors'],placed,strict=True):
            if np.linalg.norm(np.array(anchor)-[x,y,z]) > .012:
                raise ValueError('Check furniture placement against the floor bake')
            c,s = np.cos(angle),np.sin(angle)
            rotate = np.array([[c,s,0],[-s,c,0],[0,0,1]])
            for mesh in surfaces:
                if 'glow' in mesh:
                    continue
                yield (mesh['texture'], np.asarray(mesh['positions'])@rotate + [x,y,z],
                       np.asarray(mesh['normals'])@rotate, None,
                       np.asarray(mesh['indices']).reshape(-1,3))


def smooth(values, levels, passes):
    """Filter irradiance within a landing, never across a height change."""
    for _ in range(passes):
        for axis in (0,1):
            a, b = np.moveaxis(values,axis,0), np.moveaxis(levels,axis,0)
            delta = .25*(a[1:]-a[:-1])*(b[1:]==b[:-1])[...,None]
            a[:-1] += delta
            a[1:] -= delta
    return values


def write(folder, sample, rays, light):
    """Reconstruct the room's cool and warm illumination in linear space."""
    _, p, n, _, _ = sample
    shape = SIZE[::-1]
    z = p[:,2].reshape(shape)
    ao, cool, warm, sky, lamp, contact = rays.T
    ramp = light(p,n,ao)
    fill = (.46*ramp[:,0].clip(0,1.84))**2 * (.54+.46*ao)
    tint = ramp[:,1].clip(0,1)
    # Suppress single-sample highlights from small emitter patches. Light
    # reflected by nearby surfaces is softer than direct illumination.
    direct = np.column_stack((3.65*cool, 4.65*warm)).reshape(*shape,2)
    bounce = np.column_stack((sky,lamp)).reshape(*shape,2)
    direct = smooth(direct,z,2)
    bounce = smooth(bounce,z,5)
    ambient = np.column_stack((fill*tint,fill*(1-tint))).reshape(*shape,2)
    shelter = (1-.94*contact.reshape(*shape,1))**2
    # Shelter the low-frequency fill more broadly than the light that
    # has already reached the deck by two diffuse reflections.
    openness = ao.reshape(*shape,1)
    energy = direct + (ambient*(.41+.5*openness) + 3.65*bounce)*shelter
    radiance = energy.sum(axis=2,keepdims=True)
    total = (radiance/(.45+.85*radiance))**(1/2.2)
    rgb = energy @ np.array([[164,209,255],[255,172,96]])
    rgb *= total.clip(.005,.995) / np.maximum(radiance,1.e-7)
    # TGA rows are top-down. KJK's second UV set starts at bottom left.
    Image.fromarray(np.rint(rgb[::-1]).clip(0,255).astype('uint8')).save(folder/(MAP+'.tga'))
