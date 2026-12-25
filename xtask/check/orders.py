"""orders.py WALKS SEED [--plants] [-v] [WORD ...], or orders.py SCENE ...: play events in random orders on the text that an agent runs, and check its laws after each one.

No process, no disk and no clock take part, so a walk is a pure function of its number. Each walk runs with a random part of the kits, one
in four with none, so the core must hold without any of them. This file names no kit: the folder of each brings a check.py with its own
programs, files, laws and faults. An event can also be another text of furb or of its kernel, a kit that comes, changes or goes, a command or a copy of the agent. After the walks come the scenes: an agent that is stuck in one way each, and one that only looks so. The laws:
  waits    each open ask names at least one call that is open, or the clock
  one      at most one reply runs at a time
  due      while no reply runs, no ask is left that must be asked
  fair     an ask that must be asked sees each other ask asked once at most before it
  fresh    a message goes to the model before anybody is asked what to do
  answered a reply that was asked is stopped only by a person who stops its ask, or who speaks before anything of it came
  left     work that was left to run is stopped only by a person who stops its ask
  grow     what a model has read changes only when it forgets
  kept     the text of an open ask is never gone
  heard    each message of a person stands in exactly one turn
  once     the end of a command that no word awaited is told once, and that of an awaited one never
  noise    no turn tells of a task that the collector of Python found
  kit      a kit that comes again hears each event once
  copy     a copy runs nothing of the programs of its source, whatever wakes or collects them
  type    a person answers with a value of the type that was asked, or with nothing
  setup    nobody is answered before the programs that an agent was created with have run, but a person who called
  picked   a function picks what stays of a past, what people said stays too, and a part that it makes is refused
  first    a message of a person is read before any other ask is asked
  stop     a program that is stopped by its name ends
  hook     each function that hears an event takes the words that the daemon gives with it
  shown    what a show picks is told once, whether its read is awaited or not, and a read with no show is not told
  free     what a program printed goes when the model forgets it
  owed     a call that nobody awaits, and one that cannot work here, are told
  runs     a turn names all that still runs for its ask
  gone     a kit that is turned off leaves no hook, no verb, no program and no call, and the next turn names its verbs and nothing else of it
  command  a command wakes no model, and who gave it gets one answer
  ring     no program waits for itself, also through another one
  undone   after a step was undone the agent reads why, and what was let go runs no more
  back     an agent that went back reads so, and goes on from there under all the other laws, with what still stands outside
  model    no reply is asked of another model than the one that the agent has now
  shared   a program that is stopped, or whose time is over, ends no call that another one awaits
  asked    a model is asked with the turns that its agent has, also after some were forgotten
  owner    the end of what a command left to run is told to who gave it, and wakes no model
  end      once the model answers and the calls end, each ask gets its answer and nothing runs, within a bound of replies
Each planted fault, of the core and of each kit, must break a law, or this check proves nothing. It exits 1 on a fault.
It prints what is wrong and counts the rest. With -v it also says which law saw each planted fault. A planted fault whose place is gone is
told before all.

  orders.py WALKS SEED             plays the walks and the scenes, and tells each planted fault whose place is gone. Each landing plays this
  orders.py WALKS SEED --plants    plays the scenes and each planted fault, and no walk of the right text. It runs once on main after a landing
  orders.py WALKS SEED WORD...     plays the same for the planted faults whose name holds one of the words: play yours before it lands
  orders.py WALKS SEED SEED...     plays the walks of several seeds at once, with no planted fault, and names each walk that breaks
  orders.py --walk NUMBER SEED     tells that walk: each event with its row and its calls, up to the law that broke. '--see=me.used' adds after each event
                                   what that is by then, with walk, furb and me at hand, so nobody writes a script to look
  orders.py WORDS                  plays the scenes whose name holds these words, or the planted faults, in one process that waits for no place, and tells all that the agent of a broken one read"""
# /// script
# requires-python = "==3.15.*"
# [tool.furb.walks]
# split = 3
# when = "commit"
# reads = ["crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py", "crates/furb-agent/interpreter/renew.py", "kits"]
# args = ["250", "1"]
# [tool.furb.walks_all]
# split = 3
# when = "after"
# reads = ["crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py", "crates/furb-agent/interpreter/renew.py", "kits"]
# args = ["600", "1"]
# [tool.furb.plants]
# when = "after"
# split = 12
# reads = ["crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py", "crates/furb-agent/interpreter/renew.py", "kits"]
# args = ["600", "1", "--plants"]
# ///
import ast, asyncio, builtins, functools, gc, hashlib, json, multiprocessing, os, pathlib, random, re, resource, shutil, signal, subprocess, sys, tempfile, threading, time, tomllib, types, typing
from collections import Counter

ROOM = pathlib.Path(tempfile.gettempdir()) / "furb-scenes"  # what the scenes write, a folder for each run. One that was killed takes nothing away, and 28 repositories of such runs stood in one folder: the next run does
for old in ROOM.glob("[0-9]*"):
  try: os.kill(int(old.name), 0)
  except ProcessLookupError: shutil.rmtree(old, ignore_errors=True)
  except OSError: pass  # of another person
tempfile.tempdir = str(ROOM / str(os.getpid())); os.makedirs(tempfile.tempdir, exist_ok=True)

root = pathlib.Path(os.environ.get("FURB_ROOT") or pathlib.Path(__file__).resolve().parents[2])
for name in [name for name in os.environ if name[:4] == "GIT_"]: del os.environ[name]  # the check of a kit makes a repository, and in a hook it would commit into this one
sys.modules["_furb"] = types.ModuleType("_furb")
sys.modules["_furb"].library = lambda name: None
KERNEL, RENEW = (root / "crates/furb-agent/interpreter/kernel.py").read_text(), (root / "crates/furb-agent/interpreter/renew.py").read_text()
TEXTS = {"engine": (root / "crates/furb-agent/text/engine.py").read_text(), **{p.parent.name: p.read_text() for p in sorted((root / "kits").glob("*/agent.py"))}}
TEXTS["beat"] = "@on('created', 'kit')\nasync def _beat(*_):\n  bash('beat')\n  await asyncio.sleep(1)\n  me.beats = getattr(me, 'beats', 0) + 1"  # a program of a kit that waits for the clock alone, with a call that nothing awaits
GIVEN = {p.parent.name: {"folder": f"/kits/{p.parent.name}", **{k: one.get("default") for k, one in tomllib.loads(p.read_text()).get("settings", {}).items()}} for p in sorted((root / "kits").glob("*/kit.toml"))}
LATER = [p.parent.name for p in sorted((root / "kits").glob("*/kit.toml")) if not tomllib.loads(p.read_text())["default"] and (p.parent / "agent.py").exists()]  # an agent loads these when it needs them
CHECKS = {}
AT = ["/session", "/furb"]  # where the session and furb keep folders, which the daemon tells each agent at its creation
for path in sorted((root / "kits").glob("*/check.py")):
  CHECKS[path.parent.name] = found = types.ModuleType(f"check of {path.parent.name}")
  exec(compile(path.read_text(), str(path), "exec"), found.__dict__)
kept = functools.lru_cache(maxsize=512)(compile)
def compiled(source, *how, **more):
  """A text is compiled once for all sandboxes of this process. A tree is made anew, since who asked may change it."""
  return kept(source, *how) if len(how) == 2 and not more and isinstance(source, str) else plain(source, *how, **more)
plain, builtins.compile = compile, compiled  # the engine compiles its kits by it
if os.getpriority(os.PRIO_PROCESS, 0) < 10: os.setpriority(os.PRIO_PROCESS, 0, 10)  # what a person uses goes first, whoever plays this

def quiet():
  """For a main alone, since interpreter.py calls sys.excepthook for each fault and goes on. A walk that is over says nothing, and a fault ends the process at once:
  while Python ends, the collector closes a program that catches its stop when sys.monitoring calls None, and it grew to 17 GB in 13 s."""
  def ends(*x): sys.stdout.flush(); sys.__excepthook__(*x); sys.stderr.flush(); os._exit(1)
  sys.unraisablehook, sys.excepthook = lambda *_: None, ends

PROGRAMS = [
  "pass", "answer(1)", "print('seen')", "raise ValueError('mine')", "a = bash('left')", "await bash('waited')", "a = bash('left'); answer(2)",
  "answer(3); await bash('after')", "answer(3); await asyncio.Event().wait()", "answer(4); raise ValueError('after')", "await ask(int, 'myself')", "await ask(int, 'person', '@people')",
  "await asyncio.sleep(1)", "await asyncio.Event().wait()", "bash('stopped').cancel()", "await asyncio.wait([bash('timed')], timeout=1)",
  "await asyncio.gather(bash('one'), bash('two'))", "say('hello')", "say('done', '@ada', 'src/log.rs:1'); answer(5)", "this is no program",
  "async with asyncio.timeout(1): await bash('slow')", "await bash('waited'); answer(8)", "await asyncio.gather(bash('one'), bash('two')); answer(9)", "answer(Refused('no way'))",
  "[answer(6, id) for id in [*asks] if id != 'room']", "await ask(int, 'crafted', first_programs=['b = bash(\"made\")', 'await b; answer(7)'])",
  "forget([], 'in short')", "forget([t[0] for t in history[-3:]], 'in short')", "await kit('extra'); print(extra())", "await kit('none')", "await read('a')", "await read('quiet')", "read('quiet')",
  "await read('shown', grep('text'))", "read('shown', span())", "await asyncio.gather(read('shown', defined()), read('shown', grep('t')))", "(await read('a')).edit(9, 9, 'x')",
  "forget(lambda history: history[:3], 'in short')", "forget(lambda history: [['made', 'up']], 'in short')", "await talk('', look='', agents=True)", "await talk('kid', begin={'model': '', 'given': {}, 'source': '', 'row': 0})", "await talk('kid', end='keep')",
  "talk('twin', begin={'model': '', 'given': {'first_programs': ['print(1)', 'await bash(\"timed\")', 'raise ValueError(2)']}, 'source': me.name, 'row': 0})",
  "t = await read('a'); await write(t.replace('a', 'c').append('d'))", "write('new', 'x')", "print('seen'); forget([], 'in short')",
]
COMMANDS = {  # each with its answer, or with nothing when that depends on the moment
  "/model opus/high": "opus/high", "/effort low": "opus/low", "/bash echo x  y": "ok", "/run print('p'); 1 + 1": "p\n2", "/run await bash('timed')": None, "/run late = bash('late')": "done", "/config kits.x.y some words": "told", "/say hello to=@ada": "done", "/read a": "a text",
  "/stop none": "nothing named none runs", "/close": None, "/forget keep=[] in short": "done", "/bash": "/bash needs command", "/none x": "no command has the name /none", "/reload x": "/reload takes no more words, and not 'x'", "/bash x timeout=soon": "timeout takes number, and not 'soon'",
}
HELD = "box = globals().setdefault('box', asyncio.Queue())\nasync def held(own):\n  try: await box.get()\n  finally: bash(f'held {own}')\nawait held(me.name)"
OWED = {"asyncio.sleep(3)": "never awaited", "import time; time.sleep(1)": "does not work here", "input('x')": "does not work here", "open('x')": "does not work here", "glob.glob('*')": "does not work here"}
RING = ["await asyncio.gather(*running.values(), return_exceptions=True)", "await asyncio.gather(*[t for n, t in running.items() if n != program.get()])", "for t in [*running.values()]: await t"]
SHARED = """common = globals().get('common')
if common is None or common.done(): common = bash('shared')
awaits = globals().setdefault('awaits', {})
try: awaits[program.get()] = 0; await common
finally: awaits.pop(program.get())"""  # each of the programs that await one call stands there, with 1 when its time can end
SHARES = [SHARED, SHARED.replace("await common\n", "await asyncio.gather(common, asyncio.sleep(0))\n"), SHARED.replace("try: awaits[program.get()] = 0; await common", "try:\n  awaits[program.get()] = 1\n  async with asyncio.timeout(1): await common")]
PROGRAMS += [*SHARES * 2, *RING * 2, *[HELD, "globals().setdefault('box', asyncio.Queue()).put_nowait(1)"] * 3, *OWED, "a = bash('stopped'); stop(a.id)", "[stop(n) for n in [*running] if n != asyncio.current_task().id]", "stop('none')", *(f"await kit('{name}')" for name in LATER)]
PLANTS = [
  ("one statement that comes again and again is paid to its end", "for k in range(1, 5))", "for k in range(2, 5))"),
  ("a write gives back what its program spelled", "(new in spelled or new in seen)", "new in seen"),
  ("a write gives back what an earlier program spelled", " or len(new) > 80 and new in before", ""),
  ("a write hides a short line since an earlier program held it", "len(new) > 80 and new in before", "new in before"),
  ("a write shows one change again and again", "(new in spelled or new in seen)", "new in spelled"),
  ("a short change is told by its number", "len(new.strip()) > 8 and", "new and"),
  ("an output that nobody printed is told to nobody", 'not getattr(one, "told", 1): to_inbox(', "0: to_inbox("),
  ("an output that a show told is told again", 'not getattr(one, "told", 1): to_inbox(', "1: to_inbox("),
  ("one that is opened again takes itself for a copy", "if was == name:", "if False:"),
  ("a write forgets what changed since", "ours + theirs, key", "ours, key"),
  ("a write goes over a line that both changed", "    if not known or meet: raise", "    if not known: raise"),
  ("lines that touch are two places", "any(i <= o[1] and o[0] <= j for o", "any(i < o[1] and o[0] < j for o"),
  ("a write is put onto the file once alone", "a.made, a.show = _held(path, at, text), _changes(old)", "a.made = _held(path, at, text)"),
  ("ok=None takes no code", "if ok is not None and out.code", "if out.code"),
  ("a list of files that were shown prints each of them whole", "  if type(v) in (list, tuple) and any(isinstance(x, Text) for x in v): return", "  if False: return"),
  ("a folder that is not there takes the agent", "  if code: raise Refused(f\"{folder or", "  if False: raise Refused(f\"{folder or"),
  ("a text asks for the room before its agent is born", 'if not (p := asks.get("room")): return None', 'if not (p := asks["room"]): return None'),
  ("a field of an older text takes another form", "(*p.words, text) if", "(*getattr(p, 'owed', p.words), text) if"),
  ("a kit of before says nothing of its commands", 'getattr(kit, "COMMANDS", {}).items()', "kit.COMMANDS.items()"),
  ("a kit of before does not say what its words name", 'getattr(kits[kit], "WORDS", {}) if', "kits[kit].WORDS if"),
  ("an agent keeps its old name", "  was, me.name = me.name, new\n", "  was = me.name\n"),
  ("what a kit keeps for an agent is of nobody after a new name", 'one.get("of") == was: one["of"] = new', 'one.get("of") == was: pass'),
  ("a path that is not there says nothing of where it was sought", '"no file stands there" in str(error) else error)', 'False else error)'),
  ("a value that is there cannot be awaited", "got = await _ready(x)", "got = await x"),
  ("a value that is there cannot be awaited inside of a statement", "    if isinstance(one, ast.Await): one.value", "    if one is whole: one.value"),
  ("a reply that finds no end is paid to its end", "  if idle >= 20 or any(", "  if False and any("),
  ("two statements that take turns without end are paid to their end", "for k in range(1, 5))", "for k in range(1, 2))"),
  ("statements that do nothing in turns are paid to their end", "  if idle >= 20 or any(", "  if any("),
  ("a text with a fault is repaired by nobody", "_own.get(kind, []) + hooks[kind]", "hooks[kind]"),
  ("a person reads nothing of a text with a fault", '  send("say", "@people", "", f"The last change', '  str(f"The last change'),
  ("a call is printed as an address", "Call.__repr__ = Ask.__repr__ = _named", "Call.__repr__ = _named"),
  ("a hook gets words that it does not take", "got = f(*x[:None if rest in takes else sum(k < rest for k in takes)])", "got = f(*x)"),
  ("a failed command tells twice what its show told", "if out and getattr(out, \"told\", 0)", "if False"),
  ("a kit that comes first holds a person", '_opens() or not p.called and _begins()', '_opens() or _begins()'),
  ("what comes first waits for what it asks itself", 'calls[id].ask and calls[id].ask.first)', 'False)'),
  ("a look that keeps a past runs what comes", "if id in calls and calls[id].by: _write", "if id in calls: _write"),
  ("a copy trusts what it never read", '    if id(one.before) in whole: ', '    if True: '),
  ("a text that stands is told again", "  if text != old:\n", "  if True:\n"),
  ("a compaction takes what stays", '"@" or _stays(t)', '"@"'),
  ("a text that changed is paid anew after a compaction", 'def _stays(t): return t[0] in stays and bool(_gives(t).get(t[0]))', 'def _stays(t): return t[0] in stays and t[0] in _gives(t) and t.gives[t[0]] is _knows().get(t[0])'),
  ("a text that changed is gone after a compaction", "  for name in [name for name in stays if name in knows]: stand(name, knows[name].text)\n", ""),
  ("a change of a text that is gone waits to be read", '  inbox[:] = [t for t in inbox if t[0] != f"from {name}" or not (it := _gives(t).get(name)) or one and it.n <= one.n]', '  pass'),
  ("a text that is nearly all new is told as a change", "0 < len(new) < len(text) + 300", "0 < len(new)"),
  ("a kit changes what its verbs take and nobody hears", ' and f"kit {name}" not in stays', ""),
  ("a command says in Python which word lacks", "  if lacks: raise", "  if False: raise"),
  ("what came of a failure is bound to nothing", "if not binds or (got := _came(x)) is None: raise", "raise"),
  ("a program goes on past what failed", "    if late: raise late[0]", "    pass"),
  ("what a gather still waited for never comes", "    if not c.done(): c.add_done_callback(", "    if False: c.add_done_callback("),
  ("a function that raised gives what it never returned", "  if isinstance(x, Call): return getattr(x.exception(), \"out\", None)", "  return Text('', 'none')"),
  ("the type of an ask is sent as Python prints it", "typed(answer_type), message", "repr(answer_type), message"),
  ("a file that nobody awaits is told whole", "is done\" if type(got) is Text else", "is done\" if False else"),
  ("a call of a statement that raised runs all the same", "for a in began: a.cancel()", "for a in began: pass"),
  ("a call that began already is taken back", "if single and loop().row == row and (began", "if single and (began"),
  ("a call of a statement before it on the line is taken back", "if single and loop().row == row", "if loop().row == row"),
  ("a call of an earlier statement is taken back", "if a.id not in before and a.program == name", "if a.program == name"),
  ("a verb whose name was taken is told to nobody", "if (back := _verb_of(one)) and", "if (back := _verb_of(one)) and 0 and"),
  ("a def of an agent in the place of a verb is told as a loss", " and not callable(names.get(one)): to_inbox", ": to_inbox"),
  ("a failing command counts as progress each time", '"failed" if a.exception() else value)', 'loop().row)'),
  ("what is printed again counts as progress", '  _new(p, re.sub(r"\\d+", "", text))\n', "  if p: p.idle = 0\n"),
  ("a person is asked what now and reads no cause", "{p.why.strip() or ('two replies did nothing' if nothing > 1 else 'six replies brought nothing new')}", "it is stuck"),
  ("replies that do nothing are paid six times", "nothing > 1 or idle > 6", "idle > 6"),
  ("a reply that did nothing is not told so", "  if nothing == 1: to_inbox(", "  if False: to_inbox("),
  ("what is missing outside is a question to a person", """[{"state": "stuck", "why": why, "does": "try again", "wake": f"/model {me.model}"}]""", "[]"),
  ("each ask of a stuck agent meets the same cause", """f"/model {me.model}"}], before_reply=True)""", """f"/model {me.model}"}])"""),
  ("words of a person to a stuck agent wait for good", "          _again(True)\n          _goes_on()\n", "          _again(True)\n"),
  ("what is stuck cannot be tried again", "  _goes_on()\n  if new: _again()", "  if new: _goes_on(); _again()"),
  ("a question stands when the kit that it waited for is there", '_goes_on("no kit ")', "pass"),
  ("what is stuck stands when another model answers", "  _goes_on()\n  if new: _again()", "  if new: _again()"),
  ("a cause that is over is asked later", "    if p.why.startswith(\"needs a person\") and words in p.why: p.why, p.unread", "    if False: p.why, p.unread"),
  ("each setting takes a question away", "a.needs and words in a.needs", "a.needs"),
  ("a question goes away and nobody goes on", "    if a.by: hearer(a.by).unread = True\n    a.cancel()", "    a.cancel()"),
  ("a question goes back to who cannot answer it", "is not p), None)", "is not p), p)"),
  ("an agent that is stuck is not told", "  if idle == 4: to_inbox(", "  if False: to_inbox("),
  ("the count of idle replies never falls", '  p.unread, p.now, p.idle, p.why = True, True, 0, ""', '  p.unread, p.now, p.why = True, True, ""'),
  ("an ask with no call rests", 'return "asks" if len(asks) > 1 else "rests"', 'return "rests"'),
  ("two replies at once", ' and len(on) <= bool(p.called and p.now and on[:1] and on[0] in _older) else None', ' else None'),
  ("a close ends what was left to run", '  del asks[p.id]\n', '  del asks[p.id]\n  for a in [a for a in calls.values() if a.ask is p]: a.cancel()\n'),
  ("a kit takes a module of the agent along", " and not isinstance(v, types.ModuleType)]", "]"),
  ("the code of a kit is read as it was before its change", "  _swap(name, new)\n  _source(name, code)\n", "  _swap(name, new)\n"),
  ("a fault in a library hides the line that called it", " if f.filename in _yours]\n", "]\n"),
  ("a print before an answer asks for another reply", '    p.loud.discard(program.get())', '    pass'),
  ("an answer hides what another program printed", '    p.loud.discard(program.get())', '    p.loud.clear()'),
  ("a print that was read wakes the agent again", '(early := p.now and on.id == "setup"), False, early, set()', 'p.unread, False, False, p.loud'),
  ("news is told and wakes nobody", '  p.unread, p.now, p.idle, p.why = True, True, 0, ""', '  p.idle, p.why = 0, ""'),
  ("an awaited result is told again", "a.heard or bool(a._callbacks), loop()", "a.heard, loop()"),
  ("a result that nobody awaited is lost", '    if a.heard: continue\n', '    continue\n'),
  ("what a person said is forgotten", ' or t[0][0] == "@" or', " or"),
  ("an open ask is forgotten", "return t[0] in asks or ", "return "),
  ("the past of a model changes", '    if on.first_programs and', "    if len(history) > 4: history[1] = ['user', 'other']\n    if on.first_programs and"),
  ("a person waits behind the work", 'self.unread and (self.now or self.last not in running)', 'self.unread and self.last not in running'),
  ("a verb that a program loads is no command yet", "  if me.name: _shared()\n  _offer()\n", "  if me.name: _shared()\n"),
  ("an older name leads nowhere", "    space.update({k: space[now] for k, now in _aliases(new).items()})\n", ""),
  ("an agent is taught an older name", " and k not in _aliases(kit)}", "}"),
  ("the verb that another kit hides cannot be called", "f = _actions(of).get(own)", "f = _actions().get(own)"),
  ("a stop by name ends nothing", " if id in asks else _force(id, *who)", " if id in asks else None"),
  ("what a show picks is told to nobody", "    try: seen.told = a.space.run(seen.show, a.show) is None", "    try: pass"),
  ("a read that is shown is told whole too", "if a.exception() or not a.show: to_inbox(a.id, told, 9000, a.row)", "to_inbox(a.id, str(got))"),
  ("a stop of the room takes it away", '  if p.id != "room": asks.pop(p.id, None)\n', '  asks.pop(p.id, None)\n'),
  ("a kit with nothing to teach is told as an empty turn", "if told or f\"kit {name}\" in stays: stand(f\"kit {name}\", told)", "to_inbox(f\"kit {name}\", told)"),
  ("a kit that gives no verb any more is told as if it did", "if told or f\"kit {name}\" in stays: stand", "if told: stand"),
  ("what was printed stays for ever", 'who = f"from {program.get() or me.name}"', 'who = p.id if p else me.name'),
  ("what still runs is not named", 'if x.by is p and x.id not in asks', 'if x.by is None and x.id not in asks'),
  ("a kit that comes again hears twice", "  for fs in hooks.values(): fs[:] = [f for f in fs if f.__module__ != name]\n  new = ", "  new = "),
  ("a kit that is off still hears", "  for fs in hooks.values(): fs[:] = [f for f in fs if f.__module__ != name]\n  _swap(name)\n", "  _swap(name)\n"),
  ("a kit that is off still gives its verbs", "dict.fromkeys([*getattr(old, \"__all__\", ()), *", "dict.fromkeys([*"),
  ("a kit that is off still runs", "    if name in (getattr(t, \"kit\", None)", "    if name in (None"),
  ("a kit that is off leaves its calls", "  for a in [a for a in calls.values() if a.kit == name]:\n", "  for a in []:\n"),
  ("nobody is told that a kit is off", "  to_inbox(f\"kit {name}\", f\"it was turned off", "  str(f\"it was turned off"),
  ("a kit that is off names its constants and its hooks as gone", "[*_verbs(kits[name])]", "kits[name].__all__"),
  ("a kit that is off names its hooks as gone", "types.FunctionType) and f not in hooked and k not in", "types.FunctionType) and k not in"),
  ("new settings do not reach a kit", "old.settings = settings or {}", "pass"),
  ("a person waits until the model has thought of its other work", '          _again(True)\n', ""),
  ("a copy of one that still begins lacks the rest", ", *begun.first_programs][:-1]", "][:-1]"),
  ("an agent that only prints never reads how its ask ends", "and nobody reads what you print. ", ""),
  ("the word of another agent stops a thought", '          _again(True)\n', '        _again(True)\n        if who[0] == "@":\n'),
  ("the words of a person cut what the model writes", " and not a.got if said", " if said"),
  ("a second message waits for the reply under way", "and on[0] in _older)", "and False)"),
  ("what was asked before the words of a person does not wait", "  while name in _older:", "  while False:"),
  ("what a reply says waits for the one beside it", "== len(tree.body): return", "== -1: return"),
  ("a stop comes after what it stops", "  _moved()  # these go on after", "  _moved()\n  if name in calls: await asyncio.sleep(0)  # these go on after"),
  ("what waits for the words of a person never goes on", '"""What was asked before the last words of a person is held until the reply to them begins to act, or is over."""\n', '"""Held."""\n  if _older: return\n'),
  ("the reply to new words is told to answer what one beside it answers", " if x not in _knew(p.known)", ""),
  ("what a program that waits still answers is asked for again and again", "or _left(mine) and (", "or mine.words and ("),
  ("the reply to new words takes what one beside it still answers for answered", ' + _knew(one for one in asks["room"].known if one != name)', ""),
  ("a third message is asked for as a third", "(_older and a.id not in _older and not a.got if said", "(False if said"),
  ("the past has a reply behind the words that came after its turn", "if any(t is one for one in asked)", "if False"),
  ("a turn that grew since is taken for one that the model has", "[[*t] if t[0] in calls and calls[t[0]].what[0] == \"reply\" else t for t in history]", "[*history]"),
  ("a thought that was cut hides the replies that did nothing", ' and history[n + 1][0][:5] == "reply"]\n', "]\n"),
  ("the library cannot replace in a Text", "  if own is not names and own.get(\"__name__\") not in kits: return", "  if False: return"),
  ("a program that replaces what is not there goes on", "  if own is not names and own.get(\"__name__\") not in kits: return", "  if own.get(\"__name__\") not in kits: return"),
  ("a part of a file passes for the whole", 'return f"A PART of {head}.', 'return f"{head}\\n{out}" or f"A PART of {head}.'),
  ("the head of a part names a wrong next one", "lo, hi = left[0], left[-1]", "lo, hi = left[0] + 1, left[-1]"),
  ("a file that was read in part is written over", "if not own and key in _bases and (left := _unread.get(key)):", "if False:"),
  ("what was shown since counts as never read", "_unread.get(key, set()) - here | {*left}", "_unread.get(key, set()) | {*left}"),
  ("a long command loses its end", "if ends else picked", "if False else picked"),
  ("two long outputs are cut as one", 'inbox[-1][1] += "\\n" + shorten(text)', 'inbox[-1][1] = shorten(inbox[-1][1] + "\\n" + text)'),
  ("a pattern that no file fits says nothing", "for p in paths if not kit else ():", "for p in ():"),
  ("a kit that looks for what may be there is told of it", "for p in paths if not kit else ():", "for p in paths:"),
  ("a reply waits at the limit of a model that the agent left", "  if new: _again()\n  return name", "  return name"),
  ("a reply of the model before is stopped and nobody is asked again", "a.by.unread, a.by.idle = True, max", "a.by.idle = max"),
  ("what ran while the model wrote runs again at the end", "  a.got += text\n", ""),
  ("what never ran stays in the turn of a stopped reply", "    a.said[1] = code\n", ""),
  ("a program that ends leaves its model writing", "    a.said[1] = code\n    a.cancel()\n", "    a.said[1] = code\n"),
  ("a program that is stopped ends what others await", "      if a.program is None: a.cancel()\n", "      a.cancel()\n"),
  ("a turn names no words that wait", 'answers {words}" * bool(words)', 'answers {words}" * False'),
  ("a program answers words that came after it began", ' if x in since + ', ' if x in '),
  ("a turn is silent of what runs for another ask", 'f" of {x.ask.id}" * (x.ask is not p)', '""'),
  ("a part of the past is no name to keep", "one is t or one in", "one in"),
  ("a str is written with no path", "if text is None and not isinstance(path, Text): raise", "if False: raise"),
  ("a verb that is awaited looks like any other", "'await ' * inspect.iscoroutinefunction(v)", "''"),
  ("an agent goes on after a person stopped its room", 'p.words, p.unread, p.loud = (), False, set()', 'p.loud = set()'),
  ("what a program began and awaits outlives its stop", "      if a.program is None: a.cancel()\n", ""),
  ("a gather that is stopped ends what others await", " = Call._asyncio_future_blocking = None", " = Call._other = None"),
  ("an ask that is stopped ends what a program of another awaits", " and not (x.id in calls and _foreign(x, p))]", "]"),
  ("the end of what a command left wakes the model", '(p if p.who else asks["room"])', 'asks["room"]'),
  ("the end of what a command left is told to nobody", '    if p.who: a.space.run(send, ', '    if False: a.space.run(send, '),
  ("a model is asked with the turns that it had before it forgot", "      same = _same()\n", "      same = len(asked) if asked and asked[0] is history[0] else 0\n"),
  ("a command has no answer", '  if said or "@" in who: send("say", who, own, said or "done", failed)', '  if False: send("say", who, own, said or "done", failed)'),
  ("a text that is no change of a file that went is refused for good", "at, old, None if old is text else own or None", "at, old, own or _bases.get(key)"),
  ("a draft made with + forgets what it was made from", "Text.__add__ = lambda", "_no = lambda"),
  ("a draft made by hand takes what another program just brought", "if (old is text or not own) and program.get() in running and who", "if False and who"),
  ("a file is known by its name alone", "for one in (at, path))))", "for one in (path,))))"),
  ("a file that is read by its whole path has a second name", "and top), whole)", "and False), whole)"),
  ("a stop of the room leaves the programs of what was answered", 'if _owed(x) is p and not', 'if x.ask is p and not'),
  ("a name of the agent hides a helper of furb", 'ast.Name("fails by furb", ast.Load())', 'ast.Name("_fails", ast.Load())'),
  ("the end of an ask that lacks its words breaks each step", "shorten(str(*a.what[1][2:3]), 400)", "shorten(a.what[1][2], 400)"),
  ("no kit hears what an agent says", '  for f in hooks["say"]: start(f, to, about, text)\n', ""),
  ("an empty reply leaves a person without a word", '("(" in code or not code)', '"(" in code'),
  ("a call that waits in names alone outlives a stop by its name", "a = calls.get(name) or names.get(name)", "a = calls.get(name)"),
  ("two kits hide each other in silence", "  for a, b, k in sorted(now - _both):", "  for a, b, k in ():"),
  ("two kits with one verb are told again and again", "  _both.clear(), _both.update(now)\n", ""),
  ("a kit takes a name along that another one gives", "if given := [getattr(one, k) for one in kits.values() if k in one.__all__]:", "if given := new and [getattr(new, k)]:"),
  ("a kit takes a name that its agent bound", "    if k in names and names[k] is not globals()", "    if False and names[k] is not globals()"),
  ("one new word tells its paragraph twice", "  if same.ratio() < .5: return", "  return"),
  ("a paragraph written anew is told word by word", "  if same.ratio() < .5: return", ""),
  ("a text that was written and is changed once more is older than the file", "if getattr(own, \"path\", None) == path and own.at == at: own.base", "if False: own.base"),
  ("a text that was shown is printed whole again", " if getattr(v, \"told\", 0) and len(v) > 1000 else", " if False else"),
  ("a search that finds nothing is a fault", " and not (out.code == 1 and _unfound(command, out))", ""),
  ("a word of a search anywhere in a command forgives it", "return any(re.match(", 'return bool(re.search(r"\\b(grep|rg|diff|cmp|test -\\w)\\b", command)) or any(re.match('),
  ("a step that failed before a search is taken for nothing found", "for run in runs for i, c in enumerate(run))", "for run in runs[-1:] for i, c in enumerate(run))"),
  ("a search that got no file found nothing", "finds if out and not i else", ""),
  ("a script that ends at its first fault ends at its search", 'if "||" in step or', "if False and"),
  ("a line that is put into a file of Windows ends otherwise", "    return Text(self.path, _ended(self, \"\\n\".join([*rows, \"\"])), self)", "    return Text(self.path, \"\\n\".join([*rows, \"\"]), self)"),
  ("a file of Windows holds no text of two lines", 'if "\\r" not in old: old, new', "if False: old, new"),
  ("a file with both line ends is changed as a whole", '0 < old.count("\\n") == old.count("\\r\\n")', '"\\r\\n" in old'),
  ("each print is a part of its own", "if inbox and inbox[-1][0] == who and", "if False and"),
  ("a fault in a long line costs a row of marks", "[_brief(f) for f in own]", "own"),
  ("the date stands in what agents that begin alike read", "if p.first_programs or now", "if now"),
  ("the date is told once and never again", " < 1800 and getattr(", " < 1e12 and getattr("),
  ("the date goes with a compaction", " == me.model and any(t[0] == \"turn\" and \" UTC\" in t[1] for t in history)", " == me.model"),
  ("another model that took over is not told", ' and getattr(me, "clocked", "") == me.model', ""),
  ("a reply is asked before the end of the program before it", " and (self.now or self.last not in running)", ""),
  ("a message waits for the end of a program", " and (self.now or self.last not in running)", " and self.last not in running"),
  ("what a program prints waits for each one before it", 'self.unread and (self.now or self.last not in running)', 'self.unread and (self.now or not self.live(running))'),
  ("a command wakes the model", "  to_inbox(name, f\"{who} gave {line}\")\n", "  to_inbox(name, f\"{who} gave {line}\")\n  asks[\"room\"].unread = True\n"),
  ("a show that fails takes the result along", 'except Exception as why: a.space.run(print, f"{a.id} ran', 'except ZeroDivisionError as why: a.space.run(print, f"{a.id} ran'),
  ("a command that failed shows nothing of what was picked", '    seen = getattr(why, "out", None)\n', '    seen = None\n'),
  ("a pattern is refused after the command ran", '  find = re.compile(pattern).search\n', '  find = lambda row: re.search(pattern, row)\n'),
  ("half a character stops an agent for ever", 'else text).encode(errors="replace").decode()', 'else text)'),
  ("a person who spoke is left with no answer", ' or _left(mine) and ("(" in code or not code) and not mine.live(calls)', ''),
  ("a program that catches its stop runs for ever", "    if t.cancelling() and t is not", "    if False and t is not"),
  ("a name that a program binds breaks each command", "await __import__('sys').modules['furb']._called", "await furb._called"),
]

