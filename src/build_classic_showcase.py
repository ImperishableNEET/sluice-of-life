"""Reuse the original 32-column renderer with the full showcase checkpoints."""
from build_live import setup, table
from build_showcase import ROOT, replace_block

def classic_controls(source):
    room=(ROOT/"room_boundaries.asm").read_text()
    restart=room.split("; @replace restart:\n",1)[1].split("; @replace main:",1)[0]
    main=room.split("; @replace main:\n",1)[1].split("; @replace pitch_done:",1)[0]
    main=main.split("comparison_input:",1)[0].replace("@comparison_input","@actions")
    source=replace_block(source,"restart:","main:",restart)
    source=replace_block(source,"main:","actions:",main)
    # Use the same instrumentation points as the 64-column comparison build.
    source=source.replace("render:\n","render:\n  INC $A9\n  LDA #0\n  STA $AC\n  STA $AD\n",1)
    source=source.replace("  JSR @bsp\n  CMP #$FD","  INC $AC\n  BNE @classic_ray_point\n  INC $AD\nclassic_ray_point:\n  JSR @bsp\n  CMP #$FD",1)
    source=source.replace("wait_buffer:\n","  LDA $AC\n  STA $AF\n  LDA $AD\n  STA $B0\n  INC $AA\nwait_buffer:\n",1)
    for name,values in (
        ("chapter_x",(181,181,146,56,119,144)),("chapter_y",(28,85,89,24,90,25)),
        ("chapter_heading",(16,16,16,12,32,16)),("chapter_z",(40,10,8,40,0,40)),
    ):
        source+="\n"+table(name,values)
    return source

if __name__=="__main__":
    setup(classic_controls,"Sluice 09 Live - Classic Showcase.nes")
