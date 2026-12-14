"""Compile the original Sluice 09 room and the 6502 cartridge."""
from pathlib import Path
from math import sin, cos, pi
import re
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from py65.assembler import Assembler
from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parent
WIDTH, HEIGHT, HEADINGS = 64, 40, 16
polygons = []

def surface(vertices, material):
    polygons.append((np.array(vertices, dtype=float), material))

def floor(outline, z, material):
    surface([(x,y,z) for x,y in outline], material)

def wall(a, b, low, high, material):
    surface([(*a,low), (*b,low), (*b,high), (*a,high)], material)

def rect(x0,y0,x1,y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]

# The sloped edge is a diagonal in plan. The five stair treads descend
# along the east wall. The central partition has an actual open aperture.
floor(rect(0,0,11,9),0,0)
floor(rect(0,0,11,9),3.7,1)
for a,b in zip(rect(0,0,11,9),rect(0,0,11,9)[1:]+[(0,0)]):
    wall(a,b,0,3.7,2)
deck = [(0,0),(11,0),(11,2.5),(8,2.5),(0,4.3)]
floor(deck,1.25,3)
wall((0,4.3),(8,2.5),0,1.25,4)
for step in range(5):
    y = 2.5 + step * .75
    z = 1.25 - step * .25
    floor(rect(8,y,11,y+.75),z,9)
    wall((8,y+.75),(11,y+.75),z-.25,z,4)
    wall((8,y),(8,y+.75),0,z,4)
wall((6,3.65),(6,7.85),0,.72,5)
wall((6,3.65),(6,7.85),2.22,3.7,5)
wall((6,3.65),(6,4.45),.72,2.22,5)
wall((6,6.85),(6,7.85),.72,2.22,5)
# A luminous sill, ceiling strips and wall panels mark the route.
wall((6.01,4.45),(6.01,6.85),.66,.73,6)
wall((6.01,4.45),(6.01,6.85),2.20,2.27,6)
for x in (2,5,8):
    floor(rect(x,1,x+.55,8),3.69,7)
wall((10.99,4),(10.99,7),.8,2.4,8)

def height(x,y):
    if y < 4.3-.225*x and x < 8 or y < 2.5 and x >= 8:
        return 1.25
    if x >= 8 and 2.5 <= y < 6.25:
        return 1.25 - int((y-2.5)/.75)*.25
    return 0

