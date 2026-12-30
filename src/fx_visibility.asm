; Opening [$2A,$2B), slab [$51,$52). Clip either edge. If the slab
; splits the opening, keep both sides on the original continuous UV run.
clip_terminal:
  CMP $2B
  BCC @test_upper
  LDA $51
  CMP $2B
  BCS @bounds_done
  CMP $2A
  BCS @set_lower
  LDA $2A
set_lower:
  STA $2B
  RTS
test_upper:
  LDA $51
  CMP $2A
  BEQ @upper_overlap
  BCS @bounds_done
upper_overlap:
  LDA $52
  CMP $2A
  BCC @bounds_done
  STA $2A
bounds_done:
  RTS

; Y is the first slab row. The fascia and stripe share ink $0B.
; Stripe samples are a subset of the accumulated slab interval.
paint_slab:
  LDA $03
  CMP #$40
  BCC @paint_soffit
  LDA #$0B
  STA $0700,Y
  INY
  CPY $52
  BEQ @slab_return
  LDA $C6
  BEQ @paint_deck
  CPY $C5
  BCS @paint_stripe
  LDA #$0A
deck_prefix:
  STA $0700,Y
  INY
  CPY $C5
  BNE @deck_prefix
paint_stripe:
  CPY $C6
  BCS @paint_deck
  LDA #$0B
stripe_run:
  STA $0700,Y
  INY
  CPY $C6
  BNE @stripe_run
  CPY $52
  BEQ @slab_return
paint_deck:
  LDA #$0A
deck_run_ink:
  STA $0700,Y
  INY
  CPY $52
  BNE @deck_run_ink
slab_return:
  RTS
paint_soffit:
  LDX $52
  DEX
  LDA #$0B
  STA $0700,X
  STX $54
  CPY $54
  BEQ @slab_return
  LDA #$09
soffit_run:
  STA $0700,Y
  INY
  CPY $54
  BNE @soffit_run
  RTS
