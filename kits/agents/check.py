"""A copy reads of the past exactly what its source picked for it, one moment gives each copy its own cut, and what is handed on or asked once comes home. A wait on what runs is asked about after a while, each time later, and a wait on a person never."""
import json
PROGRAMS = [
  "await start_agent('reader')", "a = fork('me')", "fork('cut', keep=lambda history: history[-3:])", "await start_agent('ready', first_programs=['print(1)', 'await bash(\"timed\")'])", "await fork('x', keep=['none'])",
  "await agents()", "await retire('kid')", "await cost()", "await consult(int, 'myself')", "await consult(int, 'both', fork(keep=lambda history: history[:4]))", "await handover()", "fork('x', keep=len, source='other')",
  "await bash('a listener')", "await asyncio.sleep(9000)",
]
WHO = ', "kept": true'  # an agent that a person begins stays, and one of an agent goes once it has answered: who did it, and no difference of the two doors
WORDS = {("recap", "since"): ("2h", "2h"), ("pause", "name"): ("agent1", "agent1"), ("consult", "answer_type"): ("int", "int"), ("fork", "keep"): ("[]", []), ("handover", "keep"): ("[]", []), ("fork", "source"): ("agent1", "agent1"), ("consult", "who"): ("agent1", "agent1"), ("start_agent", "first_programs"): ("['pass']", ["pass"]), ("fork", "first_programs"): ("['pass']", ["pass"])}
LINES = {
  "/rename text engine": {"name": "text", "new": "engine"}, "/btw why is it so slow": {"question": "why is it so slow"}, "/recap 2h": {"since": "2h"}, "/recap everywhere=yes monday 18:00": {"since": "monday 18:00", "everywhere": True},
  "/pause tests it costs too much": {"name": "tests", "why": "it costs too much"}, "/start_agent judge opus/high": {"label": "judge", "model": "opus/high"}, "/fork judge": {"label": "judge"}, "/consult str which door is it": {"answer_type": "str", "message": "which door is it"},
}
PLANTS = [
  ("an agent that a kit begins costs under no kit", "  if kit := _payer(): given", "  if kit := None: given"),
  ("an agent that a program begins costs under a kit", 'f.f_globals.get("__name__")) in kits else None', 'f.f_globals.get("__name__")) in kits else __name__'),
  ("words to an agent of another session stay here", 'agent, _, session = to.rpartition("@")', 'agent, _, session = "", "", to'),
  ("an agent keeps the model from before the settings changed", "and not _own_model(): _take(", "and False: _take("),
  ("the settings take the model that was named for an agent", "getattr(me, \"own_model\", True)\n", "False\n"),
  ("a model that a person gave to one agent goes with the next change of the settings", "words[:1] != (me.model,): me.own_model = True", "False: pass"),
  ("a second try with the same model makes it the own one", "words[:1] != (me.model,)", "True"),
  ("the settings bring the effort max to each helper", '_take(re.sub(r"/max$", "/high", value))', "_take(value)"),
  ("a question aside stays with the agent", "  _unread(own)\n", ""),
  ("the answer of a question aside stays with the agent", "  finally: loop().call_soon(_unread, own)", "  finally: pass"),
  ("a question aside goes to one that knows nothing", '_begin("btw", me.name,', '_begin("btw", "",'),
  ("each recap begins at the same moment", "asked[who] = now  #", "pass  #"),
  ("what an agent asks itself is told as work", ' and ask.get("who") != one["name"]]', "]"),
  ("one that stands still is told as at work", '", stands still" * bool(one.get("halted"))', '""'),
  ("a recap of all sessions tells this one alone", '"everywhere": everywhere', '"everywhere": False'),
  ("a recap that broke is told as what happened", "json.dumps(given), timeout=60)", "json.dumps(given), timeout=60, ok=None)"),
  ("a list of agents is printed whole", "{_cut(dict(self))}", "{dict(self)}"),
  ("each agent thinks as long as who began it", 're.sub(r"/max$", "/high", me.model)', "me.model"),
  ("an error pauses its agent", "def _pause(name, what,", "@on('done')\ndef _erred(id, value, error): error and _pause('', 'pause', error)\n\ndef _pause(name, what,"),
  ("an agent that nobody uses stays in memory", 'await talk(me.name, end="rest")', "pass"),
  ("the first agent goes to rest", 'return "by" in me.given and not', "return not"),
  ("an agent of a person goes to rest", 'not me.given.get("kept") and ', ""),
  ("an agent with which a person talks goes to rest", 'not getattr(me, "kept", False) and ', ""),
  ("an ask that meets the rest is told as a fault", 'if "so it does not rest now" not in str(why): raise', "raise"),
  ("an agent that may not rest asks for ever at the same pace", 'getattr(me, "refused", 0) + 1', "0"),
  ("an ask that meets the rest ends the clock for good", "for hours\n    _quiet()\n", "for hours\n"),
  ("a chain of agents has no end", 'if not person and 0 < settings["deep"] < deep', "if False"),
  ("a person cannot begin one from a deep agent", "deep = 1 if person else", "deep ="),
  ("a hundred judges work at once", 'while 0 < settings["most"] <= len(_judges)', "while False"),
  ("a judge that ended wakes none that waits", "\n    over.set_result(None)", ""),
  ("an agent begins as many as it likes", "  if not once and not person: _crowded()\n", ""),
  ("one that answered counts as one that works", "to in me.begun: me.begun[to] = False", "to in me.begun: pass"),
  ("one that is asked again counts as one that answered", "if fresh or name in asked]", "if fresh]"),
  ("an agent goes to rest over a clock of its own", " and not any(h._context.get(asking) for _, _, h in loop().timers if not h.cancelled())", ""),
  ("an agent at rest is let go again and again", "me.idle = since, None; start(_rests)", "me.idle = None; start(_rests)"),
  ("an ask in the moment in which an agent goes to rest is told as a fault", "me.idle = since, None; start(_rests)", "start(_rests); start(lambda: setattr(me, 'idle', (me.idle[0], None)))"),
  ("each event begins the time without work again", "since = loop().time() if since is None else since", "since = loop().time()"),
  ("a pause is told as a question", '. /resume goes on", [how], before_reply=True)', '. /resume goes on", [], before_reply=True)'),
  ("a reason is taken for the name of an agent", "if known else _pause(\"\", what, f\"{name} {why}\", minutes)", "if True else None"),
  ("a pause has no end", "loop().call_later(max(0, until", "loop().call_later(1e9 + max(0, until"),
  ("each agent is printed with all that is known of it", "    rows, rest = [], {", "    return list.__repr__(self)\n    rows, rest = [], {"),
  ("a paused agent keeps what a person says to itself", '    a.cancel()\n    me.step = None\n', ""),
  ("what an agent began goes on while it is paused", "  start(_below, how)\n", ""),
  ("what was held with an agent stays so after its end", '  if what == "resume": start(_below)\n', ""),
  ("a word to one agent wakes what it began", '    a.cancel()\n    me.step = None\n', '    _pause("", "resume")\n'),
  ("who waits for a paused agent reads nothing", "  for p in [*asks.values()]: start(_waits_for, p, how)", "  pass"),
  ("the key of a person asks a model of each that waits", "  if asks_now: send", "  if True: send"),
  ("who paused it is named twice", '  if who[0] == "@": why = re.sub', '  if False: why = re.sub'),
  ("one whose model is at its limit is told as at work", "  await _limits(shown)\n", ""),
  ("a wait of a minute is told as a limit", "loop().time() + 600", "0"),
  ("one that runs a command is told as idle", "if owes or runs > 0 else", "if owes else"),
  ("one that waits for an agent is told as at work", "if on and runs <= len(on) else", "if False else"),
  ("a task is cut inside of a word", '(text[:most].rpartition(" ")[0] or text[:most])', "text[:most]"),
  ("who asks a paused agent reads nothing", "  if id in asks and (a := getattr(me, \"paused\", None)) and not a.done(): _waits_for(", "  if False: _waits_for("),
  ("who passed a pause on is told of it", 'p.asker in (me.name, how["who"])', "p.asker == me.name"),
  ("an agent pauses the first one", 'if what == "pause" and who[0] != "@" and "by" not in me.given', "if False"),
  ("an agent that rests is woken to be paused", ' and not one.get("rests")]', "]"),
  ("the word of another agent ends a pause", '  if who[0] != "@" or to[:1] == "@": return\n', ""),
  ("a step wakes the agent for good", 'if kind == "reply" and getattr(me, "step", None): _held', 'if False: _held'),
  ("a copy reads what was left out", "  if cut: _leave(", "  if False: _leave("),
  ("a copy with no name is called as its maker with two numbers", "  if not label: label = me.given[\"by\"] if", "  if not label: label = \"\" if"),
  ("two copies of one moment get one cut", ' if f"{n}" not in _cuts)', ")"),
  ("a cut stays behind in its source", '(_cuts.pop(given.get("cut"), None), name)[1]', "name"),
  ("a copy is taken from its source at another moment", "loop().row if source == me.name else 0", "0"),
  ("work that is handed on loses its words", "await fork(label, _with(owed, keep))", "await fork(label, keep)"),
  ("what an agent left stays for good", "if gone: await bash('cd \"$TMPDIR/../..\"", "if False: await bash('cd \"$TMPDIR/../..\""),
  ("what was used yesterday goes", ' and now - one["at"] > old]', "]"),
  ("the log of an agent goes with its files", " {at}/spares\"", " {at}\""),
  ("the disk is looked through at each word", "  me.cleaned = now\n", ""),
  ("an agent waits for its folder before it asks who can answer", 'if "setup" in asks and _asks in asks["setup"].first_programs: me.who', "if False: me.who"),
  ("a notice that nobody read lets files go", ' or ["agents", note] in inbox)', ")"),
  ("a notice counts from the moment at which it was written", "me.told, me.bounded = True, now\n", "me.told = True\n"),
  ("the bound counts labels and no agents", "me.begun.update({a.result(): True})", "me.begun.update({label: True})"),
  ("a scratch folder is emptied with no word before", "  if told:\n    for size", "  if True:\n    for size"),
  ("what is in use goes from a scratch folder", ' and used == "0": gone', ": gone"),
  ("a look at a scratch folder past its time gives nothing", "timeout=120, ok=None", "timeout=120"),
  ("each empty lock is looked at by itself", '[ "$size" -lt 1024 ] || ', ""),
  ("a build that nobody uses stays on the disk", '"$one"\ndone', '"$one.none"\ndone'),
  ("a cache that is in use goes", " -o -type f -amin -$most", ""),
  ("the caches are looked for at each word", "  me.eyed = now\n", ""),
  ("a disk that is nearly full waits for the hour", "-lt 58593750", "-lt 0"),
  ("a disk with room is looked through each ten minutes", 'elif [ "$due" = 1 ]', "elif true"),
  ("a scratch folder is emptied below its bound", "if left > most and used", "if used"),
  ("one that judges begins as any other", ' | ({"bare": True} if bare else {})', ""),
  ("nobody knows who made an agent", '"by": me.name, ', ""),
  ("the past of an agent that is ended goes with it", '"delete" if delete else "keep"', '"delete"'),
  ("the cost is told of one agent alone", "for one in await agents(ended=True)}", "for one in (await agents(ended=True))[:1]}"),
  ("a reply with no price is told as one that cost nothing", " * (priced < replies)", " * 0"),
  ("an agent of the list begins with no name", "return f\"{self.get('name')}  {_cut(dict(self))}\"", "return repr(_cut(dict(self)))"),
  ("an agent that has ended is told as one that works", ' if ended or not one.get("ended"))', ")"),
  ("a model that nobody can ask is told as ready", ' if one["ready"]}', "}"),
  ("an agent that was asked once stays", "  finally: created.add_done_callback(_ended)", "  finally: pass"),
  ("an agent stays when who asked it was stopped before its creation", "created.program = None", "pass"),
  ("an agent that is not created is told as noise of Python", "await created)", "await asyncio.shield(created))"),
  ("an ask that is handed on is answered by nobody", "    if p.id in asks: answer(got, p.id)\n", "    pass\n"),
  ("a copy that fails leaves its ask in silence", "    if p.id in asks: to_inbox(p.id, f\"{name} gave", "    if p.id in asks: str(f\"{name} gave"),
  ("while the one that goes on lacks a login, the model before stays away", "return _back()\n", "return\n"),
  ("the model before never comes back", "if (loop().time() > one[1] if", "if (False if"),
  ("the model that a person took is taken away again", "if gone and me.model != gone[-1][2]: gone.clear()", "pass"),
  ("two that name each other ask in turn for ever", " or full[4] in (me.model, *(one[0] for one in gone))", ""),
  ("the second of three comes back and never the first", "gone[open_[0]][0], []", "gone[open_[-1]][0], []"),
  ("a reply that was refused leaves the other model there for good", 'id.startswith("reply") and not error', "False"),
  ("any call that ends brings the model back that refuses", 'id.startswith("reply") and not error', "True"),
  ("a person is asked though another model can answer", 'if p.why.startswith("refused"): p.why = ""', "pass"),
  ("a long wait is told to nobody", "    p.unread, p.now, p.asked = True, True, now\n", "    p.asked = now\n"),
  ("a person who thinks is no reason to wait", 'any(a.what[0] != "ask" for a in on)', "on"),
  ("what nobody works on waits as long as the rest", " / (5 if _unworked() else 1)", ""),
  ("a wait that is right is asked about for ever", "* 2 ** min(max(p.idle - 1, 0), 3)", ""),
  ("a program that sleeps for hours is no wait", " or any(one[2].get_context().get(program) in running and not one[2].cancelled() for one in loop().timers)", ""),
  ("the timer of a kit makes a wait on another agent one to ask about", "one[2].get_context().get(program) in running and ", ""),
  ("a command of minutes holds the work", "  a.by.unread = a.by.now = True\n", "  pass\n"),
  ("a command of a kit is told", "a.kit not in kits and ", ""),
  ("a command is named by the program that a kit put before it", 'getattr(a, "command", a.what[1][0]))[:100]', "a.what[1][0])[:100]"),
  ("a command with a timeout of its own holds the work", "a.kit not in kits and ", "a.what[1][2] == 600 and a.kit not in kits and "),
  ("a tail that holds back the output is not named", "if held else", "if 0 else"),
  ("a silent command says nothing of what it used", " if used else \"\")", " if 0 else \"\")"),
  ("a command that no program awaits is told", 'a.by.state == "works" and ', ""),
  ("who asked an agent whose model is full hears nothing", 'send("say", who, ""', '"".format(who, ""'),
  ("a host that fails for a minute is told as a limit", 'or not one.get("waits", "").startswith("limit")', ""),
  ("a wish that is over stands before the last one", 'key=lambda r: r.get("at") or 0)', 'key=lambda r: -(r.get("at") or 0))'),
  ("an agent with a new name is known by its old one", "me.begun.update({new: me.begun.pop(name)}))", "None)"),
  ("two calls at once leave two timers", "  old, me.watch = getattr(me, \"watch\", None), asyncio.current_task()", "  old = getattr(me, \"watch\", None); await asyncio.sleep(0); me.watch = asyncio.current_task()"),
]

