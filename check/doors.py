"""doors: can an agent do all that a person does, and a person all that an agent does?

check/commands.py runs each function of an agent once in a program and once as a command. This check runs it, and then gives each command that
only a window has in three ways: typed in the window, by say(line, about="/") in a program, and by `furb say`. Each way must show the same in that window.
A command of a window that has no case here is a fault. Keys that move the view or the caret are no action, and are left out.
The walks play no daemon, so the real one is asked too: it must answer each kind of call that furb and its kits send, and a command whose work
goes on behind it must wake no model.

  uv run --no-project -p 3.15 --with pyte python -B check/doors.py

The controls: without the place where a window hears an agent the ways of an agent must fail, and the daemon must refuse a call that nobody knows."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["pyte"]
# [tool.furb.doors]
# when = "asked"
# builds = true
# ///
import multiprocessing, os, pathlib, re, shutil, subprocess, sys, tempfile, time
from breaks import Play
from kills import goes
from window import FURB, ROOT, SCRIPT, Window

FILES = [*(ROOT / "window").glob("*.py"), *(ROOT / "kits").glob("*/window.py")]
OWN = sorted({name.rstrip("_") for path in FILES for name in re.findall(r"(?m)^@command\n(?:async )?def (\w+)", path.read_text())})
HEARS = '      case "say", [to, "/", line]'
# What is given, and what the window then shows. Bytes are for the terminal, and None is the end of the window.
CASES = {"quit": ("/quit", None), "stop": ("/stop", r"stopped .*sleep 60"), "find": ("/find heard", "─ find ─"), "copy": ("/copy", b"]52;c;aGVhcmQ="), "help": ("/help", "• /write"), "config": ("/config", "enter changes"), "wishes": ("/wishes", "Nothing is on the list")}
DOORS = {"typed": lambda line: None, "function": lambda line: f"/run say({line!r}, about='/')", "command": lambda line: f"/say about=/ {line}"}

def given(name, door, root):
  """One command through one door in a session of its own: nothing, or what is wrong."""
  line, sought = CASES[name]
  base = goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-doors-", dir="/tmp")).resolve())
  kit = base / "home/kits/script"
  kit.mkdir(parents=True); (base / "room").mkdir()
  (base / "home/furb.toml").write_text('model = "script"\nkits.script.on = true\n')
  (kit / "kit.toml").write_text('about = "a script"\ndefault = false\n[provider]\nmodels = ["script"]\nprogram = "script.py"\n')
  (kit / "script.py").write_text(SCRIPT); (kit / "script.py").chmod(0o755); (kit / "words").write_text('say("heard")')
  env, side = {**os.environ, "FURB_HOME": str(base / "home"), "FURB_ROOT": str(root), "USER": "ada"}, []
  furb = lambda text: side.append(subprocess.Popen([FURB, "say", text], cwd=base / "room", env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
  w = Window(base, env=env)
  feed, wrote = w.stream.feed, bytearray()
  w.stream.feed = lambda got: (wrote.extend(got), feed(got))
  try:
    w.until("● script", 60)
    if name == "copy": w.type("go\r"); w.until("Worked for[^$]*heard", 20); w.rest(0.5)  # a window shows what a program tells before the log holds it
    if name == "stop": furb("/bash sleep 60"); w.until("sleep 60", 20); w.rest(0.5)
    said = DOORS[door](line)
    if said: furb(said)
    else: w.type(line + "\r")
    if sought is None: ended(w)
    elif isinstance(sought, str): w.until(sought, 15)
    else:
      end = time.monotonic() + 15
      while sought not in wrote and time.monotonic() < end: w.read(0.05)
      assert sought in wrote, f"the terminal never got {sought}:\n{w.text()}"
  except AssertionError as why: return f"{line}, {door}: {str(why)[-900:]}{''.join(one.communicate()[0] for one in side if one.poll() is not None)[-300:]}"
  finally:
    try: w.kill()
    except OSError: pass
    for pid in subprocess.run(["pgrep", "-f", f"furb keep {base}/"], capture_output=True, text=True).stdout.split(): subprocess.run(["pkill", "-KILL", "-P", pid])
    subprocess.run(["pkill", "-KILL", "-f", f"furb (serve|keep) {base}/"])
    for one in side: one.kill(); one.wait()
    shutil.rmtree(base, ignore_errors=True)

def ended(w):
  """The window leaves the terminal: its end gives the screen back."""
  for _ in range(150):
    if os.waitpid(w.pid, os.WNOHANG)[0]: return
    w.read(0.1)
  raise AssertionError(f"the window goes on:\n{w.text()}")

def played(root, names, doors=DOORS):
  """A process for each session: a window of check/window.py reads for all others of its process, and two threads would read one terminal."""
  with multiprocessing.Pool(6) as pool: return [f for f in pool.starmap(given, [(n, d, root) for n in names for d in doors]) if f]

def real():
  """What the daemon does otherwise than the walks: how many kinds of call were asked, and what is wrong."""
  root, bad, s = pathlib.Path(os.environ.get("FURB_ROOT", ROOT)), [], Play("doors")
  kinds = sorted({kind for path in [root / "text/engine.py", *root.glob("kits/*/agent.py")] for kind in re.findall(r'\bcall\("(\w+)"', path.read_text())})
  try:
    told = s.answer(s.ask("kinds", f"""told = {{}}
for kind in {[*kinds, "nonesuch"]}:
  try: await furb.call(kind); told[kind] = ""
  except Exception as why: told[kind] = str(why)
answer(told)"""), most=60)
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

def main():
  bad = [f"no case here for /{name} of a window" for name in OWN if name not in CASES] + [f"no window has /{name}" for name in CASES if name not in OWN]
  got = subprocess.run([sys.executable, "-B", "check/commands.py"], cwd=ROOT, capture_output=True, text=True)
  if got.returncode: bad.append(f"commands: {(got.stdout + got.stderr)[-900:]}")
  bad += played(ROOT, [n for n in CASES if n in OWN])
  base = goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-doors-root-", dir="/tmp")).resolve())
  for part in "text", "interpreter", "window", "kits": shutil.copytree(ROOT / part, base / part, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
  code = (base / "window/window.py").read_text()
  if HEARS not in code: bad.append("the place of the control is gone")
  (base / "window/window.py").write_text(code.replace(HEARS, HEARS + " if False"))
  if len(played(base, ["help"])) != 2: bad.append("the control is not seen")
  shutil.rmtree(base, ignore_errors=True)
  kinds, wrong = real()
  bad += wrong
  print(*(f"FAULT {one}" for one in bad), sep="\n", end="\n" * bool(bad))
  print(got.stdout.splitlines()[0] if got.stdout else "", f"{len(CASES)} commands of a window through {len(DOORS)} doors, {kinds} kinds of call, {len(bad)} faults", sep="\n")
  sys.stdout.flush()
  os._exit(bool(bad))

if __name__ == "__main__": main()
