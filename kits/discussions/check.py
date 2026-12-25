"""What a person or an agent says at a line stays there for all, moves with the line, and is told to who did not hear it, until somebody ends it."""
import json
FILE = ".furb/discussions/discussions.jsonl"
PROGRAMS = ["say('see it', about='a.rs:2')", "print(await discussions())", "await discussions('a.rs', done=True)", "x = bash('make'); say('it runs', about=x.id)"]
COMMANDS = ["/discussions", "/discussions a.rs"]
LINES = {"/discussions src/log.rs:12": {"at": "src/log.rs:12"}, "/discussions done=yes src/log.rs": {"done": True, "at": "src/log.rs"}}
WORDS = {("discussions", "at"): ("a.rs", "a.rs")}
PLANTS = [
  ("a word joins a row that was cut", "|| echo >> {_FILE}", "|| true"),
  ("several lines are one", 'return max(0, int(found[2]) - int(found[1])) if found else 0', "return 0"),
  ("the end of one of a file ends those at its lines", "[one for one in stand if done and one[1] in (at, *wants)] or ", ""),
  ("a folder is told as a line that changed", "not in texts or not n: return last, not n", "not in texts or not n: return last, path in texts"),
  ("a word at a folder is lost", ' or ways and await _stands(ways, cut, 2 * (not mine))', ""),
  ("the first of several lines is another place", "  if not of and mine and n:", "  if False:"),
  ("it is told each time how to answer", "and not any(_THERE in t[1] for t in history + inbox)", ""),
  ("a discussion stays at its number while its line moves", "(k - n)", "(0)"),
  ("a line that changed is told as if it held", "if same else (last, False)", "if same else (last, True)"),
  ("the answer of an agent at the line that it changed begins another discussion", "if not of and mine:", "if False:"),
  ("who comes later does not read what was said", "if new and not mine", "if False"),
  ("the agent is asked before it read what was said there", "await _look(ways, 2 * (not mine))", "await _look(ways)"),
  ("what another agent says is kept twice", "if who[:1] == \"@\" and about", "if about"),
  ("words about no place are kept as a discussion", "  if not of and not here and not path: return", "  if False: return"),
  ("a discussion that ended goes on", "held.pop(one[\"of\"], None)", "pass"),
  ("a file of an agent that works by a whole path is another file", "root[0][1].strip() + \"/\"", "\"\""),
  ("an answer that comes early stands before what it answers", "for one in before: await one.wait()", "pass"),
  ("nothing to end is told as done", "if not those: raise", "if False: raise"),
]
CODE = "fn one() {\n  two();\n}\n"

def files(walk): return getattr(walk, "stands", {"a.rs": CODE})

def _open(w, kind): return [name for name, a in w.open.items() if a[0] == kind]
def _ends(w, root="/w", but=""):
  """The calls of the kit end, but for one, and what it adds stands in its file."""
  while those := [name for name, a in w.open.items() if FILE in str(a[2][:1]) and name != but]:
    for name in those:
      kind, _, words = w.open[name]
      if kind == "bash" and "cat >>" in words[0]:
        if f"tail -c 1 {FILE} 2> /dev/null | grep -q . || echo >> {FILE}; }} && cat" in words[0] and w.disk.get(FILE, "\n")[-1:] not in ("", "\n"): w.disk[FILE] += "\n"  # as sh does it, played by hand over a file that is missing, whole and cut
        w.disk[FILE] = w.disk.get(FILE, "") + words[1]
      w.give(name, w.good(kind, words) if kind == "files" else [0, root if words[0].startswith("pwd") else next((p for p in getattr(w, "there", ()) if f" {p};" in words[0]), "")])
def _does(w, code): w.give(_open(w, "reply")[-1], [code, 100]); _ends(w)
def _says(w, text, about, who="@ada"): w.step("message", who, "", about, text); _ends(w)
def _kept(w): return [json.loads(line) for line in w.disk.get(FILE, "").split("\n") if line]
def _read(w, name): return [text for of, text in w.furb.history + w.furb.inbox if of.startswith(name)]
def _begun(texts, Walk, *more):
  w = Walk(texts, ["discussions"]); w.stands = {"a.rs": CODE, **dict(more)}
  return w

