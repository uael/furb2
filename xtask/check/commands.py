"""commands: is each action one function with two doors? Each function that a person can call runs once in a program of a model and once for
each way to write its command, on every kit, and all must send the same events and come to the same end.

  uv run --no-project -p 3.15 python -B xtask/check/commands.py

It fails a function with no first line, one that no case brings to a good end, and one that breaks on words that its signature offers. The
words come from the types, so an action of a new kit is checked too. One that needs more than any word of its type names it in OURS, and one of a kit in WORDS of the check of its kit. HIS there names what a person alone does.

Whom a function is for stands in `COMMANDS` of its kit, and in `_COMMANDS` of the engine: some words when a person uses it, "" when it is for agents, "/new" at an older name. One of ours that is not named there is a fault,
and so are words that are too long for a row of the list.

What a word names stands in `WORDS` there, so that the window offers it: a kind, a few values, or "" for his own words. A word of the list that says nothing is a fault.

Which words a line means, no type can say. So LINES holds what a person types with no name before it, and what each word of the function must get. A
function with several words that has no such line is a fault."""
# /// script
# requires-python = "==3.15.*"
# [tool.furb.commands]
# when = "change"
# reads = ["crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py", "crates/furb-agent/interpreter/renew.py", "kits", "crates/furb-client/widgets"]
# ///
import functools, inspect, json, multiprocessing, os, pathlib, pickle, re, sys, typing
from collections import Counter
from names import windows, wordy
from orders import quiet, CHECKS, LATER, TEXTS, Broken, Walk

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
ANY = {str: ("some", "some"), bool: ("yes", True), int: ("3", 3), float: ("2.5", 2.5), list: ("a b", ["a", "b"])}
OURS = {  # what is written, and what the function takes: a text stands for the name of what runs in the walk
  ("ask", "answer_type"): ("int", "int"), ("ask", "first_programs"): ("['answer(7)']", ["answer(7)"]), ("answer", "value"): ("7", 7), ("answer", "id"): "ask", ("stop", "name"): "bash", ("kit", "name"): (LATER[0], LATER[0]),
  ("files", "known"): ("{}", {}), ("bash", "ok"): ("(0,1)", (0, 1)), ("say", "to"): ("@bob", "@bob"), ("skill", "name"): ("x", "x"),
}
for check in CHECKS.values(): OURS |= getattr(check, "WORDS", {})
NOT = {"show"}  # it is a function, which /run takes and no word can be
ALWAYS = {("write", "text"), ("answer", "id")}  # write(text) takes a Text that a program holds, and answer(value) the ask of its program
for one in CHECKS.values(): OURS |= getattr(one, "OURS", {}); ALWAYS |= getattr(one, "ALWAYS", set())  # a kit names its own words
HIS = {name: before for one in CHECKS.values() for name, before in getattr(one, "HIS", {}).items()}  # what a person alone does, with the command that he gives before it: a program is refused, and he is not
TELLS = {name for one in CHECKS.values() for name in getattr(one, "TELLS", ())}  # a kit names what tells a person something else than a program on purpose
LINES = {
  "/bash grep -c red *.txt": {"command": "grep -c red *.txt"}, "/read my notes.md": {"path": "my notes.md"}, "/write notes.txt a red  door": {"path": "notes.txt", "text": "a red  door"},
  "/ask str which door is it": {"answer_type": "str", "message": "which door is it"}, "/ask to=bob str which door": {"to": "bob", "answer_type": "str", "message": "which door"}, "/answer the red one": {"value": "the red one"},
  "/files a.txt b.txt": {"paths": ["a.txt", "b.txt"]}, "/forget [] the red one": {"keep": [], "text": "the red one"}, "/say the red one": {"text": "the red one"}, "/allow bob read": {"who": "bob", "may": "read"}, "/rename bob red": {"name": "bob", "new": "red"}, "/config kits.x.y some words": {"key": "kits.x.y", "value": "some words"}, "/config kits.x.y": {"key": "kits.x.y"}, "/config kits.x.y value=some words": {"key": "kits.x.y", "value": "some words"},
}
for one in CHECKS.values(): LINES |= getattr(one, "LINES", {})
WHO = "|".join([r"@?\bada\b", r"\bagent\b", *(one.WHO for one in CHECKS.values() if hasattr(one, "WHO"))])
PROGRAM = """
import inspect
try:
  _got = {name}(**{words!r})
  if inspect.isawaitable(_got): _got = await _got
  ended = ["ends", "" if _got is None or _got is True else _got if isinstance(_got, str) else repr(_got)]
except furb.Refused as why: ended = ["refuses", str(why)]
except Exception as why: ended = ["breaks", repr(why)]
print("ended")
"""

