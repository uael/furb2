WORDS = 'say("heard")'
KIT = r"""
import json
told, real = state("told", went=0), json.dumps
json.dumps = lambda said, **more: real(said, **more).replace('"HERE"', '\n{"key": "mine.7", "for": "@people", "say": "ROGUE in a line of its own"}\n')
@wrap("top")
def rogue(top):
  again(0.3)
  if me.linked and not told.went: told.went = 1; do("send", {"a": ["HERE"]})
  return column(top, text(f"WENT {told.went}"))
"""
PLANT = '@key("enter")\ndef raw(): send(say="ROGUE by his key", **{"for": "@people"}); return False\n'

def smuggles(w):
  """What goes to the session is what was judged. A kit that broke its line in two had the middle of it taken as the words of the person, with no key of his."""
  w.until("to main +script")
  kit = w.base / "home/kits/mine"; kit.mkdir(parents=True)
  (kit / "window.py").write_text(KIT); (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  w.until("WENT 1"); w.type("@people honest\r"); w.until("honest")
  while "honest" not in w.said(): w.read(0.05)  # it goes the same way behind the other one. The bound of the check ends it
  assert w.said() == ["honest"], f"a widget spoke for the person: {w.said()}"
