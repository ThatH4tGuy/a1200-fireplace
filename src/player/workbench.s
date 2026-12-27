| ============================================================================
|  Fireplace for the Amiga 1200: the version for the Workbench
| ============================================================================
|  Shows the same fire as fireplace.s, but as a guest of the system: with a
|  screen and a window from Intuition, and with multitasking. It costs a bit
|  of speed, so the light of the room changes less often if time gets short.
|
|  Registers that keep their value everywhere: a5 (variables). a6 is the base
|  of a library here, and CUSTOM only where it is said so.
| ============================================================================

        .include "hardware.i"
        .include "settings.i"
        .include "variables.i"

        .equ    BITMAP_STRUCT, 40
        .equ    CHIP_SIZE, PICTURE_SIZE+2*FIRE_SIZE+8
        .equ    COLOUR_TABLE_SIZE, 4+COLOUR_COUNT*12+4
        .equ    TABLES_SIZE, LIGHT_LEVELS*COLOUR_TABLE_SIZE

        .equ    AddIntServer, -168
        .equ    RemIntServer, -174
        .equ    OpenDevice, -444
        .equ    CloseDevice, -450
        .equ    CreateMsgPort, -666
        .equ    DeleteMsgPort, -672
        .equ    LoadRGB32, -882
        .equ    SetChipRev, -888
        .equ    MakeScreen, -378
        .equ    RemakeDisplay, -384
        .equ    RethinkDisplay, -390
        .equ    GB_CHIPREVBITS, 236     | in GfxBase
        .equ    CHIPREV_AA, 0x0c        | AGA versions of Alice and Lisa
        .equ    AvailMem, -216
        .equ    EasyRequestArgs, -588
        .equ    MEMF_CHIP, 2
        .equ    MEMF_LARGEST_CHIP, 0x20002
        .equ    CloseScreen, -66
        .equ    CloseWindow, -72
        .equ    ScreenToFront, -252
        .equ    SetPointer, -270
        .equ    OpenWindowTagList, -606
        .equ    OpenScreenTagList, -612
        .equ    AllocScreenBuffer, -768
        .equ    FreeScreenBuffer, -774
        .equ    ChangeScreenBuffer, -780
        .equ    IB_FIRSTSCREEN, 60      | in IntuitionBase
        .equ    SC_TOPEDGE, 10          | in the screen
        .equ    SC_VIEWPORT, 44
        .equ    SC_RASINFO, 44+36       | in its view port
        .equ    SC_BITMAP, 84+4         | in its rast port
        .equ    RI_BITMAP, 4
        .equ    WD_USERPORT, 86         | in the window
        .equ    SB_DBUFINFO, 4          | in the screen buffer
        .equ    SAFE_REPLYPORT, 22      | in its DBufInfo, in dbi_SafeMessage
        .equ    IM_CLASS, 20            | in the message
        .equ    IM_CODE, 24
        .equ    IDCMP_RAWKEY, 0x400
        .equ    MEMF_ANY, 0
        .equ    TAG_IGNORE, 1

        .text
| ----------------------------------------------------------------------------
|  Start. Everything that was opened is closed at the end, in reverse order.
| ----------------------------------------------------------------------------
start:
        lea     variables,a5
        move.l  4.w,a6
        move.l  a6,exec_base(a5)
        moveq   #20,d7                  | return code if anything is missing
        sub.l   a1,a1
        jsr     FindTask(a6)
        move.l  d0,a4
        tst.l   PR_CLI(a4)
        bne.s   1f
        lea     PR_MSGPORT(a4),a0
        jsr     WaitPort(a6)
        lea     PR_MSGPORT(a4),a0
        jsr     GetMsg(a6)
        move.l  d0,wb_message(a5)
