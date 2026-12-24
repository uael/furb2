"""alone: does furb work with none of its kits, and does each of them work as the kit of a stranger?

It starts the checks that play the real program again, in two worlds. In `none` the folder of furb holds no kit at all, so only the script
that stands for a model is there. In `strangers` that folder holds none as well, and a copy of each kit lies where a person puts his own,
`$FURB_HOME/kits`. A small program in front of furb makes the world, so each check runs unchanged.

  uv run --no-project -p 3.14 --with pyte --with taplo python -B xtask/check/alone.py [none] [strangers] [breaks] [kills] [run] [window] [settings] [2/6] [80]
      a world, checks of it, the second of six parts of the cases and scenarios, and how many kills. With none of them it is all. Each verdict comes as it ends.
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
READY = (ROOT / "target/ready").resolve()  # its program and its texts landed together. Those of the tree change while others work, and the program of one moment met the texts of another
HOME = ROOT if os.environ.get("FURB") or not (READY / "furb").exists() else READY

def world(base, name, plant=False):
  """The folder of furb with no kit in it, and the program that stands in front of furb. It gives the paths of both."""
  root, copies, front, program = base / name / "root", base / name / "copies", base / name / "furb", base / name / "program"
  (root / "kits").mkdir(parents=True)
  shutil.copy(os.environ.get("FURB") or (READY / "furb" if HOME == READY else ROOT / "target/debug/furb"), program)  # a landing moves the one that stands there
  for part, landed in ("crates/furb-agent/text", "text"), ("crates/furb-agent/interpreter", "interpreter"), ("crates/furb-window/widgets", "window"): shutil.copytree(next(p for p in (HOME / part, HOME / landed) if p.is_dir()), root / part, symlinks=True)
  if plant and name == "none":
    engine = root / "crates/furb-agent/text/engine.py"
    text = engine.read_text()
    assert text.count("def bash(") == 1
    engine.write_text(text.replace("def bash(", "def bash(command, *more, **words):\n  kits['agents']\n  return bash_(command, *more, **words)\n\ndef bash_("))
  lines = ["#!/bin/sh"]
  if name == "strangers":
    shutil.copytree(HOME / "kits", copies, ignore=shutil.ignore_patterns("__pycache__"))
    for agent in copies.glob("*/agent.py"): agent.write_text(agent.read_text() + MARK)
    if plant:
      agent = copies / "agents/agent.py"
      agent.write_text(agent.read_text() + "\nasync def start_agent(*_, **__): raise Refused('this copy is broken')\n")
    lines += [f'home="${{FURB_HOME:-$HOME/.furb}}/kits"', f"""for kit in '{copies}'/*; do test -e "$home/${{kit##*/}}" || {{ mkdir -p "$home"; cp -R "$kit" "$home/"; }}; done"""]
  front.write_text("\n".join([*lines, f"exec '{program}' \"$@\"", ""]))
  front.chmod(0o755)
  return root, front

def checks(name, many, part, parts):
  agents = [n for n, f in breaks.CASES.items() if "start_agent(" in inspect.getsource(f)]
  yield "breaks", [n for n in breaks.CASES if name != "none" or n not in agents][part::parts]
  yield "kills", [str(many), "3", "4"]
  yield "run", []
  yield "window", [n for n in window.SCENARIOS if name != "none" or n not in NEEDS][part::parts]
  if name == "strangers": yield "settings", []

def played(root, front, name, only=None, many=80, part=0, parts=1):
  """Each check in that world, with its fault or nothing."""
  env = {**os.environ, "FURB": str(front), "FURB_BIN": str(front), "FURB_ROOT": str(root)}
  for check, words in checks(name, many, part, parts):
    if only and check not in only: continue
    got = subprocess.run([sys.executable, "-B", f"xtask/check/{check}.py", *words], cwd=ROOT, env=env, capture_output=True, text=True)
    yield check, (got.stdout + got.stderr)[-1500:].strip() if got.returncode else ""

def main():
  plant, words = "--plant" in sys.argv, [w for w in sys.argv[1:] if w != "--plant"]
  many = next((int(w) for w in words if w.isdigit()), 80)
  part, parts = next((map(int, w.split("/")) for w in words if "/" in w), (1, 1))
  names, only = [w for w in ("none", "strangers") if w in words] or ["none", "strangers"], {*words} & {"breaks", "kills", "run", "window", "settings"}
  base, bad = kills.TMP / f"furb-alone/{os.getpid()}", []
  for name in names:
    told = played(*world(base, name, plant), name, {"breaks"} if plant else only, many, part - 1, parts)
    if plant:
      told = dict(told)
      seen = bool(told["breaks"])
      print(f"{name}: the control is {'seen' if seen else 'NOT SEEN'}: {told['breaks'].splitlines()[-1] if seen else 'breaks holds'}")
      if not seen: bad.append(name)
    else:
      for check, fault in told:
        print(f"{'FAULT ' if fault else ''}{name}: {check} {'fails: ' + fault if fault else 'holds'}", flush=True)
        if fault: bad.append(check)
  shutil.rmtree(base, ignore_errors=True)
  print(f"{len(names)} worlds, {len(bad)} faults")
  return bool(bad)

if __name__ == "__main__": sys.exit(main())
