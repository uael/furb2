"""A choice is answered by one of its options or by words, a list where several count, and when its time runs out what the agent recommends holds, once."""
WORDS = {("choose", "options"): ("['a','b']", ["a", "b"]), ("choose", "best"): ("a", "a"), ("choose", "to"): ("@bob", "@bob"), ("choose", "within"): ("0", 0), ("later", "name"): "people"}
BEGUN = "open_ = choose('which', ['a', 'b'], best='a')"  # what there is to put off
LINES = {"/later on=no ask9": {"on": False, "name": "ask9"}, "/choose which? ['red', 'blue']": {"question": "which?", "options": ["red", "blue"]}}
import json, re, subprocess, time
PLACE = "\U0010eeee"  # the sign of a cell that a terminal fills with an image
PROGRAMS = [
  "got = await choose('which', {'a': 'one', 'b': ['two', '# b']}, best='a'); chose = [*globals().get('chose', []), got]",
  "got = await choose('some', ['a', 'b'], best=[], many=True); chose = [*globals().get('chose', []), got]",
  "left = choose('left', ['a', 'b'], best='b')",
  "got = await choose('timed', ['a', 'b'], best='b', within=5); times = [*globals().get('times', []), got]",
  "await asyncio.gather(choose('p', ['a'], 'a'), choose('q', ['b'], 'b', to='@ada'))",
  "choose('timed', ['a', 'b'], best='b', within=5); answer(6)", "choose('gone', ['a', 'b'], best='b', within=5).cancel()",
  "choose('which', ['a'], best='b')", "choose('which', [])", "choose('which', ['a'], within=5)", "choose('which', ['a', 'b'], best=['a', 'b'])", "choose('which', ['a'], to='agent1')",
]
PLANTS = [
  ("a choice that is his alone needs what is recommended", "(his or many and told)", "(many and told)"),
  ("no window hears that nobody can undo it", '**({"final": why} if his else {}),', ""),
  ("silence does what nobody can undo", "if his and within: raise", "if his and () and within: raise"),
  ("he is asked though one answer leads by far", '<= lead and weights', '<= 0 and weights'),
  ("a close one is taken", 'settings["lead"] <= lead', 'settings["lead"]'),
  ("a light one is taken", "weights[best[0]] >= 70 else 0", "weights[best[0]] >= 7 else 0"),
  ("what he alone may allow is taken", "(alone or his or again or many)", "(alone or again or many)"),
  ("what he alone may allow is taken while he is away", "if alone and his: raise", "if alone and () and his: raise"),
  ("an answer beside slow work turns nothing", "alone or led or start(_lies, a)", "pass"),
  ("an answer that the program took asks for a reply", "x.id not in was or", ""),
  ("an answer asks again while he has a second question", "or x.id in _open() and x.id not in _off()", ""),
  ("who is away is asked all the same", 'alone = (gone := _gone()) and to in', 'alone = (gone := _gone()) and () and to in'),
  ("a plain question goes to who is away", '@on("call")\ndef _nobody', 'def _nobody'),
  ("what a kit must ask is refused", " or a.kit in kits or not a.by", " or not a.by"),
  ("he reads a hundred decisions in the talk", "[:most]}", "[:]}"),
  ("the decisions that he reads are the first ones", "key=lambda x: x[2] if len(x) > 2 else 0", "key=lambda x: 0"),
  ("the list of who is back is empty", "if alone: gone.took.append(", "if alone: [].append("),
  ("a task that asks nobody never ends", '@on("done", "stop")\nasync def _over', 'async def _over'),
  ("it ends while the agent goes on", "if _at_rest(): return send", "return send"),
  ("a word that wakes nobody keeps it from its end", "not (room.unread or", "not (inbox or room.unread or"),
  ("its task wakes nobody", 'room.unread, room.idle, room.why = True, 0, ""', "pass"),
  ("a copy believes that nobody is asked", '@on("created")\ndef _still', 'def _still'),
  ("one that he put off is answered by its time", "if a.id in _off() or calls.pop", "if calls.pop"),
  ("a choice recommends nothing", "if not best and (within", "if within and not best and (within"),
  ("the heaviest answer is not what is recommended", "weights[x] == top)", "weights[x] != top)"),
  ("the weight of an answer is lost", "weights[name] = said.pop(0)", "said.pop(0)"),
  ("an answer hides that it has no weight", "weights.get(x, -1)", "weights.get(x, 0)"),
  ("a time that ran out is told to nobody", "  finish(a, value)\n", ""),
  ("a question that is over stays open for people", '  send("stop", a.id)\n  to_inbox', "  to_inbox"),
  ("one choice for several takes one text", 'f"list[{answer_type}]" if many else answer_type', "answer_type"),
  ("nobody may answer in his own words", "}] | str\"\n", "}]\"\n"),
  ("a clock goes on after the answer", "late and late.cancel()", "late and None"),
  ("a question of his is taken for a choice", "if asks_ := next(", "if asks_ := None and next("),
  ("the choice comes back without his question", '"> " + asks_.strip()', '"" + asks_.strip()[:0]'),
  ("a question that was put off is told to no window", '"leaves": those}', '"leaves": []}'),
  ("the agent never hears that he put a question off", "if on: to_inbox(", "if not on: to_inbox("),
  ("what was answered stays put off", '@on("done", "stop")\ndef _ended', 'def _ended'),
  ("a clock goes on after its question was stopped", "late.cancel() or Call.cancel(a, msg)", "Call.cancel(a, msg)"),
]

def laws(walk):
  names = walk.kernel.names
  for got in names.get("chose", []): walk.law(got in ("a", "b", 1) or isinstance(got, (str, list)), "choose", "an answer is", got)
  timers = [h for _, _, h in walk.kernel.loop.timers if not h.cancelled() and "_choose" in getattr(h._callback, "__qualname__", "")]
  open_ = [n for n, (kind, _, words) in walk.open.items() if kind == "ask" and "looks" in str(words[3:])]
  walk.law(len(timers) <= len(open_), "choose", len(timers), "clocks run for the open questions", open_)

def _asks(texts, Walk, code, person=None, wait=0):
  """What an agent reads after a program that asks, once a person answered or the time ran out."""
  w = Walk(texts, ["choose"]); w.step("ask", "ask99", "int", "work", [])
  reply = lambda: next(n for n, a in w.open.items() if a[0] == "reply")
  w.give(reply(), [code, 100])
  [(name, (_, _, words))] = [(n, a) for n, a in w.open.items() if a[0] == "ask"]
  if person is not None: w.answer(name, words[1], person)
  else:
    while w.clock is not None and name in w.open: w.tick()
  return w, name, words, wait

def answers(texts, Walk):
  """Each answer that a person can give comes as it was given, and one of another answer_type leaves the question open."""
  one, some = "print('GOT', repr(await choose('which', {'a]': 'one', \"b's\": ['two', '# b']}, best='a]')))", "print('GOT', repr(await choose('which', ['a', 'b'], best=['a'], many=True)))"
  timed = one.replace("best='a]'", "best='a]', within=50")
  for code, person, want in (timed, "a]", "'a]'"), (one, "b's", '"b\'s"'), (one, "neither, but c", "'neither, but c'"), (one, ["a]"], None), (some, ["a", "b"], "['a', 'b']"), (some, ["b", "and c"], "['b', 'and c']"), (some, "a", None):
    w, name, words, _ = _asks(texts, Walk, code, person)
    read = [t[1] for t in w.furb.history + w.furb.inbox if "GOT" in t[1] and t[0].startswith("from ")]
    if (want is None) != (name in w.open): return f"{person!r} leaves {[*w.open]} open"
    if want and read != [f"GOT {want}"]: return f"{person!r} is read as {read}, and not as {want}"
    laws(w)

def left(texts, Walk):
  """An answer that no program awaits is told with what was asked, and what a client can offer stands in the call."""
  w, name, words, _ = _asks(texts, Walk, "q = choose('Which store?', {'a': 'one'}, best='a', to='@ada')", "a")
  if [t[1] for t in w.furb.history if t[0] == name] != ["Which store?\na"]: return f"the agent reads {[t for t in w.furb.history if t[0] == name]}"
  if words != ["@ada", "typing.Literal['a'] | str", "Which store?", [{"looks": {"a": ["one", ""]}, "best": ["a"], "weights": {}, "until": 0}]]: return f"the call is {words}"

