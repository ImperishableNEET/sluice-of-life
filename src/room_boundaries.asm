
; @replace restart:
restart:
  LDX $A8
  LDA @chapter_x,X
  STA $00
  LDA @chapter_y,X
  STA $01
  LDA @chapter_heading,X
  STA $02
  LDA @chapter_z,X
  STA $03
  LDA #8
  STA $3B
  LDA #5
  STA $1B
  STA $48
  LDA #9
  STA $19
  STA $1A
  LDA #0
  STA $49
  STA $0F
  STA $10
  STA $11
  STA $17
  STA $56
  STA $57
  STA $58
  STA $6C
  STA $6D
  JSR @flood_install
  JMP @render
; @replace main:
main:
  JSR @input
  LDA $0E
  AND #16
  BEQ @comparison_input
  LDA $14
  AND #16
  BNE @held_start
  LDA $0E
  STA $14
  AND #64
  BEQ @reset_chapter
  INC $A8
  LDA $A8
  CMP #6
  BCC @reset_chapter
  LDA #0
  STA $A8
reset_chapter:
  JMP @restart
held_start:
  JMP @render
comparison_input:
  LDA $0E
  AND #96
  CMP #96
  BNE @actions
  LDA $14
  AND #96
  CMP #96
  BEQ @held_compare
  LDA $AE
  EOR #1
  STA $AE
held_compare:
  LDA $0E
  STA $14
  JMP @render
; @replace pitch_done:
pitch_done:
  JSR @wide_direction_page
; @replace draw_column:
draw_column:
  LDX $05
  LDA $0740,X
  STA $80
  LDA $0780,X
  STA $81
  JSR @install_components
  JSR @trace
  JSR @pack_column
  INC $05
  LDA $05
  CMP #64
  BNE @draw_column
  LDA $37
  STA $10
  LDA $4E
  STA $4F
  LDA $5E
  STA $5F
  LDA $6E
  STA $6D
  LDA $70
  STA $72
  LDA $71
  STA $73
  LDA $AC
  STA $AF
  LDA $AD
  STA $B0
  INC $AA
wait_buffer:
  LDA $40
  BNE @wait_buffer
  JSR @hud
  LDA $17
  STA $47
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
; @replace trace:
trace:
  LDA $00
  STA $90
  STA $20
  LDA $01
  STA $91
  STA $21
  LDA #0
  STA $92
  STA $93
  STA $28
  STA $2A
  STA $34
  STA $4B
  STA $4C
  STA $52
  STA $64
  STA $66
  STA $6F
  STA $8C
  STA $B2
  LDA #32
  STA $51
  STA $2B
  LDA #$FF
  STA $3C
  STA $3D
  LDA $03
  STA $2D
  STA $2C
  LDA #4
  LDX $AE
  BEQ @initial_time
  LDA #8
initial_time:
  STA $8A
ray_step:
  LDA $20
  STA $61
  LDA $21
  STA $62
  JSR @world_point
  LDA $8A
  AND #8
  BEQ @low_projection_page
  LDA #128
low_projection_page:
  STA $28
  LDA $8A
  LSR A
  LSR A
  LSR A
  LSR A
  ORA #$C0
  STA $29
  INC $AC
  BNE @scene_point
  INC $AD
scene_point:
  LDA $8C
  BEQ @classify_point
  ; The far endpoint is still inside the same acceleration leaf. Flat
  ; sectors reuse its height/ceiling; affine floors must evaluate at Y.
  LDX $2E
  CPX #$1F
  BEQ @classify_point
  CPX #$2F
  BEQ @classify_point
  LDA $2C
  JMP @sector
classify_point:
  JSR @bsp
  CMP #$FD
  BCC @sector
  BEQ @ray_mirror
  CMP #$FE
  BEQ @ray_panel
  JMP @wall
ray_mirror:
  JMP @reflect
ray_panel:
  JMP @paint_gate
; @replace next_point:
next_point:
  LDA $2C
  STA $2D
  LDA $AE
  BEQ @boundary_advance
  LDA $8A
  CLC
  ADC #8
  BCS @distance_limit
  STA $8A
  JMP @ray_step
boundary_advance:
  LDA $8C
  BEQ @leave_near_sample
  DEC $8C
  LDA $8B
  BNE @time_ready
leave_near_sample:
  LDA $B2
  BNE @local_time
  LDA $8B
  SEC
  SBC $8A
  BCC @plain_step
  BEQ @plain_step
  CMP #18
  BCC @exact_exit
  INC $8C
  LDA $8B
  SEC
  SBC #1
  BNE @time_ready
exact_exit:
  LDA $8B
  BNE @time_ready
plain_step:
  LDA #8
local_time:
  CLC
  ADC $8A
  BCS @distance_limit
time_ready:
  CMP #255
  BCS @distance_limit
  STA $8A
  JMP @ray_step
distance_limit:
  JMP @wall
; @replace project:
project:
  SEC
  SBC $50
  CMP #128
  ROR A
  AND #127
  TAY
  LDA ($28),Y
  SEC
  SBC $3B
  BCC @projection_top
  CMP #32
  BCC @projection_done
  LDA #32
projection_done:
  RTS
projection_top:
  LDA #0
  RTS
; @replace pack_column:
pack_column:
  LDA $05
  LSR A
  TAY
  BCC @save_wide_left
  LDA $04
  CMP #2
  BEQ @pack_left_buffer
  JMP @pack_wide_4
pack_left_buffer:
  JMP @pack_wide_2
save_wide_left:
  LDX #31
