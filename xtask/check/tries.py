"""tries.py: `cargo xtask try` plays main with the files of its caller over it, and nothing of anybody else.

Each clone that stood beside the main folder was made since a check there broke on a half-written line of another. It plays the program on a small repository of its own, and each fault that it plants into it must be seen."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.tries]
# when = "change"
# reads = [".agents/skills/testing/trial.py", "xtask/check/parts.py", "xtask/check/after.py", "xtask/check/cloud.py", "xtask/check/public.py", "xtask/check/stacks"]
# ///
import os, pathlib, re, shutil, subprocess, sys, time
sys.dont_write_bytecode = True
from concurrent.futures import ThreadPoolExecutor
from kills import ROOT, TMP, goes, sweep

PROGRAM, PARTS, AFTER = ROOT / ".agents/skills/testing/trial.py", ROOT / "xtask/check/parts.py", ROOT / "xtask/check/after.py"
class Room:
  """A main folder with an open edit of its caller, one of another and a file that he took away."""
  def __init__(self, folder, text, lines, after):
    self.at, self.program = folder / "furb", folder / ".agents/skills/testing/trial.py"  # beside xtask/check/, as in the repository
    for at in self.at, self.program.parent, folder / "xtask/check": at.mkdir(parents=True)
    self.program.write_text(text); (folder / "xtask/check/parts.py").write_text(lines); (folder / "xtask/check/after.py").write_text(after); shutil.copytree(ROOT / "xtask/check/stacks", folder / "xtask/check/stacks")
    for name in ("cloud.py", "public.py"): shutil.copy(ROOT / "xtask/check" / name, folder / "xtask/check")
    self.put(mine="one", other="one", gone="one", kept="one")
    self.git("init", "-q", "-b", "main"); self.git("add", "-A"); self.git("commit", "-q", "-m", "a", GIT_COMMITTER_DATE="2026-01-01T00:00:00")  # long before the draft, since git counts whole seconds
    self.put(mine="two", other="half a li"); (self.at / "gone").unlink()

  def put(self, **files):
    for name, text in files.items(): (self.at / name).write_text(text)
  def git(self, *words, **env): return subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a", *words], cwd=self.at, env={**os.environ, **env}, capture_output=True, text=True, check=True).stdout
  def tries(self, *words, **more):
    env = {**os.environ, "FURB": "/usr/bin/true", **{f"GIT_{who}_{what}": "a" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}, **more}
    env = {name: value for name, value in env.items() if value is not None}
    got = subprocess.run([sys.executable, "-B", self.program, *words], cwd=self.at, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return got.returncode, got.stdout.strip(), got.stderr.strip()

def files(room):
  """What stands in the copy: his files, and nothing that another has open or that a run left."""
  code, said, wrong = room.tries("mine", "gone", "--", "sh", "-c", "cat mine other; ls gone 2>&1 | grep -c '^gone$'; true")
  if (code, said.split()) != (0, ["twoone0"]): return f"a line of another breaks it: {code} {said} {wrong}"
  if (got := room.tries("mine", "gone", "--without", "mine", "--", "cat", "mine"))[:2] != (0, "one"): return f"a file that is left out: {got}"
  if (got := room.tries("mine", "--plant", "mine", "two", "bad", "--", "sh", "-c", "cat mine; echo left > left; mkdir -p target; echo built > target/x"))[:2] != (0, "bad"): return f"a planted fault: {got}"
  if (got := room.tries("mine", "--", "sh", "-c", "cat mine target/x; ls left 2>/dev/null; exit 5"))[:2] != (5, "twobuilt"): return f"what a run left is there for the next, or its build is not: {got}"
  if (got := room.tries("HEAD", "--", "cat", "mine", "other"))[1] != "oneone": return f"main alone: {got}"

def lines(room):
  """Of a file that two have open, only the open changes at the lines that he names: one that came in, one that changed, and one that went away."""
  rows = [f"{n}" for n in range(1, 13)]
  room.put(both="\n".join([*rows, ""])); room.git("add", "both"); room.git("commit", "-q", "-m", "b")
  room.put(both="\n".join(["of another", *rows[:3], "came", *rows[3:6], "changed", *rows[7:9], *rows[10:], "end of another", ""]))  # 10 went away, and 7 changed
  want = ["\n".join([*rows[:3], "came", *rows[3:]]), "\n".join([*rows[:3], "came", *rows[3:6], "changed", *rows[7:9], *rows[10:]])]
  if (got := room.tries("both:5", "--", "cat", "both"))[:2] != (0, want[0]): return f"lines of another in one file: {got}"
  if (got := room.tries("both:5-9", "both:11", "mine", "--", "cat", "both", "mine"))[:2] != (0, want[1] + "\ntwo"): return f"some lines of one file: {got}"
  if (got := room.tries("both:3", "--", "cat", "both"))[0] != 1 or "Open are 1-1, 5-5, 9-9, 11-12, 14-14" not in got[2]: return f"lines where nothing is open: {got}"
  room.git("checkout", "-q", "both")

def draft(room):
  """The files of a folder of his over main, with what landed since, and a refusal where both changed the same lines."""
  own = room.at.parent / "draft"
  (own / "deep").mkdir(parents=True); (own / "deep/new").write_text("new"); (own / "other").write_text("mine")
  if (got := room.tries("--over", str(own), "--", "cat", "mine", "other", "deep/new"))[:2] != (0, "oneminenew") or got[2]: return f"a draft beside the tree: {got}"
  rows = lambda **new: "".join(f"{new.get(f'n{n}', n)}\n" for n in range(1, 13))
  def lands(text): room.put(late=text); room.git("add", "late"); room.git("commit", "-q", "-m", "b")
  lands(rows()); (own / "late").write_text(rows(n2="mine")); lands(rows(n9="main"))
  if (got := room.tries("--over", str(own), "--", "cat", "late"))[:2] != (0, rows(n2="mine", n9="main").strip()): return f"main went on: {got}"
  (own / "late").write_text(rows(n9="mine"))
  if (got := room.tries("--over", str(own), "--", "cat", "late"))[0] != 1 or "the same lines" not in got[2]: return f"a draft that meets main: {got}"

def pair(room):
  """Two at once have a folder each, the next call takes its own again, and one that rests for long goes."""
  def beside(name):
    got = room.tries(name, "--", "sh", "-c", f"touch ../here-{name}; until [ -e ../here-mine ] && [ -e ../here-other ]; do sleep 0.05; done; cat {name}; echo; pwd")
    (here := room.at.parent / f".tmp/here-{name}").parent.mkdir(exist_ok=True); here.touch()  # one that never began holds the other for ever
    return got
  with ThreadPoolExecutor(2) as pool: both = [*pool.map(beside, ("mine", "other"))]
  if any(code for code, *_ in both): return f"two at once share a folder: {both}"
  texts, folders = zip(*(said.split("\n") for _, said, _ in both))
  if texts != ("two", "half a li") or len({*folders}) != 2: return f"two at once share a folder: {both}"
  for at, other in folders, folders[::-1]:
    os.utime(f"{other}.lock", (time.time() - 3600,) * 2)  # the other one rests for longer, so that alone would choose it. An hour is too short for it to go
    if (got := room.tries("mine" if at == folders[0] else "other", "--", "pwd"))[1] != at: return f"the copy of the same files is not taken again: {got} of {folders}"
  os.utime(f"{folders[1]}.lock", (time.time() - 30 * 24 * 3600,) * 2)
  room.tries("mine", "--", "true")
  if len(room.git("worktree", "list").splitlines()) != 1: return "a list of git names a copy as a worktree"
  if pathlib.Path(folders[1]).exists() or len([*(room.at / ".git/tries").iterdir()]) != 1: return "a copy that rests for weeks stays"
  text = room.program.read_text(); end = time.monotonic() + 20
  while [*pathlib.Path(folders[0]).parent.glob("gone-*")]:
    if time.monotonic() > end: return "what went aside is never deleted"
    time.sleep(0.05)
  for short, goes in ("0", False), ("1e18", True):  # two hours at rest, on a disk with room and on one that is short
    (idle := pathlib.Path(folders[0]).with_name("try9")).mkdir(exist_ok=True); (lock := idle.with_name("try9.lock")).touch(); os.utime(lock, (time.time() - 7200,) * 2)
    room.program.write_text(text.replace("5400, 60e9", f"5400, {short}")); room.tries("mine", "--", "true"); room.program.write_text(text)
    if idle.exists() == goes: return f"a copy that rests for two hours {'stays on a full disk' if goes else 'goes from a disk with room'}"

def ends(room):
  """A run that was killed holds nobody up, and the worst exit code of several is the one of all."""
  at = room.tries("mine", "--", "pwd")[1]
  pathlib.Path(room.git("-C", at, "rev-parse", "--path-format=absolute", "--git-path", "index.lock").strip()).write_text("")
  if (got := room.tries("mine", "--", "cat", "mine"))[:2] != (0, "two"): return f"a run that was killed stops the next: {got}"
  left = pathlib.Path(at); (left / ".git").unlink(); (left / "target").mkdir(exist_ok=True); (left / "target/x").write_text("built")
  if (got := room.tries("mine", "--", "cat", "mine", "target/x"))[:2] != (0, "twobuilt"): return f"what is left of a copy that git lost stops the next, or its build is gone: {got}"
  if (got := room.tries("mine", "--", "sh", "-c", "exit 0", "--and", "sh", "-c", "echo no; exit 4"))[0] != 4 or "== exit 4: sh -c echo no; exit 4\nno" not in got[1]: return f"the exit code of one of several: {got}"
  if (got := room.tries("mine", "--", "cargo", "--version", "--and", "sh", "-c", 'test -n "$FURB"'))[0]: return f"beside cargo another command does not know which furb it plays: {got}"
  if (got := room.tries("mine", "--", "cat mine", "--", "echo no; exit 4"))[0] != 1 or "nothing was played" not in got[2]: return f"a second -- among the commands: {got}"
  if (got := room.tries("mine", "--", "cat mine", "echo no; exit 4"))[0] != 4 or "== exit 0: cat mine\ntwo" not in got[1]: return f"commands that are one word each, as --cloud takes them: {got}"
  sent = subprocess.run([sys.executable, "-B", "-c", "import trial; print(trial.lines(['python3', '-B', 'a b.py', '--and', 'ls']), trial.lines(['ls -l', 'cat a | wc']))"], cwd=room.program.parent, env={**os.environ, "PYTHONPATH": f"{room.program.parents[3]}/xtask/check"}, capture_output=True, text=True)
  if sent.stdout.strip() != """["python3 -B 'a b.py'", 'ls'] ['ls -l', 'cat a | wc']""": return f"what goes to GitHub are other commands than those that play here: {sent.stdout} {sent.stderr[-300:]}"
  said = {line: room.tries("mine", "--", "env", "A=1", "sh", "-c", line)[1].splitlines()[-1:] for line in (
    'for n in $(seq 2); do cargo --version 2>&1 | grep -E "a|b"; done; echo "${FURB:-none}"', 'cargo --version; python3 -c ""; echo "${FURB:-none}"', 'cargo --version; echo "$(python3 -c "")${FURB:-none}"')}
  if [*said.values()] != [["none"], ["/usr/bin/true"], ["/usr/bin/true"]]: return f"a line of cargo alone waits for a furb, or another one gets none: {said}"

def once(room):
  """The furb of one Rust is built once for all that play it, also at the same moment. A line of Rust, a planted fault there and a text that a crate takes each give another one."""
  tools, count = room.at.parent / "tools", room.at.parent / "count"
  tools.mkdir(); (tools / "cargo").write_text(f'#!/bin/sh\necho "$CARGO_BUILD_WARNINGS" >> {count}; sleep 0.5; mkdir -p target/release; cat crates/a/a.rs crates/a/a.sql > target/release/furb\n'); (tools / "cargo").chmod(0o755)
  (room.at / "crates/a").mkdir(parents=True); room.put(**{"crates/a/a.rs": "rust", "crates/a/a.sql": "+sql"}); room.git("add", "crates"); room.git("commit", "-q", "-m", "b")
  def plays(*words): return room.tries(*words, "--", "sh", "-c", 'cat "$FURB"; case "$FURB" in "$PWD"/*) ;; *) echo elsewhere;; esac', FURB=None, PATH=f"{tools}:{os.environ['PATH']}")[:2]
  with ThreadPoolExecutor(2) as pool: both = [*pool.map(plays, ("mine", "other"))]
  many = count.read_text().count("\n") if count.exists() else 0
  if both != [(0, "rust+sql")] * 2 or many != 1: return f"one Rust is built twice: {both} {many}"
  if (got := plays("mine", "--plant", "crates/a/a.rs", "rust", "bad")) != (0, "bad+sql"): return f"a planted fault in the Rust is not built: {got}"
  if (got := count.read_text().split()) != ["warn"]: return f"what a planted fault leaves unused ends its build, or that of another: {got}"
  room.put(**{"crates/a/a.sql": "+new"})
  if (got := plays("crates")) != (0, "rust+new"): return f"a text of a crate is not built: {got}"
  many = count.read_text(); room.put(**{"crates/a/a.sql": "+newer"})
  if (got := room.tries("crates", "--", "env", "FURB=/usr/bin/true", "sh", "-c", 'echo "$FURB"', FURB=None, PATH=f"{tools}:{os.environ['PATH']}"))[:2] != (0, "/usr/bin/true") or count.read_text() != many: return f"who names his furb waits for the build of another: {got}"
  room.git("checkout", "-q", "crates")

def near(room):
  """A change with no Rust waits for no build of the Rust that others landed: it stands on the newest main whose furb is built, whole. One with Rust, one that meets what landed since and one that asks for main of now are built."""
  tools, count = room.at.parent / "tools", room.at.parent / "count"
  tools.mkdir(); (tools / "cargo").write_text(f'#!/bin/sh\necho built >> {count}; mkdir -p target/release; cat crates/a/*.rs > target/release/furb\n'); (tools / "cargo").chmod(0o755)
  def lands(**files): room.put(**files); room.git("add", *files); room.git("commit", "-q", "-m", "b", "--", *files); return room.git("rev-parse", "--short=9", "HEAD").strip()
  (room.at / ".git/info/exclude").write_text("target\n"); (room.at / "crates/a").mkdir(parents=True); rust, other = "crates/a/a.rs", "crates/a/b.rs"
  stood = room.at / "target/builds" / lands(**{rust: "old", other: ""}); stood.mkdir(parents=True); (stood / "furb").write_text("old"); (room.at / "target/ready").symlink_to(f"builds/{stood.name}")
  lands(**{rust: "new"}); lands(kept="landed")
  def plays(*words, code=0):
    before = count.read_text() if count.exists() else ""
    got = room.tries(*words, "--", "sh", "-c", f'cat "$FURB" kept mine; exit {code}', FURB=None, PATH=f"{tools}:{os.environ['PATH']}")
    return *got[:2], (count.read_text() if count.exists() else "") != before, stood.name in got[2], "--new" in got[2]
  if (got := plays("mine")) != (0, "oldonetwo", False, True, False): return f"a change with no Rust waits for the Rust of others: {got}"
  if (got := plays("mine", code=3)) != (3, "oldonetwo", False, True, True): return f"a red on an older main does not say so: {got}"
  if (got := plays("HEAD")) != (0, "newlandedone", True, False, False): return f"who asks for a commit gets another one: {got}"
  shutil.rmtree(room.at.parent / ".tmp/furbs")
  if (got := plays("mine", "--new")) != (0, "newlandedtwo", True, False, False): return f"who asks for main of now gets an older one: {got}"
  if (got := plays("mine")) != (0, "newlandedtwo", False, False, False): return f"main of now is built, and an older one plays: {got}"
  shutil.rmtree(room.at.parent / ".tmp/furbs"); room.put(kept="mine")
  if (got := plays("mine", "kept")) != (0, "newminetwo", True, False, False): return f"what landed since at the same lines is lost: {got}"
  shutil.rmtree(room.at.parent / ".tmp/furbs"); room.git("checkout", "-q", "kept"); room.put(**{other: "own"})
  if (got := plays("mine", "crates")) != (0, "newownlandedtwo", True, False, False): return f"a change of Rust plays a furb without it: {got}"
  room.git("checkout", "-q", "crates")

def slow(room):
  """A command that takes too long is stopped with all that it started and says where it stood, one that a person asked for by its head is not, and a daemon that a command left in the copy ends with it."""
  room.program.write_text(re.sub("(?m)^MOST, BUILD = [0-9, ]+", "MOST, BUILD = 3, 6", room.program.read_text()))
  late, waits = room.at.parent / "late", "import subprocess, sys, time\ndef waits_here(): time.sleep(float(sys.argv[2]))\nwith open(sys.argv[1], 'w') as file: file.write(str(subprocess.Popen(['sleep', '600'], stdin=-3, stdout=-3, stderr=-3, cwd=None if sys.argv[3:] else '/', start_new_session=bool(sys.argv[3:])).pid))\nwaits_here()\n"
  def lives():
    until = time.monotonic() + 10  # who is ended is gone a moment later
    while (one := subprocess.run(["ps", "-o", "stat=", "-p", late.read_text()], capture_output=True, text=True).stdout.strip()[:1] not in ("", "Z")) and time.monotonic() < until: time.sleep(0.05)
    if one: os.kill(int(late.read_text()), 9)
    return one
  room.put(mine=waits); (room.at / "asked.py").write_text(f'# when = "asked"\n{waits}')
  code, _, wrong = room.tries("mine", "--", "python3", "mine", str(late), "600")
  if code != 124 or "did not end in 3 s" not in wrong: return f"a command that takes too long goes on, or nobody is told: {code} {wrong}"
  if "in waits_here" not in wrong: return f"nothing says where a slow command stood: {wrong}"
  if lives(): return "what a slow command started lives on"
  if (got := room.tries("mine", "--", "python3", "mine", str(late), "0", "apart"))[0]: return f"a command that leaves a daemon: {got}"
  if lives(): return "a daemon that a command left in the copy lives on"
  if (got := room.tries("asked.py", "--", "python3", "asked.py", str(late), "4", "apart"))[0]: return f"a check that takes long by its head is stopped: {got}"
  (room.at / "asked.py").unlink(); room.put(mine="two")

def judged(laws, room):
  """The first of these laws that does not hold."""
  before = room.git("status", "--porcelain")
  if wrong := laws(room): return wrong
  if (after := room.git("status", "--porcelain")) != before and laws is not draft: return f"the tree of the caller changed: {before} {after}"

PLANTS = [  # what is broken in the program, the law that sees it, and the part that holds this law
  ("a line of another breaks it", files, 'parts.put(paths or ["."]', 'parts.put(["."]'),
  ("lines of another in one file", lines, "if any(new <= hi and last >= lo for lo, hi in some[name])", "if True"),
  ("lines of another in one file", lines, "new - left, came", "new, came"),
  ("some lines of one file", lines, "if came else new + 1", "if came else new - 1"),
  ("a draft beside the tree", draft, "if paths or not over: parts.put(", "if True: parts.put("),
  ("main went on", draft, "base = min(reversed(bases)", "base = now or min(reversed(bases)"),
  ("a draft that meets main", draft, 'if torn: sys.exit(f"nothing moved', 'if []: sys.exit(f"nothing moved'),
  ("a file that is left out", files, 'if without: git("reset", "-q", "HEAD", "--", *without, at=tree, **env)', "pass"),
  ("what a run left is there for the next", files, 'git("clean", "-ffdqx", "-e", "/target", at=to)', "pass"),
  ("two at once share a folder", pair, "fcntl.LOCK_EX | fcntl.LOCK_NB)\n    except BlockingIOError: file.close(); continue", "fcntl.LOCK_SH)\n    except BlockingIOError: file.close(); continue"),
  ("a run that was killed", ends, '(own / "index.lock").unlink(missing_ok=True)', "pass"),
  ("what is left of a copy", ends, '"-e", "/target", at=to', "at=to"),
  ("a line of cargo alone", ends, 'begun <= {"cargo", *READS}', "True"),
  ("a line of cargo alone", ends, 'return "cargo" in begun', "return False"),
  ("commands that are one word each", ends, 'if all(" " in word for word in words) else', "if [] else"),
  ("a second -- among the commands", ends, 'if " " in command[0] and "--" in command:', "if []:"),
  ("what goes to GitHub", ends, "for part in parted(words)]\n\ndef said", "for part in [[word] for word in words]]\n\ndef said"),
  ("the exit code", ends, "return max(codes, key=abs)", "return 0"),
  ("the copy of the same files", pair, "mark(one).read_text() != key", "False"),
  ("one Rust is built twice", once, "fcntl.flock(mine, fcntl.LOCK_EX)", "pass"),
  ("a planted fault in the Rust", once, 'b"blob %d\\0" % len(text) + text', 'b""'),
  ("what a planted fault leaves unused", once, "if given.plant: os.environ", "if []: os.environ"),
  ("a text of a crate", once, '"crates/*.sql", ', ""),
  ("who names his furb", once, 'and not named(command)', ""),
  ("a change with no Rust waits", near, "if waits and not given.new", "if [] and not given.new"),
  ("a red on an older main", near, "of minutes' if code else ''", "of minutes' if [] else ''"),
  ("who asks for a commit", near, "and not revisions(tree, given.words): at", "and True: at"),
  ("who asks for main of now", near, "if waits and not given.new", "if waits"),
  ("main of now is built", near, "(main.parent / \".tmp/furbs\" / parts.rust(tree, before)).exists()", "[]"),
  ("a change of Rust plays", near, "not same(before, at) or", "[] or"),
  ("goes on, or nobody is told", slow, "MOST + BUILD * cargoes(command)", "MOST + BUILD"),
  ("nothing says where", slow, "if most == MOST: env", "if []: env"),
  ("what a slow command started", slow, "after.ends(run.pid)", "run.kill()"),
  ("a daemon that a command left", slow, "if after.near(to): after.over([str(to)], False)  # 21", "if []: pass  # 21"),
  ("a check that takes long by its head", slow, "return None if any(", "return MOST if any("),
  ("a copy that rests", pair, 'shutil.rmtree(main_folder() / ".git/tries" / one.name, ignore_errors=True)', "pass"),
  ("a copy that rests", pair, "< most: continue", "< most or True: continue"),
  ("what went aside is never deleted", pair, 'if olds: subprocess', 'if []: subprocess'),
  ("a copy that rests for two hours stays", pair, "> SHORT else SOON", "> SHORT else RESTS"),
  ("a copy that rests for two hours goes", pair, "> SHORT else SOON", "< SHORT else SOON"),
]

def main():
  folder, right = TMP / f"furb-tries/{os.getpid()}", [one.read_text() for one in (PROGRAM, PARTS, AFTER)]
  plays = [(laws, right) for laws in (files, lines, draft, pair, ends, once, near, slow)]
  sound = len(plays)
  for law, laws, old, new in PLANTS:
    if (many := sum(text.count(old) for text in right)) != 1: sys.exit(f"the fault for {law!r} finds its place {many} times")
    plays.append((laws, [text.replace(old, new) for text in right]))
  def one(n): (folder / f"{n}").mkdir(parents=True); return judged(plays[n][0], Room(folder / f"{n}", *plays[n][1]))
  goes(folder); sweep(folder.parent)
  try:
    with ThreadPoolExecutor(len(plays)) as pool: said = [*pool.map(one, range(len(plays)))]
  finally: shutil.rmtree(folder, ignore_errors=True)
  if wrong := [one for one in said[:sound] if one]: sys.exit("\n".join(f"FAULT {one}" for one in wrong))
  if missed := [f"NOT SEEN: {law}: {got}" for (law, *_), got in zip(PLANTS, said[sound:]) if law not in (got or "")]: sys.exit("\n".join(missed))
  print(f"each law holds, and {len(PLANTS)} planted faults are seen")

if __name__ == "__main__": main()