def weighed(texts, Walk):
  """The weight of each answer stands beside what is said of it, for any client, and one that lacks it among others is refused with its name."""
  w, name, words, _ = _asks(texts, Walk, "q = choose('which', {'a': [82, 'fast', '# p'], 'b': [70.5, 'slow']}, best='a')", "a")
  if words[3][0]["weights"] != {"a": 82, "b": 70.5} or words[3][0]["looks"] != {"a": ["fast", "# p"], "b": ["slow", ""]}: return f"the call is {words}"
  _, _, words, _ = _asks(texts, Walk, "q = choose('which', {'a': [72, 'fast'], 'b': [82, 'slow']})", "a")
  if words[3][0]["best"] != ["b"]: return f"the heaviest is not recommended: {words}"
  for options, wrong in ("{'a': [82, 'fast'], 'b': 'slow'}", "['b']"), ("{'a': [820, 'fast'], 'b': [4, 'slow']}", "['a']"):
    w = Walk(texts, ["choose"]); w.step("ask", "ask99", "int", "work", [])
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"choose('which', {options})", 100])
    if any(a[0] == "ask" for a in w.open.values()): return f"people are asked with {options}"
    if not any(f"or none has one: {wrong}" in t[1] for t in w.furb.history + w.furb.inbox): return f"{options} is refused without {wrong}"
  for rest in "['a', 'b']", "{'a': [50, 'x'], 'b': [50, 'y']}", "['a', 'b'], many=True":
    w = Walk(texts, ["choose"]); w.step("ask", "ask99", "int", "work", [])
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"choose('which', {rest})", 100])
    if any(a[0] == "ask" for a in w.open.values()) or not any("name the most correct answer" in t[1] for t in w.furb.history + w.furb.inbox): return f"people are asked though nothing is recommended: {rest}"

def leads(texts, Walk):
  """An answer that leads by far is taken at once and stands with its weights as each decision. One that is close, or light, or that he alone may allow is his, also when he always wants to be asked."""
  far, close = "{'a': [90, 'fast'], 'b': [35, 'slow']}", "{'a': [90, 'fast'], 'b': [75, 'slow']}"
  def asked(code, **settings):
    w = Walk(texts, ["choose"]); w.kits["choose"][2] = {**w.kits["choose"][2], **settings}; w.step("kit", *w.kits["choose"])
    w.say(""); _does(w, f"print('GOT', {code})")
    return w, [words for words in _asked(w)]
  w, those = asked(f"await choose('Which?', {far})")
  if those or "GOT a" not in _read(w): return f"he is asked {those} though one leads by 55, and the agent reads {_read(w)[-200:]}"
  if w.clock is not None: return "a clock runs for what was taken"
  for code, more in (f"choose('Which?', {close})", {}), ("choose('Which?', {'a': [65, 'x'], 'b': [30, 'y']})", {}), (f"choose('Which?', {far}, his=True)", {}), ("choose('Which?', {'a': [50, 'x'], 'b': [50, 'y']}, his=True)", {}), (f"choose('Which?', {far}, many=True)", {}), (f"choose('Which?', {far})", {"lead": 0}), (f"choose('Which?', {far}, best='b')", {}):
    if len(asked(code, **more)[1]) != 1: return f"he is not asked by {code} with {more}"
  for his, ends, final in ("'Gone is gone.'", "Which?\n\nGone is gone.", "Gone is gone."), ("True", "Which?", ""):
    w, those = asked(f"await choose('Which?', {far}, his={his})")
    if len(those) != 1 or those[0][2] != ends or those[0][3][0].get("final") != final: return f"what nobody can undo is asked as {those}"
  if "final" in str(asked(f"await choose('Which?', {close})")[1]): return "a usual choice stands as one that nobody can undo"
  w, those = asked(f"await choose('Which?', {far}, his='Gone is gone.', within=60)")
  if those or "no silence decides it" not in _read(w): return f"silence may do what nobody can undo: {those}"
  w = _away(texts, Walk); _does(w, f"print('GOT', await choose('Which?', {far}, his=True))")
  if _asked(w) or "GOT" in _read(w).replace("print('GOT'", "") or "only he may allow this" not in _read(w): return f"what he alone may allow leaves {_asked(w)} while he is away, and reads {_read(w)[-300:]}"

def late(texts, Walk):
  """When the time runs out what the agent recommends holds, at that moment, and people are asked no more."""
  for many, want in (False, "'b'"), (True, "['b']"):
    w, name, _, _ = _asks(texts, Walk, f"print('GOT', repr(await choose('which', ['a', 'b'], best='b', within=50, many={many})))")
    if name in w.open: return "the question is still open"
    if w.now != 50: return f"it ended after {w.now} seconds"
    read = [t[1] for t in w.furb.history if t[0] in (name, w.furb.history[-2][0]) or "GOT" in t[1]]
    if not any(t == f"GOT {want}" for t in read) or not any("Nobody answered in time" in t for t in read): return f"the agent reads {read}"

def dropped(texts, Walk):
  """A program that is stopped while it waits for people takes its question back, and no clock of it goes on."""
  w = Walk(texts, ["choose"]); w.step("ask", "ask99", "int", "work", [])
  name = next(n for n, a in w.open.items() if a[0] == "reply")
  w.give(name, ["await choose('which', ['a', 'b'], best='b', within=50)", 100]); w.step("stop", name)
  if left := [n for n, a in w.open.items() if a[0] == "ask"]: return f"{left} is still asked"
  laws(w)

def back(texts, Walk):
  """A question of his in place of an answer chooses nothing. The agent answers it, and the same choice comes again with both below it."""
  read = lambda w: "\n".join(t[1] for t in w.furb.history + w.furb.inbox if t[0].startswith("from "))
  for within in "", ", within=50":
    w, name, words, _ = _asks(texts, Walk, f"print('GOT', await choose('which', {{'a': [80, 'one'], 'b': [70, 'two']}}{within}))", "Why not b?")
    if "GOT Why" in read(w): return "his question was taken for a choice"
    if f"`await {name}.again('your answer')`" not in read(w) or "Why not b?" not in read(w): return f"the agent reads {read(w)}"
    laws(w)
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"print('GOT', await {name}.again('b is slow'))", 100])
    [(again, (_, _, said))] = [(n, a) for n, a in w.open.items() if a[0] == "ask"]
    if said[:3] != [*words[:2], "which\n\n> Why not b?\n\nb is slow"] or said[3][0]["weights"] != {"a": 80, "b": 70} or bool(said[3][0]["until"]) != bool(within): return f"what comes again is {said}"
    w.answer(again, said[1], "a")
    if "GOT a" not in read(w): return f"after his answer the agent reads {read(w)}"
    laws(w)

def put_off(texts, Walk):
  """A question that he puts off stays open and says so to each window, the agent hears it and no model is asked for it, and it is over with its answer or when he takes it up."""
  w, name, words, _ = _asks(texts, Walk, "print('GOT', await choose('which', ['a', 'b'], best='a'))")
  leaves = lambda: [a[2][3][0]["leaves"] for a in w.open.values() if a[0] == "ask" and "leaves" in str(a[2])]
  w.command(f"/later {name}")
  if leaves() != [[name]] or name not in w.open: return f"put off are {leaves()}, and open {[*w.open]}"
  if any(a[0] == "reply" for a in w.open.values()): return "a model is asked for it"
  if not any(t[0] == "later" and name in t[1] for t in w.furb.inbox): return f"the agent does not hear it: {w.furb.inbox}"
  w.command(f"/later on=no {name}")
  if leaves(): return f"after he took it up put off are {leaves()}"
  if name not in w.open or name not in w.furb.calls: return "taking it up ended it"
  w.command("/later")
  if leaves() != [[name]]: return f"with no name put off are {leaves()}, and it reads {w.furb.inbox[-2:]}"
  w.command("/later ask99")
  if leaves() != [[name]] or not any(f"Open: {name}" in t[1] for t in w.furb.history + w.furb.inbox): return "a name that nothing has is not refused"
  w.answer(name, words[1], "a")
  if leaves(): return f"after his answer put off are {leaves()}"

def off_stays(texts, Walk):
  """A question with a time that he put off stays open past it, also once he takes it up again. One that he takes up before its time holds then."""
  for back, ends in (0, False), (70, False), (20, True):
    w = Walk(texts, ["choose"]); w.step("ask", "ask99", "int", "work", [])
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await choose('which', ['a', 'b'], best='b', within=50)", 100])
    [name], start = [n for n, a in w.open.items() if a[0] == "ask"], w.now
    w.command(f"/later {name}")
    for at in 20, 60, 70, 200:
      w.now = start + at; w.step("tick")
      if at == back: w.command(f"/later on=no {name}")
    if (name not in w.open) != ends: return f"put off, and taken up after {back} s of 50, the question is {'open' if name in w.open else 'answered'}"

def lies(texts, Walk):
  """An answer whose program still waits for a slow command is given to the agent beside that program, once. One on which the program went on, or beside which he has a second question, asks for no reply."""
  ask_, slow = "choose('Where do you sign in?', ['here', 'there'], best='here')", "bash('pnpm install')"
  for code, told in (f"await asyncio.gather({ask_}, {slow})", True), (f"await {ask_}; await {slow}", False), (f"await asyncio.gather({ask_}, choose('And how?', ['a', 'b'], best='a'), {slow})", False), (f"async def then(): await {ask_}; await bash('open')\nawait asyncio.gather(then(), {slow})", False):
    w = Walk(texts, ["choose"]); w.step("ask", "ask99", "int", "work", [])
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
    name, words = next((n, a[2]) for n, a in w.open.items() if a[0] == "ask")
    w.answer(name, words[1], "there")
    if any(a[0] == "reply" for a in w.open.values()): return f"the agent is asked in the moment of the answer: {code}"
    if told: w.step("message", "@ada", "", "", "And the door?")  # a reply is open once his answer is three seconds old: it is asked after that one
    w.now += 4; w.step("tick")
    if told:
      if any("He answered" in t[1] for t in w.furb.history + w.furb.inbox): return "it reads the answer while another reply is open"
      w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["say('It is red')", 100]); w.step("tick")
    if faults := [t for t in w.furb.history + w.furb.inbox if "Error" in t[1]]: return f"a hook fails: {faults}"
    if any(a[0] == "reply" for a in w.open.values()) != told: return f"4 s after his answer the agent is {'not ' * told}asked: {code}"
    if told and not any(t[0] == name and "He answered: there" in t[1] and "pnpm install" in t[1] for t in w.furb.history): return f"it reads {w.furb.history[-3:]}"
    if not told: continue
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["seen = 1", 100])
    w.now += 40; w.step("tick")
    if any(a[0] == "reply" for a in w.open.values()): return "it is asked a second time"

