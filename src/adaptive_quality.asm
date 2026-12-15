; Adaptive quality governor. Count vblanks across the rendering work, leaving
; upload-buffer waits out of the observation. Both modes share the projection.
; $B4=quality, $B5=streak, $B6=start, $B7=last cost, $B8=cooldown,
; $B9=failed-high lock, $BA..$BC=lock pose, $BD=has measurement.

adaptive_quality:
  LDA $00
  CMP #112
  BCC @quality_budget
  LDA $01
  CMP #56
  BCC @quality_budget
  CMP #85
  BCS @quality_budget
  ; Stabilize both routes through the overlapping bridge/spillway geometry.
  LDA #0
  STA $B4
  STA $B5
  STA $B8
  STA $B9
  RTS
quality_budget:
  LDA $BD
  BNE @quality_ready
  RTS
quality_ready:
  LDA $B8
  BEQ @quality_mode
  DEC $B8
  RTS
quality_mode:
  LDA $B4
  BEQ @quality_low
  LDA $B7
  CMP #8
  BCC @clear_streak
  INC $B5
  LDA $B5
  CMP #3
  BCC @quality_done
  LDA #0
  STA $B4
  STA $B5
  LDA #1
  STA $B9
  LDA $00
  STA $BA
  LDA $01
  STA $BB
  LDA $02
  STA $BC
  LDA #6
  STA $B8
  RTS
quality_low:
  LDA $B9
  BEQ @quality_try
  LDA $00
  SEC
  SBC $BA
  JSR @quality_abs
  CMP #12
  BCS @quality_unlock
  LDA $01
  SEC
  SBC $BB
  JSR @quality_abs
  CMP #12
  BCS @quality_unlock
  LDA $02
  SEC
  SBC $BC
  AND #63
  CMP #33
  BCC @quality_angle
  EOR #63
  CLC
  ADC #1
quality_angle:
  CMP #6
  BCC @quality_done
quality_unlock:
  LDA #0
  STA $B9
quality_try:
  ; More than eight samples per 32-ray column predicts a costly high
  ; pass even when the last low pass landed on a lucky vblank boundary.
  LDA $B0
  BNE @clear_streak
  LDA $B7
  CMP #7
  BCS @clear_streak
  INC $B5
  LDA $B5
  CMP #4
  BCC @quality_done
  LDA #1
  STA $B4
  LDA #6
  STA $B8
clear_streak:
  LDA #0
  STA $B5
quality_done:
  RTS
quality_abs:
  BPL @quality_abs_done
  EOR #$FF
  CLC
  ADC #1
quality_abs_done:
  RTS

draw_adaptive_glyph:
  LDA $B4
  BEQ @glyph32
  LDA @adaptive_title48,Y
  RTS
glyph32:
  LDA @adaptive_title32,Y
  RTS

; Project one shared ceiling row for each depth using this frame's
; eye height and pitch. The page number is also the cache index.
cache_ceiling:
  LDA #0
  STA $28
  LDX #$80
cache_depth:
  STX $29
  LDA #120
  JSR @project
  STA $06C0,X
  INX
  CPX #$9C
  BNE @cache_depth
  RTS
