"""Simulates the fire, as in the C64 version but with a continuous heat.

A few tongues of fire with a fixed place and size are bent and torn by layers
of noise that rise faster than they do. Everything that moves completes a whole
number of cycles per loop, so the last frame is followed by the first one
without a jump.
"""
from typing import NamedTuple

import numpy as np

from noise import noise3
from screen import DITHER, FIRE, FIRE_HEIGHT, FIRE_WIDTH, FIRE_Y, HEAT_LEVELS, ROW, SCALE, X, Y

REFERENCE_SECONDS = 5.4                     # all cycle counts are meant for a loop this long
FRAMES_PER_SECOND = 25
WINDOW_TOP, HALF_WIDTH = 24.0, 128.0        # window of the C64 version, for the shapes

# Where the heat levels 1 to 7 start
HEAT_THRESHOLDS = np.array([0.06, 0.18, 0.32, 0.47, 0.64, 0.84, 1.06])
DITHER_STRENGTH = 0.07


class Tongue(NamedTuple):
    """One of the flames that make up the fire."""

    x: float                                # -1 is the left edge of the window, 1 the right one
    width: float
    height: float
    cycles: int                             # how often it pulsates per loop
    phase: float


TONGUES = (
    Tongue(-0.68, 0.15, 0.36, 5, 0.60),
    Tongue(0.70, 0.14, 0.38, 7, 0.20),
    Tongue(-0.52, 0.20, 0.50, 6, 0.10),
    Tongue(-0.27, 0.24, 0.76, 3, 0.55),
    Tongue(0.03, 0.29, 0.98, 2, 0.00),
    Tongue(0.31, 0.23, 0.80, 5, 0.35),
    Tongue(0.55, 0.19, 0.52, 3, 0.80),
    Tongue(-0.10, 0.17, 0.70, 7, 0.40),
    Tongue(0.17, 0.17, 0.72, 4, 0.75))


class Shape(NamedTuple):
    """How big the fire is, and where. Rows are those of the C64."""

    seed: int = 41
    height: float = 0.90
    width: float = 0.84
    hearth: float = 164.0                   # where the flames start
    wood: tuple = (116.0, 34.0, 0.66)       # upper end of the wood, how far down until the
                                            # flames are redder, and how much
    lick: tuple = (118.0, 26.0, 0.35)       # the same for flames in front of the wood


def frame(number, frame_count, pile, shape):
    """Returns the heat levels (0-7) of a frame, and its mean heat."""
    time = number / frame_count

    def cycles(count):
        return max(1, round(count * frame_count / FRAMES_PER_SECOND / REFERENCE_SECONDS))

    heat = _flame_heat(time, cycles, shape)
    # Between the logs the fire is redder, and one can see what is behind it
    top, depth, dimming = shape.wood
    low = np.clip((Y[FIRE] - top) / depth, 0, 1)
    heat = np.where(heat > 0, heat * (1 - dimming * low), heat)
    # Wood in front hides the flames; only small ones lick over its upper edge
    front = (pile.coverage * pile.in_front)[FIRE]
    top, depth, dimming = shape.lick
    lick = (heat - 0.92) * 0.75 - np.clip((Y[FIRE] - top) / depth, 0, 1) * dimming
    value = heat * (1 - front) + lick * front
    # Embers glow in the cracks, brighter and darker as air moves over them
    embers = (pile.embers * pile.coverage)[FIRE]
    value = np.maximum(value, embers * (0.62 + 0.75 * _draught(time, cycles, shape)))
    bottom = np.clip((FIRE_Y + FIRE_HEIGHT - 2 - ROW[FIRE]) / 16, 0, 1)      # no hard edge
    value = np.where(pile.solid[FIRE] > 0.5, -1, value)       # the grate or stones
    dither = np.where(pile.coverage[FIRE] > 0.5, 0, DITHER_STRENGTH)    # embers are uneven enough
    value = value * bottom + (DITHER[FIRE] - 0.5) * dither
    levels = np.digitize(value, HEAT_THRESHOLDS).astype(np.uint8)
    assert levels.max() < HEAT_LEVELS and levels.shape == (FIRE_HEIGHT, FIRE_WIDTH)
    return levels, np.clip(heat, 0, 1.3).mean()