def _away(texts, Walk, line="/away", kits=("choose",)):
  """An agent whose person gave /away, and what it says to all."""
  class Heard(Walk):
    said = []
    def sandbox(self):
      super().sandbox(); step = self.kernel.step
      def heard(data):
        got = step(data)
        self.said = [*self.said, *(words[2] for kind, _, *words in json.loads(got)["calls"] if kind == "say")]
        return got
      self.kernel.step = heard
  w = Heard(texts, [*kits]); w.command(line)
  return w
def _does(w, code):
  if not any(a[0] == "reply" for a in w.open.values()): w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
def _asked(w, state=False): return [a[2] for a in w.open.values() if a[0] == "ask" and a[2][0][:1] == "@" and ("'state': 'away'" in str(a[2])) == state]
def _read(w): return "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
TAKES = "print('GOT', await choose('Which store?', {'a': [60, 'fast'], 'b': [70, 'safe']}, within=50))"

def gone(texts, Walk):
  """While a person is away each choice takes what it recommends at once and he reads the list when he is back. A plain question to people is refused with the way out, and that of a kit, for what he alone may allow, stands."""
  texts = {**texts, "doors": '"""doors: a permission."""\nasync def permit(): return await ask(bool, "May I?", "@people")\n'}
  w = _away(texts, Walk, kits=("choose", "doors")); _does(w, TAKES)
  if "GOT b" not in _read(w) or _asked(w): return f"the choice gives {_read(w)[-300:]} and people are asked {_asked(w)}"
  if "Nobody answered" in _read(w) or w.clock is not None: return "it waits for nobody and says so all the same, or a clock runs"
  if len(_asked(w, True)) != 1: return "no window can tell that nobody is asked"
  _does(w, "print('GOT', await ask(str, 'Which key?', '@people'))")
  if _asked(w) or "Weigh it yourself by choose(" not in _read(w): return f"a plain question leaves {_asked(w)} and reads {_read(w)[-300:]}"
  _does(w, "say('I go on'); may = permit()"); _does(w, "say('and on'); got = ask(str, 'Is it right?', 'judge')") if not _asked(w) else None
  _does(w, "say('I wait'); may = asyncio.create_task(permit())") if not _asked(w) else None
  if [words[2] for words in _asked(w)] != ["May I?"]: return f"what a kit asks leaves {_asked(w)}"
  w.said = []; w.command("/away no")
  if _asked(w, True) or len(w.said) != 1 or "Which store?: **b**" not in w.said[0] or "1 decision:" not in w.said[0]: return f"back again he reads {w.said}"
  if stood := [t for t in w.furb.history + w.furb.inbox if t[0] == "away" and "asked nothing now" in t[1]][1:]: return f"it still stands there: {stood}"
  _does(w, TAKES)
  if [words[2] for words in _asked(w)] != ["May I?", "Which store?"]: return f"once he is back he is asked {_asked(w)}"

def task(texts, Walk):
  """A task that asks nobody wakes the agent, and is over once it rests, with the list and no reply for it. While it works on, nothing ends."""
  w = _away(texts, Walk, "/away build the report")
  if not any(a[0] == "reply" for a in w.open.values()) or "build the report" not in _read(w): return "the task wakes nobody"
  _does(w, TAKES + "\nawait bash('make')"); w.said = []
  while w.clock is not None: w.tick()
  if not _asked(w, True): return "it is over while its command runs"
  w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "made"])
  _does(w, "say('It is built')"); w.say(""); w.tick()
  if not _asked(w, True): return "it is over though the agent goes on"
  _does(w, "say('one more')")
  w.furb.to_inbox("a kit", "a word for later")
  while w.clock is not None and _asked(w, True): w.tick()
  if _asked(w, True) or not any("Which store?: **b**" in text for text in w.said): return f"at its end he reads {w.said}, and open is {_asked(w, True)}"
  if any(a[0] == "reply" for a in w.open.values()): return "a model is asked for the list"

def by_itself(texts, Walk):
  """An agent that heard in his words that he is back ends it itself, and people read what was taken."""
  w = _away(texts, Walk); w.say(""); _does(w, TAKES); w.said = []; w.say(""); _does(w, "away(on=False)")
  if _asked(w, True) or not any("decision" in one for one in w.said): return f"it stands on, or nobody reads what was taken: {w.said}"

def many(texts, Walk):
  """A hundred decisions filled two pages of the talk, and how many there were stood above them. He reads their number and the few that were close, and /decisions holds all."""
  w = _away(texts, Walk); w.say("")
  _does(w, "for n in range(100): await choose(f'Which part {n}?', {'a': [30 if n % 20 else 68, 'fast'], 'b': [70, 'safe']})"); w.said = []; w.command("/away no")
  rows = re.findall(r"(?m)^- Which part (\d+)\?: \*\*b\*\*$", w.said[0])
  if len(rows) != 8 or not {"0", "20", "40", "60", "80"} <= {*rows} or rows != sorted(rows, key=int) or "took 100 decisions. These 8 were the closest" not in w.said[0]: return f"back again he reads {w.said}"

def outlives(texts, Walk):
  """That nobody is asked outlives a compaction, in what the agent reads too, and a copy of the agent begins without it."""
  w = _away(texts, Walk); _does(w, "forget([], 'short')"); w.say("")
  if _read(w).count("wants to be asked nothing now") != 1: return f"after a compaction it reads so {_read(w).count('wants to be asked nothing now')} times"
  _does(w, TAKES)
  if _asked(w): return "after a compaction people are asked"
  w.copy()
  if "asked nothing now" in [t[1] for t in w.furb.history + w.furb.inbox if t[0].split()[-1] == "away"][-1]: return "a copy reads that nobody is asked"
  _does(w, TAKES)
  if not _asked(w): return "a copy asks nobody"

SCENES = {"one answer leads": leads, "an answer beside slow work": lies, "he said that he is back": by_itself, "nobody is asked": gone, "a hundred decisions with nobody there": many, "a task that asks nobody": task, "nobody is asked, for long": outlives, "one with a time is put off": off_stays, "he asks back": back, "he puts a question off": put_off, "a program that asks is stopped": dropped, "a person chooses": answers, "a choice that nobody awaits": left, "a choice that nobody makes": late, "a choice with weights": weighed}

def quiet(w):
  """A card that comes takes no key."""
  w.until("to main +script"); w.type("Go\r")
  w.until("meanwhile"); w.until("Which store")
  w.type("a draft"); w.until("a draft"); w.rest(0.3)
  assert not re.search("enter (answer|submit)", w.text()), w.text()

def grabs(w):
  """The control: a card that takes the keys by itself is seen."""
  kit = w.base / "home/kits/zz"; kit.mkdir()
  (kit / "window.py").write_text('@wrap("questions")\ndef _(card):\n  for d in dialogs: d.on = True\n  return card\n')
  (kit / "kit.toml").write_text('about = "a planted fault"\ndefault = true\n')
  w.rest(1.5)
  try: quiet(w)
  except AssertionError: return
  raise AssertionError("NOT SEEN: a card that takes the keys")

def picks(w):
  """Two questions at once: they take no key of a message, a restart keeps what was begun, the first answer of anybody counts, and keys and mouse both answer."""
  w.resize(100, 50)  # what the invitation says stands above the choice
  quiet(w)
  w.until("select 1"); stood = w.find("2  Postgres")
  w.type("\t"); w.until("your draft: a draft"); w.until("SQLite  recommended"); w.until("select 1")
  assert w.find("2  Postgres") == stood, "the card moves when it takes the keys"
  w.type("\x1b[B"); w.until("A SERVER OF ITS OWN")
  assert w.find("2  Postgres") == stood, "the card moves when another answer is lit"
  w.type("my own wo"); w.until("my own wo"); w.rest(0.8)
  w.kill(); w.daemon(); w.open()
  w.until("Which store"); w.until("a draft"); w.until("my own wo")
  bob = w.guest("bob")
  try:
    bob.until("Which store"); bob.until("enter submit"); bob.type("2\r"); bob.until("answered main: Postgres")
    w.until("bob answered first: Postgres"); w.type("rds"); w.rest(0.3)
    assert "rds" not in w.text(), w.text()
    w.type("\r"); w.until("Which parts"); w.until(r"\[✓\] log")
    bob.type("\x1b"); bob.until("/ commands")
  finally: bob.kill()
  w.type("3"); w.until(r"\[✓\] window"); w.rest(0.2)
  y = next(n for n, line in enumerate(w.text().split("\n"), 1) if "] door" in line)
  w.type(f"\x1b[<0;12;{y}M\x1b[<0;12;{y}m"); w.until(r"\[✓\] door")
  w.type("and tests\r")
  w.until(r"got \['Postgres', \['log', 'door', 'window', 'and tests'\]\]")
  w.until("log, door, window, and tests")
  w.until("a draft"); w.type("!"); w.until("a draft!")

