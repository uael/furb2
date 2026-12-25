#!/usr/bin/env python3
"""try.py: does offers.py offer what stands open in a folder? Real folders with the real git. Each case has planted faults."""
# /// script
# [tool.furb.starters]
# when = "after"
# reads = ["kits/starters"]
# ///
import concurrent.futures, json, os, pathlib, subprocess, sys, tempfile

CODE = (pathlib.Path(__file__).resolve().parent / "offers.py").read_text() + "\nimport json\nprint(json.dumps(main(json.load(sys.stdin))))"
SLOW = ("signal.alarm(9)", "signal.alarm(60)")  # a machine full of work is no fault of a case
BEGIN = "git init -q -b main . && git config user.email ada@example.com && git config user.name ada && echo x > AGENTS.md && "
PAINT = BEGIN + "echo 1 > door.py && git add . && git commit -qm 'Paint the door'"
OTHER = " && git -c user.email=bo@example.com -c user.name=bo commit -q --allow-empty -m Other"
COMMIT = "Commit my changes in steps that each stand alone"
CASES = {
  "an empty folder": ("true", ["Make something new here: "], [("not names and not past", "not names and past")]),
  "no repository and no instructions": ("echo 1 > a.py", ["Show me what is in this folder and where to begin", "Write an AGENTS.md that says how this project is built and tested"], [("names and rows and not any", "names and rows and any")]),
  "the home folder": ("echo 1 > a.py", [], [('os.path.expanduser("~")', '"/"')]),
  "nothing open": (PAINT, ["Go on from my last commit, \u201cPaint the door\u201d"], [("elif not own and not rows", "elif own and not rows")]),
  "files with no commit": (PAINT + " && echo 2 > b.py && echo 2 > c.py && touch -t 203001010000 c.py && mkdir .furb && echo 1 > .furb/x", ["Review my changes in c.py and 1 more file", COMMIT], [("max(paths, key=when)", "min(paths, key=when)"), ("len(paths) > 2", "len(paths) > 1"), ('if not path.startswith(".furb/"): ', "if path: ")]),
  "a file with a new name": (BEGIN + "echo 1 > 1.py && git add . && git commit -qm One && git mv 1.py gate.py", ["Review my changes in gate.py", COMMIT], [('if kind == "2": next', 'if kind == "9": next')]),
  "a branch": (PAINT + " && git checkout -qb paint && echo 2 > door.py && git commit -qam Red", ["Say what is left to do on the branch paint"], [('not in ("", "0")', 'in ("", "0")')]),
  "both sides changed a file": (PAINT + " && git checkout -qb red && echo 2 > door.py && git commit -qam Red && git checkout -q main && echo 3 > door.py && git commit -qam Blue && ! git merge -q red", ["Finish the merge: both sides changed door.py"], [('(both if kind == "u" else paths)', "paths")]),
  "commits of others": (PAINT + OTHER + OTHER, ["Tell me what changed in the 2 commits since my last one"], [("if me and one[0] == me", "if one")]),
  "never a commit of his": (PAINT + " && git config user.email eve@example.com", ["Show me how this project is built and where to begin"], [("if mine is None: rows.append", "if mine is None: rows.count")]),
}

def played(case):
  """What is wrong with one case, and with its planted faults."""
  makes, want, faults = CASES[case]
  failed = []
  with tempfile.TemporaryDirectory() as base:
    base = pathlib.Path(base); folder = base / "room"; folder.mkdir()
    env = dict({key: value for key, value in os.environ.items() if key[:4] != "GIT_"}, HOME=str(folder if case == "the home folder" else base), GIT_CONFIG_NOSYSTEM="1", XDG_CONFIG_HOME=str(base))
    subprocess.run(makes, shell=True, cwd=str(folder), env=env, check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    for old, new in [("", ""), *faults]:
      code = CODE.replace(*SLOW)
      if old and code.count(old) != 1: failed.append(f"{case}: {old!r} stands {code.count(old)} times in offers.py"); continue
      got = subprocess.run([sys.executable, "-B", "-c", code.replace(old, new) if old else code], input=json.dumps({"cwd": str(folder)}), cwd=str(base), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
      right = not got.returncode and json.loads(got.stdout) == want
      if not old and not right: return [f"{case}: {got.stdout.strip()} {got.stderr[-400:]} and not {want}"]
      if old and right: failed.append(f"{case}: nobody saw {new!r} in place of {old!r}")
  return failed

def main():
  with concurrent.futures.ThreadPoolExecutor(len(CASES)) as pool: failed = [one for those in pool.map(played, CASES) for one in those]
  print("\n".join(failed) or f"{len(CASES)} cases hold, and {sum(len(one[2]) for one in CASES.values())} planted faults are seen")
  return bool(failed)

if __name__ == "__main__": sys.exit(main())
