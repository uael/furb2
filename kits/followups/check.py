"""A message that a person leaves for after the work comes once nothing runs, in his name, one at a time, and he can take it back."""
PROGRAMS = ["say('so')", "await bash('make')", "print('on')"]
COMMANDS = ["/queue then paint it", "/unqueue 1"]
LINES = {"/queue then paint it": {"message": "then paint it"}, "/unqueue 1": {"id": 1}}
HIS = {"queue": "", "unqueue": "/queue some"}  # a person alone leaves a message for after the work, and only who wrote it takes it back
WORDS = {("unqueue", "id"): ("1", 1)}
WAKES = ("/queue ",)
PLANTS = [
  ("the agent reads the command during its work", "  inbox[:] = [t for t in inbox if t[0] != program.get()]", "  pass"),
  ("it comes in the middle of the work", '@on("rest")\ndef _gives', '@on("call", "rest")\ndef _gives'),
  ("it comes right after a stop", 'or _own["held"] or not room', "or not room"),
  ("it never comes after a stop", 'if kind == "reply": _holds(False)', "pass"),
  ("a copy says it too", 'if name != _own["of"]: _own', "if False: _own"),
  ("all come at once", '  receive("message", one["who"], "", "", one["text"])', '  for one in [one, *_own["those"]]: receive("message", one["who"], "", "", one["text"])'),
  ("somebody else takes it back", "if (p and p.who or me.name) != one", "if False and one"),
  ("one that was taken back comes", '_own["those"].remove(one)', "pass"),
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
  w = Walk(texts, ["followups"]); w.say(""); w.give(_open(w, "reply")[0], ["await bash('make')\nsay('done')", 100])
  return w

def laws(walk): walk.law(len(_tells(walk)) <= 1, "followups", "more than one call tells what waits:", _tells(walk))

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
  w = Walk(texts, ["followups"]); w.say(""); w.give(_open(w, "reply")[0], ["say('so')", 100]); w.command("/queue paint it")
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

SCENES = {"he goes back to before it": rewound, "two that wait": after, "an agent at rest": at_rest, "a stop": stopped, "one that he takes back": taken, "nothing of it during the work": unread, "a copy": copied}

def waits(w):
  """alt+enter leaves a message for after the work: it stands above the input, also after a kill, the arrow up takes one back, and the other comes once the work is done."""
  go = w.base / "room/go"
  w.until("to main +script"); w.type("begin\r"); w.until("Running 1 command"); w.type("paint the door @main\x1b\r"); w.until("(?m)^ *queued +paint the door ◇main")
  w.type("dry the wall\x1b\r"); w.until("(?m)^ *queued +dry the wall"); assert "/queue" not in w.text(), w.text()
  w.rest(1.5); w.kill(); w.open(); w.until("(?s)queued +paint the door.*queued +dry the wall")
  w.type("\x1b[A"); w.until(r"(?s)\A(?!.*queued +dry the wall)"); w.until("(?m)^\\W*dry the wall"); assert "queued  paint the door" in w.text(), w.text()
  w.type("\x03"); go.touch(); w.until("(?m)^ +All is said"); w.until("(?m)^\\W+paint the door"); w.until(r"(?s)\A(?!.*queued)"); assert "dry the wall" not in w.text(), w.text()

WINDOWS = {"waits": ('await bash("until test -e go; do sleep 0.1; done")\nsay("All is said.")', waits)}
WINDOW_PLANTS = {"waits": ('"command": f"/queue {words}"', '"say": words')}
