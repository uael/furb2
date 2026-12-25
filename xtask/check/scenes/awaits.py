WORDS = 'say("heard")'
PLANT = '@on("drawn")\ndef lost(*_): state("draft").text = ""\n'

def awaits(w):
  """A window that began anew while the files of furb were away for a moment, as while a pull moved them, left the person in the shell with `No such file or directory`. It waits for them, says so, and has his draft."""
  import shutil, sys
  root, own = sys.modules["__main__"].ROOT, w.base / "own"
  for part in ("crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-client/widgets", "kits"): shutil.copytree(root / part, own / part)
  w.until("to main +script"); w.type("half a thought"); w.until("half a thought"); w.rest(1); w.kill()
  widgets = own / "crates/furb-client/widgets"; away = widgets.rename(own / "away")
  w.env = {**w.env, "FURB_ROOT": str(own)}; w.open()
  w.until("Waiting up to a minute for the files of furb"); away.rename(widgets)
  w.until("to main +script"); w.rest(1); w.type(" and more"); w.until("half a thought and more")  # the page of before stands there too
