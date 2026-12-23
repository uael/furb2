"""gone: is all that a check started gone soon after the check, however it ended?

A stop of a check left its daemon, its command and its folder alive for ever: a person stopped an agent, and seven daemons served on. So one check is stopped here and one is killed, each with a session that runs a
command of ten minutes with another one that it left behind, and all of it must go, while a third check at work beside them keeps its own. The control is that third one, which never told check/after.py of its folder: once killed, what it started must be seen to stay."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.gone]
# when = "after"
# builds = true
# reads = ["check/scripted", "check/after.py"]
# ///
import os, pathlib, signal, subprocess, sys, time
sys.dont_write_bytecode = True
from after import lives, over
from kills import ROOT, TMP

CHILD = """import pathlib, sys, time
sys.path.insert(0, sys.argv[1]); import kills
if sys.argv[3] == "planted": kills.goes = lambda folder: folder
s = kills.Session(pathlib.Path(sys.argv[2]), 1)
(s.folder / "h/kits/scripted/words").write_text("await bash('(sleep 601 > /dev/null 2>&1 &); echo begun > begun; exec sleep 600')")
s.start(); s.until("socket", 60, s.say); s.until("command", 60, (s.work / "begun").exists)
print("up", flush=True); time.sleep(600)"""

def main():
  base, wrong = TMP / f"furb-gone/{os.getpid()}", []
  names = "stopped", "killed", "planted"
  runs = {name: subprocess.Popen([sys.executable, "-B", "-c", CHILD, str(ROOT / "check"), str(base / name), name], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True) for name in names}
  try:
    for name, one in runs.items():
      if one.stdout.readline() != "up\n": return print(f"FAULT the check that is to be {name} never began, so this proves nothing") or 1
      if len(lives(str(base / name))) < 4: wrong.append(f"of the check that is to be {name}, the daemon, the supervisor, the command and what this left behind it are not all seen, so this proves nothing")
    began = time.monotonic()
    runs["stopped"].terminate(); runs["killed"].kill()
    for name in names[:2]:
      runs[name].wait()
      while (left := lives(str(base / name))) or (base / name).exists():
        if time.monotonic() - began > 15: wrong.append(f"15 s after a check was {name}, {len(left)} of its processes live, and its folder {'stands' if (base / name).exists() else 'is gone'}"); break
        time.sleep(0.05)
    took = time.monotonic() - began
    if len(lives(str(base / "planted"))) < 4: wrong.append("a check that still runs lost what it uses")
    runs["planted"].kill(); runs["planted"].wait()
    if not lives(str(base / "planted")): wrong.append("the control is not seen: a check that told nobody of its folder left nothing")
  finally:
    for one in runs.values(): one.kill()
    for name in names: over(str(base / name), True)
    if base.exists(): base.rmdir()
  print(*[f"FAULT {one}" for one in wrong] or [f"what a stopped and a killed check started was gone after {took:.1f} s, one beside them kept its own, and the control is seen"], sep="\n")
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())
