; MMC3 cartridge. Background at $0000, sprite glyphs at $1000.
; Zero page $00-$03 lookup pointers, $04-$05 stream, $06-$07 tile cursor.
; $08-$09 row-copy cursor, $0a position, $0b heading, $0c nametable,
; $0d NMI flag, $0e input, $0f drone dead, $10 aim, $11 shot,
; $12 packet count, $13 repeat tile, $14 previous buttons,
; $15 page count, $16 VRAM address high, $17 sound kind.
reset:
  SEI
  CLD
  LDX #$FF
  TXS
  INX
  STX $2000
  STX $2001
  STX $4010
  STX $E000
  LDA #$40
  STA $4017
  BIT $2002
wait1:
  BIT $2002
  BPL @wait1
  TXA
clear:
  STA $00,X
  STA $0200,X
  STA $0300,X
  STA $0400,X
  STA $0500,X
  INX
  BNE @clear
wait2:
  BIT $2002
  BPL @wait2
  STX $A000
map_chr:
  STX $8000
  LDA @chr_banks,X
  STA $8001
  INX
  CPX #$06
  BNE @map_chr
  LDA #$3F
  STA $2006
  LDA #$00
  STA $2006
  LDX #$00
palette:
  LDA @colors,X
  STA $2007
  INX
  CPX #$20
  BNE @palette
  LDA #$20
  STA $2006
  LDA #$00
  STA $2006
  TAY
  LDX #$08
blank:
  STA $2007
  INY
  BNE @blank
  DEX
  BNE @blank
  LDA #$F8
hide_oam:
  STA $0500,X
  INX
  BNE @hide_oam
  LDA #$01
  STA $4015
  LDA #$01
  STA $0C
  LDA #$88
  STA $2000
restart:
  LDA #@startpos
  STA $0A
  LDA #$03
  STA $0B
  LDA #$00
  STA $0F
  STA $11
  STA $17
  JMP @draw
main:
  JSR @vblank
  JSR @input
  LDA $0E
  AND #$10
  BEQ @action
  JMP @restart
action:
  LDA $0E
  AND #$80
  BEQ @motion
  LDA $14
  BMI @motion
  LDA $0E
  STA $14
  LDA #$01
  STA $11
  STA $17
  LDA $10
  BEQ @draw
  LDA $0F
  BNE @draw
  INC $0F
  INC $17
  JMP @draw
motion:
  LDA $0E
  STA $14
  LDA $11
  BEQ @direction
  LDA #$00
  STA $11
  JMP @draw
direction:
  LDA $0E
  AND #$02
  BEQ @try_right
  DEC $0B
  JMP @turn
try_right:
  LDA $0E
  AND #$01
  BEQ @try_move
  INC $0B
turn:
  LDA $0B
  AND #$0F
  STA $0B
  JMP @draw
try_move:
  LDA $0E
  AND #$0C
  BEQ @main
  JSR @index
  LDA $0E
  AND #$08
  BEQ @back
  LDA #<@forward
  LDX #>@forward
  BNE @get_move
back:
  LDA #<@reverse
  LDX #>@reverse
get_move:
  JSR @lookup
  CMP $0A
  BEQ @main
  STA $0A
draw:
  JSR @decode
  JSR @hud
  JSR @upload
  JMP @main
index:
  LDA $0A
  LSR A
  LSR A
  LSR A
  LSR A
  STA $01
  LDA $0A
  ASL A
  ASL A
  ASL A
  ASL A
  ORA $0B
  STA $00
  RTS
lookup:
  CLC
  ADC $00
  STA $02
  TXA
  ADC $01
  STA $03
  LDY #$00
  LDA ($02),Y
  RTS
read:
  LDY #$00
  LDA ($04),Y
  INC $04
  BNE @read_done
  INC $05
read_done:
  RTS
put:
  STA ($06),Y
  INC $06
  BNE @put_done
  INC $07
put_done:
  RTS
decode:
  JSR @index
  LDA #<@banks
  LDX #>@banks
  JSR @lookup
  ASL A
  PHA
  LDA #$06
  STA $8000
  PLA
  STA $8001
  TAX
  LDA #$07
  STA $8000
  INX
  STX $8001
  LDA #<@lo
  LDX #>@lo
  JSR @lookup
  STA $04
  LDA #<@hi
  LDX #>@hi
  JSR @lookup
  STA $05
  LDA #$00
  STA $06
  LDA #$02
  STA $07
packet:
  JSR @read
  CMP #$FF
  BEQ @enemy
  TAX
  AND #$3F
  STA $12
  INC $12
  TXA
  BMI @previous_row
  CMP #$40
  BCS @repeat
literal:
  JSR @read
  JSR @put
  DEC $12
  BNE @literal
  BEQ @packet
repeat:
  JSR @read
  STA $13
