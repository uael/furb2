# The kernel of a window. It stands after crates/furb-agent/interpreter/kernel.py, whose loop, library and seal serve here too. A window hears the events of
# one moment in one step, and gives back what the person does and the tree of widgets that he sees. It names no widget.

def close(): pass  # what an agent must not call is refused in its own names, and a window has none

def begin(engine, kits, space):
  global furb
  furb = sys.modules["window"] = types.ModuleType("window")
  furb.loop, furb.blame = loop, lambda kit: _furb.library("@" + kit)  # the host asks no more than whose widget runs, for the case that it must cut it
  exec(compile(engine, "window", "exec"), furb.__dict__)
  asyncio._set_running_loop(loop)
  for one in kits: furb.load(*one)
  asyncio._set_running_loop(None)

def step(data):
  loop.now, loop.row, events = json.loads(data); loop.runs = ""
  asyncio._set_running_loop(loop)
  furb.me.now, furb.me.due, furb.me.acting = loop.now, None, False
  loop.drain()  # what time alone brings comes with no event, and a timer that waits for one asks for the next step at once
  for event in events:
    furb.receive(*event)
    loop.drain()
  tree = furb.draw()
  asyncio._set_running_loop(None)
  clocks = [t for t in (furb.me.due, loop.timers[0][0] if loop.timers else None) if t is not None]
  text = json.dumps({"calls": [[*call, None, None][:3] for call in furb.out], "waits": tree, "clock": min(clocks, default=None)})
  furb.out.clear()
  return text.encode()
