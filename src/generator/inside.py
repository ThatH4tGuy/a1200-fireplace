"""Inside: the screen is the opening of the fireplace, and we look at its walls.

The picture is painted in linear light, once for every brightness of the fire.
"""
import numpy as np

import grate
from flames import Shape
from picture import Picture, black_body, noise, rgb, smooth
from screen import X, Y

VANISHING_X, VANISHING_Y = 160.0, 78.0
HALF_WIDTH, FLOOR_DEPTH, BACK_WALL = 176.0, 124.0, 1.62
BRICK_LENGTH, COURSE_HEIGHT = 44, 22
MORTAR_LENGTH, MORTAR_HEIGHT = 3.4, 2.8
FIRE_ROW = 120

# Beyond this distance from the fire everything is black, in C64 pixels
REACH_SIDE, REACH_UP, REACH_DOWN = 152.0, 112.0, 92.0
LIGHT_CENTRE_Y = 124.0
LOG_FADING = 0.4
WOOD_LIGHT = 0.68               # the wood is darker than its lamps make it; not the iron

FIRELIGHT = np.array([1.0, 0.50, 0.17])

FLAMES = Shape()
SPARKS = (80, 128, 100)         # born between these columns of the fire area, and in this row
RUMBLE_VOLUME = 3               # of the background sound, up to 64


def _reach_of_light(brightness):
    """1 near the fire, 0 where it is dark. The dark comes closer when the fire is low."""
    up = Y < LIGHT_CENTRE_Y
    distance = (np.abs((X - 160) / REACH_SIDE) ** 2.3
                + np.abs((Y - LIGHT_CENTRE_Y) / np.where(up, REACH_UP, REACH_DOWN)) ** 2.3
                ) ** (1 / 2.3)
    distance = distance + 0.05 * noise(X / 14, Y / 11, 31) + 0.10 * (1 - brightness)
    return smooth(1.0, 0.42, distance) ** 1.15


def paint():
    """Returns the picture and the pile of wood, see solid.Rendering."""
    picture = Picture(_reach_of_light)
    _paint_walls(picture)
    _paint_floor(picture)
    pile = grate.PILE.render()
    picture.paint(pile.coverage, pile.lit * (WOOD_LIGHT + (1 - WOOD_LIGHT) * pile.solid)[..., None],
                  black_body(pile.embers * 0.42), fading=LOG_FADING)
    return picture, pile


def calmness():
    """See palette.py."""
    return 0.035


def only_blue():
    """Nowhere."""
    return None


def without_red():
    """Red is welcome everywhere."""
    return None


def sleeper():
    """Nobody is here."""
    return None


def sky():
    """It can not be seen."""
    return None


def moving_water():
    """There is none."""
    return None


def stars():
    """There are none."""
    return []


def importance():
    """All parts of the picture matter alike when the colours are chosen."""


def animate(levels, _time):
    """Nothing moves but the fire."""
    return levels


def _paint_walls(picture):
    side = HALF_WIDTH / np.maximum(np.abs(X - VANISHING_X), 1e-3)
    distance = np.minimum(side, BACK_WALL)
    side_wall = side < BACK_WALL

    along = np.where(side_wall, (distance - 1) * 250.0, (X - VANISHING_X) * distance + 300)
    down = (Y - VANISHING_Y) * distance + 400
    wobble = noise(X / 9, Y / 9, 5) * 0.8
    course = np.floor((down + wobble) / COURSE_HEIGHT).astype(int)
    y = down + wobble - course * COURSE_HEIGHT
    shifted = along + wobble + (course % 2) * (BRICK_LENGTH // 2)
    brick = np.floor(shifted / BRICK_LENGTH).astype(int)
    x = shifted - brick * BRICK_LENGTH
    number = course * 57 + brick * 31
    shade = ((number * 7919) % 13) / 13.0
    tint = ((number * 104729) % 17) / 17.0

    # Distance to the closest joint: gives the bricks round, worn edges
    inside = np.minimum(np.minimum(x - MORTAR_LENGTH, BRICK_LENGTH - x),
                        np.minimum(y - MORTAR_HEIGHT, COURSE_HEIGHT - y))
    is_brick = smooth(-0.5, 0.9, inside + noise(X / 3, Y / 3, 6) * 0.6)

    grain = noise(X / 2.2, Y / 2.0, 7) * 0.6 + noise(X / 7, Y / 5, 8) * 0.5
    colour = (rgb(158, 78, 50) * (1 - tint[..., None]) + rgb(188, 112, 72) * tint[..., None])
    colour = colour * (0.55 + 0.75 * shade + 0.42 * grain)[..., None].clip(0.12)

    # Edges that face the fire catch the light
    from_below = Y < FIRE_ROW
    edge = np.where(from_below, COURSE_HEIGHT - y, y - MORTAR_HEIGHT)
    facing = np.exp(-np.clip(edge, 0, 99) / 1.5)
    towards = np.where(side_wall, BRICK_LENGTH - x, 99)
    facing = np.maximum(facing, np.exp(-np.clip(towards, 0, 99) / 1.8))
    averted = np.exp(-np.clip(np.where(from_below, y - MORTAR_HEIGHT, COURSE_HEIGHT - y),
                              0, 99) / 1.6)
    colour = colour * (1 + 1.1 * facing - 0.5 * averted)[..., None]
    colour = colour * is_brick[..., None] + rgb(58, 42, 36) * (1 - is_brick[..., None]) * 0.8

    distance_to_fire = np.hypot((X - 160) * 0.62,
                                (Y - FIRE_ROW) * np.where(Y < FIRE_ROW, 0.72, 1.0))
    light = 1.25 * np.exp(-(distance_to_fire / 43.0) ** 1.45) + 0.010
    soot = 1 - 0.8 * smooth(75, -20, Y + noise(X / 26, Y / 20, 9) * 22)
    corner = 1 - 0.55 * np.exp(-np.abs(side - BACK_WALL) / 0.03)
    light = light * soot * corner * np.where(side_wall, 1.15, 0.85)
    picture.paint(np.ones_like(X), colour * light[..., None] * FIRELIGHT * 2.0)


def _paint_floor(picture):
    side = HALF_WIDTH / np.maximum(np.abs(X - VANISHING_X), 1e-3)
    depth = np.where(Y > VANISHING_Y + 1, FLOOR_DEPTH / np.maximum(Y - VANISHING_Y, 1e-3), 99.0)
    floor = smooth(0.012, -0.012, depth - np.minimum(side, BACK_WALL))

    fine = noise(X / 5.6, Y / 3.2, 12)
    coarse = noise(X / 12.0, Y / 5.0, 13)
    dust = noise(X / 1.8, Y / 1.4, 14)
    from_coals = np.hypot((X - 160) / 125.0, (Y - 183) / 15.0)

    ash = rgb(128, 116, 108) * (0.45 + 0.5 * fine + 0.55 * dust)[..., None].clip(0.03)
    light = 0.62 * np.exp(-np.hypot((X - 160) / 120.0, (Y - 178) / 26.0) ** 1.5) + 0.012
    picture.paint(floor, ash * light[..., None] * (FIRELIGHT * 0.8 + 0.2))

    heat = 0.94 - from_coals + fine * 0.62 + coarse * 0.35 + dust * 0.16
    lumps = np.abs(noise(X / 6.5, Y / 3.6, 15))             # dark gaps between the coals
    heat = heat - 0.75 * np.exp(-lumps / 0.07)
    heat = heat - 1.2 * smooth(108, 146, np.abs(X - 160))    # none at the edge of the screen
    coals = smooth(0.18, 0.40, heat) * floor
    picture.paint(coals, rgb(46, 26, 20) * 0.5, black_body(heat * 0.80 - 0.10))
