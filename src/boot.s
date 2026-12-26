| ============================================================================
|  The boot block: the first 1024 bytes of a disk that starts by itself
| ============================================================================
|  The ROM loads it anywhere, and calls "boot" with the base of exec in a6. It
|  has to return 0 in d0 and the address that starts DOS in a0, or an error in
|  d0. DOS then runs S/Startup-Sequence. bootblock.py adds the checksum.
| ============================================================================
        .equ    FindResident, -96
        .equ    CloseLibrary, -414
        .equ    OpenLibrary, -552
        .equ    RT_INIT, 22             | in the Resident structure
        .equ    EB_FLAGS, 34            | in ExpansionBase, since Kickstart 2.0
        .equ    EBB_SILENTSTART, 6

        .text
        .ascii  "DOS\1"                 | fast file system
        .long   0                       | checksum
        .long   880                     | the root block, in the middle of the disk

boot:   move.l  a2,-(sp)
        lea     dos_name(pc),a1
        jsr     FindResident(a6)
        tst.l   d0
        beq.s   failed
        move.l  d0,a2

        | No empty shell window before the fire
        moveq   #36,d0
        lea     expansion_name(pc),a1
        jsr     OpenLibrary(a6)
        tst.l   d0
        beq.s   1f                      | too old for that
        move.l  d0,a1
        bset    #EBB_SILENTSTART,EB_FLAGS(a1)
        jsr     CloseLibrary(a6)
1:
        move.l  RT_INIT(a2),a0
        moveq   #0,d0
        bra.s   2f
failed: moveq   #-1,d0
2:      move.l  (sp)+,a2
        rts

expansion_name:
        .asciz  "expansion.library"
dos_name:
        .asciz  "dos.library"
        .ascii  "  A cosy fire for the Amiga 1200  "
