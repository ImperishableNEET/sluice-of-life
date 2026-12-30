-- Mesen 2.1.1, NTSC with an NES controller on port 1:
-- Mesen --enableStdout --testRunner src/test_route.lua release/sluice-of-life.nes
local function read(address)
  return emu.read(address, emu.memType.nesMemory)
end

local input = {}
local frames=0
local active=nil
local queued=nil
local current=nil
local lastPos=nil
local lastSwap=0
local function watch(a,v)
  if a==0xaa then
    current={read(0),read(1),read(2),read(3),read(0xb5),read(0xb4)}
  elseif a==0x40 and v==3 then
    queued=current
  elseif a==0x46 and queued then
    local state=emu.getState()
    if state["ppu.scanline"]<241 or state["ppu.scanline"]>260 then error("Late swap") end
    if active then
      local pos=active=="descent" and queued[2] or queued[1]
      if pos~=lastPos or pos==28 or pos==211 then
        print(string.format("MOVE|%s|%d|%d|%d|%d|%d|%d",active,pos,state.masterClock,frames,queued[3],queued[4],queued[5]))
        lastPos=pos
      end
    end
    lastSwap=frames
    queued=nil
  end
end
for _,addr in ipairs({0xaa,0x40,0x46}) do emu.addMemoryCallback(watch,emu.callbackType.write,addr) end

local function tick(frames)
  for _ = 1, frames do coroutine.yield() end
end
local function waitFor(label, predicate)
  for _ = 1, 720 do
    if predicate() then return end
    tick(1)
  end
  error(string.format("%s timed out (chapter %d, x %d, y %d, heading %d, floor %d)",
    label, read(0xa8), read(0), read(1), read(2), read(3)))
end
local function press(button, label, predicate, settle)
  input = {[button] = true}
  waitFor(label, predicate)
  input = {}
  tick(settle or 0)
end
local function tap(button)
  input = {[button] = true}
  tick(1)
  input = {}
  tick(30)
end
local function atLeast(address, value)
  return function() return read(address) >= value end
end
local function atMost(address, value)
  return function() return read(address) <= value end
end
local function equals(address, value)
  return function() return read(address) == value end
end
local function turn(button, heading)
  press(button, "turn to " .. heading, equals(2, heading), 16)
end
local function walk(axis, direction, value)
  local address = axis == "x" and 0 or 1
  local compare = direction == "+" and atLeast or atMost
  press("up", "walk " .. axis .. direction .. value, compare(address, value), 13)
end
local function goals(mask)
  assert(read(0xd1) == mask,
    string.format("Expected goals mask %d, got %d", mask, read(0xd1)))
end

local route = coroutine.create(function()
  waitFor("title", equals(0xcb, 1))
  assert(emu.getState().region == "Ntsc", "The route requires NTSC")
  press("start", "start the run", equals(0xcb, 2), 25)
  assert(read(0xd6) == 1 and read(0xa8) == 1, "Expected Run at the spillway")
  tap("a")
  assert(read(0x19) == 9 and read(0x57) == 0 and read(0x48) == 5,
    "Use away from machinery must do nothing")
  tap("select")
  assert(read(0xa8) == 1, "Select must leave Run in place")

  active="descent"
  lastPos=nil
  tick(20)
  walk("y", "+", 88)
  active=nil
  press("a", "open floodgate", equals(0x57, 12))
  waitFor("floodgate opens", equals(0x56, 12))
  walk("y", "+", 118)
  goals(2)

  turn("left", 0)
  walk("x", "+", 211)
  turn("left", 48)
  walk("y", "-", 73)
  turn("left", 32)
  active="crossing"
  lastPos=nil
  tick(20)
  walk("x", "-", 181)
  active=nil
  goals(3)
  assert(read(0xa8) == 2 and read(0x56) == 12, "Expected mirror objective and open gate")

  walk("x", "-", 124)
  assert(read(0xd2) == 112, "The west turn should show TURN N")
  turn("right", 48)
  walk("y", "-", 37)
  assert(read(0xd2) == 120, "The landing should show TURN E")
  turn("right", 0)
  walk("x", "+", 145)
  turn("right", 16)
  walk("y", "+", 100)
  assert(read(0x73) > 0 and read(0x72) == 0, "Expected only a reflected drone")
  walk("y", "+", 116)
  turn("right", 31)
  press("b", "hit mirror drone", equals(0x6c, 1), 18)
  goals(7)

  turn("right", 48)
  walk("y", "-", 91)
  turn("left", 32)
  walk("x", "-", 118)
  press("a", "close shutter", equals(0x19, 3), 20)
  goals(23)

  turn("right", 0)
  walk("x", "+", 145)
  turn("left", 48)
  walk("y", "-", 25)
  turn("left", 32)
  walk("x", "-", 55)
  turn("left", 16)
  walk("y", "+", 55)
  assert(read(0xd2) == 48, "The approach outside the platform should show TO LIFT")
  walk("y", "+", 69)
  assert(read(0xd2) == 56, "The powered platform should show A RIDE")
  press("a", "lower lift", equals(0x48, 0))
  waitFor("aim at lift drone", equals(0x10, 1))
  waitFor("B FIRE prompt", equals(0xd2, 40))
  press("b", "hit lift drone", equals(0x0f, 1), 12)
  assert(read(0x48) == 0, "Firing must not reverse the lift")
  waitFor("lower lift dock", equals(3, 0))
  goals(31)
  press("a", "raise lift", equals(0x48, 5))
  waitFor("upper lift dock", equals(3, 40))

  turn("right", 48)
  walk("y", "-", 25)
  turn("right", 0)
  walk("x", "+", 142)
  turn("right", 16)
  walk("y", "+", 100)
  goals(63)
  assert(read(0xd9) > 0, "Exit must still be moving when the last lamp lights")
  waitFor("exit opens", equals(0xd9, 0))
  walk("y", "+", 121)
  assert(read(0xda) == 1, "Walking through the exit must finish the run")
  assert(read(0xd8) > 0, "The spillway must drain after the gate opens")
  press("start", "reset the run", equals(1, 28), 20)
  goals(0)
  assert(read(0xa8) == 1 and read(0xd8) == 0, "Reset must restore the first objective and water")
end)

emu.addEventCallback(function()
  emu.setInput(input, 0)
end, emu.eventType.inputPolled)

local finished = false
emu.addEventCallback(function()
  if finished then return end
  frames = frames + 1
  local ok, err = coroutine.resume(route)
  if not ok then
    print("ROUTE|FAIL|" .. tostring(err))
    finished = true
    emu.stop(2)
  elseif coroutine.status(route) == "dead" then
    print(string.format("ROUTE|PASS|six goals, exit, and reset in %d frames", frames))
    finished = true
    emu.stop(0)
  end
end, emu.eventType.endFrame)
