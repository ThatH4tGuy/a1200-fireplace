"""Campfire: a mountain lake at dusk with Mount Fuji, a fox and an owl.

The distance is painted here, the solid things come from camp.py. The moon and
the sky light everything a little, and the fire what is close to it.
"""
from functools import lru_cache

import numpy as np

import camp
import shore
import trees
from animals import HEAD
from camp import EYE_DISTANCE, GROUND, HORIZON, VANISHING_X
from flames import Shape
from noise import noise3
from picture import Picture, black_body, noise, rgb, smooth
from screen import COLUMN, FIRE_HEIGHT, FIRE_WIDTH, FIRE_X, FIRE_Y, HEIGHT, ORIGIN_X, ORIGIN_Y, ROW, SCALE, WIDTH, X, Y

FLAMES = Shape(seed=17, height=0.59, width=0.295, hearth=175.0,
               wood=(136.0, 40.0, 0.45), lick=(128.0, 40.0, 0.25))
CALMNESS = 0.16                 # see palette.py
SKY_CALMNESS = 0.02
DUSK = -10, 18, 62              # heights of the dark blue, the blue and the dusk
SPARKS = (112, 64, 118)         # born between these columns of the fire area, and in this row
RUMBLE_VOLUME = 1               # of the background sound, up to 64

SHORE, BANK = 104.0, 152.0      # rows of the far and the near side of the lake, more or less
MOON_X, MOON_Y, MOON_RADIUS = 92.0, 22.0, 17.0
FUJI_X, FUJI_TOP, FUJI_HEIGHT = 204.0, 40.0, 64.0
# Lights on the far shore: the first belongs to the pagoda, the others to the town
VILLAGE = ((79, 0.9), (215, 0.7), (229, 0.9), (243, 0.7), (257, 0.7))
TOWN = 206.0, 267.0             # from here to there
PAGODA_X = VILLAGE[0][0]
WINDOW_LIGHT = (255, 190, 90)
WOOD_LIGHT = 0.95               # the wood is darker, so that its embers stand out
FIRELIGHT = 1.7                 # how bright the fire makes everything around it


@lru_cache
def _far_shore():
    """Its row for every column. On both sides wooded land reaches into the lake."""
    return (SHORE + 1.6 * noise(X / 23, 0 * X + 4, 60) + 0.7 * noise(X / 6, 0 * X + 4, 61)
            + 5.5 * smooth(246, 262, X) + 5.0 * smooth(272, 300, X) + 3.0 * smooth(100, 86, X) + 4.5 * smooth(74, 50, X))


@lru_cache
def _near_shore():
    """A bay in the middle, and land that reaches into the lake on both sides."""
    places = (-20, 22, 48, 74, 98, 130, 165, 198, 222, 244, 268, 296, 340)
    rows = (143, 143, 144.5, 149.5, 154, 157, 157.5, 156, 151.5, 147.5, 148, 144, 142)
    even = sum(np.interp(X + shift, places, rows) for shift in (-9, -4, 0, 4, 9)) / 5
    return even + 1.5 * noise(X / 15, 0 * X + 6, 62) + 0.9 * noise(X / 5, 0 * X + 6, 63)


def seen(*channels):
    """The light that looks like this colour (0-255) in the finished picture."""
    return -np.log(1 - np.minimum(rgb(*channels), 0.98)) / 1.7


def gradient(value, *stops):
    """Blends between colours. Stops: (value, light)."""
    places = [place for place, _ in stops]
    return np.stack([np.interp(value, places, [light[i] for _, light in stops]) for i in range(3)], -1)


def paint():
    """Returns the picture and the solid things, see solid.Rendering."""
    picture = Picture(_reach_of_light)
    distance = _paint_distance()
    _lake['above'] = distance
    distance = _reflect(distance)
    picture.paint(np.ones_like(X), still=distance)
    _paint_meadow(picture)
    _paint_grass(picture, -400, -40, 3600, 1)
    _paint_rocks(picture)
    _paint_reeds(picture)
    _paint_fallen_leaves(picture)
    solid = camp.WORLD.render()
    picture.paint(solid.coverage, solid.lit * (WOOD_LIGHT + (FIRELIGHT - WOOD_LIGHT) * solid.solid)[..., None],
                  black_body(solid.embers * 0.42), solid.moonlit)
    _paint_owl_eyes(picture)
    _paint_fox_eyes(picture)
    _find_stars(picture, solid)
    _paint_leaves(picture)
    _find_stars(picture, solid)
    _paint_grass(picture, 78, 140, 420, 2)
    _lake['still'] = distance
    _sky['open'] &= (picture.still == distance).all(-1)
    _lake['open'] = (picture.still == distance).all(-1) & (np.abs(X - FUJI_X) < 80) & (Y > _far_shore() + 2)
    picture.still *= _edges()[..., None]
    return picture, solid