EXTRA = "def extra(n=1):\n  'Do more.'\n  return n\n\n@on('tick')\ndef _hear(*_): pass"

KERNEL_PLANTS = [
  ("what exec() makes has no source", 'exec=with_source)', 'exec=exec)'),
  ("a task in the background ends in silence", "  while raised() or furb", "  while furb"),
  ("a call with a word that is misspelled before it becomes a comment", " and not misspelled(row)", ""),
  ("a task that cannot be done has to look done", "return isinstance(v, furb.Refused) or shaped(v, s)", "return shaped(v, s)"),
  ("the reason of a refusal is no reason", "*words[:-1], None, str(words[-1]) or \"it gave no reason\"", "*words[:-1], str(words[-1])"),
  ("a clause that comes later is a fault", "(?!(else|elif|except|finally)\\b)", ""),
  ("a body ends with the piece that brought it", '{"body", "cases"} & {*tree[-1]._fields}', "False"),
  ("a fault of form lets the model write on", "and broken(rest)", "and False"),
  ("the collector runs in the middle of a step", "  gc.disable()  # it runs", "  # it runs"),
  ("a program waits for itself", "if not self.ready and not untied(): return", "if not self.ready: return"),
  ("nobody reads why a step was undone", '    furb.to_inbox("furb", text)\n', ""),
  ("what failed while a program waits is read once that ends", 'furb.asks["room"].now = True', 'True'),
  ("a program is undone and its agent stands still", "p.unread = p.now = True  # another", "pass  # another"),
  ("what is let go takes its results along", "        for f, _ in [*(a._callbacks or ())]: a.remove_done_callback(f)\n", "        pass\n"),
  ("the code of furb is read as it was before its change", '  furb.source = code\n  source("furb", code)\n', "  furb.source = code\n"),
  ("another kernel loses what runs", '"program", "loop", "lost"', '"program", "lost"'),
  ("a set of calls has another order in another memory", '  asyncio.tasks._GatheringFuture.__hash__ = furb.Call.__hash__ = turn\n  names.update({m.__name__: m for m in LIBRARY})', '  names.update({m.__name__: m for m in LIBRARY})'),
  ("a set of tasks has another order in another memory", "class Task(asyncio.Task): __hash__ = turn", "class Task(asyncio.Task): pass"),
  ("a set of an older text loses what it holds", "    if isinstance(one, asyncio.Future): one.turn = hash(one)", "    pass"),
  ("a call that nobody awaits is silent", "  warnings.showwarning = warned\n", "  warnings.showwarning = lambda *a, **k: None\n"),
  ("a loop of short sleeps goes on for ever", 'if getattr(h, "deep", 0) > 30: self.spins(h)', "if False: self.spins(h)"),
  ("each sleep counts as a short one", "self.deep + 1 if when - self.now < 0.05 else 0", "self.deep + 1"),
  ("what came between is no news to a loop", '  if event[0] != "tick":  # something can have changed', "  if False:"),
  ("what a program did between is no news to its loop", "lines.append(line()); loop.deep = 0", "lines.append(line())"),
  ("a loop that catches its stop goes on", "    elif t in self.spun: leave(", "    elif False: leave("),
  ("a copy lets the collector run the cleanup of its source", "  lost.append((tasks, ", "  lost.append((set(), "),
  ("what wakes in a copy goes on in it", "is t] if on is not None else ()", "is t] if False else ()"),
  ("the programs of a moment go on in an agent that came back to it", "x.id in over)]\n  detach(lambda context: context.get(program, \"\"))\n", "x.id in over)]\n"),
  ("a model writes on for a program that is let go in a going back", "    if x.id in furb.calls and x.id not in over: x.cancel()", "    pass"),
  ("what a kit was at is lost in a going back", "x.id in over)]\n  detach(lambda context: context.get(program, \"\"))\n", "x.id in over)]\n  detach()\n"),
  ("a call that ended since still stands after a going back", "a = furb.calls.pop(id, None)", "a = furb.calls.get(id)"),
  ("a question that has its answer opens again in a going back", ' | {id for id, p in furb.asks.items() if p.asker[:1] not in "@" and p.asker != furb.me.name and id not in stands}', ""),
  ("what a person asked is over after a going back", 'if p.asker[:1] not in "@" and p.asker', "if p.asker"),
  ("what was let go in a going back is nobody's", "furb.hearer(x.by).unread = True  # nobody", "pass  # nobody"),
  ("an agent is not told that it went back", 'furb.to_inbox("back", f"You are', 'str(f"You are'),
  ("an answer does not say who gave it", "    if a := furb.calls.get(id): furb.to_inbox(", "    if a := None: furb.to_inbox("),
  ("a type that JSON lacks is sent", '  raise furb.Refused(f"no answer can be', '  return repr(s)  # (f"no answer can be'),
  ("a whole number is no float", "float: (float, int), ", ""), ("a dict of numbers comes back as one of texts", "a[:1] in ((), (str,)) or", "True or"),
  ("a person answers with a value of another type", "    if not fits(value, eval(answer_type", "    if False and not fits(value, eval(answer_type"),
]

class Broken(Exception): pass

def labels(history):
  """Turns as they compare over sandboxes, since Python counts its tasks over all those of this process."""
  return [re.sub(r"Task-\d+", "Task", f"{[*t]}") for t in history]

sha = lambda text: hashlib.sha256(text.encode()).hexdigest()

class Walk:
  """One sandbox with a World made of plain values. rows counts the log, so each call takes the name that the log would give."""
  def __init__(self, texts, kits, sweep=False, keeps=False, starts=""):
    self.starts, self.sweep, self.kits, self.known = starts, sweep, {n: [n, texts[n], GIVEN.get(n, {})] for n in kits}, {n: CHECKS[n] for n in kits if n in CHECKS}
    self.on, self.asks, self.loose = {*kits}, {}, set()
    self.programs = PROGRAMS + [p for c in self.known.values() for p in getattr(c, "PROGRAMS", [])]
    self.engines = texts["engine"], texts["engine"].replace("Your turn{", "Your turn now{").replace("def say(", "def newer(): return 1\n\ndef say(")
    self.source, self.first = texts.get("kernel", KERNEL), [*self.kits.values()]
    self.sandbox()
    self.rows, self.replies, self.rule, self.now, self.clock = 0, 0, 0, 0.0, None
    self.keeps, self.deep, self.events, self.marks = keeps, 0, [], []
    self.twin = None
    self.said, self.read, self.told, self.ever, self.past, self.late, self.began, self.disk, self.saw, self.basis, self.grew = [], [], [], [], [], [], {}, {}, {}, {}, set()
    self.owed, self.got, self.looks = Counter(), Counter(), Counter()
    self.clear(); self.step("created", starts or "agent1", "script", {}, AT)

  def sandbox(self):
    """A fresh sandbox on the texts with which this one began."""
    self.kernel = types.ModuleType("kernel"); self.kernel.__dict__["compile"] = compiled
    exec(compiled(self.source, "kernel", "exec"), self.kernel.__dict__)
    self.kernel.begin(self.engines[0], self.first, {"__name__": "words"})
    self.furb = self.kernel.furb
    if not self.starts: getattr(self.furb, "_START", [])[:] = []  # starts names an agent that begins by the programs of each real one

  def clear(self): self.refused = []; self.open, self.answer_types, self.ran, self.passed, self.owned, self.given, self.fresh, self.called, self.wrote = {}, {}, {}, {}, {}, set(), set(), set(), {}

  @property
  def checks(self): return [c for n, c in self.known.items() if n in self.on]

  def law(self, holds, name, *seen):
    if not holds: raise Broken(f"{name}: {' '.join(map(str, seen))[:600]}")

  def ask(self, name):
    """Let the check of each kit speak at one of its moments: asked, laws or finish."""
    for c in self.checks:
      if found := getattr(c, name, None): found(self)

  def shares(self, event):
    """The call that several programs await, with those that must still await it after this event."""
    furb, one, awaits = self.furb, self.kernel.names.get("common"), self.kernel.names.get("awaits", {})
    if event[0] not in ("stop", "tick") or not one or one.done() or event[1:2] == (one.id,): return
    left = [n for n, timed in awaits.items() if n in furb.running and not (timed if event[0] == "tick" else event[1] in (n, furb.running[n].ask.id))]
    return left and (one, left)

  def step(self, *event):
    if event[0] == "ask" and len(event) == 5: event = *event, "@ada"  # who asked, when no other is named
    if event[0] == "kit" and event[3:] and event[3]:  # a scene names the settings that it means, and the others are those of kit.toml
      for key, value in GIVEN.get(event[1], {}).items(): event[3].setdefault(key, value)
    self.deep += 1
    self.play(*event)
    self.deep -= 1
    if self.keeps and not self.deep: self.marks.append((len(self.events), self.state()))

  def state(self):
    """What this walk knows now, as a copy."""
    deep = lambda v: {k: deep(x) for k, x in v.items()} if type(v) is dict else [*v] if type(v) is list else tuple(map(deep, v)) if type(v) is tuple else v.copy() if isinstance(v, (set, Counter)) else v
    return {k: deep(v) for k, v in self.__dict__.items() if k not in ("kernel", "furb", "events", "marks", "rows", "rows_of", "now", "told", "replies", "deep", "keeps", "known", "programs", "engines", "source", "first", "sweep", "rule")}

  def back(self, rnd):
    """The agent goes back to before an event of its past. What it began since is stopped, and what still stands outside goes on."""
    at, state = rnd.choice(self.marks[:-1])
    _, row, _ = json.loads(self.events[at])
    stands, model, self.events, self.marks = {*self.open}, self.furb.me.model, self.events[:at], [m for m in self.marks if m[0] < at]
    self.sandbox()
    sys.modules["kernel"] = self.kernel
    for data in self.events: self.kernel.step(data)
    self.__dict__.update(state)
    self.law(labels(self.furb.history[:len(self.read)]) == labels(self.read), "back", "the sandbox of that moment has other history")
    self.read = [[*t] for t in self.furb.history[:len(self.read)]]
    for name in [name for name in self.open if name not in stands]: del self.open[name]; self.answer_types.pop(name, None) and self.move(name)
    self.ran.clear(); self.loose |= {*self.open}
    self.asks = {name: one for name, one in self.asks.items() if one[1]}
    self.step("back", row, model, sorted(stands), None)
    self.law(any(f"before row {row} " in t[1] for t in self.furb.history + self.furb.inbox), "back", "the agent reads nothing of it")

  def play(self, *event):
    model = self.furb.me.model
    furb, hears, was = self.furb, sum(map(len, self.furb.hooks.values())), event[0] == "kit" and event[1] in self.furb.kits
    self.rows += 1; self.told.append(event); Walk.last = event
    if self.sweep: gc.collect()
    shares, runs = self.shares(event), len(furb.running)
    data = json.dumps([self.now, self.rows, event])
    got = json.loads(self.kernel.step(data))
    if self.keeps: self.events.append(data)
    self.clock, ends = got["clock"], []
    self.law(not (bad := next((t for t in furb.inbox if t[1].startswith("Traceback") and "planted" not in t[1] and not re.search(r"(?m)^(furb\.)?(Refused|json\.\S+)", t[1]) and t[0] in {f.__name__ for those in furb.hooks.values() for f in those}), None)), "hook", bad, "fails at", event[0])  # a stand-in of a command gives words where a kit reads JSON
    if shares: self.law(shares[0].id in furb.calls and all(n in furb.running for n in shares[1]), "shared", event, "ends", shares[0].id, "or one of", shares[1])
    if event[0] == "undone": self.law(any(event[1] in t[1] for t in furb.history + furb.inbox), "undone", "the agent reads nothing of it")  # at once: what ends below can forget it
    if event[0] == "ask": self.answer_types[event[1]] = event[2]
    if event[0] == "message" and event[1][:1] == "@" and event[2][:1] != "@": self.called.add("room")
    if event[0] == "created": self.marks = []  # an agent has no moment before its creation
    if event[0] == "created" and "setup" in furb.asks: self.answer_types["setup"] = "None"
    self.twin = next((words[1]["begin"]["given"] for kind, _, *words in got["calls"] if kind == "talk" and words[1].get("begin", {}).get("source") == furb.me.name), None)  # a copy is taken at the end of the step that asks for it
    if event[0] == "stop":
      self.law(event[1] not in furb.running, "stop", event[1], "still runs")
      if self.answer_types.pop(event[1], None): self.move(event[1])
    if event[0] == "furb" and not event[1].startswith(RENEW): self.law(furb.source == event[1], "furb", "the old text stays")
    if event[0] == "kit" and event[2] is None: self.gone(event[1])
    if event[0] == "kit" and event[2] and was: self.law(furb.kits[event[1]].settings == event[3], "kit", event[1], "has other settings"); self.law(sum(map(len, furb.hooks.values())) == hears, "kit", event[1], "hears", hears, "events, then", sum(map(len, furb.hooks.values())))
    for kind, by, *words in got["calls"]:
      self.rows += 1; name = f"{kind}{self.rows}"
      if kind == "bash" and words[0].startswith("held"): self.law(words[0] == f"held {furb.me.name}", "copy", "a program of the source goes on in its copy with", words[0])
      match kind:
        case "say" if by in self.asks and words[:2] == ["@ada", by]:
          line, answers = self.asks[by]
          if (late := re.match(r"([a-z]+\d+): ", words[2])) and self.began.get(late[1]) == by: self.late.append(late[1]); continue
          answers.append(words[2]); self.law(COMMANDS.get(line) in (None, words[2], words[2].partition(": ")[0]) or "there is none" in words[2] or "it failed" in words[2] or "it was stopped" in words[2] or words[2].endswith("was let go"), "command", line, "is answered by", words[2])
        case "say" | "forget" | "bound": pass
        case "commands": self.can, self.labels = [one["name"] for one in words[0]], {one["name"]: one.get("label") for one in words[0]}
        case "stop":
          self.law(self.open.get(words[0], ("", ""))[1] is None or (event[0] in ("stop", "kit") or model != furb.me.model or not words[0].startswith("reply") or event[0] == "wrote" or event[0] == "command" and event[2].startswith(("/unsay", "/unqueue")) or words[0] in self.wrote if event[0] != "message" else event[1][0] == "@" and not self.wrote.get(words[0], ["", 0])[1]), "answered", words[0], "was asked and is stopped by", event)
          self.law(event[0] == "stop" or self.open.get(words[0], ("", "", []))[2][:1] != ["left"], "left", words[0], "was left to run and is stopped by", event)
          self.open.pop(words[0], None)
          if words[0] in self.answer_types: ends.append(["stop", words[0]])
        case "answer":
          self.law(words[0] in self.answer_types, "one answer", words[0]); self.refused += words[2:]; del self.answer_types[words[0]]; self.move(words[0])
          if words[0] in self.open: ends.append(["done", *words, *[None] * (3 - len(words))])
        case _:
          self.open[name] = kind, by, words; self.began[name] = by
          if kind == "write": self.basis[name] = words[3] or self.saw.get(words[0])  # the host takes at the call what this agent has seen last
          if kind == "bash" and words[0] == "late": self.owned[name] = by
          if kind == "reply": self.past[words[1]:] = words[2]; self.law(by is None or labels(self.past) == labels(furb.history), "asked", name, "is asked with", [t[0] for t in self.past], "and the agent has", [t[0] for t in furb.history], "which part at", next((n for n, (a, b) in enumerate(zip(self.past, furb.history)) if [*a] != [*b]), "the end"))
          if kind in ("reply", "first_programs") and by is not None:  # a kit can ask beside its agent
            self.law("setup" not in self.answer_types or by == "setup" or by in self.called or by == "room" and furb.asks["room"].words, "setup", by, "is answered before the setup of the agent has ended")
            self.law(not self.called or by in self.called or by == "setup" and self.starts, "first", by, "is asked before", self.called)
            called = by in self.called; self.called.discard(by)
            new = furb.history[max((n for n, one in enumerate(furb.history[:-1]) if one[0] == "turn"), default=-1) + 1:]
            self.law(called or any(one[0][:1] == "@" for one in new) or event[0] == "command" and event[2][:6] == "/unsay" or not any(one[0] in ("reply", "first_programs") for n, one in self.open.items() if n != name and one[1]), "one", name, "is asked beside another one, with no new words of a person")
            self.replies += kind == "reply"; self.fresh.discard(by)
            if kind == "reply":
              told = re.findall(r"(\w+)(?: of \w+)? \(\d+ s\)", furb.history[-1][1]); live = [*{x.id: x for x in [*furb.running.values(), *furb.calls.values()] if x.by is furb.asks["room"] and x.id not in {name, *furb.asks, *furb._older}}]
              self.law(told == live, "runs", "the turn of", by, "names", told, "and there run", live)
          elif kind == "ask" and "cannot go on" in str(words[2:3]): self.law(by not in self.fresh, "fresh", by, "asks what now with a message unread"); self.called.discard(by)  # it waits for the person now
    if event[0] == "done" and self.owned.pop(event[1], None): self.law(runs - len(furb.running) or not any(kind == "reply" for kind, *_ in got["calls"]), "owner", event[1], "wakes the model")  # a program that waits for nothing any more can end with it
    if event[0] == "command": self.law(not any(kind == "reply" for kind, *_ in got["calls"]) or event[2].startswith(("/stop", "/answer", "/resu", "/step", "/unsay", "/away", *(line for c in self.checks for line in getattr(c, "WAKES", ())))), "command", event[2], "wakes the model")
    if any(kind == "reply" for kind, *_ in got["calls"]): self.ask("asked")
    self.holds(got); self.ask("laws")
    for e in ends: self.done(e)

  def holds(self, got):
    furb = self.furb; asks = [p.id for p in [furb.asks.get("room")] if p and p.state == "asks"]
    self.law({*got["waits"]} - {"room"} == set(self.answer_types), "waits", "the open asks are", [*self.answer_types], "and it names", got["waits"])
    for id, names in got["waits"].items():
      alive = [n for n in names if n in self.open or n[:5] == "clock" and self.clock is not None]
      self.law(names and alive == names and id not in names, "waits", id, "names", names, "and open is", [*self.open])
    self.law(not self.kernel.untied(), "ring", "programs wait for each other", [*furb.running])
    noise = [t for t in furb.history + furb.inbox if t[0] == "furb" and "no step" not in t[1] and "woke itself 30 times" not in t[1]]; self.law(not noise, "noise", noise)
    self.law(set(furb.calls) == set(self.open), "calls", [*furb.calls], "against", [*self.open])
    runs = [n for n, (kind, *_) in self.open.items() if kind in ("reply", "first_programs")]
    self.law(len(runs) < 3, "one", runs)
    for n in runs: self.law(self.open[n][0] != "reply" or self.open[n][2][0] == furb.me.model or n in self.wrote, "model", n, "is asked of", self.open[n][2][:1], "and the agent has", furb.me.model)
    self.law(not asks or any(a.before_reply for a in furb.calls.values()) or self.starts and furb._opens(), "due", asks)
    past = [t for t in furb.history if t[0] not in self.grew]  # a reply that was open then stands at its turn, before what came since
    grown = past[:len(self.read)] == self.read
    self.law(grown or any(kind == "forget" for kind, *_ in got["calls"]) or self.told[-1][0] == "command" and self.told[-1][2][:6] == "/unsay", "grow", "turn", next((i for i, (x, y) in enumerate(zip(past, self.read)) if x != y), len(self.read)))
    new = past[len(self.read):] + [t for t in furb.history if t[0] in self.grew and t[0] not in furb.calls] if grown else [t for t in furb.history if t not in self.read]
    new = [t for t in new if t[0] != "past"]  # it says again in short what was told
    self.ever += [t[0] for t in new if t[0].startswith("bash")]
    self.got += Counter(text for _, said in new for text in {*OWED.values()} if text in said)
    self.looks["told"] += sum(said.count("shown, ") for _, said in new)
    self.law(not any(("quiet text" in said or said.strip() == "shown text") and name not in self.loose for name, said in new), "shown", "a read is told whole")
    if any(kind == "forget" and words[1] == [] for kind, *words in got["calls"]):
      left = [t for t in self.read if (t[0].startswith("from ") or t[1].strip() == "seen") and any(t is u or t == u for u in furb.history)]; self.law(not left, "free", "after forget there stands", left)
    self.read = [[*t] for t in furb.history if t[0] not in furb.calls or t[0][:5] != "reply"]  # while a model writes, its turn grows, or shrinks to what ran
    self.grew = {name for name in furb.calls if name[:5] == "reply"}
    knows = furb._knows() if hasattr(furb, "_knows") else {}  # an engine from before has none
    for name in furb.stays.keys() & knows.keys():
      one = knows[name]
      while one.before: one = one.before
      self.law(any(furb._plain(one.text).rstrip("\n") in t[1] for t in furb.history + furb.inbox), "holds", name, "counts as read, and stands nowhere")
    for id in self.answer_types: self.law(any(t[0] == id and (id == "setup" or "asks: answer with" in t[1]) for t in furb.history + furb.inbox), "kept", id, "is open and its text is gone")

  def gone(self, name):
    furb = self.furb
    self.law(name not in furb.kits and not any(f.__module__ == name for fs in furb.hooks.values() for f in fs), "gone", name, "still hears")
    left = [k for k, v in self.kernel.names.items() if isinstance(v, (type, types.FunctionType)) and v.__module__ == name]; self.law(not left, "gone", name, "still gives", left)
    left = [a.id for a in furb.calls.values() if a.kit == name]; self.law(not left, "gone", name, "still runs", left)
    left = [t for t in asyncio.all_tasks(self.kernel.loop) if getattr(t, "kit", "") == name and not t.cancelling()]; self.law(not left, "gone", name, "still has the programs", left)
    told = [t[1] for t in furb.history + furb.inbox if t[0] == f"kit {name}" and "turned off" in t[1]]; self.law(told, "gone", name, "goes and nobody is told")
    verbs = [d.name for d in ast.parse(self.kits[name][1]).body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) and d.name[0] != "_" and not any(ast.unparse(by).startswith("on(") for by in d.decorator_list)]
    verbs = [k for k in verbs if not any(k in one.__all__ for one in furb.kits.values())]  # another kit may give it too
    self.law({*told[-1].rpartition("these are gone: ")[2].split(", ")} == {*(verbs or ["its hooks"])}, "gone", name, "has the verbs", verbs, "and the turn says", told[-1])

  def turned(self, name):
    """A person turns a kit off, or on again, or changes its text or its settings."""
    how = self.rows % 3
    if name not in self.on: self.on.add(name)
    elif how == 0: self.on.remove(name); return self.step("kit", name, None)
    elif how == 1: self.kits[name] = [name, self.kits[name][1] + "\n# newer", self.kits[name][2]]
    else: self.kits[name] = [name, self.kits[name][1], {**GIVEN.get(name, {}), "n": self.rows}]
    self.step("kit", *self.kits[name])

  def takes(self, call, name):
    """An agent asks for a kit: it comes as an event, and then the call ends."""
    code = {**{n: TEXTS[n] for n in LATER}, "extra": EXTRA}.get(name)
    if not code: return self.give(call, None, "there is none")
    self.step("kit", name, code, GIVEN.get(name, {})); self.give(call, True)

  def done(self, event):
    if event[0] == "done" and self.open.pop(event[1], None) is None: return
    self.step(*event)

  def answer(self, name, answer_type, value):
    """A person answers. A value of another type raises before anything changed, so the log holds it as cut and the question stays."""
    event = "answered", "@ada", name, value, answer_type
    if self.kernel.fits(value, eval(answer_type)):
      self.open.pop(name); self.step(*event)
      return self.law(any(t[0].startswith(f"@ada about {name}: ") and t[1] == str(value) for t in self.furb.history + self.furb.inbox), "author", "nothing says that @ada answered", name)
    self.rows += 1
    try: self.kernel.step(json.dumps([self.now, self.rows, event]))
    except self.furb.Refused: return
    self.law(False, "answer_type", value, "answers", answer_type)

  def put(self, path, text, cwd, base):
    """Write a file of furb itself, as the host does: only over the text that it was made from, or that this agent has seen last. Any other write changes nothing here."""
    if ".furb/" in path or path.startswith("$FURB_HOME/"):
      if path in self.disk and sha(self.disk[path]) != base: return f"{path} holds another text"
      self.disk[path] = text
    self.saw[path] = sha(text)

  def does(self, f, *words):
    """What a function of furb gives when a step calls it, for a scene that calls one by itself."""
    asyncio._set_running_loop(self.kernel.loop)
    try: return f(*words)
    finally: asyncio._set_running_loop(None)
  def give(self, name, value=None, error=None):
    if self.open[name][0] == "write" and error is None and not isinstance(value, dict): value = {"before": self.basis[name]}  # as the machine says what stood there
    if self.open[name][0] == "write" and error is None and (error := self.put(*self.open[name][2][:3], self.basis[name])): value = None
    if error is None and self.open[name][0] in ("read", "files"): self.saw |= {path: sha(text) for path, text in (value if self.open[name][0] == "files" else [(self.open[name][2][0], value)] * isinstance(value, str))}
    if self.open[name][0] == "read" and self.open[name][2][0] == "shown" and error is None: self.looks["asked"] += 1
    if self.open[name][0] == "bash": self.ran[name] = self.open[name][2][0]
    if name in self.wrote and value: value[0] = self.wrote[name][0]  # what it began it writes to the end
    if self.open[name][0] == "reply" and value and value[0] in OWED: self.owed[OWED[value[0]]] += 1
    self.done(["done", name, value, error])

  def move(self, id):
    """An ask is over: a message that it never read is for the room."""
    if id in self.called: self.called.remove(id); self.called.add("room")

  def files(self):
    found = {**self.disk}
    for c in self.checks: found |= c.files(self) if hasattr(c, "files") else {}
    return found

  def good(self, kind, words):
    """What the World gives when a call ends well."""
    self.looking = words[0] if kind == "files" else []  # what this answer is of, while other looks still run
    match kind:
      case "first_programs": return [words[0], 0]
      case "model": return words[0] or f"opus/{words[1]}"
      case "config" | "reload": return "told"
      case "talk": return words[0] if "begin" in words[1] else [{"name": self.furb.me.name, "asks": {}, "spent": {}}] if "agents" in words[1] else [{"name": name, "may": may, "owner": may == "command", "here": may == "command", "gone": None} for name, may in (("@ada", "command"), ("@bob", "read"))] if "people" in words[1] else [{"name": "one", "efforts": [], "ready": True}] if "models" in words[1] else True
      case "bash": return [int(words[0] == "false"), "/w\n/home/a\n/w\n" if "pwd -P" in words[0] else next((text for c in self.checks for part, text in getattr(c, "WRITES", {}).items() if part in words[0]), "ok")]
      case "read": return self.files().get(words[0], f"{words[0]} text")
      case "files":
        new = lambda path, text: words[1].get(path) != hashlib.sha256(text.encode()).hexdigest()
        base = "" if words[3:] in ([], ["."]) else words[3] + "/"  # a path with no other beginning counts from there
        at = lambda path: base * (path[0] not in "~/$" and path[:7] != "furb://") + path
        wheres = [re.sub(r"^\.\./(?!\.\./)", "~/up/", one) for one in words[0]]
        found = sorted(self.files().items()) if wheres else []
        fits = [(len(at(where)) - len(where), re.compile("[^/]*".join(map(re.escape, at(where).split("*")))).fullmatch) for where in wheres]
        return [[path[cut:], text[:words[2] or None]] for cut, fit in fits for path, text in found if fit(path) and new(path[cut:], text)]
      case _: return 1

  def moves(self, rnd):
    """Each event that can come now, as a function."""
    can = []
    for name, (kind, by, words) in self.open.items():
      if kind == "reply": can += [lambda n=name: self.writes(n, rnd)] * 3 + [lambda n=name: self.give(n, [self.wrote.get(n, [rnd.choice(self.programs)])[0], rnd.choice([100] * 8 + [180_000, 300_000]), {"window": rnd.choice([None, 200_000, 1_000_000]), "keeps": rnd.choice([None, 300])}])] * 3 + [lambda n=name: self.give(n, None, rnd.choice(["refused: by the provider", "too long: by 7 tokens", "needs a person: nobody is signed in"]))]
      elif kind == "ask" and words[0][:1] != "@":
        if name not in self.given: can.append(lambda n=name, w=words: (self.given.add(n), self.step("ask", n, *w[1:], self.furb.me.name)))
      elif kind == "kit": can.append(lambda n=name, w=words: self.takes(n, w[0]))
      else:
        if kind == "ask": can += [lambda n=name, w=words: self.answer(n, w[1], 1 if w[1] == "int" else next(v for v in (1, True, "words", ["words"], None) if self.kernel.fits(v, eval(w[1], {"typing": typing})))), lambda n=name, w=words: self.answer(n, w[1], b"no value".hex() if w[1] == "int" else 1.5)]
        can.append(lambda n=name, k=kind, w=words: self.give(n, self.good(k, w)))
        if kind == "bash": can.append(lambda n=name: self.give(n, [1, "it failed"]))
        elif kind not in ("first_programs", "files", "ask"): can.append(lambda n=name: self.give(n, None, "there is none"))
    if self.clock is not None: can.append(self.tick)
    if len(self.said) < 12: can.append(lambda: self.say(rnd.choice(["", "@people", *self.answer_types]), True))
    if len(self.answer_types) < 4: can.append(lambda: self.step("ask", f"ask{self.rows + 1}", "int", "from a person", []))
    if rnd.random() < 0.2: can += [lambda: self.step("furb", self.engines[self.rows % 2]), self.renew, self.copy, lambda: setattr(self, "rule", self.rule + 1)]
    if self.twin is not None: can += [lambda: self.copy(self.twin)] * 6
    if any(kind == "ask" and by is None for kind, by, _ in self.open.values()): can.append(self.copy)  # a kit asks for itself, and its copy must know that nobody answers there
    if rnd.random() < 0.1: can.append(lambda: self.step("set", "model", f"model{self.rows % 3}", None, None, None))
    if self.kits and rnd.random() < 0.3: can.append(lambda: self.turned(rnd.choice([*self.kits])))
    if rnd.random() < 0.3: can.append(lambda: self.command(rnd.choice([*COMMANDS, *(line for c in self.checks for line in getattr(c, "COMMANDS", []))])))
    if self.furb.running and rnd.random() < 0.2: can.append(lambda: self.step("stop", rnd.choice(sorted(self.furb.running)), *["@ada"] * (len(self.furb.history) % 2)))
    if rnd.random() < 0.1: can.append(lambda: self.undone(rnd.choice(["", None, None, *sorted(self.furb.running)])))
    if self.answer_types and rnd.random() < 0.2: can.append(lambda: self.halt(rnd.choice(sorted(self.answer_types))))
    if len(self.marks) > 1 and rnd.random() < 0.2: can += [lambda: self.back(rnd)] * 3
    return can

  def writes(self, name, rnd):
    """The model writes some lines more of a program."""
    text, at = self.wrote.setdefault(name, [rnd.choice(self.programs), 0])
    more = "".join(text[at:].splitlines(True)[:rnd.randrange(1, 4)])
    if more and more[-1] == "\n": self.wrote[name][1] += len(more); self.step("wrote", name, at, more)

  def renew(self):
    """Another kernel, as the host sends it. All that lives goes on."""
    sys.modules["kernel"] = self.kernel
    self.step("furb", f"{RENEW}_renew({json.dumps(self.source)})\n")
    self.step("furb", self.engines[self.rows % 2])

  def undone(self, which):
    """The host undid a step. What a program that is let go had read already can be told once more."""
    runs, furb = [*self.furb.running], self.furb
    if which is None: self.ran.clear(); self.loose |= {n for n, (_, by, _) in self.open.items() if by}
    said = f"no step {self.rows}"; self.step("undone", said, which)
    if which is None: self.law(not {*runs} & {*furb.running}, "undone", "there still run", [*furb.running])
    if which not in self.asks and "setup" not in furb.asks: self.law(any(said in t[1] for t in furb.history) or any(a.before_reply or a.what[1][:1] == ("@people",) for a in furb.calls.values()), "undone", "nobody is asked what now")

  def tick(self): self.now = max(self.now, self.clock); self.step("tick")

  def say(self, to, beside=False):
    """A person speaks. A scene that does not ask what goes on beside another stops what was asked before and wrote nothing."""
    old = [n for n, a in self.open.items() if a[0] == "reply" and n not in self.wrote and not beside and to[:1] != "@"]
    if to == "@people" and self.rows % 2: to = "@bob"  # one of them, and the walks stay those that the plants were tuned on
    if to[:1] != "@": self.fresh.add("room"); self.called.add("room")
    says = ["", *(s for c in self.checks for s in getattr(c, "SAYS", []))]
    self.spoke = getattr(self, "spoke", -1) + 1
    self.said.append(f"message {self.spoke} of ada. {says[self.rows % len(says)]}"); self.step("message", "@ada", to, "", self.said[-1])
    for n in old:
      if n in self.open and self.open[n][1]: self.furb.asks["room"].unread = True; self.step("stop", n)

  def command(self, line): self.asks[f"command{self.rows + 1}"] = line, []; self.step("command", "@ada", line)

  def halt(self, id):
    """A person stops an ask: who asked it hears that at once."""
    self.step("stop", id)
    if id in self.open: self.give(id, None, "ada stopped it")

  def copy(self, given=None):
    """From here the walk follows a copy of the agent: what runs, and what was not read yet, stays with the source."""
    self.asks = {}
    self.clear(); self.owed, self.got, self.looks = Counter(), Counter(), Counter(); self.said = [text for text in self.said if any(text in t[1] for t in self.furb.history)]
    self.step("created", f"agent{self.rows + 1}", "script", given or {}, AT)
    if given: self.said = [text for text in self.said if any(text in t[1] for t in self.furb.history)]  # who made it may have left some of the past out for it
    if self.marks: self.marks[-1] = len(self.events), self.state()  # a going back to here knows it too
    if box := self.kernel.names.get("box"): box.put_nowait(1)  # what a program of the source waits for comes in the copy too

  def rest(self):
    """From here the model answers each ask at once and each call ends. All must come to rest."""
    before, began, most = self.replies, self.rows, 6 * (len(self.answer_types) + len(self.open) + len(self.said) + 4)
    goes = lambda a: a[0] == "ask" and any(isinstance(one, dict) and one.get("goes") for one in a[2][3] or [])  # how an agent stands: it is no question, and a kit tells it anew when somebody ends it
    first = lambda which: next((n for n, a in self.open.items() if not goes(a) and which(n, *a)), None)
    agent = lambda n, kind, by, words: kind == "ask" and words[0][:1] != "@"
    while not all(map(goes, self.open.values())) or self.clock is not None:
      self.law(self.rows - began <= 3000, "end", "3000 events bring no rest, and the last ones are", self.told[-4:])
      self.law(self.replies - before <= most, "end", "after", most, "replies still open are", {n: a[:2] for n, a in self.open.items()})
      if name := first(lambda n, kind, *_: kind == "reply"):
        by = next(iter([self.open[name][1]] * (self.open[name][1] in self.answer_types) or self.answer_types), None)
        self.give(name, ["say('noted')" if not by else f"answer({{k: 'in short' if k == 'know' else [] for k in asks[{by!r}].answer_type}}, {by!r})" if self.answer_types[by][0] == "{" else f"answer([], {by!r})" if self.answer_types[by].startswith("list") else f"answer('x', {by!r})" if self.answer_types[by] == "str" else f"answer(0, {by!r})", 100])
      elif name := first(lambda n, *a: agent(n, *a) and n not in self.given): self.given.add(name); self.step("ask", name, *self.open[name][2][1:], self.furb.me.name)
      elif name := first(lambda n, kind, *_: kind == "kit"): self.takes(name, self.open[name][2][0])
      elif name := first(lambda n, *a: not agent(n, *a)): self.give(name, self.good(self.open[name][0], self.open[name][2]))
      elif self.clock is not None: self.tick()
      else: self.law(False, "end", [*self.open], "wait for ever")

  def finish(self):
    self.rest(); self.law(not self.answer_types, "end", "no answer for", self.answer_types)
    self.law(not self.furb.running, "end", "programs still run", [*self.furb.running.values()])
    self.say(""); self.rest()
    for name, command in self.ran.items():
      if command in ("left", "waited", "one", "two", "slow", "after", "late"): self.law(self.ever.count(name) == (command in ("left", "late") or name in self.loose), "once", name, command, "is told", self.ever.count(name), "times")
      if command == "late": self.law(self.late.count(name) == 1, "owner", name, "is told to who gave the command", self.late.count(name), "times")
    for name, (line, answers) in self.asks.items(): self.law(len(answers) == 1, "command", name, line, "has the answers", answers)
    self.law(self.looks["asked"] == self.looks["told"], "shown", self.looks)
    self.law(self.owed == self.got, "owed", self.owed, "and told are", self.got)
    people = [t[1] for t in self.furb.history if t[0][0] == "@"]
    for text in self.said: self.law(sum(text in t for t in people) == 1, "heard", text, "stands in", sum(text in t for t in people), "history")
    self.ask("finish")

