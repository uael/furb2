KITS = "the head of the list of agents is one of the kit agents"
WORDS = """said = [t for w, t in history if w[0] == "@"]
if said and "make" in said[-1]:
  for name in ("ann", "ben"): await talk(name, begin={"model": me.model, "given": {"by": me.name}, "source": "", "row": 0})
  say("They are here")
elif said and "choose" in said[-1]: say("I took " + str(await choose("Which color?", ["Red", "Blue"], best="Red")))
else: say(f"{me.name} answers again")"""
PLANT = '@wrap("needs_you")\ndef _(below, those): return []\n'

def needs(w):
  """The head of the agents says how many ask him something and how many cannot go on, so he sees it when their rows stand off the screen, and it goes once each was helped."""
  w.resize(140, 44); w.until("to main +script"); w.type("make\r"); w.until("(?m)^ +They are here"); w.rest(0.5)
  w.type("@ann choose one\r"); w.until("Agents.* 1 asks you"); assert "cannot go on" not in w.text(), w.text()
  toml = w.base / "home/furb.toml"; on = toml.read_text(); toml.write_text(on.replace("kits.script.on = true", "kits.script.on = false")); w.rest(1.5)
  w.type("@ben hello ben\r"); w.until("Agents.* 2 need you")
  toml.write_text(on); w.until("ben answers again"); w.until("Agents.* 1 asks you")