def begun(texts, Walk, by=None):
  """An agent with four replies behind it, the first of its session or one that another one began, and a way to run one more program."""
  w = Walk(texts, ["agents"])
  if by: w.step("created", "hand", "haiku", {"by": by})
  w.say("")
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

def called(texts, Walk):
  """A copy that nobody names bears the name of its source, to which the session adds a number, and the copy of a copy does too."""
  w, give = begun(texts, Walk); give("a = fork(); b = fork(source='judge'); c = fork('mine')")
  if (got := [words[0] for _, words in waiting(w, "begin")]) != ["agent1", "judge", "mine"]: return f"the copies are called {got}"
  for name, wants in ("main2", "main"), ("hand", "hand"), ("mainly2", "mainly2"):
    w = Walk(texts, ["agents"]); w.step("created", name, "haiku", {"by": "main"}); w.say("")
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["a = fork()", 100])
    if (got := [words[0] for _, words in waiting(w, "begin")]) != [wants]: return f"a copy of {name} is called {got}"

def half(texts, Walk):
  """A copy of an agent whose first programs still run does the rest of them itself, the one under way too, before it is asked anything."""
  for ends, wants in (0, ["one = 1", "await bash('two')", "three = 3", "answer()"]), (1, ["await bash('two')", "three = 3", "answer()"]), (2, ["await bash('two')", "three = 3", "answer()"]), (9, []):
    w = Walk(texts, ["agents"]); w.step("created", "ready", "haiku", {"by": "main", "first_programs": ["one = 1", "await bash('two')", "three = 3"]})
    def runs(most):
      """The first programs that ran, each with what it began."""
      ran = []
      while len(ran) < most and (found := waiting(w, "first_programs")):
        [(name, words)] = found; ran += words[:1]; w.give(name, [words[0], 0])
        if most == 9: [w.give(job, [0, "ok"]) for job, _ in waiting(w, "bash")]
      return ran
    runs(ends); w.copy({"by": "main"}); ran = runs(9)
    if ran != wants: return f"a copy after {ends} programs of the setup runs {ran}"
    if "setup" in w.furb.asks: return "the setup of the copy never ends"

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

def aside(texts, Walk):
  """A person asks something aside while the agent works. A copy of it answers him and ends, and the agent never reads the question or the answer, also when it broke."""
  for value, error in ("the blue one", None), (None, "it was stopped"):
    w, give = begun(texts, Walk); told, send = [], w.furb.send
    w.furb.send = lambda kind, *words: (told.append(words) if kind == "say" else None, send(kind, *words))[1]
    w.command("/btw which door is it")
    [(name, words)] = waiting(w, "begin")
    if words[1]["source"] != w.furb.me.name: return f"it is no copy of the agent: {words}"
    w.give(name, "btw"); [(name, words)] = waiting(w, "ask")
    if words[0] != "btw" or "which door is it" not in words[2]: return f"it asks {words}"
    give("print('work under way')"); w.give(name, value, error)
    if [words[0] for words in told if (value or error) in words[2]] != ["@ada"]: return f"he is told {told}"
    if [words for _, words in waiting(w, "end")] != [["btw", "keep"]]: return f"after the answer these end: {waiting(w, 'end')}"
    give("print('the work')")
    if "door" in (read := str(w.furb.history + w.furb.inbox)) or (value or error) in read: return f"the agent reads of it: {read[-600:]}"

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
  w, give = begun(texts, Walk); w.step("ask", "ask98", "int", "build the bridge", []); give("pass"); give("await handover(keep=[])")
  [(_, (_, begin))] = waiting(w, "begin"); cut = w.furb.kits["agents"]._cuts[begin["given"]["cut"]]
  if not cut or any(t[0] == "ask98" for t in cut): return f"the copy is told to go on with ask98 and does not read it: {[t[0] for t in cut]}"