def _flame_heat(time, cycles, shape):
    angle = 2 * np.pi * time
    x = (X[FIRE] - 160.0) / HALF_WIDTH
    height = (shape.hearth - Y[FIRE]) / (shape.hearth - WINDOW_TOP)

    def turbulence(scale_x, scale_y, offset_x, rise, change, period_x, seed):
        """Noise that rises and changes; both are given in noise cells per loop."""
        rise, change = cycles(rise), cycles(change)
        return noise3(x * scale_x + offset_x, height * scale_y - time * rise + 90,
                      time * change + 0 * height, period_x, rise, change, seed)

    large = turbulence(2.0, 2.0, 20, 12, 8, 40, shape.seed)
    medium = turbulence(4.2, 3.2, 20, 21, 10, 40, shape.seed + 1)
    small = turbulence(9, 5.8, 30, 35, 12, 60, shape.seed + 2)

    sway = (0.09 * np.sin(cycles(2) * angle + 2.2 * height) * height
            + 0.05 * np.sin(cycles(5) * angle - 5 * height) * height
            + 0.04 * np.sin(cycles(3) * angle + 1.0) * height)
    bent_x = x + sway + (large * 0.30 + medium * 0.10) * (0.15 + height)
    bent_x = bent_x / shape.width

    heat = np.zeros_like(bent_x) - 1
    for tongue in TONGUES:
        top = shape.height * tongue.height * (
            1 + 0.13 * np.sin(cycles(tongue.cycles) * angle + 6.28 * tongue.phase)
            + 0.07 * np.sin(cycles(tongue.cycles + 3) * angle + 9 * tongue.phase))
        position = np.clip(height / top, 0, 1.5)        # 0 at the ground, 1 at the tip
        belly = 1 + 0.35 * np.sin(np.pi * np.clip(position * 1.3, 0, 1))
        width = tongue.width * (np.clip(1 - position, 0, 1) ** 0.62) * belly + 0.03
        tongue_heat = (1 - position) * 0.75 + 0.55 - ((bent_x - tongue.x) / width) ** 2 * 0.62
        tongue_heat = tongue_heat - np.clip(position - 0.80, 0, 1) * 3.2     # pointed tips
        heat = np.logaddexp(heat * 7, tongue_heat * 7) / 7      # a maximum with soft edges
    heat = heat + medium * 0.55 * (0.35 + height) + small * 0.38 * (0.3 + height) - 0.10 * height

    # End before the edges of the window, and at the hearth
    from_side = np.abs(x) * HALF_WIDTH * SCALE * 2 / FIRE_WIDTH
    return heat - (np.clip(from_side - 0.86, 0, 1) * 7
                   + np.clip(0.17 - height, 0, 1) * np.clip((from_side - 0.5) * 4, 0, 1) * 7
                   + np.clip(-0.02 - height, 0, 1) * 30
                   + np.clip(height - 0.93, 0, 1) * 12)


def _draught(time, cycles, shape):
    """Slow waves of air that wander over the wood."""
    x, y = X[FIRE] / 2, Y[FIRE]
    rise, change = cycles(9), cycles(6)
    coarse = noise3(x / 9.0 + 3, y / 20.0 + time * rise + 5, time * change + 0.0 * y,
                    40, rise, change, shape.seed + 70)
    rise, change = cycles(15), cycles(8)
    fine = noise3(x / 5.0 + 3, y / 11.0 + time * rise + 5, time * change + 0.0 * y,
                  60, rise, change, shape.seed + 71)
    return coarse + 0.45 * fine
