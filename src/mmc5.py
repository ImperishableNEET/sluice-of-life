"""MMC5 edition. ExRAM selects a palette and 4 KiB pattern bank per tile."""
from build import tile_bytes
from build_live import table
from colour import WATER, STEEL, GATE
import numpy as np


def material_banks(chr_data):
    # The animated logo ends at KiB 248. Use the final two 4 KiB banks.
    data = bytearray(chr_data)
    assert not any(data[248*1024:])
    for bank in (62, 63):
        for tile in range(256):
            pixels = np.zeros((8, 8), dtype=np.uint8)
            for y in range(8):
                for x in range(8):
                    ink = (tile >> (2 * (x//4 + 2*(y//4)))) & 3
                    if ink in (1, 2):
                        if bank == 62:  # reflected ripples
                            if (x+2*y) % 8 < 3 and y in (2, 6):
                                ink += 1
                        elif (x, y) in ((1,1), (6,6)):
                            ink = 3
                        elif y == 7 or x == 7:
                            ink -= 1
                    pixels[y,x] = ink
            start = bank*4096 + tile*16
            data[start:start+16] = tile_bytes(pixels)
    return bytes(data)


def convert(source, chr_data):
    def block(first, last, replacement):
        nonlocal source
        a = source.index(first)
        b = source.index(last,a+len(first))
        source = source[:a] + replacement + "\n" + source[b:]

    block('  STX $A000','  LDA #$3F',"""  LDA #3
  STA $5101
  LDA #$44
  STA $5105
  LDA #2
  STA $5104
  STA $5102
  LDA #1
  STA $5103
  LDA #0
  STA $5113
  STA $5130
  TAX
mmc5_map:
  TXA
  STA $5120,X
  INX
  CPX #8
  BNE @mmc5_map
  LDA #$80
  STA $5114
  LDA #$81
  STA $5115""")
    source = source.replace("  STX $E000","  STX $5204",1)
    block("logo_banks:", "  RTS", """logo_banks:
  STA $5125
  CLC
  ADC #1
  STA $5126""")
    source = source.replace("  LDA #7\n  STA $8000","")
    source = source.replace("  STA $8001","  ORA #$80\n  STA $5115")
    assert "$8001" not in source
    # Initialise extended attributes to black tile bank 0 before enabling.
    source = source.replace("  LDA #2\n  STA $CB", """  LDA #0
  TAX
clear_exram:
  STA $5C00,X
  STA $5D00,X
  STA $5E00,X
  STA $5F00,X
  INX
  BNE @clear_exram
  LDA #1
  STA $5104
  LDA #2
  STA $CB""",1)
    # A full material grid is written alongside each hidden tile buffer.
    block("choose_attributes:", "room_colours:", "")
    for width in ("wide","narrow"):
        for page in (2,4):
            name=f"pack_{width}_{page}:"
            code=[name]
            for row in range(16):
                src=0x700+2*row
                dst=0x6000+(page-2)*256+32*row
                code += [f"  LDA ${src:04X}",f"  ORA ${src+1:04X}"]
                if width=="wide":
                    code += [f"  ORA ${src+32:04X}",f"  ORA ${src+33:04X}"]
                code += ["  TAX","  LDA @material,X",f"  STA ${dst:04X},Y"]
            source=source.replace(name+"\n  STY $DD\n  JSR @choose_attributes","\n".join(code),1)
    source+="\n"+table("material",[191 if i&STEEL else 255 if i&GATE else 126 if i&WATER else 0 for i in range(32)])
    source=source.replace("  JSR @upload_attributes","  INC $E6")
    source=source.replace("nmi_exit:\n  JSR @sample_pad","""nmi_exit:
  JSR @sample_pad
  LDA $E6
  BEQ @no_material
  DEC $E6
  JSR @material_upload
no_material:""")
    source+="""
material_upload:
  ; In extended mode ExRAM writes require active rendering. The top
  ; six tile rows give 48 scanlines before the viewport starts.
  LDA $5204
  AND #64
  BEQ @material_upload
  LDX #31
  LDA $42
  CMP #2
  BEQ @material_2
  JMP @material_4
"""
    for page in (2,4):
        source+=f"material_{page}:\n"
        for row in range(16):
            source+=f"  LDA ${0x6000+(page-2)*256+32*row:04X},X\n  STA ${0x5cc0+32*row:04X},X\n"
        source+=f"  DEX\n  BPL @material_{page}\n  RTS\n"
    # MMC5 resets with only the last bank guaranteed at $E000.
    source+="""
mmc5_boot:
  SEI
  LDA #3
  STA $5100
  LDA #$86
  STA $5116
  JMP @reset
"""
    return source,material_banks(chr_data)
