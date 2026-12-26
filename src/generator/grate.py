"""The fire of the scene Inside: four logs in an iron grate."""
import numpy as np

from solid import SOLID, World, noise, smooth
from wood import Piece, coal, mix, rgb

GROUND = -103.0                             # what the pile lies on, in its own units
COAL_COUNT = 46


class Iron:
    """A forged bar with a square section, or a ball if start and end are the same."""
    kind = SOLID

    def __init__(self, start, end, width, height=None, seed=0):
        self.start, end = np.array(start, float), np.array(end, float)
        self.middle, self.length = (self.start + end) / 2, np.linalg.norm(end - self.start)
        self.width, self.height, self.seed = width, height or width, seed
        self.reach = self.length / 2 + 1.5 * max(self.width, self.height) + 1
        if self.length:
            self.axis = (end - self.start) / self.length
            towards_us = np.array((0.0, 0.0, 1.0)) if abs(self.axis[2]) < 0.7 else (
                np.array((0.0, 1.0, 0.0)))
            self.side = np.cross(self.axis, towards_us)
            self.side /= np.linalg.norm(self.side)
            self.up = np.cross(self.side, self.axis)

    def distance(self, points, detailed=False):
        """Distance to the surface, negative inside."""
        dents = 0.0
        if detailed:
            dents = 0.35 * noise(points[..., 0] / 4, points[..., 1] / 4, points[..., 2] / 4,
                                 self.seed + 60)
        relative = points - self.middle
        if not self.length:
            return np.linalg.norm(relative, axis=-1) - self.width - dents
        rounding = 0.8
        q = np.abs(np.stack([relative @ self.axis, relative @ self.side, relative @ self.up], -1))
        q = q - np.array([self.length / 2, self.width, self.height]) + rounding
        return (np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0)
                - rounding - dents)

    def material(self, points, normal):
        """Nearly black, with some rust. Worn upper edges shine in the light of the fire."""
        x, y, z = points.T
        rust = noise(x / 6, y / 6, z / 6, 70)
        colour = mix(rgb(40, 36, 36), rgb(74, 48, 36), smooth(-0.1, 0.7, rust))
        return mix(colour, rgb(196, 160, 128), 0.75 * smooth(0.35, 0.85, normal[:, 1])), 0, 0


# The grate has seen many fires: its front rail sags, and no bar is quite straight
RAIL = ((-107, -103, 60), (-62, -106.5, 64), (-8, -109, 63), (46, -107.5, 65), (106, -102, 59))
BARS = (                                    # x at the rail, height, how far the tip leans
    (-90, 20, -1.5), (-71, 18, 0.5), (-51, 20.5, 1.2), (-31, 17.5, -0.8), (-10, 19, 0.6),
    (11, 20, 1.6), (31, 18, -0.4), (52, 21, 0.8), (72, 18.5, -1.0), (90, 20.5, 2.0))


def _grate():
    result = [Iron(a, b, 2.3, 2.6, 1) for a, b in zip(RAIL, RAIL[1:])]
    result.append(Iron((-99, -117, 46), (98, -115.5, 47), 3.6, 4.6, 2))         # beam below
    for number, (x, height, lean) in enumerate(BARS):
        y, z = (np.interp(x, [p[0] for p in RAIL], [p[i] for p in RAIL]) for i in (1, 2))
        result.append(Iron((x, y - 2, z + 1), (x + lean, y + height, z + 0.5), 2.5, 2.0, 3 + number))
        result.append(Iron((x, y, z), (x * 0.88, -104, -52), 2.0, 2.0, 20 + number))
    # Corner posts in front and at the back, with an arm between them
    for front_foot, front_top, back_low, back_top in (
            ((-113, -127, 67), (-106, -73, 58), (-95, -95, -30), (-90, -58, -40)),
            ((112, -127, 66), (107, -76, 57), (96, -94, -30), (88, -55, -42))):
        result += [Iron(front_foot, front_top, 2.7, 2.7, 40), Iron(front_top, front_top, 4.6, seed=41),
                   Iron((front_top[0], -100, 60), back_low, 2.2, 2.2, 42),
                   Iron(back_low, back_top, 2.6, 2.6, 43), Iron(back_top, back_top, 4.6, seed=44)]
    return tuple(result)


# Four pieces of the same wood, from left to right. The thickest one leans over
# the others.
LOGS = (
    Piece((-104, -84, 16), (-12, -46, -46), 16, 2, bend=1.5, char=0.62),
    Piece((-62, -84, 42), (48, -22, -30), 20, 5, bend=2.0, char=0.80, chip=(8, 5.0, 0.30)),
    Piece((46, -80, 36), (24, -62, -34), 18, 4, ((-90, 11.0),), char=0.70),
    Piece((106, -86, 30), (46, -38, -44), 18.5, 3, ((48, 5.0),), char=0.62),
)


def _coals():
    """Lumps of charcoal around and under the logs."""
    random = np.random.default_rng(12)
    result = []
    for number in range(COAL_COUNT):
        x, z = random.normal(6, 40), random.uniform(-52, 52)
        size = random.uniform(4.0, 8.5)
        middle = np.array([np.clip(x, -98, 98), GROUND + size * 0.35 + max(0, -z) * 0.22, z])      # heaped up at the back
        result.append(coal(random, middle, size, 20 + number))
    return tuple(result)


# Position, strength, colour
LIGHTS = (
    ((-6, 22, -18), 3600, (1.0, 0.52, 0.17)),           # the flames above the pile
    ((44, -22, -4), 1500, (1.0, 0.50, 0.15)),           # and between the logs
    ((-62, -34, -6), 1500, (1.0, 0.50, 0.15)),
    ((4, -72, 50), 800, (1.0, 0.26, 0.05)),             # the coals
    ((-60, 70, 190), 11500, (1.0, 0.72, 0.50)))          # what the hearth throws back

PILE = World(
    LOGS + _coals() + _grate(), LIGHTS, vanishing=(160.0, 78.0), eye=(0.0, 6.0, 430.0),
    ground=GROUND, size=0.78, base=-85.0, rows=(60, 256), columns=(20, 332),
    nearest=370.0, farthest=540.0, embers=(-84, 88, 40), front=(-46, -14))
