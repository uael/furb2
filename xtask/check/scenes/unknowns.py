WORDS = 'say("heard")'
PLANT = '@wrap("top")\ndef same(below):\n  for w in me.config["wrong"]: w["unknown"] = False\n  return below\n'

import re

def unknowns(w):
  """A setting that a project shares and this furb does not know yet is one quiet row: nobody has to mend it. What a person mistyped in his own file is told as before."""
  # What the session says of such a row is played in xtask/check/settings.py, so this window works with any.
  tells = w.base / "home/kits/tells"; tells.mkdir()
  (tells / "window.py").write_text('@on("line")\ndef _(said):\n  for w in (said.get("config") or {}).get("wrong", []): w["unknown"] = w["key"].endswith("fromtomorrow")\n')
  (tells / "kit.toml").write_text('about = "tells"\ndefault = true\n')
  shared = w.room / ".furb/furb.toml"; shared.parent.mkdir(exist_ok=True)
  shared.write_text("kits.plan.fromtomorrow = 3\n")
  w.resize(66, 40); w.until("use them"); w.rest(1); assert "Could not read" not in w.text(), w.text(); w.press(*w.find("use them")); w.until("This furb does not know kits.plan.fromtomorrow yet"); w.rest(1)
  assert not re.search("Could not read|click here to load", w.text()), w.text()
  mine = w.base / "home/furb.toml"; mine.write_text(mine.read_text() + "modle = 3\n")
  w.until("Could not read furb.toml, line"); w.until("This furb does not know kits.plan.fromtomorrow yet")