def stays(texts, Walk):
  """A person asks at a line and the agent answers there: one discussion with both, and the agent was asked only once the discussion was read."""
  w = _begun(texts, Walk); w.step("message", "@ada", "", "a.rs:2", "why twice?")
  if _open(w, "reply"): return "the agent is asked before the discussion was read"
  _ends(w); _does(w, "say('for the lock', about='a.rs:2')")
  rows = _kept(w)
  if [(r["who"], r["said"], r["at"], r["line"]) for r in rows] != [("@ada", "why twice?", "a.rs:2", "two();"), (w.furb.me.name, "for the lock", "a.rs:2", "two();")]: return f"there is kept {rows}"
  if len({r["of"] for r in rows}) != 1: return f"one place has two discussions: {rows}"

def early(texts, Walk):
  """The agent answers while the word of the person is still on its way to the disk: his word stands before the answer all the same."""
  w = _begun(texts, Walk); w.step("message", "@ada", "", "a.rs:2", "why twice?")
  for name in _open(w, "files"): w.give(name, w.good("files", w.open[name][2]))
  late = next(name for name, a in w.open.items() if "cat >>" in str(a[2][:1]))
  w.give(_open(w, "reply")[0], ["say('for the lock', about='a.rs:2')", 100]); _ends(w, but=late); _ends(w)
  if (whose := [one["who"] for one in _kept(w)]) != ["@ada", w.furb.me.name]: return f"they stand in this order: {whose}"

def moves(texts, Walk):
  """The line moves and the discussion goes with it. The agent changes the line and answers where it was asked, and that is the same discussion, told as changed."""
  w = _begun(texts, Walk); _says(w, "why twice?", "a.rs:2"); w.stands = {"a.rs": "// a\n// b\n" + CODE}
  _does(w, "print(await discussions('a.rs'))"); told = "".join(_read(w, "from"))
  if "a.rs:4\n  > two();\n  @ada: why twice?" not in told: return f"after the line moved it reads {told}"
  _says(w, "still?", "a.rs:4"); w.stands = {"a.rs": CODE.replace("two()", "one()")}
  _does(w, "say('once now', about='a.rs:4')"); w.say(""); _does(w, "print(await discussions())"); told = _read(w, "from")[-1]
  if len({r["of"] for r in _kept(w)}) != 1: return f"one discussion became more: {_kept(w)}"
  if "a.rs:4, whose line changed since" not in told or f"{w.furb.me.name}: once now" not in told: return f"after the line changed it reads {told}"

def twins(texts, Walk):
  """Two lines are equal: the discussion goes with the one that is nearest to where it stood."""
  code = "two();\n// a\n// b\n// c\ntwo();\n"
  w = _begun(texts, Walk); w.stands = {"a.rs": code}; _says(w, "why again?", "a.rs:5"); w.stands = {"a.rs": "// new\n" + code}
  _does(w, "print(await discussions('a.rs'))"); told = _read(w, "from")[-1]
  if not told.startswith("a.rs:6\n"): return f"the discussion of line 5 stands at {told}"

def answers(texts, Walk):
  """The agent puts its lines above and answers at the number at which it was asked: that is no new discussion."""
  w = _begun(texts, Walk); _says(w, "say what it is for", "a.rs:2"); w.stands = {"a.rs": "// It locks.\n" + CODE}
  _does(w, "say('it stands above', about='a.rs:2')")
  if len({r["of"] for r in _kept(w)}) != 1: return f"the answer stands apart: {_kept(w)}"

def later(texts, Walk):
  """An agent that did not hear the beginning reads it with the next word there, and reads no more what it knows."""
  w = _begun(texts, Walk); w.disk[FILE] = json.dumps({"of": "x", "at": "a.rs:2", "line": "two();", "who": "@bob", "said": "it is slow", "time": 1, "agent": "other"}) + "\n{torn"
  _says(w, "see here", "a.rs:2")
  if [t for t in _read(w, "discussions") if t[:12] != "Answer there"] != ["What was said at a.rs:2 before:\n  @bob: it is slow"]: return f"it reads {_read(w, 'discussions')}"
  w.disk[FILE] = w.disk[FILE].replace("{torn", ""); _does(w, "say('I look')"); _says(w, "and here", "a.rs:2")
  if len(_read(w, "discussions")) != 2: return f"it reads again what it knows: {_read(w, 'discussions')}"

