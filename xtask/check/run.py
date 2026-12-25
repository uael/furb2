"""run: does `furb run` answer one task, say why when it cannot, and leave nothing running? A shell script stands in place of the model,
so furb needs no Python where it runs.

  python3 xtask/check/run.py                with the furb that cargo built, on this machine
  python3 xtask/check/run.py --linux DIR    with target/dist/aarch64-unknown-linux-musl, which xtask/dist.py builds, in a container with no Rust, no Python and no network"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.run]
# when = "after"
# builds = true
# reads = ["xtask/check/scripted"]
# ///
import json, os, pathlib, shutil, subprocess, sys, time
from kills import FURB, ROOT, TMP, fresh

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
      fresh(FURB)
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

def folder(base, name, *words):
  """A folder of work with the stand-in as a kit of its own, and the replies that it gives."""
  work = base / name
  kit = work / ".furb/kits/scripted"
  kit.mkdir(parents=True)
  (kit / "kit.toml").write_text((ROOT / "xtask/check/scripted/kit.toml").read_text().replace("script.py", "script.sh"))
  (kit / "script.sh").write_text(SCRIPT)
  (kit / "script.sh").chmod(0o755)
  (work / ".furb/furb.toml").write_text("kits.scripted.on = true\n")
  (work / "words").write_text("".join(json.dumps(word) + "\n" for word in words))
  return work

def judge(base, where, see):
  def case(base, name, *words):
    work = folder(base, name, *words)
    where.ran([where.furb, "config", "trust", "all"], work)  # nothing that a folder brings counts before that
    return work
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

  if not where.box:  # with git a kit keeps the files around each reply, and a kit of the case fails
    work = case(base, "kept", 'await bash("echo mine")\nanswer("done")')
    subprocess.run(["git", "init", "-q", work], check=True)
    (work / ".furb/kits/scripted/agent.py").write_text('@on("ask")\ndef lost(id, *words):\n  if id != "setup": call("read", "/nowhere/at-all", me.cwd)\n')
    got = run(work)
    holds(work, got, 0, "done\n", "$ echo mine")
    if not os.environ.get("NO_KITS") and not (work / ".git/furb").is_dir(): see("kept: no kit kept the files, so nothing here shows that its script is not told")
    if got.stderr.count("$ ") != 1 or "GIT_" in got.stderr: see(f"kept: it tells the calls of kits: {got.stderr[-1500:]!r}")
    if got.stderr.count("/nowhere/at-all") != 1: see(f"kept: it does not tell once what a kit could not do: {got.stderr[-1500:]!r}")

  work = case(base, "killed", f'await bash({KILL!r})\nanswer("survived")')
  holds(work, run(work), 0, "survived\n")
  if (text(work / "kills"), text(work / "once")) != ("killed\n", "once\n"): see(f"killed: kills {text(work / 'kills')!r}, once {text(work / 'once')!r}")

  heard = 'answer(str([w in str(furb.history) for w in ("the ta" "sk", "from the pi" "pe")]))'  # split, since the turns hold this program too
  for name, words, piped, out in ("piped", ["the task"], "from the pipe", "[True, True]"), ("only-piped", [], "from the pipe", "[False, True]"), ("not-piped", ["the task"], "", "[True, False]"):
    work = case(base, name, heard)
    holds(work, where.ran([where.furb, "run", "--model", "scripted", *words], work, {"WORDS": str(work / "words")}, piped), 0, out + "\n")

  work = case(base, "question", """try: await ask(str, "which one?", "@people")
