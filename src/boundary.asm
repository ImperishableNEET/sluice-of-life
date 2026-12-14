; Matched renderer comparison. XY and ray distance use units of 1/16.
; $12 mode: fixed 32, BSP 32, BSP 64, fixed 64. $13 columns.
; $20..$23 world point, ray distance, and leaf. $24/$25 signed direction.
; $26..$2D pointers to X/Y division and displacement tables. $30/$31 clip.
; $32 X intersection distance. $34 current floor.
; $50..$53 current/completed BSP visits. $54..$57 surface evaluations.
; $58 invalid/non-advancing exits, $59 completed count.
restart:
  LDA #96
  STA $00
  LDA #22
  STA $01
  LDA #16
  STA $02
  LDA #40
  STA $03
  JMP @render
main:
  JSR @input
  LDA $0E
  EOR $14
  AND $0E
  STA $3C
  LDA $0E
  STA $14
  AND #$10
  BEQ @mode_input
  JMP @restart
mode_input:
  LDA $3C
  AND #$20
  BEQ @left
  INC $12
  LDA $12
  AND #3
  STA $12
left:
  LDA $0E
  AND #2
  BEQ @right
  DEC $02
right:
  LDA $0E
  AND #1
  BEQ @direction
  INC $02
direction:
  LDA $02
  AND #63
  STA $02
  TAX
  LDA $0E
  AND #12
  BEQ @render
  LDA @move_x,X
  STA $1E
  LDA @move_y,X
  STA $1F
  LDA $0E
  AND #4
  BEQ @advance
  LDA #0
  SEC
  SBC $1E
  STA $1E
  LDA #0
  SEC
  SBC $1F
  STA $1F
advance:
  LDA $00
  CLC
  ADC $1E
  STA $20
  LDA $01
  CLC
  ADC $1F
  STA $21
  JSR @bsp
  JSR @leaf_floor
  BMI @render
  TAY
  SEC
  SBC $03
  CMP #9
  BCC @move_ok
  CMP #248
  BCC @render
move_ok:
  STY $03
  LDA $20
  STA $00
  LDA $21
  STA $01

render:
  INC $5B
  LDA #0
  STA $05
  STA $50
  STA $51
  STA $54
  STA $55
  STA $58
  STA $26
  STA $28
  STA $2A
  STA $2C
  STA $2E
  LDA $03
  CLC
  ADC #34
  STA $3A
  JSR @load_directions
render_col:
  JSR @direction_banks
  LDA #0
  STA $30
  LDA #32
  STA $31
  LDA $12
  CMP #1
  BEQ @run_boundaries
  CMP #2
  BEQ @run_boundaries
  JSR @trace_fixed
  JMP @column_rendered
run_boundaries:
  JSR @trace_boundaries
column_rendered:
  JSR @pack
  INC $05
  LDA $05
  CMP $13
  BNE @render_col
  LDA $50
  STA $52
  LDA $51
  STA $53
  LDA $54
  STA $56
  LDA $55
  STA $57
  LDA $58
  STA $59
  INC $5A
boundary_wait:
  LDA $40
  BNE @boundary_wait
  JSR @hud
  LDA #0
  STA $41
  LDA $04
  STA $42
  EOR #6
  STA $04
  LDA #$C0
  STA $43
  LDA $45
  EOR #1
  ASL A
  ASL A
  ORA #$20
  STA $44
  LDA #4
  STA $40
  JMP @main

; Two banks of 32 heading pages. Each page contains vector pairs for both
; fields of view. X and Y components are signed in units of 1/64.
load_directions:
  LDA #7
  STA $8000
  LDA $02
  CMP #32
  LDA #6
  ADC #0
  STA $8001
  LDA $02
  AND #31
  ORA #$A0
  STA $36
  LDA #0
  STA $35
  LDA $12
  CMP #2
  BCS @wide_vectors
  LDY #128
  LDA #32
  BNE @copy_vectors
wide_vectors:
  LDY #0
  LDA #64
copy_vectors:
  STA $13
  LDX #0
copy_x:
  LDA ($35),Y
  STA $0740,X
  INY
  INX
  CPX $13
  BNE @copy_x
  LDX #0