def lighter(texts, Walk):
  """An agent that is begun for work never takes the effort max only since who began it has it. One that is told so gets it, and a copy keeps the model of its source, whose cache it reads."""
  w, give = begun(texts, Walk); w.furb.me.model = "opus/max"; give("start_agent('hand'); start_agent('head', 'opus/max'); fork('copy')")
  made = {words[0]: words[1]["model"] for _, words in waiting(w, "begin")}
  if made != {"hand": "opus/high", "head": "opus/max", "copy": ""}: return f"from opus/max these begin: {made}"

def follows(texts, Walk):
  """A new model of the settings is that of each agent for which nobody named one, also of its copies and of those that it began. One that was told its model, at its start or later, keeps it."""
  def born(given, *does):
    w = Walk(texts, ["agents"]); vars(w.furb.me).pop("own_model", None); w.step("created", "kid", "haiku", given); w.say(""); [(name, _)] = waiting(w, "reply")[-1:]
    return w, lambda program: w.give(name, [program, 0])
  for given, program, want in (({"by": "main", "own": False}, "pass", "opus/high"), ({"by": "main", "own": True}, "pass", "haiku"), ({"by": "main"}, "pass", "haiku"), ({"by": "main", "own": False}, "model('sonnet')", "haiku"), ({"by": "main", "own": False}, "model('haiku')", "opus/high")):
    w, give = born(given); give(program); w.step("set", "model", "opus/max")
    if w.furb.me.model != want: return f"begun with {given}, and after {program}, it has {w.furb.me.model} and not {want}"
  for given, want in ({"by": "main", "own": False}, False), ({"by": "main", "own": True}, True), ({}, False):
    w, give = born(given); give("start_agent('hand'); start_agent('head', 'opus'); fork('copy'); fork('other', source='smith')")
    made = {words[0]: words[1]["given"].get("own") for _, words in waiting(w, "begin")}
    if made != {"hand": want, "head": True, "copy": want, "other": None}: return f"one with {given} begins these: {made}"

def erred(texts, Walk):
  """No error pauses an agent. A file that is missing, a call that is refused and one that is cancelled each stand in its next turn, and it is asked again."""
  for code, kind, said in ("await read('gone')", "read", "gone is not there"), ("stop('nobody')", "", "nothing named nobody runs"), ("c = bash('make')\nc.cancel()\nawait c", "", "stopped"):
    w, give = begun(texts, Walk, "main"); give(code)
    if kind: [(name, _)] = waiting(w, kind); w.give(name, None, said)
    if held := [words for _, words in waiting(w, "ask") if words[0] == "@people"]: return f"after {code!r} it waits for people: {held}"
    if not waiting(w, "reply"): return f"after {code!r} nobody is asked again"
    if not any(said in t[1] for t in w.furb.history): return f"after {code!r} its next turn does not say {said!r}"

def paused(texts, Walk):
  """A pause asks no model until somebody wakes the agent, and what runs goes on. A second one changes nothing. It carries what each window shows of it as a state: who, why and until when."""
  w, give = begun(texts, Walk, "main"); w.now = 1000.0; give("job = bash('make')\npause(why='the tests are red'); pause()")
  held = lambda: [(name, words) for name, words in waiting(w, "ask") if words[0] == "@people"]
  how = {"state": "paused", "who": w.furb.me.name, "why": "the tests are red", "until": 0, "wake": "/resume"}
  if [words[3] for _, words in held()] != [[how]]: return f"how it is paused is told as {held()} and not {how}"
  if "/resume" not in held()[0][1][2]: return f"a client that knows no state reads {held()[0][1][2]!r}"
  [(job, _)] = waiting(w, "bash"); w.give(job, [0, "made"]); w.step("message", "other", "", "", "how far are you")
  if waiting(w, "reply") or not held(): return "a model is asked while it is paused, by the word of another agent"
  w.step("command", "@ada", "/step")
  if len(held()) != 1 or len(waiting(w, "reply")) != 1: return f"for a step there runs {w.open}"
  give("a = bash('more')"); [(more, _)] = waiting(w, "bash"); w.give(more, [0, "more"])
  if [words[3] for _, words in held()] != [[how]] or waiting(w, "reply"): return f"after one step there runs {w.open}"
  w.step("command", "@ada", "/resume")
  if held() or not waiting(w, "reply"): return "it does not go on once a person wakes it"
  give("pass"); w.step("command", "@ada", "/pause minutes=30")
  if [words[3][0]["who"] for _, words in held()] != ["@ada"] or held()[0][1][3][0]["until"] != 2800.0: return f"a person who pauses it for a time is told as {held()}"
  w.step("message", "other", "", "", "and now"); w.now = 2799.0; w.step("tick")
  if waiting(w, "reply"): return "it goes on before its time"
  w.now = 2801.0; w.step("tick")
  if held() or not waiting(w, "reply"): return f"its time is over, and there runs {w.open}"
  give("resume('other'); pause('other', 'too fast', 5)")
  told = [words[-1]["command"] for _, words in waiting(w, "talk") if "command" in words[-1]]
  if told != ["/resume", "/pause name= minutes=5 too fast"]: return f"another agent hears {told}"
  for said, sent, reason in ("the tests are red", [], "the tests are red"), ("other too fast", ["/pause name= minutes=0 for ada: too fast"], None):
    before = {id for id, _ in waiting(w, "talk")}; w.step("command", "@ada", f"/pause {said}")
    [(look, _)] = [one for one in waiting(w, "talk") if one[0] not in before]; w.give(look, [{"name": "main"}, {"name": "other"}])
    told = [words[-1]["command"] for id, words in waiting(w, "talk") if id not in before and "command" in words[-1]]
    if told != sent or [words[3][0]["why"] for _, words in held()] != [reason] * bool(reason): return f"/pause {said} sends {told} and holds {held()}"
    if held(): w.step("command", "@ada", "/resume")
  w.step("command", "@ada", "/step")
  if held() or waiting(w, "reply"): return f"a step of one that is not paused leaves {w.open}"
  for before in "", "/step":
    w.step("command", "@ada", "/pause"); w.step("message", "other", "", "", f"news {before}")
    if before: w.step("command", "@ada", before)
    if not held(): return f"it is not paused after {before}"
    w.say("")
    if held() or len(waiting(w, "reply")) != 1: return f"a person speaks to it after {before or '/pause'}, and there runs {w.open}"
    if not any("The pause is over" in t[1] for t in w.furb.history[-6:] + w.furb.inbox): return "nobody is told that the pause is over"
    give("say('here')")

def held_below(texts, Walk):
  """A pause goes on to what the agent began, and /resume lets all of it go on. A word of a person wakes the agent alone and says so. Another agent that waits for it reads that it is paused, also when it asks later. The first agent of a session is paused by a person alone."""
  held = lambda w: [words for _, words in waiting(w, "ask") if words[0] == "@people"]
  def looked(w):
    """The commands that go to others once the list of agents came."""
    before = {id for id, _ in waiting(w, "talk")}
    for look, _ in waiting(w, "agents"): w.give(look, [{"name": me}, {"name": "judge", "by": me}, {"name": "asleep", "by": me, "rests": True}, {"name": "deep", "by": "judge"}])
    return {words[0]: words[-1]["command"] for id, words in waiting(w, "talk") if id not in before}
  w, give = begun(texts, Walk); me = w.furb.me.name; give("pause()")
  if held(w) or not any(f"only a person can pause {me}" in t[1] for t in w.furb.history): return "the first agent pauses itself"
  w.step("command", "judge", "/pause")
  if held(w): return "another agent pauses the first one"
  w.step("command", "@ada", "/pause name= minutes=30 too fast")
  if not held(w): return "a person cannot pause the first agent"
  if (told := looked(w)) != {"judge": "/pause name= minutes=30 for ada: too fast"}: return f"with a pause of the first agent these are told {told}"
  w.say("")
  if held(w) or looked(w): return "a word to one agent wakes others"
  if not any("What I began stays paused" in t[1] for t in w.furb.history + w.furb.inbox): return "nobody is told that the others stay paused"
  w.step("command", "@ada", "/resume")
  if (told := looked(w)) != {"judge": "/resume"}: return f"one /resume tells {told}"
  w, give = begun(texts, Walk, "main"); said, step = [], w.kernel.step
  def heard(data): got = step(data); said.extend((c[0], c[2], str(c)) for c in json.loads(got)["calls"] if c[0] in ("say", "talk") and "is paused by" in str(c)); return got
  w.kernel.step = heard; told = lambda: said
  w.step("ask", "ask90", "int", "one", [], "look"); w.step("ask", "ask91", "int", "two", [], "main")
  w.step("command", "main", "/pause name= minutes=0 for ada: too fast")
  if [one[:2] for one in told()] != [("talk", "look")]: return f"of who waits for it these are told {told()}"
  w.step("ask", "ask92", "int", "three", [], "window")
  if [one[:2] for one in told()] != [("talk", "look"), ("say", "window")]: return f"of who asks a paused agent these are told {told()}"
  w2, _ = begun(texts, Walk); w2.step("command", "@ada", "/pause name= minutes=0 for ada: too fast")
  if held(w2)[0][3][0]["why"] != "too fast": return f"who paused it is named twice: {held(w2)}"
  if "hand is paused by main: for ada: too fast" not in told()[0][2]: return f"who waits reads {told()[0][2]}"
  w, give = begun(texts, Walk); give("say('here')"); w.step("command", "pump", "/run pass  # pump is paused")
  if waiting(w, "reply") or "pump is paused" not in str(w.furb.inbox): return f"that another agent is paused asks a model, or is lost: {w.open}"