def _edges():
    """The border of the screen is black, so the picture gets dark towards it."""
    side = smooth(153, 118, np.abs(X - 160))
    return (0.12 + 0.88 * side) * smooth(-19, 24, Y + 6 * side) * smooth(219, 176, Y)


def _reach_of_light(brightness):
    """1 near the fire, 0 where it is dark. The dark comes closer when the fire is low."""
    up = Y < 170
    distance = (np.abs((X - 160) / 180.0) ** 2.6 + np.abs((Y - 170) / np.where(up, 205.0, 52.0)) ** 2.6) ** (1 / 2.6)
    distance = distance + 0.05 * noise(X / 14, Y / 11, 31) + 0.08 * (1 - brightness)
    return smooth(1.0, 0.52, distance)


# ---------------------------------------------------------------- the distance

def _paint_distance():
    """Sky, moon, Mount Fuji and the far shore."""
    height = Y + 1.5 * noise(X / 60, Y / 8, 40)
    dark, blue, dusk = DUSK
    stops = ((-17, seen(2, 3, 14)), (dark, seen(8, 12, 44)), (blue, seen(28, 38, 98)),
             (dusk, seen(66, 74, 148)), (98, seen(120, 108, 172)), (106, seen(150, 122, 170)))
    # Even steps for the eye: in even steps of light, the dark blue would end with an edge
    light = gradient(height, *((place, light ** (1 / 2.2)) for place, light in stops)) ** 2.2

    random = np.random.default_rng(8)                       # stars
    for _ in range(110):
        row, column = int(105 * random.random() ** 1.5), random.integers(30, WIDTH - 30)
        strength = random.random() ** 2.5 * (1 - row / 125)
        light[row, column] += seen(236, 236, 255) * (0.10 + 0.9 * strength)

    from_moon = np.hypot(X - MOON_X, Y - MOON_Y)
    reach = np.array([9.5, 10.5, 14])                       # the sky is so dark that a grey glow would look brown
    light += seen(120, 136, 190)[None, None] * (0.42 * np.exp(-np.maximum(from_moon - MOON_RADIUS, 0)[..., None] / reach))
    clouds = noise(X / 46, Y / 6.0, 41) + 0.5 * noise(X / 20, Y / 3.0, 42)
    clouds = smooth(0.18, 0.85, clouds) * smooth(30, 60, Y) * smooth(104, 84, Y)
    light = light * (1 - 0.35 * clouds[..., None]) + 0.35 * clouds[..., None] * seen(168, 150, 196)

    before = light.copy()
    _paint_moon(light, from_moon)
    _paint_fuji(light)

    _paint_headlands(light)

    # Two rows of firs, the further one in the haze
    for number, (base, size, colour) in enumerate(((100.5, 6.0, (34, 38, 76)), (SHORE + 0.5, 9.0, (7, 10, 22)))):
        top = np.full(WIDTH, 999.0)
        x = X[0]
        for left in np.arange(0, 322, 2.6 + number):
            middle, tall = left + random.uniform(-1, 1), size * random.uniform(0.5, 1.15) * (1 + 0.5 * number * (smooth(250, 290, left) + smooth(96, 50, left)))
            slope = 2.4 + 0.6 * number
            if TOWN[0] < left < TOWN[1] and random.random() < (0.6, 0.93)[number]:
                continue                                        # houses stand here
            top = np.minimum(top, base - tall + np.abs(x - middle) * slope)
        cover = smooth(-0.5, 0.5, Y - np.minimum(top, base - 2)[None]) * (Y < _far_shore() + 1)
        light = light * (1 - cover[..., None]) + seen(*colour) * cover[..., None]

    _paint_buildings(light)
    _sky['open'] = (light == before).all(-1) & (Y < SHORE)
    for x, strength in VILLAGE:
        light += seen(*WINDOW_LIGHT) * strength * (0.10 * np.exp(-np.hypot(X - x, Y - 101.5) / 3))[..., None]
    return light


def _paint_buildings(light):
    """Silhouettes on the far shore, see shore.py."""
    ground = (_far_shore()[0] * SCALE + ORIGIN_Y).astype(int)
    column, first, last = (int((x - 160) * SCALE + ORIGIN_X) for x in (PAGODA_X, *TOWN))
    window = seen(*WINDOW_LIGHT)
    shore.paint_pagoda(light, column, ground[column] - 4, {
        '#': seen(8, 9, 22), '-': seen(62, 70, 122), 'r': seen(74, 24, 28), 'o': window})
    shore.paint_town(light, first, last, ground, (
        (6, seen(50, 52, 96), seen(33, 36, 74), seen(70, 74, 126)),
        (2, seen(30, 32, 62), seen(9, 11, 26), seen(66, 72, 122))), window)
    for x, strength in VILLAGE[1:]:                             # the brightest windows of the town
        row, column = int(101.5 * SCALE + ORIGIN_Y), int((x - 160) * SCALE + ORIGIN_X)
        light[row:row + 2, column:column + 2] = window * strength


