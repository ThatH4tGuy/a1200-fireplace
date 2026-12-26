| ============================================================================
|  Once per field, 50 or 60 times per second: light of the room, sound and keyboard
| ============================================================================
vertical_blank:
        movem.l d0-d7/a0-a6,-(sp)
        lea     variables,a5
        lea     CUSTOM,a6
        move.w  #0x0020,INTREQ(a6)
        move.w  #0x0020,INTREQ(a6)      | twice, for fast processors
        bsr     count_field
        beq.s   .Lskip

| ----------------------------------------------------------------------------
|  Move the light one step towards the brightness of the frame
        move.w  light_now(a5),d0
        cmp.w   light(a5),d0
        beq.s   2f
        blo.s   1f
        subq.w  #2,d0
1:      addq.w  #1,d0
        move.w  d0,light_now(a5)
2:      mulu.w  #COLOUR_LIST_SIZE,d0
        add.l   colour_lists(a5),d0
        move.l  d0,COP2LC(a6)

| ----------------------------------------------------------------------------
|  Crackles, on channel 2 (right) and 3 (left)
        bsr     crackle
.Lskip:
        bsr     read_keyboard
        movem.l (sp)+,d0-d7/a0-a6
        rte

| ----------------------------------------------------------------------------
read_keyboard:
        btst    #3,CIAA_ICR             | has a key code arrived?
        beq.s   .Lno_key
        move.b  CIAA_KEY,d0
        not.b   d0
        ror.b   #1,d0
        | Tell the keyboard that we got it: hold the line for at least 85 us
        bset    #6,CIAA_CRA
        moveq   #3-1,d2                 | raster lines of 64 us
1:      move.b  VHPOSR(a6),d1
2:      cmp.b   VHPOSR(a6),d1
        beq.s   2b
        dbra    d2,1b
        bclr    #6,CIAA_CRA

        cmp.b   #KEY_Q,d0
        beq.s   2f
        cmp.b   #KEY_F10,d0
        bne.s   3f
2:      st      quit(a5)
3:      cmp.b   #KEY_F9,d0
        bne.s   .Lno_key
        not.b   muted(a5)
        bra     set_volume
.Lno_key:
        rts
