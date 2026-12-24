import json, shlex

LINES = {"/pane npm run dev": {"command": "npm run dev"}, "/pane side=tab git diff": {"command": "git diff", "side": "tab"}, "/open_on_desktop a shot.png": {"what": "a shot.png"}, "/bring_back red door": {"session": "red door"}, "/hand_on shop all that is open": {"session": "shop", "work": "all that is open"}}
WRITES = {"furb sessions --json": '{"sessions": []}', "ask 'Another session": "I have it"}
PROGRAMS = ["p = Pane('block:1'); await p.type('x'); await p.press('ctrl+c'); await p.screen(grep('x'))", "print(await Pane('block:1').ended())", "await open_on_desktop('a.png')"]

def panes_(texts, Walk):
  """A pane begins beside the window with the command of the agent and no focus, what it says of its end becomes the exit code, and a side that Rex does not know is refused with those that it knows."""
  w = Walk(texts, ["rex"]); w.step("ask", "ask99", "int", "work", [])
  does = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  runs = lambda: [(n, a[2][0]) for n, a in w.open.items() if a[0] == "bash"]
  read = lambda: "\n".join(t[1] for t in w.furb.history + w.furb.inbox if t[0].startswith("from "))
  does("p = await pane('make it', 'below'); print('ended with', await p.ended())")
  [(n, command)] = runs()
  if "--split=below" not in command or "--focus=false" not in command or "make it' sh" not in command: return f"it runs {command}"
  w.give(n, [0, "block:7\n"]); [(n, command)] = runs()
  if "rex wait" not in command or "block:7" not in command: return f"for its end it runs {command}"
  w.give(n, [0, '{"exit_code": 3}'])
  if "ended with 3" not in read(): return f"it reads {read()}"
  w.say(""); does("await pane('x', side='under')")
  if runs() or "right, left, above, below or tab" not in read(): return f"a wrong side runs {runs()} and says {read()[-300:]}"

def back_(texts, Walk):
  """A session comes back in a pane with its name, also when somebody says how its id begins, and with no focus. A word that fits none opens nothing."""
  w = Walk(texts, ["rex"]); w.step("ask", "ask99", "int", "work", [])
  rows = json.dumps({"sessions": [{"id": "0123456789ab", "name": "red door"}, {"id": "9876543210ab-77", "name": "blue"}], "wrong": []})
  runs = lambda: [(n, a[2][0]) for n, a in w.open.items() if a[0] == "bash"]
  for word, label in ("0123", "red door"), ("77", "blue"), ("an older name", "an older name"):
    w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [f"p = await bring_back({word!r}); print('it is', p)", 100])
    for n, command in runs(): w.give(n, [0, rows if "--json" in command else "model = x"])
    [(n, command)] = runs()
    if f"--label={shlex.quote(label)}" not in command or "exec furb --in" not in command or word not in command or "--focus=false" not in command: return f"for {word} it runs {command}"
    w.give(n, [0, "block:7"])
    if "it is Pane('block:7')" not in str(w.furb.inbox + w.furb.history): return "it gives no pane"
  w.say(""); w.give(next(n for n, a in w.open.items() if a[0] == "reply"), ["await bring_back('none')", 100])
  for n, command in runs(): w.give(n, [0, rows] if "--json" in command else [1, "furb: no session has the name none"])
  if runs() or "no session has the name none" not in str(w.furb.inbox + w.furb.history): return f"a word that fits none runs {runs()}"

