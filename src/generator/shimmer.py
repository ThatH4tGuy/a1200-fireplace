"""Lets reflections on the water move, without a colour or a bitplane of their own.

The lowest heat of the flames can hardly be seen. Over the colours of the water it
gets another meaning: there it shows the partner of the colour below. Light colours
have a dark partner, and dark ones a light partner.
"""
import numpy as np

SHOWS_PARTNER = 1                           # this heat


def partners(pixels, colours, where):
    """Another colour number for every bluish colour in a part of the picture; the others keep their own."""
    result = np.arange(colours.shape[1])
    average = colours.mean(0)
    count = np.bincount(pixels[where], minlength=len(result))
    bluish = (average[:, 2] > average[:, 0]) & (count > 0.01 * where.sum())
    brightness = average[:, 2]
    middle = (brightness[bluish].min() + brightness[bluish].max()) / 2
    light, dark = bluish & (brightness > middle), bluish & (brightness <= middle)
    result[light] = np.where(dark, count, 0).argmax()
    result[dark] = np.where(light, count, 0).argmax()
    return result


def add(levels, pixels, colours, partner, change):
    """Marks what shows its partner in this frame.

    All but colours are the part of the picture with the fire. Change: how much brighter
    the water is than in the picture, 0 where nothing moves.
    """
    levels = levels.copy()
    brightness = colours.mean(0)[:, 2]
    step = (brightness[partner] - brightness)[pixels]
    levels[(levels == SHOWS_PARTNER) & (step != 0)] = 0         # the flames do without it there
    swap = (step != 0) & (change * np.sign(step) > np.abs(step) / 2)
    levels[swap & (levels == 0)] = SHOWS_PARTNER
    return levels
