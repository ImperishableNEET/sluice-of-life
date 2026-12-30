// Experimental cartridge. A second 6502-compatible processor, separate
// program SRAM, vector ROM, column DMA and banked background tile RAM.
function installFX(nes,rom,width,ratio=6,lockedWidth=0) {
  const rows=rom[32788]===64?64:32, texture=rom[32789]===1;
  const circuit=texture && rows===64 && rom[32790]===67 && [68,83,82,80].includes(rom[32791]);
  const paired=circuit && rom[32791]===80;
  const stepping=paired || (circuit && rom[32791]===82);
  const streaming=circuit && (rom[32791]===83 || stepping);
  const group=rows/16;
  const adaptive=width==="adaptive";
  if(lockedWidth && (!adaptive || ![64,96,128].includes(lockedWidth))) throw Error("Invalid adaptive width lock");
  if(adaptive) width=lockedWidth || 96;
  if (![32,48,64,96,128,192,256].includes(width)) throw Error("Unsupported width");
  const host=nes.cpu, mapper=nes.mmap;
  if(paired && ![64,96,128].includes(width)) throw Error("Unsupported paired width");
  const mailbox=new Uint8Array(256);
  const image=new Uint8Array(65536);
  if(texture){
    image.set(rom.subarray(8208,8208+0x4000),0x1000);
    image.set(rom.subarray(24592,24592+8192),0x6000);
    image.set(rom.subarray(32792,32792+8192),0xa000);
  }
  image.set(rom.subarray(16,8208),0x8000);
  image.set(rom.subarray(49168,65552),0xc000);
  const entry=rom[32784]+256*rom[32785], end=rom[32786]+256*rom[32787];
  function directionROM(width) {
    const vectors=new Uint8Array(64*width*4);
    for(let h=0;h<64;h++){
      const a=h*Math.PI/32,c=Math.cos(a),s=Math.sin(a);
      for(let x=0;x<width;x++){
        const u=.8*((2*x+1)/width-1);
        const dx=Math.round((c-s*u)*1966.08),dy=Math.round((s+c*u)*1966.08);
        vectors.set([dx,dx>>8,dy,dy>>8],4*(h*width+x));
      }
    }
    return vectors;
  }
  const tables=new Map((adaptive?[64,96,128]:[width]).map(n=>[n,directionROM(n)]));
  let vectors, next=width, streak=0, lastFlip=-Infinity;
  function selectWidth(){
    width=next;
    vectors=tables.get(width);
    mapper.fxWidth=width;
  }
  const samples=new Uint8Array(rows*(adaptive?128:width));
  // Timings are in host clocks. Reserve time for the mailbox, NMI and game.
  // Predict the next tier from ray cost, excluding fixed tile conversion.
  function govern(cost){
    const higher=width+32;
    const base=(streaming?16:512)*tileCycles/ratio;
    const predicted=base+(cost-base)*higher/width;
    if(cost>53000 && width>64){
      next=width-32;
      streak=0;
    } else if(width<128 && predicted<49500){
      if(++streak>=4){ next=higher; streak=0; }
    } else streak=0;
  }
  const tileCycles=8*group+16+1;
  const groupReady=new Uint32Array(32);
  // Each processor has private program and working RAM, independent ROM
  // ports and a separate column output. The tile converter is shared.
  function createLane(parity){
    const cpu=Object.create(host), ram=image.slice();
    // Blocking 8.8 ray unit. Port access is charged separately by the CPU.
    // The registers retain both coordinates and deltas until the next
    // column or an explicit reload after a software mirror transformation.
    let rx,ry,vx,vy;
    function beginRay(){
      const i=4*(ram[2]*width+ram[5]);
      rx=ram[0]<<8;
      ry=ram[1]<<8;
      vx=vectors[i]|vectors[i+1]<<8;
      vy=vectors[i+2]|vectors[i+3]<<8;
      ram[0x25]=vx; ram[0x24]=vx>>8;
      ram[0x27]=vy; ram[0x26]=vy>>8;
      cpu.cycles+=2+4+8+4; // arm/address, four SRAM reads, four ROM reads, four stores
    }
    function reloadRay(){
      rx=ram[0x20]<<8|ram[0x22];
      ry=ram[0x21]<<8|ram[0x23];
      vx=ram[0x24]<<8|ram[0x25];
      vy=ram[0x26]<<8|ram[0x27];
      cpu.cycles+=2+8; // arm/address and eight SRAM reads
    }
    function advanceRay(count){
      rx=(rx+vx)&65535;
      ry=(ry+vy)&65535;
      ram[0x20]=rx>>8; ram[0x22]=rx;
      ram[0x21]=ry>>8; ram[0x23]=ry;
      cpu.cycles+=1+2+4; // arm, two 16-bit adds, four SRAM stores
      if(count){
        const points=(ram[0xac]|ram[0xad]<<8)+1;
        ram[0xac]=points; ram[0xad]=points>>8;
        cpu.cycles+=2+1+2; // read, increment, write the BSP sample counter
      }
      return ry>>8;
    }
    cpu.mem=ram;
    cpu.resetPending=cpu.prevNeedNmi=cpu.prevRunIrq=false;
    cpu.read=function(a){
      this.cycles++;
      if(stepping && (a===0x5616 || a===0x5617)) return advanceRay(a===0x5616);
      if(a>=0x5600 && a<0x5604){
        this.cycles++; // slower vector ROM
        return vectors[4*(ram[2]*width+ram[5])+a-0x5600];
      }
      if(texture && ((a>=0x1000&&a<0x8000)||(a>=0xa000&&a<0xc000))) this.cycles++;
      return ram[a];
    };
    // Diagnostics count writes to the working column, before tile conversion.
    // This observer runs outside the emulated cycle budget.
    let columnWrites = 0;
    // Optional blocking column unit. FX clocks are charged on top of the
    // CPU's own port accesses. No CPU or tile DMA overlap is assumed.
    function solid(ink){
      const first=ram[0x5610], last=ram[0x5611];
      if(first>rows || last>rows) throw Error("FX fill bounds");
      const count=Math.max(0,last-first);
      cpu.cycles+=2+count; // latch, arm, then one SRAM write per sample
      ram.fill(ink,0x700+first,0x700+last);
      columnWrites+=count;
    }
    function mapped(face){
      // SRAM descriptor $20..27, $29..2B, $3B, $50, $56. Two clocks
      // per data ROM read, including the wait state used by cpu.read.
      cpu.cycles+=2+14;
      function lookup(addr){ cpu.cycles+=2; return ram[addr]; }
      const x=ram[0x20], y=ram[0x21], depth=ram[0x29];
      const dx=(ram[0x24]<<2 | ram[0x25]>>6)&255;
      const dy=(ram[0x26]<<2 | ram[0x27]>>6)&255;
      const first=ram[0x2a], last=ram[0x2b], angle=ram[0x56];
      if(first>last || last>rows || face>2) throw Error("FX texture bounds");
      let u, fraction=0;
      cpu.cycles+=4; // select velocity, normal and material, form addresses
      if(face===2 && angle!==0 && angle!==12){
        // Project onto the rotating hinge with the same two ROM pages as uv.asm.
        u=lookup(0xa000+(angle<<8)+x)+lookup(0xad00+(angle<<8)+y);
        cpu.cycles++;
      } else {
        const alongX=face===0 || (face===2 && angle===12);
        const normal=alongX?dx:dy, tangent=alongX?dy:dx;
        const negative=ram[alongX?0x24:0x26]&128;
        let distance;
        if(face!==2){
          distance=lookup((alongX?0xbc00:0xbe00)+(negative?256:0)+(alongX?x:y));
        } else if(alongX){
          distance=negative?169-x:x-159;
        } else {
          const offset=(y-106)&255;
          distance=negative?116-y:(offset&128?0:offset);
        }
        fraction=lookup(0x1000+((distance&15)<<8)+normal);
        u=(alongX?y:x)-lookup(0x6000+(fraction<<8)+tangent);
        if(face===2) u-=angle===0?164:111;
        cpu.cycles+=4; // plane offset, correction and origin subtraction
      }
      const page=0x2000+(face<<12)+(((u>>1)&15)<<8);
      const step=lookup(0xba00+((4*depth+4-(fraction>>3))&255));
      let phase=(4*ram[0x50]+(40-ram[0x3b]-first)*step)&255;
      cpu.cycles+=4+8; // depth/row offsets, 8-bit serial multiply-accumulate
      const shade=face!==2 && depth>=0x90?1:0;
      for(let row=first; row<last; row++){
        ram[0x700+row]=lookup(page+phase)-shade;
        phase=(phase-step)&255;
        cpu.cycles++; // SRAM write with shade subtract and phase decrement
      }
      columnWrites+=last-first;
    }
    // The streaming circuit feeds the tile converter through separate
    // sample RAM. Each completed tile column queues 16 tiles. The converter
    // can run while the FX CPU draws later rays into its own working RAM.

    cpu.write=function(a,v){
      if (a >= 0x700 && a < 0x700 + rows) columnWrites++;
      this.cycles++;
      if(a===0x5604){
        samples.set(ram.subarray(0x700,0x700+rows),rows*ram[5]);
        this.cycles+=rows;
        if(streaming){
          // A group can start only when its last column from BOTH lanes
          // has arrived. Each supported width is a multiple of 32.
          const groupIndex=Math.floor(ram[5]*32/width);
          groupReady[groupIndex]=Math.max(groupReady[groupIndex],this.cycles);
        }
      } else if(circuit && a===0x5612) solid(v);
      else if(circuit && a===0x5613) mapped(v);
      else if(stepping && a===0x5614) beginRay();
      else if(stepping && a===0x5615) reloadRay();
      else ram[a]=v;
    };
    return function render(){
      ram.set(mailbox);
      ram[5]=parity;
      ram[0x5605]=width&255;
      ram[0x5606]=Math.round(width*7/16);
      ram[0x5607]=Math.round(width*9/16);
      columnWrites=0;
      cpu.REG_PC=entry;
      cpu.REG_SP=255;
      cpu.cycles=paired?4:0; // latch the shared mailbox and assign parity
      while(cpu.REG_PC!==end){
        cpu.emulate();
        if(cpu.cycles>5000000) throw Error("FX timeout "+cpu.REG_PC.toString(16));
      }
      return {ram,cycles:cpu.cycles,columnWrites};
    };
  }
  const lanes=paired?[createLane(0),createLane(1)]:[createLane(0)];
  const counters=[0x4e,0x5e,0x70,0x71];
  function collect(results){
    const first=results[0].ram;
    for(const addr of [0x37,0x6e,0xac,0xad,...counters]) mailbox[addr]=first[addr];
    if(!paired) return results[0].cycles;
    const second=results[1].ram;
    // The central aiming region has at most one target in this room.
    if(second[0x37]){
      mailbox[0x37]=second[0x37];
      mailbox[0x6e]=second[0x6e];
    }
    for(const addr of counters) mailbox[addr]+=second[addr];
    const points=first[0xac]+second[0xac]+256*(first[0xad]+second[0xad]);
    mailbox[0xac]=points;
    mailbox[0xad]=points>>8;
    // Read and merge eight result bytes from each lane, then write eight.
    return Math.max(results[0].cycles,results[1].cycles)+16+8+8;
  }
  const Tile=nes.rom.vromTile[0][0].constructor;
  const banks=Array.from({length:3},()=>Array.from({length:512},()=>({tile:new Tile(),attrib:0})));
  let front=null,pending=null,back=null,ready=0;
  function raster(bank){
    // The tile circuit expands each sample to two or four scanlines. A row of
    // eight 5-bit samples feeds the two NES pattern-plane shifters.
    for(let i=0;i<512;i++){
      const out=bank[i],x0=(i%32)*8,y0=(i>>5)*group;
      let flags=0;
      for(let x=0;x<8;x++){
        const j=rows*Math.floor((x0+x)*width/256)+y0;
        for(let k=0;k<group;k++) flags|=samples[j+k];
      }
      const pal=flags&8?2:flags&16?3:flags&4?1:0;
      out.attrib=pal*4;
      for(let y=0;y<8;y++){
        let lo=0,hi=0;
        for(let x=0;x<8;x++){
          let ink=samples[rows*Math.floor((x0+x)*width/256)+y0+(y*group>>3)]&3;
          if(ink===1||ink===2){
            if(pal===1 && ((x+2*y)&7)<3 && (y===2||y===6)) ink++;
            if(pal>=2 && !(texture && pal===3)){
              if((x===1&&y===1)||(x===6&&y===6)) ink=3;
              else if(y===7||x===7) ink--;
            }
          }
          lo=lo*2+(ink&1); hi=hi*2+(ink>>1);
        }
        out.tile.setScanline(y,lo,hi);
      }
    }
    if(streaming){
      let tileReady=0;
      for(const arrival of groupReady){
        if(!arrival) throw Error("Incomplete FX tile stream");
        tileReady=Math.max(tileReady,arrival)+16*tileCycles;
      }
      return tileReady;
    }
    return 512*tileCycles;
  }
  function start(){
    groupReady.fill(0);
    selectWidth();
    const results=lanes.map(render=>render());
    const finished=collect(results);
    back=banks.find(b=>b!==front&&b!==pending);
    const tileTime=raster(back);
    const cost=Math.ceil((streaming?Math.max(finished,tileTime):finished+tileTime)/ratio);
    ready=host.cycles+cost;
    back.width=width;
    mapper.fxColumnWrites=results.reduce((sum,lane)=>sum+lane.columnWrites,0);
    if(adaptive){
      if(!lockedWidth) govern(cost);
      // Wait past the first vblank after a swap, even for very short jobs.
      ready=Math.max(ready,lastFlip+30000);
    }
  }
  const write=mapper.write.bind(mapper),load=mapper.load.bind(mapper);
  mapper.write=(a,v)=>{
    if(a>=0x5500&&a<0x5600) mailbox[a&255]=v;
    else if(a===0x5400) start();
    else if(a===0x5402){front=pending;pending=null;lastFlip=host.cycles;mapper.fxVisible=front.width;}
    else if(a===0x5403) pending=back;
    else write(a,v);
  };
  mapper.load=a=>{
    if(a===0x5401){
      if(host.cycles<ready || (adaptive && (pending || host.cycles-lastFlip<30000)))return 1;
      return 0;
    }
    if(a>=0x5500&&a<0x5600)return mailbox[a&255];
    return load(a);
  };
  const tile=mapper.getBgTileData.bind(mapper);
  mapper.getBgTileData=(base,index,x,y)=>front&&y>=6&&y<22?
    front[(y-6)*32+x]:tile(base,index,x,y);

}
if(typeof module!=="undefined")module.exports=installFX;