1:
        lea     intuition_name(pc),a1
        moveq   #37,d0
        jsr     OpenLibrary(a6)
        move.l  d0,intuition_base(a5)
        beq     .Lend
        move.l  #text_kickstart,problem(a5)
        lea     graphics_name(pc),a1
        moveq   #39,d0
        jsr     OpenLibrary(a6)
        move.l  d0,gfx_base(a5)
        beq     .Lend
        move.l  #text_machine,problem(a5)
        btst    #1,ATTN_FLAGS+1(a6)     | 68020 or better
        beq     .Lend
        move.w  CUSTOM+LISAID,d0
        cmp.b   #0xf8,d0                | AGA
        bne     .Lend

        | The system does not use AGA before SetPatch was started. If that is
        | missing, do the same here, and let it set up all screens again.
        move.l  gfx_base(a5),a6
        moveq   #CHIPREV_AA,d0
        and.b   GB_CHIPREVBITS(a6),d0
        cmp.b   #CHIPREV_AA,d0
        beq.s   2f
        move.b  GB_CHIPREVBITS(a6),old_chip_rev+3(a5)
        st      aga_enabled(a5)
        moveq   #-1,d0                  | the best that the chips can do
        bsr     set_chip_rev
2:
        move.l  exec_base(a5),a6
        move.l  #text_memory,problem(a5)
        move.l  #CHIP_SIZE,d0
        move.l  #MEMF_CHIP_CLEAR,d1
        jsr     AllocMem(a6)
        move.l  d0,chip_memory(a5)
        beq     .Lend
        move.l  #TABLES_SIZE,d0
        moveq   #MEMF_ANY,d1
        jsr     AllocMem(a6)
        move.l  d0,colour_tables(a5)
        beq     .Lend

        move.l  #0x1200cafe,random_seed(a5)
        bsr     detect_video
        bsr     prepare_bitmaps
        bsr     prepare_colours
        bsr     open_display
        tst.l   d0
        beq     .Lend
        bsr     open_sound              | goes on without if others are using it

        move.l  exec_base(a5),a6
        moveq   #5,d0                   | vertical blank
        lea     interrupt_server,a1
        jsr     AddIntServer(a6)
        st      interrupt_on(a5)

        bsr     main_loop
        moveq   #0,d7
.Lend:  tst.l   d7
        beq.s   1f
        bsr     measure_memory
1:      bsr     close_all
        tst.l   d7
        beq.s   2f
        bsr     show_problem
2:      bsr     close_libraries

        move.l  exec_base(a5),a6
        move.l  wb_message(a5),d0
        beq.s   1f
        jsr     Forbid(a6)              | until the program is really gone
        move.l  wb_message(a5),a1
        jsr     ReplyMsg(a6)
1:      move.l  d7,d0
        rts

| ----------------------------------------------------------------------------
|  Tell the user why the fire does not burn
| ----------------------------------------------------------------------------
measure_memory:
        move.l  exec_base(a5),a6
        lea     details(a5),a2
        move.l  problem(a5),(a2)+
        move.l  screen_error,(a2)+
        moveq   #MEMF_ANY,d1
        bsr.s   1f
        moveq   #MEMF_CHIP,d1
        bsr.s   1f
        move.l  #MEMF_LARGEST_CHIP,d1
1:      jsr     AvailMem(a6)
        moveq   #10,d1
        lsr.l   d1,d0                   | KB
        move.l  d0,(a2)+
        rts

set_chip_rev:
        move.l  gfx_base(a5),a6
        jsr     SetChipRev(a6)
        move.l  intuition_base(a5),a6
        jmp     RemakeDisplay(a6)

show_problem:
        tst.l   problem(a5)
        beq.s   1f
        move.l  intuition_base(a5),a6
        sub.l   a0,a0
        lea     requester,a1
        sub.l   a2,a2
        lea     details(a5),a3
        jsr     EasyRequestArgs(a6)
1:      rts

| ----------------------------------------------------------------------------
|  Main loop
| ----------------------------------------------------------------------------
main_loop:
        bsr     read_messages
        tst.b   quit(a5)
        bne     .Lquit

        move.w  frame(a5),d0
        addq.w  #1,d0
        cmp.w   #FRAME_COUNT,d0
        blo.s   2f
        moveq   #0,d0
2:      move.w  d0,frame(a5)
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
        lea     CUSTOM,a6
        bsr     show_timing
        .endif

        | Wait until the current frame was visible long enough
        clr.w   late(a5)
