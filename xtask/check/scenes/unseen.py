WORDS = """said = [t for w, t in history if w[0] == "@"]
if said and "make" in said[-1]:
  await talk("ann", begin={"model": me.model, "given": {"by": me.name}, "source": "", "row": 0})
  say("She is here")
elif said and "choose" in said[-1]: say("I took " + await ask(str, "Which color?", to="@people"))
else: say(f"{me.name} answers again")"""
KITS = "the mark of an agent that spoke, and the tab, are of bookmark"
PLANT = '@on("drawn")\ndef _(*_): state("spoke").seen = {"main": 9e12}\n'

def unseen(w):
  """An agent that said something to him while he looked at another one bears a mark until he goes there. The tab of his terminal names the session, and how many questions wait."""
  w.resize(140, 44); w.until("to main +script"); w.type("make\r"); w.until("(?m)^ +She is here"); w.rest(1); assert "◆" not in w.text(), w.text()
  w.until("ann +idle"); w.press(*w.find("ann +idle")); w.until("to ann +script"); w.type("@main hello\r"); w.until("◆ main"); w.shown("unseen")
  w.press(*w.find("◆ main")); w.until("(?m)^ +main answers again"); w.rest(0.5); assert "◆" not in w.text(), w.text()
  assert w.screen.title == w.room.name, w.screen.title
  w.type("choose one\r"); w.until("┃ Which color"); w.press(*w.find("┃ Which color")); w.until("enter answer"); w.rest(1); assert w.screen.title == f"(1) {w.room.name}", w.screen.title
  w.type("red\r"); w.until("I took red"); w.rest(1); assert w.screen.title == w.room.name, w.screen.title
