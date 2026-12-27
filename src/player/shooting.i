| ============================================================================
|  Now and then a shooting star, always a different one
| ============================================================================
|  It is drawn into the visible picture, because the colours of the fire are
|  too warm for it. Its way is a line of pixels with numbers, 0 is where it lit
|  up. Every frame goes from the old end of the tail to the new head and writes
|  every pixel only once, so nothing flickers: behind the tail the picture comes
|  back, the tail gets darker, and the head is new.
| ============================================================================
move_shooting_star:
        lea     shooting_star(a5),a0
        tst.w   SHOOT_LIFE(a0)
        bne     .Lflies
        subq.w  #1,SHOOT_WAIT(a0)
        beq.s   .Lnew_star
        bpl.s   1f
        bsr     random                  | 20 to 61 seconds
        and.w   #1023,d0
        add.w   #500,d0
        move.w  d0,SHOOT_WAIT(a0)
1:      rts

.Lnew_star:
        moveq   #8,d1
        bsr     random_below
        add.w   #9,d0
        move.w  d0,SHOOT_LIFE(a0)
        clr.w   SHOOT_AGE(a0)
        clr.w   SHOOT_OLD_TAIL(a0)
        moveq   #4,d1
        bsr     random_below
        addq.w  #6,d0
        move.w  d0,SHOOT_SPEED(a0)
        move.w  d0,d2
        moveq   #4,d1
        bsr     random_below
        addq.w  #5,d0
        mulu.w  d0,d2
        move.w  d2,SHOOT_LENGTH(a0)
        moveq   #0,d0
        bsr     random
        and.l   #0xffff,d0
        lsr.l   #2,d0
        add.l   #0x3000,d0              | 0.19 to 0.44 lines
        move.l  d0,SHOOT_SLOPE(a0)
        move.w  #SCREEN_HEIGHT*18/100,d1
        bsr     random_below
        add.w   #SCREEN_HEIGHT*6/100,d0
        move.w  d0,SHOOT_Y(a0)
        move.w  #SCREEN_WIDTH*40/100,d1
        bsr     random_below
        add.w   #SCREEN_WIDTH*15/100,d0
        move.w  #1,SHOOT_STEP(a0)
        bsr     flip_coin
        beq.s   2f
        neg.w   SHOOT_STEP(a0)          | to the left: everything is mirrored
        neg.w   d0
        add.w   #SCREEN_WIDTH-1,d0
2:      move.w  d0,SHOOT_X(a0)

        move.w  d2,d0                   | 12, 40 and 70 % of the tail
        mulu.w  #0x1eb8,d0
        swap    d0
        move.w  d0,SHOOT_ENDS(a0)
        move.w  d2,d0
        mulu.w  #0x6666,d0
        swap    d0
        move.w  d0,SHOOT_ENDS+2(a0)
        move.w  d2,d0
        mulu.w  #0xb333,d0
        swap    d0
        move.w  d0,SHOOT_ENDS+4(a0)

.Lflies:
        addq.w  #1,SHOOT_AGE(a0)
        move.w  SHOOT_AGE(a0),d6
        mulu.w  SHOOT_SPEED(a0),d6      | the head, if it still shines
        move.w  SHOOT_LIFE(a0),d7
        mulu.w  SHOOT_SPEED(a0),d7      | the end of the way
        move.w  d6,d5
        sub.w   SHOOT_LENGTH(a0),d5     | the end of the tail
        bpl.s   3f
        moveq   #0,d5
3:      cmp.w   d7,d6
        bhi.s   4f
        move.w  d6,d7                   | the first pixel that is not drawn
4:      cmp.w   d7,d5
        blo.s   5f
        move.w  d7,d5                   | the last frame: everything comes back
        clr.w   SHOOT_LIFE(a0)
5:
        | d4: number of the pixel, d5: end of the tail, d6: head, d7: end of the loop
        move.w  SHOOT_OLD_TAIL(a0),d4
        move.w  d5,SHOOT_OLD_TAIL(a0)
        cmp.w   d7,d4
        bhs     .Lshoot_done
        move.w  SHOOT_STEP(a0),d3
        muls.w  d4,d3
        add.w   SHOOT_X(a0),d3          | d3: column
        move.w  d4,d1
        ext.l   d1
        mulu.l  SHOOT_SLOPE(a0),d1
        move.l  d1,a4                   | a4: line, 16.16
        moveq   #0,d0
        move.w  SHOOT_Y(a0),d0
        swap    d0
        add.l   d0,a4

        lea     picture,a3
        move.l  picture_planes(a5),a1
        lea     sky,a2
.Lshoot_pixel:
        cmp.w   #SCREEN_WIDTH,d3        | also if it is negative
        bhs     .Lnext_pixel
        move.l  a4,d2
        swap    d2
        cmp.w   #SKY_HEIGHT,d2
        bhs     .Lshoot_done            | it only goes down
        mulu.w  #BITMAP_BYTES*8,d2
        moveq   #0,d0
        move.w  d3,d0
        add.l   d0,d2                   | the number of the pixel in the plane
        bftst   (a2){d2:1}
        beq.s   .Lnext_pixel

        cmp.w   d5,d4
        blo.s   .Lrestore
        move.w  d6,d0
        sub.w   d4,d0                   | how far behind the head
        lea     tail_colours(pc),a0
        cmp.w   shooting_star+SHOOT_ENDS(a5),d0
        bls.s   6f
        addq.l  #1,a0
        cmp.w   shooting_star+SHOOT_ENDS+2(a5),d0
        bls.s   6f
        addq.l  #1,a0
        cmp.w   shooting_star+SHOOT_ENDS+4(a5),d0
        bls.s   6f
        addq.l  #1,a0
6:      moveq   #0,d0
        move.b  (a0),d0
        move.l  a1,a0
        moveq   #PICTURE_PLANES-1,d1
7:      bfins   d0,(a0){d2:1}
        lsr.w   #1,d0
        lea     PLANE_SIZE(a0),a0
        dbra    d1,7b
        bra.s   .Lnext_pixel

.Lrestore:
        move.l  a3,-(sp)
        move.l  a1,a0
        moveq   #PICTURE_PLANES-1,d1
8:      bfextu  (a3){d2:1},d0
        bfins   d0,(a0){d2:1}
        lea     PLANE_SIZE(a3),a3
        lea     PLANE_SIZE(a0),a0
        dbra    d1,8b
        move.l  (sp)+,a3

.Lnext_pixel:
        add.w   shooting_star+SHOOT_STEP(a5),d3
        add.l   shooting_star+SHOOT_SLOPE(a5),a4
        addq.w  #1,d4
        cmp.w   d7,d4
        blo     .Lshoot_pixel
.Lshoot_done:
        rts

| A random number from 0 to d1-1 in d0. Changes d1.
random_below:
        bsr     random
        mulu.w  d0,d1
        swap    d1
        moveq   #0,d0
        move.w  d1,d0
        rts

| Says "eq" in half of all cases, changes nothing else
flip_coin:
        move.l  d0,-(sp)
        bsr     random
        and.w   #0x100,d0
        movem.l (sp)+,d0                | keeps the flags
        rts

tail_colours:
        .incbin "tail.bin"
        .balign 4