copy_y:
  LDA ($35),Y
  STA $0780,X
  INY
  INX
  CPX $13
  BNE @copy_y
  RTS

; Select two tables for this ray's horizontal and vertical components.
direction_banks:
  LDX $05
  LDA #6
  STA $8000
  LDA $0740,X
  STA $24
  JSR @magnitude
  TAY
  AND #15
  ORA #$80
  STA $27
  ORA #$10
  STA $2B
  TYA
  JSR @bank_number
  LDA #7
  STA $8000
  LDA $0780,X
  STA $25
  JSR @magnitude
  TAY
  AND #15
  ORA #$A0
  STA $29
  ORA #$10
  STA $2D
  TYA
bank_number:
  LSR A
  LSR A
  LSR A
  LSR A
  STA $8001
  RTS
magnitude:
  BPL @magnitude_done
  EOR #$FF
  CLC
  ADC #1
magnitude_done:
  RTS

; Signed positions at this distance, obtained from the component tables.
position:
  LDY $22
  LDA ($2A),Y
  BIT $24
  BMI @point_west
  CLC
  ADC $00
  BCC @point_x
  LDA #255
  BNE @point_x
point_west:
  EOR #$FF
  SEC
  ADC $00
  BCS @point_x
  LDA #255
point_x:
  STA $20
  LDA ($2C),Y
  BIT $25
  BMI @point_north
  CLC
  ADC $01
  BCC @point_y
  LDA #255
  BNE @point_y
point_north:
  EOR #$FF
  SEC
  ADC $01
  BCS @point_y
  LDA #255
point_y:
  STA $21
  RTS

classify:
  INC $50
  BNE @classify_now
  INC $51
classify_now:
  JSR @bsp
  STX $23
  RTS

leaf_floor:
  LDA @floors,X
  CMP #254
  BNE @floor_return
  LDY $21
  LDA @grade,Y
floor_return:
  RTS

trace_fixed:
  LDA #8
  STA $22
fixed_point:
  JSR @position
  JSR @classify
  LDA @floors,X
  CMP #255
  BEQ @cast_wall
  JSR @surface
  LDA $30
  CMP $31
  BCS @cast_done
  LDA $22
  CLC
  ADC #8
  STA $22
  BCC @fixed_point
  JMP @cast_wall

; An orthogonal BSP leaf supplies four exit planes. The division lookup is
; ceil(distance / component) in the same fixed-point units as position().
; For negative rays the first coordinate on the far side is plane - 1.
trace_boundaries:
  LDA #1
  STA $22
  JSR @position
boundary_point:
  JSR @classify
  LDA @floors,X
  CMP #255
  BEQ @cast_wall
  JSR @leaf_floor
  CMP $3A
  BCS @entry_surface
  LDA @ceilings,X
  CMP $3A
  BCS @get_exit
entry_surface:
  JSR @surface
  LDA $30
  CMP $31
  BCS @cast_done
get_exit:
  JSR @leaf_exit
  CMP $22
  BCC @bad_exit
  BNE @use_exit
bad_exit:
  INC $58
  LDA $22
  CLC
  ADC #1
  BCS @cast_wall
use_exit:
  STA $22
  JSR @position
  JSR @surface
  LDA $30
  CMP $31
  BCS @cast_done
  LDA $22
  CMP #255
  BEQ @cast_wall
  JMP @boundary_point

cast_wall:
  JMP @wall
cast_done:
  RTS

leaf_exit:
  LDX $23
  BIT $24
  BMI @exit_west
  LDA @east_edges,X
  SEC
  SBC $00
  JMP @time_x
exit_west:
  LDA $00
  SEC
  SBC @west_edges,X
  CLC
  ADC #1
time_x:
  TAY
  LDA ($26),Y
  STA $32
  BIT $25
  BMI @exit_north
  LDA @south_edges,X
  SEC
  SBC $01
  JMP @time_y
exit_north:
  LDA $01
  SEC
  SBC @north_edges,X
  CLC
  ADC #1
time_y:
  TAY
  LDA ($28),Y
  CMP $32
  BCC @earlier_time
  LDA $32
earlier_time:
  RTS