def crafted(texts, Walk):
  """The main agent runs the programs of the settings as its own first replies, before it hears anybody, and an agent that another one made runs none of them."""
  for given in {}, {"by": "main"}:
    w = Walk(texts, ["agents"]); w.furb.kits["agents"].settings = {**w.furb.kits["agents"].settings, "rest": -1, "first_programs": ["tool = 6", "print(tool * 7)"]}
    w.step("created", "main", "haiku", given)
    ran = []
    while found := waiting(w, "first_programs"): [(name, words)] = found; ran += words[:1]; w.give(name, [words[0], 0])
    if ran != ([] if given else ["tool = 6", "print(tool * 7)", "answer()"]): return f"an agent with {given} began with {ran}"
    w.say("")
    if not waiting(w, "reply"): return "the first message is not answered"
    if not given and not any(t[1].strip() == "42" for t in w.furb.history): return f"it does not read what its first programs printed: {w.furb.history}"

def limited(texts, Walk):
  """The model of an agent is at its limit until tomorrow, and the list says so. One that writes, and one that waits for some minutes, are at work."""
  w, give = begun(texts, Walk); give("print(await agents())"); [(name, _)] = waiting(w, "agents")
  owes = lambda n: {"ask9": {"text": "look at the beds", "who": "main", "waits": [f"reply{n}"]}}
  w.give(name, [{"name": "pump", "born": "old pump", "open": 1, "asks": owes(7)}, {"name": "beds", "open": 1, "asks": owes(8)}, {"name": "door", "open": 1, "asks": owes(9)}])
  [(name, words)] = waiting(w, "bash")
  if "'old pump/jobs/reply7/out'" not in words[0]: return f"it looks for the reply with {words[0]}"
  w.give(name, [0, 'old pump/jobs/reply7/out\n{"until": 90000, "waits": "limit: the week is used up"}\nbeds/jobs/reply8/out\n{"text": "print(1)"}\ndoor/jobs/reply9/out\n{"waits": "limit: too many at once", "until": 60}\n'])
  read_ = next((t[1] for t in w.furb.history + w.furb.inbox if t[0][:5] == "from " and "look at the beds" in t[1]), "").strip().split("\n")
  if read_ != ["pump  waits for its model until Fri 02 Jan 01:00 UTC    0k  limit: the week is used up | look at the beds", "beds  at work    0k  look at the beds", "door  at work    0k  look at the beds"]: return f"who waits for a model is told as {read_}"

def together(texts, Walk):
  """The cost is of all agents and the list of those that live, and an end keeps the past unless it says otherwise."""
  w, give = begun(texts, Walk); give("print(await cost())")
  none = dict.fromkeys(("replies", "read", "written", "new", "out", "usd", "priced", "plan"), 0)
  [(name, _)] = waiting(w, "agents"); w.give(name, all := [{"name": "main", "spent": {"a": {**none, "replies": 2, "read": 3, "out": 2, "usd": .5, "priced": 1, "plan": 1}, "c": none}}, {"name": "judge", "spent": {"b": none}, "ended": True}])
  read_ = next((t[1] for t in w.furb.history + w.furb.inbox if "'judge': 'b, 0 replies" in t[1]), "")
  if any(part not in read_ for part in ("{'main': 'a, 2 replies: 3 tokens read from the cache, 0 written to it, 0 read beside it, 2 put out. 100% of the input came from the cache. $0.50 at list price, on a subscription, and 1 replies told no price.", "In all: $0.50", "No price is known.'}")): return f"the cost of both is told as {read_ or w.furb.inbox[-1:]}"
  give("print([one['name'] for one in await agents()])"); [(name, _)] = waiting(w, "agents"); w.give(name, all)
  if not any("['main']" in t[1] for t in w.furb.history + w.furb.inbox): return "one that has ended stands in the list"
  give("got = await agents(); print(got, len(got[0]['asks']['ask9']['text']))"); [(name, _)] = waiting(w, "agents"); w.give(name, [{"name": "main", "ended": False, "model": "haiku", "used": 41000, "asks": {"ask9": {"text": "a word " * 90}}}, {"name": "helper", "asks": {}}, *({"name": f"judge{n}", "rests": True, "asks": {}} for n in range(150))])
  read_ = next((t[1] for t in w.furb.history + w.furb.inbox if "main  at work  haiku  41k  a word" in t[1]), "")
  if not read_.endswith("... 630") or "\nIdle, 1: helper\nAt rest until a word comes, 150: judge0, judge1" not in read_ or len(read_) > 900: return f"a list of agents is printed as {read_ or w.furb.inbox[-1:]}"
  give("print(await agents())"); [(name, _)] = waiting(w, "agents"); w.give(name, [{"name": "main", "open": 1, "asks": {}}, *({"name": f"old{n}", "ended": 5.0} for n in range(7))])
  if not any("Ended, 7: await agents(ended=True) tells them" in t[1] and "old1" not in t[1] for t in w.furb.history + w.furb.inbox): return f"a list of those that live hides that seven ended: {w.furb.inbox[-1:]}"
  give("print(await agents())"); [(name, _)] = waiting(w, "agents"); w.give(name, [{"name": "main", "open": 3, "asks": {}}, {"name": "pump", "open": 1, "asks": {"ask9": {"text": "look at the beds", "who": "main"}}}, {"name": "beds", "asks": {"ask8": {"text": "count " * 30, "who": "door"}}}, {"name": "door", "open": 1, "asks": {}}])
  if (read_ := next((t[1] for t in w.furb.history + w.furb.inbox if t[0][:5] == "from " and "look at the beds" in t[1]), "").strip().split("\n")) != ["main  at work    0k  " + ("2" if w.furb.me.name == "main" else "3") + " calls", "pump  at work    0k  look at the beds", "beds  at work    0k  " + "count " * 9 + "count …", "door  waits for beds    0k"]: return f"who works and who waits is told as {read_}"
  give("print((await agents())[0])"); [(name, _)] = waiting(w, "agents"); w.give(name, [{"name": "main", "ended": False, "asks": {"ask9": {"text": "a word " * 90}}}])
  if not any(" ...'}}}" in t[1] and len(t[1]) < 300 for t in w.furb.history[-3:] + w.furb.inbox): return f"an agent of the list is printed whole: {w.furb.inbox[-1:]}"
  give("print('first', str((await agents())[0]).split()[0])"); [(name, _)] = waiting(w, "agents"); w.give(name, [{"at": 1.5, "name": "judge", "asks": {}}])
  if not any("first judge" in t[1] for t in w.furb.inbox + w.furb.history[-3:]): return f"the first word of an agent of the list is not its name: {w.furb.inbox[-1:]}"
  give("print(await models())"); [(name, _)] = waiting(w, "models"); w.give(name, [{"name": "one/x", "efforts": ["low"], "ready": True}, {"name": "two", "efforts": [], "ready": False}])
  if not any("{'one/x': ['low']}" in t[1] for t in w.furb.history + w.furb.inbox): return "the models that can answer are not told"
  w, give = begun(texts, Walk); give("retire('a'); retire('b', delete=True)")
  if (got := [words for _, words in waiting(w, "end")]) != [["a", "keep"], ["b", "delete"]]: return f"these end: {got}"

