"""The solid things of the campfire, in 3D: logs in a ring of stones, and animals.

The fire is in the middle, x = z = 0.
"""
import numpy as np

from animals import Toadstool, fox, owl, stone
from picture import rgb
from solid import World
from trees import GROUND, LIMBS
from wood import Piece, coal

VANISHING_X, HORIZON = 160.0, 100.0         # C64 pixels
EYE_DISTANCE = 430.0
RING = 47.0                                 # radius of the ring of stones
OWL = (87.0, 54.5, 6.0)                     # its feet
FOX = (-85.0, GROUND, 42.0, 0.66)            # the ground below it, and its size

HEAT = (GROUND + 8, 44, 36)                # what burns: height, extent in x and y


def _log(foot, top, radius, seed, **options):
    return Piece(foot, top, radius, seed, fire=HEAT, block=(13.0, 5.6), swelling=0.8, ash=0.9, **options)


# They lean against each other like a tent; the last two lie on the ground
LOGS = (
    _log((-38, GROUND + 3, 6), (13, GROUND + 63, -8), 5.6, 2, bend=1.0, char=0.56),
    _log((37, GROUND + 3, 9), (-12, GROUND + 60, -1), 6.2, 5, bend=-1.0, char=0.58),
    _log((-17, GROUND + 2, 34), (3, GROUND + 56, 2), 5.4, 4, bend=0.8, char=0.60),
    _log((24, GROUND + 3, -28), (-3, GROUND + 67, 3), 5.0, 7, char=0.52),
    _log((-27, GROUND + 3, -24), (22, GROUND + 58, 1), 4.8, 8, char=0.52),
    _log((6, GROUND + 5, 29), (43, GROUND + 7, 13), 5.2, 9, char=0.75),
)


def _stones():
    random = np.random.default_rng(4)
    result = []
    for number in range(17):
        angle = 2 * np.pi * (number + random.uniform(-0.12, 0.12)) / 17 + 0.12
        radii = (random.uniform(7.8, 9.6), random.uniform(5.2, 7.0), random.uniform(6.0, 7.4))
        distance = RING + random.uniform(-1.5, 1.5)
        result.append(stone(distance * np.sin(angle), GROUND, distance * np.cos(angle), radii, 30 + number))
    return tuple(result)


def _coals():
    random = np.random.default_rng(12)
    result = []
    for number in range(38):
        angle, distance = random.uniform(0, 2 * np.pi), 37 * random.uniform(0, 1) ** 0.6
        size = random.uniform(3.2, 6.0)
        middle = np.array([distance * np.sin(angle), GROUND + size * 0.4 + max(0, 16 - distance) * 0.25,
                           distance * np.cos(angle)])
        result.append(coal(random, middle, size, 50 + number))
    return tuple(result)


# Position, strength, colour
LIGHTS = (
    ((0, GROUND + 74, 16), 4200, (1.0, 0.50, 0.16)),         # the flames above the logs
    ((-14, GROUND + 26, 22), 1500, (1.0, 0.46, 0.13)),      # and between them
    ((18, GROUND + 26, 20), 1500, (1.0, 0.46, 0.13)),
    ((0, GROUND + 8, 36), 420, (1.0, 0.26, 0.05)),          # the coals
    ((0, GROUND + 60, 190), 5000, (1.0, 0.58, 0.28)))       # what the surroundings throw back

MOON = ((-0.55, 0.75, 0.35), np.array((0.30, 0.38, 0.62)) * 0.10, np.array((0.20, 0.28, 0.62)) * 0.055)

WORLD = World(
    LOGS + _coals() + _stones() + LIMBS
    + fox(*FOX) + owl(*OWL, 0.86)
    + (Toadstool(82, GROUND, 50, 0.60, 71), Toadstool(70, GROUND, 62, 0.38, 72), Toadstool(92, GROUND, 63, 0.45, 73)),
    LIGHTS, vanishing=(VANISHING_X, HORIZON), eye=(0.0, 0.0, EYE_DISTANCE), ground=GROUND,
    rows=(0, 260), columns=(0, 352), nearest=330.0, farthest=530.0,
    embers=(GROUND + 4, 46, 35), front=(-10, 24), moon=MOON, parts=48)
