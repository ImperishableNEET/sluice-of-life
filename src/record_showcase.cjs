const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

async function run() {
  const { NES, Controller } = await import(process.env.JSNES || "jsnes");
  const folder = process.argv[2];
  if (!folder) throw new Error("Pass a capture directory");
  fs.mkdirSync(folder,{recursive:true});
  const formats={
    classic:"Sluice 09 Live - Classic Showcase.nes",
    middle:"Sluice 09 Live - 48-Column Showcase.nes",
    adaptive:"Sluice 09 Live - Adaptive Showcase.nes",
    final:"../release/sluice-of-life.nes",
    full:"Sluice 09 Live - Full Showcase.nes"
  };
  const format=process.argv[3] || "full";
  assert(formats[format],"Expected full, classic, middle, adaptive, or final");
  const polished=format==="final";
  const gallery=process.env.SLUICE_GALLERY==="1";
  const adaptive=format==="adaptive"||polished;
  const singleRenderer=format!=="full";
  const rom=fs.readFileSync(process.env.SLUICE_ROM || path.join(__dirname,formats[format]));
  const rgb=Buffer.alloc(256*240*3);
  const audio=[];
  let capture=false;
  let frames=0;
  const marks=[];
  const displayedModes=[];
  const videos=fs.openSync(path.join(folder,"video.rgb"),"w");
  const nes=new NES({
    sampleRate:48000,
    onFrame(buf) {
      for (let i=0;i<buf.length;i++) {
        rgb[i*3]=buf[i]&255;
        rgb[i*3+1]=(buf[i]>>>8)&255;
        rgb[i*3+2]=(buf[i]>>>16)&255;
      }
      if (capture) {
        fs.writeSync(videos,rgb);
        if (adaptive && displayedModes.at(-1)?.columns!==visibleColumns) {
          displayedModes.push({frame:frames,columns:visibleColumns});
        }
        frames++;
      }
    },
    onAudioSample(left,right) {
      if (!capture) return;
      for (const sample of [left,right]) {
        audio.push(Math.round(Math.max(-1,Math.min(1,sample))*30000));
      }
    }
  });
  nes.loadROM(rom);
  const packer = process.env.SLUICE_PACKER === "1";
  if (packer) require("../web/packer.js")(nes);
  const vector=["vector","vector-plus"].includes(process.env.SLUICE_FX);
  const dynamic=vector||["adaptive","uncapped"].includes(process.env.SLUICE_FX);
  const fx=dynamic?process.env.SLUICE_FX:Number(process.env.SLUICE_FX||0);
  const lockedWidth=Number(process.env.SLUICE_LOCK_WIDTH||0);
  if(fx) require("../web/fx.js")(nes,rom,fx,6,lockedWidth);
  let cpu=nes.cpu;
  let mem=cpu.mem;
  const state=()=>({
    chapter:mem[0xa8], x:mem[0], y:mem[1], heading:mem[2], floor:mem[3],
    aim:mem[0x10], lift:mem[0x1b], liftTarget:mem[0x48], liftDrone:mem[0x0f],
    shutter:mem[0x19], gate:mem[0x56], gateTarget:mem[0x57], mirrorDrone:mem[0x6c],
    reflected:mem[0x73], direct:mem[0x72], cast:mem[0xae],
    columns:dynamic?nes.mmap.fxWidth:fx|| (adaptive?(mem[0xb4]?48:32):format==="middle"?48:format==="classic"?32:64)
  });
  const crossing=[];
  const descent=[];
  let descentStart;
  let descending=false;
  let crossingActive=false;
  let crossingStart;
  let timings=[];
  let drawStart;
  let visibleColumns=32;
  let queued;
  const foley={liftMotor:0,liftDock:0,gateRatchet:0,gateLatch:0,shutter:0};
  function observeWrites() {
    const originalWrite = cpu.write;
    cpu.write=function(address,value) {
      if (address===0x4008 && value===0x3f) foley.liftMotor++;
      if (address===0x4006 && value===0x71) foley.liftDock++;
      if (address===0x400e && value===9) foley.gateRatchet++;
      if (address===0x400e && value===12) foley.gateLatch++;
      if (address===0x4006 && value===0xbd) foley.shutter++;
      if (address===0xa9 && value!==mem[address]) drawStart=this.cycles;
      if (address===0xaa && value!==mem[address] && drawStart!==undefined) {
        timings.push({
          ...state(), ...(vector?{interpolated:nes.mmap.fxInterpolated}:{}), columnWrites:nes.mmap.fxColumnWrites, cycles:this.cycles-drawStart, points:mem[0xaf]|(mem[0xb0]<<8)
        });
      }
      if (address===0x40 && value>0 && mem[0x40]===0) queued=timings.at(-1);
      if (address===0x46 && value!==mem[0x46] && queued) {
        queued.presentedAt=this.cycles;
        if(dynamic) assert.equal(queued.columns,nes.mmap.fxVisible);
        if(crossingActive && queued.heading===32 && queued.floor===72 && queued.x<=211 && queued.x>=181){
          crossing.push({...queued,frame:frames});
        }
        if (descending && queued.heading===16 && queued.x===181 && queued.y>=28 && queued.y<=73) {
          descent.push({...queued,frame:frames});
        }
        visibleColumns=queued.columns;
        queued=undefined;
      }
      return originalWrite.call(this,address,value);
    };
  }
  observeWrites();

  function tick(count) {
    for (let i=0;i<count;i++) nes.frame();
  }
  function withButtons(names, fn) {
    const keys=names.map((name)=>Controller["BUTTON_"+name]);
    for (const button of keys) nes.buttonDown(1,button);
    try { fn(); } finally {
      for (const button of keys) nes.buttonUp(1,button);
    }
  }
  function until(done,limit=720) {
    for (let i=0;!done(state())&&i<limit;i++) tick(1);
    assert(done(state()),JSON.stringify(state()));
  }
  function press(names,done,settle=0) {
    withButtons([].concat(names),()=>until(done));
    tick(settle);
  }
  function hold(key, count) {
    withButtons([key],()=>tick(count));
  }
  function mark(label,holdFrames=0) {
    console.log(frames,label,state());
    marks.push({frame:frames,label,pose:state()});
    fs.writeFileSync(path.join(folder,label+".ppm"),
      Buffer.concat([Buffer.from("P6\n256 240\n255\n"),rgb]));
    tick(holdFrames);
  }
  function chapter(number) {
    while (mem[0xa8]!==number) {
      const next=(mem[0xa8]+1)%6;
      press(polished?"SELECT":["START","B"],(s)=>s.chapter===next,22);
    }
  }
  const rotate=(button,h)=>press(button,(s)=>s.heading===h,16);
  const move=(predicate)=>press("UP",predicate,13);
  function checkGoals(mask) {
    if (polished) assert.equal(mem[0xd1],mask,"Unexpected checkpoint progress");
  }
  const measurements=[];
  const rotations=[];
  function spin(name){
    const start=state();
    tick(32);
    timings=[];
    let steps=0;
    let last=start.heading;
    withButtons(['RIGHT'],()=>{
      for(let i=0;i<600 && steps<64;i++){
        tick(1);
        const h=state().heading;
        if(h!==last){assert.equal(h,(last+1)%64);last=h;steps++;}
      }
    });
    assert.equal(steps,64);
    tick(20);
    const views=[];
    for(const v of timings.filter(v=>v.presentedAt)){
      if(!views.length || views.at(-1).heading!==v.heading)views.push(v);
      else if(views.length===1)views[0]=v;
    }
    assert.equal(views.length,65);
    const gaps=views.slice(1).map((v,i)=>Math.round((v.presentedAt-views[i].presentedAt)/29780.5));
    rotations.push({name,views,gaps,fps:64*1789773/(views.at(-1).presentedAt-views[0].presentedAt)});
    console.log(name,rotations.at(-1).fps,gaps.filter(g=>g>2).length);
  }

  const distanceTest=[];
  function bridgeDistanceTest(name) {
    assert(!capture);
    const pose=state();
    for (const steps of [28,22,18]) {
      mem[0xc1]=steps;
      tick(90);
      assert.equal(mem[0xc2],steps,"Bridge range did not apply to the deck");
      timings=[];
      tick(210);
      const samples=timings.slice(2,-2);
      assert(samples.length>=8 && samples.every(v=>v.x===pose.x&&v.y===pose.y&&v.heading===pose.heading&&(dynamic?[64,96,128,192,256].includes(v.columns):v.columns===(fx||32))));
      const times=samples.map(v=>v.presentedAt).filter(Number.isFinite);
      const period=(times.at(-1)-times[0])/(times.length-1);
      const rate=Number((1789773/period).toFixed(2));
      distanceTest.push({name,pose,steps,worldUnits:steps*.48,viewsPerSecond:rate,
        meanRenderCycles:Math.round(samples.reduce((n,v)=>n+v.cycles,0)/samples.length)});
      fs.writeFileSync(path.join(folder,`range-${pose.heading}-${steps}.ppm`),Buffer.concat([
        Buffer.from("P6\n256 240\n255\n"),rgb]));
      console.log("Deck range",name,steps,rate);
    }
    mem[0xc1]=0;
    tick(70);
  }
  function profile(name) {
    if(process.env.SLUICE_ROTATIONS==="1"){
      spin(name);
      return;
    }
    assert(!capture);
    const start=state();
    for (const mode of singleRenderer?[0]:[0,1]) {
      if (state().cast!==mode) press(["SELECT","B"],(s)=>s.cast===mode,24);
      tick(adaptive?130:20);
      if(gallery){
        // Save the settled view before the next input, including the HUD.
        const id=name.toLowerCase().replaceAll(" ","-");
        fs.writeFileSync(path.join(folder,"pose-"+id+".ppm"),
          Buffer.concat([Buffer.from("P6\n256 240\n255\n"),rgb]));
        return;
      }
      timings=[];
      tick(280);
      const samples=timings.slice(2,-2);
      assert(samples.length>=8,"Too few timed renders for "+name);
      assert(samples.every((v)=>v.x===start.x&&v.y===start.y&&v.heading===start.heading&&
        v.cast===mode&&v.gate===start.gate&&v.shutter===start.shutter&&v.floor===start.floor));
      const endTimes=samples.map((v)=>v.presentedAt).filter(Number.isFinite);
      if(dynamic) assert.equal(endTimes.length,samples.length);
      const gaps=endTimes.slice(1).map((time,i)=>Math.round((time-endTimes[i])/29780.5));
      const refreshIntervals={};
      for (const gap of gaps) refreshIntervals[gap]=(refreshIntervals[gap]||0)+1;
      const avg=(k)=>samples.reduce((sum,v)=>sum+v[k],0)/samples.length;
      const period=(endTimes.at(-1)-endTimes[0])/(endTimes.length-1);
      const method=fx?"fx"+fx:adaptive?"adaptive32-48":format==="middle"?"fixed48":
        format==="classic"?"classic32":mode?"fixed":"boundary";
      const framesByColumns=Object.fromEntries((vector?[fx==="vector-plus"?256:192]:dynamic?[64,96,128]:fx?[fx]:[32,48,64]).map((width)=>
        [width,samples.filter(v=>v.columns===width).length]));
      console.log(name,method,(1789773/period).toFixed(2),framesByColumns);
      measurements.push({name, mode:method, pose:start, n:samples.length, framesByColumns, refreshIntervals,
          ...(vector ? {interpolated:Math.round(avg("interpolated"))} : {}),
          ...(fx ? {columnWrites:Math.round(avg("columnWrites"))} : {}),
          coreWindowCycles:Math.round(avg("cycles")), raySamples:Math.round(avg("points")),
          viewsPerSecond:Number((1789773/period).toFixed(2))});
    }
    if (!singleRenderer) press(["SELECT","B"],(s)=>s.cast===0,24);
  }

  if (polished) {
    tick(25);
    assert.equal(mem[0xcb],1,"Startup controls card was not shown");
    capture=true;
    mark("00-controls",70);
    capture=false;
    press("SELECT",()=>mem[0xcb]===2,18);
  }
  tick(136);
  assert(mem[0x46]>3,JSON.stringify({state:state(),views:mem[0x46],started:mem[0xa9],done:mem[0xaa],column:mem[5],t:mem[0x8a],cycles:cpu.cycles,pc:cpu.REG_PC}));
  profile("Spillway head");
  capture=true;
  checkGoals(0);
  mark("01-spillway",30);
  move((s)=>s.y>=58);
  mark("02-bridge-ahead",23);
  move((s)=>s.y>=73);
  let below=state();
  assert.deepEqual([below.x,below.y,below.floor],[181,73,18]);
  mark("03-under-bridge",polished?69:45);
  capture=false;
  profile("Under the bridge");
  move((s)=>s.y>=88);
  press(polished?"A":"B",(s)=>s.gateTarget===12);
  until((s)=>s.gate===12);
  move((s)=>s.y>=118);
  rotate("LEFT",0);
  move((s)=>s.x>=211);
  rotate("LEFT",48);
  capture=true;
  mark("04-east-approach",25);
  move((s)=>s.y<=73);
  rotate("LEFT",32);
  mark("05-bridge-deck",20);
  crossingActive=dynamic;
  if (crossingActive) crossingStart=cpu.cycles;
  move((s)=>s.x<=181);
  crossingActive=false;
  let above=state();
  assert.deepEqual([above.x,above.y,above.floor],[181,73,72]);
  checkGoals(1);
  mark("06-same-point-above",38);
  capture=false;
  profile("On the bridge");
  if (polished && !gallery && !rotations.length) bridgeDistanceTest("Facing along the deck");
  rotate("LEFT",16);
  if (polished) {
    if(!gallery && !rotations.length) bridgeDistanceTest("Looking down into the spillway");
    const deck=state();
    assert.deepEqual([deck.x,deck.y,deck.heading],[below.x,below.y,below.heading]);
    assert.equal(deck.floor,72);
  }
  capture=true;
  mark("07-look-down",polished?69:45);
  capture=false;
  chapter(1);
  profile("Floodgate shut");
  move((s)=>s.y>=103);
  hold("UP",36);
  assert.deepEqual([state().y,state().gate],[103,0]);
  capture=true;
  mark("08-gate-blocked",24);
  press("DOWN",(s)=>s.y<=88,14);
  mark("09-gate-before-swing",17);
  press(polished?"A":"B",(s)=>s.gateTarget===12);
  until((s)=>s.gate===12);
  tick(19);
  mark("10-gate-open",28);
  capture=false;
  profile("Floodgate open");
  capture=true;
  move((s)=>s.y>=133);
  checkGoals(3);
  mark("11-through-gate",24);
  capture=false;
  chapter(2);
  assert(state().reflected>0 && state().direct===0,"Mirror must reveal the hidden drone");
  profile("Mirror and reflected drone");
  capture=true;
  mark("12-reflected-drone",54);
  press(polished?"B":"A",()=>mem[0x11]===1,20);
  assert.equal(state().mirrorDrone,0);
  move((s)=>s.y>=104);
  mark("13-nearer-reflection",47);
  move((s)=>s.y>=116);
  rotate("RIGHT",31);
  if (!(state().direct>0 && state().reflected===0)) console.log("Direct view",state());
  assert(state().direct>0 && state().reflected===0);
  mark("14-direct-drone",35);
  press(polished?"B":"A",(s)=>s.mirrorDrone===1,18);
  checkGoals(7);
  mark("15-direct-hit",32);
  capture=false;
  chapter(3);
  capture=true;
  mark("16a-diagonal-overlook",43);
  capture=false;
  rotate("RIGHT",16);
  move((s)=>s.y>=69);
  assert.equal(state().floor,40);
  assert(mem[0x4f]>0 && state().aim===0);
  profile("Lift at the upper dock");
  capture=true;
  mark("16-lift-top",32);
  press(polished?"B":"A",()=>mem[0x11]===1,18);
  assert.equal(state().liftDrone,0);
  press(polished?"A":"SELECT",(s)=>s.liftTarget===0);
  until((s)=>s.aim===1);
  assert(state().floor>0 && state().floor<40);
  mark("17-lift-firing-slot");
  press(polished?"B":"A",(s)=>s.liftDrone===1,12);
  until((s)=>s.floor===0);
  tick(16);
  checkGoals(15);
  mark("18-lift-bottom",35);
  capture=false;
  chapter(4);
  profile("Window shutter");
  if(rotations.length){
    fs.closeSync(videos);
    fs.writeFileSync(path.join(folder,"rotations.json"),JSON.stringify(rotations));
    return;
  }
  capture=true;
  mark("19-open-shutter",25);
  press(polished?"A":"B",(s)=>s.shutter<9);
  until((s)=>s.shutter===3);
  tick(20);
  checkGoals(31);
  mark("20-shutter-down",35);
  capture=false;
  chapter(5);
  capture=true;
  mark("21-stair-top",32);
  move((s)=>s.y>=64);
  assert.equal(state().floor,24);
  mark("22-stair-steps",48);
  if (polished) {
    move((s)=>s.y>=100);
    tick(20);
    checkGoals(63);
    mark("23-all-done",45);
  }
  capture=false;

  if (polished) {
    // Press and release within a single video frame, mid-render.
    const started=mem[0xa9];
    until(()=>mem[0xa9]!==started);
    hold("START",1);
    until((s)=>s.y===25);
    tick(20);
    checkGoals(63);
    const heading=state().heading;
    hold("LEFT",1);
    tick(30);
    assert.equal(state().heading,heading-1,"One-frame turn must step exactly once");
    hold("SELECT",1);
    tick(30);
    assert.equal(state().chapter,0,"One-frame Select press must wrap to the spillway");
    checkGoals(63);
    assert(Object.values(foley).every(count=>count>0),JSON.stringify(foley));
  }
  if (polished && !gallery) {
    // Boot separately so title timing checks cannot change the benchmark poses.
    const logos = new Set();
    const prompts = new Set();
    const loop = [];
    let fixed;
    let titleFrames = 0;
    const title = new NES({emulateSound:false, onFrame(buf) {
      if (titleFrames++ < 20) return;
      const pixels = Buffer.from(buf.buffer,buf.byteOffset,buf.byteLength);
      const rows = (a,b) => pixels.subarray(a*1024,b*1024);
      const logo = rows(24,48).toString("base64");
      logos.add(logo);
      prompts.add(rows(184,192).toString("base64"));
      const text = Buffer.concat([rows(48,184),rows(192,240)]);
      if (!fixed) fixed=text;
      assert(text.equals(fixed),"Title animation disturbed the instructions");
      if (loop.length >= 240) assert.equal(logo,loop[loop.length-240],"Logo loop drifted");
      loop.push(logo);
    }});
    title.loadROM(rom);
    for (let i=0;i<500;i++) title.frame();
    assert.equal(logos.size,120);
    assert.equal(prompts.size,2);
  }
  if (polished) {
    nes.loadROM(rom);
    if (packer) require("../web/packer.js")(nes);
    if(fx) require("../web/fx.js")(nes,rom,fx,6,lockedWidth);
    if (dynamic && cpu!==nes.cpu) {
      cpu=nes.cpu;
      queued=undefined;
      observeWrites();
    }
    mem=nes.cpu.mem;
    tick(25);
    press("START",()=>mem[0xcb]===2,25);
    assert.equal(mem[0xd6],1);
    assert.equal(state().chapter,1);
    hold("A",1);
    tick(30);
    assert.equal(state().shutter,9,"Use away from machinery must do nothing");
    assert.equal(state().gateTarget,0);
    assert.equal(state().liftTarget,5);
    hold("SELECT",1);
    tick(30);
    assert.equal(state().chapter,1,"Select must leave Run in place");
    // Time one uninterrupted descent during the full six-lamp run.
    descending=dynamic;
    if (descending) descentStart=cpu.cycles;
    move(s=>s.y>=88);
    descending=false;
    if (dynamic) {
      // A view may finish just after input begins but before the first step.
      const positions=descent.filter((v,i)=>i===0 || v.y!==descent[i-1].y);
      assert.deepEqual(positions.map(v=>v.y),Array.from({length:16},(_,i)=>28+i*3));
    }
    press(polished?"A":"B",s=>s.gateTarget===12);
    until(s=>s.gate===12);
    move(s=>s.y>=118);
    checkGoals(2);
    rotate("LEFT",0);
    move(s=>s.x>=211);
    rotate("LEFT",48);
    move(s=>s.y<=73);
    rotate("LEFT",32);
    move(s=>s.x<=181);
    checkGoals(3);
    assert.equal(state().chapter,2);
    assert.equal(state().gate,12);
    move(s=>s.x<=124);
    rotate("RIGHT",48);
    move(s=>s.y<=37);
    rotate("RIGHT",0);
    move(s=>s.x>=145);
    rotate("RIGHT",16);
    move(s=>s.y>=100);
    assert(state().reflected>0 && state().direct===0);
    move(s=>s.y>=116);
    rotate("RIGHT",31);
    press("B",s=>s.mirrorDrone===1,18);
    checkGoals(7);
    rotate("RIGHT",48);
    move(s=>s.y<=91);
    rotate("LEFT",32);
    move(s=>s.x<=118);
    press(polished?"A":"B",s=>s.shutter===3,20);
    checkGoals(23);
    rotate("RIGHT",0);
    move(s=>s.x>=145);
    rotate("LEFT",48);
    move(s=>s.y<=25);
    rotate("LEFT",32);
    move(s=>s.x<=55);
    rotate("LEFT",16);
    move(s=>s.y>=69);
    press("A",s=>s.liftTarget===0);
    until(s=>s.aim===1);
    press("B",s=>s.liftDrone===1,12);
    assert.equal(state().liftTarget,0,"Firing must not reverse the lift");
    until(s=>s.floor===0);
    checkGoals(31);
    press("A",s=>s.liftTarget===5);
    until(s=>s.floor===40);
    rotate("RIGHT",48);
    move(s=>s.y<=25);
    rotate("RIGHT",0);
    move(s=>s.x>=142);
    rotate("RIGHT",16);
    move(s=>s.y>=100);
    checkGoals(63);
    assert(mem[0xd9]>0,"Exit should still be moving when the last lamp lights");
    until(()=>mem[0xd9]===0);
    move(s=>s.y>=121);
    assert.equal(mem[0xda],1,"Walking through the exit should complete the run");
    assert(mem[0xd8]>0,"The spillway should drain after the gate opens");
    press("START",s=>s.y===28,20);
    checkGoals(0);
    assert.equal(state().chapter,1);
  }
  fs.closeSync(videos);
  const pcm=Buffer.alloc(audio.length*2);
  audio.forEach((value,i)=>pcm.writeInt16LE(value,i*2));
  fs.writeFileSync(path.join(folder,"audio.s16"),pcm);
  fs.writeFileSync(path.join(folder,"showcase.json"),JSON.stringify({
    frames, marks, crossing, crossingStart, descent, descentStart, measurements, displayedModes, distanceTest, foley, clockHz:1789773
  },null,2));
  console.table(measurements.map(({name,mode,coreWindowCycles,raySamples,viewsPerSecond})=>
    ({name,mode,coreWindowCycles,raySamples,viewsPerSecond})));
}
run().catch((error)=>{console.error(error);process.exitCode=1;});
