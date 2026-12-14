"""Assemble the live 6502 renderer and its projection tables."""
from math import cos, sin, pi
from pathlib import Path
import re
from build import assemble, graphics

ROOT = Path(__file__).resolve().parent
STEP = .48
RAYS = 32
ANGLES = 64

def table(name, values):
    lines = [name + ":"]
    values = list(values)
    for i in range(0, len(values), 24):
        lines.append(".byte " + ",".join(str(v & 255) for v in values[i:i+24]))
    return "\n".join(lines)

def floodgate_tables():
    """Rasterize the bounds of one rectangular panel pivoting around its hinge.

    Each angle stores two Y limits per X at the same 1/16 scale as collision.
    Rays and controller movement use these same solid bounds.
    """
    code = []
    for angle in range(13):
        a = angle*pi/24
        forward_x, forward_y = cos(a), sin(a)
        low, high = [], []
        for x in range(158,202):
            covered = []
            for y in range(103,144):
                dx, dy = x-164, y-111
                along = dx*forward_x + dy*forward_y
                across = dy*forward_x - dx*forward_y
                if -1 <= along <= 33 and abs(across) <= 5.5:
                    covered.append(y)
            low.append(min(covered, default=255))
            high.append(max(covered, default=-1)+1)
        code.extend((table(f"panel_low_{angle}",low),table(f"panel_high_{angle}",high)))
    for side in ("low","high"):
        for name, byte in (("lo","<"),("hi",">")):
            code.extend((f"panel_{side}_{name}:",
                         ".byte "+",".join(f"{byte}@panel_{side}_{i}" for i in range(13))))
    return "\n".join(code)


def live_source():
    source = (ROOT / "live.asm").read_text()
    # The original cartridge's static sprite HUD and controller interface.
    original = (ROOT / "engine.asm").read_text()
    source += "\n" + original[original.index("input:"):original.index("vblank:")]
    hud = original[original.index("hud:"):original.index("nmi:")].replace("$05", "$06").replace("#$76", "#$5D").replace("#$BF", "#$A9").replace("#$B7", "#$A1")
    hud = hud.replace("  LDA #$00\n  STA $0602,X\n  LDA #$7C",
                      "  LDA $10\n  STA $0602,X\n  LDA #$7C")
    source += "\n" + hud.replace("  RTS\nnext_glyph:", "  JMP @lift_hud\nnext_glyph:")
    source += "\n" + original[original.index("chr_banks:"):]
    chr_data, glyphs = graphics()
    for name, text in (("title", "SLUICE09"), ("live", "- DRONE"), ("dead", "- CLEAR"),
                       ("lift_top", "LIFT TOP"), ("lift_low", "LIFT LOW"),
                       ("lift_up", "LIFT UP "), ("lift_down", "LIFT DN "),
                       ("spillway", "SPILLWAY"), ("basin", " BASIN  "),
                       ("bridge", " BRIDGE "), ("under", " BELOW  "),
                       ("rise", "APPROACH"), ("flood_shut", " SHUT   "),
                       ("flood_open", " OPEN   "), ("flood_opening", "OPENING "),
                       ("flood_closing", "CLOSING "), ("mirror_hud", " MIRROR "),
                       ("seen_hud", "CONTACT "), ("clear_hud", "  CLEAR ")):
        source += "\n" + table(name, (glyphs.index(c) for c in text))
    source += "\n" + floodgate_tables()
    source += "\n" + table("diagonal", (max(40, round(68-.225*x)) for x in range(176)))
    source += "\n" + table("stair_height", (
        40 if y < 40 else 8*max(0, 5-(y-40)//12) for y in range(144)))
    # A plane from (y=40, z=40) to (y=100, z=0). Y is in
    # sixteenths of a world unit and elevation is in thirty-seconds.
    source += "\n" + table("spillway_height", (
        max(0, min(40, ((100-y)*2+1)//3)) for y in range(144)))
    source += "\n" + table("west_approach", (
        min(72, 40+((y-40)*4+1)//3) for y in range(40,64)))
    source += "\n" + table("east_approach", (
        max(0, ((116-y)*72+17)//34) for y in range(82,117)))
    source += "\n" + table("stair_ink", (
        3 if (y-40)%12 >= 10 else 1+((y-40)//12&1) for y in range(144)))
    source += "\n" + table("top_bits", (0,5,10,15))
    source += "\n" + table("bottom_bits", (0,80,160,240))
    source += "\n" + table("row_lo", ((32*y)&255 for y in range(16)))
    source += "\n" + table("row_hi", ((32*y)>>8 for y in range(16)))

    angle_vectors = [(cos(h*2*pi/ANGLES), sin(h*2*pi/ANGLES)) for h in range(ANGLES)]
    source += "\n" + table("move_x", (round(x*3) for x,y in angle_vectors))
    source += "\n" + table("move_y", (round(y*3) for x,y in angle_vectors))
    c = {
        "cross": len(glyphs), "gun": len(glyphs)+1, "flash": len(glyphs)+2,
        "bridge_west": 112, "bridge_near": 64, "bridge_far": 82,
        "bridge_roof": 72,
    }
    return source, chr_data, c


def projection_pages():
    # One 256-byte page per ray depth, signed height delta as index.
    # Keep pitch in the renderer so both movement and spans use fine Z.
    data = bytearray()
    for depth in range(32):
        distance = (depth+1)*STEP
        for raw_delta in range(256):
            delta = raw_delta if raw_delta < 128 else raw_delta-256
            row = 20 - round(delta*23/(32*distance))
            data.append(max(0, min(63,row)))
    return data


def setup(transform=None, filename="Sluice 09 Live - Security Mirror.nes"):
    source, chr_data, c = live_source()
    if transform is not None:
        source = transform(source)
    angle_vectors = [(cos(h*2*pi/ANGLES), sin(h*2*pi/ANGLES)) for h in range(ANGLES)]
    # Put displacement tables in the two switchable banks and select adjacent
    # 8 KiB banks once. They contain vectors and projection values only.
    data = projection_pages()
    for component in (0,1):
        for frac in (True,False):
            for dx,dy in angle_vectors:
                for ray in range(RAYS):
                    screen = (ray+0.5-RAYS/2)/23
                    vec = (dx-dy*screen,dy+dx*screen)
                    increment = round(vec[component]*STEP*16*256)
                    data.append((increment if frac else increment>>8)&255)
    source = re.sub(r"#(\d+)", lambda m: f"#${int(m[1]):02X}", source)
    code, labels = assemble(source,c)
    assert len(data) == 0x4000 and len(code) < 0x3ffa
    vectors = b"".join(labels[k].to_bytes(2,"little") for k in ("nmi","reset","irq"))
    header = b"NES\x1a"+bytes((2,1,0x41,0))+bytes(8)
    rom = header+data.ljust(0x4000,b"\xff")+code.ljust(0x3ffa,b"\xff")+vectors+chr_data
    (ROOT/filename).write_bytes(rom)
    print(f"{len(rom)} bytes, {len(code)} fixed code/data, {len(data)} math data")
    return labels

if __name__ == "__main__":
    setup()
