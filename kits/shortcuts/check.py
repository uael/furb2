"""The keys of the window and what the input takes besides words, and /help shows what he needs most. A message that a person leaves for after the work comes once nothing runs, in his name, one at a time, and he can take it back."""
PROGRAMS = ["say('so')", "await bash('make')", "print('on')"]
COMMANDS = ["/queue then paint it", "/unqueue 1", "/unqueue now=yes 1"]
LINES = {"/queue then paint it": {"message": "then paint it"}, "/unqueue 1": {"id": 1}, "/unqueue now=yes 1": {"id": 1, "now": True}}
HIS = {"queue": "", "unqueue": "/queue some"}  # a person alone leaves a message for after the work, and only who wrote it takes it back
WORDS = {("unqueue", "id"): ("1", 1)}
WAKES = "/queue ", "/unqueue now="
PLANTS = [
  ("the agent reads the command during its work", "  inbox[:] = [t for t in inbox if t[0] != program.get()]", "  pass"),
  ("it comes in the middle of the work", '@on("rest")\ndef _gives', '@on("call", "rest")\ndef _gives'),
  ("it comes right after a stop", 'or _own["held"] or not room', "or not room"),
  ("it never comes after a stop", 'if kind == "reply": _holds(False)', "pass"),
  ("a copy says it too", 'if name != _own["of"]: _own', "if False: _own"),
  ("all come at once", '  receive("message", one["who"], "", "", one["text"])', '  for one in [one, *_own["those"]]: receive("message", one["who"], "", "", one["text"])'),
  ("somebody else takes it back", "if (p and p.who or me.name) != one", "if False and one"),
  ("one that was taken back comes", '_own["those"].remove(one)', "pass"),
  ("one that he sends now never comes", "start(_sends, one) if now else _shows()", "_shows()"),
  ("one that he sends now comes once more", '_own["those"].remove(one)\n  _unread()\n  start(', "_unread()\n  start("),
  ("what is over still shows", "old.cancel()", "pass"),
  ("an ask waits for it", "me.queued.by = None", "pass"),
  ("a message comes beside the words that took its place", "if x is not one]", "]"),
  ("one that waits again is seen by nobody", "_shows()\n\n@on(\"created\")", "pass\n\n@on(\"created\")"),
  ("an agent speaks as a person", "if not p or not p.who: raise", "if False: raise"),
]

def _open(w, kind): return [n for n, a in w.open.items() if a[0] == kind]
def _said(w): return [t[1] for t in w.furb.history + w.furb.inbox if t[0].startswith("@")]
def _tells(w): return [how for a in w.furb.calls.values() if a.what[0] == "ask" and a.what[1][0] == "@people" and a.what[1][3] and (how := a.what[1][3][0]).get("state") == "queue"]
def _reads(w): return "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
def _works(texts, Walk):
  w = Walk(texts, ["shortcuts"]); w.say(""); w.give(_open(w, "reply")[0], ["await bash('make')\nsay('done')", 100])
  return w

def laws(walk): walk.law(len(_tells(walk)) <= 1, "shortcuts", "more than one call tells what waits:", _tells(walk))

def after(texts, Walk):
  """Two that wait come once the work is done, the second one after what came of the first."""
  w = _works(texts, Walk); w.command("/queue paint it"); w.command("/queue then dry it")
  if "paint it" in _said(w): return "the agent read it while it worked"
  if [one["text"] for how in _tells(w) for one in how["those"]] != ["paint it", "then dry it"]: return f"a window reads {_tells(w)}"
  w.give(_open(w, "bash")[0], [0, "made"])
  if _said(w)[-1:] != ["paint it"] or not _open(w, "reply"): return f"after the work it read {_said(w)}, open is {w.open}"
  if (_tells(w) or [{}])[0].get("gave", {}).get("text") != "paint it": return f"no window reads what was given: {_tells(w)}"
  w.give(_open(w, "reply")[0], ["say('painted')", 100])
  if _said(w)[-2:] != ["paint it", "then dry it"]: return f"after the first it read {_said(w)}"
  if [one for how in _tells(w) for one in how["those"]]: return f"it still waits: {_tells(w)}"

