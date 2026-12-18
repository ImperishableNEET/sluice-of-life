"""Build the experimental dual processor cartridge and its private program."""


def attach(s):
    def splice(a,z,code):
        nonlocal s
        i=s.index(a)
        s=s[:i]+code+'\n'+s[s.index(z,i+len(a)):]
    # Host transfers a snapshot through cartridge mailbox ports.
    splice("pitch_done:", "  LDA $37\n  STA $10", """pitch_done:
  LDX #$00
fx_send:
  LDA $00,X
  STA $5500,X
  INX
  BNE @fx_send
  STA $5400
fx_wait:
  LDA $5401
  BNE @fx_wait
"""+"".join(f"  LDA ${0x5500+x:04X}\n  STA ${x:02X}\n" for x in (0x37,0x4e,0x5e,0x6e,0x70,0x71,0xac,0xad)))
    splice('transfer:\n  BIT $2002','stripe_done:', 'transfer:\n  STA $5402')
    s=s.replace('  INC $E6','').replace('  LDA #3\n  STA $40','  LDA #$01\n  STA $40')
    s=s.replace('  JSR @adaptive_quality','')
    splice('pack_column:', 'nmi:', """fx_entry:
  JSR @cache_ceiling
fx_column:
  LDA $5600
  STA $25
  LDA $5601
  STA $24
  LDA $5602
  STA $27
  LDA $5603
  STA $26
  JSR @trace
  STA $5604
  INC $05
  LDA $05
  CMP $5605
  BNE @fx_column
fx_done:
  RTS""")
    splice('  LDA $B4\n  BEQ @aim_adaptive32','adaptive_hit:',"""  LDA $05
  CMP $5606
  BCC @trace_done
  CMP $5607
  BCS @trace_done""")
    assert "  LDA #$01\n  STA $40\n" in s
    return s.replace("  STA $40\n  JMP @main","  STA $5403\n  STA $40\n  JMP @main")
