"""The screen and the coordinates everything is painted in.

Shapes use the coordinates of the C64 version (320 x 200, y down). SCALE and
ORIGIN map them to the bigger overscan picture of the Amiga.
"""
import numpy as np

WIDTH, HEIGHT = 352, 272
SCALE = 1.15
ORIGIN_X, ORIGIN_Y = 176.0, 20.0

ROW, COLUMN = np.mgrid[0:HEIGHT, 0:WIDTH]
X = (COLUMN + 0.5 - ORIGIN_X) / SCALE + 160.0
Y = (ROW + 0.5 - ORIGIN_Y) / SCALE

# The rectangle in which the flames burn. Its left edge has to be on a
# longword of the bitmap, see BITMAP_LEFT.
FIRE_X, FIRE_Y, FIRE_WIDTH, FIRE_HEIGHT = 32, 40, 256, 204
FIRE = np.s_[FIRE_Y:FIRE_Y + FIRE_HEIGHT, FIRE_X:FIRE_X + FIRE_WIDTH]

# The bitmap is wider than the screen, because AGA fetches 64 pixels at a time
BITMAP_WIDTH = 384
BITMAP_LEFT = 0                 # bitmap column at the left edge of the screen

BACKGROUND_PLANES, FIRE_PLANES = 5, 3
BACKGROUND_COLOURS, HEAT_LEVELS = 1 << BACKGROUND_PLANES, 1 << FIRE_PLANES
LIGHT_LEVELS = 16               # brightness steps of the room


def bayer(size):
    """Thresholds for ordered dithering, between 0 and 1."""
    matrix = np.zeros((1, 1))
    while len(matrix) < size:
        matrix = np.block([[4 * matrix, 4 * matrix + 2], [4 * matrix + 3, 4 * matrix + 1]])
    return (matrix + 0.5) / size ** 2


DITHER = bayer(8)[ROW % 8, COLUMN % 8]
