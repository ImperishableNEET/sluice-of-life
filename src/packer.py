"""Experimental streaming tile packer. Requires the matching JSNES extension."""
import re


def attach(source):
    # Each ray transfers its 32 five-bit samples through a write-only port.
    # Control bits: bit 7 wide mode, bit 6 destination, bits 0-5 ray index.
    pack = """pack_column:
  LDA $04
  CMP #4
  LDA #0
  ROR A
  LSR A
  ORA $05
  LDX $B4
  BEQ @packer_begin
  ORA #$80
packer_begin:
  STA $5400
"""
    for offset in range(32):
        pack += f"  LDA ${0x700+offset:04X}\n  STA $5401\n"
    pack += "  RTS\n"
    a = source.index("pack_column:")
    b = source.index("nmi:", a)
    source = source[:a] + pack + source[b:]
    # Output lives on the cartridge bus, outside host internal RAM.
    for page in range(2, 6):
        source = source.replace(f"  LDA ${page:02X}00,Y\n  STA $2007",
                                f"  LDA ${page+0x62:02X}00,Y\n  STA $2007")
    def external(match):
        return f"  LDA ${int(match[1],16)+0x6200:04X}\n  STA $2007"
    source = re.sub(r"  LDA \$(0[35][89A-F][0-9A-F])\n  STA \$2007",external,source)
    return source