def runs_out(w):
  """The card says what holds when nobody answers, and then the room does."""
  w.until("to main +script"); w.type("Go\r")
  w.until("yes is taken in \\d"); w.until("nobody answered in time, so yes"); w.until("got yes"); w.rest(0.3)
  assert "tab or click" not in w.text(), w.text()

TWO = """those = [choose("Which **store** should a session have?", {"SQLite": ["one file, and no server", "```sql\\nselect 1\\n```"], "Postgres": ["many writers at once", "A SERVER OF ITS OWN"]}, best="SQLite"),
  choose("Which parts should I build first?", {"log": "what happened", "door": "how clients come in", "window": "what a person sees"}, best=["log"], many=True)]
say("meanwhile I work")
await bash("sleep 1")
say(f"got {await asyncio.gather(*those)}")"""
def typed(w):
  """He types a message at once when a question comes, with nothing in the input before. It stands in the talk as his message, and the question stays open until he turns to it."""
  w.until("to main +script"); w.type("Go\r"); w.until("┃ Which store")
  w.type("leave it for now\r"); w.until("I read it"); w.until("Press enter to answer")
  assert "got SQLite" not in w.text() and "got leave" not in w.text(), w.text()
  w.type("\t"); w.until("enter answer"); w.type("1\r"); w.until("got SQLite")

def weighs(w):
  """At each answer of a choice stands its weight and what speaks for and against it, all in sight, before he moves."""
  w.resize(100, 40); w.until("to main +script"); w.type("Go\r"); w.until("┃ Which store")
  for said in "weight of 100", "SQLite  recommended  one file, but one writer .* 82\\b", "Postgres  many writers, but a server to keep .* 71\\b", "Files  nothing to learn, but no search .* 9\\b": w.until(said)
  w.resize(60, 24); w.until("(?s)weight of 100.* 82\\b.* 71\\b.* 9\\b.*Type your own answer")  # a low window cuts what is said of an answer, and no answer

def submits(w):
  """Who has a mouse or a finger ends each question with it. The button says how many answers go and stands in sight at each size, dim with the reason while there is none. An answer that is all there is to give goes by one press."""
  sent_ = lambda word: re.search(rf"  {word}\b", w.text())
  w.resize(170, 50); w.until("to main +script"); w.type("Go\r"); w.until("The old sign"); w.until("Submit +mark an answer first"); w.press(*w.find("Submit\\b")); w.until("● mark an answer first"); assert "answered main" not in w.text(), w.text()
  w.press(*w.find("The slow start")); w.until("Submit 1 answer "); w.press(*w.find("The old sign")); w.until("Submit 2 answers"); w.press(*w.find("Type your own answer")); w.type("only the small one"); w.until("Submit 3 answers"); w.shown("submits")
  for size in (200, 57), (120, 40), (68, 55), (80, 24), (60, 24), (100, 21), (40, 40), (68, 55): w.resize(*size); w.until("Submit 3 answers"); w.rest(0.3); assert sent_("Submit 3 answers"), f"at {size}:\n{w.text()}"
  w.press(*w.find("Submit 3 answers")); w.until("got The slow start, The old sign, only the small one")
  w.until("Not now"); w.rest(1.2); assert "Submit" not in w.text(), w.text(); w.press(*w.find("Not now")); w.until("got Not now")  # one press, since nothing else is to give
  w.until("name +1 of 2"); w.until("Next +type your answer first"); w.press(*w.find("Type your own answer")); w.type("Box"); w.until("Next +enter"); w.rest(1); w.press(*w.find("Next\\b")); w.until("size +2 of 2"); w.press(*w.find("2  large")); w.until("› 2  large"); w.rest(1); w.until("Submit +enter"); w.press(*w.find("Submit\\b")); 
  w.until("Which form"); w.until("to \\d+ of \\d+ lines"); w.rest(0.8); w.press(*w.find("A class")); w.until("class Reader")
  for size in (170, 50), (68, 55): w.resize(*size); w.until("Submit +enter"); w.rest(0.3); assert sent_("Submit"), f"at {size}:\n{w.text()}"
  w.press(*w.find("Submit\\b")); w.until("got A class"); assert "got Box large" in w.text(), w.text()

def undoes(w):
  """What nobody can undo has no answer chosen, so enter alone does nothing. Why nobody can undo it stands at the answers once, at each size, also where the text above is cut. A digit, an arrow or a click chooses, and only what comes after it answers."""
  once = lambda: w.text().count("gone for good")
  w.resize(110, 44); w.until("to main +script"); w.type("Go\r"); w.until("gone for good"); w.until("Choose above, or write your own words"); w.shown("undoes")
  assert once() == 1 and "enter submit" not in w.text() and "›" not in w.text(), w.text()
  w.type("\r"); w.until("choose an answer first"); assert "answered main" not in w.text(), w.text()
  for size in (68, 55), (60, 20): w.resize(*size); w.until("(?s)gone for good.*Delete it.*Keep it"); w.rest(0.4); assert once() == 1, f"at {size}:\n{w.text()}"
  w.resize(68, 55); w.until("Row 12"); w.press(*w.find("Keep it")); w.until("› 2  Keep it"); w.until("enter submit"); assert "answered main" not in w.text(), "the first click answers:\n" + w.text()
  w.type("1"); w.until("› 1  Delete it"); w.type("\x1b[B"); w.until("› 2  Keep it"); w.rest(0.6); w.type("\r"); w.until("got Keep it")

def coded(w):
  """A code mark in the name of an answer or in what speaks for it is drawn as in the question, never as its sign: in the card, in the row that waits, in the list that /later offers and in /decisions."""
  signs = lambda: [line for line in w.text().split("\n") if "`" in line and "await" not in line]
  w.resize(110, 44); w.until("to main +script"); w.type("Go\r"); w.until("┃ Which of shop/target may go"); w.until("shop/target/debug, last written today")
  w.until("it holds the oldest build"); w.shown("marks"); assert not signs(), f"a sign shows in the card: {signs()}"
  w.type("\x1b"); w.rest(1); w.type("/later "); w.until("Which of shop/target may go.*\n(?s:.*)/later"); assert not signs(), f"a sign shows behind /later: {signs()}"
  w.type("\x15"); w.type("\t"); w.until("Submit +choose an answer first"); w.rest(1); w.type("1"); w.until("enter submit"); w.type("\r"); w.until("It is over"); w.shown("marks_over"); assert not signs(), f"a sign shows once he answered: {signs()}"
  w.type("/decisions\r"); w.until("Decisions +1"); w.until("shop/target/debug, last written today +Wh"); w.type("\r"); w.until("weight of 100"); w.until("it holds the oldest build"); w.shown("marks_list"); assert not signs(), f"a sign shows in /decisions: {signs()}"

def plain(w):
  """Each other question to people stands in the same card, and its answer has the answer_type that was asked for. A program shows its questions while it is written, so the bar of the card is what tells that one is asked."""
  w.until("to main +script"); w.type("Go\r")
  w.until("┃ Shall I"); w.type("\t"); w.until("1  yes"); w.type("no"); w.until("› 2  no"); w.type("\r")
  w.until("┃ How many"); w.until("Type a whole number"); w.type("\t"); w.until("Type your answer above"); w.until("Type a whole number"); assert "1  Type" not in w.text(), w.text()
  w.type("soon\r"); w.until("it needs a whole number"); w.type("\x1512\r")
  w.until("┃ Which one"); w.until("2  blue"); w.type("\t2\r"); w.until("got False 12 2. blue")

def fields(w):
  """An answer with several parts is given one after another in the same card. One can be taken back, and the whole of it survives a restart."""
  w.until("to main +script"); w.type("Go\r")
  w.until("┃ May it land"); w.until("ok  1 of 3"); w.type("\t"); w.until("enter next"); w.type("2\r")
  w.until("how  2 of 3"); w.until("ok  no"); w.type("\x7f"); w.until("ok  1 of 3"); w.type("1\r"); w.until("ok  yes"); w.rest(0.6); w.type("\r")
  w.until("why  3 of 3"); w.type("it is sm"); w.until("it is sm"); w.rest(0.8)
  w.kill(); w.daemon(); w.open()
  w.until("why  3 of 3"); w.until("how  squash"); w.until("enter submit"); w.type("all\r")
  w.until(r"got \['it is small', 'squash', True\]"); w.until("ok: yes, how: squash")