def _paint_headlands(light):
    """Wooded hills on both sides, the further ones in the haze."""
    for left, right, colour, seed in ((128, 214, (50, 54, 104), 64), (98, 247, (17, 22, 46), 65)):
        near = seed - 64
        rise = np.maximum(smooth(left, left - 75, X) * (17 + near), smooth(right, right + 62, X) * (23 - 3 * near))
        ridge = SHORE + 1 - rise - (1.8 * noise(X / 13, 0 * X + 2, seed) + (0.8 + near) * noise(X / 3, 0 * X + 2, seed + 2)) * smooth(0, 5, rise)
        cover = smooth(-0.5, 0.5, Y - ridge) * (rise > 0.3) * (Y < SHORE + 14)
        woods = 1 + 0.45 * noise(X / 2.6, Y / 2.0, seed + 4)
        light[:] = light * (1 - cover[..., None]) + seen(*colour) * (cover * woods + 1 - cover)[..., None] * cover[..., None]


def _paint_moon(light, from_moon):
    x, y = (X - MOON_X) / MOON_RADIUS, (Y - MOON_Y) / MOON_RADIUS
    seas = sum(strength * smooth(1.25, 0.6, np.hypot((x - dx) / width, (y - dy) / height)
                                 + 0.35 * noise(X / 3.5, Y / 3.5, 43))
               for dx, dy, width, height, strength in (
                   (-0.30, -0.35, 0.30, 0.27, 1), (0.28, -0.30, 0.24, 0.20, 0.9), (0.42, 0.02, 0.22, 0.25, 0.9),
                   (-0.52, 0.12, 0.27, 0.42, 0.9), (-0.18, 0.45, 0.24, 0.18, 0.7), (0.74, -0.24, 0.11, 0.15, 0.8)))
    grain = 1 + 0.10 * noise(X / 1.8, Y / 1.8, 44)
    ray = np.exp(-(np.hypot(x - 0.08, y - 0.72) / 0.10) ** 2)                 # a bright crater
    face = gradient(np.clip(seas, 0, 1) - 0.4 * ray, (-0.4, seen(253, 250, 240)), (0, seen(238, 232, 214)),
                    (1, seen(166, 164, 172)))
    face = face * (grain * (1 - 0.30 * np.clip(np.hypot(x, y), 0, 1) ** 5))[..., None]
    cover = smooth(0.55, -0.55, from_moon - MOON_RADIUS)[..., None]
    light[:] = light * (1 - cover) + face * cover


def _paint_fuji(light):
    """Long concave slopes, a flat summit, and snow that runs down in streaks.
    The moon lights it from the left."""
    summit_width, slope_width = 9, 62.0
    distance = np.abs(X - FUJI_X)
    on_slope = np.maximum(np.where(X < FUJI_X, distance * 0.92, distance) - summit_width, 0)
    height = np.where(distance < summit_width, 1, np.exp(-on_slope / slope_width) * 1.16 - 0.16)
    uneven = 1.0 * noise(X / 3, 0 * X + 5, 45) + np.where(distance < summit_width, 1.0 * np.sin(X * 0.9) + 0.8, 0)
    ridge = FUJI_TOP + FUJI_HEIGHT * (1 - np.maximum(height, 0)) + uneven
    cover = smooth(-0.5, 0.5, (Y - ridge) * 0.8)

    below_top = np.clip((Y - FUJI_TOP) / FUJI_HEIGHT, 0, 1.2)
    half_width = summit_width + slope_width * np.log(1.16 / np.clip(1.16 - below_top, 0.05, 2))
    across = (X - FUJI_X) / np.maximum(half_width, 6)               # -1 to 1
    streaks = noise(across * 5.5 + 20, below_top * 0.9 + 3, 31)
    fine = noise(across * 12 + 30, below_top * 2.2 + 3, 32)
    gullies = noise(across * 21, below_top * 3.5 + 9, 33)

    towards_moon = np.clip(0.62 - 0.55 * across + 0.75 * fine + 0.40 * gullies, 0.05, 1.3)
    rock = gradient(towards_moon, (0, seen(16, 20, 50)), (1.2, seen(64, 72, 128)))
    snow = gradient(towards_moon, (0, seen(92, 104, 168)), (0.55, seen(178, 186, 224)), (1.1, seen(246, 246, 252)))
    is_snow = smooth(-0.05, 0.05, 0.42 + 0.30 * streaks + 0.26 * fine + 0.16 * gullies - below_top)
    colour = rock + (snow - rock) * is_snow[..., None]
    haze = smooth(0.45, 1.05, below_top)[..., None] * 0.62
    colour = colour * (1 - haze) + seen(78, 80, 146) * haze
    light[:] = light * (1 - cover[..., None]) + colour * cover[..., None]