def hands_(texts, Walk):
  """All work goes to another session, and the panes of this one close once that one says that it has it: not while an agent or a command here has work, and not when it asks for more."""
  w = Walk(texts, ["rex"]); said, step = [], w.kernel.step
  def hears(data): got = step(data); said.extend((c[3], c[4]) for c in json.loads(got)["calls"] if c[0] == "say"); return got
  w.kernel.step = hears
  w.step("ask", "ask99", "int", "work", [])
  own, open_ = {"name": w.furb.me.name, "asks": {"room": {}, "ask99": {}}}, lambda kind: [n for n, a in w.open.items() if a[0] == kind]
  def hand(before="", agents=(), answer=None, more=""):
    w.say(""); w.give(open_("reply")[-1], [before + "print('it says', await hand_on('red door', 'the list'" + more + "))", 100])
    [n] = open_("talk"); w.give(n, [own, *agents])
    asks_ = [n for n in open_("bash") if "furb --in 'red door' ask" in w.open[n][2][0]]
    if answer is None: return asks_
    if "the list" not in w.open[asks_[0]][2][1]: return ["the work is not told"]
    w.give(asks_[0], [0, answer])
  read = lambda: str(w.furb.inbox + w.furb.history)
  if hand(agents=[{"name": "ada", "asks": {"room": {}, "ask3": {}}}]) or "ada has work" not in read(): return "it goes while another agent has work"
  if hand(agents=[{"name": "bob", "asks": {"room": {}}}, {"name": "cy", "ended": True, "asks": {"ask3": {}}}], answer="Which list?") or "Which list?" not in read(): return f"what is missing is not told: {read()[-600:]}"
  if hand("b = bash('make')\n") or "still runs" not in read(): return "it goes while a command runs"
  if hand("b = bash('make')\n", more=", leave=True", answer="Not yet.") or "Not yet." not in read(): return "what runs cannot be left here"
  for n in open_("bash"): w.give(n, [0, ""])
  if any(about == "/" for about, _ in said): return f"a pane closes too early: {said}"
  if hand(answer="I have it, and go on.") or ("/", "/close_pane red door") not in said or "it says I have it" not in read(): return f"it closes no pane: {said}"

SCENES = {"a pane and its end": panes_, "a session comes back in a pane": back_, "the work goes to another session": hands_}
PLANTS = [
  ("a pane takes the keys of the person", '"true" if focus else "false"', '"false" if focus else "true"'),
  ("a session comes back with its id as a name", "begins[0] if len(begins) == 1 else session", "session"),
  ("a word that fits no session opens a pane", 'bash(f"furb --in {word} config model", timeout=30)', 'bash(f"furb --in {word} config model", timeout=30, ok=None)'),
  ("the work goes while another agent works", 'set(one.get("asks") or {}) - {"room"}', "False"),
  ("the work goes while a command runs", "if (busy or open_) and", "if busy and"),
  ("a pane closes before the other one has the work", 'if not re.match(r"\\W*I have it\\b", said, re.I)', "if False"),
  ("the end of a pane is that of rex", "return int(found[1])", "return 0"),
  ("a wrong side opens somewhere", 'if side not in ("", "right"', 'if False and side not in ("", "right"'),
]

def in_a_pane(w):
  """ctrl+o, the menu of an agent and /beside open it in a pane of Rex as one more window of the session, where a typed word reaches that agent. It gets one
  pane, the setting opens another below it with no focus, and a Rex that does not answer is told."""
  import json, pathlib, runpy, time
  tried = runpy.run_path(str(pathlib.Path(in_a_pane.__code__.co_filename).with_name("try.py")))  # its stand-in for the command rex
  bin_, settings = w.base / "bin", w.base / "home/furb.toml"
  bin_.mkdir(exist_ok=True); (bin_ / "rex").write_text(tried["WORLD"]); (bin_ / "rex").chmod(0o755)
  desk = tried["Desk"](str(w.base), "", str(bin_))
  w.until("to main +script"); w.type("/start_agent writer\r"); w.until("2 agents"); w.kill()
  settings.write_text(settings.read_text() + "kits.rex.on = true\n")
  w.size, w.env = (170, 45), {**desk.env, "REX_BLOCK": "block:me"}; w.open(); w.until("writer +(idle +)?(now|\\d+[ms])")
  def comes(holds, what):
    end = time.monotonic() + 20
    while not holds(desk.now):
      assert time.monotonic() < end, f"{what}: {desk.now}\n{w.text()}"
      w.read(0.05)
  w.until("⌃O in a pane"); w.type("\x0f"); w.until("Open an agent in a pane"); w.type("\r")
  comes(lambda now: now["made"], "the key opened no pane")
  (block, how, words), = desk.now["made"]
  assert how == "right" and words[-2:] == ["--agent", "writer"] and desk.now["focus"] == block, desk.now
  pane = type(w)(w.base, run=["/usr/bin/env", *(f"{key}={value}" for key, value in desk.env.items()), f"REX_BLOCK={block}", *words])
  pane.until("Message writer"); pane.type("hello\r"); pane.until("heard")
  assert [json.loads(line)[4] for line in w.rows("select said from entry where kind = 'message'", "writer")] == ["hello"], "what he typed in the pane did not reach the agent once"
  pane.type("\x0f"); pane.until("you are already in the pane of writer")
  def again(act, what):
    desk.put({**desk.now, "focus": "block:me"}); act()
    comes(lambda now: now["focus"] == block or len(now["made"]) > 1, f"{what} did not go to the pane that stands")
    assert len(desk.now["made"]) == 1, f"{what} opened a second pane: {desk.now}"
  again(lambda: w.type("/beside writer\r"), "the command")
  def menu(): w.press(*w.find("writer +(idle +)?(now|\\d+[ms])"), 2); w.until("open it in a pane"); w.press(*w.find("open it in a pane"))
  again(menu, "the menu")
  desk.put({**desk.now, "focus": "block:me"})
  settings.write_text(settings.read_text() + 'kits.rex.agents = ["writer", "helper"]\n')
  w.type("/start_agent helper\r"); comes(lambda now: len(now["made"]) > 1, "the setting opened no pane")
  for one in w, pane: one.rest(1)
  _, (_, how, words) = desk.now["made"]
  assert (how, words[-1], desk.now["focus"]) == ("below", "helper", "block:me"), desk.now
  (w.base / "down").touch(); w.type("/beside helper\r"); w.until("Rex could not open a pane: .*cannot connect")

