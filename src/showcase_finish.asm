; Startup text uses the existing font in the sprite pattern bank as a
; background. Restore the game bank before the first nametable upload.
controls_card:
  ; Brighter cyan for title labels. Restore the room palette on exit.
  LDA #$3F
  STA $2006
  LDA #2
  STA $2006
  LDA #$2C
  STA $2007
  LDX #0
controls_line:
  LDA @card_hi,X
  STA $2006
  LDA @card_lo,X
  STA $2006
  LDA @card_text_lo,X
  STA $06
  LDA @card_text_hi,X
  STA $07
  LDY #0
controls_letter:
  LDA ($06),Y
  CMP #255
  BEQ @controls_next
  STA $2007
  INY
  BNE @controls_letter
controls_next:
  INX
  CPX #@card_count
  BNE @controls_line
controls_vblank:
  BIT $2002
  BPL @controls_vblank
  LDA #$10
  STA $2000
  LDA #0
  STA $2005
  STA $2005
  LDA #$0A
  STA $2001
  LDA #1
  STA $CB
  LDA #0
  STA $D4
  STA $D5
  STA $0D
  LDA #$90
  STA $2000
controls_input_frame:
  LDA $0D
  BEQ @controls_input_frame
  DEC $0D
  BIT $2002
  ; Two vblanks per logo frame. R3/R4 cover tiles 64..191 only.
  INC $D5
  LDA $D5
  CMP #240
  BCC @phase_ready
  LDA #0
  STA $D5
phase_ready:
  AND #$FE
  CLC
  ADC #8
  JSR @logo_banks
  ; Toggle only the final prompt every 32 vblanks. Restore scrolling
  ; after addressing the nametable, before rendering resumes.
  INC $D4
  LDA $D4
  AND #31
  BNE @poll_title
  LDX #@prompt_row
  LDA @card_hi,X
  STA $2006
  LDA @card_lo,X
  STA $2006
  LDY #0
blink_letter:
  LDA ($06),Y
  CMP #255
  BEQ @blink_done
  TAX
  LDA $D4
  AND #32
  BNE @blank_letter
  TXA
  JMP @write_letter
blank_letter:
  LDA #0
write_letter:
  STA $2007
  INY
  BNE @blink_letter
blink_done:
  LDA #$90
  STA $2000
  LDA #0
  STA $2005
  STA $2005
poll_title:
  JSR @input
  LDA $0E
  AND #$B0
  BEQ @controls_input_frame
  ; Start or A begins the run. Select opens the scene picker.
  AND #$20
  BNE @title_practice
  LDA #1
  STA $D6
  STA $A8
  LDA #48
  STA $D9
title_practice:
  LDA $0E
  STA $14
  LDA #0
  STA $2001
  STA $2000
  LDA #5
  JSR @logo_banks
  LDA #$3F
  STA $2006
  LDA #2
  STA $2006
  LDX #2
  LDA @colors,X
  STA $2007
  LDA #$20
  STA $2006
  LDA #0
  STA $2006
  TAY
  LDX #4
controls_clear:
  STA $2007
  INY
  BNE @controls_clear
  DEX
  BNE @controls_clear
  LDA #2
  STA $CB
  LDA #$88
  STA $2000
  JMP @restart

; Keep the full view everywhere except on top of the bridge. A RAM override
; is used only by the emulator benchmark to sweep the three distances.
bridge_range:
  LDA #28
  STA $C2
  LDA $03
  CMP #64
  BCC @range_done
  LDA $00
  CMP #112
  BCC @range_done
  LDA $01
  CMP #64
  BCC @range_done
  CMP #82
  BCS @range_done
  LDA $C1
  BNE @set_range
  LDA #@deck_distance
set_range:
  STA $C2
range_done:
  RTS

range_end:
  LDA $C2
  CMP #28
  BNE @deck_haze
  JMP @wall
deck_haze:
  LDY $2A
  LDA #1
haze_pixels:
  CPY $2B
  BCS @haze_done
  STA $0700,Y
  INY
  BNE @haze_pixels
haze_done:
  JMP @finish

