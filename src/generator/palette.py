"""Reduces the picture to 32 colours that follow the light, and mixes them with the fire."""
import numpy as np

from screen import BACKGROUND_COLOURS, DITHER, HEAT_LEVELS, LIGHT_LEVELS
from shimmer import SHOWS_PARTNER

# Flame colour of every heat level, and how much of the background it hides
FIRE_COLOURS = np.array([(0, 0, 0), (58, 9, 0), (128, 27, 2), (196, 62, 6),
                         (236, 112, 16), (255, 166, 38), (255, 212, 88), (255, 244, 176)])
FIRE_COVERAGE = np.array([0, 0.12, 0.32, 0.56, 0.78, 0.92, 1.0, 1.0])

SAMPLES = (0, 5, 10, 15)                    # light levels at which colours are compared
ROUNDS = 40


def quantise(pictures, importance=None, calmness=0.035, without_red=None):
    """Takes the picture at all light levels (level, row, column, rgb), 0 to 1.

    Importance (row, column) makes the colours fit better where it is higher.

    With more calmness, colours that differ a lot are mixed less.

    Where without_red (row, column) is true, the picture gets no red colours.

    Returns the colour number of every pixel, and the colours (level, number,
    rgb). Colour 0 is always black, because it is also the border.
    """
    levels, height, width, _ = pictures.shape
    vectors = pictures[list(SAMPLES)].transpose(1, 2, 0, 3).reshape(height * width, -1)
    random = np.random.default_rng(3)
    if importance is not None:
        importance = importance.ravel() / importance.sum()
    training = vectors[random.choice(len(vectors), 24000, replace=False,
                                     p=importance)]

    # k-means, started with colours that are far from each other
    centres = [np.zeros(vectors.shape[1])]
    distance = (training ** 2).sum(1)
    for _ in range(BACKGROUND_COLOURS - 1):
        chosen = training[random.choice(len(training), p=distance / distance.sum())]
        centres.append(chosen)
        distance = np.minimum(distance, ((training - chosen) ** 2).sum(1))
    centres = np.array(centres)
    for _ in range(ROUNDS):
        nearest = _nearest(training, centres)
        for number in range(1, BACKGROUND_COLOURS):
            members = training[nearest == number]
            if len(members):
                centres[number] = members.mean(0)

    pixels = _dither(vectors, centres, calmness).reshape(height, width)
    plain = _nearest(vectors, centres)
    if without_red is not None:
        red, green = centres.reshape(len(centres), len(SAMPLES), 3).mean(1)[:, :2].T
        others = np.where((red < 0.12) | (green > 0.46 * red))[0]
        pixels[without_red] = others[_dither(vectors, centres[others], calmness, without_red.ravel())]
    flat = pictures.reshape(levels, -1, 3)
    colours = np.zeros((levels, BACKGROUND_COLOURS, 3))
    for number in range(1, BACKGROUND_COLOURS):
        if (plain == number).any():
            colours[:, number] = flat[:, plain == number].mean(1)
    return pixels.astype(np.uint8), colours


def _nearest(vectors, centres):
    result = np.zeros(len(vectors), int)
    for start in range(0, len(vectors), 8000):
        part = vectors[start:start + 8000, None]
        result[start:start + 8000] = ((part - centres) ** 2).sum(-1).argmin(1)
    return result


def _dither(vectors, centres, calmness, chosen=slice(None)):
    """Mix the two best colours of every pixel, if it lies between them."""
    vectors, threshold = vectors[chosen], DITHER.ravel()[chosen]
    first = _nearest(vectors, centres)
    result = first.copy()
    for start in range(0, len(vectors), 8000):
        part = np.s_[start:start + 8000]
        a = centres[first[part]]
        to_pixel = (vectors[part] - a)[:, None]                 # pixel, 1, dimension
        to_other = centres[None] - a[:, None]                   # pixel, centre, dimension
        length = (to_other ** 2).sum(-1)
        share = np.clip((to_pixel * to_other).sum(-1) / np.maximum(length, 1e-9), 0, 0.5)
        error = ((to_pixel - to_other * share[..., None]) ** 2).sum(-1) + length * calmness
        error[length < 1e-9] = 9e9
        best = error.argmin(1)
        rows = np.arange(len(best))
        # Which of the two is "first" must not matter for the pattern
        swap = first[part] > best
        limit = np.where(swap, 1 - threshold[part], threshold[part])
        result[part] = np.where(share[rows, best] > limit, best, first[part])
    return result


def full_palette(colours, partner=None):
    """All 256 colours for every light level, as 0-255 (level, colour, rgb).

    Partner: see shimmer.py.
    """
    assert colours.shape[0] == LIGHT_LEVELS
    background = colours[:, None] * 255.0                       # level, 1, number, rgb
    coverage = FIRE_COVERAGE[None, :, None, None]
    fire = FIRE_COLOURS[None, :, None]
    strength = np.linspace(0.90, 1.0, LIGHT_LEVELS)[:, None, None, None]
    mixed = background * (1 - coverage) + fire * strength
    mixed[:, 0, 0] = 0
    if partner is not None:
        other = partner != np.arange(len(partner))
        mixed[:, SHOWS_PARTNER, other] = mixed[:, 0, partner[other]]
    return np.clip(np.rint(mixed), 0, 255).astype(np.uint8).reshape(
        LIGHT_LEVELS, HEAT_LEVELS * BACKGROUND_COLOURS, 3)
