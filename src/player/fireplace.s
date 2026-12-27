| ============================================================================
|  Fireplace for the Amiga 1200: the player
| ============================================================================
|  Needs AGA and a 68020. Assembled with GNU as, see the Makefile.
|
|  The screen has 8 bitplanes. Planes 1-5 hold the picture, which hardly ever
|  changes, planes 6-8 hold the heat of the fire. The palette contains every mix of a
|  colour of the picture and a heat, so the flames are translucent, and there
|  is one palette for every brightness of the room.
|
|  Registers that keep their value everywhere after start-up:
|       a5      variables
|       a6      CUSTOM (or a library base, while the system is running)
| ============================================================================

        .include "hardware.i"
        .include "settings.i"
        .include "variables.i"

        .equ    COLOUR_LIST_SIZE, 8*(1+32+1+32)*4+4     | 8 banks, high and low bits
        .equ    SCREEN_LIST_SIZE, 256
        .equ    CHIP_SIZE, PICTURE_SIZE+2*FIRE_SIZE+LIGHT_LEVELS*COLOUR_LIST_SIZE+2*SCREEN_LIST_SIZE+8

        .text
        .include "startup.i"
        .include "copper.i"

| ----------------------------------------------------------------------------
|  Main loop: unpack the next frame to the hidden buffer, then show it
| ----------------------------------------------------------------------------
main_loop:
        move.w  frame(a5),d0
        addq.w  #1,d0
        cmp.w   #FRAME_COUNT,d0
        blo.s   1f
        moveq   #0,d0
1:      move.w  d0,frame(a5)

        bsr     unpack_frame
        bsr     move_sparks
        .if     STAR_COUNT
        bsr     twinkle
        .endif
        .if     SLEEPER_STEPS
        bsr     breathe
        .endif
        .if     SKY_HEIGHT
        bsr     move_shooting_star
        .endif
        .ifdef  TIMING
        bsr     show_timing
        .endif

        | Wait until the current frame was visible long enough
2:      move.w  fields(a5),d0
        sub.w   shown_at(a5),d0
        cmp.w   pace(a5),d0
        blo.s   2b

        | The copper takes the new list at the start of the next field
        move.w  hidden(a5),d0
        lea     screen_lists(a5),a0
        move.l  (a0,d0.w*4),COP1LC(a6)
        eor.w   #1,d0
        move.w  d0,hidden(a5)

        lea     light_table(pc),a0
        move.w  frame(a5),d1
        move.b  (a0,d1.w),light+1(a5)

        move.w  fields(a5),d0
3:      cmp.w   fields(a5),d0
        beq.s   3b
        move.w  fields(a5),shown_at(a5)
        bsr     next_pace

        tst.b   quit(a5)
        beq     main_loop
        rts

        .include "unpack.i"
        .include "sparks.i"
        .if     STAR_COUNT
        .include "stars.i"
        .endif
        .if     SLEEPER_STEPS
        .include "sleeper.i"
        .endif
        .if     SKY_HEIGHT
        .include "shooting.i"
        .endif
        .include "video.i"
        .include "interrupt.i"
        .include "sound.i"
        .ifdef  TIMING
        .include "timing.i"
        .endif

        .include "common.i"