def unread(texts, Walk):
  """What waits is in nothing that the agent reads during its work, nor that it was taken back."""
  w = _works(texts, Walk); w.command("/queue paint it"); w.command("/queue dry it"); w.command("/unqueue 1")
  if got := [t for t in w.furb.history + w.furb.inbox if "paint" in t[1] or "queue" in t[1]]: return f"during its work it reads {got}"
  w.give(_open(w, "bash")[0], [0, "made"])
  if "paint it" in _reads(w) or _said(w)[-1:] != ["dry it"]: return f"after its work it reads {_said(w)}"

def at_rest(texts, Walk):
  """Of an agent at rest it is an ordinary message."""
  w = Walk(texts, ["shortcuts"]); w.say(""); w.give(_open(w, "reply")[0], ["say('so')", 100]); w.command("/queue paint it")
  if _said(w)[-1:] != ["paint it"] or not _open(w, "reply"): return f"it read {_said(w)}, open is {w.open}"

def stopped(texts, Walk):
  """After a stop nothing comes by itself. It comes after what he says next."""
  w = _works(texts, Walk); w.command("/queue paint it"); w.step("stop", "room")
  if "paint it" in _said(w) or _open(w, "reply"): return f"it came right after a stop: {_said(w)}"
  if not _tells(w)[0]["held"]: return "no window can say why it waits"
  w.say(""); w.give(_open(w, "reply")[0], ["say('so')", 100])
  if _said(w)[-1:] != ["paint it"]: return f"after his next message it read {_said(w)}"

def taken(texts, Walk):
  """He takes one back and it never comes. Nobody else can, and what came is told as too late."""
  w = _works(texts, Walk); w.command("/queue paint it"); w.step("command", "@bob", "/unqueue 1")
  if "only @ada takes it back" not in _reads(w) or not _tells(w): return f"somebody else took it: {_reads(w)[-400:]}"
  w.command("/unqueue 1"); w.give(_open(w, "bash")[0], [0, "made"])
  if "paint it" in _said(w) or _tells(w): return f"it came: {_said(w)} {_tells(w)}"
  w.command("/unqueue 1")
  if "Too late" not in _reads(w): return f"it reads {_reads(w)[-400:]}"

def at_once(texts, Walk):
  """One that he sends now is read while the work goes on, and once. When the agent has it already nothing comes twice, and he is told."""
  w = _works(texts, Walk); w.command("/queue paint it"); w.command("/queue dry it"); w.command("/unqueue now=yes 1")
  if _said(w)[-1:] != ["paint it"] or not _open(w, "bash"): return f"while it works it read {_said(w)}, open is {w.open}"
  if [one["text"] for how in _tells(w) for one in how["those"]] != ["dry it"]: return f"a window reads {_tells(w)}"
  w.command("/unqueue now=yes 1")
  if "Too late" not in _reads(w): return f"it reads {_reads(w)[-400:]}"
  for _ in range(9):
    if name := next(iter(_open(w, "bash")), None): w.give(name, [0, "made"])
    elif name := next(iter(_open(w, "reply")), None): w.give(name, ["say('so')", 100])
  if _said(w).count("paint it") != 1 or _said(w)[-1:] != ["dry it"]: return f"after all it read {_said(w)}"

def copied(texts, Walk):
  """A copy says nothing that a person left to its source, and an agent leaves none in the name of a person."""
  w = _works(texts, Walk); w.command("/queue paint it"); w.copy(); w.say(""); w.give(_open(w, "reply")[0], ["queue('dry it')", 100])
  if "is of a person" not in _reads(w): return f"an agent left one: {_reads(w)[-400:]}"
  while _open(w, "reply"): w.give(_open(w, "reply")[0], ["say('so')", 100])
  if "paint it" in _said(w)[1:] or _tells(w): return f"the copy read {_said(w)}"

def rewound(texts, Walk):
  """He goes back to before a message that had waited: it is his to say anew, and never comes beside his new words. One that he did not go back to waits again, and he sees it."""
  for said, want in ("paint it", []), ("some other words", ["paint it"]):
    w = _works(texts, Walk); w.command("/queue paint  it"); one = [*w.furb.me.followups["those"]]; w.give(_open(w, "bash")[0], [0, "made"]); row = w.rows
    w.furb.me.followups["those"] = one; w.open.clear(); w.step("back", row, "script", [], {"to": row, "said": said})  # the memory of that moment
    if (got := [" ".join(one["text"].split()) for how in _tells(w) for one in how["those"]]) != want: return f"back before {said!r} a window reads that {got} wait"

