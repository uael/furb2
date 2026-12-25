"""changes: does furb change itself as it says? Scripts play on the real daemon. Each text that an agent or a person writes into its file must be
taken or left out, tell so, and leave what stands here. Each text that must be left out is a control of what refuses it.

  python3 xtask/check/changes.py [CASE...]    each case, or some: change, rare, cache"""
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

ENGINE, LOOP = "crates/furb-agent/text/engine.py", "  match [kind, *words]:"
ONE = r'''
got = []
async def puts(label, text, path="crates/furb-agent/text/engine.py", then="true"):
  await bash(f"cat > new.py && mv new.py ../root/{path}; {then}", text)
  got.append([label, str(await reload())])
LOOP = "  match [kind, *words]:"
def other(old, new):
  if old not in furb.source: raise Refused(f"the engine holds this no more, so the fault is not planted: {old}")
  return furb.source.replace(old, new)
'''
CHANGE = r'''await kit("guard")
reader = await start_agent("reader")
---''' + ONE + r'''
await puts("good", good := other("Put a text in your next turn.", "Put a text in your turn that comes."))
got.append(["it runs", "your turn that comes" in furb.source])
await puts("no python", "def (", then="sleep 1.2")  # a look by itself meets it while this command runs, before the call. Told of it twice, the model would be asked beside this program, and its next words be lost
await puts("a raise", good + "\nraise ValueError('planted')\n")
await puts("a loop", good + "\nwhile True: pass\n")
await puts("not created", good.replace(LOOP, '  if kind == "created": raise ValueError("planted")\n' + LOOP))
got.append(["it still runs", furb.source == good])
await puts("what no model reads", good + "\n# below\n")
await puts("the same", good + "\n# below\n")
await puts("a default kit", kits["memory"].source + "\n# one\n", "kits/memory/agent.py")
await puts("a kit asked for", kits["guard"].source + "\ndef more():\n  'More.'\n  return 41\n", "kits/guard/agent.py")
---
answer(json.dumps(got + [["the new verb", more()], ["told", [t[0] for t in history if "is changed" in t[0]]], ["read", "\n".join(t[1] for t in history if t[0] in ("kit guard", "from kit guard"))]]))'''
CACHE = r'''if asking.get().id != "room":
  k = globals().get("k", 0) + 1
  if k in (2, 3, 6):
    await bash("cat > new.py && mv new.py ../root/crates/furb-agent/text/engine.py", furb.source.replace("\n# What follows is in no text", f"\n# step {k}\n\n# What follows is in no text"))
    await reload()
  if k == 4: forget([], "what was")
  if k == 7: answer("[]")
  else: print(k)  # a word after the answer asks once more, and the reply to that took the place of an older one here'''

class Session(kills.Session): shares = True

def session(case, words):
  """A session of the real daemon that played these words, with what the last of them answered."""
  s = Session(kills.TMP / f"furb-changes/{os.getpid()}-{case}", 1)
  (s.folder / "h/kits/scripted/words").write_text(words)
  s.start()
  try:
    s.until("door", 120, lambda: to_inbox(s, "check", {"key": "task", "ask": "work", "answer_type": "str"}))
    [(said,)] = s.until("answered", 120, s.given)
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

def awake(s, *agents):
  """Keep these agents awake, by a word in each three seconds: one that sleeps hears of an edit when it wakes, and a slow machine tries a text for longer than a sandbox stays open."""
  for agent in agents: to_inbox(s, "check", {"to": agent, "key": f"up {agent} {time.monotonic() // 3:.0f}", "say": "a message"})
  return True

