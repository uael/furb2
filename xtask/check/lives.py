"""lives: does a furb live: does its daemon start, does its window open, and does the answer to a message come on the screen?

  python3 xtask/check/lives.py PROGRAM    of that very program with the texts beside it, in a home of its own and with a script in place of a model. It exits 1 with the first fault
  python3 xtask/check/lives.py            the control: a copy of this tree lives, and with each planted fault it does not

land.py asks it before target/ready names a new build, so it needs no package and ends within a minute."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.lives]
# when = "after"
# builds = true
# reads = ["xtask/check/scripted"]
# ///
import fcntl, hashlib, os, pathlib, pty, re, select, shutil, signal, struct, subprocess, sys, termios, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
from kills import FURB, ROOT, TMP, fresh

MOST = 60  # seconds for all of it, on a Mac that is full of work too
PLANTS = [  # what stands there, what takes its place, and what the fault must say
  ("a program that ends at once", "furb", None, "#!/bin/sh\necho planted >&2; exit 3\n", "planted"),
  ("an engine that is half merged", "crates/furb-agent/text/engine.py", "", "<<<<<<< HEAD\n", "SyntaxError"),
  ("a window that is half merged", "crates/furb-window/widgets/window.py", "", "<<<<<<< HEAD\n", "SyntaxError"),
  ("a window that fails once the session speaks", "crates/furb-window/widgets/window.py", '    case ["linked"]:\n', '    case ["linked"]:\n      raise ValueError("planted")\n', "planted"),
  ("a script that answers nothing", "check", 'say(chr(9730))', 'say("nothing")', "the answer"),
]

CLONES = ["-c"] if sys.platform == "darwin" else []  # there a copy shares its blocks with the first one

def lived(program):
  """What keeps this furb from living, or nothing."""
  box, end = TMP / f"furb-lives/{os.getpid()}", time.monotonic() + MOST
  home, work, log = box / "h", box / "w", box / "daemon.log"
  place = home / "sessions" / hashlib.sha256(os.fsencode(work)).hexdigest()[:12]
  lock = place / "lock"
  shutil.rmtree(box, ignore_errors=True)
  shutil.copytree(ROOT / "xtask/check/scripted", home / "kits/scripted")
  (home / "kits/scripted/script.py").chmod(0o755)
  (home / "kits/scripted/words").write_text(os.environ.get("LIVES_WORDS", 'say(chr(9730))'))  # only a program that ran shows that sign
  (home / "furb.toml").write_text('model = "scripted"\nkits.scripted.on = true\nkits.projects.names = false\nkits.claude.command = ["true"]\n')  # no program looks for a login here
  work.mkdir()
  (box / "home/.cache").mkdir(parents=True)
  (box / "home/.cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")  # the compiled interpreter
  env = {name: os.environ[name] for name in ("PATH", "USER", "LANG", "TMPDIR", "FURB_INTERPRETER") if name in os.environ} | {"HOME": str(box / "home"), "FURB_HOME": str(home), "TERM": "xterm-256color", "PYTHONDONTWRITEBYTECODE": "1", "GIT_CEILING_DIRECTORIES": str(TMP)}
  drawn, window = b"", None
  text = lambda: re.sub(r"\x1b\[[^a-zA-Z]*[a-zA-Z]|\x1b\][^\x07\x1b]*(\x07|\x1b\\)", "", drawn.decode(errors="replace"))
  def why(what):
    said = [line for line in log.read_text().splitlines() if line.strip()] or [line for line in re.split(r"[\r\n]+|\s{3,}", text()) if line.strip()][-8:]
    return f"{what} did not come: {' | '.join(said)[-1500:] or 'it said nothing'}"
  with open(log, "wb") as out: daemon = subprocess.Popen([program, "serve", work], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=out)
  try:
    while not (place / "socket").exists():
      if daemon.poll() is not None or time.monotonic() > end: return why("the daemon")
      time.sleep(0.01)
    window, screen = pty.fork()
    if not window:
      os.chdir(work)
      os.execve(program, ["furb"], env)
    fcntl.ioctl(screen, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 100, 0, 0))
    for what, sought, then in ("the window", "scripted", b"hello\r"), ("the answer", chr(9730), b""):
      while sought not in text():
        if time.monotonic() > end: return why(what)
        if not select.select([screen], [], [], 0.2)[0]: continue
        try: got = os.read(screen, 1 << 16)
        except OSError: got = b""
        if not got: return why(what)
        drawn += got
      os.write(screen, then)
  finally:
    if window: os.kill(window, signal.SIGKILL); os.waitpid(window, 0)
    if daemon.poll() is None: daemon.kill(); daemon.wait()
    elif lock.exists():  # the window started another one then. With no file to look for, lsof would name each process of this machine
      for pid in subprocess.run(["lsof", "-t", lock], capture_output=True, text=True).stdout.split(): os.kill(int(pid), signal.SIGKILL)
    shutil.rmtree(box, ignore_errors=True)

def control():
  fresh(FURB)
  base = TMP / f"furb-lives/{os.getpid()}-builds"
  def one(n):
    at, plant = base / str(n), PLANTS[n - 1] if n else None
    at.mkdir(parents=True)
    subprocess.run(["cp", *CLONES, FURB, at / "furb"], check=True)
    for name in ("kits", "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-window/widgets"): (at / name).parent.mkdir(parents=True, exist_ok=True); subprocess.run(["cp", "-R", *CLONES, ROOT / name, at / name], check=True)
    env = dict(os.environ)
    if plant:
      _, name, old, new, _ = plant
      if name == "check": env["LIVES_WORDS"] = new
      elif old is None: (at / name).unlink(); (at / name).write_text(new); (at / name).chmod(0o755)
      else: held = (at / name).read_text(); (at / name).write_text(held.replace(old, new, 1) if held.count(old) == 1 else new + held if not old else "the place of the plant is gone")
    got = subprocess.run([sys.executable, "-B", __file__, at / "furb"], env=env, capture_output=True, text=True)
    return got.returncode, (got.stdout + got.stderr).strip()
  try:
    with ThreadPoolExecutor(3) as pool: right, *seen = pool.map(one, range(len(PLANTS) + 1))
  finally: shutil.rmtree(base, ignore_errors=True)
  faults = [f"FAULT {right[1]}"] * bool(right[0]) + [f"FAULT not seen: {name}: {said}" for (name, *_, law), (code, said) in zip(PLANTS, seen) if code != 1 or law not in said]
  print(*faults, *(f"seen: {name}: {said}".replace("\n", " ")[:250] for (name, *_), (code, said) in zip(PLANTS, seen) if code), right[1], f"{len(PLANTS)} planted faults: {len(faults)} faults", sep="\n")
  return bool(faults)

if __name__ == "__main__":
  if not sys.argv[1:]: sys.exit(control())
  began = time.monotonic()
  if why := lived(os.path.abspath(sys.argv[1])): sys.exit(why)
  print(f"it lives: a message had its answer on the screen after {time.monotonic() - began:.1f} s")
