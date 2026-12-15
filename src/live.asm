; Live first-person renderer for the Ricoh 2A03.
; $00..$03 camera X,Y, angle, and floor. XY are 4.4, elevation is 3.5.
; $04 draw-buffer page, $05 ray column, $06/$07 destination pointer.
; $0e controller, $0f drone removed, $10 aim, $11 muzzle flash, $14 latch.
; $19 window height, $1a target. $1b lift height, $48 target, $49 delay.
; $1c/$1d next position, $1e/$1f movement vector.
; $20..$23 ray point X,Y and sub-coordinate X,Y.
; $24..$27 ray step X hi/lo, Y hi/lo. $28/$29 projection pointer.
; $2a/$2b uncovered interval [top,bottom). $2c/$2d floor and last floor.
; $2e ceiling, $2f fill color, $30 projected edge, $31 depth.
; $32/$33 drone interval, $34 drone seen, $35/$36 view vector pointer.
; $37 view hit flag, $38..$3a scratch, $3b pitch, $3c/$3d window trim.
; $40..$4f reserved for NMI. $40 pending stripes, $41/$42 source.
; $43/$44 VRAM low/high, $45 visible nametable, $46 published frame count.
; $47 sound command. $4A shot height, $4B ray blocked, $4C shot reached.
; $51/$52 bridge occlusion interval, $53/$54 temporary projected interval. $0200/$0400 tile buffers, $0600 OAM, $0700 column.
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
first_blank:
  BIT $2002
  BPL @first_blank
  TXA
clear_ram:
  STA $00,X
  STA $0200,X
  STA $0300,X
  STA $0400,X
  STA $0500,X
  STA $0600,X
  STA $0700,X
  INX
  BNE @clear_ram
second_blank:
  BIT $2002
  BPL @second_blank
  STX $A000
map_chr:
  STX $8000
  LDA @chr_banks,X
  STA $8001
  INX
  CPX #$06
  BNE @map_chr
  LDA #$06
  STA $8000
  LDA #$00
  STA $8001
  LDA #$07
  STA $8000
  LDA #$01
  STA $8001
  LDA #$3F
  STA $2006
  LDA #$00
  STA $2006
  LDX #$00
palette_loop:
  LDA @colors,X
  STA $2007
  INX
  CPX #$20
  BNE @palette_loop
  LDA #$20
  STA $2006
  LDA #$00
  STA $2006
  TAY
  LDX #$08
clear_vram:
  STA $2007
  INY
  BNE @clear_vram
  DEX
  BNE @clear_vram
  LDA #$F8
hide_sprites:
  STA $0600,X
  INX
  BNE @hide_sprites
  LDA #$01
  STA $4015
  LDA #$02
  STA $04
  LDA #$88
  STA $2000
restart:
  LDA #146
  STA $00
  LDA #89
  STA $01
  LDA #16
  STA $02
  LDA #8
  STA $3B
  LDA #8
  STA $03
  LDA #5
  STA $1B
  STA $48
  LDA #0
  STA $49
  LDA #9
  STA $19
  STA $1A
  LDA #0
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
main:
  JSR @input
  LDA $0E
  AND #$10
  BEQ @actions
  JMP @restart
actions:
  LDA #0
  STA $11
  STA $17
  LDA $0E
  EOR $14
  AND $0E
  STA $38
  LDA $0E
  STA $14
  LDA $38
  AND #$40
  BEQ @shot
  LDA $00
  CMP #150
  BCC @window_toggle
  LDA $01
  CMP #83
  BCC @window_toggle
  LDA $57
  BEQ @flood_target_open
  LDA #0
  BEQ @flood_set_target
flood_target_open:
  LDA #12
flood_set_target:
  STA $57
  LDA #1
  STA $58
  BNE @shot
window_toggle:
  LDA $1A
  EOR #$0A
  STA $1A
shot:
  LDA $38
  BPL @gate
  INC $11
  INC $17
  LDA $10
  BEQ @gate
  LDA $6D
  CMP #2
  BEQ @shoot_mirror_drone
  STA $0F
  INC $17
  BNE @gate
shoot_mirror_drone:
  LDA #1
  STA $6C
  INC $17
gate:
  JSR @advance_flood
  LDA $19
  CMP $1A
  BEQ @lift_action
  BCC @raise_gate
  DEC $19
  BCS @lift_action
raise_gate:
  INC $19
lift_action:
  LDA $38
  AND #$20
  BEQ @lift_tick
  LDA $48
  EOR #5
  STA $48
  LDA #1
  STA $49
