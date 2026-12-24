import subprocess, sys
WORDS = """said = [text for who, text in history if who[0] == "@"]
if said[-1][:4] == "make": await talk("kid", begin={"model": me.model, "given": {"by": me.name}, "source": "", "row": 0})
say(f"{me.name} heard {len(said)}.")"""
PLANT = 'send_ = send\ndef send(**said):\n  if "choose" not in said: send_(**said)\nimport sys\n@wrap("says")\ndef _(said): said["to"] = said.get("to") or "main"; return said\n@wrap("top")\ndef raw(top): return top\n'
BARE = True

def chooses(w):
  """Who he spoke to last hears a word that names nobody, such as that of `furb say`, in whichever of his windows he said it."""
  main = sys.modules["__main__"]
  w.until("to main +script"); w.type("make a kid\r"); w.until("main heard 1"); w.rest(1); w.type("@kid\r"); w.until("← kid"); w.type("one\r"); w.until("kid heard 1")
  two = type(w)(w.base); two.until("to kid +script"); two.rest(1); two.type("\x1b"); two.until("to main +script"); two.type("two\r"); two.until("main heard 2"); w.type("three\r"); w.until("kid heard 2"); w.rest(0.5)
  got = subprocess.run([str(main.FURB), "say", "/run 40 + 2"], cwd=w.room, env={**main.around(w.base), "FURB_ROOT": str(main.ROOT)}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
  two.kill(); assert "went to kid" in got.stderr, f"furb say after a word to kid gives {got}"
