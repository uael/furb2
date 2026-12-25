"""alone: does furb work with none of its kits, and does each of them work as the kit of a stranger?

It starts the checks that play the real program again, in two worlds. In `none` the folder of furb holds no kit at all, so only the script
that stands for a model is there. In `strangers` that folder holds none as well, and a copy of each kit lies where a person puts his own,
`$FURB_HOME/kits`. A small program in front of furb makes the world, so each check runs unchanged.

  uv run --no-project -p 3.14 --with pyte --with taplo python -B xtask/check/alone.py [none] [strangers] [breaks] [kills] [run] [window] [settings] [2/6] [80] [NAME ..]
      a world, checks of it, the second of six parts, how many kills, and cases by their names. With none of them it is all. The first part has the control. Each verdict comes as it ends, the plays go side by side, and what held stands for the same files, so a run that was cut goes on where it was.
  ... xtask/check/alone.py --plant    the control alone: a core that needs a kit, and a copy that is broken: each world must fail

Without kits each case and scenario is left out that a kit brings or whose source uses one, by a verb, a command or its folder, and those of NEEDS. The random kills are left out there too: a second agent and a kit are part of their work."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "taplo"]
# [tool.furb.alone]
# when = "rare"
# builds = true
# split = 64
# ///
import concurrent.futures, hashlib, inspect, os, pathlib, re, shutil, subprocess, sys, time
import breaks, kills, window
from kills import share

ROOT = pathlib.Path(__file__).resolve().parents[2]
MARK = "\n# the copy of a stranger\n"
MOST, LAST = 100, 45  # seconds of one play, and of one wait of a scenario: what holds there takes 60 s at most, and one that is red plays a second time before the 240 s of a part are over
NEEDS = {"signs", "settings", "paid", "above", "source", "askedby",  # a skill, a key of a kit, cost() for each agent, which the kit agents gives in place of the one of the engine, the rules above a folder, the code of fork(), and a word to an agent of another session
  "contexts", "logins", "slashes", "sessions", "refusals", "window strays", "window tells", "window trial", "window begins", "window elsewhere", "window chips", "window versions", "window inherits", "window corrects", "window trails", "window files_once", "spare_kid"}  # the files of rules, the providers, a skill, the list beside the room, the words of a wrong answer, those of an image that is not there, the card of a question, a guest, the list of skills, the other sessions, a picture, the services of openai, what the kit projects reads of other sessions, the context beside the input, twice, and a copy of an agent, each of its kit
FILE = {"unlaid", "ownfurb", "ownaway", "rollback", "kitgone", "inplace", "snapshot", "lent", "shuttake", "window lands", "window newer", "window trial", "window updates", "window lists_skills"}  # thirty agents that each read all kits twice take longer than one play has, here as with the kits of furb, so that one plays in `none`. The others ask what lies in the folder of a build, its program or its own kits, and in `strangers` a script stands there and no kit. `shuttake` and four of the window bring a newer build in place of that program, and `lists_skills` reads whose a skill is. `snapshot` takes one text for two homes, and there each has its own kits
CONTROL = {"none": ("slow", "stops"), "strangers": ("halfway", "young")}  # cases that need what is planted in that world: a command of a program, and a second agent
READY = (ROOT / "target/ready").resolve()  # its program and its texts landed together. Those of the tree change while others work, and the program of one moment met the texts of another
HOME = ROOT if os.environ.get("FURB") or not (READY / "furb").exists() else READY

def used(those, words={}):
  """Which of these cases or scenarios are of a kit: its own check.py brings them, or their source uses a verb that no other text of furb has, that verb or one of its window as a command, a path into its folder, or a look at which kits stand. words is what the model says in each."""
  public = lambda text: {*re.findall(r"(?m)^(?:async )?def ([a-z]\w*)\(.*:\n  [frt]?\"{3}", text)}  # a verb says what it does, and a helper seldom
  agents = [*(ROOT / "kits").glob("*/agent.py")]
  verbs = "|".join(sorted(set().union(*(public(a.read_text()) for a in agents)) - public((ROOT / "crates/furb-agent/text/engine.py").read_text())))
  kit = "|".join(sorted(a.parent.name for a in agents))
  shown = "".join(sorted({"|" + n.strip("_") for w in (ROOT / "kits").glob("*/window.py") for n in re.findall(r"(?m)^@command\ndef (\w+)", w.read_text())})) if words else ""  # a case speaks to the session, which has commands of the same name
  find = re.compile(rf"(?<![.\w])(?<!def )(?:{verbs})\(|(?<![\w.])/(?:{verbs}{shown})\b|\bkits[/.](?:{kit})\b|\bkit\(['\"]|['\"] in kits\b").search
  says = re.compile(r"(?m)^KITS = ").search  # a case or a scene in a file of its own says there what it takes from a kit, so nobody has to add it to a list here
  return {n for n, f in those.items() if inspect.getsourcefile(f).startswith(f"{ROOT}/kits/") or says(pathlib.Path(inspect.getsourcefile(f)).read_text()) or find(inspect.getsource(f).replace(f.__doc__ or "\0", "") + words.get(n, ""))}

def world(base, name, plant=False):
  """The folder of furb with no kit in it, and the program that stands in front of furb. It gives the paths of both. In `plain` its own kits stand there."""
  at = base / f"{name}{'-planted' * plant}"
  root, copies, front, program = at / "root", at / "copies", at / "furb", at / ("program" if name == "strangers" else "furb")  # with nothing to put in its place the program stands there itself, where a case asks for it
  (root / "kits").mkdir(parents=True); (at / "snapshots").mkdir()
  shutil.copy(os.environ.get("FURB") or (READY / "furb" if HOME == READY else ROOT / "target/debug/furb"), program)  # a landing moves the one that stands there
  for part, landed in ("crates/furb-agent/text", "text"), ("crates/furb-agent/interpreter", "interpreter"), ("crates/furb-window/widgets", "window"): shutil.copytree(next(p for p in (HOME / part, HOME / landed) if p.is_dir()), root / part, symlinks=True)
  if plant and name == "none":
    engine = root / "crates/furb-agent/text/engine.py"
    text = engine.read_text()
    assert text.count("def bash(") == 1
    engine.write_text(text.replace("def bash(", "def bash(command, *more, **words):\n  kits['agents']\n  return bash_(command, *more, **words)\n\ndef bash_("))
  if name == "plain": shutil.copytree(HOME / "kits", root / "kits", ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
  if name == "strangers":
    shutil.copytree(HOME / "kits", copies, ignore=shutil.ignore_patterns("__pycache__", "try*.py", "check.py"))
    for agent in copies.glob("*/agent.py"): agent.write_text(agent.read_text() + MARK)
    if plant:
      agent = copies / "agents/agent.py"
      agent.write_text(agent.read_text() + "\nasync def start_agent(*_, **__): raise Refused('this copy is broken')\n")
    lines = ["#!/bin/sh", 'home="${FURB_HOME:-$HOME/.furb}/kits"', f"""for kit in '{copies}'/*; do test -e "$home/${{kit##*/}}" || {{ mkdir -p "$home"; cp -R "$kit" "$home/"; }}; done"""]
    front.write_text("\n".join([*lines, f"exec '{program}' \"$@\"", ""]))
  front.chmod(0o755)
  return root, front

