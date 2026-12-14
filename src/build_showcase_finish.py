"""Route marks, startup card, mechanical audio and the bridge visibility cap."""
import argparse
from pathlib import Path
import re

from build import assemble, graphics
from build_live import projection_pages, table
from build_middle_showcase import BANK, direction_banks
from build_adaptive_showcase import adaptive_source
from build_showcase import ROOT

CARD=(
    (5,"SLUICE 09 LIVE"),
    (8,"ADAPTIVE 32 AND 48 RAYS"),
    (10,"IMPERISHABLE_NEET, 2026"),
    (12,"D PAD  MOVE AND TURN"),
    (14,"A  SHOOT"),
    (16,"B  GATE AND SHUTTER"),
    (18,"SELECT  LIFT"),
    (20,"START  RESET CHECKPOINT"),
    (22,"START + B  NEXT CHECKPOINT"),
    (26,"PRESS A OR START"),
)

def build(distance, output):
    source,chr,constants=adaptive_source()
    source=source.replace("  LDA #$88\n  STA $2000\nrestart:","  JMP @controls_card\nrestart:",1)
    source=source.replace("  LDA #$01\n  STA $4015","  LDA #$0F\n  STA $4015\n  LDA #0\n  STA $4001\n  STA $4005\n  STA $4008\n  STA $400C",1)
    source=source.replace("  JSR @adaptive_quality\n  LDA $0D","  JSR @adaptive_quality\n  JSR @bridge_range\n  LDA $0D",1)
    source=source.replace("  CMP #28\n  BCS @wall\n  JMP @ray_step","  CMP $C2\n  BCC @continue_ray\n  JMP @range_end\ncontinue_ray:\n  JMP @ray_step",1)
    source=source.replace("  STA $52\n  STA $64","  STA $52\n  STA $C6\n  STA $64",1)
    source=source.replace("  STA $51\n  LDA #$FF","  STA $51\n  STA $C5\n  LDA #$FF",1)
    source=source.replace("  STA $30\n  LDA $2E","  STA $30\n  JSR @route_stripe\n  BCC @floor_route_checked\n  LDA #3\n  JMP @floor_fill\nfloor_route_checked:\n  LDA $2E",1)
    source=source.replace("  BEQ @slab_done\n  CMP $52","  BEQ @slab_done\n  JSR @bridge_stripe_interval\n  LDA $54\n  CMP $52",1)
    source=source.replace("bridge_draw_edge:\n  STA $0700,Y","bridge_draw_edge:\n  STA $0700,Y\n  JSR @bridge_stripe_pixels",1)
    source=source.replace("  DEC $19\n  BCS @lift_action\nraise_gate:\n  INC $19\nlift_action:","""  DEC $19
  BCS @shutter_changed
raise_gate:
  INC $19
shutter_changed:
  LDA $17
  BNE @lift_action
  LDA #7
  STA $17
lift_action:""",1)
    source=source.replace("  LDA #3\n  STA $17\ncarry_rider:","""  LDA $1B
  CMP $48
  BEQ @lift_docked
  LDA #3
  BNE @lift_note
lift_docked:
  LDA #4
lift_note:
  STA $17
carry_rider:""",1)
    source=source.replace("  LDA $56\n  AND #3\n  BNE @flood_idle\n  LDA #3\n  STA $17","""  LDA $56
  CMP $57
  BEQ @flood_latched
  AND #1
  BNE @flood_idle
  LDA #5
  BNE @flood_note
flood_latched:
  LDA #6
flood_note:
  STA $17""",1)
    start=source.index("  LDA $47\n  BEQ @scroll_restore")
    end=source.index("scroll_restore:\n",start)
    source=source[:start]+source[end:]
    source=source.replace("  STA $2005\n  STA $2005\nnmi_exit:","""  STA $2005
  STA $2005
  LDA $40
  BNE @nmi_exit
  LDA $47
  BEQ @nmi_exit
  JSR @foley
nmi_exit:""",1)
    source+="\n"+(ROOT/"showcase_finish.asm").read_text()
    _,glyphs=graphics()
    locations=[0x2000+y*32+(32-len(text))//2 for y,text in CARD]
    source+="\n"+table("card_hi",(a>>8 for a in locations))
    source+="\n"+table("card_lo",(a&255 for a in locations))
    for slot,mode in (("card_text_lo","<"),("card_text_hi",">")):
        source+="\n"+slot+":\n.byte "+",".join(f"{mode}@card_line_{i}" for i in range(len(CARD)))
    # Extra title punctuation uses spare font-bank slots. Gameplay sprites
    # keep their original indices.
    card_glyphs={ch:i for i,ch in enumerate(glyphs)}
    patterns={
        "_":bytes([0,0,0,0,0,0,0,0x7E]),
        ",":bytes([0,0,0,0,0,0x18,0x10,0x20]),
    }
    title_chr=bytearray(chr)
    for index,(ch,rows) in enumerate(patterns.items(),48):
        start=4096+index*16
        assert not any(title_chr[start:start+16])
        title_chr[start:start+16]=rows+rows
        card_glyphs[ch]=index
    chr=bytes(title_chr)
    for i,(_,text) in enumerate(CARD):
        source+="\n"+table(f"card_line_{i}",[card_glyphs[c] for c in text]+[255])
    constants.update(card_count=len(CARD),deck_distance=distance)
    source=re.sub(r"#(\d+)",lambda m:f"#${int(m[1]):02X}",source)
    code,labels=assemble(source,constants)
    assert len(code)<0x3ffa
    vectors=b"".join(labels[k].to_bytes(2,"little") for k in ("nmi","reset","irq"))
    data=projection_pages()+direction_banks()+direction_banks(tuple(range(4,256,8)),128)
    prg=data.ljust(6*BANK,b"\xff")+code.ljust(0x3ffa,b"\xff")+vectors
    header=b"NES\x1a"+bytes((4,1,0x41,0))+bytes(8)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_bytes(header+prg+chr)
    print(output.name, len(code), "code bytes;",distance,"bridge steps")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--bridge-distance",type=int,choices=(18,22,28),default=18)
    parser.add_argument("--output", type=Path,
                        default=ROOT.parent/"build"/"sluice-09-live.nes")
    args=parser.parse_args()
    build(args.bridge_distance,args.output)