3:      move.w  fields(a5),d0
        sub.w   shown_at(a5),d0
        cmp.w   pace(a5),d0
        beq.s   5f
        bhi.s   4f
        bsr     wait_field
        bra.s   3b
4:      move.w  #1,late(a5)
5:
        | Rest while another screen covers the fire. This comes right before the
        | buffers change, so that they do not change while screens are moved.
        move.l  intuition_base(a5),a0
        move.l  IB_FIRSTSCREEN(a0),a0
        cmp.l   screen(a5),a0
        beq.s   8f
        tst.w   SC_TOPEDGE(a0)
        bgt.s   8f                      | pulled down: the fire is visible above it
        bsr     read_messages
        tst.b   quit(a5)
        bne.s   .Lquit
        bsr     wait_field
        bra.s   5b
8:
        move.w  hidden(a5),d0
        bsr     show_buffer
        tst.l   d0                      | not possible right now, try again
        bne.s   6f
        bsr     wait_field
        bra.s   5b
6:      eor.w   #1,hidden(a5)
        bsr.s   wait_until_safe
        move.w  fields(a5),shown_at(a5)
        bsr     next_pace

        | If there is no time to lose, the light changes only every fourth frame
        tst.w   late(a5)
        beq.s   7f
        move.w  frame(a5),d0
        and.w   #3,d0
        bne     main_loop
7:      bsr.s   change_light
        bra     main_loop

.Lquit: rts

| Show buffer d0 (0 or 1). Returns 0 in d0 if that is not possible right now.
show_buffer:
        move.l  intuition_base(a5),a6
        move.l  screen(a5),a0
        tst.l   screen_buffers+4(a5)
        beq.s   1f
        move.l  screen_buffers(a5,d0.w*4),a1
        jmp     ChangeScreenBuffer(a6)

        | There are no screen buffers. This is how it was done before
        | Kickstart 3.0: exchange the bitmap and let it set up the screen again.
1:      move.l  bitmap_pointers(a5,d0.w*4),a1
        move.l  a1,SC_BITMAP(a0)
        move.l  SC_RASINFO(a0),a2
        move.l  a1,RI_BITMAP(a2)
        jsr     MakeScreen(a6)
        jsr     RethinkDisplay(a6)
        moveq   #1,d0
        rts

| The system sends a message when the old buffer is not visible any more. Do not
| wait for ever, it might not come if another screen has just covered the fire.
wait_until_safe:
        tst.l   screen_buffers+4(a5)
        beq.s   wait_field
        moveq   #10-1,d2
1:      bsr.s   wait_field
        move.l  exec_base(a5),a6
        move.l  safe_port(a5),a0
        jsr     GetMsg(a6)
        tst.l   d0
        dbne    d2,1b
        rts

wait_field:
        move.l  gfx_base(a5),a6
        jmp     WaitTOF(a6)

| Move the light one step towards the brightness of the frame
change_light:
        lea     light_table,a0
        move.w  frame(a5),d1
        moveq   #0,d0
        move.b  (a0,d1.w),d0
        move.w  light_now(a5),d1
        cmp.w   d0,d1
        beq.s   2f
        blo.s   1f
        subq.w  #2,d1
1:      addq.w  #1,d1
        move.w  d1,light_now(a5)
        | falls through
load_colours:
        move.w  light_now(a5),d0
        mulu.w  #COLOUR_TABLE_SIZE,d0
        move.l  colour_tables(a5),a1
        add.l   d0,a1
        move.l  screen(a5),a0
        lea     SC_VIEWPORT(a0),a0
        move.l  gfx_base(a5),a6
        jsr     LoadRGB32(a6)
2:      rts

read_messages:
        move.l  exec_base(a5),a6
1:      move.l  window(a5),a0
        move.l  WD_USERPORT(a0),a0
        jsr     GetMsg(a6)
        tst.l   d0
        beq.s   4f
        move.l  d0,a1
        move.l  IM_CLASS(a1),d2
        move.w  IM_CODE(a1),d3
        jsr     ReplyMsg(a6)
        cmp.l   #IDCMP_RAWKEY,d2
        bne.s   1b
        cmp.w   #KEY_Q,d3
        beq.s   2f
        cmp.w   #KEY_F10,d3
        bne.s   3f
