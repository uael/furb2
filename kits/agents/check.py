"""A copy reads of the past exactly what its source picked for it, one moment gives each copy its own cut, and what is handed on or asked once comes home."""
PROGRAMS = [
  "await start_agent('reader')", "a = fork('me')", "fork('cut', keep=lambda history: history[-3:])", "await start_agent('ready', first_programs=['print(1)', 'await bash(\"timed\")'])", "await fork('x', keep=['none'])",
  "await agents()", "await retire('kid')", "await cost()", "await consult(int, 'myself')", "await consult(int, 'both', fork(keep=lambda history: history[:4]))", "await handover()", "fork('x', keep=len, source='other')",
]
WORDS = {("pause", "name"): ("agent1", "agent1"), ("consult", "answer_type"): ("int", "int"), ("fork", "keep"): ("[]", []), ("handover", "keep"): ("[]", []), ("fork", "source"): ("agent1", "agent1"), ("consult", "who"): ("agent1", "agent1"), ("start_agent", "first_programs"): ("['pass']", ["pass"]), ("fork", "first_programs"): ("['pass']", ["pass"])}
LINES = {
  "/pause tests it costs too much": {"name": "tests", "why": "it costs too much"}, "/start_agent judge opus/high": {"label": "judge", "model": "opus/high"}, "/fork judge": {"label": "judge"}, "/consult str which door is it": {"answer_type": "str", "message": "which door is it"},
}
PLANTS = [
  ("a pause is told as a question", '. /wake goes on", [how], before_reply=True)', '. /wake goes on", [], before_reply=True)'),
  ("a reason is taken for the name of an agent", "if known else _pause(\"\", what, f\"{name} {why}\", minutes)", "if True else None"),
  ("a pause has no end", "loop().call_later(max(0, until", "loop().call_later(1e9 + max(0, until"),
  ("a step wakes the agent for good", 'if kind == "reply" and getattr(me, "step", None): _held', 'if False: _held'),
  ("a copy reads what was left out", "  if cut: _leave(", "  if False: _leave("),
  ("two copies of one moment get one cut", ' if f"{n}" not in _cuts)', ")"),
  ("a cut stays behind in its source", '(_cuts.pop(given.get("cut"), None), name)[1]', "name"),
  ("a copy is taken from its source at another moment", "loop().row if source == me.name else 0", "0"),
  ("one that judges begins as any other", ' | ({"bare": True} if bare else {})', ""),
  ("nobody knows who made an agent", '{"by": me.name} | ', ""),
  ("the past of an agent that is ended goes with it", '"delete" if delete else "keep"', '"delete"'),
  ("the cost is told of one agent alone", "for one in await agents(ended=True)}", "for one in (await agents(ended=True))[:1]}"),
  ("an agent that has ended is told as one that works", ' if ended or not one.get("ended")]', "]"),
  ("a model that nobody can ask is told as ready", ' if one["ready"]}', "}"),
  ("an agent that was asked once stays", "  finally: created.add_done_callback(_ended)", "  finally: pass"),
  ("an agent stays when who asked it was stopped before its creation", "  else: created.program = None", "  else: pass"),
  ("an agent that is not created is told as noise of Python", "await created)", "await asyncio.shield(created))"),
  ("an ask that is handed on is answered by nobody", "    if p.id in asks: answer(got, p.id)\n", "    pass\n"),
  ("a copy that fails leaves its ask in silence", "    if p.id in asks: to_inbox(p.id, f\"{name} gave", "    if p.id in asks: str(f\"{name} gave"),
]

def begun(texts, Walk):
  """An agent with four replies behind it, and a way to run one more program."""
  w = Walk(texts, ["agents"]); w.say("")
  def give(code): w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  for n in range(4): give(f"print('seen {n}')")
  return w, give

def waiting(w, kind):
  """The open asks, or the lines to other agents that begin or end one, each as its call and its words."""
  if kind not in ("begin", "end", "agents", "models"): return [(n, a[2]) for n, a in w.open.items() if a[0] == kind]
  return [(n, [to, line[kind]]) for n, (verb, _, words) in w.open.items() if verb == "talk" for to, line in [words] if kind in line]