lift_tick:
  LDA $1B
  CMP $48
  BEQ @turn_left
  DEC $49
  BNE @turn_left
  BCC @lift_raise
  DEC $1B
  BCS @lift_changed
lift_raise:
  INC $1B
lift_changed:
  LDA #6
  STA $49
  LDA $17
  BNE @carry_rider
  LDA #3
  STA $17
carry_rider:
  LDY $00
  LDA $01
  JSR @lift_bounds
  BCC @turn_left
  LDA $1B
  ASL A
  ASL A
  ASL A
  STA $03
turn_left:
  LDA $0E
  AND #$02
  BEQ @turn_right
  DEC $02
turn_right:
  LDA $0E
  AND #$01
  BEQ @turn_done
  INC $02
turn_done:
  LDA $02
  AND #$3F
  STA $02
  TAX
  LDA $0E
  AND #$0C
  BNE @move_input
  JMP @render
move_input:
  LDY @move_x,X
  LDA @move_y,X
  STA $1F
  STY $1E
  LDA $0E
  AND #$04
  BEQ @move
  LDA #0
  SEC
  SBC $1E
  STA $1E
  LDA #0
  SEC
  SBC $1F
  STA $1F
move:
  LDA $00
  CLC
  ADC $1E
  STA $20
  STA $1C
  LDA $01
  CLC
  ADC $1F
  STA $21
  STA $1D
  CMP #4
  BCC @render
  CMP #140
  BCS @render
  LDA $20
  CMP #4
  BCC @render
  CMP #220
  BCS @render
  JSR @bsp
  STX $3E
  TAY
  BMI @render
  TXA
  AND #15
  CMP #15
  BNE @render
  STY $3F
  JSR @bridge_bounds
  BCC @candidate_floor
  LDA $03
  CMP #64
  BCC @bridge_clearance
  LDY #@bridge_roof
  STY $3F
  LDA #15
  STA $3E
  BNE @candidate_floor
bridge_clearance:
  LDA $3F
  CMP #29
  BCS @render
candidate_floor:
  LDY $3F
  TYA
  SEC
  SBC $03
  BEQ @accept_move
  CMP #9
  BCC @check_lift_edge
  CMP #248
  BCC @render
check_lift_edge:
  BIT $3E
  BMI @render
  STY $3F
  LDY $00
  LDA $01
  JSR @lift_bounds
  BCS @render
  LDY $3F
accept_move:
  STY $03
  LDA $1C
  STA $00
  LDA $1D
  STA $01

render:
  LDA $03
  CLC
  ADC #32
  STA $4A
  ADC #2
  STA $50
  LDA #0
  STA $05
  STA $37
  STA $4E
  STA $5E
  STA $6E
  STA $70
  STA $71
  LDX #8
  LDA $00
  CMP #128
  BCC @ease_pitch
  LDA $02
  CMP #9
  BCC @ease_pitch
  CMP #24
  BCS @pitch_uphill
  LDA $01
  CMP #100
  BCS @ease_pitch
  LDX #13
  LDA $03
  CMP #@bridge_roof
  BCC @ease_pitch
  LDX #21
  BNE @ease_pitch
pitch_uphill:
  CMP #40
  BCC @ease_pitch
  CMP #57
  BCS @ease_pitch
  LDA $00
  CMP #160
  BCC @ease_pitch
  LDA $01
  CMP #57
  BCC @ease_pitch
  LDX #5
ease_pitch:
  CPX $3B
  BEQ @pitch_done
  BCC @pitch_reduce
  INC $3B
  BNE @pitch_done
pitch_reduce:
  DEC $3B
pitch_done:
  LDA $02
  LSR A
  LSR A
  LSR A
  STA $35
  LDA $02
  ASL A
  ASL A
  ASL A
  ASL A
  ASL A
  STA $36
draw_column:
  LDA $35
  CLC
  ADC #$A0
  STA $39
  LDA $36
  STA $38
  LDY $05
  LDA ($38),Y
  STA $25
  LDA $39
  CLC
  ADC #8
  STA $39
  LDA ($38),Y
  STA $24
  LDA $39
  CLC
  ADC #8
  STA $39
  LDA ($38),Y
  STA $27
  LDA $39
  CLC
  ADC #8
  STA $39
  LDA ($38),Y
  STA $26
  JSR @trace
  JSR @pack_column
  INC $05
  LDA $05
  CMP #32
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