; Fragments from near sectors consume the top and bottom of the open
; column. The far edge of a leaf accounts for its floor and ceiling spans.
surface:
  INC $54
  BNE @surface_project
  INC $55
surface_project:
  LDX $23
  JSR @leaf_floor
  STA $34
  LDA $22
  AND #4
  BEQ @even_depth
  LDA #128
even_depth:
  STA $3D
  LDA $22
  LSR A
  LSR A
  LSR A
  ORA #$C0
  STA $2F
  LDA @ceilings,X
  JSR @project
  CMP $31
  BCC @ceiling_clip
  LDA $31
ceiling_clip:
  CMP $30
  BCC @floor_project
  BEQ @floor_project
  TAX
  LDY $30
  STX $30
  LDA #0
ceiling_pixels:
  STA $0700,Y
  INY
  CPY $30
  BNE @ceiling_pixels
floor_project:
  LDA $34
  JSR @project
  CMP $30
  BCS @floor_clip
  LDA $30
floor_clip:
  CMP $31
  BCS @surface_done
  STA $39
  LDX $23
  LDA @materials,X
  CMP #3
  BCC @floor_pixels
  LDA #2
floor_pixels:
  LDY $31
floor_ink:
  DEY
  STA $0700,Y
  CPY $39
  BNE @floor_ink
  STY $31
surface_done:
  RTS

project:
  SEC
  SBC $3A
  CMP #128
  ROR A
  AND #127
  ORA $3D
  TAY
  LDA ($2E),Y
  RTS

wall:
  LDY $30
  CPY $31
  BCS @ray_finished
  LDX $23
  LDA @materials,X
  CMP #4
  BEQ @pier_ink
  LDA $20
  EOR $21
  AND #16
  BEQ @light_wall
  LDA #1
  BNE @wall_paint
light_wall:
  LDA #2
  BNE @wall_paint
pier_ink:
  LDA #3
wall_paint:
  STA $38
wall_fill:
  TYA
  AND #7
  BNE @wall_body
  LDA #1
  BNE @wall_color
wall_body:
  LDA $38
wall_color:
  STA $0700,Y
  INY
  CPY $31
  BNE @wall_fill
ray_finished:
  RTS

pack:
  LDA $12
  CMP #2
  BCS @pack_pair
  LDY $05
  LDA $04
  CMP #2
  BEQ @pack_32a
  JMP @pack_narrow_4
pack_32a:
  JMP @pack_narrow_2
pack_pair:
  LDA $05
  LSR A
  TAY
  BCC @save_half
  LDA $04
  CMP #2
  BEQ @pack_64a
  JMP @pack_wide_4
pack_64a:
  JMP @pack_wide_2
save_half:
  LDX #31
copy_half:
  LDA $0700,X
  STA $0720,X
  DEX
  BPL @copy_half
  RTS

hud:
  LDA #<@title
  STA $06
  LDA #>@title
  STA $07
  LDA #$1A
  STA $08
  LDX #0
  JSR @hud_row
  LDA $12
  BEQ @hud_fixed32
  CMP #1
  BEQ @hud_bsp32
  CMP #2
  BEQ @hud_bsp64
  LDA #<@fixed64
  LDY #>@fixed64
  BNE @hud_mode
hud_fixed32:
  LDA #<@fixed32
  LDY #>@fixed32
  BNE @hud_mode
hud_bsp32:
  LDA #<@bsp32
  LDY #>@bsp32
  BNE @hud_mode
hud_bsp64:
  LDA #<@bsp64
  LDY #>@bsp64
hud_mode:
  STA $06
  STY $07
  LDA #$C8
  STA $08
  JSR @hud_row
  LDA #$5A
  STA $0600,X
  LDA #@cross
  STA $0601,X
  LDA #0
  STA $0602,X
  LDA #$7C
  STA $0603,X
  RTS
hud_row:
  LDY #0
  LDA #$60
  STA $09
hud_glyph:
  LDA $08
  STA $0600,X
  LDA ($06),Y
  STA $0601,X
  LDA #0
  STA $0602,X
  LDA $09
  STA $0603,X
  CLC
  ADC #8
  STA $09
  INX
  INX
  INX
  INX
  INY
  CPY #8
  BNE @hud_glyph
  RTS
