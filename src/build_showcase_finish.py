"""Route marks, startup card, mechanical audio and the bridge visibility cap."""
import argparse
from pathlib import Path
import re

import numpy as np
from build import assemble, graphics, tile_bytes
from build_live import projection_pages, table
from build_middle_showcase import BANK, direction_banks
from build_adaptive_showcase import adaptive_source
from build_showcase import ROOT
from colour import colour_source
from readable_font import install_font

CONTROLS=(
    ("D PAD","MOVE AND TURN"),
    ("B","FIRE"),
    ("A","USE MACHINERY"),
    ("START","RESTART"),
    ("SELECT","SCENE SELECT"),
)
CARD=(
    *((row, " " * 28) for row in (3, 4, 5)),
    (7,"LIGHT ALL SIX LAMPS"),
    *((10+2*i, f"{key:>9}  {action:<15}") for i,(key,action) in enumerate(CONTROLS)),
    (26,"IMPERISHABLE_NEET, 2026"),
    # The prompt is last so the blink loop can reuse its string pointer.
    (23,"PRESS START TO PLAY"),
)

def logo_tiles(frame):
    """Draw a slanted, two-tone display face in 28 by 3 background tiles."""
    letters = {
        "S": (15, 16, 16, 14, 1, 1, 30),
        "L": (16, 16, 16, 16, 16, 16, 31),
        "U": (17, 17, 17, 17, 17, 17, 14),
        "I": (31, 4, 4, 4, 4, 4, 31),
        "C": (15, 16, 16, 16, 16, 16, 15),
        "E": (31, 16, 16, 30, 16, 16, 31),
        "O": (14, 17, 17, 17, 17, 17, 14),
        "F": (31, 16, 16, 30, 16, 16, 16),
    }
    face = np.zeros((24, 224), dtype=np.uint8)
    x = 2
    for ch in "SLUICE OF LIFE":
        if ch == " ":
            x += 6
            continue
        for y in range(21):
            for col in range(5):
                if letters[ch][y // 3] & (16 >> col):
                    left = x + col * 3 + (20 - y) // 5
                    face[y, left:left+4] = 3 if y < 11 else 2
        x += 17
    # A four-second tide with two travelling waves and a specular sweep.
    # R3 and R4 swap only the logo. Text sits in the two fixed banks.
    y, x = np.indices(face.shape)
    phase = frame * (2*np.pi/120)
    water = (12 + 5*np.cos(phase) + 1.6*np.sin(x*.083 - phase*3)
             + .7*np.sin(x*.18 - phase*5))
    ink = face != 0
    depth = y - water
    face[ink] = np.where(depth[ink] >= 0, 2, 3)
    face[ink & (depth >= 0) & (depth < 1)] = 1
    face[ink & (depth >= 1) & (depth < 2)] = 3
    sweep = x + y*.5 - (frame-26)*4
    face[ink & (sweep > 3) & (sweep <= 6)] = 2
    face[ink & (abs(sweep) <= 3)] = 3
    shadow = np.roll(face, (2, 1), axis=(0, 1))
    face[(face == 0) & (shadow != 0)] = 1
    for cx,cy in [(16,3),(90,6),(133,3),(184,6),(218,3)]:
        radius = 3 - abs(frame - round((cx+cy*.5)/4+26))
        if radius > 0:
            face[cy-radius:cy+radius+1,cx]=3
            face[cy,cx-radius:cx+radius+1]=3
    return b"".join(tile_bytes(face[y:y+8, x:x+8])
                    for y in range(0, 24, 8) for x in range(0, 224, 8))


def build(distance, output, mmc5=False, packer=False, fx=False, rows=32, texture=False, skip=False, visibility=False, circuit=False, stream=False, ray_step=False, paired=False, turbo=False, classic_optimized=False):
    source,chr,constants=adaptive_source()
    source=source.replace("  LDA #$88\n  STA $2000\nrestart:","  JMP @controls_card\nrestart:",1)
    source=source.replace("  LDA #$01\n  STA $4015","  LDA #$0F\n  STA $4015\n  LDA #0\n  STA $4001\n  STA $4005\n  STA $4008\n  STA $400C",1)
    source=source.replace("  JSR @adaptive_quality\n  LDA $0D","  JSR @adaptive_quality\n  JSR @bridge_range\n  LDA $0D",1)
    source=source.replace("  CMP #28\n  BCS @wall\n  JMP @ray_step","  CMP $C2\n  BCC @continue_ray\n  JMP @range_end\ncontinue_ray:\n  JMP @ray_step",1)
    # The projection page already tracks depth. Compare it to the end page.
    source=source.replace("  INC $31\n  LDA $31\n  CMP $C2", "  LDA $29\n  CMP $BE", 1)
    source=source.replace("  JSR @bridge_range", "  JSR @bridge_range\n  LDA $C2\n  ORA #$80\n  STA $BE", 1)
    source=source.replace("  STA $52\n  STA $64","  STA $52\n  STA $C6\n  STA $64",1)
    source=source.replace("  STA $51\n  LDA #$FF","  STA $51\n  STA $C5\n  LDA #$FF",1)
    source=source.replace("  STA $30\n  LDA $2E","  STA $30\n  JSR @route_stripe\n  BCC @floor_route_checked\n  LDA #11\n  JMP @floor_fill\nfloor_route_checked:\n  LDA $2E",1)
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
    # Clock the title without running the room upload or gameplay input.
    source=source.replace("nmi:\n  PHA", """nmi:
  PHA
  LDA $CB
  CMP #1
  BNE @room_interrupt
  INC $0D
  PLA
  RTI
room_interrupt:""",1)
    # Capture taps between renderer ticks. The title still polls directly.
    source=source.replace("nmi_exit:\n  PLA", "nmi_exit:\n  JSR @sample_pad\n  PLA",1)
    source=source.replace("  STA $14\n  LDA #0\n  STA $2001", "  STA $CC\n  LDA #0\n  STA $2001",1)
    start=source.index("main:\n")
    end=source.index("shot:\n",start)
    source=source[:start]+"""main:
  JSR @consume_pad
  BNE @retry
  LDA $D6
  BNE @actions
  LDA $38
  AND #32
  BEQ @actions
  INC $A8
  LDA $A8
  CMP #6
  BCC @practice_restart
  LDA #0
  STA $A8
practice_restart:
  JMP @restart
retry:
  LDA $D6
  BEQ @practice_restart
  LDA #0
  STA $D1
  STA $D7
  STA $D8
  STA $DA
  LDA #48
  STA $D9
  LDA #1
  STA $A8
  JMP @restart
actions:
  LDA #0
  STA $11
  STA $17
  LDA $38
  AND #128
  BEQ @shot
  JSR @use_machinery
"""+source[end:]
    source=source.replace("shot:\n  LDA $38\n  BPL @gate",
                          "shot:\n  LDA $38\n  AND #64\n  BEQ @gate",1)
    start=source.index("lift_action:\n")
    end=source.index("lift_tick:\n",start)
    source=source[:start]+"lift_action:\n"+source[end:]
    source=source.replace("  JSR @hud\n", "  JSR @mission\n  JSR @rail\n  JSR @hud\n",1)
    source=source.replace("  LDA $47\n  BEQ @nmi_exit\n  JSR @foley", """  LDA $47
  BEQ @check_award
  JSR @foley
check_award:
  LDA $D3
  BEQ @nmi_exit
  JSR @award_note""",1)
    start=source.index("  LDA #$64\n  STA $18\nfooter:")
    end=source.index("  LDA #$5D",start)
    source=source[:start]+"""  LDA #$60
  STA $18
  LDY $D2
footer:
  LDA #$D0
  STA $0600,X
  LDA @hints,Y
  STA $0601,X
  LDA #1
  STA $0602,X
  LDA $18
  STA $0603,X
  JSR @next_glyph
  CPX #64
  BNE @footer
"""+source[end:]
    source=source.replace("  LDX $A8\n  LDA @chapter_x,X", """  LDX $A8
  LDA $D6
  BEQ @spawn_checkpoint
  LDX #0
spawn_checkpoint:
  LDA @chapter_x,X""",1)
    source=source.replace("  CMP #194\n  BCS @spillway_rail\n  AND #7", """  CMP #194
  BCS @spillway_rail
  LDA $D6
  BEQ @still_water
  LDA #104
  SEC
  SBC $D8
  CMP $21
  BCS @moving_water
  JMP @checker
moving_water:
  LDA $21
  SEC
  SBC $D7
  EOR $20
  JMP @water_pattern
still_water:
  LDA $20
water_pattern:
  AND #7""",1)
    source=source.replace("east:\n  CPY #128", """east:
  LDX $D6
  BEQ @east_terrain
  LDX $A8
  CPX #5
  BNE @east_terrain
  CPY #136
  BCC @east_terrain
  CPY #153
  BCS @east_terrain
  CMP #116
  BCC @east_terrain
  CMP #120
  BCS @east_terrain
  LDX $D9
  BEQ @east_terrain
  TXA
  LDX #$4B
  RTS
east_terrain:
  CPY #128""",1)
    source+="\n"+(ROOT/"mission.asm").read_text()
    _,glyphs=graphics()
    source=source.replace("JSR @draw_adaptive_glyph","JSR @draw_progress_glyph",1)
    source+="\n"+table("progress_caption",(glyphs.index(c) for c in " 0 OF 6 "))
    constants["digit_zero"]=glyphs.index("0")
    hints={"bridge":"TO DECK","ramp":"UP RAMP","open":"A  OPEN","pass":"GO THRU",
           "corner":"GO ROUND","fire":"B  FIRE","lift":"TO LIFT","select":"A  RIDE","slot":"WAIT",
           "close":"A  CLOSE","stairs":"GO DOWN","clear":"CLEARED","finish":"ALL DONE","exit":"TO EXIT",
           "north":"TURN N","east":"TURN E"}
    for i,(key,text) in enumerate(hints.items()):
        assert len(text)<=8
        constants["hint_"+key]=8*i
    source+="\n"+table("hints",(glyphs.index(c) for t in hints.values() for c in t.center(8)))
    # The older location test calls the shutter and stair landing MIRROR.
    # Keep the true bridge labels and identify these two checkpoint areas.
    source=source.replace("hud_outside_bridge:\n", """hud_outside_bridge:
  LDA $A8
  CMP #4
  BNE @try_stairs_label
  LDA $00
  CMP #103
  BCC @other_labels
  CMP #139
  BCS @other_labels
  LDA $01
  CMP #71
  BCC @other_labels
  CMP #110
  BCS @other_labels
  LDA #<@shutter_label
  LDY #>@shutter_label
  JMP @hud_lift_label
try_stairs_label:
  CMP #5
  BNE @other_labels
  LDA $00
  CMP #128
  BCC @other_labels
  CMP #160
  BCS @other_labels
  LDA $01
  CMP #104
  BCS @other_labels
  LDA #<@stairs_label
  LDY #>@stairs_label
  JMP @hud_lift_label
other_labels:
""",1)
    for key,text in (("shutter_label","SHUTTER "),("stairs_label"," STAIRS ")):
        source+="\n"+table(key,(glyphs.index(c) for c in text))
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
    install_font(title_chr,glyphs)
    for index,(ch,glyph_rows) in enumerate(patterns.items(),48):
        start=4096+index*16
        assert not any(title_chr[start:start+16])
        title_chr[start:start+16]=glyph_rows+glyph_rows
        card_glyphs[ch]=index
    for index,glyph_rows in enumerate(([0,60,66,66,66,66,60,0],[0,60,126,126,126,126,60,0]),50):
        start=4096+index*16
        assert not any(title_chr[start:start+16])
        title_chr[start:start+16]=bytes(glyph_rows)*2
    logo=logo_tiles(0)
    base=4096+64*16
    assert not any(title_chr[base:base+len(logo)])
    title_chr[base:base+len(logo)]=logo
    # Duplicate only the lettering, leaving the sprite font untouched.
    for i in range(len(glyphs)):
        dst=4096+(192+i)*16
        assert not any(title_chr[dst:dst+16])
        title_chr[dst+8:dst+16]=title_chr[4096+i*16:4096+i*16+8]
    # 120 pairs of 1 KiB MMC3 banks, padded to a 256 KiB CHR chip.
    for frame in range(120):
        title_chr.extend(logo_tiles(frame).ljust(2048,b"\0"))
    chr=bytes(title_chr).ljust(256*1024,b"\0")
    for i,(row,text) in enumerate(CARD):
        tiles=list(range(64+i*28,64+(i+1)*28)) if i<3 else [card_glyphs[c] for c in text]
        if 10 <= row <= 20 or row == 23:
            end=9 if row != 23 else len(text)
            tiles[:end]=[192+t for t in tiles[:end]]
        source+="\n"+table(f"card_line_{i}",tiles+[255])
    constants.update(prompt_row=len(CARD)-1,card_count=len(CARD),deck_distance=distance)
    # Paint both faces into their existing ray silhouettes.
    # These landmarks affect colour only, leaving the hit interval intact.
    source=source.replace("  JSR @project\n  CMP $2A\n  BCS @drone_top",
                          "  JSR @project\n  STA $E0\n  CMP $2A\n  BCS @drone_top",1)
    source=source.replace("  STA $33\n  INC $34", """  STA $33
  LDA $6F
  CMP #2
  BEQ @face_mirror_axis
  LDA $20
  CLC
  ADC #63
  BNE @face_store_axis
face_mirror_axis:
  LDA $21
face_store_axis:
  STA $E1
  LDA $6F
  CMP #1
  BEQ @lift_landmarks
  LDA #33
  JSR @project
  STA $E2
  LDA #22
  JSR @project
  STA $E3
  LDA #26
  JSR @project
  STA $E4
  JMP @landmarks_ready
lift_landmarks:
  LDA #43
  JSR @project
  STA $E2
  LDA #32
  JSR @project
  STA $E3
  LDA #37
  JSR @project
  STA $E4
landmarks_ready:
  INC $34""",1)
    ink_start=source.index("draw_drone_ink:\n")
    ink_end=source.index("  LDA $64\n",ink_start)
    source=source[:ink_start]+"""draw_drone_ink:
  LDY $32
  JMP @paint_face
face_done:
"""+source[ink_end:]
    source+="""
paint_face:
  LDA $E1
  CMP #119
  BCC @face_jacket
  CMP #125
  BCS @face_jacket
face_row:
  CPY $E0
  BNE @face_lower
  LDA $6F
  CMP #2
  BEQ @face_hair
  BNE @face_cheek
face_lower:
  CPY $E3
  BCS @face_coat
  CPY $E2
  BNE @face_mouth
  LDA $E1
  CMP #121
  BCC @face_hair
  CMP #123
  BCS @face_hair
  BCC @face_cheek
face_mouth:
  CPY $E4
  BNE @face_cheek
  LDA $E1
  CMP #121
  BCC @face_cheek
  CMP #123
  BCC @face_hair
face_cheek:
  LDA $6F
  CMP #1
  BEQ @lift_cheek
  LDA #11
  BNE @face_write
lift_cheek:
  LDA #2
  BNE @face_write
face_hair:
  LDA $6F
  CMP #1
  BEQ @face_coat
  LDA #9
  BNE @face_write
face_coat:
  LDA #1
  BNE @face_write
face_jacket:
  LDA #1
  CPY $38
  BNE @face_write
  LDA #1
face_write:
  STA $0700,Y
  INY
  CPY $33
  BEQ @face_end
  LDA $E1
  CMP #119
  BCC @face_jacket
  CMP #125
  BCS @face_jacket
  JMP @face_row
face_end:
  JMP @face_done
"""
    source=colour_source(source)
    if mmc5:
        from mmc5 import convert
        source,chr=convert(source,chr)
        if fx:
            from fxbuild import attach
            source=attach(source)
        elif packer:
            from packer import attach
            source=attach(source)
    source=re.sub(r"#(\d+)",lambda m:f"#${int(m[1]):02X}",source)
    if fx and (rows>=64 or texture):
        from fxdetail import adapt
        source=adapt(source,rows,texture)
    if skip:
        from fxdetail import skip_hidden
        source=skip_hidden(source, visibility)
    if visibility:
        from fxdetail import visible_spans
        source=visible_spans(source)
    if circuit:
        from fxdetail import drawing_circuit
        source=drawing_circuit(source)
    if ray_step:
        from fxdetail import ray_stepper
        source=ray_stepper(source)
    if paired:
        # Each processor executes the same loop with a different starting parity.
        source=source.replace("  INC $05\n  LDA $05\n  CMP $5605\n  BNE @fx_column",
                              "  INC $05\n  INC $05\n  LDA $05\n  CMP $5605\n  BCC @fx_column")
    if turbo:
        from fxdetail import turbo_program
        source=turbo_program(source)
    if rows==96:
        from fxdetail import depth96
        source=depth96(source)
    if classic_optimized:
        from classic_optimized import optimize
        source=optimize(source)
    code,labels=assemble(source,constants)
    assert len(code)<0x3ffa
    if mmc5:
        assert labels["mmc5_boot"] >= 0xE000
        labels["reset"]=labels["mmc5_boot"]
    vectors=b"".join(labels[k].to_bytes(2,"little") for k in ("nmi","reset","irq"))
    data=projection_pages()+direction_banks()+direction_banks(tuple(range(4,256,8)),128)
    if rows>=64:
        from fxdetail import projection
        data=projection(rows)+data[8192:]
    prg=data.ljust(6*BANK,b"\xff")+code.ljust(0x3ffa,b"\xff")+vectors
    if fx:
        # Two private execution addresses in unused PRG bank four.
        addresses=b"".join(labels[k].to_bytes(2,"little") for k in ("fx_entry","fx_done"))
        prg=prg[:4*BANK]+addresses+prg[4*BANK+4:]
        if texture or rows==64:
            prg=prg[:32772]+bytes([rows,int(texture)])+prg[32774:]
    if circuit:
        prg=prg[:32774]+(b'CT' if turbo else b'CP' if paired else b'CR' if ray_step else b'CS' if stream else b'CD')+prg[32776:]
    if texture:
        from fxdetail import install_tables
        prg=install_tables(prg,rows)
    header=b"NES\x1a"+bytes((4,32,0x51 if mmc5 else 0x41,0))+bytes(8)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_bytes(header+prg+chr)
    print(output.name, len(code), "code bytes;",distance,"bridge steps")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--bridge-distance",type=int,choices=(18,22,28),default=18)
    parser.add_argument("--mmc5", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--packer", action="store_true", help="Experimental JSNES extension")
    parser.add_argument("--fx",action="store_true",help="Experimental dual processor simulation")
    parser.add_argument("--rows",type=int,choices=[32,64,96],default=32)
    parser.add_argument("--texture",action="store_true")
    parser.add_argument("--skip-hidden",action="store_true")
    parser.add_argument("--visibility",action="store_true",help="Cull spans covered by the bridge before shading")
    parser.add_argument("--circuit",action="store_true",help="Use the 64-row combined FX build with column drawing hardware")
    parser.add_argument("--stream",action="store_true",help="Overlap tile conversion with the next columns on the FX drawing circuit")
    parser.add_argument("--ray-step",action="store_true",help="Stream tiles and advance 8.8 rays in cartridge hardware")
    parser.add_argument("--paired",action="store_true",help="Use two interleaved FX ray processors at the same clock")
    parser.add_argument("--turbo", action="store_true", help="Use four 96-column FX lanes with one-refresh pacing")
    parser.add_argument("--classic-optimized",action="store_true",help="Optimize the native MMC3 or MMC5 renderer")
    args=parser.parse_args()
    if args.turbo:
        args.paired=True
        if args.rows==96:
            parser.error("--turbo uses 64 vertical samples")
        if args.output is None:
            args.output=ROOT.parent/"build"/"turbo.bin"
    if args.rows==96 and not args.paired:
        parser.error("--rows 96 requires --paired")
    if args.paired:
        args.ray_step=True
        if args.output is None:
            args.output=ROOT.parent/"build"/("depth.bin" if args.rows==96 else "paired.bin")
    if args.ray_step:
        args.stream=True
        if args.output is None:
            args.output=ROOT.parent/"build"/"step.bin"
    if args.stream:
        args.circuit=True
        if args.output is None:
            args.output=ROOT.parent/"build"/"stream.bin"
    if args.circuit:
        args.fx=args.texture=args.visibility=args.skip_hidden=True
        args.rows=max(64,args.rows)
        if args.output is None:
            args.output=ROOT.parent/"build"/"circuit.bin"
    if args.visibility and not (args.fx and args.texture and args.rows>=64):
        parser.error("--visibility requires --fx --texture --rows 64")
    if args.skip_hidden and not (args.fx and args.texture and args.rows>=64):
        parser.error("--skip-hidden requires --fx --texture --rows 64")
    if (args.rows>=64 or args.texture) and not args.fx:
        parser.error("detail options require --fx")
    if args.fx:
        build(args.bridge_distance,args.output or ROOT.parent/"build"/"fx.bin",mmc5=True,fx=True,rows=args.rows,texture=args.texture,skip=args.skip_hidden,visibility=args.visibility,circuit=args.circuit,stream=args.stream,ray_step=args.ray_step,paired=args.paired,turbo=args.turbo)
        raise SystemExit(0)
    if args.packer:
        args.mmc5=True
    name="sluice-of-life-mmc5.nes" if args.mmc5 else "sluice-of-life.nes"
    if args.packer:
        name="experimental-packer.bin"
    if args.classic_optimized:
        if args.packer:
            parser.error("--classic-optimized requires native MMC3 or MMC5")
        name="sluice-of-life-mmc5-optimized.nes" if args.mmc5 else "sluice-of-life-mmc3-optimized.nes"
    build(args.bridge_distance,args.output or ROOT.parent/"build"/name,args.mmc5,args.packer,classic_optimized=args.classic_optimized)