FAILS, SAYS = "await bash('x')", "try: print(await bash('x'))\nexcept Refused as why: print(why)"
SCENES = {  # what the model answers each time, how each command ends the nth time, and after how many replies a person is asked, or None for never
  "one failing command": (FAILS, lambda n: [1, f"failed in {n} s"], 7), "one failing command that is caught and told": (SAYS, lambda n: [1, f"failed in {n} s"], 7),
  "two failing commands in turn": (lambda n: f"await bash('{n % 2}')", lambda n: [1, "failed"], 8), "the same good answer": (SAYS, lambda n: [0, "not yet"], 7), "a command that comes further": (SAYS, lambda n: [0, f"{n} of 90"], None),
  "a repair between two tries": (lambda n: FAILS if n % 2 else f"await write('f', '{n}')", lambda n: [1, "failed"], None), "nothing at all": ("pass", None, 2), "a value alone, which is told as a fault": ("# All is done.\n'it holds'", None, 6),
  "a reply that is refused": (Exception("refused: a filter"), None, 1), "nobody is signed in": (Exception("needs a person: sign in"), None, 1),
}

def scene(texts, name):
  """How a scene goes, or what is wrong in it. After the answer of the person the agent goes on, and the count begins again."""
  program, ends, most = SCENES[name]
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  open_ = lambda *kinds: [(n, words) for n, (kind, _, words) in w.open.items() if kind in kinds]
  for part in range(2):
    before, most = w.replies - 1, most and min(most, 6 if part else 9)  # the first reply is asked already, and only the first run of a command is news
    for _ in range(60):
      if asked := open_("ask"): break
      for n, _ in open_("bash"): w.give(n, ends(w.rows))
      for n, _ in open_("write"): w.give(n, True)
      if w.replies - before > 24: break
      if not open_("reply"): continue
      [(n, _)] = open_("reply")
      said = program(w.replies) if callable(program) else program
      w.give(n, None, str(said)) if isinstance(said, Exception) else w.give(n, [said, 100])
    count = w.replies - before
    if (count if asked else None) != most: return f"after {count} replies {'a person' if asked else 'nobody'} is asked, and not after {most}"
    if not asked: return
    (n, words), told = asked[0], [t for t in w.furb.history if t[0] == "idle"]
    if isinstance(program, Exception) and str(program).removeprefix("needs a person: ") not in words[2]: return f"the person reads {words[2]}"
    if (most > 4 or most == 2) and len(told) != part + 1: return f"the agent was told {len(told)} times"
    w.give(n, "go on")

OWN = {}
def own(name):
  """A scene of the core says so where it stands. No list names it, so two branches that each add one do not conflict."""
  def put(f):
    assert name not in OWN, f"two scenes are named {name}"
    OWN[name] = f
    return f
  return put

@own("a message moves to a stuck room")
def moved(texts, Walk):
  """The room waits for a person when an ask ends with a message that it never read. The room reads that message, and asks nobody what to do."""
  w = Walk(texts, []); w.say(""); w.step("ask", "ask90", "int", "from a person", []); w.say("ask90")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), None, "needs a person: nobody is signed in")  # ask90 was called, so it is asked before the room
  w.say("ask90"); w.halt("ask90")
  if not any(a[0] == "reply" and a[1] == "room" for a in w.open.values()): return f"the room does not read it: {w.open}"

@own("a program that is let go")
def loosened(texts, Walk):
  """A program that awaits a command is let go. Nobody awaits the command any more, so its end is told."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('waited')", 100]); w.undone(None)
  name = next(n for n, a in w.open.items() if a[0] == "bash"); w.give(name, [0, "its end"])
  if not any(t == [name, "$ waited\nits end"] for t in w.furb.history + w.furb.inbox): return "the end of the command is told to nobody, or with no word of which command it was"
PLANTS += [("which of several commands ended is not told", "f\"{got.path}\\n{got}\" if type(got) is Out else str(got)", "str(got)")]

@own("a text that stays")
def stays(texts, Walk):
  """A text that stays is read whole once and then by its changes. After a compaction one that did not change stands where it stood, so it is not paid again, and one that changed stands there once, as it is. A copy that never read a change reads it."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  told = lambda name="rules": [(n, t) for n, t in w.furb.history + w.furb.inbox if n.removeprefix("from ") == name]
  long = "\n".join(f"rule {n}" for n in range(200))
  w.kernel.names["long"] = long
  give("stand('rules', long); stand('rules', long); stand('other', 'as it was')")
  if told() != [("rules", long)]: return f"it is told {[(n, len(t)) for n, t in told()]}"
  part = next(t for t in w.furb.history if t[0] == "other")
  give("stand('rules', long + '\\nand one more')")
  if len(told()) != 2 or "+and one more" not in told()[1][1] or len(told()[1][1]) > 100: return f"its change is told as {told()[1:]}"
  give("stand('rules', long + '\\nand one more\\nand two'); forget([], 'in short')")  # a change that nobody read rests on one that the compaction takes
  if told() != [("rules", long + "\nand one more\nand two")]: return f"after a compaction it stands as {[(n, len(t), t[-20:]) for n, t in told()]}"
  if not any(t is part for t in w.furb.history): return "a text that did not change is paid again after a compaction"
  give("stand('rules', long.replace('rule', 'word'))")
  if told()[-1][1][:6] != "word 0": return f"all of it is new, and it is told as {told()[-1][1][:80]!r}"
  give("stand('other', 'as it was, ' + 'and new ' * 99); forget([], 'again')")
  if told("other") != [("other", "as it was, " + "and new " * 99)]: return f"it changed and nobody had read so, and after a compaction it stands as {told('other')}"
  w.does(w.furb.stand, "other", "one that nobody read"); w.copy(); w.does(w.furb.stand, "other", "one that nobody read")
  if "one that nobody read" not in told("other")[-1][1]: return f"the change was read by nobody, and a copy reads {told('other')}"
  w.step("kit", "extra", EXTRA, {}); w.step("kit", "extra", EXTRA.replace("n=1", "n=1, m=2"), {})
  if "m=2" not in str(told("kit extra")[-1]): return f"a verb takes another word, and the agent reads {told('kit extra')}"

@own("a fault in a long line")
def briefly(texts, Walk):
  """A fault names its line, and a long statement stands there by its beginning, with no row of marks below it. A short one keeps its marks, which say where in it."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "work", [])
  give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  seen = lambda: next(t for n, t in reversed(w.furb.history) if "ValueError" in t)
  give(f"x = 1\nint('b' + str({'1 + ' * 300}1))")
  if "^^" in seen() or len(seen()) > 700 or "line 2" not in seen() or "'b301'" not in seen(): return f"it reads {seen()!r}"
  give("x = 1 + int('c')")
  if "^^" not in seen(): return f"of a short one it reads {seen()!r}"

@own("a fault inside of a function")
def inside(texts, Walk):
  """A function of a program failed at one row of many, and what it held then was gone, so the agent ran it again with a print in it. The fault says what the names on that line held, a long one by its beginning, and nothing of a line that stands in no function."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "work", [])
  give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  seen = lambda: next(t for n, t in reversed(w.furb.history) if "ValueError" in t)
  give("def total(rows, other='unseen'):\n  n = 0\n  for row in rows: n += int(row)\n  return n\ntotal(['1', 'x7' * 900])")
  if "    n = 1\n" not in seen() or "    row = 'x7x7" not in seen() or "unseen'" in seen().split("Error")[0].split("n += int")[1] or len(seen()) > 2600: return f"it reads {seen()!r}"
  give("bad = 'c'\nint(bad)")
  if "bad = 'c'\n" in seen().split("int(bad)")[1]: return f"in no function it reads {seen()!r}"

PLANTS += [("what a function held when it failed is told to nobody", "  _inside(x, told[0].stack)\n", "")]

@own("a command that showed what it gives")
def shown_once(texts, Walk):
  """A command of a person picked what its agent reads, and its value then stood in the turn a second time: an image cost its tokens twice. So did a row that begins with blanks, as those of `wc`."""
  w = Walk(texts, []); w.command('/run await bash("cat log", show=span())')
  w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "   one row\n"])
  if (n := sum(t[1].count("one row") for t in w.furb.history + w.furb.inbox)) != 1: return f"what it showed stands {n} times in what the agent reads"
PLANTS += [("a command tells again what it showed", 'told = ""  # its program', "pass  # its program")]

@own("a program that runs is changed")
def changed_while(texts, Walk):
  """A program works through a list, and a person wants the list changed. The new program takes its place: what the old one made stands in its names and is not made again, and only the step that was under way begins anew."""
  w = Walk(texts, []); made = []
  def give(code): w.give([n for n, a in w.open.items() if a[0] == "reply"][-1], [code, 100])
  def ends():
    name, what = next((n, a[2][0]) for n, a in w.open.items() if a[0] == "bash"); made.append(what); w.give(name, [0, what[-1] + "\n"])
  w.step("ask", "ask9", "str", "work", [])
  give("done = []\nfor part in 'abc': done.append((await bash(f'make {part}')).strip())"); ends(); ends()
  old = next(iter(w.furb.running)); w.step("message", "@ada", "", "", "leave c out, and make d")
  give(f"stop({old!r})\nfor part in 'abd'[len(done):]: done.append((await bash(f'make {{part}}')).strip())\nanswer(' '.join(done), 'ask9')")
  if old in w.furb.running or (left := [a[2][0] for a in w.open.values() if a[0] == "bash"]) != ["make d"]: return f"{old} goes on, or beside the new one runs {left}"
  ends()
  if made != ["make a", "make b", "make d"] or "ask9" in w.furb.asks: return f"it made {made}, and its ask stands: {'ask9' in w.furb.asks}"

@own("a date")
def dated(texts, Walk):
  """An agent reads the date with its first turn, again half an hour later or once a forget() took it, and how long it was away. What it reads while its setup runs holds no date, so agents that begin alike read the same."""
  w = Walk(texts, []); w.now = 1.8e9; w.step("set", "machine", "linux x86_64, Asia/Tokyo", None, None, None)
  w.step("ask", "ask9", "int", "work", ["x = 1"])
  turns = lambda: [t for n, t in w.furb.history if n == "turn"]
  give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  if "UTC" in turns()[0]: return f"the setup reads {turns()[0]!r}"
  w.give(next(n for n, a in w.open.items() if a[0] == "first_programs"), ["x = 1", 0])
  if "on Fri 15 January 2027, 08:00 UTC, on linux x86_64, Asia/Tokyo, you are agent1 with the model script at its default effort. You owe ask9: answer()" not in turns()[-1]: return f"its first turn is {turns()[-1]!r}"
  w.now += 60; give("print(1)")
  if "UTC" in turns()[-1]: return f"a minute later it reads {turns()[-1]!r}"
  w.furb.me.model = "other/high"; give("print(5)")
  if "with the model other/high. You owe ask9: answer()" not in turns()[-1]: return f"with another model it reads {turns()[-1]!r}"
  w.now += 7200; give("print(2)")
  if "10:01 UTC, 120 min after your last turn" not in turns()[-1]: return f"two hours later it reads {turns()[-1]!r}"
  give("forget([], 'in short'); print(3)")
  if "10:01 UTC" not in turns()[-1]: return f"after a compaction it reads {turns()[-1]!r}"

PLANTS += [("an older name of a command hands on the sign @ with the path", ".get(f.__name__, {}).items():", ".get(own, {}).items():"), ("an agent guesses its effort", "' at its default effort' * (not re.search(", "'' * (not re.search(")]

@own("a hook that fails at each event")
def fails_on(texts, Walk):
  """A kit bound one private name twice, so its hook failed at each end of a call: the same traceback stood 98 times in two short sessions, and 40 times in one turn of an agent."""
  w = Walk(texts, []); w.step("kit", "falls", "seen = []\n\n@on('tick')\ndef _falls(*_):\n  seen.append(1)\n  raise KeyError('planted' + 'x' * (len(seen) > 2))", {})
  told = lambda: [t[1] for t in w.furb.history + w.furb.inbox if t[0] == "_falls"]
  w.step("tick"); w.step("tick")
  if len(told()) != 1: return f"one fault of a hook at two events is told {len(told())} times"
  w.step("tick")
  if len(told()) != 2: return f"another fault of that hook is told {len(told()) - 1} times"

PLANTS += [("one fault of a hook is told at each event", "if [f.__name__, why := _fault(e)] not in history + inbox: to_inbox(f.__name__, why)", "to_inbox(f.__name__, _fault(e))"),
  ("a hook that failed once is never heard again", "if [f.__name__, why := _fault(e)] not in history + inbox: to_inbox(f.__name__, why)", "why = _fault(e); in_history(f.__name__) or to_inbox(f.__name__, why)")]
RULES = "@on('created')\nasync def _look(*_):\n  for path, text in [*await files(['short', 'long'], before_reply=True)]: stand(path, text)\n  to_inbox('rules', 'of ' + me.name)"

@own("what each agent begins with")
def begins(texts, Walk):
  """Agents with other names, other work and looks that end at other moments send the same past up to what is their own, so all but the first read it from the cache. What stands comes right after the first program, the longest first, and their work after the last one."""
  def past(name, said, late):
    w = Walk({**texts, "rules": RULES}, ["rules"], starts=name); w.disk = {"short": "a rule", "long": "a rule " * 99}
    if late: w.step("set", "machine", "linux", None, None, None)
    w.say(said)
    while not any(kind == "reply" for kind, *_ in w.open.values()):
      looks = [n for n, a in w.open.items()]
      if not looks: return f"nobody asks {name}, and it holds {w.furb.history}"
      w.give(looks[-late], w.good(w.open[looks[-late]][0], w.open[looks[-late]][2]))
    return [[n if n.startswith("from") or n[-1:] not in "0123456789" else "program" * (n[:5] == "first"), t] for n, t in w.furb.history]
  one, two = past("ada", "find the door", 0), past("bob", "paint the wall", 1)
  if str in (type(one), type(two)): return one if type(one) is str else two
  same = next((n for n, (a, b) in enumerate(zip(one, two)) if a != b), 0)
  names = [n for n, _ in one]
  if names[:-3] != ["setup", "turn", "program", "long", "short", "turn", "program", "from first_programs", "turn", "program"] or sorted(names[-3:]) != ["@ada", "rules", "turn"]: return f"it begins with {names}"
  if same < len(one) - 3: return f"{one[same]} and {two[same]} part them, on {names}"

@own("what each agent begins with, after a compaction")
def still(texts, Walk):
  """An agent lets go of its past, twice, and a text of its beginning changed meanwhile. All that it began with stands there as it was, so its next request begins as that of each other agent."""
  w = Walk({**texts, "rules": RULES}, ["rules"], starts="ada"); w.disk = {"short": "a rule", "long": "a rule " * 99}
  w.say("")
  while not any(kind == "reply" for kind, *_ in w.open.values()):
    name = next(iter(w.open)); w.give(name, w.good(w.open[name][0], w.open[name][2]))
  give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  first = [[*t] for t in w.furb.history[:8]]
  if [n.rstrip("0123456789") for n, _ in first] != ["setup", "turn", "first_programs", "long", "short", "turn", "first_programs", "from first_programs"]: return f"it begins with {[n for n, _ in first]}"
  for code in "print('seen')", "forget([], 'one')", "stand('long', 'a rule ' * 99 + 'or two'); print('more')", "forget([], 'two'); print('end')":
    give(code)
    if [[*t] for t in w.furb.history[:8]] != first: return f"after {code} it begins with {[t[0] for t in w.furb.history[:8]]}"
  rest = str(w.furb.history[8:] + w.furb.inbox)
  if "or two" not in rest or "'seen'" in rest or "'one'" in rest: return f"behind that stands {rest[:900]}"

@own("a look that holds a reply for a moment alone")
def moment(texts, Walk):
  """A kit looks at the files at each word, for ten seconds, and lets the reply go after one. An agent that begins waited for the end of the look all the same: 8 to 31 s until its first request."""
  w = Walk({**texts, "slow": "@on('message')\ndef _slow(*_):\n  a = bash('slow', timeout=20)\n  a.before_reply = True\n  loop().call_later(1, setattr, a, 'before_reply', False)"}, ["slow"], starts="ada"); w.say("")
  began = w.now
  while not any(a[0] == "reply" for a in w.open.values()) and w.now < began + 10:
    if name := next((n for n, a in w.open.items() if a[2][:1] != ["slow"]), None): w.give(name, w.good(w.open[name][0], w.open[name][2]))
    elif w.clock is None: break
    else: w.tick()
  if not any(a[2][:1] == ["slow"] for a in w.open.values()): return "nothing looks, so this proves nothing"
  if not any(a[0] == "reply" for a in w.open.values()) or w.now > began + 1.5: return f"after {w.now - began} s there run {[*w.open]}"

@own("one look for all kits")
def one_look(texts, Walk):
  """A landing gives an agent sixteen kits, and each kit looked at the disk for each of them: ten minutes of a busy one. They look once, a second after the last, and as an agent is copied or forgets."""
  w = Walk(texts, []); w.step("kit", "looks", "@on('look')\ndef _looks(*_): call('bash', 'look', '', 9, '.')", {})
  looks = lambda: sum(a[2][:1] == ["look"] for a in w.open.values())
  def later(seconds): w.now += seconds; w.step("tick")
  later(1.1)
  if looks() != 1: return f"a kit came, and the disk was looked at {looks()} times"
  for n in range(5): w.step("kit", f"one{n}", "", {}); later(0.5)
  if looks() != 1: return f"while the kits still come there are {looks() - 1} looks"
  later(1.1)
  if looks() != 2: return f"five kits came, and there are {looks() - 1} looks"
  w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["forget([], 'in short')", 100])
  if looks() != 3: return f"a compaction brings {looks() - 2} looks"
  w.open.clear(); w.step("created", "agent2", "script", {}, ("", ""))
  if looks() != 1: return f"a copy begins with {looks()} looks"
PLANTS += [("each kit that comes brings a look", "mine == me.looks and [", "["), ("a compaction brings no look", ' + hooks["look"]: start(f)', ": start(f)"), ("a copy brings no look", 'hooks["look"] * (kind in ("created", "back"))', 'hooks["look"] * (kind == "back")')]

@own("a look with its seconds")
def lets_go(texts, Walk):
  """Four kits wrote by hand that a look holds the reply to a person for two seconds. The engine holds it, sooner where a kit says so, to the end where its kit wants that since, and no timer is left of a look that ended."""
  look = "@on('message')\ndef _slow(*_):\n  me.slow = call('bash', 'slow', '', 20, '.', before_reply=2)"
  asked = lambda w: any(a[0] == "reply" for a in w.open.values())
  def begins(more=""):
    w = Walk(texts, []); w.step("kit", "slow", look + more, {}); w.say(""); return w, w.now
  for more, least, most in ("", 1.9, 2.1), ("\nme.hold_most = 0.1", 0.05, 0.2):
    w, began = begins(more)
    if asked(w): return "a look holds no reply"
    while not asked(w) and w.clock is not None: w.tick()
    if not asked(w) or not least <= w.now - began <= most: return f"with {more!r} the reply is {'asked' * asked(w) or 'not asked'} after {w.now - began} s"
  w, _ = begins("\n  me.slow.before_reply = True")
  while w.clock is not None: w.tick()
  if asked(w): return "a look whose kit holds it to its end let the reply go"
  w, _ = begins(); w.give(next(n for n, a in w.open.items() if a[2][:1] == ["slow"]), [0, ""])
  if w.clock is not None or not asked(w): return f"a look that ended leaves a clock at {w.clock}, and open is {[*w.open]}"

PLANTS += [
  ("a look with its seconds holds a reply to its end", "  if before_reply and before_reply is not True: _let_go(a, before_reply)\n", ""),
  ("a kit that waits less long is not heard", 'min(most, getattr(me, "hold_most", most))', "most"),
  ("a look that must end lets the reply go", 'lambda: a.before_reply is True or setattr(', "lambda: setattr("),
  ("a look that ended leaves its timer", "  if a.late: a.late.cancel()\n", ""),
]
PLANTS += [("an agent that begins waits for each look to its end", "asyncio.wait(looks, timeout=1)", "asyncio.wait(looks)")]

@own("a text that changed, after a compaction")
def renewed(texts, Walk):
  """A text that stays changed twice, and what stood before it goes. It stood there whole as it was, with 33,000 letters of changes behind it, for good. Now it stands there once, as it is. One that did not change keeps its place."""
  w = Walk(texts, []); w.say(""); give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  give("rule = 'a rule\\n' * 300; stand('same', 'the same'); stand('long', rule); print('seen')")
  for word in "one", "two": give(f"rule += 'and {word}\\n'; stand('long', rule); print('{word}')")
  there = lambda name: [t[1] for t in w.furb.history + w.furb.inbox if t[0].endswith(name)]
  if len(there("long")) != 3: return f"it stands there in {len(there('long'))} parts, so this proves nothing"
  for words in "forget([], 'cut'); print('end')", "forget([], 'again'); print('over')":
    give(words)
    if there("long") != ["a rule\n" * 300 + "and one\nand two\n"] or there("same") != ["the same"]: return f"after {words} there stand {[text[-60:] for text in there('long') + there('same')]}"