def told_alone(texts, Walk):
  """An agent that judges what it is sent is made to begin with that alone, each kit can see so, and a copy of it stays so."""
  w, give = begun(texts, Walk); give("a = start_agent('judge', bare=True); b = start_agent('hand'); c = asyncio.create_task(consult(int, 'how many'))")
  made = {words[0]: words[1]["given"].get("bare") for _, words in waiting(w, "begin")}
  if made != {"judge": True, "hand": None, "consult": True}: return f"these begin bare: {made}"
  for name, given, bare in ("judge", {"by": "main", "bare": True}, True), ("copy", {"by": "judge"}, True):
    w = w if name == "copy" else Walk(texts, ["agents"]); w.step("created", name, "haiku", given)
    if w.furb.me.given.get("bare") != bare or w.furb.me.given["by"] != given["by"]: return f"{name} was given {w.furb.me.given}"

def cuts(texts, Walk):
  """Each copy of one step reads its own part of the past, and the source keeps all of it."""
  for which, wants in (0, lambda past: past[:3]), (1, lambda past: past[-2:]):
    w, give = begun(texts, Walk)
    row = w.rows + 1
    give("here = 41\nawait asyncio.gather(fork('a', keep=lambda history: history[:3]), fork('b', keep=lambda history: history[-2:]))")
    past, asks = [[*t] for t in w.furb.history], waiting(w, "begin")
    if len(asks) != 2: return f"these are asked: {asks}"
    if (got := [(one["source"], one["row"], one["given"].get("by")) for _, (_, one) in asks]) != [("agent1", row, "agent1")] * 2: return f"the copies are taken from {got}"
    want = wants(past)
    w.copy(asks[which][1][1]["given"])
    seen = [[*t] for t in w.furb.history if t[0] != "past"]
    if seen != want: return f"copy {which} reads {[t[0] for t in seen]}, and not {[t[0] for t in want]}"
    if sum(t[0] == "past" for t in w.furb.history) != 1 or w.kernel.names.get("here") != 41: return "it is not told of the cut, or lacks a name"
  w, give = begun(texts, Walk); give("await fork('a', keep=lambda history: history[:3])")
  before = len(w.furb.history); [(name, _)] = waiting(w, "begin"); w.give(name, "a")
  if len(w.furb.history) < before or w.furb.me.cuts: return f"the source keeps {len(w.furb.history)} of {before} parts and the cuts {[*w.furb.me.cuts]}"

def refused(texts, Walk):
  """A filter that raises, makes a part, or is for another agent stops its program at that line, and no agent is made."""
  for code, why in ("fork('a', keep=lambda history: history[1 / 0])", "ZeroDivisionError"), ("fork('a', keep=lambda history: [['made', 'up']])", "makes none"), ("fork('a', keep=len, source='other')", "your own past"):
    w, give = begun(texts, Walk); give(code)
    if waiting(w, "begin") or not any(why in t[1] for t in w.furb.history[-3:]): return f"{code} asks for {waiting(w, 'begin')} and tells {w.furb.history[-3:]}"
  w, give = begun(texts, Walk); give("fork('a', keep=['ask1'], source='other')")
  [(_, words)] = waiting(w, "begin")
  if "forget(['ask1'], '')" not in str(words): return f"a copy of another agent does not cut its own past: {words}"

