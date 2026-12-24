WORDS = 'say("heard")'
KIT = """drew = []
@wrap("foot")
def _(foot):
  again(0)
  drew[:] = [t for t in drew if me.now - t < 5] + [me.now]
  return text(f"FRAMES {len(drew)};")
"""
PLANT = '@wrap("notices")\ndef raw(below): return None\n'

def spins(w):
  """A widget that asks at each frame for the next one, with nothing new in it, took half a core for ever, and no word named it."""
  w.until("to main +script")
  kit = w.base / "home/kits/eager"; kit.mkdir(parents=True)
  (kit / "window.py").write_text(KIT); (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  w.until(r"eager\s+asks\s+all\s+the\s+time"); w.until(r"FRAMES \d;"); w.type("my draft"); w.until("┃ +my draft")
