| ============================================================================
|  Somebody who breathes in their sleep
| ============================================================================
|  A small part of the picture exists several times, from breathing out to
|  breathing in. It is copied to the visible picture: neighbours differ so
|  little that nobody sees where the beam is.
| ============================================================================
        .equ    FRAMES_PER_STEP, 2

breathe:
        move.w  breath(a5),d0
        addq.w  #1,d0
        cmp.w   #SLEEPER_STEPS*FRAMES_PER_STEP,d0
        blo.s   1f
        moveq   #0,d0
1:      move.w  d0,breath(a5)
        lsr.w   #1,d0
        lea     breath_steps(pc),a0
        moveq   #0,d1
        move.b  (a0,d0.w),d1
        cmp.w   breath_shown(a5),d1
        beq.s   3f
        move.w  d1,breath_shown(a5)

        lea     sleeper,a0
        mulu.w  #SLEEPER_LONGS*4*SLEEPER_HEIGHT*PICTURE_PLANES,d1
        add.l   d1,a0
        move.l  picture_planes(a5),a1
        add.l   #SLEEPER_OFFSET,a1
        moveq   #PICTURE_PLANES-1,d7
.Lsleeper_plane:
        moveq   #SLEEPER_HEIGHT-1,d6
2:      .rept   SLEEPER_LONGS
        move.l  (a0)+,(a1)+
        .endr
        lea     BITMAP_BYTES-SLEEPER_LONGS*4(a1),a1
        dbra    d6,2b
        lea     (SCREEN_HEIGHT-SLEEPER_HEIGHT)*BITMAP_BYTES(a1),a1
        dbra    d7,.Lsleeper_plane
3:      rts

breath_steps:
        .incbin "steps.bin"
        .balign 4