def another(w):
  """The words of the text of pane() open another session for him in a pane: in its folder, with the model that he names, and the agent says that it is ready once he can type there. Nothing changes in the session and the settings of here."""
  import os, pathlib, re, time
  text = pathlib.Path(another.__code__.co_filename).with_name("agent.py").read_text()
  way = re.search(r'for a person is pane\("(.+?)"\), ready once its screen says "(.+?)"', text)
  assert way, "the text of pane() no longer says how another session opens"
  command = way[1].replace("../shop", str(w.base / "shop")).replace("opus/high", "script/high")
  assert "script/high" in command and "shop" in command, command
  bin_, made, shown, settings = w.base / "bin", w.base / "made", w.base / "shown", w.base / "home/furb.toml"
  bin_.mkdir(exist_ok=True); (w.base / "shop").mkdir(); shown.write_text("")
  own = w.base / "own"; own.mkdir(); (own / "furb").symlink_to(w.furb)  # a pane has the PATH of a login, and that one leads to no furb
  (bin_ / "rex").write_text(f"""#!/bin/sh
case "$1 $2" in
  "block inspect") ;;
  "split -b") while [ "$1" != -- ]; do shift; done; shift; printf '%s\\0' "$@" > {made}.part; mv {made}.part {made}; echo block:2 ;;
  capture*) cat {shown} ;;
  *) echo "this stand-in knows no rex $*" >&2; exit 1 ;;
esac
""")
  (bin_ / "rex").chmod(0o755)
  w.until("to main +script"); w.kill()
  (w.base / "home/kits/script/words").write_text(f"""p = await pane({command!r})
while {way[2]!r} not in str(await p.screen()): await asyncio.sleep(0.2)
say("the other session is " + "ready")""")
  settings.write_text(settings.read_text() + "kits.rex.on = true\n"); was = settings.read_text()
  w.env = {"PATH": f"{bin_}:{own}:{os.environ['PATH']}", "REX_BLOCK": "block:me"}; w.daemon(); w.open()
  w.until("to main +script"); w.type("open it\r")
  end = time.monotonic() + 30
  while not made.exists():
    assert time.monotonic() < end, f"no pane came:\n{w.text()}"
    w.read(0.05)
  w.rest(1); assert "session is ready" not in w.text(), "it is told as ready before it stands"
  pane = type(w)(w.base, run=["/usr/bin/env", f"PATH={bin_}:{os.environ['PATH']}", "REX_BLOCK=block:2", f"FURB_HOME={w.base / 'home'}", f"FURB_ROOT={os.environ.get('FURB_ROOT') or pathlib.Path(another.__code__.co_filename).parents[2]}", *made.read_text().split("\0")[:-1]])
  pane.until("shop"); pane.until("to main +script +high"); shown.write_text(pane.text())
  w.until("the other session is ready"); w.until("to main +script"); assert "script  high" not in w.text(), w.text()
  assert len(list((w.base / "home/sessions").glob("*/main"))) == 2, "the other one is no session of its own"
  assert settings.read_text() == was, "his settings changed"

