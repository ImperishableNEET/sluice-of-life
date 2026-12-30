; $CC held pad, $CD/$CE pending edges, $CF producer bank, $D0 pad scratch.
; Read the controller after the NMI's last PPU write, even on idle frames.
; The title reads directly while NMI is disabled.
sample_pad:
  LDA #1
  STA $4016
  STA $D0
  LSR A
  STA $4016
sample_bit:
  LDA $4016
  LSR A
  ROL $D0
  BCC @sample_bit
  LDX $CF
  LDA $CC
  EOR $D0
  AND $D0
  ORA $CD,X
  STA $CD,X
  LDA $D0
  STA $CC
  RTS

; Hand NMI the other mailbox before clearing this one. A tap and release
; during a slow draw still produces one step or one action on the next tick.
consume_pad:
  LDA $CF
  TAX
  EOR #1
  STA $CF
  LDA $CD,X
  STA $38
  ORA $CC
  STA $0E
  LDA #0
  STA $CD,X
  LDA $38
  AND #16
  RTS

; $D1 completion mask survives retries and chapter changes, $D2 hint
; offset, $D3 one-time award. Check only the active chapter's objective.
mission:
  LDA #0
  STA $D3
  LDA $D6
  BEQ @mission_checkpoint
  INC $D7
  LDA $D1
  AND #2
  BEQ @mission_checkpoint
  LDA $D8
  CMP #64
  BCS @mission_checkpoint
  INC $D8
mission_checkpoint:
  LDX $A8
  LDA @bits,X
  AND $D1
  BEQ @choose_goal
  JMP @done_hint
choose_goal:
  CPX #0
  BEQ @deck_goal
  CPX #1
  BEQ @gate_goal
  CPX #2
  BNE @try_lift
  JMP @corner_goal
try_lift:
  CPX #3
  BNE @try_shutter
  JMP @lift_goal
try_shutter:
  CPX #4
  BNE @stair_goal
  JMP @shutter_goal
stair_goal:
  LDY #@hint_stairs
  LDA $00
  CMP #128
  BCC @early_hint
  CMP #160
  BCS @early_hint
  LDA $01
  CMP #100
  BCC @early_hint
  LDA $03
  BEQ @early_award
  BNE @early_hint
deck_goal:
  LDY #@hint_bridge
  LDA $03
  CMP #@bridge_roof
  BNE @deck_approach
  LDA $01
  CMP #64
  BCC @early_hint
  CMP #82
  BCS @early_hint
  LDA $00
  CMP #182
  BCC @early_award
  BCS @early_hint
deck_approach:
  LDA $00
  CMP #200
  BCC @gate_prompt
  LDY #@hint_ramp
  BCS @early_hint
early_hint:
  STY $D2
  RTS
early_award:
  JMP @award
gate_goal:
  LDY #@hint_pass
  LDA $00
  CMP #164
  BCC @hint_ready
  CMP #195
  BCS @hint_ready
  LDA $01
  CMP #116
  BCC @gate_prompt
  LDA $56
  BNE @award
  BEQ @hint_ready
gate_prompt:
  LDA $01
  CMP #83
  BCC @hint_ready
  CMP #116
  BCS @hint_ready
  LDA $00
  CMP #150
  BCC @hint_ready
  LDY #@hint_open
  LDA $57
  BEQ @hint_ready
  LDY #@hint_pass
  BNE @hint_ready
corner_goal:
  LDA $6C
  BNE @award
  LDY #@hint_fire
  LDA $10
  BNE @hint_ready
  LDY #@hint_corner
  LDA $00
  CMP #112
  BCC @hint_ready
  CMP #136
  BCS @hint_ready
  LDA $01
  CMP #40
  BCC @west_landing_hint
  CMP #82
  BCS @hint_ready
  LDY #@hint_north
  BNE @hint_ready
west_landing_hint:
  LDY #@hint_east
  BNE @hint_ready
lift_goal:
  LDA $0F
  BNE @award
  JSR @on_lift
  BCC @approach_lift
  JSR @lift_powered
  BEQ @approach_lift
  LDY #@hint_fire
  LDA $10
  BNE @hint_ready
  LDY #@hint_select
  LDA $1B
  CMP $48
  BEQ @hint_ready
  LDY #@hint_slot
  BNE @hint_ready
