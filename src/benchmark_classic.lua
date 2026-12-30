-- Stationary and full rotation Sluice of Life benchmark for Mesen 2.1.1.
-- Use the NES controller on port 1. Mesen --testRunner --enableStdout
-- runs this script with an NTSC ROM at unthrottled host speed.
-- A presentation is counted at the cartridge's completed nametable swap,
-- and all rates use emulated CPU time. PPU timing covers gameplay writes.
local poses = {
  {"Spillway head",0,181,28,16,40,0},
  {"Under the bridge",0,181,73,16,18,0},
  {"On the bridge",0,181,73,32,72,12},
  {"Floodgate shut",1,181,85,16,10,0},
  {"Floodgate open",1,181,88,16,8,12},
  {"Mirror and reflected drone",2,146,89,16,8,0},
  {"Lift at the upper dock",3,56,69,16,40,0},
  {"Window shutter",4,119,90,32,0,0},
}
local clock = 1789773
local function read(a) return emu.read(a,emu.memType.nesMemory) end
local function write(a,v) emu.write(a,v,emu.memType.nesMemory) end
local frames, age, index = 0,0,0
local samples, starts, draws, queued = {},nil,nil,nil
local turning, turnViews = false, {}
local function view()
  return {x=read(0),y=read(1),heading=read(2),floor=read(3),gate=read(0x56),
    width=read(0xb4)==1 and 48 or read(0xb5)==2 and 16 or read(0xb5)==1 and 18 or 32}
end
local lastPublish, lastScroll, lateScrollWrites = 0,0,0
local function scrollWrite()
  if index<1 or age<130 then return end
  local state=emu.getState()
  local line,dot=state["ppu.scanline"],state["ppu.cycle"]
  if line<241 or line>260 then
    lateScrollWrites=lateScrollWrites+1
  else
    lastScroll=math.max(lastScroll,line*341+dot)
  end
end
emu.addMemoryCallback(scrollWrite,emu.callbackType.write,0x2005)

local function watch(a,v)
  if index<1 then return end
  if a==0xa9 then
    starts=emu.getState().masterClock
  elseif a==0xaa and starts then
    draws=view()
    draws.cycles=emu.getState().masterClock-starts
    draws.rays=read(0xaf)+256*read(0xb0)
  elseif a==0x40 and v>0 and v<5 and draws and not queued then
    queued=draws
  elseif a==0x46 and queued then
    if age>=130 then
      if turning then
        local state=emu.getState()
        queued.present=state.masterClock
        if #turnViews==0 or queued.heading~=turnViews[#turnViews].heading then
          turnViews[#turnViews+1]=queued
        elseif #turnViews==1 then turnViews[1]=queued end
        queued=nil
        return
      end
      local pose=poses[index]
      for i=0,3 do assert(read(i)==pose[i+3],"camera moved during measurement") end
      assert(read(0x56)==pose[7],"gameplay gate angle differs from the benchmark pose")
      local state=emu.getState()
      queued.present=state.masterClock
      local line=state["ppu.scanline"]
      assert(line>=241 and line<=260,"VRAM upload finished outside vblank")
      lastPublish=math.max(lastPublish,line*341+state["ppu.cycle"])
      samples[#samples+1]=queued
    end
    queued=nil
  end
end
for _,a in ipairs({0x40,0x46,0xa9,0xaa}) do emu.addMemoryCallback(watch,emu.callbackType.write,a) end

local function report()
  local pose=poses[index]
  local n=#samples-4
  assert(n>=8,tostring(n).." renders at "..pose[1])
  local cycles,rays,count32,count18,count16=0,0,0,0,0
  for i=3,#samples-2 do
    local s=samples[i]
    cycles=cycles+s.cycles
    rays=rays+s.rays
    count32=count32+(s.width==32 and 1 or 0)
    count18=count18+(s.width==18 and 1 or 0)
    count16=count16+(s.width==16 and 1 or 0)
  end
  local fps=clock*(n-1)/(samples[#samples-2].present-samples[3].present)
  print(string.format("BENCH|%s|%.2f|%d|%d|%d|%d|%d|%d|%d",pose[1],fps,n,cycles/n//1,rays/n//1,count32,n-count32-count18-count16,count18,count16))
  print(string.format("PPU|%s|%d|%d|%d|%d|%d",pose[1],
    lastPublish//341,lastPublish%341,lastScroll//341,lastScroll%341,lateScrollWrites))
end

local function nextPose()
  index=index+1
  if index>#poses then emu.stop(0); return end
  local pose=poses[index]
  age=0
  lastPublish,lastScroll,lateScrollWrites=0,0,0
  samples={}
  starts=nil
  draws=nil
  queued=nil
  write(0xa8,pose[2])
  for i=0,3 do write(i,pose[3+i]) end
  -- Move the gate by its usual tick so it refreshes the angle-specific pointers.
  write(0x57,pose[7])
  write(0x58,1)
  for i=0xb4,0xbd do write(i,0) end
end

emu.addEventCallback(function()
 frames=frames+1
 if index==0 then
   if frames>120 then print("Title did not accept Select"); emu.stop(2); return end
   if read(0xcb)==2 and read(0x46)>3 then
     local state=emu.getState()
     assert(state.region=="Ntsc" and state.clockRate==clock,"This benchmark requires NTSC")
     nextPose()
   end
 else
   age=age+1
   if age==410 then
     report()
     turning=true
     turnViews={samples[#samples]}
   elseif turning and #turnViews==65 then
     local late=0
     for i=2,65 do
       local a,b=turnViews[i-1],turnViews[i]
       assert(b.heading==(a.heading+1)%64,"Skipped heading")
       assert(b.x==a.x and b.y==a.y and b.floor==a.floor,"Turn moved camera")
       local gap=math.floor((b.present-a.present)/29780.5+.5)
       if gap>4 then late=late+1 end
       print(string.format("TURN|%s|%d|%d|%d|%d|%d", poses[index][1],b.heading,b.present,gap,b.width,b.cycles))
     end
     print(string.format("ROTATION|%s|%.2f|%d",poses[index][1],64*clock/(turnViews[65].present-turnViews[1].present),late))
     turning=false
     nextPose()
   elseif age>1250 then error("Turn timed out") end
 end
end,emu.eventType.endFrame)
emu.addEventCallback(function()
  if frames>12 and frames<30 then emu.setInput({select=true},0)
  elseif turning and #turnViews<64 then emu.setInput({right=true},0) end
end,emu.eventType.inputPolled)
