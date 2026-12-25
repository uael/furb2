"""While a person wants to talk alone, no call of the agent that could change something begins, until he takes it back."""
import re

PROGRAMS = ["plan()", "plan(False)", "await write('a', 'x')", "await bash('make')", "say(await read('a'))", "await ask(bool, 'so?', '@people')"]
COMMANDS = ["/plan", "/plan no"]
LINES = {"/plan": {}, "/plan no": {"on": False}, "/plan off": {"on": False}}
PLANTS = [
  ("a command begins", '  if kind == "ask": return to[:1]', '  if kind == "bash": return True\n  if kind == "ask": return to[:1]'),
  ("a file changes", '"first_programs"  # what', '"first_programs", "write"  # what'),
  ("another agent does it", 'or to == me.name', 'or to'),
  ("another agent is made", 'return "look" in said', "return True"),
  ("the agent lets itself out", "if who == me.name != a.of: raise", "if False: raise"),
  ("the agent ends what a person asked it for", "_begins(_whose(p))", "_begins(who)"),
  ("a person waits for his own command", "or a.by.who ", ""),
  ("an ask waits for it", "a.by, a.of = None, who", "a.of = who"),
  ("nobody tells the agent", '  _tell()\n\n@on("leaves")', '\n@on("leaves")'),
  ("the agent never hears that it is over", '"plan" in stays or ', ""),
  ("what he said stands on no list, since that is a file", "or _keeps(a, kind, *words) ", ""),
  ("the agent writes on the list by itself", "a.kit in kits and re.match", "re.match"),
]

def _open(w, kind): return [n for n, a in w.open.items() if a[0] == kind]
def _reads(w): return "\n".join(t[1] for t in w.furb.history + w.furb.inbox)

def laws(walk):
  if not walk.furb.kits["plan"]._on(): return
  a = walk.furb.me.plan
  begun = [n for n, one in walk.open.items() if one[0] in ("bash", "write") and not str(one[2][0]).startswith(".furb/wishes/") and one[1] and not one[1].startswith("command") and int(re.sub(r"\D", "", n)) > int(a.id[3:])]
  walk.law(not begun, "plan", "these began though he wants to talk alone:", begun)

def _begun(texts, Walk, *lines):
  w = Walk(texts, ["plan"])
  for line in lines: w.command(line)
  w.step("ask", "ask99", "int", "work", [])
  return w

def held(texts, Walk):
  """What could change something is refused with what to do in its place, and what looks goes on."""
  for code in "await bash('make')", "await write('a', 'x')", "await ask(int, 'do it', 'other')", "await config('model', 'x')", "await start_agent('x')", "await kit('web')":
    w = _begun(texts, Walk, "/plan")
    if "only think and answer for now" not in str(w.furb.history): return "a model is asked before it knows of it"
    if "agents" not in w.kits and "start_agent" in code: code = "await talk('x', begin={'given': {}})"
    before = {*w.open}; w.give(_open(w, "reply")[0], [code, 100])
    if new := [w.open[n] for n in w.open.keys() - before if w.open[n][0] != "reply"]: return f"{code} began {new}"
    if "is refused: @ada wants you to only think and answer" not in _reads(w): return f"after {code} the agent reads {_reads(w)[-600:]}"
  w = _begun(texts, Walk, "/plan"); w.give(_open(w, "reply")[0], ["said = await read('a')\nanswer(7)", 100])
  if not _open(w, "read"): return f"it cannot look: {w.open}"
  w.give(_open(w, "read")[0], "text")
  if "ask99" in w.furb.asks: return "it cannot answer"

def back(texts, Walk):
  """He takes it back and the agent reads so, and it cannot do that by itself. Its ask waits for nothing meanwhile."""
  w = _begun(texts, Walk); w.give(_open(w, "reply")[0], ["plan()", 100])
  if not _open(w, "reply"): return f"who does it for himself is asked no more: {w.open}"
  w = _begun(texts, Walk, "/plan"); w.give(_open(w, "reply")[0], ["plan(False)", 100])
  if "wants no more than an answer" not in _reads(w) or not w.furb.kits["plan"]._on(): return f"the agent lets itself out: {_reads(w)[-500:]}"
  w.command("/plan no")
  if _open(w, "ask") or "holds no more" not in _reads(w): return f"after /plan no open is {w.open}, and it reads {_reads(w)[-500:]}"
  if not _open(w, "reply"): w.say("")
  w.give(_open(w, "reply")[0], ["await bash('make')", 100])
  if [w.open[n][2][0] for n in _open(w, "bash")] != ["make"]: return f"after it nothing runs: {w.open}"

