.export INTCHR, OUTCHR
.export _rom_in, _rom_out, _rom_in_pos, _rom_out_pos
.bss
_rom_in: .res 32
_rom_out: .res 32
_rom_in_pos: .res 1
_rom_out_pos: .res 1
.code
INTCHR:
    ldx _rom_in_pos
    lda _rom_in,x
    inc _rom_in_pos
    rts
OUTCHR:
    ldx _rom_out_pos
    sta _rom_out,x
    inc _rom_out_pos
    rts
