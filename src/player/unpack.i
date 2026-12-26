| ============================================================================
|  Unpacks a frame of the fire to the hidden buffer
| ============================================================================
|  The fire area is 8 longwords wide. A row starts with a word in a table of
|  its own that has two bits per longword:
|       1x      copy the next longword from the data
|       00      all zeros
|       01      all ones
|  The code for a row fits into the cache of the 68020.
| ============================================================================
unpack_frame:
        lea     frame_table(pc),a0
        move.w  frame(a5),d0
        move.l  (a0,d0.w*4),a0                  | the bits
        lea     FIRE_PLANES*FIRE_HEIGHT*2(a0),a1        | the data
        move.w  hidden(a5),d0
        lea     fire_buffers(a5),a2
        move.l  (a2,d0.w*4),a2
        add.l   #FIRE_OFFSET,a2

        moveq   #0,d2
        moveq   #FIRE_PLANES-1,d7
.Lplane:
        move.w  #FIRE_HEIGHT-1,d6
.Lrow:  move.w  (a0)+,d0
        beq     .Lempty
        .rept   8
        add.w   d0,d0
        bcc.s   1f
        move.l  (a1)+,(a2)+
        add.w   d0,d0
        bra.s   2f
1:      add.w   d0,d0
        subx.l  d1,d1                   | 0 or -1
        move.l  d1,(a2)+
2:
        .endr
        lea     BITMAP_BYTES-FIRE_BYTES(a2),a2
        dbra    d6,.Lrow
        bra.s   .Lnext_plane

.Lempty:
        .rept   8
        move.l  d2,(a2)+
        .endr
        lea     BITMAP_BYTES-FIRE_BYTES(a2),a2
        dbra    d6,.Lrow
.Lnext_plane:
        lea     (SCREEN_HEIGHT-FIRE_HEIGHT)*BITMAP_BYTES(a2),a2
        dbra    d7,.Lplane
        rts
