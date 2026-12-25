import shutil, sys
WORDS = 'say("heard")'
PLANT = '@wrap("screen")\ndef raw(below): return text("nothing") if "my draft" in str(below) and me.now - me.began < 60 and "does not run" in str(notices) else below\n'

def yields(w):
  """A widget of furb itself that never ends, saved while a window stands open, ended that window and left its person in the shell."""
  main = sys.modules["__main__"]; root = w.base / "tree"
  for part in "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-client/widgets", "kits": shutil.copytree(main.ROOT / part, root / part, ignore=shutil.ignore_patterns("__pycache__"))
  w.kill(); w = main.Window(w.base, env={"FURB_ROOT": str(root)})
  try:
    w.until("to main +script"); w.type("my draft"); w.until("┃ my draft"); w.rest(1)
    at = root / "crates/furb-client/widgets/widgets.py"; right = at.read_text()
    at.write_text(right + '\n@wrap("foot")\ndef _(foot):\n  while True: pass\n')
    w.until(r"what\s+is\s+newer\s+does\s+not\s+run"); w.until("┃ my draft")
    at.write_text(right + '\n@wrap("foot")\ndef _(foot): return text("MENDED")\n'); w.until("MENDED"); w.until("┃ my draft")
    at.write_text(right + '\n@wrap("foot")\ndef _(foot): return text("ARMED")\n@key("f9")\ndef _():\n  while True: pass\n'); w.until("ARMED"); w.type("\x1b[20~"); w.until("began again"); w.until("┃ my draft")
  finally: w.over()
