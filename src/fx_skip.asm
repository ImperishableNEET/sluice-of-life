; FX only. On top of the deck, once the first slab covers the entire
; lower opening, the water and stair samples behind it cannot be seen.
; Walk that stretch with just the clipping edges and the painted stripe.
; A ray that leaves the rectangle resumes the original BSP at that point.
deck_run:
  LDA $64
  BNE @deck_normal
  LDA $51
  CMP #$40
  BCC @deck_covered
  ; The first points can project entirely below the screen. Only
  ; enter early if the lower opening is still the full height.
  LDA $2B
  CMP #$40
  BEQ @deck_check
  BNE @deck_normal
deck_covered:
  LDA $52
  CMP $2B
  BCC @deck_normal
deck_check:
  LDA $21
  CMP #$40
  BCC @deck_normal
  CMP #$52
  BCS @deck_normal
  LDA $20
  CMP #$80
  BCC @deck_normal
  CMP #$E0
  BCS @deck_normal
  JMP @deck_step
deck_normal:
  JMP @ray_step
deck_step:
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
  CMP #$40
  BCC @deck_leave
  CMP #$52
  BCS @deck_leave
  LDA $20
  CMP #$80
  BCC @deck_leave
  CMP #$E0
  BCC @deck_inside
deck_leave:
  JMP @count_sample
deck_inside:
  LDY $21
  CMP #$A0
  BCC @deck_stairs
  LDA @spillway_height,Y
  BCS @deck_floor
deck_stairs:
  LDA @stair_height,Y
deck_floor:
  STA $2C
  SEC
  SBC $50
  TAY
  LDA ($28),Y
  SEC
  SBC $3B
  BCC @deck_leave
  CMP $51
  BCC @deck_leave
  STA $30
  LDA $51
  CMP #$40
  BCC @deck_visible
  ; Establish the first visible slab only when its bottom is offscreen.
  LDY #$D6
  LDA ($28),Y
  SEC
  SBC $3B
  CMP #$40
  BCC @deck_leave
deck_visible:
  ; All covered floor texels are overwritten at trace_done. Keep the
  ; exact nearest floor edge for walls beyond the end of the bridge.
  LDX $29
  LDA $06C0,X
  CMP $2A
  BCC @deck_ceiling_done
  BEQ @deck_ceiling_done
  TAX
  LDY $2A
  STX $2A
  LDA $20
  AND #$3F
  CMP #$05
  LDA #$00
  BCS @deck_ceiling
  LDA #$02
deck_ceiling:
  STA $0700,Y
  INY
  CPY $2A
  BNE @deck_ceiling
deck_ceiling_done:
  ; At eye height 106 the upper slab edge projects below the ceiling
  ; and above the floor. The lower edge can only recede from the eye.
  LDA #$DE
  TAY
  LDA ($28),Y
  SEC
  SBC $3B
  CMP #$40
  BCS @deck_no_stripe
  LDX $51
  CPX #$40
  BCC @deck_has_slab
  LDX #$40
  STX $52
deck_has_slab:
  CMP $51
  BCS @deck_keep_top
  STA $51
deck_keep_top:
  STA $53
  LDA $21
  CMP #$46
  BCC @deck_no_stripe
  CMP #$4D
  BCS @deck_no_stripe
  LDY #$D6
  LDA ($28),Y
  SEC
  SBC $3B
  CMP $2B
  BCC @deck_stripe_bottom
  LDA $2B
deck_stripe_bottom:
  STA $54
  CMP $53
  BEQ @deck_no_stripe
  BCC @deck_no_stripe
  JSR @bridge_stripe_interval
deck_no_stripe:
  LDA $30
  CMP $2B
  BCS @deck_keep_floor
  STA $2B
deck_keep_floor:
  LDA $2C
  STA $2D
deck_advance:
  INC $29
  LDA $29
  CMP $BE
  BCS @deck_end
  JMP @deck_step
deck_end:
  JMP @range_end

; Combined visibility and ray skip only. fxdetail.py inserts the shared
; ray step, ceiling and advance blocks from above into this path.
cache_deck:
  ; Only the initial uninterrupted run over the stairs or spillway is
  ; eligible. Cache the two slab edges once per view in private FX RAM
  ; $0760..$077B / $0780..$079B, following the ceiling at $0740..$075B.
  LDA $03
  CMP #@bridge_roof
  BNE @deck_disable
  LDA $50
  CMP #$6A
  BNE @deck_disable
  LDA $4A
  CMP #$68
  BNE @deck_disable
  LDX #$80
deck_cache_depth:
  STX $29
  LDA #@bridge_roof
  JSR @project
  STA $06E0,X
  LDA #$40
  JSR @project
  STA $0700,X
  INX
  CPX $BE
  BCC @deck_cache_depth
  LDA #<@deck_step
  LDX #>@deck_step
  JMP @deck_select
deck_disable:
  LDA #<@ray_step
  LDX #>@ray_step
deck_select:
  STA @deck_low
  STX @deck_high
  RTS

; [ray step]
deck_inside:
  ; If the first visible slab leaves a gap below, its floor can show.
  ; Resume normal processing at that sample. Once the bottom reaches
  ; row 64 all later floors stay behind the accumulated opaque deck.
  LDX $29
  LDY $0700,X
  CPY #$40
  BEQ @deck_bottom_full
  LDA $52
  BEQ @deck_leave
deck_bottom_full:
  LDA $06E0,X
  STA $53
  CPY $53
  BEQ @deck_cached_floor
  STA $51
  LDA #$40
  STA $52
  LDA $21
  CMP #$46
  BCC @deck_cached_floor
  CMP #$4D
  BCS @deck_cached_floor
  LDA $53
  STA $C5
  CPY $C6
  BCC @deck_cached_floor
  STY $C6
deck_cached_floor:
  ; Every floor here is at most 24, below the slab bottom at 64.
  ; The bottom recedes monotonically, so earlier floors never clip it.
  ; Preserve the floor edge and height for the first ordinary sample.
  LDY $21
  LDA $20
  CMP #$A0
  BCC @deck_cached_stairs
  LDA @spillway_height,Y
  BCS @deck_cached_height
deck_cached_stairs:
  LDA @stair_height,Y
deck_cached_height:
  STA $2D
  SEC
  SBC $50
  TAY
  LDA ($28),Y
  SEC
  SBC $3B
  CMP $2B
  BCS @deck_visible
  STA $2B
  JMP @deck_visible
; [ceiling]
deck_ceiling_done:
; [advance]
