"""size.py: the tokens (o200k) of what a model reads before its first turn, and the lines of Rust that ship, against the walls that only the
owner moves. It exits 1 past one, and then it names the heaviest definitions, each with the tokens of its docstring: a wall asks for shorter
words, never for a lost power.
Past a wall it also says which definitions grew since main, or since the revision that --since names, with the lines that came.
Tests and documentation, the lines of `///` and `//!`, are counted apart. A line of Rust of more than 140 characters counts as two, so nobody passes the wall by longer lines. Each run
first counts planted texts on both sides of that wall, and fails when it does not see the one past it.

uv run --no-project --with tiktoken python xtask/check/size.py [--since REVISION]"""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["tiktoken"]
# [tool.furb.size]
# when = "commit"
# reads = ["crates/furb-agent/text", "kits", "crates/*.rs", "crates/*/Cargo.toml"]
# ///
import ast, difflib, pathlib, re, subprocess, sys, tiktoken, tomllib

root = pathlib.Path(__file__).resolve().parents[2]
WALLS = {"instructions": (2000, ["crates/furb-agent/text/instructions.md"]), "engine with its kits": (6000, ["crates/furb-agent/text/engine.py", *sorted(str(p.relative_to(root)) for p in (root / "kits").glob("*/agent.py") if tomllib.loads((p.parent / "kit.toml").read_text())["default"])])}
code = tiktoken.get_encoding("o200k_base")
shown = lambda text: text.partition("\n# What follows is in no text")[0]  # the engine says there what a model does not read at its start
count = lambda text: len(code.encode(shown(text)))

def heavy(names, read=lambda name: (root / name).read_text()):
  """The definitions of these files as (tokens, those of its docstring, name), the heaviest first."""
  found = []
  for name in names:
    text = shown(read(name))
    rows = text.splitlines(True)
    for one in ast.parse(text).body if name.endswith(".py") else ():
      if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        first = min([one.lineno, *(d.lineno for d in one.decorator_list)])
        found.append((count("".join(rows[first - 1:one.end_lineno])), count(ast.get_docstring(one) or ""), one.name))
  return sorted(found, reverse=True)

def old(since, name): return subprocess.run(["git", "show", f"{since}:{name}"], cwd=root, capture_output=True, text=True).stdout

def grown(names, since):
  """What a wall asks for first: each definition that has more tokens than at a revision, with the lines that came."""
  was = {name: all_ for all_, _, name in heavy(names, lambda name: old(since, name))}
  for all_, _, name in heavy(names):
    if (more := all_ - was.get(name, 0)) > 0: yield f"  {name} +{more}, now {all_}"
  for name in names:
    text = lambda whole: whole.partition("\n# What follows is in no text")[0].splitlines()
    for line in difflib.unified_diff(text(old(since, name)), text((root / name).read_text()), lineterm="", n=0):
      if line[:1] == "+" and line[:3] != "+++" and count(line[1:]) > 5: yield f"    {count(line[1:]):3} {name}: {line[1:].strip()[:150]}"

RUST, WIDE, LARGE = 12_000, 140, 300
DOC = re.compile(r"//(!|/(?!/))")  # rustc takes four slashes for a plain comment

def split(name, text):
  """The lines of a Rust file as (those that ship, those of tests, those of documentation that ship). An item under #[cfg(test)] ends at its own indent, as rustfmt writes it."""
  counts, until = [0, 0, 0], None
  whole = {"tests", "benches", "examples"} & set(pathlib.Path(name).parts) or "#![cfg(test)]" in text.splitlines()
  for line in text.splitlines():
    bare = line.strip()
    indent = len(line) - len(line.lstrip())
    if until is None and bare == "#[cfg(test)]": until = indent
    counts[1 if whole or until is not None else 2 if DOC.match(bare) else 0] += 1 + (len(line) > WIDE)
    if bare and indent == until and bare[0] != "#" and bare[-1] in ";,}": until = None
  return counts

def ships(files): return sum(split(name, text)[0] for name, text in files.items())
def beyond(files): return not files or ships(files) > RUST

def unseen():
  """The planted texts that the count of Rust judges wrong."""
  test = "#[cfg(test)]\nmod tests {\n  fn a() {}\n}\n"
  full = "//\n" * RUST
  cases = {
    "a line too many": (beyond({"a.rs": full + "//\n"}), True), "a full wall with tests": (beyond({"a.rs": full + test, "tests/b.rs": full}), False),
    "code after tests": (beyond({"a.rs": test + full + "//\n"}), True), "long lines": (beyond({"a.rs": ("/" * (WIDE + 1) + "\n") * (RUST // 2 + 1)}), True),
    "lines of 140": (beyond({"a.rs": ("/" * WIDE + "\n") * RUST}), False), "no file": (beyond({}), True),
    "documentation beside a full wall": (beyond({"a.rs": "//! a\n" + full + "  /// b\n"}), False), "four slashes": (beyond({"a.rs": full + "//// a\n"}), True)}
  return [name for name, (got, want) in cases.items() if got != want]

past, since = 0, sys.argv[sys.argv.index("--since") + 1] if "--since" in sys.argv else "main"
for part, (wall, names) in WALLS.items():
  sizes = {name: count((root / name).read_text()) for name in names}
  print(f"{part}: {sum(sizes.values())} of {wall}, {sizes}")
  over = not sizes or sum(sizes.values()) > wall
  past += over
  if over: print("heaviest:", ", ".join(f"{name} {all_} ({doc})" for all_, doc, name in heavy(names)[:16]))
  if over or "--since" in sys.argv: print(f"grew since {since}:", *grown(names, since), sep="\n")

listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "*.rs"], cwd=root, capture_output=True, text=True, check=True).stdout.splitlines()
files = {name: (root / name).read_text() for name in sorted(set(listed)) if (root / name).is_file()}
counts, crates = {name: split(name, text) for name, text in files.items()}, {}
for name, (n, *_) in counts.items():
  crate = name.split("/")[1] if name.startswith("crates/") else name.split("/")[0]
  crates[crate] = crates.get(crate, 0) + n
if missed := unseen(): print(f"FAULT the count of Rust judges wrong: {missed}")
over = beyond(files)
if over or "--since" in sys.argv:
  more = {name: n - split(name, old(since, name))[0] for name, (n, *_) in counts.items()}
  print(f"Rust grew since {since}:", ", ".join(f"{name} +{n}" for name, n in sorted(more.items(), key=lambda one: -one[1]) if n > 0))
print("large files:", ", ".join(f"{name} {n}" for name, (n, *_) in sorted(counts.items(), key=lambda one: -one[1][0]) if n > LARGE))
print(f"{'FAULT ' * over}Rust that ships: {ships(files)} of {RUST} lines, {crates}, with {sum(d for *_, d in counts.values())} lines of documentation and {sum(t for _, t, _ in counts.values())} of tests apart")
if not missed: print("the control is seen: the count refuses each planted text that is too long")
sys.exit(past > 0 or over or bool(missed))