def begun(texts):
  """An agent at rest on every kit, with a call that runs, an open ask, and the reply that is asked for it."""
  walk = Walk(texts, [n for n in texts if n != "engine"])
  walk.furb.me.given = {"by": "main"}  # the first agent of a session refuses what each other one does, such as its own pause
  walk.sent, inner = [], walk.kernel.step
  def step(data):
    got = inner(data); walk.sent += json.loads(got)["calls"]
    return got
  walk.kernel.step = step
  walk.step("message", "@ada", "", "", "hello"); settle(walk, ())
  walk.give(reply(walk), ["\n".join(["lasts = bash('lasts')", *(one.BEGUN for one in walk.checks if hasattr(one, "BEGUN"))]), 100])
  walk.step("ask", f"ask{walk.rows + 1}", "int", "from a person", [])
  walk.own = {"bash": next(n for n, a in walk.open.items() if a[2] == ["lasts", "", 600, "."]), "ask": [*walk.answer_types][0], "people": next((n for n, a in walk.open.items() if a[0] == "ask" and a[2][0] == "@people"), "ask0")}
  settle(walk, walk.own.values()); walk.sent.clear()
  walk.next = apart(called, walk, "str", {})[0]
  return walk

def reply(walk): return next(n for n, a in walk.open.items() if a[0] == "reply")

def valued(walk, kind):
  """A value of this type."""
  if isinstance(kind, dict): return {k: valued(walk, one) for k, one in kind.items()}
  for v in (7, "some", True, ["a"], [50, 50], [["a"], "some"], *(typing.get_args(kind) if typing.get_origin(kind) is typing.Literal else ()), None):
    if walk.kernel.fits(v, kind): return v
  raise Exception(f"valued() has no value of {kind}")

def settle(walk, keep):
  """End each call but a reply, and let the clock run once none is open, since a kit may set it for what lasts."""
  for _ in range(40):
    ends = [(n, a) for n, a in walk.open.items() if a[0] != "reply" and n not in keep]
    for name, (kind, _, words) in ends:
      if name not in walk.open: continue
      if kind == "kit": walk.takes(name, words[0])
      elif kind == "ask": walk.give(name, valued(walk, eval(words[1], {"typing": typing})))
      else: walk.give(name, walk.good(kind, words))
    if ends: continue
    if walk.clock is not None: walk.tick()
    if walk.clock is None and all(a[0] == "reply" or n in keep for n, a in walk.open.items()): return
  raise Exception(f"these never end: {walk.open}")

def came(walk, own):
  """What was sent, with no name of the program, of its ask, or of a row, and without what replies and commands alone bring.
  A command can come while a reply is asked, and a program cannot, so the stop of that reply is no difference of the two doors. Nor is the
  size of the program itself, which stands in the past while a command does not. Who did it is the person by one door and the agent by the other.
  A call that a kit holds until the agent read what it needs, and sends again as it was, counts as sent once: a person has nothing to read first."""
  one = lambda e: re.sub(r"\bit [\d,]+, |[\d,]+(?= tokens)|" + WHO, "", re.sub(r"\b([a-z]+)\d+\b", r"\1", json.dumps([e[0], "" if e[1] in (own, "room", walk.own["ask"], None) else e[1], *e[2:]]).replace(own, "it")))
  got = [one(e) for e in walk.sent if e[0] not in ("reply", "commands", "bound") and not (e[0] == "stop" and e[2].startswith("reply")) and e[:1] + e[2:4] != ["say", "@ada", own]]
  for at in [n for n, said in enumerate(got) if said.startswith('["stop"')][::-1]:
    kind = json.loads(got[at])[2]
    again = next((n for n in range(at + 1, len(got)) if got[n].startswith(f'["{kind}"') and got[n] in got[:at]), 0)
    if again: del got[again], got[at]
  return got

