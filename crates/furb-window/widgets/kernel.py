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

def plain(x, odd, at=()):
  """That value as JSON can hold it. What a kit shows or keeps besides stands there as its text, and in odd with the names that lead to it, so it ends no window and people read whose it is."""
  if x is None or isinstance(x, (str, int)) or isinstance(x, float) and abs(x) < float("inf"): return x
  if len(at) < 99 and isinstance(x, dict): return {str(k): plain(v, odd, (*at, str(k))) for k, v in x.items()}
  if len(at) < 99 and isinstance(x, (list, tuple)): return [plain(one, odd, (*at, "")) for one in x]
  odd.append(f"a kit shows or keeps what no window can hold, {'.'.join(filter(None, at[:9]))}: {type(x).__name__} {repr(x)[:80]}")
  return repr(x)[:80]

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
  said = {"calls": [[*call, None, None][:3] for call in furb.out], "waits": tree, "clock": min(clocks, default=None)}
  try: text = json.dumps(said, allow_nan=False)
  except (TypeError, ValueError, RecursionError):
    said = plain(said, odd := [])
    if odd and "what no window can hold" not in str(furb.notices): furb.notice(odd[0], "bad"); said["clock"] = loop.now  # the frame that names it comes at once
    text = json.dumps(said)
  furb.out.clear()
  return text.encode()