PLANTS += [("a file that only a program read is told", "    if own is not None and maker not in kits: _give(", "    if maker not in kits: _give("),
  ("a file that an agent made is followed by nobody", "    if own is not None and maker not in kits: _give(", "    if False: _give("),
  ("the text that an agent let go of counts as read", 'for t in history + inbox for source, one in _gives(t).items() if one]', 'for t in history + inbox + sent for source, one in _gives(t).items() if one]')]

PLANTS += [("a text that changed stands twice after each compaction", '  own -= {id(t) for t in history if _stays(t) and t.gives[t[0]] is not knows.get(t[0])}', '  own -= set()')]

PLANTS += [("a compaction cuts what each agent begins with", ' or t[0] not in _gives(t) and any(t is one for one in begun)', '')]

PLANTS += [("what is of one agent alone stands before what all read", 'if p.id == "setup" else [*inbox]', 'if False else [*inbox]'),
  ("the number of a row parts agents that begin alike", 'r"\\1", t[0])', "t[0], t[0])"),
  ("a short text that changes stands before the long ones", '-len(t[1]) * _stays(t))', 'len(t[1]))'),
  ("a person is asked before what stands was read", '  if _opens(): return p if', "  if _opens() and not p.called: return p if"),
]

@own("a kit with no verb")
def silent(texts, Walk):
  """A kit that has no verb comes: nobody is told, since there is nothing to teach. One with a verb is told, and told as gone once it gives none any more: each older agent read three verbs of a kit that had hidden them hours before."""
  for name, code in ("silent", "limit = 3\n\n@on('tick')\ndef _hear(*_): pass"), ("extra", EXTRA):
    w = Walk(texts, []); w.step("kit", name, code, {})
    told = [t for t in w.furb.history + w.furb.inbox if t[0] == f"kit {name}"]
    if bool(told) != (name == "extra"): return f"of the kit {name} the agent is told {told}"
  w.step("kit", "extra", "limit = 3\n\n@on('tick')\ndef _hear(*_): pass", {})
  if "kit extra" in w.furb.stays or not any("It is gone" in t for n, t in w.furb.history + w.furb.inbox if n.endswith("kit extra")): return "a kit gives no verb any more, and what it gave stands there for good"

@own("a program of a kit that writes what its kit reads")
def written(texts, Walk):
  """A kit that reads JSON from its own program met "ok" at each good end, so its verbs never came to one and a check blamed the kit."""
  w = Walk(texts, []); w.known = {**w.known, "papers": types.SimpleNamespace(WRITES={"papers.py list": "{}"})}; w.on = {*w.on, "papers"}
  if (got := [w.good("bash", [line])[1] for line in ("python3 papers.py list", "python3 papers.py", "ls")]) != ["{}", "ok", "ok"]: return f"they write {got}"

@own("a person stops the room")
def emptied(texts, Walk):
  """A person stops the room: what runs for it ends, the room stays, its agent waits, and the next message is read there."""
  for way in "stop", "command":
    w = Walk(texts, []); w.say(""); reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
    w.give(reply(), ["await bash('waited')", 100])
    w.step("stop", "room") if way == "stop" else w.command("/stop room")
    if any(a[0] == "bash" for a in w.open.values()) or w.furb.running: return f"{way}: this still runs: {w.open}"
    if "room" not in w.furb.asks: return f"{way}: the room is gone"
    if reply(): return f"{way}: its agent goes on before anybody speaks"
    w.say("")
    if not reply(): return f"{way}: nobody is asked what was said after it"

@own("a person stops a command whose program is over")
def leftover(texts, Walk):
  """A command left a build at work and ended. A stop of it said that it stopped, and the build went on. It ends now, but for a call that the agent awaits."""
  w = Walk(texts, []); w.say(""); reply = next(n for n, a in w.open.items() if a[0] == "reply"); w.command("/run work = bash('long'); kept = bash('awaited')")
  name = w.furb.calls[next(n for n, a in w.open.items() if a[0] == "bash" and a[2][0] == "long")].by.id
  w.give(reply, ["await kept", 100]); w.step("stop", name)
  if left := [a[2][0] for a in w.open.values() if a[0] == "bash" and a[2][0] != "awaited"]: return f"after a stop of {name} these go on: {left}"
  if not any(a[0] == "bash" and a[2][0] == "awaited" for a in w.open.values()): return "what the agent awaits ended with the command of a person"
PLANTS += [
  ("a stop of a command leaves what it began", "  for x in left: x.cancel(_by(who))\n", ""),
  ("a stop of a command ends what the agent awaits", ' and x.ask.id == name and not _foreign(x, x.ask)]', ' and x.ask.id == name]'),
]

@own("a reply that waited while something ran")
def patient(texts, Walk):
  """An agent owed an answer and waited for the signal of another one. It wrote pass while a program ran, and once more after its end, and was then held until a person said go on. The first was right, so only the second counts."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "work", [], "look")
  reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
  w.give(reply(), ["await asyncio.sleep(60)", 100]); room = w.furb.asks["room"]
  room.unread = room.now = True; w.step("set", "urged", "", None, None, None)  # as a kit does that asks about a long wait
  if not reply(): return "nobody is urged, so this proves nothing"
  w.give(reply(), ["pass", 100])
  while w.clock is not None and not reply(): w.tick()
  w.give(reply(), ["pass", 100])
  if any(a[0] == "ask" for a in w.open.values()) or not reply(): return "a reply that waited for what ran counts as one that did nothing"
  if not any(who == "idle" and "ask() an agent" in text for who, text in w.furb.history): return "the agent is not told how it waits for another one"
  w.give(reply(), ["pass", 100])
  if not any(a[0] == "ask" for a in w.open.values()): return "two that did nothing while nothing ran are asked of nobody"

PLANTS += [("a reply that waited while something ran did nothing", '"()" if "What runs: " in t[1] else ', "")]

@own("a reply that goes on with an ask after a word of a person")
def back_to_work(texts, Walk):
  """A person spoke while his ask was in work. The next replies stood under the room for good, so the stop of the ask ended none of them."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [], "@ada")
  replies = lambda: [(n, a[1]) for n, a in w.open.items() if a[0] == "reply"]
  w.give(replies()[0][0], ["first = 1; print('one door')", 100]); w.say("")
  for name, by in replies(): w.give(name, ["say('Heard.'); print('a look at the roof')" if by == "room" else "second = 2", 100])
  if [by for _, by in replies()] != ["ask9"]: return f"the next reply is of {replies()}"
PLANTS += [("a reply goes on in the room once a person spoke", "p.on if p.on and p.on is not p and", "p.on if p.on and")]

@own("an ask whose third word is a number")
def asked_seconds(texts, Walk):
  """ask(str, words, 6) went out to nobody, and each window that showed it ended."""
  w = Walk(texts, []); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["got = ask(str, 'How is it?', 6)", 100])
  if any(a[0] == "ask" for a in w.open.values()): return "it goes out to 6"
  if not any("to takes the name of an agent" in text for _, text in w.furb.history + w.furb.inbox): return "nothing says what the third word is"
KERNEL_PLANTS += [("an ask goes out to a number", 'if kind in ("ask", "talk") and words and not isinstance(words[0], str)', "if False")]

@own("a stop that says who sent it")
def stopped_by(texts, Walk):
  """A person stopped a program, and seven replies went to find out who it was."""
  for how, reads in (lambda w, name: w.step("stop", name, "@ada"), "stopped by @ada"), (lambda w, name: w.step("stop", "ask9", "@ada"), "stopped by @ada"), (lambda w, name: w.command(f"/stop {name}"), "stopped by @"), (lambda w, name: w.step("stop", name), "stopped "):
    w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [], "@ada")
    name = next(n for n, a in w.open.items() if a[0] == "reply")
    w.give(name, ["await bash('x')", 100]); how(w, name)
    if not any(t[0] == f"from {name}" and t[1].startswith(reads) and ("by" in t[1]) == ("by" in reads) for t in w.furb.history + w.furb.inbox): return f"no {reads}: {[t for t in w.furb.history + w.furb.inbox if 'stopped' in t[1]]}"
PLANTS += [("a stop says nothing of who sent it", '  return f"by {who}" if (who := who or getattr(asking.get(), "who", "")) else None', "  return None")]

@own("a program that wakes itself again and again")
def spins(texts, Walk):
  """A loop of one millisecond held up a whole session, for each of its steps is a save. It is stopped alone, one that catches that is let go, and one that waits for longer or hears something between goes on."""
  def ticks(w, most):
    n = 0
    while w.clock is not None and n < most: w.tick(); n += 1
    return n
  said = lambda w: "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
  def runs(code):
    w = Walk(texts, []); w.step("ask", "ask9", "int", "work", []); name = next(n for n, a in w.open.items() if a[0] == "reply"); w.give(name, [code, 100])
    return w, name
  for code, ends in ("while True: await asyncio.sleep(0.001)", 33), ("while True:\n  try: await asyncio.wait_for(asyncio.Event().wait(), 0.01)\n  except TimeoutError: pass", 33), ("while True:\n  try: await asyncio.sleep(0.001)\n  except Exception: pass", 66):
    w, name = runs(code); n = ticks(w, 200)
    if n > ends or name in w.furb.running or f"{name} woke itself 30 times in a row" not in said(w): return f"after {n} steps of {code!r} there run {[*w.furb.running]}"
  w, name = runs("for n in range(50): await asyncio.sleep(0.1)\nprint('all', 'done')"); ticks(w, 60)
  if "all done" not in said(w): return "a program that sleeps for longer is stopped"
  w, name = runs("for n in range(50): await asyncio.sleep(0.01)\nprint('all', 'done')")
  while w.clock is not None: ticks(w, 20); w.step("message", "judge", "", "", "news")
  if "all done" not in said(w): return "a program that hears something between is stopped"
  w, name = runs("for n in range(50):\n  say('x', 'judge')\n  await asyncio.sleep(0.001)\nprint('all', 'done')"); ticks(w, 60)
  if "all done" not in said(w): return "a program that says something each time is stopped"
  w = Walk(texts, []); w.kits["lent"] = ["lent", "def _again(): loop().call_later(0.001, _again)\n_again()", {}]; w.step("kit", *w.kits["lent"])
  if ticks(w, 200) > 33 or "_again woke itself 30 times" not in said(w): return "what a kit calls again and again goes on for ever"

@own("a set of calls in a memory made anew")
def anew(texts, Walk):
  """The past of an agent plays again on a first memory in which each thing lies elsewhere. The order of a set of calls hung on their places, so `for one in done` behind asyncio.wait() began other commands, and a real past of 26,165 events stood still at its row 25,083."""
  def order(pad):
    w = Walk(texts, []); w.kernel.names["pad"] = pad; w.step("ask", "ask9", "int", "work", [])
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["""async def one(n): return pad(), await bash(f'echo {n}')
all_ = [x for n in range(5) for x in (asyncio.create_task(one(n)), pad(), bash(f'ls {n}'), pad(), asyncio.gather(bash(f'pwd {n}')), pad(), loop().create_future())]
all_ = [x for x in all_ if x is not None]
for x in all_[3::4]: x.set_result(1)
done, _ = await asyncio.wait(all_)
for x in done: bash(f'saw {all_.index(x)}')""", 100])
    for n in [n for n, a in w.open.items() if a[0] == "bash"]: w.give(n, [0, ""])
    return [a[2][0] for a in w.open.values() if a[0] == "bash"]
  held = []
  first, *others = [order(lambda: held.append(bytes(rnd.randrange(4000)))) for rnd in map(random.Random, range(4))]
  if len(first) != 20 or not all(one.startswith("saw") for one in first): return f"it began {first}, so this proves nothing"
  if any(one != first for one in others): return f"where each thing lies elsewhere it begins {others}, and not {first}"
  w = Walk(texts, []); w.say(""); give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  w.furb.Call.__hash__ = asyncio.tasks._GatheringFuture.__hash__ = object.__hash__  # as an older text had it
  give("held = {bash('one'), asyncio.gather(bash('two'))}\nprint(len(held))"); w.renew(); give("found = [one in held for one in [*held]]\nprint(found)")
  if w.kernel.names.get("found") != [True, True]: return f"a set that an older text made finds what it holds: {w.kernel.names.get('found')}"

@own("a text that comes before its agent is born")
def unborn(texts, Walk):
  """A new text of furb is first tried in a box in which no agent was ever born. One that asked for the room there was refused in each session, and each went on with the text before it."""
  w, main = Walk(texts, []), sys.modules["__main__"]
  try: w.kernel.step(json.dumps([0.0, 1, ["begin", texts["engine"], []]]))
  finally: sys.modules["__main__"] = main  # that event puts another in its place, and a process of a pool then finds no function of its own and is lost with its part
  if sys.modules["furb"].asks: return "somebody is asked before anybody is born"

@own("an agent that lived on an older text takes the new one")
def elder(texts, Walk):
  """What an older text wrote into an ask or a kit stays in the memory, and what it did not know is not there: a kit had no COMMANDS and no WORDS. Its `owed` was True where the next text had a tuple under that name, and each session refused the text."""
  w = Walk(texts, []); w.say("")
  reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
  w.give(reply(), ["say('here')", 100])
  for p in w.furb.asks.values(): p.owed = True
  w.kits["old"] = ["old", "def leaf():\n  'a page'\n  return 'a leaf'", {}]; w.step("kit", *w.kits["old"])
  del w.furb.kits["old"].COMMANDS, w.furb.kits["old"].WORDS
  w.step("furb", texts["engine"] + "\n# a newer one\n"); w.say("still there?")
  if not reply(): return "a person speaks to an agent of an older text, and no model is asked"
  w = Walk(texts, []); w.step("ask", "ask90", "int", "one", [], "look"); w.give(reply(), ["a = bash('x')\nawait bash('y')", 100])
  x, y = [n for n, a in w.open.items() if a[0] == "bash"]; w.give(x, [0, "x is done"])
  for a in (*w.furb.calls.values(), *w.furb.asks["room"].ended): del a.ask  # as an older text had it. Each session that lived raised here, and went back to that text
  w.step("furb", texts["engine"] + "\n# a newer one\n"); w.give(y, [0, "y is done"])
  if not any("x is done" in t[1] for t in w.furb.history + w.furb.inbox): return "a call that ended under an older text, while its program ran, is told to nobody"

PLANTS += [("what an older text began has no ask", "Call.kit = Call.ask = Call.parts", "Call.kit = Call.parts")]

@own("a text of furb with a fault, and no kit that hears it")
def refused(texts, Walk):
  """The first agent is asked at once and reads the whole fault, and a person reads one line. The check of the kit that knows an expert plays it with one."""
  w = Walk(texts, []); w.say("")
  reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
  w.give(reply(), ["say('I rest')", 100])
  told = []; send = w.furb.send
  w.furb.send = lambda kind, *words: told.append(words) * 0 if kind == "say" else send(kind, *words)
  w.step("untaken", "crates/furb-agent/text/engine.py", "SyntaxError: a word is missing")
  w.furb.send = send
  if not reply(): return "nobody repairs it"
  if not any(name == "untaken" and "a word is missing" in text for name, text in w.furb.history): return "who repairs it does not read the fault"
  if [to for to, _, text in told if "crates/furb-agent/text/engine.py" in text and "a word" not in text] != ["@people"]: return f"people read {told}"

@own("a call and an ask that a program prints")
def printed_calls(texts, Walk):
  """It read `<furb.Ask object at 0x..>`, an address of the memory."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["c = bash('x')\nprint(c, asks)", 100])
  read = "".join(text for name, text in w.furb.history + w.furb.inbox if name.startswith("from"))
  if " at 0x" in read or not re.search(r"<bash\d+: runs>", read) or "asks for int" not in read: return f"it reads {read}"

@own("a list of files that a program prints")
def printed_files(texts, Walk):
  """`print(await gather(read(..), read(..)))` gave both files whole a second time, in quotes and with each line end written out: 20,000 tokens, twice in one night."""
  w = Walk(texts, []); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["both = await asyncio.gather(read('one', span()), read('two', span()))\nprint(both, [3, Text('new', 'fresh')])", 100])
  for n in [n for n, a in w.open.items() if a[0] == "read"]: w.give(n, "a row of it\n" * 200)
  read = "".join(text for name, text in w.furb.history + w.furb.inbox if name.startswith("from"))
  if read.count("a row of it") != 400 or read.count("stand above") != 2 or "3\nfresh" not in read: return f"it reads {read.count('a row of it')} rows and {read[-400:]}"

@own("an agent takes another name")
def renames(texts, Walk):
  """It is the same agent: what it owes and what a kit keeps for it go on, and the same name can come twice."""
  w = Walk(texts, []); w.step("ask", "ask90", "int", "work", [], "@ada"); me = w.furb.me
  me.jobs = {"of": me.name, "count": 3}
  for _ in range(2): w.step("named", "writer", "@ada")
  if me.name != "writer": return f"it is still {me.name}"
  if me.jobs != {"of": "writer", "count": 3}: return f"a kit keeps {me.jobs}"
  if "ask90" not in w.furb.asks or sum(name == "named" for name, _ in w.furb.history + w.furb.inbox) != 1: return "it lost its ask, or it does not read its name once"

@own("what a program awaits, and where a path was sought")
def awaits(texts, Walk):
  """A model cannot see which verb gives its value at once, and one that moved me.cwd took a folder for empty."""
  w = Walk(texts, []); w.say("")
  reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
  w.give(reply(), ["one = await len('abc')\ntwo = [await len('ab')]\nme.cwd = 'sub'\nprint('on')", 100])
  if (w.kernel.names.get("one"), w.kernel.names.get("two")) != (3, [2]): return f"it reads {w.furb.history[-1]}"
  w.give(reply(), ["await read('a.py')", 100])
  [n] = [n for n, a in w.open.items() if a[0] == "read"]
  w.give(n, None, "a.py: no file stands there")
  if not any("seen from me.cwd = 'sub'" in text for _, text in w.furb.history + w.furb.inbox): return "it does not read from where the path was sought"

@own("a reply that finds no end")
def endless(texts, Walk):
  """Hundreds of statements that do nothing followed the last useful one, and each was paid."""
  w = Walk(texts, []); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["first = 1\n" + "pass\nprint('end')\n" * 30 + "late = 1", 100])
  if w.kernel.names.get("first") != 1 or "late" in w.kernel.names: return "it runs to its end"
  if not any("so the reply ended there" in text for _, text in w.furb.history + w.furb.inbox): return "the agent does not read why"
  w = Walk(texts, []); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["rows = []\n" + "rows.append(1)\n" * 60 + "late = 1", 100])
  if len(w.kernel.names["rows"]) != 4 or "late" in w.kernel.names: return f"one statement ran {len(w.kernel.names['rows'])} times"
  w = Walk(texts, []); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["rows = []\n" + "rows.append(1)\nrows.append(2)\n" * 15 + "late = 1", 100])
  if len(w.kernel.names["rows"]) != 9 or "late" in w.kernel.names: return f"two statements in turns ran {len(w.kernel.names['rows'])} times"
  w = Walk(texts, []); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["first = 1\n" + "".join(f"print('row {n}')\n" for n in range(30)) + "late = 1", 100])
  if "late" in w.kernel.names: return "thirty that differ and do nothing run to their end"
  w = Walk(texts, []); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["rows = []\n" + "rows.append(1)\n" * 4 + "".join(f"rows.append({n})\n" for n in range(30)) + "late = 1", 100])
  if "late" not in w.kernel.names: return "statements that differ end a reply"

@own("a report that is printed and never answered")
def unanswered(texts, Walk):
  """A model told its report by print() again and again, and never ended its ask: it reads what does."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  for _ in range(4): w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["print('All is done.')", 100])
  if not any("nobody reads what you print. answer(value)" in text and "ends his ask" in text for _, text in w.furb.history): return "an agent that only prints never reads how its ask ends"

@own("a fault deep inside of a kit")
def deep_fault(texts, Walk):
  """Four functions of a kit stood between the call and its fault, so the agent read no line of its own program."""
  w = Walk(texts, []); w.step("kit", "deep", "def deep(): return _one()\ndef _one(): return _two()\ndef _two(): return _three()\ndef _three(): raise Refused('not so')", {}); w.say("")
  name = next(n for n, a in w.open.items() if a[0] == "reply")
  w.give(name, ["one = 1\ndeep()", 100])
  read = "".join(text for _, text in w.furb.history + w.furb.inbox if "not so" in text)
  if f'File "{name}", line 2' not in read: return f"no line of the program stands in {read}"
  if "_three" not in read or "in deep\n" in read: return f"more or less than the last three of the kit stand in {read}"
PLANTS += [
  ("a kit hides the line that called it", " * all(f.filename in kits for f in own[-3:]) + own[-3:]", " * 0 + own[-3:]"),
]

@own("the rest of an agent that tells how it stands")
def told_rest(texts, Walk):
  """An agent told how it stands while it worked on an ask, and answered it. The open call that tells so counted as work of its talk, so while a kit asked the daemon for its rest it was refused, each 8 s for hours."""
  w, seen = Walk(texts, []), []; holds = w.holds; w.holds = lambda got: (seen.append(got["waits"]), holds(got))
  w.step("kit", "lays", "@on('done')\nasync def _lays(*_): asking.set(None); await bash('rest')", {}); w.step("ask", "ask9", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ['me.told = call("ask", "@people", "None", "it stands so", [{"state": "so", "goes": True}])\nme.told.by = None\nanswer(1)', 100])
  if seen[-1] or len(w.open) != 2: return f"after its answer it waits for {seen[-1]}, and open is {w.open}"
KERNEL_PLANTS += [("what tells how an agent stands is taken for work", "any(x.by and furb._owed(x) is p", "any(furb._owed(x) is p")]

@own("a program that nothing can wake, of an agent that tells how it stands")
def told_state(texts, Walk):
  """An open call that only tells each window how an agent stands, as that it may change no file, was taken for one that can end: a program that waited for nothing was never stopped, and its agent stood still for ever."""
  w = Walk(texts, []); w.step("kit", "stands", 'me.told = call("ask", "@people", "None", "it stands so", [{"state": "so", "goes": True}])\nme.told.by = None', {}); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await asyncio.Event().wait()", 100])
  if w.furb.running or not any("nothing that runs can wake it" in t[1] for t in w.furb.history + w.furb.inbox): return f"it still waits: {[*w.furb.running]}"
PLANTS += [
  ("what tells how an agent stands is waited for", ' and not (a.what[0] == "ask" and a.what[1][3:] and any(', ' and not (False and any('),
]

@own("an ask that comes while a program of the setup waits")
def setup_first(texts, Walk):
  """An agent was asked for new work while a command of its setup still ran and more of its first programs were left, so it began with half of what its maker had written for it. A person comes at once all the same."""
  for says in (False, True):
    w = Walk(texts, []); w.step("created", "kid", "script", {"first_programs": ["await bash('looks')", "ready = 1"]}, ["/session", "/furb"]); open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
    w.give(open_("first_programs")[0], ["await bash('looks')", 0]); w.step("ask", "ask9", "int", "work", [], "main")
    if says: w.step("message", "@ada", "", "", "how far?")
    if bool(open_("reply")) != says: return f"after {'his words' if says else 'an ask'} there is open {w.open}"
    if says: w.give(open_("reply")[0], ["say('it begins')", 100])
    w.give(open_("bash")[0], [0, "ok"])
    if not open_("first_programs"): return f"the setup does not go on: {w.open}"
PLANTS += [
  ("an ask comes before the rest of the setup", "return not (p.called or p.words) and any(x.first_programs and", "return False and any(x.first_programs and"),
]

@own("an ask whose first programs are over while other work runs")
def begun_beside(texts, Walk):
  """An ask came with a first program while a build of older work ran. The program printed nothing, and the model read the ask only once the build had ended."""
  w = Walk(texts, []); one = lambda kind: next((n for n, a in w.open.items() if a[0] == kind), None)
  w.step("ask", "ask8", "int", "long work", [], "lead"); w.give(one("reply"), ["x = bash('build')", 100])
  if one("reply"): return "it is asked while its build runs, so this scene proves nothing"
  w.step("ask", "ask9", "int", "small work", ["me.cwd = 'src'", "ready = 1"], "lead")
  for code in "me.cwd = 'src'", "ready = 1": w.give(one("first_programs"), [code, 0])
  if not one("reply"): return f"its first programs are over, and it is not asked: {[a[0] for a in w.open.values()]} is open"
  w.give(one("reply"), ["answer(1, 'ask9')", 100])
  if one("reply"): return "its answer is given, and it is asked again while its build runs"
PLANTS += [("an ask with first programs waits for older work", 'x.last[:5] == "first" and x.last == program.get()', 'False and x.last == program.get()')]

@own("a new agent that nobody asked anything")
def quiet_start(texts, Walk):
  """The setup of a new agent ended with its own answer, and a model was asked at once, though nobody had said a word: each new session paid for a reply."""
  w = Walk(texts, []); one = lambda kind: next((n for n, a in w.open.items() if a[0] == kind), None); ran = 0
  w.step("created", "kid", "script", {"first_programs": ["ready = 1"]}, ["/session", "/furb"])
  while name := one("first_programs"): w.give(name, [w.open[name][2][0], 0]); ran += 1
  if "setup" in w.furb.asks or not ran: return f"the setup did not end after {ran} programs, so this scene proves nothing"
  if one("reply"): return "its setup is over, nobody said a word, and a model is asked"
PLANTS += [("a new agent asks a model before anybody speaks", 'x.id not in ("setup", "room")', 'x.id != "setup"')]

@own("a word that comes while a new agent begins")
def early_word(texts, Walk):
  """An agent was begun and told what to do in one step. The word came during its setup, stood in its inbox after it, and no model was asked: the expert of a fault stood still for ever."""
  w = Walk(texts, []); one = lambda kind: next((n for n, a in w.open.items() if a[0] == kind), None); ran = 0
  w.step("created", "kid", "script", {"first_programs": ["print('ready')"]}, ["/session", "/furb"]); w.step("message", "main", "", "", "mend the red door")
  while name := one("first_programs"): w.give(name, [w.open[name][2][0], 0]); ran += 1
  if "setup" in w.furb.asks or not ran: return f"the setup did not end after {ran} programs, so this scene proves nothing"
  if not one("reply") or "mend the red door" not in str(w.furb.history): return "its setup is over, a word waits, and no model is asked"
PLANTS += [("a word that comes during the setup wakes nobody", '(early := p.now and on.id == "setup")', '(early := False)')]
PLANTS += [("a setup counts as a word of somebody", 'id == "setup" or _comes()', '_comes()')]

@own("an answer that was meant for an ask which is over")
def meant_old(texts, Walk):
  """A reply was asked for ask94, a program that still ran answered it, and a person asked something new. The reply said answer(value) with no name, and the person got the value of the other ask."""
  w = Walk(texts, []); last = lambda kind: [n for n, a in w.open.items() if a[0] == kind][-1]
  w.step("ask", "ask9", "int", "count the doors", [], "lead"); w.give(last("reply"), ["await bash('slow')\nanswer(1)", 100]); w.say(""); old = last("reply")
  w.give(last("bash"), [0, "ok"]); w.step("ask", "ask90", "int", "count the gates", [])
  if "ask9" in w.furb.asks or old not in w.open: return f"the older ask or its reply stands otherwise, so this scene proves nothing: {[*w.furb.asks]}, {[*w.open]}"
  w.give(old, ["answer(2)", 100])
  if "ask90" not in w.furb.asks: return "a reply that began before the ask came answers it"
  w.give(last("reply"), ["answer(3)", 100])
  if "ask90" in w.furb.asks: return "the reply that read the ask cannot answer it"
PLANTS += [("a reply answers an ask that it never read", 'and (turn or p.row <= int(', 'and (True or p.row <= int(')]

@own("a new agent and its maker ask each other")
def setup_asks(texts, Walk):
  """A program of the setup asked the maker something, and he asked back before he answered. The new agent waited for the rest of its setup, and he for the new agent."""
  w = Walk(texts, []); one = lambda kind: next((n for n, a in w.open.items() if a[0] == kind), None); first = "await ask(str, 'which version?', 'main')"
  w.step("created", "kid", "script", {"first_programs": [first, "ready = 1"]}, ["/session", "/furb"]); w.give(one("first_programs"), [first, 0])
  w.step("ask", "ask9", "str", "which platform?", [], "main")
  if not one("reply"): return f"each waits for the other: {w.open}"
  w.give(one("reply"), ["answer('linux', 'ask9')", 100]); w.give(one("ask"), "two")
  if not one("first_programs"): return f"the setup does not go on: {w.open}"
PLANTS += [("a new agent and its maker wait for each other", "for x in _firsts()[-1:]) and _can_wake(p)", "for x in _firsts()[-1:])")]

@own("a name of furb that no program sees")
def apart_names(texts, Walk):
  """The code that inspect.getsource() shows ends in a function of furb itself, and five models asked for that one by its bare name and read a NameError that led back to the start."""
  w = Walk(texts, []); w.step("kit", "deep", "def deep(): return _deeper()\ndef _deeper(): return 41 + 1", {})
  def reads(code): w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100]); return "".join(t[1] for t in w.furb.history + w.furb.inbox)
  for name, holds in (("_deeper", "return 41 + 1"), ("_changes", "What a write shows")):
    if holds not in reads(f"print(inspect.getsource({name}))"): return f"who asks for {name} by its name reads no code"
  if "NameError" in reads("_deeper = 5\nprint('own', _deeper + 1)") or "own 6" not in reads("pass"): return "a name that a program gave leads to a function of a kit"
  if "NameError" not in reads("print(_nobody_has_it)"): return "a name that nobody has is found"
PLANTS += [
  ("a name of furb leads nowhere", 'if name[:1] == "_" and callable(', "if False and callable("),
]

@own("a reply that is empty")
def hollow(texts, Walk):
  """A person speaks and the model writes nothing at all: it is asked once more and told why. One that writes pass is silent on purpose."""
  w = Walk(texts, []); w.say("")
  reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
  w.give(reply(), ["", 100])
  if not reply(): return "the person waits, and nobody is asked again"
  if not any("did nothing" in text for _, text in w.furb.history): return "the agent is not told that its reply was empty"
  w.give(reply(), ["pass", 100])
  if reply(): return "one that wrote pass is asked again"

@own("a stop by name of a call that a kit holds")
def withheld(texts, Walk):
  """A kit takes a call out of calls and lets another one run in its place. It stands in names alone, and a stop by its name still ends it."""
  w = Walk(texts, []); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["c = bash('x')\ncalls.pop(c.id); send('stop', c.id)\nstop(c.id)\nstopped = c.cancelled()", 100])
  if w.kernel.names.get("stopped") is not True: return "the call goes on"