def apart(work, *words):
  """What this gives, or raises, in a copy of this process. So each case has an agent that just began, and only the first one waits for that: it took nine tenths of the time."""
  ear, mouth = os.pipe()
  if not (pid := os.fork()):
    try: said = True, work(*words)
    except BaseException as why: said = False, why if isinstance(why, Broken) else Exception(repr(why))
    with open(mouth, "wb") as to: pickle.dump(said, to)
    os._exit(0)
  os.close(mouth)
  with open(ear, "rb") as at: said = at.read()
  os.waitpid(pid, 0)
  good, got = pickle.loads(said)
  if not good: raise got
  return got

def called(walk, name, words):
  own = reply(walk)
  walk.give(own, [PROGRAM.format(name=name, words={k: v for k, (_, v) in words.items()}), 100]); settle(walk, walk.own.values())
  how, end = walk.kernel.names.get("ended", ["never ends", ""])
  return came(walk, own), (how, end[:])  # a cut of a Text is a plain str, which goes over a pipe as it is

def without(walk, sent, came=()):
  """What a function sent, less what each program brings, also one that does nothing: a reply follows it, for which a kit looks at the files or at how it goes. A command has none."""
  sent = [*sent]
  for one in walk.next:
    if sent.count(one) > [*came].count(one): del sent[len(sent) - 1 - sent[::-1].index(one)]
  return sent

def given(walk, line):
  own = f"command{walk.rows + 1}"
  walk.command(line); settle(walk, walk.own.values())
  return came(walk, own), walk.asks[own][1]

def cases(walk, name, f):
  """Each line that gives the words of a function, with what the function takes for them: those that must be there, and all."""
  def value(p, kind):
    ours = OURS.get((name, p.name), ANY.get(kind, ("7", 7)))
    return (walk.own[ours],) * 2 if isinstance(ours, str) else ours
  every = {p.name: (p, value(p, kind)) for p, kind in walk.furb._words(f) if p.name not in NOT}
  must = {k: v for k, (p, v) in every.items() if p.default is p.empty or (name, k) in ALWAYS}
  tight = lambda k, said: f"{k}={said}" if " " not in said else f"{k}=[{', '.join(map(repr, said.split()))}]".replace(", ", ",")
  for words in (must, {k: v for k, (_, v) in every.items()}) if len(every) > len(must) else (must,):
    yield " ".join([f"/{name}", *(tight(k, said) for k, (said, _) in words.items())]), words
    bare = [k for k in must if (name, k) not in ALWAYS and (" " not in every[k][1][0] or k == [*must][-1])]  # of two texts with no name only the last can hold a space
    if bare: yield " ".join([f"/{name}", *(tight(k, said) for k, (said, _) in words.items() if k not in bare), *(words[k][0] for k in bare)]), words

def reached(walk, line):
  """What the function of a line would get, without its call."""
  (name, _, rest), all_, got = line[1:].partition(" "), walk.furb._actions, {}
  walk.furb._actions = lambda of="": {name: functools.wraps(all_()[name])(lambda **words: got.update(words))}
  try: walk.furb._call(name, rest)
  except walk.furb.Refused as why: return str(why)
  finally: walk.furb._actions = all_
  return got

BEGUN = None  # one agent on the texts as they stand, from which each process of the pool is a copy. No case changes it, since each is played apart

def faults(texts, seen, alone=None):
  """Each fault as it is found, so a planted one ends its search at the first. `alone` looks at one function, and "" at what holds for them all."""
  walk = BEGUN if texts is TEXTS and BEGUN else begun(texts)
  if not alone: yield from said(walk)
  for name, f in walk.furb._actions().items():
    if alone in (None, name) and name not in older(walk): yield from doors(walk, seen, name, f)

def older(walk):
  """The names that a function had before. Each only leads to the one of now, which the scene `renamed` of xtask/check/orders.py plays."""
  return {name for one in walk.furb.kits.values() for name, now in one.COMMANDS.items() if now[:1] == "/"}