def torn(texts, Walk):
  """A full disk or a kill cut a row: the next word gets a row of its own."""
  w = _begun(texts, Walk); w.disk[FILE] = '{"of": "x", "at'; _says(w, "after it", "a.rs:2")
  if (got := w.disk[FILE].split("\n"))[0] != '{"of": "x", "at' or json.loads(got[1] if got[1:] else "{}").get("said") != "after it": return f"there stands {w.disk[FILE]}"

def others(texts, Walk):
  """What another agent says is kept by that one, words about no place are no discussion, and a call has its discussion."""
  w = _begun(texts, Walk); _says(w, "look", "a.rs:2", who="reader"); _says(w, "it is late", "the release"); _says(w, "gone", "b.rs:7")
  if _kept(w): return f"there is kept {_kept(w)}"
  _does(w, "say('I run it'); x = bash('make all')"); name = next(n for n in _open(w, "bash")); _says(w, "is it slow?", name)
  if [(r["at"], r["line"], r["call"]) for r in _kept(w)] != [(f"{w.furb.me.name} {name}", "make all", name)]: return f"at a call there is kept {_kept(w)}"

def over(texts, Walk):
  """An end takes the discussion away for all, a later word there begins one anew, and what is not there cannot end."""
  w = _begun(texts, Walk); _says(w, "why?", "a.rs:2"); _does(w, "print(await discussions('b.rs', done=True))")
  if "no discussion is open at b.rs. Open: a.rs:2" not in str(w.furb.history + w.furb.inbox): return f"it reads {w.furb.history[-3:]}"
  w.say(""); _does(w, "print(await discussions('a.rs:2', done=True)); print(await discussions())"); told = "".join(_read(w, "from"))
  if "Ended: a.rs:2" not in told or "No open discussions" not in told: return f"after the end it reads {told}"
  _says(w, "and now?", "a.rs:2"); w.say(""); _does(w, "print(await discussions('a.rs'))")
  if "@ada: and now?" not in _read(w, "from")[-1] or "why?" in _read(w, "from")[-1]: return f"after a new word it reads {_read(w, 'from')[-1]}"

def elsewhere(texts, Walk):
  """An agent that works in a folder below by its whole path speaks of the same file as a person who names it from the top."""
  w = _begun(texts, Walk, ("c/b.rs", CODE), ("/w/c/b.rs", CODE)); _says(w, "why?", "c/b.rs:2")
  _does(w, "me.cwd = '/w/c'\nsay('so', about='b.rs:2')")
  if len({r["of"] for r in _kept(w)}) != 1 or len(_kept(w)) != 2: return f"one file has two discussions: {_kept(w)}"

def spans(texts, Walk):
  """Several lines are one place that moves with its first line, and the agent reads once how it answers there. A folder and an image have a discussion too, and the end of one of a file leaves those at its lines."""
  w = _begun(texts, Walk); w.there = ["src", "door.png"]; _says(w, "why both?", "a.rs:2-9")
  if "Answer there: say(text, about='a.rs:2-9')" not in "".join(_read(w, "discussions")): return f"how it answers there is told as {_read(w, 'discussions')}"
  w.stands = {"a.rs": "// a\n" + CODE}; _does(w, "say('for the lock', about='a.rs:3')"); _says(w, "what is it?", "src/"); _says(w, "too dark", "door.png"); _says(w, "split it", "a.rs")
  if len(_read(w, "discussions")) != 1: return f"it is told again: {_read(w, 'discussions')}"
  if [(r["at"], r["line"]) for r in _kept(w)] != [("a.rs:2-4", "two();"), ("a.rs:3-5", "two();"), ("src", ""), ("door.png", ""), ("a.rs", "")] or len({r["of"] for r in _kept(w)}) != 4: return f"there is kept {_kept(w)}"
  w.say(""); _does(w, "print(await discussions('a.rs:5'))"); told = _read(w, "from")[-1]
  if not told.startswith("a.rs:3-5\n") or "split" in told: return f"at one of these lines it reads {told}"
  w.say(""); _does(w, "print(await discussions('a.rs', done=True))"); told = _read(w, "from")[-1]
  if told != "Ended: a.rs": return f"the end of what is said of a file is {told}"
  w.say(""); _does(w, "print(await discussions('src'))"); told = _read(w, "from")[-1]
  if "what is it?" not in told or "changed" in told: return f"of a folder it reads {told}"

