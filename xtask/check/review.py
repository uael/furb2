"""review: the faults that a review of furb found on b94e48c by hand, each played on the real program.

It found 13. Five stand where their law is judged at each moment: a wait with no end, a request with no answer and a `furb ask` that nobody
ends in xtask/check/silent.py, the answer of another agent in xtask/check/sent.py, and a call that nothing answers and a command that wakes a model in
xtask/check/doors.py. The others are here.

  python3 xtask/check/review.py [name...]
  python3 xtask/check/review.py --plant [name...]    the control: the furb of f5303fb, on which each of them must break"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.review]
# when = "asked"
# builds = true
# ///
import json, os, socket, subprocess, sys, time
import breaks
from breaks import case, law

OLD = "f5303fb"  # it has these faults still, and the first words that this check can speak: b94e48c spoke others
breaks.CASES.clear()

def run(s, code, to="main", most=30):
  """What a person reads as the value of a command."""
  return heard(s, s.send({"key": f"run{time.monotonic_ns()}", "to": to, "command": code})[0], to, most)

def heard(s, got, to="main", most=30):
  law("kept" in got, got)
  name = f"command{got['row']}"
  return s.until(f"value of {name}", most, lambda: [said[4:] for said in s.said("say", to) if said[1] == said[3] == name])[0][0]

@case
def child(s):
  """An agent that was stopped with the one that asked it went on after a kill, and changed files."""
  law(run(s, "/start_agent kid") == "kid", "no agent kid")
  met = 0
  for n in range(8):
    id = run(s, f"""/run q = ask(str, "child", "kid", first_programs=['await asyncio.sleep(1.5); await write("receipt{n}", "ran"); answer("done")']); q.id""")
    s.until("the wait of the child", 20, lambda: s.rows("select 1 from life where waits like '%clock%'", "kid"))
    stops = lambda agent: len(s.rows("select 1 from entry where kind = 'stop'", agent))
    before, link = stops("main"), socket.socket(socket.AF_UNIX)
    link.connect(str(s.place / "socket"))
    # The child computes while the stop is kept, and the kill comes before it can hear of it.
    link.sendall("".join(json.dumps(line) + "\n" for line in ({"who": "check"}, {"key": f"busy{n}", "to": "kid", "command": "/run sum(i * i for i in range(3000000))"}, {"key": f"stop{n}", "to": "main", "command": f"/stop {id}"})).encode())
    s.until("the stop", 20, lambda: stops("main") > before)
    s.end(); link.close()
    met += stops("main") > stops("kid")
    s.begin_again()
    run(s, "/run await asyncio.sleep(2.5)"); s.rest()
    law(s.file(f"receipt{n}") is None, "the child that was stopped wrote", s.file(f"receipt{n}"))
    if met == 2: return
  law(met, "the child heard of each stop before the kill, so this proves nothing")

@case
def unread(s):
  """A write took away what another person wrote, since a read that had not come back yet counted as read."""
  met = 0
  for n in range(6):
    path = s.work / f"x{n}"
    path.write_text("v1")
    run(s, f"/run x = await read('x{n}'); str(x)")
    path.write_text("v2")
    s.send({"key": f"read{n}", "to": "main", "command": f"/run bg = read('x{n}')"}, {"key": f"edit{n}", "to": "main", "command": f"/run sum(i * i for i in range(500000)); await write('x{n}', 'stale')"})
    s.until("write", 30, lambda: [1 for said in s.said("write") if said[2] == f"x{n}"]); s.rest(30)
    [(wrote,)] = s.rows(f"select max(row) from entry where kind = 'write' and said like '%\"x{n}\"%'")
    [(back,)] = s.rows(f"select max(done.row) from entry done join entry read on read.kind = 'read' and json_extract(done.said, '$[1]') = 'read' || read.row where done.kind = 'done' and read.said like '%\"x{n}\"%'")
    if wrote > back: continue
    met += 1
    law(path.read_text() == "v2", "a write that never saw v2 left", path.read_text())
  law(met, "each read came back before the write, so this proves nothing")

@case
def gone(s):
  """A file that somebody moved away came back when an agent wrote what it had read before."""
  (s.work / "draft").write_text("one\n")
  s.answer(s.ask("a", "t = await read('draft')\nanswer(1)"))
  (s.work / "draft").rename(s.work / "archived")
  got = s.answer(s.ask("b", "try: await write(t.append('two')); got = 'written'\nexcept Refused: got = 'refused'\nanswer(got)"))
  law((got, s.file("draft")) == ("refused", None), "the write is", got, "and the file holds", s.file("draft"))
  got = s.answer(s.ask("c", "await write('draft', 'new')\nanswer(1)"))
  law(s.file("draft") == "new", "a new file of that name holds", s.file("draft"))

@case
def room(s):
  """A stop of the room took away the place in which people talk, and what one said next was refused for ever."""
  before = run(s, "/run list(asks)")
  s.send({"key": "stop", "to": "main", "command": "/stop room"}); s.rest()
  law(run(s, "/run list(asks)") == before, "the asks were", before, "and are", run(s, "/run list(asks)"))
  s.again()
  [got] = s.send({"key": "message", "to": "main", "say": "hello"})
  law("kept" in got, "after it the door says", got)
  s.until("reply", 20, lambda: s.said("reply")); s.rest()

SLOW = """#!{python}
import json, pathlib, time
work = pathlib.Path({work!r})
def tell(text): print(json.dumps({{"text": text}}), flush=True)
{body}
print('{{"done":{{"used":100}}}}', flush=True)
"""

def provider(s, body):
  script = s.folder / "h/kits/scripted/script.py"
  script.write_text(SLOW.format(python=sys.executable, work=str(s.work), body=body))
  script.chmod(0o755)

@case
def off(s):
  """A provider that was turned off while it replied still changed files."""
  provider(s, "(work / 'runs').touch()\ntime.sleep(1.5)\ntell('await write(\"receipt\", \"ran\"); answer(1)')")
  s.send({"key": "one", "to": "main", "ask": "one", "answer_type": "int"})
  s.until("the provider", 20, lambda: s.file("runs") is not None)
  run(s, "/config kits.scripted.on false")
  run(s, "/run await asyncio.sleep(3)")
  law(s.file("receipt") is None, "what was turned off wrote", s.file("receipt"))

@case
def loaded(s):
  """A kit that an agent loaded by hand could not be turned off."""
  law(run(s, "/run await kit('ceiling'); 'ceiling' in kits") == "True", "the kit is not loaded")
  run(s, "/config kits.ceiling.on false")
  law(run(s, "/run 'ceiling' in kits") == "False", "the kit is still there")
  s.rest(); s.again()
  law(run(s, "/run 'ceiling' in kits") == "False", "the kit is there again after a new start")

@case
def shared(s):
  """A stop of one program also ended the command that another one waited for, and that one with it."""
  one = s.ask("a", "job = bash('until [ -e go ]; do sleep 0.1; done; echo ran >> effect')\nawait job\nanswer('first')")
  two = s.ask("b", "while 'job' not in globals(): await asyncio.sleep(0.02)\nsecond = True\nawait job\nanswer('second')")
  s.answer(s.ask("c", "while 'second' not in globals(): await asyncio.sleep(0.02)\nawait asyncio.sleep(0.1)\nanswer(1)"))  # both wait by now
  s.send({"key": "stop", "to": "main", "stop": one}); time.sleep(0.3); (s.work / "go").touch()
  law(s.answer(two) == "second", "the other program gave", s.said("answer"))
  law(s.file("effect") == "ran\n", "the command left", s.file("effect"))

@case
def stream(s):
  """A statement that was whole ran only once the whole reply had come."""
  provider(s, "tell('await write(\"early\", \"ok\")\\n')\nend = time.monotonic() + 5\nwhile not (work / 'early').exists() and time.monotonic() < end: time.sleep(0.02)\ntell(f'answer({(work / \"early\").exists()})')")
  [got] = s.send({"key": "one", "to": "main", "ask": "one", "answer_type": "bool"})
  law(s.answer(f"ask{got['row']}") is True, "nothing ran before the end of the reply")

def main():
  names = [word for word in sys.argv[1:] if word != "--plant"]
  if "--plant" not in sys.argv:
    sys.argv[1:] = names
    return breaks.main()
  at, old = breaks.old_build(OLD)
  furb = str(old / "target/debug/furb")
  got = subprocess.run([sys.executable, "-B", __file__, *names], env={**os.environ, "FURB": furb, "FURB_BIN": furb, "FURB_ROOT": str(old)}, capture_output=True, text=True)
  held = [name for name in names or breaks.CASES if f"\n{name}: " not in "\n" + got.stdout or "proves nothing" in got.stdout.split(f"{name}: ", 1)[1][:1200]]
  print(f"FAULT the control is not seen: on {at} these hold too, or prove nothing: {held}\n{got.stdout[-1500:]}{got.stderr[-1500:]}" if held else f"the control is seen: each of {len(names or breaks.CASES)} breaks on {at}")
  return bool(held)

if __name__ == "__main__": sys.exit(main())