def partition(items, depth=0):
    if len(items) <= 8 or depth == 9:
        return items
    vertices = np.concatenate([v for v,_ in items])
    axes = np.argsort(-np.ptp(vertices, axis=0))
    for axis in axes:
        positions = sorted({float(p) for p in vertices[:,axis]})
        split = positions[len(positions)//2]
        near, far, spanning = [], [], []
        for poly, mat in items:
            if np.max(poly[:,axis]) < split-1e-8:
                near.append((poly,mat))
            elif np.min(poly[:,axis]) > split+1e-8:
                far.append((poly,mat))
            else:
                spanning.append((poly,mat))
        if near and far:
            return axis, split, spanning, partition(near,depth+1), partition(far,depth+1)
    return items

TREE = partition(polygons)

def ordered(tree, eye):
    if isinstance(tree,list):
        yield from tree
        return
    axis, split, spanning, low, high = tree
    first, last = (low,high) if eye[axis] < split else (high,low)
    yield from ordered(first,eye)
    yield from spanning
    yield from ordered(last,eye)

def shade(mat,p,t):
    x,y,z = p.T
    fade = (t > 7.3).astype(int)
    if mat == 0:
        return np.maximum(0, 1 + ((np.floor(x)+np.floor(y))%2==0) - fade)
    if mat == 1:
        return np.zeros(len(t),dtype=int)
    if mat == 2:
        seam = (np.mod(x+y,1.5)<.075) | (np.mod(z,.65)<.06)
        return np.maximum(0, 2-seam.astype(int)-fade)
    if mat == 3:
        return np.where((np.mod(y-.01,.5)<.085) | (np.mod(x,.9)<.05),3,1)
    if mat == 9:
        edge = np.mod(y-2.5,.75)
        return np.where((edge>.61) | (edge<.07),3,
                        np.where((np.floor((y-2.5)/.75)%2)==0,2,1))
    if mat == 4:
        return np.where((z>.99) | ((np.floor((x+y)*4)%5==0)&(z>.7)),3,2)
    if mat == 5:
        return np.where(np.mod(y,.7)<.085,1,2)
    if mat in (6,7):
        return np.full(len(t),3)
    return np.where((np.floor(y*5)%4==0) | (np.mod(z,.4)<.055),3,1)

SX,SY = np.meshgrid((np.arange(WIDTH)+.5-WIDTH/2)/45,
                    (HEIGHT/2-np.arange(HEIGHT)-.5)/43)
SX,SY = SX.ravel(),SY.ravel()-.075
ENEMY = np.array([[int(c) for c in row] for row in (
    '00033000','00333300','00311300','00033000','03333330','33033033',
    '30033003','00033000','00333300','00300300','03300330')])

def view(x,y,heading):
    angle = heading * 2*pi/HEADINGS
    fwd = np.array((cos(angle),sin(angle),0))
    right = np.array((-sin(angle),cos(angle),0))
    eye = np.array((x,y,height(x,y)+1.06))
    rays = fwd + SX[:,None]*right
    rays[:,2] = SY - (.21 if x>=8 and y<5 and sin(angle)>.55 else .035)
    depth = np.full(len(rays),1e4)
    pixels = np.zeros(len(rays),dtype=np.uint8)
    for poly,mat in ordered(TREE,eye):
        normal=np.cross(poly[1]-poly[0], poly[2]-poly[0])
        dot=rays@normal
        t=np.divide((poly[0]-eye)@normal,dot,out=np.full(len(rays),1e5),where=abs(dot)>1e-8)
        ids=np.flatnonzero((t>.035)&(t<depth-1e-6))
        if len(ids)==0:
            continue
        hits=eye+rays[ids]*t[ids,None]
        inside=np.ones(len(ids),dtype=bool)
        for a,b in zip(poly,np.roll(poly,-1,axis=0)):
            inside &= (np.cross(b-a,hits-a)@normal >= -1e-7)
        ids=ids[inside]
        pixels[ids]=shade(mat,hits[inside],t[ids])
        depth[ids]=t[ids]
    alive=pixels.copy()
    distance=(np.array((4.65,5.75,0))-eye)@fwd
    hit=False
    if distance>.23:
        points=eye+rays*distance
        side=(points-np.array((4.65,5.75,0)))@right
        ix=np.floor((side/.82+.5)*8).astype(int)
        iy=np.floor((1.54-points[:,2])*11/1.54).astype(int)
        ok=np.flatnonzero((distance<depth)&(ix>=0)&(ix<8)&(iy>=0)&(iy<11))
        ink=ENEMY[iy[ok],ix[ok]]
        inked=ok[ink>0]
        alive[inked]=ink[ink>0]
        hit=bool(np.any((abs(SX[inked])<.15)&(abs(SY[inked]+.16)<.37)))
    return tiles(pixels),tiles(alive),hit

def tiles(pixels):
    p=pixels.reshape(HEIGHT,WIDTH)
    return (p[::2,::2] | p[::2,1::2]<<2 | p[1::2,::2]<<4 | p[1::2,1::2]<<6).ravel().tobytes()

def pack(data):
    """Packets are 1-64 bytes: literal, repeated byte, or copy from row above."""
    out=bytearray()
    cursor=0
    while cursor<len(data):
        limit=min(64,len(data)-cursor)
        same=1
        while same<limit and data[cursor+same]==data[cursor]:
            same+=1
        above=0
        if cursor>=32:
            while above<limit and data[cursor+above]==data[cursor+above-32]:
                above+=1
        if above>=3 and above>=same:
            out.append(128+above-1)
            cursor+=above
        elif same>=3:
            out.extend((64+same-1,data[cursor]))
            cursor+=same
        else:
            start=cursor
            cursor+=1
            while cursor-start<64 and cursor<len(data):
                if cursor+3<=len(data) and (len(set(data[cursor:cursor+3]))==1 or
                    cursor>=32 and data[cursor:cursor+3]==data[cursor-32:cursor-29]):
                    break
                cursor+=1
            out.append(cursor-start-1)
            out.extend(data[start:cursor])
    out.append(255)
    return out

def tile_bytes(image):
    return bytes(sum(int(image[y,x]>>plane&1)<<(7-x) for x in range(8))
                 for plane in (0,1) for y in range(8))

def graphics():
    chr_data=bytearray()
    for number in range(256):
        pattern=np.array([[(number>>(2*((y//4)*2+x//4)))&3
                          for x in range(8)] for y in range(8)],dtype=np.uint8)
        chr_data.extend(tile_bytes(pattern))
    # The second pattern table supplies sprites for the native HUD.
    glyphs=' ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-+'
    font=ImageFont.load_default(size=8)
    for letter in glyphs:
        im=Image.new('L',(8,8))
        ImageDraw.Draw(im).text((1,-2),letter,font=font,fill=255)
        chr_data.extend(tile_bytes((np.asarray(im)>95).astype(np.uint8)*3))
    for sprite in (
        ['00033000','00033000','00000000','33000330','33000330','00000000','00033000','00033000'],
        ['00033000','00333300','00333300','00333300','00333300','03333330','33333333','33333333'],
        ['30000003','03033030','00333300','33333333','33333333','00333300','03033030','30000003']):
        chr_data.extend(tile_bytes(np.array([[int(c) for c in row] for row in sprite],dtype=np.uint8)))
    return chr_data.ljust(8192,b'\0'),glyphs

def assemble(source, constants, origin=0xC000):
    """Resolve named labels, then assemble with py65's 6502 opcode table."""
    assembler=Assembler(MPU())
    labels=dict(constants)
    lines=[]
    pc=origin
    def resolve(line,placeholder=False):
        def replace(match):
            mode,name=match.groups()
            value=labels.get(name)
            if value is None:
                if not placeholder:
                    raise ValueError(name)
                value=0xFFFF
            if mode=='>':
                return f'${value>>8:02X}'
            if mode=='<':
                return f'${value&255:02X}'
            return f'${value:02X}' if value<256 else f'${value:04X}'
        return re.sub(r'([<>]?)@([A-Za-z_]\w*)', replace, line)
    for line in source.splitlines():
        line=line.split(';')[0].strip()
        if not line:
            continue
        if line.endswith(':'):
            labels[line[:-1]]=pc
            continue
        lines.append((pc,line))
        if line.startswith('.byte '):
            pc+=len(line[6:].split(','))
        else:
            pc+=len(assembler.assemble(resolve(line,True),pc))
    output=bytearray()
    for pc,line in lines:
        resolved=resolve(line)
        if line.startswith('.byte '):
            output.extend(int(part.strip().replace('$','0x'),0) for part in resolved[6:].split(','))
        else:
            try:
                opcode=assembler.assemble(resolved,pc)
                if re.match(r'^B(CC|CS|EQ|MI|NE|PL|VC|VS) ',resolved):
                    target=int(resolved.split('$')[1],16)
                    assert -128<=target-pc-2<=127, (line,hex(pc),hex(target))
                assert len(output)==pc-origin
                output.extend(opcode)
            except Exception as e:
                raise RuntimeError((hex(pc),line,resolved)) from e
    return output,labels

def build():
    positions=[(x+.5,y+.5) for y in range(9) for x in range(11)]
    banks=[bytearray()]
    index=[]
    lookup={}
    glyph_data,glyphs=graphics()
    for x,y in positions:
        for heading in range(HEADINGS):
            base,alive,hit=view(x,y,heading)
            changes=[(i,t) for i,t in enumerate(alive) if t!=base[i]]
            blob=bytes(pack(base)+bytes((int(hit),))+
                       b''.join(bytes((i>>8,i&255,t)) for i,t in changes)+b'\xff')
            if blob not in lookup:
                if len(banks[-1])+len(blob)>16384:
                    banks.append(bytearray())
                address=0x8000+len(banks[-1])
                lookup[blob]=(len(banks)-1,address&255,address>>8)
                banks[-1].extend(blob)
            index.append(lookup[blob])
    print('view bytes',sum(map(len,banks)),'banks',len(banks),'unique',len(lookup),flush=True)
    # MMC3 offers up to 512 KiB PRG and maps the view as two adjacent 8 KiB banks.
    assert len(banks)<=31
    moves=[[],[]]
    for i,(x,y) in enumerate(positions):
        for heading in range(16):
            a=heading*2*pi/16
            for table,sign in zip(moves,(1,-1)):
                dx=sign*(round(cos(a)) if abs(cos(a))>=.5 else 0)
                dy=sign*(round(sin(a)) if abs(sin(a))>=.5 else 0)
                nx,ny=x+dx,y+dy
                blocked=not(.5<=nx<=10.5 and .5<=ny<=8.5)
                if dx and min(x,nx)<6<max(x,nx) and 3.65<y+dy/2<7.85:
                    blocked=True
                if height(x,y)!=height(nx,ny) and min(x,nx)<8 and (dx or dy):
                    blocked=True
                table.append(i if blocked else int(ny)*11+int(nx))
    def data_line(name,data):
        chunks=[data[i:i+32] for i in range(0,len(data),32)]
        return name+':\n'+'\n'.join('.byte '+','.join(map(str,chunk)) for chunk in chunks)+'\n'
    source=(ROOT/'engine.asm').read_text()
    for label,column in zip(('banks','lo','hi'),zip(*index)):
        source+='\n'+data_line(label,list(column))
    for label,table in zip(('forward','reverse'),moves):
        source+='\n'+data_line(label,table)
    for label,word in [('title','SLUICE09'),('live','- DRONE'),('dead','- CLEAR')]:
        source+='\n'+data_line(label,[glyphs.index(ch) for ch in word])
    code,labels=assemble(source,{'startpos': 1*11+3, 'cross':len(glyphs), 'gun':len(glyphs)+1,'flash':len(glyphs)+2})
    assert len(code)<0x3ffa
    vectors=b''.join(labels[k].to_bytes(2,'little') for k in ('nmi','reset','irq'))
    prg_banks=next(n for n in (8,16,32) if n>len(banks))
    prg=b''.join(bank.ljust(16384,b'\xff') for bank in banks)
    prg=prg.ljust(16384*(prg_banks-1),b'\xff')+code.ljust(0x3ffa,b'\xff')+vectors
    # MMC3, CHR ROM, vertical mirroring. No expansion CPU or software overlay.
    header=b'NES\x1a'+bytes((prg_banks,1,0x41,0))+bytes(8)
    (ROOT/'Sluice 09.nes').write_bytes(header+prg+glyph_data)
if __name__=='__main__':
    build()