def _reflect(light, movement=0.0):
    """The lake shows everything upside down, broken by small waves."""
    shore = _far_shore()
    depth = np.clip((Y - SHORE) / (BANK - SHORE), 0, 1.3)
    size = 0.35 + 1.5 * depth                                       # waves get bigger towards us
    waves = noise(X / (17 * size), Y / (1.5 * size), 46) + 0.6 * noise(X / (7 * size), Y / (0.8 * size), 47)
    waves = waves + movement
    mirrored = shore - (Y - shore) * 1.22 + waves * (1.5 + 9 * depth)
    row = np.clip(np.minimum(mirrored, shore - 0.8) * SCALE + ORIGIN_Y, 0, HEIGHT - 1).astype(int)
    column = np.clip(COLUMN + waves * 3 * size, 0, WIDTH - 1).astype(int)
    water = light[row, column] * ((0.50 - 0.16 * depth) * (1 + 0.45 * waves))[..., None].clip(0.08) + seen(6, 9, 26)

    # The path of the moon, and long reflections of the windows
    spread = 3.0 + 13 * depth
    path = np.exp(-((X - MOON_X - 2 * waves) / spread) ** 2) * smooth(0.05, 0.55, waves + 0.10)
    water += seen(236, 226, 196) * (path * (0.9 - 0.25 * depth))[..., None]
    for x, strength in VILLAGE:
        streak = np.exp(-((X - x - 1.6 * waves) / (0.9 + depth)) ** 2 - ((Y - 110) / 7.5) ** 2) * smooth(-0.2, 0.4, waves)
        water += seen(*WINDOW_LIGHT) * (0.75 * strength * streak)[..., None]
    shadow = smooth(5, 0, Y - shore)[..., None] * 0.75              # of the firs
    water = water * (1 - shadow) + seen(8, 11, 26) * shadow
    is_water = smooth(-0.4, 0.4, Y - shore - 0.6)[..., None]
    light = light * (1 - is_water) + water * is_water
    mist = np.exp(-((Y - shore - 1.5) / 3.6) ** 2) * smooth(-0.45, 0.6, noise(X / 38, Y / 4, 48) + 0.4 * noise(X / 13, Y / 2.5, 49))
    return light + (seen(112, 116, 168) - light) * (0.34 * mist)[..., None]


# ------------------------------------------------------------------ the meadow

def _light_on(points, normal):
    """What arrives at some points: from the fire, and from the moon."""
    fire = np.concatenate([camp.WORLD.firelight(*parts) for parts in zip(
        np.array_split(points, 12), np.array_split(normal, 12))])
    moon = camp.WORLD.moonlight(points, normal, np.ones(len(points)))
    return fire, moon


def _to_screen(x, y, z):
    """C64 coordinates of a point in space, and how big things are there."""
    size = EYE_DISTANCE / (EYE_DISTANCE - z)
    return VANISHING_X + x * size, HORIZON - y * size, size


def _paint_meadow(picture):
    size = np.maximum((Y - HORIZON) / -GROUND, 1e-3)                # of things on the ground
    z = EYE_DISTANCE * (1 - 1 / size)
    x = (X - VANISHING_X) / size
    shore = _near_shore()
    cover = smooth(-0.4, 0.5, Y - shore)
    ground = np.where(cover > 0)
    x, z = x[ground], z[ground]
    points = np.stack([x, np.full(len(x), GROUND), z], -1)

    coarse, middle = noise(x / 34, z / 34, 52), noise(x / 11, z / 11, 53)
    fine, grains = noise(x / 3.4, z / 5.0, 54), noise(x / 1.5, z / 3.0, 55)
    slope = 0.45
    normal = np.stack([slope * fine + 0.3 * middle, np.ones(len(x)), slope * grains], -1)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    fire, moon = _light_on(points, normal)

    earth = rgb(112, 80, 52) * (0.72 + 0.45 * fine + 0.45 * grains)[:, None].clip(0.1)
    green = rgb(82, 104, 40) * (0.70 + 0.55 * fine + 0.50 * grains)[:, None].clip(0.1)
    from_fire = np.hypot(x, z)
    growth = smooth(-0.35, 0.30, coarse + 0.6 * middle + 0.4 * fine + smooth(60, 120, from_fire) * 0.45 - 0.25)[:, None]
    colour = earth * (1 - growth) + green * growth
    burnt = smooth(66, 44, from_fire + 8 * middle)[:, None]         # ash and soot around the fire
    wet = smooth(3.2, 0.6, (Y - shore)[ground] + 0.8 * middle)[:, None]                 # mud and pebbles
    colour = colour * (1 - wet) + rgb(96, 84, 78) * (0.65 + 0.7 * grains + 0.5 * fine)[:, None].clip(0.12) * wet
    colour = colour * (1 - burnt) + rgb(46, 38, 34) * (0.8 + 0.5 * grains)[:, None].clip(0.2) * burnt

    lit, still, glow = np.zeros((3,) + X.shape + (3,))
    lit[ground], still[ground] = colour * fire * FIRELIGHT * 1.2, colour * moon
    glow[ground] = black_body((0.55 + 0.35 * middle + 0.3 * fine) * smooth(42, 26, from_fire))
    picture.paint(cover, lit, glow, still)
    foam = np.exp(-((Y - shore + 0.9) / 0.55) ** 2) * smooth(-0.1, 0.5, noise(X / 8, 0 * X + 7, 66))
    picture.still += seen(120, 128, 180) * (0.35 * foam)[..., None]


