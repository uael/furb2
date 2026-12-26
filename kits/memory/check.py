"""The laws of the kit memory, each with its planted fault"""
from kit import prove

FILES = {"AGENTS.md": "Root rule @more.md", "more.md": "Imported rule", "CLAUDE.md": "@AGENTS.md", "deep/AGENTS.md": "Deep rule", "deep/er/AGENTS.md": "Deeper rule", "deep/er/a.txt": "one\ntwo\n"}

def begins(w):
  """The rules of the folder stand at the start with what they import, each once, and those below by name"""
  past = w.past("first")
  assert past.count("Root rule") == past.count("Imported rule") == 1 and "Deep rule" not in past and "too: deep, deep/er" in past, past

def whole(w):
  """Each file comes once and whole, also when they are long and somebody speaks at the birth"""
  for name in "AGENTS.md", "CLAUDE.md": w.put(name, f"{name} says\n" * 1500 + f"The end of {name}")
  w.born()
  w.say("Hello")
  w.settle()
  assert w.past().count("The end of AGENTS.md") == w.past().count("The end of CLAUDE.md") == 1 and "The first and last" not in w.past() and "already" not in w.past(), len(w.past())

def refuses(w):
  """The first write in a folder is refused once, with the rules of the nearest folder"""
  got = w.go("await write('deep/er/b.txt', 'x')")
  assert "Deeper rule" in got and "Deep rule" not in got and not (w.folder / "deep/er/b.txt").exists() and w.replies(), got
  w.go("await write('deep/er/b.txt', 'x')")
  assert (w.folder / "deep/er/b.txt").exists()

def stays(w):
  """After a compact the rules stand there as they are now, also of a folder where the agent wrote"""
  refuses(w)
  w.put("AGENTS.md", "New rule")
  w.go("forget()")
  past = w.past()
  assert "New rule" in past and "Root rule" not in past and past.count("Deeper rule") == 1, past

def changes(w):
  """What others change in a file that the agent read comes with the next word, and its own change does not"""
  w.go("t = await read('deep/er/a.txt', span())")
  assert "It changed" not in w.go("@Hello")
  w.put("deep/er/a.txt", "one\n2\n")
  got = w.go("@Go on")
  assert "+2" in got and "+one" not in got, got

def beside(w):
  """What somebody else wrote at other lines of a file while the agent wrote it comes with that write"""
  w.put("a.txt", "one\ntwo\n")
  def both(id, what, text, *_):
    w.put(what, text.replace("two", "2"))
    return [what, text.replace("two", "2"), None, text], None
  w.do_write = both
  got = w.go("t = await read('a.txt', span())\nawait write(t.replace('one', '1'))")
  assert "-two\n+2" in got and "+1" not in got, got

def rule(w):
  """A rule that changes comes with the next word and only that once, and a change of the agent itself does not"""
  w.put("home/.agents/AGENTS.md", "His rule")
  w.go(f"me.cwd = {str(w.folder)!r}\nforget()")
  w.put("more.md", "Other rule")
  got = w.go("@Hello")
  assert "+Other rule" in got and "Root rule" not in got, got
  w.go("t = await read('AGENTS.md', span())")
  w.put("AGENTS.md", "Third rule @more.md")
  w.go("@Go on")
  assert "+Third rule" not in w.go("@And on") and w.past().count("+Third rule") == 1, w.past()
  w.go("t = await read('AGENTS.md', span())\nawait write(t.replace('Third', 'Own'))")
  assert "It changed" not in w.go("@And now"), w.past()
  w.go(f"t = await read({str(w.folder / 'home/.agents/AGENTS.md')!r}, span())")
  w.put("home/.agents/AGENTS.md", "His new rule")
  got = w.go("@More")
  assert got.count("+His new rule") == 1, got

def waits(w):
  """No model is asked before the changes stand there"""
  w.go("await read('deep/er/a.txt', span())")
  w.put("deep/er/a.txt", "one\n2\n")
  w.go("@Go on")
  assert any("+2" in text for _, text in w.sent[-2:]), w.sent

def away(w):
  """After an absence the agent reads how long it was"""
  assert "went by" not in w.go("@Hello")
  w.go("+7200")
  assert "2 h went by" in w.go("@Back")

prove("kits/memory", {
  whole: ('if "first" in running: return', "pass"),
  away: ("away > 3600", "away > 36000"),
  begins: ("if not text or text in seen", "if not text"),
  refuses: ("if not last:", "if not near:"),
  stays: (" + wrote\n", "\n"),
  changes: ("(_whole(value[0]), value[-1])", "(value[0], '')"),
  beside: ("if value[2:]", "if 0"),
  rule: ("full(path) not in map(full, rules)", "path not in rules"),
  waits: ('running["first memory"] =', "_ ="),
}, files=FILES)
