"""Lay out straight, curved or sloping Republic passage segments on a centreline."""

from math import cos, degrees, pi, radians, sin

PITCH = 4.708
# Half-spans to the tangent joints of the crossing and duel hall.
ACROSS, ALONG = 4.975, 4.99
# Duel spur limits, relative to the damaged hatch axis.
SPUR_START, SPUR_END = -5.65, 10.59-ACROSS
THROAT_HALF = 2.947
TURN_RADIUS = 5.47
# Object3001 and its repeats in the first passage. Four pressings per bay.
LINER_RIB = .420
LINER_PANEL = (PITCH - LINER_RIB) / 4
LINER_FIELDS = ((.037, .404), (.455, .957))
# Four panes per pressure frame. The central rib is wider than a glazing bar.
PORT_DIVIDER = 1.277
CHART_DROPS = (-6.811, -5.704, -3.313, -2.206)


def shutter_slot(x, y, z=0):
    """Protect a transverse shutter on both sides of a room boundary.

    Leave the pockets, motor and sump outside the test. The fixed tracks
    begin at 130 mm from the pivot, with 1 mm tolerance for their bevels.
    """
    return [[x - 2.89, y - .129, z - 1.32], [x + 2.89, y + .129, z + 1.58]]


def tracks(job, x, y, back, front, *, yaw=90, z=0, jammed=False):
    """Line the gap from each side of a surveyed door pivot to its seal.

    Depth is measured along the normal pointing into the positive X or Y
    half-space. A zero depth leaves that return to the adjacent assembly.
    The central channel stays wide enough for the independent shutter skins.
    """
    gap = 0.13
    job.put('Chase', x, y, yaw, z=z)
    for sign, depth in ((-1, back), (1, front)):
        if not depth:
            continue
        if depth <= gap:
            raise ValueError('Hatch ring inside shutter travel')
        angle = yaw if sign == 1 else yaw + 180
        job.put('Reveal', x + gap * cos(radians(angle)), y + gap * sin(radians(angle)),
                angle, (depth - gap) / 0.32, z)
    if jammed:
        job.fixtures.append({'model': 'dor_lhr02', 'template': 'end_door06',
                             'anchor': [x, y, -0.0408 if z else -1.3158]})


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

    def protect_curve(self, name, *, half_width=1.1):
        """Cover a quarter turn with overlapping boxes along the swept route."""
        for i in range(13):
            x, y, z, _ = self.at(i * self.length / 12)
            self.job.clearance[f'{name}_{i}'] = [
                [x - half_width, y - half_width, z - 1.215],
                [x + half_width, y + half_width, z + 1.123],
            ]

    def place(self, asset, distance, reverse=False, scale=1, *, family='Passage'):
        x, y, z, yaw = self.at(distance)
        direction = -1 if reverse else 1
        self.job.put(
            family + asset,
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

    def branch_deck(self, at, half_span, *, left=False):
        """Fit a T between the wall returns, keeping the branch width fixed."""
        if self.radius or self.grade or not 0 < at - half_span < at + half_span < self.length:
            raise ValueError('Branch needs a level straight approach on each side')
        for start, stop in ((0, at - half_span), (at + half_span, self.length)):
            count = max(1, round((stop - start) / PITCH))
            step = (stop - start) / count
            for i in range(count):
                self.place('Deck', start + (i + 0.5) * step, scale=step / PITCH)
        x, y, z, yaw = self.at(at)
        self.job.put('BranchDeck', x, y, yaw + (180 if left else 0), half_span / 4.99, z)
        angle = radians(yaw + (90 if left else -90))
        paths = self.job.config.setdefault('deck_paths', [])
        paths.append([x, y, x + 5.4 * cos(angle), y + 5.4 * sin(angle), z - 1.267])
        paths.append([*self.start[:2], *self.at(self.length)[:2], z - 1.267])

    def frame_pair(self, distance):
        """Seat opposing lamps at the same seam without crossing the overhead."""
        for reverse in (False, True):
            self.place('Frame', distance, reverse)

    def line(self, panels, *, walls=True, frames=True, ceiling='Keel'):
        for name in ('Deck', ceiling):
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
