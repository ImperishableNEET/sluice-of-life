"""Build Sluice 09's matched fixed-step/BSP boundary comparison cartridge."""
from math import ceil, cos, pi, sin
from pathlib import Path
import re

from build import assemble, graphics

ROOT = Path(__file__).resolve().parent
BANK = 8192

# Leaves are floor height, ceiling height, and floor material. The ramp's
# height is the same affine function of Y in both rendering paths.
SOLID = (255,120,0)
UPPER = (40,120,1)
CHANNEL = (0,120,1)
RAMP = (254,120,3)
LOWER = (0,120,1)
WINDOW = (26,76,2)
ALCOVE = (0,96,3)
PIER = (255,120,4)
PIER_ROW = ("x", 81, CHANNEL,
            ("x", 88, PIER, ("x", 105, CHANNEL, ("x", 112, PIER, CHANNEL))))
BASIN = ("y", 114, CHANNEL, ("y", 124, PIER_ROW, CHANNEL))

TREE = ("y", 36, UPPER,
        ("x", 72,
         ("y", 49, UPPER,
          ("y", 109, LOWER,
           ("x", 29, ALCOVE, CHANNEL))),
         ("x", 120,
          ("y", 96, RAMP, BASIN),
          ("x", 133,
           ("y", 55, UPPER, ("y", 108, WINDOW, LOWER)),
           ("y", 53, UPPER,
            ("y", 67, ("x", 158, SOLID, CHANNEL),
             ("y", 118, CHANNEL, ALCOVE)))))))

def table(label, data):
    values = list(data)
    return label+":\n"+"\n".join(
        ".byte "+",".join(str(v&255) for v in values[i:i+24])
        for i in range(0,len(values),24)
    )

def compile_bsp():
    """Emit branches and rectangular leaf exit planes from the same tree."""
    leaves = []
    code = []
    def emit(node, box):
        if len(node) == 3 and isinstance(node[0], int):
            code.extend((f"  LDX #{len(leaves)}","  RTS"))
            leaves.append((*node,*box))
            return
        axis, split, low, high = node
        branch = f"split_{len(code)}"
        slot = 0 if axis == "x" else 2
        near = list(box)
        far = list(box)
        near[slot+1] = split
        far[slot] = split
        code.extend((f"  LDA ${0x20+slot//2:02x}", f"  CMP #{split}",
                     f"  BCS @{branch}"))
        emit(low, near)
        code.append(branch+":")
        emit(high, far)

    code.extend(("bsp:", "  LDA $20", "  CMP #192", "  BCS @bsp_out",
                 "  LDA $21", "  CMP #144", "  BCC @bsp_room",
                 "bsp_out:", "  LDX #0", "  RTS", "bsp_room:"))
    leaves.append((*SOLID,0,192,0,144))
    emit(TREE, (0,192,0,144))
    for name, values in zip(("floors","ceilings","materials","west_edges",
                             "east_edges","north_edges","south_edges"), zip(*leaves)):
        code.append(table(name,values))
    return "\n".join(code)

def pack_code():
    """Pack the 2x2 pixel quadrants directly into each inactive nametable."""
    code = []
    for wide in (False,True):
        label = "pack_wide" if wide else "pack_narrow"
        for base in (0x0200,0x0400):
            code.append(f"{label}_{base>>8}:")
            for r in range(16):
                code.append(f"  LDX ${0x0700+2*r:04X}")
                code.append("  LDA @odd_top,X" if wide else "  LDA @wide_top,X")
                code.append(f"  LDX ${0x0701+2*r:04X}")
                code.append("  ORA @odd_bottom,X" if wide else "  ORA @wide_bottom,X")
                if wide:
                    code.extend((f"  LDX ${0x0720+2*r:04X}", "  ORA @even_top,X",
                                 f"  LDX ${0x0721+2*r:04X}", "  ORA @even_bottom,X"))
                code.append(f"  STA ${base+32*r:04X},Y")
            code.append("  RTS")
    return "\n".join(code)

def math_banks():
    """Each bank holds time-to-plane and travel maps for 16 component speeds."""
    banks = []
    for base in range(0,96,16):
        times = bytearray()
        travel = bytearray()
        for v in range(base,base+16):
            times.extend(min(255,ceil(d*64/v)) if v else 255 for d in range(256))
            travel.extend(min(255,t*v//64) for t in range(256))
        banks.append(bytes(times+travel))
    for start_heading in (0,32):
        vectors = bytearray()
        for h in range(start_heading,start_heading+32):
            a = h*2*pi/64
            for width,tangent in ((64,.90),(32,.70)):
                offsets = [((i+.5)*2/width-1)*tangent for i in range(width)]
                vectors.extend(round(64*(cos(a)-sin(a)*v))&255 for v in offsets)
                vectors.extend(round(64*(sin(a)+cos(a)*v))&255 for v in offsets)
            vectors.extend(bytes(64))
        banks.append(bytes(vectors))
    return banks

def projection_bank():
    out = bytearray()
    for depth in range(64):
        distance = max(.125,(depth*4+2)/16)
        for raw in range(128):
            dz = (raw if raw<64 else raw-128)/16
            y = 11-round(dz*23/distance)
            out.append(max(0,min(32,y)))
    return bytes(out)

def build():
    live = (ROOT/"live.asm").read_text()
    first = live[live.index("reset:"):live.index("restart:")]
    first += "  LDA #2\n  STA $12\n"
    uploader = live[live.index("nmi:"):live.index("; A second HUD row")]
    original = (ROOT/"engine.asm").read_text()
    gamepad = original[original.index("input:"):original.index("vblank:")]
    palette = original[original.index("chr_banks:"):]
    source = "\n".join((first,(ROOT/"boundary.asm").read_text(),uploader,
                       gamepad,palette,compile_bsp(),pack_code()))
    for name, data in (
        ("grade",(max(0,min(40,((96-y)*2+1)//3)) for y in range(144))),
        ("move_x",(round(cos(h*2*pi/64)*3) for h in range(64))),
        ("move_y",(round(sin(h*2*pi/64)*3) for h in range(64))),
        ("odd_top",(0,4,8,12)),("odd_bottom",(0,64,128,192)),
        ("even_top",(0,1,2,3)),("even_bottom",(0,16,32,48)),
        ("wide_top",(0,5,10,15)),("wide_bottom",(0,80,160,240)),
    ):
        source += "\n"+table(name,data)
    chr_data,glyphs = graphics()
    for name, text in (("title","SLUICE09"),("fixed32","STEP 32 "),("bsp32"," BSP 32 "),
                       ("bsp64"," BSP 64 "),("fixed64","STEP 64 ")):
        source+="\n"+table(name,(glyphs.index(c) for c in text))
    source=re.sub(r"#(\d+)",lambda m:f"#${int(m[1]):02X}",source)
    program,labels=assemble(source,{"cross":len(glyphs)},origin=0xE000)
    assert len(program)<0x1ffa
    vectors=b"".join(labels[k].to_bytes(2,"little") for k in ("nmi","reset","irq"))
    data=math_banks()
    assert all(len(b)==BANK for b in data)
    prg=b"".join(data).ljust(BANK*14,b"\xff")+projection_bank()+program.ljust(0x1ffa,b"\xff")+vectors
    header=b"NES\x1a"+bytes((8,1,0x41,0))+bytes(8)
    (ROOT/"Sluice 09 Live - Boundary Renderer.nes").write_bytes(header+prg+chr_data)
    print(f"{len(prg)//1024} KiB PRG, {len(program)} bytes of code and fixed game data")

if __name__=="__main__":
    build()
