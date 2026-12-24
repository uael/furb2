"""alone: does furb work with none of its kits, and does each of them work as the kit of a stranger?

It starts the checks that play the real program again, in two worlds. In `none` the folder of furb holds no kit at all, so only the script
that stands for a model is there. In `strangers` that folder holds none as well, and a copy of each kit lies where a person puts his own,
`$FURB_HOME/kits`. A small program in front of furb makes the world, so each check runs unchanged.

  uv run --no-project -p 3.14 --with pyte --with taplo python -B xtask/check/alone.py [none] [strangers] [kills]
  ... xtask/check/alone.py --plant    the control: a core that needs a kit, and a copy that is broken: each world must fail

Without kits these are left out: the cases that call start_agent(), and the scenarios `signs` and `settings`, which use a skill and a key of a kit."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "taplo"]
# [tool.furb.alone]
# when = "asked"
# builds = true
# ///
import inspect, os, pathlib, shutil, subprocess, sys
import breaks, kills, window

ROOT = pathlib.Path(__file__).resolve().parents[2]
MARK = "\n# the copy of a stranger\n"
NEEDS = {"signs", "settings"}

def world(base, name, plant=False):
  """The folder of furb with no kit in it, and the program that stands in front of furb. It gives the paths of both."""
  root, copies, front = base / name / "root", base / name / "copies", base / name / "furb"
  (root / "kits").mkdir(parents=True)
  for part in "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-window/widgets": shutil.copytree(ROOT / part, root / part, symlinks=True)
  if plant and name == "none":
    engine = root / "crates/furb-agent/text/engine.py"
    text = engine.read_text()
    assert text.count("def bash(") == 1
    engine.write_text(text.replace("def bash(", "def bash(command, *more, **words):\n  kits['agents']\n  return bash_(command, *more, **words)\n\ndef bash_("))
  lines = ["#!/bin/sh"]
  if name == "strangers":
    shutil.copytree(ROOT / "kits", copies, ignore=shutil.ignore_patterns("__pycache__"))
    for agent in copies.glob("*/agent.py"): agent.write_text(agent.read_text() + MARK)
    if plant:
      agent = copies / "agents/agent.py"
      agent.write_text(agent.read_text() + "\nasync def start_agent(*_, **__): raise Refused('this copy is broken')\n")
    lines += [f'home="${{FURB_HOME:-$HOME/.furb}}/kits"', f"""for kit in '{copies}'/*; do test -e "$home/${{kit##*/}}" || {{ mkdir -p "$home"; cp -R "$kit" "$home/"; }}; done"""]
  front.write_text("\n".join([*lines, f"exec '{ROOT / 'target/debug/furb'}' \"$@\"", ""]))
  front.chmod(0o755)
  return root, front

def checks(name, many):
  agents = [n for n, f in breaks.CASES.items() if "start_agent(" in inspect.getsource(f)]
  if name == "none": yield "breaks", [n for n in breaks.CASES if n not in agents]
  else: yield "breaks", []
  yield "kills", [str(many), "3", "4"]
  yield "run", []
  yield "window", [n for n in window.SCENARIOS if n not in NEEDS] if name == "none" else []
  if name == "strangers": yield "settings", []

def played(root, front, name, only=None, many=80):
  """Each check in that world, with its fault or nothing."""
  env = {**os.environ, "FURB": str(front), "FURB_BIN": str(front), "FURB_ROOT": str(root)}
  for check, words in checks(name, many):
    if only and check not in only: continue
    got = subprocess.run([sys.executable, "-B", f"xtask/check/{check}.py", *words], cwd=ROOT, env=env, capture_output=True, text=True)
    yield check, (got.stdout + got.stderr)[-1500:].strip() if got.returncode else ""

def main():
  plant, words = "--plant" in sys.argv, [w for w in sys.argv[1:] if w != "--plant"]
  many = next((int(w) for w in words if w.isdigit()), 80)
  names = [w for w in words if not w.isdigit()] or ["none", "strangers"]
  base, bad = kills.TMP / f"furb-alone/{os.getpid()}", []
  for name in names:
    told = dict(played(*world(base, name, plant), name, {"breaks"} if plant else None, many))
    if plant:
      seen = bool(told["breaks"])
      print(f"{name}: the control is {'seen' if seen else 'NOT SEEN'}: {told['breaks'].splitlines()[-1] if seen else 'breaks holds'}")
      if not seen: bad.append(name)
    else:
      for check, fault in told.items():
        print(f"{'FAULT ' if fault else ''}{name}: {check} {'fails: ' + fault if fault else 'holds'}", flush=True)
        if fault: bad.append(check)
  shutil.rmtree(base, ignore_errors=True)
  print(f"{len(names)} worlds, {len(bad)} faults")
  return bool(bad)

if __name__ == "__main__": sys.exit(main())