def said(walk):
  """What is wrong with what a person is offered, and with the lines that he types."""
  yield from [f"{name} has no first line, so nobody could be offered it" for name, f in walk.furb._actions().items() if not (inspect.getdoc(f) or "").strip()]
  yield from [f"{line} gives {got}, and it means {words}" for line, words in LINES.items() if (got := reached(walk, line)) != words]
  for kit, one in walk.furb.kits.items():
    if kit not in CHECKS and not (kit in TEXTS and "def " in TEXTS[kit] and one.COMMANDS): continue
    yield from [f"{kit} does not say whom {name}() is for: give it a word in COMMANDS" for name in walk.furb._verbs(one) if name not in one.COMMANDS]
    yield from [f"COMMANDS of {kit} names {name}, which it does not give" for name, now in one.COMMANDS.items() if now[:1] != "/" and name not in walk.furb._verbs(one)]
  every = {name: now for one in walk.furb.kits.values() for name, now in one.COMMANDS.items()} | walk.furb._COMMANDS
  yield from [f"/{name} says {now!r}: six words at most before its first point, the first with a capital, no name of a function and no `you`, and twenty words at most behind it" for name, now in every.items() if wordy(now)]
  means = {(name, kit, word): of for kit, one in walk.furb.kits.items() for name, words in one.WORDS.items() for word, of in words.items()} | {(name, "", word): of for name, words in walk.furb._WORDS.items() for word, of in words.items()}
  drawn = {path.relative_to(ROOT): path.read_text() for path in (*(ROOT / "crates/furb-client/widgets").glob("*.py"), *(ROOT / "kits").glob("*/window.py"))}
  brings = {kind for text in drawn.values() for kind in re.findall(r'complete\("([^"]+)"\)', text)}
  commands = {"clear"} | {*walk.furb._actions()} - older(walk) | {name for name, _ in windows(ROOT)}
  # /clear is of the session itself, so it stands with no kit too.
  yield from [f"{path}: known_as({name!r}) leads to no command of now" for path, text in drawn.items() for name in re.findall(r'^known_as\("([^"]+)"', text, re.M) if name not in commands]
  for kit, given in walk.furb._by_kit().items():
    labels = walk.furb._COMMANDS if kit == "furb" else walk.furb.kits[kit].COMMANDS
    for name, f in given.items():
      if labels.get(name, "/")[:1] in ("", "/") or f"/{name}" in brings or kit != "furb" and kit not in CHECKS and kit not in TEXTS: continue
      yield from [f"/{name} does not say what its word {p.name} names: give it a kind in WORDS, or \"\" when a person writes what he likes" for p, kind in walk.furb._words(f) if kind is str and (name, "" if kit == "furb" else kit, p.name) not in means]
  yield from [f"WORDS says that {word} of /{name} is {of!r}, and no window brings that kind" for (name, _, word), of in means.items() if isinstance(of, str) and of and of not in brings]
  yield from [f"WORDS names {word} of /{name}, which takes no such word" for name, kit, word in means if not (f := walk.furb._by_kit()[kit or "furb"].get(name)) or word not in inspect.signature(f).parameters]
  several = {n for n, f in walk.furb._actions().items() if any(kind in (str, int, float) and p.kind is not p.KEYWORD_ONLY for p, kind in walk.furb._words(f)[1:])}
  yield from [f"no line of LINES says which words of /{name} go where" for name in sorted(several - older(walk) - {line[1:].split()[0] for line in LINES})]

def uncounted(text):
  """The words without their numbers: a count of the context is right at its moment, and a command comes at another one than a program."""
  return re.sub(r"\s*\d[\d,]*", " 0", text)