2:      st      quit(a5)
3:      cmp.w   #KEY_F9,d3
        bne.s   1b
        not.b   muted(a5)
        tst.b   audio_open(a5)
        beq.s   1b
        lea     CUSTOM,a6
        bsr     set_volume
        move.l  exec_base(a5),a6
        bra.s   1b
4:      rts

| ----------------------------------------------------------------------------
|  The system calls this once per field
| ----------------------------------------------------------------------------
vertical_blank:
        movem.l d2-d7/a2-a6,-(sp)
        lea     variables,a5
        lea     CUSTOM,a6
        bsr     count_field
        beq.s   1f
        tst.b   audio_open(a5)
        beq.s   1f
        bsr     crackle
1:      movem.l (sp)+,d2-d7/a2-a6
        moveq   #0,d0                   | the others want to be called as well
        rts

| ----------------------------------------------------------------------------
|  Two bitmaps that share the planes of the picture
| ----------------------------------------------------------------------------
prepare_bitmaps:
        move.l  chip_memory(a5),d0
        addq.l  #7,d0
        and.w   #0xfff8,d0              | AGA wants bitplanes at multiples of 8
        move.l  d0,picture_planes(a5)
        add.l   #PICTURE_SIZE,d0
        move.l  d0,fire_buffers(a5)
        add.l   #FIRE_SIZE,d0
        move.l  d0,fire_buffers+4(a5)

        | NTSC: a smaller part of the same planes, on the normal screen of the machine
        moveq   #0,d4
        tst.b   ntsc(a5)
        beq.s   1f
        move.l  #NTSC_CROP*BITMAP_BYTES,d4
        move.l  #NTSC_HEIGHT,screen_height
        move.l  #NTSC_HEIGHT,window_height
        move.w  #-22,visible_area+2
        move.w  #-22+NTSC_HEIGHT-1,visible_area+6
        move.l  #-22,screen_top+4
        clr.l   screen_mode
1:
        lea     bitmaps,a0
        move.l  fire_buffers(a5),d2
        bsr.s   1f
        lea     bitmaps+BITMAP_STRUCT,a0
        move.l  fire_buffers+4(a5),d2
1:      add.l   d4,d2
        move.w  #BITMAP_BYTES,(a0)+
        move.w  screen_height+2,(a0)+
        move.b  #0,(a0)+
        move.b  #PICTURE_PLANES+FIRE_PLANES,(a0)+
        clr.w   (a0)+
        move.l  picture_planes(a5),d0
        add.l   d4,d0
        moveq   #PICTURE_PLANES-1,d1
2:      move.l  d0,(a0)+
        add.l   #PLANE_SIZE,d0
        dbra    d1,2b
        moveq   #FIRE_PLANES-1,d1
3:      move.l  d2,(a0)+
        add.l   #PLANE_SIZE,d2
        dbra    d1,3b
        rts

| NTSC without overscan has only 200 lines. Leave out more of the top, because
| the fire is at the bottom.
use_small_screen:
        move.l  #NTSC_SMALL_HEIGHT,screen_height
        move.l  #NTSC_SMALL_HEIGHT,window_height
        lea     bitmaps,a0
        bsr.s   1f
        lea     bitmaps+BITMAP_STRUCT,a0
1:      move.w  #NTSC_SMALL_HEIGHT,2(a0)        | rows
        addq.l  #8,a0
        moveq   #PICTURE_PLANES+FIRE_PLANES-1,d0
2:      add.l   #(NTSC_SMALL_CROP-NTSC_CROP)*BITMAP_BYTES,(a0)+
        dbra    d0,2b
        rts

| The palettes in the format of LoadRGB32: 32 bits for each red, green and blue
prepare_colours:
        lea     palette,a0
        move.l  colour_tables(a5),a1
        moveq   #LIGHT_LEVELS-1,d7
.Lcolour_level:
        move.w  #COLOUR_COUNT,(a1)+
        clr.w   (a1)+                   | first colour
        move.w  #COLOUR_COUNT-1,d6
