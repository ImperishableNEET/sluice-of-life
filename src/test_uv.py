"""Exercise UV assembly on rays that see the same feature at different depths."""
from pathlib import Path
from py65.devices.mpu6502 import MPU
from build import assemble
from fxdetail import install_tables

def check(rows):
    chip=MPU()
    mem=chip.memory
    rom=install_tables(bytes(65536),rows)
    mem[0x1000:0x5000]=rom[8192:24576]
    mem[0x6000:0x8000]=rom[24576:32768]
    mem[0xa000:0xc000]=rom[32776:40968]
    code,labels=assemble(Path(__file__).with_name('uv.asm').read_text().replace('@horizon',f'${20*rows//32:02X}'),{})
    mem[0xc000:0xc000+len(code)]=code
    for name,plane,offset,bank in [('uv_y',144,0,0x30),('uv_gate',106,164,0x40)]:
        for depth,dx,overshoot in [(3,0,0),(6,4,4),(10,-4,2),(16,0,0),(17,0,0)]:
            # Trace back to x=offset+11, at precisely the same world Z.
            mem[0x20]=offset+11+dx*overshoot//8
            mem[0x21]=plane+overshoot
            mem[0x24:0x28]=[dx&255,0,8,0]
            mem[0x29]=127+depth
            mem[0x2a],mem[0x2b]=0,rows
            mem[0x50],mem[0x3b]=38,rows//4
            chip.pc=labels[name]
            chip.sp=255
            for _ in range(4000):
                if mem[chip.pc]==0x60 and chip.sp==255: break
                chip.step()
            else: raise AssertionError('span timeout')
            assert mem[0xe9]==bank+5,(name,depth,mem[0xe9])
            horizon=20*rows//32-rows//4
            expected=mem[(bank+5)*256+38*4]
            if name=='uv_y' and depth>16:
                expected-=1
            assert mem[0x700+horizon]==expected
            assert mem[0xec]>0
            print(name,rows,depth,mem[0xe9],mem[0xec])
for rows in (32,64): check(rows)
