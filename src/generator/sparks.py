"""Sparks for the preview only. The Amiga calculates its own, see sparks.i."""
import numpy as np

from screen import FIRE_HEIGHT, FIRE_WIDTH

COUNT = 26                                  # per loop


def add_sparks(frames, left, spread, birth_row):
    """Draw sparks into the heat levels. Those alive at the end go on at the start."""
    random = np.random.default_rng(8)
    frames = [frame.copy() for frame in frames]
    births = random.integers(0, len(frames), COUNT)
    births[:9] = np.repeat(births[:3], 3) + np.tile((0, 1, 2), 3)       # bursts
    for birth in births:
        x, y = float(left) + random.integers(spread), float(birth_row)
        speed_x, speed_y = random.uniform(-0.5, 0.5), random.uniform(1.25, 2.25)
        for life in range(random.integers(35, 67), -1, -1):
            speed_x = (speed_x + random.uniform(-0.25, 0.25)) * 15 / 16
            x, y = x + speed_x, y - speed_y
            if not (3 <= y < FIRE_HEIGHT and 2 <= x < FIRE_WIDTH - 3):
                break
            level, lines = (7, 2) if life >= 30 else (5, 2) if life >= 14 else (4, 1)
            row, column = int(y), int(x)
            frames[birth % len(frames)][row:row + lines, column:column + 2] = level
            birth += 1
    return frames