def unused(texts, Walk):
  """An agent that another one began rests once its last ask is answered, at once or after the time that is set, and nothing that a kit does begins that time again. The first agent, one that a person began or talks with, one that a kit keeps and one with work of its own stay."""
  def begins(given, **more):
    w = Walk(texts, ["agents"]); w.kits["agents"][2] = {**w.kits["agents"][2], "rest": 60, "long_command": 0, **more}; w.step("kit", *w.kits["agents"]); w.step("created", "judge", "haiku", given)
    def give(code): w.give(waiting(w, "reply")[0][0], [code, 100])
    return w, give
  def asked(w): w.step("ask", f"ask{900 + w.rows}", "int", "from main", [])
  made = {"by": "main"}
  for given, more in ({}, {}), (made, {"rest": -1}), ({"by": "main", "kept": True}, {}):
    w, give = begins(given, **more); asked(w); give("answer(1)")
    if w.clock is not None: return f"with {given} and {more} a clock runs to {w.clock}"
  w, give = begins(made); w.say(""); give("pass"); asked(w); give("answer(1)")
  if w.clock is not None: return f"after a word of a person the clock runs to {w.clock}"
  w, give = begins(made); asked(w); give("me.kept = True\nanswer(1)")
  if w.clock is not None: return f"one that a kit keeps rests at {w.clock}"
  w, give = begins(made, rest=0); asked(w); give("answer(1)")
  if w.clock != 5: return f"with no time set the clock runs to {w.clock}"
  w.tick()
  if [words for _, words in waiting(w, "end")] != [["judge", "rest"]]: return f"with no time set it ends by {waiting(w, 'end')}"
  w, give = begins(made, rest=0); asked(w); give("answer(1)"); w.tick(); w.give(waiting(w, "end")[0][0], None, "judge works, so it does not rest now")
  if w.clock is None: return "after a rest that an ask met no clock runs"
  if any("does not rest" in t[1] for t in w.furb.history + w.furb.inbox): return "an ask that came meanwhile is told as a fault of the rest"
  waited = []
  for _ in range(3): waited.append(w.clock - w.now); w.tick(); w.give(waiting(w, "end")[0][0], None, "judge works, so it does not rest now")
  if waited != [10, 20, 40]: return f"an agent that may not rest asks again after {waited} s"
  w, give = begins(made, rest=0); w.step("kit", "hears", "@on('ask')\nasync def _hears(*_): bash('look')", {}); asked(w); give("answer(1)")
  for name, _ in waiting(w, "bash"): w.give(name, [0, ""])
  w.now = 6.0; asked(w)
  if any("Traceback" in t[1] for t in w.furb.history + w.furb.inbox): return "an ask in the moment in which it goes to rest is a fault"
  w, give = begins(made); asked(w); w.now = 500.0; give("await bash('make')")
  if w.clock != 900.0: return f"while it works, where it is asked about a long wait alone, the clock runs to {w.clock}"
  [(job, _)] = waiting(w, "bash"); w.give(job, [0, "made"]); w.now = 1000.0; give("answer(1)")
  if w.clock != 4600.0: return f"after its answer the clock runs to {w.clock}"
  w.now = 2000.0; w.step("kit", *w.kits["agents"])
  if w.clock != 4600.0: return f"after a new text of a kit the clock runs to {w.clock}"
  w.now = 3000.0; asked(w); give("answer(2)")
  if w.clock != 6600.0 or waiting(w, "end"): return f"after another ask the clock runs to {w.clock}, and {waiting(w, 'end')}"
  w.tick()
  if [words for _, words in waiting(w, "end")] != [["judge", "rest"]] or w.clock is not None: return f"after its time {waiting(w, 'end')}, and the clock runs to {w.clock}"
  w.give(waiting(w, "end")[0][0], True); w.step("kit", *w.kits["agents"])
  if w.clock is not None or waiting(w, "end"): return f"while it rests the clock runs to {w.clock}"
  w.now = 9000.0; asked(w); give("answer(3)")
  if w.clock != 12600.0: return f"after an ask that woke it the clock runs to {w.clock}"
  w, give = begins(made); asked(w); give("asyncio.get_running_loop().call_later(9000, print)\nanswer(1)")
  if w.clock != 9000: return f"beside a clock of its own program its time runs to {w.clock}"
  w, give = begins(made); asked(w); give("bash('serve')\nanswer(1)")
  if w.clock != 900.0: return f"beside a command that it left to run the clock runs to {w.clock}"

def crowd(texts, Walk):
  """One agent began 43 readers for one list, and nobody ended those that had answered. Six may owe an answer at once: one more is refused with their names, one that answered is free again, consult() waits for a place, and a person begins as many as he likes."""
  w, give = begun(texts, Walk); give("got = asyncio.create_task(asyncio.wait([asyncio.create_task(consult(int, f'is it {n}')) for n in range(14)]))")
  answered = 0
  while found := waiting(w, "begin") + waiting(w, "ask"):
    if len(found) > 6: return f"{len(found)} judges work at once"
    name, words = found[0]
    if words[0] == "consult": w.give(name, f"consult{answered}")
    else: w.give(name, 1); answered += 1
  if answered != 14: return f"of 14 judges {answered} answered"
  w, one = begun(texts, Walk)
  def give(code): w.say(""); one(code)  # a person speaks, else replies that bring nothing new end in a question to him
  give("[start_agent(f'a{n}') for n in range(6)]\nstart_agent('more')")
  if len(waiting(w, "begin")) != 6 or not any("6 agents that you began have not answered yet: a0 (" in t[1] for t in w.furb.history + w.furb.inbox): return f"these begin: {waiting(w, 'begin')}, and it reads {w.furb.history[-2:]}"
  for name, words in waiting(w, "begin"): w.give(name, words[0])
  give("one = ask(int, 'how many', 'a0')"); w.give(waiting(w, "ask")[0][0], 1); give("start_agent('more')")
  if [words[0] for _, words in waiting(w, "begin")] != ["more"]: return f"after an answer these begin: {waiting(w, 'begin')}"
  w.give(waiting(w, "begin")[0][0], None, "that name is taken"); give("start_agent('next')")
  if [words[0] for _, words in waiting(w, "begin")] != ["next"]: return "one that could not begin keeps a place"
  w.give(waiting(w, "begin")[0][0], None, "that name is taken")
  give("two = ask(int, 'and now', 'a0')\nstart_agent('last')")
  if "last" in str(waiting(w, "begin")): return "one that is asked again takes no place"
  w.step("command", "@ada", "/start_agent mine")
  if [words[1]["given"].get("kept") for _, words in waiting(w, "begin") if words[0] == "mine"] != [True]: return f"a person begins {waiting(w, 'begin')}"
  w, one = begun(texts, Walk); give("[start_agent('reader') for n in range(6)]\nstart_agent('reader')")
  if len(waiting(w, "begin")) != 6: return f"of one label {len(waiting(w, 'begin'))} begin at once"
  for n, (name, _) in enumerate(waiting(w, "begin")): w.give(name, f"reader{n or ''}")
  give("start_agent('reader')")
  if waiting(w, "begin"): return "six agents of one label count as one"
  for n in range(6): give(f"one = ask(int, 'how many', 'reader{n or ''}')"); w.give(waiting(w, "ask")[0][0], 1)
  give("start_agent('reader')")
  if len(waiting(w, "begin")) != 1: return "six that answered hold up one more, since the session gave them other names"

def early(texts, Walk):
  """An agent that begins asked who can answer only once it had looked at its folder, and then waited 4 s for it on a busy machine."""
  w = Walk(texts, ["agents"], starts="main")
  asks_ = lambda: [name for name, _ in waiting(w, "models")]
  if len(asks_()) != 1: return f"at its start {len(asks_())} look for models runs"
  w.give(asks_()[0], [{"name": "small", "efforts": ["low"], "ready": True}])
  for _ in range(9):
    if asks_(): return "it asks again who can answer"
    if not (left := [n for n, a in w.open.items() if a[0] in ("read", "first_programs")]): break
    w.give(left[0], [w.open[left[0]][2][0], 0] if w.open[left[0]][0] == "first_programs" else "README.md\n")
  if "small" not in "".join(t[1] for t in w.furb.history + w.furb.inbox): return "it reads nothing of who can answer"

def bounded(texts, Walk):
  """The scratch folder of an agent that lives has a bound: it reads what is large there, and a day later the oldest that nobody touched goes, until the folder is under it."""
  import os, pathlib, subprocess, tempfile
  w, day, big = Walk(texts, ["agents"]), 86400, 1024 * 1024
  w.step("created", "main", "haiku", {}); w.say("")
  looks = lambda: [(name, words[0]) for name, words in waiting(w, "bash") if "du -sk" in words[0] or "rm -rf -- " in words[0]]
  read = lambda: "\n".join(t[1] for t in w.furb.history + w.furb.inbox if t[0] == "agents")
  if looks(): return "a new agent looks at its folder"
  rows = f"{big} 0 old\n{big} 1 in use\n{big} 0 a b\n{big} 0 new\n"
  w.now += day + 1; w.say("")
  if len(looks()) != 1: return f"after a day it looks {len(looks())} times"
  with tempfile.TemporaryDirectory() as room:
    for name, size in ("a b", 2 ** 21), ("uv-1.lock", 1), ("two\nlines", 2 ** 21): (pathlib.Path(room) / name).write_bytes(b"x" * size)  # one that goes during the look has no size, as the last
    said = subprocess.run(["bash", "-c", looks()[0][1]], env={**os.environ, "TMPDIR": room}, capture_output=True, text=True).stdout.splitlines()
  if [row.split(" ", 2)[1:] for row in said] != [["1", "a b"]] or not said[0].split()[0].isdigit(): return f"of a folder with a name that has no size it is told {said}"
  w.give(looks()[0][0], [124, rows + "it ran past its time"])
  if looks(): return f"this goes before a word of it: {looks()}"
  w.now += 3 * day; w.say("")
  if looks(): return f"after a weekend at rest it goes on before it read a word of it: {looks()}"
  if "holds 4.0 GB and may hold 2" not in read() or "in use 1.0" not in read(): return f"it reads {read()!r}"
  w.now += 3600; w.say("")
  if looks(): return "it looks again within the day"
  [told] = [t for t in w.furb.history + w.furb.inbox if t[0] == "agents"]; w.furb.inbox.append(told); w.now += day; w.say("")
  if looks(): return f"what stands unread before a paused agent counts as read: {looks()}"
  w.furb.inbox[:] = [t for t in w.furb.inbox if t is not told]
  w.now += day + 1; w.say(""); w.give(looks()[0][0], [0, rows])
  if [words.partition("rm -rf -- ")[2] for _, words in looks()] != ["./old './a b'"]: return f"these go: {looks()}"
  w.give(looks()[0][0], [0, ""])
  if "went from $TMPDIR, as you read a day ago: old, a b" not in read(): return f"it reads {read()!r}"
  w.now += day + 1; w.say(""); w.give(looks()[0][0], [0, rows])
  if looks(): return "what is over the bound again goes with no word of it"

