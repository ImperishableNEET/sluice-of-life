"""A 48-ray fixed-step Sluice showcase using the ordinary MMC3 picture path."""
from math import cos, pi, sin
import re

from build import assemble
from build_live import live_source, projection_pages, table
from build_classic_showcase import classic_controls
from build_boundary import pack_code
from build_showcase import ROOT, replace_block

BANK=8192
COLUMNS=48
HALF_TANGENT=.8

# Each 16-pixel group shows A/B/B/C. B occupies the middle two hardware
# quadrants. Cast through the centers of these three visible intervals.
RAY_CENTERS=tuple(group*16+offset for group in range(16) for offset in (2,8,14))

def direction_banks(centers=RAY_CENTERS, page_size=256):
    data=bytearray()
    for heading in range(64):
        angle=heading*2*pi/64
        c,s=cos(angle),sin(angle)
        pairs=[]
        for pixel in centers:
            screen=(pixel/128-1)*HALF_TANGENT
            pairs.append((round((c-s*screen)*.48*16*256),
                          round((s+c*screen)*.48*16*256)))
        for component in (0,1):
            for shift in (0,8):
                data.extend((pair[component]>>shift)&255 for pair in pairs)
        data.extend(bytes(page_size-4*len(centers)))
    assert len(data)==64*page_size
    return data

def middle_source():
    source,chr,constants=live_source()
    source=classic_controls(source)
    source=replace_block(source,"pitch_done:","wait_buffer:","""pitch_done:
  LDA #7
  STA $8000
  LDA $02
  CMP #32
  LDA #1
  ADC #0
  STA $8001
  LDA $02
  AND #31
  ORA #$A0
  STA $36
  LDA #0
  STA $B2
  STA $B3
draw_column:
  LDA $36
  STA $39
  LDA #0
  STA $38
  LDY $05
  LDA ($38),Y
  STA $25
  TYA
  CLC
  ADC #48
  TAY
  LDA ($38),Y
  STA $24
  TYA
  CLC
  ADC #48
  TAY
  LDA ($38),Y
  STA $27
  TYA
  CLC
  ADC #48
  TAY
  LDA ($38),Y
  STA $26
  JSR @trace
  JSR @pack_column
  INC $05
  LDA $05
  CMP #48
  BNE @draw_column
  LDA $37
  STA $10
  LDA $4E
  STA $4F
  LDA $5E
  STA $5F
  LDA $6E
  STA $6D
  LDA $70
  STA $72
  LDA $71
  STA $73
  LDA $AC
  STA $AF
  LDA $AD
  STA $B0
  INC $AA
""")
    # Sprite reticle remains centered, so move the hitscan test to the
    # corresponding central rays of the wider view.
    source=source.replace("  CMP #14\n  BCC @trace_done\n  CMP #18",
                          "  CMP #21\n  BCC @trace_done\n  CMP #27",1)
    source=replace_block(source,"pack_column:","nmi:","""pack_column:
  LDA $B2
  BEQ @first_column
  LDY $B3
  LDA $04
  CMP #2
  BEQ @pack_lower_page
  JSR @pack_wide_4
  JMP @pack_next_tile
pack_lower_page:
  JSR @pack_wide_2
pack_next_tile:
  INC $B3
  LDA $B2
  CMP #2
  BEQ @finish_pair
first_column:
  ; After the first tile, retain B so that it starts the second tile.
  LDX #31
retain_column:
  LDA $0700,X
  STA $0720,X
  DEX
  BPL @retain_column
  INC $B2
  RTS
finish_pair:
  LDA #0
  STA $B2
  RTS
""")
    source+="\n"+pack_code()[pack_code().index("pack_wide_2:"):]
    for name,values in (
        ("odd_top",(0,4,8,12)),("odd_bottom",(0,64,128,192)),
        ("even_top",(0,1,2,3)),("even_bottom",(0,16,32,48)),
    ):
        source+="\n"+table(name,values)
    return source,chr,constants


def build():
    source,chr,constants=middle_source()
    source=re.sub(r"#(\d+)",lambda m:f"#${int(m[1]):02X}",source)
    code,labels=assemble(source,constants)
    assert len(code)<0x3ffa
    vectors=b"".join(labels[k].to_bytes(2,"little") for k in ("nmi","reset","irq"))
    math=projection_pages()+direction_banks()
    prg=math.ljust(6*BANK,b"\xff")+code.ljust(0x3ffa,b"\xff")+vectors
    header=b"NES\x1a"+bytes((4,1,0x41,0))+bytes(8)
    out=ROOT/"Sluice 09 Live - 48-Column Showcase.nes"
    out.write_bytes(header+prg+chr)
    print(f"{out.stat().st_size} bytes, {COLUMNS} rays at {HALF_TANGENT} half-tangent")

if __name__=="__main__":
    build()
