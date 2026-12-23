"""run: does `furb run` answer one task, say why when it cannot, and leave nothing running? A shell script stands in place of the model,
so furb needs no Python where it runs.

  python3 check/run.py                with the furb that cargo built, on this machine
  python3 check/run.py --linux DIR    with the folder that dist.py built, in a container with no Rust, no Python and no network"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.run]
# when = "after"
# builds = true
# reads = ["check/scripted"]
# ///
import json, os, pathlib, shutil, subprocess, sys, time
from kills import FURB, ROOT, TMP

# The reply after n replies is line n+1 of $WORDS, which holds one program in each line, as JSON. The last line comes again.
SCRIPT = r'''#!/bin/sh
n=$(grep -o '\["reply' ask.json | wc -l)
line=$(sed -n "$((n + 1))p" "$WORDS")
printf '{"text": %s}\n{"done": {"used": 1000}}\n' "${line:-$(tail -n 1 "$WORDS")}"
'''
# A command kills the daemon that started it: the parent of its supervisor, which is its own parent.
KILL = """d=$(ps -o ppid= -p $PPID 2>/dev/null || awk '/^PPid/{print $2}' /proc/$PPID/status); kill -9 $d && echo killed >> kills
sleep 1; echo once >> once"""
# It writes 2 s after its run is over, and not at a time of its own, since a run on a busy machine can take longer than that.
LATE = "n=0; while [ ! -f over ] && [ $((n += 1)) -lt 900 ]; do sleep 0.1; done; sleep 2; echo > late"

class Where:
  """This machine, or a container that stands on it with the same paths."""
  def __init__(self, base, dist):
    self.box, self.furb = None, FURB
    if dist:
      self.furb = str(dist / "furb")
      self.box = subprocess.run(["docker", "run", "-d", "--rm", "--network", "none", "-v", f"{base}:{base}", "-v", f"{dist}:{dist}:ro", "ubuntu:24.04", "sleep", "900"], capture_output=True, text=True, check=True).stdout.strip()
    else:
      (base / "home/.cache").mkdir(parents=True)
      (base / "home/.cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")
      self.env = {**os.environ, "HOME": str(base / "home"), "FURB_HOME": str(base / "h")}

  def command(self, words, cwd, env):
    if not self.box: return {"args": words, "cwd": cwd, "env": {**self.env, **env}}
    return {"args": ["docker", "exec", "-i", "-w", str(cwd), *(x for k, v in env.items() for x in ("-e", f"{k}={v}")), self.box, *words]}

  def ran(self, words, cwd, env={}, piped=""):
    return subprocess.run(**self.command(words, cwd, env), input=piped, capture_output=True, text=True, timeout=300)

  def serving(self, base):
    """Each daemon of a session under this folder that still runs."""
    every = 'for p in /proc/[0-9]*/cmdline; do tr "\\0" " " < $p; echo; done' if self.box else "ps -axo command"
    return [line for line in self.ran(["sh", "-c", every], base).stdout.splitlines() if " serve " in line and str(base) in line]

  def end(self):
    if self.box: subprocess.run(["docker", "kill", self.box], capture_output=True)

def case(base, name, *words):
  """A folder of work with the stand-in as a kit of its own, and the replies that it gives."""
  work = base / name
  kit = work / ".furb/kits/scripted"
  kit.mkdir(parents=True)
  (kit / "kit.toml").write_text((ROOT / "check/scripted/kit.toml").read_text().replace("script.py", "script.sh"))
  (kit / "script.sh").write_text(SCRIPT)
  (kit / "script.sh").chmod(0o755)
  (work / ".furb/furb.toml").write_text("kits.scripted.on = true\n")
  (work / "words").write_text("".join(json.dumps(word) + "\n" for word in words))
  return work

def judge(base, where, see):
  def run(work, model="scripted"):
    began = time.monotonic()
    got = where.ran([where.furb, "run", "--model", model, "the task"], work, {"WORDS": str(work / "words")})
    print(f"  {work.name}: exit {got.returncode} in {time.monotonic() - began:.1f} s", file=sys.stderr)
    return got

  def holds(work, got, code, out="", err=""):
    if got.returncode != code or got.stdout != out or err not in got.stderr: see(f"{work.name}: exit {got.returncode}, out {got.stdout[-300:]!r}, err {got.stderr[-900:]!r}")

  def text(path): return path.read_text() if path.exists() else None

  work = case(base, "answered", 'await write("out.txt", "hello\\n")\nawait bash("cat out.txt >> more.txt; cat out.txt >> more.txt")\nanswer("done")')
  holds(work, run(work), 0, "done\n", "$ cat out.txt")
  if text(work / "more.txt") != "hello\nhello\n": see(f"answer: more.txt holds {text(work / 'more.txt')!r}")

  work = case(base, "killed", f'await bash({KILL!r})\nanswer("survived")')
  holds(work, run(work), 0, "survived\n")
  if (text(work / "kills"), text(work / "once")) != ("killed\n", "once\n"): see(f"killed: kills {text(work / 'kills')!r}, once {text(work / 'once')!r}")

  heard = 'answer(str([w in str(furb.history) for w in ("the ta" "sk", "from the pi" "pe")]))'  # split, since the turns hold this program too
  for name, words, piped, out in ("piped", ["the task"], "from the pipe", "[True, True]"), ("only-piped", [], "from the pipe", "[False, True]"), ("not-piped", ["the task"], "", "[True, False]"):
    work = case(base, name, heard)
    holds(work, where.ran([where.furb, "run", "--model", "scripted", *words], work, {"WORDS": str(work / "words")}, piped), 0, out + "\n")

  work = case(base, "question", 'await ask(str, "which one?", "@people")')
  holds(work, run(work), 1, err="nobody is there: which one?")

  work = case(base, "unknown", "answer(1)")
  holds(work, run(work, "nobody-answers"), 1, err="no kit that is on answers for the model nobody-answers")

  work = case(base, "broken", 'answer("never")')
  got = where.ran([where.furb, "run", "--model", "scripted", "the task"], work, {"FURB_INTERPRETER": "/nowhere"})
  holds(work, got, 1, err="there is no /nowhere/interpreter.wasm. " + ("Copy the folder" if where.box else "Make it with"))
  if got.stderr.count("there is no /nowhere") != 1: see(f"broken: one fault of each start is told {got.stderr.count('there is no /nowhere')} times")
  if not where.box:  # a home where nobody made the interpreter yet
    got = where.ran([where.furb, "run", "--model", "scripted", "the task"], work, {"HOME": str(work)})
    holds(work, got, 1, err=f"interpreter/interpreter.wasm and no {work}/.cache/furb-v2/interpreter/interpreter.wasm. Make it with")

  # What a command left behind is no job and stays, which shows too that a late write would be seen.
  left = case(base, "left", f'await bash("(sleep 1; echo > kept) > /dev/null 2>&1 &")\nbash("echo > began; {LATE}")\nawait bash("while [ ! -f began ]; do sleep 0.1; done")\nanswer("early")')
  holds(left, run(left), 0, "early\n")
  (left / "over").touch()

  cut = case(base, "cut", f'await bash("echo > started; {LATE}")\nanswer("never")')
  client = subprocess.Popen(**where.command(["sh", "-c", f'echo $$ > run.pid; exec "{where.furb}" run --model scripted "the task"'], cut, {"WORDS": str(cut / "words")}), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  for _ in range(600):
    if (cut / "started").exists(): break
    time.sleep(0.1)
  else: see("cut: the command did not start")
  where.ran(["sh", "-c", "kill -9 $(cat run.pid)"], cut)
  client.wait()
  (cut / "over").touch()

  time.sleep(3)
  if not (left / "kept").exists() or (left / "late").exists(): see(f"left: kept {(left / 'kept').exists()}, late {(left / 'late').exists()}")
  if (cut / "late").exists(): see("cut: a command went on after its run was killed")
  if serving := where.serving(base): see(f"daemons still run: {serving[:3]}")

def main():
  dist = pathlib.Path(sys.argv[2]).resolve() if "--linux" in sys.argv else None
  base = TMP / f"furb-run/{os.getpid()}"
  shutil.rmtree(base, ignore_errors=True)
  base.mkdir(parents=True)
  where, wrong = Where(base, dist), []
  try:
    if dist:
      found = where.ran(["sh", "-c", "command -v python3 python cargo rustc; uname -sm"], base).stdout.split()
      print(f"the container holds {found}", file=sys.stderr)
    judge(base, where, wrong.append)
  finally: where.end()
  if not wrong: shutil.rmtree(base)
  print("\n".join([f"{len(wrong)} faults", *wrong[:8]]) if wrong else "no fault")
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())
