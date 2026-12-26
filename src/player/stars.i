| ============================================================================
|  Stars that go out for a moment, each at a time of its own
| ============================================================================
|  The picture contains them only faintly. Their light is drawn into the planes
|  of the fire, over a freshly unpacked frame like the sparks.
| ============================================================================
twinkle:
        lea     stars(a5),a0
        lea     star_table(pc),a4
        move.w  hidden(a5),d0
        lea     fire_buffers(a5),a1
        move.l  (a1,d0.w*4),a1
        lea     PLANE_SIZE(a1),a2
        lea     PLANE_SIZE(a2),a3
        moveq   #STAR_COUNT-1,d7
.Lstar: move.l  (a4)+,d2                | the number of the pixel in the plane
        tst.w   (a0)                    | frames until it shines again
        bne.s   .Ldark
        bsr     random
        and.w   #255,d0                 | each one about every ten seconds
        bne.s   .Lshine
        bsr     random
        and.w   #7,d0
        addq.w  #3,d0
        move.w  d0,(a0)
.Ldark: subq.w  #1,(a0)
        bra.s   .Lnext_star
.Lshine:
        bfset   (a1){d2:1}              | heat 7: nearly white
        bfset   (a2){d2:1}
        bfset   (a3){d2:1}
.Lnext_star:
        addq.l  #2,a0
        dbra    d7,.Lstar
        rts

        .balign 4
star_table:
        .incbin "stars.bin"
