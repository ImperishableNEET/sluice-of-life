"""Material colour for the adaptive NES viewport."""
import re

from build_live import table

# The low bits still select the existing 2-bit tile pattern. Higher bits
# nominate an attribute palette. Shared pixels keep their luminance index.
WATER, STEEL, GATE = 4, 8, 16
ROOM = (0x0F,0x00,0x10,0x20, 0x0F,0x01,0x1C,0x2C,
              0x0F,0x07,0x17,0x27, 0x0F,0x06,0x16,0x26)


def attribute_code():
    """Build attributes in the unused low stack page, one half-byte at a time."""
    lines = """
choose_attributes:
  TYA
  AND #1
  BEQ @attribute_even
  RTS
attribute_even:
  TYA
  LSR A
  LSR A
  LDX $04
  CPX #2
  BEQ @attribute_bank
  ORA #32
attribute_bank:
  TAX
  TYA
  AND #2
  BNE @attribute_choose_right
  JMP @attribute_left
attribute_choose_right:
  JMP @attribute_right
"""
    for side in ("left", "right"):
        lines += f"attribute_{side}:\n"
        for row in range(4):
            for half in range(2):
                start = 0x700 + 8 * row + 4 * half
                lines += f"  LDA ${start:04X}\n"
                for address in range(start + 1, start + 4):
                    lines += f"  ORA ${address:04X}\n"
                lines += "  TAY\n"
                lookup = f"attribute_{side}_{half}"
                lines += f"  LDA @{lookup},Y\n"
                lines += "  ORA $DC\n" if half else "  STA $DC\n"
            target = 0x100 + row * 8
            if side == "right":
                lines += f"  ORA ${target:04X},X\n"
            lines += f"  STA ${target:04X},X\n"
        lines += "  LDY $DD\n  RTS\n"
    lines += """
upload_attributes:
  LDA $45
  EOR #1
  ASL A
  ASL A
  ORA #$23
  STA $2006
  LDA #$C0
  STA $2006
  LDA $42
  CMP #2
  BEQ @attributes_low
  JMP @attributes_high
"""
    for name,start in (("low",0x100),("high",0x120)):
        lines += f"attributes_{name}:\n"
        for address in range(start,start+32):
            lines += f"  LDA ${address:04X}\n  STA $2007\n"
        lines += "  RTS\n"
    # Favour a thin slab silhouette over water or a gate behind it.
    choice = [2 if i & STEEL else 3 if i & GATE else 1 if i & WATER else 0
              for i in range(32)]
    for side, shift in (("left", 0), ("right", 2)):
        for half in range(2):
            lines += "\n" + table(f"attribute_{side}_{half}",
                                  (v << (shift + half * 4) for v in choice))
    return lines


def colour_source(source):
    def section(start,end,replacements):
        nonlocal source
        i=source.index(start)
        j=source.index(end,i+len(start))
        part=source[i:j]
        for before,after in replacements:
            assert before in part, (start,before)
            part=part.replace(before,after)
        source=source[:i]+part+source[j:]

    section("spillway_shade:","pack_column:",[
        ("LDA #2\n  JMP @floor_fill","LDA #6\n  JMP @floor_fill"),
        ("LDA #1\n  JMP @floor_fill","LDA #5\n  JMP @floor_fill"),
        ("LDA #3\n  JMP @floor_fill","LDA #7\n  JMP @floor_fill")])
    section("paint_gate:","wall:",[("LDA #1","LDA #17"),("LDA #2","LDA #18"),("LDA #3","LDA #19")])
    section("trace_done:","clip_bridge:",[
        ("LDA #2","LDA #10"),("deck_dark:\n  LDA #1","deck_dark:\n  LDA #10"),
        ("shade_soffit:\n  LDA #1","shade_soffit:\n  LDA #9"),("LDA #3","LDA #11")])
    section("bridge_stripe_pixels:","foley:",[("LDA #3","LDA #11")])

    # For a real wall hit, retry along the previous X at the current Y.
    # A solid result indicates a Y-facing wall. Corners use that same tie-break.
    stop=source.index("wall:\n  LDA $2A",source.index("paint_gate:"))
    end=source.index("wall_color:",stop)
    source=source[:stop]+"""wall:
  LDA $2A
  CMP $2B
  BEQ @finish
  LDA #2
  LDX $29
  CPX $BE
  BCS @shade_wall_distance
  LDA $20
  PHA
  LDA $22
  SEC
  SBC $25
  LDA $20
  SBC $24
  STA $20
  JSR @bsp
  TAX
  PLA
  STA $20
  LDA #2
  CPX #$FF
  BNE @shade_wall_distance
  LDA #3
shade_wall_distance:
  LDX $29
  CPX #$90
  BCC @wall_position
  SEC
  SBC #1
wall_position:
  LDY $2A
"""+source[end:]
    source=source.replace("tinted:\n  .byte 1,0,1,3",table("tinted",[i if i in (9,11) else (1,0,1,3)[i&3] for i in range(32)]).strip())
    for label in ("wide_top","wide_bottom","odd_top","odd_bottom","even_top","even_bottom"):
        match=re.search(rf"(?m)^{label}:\n\.byte ([^\n]+)",source)
        assert match,label
        source=source[:match.start()]+ "\n" +table(label,[int(v) for v in match[1].split(",")]*8).strip()+source[match.end():]

    # Each pack call has the physical tile X in Y. Even tile columns
    # sample the ray at the left edge of each 16px attribute quadrant.
    for label in ("pack_narrow_2","pack_narrow_4","pack_wide_2","pack_wide_4"):
        source=source.replace(label+":\n",label+":\n  STY $DD\n  JSR @choose_attributes\n",1)
    # The third stripe also writes attributes and performs OAM DMA.
    # Unroll its 128 tile writes with absolute loads to recover vblank time.
    for buffer in (2, 4):
        page = buffer + 1
        original = f"  LDY #128\n  JSR @copy_{page}\n  JMP @copy_{page}"
        assert original in source
        source = source.replace(original, f"  JMP @colour_tail_{page}", 1)
        source += f"\ncolour_tail_{page}:\n"
        for address in range(page * 256 + 128, (page + 1) * 256):
            source += f"  LDA ${address:04X}\n  STA $2007\n"
        source += "  RTS\n"
    source=source.replace("  INC $46\n", "  JSR @upload_attributes\n  INC $46\n",1)
    start=source.index("  LDA #$3F",source.index("title_practice:"))
    end=source.index("  LDA #$20",start)
    source=source[:start]+"""  LDA #$3F
  STA $2006
  LDA #0
  STA $2006
  LDX #0
room_palette:
  LDA @room_colours,X
  STA $2007
  INX
  CPX #16
  BNE @room_palette
"""+source[end:]
    return source+"\n"+attribute_code()+ "\n" +table("room_colours",ROOM)