def reads_on(w):
  """A change of a file stands in its colors where he answers. When it is longer than its place, the answers stay in sight, and the keys and the wheel read the rest of it."""
  ink = lambda seek: next(w.screen.buffer[y][line.index(seek)].fg for y, line in enumerate(w.screen.display) if seek in line)
  w.resize(100, 50); w.until("to main +script"); w.type("Go\r"); w.until("Shall it stand"); w.until("1 to .* of 67 lines"); w.until("2  Leave it"); w.until("3  Type your own")
  assert len({ink("-  old(row)"), ink("+  new(row)"), ink("  def keep(row)")}) == 3, "a change has no colors of its own"
  row_ = next(y for y, line in enumerate(w.screen.display) if "Shall it stand" in line and "join" not in line); heavy = lambda y, x: w.screen.buffer[y][x].bold
  bold_ = heavy(row_, w.screen.display[row_].index("Shall")), heavy(row_ + 2, w.screen.display[row_ + 2].index("def"))
  assert bold_ == (True, False), f"what asks is bold, and what is known below it: {bold_}"
  w.type("\t"); w.until("enter +submit"); stood = w.find("2  Leave it")
  for _ in range(9): w.type("\x1b[6~"); w.rest(0.15)
  w.until("step 59"); w.until("to 67 of 67 lines"); assert w.find("2  Leave it") == stood, "the answers move while he reads"
  x, y = w.find("step 59")
  for _ in range(40): w.type(f"\x1b[<64;{x};{y}M")
  w.until("old.row"); w.until("1 to .* of 67 lines")
  w.type("\x1b[B"); w.until("REASONS 1$|REASONS 1 "); w.type("\x1b[6~" * 30); w.until("REASONS 40"); w.type("\r"); w.until("got Leave it")

def reads_low(w):
  """In a window of 24 rows the answers stand whole, and pagedown reads the rest in their place. The key that ends the reading answers nothing."""
  w.resize(80, 24); w.until("to main +script"); w.type("Go\r"); w.until("Shall it stand"); w.until("2  Leave it"); w.until("3  Type your own")
  w.type("\t"); w.until("enter +answer"); w.until("pgdn read on")
  w.type("\x1b[6~"); w.until("1 to .* of 67 lines"); w.until("enter +back to the answers")
  w.type("\x1b[6~" * 40); w.until("to 67 of 67 lines"); w.type("\r"); w.until("2  Leave it"); w.rest(0.3)
  assert "got Take it" not in w.text(), w.text()
  w.type("\x1b[6~"); w.until("1 to .* of 67 lines"); w.type("2"); w.until("› 2  Leave it"); w.type("\x1b[6~"); w.until("1 to .* of 14. lines"); w.type("\x1b[6~" * 150); w.until("REASONS 40"); w.type("\r"); w.until("› 2  Leave it"); w.type("\r"); w.until("got Leave it")

def asks_long(w):
  """A question with a table, a list and a file that it links to: on a wide and on a narrow window its answers stand whole, no empty rows part them from the text, and the whole file is read where he answers."""
  def whole():
    w.until("Type your own answer"); w.until("weight of 100"); w.until("Sort them.* 70\\b"); w.until("Leave them.* 40\\b"); w.until("to .* of .* lines +with plan.md"); w.until("Kept +12"); w.rest(0.4)
    rows = w.text().split("\n"); card = rows[next(n for n, row in enumerate(rows) if "main asks" in row):next(n for n, row in enumerate(rows) if "Type your own answer" in row)]
    assert "more rows" not in w.text(), w.text()
    assert not any(all(not row[:60].strip(" ▕┃▐") for row in card[n:n + 3]) for n in range(len(card) - 2)), "empty rows in the card\n" + w.text()
  w.resize(200, 66); w.until("to main +script"); w.type("Go\r"); w.until("┃ May the parts be sorted"); w.until("Choose above, or"); whole()
  stood = w.find("Leave them"); w.type("\x1b[6~" * 60); w.until("The last line of the plan"); assert w.find("Leave them") == stood, "the answers move while he reads"
  w.type("\x1b[5~" * 60); w.resize(68, 56); whole()
  w.type("\x1b[6~" * 90); w.until("The last line of the plan"); w.type("2"); w.until("› 2 +Leave them"); w.type("\r"); w.until("got Leave them")

def asks_whole(w):
  """A yes that nobody can undo, with a table or a text to each answer, on the phone. While nothing is chosen the whole question stands there, no row is kept for what does not show, and the card ends under the last answer. What belongs to an answer comes above them all, so none moves under a second press, and his own words of many rows push nothing off the screen."""
  names = "Sort all of it", "Sort some of it", "Only the oldest ones", "Type your own answer|The third"
  def whole(sizes=((58, 52), (100, 47), (170, 50), (70, 55))):
    for size in sizes:
      w.resize(*size); w.until("main asks"); w.until("Submit\\b"); w.rest(0.4); text = w.text(); rows = text.split("\n")
      card = rows[next(n for n, row in enumerate(rows) if "main asks" in row):next(n for n, row in enumerate(rows) if re.search(r"Submit\b", row)) + 1]
      assert "more rows" not in text and all(re.search(one, "\n".join(card)) for one in names), f"at {size} rows are cut:\n{text}"
      assert not any(all(not row[:60].strip(" ▕┃▐│") for row in card[n:n + 3]) for n in range(len(card) - 2)), f"at {size} the card has empty rows:\n{text}"
      if size == (70, 55): assert all(one in text for one in ("May the notes be sorted", "It takes the shelf from 494", "after this one")), f"the question is cut:\n{text}"
  w.resize(70, 55); w.until("to main +script"); w.type("Go\r"); w.until("for good"); whole(); w.shown("asks_whole"); assert not re.search("to \\d+ of \\d+ lines", w.text()), w.text()
  first = w.find("Only the oldest")[1]; w.press(*w.find("Sort some")); w.until("› 2 "); w.until("For example"); whole(); stood = w.find("Only the oldest")[1]; assert abs(first - stood) <= 1, w.text()
  w.press(*w.find("Sort all")); w.until("› 1 "); w.until("17 whole boxes"); whole(); w.shown("asks_whole_table"); assert abs(w.find("Only the oldest")[1] - stood) <= 1, "an answer moves under a second press:\n" + w.text()
  w.press(*w.find("Type your own")); w.type("The third shelf stays, since I still read it each week, and so do the two boxes at the window until the last letter in them is older than a year. All else may go now, but show me the list of the cellar first, please."); w.until("first, please"); whole()
  w.rest(0.8); w.press(*w.find("Submit\\b")); w.until("got The third shelf")

def above_input(w):
  """A view that an agent opened leaves him the input, so the row of an open question stands above that input, and the input stays one box."""
  w.resize(120, 44); w.until("to main +script"); w.type("Go\r"); w.until("asks you +Which store.*click to answer"); w.rest(0.4)
  row, message, foot = w.find("asks you")[1], w.find("Message main")[1], w.find("Prompt")[1]
  assert row < message and foot - message == 2, f"the row at {row} cuts the input at {message} to {foot}\n{w.text()}"
  w.press(*w.find("click to answer")); w.until("enter answer"); w.type("1\r"); w.until("answered main: SQLite"); w.until("enter the other ways"); w.type("\x1b"); w.until("got SQLite")

def asks_back(w):
  """He answers a question with one of his own. It is no choice, and the question comes back with his words and the answer to them."""
  import re
  w.resize(100, 40); w.until("to main +script"); w.type("Go\r"); w.until("┃ Which store")
  w.type("\t"); w.until("enter answer"); w.type("Why this one?\r"); w.until("asked main back")
  w.until("▎ Why this one"); w.until("┃ It needs no server"); assert not re.search(r"got (Why|SQ)", w.text()), w.text()
  w.type("\t"); w.until("enter answer"); w.type("1\r"); w.until("got SQLite")

def puts_off(w):
  """A question that he puts off leaves the card and stays in one row, over a restart too, and a press there brings it back with the keys."""
  w.resize(100, 50); w.until("to main +script"); w.type("Go\r"); w.until("┃ 1 Which store"); w.type("\t"); w.until("⌃L later")
  w.type("\x0c"); w.until("for later  Which store"); w.until(r"2  \[ \] door"); assert "many writers" not in w.text(), w.text()
  w.type("\x1b"); w.until("/ commands"); w.rest(1.5); w.kill(); w.daemon(); w.open()
  w.until("for later  Which store"); w.until("Press enter to submit"); x, y = w.find("for later  Which"); w.press(x + 10, y)
  w.until("many writers"); w.until("enter submit")
  w.type("2\r"); w.until(r"2  \[ \] door"); w.rest(0.6); w.type("\r"); w.until(r"got \['Postgres', \['log'\]\]")

def keeps(w):
  """In a narrow window the card at rest says what his silence decides and when, whole. A question that he answered with one of his own comes back under its number, and the other one keeps its own. The words that say click take the press."""
  w.resize(66, 55); w.until("to main +script"); w.type("Go\r"); w.until("┃ 1 Where shall.* 2 Which col")
  w.until("SQLite is taken at \\d\\d:\\d\\d"); w.press(*w.find("1 Where shall")); w.until("enter answer")  # a letter begins a message until he turned to the card
  w.type("Does it need a server?\r"); w.until("asked main back"); w.until("it is asked again")
  w.until("1 Where shall.* 2 Which col"); w.type("\x1b"); w.until("/ commands"); w.until("1 Where shall"); w.press(*w.find("1 Where shall")); w.until("It needs none"); w.until("enter answer")
  w.type("\x0c"); w.until("for later  Where shall"); w.point(60, 2); w.type("\x1b"); w.until("/ commands"); w.press(*w.find("click to take it up")); w.until("It needs none"); w.until("enter answer")

