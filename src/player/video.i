| ============================================================================
|  PAL and NTSC
| ============================================================================
|  Everything is made for PAL: 50 fields per second, and 272 lines. NTSC has 60
|  fields, and at most 241 lines are visible. There the picture loses some dark
|  lines above and below, some frames stay for 3 fields instead of 2, and
|  everything else that counts fields leaves out every sixth.
| ============================================================================
        .equ    NTSC_HEIGHT, 240
        .equ    NTSC_CROP, 12           | lines above; below it is dark, so more are missing there
        .equ    NTSC_SMALL_HEIGHT, 200
        .equ    NTSC_SMALL_CROP, 38

| Needs gfx_base. Changes a0.
detect_video:
        move.w  #FIELDS_PER_FRAME-1,pace(a5)
        move.l  gfx_base(a5),a0
        btst    #2,GB_DISPLAYFLAGS+1(a0)        | is this a PAL machine?
        seq     ntsc(a5)
        rts

| Call this once per frame: how many fields it has to stay, minus one.
| 25 frames in 60 fields: 2, 2, 3, 2, 3 and so on.
next_pace:
        move.w  #FIELDS_PER_FRAME-1,pace(a5)
        tst.b   ntsc(a5)
        beq.s   1f
        addq.w  #2,pace_rest(a5)
        cmp.w   #5,pace_rest(a5)
        blo.s   1f
        subq.w  #5,pace_rest(a5)
        addq.w  #1,pace(a5)
1:      rts

| Call this once per field. Says "eq" if this field is to be left out.
count_field:
        addq.w  #1,fields(a5)
        tst.b   ntsc(a5)
        beq.s   1f
        subq.b  #1,field_of_six(a5)
        bpl.s   1f
        move.b  #5,field_of_six(a5)
        moveq   #0,d0
        rts
1:      moveq   #1,d0
        rts