def _draw_blade(picture, foot, tip, width, lit, still):
    """A thin line that gets narrower towards its tip."""
    points = np.array([foot, tip])
    low = np.floor((points.min(0) - 160) * SCALE + ORIGIN_X - 2).astype(int)[0], int(
        points[:, 1].min() * SCALE + ORIGIN_Y - 2)
    high = int((points[:, 0].max() - 160) * SCALE + ORIGIN_X + 3), int(points[:, 1].max() * SCALE + ORIGIN_Y + 3)
    part = np.s_[max(low[1], 0):min(high[1], HEIGHT), max(low[0], 0):min(high[0], WIDTH)]
    if part[0].start >= part[0].stop or part[1].start >= part[1].stop:
        return
    axis = points[1] - points[0]
    dx, dy = X[part] - foot[0], Y[part] - foot[1]
    share = np.clip((dx * axis[0] + dy * axis[1]) / (axis @ axis), 0, 1)
    distance = np.hypot(dx - share * axis[0], dy - share * axis[1])
    cover = np.clip(width * (1 - 0.6 * share) - distance + 0.45, 0, 1)[..., None]
    bright = (0.45 + 0.85 * share)[..., None]
    picture.lit[part] += (lit * bright - picture.lit[part]) * cover
    picture.still[part] += (still * bright - picture.still[part]) * cover
    picture.glow[part] *= 1 - cover


def _paint_grass(picture, back, front, count, seed):
    """Tufts of grass between two depths, those in the back first."""
    random = np.random.default_rng(seed)
    z = np.sort(random.uniform(back, front, count))
    x = random.uniform(-1, 1, count) * 175 / (EYE_DISTANCE / (EYE_DISTANCE - z))
    rows, columns = _to_screen(x, GROUND, z)[1::-1]
    shore = np.interp(columns, X[0], _near_shore()[0])
    keep = (rows > shore + 0.4) & (np.hypot(x, z) > 66 + 14 * random.random(count)) & (noise(x / 20, z / 20, 56) > -0.18 + 0.2 * random.random(count))
    x, z = x[keep], z[keep]
    middle = np.stack([x, np.full(len(x), GROUND + 4.0), z], -1)
    towards = -middle * (1.0, 0.0, 1.0)
    normal = towards / np.linalg.norm(towards, axis=1, keepdims=True) * 0.8 + (0, 0.6, 0)
    fire, moon = _light_on(middle, normal)
    for number in range(len(x)):
        green = rgb(96, 122, 44) * random.uniform(0.55, 1.35) * (1, 1, random.uniform(0.6, 1.4))
        for _ in range(3):
            tall = random.uniform(3.5, 9.0)
            foot = _to_screen(x[number] + random.uniform(-2, 2), GROUND - 0.5, z[number])
            tip = _to_screen(x[number] + random.uniform(-4.5, 4.5), GROUND + tall, z[number])
            _draw_blade(picture, foot[:2], tip[:2], 0.55 * foot[2], green * fire[number] * FIRELIGHT * 1.1, green * moon[number] * 1.3)