def checks(name, many):
  """Each play of that world as (check, words), the long ones first."""
  yield from [("run", ()), *[("kills", (str(many), "3", "4")), ("settings", ())] * (name == "strangers")]
  for check, those in ("breaks", breaks.CASES), ("window", window.SCENARIOS):
    out = used(those, window.WORDS if check == "window" else {}) | NEEDS if name == "none" else FILE
    yield from [(check, (n,)) for n in those if n not in out and f"{check} {n}" not in out]

def play(made, one):
  """What a check says in a world when it fails, or nothing, and its seconds."""
  (root, front), (check, words), began = made, one, time.monotonic()
  env = {**os.environ, "FURB": str(front), "FURB_BIN": str(front), "FURB_ROOT": str(root), "FURB_TEXTS": str(root), "TRY_LAST": str(LAST), "SNAPSHOTS": str(front.parent / "snapshots"), **({"NO_KITS": "1"} if front.parent.name.startswith("none") else {})}
  if check == "kills" and (program := front.with_name("program")).exists(): env |= {"FURB": str(program), "FURB_BIN": str(program), "KITS_AT_HOME": str(front.with_name("copies"))}  # it tells a newer build by its program, so none stands in front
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

def judged(base, those):
  """Plays each (world, whether it is planted, check, words), all in one pool, and gives those that are a fault of their world: red there each time, and not with the kits of furb in their place. What is red in both another check tells."""
  tell = lambda one: f"{one[0]}{', planted' * one[1]}: {' '.join((one[2], *one[3]))}"
  made, plain, faults = {key: world(base, *key) for key in dict.fromkeys(one[:2] for one in those)}, world(base, "plain"), []
  kept = {name: stood(base / name) for name, plant in made if not plant}
  held = [one for one in those if not one[1] and " ".join((one[2], *one[3])) in kept[one[0]].read_text().splitlines()]
  if held: print(f"{len(held)} of {len(those)} held before on these very files", flush=True)
  def each(one):
    why, took = play(made[one[:2]], one[2:])
    print(f"{tell(one)} {'is red, and plays again' if why else 'holds'} ({took:.1f} s){': ' + why.splitlines()[-1][:300] if why else ''}", flush=True)
    if not why:
      if not one[1]:
        with kept[one[0]].open("a") as file: file.write(" ".join((one[2], *one[3])) + "\n")
      return
    for _again in range(1 if one[1] or took > 60 else 2):  # some scenes hold in one of two plays there, with the kits of furb too
      with concurrent.futures.ThreadPoolExecutor(2) as two: own, *more = (said for said, _ in two.map(lambda at: play(at, one[2:]), (plain, made[one[:2]])[:2 - one[1]]))  # what is planted is red already
      why = more[0] if more else why
      if own or not why: break
    said = "red with the kits of furb too, so no fault of this world" if own else "red once and not again" if not why else "red, as it must be" if one[1] else "FAULT"
    print(f"{tell(one)}: {said}{': ' + (own or why).splitlines()[-1][:400] if own or why else ''}{chr(10) + (own or why)[-1200:] if (own or why) and not one[1] else ''}", flush=True)
    if why and not own: faults.append(one)
  with concurrent.futures.ThreadPoolExecutor(2 if os.environ.get("CI") else os.cpu_count() or 4) as pool: [*pool.map(each, [one for one in those if one not in held])]
  return faults

