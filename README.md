# Fireplace for the Amiga 1200

A cosy fire for a stock Amiga 1200: AGA, 68020, 2 MB of chip memory, nothing else. It reproduces two scenes of the [C64 fireplace](https://github.com/ThatH4tGuy/c64-fireplace).

**Fireplace:** the screen is the opening of the fireplace.

![Fireplace](docs/inside.gif)

**Campfire:** a mountain lake with Mount Fuji below red maples, a pagoda and a small town on the far shore, an owl and a fox that breathes in its sleep. With some patience, you can see a shooting star.

![Campfire](docs/campfire.gif)

## Running it

To just use it, take the zip of a scene from `release/`: `fireplace.zip` or `campfire.zip`. The `README.txt` inside explains how to start it. The folders `release/fireplace/` and `release/campfire/` hold the same files unpacked. These are the ones of the fireplace; those of the campfire start with `campfire` instead:

| File | Use |
|---|---|
| `fireplace.adf` | disk image, starts by itself |
| `fireplace-wb.adf` | disk with the version for the Workbench and its icon (not bootable) |
| `fireplace` | the first program for the hard disk; start it from a shell |
| `fireplace-wb`, `.info` | the Workbench version for the hard disk; keep the names alike |

| Key | Effect |
|---|---|
| F9 | sound on and off |
| Q or F10 | back to the system |

The version for the Workbench is a guest of the system: it opens a screen of its own, and other programs keep running. Left Amiga + M switches between the fire and the Workbench. It needs about 1.1 MB of memory, 250 KB of it chip memory. If other programs use the sound channels, the fire is silent. If it cannot start, a message says why.

It needs Kickstart 3.0 or newer. On a machine without AGA it ends without doing anything.

**PAL and NTSC:** the same files work on both, the program finds out by itself. On an NTSC Amiga (USA, Japan) it stays at 60 Hz, so every monitor and TV can show it, and the fire burns at the same speed. NTSC has fewer lines, so a bit of the top and bottom of the picture is missing there: 240 of the 272 lines are visible.

## How it works

- **Translucent flames.** The screen has 8 bitplanes. Five hold the picture (32 colours), three hold the heat of the fire (8 levels). The 256 colours of the palette are all mixes of a picture colour and a heat, so bricks shine through the flames. The fire only changes its three planes.
- **Firelight.** There are 16 versions of the palette, from a low to a high fire, each a copper list of its own. Every field the light moves one step towards the brightness of the current flames. The picture is painted at all 16 levels, and its 32 colours are chosen so that they fit at all of them. Towards the edges everything fades to black, and the dark comes closer when the fire is low.
- **Flames.** Simulated on the PC with the formulas of the C64 version: 95 frames, 25 per second. The 68020 unpacks them from a simple format with two bits per longword.
- **Solid things** like the firewood, the grate, stones, trees and animals are modelled in 3D and rendered on the PC with light and shadows from the flames and the coals. Flames burn behind the front logs, and embers glow in the cracks of the charcoal.
- **Moonlight.** The campfire has a second light that does not follow the flames: sky, lake and mountain keep their brightness while the meadow flickers. The owl blinks and the moon glitters on the lake with colours of the fire planes, so they cost no time. The reflection of Mount Fuji moves with the waves: over the colours of the water, the lowest heat of the flames, which nobody would see there, means "show the other colour", so snow turns into water and back. Some stars go out for a moment, at random times that the Amiga chooses.
- **The fox** is there eight times, from breathing out to breathing in: 64 x 33 pixels that are copied into the picture while it sleeps.
- **Shooting stars** are always different, and there is one every 20 to 60 seconds. The colours of the fire would be too warm for them, so they are drawn into the planes of the picture, with a map of the places where the sky is open. Every pixel changes only once per frame, so nothing flickers.
- **Sparks** are calculated on the Amiga and drawn into the fire planes. They never repeat, and a loud snap throws a burst of them.
- **Sound.** Two loops of dark rumble with different lengths, one per side. Above it five beds of quiet crackling and three loud snaps are played at random times, pitches and volumes. Every crackle is a burst of noise of a few milliseconds without any pitch, modelled on measurements of a real fire.
- **Overscan.** 352 x 272 pixels (352 x 240 with NTSC), with 64 bit fetches.
- **NTSC.** 25 frames do not fit evenly into 60 fields, so they are shown for 2, 2, 3, 2 and 3 fields. Everything else that counts fields, like the sound, leaves out every sixth.
- **Two programs.** `fireplace.s` takes over the machine and uses its own copper lists. `workbench.s` asks the system instead: Intuition for a screen, two buffers and the colours, audio.device for the sound channels. Flames, sparks and sound are the same code. That way is slower, so the firelight moves in fewer steps if time gets short.

## Building

| Tool | Used for |
|---|---|
| Python 3 with NumPy and Pillow | the generator |
| `m68k-linux-gnu-as` and `-objcopy` (Debian/Ubuntu: `binutils-m68k-linux-gnu`) | assembler, boot block |
| `xdftool` from [amitools](https://pypi.org/project/amitools/) | the disk image |
| `zip` | the downloads |
| [FS-UAE](https://fs-uae.net/) | only for `make run` |

| Command | Result |
|---|---|
| `make` | programs, disk images and zips in `release/`, previews in `build/` |
| `make run`, `make run SCENE=campfire` | starts a disk image in FS-UAE |
| `make timing` | `timing.adf` and `timing-wb.adf` for every scene in `build/`: a line shows the time the slowest frame took |

## Files

```
src/generator/      Python: makes pictures, flames and sound
  gen.py            the main script, writes everything to build/
  screen.py         sizes and coordinates
  picture.py        the layers of a picture: firelight, glow, moonlight
  solid.py          renders 3D models
  wood.py           models of logs and charcoal
  inside.py         the scene Fireplace; grate.py: its fire
  shimmer.py        moving reflections on water
  campfire.py       the scene Campfire; camp.py, animals.py: its solid things,
                    trees.py: the maples, shore.py: the pagoda and the town
  flames.py         simulates the fire
  palette.py        picks the 32 colours and mixes them with the fire
  sound.py          rumble and crackles
  sparks.py         sparks for the preview pictures
  noise.py          Perlin noise, from the C64 version
src/player/         68020 assembler (GNU syntax)
  fireplace.s       main loop of the version that takes over the machine
  workbench.s       the version for the Workbench
  startup.i         takes over the machine and gives it back
  copper.i          memory layout and copper lists
  unpack.i          unpacks a frame of the fire
  sparks.i          sparks
  stars.i           stars that blink
  shooting.i        shooting stars
  sleeper.i         the fox that breathes
  video.i           PAL and NTSC
  interrupt.i       light, keyboard
  sound.i           rumble and crackles
  common.i          random numbers and data
src/boot.s          the boot block of the disks that start by themselves
src/tools/
  bootblock.py      writes it to a disk image
  elf2hunk.py       turns the object file into an Amiga program
  icon.py           draws the icon
release/            what is published
  fireplace.zip     the contents of fireplace/
  campfire.zip      the contents of campfire/
  fireplace/        README.txt (written by hand), programs and disk images
  campfire/         the same for the campfire
```

## Tested with

All versions of both scenes run on emulated Amiga 1200s: stock machines and ones with a 68040 turbo card, with and without extra memory. Nothing was tested on real hardware yet.

With the free AROS ROMs instead of the original Kickstart, the boot disks work too, but the Workbench version is slower there and can show glitches.

## License

Public domain, as far as the law allows: [CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/). This goes for the code, the pictures, the sound and the finished programs. Copy, change, share and sell them as you like. You do not have to ask or to give credit. There is no warranty.

## AI Disclaimer

This repository contains code and art that were created with the help of AI tools.
