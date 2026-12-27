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


def quantise(pictures, importance=None, calmness=0.035, without_red=None, only_blue=None):
    """Takes the picture at all light levels (level, row, column, rgb), 0 to 1.

    Importance (row, column) makes the colours fit better where it is higher.

    With more calmness, colours that differ a lot are mixed less. It is a number, or one
    for every pixel (row, column).

    Where without_red (row, column) is true, the picture gets no red colours.

    Returns the colour number of every pixel, the colours (level, number, rgb), and
    a function for the same picture with small changes: it takes that and where to look
    (row, column), and returns the colour numbers there. Colour 0 is always black,
    because it is also the border.
    """
    levels, height, width, _ = pictures.shape
    vectors = _vectors(pictures)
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

    calmness = np.broadcast_to(calmness, (height, width)).ravel()

    def choose(pictures, where):
        vectors = _vectors(pictures)
        pixels = np.zeros((height, width), int)
        pixels[where] = _dither(vectors, centres, calmness, where.ravel())
        if without_red is not None:
            red, green = centres.reshape(len(centres), len(SAMPLES), 3).mean(1)[:, :2].T
            others = np.where((red < 0.12) | (green > 0.46 * red))[0]
            part = where & without_red
            pixels[part] = others[_dither(vectors, centres[others], calmness, part.ravel())]
        if only_blue is not None:
            red, _, blue = centres.reshape(len(centres), len(SAMPLES), 3).mean(1).T
            others = np.where((blue > 1.6 * red) | (blue > 0.4) | (blue < 0.03))[0]
            part = where & only_blue
            pixels[part] = others[_dither(vectors, centres[others], calmness, part.ravel())]
        return pixels[where]

    pixels = choose(pictures, np.ones((height, width), bool)).reshape(height, width)
    plain = _nearest(vectors, centres)
    flat = pictures.reshape(levels, -1, 3)
    colours = np.zeros((levels, BACKGROUND_COLOURS, 3))
    for number in range(1, BACKGROUND_COLOURS):
        if (plain == number).any():
            colours[:, number] = flat[:, plain == number].mean(1)
    return pixels.astype(np.uint8), colours, choose


def _vectors(pictures):
    """What is compared: the colours of every pixel at some light levels, one after the other."""
    return pictures[list(SAMPLES)].transpose(1, 2, 0, 3).reshape(pictures.shape[1] * pictures.shape[2], -1)


def _nearest(vectors, centres):
    result = np.zeros(len(vectors), int)
    for start in range(0, len(vectors), 8000):
        part = vectors[start:start + 8000, None]
        result[start:start + 8000] = ((part - centres) ** 2).sum(-1).argmin(1)
    return result


def _dither(vectors, centres, calmness, chosen=slice(None)):
    """Mix the two best colours of every pixel, if it lies between them."""
    vectors, threshold, calmness = vectors[chosen], DITHER.ravel()[chosen], calmness[chosen]
    first = _nearest(vectors, centres)
    result = first.copy()
    for start in range(0, len(vectors), 8000):
        part = np.s_[start:start + 8000]
        a = centres[first[part]]
        to_pixel = (vectors[part] - a)[:, None]                 # pixel, 1, dimension
        to_other = centres[None] - a[:, None]                   # pixel, centre, dimension
        length = (to_other ** 2).sum(-1)
        share = np.clip((to_pixel * to_other).sum(-1) / np.maximum(length, 1e-9), 0, 0.5)
        error = ((to_pixel - to_other * share[..., None]) ** 2).sum(-1) + length * calmness[part, None]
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