def _paint_reeds(picture):
    """At the shore of the lake, with bulrushes."""
    random = np.random.default_rng(6)
    fire, moon = _light_on(np.array([[80.0, GROUND + 20, -150.0]]), np.array([[-0.6, 0.0, 0.8]]))
    for number in range(46):
        x = 247 + random.normal(0, 13)
        ground = np.interp(x, X[0], _near_shore()[0]) + random.uniform(-2, 4)
        foot = np.array([x, ground])
        tip = np.array([x + random.normal(0, 5), ground - random.uniform(12, 32)])
        green = rgb(104, 124, 50) * random.uniform(0.6, 1.3)
        _draw_blade(picture, foot, tip, 0.75, green * fire[0] * 2.4, green * moon[0] * 2.2)
        if number % 7 == 0:
            brown = rgb(132, 78, 40)
            _draw_blade(picture, tip + (0, 1), tip - (0.3, 6.0), 1.5, brown * fire[0] * 3.2, brown * moon[0] * 2.0)


# ----------------------------------------------------------- owl and leaves

def owl_eyes():
    """The middle of both eyes, in C64 pixels."""
    x, y, z = camp.OWL
    return [_to_screen(x + dx, y + 19.4, z + 7)[:2] for dx in (-3.2, 3.2)]


def _paint_owl_eyes(picture):
    """Closed. animate opens them, with colours of the fire."""
    for x, y in owl_eyes():
        cover = smooth(3.1, 2.2, np.hypot(X - x, (Y - y) * 1.05))
        lid = smooth(0.8, 0.2, np.abs(Y - y - 0.6))[..., None]
        picture.paint(cover, picture.lit * (1 - 0.8 * lid), 0, picture.still * (1 - 0.8 * lid))


def _paint_fox_eyes(picture):
    """Two closed lids that hang down. They are so small that every pixel counts."""
    x, y, z, size = camp.FOX
    for side in (-1, 1):
        across, down, _ = _to_screen(*(np.array((x, y, z)) + size * (np.array(HEAD) + (side * 5.3, 2.2, 7.5))))
        column, row = round((across - 160) * SCALE + ORIGIN_X), round(down * SCALE + ORIGIN_Y)
        for right, below in ((-2, 0), (-1, 1), (0, 1), (1, 0)):
            for layer in (picture.lit, picture.still):
                layer[row + below, column + right] *= 0.02


STARS = (                                                   # those that blink: column and row in the fire area
    (22, 34), (30, 62), (54, 78), (118, 5), (127, 40), (112, 66), (146, 21), (171, 8), (197, 15), (206, 2),
    (166, 27), (92, 58), (212, 28), (100, 34), (76, 66), (134, 58), (234, 14), (152, 2))


def _leaf_colour(random):
    colours, often = zip(*trees.LEAVES)
    colour = colours[random.choice(len(colours), p=np.array(often) / sum(often))]
    return rgb(*colour) * random.uniform(0.75, 1.25)


def _paint_leaf(picture, random, place, lit, still, size=1.0):
    """It has several points."""
    size, turn = size * random.uniform(1.4, 2.4), random.uniform(0, np.pi)
    for angle in (turn, turn + 1.2):
        step = np.array([np.cos(angle), np.sin(angle)]) * size * random.uniform(0.35, 0.75)
        _draw_blade(picture, place - step, place + step, 0.5, lit, still)


def _paint_leaves(picture):
    """Fire lights the thin branches from below, the moon from above."""
    random = np.random.default_rng(21)
    eyes = owl_eyes()

    def free(place):                                                # they must not hide the owl or the moon
        return (min(np.hypot(*(place - eye - (0, 5))) for eye in eyes) > 16
                and np.hypot(place[0] - MOON_X, place[1] - MOON_Y) > MOON_RADIUS + 2)

    for number, start in enumerate(trees.BOUGHS):
        depth = 0.45 + 0.55 * number / len(trees.BOUGHS)            # the last ones are in front
        lines, leaves = trees.bough(random, *start)
        for foot, tip, width in lines:
            if free(tip):
                _draw_blade(picture, foot, tip, width, rgb(120, 78, 54) * 0.6 * depth, rgb(90, 84, 110) * 0.05)
        for place, below in leaves:
            if not free(place):
                continue
            to_fire = np.hypot(place[0] - 160, place[1] - 125)
            from_below = np.clip(0.60 + 0.16 * below + random.normal(0, 0.22), 0.08, 1.4)
            from_above = np.clip(0.60 - 0.16 * below + random.normal(0, 0.22), 0.10, 1.4)
            colour = _leaf_colour(random) * depth
            _paint_leaf(picture, random, place,
                        colour * np.array((1.45, 0.95, 0.45)) * 16000 / (to_fire ** 2 + 5000) * from_below,
                        colour * np.array((0.42, 0.24, 0.24)) * from_above)


