/* V332 merchant panel only: right-align prices without leading zero tiles.
 * A4 is the current item row in the native renderer; 84/86/88 contain
 * hundreds/tens/units. Never touch the separate fixed-width gold HUD.
 * Hook replaces the six-byte MOVE.B at 0x2ab48 (the units attribute).
 */
.text
.global merchant_price_format
merchant_price_format:
    move.b #0x18,89(%a4)         /* displaced original instruction */
    move.w %sr,-(%sp)
    cmpi.b #0xf0,84(%a4)         /* blank hundreds only when zero */
    bne.s .Ldone
    move.b #0xff,84(%a4)
    cmpi.b #0xf0,86(%a4)         /* then blank tens only when zero */
    bne.s .Ldone
    move.b #0xff,86(%a4)
.Ldone:
    move.w (%sp)+,%sr
    rts
