"""doors: can an agent do all that a person does, and a person all that an agent does?

xtask/check/commands.py runs each function of an agent once in a program and once as a command. This check runs it, and then gives each command that
only a window has in three ways: typed in the window, by say(line, about="/") in a program, and by `furb say`. Each way must show the same in that window.
A command of a window that has no case here is a fault. Keys that move the view or the caret are no action, and are left out.
The walks play no daemon, so the real one is asked too: it must answer each kind of call that furb and its kits send, and a command whose work
goes on behind it must wake no model.

  uv run --no-project -p 3.15 --with pyte python -B xtask/check/doors.py [command of a window ..]

With names it plays these alone, in seconds, such as `copy changes`.
The controls: without the place where a window hears an agent the ways of an agent must fail, and the daemon must refuse a call that nobody knows."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["pyte"]
# [tool.furb.doors]
# when = "rare"
# builds = true
# ///
import multiprocessing, os, pathlib, re, shutil, subprocess, sys, tempfile, time
from breaks import Play
from kills import goes
from names import windows
from window import FURB, ROOT, SCRIPT, Window, around

OWN = sorted({name for name, _ in windows(ROOT)})
KITS = sorted({path.parent.name for _, path in windows(ROOT) if path.name == "window.py" and path.parent.parent.name == "kits"})  # most are off for a new person, and no window has the command of one that is off
HEARS = '      case "say", [to, "/", line]'
# What is given, what the window then shows, and whether esc takes it away. COPIED is a text on the clipboard, and None the end of the window. One session plays them in this order:
# /copy comes first, since it takes the last words of an agent and each command after it is answered with some,
# /claude_login stands near the end, since what an agent may not do for a person comes back into his input,
# and /new and /demo right before the end, since the window then goes to that session. An agent begins both too, and only a key of his goes there.
COPIED = "copied 5 characters"
ANEW = "the window begins anew"  # no word says so, and the page of before stays until the next one is there: the kit of this check says it in each sandbox
BEGINS = b"]2;BEGAN"
WAITS = "tab to choose|tab or click to answer|tab +use this view"  # a question that no key of this person opened takes none of his keys before that
CASES = {
  "copy": ("/copy", COPIED, False), "graph": ("/graph", "Graph +1 agent", True), "export": ("/export", r"copied \d+ messages? as Markdown", False), "resume": ("/resume", "there is nothing to resume", False), "stop": ("/stop", "Stopped sleep 60", False), "find": ("/find heard", "older .*newer", True),
  "close_pane": ("/close_pane", "in no pane of Rex", False), "spending": ("/spending", r"Today +7 days", True),
  "import": ("/import", "Search what furb can take over", True), "openrouter_login": ("/openrouter_login", r"OpenRouter +ready", True),
  "context": ("/context", "■ Engine", False), "repair_furb": ("/repair_furb", "does not repair itself in this session", True), "config": ("/config", "Memory limit per command", True), "dictate": ("/dictate", "kits.dictation", True), "claude_accounts": ("/claude_accounts", "Add an account", True),
  "pin": ("/pin", "This session stays at the top of its list", False), "group": ("/group Big barn", "This session stands in the group Big barn", False),
  "tasks": ("/tasks", "Find or add a task", True), "wishes": ("/wishes", "No wishes yet", True), "decisions": ("/decisions", "No decision yet", True), "schedule": ("/schedule", "Nothing is planned", True), "changes": ("/changes", "The changes do not show", True), "rewind": ("/rewind", "Rewind to before", True), "members": ("/members", "is here, can run commands, owner", False),
  "mcp": ("/mcp", "No MCP server yet|all its tools", True), "login": ("/login", "Search providers", True), "doctor": ("/doctor", "Search what does not work", True), "skills": ("/skills", "Search skills by name", True), "kits": ("/kits", "Search kits by name", True), "machines": ("/machines", "Search your machines", True), "keys": ("/keys", "Search keys", True), "theme": ("/theme", "Tokyo Night", True), "quote": ("/quote", "Quote +points of main", True), "history": ("/history", "Search what you sent in this project", True), "do": ("/do", r"Change the model .*/model", True), "beside": ("/beside", "main is the only agent here", False), "help": ("/help", "Press it to stop the work", True), "discussions": ("/discussions", "No discussion is open", True), "image": ("/image gone.png", r"image-1\.png", False), "sessions": ("/sessions", "Search sessions", True), "restart": ("/restart", "connecting again", False), "claude_login": ("/claude_login", "Add an account", True), "refresh": ("/refresh", ANEW, False), "new": ("/new", "back to room", False), "demo": ("/demo", "Making a small project|Opening its session|The demo stands", False), "quit": ("/quit", None, False),
}
HAND = {"new": "The new session stands", "stop": "not done", "restart": "a press of yours restarts", "refresh": "a press of yours begins", "changes": "Nobody looked at the changes here yet"}  # what goes on as an act of this person needs his key: an agent has stop(name) for its own work, and people no program that ends theirs
DOORS = {"typed": lambda line: None, "function": lambda line: f"/run say({line!r}, about='/')", "command": lambda line: f"/say about=/ {line}"}

def given(door, names, root):
  """These commands through one door, one after the other in one session: what is wrong."""
  base = goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-doors-", dir="/tmp")).resolve())
  kit = base / "home/kits/script"
  kit.mkdir(parents=True); (base / "room").mkdir()
  (base / "home/furb.toml").write_text('model = "script"\nkits.script.on = true\nkits.projects.names = false\nkits.claude.command = ["false"]\nkits.openai.services = [{ name = "openrouter", url = "http://127.0.0.1:9", key = { env = "USER" } }]\n' + "".join(f"kits.{name}.on = true\n" for name in KITS))  # no sign-in opens a page here
  (kit / "kit.toml").write_text('about = "a script"\ndefault = false\n[provider]\nmodels = ["script"]\nprogram = "script.py"\n')
  (kit / "script.py").write_text(SCRIPT); (kit / "script.py").chmod(0o755); (kit / "words").write_text('say("heard")')
  (kit / "window.py").write_text('@on("open")\ndef _(*_): title("BEGAN")\n')
  (base / "bin").mkdir(exist_ok=True); (base / "bin/claude").symlink_to("/usr/bin/false"); (base / "person").mkdir(); (base / "person/.cache").symlink_to(pathlib.Path.home() / ".cache")  # else the pages show the servers and the logins of who runs this
  env, bad = {**around(base), "FURB_HOME": str(base / "home"), "FURB_ROOT": str(root), "USER": "ada", "GITHUB_API_URL": "http://127.0.0.1:9", "GITHUB_SERVER_URL": "http://127.0.0.1:9"}, []  # no list asks the real GitHub
  furb = lambda text: subprocess.Popen([FURB, "say", text], cwd=base / "room", env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
  w = Window(base, 130, 34, env=env)
  def comes(sought, there=True):
    end = time.monotonic() + 20
    while bool(re.search(sought, w.text())) != there:
      assert time.monotonic() < end, f"{sought!r} {'did not come' if there else 'stands there before or after its time'}:\n{w.text()}"
      w.read(0.05)
  try:
    w.until("to main +script", 60)
    w.type("go\r"); w.until("heard", 60)
    w.until(r"(?m)^ *Done\b", 60)  # the end of the reply: before it the agent works, so /quit asks what becomes of it, and what the window shows of its words is no message yet
    for name in names:
      (line, sought, shuts), said = CASES[name], None
      if door != "typed": sought = HAND.get(name, sought); w.type("\x1b[1;5F")  # ctrl+end: what an agent does never moves the place at which he reads
      work = furb("/bash sleep 60") if name == "stop" else None
      try:
        if work: w.until("sleep 60", 20)
        if sought is not None: comes(sought, there=False)
        began = w.raw.count(BEGINS)
        said = furb(DOORS[door](line)) if DOORS[door](line) else w.type(line + "\r")
        if sought is None: ended(w)
        elif sought == ANEW:
          end = time.monotonic() + 20
          while w.raw.count(BEGINS) == began: assert time.monotonic() < end, f"the window goes on as it was:\n{w.text()}"; w.read(0.05)
          w.until("Message main", 20)
        elif shuts:  # what an agent opens leaves him his own input until tab, so what the view asks for can come only then
          comes(WAITS if door != "typed" else f"{sought}|{WAITS}")  # its name stands above, and a screen is read from there: the row at its foot comes a moment later
          if re.search(WAITS, w.text()): w.type("\t"); comes(WAITS, there=False)
          comes(sought)
        else: comes(sought)
        if sought == COPIED: assert w.copied() == "heard", f"the clipboard has {w.copied()!r}"
        if shuts: w.type("\x1b"); comes(sought, there=False)
        if name == "claude_login" and door == "typed": comes("is not signed in")  # its program goes on behind the card, and until it ends /quit asks what becomes of it. `furb say` waits for that by itself
        if name == "demo":  # a key of his in the last seconds takes him into its session, and a row leads there else. Both end in the session of before, where the next one is given
          w.until("The demo stands|The words of the model are kept", 90)
          if "The words of the model are kept" in w.text(): w.press(*w.find("back  to your session")); w.until("to main +script", 60)
        if name == "image": w.type("\x7f\x7f"); comes(sought, there=False)  # it stands in his input, before the lines that follow
      except AssertionError as why: bad.append(f"{line}, {door}: {brief(why)}"); w.type("\x1b"); w.rest(0.3)  # what stands open takes the keys of the next one, and an esc with a sign right behind it is alt and that sign
      try: said and said.communicate(timeout=30)
      except subprocess.TimeoutExpired: said.kill(); bad.append(f"{line}, {door}: the command does not end:\n{brief(w.text())}")
      if work:  # an agent could not stop it for him, and what still runs makes /quit ask
        work.kill(); work.wait()
        subprocess.run([FURB, "stop"], cwd=base / "room", env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        comes(r"Working \d", there=False)
  except (AssertionError, subprocess.TimeoutExpired) as why: bad.append(f"{door}: {brief(why)}")
  finally:
    try: w.kill()
    except OSError: pass
    subprocess.run(["pkill", "-KILL", "-f", f"furb (serve|keep) {base}/"])
    shutil.rmtree(base, ignore_errors=True)
  return bad

def brief(why):
  """What went wrong and the end of the screen behind it, as one line."""
  first, *rows = [row for one in str(why).split("\n") if (row := one.strip(" ▄▀━"))] or [""]
  return " / ".join([first[:300], " / ".join(rows)[-3000:]])

def ended(w):
  """The window leaves the terminal: its end gives the screen back."""
  for _ in range(150):
    if os.waitpid(w.pid, os.WNOHANG)[0]: return
    w.read(0.1)
  raise AssertionError(f"the window goes on:\n{w.text()}")

def real():
  """What the daemon does otherwise than the walks: how many kinds of call were asked, and what is wrong."""
  root, bad, s = pathlib.Path(os.environ.get("FURB_ROOT", ROOT)), [], Play("doors")
  kinds = sorted({kind for path in [root / "crates/furb-agent/text/engine.py", *root.glob("kits/*/agent.py")] for kind in re.findall(r'\bcall\("(\w+)"', path.read_text())})
  try:
    told = s.answer(s.ask("kinds", f"""async def one(kind):
  try: return await asyncio.wait_for(furb.call(kind), 30) and ""
  except TimeoutError: return "waits for ever"
  except Exception as why: return str(why)
