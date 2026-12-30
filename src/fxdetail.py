"""Alternate sample heights and software texture mapper for the FX core."""
def projection(rows=64):
    return bytes(max(0,min(126 if rows==64 else 189,rows*5//8-round((z if z<128 else z-256)*46*rows/(64*32*.48*(d+1)))))
                 for d in range(32) for z in range(256))

def adapt(s,rows,texture):
    def change(a,b):
        nonlocal s
        assert a in s,a
        s=s.replace(a,b,1)
    if rows in (64,96):
        for reg in ('51','2B'):
            change('LDA #$20\n  STA $'+reg,'LDA #$40\n  STA $'+reg)
        change('fx_entry:\n','fx_entry:\n  ASL $3B\n')
        for name in ('trim_top','drone_draw'):
            change('CPY #$20\n  BCS @'+name,'CPY #$40\n  BCS @'+name)
        change('CMP #$20\n  BCC @projection_done\n  LDA #$20','CMP #$40\n  BCC @projection_done\n  LDA #$40')
        change('CMP #$0D\n  BCS @drone_skip','CMP #$1A\n  BCS @drone_skip')
        change('CMP #$0D\n  BCC @drone_skip','CMP #$1A\n  BCC @drone_skip')
        change('wall_loop:\n  TYA','wall_loop:\n  TYA\n  LSR A')
        change('gate_face:\n  TYA','gate_face:\n  TYA\n  LSR A')
    if texture:
        s=textured(s,rows)
    return s

def textured(s,rows):
    from pathlib import Path
    # Retain the game's wall-normal test, and run the span routine before
    # the usual trim, drone, mirror and bridge occlusion passes.
    # At the draw limit, the textured path still needs to fill the
    # remaining opening. Keep its normal face selection there.
    s=s.replace("  LDA #$02\n  LDX $29\n  CPX $BE\n  BCS @shade_wall_distance\n", "", 1)
    a=s.index('  TAY\n',s.index('paint_gate:'))
    b=s.index('gate_column_done:',a)
    s=s[:a]+'  JSR @uv_gate\n'+s[b:]
    a=s.index('  LDA #$02\n  CPX #$FF',s.index('wall:\n',s.index('paint_gate:')))
    b=s.index('finish:',a)
    s=s[:a]+'''  CPX #$FF
  BEQ @wall_y
  JSR @uv_x
  JMP @finish
wall_y:
  JSR @uv_y
  JMP @finish
'''+s[b:]
    return s+'\n'+Path(__file__).with_name('uv.asm').read_text().replace('@horizon',f'${20*rows//32:02X}')

def install_tables(prg,rows):
    from math import sin,cos,pi
    rom=bytearray(prg)
    # Three blocks of slow data ROM. Existing host projection, FX metadata
    # and executable code stay in place.
    def put(address,values):
        offset=address-0x1000+8192 if address<0x5000 else address-0x6000+24576 if address<0x8000 else address-0xa000+32776
        data=bytes(x&255 for x in values)
        rom[offset:offset+len(data)]=data
    def signed(n):
        return n if n<128 else n-256
    for distance in range(16):
        put(0x1000+256*distance,(min(31,round(128*(distance+.5)/max(.5,abs(signed(i)+.5)))) for i in range(256)))
    for frac in range(32):
        put(0x6000+256*frac,(round((signed(i)+.5)*frac/128) for i in range(256)))
    def ink(face,x,y):
        if face==2: # steel ribs, bolted flanges and diagonal caution band
            if y in (0,8): return 17
            if y in (1,9): return 19
            if y in (6,14) and x in (2,13): return 19
            if 10<=y<=12: return 19 if (x+y)&4 else 17
            return 17 if x in (0,7,8,15) else 18
        # offset masonry courses with a bevel on the lit face
        u=(x+4*(y//4))%8
        if y%4==0 or u==0: return 1
        if y%4==1 and face: return 3
        return 2 if face or u!=1 else 1
    for face in range(3):
        for u in range(16):
            put(0x2000+4096*face+u*256,(ink(face,u,z>>4) for z in range(256)))
    for angle in range(13):
        t=angle*pi/24
        put(0xa000+256*angle,(round((i-164)*cos(t)) for i in range(256)))
        put(0xad00+256*angle,(round((i-111)*sin(t)) for i in range(256)))
    put(0xba00,(round(d*.48*32/23*32/rows) for d in range(128)))
    # Distance into a solid, measured from the incident side of its plane.
    for axis,planes in enumerate(((0,42,52,76,86,91,101,103,139,154,164,195,200,224),
                                  (0,58,71,82,110,116,126,144))):
        for neg in (0,1):
            def dist(i):
                return min(15,min(((p-1-i if neg else i-p)&255) for p in planes))
            put(0xbc00+512*axis+256*neg,(dist(i) for i in range(256)))
    return bytes(rom)

def skip_hidden(source, visibility=False):
    from pathlib import Path
    program = Path(__file__).with_name("fx_skip.asm").read_text()
    split = program.index("cache_deck:")
    standalone, combined = program[:split], program[split:]
    source = source.replace("  INC $AC\n  BNE @classic_ray_point", "count_sample:\n  INC $AC\n  BNE @classic_ray_point", 1)
    if visibility:
        # Choose the first step once per frame. After leaving the covered
        # region, continue_ray goes straight to the ordinary tracer.
        source = source.replace("  JSR @cache_ceiling\nfx_column:", "  JSR @cache_ceiling\n  JSR @cache_deck\nfx_column:", 1)
        source = source.replace("ray_step:\n", """  .byte $4C
deck_low:
  .byte $00
deck_high:
  .byte $00
ray_step:
""", 1)
        def block(start, end):
            i = standalone.index(start + ":")
            return standalone[i:standalone.index(end + ":", i)]
        combined = combined.replace("; [ray step]", block("deck_step", "deck_inside"))
        combined = combined.replace("; [ceiling]", block("deck_visible", "deck_ceiling_done"))
        combined = combined.replace("; [advance]", standalone[standalone.index("deck_advance:"):])
        return source + "\n" + combined
    # The first visible slab goes through the usual clipping and trim path.
    # Only subsequent points can use the covered-floor loop.
    # The FX CPU executes from private writable SRAM. Select the branch
    # target once per view so other rooms pay no per-sample dispatch cost.
    source = source.replace("fx_entry:\n", """fx_entry:
  LDA #<@ray_step
  LDX #>@ray_step
  LDY $03
  CPY #$48
  BNE @set_deck_target
  LDA #<@deck_run
  LDX #>@deck_run
set_deck_target:
  STA @deck_low
  STX @deck_high
""", 1)
    source = source.replace("continue_ray:\n  JMP @ray_step", """continue_ray:
  .byte $4C
deck_low:
  .byte $00
deck_high:
  .byte $00""", 1)
    return source + "\n" + standalone

def visible_spans(source):
    from pathlib import Path
    # Slab coverage only grows. Preserve the logical floor edge even if
    # the entire newly exposed strip is already behind the slab.
    i=source.index('floor_visible:\n')+len('floor_visible:\n')
    source=source[:i]+"""  CMP $51
  BCC @shade_floor
  LDX $52
  CPX $2B
  BCC @shade_floor
  STA $2B
  JMP @span_done
shade_floor:
"""+source[i:]
    # Terminal faces may change the opening without affecting later hits.
    for label, target in (('paint_gate:\n  INC $5E', 'gate_bounds'), ('wall:', 'wall_bounds')):
        i=source.index(label+'\n  LDA $2A\n  CMP $2B',source.index('paint_gate:'))+len(label)+1
        source=source[:i]+f"""  LDA $52
  BEQ @{target}
  JSR @clip_terminal
{target}:
"""+source[i:]
    i=source.index('  LDA $03',source.index('trace_done:'))
    j=source.index('column_done:',i)
    source=source[:i]+"  JSR @paint_slab\n"+source[j:]
    i=source.index('bridge_stripe_pixels:')
    j=source.index('foley:',i)
    return source[:i]+Path(__file__).with_name('fx_visibility.asm').read_text()+'\n'+source[j:]

def drawing_circuit(source):
    """Issue blocking draw commands from the combined 64-row FX program."""
    def replace(start, stop, code):
        nonlocal source
        i=source.index(start)
        j=source.index(stop,i+len(start))
        source=source[:i]+code+'\n'+source[j:]

    # $5610 and $5611 latch the start and exclusive end. $5612 writes
    # the ink and starts the fill. Keep the ending Y where callers use it.
    for label, end in (("ceil_loop","2A"), ("deck_ceiling","2A"),
                       ("deck_prefix","C5"), ("stripe_run","C6"),
                       ("deck_run_ink","52"), ("soffit_run","54")):
        loop=f"""{label}:
  STA $0700,Y
  INY
  CPY ${end}
  BNE @{label}"""
        assert loop in source, label
        source=source.replace(loop, f"""{label}:
  STY $5610
  LDY ${end}
  STY $5611
  STA $5612""",1)
    replace("floor_loop:", "span_done:", """  STY $5611
  LDY $30
  STY $5610
  STA $5612
  STY $2B""")
    replace("haze_pixels:", "haze_done:", """  STY $5610
  LDY $2B
  STY $5611
  STA $5612""")
    # The tracer selects the surface. The texture command reads the
    # existing hit, velocity, depth, opening and eye fields via SRAM DMA.
    replace("uv_gate:", "cache_deck:", """uv_gate:
  LDA #$02
  STA $5613
  RTS
uv_x:
  LDA #$00
  STA $5613
  RTS
uv_y:
  LDA #$01
  STA $5613
  RTS
""")
    return source

def ray_stepper(source):
    """Replace the two identical 8.8 additions and keep BSP decisions on the CPU."""
    def replace(start, stop, code):
        nonlocal source
        i=source.index(start)
        j=source.index(stop,i+len(start))
        source=source[:i]+code+'\n'+source[j:]

    replace("fx_column:", "  JSR @trace", "fx_column:\n  STA $5614")
    replace("trace:\n  LDA $00\n  STA $20", "  STA $28", "trace:\n  LDA #$00")
    replace("ray_step:\n  LDA $22", "classic_ray_point:", "ray_step:\n  LDA $5616")
    # The deck path only counts a sample on exit. Keep this increment
    # on the cold path so ordinary steps fall straight through to BSP.
    replace("deck_step:\n  LDA $22", "  CMP #$40", "deck_step:\n  LDA $5617")
    replace("deck_leave:", "deck_inside:", """deck_leave:
  INC $AC
  BNE @deck_dispatch
  INC $AD
deck_dispatch:
  JMP @classic_ray_point""")
    replace("  SBC $67\n  STA $26", "  JMP @next_point", """  SBC $67
  STA $26
  STA $5615""")
    return source


def depth96(source):
    """Scale the private FX viewport after the shared 64-row transforms."""
    source=source.replace("fx_entry:\n  ASL $3B", """fx_entry:
  LDA $3B
  ASL A
  CLC
  ADC $3B
  STA $3B""",1)
    for label in ('trim_top','drone_draw'):
        source=source.replace('CPY #$40\n  BCS @'+label,'CPY #$60\n  BCS @'+label,1)
    source=source.replace('CMP #$40\n  BCC @projection_done\n  LDA #$40',
                          'CMP #$60\n  BCC @projection_done\n  LDA #$60',1)
    for label in ('drone_skip',):
        source=source.replace('CMP #$1A\n  BCS @'+label,'CMP #$27\n  BCS @'+label,1)
        source=source.replace('CMP #$1A\n  BCC @'+label,'CMP #$27\n  BCC @'+label,1)
    for reg in ('51','2B','52'):
        source=source.replace('LDA #$40\n  STA $'+reg,'LDA #$60\n  STA $'+reg,1)
    source=source.replace('CPY #$40\n  BEQ @deck_bottom_full','CPY #$60\n  BEQ @deck_bottom_full',1)
    # Move all three cached projection strips above the 96-row buffer.
    # The original ceiling cache starts at $0740 and overlaps it.
    source=source.replace('$06C0,X','$07C0,X').replace('$06E0,X','$07E0,X')
    source=source.replace('STA $0700,X\n  INX\n  CPX $BE','STA $0800,X\n  INX\n  CPX $BE',1)
    source=source.replace('LDY $0700,X\n  CPY #$60','LDY $0800,X\n  CPY #$60',1)
    return source


def turbo_program(source):
    """Distribute columns by index modulo four."""
    loop="  INC $05\n  INC $05\n  LDA $05\n  CMP $5605"
    assert loop in source
    source=source.replace(loop,"  LDA $05\n  CLC\n  ADC #$04\n  STA $05\n  CMP $5605",1)
    return source
