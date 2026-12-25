"""try: the scripts with which this kit keeps files and puts them back, on a repository of git in a folder of its own, week after week.

No daemon and no model take part. Each case must hold, and each planted fault must break one."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.rewind]
# when = "after"
# reads = ["kits/rewind"]
# ///
import ast, concurrent.futures, os, pathlib, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "xtask/check"))
import kills  # noqa: F401 since it takes away what names a repository from outside

TEXT = (HERE / "agent.py").read_text()
PLANTS = [
  ("a store needs the one of the week before", '[ "${last%% *}" = "$week" ] && ', ""),
  ("no store ever goes", "tail -n +5", "tail -n +500"),
  ("what is older is read as no change", '|| { echo "furb keeps', '|| true || { echo "furb keeps'),
  ("a large file is kept", "$1 > 20000", "$1 > 20000000"),
  ("a folder with work of its own takes the repository above it", '[ -n "$(git ls-files -- . | head -1)" ]', "true"),
  ("a folder without git keeps what a tool brought", "node_modules/ .venv/", ".venv/"),
  ("a folder without git is kept whatever its size", "NR > 2000 ", "NR > 2000000 "),
  ("a home is kept", 'in "${here%/}"/*)', 'in "none"/*)'),
  ("what was kept before a repository began is lost", ' "$shelf"/furb/2*', ""),
  ("a repository inside is walked", "grep -zv '/$'", "cat"),
  ("a repository with no new file is not kept", ' || true; } > "$GIT_INDEX_FILE.paths"', '; } > "$GIT_INDEX_FILE.paths"'),
  ("what .furb holds is told as a change", "':(exclude,glob)**/.furb/**'", ""),
  ("a checkout tells each of its files", "-le 201 ]", "-le 9999 ]"),
  ("a repository inside is kept as a commit", "sed 's/^/:(exclude,top,literal)/'", "sed 's/^/:(exclude,top,literal)no/'"),
  ("a tree that changed since the last look counts as the same", 'if [ -n "$found" ]; then', 'if [ -z "$last" ]; then'),
  ("what furb writes beside a file for a moment is told as a change", "git add $all_ --ignore-errors -- . ''' + _OURS + '''", "git add $all_ --ignore-errors -- ."),
  ("a file that is gone shifts the times of the others", "|| echo 0; done", "|| true; done"),
  ("a git that ended early is told as no change", "ended() {", "ended() { return 0; } # {"),
  ("a file that nobody can read fails the look", "|| [ $? -lt 128 ] || ended; fi", "|| ended; fi"),
  ("two first looks at once in a folder without git lose one", "until git init -q --template= >/dev/null 2>&1 || [ $n = 50 ] || [ ! -d \"$shelf\" ]; do n=$((n + 1)); sleep 0.1; done", "git init -q --template= >/dev/null 2>&1"),
  ("a look makes the folder of a session anew that somebody moved", '(cd "$TMPDIR/../.." && mkdir -p ".furb/rewind/${shelf##*/}/info")', 'mkdir -p "$shelf/info"'),
  ("a large file that furb writes for a moment is named", "--exclude-standard -- . ''' + _OURS + ''' >", "--exclude-standard >"),
]

class Place:
  def __init__(self, base, text):
    self.base, self.work, self.home = base, base / "w", None
    names = {}
    for one in ast.parse(text).body:
      if isinstance(one, ast.Assign) and one.targets[0].id in ("_MARK", "_TOP", "_FITS", "_STORE", "_OURS", "_ALL", "_KEEP", "_DIFF", "_TIMES", "_DROP", "_PUT"): exec(ast.unparse(one), names)
    self.scripts = names
    (base / "bin").mkdir(parents=True); (self.work / "deep").mkdir(parents=True); (base / "s/ada/tmp").mkdir(parents=True); (base / "home").mkdir()
    (base / "bin/awk").write_text(f'#!/bin/sh\n[ ! -e "{base}/moves" ] || mv "{base}/s" "{base}/away"\nexec /usr/bin/awk "$@"\n'); (base / "bin/awk").chmod(0o755)
    (base / "bin/du").write_text(f'#!/bin/sh\nfor one; do [ -d "$one" ] && echo "$one" >> "{base}/walked"; done\nexec /usr/bin/du "$@"\n'); (base / "bin/du").chmod(0o755)
    self.git("init", "-q"); (self.work / "a").write_text("one\n"); (self.work / ".gitignore").write_text("free\n"); (self.work / "deep/own").write_text("own\n")
    self.git("add", "."); self.git("-c", "user.name=ada", "-c", "user.email=ada@example.com", "-c", "commit.gpgsign=false", "commit", "-qm", "first")

  def git(self, *words): return subprocess.run(["git", *words], cwd=self.work, capture_output=True, text=True, check=True).stdout

  def run(self, name, *words, week="2026-01", stdin=""):
    env = {**os.environ, "PATH": f"{self.base / 'bin'}:{os.environ['PATH']}", "TMPDIR": str(self.base / "s/ada/tmp"), "HOME": str(self.home or self.base / "home")}
    # as furb-session runs each command: a step of a pipe that fails is a failure
    ran = subprocess.run(["bash", "-o", "pipefail", "-c", f"week={week}\n{self.scripts[name]}", "sh", *words], cwd=self.work / "deep", env=env, input=stdin, capture_output=True, text=True)
    return ran.returncode, ran.stdout

  def keep(self, week="2026-01", *was):
    code, out = self.run("_KEEP", *was, week=week)
    assert not code, out
    big, tree, _, top = out.split("\n")[-5:-1]
    assert pathlib.Path(top).samefile(self.work), top
    self.rows = out.split("\n")[:-6]
    return tree, big

  def back(self, now, was, week="2026-01"):
    """Take the files back, as the kit does. It gives why not."""
    code, out = self.run("_DIFF", now, was, week=week)
    if code: return out.strip()
    rows = out.split("\0")[:-1]
    those = dict(zip(rows[1::2], rows[::2]))
    gone, there = ("".join(p + "\0" for p, how in those.items() if (how == "D") == one) for one in (True, False))
    for ran in self.run("_DROP", str(self.work), week=week, stdin=gone), self.run("_PUT", was, week=week, stdin=there): assert not ran[0], ran

  def files(self): return {str(p.relative_to(self.work)): p.read_text() for p in sorted(self.work.rglob("*")) if p.is_file() and ".git" not in p.relative_to(self.work).parts}

def one_change(at):
  """What changed, came and went is as it was, and git knows of nothing."""
  (at.work / "new é").write_text("mine\n"); (at.work / "free").write_text("ignored\n")
  seen = lambda: (at.git("count-objects", "-v"), at.git("ls-files", "-s"), at.git("for-each-ref"), at.git("log", "--oneline"))
  git, files, (was, big) = seen(), at.files(), at.keep()
  (at.work / "a").write_text("two\n"); (at.work / "new é").unlink(); (at.work / "deep/er").mkdir(parents=True); (at.work / "deep/er/b").write_text("b\n")
  now, _ = at.keep()
  assert at.back(now, was) is None and at.files() == files and seen() == git and not big, at.files()
  assert at.back(was, now) is None and at.files()["a"] == "two\n" and "new é" not in at.files(), at.files()

def times(at):
  """When each file last changed is told in the order in which they were asked for, with 0 for one that is gone."""
  (at.work / "new é").write_text("mine\n")
  code, out = at.run("_TIMES", str(at.work), stdin="a\0gone\0new é\0deep/own\0")
  want = [0 if one == "gone" else int((at.work / one).stat().st_ctime) for one in ("a", "gone", "new é", "deep/own")]
  assert not code and [*map(int, out.split())] == want, (want, out)

def told(at):
  """What changed since a tree is told with its lines, but nothing of what git ignores or .furb holds, and no more than 201 files of a checkout."""
  was, _ = at.keep()
  assert at.keep("2026-01", was)[0] == was and not at.rows, at.rows
  (at.work / "a").write_text("two\nthree\n"); (at.work / "new é.csv").write_text("x\n"); (at.work / "free").write_text("ignored\n"); (at.work / ".furb").mkdir(); (at.work / ".furb/list").write_text("x\n")
  for name in ".a.0123abcd.part", ".a.0123abcd.new", "deep/.own.42-1.part": (at.work / name).write_text("half\n")  # what furb writes beside a file for a moment
  now, _ = at.keep("2026-01", was)
  assert at.rows == ["changed by commands", "2\t1\ta", "1\t0\tnew é.csv"], at.rows
  at.keep(); assert not at.rows, at.rows
  at.keep("2026-01", "0" * 40); assert not at.rows, at.rows
  for n in range(300): (at.work / f"b{n}").write_text("x\n")
  at.keep("2026-01", now); assert len(at.rows) == 202, len(at.rows)

def weeks(at):
  """The store of each week stands alone, the oldest goes, and who asks for what went reads so."""
  (at.work / "new").write_text("never in git\n"); os.utime(at.work / "new", (10**9, 10**9))  # so git trusts what its index says of it
  trees = [at.keep(f"2026-0{n}")[0] for n in range(1, 7)]
  stores = sorted(p.name for p in (at.work / ".git/furb").iterdir())
  assert stores == ["2026-03", "2026-04", "2026-05", "2026-06"], stores
  (at.work / "new").unlink(); now, _ = at.keep("2026-06")
  assert at.back(now, trees[2], "2026-06") is None and at.files()["new"] == "never in git\n", at.files()
  (at.work / "a").write_text("two\n"); now, _ = at.keep("2026-07")
  subprocess.run(["rm", "-r", *(str(at.work / ".git/furb" / name) for name in stores[1:])], check=True)
  (at.work / "new").unlink()
  assert at.back(at.keep("2026-07")[0], now, "2026-07") is None and at.files()["new"] == "never in git\n", at.files()
  assert "longer ago" in (at.back(now, trees[0], "2026-07") or ""), "what is gone reads as no change"

def large(at):
  """A new file over 20 MB is not kept, and is named with its time and size, so its change shows."""
  (at.work / "huge file").write_bytes(b"x" * (21 << 20))
  (at.work / ".huge file.0123abcd.part").write_bytes(b"x" * (21 << 20))
  tree, big = at.keep()
  assert "huge" not in at.git("--git-dir", ".git", "status", "--short", "a") and big.split(" ", 2)[1:] == [str(21 << 20), "huge file\t"], big[:200]
  (at.work / "huge file").write_bytes(b"x" * (22 << 20))
  assert at.keep()[0] == tree and at.keep()[1] != big, big

def inside(at):
  """A repository inside is of its own: it is not walked, nothing of it is kept, and it is counted."""
  for name in "in ner", "other":
    (at.work / name).mkdir(); (at.work / name / "x").write_text("x\n")
    for words in ("init", "-q"), ("add", "."), ("-c", "user.name=ada", "-c", "user.email=ada@example.com", "-c", "commit.gpgsign=false", "commit", "-qm", "its own"): subprocess.run(["git", *words], cwd=at.work / name, check=True)
  assert at.keep()[1] == "0 2 /\t", "where nothing else is new"
  (at.work / "new").write_text("mine\n")
  tree, big = at.keep()
  assert big == "0 2 /\t", big
  assert not (at.base / "walked").exists(), (at.base / "walked").read_text()
  store = {"GIT_ALTERNATE_OBJECT_DIRECTORIES": str(at.work / ".git/furb/2026-01")}
  held = subprocess.run(["git", "ls-tree", "--name-only", tree], cwd=at.work, env={**os.environ, **store}, capture_output=True, text=True, check=True).stdout.split("\n")[:-1]
  assert held == [".gitignore", "a", "deep", "new"], held

def clean(at):
  """A repository where git knows each file is kept too, and comes back."""
  was, big = at.keep()
  (at.work / "a").write_text("two\n")
  now, _ = at.keep()
  assert not big and at.back(now, was) is None and at.files()["a"] == "one\n", at.files()

def above(at):
  """A folder in which git tracks nothing belongs to no repository above it: nothing is read or written there, and it is kept on the shelf of the session."""
  (at.work / "deep/own").unlink(); at.git("rm", "-q", "--cached", "deep/own")
  code, out = at.run("_KEEP")
  assert not code and pathlib.Path(out.split("\n")[-2]).samefile(at.work / "deep") and not (at.work / ".git/furb").exists(), (code, out)

def bare(at):
  """A folder with no git comes back as it was, with nothing of furb in it, also once somebody began a repository there. What a tool brought is not kept, and neither is a home or what is large."""
  at.work = at.base / "bare"; (at.work / "deep").mkdir(parents=True); kept = at.work / "deep"
  def keep(*was):
    code, out = at.run("_KEEP", *was); assert not code, out
    at.rows = out.split("\n")[:-6]; return out.split("\n")[-4]
  (kept / "list.csv").write_text("a\n"); (kept / "node_modules").mkdir(); (kept / "node_modules/tool").write_text("x\n")
  was = keep(); assert sorted(p.name for p in kept.iterdir()) == ["list.csv", "node_modules"]
  (kept / "list.csv").write_text("a\nb\n"); (kept / "sum é.csv").write_text("2\n"); (kept / "node_modules/more").write_text("x\n")
  now = keep(was); assert at.rows == ["changed by commands", "1\t0\tlist.csv", "1\t0\tsum é.csv"], at.rows
  assert at.run("_DIFF", now, was) == (0, "M\0list.csv\0D\0sum é.csv\0"), at.run("_DIFF", now, was)
  subprocess.run(["git", "init", "-q"], cwd=kept, check=True)
  assert at.run("_DIFF", now, was) == (0, "M\0list.csv\0D\0sum é.csv\0"), at.run("_DIFF", now, was)
  assert at.run("_PUT", was, stdin="list.csv\0")[0] == 0 and (kept / "list.csv").read_text() == "a\n"
  subprocess.run(["rm", "-rf", str(kept / ".git")], check=True)
  for at.home in kept, kept / "ada": at.home.mkdir(exist_ok=True); code, out = at.run("_KEEP"); assert code and "a home" in out, (code, out)
  at.home = None
  for n in range(2001): (kept / f"f{n}").touch()
  code, out = at.run("_KEEP"); assert code and "2,000 files" in out, (code, out)

def both(at):
  """Several looks begin at once in a folder with no git that was never kept, as when a message and the first command of its agent come together: each of them keeps it."""
  real, stub = shutil.which("git"), at.base / "bin/git"  # the first `git init` finds the lock that another one holds, which chance alone brings about on a quick machine
  stub.write_text(f'#!/bin/sh\ncase "$1" in init) if mkdir "{at.base}/met" 2>/dev/null; then : > "$GIT_DIR/config.lock"; "{real}" "$@"; code=$?; rm -f "$GIT_DIR/config.lock"; exit $code; fi;; esac\nexec "{real}" "$@"\n'); stub.chmod(0o755)
  for n in range(3):
    at.work = at.base / f"both{n}"; (at.work / "deep").mkdir(parents=True); (at.work / "deep/list.csv").write_text("a\n")
    with concurrent.futures.ThreadPoolExecutor(4) as looks: got = [*looks.map(lambda _: at.run("_KEEP"), range(4))]
    assert all(not code and out.split("\n")[-4] == got[0][1].split("\n")[-4] for code, out in got), got

def moved(at):
  """A person moves or deletes the session while a look runs. The look ends, and makes nothing at the place where the session stood."""
  at.work = at.base / "moving"; (at.work / "deep").mkdir(parents=True); (at.work / "deep/list.csv").write_text("a\n"); (at.base / "moves").touch()
  for n in range(2):  # the store is not made yet, and then it stands
    code, out = at.run("_KEEP"); assert code and not (at.base / "s").exists(), (n, code, out, [*(at.base / "s").rglob("*")][:9])
    (at.base / "moves").unlink(); (at.base / "away").rename(at.base / "s")
    assert not at.run("_KEEP")[0]; (at.base / "moves").touch(); (at.work / "deep/list.csv").write_text("a\nb\n")

def stuck(at):
  """A file that git may not read is passed over. When git ends early, as at a filter that is not there, the look fails with the words of git, and an older tree is never told as that of now."""
  was, _ = at.keep(); (at.work / "a").write_text("two\n"); (at.work / "shut").write_text("x\n"); (at.work / "shut").chmod(0)
  assert at.keep()[0] != was, "a file that nobody can read hides what changed"
  (at.work / "shut").unlink(); (at.work / ".git/info/attributes").write_text("deep/own filter=gone\n"); at.git("config", "filter.gone.clean", "gone-is-not-here"); at.git("config", "filter.gone.required", "true")
  for new in (), ("new",):
    for name in new: (at.work / name).write_text("new\n")
    (at.work / "deep/own").write_text(f"changed {len(new)}\n"); code, out = at.run("_KEEP")
    assert code and "could not read them: fatal" in out and "gone" in out, (code, out)

PLANTS = [one for one in PLANTS if not sys.argv[1:] or any(words in one[0] for words in sys.argv[1:])]  # all of them take over two minutes, so name yours while you repair
CASES = above, bare, both, moved, clean, one_change, times, told, weeks, large, inside, stuck

def fault(case, text):
  with tempfile.TemporaryDirectory(prefix="furb-rewind-") as base:
    try: case(Place(pathlib.Path(base), text))
    except Exception as why: return f"{case.__name__}: {type(why).__name__}: {why}"

def planted(plant):
  name, old, new = plant
  if TEXT.count(old) != 1: return f"the place of a planted fault is gone: {name}"
  if not any(fault(case, TEXT.replace(old, new)) for case in CASES): return f"no case sees that {name}"

with concurrent.futures.ThreadPoolExecutor(6) as pool:
  bad = [*filter(None, pool.map(lambda case: fault(case, TEXT), CASES))]
  if not bad: bad = [*filter(None, pool.map(planted, PLANTS))]
print("\n".join([*bad, f"{len(CASES)} cases, {len(PLANTS)} planted faults, {len(bad)} do not hold"]))
sys.exit(bool(bad))