except Refused as why: answer(f"blue, since {str(why)[:15]}")""")
  holds(work, run(work), 0, "blue, since nobody is there\n", "asks: which one?")

  work = case(base, "asks-again", 'await ask(str, "which one?", "@people")')  # it learns nothing, so it cannot go on, and the run ends
  holds(work, run(work), 1, err="replies brought nothing new")

  work = case(base, "refused", 'answer(Refused("there is no such door"))')
  holds(work, run(work), 1, err="there is no such door")

  work = case(base, "unknown", "answer(1)")
  holds(work, run(work, "nobody-answers"), 1, err="no kit that is on answers for the model nobody-answers")

  work = folder(base, "brought", "answer(1)")  # as somebody clones it
  holds(work, run(work), 1, err="which count once you say yes: `furb config trust` shows them")

  work = case(base, "broken", 'answer("never")')
  got = where.ran([where.furb, "run", "--model", "scripted", "the task"], work, {"FURB_INTERPRETER": "/nowhere"})
  holds(work, got, 1, err="there is no /nowhere/interpreter.wasm. " + ("Copy the folder" if where.box else "Make it with"))
  if not where.box:  # a home where nobody made the interpreter yet
    got = where.ran([where.furb, "run", "--model", "scripted", "the task"], work, {"HOME": str(work)})
    holds(work, got, 1, err=f"interpreter/interpreter.wasm and no {work}/.cache/furb-v2/interpreter/interpreter.wasm. Make it with")

  # What a command left behind is no job and stays, which shows too that a late write would be seen.
  left = case(base, "left", f'await bash("(sleep 1; echo > kept) > /dev/null 2>&1 &")\nbash("echo > began; {LATE}")\nawait bash("while [ ! -f began ]; do sleep 0.1; done")\nanswer("early")')
  holds(left, run(left), 0, "early\n")
  (left / "over").touch()

  cut = case(base, "cut", f'await bash("echo > started; {LATE}")\nanswer("never")')
  client = subprocess.Popen(**where.command(["sh", "-c", f'echo $$ > run.pid; exec "{where.furb}" run --model scripted "the task"'], cut, {"WORDS": str(cut / "words")}), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  for _ in range(600):
    if (cut / "started").exists(): break
    time.sleep(0.1)
  else: see("cut: the command did not start")
  where.ran(["sh", "-c", "kill -9 $(cat run.pid)"], cut)
  client.wait()
  (cut / "over").touch()

  reached(base, where, see, lambda name, *words: case(base, name, *words))

  time.sleep(3)
  if not (left / "kept").exists() or (left / "late").exists(): see(f"left: kept {(left / 'kept').exists()}, late {(left / 'late').exists()}")
  if (cut / "late").exists(): see("cut: a command went on after its run was killed")
  if serving := where.serving(base): see(f"daemons still run: {serving[:3]}")

def reached(base, where, see, made):
  """Each session that runs is spoken to, watched and stopped from any folder, and none begins in silence."""
  def furb(cwd, *words):
    got = where.ran([where.furb, *words], cwd, {"WORDS": str(cwd / "words")})
    return got.returncode, got.stdout, got.stderr
  def wants(name, got, code, *words):
    if got[0] != code or any(word not in got[1] + got[2] for word in words): see(f"reached, {name}: exit {got[0]}, not {code} with {words}: {(got[1] + got[2])[-900:]!r}")
  def runs(work):
    """A run that goes on until somebody stops it, and the name that it gives itself."""
    client = subprocess.Popen(**where.command([where.furb, "run", "--model", "scripted", "the task"], work, {"WORDS": str(work / "words")}), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    first = client.stderr.readline()
    for _ in range(300):
      if (work / "started").exists(): break
      time.sleep(0.1)
    else: see(f"reached: the command of {work.name} did not start")
    return client, first.split("/sessions/")[-1].split()[0].rstrip(".")
  def stopped(client, name):
    try: _, err = client.communicate(timeout=60)
    except subprocess.TimeoutExpired: client.kill(); return see(f"reached: {name} waits on after it was stopped")
    if client.returncode != 1 or "was told to stop this ask" not in err: see(f"reached: {name} ended with {client.returncode}, {err[-300:]!r}")
  longs = 'await bash("echo > started; sleep 20; echo > late")\nanswer("never")'

  work, away = made("long", longs), made("away", 'answer("begun")')
  client, name = runs(work)
  wants("a word in its folder", furb(work, "say", "hello"), 1, name, "--in")
  wants("the list", furb(away, "sessions"), 0, name, "the task")
  wants("a name that nobody has", furb(away, "--in", "nobody", "say", "hello"), 1, "nobody", name)
  wants("a word from another folder", furb(away, "--in", name.split("-")[-1], "say", "a word from afar"), 0)
  watch = subprocess.Popen(**where.command([where.furb, "--in", name, "watch"], away, {}), stdout=subprocess.PIPE, text=True)
  seen = ""
  while "a word from afar" not in seen and (line := watch.stdout.readline()): seen += line
  watch.kill(); watch.wait()
  if "a word from afar" not in seen: see(f"reached: who watches from another folder reads {seen[-300:]!r}")
  wants("the end", furb(away, "--in", name, "stop"), 0, "stopped ask")
  stopped(client, name)
  wants("a word after its end", furb(away, "--in", name, "say", "/run 6 * 7"), 0, "42")  # what it found and paid for can be read and goes on

  early = made("early", 'answer("begun")')
  wants("a command that nobody has, as the first word", furb(early, "say", "/nothing"), 1, "begins", "no command has the name /nothing")
  wants("the first word of a folder", furb(away, "say", "hello"), 0, "begins")
  wants("the second word of a folder", furb(away, "say", "hello again"), 0)
  (away / "words").write_text(json.dumps(longs))
  client, name = runs(away)
  wants("a word beside a run", furb(away, "say", "to the folder"), 0, name, "Others run there")
  wants("the end of the second", furb(work, "--in", name, "stop"), 0, "stopped")
  stopped(client, name)
  end = f'for p in /proc/[0-9]*; do tr "\\0" " " < $p/cmdline | grep -q "serve {base}/[ael]" && kill -9 ${{p#/proc/}}; done; true' if where.box else f"pkill -9 -f 'serve {base}/[ael]'"
  where.ran(["sh", "-c", end], base)
  for one in (work, away):
    if (one / "late").exists(): see(f"reached: a command of {one.name} went on after it was stopped")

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
