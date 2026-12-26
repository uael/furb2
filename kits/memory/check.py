"""The laws of the kit memory, each with its planted fault"""
from kit import prove

FILES = {"AGENTS.md": "Root rule @more.md", "more.md": "Imported rule", "CLAUDE.md": "@AGENTS.md", "deep/AGENTS.md": "Deep rule", "deep/er/AGENTS.md": "Deeper rule", "deep/er/a.txt": "one\ntwo\n"}

def begins(w):
  """The rules of the folder stand at the start with what they import, each once, and those below by name"""
  past = w.past("first")
  assert past.count("Root rule") == past.count("Imported rule") == 1 and "Deep rule" not in past and "too: deep, deep/er" in past, past

def whole(w):
  """Each file comes once and whole, also when they are long and somebody speaks at the birth"""
  for name in "AGENTS.md", "CLAUDE.md": w.put(name, f"{name} says\n" * 2400 + f"The end of {name}")
  w.born()
  w.say("Hello")
  w.end(w.last("look"))
  w.settle()
  assert w.past().count("The end of AGENTS.md") == w.past().count("The end of CLAUDE.md") == 1 and "The first and last" not in w.past() and "already" not in w.past(), len(w.past())

def holds(w):
  """The first write in a folder waits with its program until the agent has read the rules of the nearest one, then it goes by itself, and a stop ends it"""
  got, there = w.go("await write('deep/er/b.txt', 'x')\nprint('written', 'now')"), w.folder / "deep/er/b.txt"
  assert "Deeper rule" in got and "Deep rule" not in got and "goes by itself" in got and not there.exists() and w.replies(), got
  w.go("later = 1")
  assert there.exists() and "written now" in w.past(), w.past()
  w.go("await write('deep/c.txt', 'x')")
  [id] = [id for id in w.state["held"]]
  w.go(f"stop({id!r})")
  assert "Deep rule" in w.past() and not (w.folder / "deep/c.txt").exists() and not w.state["held"], w.past()

def knows(w):
  """A write waits for no rules that the agent has read"""
  w.go("await read('deep/er/AGENTS.md', span())")
  w.go("await write('deep/er/b.txt', 'x')")
  assert (w.folder / "deep/er/b.txt").exists() and w.past().count("Deeper rule") == 1, w.past()

def stays(w):
  """After a compact the rules stand there once and as they are now, also of a folder where the agent wrote and where it works"""
  holds(w)
  w.put("AGENTS.md", "New rule")
  for step in "forget()", f"me.cwd = {str(w.folder / 'deep/er')!r}\nforget()":
    w.go(step)
    past = w.past()
    assert "New rule" in past and "Root rule" not in past and past.count("Deeper rule") == 1, past

def changes(w):
  """What others change in a file that the agent read comes with the next word, and its own change does not"""
  w.go("t = await read('deep/er/a.txt', span())")
  assert "It changed" not in w.go("@Hello")
  w.put("deep/er/a.txt", "one\n2\n")
  got = w.go("@Go on")
  assert "+2" in got and "+one" not in got, got
  w.go(f"me.cwd = {str(w.folder / 'deep')!r}\nt = await read('er/a.txt')\nawait write(t.replace('2', '3'))")
  w.go("later = 1")
  assert (w.folder / "deep/er/a.txt").read_text() == "one\n3\n"
  assert "It changed" not in w.go("@And now"), w.past()
  w.put("home/notes.md", "one\n")  # one file by two names
  w.go(f"t = await read({str(w.folder / 'home/notes.md')!r}, span())\nawait write((await read('~/notes.md')).replace('one', 'two'))")
  assert "It changed" not in w.go("@Hello again"), w.past()

def few(w):
  """What a turn shows of changes has 4,000 letters, the smallest first, and names the rest"""
  for n in range(50): w.put(f"many/{n}.txt", "one\n")
  w.go("await asyncio.gather(*[read(f'many/{n}.txt', span()) for n in range(50)])")
  for n in range(50): w.put(f"many/{n}.txt", f"{n} is new\n" * (300 if n == 7 else 20))
  got = w.go("@Hello")
  assert 2000 < len(got) < 6000 and "8 is new" in got and "7 is new\n+7 is new" not in got and "many/7.txt" in got.partition("Changed too")[2], (len(got), got[-900:])
  assert "is new" not in w.go("@Go on")

def cut(w):
  """Of a file that the agent has no more before it after a cut no change is told"""
  w.go("t = await read('deep/er/a.txt', span())")
  w.go("forget()")
  w.put("deep/er/a.txt", "one\n2\n")
  assert "+2" not in w.go("@Hello"), w.past()

def late(w):
  """A look that began before the agent wrote tells its own change to nobody"""
  w.put("a.txt", "one\ntwo\n")
  w.go("t = await read('a.txt', span())")
  w.say("Hello")
  w.step("run", "# @ada\nawait write(t.replace('one', '1'))")
  w.end(w.last("write"))
  w.settle()
  assert (w.folder / "a.txt").read_text() == "1\ntwo\n" and "It changed" not in w.past(), w.past()

def soon(w):
  """While the agent works a rule that somebody changed or took away is told within a minute"""
  w.go("await bash('true')")
  w.put("more.md", "Other rule")
  assert "Other rule" not in w.go("await bash('true')")
  w.now += 61
  got = w.go("await bash('true')")
  assert "+Other rule" in got, got
  (w.folder / "AGENTS.md").unlink()
  w.now += 61
  assert "holds no more" in w.go("await bash('true')"), w.past()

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
  w.put("more.md", "Fourth rule")
  w.say("One")
  w.say("Two")
  w.settle()
  w.put("more.md", "Fifth rule")
  w.say("Three")
  old = w.last("look")
  got, _ = w.do_look(old, *w.open[old][1:])
  w.put("more.md", "Sixth rule")
  w.say("Four")
  if w.last("look") != old: w.end(w.last("look"))
  w.end(old, got)
  w.settle()
  assert [w.past().count(f"{one} rule") for one in ("+Fourth", "+Fifth", "+Sixth", "-Sixth")] == [1, 1, 1, 0] and w.past().count("+Third rule") == 1, w.past()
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
  knows: ("0 if known else", ""),
  few: ("if room < 0:", "if 0:"),
  cut: ("if one[1] in there}", "}"),
  late: ("if me.files.get(path) is had[path]", "if 1"),
  soon: ("me.checked > 60", "me.checked > 6000"),
  away: ("away > 3600", "away > 36000"),
  begins: ("if not text or text in seen", "if not text"),
  holds: ("    pause(a.id)\n", ""),
  stays: ("*wrote, *rules]", "*rules]"),
  changes: [("path := _full(value[0])", "path := value[0]"), ('re.sub("^~(?=/)", me.places[0], path)', "path")],
  beside: ("if value[2:]", "if 0"),
  rule: ("async with _one:", "if 1:"),
  waits: ('running[own := f"first memory{next(_count)}"] =', '_, own ='),
}, files=FILES)
