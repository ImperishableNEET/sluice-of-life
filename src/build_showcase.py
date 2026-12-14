"""Build the full Sluice 09 room with the 64-column boundary renderer."""
from pathlib import Path
import re

from build import assemble
from build_live import live_source, table
from build_boundary import BANK, math_banks, pack_code

ROOT = Path(__file__).resolve().parent

# Conservative rectangular envelopes of the full room's geometry. These
# bounds accelerate the owning BSP, which is still used to resolve the leaf.
# The diagonal deck, angled mirror, and swinging gate get local refinement.
REGIONS = (
    (0,112,40,68,True), (48,80,58,82,False),
    (112,136,40,64,False), (112,224,64,82,False),
    (160,224,40,100,False), (200,224,82,117,False),
    (91,101,58,126,False), (91,101,71,110,False),
    (42,86,82,126,False), (52,76,82,116,False), (52,76,92,116,False),
    (54,70,99,109,False), (103,139,104,112,False), (105,114,115,129,False),
    (138,154,114,142,2), (154,202,103,144,3), (164,195,103,116,False),
    (163,198,106,117,False), (159,170,110,144,False),
    *((128,160,y,y+12,False) for y in range(40,100,12)),
)

def event_tree():
    """Partition by the smallest set of active geometry envelopes per cell."""
    leaves = []
    code = []
    def crosses(box, region):
        return all(box[i]<region[i+1] and region[i]<box[i+1] for i in (0,2))
    def contains(box, region):
        return all(region[i]<=box[i] and box[i+1]<=region[i+1] for i in (0,2))
    def area(box):
        return (box[1]-box[0])*(box[3]-box[2])
    def choices(box, partial):
        for dim in (0,2):
            coords = {r[k] for r in partial for k in (dim,dim+1)}
            for coord in sorted(coords):
                if box[dim]<coord<box[dim+1]:
                    low, high = list(box),list(box)
                    low[dim+1]=coord
                    high[dim]=coord
                    lo_cost=sum(crosses(low,r) and not contains(low,r) for r in partial)
                    hi_cost=sum(crosses(high,r) and not contains(high,r) for r in partial)
                    yield (lo_cost+hi_cost, abs(area(low)-area(high)), dim, coord, low, high)

    def emit(box, active, dynamic=0):
        full = [r for r in active if contains(box,r)]
        dynamic = max([dynamic]+[r[-1] for r in full if r[-1]==3])
        if any(r[-1] in (1,2) for r in full):
            # Refine through slopes and rotating or diagonal patches. A
            # bounded step checks the canonical BSP/collision at each point.
            leaf(box,max(r[-1] for r in full if r[-1]<3))
            return
        partial = [r for r in active if r not in full]
        if not partial:
            leaf(box,dynamic)
            return
        _,_,dim,coord,low,high=min(choices(box,partial))
        name=f"event_split_{len(code)}"
        code.extend((f"  LDA ${0x20+dim//2:02x}",f"  CMP #{coord}",f"  BCC @{name}_low",
                     f"  JMP @{name}_high",f"{name}_low:"))
        emit(low,[r for r in partial if crosses(low,r)],dynamic)
        code.append(name+"_high:")
        emit(high,[r for r in partial if crosses(high,r)],dynamic)

    def leaf(box,fine):
        assert len(leaves)<256
        code.extend((f"  LDX #{len(leaves)}","  RTS"))
        leaves.append((*box,fine))

    code.append("event_leaf:")
    emit((0,224,0,144),REGIONS)
    for name, values in zip(("event_left","event_right","event_north","event_south",
                             "event_fine"),zip(*leaves)):
        code.append(table(name,values))
    print(f"{len(leaves)} ray traversal cells")
    return "\n".join(code)

def replace_block(source,start,end,text):
    first=source.index("\n"+start+"\n")+1
    last=source.index("\n"+end+"\n",first+1)+1
    return source[:first]+text.rstrip()+"\n"+source[last:]

def projection():
    return bytes(
        max(0,min(63,20-round((delta if delta<64 else delta-128)*23/(t+4))))
        for t in range(0,256,8) for delta in range(128)
    )

def build():
    source,chr_data,constants=live_source()
    room=(ROOT/"room_boundaries.asm").read_text()
    blocks={}
    for piece in ("\n"+room).split("\n; @replace "):
        if not piece.strip():
            continue
        name,_,body=piece.partition("\n")
        blocks[name]=body
    for start,end in (
        ("restart:","main:"),("main:","actions:"),
        ("draw_column:","bsp:"),("trace:","sector:"),
        ("next_point:","paint_gate:"),("project:","spillway_shade:"),
        ("pack_column:","nmi:"),("mirror_set_bounds:","mirror_finish:"),
    ):
        source=replace_block(source,start,end,blocks.pop(start))
    source=source.replace("  CMP #14\n  BCC @trace_done\n  CMP #18", "  CMP #29\n  BCC @trace_done\n  CMP #36",1)
    source=source.replace("sector_project:\n", """sector_project:
  JSR @schedule_leaf
""",1)
    source=source.replace("  LDA @title,Y", """  LDA $AE
  BEQ @hud_boundary_title
  LDA @fixed_title,Y
  BNE @hud_top_glyph
hud_boundary_title:
  LDA @title,Y
hud_top_glyph:""",1)
    source=source.replace("render:\n","render:\n  INC $A9\n  LDA #0\n  STA $AC\n  STA $AD\n",1)
    source=replace_block(source,"pitch_done:","draw_column:",blocks.pop("pitch_done:"))
    source+="\n"+blocks.pop("helpers")+"\n"+event_tree()+"\n"+pack_code()
    assert not blocks
    for name, data in (
        ("odd_top",(0,4,8,12)),("odd_bottom",(0,64,128,192)),
        ("even_top",(0,1,2,3)),("even_bottom",(0,16,32,48)),
        ("wide_top",(0,5,10,15)),("wide_bottom",(0,80,160,240)),
        ("chapter_x",(181,181,146,56,119,144)),("chapter_y",(28,85,89,24,90,25)),
        ("chapter_heading",(16,16,16,12,32,16)),("chapter_z",(40,10,8,40,0,40)),
    ):
        source+="\n"+table(name,data)
    source+="\n"+table("fixed_title",[6,9,24,5,4,0,33,31])
    source=re.sub(r"#(\d+)",lambda m:f"#${int(m[1]):02X}",source)
    code,labels=assemble(source,constants,origin=0xD000)
    assert len(code)<0x2ffa
    vectors=b"".join(labels[k].to_bytes(2,"little") for k in ("nmi","reset","irq"))
    prg=b"".join(math_banks()).ljust(BANK*14,b"\xff")+projection()+code.ljust(0x2ffa,b"\xff")+vectors
    header=b"NES\x1a"+bytes((8,1,0x41,0))+bytes(8)
    out=ROOT/"Sluice 09 Live - Full Showcase.nes"
    out.write_bytes(header+prg+chr_data)
    print(f"{out.stat().st_size} bytes, {len(code)} fixed code/level bytes")


if __name__=="__main__":
    build()