def swept(texts, Walk):
  """A cache in a scratch folder goes once nobody built in it or read it for six hours, also that of an agent at rest, and after one hour while the disk is nearly full. One in use stays, and so does all that no program can make again."""
  import os, pathlib, subprocess, tempfile, time
  w = Walk(texts, ["agents"]); w.step("created", "main", "haiku", {}); w.say("")
  looks = lambda: [words[0] for _, words in waiting(w, "bash") if "CACHEDIR.TAG" in words[0]]
  if looks(): return "a new session looks for caches"
  w.now += 601; w.say(""); w.say("")
  if len(looks()) != 1: return f"after ten minutes it looks {len(looks())} times"
  w.now += 3001; w.say(""); w.say("")
  if len(looks()) != 2: return f"after an hour it looks {len(looks())} times"
  between, hourly = looks()
  kept = ["main/jobs/CACHEDIR.TAG", "main/tmp/read/CACHEDIR.TAG", "main/tmp/read/door", "main/tmp/words", "rose/tmp/a b/src", "rose/tmp/built/CACHEDIR.TAG", "rose/tmp/built/debug/door"]
  every = sorted([*kept, "rose/tmp/a b/target/CACHEDIR.TAG", "rose/tmp/a b/target/debug/door"])
  for command, free, hours, wants in (hourly, 90, 7, kept), (hourly, 90, 2, every), (between, 90, 7, every), (between, 50, 2, kept), (between, 50, 0.5, every):
    with tempfile.TemporaryDirectory() as room, tempfile.TemporaryDirectory() as tools:
      (disk := pathlib.Path(tools) / "df").write_text(f"#!/bin/sh\necho 'Filesystem 1024-blocks Used Available Capacity Mounted on'\necho '/dev/disk3s5 1942700360 1700000000 {free * 10 ** 9 // 1024} 96% /System/Volumes/Data'\n"); disk.chmod(0o755)
      root, old = pathlib.Path(room), time.time() - hours * 3600
      for path in every: (root / path).parent.mkdir(parents=True, exist_ok=True); (root / path).write_text("x")
      for one in [*root.rglob("*")][::-1]: os.utime(one, (old, old))
      os.utime(root / "rose/tmp/built/debug/door", (old, time.time())); os.utime(root / "main/tmp/read/door", (time.time(), old))
      subprocess.run(["bash", "-c", command], env={**os.environ, "TMPDIR": f"{root}/main/tmp", "PATH": f"{tools}:{os.environ['PATH']}"}, check=True)
      stays_ = sorted(str(one.relative_to(root)) for one in root.rglob("*") if one.is_file())
    if stays_ != wants: return f"with {free} GB free and caches that rest for {hours} h these stay: {stays_}, and not {wants}"
  for given, most in ({"by": "main"}, 2), ({}, -1):
    w = Walk(texts, ["agents"]); w.kits["agents"][2] = {**w.kits["agents"][2], "scratch": most, "rest": -1}; w.step("kit", *w.kits["agents"]); w.step("created", "main", "haiku", given); w.say(""); w.now += 3601; w.say("")
    if looks(): return f"with {given} and a bound of {most} it looks for caches"

def cleaned(texts, Walk):
  """What agents that nobody uses any more left on the disk goes by itself after the days that are set, once a day at the word of somebody to the first agent, and the log of each stays."""
  w, day = Walk(texts, ["agents"]), 86400
  w.step("created", "main", "haiku", {}); w.say("")
  if waiting(w, "agents"): return "a new session looks for what is old"
  w.now = 30.0 * day; w.say("")
  [(name, _)] = waiting(w, "agents")
  w.give(name, [{"name": n, "at": at * day, "ended": ended, "rests": rests} for n, at, ended, rests in (("main", 1.0, False, None), ("old", 1.0, True, None), ("idle", 2.0, False, 2.0), ("new", 29.0, True, None), ("busy", 1.0, False, None), ("a b", 1.0, True, None))])
  if [words for _, words in waiting(w, "end")] != [["idle", "keep"]]: return f"these end: {waiting(w, 'end')}"
  w.give(waiting(w, "end")[0][0], True)
  [(_, words)] = [one for one in waiting(w, "bash") if "/spares" in one[1][0]]; went = [row.partition("rm -rf ")[2] for row in words[0].split("\n")[1:]]
  if went != [f"{at}/tmp {at}/jobs {at}/spares" for at in ("./old", "./idle", "'./a b'")]: return f"these go: {went}"
  w.now += 3600; w.say("")
  if waiting(w, "agents"): return "it looks again within the day"
  for given, days in ({"by": "main"}, 7), ({}, -1):
    w = Walk(texts, ["agents"]); w.kits["agents"][2] = {**w.kits["agents"][2], "clean": days, "rest": -1}; w.step("kit", *w.kits["agents"]); w.step("created", "main", "haiku", given); w.now = 30.0 * day; w.say("")
    if waiting(w, "agents"): return f"with {given} and {days} days it looks for what is old"

def recapped(texts, Walk):
  """recap() asks its own program wherever the agent works, and what breaks there raises with what it said."""
  for code, got, reads in (0, "Since Thu 09:00, 2 h ago", "SAID Since Thu 09:00"), (1, "no room is left", "/kits/agents/look.py\nno room is left"):
    w = Walk(texts, ["agents"]); w.step("ask", "ask99", "int", "work", [])
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["me.cwd = '/elsewhere'\nprint('SAID', await recap('2h', everywhere=True))", 100])
    runs = [(n, a[2]) for n, a in w.open.items() if a[0] == "bash"]
    if len(runs) != 1 or "/kits/agents/look.py" not in runs[0][1][0] or json.loads(runs[0][1][1]) != {"since": "2h", "everywhere": True}: return f"it began {runs}"
    w.give(runs[0][0], [code, got])
    told = "\n".join(text for _, text in w.furb.history + w.furb.inbox)
    if reads not in told: return f"the agent reads {told[-300:]}"

def wished(texts, Walk):
  """recap() gives its program the last wish of whoever asks, by the kit that keeps it, with what came of it."""
  w = Walk(texts, ["agents", "wishes"]); w.step("ask", "ask99", "int", "work", [])
  w.furb.me.wishes["text"] = "".join("\n[[wish]]\n" + "".join(f"{k} = {json.dumps(v)}\n" for k, v in one.items()) for one in (
    {"id": "wish2", "who": "@eve", "state": "open", "words": "a red door", "at": 5000, "with": ["judge", "beds"]}, {"id": "wish1", "who": "@ada", "state": "done", "words": "a blue one", "at": 4000}))
  kept = w.furb.me.wishes["text"]
  while not waiting(w, "reply"): name, (kind, *_) = next(iter(w.open.items())); w.give(name, [] if kind == "files" else [0, ""])  # the first look of that kit finds no list
  w.furb.me.wishes["text"] = kept; w.give(waiting(w, "reply")[0][0], ["print('SAID', await recap())", 100]); w.give(waiting(w, "agents")[0][0], [])
  given = [json.loads(words[1]) for _, words in waiting(w, "bash") if "/kits/agents/look.py" in words[0]]
  if [one.get("wish") for one in given] != [{"words": "a red door", "state": "open", "result": "", "with": "judge, beds"}]: return f"it is given {given}"

def renamed(texts, Walk):
  """An agent that this one began is known to it by its new name once it has that one, and keeps the old one when that fails."""
  for fault, knows in (None, "umpire"), ("the name is taken", "judge"):
    w, give = begun(texts, Walk); give("await start_agent('judge')"); w.give(waiting(w, "begin")[0][0], "judge")
    if [*w.furb.me.begun] != ["judge"]: return f"it began {w.furb.me.begun}, so this proves nothing"
    w.say(""); give("rename('judge', 'umpire')")
    w.give(next(n for n, (verb, _, words) in w.open.items() if verb == "talk" and "rename" in words[1]), None if fault else "umpire", fault)
    if [*w.furb.me.begun] != [knows]: return f"after {fault or 'the new name'} it knows {w.furb.me.begun}"

def stands(texts, Walk):
  """/recap alone says what each agent owes to others, and the next time it begins where he asked last. His last wish comes from the kit that keeps it, and with no such kit he reads the rest."""
  w = Walk(texts, ["agents"]); w.now, seen = 5000, []
  asks = {"ask1": {"text": "Paint the door", "who": "main"}, "ask2": {"text": "What stays?", "who": "smith"}, "room": {"text": "", "who": ""}}
  for _ in range(2):
    w.command("/recap")
    talk = next((n for n, a in w.open.items() if a[0] == "talk"), None)
    if not talk: return f"it asks nobody what is in work: {w.open}"
    w.give(talk, [{"name": "smith", "asks": asks, "halted": "no kit answers"}, {"name": "idle", "asks": {}}])
    name, words = next((n, a[2]) for n, a in w.open.items() if a[0] == "bash")
    seen.append(json.loads(words[1])); w.give(name, [0, "Since Thu"]); w.now += 60
  if seen[0] != {"since": "today", "everywhere": False, "work": [["smith, stands still", ["Paint the door"]]], "wish": None}: return f"it is asked {seen[0]}"
  if seen[1]["since"] != 5000: return f"the next time begins at {seen[1]['since']}"