def _paint_fallen_leaves(picture):
    """Some lie in the grass, most of them below the trees."""
    random = np.random.default_rng(23)
    x = random.choice((-1, 1), 300) * np.clip(random.normal(118, 36, 300), 0, 175)
    points = np.stack([x, np.full(300, GROUND + 2.0), random.uniform(-150, 105, 300)], -1)
    beside_fox = np.hypot(points[:, 0] - camp.FOX[0], (points[:, 2] - camp.FOX[2]) / 2) > 32 * camp.FOX[3] + 6
    beside_toadstools = np.hypot(points[:, 0] - 81, (points[:, 2] - 35) / 2.5) > 21
    points = points[(np.hypot(points[:, 0], points[:, 2]) > 66) & beside_fox & beside_toadstools]
    for point, fire, moon in zip(points, *_light_on(points, np.tile((0.0, 1.0, 0.0), (len(points), 1)))):
        column, row, size = _to_screen(*point)
        colour = _leaf_colour(random)
        _paint_leaf(picture, random, np.array([column, row]), colour * fire * FIRELIGHT * 1.6, colour * moon * 2, 0.7 * size)


ROCKS = (                                                   # at the water: x, how far below the shore, size
    (57, 0.5, 2.6), (62, 1.2, 1.7), (86, 0.8, 2.2), (92, -1.8, 1.3), (108, 1.0, 3.0), (114, 0.0, 1.8), (121, -2.2, 1.2),
    (211, 0.5, 2.7), (217, -0.8, 1.6), (205, -2.4, 1.2), (270, 0.6, 2.4), (277, 0.2, 1.5))


def _paint_rocks(picture):
    """The fire shines on the side towards us, the moon on their left."""
    for number, (x, below, size) in enumerate(ROCKS):
        y = np.interp(x, X[0], _near_shore()[0]) + below
        across, down = (X - x) / (1.5 * size), (Y - y) / size
        cover = smooth(1.12, 0.80, np.hypot(across, down) + 0.18 * noise(X / 2.2, Y / 2.0, 70 + number)) * smooth(0.75, 0.55, down)
        grain = 1 + 0.5 * noise(X / 1.6, Y / 1.6, 90 + number)
        fire = np.clip(0.45 + 0.35 * across * np.sign(160 - x) + 0.35 * down, 0.05, 1) * grain
        moon = np.clip(0.45 - 0.35 * across - 0.65 * down, 0.05, 1.2) * grain
        picture.paint(cover, rgb(140, 116, 100) * (0.75 * fire)[..., None], 0, rgb(120, 126, 170) * (0.34 * moon)[..., None])


# ------------------------------------------------------------ small movements

def importance():
    """Small things with colours of their own need more attention than the sky."""
    weight = np.ones((HEIGHT, WIDTH))
    weight[(np.abs(X - 160) > 80) & (Y < 75) | (Y < 8)] = 1.6           # leaves
    for x, y, radius_x, radius_y, strength in ((MOON_X, MOON_Y, 18, 18, 2.0), (69, 184, 26, 15, 110.0),
                                               (249, 188, 22, 11, 16.0), (160, 152, 46, 36, 3.0),
                                               (204, 62, 40, 24, 1.6), (160 + camp.OWL[0], 38, 12, 17, 6.0),
                                               (PAGODA_X, 88, 11, 17, 4.0),
                                               (sum(TOWN) / 2, 98, (TOWN[1] - TOWN[0]) / 2 + 2, 8, 4.0)):
        weight[((X - x) / radius_x) ** 2 + ((Y - y) / radius_y) ** 2 < 1] = strength

    # More blues for the upper sky, but not at the cost of the others
    def inside(x, y, radius_x, radius_y):
        return ((X - x) / radius_x) ** 2 + ((Y - y) / radius_y) ** 2 < 1
    limb = (X > 225) & (X < 290) & (Y > 52) & (Y < 76) & ~_sky['open']
    for place, more in ((_sky['open'] & (ROW < 92), 1.8), (inside(69, 184, 26, 15), 4.8),
                        (inside(160 + camp.OWL[0], 38, 12, 17), 3), (limb, 3), (inside(MOON_X, MOON_Y, 17, 17), 6)):
        weight[place] *= more
    return weight * (0.35 + 0.65 * smooth(152, 128, np.abs(X - 160)))


def calmness():
    """See palette.py. The sky needs smooth transitions."""
    return np.where(_sky['open'], SKY_CALMNESS, CALMNESS)


def only_blue():
    """Where dark colours have to be blue."""
    return _sky['open']


def without_red():
    """The fur of the fox: red dots of the leaves and toadstools look bad there."""
    return ((X - 70) / 30) ** 2 + ((Y - 181) / 21) ** 2 < 1


_stars = {}                     # place in the fire area: brightness of the picture there