def numbers(w):
  """One message with the numbers of two questions answers both, and says so before it goes. With a blank in front, and with other words, it stays a message."""
  w.resize(120, 50); w.until("to main +script"); w.type("Go\r"); w.until("┃ 1 Which store"); w.until("2 Which parts")
  w.type("1 file is red, 2 more are not"); w.rest(0.4); assert "enter answer" not in w.text(), w.text()
  w.type("\x15 1 postgres, 2 log and door"); w.rest(0.4); assert "enter answer" not in w.text(), w.text()
  w.type("\x151 postgres, 2 log and door"); w.until("enter answer +1 Postgres +2 log, door +start with a space")
  w.type("\r"); w.until(r"got \['Postgres', \['log', 'door'\]\]")

def lapses(w):
  """A question took the keys by itself and its time runs out with nobody there. It goes, and the input is his message again, with no press to go on."""
  w.until("to main +script"); w.type("Go\r"); w.until("Press enter to answer"); w.until("The rows live in SQLite"); w.until("Message main")
  assert "is closed" not in w.text(), w.text()

def pauses(w):
  """A pause with a time runs out. It is an ask to people with an end too, and no choice, so nothing of the card falls over it."""
  w.until("to main +script"); w.type("/pause minutes=0.1\r"); w.until("paused"); w.until(r"(?s)\A(?!.*paused).*Message main"); w.rest(1)
  assert "failed" not in w.text(), w.text()

def mine(w):
  """His own answer leaves the card at once, also while the session is busy, and nobody tells him that he answered first."""
  w.resize(120, 40); w.until("to main +script"); w.type("Go\r"); w.until("Press enter to submit"); w.press(*w.find("2  Postgres")); w.until("› 2  Postgres")
  stop = lambda how: subprocess.run(["pkill", f"-{how}", "-f", f"serve {w.room}"], check=True)
  stop("STOP")
  try: w.type("\r"); w.rest(2.5); seen = w.text()
  finally: stop("CONT")
  assert "answered main: Postgres" in seen and "many writers" not in seen, "his answer is on its way, and the card asks him again:\n" + seen
  w.until("The rows live in Postgres"); w.until("Message main"); assert "answered first" not in w.text() and "go on" not in w.text(), w.text()

LONG = """change = "\\n".join(["Shall it stand?", "```diff", " def keep(row):", "-  old(row)", "+  new(row)", *[f"+  step {n}" for n in range(60)], "```", "It is tried.", ""])
got = await choose(change, {"Take it": "it runs at once", "Leave it": ["it stays", "\\n\\n".join(f"REASONS {n}" for n in range(1, 41))]}, best="Take it")
say(f"got {got}")"""

def drawn(wide, high):
  """An image of one color and of this size."""
  import struct, zlib
  part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
  return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress((b"\0" + b"\xff\x80\x10" * wide) * high)) + part(b"IEND", b"")

def shares(w):
  """A list that opens below a question takes the room of its image and of what speaks for each answer, and never an answer: each name stands whole, the last row of the card is in sight, and one row in place of the image opens it. With room for all of it the image is whole."""
  (w.room / "app.png").write_bytes(drawn(900, 500))
  w.until("to main +script"); w.kill(); w.size, w.raw, w.terminal = (68, 55), b"", "kitty(0.41.1)"; w.open(); w.until("to main +script"); w.type("go\r"); w.until("┃ May the app"); w.until("Type your own answer")
  seats = lambda: sum(any(cell.data[0] == PLACE for cell in row.values() if cell.data) for row in w.screen.buffer.values())
  names = ("Yes: the old bound stays, and the app gets", "bound of its own  recommended", "Yes, and the part that both share gets", "more room\n", "No, the app waits", "Type your own answer")
  def stands():
    for one in names: w.until(re.escape(one))
    w.until("weight of 100"); w.until("the new app +press to see it"); w.rest(0.4); assert not seats(), f"a strip of {seats()} rows of the image:\n{w.text()}"
  stands(); w.until("It keeps its meaning"); w.type("/"); w.until("type to find more"); stands(); w.until("what speaks for each"); assert "It keeps its meaning" not in w.text(), w.text(); w.shown("shares")
  w.type("\x7f"); w.until("It keeps its meaning"); stands(); w.press(*w.find("press to see it")); w.rest(0.5); w.shown("shares_open"); w.type("\x1b")
  w.resize(110, 80); w.until("May the app"); end = time.monotonic() + 20
  while seats() < 6: assert time.monotonic() < end, f"{seats()} rows of the image:\n{w.text()}"; w.rest(0.3)
  w.shown("shares_whole")

def compares(w):
  """Two images to compare have one height and stand on the same rows, whatever the shape of each."""
  those = {name: drawn(*size) for name, size in (("desk", (900, 200)), ("phone", (400, 1200)))}
  for name, png in those.items(): (w.room / f"{name}.png").write_bytes(png)
  w.until("to main +script"); w.kill(); w.size, w.raw, w.terminal = (140, 44), b"", "kitty(0.41.1)"; w.open(); w.until("to main +script"); w.type("go\r"); w.until("Which page")
  high, end = {}, time.monotonic() + 30
  while len(high) < 2 or len({*high.values()}) > 1:
    assert time.monotonic() < end, f"the images are so many rows high: {high}"
    w.rest(0.3); high = {name: one[1] for one in w.images().values() for name, png in those.items() if one[2] == png}
  rows = lambda: [n for n, row in w.screen.buffer.items() if any(cell.data[0] == PLACE for cell in row.values() if cell.data)]
  w.rest(1.5); first = rows(); w.type("\x1b[B"); w.rest(1)
  assert first and len(first) == high["desk"] and rows() == first, f"one stands on the rows {first}, the other on {rows()}:\n{w.text()}"

def led(w):
  """One answer leads by far: it is taken with no card, its row says so, and /decisions has the other way."""
  w.until("to main +script"); w.type("/decisions\r"); w.until("(?m)No decision yet *$")
  assert "the other ways" not in w.text(), f"the foot offers a key for no row:\n{w.text()}"
  w.type("\x1b"); w.until("Describe a task"); w.type("/later "); w.until("No question is open"); w.type("\x15")
  w.type("go\r"); w.until("The rows live in SQLite"); w.until("took SQLite, 55 ahead of the next")
  assert "answers it" not in w.text() and "Press enter to answer" not in w.text(), f"he is asked all the same:\n{w.text()}"
  w.press(*w.find("took SQLite")); w.until("Asked a question +▾"); w.rest(0.3); w.press(*w.find("took SQLite")); w.until("take another way. /decisions has")
  w.type("/decisions\r"); w.until("SQLite +Where do the rows.*it led clearly"); w.rest(2)  # the logs come after what the window knows itself, and told another hour
  hours = [time.strftime("%H:%M", time.localtime(time.time() - back)) for back in range(0, 180, 60)]
  w.until(f"it led clearly +({'|'.join(hours)})"); w.type("\r"); w.until("It led clearly"); w.until("weight of 100"); w.until("Postgres +35")
def decided(w):
  """What was decided with nobody there shows the other ways at a press on its line, a second press on another way tells its agent once, and /decisions lists each one, also those of a task that asked nobody."""
  w.until("to main +script"); w.type("go\r"); w.until("The rows live in SQLite"); w.press(*w.find("nobody answered")); w.until("n = globals"); w.press(*w.find("nobody answered")); w.until("many writers, but a server.*weight 71")
  w.press(*w.find("Postgres  many")); w.until("Nobody answered"); w.until("SQLite +holds.* 82")
  w.press(*w.find("Postgres +71")); w.until("enter +take Postgres")  # one press takes nothing
  w.press(*w.find("Postgres +71")); w.until("take Postgres in place of SQLite"); w.until("I take Postgres")
  w.type("/away paint it\r"); w.until("I asked nobody and took 1 decision"); w.until("Which color.?: +red")
  assert "answers it" not in w.text(), f"he is asked all the same:\n{w.text()}"
  w.type("/decisions\r"); w.until("Decisions +2"); w.until("red +Which color.*nobody was asked"); w.type("\x1b[A\r"); w.until("SQLite +holds")
  w.type("\x1b"); w.until("Decisions +2"); w.type("\x1b"); w.until("Message main")