def chained(texts, Walk):
  """Each agent began the next one, 428 in 16 minutes, and the bound on those that one agent began met none of them."""
  for code in "await start_agent('next')", "await fork('next')", "await consult(int, 'work')":
    for deep, person, want in (None, False, 1), (4, False, 5), (5, False, None), (5, True, 1):
      w = Walk(texts, ["agents"]); w.furb.me.given = {} if deep is None else {"by": "above", "deep": deep}
      if person: w.command("/start_agent next")
      else: w.step("ask", "ask99", "int", "work", []); w.give(waiting(w, "reply")[0][0], [code, 100])
      begun = [begin["given"]["deep"] for _, (_, begin) in waiting(w, "begin")]
      if begun != [want] * bool(want): return f"{code} of one that stands {deep} deep begins {begun} and not {want}"
      if not want and "he shares it out" not in "".join(t[1] for t in w.furb.history + w.furb.inbox): return f"{code} is refused with no way on"

def carried(texts, Walk):
  """What an agent says to one of another session goes there by a command, and it reads why when that fails. Words to its own session need none."""
  w = Walk(texts, ["agents"]); w.step("ask", "ask99", "int", "work", [])
  w.give(waiting(w, "reply")[0][0], ["say('it is \"done\"', 'main@s 2', about='a.py:3'); say('here', 'smith'); say('all', '@people')", 100])
  runs = waiting(w, "bash")
  if [[*words[:2]] for _, words in runs] != [["furb --in 's 2' say \"$(cat)\"", '@main (about a.py:3) it is "done"']]: return f"it began {runs}"
  w.give(runs[0][0], [1, "no session is named s 2"])
  told = "\n".join(text for _, text in w.furb.history + w.furb.inbox)
  if "no session is named s 2" not in told: return f"the agent reads {told[-300:]}"

def waits(texts, Walk):
  """A listener that wakes in hours: the agent is asked after 15 minutes, then 30, 60 and 120, and a new call begins the count again."""
  for program in "await bash('a listener', timeout=90_000)", "await asyncio.sleep(90_000)":
    w = Walk(texts, ["agents"]); w.step("ask", "ask9", "int", "work", [])
    reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
    w.give(reply(), [program, 100]); began, seen = w.now, []
    for _ in range(4):
      while not reply():
        if w.clock is None or w.clock - began > 90_000: return f"{program}: after {seen} minutes nobody asks"
        w.tick()
      seen.append((w.now - began) / 60); w.give(reply(), ["pass", 100])
    if seen != [15, 45, 105, 225]: return f"{program}: the questions come after {seen} minutes"

def looks(texts, Walk):
  """A command that a program awaits gives one turn after a minute with what it wrote, also when it has a timeout of its own, and none when its agent knows already that it runs, when a kit began it, or once it ended."""
  def play(program, wrote="3 of 90 tests"):
    w = Walk(texts, ["agents"]); w.step("kit", "lent", "async def checks(): return await bash('npm test')", {}); w.step("ask", "ask9", "int", "work", []); began = w.now
    open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
    w.give(open_("reply")[0], [program, 100])
    while not (more := [n for n in open_("bash") if "/out" in w.open[n][2][0]]) and w.clock is not None and w.clock - began < 800: w.tick()
    if not more: return w, None
    w.give(more[0], [0, wrote])
    if not wrote: w.give(next(n for n in open_("bash") if "ps -" in w.open[n][2][0]), [0, "7 201.36 12"])
    return w, w.now - began
  for program in "print(await bash('npm test', timeout=1200))", "print(await bash('npm test'))":
    w, at = play(program)
    if at is None or not 59 < at < 62: return f"{program} is looked at after {at} s"
  if "3 of 90 tests" not in str([a[2] for a in w.open.values() if a[0] == "reply"]): return "its agent gets no turn with what it wrote"
  if "`| tail` holds it back" not in str([a[2] for a in play("print(await bash('npm test 2>&1 | tail -80'))", "")[0].open.values() if a[0] == "reply"]): return "nobody says why nothing is seen of a command behind a tail"
  if "nothing yet. What runs of it used 7 s of the processor, and the load of the machine is 201 on 12 cores." not in str([a[2] for a in play("print(await bash('npm test'))", "")[0].open.values() if a[0] == "reply"]): return "nobody says whether a silent command works or waits"
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["pass", 100])
  if (at := w.clock) is not None and at - w.now < 600: return f"after pass it is asked again in {at - w.now} s"
  w, _ = play("a = bash('TEAM_WHO=x heavy'); a.command = 'npm test'; print(await a)")
  if "goes on: npm test\\n" not in (said := str([a[2] for a in w.open.values() if a[0] == "reply"])): return f"a command that a kit runs in a way of its own is named {said[-400:]}"
  for program in "await checks()", "bash('npm test')":
    if (at := play(program)[1]) is not None: return f"{program} is looked at after {at} s"

def unworked(texts, Walk):
  """While a long command runs for one ask, another one that nothing works on is told after a fifth of the time."""
  w = Walk(texts, ["agents"]); reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
  w.step("ask", "ask9", "int", "work", []); w.give(reply(), ["await bash('long', timeout=7200)", 100])
  w.step("ask", "ask10", "int", "more", []); w.give(reply(), ["pass", 100]); began = w.now
  while not reply() and w.clock is not None and w.clock - began < 3600: w.tick()
  if not reply() or not 170 < w.now - began < 190: return f"what nothing runs for is told after {w.now - began} s"
  if "Nothing runs for ask10" not in str(w.furb.history): return "it does not say which one"

def person(texts, Walk):
  w = Walk(texts, ["agents"]); w.step("ask", "ask9", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await ask(int, 'which?', '@people')", 100])
  if w.clock is not None: return f"who waits for a person is asked at {w.clock}"
  w = Walk(texts, ["agents"]); w.step("kit", "clock", "async def _ticks(): await asyncio.sleep(9000)\nstart(_ticks)", {}); w.step("ask", "ask9", "int", "work", []); began = w.now
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await ask(int, 'which?', 'other')", 100])
  while w.clock is not None and w.clock - began < 8000: w.tick()
  if any(a[0] == "reply" for a in w.open.values()): return f"who waits for another agent is asked after {w.now - began} s, since a kit sleeps"

def full(texts, Walk):
  """A model at its limit for days: each agent that asked this one hears it once, a person not, and of a host that fails nobody hears here."""
  def told(line):
    w = Walk(texts, ["agents"]); said, step = [], w.kernel.step
    def hears(data): got = step(data); said.extend((c[2], c[4]) for c in json.loads(got)["calls"] if c[0] == "say"); return got
    w.kernel.step = hears
    w.step("ask", "ask8", "int", "of a person", []); w.step("ask", "ask9", "int", "work", [], "boss"); w.step("ask", "ask10", "int", "more", [], "boss"); began = w.now
    while w.clock is not None and w.now - began < 600:
      w.tick()
      for name in [n for n, a in w.open.items() if a[0] == "bash"]: w.give(name, [0, line])
    return [one for one in said if one[0]]
  got = told('{"waits": "limit: full until Tue 23:13", "until": 9e9, "down": 9e9}\n')
  if [one[0] for one in got] != ["boss"] or "full until Tue 23:13" not in got[0][1]: return f"of a limit of days these hear: {got}"
  for line in '{"waits": "busy: 529", "until": 9e9, "down": 5}\n', '{"waits": "limit: a minute", "until": 9}\n', '{"text": "x = 1"', "":
    if got := told(line): return f"after {line} these hear: {got}"

def single(texts, Walk):
  """A timer that nobody cancels keeps furb from ending a program that nothing can wake."""
  w = Walk(texts, ["agents"]); w.step("ask", "ask9", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await asyncio.gather(bash('one'), bash('two'))", 100])
  live = sum(not one[2].cancelled() for one in w.kernel.loop.timers)
  if live != 1: return f"{live} timers run after two calls at once"

def gives_way(texts, Walk):
  """At its limit each model gives way to the one that its provider names, a second time too, and the most wanted one that is open again comes back, unless somebody took another."""
  def play(*events):
    w = Walk(texts, ["agents"]); w.step("ask", "ask99", "int", "work", []); seen = []
    for at, error in events:
      w.now = at
      if error == "third": w.step("set", "model", "third", None, None, None); continue
      if error == "ends": w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "x"]); continue
      if not any(a[0] == "reply" for a in w.open.values()): return seen + ["nobody"]
      name, model = next((n, a[2][0]) for n, a in w.open.items() if a[0] == "reply"); seen.append(model)
      if error == "bash": w.give(name, ["a = bash('x')\nprint(1)", 100]); continue
      w.give(name, *([None, error] if error else [[f"print({len(seen)})", 100]]))
    return seen
  one, two = "limit: the first is full until 14:00 [500 codex/a]", "limit: the second is full too [300 openrouter/b]"
  for events, want in (
    [(1, one), (2, None), (501, None), (502, None)], ["script", "codex/a", "codex/a", "script"]), (
    [(1, one), (2, two), (3, None), (301, None), (302, None), (501, None), (502, None)], ["script", "codex/a", "openrouter/b", "openrouter/b", "codex/a", "codex/a", "script"]), (
    [(1, one), (2, two), (600, None), (601, None)], ["script", "codex/a", "openrouter/b", "script"]), (
    [(1, one), (2, "third"), (501, None), (502, None)], ["script", "third", "third"]), (
    [(1, one), (2, "limit: full [900 script]"), (3, None)], ["script", "codex/a", "codex/a"]), (
    [(1, "refused: stopped by a safety check [0 codex/a]"), (2, None), (3, None)], ["script", "codex/a", "script"]), (
    [(1, "bash"), (2, "refused: stopped by a safety check [0 codex/a]"), (3, "ends"), (4, None), (5, None)], ["script", "script", "codex/a", "script"]):
    if (seen := play(*events)) != want: return f"after {events} the models that were asked are {seen}"