def _find_stars(picture, solid):
    """Chooses the stars that blink. The second call, after the leaves are painted,
    drops those that are covered now."""
    if _stars:
        for (row, column), light in list(_stars.items()):
            if picture.still[FIRE_Y + row, FIRE_X + column].sum() != light:
                del _stars[row, column]
        return
    for column, row in STARS:
        place = FIRE_Y + row, FIRE_X + column
        if solid.coverage[place] == 0:
            _stars[row, column] = picture.still[place].sum()


def stars():
    """Row and column in the fire area of the stars that blink."""
    return sorted(_stars)


_sky = {}                       # where nothing covers it
_lake = {}                      # what it reflects, how it looks in the picture, where nothing covers it
WAVES = 5                       # how often they rise and fall in the loop


def sky():
    """Where shooting stars can be seen."""
    return _sky['open']


FOX_BACK = 53.0, 166.0          # where it rises most: column and row
BREATHS = 8                     # how many pictures from breathing out to breathing in
RISE = 1.6                      # pixels


def sleeper():
    """Where the fox breathes, and the numbers of the pictures one after the other, each for 80 ms."""
    in_, out = np.linspace(0, 1, 23), np.linspace(1, 0, 27)
    curve = np.concatenate([in_, out, np.zeros(12)])
    steps = np.rint((0.5 - 0.5 * np.cos(np.pi * curve)) * (BREATHS - 1)).astype(int)
    rows, columns = np.where(_rise() > 0.01)
    area = np.zeros(X.shape, bool)
    area[rows.min():rows.max() + 1, columns.min():columns.max() + 1] = True
    return area, steps.tolist()


def _rise():
    """How far every place goes up with the breath, 0 to 1. The head rests on the ground."""
    across, down = X - FOX_BACK[0], Y - FOX_BACK[1]
    return (smooth(-17, -5, across) * smooth(17, 5, across)
            * np.where(down > 0, smooth(21, 2, down), smooth(-9, -2, down)))


def breathe(pictures, breath):
    """All light levels of the picture, with the fox at some point of its breath."""
    row = ROW + _rise() * RISE * breath / (BREATHS - 1)         # what is seen here comes from below
    start = np.floor(row).astype(int)
    t = (row - start)[..., None]
    a, b, c, d = (pictures[:, np.clip(start + step, 0, HEIGHT - 1), COLUMN] for step in (-1, 0, 1, 2))
    return np.clip(b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a))), 0, 1)


def moving_water():
    """Where the reflection of Mount Fuji shimmers. The moon has its glitter."""
    return _lake['open']


def water_change(time):
    """How much brighter the lake is at some time of the loop (0 to 1), compared to the picture."""
    size = 0.35 + 1.5 * np.clip((Y - SHORE) / (BANK - SHORE), 0, 1.3)
    movement = 1.5 * noise3(X / (9 * size) + 32, Y / (1.1 * size) + 32, WAVES * time, 128, 128, WAVES, 67)

    def displayed(light):
        return (1 - np.exp(-1.7 * light[..., 2])) ** (1 / 2.2)

    change = displayed(_reflect(_lake['above'], movement)) - displayed(_lake['still'])
    return np.where(_lake['open'], change, 0)


BLINKS = ((0.31, 0.35), (0.37, 0.40), (0.83, 0.87))        # when the owl shuts its eyes


def animate(levels, time):
    """The owl blinks, and the light of the moon plays on the lake."""
    levels = levels.copy()
    _glitter(levels, time)
    if not any(start <= time < end for start, end in BLINKS):
        x, y = _fire_area(X), _fire_area(Y)
        for eye_x, eye_y in owl_eyes():
            distance = np.hypot(x - eye_x, y - eye_y)
            levels[distance < 2.75] = 5
            levels[distance < 2.1] = 6
            levels[distance < 1.05] = 0
    return levels


def _glitter(levels, time):
    """Short dashes that light up and go out again. Each has its own rhythm."""
    random = np.random.default_rng(9)
    for _ in range(70):
        depth = random.random() ** 0.8
        y = SHORE + 3 + depth * 43
        x = MOON_X + random.normal(0, 0.55) * (3 + 13 * depth)
        if y > np.interp(x, X[0], _near_shore()[0]) - 2:
            continue
        length, cycles, phase = 1 + int(random.integers(1, 4) * (0.5 + depth)), random.integers(3, 7), random.random()
        strength = np.sin(2 * np.pi * (time * cycles + phase))
        if strength < 0.45:
            continue
        row = int(y * SCALE + ORIGIN_Y) - FIRE_Y
        column = int((x - 160) * SCALE + ORIGIN_X) - FIRE_X - length // 2
        here = levels[row, max(column, 0):column + length]
        here[here == 0] = 7


def _fire_area(values):
    return values[FIRE_Y:FIRE_Y + FIRE_HEIGHT, FIRE_X:FIRE_X + FIRE_WIDTH]
