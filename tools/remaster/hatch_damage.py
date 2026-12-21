"""Failed Republic hatch. Measurements in metres on the closed, mirrored XZ plane."""
from dataclasses import dataclass
from math import cos, sin, tau
from random import Random


@dataclass(frozen=True)
class Rupture:
    x: float
    z: float
    # Outline relative to the impact centre, followed by satellite pits.
    tear: tuple
    pits: tuple
    # Cut ends of the horizontal webs (left, right, height, thickness).
    webs: tuple

    def openings(self):
        # Stable, shared contours for the Blender cuts and their material masks.
        rng = Random(int(self.z * 1000))
        path = []
        for (u, v), (a, b) in zip(self.tear, self.tear[1:] + self.tear[:1], strict=True):
            path.append((self.x + u, self.z + v))
            path.append((self.x + (u + a) / 2 + rng.uniform(-.007, .007),
                         self.z + (v + b) / 2 + rng.uniform(-.007, .007)))
        yield path
        for u, v, radius in self.pits:
            points = []
            for i in range(16):
                t = tau * i / 16
                r = radius * rng.uniform(.81, 1.12)
                points.append((self.x + u + r * cos(t), self.z + v + r * sin(t)))
            yield points


LOWER = Rupture(
    -.76, .91,
    ((-.397, .195), (-.344, .167), (-.322, .182), (-.313, .143),
     (-.253, .129), (-.264, .092), (-.214, .079), (-.201, .017),
     (-.067, .019), (-.078, -.003), (.022, .021), (.116, .012),
     (.185, .055), (.267, .051), (.245, .026), (.383, .023),
     (.312, -.013), (.346, -.038), (.277, -.047), (.288, -.088),
     (.166, -.069), (.19, -.102), (.033, -.082), (.073, -.134),
     (.008, -.126), (.004, -.173), (-.069, -.153), (-.096, -.166),
     (-.106, -.117), (-.214, -.104), (-.185, -.081), (-.28, -.061),
     (-.251, -.026), (-.326, -.018), (-.271, .009), (-.357, .066),
     (-.323, .073), (-.38, .116), (-.353, .12)),
    ((-.104, .111, .048), (-.163, -.18, .045), (-.105, -.265, .036),
     (-.238, -.153, .016)),
    ((-.38, -.242, .1, .011), (-.34, -.224, .054, .015),
     (-.322, -.136, .008, .019), (-.042, .37, .004, .009),
     (-.279, .325, -.049, .017), (-.22, -.07, -.091, .009),
     (-.039, .17, -.084, .014), (-.127, .051, -.129, .016)),
)

UPPER = Rupture(
    1.524, 2.05,
    ((-.238, .081), (-.175, .085), (-.122, .062), (-.023, .074),
     (-.061, .047), (.037, .048), (.06, .021), (.146, .039),
     (.11, .002), (.155, -.016), (.089, -.025), (.085, -.077),
     (.056, -.053), (.031, -.102), (-.015, -.084), (-.047, -.112),
     (-.041, -.041), (-.1, -.038), (-.063, -.008), (-.167, -.002),
     (-.132, .031), (-.219, .04), (-.194, .056)),
    ((.012, -.148, .024), (.083, -.123, .014)),
    ((-.244, -.083, .052, .016), (-.117, .088, .018, .009),
     (-.09, -.01, -.022, .013), (.018, .135, -.019, .015),
     (-.054, .09, -.059, .012)),
)
