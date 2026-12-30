; Map a 16x16 column-major texture. U repeats every 32 map units,
; V every 64 height units. Scratch $E7..$F2 is private to the FX CPU.
uv_gate:
  LDA #$40
  STA $E7
  LDA $56
  BEQ @closed_gate
  CMP #$0C
  BEQ @open_gate
  ; During rotation resolve U along the moving hinge axis at the BSP hit.
  CLC
  ADC #$A0
  STA $E9
  LDA #$00
  STA $E8
  LDY $20
  LDA ($E8),Y
  STA $EA
  LDA $E9
  CLC
  ADC #$0D
  STA $E9
  LDY $21
  LDA ($E8),Y
  CLC
  ADC $EA
  LDX #$00
  JMP @uv_span
closed_gate:
  LDA $21
  SEC
  SBC #$6A
  BPL @gate_y_pos
  LDA #$00
gate_y_pos:
  LDX $26
  BPL @gate_y_forward
  LDA #$74
  SEC
  SBC $21
gate_y_forward:
  JMP @uv_normal_y
open_gate:
  LDA $20
  SEC
  SBC #$9F
  LDX $24
  BPL @gate_x_forward
  LDA #$A9
  SEC
  SBC $20
gate_x_forward:
  JMP @uv_normal_x
uv_x:
  LDA #$20
  STA $E7
  LDX $20
  LDA $BC00,X
  BIT $24
  BPL @uv_normal_x
  LDA $BD00,X
uv_normal_x:
  JSR @uv_dist
  LDA $25
  ASL A
  LDA $24
  ROL A
  ASL $25
  ASL $25
  ROL A
  TAY
  LDA $27
  ASL A
  LDA $26
  ROL A
  ASL $27
  ASL $27
  ROL A
  TAX
  LDA $21
  JMP @uv_correct
uv_y:
  LDA #$30
  STA $E7
  LDX $21
  LDA $BE00,X
  BIT $26
  BPL @uv_normal_y
  LDA $BF00,X
uv_normal_y:
  JSR @uv_dist
  LDA $27
  ASL A
  LDA $26
  ROL A
  ASL $27
  ASL $27
  ROL A
  TAY
  LDA $25
  ASL A
  LDA $24
  ROL A
  ASL $25
  ASL $25
  ROL A
  TAX
  LDA $20
  BNE @uv_correct
  JMP @uv_correct
uv_dist:
  AND #$0F
  ORA #$10
  STA $E9
  LDA #$00
  STA $E8
  RTS
uv_correct:
  STA $EA
  ; Roll the last sample back to the incident plane. The two ROM tables
  ; implement distance/normal velocity and fraction*tangent velocity.
  LDA ($E8),Y
  PHA
  ORA #$60
  STA $E9
  TXA
  TAY
  LDA $EA
  SEC
  SBC ($E8),Y
  STA $EA
  PLA
  TAX
  LDA $EA
  LDY $E7
  CPY #$40
  BNE @uv_span
  SEC
  SBC #$A4
  LDY $56
  BEQ @uv_span
  CLC
  ADC #$35
uv_span:
  LSR A
  AND #$0F
  ORA $E7
  STA $E9
  LDA #$00
  STA $E8
  TXA
  LSR A
  LSR A
  LSR A
  STA $EB
  LDA $29
  ASL A
  ASL A
  CLC
  ADC #$04
  SEC
  SBC $EB
  TAX
  LDA $BA00,X
  STA $EC
  ; Start at world eye height, advance to the first unclipped row.
  LDA $50
  ASL A
  ASL A
  STA $ED
  LDA #@horizon
  SEC
  SBC $3B
  SEC
  SBC $2A
  TAX
  BEQ @uv_begin
  BMI @uv_below
uv_above:
  LDA $ED
  CLC
  ADC $EC
  STA $ED
  DEX
  BNE @uv_above
  BEQ @uv_begin
uv_below:
  LDA $ED
  SEC
  SBC $EC
  STA $ED
  INX
  BNE @uv_below
uv_begin:
  ; The projection page is $80 + zero-based depth. Keep gate material
  ; flags intact and darken only the two masonry faces beyond step 16.
  LDA $E7
  CMP #$40
  BEQ @uv_light
  LDA $29
  CMP #$90
  BCC @uv_light
  LDX $2A
  LDY $ED
uv_dark_loop:
  LDA ($E8),Y
  SEC
  SBC #$01
  STA $0700,X
  TYA
  SEC
  SBC $EC
  TAY
  INX
  CPX $2B
  BNE @uv_dark_loop
  RTS
uv_light:
  LDX $2A
  LDY $ED
uv_loop:
  LDA ($E8),Y
  STA $0700,X
  TYA
  SEC
  SBC $EC
  TAY
  INX
  CPX $2B
  BNE @uv_loop
  RTS
