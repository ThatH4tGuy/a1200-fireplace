"""Writes everything the player needs to the build folder.

    python3 gen.py SCENE BUILD_FOLDER

Also writes preview.png and preview.gif, which show what the Amiga will show.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import campfire
import flames
import inside
import palette
import shimmer
import sound
import sparks
from screen import (BACKGROUND_PLANES, BITMAP_LEFT, BITMAP_WIDTH, FIRE, FIRE_HEIGHT, FIRE_PLANES,
                    FIRE_WIDTH, FIRE_X, FIRE_Y, HEIGHT, LIGHT_LEVELS, WIDTH)

SCENES = {'fireplace': inside, 'campfire': campfire}
FRAMES = 95
CHUNKS = 4                      # memory blocks for the frames; small ones are easier to get
SMOOTHING = ((-2, 1), (-1, 3), (0, 4), (1, 3), (2, 1))      # frame offset, weight


def to_planes(pixels, count):
    """Bitplanes, one after the other."""
    return np.stack([np.packbits((pixels >> plane) & 1, axis=1) for plane in range(count)])


def pack_frame(levels):
    """Two bits per longword, then the longwords that are neither empty nor full.

    1x: take the next longword, 00: all zeros, 01: all ones. See unpack.i.
    """
    longs = to_planes(levels, FIRE_PLANES).reshape(-1, 4)
    ones = (longs == 255).all(1)
    literal = ~ones & (longs != 0).any(1)
    return np.packbits(np.stack([literal, ones], 1).ravel()).tobytes() + longs[literal].tobytes()


def unpack_frame(data):
    """The same as the player does, to check pack_frame."""
    count = FIRE_PLANES * FIRE_HEIGHT * FIRE_WIDTH // 32
    literal, ones = np.unpackbits(np.frombuffer(data, np.uint8, count // 4)).reshape(-1, 2).T
    longs = np.zeros((count, 4), np.uint8)
    longs[ones == 1] = 255
    longs[literal == 1] = np.frombuffer(data, np.uint8, offset=count // 4).reshape(-1, 4)
    planes = np.unpackbits(longs.reshape(FIRE_PLANES, FIRE_HEIGHT, -1), axis=2)
    return sum(planes[plane] << plane for plane in range(FIRE_PLANES))


def light_levels(brightness):
    """The light of the room for every frame. It follows the flames, a little smoothed."""
    smoothed = sum(np.roll(brightness, offset) * weight for offset, weight in SMOOTHING)
    rank = np.argsort(np.argsort(smoothed)) / (len(smoothed) - 1)
    return np.rint(1 + rank * (LIGHT_LEVELS - 3)).astype(np.uint8)


def palette_words(colours):
    """Two words per colour: the high and the low four bits of red, green and blue."""
    colours = colours.astype(int)

    def word(nibbles):
        return nibbles[..., 0] << 8 | nibbles[..., 1] << 4 | nibbles[..., 2]

    return np.stack([word(colours >> 4), word(colours & 15)], -1).astype('>u2').tobytes()


def main():
    name, scene, build = sys.argv[1], SCENES[sys.argv[1]], Path(sys.argv[2])
    build.mkdir(parents=True, exist_ok=True)

    picture, pile = scene.paint()
    pixels, colours = palette.quantise(np.stack(
        [picture.at(level / (LIGHT_LEVELS - 1)) for level in range(LIGHT_LEVELS)]), scene.importance(), scene.CALMNESS,
        scene.without_red())
    moving = scene.moving_water()
    partner = None if moving is None else shimmer.partners(pixels, colours, moving)
    all_colours = palette.full_palette(colours, partner)
    with ProcessPoolExecutor() as executor:
        frames, brightness = zip(*executor.map(
            flames.frame, range(FRAMES), [FRAMES] * FRAMES, [pile] * FRAMES,
            [scene.FLAMES] * FRAMES))
    frames = [scene.animate(frame, number / FRAMES) for number, frame in enumerate(frames)]
    if partner is not None:
        frames = [shimmer.add(frame, pixels[FIRE], colours, partner, scene.water_change(number / FRAMES)[FIRE])
                  for number, frame in enumerate(frames)]
    light = light_levels(np.array(brightness))

    bitmap = np.zeros((HEIGHT, BITMAP_WIDTH), np.uint8)
    bitmap[:, BITMAP_LEFT:BITMAP_LEFT + WIDTH] = pixels
    (build / 'picture.bin').write_bytes(to_planes(bitmap, BACKGROUND_PLANES).tobytes())
    (build / 'palette.bin').write_bytes(palette_words(all_colours))
    (build / 'light.bin').write_bytes(light.tobytes())

    # The frames, in several sections, and a table with their addresses
    source, table, packed_size = [], [], 0
    for chunk, numbers in enumerate(np.array_split(np.arange(FRAMES), CHUNKS)):
        data = b''
        source.append(f'        .section .frames{chunk},"aw"\nframes{chunk}:')
        for number in numbers:
            packed = pack_frame(frames[number])
            assert (unpack_frame(packed) == frames[number]).all()
            table.append(f'        .long   frames{chunk}+{len(data)}')
            data += packed
        (build / f'frames{chunk}.bin').write_bytes(data)
        source.append(f'        .incbin "frames{chunk}.bin"')
        packed_size += len(data)
    source += ['        .text', 'frame_table:'] + table
    (build / 'frames.i').write_text('\n'.join(source) + '\n')

    samples, entries = [], []
    for number, (data, fields) in enumerate(sound.crackles()):
        (build / f'crackle{number}.bin').write_bytes(data)
        samples.append(f'crackle{number}:\n        .incbin "crackle{number}.bin"')
        entries.append(f'        .long   crackle{number}\n        .word   {len(data) // 2}, {fields}')
    for number, length in enumerate(sound.RUMBLE_LENGTHS):
        (build / f'rumble{number}.bin').write_bytes(sound.rumble(length, 21 + number))
        samples.append(f'rumble{number}:\n        .incbin "rumble{number}.bin"')
    (build / 'samples.i').write_text('\n'.join(
        ['        .section .chip,"aw"'] + samples
        + ['        .text', 'crackle_table:'] + entries) + '\n')

    # Stars that the player lets blink: their pixels in a plane
    stars = [((FIRE_Y + row) * BITMAP_WIDTH + BITMAP_LEFT + FIRE_X + column) for row, column in scene.stars()]
    (build / 'stars.bin').write_bytes(np.array(stars, '>u4').tobytes())

    spark_left, spark_spread, spark_row = scene.SPARKS
    settings = dict(
        SCREEN_WIDTH=WIDTH, SCREEN_HEIGHT=HEIGHT, BITMAP_BYTES=BITMAP_WIDTH // 8,
        BITMAP_LEFT=BITMAP_LEFT, PICTURE_PLANES=BACKGROUND_PLANES, FIRE_PLANES=FIRE_PLANES,
        FIRE_X=FIRE_X + BITMAP_LEFT, FIRE_Y=FIRE_Y, FIRE_BYTES=FIRE_WIDTH // 8,
        FIRE_HEIGHT=FIRE_HEIGHT, FRAME_COUNT=FRAMES, LIGHT_LEVELS=LIGHT_LEVELS,
        SPARK_LEFT=spark_left, SPARK_SPREAD=spark_spread, SPARK_ROW=spark_row, STAR_COUNT=len(stars),
        RUMBLE_PERIOD=sound.RUMBLE_PERIOD, CRACKLE_PERIOD=sound.CRACKLE_PERIOD,
        CRACKLE_PERIOD_SPREAD=sound.CRACKLE_PERIOD_SPREAD,
        BED_COUNT=len(sound.BEDS), SNAP_COUNT=len(sound.SNAPS),
        RUMBLE0_WORDS=sound.RUMBLE_LENGTHS[0] // 2, RUMBLE1_WORDS=sound.RUMBLE_LENGTHS[1] // 2)
    (build / 'settings.i').write_text(
        ''.join(f'        .equ    {key}, {value}\n' for key, value in settings.items())
        + f'        .macro  scene_name\n        .ascii  "{name}"\n        .endm\n'
        + f'        .macro  scene_title\n        .ascii  "{name.capitalize()}"\n        .endm\n')

    images = []
    random = np.random.default_rng(2)
    dark = {star: random.integers(FRAMES) for star in scene.stars()}
    for number, (levels, level) in enumerate(zip(sparks.add_sparks(frames, *scene.SPARKS), light)):
        for star, start in dark.items():
            if not start <= number < start + 6:
                levels[star] = 7
        screen = pixels.copy()
        screen[FIRE] |= levels << BACKGROUND_PLANES
        images.append(Image.fromarray(all_colours[level][screen]))
    images[45].save(build / 'preview.png')
    images[0].save(build / 'preview.gif', save_all=True, append_images=images[1:],
                   duration=1000 // flames.FRAMES_PER_SECOND, loop=0)
    print(f'{FRAMES} frames, {packed_size // 1024} KB packed, '
          f'{len(np.unique(pixels))} background colours')


if __name__ == '__main__':
    main()
