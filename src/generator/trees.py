"""Japanese maples in autumn. They stand at the borders and hang into the picture.

Trunks and limbs are modelled in 3D. The thin branches with the leaves grow here
too, but as lines in the picture, which campfire.py paints.
"""
import numpy as np

from picture import rgb
from solid import SOLID, noise, smooth

GROUND = -76.0
STEPS = 4                                   # straight parts between two points of a limb


BARK = (34, 25, 22), (138, 108, 84)         # in the cracks, and outside
LEAVES = (((214, 28, 14), 5), ((236, 70, 16), 4), ((248, 132, 26), 3), ((150, 14, 18), 2))     # colour, how often


class Limb:
    """A crooked, tapering piece of a tree along points (x, y, z, radius)."""
    kind = SOLID

    def __init__(self, seed, path, start, roots):
        self.seed, self.roots = seed, roots
        self.path, self.radius = path[:, :3], path[:, 3]
        self.middle = (self.path.min(0) + self.path.max(0)) / 2
        self.reach = (np.linalg.norm(self.path - self.middle, axis=1) + self.radius * 2.4).max() + 2
        steps = np.linalg.norm(np.diff(self.path, axis=0), axis=1)
        self.along = start + np.concatenate([[0], np.cumsum(steps)])

    def _nearest(self, points):
        """Vector from the closest place of the middle line, radius there, and how far along it is."""
        best, offset = np.full(len(points), 1e9), np.zeros_like(points)
        radius, along = np.zeros((2, len(points)))
        for number in range(len(self.path) - 1):
            start, axis = self.path[number], self.path[number + 1] - self.path[number]
            from_start = points - start
            share = np.clip(from_start @ axis / (axis @ axis), 0, 1)
            away = from_start - share[:, None] * axis
            here = self.radius[number] + share * (self.radius[number + 1] - self.radius[number])
            distance = np.linalg.norm(away, axis=1) - here
            closer = distance < best
            best[closer], offset[closer], radius[closer] = distance[closer], away[closer], here[closer]
            along[closer] = (self.along[number] + share * (self.along[number + 1] - self.along[number]))[closer]
        return best, offset, radius, along

    def _bark(self, offset, along):
        ridges = np.abs(noise(offset[:, 0] / 2.6, along / 17, offset[:, 2] / 2.6, self.seed))
        plates = noise(offset[:, 0] / 5, along / 7, offset[:, 2] / 5, self.seed + 1)
        return 1 - 2.4 * ridges + 0.5 * plates

    def distance(self, points, detailed=False):
        """Distance to the surface, negative inside."""
        distance, offset, radius, along = self._nearest(points)
        if self.roots:
            angle = np.arctan2(offset[:, 0], offset[:, 2])
            distance = distance - radius * np.exp(-np.maximum(points[:, 1] - GROUND, 0) / 9) * (
                0.40 + 0.35 * np.cos(angle * 5 + self.seed))
        if detailed:
            distance = distance - np.minimum(0.14 * radius, 1.2) * self._bark(offset, along)
        return np.maximum(distance * 0.8, GROUND - points[:, 1])

    def material(self, points, _normal):
        _, offset, _, along = self._nearest(points)
        bark = smooth(-0.5, 1.1, self._bark(offset, along))[:, None]
        dark, light = BARK
        colour = rgb(*dark) * (1 - bark) + rgb(*light) * bark
        moss = smooth(0.2, 0.7, noise(points[:, 0] / 9, points[:, 1] / 12, points[:, 2] / 9, self.seed + 3))[:, None]
        return colour * (1 - 0.18 * moss) + rgb(74, 92, 40) * 0.18 * moss, 0, 0


def _curve(points):
    """A smooth line through all the points (Catmull-Rom)."""
    padded = np.concatenate([2 * points[:1] - points[1:2], points, 2 * points[-1:] - points[-2:-1]])
    t = np.arange(STEPS)[:, None] / STEPS
    parts = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
             for a, b, c, d in zip(padded, padded[1:], padded[2:], padded[3:])]
    return np.concatenate(parts + [points[-1:]])


def _limb(seed, *points, roots=False):
    """In short pieces, because those that are far away can be skipped."""
    path, pieces, start = _curve(np.array(points, float)), [], 0.0
    for first in range(0, len(path) - 1, STEPS):
        pieces.append(Limb(seed, path[first:first + STEPS + 1], start, roots and first == 0))
        start = pieces[-1].along[-1]
    return tuple(pieces)