SCENES = {"he goes back to before it": rewound, "two that wait": after, "an agent at rest": at_rest, "a stop": stopped, "one that he takes back": taken, "one that he sends now": at_once, "nothing of it during the work": unread, "a copy": copied}

def waits(w):
  """alt+enter leaves a message for after the work: it stands above the input, also after a kill, a press sends one now, the arrow up takes one back, and the other comes once the work is done."""
  go = w.base / "room/go"
  w.until("to main +script"); w.type("begin\r"); w.until("Running 1 command")
  w.type("oil the hinge\x1b\r"); w.until("queued +oil the hinge.*send now"); w.press(*w.find("send now")); w.until(r"(?s)\A(?!.*queued +oil)"); w.until("(?m)^\\W+oil the hinge"); assert w.text().count("oil the hinge") == 1, w.text()
  w.type("paint the door @main\x1b\r"); w.until("(?m)^ *queued +paint the door ◇main")
  w.type("dry the wall\x1b\r"); w.until("(?m)^ *queued +dry the wall"); assert "/queue" not in w.text(), w.text()
  w.rest(1.5); w.kill(); w.open(); w.until("(?s)queued +paint the door.*queued +dry the wall")
  w.type("\x1b[A"); w.until(r"(?s)\A(?!.*queued +dry the wall)"); w.until("(?m)^\\W*dry the wall"); assert "queued  paint the door" in w.text(), w.text()
  w.type("\x03"); go.touch(); w.until("(?m)^ +All is said"); w.until("(?m)^\\W+paint the door"); w.until(r"(?s)\A(?!.*queued)"); assert "dry the wall" not in w.text(), w.text()

def runs_line(w):
  """`!` before a command runs it in the folder at once: its words stand in the talk, the foot says so before, the arrow up brings it back, a word of the shell opens no list, and the agent knows what it gave."""
  w.until("to main +script"); w.type("go\r"); w.until("It is here"); w.until("Done")
  w.type("!echo $HO"); w.until("enter run it"); w.rest(0.5); assert "no match" not in w.text() and "@ files" not in w.text(), w.text()
  w.type("\x15!cat a-file.txt; echo gave $((40 + 2))\r"); w.until("(?m)^\\W+inside of it"); w.until("gave 42"); w.until("(?m)┃ !cat a-file.txt; echo gave"); assert "await bash" not in w.text(), w.text(); w.shown("ran"); w.rest(1)
  w.type("\x1b[A"); w.until("┃ !cat a-file.txt"); w.type("\x03"); w.until("Message main")
  w.type("!echo gave $((40 + 3)) $HO"); w.rest(1); w.type("\r"); w.until("gave 43"); assert "home-made" not in w.text(), w.text()  # a skill fits these letters, and enter runs the line all the same
  w.type("!exit 3\r"); w.until("exit 3")
  w.type("what came?\r"); w.until("It read gave 42")

def runs_long(w):
  """What a command behind `!` writes stands below his line while it runs, with a loader and its time, and after a stop too. Once it ended its output stands there alone, with no head that says the command again."""
  w.resize(90, 40); w.until("to main +script"); w.type("!for i in $(seq 40); do echo page $i; sleep 0.4; done\r")
  w.until("(?m)^\\W+page 3$"); w.until("[\u2800-\u28ff]"); w.until("Working"); w.shown("runs")
  w.type("\x1b\x1b"); w.until("stopped"); w.until("(?m)^\\W+page 3$"); w.shown("stopped")
  w.type("!for i in $(seq 13); do echo row $i; sleep 0.1; done; echo it is all printed now, and no word of the line above is cut\r")
  w.until("(?m)^\\W+it is all printed now, and no word"); w.until(r"(?s)\A(?!.*Working)"); w.shown("ended"); assert "$ for" not in w.text() and "lines\n" not in w.text().replace(" ", ""), w.text()

