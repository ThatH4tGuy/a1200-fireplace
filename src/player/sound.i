| ============================================================================
|  Sound of the fire. a5: variables, a6: CUSTOM
| ============================================================================
        .equ    RUMBLE_VOLUME, 8
        .equ    BED_VOLUME, 6           | up to 15 more
        .equ    SNAP_VOLUME, 18         | up to 62 more, but 64 is the limit

|  Call this 50 times per second. Changes d0, d6, a0-a2.
|  Channel 2 (right) and 3 (left) play quiet crackling with short pauses, and
|  now and then a snap.
crackle:
        lea     crackles(a5),a0
        lea     AUD0+2*0x10(a6),a1
        moveq   #4,d6                   | bit of the channel in DMACON
        bsr.s   play_crackles
        lea     CRACKLE_STATE_SIZE(a0),a0
        lea     0x10(a1),a1
        moveq   #8,d6
        | falls through

| ----------------------------------------------------------------------------
|  Paula needs a pause between two samples: the channel is switched off in one
|  field and on in the next. One field later it is told to go on with silence.
play_crackles:
        move.w  CRACKLE_WAIT(a0),d0
        subq.w  #1,d0
        move.w  d0,CRACKLE_WAIT(a0)
        bmi.s   .Lstart
        bne.s   1f
        move.w  d6,DMACON(a6)           | next time there will be a new one
        rts
1:      move.l  #silence,AUD_LC(a1)
        move.w  #1,AUD_LEN(a1)
        rts

.Lstart:
        bsr     random
        and.w   #7,d0
        bne.s   .Lbed

        | One in 8 is a loud snap, and throws sparks
        move.w  #3,spark_burst(a5)
        bsr     random
        mulu.w  #SNAP_COUNT,d0
        swap    d0
        lea     crackle_table+8*BED_COUNT(pc),a2
        lea     (a2,d0.w*8),a2
        bsr     random                  | the very loud ones are rare
        and.l   #63,d0
        mulu.w  d0,d0
        lsr.w   #6,d0
        add.w   #SNAP_VOLUME,d0
        cmp.w   #64,d0
        bls.s   .Lplay
        moveq   #64,d0
        bra.s   .Lplay

.Lbed:  bsr     random
        mulu.w  #BED_COUNT,d0
        swap    d0
        lea     crackle_table(pc),a2
        lea     (a2,d0.w*8),a2
        bsr     random
        and.w   #15,d0
        addq.w  #BED_VOLUME,d0

.Lplay: tst.b   muted(a5)
        beq.s   2f
        moveq   #0,d0
2:      move.w  d0,AUD_VOL(a1)
        move.l  (a2)+,AUD_LC(a1)
        move.w  (a2)+,AUD_LEN(a1)
        bsr     random
        and.w   #2*CRACKLE_PERIOD_SPREAD-1,d0
        add.w   #CRACKLE_PERIOD-CRACKLE_PERIOD_SPREAD,d0
        move.w  d0,AUD_PER(a1)
        move.w  d6,d0
        or.w    #0x8000,d0
        move.w  d0,DMACON(a6)

        bsr     random                  | the next one comes soon after its end
        and.w   #15,d0
        add.w   (a2)+,d0
        move.w  d0,CRACKLE_WAIT(a0)
        rts

start_sound:
        move.l  #rumble0,AUD0+AUD_LC(a6)
        move.w  #RUMBLE0_WORDS,AUD0+AUD_LEN(a6)
        move.w  #RUMBLE_PERIOD,AUD0+AUD_PER(a6)
        move.l  #rumble1,AUD0+0x10+AUD_LC(a6)
        move.w  #RUMBLE1_WORDS,AUD0+0x10+AUD_LEN(a6)
        move.w  #RUMBLE_PERIOD,AUD0+0x10+AUD_PER(a6)
        move.w  #20,crackles+CRACKLE_WAIT(a5)
        move.w  #45,crackles+CRACKLE_STATE_SIZE+CRACKLE_WAIT(a5)
set_volume:
        moveq   #RUMBLE_VOLUME,d0
        tst.b   muted(a5)
        beq.s   1f
        moveq   #0,d0
        move.w  d0,AUD0+0x20+AUD_VOL(a6)
        move.w  d0,AUD0+0x30+AUD_VOL(a6)
1:      move.w  d0,AUD0+AUD_VOL(a6)
        move.w  d0,AUD0+0x10+AUD_VOL(a6)
        rts