LIMBS = (
    # On the left: leans out of the picture, and one limb comes back over the lake, below the moon
    _limb(11, (-146, GROUND - 4, -14, 14), (-144, -48, -14, 11.5), (-153, -14, -12, 10.5), (-150, 16, -10, 9.5),
          (-164, 50, -10, 7.5), (-166, 100, -10, 6), roots=True)
    + _limb(12, (-151, 8, -10, 7.5), (-132, 30, -6, 5.2), (-112, 38, -2, 3.7), (-92, 49, 0, 2.6), (-70, 51, 2, 1.5))
    + _limb(13, (-162, 44, -10, 6), (-142, 70, -8, 4.2), (-122, 82, -6, 3.0), (-108, 100, -6, 2.2), (-92, 116, -6, 1.6))
    # On the right: the owl sits on the lower limb
    + _limb(21, (148, GROUND - 4, -8, 14.5), (145, -46, -8, 12), (155, -12, -6, 11), (150, 18, -4, 9.8),
            (163, 54, -4, 7.5), (164, 100, -4, 6), roots=True)
    + _limb(22, (151, 10, -5, 7.5), (128, 32, 2, 5.4), (108, 43, 5, 4.2), (88, 51, 6, 3.1), (66, 49, 8, 1.6))
    + _limb(23, (161, 48, -5, 6), (143, 76, -4, 4.0), (124, 92, -4, 2.8), (104, 104, -4, 2.0), (80, 118, -4, 1.5)))

# Where thin branches start: x, y, direction (0: to the right, 90: down), length in C64 pixels.
# Most of them come from outside, as if there were more trees. Those in the back first.
BOUGHS = (
    (-6, 62, 10, 44), (-6, 40, 5, 48), (-4, 18, 12, 50), (-6, 0, 25, 52), (18, -20, 40, 48), (40, -20, 55, 34),
    (66, -20, 25, 38), (96, -22, 20, 40), (128, -23, 12, 40), (164, -23, 35, 26), (150, -22, 160, 34),
    (326, 60, 172, 40), (326, 38, 174, 40), (324, 16, 168, 52), (326, -2, 155, 54), (300, -20, 140, 44),
    (276, -20, 128, 34), (252, -20, 155, 44), (224, -22, 165, 44), (196, -23, 150, 28),
    (24, 70, 20, 30), (36, 63, -20, 30), (47, 60, 25, 30), (64, 52, 28, 28), (76, 50, -12, 22), (88, 49, 20, 34),
    (28, 30, 10, 30), (38, 18, 45, 32), (50, 2, 15, 28),
    (300, 70, 160, 30), (288, 66, 215, 26), (276, 60, 150, 26), (231, 50, 120, 9), (237, 51, 100, 9),
    (304, 26, 170, 32), (286, 12, 140, 28), (268, -2, 165, 28))


def bough(random, x, y, direction, length):
    """A thin branch that forks again and again.

    Returns its lines (start, end, width) and its leaves (place, how far below the
    middle of the branch), from the inside to the tips.
    """
    lines, leaves = [], []
    _grow(random, np.array([x, y], float), np.radians(direction), length, 1.25, lines, leaves, 0)
    return lines, leaves


def _grow(random, place, direction, length, width, lines, leaves, level):
    step, travelled, side = 2.6, 0.0, random.choice((-1, 1))
    while travelled < length:
        share = travelled / length
        direction += random.normal(0, 0.13) + 0.035 * np.cos(direction)            # bends down
        end = place + step * np.array([np.cos(direction), np.sin(direction)])
        lines.append((place, end, width * (1 - 0.6 * share)))
        if level < 2 and share > 0.12 and random.random() < 0.80:
            side = -side
            _grow(random, end, direction + side * random.uniform(0.5, 1.0), (length * (1.05 - share)) * random.uniform(0.35, 0.55),
                  width * 0.6, lines, leaves, level + 1)
        if level > 0 or share > 0.35:
            for _ in range(2):
                offset = random.normal(0, 1, 2) * (2.0, 1.5) + (0, 0.7)
                leaves.append((end + offset, offset[1]))
        place, travelled = end, travelled + step