def one_name(w):
  """A new name of the session is that of its pane, and one that he gives in Rex is that of the session. An agent brings a session back by its older name, and at its hour a
  report opens in a pane: both leave the focus and his draft. Once another session has the work the pane closes, but not over a draft."""
  import os, pathlib, runpy, subprocess, time
  tried = runpy.run_path(str(pathlib.Path(one_name.__code__.co_filename).with_name("try.py")))
  bin_, settings = w.base / "bin", w.base / "home/furb.toml"
  bin_.mkdir(exist_ok=True); (bin_ / "rex").write_text(tried["WORLD"]); (bin_ / "rex").chmod(0o755)  # no furb stands on the PATH, so the session gives its own
  desk = tried["Desk"](str(w.base), "", str(bin_)); w.until("to main +script"); w.kill()
  (w.base / "home/kits/script/words").write_text("""async def report(): await pane("echo it is all well", label="report")
await bring_back("red door"); await schedule(report, after="3s")
say("The hour " + "is set.")""")
  settings.write_text(settings.read_text() + "kits.rex.on = true\nkits.schedule.on = true\n")
  w.size, w.env = (120, 40), {**desk.env, "REX_BLOCK": "block:me"}; w.daemon(); w.open(); w.until("to main +script")
  root = os.environ.get("FURB_ROOT") or str(pathlib.Path(one_name.__code__.co_filename).parents[2])
  def furb(*words):
    got = subprocess.run([w.furb, *words], cwd=w.base / "room", env={**os.environ, **desk.env, "FURB_HOME": str(w.base / "home"), "FURB_ROOT": root}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    assert not got.returncode, got.stderr
    return got.stdout
  def comes(holds, what):
    end = time.monotonic() + 20
    while not holds():
      assert time.monotonic() < end, f"{what}: {desk.now}\n{w.text()}"
      w.read(0.05)
  labels, row = lambda: desk.now.get("labels", {}), lambda: json.loads(furb("sessions", "--json"))["sessions"][0]
  furb("sessions", "rename", row()["id"], "red door")
  comes(lambda: labels().get("block:me") == labels().get("window:block:me") == "red door", "the pane has not the name of the session")
  desk.label(me="blue door"); comes(lambda: (row()["name"], row()["named"]) == ("blue door", "person"), "the session has not the name of the pane")
  w.type("go\r"); w.until("The hour is set"); w.type("a draft of mine")
  comes(lambda: len(desk.now["made"]) == 2, "no report came at its hour")
  (back, _, words), (report, _, said) = desk.now["made"]
  assert "exec furb --in 'red door'" in " ".join(words) and labels()[back] == "red door", (words, labels())
  assert "echo it is all well" in " ".join(said) and labels()[report] == "report", (said, labels())
  w.rest(1); assert desk.now["focus"] == "block:me" and "a draft of mine" in w.text(), (desk.now, w.text())
  gone = "/run say('/close_pane shop', about='/')"
  furb("say", gone); w.until("goes on in shop"); w.rest(1); assert any("block:me" in tab for tab in desk.now["tabs"]), "the pane closed over a draft"
  w.type("\x15"); w.rest(0.5); furb("say", gone); comes(lambda: not any("block:me" in tab for tab in desk.now["tabs"]), "the pane stays")

WINDOWS = {"one_name": ('say("heard")', one_name), "another": ('say("heard")', another), "in_a_pane": ('say("heard")', in_a_pane)}
WINDOW_PLANTS = {"one_name": ("  if state(\"draft\").text: return notice(f", "  if False: return notice(f"), "in_a_pane": ("  tell([agent], open=agent)", "  pass")}
