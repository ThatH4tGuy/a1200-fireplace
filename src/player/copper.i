| ============================================================================
|  Divides the chip memory, and builds the copper lists
| ============================================================================
|  Two lists per field: the screen list belongs to a fire buffer, and then
|  jumps to the colour list, which belongs to a brightness of the room. Both
|  are finished long before the first visible line.
| ============================================================================
prepare_memory:
        move.l  chip_memory(a5),d0
        addq.l  #7,d0
        and.w   #0xfff8,d0              | AGA wants bitplanes at multiples of 8
        move.l  d0,picture_planes(a5)
        add.l   #PICTURE_SIZE,d0
        move.l  d0,fire_buffers(a5)
        add.l   #FIRE_SIZE,d0
        move.l  d0,fire_buffers+4(a5)
        add.l   #FIRE_SIZE,d0
        move.l  d0,screen_lists(a5)
        add.l   #SCREEN_LIST_SIZE,d0
        move.l  d0,screen_lists+4(a5)
        add.l   #SCREEN_LIST_SIZE,d0
        move.l  d0,colour_lists(a5)

        tst.b   ntsc(a5)
        beq.s   1f
        move.b  #NTSC_FIRST_LINE,display_start
        move.b  #(NTSC_FIRST_LINE+NTSC_HEIGHT)&255,display_stop
1:
        lea     picture,a0
        move.l  picture_planes(a5),a1
        move.w  #PICTURE_SIZE/4-1,d0
1:      move.l  (a0)+,(a1)+
        dbra    d0,1b

        move.l  screen_lists(a5),a1
        move.l  fire_buffers(a5),d2
        bsr.s   build_screen_list
        move.l  screen_lists+4(a5),a1
        move.l  fire_buffers+4(a5),d2
        bsr.s   build_screen_list
        | falls through

| One copper list for every brightness: all 256 colours, 24 bits each
build_colour_lists:
        lea     palette,a0
        move.l  colour_lists(a5),a1
        moveq   #LIGHT_LEVELS-1,d7
.Llevel:
        moveq   #0,d6                   | bank of 32 colours, in bits 13-15
.Lbank: moveq   #0,d5                   | first the high bits, then the low ones
.Lhalf: move.w  #BPLCON3,(a1)+
        move.w  d6,d0
        tst.w   d5
        beq.s   1f
        or.w    #0x0200,d0
1:      move.w  d0,(a1)+
        move.w  #COLOR00,d1
        lea     (a0,d5.w),a2
        moveq   #32-1,d2
2:      move.w  d1,(a1)+
        move.w  (a2),(a1)+
        addq.l  #4,a2
        addq.w  #2,d1
        dbra    d2,2b
        addq.w  #2,d5
        cmp.w   #4,d5
        bne.s   .Lhalf
        lea     32*4(a0),a0
        add.w   #0x2000,d6
        bne.s   .Lbank                  | 0 again after 8 banks
        move.l  #0xfffffffe,(a1)+
        dbra    d7,.Llevel
        rts

| a1: where to, d2: the fire buffer
build_screen_list:
        lea     screen_settings(pc),a0
        moveq   #(screen_settings_end-screen_settings)/4-1,d0
1:      move.l  (a0)+,(a1)+
        dbra    d0,1b

        move.w  #BPL1PT,d1
        move.l  picture_planes(a5),d0
        moveq   #PICTURE_PLANES-1,d3
        bsr.s   .Lpointers
        move.l  d2,d0
        moveq   #FIRE_PLANES-1,d3
        bsr.s   .Lpointers
        move.w  #COPJMP2,(a1)+
        clr.w   (a1)+
        rts

.Lpointers:
        tst.b   ntsc(a5)
        beq.s   1f
        add.l   #NTSC_CROP*BITMAP_BYTES,d0
1:      swap    d0
        move.w  d1,(a1)+
        move.w  d0,(a1)+
        addq.w  #2,d1
        swap    d0
        move.w  d1,(a1)+
        move.w  d0,(a1)+
        addq.w  #2,d1
        add.l   #PLANE_SIZE,d0
        dbra    d3,1b
        rts

        .equ    FIRST_LINE, 172-SCREEN_HEIGHT/2         | 172 is the middle of a PAL screen
        .equ    LAST_LINE, FIRST_LINE+SCREEN_HEIGHT
        .equ    NTSC_FIRST_LINE, 22             | the last one is 261
        .equ    LEFT_EDGE, 0x81+160-SCREEN_WIDTH/2
        .equ    RIGHT_EDGE, LEFT_EDGE+SCREEN_WIDTH

|  The bitmap is fetched from 64 pixels left of a normal screen (0x81), and
|  then moved right by 48 pixels. That puts its first column at LEFT_EDGE.
screen_settings:
        .word   FMODE, 0x0003                           | fetch 64 bits at a time
        .word   BPLCON0, 0x0211                         | 8 planes, lowres
        .word   BPLCON1, 0xcc00                         | 48 pixels to the right
        .word   BPLCON2, 0x0000
        .word   BPLCON3, 0x0000
        .word   BPLCON4, 0x0000
        .word   BPL1MOD, 0
        .word   BPL2MOD, 0
        .word   DDFSTRT, 0x0018
        .word   DDFSTOP, 0x00b8
        .word   DIWSTRT
display_start:
        .word   (FIRST_LINE<<8)+LEFT_EDGE
        .word   DIWSTOP
display_stop:
        .word   ((LAST_LINE&255)<<8)+(RIGHT_EDGE&255)
        .word   DIWHIGH, 0x2100
screen_settings_end:
