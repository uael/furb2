"""A copy reads of the past exactly what its source picked for it, one moment gives each copy its own cut, and what is handed on or asked once comes home."""
PROGRAMS = [
  "await chain('reader')", "a = fork('me')", "fork('cut', keep=lambda turns: turns[-3:])", "await chain('ready', craft=['print(1)', 'await bash(\"timed\")'])", "await fork('x', keep=['none'])",
  "await consult(int, 'myself')", "await consult(int, 'both', fork(keep=lambda turns: turns[:4]))", "await handover()", "fork('x', keep=len, source='other')",
]
WORDS = {("consult", "shape"): ("int", "int"), ("fork", "keep"): ("[]", []), ("handover", "keep"): ("[]", []), ("fork", "source"): ("mind1", "mind1"), ("consult", "who"): ("mind1", "mind1"), ("chain", "craft"): ("['pass']", ["pass"]), ("fork", "craft"): ("['pass']", ["pass"])}
PLANTS = [
  ("a copy reads what was left out", "  if cut: _leave(", "  if False: _leave("),
  ("two copies of one moment get one cut", ' if f"{n}" not in _cuts)', ")"),
  ("a cut stays behind in its source", '(_cuts.pop(given.get("cut"), None), name)[1]', "name"),
  ("a chain that was asked once stays", "  finally: born.add_done_callback(_ended)", "  finally: pass"),
  ("a chain stays when who asked it was stopped before its birth", "  else: born.word = None", "  else: pass"),
  ("a chain that is not born is told as noise of Python", "await born)", "await asyncio.shield(born))"),
  ("a prompt that is handed on is answered by nobody", "    if p.id in prompts: close(got, p.id)\n", "    pass\n"),
  ("a copy that fails leaves its prompt in silence", "    if p.id in prompts: say(p.id, f\"{name} gave", "    if p.id in prompts: str(f\"{name} gave"),
]

def begun(texts, Walk):
  """A mind with four replies behind it, and a way to run one more program."""
  w = Walk(texts, ["chains"]); w.say("")
  def give(code): w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  for n in range(4): give(f"print('seen {n}')")
  return w, give

def waiting(w, kind): return [(n, a[2]) for n, a in w.open.items() if a[0] == kind]

def cuts(texts, Walk):
  """Each copy of one step reads its own part of the past, and the source keeps all of it."""
  for which, wants in (0, lambda past: past[:3]), (1, lambda past: past[-2:]):
    w, give = begun(texts, Walk)
    give("here = 41\nawait asyncio.gather(fork('a', keep=lambda turns: turns[:3]), fork('b', keep=lambda turns: turns[-2:]))")
    past, asks = [[*t] for t in w.furb.turns], waiting(w, "mind")
    if len(asks) != 2: return f"these are asked: {asks}"
    want = wants(past)
    w.copy(asks[which][1][3])
    seen = [[*t] for t in w.furb.turns if t[0] != "past"]
    if seen != want: return f"copy {which} reads {[t[0] for t in seen]}, and not {[t[0] for t in want]}"
    if sum(t[0] == "past" for t in w.furb.turns) != 1 or w.kernel.names.get("here") != 41: return "it is not told of the cut, or lacks a name"
  w, give = begun(texts, Walk); give("await fork('a', keep=lambda turns: turns[:3])")
  before = len(w.furb.turns); [(name, _)] = waiting(w, "mind"); w.give(name, "a")
  if len(w.furb.turns) < before or w.furb.me.cuts: return f"the source keeps {len(w.furb.turns)} of {before} parts and the cuts {[*w.furb.me.cuts]}"

def refused(texts, Walk):
  """A filter that raises, makes a part, or is for another chain stops its program at that line, and no chain is made."""
  for code, why in ("fork('a', keep=lambda turns: turns[1 / 0])", "ZeroDivisionError"), ("fork('a', keep=lambda turns: [['made', 'up']])", "makes none"), ("fork('a', keep=len, source='other')", "your own past"):
    w, give = begun(texts, Walk); give(code)
    if waiting(w, "mind") or not any(why in t[1] for t in w.furb.turns[-3:]): return f"{code} asks for {waiting(w, 'mind')} and tells {w.furb.turns[-3:]}"

def once(texts, Walk):
  """A chain that is asked once ends with its answer, also when it gives none or nobody waits any more."""
  for value, error in (7, None), (None, "it was stopped"):
    w, give = begun(texts, Walk); give("print(await consult(int, 'how many'))")
    [(name, _)] = waiting(w, "mind"); w.give(name, "consult3")
    [(name, words)] = waiting(w, "prompt")
    if words[0] != "consult3": return f"it asks {words}"
    w.give(name, value, error)
    if [words for _, words in waiting(w, "retire")] != [["consult3"]]: return f"after {value or error} these end: {waiting(w, 'retire')}"
  w, give = begun(texts, Walk); give("await consult(int, 'how many')"); w.step("stop", next(iter(w.furb.running)))
  if not waiting(w, "mind"): return "a stop before the birth leaves nobody who ends the chain"
  [(name, _)] = waiting(w, "mind"); w.give(name, "consult3")
  if waiting(w, "prompt") or [words for _, words in waiting(w, "retire")] != [["consult3"]]: return f"after a stop before the birth these end: {waiting(w, 'retire')}"
  w, give = begun(texts, Walk); give("await consult(int, 'how many')"); w.step("stop", next(iter(w.furb.running)))
  [(name, _)] = waiting(w, "mind"); w.give(name, None, "there is none")
  if (told := [t[1] for t in w.furb.turns + w.furb.news if "there is none" in t[1]]): return f"of a chain that is not born after a stop it reads {told}"

def hands(texts, Walk):
  """What the copy answers is the answer of its source. When the copy gives none, the source is asked again and reads why."""
  for value, error in (7, None), (None, "it was retired"):
    w, give = begun(texts, Walk); w.step("prompt", "prompt99", "int", "the work", []); give("await handover()")
    [(name, _)] = waiting(w, "mind"); w.give(name, "work")
    [(name, words)] = waiting(w, "prompt")
    if words[:2] != ["work", "int"] or "prompt99" not in words[2]: return f"the copy is asked {words}"
    w.say("")
    if not waiting(w, "reply"): return "it is not free to talk"
    give("pass"); w.give(name, value, error)
    if ("prompt99" in w.shapes) != bool(error): return f"after {value or error} the open prompts are {[*w.shapes]}"
    if error and not any(error in t[1] for t in w.furb.turns + w.furb.news): return "it does not read why"

SCENES = {"copies of one moment": cuts, "a filter with a fault": refused, "a chain for one answer": once, "work that is handed on": hands}
