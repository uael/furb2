"""alone: does furb work with none of its kits, and does each of them work as the kit of a stranger?

It starts the checks that play the real program again, in two worlds. In `none` the folder of furb holds no kit at all, so only the script
that stands for a model is there. In `strangers` that folder holds none as well, and a copy of each kit lies where a person puts his own,
`$FURB_HOME/kits`. A small program in front of furb makes the world, so each check runs unchanged.

  uv run --no-project -p 3.14 --with pyte --with taplo python -B xtask/check/alone.py [none] [strangers] [breaks] [kills] [run] [window] [settings] [2/6] [80] [NAME ..]
      a world, checks of it, the second of six parts of the cases and scenarios, how many kills, and cases by their names. With none of them it is all. Each verdict comes as it ends, the plays go side by side, and what held stands for the same files, so a run that was cut goes on where it was.
  ... xtask/check/alone.py --plant    the control: a core that needs a kit, and a copy that is broken: each world must fail

Without kits each case and scenario is left out that a kit brings or whose source uses one, by a verb, a command or its folder, and those of NEEDS."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "taplo"]
# [tool.furb.alone]
# when = "asked"
# builds = true
# ///
import concurrent.futures, hashlib, inspect, os, pathlib, re, shutil, subprocess, sys, time
import breaks, kills, window

ROOT = pathlib.Path(__file__).resolve().parents[2]
MARK = "\n# the copy of a stranger\n"
MOST = 600  # seconds of one play
NEEDS = {"signs", "settings", "paid", "above", "source", "askedby",  # a skill, a key of a kit, cost() for each agent, which the kit agents gives in place of the one of the engine, the rules above a folder, the code of fork(), and a word to an agent of another session
  "contexts", "logins", "slashes", "sessions", "refusals", "window strays"}  # the files of rules, the providers, a skill, the list beside the room, the words of a wrong answer and those of an image that is not there, each drawn by the window of its kit
FILE = {"ownfurb", "rollback", "kitgone", "snapshot", "window lands", "window newer", "window trial"}  # they ask what lies in the folder of a build, its program or its own kits, and in `strangers` a script stands there and no kit. The three of the window bring a newer build in place of that program. `snapshot` takes one text for two homes, and there each has its own kits
READY = (ROOT / "target/ready").resolve()  # its program and its texts landed together. Those of the tree change while others work, and the program of one moment met the texts of another
HOME = ROOT if os.environ.get("FURB") or not (READY / "furb").exists() else READY

def used(those, words={}):
  """Which of these cases or scenarios are of a kit: its own check.py brings them, or their source uses a verb that no other text of furb has, that verb as a command, a path into its folder, or a look at which kits stand. words is what the model says in each."""
  public = lambda text: {*re.findall(r"(?m)^(?:async )?def ([a-z]\w*)\(.*:\n  [frt]?\"{3}", text)}  # a verb says what it does, and a helper seldom
  agents = [*(ROOT / "kits").glob("*/agent.py")]
  verbs = "|".join(sorted(set().union(*(public(a.read_text()) for a in agents)) - public((ROOT / "crates/furb-agent/text/engine.py").read_text())))
  kit = "|".join(sorted(a.parent.name for a in agents))
  find = re.compile(rf"(?<![.\w])(?<!def )(?:{verbs})\(|(?<![\w.])/(?:{verbs})\b|\bkits[/.](?:{kit})\b|\bkit\(['\"]|['\"] in kits\b").search
  return {n for n, f in those.items() if inspect.getsourcefile(f).startswith(f"{ROOT}/kits/") or find(inspect.getsource(f).replace(f.__doc__ or "\0", "") + words.get(n, ""))}

def world(base, name, plant=False):
  """The folder of furb with no kit in it, and the program that stands in front of furb. It gives the paths of both. In `plain` its own kits stand there."""
  root, copies, front, program = base / name / "root", base / name / "copies", base / name / "furb", base / name / ("program" if name == "strangers" else "furb")  # with nothing to put in its place the program stands there itself, where a case asks for it
  (root / "kits").mkdir(parents=True); (base / name / "snapshots").mkdir()
  shutil.copy(os.environ.get("FURB") or (READY / "furb" if HOME == READY else ROOT / "target/debug/furb"), program)  # a landing moves the one that stands there
  for part, landed in ("crates/furb-agent/text", "text"), ("crates/furb-agent/interpreter", "interpreter"), ("crates/furb-window/widgets", "window"): shutil.copytree(next(p for p in (HOME / part, HOME / landed) if p.is_dir()), root / part, symlinks=True)
  if plant and name == "none":
    engine = root / "crates/furb-agent/text/engine.py"
    text = engine.read_text()
    assert text.count("def bash(") == 1
    engine.write_text(text.replace("def bash(", "def bash(command, *more, **words):\n  kits['agents']\n  return bash_(command, *more, **words)\n\ndef bash_("))
  if name == "plain": shutil.copytree(HOME / "kits", root / "kits", ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
  if name == "strangers":
    shutil.copytree(HOME / "kits", copies, ignore=shutil.ignore_patterns("__pycache__"))
    for agent in copies.glob("*/agent.py"): agent.write_text(agent.read_text() + MARK)
    if plant:
      agent = copies / "agents/agent.py"
      agent.write_text(agent.read_text() + "\nasync def start_agent(*_, **__): raise Refused('this copy is broken')\n")
    lines = ["#!/bin/sh", 'home="${FURB_HOME:-$HOME/.furb}/kits"', f"""for kit in '{copies}'/*; do test -e "$home/${{kit##*/}}" || {{ mkdir -p "$home"; cp -R "$kit" "$home/"; }}; done"""]
    front.write_text("\n".join([*lines, f"exec '{program}' \"$@\"", ""]))
  front.chmod(0o755)
  return root, front

