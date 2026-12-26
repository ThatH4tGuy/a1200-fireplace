| ============================================================================
|  Timing build: a line at the top of the fire shows how long a frame takes
| ============================================================================
|  One pixel for 4 raster lines. The line has the length of the slowest frame
|  so far; 156 pixels are the limit for 25 frames per second (131 with NTSC).
| ============================================================================
show_timing:
        cmp.w   #100,fields(a5)                 | the first frame starts too late
        blo.s   3f
        move.l  4(a6),d0
        lsr.l   #8,d0
        and.w   #0x1ff,d0
        move.w  fields(a5),d1
        sub.w   shown_at(a5),d1
        tst.b   ntsc(a5)
        beq.s   4f
        mulu.w  #263,d1
        bra.s   5f
4:      mulu.w  #313,d1
5:        add.w   d1,d0
        lsr.w   #2,d0
        cmp.w   longest_time(a5),d0
        bls.s   1f
        move.w  d0,longest_time(a5)
1:      move.w  longest_time(a5),d0
        subq.w  #1,d0
        bmi.s   3f
        move.w  hidden(a5),d1
        lea     fire_buffers(a5),a0
        move.l  (a0,d1.w*4),a0
        add.l   #FIRE_OFFSET+2*PLANE_SIZE,a0    | heat 4
        moveq   #0,d1
2:      bfset   (a0){d1:1}
        addq.l  #1,d1
        dbra    d0,2b
3:      rts