.Lcolour:
        move.w  (a0)+,d0                | 0RGB, the high bits
        move.w  (a0)+,d1                | 0RGB, the low bits
        lsl.w   #4,d0                   | RGB0
        lsl.w   #4,d1
        moveq   #3-1,d5
1:      rol.w   #4,d0                   | next digit is in the lowest 4 bits
        rol.w   #4,d1
        moveq   #15,d2
        and.w   d0,d2
        lsl.w   #4,d2
        moveq   #15,d3
        and.w   d1,d3
        or.w    d3,d2                   | 8 bits
        move.w  d2,d3
        lsl.w   #8,d3
        or.w    d3,d2
        move.w  d2,(a1)+
        move.w  d2,(a1)+
        dbra    d5,1b
        dbra    d6,.Lcolour
        clr.l   (a1)+
        dbra    d7,.Lcolour_level
        rts

| ----------------------------------------------------------------------------
|  Screen, window and buffers. Returns 0 in d0 if anything is missing.
| ----------------------------------------------------------------------------
open_display:
        move.l  #text_screen,problem(a5)
        move.l  intuition_base(a5),a6
        bsr     .Ltry_screen
        bne.s   1f
        | The visible area can be too large for the overscan settings of the
        | user. Then try again without, and lose a bit of black at the edges.
        moveq   #TAG_IGNORE,d0
        move.l  d0,screen_left
        move.l  d0,screen_top
        move.l  d0,screen_clip
        tst.b   ntsc(a5)
        beq.s   2f
        bsr     use_small_screen
2:      bsr     .Ltry_screen
        bne.s   1f
        clr.l   screen_mode             | not PAL, but the normal lowres mode
        bsr     .Ltry_screen
        beq     .Lno_display
1:
        move.l  d0,window_screen
        bsr     load_colours

        move.l  #text_window,problem(a5)
        move.l  intuition_base(a5),a6
        sub.l   a0,a0
        lea     window_tags,a1
        jsr     OpenWindowTagList(a6)
        move.l  d0,window(a5)
        beq     .Lno_display
        move.l  d0,a0
        lea     no_pointer,a1
        moveq   #1,d0
        moveq   #16,d1
        moveq   #0,d2
        moveq   #0,d3
        jsr     SetPointer(a6)

        move.w  #1,hidden(a5)
        move.l  screen(a5),a0
        move.l  SC_BITMAP(a0),bitmap_pointers(a5)
        move.l  #bitmaps+BITMAP_STRUCT,bitmap_pointers+4(a5)

        | Two buffers from the system. If it refuses, show_buffer has another way.
        | That one is slower but also more reliable: with AROS, closing the window
        | could hang after using these buffers. A 68030 or better is fast enough.
        move.l  exec_base(a5),a6
        moveq   #0x0c,d0                | 68030, 68040; a 68060 is both
        and.b   ATTN_FLAGS+1(a6),d0
        bne.s   1f
        jsr     CreateMsgPort(a6)
        move.l  d0,safe_port(a5)
        beq.s   1f
        move.l  intuition_base(a5),a6
        move.l  screen(a5),a0
        sub.l   a1,a1
        moveq   #1,d0                   | SB_SCREEN_BITMAP
        jsr     AllocScreenBuffer(a6)
        move.l  d0,screen_buffers(a5)
        beq.s   1f
        move.l  screen(a5),a0
        lea     bitmaps+BITMAP_STRUCT,a1
        moveq   #0,d0
        jsr     AllocScreenBuffer(a6)
        move.l  d0,screen_buffers+4(a5)
        beq.s   1f
        move.l  safe_port(a5),d0
        move.l  screen_buffers(a5),a0
        move.l  SB_DBUFINFO(a0),a0
        move.l  d0,SAFE_REPLYPORT(a0)
        move.l  screen_buffers+4(a5),a0
        move.l  SB_DBUFINFO(a0),a0
        move.l  d0,SAFE_REPLYPORT(a0)
1:
        | Opening the window has cleared the bitmap, so the picture comes last
        lea     picture,a0
        move.l  picture_planes(a5),a1
        move.w  #PICTURE_SIZE/4-1,d0