; Traverse the horizontal BSP. A is fine floor height, X packs sector flags
; and the ceiling in quarter units. Solid leaves return $ff in A. The diagonal
; node compares against the integer intercept of its line at X.
bsp:
  LDY $20
  CPY #224
  BCS @bsp_edge
  LDA $21
  CMP #144
  BCC @bsp_inside
bsp_edge:
  LDA #$FF
  RTS
bsp_inside:
  ; Above the firing slot and floodgate only the west approach cuts
  ; across the three large floor regions. Drop into the same leaves.
  CMP #82
  BCS @bsp_south
  CPY #91
  BCS @bsp_north_east
  JMP @west
bsp_north_east:
  CPY #160
  BCC @bsp_north_center
  JMP @spillway_sector
bsp_north_center:
  JMP @main_room
bsp_south:
  ; South of the bridge, the western floor is below the overlook.
  ; Only the lift enclosure and its firing slot interrupt that floor.
  CPY #91
  BCS @east_basin
  JMP @check_old_slot
east_basin:
  CMP #103
  BCC @bsp_other
  CPY #154
  BCC @bsp_other
  CPY #202
  BCS @bsp_other
  JSR @flood_panel
  BCS @panel_leaf
  LDY $20
  LDA $21
  CMP #116
  BCS @bsp_other
  CPY #164
  BCC @solid
  CPY #195
  BCC @bsp_other
  CPY #200
  BCC @solid
bsp_other:
  CMP #104
  BCC @check_old_slot
  CMP #112
  BCS @try_mirror_plane
  CPY #103
  BCC @try_mirror_plane
  CPY #139
  BCC @solid
try_mirror_plane:
  CPY #138
  BCC @check_old_slot
  CPY #154
  BCS @check_old_slot
  ; One face of the 45-degree panel lies exactly on x+y=268.
  TYA
  CLC
  ADC $21
  BCC @mirror_outside
  CMP #12
  BCC @mirror_outside
  CMP #24
  BCS @mirror_outside
  LDA #$FD
  RTS
mirror_outside:
  LDA $21
check_old_slot:
  CMP #82
  BCC @main_room
  CMP #126
  BCS @main_room
  CPY #42
  BCC @main_room
  CPY #86
  BCS @main_room
  CPY #52
  BCC @solid
  CPY #76
  BCS @solid
  CMP #116
  BCS @solid
  CMP #92
  BCC @drone_slot
  JMP @lower
drone_slot:
  ; The slot has a solid sill and a transparent upper pane.
  LDX #$4B
  LDA $48
  BEQ @slot_clear
  LDA $1B
  CMP #5
  BEQ @slot_clear
  LDA #56
  RTS
slot_clear:
  LDA #40
  RTS
panel_leaf:
  LDA #$FE
  RTS
solid:
  LDA #$FF
  RTS
main_room:
  CPY #112
  BCC @central_room
  CPY #136
  BCS @east_landing
  CMP #40
  BCC @central_room
  CMP #64
  BCS @central_room
  SEC
  SBC #40
  TAY
  LDX #$1F
  LDA @west_approach,Y
  RTS
east_landing:
  CPY #200
  BCC @central_room
  CMP #82
  BCC @central_room
  CMP #117
  BCS @lower
  SEC
  SBC #82
  TAY
  LDX #$1F
  LDA @east_approach,Y
  RTS
central_room:
  CPY #91
  BCC @west
  CPY #101
  BCS @east
  CMP #58
  BCC @west
  CMP #126
  BCS @lower
  CMP #71
  BCC @partition_solid
  CMP #110
  BCS @partition_solid
  LDX $19
  CPX #4
  BCC @partition_solid
  LDA #24
  RTS
partition_solid:
  LDA #$FF
  RTS
east:
  CPY #128
  BCC @west
  CPY #160
  BCS @spillway_sector
  TAY
  LDX #15
  LDA @stair_height,Y
  RTS
spillway_sector:
  TAY
  LDX #$2F
  LDA @spillway_height,Y
  RTS
west:
  CMP @diagonal,Y
  BCC @upper
  JSR @lift_bounds
  BCC @lower
  LDX #$8F
  LDA $1B
  ASL A
  ASL A
  ASL A
  RTS
upper:
  LDX #15
  LDA #40
  RTS
lower:
  LDX #15
  LDA #0
  RTS