@own("a person speaks to a stuck agent")
def called(texts, Walk):
  """An agent did nothing three times, and then a person speaks: the count begins again."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  for n in range(10):
    if n == 5: w.say("ask9")
    [name] = [n for n, a in w.open.items() if a[0] == "reply"]; w.give(name, ["n = str(1)", 100])
    if any(a[0] == "ask" for a in w.open.values()): return f"a person is asked after {n + 1} replies, and spoke after 5"

@own("a step that was undone in the room")
def cutoff(texts, Walk):
  """The host undid the only program that ran for a message in the room."""
  w = Walk(texts, []); w.say("")
  name = next(n for n, a in w.open.items() if a[0] == "reply"); w.give(name, ["await bash('x')", 100])
  w.undone(name)
  if not any(a[0] == "reply" for a in w.open.values()): return "the agent stands still"

@own("a step fails while a program waits")
def meanwhile(texts, Walk):
  """A program of the room waits for a command that can take hours, and the step of what a person says fails. The agent reads so at once."""
  w = Walk(texts, []); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('hours')", 100]); w.undone("")
  if not any(a[0] == "reply" for a in w.open.values()): return "the agent reads it once the command ends"

@own("a kit after all that ran was let go")
def watches(texts, Walk):
  """With the step that failed for the last time the timer of a kit goes too. The kit hears so a minute later, in a step of its own: what it begins there may be what failed."""
  w = Walk(texts, []); w.step("kit", "clocks", "me.rang = []\n@on('undone')\ndef _hears(text, which): me.rang.append((text, which))\n@on('kit')\ndef _begins(*_): loop().call_later(500, me.rang.append, 'late')", {})
  if w.clock != 500: return f"the timer of the kit stands at {w.clock}"
  w.step("undone", "no step", None)
  if w.clock != 500 or w.furb.me.rang: return f"with the programs alone the kit hears {w.furb.me.rang}, and its timer stands at {w.clock}"
  w.step("undone", "no step", True)
  if w.furb.me.rang: return "the kit begins again in the step that let it go"
  if w.clock != 60: return f"the kit is told at {w.clock}"
  w.tick()
  if w.furb.me.rang != [("no step", True)]: return f"the kit hears {w.furb.me.rang}"

KERNEL_PLANTS += [
  ("a kit whose timer was let go hears nothing", '    if which is True: loop.call_later(60, lambda: furb.receive("undone", text, which))', "    if False: pass"),
  ("a kit begins again in the step that let it go", 'loop.call_later(60, lambda: furb.receive("undone", text, which))', 'furb.receive("undone", text, which)'),
]

@own("news while a program runs")
def behind(texts, Walk):
  """A command that ended while a reply was on its way had each later reply asked before the end of the program before it, so its model never read what that did."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
  give = lambda code: w.give(open_("reply")[0], [code, 100])
  give("bash('quick')\nprint('begun')"); w.give(open_("bash")[0], [0, "x"]); give("await bash('slow')")
  if open_("reply"): return "a reply is asked while the program of the last one runs"
  w.say("ask9")
  if not open_("reply"): return "a message waits for the end of a program"
  give("print('seen')")
  if not open_("reply"): return "what the last program printed waits for the end of the one before it"

@own("a reply that grows while another is asked")
def sent_half(texts, Walk):
  """The request that a model gets is judged, and not the turns beside it: a turn that was half written when it was sent goes again and whole."""
  w = Walk(texts, []); w.say(""); on = lambda: [n for n, a in w.open.items() if a[0] == "reply"]
  first = on()[0]; w.wrote[first] = ["say('a')\nb = 2\n", 9]; w.step("wrote", first, 0, "say('a')\n")
  w.step("message", "@ada", "", "", "a new word"); second = next(n for n in on() if n != first)
  if [first, "say('a')\n"] not in [[*t] for t in w.open[second][2][2]]: return f"the second is asked with {w.open[second][2][2]}"
  w.give(first, ["say('a')\nb = 2\n", 100]); w.give(second, ["say('heard')", 100]); w.say("")
  words = w.open[on()[0]][2]
  if [first, "say('a')\nb = 2\n"] not in [[*t] for t in words[2]]: return f"the third is asked from {words[1]} on with {words[2]}"

@own("a turn of an ask to oneself")
def selfasked(texts, Walk):
  """The past since an ask of an agent to itself was sent whole again with each reply, 8 million tokens in three hours, since the open call has the name of that turn."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
  give = lambda code: w.give(open_("reply")[0], [code, 100])
  told = lambda: [t[0] for t in w.open[open_("reply")[0]][2][2]]
  give("bash('slow')\nit = ask(int, 'how many?')")
  own_ = open_("ask")[0]
  w.step("ask", own_, "int", "how many?", [], w.furb.me.name)
  if own_ not in told(): return "the ask is not in the first reply after it"
  give("print('one')")
  if own_ in told(): return f"the turns since the ask are sent again: {told()}"

PLANTS += [("the turn of an ask to oneself is taken for one that grows", ' and calls[t[0]].what[0] == "reply" else t for t', " else t for t")]
@own("a new text moves the state that it changed")
def crossed(texts, Walk):
  """An agent that lived before a new text lacked the field that this text reads, so its first step failed, and it still found a verb that was gone."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
  text = texts["engine"]
  w.step("furb", text + "\ndef older(): return 'an older verb'\n")
  w.give(open_("reply")[0], ["mine = older()\nbash('slow')\nkept = older\nprint(mine)", 100])
  if "older" not in w.kernel.names: return "a new verb is not there"
  w.step("furb", text + "\ndef _move():\n  for p in asks.values(): p.fresh = p.id\n")
  if [p.fresh for p in w.furb.asks.values()] != [*w.furb.asks]: return "the state of before is not moved"
  if "older" in w.kernel.names or w.kernel.names.get("mine") != "an older verb" or "kept" not in w.kernel.names: return "a verb that is gone is still there, or a name of the agent went with it"
  del w.furb.asks["room"].fresh
  w.step("furb", text)
  if hasattr(w.furb.asks["room"], "fresh"): return "a move of an older text runs again with the next one"

KERNEL_PLANTS += [
  ("nobody moves the state that a new text changed", '  if "_move" in space: space["_move"]()', '  if False: pass'),
  ("a verb that a new text drops is still called", "    if names.get(k) is old[k]: del names[k]", "    pass"),
  ("the move of one text runs again with the next", 'space.pop("_move", None); old = dict(space)', "old = dict(space)"),
]

@own("what is printed of a text")
def printed(texts, Walk):
  """A text that was shown was printed whole again, a search that found nothing was a fault, and each print of a loop had a head of its own."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  open_ = lambda *kinds: [n for n, a in w.open.items() if a[0] in kinds]
  def give(code, *ends):
    was = len(w.furb.history)
    w.give(open_("reply")[0], [code, 100])
    for end in ends: w.give(open_("read", "write", "bash")[0], end)
    return "\n".join(t[1] for t in (w.furb.history + w.furb.inbox)[was:])
  if "row 7" in give("t = await read('f', show=span(1, 2))\nprint(t, str(t))", "".join(f"row {n}\n" for n in range(1, 9)) + "x" * 1000): return "a text that was shown is printed whole"
  if "4 lines" not in give("s = await read('g', show=span(1, 1))\nprint(s)", "row one\n4 lines"): return "a note stands in the place of a short text"
  if "row 7" not in give("print(t.replace('row 1', 'row 0'))"): return "a text that a program changed is not printed"
  if "row 7" in give("print(await write(t.replace('row 1', 'row 0')))", True): return "a text that was written is printed whole"
  if "row 7" not in give("t.show(span())"): return "nothing prints all of a text that was shown"
  def base(code): w.give(open_("reply")[0], [code, 100]); return w.open[open_("write")[0]][2][3]
  if base("await write(Text('f', str(t)[:6] + 'end'))") is not None: return "a text that a program made by hand names a text that it was made from, so it cannot make a file anew that somebody moved away"
  w.give(open_("write")[0], True)
  if base("await write('f', 'all')") is not None: return "a whole new text cannot make a file anew that somebody moved away"
  w.give(open_("write")[0], True)
  if base("await write(t.replace('row 1', 'row 9'))") == sha("all"): return "a text that was made from an older one replaces what came since"
  w.give(open_("write")[0], None, "f holds another text"); w.give(open_("read")[0], None, "no file stands there")
  base("u = t.replace('row 1', 'row 5')\nawait write(u)\nawait write(u.append('more'))"); w.give(open_("write")[0], True)
  if w.open[open_("write")[0]][2][3] != sha("row 5\n" + "".join(f"row {n}\n" for n in range(2, 9)) + "x" * 1000): return "a program that wrote a text cannot change it once more"
  w.give(open_("write")[0], True)
  give("print('found', repr(await bash('grep x f | head')))\nfor n in range(3): print(n)", [1, ""])
  if [t[1] for t in w.furb.history if "found" in t[1] and t[0].startswith("from")] != ["found ''\n0\n1\n2"]: return f"the prints of one program are {w.furb.history[-4:]}"
  if "exit 1" not in give("await bash('make -s')", [1, ""]): return "a build that fails in silence is no fault"

@own("a function changed by its words")
def reworded(texts, Walk):
  """An agent changes a function that it wrote by the words to change, twice, also one that waits. The new one stands in the place of the old, its source is there again, and a fault in it shows its line."""
  w = Walk(texts, []); w.say(""); reply = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  reply("async def far(x):\n  await asyncio.sleep(0)\n  return x * 2\n\ndef near(d):\n  exec('d[1] = 1')\n  return d\n\nprint('made')")
  reply("for a, b in ('* 2', '* 3'), ('x * 3', 'x * 4 + one'): exec(inspect.getsource(far).replace(a, b))\none = 1\nprint('it gives', await far(2), near({}), 'x * 4 + one' in inspect.getsource(far))\ndel one\nawait far(2)")
  told = "\n".join(t[1] for t in w.furb.history + w.furb.inbox if t[0].startswith("from reply"))
  if "it gives 9 {1: 1} True" not in told or "return x * 4 + one" not in told.partition("Traceback")[2]: return f"it reads {told!r}"

@own("an agent that is opened again")
def opened_again(texts, Walk):
  """An agent ended with a program, a call and an ask, and a person opens it by a word. It reads that these are over, and never that it is a copy of itself."""
  w = Walk(texts, []); w.step("ask", "ask90", "int", "count", []); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('make')", 100])
  name = w.furb.me.name; w.clear(); w.step("created", name, "script", {}, ("", "")); told = "\n".join(t[1] for t in w.furb.inbox + w.furb.history if t[0] == "created")
  if "opened you again" not in told or "a copy of" in told or w.furb.calls or "ask90" in w.furb.asks: return f"it reads {told!r}, with {[*w.furb.calls]} and {[*w.furb.asks]}"

@own("what a write shows")
def write_shows(texts, Walk):
  """A write gave back the lines that its program had just spelled, up to a tenth of all that an agent read. It gives their numbers, and the lines alone that code made."""
  for code, want in (("t.replace('row 3', 'a line spelled here')", "f, 9 lines. Changed at 3, as your program spells it\n"), ("t.edit(2, 3, 'one of two\\ntwo of two')", "f, 9 lines. Changed as here:\n@2\none of two\ntwo of two"),
                     ("t.edit(2, 3, \"\"\"one of two\ntwo of two\"\"\")", "f, 9 lines. Changed at 2-3, as your program spells it\n"), ("t.replace('row 3', 'made ' * 3)", "f, 9 lines. Changed as here:\n@3\nmade made made "), ("t.replace('row 3', 'x')", "f, 9 lines. Changed as here:\n@3\nx"),
                     ("Text('f', re.sub('row [357]', 'made ' * 3, t), t)", "f, 9 lines. Changed at 5, 7, as your program spells it, and as here:\n@3\nmade made made "), ("t.replace('row 3', 'a line spelled here').replace('row 5', 'made ' * 3)", "f, 9 lines. Changed at 3, as your program spells it, and as here:\n@5\nmade made made "),
                     ("t.delete(3, 4)", "f, 7 lines. Changed as here:\n@3\nrow 5"), ("t.replace('row 3', 'row 3')", "f, 9 lines. It held this text already, so nothing changed\n")):
    w = Walk(texts, []); w.say(""); open_ = lambda kind: next(n for n, a in w.open.items() if a[0] == kind)
    w.give(open_("reply"), [f"t = await read('f')\nawait write({code})", 100]); w.give(open_("read"), "".join(f"row {n}\n" for n in range(1, 10))); w.give(open_("write"), True)
    if (told := [t[1] for t in w.furb.history + w.furb.inbox if t[1].startswith("f, ")]) != [want]: return f"{code} shows {told} and not {want!r}"
  long = "a line that an earlier program spelled, which costs as much again each time that it is shown"
  for row, want in ((long, "f, 3 lines. Changed at 2, as your program spells it\n"), ("a short one", "f, 3 lines. Changed as here:\n@2\na short one")):
    w = Walk(texts, []); w.say(""); w.give(open_("reply"), [f"row = {row!r}\nprint(1)", 100])
    w.give(open_("reply"), ["t = await read('f')\nawait write(t.replace('two', row))", 100]); w.give(open_("read"), "one\ntwo\nthree\n"); w.give(open_("write"), True)
    if (told := [t[1] for t in w.furb.history + w.furb.inbox if t[1].startswith("f, ")]) != [want]: return f"what an earlier program spelled shows {told} and not {want!r}"
  w = Walk(texts, []); w.say(""); w.give(open_("reply"), ["t = await read('f')\nawait write('f', t[:3] + t[3:])", 100]); w.give(open_("read"), "one\ntwo\n"); w.give(open_("write"), True)
  if not any("held this very text already" in t[1] for t in w.furb.history + w.furb.inbox): return "a str that changes nothing is written in silence"

PLANTS += [("a str that changes nothing is written in silence", "    elif own is not None and who and not isinstance(own, Text): to_inbox", "    elif False: to_inbox")]

@own("a file that a command printed")
def catted(texts, Walk):
  """Five of five agents read a file by `cat`, wrote it whole and were refused, since they had never read it. All of it stood in what they had read."""
  now, late = "one line of the file\nand another one\n", "f stands already, and you never read it: read it first"
  for shown, want in ((now, True), (now + "end\n", True), ("one line of the file\n", False), ("", False)):
    w = Walk(texts, []); w.say(""); open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
    w.give(open_("reply")[0], ["print(await bash('cat f'))", 100]); w.give(open_("bash")[0], [0, shown])
    w.give(open_("reply")[0], ["await write('f', 'all')\nprint('it', 'stands')", 100]); w.give(open_("write")[0], None, late); w.give(open_("read")[0], now)
    if want != bool(open_("write")): return f"after {shown!r} was read the write is {'refused' if want else 'sent'}"
    if want:
      if (words := w.open[open_("write")[0]][2])[1] != "all" or words[3] != hashlib.sha256(now.encode()).hexdigest(): return f"it writes {words}"
      w.give(open_("write")[0], True)
    if (want and "it stands" or late + ", by await read('f', span())") not in (told := "".join(t[1] for t in w.furb.history + w.furb.inbox)): return f"after {shown!r} it reads {told[-500:]}"

PLANTS += [
  ("a file that cat printed was never read", "else len(now.strip()) > 20 and", "else False and"),
  ("a part of a file passes for all of it", 'any(f"\\n{now.strip()}\\n" in f"\\n{t}\\n"', 'any(f"\\n{now.strip()[:20]}" in f"\\n{t}\\n"'),
]

@own("a print of what a show gave")
def once(texts, Walk):
  """`print(await bash(.., show=span()))` put each output twice into one turn, and three of five agents of a cheap model asked why. A later print of it, or one of more than the show gave, prints."""
  for codes, show, want in ((["got = await bash('ls', show=span())\nprint(got)"], "", 1), (["got = await bash('ls', show=span())\nprint([got])"], "", 1), (["got = await bash('ls', show=span())\nprint('it is', got)"], "", 2), (["got = await bash('ls', show=span())", "print(got)"], "", 2), (["got = await bash('ls', show=span(1, 1))\nprint(got)"], "", 1)):
    w = Walk(texts, []); w.say(""); open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
    for code in codes:
      if not open_("reply"): w.say("")
      w.give(open_("reply")[-1], [code, 100])
      if open_("bash"): w.give(open_("bash")[0], [0, "a door\na gate"])
    if (seen := "".join(t[1] for t in w.furb.history + w.furb.inbox).count("a gate")) != want: return f"{codes} shows it {seen} times and not {want}"

PLANTS += [("a print of what stands above gives it once more", "  if not x or not all(map(stands, x)): return _prints", "  if True: return _prints")]

@own("an indent that is the end of a deeper one")
def indents(texts, Walk):
  """`  go()` also stands at the end of `    go()`, so a change of the one line was refused for standing there twice."""
  was = "Text('f', 'if a:\\n    go()\\n  go()\\n  end\\n')"
  for code, want in ((f"{was}.replace('  go()\\n', '  no()\\n')", "if a:|    go()|  no()|  end|"), (f"{was}.replace('  go()\\n', '  no()\\n').undo()", "if a:|    go()|  go()|  end|"), (f"{was}.replace('  go()\\n', '', 2)", "if a:|    end|"), (f"{was}.replace('go()\\n', '')", "stands there 2 times"), ("Text('f', '  go()\\n  go()\\n').replace('  go()\\n', '')", "stands there 2 times")):
    w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"got = {code}\nprint(got.replace('\\n', '|', 0))", 100])
    if want not in (told := "".join(t[1] for t in w.furb.history + w.furb.inbox if t[0].startswith("from "))): return f"{code} gives {told[-400:]}"

PLANTS += [("an indent finds the end of a deeper one", 'if old[:1] in (" ", "\\t") and count in ((), (1,))', "if False")]

@own("a word beside an output")
def beside_it(texts, Walk):
  """That a part of a command still runs stood in the output itself, so an agent that wrote the output into a file got that line into its program."""
  w = Walk(texts, []); w.say(""); open_ = lambda kind: next(n for n, a in w.open.items() if a[0] == kind)
  w.give(open_("reply"), ["got = await bash('x &')\nprint(f'<{got.kept_at}|{got}>')", 100]); w.give(open_("bash"), [0, "red", "", "A part of it still runs after its end"])
  if "<|red>" not in (told := str(w.furb.history + w.furb.inbox)) or "A part of it still runs" not in told: return f"beside an output is told {told[-500:]}"

PLANTS += [("what is said beside an output is dropped", "for told in got[3:]: to_inbox(out.path, told)", "pass"), ("a word beside an output is the place of all of it", '"".join(got[2:3])', '"".join(got[2:])')]

@own("a command that colors what it writes")
def colored(texts, Walk):
  """A test log told with the codes of its colors took ten times its tokens and hid two failures. The agent reads it without them, also in a fault and at its end, and its program holds them."""
  raw = "\x1b[1;31mFAILED\x1b[0m one\x1b[K \x1b]8;;http://a.b\x1b\\link\x1b]8;;\x07"
  for code, end in ("got = await bash('t')\nprint(got, f'<{got}>', got.count(chr(27)))", 0), ("await bash('t', show=span())", 0), ("await bash('t')", 2), ("bash('t'); print(1)", 0):
    w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
    w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [end, raw])
    told = "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
    if "\x1b" in told or "FAILED one link" not in told or "chr(27)" in code and " 6" not in told: return f"{code} tells {told[-300:]!r}"

PLANTS += [("the codes of colors are read", "most // 2, _plain(text)", "most // 2, text"), ("a program loses the codes of a command", 'got[0] not in (0, 141)), got[1])', 'got[0] not in (0, 141)), _plain(got[1]))')]

@own("a write of a long table")
def vast(texts, Walk):
  """A table of 9,000 rows whose lines come again used up what a step may compute, so its write was undone six times and a person was asked. The real program takes the same write in `breaks.py vast`."""
  rows = [f"row {n % 90}" if n % 3 else "" for n in range(9000)]
  w = Walk(texts, []); w.say(""); open_ = lambda kind: next(n for n, a in w.open.items() if a[0] == kind)
  w.give(open_("reply"), ["t = await read('vast.txt')\nrows = t.split('\\n')\nrows[::11] = ['another'] * len(rows[::11])\nawait write(Text('vast.txt', '\\n'.join(rows), t))", 100])
  w.give(open_("read"), "\n".join(rows)); began = time.process_time(); w.give(open_("write"), True)
  if (took := time.process_time() - began) > 2: return f"a write of 9,000 rows computes for {took:.1f} s"
  if not any(t[1].startswith("vast.txt, ") for t in w.furb.history + w.furb.inbox): return f"of that write is told {[t[1][:200] for t in w.furb.history + w.furb.inbox][-3:]}"
  chance = random.Random(3)
  for _ in range(400):
    a = [chance.choice("abcdefghijkl"[:chance.randint(1, 12)]) for _ in range(chance.randint(0, 14))]
    b = [x for x in a if chance.random() < .8]
    for _ in range(chance.randint(0, 4)): b.insert(chance.randint(0, len(b)), chance.choice("abcxyz"))
    for small in (4000, 3):  # with the lower bound a gap is held row by row
      w.furb._most, found = small, w.furb._matcher(a, b)
      found.matching_blocks, found.opcodes = w.furb._aligned(a, b), None
      ops = found.get_opcodes()
      if [x for op, i, j, k, l in ops for x in (a[i:j] if op == "equal" else b[k:l])] != b or [x for _, i, j, _, _ in ops for x in a[i:j]] != a: return f"{a} and {b} come out as {ops}"

PLANTS += [("a long table is searched by all that comes again", "> _most: found.matching_blocks", "> 1e12: found.matching_blocks"), ("what each side holds once leads in any order", "at = _bisect.bisect_left(ends, j := place[row], key=lambda pair: pair[1])", "j, at = place[row], len(ends)")]

@own("a write that breaks a file of Python")
def breaks_python(texts, Walk):
  """A change left a `try:` with nothing in it. Its program had spelled that line, so the write gave its number alone, and the next run told of the fault."""
  good, bad = "a = 1\nif a:\n  b = 2\nc = 3\n", "t.replace('  b = 2', 'b = 23456789')"
  for path, was, code, want in (("f.py", good, bad, True), ("f.py", good, "t.replace('  b = 2', '  b = 23456789')", False), ("f.py", "def\n" + good, bad, False), ("f.txt", good, bad, False)):
    w = Walk(texts, []); w.say(""); open_ = lambda kind: next(n for n, a in w.open.items() if a[0] == kind)
    w.give(open_("reply"), [f"t = await read({path!r})\nawait write({code})", 100]); w.give(open_("read"), was); w.give(open_("write"), True)
    [told] = [t[1] for t in w.furb.history + w.furb.inbox if t[1].startswith(f"{path}, ")]
    if want != ("now it is none. IndentationError at line 3: expected an indented block" in told and "\nif a:\nb = 23456789\nc = 3" in told) or not want and "none" in told: return f"{code} on {path} tells {told}"

PLANTS += [
  ("a write that breaks a file of Python says nothing", 'how.broke, around = _broke(old, rows)', 'how.broke, around = "", ()'),
  ("a file that was no Python before is told as broken", 'except SyntaxError: return "", ()', "except SyntaxError: pass"),
]

@own("what a hook takes")
def signed(texts, Walk):
  """What each hook takes was read anew at every event, which was a quarter of all the time of an agent."""
  w = Walk(texts, []); w.step("kit", "hears", "@on('set')\ndef _hears(key, value): pass", {}); w.say("one"); event = "set", "a.b", 1, None, None, None; w.step(*event); inspect, read = w.furb.inspect, []; real = inspect.signature
  inspect.signature = lambda f, *x, **k: read.append(f.__name__) or real(f, *x, **k)
  try: w.step(*event); w.step(*event)
  finally: inspect.signature = real
  if read: return f"two more events read again what these take: {read}"

PLANTS += [("what a hook takes is read at every event", "  if f not in _signed: _signed[f]", "  _signed[f]")]

@own("an agent that nobody made yet")
def nobody_yet(texts, Walk):
  """Each kit of a snapshot sent the list of all commands, which nobody read and each agent carried: 28 lists, 2 MB of each."""
  w = Walk(texts, []); w.first = [["reds", "def red(): pass", {}], ["blues", "def blue(): pass", {}]]; w.sandbox()
  if w.kernel.out: return f"it says {[kind for kind, *_ in w.kernel.out]}"
  w.clear(); w.step("created", "agent2", "script", {}, AT)
  if not {"red", "blue"} <= {*w.can}: return f"once it is made, its commands are {w.can}"

PLANTS += [("an agent that nobody made yet sends its commands for each kit", "  if not me.name or now == _offered: return", "  if now == _offered: return")]

@own("a text stands where a path belongs")
def text_as_path(texts, Walk):
  """A program gave the text of a file to read(). Each kit that looks at folders took it apart, until the step had no fuel, and the refusal of the disk repeated all of it."""
  w = Walk(texts, []); w.step("kit", "sees", "seen = []\n@on('call')\ndef looks(kind, *words):\n  if kind in ('read', 'write', 'files'): seen.append(kind)", {})
  for code in "read(LONG)", "write(LONG, 'x')", "write(Text(LONG, 'x'))", "files(['a', LONG])":
    w.say(""); had = len(w.furb.history)
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"LONG = 'a/' * 40000\n{code}", 100])
    told = [t[1] for t in w.furb.history[had:] + w.furb.inbox if "in the place of a path" in t[1]]
    if not told: return f"{code} is not refused: {[a[0] for a in w.open.values()]} is open"
    if len(told[-1]) > 600: return f"the refusal of {code} has {len(told[-1])} characters"
    if any(a[0] in ("read", "write") or a[0] == "files" and any(len(p) > 1024 for p in a[2][0]) for a in w.open.values()): return f"{code} went out"
  if w.furb.kits["sees"].seen: return f"a kit hears of a path that is a text: {w.furb.kits['sees'].seen}"
PLANTS += [("a text goes out as a path", "  _paths_fit(kind, *words)\n", "")]

@own("a program takes its own try back")
def takes_back(texts, Walk):
  """A program tried a change of a file and then wrote the text back that it had read before. That was refused as made from an older text, though nobody else had touched the file."""
  w = Walk(texts, []); one = lambda kind: next((n for n, a in w.open.items() if a[0] == kind), None); old = "row 1\nrow 2\n"
  w.say(""); w.give(one("reply"), ["t = await read('f')\nawait write(t.replace('row 1', 'mine'))\nawait write('f', str(t))", 100]); w.give(one("read"), old); w.give(one("write"), True)
  if not (back := one("write")) or w.open[back][2][1] != old: return f"the text of before is not written: {w.open}"
  if w.open[back][2][3] is not None: return "the text of before is held against the one that the program itself wrote over it"
PLANTS += [("a program cannot take its own try back", "at, old, None if old is text else own or None", "at, old, own or None")]

@own("a file that changed at other lines")
def joins(texts, Walk):
  """A program changed an older Text of a file, which others or an earlier program had changed since. Its change goes onto the file as it stands, and what both changed is refused with the lines of now."""
  rows, late = [f"row {n}" for n in range(1, 10)], "f holds another text than the one that yours was made from: read it again"
  whole, sha = lambda *rows: "\n".join([*rows, ""]), lambda text: hashlib.sha256(text.encode()).hexdigest()
  for code, now, want in (("t.replace('row 7', 'mine')", ["new", *rows[:2], *rows[3:]], ["new", *rows[:2], *rows[3:6], "mine", *rows[7:]]), ("t.replace('row 7', 'mine').append('end')", ["row 0", *rows[1:]], ["row 0", *rows[1:6], "mine", *rows[7:], "end"]),
                          ("t.replace('row 2', 'both').replace('row 7', 'mine')", [rows[0], "both", *rows[2:]], [rows[0], "both", *rows[2:6], "mine", *rows[7:]]),
                          ("t.replace('row 7', 'mine')", [*rows[:6], "theirs", *rows[7:]], "@7\ntheirs"), ("t.replace('row 7', 'mine')", [*rows[:5], "theirs", *rows[6:]], "@6\ntheirs"), ("t.replace('row 7', 'row 7')", [*rows[:8], "theirs"], late)):
    w = Walk(texts, []); w.say(""); open_ = lambda kind: [n for n, a in w.open.items() if a[0] == kind]
    w.give(open_("reply")[0], [f"t = await read('f')\ngot = await write({code})\nprint('got', len(got.lines))", 100]); w.give(open_("read")[0], whole(*rows)); w.give(open_("write")[0], None, late)
    if not open_("read"): return f"{code} on a file that changed is refused at once"
    w.give(open_("read")[0], whole(*now))
    if type(want) is list:
      if not open_("write"): return f"{code} is not put onto {now}"
      if (words := w.open[open_("write")[0]][2])[1] != whole(*want) or words[3] != sha(whole(*now)): return f"{code} on {now} writes {words}"
      w.give(open_("write")[0], None, late); w.give(open_("read")[0], whole("first", *now)); w.give(open_("write")[0], True)
      want = f"got {len(want) + 1}"
    if open_("write") or want not in (told := "\n".join(t[1] for t in w.furb.history + w.furb.inbox)): return f"{code} on {now} tells {told[-600:]} and not {want}"

@own("an output that nobody printed")
def dropped(texts, Walk):
  """`await bash(..)` alone said nothing, and three of four agents ran the command again to read it. A short output is told, and of a long one the name that holds it."""
  for code, ends, want in (("await bash('ls')", ["one"], ["$ ls, 1 of 1 lines\none"]), ("await bash('ls')", ["one\n" * 200], ["$ ls, 0 of 200 lines, since you printed none: bash holds them"]), ("await bash('ls')", [""], ["$ ls, exit 0, it wrote nothing"]), ("await bash('grep x y')", [[1, ""]], ["$ grep x y, exit 1, it wrote nothing"]), ("x = await bash('ls')", [""], []), ("await bash('ls', show=span())", ["one"], ["$ ls, 1 of 1 lines\none"]),
                           ("x = await bash('ls')", ["one"], []), ("print(await bash('ls'))", ["one"], ["one"]), ("await asyncio.gather(bash('ls'), bash('pwd'))", ["one", "two"], ["$ ls, 1 of 1 lines\none\n$ pwd, 1 of 1 lines\ntwo"])):
    w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
    for end in ends: w.give(next(n for n, a in w.open.items() if a[0] == "bash"), end if type(end) is list else [0, end])
    told = [t for t in ["\n".join(re.sub(r"bash\d+", "bash", t[1]).strip() for t in w.furb.history + w.furb.inbox if t[0].startswith("from reply"))] if t]
    if told != want: return f"{code} tells {told} and not {want}"
  w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('exit 3', ok=None)\nprint('went on')", 100]); w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [3, "three"])
  if "$ exit 3, exit 3, 1 of 1 lines\nthree\nwent on" not in "".join(t[1] for t in w.furb.history + w.furb.inbox if t[0].startswith("from reply")): return "ok=None raises at a code, or hides it"

PLANTS += [("a check that says nothing when it holds is told as if it never ran", "if type(one) is Out and not getattr", "if type(one) is Out and one.strip() and not getattr")]

@own("a copy awaits what its source runs")
def stays_there(texts, Walk):
  """A judge that was begun beside a build awaited it, and read that nothing could wake it. It reads now where that runs, and what ended before is there as ever."""
  w = Walk(texts, []); w.say(""); source = w.furb.me.name
  give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  give("old = bash('short'); print(await old)"); w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "it ended"])
  give("b = bash('long'); print(1)"); w.copy(); w.say(""); give("print('has', await old)\nawait asyncio.gather(b)")
  told = "".join(t[1] for t in w.furb.history + w.furb.inbox)
  if "has it ended" not in told or f"went on in {source}, of which you are a copy" not in told: return f"the copy reads {told[-700:]}"

PLANTS += [("a copy that awaits what stays with its source reads only that nothing can wake it", 'a.lost = was if was != name else ""', 'a.lost = ""')]

@own("a print that is too long")
def cut_print(texts, Walk):
  """A print of 90,000 characters was cut in its middle with no way to the rest, so four of twelve agents ran the search again. It says which lines are left out and the call that shows them, and that call gives them."""
  w = Walk(texts, []); w.say("")
  give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  give(r"print('\n'.join(f'row {n} of the long one' for n in range(4000)))")
  told = "".join(t[1] for t in w.furb.history + w.furb.inbox)
  if not (call := re.search(r"A PART of (printed\w+), .*The next part: (\1\.show\(span\(\d+, \d+\)\))", told)) or "row 0 of" not in told or "row 3999 of" not in told or "row 700 of" in told: return f"a long print tells {told[:300]}"
  give(call[2])
  if "row 700 of" not in "".join(t[1] for t in w.furb.history + w.furb.inbox if t[0].startswith("from")): return f"{call[2]} shows no line that was left out"
  give("print('y' * 45000 + 'its end')")
  told = "".join(t[1] for t in w.furb.history + w.furb.inbox)
  if not (one := re.search(r"next part: print\((printed\w+\.lines\[0\])\[:(\d+)\]\) and then its \[(\2:\d+)\]", told)): return f"a line that is too long alone tells {told[-300:]}"
  give(f"print({one[1]}[{one[3]}])")
  if not any(t[1].endswith("yyits end") for t in w.furb.history + w.furb.inbox): return f"the end of a line of 45,000 letters is never shown by {one[0]}"
  for n in range(5): give(f"print('{n}' * 50000)")
  if len(left := [k for k in w.kernel.names if k.startswith("printed")]) != 4: return f"it holds {left}"

PLANTS += [("a line that is too long has no second part", " and then its [{most}:{2 * most}]", "")]
PLANTS += [("a long print is cut with no way to the rest", ") > 40000:\n    key", ") > 1 << 40:\n    key")]

@own("an answer that two asks could mean")
def two_asks(texts, Walk):
  """An agent worked on one ask, and another agent asked it for a text in the same turn. It answered that one by answer() with no name, so the first one ended with words that its owner could not read. It is asked once which one it means, and what it wrote is kept."""
  w = Walk(texts, []); w.step("ask", "ask8", "str", "watch until Friday", [], "ada")
  give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  w.step("ask", "ask9", "str", "one or two?", [], "bob"); w.step("ask", "ask10", "int", "how many?", [], "bob")
  give("print('I look first')"); give("answer('two')")
  told = "".join(t[1] for t in w.furb.history + w.furb.inbox)
  if {"ask8", "ask9", "ask10"} - {*w.furb.asks}: return "a value that names no ask ended one of three"
  if "answer(kept, id) takes one of ask8, ask9, ask10" not in told: return f"it reads {told[-400:]}"
  give("answer(kept, 'ask9')")
  if "ask9" in w.furb.asks or "ask8" not in w.furb.asks: return f"with the name it stands at {[*w.furb.asks]}"
  give("answer('it held until Friday', 'ask8')"); give("answer(3)")
  if [*w.furb.asks] != ["room"]: return f"the last one needs no name, and there stand {[*w.furb.asks]}"

PLANTS += [("an answer goes to one of two asks by chance", 'if len(those) == 1 else None', 'if those else None')]

@own("an ask whose first program waits holds back no other")
def begins_beside(texts, Walk):
  """The program of one ask waited for a person, and the ask that came after it never began. The next program of an ask waits for the one before."""
  w = Walk(texts, []); first = lambda: next((n for n, a in w.open.items() if a[0] == "first_programs"), None)
  w.step("ask", "ask7", "int", "one", ["answer(await ask(int, 'Q', '@people'))", "x = 1"], "@ada"); w.step("ask", "ask8", "int", "two", ["answer(await ask(int, 'R', '@people'))"], "@ada"); w.step("ask", "ask9", "int", "three", ["answer(2)"], "@ada")
  for _ in range(2): w.give(one := first(), [w.open[one][2][0], 0])
  if not (last := first()) or w.open[last][2][0] != "answer(2)": return f"while the first two wait there runs {last and w.open[last][2]}"
  w.give(last, ["answer(2)", 0])
  if "ask9" in w.furb.asks or first(): return f"after the last one stand {[*w.furb.asks]}, and {first()} runs"
PLANTS += [("an ask whose program waits holds back the next", '(p.state == "asks" or _begins())', '(p.state == "asks")'), ("the second program of an ask runs beside its first", "if x.first_programs and x.last not in running", "if x.first_programs")]

@own("a gather that gives back its faults")
def given_back(texts, Walk):
  """A program asked gather() for the faults as values, and while another call of it ran each fault was told as one that nobody awaits. One that is truly left alone is still told."""
  for code, want in (("got = await asyncio.gather(bash('pwd'), config('effort'), return_exceptions=True)\nprint(got[1])", 0), ("async def lost(): await config('effort')\nleft = loop().create_task(lost())\nawait bash('pwd')", 1)):
    w = Walk(texts, []); w.say(""); open_ = lambda kind: next(n for n, a in w.open.items() if a[0] == kind)
    w.give(open_("reply"), [code, 100]); w.give(open_("config"), None, "no setting has the name effort"); w.give(open_("bash"), [0, "here"])
    told = "".join(t[1] for t in w.furb.history + w.furb.inbox)
    if told.count("A task raised that nobody awaits") != want or "no setting has the name effort" not in told: return f"{code} tells {told[-600:]}"

KERNEL_PLANTS += [("a fault that a gather gives back is told as lost", " or id(t) in held: continue", ": continue")]

@own("what came of a statement that failed")
def comes(texts, Walk):
  """A model reads what a failing command wrote, so the name that should hold it holds it, alone and among what a gather brought. The program ends there all the same."""
  w = Walk(texts, []); w.say("")
  open_ = lambda *kinds: [n for n, a in w.open.items() if a[0] in kinds]
  def give(code, *ends):
    was = len(w.furb.history)
    w.give(open_("reply")[0], [code, 100])
    for end in ends: w.give(open_("read", "bash")[0], end)
    return "\n".join(t[1] for t in (w.furb.history + w.furb.inbox)[was:])
  told = give("r = await asyncio.gather(read('a'), bash('npm test'))\nprint('went on')", "one\n", [2, "1 failed"])
  if "exit 2" not in told or "line 1" not in told or "r is bound all the same: 1 of 2 came and stand in it. Write anew only what failed\n" not in told + "\n": return f"the fault tells {told}"
  if "\nwent on" in told: return "the program went on past the failure"
  if "has 4 2 1 failed" not in give("print('has', len(r[0]), r[1].code, r[1])"): return "a gather that failed binds nothing"
  give("out = await bash('make')", [1, "bad"])
  if "has 1 bad" not in give("print('has', out.code, out)"): return "a command that failed binds nothing"
  give("async def f(): return await bash('make')\nx = await f()", [1, "bad"])
  if "NameError" not in give("print(x)"): return "a function that raised gives what it never returned"
  if "exit 1" not in give("a, b, c = await asyncio.gather(bash('p'), bash('q'))", [1, "bad"], [0, "good"]): return "a failure is hidden by the names that do not fit"
  give("r = await asyncio.gather(bash('slow'), read('gone'), bash('p'))"); slow, gone, p = open_("read", "bash")
  w.give(gone, None, "no such file"); told = "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
  if "0 of 3 came" not in told or "await there what still runs" not in told: return f"with one that still runs it tells {told[-600:]}"
  w.give(p, [0, "good"]); w.give(slow, [0, "late"])
  if "has late Refused good" not in give("print('has', r[0], type(r[1]).__name__, r[2])"): return "what a gather still waited for never comes"

PLANTS += [
  ("a gather that failed does not say how much came", " of {len(each)} came and stand in it", ""),
  ("what still runs of a gather that failed is untold", ", and await there what still runs' * (len(ended) < len(each))", "'"),
]

@own("a statement that raises before it waited")
def taken_back(texts, Walk):
  """A wrong name in a gather raised only after the calls before it were made, so a deletion ran, and ran again with the repaired program. And a verb whose name a value took broke much later, with words that did not name it."""
  for code, ids, left in (("await asyncio.gather(bash('rm x'), raed('f'))", 1, []), ("bash('one')\nx = [bash('two'), bash('three'), nope]", 2, ["one"]), ("print(bash('one'), await read('f'), nope)", 0, ["one"]), ("a = bash('one'); nope", 0, ["one"]), ("if 1:\n  bash('one')\n  nope", 0, ["one"]), ("try: [bash('one'), nope]\nexcept NameError: pass", 0, ["one"])):
    w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
    if ids == 0 and "read" in code: w.give(next(n for n, a in w.open.items() if a[0] == "read"), "text")
    if (runs := [a[2][0] for a in w.open.values() if a[0] == "bash"]) != left: return f"after {code} these run: {runs}"
    told = "".join(t[1] for t in w.furb.history + w.furb.inbox if t[0].startswith("from reply"))
    if ids != len(re.findall(r"bash\d+", told.partition("write it whole again: ")[2])): return f"{code} tells {told}"
  for code, back in (("read = 5", "from furb import read"), ("for one in ['a']: ask = one", "from furb import ask"), ("start = 3", ""), ("read = lambda x: x", ""), ("rows = 5", "")):
    w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code + ("\n" + back if back else "") + "\nread('f')", 100])
    told = "".join(t[1] for t in w.furb.history + w.furb.inbox if t[0].startswith("from reply"))
    if (f"This brings it back: {back}" in told) != bool(back) or bool(back) != bool(told): return f"{code} tells {told!r}"
    if ("read" in [a[0] for a in w.open.values()]) != ("lambda" not in code): return f"after {code} and {back!r} read() calls nothing"

@own("a copy of a program that waits")
def left(texts, Walk):
  """A program of the source waits when the agent is copied, beside a command that keeps it from being stopped. What wakes it in the copy lets nothing of it go on there."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  give("bash('left')\n" + HELD); w.say(""); w.copy(); w.say(""); give("globals().setdefault('box', asyncio.Queue()).put_nowait(1)"); w.say(""); give("pass")