def once(texts, Walk):
  """An agent that is asked once ends with its answer, also when it gives none or nobody waits any more."""
  for value, error in (7, None), (None, "it was stopped"):
    w, give = begun(texts, Walk); give("print(await consult(int, 'how many'))")
    [(name, _)] = waiting(w, "begin"); w.give(name, "consult3")
    [(name, words)] = waiting(w, "ask")
    if words[0] != "consult3": return f"it asks {words}"
    w.give(name, value, error)
    if [words for _, words in waiting(w, "end")] != [["consult3", "keep"]]: return f"after {value or error} these end: {waiting(w, 'end')}"
  w, give = begun(texts, Walk); give("await consult(int, 'how many')"); w.step("stop", next(iter(w.furb.running)))
  if not waiting(w, "begin"): return "a stop before the creation leaves nobody who ends the agent"
  [(name, _)] = waiting(w, "begin"); w.give(name, "consult3")
  if waiting(w, "ask") or [words for _, words in waiting(w, "end")] != [["consult3", "keep"]]: return f"after a stop before the creation these end: {waiting(w, 'end')}"
  w, give = begun(texts, Walk); give("await consult(int, 'how many')"); w.step("stop", next(iter(w.furb.running)))
  [(name, _)] = waiting(w, "begin"); w.give(name, None, "there is none")
  if (told := [t[1] for t in w.furb.history + w.furb.inbox if "there is none" in t[1]]): return f"of an agent that is not created after a stop it reads {told}"

def hands(texts, Walk):
  """What the copy answers is the answer of its source. When the copy gives none, the source is asked again and reads why."""
  for value, error in (7, None), (None, "it was retired"):
    w, give = begun(texts, Walk); w.step("ask", "ask99", "int", "the work", []); give("await handover()")
    [(name, _)] = waiting(w, "begin"); w.give(name, "work")
    [(name, words)] = waiting(w, "ask")
    if words[:2] != ["work", "int"] or "ask99" not in words[2]: return f"the copy is asked {words}"
    w.say("")
    if not waiting(w, "reply"): return "it is not free to talk"
    give("pass"); w.give(name, value, error)
    if ("ask99" in w.answer_types) != bool(error): return f"after {value or error} the open asks are {[*w.answer_types]}"
    if error and not any(error in t[1] for t in w.furb.history + w.furb.inbox): return "it does not read why"

def paused(texts, Walk):
  """A pause asks no model until somebody wakes the agent, and what runs goes on. A second one changes nothing. It carries what each window shows of it as a state: who, why and until when."""
  w, give = begun(texts, Walk); w.now = 1000.0; give("job = bash('make')\npause(why='the tests are red'); pause()")
  held = lambda: [(name, words) for name, words in waiting(w, "ask") if words[0] == "@people"]
  how = {"state": "paused", "who": w.furb.me.name, "why": "the tests are red", "until": 0, "wake": "/wake"}
  if [words[3] for _, words in held()] != [[how]]: return f"how it is paused is told as {held()} and not {how}"
  if "/wake" not in held()[0][1][2]: return f"a client that knows no state reads {held()[0][1][2]!r}"
  [(job, _)] = waiting(w, "bash"); w.give(job, [0, "made"]); w.say("")
  if waiting(w, "reply"): return "a model is asked while it is paused"
  w.step("command", "@ada", "/step")
  if len(held()) != 1 or len(waiting(w, "reply")) != 1: return f"for a step there runs {w.open}"
  give("a = bash('more')"); [(more, _)] = waiting(w, "bash"); w.give(more, [0, "more"])
  if [words[3] for _, words in held()] != [[how]] or waiting(w, "reply"): return f"after one step there runs {w.open}"
  w.step("command", "@ada", "/wake")
  if held() or not waiting(w, "reply"): return "it does not go on once a person wakes it"
  give("pass"); w.step("command", "@ada", "/pause minutes=30")
  if [words[3][0]["who"] for _, words in held()] != ["@ada"] or held()[0][1][3][0]["until"] != 2800.0: return f"a person who pauses it for a time is told as {held()}"
  w.say(""); w.now = 2799.0; w.step("tick")
  if waiting(w, "reply"): return "it goes on before its time"
  w.now = 2801.0; w.step("tick")
  if held() or not waiting(w, "reply"): return f"its time is over, and there runs {w.open}"
  give("wake('other'); pause('other', 'too fast', 5)")
  told = [words[-1]["command"] for _, words in waiting(w, "talk")]
  if told != ["/wake", "/pause name= minutes=5 too fast"]: return f"another agent hears {told}"
  for said, sent, reason in ("the tests are red", [], "the tests are red"), ("other too fast", ["/pause name= minutes=0 for ada: too fast"], None):
    before = {id for id, _ in waiting(w, "talk")}; w.step("command", "@ada", f"/pause {said}")
    [(look, _)] = [one for one in waiting(w, "talk") if one[0] not in before]; w.give(look, [{"name": "main"}, {"name": "other"}])
    told = [words[-1]["command"] for id, words in waiting(w, "talk") if id not in before]
    if told != sent or [words[3][0]["why"] for _, words in held()] != [reason] * bool(reason): return f"/pause {said} sends {told} and holds {held()}"
    if held(): w.step("command", "@ada", "/wake")
  w.step("command", "@ada", "/step")
  if held() or waiting(w, "reply"): return f"a step of one that is not paused leaves {w.open}"