; A continuous stripe runs into the spillway, turns across the basin and
; climbs the approach. This samples the same coordinates as the floor.
route_stripe:
  LDA $21
  CMP #24
  BCC @route_main
  CMP #28
  BCS @route_main
  LDA $20
  CMP #54
  BCC @route_no
  CMP #184
  BCC @route_yes
route_main:
  LDA $20
  CMP #120
  BCC @route_no
  CMP #128
  BCS @route_landing
  LDA $21
  CMP #34
  BCC @route_no
  CMP #64
  BCC @route_yes
  BCS @route_no
route_landing:
  CMP #148
  BCS @route_east
  LDA $21
  CMP #34
  BCC @route_no
  CMP #40
  BCC @route_yes
  BCS @route_no
route_east:
  CMP #178
  BCC @route_no
  CMP #216
  BCS @route_no
  LDA $21
  CMP #116
  BCC @route_lengthwise
  CMP #122
  BCC @route_yes
  BCS @route_no
route_lengthwise:
  LDA $20
  CMP #184
  BCC @route_yes
  CMP #209
  BCC @route_no
  CMP #215
  BCS @route_no
  LDA $21
  CMP #82
  BCS @route_yes
route_no:
  CLC
  RTS
route_yes:
  SEC
  RTS

; A separate interval records where the ray touches the deck's painted
; stripe. It shares the actual slab clipping above and below the bridge.
bridge_stripe_interval:
  LDA $03
  CMP #64
  BCC @stripe_interval_done
  LDA $21
  CMP #70
  BCC @stripe_west_turn
  CMP #77
  BCC @stripe_interval_start
  RTS
stripe_west_turn:
  LDA $20
  CMP #120
  BCC @stripe_interval_done
  CMP #128
  BCS @stripe_interval_done
stripe_interval_start:
  LDA $53
  CMP $C5
  BCS @stripe_interval_bottom
  STA $C5
stripe_interval_bottom:
  LDA $54
  CMP $C6
  BCC @stripe_interval_done
  STA $C6
stripe_interval_done:
  RTS

bridge_stripe_pixels:
  LDA $C5
  CMP $51
  BCS @stripe_pixel_y
  LDA $51
stripe_pixel_y:
  TAY
  LDA #3
stripe_pixel:
  CPY $52
  BCS @stripe_pixel_done
  CPY $C6
  BCS @stripe_pixel_done
  STA $0700,Y
  INY
  BNE @stripe_pixel
stripe_pixel_done:
  RTS

; Gun = pulse 1. Lift = triangle motor with pulse 2 dock chime.
; Floodgate = noise ratchet. Shutter = short pulse 2 servo sweeps.
foley:
  CMP #3
  BEQ @motor_foley
  CMP #4
  BEQ @dock_foley
  CMP #5
  BEQ @ratchet_foley
  CMP #6
  BEQ @latch_foley
  CMP #7
  BEQ @shutter_foley
  CMP #2
  BNE @ordinary_shot
  LDA #$46
  LDX #$C0
  BNE @gun_foley
ordinary_shot:
  LDA #$88
  LDX #$69
gun_foley:
  STA $4000
  STX $4002
  LDA #8
  STA $4003
  RTS
motor_foley:
  LDA #$3F
  STA $4008
  LDA #$38
  STA $400A
  LDA #$0A
  STA $400B
  RTS
dock_foley:
  LDA #0
  STA $4008
  STA $4005
  LDA #$43
  STA $4004
  LDA #$71
  STA $4006
  LDA #$18
  STA $4007
  RTS
ratchet_foley:
  LDX #9
  LDA #4
  BNE @gate_noise
latch_foley:
  LDX #12
  LDA #6
gate_noise:
  STA $400C
  STX $400E
  LDA #$18
  STA $400F
  RTS
shutter_foley:
  LDA #$96
  STA $4005
  LDA #$82
  STA $4004
  LDA #$BD
  STA $4006
  LDA #$18
  STA $4007
  RTS

logo_banks:
  LDX #3
  STX $8000
  STA $8001
  INX
  STX $8000
  CLC
  ADC #1
  STA $8001
  RTS
