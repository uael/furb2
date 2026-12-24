"""stories.py: what a person can do with furb, in the order in which it is wanted, and how much of that a run has shown. docs/stories.toml is the list.

  python3 xtask/check/stories.py                     each story with its state, and what each expert has open now
  python3 xtask/check/stories.py NAME                one of them whole: its way, its lines, what each run said
  python3 xtask/check/stories.py --open [FOLDER]     each line that no run shows yet, the first wanted first, then what xtask/check/lessons.toml says that nothing holds, of all or of who works in that folder
  python3 xtask/check/stories.py --play fails|RUN...  play again only the runs that failed or were never played, or those that you name as they stand in the list
  python3 xtask/check/stories.py --play [NAME|now|next|later]... [--paid] [--again]    play the runs of these stories, three at once, on the newest furb that landed. One that holds and reads nothing that changed since is left out, but for --again
      A criterion, such as survive-kill, plays by its own name alone, whole and with nothing beside it, and that can take hours
  python3 xtask/check/stories.py --watch [SECONDS]   play what is now after each landing, and end as soon as a line changes its state. It asks no model
  python3 xtask/check/stories.py --judge             is the list right in itself? It runs with each commit

A line of a story holds only while its run ends well on the furb of now, so nobody writes a state down. A landing of what its check does not read changes nothing. A line with no run is one that nobody has shown.
A run is `CHECK`, `CHECK:CASE,CASE` as `cargo xtask check` takes them, or the name of a criterion of AGENTS.md, whose proof is that of xtask/check/accept.py.
`walks:SCENE,SCENE` plays scenes of what an agent reads and asks, by their whole names. `ONE + OTHER` is two runs, and the line holds when both do.
`paid: ` stands before a run that asks a real model. It is played with --paid alone."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.stories]
# when = "commit"
# reads = ["docs/stories.toml", "AGENTS.md", "xtask/check", "kits"]
# args = ["--judge"]
# ///
import os, sys
if sys.version_info < (3, 14): os.execvp("uv", ["uv", "run", "-q", "--no-project", "-p", "3.14", "python", "-B", __file__, *sys.argv[1:]])
import collections, concurrent.futures, faulthandler, json, pathlib, re, shutil, subprocess, tempfile, threading, time, tomllib
import accept
import all as checks

ROOT = checks.ROOT
LIST = ROOT / "docs/stories.toml"
WHEN = ("now", "next", "later")
SIGNS = {"holds": "✓", "fails": "✗", "older": "~", "none": "·"}
MOST = 900  # seconds that one run may take

def read(text):
  stories = tomllib.loads(text)["story"]
  for story in stories: story["lines"] = [{"run": "", **line} for line in story["lines"]]
  return stories

def folder(): return pathlib.Path(checks.git("rev-parse", "--path-format=absolute", "--git-common-dir").strip())
def kept():
  try: return json.loads((folder() / "furb-stories.json").read_text())
  except FileNotFoundError: return {}

def landed():
  """The newest furb that landed, or the one that FURB names, and the folder of its texts. Beside one that landed they are those of its commit, so what others have half written is never played."""
  furb = pathlib.Path(os.environ.get("FURB") or folder().parent / "target/ready/furb")
  return furb, own if ((own := furb.resolve().parent) / "crates/furb-agent/text/engine.py").exists() else ROOT

def now():
  """What a run is played on: a short name for who reads it, and one that changes with the program and its texts."""
  furb, root = landed()
  if root != ROOT: return f"{root.name[:9]} {root.name}"
  return f"{checks.git('rev-parse', '--short', 'HEAD').strip()} {checks.number(checks.tree('stories'), checks.TEXTS)}-{furb.stat().st_mtime_ns // 10**9 if furb.exists() else 'none'}"
def same(one, other): return one.split()[-1] == other.split()[-1]

def ground():
  """What each run is played on, as a function of it: the build, then one number of all that its check reads. So a landing of what it does not read lets it hold.
  The program and its texts are those that landed, and what stands in xtask/check/ is that of this tree."""
  files, (_, root), at = checks.tree("stories"), landed(), now()
  known, stood = checks.found(files), files
  if root != ROOT:
    stood = {path: f"{mode} {number}" for mode, _, number, path in re.findall(r"(\d+) (\w+) (\w+)\t(.+)", checks.git("ls-tree", "-r", root.name))}
    stood = {path: digest for path, digest in stood.items() if not checks.within(path, "xtask/check")} | {path: digest for path, digest in files.items() if checks.within(path, "xtask/check")}
  return lambda run: f"{at.split()[0]} {checks.number(stood, known[name]['places'])}" if (name := bare(run).partition(":")[0]) in known else at  # a criterion judges the whole furb, so each landing makes its play older

def criteria(): return {row[0]: row for row in accept.table((ROOT / "AGENTS.md").read_text())}
def bare(run): return run.removeprefix("paid: ")
def parts(line):
  """The runs that show a line: `a:one,two + b` is two of them, and the line holds when both do."""
  return [one.strip() for one in line["run"].split(" + ") if one.strip()]

def state(line, seen, at, rows, tree):
  """The state of a line and why: that of its worst run."""
  return min((stands(one, seen, at, rows, tree) for one in parts(line)), key=lambda got: ("fails", "none", "older", "holds").index(got[0]), default=("none", "no run shows it"))

def stands(one_run, seen, at, rows, tree):
  run = bare(one_run)
  if run in rows:
    why = accept.lacks(tree, run, rows[run][3])
    if not why or why.startswith("FAULT") or one_run not in seen: return ("fails" if why.startswith("FAULT") else "none" if why else "holds"), why or "proved on this tree"
  if not (one := seen.get(one_run)): return "none", "its run was never played"
  if not one["good"]: return "fails", one["said"]
  return ("holds", f"played {one['when']}" + f". {one['said']}" * one["said"].startswith("NOT STEADY")) if same(one["at"], at(one_run)) else ("older", f"held on {one['at'].split()[0]}, {one['when']}, and furb changed since")

def states(stories):
  seen, at, rows, tree = kept(), ground(), criteria(), accept.tree()
  return {(story["name"], n): state(line, seen, at, rows, tree) for story in stories for n, line in enumerate(story["lines"])}

def short(stories, got):
  for when in WHEN:
    if those := [story for story in stories if story["when"] == when]: print(f"\n{when.upper()}")
    for story in those:
      count = collections.Counter(got[story["name"], n][0] for n in range(len(story["lines"])))
      more = ", ".join(f"{count[mark]} {word}" for mark, word in (("fails", "fail"), ("older", "of them on an older build")) if count[mark])
      print(f"  {story['name']:<20}{count['holds'] + count['older']:>2} of {len(story['lines']):<4}{more:<38}{story['wants']}")

def work(paths, experts):
  """What each expert has open in the tree: the parts that he owns, each with its files. The nearest owner of a file has it."""
  has = collections.defaultdict(lambda: collections.defaultdict(list))
  for path in paths:
    own, who = max(((part, one["name"]) for one in experts for part in one["owns"] if checks.within(path, part)), key=lambda got: len(got[0]), default=(path, "nobody"))
    has[who][own].append(path)
  return has

def open_now():
  """What stands in the tree and in no commit yet, by its expert, and since when."""
  if not (table := ROOT / ".furb/furb.toml").exists(): return
  experts = tomllib.loads(table.read_text()).get("kits", {}).get("team", {}).get("experts", [])
  has = work([row[3:].split(" -> ")[-1].strip('"') for row in checks.git("status", "--porcelain").splitlines()], experts)
  if has: print("\nIN WORK")
  for who, parts in sorted(has.items()):
    times = [(ROOT / path).stat().st_mtime for paths in parts.values() for path in paths if (ROOT / path).exists()]
    since = f", since {time.strftime('%H:%M', time.localtime(min(times)))}" if times else ""
    print(f"  {who:<20}{', '.join(f'{part} ({len(paths)})' if part != paths[0] else part for part, paths in parts.items())}{since}")

def whole(story, got):
  print(f"{story['name']}, {story['when']}, as it stands since {story['ruled']}\n{story['wants']}\n")
  print(*[f"  {n}. {step}" for n, step in enumerate(story["way"], 1)], "", sep="\n")
  for n, line in enumerate(story["lines"]):
    mark, why = got[story["name"], n]
    print(f"  {SIGNS[mark]} {line['says']}\n      {line['at']}  {line['run'] or 'no run'}  {why[:300]}" + (f"  said again {line['again']} times" if line.get("again") else ""))

def once(file, args, env):
  """One play of a run: does it end well, and the line that says why not."""
  try: ran = subprocess.run(["nice", "-n", "10", "uv", "run", "-q", "--no-project", file, *args], cwd=ROOT, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=MOST)
  except subprocess.TimeoutExpired: return False, f"no end after {MOST} s"
  lines = (ran.stdout + ran.stderr).strip().splitlines() or ["it said nothing"]
  return not ran.returncode, (next((line for line in lines if checks.NAMED.search(line)), lines[-1]) if ran.returncode else lines[-1]).strip()

def own_copy(place):
  """The program and the texts that landed, as a copy. Landings go on while it plays, and each takes older builds away."""
  furb, root = (one.resolve() for one in landed())
  if root == ROOT: return str(furb), str(root)
  shutil.copytree(root, copy := pathlib.Path(place, root.name), symlinks=True)
  return str(copy / furb.relative_to(root)), str(copy)

def beside(one, root):
  """The try.py that landed beside its kit, so what its expert has half written counts for nothing. One that reads what does not land with the texts plays from the tree."""
  file = pathlib.Path(root, one["file"])
  whole = file.exists() and '"xtask/check' not in file.read_text() and all(pathlib.Path(root, place).exists() for place in one["places"])
  return str(file) if whole else one["file"]

def play(stories, paid=False, again=False, only=None):
  """Play each run of these stories once, but those that hold on these very files, and keep what came of it. False when there was nothing to play."""
  files = checks.tree("stories")
  known, rows = checks.found(files), criteria()
  runs = [*dict.fromkeys(one for story in stories for line in story["lines"] for one in parts(line) if only is None or one in only)]
  at, seen = ground(), kept()
  whole = [run for run in runs if bare(run) in rows]  # a criterion can take hours, so it is played by its own name alone, after all else and with nothing beside it
  runs = [run for run in runs if run not in whole]
  held, played = [], []
  runs.sort(key=lambda run: -seen.get(run, {}).get("took", 999))  # the longest first, so that none of minutes begins when all others are done
  if whole and only is None: print(f"left out, since each plays by its own name alone: {', '.join(whole)}")
  if not runs and (only is None or not whole): return False
  own = tempfile.TemporaryDirectory(prefix="play-", dir=ROOT / "target")
  furb, root = own_copy(own.name)
  if not again and (held := [run for run in runs if (one := seen.get(run)) and one["good"] and not one["said"].startswith("NOT STEADY") and same(one["at"], at(run))]):
    print(f"{len(held)} hold on these files already, and --again plays them too")
    runs = [run for run in runs if run not in held]
  env = {**os.environ, "FURB": furb, "FURB_BIN": furb, "FURB_ROOT": root, "PYTHONDONTWRITEBYTECODE": "1"}
  lock = threading.Lock()
  def keep(run, good, said, began):
    with lock:
      played.append(run)
      seen = kept()  # another player can have written since
      seen[run] = {"good": good, "at": at(run), "when": time.strftime("%d %b %H:%M"), "took": round(time.monotonic() - began), "said": said[:400]}
      (new := folder() / f"furb-stories.{os.getpid()}").write_text(json.dumps(seen, indent=1))
      new.replace(folder() / "furb-stories.json")
    print(f"{'holds' if good else 'FAILS'} {run} ({time.monotonic() - began:.0f} s)" + (f": {said[:300]}" if not good or said.startswith("NOT STEADY") else ""), flush=True)
  def each(run):
    if run.startswith("paid: ") and not paid: return print(f"left out, since it asks a real model: {run}")
    name, _, cases = bare(run).partition(":")
    began, one = time.monotonic(), known[name]
    file = beside(one, root)
    args = cases.split(",") if cases else one["args"]
    good, said = once(file, args, env)
    if not good and once(file, args, env)[0]: good, said = True, f"NOT STEADY, it held at the second try: {said}"
    keep(run, good, said, began)
  with concurrent.futures.ThreadPoolExecutor(3) as pool: [*pool.map(each, runs)]
  for run in whole if only is not None else ():
    began, (good, said) = time.monotonic(), accept.judged(rows[bare(run)][3], ("asked", *["paid"] * paid), env=env)
    if good == "open": print(f"left out: {run}: {said}")
    else: keep(run, good == "holds", said, began)
  return bool(played or held)

def watch(every):
  was = {key: mark for key, (mark, _) in states(read(LIST.read_text())).items()}
  last = now()
  while True:
    time.sleep(every)
    if same(now(), last): continue
    last, stories = now(), read(LIST.read_text())
    play([story for story in stories if story["when"] == "now"])
    got = states(stories)
    new = [(name, n) for (name, n), (mark, _) in got.items() if {mark, was.get((name, n), "none")} in ({"holds", "fails"}, {"older", "fails"}, {"none", "fails"}, {"none", "holds"})]
    if new: return [print(f"{name}: {SIGNS[got[name, n][0]]} {next(s for s in stories if s['name'] == name)['lines'][n]['says']}\n    {got[name, n][1]}") for name, n in new]

def faults(text, known, rows, there):
  """What is wrong in the list itself."""
  bad, names = [], set()
  try: stories = read(text)
  except (tomllib.TOMLDecodeError, KeyError) as why: return [f"docs/stories.toml cannot be read: {why!r}"]
  for story in stories:
    who = story.get("name", "a story with no name")
    if lacks := {"name", "when", "ruled", "wants", "way", "lines"} - story.keys(): bad.append(f"{who} lacks {', '.join(sorted(lacks))}"); continue
    if who in names: bad.append(f"two stories have the name {who}")
    names.add(who)
    if story["when"] not in WHEN: bad.append(f"{who}: when is now, next or later")
    if odd := [step for step in story["way"] if not isinstance(step, str)]: bad.append(f"{who}: {len(odd)} lines stand in its way and not in its lines, so --open shows them to nobody")
    if not 2 <= len(story["lines"]) <= 12: bad.append(f"{who} has {len(story['lines'])} lines. One with more than 12 is two stories")
    for line in story["lines"]:
      for name in (bare(one).partition(":")[0] for one in parts(line)):
        if name not in known and name not in rows: bad.append(f"{who}: no check and no criterion has the name {name}")
      if not there(line.get("at", "")): bad.append(f"{who}: `at` names the folder where the work is, and {line.get('at')!r} is not there")
      if line["says"] != line["says"].strip() or not line["says"].endswith("."): bad.append(f"{who}: a line is one sentence: {line['says'][:60]}")
  order = [WHEN.index(story["when"]) for story in stories if story.get("when") in WHEN]
  if order != sorted(order): bad.append("the stories stand in their order: what is now, then what is next, then what is later")
  return bad

def judge():
  known, rows, there = checks.found(checks.tree("stories")), criteria(), lambda at: bool(at) and (ROOT / at).exists()
  text = LIST.read_text()
  bad = faults(text, known, rows, there)
  plants = {"a run that nothing has": ('run = "', 'run = "gone-'), "a folder that is gone": ('at = "', 'at = "gone/'), "an order that is none": ('when = "now"', 'when = "soon"'), "a story with no way": ("way = [", "path = ["), "a line in a way": ("way = [\n", 'way = [\n  { says = "He sees it." },\n')}
  unseen = [what for what, (old, new) in plants.items() if old not in text or not faults(text.replace(old, new, 1), known, rows, there)]
  owners = [{"name": "one", "owns": ["a", "b/c.py"]}, {"name": "two", "owns": ["a/deep", "b"]}]
  if (got := {who: dict(parts) for who, parts in work(["a/x", "a/deep/y", "b/c.py", "b/d.py", "z"], owners).items()}) != {"one": {"a": ["a/x"], "b/c.py": ["b/c.py"]}, "two": {"a/deep": ["a/deep/y"], "b": ["b/d.py"]}, "nobody": {"z": ["z"]}}:
    bad.append(f"what is in work goes to the wrong expert: {got}")
  with tempfile.TemporaryDirectory() as at:
    (one := pathlib.Path(at, "builds/one")).joinpath("crates/furb-agent/text").mkdir(parents=True)
    for path in "furb", "crates/furb-agent/text/engine.py": (one / path).write_text("x")
    was, os.environ["FURB"] = os.environ.get("FURB"), str(one / "furb")
    furb, root = own_copy(at); shutil.rmtree(one)
    if not pathlib.Path(furb).exists() or not pathlib.Path(root, path).exists(): bad.append("a landing that takes a build away ends the plays on it")
    (kit := pathlib.Path(root, "kits/x")).mkdir(parents=True); (kit / "try.py").write_text("x")
    if [beside({"file": "kits/x/try.py", "places": ["kits/x", *more]}, root) == "kits/x/try.py" for more in ([], ["crates/furb-log"])] != [False, True]: bad.append("a try.py plays beside texts that lack what it reads")
    if was is None: del os.environ["FURB"]
    else: os.environ["FURB"] = was
  if play([]): bad.append("a play of nothing counts as one that held")
  print(*[f"FAULT {one}" for one in bad + [f"the judge does not see {what}" for what in unseen]] or [f"{len(read(text))} stories stand right, and each control is seen"], sep="\n")
  return bool(bad or unseen)

def main(words):
  if words == ["--judge"]: return judge()
  if words[:1] == ["--watch"]: faulthandler.cancel_dump_traceback_later(); return watch(int(words[1]) if words[1:] else 300) and 0
  stories = read(LIST.read_text())
  paid, names = "--paid" in words, [word for word in words if word[:2] != "--"]
  if "--open" in words:
    got = states(stories)
    for story in stories:
      for n, line in enumerate(story["lines"]):
        if got[story["name"], n][0] in ("none", "fails") and (not names or any(checks.within(line["at"], name) or checks.within(name, line["at"]) for name in names)):
          print(f"{story['when']:<6}{story['name']:<14}{line['at']:<20}{SIGNS[got[story['name'], n][0]]} {line['says']}" + (f"\n{'':<42}{got[story['name'], n][1][:200]}" if got[story["name"], n][0] == "fails" else ""))
    for kind, those in tomllib.loads((LIST.parent.parent / "xtask/check/lessons.toml").read_text()).items():  # what the first furb did wrong or well and nothing holds yet
      for one in those:
        for gap in one.get("gap", []):
          if not names or any(checks.within(gap["where"], name) or checks.within(name, gap["where"]) for name in names): print(f"{'old':<6}{one['name']:<14}{gap['where']:<20}{SIGNS['none']} {gap['law']}")
    return
  every, seen = {one for story in stories for line in story["lines"] for one in parts(line)}, kept()
  only = {one for one in every if one in names or "fails" in names and not seen.get(one, {}).get("good")} if every & {*names} or "fails" in names else None
  names = [story["name"] for story in stories if any(only & {*parts(line)} for line in story["lines"])] if only is not None else names
  if only is not None and not names: return print("no run fails, and each was played")
  if unknown := set(names) - {story["name"] for story in stories} - {*WHEN}: sys.exit(f"no story is named {', '.join(sorted(unknown))}. They are: {', '.join(story['name'] for story in stories)}")
  those = [story for story in stories if not names or {story["name"], story["when"]} & {*names}]
  if "--play" in words and not play(those, paid, "--again" in words, only) and names:
    sys.exit(f"NOTHING WAS PLAYED for {', '.join(names)}. A line can have no run. A run that is a criterion plays by its own name alone, and one that asks a real model needs --paid")
  got = states(stories)
  if names and "--play" not in words: return [whole(story, got) for story in those] and 0
  short(those, got)
  if not names: open_now()

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