; Feet and ray hits share the same polygon, its north edge is the deck cut.
lift_bounds:
  CPY #48
  BCC @lift_outside
  CPY #80
  BCS @lift_outside
  CMP @diagonal,Y
  BCC @lift_outside
  CMP #82
  BCS @lift_outside
  SEC
  RTS
lift_outside:
  CLC
  RTS

; The walkable top and the renderer share the same horizontal slab footprint.
bridge_bounds:
  LDA $20
  CMP #@bridge_west
  BCC @bridge_out
  LDA $21
  CMP #@bridge_near
  BCC @bridge_out
  CMP #@bridge_far
  BCS @bridge_out
  SEC
  RTS
bridge_out:
  CLC
  RTS

trace:
  LDA $00
  STA $20
  LDA $01
  STA $21
  LDA #0
  STA $22
  STA $23
  STA $28
  STA $2A
  STA $31
  STA $34
  STA $4B
  STA $4C
  STA $52
  STA $64
  STA $66
  STA $6F
  LDA #32
  STA $51
  LDA #$FF
  STA $3C
  STA $3D
  LDA $03
  STA $2D
  STA $2C
  LDA #$80
  STA $29
  LDA #32
  STA $2B
ray_step:
  LDA $20
  STA $61
  LDA $21
  STA $62
  LDA $22
  CLC
  ADC $25
  STA $22
  LDA $20
  ADC $24
  STA $20
  LDA $23
  CLC
  ADC $27
  STA $23
  LDA $21
  ADC $26
  STA $21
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
sector:
  STA $2C
  STX $2E
  LDA $21
  CMP #@bridge_near
  BCC @sector_project
  CMP #@bridge_far
  BCS @sector_project
  LDA $20
  CMP #@bridge_west
  BCC @sector_project
  JSR @clip_bridge
sector_project:
  LDX $2E
  TXA
  AND #15
  ASL A
  ASL A
  ASL A
  TAY
  LDA $4A
  CMP $2C
  BCC @block_beam
  CPY $4A
  BEQ @block_beam
  BCC @block_beam
  CPX #$4B
  BNE @project_ceiling
  CMP #56
  BCC @project_ceiling
block_beam:
  INC $4B
project_ceiling:
  TYA
  JSR @project
  CMP $2B
  BCC @ceil_near
  LDA $2B
ceil_near:
  CMP $2A
  BCC @ground
  BEQ @ground
  TAX
  LDA $2E
  AND #15
  CMP #15
  BEQ @ceiling_light
  LDA #1
  BNE @ceil_fill
ceiling_light:
  LDA $20
  AND #$3F
  CMP #5
  LDA #0
  BCS @ceil_fill
  LDA #2
ceil_fill:
  LDY $2A
  STX $2A
ceil_loop:
  STA $0700,Y
  INY
  CPY $2A
  BNE @ceil_loop
ground:
  LDA $2C
  JSR @project
  CMP $2A
  BCS @floor_near
  LDA $2A
floor_near:
  CMP $2B
  BCC @floor_visible
  JMP @span_done
floor_visible:
  STA $30
  LDA $2E
  CMP #$1F
  BNE @test_water_floor
  LDA $21
  AND #8
  BEQ @approach_dark
  LDA #2
  BNE @approach_sector
approach_dark:
  LDA #1
approach_sector:
  JMP @floor_fill
test_water_floor:
  CMP #$2F
  BNE @floor_other
  JMP @spillway_shade
floor_other:
  LDA $2C
  CMP $2D
  BCC @floor_shade
  BEQ @floor_shade
  LDA $2E
  AND #15
  CMP #15
  BEQ @raised_deck
  ; The aperture sill stays dark beneath the pale trim.
  LDY $30
  LDA #3
  STA $0700,Y
  INY
  CPY $2B
  BEQ @sill_done
  STY $30
  LDA #2
  BNE @floor_fill
sill_done:
  STY $2B
  JMP @span_done
raised_deck:
  BIT $2E
  BMI @floor_shade
  LDA #2
  BNE @floor_fill
floor_shade:
  LDA $2E
  BPL @ordinary_floor
  LDA $20
  EOR $21
  AND #4
  BEQ @lift_dark
  LDA #3
  BNE @floor_fill
lift_dark:
  LDA #1
  BNE @floor_fill
ordinary_floor:
  LDA $20
  CMP #128
  BCC @checker
  LDA $21
  CMP #40
  BCC @checker
  CMP #100
  BCS @checker
  LDY $21
  LDA @stair_ink,Y
  BNE @floor_fill
