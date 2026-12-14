"""Adaptive 32/48-column variant of the fixed-step showcase."""
import re

from build import assemble, graphics
from build_live import projection_pages, table
from build_middle_showcase import BANK, direction_banks, middle_source
from build_boundary import pack_code
from build_showcase import ROOT, replace_block

def adaptive_source():
    source,chr,constants=middle_source()
    source=source.replace("restart:\n","restart:\n  LDA #0\n  STA $B4\n  STA $B5\n  STA $B8\n  STA $B9\n  STA $BD\n",1)
    source=source.replace("render:\n  INC $A9","render:\n  JSR @adaptive_quality\n  LDA $0D\n  STA $B6\n  INC $A9",1)
    source=source.replace("  INC $AA\nwait_buffer:","""  LDA $0D
  SEC
  SBC $B6
  STA $B7
  LDA #1
  STA $BD
  INC $AA
wait_buffer:""",1)
    source=replace_block(source,"pitch_done:","draw_column:","""pitch_done:
  LDA #7
  STA $8000
  LDA #0
  STA $B2
  STA $B3
  STA $C0
  LDA $B4
  BEQ @adaptive_vectors32
  LDA $02
  CMP #32
  LDA #1
  ADC #0
  STA $8001
  LDA $02
  AND #31
  ORA #$A0
  STA $36
  LDA #48
  BNE @adaptive_width
adaptive_vectors32:
  LDA #3
  STA $8001
  LDA $02
  LSR A
  ORA #$A0
  STA $36
  BCC @adaptive_even_page
  LDA #128
  STA $C0
adaptive_even_page:
  LDA #32
adaptive_width:
  STA $BF
""")
    source=source.replace("  LDY $05\n  LDA ($38),Y\n  STA $25","  LDA $05\n  ORA $C0\n  TAY\n  LDA ($38),Y\n  STA $25",1)
    source=source.replace("ADC #48","ADC $BF").replace("  CMP #48\n  BNE @draw_column","  CMP $BF\n  BNE @draw_column",1)
    source=source.replace("pack_column:\n  LDA $B2","""pack_column:
  LDA $B4
  BNE @pack_adaptive48
  LDY $05
  LDA $04
  CMP #2
  BEQ @pack_adaptive32_low
  JMP @pack_narrow_4
pack_adaptive32_low:
  JMP @pack_narrow_2
pack_adaptive48:
  LDA $B2""",1)
    source=source.replace("  LDA $05\n  CMP #21\n  BCC @trace_done\n  CMP #27\n  BCS @trace_done","""  LDA $B4
  BEQ @aim_adaptive32
  LDA $05
  CMP #21
  BCC @trace_done
  CMP #27
  BCS @trace_done
  BCC @adaptive_hit
aim_adaptive32:
  LDA $05
  CMP #14
  BCC @trace_done
  CMP #18
  BCS @trace_done
adaptive_hit:""",1)
    source=source.replace("  LDA @title,Y","  JSR @draw_adaptive_glyph",1)
    _,glyphs=graphics()
    for name,text in (("adaptive_title32","SL09  32"),("adaptive_title48","SL09  48")):
        source+="\n"+table(name,(glyphs.index(ch) for ch in text))
    narrow=pack_code().split("pack_wide_2:",1)[0]
    source+="\n"+narrow+"\n"+table("wide_top",(0,5,10,15))+"\n"+table("wide_bottom",(0,80,160,240))
    source+="\n"+(ROOT/"adaptive_quality.asm").read_text()
    return source,chr,constants


def build():
    source,chr,constants=adaptive_source()
    source=re.sub(r"#(\d+)",lambda m:f"#${int(m[1]):02X}",source)
    code,labels=assemble(source,constants)
    assert len(code)<0x3ffa
    vectors=b"".join(labels[k].to_bytes(2,"little") for k in ("nmi","reset","irq"))
    data=projection_pages()+direction_banks()+direction_banks(tuple(range(4,256,8)),128)
    prg=data.ljust(6*BANK,b"\xff")+code.ljust(0x3ffa,b"\xff")+vectors
    header=b"NES\x1a"+bytes((4,1,0x41,0))+bytes(8)
    out=ROOT/"Sluice 09 Live - Adaptive Showcase.nes"
    out.write_bytes(header+prg+chr)
    print(f"{out.stat().st_size} bytes, 32 and 48 rays, matched 77-degree FOV")

if __name__=="__main__":
    build()