def crafted(texts, Walk):
  """The main agent runs the programs of the settings as its own first replies, before it hears anybody, and an agent that another one made runs none of them."""
  for given in {}, {"by": "main"}:
    w = Walk(texts, ["agents"]); w.furb.kits["agents"].settings = {"first_programs": ["tool = 6", "print(tool * 7)"]}
    w.step("created", "main", "haiku", given)
    ran = []
    while found := waiting(w, "first_programs"): [(name, words)] = found; ran += words[:1]; w.give(name, [words[0], 0])
    if ran != ([] if given else ["tool = 6", "print(tool * 7)", "answer()"]): return f"an agent with {given} began with {ran}"
    w.say("")
    if not waiting(w, "reply"): return "the first message is not answered"
    if not given and not any(t[1].strip() == "42" for t in w.furb.history): return f"it does not read what its first programs printed: {w.furb.history}"

def together(texts, Walk):
  """The cost is of all agents and the list of those that live, and an end keeps the past unless it says otherwise."""
  w, give = begun(texts, Walk); give("print(await cost())")
  [(name, _)] = waiting(w, "agents"); w.give(name, all := [{"name": "main", "spent": {"a": 1}}, {"name": "judge", "spent": {"b": 2}, "ended": True}])
  if not any("{'main': {'a': 1}, 'judge': {'b': 2}}" in t[1] for t in w.furb.history + w.furb.inbox): return "the cost is not of both"
  give("print([one['name'] for one in await agents()])"); [(name, _)] = waiting(w, "agents"); w.give(name, all)
  if not any("['main']" in t[1] for t in w.furb.history + w.furb.inbox): return "one that has ended stands in the list"
  give("print(await models())"); [(name, _)] = waiting(w, "models"); w.give(name, [{"name": "one/x", "efforts": ["low"], "ready": True}, {"name": "two", "efforts": [], "ready": False}])
  if not any("{'one/x': ['low']}" in t[1] for t in w.furb.history + w.furb.inbox): return "the models that can answer are not told"
  w, give = begun(texts, Walk); give("retire('a'); retire('b', delete=True)")
  if (got := [words for _, words in waiting(w, "end")]) != [["a", "keep"], ["b", "delete"]]: return f"these end: {got}"

SCENES = {"first programs by the settings": crafted, "a pause": paused, "all agents of a session": together, "copies of one moment": cuts, "a filter with a fault": refused, "an agent for one answer": once, "one that is told all": told_alone, "work that is handed on": hands}

def begun_by(w):
  """The pointer on an agent of the list tells its model, and who began it when that is not main."""
  w.resize(160, 34); w.until("to main +script"); w.type("go\r")
  w.until(r"fixture +sleep .*\ds"); w.rest(0.5)
  w.point(*w.find(r"fixture +sleep .*\ds")); w.until("script  begun by tests")
  w.point(*w.find(r"tests +waits for .*\ds")); w.until("script .*press shows its work")
  assert "by main" not in w.text(), w.text()

WINDOWS = {"begun_by": ("""if me.name == "main": await ask(str, "Prove it", await start_agent("tests"))
elif me.name == "tests": await ask(str, "Make it", await start_agent("fixture"))
else: await bash("sleep 66")""", begun_by)}