checker:
  LDA $20
  EOR $21
  AND #$10
  BEQ @second_shade
first_shade:
  LDA #1
  BNE @floor_fill
second_shade:
  LDA #2
floor_fill:
  LDY $2B
floor_loop:
  DEY
  STA $0700,Y
  CPY $30
  BNE @floor_loop
  STY $2B
span_done:
  LDA $2A
  CMP $2B
  BCC @check_drone
  JMP @finish
check_drone:
  LDA $2E
  AND #15
  CMP #15
  BEQ @drone_state
  LDA $3C
  BPL @drone_state
  LDA $2B
  STA $3C
  LDA $2A
  STA $3D
drone_state:
  LDA $20
  CMP #114
  BCS @next_point
  LDA $34
  BNE @next_point
  LDA $20
  CMP #105
  BCC @old_drone_test
  LDA $6C
  BNE @next_point
  LDA $21
  CMP #115
  BCC @next_point
  CMP #129
  BCS @next_point
  LDA #2
  BNE @record_drone_sample
old_drone_test:
  LDA $0F
  BNE @next_point
  LDA $20
  CMP #54
  BCC @next_point
  CMP #70
  BCS @next_point
  LDA $21
  CMP #99
  BCC @next_point
  CMP #109
  BCS @next_point
  LDA #1
record_drone_sample:
  STA $6F
  JSR @sample_drone
next_point:
  LDA $2C
  STA $2D
  INC $29
  INC $31
  LDA $31
  CMP #28
  BCS @wall
  JMP @ray_step

paint_gate:
  INC $5E
  LDA $2A
  CMP $2B
  BEQ @gate_column_done
  TAY
  LDA $20
  EOR $21
  AND #4
  BEQ @gate_dark
  LDA #2
  BNE @gate_rib_color
gate_dark:
  LDA #1
gate_rib_color:
  STA $2F
gate_face:
  TYA
  AND #7
  CMP #3
  BEQ @gate_bar
  LDA $2F
  BNE @gate_color
gate_bar:
  LDA #3
gate_color:
  STA $0700,Y
  INY
  CPY $2B
  BNE @gate_face
gate_column_done:
  JMP @finish

wall:
  LDA $2A
  CMP $2B
  BEQ @finish
  TAY
  LDA $21
  CMP #144
  BCC @ordinary_wall
  LDA $20
  CMP #168
  BCC @ordinary_wall
  CMP #193
  BCS @ordinary_wall
  AND #7
  BNE @ordinary_wall
  LDA #3
  BNE @wall_color
ordinary_wall:
  LDA $20
  EOR $21
  AND #$1F
  CMP #3
  LDA #2
  BCS @wall_color
  LDA #1
wall_color:
  STA $2F
wall_loop:
  TYA
  AND #7
  BNE @wall_body
  LDA #1
  BNE @wall_pixel
wall_body:
  LDA $2F
wall_pixel:
  STA $0700,Y
  INY
  CPY $2B
  BNE @wall_loop
finish:
  LDY $3C
  CPY #32
  BCS @trim_top
  LDA #3
  STA $0700,Y
trim_top:
  LDY $3D
  BEQ @drone_draw
  CPY #32
  BCS @drone_draw
  DEY
  LDA #3
  STA $0700,Y
drone_draw:
  LDA $34
  BEQ @trace_done
  LDA $6F
  CMP #2
  BNE @count_old_drone
  LDA $64
  BEQ @count_direct
  INC $71
  BNE @draw_drone_ink
count_direct:
  INC $70
  BNE @draw_drone_ink
count_old_drone:
  INC $4E
draw_drone_ink:
  LDY $32
drone_loop:
  LDA #3
  CPY $38
  BNE @drone_ink
  LDA #1
drone_ink:
  STA $0700,Y
  INY
  CPY $33
  BNE @drone_loop
  LDA $64
  BNE @trace_done
  LDA $4C
  BEQ @trace_done
  LDA $05
  CMP #14
  BCC @trace_done
  CMP #18
  BCS @trace_done
  LDA $6F
  STA $6E
  LDA #1
  STA $37
trace_done:
  LDY $51
  CPY $52
  BCS @column_done
  LDA $03
  CMP #64
  BCC @shade_soffit
  LDA $20
  AND #8
  BEQ @deck_dark
  LDA #2
  BNE @bridge_fill
deck_dark:
  LDA #1
  BNE @bridge_fill
shade_soffit:
  LDA #1