SCENES = {"a row that was cut": torn, "several lines, a folder and an image": spans, "a word at a line": stays, "an answer before the word is kept": early, "a line that moves": moves, "two equal lines": twins, "an answer at the old number": answers, "who comes later": later, "what is no discussion": others, "a discussion that ends": over, "a folder below": elsewhere}

def hangs(w):
  """A person speaks at a line, the agent answers there, and both stand at the line, also once it moved. His next word goes there too, and an end takes the discussion away."""
  code = "fn one() {\n  twice();\n}\n"
  (w.room / "log.rs").write_text(code)
  w.until("to main +script"); w.type("/discussions\r"); w.until("No discussion is open"); w.type("\x1b"); w.until("to main +script")
  w.type("/discussions log.rs:2\r"); w.until("At log.rs:2"); w.type("why so?\r")
  w.until("(?s)Discussions +1.*log.rs:2.*twice\\(\\);.*why so\\?.*for the lock")
  (w.room / "log.rs").write_text("// a\n// b\n" + code); w.until("log.rs:4", 30)
  w.type("\r"); w.until("At log.rs:4"); w.type("and now?\r"); w.until("(?s)Discussions +1.*why so\\?.*and now\\?.*for the lock")
  w.type("d"); w.until("No discussion is open"); w.type("\x1b"); w.until("to main +script"); w.until("log.rs:4 .*✓ settled")

def rows(w):
  """All that was said at a line is one row in the talk, at the last comment. A click opens it, and once it is settled the row says so and unfolds in its place."""
  (w.room / "log.rs").write_text("fn one() {\n  twice();\n  twice();\n}\n")
  w.until("to main +script"); w.type("/discussions log.rs:2-3\r"); w.until("At log.rs:2-3"); w.type("why so?\r"); w.until("(?s)why so.*for the lock"); w.type("\x1b"); w.until("to main +script")
  w.until("▸ log.rs:2-3 +main +for the lock +2 comments"); assert "why so" not in w.text(), w.text()
  w.press(*w.find("log.rs:2-3")); w.until("(?s)Discussions +1.*why so"); w.type("d"); w.until("No discussion is open"); w.type("\x1b"); w.until("to main +script")
  w.until("▸ log.rs:2-3 .*2 comments +✓ settled"); assert "Ended" not in w.text() and "why so" not in w.text(), w.text()
  w.press(*w.find("log.rs:2-3")); w.until("(?s)▾ log.rs:2-3.*why so")

def typed(w):
  """An agent puts lines above while he types: his answer stays in its discussion, and a first word stands at the line that he named."""
  code = "fn one() {\n  twice();\n  thrice();\n}\n"
  (w.room / "log.rs").write_text(code); w.until("to main +script"); w.type("/discussions log.rs:2\r"); w.until("At log.rs:2"); w.type("why so?\r"); w.until("(?s)why so.*for the lock")
  w.type("\r"); w.until("At log.rs:2"); w.type("and n"); (w.room / "log.rs").write_text("// a\n// b\n" + code); w.until("[▾▸] log.rs:4", 30)
  w.type("ow?\r"); w.until("(?s)Discussions +1 .*why so\\?.*and now\\?")
  w.type("\x1b"); w.until("to main +script"); w.type("/discussions log.rs:5\r"); w.until("At log.rs:5"); w.type("and th"); w.rest(3); (w.room / "log.rs").write_text("// a\n// b\n// c\n" + code); w.until("[▾▸] log.rs:5", 30); w.rest(3)
  w.type("is?\r"); w.until("(?s)Discussions +2 .*log.rs:5.*log.rs:6.*thrice\\(\\);.*and this\\?")

_ANSWERS = "said = [t for t in history if t[0][:1] == '@' and ' about ' in t[0]]\nif said: say('for the ' + 'lock', about=said[-1][0].split(' about ')[1])"
WINDOWS = {"discussions_typed": (_ANSWERS, typed), "discussions_row": (_ANSWERS, rows), "discussions_hang": (_ANSWERS, hangs)}
WINDOW_PLANTS = {"discussions_typed": ("  t = next((one for one in those() if one.of == t.of), t)", "  t = t"), "discussions_hang": ('  return f"{path}:{now}" + f"-{now + more(last)}" * bool(more(last)), True', "  return last, True"), "discussions_row": ("  if i.key != group[-1].key: return None", "  if i.key != group[-1].key: return below")}