def main():
  plant, words = "--plant" in sys.argv, [w for w in sys.argv[1:] if w != "--plant"]
  many = next((int(w) for w in words if w.isdigit()), 80)
  part, parts = next((map(int, w.split("/")) for w in words if "/" in w), (1, 1))
  names, only = [w for w in ("none", "strangers") if w in words] or ["none", "strangers"], {*words} & {"breaks", "kills", "run", "window", "settings"}
  cases = {*words} & {*breaks.CASES, *window.SCENARIOS}
  those = [(name, False, *one) for name in names for one in checks(name, many) if not plant and (not only or one[0] in only) and (not cases or one[1][:1] and one[1][0] in cases)]
  those, first = share(those[part - 1::parts]), share([part == 1])
  control = [(name, True, "breaks", (one,)) for name in names for one in CONTROL[name]] if plant or first == [True] and not only | cases else []
  if "none" in names and those: print(f"none: left out are {len(used(breaks.CASES))} of {len(breaks.CASES)} cases and {len(used(window.SCENARIOS, window.WORDS))} of {len(window.SCENARIOS)} scenarios, which are of a kit")
  base = kills.goes(kills.TMP / f"furb-alone/{os.getpid()}")
  try: faults = judged(base, control + those)
  finally: shutil.rmtree(base, ignore_errors=True)
  bad = len([one for one in faults if not one[1]])
  for name in dict.fromkeys(one[0] for one in control):
    seen = len([one for one in faults if one[:2] == (name, True)])
    print(f"{name}: the control is {'seen' if seen else 'NOT SEEN'} by {seen} of {len([one for one in control if one[0] == name])} cases")
    bad += not seen
  print(f"{len(names)} worlds, {len(those)} plays, {bad} faults")
  return bool(bad or not control + those)

if __name__ == "__main__": sys.exit(main())
