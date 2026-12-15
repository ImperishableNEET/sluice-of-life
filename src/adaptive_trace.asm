; Ordinary sectors have a 120-high ceiling, above the maximum beam height
; of 104. Index the cached projection by the active depth page ($80..$9B).
sector_project:
  LDA $2E
  AND #15
  CMP #15
  BNE @special_ceiling
  LDA $4A
  CMP $2C
  BCS @beam_clear
  INC $4B
beam_clear:
  LDX $29
  LDA $06C0,X
  JMP @ceiling_clip
special_ceiling:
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
  LDX $2E
  CPX #$4B
  BNE @project_ceiling
  CMP #56
  BCC @project_ceiling
block_beam:
  INC $4B
project_ceiling:
  TYA
  JSR @project
ceiling_clip:
