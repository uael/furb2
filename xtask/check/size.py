"""size.py: the tokens (o200k) of the engine, its kernel, the instructions and what each kit gives an agent, each file whole, those of all text files together, and the lines of Rust
that ship, against the walls that only the owner moves. Past one it exits 1 and names the heaviest definitions, each with the tokens of its docstring, and what grew since main, or since
the revision that --since names: a wall asks for a simpler idea.
Tests and documentation are counted apart. A line of Rust of more than 140 characters counts as two. Each run first counts planted texts on both sides of a wall, and fails when it
does not see the one past it. kits/README.md holds all doors of a kit, and is read in ten minutes: 2,500 words.

uv run --no-project --with tiktoken python xtask/check/size.py [text | code] [--since REVISION]

With a word it judges the texts or the code alone, as a criterion does: by what the owner allows, and not by what the last commit held."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["tiktoken"]
# [tool.furb.size]
# when = "commit"
# reads = ["crates/furb-agent/text", "kits", "crates/*.rs", "crates/*.py", "crates/*/Cargo.toml", "xtask/check/lines.py"]
# lands = ["kits/README.md", "kits/*/agent.py", "crates/furb-agent/text/*"]
# ///
import ast, pathlib, subprocess, sys, tiktoken
from lines import ALLOWED, WHOLE, WIDE, held, split, total

root = pathlib.Path(__file__).resolve().parents[2]
stood = held("HEAD", root)
WALLS = {kind: max(most, stood[kind]) for kind, most in ALLOWED.items()}  # what the last commit holds is no fault of what is open here, and no landing adds to it
own = lambda *kits: [f"kits/{kit}/agent.py" for kit in kits]
TOKENS = {"instructions": (2000, ["crates/furb-agent/text/instructions.md"]), "engine": (4000, ["crates/furb-agent/text/engine.py"]), "kernel": (2000, ["crates/furb-agent/interpreter/kernel.py"]),
  "agents": (1000, own("agents")), "compaction, memory and skills": (1000, own("compact", "memory", "skills"))}  # the owner alone moves these, and each file counts whole
TOKENS |= {f"kit {p.parent.name}": (1000, own(p.parent.name)) for p in sorted((root / "kits").glob("*/agent.py")) if p.parent.name not in ("agents", "compact", "memory", "skills")}
code = tiktoken.get_encoding("o200k_base")
count = lambda text: len(code.encode(text, disallowed_special=()))
long = lambda text: len(text.split()) > 2500

def heavy(names, read=lambda name: (root / name).read_text()):
  """The definitions of these files as (tokens, those of its docstring, name), the heaviest first."""
  found = []
  for name in names:
    text = read(name)
    rows = text.splitlines(True)
    for one in ast.parse(text).body if name.endswith(".py") else ():
      if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        first = min([one.lineno, *(d.lineno for d in one.decorator_list)])
        found.append((count("".join(rows[first - 1:one.end_lineno])), count(ast.get_docstring(one) or ""), one.name))
  return sorted(found, reverse=True)

def old(since, name): return subprocess.run(["git", "show", f"{since}:{name}"], cwd=root, capture_output=True, text=True).stdout

def grown(names, since):
  """What a wall asks for first: each definition that has more tokens than at a revision."""
  was = {name: all_ for all_, _, name in heavy(names, lambda name: old(since, name))}
  for all_, _, name in heavy(names):
    if (more := all_ - was.get(name, 0)) > 0: yield f"  {name} +{more}, now {all_}"

LARGE = 300

WALL = WALLS["Rust"]
def beyond(files): return not files or any(n > WALLS[kind] for kind, n in total(files).items())

def unseen():
  """The planted texts that the count of Rust or of Python judges wrong."""
  test = "#[cfg(test)]\nmod tests {\n  fn a() {}\n}\n"
  full = "//\n" * WALL
  cases = {
    "a line too many": (beyond({"crates/a.rs": full + "//\n"}), True), "a full wall with tests": (beyond({"crates/a.rs": full + test, "crates/a/tests/b.rs": full}), False),
    "code after tests": (beyond({"crates/a.rs": test + full + "//\n"}), True), "long lines": (beyond({"crates/a.rs": ("/" * (WIDE + 1) + "\n") * (WALL // 2 + 1)}), True),
    "lines of 140": (beyond({"crates/a.rs": ("/" * WIDE + "\n") * WALL}), False), "no file": (beyond({}), True),
    "documentation beside a full wall": (beyond({"crates/a.rs": "//! a\n" + full + "  /// b\n"}), False), "four slashes": (beyond({"crates/a.rs": full + "//// a\n"}), True),
    "a full wall of Python": (beyond({"crates/a/b.py": "#\n" * WALLS["Python"], "kits/a/agent.py": "#\n", "xtask/a.py": "#\n"}), False), "Python too much": (beyond({"crates/a/b.py": "#\n" * (WALLS["Python"] + 1)}), True)}
  return [name for name, (got, want) in cases.items() if got != want]

asked, past, since = {"text", "code"} & {*sys.argv[1:]} or {"text", "code"}, 0, sys.argv[sys.argv.index("--since") + 1] if "--since" in sys.argv else "main"
for part, (wall, names) in TOKENS.items() if "text" in asked else ():
  sizes = {name: count((root / name).read_text()) for name in names}
  now, most = sum(sizes.values()), wall if "text" in sys.argv[1:] else max(wall, sum(count(old("HEAD", name)) for name in names))
  over = not sizes or now > most
  past += over
  print(f"{'FAULT ' * over}{part}: {now} of {wall}" + f", and {most} for now" * (most > wall))
  if part[:4] == "kit ": continue
  if over: print("heaviest:", ", ".join(f"{name} {all_} ({doc})" for all_, doc, name in heavy(names)[:16]))
  if over or "--since" in sys.argv: print(f"grew since {since}:", *grown(names, since), sep="\n")

if count(" word" * 2001) <= 2000 or count(" word" * 2000) > 2000: sys.exit("FAULT the count of tokens judges a planted text wrong")
if not long(" word" * 2501) or long(" word" * 2500): sys.exit("FAULT the count of words judges a planted text wrong")
if "text" in asked:
  doors = (root / "kits/README.md").read_text()
  past += long(doors)
  print(f"{'FAULT ' * long(doors)}kits/README.md: {len(doors.split())} of 2500 words")
if "text" in sys.argv[1:]:
  names = [root / name for name in subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, text=True, check=True).stdout.split("\0")]
  texts = [raw.decode(errors="replace") for name in names if name.is_file() and b"\0" not in (raw := name.read_bytes())]
  over = len(texts) < 100 or sum(map(count, texts)) > WHOLE
  past += over
  print(f"{'FAULT ' * over}all {len(texts)} text files: {sum(map(count, texts)):,} of {WHOLE:,}")
if "code" not in asked: print("the control is seen: a text of one token too many, and one of a word too many"); sys.exit(past > 0)
listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "crates/*.rs", "crates/*.py"], cwd=root, capture_output=True, text=True, check=True).stdout.splitlines()
files = {name: (root / name).read_text() for name in sorted(set(listed)) if (root / name).is_file()}
counts, whole = {name: split(name, text) for name, text in files.items() if name.endswith(".rs")}, total(files)
if missed := unseen(): print(f"FAULT the count of lines judges wrong: {missed}")
over = {kind for kind, most in (ALLOWED if "code" in sys.argv[1:] else WALLS).items() if whole[kind] > most}
if over or "--since" in sys.argv:
  more = {name: n - split(name, old(since, name))[0] for name, (n, *_) in counts.items()}
  print(f"Rust grew since {since}:", ", ".join(f"{name} +{n}" for name, n in sorted(more.items(), key=lambda one: -one[1]) if n > 0))
print("large files:", ", ".join(f"{name} {n}" for name, (n, *_) in sorted(counts.items(), key=lambda one: -one[1][0]) if n > LARGE))
for kind, most in ALLOWED.items(): print(f"{'FAULT ' * (kind in over)}{kind} that ships: {whole[kind]} of {most} lines, and {WALLS[kind]} for now")
if not missed: print("the control is seen: the count refuses each planted text that is too long")
sys.exit(not files or past > 0 or bool(over or missed))