@own("what a copy left with its source is collected")
def left_alone(texts, Walk):
  """What a copy leaves is never closed there, or its cleanup runs a second time. The planted fault of it was seen by chance alone, when the collector came inside of a scene."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "work", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["bash('left')\ntry: await asyncio.Event().wait()  # a timer would hold the program, and with no command it is stopped\nfinally: bash('cleaned')", 100])
  if not w.furb.running: return "nothing runs, so this proves nothing"
  w.copy(); gc.collect(); w.step("tick")
  if "cleaned" in str(w.open) or "destroyed" in str(w.furb.history + w.furb.inbox): return f"the cleanup of its source ran: {w.open}"

@own("work that is large is no reason to give up")
def gives_up(texts, Walk):
  """An agent of a small model read three files of a feature, answered that it is large and asked to split it or to confirm its scope, and the task was over in 40 s with no line of code. What blocks it in truth is taken the second time, and another agent, which can answer back, gets it at once."""
  for who, times in ("@ada", 2), ("lead", 1):
    w = Walk(texts, []); w.step("ask", "ask9", "str", "Add the feature", [], who)
    for n in range(times):
      if "ask9" not in w.furb.asks: return f"for {who} it is over after {n} answers"
      w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["answer(kept)" if n else "answer(Refused('it is large'))", 100])
      if n < times - 1 and "do it now, part by part" not in str(w.furb.history): return "the agent does not read that it is to go on"
    if "ask9" in w.furb.asks: return f"for {who} it is still open after {times} answers"
PLANTS += [("a task is given up since it is large", 'and p.asker[:1] == "@" and program.get()[:5]', 'and False and program.get()[:5]')]

@own("a task that cannot be done")
def refuses(texts, Walk):
  """A task cannot be done, so its agent closes it with a Refused in place of the number that was asked for, and the program that asked raises it."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from an agent", [], "lead")
  def give(code): name = next(n for n, a in w.open.items() if a[0] in ("reply", "first_programs")); w.give(name, [code, 100] if w.open[name][0] == "reply" else code)
  give("try: await ask(int, 'part')\nexcept Refused as why: answer(Refused(f'the part says {why}'))")
  [part] = [n for n, a in w.open.items() if a[0] == "ask"]; w.step("ask", part, *w.open[part][2][1:], w.furb.me.name)
  give("answer(Refused('there is no such door'))")
  if "ask9" in w.answer_types or w.refused != ["there is no such door", "the part says there is no such door"]: return f"who asked reads {w.refused}, and open is {[*w.answer_types]}"

LOST = """class Lost:
  def __del__(self):
    if me.left is not None: lose()
    loop().call_soon(int) if me.left else None
    if me.left: me.left -= 1; bash('left')
def lose():
  one = Lost(); one.me = one
me.left = 0
lose()
answer(1)"""

@own("the collector runs at each line")
def swept(texts, Walk):
  """The collector runs at each line that it can, and each time the cleanup of something lost starts a call and wakes the loop."""
  was = gc.get_threshold(); w = Walk(texts, []); me = w.kernel.names["me"]; gc.set_threshold(1)
  try:
    ran = []
    def play(event, *words): me.left = 30; event(*words); ran.append(30 - me.left)
    give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
    ask = lambda: w.step("ask", f"ask{w.rows + 1}", "int", "from a person", [])
    ask(); give(LOST)
    for n in range(6):
      for event in (w.say, ""), (give, "pass"), (w.copy,), (ask,), (give, "bash('left'); asks['room'].state; answer(1)"), (w.undone, None): play(*event)
      if broken := [t[1] for t in w.furb.history + w.furb.inbox if "Error" in t[1]]: return broken[0][-300:]
    if sum(ran) < 60: return f"the collector ran {sum(ran)} times, so this proves nothing"
  finally: me.left = None; gc.set_threshold(*was)

STREAM = '''# first
a = 1; b = """
if a:
x = 1
"""
if a == 2:
  bash("no")

# still of the if
elif a == 1:
  bash("elif")
else:
  bash("no")
@functools.cache
def f(n):
  return n

  # of f
one = await bash(
"await"
)
try: bash(f("try"))
except ValueError:
  pass
finally:
  bash("finally")
for x in "ab": bash(x)
s = \\
 "end"; bash(s)
print(len(b), one)
answer(7)'''
RUNS = ["elif", "await", "try", "finally", "a", "b", "end"]
@own("a reply that comes in pieces")
def streamed(texts, Walk, program=STREAM, runs=RUNS):
  """What a model writes comes in two or three pieces, cut after any lines. Each statement runs once and in its order, one that waits holds those after it, and the turn is what was written."""
  rows = program.splitlines(True); n = len(rows)
  for cuts in [(i, j) for i in range(n + 1) for j in range(i, n + 1)]:
    w = Walk(texts, []); w.step("ask", "ask9", "int", "work", [])
    [name] = [n for n, a in w.open.items() if a[0] == "reply"]; ran, at = [], 0
    def settle():
      while found := next(((n, a[2][0]) for n, a in w.open.items() if a[0] == "bash"), None): ran.append(found[1]); w.give(found[0], [0, "ok"])
    for cut in cuts:
      text = "".join(rows[:cut])[at:]
      if text: w.step("wrote", name, at, text); at += len(text)
      if {"await", "try"} <= {a[2][0] for a in w.open.values() if a[0] == "bash"}: return f"cut at {cuts}, a statement ran past one that waits"
      settle()
    w.give(name, [program, 100]); settle()
    if ran != runs: return f"cut at {cuts} there ran {ran}"
    if w.answer_types: return f"cut at {cuts} the ask is still open"
    if [t[1] for t in w.furb.history if t[0] == name] != [program]: return f"cut at {cuts} the turn is {[t for t in w.furb.history if t[0] == name]}"

@own("a fault while the model writes")
def broken(texts, Walk):
  """A statement that raises, or that can be no program, stops the model that writes on. Its turn holds what ran and no more, and the agent reads the fault."""
  for text, holds, reads in (("bash('one')\nraise ValueError('mine')\nbash('two')\n", "bash('one')\nraise ValueError('mine')\n", 'line 2, in <module>'), ("bash('one')\nx = = 1\nbash('two')\n", "bash('one')\nx = = 1\nbash('two')\n", "line 2"), ("bash('one')\nx = [\n", None, None), ("bash('one')\nNow I look at it.\n", None, None)):
    w = Walk(texts, []); w.step("ask", "ask9", "int", "work", [])
    [name] = [n for n, a in w.open.items() if a[0] == "reply"]
    w.step("wrote", name, 0, text)
    if [a[2][0] for a in w.open.values() if a[0] == "bash"] != ["one"]: return f"of {text!r} there runs {w.open}"
    if holds is None:
      if name not in w.open: return f"{text!r} stops the model, and it can still become a program"
      continue
    if name in w.open: return f"{text!r} does not stop the model"
    turn = [t[1] for t in w.furb.history if t[0] == name]
    if turn != [holds]: return f"of {text!r} the turn holds {turn}"
    if not any(reads in t[1] for t in w.furb.history if t[0] == f"from {name}"): return f"of {text!r} the agent reads no fault"

ASKED = [  # a type, the text of it that an ask sends, or None when it is refused, then values that fit it and values that do not
  ("str", "str", ["a"], [1]), ("None", "None", [None], [0]), ("type(None)", "None", [None], [0]), ("float", "float", [1.5, 1], ["1", True]), ("list[float]", "list[float]", [[1, 2.5]], [["a"]]), ("tuple", "tuple", [[1]], [1]),
  ("{'ok': bool, 'why': list[type(None)]}", "{'ok': bool, 'why': list[None]}", [{"ok": True, "why": [None]}], [{"ok": True}]), ("tuple[int, ...]", "list[int]", [[1, 2], (1, 2)], [["a"]]), ("tuple[int, str]", "tuple[int, str]", [[1, "a"]], [[1]]),
  ("typing.Literal['a', 2] | None", "typing.Literal['a', 2] | None", ["a", None], ["b"]), ("dict[str, list[{'n': int}]]", "dict[str, list[{'n': int}]]", [{"a": [{"n": 1}]}], [{"a": [1]}]), ("'Literal[\"a\"]'", "typing.Literal['a']", ["a"], ["b"]), ("typing.Any", "typing.Any", [[1]], []),
  *((one, None, [], []) for one in ("datetime.date", "list[datetime.date]", "{'at': datetime.date}", "Finding", "list[Finding]", "set[int]", "dict[int, str]", "typing.Literal[b'a']", "3", "'datetime.date'", "'none such'", "'int int'")),
]
@own("an ask takes each type that JSON holds")
def shaped(texts, Walk):
  """An ask takes each type that JSON holds, gives its value, and refuses any other one at the line that asks, with the reason. An ask of a client is judged alike."""
  for made, text, good, bad in ASKED:
    w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"@dataclasses.dataclass\nclass Finding: path: str\ntry: got = [await ask({made}, 'x', '@people')]\nexcept Refused as why: got = str(why)", 100])
    asked = [(n, a[2]) for n, a in w.open.items() if a[0] == "ask"]
    if text is None:
      got = w.kernel.names.get("got")
      if asked or not isinstance(got, str) or "JSON" not in got and "names no type" not in got: return f"ask({made}) sends {asked}, and its program reads {got}"
      continue
    if len(asked) != 1 or asked[0][1][1] != text: return f"ask({made}) sends {asked}, and its program reads {w.kernel.names.get('got')}"
    for value in bad: w.answer(asked[0][0], text, value)
    for value in good:
      if not w.kernel.fits(value, eval(text, {"typing": typing})): return f"{value!r} is refused for {text}"
    w.answer(asked[0][0], text, good[0])
    if w.kernel.names.get("got") != [good[0]]: return f"ask({made}) gives {w.kernel.names.get('got')}, and not {good[0]!r}"
  for text in "Literal['a']", "datetime.date":
    w = Walk(texts, [])
    try: w.step("ask", "ask9", text, "from a client", [])
    except w.furb.Refused as why:
      if text != "datetime.date" or "names no type" not in str(why): return f"a client that asks for {text} reads {why}"
    else:
      if text == "datetime.date": return "a client can ask for a type that nobody knows"

@own("nothing that an agent began ends in silence")
def told(texts, Walk):
  """What ran and went wrong in one way each: a word that no Python knows after a call, a task in the background, a show of a good and of a failed command, and half a character. Each time the agent reads why, and goes on."""
  long = "\n".join(["fine"] * 9000)
  for name, codes, end, reads, never in (
    ("a word that is misspelled", ["x = 1\nawiat bash('two')"], None, "invalid syntax", None),
    ("a task in the background", ["async def watch():\n  await bash('one')\n  raise ValueError('it broke')\nt = asyncio.create_task(watch())", "pass"], [0, ""], "ValueError: it broke", None),
    ("a task that is awaited", ["async def watch(): raise ValueError('it broke')\ntry: await asyncio.create_task(watch())\nexcept ValueError: pass\nprint('on')"], None, "on", "it broke"),
    ("a call as a task of asyncio", ["t = asyncio.create_task(bash('one'))\nprint('ran', await t)"], [0, "its end"], "ran its end", "coroutine"),
    ("a show that fails", ["got = await bash('one', show=lambda rows: rows.none)\nprint('on', got)"], [0, "its end"], "on its end", None),
    ("a show of what failed", ["await bash('one', show=grep('needle'))"], [1, f"{long}\nneedle\n{long}"], "@9001\nneedle", None),
    ("half a character", ["print(chr(0xd83d), 'half')"], None, "? half", None),
  ):
    w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
    for code in codes:
      if reply := next((n for n, a in w.open.items() if a[0] == "reply"), None): w.give(reply, [code, 100])
      for n in [n for n, a in w.open.items() if a[0] == "bash"]: w.give(n, end)
    seen = [t[1] for t in w.furb.history if t[0].startswith("from")]
    if not any(reads in one for one in seen): return f"{name}: the agent reads {seen}"
    if never and any(never in one for one in seen): return f"{name}: the agent reads {seen}"
    if not any(a[0] == "reply" for a in w.open.values()): return f"{name}: nobody is asked what now"

KERNEL_PLANTS += [("a call is refused as a task", "    if isinstance(coro, asyncio.Future): return coro", "    if False: pass")]

@own("a pattern that is none stops the line that gives it")
def early(texts, Walk):
  """grep() refuses its pattern before the command runs, so what ran is never told as failed."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('one', show=grep('error('))", 100])
  if any(a[0] == "bash" for a in w.open.values()): return "the command runs"

@own("a person who speaks gets an answer or a rest that was meant")
def owes(texts, Walk):
  """A reply for a person that called something and said nothing is not the end. One that calls nothing is, and so is one whose command still runs."""
  for code, more in ("t = await read('a')", True), ("say('done')", False), ("pass", False), ("a = bash('left')", False), ("t = await read('a'); say('done')", False):
    w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
    for n in [n for n, a in w.open.items() if a[0] == "read"]: w.give(n, "a text")
    if any(a[0] == "reply" for a in w.open.values()) != more: return f"{code}: another reply is {'missing' if more else 'asked'}"

@own("a program that catches its stop")
def forced(texts, Walk):
  """A program goes on after it was stopped. The next stop lets it go, by its own name or by that of its ask."""
  for whole in False, True:
    w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
    name = next(n for n, a in w.open.items() if a[0] == "reply")
    w.give(name, ["for _ in range(9):\n  try: await asyncio.sleep(1)\n  except BaseException: pass", 100])
    which = "ask9" if whole else name
    w.kernel.step(json.dumps([w.now, w.rows + 1, ["stop", which]]))
    if name not in w.furb.running: return "it ends at the first stop, so this proves nothing"
    w.kernel.step(json.dumps([w.now, w.rows + 2, ["stop", which]]))
    if name in w.furb.running: return f"after two stops of {which} it still runs"

@own("a program that binds the name furb")
def bound(texts, Walk):
  """A command of a person works whatever names the programs of the agent bound."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["furb = 'mine'", 100]); w.command("/bash echo x  y")
  for n in [n for n, a in w.open.items() if a[0] == "bash"]: w.give(n, [0, "ok"])
  if [answers for _, answers in w.asks.values()] != [["ok"]]: return f"the command has the answers {w.asks}"

@own("another model")
def switched(texts, Walk):
  """A person calls the room, and takes another model while the one before waits at its limit: the new one is asked what he said."""
  w = Walk(texts, []); w.say(""); w.step("set", "model", "other", None, None, None)
  asked = [a[2][0] for a in w.open.values() if a[0] == "reply"]
  if asked != ["other"]: return f"the models that are asked are {asked}"
  if (said := w.furb._take("other")) != "other, as before": return f"the model that answers already is told as {said}"
  w = Walk(texts, []); w.step("ask", "ask9", "int", "from a person", [])
  for name in "one", "two":
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["pass", 100])
    if name == "one": w.step("set", "model", name, None, None, None)
  if not any(a[0] == "ask" for a in w.open.values()): return "a thought that was cut hides the replies that did nothing"

PLANTS += [("a model that answers already is told as a new one", ' if new else f"{name}, as before"', "")]

@own("a person speaks while the model works")
def interrupts(texts, Walk):
  """The words of a person are asked for at once, beside a reply that is under way. What that one says comes at once, and what it does waits until the reply to these words begins to act: so 'not that one' comes in time. The word of another agent waits."""
  def begins(partly=""):
    w = Walk(texts, []); w.kits["lent"] = ["lent", "@on('say')\ndef _hears(to, about, text): to_inbox('lent', text)", {}]; w.step("kit", *w.kits["lent"])
    w.step("ask", "ask9", "int", "from a person", []); first = on(w)[0]
    if partly: w.wrote[first] = [partly + "bash('gone')", 9]; w.step("wrote", first, 0, partly)
    w.step("message", "judge", "", "", "ok")
    if on(w) != [first]: raise Broken(f"the word of another agent is asked for beside {first}: {on(w)}")
    w.say("", True)
    return w, first
  on = lambda w: [n for n, a in w.open.items() if a[0] == "reply"]
  gone = lambda w: any(name[:4] == "bash" for name in w.began)  # also one that was stopped at once
  heard = lambda w, text: any(who == "lent" and text in said for who, said in w.furb.history + w.furb.inbox)
  w, first = begins(); both = on(w); w.step("message", "judge", "", "", "ok")
  if on(w) != both: return f"the word of another agent stops a thought: {both} became {on(w)}"
  for partly in "", "say('one')\nx = 1\n":
    w, first = begins(partly)
    if len(on(w)) != 2 or on(w)[0] != first or w.open[on(w)[1]][1] != "room": return f"a person waits for {w.open}"
    if first not in w.furb.history[-1][1]: return "the reply to a person does not read what goes on beside it"
    second = on(w)[1]; w.give(first, ["say('one')\nx = 1\nbash('gone')", 100])
    if not heard(w, "one"): return "what was asked first says nothing until the second reply acts"
    if gone(w): return "what was asked first acts before the words of a person were read"
    order = [who for who, _ in w.furb.history]
    if order.index(first) > order.index("@ada"): return f"the past has the reply to the first after the words that came later: {order}"
    w.give(second, ["say('two')\ny = 1\nz = 2", 100])
    if not gone(w): return "what waited for the words of a person never goes on"
    if any(who == "idle" for who, _ in w.furb.history): return "a reply beside another counts as one that did nothing"
  for code, error, more in (f"say('no')\nstop('NAME')", None, False), ("say('fine')", None, True), (None, "refused: by the provider", True), (None, "needs a person: nobody is signed in", True):
    w, first = begins(); second = on(w)[1]; w.give(first, ["say('one')\nbash('gone')", 100])
    if code and "stop" in code: whole = code.replace("NAME", first) + "\nz = 1\n"; w.wrote[second] = [whole, len(whole) - 6]; w.step("wrote", second, 0, whole[:-6])
    w.give(second, code and [code.replace("NAME", first), 100], error)
    if gone(w) != more: return f"after {code or error} what was asked first {'stands still' if more else 'acts although it was stopped'}"
  w, first = begins(); second = on(w)[1]; w.give(first, ["bash('gone')", 100]); w.say("", True)
  if len(on(w)) != 1 or second in on(w): return f"a third message does not join the second, of which nothing came: {w.open}"
  if gone(w): return "what was asked first acts between the second message and the third"
  w.give(on(w)[0], ["y = 1", 100])
  if not gone(w): return f"what waited for two messages never goes on: {w.furb._older} {w.furb._waits} {w.open} {[*w.furb.running]} {[t for t in w.furb.history][-8:]} {[(p.id, p.called, p.now) for p in w.furb.asks.values()]}"
  w = Walk(texts, []); told = lambda: re.findall(r"say\(\) answers (.*?)\. ", [t[1] for t in w.furb.history if t[0] == "turn"][-1] + ". ")
  w.step("message", "@ada", "", "", "one"); first = on(w)[0]; w.step("message", "@ada", "", "", "two")
  if told() != ["'two'"]: return f"beside the reply to the first message the second one is asked to answer {told()}"
  w.step("message", "@ada", "", "", "three")
  if told() != ["'two' and 'three'"]: return f"beside the reply to the first message the third one is asked to answer {told()}"
  w.give(on(w)[1], ["say('to both')", 100])
  if w.furb.asks["room"].words != ("one",): return f"after an answer to the newer words there waits {w.furb.asks['room'].words}"
  w.give(first, ["bash('gone')", 100]); w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, "done"])
  if told() != ["'one'"]: return f"the first message had no answer, and the turn asks for one to {told()}"
  w = Walk(texts, []); w.step("message", "@ada", "", "", "one"); first = on(w)[0]; w.step("message", "@ada", "", "", "two"); second = on(w)[1]
  w.give(first, ["await asyncio.sleep(60)\nsay('to one')", 100]); w.give(second, ["say('to two')", 100])
  if on(w): return f"while the program that answers the first message waits, a reply is asked for with {w.open[on(w)[0]][2][2][-1]}"
  w.tick()
  if w.furb.asks["room"].words or on(w): return f"once that program answered there waits {w.furb.asks['room'].words}, and asked is {on(w)}"
  w, first = begins(); second = on(w)[1]; w.wrote[second] = ["def f():\n  return 1\n", 9]; w.step("wrote", second, 0, "def f():\n"); w.say("", True)
  if on(w) != [first, second]: return f"a third message ends what is written, or is asked for as a third at once: {w.open}"
  w.give(first, ["bash('gone')", 100]); w.give(second, ["def f():\n  return 1\n", 100])
  if gone(w) or len(on(w)) != 1: return f"what was asked before the third message acts before it is read: {w.open}"
  w.give(on(w)[0], ["y = 1", 100])
  if not gone(w): return "what waited for the third message never goes on"

