import re, time

WORDS = 'say("heard")'
KIT = """drew = []
@wrap("foot")
def _(foot):
  due, me.due = me.due, None
  again(0)
  drew[:] = [t for t in drew if me.now - t < 5] + [me.now] * (me.due - me.now < 0.5)
  me.due = min(due or 1e300, me.due)
  return text(f"FRAMES {len(drew)};")
"""
PLANT = '@wrap("notices")\ndef raw(below): return None\n'

def spins(w):
  """A widget that asks at each frame for the next one, with nothing new in it, took half a core for ever, and no word named it. Its frames of the last 10 s were counted, so it had 40 at once again every 10 s."""
  w.until("to main +script")
  kit = w.base / "home/kits/eager"; kit.mkdir(parents=True)
  (kit / "window.py").write_text(KIT); (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  w.until(r"eager\s+asks\s+all\s+the\s+time"); w.until("FRAMES 0;")
  late = time.monotonic() + 14
  while time.monotonic() < late: w.read(0.2); "FRAMES 0;" in w.text() or w.rest(0.3); assert int(re.search(r"FRAMES (\d+);", w.text())[1]) < 20, "it draws at each frame again after some seconds:\n" + w.text()
  w.type("my draft"); w.until("┃ +my draft")
