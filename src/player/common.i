| ============================================================================
|  Random numbers, and the data that both programs use
| ============================================================================

| ----------------------------------------------------------------------------
|  A random number in d0, changes nothing else
| ----------------------------------------------------------------------------
random:
        move.l  random_seed(a5),d0
        mulu.l  #1664525,d0
        add.l   #1013904223,d0
        move.l  d0,random_seed(a5)
        swap    d0                      | the upper bits are more random
        rts

| ----------------------------------------------------------------------------
|  Data
| ----------------------------------------------------------------------------
light_table:
        .incbin "light.bin"
        .balign 4
        .include "frames.i"
        .include "samples.i"

        .section .chip,"aw"
silence:
        .long   0

        .section .picture,"aw"
picture:
        .incbin "picture.bin"
palette:
        .incbin "palette.bin"
        .if     SLEEPER_STEPS
sleeper:
        .incbin "sleeper.bin"
        .endif
        .if     SKY_HEIGHT
sky:
        .incbin "sky.bin"
        .endif