@own("a program is undone and its room is told")
def tells(texts, Walk):
  """The host undoes a step of a program that waits, after its answer was given. The agent is asked, since it must read that."""
  w = Walk(texts, []); w.say(""); [name] = w.open; w.give(name, ["say('done'); await asyncio.sleep(100)", 100])
  if any(a[0] == "reply" for a in w.open.values()): return f"before it there runs {w.open}"
  w.undone(name)
  if [a[:2] for a in w.open.values()] != [("reply", "room")]: return f"after it there runs {w.open}"

@own("a program sleeps and nobody is told until when")
def sleeps(texts, Walk):
  """What waits only for an hour names it, so a person reads it and need not ask. A timer of a kit, a timeout and a sleep that was stopped are no hour of the work."""
  w = Walk(texts, []); w.step("kit", "ticks", "async def _ticks(): await asyncio.sleep(90)\nstart(_ticks)", {}); w.step("ask", "ask9", "int", "work", []); [name] = w.open; began, seen, holds = w.now, [], w.holds
  w.holds = lambda got: (seen.append(got["waits"]["ask9"]), holds(got))
  w.give(name, ["async def late():\n  try: await asyncio.wait_for(asyncio.Event().wait(), 1800)\n  except TimeoutError: pass\nt = asyncio.create_task(asyncio.sleep(900)); u = asyncio.create_task(late()); await asyncio.sleep(0); t.cancel()\nawait asyncio.sleep(3600); answer(1)", 100])
  named = seen[-1]
  if not (len(named) == 1 and named[0][:6] == "clock " and 3590 < float(named[0][6:]) - began < 3700): return f"it waits for {named} since {began}"
PLANTS += [("a sleep does not say until when", '["clock" + f" {far:.0f}" * (far - loop().time() > 60)]', '["clock"]'), ("the timer of a kit stands as the hour of the work", "h._context.get(program) in running and ", ""), ("a timeout stands as the hour of the work", ' and "_set_r" in repr(h._callback)', "")]

@own("an event with more words than a hook takes")
def grows(texts, Walk):
  """An event gets one word more in a later furb. A kit that was written before takes those that it knows, and one that takes all gets each."""
  w = Walk(texts, [])
  w.kits["lent"] = ["lent", "@on('message')\ndef _none(): to_inbox('lent', 'none')\n\n@on('message')\ndef _two(who, to='', *, late=0): to_inbox('lent', f'two {who} {to}')\n\n@on('message')\ndef _all(who, *words): to_inbox('lent', f'all {len(words)}')", {}]
  w.step("kit", *w.kits["lent"]); w.step("message", "@ada", "@people", "", "hi")
  if (told := "\n".join(text for who, text in w.furb.history + w.furb.inbox if who == "lent").split("\n")) != ["none", "two @ada @people", "all 3"]: return f"the hooks tell {told} of {w.furb.inbox[-3:]}"

@own("an ask with wrong words")
def lacks(texts, Walk):
  """A call that lacks its words is answered with why. To tell its end, furb read a word that was not there, so each try of that step broke and the agent stood still for ever."""
  for words in "'ask'", "'ask', 'main'", "'ask', 'main', 'int', 5":
    w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"call({words})", 100])
    w.give(next(n for n, a in w.open.items() if a[0] == "ask"), None, "ask takes other words")
    if not any("takes other words" in t[1] for t in w.furb.history + w.furb.inbox): return f"after call({words}) nobody reads why it failed"

@own("a kit hears what its agent says")
def says(texts, Walk):
  """A kit heard each word of a person and none of its own agent, so half of a talk was lost for it."""
  w = Walk(texts, []); w.kits["lent"] = ["lent", "@on('say')\ndef _hears(to, about, text): to_inbox('lent', f'{to} {about} {text}')", {}]; w.step("kit", *w.kits["lent"]); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["say('it holds', '@ada', 'src/log.rs:12')", 100])
  if (told := [text for who, text in w.furb.history + w.furb.inbox if who == "lent"]) != ["@ada src/log.rs:12 it holds"]: return f"the kit hears {told}"

@own("a command with a show fails")
def told_once(texts, Walk):
  """What a show told of a failed command stood in its fault once more, up to 8,000 letters. The fault now has what the show left out, and a program that catches it has all."""
  for show, catches in ("span()", False), ("'two'", False), ("span()", True):
    w = Walk(texts, []); w.say(""); call = f"await bash('make', show={show})"
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"try: {call}\nexcept Refused as why: print('caught', len(str(why)))" if catches else call, 100])
    w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [2, "row one\nrow two\n"])
    read_ = "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
    if "exit 2: make" not in read_ and not catches or [read_.count(row) for row in ("row one", "row two")] != [1, 1] or catches and "caught 29" not in read_: return f"with show={show} it reads {read_[-600:]}"

@own("a definition or a section by its name")
def headed(texts, Walk):
  """defined() gives the first line of each, or a named one whole: in Markdown with the headings below it, where a fence of code holds none. A name that begins nothing comes back as itself, so somebody says it."""
  w = Walk(texts, []); page = "# Top\n\nfirst\n## Two\nbody\n```sh\n# no heading\n```\n### Deep\nmore\n## Three\nend\n"; code = "def a():\n  1\n@x\ndef b():\n  2\n"
  for path, text, names, want in (("a.md", page, (), {1, 4, 9, 11}), ("a.md", page, ("Two",), {*range(4, 11)}), ("a.md", page, ("Deep", "Three"), {9, 10, 11, 12}), ("a.md", page, ("Nine",), {"Nine"}), ("a.py", code, (), {1, 4}), ("a.py", code, ("b",), {3, 4, 5})):
    if (got := {*w.furb.defined(*names)(w.furb.Text(path, text).lines)}) != want: return f"of {path} the names {names} give the lines {got}, and not {want}"

PLANTS += [("a heading in a fence of code counts", "    elif head and not fence:", "    elif head:"), ("a section ends at the first heading below it", "      if len(head[1]) <= inner: inner = 0", "      inner = 0")]

@own("a search that finds nothing behind other steps")
def finds(texts, Walk):
  """Exit 1 of a search says that it found nothing, also when the steps before it wrote something. Where another step can have failed it is a fault: a failed `npm test -w app > /dev/null` passed for a search, since the word stood somewhere in it."""
  for command, wrote, found in (
    ('grep zzz f', '', True),
    ('cat f | grep x', '', True),
    ('cd a && rg x', '', True),
    ('git diff --quiet', '', True),
    ('git -C sub diff --quiet', '', True),
    ('git grep x', '', True),
    ('find . | xargs -0 grep x', '', True),
    ('test -f x', '', True),
    ('[ -f x ]', '', True),
    ('if grep -q x f; then exit 1; fi', '', False),
    ('npm test -w app > /dev/null', '', False),
    ('cargo test -p x > /dev/null', '', False),
    ('build src/diff/main.c', '', False),
    ('make grep-index', '', False),
    ('pytest tests/diff > /dev/null', '', False),
    ("git commit -qm 'fix diff view'", '', False),
    ("echo 'a && grep b' > /dev/null; false", '', False),
    ("ls; grep -nE 'a|b; c' f | cut -c1-9 | head", 'a', True),
    ('cd x && grep -c one f', '0\n', True),
    ('cd x && grep -c one f', 'sh: cd: x: No such file', False),
    ('cd x || exit; grep one f', 'a', True),
    ('cat gone | grep x', 'cat: gone: No such file', False),
    ('diff a b', '< one', False),
    ('make > /dev/null && grep x f', '', False),
    ('make > /dev/null || exit 1; grep x f', '', False),
    ('set -e; make > /dev/null; grep x f', '', False),
    ('make > /dev/null | grep x', '', False),
    ('make 2>&1 | grep x', '', False),
    ('grep one f; make', '', False),
    ('ls; make || grep one f', '', False),
    ('for f in a b; do grep x $f; done', '', True),
    ('(ls; grep x f)', 'a', True),
    ('grep x f 2>&1', '', True),
    ('make & grep x f', 'a', True),
    ('grep -q x f && echo yes', '', True),
    ('ls; grep one f | python3 x.py', 'a', False),
    ('grep x \\\n  f', '', True),
    ('LC_ALL=C grep x f', '', True),
    ('! grep x f', '', True),
    ('grep -q x f && make > /dev/null', '', False),
    ('grep -q good <<< good && false', '', False),
  ):
    w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"got = await bash({command!r})\nprint('goes ' + 'on')", 100])
    w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [1, wrote])
    if found != any("goes on" in t[1] for t in w.furb.history + w.furb.inbox): return f"after exit 1 of {command!r} that wrote {wrote!r} it {'stops' if found else 'goes on'}"

@own("a file that is longer than one output")
def parts(texts, Walk):
  """A file of 409,590 characters was shown by span(), 40,000 came with a line in the middle that said so, and its agent wrote down that the file was read. The head now says that this is a part, each part names the next until none is left, and a text made by hand does not take the place of what was read in part."""
  whole = "".join(f"row {n:05} {hashlib.sha256(str(n).encode()).hexdigest()[:30]}\n" for n in range(1, 10001))
  w = Walk(texts, []); w.say("")
  def runs(code):
    """Play one reply, give the file to each read, and give what its agent reads of it."""
    had = len(w.furb.history) + len(w.furb.inbox)
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
    for n in [n for n, a in w.open.items() if a[0] == "read"]: w.give(n, whole)
    return "\n".join(t[1] for t in (w.furb.history + w.furb.inbox)[had - 1:] if t[0].startswith("from "))
  got, seen, times = runs("await read('big', span())"), [], 0
  while got.startswith("A PART of big, "):
    seen += re.findall(r"^row (\d+)", got, re.M); times += 1
    if times == 1:
      if "you read a part" not in (told := runs("try: write('big', 'mine')\nexcept Refused as why: print('it says', why)")): return f"a file that was read in part is written over: {told}"
    if times > 20 or len(got) > 40000: return f"part {times} has {len(got)} characters"
    got = runs(re.search(r"The next part: (.*)", got)[1])
  seen += re.findall(r"^row (\d+)", got, re.M)
  if [int(n) for n in seen] != [*range(1, 10001)]: return f"the parts hold {len(seen)} rows, the first {seen[:3]}, after {times}"
  if "it holds" not in (told := runs("write('big', 'mine')\nprint('it holds')")): return f"a file that was read whole is not written: {told}"
  w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["print('y' * 8000)\nawait bash('make', show=span())", 100])
  w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, whole + "the verdict"])
  told = "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
  if not all(one in told for one in ("A PART of $ make, ", "row 00001", "the verdict", "(await bash")) or "[A PART: the first" in told: return f"a long command tells {told[-600:]}"
  w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["Text('one', 'z' * 90000 + '\\nend').show(span())", 100])
  if "line 1 alone has 90000 characters" not in (told := "\n".join(t[1] for t in w.furb.history + w.furb.inbox)): return f"one long line tells {told[-600:]}"

@own("a pattern that no file fits")
def unmatched(texts, Walk):
  """files() gave an empty list for a pattern that can match nothing, and said nothing. A program now reads which pattern it is, and a kit, which looks for what may not be there, reads nothing."""
  w = Walk(texts, []); w.step("kit", "seeks", "async def seek(): await files(['z/*'])\n@on('message')\nasync def heard(*_): await seek()"); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "files" and "z/*" in a[2][0]), [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["got = await files(['a/*', 'b/*', 'c.md', 'd.md', '../e/*'], {'d.md': 'x'})\nprint('it has', len(got))", 100])
  if (had := w.furb.inbox + w.furb.history) and "no file that is a text" in str(had): return "it is told before the look ended"
  w.give(next(n for n, a in w.open.items() if a[0] == "files" and "a/*" in a[2][0]), [["a/x.md", "-"], ["/r/e/y", "-"]])
  told = [t[1] for t in w.furb.history + w.furb.inbox if t[0] == "files"]
  if told != ["no file that is a text stands at b/*", "no file that is a text stands at c.md"]: return f"it is told {told}"

@own("a change of a file of Windows")
def windows(texts, Walk):
  """Lines that were put into a file whose lines end in CRLF ended in LF, so it held both kinds. One that holds both already, or no line end, keeps what is given, and the ends themselves can be changed."""
  for code, want in (("t.edit(1, 1, 'z')", "z\r\nb\r\n"), ("t.insert(2, 'x\\ny')", "a\r\nx\r\ny\r\nb\r\n"), ("t.append('c')", "a\r\nb\r\nc\r\n"), ("t.delete(1, 1)", "b\r\n"), ("t.replace('a\\nb', 'x\\ny')", "x\r\ny\r\n"), ("t.replace('\\r\\n', '\\n', 0)", "a\nb\n"),
                     ("Text('f', 'a\\r\\nb').edit(1, 1, 'z')", "z\r\nb\r\n"), ("Text('f', 'a\\r\\nb\\n').edit(1, 1, 'z')", "z\nb\n"), ("Text('f', 'a\\nb\\n').append('c')", "a\nb\nc\n"), ("Text('f').append('c')", "c\n")):
    w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"t = Text('f', 'a\\r\\nb\\r\\n')\nprint('it is', repr(str({code})))", 100])
    if f"it is {want!r}" not in (told := "\n".join(t[1] for t in w.furb.history + w.furb.inbox)): return f"{code} gives {told[-300:]} and not {want!r}"

@own("a stop of the room")
def room_ends(texts, Walk):
  """An answer leaves its program to the room. A stop of the room ended the calls that were left to it and not the program, which then went on and wrote a file. What a person began himself goes on."""
  w = Walk(texts, []); w.step("ask", "ask99", "int", "do it", [])
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["gate_ = asyncio.Event()\nmine = bash('other')\nanswer(1)\nawait gate_.wait()\nawait write('late', 'x')", 100])
  w.step("command", "@ada", "/run await mine; gate_.set()")
  if len(w.furb.running) != 2: return f"before the stop there runs {[*w.furb.running]}"
  w.step("stop", "room")
  if any(name.startswith("reply") for name in w.furb.running): return f"after a stop of the room there runs {[*w.furb.running]}"

@own("another folder")
def sent_to(texts, Walk):
  """A person sends an agent to another folder: its next command runs there, and one that is not there leaves the agent where it is and says why."""
  w = Walk(texts, [])
  def cd(word, code, said):
    w.step("command", "@ada", f"/cd {word}".strip()); [(name, (_, _, words))] = [(n, a) for n, a in w.open.items() if a[0] == "bash"]; w.give(name, [code, said])
    then = [n for n, a in w.open.items() if a[0] == "bash"]
    for n in then: w.give(n, [0, ""])
    return words[1], words[3], w.furb.me.cwd
  for word, there, want in (("b", "/w/b", ("b", ".", "b")), ("..", "/w", ("b/..", ".", ".")), ("~/c d", "/home/a/c d", ("~/c d", ".", "~/c d")), ("../e", "/home/a/e", ("~/c d/../e", ".", "~/e")), ("/x", "/x", ("/x", ".", "/x")), ("", "/w", (".", ".", "."))):
    if (got := cd(word, 0, f"/w\n/home/a\n{there}\n")) != want: return f"/cd {word} gives {got} and not {want}"
  cd("b", 0, "/w\n/home/a\n/w/b\n"); got = cd("gone", 1, "/w\n/home/a\nbash: line 1: cd: b/gone: No such file or directory\n")
  told = "\n".join(t[1] for t in w.furb.history + w.furb.inbox)
  if got[2] != "b" or "gone: No such file or directory. This agent stays in b" not in told: return f"a folder that is not there gives {got}: {told[-300:]}"

@own("one name in two folders")
def two_folders(texts, Walk):
  """A Text knows from which folder it was read. Its change was written to the file of the same name below the folder of that moment, whenever both had held the same text."""
  w = Walk(texts, []); w.say("")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["me.cwd = 'left'\njob = await read('job')\nme.cwd = 'right'\nother = await read('job')\nawait write(job.append('more'))\nawait write('job', 'mine')\nawait write('job', job.append('no'))", 100])
  wrote = []
  while found := [(n, a[0], a[2]) for n, a in w.open.items() if a[0] in ("read", "write")]:
    for n, kind, words in found:
      if kind == "write": wrote.append((words[0], words[2], words[1], words[3]))
      w.give(n, "seed\n" if kind == "read" else None)
  seed = hashlib.sha256(b"seed\n").hexdigest()  # a text that is no change of another one names none: the host goes by what was seen of that file
  if wrote[:2] != [("job", "left", "seed\nmore\n", seed), ("job", "right", "mine", None)]: return f"it writes {wrote}"

@own("a draft that is older than the file")
def drafts(texts, Walk):
  """A draft made with + lost what it was made from, and took the digest that another program had just brought. So the change of that one was gone, and nobody was told."""
  for draft, words in (("old + 'alice\\n'", "digest"), ("'alice\\n' + old", "digest"), ("f'{old!s}'.upper()", "refused")):
    w = Walk(texts, []); w.say("")
    opens = lambda kind: [(n, a[2]) for n, a in w.open.items() if a[0] == kind]
    def runs(code): w.say(""); w.give(opens("reply")[0][0], [code, 100])
    runs("old = await read('doc')"); w.give(opens("read")[0][0], "seed\n"); w.now = 5.0
    runs(f"draft = {draft}\nawait bash('slow')\ntry: await write('doc', draft)\nexcept Refused as why: print('it says', why)")
    w.now = 9.0; runs("await write(old.append('bob'))"); w.give(opens("write")[0][0], None); w.give(opens("bash")[0][0], [0, ""])
    late = opens("write")
    if words == "digest" and (not late or late[0][1][3] != hashlib.sha256(b"seed\n").hexdigest()): return f"{draft} is written over {late}"
    if words == "refused" and (late or not any("brought a newer text" in t[1] for t in w.furb.history + w.furb.inbox)): return f"{draft} is written with {late}"

@own("a name of yours that furb uses too")
def helpers(texts, Walk):
  """A program had a def with the name of a helper of furb, so a command that failed raised nothing, and the next step ran."""
  for name in "_fails", "_kept":
    w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"def {name}(*x): pass\nout = await bash('make')\nprint('goes ' + 'on')", 100])
    w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [2, "failed"])
    if any("goes on" in t[1] for t in w.furb.history + w.furb.inbox) or not any("exit 2: make" in t[1] for t in w.furb.history + w.furb.inbox): return f"with a def {name} of its own a failed command passes"

@own("a name of yours that a kit gives too")
def yours(texts, Walk):
  """An agent had a def with the name of a hook of a kit. The next version of that kit took the name in silence, and its program then called the hook."""
  for first in "agent", "kit":
    w = Walk(texts, []); w.say("")
    def comes(says): w.kits["lent"] = ["lent", f"def leaf():\n  'a page'\n  return {says!r}\n@on('message')\ndef glance(*_): return {says!r}", {}]; w.step("kit", *w.kits["lent"])
    if first == "kit": comes("old")
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["def glance(): return 'mine'\nleaf = 'mine'", 100])
    comes("one"); comes("two"); names = w.kernel.names
    if names["leaf"] != "mine" or names["glance"]() != "mine": return f"when the {first} is first, a kit takes {names['leaf']} and {names['glance']()}"
    if (told := sum("The leaf that you bound stays" in t[1] for t in w.furb.history + w.furb.inbox)) != (first == "agent"): return f"when the {first} is first, it is told {told} times"

@own("a yes and a number")
def kinds(texts, Walk):
  """To Python 1 is True, so who asked for a yes got 1, and who asked for a count got True."""
  for type_, value, fit in (("typing.Literal[True]", "1", False), ("typing.Literal[True]", "True", True), ("typing.Literal[0]", "False", False), ("int", "True", False), ("int", "3", True), ("float", "2", True), ("bool", "1", False), ("list[int]", "[True]", False), ("typing.Literal['a']", "'a'", True)):
    w = Walk(texts, []); w.step("ask", "ask99", type_, "how many", []); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"answer({value})", 100])
    if ("ask99" in w.answer_types) == fit: return f"{value} {'does not answer' if fit else 'answers'} an ask for {type_}"

@own("two kits with one verb")
def one_name(texts, Walk):
  """Of two kits that give one verb the later one hid the other in silence, and took the name along when it went. Both are told once, a new version of either changes nothing, and the name goes back."""
  w = Walk(texts, [])
  def comes(name, says):
    w.kits[name] = [name, f"def leaf():\n  'a page'\n  return {says!r}\n@on('message')\ndef heard_{name}(*_): pass", {}]; w.step("kit", *w.kits[name])
  told = lambda: sum(t[1].count("both give leaf()") for t in w.furb.history + w.furb.inbox)
  gives = lambda: w.kernel.names["leaf"]() if "leaf" in w.kernel.names else None
  comes("one", "one"); comes("two", "two"); w.say("")
  if told() != 1 or gives() != "two": return f"it is told {told()} times, and {gives()} answers"
  comes("one", "one again"); comes("two", "two again")
  if told() != 1 or gives() != "two again" or w.furb._actions()["leaf"]() != "two again": return f"after new versions it is told {told()} times, and {gives()} answers"
  if (first := w.furb._call("one:leaf", "")) != "one again" or not {"leaf", "one:leaf"} <= {*w.can}: return f"by the name of its kit the hidden one gives {first}, and a person is offered {w.can}"
  w.copy()
  if told() != 1: return f"a copy tells it anew: {told()}"
  w.step("kit", "two", None)
  if gives() != "one again": return f"with the later one off {gives()} answers"
  comes("two", "two back")
  if told() != 2 or gives() != "two back": return f"when it comes back it is told {told()} times, and {gives()} answers"
  w.step("kit", "one", None)
  if gives() != "two back": return f"with the first one off {gives()} answers"
  w.step("kit", "two", None)
  if gives() is not None: return "a name of no kit still answers"

@own("a command that takes all words behind it")
def all_words(texts, Walk):
  """A person typed /port mail for a def port(*words) and read a TypeError of Python, since each word was given by its name."""
  w = Walk(texts, []); w.kits["one"] = ["one", "def port(*words):\n  'ports'\n  return words\ndef ship(n: int, by='sea', *words, to='', **more):\n  'ships'\n  return n, by, words, to, more\ndef add(*ns: int):\n  'adds'\n  return sum(ns)", {}]
  w.step("kit", *w.kits["one"]); w.say("")
  for line, good in {"port mail  desk": ("mail", "desk"), "port": (), "ship 3": (3, "sea", (), "", {}), "ship 3 air mail desk to=ada": (3, "air", ("mail", "desk"), "ada", {}), "add 1 2": 3}.items():
    try: got = w.furb._call(*line.partition(" ")[::2])
    except Exception as x: got = repr(x)
    if got != good: return f"/{line} gives {got}, and not {good}"
PLANTS += [("a word of *words goes by its name", "  return f(*bound.args, **bound.kwargs)", "  return f(**bound.arguments)")]

@own("a verb with another name")
def renamed(texts, Walk):
  """A verb got a better name, and each program and each habit that called the old one failed. The old one leads to the new one, and nobody is taught it."""
  w = Walk(texts, []); w.kits["one"] = ["one", "COMMANDS = {'leaf': 'See a page', 'sheet': '/leaf', 'root': ''}\ndef leaf():\n  'a page'\n  return 'a leaf'\ndef root():\n  'for programs'", {}]
  w.step("kit", *w.kits["one"]); w.say("")
  if w.kernel.names["sheet"]() != "a leaf" or w.furb._call("sheet", "") != "a leaf": return "the old name leads nowhere"
  if "COMMANDS" in w.kernel.names or any("sheet" in t[1] for t in w.furb.history + w.furb.inbox): return "an agent reads of the old name"
  if [w.labels.get(name) for name in ("leaf", "sheet", "root", "bash")] != ["See a page", "", "", ""]: return f"a person is told {w.labels}"
  w.step("kit", "one", None)
  if "sheet" in w.kernel.names: return "the old name outlives its kit"

@own("two long prints of one program")
def long_prints(texts, Walk):
  """A short print joined the long one after it, and the two together were cut in the middle, though each one fits."""
  w = Walk(texts, []); w.say(""); w.furb.print("a" * 8000); w.furb.print("b" * 39000)
  got = "".join(t[1] for t in w.furb.inbox)
  if "characters hidden" in got or got.count("a" * 8000) != 1 or got.count("b" * 39000) != 1: return f"of 8,000 and 39,000 letters {len(got)} came"

@own("a text that stays and changes")
def by_words(texts, Walk):
  """A line of prose is a paragraph, and one new word in it was told by the whole of it, twice. A long line that kept half of its words is told once and by its words, and all else by its lines."""
  w = Walk(texts, []); w.say(""); long = [f"word{n}" for n in range(200)]
  def tells(*rows): w.does(w.furb.stand, "rules", "\n".join([*rows, *(f"more {n}" for n in range(500))])); return w.furb.inbox[-1][1]
  tells("# Head", " ".join(long), "short one", "the end")
  got = tells("# Head", " ".join(long[:100] + ["other"] + long[101:]), "short one", "the end")
  if "[-word100 -]{+other +}" not in got or len(got) > 400 or "word50 " in got or not got.startswith("@@ line 1 @@\n # Head\n~word0 "): return f"one word of 200 is told as {got}"
  got = tells("# Head", " ".join(long[:100] + ["other"] + long[101:]), "short two", "the end")
  if "\n-short one\n+short two\n" not in got or "word150" in got: return f"a short line is told as {got}"
  got = tells("# Head", " ".join(f"new{n}" for n in range(150)), "short two", "the end")
  if "\n+new0 new1 " not in "\n" + got or "new75 " not in got: return f"a paragraph that was written anew is told as {got[:300]}"

@own("what waits at that moment")
def waited(texts, Walk):
  """An agent goes back to while a program and a kit wait. The program is over, and the kit goes on."""
  w = Walk(texts, [], keeps=True)
  w.kits["lent"] = ["lent", "@on('message')\nasync def _waits(*_): await asyncio.sleep(5); to_inbox('lent', 'the kit went on')", {}]; w.step("kit", *w.kits["lent"])
  w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await asyncio.sleep(5); to_inbox('old', 'the program went on')", 100]); w.step("message", "@ada", "@people", "", "hi")
  w.back(types.SimpleNamespace(choice=lambda marks: marks[-1]))
  for _ in range(3): w.clock is None or w.tick()
  if (told := [who for who, _ in w.furb.history + w.furb.inbox if who in ("old", "lent")]) != ["lent"]: return f"after it goes on {told}"

@own("a message to an ask that ends")
def moves_on(texts, Walk):
  """A person speaks to an ask that ends before its model read him. The room is asked for it, also one that was stuck."""
  for why in "", "refused: no":
    w = Walk(texts, []); w.step("ask", "ask8", "int", "one", []); w.step("ask", "ask9", "int", "two", []); asked = lambda: next(((n, a[1]) for n, a in w.open.items() if a[0] == "reply"), (None, None))
    for _ in range(2): w.give(asked()[0], [f"await bash({asked()[1]!r}); answer(1)", 100])
    w.step("message", "judge", "ask8", "", "a word"); name = asked()[0]
    w.wrote[name] = ["def f():\n  return 1\n", 9]; w.step("wrote", name, 0, "def f():\n"); w.step("message", "@ada", "", "", "a first word"); second = [n for n, a in w.open.items() if a[0] == "reply"][1]
    w.wrote[second] = ["x = 1\ny = 2\n", 6]; w.step("wrote", second, 0, "x = 1\n"); w.furb.asks["room"].why = why
    w.step("message", "@ada", "ask9", "", "and you?"); w.give(next(n for n, a in w.open.items() if a[0] == "bash" and a[1] == "ask9"), [0, "ok"])
    if asked()[0] != name: return f"what the model writes is cut, and there runs {w.open}"
    w.give(name, ["def f():\n  return 1\n", 100])
    if asked()[0] != second: return f"what the model writes beside it is cut, and there runs {w.open}"
    w.give(second, ["x = 1\ny = 2\n", 100])
    if asked()[1] != "room": return f"after an ask that ended, with a room that says {why!r}, there runs {w.open}"

@own("a room that was asked at that moment")
def returned(texts, Walk):
  """An agent goes back to while its room was asked. That reply is let go, so the room is asked again."""
  w = Walk(texts, [], keeps=True); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bash('waited')", 100])
  w.back(types.SimpleNamespace(choice=lambda marks: marks[-1]))
  if [a[:2] for a in w.open.values()] != [("reply", "room")]: return f"after it there runs {w.open}"

@own("a model that wrote at that moment")
def rewritten(texts, Walk):
  """An agent goes back to while its model wrote and a statement of that ran. Nothing runs the rest of it, so that model is stopped and asked again."""
  w = Walk(texts, [], keeps=True); w.say(""); [name] = w.open
  w.writes(name, types.SimpleNamespace(choice=lambda _: "await bash('one')\n", randrange=lambda *_: 1)); w.step("message", "@ada", "@people", "", "hi")
  w.back(types.SimpleNamespace(choice=lambda marks: marks[-1]))
  if name in w.open or [a[0] for a in w.open.values()].count("reply") != 1: return f"after it there runs {w.open}"

@own("an ask of another agent at that moment")
def settled(texts, Walk):
  """An agent goes back to while another agent and a person waited for it. The question of the agent that has its answer by now is over, one that still waits stands, and that of the person is open again."""
  for stands in [], ["ask90"]:
    w = Walk(texts, []); w.step("ask", "ask90", "int", "work", [], "kid"); w.step("ask", "ask91", "int", "from a person", [])
    w.open.clear(); w.answer_types = {"ask91": "int", **dict.fromkeys(stands, "int")}
    w.step("back", 90, "script", stands, None)
    if {*w.furb.asks} != {"room", *w.answer_types}: return f"with {stands} still awaited, open is {[*w.furb.asks]}"

@own("a login that is missing while another agent waits")
def signed_out(texts, Walk):
  """The model of an agent needs a login. Another agent gave the task and cannot sign in, so the people are asked."""
  w = Walk(texts, []); w.step("ask", "ask90", "int", "work", [], "kid")
  w.give(next(n for n, a in w.open.items() if a[0] == "reply"), None, "needs a person: nobody is signed in")
  if (asked := [a[2][0] for a in w.open.values() if a[0] == "ask"]) != ["@people"]: return f"the login is asked of {asked}"

@own("a stuck agent says so once")
def stuck(texts, Walk):
  """41 agents had no kit that answers, and a person got 41 questions, and a fault under each of his messages. None of it was his to decide. An agent that misses something outside says that once, as its state with the reason and with what ends it. It asks no model for anything else meanwhile, and it tries again when he speaks or says so."""
  why = "no kit that is on answers for the model x"
  open_ = lambda w: [a[0] for a in w.open.values()]
  for act in ("speaks", "tries", "answers"):
    w = Walk(texts, []); w.step("ask", "ask90", "int", "work", [], "@ada"); w.step("ask", "ask91", "int", "more", [], "@ada")
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), None, f"needs a person: {why}")
    if open_(w) != ["ask"]: return f"a stuck agent with two asks has open {w.open}"
    [(name, (_, _, words))] = w.open.items()
    how = (words[3] or [{}])[0]
    if words[:2] != ["@people", "None"] or how.get("state") != "stuck" or how.get("why") != why or not how.get("wake"): return f"it says of itself {words}"
    if act == "speaks": w.say("ask90")
    if act == "tries": w.command(how["wake"]); [w.give(n, a[2][0]) for n, a in [*w.open.items()] if a[0] == "model"]
    if act == "answers": w.give(name, None)
    if open_(w) != ["reply"]: return f"when a person {act} there runs {w.open}"

