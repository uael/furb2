import shutil

WORDS = """said = [t for w, t in history if w[0] == "@"]
if said and said[-1][:4] == "make":
  for name in ("ann", "ben"): await talk(name, begin={"model": me.model, "given": {"by": me.name}, "source": "", "row": 0})
  say("They are here")
else: say(f"{me.name} answers " + ("by another one" if me.model == "spare" else "again"))"""
PLANT = '@wrap("stuck")\ndef _(below): return None\n'

def stuck(w):
  """One cause that stops three agents stands once, with one press for all of them. No message shows a fault for it, each one waits, and all go on by themselves once the cause is gone, which one quiet line then says with what it was. Who sees no end of the cause takes another model by a press beside it."""
  shutil.copytree(w.base / "home/kits/script", spare := w.base / "home/kits/spare"); (spare / "kit.toml").write_text('about = "another model"\ndefault = true\n[provider]\nmodels = ["spare"]\nprogram = "script.py"\n')
  w.until("Describe a task, or ask anything"); w.kill(); w.daemon(); w.open(); w.resize(66, 55); w.until("Describe a task, or ask anything"); w.type("make\r"); w.until("(?m)^ +They are here"); w.rest(0.5)
  toml = w.base / "home/furb.toml"; on = toml.read_text(); toml.write_text(on.replace("kits.script.on = true", "kits.script.on = false")); w.rest(1.5)
  w.type("hello main\r"); w.until("(?s)main cannot go on +try again.*no kit that")
  w.type("@ann hello ann\r"); w.type("@ben hello ben\r"); w.until("3 agents cannot go on +try again"); w.rest(0.5)
  assert w.text().count("no kit that is on") == 1 and "needs a person" not in w.text(), w.text()
  assert w.find("queued( ✕)? +\\d\\d:\\d\\d"), "his message does not say that it waits: " + w.text()
  w.press(*w.find("try again")); w.rest(1.5); w.until("3 agents cannot go on +try again"); assert "needs a person" not in w.text(), w.text()
  toml.write_text(on); w.until("main answers again"); w.until(r"(?s)\w+, \w+ and \w+ work again\s+after \d+s\.\s+What\s+was\s+wrong: +no[\s▐]+kit"); w.rest(1); assert "cannot go on" not in w.text() and "needs a person" not in w.text(), w.text()
  toml.write_text(on.replace("kits.script.on = true", "kits.script.on = false")); w.rest(1.5); w.type("hello once more\r"); w.until("main cannot go on +try again +change the model"); w.shown("offers")
  w.press(*w.find("change the model")); w.until("spare"); w.shown("models"); w.type("spare\r"); w.until("to main +spare"); w.until("main answers by another one"); w.rest(1); w.shown("goes_on"); assert "cannot go on" not in w.text(), w.text()