approach_lift:
  LDY #@hint_lift
  BNE @hint_ready
shutter_goal:
  LDY #@hint_close
  LDA $19
  CMP #3
  BEQ @award
hint_ready:
  STY $D2
  RTS
award:
  LDA @bits,X
  ORA $D1
  STA $D1
  STA $D3
  LDA $D6
  BEQ @done_hint
  LDA $D1
  CMP #63
  BEQ @done_hint
  LDA @next_objective,X
  STA $A8
  LDY #@hint_clear
  JMP @hint_ready
next_objective:
  .byte 2,0,4,5,3,5
done_hint:
  LDY #@hint_clear
  LDA $D1
  CMP #63
  BNE @hint_ready
  LDY #@hint_finish
  LDA $D6
  BEQ @hint_ready
  LDA $D9
  BEQ @exit_open
  DEC $D9
  DEC $D9
  LDY #@hint_exit
  BNE @hint_ready
exit_open:
  LDA $DA
  BNE @hint_ready
  LDA $00
  CMP #136
  BCC @exit_hint
  CMP #153
  BCS @exit_hint
  LDA $01
  CMP #120
  BCC @exit_hint
  INC $DA
  BNE @hint_ready
exit_hint:
  LDY #@hint_exit
  BNE @hint_ready

; The upper rail is six lamps. Orange marks the current checkpoint.
; A hollow lamp fills permanently on completion. No extra sprite DMA.
rail:
  LDA #0
  STA $E5
  LDX #108
  LDY #0
  LDA #104
  STA $18
rail_lamp:
  LDA #15
  STA $0600,X
  LDA @bits,Y
  AND $D1
  BEQ @lamp_empty
  INC $E5
  LDA #51
  BNE @lamp_shape
lamp_empty:
  LDA #50
lamp_shape:
  STA $0601,X
  LDA #0
  CPY $A8
  BNE @lamp_color
  LDA #1
lamp_color:
  STA $0602,X
  LDA $18
  STA $0603,X
  JSR @next_glyph
  CPY #6
  BNE @rail_lamp
  RTS
bits:
  .byte 1,2,4,8,16,32

; A short pulse confirms each goal. The last uses a higher, longer note.
; Play it on pulse 2 to preserve the drone hit on pulse 1.
award_note:
  LDA #0
  STA $4005
  LDA #$83
  STA $4004
  LDA $D3
  CMP #63
  BEQ @final_note
  LDA #$54
  LDX #$18
  BNE @play_award
final_note:
  LDA #$38
  LDX #$28
play_award:
  STA $4006
  STX $4007
  RTS

; One press operates the machinery within reach. Lift coordinates match
; the platform collision bounds. Gate and shutter have disjoint zones.
on_lift:
  LDY $00
  LDA $01
  JMP @lift_bounds
lift_powered:
  LDA $D6
  BEQ @scene_lift
  LDA $D1
  AND #16
  RTS
scene_lift:
  LDA #1
  RTS
use_machinery:
  JSR @on_lift
  BCC @use_gate
  JSR @lift_powered
  BEQ @use_done
use_lift:
  LDA $48
  EOR #5
  STA $48
  LDA #1
  STA $49
  RTS
use_gate:
  LDA $00
  CMP #154
  BCC @use_shutter
  CMP #202
  BCS @use_done
  LDA $01
  CMP #83
  BCC @use_done
  CMP #134
  BCS @use_done
  LDA $57
  EOR #12
  STA $57
  LDA #1
  STA $58
  RTS
use_shutter:
  CMP #103
  BCC @use_done
  CMP #139
  BCS @use_done
  LDA $01
  CMP #71
  BCC @use_done
  CMP #104
  BCS @use_done
  LDA $1A
  EOR #10
  STA $1A
use_done:
  RTS

draw_progress_glyph:
  CPY #1
  BNE @progress_label
  LDA $E5
  CLC
  ADC #@digit_zero
  RTS
progress_label:
  LDA @progress_caption,Y
  RTS