@own("a question whose cause ends by itself")
def goes_on(texts, Walk):
  """An agent says what it misses outside. Once that is there the work goes on and the state goes away, and nothing else takes it away."""
  no_kit, login = "no kit that is on answers for the model x", "nobody is signed in"
  for why, key, value, goes in (no_kit, "kits.x.on", True, True), (no_kit, "theme", "dark", False), (login, "kits.x.on", True, False), (login, "model", "other", True), (no_kit, "kits.y.on", True, True):
    w = Walk(texts, []); w.say("") if key == "kits.y.on" else w.step("ask", "ask90", "int", "work", [], "@ada")
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), None, f"needs a person: {why}")
    if [a[0] for a in w.open.values()] != ["ask"]: return f"after {why!r} there runs {w.open}"
    w.step("set", key, value, None, "furb.toml", 1)
    if (runs := [a[0] for a in w.open.values()]) != ["reply" if goes else "ask"]: return f"after {why!r} and {key} = {value} there runs {runs}"

@own("a cause that ended before anybody was asked")
def outlived(texts, Walk):
  """A reply is refused while a command of the same ask runs, so nobody is asked yet. The kit comes back, the command ends, and the people were then asked with a reason that was over."""
  w = Walk(texts, []); w.step("ask", "ask90", "int", "work", [], "@ada")
  reply = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
  w.give(reply(), ["await bash('long')", 100])
  w.step("message", "@ada", "ask90", "", "How is it?")
  if not reply(): return "a message asks for no reply, so this proves nothing"
  w.give(reply(), None, "needs a person: no kit that is on answers for the model x")
  if any(a[0] == "ask" for a in w.open.values()): return "the people are asked while a command runs, so this proves nothing"
  w.step("set", "kits.x.on", True, None, "furb.toml", 1)
  for n in [n for n, a in w.open.items() if a[0] == "bash"]: w.give(n, [0, "done"])
  if any(a[0] == "ask" for a in w.open.values()) or not reply(): return f"after the kit came back there runs {w.open}"

@own("one who asked who gave it the work")
def asks_back(texts, Walk):
  """An agent that could not go on asked who had given it the work, and was asked again beside its open question, seven times for nothing. Now it waits for him. When the other one asks later than it did, it answers him first."""
  open_ = lambda: next((n for n, a in w.open.items() if a[0] == "reply"), None)
  w = Walk(texts, []); w.step("ask", "ask9", "int", "the part", [], "boss")
  w.give(open_(), ["pass", 100]); w.give(open_(), ["pass", 100])
  if not any(a[0] == "ask" and a[2][0] == "boss" for a in w.open.values()): return f"it asks nobody: {w.open}"
  if open_(): return "beside its question to who waits for it, it is asked again"
  w = Walk(texts, []); w.step("ask", "ask9", "int", "the whole", []); w.give(open_(), ["await ask(int, 'part', 'kid')", 100])
  w.step("ask", "ask12", "str", "which door?", [], "kid"); w.give(open_(), ["pass", 100])
  if not open_(): return "nobody answers the one on whom it waits"
PLANTS += [
  ("who asked who waits for it is asked for nothing", 'one.row > int(re.sub(r"\\D", "", a.id) or 0)', "True"),
  ("two that wait for each other stand still", 'one.row > int(re.sub(r"\\D", "", a.id) or 0)', "False"),
]

@own("words that say nothing")
def says_nothing(texts, Walk):
  """An empty message stood before a person, with a name alone, and the agent did not know. A command that gives only True told him that word."""
  w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["say('')", 100])
  if not any("the text is empty" in t[1] for t in w.furb.history + w.furb.inbox): return "the agent does not read that its words are empty"
  w.kits["lent"] = ["lent", 'COMMANDS = {"turn": "Turn it"}\ndef turn(): return True', {}]; w.step("kit", *w.kits["lent"]); w.command("/turn"); w.command("/run 1 == 1")
  if [t[1] for t in w.furb.history + w.furb.inbox if t[0].startswith("from command")] != ["True"]: return f"a person reads {[t for t in w.furb.history + w.furb.inbox if 'command' in t[0]]}"
PLANTS += [
  ("empty words are said", "if not str(text).strip(): raise", "if False: raise"),
  ("a command that did its work says True", "got is None or got is True and name", "got is None or False and name"),
]

@own("a question of who cannot go on")
def circles(texts, Walk):
  """An agent cannot go on with a part and asks so here. When this one has no answer either, it asks who gave it the whole, or the people once the part is over. If it asked back, the two would ask each other for ever, and each reply is paid. Each agent counts by itself, so the number in the question is that of the other."""
  for whole, over, *wanted in ("@ada", False, ("@people", "ask90")), ("boss", False, ("boss", "ask90")), ("boss", True, ("@people", "ask91")):
    w = Walk(texts, []); w.step("ask", "ask90", "int", "the whole", [], whole)
    give = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
    give("await ask(int, 'part', 'kid')")
    [part] = [n for n, a in w.open.items() if a[0] == "ask"]
    if over: w.give(part, None, "it ended")
    w.step("ask", "ask91", "str", "ask7 cannot go on: two replies did nothing. What now?", [], "kid")
    for _ in range(9): any(a[0] == "reply" for a in w.open.values()) and give("pass")
    asked = [(a[2][0], a[2][2].partition(" cannot")[0]) for n, a in w.open.items() if a[0] == "ask" and n != part]
    if sorted(asked) != wanted: return f"the whole is of {whole}, and it asks {asked}"

@own("a kit goes while it acts")
def quits(texts, Walk):
  """A kit is turned off while a call of its own is open."""
  w = Walk(texts, ["beat"])
  if not any(a.kit == "beat" for a in w.furb.calls.values()): return "the kit has no call, so this proves nothing"
  w.on.remove("beat"); w.step("kit", "beat", None)

@own("a call that two programs await")
def shared(texts, Walk):
  """Who ends a call that programs await: the last one that is stopped when it owns the call, and nobody else."""
  def begun(*codes):
    w = Walk(texts, []); names = []
    for n, code in enumerate(codes):
      w.step("ask", f"ask{900 + n}", "int", "from a person", [])
      names.append(next(n for n, a in w.open.items() if a[0] == "reply")); w.give(names[-1], [code, 100])
    return w, names, lambda: any(a[0] == "bash" for a in w.open.values())
  for wait in "await one", "await asyncio.gather(one)", "await asyncio.wait_for(one, 9)":
    w, [first], there = begun(f"one = bash('x'); {wait}"); w.step("stop", first)
    if there(): return f"{wait}: what a program began and awaits outlives its stop"
    w, [first, second], there = begun(f"one = bash('x'); {wait}", wait); w.step("stop", first)
    if not there() or second not in w.furb.running: return f"{wait}: the stop of one of two ends the call"
    w.step("stop", second)
    if there(): return f"{wait}: the call outlives all that awaited it"
    w, [first, second], there = begun("one = bash('x')", wait); w.step("stop", second)
    if not there(): return f"{wait}: a program ends what another one left to run"
    w, [first, second], there = begun(f"one = bash('x'); {wait}", wait); w.halt("ask900")
    if not there() or second not in w.furb.running: return f"{wait}: the stop of an ask ends what a program of another awaits"

def walk(texts, seed, number, steps=30, Walk=Walk):
  gc.collect(); gc.freeze()  # what the walk before lost would wake the loop of this one. What stays is compiled texts: a sweep at each event looked through them anew, 40 % of all walks
  rnd = random.Random(f"{seed} {number}"); names = [n for n in texts if n not in ("engine", "kernel")]
  w = Walk(texts, [[], names][number % 4] if number % 4 < 2 else [n for n in names if rnd.random() < 0.5], number % 16 == 1, number % 3 == 0)
  try:
    for _ in range(rnd.randrange(3, steps)):
      if can := w.moves(rnd): rnd.choice(can)()
    w.finish()
  except Exception as x:
    held = [f"{p.id} {p.state} programs {len(p.live(w.furb.running))} idle {p.idle} news {p.unread}" for p in w.furb.asks.values()] + [f"{a.id} by {a.by and a.by.id}" for a in w.furb.calls.values()]
    return f"walk {number} breaks: {type(x).__name__} {x} | {'; '.join(held)} | with {[*w.kits]}, on {sorted(w.on)}", w.told  # the fault first, since who shows it cuts a long line
  return None, w.rows

@own("a person asks while his agent owes an ask")
def two_threads(texts, Walk):
  """His question was lost: the turn named no words, an answer from the turn of the ask ended nothing, and what one program printed asked for two turns."""
  w = Walk(texts, []); room = lambda: w.furb.asks["room"].words
  due = lambda: next(((n, a[1]) for n, a in w.open.items() if a[0] == "reply"), (None, None))
  turn = lambda: [t[1] for t in w.furb.history if t[0] == "turn"][-1]
  def writes(code): name = due()[0]; w.give(name, [code, 100]); return name
  def ends(command, text="ok"): w.give(next(n for n, a in w.open.items() if a[0] == "bash" and a[2][0] == command), [0, text])
  w.step("ask", "ask9", "int", "work", []); first = writes("await bash('a')")
  w.step("message", "@ada", "", "", "how  far?")
  if "say() answers 'how far?'" not in turn() or f"{first} of ask9 (" not in turn(): return f"the turn says {turn()}"
  writes("pass"); ends("a")
  if not room() or "'how far?'" not in turn(): return f"after a reply that said nothing there waits {room()}, and the turn says {turn()}"
  older = writes("say('half way')\nawait bash('c')\nsay('c is done')")
  if room(): return f"an answer leaves {room()} waiting"
  w.step("message", "@ada", "", "", "and now?"); ends("c")
  if room() != ("and now?",): return f"{older} began before the words, and after it speaks there waits {room()}"
  writes("await bash('d')"); ends("d")
  if not due()[0]: return "words that nobody answered are never asked again"
  writes("say('soon'); await bash('e'); print('e says so')")
  if due()[0]: return f"while the work goes on, {due()} is asked"
  ends("e"); writes("answer(1)")
  if due()[0]: return f"nothing is owed, and {due()} is asked"
  w.kits["lent"] = ["lent", 'async def verb():\n  """It waits."""', {}]; w.step("kit", *w.kits["lent"]); w.say("")
  if "await verb(): It waits." not in "".join(t[1] for t in w.furb.inbox + w.furb.history): return "nobody reads that a verb of a kit is awaited"
  writes(f"forget([t for t in history if t[0] == {first!r}], 'short')\ntry: await write('a text')\nexcept Refused as why: print(why)")
  if first not in [t[0] for t in w.furb.history]: return "a part of the past that is given to forget() goes"
  if "A str knows no path" not in "".join(t[1] for t in w.furb.inbox + w.furb.history): return "a str is written nowhere, and the agent reads no way on"
  w = Walk(texts, []); w.step("ask", "ask9", "int", "work", []); writes("await bash('a')"); w.step("message", "@ada", "", "", "how far?")
  writes("pass"); ends("a"); writes("answer(1)")
  if not due()[0]: return f"the ask is over, there waits {room()}, and nobody is asked"
  writes("pass")
  if due()[0]: return "a second pass is no rest"

@own("an answer to the one ask ends the turns, also behind a print")
def answered(texts, Walk):
  """An agent looked at the tools of a server and answered in the same program, and was then asked again and again, though it owed nothing. A second ask keeps what it printed."""
  for code, more, asks in ("print('x'); answer('one')", False, 1), ("answer('one'); print('x')", True, 1), ("print('x'); answer('one', 'ask8')", True, 2):
    w = Walk(texts, [])
    for n in range(asks): w.step("ask", f"ask{8 + n}", "str", "a word", [], "ada")
    w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
    if any(a[0] == "reply" for a in w.open.values()) != more: return f"{code} with {asks} asks: another reply is {'missing' if more else 'asked'}"

PLANTS += [("a print before the answer to an ask asks for another reply", '  if len(asks) == 1: asks["room"].loud.discard(program.get())', '  if False: pass')]

@own("an answer ends the turns of a message")
def spoken(texts, Walk):
  """A person never waits or pays for a reply after the answer, unless the agent has something to read that it has not seen."""
  def after(*codes):
    w = Walk(texts, []); names = []
    for code in codes:
      w.say(""); names.append(next(n for n, a in w.open.items() if a[0] == "reply")); w.give(names[-1], [code, 100])
    return w, names, lambda: any(a[0] == "reply" for a in w.open.values())
  for code, more in ("print('x'); say('done')", False), ("say('done'); print('x')", True), ("print('x')", True), ("print('x'); say('done'); print('y')", True):
    if after(code)[2]() != more: return f"{code}: another reply is {'missing' if more else 'asked'}"
  w, _, asked = after("hold = bash('x'); gate = asyncio.Event(); await gate.wait(); print('late'); await hold", "gate.set(); await asyncio.sleep(0); await asyncio.sleep(0); say('done')")
  w.give(next(n for n, a in w.open.items() if a[0] == "bash"), [0, ""])
  if not asked(): return "an answer hides what another program printed"
  w, [first, _], asked = after("print('x'); await bash('x')", "say('done')")
  if asked(): return "a print that was read is read again"
  w.step("stop", first)
  if asked(): return "the stop of a program whose print was read asks for a reply"

@own("a kit that imports a module goes")
def imported(texts, Walk):
  """A kit imports a module that the agent has too, and is turned off: the agent keeps its own."""
  w = Walk(texts, []); w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["import pathlib", 100])
  w.kits["lent"] = ["lent", "import pathlib\ndef lent(): return pathlib", {}]
  w.step("kit", *w.kits["lent"]); w.step("kit", "lent", None)
  if "pathlib" not in w.kernel.names: return "a module that the agent imported went with the kit"

@own("an agent reads the code that runs")
def readable(texts, Walk):
  """inspect.getsource gives each function as it runs now, also after its text changed, and a fault names the lines of the agent before those of a library."""
  w = Walk(texts, []); code = lambda f: w.kernel.inspect.getsource(w.kernel.names[f])
  for body in "return 1", "print()\n  return 2":
    w.kits["lent"] = ["lent", f"\ndef lent():\n  {body}\n", {}]; w.step("kit", *w.kits["lent"])
    if code("lent") != f"def lent():\n  {body}\n": return f"the code of a kit reads {code('lent')!r}"
  if code("say") not in w.engines[0]: return f"the code of say reads {code('say')!r}"
  w.step("furb", w.engines[1])
  if code("newer") != "def newer(): return 1\n" or not code("say").startswith("def say("): return f"after a change of furb its code reads {code('newer')!r} and {code('say')!r}"
  w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["def far(): return json.loads('{')\nfar()", 100])
  told = next((text for who, text in w.furb.history + w.furb.inbox if "JSONDecodeError" in text), "")
  if "line 2, in <module>" not in told or "in decode" in told: return f"a fault in a library reads {told}"

@own("the library takes a Text as a str")
def lent(texts, Walk):
  """What the library does to a str it does to a Text, while a program or a kit that names words which are not there reads so. Another text of furb keeps both."""
  w = Walk(texts, [])
  for again in False, True:
    if again: w.step("furb", w.engines[1])
    w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["""kept = globals().get("kept") or Text("f", "a = '<b><b>'\\n")
tried = [tomllib.loads(kept), html.escape(kept), kept.replace("b", "c", 0), kept.replace("a", "d").undo() == kept]
for wrong in "none", "b":
  try: tried.append(kept.replace(wrong, "c"))
  except Refused as why: tried.append(str(why))""", 100])
    got = w.kernel.names.get("tried")
    if not got or got[:4] != [{"a": "<b><b>"}, "a = &#x27;&lt;b&gt;&lt;b&gt;&#x27;\n", "a = '<c><c>'\n", True] or "0 times" not in got[4] or "2 times" not in got[5]: return f"{'after another text of furb ' * again}it gives {got}, and the agent read {w.furb.history[-1:] + w.furb.inbox}"
  if "old must stand there" not in w.kernel.inspect.getsource(w.kernel.names["Text"].replace): return "the code of replace is not the one that a program calls"

def told_(w): return "".join(t[1] for t in w.furb.history + w.furb.inbox)
def open_(w, kind): return next((n for n, a in w.open.items() if a[0] == kind), None)
def asked_(texts, *code):
  """An agent with one ask, whose replies ran this code."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "count the doors", [], "lead")
  for one in code: w.give(open_(w, "reply"), [one, 100])
  return w

@own("a program that waits for all that runs")
def ringed(texts, Walk):
  if "would wait for itself for ever" not in told_(asked_(texts, "await asyncio.gather(*running.values())")): return "a program that waits for all that runs, and so for itself, reads nothing of it"

@own("a program that waits while the kernel changes")
def carried_on(texts, Walk):
  w = asked_(texts, "got = await bash('one')\nprint('the end', 'came')"); w.renew(); w.give(open_(w, "bash"), [0, "ok"])
  if "the end came" not in told_(w): return "with the new kernel the program that waited is gone"

@own("a function that nobody awaits")
def unawaited(texts, Walk):
  if "'counted' was never awaited, so it did not run" not in told_(asked_(texts, "async def counted(): return 1\ncounted()")): return "the agent does not read that it did not run"

@own("words of a person beside an ask with first programs")
def person_first(texts, Walk):
  """An ask came whose first program can start, and a person spoke before a model was asked. His words go first."""
  w = Walk(texts, []); w.say(""); w.step("ask", "ask9", "int", "count the doors", ["ready = 1"], "lead"); w.step("message", "@ada", "", "", "and the gates?")
  if open_(w, "first_programs") or "and the gates?" not in str([a[2] for a in w.open.values() if a[0] == "reply"]): return f"a person waits behind what an ask begins with: {w.open}"

@own("a command with a word too few")
def lacking(texts, Walk):
  w = Walk(texts, []); w.command("/stop")
  if "/stop needs name: " not in told_(w): return f"who gave it reads {told_(w)}"

@own("a file that is read and awaited by nobody")
def unawaited_file(texts, Walk):
  w = asked_(texts, "x = read('doors')"); w.give(open_(w, "read"), "a red door")
  if "doors is done" not in told_(w) or "a red door" in told_(w): return f"of a file that no show picked the agent reads {told_(w)[-300:]}"

@own("a login that is missing, and another ask")
def missing_login(texts, Walk):
  """Nobody was signed in, and people were asked. Each ask that came then asked the model again, for the same refusal."""
  w = Walk(texts, []); w.step("ask", "ask9", "int", "count the doors", [], "lead"); w.give(open_(w, "reply"), None, "needs a person: nobody is signed in")
  if not open_(w, "ask"): return f"no person is asked, so this scene proves nothing: {w.open}"
  w.step("ask", "ask8", "int", "count the gates", [], "lead")
  if open_(w, "reply"): return "a model is asked again that nobody can ask"

@own("a kit that a program loads while it goes on")
def loads_verb(texts, Walk):
  w = asked_(texts, "load('loud', 'def shout(): return 1')\nawait bash('one')")
  if "shout" not in getattr(w, "can", ()): return "while the program goes on its verb is no command yet"

@own("what a command left to run ends")
def left_behind(texts, Walk):
  """A person let a command go on and got its answer. Its end is told to him, for no model was asked for it."""
  w = Walk(texts, []); w.command("/run late = bash('late')"); name = open_(w, "bash"); w.give(name, [0, "ok"])
  if w.late != [name]: return f"he is told of {w.late}"

@own("a file of the same name in another folder")
def namesake(texts, Walk):
  """An agent read a file whose show was cut, went to another folder and made one of the same name there. It was refused, as if it dropped what it never read of the first."""
  w = asked_(texts, "x = await read('doors', span())"); w.give(open_(w, "read"), "\n".join(f"door {n} is red" for n in range(9000)))
  w.give(open_(w, "reply"), ["me.cwd = 'src'\nx = await write('doors', 'a gate')", 100])
  if not open_(w, "write"): return f"the second file is not written: {told_(w)[-300:]}"

@own("a word while an agent reads what holds here")
def begins_reading(texts, Walk):
  """A new agent runs the programs with which each one begins, and waits for the files that they read. A person who speaks then is answered once they stand in its past."""
  w = Walk({**texts, "rules": RULES}, ["rules"], starts="ada"); w.disk = {"short": "a rule"}
  w.give(name := open_(w, "files"), w.good("files", w.open[name][2]))
  while name := open_(w, "first_programs"): w.give(name, [w.open[name][2][0], 0])
  if not w.furb.running: return "none of them waits, so this scene proves nothing"
  w.step("message", "@ada", "", "", "count the doors")
  if open_(w, "reply"): return "a model is asked before the agent has read them"

@own("a table whose rows are all the same")
def table(texts, Walk):
  w, rows = Walk(texts, []), ["| x |"] * 2000
  if w.furb._matcher(rows, rows[1:], False).matching_blocks is None: return "difflib searches it in the product of its rows"

def scenes_():
  """Each scene as its kit, its name, its function, and its key when it is one of the core."""
  return [(None, name, scene, name) for name in SCENES] + [(None, name, f, None) for name, f in OWN.items()] + [(kit, name, f, None) for kit, c in CHECKS.items() for name, f in getattr(c, "SCENES", {}).items()]

def only(words):
  """Play the scenes whose name holds these words, and tell all that the last agent of each one read."""
  made, first, bad = [], Walk.__init__, 0
  def begun(self, *a, **k): made[:] = [self]; first(self, *a, **k)
  Walk.__init__ = begun
  found = [scene for scene in scenes_() if words in scene[1] or words == scene[2].__name__]
  if not found and (those := [n for n, plant in enumerate(plants()) if words in plant[1]]):
    told = [one(("plant", "1", n)) for n in those]
    print(*(line for _, line in told), sep="\n")
    return not all(caught for caught, _ in told)
  if not found:
    names = [name for _, name, *_ in scenes_()]
    near = [name for name in names if {*re.split(r"[\W_]+", words)} & {*name.split()}] or __import__("difflib").get_close_matches(words, names, 5, 0.3) or names
    print(f"no scene has {words!r} in its name. Near: {'; '.join(near[:8])}")
  for _, name, f, key in found:
    try: fault = f(TEXTS, key) if key else f(TEXTS, Walk)
    except Exception as x: fault = "".join(__import__("traceback").format_exception(x, limit=-3))
    bad += bool(fault)
    print(f"{name}: {fault or 'holds'}")
    if fault: print(*(f"  #{who}\n{text}" for who, text in made[-1].furb.history + made[-1].furb.inbox), f"open: {made[-1].open}", f"files: {made[-1].disk}", sep="\n")
  return not found or bad > 0

def say(seed, number):
  """One walk, event by event, for who looks for the cause of a law that broke."""
  short = lambda what, most: text if len(text := json.dumps(what)) <= most else f"{text[:most]} ..."
  see = [word[6:] for word in sys.argv if word[:6] == "--see="]
  class Told(Walk):
    def holds(self, got):
      print(self.rows - len(got["calls"]), f"rule {self.rule}", short(self.told[-1], 240), *(f"\n    {short(call, 160)}" for call in got["calls"] if call[0] != "commands"), sep="  ")
      for one in see: print(f"    {one} = {eval(one, {'walk': self, 'furb': self.furb, 'me': self.furb.me})!r:.600}")
      super().holds(got)
  fault, seen = walk(TEXTS, seed, number, Walk=Told)
  print(f"{fault}\nits last event: {short(seen[-1], 400)}" if fault else "no fault")
  return bool(fault)

def seeds(walks, names):
  """The walks of several seeds at once. A few seeds find what the one seed of cargo xtask check never meets."""
  runs = [(name, subprocess.Popen([sys.executable, "-B", __file__, walks, name, "--bare"], stdout=subprocess.PIPE, text=True)) for name in names]
  told = [(name, run.communicate()[0].split("\n", 1)[0], run.returncode) for name, run in runs]
  for name, line, code in told: print(f"{name}: {line[:900]}" + (f"\n  orders.py --walk {line.split()[1]} {name}" if code and line.startswith("walk ") else ""))
  return any(code for *_, code in told)

def plants():
  """Each planted fault: the text that it is planted in, its name, what stands there and what comes in its place."""
  every = [("kernel", *p) for p in KERNEL_PLANTS] + [("engine", *p) for p in PLANTS] + [(n, *p) for n, c in CHECKS.items() for p in getattr(c, "PLANTS", [])]
  return every

def asked(name):
  """Whether the words of the command, when there are some, name this planted fault."""
  words = [word for word in [word for word in sys.argv[1:] if word[0] != "-"][2:] if word[0] != "-"]
  return not words or any(word in name for word in words)

def bounded(name, long, most=1 << 30, sleep=time.sleep, spent=time.process_time):  # the kernel puts its own refusal in the place of time.sleep, and that ended this thread
  """One part of the proof grew without end, to 7 GB in a minute, and nothing said which. So a thread of its process looks at what it holds, and past 1 GB, or past so many seconds of processor, it names the part and ends the whole play."""
  def looks():
    while (small := resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024) < most) and spent() < long: sleep(0.1)
    print(f"{name}: {f'it computed for {long} s' if small else 'it held 1 GB'}, so it has no end. Its last event is {str(getattr(Walk, 'last', None))[:300]}", flush=True); os.kill(os.getppid(), signal.SIGUSR1)
  threading.Thread(target=looks, daemon=True).start()

def ended(*_): raise SystemExit(1)

def one(given):
  """One part of the whole, in a process of its own: a walk, a scene or a planted fault. Its number alone decides what it plays."""
  kind, seed, number = given
  bounded(f"planted in {': '.join(plants()[number][:2])}" if kind == "plant" else f"a {kind}, {scenes_()[number][1] if kind == 'scene' else number}", 60)
  if kind == "walk":
    fault, seen = walk(TEXTS, seed, number)
    return fault, [json.dumps(e)[:160] for e in seen[-14:]] if fault else seen
  scenes = scenes_()
  def plays(texts, f, key):
    try: return f(texts, key) if key else f(texts, Walk)
    except Exception as x: return f"a scene: {x!r}"
  if kind == "scene":
    _, name, f, key = scenes[number]
    return (fault := plays(TEXTS, f, key)) and f"{name}: {fault}"
  owner, name, old, new = plants()[number]
  wrong = {**TEXTS, owner: TEXTS.get(owner, KERNEL).replace(old, new)}
  hid = []
  def right(which, f, key): gc.collect(); hid.extend(f"{which}: {fault}" for fault in [plays(TEXTS, f, key)] if fault); return hid and hid[-1].startswith(f"{which}: ")  # what the wrong text left open is closed now, and not as noise in the right one, which hid two planted faults
  near = sorted(scenes, key=lambda scene: (scene[0] != (owner if owner in CHECKS else None), scene[2] is streamed))  # those of its own part see it nearly always, and in 0.02 s, where all before them took 4 s. The dearest scene comes last
  caught = next((f"{which}: {fault}" for _, which, f, key in near if (fault := plays(wrong, f, key)) and not right(which, f, key)), None)  # one that breaks on the right text, such as of a kit that somebody writes now, proves nothing
  return bool(caught), f"planted in {owner}: {name}: {caught[:150] if caught else 'NOT SEEN' + f'. This scene saw it and breaks on the right text too, so mend it first: {[*hid, ''][0][:200]}' * bool(hid)}"

def main(walks, seed):
  walk(TEXTS, seed, 1); gc.collect(); gc.freeze(); signal.signal(signal.SIGUSR1, ended)  # one walk with all kits first: each process of the pool then has their compiled texts, and compiles none again
  bare, rows, every = "--bare" in sys.argv, 0, plants()
  part, parts = map(int, os.environ.get("FURB_SHARE", "1/1").split("/"))  # as `split` in the head gives it, or by hand: a command of two minutes at most goes before the long ones in the queue of this machine
  mine = lambda those: [*those][part - 1::parts]
  planting = mine(number for number, plant in enumerate(every) if asked(plant[1]))
  plays = "--plants" in sys.argv or any(word[0] != "-" for word in [word for word in sys.argv[1:] if word[0] != "-"][2:])
  twice = [f"{owner}: {name}() stands twice, and each caller of the first now gets the second" for owner, text in {**TEXTS, "engine again": TEXTS["engine"] + "\ndef read(): pass"}.items() for name, n in Counter(one.name for one in ast.parse(text).body if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef))).items() if n > 1]
  if len(twice) != 1: print(*twice, sep="\n"); return 1  # the control is the last one
  if gone := [f"planted in {owner}: {name}: its place is gone" for owner, name, old, _ in every if TEXTS.get(owner, KERNEL).count(old) != 1]: print(*gone, sep="\n"); return 1
  if gone := [old for _, old in re.findall(r"(?:\bother\(|LOOP = )([\"'])(.+?)\1", pathlib.Path(__file__).with_name("changes.py").read_text()) if old not in TEXTS["engine"]]: print(*(f"planted by xtask/check/changes.py, which plays only after a landing: its place is gone: {old}" for old in gone), sep="\n"); return 1
  if not planting: print("no planted fault has these words in its name"); return 1
  many = {"walk": 0 if plays else walks, "scene": len(scenes_()), "plant": len(planting) if plays else 0}
  with multiprocessing.get_context("fork").Pool(2 if bare else min(6, os.cpu_count() or 2), maxtasksperchild=1) as pool:  # a part of the proof leaves memory behind, some 3 MB for a planted fault, so each has a process of its own. With 14 that lived on, one run held 8 GB
    walked, scened, planted = (pool.imap(one, [(kind, seed, planting[n] if kind == "plant" else n) for n in (range(count) if kind == "plant" else mine(range(count * (kind == "walk" or not bare))))], 8 if kind == "walk" else 1) for kind, count in many.items())
    for fault, seen in walked:
      if fault: print(fault, *("   " + event for event in seen), sep="\n"); return 1
      rows += seen
    print(f"{many['walk']} walks, {rows} rows, no fault")
    if bare: return 0
    if faults := [fault for fault in scened if fault]: print(*faults, sep="\n")
    if faults and len(planting) == len(every): return 1
    print(f"{many['scene']} scenes, {len(faults) or 'no'} fault")
    if not plays: print(f"{len(planting)} planted faults have their place, and --plants plays them"); return 0
    told = [*planted]
  for caught, line in told:
    if not caught or "-v" in sys.argv: print(line)
  missed = sum(not caught for caught, _ in told)
  print(f"{len(told) - missed} planted faults are seen, {missed} are not")
  return missed > 0 or bool(faults)

if __name__ == "__main__":
  if os.environ.get("PYTHONHASHSEED") != "0": os.execve(sys.executable, [sys.executable, "-B", *sys.argv], {**os.environ, "PYTHONHASHSEED": "0"})  # as interpreter.c sets it, so a walk comes again as it was
  quiet()
  words = [word for word in sys.argv[1:] if word[0] != "-"]
  code = any([only(one) for one in (words if any(" " in word for word in words) else [" ".join(words)])]) if not words[0].isdecimal() else say(words[1], int(words[0])) if "--walk" in sys.argv else seeds(words[0], words[1:]) if words[2:] and "".join(words).isdigit() else main(int(words[0]), words[1])
  sys.stdout.flush()
  shutil.rmtree(tempfile.tempdir, ignore_errors=True)
  os._exit(code)  # words that still wait must not run while Python ends