def takes_points(w):
  """/quote lists the points of the last answer. Those that he ticks by a key or a press come into his message as quotes, with the caret below the first, and the agent gets each reply with its point."""
  w.resize(80, 40); w.until("to main +script"); w.type("go\r"); w.until("The last word"); w.until("Done")
  w.type("a draft"); w.rest(0.3); w.type("\x15/quote\r"); w.until(r"\[ \] Paint the door red"); w.until(r"\[ \] Oil the hinge"); assert "x = 1" not in w.text().partition("Quote  ")[2] and "[ ] Work" not in w.text(), w.text()
  w.type("\x1b[B "); w.until(r"\[✓\] Paint the door red"); w.press(*w.find(r"\[ \] Sand the wall")); w.until("2 chosen"); w.shown("points")
  w.type("\r"); w.until("┃ > Paint the door \\*\\*red"); w.until("┃ > Sand the wall"); w.type("in blue"); w.until(r"(?s)┃ > Paint the door[^\n]*\n\W*in blue\W*> Sand the wall"); w.shown("quoted")
  w.type("\x1b[1;5F\x05"); w.type("\r"); w.until("It got both"); w.until("Done")
  w.type("/quote\r"); w.until(r"\[ \] It got both"); w.type("\x1b[D"); w.until(r"\[ \] Oil the hinge"); w.type("\x1b[C"); w.until(r"\[ \] It got both")  # the answers before it too, by the arrows

def quotes_in_sight(w):
  """The answer whose points /quote shows stands behind the list, also one far up, and esc brings the page back to where he read."""
  w.resize(80, 34); w.until("to main +script"); w.type("one\r"); w.until("(?m)^ +Paint the door"); w.until("Done")
  w.type("!seq 60\r"); w.until("(?m)^ +60"); w.type("two\r"); w.until("(?m)^ +Sand the wall"); w.until("Done"); assert "Paint the door" not in w.text(), w.text()
  w.type("/quote\r"); w.until(r"\[ \] Sand the wall"); w.type("\x1b[D"); w.until(r"\[ \] Paint the door"); w.until("(?m)^ +Paint the door"); w.shown("quotes")
  w.type("\x1b"); w.until("(?m)^ +Sand the wall"); assert "Paint the door" not in w.text(), w.text()

def steps(w):
  """Two presses of alt+pageup bring the second of three questions to the first row, and alt+pagedown goes on to the newest row."""
  w.resize(90, 30); w.until("to main +script")
  for n in ("one", "two", "three"): w.type(f"question {n}\r"); w.until(f"row 50 of question {n}"); w.until("Done")
  w.type("\x1b[5;3~"); w.until("message before"); w.until(r"\A[^\n]*\n\W*question three")
  w.type("\x1b[5;3~"); w.until(r"\A[^\n]*\n\W*question two"); assert "question three" not in w.text(), w.text()
  w.type("\x1b[6;3~"); w.until(r"\A[^\n]*\n\W*question three"); w.type("\x1b[6;3~"); w.until("row 50 of question three"); w.until(r"(?s)\A(?!.*message before)")

def last_output(w):
  """ctrl+l opens all that the last command wrote, and folds it again."""
  w.resize(90, 60); w.until("to main +script"); w.type("begin\r"); w.until("(?m)^ +All is said"); w.until("Done"); assert "line 17" not in w.text(), w.text()
  w.type("\x0c"); w.until("(?m)^\\W+line 1$"); w.until("(?m)^ +line 17$"); w.type("\x0c"); w.until(r"(?s)\A(?!.*line 17)")

def all_keys(w):
  """/keys shows each key with what it does, letters find one, and enter presses it."""
  w.resize(120, 44); w.until("to main +script"); w.type("/keys\r"); w.until("Begin a new line.*shift"); w.until("Search what you sent.*\u2303R"); w.until("Write Python.*\u2303Y"); w.until("Keys +esc")
  w.type("says nothing of itself"); w.until("No keys fit"); w.type("\x15"); w.type("sidebar"); w.until("Show or hide the sidebar.*\u2303B"); assert "Context ▸" in w.text(), w.text()
  w.type("\r"); w.until(r"(?s)\A(?!.*Context ▸)"); w.type("/hotkeys\r"); w.until("Begin a new line")