bridge_fill:
  STA $0700,Y
  INY
  CPY $52
  BNE @bridge_fill
  ; Pale fascia makes both the near edge and underside visible at 32 columns.
  LDA #3
  LDX $03
  CPX #64
  BCS @bridge_fascia
  DEY
  JMP @bridge_draw_edge
bridge_fascia:
  LDY $51
bridge_draw_edge:
  STA $0700,Y
column_done:
  JMP @mirror_finish

; Project this sample's solid deck slab. Reserve only the covered interval,
; after clipping it against nearer ceiling and floor. Both sides of the
; interval can still receive geometry from farther along the ray.
clip_bridge:
  LDA $4A
  CMP #64
  BCC @slab_project
  CMP #73
  BCS @slab_project
  INC $4B
slab_project:
  LDA #@bridge_roof
  JSR @project
  CMP $2A
  BCS @slab_top
  LDA $2A
slab_top:
  STA $53
  LDA #64
  JSR @project
  CMP $2B
  BCC @slab_bottom
  LDA $2B
slab_bottom:
  STA $54
  CMP $53
  BCC @slab_done
  BEQ @slab_done
  CMP $52
  BCC @slab_test_top
  STA $52
slab_test_top:
  LDA $53
  CMP $51
  BCS @slab_done
  STA $51
slab_done:
  RTS

sample_drone:
  ; Narrow head and legs, wide arms in the middle. The nearest visible
  ; slice keeps the upper/lower clip interval that existed at its depth.
  LDA $6F
  CMP #2
  BNE @old_silhouette
  LDA $21
  CMP #119
  BCC @arms
  CMP #125
  BCS @arms
  BCC @drone_head
old_silhouette:
  LDA $20
  CMP #56
  BCC @arms
  CMP #63
  BCS @arms
drone_head:
  LDA #48
  LDX #0
  BEQ @project_drone
arms:
  LDA #32
  LDX #16
project_drone:
  JSR @project
  CMP $2A
  BCS @drone_top
  LDA $2A
drone_top:
  STA $32
  LDA #40
  JSR @project
  STA $38
  TXA
  JSR @project
  CMP $2B
  BCC @drone_bottom
  LDA $2B
drone_bottom:
  CMP $32
  BCC @drone_skip
  BEQ @drone_skip
  STA $33
  INC $34
  LDA $4B
  BNE @drone_skip
  LDA $32
  CMP #13
  BCS @drone_skip
  LDA $33
  CMP #13
  BCC @drone_skip
  INC $4C
drone_skip:
  RTS

; A is world elevation. X survives for the drone silhouette projection.
project:
  SEC
  SBC $50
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

; Longitudinal white rails and blue streaks make the plane readable.
spillway_shade:
  LDA $21
  CMP #40
  BCC @spillway_landing
  CMP #104
  BCS @spillway_landing
  CMP #100
  BCS @spillway_rail
  LDA $20
  CMP #164
  BCC @spillway_rail
  CMP #194
  BCS @spillway_rail
  AND #7
  CMP #3
  BCC @spillway_dark
  LDA #2
  JMP @floor_fill
spillway_dark:
  LDA #1
  JMP @floor_fill
spillway_rail:
  LDA #3
  JMP @floor_fill
spillway_landing:
  JMP @checker

pack_column:
  LDA #0
  STA $3A
pack_tile:
  LDA $3A
  ASL A
  TAY
  LDX $0700,Y
  LDA @top_bits,X
  STA $39
  LDX $0701,Y
  LDA @bottom_bits,X
  ORA $39
  PHA
  LDX $3A
  LDA @row_lo,X
  ORA $05
  STA $06
  LDA @row_hi,X
  CLC
  ADC $04
  STA $07
  LDY #0
  PLA
  STA ($06),Y
  INX
  STX $3A
  CPX #16
  BNE @pack_tile
  RTS

; The main thread publishes only completed RAM buffers. NMI transfers one
; stripe into the hidden nametable while the CPU renders the following view.
nmi:
  PHA
  TXA
  PHA
  TYA
  PHA
  INC $0D
  LDA $40
  BNE @transfer
  JMP @nmi_exit
transfer:
  BIT $2002
  LDA $44
  STA $2006
  LDA $43
  STA $2006
  LDY #0
vram_stripe:
  LDA ($41),Y
  STA $2007
  INY
  LDA ($41),Y
  STA $2007
  INY
  LDA ($41),Y
  STA $2007
  INY
  LDA ($41),Y
  STA $2007
  INY
  CPY #128
  BNE @vram_stripe
  TYA
  CLC
  ADC $41
  STA $41
  BCC @vram_offset
  INC $42
