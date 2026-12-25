"""lessons: what furb-land did wrong, sorted by cause, and what it did well, each with what holds it here. xtask/check/lessons.toml is the list.

  python3 xtask/check/lessons.py                     does each law still stand on what the list names? The gaps are told, the heaviest first
  python3 xtask/check/lessons.py <path or word>...   the causes and the laws of a file, a case or a subject: read them before you change it
  python3 xtask/check/lessons.py --whole mistake|good  the same for one of the two lists, and a gap is a fault too: the criteria no-old-fault and good-parts
  python3 xtask/check/lessons.py --plant [word]...   break each line that a law rests on, in a copy of this tree, and see that its case falls

A law stands on one of three things:
  case = "xtask/check/breaks.py stop"                a scenario or a planted fault of a check that runs before or after a landing, or the whole check when it names none
  at = "<path>", line = "<exact text>"         a line, wherever it stands in that file or folder, that makes the fault impossible. Name a crate and not its file, so a move
                                               inside it breaks nothing. With `instead` and `case`, --plant proves that the case sees its loss
  never = "<regex>", in = ["<path>"...]        code that must not exist. `sample` is a line that the regex must find, so a dead one is seen
A law with none of them is refused, and so is a gap that names no place, `where`, whose owner repairs it."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.lessons]
# when = "commit"
# lands = ["xtask/check/lessons.toml"]
# ///
import os, sys
if sys.version_info < (3, 14): os.execvp("uv", ["uv", "run", "-q", "--no-project", "-p", "3.14", "python", "-B", __file__, *sys.argv[1:]])
import functools, re, shutil, subprocess, sys, tomllib
from pathlib import Path
from kills import ROOT, TMP, goes, sweep
from parts import cloned

LIST = ROOT / "xtask/check/lessons.toml"

# Hundreds of laws look at the same few folders, so each is walked and read once.
read = functools.cache(Path.read_text)

@functools.cache
def under(place):
  return [p for p in ([place] if place.is_file() else sorted(place.rglob("*"))) if p.suffix in (".rs", ".py", ".c", ".toml", ".sh", ".md", ".yml") and not p.name.endswith(".local.md") and p.is_file()]

def files(where): return [p for one in where for p in under(ROOT / one)]

def runs(path):
  """Whether the head of a check says that it runs before or after a landing. One that runs only when it is asked holds nothing."""
  head = re.search(r"(?ms)^# /// script\n(.*?)^# ///$", read(path))
  return bool(head) and any(isinstance(one, dict) and one["when"] in ("commit", "change", "after", "rare") for one in tomllib.loads(re.sub(r"(?m)^# ?", "", head[1])).get("tool", {}).get("furb", {}).values())

def holds(law, root=ROOT):
  """The files at the place of a law that hold its line."""
  return [p for p in files([root / law["at"]]) if law["line"] in read(p)]

def strays(names):
  """The Markdown that is no memory file, no skill, no text for models and no page for people, whose links pages.py proves."""
  return [name for name in names if name.endswith(".md") and not re.search(r"(^|/)(AGENTS|SKILL)\.md$|^crates/furb-agent/text/|^(README|CONTRIBUTING)\.md$|^docs/[^/]+\.md$|^kits/README\.md$", name)]

def missing(law):
  """Why a law stands on nothing, or nothing when it stands."""
  told = []
  if case := law.get("case"):
    check, _, name = case.partition(" ")
    text = read(ROOT / check) if (ROOT / check).is_file() else ""
    own = ROOT / "xtask/check" / {"xtask/check/breaks.py": "cases", "xtask/check/window.py": "scenes"}.get(check, "") / f"{name}.py"
    if own.parent.name in ("cases", "scenes") and own.is_file(): text += "\n" + read(own)
    if not text: told.append(f"no check stands at {check}")
    elif name and not re.search(rf"[\"']{re.escape(name)}[\"']", text) and not re.search(rf"(?m)^(async )?def {re.escape(name)}\(", text): told.append(f"{check} has no case {name!r}")
    elif not check.startswith("kits/") and not runs(ROOT / check): told.append(f"no landing runs {check}")
  if at := law.get("at"):
    if not (found := holds(law)): told.append(f"{at} holds no {law['line']!r}")
    if "instead" in law and len(found) > 1: told.append(f"{law['line']!r} stands in {len(found)} files of {at}, so --plant cannot tell which to break")
    if ("instead" in law) != ("case" in law): told.append("a line with `instead` needs the case that falls, and a case beside a line needs `instead`")
  if never := law.get("never"):
    if not re.search(never, law.get("sample", "")): told.append(f"{never!r} does not find its sample")
    where = files(law["in"])
    if not where: told.append(f"no file stands in {law['in']}")
    told += [f"{p.relative_to(ROOT)}:{n}: {row.strip()[:120]}" for p in where for n, row in enumerate(read(p).splitlines(), 1) if re.search(never, row)][:3]
  return told if case or at or never else ["it names no case, no line and nothing that must not exist"]

# The build of the caller, as in a trial, would be played in place of the one with the fault.
OWN = {name: value for name, value in os.environ.items() if name not in ("FURB", "FURB_ROOT", "FURB_BIN", "CARGO_TARGET_DIR")}

def built(copy): return subprocess.run(["nice", "-n", "10", "cargo", "+1.100.1", "build", "-q", "-j", "6", "-p", "furb", "--config", "build.warnings='allow'"], cwd=copy, env=OWN, capture_output=True, text=True)

def played(case, copy):
  check, _, words = case.partition(" ")
  return subprocess.run(["uv", "run", "-q", "--no-project", check, *words.split()], cwd=copy, env=OWN, capture_output=True, text=True)

def planted(name, law, copy):
  """Whether the case of a law falls once its line is broken, in a copy of this tree that keeps its build."""
  [path] = holds(law, copy)
  whole, case = path.read_text(), law["case"].partition(" ")[2]
  try:
    path.write_text(whole.replace(law["line"], law["instead"]))
    if path.suffix == ".rs" and (got := built(copy)).returncode: return f"{name}: the planted fault does not build: {got.stderr[-400:]}"
    got = played(law["case"], copy)
    return "" if got.returncode and (case in got.stdout) else f"{name}: NOT SEEN by {law['case']}: {law['line']!r} became {law['instead']!r}. {(got.stdout + got.stderr)[-200:]}"
  finally:
    path.write_text(whole)
    if path.suffix == ".rs": built(copy)

def main():
  whole, words = tomllib.loads(LIST.read_text()), [w for w in sys.argv[1:] if w not in ("--plant", "--whole")]
  every = [(kind, one) for kind in ("mistake", "good") for one in whole[kind]]
  only = words.pop() if "--whole" in sys.argv else ""
  if only: every = [(kind, one) for kind, one in every if kind == only]
  hit = lambda one, law: any(w in f"{one['name']} {one.get('cause', '')} {law}" for w in words)
  if "--plant" in sys.argv:
    laws = [(f"{one['name']}: {law['law']}", law) for _, one in every for law in one.get("held", []) if "instead" in law and (not words or hit(one, law))]
    TMP.mkdir(exist_ok=True)  # a machine at GitHub has none yet, and a copy that fails says nothing
    copy = goes(TMP / f"{os.getpid()}-plant"); sweep(TMP)  # of its own: two of them on one machine took away the copy of each other
    cloned(ROOT, copy)
    try:
      if (got := built(copy)).returncode: sys.exit(f"this tree does not build: {got.stderr[-400:]}")
      broken = {case: (got.stdout + got.stderr)[-400:] for case in {law["case"] for _, law in laws} if (got := played(case, copy)).returncode}  # one that fails on the right text sees no fault
      wrong = [f"{name}: {law['case']} fails with nothing planted, so it proves nothing: {broken[law['case']]}" if law["case"] in broken else why for name, law in laws if law["case"] in broken or (why := planted(name, law, copy))]
    finally: shutil.rmtree(copy, ignore_errors=True)
    print("\n".join([*wrong, f"{len(laws)} lines were broken, {len(wrong)} of them unseen"]))
    return bool(wrong or not laws)
  if words:
    for _, one in every:
      if laws := [law for law in one.get("held", []) + one.get("gap", []) if hit(one, law)]:
        print(f"{one['name']}: {one.get('cause') or one['what']}")
        for law in laws: print(f"  {law['law']}  [{law.get('case') or law.get('at') or law.get('where') or 'no ' + law['never']}]")
    return False
  wrong = [f"{one['name']}: {law.get('law')}: {why}" for _, one in every for law in one.get("held", []) for why in missing(law)]
  gaps = [(one["name"], gap) for _, one in every for gap in one.get("gap", [])]
  wrong += [f"{name}: a gap needs its law, how to see it and a place that stands: {gap}" for name, gap in gaps if not {"law", "see", "where"} <= gap.keys() or not (ROOT / gap["where"]).exists()]
  tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
  wrong += [f"{name} is a loose Markdown file" for name in strays(tracked)]
  if strays(["a/SKILL.md", "notes.md", "README.md", "docs/start.md", "kits/README.md", "docs/plans/later.md", "kits/web/README.md"]) != ["notes.md", "docs/plans/later.md", "kits/web/README.md"] or not missing({"case": "xtask/check/breaks.py no_such_case"}): wrong.append("the control is missed: a loose file or a case that does not exist")
  wrong += [f"{one['name']}: nothing holds it and no gap says so" for _, one in every if not one.get("held") and not one.get("gap")]
  names = [one["name"] for _, one in every]
  wrong += [f"{name} stands twice" for name in {n for n in names if names.count(n) > 1}]
  if only: wrong += [f"a gap that is still open, {name}, at {gap['where']}: {gap['law']} Seen by: {gap['see']}" for name, gap in gaps]; gaps = []
  if only and not every: wrong.append(f"no list is named {only}")
  held = [law for _, one in every for law in one.get("held", [])]
  for name, gap in gaps: print(f"gap of {name}, at {gap['where']}: {gap['law']}")
  print(*(f"FAULT {one}" for one in wrong), f"{len(every)} entries: {len(held)} laws stand, {len(gaps)} gaps, {len(wrong)} faults. The control is seen: a loose file, and a case that does not exist", sep="\n")
  return bool(wrong)

if __name__ == "__main__": sys.exit(main())
