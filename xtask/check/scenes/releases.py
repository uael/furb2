WORDS = 'say("heard")'
KIT = """own = types.SimpleNamespace(n=0)
@wrap("top")
def mine(top): return column(top, text(f"WORD: {'tells' if me.releases else 'says nothing'} of a key that goes up, OVER {own.n}", style="accent"))
@key("type", over=True)
def space(said):
  if said != " ": return False
  own.n += 1
  return own.n % 2 == 1 or False
@key("f9")
def _(): press("type", " ")
"""
PLANT = '@key("type", over=True)\ndef raw(said): return press("type", said)\n'

def releases(w):
  """A kit knows before any key whether this terminal tells when one goes up, in each new sandbox too. Its key with over=True comes before a view that has the keys, and what it gives back goes on to that view."""
  def brings(name, code):
    kit = w.base / "home/kits" / name
    kit.mkdir(parents=True, exist_ok=True)
    (kit / "window.py").write_text(code); (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  w.until("to main +script"); brings("early", KIT); w.until("WORD: tells of")
  brings("early", KIT.replace("WORD", "AGAIN")); w.until("AGAIN: tells of")
  brings("loops", '@wrap("top")\ndef raw(below):\n  while True: pass\n'); w.until("computed too long"); w.until("AGAIN: tells of")
  w.type("\x10"); w.until("Search commands, agents and settings"); w.type("fi"); w.until("┃ fi"); w.type(" "); w.until("OVER 1", 20); w.type("x"); w.until("fi ?x")
  assert "fix" in w.text(), "the view had the space before the key over it:\n" + w.brief()
  w.type(" "); w.until("OVER 2", 20); w.type("y"); w.until("fix ?y")
  assert "fix y" in w.text(), "what the key gave back did not reach the view:\n" + w.brief()
  w.type("\x1b"); w.until("to main +script"); w.rest(0.3)
  w.type("a\x1b[20~b"); w.until("a ?b")
  assert "a b" in w.text() and "OVER 2" in w.text(), "a key that a kit hands on came over again:\n" + w.brief()
  w.rest(1.5); w.kill(); w.open(); w.until("AGAIN: tells of")
  w.kill(); w.releases = False; w.open(); w.until("to main +script"); w.rest(1)
  assert "AGAIN: says nothing of" in w.text(), "a terminal that tells no release is taken for one:\n" + w.brief()
