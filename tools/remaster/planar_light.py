"""Bake a shared floor lightmap for adjoining finishes at one elevation."""

import numpy as np
from PIL import Image

import deck_light


class Floor:
    """Frame in room metres, with soft reflected-light fields in its local XY."""

    def __init__(self, frame, slots, fields):
        x, y, z, yaw, width, height, rate = frame
        self.origin = np.array([x, y, z])
        self.size = np.array([width, height])
        self.shape = (round(height*rate), round(width*rate))
        if (not np.isfinite(frame).all() or min(width,height,rate) <= 0
                or min(self.shape) < 4 or max(self.shape) > 2048):
            raise ValueError('Check floor dimensions and sample density')
        c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        self.axes = np.array([[c,s], [-s,c]])
        self.slots = slots
        self.fields = np.asarray(fields, dtype=float)
        if (not slots or self.fields.ndim != 2 or self.fields.shape[1] != 7
                or not np.isfinite(self.fields).all() or np.any(self.fields[:,2:4] <= 0)
                or np.any(self.fields[:,4:] < 0) or np.any(self.fields[:,4:] > 255)):
            raise ValueError('Check floor materials, field centres, radii and light colours')

    def coordinates(self, p):
        uv = (p-self.origin)[:,:2] @ self.axes.T / self.size + .5
        if np.any((uv <= 0) | (uv >= 1)) or np.any(abs(p[:,2]-self.origin[2]) > .005):
            raise ValueError('Floor surfaces must lie inside the lightmap and within 5 mm of its plane')
        return uv

    def samples(self):
        y, x = np.indices(self.shape, dtype=np.float32)
        xy = (np.stack((x,y), axis=-1)+.5)/self.shape[::-1]-.5
        self.local = xy*self.size
        p = np.zeros((x.size,3))
        p[:,:2] = self.local.reshape(-1,2) @ self.axes
        p += self.origin
        n = np.broadcast_to([0.,0.,1.], p.shape)
        return self.slots[0], p, n, None, np.empty((0,3), dtype=np.int64)

    def write(self, folder, rays, profile):
        ao, cool, warm, sky, lamp, contact = rays.reshape(*self.shape,6).transpose(2,0,1)
        # Paint only broad indirect colour. The same traced hits provide
        # contact and occlusion through every material and every join.
        fill = np.zeros((*self.shape,3))
        for x, y, rx, ry, r, g, b in self.fields:
            d = np.linalg.norm((self.local-[x,y])/[rx,ry], axis=-1)
            w = np.maximum(0,1-d)
            fill += (w*w*(3-2*w))[...,None]*np.square([r,g,b])
        shelter = ((1-.87*contact)**2 * (.35+.65*ao))[...,None]
        energy = np.stack((3.65*cool+2.5*sky, 4.65*warm+2.5*lamp), axis=-1)
        direct = deck_light.smooth(energy, np.zeros(self.shape), 2)
        power = direct.sum(axis=2, keepdims=True)
        exponent, blue, amber = profile
        rgb = direct @ np.array([blue, amber])
        rgb *= (power/(.45+.85*power))**(exponent/2.2)/np.maximum(power,1.e-7)
        lit = np.sqrt(fill*shelter+rgb*rgb)
        Image.fromarray(np.rint(lit[::-1]).clip(0,255).astype('uint8')).save(
            folder/(deck_light.MAP+'.tga'))