repeat_byte:
  LDA $13
  JSR @put
  DEC $12
  BNE @repeat_byte
  BEQ @packet
previous_row:
  LDA $06
  SEC
  SBC #$20
  STA $08
  LDA $07
  SBC #$00
  STA $09
row_byte:
  LDA ($08),Y
  JSR @put
  INC $08
  BNE @row_next
  INC $09
row_next:
  DEC $12
  BNE @row_byte
  BEQ @packet
enemy:
  JSR @read
  STA $10
  LDA $0F
  BNE @enemy_done
enemy_patch:
  JSR @read
  CMP #$FF
  BEQ @enemy_done
  CLC
  ADC #$02
  STA $07
  JSR @read
  STA $06
  JSR @read
  STA ($06),Y
  JMP @enemy_patch
enemy_done:
  RTS
input:
  LDA #$01
  STA $4016
  STA $0E
  LSR A
  STA $4016
shift:
  LDA $4016
  LSR A
  ROL $0E
  BCC @shift
  RTS
vblank:
  LDA #$00
  STA $0D
wait:
  LDA $0D
  BEQ @wait
  RTS
upload:
  LDA $0C
  EOR #$01
  STA $0C
  ASL A
  ASL A
  ORA #$20
  STA $16
  LDA #$A0
  STA $08
  LDA #$00
  STA $06
  LDA #$02
  STA $07
  LDA #$05
  STA $15
upload_part:
  JSR @vblank
  BIT $2002
  LDA $16
  STA $2006
  LDA $08
  STA $2006
  LDY #$00
upload_tiles:
  LDA ($06),Y
  STA $2007
  INY
  LDA ($06),Y
  STA $2007
  INY
  LDA ($06),Y
  STA $2007
  INY
  LDA ($06),Y
  STA $2007
  INY
  CPY #$80
  BNE @upload_tiles
  TYA
  CLC
  ADC $06
  STA $06
  BCC @next_vram
  INC $07
next_vram:
  TYA
  CLC
  ADC $08
  STA $08
  BCC @shown
  INC $16
shown:
  DEC $15
  BNE @keep_front
  LDA #$00
  STA $2003
  LDA #$05
  STA $4014
  LDA $0C
  ORA #$88
  STA $2000
  LDA #$1E
  STA $2001
  LDA $17
  BEQ @restore
  CMP #$02
  BNE @miss
  LDA #$46
  LDX #$C0
  BNE @sound
miss:
  LDA #$88
  LDX #$69
sound:
  STA $4000
  STX $4002
  LDA #$08
  STA $4003
  LDA #$00
  STA $17
  JMP @restore
keep_front:
  LDA $0C
  EOR #$01
  ORA #$88
  STA $2000
restore:
  LDA #$00
  STA $2005
  STA $2005
  LDA $15
  BEQ @upload_done
  JMP @upload_part
upload_done:
  RTS
hud:
  LDX #$00
  LDY #$00
  LDA #$60
  STA $18
header:
  LDA #$1A
  STA $0500,X
  LDA @title,Y
  STA $0501,X
  LDA #$00
  STA $0502,X
  LDA $18
  STA $0503,X
  JSR @next_glyph
  CPY #$08
  BNE @header
  LDY #$00
  LDA #$64
  STA $18
footer:
  LDA #$D0
  STA $0500,X
  LDA $0F
  BNE @status_clear
  LDA @live,Y
  JMP @status_tile
status_clear:
  LDA @dead,Y
status_tile:
  STA $0501,X
  LDA #$01
  STA $0502,X
  LDA $18
  STA $0503,X
  JSR @next_glyph
  CPY #$07
  BNE @footer
  LDA #$76
  STA $0500,X
  LDA #@cross
  STA $0501,X
  LDA #$00
  STA $0502,X
  LDA #$7C
  STA $0503,X
  LDA #$BF
  STA $0504,X
  LDA #@gun
  STA $0505,X
  LDA #$01
  STA $0506,X
  LDA #$7C
  STA $0507,X
  LDA #$F8
  LDY $11
  BEQ @no_flash
  LDA #$B7
no_flash:
  STA $0508,X
  LDA #@flash
  STA $0509,X
  LDA #$01
  STA $050A,X
  LDA #$7C
  STA $050B,X
  RTS
next_glyph:
  INX
  INX
  INX
  INX
  INY
  LDA $18
  CLC
  ADC #$08
  STA $18
  RTS
nmi:
  INC $0D
irq:
  RTI
chr_banks:
  .byte 0,2,4,5,6,7
colors:
  .byte $0F,$01,$1C,$30,$0F,$01,$1C,$30,$0F,$01,$1C,$30,$0F,$01,$1C,$30
  .byte $0F,$11,$2C,$30,$0F,$07,$17,$27,$0F,$11,$2C,$30,$0F,$11,$2C,$30