copy_wide_left:
  LDA $0700,X
  STA $0720,X
  DEX
  BPL @copy_wide_left
  RTS
; @replace mirror_set_bounds:
mirror_set_bounds:
  LDA $65
  STA $2A
  LDA $66
  STA $2B
  LDX $90
  LDA #12
  SEC
  SBC $91
  STA $90
  LDA #1
  SBC $93
  STA $92
  LDA #12
  STX $94
  SEC
  SBC $94
  STA $91
  LDA #1
  STA $93
  SBC #0
  STA $93
  LDX $80
  LDA #0
  SEC
  SBC $81
  STA $80
  STX $94
  LDA #0
  SEC
  SBC $94
  STA $81
  JSR @install_components
  LDA #0
  STA $8C
  STA $B2
  ; Resume on the reflected line. The original distance is unchanged.
  LDA $8A
  CLC
  ADC #5
  BCS @mirror_distance_end
  STA $8A
  JMP @ray_step
mirror_distance_end:
  JMP @wall
; @replace helpers
wide_direction_page:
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
  LDY #0
vectors_x:
  LDA ($35),Y
  STA $0740,Y
  INY
  CPY #64
  BNE @vectors_x
vectors_y:
  LDA ($35),Y
  STA $0740,Y
  INY
  CPY #128
  BNE @vectors_y
  RTS

install_components:
  LDA #6
  STA $8000
  LDA $80
  JSR @abs_component
  TAY
  AND #15
  ORA #$80
  STA $83
  ORA #$10
  STA $87
  TYA
  JSR @component_bank
  LDA #7
  STA $8000
  LDA $81
  JSR @abs_component
  TAY
  AND #15
  ORA #$A0
  STA $85
  ORA #$10
  STA $89
  TYA
component_bank:
  LSR A
  LSR A
  LSR A
  LSR A
  STA $8001
  RTS
abs_component:
  BPL @abs_ready
  EOR #$FF
  CLC
  ADC #1
abs_ready:
  RTS

world_point:
  LDY $8A
  LDA ($86),Y
  BIT $80
  BMI @negative_x
  CLC
  ADC $90
  STA $20
  LDA $92
  ADC #0
  JMP @x_in_range
negative_x:
  STA $94
  LDA $90
  SEC
  SBC $94
  STA $20
  LDA $92
  SBC #0
x_in_range:
  BEQ @place_y
  LDA #255
  STA $20
place_y:
  LDA ($88),Y
  BIT $81
  BMI @negative_y
  CLC
  ADC $91
  STA $21
  LDA $93
  ADC #0
  JMP @y_in_range
negative_y:
  STA $94
  LDA $91
  SEC
  SBC $94
  STA $21
  LDA $93
  SBC #0
y_in_range:
  BEQ @point_ready
  LDA #255
  STA $21
point_ready:
  RTS

; Establish the next exit once. On a normal floor below the eye, the
; far end determines the whole visible span. Portals and taller foreground
; floors keep a near sample. The bridge slab has already clipped its near end.
schedule_leaf:
  LDA $AE
  ORA $8C
  BNE @schedule_done
  LDA #0
  STA $B2
  JSR @event_leaf
  JSR @event_class
  BEQ @schedule_boundary
  CMP #2
  BEQ @set_local_mirror
  LDA #8
  BNE @set_local_step
set_local_mirror:
  LDA #5
set_local_step:
  STA $B2
  RTS
schedule_boundary:
  JSR @exit_time
  STA $8B
  SEC
  SBC $8A
  BCC @schedule_done
  CMP #8
  BCC @schedule_done
  LDA $2E
  CMP #15
  BNE @schedule_done
  LDA $2C
  CMP $50
  BCS @schedule_done
  LDA $20
  CMP #54
  BCC @schedule_skip_near
  CMP #70
  BCC @schedule_done
  CMP #105
  BCC @schedule_skip_near
  CMP #114
  BCC @schedule_done
schedule_skip_near:
  INC $8C
  LDA $8B
  SEC
  SBC #1
  STA $8A
  PLA
  PLA
  JMP @ray_step
schedule_done:
  RTS

event_class:
  LDA @event_fine,X
  CMP #3
  BNE @event_class_done
  LDA $56
  BEQ @event_class_done
  CMP #12
  BEQ @gate_aligned
  LDA #1
  RTS
gate_aligned:
  LDA #0
event_class_done:
  RTS

; Each leaf gives four exit planes. Intersection times use ceil(delta / v)
; with the same fixed-point grid as world_point. The smaller time wins.
exit_time:
  BIT $80
  BMI @exit_west
  LDA @event_right,X
  SEC
  SBC $90
  TAY
  BCS @cross_x
  BCC @no_cross_x
exit_west:
  LDA $90
  SEC
  SBC @event_left,X
  TAY
  LDA $92
  SBC #0
  BNE @no_cross_x
  INY
  BNE @cross_x
no_cross_x:
  LDA #255
  BNE @time_x_ready
cross_x:
  LDA ($82),Y
time_x_ready:
  STA $8E
  BIT $81
  BMI @exit_north
  LDA @event_south,X
  SEC
  SBC $91
  TAY
  BCS @cross_y
  BCC @no_cross_y
exit_north:
  LDA $91
  SEC
  SBC @event_north,X
  TAY
  LDA $93
  SBC #0
  BNE @no_cross_y
  INY
  BNE @cross_y
no_cross_y:
  LDA #255
  BNE @earlier_exit
cross_y:
  LDA ($84),Y
earlier_exit:
  CMP $8E
  BCC @time_done
  LDA $8E
time_done:
  RTS