def checks(name, many, part, parts):
  """Each play of that world as (check, words), the long ones first."""
  if part == 0: yield from [("kills", (str(many), "3", "4")), ("run", ()), *[("settings", ())] * (name == "strangers")]
  for check, those in ("breaks", breaks.CASES), ("window", window.SCENARIOS):
    out = used(those, window.WORDS if check == "window" else {}) | NEEDS if name == "none" else FILE
    yield from [(check, (n,)) for n in those if n not in out and f"{check} {n}" not in out][part::parts]

def controls(name):
  """A few cases that need what is planted in that world: each of them must be red."""
  kits = used(breaks.CASES)
  needs = [n for n, f in breaks.CASES.items() if n not in FILE and "bash(" in inspect.getsource(f) and ("start_agent(" in inspect.getsource(f) if name == "strangers" else n not in kits)]
  return [("breaks", (n,)) for n in needs[:4]]

def play(made, one):
  """What a check says in a world when it fails, or nothing, and its seconds."""
  (root, front), (check, words), began = made, one, time.monotonic()
  env = {**os.environ, "FURB": str(front), "FURB_BIN": str(front), "FURB_ROOT": str(root), "FURB_TEXTS": str(root), "SNAPSHOTS": str(front.parent / "snapshots"), **({"NO_KITS": "1"} if front.parent.name == "none" else {})}
  run = subprocess.Popen([sys.executable, "-B", f"xtask/check/{check}.py", *words], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
  try: said = run.communicate(timeout=MOST)[0]
  except subprocess.TimeoutExpired:
    run.kill()
    return f"it did not end in {MOST} s", time.monotonic() - began
  return (said[-1500:].strip() or f"exit {run.returncode} with no word") if run.returncode else "", time.monotonic() - began

def stood(place):
  """The file that holds what held in a world of these very files: its texts, its program and the checks."""
  sums, checks = hashlib.sha256(), ROOT / "xtask/check"
  for path in sorted(p for top in (place, checks) for p in top.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != "furb" * (place in p.parents and (place / "program").exists())): sums.update(path.name.encode() + b"\0" + path.read_bytes())
  (at := ROOT / "target/alone").mkdir(parents=True, exist_ok=True)
  (file := at / f"{place.name}-{sums.hexdigest()[:16]}").touch()
  for old in sorted(at.glob(f"{place.name}-*"), key=lambda p: p.stat().st_mtime)[:-3]: old.unlink(missing_ok=True)
  return file

def judged(base, name, those, plant=False):
  """The faults of a world. A play that is red there is played once more, beside one with the kits of furb in their place: red in both is no fault of this world, and another check tells it."""
  made, plain, faults = world(base, name, plant), world(base, "plain"), []
  kept = None if plant else stood(base / name)
  held = {*kept.read_text().splitlines()} if kept else {*()}
  if left := [one for one in those if " ".join((one[0], *one[1])) in held]: print(f"{name}: {len(left)} of {len(those)} held before on these very files", flush=True)
  those = [one for one in those if one not in left]
  with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 4) as pool:
    def each(one):
      why, took = play(made, one)
      print(f"{name}: {' '.join((one[0], *one[1]))} {'is red, and plays again' if why else 'holds'} ({took:.1f} s){': ' + why.splitlines()[-1][:300] if why else ''}", flush=True)
      if kept and not why:
        with kept.open("a") as file: file.write(" ".join((one[0], *one[1])) + "\n")
      return one, why
    red = [one for one, why in pool.map(each, those) if why]
    for one, (own, _), (why, _) in zip(red, pool.map(lambda one: play(plain, one), red), pool.map(lambda one: play(made, one), red)):
      said = "red with the kits of furb too, so no fault of this world" if own else "FAULT" if why else "red once and not again"
      print(f"{name}: {' '.join((one[0], *one[1]))}: {said}: {(own or why).splitlines()[-1][:400]}\n{(own or why)[-1200:]}", flush=True)
      if why and not own: faults.append(one)
  shutil.rmtree(base / name, ignore_errors=True); shutil.rmtree(base / "plain", ignore_errors=True)
  return faults

def main():
  plant, words = "--plant" in sys.argv, [w for w in sys.argv[1:] if w != "--plant"]
  many = next((int(w) for w in words if w.isdigit()), 80)
  part, parts = next((map(int, w.split("/")) for w in words if "/" in w), (1, 1))
  names, only = [w for w in ("none", "strangers") if w in words] or ["none", "strangers"], {*words} & {"breaks", "kills", "run", "window", "settings"}
  cases = {*words} & {*breaks.CASES, *window.SCENARIOS}
  base, bad, played = kills.goes(kills.TMP / f"furb-alone/{os.getpid()}"), 0, 0
  for name in names:
    those = controls(name) if plant else [one for one in checks(name, many, part - 1, parts) if (not only or one[0] in only) and (not cases or one[1][:1] and one[1][0] in cases)]
    if name == "none" and not plant: print(f"none: left out are {len(used(breaks.CASES))} of {len(breaks.CASES)} cases and {len(used(window.SCENARIOS, window.WORDS))} of {len(window.SCENARIOS)} scenarios, which are of a kit")
    faults = judged(base, name, those, plant)
    played += len(those)
    if plant: print(f"{name}: the control is {'seen' if faults else 'NOT SEEN'} by {len(faults)} of {len(those)} cases")
    bad += not faults if plant else len(faults)
  shutil.rmtree(base, ignore_errors=True)
  print(f"{len(names)} worlds, {played} plays, {bad} faults")
  return bool(bad or not played)

if __name__ == "__main__": sys.exit(main())
