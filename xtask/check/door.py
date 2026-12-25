"""door: `cargo xtask check` plays what a change calls for and nothing else, and tells a fault each time it is asked.

It plays xtask/check/all.py in a repository of its own, with checks of one line that write down that they ran, and one that waits for ever: that is stopped with all that it started, and says where it stood and whose it is. Each planted fault is one edit of all.py, and the law that it names must see it."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.door]
# when = "change"
# reads = ["xtask/check/all.py", "xtask/check/parts.py", "xtask/check/stacks"]
# ///
import os, pathlib, shutil, signal, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from kills import ROOT, TMP

HEAD = '# /// script\n# requires-python = "==3.14.*"\n# [tool.furb.{name}]\n# when = "commit"\n# reads = ["{reads}"]\n# ///\nimport os, pathlib, signal, sys\nopen("{out}/ran", "a").write(":".join(["{name}", *sys.argv[1:]]) + " ")\n'
CHECKS = {"holds": ("a.txt", ""), "falls": ("b.txt", 'raise SystemExit("the bridge is out")'), "killed": ("c.txt", 'if not pathlib.Path("{out}/calm").exists(): os.kill(os.getpid(), signal.SIGKILL)')}
STANDS = """
import subprocess, threading
child = subprocess.Popen(["sleep", "600"], start_new_session=True)
open("{out}/child", "w").write(str(child.pid)); open("{out}/self", "w").write(str(os.getpid()))
def bridge(): threading.Event().wait()
threading.Thread(target=bridge).start()
"""
EATS = """
import time
def eaten(): return bytearray(b"x") * 200_000_000
kept = eaten()
time.sleep(20)
"""
SHARE = """
open("{out}/ran", "a").write(os.environ.get("FURB_SHARE", "whole") + " ")
"""
CROWD = """
import time
ran, until = pathlib.Path("{out}/ran"), time.time() + 12  # the four begin seconds apart on a machine that plays twenty such at once
open(ran, "a").write("in ")
while ran.read_text().split().count("in") - ran.read_text().split().count("out") < 4 and time.time() < until: time.sleep(.05)
open(ran, "a").write("out ")
"""
EXPERTS = '[[kits.team.experts]]\nname = "ada"\nowns = ["xtask/check"]\n[[kits.team.experts]]\nname = "bob"\nowns = ["xtask/check/stands.py"]\n'
PLANTS = [  # the law that sees it, and the edit
  ("his hook", "        hook.rename(own); print(", "        print("), ("his hook", '|| "$0.own" "$@" || exit 1', '|| "$0.own" "$@"'),
  ("what held", 'if known(name, digest)]', "if False]"), ("what broke", 'due if row[0] not in held and row[0] not in broke', "due if row[0] not in held"),
  ("what broke", "  good = not broke and", "  good = True or"), ("an edit", 'hashlib.sha256(repr([row', 'hashlib.sha256(repr([row[0]'),
  ("a name", "name not in asked and not bench and pathlib", "not bench and pathlib"), ("a kill", "elif wrong and not 0 <= CODES.get(name, 1) <= 128:", "elif False:"),
  ("two cases", "[*asked.get(name, []), *cases.split(\",\")]", "cases.split(\",\")"), ("two at once", '{who}.{os.getpid()}.index', '{who}.index'),
  ("an open file", "[^/.][^/]*", "[^/]+"), ("an open file", 'wrong[path] = f"{why}"; continue', 'sys.exit(f"{why}")'), ("an open file", "(path not in known, path)", "path"), ("an open file", "or not wrong)", "or True)"),
  ("a slow one", "if (time.monotonic() - run.began > run.most or", "if (False or"), ("a large one", "or held > BIG)", "or False)"), ("a slow one", "self.signal(lives, signal.SIGKILL)", "self.signal([self.pid], signal.SIGKILL)"),
  ("a slow one", "self.signal(asked, signal.SIGUSR1)", "asked = []"), ("a slow one", "max(((len(place)", "min(((len(place)"),
  ("a slow one", '  if wrong and name in STOPPED: verdict += ", stopped"', '  if False: verdict += ", stopped"'),
  ("a split", 'checks[name].get("shares", [name])', "[name]"), ("a split", '"env": {"FURB_SHARE"', '"envs": {"FURB_SHARE"'),
  ("a full machine", 'FREE if bench or "CI" in os.environ else None', "FREE if bench else None"), ("a full machine", 'cores / (3.1 if cores > 3 else 2) if "FURB_SHARE"', '1 if "FURB_SHARE"'),
]

APART = "his hook", "a slow one", "a large one", "a split", "a full machine"  # they wait, and need no run before them, so each plays beside the others

def played(source, only=""):
  """The law that this all.py breaks first, with what was seen, or nothing. The one that stands still needs no run before it, so its planted faults play that law alone. A check has twelve seconds in place of 60 where one stands still, since a machine that begins forty of them at once needs three for a first line."""
  with tempfile.TemporaryDirectory(dir=TMP, prefix="furb-door-") as at:
    root = pathlib.Path(at) / "r"
    (root / "xtask/check").mkdir(parents=True)
    git = lambda *words: subprocess.run(["git", "-C", root, "-c", "user.name=a", "-c", "user.email=a@b", *words], check=True, capture_output=True)
    (root / "xtask/check/all.py").write_text(source); shutil.copy(ROOT / "xtask/check/parts.py", root / "xtask/check")
    (root / ".gitignore").write_text("target\n")
    for name, (reads, body) in CHECKS.items():
      (root / f"xtask/check/{name}.py").write_text((HEAD + body).format(name=name, reads=reads, out=root.parent))
      (root / reads).write_text("one\n")
    git("init", "-q"); git("add", "-A"); git("commit", "-q", "-m", "one")
    def check(*words, **more):
      """What ran, the exit code and what was told."""
      (root.parent / "ran").write_text("")
      run = subprocess.Popen([sys.executable, "-B", "xtask/check/all.py", *(words or ["--quick"])], cwd=root, env={name: value for name, value in os.environ.items() if name != "CI"} | more, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)  # with CI a check has four times as long
      try: told = run.communicate(timeout=40 if words == ("stands",) else 60)[0]
      except subprocess.TimeoutExpired: os.killpg(run.pid, signal.SIGKILL); told = run.communicate()[0]
      return sorted((root.parent / "ran").read_text().split()), run.returncode, told
    def stands():
      """One that waits for ever, with a command that left its group, in a repository where each part has an owner."""
      (root / ".furb").mkdir(); (root / ".furb/furb.toml").write_text(EXPERTS)
      (root / "xtask/check/stands.py").write_text((HEAD + STANDS).format(name="stands", reads="a.txt", out=root.parent))
      shutil.copytree(ROOT / "xtask/check/stacks", root / "xtask/check/stacks")
      (root / "xtask/check/all.py").write_text(source.replace("MOST = 60 ", "MOST = 12 "))
      return check("stands")
    def eats():
      """One that holds more than it may, long before its time is over."""
      (root / "xtask/check/eats.py").write_text((HEAD + EATS).format(name="eats", reads="a.txt", out=root.parent))
      (root / "xtask/check/all.py").write_text(source.replace("BIG = 6 ", "BIG = .1 "))
      return check("eats")
    def shares():
      """A check that its head splits: by its own name in all its shares, and one case of it once."""
      (root / "xtask/check/cut.py").write_text((HEAD.replace('"commit"\n', '"after"\n# split = 2\n') + SHARE).format(name="cut", reads="a.txt", out=root.parent))
      return [check("cut")[0], check("cut:a")[0]], *check("cut-2")[1:]
    def crowds():
      """Four shares of one check on a machine of GitHub: how many of them stood there at once."""
      (root / "xtask/check/cut.py").write_text((HEAD.replace('"commit"\n', '"after"\n# split = 4\n') + CROWD).format(name="cut", reads="a.txt", out=root.parent))
      _, code, told = check("cut", CI="true"); deep, most = 0, 0
      for word in (root.parent / "ran").read_text().split(): deep += (word == "in") - (word == "out"); most = max(most, deep)
      return most, code, told
    def opened():
      """Others have files open here: a try beside a check, a copy under the name of another one, and a head that is half written."""
      (root / "a.txt").write_text("four\n"); (root / "xtask/check/falls.py").unlink()  # so nothing else is red
      for name, text in {".holds_try": HEAD, "a_copy": HEAD, "half": "# /// script\n# [tool.furb.half\n# ///\n"}.items(): (root / f"xtask/check/{name}.py").write_text(text.format(name="holds", reads="a.txt", out=root.parent) if text == HEAD else text)
      return check()
    def hooks():
      """A person has a hook of his own there, which refuses one commit."""
      own = root / ".git/hooks/pre-commit"; own.parent.mkdir(exist_ok=True); own.write_text(f"#!/bin/sh\necho mine >> {root.parent}/hooked\n[ ! -e {root.parent}/refuse ]\n"); own.chmod(0o755)
      ran, code, told = check(); again = check()[2]
      if subprocess.run(["git", "-C", root, "config", "maintenance.auto"], capture_output=True, text=True).stdout.strip() != "false": told += "git packs by itself"
      git("commit", "-q", "--allow-empty", "-m", "two"); (root.parent / "refuse").write_text("")
      try: git("commit", "-q", "--allow-empty", "-m", "three"); told += "it took a commit that his hook refuses"
      except subprocess.CalledProcessError: pass
      return (root.parent / "hooked").read_text().split() if (root.parent / "hooked").exists() else [], told.count("your hook "), again.count("your hook ") * "told twice" + told
    def lives():
      try: os.kill(int((root.parent / "child").read_text()), 0)
      except ProcessLookupError: return False
      return True
    laws = [
      ("his hook", hooks, lambda ran, code, told: ran == ["mine", "mine"] and code == 1 and "told twice" not in told and "git packs by itself" not in told and "his hook refuses" not in told and (root / ".git/hooks/pre-commit.own").exists()),
      ("the first run", lambda: check(), lambda ran, code, told: ran == ["falls", "holds", "killed"] and code and "the bridge is out" in told and "holds: holds (" in told),
      ("what held", lambda: check(), lambda ran, code, told: "holds" not in ran and "held before on the same files: holds" in told),
      ("a kill", lambda: (root.parent / "calm").write_text("x") and check(), lambda ran, code, told: "killed" in ran and "killed: holds (" in told),
      ("what broke", lambda: check(), lambda ran, code, told: ran == [] and code and "the bridge is out" in told),
      ("a name", lambda: check("falls"), lambda ran, code, told: ran == ["falls"] and code and told.count("the bridge is out") == 1),
      ("two cases", lambda: check("falls:a", "falls:b"), lambda ran, code, told: ran == ["falls:a:b"]),
      ("an edit", lambda: (root / "a.txt").write_text("two\n") and check(), lambda ran, code, told: ran == ["holds"]),
      ("two at once", lambda: (root / "target/xtask/all.index.lock").write_text("") or (root / "a.txt").write_text("three\n") and check(), lambda ran, code, told: ran == ["holds"] and "index.lock" not in told),
      ("an open file", opened, lambda ran, code, told: ran == ["holds"] and code == 1 and "holds: holds (" in told and "xtask/check/a_copy.py takes the name holds" in told and "xtask/check/half.py: fails" in told and "_try" not in told),
      ("a slow one", stands, lambda ran, code, told: ran == ["stands"] and code == 1 and "stands: fails, stopped (" in told and "did not end in 12 s" in told and "It is of bob" in told and " in bridge" in told and not lives()),
      ("a large one", eats, lambda ran, code, told: ran == ["eats"] and code == 1 and "too large: eats held 0." in told and "a check may hold 0.1" in told),
      ("a split", shares, lambda ran, code, told: ran == [["1/2", "2/2", "cut", "cut"], ["cut:a", "whole"]] and not code and "cut-2: holds (" in told),
      ("a full machine", crowds, lambda ran, code, told: 0 < ran < (4 if (os.cpu_count() or 4) > 3 else 3) and not code and "cut-4: holds (" in told),
    ]
    try:
      for law, act, holds in laws:
        if law != only and (only or law in APART): continue
        if not holds(*(got := act())): return law, got
    finally:  # a planted all.py that stops too little leaves the check itself too
      for name, words in ("child", "sleep 600"), ("self", "stands.py"):
        if not (root.parent / name).exists(): continue
        pid = (root.parent / name).read_text()
        if words in subprocess.run(["ps", "-p", pid, "-o", "command="], capture_output=True, text=True).stdout: os.kill(int(pid), signal.SIGKILL)
  return None

def main():
  source = (ROOT / "xtask/check/all.py").read_text()
  if gone := [old for _, old, _ in PLANTS if source.count(old) != 1]: return print("FAULT the place of a planted fault is gone:", *gone, sep="\n") or True
  asked = [law for law in ("", *APART) if not sys.argv[1:] or (law or "first") in sys.argv[1:]]
  rights, plants = asked, [plant for plant in PLANTS if (plant[0] if plant[0] in APART else "") in asked]
  plays = [*((source, law) for law in rights), *((source.replace(old, new), law if law in APART else "") for law, old, new in plants)]
  with ThreadPoolExecutor(len(plays)) as pool: seen = [*pool.map(played, *zip(*plays))]  # each waits more than it computes
  if right := next(filter(None, seen[:len(rights)]), None): return print(f"FAULT {right[0]}: {right[1]}") or True
  missed = [f"{law}: {old!r} became {new!r}, and {seen[0] if seen else 'nothing'} saw it" for (law, old, new), seen in zip(plants, seen[len(rights):]) if not seen or seen[0] != law]
  print(*(f"NOT SEEN {one}" for one in missed), f"{'the laws hold' if rights == ['', *APART] else ' and '.join(law or 'first' for law in rights) + ' alone'}, and {len(plants) - len(missed)} of {len(plants)} planted faults are seen", sep="\n")
  return bool(missed)

if __name__ == "__main__": sys.exit(main())