def helped(w):
  """/help shows on 40 rows what he does most and what each sign says. A key that stands there does its act from there, a press too, and what stands there still does nothing."""
  w.resize(140, 40); w.until("to main +script"); w.type("begin\r"); w.until("All is said"); w.until("Done"); w.type("/help\r"); w.until("Write +Go"); w.until("Begin a new line"); w.until("\\? +Asks you"); w.until("● ✓ +Done"); w.until("■ +Press it to stop"); w.until("\u25c6 +Wrote to you"); w.until("esc +Go back. Twice stops the work"); assert "rows 1 to" not in w.text(), w.text()
  w.press(*w.find("Begin a new line")); w.type("\x06"); w.until("Find in this session"); w.until(r"(?s)\A(?!.*Asks you)"); w.type("\x1b"); w.until("Message main")
  w.type("\x1bOP"); w.until("Asks you"); w.press(*w.find("Show or hide the sidebar")); w.until(r"(?s)\A(?!.*(Asks you|Context \u25b8))"); w.type("\x02"); w.until("Context \u25b8")
  w.type("\x1bOP"); w.until("Asks you"); w.type("\x1bOP"); w.until(r"(?s)\A(?!.*Asks you)")
  w.type("/help\r"); w.until("Asks you"); w.type("k"); w.until("Search keys"); w.type("\x1b"); w.until("Message main")
  w.resize(60, 24); w.type("/help\r"); w.until("rows 1 to"); w.type("\x1b[6~" * 9); w.until("Wrote to you")

def goes_along(w):
  """What he types in one window of a session stands in his other one, which types on and sends it, and what he wrote while one was closed is there as it opens."""
  w.until("to main +script"); w.type("go\r"); w.until("Done")
  two = type(w)(w.base); two.until("Message main")
  try:
    w.type("look at the"); two.until("┃ look at the"); two.type(" door"); w.until("┃ look at the door")
    two.type("\r"); w.until("(?m)^ +It heard look at the door"); w.until("Message main"); two.until("Message main")
    two.kill(); w.type("a second thought"); w.rest(2)
    two.open(); two.until("┃ a second thought"); w.type("\x15"); two.until("Message main")
  finally: two.kill()

WINDOWS = {
  "steps": ('import json\nsaid = [t[1] for t in history if t[0][:1] == "@"][-1].split("\\n")[0]\nsay("\\n\\n".join(f"row {n} of {said}" for n in range(1, 51)))', steps),
  "last_output": ('await bash("seq -f \'line %g\' 30")\nsay("All is said.")', last_output),
  "all_keys": ('say("All is said.")', all_keys),
  "helped": ('say("All is said.")', helped),
  "runs_line": ('''await write("a-file.txt", "inside of it\\n")
say("It is " + "here.")
---
say("It read " + ("gave 42" if any("gave 42" in t for _, t in history) else "nothing"))''', runs_line, {".agents/skills/home-made/SKILL.md": "---\nname: home-made\ndescription: Use when bread is made at home.\n---\nBake it.\n"}),
  "runs_long": ('say("All is said.")', runs_long),
  "takes_points": ('''say("""Here is what is left.

## Work
- Paint the door **red**
  and let it dry.
- Oil the hinge
1. Sand the wall

```python
x = 1
```

The last """ + "word.")
---
said = [t for w, t in history if w[0] == "@"][-1]
say("It got both" if "> Paint the door **red** and let it dry.\\nin blue" in said and "> Sand the wall" in said else f"It got {said!r}")''', takes_points),
  "quotes_in_sight": ('say("Paint " + "the door.")\n---\nsay("Sand " + "the wall.")', quotes_in_sight),
  "waits": ('await bash("until test -e go; do sleep 0.1; done")\nsay("All is said.")', waits),
  "goes_along": ('''say("It is " + "here.")
---
say("It heard " + ("look at the door" if any("look at the door" in t for _, t in history) else "nothing"))''', goes_along),
}
WINDOW_PLANTS = {"steps": ("rows_of(items[at]) - me.room]", "0]"), "last_output": ("own.open, own.was = f", "own.open, own.was = '' and f"), "all_keys": ('"Begin a new line"', '""'), "helped": ("press(key_, over=True)", "None"), "runs_line": ('"command": f"/run', '"say": f"/run'), "runs_long": ("if b and b.value and not i.failed", "if 0"), "takes_points": ('picks.on, picks.ticks = n, [x', 'picks.on, picks.first = n, [x'), "quotes_in_sight": ("picks.first = those[n], 0, 0; sees()", "picks.first = those[n], 0, 0"), "waits": ('"command": f"/queue {words}"', '"say": words'), "goes_along": ('  return {**now_, "key": key}', "  return below")}
