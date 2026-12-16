"""Lay out straight, curved or sloping Republic passage segments on a centreline."""

from math import cos, degrees, pi, radians, sin

PITCH = 4.708


class Run:
    """The start and yaw refer to the centre of the deck at the joint."""

    def __init__(self, job, x, y, yaw, length, *, rise=0, z=0, radius=0):
        if length <= 0 or (radius and abs(radius) < 5.2):
            raise ValueError('Check length and inside radius of run')
        self.job = job
        self.start = x, y, z
        self.yaw = yaw
        self.length = length
        self.grade = rise / length
        self.radius = radius

    def at(self, distance):
        x, y, z = self.start
        theta = radians(self.yaw)
        if self.radius:
            turn = distance / self.radius
            x += self.radius * (sin(theta + turn) - sin(theta))
            y += self.radius * (cos(theta) - cos(theta + turn))
            theta += turn
        else:
            x += distance * cos(theta)
            y += distance * sin(theta)
        return x, y, z + distance * self.grade, degrees(theta)

    def protect_curve(self, name):
        """Cover a quarter turn with overlapping boxes along the swept route."""
        for i in range(13):
            x, y, z, _ = self.at(i * self.length / 12)
            self.job.clearance[f'{name}_{i}'] = [
                [x - 1.1, y - 1.1, z - 1.215],
                [x + 1.1, y + 1.1, z + 1.123],
            ]

    def place(self, asset, distance, reverse=False, scale=1):
        x, y, z, yaw = self.at(distance)
        direction = -1 if reverse else 1
        self.job.put(
            'Passage' + asset,
            x,
            y,
            yaw + (180 if reverse else 0),
            scale,
            z,
            radius=self.radius * direction,
            grade=self.grade * direction,
        )

    def row(self, asset, count, reverse=False):
        step = self.length / count
        for i in range(count):
            self.place(
                asset, (i + 0.5) * step, reverse, step / (PITCH / 2 if asset == 'Half' else PITCH)
            )

    def line(self, panels, *, walls=True, frames=True):
        for name in ('Deck', 'Keel'):
            self.row(name, panels)
        if walls:
            for reverse in (False, True):
                self.row('Wall', panels, reverse)
                if frames:
                    for i in range(panels):
                        self.place('Frame', (i + 0.5) * self.length / panels, reverse)

    @classmethod
    def quarter(cls, job, x, y, heading, radius, z=0):
        return cls(job, x, y, heading, pi * abs(radius) / 2, radius=radius, z=z)