def one_row(w):
  """While a view is open a question is one row that covers none of its rows, a press on it opens the card whole, and esc leads back to the view."""
  w.until("to main +script"); w.type("go\r"); w.until("The rows live in SQLite"); w.until("blue.* 60\\b"); w.type("/decisions\r"); w.until("Decisions +1"); w.until("main asks you +Which color.* click to answer")
  assert "weight of 100" not in w.text(), f"the card stands below the view:\n{w.text()}"
  w.press(*w.find("asks you +Which color")); w.until("blue.* 60\\b"); wide = w.size; w.resize(66, 40); w.until("later   esc back|esc back")  # the card has the keys, so no sheet lies over it and its foot tells the way out
  w.resize(*wide); w.type("\x1b"); w.until("Decisions +1"); w.until("click to answer"); w.type("\x1b"); w.until("Message main"); w.until("blue.* 60\\b")
def overtaken(w):
  """What he types to a question that another window answers first is no order when he presses enter: it goes to nobody unasked."""
  two = type(w)(w.base)
  try:
    two.until("to main +script"); w.until("to main +script"); w.type("go\r"); w.until("enter answer"); two.until("enter answer"); w.rest(1); two.rest(0.5)
    w.type("no"); w.until("› no"); two.type("red\r"); two.until("got red"); w.until("got red"); w.until("@.* answered first: red"); w.type("\r"); w.rest(2)
    assert w.said() == ["go"], w.said()
  finally: two.kill()

def card_edits(w):
  """While a question has the keys, no key that edits reaches the message that he has begun, on an answer that is offered and on his own."""
  quiet(w)
  w.type("\t"); w.until("your draft: a draft"); w.until("› 1  SQLite")
  keys = "\x7f", "\x17", "\x1b\x7f", "\x0b", "\x15", "\x1b[3~", "\x01", "\x1bd"
  for key in keys: w.type(key); w.rest(0.1)
  w.type("\x1b[B\x1b[B"); w.until("› 3 "); w.rest(0.1)
  for key in keys: w.type(key); w.rest(0.1)
  w.type("one two three"); w.until("one two three"); w.type("\x17"); w.until(r"› 3 +one two\b(?! three)"); w.type("\x1b[H\x7f\x0b"); w.rest(0.3)
  assert "one two" not in w.text(), "ctrl+k leaves his own answer as it was:\n" + w.text()
  for key in keys: w.type(key); w.rest(0.1)
  w.type("\x1b"); w.until("enter send"); w.type("!"); w.until("a draft!")

def kept_words(w):
  """Another window answers first. What he had typed for that question becomes his message, or waits behind ctrl+s when he has one, and the next question takes the keys, never the one that closed."""
  w.kill(); at = w.base / "home/furb.toml"; at.write_text(at.read_text() + "kits.shortcuts.on = false\n"); w.open()  # the other one is as that of somebody else, who has no part in his draft
  two = type(w)(w.base)
  try:
    two.until("to main +script"); w.until("to main +script"); w.type("go\r"); w.until("enter answer"); two.until("enter answer")
    w.type("my red"); w.until("› my red"); w.type("\x1b"); w.until("/ commands"); two.type("blue\r"); two.until("answered main: blue")
    w.until("answered first: blue"); w.rest(0.5); w.type("!"); w.until("my red!")
    w.type("\t"); w.until("your draft: my red!"); w.until("Which size"); w.type("very large"); w.until("› very large"); w.type("\x1b"); w.until("enter send"); two.until("Which size"); two.type("small\r"); two.until("answered main: small")
    w.until("ctrl.s brings them back"); w.type("\x15"); w.rest(0.2); w.type("\x13"); w.until("very large"); w.type("\x15")
    w.type("a draft\t"); w.until("your draft: a draft"); w.until("Which wood"); w.type("of oak"); w.until("› of oak"); two.until("Which wood"); two.type("pine\r"); two.until("answered main: pine")
    w.until("answered first: pine"); w.type("\t"); w.until("ctrl.s brings them back"); w.until("Which name"); w.type("Ann"); w.until("› Ann"); w.type("\r")
    w.until(r"got \['blue', 'small', 'pine', 'Ann'\]"); w.until("a draft"); w.type("\x15"); w.rest(0.2); w.type("\x13"); w.until("of oak")
  finally: two.kill()

def folded(w):
  """On the page of another agent a question stands as one row, and a press opens it. Whole, it took half of the page of each agent."""
  w.resize(140, 44); w.until("to main +script"); w.type("make\r"); w.until("(?m)^ +She is here"); w.until("ann +idle"); w.rest(1)
  w.type("choose one\r"); w.until("it warms"); w.press(*w.find("ann +idle")); w.until("to ann +script"); w.until("main asks you +Which door"); w.rest(1.5)
  assert "it warms" not in w.text(), "the whole question stands on the page of another agent:\n" + w.text()
  w.press(*w.find("Which door")); w.until("it warms"); w.rest(0.6); w.type("\x1b"); w.until("main asks you +Which door")
  w.press(*w.find("Which door")); w.until("it warms"); w.rest(1); w.type("\r"); w.until(r"(?s)\A(?!.*main asks)")

def tells_heard(w):
  """The row of a question that he answered says that the answer is queued while its agent is paused, and that the agent read it and goes on once it does."""
  w.resize(110, 44); w.until("to main +script"); w.type("go\r"); w.until("weight of 100"); w.until("(?m)^ +I go on until")
  w.type("/pause\r"); w.until("paused"); w.rest(1.2); w.type("\t"); w.rest(0.3); w.type("\r"); w.until("rows live\\? +SQLite +queued")
  w.type("/wake\r"); w.until("Which color"); w.until("rows live\\? +SQLite"); assert "queued" not in w.text(), w.text()
  w.rest(1.2); w.type("\r"); w.until("sleep 60"); w.until("Red +(main read it and goes on|read)")

