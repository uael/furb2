# The kernel of a window. It stands after guest/kernel.py, whose loop, library and seal serve here too. A window hears the events of
# one moment in one step, and gives back what the person does and the tree of parts that he sees. It names no part.

def begin(engine, kits, space):
  global furb
  furb = sys.modules["window"] = types.ModuleType("window")
  furb.loop, furb.blame = loop, lambda kit: _furb.library("@" + kit)  # the host asks no more than whose part runs, for the case that it must cut it
  exec(compile(engine, "window", "exec"), furb.__dict__)
  for name, code in kits: furb.load(name, code)

def step(data):
  loop.now, loop.row, events = json.loads(data); loop.runs = ""
  asyncio._set_running_loop(loop)
  furb.me.now, furb.me.due = loop.now, None
  for event in events:
    furb.hear(*event)
    loop.drain()
  tree = furb.draw()
  asyncio._set_running_loop(None)
  clocks = [t for t in (furb.me.due, loop.timers[0][0] if loop.timers else None) if t is not None]
  text = json.dumps({"acts": [[*act, None, None][:3] for act in furb.out], "waits": tree, "clock": min(clocks, default=None)})
  furb.out.clear()
  return text.encode()
