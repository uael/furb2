"""changes: does furb change itself as it says? Scripts play on the real daemon, and each trial, change, edit by hand and fault must tell and
leave what stands here. Each text that must be refused is a control of the check that refuses it.

  python3 xtask/check/changes.py [CASE...]    each case, or some: test_on_past, change, late, overtaken, cache"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.changes]
# when = "after"
# builds = true
# reads = ["xtask/check/scripted"]
# ///
import concurrent.futures, json, os, shutil, socket, sys, time
sys.dont_write_bytecode = True
import kills

ONE = r'''
src, got = furb.source, []
async def one(label, verb, *words):
  try: said = await verb(*words)
  except Exception as why: said = str(why)
  got.append([label, said])
LOOP = "  match [kind, *words]:"
def other(old, new):
  if old not in furb.source: raise Refused(f"the engine holds this no more, so the fault is not planted: {old}")
  return furb.source.replace(old, new)
def above(text): return furb.source.replace("\n# What follows is in no text", f"\n{text}\n# What follows is in no text")
'''
TRIAL = r'''await kit("improve")
---''' + ONE + r'''
await asyncio.gather(
  one("same", test_on_past, src), one("no python", test_on_past, "def ("), one("other words", test_on_past, other("is yours{", "is yours now{")),
  one("an ask rests", test_on_past, other('return "rests" if self.id == "room" else "asks"', 'return "rests"')),
  one("the room is deaf", test_on_past, other("        p.unread, p.now, p.idle, p.why = True, True, 0,", "        p.now, p.idle, p.why = True, 0,")),
  one("a raise", test_on_past, other(LOOP, '  if kind == "message": raise ValueError("planted")\n' + LOOP)),
  one("a loop", test_on_past, other(LOOP, '  while kind == "message": pass\n' + LOOP)),
  one("not created", test_on_past, other(LOOP, '  if kind == "created": raise ValueError("planted")\n' + LOOP)),
  one("a new kit", test_on_past, "def more(): return 1", "more"), one("a kit that raises", test_on_past, "raise ValueError('planted')", "memory"),
  one("another memory", test_on_past, "x = 1", "memory"), one("no such agent", test_on_past, src, "", "nobody"))
answer(json.dumps(got))'''
CHANGE = r'''await kit("improve")
reader = await start_agent("reader")
---''' + ONE + r'''
await one("good", change, other("is yours{", "is yours now{"))
got.append(["it runs", "is yours now" in furb.source])
BEGINS = '[*left, *me.given.get("first_programs", ())]'
await one("begins for ever", change, other(BEGINS, "['1'] * 40"))
await one("begins", change, other(BEGINS, "['1', 'await read(\".\")', 'await bash(\"true\")', '4', *left]"))
await one("no python", change, "def (")
await one("a loop", change, other(LOOP, '  while kind == "message": pass\n' + LOOP))
await one("not created", change, other(LOOP, '  if kind == "created": raise ValueError("planted")\n' + LOOP))
await asyncio.gather(*(one("two at once", change, above(f"N{n} = 1\n")) for n in (1, 2)))
await one("what no model reads", change, furb.source + "\n# below\n")
await one("the same", change, furb.source)
await one("no such kit", change, "x = 1", "nobody")
await one("a default kit", change, kits["memory"].source + "\n# one\n", "memory")
await one("a kit asked for", change, kits["improve"].source + "\ndef more():\n  'More.'\n  return 41\n", "improve")
---
answer(json.dumps(got + [["the new verb", more()], ["told", [t[0] for t in history if "is changed" in t[0]]], ["read", "\n".join(t[1] for t in history if t[0] in ("kit improve", "from kit improve"))]]))'''
LATE = r'''await kit("improve")
reader = await start_agent("reader")
---''' + ONE + r'''
await one("as it is taken", change, src + f"\nimport time\nif time.time() > {time.time() + 0.02}: raise ValueError('too late')\n")
got.append(["it is back", furb.source == src])
await one("later", change, other(LOOP, '  if "PLANTED" in str(words): raise ValueError("a rare fault")\n' + LOOP))
answer(json.dumps(got))
---
pass'''
CACHE = r'''if asking.get().id != "room":
  k = globals().get("k", 0) + 1
  if k == 1: await kit("improve")
  if k in (2, 3, 6): await replace_code(furb.source.replace("\n# What follows is in no text", f"\n# step {k}\n\n# What follows is in no text"))
  if k == 4: forget([], "what was")
  if k == 7: answer("[]")
  print(k)'''

class Session(kills.Session): shares = True

def session(case, words):
  """A session of the real daemon that played these words, with what the last of them answered."""
  s = Session(kills.TMP / f"furb-changes/{os.getpid()}-{case}", 1)
  (s.folder / "h/kits/scripted/words").write_text(words)
  s.start()
  try:
    s.until("door", 120, lambda: to_inbox(s, "check", {"key": "task", "ask": "work", "answer_type": "str"}))
    [(said,)] = s.until("answered", 120, lambda: s.rows("select said from entry where kind = 'answer' and cause > 0"))
  except Exception:
    s.end()
    raise
  return s, json.loads(json.loads(said)[3])

def to_inbox(s, who, event):
  with socket.socket(socket.AF_UNIX) as link:
    try: link.connect(str(s.place / "socket"))
    except OSError: return False
    link.sendall(f"{json.dumps({'who': who})}\n{json.dumps({'to': '', **event})}\n".encode())
    link.settimeout(20)
    return bool(link.recv(1))

def test_on_past(wrong):
  s, got = session("test_on_past", TRIAL)
  got = dict(got)
  for label, part in {"same": None, "other words": None, "a new kit": None, "another memory": None, "no python": "SyntaxError", "an ask rests": "waits for nothing", "the room is deaf": "no model was asked",
      "a raise": "planted", "a loop": "fuel", "not created": "planted", "a kit that raises": "planted"}.items():
    broke = got[label]["broke"] if isinstance(got[label], dict) else got[label]
    if broke if part is None else part not in str(broke): wrong.append(f"{label}: {broke}")
  if "nobody" not in str(got["no such agent"]): wrong.append(f"no such agent: {got['no such agent']}")
  differ = {label: got[label]["differ"] > 0 for label in ("same", "other words", "another memory")}
  if differ != {"same": False, "other words": True, "another memory": True}: wrong.append(f"calls differ: {differ}")
  s.until("end of each call", 20, lambda: s.rows("select 1 where not exists (select 1 from call)"))
  if left := [p.name for p in (s.place / "main/jobs").iterdir() if p.name.startswith("try")]: wrong.append(f"trials left {left}")
  return s

def change(wrong):
  s, got = session("change", CHANGE)
  root, all_ = s.folder / "root", dict(got)
  engine, memory = root / "crates/furb-agent/text/engine.py", root / "kits/memory/agent.py"
  for label, part in {"good": "engine.py", "begins for ever": "more than 32 programs", "begins": "engine.py", "no python": "SyntaxError", "a loop": "fuel", "not created": "in a new agent", "the same": "engine.py", "what no model reads": "engine.py", "no such kit": "kit.toml", "a default kit": "memory/agent.py", "a kit asked for": "improve/agent.py"}.items():
    if part not in str(all_[label]): wrong.append(f"{label}: {all_[label]}")
  twice = sorted("holds another text" in said for label, said in got if label == "two at once")
  if twice != [False, True]: wrong.append(f"two at once: {[said for label, said in got if label == 'two at once']}")
  if (all_["it runs"], all_["the new verb"]) != (True, 41): wrong.append(f"the new texts do not run: {all_}")
  if all_["told"] != ["furb is changed"]: wrong.append(f"of the changes that did not fail one alone is in what a model reads, and told is {all_['told']}")
  if "more(): More." not in all_["read"]: wrong.append(f"the new verb of a kit is not told: {all_['read'][-300:]}")
  def named(kit): return json.loads((s.place / "texts.json").read_text())[kit]["now"]
  def told(): return [json.loads(x)[1:] for x, in s.rows("select said from entry where kind = 'untaken'")]
  if engine.read_text() != named("") or memory.read_text() != named("memory"): wrong.append("the files hold another text than texts.json names")
  text = memory.read_text()
  def taken(mark): return all(s.rows(f"select 1 from entry where said like '%{mark}%' and kind = 'kit' and undone is null", agent) for agent in ("main", "reader"))
  with socket.socket(socket.AF_UNIX) as window:  # while somebody is there, the files are looked at
    window.connect(str(s.place / "socket")); window.sendall(b'{"who": "check", "entries": {}}\n')
    s.until("reader awake", 60, lambda: to_inbox(s, "check", {"to": "reader", "key": "up", "say": "a message"}))  # one that sleeps hears of an edit when it wakes
    began = time.monotonic(); memory.write_text(text + "\n# by hand\n")
    s.until("edit by hand in both agents", 10, lambda: taken("# by hand"))
    print(f"an edit by hand came after {time.monotonic() - began:.1f} s")
    memory.write_text("this is no python\n")
    s.until("word about the bad edit", 10, lambda: any(os.path.realpath(path) == os.path.realpath(memory) and "Error" in why for path, why in told()))
  if "# by hand" not in named("memory"): wrong.append("a bad edit took the place of the text that runs")
  s.end(); s.start(); s.until("door", 60, lambda: to_inbox(s, "check", {"key": "again", "say": "a message"})); time.sleep(1.5)
  if len(told()) != 1: wrong.append(f"after a start the bad edit was told again: {told()}")
  (root / "crates/furb-agent/text").rename(root / "away"); to_inbox(s, "check", {"key": "away", "say": "while the texts are away"}); time.sleep(1.5)
  if s.daemon.poll() is not None: wrong.append("the daemon ended while its texts were away for a moment")
  (root / "away").rename(root / "crates/furb-agent/text")
  s.end(); memory.write_text(text + "\n# while it was off\n"); s.start()
  for agent in "main", "reader": s.until("door", 60, lambda: to_inbox(s, "check", {"to": agent, "key": f"wake {agent}", "say": "a message"}))  # one that sleeps hears of it when it wakes
  s.until("edit while furb was off", 60, lambda: taken("# while it was off"))
  return s

def late(wrong):
  s, got = session("late", LATE)
  engine, first = s.folder / "root/crates/furb-agent/text/engine.py", (kills.ROOT / "crates/furb-agent/text/engine.py").read_text()
  got = dict(got)
  if "too late" not in got["as it is taken"] or not got["it is back"]: wrong.append(f"a text that fails as it is taken: {got}")
  if engine.read_text() == first: wrong.append("the text that fails later was never taken, so this case shows nothing")
  to_inbox(s, "ada", {"key": "bad", "say": "PLANTED"})
  s.until("message in the log", 20, lambda: s.rows("select 1 from log where key like '% bad' and undone is null"))
  s.until("word to its maker", 20, lambda: s.rows("select 1 from entry where kind = 'message' and said like '%is back in each agent%' and said like '%a rare fault%'"))
  if engine.read_text() != first or json.loads((s.place / "texts.json").read_text())[""]["now"] != first: wrong.append("the text before is not back in its file and in texts.json")
  for agent in "main", "reader":
    ran = s.rows("select said from entry where kind = 'furb' and undone is null order by row desc limit 1", agent)
    if (json.loads(ran[0][0])[1] if ran else first) != first: wrong.append(f"{agent} runs the text that failed")  # one that slept meanwhile heard of neither text
  return s

def overtaken(wrong):
  """While the engine before one that failed was tried on the same event, a repair came. That one was thrown out, and the one that had failed ran again."""
  s, _ = session("overtaken", "answer('[]')\n---\npass")
  engine, head = s.folder / "root/crates/furb-agent/text/engine.py", "  match [kind, *words]:"
  first = engine.read_text()
  # The one before takes some seconds for that event, so the repair is in use before its trial ends.
  slow = first.replace(head, f'  if "PLANTED" in str(words): [sum(range(10 ** 6)) for _ in range(60)]\n{head}')
  bad, repair = first.replace(head, f'  if "PLANTED" in str(words): raise ValueError("a rare fault")\n{head}'), first + "\n# the repair\n"
  if first in (slow, bad): wrong.append("the engine has no such line, so no fault is planted"); return s
  def now(): return json.loads((s.place / "texts.json").read_text())[""]["now"]
  with socket.socket(socket.AF_UNIX) as window:  # while somebody is there, the files are looked at
    window.connect(str(s.place / "socket")); window.sendall(b'{"who": "check", "entries": {}}\n')
    for text in slow, bad: engine.write_text(text); s.until("engine in use", 30, lambda text=text: now() == text)
    engine.write_text(repair); to_inbox(s, "ada", {"key": "bad", "say": "PLANTED"})
    s.until("repair in use", 30, lambda: now() == repair)
    s.until("event in the log", 60, lambda: s.rows("select 1 from log where key like '% bad' and undone is null"))
    time.sleep(1)
  if now() != repair or engine.read_text() != repair: wrong.append(f"the repair is gone, and what runs is {'the one that failed' if now() == bad else 'the one before it' if now() == slow else 'another one'}")
  return s

def read(path):
  """The text of a file, or nothing when the daemon takes it away at this moment."""
  try: return path.read_text()
  except FileNotFoundError: return ""

def cache(wrong):
  s, _ = session("cache", CACHE)
  asks = [json.loads(text) for job in sorted((s.place / "main/jobs").glob("reply*"), key=lambda job: int(job.name.split("reply")[1])) if (text := read(job / "ask.json"))][:7]
  held = [[k for k in (2, 3, 6) if f"# step {k}" in ask["system"]] for ask in asks]
  # The daemon keeps the folders of the last replies alone.
  n = len(asks)
  if n < 4: wrong.append(f"only {n} replies stand, so this case shows nothing")
  if held != ([[]] * 4 + [[2, 3]] * 3)[-n:] or len({ask["system"] for ask in asks}) != 2: wrong.append(f"the text before the turns moved with no forget: {held}")
  told = [sum(name == "furb is changed" for name, _ in ask["history"]) for ask in asks]
  if told != [0, 0, 1, 2, 0, 0, 1][-n:]: wrong.append(f"a change stands as so many turns: {told}")
  return s

def run(case):
  wrong, s = [], None
  try:
    s = case(wrong)
    s.until("end of each job", 20, lambda: s.rows("select 1 where not exists (select 1 from call where name not like 'ask%')"))
  except Exception as why: wrong.append(f"{type(why).__name__}: {why}")
  if s:
    s.end()
    wrong += s.wrong
    if not wrong: shutil.rmtree(s.folder)
  return [f"{case.__name__}: {w}" for w in wrong]

if __name__ == "__main__":
  cases = {f.__name__: f for f in (test_on_past, change, late, overtaken, cache)}
  if unknown := set(sys.argv[1:]) - cases.keys(): sys.exit(f"no case {sorted(unknown)}: the cases are {[*cases]}")
  picked = [cases[name] for name in sys.argv[1:] or cases]
  with concurrent.futures.ThreadPoolExecutor(len(picked)) as pool: wrong = [w for some in pool.map(run, picked) for w in some]
  print("\n".join(w[:1500] for w in wrong) or f"{len(picked)} cases hold")
  sys.exit(bool(wrong))