1:      move.l  (a0)+,(a1)+
        dbra    d0,1b

        move.l  intuition_base(a5),a6
        move.l  screen(a5),a0
        jsr     ScreenToFront(a6)
        moveq   #1,d0
        rts
.Lno_display:
        moveq   #0,d0
        rts

.Ltry_screen:
        sub.l   a0,a0
        lea     screen_tags,a1
        jsr     OpenScreenTagList(a6)
        move.l  d0,screen(a5)
        rts

| ----------------------------------------------------------------------------
|  Ask audio.device for all four channels. Then it is allowed to use them
|  directly, with the same code as in the other version.
| ----------------------------------------------------------------------------
open_sound:
        move.l  exec_base(a5),a6
        jsr     CreateMsgPort(a6)
        move.l  d0,audio_port(a5)
        beq.s   1f
        lea     audio_request,a1
        move.b  #100,9(a1)              | priority: nobody should take them away
        move.l  d0,14(a1)               | reply port
        move.l  #all_channels,34(a1)
        move.l  #1,38(a1)               | length of this list
        lea     audio_name(pc),a0
        moveq   #0,d0
        moveq   #0,d1
        jsr     OpenDevice(a6)
        tst.l   d0
        bne.s   1f
        lea     CUSTOM,a6
        move.w  #0x000f,DMACON(a6)
        bsr     wait_field
        lea     CUSTOM,a6
        bsr     start_sound
        move.w  #0x8003,DMACON(a6)
        move.b  CIAA,old_filter(a5)     | the crackles are brighter without it
        bset    #1,CIAA
        st      audio_open(a5)
1:      rts

| ----------------------------------------------------------------------------
close_all:
        move.l  exec_base(a5),a6
        tst.b   interrupt_on(a5)
        beq.s   1f
        moveq   #5,d0
        lea     interrupt_server,a1
        jsr     RemIntServer(a6)
1:      tst.b   audio_open(a5)
        beq.s   2f
        move.w  #0x000f,CUSTOM+DMACON
        btst    #1,old_filter(a5)
        bne.s   9f
        bclr    #1,CIAA
9:      clr.w   CUSTOM+AUD0+AUD_VOL
        clr.w   CUSTOM+AUD0+0x10+AUD_VOL
        clr.w   CUSTOM+AUD0+0x20+AUD_VOL
        clr.w   CUSTOM+AUD0+0x30+AUD_VOL
        lea     audio_request,a1
        jsr     CloseDevice(a6)
2:      move.l  audio_port(a5),d0
        beq.s   3f
        move.l  d0,a0
        jsr     DeleteMsgPort(a6)
3:
        move.l  screen(a5),d0
        beq     .Lno_screen
        move.l  intuition_base(a5),a6
        tst.l   bitmap_pointers(a5)
        beq.s   6f
4:      moveq   #0,d0                   | the screen has to end with its own bitmap
        bsr     show_buffer
        tst.l   d0
        bne.s   5f
        bsr     wait_field
        bra.s   4b
5:      bsr     wait_until_safe
        bsr     wait_field
        move.l  intuition_base(a5),a6
        move.l  screen_buffers+4(a5),d0
        beq.s   6f
        move.l  d0,a1
        move.l  screen(a5),a0
        jsr     FreeScreenBuffer(a6)
6:      move.l  screen_buffers(a5),d0
        beq.s   7f
        move.l  d0,a1
        move.l  screen(a5),a0
        jsr     FreeScreenBuffer(a6)
7:      move.l  window(a5),d0
        beq.s   8f
        move.l  d0,a0
        jsr     CloseWindow(a6)
8:      move.l  screen(a5),a0
        jsr     CloseScreen(a6)
.Lno_screen:
        tst.b   aga_enabled(a5)
        beq.s   1f
        move.l  old_chip_rev(a5),d0     | leave everything as it was
        bsr     set_chip_rev
1:
        move.l  exec_base(a5),a6
        move.l  safe_port(a5),d0
        beq.s   9f
        move.l  d0,a0
        jsr     DeleteMsgPort(a6)