def asked_for(texts, Walk):
  """A person says it in his own words and the agent begins it. It is his, so the agent cannot end it, and he can."""
  w = Walk(texts, ["plan"]); w.say(""); w.give(_open(w, "reply")[0], ["plan()", 100])
  if "@ada wants you to only think and answer" not in str(w.furb.stays) + _reads(w): return f"it is not his: {_reads(w)[-600:]}"
  if not _open(w, "reply"): w.say("")
  w.give(_open(w, "reply")[0], ["plan(False)", 100])
  if not w.furb.kits["plan"]._on() or "@ada wants no more than an answer" not in _reads(w): return f"the agent ends it: {_reads(w)[-600:]}"
  w.command("/plan no")
  if w.furb.kits["plan"]._on(): return "he cannot end it"

def of_nobody(texts, Walk):
  """An agent that another agent asked, and to whom no person said a word, begins it for itself and ends it for itself."""
  w = Walk(texts, ["plan"]); w.step("ask", "ask99", "int", "work", [], "judge")
  w.give(_open(w, "reply")[0], ["plan()\nprint('on')", 100]); held = bool(w.furb.kits["plan"]._on())
  w.give(_open(w, "reply")[0], ["plan(False)", 100])
  if not held or w.furb.kits["plan"]._on(): return f"it began: {held}, and it cannot end it: {_reads(w)[-600:]}"

def his_own(texts, Walk):
  """What he commands himself runs, and what ran before goes on and is named."""
  w = Walk(texts, ["plan"]); w.step("ask", "ask99", "int", "work", []); w.give(_open(w, "reply")[0], ["left = bash('long')", 100]); w.command("/plan")
  if "What runs goes on" not in _reads(w) or "(long)" not in _reads(w): return f"it reads {_reads(w)[-600:]}"
  w.command("/bash ls")
  if [w.open[n][2][0] for n in _open(w, "bash")] != ["long", "ls"]: return f"open is {w.open}"

def lasts(texts, Walk):
  """It outlives a compaction, and a copy begins free and hears so."""
  w = _begun(texts, Walk, "/plan"); w.give(_open(w, "reply")[0], ["forget([], 'short')\nprint('so')", 100])
  if "only think and answer" not in _reads(w): return "after a compaction the agent knows nothing of it"
  w.copy(); w.say(""); w.give(_open(w, "reply")[0], ["await bash('make')", 100])
  if not _open(w, "bash") or "holds no more" not in _reads(w): return f"a copy is held, or does not hear that it is free: {w.open} {_reads(w)[-600:]}"

def keeps(texts, Walk):
  """What he says goes on his list while he talks alone, since that is no file of his work. The agent itself writes there no more than elsewhere."""
  w = Walk(texts, ["plan", "wishes"]); w.disk[".furb/wishes/.gitignore"] = "*\n"
  def runs(code):
    def settle():
      while found := next(((n, a) for n, a in w.open.items() if a[0] not in ("reply", "ask")), None): w.give(found[0], w.good(found[1][0], found[1][2]))
    settle()
    if not _open(w, "reply"): w.say(""); settle()
    w.give(_open(w, "reply")[0], [code, 100]); settle()
    return _reads(w)
  w.command("/plan"); w.say("")
  said = runs("print('KEPT', await wish('message 0', rule=True))")
  if "message 0" not in w.disk.get(".furb/wishes/list.toml", "") or "write is refused" in said: return f"his rule stands on no list, and the agent reads {said[-600:]}"
  was = w.disk[".furb/wishes/list.toml"]
  if "write is refused" not in runs("await write('.furb/wishes/list.toml', 'x')") or w.disk[".furb/wishes/list.toml"] != was: return "the agent wrote on the list by itself"

SCENES = {"nobody but the agent wants it": of_nobody, "he asks for it in his own words": asked_for, "what is kept for him": keeps, "he wants to talk alone": held, "he takes it back": back, "what he commands himself": his_own, "a compaction and a copy": lasts}

def talks_alone(w):
  """ctrl+t: the agent answers and does nothing, the input says so, also after a restart, and the same key or a press gives it back."""
  w.until("to main +script"); w.type("\x14"); w.until("to main +script.* plan"); w.until(r"only thinks and answers: [^.]*. ctrl.t or /plan no\s+ends\s+it")  # who pressed a key reads that key as the way back
  w.type("make it\r"); w.until("\n    I would make it")
  assert not (w.base / "room/made").exists(), "a command ran though he wanted to talk alone"
  assert "Ran touch" not in w.text(), "a command that never began shows as one that ran"
  w.type("\x10think and"); w.until("Only think and answer.* on .*⌃T"); w.type("\x1b"); w.until("Message main")
  w.rest(1.5); w.kill(); w.open(); w.until("to main +script.* plan")
  w.press(*w.find("(?<=   )plan")); w.until("to main +script(?!.* plan)")
  w.type("\x14"); w.until("to main +script.* plan"); w.type("\x14"); w.until("to main +script(?!.* plan)")
  w.type("make it\r"); w.until("\n    It is made")

WINDOWS = {"talks_alone": ('try:\n  await bash("touch made")\n  say("It is made.")\nexcept Refused:\n  say("I would make it.")', talks_alone)}
WINDOW_PLANTS = {"talks_alone": ('"/plan no" if on_(agent) else "/plan"', '"/plan"')}
