"""Specialize the native fixed-step tracer for ordinary terrain and the deck."""


def optimize(source):
    def replace(start, end, new):
        nonlocal source
        a=source.index(start)
        b=source.index(end,a+len(start))
        source=source[:a]+new+"\n"+source[b:]

    # The projected heights depend only on eye height and pitch.
    # Build every depth once so changing the bridge range is safe.
    source=source.replace("restart:\n","restart:\n  LDA #$FF\n  STA $07A0\n",1)
    source=source.replace("  JSR @cache_ceiling\n","  JSR @cached_projection\n",1)
    replace("slab_project:", "  CMP $2A", """slab_project:
  LDX $29
  LDA $06E0,X""")
    source=source.replace("  LDA #$40\n  JSR @project\n  CMP $2B","  LDA $0700,X\n  CMP $2B",1)
    source=source.replace("  JSR @bridge_stripe_interval\n","""  LDA $03
  CMP #$40
  BCC @no_deck_stripe
  JSR @bridge_stripe_interval
no_deck_stripe:
""",1)
    replace("classic_ray_point:", "  CMP #$FD", """classic_ray_point:
  LDA $21
  CMP #$52
  BCS @general_point
  LDX $20
  CPX #$80
  BCC @general_point
  CPX #$E0
  BCS @general_point
  CMP #$40
  BCC @terrain_regular
  LDA $52
  CMP #$20
  BNE @terrain_restore
  LDA $03
  CMP #$48
  BNE @terrain_restore
  JMP @covered_deck
terrain_restore:
  LDA $21
terrain_regular:
  JMP @terrain_point
general_point:
  JSR @bsp""")
    # Keep four independent aiming rays. The dense scene fallback
    # shares the outermost columns in groups of three instead of two.
    replace("adaptive_quality:", "draw_adaptive_glyph:", """adaptive_quality:
  LDA #$00
  STA $B4
  LDA $BD
  BEQ @quality_done
  LDA $B7
  CMP #$04
  BCC @quality_fast
  LDA $B5
  BNE @quality_heavy
  LDA #$01
  STA $B5
  RTS
quality_heavy:
  LDA $B7
  CMP #$05
  BCC @quality_done
  LDA #$02
  STA $B5
  RTS
quality_fast:
  LDA $B7
  CMP #$02
  BCS @quality_done
  LDA #$00
  STA $B5
quality_done:
  RTS""")
    source=source.replace("  BCC @clip_floor\n  CMP $2A","  BCC @clip_floor\nterrain_projected:\n  CMP $2A",1)
    # Tile pairs share the same end points. Pack their common material
    # only once and write both destinations from the same accumulator.
    for page in (2,4):
        label=f"pack_narrow_{page}:"
        begin=source.index(label)
        end=source.index("  RTS",begin)
        body=source[begin+len(label):end]
        twin=body
        for row in range(16):
            for base in (0x200*page//2,0x6000+(page-2)*256):
                target=base+row*32
                store=f"  STA ${target:04X},Y"
                twin=twin.replace(store,store+f"\n  STA ${target+1:04X},Y")
        source+=f"\npack_pair_{page}:"+twin+"  RTS\n"
        # Reuse the completed tile and material bytes for the third
        # column. The 16-pixel MMC3 attribute boundary needs its own
        # palette update if the third column begins an even tile.
        source+=f"\ncopy_third_{page}:\n"
        if "material_upload:" not in source:
            source+="  STY $DD\n  JSR @choose_attributes\n"
        for row in range(16):
            bases=[page*256]
            if "material_upload:" in source:
                bases.append(0x6000+(page-2)*256)
            for base in bases:
                target=base+row*32
                source+=f"  LDA ${target-1:04X},Y\n  STA ${target:04X},Y\n"
        source+="  RTS\n"
    replace("  JSR @pack_column\n  INC $05","  LDA $05\n  CMP $BF", """  LDA $B5
  BEQ @pack_single
  LDA $05
  CMP #$0E
  BCC @copy_column
  CMP #$12
  BCC @pack_single
copy_column:
  LDY $05
  LDA $04
  CMP #$02
  BEQ @pair_low
  JSR @pack_pair_4
  JMP @pair_done
pair_low:
  JSR @pack_pair_2
pair_done:
  LDA $B5
  CMP #$02
  BNE @pair_advance
  LDA $05
  BEQ @third_column
  CMP #$03
  BEQ @third_column
  CMP #$1A
  BEQ @third_column
  CMP #$1D
  BNE @pair_advance
third_column:
  INC $05
  INC $05
  LDY $05
  LDA $04
  CMP #$02
  BEQ @third_low
  JSR @copy_third_4
  JMP @advance_column
third_low:
  JSR @copy_third_2
  JMP @advance_column
pair_advance:
  INC $05
  JMP @advance_column
pack_single:
  JSR @pack_column
advance_column:
  INC $05""")
    source=source.replace("  BNE @draw_column", "  BEQ @columns_done\n  JMP @draw_column\ncolumns_done:",1)
    return source+"""
cached_projection:
  LDA $50
  CMP $07A0
  BNE @refresh_projection
  LDA $3B
  CMP $07A1
  BEQ @projection_cached
refresh_projection:
  LDA $50
  STA $07A0
  LDA $3B
  STA $07A1
  JSR @cache_ceiling
  LDX #$80
slab_depth:
  STX $29
  LDA #@bridge_roof
  JSR @project
  STA $06E0,X
  LDA #$40
  JSR @project
  STA $0700,X
  INX
  CPX #$9C
  BCC @slab_depth
projection_cached:
  RTS

covered_deck:
  ; A fully covered lower opening cannot expose the terrain until
  ; the ray leaves the slab. Its floor is below the beam and the
  ; cached ceiling can only recede as depth increases.
  LDX $29
  LDA $06E0,X
  CMP $51
  BCS @covered_advance
  STA $51
  LDY $21
  CPY #$46
  BCC @covered_advance
  CPY #$4D
  BCS @covered_advance
  STA $C5
  LDA #$20
  STA $C6
covered_advance:
  JMP @next_point

terrain_point:
  ; These eastern leaves cannot contain drones, gates or mirrors.
  CPX #$A0
  BCS @terrain_water
  CPX #$88
  BCS @terrain_stair
  CMP #$28
  BCC @terrain_stair
  CMP #$40
  BCS @terrain_stair
  JMP @general_point
terrain_stair:
  TAY
  LDA @stair_height,Y
  LDX #$0F
  BNE @terrain_height
terrain_water:
  TAY
  LDA @spillway_height,Y
  LDX #$2F
terrain_height:
  STA $2C
  STX $2E
  CMP $4A
  BCC @terrain_beam
  BEQ @terrain_beam
  INC $4B
terrain_beam:
  CPY #$40
  BCC @terrain_ceiling
  JSR @clip_bridge
terrain_ceiling:
  LDX $29
  LDA $06C0,X
  CMP $2A
  BCC @terrain_floor
  BEQ @terrain_floor
  JMP @ceiling_clip
terrain_floor:
  LDA $2C
  SEC
  SBC $50
  TAY
  LDA ($28),Y
  SEC
  SBC $3B
  BCC @terrain_clip
  CMP $2B
  BCS @terrain_hidden
  JMP @terrain_projected
terrain_hidden:
  JMP @next_point
terrain_clip:
  JMP @clip_floor
"""
