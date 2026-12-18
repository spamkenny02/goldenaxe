/* Entry at V332 draw_death_selection. Preserve the original path for EN/ES. */
.text
.global gameover_selection_hook
gameover_selection_hook:
    move.w %sr,-(%sp)
    tst.b 0xffe4c8
    bne.s .Loriginal
    movem.l %d0-%d7/%a0-%a6,-(%sp)
    jsr render_french_gameover
    movem.l (%sp)+,%d0-%d7/%a0-%a6
    move.w (%sp)+,%sr
    rts
.Loriginal:
    move.w (%sp)+,%sr
    lea -132(%sp),%sp
    movem.l %d2-%d7/%a2-%a6,-(%sp)
    jmp 0x12a08