vram_offset:
  TYA
  CLC
  ADC $43
  STA $43
  BCC @stripe_done
  INC $44
stripe_done:
  DEC $40
  BNE @scroll_restore
  INC $46
  LDA $45
  EOR #1
  STA $45
  LDA #0
  STA $2003
  LDA #6
  STA $4014
  LDA #$1E
  STA $2001
  LDA $47
  BEQ @scroll_restore
  CMP #3
  BEQ @lift_motor
  CMP #2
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
  LDA #8
  STA $4003
  BNE @scroll_restore
lift_motor:
  LDA #$43
  STA $4000
  LDA #$B8
  STA $4002
  LDA #$0B
  STA $4003
scroll_restore:
  LDA $45
  ORA #$88
  STA $2000
  LDA #0
  STA $2005
  STA $2005
nmi_exit:
  PLA
  TAY
  PLA
  TAX
  PLA
irq:
  RTI

; A second HUD row reports the lift independently of the drone.
lift_hud:
  TXA
  CLC
  ADC #12
  TAX
  LDA $00
  STA $20
  LDA $01
  STA $21
  JSR @bridge_bounds
  BCC @hud_outside_bridge
  LDA $03
  CMP #64
  BCC @hud_under_bridge
  LDA #<@bridge
  LDY #>@bridge
  JMP @hud_lift_label
hud_under_bridge:
  LDA #<@under
  LDY #>@under
  JMP @hud_lift_label
hud_outside_bridge:
  LDA $00
  CMP #103
  BCC @hud_flood_check
  CMP #154
  BCS @hud_flood_check
  LDA $01
  CMP #84
  BCC @hud_flood_check
  LDA $6C
  BNE @hud_mirror_clear
  LDA $72
  BNE @hud_mirror_contact
  LDA #<@mirror_hud
  LDY #>@mirror_hud
  JMP @hud_lift_label
hud_mirror_contact:
  LDA #<@seen_hud
  LDY #>@seen_hud
  JMP @hud_lift_label
hud_mirror_clear:
  LDA #<@clear_hud
  LDY #>@clear_hud
  JMP @hud_lift_label
hud_flood_check:
  LDA $00
  CMP #150
  BCC @hud_architecture
  LDA $01
  CMP #83
  BCC @hud_architecture
  LDA $56
  CMP $57
  BCC @hud_flood_opening
  BNE @hud_flood_closing
  CMP #12
  BEQ @hud_flood_open
  LDA #<@flood_shut
  LDY #>@flood_shut
  JMP @hud_lift_label
hud_flood_open:
  LDA #<@flood_open
  LDY #>@flood_open
  JMP @hud_lift_label
hud_flood_opening:
  LDA #<@flood_opening
  LDY #>@flood_opening
  JMP @hud_lift_label
hud_flood_closing:
  LDA #<@flood_closing
  LDY #>@flood_closing
  JMP @hud_lift_label
hud_architecture:
  LDA $00
  CMP #200
  BCC @hud_try_spillway
  LDA #<@rise
  LDY #>@rise
  JMP @hud_lift_label
hud_try_spillway:
  LDA $00
  CMP #160
  BCC @hud_lift_state
  LDA $01
  CMP #100
  BCS @hud_basin
  LDA #<@spillway
  LDY #>@spillway
  BNE @hud_lift_label
hud_basin:
  LDA #<@basin
  LDY #>@basin
  BNE @hud_lift_label
hud_lift_state:
  LDA $1B
  CMP $48
  BCC @hud_ascending
  BNE @hud_descending
  LDA $1B
  BEQ @hud_lower
  LDA #<@lift_top
  LDY #>@lift_top
  BNE @hud_lift_label
hud_lower:
  LDA #<@lift_low
  LDY #>@lift_low
  BNE @hud_lift_label
hud_ascending:
  LDA #<@lift_up
  LDY #>@lift_up
  BNE @hud_lift_label
hud_descending:
  LDA #<@lift_down
  LDY #>@lift_down
hud_lift_label:
  STA $06
  STY $07
  LDA #$60
  STA $18
  LDY #0
lift_text:
  LDA #$B8
  STA $0600,X
  LDA ($06),Y
  STA $0601,X
  LDA #0
  STA $0602,X
  LDA $18
  STA $0603,X
  JSR @next_glyph
  CPY #8
  BNE @lift_text
  RTS