def change(wrong):
  s, got = session("change", CHANGE)
  root, all_ = s.folder / "root", dict(got)
  engine, memory = root / "crates/furb-agent/text/engine.py", root / "kits/memory/agent.py"
  for label, part in {"good": "now anew: furb", "no python": "SyntaxError", "a raise": "planted", "a loop": "fuel", "not created": "planted", "what no model reads": "now anew: furb", "the same": "nothing changed", "a default kit": "now anew: the kit memory", "a kit asked for": "now anew: the kit guard"}.items():
    if part not in all_[label]: wrong.append(f"{label}: {all_[label]}")
  if (all_["it runs"], all_["it still runs"], all_["the new verb"]) != (True, True, 41): wrong.append(f"the new texts do not run: {all_}")
  if all_["told"] != ["furb is changed"]: wrong.append(f"of the changes that did not fail one alone is in what a model reads, and told is {all_['told']}")
  if "more(): More." not in all_["read"]: wrong.append(f"the new verb of a kit is not told: {all_['read'][-300:]}")
  def named(kit): return s.held()[kit]
  def told(): return [why for path, why in (json.loads(x)[1:] for x, in s.rows("select said from entry where kind = 'untaken'")) if os.path.realpath(path) == os.path.realpath(memory)]
  if engine.read_text() != named("") or memory.read_text() != named("memory"): wrong.append("the files hold another text than the agent runs")
  text = memory.read_text()
  def taken(mark): return all(s.rows(f"select 1 from entry where said like '%{mark}%' and kind = 'kit' and undone is null", agent) for agent in ("main", "reader"))
  with socket.socket(socket.AF_UNIX) as window:  # while somebody is there, the files are looked at
    window.connect(str(s.place / "socket")); window.sendall(b'{"who": "check", "entries": {}}\n')
    s.until("reader awake", 60, lambda: to_inbox(s, "check", {"to": "reader", "key": "up", "say": "a message"}))
    began = time.monotonic(); memory.write_text(text + "\n# by hand\n")
    s.until("edit by hand in both agents", 30, lambda: awake(s, "main", "reader") and taken("# by hand"))
    print(f"an edit by hand came after {time.monotonic() - began:.1f} s")
    memory.write_text("this is no python\n")
    s.until("word about the bad edit", 30, lambda: any("Error" in why for why in told()))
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

def rare(wrong):
  """An engine that runs and fails at one word later, with no furb before it: that step alone is undone, and the session goes on."""
  s, _ = session("rare", "answer('[]')")
  engine = s.folder / "root" / ENGINE
  bad = (first := engine.read_text()).replace(LOOP, f'  if "PLANTED" in str(words): raise ValueError("a rare fault")\n{LOOP}')
  if bad == first: wrong.append("the engine has no such line, so no fault is planted"); return s
  with socket.socket(socket.AF_UNIX) as window:  # while somebody is there, the files are looked at
    window.connect(str(s.place / "socket")); window.sendall(b'{"who": "check", "entries": {}}\n')
    engine.write_text(bad); s.until("engine in use", 30, lambda: awake(s, "main") and s.held()[""] == bad)
    to_inbox(s, "ada", {"key": "bad", "say": "PLANTED"})
    s.until("undone step", 30, lambda: s.rows("select 1 from log where undone like '%a rare fault%'"))
  to_inbox(s, "ada", {"key": "next", "ask": "are you there", "answer_type": "str"})
  s.until("answer after it", 60, lambda: len(s.given()) == 2)
  if s.rows("select count(*) from entry where kind = 'message' and said like '%PLANTED%'") != [(1,)]: wrong.append("the word that failed does not stand there once")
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
  cases = {f.__name__: f for f in (change, rare, cache)}
  if unknown := set(sys.argv[1:]) - cases.keys(): sys.exit(f"no case {sorted(unknown)}: the cases are {[*cases]}")
  picked = [cases[name] for name in sys.argv[1:] or cases]
  with concurrent.futures.ThreadPoolExecutor(len(picked)) as pool: wrong = [w for some in pool.map(run, picked) for w in some]
  print("\n".join(w[:1500] for w in wrong) or f"{len(picked)} cases hold")
  sys.exit(bool(wrong))