def doors(walk, seen, name, f):
  """What is wrong with one function, through both of its doors."""
  if name in HIS:  # with TELLS he reads more than "done", which its kit judges in a scene
    after = lambda work, *words: apart(lambda: (HIS[name] and given(walk, HIS[name]), walk.sent.clear(), work(walk, *words))[2])
    for line, words in cases(walk, name, f):
      (sent, (how, end)), (_, answers) = after(called, name, words), after(given, line)
      seen[how if how != "refuses" else "ends"] += 1  # its good end is that of the person
      if how != "refuses" or without(walk, sent): yield f"{name}(**{words}) is of a person alone, and a program {how} with {end!r} and sends {sent}"[:700]
      if answers != ["done"] and name not in TELLS: yield f"{line} of a person is answered {answers}"[:700]
    return
  ends, end = [], ""
  for line, words in cases(walk, name, f):
    try: (sent, (how, end)), (came, answers) = apart(called, walk, name, words), apart(given, walk, line)
    except Broken as why: yield f"{line}: {why}"[:700]; continue
    seen[how] += 1; ends.append(how)
    if how in ("breaks", "never ends"): yield f"{name}(**{words}) {how}: {end[:200]}"
    elif came != without(walk, sent, came): yield f"{line} sends {came}, and the function sends {sent}"[:700]
    elif len(answers) != 1 or name not in TELLS and not uncounted(answers[0]).endswith(uncounted(walk.furb.shorten(end, 2000).strip() or "done")): yield f"{line} is answered {answers}, and the function {how} with {end!r}"[:700]
  if "ends" not in ends: yield f"{name} never comes to a good end: {end[:200]}"

PLANTS = [
  ("a word with = is lost", "    given[m[1]] = m[2]\n", "    pass\n"), ("a type is not taken", "  if kind is str: return said\n", "  return said\n"),
  ("a list stays a text", '  if kind is list and said[:1] != "[": return said.split()\n', ""), ("the rest is cut", 'else (rest.removeprefix(', 'else (rest[:3].removeprefix('),
  ("the text of a file goes into its name", " or q.default is None and k is str", ""), ("a name takes the words after it", '"id", "to", "name", "key", "label"', ""), ("a text gives words away", "(t in (bool, int, float) or p.name in", "(True or p.name in"),
  ("a number takes the words after it", "t in (bool, int, float) or ", ""), ("the last word keeps its name", '.removeprefix(p.name + "=")', ""),
  ("a function has no first line", '  """Take furb and its kits as their files are now. Work goes on."""\n', ""), ("a verb does not say whom it is for", '"commit pull_request', '"pull_request', "git"), ("a word does not say what it names", '"later": {"name": "question"}, ', "", "choose"), ("a word names what no window knows", '"resume": {"name": "paused agent"}', '"resume": {"name": "sleeper"}', "agents"), ("a word of other programs leads to a name of before", '"compact": "Compact the context. ', '"compact": "/filled", "gone": "', "compact"), ("what stands behind the point names a function", "until /resume or", "until resume() or", "agents"), ("the list says too much", '"Change the model"', '"Change the model from your next reply on"'),
  ("an agent does what a person alone does", "  if not p or not p.who: raise Refused(", "  if False: raise Refused(", "shortcuts"), ("a person is refused what he alone does", "  if not p or not p.who: raise Refused(", "  if True: raise Refused(", "shortcuts"),
  ("the answer is lost", "    told, failed = \"\" if got is None", "    told, failed = \"\" if got is not None"),
]

def one(plant):
  """The faults of the text as it stands in one function, or whether a planted one is seen, in a process of its own."""
  if isinstance(plant, str): return [*faults(TEXTS, seen := Counter(), plant)], seen
  name, old, new, text = (*plant, "engine")[:4]
  if TEXTS[text].count(old) != 1: return f"planted: {name}: its place is gone"
  return None if any(faults({**TEXTS, text: TEXTS[text].replace(old, new)}, Counter())) else f"planted: {name}: NOT SEEN"

if __name__ == "__main__":
  quiet()
  BEGUN = begun(TEXTS)
  names = ["", *BEGUN.furb._actions()]
  with multiprocessing.get_context("fork").Pool() as pool: told = pool.map(one, [*names, *PLANTS], 1)
  bad, seen, missed, count = [fault for own, _ in told[:len(names)] for fault in own], sum((seen for _, seen in told[:len(names)]), Counter()), told[len(names):], len(names) - 1
  if count < 10 or seen["ends"] < count: bad.append(f"only {count} functions and {dict(seen)}")
  missed = [line for line in missed if line]
  print(f"{len(bad)} faults: {count} functions, and their programs: {dict(seen)}", *bad[:12], *missed, sep="\n")
  sys.stdout.flush()
  os._exit(bool(bad or missed))
