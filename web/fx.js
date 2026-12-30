// Experimental cartridge. A second 6502-compatible processor, separate
// program SRAM, vector ROM, column DMA and banked background tile RAM.
function installFX(nes,rom,width,ratio=6) {
  const rows=rom[32788]===64?64:32, texture=rom[32789]===1;
  const group=rows/16;
  const adaptive=width==="adaptive";
  if(adaptive) width=96;
  if (![32,48,64,96,128,192,256].includes(width)) throw Error("Unsupported width");
  const host=nes.cpu, mapper=nes.mmap;
  const cpu=Object.create(host), ram=new Uint8Array(65536);
  if(texture){
    ram.set(rom.subarray(8208,8208+0x4000),0x1000);
    ram.set(rom.subarray(24592,24592+8192),0x6000);
    ram.set(rom.subarray(32792,32792+8192),0xa000);
  }
  ram.set(rom.subarray(16,8208),0x8000);
  ram.set(rom.subarray(49168,65552),0xc000);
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
    ram[0x5605]=width&255;
    ram[0x5606]=Math.round(width*7/16);
    ram[0x5607]=Math.round(width*9/16);
  }
  const samples=new Uint8Array(rows*(adaptive?128:width));
  // Timings are in host clocks. Reserve time for the mailbox, NMI and game.
  // Predict the next tier from ray cost, excluding fixed tile conversion.
  function govern(cost){
    const higher=width+32;
    const base=512*(8*group+17)/ratio;
    const predicted=base+(cost-base)*higher/width;
    if(cost>53000 && width>64){
      next=width-32;
      streak=0;
    } else if(width<128 && predicted<49500){
      if(++streak>=4){ next=higher; streak=0; }
    } else streak=0;
  }
  cpu.mem=ram;
  cpu.resetPending=cpu.prevNeedNmi=cpu.prevRunIrq=false;
  cpu.read=function(a){
    this.cycles++;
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
  cpu.write=function(a,v){
    if (a >= 0x700 && a < 0x700 + rows) columnWrites++;
    this.cycles++;
    if(a===0x5604){
      samples.set(ram.subarray(0x700,0x700+rows),rows*ram[5]);
      this.cycles+=rows;
    } else ram[a]=v;
  };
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
    cpu.cycles+=512*(8*group+16+1); // sample reads, pattern bytes, palette
  }
  function start(){
    columnWrites = 0;
    selectWidth();
    cpu.REG_PC=entry;cpu.REG_SP=255;cpu.cycles=0;
    while(cpu.REG_PC!==end){
      cpu.emulate();
      if(cpu.cycles>5000000) throw Error("FX timeout "+cpu.REG_PC.toString(16));
    }
    back=banks.find(b=>b!==front&&b!==pending);
    raster(back);
    const cost=Math.ceil(cpu.cycles/ratio);
    ready=host.cycles+cost;
    back.width=width;
    mapper.fxColumnWrites = columnWrites;
    if(adaptive){
      govern(cost);
      // Wait past the first vblank after a swap, even for very short jobs.
      ready=Math.max(ready,lastFlip+30000);
    }
  }
  const write=mapper.write.bind(mapper),load=mapper.load.bind(mapper);
  mapper.write=(a,v)=>{
    if(a>=0x5500&&a<0x5600) ram[a&255]=v;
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
    if(a>=0x5500&&a<0x5600)return ram[a&255];
    return load(a);
  };
  const tile=mapper.getBgTileData.bind(mapper);
  mapper.getBgTileData=(base,index,x,y)=>front&&y>=6&&y<22?
    front[(y-6)*32+x]:tile(base,index,x,y);

}
if(typeof module!=="undefined")module.exports=installFX;