; $56 current angle (0..12), $57 requested angle, $58 tick interval,
; $59 saved angle, $5a..$5d per-angle boundary pointers.
advance_flood:
  LDA $56
  CMP $57
  BEQ @flood_idle
  DEC $58
  BNE @flood_idle
  STA $59
  BCC @flood_step_open
  DEC $56
  BCS @flood_check
flood_step_open:
  INC $56
flood_check:
  JSR @flood_install
  LDA $00
  STA $20
  LDA $01
  STA $21
  JSR @flood_panel
  BCC @flood_accept
  ; Reverse at the previous safe angle if the proposed panel overlaps feet.
  LDA $59
  STA $56
  ; Reopening or holding the angle keeps the player out of the swing path.
  LDA #12
  STA $57
  JSR @flood_install
flood_accept:
  LDA #2
  STA $58
  LDA $17
  BNE @flood_idle
  LDA $56
  AND #3
  BNE @flood_idle
  LDA #3
  STA $17
flood_idle:
  RTS

flood_install:
  LDX $56
  LDA @panel_low_lo,X
  STA $5A
  LDA @panel_low_hi,X
  STA $5B
  LDA @panel_high_lo,X
  STA $5C
  LDA @panel_high_hi,X
  STA $5D
  RTS

; Carry is set exactly where the hinged panel is solid at the current angle.
flood_panel:
  LDA $20
  SEC
  SBC #158
  CMP #44
  BCS @panel_miss
  TAY
  LDA $21
  CMP ($5A),Y
  BCC @panel_miss
  CMP ($5C),Y
  BCS @panel_miss
  SEC
  RTS
panel_miss:
  CLC
  RTS


; Reflect position and direction in x+y=268. Reflecting the complete
; 8.8 sample keeps the distance index intact for the second leg of the ray.
reflect:
  LDA $64
  BNE @mirror_opaque
  LDA $61
  CLC
  ADC $62
  BCC @mirror_front
  CMP #12
  BCS @mirror_opaque
mirror_front:
  LDA #84
  JSR @project
  CMP $2A
  BCS @mirror_top
  LDA $2A
mirror_top:
  STA $65
  LDA #12
  JSR @project
  CMP $2B
  BCC @mirror_bottom
  LDA $2B
mirror_bottom:
  STA $66
  CMP $65
  BCC @mirror_opaque
  BEQ @mirror_opaque
  LDA $20
  CMP #140
  BCC @mirror_stile
  CMP #152
  BCS @mirror_stile
  JMP @mirror_bounce
mirror_stile:
  LDA #2
  STA $64
mirror_opaque:
  JMP @wall
mirror_bounce:
  INC $64
  LDA #0
  STA $4C
  STA $34
  LDY $2A
  LDA #2
mirror_wall_top:
  CPY $65
  BCS @mirror_wall_bottom_start
  STA $0700,Y
  INY
  BNE @mirror_wall_top
mirror_wall_bottom_start:
  LDY $66
mirror_wall_bottom:
  CPY $2B
  BCS @mirror_set_bounds
  STA $0700,Y
  INY
  BNE @mirror_wall_bottom
mirror_set_bounds:
  LDA $65
  STA $2A
  LDA $66
  STA $2B
  LDX $20
  LDY $22
  LDA #0
  SEC
  SBC $23
  STA $22
  LDA #12
  SBC $21
  STA $20
  STX $67
  STY $68
  LDA #0
  SEC
  SBC $68
  STA $23
  LDA #12
  SBC $67
  STA $21
  LDX $24
  LDY $25
  LDA #0
  SEC
  SBC $27
  STA $25
  LDA #0
  SBC $26
  STA $24
  STX $67
  STY $68
  LDA #0
  SEC
  SBC $68
  STA $27
  LDA #0
  SBC $67
  STA $26
  JMP @next_point

mirror_finish:
  LDA $64
  BEQ @mirror_done
  CMP #2
  BEQ @draw_stile
  LDY $65
mirror_tint:
  LDX $0700,Y
  LDA @tinted,X
  STA $0700,Y
  INY
  CPY $66
  BNE @mirror_tint
  LDA #3
  LDY $65
  STA $0700,Y
  LDY $66
  DEY
  STA $0700,Y
mirror_done:
  RTS
draw_stile:
  LDY $65
  LDA #3
stile_row:
  STA $0700,Y
  INY
  CPY $66
  BNE @stile_row
  RTS
tinted:
  .byte 1,0,1,3
