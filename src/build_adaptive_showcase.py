"""Adaptive 32/48-column variant of the fixed-step showcase."""
import re

from build import assemble, graphics
from build_live import projection_pages, table
from build_middle_showcase import BANK, direction_banks, middle_source
from build_boundary import pack_code
from build_showcase import ROOT, replace_block

def stripe_uploads():
    """Upload 192, 192, then 128 tiles using page-aligned, 64-byte copies.

    A 192-byte stripe costs 1920 cycles plus dispatch, three calls and
    scroll restore. The short stripe reserves vblank time for OAM DMA.
    Each Y wrap coincides with a jump to the next source page.
    """
    code=[]
    for buffer in (2,4):
        code.extend((f"upload_{buffer}:", "  LDA $40", "  CMP #3",
                     f"  BEQ @first_{buffer}", "  CMP #2", f"  BEQ @second_{buffer}",
                     "  LDY #128", f"  JSR @copy_{buffer+1}", f"  JMP @copy_{buffer+1}",
                     f"first_{buffer}:", "  LDY #0", f"  JSR @copy_{buffer}",
                     f"  JSR @copy_{buffer}", f"  JMP @copy_{buffer}",
                     f"second_{buffer}:", "  LDY #192", f"  JSR @copy_{buffer}",
                     f"  JSR @copy_{buffer+1}", f"  JMP @copy_{buffer+1}"))
    for page in range(2,6):
        code.append(f"copy_{page}:")
        for _ in range(64):
            code.extend((f"  LDA ${page:02X}00,Y", "  STA $2007", "  INY"))
        code.append("  RTS")
    return "\n".join(code)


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
    # The adaptive renderer uses $0700..$073F for two adjacent traces.
    # Cache the common ceiling projection at each depth in $0740..$075B.
    source=source.replace("pitch_done:\n", "pitch_done:\n  JSR @cache_ceiling\n", 1)
    fast_path=(ROOT/"adaptive_trace.asm").read_text()
    source=replace_block(source,"sector_project:","  CMP $2B\n  BCC @ceil_near",fast_path)
    source=replace_block(source,"ray_step:","  LDA $22\n  CLC\n  ADC $25","ray_step:")
    # Reconstruct the previous integer position only when testing a mirror.
    source=source.replace("ray_mirror:\n  JMP @reflect","""ray_mirror:
  LDA $22
  SEC
  SBC $25
  LDA $20
  SBC $24
  STA $61
  LDA $23
  SEC
  SBC $27
  LDA $21
  SBC $26
  STA $62
  JMP @reflect""",1)
    # Saturate directly against the visible interval, which is inside 0..32.
    source=replace_block(source,"ground:","floor_near:","""ground:
  LDA $2C
  SEC
  SBC $50
  TAY
  LDA ($28),Y
  SEC
  SBC $3B
  BCC @clip_floor
  CMP $2A
  BCS @floor_near
clip_floor:
  LDA $2A""")
    source=source.replace("  BEQ @finish_pair", "  BNE @first_column\n  JMP @finish_pair", 1)
    source=replace_block(source,"  LDX #31\nretain_column:","  INC $B2\n  RTS",
                         "\n".join(f"  LDA ${0x700+i:04X}\n  STA ${0x720+i:04X}" for i in range(32))+"\n")
    source=source.replace("  LDA #4\n  STA $40", "  LDA #3\n  STA $40", 1)
    source=replace_block(source,"  LDY #0\nvram_stripe:","stripe_done:","""  LDA $42
  CMP #2
  BNE @upper_upload
  JSR @upload_2
  JMP @bump_vram
upper_upload:
  JSR @upload_4
bump_vram:
  LDA $43
  CLC
  ADC #192
  STA $43
  BCC @stripe_done
  INC $44""")
    source+="\n"+stripe_uploads()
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
