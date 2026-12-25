"""gone: is all that a check started gone soon after the check, however it ended?

A stop of a check left its daemon, its command and its folder alive for ever: a person stopped an agent, and seven daemons served on. So one check is stopped here and one is killed, each with a session that runs a
command of ten minutes with another one that it left behind, and all of it must go, while a third check at work beside them keeps its own. The control is that third one, which never told xtask/check/after.py of its folder: once killed, what it started must be seen to stay.
A play that told nobody of its folder, or whose after.py was killed too, served on for days: 15 such programs stood on one machine. So that third one is then met by forgotten(), which each next check calls: it must spare it while it is young or its log is, spare it at its real age, and end all of it once both are over an hour old.
A check that was killed while git cloned into its folder left that folder, since what the check had started wrote there from elsewhere and the one try to take it away failed. So one more check leaves a folder that can be emptied only after a first try, and a process that works elsewhere and names it. Its control is an after.py that tries once. The after.py of that check begins only once the check is dead, as on a machine that starts programs slowly: it took who had it then for the one that it waits for, and waited for ever."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.gone]
# when = "after"
# builds = true
# reads = ["xtask/check/scripted", "xtask/check/after.py", "xtask/check/land.py", "kits/claude/claude.py", "kits/codex/codex.py", "kits/openai/openai.py"]
# ///
import json, os, re, shutil, signal, subprocess, sys, time
sys.dont_write_bytecode = True
from after import PLAY, forgotten, lives, over
from kills import ROOT, TMP

CHILD = """import pathlib, sys, time
sys.path.insert(0, sys.argv[1]); import kills
if sys.argv[3] == "planted": kills.goes = lambda folder: folder
s = kills.Session(pathlib.Path(sys.argv[2]), 1)
(s.folder / "h/kits/scripted/words").write_text("await bash('(sleep 601 > /dev/null 2>&1 &); echo begun > begun; exec sleep 600')")
s.start(); s.until("socket", 60, s.say); s.until("command", 60, (s.work / "begun").exists)
print("up", flush=True); time.sleep(600)"""

LATE = """import os, pathlib, signal, subprocess, sys, time
sys.path.insert(0, sys.argv[1]); import kills
folder = pathlib.Path(sys.argv[2])
if sys.argv[3] == "once": kills.ROOT = folder.parent / "tree"
kills.goes(folder)
if sys.argv[3] == "again": os.kill(kills.AFTER[0].pid, signal.SIGSTOP)  # it goes on once this one is dead
copy = os.fork()  # it holds what this one had open, as a worker of a Pool does
if not copy: time.sleep(600); os._exit(0)
(folder / "locked/in").mkdir(parents=True); (folder / "first").touch(); (folder / "locked").chmod(0)
subprocess.Popen(["sh", "-c", 'while [ -e "$INTO/first" ]; do sleep .05; done; chmod 700 "$INTO/locked"'], cwd="/", env={**os.environ, "INTO": str(folder)}, start_new_session=True)
one = subprocess.Popen(["sh", "-c", "sleep 602; :", str(folder / "clone")], cwd="/", start_new_session=True)
print("up", one.pid, copy, kills.AFTER[0].pid, flush=True); time.sleep(600)"""

def late(base):
  """What is wrong with the end of a check whose folder does not go at the first try."""
  text, again = (ROOT / "xtask/check/after.py").read_text(), "folders = [folder for folder in folders if whole and os.path.exists(folder)]"
  if text.count(again) != 1: return "the place of the planted after.py is gone"
  (base / "tree/xtask/check").mkdir(parents=True); (base / "tree/xtask/check/after.py").write_text(text.replace(again, "folders = []"))
  way = os.environ["PATH"]
  if sys.platform == "darwin":  # there no `ps` is asked, which takes seconds on a busy machine and held up all that waited to end what is left. This one says nothing
    (base / "bin").mkdir(); (base / "bin/ps").write_text("#!/bin/sh\n"); (base / "bin/ps").chmod(0o755); way = f"{base}/bin:{way}"
  runs, pids = {name: subprocess.Popen([sys.executable, "-B", "-c", LATE, str(ROOT / "xtask/check"), str(base / name), name], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True, env={**os.environ, "PATH": way}) for name in ("again", "once")}, {}
  copies = {}
  try:
    for name, one in runs.items():
      pids[name], copies[name], waits = map(int, one.stdout.readline().split()[1:]); one.kill(); one.wait()
      if name == "again": os.kill(waits, signal.SIGCONT)
    until = time.monotonic() + 30
    while (base / "again").exists() or (base / "once/first").exists():
      if time.monotonic() > until: return f"30 s after a check was killed its folder stands: {[one.name for one in (base / 'again').glob('*')]}"
      time.sleep(0.05)
    if subprocess.run(["ps", "-p", str(pids["again"])], stdout=subprocess.DEVNULL).returncode == 0: return "what works elsewhere and names the folder of a killed check lives on"
    if not (base / "once").exists(): return "the control is not seen: an after.py that tries once took the folder away too"
  finally:
    subprocess.run(["kill", "-9", *map(str, copies.values())], stderr=subprocess.DEVNULL)
    for name in pids: (base / name / "locked").exists() and (base / name / "locked").chmod(0o700); over([str(base / name)], True)
    over([str(base / "tree"), str(base / "bin")], True)

def old(folder):
  """What is wrong with the end of a play that nobody ended, as the next check on this machine brings it. The time is given and not waited for."""
  home, later = os.path.realpath(folder / "h"), time.time() + 3700
  if not re.match(PLAY, home) or re.match(PLAY, os.path.expanduser("~/.furb")): return f"the home of a play and that of a person are not told apart: {home}"
  if forgotten(every=0, only=home) or len(lives([str(folder)])) < 4: return "a play of some seconds was taken for a forgotten one"
  log = next((folder / "h/sessions").glob("*/main/log")); stood = log.stat()
  os.utime(log, (later, later))
  if forgotten(every=0, only=home, now=later) or len(lives([str(folder)])) < 4: return "a play that wrote a moment ago was taken for a forgotten one"
  os.utime(log, (stood.st_atime, stood.st_mtime))
  forgotten(every=0, only=home, now=later); until = time.monotonic() + 15
  while left := lives([str(folder)]):
    if time.monotonic() > until: return f"an hour after a play was left {len(left)} of its processes live on"
    time.sleep(0.05)

def asked(base):
  """What is wrong with the end of a program that asks a model once who asked it was killed: nobody reads its answer, and two of them waited for the network for 15 hours."""
  nobody, login = "http://127.0.0.1:9", {"access": "a", "refresh": "r", "expires": int(time.time() + 9000) * 1000, "account": "a"}
  asks = {"claude": ("haiku", {"accounts": [], "order": "list", "credits": False, "command": [sys.executable, str(ROOT / "kits/claude/try.py"), "play", "refused connection"]}), "codex": ("codex/one", {"login": {"file": "login"}}), "openai": ("openrouter/maker/one", {"services": [{"name": "openrouter", "url": f"{nobody}/api/v1"}]})}
  settings, history, wrong, runs = {"quiet": 9, "stall": 19, "keep": 2}, [["told", "a"]], [], {}
  for name, (model, more) in asks.items():
    at = base / name; (at / "home").mkdir(parents=True); (at / "login").write_text(json.dumps(login))
    (at / "ask.json").write_text(json.dumps({"model": model, "models": [model], "effort": "low", "system": "You are furb.", "history": history, "same": 0, "agent": "main", "settings": {**settings, **more}}))
    env = {**os.environ, "HOME": str(at / "home"), "XDG_STATE_HOME": str(at / "home"), "OPENROUTER_API_KEY": "none", "FURB_OPENAI_URL": nobody}
    runs[name] = subprocess.Popen(["sh", "-c", '"$@" < ask.json > out 2> err & echo $!; wait', "sh", sys.executable, "-B", str(ROOT / f"kits/{name}/{name}.py")], cwd=at, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
  for name, one in runs.items():
    at, pid, until = base / name, int(one.stdout.readline()), time.monotonic() + 60
    while '"waits"' not in (at / "out").read_text() and time.monotonic() < until: time.sleep(0.05)
    one.kill(); one.wait(); until = time.monotonic() + 20
    while time.monotonic() < until and subprocess.run(["ps", "-p", str(pid)], stdout=subprocess.DEVNULL).returncode == 0: time.sleep(0.1)
    if "who asked is gone" not in (said := (at / "err").read_text()): wrong.append(f"20 s after who asked it was killed {name}.py does not say that it ends for that. It said {(at / 'out').read_text()[-300:]!r} and {said[-300:]!r}")
    subprocess.run(["kill", "-9", str(pid)], stderr=subprocess.DEVNULL)
    shutil.rmtree(at)
  return wrong

def begun():
  """What is wrong with what a landing begins and hears only later, as its push: ended, it must not lie there as a dead process until then."""
  import land
  run, until = land.begun("echo", "said"), time.monotonic() + 10
  while state := subprocess.run(["ps", "-o", "stat=", "-p", str(run.pid)], capture_output=True, text=True).stdout.strip():
    if time.monotonic() > until: return f"10 s after its end what a landing began still stands as {state}"
    time.sleep(0.05)
  if (heard := land.heard(run, time.monotonic() + 5)) != (0, "said"): return f"a landing hears {heard} of what ended before it asked"

def main():
  base, wrong = TMP / f"furb-gone/{os.getpid()}", []
  names = "stopped", "killed", "planted"
  runs = {name: subprocess.Popen([sys.executable, "-B", "-c", CHILD, str(ROOT / "xtask/check"), str(base / name), name], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True) for name in names}
  try:
    for name, one in runs.items():
      if one.stdout.readline() != "up\n": return print(f"FAULT the check that is to be {name} never began, so this proves nothing") or 1
      if len(lives([str(base / name)])) < 4: wrong.append(f"of the check that is to be {name}, the daemon, the supervisor, the command and what this left behind it are not all seen, so this proves nothing")
    began = time.monotonic()
    runs["stopped"].terminate(); runs["killed"].kill()
    for name in names[:2]:
      runs[name].wait()
      while (left := lives([str(base / name)])) or (base / name).exists():
        if time.monotonic() - began > 15: wrong.append(f"15 s after a check was {name}, {len(left)} of its processes live, and its folder {'stands' if (base / name).exists() else 'is gone'}"); break
        time.sleep(0.05)
    took = time.monotonic() - began
    if len(lives([str(base / "planted")])) < 4: wrong.append("a check that still runs lost what it uses")
    runs["planted"].kill(); runs["planted"].wait()
    if said := late(base): wrong.append(said)
    if not lives([str(base / "planted")]): wrong.append("the control is not seen: a check that told nobody of its folder left nothing")
    elif said := old(base / "planted"): wrong.append(said)
    wrong += asked(base / "asked"); (base / "asked").rmdir()
    if said := begun(): wrong.append(said)
  finally:
    for one in runs.values(): one.kill()
    for name in names: over([str(base / name)], True)
    if base.exists(): base.rmdir()
  print(*[f"FAULT {one}" for one in wrong] or [f"what a stopped and a killed check started was gone after {took:.1f} s, one beside them kept its own, what nobody ended went after an hour, and the control is seen"], sep="\n")
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())
