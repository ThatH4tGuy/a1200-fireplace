"""What all scenes are painted on: a picture in linear light, for every brightness of the fire."""
import numpy as np

from noise import noise3
from screen import HEIGHT, WIDTH


def rgb(*channels):
    """A colour in linear light, from the usual 0-255 values."""
    return (np.array(channels) / 255.0) ** 2.2


def noise(x, y, seed):
    """Noise for things that do not move."""
    return noise3(x + 32, y + 32, 0 * x, 128, 128, 1, seed)


def smooth(low, high, value):
    """0 below low, 1 above high, and a soft step in between."""
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


class Picture:
    """Layers: what reflects the light of the fire, what glows because of it, and
    what does not depend on it, like the light of the moon."""

    def __init__(self, reach):
        """reach(brightness) says how much of its light arrives at every pixel, 0 to 1."""
        self.reach = reach
        self.lit = np.zeros((HEIGHT, WIDTH, 3))
        self.glow = np.zeros((HEIGHT, WIDTH, 3))
        self.still = np.zeros((HEIGHT, WIDTH, 3))
        self.fading = np.ones((HEIGHT, WIDTH))      # 0: does not get lost in the dark

    def paint(self, coverage, lit=0.0, glow=0.0, still=0.0, fading=1.0):
        """Coverage goes from 0 to 1, so shapes have smooth edges."""
        coverage = np.asarray(coverage, float)
        self.fading += (fading - self.fading) * coverage
        coverage = coverage[..., None]
        self.lit += (lit - self.lit) * coverage
        self.glow += (glow - self.glow) * coverage
        self.still += (still - self.still) * coverage

    def at(self, brightness):
        """The picture for a brightness of the fire, 0 to 1, as sRGB from 0 to 1."""
        fire = 0.45 + 0.90 * brightness
        dark = 1 - self.fading * (1 - self.reach(brightness))
        light = self.lit * dark[..., None] * fire ** 1.5 + self.glow * (0.72 + 0.45 * brightness)
        return np.clip(1 - np.exp(-1.7 * (light + self.still)), 0, 1) ** (1 / 2.2)


def black_body(heat):
    """The colour of something glowing, from black (0) over red to yellow (1)."""
    stops = np.array([0.0, 0.2, 0.42, 0.65, 0.85, 1.1])
    colours = np.array([(0, 0, 0), (60, 6, 2), (168, 30, 4), (238, 92, 12),
                        (255, 164, 40), (255, 226, 120)])
    colours = (colours / 255.0) ** 2.2
    return np.stack([np.interp(heat, stops, colours[:, i]) for i in range(3)], -1)
