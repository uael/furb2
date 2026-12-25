"""The log of an agent is copied soon after it worked, at most once in the minutes of the setting, once more after its last work, and never at rest."""
PROGRAMS = ["print(await copies())"]
COMMANDS = ["/copies"]
WRITES = {"copies.py": ""}
PLANTS = [
  ("its own end asks for the next copy, for ever", "if id in names: await", "await"),
  ("each event begins a copy of its own", "if (old := _tasks.get(\"copy\")) and not old.done(): return", "pass"),
  ("what came while a copy ran waits for the next word", '_own["new"], _own["at"] = False, loop().time()\n    try: told = await _runs()', '_own["at"] = loop().time()\n    try: told = await _runs(); _own["new"] = False'),
  ("a copy that failed is not tried again", 'or told.code != 0', 'or False'),
  ("a program that does not run is told at each try", "      if not was: send", "      send"),
  ("what the program tells reaches nobody", "if told.strip(): send", "if False: send"),
  ("with no place it copies all the same", 'while settings["to"] and', "while"),
  ("copies come with no pause", '60 * settings["minutes"]', "0"),
  ("the copy begins before the work ended and never after", '@on("done")\n', ""),
]

def _open(w, kind): return [name for name, call in w.open.items() if call[0] == kind]
def _begun(texts, Walk, to="/disk"):
  """An agent with these settings, and what people read of it."""
  w = Walk(texts, ["copies"]); said, step = [], w.kernel.step
  def hears(data): got = step(data); said.extend(call[4] for call in json.loads(got)["calls"] if call[0] == "say"); return got
  w.kernel.step = hears; w.now = 1000.0
  w.step("kit", "copies", texts["copies"], {"folder": "/k", "to": to, "minutes": 10})
  return w, said
def _works(w):
  """One message, and a command of the agent for it."""
  w.say(""); w.give(_open(w, "reply")[0], ["say('done'); await bash('make')", 100]); w.give(next(n for n in _open(w, "bash") if w.open[n][2][0] == "make"), [0, "made"])
def _copies(w): return [n for n in _open(w, "bash") if "copies.py" in w.open[n][2][0]]

def paces(texts, Walk):
  """One copy at the first event, one ten minutes later for all that came meanwhile, and then none."""
  w, _ = _begun(texts, Walk)
  if len(_copies(w)) != 1: return f"at the first event there runs {w.open}"
  _works(w)
  if len(_copies(w)) != 1: return f"beside a copy there runs {w.open}"
  w.give(_copies(w)[0], [0, ""])
  if w.clock is None: return "what came while a copy ran is copied by nobody"
  _works(w)
  if _copies(w): return "the next copy begins at once"
  while not _copies(w) and w.clock is not None: w.tick()
  if w.now < 1600 or len(_copies(w)) != 1: return f"at {w.now} there runs {w.open}"
  w.give(_copies(w)[0], [0, ""])
  if w.clock is not None: return f"all is copied and at rest, and a timer waits for {w.clock}"
  w.now += 700; w.say("")
  if len(_copies(w)) != 1: return "a word long after the last copy begins none"
  w.give(_copies(w)[0], [0, ""]); w.now += 700; w.give(_open(w, "reply")[0], ["say('done')", 100])
  if len(_copies(w)) != 1: return "what the agent did after its last copy is copied by nobody"

def fails(texts, Walk):
  """What the program says is told as it says it, and a fault is tried again also at rest."""
  w, said = _begun(texts, Walk); w.give(_copies(w)[0], [3, "This session is not copied to /disk: gone"])
  if said != ["This session is not copied to /disk: gone"]: return f"people read {said}"
  for _ in range(2):
    if w.clock is None: return "a copy that failed is not tried again"
    w.tick(); w.give(_copies(w)[0], [3, ""])
  w.tick(); w.give(_copies(w)[0], [0, "This session is copied to /disk again."])
  if len(said) != 2 or w.clock is not None: return f"people read {said}, and a timer waits for {w.clock}"

def unrun(texts, Walk):
  """A machine with no python3 is told once."""
  w, said = _begun(texts, Walk)
  for _ in range(3): w.give(_copies(w)[0], [127, "python3: command not found"]); w.tick()
  if len(said) != 1 or "command not found" not in said[0]: return f"people read {said}"

def nowhere(texts, Walk):
  """With no place it copies nothing, and /copies says what is missing."""
  w, _ = _begun(texts, Walk, to=""); w.say(""); w.give(_open(w, "reply")[0], ["print(await copies())", 100])
  if _copies(w) or w.clock is not None: return f"with no place there runs {w.open}"
  if "No place is set" not in str(w.furb.history + w.furb.inbox): return "nobody reads that no place is set"

def says(texts, Walk):
  """The command is played by the program itself, and its agent reads what that says."""
  w, _ = _begun(texts, Walk); w.give(_copies(w)[0], [0, ""]); w.say(""); w.give(_open(w, "reply")[0], ["print(await copies())", 100])
  asked = [n for n in _copies(w) if "--say" in w.open[n][2][0]]
  if len(asked) != 1: return f"for /copies there runs {w.open}"
  w.give(asked[0], [0, "main was copied 3 minutes ago"])
  if "main was copied 3 minutes ago" not in str(w.furb.history + w.furb.inbox): return "nobody reads what the program says of the copy"

import json
SCENES = {"how old the copy is": says, "a copy comes after work and at most so often": paces, "a copy that fails": fails, "a machine that cannot copy": unrun, "no place to copy to": nowhere}