WINDOWS = {
  "tells_heard": ("""q = choose("Where do the rows live?", {"SQLite": [82, "one file"], "Postgres": [71, "many writers"]})
say("I go on until you " + "answer.")
---
got = await choose("Which color?", {"Red": [82, "warm"], "Blue": [71, "cold"]})
await bash("sleep 60")""", tells_heard),
  "one_row": ("""if "begun" not in globals():
  begun = True
  say("The rows live in " + await choose("Where do the rows live?", {"SQLite": [82, "one file"], "Postgres": [71, "many writers"]}, within=1) + ".")
  say("It is " + await choose("Which color?", {"red": [70, "warm"], "blue": [60, "cold"]}))""", one_row),
  "shares": ("""if globals().get("n") is None: n = 1; say("It is " + await choose("May the app have a bound of its own?\\n\\nYou set the bound of all before the app was wanted. The window below is drawn by the real widgets through the parts of the system, and that is a trial of some 500 lines.\\n\\nWith menus, images and several windows it needs about three times as much. All of it is 86 lines over the bound today, so these go in any case.\\n\\n![the new app](app.png)", {"Yes: the old bound stays, and the app gets a bound of its own": [74, "It keeps its meaning for all that runs today, and nothing is taken away from the terminal to pay for the app. The app can only draw, since its room is small, and the phone gets a question of its own once its size is known."], "Yes, and the part that both share gets a little more room": [58, "It is for what all share, and spares the work of making room first. But the bound then rises for the first time, and what rose once rises again, so the next app asks for more too."], "No, the app waits": [20, "Nothing changes, and nobody sees the app before the spring comes, while others show theirs already."]}) + ".")""", shares),
  "compares": ("""if globals().get("n") is None: n = 1; say("It is " + await choose("Which page?", {"wide": [55, "all at once", "![desk](desk.png)"], "tall": [50, "one hand", "![phone](phone.png)"]}))""", compares),
  "folded": ("""said = [t for w, t in history if w[0] == "@"]
if said and "make" in said[-1]:
  await talk("ann", begin={"model": me.model, "given": {"by": me.name}, "source": "", "row": 0})
  say("She is " + "here")
elif said and "choose" in said[-1]: say("I took " + await choose("Which door?", {"red": [50, "it warms"], "blue": [45, "it cools"]}))
else: say("again")""", folded),
  "pauses": ('say("heard")', pauses),
  "card_edits": (TWO, card_edits),
  "kept_words": ("""if "those" not in globals():
  those = [ask(str, f"Which {one}?", to="@people") for one in ("color", "size", "wood", "name")]
  say(f"got {await asyncio.gather(*those)}")""", kept_words),
  "overtaken": ("""say("got " + await ask(str, "Which color?", to="@people"))
---
say("an order came")""", overtaken),
  "led": ("""if globals().get("n") is None: n = 1; say("The rows live in " + await choose("Where do the rows live?", {"SQLite": [90, "one file"], "Postgres": [35, "a server to keep"]}) + ".")""", led),
  "mine": ("""if "got" not in globals():
  got = await choose("Where do the rows live?", {"SQLite": [82, "one file", "One file beside the log."], "Postgres": [71, "many writers", "A server on port 5432."]})
  say(f"The rows live in {got}.")""", mine),
  "lapses": ("""if globals().get("n") is None: n = 1; say("The rows live in " + await choose("Where do the rows live?", {"SQLite": [82, "one file"], "Postgres": [71, "many writers"]}, within=3) + ".")""", lapses),
  "decided": ("""n = globals().get("n", 0) + 1
if n == 1: say("The rows live in " + await choose("Where do the rows live?", {"SQLite": [82, "one file, but one writer"], "Postgres": [71, "many writers, but a server to keep"]}, within=1) + ".")
elif n == 2: say("I take " + "Postgres.")
else: say("It is " + await choose("Which color?", {"red": [70, "warm"], "blue": [30, "cold"]}))""", decided),
  "reads_on": (LONG, reads_on), "reads_low": (LONG, reads_low),
  "asks_back": ("""if "asked" not in globals():
  asked = choose("Which store?", {"SQLite": "one file", "Postgres": "a server"}, best="SQLite")
  say(f"got {await asked}")
elif not hasattr(asked, "second"):
  asked.second = asked.again("It needs no server.")
  say(f"got {await asked.second}")""", asks_back),
  "keeps": ("""if "one" not in globals():
  one = choose("Where shall the stock live?", {"SQLite": [82, "one file"], "Postgres": [71, "a server to keep"]}, best="SQLite", within=3600)
  two = choose("Which columns shall the report show?", ["name", "count"], best=["name"], many=True)
  await one
elif not hasattr(one, "second"):
  one.second = one.again("It needs none.")
  say("it is asked " + "again")
await two""", keeps),
  "puts_off": (TWO, puts_off), "numbers": (TWO, numbers),
  "fields": ("""got = await ask({"ok": bool, "how": typing.Literal["squash", "merge"], "why": str}, "May it land?", to="@people")
say(f"got {[got[k] for k in ('why', 'how', 'ok')]}")""", fields),
  "plain": ("""one = await ask(bool, "Shall I?", to="@people")
two = await ask(int, "How many?", to="@people")
three = await ask(typing.Literal["1. red", "2. blue"], "Which one?", to="@people")
say(f"got {one} {two} {three}")""", plain),
  "typed": ("""if "asked" in globals(): say("I read " + "it")
else:
  asked = choose("Which store?", ["SQLite", "Postgres"], best="SQLite")
  say(f"got {await asked}")""", typed),
  "asks_long": ("""await write("plan.md", "# How the parts are sorted\\n\\n" + "\\n\\n".join(f"Step {n} of the plan moves one part." for n in range(90)) + "\\n\\nThe last line of the plan.\\n")
got = await choose("May the parts be sorted this way?\\n\\nThe whole text is [plan.md](plan.md).\\n\\n| | Today | Proposed |\\n|---|--:|---|\\n| Kept | 12 | 7, into which the small ones that belong together are merged |\\n| Moved | 0 | 5: those that only few people need, each with a place of its own and a maker who looks after it |\\n\\n- **First**: nothing goes away for you.\\n- **Then** each part moves by itself.", {"Sort them": [70, "Less to look at, and each part keeps its maker."], "Leave them": [40, "Nothing changes."]}, his=True)
say(f"got {got}")""", asks_long),
  "asks_whole": ("""table = '| | Goes or changes | Example |\\n|---|---|---|\\n| A | 17 whole boxes | `shelf-one`, 20,340 pages |\\n| B | 21 lines of the list | the rule stays, its story goes |\\n| D | 173 pages of other boxes | notes that one reader needs |\\n| E | nothing: 8 rulings get a new home | "The cellar comes last" |\\n| F | rules that ended | full speed until Friday |\\n| G | 3 corrections | a door that was closed |'
got = await choose("May the notes be sorted by the list?\\n\\nIt takes the shelf from 494,929 to about 408,000 pages. Most of that is 13 boxes on the older house, which had its last visitor on 22 December. This includes the garden, and the notes on the boat, which still had a visitor on 23 December. Each rule gets its new home before a page goes, and I keep a copy of the private notes. The `cellar` is a question of its own, after this one.", {"Sort all of it": [88, "Pro: old and wrong pages are gone before the new owners begin. Con: a later look at the older house needs the archive.", table], "Sort some of it": [80, "Pro: you keep what I judged wrongly. Con: you read the list first. Tell me the numbers in your own words.", "For example: `A11 stays, D41 stays`"], "Only the oldest ones": [66, "Pro: the largest part, with the least risk. Con: wrong lines and ended rules stay in what all of you read each day.", "Only A1 to A17 without the four private ones. All else waits."]}, best="Sort all of it", his="What goes is gone for good")
say(f"got {got}")""", asks_whole),
  "above_input": ("""asked = choose("Which store?", ["SQLite", "Postgres"], best="SQLite")
say("/decisions", about="/")
say(f"got {await asked}")""", above_input),
  "submits": ("""got = await choose("Which of these may I repair now?\\n\\nWhat you leave out stays on the list.", {"The draft that is lost": [80, "three people met it"], "The slow start": [60, "two seconds at each start"], "The wrong hour": [40, "only in the summer"], "The old sign": [20, "nobody asked for it"]}, many=True, his=True)
say("got " + ", ".join(got))
say("got " + await choose("Which name shall it have?", {"Harbour": [60, "short"], "Lighthouse": [50, "says what it does"], "Not now": [40, "nothing changes"]}))
got = await ask({"name": str, "size": typing.Literal["small", "large"]}, "What shall the new box be?", "@people")
say(f"got {got['name']} {got['size']}")
code = "```python\\ndef open(path):\\n  return parse(read(path))\\n```"
long = "\\n\\n".join(f"Row {n} says what the change does at one place, and what a person sees there after it, with an example." for n in range(1, 25))
say("got " + await choose("Which form shall the reader take?\\n\\n" + long, {"One function": [60, "short", code], "A class": [50, "keeps the state", code.replace("def open", "class Reader")]}))""", submits),
  "undoes": ("""got = await choose("Delete the branch blue?\\n\\n" + "\\n".join(f"- Row {n} of what it holds" for n in range(1, 13)), {"Delete it": [80, "nobody uses it"], "Keep it": [40, "it costs nothing"]}, his="A branch that nobody pushed is gone for good.")
say(f"got {got}")""", undoes),
  "coded": ("""got = await choose("Which of `shop/target` may go?", {"`shop/target/debug`, last written today": [82, "it holds the `oldest` build"], "None": [20, "the disk is full"]}, his=True)
say("It is over")""", coded),
  "weighs": ("""await choose("Which store?", {"SQLite": [82, "one file, but one writer"], "Postgres": [71, "many writers, but a server to keep"], "Files": [9, "nothing to learn, but no search"]}, best="SQLite")""", weighs),
  "picks": (TWO, picks), "grabs": (TWO, grabs),
  "runs_out": ("""try: won
except NameError:  # the news that nobody answered asks for one more reply, which runs this again
  won = await choose('Shall I land it?', ['yes', 'no'], best='yes', within=6)
  say(f"got {won}")""", runs_out),
}
WINDOW_PLANTS = {
  "tells_heard": ('b.known["heard"] = min(later)', 'b.known["heard"] = 0.0'),
  "one_row": ("  if seen_ or elsewhere(a):", "  if elsewhere(a):"),
  "asks_long": ("  return column(*made)", "  return made[0]"), "asks_whole": ("if here not in looks: return rows if narrow", "if here not in looks: return [*rows, *[text('')] * 9] if narrow"), "above_input": ('plated = lies("sheet")', "plated = None"),
  "compares": ("if sizes else {}", "if 0 else {}"), "shares": ("  return tall(column(show(\"list\")), me.width)", "  return 0"),
  "folded": ("return a and a.end is None and not takes.on and view.agent", "return False and view.agent"),
  "card_edits": ("case _ if got := edited(key, s.text, s.caret):", "case _ if 0 and (got := edited(key, s.text, s.caret)):"), "kept_words": ("and k[7:] == which.at)]: saves(k); ", "and k[7:] == which.at)]: del kept[k]; "),
  "overtaken": ('return leave(a) if key in ("enter",', 'return (leave(a), press(key))[1] if key in ("enter",'),
  "led": (' if how.get("led") else f"nobody', ' if 0 else f"nobody'),
  "plain": ("SORTS.get(f.answer_type) or ", ""),
  "mine": ('p["line"].get("answer")): p for p', 'p["line"].get("answered")): p for p'),
  "pauses": ('.get("best") and how.get("until")', '.get("until")'),
  "lapses": ("return which.lent and not held", "return False and not held"),
  "decided": ('  if own.way == way: press("enter")\n  own.way = way', '  own.way = way; press("enter")'),
  "typed": ("dialogs[:] = [takes, *(d for d in dialogs if d is not takes)]", "dialogs[:] = [takes, *(d for d in dialogs if d is not takes)]; takes.on = True"),
  "submits": ('"bold pick", "choice submit")', '"bold pick", "")'),
  "undoes": ("len(f.names) + 1 if f.final is not None else ", ""),
  "coded": ('inline(name_, "bold", f"choice pick {i}")', '[(name_, "bold")]'),
  "weighs": ('right=(side, "dim")', 'right=("", "dim")'),
  "asks_back": ("back = words and ", "back = not words and "), "numbers": ("if not (got := numbered(draft.text)): return False", "return False"),
  "keeps": ("before if before and before not in held_ else max(", "max("),
  "puts_off": ('late.append(text(("for later  "', 'late.append(text(("put away  "'),
  "reads_on": ("  if count <= high: return column(", "  if 1: return column("), "reads_low": ("if small := low(", "if small := 0 and low(")}
NEEDS = ["invite"]  # picks asks a guest too