def lacks(texts, Walk):
  """The model that goes on lacks a login: the first one comes back when its limit is over, though nothing runs that could end."""
  w = Walk(texts, ["agents"]); w.step("ask", "ask99", "int", "work", []); w.now = 1
  reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
  for error in "limit: the first is full until 14:00 [500 codex/a]", "needs a person: ChatGPT is signed out": w.give(reply(), None, error)
  if reply(): return "a model that nobody signed in is asked again"
  while not reply() and w.clock is not None and w.clock < 5000: w.tick()
  if not reply() or w.open[reply()][2][0] != "script" or not 500 < w.now < 510: return f"at {w.now} s nobody asks the model whose limit was over at 500, and there stand {w.open}"
  if any(a[0] == "ask" and a[1] == "@people" for a in w.open.values()) or "signed out" in str([a for a in w.open.values() if a[0] == "ask"]): return f"it still says that a login is missing: {w.open}"
def paid(texts, Walk):
  """What the agents of kits/projects cost could not be told as that of the kit, since only the agent that ran its code stood beside them."""
  w, give = begun(texts, Walk)
  w.step("kit", "namer", "def names_it(): return kits['agents'].start_agent('hers')\nasync def asks_it(): return await kits['agents'].consult(int, 'how many')", {})
  give("names_it(); start_agent('mine'); fork('copy'); b = asyncio.create_task(asks_it()); c = asyncio.create_task(consult(int, 'how many'))")
  w.command("/start_agent his")
  got = sorted((words[0], words[1]["given"].get("kit") or "") for _, words in waiting(w, "begin"))
  if got != (wants := [("consult", ""), ("consult", "namer"), ("copy", ""), ("hers", "namer"), ("his", ""), ("mine", "")]): return f"these kits pay: {got}, and not {wants}"


SCENES = {"a kit begins an agent": paid, "words to another session": carried, "a question aside": aside, "a chain of agents": chained, "where things stand": stands, "what happened since a moment": recapped, "the last wish of who asks": wished, "an agent with a new name": renamed, "what is left on the disk": cleaned, "a scratch folder over its bound": bounded, "a cache that nobody uses": swept, "a copy that nobody names": called, "who can answer, asked at the start": early, "an agent that nobody uses": unused, "many agents for one list": crowd, "first programs by the settings": crafted, "an effort that nobody named": lighter, "a new model of the settings": follows, "an error is no pause": erred, "a pause": paused, "a pause of what an agent began": held_below, "all agents of a session": together, "a model at its limit for a day": limited, "copies of one moment": cuts, "a copy of one that still begins": half, "a filter with a fault": refused, "an agent for one answer": once, "one that is told all": told_alone, "work that is handed on": hands, "a limit of days": full, "a limit moves the work on": gives_way, "the model that goes on lacks a login": lacks, "a listener": waits, "a person thinks": person, "a command of minutes": looks, "two calls at once": single, "an ask that nothing runs for": unworked}

def begun_by(w):
  """The pointer on an agent of the list tells its model, and who began it when that is not main."""
  w.resize(160, 34); w.until("to main +script"); w.type("go\r")
  w.until(r"fixture +sleep .*\ds"); w.rest(0.5)
  w.point(*w.find(r"fixture +sleep .*\ds")); w.until("script  started by tests")
  w.point(*w.find(r"tests +waiting for .*\ds")); w.until("script .*click to open it")
  assert "by main" not in w.text(), w.text()

def crowd_told(w):
  """With ten agents the whole list says what one that rests is for, in the words of its task, and what each other one does now. ctrl+p finds one by such a word."""
  w.resize(198, 50); w.until("to main +script"); w.type("/start_agent rose\r"); w.until("rose +idle"); w.type("@rose Water the beds\r"); w.until("It is wet")
  w.type("go\r")
  w.until(r"\d more, \d working"); w.rest(1)
  w.press(*w.find(r"\d more, \d working")); w.until(r"rose +Water the beds"); w.until(r"hand2 +sleep 66 +\d+s"); w.until(r"hand8 +sleep 66 +\d+s")
  w.type("\x10"); w.until("esc"); w.type("lawn"); w.until("Go to hand8"); w.until("Mow the lawn")
  w.type("\r"); w.until("to hand8 +script")

def graph(w):
  """/graph shows both agents with the request between them. Its signs and the wheel go nearer and farther. + and tab reach the program of the second one, enter shows what it writes, s stops it, p pauses an agent, and a press on a card chooses and opens it."""
  w.resize(160, 34); w.until("to main +script"); w.type("go\r"); w.until(r"rose +echo")
  w.type("/graph\r"); w.until("Graph +2 agents +1 working"); w.until("○ main.*▸ ● rose"); w.until("main asks rose +Water the beds")
  w.press(*w.find("−  middle")); w.until("−  far  +"); w.press(*w.find(r"(?<=far  )\+")); w.until("−  middle  +")
  w.point(60, 12, 64); w.until("−  near  +")  # the wheel
  w.type("--"); w.until("−  far  +"); w.type("++"); w.until("−  near  +"); w.until("› .*echo")
  w.press(*w.find("● rose")); w.point(20, 60); w.until("tab its programs"); w.type("\t"); w.until("s stops it")
  w.type("\r"); w.until("(?m)echo first drop; sleep 66.*\n.* first drop"); w.until("enter folds it")
  w.type("s"); w.until(r"(?s)\A(?!.*asks rose).*Graph +2 agents"); w.until(r"Graph +2 agents +−")
  w.type("p"); w.until("p goes on"); w.type("p"); w.until("p pauses it")
  w.type("\x1b"); w.until("All is wet"); w.until("to main +script")
  w.type("/graph\r"); w.until("[○●·] main"); w.type("\x1b[C"); w.rest(0.3); w.type("\r"); w.until("to rose +script")

def graph_fits(w):
  """No row says that more stands below, with one agent and with twelve, on a wide screen and on a narrow one, where the keys take a second row."""
  def fits(many_):
    for size in ((110, 38), (62, 40), (150, 30)):
      w.resize(*size); w.until(f"Graph +{many_}"); w.until("esc close"); w.rest(0.6)
      assert "more row" not in w.text(), f"{size} with {many_}:\n{w.text()}"
  w.until("to main +script"); w.type("/graph\r"); fits("1 agent"); w.type("\x1b"); w.until("to main +script")
  w.type("/run for n in range(11): await start_agent(f'rose{n}')\r"); w.type("/graph\r"); fits("12 agents")

def graph_told(w):
  """One that an agent opened leaves the keys to his draft, and its signs take a press all the same."""
  w.until("to main +script"); w.type("go\r"); w.until("−  middle  +"); w.until("Message main")
  w.type("Paint the door"); w.until("Paint the door"); assert "more row" not in w.rest(0.6), w.text()
  w.press(*w.find("−  middle")); w.until("−  far  +"); w.press(*w.find(r"(?<=far  )\+")); w.until("−  middle  +")
  w.until("your message waits +Paint the door"); assert "more row" not in w.rest(0.6), w.text()

WINDOWS = {"graph_fits": ('say("Yes.")', graph_fits), "graph_told": ('say("/graph", about="/")\nsay("Here it is.")', graph_told), "crowd_told": ("""if me.name == "main":
  await config("kits.agents.most", "0", place="session")
  tasks = "Paint the red door", "Mend the gate", "Hang the lamp", "Dig the well", "Sweep the yard", "Oil the lock", "Fix the bell", "Mow the lawn"
  await asyncio.gather(*[ask(str, words, await start_agent(f"hand{n}")) for n, words in enumerate(tasks, 1)])
elif me.name == "rose": say("It is wet.")
else: await bash("sleep 66")""", crowd_told), "begun_by": ("""if me.name == "main": await ask(str, "Prove it", await start_agent("tests"))
elif me.name == "tests": await ask(str, "Make it", await start_agent("fixture"))
else: await bash("sleep 66")""", begun_by), "graph": ("""if me.name == "main":
  await ask(str, "Water the beds", await start_agent("rose"))
  say("All is wet.")
else:
  try: await bash("echo first drop; sleep 66")
  except asyncio.CancelledError: pass
  answer("wet")""", graph)}
WINDOW_PLANTS = {"graph_fits": ('(len(foot[2]) if foot[0] == "c" else 1)', "1"), "graph_told": ('2 * bool(state("draft").text) if self.on', "0 if self.on"), "graph": ('("s", "stops it", lambda: stops_(own.run))', '("s", "stops it", lambda: None)')}
