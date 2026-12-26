"""Makes the sound of the fire: two endless loops of a low rumble, beds of quiet
crackling, and single loud snaps.

Burning wood has no pitch. Every crackle is a very short burst of noise that starts
at once and is almost gone after some milliseconds. Anything that rings sounds like
glass or plastic.
"""
import numpy as np

PAULA_CLOCK = 3546895                       # PAL
RUMBLE_PERIOD = 240                         # about 14.8 kHz; Paula whistles faintly at this rate,
                                            # so it must be too high to be heard
CRACKLE_PERIOD = 160                        # about 22 kHz; the player varies it
CRACKLE_PERIOD_SPREAD = 32                  # by up to this much, up and down
RATE = PAULA_CLOCK / CRACKLE_PERIOD
RUMBLE_LENGTHS = (27000, 23000)             # different, so that together they do not repeat

BEDS = ((0.30, 11), (0.38, 12), (0.46, 13), (0.54, 14), (0.62, 15))         # seconds, seed
SNAPS = ((0.075, 21), (0.090, 22), (0.110, 23))
CLICKS_PER_SECOND = 24                      # in a bed


def rumble(length, seed):
    """Noise made from sine waves that fit the loop, so it has no seam."""
    random = np.random.default_rng(seed)
    frequency = np.fft.rfftfreq(length, RUMBLE_PERIOD / PAULA_CLOCK)
    strength = np.where(frequency > 35, 1 / (1 + (frequency / 170.0) ** 4), 0) + 0.0045   # and a soft hiss
    phase = np.exp(2j * np.pi * random.random(len(frequency)))
    wave = np.fft.irfft(strength * phase, length)
    slow = np.zeros(len(frequency), complex)
    slow[1:14] = np.exp(2j * np.pi * random.random(13))
    flutter = np.fft.irfft(slow, length)
    wave *= 1 + 0.25 * flutter / np.abs(flutter).max()
    return _to_bytes(wave / np.abs(wave).max())


def _click(random, length, slowness=1.0):
    """Noise that starts at once, falls to a third in 2 ms and then fades more slowly."""
    time = np.arange(length) / RATE
    noise = random.normal(size=length)
    # Each click has its own colour: some are duller than others
    spectrum = np.fft.rfft(noise)
    frequency = np.fft.rfftfreq(length, 1 / RATE)
    dull = random.uniform(7000, 30000)
    spectrum *= 1 / (1 + (frequency / dull) ** 2) * frequency ** 2 / (frequency ** 2 + 700.0 ** 2)
    noise = np.fft.irfft(spectrum, length)
    slowness *= random.uniform(0.7, 1.4)
    fade = 0.8 * np.exp(-time / (0.0011 * slowness)) + 0.2 * np.exp(-time / (0.007 * slowness))
    click = noise * fade
    return click / np.abs(click).max()


def bed(seconds, seed):
    """Many clicks at random times. Most are quiet, and they like to come in groups."""
    random = np.random.default_rng(seed)
    length = int(seconds * RATE) // 2 * 2
    wave = np.zeros(length + 2000)
    start = 0.004
    while start < seconds - 0.03:
        level = min(np.exp(random.normal(0, 1.0)) * 0.10, 1)
        begin = int(start * RATE)
        wave[begin:begin + 700] += level * _click(random, 700)
        start += random.exponential(0.35 if random.random() < 0.45 else 1.5) / CLICKS_PER_SECOND
    return _finish(wave[:length])


def snap(seconds, seed):
    """One loud crack with a dull thump below it, and a few splinters after it."""
    random = np.random.default_rng(seed)
    length = int(seconds * RATE) // 2 * 2
    time = np.arange(length) / RATE
    wave = _click(random, length, 1.3)
    thump = np.fft.rfft(random.normal(size=length))
    thump *= 1 / (1 + (np.fft.rfftfreq(length, 1 / RATE) / 260.0) ** 4)
    thump = np.fft.irfft(thump, length) * np.exp(-time / 0.009) * (1 - np.exp(-time / 0.0008))
    wave += 0.35 * thump / np.abs(thump).max()
    for _ in range(random.integers(2, 5)):
        begin = int(random.uniform(0.006, seconds - 0.03) * RATE)
        wave[begin:begin + 500] += random.uniform(0.05, 0.25) * _click(random, 500)[:length - begin]
    return _finish(wave)


def crackles():
    """The samples with the fields the slowest version of each takes: beds, then snaps."""
    waves = [bed(*settings) for settings in BEDS] + [snap(*settings) for settings in SNAPS]
    slowest = (CRACKLE_PERIOD + CRACKLE_PERIOD_SPREAD) / PAULA_CLOCK * 50
    return [(wave, int(len(wave) * slowest) + 2) for wave in waves]


def _finish(wave):
    wave[-64:] *= np.linspace(1, 0, 64)
    wave[:2] = 0                            # Paula repeats the first word if nothing follows
    return _to_bytes(wave / np.abs(wave).max())


def _to_bytes(wave):
    return np.clip(np.rint(wave * 127), -127, 127).astype(np.int8).tobytes()