kinds = {[*kinds, "nonesuch"]}
answer(dict(zip(kinds, await asyncio.gather(*map(one, kinds)))))"""), most=60)
    if "nothing here answers" not in told.pop("nonesuch"): bad.append("the control is not seen: a call that nobody knows is answered")
    for kind, why in told.items():
      if "nothing here answers" in why: bad.append(f"a program can send {kind}, and the daemon says: {why}")
      elif why and "takes other words" not in why: bad.append(f"{kind} with no words says {why[:200]!r}, so nobody knows whether the daemon answers it")
    s.rest(60)
    before = len(s.said("reply"))
    s.send({"key": "behind", "to": "", "command": '/run behind = bash("echo ok")'})
    s.until("end of the command behind", 30, lambda: any("echo ok" in said for said in s.said("bash")) and s.quiet())
    s.send({"key": "after", "to": "", "command": "/run 1"}); s.rest(60)
    if more := len(s.said("reply")) - before: bad.append(f"a command whose bash goes on behind it asks the model {more} times")
  except Exception as why: bad.append(f"the daemon: {type(why).__name__}: {why}"[:900])
  finally: s.daemon.kill(); s.daemon.wait(); shutil.rmtree(s.folder, ignore_errors=True)
  return len(kinds), bad

def main(names=()):
  if names:
    with multiprocessing.Pool(3) as pool: bad = sum(pool.starmap(given, [(door, names, ROOT) for door in DOORS]), [])
    sys.exit("\n".join(f"FAULT {one}" for one in bad) or print(f"{len(names)} commands of a window through {len(DOORS)} doors, 0 faults"))
  bad = [f"no case here for /{name} of a window" for name in OWN if name not in CASES] + [f"no window has /{name}" for name in CASES if name not in OWN]
  base = goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-doors-root-", dir="/tmp")).resolve())
  for part in "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-client/widgets", "kits": shutil.copytree(ROOT / part, base / part, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
  code = (base / "crates/furb-client/widgets/window.py").read_text()
  if HEARS not in code: bad.append("the place of the control is gone")
  (base / "crates/furb-client/widgets/window.py").write_text(code.replace(HEARS, HEARS + " if False"))
  # All at once, each in a process of its own: a window of xtask/check/window.py reads for all others of its process, and two threads would read one terminal.
  once = subprocess.Popen([sys.executable, "-B", "xtask/check/commands.py"], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
  with multiprocessing.Pool(6) as pool:
    ways = pool.starmap_async(given, [(door, [name for name in CASES if name in OWN], ROOT) for door in DOORS])
    deaf = pool.starmap_async(given, [(door, ["members"], base) for door in DOORS if door != "typed"])
    asked = pool.apply_async(real)
    for one in ways.get(): bad += one
    if not all(any("/members" in fault for fault in one) for one in deaf.get()): bad.append("the control is not seen")
    kinds, wrong = asked.get()
  out = once.communicate()[0]
  rows = out.strip().split("\n")
  if once.returncode: bad += [f"commands: {row[:600]}" for row in (rows[1:] if " faults: " in rows[0] else rows[-9:])]  # a fault begins with the command that it means
  bad += wrong
  shutil.rmtree(base, ignore_errors=True)
  print(*(f"FAULT {one}" for one in bad), sep="\n", end="\n" * bool(bad))
  print(out.split("\n")[0], f"{len(CASES)} commands of a window through {len(DOORS)} doors, {kinds} kinds of call, {len(bad)} faults", sep="\n")
  sys.stdout.flush()
  os._exit(bool(bad))

if __name__ == "__main__": main(sys.argv[1:])
