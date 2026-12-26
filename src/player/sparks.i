| ============================================================================
|  Sparks: small hot dots in the planes of the fire
| ============================================================================
|  They are drawn over a freshly unpacked frame, so nobody has to erase them.
| ============================================================================
        .equ    BIRTH_Y, FIRE_Y+SPARK_ROW       | at the upper edge of the logs
        .equ    TOP_Y, FIRE_Y+3

move_sparks:
        lea     sparks(a5),a0
        move.w  hidden(a5),d0
        lea     fire_buffers(a5),a1
        move.l  (a1,d0.w*4),a1
        lea     PLANE_SIZE(a1),a2
        lea     PLANE_SIZE(a2),a3
        moveq   #63,d6                  | chance of a birth: 1 in 64
        tst.w   spark_burst(a5)
        beq.s   1f
        subq.w  #1,spark_burst(a5)
        moveq   #7,d6                   | 1 in 8 after a loud crackle
1:      moveq   #SPARK_COUNT-1,d7
.Lspark:
        tst.w   SPARK_LIFE(a0)
        bne.s   .Lflying
        bsr     random
        and.w   d6,d0
        bne     .Lnext_spark

        | A new one
        bsr     random
        and.l   #SPARK_SPREAD-1,d0
        add.l   #FIRE_X+SPARK_LEFT,d0
        swap    d0
        move.l  d0,SPARK_X(a0)
        move.l  #BIRTH_Y<<16,SPARK_Y(a0)
        bsr     random
        ext.l   d0                      | up to half a pixel to either side
        move.l  d0,SPARK_SPEED_X(a0)
        bsr     random
        and.l   #0xffff,d0
        add.l   #0x14000,d0             | 1.25 to 2.25 pixels up
        neg.l   d0
        move.l  d0,SPARK_SPEED_Y(a0)
        bsr     random
        and.w   #31,d0
        add.w   #36,d0
        move.w  d0,SPARK_LIFE(a0)
.Lflying:
        subq.w  #1,SPARK_LIFE(a0)
        bsr     random                  | hot air is restless
        ext.l   d0
        asr.l   #1,d0
        add.l   SPARK_SPEED_X(a0),d0
        move.l  d0,d1
        asr.l   #4,d1
        sub.l   d1,d0
        move.l  d0,SPARK_SPEED_X(a0)
        add.l   d0,SPARK_X(a0)
        move.l  SPARK_SPEED_Y(a0),d0
        add.l   d0,SPARK_Y(a0)

        moveq   #0,d2
        move.w  SPARK_Y(a0),d2
        move.w  SPARK_X(a0),d3
        cmp.w   #TOP_Y,d2
        blo.s   .Ldies
        cmp.w   #FIRE_X+2,d3
        blo.s   .Ldies
        cmp.w   #FIRE_X+FIRE_BYTES*8-3,d3
        blo.s   .Ldraw
.Ldies: clr.w   SPARK_LIFE(a0)
        bra.s   .Lnext_spark

.Ldraw: mulu.w  #BITMAP_BYTES*8,d2      | the number of the pixel in the plane
        ext.l   d3
        add.l   d3,d2
        moveq   #-1,d4
        moveq   #0,d5
        move.l  d2,d3
        add.l   #BITMAP_BYTES*8,d3      | the same place one line below
        cmp.w   #30,SPARK_LIFE(a0)
        bhs.s   .Lyoung
        cmp.w   #14,SPARK_LIFE(a0)
        bhs.s   .Lolder
        bfins   d5,(a1){d2:2}           | heat 4: red, 2 x 1 pixels
        bfins   d5,(a2){d2:2}
        bfins   d4,(a3){d2:2}
        bra.s   .Lnext_spark
.Lolder:
        bfins   d4,(a1){d2:2}           | heat 5: orange, 2 x 2 pixels
        bfins   d5,(a2){d2:2}
        bfins   d4,(a3){d2:2}
        bfins   d4,(a1){d3:2}
        bfins   d5,(a2){d3:2}
        bfins   d4,(a3){d3:2}
        bra.s   .Lnext_spark
.Lyoung:
        bfins   d4,(a1){d2:2}           | heat 7: nearly white, 2 x 2 pixels
        bfins   d4,(a2){d2:2}
        bfins   d4,(a3){d2:2}
        bfins   d4,(a1){d3:2}
        bfins   d4,(a2){d3:2}
        bfins   d4,(a3){d3:2}
.Lnext_spark:
        lea     SPARK_SIZE(a0),a0
        dbra    d7,.Lspark
        rts
