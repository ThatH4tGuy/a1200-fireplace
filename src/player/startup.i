| ============================================================================
|  Start and end: take over the machine, and give it back
| ============================================================================
start:
        lea     variables,a5
        move.l  4.w,a6
        move.l  a6,exec_base(a5)

        | Started from the Workbench? Then there is a message to answer at the end.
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
        moveq   #20,d7                  | return code if anything is missing
        btst    #1,ATTN_FLAGS+1(a6)     | 68020 or better
        beq     .Lleave
        move.w  CUSTOM+LISAID,d0
        cmp.b   #0xf8,d0                | AGA
        bne     .Lleave

        lea     graphics_name(pc),a1
        moveq   #39,d0
        jsr     OpenLibrary(a6)
        move.l  d0,gfx_base(a5)
        beq     .Lleave
        bsr     detect_video
        move.l  #CHIP_SIZE,d0
        move.l  #MEMF_CHIP_CLEAR,d1
        jsr     AllocMem(a6)
        move.l  d0,chip_memory(a5)
        beq     .Lclose_library

        bsr     prepare_memory

        | Switch the display of the system off
        move.l  gfx_base(a5),a6
        move.l  GB_ACTIVIEW(a6),old_view(a5)
        sub.l   a1,a1
        jsr     LoadView(a6)
        jsr     WaitTOF(a6)
        jsr     WaitTOF(a6)
        jsr     OwnBlitter(a6)
        jsr     WaitBlit(a6)
        move.l  exec_base(a5),a6
        jsr     Forbid(a6)
        lea     get_vbr(pc),a5          | Supervisor expects the routine in a5
        jsr     Supervisor(a6)
        lea     variables,a5
        move.l  d0,old_vbr(a5)

        lea     CUSTOM,a6
        bsr     wait_for_bottom
        move.w  DMACONR(a6),old_dmacon(a5)
        move.w  INTENAR(a6),old_intena(a5)
        move.w  #0x7fff,INTENA(a6)
        move.w  #0x7fff,INTREQ(a6)
        move.w  #0x7fff,DMACON(a6)
        moveq   #0,d0
        tst.b   ntsc(a5)
        bne.s   1f
        moveq   #0x20,d0                | PAL
1:      move.w  d0,BEAMCON0(a6)

        | Nobody else will stop the disk drives now
        or.b    #0xf8,CIAB_PRB
        and.b   #0x87,CIAB_PRB
        or.b    #0x78,CIAB_PRB
        | Without the audio filter the crackles are brighter. This dims the LED.
        move.b  CIAA,old_filter(a5)
        bset    #1,CIAA

        move.l  old_vbr(a5),a0
        move.l  0x6c(a0),old_vector(a5)
        move.l  #vertical_blank,0x6c(a0)

        move.l  screen_lists(a5),COP1LC(a6)
        move.l  colour_lists(a5),COP2LC(a6)
        move.w  #1,hidden(a5)
        move.l  #0x1200cafe,random_seed(a5)
        bsr     start_sound
        bsr     wait_for_bottom
        move.w  d0,COPJMP1(a6)
        move.w  #0x8383,DMACON(a6)      | bitplanes, copper, audio 0 and 1
        move.w  #0xc020,INTENA(a6)      | vertical blank

        bsr     main_loop

        | The way back
        lea     CUSTOM,a6
        bsr     wait_for_bottom
        move.w  #0x7fff,INTENA(a6)
        move.w  #0x7fff,INTREQ(a6)
        move.w  #0x7fff,DMACON(a6)
        move.l  old_vbr(a5),a0
        move.l  old_vector(a5),0x6c(a0)
        btst    #1,old_filter(a5)
        bne.s   1f
        bclr    #1,CIAA
1:      move.w  #0,FMODE(a6)
        move.l  gfx_base(a5),a4
        move.l  GB_COPINIT(a4),COP1LC(a6)
        move.w  d0,COPJMP1(a6)
        move.w  old_dmacon(a5),d0
        or.w    #0x8000,d0
        move.w  d0,DMACON(a6)
        move.w  old_intena(a5),d0
        or.w    #0xc000,d0
        move.w  d0,INTENA(a6)

        move.l  exec_base(a5),a6
        jsr     Permit(a6)
        move.l  gfx_base(a5),a6
        jsr     DisownBlitter(a6)
        move.l  old_view(a5),a1
        jsr     LoadView(a6)
        jsr     WaitTOF(a6)
        jsr     WaitTOF(a6)
        moveq   #0,d7

        move.l  exec_base(a5),a6
        move.l  chip_memory(a5),a1
        move.l  #CHIP_SIZE,d0
        jsr     FreeMem(a6)
.Lclose_library:
        move.l  exec_base(a5),a6
        move.l  gfx_base(a5),a1
        jsr     CloseLibrary(a6)
.Lleave:
        move.l  exec_base(a5),a6
        move.l  wb_message(a5),d0
        beq.s   1f
        jsr     Forbid(a6)              | until the program is really gone
        move.l  wb_message(a5),a1
        jsr     ReplyMsg(a6)
1:      move.l  d7,d0
        rts

graphics_name:
        .asciz  "graphics.library"
        .balign 2

get_vbr:
        movec   vbr,d0
        rte

| Wait for a line below the picture, where nothing can flicker
wait_for_bottom:
        move.l  #309<<8,d1
        tst.b   ntsc(a5)
        beq.s   1f
        move.l  #261<<8,d1
1:      move.l  4(a6),d0                | VPOSR and VHPOSR
        and.l   #0x1ff00,d0
        cmp.l   d1,d0
        bne.s   1b
        rts
