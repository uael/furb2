"""What an agent keeps true runs again after each of its writes, once at a time, and it reads of it when that breaks or holds again, and never else."""
PROGRAMS = ["await green('make')", "await green('make', keep=False)", "await write('a.rs', 'x'); await write('b.rs', 'y')", "await asyncio.gather(green('make'), green('test'))"]
COMMANDS = ["/green make", "/green keep=no make"]
LINES = {"/green cargo test -p furb": {"command": "cargo test -p furb"}, "/green keep=no make": {"keep": False, "command": "make"}}
PLANTS = [
  ("what does not hold is kept as if it did", "  await _runs(command)  #", "  _runs(command)  #"),
  ("a run of before the last write is believed", ": old.cancel()", ": pass"),
  ("what a kit writes for itself runs the commands", " or not isinstance(a := names.get(id), Call): return", ": return\n  a = types.SimpleNamespace(by=asks['room'])"),
  ("what breaks at rest wakes nobody", "if why: hearer", "if False: hearer"),
  ("what a person broke by a command wakes the model", "hearer(by).unread", "asks['room'].unread"),
  ("what is broken is told again after each write", " or bool(why) == bool(_kept[command])", ""),
  ("a compaction takes what is kept", '@on("forget")\n', ""),
  ("a compaction that left it tells it twice", " and not any(t[1] == now for t in history + inbox)", ""),
  ("a kit that comes back keeps in silence", "if _kept: to_inbox", "if False: to_inbox"),
  ("a new setting waits for the next start", 'def _runs(command): return bash(command, timeout=60 * settings["minutes"])', '_most = 60 * settings["minutes"]\ndef _runs(command): return bash(command, timeout=_most)'),
]

def _open(w, kind): return [name for name, call in w.open.items() if call[0] == kind]
def _runs(w): return [w.open[name][2][0] for name in _open(w, "bash")]
def _told(w): return [text for name, text in w.furb.history + w.furb.inbox if name == "green"]
def _does(w, code): w.give(_open(w, "reply")[0], [code, 100])
def _writes(w): w.say(""); _does(w, "say('done'); await write('a', 'x')"); w.give(_open(w, "write")[0], True)
def _begun(texts, Walk):
  """An agent at rest that keeps `make` true."""
  w = Walk(texts, ["green"]); w.say(""); _does(w, "say(await green('make'))"); w.give(_open(w, "bash")[0], [0, "made"])
  return w

def laws(walk):
  """After each event of each random order: no command runs twice at once for the kit."""
  runs = [words[0] for kind, by, words in walk.open.values() if kind == "bash" and by is None and words[0] in walk.furb.me.green]
  walk.law(len(runs) == len({*runs}), "green", "these run at once:", runs)

def breaks(texts, Walk):
  """It breaks after the agent has rested: the agent is woken once, and told no more until it holds again."""
  w = _begun(texts, Walk); _writes(w)
  if _runs(w) != ["make"] or _open(w, "reply"): return f"after a write there is open {w.open}"
  w.give(_open(w, "bash")[0], [1, "it broke"])
  if not _open(w, "reply") or "it broke" not in _told(w)[-1]: return f"nobody wakes, and it reads {_told(w)}"
  _does(w, "say('I look'); await write('a', 'y')"); w.give(_open(w, "write")[0], True); w.give(_open(w, "bash")[0], [1, "it broke here too"])
  if len(_told(w)) != 1 or _open(w, "reply"): return f"it is broken still, and the agent reads {_told(w)}"
  _writes(w); w.give(_open(w, "bash")[0], [0, "made"])
  if "holds again" not in _told(w)[-1] or _open(w, "reply"): return f"it holds again, and the agent reads {_told(w)}, with {w.open}"

def refused(texts, Walk):
  w = Walk(texts, ["green"]); w.say(""); _does(w, "await green('make')"); w.give(_open(w, "bash")[0], [1, "it never held"])
  if w.furb.me.green or "it never held" not in str(w.furb.history): return f"what fails at the start is kept: {w.furb.me.green}"
  _does(w, "await green('nope', keep=False)")
  if "`nope` is not kept. Nothing is." not in str(w.furb.history): return "who lets go what is not kept does not read what is"

def once(texts, Walk):
  """A second write comes while the command runs. The first run is stopped, and one stands."""
  w = _begun(texts, Walk); _writes(w); [old] = _open(w, "bash"); _writes(w)
  if len(_runs(w)) != 1 or old in w.open: return f"after two writes there runs {w.open}"

def apart(texts, Walk):
  """Another kit writes for itself, and a person writes by a command."""
  w = _begun(texts, Walk); w.step("kit", "notes", "@on('message')\ndef _saves(*_): write('notes', 'x')", {}); w.step("message", "@ada", "@people", "", "hi")
  w.give(_open(w, "write")[0], True)
  if _runs(w): return "what a kit writes for itself runs the command"
  w.command("/write a x"); w.give(_open(w, "write")[0], True); w.give(_open(w, "bash")[0], [1, "it broke"])
  if not _told(w) or _open(w, "reply"): return f"a person broke it, and the agent reads {_told(w)}, with {w.open}"

def lasts(texts, Walk):
  """What is kept outlives a compaction, a copy and a kit that was off, and is told once each time."""
  w = _begun(texts, Walk)
  for keep in "[]", "['green']":
    w.command(f"/forget keep={keep} in short")
    if len(_told(w)) != 1 or "`make` holds" not in _told(w)[0]: return f"after a compaction with keep={keep} it reads {_told(w)}"
    w.say(""); _does(w, "say('noted')")
  _writes(w); w.copy()
  if w.furb.me.green != {"make": ""} or _runs(w): return f"a copy keeps {w.furb.me.green}, and there runs {w.open}"
  _writes(w)
  if _runs(w) != ["make"]: return f"after a write of the copy there runs {w.open}"
  w.on.discard("green"); w.step("kit", "green", None)
  if _runs(w): return "the kit is off, and its command runs"
  w.say(""); _does(w, "say('noted')"); w.on.add("green"); w.step("kit", *w.kits["green"])
  if "`make` holds" not in str(w.furb.inbox): return f"the kit is back and its agent reads {w.furb.inbox}"
  _writes(w)
  if _runs(w) != ["make"]: return "a kit that came back runs nothing"

def bounded(texts, Walk):
  """A new value of the setting holds from the next run on, with no restart."""
  w = _begun(texts, Walk); w.step("kit", "green", texts["green"], {"minutes": 1}); _writes(w)
  if (took := w.open[_open(w, "bash")[0]][2][2]) != 60: return f"with one minute it may run {took} s"

SCENES = {"a command breaks at rest": breaks, "a command that does not hold": refused, "two writes": once, "what others write": apart, "what is kept lasts": lasts, "a new bound": bounded}