9:
        move.l  colour_tables(a5),d0
        beq.s   1f
        move.l  d0,a1
        move.l  #TABLES_SIZE,d0
        jsr     FreeMem(a6)
1:      move.l  chip_memory(a5),d0
        beq.s   2f
        move.l  d0,a1
        move.l  #CHIP_SIZE,d0
        jsr     FreeMem(a6)
2:      rts

close_libraries:
        move.l  exec_base(a5),a6
        move.l  intuition_base(a5),d0
        beq.s   3f
        move.l  d0,a1
        jsr     CloseLibrary(a6)
3:      move.l  gfx_base(a5),d0
        beq.s   4f
        move.l  d0,a1
        jsr     CloseLibrary(a6)
4:      rts

graphics_name:
        .asciz  "graphics.library"
intuition_name:
        .asciz  "intuition.library"
audio_name:
        .asciz  "audio.device"
        .balign 4

        .include "video.i"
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
        .include "sound.i"
        .ifdef  TIMING
        .include "timing.i"
        .endif
        .include "common.i"

| ----------------------------------------------------------------------------
        .section .chip,"aw"
no_pointer:
        .long   0, 0, 0

        .data
        .balign 4
        .equ    SA, 0x80000020
screen_tags:
screen_left:
        .long   SA+0x01, -16            | see visible_area
screen_top:
        .long   SA+0x02, -8
        .long   SA+0x03, SCREEN_WIDTH
        .long   SA+0x04
screen_height:
        .long   SCREEN_HEIGHT
        .long   SA+0x05, PICTURE_PLANES+FIRE_PLANES
        .long   SA+0x08, screen_title
        .long   SA+0x0d, 0x4f           | type: custom screen with a custom bitmap
        .long   SA+0x0e, bitmaps
        .long   SA+0x0a, screen_error
        .long   SA+0x12                 | mode
screen_mode:
        .long   0x00021000              | PAL, lowres
screen_clip:
        .long   SA+0x13, visible_area
        .long   SA+0x16, 0              | no title bar
        .long   SA+0x17, 1              | open it behind the others
        .long   SA+0x18, 1              | quiet: Intuition draws nothing
        .long   SA+0x19, 0              | no scrolling
        .long   0, 0
        .equ    WA, 0x80000063
window_tags:
        .long   WA+0x01, 0
        .long   WA+0x02, 0
        .long   WA+0x03, SCREEN_WIDTH
        .long   WA+0x04
window_height:
        .long   SCREEN_HEIGHT
        .long   WA+0x07, IDCMP_RAWKEY
        .long   WA+0x08, 0x00031940     | backdrop, borderless, active, no menus, no refresh
        .long   WA+0x0d                 | screen
window_screen:
        .long   0
        .long   0, 0
screen_error:
        .long   0
requester:
        .long   20, 0, screen_title, message, message_button
visible_area:                           | centred like the other version: 16 pixels
        .word   -16, -8                 | more to the sides, 8 lines more above and below
        .word   SCREEN_WIDTH-17, SCREEN_HEIGHT-9
interrupt_server:
        .long   0, 0
        .byte   2, 0                    | interrupt, priority
        .long   screen_title
        .long   0
        .long   vertical_blank
screen_title:
        scene_title
        .byte   0
message:
        .ascii  "%s\n\nScreen error: %ld\nFree memory: %ld KB\n"
        .asciz  "Chip memory: %ld KB, largest piece %ld KB"
message_button:
        .asciz  "OK"
text_kickstart:
        .ascii  "The "
        scene_name
        .asciz  " needs Kickstart 3.0 or newer."
text_machine:
        .ascii  "The "
        scene_name
        .asciz  " needs an Amiga with the AGA chips\nand a 68020 or better, like the A1200."
text_memory:
        .ascii  "There is not enough free memory for the "
        scene_name
        .asciz  "."
text_screen:
        .asciz  "The system could not open a screen with 256 colours."
text_window:
        .asciz  "The system could not open the window."
all_channels:
        .byte   15

        .section .bss
        .balign 4
bitmaps:
        .space  2*BITMAP_STRUCT
audio_request:
        .space  68
